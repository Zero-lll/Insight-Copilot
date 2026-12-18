"""Private one-shot IC-N34. Only frozen goals and aggregate tool observations reach HY4."""
import sys,os,json,hashlib,time,getpass,datetime
from pathlib import Path
root=Path(__file__).resolve().parents[3]
sys.path[:0]=[str(root),str(Path(sys.argv[1]).resolve())]
import service,hy_agent,topic_evidence as te
from v3.planner import Planner
from v3.router33 import AutoPlanner
from v3.research import Research
from backend.scope import Stop
service.init()
engine=Research(Path(sys.argv[2]).resolve())
out=Path(sys.argv[3]).resolve()
if any((p/'.git').exists() for p in [out,*out.parents]):raise ValueError()
out.mkdir(exist_ok=False)
protocol=root/'evaluation/V3/protocols/novel34.json'
tasks=json.loads(protocol.read_text('utf8'))['tasks']
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(k,x):
    with (out/(k+'.json')).open('x',encoding='utf8') as f:json.dump(x,f,ensure_ascii=False,indent=1)
config=dict(at=datetime.datetime.now().isoformat(),model=hy_agent.MODEL,protocol=sha(protocol),db=sha(engine.path),context=sha(engine.context),
    source={p.name:sha(p) for p in [*sorted((root/'v3').glob('*.py')),Path(hy_agent.__file__),Path(te.__file__),Path(__file__)]})
write('config',config)
for _,_,a,z,ps,kind,_ in tasks:te.scan(tuple(ps),a,z,kind)
if not sys.stdin.isatty() or hy_agent.MODEL!='hy4-flash':raise RuntimeError()
os.environ['IC_ENV']=sys.argv[4]
os.environ['IC_PUBLIC_API_KEY']=getpass.getpass('Temporary credential: ')
if not os.environ['IC_PUBLIC_API_KEY'].startswith('eyJ'):sys.exit(1)
last=0
errors=cost=requests=0
def chat(*args):
    global requests
    if requests>=16 or cost>60000 or errors>=2:raise TimeoutError()
    requests+=1
    return hy_agent.chat(*args)
for j,task in enumerate(tasks):
    i,q,a,z,ps,kind,need=task
    req={'question':q,'products':ps,'from':a,'to':z}
    for arm in ['FLH','LHF','HFL'][j%3]:
        if arm=='H' and last:time.sleep(max(0,16-time.monotonic()+last))
        pl=Planner() if arm=='F' else AutoPlanner(chat if arm=='H' else None)
        start=time.monotonic()
        if arm=='H':last=start
        try:r=engine.planned(req,pl,q)
        except Exception as ex:
            r={}
            pl.error=type(ex).__name__
        ms=round((time.monotonic()-start)*1000)
        if arm=='H':
            errors+=int(bool(pl.error and pl.calls))
            cost+=pl.usage[0]*.5+pl.usage[1]*2
        rec=dict(id=i,arm=arm,ms=ms,error=pl.error,tokens=pl.usage,calls=len(pl.calls),tools=[t['tool'] for t in pl.trace])
        write(i+arm,dict(record=rec,result=r,trace=pl.trace,calls=pl.calls,request=req))
        print(i,arm,ms,len(pl.calls),pl.error,flush=True)
print('COMPLETE',flush=True)
