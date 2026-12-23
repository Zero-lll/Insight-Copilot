"""Offline replay. Published output contains ranks, never source records."""
import datetime, hashlib, json, math, platform, statistics, sys
from pathlib import Path
from collections import Counter
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
sys.path.insert(0,str(HERE.parent/'v41'))

def check(ok):
    if not ok: raise ValueError('Incomplete or inconsistent retrieval archive')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text('utf-8-sig'))
def metrics(r):
    ranks=r['positions']
    n=r['references']
    check(type(n)==int and n>0 and len(ranks)<=n and sorted(set(ranks))==ranks and
          all(type(i)==int and 1<=i<=5 for i in ranks))
    return dict(hit=int(bool(ranks)),precision=len(ranks)/5,recall=len(ranks)/n,rr=1/ranks[0] if ranks else 0)
def replay(rows):
    import pool
    result={}
    keys=set()
    grouped={}
    for r in rows:
        q,m=r['task'],r['mode']
        check((q,m) not in keys and m in pool.ARMS[1:] and q in {f'H{i:02}' for i in range(1,21)})
        keys.add((q,m))
        grouped.setdefault(q,{})[m]=r
    check(len(keys)==80)
    for g in grouped.values():
        check(len({(r['category'],r['references']) for r in g.values()})==1)
    for m in pool.ARMS[1:]:
        group=[g[m] for g in grouped.values()]
        scores=[metrics(r) for r in group]
        result[m]={k:round(statistics.mean(x[k] for x in scores),6) for k in scores[0]}
        result[m].update(hits=sum(x['hit'] for x in scores),failed=sum(r['failed'] for r in group),
            ms=round(statistics.mean(r['ms'] for r in group),6),p95=sorted(r['ms'] for r in group)[18])
        arch=read(ROOT/'outputs/V2/retrieval22/holdout.json')['summary'][m]['all']
        for k in ('hit','precision','recall','rr','ms'):check(result[m][k]==arch[k])
        check(round(result[m]['p95'],3)==arch['p95_ms'] and result[m]['failed']==arch['errors'])
    paired={}
    for m in ('R0','R1','R3'):
        wins=[];losses=[]
        for q,g in sorted(grouped.items()):
            delta=metrics(g['R2'])['hit']-metrics(g[m])['hit']
            if delta:wins.append(q) if delta>0 else losses.append(q)
        n=len(wins)+len(losses)
        p=min(1,2*sum(math.comb(n,i) for i in range(min(len(wins),len(losses))+1))/2**n)
        paired['R2_vs_'+m]=dict(win=wins,loss=losses,tie=20-n,exact_two_sided_p=p)
    return dict(summary=result,paired=paired)

def extract(d):
    check(sha(d/'independent.json')==read(d/'freeze.json')['hashes']['independent.json'])
    tasks={r['task']:r for r in read(d/'independent.json')}
    out=[]
    for line in (d/'holdout.jsonl').read_text('utf8').splitlines():
        r=json.loads(line);t=tasks[r['task']]
        gold=set(r['refs']);ids=r['ids']
        check(gold=={x['issue_id'] for x in t['refs']} and t['category']==r['category'])
        check(len(ids)==len(set(ids))<=5 and (not r['error'] or not ids))
        row=dict(task=r['task'],category=r['category'],mode=r['mode'],references=len(gold),
            positions=[i for i,x in enumerate(ids,1) if x in gold],ms=r['ms'],failed=bool(r['error']))
        check(all(abs(r[k]-v)<1e-8 for k,v in metrics(row).items()))
        out.append(row)
    return out

def candidates(d):
    import pool
    config,groups,keys=pool.load(d)
    blank=pool.sheet(d/'blind.csv',keys,False)
    modes=pool.score(groups)
    overlap=Counter()
    for g in groups.values():
        a,b,c,e=[set(g[m]['urls']) for m in pool.ARMS[1:]]
        overlap.update(both=len(a&b),dense_only_in_fusion=len((b-a)&c),
            lexical_only_in_fusion=len((a-b)&c),outside_top5_union=len(c-a-b),
            fused=len(c),rerank_changed_set=int(c!=e),rerank_changed_order_or_set=int(g['R2']['urls']!=g['R3']['urls']))
    return dict(split=config['split'],snapshot=config['snapshot'],sha256=sha(d/'raw.jsonl'),
        questions=len(groups),pairs=len(keys),pending=sum(not r['relevance'] for r in blank.values()),
        top5_overlap=overlap,arms=modes)
if __name__=='__main__':
    if len(sys.argv)==1:
        data=read(HERE/'replay.json')
        check(replay(data['ranks'])==data['results'])
        print(json.dumps(data['results'],indent=2))
    else:
        legacy,dev,val,out=map(Path,sys.argv[1:])
        rows=extract(legacy)
        obj=dict(date=str(datetime.date.today()),python=platform.python_version(),archive=sha(legacy/'holdout.jsonl'),
            label='AI selected known targets, incomplete relevance; not human ground truth',k=5,skipped=0,
            results=replay(rows),pools=[candidates(dev),candidates(val)],ranks=rows)
        with out.open('x',encoding='utf8') as f:json.dump(obj,f,ensure_ascii=False,indent=2)
