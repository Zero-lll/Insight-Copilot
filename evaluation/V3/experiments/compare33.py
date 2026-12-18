
"""Summarize frozen paired runs without copying raw reports or credentials."""
import json,sys,hashlib
from pathlib import Path
base=Path(__file__).resolve().parents[1]
read=lambda p:json.loads(p.read_text('utf8'))
run=Path(sys.argv[1])
dst=base/'results/router33.json'
info=read(run/'config.json')
old=read(base/'results/planner32.json')
assert info['live'] and old['live']
assert all(info[k]==old[k] for k in ['model','snapshot','protocol','tools','prompt'])
spec=base/'protocols/router33.json'
assert hashlib.sha256(spec.read_bytes()).hexdigest()==info['routing_protocol']
mapping=read(spec)['map']
need={i:{mapping[x] for x in keys} for i,*_,keys in read(base/'protocols/planner32.json')['tasks']}
records=read(run/'scores.json')
assert len(records)==8 and {(x['arm'],x['id']) for x in records}=={(arm,i) for arm in ['auto','fixed'] for i in need}
def summary(rows):
    return dict(passed=sum(x['passed'] for x in rows),tools=sum(len(x['tools']) for x in rows),
        extra=sum(sum(t not in need[x['id']] for t in x['tools']) for x in rows),
        repeated=sum(len(x['tools'])-len(set(x['tools'])) for x in rows),
        calls=sum(x['calls'] for x in rows),tokens=sum(sum(x['tokens']) for x in rows),
        mean_ms=sum(x['ms'] for x in rows)/len(rows))
info['records']=records
info['compare']={arm:summary([x for x in (old['records'] if arm=='hy' else records) if x['arm']==arm]) for arm in ['hy','fixed','auto']}
def urls(i,arm):return {x['url'] for x in read(run/(i+arm+'.json'))['result']['ev']}
info['same_sources']={i:urls(i,'fixed')==urls(i,'auto') for i in need}
print(info['compare'],info['same_sources'])
with dst.open('x',encoding='utf8') as f:json.dump(info,f,ensure_ascii=False,indent=2)

