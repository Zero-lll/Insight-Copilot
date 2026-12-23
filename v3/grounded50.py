"""Constrained evidence synthesis for the hosted fragment path only.

Model output is untrusted. No arbitrary text, URLs or product identifiers leave this module.
"""
import json
import re

VERSION='IC-RAG50-3'
# Each facet carries a bilingual anchor, then conditions, interventions and measurements.
FACETS={
    '生成质量':{
        '画面模糊':(r'blur|sharp|模糊|清晰','清晰度'),
        '画面失真':(r'artifact|distort|失真|伪影|变形','失真位置')},
    '创作效率':{
        '排队等待':(r'queue|pending|排队|队列','排队时长'),
        '生成耗时':(r'sampl|generat|inferenc|render|生成|推理|采样','实际生成时长')},
    '遮罩编辑':{
        '遮罩绘制':(r'mask|brush|遮罩|蒙版|画笔','选区边缘偏差'),
        '局部重绘':(r'inpaint|局部重绘','选区外变化')},
    '提示词':{
        '提示词复用':(r'history|reus|sav|reload|restor|历史|复用|保存|重开','重开前后的文本差异'),
        '提示词控制':(r'weight|negative|prompt|权重|提示词','固定种子下的输出差异')}
}
STEPS={
    '生成质量':(['固定种子','保持分辨率不变'],['切换采样器','开关后处理','对照原始输出与导出图']),
    '创作效率':(['固定同一硬件','保持步数不变'],['对照空闲和繁忙队列','分别运行单张和批量任务','区分首次运行与重复运行']),
    '遮罩编辑':(['使用同一底图','固定画笔尺寸'],['对照软边和硬边','分别测试新建和重新打开的遮罩','切换重绘强度']),
    '提示词':(['固定模型','固定种子'],['对照保存和重新加载','调整单个词的权重','分别启用和停用负面提示词'])
}

def focus(kind,question):
    # No user question in model context.
    return [name for name,(pattern,_) in FACETS[kind].items() if re.search(pattern,question,re.I)] or list(FACETS[kind])

def guard_rows(rows,docs,kind,aspects):
    checked=[]
    for (line,label),doc in zip(rows,docs):
        if label in ('S','C'):
            text=doc['lines'][line-1]
            anchored=any(re.search(FACETS[kind][a][0],text,re.I) for a in aspects)
            dependency=kind=='遮罩编辑' and re.search(r'controlnet|incompatib|不兼容|依赖冲突',text,re.I)
            if not anchored or dependency:
                label='U'
        checked.append((line,label))
    return checked

def actions(kind):
    return [a+'，'+b for a in STEPS[kind][0] for b in STEPS[kind][1]]

def instruction(kind,aspects):
    options='。'.join(str(i)+' '+v for i,v in enumerate(actions(kind),1))
    return ('只输出一个 JSON 对象，严格三个字段，各出现一次。'
            'rows 中每个文档必须且只能出现一次！多行只选最有依据的一行，禁止按行逐一输出。'
            'findings 最多三项，每项为 [方面字符串,同产品同方向文档号数组,验证方案整数编号]。'
            '只归纳有直接依据的 S 或 C，不同产品分项写。无依据填空数组。'
            '格式举例（编号仅示意）{"rows":[[1,2,"S"],[2,1,"N"]],"findings":[["'+aspects[0]+'",[1],1]],"next":[]}。'
            '方面只选一个，允许值为'+'、'.join(aspects)+'。方案只填编号。'+options)

def unique_fields(pairs):
    if len(dict(pairs))!=len(pairs):
        raise ValueError('duplicate JSON field')
    return dict(pairs)

def read_findings(content):
    data=json.loads(content.strip().removeprefix('```json').removesuffix('```').strip())
    items=data.get('findings')
    return items if type(items)==list and len(items)<=3 else []

def attach(report,trace,kind,aspects,retrieved):
    """Only join against already revalidated and publicly projected report references."""
    urls={e['url']:i for i,e in enumerate(report['ev'])}
    tests={a+'，'+b for a in STEPS[kind][0] for b in STEPS[kind][1]}
    used={}
    parts=[]
    dropped=0
    for step in trace['log']:
        if not step['sent'] or step.get('error'):continue
        for item in step.get('findings',[]):
            try:
                if type(item)!=list or len(item)!=3:raise ValueError()
                facet,ids,action=item
                if type(action)==int and 1<=action<=len(actions(kind)):
                    action=actions(kind)[action-1]
                if facet not in aspects or type(action)!=str or action not in tests:raise ValueError()
                if type(ids)!=list or not ids or any(type(i)!=int or not 1<=i<=len(step['docs']) for i in ids):raise ValueError()
                if len(set(ids))!=len(ids):raise ValueError()
                refs=[];groups=set()
                for i in ids:
                    doc=step['docs'][i-1]
                    line,label=step['rows'][i-1]
                    if label not in ('S','C') or type(line)!=int or not 1<=line<=len(doc['lines']):raise ValueError()
                    if not re.search(FACETS[kind][facet][0],doc['lines'][line-1],re.I):raise ValueError()
                    j=urls[doc['url']]
                    ev=report['ev'][j]
                    if ev['product']!=doc['product'] or ev['label']!=('支持' if label=='S' else '反例'):raise ValueError()
                    refs.append(j);groups.add((ev['product'],label))
                (product,direction),=groups
                key=(product,facet,direction)
                if key in used:
                    previous=used[key]
                    additions=[j for j in refs if j not in previous[2]]
                    if not additions:raise ValueError()
                    previous[2].extend(additions)
                    previous[0]=previous[0].removesuffix('个案').removesuffix('样本观察')+'样本观察'
                    continue
                strength='个案' if len(refs)==1 else '样本观察'
                verdict='有支持线索' if direction=='S' else '有反例，需核对发生条件'
                title=f'模型归纳 · {product} · {facet} · {strength}'
                text=f'就该障碍，所引材料中{verdict}。建议{action}，记录{FACETS[kind][facet][1]}。'
                used[key]=[title,text,refs]
                parts.append(used[key])
            except (KeyError,IndexError,ValueError,TypeError):
                dropped+=1
    first=trace['log'][0]
    initial={d['url'] for d in first['docs']} if first['sent'] else set()
    extra=sum(len(step['docs']) for step in trace['log'][1:] if step['sent'])
    source_counts=dict(retrieval=len(initial & retrieved),rule=len(initial-retrieved),extra=extra)
    report['rag50']=dict(version=VERSION,findings=len(parts),rejected=dropped,sources=source_counts,
        cited=len({i for _,_,ids in parts for i in ids}),focus=aspects)
    if parts:
        report['parts'][1:1]=parts
        report['activities'].append('逐条核对模型归纳的来源、方向和主题')
    else:
        report['activities'].append('未形成可核验的模型归纳，保留逐帖判断')
    m=report['audit']['metrics']
    provider=report['verification45']['provider']
    path=(f"首轮送审来自检索 {source_counts['retrieval']} 条、仅规则匹配 {source_counts['rule']} 条，"
          f"补查送审 {extra} 条 → {provider} 有效判读 {m['有效判读']} 条 → "
          f"通过核查的归纳 {len(parts)} 项，直接引用 {report['rag50']['cited']} 条。")
    report['parts'].append(['从原帖到回答',path,[]])
    return report
