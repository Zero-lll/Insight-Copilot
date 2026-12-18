"""Run against a prepared context only. All model HTTP calls are intercepted."""
import sys, threading, os, json, tempfile, contextlib, uuid, copy
from pathlib import Path
from unittest.mock import patch
from playwright.sync_api import sync_playwright
from waitress import create_server

sys.path.insert(0,str(Path(sys.argv[1]).resolve()))
os.environ.pop('IC_PUBLIC_API_KEY',None)
os.environ.pop('IC_PUBLIC_ENABLED',None)
import service as s, gateway as g, quota
s.init()
assert not s.enabled()
state={'date':'','total':0,'spent':0,'hits':{},'busy':{}}
@contextlib.contextmanager
def ledger():
    work=copy.deepcopy(state)
    yield work
    state.update(work)

def closed(client='visitor',ip='ip',n=1800000000):
    try:quota.book(client,ip,n)
    except quota.Closed:return
    raise AssertionError('admitted')

with patch.object(quota,'transaction',ledger):
    for i in range(5):
        t=quota.book('visitor','ip',1800000000+20*i)
        quota.settle(t,.002)
    closed(n=1800000120)
    closed('reset','ip',1800000120)
    state['spent']=1999999
    closed('v2','ip2',1800000120)
    state['total']=9999999
    closed('v3','ip3',1800100120)
    state.update(date='',total=0,spent=0,hits={},busy={})
    with tempfile.TemporaryDirectory() as td, patch.object(g,'DB',Path(td)/'test.sqlite'),patch.object(s,'salt','x'*32),patch.dict(os.environ,IC_PUBLIC_API_KEY=uuid.uuid4().hex,IC_PUBLIC_ENABLED='1',IC_PRICING_CONFIRMED='1'):
        seen=[]
        def handler(req):
            body=json.loads(req.content)
            assert g._config().encode() not in req.content
            msg=dict(role='assistant',content=None)
            if 'tools' in body:
                seen.append('plan')
                msg['tool_calls']=[dict(id='demo',type='function',function={'name':'search_feedback','arguments':'{}'})]
            else:
                seen.append('summary')
                refs=json.loads(body['messages'][1]['content'])['untrusted']
                assert refs and all('摘要' in r['kind'] for r in refs)
                msg['content']=json.dumps(dict(observations=[dict(ref=1,text='桌面版安装中断'),dict(ref=999,text='无效引用')],advice='复测安装流程并核实退出状态',hypothesis=''))
            return g.httpx.Response(200,json=dict(id='test',object='chat.completion',created=1,model=g.DS,
                choices=[dict(index=0,finish_reason='stop',message=msg)],usage=dict(prompt_tokens=10,completion_tokens=10,total_tokens=20)))
        class Client(g.httpx.Client):
            def __init__(self,**kw):super().__init__(transport=g.httpx.MockTransport(handler),**kw)
        with patch.object(g.httpx,'Client',Client):
            assert s.run(dict(question='统计 ComfyUI 主帖数量',ai=True),'a','b')['counts']=={'ComfyUI':26}
            assert seen==[]
            r=s.run(dict(question='ComfyUI 安装有哪些障碍',ai=True),'a','b')
            assert seen==['plan','summary'] and 'AI 工具' in r['hosted'] and '无效引用' not in str(r), (seen,r['hosted'])
            assert g.bill()['calls']==2 and 0<state['total']<quota.RESERVE
            r=s.run(dict(question='ComfyUI 安装有哪些障碍',ai=True),'a','b')
            assert r['ev'] and '暂不可用' in r['hosted'] and len(seen)==2
print('PASS local fixture only: quota, IP, SDK function call, SQL bypass, invalid reference, fallback')
server=create_server(s.app,host='127.0.0.1',port=0)
url='http://127.0.0.1:'+str(server.effective_port)
os.environ['IC_ORIGIN']=url
threading.Thread(target=server.run,daemon=True).start()
with sync_playwright() as w:
    b=w.chromium.launch(channel='chrome')
    for width in (1440,390):
        p=b.new_page(viewport={'width':width,'height':850},is_mobile=width<500)
        p.set_default_timeout(6500)
        errors=[]
        p.on('pageerror',lambda e:errors.append(str(e)))
        p.goto(url)
        p.wait_for_function("document.querySelector('#mode select')?.value==='sql'")
        assert '132' in p.inner_text('#mode')
        p.fill('#query','对比 ComfyUI 和 Fooocus 的模型配置痛点与差异')
        p.click('#go')
        p.wait_for_selector('.cite')
        assert '历史' not in p.inner_text('.tag')
        assert '44' in p.inner_text('.lead')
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
        assert not errors,errors
        print('PASS Chrome',width)
        p.close()
    b.close()
server.close()
