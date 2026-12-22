"""Check authorized local snapshots in read-only mode. Output only aggregate counts and hashes."""
import hashlib,json,sys,sqlite3,datetime,platform
from pathlib import Path
from contextlib import closing
def digest(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def check(root,cloud):
    db=root/'v21/v2.sqlite'
    folder=root/'rag22/v2'
    meta=json.loads((folder/'ready.json').read_text('utf8'))
    for path,key in [(db,'snapshot'),(folder/'rows.json','metadata_sha'),(folder/'data.faiss','index_sha')]:
        assert digest(path)==meta[key]
    rows=json.loads((folder/'rows.json').read_text('utf8'))
    assert meta['chunks']==len(rows)==len({(x[0],x[5]) for x in rows})
    ids={x[0] for x in rows}
    assert len(ids)==meta['indexed']
    with closing(sqlite3.connect(db.resolve().as_uri()+'?mode=ro',uri=True)) as d:
        assert d.execute('pragma quick_check').fetchone()==('ok',)
        source={i:(p,r,day,hashlib.sha256(((t or '')+'\0'+(b or '')).encode()).hexdigest()) for i,p,r,day,t,b in d.execute(
            "select id,product,repo,created_at,title,body from l1 where disposition='eligible'")}
        assert all(source[x[0]]==tuple(x[1:5]) for x in rows)
        if cloud:assert ids==source.keys()
        n=d.execute('select sum(n) from totals' if cloud else 'select count(*) from l1').fetchone()[0]
        flags=dict(d.execute('select disposition,count(*) from l1 group by disposition'))
    return dict(posts=n,disposition=flags,**{k:meta[k] for k in ('snapshot','version','policy','model','index_sha','metadata_sha','indexed','chunks')}),ids
if __name__=='__main__':
    a,x=check(Path(sys.argv[1]),False)
    b,y=check(Path(sys.argv[2]),True)
    assert y<=x and a['posts']==b['posts']
    print(json.dumps(dict(date=str(datetime.date.today()),python=platform.python_version(),local=a,private006=b,only_local=len(x-y),failed=0,skipped=0),indent=2))
