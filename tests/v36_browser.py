"""Run against a trusted local 006 bundle, in isolated browser contexts."""
import sys,threading
from pathlib import Path
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root))
from preview_v3 import serve

out=Path(sys.argv[2]).resolve()
if root in out.parents or root==out:raise ValueError()
out.mkdir(exist_ok=True)
srv=serve(0,Path(sys.argv[1]))
threading.Thread(target=srv.serve_forever,daemon=True).start()
with sync_playwright() as w:
    b=w.chromium.launch(channel='chrome')
    for width,query,title in [(1440,'对比 InvokeAI 和 ComfyUI 2025 年工作流子主题差异','共同子主题'),
                              (1280,'ComfyUI 2025 年上半年和下半年模型配置的提及率差异','分期提及率'),
                              (390,'对比 ComfyUI 和 InvokeAI 2025 年工作流子主题差异','共同子主题')]:
        p=b.new_page(viewport={'width':width,'height':920},reduced_motion='reduce')
        errors=[]
        p.on('pageerror',lambda e:errors.append(str(e)))
        p.goto(f'http://127.0.0.1:{srv.server_port}/?forest&test=1')
        p.fill('#query',query)
        with p.expect_response(lambda r:r.url.endswith('/api/research')) as res:
            p.click('#go')
        result=res.value.json()
        assert res.value.ok,result.get('error')
        panel=p.locator('.dataPanel[open]').filter(has_text=title).first
        panel.wait_for(timeout=6000)
        if title=='共同子主题':
            assert result['tables'][0][2][0][1]==('InvokeAI' if width==1440 else 'ComfyUI')
            assert result['tables'][0][2][1][-1]==(-1.56 if width==1440 else 1.56)
        panel.scroll_into_view_if_needed()
        print(width,panel.inner_text()[:200],flush=True)
        assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
        p.screenshot(path=out/f'v36-{width}.png')
        with p.expect_download() as dl:p.get_by_text('导出研究报告',exact=True).first.click()
        assert title in Path(dl.value.path()).read_text('utf8') and not errors
        p.close()
    b.close()
srv.shutdown()
