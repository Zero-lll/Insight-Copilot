"""Offline regression on a sealed snapshot. No network or model calls."""
from pathlib import Path
import sys
import json
import os

sys.path.insert(0,str(Path(sys.argv[1]).resolve()))
os.environ.pop('IC_PUBLIC_ENABLED',None)
import service
import topic_evidence as te
import hy_agent

service.init()
question='对比 ComfyUI 和 Fooocus 的模型配置痛点与差异'
packet={'question':question,'from':'2025-12-19','to':'2026-12-18','products':['ComfyUI','Fooocus']}
r=service.run(packet,'a'*64,'b'*64)
assert sum(r['counts'].values())==2535
assert r['chart']['analysis']=='facets'
assert r['chart']['denominator']==2418 and r['chart']['represented']==55
assert not hy_agent.missing_products(r)
assert not {4180,4236,16335}.intersection(e['number'] for e in r['ev'])
assert all(e['product'] in packet['products'] and packet['from']<=e['day']<=r['scope']['to'] for e in r['ev'])
assert len(set(e['url'] for e in r['ev']))==len(r['ev'])
assert all(hy_agent.eligible(e) for e in r['ev'])
for row in r['chart']['rows']:
    assert row['value']==r['profile'][row['product']]['topics'][row['label']]
assert hy_agent.missing_products(dict(r,ev=[e for e in r['ev'] if e['product']=='Fooocus']))==['ComfyUI']
assert te.classify('模型配置','Startup failed','loading model')=={}
assert 'private_marker' not in json.dumps(te.classify('模型配置','unknown model config private_marker',''))
print('PASS scoped facets, denominators, exclusions, evidence, privacy and missing side')
