"""Isolated local integration test. Never passes a real key or contacts GitHub."""
from pathlib import Path
import os, sys, tempfile, shutil, subprocess, json, socket, time, urllib.request, sqlite3

ROOT=Path(__file__).resolve().parents[1]
def check(browser=False):
    with tempfile.TemporaryDirectory() as td:
        root=Path(td)
        shutil.copy2(ROOT/'run.py',root)
        shutil.copytree(ROOT/'outputs',root/'outputs',ignore=shutil.ignore_patterns('runtime','*.zip','*.sqlite*','__pycache__','*.env'))
        with socket.socket() as s:
            s.bind(('127.0.0.1',0))
            port=s.getsockname()[1]
        base=f'http://127.0.0.1:{port}/'
        proc=subprocess.Popen([sys.executable,'run.py','--local','--fts-only','--port',str(port)],cwd=root)
        try:
            for i in range(100):
                if proc.poll() is not None:raise RuntimeError('Server exited')
                try:
                    with urllib.request.urlopen(base+'meta',timeout=2) as f:meta=json.load(f)
                    break
                except OSError:time.sleep(.1)
            else:raise RuntimeError('Startup timed out')
            assert meta['count']==19 and len(meta['products'])==6
            def query(**kwargs):
                req=urllib.request.Request(base+'query',json.dumps(kwargs).encode(),{'Content-Type':'application/json'})
                with urllib.request.urlopen(req,timeout=20) as f:
                    result=json.loads(f.read().splitlines()[-1])
                assert result['status']=='completed',result
                return result['report']
            assert query(question='统计 Fooocus 主帖数量')['counts']=={'Fooocus':4}
            rep=query(question='对比 ComfyUI 和 Fooocus 的遮罩痛点和反馈数量')
            assert rep['chart']['base']==sum(rep['counts'].values())==11
            assert rep['chart']['denominator']==4==sum(x['value'] for x in rep['chart']['rows'])
            assert {e['product'] for e in rep['ev']}=={'Fooocus','ComfyUI'}
            assert all('摘要' in e['quality'] and e['quote'].startswith('研究摘要') and e['url'].startswith('https://github.com/') for e in rep['ev'])
            install=query(question='根据 ComfyUI 安装问题提出建议')
            assert '方法库建议' in install['idea'] and '复测' in install['idea']
            assert query(case=0)['history']
            db=root/'outputs/V2/runtime/v21/v0.sqlite'
            with sqlite3.connect(db) as d:
                assert d.execute('select count(distinct url) from feedback').fetchone()[0]==19
                d.execute("insert into search(search,rank) values('integrity-check',1)")
            d.close()
            print('PASS: isolated bootstrap, SQL, FTS, source scope, citations, chart, archive')
            if browser:
                from playwright.sync_api import sync_playwright
                with sync_playwright() as w:
                    b=w.chromium.launch(channel='chrome')
                    p=b.new_page(viewport={'width':1440,'height':960})
                    errors=[]
                    p.on('pageerror',lambda err:errors.append(str(err)))
                    p.goto(base)
                    p.wait_for_selector('.case')
                    def shot(name):
                        p.wait_for_timeout(700)
                        p.screenshot(path=str(ROOT/'docs'/(name+'.png')))
                    shot('home')
                    p.fill('#query','对比 ComfyUI 和 Fooocus 的遮罩痛点和反馈数量')
                    p.click('#go')
                    p.wait_for_selector('article')
                    shot('research')
                    p.locator('.cite').first.click()
                    p.wait_for_selector('#panel mark')
                    shot('source')
                    assert not errors,errors
                    b.close()
                    print('PASS: browser and evidence drawer')
        finally:
            proc.terminate()
            proc.wait(10)
if __name__=='__main__':check('--browser' in sys.argv)
