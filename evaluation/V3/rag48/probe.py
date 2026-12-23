"""Read-only diagnostic. Only aggregate counts leave the approved local package."""
import sys,json,datetime,time,math,platform,statistics
from pathlib import Path
from unittest.mock import patch
from audit import HERE,read,sha,check

def measure(db,base,kind,docs):
    from v3 import semantic35 as sem
    scope=base['scope']
    check(len(docs)<=8 and len({x['url'] for x in docs})==len(docs))
    for x in docs:
        check(sem.fetch(db,scope,kind,x['product'],x['url'],x['number'])==x)
    return [sum(x['product']==p for x in docs) for p in scope['products']]

def run(bundle,out,paired=False,year=None):
    spec=read(HERE/'protocol.json')
    if year:
        check(paired and year in read(HERE/'followup.json')['years'])
        spec.update({'from':f'{year}-01-01','to':f'{year}-12-31'})
    sys.path[:0]=[str(bundle)]
    import service,web35 as w
    from v3 import semantic35 as sem
    import socket
    def blocked(*a,**kw):raise RuntimeError('network disabled')
    with patch.object(socket.socket,'connect',blocked),patch.object(w.hy,'chat',blocked),patch.object(w,'Transport',blocked):
        w.boot()
        check(sha(w.engine.path)==spec['snapshot'])
        import retrieval22 as rr
        import rag22
        rows=[]
        with w.engine.read() as db:
            for i,ps in enumerate(spec['pairs']):
                for j,(kind,q) in enumerate(spec['queries'].items()):
                    row=dict(id='P%dQ%d'%(i+1,j+1))
                    rows.append(row)
                    def intercept(base,theme,*args):
                        scope=base['scope']
                        check(kind==theme and set(scope['products'])==set(ps))
                        check(scope['from']>=spec['from'] and scope['to']<=spec['to'])
                        docs=sem.initial(db,base,kind)
                        row.update(products=scope['products'],period=[scope['from'],scope['to']],
                            hybrid=base['retrieval47']['counts'],all_candidates=len(base['ev']),
                            live47=measure(db,base,kind,docs))
                        if paired:
                            from refill import supplement
                            phrase=' '.join(sem.TERMS[kind]) if year else q
                            start=time.perf_counter()
                            more,calls=supplement(db,base,kind,phrase,docs,rr.retrieve,sem)
                            row['extra_ms']=round((time.perf_counter()-start)*1000,3)
                            row['extra_calls']=calls
                            row['refill48']=measure(db,base,kind,more)
                            if year and calls:
                                row['eligible_docs']={}
                                for p,n in zip(row['products'],row['live47']):
                                    if n:continue
                                    posts=db.execute("select url,number from l1 where disposition='eligible' and product=? and substr(created_at,1,10) between ? and ?",(p,*row['period'])).fetchall()
                                    count=sum(bool(sem.fetch(db,scope,kind,p,u,num)) for u,num in posts)
                                    row['eligible_docs'][p]=[len(posts),count]
                        return None
                    try:
                        req={'model':'full_agent','products':ps,'question':q,'from':spec['from'],'to':spec['to']}
                        with patch.object(w,'judge',intercept),patch.object(w,'dynamic',blocked):
                            w.handle(req,'local','offline',False)
                        check('live47' in row and (not paired or 'refill48' in row))
                    except Exception as e:
                        row['error']=type(e).__name__
                        print(row['id'],type(e).__name__,flush=True)
        result=dict(date=str(datetime.date.today()),python=platform.python_version(),protocol=sha(HERE/'protocol.json'),
            files={p.name:sha(p) for p in [Path(w.__file__),Path(sem.__file__),Path(rr.__file__).parent/'__init__.py',bundle/'v3/research.py']},
            encoder=rag22.MODEL,model_calls=0,skipped=0,failed=sum('error' in r for r in rows),n=len(rows),rows=rows)
        for arm in spec['arms'][:2 if paired else 1]:
            result[arm]=dict(both=sum(all(r.get(arm,[0])) for r in rows),docs=sum(sum(r.get(arm,[])) for r in rows))
        if paired:
            result['policy_sha']=sha(HERE/'refill.py')
            if year:result.update(year=year,followup=sha(HERE/'followup.json'))
            times=sorted(r['extra_ms'] for r in rows if 'extra_ms' in r)
            result['overhead']=dict(calls=sum(r.get('extra_calls',0) for r in rows),n=len(times),
                mean_ms=round(statistics.mean(times),3) if times else None,p95_ms=times[math.ceil(.95*len(times))-1] if times else None)
        with out.open('x',encoding='utf8') as f:json.dump(result,f,ensure_ascii=False,indent=2)
        print({k:v for k,v in result.items() if k not in ('rows','files')})
        check(result['failed']==0)
if __name__=='__main__':run(Path(sys.argv[1]).resolve(),Path(sys.argv[2]),'--paired' in sys.argv,int(sys.argv[-1]) if '--year' in sys.argv else None)
