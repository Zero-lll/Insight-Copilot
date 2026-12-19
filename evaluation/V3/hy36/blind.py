"""Show only de-identified findings for version-blind review, never publish raw replies."""
from pack import *
from secrets import SystemRandom
sys.path.insert(0,str(here.parents[2]))
from v3.semantic35 import RISK

def answer(path):
    raw=read(path).get('raw','').strip()
    try:
        obj=json.loads(raw.removeprefix('```json').removeprefix('```').removesuffix('```').strip())
        if not isinstance(obj,dict):return {}
        return obj
    except (ValueError,TypeError):return {}

def show(w):
    batch=list(packets(w))
    SystemRandom().shuffle(batch)
    ids={f'J{n:02}':i+k for n,(i,k,*_) in enumerate(batch,1)}
    with (w/'blind.json').open('x',encoding='utf8') as f:json.dump(ids,f)
    for n,(i,k,*_) in enumerate(batch,1):
        x=answer(w/'runs'/(i+k+'.json'))
        out=' '.join(str(x.get(key,'')) for key in ['finding','next'])
        print(f'J{n:02}',i,out if not RISK.search(out) else 'review locally')
if __name__=='__main__':show(Path(sys.argv[1]))
