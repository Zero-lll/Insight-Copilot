"""V2 metered transport. Only application code can select the two approved routes."""
from pathlib import Path
import contextlib,datetime as dt,json,logging,sqlite3,threading,time,uuid,sys,os,re,hashlib
from backend.scope import safe
ROOT=Path(__file__).resolve().parent
base=ROOT.parents[1]
lib=base/'work/auto/lib'
if lib.is_dir():sys.path.insert(0,str(lib))
from dotenv import dotenv_values
import openai
try:import httpx2 as httpx
except ImportError:import httpx
for name in ('openai','httpx','httpcore','httpx2','httpcore2','dotenv.main'):logging.getLogger(name).disabled=True
END='https://api.openai-proxy.org/v1'
DS='deepseek-v4.1-flash';J='qwen3.7-plus'
RATES={DS:(3.1,12.2),J:(3,12)}
LIMIT=30.
DB=ROOT/'runtime'/'budget.sqlite'
slots=threading.BoundedSemaphore(5)
class BudgetError(RuntimeError):pass
CLOUD=os.environ.get('IC_HOSTED')=='1'
if CLOUD:
 DB=Path(os.environ['IC_METER_DIR'])/'public.sqlite'
 LIMIT=10.
def _config():
 if CLOUD:
  if os.environ.get('IC_PUBLIC_ENABLED')!='1' or not os.getenv('IC_PUBLIC_API_KEY'):raise BudgetError('模型未启用')
  return os.environ['IC_PUBLIC_API_KEY']
 p=base/'.env'
 if not p.is_file():raise ValueError('服务器未配置')
 a=dotenv_values(p,encoding='utf-8-sig',interpolate=False)
 if a.get('CLOSEAI_BASE_URL',END)!=END or not a.get('CLOSEAI_API_KEY'):raise ValueError('服务器配置不可用')
 return a['CLOSEAI_API_KEY']
def ready():
 try:return bool(_config())
 except Exception:return False
@contextlib.contextmanager
def conn():
 DB.parent.mkdir(exist_ok=True)
 with contextlib.closing(sqlite3.connect(DB,timeout=10)) as d:
  with d:
   d.execute("""create table if not exists bill(id text primary key,utc text,task text,model text,returned text,status text,inp int,out int,seconds real,cost real,reserve real,hash text)""")
   yield d
def bill(task_id=None):
 with conn() as d:
  r=d.execute("select total(cost),total(inp),total(out),count(*),total(seconds),total(reserve) from bill"+(' where task=?' if task_id is not None else ''),(() if task_id is None else (task_id,))).fetchone()
  return dict(zip(['cost','inp','out','calls','seconds','reserved'],r))
def _prior():
 p=ROOT.parent/'InsightCopilot/runtime/budget.sqlite'
 if not p.exists():return 0.
 with contextlib.closing(sqlite3.connect(p.as_uri()+'?mode=ro',uri=True)) as d:
  return 32.7223362+d.execute('select total(cny+reserved) from spend').fetchone()[0]
def _book(task,model,amount,fingerprint,token_cap):
 if not re.fullmatch(r'[\w.:-]{1,140}',task):raise ValueError('无效任务标识')
 key=uuid.uuid4().hex
 now=dt.datetime.now(dt.timezone(dt.timedelta(hours=8)) if CLOUD else dt.timezone.utc).isoformat()
 with conn() as d:
  d.execute('begin immediate')
  total=d.execute('select total(cost+reserve) from bill').fetchone()[0]
  daily=d.execute("select total(cost+reserve) from bill where task like 'live-%' and utc>=?",(now[:10],)).fetchone()[0]
  used,n=d.execute('select total(inp+out),count(*) from bill where task=? and model=?',(task,model)).fetchone()
  if not CLOUD and '-v22-' in task and d.execute("select total(cost+reserve) from bill where instr(task,'-v22-')>0").fetchone()[0]+amount>5:raise BudgetError('V2.2 预算已用完')
  if task.startswith('live-v21-') and d.execute("select total(cost+reserve) from bill where task like 'live-v21-%'").fetchone()[0]+amount>10:raise BudgetError('V2.1 预算已用完')
  if CLOUD and (n>=2 or model!=DS or not task.startswith('live-v22-')):raise BudgetError('超出公开调用范围')
  if total+amount>LIMIT or _prior()+total+amount>200 or (task.startswith('live-') and daily+amount>(2.0 if CLOUD else 1.0)) or used+token_cap>12000 or n>=4:
   raise BudgetError('额度受限，请使用历史案例')
  d.execute('insert into bill values(?,?,?,?,?,?,?,?,?,?,?,?)',(key,now,task,model,'','pending',0,0,0,0,amount,fingerprint))
 return key
def call(messages,task_id,judge=False,max_tokens=950,temperature=0,structured=False,tools=None):
 if type(messages)!=list or any(x.get('role') not in ('system','user') or not isinstance(x.get('content'),str) or not safe(x['content']) for x in messages):raise ValueError('本地安全筛查未通过')
 model=J if judge else DS
 if type(max_tokens)!=int or not 1<=max_tokens<=1800:raise ValueError('超出输出上限')
 data=json.dumps(messages,ensure_ascii=False).encode()
 fingerprint=hashlib.sha256(data).hexdigest()
 cap=len(data)+96+(len(json.dumps(tools).encode())+400 if tools else 0)
 if cap+max_tokens>12000:raise ValueError('上下文超限')
 ri,ro=RATES[model];reserve=(cap*ri+max_tokens*ro)/1e6
 token=_config()
 if token.encode() in data:raise ValueError('输入隔离')
 args=dict(model=model,messages=messages,max_tokens=max_tokens,temperature=temperature,extra_body={'enable_thinking':False} if judge else {'thinking':{'type':'disabled'}})
 if tools:
  args.update(tools=tools,tool_choice='required')
 if judge or structured:args['response_format']={'type':'json_object'}
 with slots:
  for attempt in range(1 if CLOUD else 2):
   key=_book(task_id,model,reserve,fingerprint,cap+max_tokens)
   start=time.monotonic()
   try:
    with openai.OpenAI(api_key=token,base_url=END,timeout=30,max_retries=0,http_client=httpx.Client(trust_env=False,follow_redirects=False)) as client:
     response=client.chat.completions.create(**args)
    i,o=response.usage.prompt_tokens,response.usage.completion_tokens
    fee=(i*ri+o*ro)/1e6
    message=response.choices[0].message
    msg=message.content
    if tools:
     calls=message.tool_calls or []
     msg=None
     if len(calls)==1 and calls[0].type=='function':
      fun=calls[0].function
      if fun.name in {t['function']['name'] for t in tools} and json.loads(fun.arguments)=={}:
       msg=fun.name
    if not isinstance(response.model,str) or not re.fullmatch('[a-zA-Z0-9./_:-]{1,65}',response.model) or token in response.model:raise ValueError('model')
    if not 0<=fee<=reserve:raise ValueError('usage')
    valid=response.model in ((DS,DS+'-1017',DS+'-1214','deepseek/deepseek-flash') if model==DS else (J,'qwen/qwen3.7-plus')) and isinstance(msg,str) and token not in msg
    with conn() as d:d.execute("update bill set status='ok',inp=?,out=?,seconds=?,cost=?,reserve=0,returned=? where id=?",(i,o,time.monotonic()-start,fee,response.model,key))
    if not valid:
     with conn() as d:d.execute("update bill set status='invalid_response' where id=?",(key,))
     raise ValueError('invalid')
    return msg
   except Exception as exc:
    code=getattr(exc,'status_code',0)
    with conn() as d:d.execute("update bill set status=?,seconds=? where id=?",('error'+str(code)+'-'+type(exc).__name__,time.monotonic()-start,key))
    if CLOUD or attempt or code not in (0,429,500,502,503,504) or isinstance(exc,ValueError):raise RuntimeError('服务未完成请求 '+str(code)) from None
    time.sleep(5 if code==429 else 1)
