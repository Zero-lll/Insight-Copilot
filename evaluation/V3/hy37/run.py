import sys,json,time,os,getpass,hashlib
from pathlib import Path
here=Path(__file__).resolve().parent
read=lambda p:json.loads(p.read_text('utf8'))
w=Path(sys.argv[1]).resolve()
assert not any((p/'.git').exists() for p in [w,*w.parents])
sys.path[:0]=[str(w/'new'),str(Path(sys.argv[2]).resolve())]
os.environ.pop('IC_PUBLIC_API_KEY',None)
import service,hy_agent
service.init()
from v3 import evidence37 as ev
from v3.research import Research
engine=Research()
spec=read(here/'protocol.json')
assert hashlib.sha256(engine.path.read_bytes()).hexdigest()==spec['snapshot']
prompt=read(here.parent/'hy36/protocol.json')['prompt']
a,b=[read(w/(arm+'.json')) for arm in ['old','new']]
pack={}
for task,terms in zip(spec['tasks'],spec['queries']):
    i,start,end,ps,kind,q,claim,*sub=task
    x=a[i]
    assert x==b[i]
    docs=x['refs'][:4]
    payload=dict(问题=q,类别='竞品' if sub else '期间',产品顺序=ps,时间=[start,end],待核主张=claim,
        明细列='产品 子主题 命中 可检索' if sub else '月份 命中 可检索',明细=x['primary'],文档=ev.material(docs))
    if x['extra']:
        payload['辅助列']='子主题 产品 命中 可检索 率% 首减本款百分点' if sub else '产品 期间 命中 可检索 率% 后减前百分点'
        payload['辅助']=x['extra']
    with engine.read() as db:
        others=[d for p in ps for d in ev.search(db,x['scope'],kind,p,terms,{d['url'] for d in docs})[:2//len(ps)]]
    pool=docs+others
    ev.material(pool)
    pack[i]=(payload,docs,kind,terms,pool)
    if len(sys.argv)==3:
        print(i,len(docs),x['truth'])
        for n,d in enumerate(pool,1):print(n,d['product'],d['lines'])
digest=hashlib.sha256(json.dumps([pack,prompt],ensure_ascii=False).encode()).hexdigest()
print(digest,flush=True)
if len(sys.argv)==3:
    with (w/'pack.json').open('x',encoding='utf8') as f:json.dump(pack,f)
    sys.exit()
assert digest==sys.argv[4] and hy_agent.MODEL=='hy4-flash' and sys.stdin.isatty()
out=w/'runs'
resume='--remaining' in sys.argv
out.mkdir(exist_ok=resume)
if resume:assert {p.stem for p in out.glob('*.json')}=={f'N{i}{arm}' for i in range(1,4) for arm in ('old','new')}
os.environ['IC_ENV']=sys.argv[3]
os.environ['IC_PUBLIC_API_KEY']=getpass.getpass('Temporary credential: ')
assert os.environ['IC_PUBLIC_API_KEY'].startswith('eyJ')
errors=0
total=sum(sum(l['usage']) for p in out.glob('*.json') for l in read(p)['logs'])
last=0
for n,(i,(payload,docs,kind,terms,pool)) in enumerate(pack.items()):
    for arm in (['new','old'] if n%2 else ['old','new']):
        if resume and n<3:continue
        if errors>=2:sys.exit(2)
        logs=[]
        def ask(msg):
            global last,total
            if len(logs)>=3 or total>=48000:raise RuntimeError('limit')
            time.sleep(max(0,7-time.monotonic()+last))
            last=time.monotonic()
            usage=[0,0]
            rec=dict(messages=msg,usage=usage)
            logs.append(rec)
            try:
                rec['raw']=hy_agent.chat(msg,usage)['content']
                return rec['raw']
            finally:
                rec['ms']=round(1000*(time.monotonic()-last))
                total+=sum(usage)
        item=dict(id=i,arm=arm,logs=logs,model=hy_agent.MODEL)
        try:
            if arm=='new':
                item.update(engine.verify_claim(a[i],payload,docs,prompt,kind,terms,ask))
                assert item['supplement']<=2
            else:item['answer']=ev.decode(ask(ev.messages(prompt,payload)))
        except Exception as ex:
            item['error']=type(ex).__name__
            if not resume or not isinstance(ex,ValueError):errors+=1
        with (out/(i+arm+'.json')).open('x',encoding='utf8') as f:json.dump(item,f)
        print(i,arm,len(logs),total,item.get('error','ok'),flush=True)
        if item.get('error')=='RuntimeError':sys.exit(3)
os.environ.pop('IC_PUBLIC_API_KEY',None)
