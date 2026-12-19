"""Run after version-blind review. Share scores only; no raw model responses."""
from pack import *
from blind import answer
import math,statistics
w=Path(sys.argv[1]).resolve()
ids={val:key for key,val in read(w/'blind.json').items()}
marks=read(here/'review.json')
ref=read(here/'reference.json')
def equal(a,b):
    return a is b if b is None else type(a) in (float,int) and abs(a-b)<=.0100001
out=[]
for i,k,msgs,docs,(target,delta) in packets(w):
    path=w/'runs'/(i+k+'.json')
    raw=read(path)
    assert raw['prompt']==msgs and raw['model']=='hy4-flash'
    x=answer(path)
    rows=x.get('refs')
    valid=type(rows)==list
    good=0
    seen=set()
    for row in rows if valid else []:
        if not isinstance(row,list) or len(row)!=3:continue
        doc,line,label=row
        if type(doc)!=int or type(line)!=int or doc in seen:continue
        seen.add(doc)
        if label=='S' and line in ref[i].get(str(doc),[]):good+=1
    support=valid and good==len(rows)==len(ref[i])
    counts=x.get('counts')==target
    gap='delta' in x and equal(x['delta'],delta)
    review=marks[ids[i+k]]
    finding=review[0]==1 and all(type(x.get(p))==str and x[p].strip() for p in ['finding','next'])
    out.append(dict(id=i,arm=k,analysis=counts and gap,counts=counts,gap=gap,delta=x.get('delta') if type(x.get('delta')) in (int,float) else None,
        expected=round(delta,4) if delta is not None else None,docs=len(docs),known=len(ref[i]),cited=len(rows) if valid else 0,
        supported=good,evidence=support,conclusion=finding,review=ids[i+k],passed=bool(counts and gap and support and finding),
        elapsed=raw['ms'],tokens=raw['usage'],error=raw.get('error')))
summary={}
for arm in ['old','new']:
    rows=[x for x in out if x['arm']==arm]
    costs=[x['elapsed'] for x in rows]
    counts={key:sum(r[key] for r in rows) for key in ('counts','gap','analysis','docs','known','cited','supported','evidence','conclusion','passed')}
    counts.update(ms=round(statistics.mean(costs),1),p95=max(costs),tokens=[sum(v) for v in zip(*(r['tokens'] for r in rows))],
        with_support=sum(r['evidence'] for r in rows if r['known']),no_support=sum(r['evidence'] for r in rows if not r['known']))
    summary[arm]=counts
print(summary)
for r in out:
    print(r['id'],r['arm'],r['counts'],r['delta'],r['expected'],r['evidence'],r['conclusion'],r['review'])
with Path(sys.argv[2]).open('x',encoding='utf8') as f:
    json.dump(dict(summary=summary,rows=out),f,ensure_ascii=False,indent=2)
