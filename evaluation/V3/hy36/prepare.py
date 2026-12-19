"""Prepare local-only packets in separate processes from the two immutable trees."""
from pathlib import Path
import sys,json,os,hashlib,collections
here=Path(__file__).resolve().parent
spec=json.loads((here/'protocol.json').read_text('utf8'))
bundle,w,arm=sys.argv[1:]
w=Path(w).resolve()
assert not any((p/'.git').exists() for p in [w,*w.parents])
sys.path[:0]=[str(w/arm),str(Path(bundle).resolve())]
for k in ['IC_PUBLIC_API_KEY','IC_PUBLIC_ENABLED']:os.environ.pop(k,None)
import service
service.init()
from v3.research import Research
import v3.semantic35 as sem
import topic_evidence as te
assert Path(sem.__file__).resolve().parent.parent==w/arm
engine=Research()
assert hashlib.sha256(engine.path.read_bytes()).hexdigest()==spec['snapshot']
tasks={}
with engine.read() as db:
 for id,a,z,ps,kind,q,claim,*sub in spec['tasks']:
    r=engine.run(dict(question=q,products=ps,to=z,method='auto',**{'from':a}),arm='live')
    s=r['scope']
    assert s['products']==ps and (s['from'],s['to'])==(a,z) and te.topic(q)==kind
    tables={t.split(' · ')[0]:rows for t,head,rows in r['tables']}
    if sub:
        primary=[[p,k,n,d] for p,k,n,d in tables['产品与子主题'] if k==sub[0]]
        if not primary:
            primary=[[p,sub[0],0,r['profile'][p]['searchable']] for p in ps]
        extra=[row for row in tables.get('共同子主题',[]) if row[0]==sub[0]]
    else:
        primary=[x[1:4] for x in tables['月度明细']]
        extra=tables.get('分期提及率',[])
    refs=sem.initial(db,r,kind)
    # Same existing rule dictionary, separate database scan. No model-derived reference.
    stats=[]
    for p in ps:
        bins=collections.defaultdict(lambda:[0,0])
        for day,title,body in db.execute("select substr(created_at,1,7),title,body from l1 where disposition='eligible' and product=? and substr(created_at,1,10) between ? and ?",(p,a,z)):
            match=te.classify(kind,title,body)
            bins[day][0]+=int(sub[0] in match if sub else bool(match))
            bins[day][1]+=1
        values=[bins[k] for k in sorted(bins)]
        if sub:stats.append([sum(x) for x in zip(*values)])
        else:
            assert len(values)==12
            stats=[[sum(x) for x in zip(*v)] for v in (values[:6],values[6:])]
    x,y=stats
    delta=None if sub and not min(x[0],y[0]) else 100*(y[0]/y[1]-x[0]/x[1])*(-1 if sub else 1)
    tasks[id]=dict(primary=primary,extra=extra,refs=refs,truth=[stats,delta],skills=r.get('analysis36',[]))
    print(id,len(primary),len(extra),len(refs),flush=True)
with (w/(arm+'.json')).open('x',encoding='utf8') as f:json.dump(tasks,f,ensure_ascii=False)
