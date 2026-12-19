"""Paired offline runs. Keep reports outside the repository."""
import hashlib,json,os,statistics,sys,time,subprocess
from pathlib import Path

here=Path(__file__).resolve().parent
root=here.parents[2]
def sha(p):
    return hashlib.sha256(p.read_bytes().replace(b'\r\n',b'\n')).hexdigest()

def main():
    bundle,out=map(lambda x:Path(x).resolve(),sys.argv[1:3])
    if root in out.parents or root==out: raise ValueError("private scratch required")
    out.mkdir(exist_ok=False)
    spec=json.loads((here/'tasks.json').read_text('utf8'))
    for key in ('IC_PUBLIC_API_KEY','IC_PUBLIC_ENABLED'):os.environ.pop(key,None)
    sys.path[:0]=[str(root),str(bundle)]
    import service
    service.init()
    from v3.research import Research
    engine=Research()
    config=dict(commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=root,text=True).strip(),
                tasks=sha(here/'tasks.json'),scorer=sha(here/'score.py'),runner=sha(Path(__file__)),
                snapshot=hashlib.sha256(engine.path.read_bytes()).hexdigest(),model='off',python=sys.version.split()[0])
    rows=[]
    for i in [-1,0,1,2]:
        for task in spec['tasks'][:1 if i<0 else None]:
            start=time.perf_counter()
            try:
                r=engine.run(dict(task['req']),arm='live')
                answer={k:r.get(k) for k in ('scope','counts','tables','audit','summary','parts','dispatch','analysis36')}
            except Exception as e:answer={'error':type(e).__name__}
            rows.append(dict(id=task['id'],repeat=i,ms=round((time.perf_counter()-start)*1000,3),answer=answer))
            if i==0:print(task['id'],answer.get('error','ok'),flush=True)
    (out/'private.json').write_text(json.dumps(dict(config=config,rows=rows),ensure_ascii=False),'utf8')

if __name__=='__main__':main()
