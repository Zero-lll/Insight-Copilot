"""Create a clean ZIP, never archive a running instance or project directory."""
from pathlib import Path
import zipfile, sys, hashlib, re, subprocess, tempfile
here=Path(__file__).resolve().parent
with tempfile.TemporaryDirectory() as tmp:
    ctx=Path(tmp)/'build'
    subprocess.run([sys.executable,str(here/'package.py'),sys.argv[1],str(ctx)],check=True)
    files=sorted(p for p in ctx.rglob('*') if p.is_file())
    for path in files:
        if path.suffix not in {'.py','.sql','.json','.html','.css','.svg','.js'} and path.name!='Dockerfile':
            raise ValueError(path.name)
        if re.search(rb'(sk-[\w-]{20,}|github_pat_[a-zA-Z0-9_]{12,}|ghp_[A-Za-z0-9]{20}|-----BEGIN [A-Z ]*PRIVATE KEY-----|[\w.-]+@[\w.-]+\.\w+|[A-Z]:\\Users\\)',path.read_bytes()):
            raise ValueError(path.name)
    dest=Path(sys.argv[2])
    with zipfile.ZipFile(dest,'x',zipfile.ZIP_DEFLATED) as z:
        for path in files:z.write(path,path.relative_to(ctx).as_posix())
    print(len(files),'files',dest.stat().st_size,'bytes',hashlib.sha256(dest.read_bytes()).hexdigest())
