"""IC-N34. Recompute counts locally and export no case text or private ids."""
from pathlib import Path
import json,sys,hashlib,re
from collections import Counter
from contextlib import closing
root=Path(__file__).resolve().parents[3]
sys.path[:0]=[str(root),str(Path(sys.argv[1]).resolve())]
import service,topic_evidence as te,sources21
service.init()
folder=Path(sys.argv[2])
def read(p):return json.loads(p.read_text('utf8'))
proto=root/'evaluation/V3/protocols/novel34.json'
info=read(folder/'config.json')
assert info['protocol']==hashlib.sha256(proto.read_bytes()).hexdigest()
def assess(task,raw,db):
    i,q,a,z,ps,kind,need=task
    r=raw['result']
    if not r:return dict(scope=False),set()
    parts=r['parts']
    ev=r['ev']
    tables=r.get('tables',[])
    urls={x['url'] for x in ev}
    s=r['scope']
    ok=set(s['products'])==set(ps) and s['from']==a and s['to']==z
    totals={}
    ref={}
    dates={}
    for p in ps:
        totals[p]=db.execute('select coalesce(sum(n),0) from totals where product=? and day between ? and ?',(p,a,z)).fetchone()[0]
        rows=db.execute("select substr(created_at,1,10),url,title,body from l1 where product=? and substr(created_at,1,10) between ? and ? and disposition='eligible'",(p,a,z))
        ref[p]=[]
        for d,url,t,b in rows:
            dates[url]=(p,d)
            ref[p].append((d,te.classify(kind,t,b)))
    counts={p:sum(bool(v) for _,v in rows) for p,rows in ref.items()}
    weak=[p for p in ps if counts[p]<2]
    checks=dict(scope=ok and totals==r['counts'],normal=not raw['record']['error'],
        profile=all((x[2],x[3])==(len(ref[x[0]]),counts[x[0]]) for x in r['audit']['rows'] if x[0] in ps) and {x[0] for x in r['audit']['rows']}==set(ps),
        refs=len(urls)==len(ev) and all(dates.get(x['url'])==(x['product'],x['day']) for x in ev))
    test={}
    test['monthly']=any(t.startswith('月度明细') and all(sum(n or 0 for name,m,n,*_ in rows if name==p)==counts[p] for p in ps) for t,h,rows in tables) and (not sum(counts.values()) or any(t.startswith('按月交叉') for t,h,rows in tables))
    test['cross']=any(t.startswith('产品与子主题') and {x[0] for x in rows}==set(ps) and all(n==(sum(label in v for _,v in ref[p]) if ref[p] else None) and d==len(ref[p]) for p,label,n,d in rows) for t,h,rows in tables)
    if 'event' in need:
        cut=re.search(r'\d{4}-\d\d-\d\d',q)[0]
        test['event']=any(t.startswith('更新前后') and len(rows)==2 and rows[0][1]==a and rows[1][1]==cut and rows[1][2]==z and all(den==sum(lo<=d<=hi for d,v in ref[p]) and n==(sum(bool(v) and lo<=d<=hi for d,v in ref[p]) if den else None) for p,lo,hi,n,den in rows) for t,h,rows in tables)
    test['alert']=any(t=='异常筛查' and ('未发现' in msg or any('异常月 ' in h and ids for h,_,ids in parts)) for t,msg,_ in parts)
    test['counter']=any(t=='反例与替代解释' and (bool(ids) or '没有找到' in msg) for t,msg,ids in parts)
    test['idea']=bool(r.get('proposal') and r.get('card',{}).get('refs') and r['card']['fields'].get('观察指标'))
    tally=Counter(e['check']['state'] for e in ev)
    test['state']=any(t=='引用状态核验' and all(f'{k} {n} 条' in msg for k,n in tally.items()) for t,msg,_ in parts) if ev else r['audit']['grade']=='证据不足'
    test['gap']=all(any(p+' · 弱侧补查'==t and '新增' in msg for t,msg,_ in parts) for p in weak)
    test['limit']=checks['profile'] and (not weak or r['audit']['grade'] in ('证据不足','个案展示','样本失衡'))
    checks.update({k:test[k] for k in need.split()})
    return checks,urls
reports=[]
with closing(sources21.read(sources21.dbpath('v2'))) as db:
    for task in read(proto)['tasks']:
        i=task[0]
        sets={}
        for arm in 'FLH':
            raw=read(folder/(i+arm+'.json'))
            checks,sets[arm]=assess(task,raw,db)
            rec=raw['record']
            rec.update(checks=checks,passed=all(checks.values()),sources=len(sets[arm]),profile=[x[:4] for x in raw['result'].get('audit',{}).get('rows',[])])
            reports.append(rec)
            print(i,arm,rec['error'],[k for k,v in checks.items() if not v],rec['calls'],rec['sources'],rec['ms'],rec['profile'] if arm=='H' else '')
        print('H-F,F-H,H xor L',len(sets['H']-sets['F']),len(sets['F']-sets['H']),len(sets['H']^sets['L']))
        for rec in reports[-3:]:
            rec['extra_vs_fixed']=len(sets[rec['arm']]-sets['F'])
            rec['missing_vs_fixed']=len(sets['F']-sets[rec['arm']])
            rec['diff_local']=len(sets[rec['arm']]^sets['L'])
info['records']=reports
with Path(sys.argv[3]).open('x',encoding='utf8') as f:json.dump(info,f,ensure_ascii=False,indent=1)
