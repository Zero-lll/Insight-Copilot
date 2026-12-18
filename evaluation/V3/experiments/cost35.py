
"""Separate first-pass failures, final trial and incremental follow-up cost."""
import json,sys
from pathlib import Path
def read(p):return json.loads(p.read_text('utf8'))
prior,out=map(Path,sys.argv[1:3])
ref=read(Path(__file__).resolve().parents[1]/'protocols/review35.json')['rows']
rows=[]
proxy=[]
for i in range(1,9):
    name=f'N{i}.json'
    x=read(out/name)
    if (prior/name).exists():
        old=read(prior/name)
        if any('error' in b for b in old['log']):
            rows.extend(('errors',b) for b in old['log'] if b['sent'])
        else:assert old==x
    for j,e in enumerate(x['log']):
        if e['sent']:rows.append(('supplement' if j else 'first',e))
    a=read(out.parent/'reports'/f'N{i}A.json')
    hits={e['url'] for e in a['ev'] if '待核查候选' not in e['label']}
    proxy.extend(v[0] for v,d in zip(ref[i-1],x['log'][0]['docs'],strict=True) if d['url'] in hits)
print('proxy',len(proxy),proxy.count('S'),proxy.count('C'))
for label in ['first','supplement','errors','total']:
    s=[e for k,e in rows if label=='total' or k==label]
    print(label,len(s),[sum(b['usage'][i] for b in s) for i in range(2)],sum(b['ms'] for b in s))
