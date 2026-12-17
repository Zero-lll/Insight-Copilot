"""V2 loopback service. No arbitrary files, SQL, request content or secrets in logs."""
from pathlib import Path
import sys,json,time,re,datetime as dt,sqlite3,threading,uuid,hashlib,hmac,secrets,contextlib,mimetypes,os
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from urllib.parse import urlsplit,parse_qs
from http.cookies import SimpleCookie
ROOT=Path(__file__).resolve().parents[1]
WEB=ROOT/'web'
sys.path.insert(0,str(ROOT/'server'))
import routes21 as routes
app=sys.modules[__name__]
sys.path.insert(0,str(ROOT))
sys.path.insert(0,str(WEB))
def encode(x):return json.dumps(x,ensure_ascii=False,allow_nan=False).encode()
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def curated():
    import preview
    from backend.engine import evidence
    m=preview.meta.copy()
    with preview.snapshot() as d:
        m['productCounts']=dict(d.execute('select product,count(*) from l1 group by product'))
        scope={'products':m['products'],'layer':'L1','keyword':'','from':m['dates'][0],'to':m['dates'][1],'topics':[]}
        rows=[present(x,m) for x in evidence(d,scope)]
    m['lab']=lab_report()
    return m,rows
def present(x,m):
    return dict(x,day=x['created_at'][:10],label=m['topics'].get(x['tid'],'相关原文' if x.get('quality')=='retrieval' else '关键词线索'),id=x['issue_id'])
def lab_report():
    path=ROOT/'lab/summary.json'
    if not path.is_file():return v1lab()
    x=read(path)
    if not isinstance(x,dict) or set(x)!={'title','summary','groups','notes'}:raise ValueError('Invalid summary keys')
    groups=x['groups'];texts=[x['title'],x['summary']]+x['notes']
    if not 1<=len(groups)<=10:raise ValueError('Invalid groups')
    for g in groups:
        if set(g)!={'name','pass','total','seconds'} or type(g['pass'])!=int or type(g['total'])!=int or not 0<=g['pass']<=g['total'] or not 0<=float(g['seconds'])<3600:raise ValueError('Invalid aggregate')
        texts.append(g['name'])
    if any(not isinstance(t,str) or len(t)>1000 or re.search(r'@|https?://|[a-zA-Z0-9_-]{36,}|\d{11}|[a-zA-Z]:\\',t) for t in texts):raise ValueError('Summary text is not public-safe')
    return x
def v1lab():
    groups=[]
    for g,name in zip('ABC',['A · 无资料','B · 预配资料','C · 工具查询']):
        tasks=[read(ROOT.parent/'InsightCopilot'/'final'/'runs'/f'ZA{i}{g}.json') for i in range(1,11)]
        groups.append(dict(name=name,total=len(tasks),seconds=round(sum(x['elapsed'] for x in tasks)/len(tasks),2),**{'pass':sum(x['passed'] for x in tasks)}))
    return dict(title='V1 · 十道历史新题',summary='同一模型和问题，比较无资料、预配资料与工具查询。',groups=groups,notes=['离线任务结果，不能代表真实用户效率。','A、B 各一道留存率公式被评分器误判。C 曾遗漏比较一方的证据。','预配资料与工具查询的通过数相同。'])
def archive(i,send):
    import preview
    for x in preview.stream({'case':i},send):
        if 'report' in x:r=x['report']
        elif 'error' in x:raise ValueError()
        else:send(x)
    _,ps,ts=preview.cases[i]
    r['scope']={'from':preview.meta['dates'][0],'to':preview.meta['dates'][1],'products':ps,'topics':ts,'layer':'L1'}
    for x in r['ev']:x.update(issue_id=x['id'],quality='L3')
    return r
def render(q,r,m):
    ev=[present(x,m) for x in r['citations']]
    if 'sections' in r:
        return dict(q=q,history=False,title=r['title'],summary=r['summary'],parts=r['sections'],idea=' '.join(r['recommendations']),test=r['method'],counts=r['counts'],ev=ev,limits=' '.join(r['limits']),scope=r['scope'],method=r['method'],validation=r['validation'],versions=r['versions'],channel=r['channel'])
    facts=r['findings']
    parts=[('研究发现' if i==0 else '补充观察',re.sub(r'见 (?:\[\d+\])+','',s),[int(j)-1 for j in re.findall(r'\[(\d+)\]',s) if 0<int(j)<=len(ev)]) for i,s in enumerate(facts[1:])]
    return dict(q=q,history=False,title=r['title'],summary=facts[0] if facts else r['answer'],parts=parts,idea=' '.join(r['recommendations']),test=r['method'],counts=r['counts'],ev=ev,limits=' '.join(r['limits']),scope=r['scope'],method=r['method'],validation=r['validation'],versions=r['versions'],topic_counts=r['topic_counts'])
@contextlib.contextmanager
def logdb():
    with contextlib.closing(sqlite3.connect(LOG,timeout=3)) as d:
        with d:yield d
def record(sid,event,tid='',value='',seconds=None,r=None):
    r=r or {}
    with logdb() as d:
        d.execute('insert or ignore into events values(?,?,?,?,?,?,?,?,?,?)',(time.time(),sid,tid,event,value,seconds,r.get('tokens',0),r.get('cost',0),MODE,r.get('skill','')))
def checkid(x):return type(x)==str and bool(re.fullmatch('[a-f0-9]{32}',x))
def digest(x):return hmac.new(SECRET,x.encode(),'sha256').hexdigest()
def journal(sid,tid,r,events):
    if MODE=='public':return
    clean=[]
    for item in events:
        args=item.get('args') or {}
        if type(args)!=dict:args={}
        scope={k:args[k] for k in ['products','topics','from','to','layer','version','sources'] if k in args}
        if args.get('keyword'):scope['keyword_hash']=digest(args['keyword'])[:12]
        clean.append(dict(tool=item['tool'],status=item['status'],seconds=item.get('seconds'),scope=scope,summary=item.get('summary','')[:110]))
    with logdb() as d:
        d.execute("insert or ignore into traces values(?,?,?,?,?)",(sid,tid,encode(r.get('versions',{})).decode(),encode(r.get('validation',{})).decode(),encode(clean).decode()))
def quota(sid):
    with logdb() as d:
        left=USER-d.execute("select count(*) from events where ts>? and sid=? and event='research_start' and value!='archive'",(time.time()-60,sid)).fetchone()[0]
        day=d.execute("select count(*) from events where ts>? and sid=? and event='research_start' and value!='archive'",(time.time()-86400,sid)).fetchone()[0]
        spent=d.execute("select sum(cost) from events where ts>? and mode='live'",(time.time()-86400,)).fetchone()[0] or 0
    return max(0,min(left,DAY-day)),spent
class Handler(BaseHTTPRequestHandler):
    def log_message(self,*a):pass
    def setup(self):
        super().setup();self.connection.settimeout(10)
    def identity(self):
        cookie=SimpleCookie()
        try:cookie.load(self.headers.get('Cookie',''))
        except Exception:pass
        value=cookie['ic'+MODE].value if 'ic'+MODE in cookie else ''
        a,_,b=value.partition('.')
        self.fresh=not(checkid(a) and re.fullmatch('[0-9a-f]{64}',b) and hmac.compare_digest(digest(a),b))
        self.sid=uuid.uuid4().hex if self.fresh else a
    def headers_for(self,ctype,length=None,status=200):
        self.send_response(status);self.send_header('Content-Type',ctype+'; charset=utf-8')
        self.send_header('Cache-Control','no-store');self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Content-Security-Policy',"default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; frame-ancestors 'none'; object-src 'none'; base-uri 'none'; form-action 'self'")
        self.send_header('Referrer-Policy','no-referrer')
        if length is not None:self.send_header('Content-Length',str(length))
        if self.fresh:self.send_header('Set-Cookie',f'ic{MODE}={self.sid}.{digest(self.sid)}; Path=/; HttpOnly; SameSite=Strict')
        self.end_headers()
    def reply(self,o,status=200):
        data=encode(o);self.headers_for('application/json',len(data),status);self.wfile.write(data)
    def allow(self):
        self.identity()
        if self.headers.get('Host')!=HOST or self.headers.get('Origin','http://'+HOST)!='http://'+HOST or self.headers.get('Sec-Fetch-Site','none') not in ('same-origin','none'):
            self.reply({'error':'仅允许同源访问'},403);return False
        return True
    def do_GET(self):
        if not self.allow():return
        u=urlsplit(self.path);name=u.path[1:] or 'index.html'
        if name in ('catalog','feedback'):return routes.get(app,self,u)
        if name=='meta':
            n,b=quota(self.sid)
            if MODE!='public':
                rows=routes.catalog(app,'latest')['sources']
                products=list(dict.fromkeys(x['product'] for x in rows))
                return self.reply(dict(META,products=products,productCounts={p:sum(x['count'] for x in rows if x['product']==p) for p in products},mode=MODE,engine=ENGINE,quota=dict(remaining=0 if MODE=='live' and b>=DAILY else n)))
            return self.reply(dict(META,mode=MODE,engine=ENGINE,quota=dict(remaining=0 if (MODE=='live' and b>=DAILY) else n)))
        if name=='lab':return self.reply(META['lab'])
        if name=='explore':
            args=parse_qs(u.query)
            p,t,q=[args.get(k,[''])[0] for k in ('product','topic','q')]
            if (p and p not in META['products']) or (t and t not in META['topics']) or len(q)>100:return self.reply({'error':'无效范围'},400)
            rows=[x for x in ROWS if (not p or x['product']==p) and (not t or x['tid']==t) and q.casefold() in (x['quote']+' '+x['label']+' '+str(x['number'])).casefold()]
            return self.reply(dict(total=len(rows),items=rows[:30],limit=30))
        if name not in ('index.html','ui.js','ui.css','fox.svg','wild.svg','charts.js','charts.css','bounded.js','bounded.css') or not (WEB/name).is_file():return self.reply({},404)
        data=(WEB/name).read_bytes()
        self.headers_for(mimetypes.guess_type(name)[0],len(data));self.wfile.write(data)
    def do_POST(self):
        if not self.allow():return
        try:
            n=int(self.headers['Content-Length'])
            if not 0<n<=8192 or self.headers.get_content_type()!='application/json' or self.headers.get('Transfer-Encoding'): raise ValueError
            req=json.loads(self.rfile.read(n))
            if type(req)!=dict:raise ValueError
            tid=req.get('task_id') or (uuid.uuid4().hex if self.path=='/query' else '')
            if tid and not checkid(tid):raise ValueError
        except Exception:return self.reply({'error':'请求格式无效'},400)
        sid=self.sid
        if self.path=='/cancel':
            with LOCK:
                c=ACTIVE.get((sid,tid))
                if c:c.set()
            return self.reply(dict(cancelled=bool(c)))
        if self.path=='/event':
            with logdb() as d:
                if d.execute("select count(*) from events where ts>?",(time.time()-60,)).fetchone()[0]>=600:return self.reply({},429)
            event=req.get('event');value=req.get('value','')
            if event not in ('page_view','evidence_view','report_export','feedback_submit','follow_up') or value not in ('','helpful','unhelpful'):return self.reply({},400)
            if event=='feedback_submit' and (not value or not tid):return self.reply({},400)
            if event!='page_view' and tid:
                with logdb() as d:
                    if not d.execute("select 1 from events where sid=? and tid=? and event='research_start'",(sid,tid)).fetchone():return self.reply({},404)
            record(sid,event,tid,value)
            return self.reply({'ok':True})
        if self.path in ('/chart','/sync','/preview'):return routes.post(app,self,req)
        if self.path!='/query':return self.reply({},404)
        self.headers_for('application/x-ndjson')
        def send(x):
            self.wfile.write(encode(x)+b'\n');self.wfile.flush()
        case=req.get('case')
        kind='archive' if case is not None else ENGINE
        cancel=threading.Event()
        key=(sid,tid)
        with LOCK:
            left,cost=quota(sid)
            with logdb() as db:
                repeat=db.execute("select 1 from events where sid=? and tid=? and event='research_start'",key).fetchone()
                rate=db.execute("select count(*) from events where event='research_start' and ts>?",(time.time()-60,)).fetchone()[0]
            if repeat:return send(dict(error='请使用新的任务编号。',status='duplicate'))
            if len(ACTIVE)>=6 or rate>=100 or (kind!='archive' and (not left or (MODE=='live' and cost+len(ACTIVE)*.3+.3>DAILY))):
                return send(dict(error='当前研究额度已用完，请稍后再试或浏览历史案例。',status='quota'))
            ACTIVE[key]=cancel
            record(sid,'research_start',tid,kind)
        started=time.monotonic();status='failed';r={};steps=[]
        def emit(e):
            steps.append(e.copy())
            if cancel.is_set():return
            send(dict(step=e['tool'],note=str(e['summary'])[:110],status=e['status']))
        timer=threading.Timer(90,cancel.set);timer.start()
        try:
            send(dict(task_id=tid,status='started'))
            if MODE=='test':
                if req.get('test')=='quota':
                    status='quota';return send(dict(error='测试环境 · 研究额度已用完，请浏览历史案例。',status=status))
                if req.get('test')=='failure':return send(dict(error='测试环境 · 预设失败。',status=status))
                if req.get('test')=='delay':cancel.wait(5)
            if case is not None:
                if type(case)!=int or case not in (0,1,2):raise ValueError
                rep=PUBLIC[case].copy() if MODE=='public' else archive(case,send)
                if MODE=='public':rep=routes.attach(app,rep)
                else:
                    rep['scope'].update(version='v0',sources=[x['repo'] for x in routes.catalog(app,'v0')['sources'] if x['product'] in rep['scope']['products']])
            elif MODE=='public':
                rep=routes.restricted(app,req)
                if not rep:
                    status='quota';return send(dict(error='仅可统计精选案例在范围内的链接数量。',status=status))
            else:
                from backend.scope import Stop
                from dual22.agent import execute
                q=req.get('question')
                if not isinstance(q,str):raise ValueError
                try:r=execute(req,emit,cancel,tid,ENGINE=='model')
                except Stop as e:
                    status=e.status;return send(dict(status=status,error=e.reason))
                if r['status']=='update':
                    status='update';return send(r)
                if r['status']!='completed':
                    status=r['status'];return send(dict(status=status,error=r.get('answer') or '未完成本次研究。'))
                rep=render(q,r,META)
                if 'chart' in r:rep['chart']=r['chart']
            if time.monotonic()-started>=90:
                status='timeout';return send(dict(status=status,error='研究超时，已停止交付。'))
            if cancel.is_set():
                status='cancelled';return send(dict(status=status,error='本次研究已终止。'))
            if kind=='model' and r.get('origin')!='model':
                kind='model-chart' if r.get('chart',{}).get('plan_applied') else ('fallback' if r.get('tokens') else 'rules')
            rep.update(task_id=tid,engine=kind,elapsed=round(time.monotonic()-started,3))
            send(dict(report=rep,status='completed'));status='completed'
        except (ConnectionError,TimeoutError):cancel.set();status='cancelled'
        except ValueError:send(dict(error='请核对输入及产品范围。',status='failed'))
        except Exception:send(dict(error='本次研究未完成，请稍后重试或选择历史案例。',status='failed'))
        finally:
            timer.cancel()
            with LOCK:
                ACTIVE.pop(key,None)
                journal(sid,tid,r,steps)
                record(sid,'research_success' if status=='completed' else 'research_fail',tid,status,time.monotonic()-started,r)
class App(ThreadingHTTPServer):
    request_queue_size=20
    slots=threading.BoundedSemaphore(24)
    def process_request(self,request,client_address):
        if not self.slots.acquire(False):
            self.shutdown_request(request);return
        super().process_request(request,client_address)
    def process_request_thread(self,*args):
        try:super().process_request_thread(*args)
        finally:self.slots.release()
    def handle_error(self,*args):pass
def run(mode):
    global LOG,HOST,MODE,META,ROWS,ENGINE,DAILY,SECRET,LOCK,ACTIVE,USER,DAY,PUBLIC
    MODE=mode
    port={'test':8641,'local':8640,'public':8642,'live':8640}[mode]
    if mode=='test' and '--recheck' in sys.argv:port=8643
    HOST='127.0.0.1:'+str(port)
    ENGINE={'test':'rules','local':'rules','live':'model','public':'links'}[mode]
    SECRET=secrets.token_bytes(32);LOCK=threading.Lock();ACTIVE={}
    USER=30 if mode=='test' else 5;DAY=500 if mode=='test' else 20;DAILY=1
    LOG=ROOT/'runtime'/('dual-'+mode+'.sqlite');LOG.parent.mkdir(exist_ok=True)
    with logdb() as db:
        db.executescript("""create table if not exists traces(sid text,tid text,versions text,validation text,steps text,primary key(sid,tid));create table if not exists events(ts real,sid text,tid text,event text,value text,seconds real,tokens integer,cost real,mode text,skill text);
        create unique index if not exists once_only on events(sid,tid,event) where event in ('feedback_submit','research_start','research_success','research_fail');
        create index if not exists rate on events(ts,event);""")
    if MODE=='public':
        snap=ROOT/'deploy/public.json'
        if hashlib.sha256(snap.read_bytes()).hexdigest()!=(ROOT/'deploy/public.sha256').read_text().strip():raise ValueError('快照校验未通过')
        data=read(snap)
        META=data['meta'];PUBLIC=data['cases'];ROWS=data['rows']
    else:
        routes.setup()
        META,ROWS=curated()
        if MODE=='live':
            try:
                from gateway import ready
                from live import research_live
                if not ready():raise ValueError()
            except Exception:
                ENGINE='rules'
                print('模型通道未就绪，本次仅提供本地规则研究。')
    print(f'http://{HOST}/  {mode}',flush=True)
    App(('127.0.0.1',port),Handler).serve_forever()
if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument('--mode',choices=['test','local','public','live'],default='local')
    parser.add_argument('--recheck',action='store_true')
    run(parser.parse_args().mode)

