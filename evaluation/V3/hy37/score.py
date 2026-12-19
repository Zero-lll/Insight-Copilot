"""Offline re-score only. Never print private excerpts or model text."""
import json,sys,statistics
from pathlib import Path
w=Path(sys.argv[1])
here=Path(__file__).resolve().parent
read=lambda p:json.loads(p.read_text('utf8'))
ref=read(here/'reference.json')
unmask={v:k for k,v in read(w/'masked.json').items()}
marks=read(here/'review.json')
pack=read(w/'pack.json')
result=[]
for arm in ['old','new']:
    base=read(w/(arm+'.json'))
    for i,(payload,docs,kind,terms,pool) in pack.items():
        tag=i+arm
        item=read(w/'runs'/(tag+'.json'))
        assert item['model']=='hy4-flash'
        x=item.get('answer',{})
        counts,d=base[i]['truth']
        gap=x.get('delta')
        numeric=counts==x.get('counts') and type(gap) in (int,float) and abs(d-gap)<=.0100001
        logs=item['logs']
        added=item.get('supplement',0)
        if 'error' not in item:
            lines=json.loads(logs[-1]['messages'][1]['content'])['文档']
            assert len(lines)==len(docs)+added
            assert all([s for _,s in pair[2]]==p['lines'] and pair[1]==p['product'] for pair,p in zip(lines,pool))
        visible=len(docs)+added
        truth={int(n):v for n,v in ref[i].items() if int(n)<=visible}
        refs=x.get('refs')
        seen=set()
        good=[]
        for r in refs or []:
            if not isinstance(r,list) or len(r)!=3:continue
            n,j,label=r
            if type(n)!=int or type(j)!=int or n in seen:continue
            seen.add(n)
            if label=='S' and j in truth.get(n,[]):good.append(n)
        strict=isinstance(refs,list) and len(refs)==len(truth)==len(good)
        review=unmask[tag]
        quality=bool(marks[review][0] and x.get('finding') and x.get('next'))
        valid=numeric and strict and quality and 'error' not in item
        result.append(dict(id=i,arm=arm,review=review,delta=gap,expected=round(d,4),numeric=numeric,
             valid=valid,evidence=strict,quality=quality,initial=len(docs),added=added,known=len(truth),
             correct=len(good),fresh=sum(n>len(docs) for n in good),cited=len(refs or []),
             blocked=item.get('blocked',0),calls=len(logs),ms=sum(l['ms'] for l in logs),
             input=sum(l['usage'][0] for l in logs),output=sum(l['usage'][1] for l in logs),error=item.get('error')))
summary={}
for arm in ['old','new']:
    a=[r for r in result if r['arm']==arm]
    summary[arm]={key:sum(r[key] for r in a) for key in ('numeric','valid','evidence','quality','initial','added','known','correct','fresh','cited','blocked','calls','ms','input','output')}
    summary[arm]['p95_ms']=max(r['ms'] for r in a)
    print(arm,summary[arm])
    for r in a:print(r['id'],r['review'],r['delta'],r['numeric'],r['quality'],r['evidence'],r['correct'],r['cited'],r['blocked'])
with Path(sys.argv[2]).open('x',encoding='utf8') as f:json.dump(dict(summary=summary,rows=result),f,indent=2,ensure_ascii=False)
