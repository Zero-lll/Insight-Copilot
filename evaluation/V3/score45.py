"""Aggregate only. Original lines and per-Issue identifiers stay in the private run directory."""
import json,sys
from pathlib import Path
from paired45 import digest,spec
runs=json.loads(Path(sys.argv[1]).read_text('utf8'))
assert len(runs)==8 and all(r['protocol']==digest(spec) for r in runs)
summary={}
for model in spec['arms']:
    same=[r for r in runs if r['model']==model]
    assert len(same)==4
    totals=dict(passed=sum(r['passed'] for r in same),mean_ms=sum(r['ms'] for r in same)/4,
        tokens=[sum(r['tokens'][i] for r in same) for i in (0,1)],extra_refs=sum(r['extra_refs'] for r in same))
    for name in ('模型请求','送审材料','有效判读','未判','支持','反例','无关','信息不足'):
        totals[name]=sum(r['metrics'][name] for r in same)
    summary[model]=totals
common=agree=total=0
for qid,*_ in spec['tasks']:
    a,b=[r for r in runs if r['qid']==qid]
    assert a['model']!=b['model'] and a['first_hash']==b['first_hash'] and a['counts']==b['counts']
    x,y=({row[1]:row[4] for row in run['records'] if row[0]==0} for run in (a,b))
    assert x.keys()==y.keys()
    valid=[k for k in x if '?' not in (x[k],y[k])]
    common+=len(valid)
    total+=len(x)
    agree+=sum(x[k]==y[k] for k in valid)
out=dict(summary=summary,first=dict(both_valid=common,matched=agree,total=total),
    results=[{k:v for k,v in r.items() if k not in ('records','first_hash')} for r in runs])
print(json.dumps(out,ensure_ascii=False,indent=2))
