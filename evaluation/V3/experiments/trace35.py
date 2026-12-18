
"""Preserve failures and ordinal decisions; omit actual material and IDs."""
import json,sys
from pathlib import Path
read=lambda p:json.loads(p.read_text('utf8'))
before,after,out=map(Path,sys.argv[1:4])
runs=[]
for src in [before,after]:
    for path in sorted(src.glob('N?.json')):
        rec=read(path)
        if src==after and (before/path.name).exists() and rec==read(before/path.name):continue
        runs.append(dict(id=path.stem,version=rec['version'],stages=[{k:v for k,v in e.items() if k!='docs'}|dict(n=len(e['docs'])) for e in rec['log']]))
assert sum(s['sent'] for r in runs for s in r['stages'])==12
with out.open('x',encoding='utf8') as f:
    json.dump(dict(configs=[read(p/'config.json') for p in [before,after]],runs=runs),f,ensure_ascii=False,indent=1)
