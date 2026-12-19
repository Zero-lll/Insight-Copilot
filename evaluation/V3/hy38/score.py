"""No extra model calls. Only aggregate diagnostics leave the private workspace."""
from pathlib import Path
import sys,json
here=Path(__file__).resolve().parent
w=Path(sys.argv[1])
read=lambda p:json.loads(p.read_text('utf8'))
labels=read(here/'reference.json')
blind={v:k for k,v in read(w/'masked.json').items()}
marks=read(here/'review.json')
pack=read(w/'pack.json')
out=[]
summary={}
for arm in ['v36','v37','v38']:
    base=read(w/(arm+'.json'))
    for q,(body,docs,kind,terms,pool) in pack.items():
        raw=read(w/'runs'/(q+arm+'.json'))
        assert raw['model']=='hy4-flash'
        logs=raw['logs']
        x=raw.get('answer',{})
        counts,d=base[q]['truth']
        gap=x.get('delta')
        numeric=x.get('counts')==counts and 'delta' in x and (gap is None if d is None else type(gap) in (float,int) and abs(gap-d)<=.0100001)
        refs=x.get('refs')
        cc=x.get('counts')
        complete=bool(isinstance(cc,list) and len(cc)==2 and all(type(pair)==list and len(pair)==2 for pair in cc)
             and 'delta' in x and isinstance(refs,list) and all(isinstance(x.get(k),str) and x[k].strip() for k in ('finding','next')))
        # Use the exact ordered evidence sent to synthesis, not the size of the candidate pool.
        active=docs
        if 'error' not in raw:
            data=json.loads(logs[-1]['messages'][1]['content'])
            if arm=='v38' and x==raw.get('base') and not raw.get('state','').startswith('模型复核完成'):
                data=body
            mapping={(doc['product'],tuple(doc['lines'])):doc for doc in pool}
            active=[mapping[p,tuple(line for _,line in lines)] for _,p,lines in data['文档']]
        ids=[pool.index(doc)+1 for doc in active]
        truth={int(n):v for n,v in labels[q].items() if int(n) in ids}
        good=set()
        seen=set()
        for r in refs or []:
            if type(r)!=list or len(r)!=3:continue
            idx,j,c=r
            if type(idx)!=int or not 1<=idx<=len(ids) or idx in seen:continue
            seen.add(idx)
            n=ids[idx-1]
            if c=='S' and type(j)==int and j in truth.get(n,[]):good.add(n)
        evidence=bool(isinstance(refs,list) and len(refs)==len(truth)==len(good))
        review=blind[q+arm]
        quality=bool(marks[review][0])
        rec=dict(id=q,arm=arm,review=review,complete=complete,numeric=numeric,evidence=evidence,quality=quality,
           passed=bool(complete and numeric and evidence and quality),correct=len(good),cited=len(refs or []),
           expected=round(d,4) if d is not None else None,delta=gap,initial=len(docs),added=len(active)-len(docs),
           known=len(truth),potential=len(labels[q]),fresh=sum(i>len(docs) for i in good),
           state=raw.get('state'),unjudged=len(raw.get('unjudged',[])),error=raw.get('error'),
           calls=len(logs),ms=sum(l['ms'] for l in logs),input=sum(l['usage'][0] for l in logs),output=sum(l['usage'][1] for l in logs))
        out.append(rec)
    a=out[-8:]
    summary[arm]={k:sum(r[k] for r in a) for k in ('complete','numeric','evidence','quality','passed','correct','cited','initial','added','known','potential','fresh','calls','ms','input','output')}
    summary[arm]['p95_ms']=max(r['ms'] for r in a)
    print(arm,summary[arm])
    for r in a:print(r['id'],r['review'],''.join('+' if r[k] else '-' for k in ('complete','numeric','evidence','quality')),r['correct'],r['cited'],r['state'] or '',r['error'] or '')
with Path(sys.argv[2]).open('x',encoding='utf8') as f:json.dump(dict(summary=summary,rows=out),f,ensure_ascii=False,indent=2)
