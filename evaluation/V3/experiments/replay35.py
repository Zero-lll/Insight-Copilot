"""Generate a private, read-only A/B/C archive from completed runs without sending any text."""
import json,sys,hashlib
from pathlib import Path
root=Path(__file__).resolve().parents[3]
sys.path[:0]=[str(root),str(Path(sys.argv[1]).resolve())]
import service
from v3.research import Research
from v3.evidence_report import apply
service.init()
engine=Research(Path(sys.argv[2]).resolve())
base,live,out=map(lambda s:Path(s).resolve(),sys.argv[3:6])
if any((p/'.git').exists() for p in (out,*out.parents)):raise ValueError()
out.mkdir(exist_ok=False)
read=lambda p:json.loads(p.read_text('utf8'))
assert hashlib.sha256(engine.path.read_bytes()).hexdigest()==read(live/'config.json')['db']
spec=read(root/'evaluation/V3/protocols/novel34.json')
with engine.read() as db:
    for i,q,a,z,ps,kind,_ in spec['tasks']:
        base_report=read(base/(i+'L.json'))['result']
        x=read(live/(i+'.json'))
        for arm,report in [('A',base_report),('B',apply(db,base_report,kind,x,1)),('C',apply(db,base_report,kind,x,2))]:
            report['hosted']='历史实验 · '+dict(A='规则分析',B='混元首轮',C='混元按需补查')[arm]+' · '+report['hosted']
            assert report['audit']['metrics']['初步命中']==base_report['audit']['metrics']['初步命中']
            assert all(0<=v<len(report['ev']) for _,_,ids in report['parts'] for v in ids)
            with (out/(i+arm+'.json')).open('x',encoding='utf8') as f:json.dump(report,f,ensure_ascii=False)
print('24 report projections checked')
