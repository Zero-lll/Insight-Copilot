"""Versioned GitHub ingestion. Only an authorised host may invoke sync."""
from pathlib import Path
from datetime import datetime,timedelta,date,timezone
from contextlib import closing
from threading import Lock
from typing import Protocol
import importlib.util,sqlite3,os,re,shutil,time,json,hashlib,secrets,urllib.request,urllib.parse,urllib.error
ROOT=Path(__file__).resolve().parents[1]
RUN=ROOT/'runtime/v21'
BASE=ROOT.parent/'InsightCopilot/data/business.sqlite'
mutex=Lock()
def now():return datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
def read(p):return sqlite3.connect(p.resolve().as_uri()+'?mode=ro',uri=True)
def versions():return sorted((f.stem for f in RUN.glob('v*.sqlite') if re.fullmatch('v[0-9]+',f.stem)),key=lambda x:int(x[1:]))
def init():
 with mutex:
  RUN.mkdir(parents=True,exist_ok=True)
  if not (RUN/'v0.sqlite').exists():
   with closing(read(ROOT.parent/'stage3/raw.sqlite')) as old:
    start,end=old.execute('select min(since),max(until) from runs where finished is not null').fetchone()
   temp=RUN/'seed.tmp'
   shutil.copyfile(BASE,temp)
   with closing(sqlite3.connect(temp)) as d,d:
    d.executescript("""
    create unique index if not exists feedback_id on l1(id);
    create unique index if not exists feedback_number on l1(repo,number);
    create table sources(repo text primary key collate nocase, product text, lo text, hi text, checkpoint text, source_type text default 'github');
    create table updates(version text primary key, data text);
    create table observed(id integer primary key,collected_at text,language text,version text);
    create table quarantine(id integer primary key,repo text,updated_at text,reason text);
    create view feedback as select product as product_id, 'github' as source_type,repo as source_id,l1.*,coalesce(collected_at,checkpoint) as collected,
      coalesce(language,'und') as lang, label_group as feedback_type,disposition as quality_status,
      case when disposition='eligible' then 'screened' else 'hold' end privacy_status,
      case when exists(select 1 from accepted a where a.id=l1.id) then 'verified' when exists(select 1 from l2 b where b.id=l1.id) then 'exploratory' else 'unclassified' end evidence_status,
      coalesce(version,'v0') as data_version from l1 join sources using(repo,product) left join observed using(id);
    """)
    d.execute("insert into sources(repo,product,lo,hi,checkpoint) select distinct repo,product,?,?,? from l1",(start[:10],end[:10],end))
   temp.replace(RUN/'v0.sqlite')
 return dbpath()
def dbpath(version='latest'):
 vs=versions()
 if not vs:init();vs=versions()
 if version=='latest':version=vs[-1]
 if version not in vs:raise ValueError('数据版本不存在')
 return RUN/(version+'.sqlite')
def catalog(version='latest'):
 p=dbpath(version)
 with closing(read(p)) as d:
  d.row_factory=sqlite3.Row
  rows=d.execute("""select s.product,s.repo,s.product product_id,s.repo source_id,s.source_type,s.lo as "from",s.hi as "to",s.checkpoint updated_at,substr(min(l.created_at),1,10) as first,substr(max(l.created_at),1,10) as last,count(l.id) count,count(b.id) classified,count(case when l.disposition='eligible' then 1 end) eligible from sources s left join l1 l on l.repo=s.repo left join l2 b on b.id=l.id group by s.repo order by s.product""")
  out=[dict(r,quality=f"可用 {r['eligible']} / {r['count']}") for r in rows]
  runs=[json.loads(r[0]) for r in d.execute("select data from updates order by rowid desc")]
 return dict(version=p.stem,versions=versions(),sources=out,runs=runs)
def module(name,path):
 spec=importlib.util.spec_from_file_location(name,ROOT.parent/path)
 m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
 return m
scrub=module('clean21','stage3/privacy.py').clean
mask=module('mask21','stage3/mask.py')
risks=module('risks21','InsightCopilot/privacy.py').risks
boilerplate=module('templates21','stage3/templates.py').boilerplate
class NoRedirect(urllib.request.HTTPRedirectHandler):
 def redirect_request(self,*args):raise ValueError('仓库地址已迁移，请使用当前地址')
opener=urllib.request.build_opener(NoRedirect)
net=Lock()
last=0
blocked=0
def stop(cancel):
 if cancel and cancel.is_set():raise ValueError('同步已取消，保留已完成页面')
def wait(seconds,cancel):
 if cancel:cancel.wait(seconds);stop(cancel)
 else:time.sleep(seconds)
def canonical(repo):
 if not isinstance(repo,str):raise ValueError('需要 GitHub 仓库')
 repo=re.sub('^https://github[.]com/','',repo.strip(),flags=re.I).rstrip('/').removesuffix('.git')
 if not re.fullmatch(r'[a-zA-Z0-9][a-zA-Z0-9-]{0,38}/[a-zA-Z0-9_.-]{1,100}',repo) or repo.split('/')[-1] in ('.','..'):raise ValueError('需要公开 GitHub owner/repo 地址')
 return repo
class SourceAdapter(Protocol):
 def validate(self,repo):...
 def estimate(self,repo,lo,hi,since):...
 def page(self,repo,since,page,mode):...
 def normalize(self,x,plan):...

class GitHubAdapter:
 def __init__(self,cancel=None):
  self.cancel=cancel;self.requests=0
 def get(self,path,**params):
  global last,blocked
  req=urllib.request.Request('https://api.github.com/'+path+'?'+urllib.parse.urlencode(params),headers={'Accept':'application/vnd.github+json','User-Agent':'Insight-Copilot-research/2.1'})
  with net:
   for attempt in range(3):
    stop(self.cancel)
    if time.time()<blocked:raise ValueError('GitHub 请求额度不足，稍后重试')
    wait(max(0,1+last-time.monotonic()),self.cancel);last=time.monotonic()
    self.requests+=1
    try:
     with opener.open(req,timeout=16) as r:
      if r.headers.get('X-RateLimit-Remaining')=='0':blocked=float(r.headers.get('X-RateLimit-Reset',time.time()+60))+1
      return json.load(r),r.headers.get('Link','')
    except urllib.error.HTTPError as e:
     if e.code in (403,429):
      blocked=max(time.time()+int(e.headers.get('Retry-After','60')),int(e.headers.get('X-RateLimit-Reset','0')) if e.headers.get('X-RateLimit-Remaining')=='0' else 0)+1
      raise ValueError('GitHub 访问受限，最早重试时间 '+datetime.fromtimestamp(blocked).isoformat(timespec='seconds')) from None
     if e.code<500:raise ValueError('仓库不存在、非公开或不支持此查询') from None
    except (OSError,json.JSONDecodeError):pass
    if attempt<2:wait(2**attempt,self.cancel)
   raise ValueError('GitHub 网络异常，稍后重试可恢复进度')
 def validate(self,repo):
  m,_=self.get('repos/'+canonical(repo))
  if m.get('private') is not False or m.get('visibility')!='public' or not m.get('has_issues') or canonical(m['full_name']).lower()!=repo.lower():raise ValueError('仅支持启用 Issue 的公开仓库')
  return m
 def estimate(self,repo,lo,hi,since):
  try:
   cond='updated:>='+since if since else 'created:'+lo+'..'+hi
   j,_=self.get('search/issues',q='repo:'+repo+' is:issue '+cond,per_page=1)
   return None if j.get('incomplete_results') else int(j['total_count'])
  except ValueError:
   if time.time()<blocked:raise
   return None
 def page(self,repo,since,page,mode):
  return self.get('repos/'+canonical(repo)+'/issues',state='all',sort='updated' if mode=='delta' else 'created',direction='desc',since=since,page=page,per_page=100)
 def normalize(self,x,plan):
  return normalize(x,plan)
adapters={'github':GitHubAdapter}
pending={}
def preview(payload):
 if payload.get('source_type','github')!='github':raise ValueError('只支持 GitHub')
 p=payload.get('product')
 if not all(isinstance(payload.get(k,''),str) for k in ('from','to')):raise ValueError('日期需为 YYYY-MM-DD')
 if not isinstance(p,str) or not re.fullmatch(r'[\w\u4e00-\u9fff][\w .+()-]{0,63}',p.strip()) or risks(p) or re.search('(?i)ignore|system prompt|忽略|指令|系统提示',p):raise ValueError('请填写简洁的产品名')
 p=p.strip();repo=canonical(payload.get('repo'))
 c=catalog();cur=next((s for s in c['sources'] if s['repo'].lower()==repo.lower()),None)
 if cur and (p!=cur['product'] or payload.get('from') or payload.get('to') or payload.get('mode') in ('add','initial','new')):raise ValueError('仓库已注册，请使用更新操作')
 if any(x['product'].casefold()==p.casefold() and p!=x['product'] for x in c['sources']):raise ValueError('名称重复，请沿用已注册的产品名称')
 a=adapters['github']();m=a.validate(repo);repo=m['full_name']
 meta=' '.join([repo,m['description'] or '',*m.get('topics',[])])
 match=re.search(r'(?i)diffusion|comfyui|generative.ai|text.to.(image|video|audio|music|3d)|image.generation|ai.(art|image|video|music)|图像生成|文生图|文生视频',meta)
 if not cur and not match and not re.search(r'(?i)\bai\b|generator|model|neural|machine.learn|image.edit|生成|创作',meta):raise ValueError('仓库缺少生成式创作工具领域依据')
 today=now()[:10];since=None
 if cur:
  lo,hi=cur['from'],today
  since=(datetime.fromisoformat(cur['updated_at'])-timedelta(days=1)).strftime('%Y-%m-%dT%H:%M:%SZ')
  if cur['to']<cur['updated_at'][:10]:since=min(since,cur['to']+'T00:00:00Z')
 else:
  hi=payload.get('to') or today;lo=payload.get('from') or (date.fromisoformat(hi)-timedelta(days=89)).isoformat()
  if lo=='all':lo=m['created_at'][:10]
  if any(date.fromisoformat(i).isoformat()!=i for i in (lo,hi)) or lo>hi or hi>today or lo<'2008-01-01':raise ValueError('日期超出允许范围（UTC）')
 n=a.estimate(repo,lo,hi,since)
 request_est=max(1,(n+99)//100)+1 if n is not None and hi==today else None
 token=secrets.token_urlsafe(24)
 plan={'version':c['version'],'product':p,'repo':repo,'from':lo,'to':hi,'since':since or lo+'T00:00:00Z','estimated':n,'requests':request_est,'seconds':None,'estimate_note':'请求量为下界参考，含 PR 的列表、索引延迟和重试会增加实际耗时','cost':0,'needs_confirmation':not cur and not match,'description':mask.protect(scrub(m['description'] or ''))[:180],'mode':'delta' if cur else 'initial','token':token,'preview_requests':a.requests}
 for k in list(pending):
  if pending.get(k,(0,))[0]<time.time():pending.pop(k,None)
 pending[token]=(time.time()+900,plan.copy())
 return plan
def normalize(x,plan):
 if 'pull_request' in x:return None
 repo=plan['repo'];i=x['id'];n=x['number'];ct=x['created_at'];ut=x['updated_at']
 if type(i)!=int or type(n)!=int or x['html_url'].lower()!=f'https://github.com/{repo}/issues/{n}'.lower() or datetime.fromisoformat(ct)>datetime.fromisoformat(ut):raise ValueError('来源字段不一致')
 if not plan['from']<=ct[:10]<=plan['to']:return None
 title,body=mask.safe(scrub(x['title']),scrub(x.get('body')))
 body='\n'.join(l.strip() for l in body.splitlines() if l.strip() and not boilerplate(l.strip()))
 labels=[mask.protect(scrub(z['name'])) for z in x.get('labels',[])]
 la=json.dumps(labels,ensure_ascii=False)
 text=title+'\n'+body
 keep={'id':i,'ut':ut}
 if title=='[restricted]' or risks(text+' '+la) or re.search(r'(?i)ignore (all|previous)|忽略.*指令|system message|prompt injection',text):return dict(keep,hold='privacy')
 if re.search(r'(?i)automated dependency update|this issue was automatically (created|generated)|automated security scan|buy followers|crypto giveaway',text) or re.fullmatch(r'(?i)\W*(deleted|spam|withdrawn|wrong repo|test|xxx|please delete it|closed)\W*',body):return dict(keep,hold='excluded')
 if (x.get('user') or {}).get('type')=='Bot' or x.get('state_reason')=='duplicate' or re.search('duplicate|spam',la,re.I):return dict(keep,hold='excluded')
 if not title or len(re.findall(r'[^\W\d_]',re.sub(r'\[.*?\]','',body)))<4:return dict(keep,hold='insufficient')
 group=next((g for pat,g in [('bug|regression','bug'),('feature|enhancement','feature'),('support|question','support')] if re.search(pat,la,re.I)),'other' if labels else 'unlabelled')
 language=next((code for rx,code in [('[ぁ-ヿ]','ja'),('[一-龥]','zh'),('[가-힣]','ko')] if len(re.findall(rx,text))>=5),'und')
 try:
  import pycld2
  reliable,_,langs=pycld2.detect(text[:4000],isPlainText=True)
  if reliable:language=langs[0][1]
 except (ImportError,ValueError,RuntimeError):pass
 return dict(keep,lang=language,row=[i,plan['product'],ct,x['html_url'],title,body,'clean',ct[:4],repo,n,la,x['comments'],x.get('reactions',{}).get('total_count'),x['state'],ut,'eligible',group])
def apply(d,row,summary):
 i=row['id'];repo=summary['repo']
 prev=d.execute("select updated_at,repo,title,body from l1 where id=?",(i,)).fetchone()
 held=d.execute("select updated_at,repo from quarantine where id=?",(i,)).fetchone()
 old=prev or held
 if old and old[1].lower()!=repo.lower():raise ValueError('来源归属冲突')
 if old and row['ut']<=old[0]:summary['duplicates']+=1;return
 if prev:
  d.execute("insert into search(search,rowid,title,body) values('delete',?,?,?)",(i,prev[2],prev[3]))
  for t in ('l1','l2','l3','accepted','spans','links','observed'):
   d.execute('delete from '+t+' where id=?',(i,))
 d.execute('delete from quarantine where id=?',(i,))
 if 'hold' in row:
  d.execute('insert into quarantine values (?,?,?,?)',(i,repo,row['ut'],row['hold']))
  summary['isolated']+=1
  if prev:summary['removed']+=1
  return
 d.execute('insert into l1 values (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)',row['row'])
 d.execute('insert into search(rowid,title,body) values(?,?,?)',(i,*row['row'][4:6]))
 d.execute('insert into observed values(?,?,?,?)',(i,now(),row['lang'],summary['version']))
 summary['updated' if prev else 'added']+=1
def sync(payload,emit=lambda e:None,cancel=None):
 if payload.get('confirm') is not True:raise ValueError('需要用户授权')
 token=payload.get('token')
 if not isinstance(token,str):raise ValueError('需预览')
 expiry,p=pending.get(token,(0,None))
 if not p or expiry<time.time():raise ValueError('请重新检查来源')
 if ('repo' in payload and canonical(payload['repo']).lower()!=p['repo'].lower()) or ('product' in payload and payload['product'].strip()!=p['product']):raise ValueError('来源改变，请重新预览')
 if p['needs_confirmation'] and payload.get('domain_confirmed') is not True:raise ValueError('需确认生成式创作领域')
 if not mutex.acquire(False):raise ValueError('正在同步，请等待')
 try:
  if not pending.pop(token,None) or p['version']!=dbpath().stem:raise ValueError('版本已更新，请重新预览')
  def safe_emit(event):
   try:emit(event)
   except (ConnectionError,TimeoutError,OSError):
    if event['stage']!='done':raise ValueError('同步连接已断开')
  return ingest(p,safe_emit,cancel)
 finally:mutex.release()
def ingest(p,emit,cancel):
 def stage(name,message):
  stop(cancel);emit(dict(stage=name,message=message))
 start=time.monotonic()
 repo=p['repo'];a=adapters['github'](cancel)
 base=dbpath(p['version']);v='v'+str(int(base.stem[1:])+1)
 key=hashlib.sha256(json.dumps({k:p[k] for k in ('product','repo','from','to','since','version')},sort_keys=True).encode()).hexdigest()
 temp=RUN/(key+'.partial')
 summary=dict(product=p['product'],repo=repo,version=v,previous=p['version'],added=0,updated=0,duplicates=0,isolated=0,removed=0,cost=0,mode=p['mode'],since=p['since'],preview_requests=p['preview_requests'])
 stage('validate','检查公开仓库权限')
 a.validate(repo)
 if not temp.exists():
  fresh=RUN/'stage.tmp'
  shutil.copyfile(base,fresh)
  with closing(sqlite3.connect(fresh)) as d,d:
   d.execute('drop table if exists progress')
   d.execute('create table progress(page int,marker text,summary text,done int)')
   d.execute('insert into progress values(1,?,?,0)',(now(),json.dumps(summary)))
  fresh.replace(temp)
 with closing(sqlite3.connect(temp)) as d:
  page,marker,prior,done=d.execute('select * from progress').fetchone()
  summary=json.loads(prior);summary['resume_page']=page
  if not done and page>1:summary['resumed']=True
  if not done and page>1:page-=1
  while not done:
   stage('fetch','获取第 %s 页公开反馈'%page)
   batch,links=a.page(repo,p['since'],page,p['mode'])
   if not isinstance(batch,list):raise ValueError('接口返回结构异常')
   stage('clean','清洗并核对 %s 项（含待排除的合并请求）'%len(batch))
   with d:
    for x in batch:
     stop(cancel)
     record=a.normalize(x,p)
     if record:apply(d,record,summary)
    done='rel="next"' not in links or p['mode']=='initial' and any(x['created_at'][:10]<p['from'] for x in batch)
    page+=1
    d.execute('update progress set page=?, summary=?,done=?',(page,json.dumps(summary),done))
  stage('index','核验数据库与全文索引')
  with d:
   if p['mode']=='initial' and not summary['added']:raise ValueError('范围内没有可用主帖，请调整采集范围')
   d.execute('insert or replace into sources(repo,product,lo,hi,checkpoint) values (?,?,?,?,?)',(repo,p['product'],p['from'],p['to'],marker))
   d.execute("insert into search(search,rank) values ('integrity-check',1)")
   if d.execute('pragma quick_check').fetchone()[0]!='ok':raise ValueError('数据完整性失败')
   count,eligible,classified=d.execute("select count(*),sum(l.disposition='eligible'),count(b.id) from l1 l left join l2 b on b.id=l.id where l.repo=?",(repo,)).fetchone()
   summary.update(at=now(),requests=a.requests,seconds=round(time.monotonic()-start,3),index_ok=True,count=count,eligible=eligible or 0,classified=classified,coverage=[p['from'],p['to']],checkpoint=marker)
   summary['before_count']=count-summary['added']+summary['removed']
   d.execute('insert or replace into updates values (?,?)',(v,json.dumps(summary,ensure_ascii=False)))
 stop(cancel)
 temp.replace(RUN/(v+'.sqlite'))
 emit(dict(stage='done',message='完成同步 '+v))
 return summary


