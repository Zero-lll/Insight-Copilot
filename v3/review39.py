"""Versioned, local-only metric contract. Expose no raw text or user fields."""
import re
from hashlib import sha256
from json import dumps

VERSION='issue-mention/1'
LIMIT=120

def attach(report,engine):
    profile=report.get('profile')
    scope=report.get('scope',{})
    if not profile or len(scope.get('topics',[]))!=1:return
    import topic_evidence as te
    kind=scope['topics'][0]
    if kind not in te.RULES:return
    products=scope['products']
    rows=te.scan(tuple(products),scope['from'],scope['to'],kind)
    order=next(([v[1] for v in items if v[0]==items[0][0]] for t,_,items in report.get('tables',[]) if t=='共同子主题' and items),products)
    if sorted(order)!=sorted(products):order=products
    cells=[]
    with engine.read() as db:
        for product in order:
            repo=engine.repos[product]
            if not re.fullmatch(r'[\w.-]+/[\w.-]+',repo):return
            eligible={n:day for n,day in db.execute("""SELECT number,substr(created_at,1,10) FROM l1
              WHERE product=? AND repo=? AND disposition='eligible' AND substr(created_at,1,10) BETWEEN ? AND ?""",
              (product,repo,scope['from'],scope['to']))}
            den,hits=rows[product]
            pr=profile[product]
            if den!=pr['searchable'] or den!=len(eligible):return
            for topic,n in pr['topics'].items():
                matches={}
                for day,url,num,tags in hits:
                    if topic not in tags:continue
                    if eligible.get(num)!=day or url!=f'https://github.com/{repo}/issues/{num}':return
                    matches[num]=[num,day,tags[topic][1]]
                if len(matches)!=n:return
                cells.append(dict(product=product,topic=topic,repo=repo,n=n,den=den,
                    rate=round(n*100/den,2) if den else None,records=list(matches.values())[:LIMIT]))
    report['review39']=dict(version=VERSION,topic=kind,limit=LIMIT,products=order,cells=cells,
        fingerprint=sha256(dumps([VERSION,scope,cells],sort_keys=True).encode()).hexdigest()[:12])
