"""Usage: python -m retrieval22.bench baseline | regression | seal | holdout"""
from .freeze import P,write,digest
from . import retrieve
from sources21 import dbpath,read
import json,statistics,sys,datetime,time,math,sqlite3,contextlib
from pathlib import Path
MODES=['R0','R1','R2','R3']
def info(f):return json.loads((P/f).read_text(encoding='utf8'))
def stamp():return datetime.datetime.now().astimezone().isoformat()
def fingerprints():
    return {k:digest(v) for k,v in [('retriever',P/'__init__.py'),('scorer',P/'bench.py'),('scope',P.parent/'backend/engine.py'),('embedding',P.parent/'rag22/__init__.py'),('protocol',P/'freeze.json'),('index',P.parent/'runtime/rag22/v2/ready.json')]}
def summarize(rows):
    def metric(vals):
        m=dict(n=len(vals),errors=sum(bool(v.get('error')) for v in vals))
        for name in ['hit','recall','precision','rr','ms']:
            m[name]=round(statistics.mean(v[name] for v in vals),6)
        m['p95_ms']=round(sorted(v['ms'] for v in vals)[math.ceil(len(vals)*.95)-1],3)
        return m
    return {mode:{tag:metric([r for r in rows if r['mode']==mode and tag in ('all',r['category'])]) for tag in ['all','keyword','error','semantic','implicit','cross']} for mode in sorted({r['mode'] for r in rows})}
def score(db,t,mode,eligible):
    s=t['scope'];refs={r['issue_id'] for r in t['refs']}; assert refs<=eligible
    t0=time.perf_counter();error=None;found=[]
    try:
        rows=retrieve(db,s,t['query'],mode=mode,k=5)
        end=time.perf_counter()
        for r in rows:
            a=db.execute("select * from l1 where id=? and product=? and repo=? and disposition='eligible'",(r['issue_id'],s['products'][0],s['sources'][0])).fetchone()
            pos=r['offset'];q=r['quote']
            assert a and a['id'] in eligible and a['url']==r['url'] and s['from']<=a['created_at'][:10]<=s['to'] and a[r['field']][pos:pos+len(q)]==q
            found.append(a['id'])
        assert len(set(found))==len(found)<=5
    except Exception as exc:
        end=time.perf_counter();error=type(exc).__name__;found=[]
    rank=[i for i,k in enumerate(found,1) if k in refs]
    return dict(task=t['task'],category=t['category'],mode=mode,ids=found,refs=sorted(refs),hit=int(bool(rank)),precision=len(rank)/5,recall=len(rank)/len(refs),rr=1/rank[0] if rank else 0,ms=round(1000*(end-t0),4),error=error)
def main(stage):
    import rag22
    protocol=info('freeze.json')
    assert stage in ['baseline','regression','seal','holdout']
    assert protocol['data']==digest(dbpath('v2'))
    assert all(digest(P/n)==h for n,h in protocol['hashes'].items())
    base=fingerprints()
    if stage=='seal':
        dev=info('regression.json')
        assert dev['code']==base
        group={k:v['all'] for k,v in dev['summary'].items()}
        candidates=[k for k,v in group.items() if v['ms']<=3000 and not v['errors']]
        best=max(candidates,key=lambda k:(group[k]['rr'],group[k]['hit'],group[k]['recall'],-group[k]['ms']))
        return write('selected.json',dict(timestamp=stamp(),mode=best,code=base,development_scores=group))
    if stage=='holdout':assert info('selected.json')['code']==base
    tasks=info('independent.json' if stage=='holdout' else 'development.json')
    eligible=rag22.ids('v2')
    assert all(r['issue_id'] in eligible for t in tasks for r in t['refs'])
    rag22.vector('v2','warmup',eligible,5)
    rows=[];started=stamp()
    with contextlib.closing(read(dbpath('v2'))) as db,(P/(stage+'.jsonl')).open('x',encoding='utf8') as log:
        db.row_factory=sqlite3.Row
        for n,t in enumerate(tasks):
            for i in range(4):
                r=score(db,t,MODES[(n+i)%4],eligible)
                print(json.dumps(r),file=log,flush=True);rows.append(r)
            print(t['task'],flush=True)
    result=summarize(rows)
    print({k:v['all'] for k,v in result.items()})
    write(stage+'.json',dict(started=started,end=stamp(),summary=result,code=base,cost=0))
if __name__=='__main__':main(sys.argv[1])

