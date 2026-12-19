"""Exercise breakage with archived V3.7 row shapes. No networking or scoring."""
from pathlib import Path
import json,sys
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parents[2]))
from v3 import evidence38 as ev
w=Path(sys.argv[1])
read=lambda p:json.loads(p.read_text('utf8'))
pack=read(w/'pack.json')
# Only test the merge contract. No production material is sent.
ev.ev.material=lambda docs:[]
for path in sorted((w/'runs').glob('N*new.json')):
    item=read(path)
    if 'error' not in item:continue
    task=path.stem[:2]
    base=read(path.with_name(task+'old.json'))['answer']
    payload,docs,_,_,pool=pack[task]
    broken=item['logs'][-1]['raw']
    def run(review):
        outcomes=iter([json.dumps(base),review])
        def call(m):
            v=next(outcomes)
            if isinstance(v,Exception):raise v
            return v
        return ev.study(payload,docs,'',lambda p:[d for d in pool[len(docs):] if d['product']==p],call)
    for failure in (broken,TimeoutError()):
        actual=run(failure)
        assert actual['answer']['finding']==base['finding'] and actual['answer']['next']==base['next']
        assert actual['state']!='模型复核完成'
    print(task,'malformed review and timeout preserved baseline text')
