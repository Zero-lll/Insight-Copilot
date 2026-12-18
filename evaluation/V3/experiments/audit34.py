"""Check real outputs, not just completion flags. No user content exported."""
import json,sys,statistics
from pathlib import Path
folder=Path(sys.argv[1])
def read(p):return json.loads(p.read_text('utf8'))
scores=read(Path(sys.argv[2]))['records']
for arm in 'FLH':
    rows=[r for r in scores if r['arm']==arm]
    assert len(rows)==8
    print(arm, [sum(r['passed'] for r in half) for half in (rows[:4],rows[4:])],sum(len(x['tools']) for x in rows),
          sum(x['calls'] for x in rows),[sum(r['tokens'][j] for r in rows) for j in range(2)],
          statistics.mean(x['ms'] for x in rows),sum(x['sources'] for x in rows))
for n in range(1,9):
    raw=[read(folder/f'N{n}{arm}.json') for arm in 'FLH']
    f,l,h=[x['result'] for x in raw]
    diff=[k for k in ('parts','ev','summary','tables','card','audit','idea','chart','limits') if h.get(k)!=l.get(k)]
    print(n,'H vs L changed fields',diff,'model choices',[c.get('choice') for c in raw[2]['calls']])
