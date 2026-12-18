"""Use with private snapshot, context4, prior archive and new private output directory."""
from pathlib import Path
import sys,json,time,hashlib,datetime,os,getpass
root=Path(__file__).resolve().parents[3]
sys.path[:0]=[str(root),str(Path(sys.argv[1]).resolve())]
import service,hy_agent
from v3.research import Research
from v3 import semantic35 as sem
service.init()
engine=Research(Path(sys.argv[2]).resolve())
base=Path(sys.argv[3])
out=Path(sys.argv[4]).resolve()
if any((p/'.git').exists() for p in (out,*out.parents)):raise ValueError()
out.mkdir(exist_ok=False)
def write(k,o):
    with (out/(k+'.json')).open('x',encoding='utf8') as f:json.dump(o,f,ensure_ascii=False,indent=1)
def read(p):return json.loads(p.read_text('utf8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
proto=root/'evaluation/V3/protocols'
old=read(base/'config.json')
assert old['db']==sha(engine.path) and old['protocol']==sha(proto/'novel34.json')
spec=read(proto/'semantic35.json')
tasks=read(proto/'novel34.json')['tasks']
live=len(sys.argv)>5 and sys.argv[5]=='--live'
resume=Path(sys.argv[7]) if live and len(sys.argv)>7 else None
if resume:
    prior=read(resume/'config.json')
    assert prior['db']==old['db'] and prior['live'] and prior['protocol']==sha(proto/'semantic35.json')

write('config',dict(at=datetime.datetime.now().isoformat(),db=old['db'],protocol=sha(proto/'semantic35.json'),source=sha(Path(sem.__file__)),runner=sha(Path(__file__)),model=hy_agent.MODEL,live=live))
def pack(t):
    i,q,a,z,ps,kind,_=t
    raw=read(base/(i+'L.json'))
    r=raw['result']
    s=r['scope']
    assert (s['from'],s['to'],s['products'],raw['request']['question'])==(a,z,ps,q)
    return r
with engine.read() as db:
    for t in tasks:
        r=pack(t)
        docs=sem.initial(db,r,t[5])
        if not live:
            write(t[0],docs)
            print(t[0],len(docs),len(sem.extra(db,r,t[5],[1,1,'样本不足'])))
if not live:sys.exit()
if not sys.stdin.isatty() or hy_agent.MODEL!='hy4-flash':raise RuntimeError()
os.environ['IC_ENV']=sys.argv[6]
os.environ['IC_PUBLIC_API_KEY']=getpass.getpass('Temporary credential: ')
if not os.environ['IC_PUBLIC_API_KEY'].startswith('eyJ'):sys.exit(1)
last=n=cost=errors=0
def chat(msg,usage):
    global last,n,cost
    if n>=16 or cost>50000:raise TimeoutError()
    time.sleep(max(0,7-time.monotonic()+last))
    last=time.monotonic()
    n+=1
    before=usage[:]
    try:return hy_agent.chat(msg,usage)
    finally:cost+=(usage[0]-before[0])*.5+(usage[1]-before[1])*2
for t,claim in zip(tasks,spec['claims'],strict=True):
    if resume and (resume/(t[0]+'.json')).exists():
        previous=read(resume/(t[0]+'.json'))
        if not any('error' in step for step in previous['log']):
            write(t[0],previous)
            continue
    with engine.read() as db:x=sem.study(db,pack(t),t[5],t[1],claim,chat)
    write(t[0],x)
    errors+=sum('error' in e for e in x['log'])
    if errors>=2:sys.exit(2)
print('COMPLETE',flush=True)
