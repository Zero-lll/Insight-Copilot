"""Loopback V3 preview. Never use this as a public application server."""
import argparse, json, mimetypes, os, re, sys, subprocess, threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT=Path(__file__).resolve().parent
def serve(port=18660,bundle=None,context=None,replay=None,comparison=None,auto_run=None,semantic_run=None):
    for k in ('IC_PUBLIC_ENABLED','IC_PUBLIC_API_KEY'):os.environ.pop(k,None)
    engine=None
    site=ROOT/'site'
    if bundle:
        sys.path.insert(0,str(bundle.resolve()))
        import service
        service.init()
        from v3.research import Research
        engine=Research(context.resolve() if context else None)
        site=bundle/'site'
    elif not (site/'index.html').exists():
        subprocess.run([sys.executable,'-B',str(ROOT/'online/build.py')],check=True)
    def read(p):return p.read_text('utf-8-sig')
    n=len(json.loads(read(site/'data.js').split('=',1)[1].strip().rstrip(';'))['notes'])
    files={k:(site/k).read_bytes() for k in ('charts.css','charts.js','data.js','ui.css','bounded.css','fox.svg')}
    html=read(site/'index.html').replace("connect-src 'none'","connect-src 'self'").replace('<script defer src="client.js"></script>','')
    html=html.replace('</head>','<link rel="stylesheet" href="v3.css"><script defer src="client.js"></script><script defer src="v3.js"></script></head>')
    ui=read(ROOT/'cloud/preview_ui.js').replace('132 条',str(n)+' 条')
    ui=re.sub('全库研究基于 .*?仅限本地版。','当前为本地验证。关闭生成模型，只展示明确的统计和待核线索。先核对范围、各产品分母及版本，再判断是否值得验证。',ui)
    ui=ui.replace("r.task_id=crypto.randomUUID()","r.task_id=req.task||crypto.randomUUID()").replace(" 'ic.research.'"," 'ic.v3.'+(location.search.includes('test')?'test':'local')+'${n}.'".replace('${n}',str(n)))
    if engine:
        ui=ui.replace('在公开样本中追问','在相同范围追问').replace('在公开样本中深入分析','在当前范围继续研究')
    client=read(ROOT/'cloud/preview_client.js')
    client=client[client.index('const ex=document'):].replace('132 条',str(n)+' 条').replace("pick.value='1'","pick.value='all'")
    # Replace historical hardcoded landing page totals with this run's snapshot.
    if engine:
        with engine.read() as d:
            products=d.execute('select product,sum(n) from totals group by product order by 2 desc').fetchall()
            years=d.execute('select substr(day,1,4),sum(n) from totals group by 1 order by 1').fetchall()
    else:
        from collections import Counter
        notes=json.loads(read(site/'data.js').split('=',1)[1].strip().rstrip(';'))['notes']
        products=Counter(x['product'] for x in notes).most_common()
        years=sorted(Counter(x['created_at'][:4] for x in notes).items())
    archive=None
    if engine and replay:
        from v3.research import review,card
        # A specific local historical report only. Never expose the import path or old logs.
        old=json.loads(replay.read_text('utf-8-sig'))
        archive=review(old,total=engine.total)
        if old['semantic']['by_product']!={'ComfyUI':52,'Fooocus':1} or old['audit']['grade']!='个案展示':
            raise ValueError('expected 006 comparison')
        archive['hosted']='历史案例 006 · 混元判读回放，本次无模型调用'
        archive['activities']=['载入历史输出','按 V3 证据规则核对双方样本','保留个案并限制推断']
        archive['limits']='历史数据，非当前状态。'+archive['audit']['advice']
        archive['summary']='ComfyUI 有效判读 52 条，Fooocus 只有 1 条。可以核查目录管理问题，无法比较普遍性。'
        for ev in archive['ev']:
            if ev['number']==16335:
                ev.update(quote='原帖主要涉及显存。历史格式标签可能误判，不能用来支持兼容性结论。',label='反例待核')
        card(archive,'模型配置','需排除显存限制。#16335 暴露了格式标签与主题不一致的风险。')
    pairs={}
    records=[]
    for directory,arms,prefix in ((comparison,('fixed','hy'),'comparison'),(auto_run,('fixed','auto'),'routing')):
        if not directory or not engine:continue
        for code in ('M1','M2','M3','M4'):
            for arm in arms:
                path=directory/(code+arm+'.json')
                if not path.is_file():continue
                x=json.loads(read(path))
                rec=x['record']
                assert (rec['id'],rec['arm'])==(code,arm)
                records.append(dict(rec,prefix=prefix))
                pairs['api/'+prefix+'/'+code+arm]=x['result']
    config=dict(comparison=list(pairs),full=bool(engine),n=n,products=products,years=years,replay=bool(archive))
    if pairs:
        config['paired']=dict(tasks=json.loads(read(ROOT/'evaluation/V3/protocols/planner32.json'))['tasks'],
                              records=records)
    if semantic_run and engine:
        config['semanticTasks']=[]
        for code,q,*_ in json.loads(read(ROOT/'evaluation/V3/protocols/novel34.json'))['tasks']:
            if not re.fullmatch('N[1-8]',code):continue
            config['semanticTasks'].append([code,q])
            for arm in 'ABC':
                report=json.loads(read(semantic_run/(code+arm+'.json')))
                if report['q']!=q:raise ValueError('mismatched archive')
                pairs['api/semantic/'+code+arm]=report
    client=re.sub('const counts=.*','const counts=V3.products',client).replace('n/92.57','n*100/counts[0][1]').replace('[4016,7332,5944,4480,3466].map((v,i)','V3.years.map(([year,v],i)').replace('2022+i','year').replace('v/48','v*140/Math.max(...V3.years.map(x=>x[1]))')
    client=re.sub('核验一条反馈 · .*?</aside>','样本仅用于发现线索，结论请回到讨论核验。</aside>',client)
    if not engine:client=client.replace('25,238 条 GitHub 主帖',f'{n} 条公开摘要')
    files.update({k:v.encode() for k,v in {'index.html':html,'ui.js':ui,'online.css':read(ROOT/'cloud/preview_online.css'),
        'client.js':'const V3='+json.dumps(config)+';\n'+client,'v3.js':read(ROOT/'v3/app.js')+'\n;'+read(ROOT/'v3/review39.js')+'\n;'+read(ROOT/'v3/projects.js'),'v3.css':read(ROOT/'v3/style.css')+'\n'+read(ROOT/'v3/review39.css')+'\n'+read(ROOT/'v3/projects.css')}.items()})
    gate=threading.BoundedSemaphore(2)
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*args):pass
        def send(self,value,code=200,typ='application/json'):
            data=value if type(value)==bytes else json.dumps(value,ensure_ascii=False).encode()
            self.send_response(code)
            self.send_header('Content-Type',typ+'; charset=utf-8')
            self.send_header('Cache-Control','no-store')
            self.send_header('X-Content-Type-Options','nosniff')
            self.send_header('X-Frame-Options','DENY')
            self.send_header('Content-Length',str(len(data)));self.end_headers()
            try:self.wfile.write(data)
            except ConnectionError:pass
        def valid(self):
            return self.headers.get('Host') in ('127.0.0.1:'+str(self.server.server_port),'localhost:'+str(self.server.server_port))
        def do_GET(self):
            key=self.path.split('?')[0][1:] or 'index.html'
            if self.valid() and key=='api/archive' and archive:return self.send(archive)
            if self.valid() and key in pairs:return self.send(pairs[key])
            if not self.valid() or key not in files:return self.send({},404)
            self.send(files[key],typ='application/javascript' if key.endswith('.js') else mimetypes.guess_type(key)[0])
        def do_POST(self):
            if not self.valid() or self.headers.get('Origin')!='http://'+self.headers.get('Host') or self.headers.get_content_type()!='application/json':return self.send({},403)
            if not engine or self.path not in ('/api/preview','/api/research'):return self.send({},404)
            if not gate.acquire(False):return self.send({'error':'任务繁忙，请稍后重试'},429)
            try:
                size=int(self.headers['Content-Length'])
                if not 0<size<=4096:raise ValueError()
                self.connection.settimeout(30)
                req=json.loads(self.rfile.read(size))
                if type(req)!=dict or set(req)-{'question','products','from','to','skill','method'}:raise ValueError()
                result=engine.run(req,arm='live',preview=self.path.endswith('preview'))
                if self.path=='/api/research' and result.get('profile'):
                    from v3.review39 import attach
                    try:attach(result,engine)
                    except (KeyError,ValueError,TypeError,IndexError):
                        result.pop('review39',None)
                    if not result.get('review39'):
                        result.setdefault('activities',[]).append('未能核对明细口径，保留原报告')
                    else:
                        from v3.methods40 import method
                        try:result['method40']=method(result)
                        except (KeyError,ValueError,TypeError,IndexError):
                            result['activities'].append('方法摘要缺失，保留原始表格')
                self.send(result)
            except Exception as ex:
                msg=getattr(ex,'reason',None)
                self.send({'error':msg or '无法完成研究，请检查问题和范围，或改查主帖数量。'},422 if msg or isinstance(ex,(ValueError,TypeError)) else 503)
            finally:gate.release()
    class PreviewServer(ThreadingHTTPServer):
        request_queue_size=32
    return PreviewServer(('127.0.0.1',port),Handler)

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--port',type=int,default=18660)
    for name in ('bundle','context','replay','comparison','auto_run','semantic_run'):parser.add_argument('--'+name,type=Path)
    srv=serve(**vars(parser.parse_args()))
    print('http://127.0.0.1:'+str(srv.server_port),flush=True)
    srv.serve_forever()
