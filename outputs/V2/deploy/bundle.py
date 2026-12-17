"""Create a candidate-only link edition, never uploads anything."""
from pathlib import Path
import zipfile,hashlib,json,re
P=Path(__file__).resolve().parents[1]
FILES=['server/routes21.py','web/bounded.js','web/bounded.css','web/charts.js','web/charts.css','server/main.py','deploy/public.json','deploy/public.sha256','web/ui.js','web/ui.css','web/index.html','web/fox.svg']
def build(target):
    data=json.loads((P/'deploy/public.json').read_bytes())
    assert len(data['cases'])==3
    assert hashlib.sha256((P/'deploy/public.json').read_bytes()).hexdigest()==(P/'deploy/public.sha256').read_text()
    for x in data['rows']+[row for case in data['cases'] for row in case['ev']]:
        assert x['quote']=='仅保留原帖链接，原文请前往 GitHub 查看。'
        assert re.fullmatch(r'https://github.com/[\w.-]+/[\w.-]+/issues/\d+',x['url'])
        assert set(x)=={'product','number','day','tid','url','label','quote','quality','offset'}
    with zipfile.ZipFile(target,'w',compression=zipfile.ZIP_DEFLATED) as z:
        for name in FILES:
            f=P/name
            assert not f.is_symlink() and f.resolve().is_relative_to(P)
            b=f.read_bytes()
            if re.search(rb'(?:ghp_|sk-|AKIA|github_pat_)[A-Za-z0-9_-]{14,}',b):raise ValueError('credential-like sequence')
            z.writestr(name,b)
    with zipfile.ZipFile(target) as z:
        assert z.testzip() is None and z.namelist()==FILES
    print(target,hashlib.sha256(target.read_bytes()).hexdigest())
if __name__=='__main__':build(P/'deploy/link-preview22.zip')
