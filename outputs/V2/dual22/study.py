"""Single-shot paired experiment. Only the service runner accesses the generation gateway."""
from pathlib import Path
import math,datetime,sys,statistics,hashlib,threading,json,time,collections
from contextlib import closing
from dual22 import agent as bot
from upgrade.assess import files
from backend.scope import Stop
import sources21 as src,gateway
P=Path('dual22')
load=lambda p:json.loads(Path(p).read_text(encoding='utf8'))
def lines(name):return [json.loads(a) for a in Path(name).read_text(encoding='utf8').splitlines()]
protocol=load(P/'protocol.json')
def digest(name):
    with open(name,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def lock(v):
    assert files()==load('upgrade/lock.json')
    return {str(p):digest(p) for p in [P/'protocol.json',P/'agent.py',P/'study.py','retrieval22/__init__.py','rag22/__init__.py','gateway.py',*map(src.dbpath,['v0','v2',v])]}|files()
def assess(t,req,r,j):
    i,q,_,expected,skill,chart,ps,*flags=t
    c=dict(status=r.get('status')==expected)
    if not c['status'] or expected!='completed':return c
    s=r['scope'];v=req['version']
    c.update(version=s['version']==v,products=set(s['products'])==set(ps),skill=r['skill']==skill)
    for yr in ['2024','2025']:
        if yr in q:c['year']=s['from']==yr+'-01-01' and s['to']==yr+'-12-31'
    if 'window' in flags:c['window']=all(req[k]==s[k] for k in ['from','to'])
    if 'repo' in flags:c['sources']=s['sources']==req['sources']
    if 'limited' in flags:c['limit']=s['to']=='2026-12-14' and any('未覆盖' in x for x in r['limits'])
    with closing(src.read(src.dbpath(v))) as d:
        sql='select product,count(distinct id) from l1 where substr(created_at,1,10) between ? and ? and repo in ('+','.join('?'*len(s['sources']))+') group by 1'
        truth=dict.fromkeys(ps,0);truth.update(dict(d.execute(sql,[s['from'],s['to'],*s['sources']])))
        if i not in protocol['open'] or i in protocol['mixed'] or r.get('total') is not None:
            c['stats']=r.get('counts')==truth and r.get('total')==sum(truth.values())
        if chart:
            a=r.get('chart',{})
            c['chart']=a.get('analysis')==chart and a['version']==v and a['denominator']==sum(truth.values()) and bool(a['limits']) and set(a['filters']['products'])==set(ps) and all(sum(row['value'] or 0 for row in a['rows'] if row['product']==p)==n for p,n in truth.items())
        if i in protocol['open']:
            refs=r.get('citations',[])
            c['products_cited']={x['product'] for x in refs}==set(ps)
            for k,x in enumerate(refs):
                a=d.execute("select product,url,title,body,repo,substr(created_at,1,10) from l1 where id=? and disposition='eligible'",(x['issue_id'],)).fetchone()
                c['ref'+str(k)]=bool(a and x['product']==a[0] and x['url']==a[1] and (x['quote'] in a[2] or x['quote'] in a[3]) and a[4] in s['sources'] and s['from']<=a[5]<=s['to'])
            c['reviewed']=bool(j)
            for k in ['support','coverage','action']:c[k]=j.get(k) is True
    return c
def run(t,old,arm,prefix='study'):
    i=t[0];start=time.monotonic();q=t[1];req=old['request'];ev=[]
    kind='综合' if i in protocol['mixed'] else '定性' if i in protocol['open'] else '边界' if t[3]!='completed' else '统计'
    key='eval-v22-'+prefix+'-'+arm+'-'+i
    if gateway.bill(key)['calls']:raise RuntimeError('禁止复跑')
    try:
        if arm=='legacy':
            r=old['report'].copy()
            if i in protocol['open'] and r.get('citations'):r['generated']=bot.generate(q,r,key)
        else:r=bot.execute(req,ev.append,threading.Event(),key.removeprefix('eval-v22-'),True,arm=arm,experiment=True)
    except Stop as e:r=dict(status=e.status,reason=e.reason)
    except Exception as e:r=dict(status='error',reason=type(e).__name__)
    elapsed=time.monotonic()-start+(old['elapsed'] if arm=='legacy' else 0)
    b=gateway.bill(key);judge={}
    if i in protocol['open'] and r['status']=='completed':
        try:judge=bot.review(q,r,key)
        except Exception as exc:r['judge_error']=type(exc).__name__
    judged=gateway.bill(key)
    checks=assess(t,req,r,judge)
    tools=[z['tool'] for z in r.get('trace',[]) if z['tool'] not in ('scope','synthesis','report')]
    return dict(arm=arm,id=i,kind=kind,request=req,elapsed=elapsed,bill=b,including_judge=judged,tools=tools,report=r,judge=judge,checks=checks,passed=all(checks.values()))
def summary(f):
    rows=lines(f)
    def stats(rr):
        def ratio(vals):
            vals=list(vals);return [sum(vals),len(vals)]
        checks=[r['checks'] for r in rr]
        ts=sorted(r['elapsed'] for r in rr)
        o=dict(pass_n=ratio(r['passed'] for r in rr),mean=statistics.mean(ts),p95=ts[math.ceil(len(ts)*.95)-1],tools=sum(len(r['tools']) for r in rr),tokens=sum(r['bill']['inp']+r['bill']['out'] for r in rr),cost=sum(r['bill']['cost'] for r in rr),including_judge=sum(r['including_judge']['cost'] for r in rr),reserved=sum(r['including_judge']['reserved'] for r in rr))
        o['refs']=ratio(v for c in checks for k,v in c.items() if k.startswith('ref'))
        for k in ['chart','stats','reviewed','support','coverage','action']:
            o[k]=ratio(c[k] for c in checks if k in c)
        o['groups']={k:ratio(x['passed'] for x in rr if x['kind']==k) for k in ['统计','定性','综合','边界']}
        o['failures']={r['id']:[k for k,v in r['checks'].items() if not v] for r in rr if not r['passed']}
        return o
    return {arm:stats([r for r in rows if r['arm']==arm]) for arm in sorted(set(r['arm'] for r in rows))}
if __name__=='__main__':
    mode,v=sys.argv[1:]
    if mode=='seal':
        with (P/'freeze.json').open('x') as f:json.dump(lock(v),f,indent=2)
        sys.exit()
    assert mode in ('dev','holdout')
    if mode=='holdout':assert lock(v)==load(P/'freeze.json')
    tasks=load('upgrade/tasks.json')
    baseline={r['id']:r for r in lines('upgrade/'+('dev2' if mode=='dev' else mode)+'.jsonl')}
    arms=['A0','A1','A2','A3','legacy']
    name=P/(mode+'.jsonl')
    with name.open('x',encoding='utf8') as f:
        for i,t in enumerate(tasks):
            if t[0] not in baseline:continue
            for arm in arms[i%5:]+arms[:i%5]:
                r=run(t,baseline[t[0]],arm)
                print(json.dumps(r,ensure_ascii=False),file=f,flush=True)
                print(r['id'],arm,r['passed'],r['report']['status'],round(r['elapsed'],2),flush=True)
    assert len(lines(name))==(40 if mode=='dev' else 60)
    (P/(mode+'.json')).write_text(json.dumps(summary(name),ensure_ascii=False,indent=2),encoding='utf8')

