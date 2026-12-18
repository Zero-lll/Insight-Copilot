"""Local Chrome, never targets production."""
import sys,threading,json
from pathlib import Path
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root))
from playwright.sync_api import sync_playwright
from preview_v3 import serve
srv=serve(0,*map(Path,sys.argv[1:]))
threading.Thread(target=srv.serve_forever,daemon=True).start()
url='http://127.0.0.1:'+str(srv.server_port)
out=root/'docs/V3/images'
full=len(sys.argv)>1
errors=[]
with sync_playwright() as w:
 b=w.chromium.launch(channel='chrome')
 for width in (1440,1280,390):
  p=b.new_page(viewport={'width':width,'height':900},reduced_motion='reduce')
  p.set_default_timeout(6000)
  def err(e):
   errors.append(str(e));print('error',str(e)[:160],flush=True)
  p.on('pageerror',err)
  p.goto(url+'/?test=1');p.wait_for_timeout(800)
  def shot(kind):
   p.screenshot(path=out/f'{kind}-{width}.png')
   print(width,kind,p.evaluate('document.documentElement.scrollWidth'),flush=True)
  shot('after' if full else 'sample')
  assert not errors
  assert p.evaluate("document.querySelector('.starter').getBoundingClientRect().top>=document.querySelector('#form').getBoundingClientRect().bottom")
  p.click('.starter button')
  p.wait_for_timeout(700)
  print(p.inner_text('.forecast'))
  p.click('#go')
  try:p.wait_for_selector('.insight',timeout=15000)
  except:
   print(p.inner_text('#work')[:350]);raise
  p.wait_for_timeout(350)
  shot('report' if full else 'demo')
  assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
  p.click('.boundary summary')
  p.click('.origin')
  assert p.locator('#panel a').first.get_attribute('href').startswith('https://github.com/')
  p.click('#close')
  p.click('.ops button:first-child')
  for name in ['导出洞察','导出研究报告']:
   with p.expect_download() as dl:p.get_by_text(name,exact=True).first.click()
   assert 'https://github.com/' in dl.value.path().read_text('utf8')
  p.click('.vote button')
  assert p.locator('.ic-chart').count()
  if width==1440:
   p.click('.ops button:last-child');p.wait_for_selector('.insight')
   p.wait_for_timeout(400)
   assert p.locator('.insight').count()
  p.click('#back')
  p.click('.bookmark')
  assert p.locator('.saved').count()
  p.click('#close')
  if width==1440:
   assert p.is_visible('#dateA') and p.is_visible('#chips') and p.is_visible('.quick')
   p.select_option('#period','custom')
   p.fill('#dateA','2018-01-01');p.fill('#dateB','2018-12-31')
   p.click('#go');p.wait_for_selector('#result button')
   assert p.locator('#result article').count()==0
   p.click('#back');p.select_option('#period','all')
   p.fill('#query','按产品统计反馈数量');p.click('#go')
   p.wait_for_selector('article')
   p.click('#back')
   if full:
    p.locator('#chips button').nth(1).click()
    p.locator('#chips button').nth(2).click()
    for btn in p.locator('.quick button').all():
     btn.click();p.wait_for_selector('#result article');p.wait_for_timeout(120)
     assert len(p.evaluate('Object.keys(shown.counts)'))==2
     p.click('#back')
   if len(sys.argv)>3:
    p.get_by_text('回看混元案例',exact=True).click()
    p.wait_for_selector('.insight')
    p.click('.boundary summary')
    assert '个案展示' in p.inner_text('.boundary')
    assert 'AI 研究假设' not in p.inner_text('#result')
    p.locator('.boundary').evaluate("el=>scrollTo({top:el.getBoundingClientRect().top+scrollY-120,behavior:'instant'})")
    shot('replay')
    p.click('#back')
   p.click('#past');p.wait_for_selector('#drawer[open]');p.click('#close')
   p.click('#library');p.wait_for_selector('#drawer[open]');p.click('#close')
   p.click('#about');p.wait_for_selector('#drawer[open]');p.click('#close')
   print(p.evaluate("JSON.parse(localStorage.getItem(prefix+'events')).map(e=>e.name)"))
  p.close()
 b.close()
assert not errors
srv.shutdown()
