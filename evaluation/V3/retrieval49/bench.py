"""Paired known-source search. Requires a trusted sealed bundle; writes anonymised ranks only."""
from pathlib import Path
import sys,json,hashlib,time,statistics,datetime,platform,math,importlib.util
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
SRC=ROOT/'outputs/V2/retrieval22/__init__.py'
def read(p):return json.loads(p.read_text('utf-8-sig'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def digest(obj):return hashlib.sha256(json.dumps(obj,sort_keys=True,ensure_ascii=False).encode()).hexdigest()
def check(ok,msg):
    if not ok:raise ValueError(msg)
def summarize(rows,mode):
    ranks=[r[mode]['rank'] for r in rows]
    check(all(type(n)==int and 0<=n<=5 for n in ranks),'rank')
    times=sorted(r[mode]['ms'] for r in rows)
    return dict(n=len(rows),hit=sum(bool(n) for n in ranks),mrr=round(statistics.mean(1/n if n else 0 for n in ranks),6),
        errors=sum(bool(r[mode]['error']) for r in rows),mean_ms=round(statistics.mean(times),3),p95_ms=times[math.ceil(.95*len(times))-1])
def select(stats):
    old=stats['R2']
    candidates=[m for m,v in stats.items() if v['hit']>=old['hit'] and v['mrr']>=old['mrr'] and not v['errors']]
    return max(sorted(candidates),key=lambda m:(stats[m]['hit'],stats[m]['mrr']))
def compare(rows,m):
    a,b=[summarize(rows,x) for x in ('R2',m)]
    gain=sum(r[m]['rank']>0 and r['R2']['rank']==0 for r in rows)
    loss=gain+a['hit']-b['hit']
    n=gain+loss
    return dict(win=gain,loss=loss,tie=len(rows)-n,p=round(min(1,2*sum(math.comb(n,k) for k in range(min(gain,loss)+1))/2**n),6),
        gate=b['hit']>a['hit'] and b['mrr']>a['mrr'] and b['p95_ms']<=1.5*a['p95_ms'] and not (a['errors']+b['errors']))
def build(bundle,legacy):
    frozen=read(legacy/'freeze.json')
    for file in ('development.json','independent.json'):
        check(sha(legacy/file)==frozen['hashes'][file],'changed legacy reference file')
    dev=read(legacy/'development.json')
    excluded={x['issue_id'] for t in dev+read(legacy/'independent.json') for x in t['refs']}
    notes=read(bundle/'outputs/V2/sources21/starter.json')['notes']
    proxy=[r for r in notes[4:] if r['id'] not in excluded]
    check(len(dev)==20 and len(notes)==132 and len(set(x['id'] for x in proxy))==len(proxy)==102,'unexpected split')
    return dev,proxy
def run(bundle,legacy,stage,out):
    check(stage in ('dev','proxy'),'stage')
    spec=read(HERE/'protocol.json')
    dev,proxy=build(bundle,legacy)
    inputs=dict(protocol=digest(spec),dev=digest(dev),proxy=digest(proxy),snapshot=spec['snapshot'],
                code=hashlib.sha256(SRC.read_bytes().replace(b'\r\n',b'\n')).hexdigest())
    modes=list(spec['methods'])
    if stage=='proxy':
        baseline=read(HERE/'dev.json')
        check(baseline['inputs']==inputs and baseline['selected']!='R2','missing valid prior selection')
        modes=['R2',baseline['selected']]
    sys.path.insert(0,str(bundle))
    import service,web35
    web35.boot()
    e=web35.engine
    check(sha(e.path)==spec['snapshot'],'wrong snapshot')
    # Load the local candidate source against the unchanged deployed encoder and database.
    loader=importlib.util.spec_from_file_location('candidate49',SRC)
    rr=importlib.util.module_from_spec(loader)
    loader.loader.exec_module(rr)
    rows=[]
    with e.read() as db:
        def scope(p):
            return {'version':'v2','layer':'L1','topics':[],'keyword':'','products':[p],'sources':[e.repos[p]],
                    'from':'2022-08-18','to':'2026-12-17'}
        for mode in modes:rr.retrieve(db,scope('ComfyUI'),'本地预热',mode=mode,k=5)
        for i,t in enumerate(dev if stage=='dev' else proxy):
            if stage=='dev':
                s=t['scope'];q=t['query'];refs={x['issue_id'] for x in t['refs']};p=s['products'][0]
            else:
                p=t['product'];s=scope(p);q=t['summary'];refs={t['id']}
            row=dict(id=t['task'] if stage=='dev' else f'Q{i+1:03}',product=p)
            check(refs<=rr.scope_ids(db,s),'reference outside scope')
            for j in range(len(modes)):
                m=modes[(i+j)%len(modes)]
                start=time.perf_counter()
                error=None;rank=0
                try:
                    hits=rr.retrieve(db,s,q,mode=m,k=5)
                    check(len({x['issue_id'] for x in hits})==len(hits)<=5,'duplicates')
                    for h in hits:
                        check(h['product']==p and h['url'].startswith('https://github.com/'+e.repos[p]+'/issues/') and
                              s['from']<=h['created_at'][:10]<=s['to'],'scope')
                    rank=next((n for n,h in enumerate(hits,1) if h['issue_id'] in refs),0)
                except Exception as exc:error=type(exc).__name__
                row[m]=dict(rank=rank,error=error,ms=round((time.perf_counter()-start)*1000,3))
            rows.append(row)
    stats={m:summarize(rows,m) for m in modes}
    result=dict(date=str(datetime.date.today()),python=platform.python_version(),stage=stage,inputs=inputs,
        local=True,generative_calls=0,skipped=0,stats=stats,rows=rows)
    if stage=='dev':result['selected']=select(stats)
    else:
        result['paired']=compare(rows,modes[-1])
        result['by_product']={p:{m:summarize([r for r in rows if r['product']==p],m) for m in modes} for p in sorted(set(r['product'] for r in rows))}
    with out.open('x',encoding='utf8') as f:json.dump(result,f,ensure_ascii=False,indent=2)
    print(stats,result.get('selected'),result.get('paired'))
if __name__=='__main__':
    run(Path(sys.argv[1]).resolve(),Path(sys.argv[2]),sys.argv[3],Path(sys.argv[4]))
