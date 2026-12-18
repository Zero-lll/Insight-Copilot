"""Browser acceptance against the isolated build or a supplied Pages URL."""
import sys, threading, functools, tempfile
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parents[1]
dest = root / 'docs/online'
dest.mkdir(exist_ok=True)
if len(sys.argv) > 1:
    url = sys.argv[1]
else:
    handler = functools.partial(SimpleHTTPRequestHandler, directory=str(root/'site'))
    server = ThreadingHTTPServer(('127.0.0.1',0), handler)
    threading.Thread(target=server.serve_forever,daemon=True).start()
    url = 'http://127.0.0.1:%d/' % server.server_port


def check(browser, width, height):
    size = dict(width=width,height=height)
    name = 'desktop' if width>800 else 'mobile'
    with tempfile.TemporaryDirectory() as tmp:
        c = browser.new_context(viewport=size,record_video_dir=tmp,record_video_size=size,
                                is_mobile=width<800,has_touch=width<800)
        p = c.new_page()
        p.set_default_timeout(4000)
        errors = []
        p.on('pageerror',lambda e:errors.append(str(e)))
        p.on('request',lambda r:errors.append(r.url) if r.resource_type in ['xhr','fetch'] else None)
        p.on('console',lambda m:print(m.text) if m.type=='error' else None)
        click=p.click
        def tap(label):
            p.get_by_role('button',name=label,exact=True).click()
        def snap(key):
            p.wait_for_timeout(650)
            assert p.evaluate("document.documentElement.scrollWidth <= innerWidth"), key
            p.screenshot(path=dest/(name+'-'+key+'.png'))
        try:
            assert p.goto(url).ok
            snap('home')
            c.set_offline(True)
            click('#scope')
            p.locator('#menu label').filter(has_text='ComfyUI').click()
            p.fill('#query','安装和模型配置有哪些障碍？')
            p.wait_for_timeout(500)
            click('#go')
            assert '匹配 5 条' in p.inner_text('.lead')
            snap('report')
            p.locator('.cite').first.click()
            assert '/Comfy-Org/ComfyUI/issues/12956' in p.get_attribute('#panel a','href')
            snap('proof')
            click('#close')
            p.select_option('[aria-label=分析维度]',label='按年份分布')
            tap('生成分析图表')
            tap('加入研究报告')
            for label,pattern in [('导出 CSV',b'2024'),('导出 PNG',b'PNG'),('导出研究报告',b'issues/12956')]:
                with p.expect_download() as download:
                    tap(label)
                assert pattern in download.value.path().read_bytes()
            p.fill('[aria-label=追问]','只看 2024 年')
            tap('深入分析')
            assert '匹配 3 条' in p.inner_text('.lead')
            tap('编辑报告')
            p.fill('[aria-label=研究标题]','ComfyUI · 2024 年模型配置')
            tap('保存修改')
            c.set_offline(False)
            p.reload()
            click('#past')
            tap('ComfyUI · 2024 年模型配置')
            assert '2024' in p.inner_text('h2')
            click('#library')
            p.select_option('#panel select:first-of-type',label='Fooocus')
            p.fill('#panel input','重绘')
            assert '匹配 1 / 19' in p.inner_text('#panel')
            tap('分析筛选结果')
            assert '匹配 1 条' in p.inner_text('.lead')
            click('#home')
            click('#analysis')
            assert '匹配 19 条' in p.inner_text('.lead')
            assert sum(map(int,p.locator('.ic-chart td:nth-child(3)').all_text_contents()))==19
            click('#analysis')
            assert p.locator('.ic-chart select').first.input_value()=='按产品分布'
            click('#about')
            assert '25,237' in p.inner_text('#panel')
            click('#close')
            click('#switch')
            click('#home')
            for i in range(3):
                p.locator('.case').nth(i).click()
                assert '历史研究案例' in p.inner_text('.tag')
                click('#home')
            click('#range')
            p.locator('#panel input').first.fill('2026-01-01')
            tap('应用范围')
            p.fill('#query','显存')
            click('#go')
            assert '没有匹配' in p.inner_text('#result')
            tap('修改问题')
            p.fill('#query','满意度')
            click('#go')
            assert '无法回答' in p.inner_text('#result')
            tap('查看精选案例')
            assert p.locator('article').count()
            assert not errors,errors
            print(name,'PASS',url,browser.version)
        except Exception:
            print(errors,p.inner_text('body')[:600])
            raise
        finally:
            c.close()
        if name=='desktop':
            p.video.save_as(dest/'walkthrough.webm')


with sync_playwright() as w:
    browser=w.chromium.launch(channel='chrome')
    check(browser,1440,900)
    check(browser,390,844)
    browser.close()
