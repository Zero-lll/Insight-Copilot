"""Local, masked review of final text only."""
import json,sys,secrets
from pathlib import Path
w=Path(sys.argv[1])
read=lambda p:json.loads(p.read_text('utf8'))
m=w/'masked.json'
if not m.exists():
    keys=sorted(x.stem for x in (w/'runs').glob('T*.json'))
    assert len(keys)==24
    secrets.SystemRandom().shuffle(keys)
    with m.open('x') as f:json.dump({f'B{i:02}':k for i,k in enumerate(keys,1)},f)
for j,k in read(m).items():
    x=read(w/'runs'/(k+'.json')).get('answer',{})
    print(j,k[:2],x.get('finding'),x.get('next'))
