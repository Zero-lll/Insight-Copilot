"""Scoped evidence profiles. Private fields are used for matching only."""
import hashlib
import json
import re
from collections import Counter
from contextlib import closing
from functools import lru_cache

import sources21

# Expressions operate on one short passage. Never copy matched text into a result.
MODEL = r'\b(?:models?|loras?|checkpoints?|weights?|vae|safetensors)\b|模型|权重'
RULES = {
    '模型配置': [
        ('目录与发现', MODEL, r'subfolders?|directories|directory|model[_ ]paths?|model folders?|folder structure|model locations?|not (?:shown|listed|visible)|目录|子文件夹|找不到模型|模型路径'),
        ('配置识别', MODEL, r'unknown model config|detect model type|model type.*(?:unknown|invalid)|model config(?:uration)? (?:error|not found)|识别模型|模型配置|模型类型'),
        ('加载与兼容', MODEL, r'fail(?:s|ed)? to load|cannot load|can.t load|incompatible|size mismatch|(?:加载模型|模型加载).{0,12}(?:失败|异常|错误|卡住|bug)|不兼容'),
    ],
    '安装与启动': [('安装问题',r'install|安装',r'fail|error|unable|失败|报错'),('启动异常',r'launch|start.?up|启动',r'error|fail|crash|失败|闪退')],
    '工作流': [('保存与复用',r'workflow|工作流',r'sav|reuse|export|import|保存|复用|导入|导出'),('恢复与丢失',r'workflow|工作流',r'restor|recover|lost|missing|丢失|恢复')],
    '稳定性': [('崩溃与卡死',r'crash|hangs|freeze|stuck|崩溃|卡死|闪退',r'.'),('资源不足',r'out of memory|\boom\b|显存不足',r'.')],
    '生成质量': [('清晰度',r'blurry|blurred|low quality|模糊|低质量',r'.'),('失真与伪影',r'artifacts?|distort|变形|伪影',r'.')],
    '创作效率': [('生成耗时',r'generation|sampling|inference|生成|推理',r'slow|latency|time|耗时|慢'),('排队等待',r'queue|队列',r'wait|stuck|slow|等待|卡')],
    '遮罩编辑': [('遮罩操作',r'mask|遮罩|蒙版',r'paint|edit|brush|draw|编辑|画笔'),('局部重绘',r'inpaint|局部重绘',r'.')],
    '提示词': [('提示词复用',r'prompt|提示词',r'history|save|reuse|历史|保存|复用'),('提示词控制',r'prompt|提示词',r'weight|negative|syntax|权重|语法|负面')],
}
INTENTS = [r'模型.{0,6}(?:配置|管理|路径|加载|找不到|识别|目录|兼容)|(?:加载|配置|管理|找不到)模型|lora|model (?:path|config|load)',
           '安装|启动|部署','工作流|workflow','稳定|崩溃|闪退|卡死','生成效果|生成质量|画质','效率|生成速度|耗时','遮罩|重绘','提示词|prompt']
MATCH = {k:[(label,re.compile(a,re.I),re.compile(b,re.I)) for label,a,b in v] for k,v in RULES.items()}
DETAILS = [
    ('配置类型无法识别',re.compile('unknown model config|无法识别模型',re.I)),
    ('额外模型路径',re.compile('extra model paths?|额外模型路径',re.I)),
    ('低秩适配权重加载失败',re.compile(r'loras?.{0,70}(?:fail.{0,15}load|not loaded)|lora加载失败',re.I)),
    ('权重尺寸不匹配',re.compile('size mismatch|尺寸不匹配',re.I)),
    ('模型目录组织',re.compile('subfolder|子文件夹',re.I)),
]
SIGNAL = [('功能请求',re.compile(r'feature request|功能请求|功能建议',re.I)),
          ('异常表述',re.compile(r'error|unknown|fail|bug|cannot|crash|不兼容|异常|报错|失败',re.I))]
QUALITY = '规则线索 · 非原文'

def topic(q):
    return next((name for name,pattern in zip(RULES,INTENTS) if re.search(pattern,q,re.I)),None)

def classify(kind,title,body):
    # Exclude code blocks, stack traces and long log lines.
    parts=[(title or '')[:320].replace('_',' ')]
    for line in re.sub(r'```.*?(?:```|$)','',body or '',flags=re.S).splitlines():
        if not 5<=len(line)<=640 or re.search(r'\\|/|Traceback|File "|^\s*at |^\s*#',line):continue
        parts.extend(re.split(r'[。！？!?]|\.\s',line.replace('_',' ')))
    found={}
    for i,line in enumerate(parts):
        if not line:continue
        for label,a,b in MATCH[kind]:
            if label in found:continue
            ma,mb=a.search(line),b.search(line)
            if ma and mb and (abs(ma.start()-mb.start())<=100 or b.pattern=='.'):
                signal=next((s for s,pat in SIGNAL if pat.search(parts[0]+' '+line)),'主题提及')
                if kind=='模型配置':
                    detail=next((s for s,pat in DETAILS if pat.search(line)),None)
                    if detail:signal+=' · '+detail
                found[label]=(i==0,signal)
        if len(found)==len(MATCH[kind]):break
    return found

@lru_cache(maxsize=32)
def scan(products,lo,hi,kind):
    result={}
    with closing(sources21.read(sources21.dbpath('v2'))) as db:
        for p in products:
            seen=0
            matches=[]
            for day,repo,num,title,body in db.execute(
                'SELECT substr(created_at,1,10),repo,number,title,body FROM l1 WHERE product=? '
                'AND substr(created_at,1,10) BETWEEN ? AND ? ORDER BY created_at DESC,id',(p,lo,hi)):
                seen+=1
                signals=classify(kind,title,body)
                if signals and re.fullmatch(r'[\w.-]+/[\w.-]+',repo):
                    matches.append((day,f'https://github.com/{repo}/issues/{num}',num,signals))
            result[p]=(seen,matches)
    return result

def enrich(r,kind,notes):
    s=r['scope']
    ps=s['products']
    data=scan(tuple(ps),s['from'],s['to'],kind)
    selected={e['url'] for e in r['ev']}
    approved={f"https://github.com/{a['repo']}/issues/{a['number']}":a for a in notes.values()}
    labels=[a for a,_,_ in RULES[kind]]
    profile={}
    ev=[]
    parts=r['parts'][:1]
    for p,(den,hits) in data.items():
        counts=Counter(k for *_,signals in hits for k in signals)
        profile[p]=dict(searchable=den,matched=len(hits),topics={k:counts[k] for k in labels})
        # Rank approved summaries, heading matches and hybrid candidates. Diversify by facet.
        candidates=[]
        for day,url,num,signals in hits:
            for label,(headline,signal) in signals.items():
                score=8*(url in approved)+4*headline+2*(url in selected)+(signal!='主题提及')
                candidates.append((score,day,url,num,label,signal,headline))
        refs=[]
        used=set()
        for _,day,url,num,label,signal,headline in sorted(candidates,reverse=True):
            if label in used or any(x['url']==url for x in ev):continue
            if len(refs)>=max(1,8//len(ps)):break
            used.add(label)
            a=approved.get(url) if headline or url in selected else None
            quote=('标题' if headline else '正文')+'匹配「'+label+'」及「'+signal+'」，请打开原帖核验。'
            e=dict(product=p,day=day,number=num,url=url,label=label,quality=QUALITY,quote=quote)
            if a and a['product']==p and a['created_at'][:10]==day:e.update(quality='经筛查的研究摘要',quote=a['summary'])
            refs.append(len(ev))
            ev.append(e)
        line=(f'可检索 {den:,} 条，命中 {len(hits):,} 条。'+'，'.join(f'{k} {counts[k]}' for k in labels)+'。') if den else '该时间段没有可检索主帖。'
        parts.append([p+' · '+kind,line,refs])
    pool=sum(x['searchable'] for x in profile.values())
    n=sum(x['matched'] for x in profile.values())
    missing=[p for p in ps if not profile[p]['matched']]
    if missing:parts.insert(1,['证据不足','、'.join(missing)+' 缺少同主题证据。请扩大时间范围后复核。',[]])
    if len(ps)>1 and min(v['searchable'] for v in profile.values())*5<max(v['searchable'] for v in profile.values()):
        parts.append(['样本差异','各产品可检索样本量相差超过五倍。仅比较反馈线索，不根据条数推断体验优劣。',[]])
    rows=[dict(label=k,product=p,value=profile[p]['topics'][k] if profile[p]['searchable'] else None,details=[]) for k in labels for p in ps]
    limits='按同段关键词匹配，主帖按主题去重，可跨主题。命中不代表故障或用户占比，未命中不代表没有问题。'
    chart=dict(r['plots'][0],analysis='facets',title=kind+' · 相关主帖数',denominator=pool,represented=n,
               rows=rows,aggregation='分主题去重主帖',limits=[limits],
               dataset_id=hashlib.sha256(json.dumps([s,kind,rows,profile],sort_keys=True).encode()).hexdigest())
    r['plots'].append(chart)
    r.update(profile=profile,parts=parts,ev=ev,chart=chart,limits=limits+' 规则线索仅用于定位，不能代替原帖。',idea='优先核验同一环节的请求和异常，再设计任务验证。')
    r['scope']['topics']=[kind]
    r['summary']=f'共 {sum(r["counts"].values()):,} 条主帖，{pool:,} 条可检索，{n:,} 条匹配「{kind}」。展示 {len(ev)} 条来源。'
    r['activities'].append(f'逐产品核查 {pool} 条可检索主帖，命中 {n} 条，保留 {len(ev)} 条代表来源')
