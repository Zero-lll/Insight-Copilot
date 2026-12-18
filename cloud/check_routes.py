"""Browser parity tests against a local, AI-disabled private snapshot."""
import sys,sqlite3
from pathlib import Path
from playwright.sync_api import sync_playwright
base=Path(sys.argv[1]).resolve()
url='http://127.0.0.1:'+str(int(sys.argv[2]))+'/'
db=sqlite3.connect((base/'outputs/V2/runtime/v21/v2.sqlite').as_uri()+'?mode=ro',uri=True)
cases={'反馈量对比':'这两款产品的反馈量对比','年度趋势':'按年看反馈数量趋势','竞品对比':'给我做一个竞品对比','稳定性反馈':'比较这两款产品的稳定性','生成效果反馈':'对比这两款的生成效果','创作效率反馈':'比较两款产品的创作效率'}
with sync_playwright() as w:
    b=w.chromium.launch(channel='chrome')
    p=b.new_page()
    p.set_default_timeout(18000)
    def setup(products):
        p.goto(url)
        p.locator('#mode option[value=sql]').wait_for(state='attached')
        p.select_option('#period','12')
        for product in products:p.locator('#chips').get_by_text(product,exact=True).click()
    def request(click):
        with p.expect_response('**/api/research') as e:click()
        return e.value.json()
    for k,q in cases.items():
        results=[]
        for kind in ['button','natural']:
            setup(['ComfyUI','Fooocus'])
            if kind=='button':r=request(p.locator('.quick').get_by_text(k,exact=True).click)
            else:
                p.fill('#query',q)
                r=request(p.locator('#go').click)
            p.locator('.metrics').wait_for()
            s=r['scope']
            assert all(x['product'] in s['products'] and s['from']<=x['day']<=s['to'] for x in r['ev'])
            assert all(db.execute('select sum(n) from totals where product=? and day between ? and ?',(name,s['from'],s['to'])).fetchone()[0]==n for name,n in r['counts'].items())
            results.append([r[x] for x in ['scope','matrix','ev','chart','counts']])
        assert results[0]==results[1],k
        print('PASS',k,flush=True)
    setup(['ComfyUI'])
    p.fill('#query','2024 年 ComfyUI 有多少条反馈？')
    assert '时间冲突' in request(p.locator('#go').click)['error']
    r=request(p.get_by_text('按问题日期分析',exact=True).click)
    assert r['counts']=={'ComfyUI':2500}
    print('PASS date conflict and confirmed 2024')
    b.close()
