"""Offline only. python run.py TRUSTED_006_FOLDER NEW_PRIVATE_OUTPUT [dev|validation]"""
from pathlib import Path
import csv,datetime,hashlib,json,math,os,re,sys,time,collections
base=Path(__file__).resolve().parents[1]
bundle,out=map(lambda p:Path(p).resolve(),sys.argv[1:3])
split=sys.argv[3]
assert split in ('validation','dev') and base.parents[1] not in out.parents
f=base/'datasets/tasks.json'
norm=lambda p:p.read_bytes().replace(b'\r\n',b'\n')
sha=lambda p:hashlib.sha256(norm(p)).hexdigest()
assert sha(f)==json.loads((base/'protocols/freeze.json').read_text('utf8'))['sha256']
for k in ['IC_PUBLIC_ENABLED','IC_PUBLIC_API_KEY']:os.environ.pop(k,None)
sys.path[:0]=[str(bundle),str(base.parents[1]/'v3')]
import service,research
service.init()
import retrieval22 as rr
e=research.Research()
out.mkdir(exist_ok=False)
config=dict(snapshot=hashlib.sha256(e.path.read_bytes()).hexdigest(),protocol=sha(f),engine=sha(Path(research.__file__)),model='本地向量，生成关闭',prompt=None,split=split,started=datetime.datetime.now().isoformat())
samples=[]
def log(**r):
 r['ms']=round((time.perf_counter()-t)*1000,2)
 samples.append(r)
 with (out/'raw.jsonl').open('a',encoding='utf8') as stream:print(json.dumps(dict(r,task=task,config=config),ensure_ascii=False),file=stream)
with (out/'blind.csv').open('x',encoding='utf-8-sig',newline='') as fo,e.read() as d:
 w=csv.writer(fo);w.writerow('id,question,url,relevance,support,omission,error,annotator,version'.split(','))
 for task in json.loads(f.read_text('utf8')):
  if task['split']!=split:continue
  req=task['request'];ps=req['products'];qid=task['id']
  s=dict(req,layer='L1',version='v2',sources=[e.repos[p] for p in ps],keyword='')
  expected={p:d.execute('select coalesce(sum(n),0) from totals where product=? and day between ? and ?',(p,s['from'],s['to'])).fetchone()[0] for p in ps}
  if 'R2' in task['tools']:
   union=set()
   for m in ['literal','R0','R1','R2','R3']:
    q=task['query'];t=time.perf_counter()
    if m=='literal':
     ids=rr.keyword(d,re.findall(r'\w+',q.lower()),s,rr.scope_ids(d,s))
     urls=[]
     for i in ids:
      cur=d.execute('select * from l1 where id=?',(i,));row=dict(zip([c[0] for c in cur.description],cur.fetchone()))
      if rr.quote(row,None,[]):urls.append(row['url'])
      if len(urls)==5:break
    else:urls=[x['url'] for x in rr.retrieve(d,s,q,m,5)]
    log(arm=m,id=qid,urls=urls);union.update(urls)
   for url in sorted(union):w.writerow([qid,req['question'],url]+['']*6)
  for m in 'BCD':
   t=time.perf_counter()
   try:
    r=e.run(req,m)
    ok=r['counts']==expected and task['method']!='拒绝外推'
    log(arm=m,id=qid,result=r,scope=ok,steps=len(r['plan']['steps']),sources=len(r['ev']),sides=len({x['product'] for x in r['ev']}),route=research.route(req['question'])==task['method'],expected=expected)
   except Exception as ex:
    refuse=type(ex).__name__=='Stop' and task['method']=='拒绝外推'
    log(arm=m,id=qid,error=type(ex).__name__,detail=str(ex)[:100],scope=refuse,route=refuse,expected=expected)
report=dict(config=config,groups={})
for m in dict.fromkeys(x['arm'] for x in samples):
 rows=[x for x in samples if x['arm']==m];times=sorted(x['ms'] for x in rows);n=len(rows)
 entry=dict(n=n,mean=round(sum(times)/n,2),p50=times[(n-1)//2],p95=times[math.ceil(n*.95)-1])
 if m in 'BCD':
  entry.update(scope=sum(x['scope'] for x in rows),route=sum(x['route'] for x in rows) if m!='B' else None,errors=sum('error' in x and not x['scope'] for x in rows),steps=sum(x.get('steps',0) for x in rows),sources=sum(x.get('sources',0) for x in rows),both=sum(x.get('sides',0)>1 for x in rows),extra=sum('弱侧补查' in str(x.get('result',{}).get('activities')) for x in rows))
 else:entry.update(any_result=sum(bool(x['urls']) for x in rows),returned=sum(len(x['urls']) for x in rows))
 report['groups'][m]=entry
print(report['groups'])
(out/'aggregate.json').write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf8')
