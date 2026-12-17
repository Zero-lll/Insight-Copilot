"""Optional anonymous on-device hydration. Run with the server stopped."""
import sqlite3,tempfile,json,time
from contextlib import closing
from . import GitHubAdapter,read,dbpath,RUN,now,normalize,apply

def hydrate():
    base=dbpath()
    dest=RUN/f'v{int(base.stem[1:])+1}.sqlite'
    api=GitHubAdapter()
    with tempfile.TemporaryDirectory(dir=RUN) as tmp:
        name=dest.stem
        stage=type(dest)(tmp)/'copy.sqlite'
        with closing(read(base)) as source,closing(sqlite3.connect(stage)) as d:
            source.backup(d)
            rows=d.execute('select id,product,repo,number from notes join l1 using(id) order by id').fetchall()
            if not rows:
                print('No pending references.')
                return
            start=time.monotonic()
            totals={}
            for issue,product,repo,n in rows:
                try:
                    before=api.requests
                    x,_=api.get(f'repos/{repo}/issues/{n}')
                    row=normalize(x,{'repo':repo,'product':product,'from':'2008-01-01','to':now()[:10]})
                    if not row or row['id']!=issue:raise ValueError('Unexpected source, stopped.')
                except (ValueError,OSError) as exc:
                    print('Stopped at',repo,n,str(exc) if isinstance(exc,ValueError) else type(exc).__name__)
                    break
                summary=totals.setdefault(repo,dict(product=product,repo=repo,version=name,previous=base.stem,
                    added=0,updated=0,removed=0,isolated=0,duplicates=0))
                summary['requests']=summary.get('requests',0)+api.requests-before
                with d:apply(d,row,summary)
            if not totals:return
            with d:
                d.execute("insert into search(search,rank) values('integrity-check',1)")
                for repo,s in totals.items():
                    s.update(at=now(),seconds=round(time.monotonic()-start,2),mode='restore')
                    d.execute('insert into updates values(?,?)',(name+'-'+repo,json.dumps(s)))
        if dest.exists() or dbpath()!=base:raise RuntimeError('Snapshot changed. Stop the server before retrying.')
        stage.rename(dest)
        print(name,'processed',sum(s['updated']+s['isolated'] for s in totals.values()))
