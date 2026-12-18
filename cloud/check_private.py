"""Check a private deploy bundle locally with AI disabled."""
import sys, threading, os, json, tempfile, contextlib, uuid, copy
from pathlib import Path
from unittest.mock import patch
from playwright.sync_api import sync_playwright
from waitress import create_server

sys.path.insert(0,str(Path(sys.argv[1]).resolve()))
os.environ.pop('IC_PUBLIC_API_KEY',None)
os.environ.pop('IC_PUBLIC_ENABLED',None)
import service as s
s.init()
server=create_server(s.app,host='127.0.0.1',port=0)
url='http://127.0.0.1:'+str(server.effective_port)
os.environ['IC_ORIGIN']=url
threading.Thread(target=server.run,daemon=True).start()
with sync_playwright() as w:
    b=w.chromium.launch(channel='chrome')
    for width in (1440,390):
        p=b.new_page(viewport={'width':width,'height':850},is_mobile=width<500)
        p.set_default_timeout(20000)
        errors=[]
        p.on('pageerror',lambda e:errors.append(str(e)))
        p.goto(url)
        p.wait_for_function("document.querySelector('#mode select')?.value==='sql'")
        assert '132' in p.inner_text('#mode')
        p.select_option('#period','all')
        p.fill('#query','对比 ComfyUI 和 Fooocus 的模型配置痛点与差异')
        p.click('#go')
        p.wait_for_selector('.cite')
        assert '历史' not in p.inner_text('.tag')
        assert '10,113' in p.inner_text('.lead')
        p.locator('.cite').first.click()
        assert p.get_attribute('#panel a','href').startswith('https://github.com/')
        p.click('#close')
        p.select_option('[aria-label=分析维度]',label='按年份分布')
        p.get_by_text('生成分析图表',exact=True).click()
        assert p.locator('.ic-chart svg').count()==1
        with p.expect_download() as e:p.get_by_text('导出研究报告',exact=True).click()
        assert 'issues/' in e.value.path().read_text(encoding='utf8')
        p.reload()
        p.click('#past')
        assert 'Fooocus' in p.inner_text('#panel')
        p.click('#close')
        p.click('#library')
        assert '132' in p.inner_text('#panel')
        p.select_option('#panel select:first-of-type',label='ComfyUI')
        assert '26 / 132' in p.inner_text('#panel')
        p.get_by_text('分析筛选结果',exact=True).click()
        assert '26 条' in p.inner_text('.lead')
        p.click('#home')
        p.click('#library')
        p.click('#close')
        p.locator('.case').first.click()
        assert '历史' in p.inner_text('.tag')
        assert p.request.get(url+'/.env').status==404
        assert p.request.post(url+'/sync',data={}).status==404
        assert p.request.post(url+'/api/research',headers={'Origin':'https://wrong.invalid'},data={}).status==403
        assert p.request.get(url+'/outputs/V2/runtime/v21/v2.sqlite').status==404
        assert p.request.get(url+'/outputs/V2/runtime/rag22/v2/data.faiss').status==404
        assert not errors,errors
        print('PASS Chrome',width)
        p.close()
    b.close()
server.close()
