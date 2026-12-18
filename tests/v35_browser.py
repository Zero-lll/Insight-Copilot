"""Historical report replay only. Never access external links."""
from playwright.sync_api import sync_playwright
with sync_playwright() as w:
 b=w.chromium.launch(channel='chrome')
 for width in [1440,1280,390]:
  p=b.new_page(viewport={'width':width,'height':880},reduced_motion='reduce')
  p.set_default_timeout(6000)
  errors=[]
  p.on('pageerror',lambda e:(errors.append(str(e)),print(e.stack[:220],flush=True)))
  for i in (range(8) if width==1440 else [1,7]):
   for j,label in enumerate(['规则报告','混元判读','按需补查']):
    print(i,label,flush=True)
    p.goto('http://127.0.0.1:18660/?forest&test=1')
    p.get_by_text('对照实验回放',exact=True).click()
    p.get_by_text('语义核验实验',exact=True).click()
    p.locator('#panel').get_by_text(label,exact=True).nth(i).click()
    p.wait_for_selector('.boundary')
    assert p.evaluate(f"shown.q===V3.semanticTasks[{i}][1]")
    assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
    if i==1 and j==2:
     with p.expect_download() as dl:p.get_by_text('导出研究报告',exact=True).first.click()
     s=dl.value.path().read_text('utf8')
     assert '15541' in s and '反例' in s
     p.locator('.cite').last.click()
     assert p.locator('#panel a').first.get_attribute('href').endswith('/15541')
    if i==7 and j==2:assert '缺少直接证据' in p.evaluate('shown.summary')
    assert not errors,errors
  print(width,'passed',flush=True)
  p.close()
 b.close()
