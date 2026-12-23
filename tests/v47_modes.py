"""No live model, billing or private records."""
from pathlib import Path
from unittest.mock import patch, Mock
import sys,json
root=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(root),str(root/'cloud'),str(root/'outputs/V2')]
import web35 as w

def report():
    return dict(audit=dict(rows=[['private name',7,6]]),parts=[],activities=[],summary='SQL')
hybrid=dict(counts={'private name':0})
for name in ('coverage_check','sample_check','untrusted'):
    def fake(messages,usage,tools):
        assert json.loads(messages[-1]['content'])==[[7,6,0]]
        assert 'private name' not in str(messages)
        return dict(tool_calls=[dict(function=dict(name=name,arguments='{}'))])
    r=report()
    try:w.aggregate_review(r,hybrid,fake,'test')
    except ValueError:assert name=='untrusted' and not r['parts']
    else:assert name!='untrusted' and r['aggregate47']['tool']==name

def run(req,**kw):
    kw['hybrid'].update(hybrid)
    return report()
with patch.object(w,'engine',Mock(fixture=False)) as engine,patch.object(w,'ready'),patch.object(w,'add_candidates'),patch.object(w.hy,'enabled',return_value=True),patch.object(w.hy,'budget',return_value=False) as budget,patch.object(w.hy,'chat') as chat:
    engine.run.return_value={}
    preview=w.handle(dict(model='full_agent',question='统计主帖数量'),'a','b',True)
    assert '混合检索' in preview['approach'] and not budget.called
    engine.run.side_effect=run
    r=w.handle(dict(model='full_agent',question='统计主帖数量'),'a','b',False)
    assert budget.called and not chat.called and '额度' in r['hosted'] and r['summary']=='SQL'
    for bad in ({'skill':{}},{'model':'full_other'}):
        try:w.handle(dict({'model':'full_agent','question':'统计主帖数量'},**bad),'a','b',False)
        except ValueError:pass
        else:raise AssertionError('invalid request accepted')
print('Two-provider gateway: privacy, invalid choices, preview and denied quota OK')
