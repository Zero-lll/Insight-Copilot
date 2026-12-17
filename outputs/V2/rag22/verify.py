"""Audit existing immutable files; no model downloads, no network and no writes to research DB."""
from . import *
def check(version):
    index,rows,info=load(version)
    actual=ids(version)
    wanted=set()
    byid={}
    for i,prod,repo,date,h,seq,field,a,b in rows:byid.setdefault(i,[]).append((prod,repo,date,h,seq,field,a,b))
    for i,t,b,prod,repo,date,h in scan(src.dbpath(version)):
        wanted.add(i)
        found=sorted(byid[i],key=lambda x:x[4])
        for j,(p,r,d,x,n,field,a,end) in enumerate(found):
            assert (n,p,r,d,x)==(j,prod,repo,date,h)
            assert 0<=a<end<=len(t if field=='title' else b)
    assert wanted==actual and len(actual)==info['indexed']
    for pos in range(0,index.ntotal,1024):
        block=index.reconstruct_n(pos,min(1024,index.ntotal-pos))
        assert np.allclose(np.linalg.norm(block,axis=1),1,atol=1e-4)
    sample=set(sorted(actual)[:5])
    probe=vector(version,'视频生成失败',sample,8)
    assert {i for i,_ in probe}==sample
    assert vector(version,'lookup',set(),3)==[]
    assert info==ensure(version)
    return dict(info,checks=['id-set','allowed-feedback-only','product','repo','date','sha256','offset','chunk-sequence','L2-norm','filter','empty','idempotent'])
if __name__=='__main__':
    for v in sys.argv[1:]:
        result=check(v)
        out=ROOT/'rag22'/('check-'+v+'.json')
        out.write_text(json.dumps(result,indent=2),encoding='utf8')
        print(result,flush=True)

