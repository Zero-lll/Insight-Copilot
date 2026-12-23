"""One local acceptance entry. Never touches private data or requires an API key."""
import sys,subprocess,tempfile,os
from pathlib import Path
root=Path(__file__).resolve().parents[1]
if not __debug__:raise SystemExit('请关闭 Python -O')
def cmd(*args):
    print('>',*args[1:],flush=True)
    subprocess.run(args,cwd=root,check=True)
with tempfile.TemporaryDirectory(prefix='ic41-check-') as folder:
    os.environ['PYTHONPYCACHEPREFIX']=str(Path(folder)/'compiled')
    cmd(sys.executable,'-m','compileall','-q','v3','tests','evaluation/V3/v41','evaluation/V3/rag48','evaluation/V3/retrieval49','preview_v3.py')
    for path in (root/'v3').glob('*.js'):cmd('node','--check',str(path))
    for name in ('readme_entry','v3_policy','v35_guards','v36_checks','v37_checks','v38_checks','v40_methods','v41_checks','v41_pool','v42_agent','v43_agent','v45_semantic','v46_modes','v47_modes','rag48','retrieval49','rag50'):
        cmd(sys.executable,'-B','tests/'+name+'.py')
    cmd(sys.executable,'-B','tests/v40_browser.py','--fixture',folder)
print('Offline acceptance complete')
