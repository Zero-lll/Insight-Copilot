"""Against a loopback preview launched with --comparison and completed paired reports."""
from playwright.sync_api import sync_playwright
with sync_playwright() as w:
 b=w.chromium.launch(channel='chrome')
 for width in (1440,1280,390):
  p=b.new_page(viewport={'width':width,'height':850},reduced_motion='reduce')
  p.set_default_timeout(4500)
  errors=[]
  p.on('pageerror',lambda e:errors.append(str(e)))
  for i in range(8 if width==1440 else 2):
   p.goto('http://127.0.0.1:18660/?forest&test=1')
   p.get_by_text('对照实验回放',exact=True).click()
   p.get_by_text('查看'+('混元' if i%2 else '固定')+'报告',exact=True).nth(i//2).click()
   p.wait_for_selector('.boundary')
   assert p.evaluate("shown.hosted.includes('历史实验回放') && shown.dispatch.mode")==('hy4-flash' if i%2 else 'fixed')
   assert p.evaluate('shown.q===V3.paired.tasks['+str(i//2)+'][1]')
   assert p.evaluate("document.documentElement.scrollWidth<=innerWidth+1")
   assert not errors,errors
  print(width,'passed',i+1)
  p.close()
 b.close()
