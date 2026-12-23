"""Build only inspectable observations. No raw completion, no inferred marketplace rankings."""
import copy
from collections import Counter
from .semantic35 import DIRECTIONS,TERMS,fetch,study

def apply(db,base,kind,result,depth=2):
    if depth not in (1,2):raise ValueError()
    r=copy.deepcopy(base)
    s=r['scope']
    logs=result['log'][:depth]
    refs=[]
    parts=[]
    labels=Counter()
    per={p:Counter() for p in s['products']}
    stages={p:Counter() for p in per}
    seen=set()
    for step,entry in enumerate(logs):
        for idx,d in enumerate(entry['docs']):
            # Rejoin the sealed database even for archived runs, never trust returned text.
            live=fetch(db,s,kind,d['product'],d['url'],d['number'])
            if not live or d!=live or d['url'] in seen:raise ValueError('source mismatch')
            seen.add(d['url'])
            stage=stages[d['product']]
            stage['extra' if step else 'first']+=1
            stage['sent']+=int(entry['sent'])
            line,label=entry['rows'][idx] if idx<len(entry['rows']) else (0,'?')
            if not entry['sent'] or type(label)!=str or label not in DIRECTIONS or type(line)!=int or not 1<=line<=len(d['lines']):
                labels['?']+=1
                continue
            labels[label]+=1
            per[d['product']][label]+=1
            if label not in ('S','C'):continue
            e={k:d[k] for k in ('product','day','number','url')}
            e.update(label=DIRECTIONS[label],quality='混元片段判断 · 需复核',
                     quote=d['lines'][line-1])
            refs.append(e)
            parts.append([e['product']+' · '+e['label']+' · '+('补查' if step else '首轮'),e['quote'],[len(refs)-1]])
    n=sum(labels.values())
    failed=bool(labels['?']) or any('error' in x or 'retrieval_error' in x for x in logs)
    path='仅首轮判读'
    if depth==2:
        path='未触发补查'
        if logs[0]['next']:
            i,j,reason=logs[0]['next']
            path=('程序补查 · ' if logs[0].get('local_gap') else '模型补查 · ')+f"{reason}，在 {s['products'][i-1]} 范围检索「{TERMS[kind][j-1]}」，新增 {sum(len(e['docs']) for e in logs[1:])} 条候选材料"
    headline=[]
    for p,c in per.items():
        line=f"{p} 有 {c['S']} 条支持、{c['C']} 条反例"
        if not c['S']+c['C']:line=p+' 缺少直接证据'
        elif c['S'] and c['C']:line+='，需分场景验证'
        headline.append(line)
    r['summary']='待核问题：'+result['claim']+'。'+'；'.join(headline)+'。'
    if failed:r['summary']='判读或补查未完成。'+r['summary']
    # Never carry over stale rule inferences or stale reference offsets.
    for k in ('card','opportunities','proposal','headline','dispatch','semantic'):r.pop(k,None)
    r['ev']=refs
    r['parts']=[['核验范围',f"原报告 {len(base['ev'])} 条来源，首轮通过片段筛查 {len(logs[0]['docs'])} 条。"+path+'。',[]],
                *parts,['结论边界','反例只说明该场景未复现。未观察到不等于不存在，也不能据此推断版本改善。',[]]]
    r['activities']=['权限与片段筛查',path,'回查原文位置和产品范围']
    r['hosted']='混元片段核验 · '+('部分未完成' if failed else '样本观察')
    r['idea']='按失败环节和环境分别复现支持与反例，回查帖子讨论。' if refs else '扩大时间范围或调整子主题后再验证。'
    checks={'创作效率':'固定硬件、图像尺寸与步数，分别记录排队时间和推理耗时',
            '遮罩编辑':'固定输入图与遮罩，记录重绘是否中断和选区外变化',
            '提示词':'固定模型与种子，保存并重开提示词，核对文本和权重是否一致',
            '生成质量':'固定模型与种子，对照原始输出与后处理结果，复核模糊或伪影'}
    weak=[p for p,c in per.items() if c['S']+c['C']<2]
    r['test']=checks[kind]+'。'
    r['parts'].append(['验证建议',r['test'],[]])
    if weak:
        r['parts'].append(['优先补证','、'.join(weak)+' 的直接材料不足两条，请扩大时间范围或回查原帖，不作产品排名。',[]])
    r['limits']='仅限抽取的主帖片段，不作产品排名。'+r['limits']
    r['plan']=dict(version=result['version'],method='语义证据核验',steps=[],stop=path)
    r['limits']='图表仅描述原数据库和规则命中，不代表本次片段判断。'+r['limits']
    if 'retrieval47' in base:
        # Sources include rule/planner candidates as well as the hybrid ranking.
        sources=Counter(d['product'] for d in base['ev'])
        table=[]
        for p,c in per.items():
            stage=stages[p]
            sent=stage['sent']
            valid=sum(c.values())
            table.append([p,base['retrieval47']['counts'][p],sources[p],stage['first'],
                          stage['extra'],sent,valid,sent-valid,c['S'],c['C'],c['N'],c['U']])
            if not (stage['first']+stage['extra']):
                r['parts'].append(['材料缺口',p+' 没有通过筛查的片段。请扩大时间范围或查原帖，不能据此认定没有问题。',[]])
            elif not valid:
                r['parts'].append(['判读缺口',p+' 有候选片段，但没有有效判读。请复查原帖或稍后重试。',[]])
        r['tables']=[['证据从哪里来', ['产品','检索候选','合并来源','首轮入选','补查入选','送审','有效','送审未判','支持','反例','无关','信息不足'],table],*r.get('tables',[])]
    a=r['audit']
    a['grade']='证据不足' if failed or any(c['S']+c['C']<2 for c in per.values()) else '样本观察'
    a['advice']='只引用明确支持或反例，主题命中和证据方向分开统计。'
    for row in a['rows']:
        c=per[row[0]]
        row[4:]=[sum(c.values()),c['S']+c['C'],c['S']+c['C']]
    a['metrics']={k:v for k,v in a['metrics'].items() if k in ('数据库主帖','筛选记录','可检索','初步命中')}
    a['metrics'].update(首轮来源=len(base['ev']),候选材料=n,送审材料=sum(len(e['docs']) for e in logs if e['sent']),有效判读=n-labels['?'],支持=labels['S'],反例=labels['C'],
        无关=labels['N'],信息不足=labels['U'],未判=labels['?'],报告引用=len(refs),模型请求=sum(int(e['sent']) for e in logs))
    return r

def investigate(engine,base,kind,approved_question,claim,metered_chat):
    """Trusted callers supply pre-authorized goals, never the raw visitor prompt."""
    with engine.read() as db:
        result=study(db,base,kind,approved_question,claim,metered_chat)
        return apply(db,base,kind,result),result
