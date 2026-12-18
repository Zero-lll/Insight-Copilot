"""Offline contract only. Import the working reader, never patch the sealed snapshot."""
from pathlib import Path
import sys,os,time
for k in ('IC_PUBLIC_ENABLED','IC_PUBLIC_API_KEY'):os.environ.pop(k,None)
sys.path.insert(0,str(Path(sys.argv[1]).resolve()))
import service
service.init()
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'cloud'))
import importlib.util
spec=importlib.util.spec_from_file_location('candidate',Path(sys.path[0])/'semantic_reader.py')
reader=importlib.util.module_from_spec(spec)
spec.loader.exec_module(reader)
r=service.run(dict(question='比较 ComfyUI 和 Fooocus 的模型配置',products=['ComfyUI','Fooocus'],ai=False),'a'*64,'b'*64)
reader.analyze(r,'模型配置',r['ev'],'standard',lambda *args: {'content':'[]'},[0,0],time.monotonic()+40)
assert r['semantic']['submitted']==r['semantic']['failed']==16
print('offline invalid batch counted and not accepted')
