"""Local only. Write to a fresh, non-repository directory. Never rebuild embeddings."""
import collections,sys,sqlite3,json,shutil,re
from pathlib import Path
base=Path(sys.argv[1]).resolve()
dest=Path(sys.argv[2]).resolve()
if any((p/'.git').exists() for p in [dest,*dest.parents]):raise ValueError('outside repository only')
dest.mkdir(exist_ok=False)
sys.path.insert(0,str(base))
import rag22 as rag
from backend.scope import safe
source=base/'runtime/v21/v2.sqlite'
assert rag.digest(source)=='e25cbd674eebdb55d169afefbbe25c4ad20edd7eddbb247dcabc627bba56c4a3'
idx,rows,meta=rag.load('v2')
db=sqlite3.connect(source.as_uri()+'?mode=ro',uri=True)
mem=sqlite3.connect(':memory:')
db.backup(mem)
allowed={x[0] for x in rows}

check={
 'userinfo':r'(?i)(?:^|[\s,;])(?:username|full name|real name|e-mail|email|用户名|姓名|联系人)\s*[:=]\s*[\w.-]{2,}',
 'hidden_email':r'(?i)[\w.-]+\s*(?:\(at\)|\[at\]| at )\s*[\w.-]+\s*(?:\(dot\)|\[dot\]| dot )\s*(?:com|net|org|cn|io)\b',
 'private_network':r'(?i)\b(?:localhost|127\.0\.0\.1):\d{2,5}\b|(?:^|\s)(?:[a-f\d]{1,4}:){4,7}[a-f\d]{1,4}\b',
 'secret_form':r'(?i)(?:\bBearer\s+[a-zA-Z0-9_.-]{10,}|(?:token|password|secret|api_key)["\x27]?\s*[:=]\s*["\x27][\w-]{7,}["\x27])',
 'possible_instructions':r'(?i)disregard (?:the |all )?(?:prior|previous)|developer message|ignore (?:all |the )?prior|(?:system|assistant):\s*you are|忽略.{0,10}要求',
 'external_ref':r'(?i)\bwww\.|github\.com/|discord\.gg/|t\.me/|mailto:'
}
check={k:re.compile(x) for k,x in check.items()}
flags=collections.Counter()
keep=set()
for i,t,b in db.execute('select id,title,body from l1'):
    if i not in allowed:continue
    hits=[k for k,r in check.items() if r.search((t or '')+'\n'+(b or ''))]
    flags.update(hits)
    if not hits and safe((t or chr(32))+chr(10)+(b or chr(32))):keep.add(i)
mem.execute('create temp table allowlist(id integer primary key)')
mem.executemany('insert into allowlist values(?)',((i,) for i in keep))
assert len(keep)==24395
mem.execute('pragma secure_delete=on')
mem.execute("insert into search(search,rank) values('secure-delete',1)")
mem.execute("""insert into search(search,rowid,title,body) select 'delete',id,title,body from l1 where id not in (select id from allowlist)""")
mem.execute("delete from l1 where id not in (select id from allowlist)")
mem.execute("insert into search(search) values('optimize')")
mem.execute("insert into search(search,rank) values('integrity-check',1)")
mem.execute("insert into search(search,rank) values('secure-delete',0)")
assert mem.execute('select count(*) from search_docsize').fetchone()[0]==len(keep)
daily=db.execute("select product,substr(created_at,1,10),count(*) from l1 group by 1,2").fetchall()
assert sum(r[2] for r in daily)==25238
mem.execute("create table totals(product text,day text,n integer,primary key(product,day))")
mem.executemany("insert into totals values(?,?,?)",daily)
for name,typ in list(mem.execute("select name,type from sqlite_master where type in ('view','table') order by type desc")):
    if name in ('search','l1','topics','sources','totals') or name.startswith(('search_','sqlite_')):continue
    if not re.fullmatch('[a-zA-Z0-9_]+',name):raise ValueError()
    if name in ('l2','l3','accepted','updates','needs'):
        mem.execute(f'delete from {name}')
    else:mem.execute(f'drop {typ} "{name}"')
mem.execute("update l1 set comments=NULL,reactions=NULL,state=NULL,updated_at=NULL,labels='[]',label_group='unlabelled'")
mem.execute("update topics set scope=''")
mem.execute("update sources set checkpoint=NULL")
mem.execute("create table notes(id integer primary key,tid text)")
mem.commit()
out=dest/'v21/v2.sqlite'
out.parent.mkdir()
mem.execute("vacuum into ?",(str(out),))
assert mem.execute('pragma integrity_check').fetchone()[0]=='ok'
mem.close()
db.close()
folder=dest/'rag22/v2'
folder.mkdir(parents=True)
clone=rag.faiss.clone_index(idx)
bad=rag.np.array([j for j,x in enumerate(rows) if x[0] not in keep],dtype='int64')
assert clone.remove_ids(bad)==124
valid=[j for j,x in enumerate(rows) if x[0] in keep]
assert clone.ntotal==len(valid)==27756
assert all(rag.np.array_equal(clone.reconstruct(k),idx.reconstruct(j)) for k,j in enumerate(valid))
rag.faiss.write_index(clone,str(folder/'data.faiss'))
(folder/'rows.json').write_text(json.dumps([rows[j] for j in valid],separators=(',',':')),encoding='utf8')
info=dict(version='v2',policy=rag.POLICY,model=rag.MODEL,weight_sha=rag.WEIGHTS,snapshot=rag.digest(out),
 index_sha=rag.digest(folder/'data.faiss'),metadata_sha=rag.digest(folder/'rows.json'),chunks=len(valid),indexed=len(keep))
(folder/'ready.json').write_text(json.dumps(info),encoding='utf8')
for name,h in [('model_quantized.onnx',rag.WEIGHTS),('tokenizer.json',rag.TOKENS)]:
    assert rag.digest(rag.HOME/name)==h
    shutil.copyfile(rag.HOME/name,folder.parent/name)
print('Verified',len(daily),'buckets',len(keep),'rows',len(valid),'chunks',info['snapshot'])
