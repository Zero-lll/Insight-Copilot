"""Scoped SQL analysis and common-window feedback comparison."""
from contextlib import closing
from datetime import date
import re
import sources21
from backend.scope import Stop
from dual22 import agent

TOPICS={
 '稳定性反馈':('crash','freeze','freezing','hangs','not responding','崩溃','卡死'),
 '生成效果反馈':('blurry','artifacts','distorted','poor quality','模糊','畸变','偏色'),
 '创作效率反馈':('slow','batch processing','reuse workflow','queue time','耗时','批处理','复用')}
LABELS=('反馈量对比','年度趋势','竞品对比',*TOPICS)

def run(req,totals,chart):
    label=req['skill']
    ps=req.get('products',[])
    if label not in LABELS or type(ps)!=list or not all(type(x)==str for x in ps) or len(ps)>6 or len(set(ps))!=len(ps): raise ValueError()
    with closing(sources21.read(sources21.dbpath('v2'))) as db:
        bounds={p:(a,b) for p,a,b in db.execute('select product,min(day),max(day) from totals group by product')}
        ps=ps or list(bounds)
        if not set(ps)<=bounds.keys():raise ValueError()
        compare=label=='竞品对比' or label in TOPICS
        if label=='竞品对比' and len(ps)<2:raise Stop('clarify','请选择至少两款产品。')
        low,high=(max,min) if compare else (min,max)
        lo=low(bounds[p][0] for p in ps)
        hi=high(bounds[p][1] for p in ps)
        if req.get('from'):lo=max(lo,date.fromisoformat(req['from']).isoformat())
        if req.get('to'):hi=min(hi,date.fromisoformat(req['to']).isoformat())
        if lo>hi:raise Stop('clarify','时间范围没有交集，请调整日期。')
        counts,groups,pool=totals(tuple(ps),lo,hi)
        if not sum(counts.values()):raise Stop('insufficient','所选范围没有主帖。')
        topics=list(TOPICS) if label=='竞品对比' else [label] if compare else []
        matrix=[];ev=[];parts=[]
        for p in ps:
            den=0
            hits={k:0 for k in topics}
            refs=[]
            if compare:
                for day,repo,num,title,body in db.execute('select substr(created_at,1,10),repo,number,title,body from l1 where product=? and substr(created_at,1,10) between ? and ? order by created_at desc,id',(p,lo,hi)):
                    den+=1
                    text=((title or '')+' '+(body or '')).lower()
                    for k in topics:
                        if not any(t in text for t in TOPICS[k]):continue
                        hits[k]+=1
                        if hits[k]==1 and not any(x["product"]==p and x["number"]==num for x in ev) and re.fullmatch(r'[\w.-]+/[\w.-]+',repo):
                            refs.append(len(ev))
                            ev.append(dict(product=p,day=day,number=num,label=k,quality='仅链接',quote='命中主题词，需核验上下文。',url=f'https://github.com/{repo}/issues/{num}'))
            vals=[f'{hits[k]} / {den} · {hits[k]/den:.1%}' if den else '无样本' for k in topics]
            matrix.append([p,counts[p],*vals])
            parts.append([p,f'主帖 {counts[p]} 条。'+'；'.join(k+' '+v for k,v in zip(topics,vals)),refs])
    scope={'products':ps,'from':lo,'to':hi,'sources':['GitHub Issues'],'topics':topics,'keyword':'','layer':'L1'}
    plots=[chart(scope,counts,groups,x) for x in (False,True)]
    skill='compare' if compare else 'visualization'
    rules=agent.engine.registry()[skill]
    limits='GitHub 主帖数不代表用户数或满意度。首尾年可能不完整。'
    if compare:
        limits+='主题为标题或正文子串命中，每帖每主题计一次，可跨主题。分母为该产品可检索主帖，不代表故障率。图表展示范围总量。'
        parts.append(['匹配词表','；'.join(k+'：'+'、'.join(TOPICS[k]) for k in topics),[]])
    return dict(q=label,title=label,hosted='只读分析 · '+('统一日期范围' if compare else '主帖统计'),scope=scope,counts=counts,
        activities=[rules['goal'],'核算产品和日期范围','核对统计分母'],ev=ev,parts=parts,plots=plots,chart=plots[int(label=='年度趋势')],
        summary=f'所选范围共 {sum(counts.values()):,} 条主帖，其中 {pool:,} 条可检索。',idea='',test='按产品核对样本量及来源，再验证差异。',limits=limits,
        matrix=[['产品','主帖量',*topics],*matrix])
