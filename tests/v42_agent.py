"""No external services. Regress weak-side coverage and partial provider outage."""
import sys,json,copy
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/'cloud'),str(ROOT/'outputs/V2')]
from v3 import semantic35 as sem,evidence_report as reports,deepseek42
import web35
from contextlib import nullcontext
from types import SimpleNamespace

docs=[dict(product='A' if i<52 else 'B',url=str(i),day='2025-03-03',number=i,lines=['Test text only']) for i in range(54)]
r=dict(scope=dict(products=['A','B']),ev=docs[:53],audit=dict(rows=[['A',52,52,52],['B',1,1,1]],metrics={}),limits='')
def fetch(db,scope,kind,product,url,number):
    return docs[number]
def chat(msg,usage):
    if not usage[0]:
        usage[0]+=100
        return {'content':json.dumps(dict(rows=[[i,1,'U' if i==2 else 'S'] for i in range(1,9)],next=[]))}
    raise TimeoutError()
with patch.object(sem,'fetch',fetch),patch.object(reports,'fetch',fetch),patch.object(sem,'extra',return_value=docs[53:]) as extra:
    first=sem.initial(None,r,'生成质量')
    assert len(first)==8 and first[1]['product']=='B'
    with patch.object(web35,'engine',SimpleNamespace(read=lambda:nullcontext())),patch.object(web35.hy,'enabled',return_value=True),patch.object(web35.hy,'chat',chat),patch.object(web35.hy,'budget',return_value=True) as budget:
        result=web35.judge(r,'生成质量','a','b')
        assert result and '部分未完成' in result['hosted']
        assert result['audit']['metrics']['有效判读']==8
        assert result['audit']['metrics']['未判']==1
        assert result['audit']['grade']=='证据不足'
        assert extra.call_args.args[-1][0]==2 and len(result['ev'])==7
        assert 'Test text' not in str(result)
        assert budget.call_args.args[1]=='fallback'
        with patch.object(web35.hy,'chat',side_effect=TimeoutError()):
            assert web35.judge(r,'生成质量','a','b') is None
        with patch.object(web35.hy,'budget',return_value=False):
            assert web35.judge(r,'生成质量','a','b') is None
    # One row is missing. Keep the seven other rows, never count the missing one.
    log=dict(docs=first,rows=[(1,'S')]*7,next=[],sent=True)
    rr=reports.apply(None,r,'生成质量',dict(version='test',claim='test',log=[log]))
    assert rr['audit']['metrics']['有效判读']==7 and '部分未完成' in rr['hosted']
archive=json.loads((ROOT/'evaluation/V3/v41/deepseek42.json').read_text('utf8'))
assert {int(k):v for k,v in archive['run42']['predictions'].items()}==deepseek42.EXPECTED
assert sum(sum(c['tokens']) for c in archive['run42']['calls'])==1866
assert not any(x in str(archive) for x in ('api.openai-proxy.org','CLOSEAI_API_KEY','Bearer '))
print('52:1, partial/timeouts, projection, budget and synthetic replay OK')
