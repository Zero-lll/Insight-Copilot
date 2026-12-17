"""Offline embeddings for immutable feedback snapshots. Never fetch on query."""
from pathlib import Path
import os,sys,re,time,json,sqlite3,hashlib,datetime,threading,contextlib,functools
import sources21 as src
from backend.scope import safe
ROOT=Path(__file__).resolve().parents[1]
HOME=ROOT/'runtime/rag22'
sys.path[:0]=[str(HOME/'token'),str(HOME/'lib')]
import faiss,numpy as np,onnxruntime as ort,psutil
from tokenizers import Tokenizer
MODEL='Xenova/multilingual-e5-small@761b726dd34fb83930e26aab4e9ac3899aa1fa78'
WEIGHTS='f80102d3f2a1229f387d3c81909990d8945513e347b0eab049f7de3c6f98c193'
TOKENS='0b44a9d7b51c3c62626640cda0e2c2f70fdacdc25bbbd68038369d14ebdf4c39'
POLICY='e5-448-mean-unit-v1'
LOCK=threading.RLock()
def digest(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
@functools.lru_cache(1)
def model():
    w=HOME/'model_quantized.onnx';t=HOME/'tokenizer.json'
    if digest(w)!=WEIGHTS or digest(t)!=TOKENS:raise ValueError('模型校验失败')
    so=ort.SessionOptions();so.intra_op_num_threads=4;so.inter_op_num_threads=1
    so.add_session_config_entry('session.intra_op.allow_spinning','0')
    return Tokenizer.from_file(str(t)),ort.InferenceSession(str(w),so,providers=['CPUExecutionProvider'])
def encode(tokens):
    n=max(map(len,tokens));m=len(tokens)
    x=np.ones((m,n),dtype=np.int64);mask=np.zeros_like(x)
    for i,a in enumerate(tokens):x[i,:len(a)]=a;mask[i,:len(a)]=1
    y=model()[1].run(None,dict(input_ids=x,attention_mask=mask,token_type_ids=np.zeros_like(x)))[0]
    pooled=(y*mask[:,:,None].astype('float32')).sum(axis=1)
    return pooled/np.maximum(np.linalg.norm(pooled,axis=1,keepdims=True),1e-9)
def spans(title,body):
    t=model()[0]
    prefix=[0]+t.encode('passage: '+title,add_special_tokens=False).ids[:84]
    if not body.strip():
        yield ('title',0,len(title)),prefix+[2];return
    z=t.encode(body,add_special_tokens=False)
    off=z.offsets;seq=z.ids;i=0
    while i<len(seq):
        j=min(i+447-len(prefix),len(seq))
        if j<len(seq):
            for h in range(j,i+200,-1):
                if re.search(r'[.。!！?？\n]',body[off[h-1][0]:off[h][0]]):j=h;break
        yield ('body',off[i][0],off[j-1][1]),prefix+seq[i:j]+[2]
        i=j
def scan(p):
    with contextlib.closing(src.read(p)) as d:
        for i,t,b,prod,repo,day in d.execute("select id,title,body,product,repo,created_at from l1 where disposition='eligible' order by id"):
            t=t or '';b=b or ''
            if not (t or b) or not safe(t+'\n'+b):continue
            yield i,t,b,prod,repo,day,hashlib.sha256((t+'\0'+b).encode()).hexdigest()
def build(version):
    path=src.dbpath(version);version=path.stem
    start=time.perf_counter();proc=psutil.Process();cpu=proc.cpu_times()
    folder=HOME/version;folder.mkdir(exist_ok=True)
    with contextlib.closing(src.read(path)) as d:
        total,eligible=d.execute("select count(*),sum(disposition='eligible') from l1").fetchone()
    prev='v'+str(int(version[1:])-1);old=HOME/prev
    prior={};rows=[];changed=0;reused=0;new=0;filtered=set();pending=[]
    idx=faiss.IndexFlatIP(384)
    if (old/'ready.json').exists():
        oldidx,prevrows,_=load(prev)
        for j,r in enumerate(prevrows):prior.setdefault(r[0],[]).append(j)
    def submit():
        pending.sort(key=lambda a:len(a[1]))
        n=0
        while n<len(pending):
            batch=pending[n:n+16];n+=len(batch)
            idx.add(encode([x[1] for x in batch]))
            rows.extend(x[0] for x in batch)
        pending.clear()
        print(version,len(rows),round(time.perf_counter()-start),flush=True)
    for i,t,b,prod,repo,day,h in scan(path):
        filtered.add(i)
        hits=prior.get(i)
        if hits and prevrows[hits[0]][1:5]==[prod,repo,day,h]:
            for j in hits:
                idx.add(oldidx.reconstruct(j).reshape(1,384));rows.append(prevrows[j])
            reused+=1;continue
        if hits:changed+=1
        else:new+=1
        for k,(span,tokens) in enumerate(spans(t,b)):pending.append(([i,prod,repo,day,h,k,*span],tokens))
        if len(pending)>=1024:submit()
    if pending:submit()
    assert idx.ntotal==len(rows) and filtered=={x[0] for x in rows}
    faiss.write_index(idx,str(folder/'data.faiss'))
    (folder/'rows.json').write_text(json.dumps(rows,ensure_ascii=False,separators=(',',':')),encoding='utf8')
    memory=proc.memory_info();spent=proc.cpu_times()
    info=dict(time=datetime.datetime.now().astimezone().isoformat(),version=version,snapshot=digest(path),policy=POLICY,model=MODEL,weight_sha=WEIGHTS,
         index_sha=digest(folder/'data.faiss'),metadata_sha=digest(folder/'rows.json'),model_bytes=sum((HOME/p).stat().st_size for p in ('tokenizer.json','model_quantized.onnx')),
         bytes=sum((folder/p).stat().st_size for p in ('rows.json','data.faiss')),total=total,eligible=eligible,indexed=len(filtered),coverage=len(filtered)/total,
         chunks=idx.ntotal,added=new,reused=reused,changed=changed,removed=len(set(prior)-filtered),cpu_seconds=spent.system+spent.user-cpu.system-cpu.user,
         seconds=time.perf_counter()-start,peak_process_bytes=getattr(memory,'peak_wset',memory.rss),threads=4,model_cost=0)
    temp=folder/'ready.tmp';temp.write_text(json.dumps(info,indent=2),encoding='utf8');temp.replace(folder/'ready.json')
    print(info,flush=True);return info
if __name__=='__main__':build('v0')

@functools.lru_cache(3)
def cached(v,stamp):
    p=HOME/v
    info=json.loads((p/'ready.json').read_text(encoding='utf8'))
    if info['policy']!=POLICY or info['weight_sha']!=WEIGHTS or info['snapshot']!=digest(src.dbpath(v)) or info['version']!=v:raise ValueError('索引与研究版本不符')
    if info['index_sha']!=digest(p/'data.faiss') or info['metadata_sha']!=digest(p/'rows.json'):raise ValueError('向量或元数据变更')
    idx=faiss.read_index(str(p/'data.faiss'))
    rows=json.loads((p/'rows.json').read_text(encoding='utf8'))
    if not idx.ntotal==len(rows)==info['chunks'] or idx.d!=384:raise ValueError('向量结构异常')
    return idx,rows,info
def load(version):
    path=src.dbpath(version);p=HOME/path.stem
    return cached(path.stem,tuple(f.stat().st_mtime_ns for f in [path,p/'ready.json',p/'rows.json',p/'data.faiss']))
def ensure(version):
    v=src.dbpath(version).stem
    with LOCK:
        if not (HOME/v/'ready.json').is_file():build(v)
        return load(v)[2].copy()
def ids(version):return {x[0] for x in load(version)[1]}
def vector_spans(version,query,allowed,k):
    if not query.strip() or not allowed or k<1:return []
    idx,rows,_=load(version)
    positions=np.fromiter((i for i,row in enumerate(rows) if row[0] in allowed),dtype=np.int64)
    if not positions.size:return []
    t=model()[0]
    q=encode([[0]+t.encode('query: '+query[:1300],add_special_tokens=False).ids[:510]+[2]])
    sel=faiss.IDSelectorBatch(positions)
    params=faiss.SearchParameters(sel=sel)
    n=min(k*3,len(positions))
    while True:
        scores,hits=idx.search(q,n,params=params)
        seen=set();out=[]
        for j,score in zip(hits[0],scores[0]):
            if j<0:break
            i,_,_,_,_,_,field,a,b=rows[j]
            if i in seen or i not in allowed:continue
            out.append((i,float(score),field,a,b));seen.add(i)
            if len(out)>=k:return out
        if n==len(positions):return out
        n=min(len(positions),n*2)
def vector(version,query,allowed,k):
    return [r[:2] for r in vector_spans(version,query,allowed,k)]
