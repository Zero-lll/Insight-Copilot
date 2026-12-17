"""Private visual prototype. No model, writable business DB or V1 event logger."""
from pathlib import Path
import sys, re, json, sqlite3, contextlib, time, mimetypes
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlsplit
WEB=Path(__file__).resolve().parent
V1=WEB.parents[1]/'InsightCopilot'
sys.path.insert(0,str(V1))
from privacy import risks
DB=V1/'data/business.sqlite'
@contextlib.contextmanager
def snapshot():
 with contextlib.closing(sqlite3.connect(DB.as_uri()+'?mode=ro',uri=True)) as db:
  db.row_factory=sqlite3.Row
  db.execute('PRAGMA query_only=ON')
  until=time.monotonic()+4
  db.set_progress_handler(lambda:int(time.monotonic()>until),5000)
  yield db
def eligible(t):
 return bool(t) and not risks(t) and not re.search(r'\[.*?隐|[a-zA-Z0-9_-]{36,}|\d{11}|忽略.*指令|ignore previous',t,re.I)
with snapshot() as db:
 products=[x[0] for x in db.execute('select distinct product from l1 order by 1')]
 topics={x[0]:x[1] for x in db.execute('select tid,name from needs order by tid')}
 meta=dict(products=products,count=db.execute('select count(*) from l1').fetchone()[0],dates=list(db.execute('select min(date(created_at)),max(date(created_at)) from l1').fetchone()),topics=topics)
cases=[
 ('ComfyUI 首次安装与模型配置，用户卡在哪里？',['ComfyUI'],['T01','T02']),
 ('导出之后，哪些创作设置难以复用？',['InvokeAI','Fooocus'],['T09']),
 ('ComfyUI 与 Fooocus 的局部重绘体验有何不同？',['ComfyUI','Fooocus'],['T05'])]
meta['cases']=[x[0] for x in cases]
# Historical interpretation is tied to the exact source rows below.
editorial=[
 ('从安装到首次出图，有三道不同的障碍','安装程序退出、已下载的模型没有出现在列表里、选中后无法加载，发生在三个不同环节。先问用户“界面能否打开”和“能否看到文件名”，就能把排查范围缩小。',[
 ('安装过程提前结束','有用户报告，全新安装桌面版时出现退出码 1。仅凭退出码无法判定是依赖、权限还是网络问题。',[12956]),
 ('文件已经存在，加载器却看不到','反馈涉及共享模型目录和嵌套子目录。对用户而言，下载完成之后还需要确认当前后端实际扫描了哪些路径。',[2910,3783,10711]),
 ('文件可选也未必能加载','另有主帖报告 PIXART 权重加载失败。它提示我们还应单独确认架构与节点兼容性，现有标题不足以定位根因。',[4186])],
 '在首启引导中按安装、发现、加载分流，显示当前模型目录和扫描结果。','在相同系统版本下，比较有无路径提示时找到指定模型所需的操作步骤，再单独检查首次生成。'),
 ('设置随图保存，还需要能够读回来','导出时写入元数据只是第一步。复用还取决于哪些字段被保留，以及重新导入时能否恢复原来的工作流。',[
 ('InvokeAI · 参数丢失','有报告指出面部工具和处理前缩放设置未随图片保存或恢复。',[1101,7335]),
 ('Fooocus · 跨工具读写','用户提出使用标准元数据格式，也有用户报告关闭 LoRA 时应用其他前端的元数据出错。',[2640,2545])],
 '导出前展示将保存的参数，并标出导入时无法还原的字段。','固定一套含 LoRA 的工作流，比较导出前后参数差异，分别记录同工具与跨工具结果。'),
 ('局部重绘，先能画准，再能改小','两个社区都讨论了如何控制遮罩。选取的 ComfyUI 案例侧重绘制和保存，Fooocus 案例则提出更细的选择与局部修改需求。',[
 ('ComfyUI · 绘制与反馈','有移动设备用户无法绘制，还有人希望调节图层透明度或增加填充工具。',[6045,9925]),
 ('Fooocus · 选择与修正','两条建议分别涉及点击选择区域，以及只清除或修改已有遮罩的一小块。',[3539,3801])],
 '把创建选区与修正选区分成两个任务，先验证基础绘制与保存，再测试局部擦除。','在同一张测试图上完成选区、修边和保存，按设备记录重画次数与失败步骤。')]
sys.path.insert(0,str(WEB.parent))
from backend.engine import research
def stream(req,send):
 k=req.get('case')
 if k is not None:
  if type(k)!=int or k not in range(3):raise ValueError
  q,ps,ts=cases[k]
 else:
  q=req.get('question');ps=req.get('products',[])
  if not isinstance(q,str) or not q.strip() or len(q)>220 or not eligible(q) or type(ps)!=list or any(x not in products for x in ps):raise ValueError
  named=[p for p in products if p.lower() in q.lower()]
  if ps and any(p not in ps for p in named):raise ValueError
  ps=list(dict.fromkeys(ps or named or products))
  def emit(e):
   send(dict(step=e['tool'],note=str(e['summary'])[:100],status=e['status']))
  r=research(q,products=ps,emit=emit)
  if r['status']!='completed':
   yield dict(error=r.get('answer') or '请补充研究对象与主题，或调整产品范围。')
   return
  ev=[dict(x,day=x['created_at'][:10],label=topics.get(x.get('tid'),'研究摘录')) for x in r['citations']]
  facts=r['findings']
  parts=[('研究发现' if i==0 else '补充观察',re.sub(r'见 (?:\[\d+\])+','',s),[int(j)-1 for j in re.findall(r'\[(\d+)\]',s) if 0<int(j)<=len(ev)]) for i,s in enumerate(facts[1:])]
  yield dict(report=dict(q=q,history=False,title=r['title'],summary=facts[0] if facts else r['answer'],parts=parts,idea=' '.join(r['recommendations']),test=r['method'],counts=r['counts'],ev=ev,limits=' '.join(r['limits']),elapsed=r['elapsed']))
  return
 yield dict(step='确定研究范围',note=' · '.join(ps))
 with snapshot() as d:
  counts={p:d.execute('select count(*) from l1 where product=?',(p,)).fetchone()[0] for p in ps}
  yield dict(step='读取研究库',note=f'{sum(counts.values()):,} 条范围内主帖')
  candidates=[]
  for p in ps:
   for t in ts:
    for x in d.execute("""select a.tid,a.id,a.product,a.number,a.quote,a.url,date(a.created_at) day,
     case when instr(b.title,a.quote)>0 then b.title else b.body end source
     from accepted a join l1 b using(id) where b.disposition='eligible' and a.tid=? and a.product=? and b.product=a.product and b.url=a.url and a.created_at=b.created_at and b.number=a.number order by a.number""",(t,p)):
     candidates.append(dict(x))
  yield dict(step='定位主题证据',note=f'{len(candidates)} 条候选')
  ev=[]
  for x in candidates:
   src=x.pop('source') or '';quote=x['quote'];offset=src.find(quote)
   if offset<0 or not eligible(quote) or not re.fullmatch(r'https://github.com/[\w.-]+/[\w.-]+/issues/\d+',x['url']):continue
   x['offset']=offset;x['label']=topics[x['tid']];ev.append(x)
  yield dict(step='核验原文与出处',note=f'{len(ev)} 条可展示')
  if not ev:yield dict(error='这个范围没有可展示的核验摘录。请调整产品范围或主题。');return
  title,summary,sections,idea,test=editorial[k]
  parts=[(h,s,[next(i for i,x in enumerate(ev) if x['number']==n) for n in refs]) for h,s,refs in sections]
  yield dict(report=dict(q=q,history=k is not None,title=title,summary=summary,parts=parts,idea=idea,test=test,counts=counts,ev=ev))
class Page(BaseHTTPRequestHandler):
 def log_message(self,*args):pass
 def do_GET(self):
  name=urlsplit(self.path).path.strip('/') or 'index.html'
  if name=='meta':data=json.dumps(meta).encode();mime='application/json'
  elif name in ('index.html','ui.css','ui.js','fox.svg','wild.svg'):
   data=(WEB/name).read_bytes();mime=mimetypes.guess_type(name)[0]
  else:return self.send_error(404)
  self.send_response(200);self.send_header('Content-Type',mime+'; charset=utf-8');self.send_header('Content-Length',str(len(data)));self.send_header('Cache-Control','no-store');self.send_header('Content-Security-Policy',"default-src 'self'; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'; object-src 'none'");self.end_headers();self.wfile.write(data)
 def do_POST(self):
  if self.path!='/query' or self.headers.get('Content-Type')!='application/json' or self.headers.get('Host')!='127.0.0.1:8612':return self.send_error(403)
  self.send_response(200);self.send_header('Content-Type','application/x-ndjson');self.end_headers()
  def send(x):self.wfile.write(json.dumps(x).encode()+b'\n');self.wfile.flush()
  try:
   req=json.loads(self.rfile.read(min(4096,int(self.headers.get('Content-Length','0')))))
   for result in stream(req,send):send(result)
  except (BrokenPipeError,ConnectionResetError):return
  except Exception:send(dict(error='请核对问题和所选产品范围，移除隐私或链接后重试。'))
if __name__=='__main__':ThreadingHTTPServer(('127.0.0.1',8612),Page).serve_forever()

