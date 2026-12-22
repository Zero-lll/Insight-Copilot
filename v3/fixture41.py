"""Synthetic-only process. No downloads, weights, credentials or production files."""
import json, sqlite3, sys, tempfile, html
from contextlib import closing
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
# The product names exercise existing aliases. No text or issue ID is from GitHub.
ROWS=[
 ('InvokeAI','01-01','workflow save','工作流保存失败，重启后无法恢复。'),
 ('InvokeAI','03-20','workflow save','工作流保存后可以恢复，重新打开也正常。'),
 ('InvokeAI','06-30','workflow export','希望导出工作流时附上插件清单。'),
 ('InvokeAI','07-01','workflow saved','工作流保存时闪退，节点未保存。'),
 ('InvokeAI','12-31','launch','启动正常，想要快捷键。'),
 ('ComfyUI','01-01','workflow import','导入工作流后节点丢失。'),
 ('ComfyUI','04-01','workflow restore','工作流恢复失败，但保存按钮可见。'),
 ('ComfyUI','06-30','workflow saved','保存工作流后恢复正常。'),
 ('ComfyUI','07-01','workflow reuse','工作流复用后丢失参数。'),
 ('ComfyUI','08-20','model load','模型加载失败，目录为空。'),
 ('ComfyUI','12-31','startup','启动异常，日志没有提示。'),
]
VERSION='synthetic-41'
def build():
    for p in (ROOT/'outputs/V2',ROOT/'cloud'):
        sys.path.insert(0,str(p))
    import sources21 as src, research_private as rp, topic_evidence as te
    from .research import Research
    tmp=tempfile.TemporaryDirectory(prefix='ic41-')
    src.RUN=Path(tmp.name)
    rp.totals.cache_clear()
    te.scan.cache_clear()
    rp.notes={};rp.topics={}
    notes=[];pages={}
    with closing(sqlite3.connect(src.RUN/'v2.sqlite')) as db,db:
        db.executescript((ROOT/'outputs/V2/sources21/schema.sql').read_text('utf8'))
        db.execute('CREATE TABLE totals(product,day,n)')
        # Duplicate submissions count as posts, but are not searchable twice.
        seen=set()
        for i,(product,day,title,body) in enumerate(ROWS+[ROWS[0]],1):
            date='2025-'+day
            repo='ic-fixture/'+product
            state='closed' if i in (1,7) else 'open'
            db.execute('INSERT INTO totals VALUES(?,?,1)',(product,date))
            identity=product,title.strip().casefold(),body.strip()
            if identity in seen:continue
            seen.add(identity)
            url=f'https://github.com/{repo}/issues/{i}'
            db.execute("""INSERT INTO l1 VALUES(?,?,?,?,?,?,'clean','2025',?,?,'[]',0,0,?,?,'eligible','unlabelled')""",
                       (i,product,date,url,title,body,repo,i,state,date))
            notes.append(dict(id=i,product=product,repo=repo,number=i,created_at=date,
                              topic='T03' if 'workflow' in title else 'other',summary=body,keywords=title))
            pages[f'fixture/{repo}/issues/{i}']=(
                '<!doctype html><html lang="zh-CN"><meta charset="UTF-8"><meta name="viewport" content="width=device-width">'
                '<title>合成主帖</title><main><h1>合成演练 · 非真实反馈</h1>'
                f'<h2>{product} #{i}　{date}</h2><p>{html.escape(title)}</p><p>{html.escape(body)}</p>'
                f'<p>{state} · 关闭不等于修复。样例 #12 重复 #1，仅计入主帖总量。</p></main></html>').encode()
        db.execute("INSERT INTO sources(repo,product,lo,hi,checkpoint) SELECT repo,product,min(created_at),max(created_at),max(created_at) FROM l1 GROUP BY repo,product")
        db.execute("INSERT INTO search(search) VALUES('rebuild')")
    engine=Research()
    engine.fixture=tmp
    engine.lexical=True
    return engine,pages,dict(notes=notes,topics={'T03':'工作流','other':'其他'},cases=[])

def public_result(obj):
    """Translate internal canonical keys to local-only references before serialization."""
    if isinstance(obj,str):
        return obj.replace('https://github.com/ic-fixture/','/fixture/ic-fixture/').replace('GitHub Issues','合成主帖').replace('GitHub','合成样例').replace('语义检索','全文检索').replace('混合检索','FTS5 全文检索')
    if isinstance(obj,list) or isinstance(obj,tuple):return [public_result(x) for x in obj]
    if isinstance(obj,dict):return {k:(v if k in ('q','title') else public_result(v)) for k,v in obj.items()}
    return obj
