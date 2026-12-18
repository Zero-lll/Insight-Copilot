"""Offline replay of the recorded decisions, never call a provider."""
import sys,json
from pathlib import Path
root=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(root),str(Path(sys.argv[1]).resolve())]
import service
from v3.planner import Planner
from v3.research import Research
service.init()
engine=Research(Path(sys.argv[2]).resolve())
def load(p):return json.loads((root/'evaluation/V3'/p).read_text('utf8'))
scores=load('results/planner32.json')['records']
def call(name):return {'tool_calls':[{'function':{'name':name,'arguments':'{}'}}]}
for i,q,a,b,need in load('protocols/planner32.json')['tasks']:
    row=next(x for x in scores if x['id']==i and x['arm']=='hy')
    def replay(messages,usage,tools):
        done=json.loads(messages[1]['content'])['已完成']
        assert list(done)==row['tools'][:len(done)]
        return call((row['tools']+['finish'])[len(done)])
    req={'question':q,'from':a,'to':b}
    pl=Planner(replay)
    result=engine.planned(req,pl,q)
    assert not pl.error and result['dispatch']['tools']==row['tools']
    assert len(result['ev'])==row['refs']
    if i=='M1':assert '展示 7 条来源' in result['summary']
    if i=='M4':assert '14/671' in result['summary'] and '9/677' in result['summary']
    if i=='M3':assert '2026-08' not in result['summary'] and result['plan']['weak']==['Fooocus']
    if i=='M2':assert '2026-08' in result['summary']
    print(i,pl.stop,result['summary'])
for name in ['arbitrary_sql','trend_analysis','finish']:
    pl=Planner(lambda *args:call(name))
    report=engine.planned(req,pl,q)
    assert pl.error=='ValueError' and len(pl.trace)<=1 and '降级' in report['hosted']
print('Offline checks passed')
