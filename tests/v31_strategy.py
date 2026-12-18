"""Offline regression on authorized snapshots, no private output."""
import sys,threading,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from preview_v3 import serve
from playwright.sync_api import sync_playwright
from v3.strategy import anomaly_detection,months
srv=serve(0,*map(Path,sys.argv[1:]))
threading.Thread(target=srv.serve_forever,daemon=True).start()
url='http://127.0.0.1:'+str(srv.server_port)
assert list(months('2024-02-01','2024-03-02'))==[('2024-02',True),('2024-03',False)]
with sync_playwright() as w:
 b=w.chromium.launch(channel='chrome')
 p=b.new_page(viewport={'width':1280,'height':900},reduced_motion='reduce')
 p.set_default_timeout(20000)
 errors=[]
 p.on('pageerror',lambda e:errors.append(str(e)))
 p.goto(url+'/?test=1')
 p.locator('.starter > button').nth(2).click()
 p.click('#go')
 p.wait_for_selector('.dataPanel')
 r=p.evaluate('shown')
 assert r['monthly'] and r['plan']['version']=='V3.1'
 assert len(r['plan']['steps'])<=8 and r['opportunities']
 assert sum(x['value'] or 0 for x in r['chart']['rows'])==r['profile']['ComfyUI']['matched']
 assert all(r['scope']['from']<=e['day']<=r['scope']['to'] for e in r['ev'])
 p.locator('.dataPanel summary').first.click()
 assert p.locator('.dataPanel').first.locator('tr').count()==len(r['chart']['rows'])+1
 print(r['summary'],r['opportunities'])
 with p.expect_download() as file:p.get_by_text('导出研究报告',exact=True).first.click()
 assert '月度明细' in file.value.path().read_text('utf8')
 def run(q,**kwargs):
  rs=p.request.post(url+'/api/research',headers={'Origin':url},data=dict(question=q,**kwargs))
  x=rs.json()
  if not rs.ok:raise AssertionError(x)
  print(q,x['summary'][:80])
  return x
 v=run('以 2025-07-01 为界，比较 ComfyUI 更新前后模型配置反馈')
 assert len([ids for name,_,ids in v['parts'] if name.endswith(('前窗','后窗')) and ids])==2
 assert v['tables'][-1][-1][0][2]=='2025-06-30' and v['tables'][-1][-1][1][1]=='2025-07-01'
 z=run('按月统计 InvokeAI 的主帖数量和环比')
 assert sum(x['value'] or 0 for x in z['chart']['rows'])==sum(z['counts'].values())
 assert '混合检索' not in str(z['activities'])
 c=run('比较 ComfyUI 和 Fooocus 的模型配置痛点与差异')
 assert c['tables'][0][2] and len(c['counts'])==2 and c['audit']['grade']=='样本失衡'
 f=run('分析 Fooocus 工作流异常增长',**{'from':'2026-01-01','to':'2026-02-28'})
 assert not f.get('opportunities')
 assert not errors,errors
 b.close()
srv.shutdown()
print('PASS')
