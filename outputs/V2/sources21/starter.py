"""Build a new, local research library from attributed editorial notes."""
from pathlib import Path
import json,sqlite3,tempfile,contextlib,os
HERE=Path(__file__).parent

def build(dest):
    data=json.loads((HERE/'starter.json').read_text(encoding='utf8'))
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        path=Path(tmp)/'starter.sqlite'
        with contextlib.closing(sqlite3.connect(path)) as d,d:
            d.executescript((HERE/'schema.sql').read_text(encoding='utf8'))
            for x in data['topics']:
                d.execute("insert into topics values(:id,:name,:expression,'')",x)
                d.execute("insert into needs(tid,name,stage) values(:id,:name,:stage)",x)
            for x in data['notes']:
                x['url']=f"https://github.com/{x['repo']}/issues/{x['number']}"
                x['title']='研究摘要 · '+x['summary']
                x['body']=x['title']+' · '+x['keywords']
                d.execute("""insert into l1 values(:id,:product,:created_at,:url,:title,:body,
                    'clean',substr(:created_at,1,4),:repo,:number,'[]',null,null,null,null,'eligible','unlabelled')""",x)
                d.execute('insert into notes values(:id,:topic)',x)
            d.execute("""insert into sources(repo,product,lo,hi,checkpoint)
                select distinct repo,product,'2022-08-18','2026-12-14','2026-12-14T00:00:00Z' from l1""")
            d.execute("insert into search(search) values('rebuild')")
            d.execute("insert into search(search,rank) values('integrity-check',1)")
            if d.execute("pragma integrity_check").fetchone()[0]!='ok':raise RuntimeError('初始化校验失败')
        if not dest.exists():path.replace(dest)
