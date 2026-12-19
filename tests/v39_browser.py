"""Trusted local bundle only. Never clicks through to external issues."""
import sys,threading
from pathlib import Path
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root))
from preview_v3 import serve
out=Path(sys.argv[2]).resolve()
out.mkdir(parents=True,exist_ok=True)
srv=serve(0,Path(sys.argv[1]))
threading.Thread(target=srv.serve_forever,daemon=True).start()
q='对比 InvokeAI 和 ComfyUI 2025 年工作流子主题差异'
with sync_playwright() as w:
    b=w.chromium.launch(channel='chrome')
    for width in [1440,1280,390]:
        p=b.new_page(viewport=dict(width=width,height=930),reduced_motion='reduce')
        p.set_default_timeout(8500)
        errors=[]
        p.on('pageerror',lambda err:errors.append(str(err)))
        p.goto(f"http://127.0.0.1:{srv.server_port}/?{'red' if width==1280 else 'forest'}&test=1")
        if width==1440:
            p.goto(p.url+'&example=workflow')
            assert p.input_value('#query')==q,errors
        else:p.fill('#query',q)
        with p.expect_response(lambda r:r.url.endswith('/api/research'),timeout=30000) as res:p.click('#go')
        r=res.value.json()
        assert res.value.ok and not errors,errors
        a=r['review39']
        for c in a['cells']:
            t=r['profile'][c['product']]
            assert c['den']==t['searchable'] and c['n']==t['topics'][c['topic']]
            assert len({row[0] for row in c['records']})==min(a['limit'],c['n'])
            assert all(day.startswith('2025-') for n,day,signal in c['records'])
        p.locator('.reviewDesk').wait_for()
        p.locator('article').first.evaluate('e=>e.scrollIntoView()')
        p.wait_for_timeout(250)
        p.screenshot(path=out/f'review-{width}.png')
        assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
        assert '至少 5 倍' in p.inner_text('.rvWarning')
        p.get_by_label('对比指标').select_option('主帖数')
        assert '69 条' in p.locator('.rvCell').nth(1).inner_text()
        p.get_by_label('InvokeAI 恢复与丢失 0 条').click()
        assert '不能据此排除' in p.inner_text('.rvSide')
        p.get_by_label('ComfyUI 恢复与丢失 23 条').click()
        href=lambda:p.locator('.rvSide a').first.get_attribute('href')
        link=href()
        assert link.startswith('https://github.com/Comfy-Org/ComfyUI/issues/')
        p.locator('.rvSide').get_by_text('下一页').click()
        assert href()!=link
        p.locator('.rvSide').get_by_text('上一页').click()
        assert href()==link
        p.locator('.rvRow select').first.select_option('可能反例')
        p.locator('.rvFields select').select_option('补充研究')
        p.locator('.rvFields textarea').first.fill('先检查是否与插件有关')
        p.locator('.rvFields textarea').last.fill('按版本复核')
        for t in ['导出评审记录','导出研究报告']:
            with p.expect_download() as dl:p.get_by_text(t,exact=True).first.click()
            text=Path(dl.value.path()).read_text('utf8')
            assert all(x in text for x in (link,'可能反例','先检查是否与插件有关','按版本复核','补充研究',a['fingerprint']))
        p.reload()
        p.locator('#past').click()
        p.get_by_role('button',name=q,exact=True).first.click()
        assert p.locator('.rvFields textarea').first.input_value()=='先检查是否与插件有关'
        p.locator('.rvPins button').first.click()
        assert p.locator('.rvPins a').count()==0 and not errors,errors
        p.get_by_text('沿用范围新建研究',exact=True).click()
        assert p.input_value('#dateA')=='2025-01-01' and p.input_value('#dateB')=='2025-12-31'
        assert p.locator('#chips button[aria-pressed=true]').count()==2 and not errors,errors
        print(width,'matrix, zero, scope, pages, link, flags, exports, history and removal OK',flush=True)
        p.close()
    b.close()
srv.shutdown()
