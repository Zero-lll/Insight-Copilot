from pathlib import Path
import sys,json,copy
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from v3.research import review,confidence,route,Bound
for v,label in [([0,7],'证据不足'),([1,52],'个案展示'),([3,15],'样本失衡'),([4,5],'样本定性观察'),([5,6],'探索性需求假设')]:
 assert confidence(v,True)[0]==label
assert route('给我用户满意度')=='拒绝外推'
b=Bound();b.call('a',lambda:None)
try:b.call('a',lambda:None)
except ValueError:pass
else:raise AssertionError()
if len(sys.argv)>1:
 r=json.loads(Path(sys.argv[1]).read_text('utf-8-sig'))
 before=[x[0] for x in r['parts']]
 review(r)
 print(before,r['audit'])
 assert r['audit']['grade']=='个案展示' and r['audit']['metrics']['AI 直接引用']==0
 for prop,value in [('product','Fooocus'),('url','https://github.com/Foo/bar/issues/1'),('day','2000-01-01')]:
  rr=copy.deepcopy(r);rr['ev'][0][prop]=value if value!=rr['ev'][0][prop] else 'invalid'
  try:review(rr)
  except ValueError:pass
  else:raise AssertionError()
print('policy ok')
