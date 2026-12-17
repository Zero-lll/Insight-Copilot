"""Local integration checks, independent of held-out tasks. No API or event writes."""
import json,sys,uuid,threading
from pathlib import Path
from contextlib import closing
import rag22,sources21 as src
from dual22.agent import execute
v=sys.argv[1]
data=[]
with closing(src.read(src.dbpath(v))) as d:
    indexed=rag22.ids(v)
    for row in src.catalog(v)['sources']:
        product,repo=row['product'],row['repo']
        req=dict(version=v,sources=[repo],products=[product],analysis='both',question='统计主帖总数并查找模型加载失败的相似反馈原文')
        res=execute(req,lambda e:None,threading.Event(),uuid.uuid4().hex)
        assert res['status']=='completed',res['status']
        assert res['versions']['retriever']=='R2' and res['scope']['sources']==[repo]
        ids={i for i, in d.execute('select distinct id from l1 where repo=? and product=?',(repo,product))}
        assert res['counts']=={product:len(ids)} and res['total']==row['count']==len(ids)
        refs=[]
        for c in res['citations']:
            i=c['issue_id']
            assert i in ids and i in indexed and i not in refs
            title,body,url=d.execute("select title,body,url from l1 where id=? and disposition='eligible'",(i,)).fetchone()
            assert product==c['product'] and url==c['url'] and url.lower().startswith('https://github.com/'+repo.lower()+'/issues/')
            assert c['quote'] and (c['quote'] in title or c['quote'] in body)
            refs.append(i)
        assert refs
        data.append(dict(product=product,total=len(ids),indexed=len(ids&indexed),refs=refs))
        print(product,len(ids),len(ids&indexed),len(refs))
assert sum(x['indexed'] for x in data)==len(indexed)
Path('dual22/scopes-'+v+'.json').write_text(json.dumps(data,indent=2),encoding='utf8')
