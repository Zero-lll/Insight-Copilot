"""Interactive, private run only. Credential stays in memory."""
import getpass,hashlib,os,sys,time,json
from pathlib import Path
from pack import packets,protocol
w=Path(sys.argv[1]).resolve()
assert not any((d/'.git').exists() for d in [w,*w.parents])
bundle=Path(sys.argv[2]).resolve()
sys.path[:0]=[str(w/'new'),str(bundle)]
os.environ.pop('IC_PUBLIC_API_KEY',None)
import service,hy_agent,semantic_reader
from v3.semantic35 import RISK
batch=list(packets(w))
assert len(batch)==16 and hy_agent.MODEL=='hy4-flash'
for i,k,m,docs,t in batch:
    for d in docs:
        assert all(not RISK.search(s) and semantic_reader.clean(s)==s for s in d['lines'])
    assert len(json.dumps(m,ensure_ascii=False).encode())<9500
digest=hashlib.sha256(json.dumps([x[:3] for x in batch],ensure_ascii=False).encode()).hexdigest()
print('Batch',digest,flush=True)
if len(sys.argv)==3:sys.exit()
assert sys.stdin.isatty() and digest==sys.argv[4]
out=w/'runs'
out.mkdir(exist_ok=False)
os.environ['IC_ENV']=sys.argv[3]
os.environ['IC_PUBLIC_API_KEY']=getpass.getpass('Temporary credential: ')
if not os.environ['IC_PUBLIC_API_KEY'].startswith('eyJ'):sys.exit(1)
last=total=errors=0
for i,k,msgs,docs,t in batch:
    if total>48000 or errors>=2:break
    time.sleep(max(0,7-time.monotonic()+last))
    usage=[0,0]
    rec=dict(task=i,arm=k,model=hy_agent.MODEL,usage=usage,prompt=msgs)
    last=time.monotonic()
    try:
        rec['raw']=hy_agent.chat(msgs,usage)['content']
    except Exception as ex:
        rec['error']=type(ex).__name__
        errors+=1
    rec['ms']=round((time.monotonic()-last)*1000)
    total+=sum(usage)
    with (out/(i+k+'.json')).open('x',encoding='utf8') as f:json.dump(rec,f,ensure_ascii=False)
    print(i,k,usage,rec['ms'],rec.get('error','returned'),flush=True)
    if 'error' in rec and str(rec['error'])=='RuntimeError':break
os.environ.pop('IC_PUBLIC_API_KEY',None)
