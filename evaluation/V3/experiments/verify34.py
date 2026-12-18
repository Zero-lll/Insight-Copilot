"""Local provenance checks for the narrative review. No reruns or remote requests."""
from pathlib import Path
import json,sys,hashlib
root=Path(__file__).resolve().parents[1]
folder=Path(sys.argv[1])
read=lambda p:json.loads(p.read_text('utf8'))
results=read(root/'results/novel34.json')
assert hashlib.sha256((root/'protocols/novel34.json').read_bytes()).hexdigest()==results['protocol']
doc=(root.parents[1]/'docs/V3/25-复杂研究新题对照.md').read_text('utf8')
records=results['records']
assert len(records)==24
extra=set()
for n in range(1,9):
    def run(k):return read(folder/f'N{n}{k}.json')
    f,l,h=map(run,'FLH')
    assert h['request']==f['request']==l['request']
    assert h['record']['tools']==l['record']['tools']
    for key in ('parts','ev','summary','tables','card','audit','idea','chart','limits'):
        assert h['result'].get(key)==l['result'].get(key)
    for x in (f,l,h):
        rec=x['record']
        assert not rec['error'] and len(rec['tools'])==len(set(rec['tools']))
        assert all(c['choice'] in c['options'] and c['choice'] not in c['state']['已完成'] for c in x['calls'])
        assert all(x['request']['question']==c['state']['目标'] for c in x['calls'])
    def urls(x):return {e['url'] for e in x['result']['ev']}
    assert urls(f)<=urls(h)
    extra.update(urls(h)-urls(f))
assert len(extra)==11 and all(u in doc for u in extra)
print('24 runs, matched scopes, valid tool choices, 11 distinct additional URLs documented')
