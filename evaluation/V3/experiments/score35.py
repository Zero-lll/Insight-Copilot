"""Export aggregate checks, never excerpts. Audited on the original private archive."""
from pathlib import Path
from collections import Counter
import sys,json,hashlib
root=Path(__file__).resolve().parents[1]
live,dry,dest=map(Path,sys.argv[1:4])
def read(p):return json.loads(p.read_text('utf8'))
ref=read(root/'protocols/review35.json')['rows']
more=read(root/'protocols/supplement35.json')['rows']
info=read(live/'config.json')
assert info['live'] and info['protocol']==hashlib.sha256((root/'protocols/semantic35.json').read_bytes()).hexdigest()
results=[]
for n,(primary,secondary) in enumerate(zip(ref,more,strict=True),1):
    key=f'N{n}'
    x=read(live/(key+'.json'))
    a=x['log'][0]
    assert a['docs']==read(dry/(key+'.json'))
    assert len(primary)==len(a['docs'])
    assert len(secondary)==sum(len(b['docs']) for b in x['log'][1:])
    def score(log):
        gold=set();pred=set();verified=set();seen=set()
        c=Counter()
        for batch,standard in zip(log,[primary,secondary]):
            for j,(d,t) in enumerate(zip(batch['docs'],standard,strict=True)):
                assert d['url'] not in seen
                seen.add(d['url'])
                line,label=batch['rows'][j] if j<len(batch['rows']) else (0,'?')
                c['docs']+=1
                c['valid']+=int(label!='?')
                c['exact']+=int(t[0]==label)
                if t[0] in 'SC':
                    gold.add((d['product'],t[0]))
                    c['clear']+=1
                if label in 'SC':
                    pred.add((d['product'],label))
                    c['assertions']+=1
                    if label==t[0] and str(line) in t[1:]:
                        verified.add((d['product'],label))
                        c['verified']+=1
                    else:c['unsupported']+=1
        c.update({'groups':len(gold),'supported_groups':len(verified)})
        return dict(c,pass_direction=gold==verified==pred and not c['unsupported'] and c['docs']==c['valid'] and not any('error' in b or 'retrieval_error' in b for b in log))
    base=score([a])
    full=score(x['log'])
    results.append(dict(id=key,B=base,C=full,choice=a['next'],tokens=x['tokens'],calls=sum(int(b['sent']) for b in x['log']),ms=x['ms'],elapsed_first_ms=a.get('ms',0),
                        errors=[v for b in x['log'] for k,v in b.items() if k.endswith('error')]))
    print(key,base['pass_direction'],full['pass_direction'],a['next'],len(secondary),[b['rows'] for b in x['log']])
for arm in 'BC':
    c=Counter()
    for x in results:c.update(x[arm])
    print(arm,dict(c))
print('calls',sum(x['calls'] for x in results),'tokens',[sum(x['tokens'][j] for x in results) for j in range(2)])
info['results']=results
with dest.open('x',encoding='utf8') as f:json.dump(info,f,ensure_ascii=False,indent=1)
