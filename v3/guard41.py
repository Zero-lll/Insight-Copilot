"""Fail closed on an unbound scope. The model can propose, never author, facts."""
from datetime import date
from . import evidence38 as old, strategy

def validated(payload):
    ps=payload['产品顺序']
    lo,hi=payload['时间']
    data=payload['明细']
    if date.fromisoformat(lo)>date.fromisoformat(hi) or len(ps)!=len(set(ps)):
        raise ValueError('scope')
    period=payload['类别']=='期间'
    if period:
        months=list(strategy.months(lo,hi))
        if len(ps)!=1 or len(months)!=12 or not all(full for _,full in months) or [r[0] for r in data]!=[m for m,_ in months]:
            raise ValueError('months')
    elif (payload['类别']!='竞品' or len(ps)!=2 or [r[0] for r in data]!=ps
          or len({r[1] for r in data})!=1):
        raise ValueError('pair')
    for row in data:
        n,den=row[-2:]
        if len(row)!=(3 if period else 4) or type(n)!=int or type(den)!=int or not 0<=n<=den:
            raise ValueError('denominator')
    checked=old.stats(payload)
    if any(r[-1]==0 for r in data):checked['delta']=None
    return checked

def bind(report,payload,kind,db):
    """Rebuild rows from the server's eligible scan, not from model supplied totals."""
    import topic_evidence as te
    scope=report['scope']
    ps=scope['products']
    if ps!=payload['产品顺序'] or [scope['from'],scope['to']]!=payload['时间'] or te.topic(report['q'])!=kind or not kind:
        raise ValueError('scope')
    validated(payload)
    data=te.scan(tuple(ps),scope['from'],scope['to'],kind)
    if payload['类别']=='竞品':
        topic=payload['明细'][0][1]
        if topic not in {x[0] for x in te.RULES[kind]}:raise ValueError('topic')
        rows=[[p,topic,sum(topic in tags for *_,tags in data[p][1]),data[p][0]] for p in ps]
    else:
        rows=[[x['month'],x['n'] or 0,x['den']] for x in strategy.trend_analysis(db,scope,kind,data)[ps[0]]]
    if rows!=payload['明细']:raise ValueError('unbound counts')

def study(payload,docs,prompt,lookup,chat,*,confirmed=None):
    """confirmed is optional independent local review, keyed by claim and exact line content."""
    checked=validated(payload)
    ps=payload['产品顺序']
    lo,hi=payload['时间']
    def valid(d):
        return (isinstance(d['lines'],list) and d['product'] in ps and lo<=d['day']<=hi and date.fromisoformat(d['day'])
                and d['lines'] and all(type(s)==str and s.strip() for s in d['lines']))
    if not all(valid(d) for d in docs):raise ValueError('document scope')
    if len({d['url'] for d in docs})!=len(docs):raise ValueError('duplicate source')
    def supplement(product):
        return [d for d in lookup(product) if valid(d) and d['product']==product]
    try:
        raw=old.study(payload,docs,prompt,supplement,chat)
    except (ValueError,KeyError,TypeError,IndexError,AttributeError,TimeoutError,OSError,RuntimeError) as ex:
        raw=dict(pool=docs,issues=[type(ex).__name__],supplement=0)
    pool=raw['pool']
    issues=list(raw['issues'])
    base=raw.get('base',{})
    audited=raw.get('state')=='模型复核完成'
    if not audited:issues.append('复核未完成')
    if raw.get('unjudged'):issues.append('逐帖判断缺失或冲突')
    proposals=[];refs=[];sources=[]
    votes={i:(j,c) for i,j,c in raw.get('verified',[])}
    for i,j,c in base.get('refs',[]):
        if not audited or votes.get(i)!=(j,c):
            issues.append('逐帖判断不一致或缺行')
            if i not in votes and not audited:votes[i]=(j,c)
    for i,(j,c) in votes.items():
        doc=pool[i-1]
        item=dict(document=i,product=doc['product'],day=doc['day'],url=doc['url'],line=j,direction=c)
        if i in raw.get('unjudged',[]):
            proposals.append(item)
            continue
        key=(payload['待核主张'],doc['product'],doc['day'],doc['url'],j,doc['lines'][j-1])
        if (confirmed or {}).get(key)==c:
            refs.append([i,j,c]);sources.append(item)
        else:proposals.append(item)
    if proposals:issues.append('方向待独立核查，不作直接引用')
    if any({x['direction'] for x in sources if x['product']==p}=={'S','C'} for p in ps):
        issues.append('同一产品有相反证据，不能概括')
    labels=ps if len(ps)==2 else ['前六个月','后六个月']
    desc='，'.join(f'{p} {n}/{d}' if d else f'{p} 无覆盖' for p,(n,d) in zip(labels,checked['counts']))
    delta=checked['delta']
    diff='缺月、无覆盖或竞品一侧零命中，不计算差值' if delta is None else (
        ('后期减前期' if len(ps)==1 else '首款减次款')+f' {delta:+.2f} 个百分点')
    finding=f"{lo} 至 {hi} · {'、'.join(ps)}。规则命中/可检索主帖为{desc}。{diff}。"
    if len(ps)==2 and len({s['product'] for s in sources})<2:issues.append('未取得双侧直接证据，不能概括共性')
    if refs:
        finding+='独立复核记录：'+'；'.join(f"{x['product']} 帖 {x['document']} 第 {x['line']} 行"+('支持' if x['direction']=='S' else '反驳')+'待核主张' for x in sources)+'。'
    if not refs:issues.append('仅统计事实，原始主张待核查')
    advice='按产品回查操作、版本和插件环境，在同一配置下复现并记录成功次数与失败步骤。'
    return dict(answer=dict(**checked,finding=finding,next=advice,refs=refs),pool=pool,
                sources=sources,pending=proposals,issues=sorted(set(issues)),claim=payload['待核主张'],
                state='待核查' if issues else '已绑定证据',fallback=bool(issues),supplement=raw['supplement'])
