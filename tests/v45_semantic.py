"""No model access. Fixed regression, conditional supplement, fail-closed public projection."""
import sys,os,json
from pathlib import Path
from unittest.mock import patch
from types import SimpleNamespace
from contextlib import nullcontext
root=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(root),str(root/'cloud'),str(root/'outputs/V2')]
from v3 import fixture41,semantic35 as sem,evidence_report as rep
from v3.router33 import GAP,COUNTER
from v3.provider44 import Transport
import web35
e,_,_=fixture41.build()
def bad(*args):raise AssertionError('explicit order must be enforced locally')
q='对比模型配置子主题差异，遇到证据缺口先补查，再核查反例和状态'
req=dict(question=q,products=['InvokeAI','ComfyUI'])
r=e.run(req,'live',selector=(bad,'DeepSeek'))
d=r['dispatch']
assert d['tools'].index(GAP)<d['tools'].index(COUNTER) and not d['calls'],d
with patch('http.client.HTTPSConnection') as conn:
    response=conn.return_value.getresponse.return_value
    response.status=200
    for reason in ['length','stop']:
        response.read.return_value=json.dumps(dict(usage=dict(prompt_tokens=25,completion_tokens=3),choices=[dict(finish_reason=reason,message={})])).encode()
        try:Transport('fake')([], [0,0], ['tool'])
        except ValueError as ex:assert str(ex)==('truncated' if reason=='length' else 'missing tool selection')
        else:raise AssertionError()
        body=json.loads(conn.return_value.request.call_args.args[2])
        assert body['tool_choice']=='required' and body['thinking']['type']=='disabled'
docs=[dict(product='A',url='source'+str(i),day='2025-03-03',number=i,lines=['Synthetic mask failed privately']) for i in (0,1)]
base=dict(scope=dict(products=['A']),q='private question',ev=docs[:1],audit=dict(rows=[['A',2,2,2]],metrics={}),limits='')
def fetch(db,scope,kind,product,url,number):return docs[number]
def talk(messages,usage):
    payload=json.loads(messages[1]['content'])
    assert 'private question' not in str(messages) and 'source0' not in str(messages)
    usage[0]+=1
    return {'content':json.dumps({'rows':[[1,1,'S' if usage[0]==1 else 'C']],'next':[1,3,'缺少反例']})}
with patch.object(sem,'fetch',fetch),patch.object(rep,'fetch',fetch),patch.object(sem,'extra',return_value=docs[1:]),patch.object(web35,'engine',SimpleNamespace(read=lambda:nullcontext())),patch.object(web35.hy,'enabled',return_value=True),patch.object(web35.hy,'budget',return_value=True),patch.object(web35,'Transport',return_value=talk),patch.dict(os.environ,IC_DEEPSEEK_KEY='test'):
    report=web35.judge(base,'遮罩编辑','anon','network',True)
    assert report['verification45']['provider']=='DeepSeek'
    assert len(report['ev'])==2 and '1 条支持、1 条反例' in report['summary']
    assert report['audit']['metrics']['模型请求']==2 and 'Synthetic' not in str(report)
    assert '混元' not in str(report) and '模型补查' in str(report)
    assert sem.parse('{"rows":[[1,1,"S"],[1,1,"C"]]}',docs,['A'],[])[0]==[(0,'?'),(0,'?')]
    with patch.object(web35,'Transport',return_value=bad):
        assert web35.judge(base,'遮罩编辑','anon','network',True) is None
print('V4.5 offline sequencing, truncation and semantic contract OK')
