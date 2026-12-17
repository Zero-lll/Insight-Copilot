"""Local capabilities. Public capability code has no database path input."""
import sqlite3,contextlib,threading,secrets,hmac,re,time,uuid,json
from urllib.parse import parse_qs
from pathlib import Path
from collections import deque
R=Path(__file__).resolve().parents[1]/'runtime/v21'
gate=threading.Lock()
hits={}
def rate(key,n):
    with gate:
        now=time.monotonic()
        a=hits.setdefault(key,deque())
        while a and a[0]<now-60:a.popleft()
        if len(a)>=n:return False
        a.append(now);return True
def setup():
    import sources21 as src
    src.init()
    try:
        with (R/'admin.txt').open('x',encoding='ascii') as f:f.write(secrets.token_urlsafe(32))
    except FileExistsError:pass
def catalog(m,v):
    if m.MODE=='public':
        groups={}
        for x in m.ROWS:groups.setdefault((x['product'],x['url'].split('github.com/')[1].split('/issues')[0]),[]).append(x['day'])
        return dict(version='links',versions=['links'],runs=[],sources=[dict(product=p,repo=r,count=len(days),eligible=len(days),classified=0,quality='仅链接',updated_at='历史案例',**{'from':min(days),'to':max(days)}) for (p,r),days in groups.items()])
    import sources21
    return sources21.catalog(v)
def get(m,h,u):
    try:
        a={k:v[0] for k,v in parse_qs(u.query).items()}
        ver=a.get('version','latest')
        if u.path=='/catalog':return h.reply(catalog(m,ver))
        repo=a.get('repo','');q=a.get('q','')
        if len(q)>100:raise ValueError()
        if m.MODE=='public':
            items=[x for x in m.ROWS if '/'+repo+'/' in x['url'] and q in str(x['number'])]
            return h.reply(dict(total=len(items),items=[dict(x,title=x['label']) for x in items]))
        import sources21
        from backend.scope import safe
        with contextlib.closing(sources21.read(sources21.dbpath(ver))) as d:
            sql=" from l1 where disposition='eligible' and repo=? and instr(lower(title),lower(?))>0"
            items=[dict(product=p,number=n,title=t[:160],url=url,day=day[:10],quality='可用主帖') for p,n,t,url,day in d.execute("select product,number,title,url,created_at"+sql+" order by created_at desc limit 40",(repo,q)) if t and safe(t) and url==f'https://github.com/{repo}/issues/{n}']
            return h.reply(dict(items=items,total=d.execute('select count(*)'+sql,(repo,q)).fetchone()[0]))
    except Exception:return h.reply({'error':'版本或来源不可用。'},400)
def post(m,h,x):
    if h.path=='/chart':
        if not rate('charts',60):return h.reply(dict(error='图表请求过于频繁。'),429)
        try:
            if m.MODE=='public':return h.reply(dict(chart=links(m,x['scope'])))
            from backend.bounded import graph
            from backend.scope import safe
            import sources21
            s=x['scope'];q=x['question']
            if not safe(q) or not 0<len(q)<=550 or len(s.get('keyword',''))>64 or not safe(s.get('keyword','')) or re.search('reddit|app store|外部|市场份额|转化率|满意度|月活|私有仓库',q,re.I):raise ValueError()
            cat=sources21.catalog(s['version']);valid={r['repo']:r['product'] for r in cat['sources']}
            if cat['version']!=s['version'] or set(s['products'])!={valid[r] for r in s['sources']}:raise ValueError()
            if s['layer'] not in ('L1','L2','L3') or len(s['topics'])>10 or len(s['sources'])>100:raise ValueError()
            if m.MODE=='live' and not rate('livechart:'+h.sid,5):return h.reply(dict(error='当前会话图表请求过于频繁。'),429)
            return h.reply(dict(chart=graph(s,q,lambda e:None,m.MODE=='live',uuid.uuid4().hex)))
        except Exception:return h.reply(dict(error='无法核实范围，请重新研究。'),400)
    if m.MODE=='public' or not rate('admin',25) or not hmac.compare_digest((R/'admin.txt').read_bytes(),h.headers.get('X-Admin','').encode()):
        return h.reply(dict(error='需要本地管理员授权。'),403)
    import sources21 as src
    if h.path=='/preview':
        try:return h.reply(src.preview(x))
        except ValueError as e:return h.reply(dict(error=str(e)[:150]),400)
        except Exception:return h.reply(dict(error='来源检查暂不可用。'),503)
    if not m.checkid(x.get('task_id','')) or x.get('confirm') is not True:return h.reply(dict(error='请先确认预览。'),400)
    k=(h.sid,x['task_id']);cancel=threading.Event()
    with m.LOCK:
        if k in m.ACTIVE:return h.reply(dict(error='任务重复。'),409)
        m.ACTIVE[k]=cancel
    h.headers_for('application/x-ndjson')
    def send(z):
        try:h.wfile.write(m.encode(z)+b'\n');h.wfile.flush()
        except OSError:cancel.set()
    try:
        summary=src.sync(x,lambda e:send(dict(status=e['stage'],summary=e['message'])),cancel)
        send(dict(status='index',summary='主帖已提交，正在更新本地语义索引'))
        try:
            import rag22
            if not (rag22.HOME/summary['previous']/'ready.json').exists():
                raise ValueError('上版索引未完成')
            info=rag22.ensure(summary['version'])
            summary['vector_indexed']=info['indexed']
            send(dict(status='indexed',summary='检索索引已核对，共 '+str(info['indexed'])+' 条'))
        except Exception:
            summary['vector_pending']=True
            send(dict(status='pending',summary='主帖同步完成，语义索引未就绪，暂使用全文线索'))
        send(dict(done=summary))
    except ValueError as e:send(dict(error=str(e)[:150]))
    except Exception:send(dict(error='同步中断，请核对版本和同步记录。'))
    finally:
        with m.LOCK:m.ACTIVE.pop(k,None)

def links(m,s,rows=None):
    import hashlib
    ps=s['products'];rows=m.ROWS if rows is None else rows
    data=[x for x in rows if x['product'] in ps and s['from']<=x['day']<=s['to'] and (not s.get('sources') or x['url'].split('github.com/')[1].split('/issues')[0] in s['sources'])]
    if not data:return dict(error='授权链接未覆盖该范围。')
    groups=[]
    for p in ps:
        refs=[dict(url=x['url'],date=x['day']) for x in data if x['product']==p]
        if refs:groups.append(dict(label='来源链接',product=p,value=len(refs),details=refs))
    n=len(data)
    return dict(analysis='volume',kind='bar',title='所选案例引用的公开链接',allowed=['bar','table'],rows=groups,version='links',source='GitHub · 精选链接',sources=sorted({x['url'].split('github.com/')[1].split('/issues')[0] for x in data}),filters=s,denominator=n,represented=n,base=n,unit='条',aggregation='按原帖链接去重',mapping=dict(category='label',series='product',measure='value'),dataset_id=hashlib.sha256(m.encode(groups)).hexdigest(),limits=['仅反映精选案例引用，不能推断反馈总量、满意度或产品优劣。'],explanation='按产品分组统计可查原帖链接。')
def attach(m,r):
    r['scope']=dict(r['scope'],version='links',layer='精选链接')
    r['chart']=links(m,r['scope'],r['ev'])
    return r
def restricted(m,req):
    q=req['question']
    if not isinstance(q,str) or len(q)>300 or not re.search('分布|统计|数量|多少|对比|比较',q) or re.search('满意度|转化|留存|排名|市场|密钥|趋势|忽略|指令|更新|删除|@|http|reddit|discord',q,re.I):return None
    cat=catalog(m,'links')['sources']
    available=list(dict.fromkeys(x['product'] for x in cat))
    ps=req.get('products') or [p for p in available if p.lower() in q.lower()] or available
    if not isinstance(ps,list) or not all(p in available for p in ps):return None
    s=dict(products=list(dict.fromkeys(ps)),layer='精选链接',version='links',sources=req.get('sources') or [],topics=[],**{'from':req.get('from') or min(x['from'] for x in cat),'to':req.get('to') or max(x['to'] for x in cat)})
    if not isinstance(s['sources'],list) or set(s['sources'])-{x['repo'] for x in cat} or not all(isinstance(s[k],str) and re.fullmatch(r'\d{4}-\d\d-\d\d',s[k]) for k in ('from','to')):return None
    c=links(m,s)
    if 'error' in c:return None
    urls={a['url'] for x in c['rows'] for a in x['details']}
    return dict(q='公开案例来源统计',history=False,title=c['title'],summary=f"公开范围内共 {len(urls)} 个独立原帖链接。",parts=[],idea='查看各来源了解具体使用场景。',test='公开链接实时统计，无模型生成。',counts={x['product']:x['value'] for x in c['rows']},scope=s,limits=c['limits'][0],ev=[x for x in m.ROWS if x['url'] in urls],chart=c)
