"""Offline guards and Chrome regression against the two local paired archives."""
import json,sys
from pathlib import Path
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root))
from v3.router33 import AutoPlanner, route_scope, TREND, ALERT, COUNTER, IDEA, STATUS, CROSS, GAP
from v3.planner import TOOLS
from playwright.sync_api import sync_playwright
q='为什么反馈突增？调查反例、状态并提出建议'
assert route_scope('按月统计',False,None)==('sql',[TREND])
assert route_scope('对比两款产品的子主题差异',True,None)==('workflow',[CROSS])
assert route_scope(q,False,None)==('agent',[TREND,ALERT,COUNTER,STATUS,IDEA])
for invalid in ['delete_database',TREND,'finish',None]:
 def callback(msg,usage,tools):
    if invalid is None:raise TimeoutError()
    return {'tool_calls':[{'function':{'name':invalid,'arguments':'{}'}}]}
 plan=AutoPlanner(callback)
 plan.prepare(q,None,['ComfyUI'],{})
 results={}
 for _ in range(9):
    key=plan.select(q,{},results,{k:v for k,v in TOOLS.items() if k not in results})
    if key=='finish':break
    assert key not in results
    results[key]=1
 assert list(results)==[TREND,ALERT,COUNTER,IDEA,STATUS] and len(plan.calls)==1 and plan.degraded
spec=json.loads((root/'evaluation/V3/protocols/planner32.json').read_text('utf8'))
base='http://127.0.0.1:18660'
with sync_playwright() as w:
 b=w.chromium.launch(channel='chrome')
 for width in [1440,1280,390]:
  p=b.new_page(viewport={'width':width,'height':880},reduced_motion='reduce')
  errors=[]
  p.on('pageerror',lambda e:errors.append(str(e)))
  p.set_default_timeout(5000)
  for old in [False,True]:
   for idx in range(8 if width==1440 else 2):
    p.goto(base+'/?forest&test=1')
    p.get_by_text('对照实验回放',exact=True).click()
    if old:p.get_by_text('上轮混元调度',exact=True).click()
    label=('混元' if old else '自动') if idx%2 else '固定'
    p.get_by_text('查看'+label+'报告',exact=True).nth(idx//2).click()
    p.wait_for_selector('.boundary')
    assert p.evaluate("shown.q===V3.paired.tasks["+str(idx//2)+"][1] && shown.hosted.includes('历史实验回放')")
    assert p.evaluate("document.documentElement.scrollWidth<=innerWidth+1")
  if width==1440:
   for (_,question,a,z,_),mode in zip(spec['tasks'],['sql','agent','workflow','workflow']):
    for endpoint in ('preview','research'):
     res=p.request.post(base+'/api/'+endpoint,headers={'Origin':base},data={'question':question,'from':a,'to':z})
     x=res.json()
     assert res.ok,x.get('error')
     if endpoint=='preview':assert x['route']==mode
     else:
      d=x['dispatch']
      assert d['mode']==mode and not d['calls'] and len(d['tools'])==len(set(d['tools']))
  assert not errors,errors
  print(width,'OK')
  p.close()
 b.close()
