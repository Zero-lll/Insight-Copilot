"""Compute reference from daily totals and a separate row scan. Not semantic gold."""
import collections,json,statistics,math,sys,os
from pathlib import Path
from run import here,root,sha

def ratio(n,d):return 100*n/d if d else None
def same(got,want):
    if want is None:return got is None
    if isinstance(want,float):
        return got is not None and abs(float(str(got).rstrip('%'))-want)<=0.0100001
    return got==want

def reference(db,t,te):
    q=t['req']
    ref={}
    for p in q['products']:
        args=(p,q['from'],q['to'])
        total=db.execute("select sum(n) from totals where product=? and day between ? and ?",args).fetchone()[0] or 0
        docs=db.execute("select substr(created_at,6,2),title,body from l1 where product=? and date(created_at) between ? and ? and disposition='eligible'",args)
        den,hits,labels=[collections.Counter() for _ in range(3)]
        for month,title,body in docs:
            den[int(month)]+=1
            if t['type']=='count':continue
            found=te.classify(t['topic'],title,body)
            if found:hits[int(month)]+=1
            labels.update(found.keys())
        ref[p]=(total,den,hits,labels)
    return ref

def check(t,r,ref):
    if 'error' in r:return False,False
    scope=r['scope']
    audit={x[0]:x[2] for x in r['audit']['rows']}
    basic=(set(scope['products'])==set(ref) and all(scope[k]==t['req'][k] for k in ('from','to'))
           and r['counts']=={p:v[0] for p,v in ref.items()} and audit=={p:sum(v[1].values()) for p,v in ref.items()})
    if not basic or t['type']=='count':return basic,basic
    a,*rest=list(ref)
    _,d,h,L=ref[a]
    want=[]
    if t['type']=='month':
        prefix='月度明细'
        want=[[a,f'2025-{m:02}',h[m] if d[m] else None,d[m]] for m in range(1,13)]
    elif t['type']=='period':
        prefix='分期提及率'
        prev=None
        for start,end in [(1,6),(7,12)]:
            n,den=[sum(c[m] for m in range(start,end+1)) for c in (h,d)]
            rate=ratio(n,den)
            want.append([a,f'2025-{start:02} 至 2025-{end:02}',n if den else None,den,rate,
                         rate-prev if prev is not None and rate is not None else None])
            prev=rate
    else:
        prefix='共同子主题'
        b=rest[0]
        for label in sorted(L.keys() & ref[b][3].keys()):
            first=ratio(L[label],sum(d.values()))
            for p in (a,b):
                den=sum(ref[p][1].values())
                n=ref[p][3][label]
                rate=ratio(n,den)
                want.append([label,p,n,den,rate,first-rate if p!=a else None])
    tables=[rows for title,header,rows in (r.get('tables') or []) if title.startswith(prefix)]
    if not want:return basic,any('未观察到共同子主题' in x[1] for x in r['parts'])
    if len(tables)!=1:return basic,False
    got=tables[0]
    return basic,len(got)==len(want) and all(len(x)>=len(y) and all(same(i,j) for i,j in zip(x,y)) for x,y in zip(got,want))

def main():
    for k in ('IC_PUBLIC_API_KEY','IC_PUBLIC_ENABLED'):os.environ.pop(k,None)
    sys.path[:0]=[str(root),str(Path(sys.argv[1]).resolve())]
    import service,topic_evidence as te
    from v3.research import Research
    service.init()
    e=Research()
    import hashlib
    fingerprint=hashlib.sha256(e.path.read_bytes()).hexdigest()
    tasks=json.loads((here/'tasks.json').read_text('utf8'))['tasks']
    spec={}
    with e.read() as db:
        for task in tasks:spec[task['id']]=reference(db,task,te)
    results=[]
    for path in sys.argv[2:]:
        raw=json.loads((Path(path)/'private.json').read_text('utf8'))
        c=raw['config']
        assert (c['snapshot'],c['tasks'],c['scorer'],c['runner'])==(fingerprint,sha(here/'tasks.json'),sha(here/'score.py'),sha(here/'run.py'))
        scores=[]
        for t in tasks:
            rows=[x for x in raw['rows'] if x['id']==t['id'] and x['repeat']>=0]
            assert [x['repeat'] for x in rows]==[0,1,2]
            checks=[check(t,x['answer'],spec[t['id']],) for x in rows]
            scores.append(dict(id=t['id'],scope=all(x for x,y in checks),passed=all(y for x,y in checks),ms=[x['ms'] for x in rows]))
        times=sorted(statistics.median(x['ms']) for x in scores)
        summary=dict(scope=sum(x['scope'] for x in scores),passed=sum(x['passed'] for x in scores),median_ms=statistics.median(times),p95_ms=times[math.ceil(.95*len(times))-1])
        print(summary, [x['id'] for x in scores if not x['passed']])
        results.append(dict(config=c,summary=summary,scores=scores))
    if len(results)==2:
        with (here/'paired.json').open('x',encoding='utf8') as f:json.dump(results,f,indent=2)
if __name__=='__main__':main()
