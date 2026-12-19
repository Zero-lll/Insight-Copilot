"""Local fault injection, kept separate from real model metrics."""
from pathlib import Path
import sys,json
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from v3 import evidence38 as e
e.ev.material=lambda docs:[]
payload=dict(产品顺序=['A','B'],问题='q',待核主张='c',类别='竞品',明细=[['A','s',3,10],['B','s',4,20]])
docs=[dict(product=p,url=p,lines=['x']) for p in 'AB']
def run(verify,lookup=lambda p:[]):
    calls=[]
    def chat(m):
        calls.append(1)
        if len(calls)==1:return json.dumps(dict(finding='base',next='measure',refs=[[1,1,'S'],[1,1,'S']]))
        if isinstance(verify,Exception):raise verify
        return verify
    result=e.study(payload,docs,'',lookup,chat)
    assert len(calls)==2 and result['answer']['delta']==10
    return result
for x in [TimeoutError(),'{}','bad','{"rows":[]}',json.dumps(dict(rows=[[1,1,'S']],finding='partial',next='test')),json.dumps(dict(rows=[[1,1,'S'],[1,1,'C'],[2,1,'U']],finding='conflict',next='test'))]:
    v=run(x)
    assert v['answer']['finding']=='base' and len(v['sources'])==1
def fail(p):raise OSError()
valid=json.dumps(dict(rows=[[1,1,'U'],[2,1,'S']],finding='review',next='test'))
assert run(valid,fail)['sources'][0]['product']=='B'
assert run(valid,lambda p:[dict(product='X',url='x')])['supplement']==0
print('8 fault and scope checks passed')

r=run(valid)
assert r['answer']['next']=='measure' and '+10.00' in r['answer']['finding']
assert r['answer']['refs']==[[2,1,'S']]
assert run(json.dumps(dict(rows=[[1,1,'S'],[2,1,'U']],finding='没有数据',next='rewrite')))['answer']['finding']=='base'
print('review cannot overwrite statistical findings or next actions')
