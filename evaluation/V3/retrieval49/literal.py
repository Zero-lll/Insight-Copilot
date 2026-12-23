"""Exact mention benchmark, not a relevance benchmark. No material or IDs exported."""
from bench import HERE, SRC, sha, digest, check, read
from pathlib import Path
import sys,importlib.util,statistics,math,datetime,platform,time

def summary(rows,mode):
    pos=[r for r in rows if r['available']]
    neg=[r for r in rows if not r['available']]
    ts=sorted(r[mode]['ms'] for r in rows)
    return dict(n=len(rows),positive=len(pos),empty=len(neg),hit=sum(r[mode]['correct']>0 for r in pos),
        correct=sum(r[mode]['correct'] for r in pos),slots=sum(min(5,r['available']) for r in pos),
        false_alarm=sum(r[mode]['returned']>0 for r in neg),errors=sum(bool(r[mode]['error']) for r in rows),
        mean_ms=round(statistics.mean(ts),3),p95_ms=ts[math.ceil(.95*len(ts))-1])
def main(bundle,out):
    import json
    sys.path.insert(0,str(bundle))
    import service,web35
    web35.boot()
    e=web35.engine
    spec=read(HERE/'literal.json')
    check(sha(e.path)==spec['snapshot'],'snapshot')
    loader=importlib.util.spec_from_file_location('candidate',SRC)
    rr=importlib.util.module_from_spec(loader)
    loader.loader.exec_module(rr)
    sys.modules['retrieval22']=rr
    import strict
    rows=[]
    with e.read() as db:
        for p in sorted(e.repos):
            lo,hi=spec['period']
            s=dict(products=[p],sources=[e.repos[p]],layer='L1',version='v2',keyword='',topics=[],to=hi,**{'from':lo})
            # Python reference independent of the SQL predicate and ranking.
            gold={term:set() for term in spec['terms']}
            for i,t,b in db.execute("select id,title,body from l1 where product=? and repo=? and disposition='eligible' and substr(created_at,1,10) between ? and ?",(p,e.repos[p],lo,hi)):
                text=((t or '')+'\n'+(b or '')).lower()
                for term in gold:
                    if term.lower() in text:gold[term].add(i)
            if not rows:rr.retrieve(db,s,'本地预热',mode='R4')
            for term,ids in gold.items():
                q=spec['query'].format(term)
                r=dict(product=p,term=term,available=len(ids))
                for m in (['R4','R6'] if len(rows)%2==0 else ['R6','R4']):
                    start=time.perf_counter()
                    err=None;correct=returned=0
                    try:
                        hits=strict.retrieve(db,s,q) if m=='R6' else rr.retrieve(db,s,q,mode=m,k=5)
                        check(len({h['url'] for h in hits})==len(hits)<=5 and all(h['product']==p and
                            h['url'].startswith('https://github.com/'+e.repos[p]+'/issues/') and lo<=h['created_at'][:10]<=hi for h in hits),'scope')
                        if m=='R6':check(all(h['issue_id'] in ids and term.lower() in h['quote'].lower() for h in hits),'not exact')
                        returned=len(hits)
                        correct=sum(h['issue_id'] in ids for h in hits)
                    except Exception as e1:err=type(e1).__name__
                    r[m]=dict(returned=returned,correct=correct,ms=round((time.perf_counter()-start)*1000,3),error=err)
                rows.append(r)
    stats={m:summary(rows,m) for m in ('R4','R6')}
    data=dict(date=str(datetime.date.today()),python=platform.python_version(),protocol=digest(spec),source=sha(SRC),strict=sha(HERE/'strict.py'),stats=stats,rows=rows,skipped=0,generative_calls=0)
    with out.open('x',encoding='utf8') as f:json.dump(data,f,ensure_ascii=False,indent=2)
    print(stats)
if __name__=='__main__':main(Path(sys.argv[1]).resolve(),Path(sys.argv[2]))
