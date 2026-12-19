from pathlib import Path
import sys,json
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from v3 import evidence37 as e
assert e.check([[1,1,'S'],[1,1,'C']],[{'lines':['a']}],'SC')==[]
for bad in (True,0,-1,2):
    try:e.check([[1,bad,'C']],[{'lines':['a']}],'SC')
    except ValueError:pass
    else:raise AssertionError
e.material=lambda docs:[]
payload={'产品顺序':['A'],'待核主张':'test'}
docs=[dict(product='A',url=str(i),lines=['x']) for i in range(3)]
for label,expected in [('W',1),('E',0)]:
    raw=[dict(rows=[[1,1,label],[2,1,label]])]
    if expected:raw.append(dict(rows=[[1,1,'E']]))
    raw.append(dict(refs=[[1,1,'S'],[1,1,'S'],[2,1,'S']],finding='observed',next='verify'))
    r=e.study(payload,docs[:2],'',lambda p:docs[2:],lambda m:json.dumps(raw.pop(0)))
    assert r['supplement']==expected and not raw
    assert len(r['sources'])==(0 if expected else 2)
    if expected:assert '暂停采信' in r['answer']['finding']
print('scope-local evidence guards OK')

assert e.adjudicate([[2,1,'E']],docs)==({1:None,2:(1,'S'),3:None},[1,3])
assert e.adjudicate([[1,1,'W'],[1,1,'B'],[2,1,'W'],[2,1,'W']],docs[:2])==({1:None,2:None},[1])
assert e.adjudicate([[1,1,'G'],[1,1,'E']],docs[:1])==({1:None},[1])
assert e.adjudicate([[1,1,'E'],[1,1,'E']],docs[:1])==({1:(1,'S')},[])
print('partial judgment guards OK')
