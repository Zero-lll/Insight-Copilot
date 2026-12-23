"""Local two-provider contract checks. Only the approved package supplies data. Model calls are stubbed."""
import sys,os,json,threading,re
from pathlib import Path
from wsgiref.simple_server import make_server
from playwright.sync_api import sync_playwright
sys.path.insert(0,str(Path(sys.argv[1]).resolve()))
import service,web35
service.enabled=web35.hy.enabled=lambda:True
web35.hy.budget=lambda *a:True
os.environ['IC_DEEPSEEK_KEY']='test'
web35.boot()
from socketserver import ThreadingMixIn
from wsgiref.simple_server import WSGIServer
class Server(ThreadingMixIn,WSGIServer):
    request_queue_size=50
    daemon_threads=True
http=make_server('127.0.0.1',0,service.app,server_class=Server)
threading.Thread(target=http.serve_forever,daemon=True).start()
origin=os.environ['IC_ORIGIN']=f'http://127.0.0.1:{http.server_port}'

calls=[]
def fake(provider):
    def reply(messages,usage,tools=None):
        payload=json.loads(messages[-1]['content'])
        usage[0]+=10
        if tools:
            name=tools[0]['function']['name']
            if name in ('sample_check','coverage_check'):
                assert all(len(x)==3 and all(type(n)==int for n in x) for x in payload)
            calls.append((provider,name))
            return {'tool_calls':[{'function':{'name':name,'arguments':'{}'}}]}
        docs=payload['材料']
        calls.append((provider,len(docs)))
        rows=[[i,1,'S'] for i,*_ in docs]
        answer=dict(rows=rows,next=[])
        if '--grounded' in sys.argv:
            from v3 import grounded50 as g
            assert 'findings' in messages[0]['content']
            kind=next(k for k in g.FACETS if k in payload['研究目标'])
            conditions,contrasts=g.STEPS[kind]
            answer['findings']=[]
            for i,p,lines in docs:
                for n,text in lines:
                    facet=next((k for k,(pattern,_) in g.FACETS[kind].items() if re.search(pattern,text,re.I)),None)
                    if facet:
                        rows[i-1][1]=n
                        answer['findings'].append([facet,[i],1])
                        break
                if answer['findings']:break
        return {'content':json.dumps(answer)}
    return reply
web35.hy.chat=fake('agent')
web35.Transport=lambda key:fake('deepseek')
with sync_playwright() as w:
 b=w.chromium.launch(channel=os.environ.get('IC_BROWSER','chrome') or None)
 for provider,width in [('agent',1440),('deepseek',390)]:
    start,end='2025-01-01','2025-12-31'
    for q in ['按产品统计反馈数量','对比两款产品的生成质量问题，核验反例','']+(['查找遮罩编辑相关反馈'] if '--ranking' in sys.argv else []):
        ps=['ComfyUI'] if '遮罩编辑' in q else ['ComfyUI','InvokeAI']
        service.rates.clear() # isolated local test only
        page=b.new_page(viewport=dict(width=width,height=990),reduced_motion='reduce')
        page.set_default_timeout(10000)
        errors=[]
        page.on('pageerror',lambda error:errors.append(str(error)))
        page.goto(origin+'/?forest&test=1')
        page.wait_for_selector('option[value=deepseek]:enabled',state='attached')
        assert page.get_by_label('分析助手',exact=True).locator('option').all_text_contents()==['混元 Agent','DeepSeek Agent']
        for p in ps:page.locator('#chips button',has_text=p).click()
        page.locator('#dateA').fill(start)
        page.locator('#dateB').fill(end)

        page.get_by_label('分析助手',exact=True).select_option(provider)
        service.rates.clear()
        calls.clear()
        page.locator('#query').fill(q)
        page.wait_for_timeout(600)
        assert not calls
        with page.expect_response(lambda r:r.url.endswith('/api/research')) as response:
            page.click('#go' if q else '.quick button:first-of-type')
        obj=response.value.json()
        print(provider,width,q or 'shortcut',obj.get('retrieval47'),obj.get('hosted'),calls,obj.get('error'),flush=True)
        assert obj['retrieval47']['mode']=='混合检索' and min(obj['retrieval47']['counts'].values())>0
        if '--ranking' in sys.argv:assert obj['retrieval47']['ranking']==('R2' if len(ps)>1 or os.getenv('IC_RRF_LEGACY')=='1' else 'R4')
        assert 1<=len(calls)<=2 and all(x==provider for x,_ in calls)
        assert obj.get('verification45') if ('反例' in q or '遮罩编辑' in q) else obj.get('aggregate47')
        page.wait_for_selector('.boundary')
        if '--grounded' in sys.argv and obj.get('verification45'):
            assert 1<=obj['rag50']['findings']<=obj['rag50']['cited']
            assert sum(obj['rag50']['sources'].values())==obj['audit']['metrics']['送审材料']
            assert obj['rag50']['sources']['retrieval']>0
            title,statement,refs=next(x for x in obj['parts'] if x[0].startswith('模型归纳 ·'))
            assert obj['ev'][refs[0]]['product'] in title
            page.get_by_text(title,exact=True).first.wait_for()
            page.locator('.cite:visible').first.click()
            assert page.locator('#panel a').first.get_attribute('href')==obj['ev'][refs[0]]['url']
            page.click('#close')
            with page.expect_download() as dl:page.get_by_text('导出研究报告',exact=True).first.click()
            text=dl.value.path().read_text('utf8')
            assert '从原帖到回答' in text and title in text and statement in text and obj['ev'][refs[0]]['url'] in text
        if '反例' in q and '--audit' in sys.argv:
            rows=obj['tables'][0][2]
            assert all(sent==valid+lost and valid==sup+counter+off+unknown for _,_,_,_,_,sent,valid,lost,sup,counter,off,unknown in rows)
            assert sum(r[6] for r in rows)==obj['audit']['metrics']['有效判读']
            page.get_by_text('证据从哪里来',exact=True).first.click()
            page.get_by_text('送审未判',exact=True).first.wait_for()
            with page.expect_download() as dl:page.get_by_text('导出研究报告',exact=True).first.click()
            assert '送审未判' in dl.value.path().read_text('utf8')
        assert not errors and page.evaluate('document.documentElement.scrollWidth<=innerWidth'),errors
        page.close()
 b.close()
