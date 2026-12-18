"""Paired routing test on an authorized private snapshot. No production writes."""
from pathlib import Path
import hashlib,json,sys,os,time,getpass,datetime,re
root=Path(__file__).resolve().parents[3]
sys.path[:0]=[str(root),str(Path(sys.argv[1]).resolve())]
from v3.planner import Planner,TOOLS,PROMPT
from v3.research import Research
import service,hy_agent
auto='--auto33' in sys.argv
if auto:from v3.router33 import AutoPlanner
service.init()
engine=Research(Path(sys.argv[2]).resolve())
out=Path(sys.argv[3]).resolve()
if any((p/'.git').exists() for p in [out,*out.parents]):raise ValueError()
out.mkdir(exist_ok=False)
protocol=root/'evaluation/V3/protocols/planner32.json'
spec=json.loads(protocol.read_text('utf8'))
real=len(sys.argv)>4 and sys.argv[4]=='--free-trial'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def score(task,r,pl):
    i,q,lo,hi,need=task
    ps=['ComfyUI','Fooocus'] if 'Fooocus' in q else ['ComfyUI']
    with engine.read() as d:
        totals={p:d.execute('select sum(n) from totals where product=? and day between ? and ?',(p,lo,hi)).fetchone()[0] for p in ps}
        refs=all(lo<=x['day']<=hi and x['product'] in ps and d.execute("select 1 from l1 where url=? and product=? and substr(created_at,1,10)=? and disposition='eligible'",(x['url'],x['product'],x['day'])).fetchone() for x in r['ev'])
    rows=r.get('tables',[])
    tests=dict(trend=r.get('monthly',False) and sum(x['value'] or 0 for x in r['chart']['rows'])==r['audit']['metrics']['初步命中'] and any('环比' in h for _,h,_ in rows),
        alert=bool(r.get('opportunities')) and any('前三月 ' in h and ids for h,_,ids in r['parts']),
        counter=any('反例与替代解释'==h for h,_,ids in r['parts']),
        opportunity=bool(r.get('proposal') and r.get('card',{}).get('refs')),
        cross=any(title.startswith('产品与子主题') and set(x[0] for x in data)==set(ps) for title,h,data in rows),
        gap=r['plan'].get('weak')==['Fooocus'] and any('弱侧补查' in h for h,_,_ in r['parts']),
        status=any(h=='引用状态核验' for h,_,_ in r['parts']),
        event=any(t.startswith('更新前后') and [(x[3],x[4]) for x in vals]==[(14,671),(9,677)] for t,_,vals in rows))
    checks={x:tests[x] for x in need}
    checks.update(scope=r['counts']==totals and (r['scope']['from'],r['scope']['to'])==(lo,hi),refs=refs,normal=not pl.error)
    return checks

def write(path,value):path.write_text(json.dumps(value,ensure_ascii=False,indent=1),encoding='utf8')
info=dict(at=datetime.datetime.now().isoformat(),model=hy_agent.MODEL,protocol=sha(protocol),snapshot=sha(engine.path),
          source={p.name:sha(p) for p in [*sorted((root/'v3').glob('*.py')),Path(hy_agent.__file__)]},
          prompt=PROMPT,tools=TOOLS,live=real)
if auto:
    info['routing_protocol']=sha(protocol.with_name('router33.json'))
    info['runner']=sha(Path(__file__))
write(out/'config.json',info)
def request(task):
    _,q,a,z,_=task
    return {'question':q,'from':a,'to':z}
for task in spec['tasks']:
    engine.run(request(task),arm='live',preview=True)
import topic_evidence as te
for task in spec['tasks']:
    q=task[1]
    te.scan(('ComfyUI','Fooocus') if 'Fooocus' in q else ('ComfyUI',),task[2],task[3],'模型配置')
last=0
if real:
    if not sys.stdin.isatty():raise RuntimeError('interactive credential only')
    print('AWAIT_CREDENTIAL',flush=True)
    os.environ['IC_ENV']=sys.argv[5]
    os.environ['IC_PUBLIC_API_KEY']=getpass.getpass('Temporary credential: ')
    if not os.environ['IC_PUBLIC_API_KEY'].startswith('eyJ'):sys.exit('missing temporary credential')
runs=[]
failed=0
for j,task in enumerate(spec['tasks']):
    for arm in (['fixed'] if not real and not auto else ['fixed','hy'] if j%2==0 else ['hy','fixed']):
        if arm=='hy' and real:
            time.sleep(max(0,16-(time.monotonic()-last)))
            last=time.monotonic()
        start=time.monotonic()
        if auto and arm=='hy':arm='auto'
        pl=(AutoPlanner if arm=='auto' else Planner)(hy_agent.chat if real and arm!='fixed' else None)
        r=engine.planned(request(task),pl,task[1])
        ms=round(1000*(time.monotonic()-start))
        checks=score(task,r,pl)
        record=dict(id=task[0],arm=arm,passed=all(checks.values()),checks=checks,tools=[x['tool'] for x in pl.trace],calls=len(pl.calls),
            tokens=pl.usage,ms=ms,reason=pl.error,stop=pl.stop,refs=len(r['ev']))
        if auto:
            record.update(route=r['dispatch']['mode'],selected=r['dispatch'].get('selected_by'))
        write(out/(task[0]+arm+'.json'),dict(record=record,task=task,result=r,calls=pl.calls,trace=pl.trace))
        runs.append(record)
        write(out/'scores.json',runs)
        print(record['id'],arm,record['passed'],record['tools'],pl.usage,pl.error,ms,flush=True)
        if arm!='fixed' and pl.error:
            failed+=1
            if pl.error in ('RuntimeError','TimeoutError') or failed>=2:sys.exit('stopped at error limit')
        if sum(x['tokens'][0]*.5+x['tokens'][1]*2 for x in runs)>70000:sys.exit('local estimate cap')
print('COMPLETE',flush=True)
