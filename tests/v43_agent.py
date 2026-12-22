"""Offline provider boundary, fallback, budget and data minimization."""
from pathlib import Path
from unittest.mock import patch
import tempfile,sys,json
root=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(root),str(root/'cloud'),str(root/'outputs/V2')]
from v3 import fixture41,local43
from v3.router33 import COUNTER,IDEA
import web35
e,_,_=fixture41.build()
q='对比工作流子主题差异，核查反例、状态并提出建议'
req=dict(question=q,products=['InvokeAI','ComfyUI'],model='agent')
sent=[]
def fake(messages,usage,tools):
    sent.append(json.dumps([messages,tools],ensure_ascii=False))
    assert all(s not in sent[-1] for s in [q,'InvokeAI','ComfyUI','http://','https://','2025-'])
    usage[0]+=30
    return {'tool_calls':[{'function':{'name':COUNTER,'arguments':'{}'}}]}
web35.ready.set()
with patch.object(web35,'engine',e),patch.object(web35.hy,'enabled',return_value=True),patch.object(web35.hy,'budget',return_value=True) as budget,patch.object(web35.hy,'chat',side_effect=fake):
    web35.workspace(req.copy(),'client','network',True)
    web35.workspace(dict(req,question='主帖数量'),'client','network',False)
    assert not sent and not budget.called
    d=web35.workspace(req.copy(),'client','network',False)['dispatch']
    assert d['selected_by'][1]=='混元' and d['decisions'][0]['selected']==COUNTER and budget.call_count==2,d
    with patch.object(web35.hy,'chat',side_effect=TimeoutError):
        d=web35.workspace(req.copy(),'client','network',False)['dispatch']
        assert d['error']=='TimeoutError' and set(d['selected_by'])=={'本地'} and IDEA in d['tools']
with tempfile.TemporaryDirectory() as folder,patch.object(local43,'Meter',return_value=fake):
    ledger=Path(folder)/'limits.db'
    def planner():return local43.LocalPlanner(None,ledger).session()
    d=e.run(dict(req,question='对比工作流子主题差异，提出建议'),'live',selector=(planner(),'DeepSeek'))['dispatch']
    assert 'DeepSeek' in d['selected_by'] and COUNTER in d['tools'],d
    call=planner()
    for _ in range(40-d['calls']):call([], [0,0], [])
    try:planner()([], [0,0], [])
    except RuntimeError as ex:assert str(ex)=='local limit'
    else:raise AssertionError('daily limit')
import os
with patch.object(web35,'engine',e),patch.object(web35.hy,'enabled',return_value=True),patch.object(web35.hy,'budget',return_value=True) as budget,patch.object(web35,'Transport',return_value=fake),patch.dict(os.environ,IC_DEEPSEEK_KEY='unit-test-only'):
    def ds():
        return web35.workspace(dict(req,model='deepseek'),'client','network',False)
    result=ds()
    assert 'DeepSeek' in result['dispatch']['selected_by'] and budget.call_count==2
    assert 'unit-test-only' not in json.dumps(result)
    n=len(sent)
    with patch.object(web35.hy,'budget',return_value=False):
        assert ds()['dispatch']['error'] and len(sent)==n
    with patch.object(web35,'Transport',return_value=lambda *args: (_ for _ in ()).throw(TimeoutError())):
        assert ds()['dispatch']['error']=='TimeoutError'
    os.environ.pop('IC_DEEPSEEK_KEY')
    assert not web35.deepseek_enabled() and ds()['dispatch']['error'] and len(sent)==n
    try:web35.workspace(dict(req,model='deepseek',endpoint='invalid'),'client','network',False)
    except ValueError:pass
    else:raise AssertionError('override accepted')
print('43/44 provider contracts OK (offline)')
