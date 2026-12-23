"""Offline browser replay of the four archived task pairs. Use only with the matching approved package and private runs.json."""
import sys,os,json,threading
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
runs=json.loads(Path(sys.argv[2]).read_text('utf8'))
tasks=json.loads(Path('evaluation/V3/protocol45.json').read_text('utf8'))['tasks']
from v3 import semantic35 as sem
import hashlib
def uid(d):return hashlib.sha256(json.dumps(d['url'],ensure_ascii=False).encode()).hexdigest()
def capture(fn):
    def f(*args):
        global evidence
        evidence=fn(*args)
        return evidence
    return f
sem.initial=capture(sem.initial)
sem.extra=capture(sem.extra)
def replay(messages,usage):
    step=usage[0]
    batch=[x for x in run['records'] if x[0]==step]
    assert len(batch)==len(json.loads(messages[-1]['content'])['材料'])
    byid={x[1]:x for x in batch}
    batch=[byid[uid(d)] for d in evidence]
    usage[0]+=1
    return {'content':json.dumps(dict(rows=[[i+1,r[3],r[4]] for i,r in enumerate(batch) if r[4]!='?'],next=[]))}
web35.hy.chat=replay
web35.Transport=lambda key:replay
with sync_playwright() as w:
 b=w.chromium.launch(channel=os.environ.get('IC_BROWSER','chrome') or None)
 for index,run in enumerate(runs):
    qid,kind,ps,start,end,q=next(t for t in tasks if t[0]==run['qid'])
    width=[1440,1280,390][index%3]
    service.rates.clear() # isolated local test only
    page=b.new_page(viewport=dict(width=width,height=990),reduced_motion='reduce')
    page.set_default_timeout(10000)
    errors=[]
    page.on('pageerror',lambda error:errors.append(str(error)))
    # Replay the frozen protocol with its original ordering, independently of the new live ranking.
    def archived(route):
        data=route.request.post_data_json
        data['model']=data['model'].removeprefix('full_')
        route.continue_(post_data=json.dumps(data))
    page.route('**/api/research',archived)
    page.goto(origin+'/?forest&test=1')
    page.wait_for_selector('option[value=deepseek]:enabled',state='attached')
    assert page.get_by_label('分析助手',exact=True).locator('option').all_text_contents()==['混元 Agent','DeepSeek Agent']
    for p in ps:page.locator('#chips button',has_text=p).click()
    page.locator('#dateA').fill(start)
    page.locator('#dateB').fill(end)
    page.get_by_label('分析助手',exact=True).select_option('deepseek' if run['model'].startswith('deepseek') else 'agent')
    page.locator('#query').fill(q)
    with page.expect_response(lambda r:r.url.endswith('/api/research')) as response:page.click('#go')
    obj=response.value.json()
    assert sorted(obj.get('summary','').split('。')[1 if run['passed'] else 2].split('；'))==sorted(run['summary'].split('。')[1 if run['passed'] else 2].split('；')) and obj.get('audit',{}).get('metrics',{}).get('有效判读')==run['metrics']['有效判读'],(index,obj.get('error'),obj.get('hosted'),obj.get('summary'))
    assert obj['audit']['metrics']['支持']==run['metrics']['支持']
    assert obj['audit']['metrics']['反例']==run['metrics']['反例']
    assert all('请在 GitHub' in x['quote'] for x in obj['ev'])
    page.wait_for_selector('.boundary')
    assert not errors and page.evaluate('document.documentElement.scrollWidth<=innerWidth'),errors
    page.locator('.cite:visible').first.click()
    assert page.locator('#panel a').first.get_attribute('href').startswith('https://github.com/')
    page.click('#close')
    with page.expect_download() as dl:page.get_by_text('导出研究报告',exact=True).first.click()
    assert 'https://github.com/' in dl.value.path().read_text('utf8')
    print('PASS',qid,run['model'],width,flush=True)
    page.close()
 b.close()
