"""Run from V2 with python -m upgrade.assess dev|holdout VERSION. Local deterministic policy only."""
import json,time,datetime,sys,threading,uuid,sqlite3,hashlib,traceback
from pathlib import Path
from contextlib import closing
import sources21 as src
from backend.bounded import execute,Stop
P=Path(__file__).parent
def run(t,version):
    i,q,v,status,key,chart,products,*flags=t
    if v=='new':v=version
    x=dict(question=q,version=v)
    if 'repo' in flags:x['sources']=[r['repo'] for r in src.catalog(v)['sources'] if r['product']==products[0]]
    if 'window' in flags:
        rows=[r for r in src.catalog(v)['sources'] if r['product'] in products]
        row={'from':max(r['from'] for r in rows),'to':min(r['to'] for r in rows)}
        x.update({k:row[k] for k in ('from','to')})
    if 'limited' in flags:x['limited']=True
    events=[];start=time.monotonic()
    try:r=execute(x,events.append,threading.Event(),uuid.uuid4().hex)
    except Stop as e:r=dict(status=e.status,reason=e.reason)
    except Exception as e:r=dict(status='exception',reason=type(e).__name__)
    z=dict(id=i,request=x,expected=status,actual=r['status'],elapsed=time.monotonic()-start,tools=[e['tool'] for e in events if e['status']=='completed'],report=r)
    checks={'status':r['status']==status}
    if status=='completed' and checks['status']:
        s=r['scope'];checks['products']=set(s['products'])==set(products)
        checks['version']=s['version']==v;checks['skill']=r['skill']==key
        checks['minimal']=not ('数量' in q or '总数' in q) or 'search' not in z['tools']
        for y in ['2024','2025']:
            if y in q:checks['date']=s['from']==y+'-01-01' and s['to']==y+'-12-31'
        if 'limited' in flags:checks['limit']=s['to']=='2026-12-14' and any('未覆盖' in a for a in r['limits'])
        if 'window' in flags:checks['window']=all(s[k]==x[k] for k in ['from','to'])
        with closing(src.read(src.dbpath(v))) as d:
            counts={}
            for p in products:
                rows=d.execute("select id from l1 where product=? and substr(created_at,1,10) between ? and ? and repo in ("+','.join('?'*len(s['sources']))+")",[p,s['from'],s['to'],*s['sources']]).fetchall()
                counts[p]=len(set(rows))
            checks['stats']=counts==r['counts'] and sum(counts.values())==r['total']
            if 'repo' in flags:checks['source']=s['sources']==x['sources']
            if i in ['D02','D04','H02','H03','H05','H06']:
                checks['supporting_products']={c['product'] for c in r['citations']}==set(products)
                checks['action']=bool(r['recommendations'] and r['limits'])
            for j,c in enumerate(r['citations']):
                a=d.execute("select title,body,product,url,created_at,repo from l1 where id=? and disposition='eligible'",(c['issue_id'],)).fetchone()
                checks['quote'+str(j)]=bool(a and a[2]==c['product'] and a[3]==c['url'] and s['from']<=a[4][:10]<=s['to'] and a[5] in s['sources'] and (c['quote'] in a[0] or c['quote'] in a[1]))
            if chart:
                a=r.get('chart',{})
                checks['chart']=a.get('analysis')==chart and a['version']==v and a['denominator']==sum(counts.values()) and bool(a['limits']) and all(sum(row['value'] or 0 for row in a['rows'] if row['product']==p)==n for p,n in counts.items())
    z.update(checks=checks,passed=all(checks.values()));return z
def files():
    return {str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in map(Path,['backend/engine.py','backend/scope.py','backend/bounded.py','skills/registry.json','sources21/__init__.py','charts21/__init__.py','upgrade/tasks.json','upgrade/assess.py'])}
if __name__=='__main__':
    mode=sys.argv[1];dev=mode.startswith('dev')
    assert dev or mode=='holdout'
    if not dev:assert files()==json.loads((P/'lock.json').read_text())
    with (P/(mode+'.jsonl')).open('x',encoding='utf8') as f:
        for t in json.loads((P/'tasks.json').read_text()):
            if t[0].startswith('D')==dev:
                a=run(t,sys.argv[2]);print(a['id'],a['passed'],a['actual'],[k for k,v in a['checks'].items() if not v]);print(json.dumps(a,ensure_ascii=False),file=f,flush=True)

