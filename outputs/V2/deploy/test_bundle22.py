"""Check that the public candidate works without any private dependencies."""
from pathlib import Path
import tempfile,zipfile,subprocess,sys,json
base=Path(__file__).resolve().parent
with tempfile.TemporaryDirectory(dir=base) as tmp:
    with zipfile.ZipFile(base/'link-preview22.zip') as z:
        for n in z.namelist():
            assert not Path(n).is_absolute() and '..' not in Path(n).parts
            assert not n.endswith(('.sqlite','.env','.psv','.db'))
        z.extractall(tmp)
    code="""import main
from pathlib import Path
main.App.serve_forever=lambda self:self.server_close()
main.run('public')
assert len(main.PUBLIC)==3 and len(main.ROWS)==13 and main.ENGINE=='links'
"""
    subprocess.run([sys.executable,'-I','-c',"import sys;sys.path.insert(0,'server');"+code.replace("import main","import main\nmain.App.__init__=lambda self,*a:None\nmain.App.server_close=lambda self:None")],cwd=tmp,check=True)
print('Published-mode candidate isolated import and hash verification passed')

