"""Independent local issue context. No identities or discussion texts persisted."""
import argparse,sqlite3,hashlib,random,re,time,json,urllib.request,urllib.error
from datetime import datetime,timezone
from pathlib import Path
def classify(state,reason,text):
    if reason=='duplicate':return '重复反馈'
    if re.search(r'feature request|enhancement|功能请求',text,re.I):return '功能建议'
    if re.search(r'question|how do i|如何',text,re.I):return '使用咨询'
    if re.search(r'bug|crash|error|exception|崩溃',text,re.I):return '待确认问题'
    return '已关闭但修复情况未知' if state=='closed' else '信息不足'

def signals(text):
    return [name for name,expr in [
      ('可能重复',r'duplicate of #\d+'),
      ('修复表述待核',r'\bfixed (?:in|by|on|with)|merged (?:the|in)|已修复'),
      ('配置建议',r'you (?:should|need to)|try (?:to|using|setting)|configure|设置'),
      ('第三方依赖线索',r'custom node|third.party|extension issue|插件'),
      ('确认表述待核',r'can reproduce|confirmed bug|可以复现'),
      ('版本差异',r'update to|latest version|new release|最新版本')] if re.search(expr,text,re.I)]

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('raw',type=Path);ap.add_argument('output',type=Path)
    ap.add_argument('--public-pilot',action='store_true')
    a=ap.parse_args()
    if a.output.exists() or any((p/'.git').exists() for p in a.output.resolve().parents):raise ValueError('use a fresh private destination')
    raw=sqlite3.connect(a.raw.resolve().as_uri()+'?mode=ro',uri=True)
    db=sqlite3.connect(a.output)
    db.executescript('''
    CREATE TABLE context(id INTEGER PRIMARY KEY, product,repo,number,url UNIQUE,created,updated,state,closed,reason,labels,comments,reactions,synced,kind,version,duplicate_of,pr,resolution);
    CREATE TABLE observations(issue_id,observed,status,comment_count,assoc_count,signals,source,PRIMARY KEY(issue_id,observed));
    ''')
    for row in raw.execute('SELECT id,product,repo,number,url,created_at,updated_at,state,closed_at,state_reason,labels,comments,reactions,observed_at,title FROM issues order by id'):
        db.execute('insert into context values('+','.join(['?']*19)+')',row[:-1]+(classify(row[7],row[9],(row[10] or '')+' '+(row[-1] or '')),None,None,None,'未确认'))
    db.commit()
    if not a.public_pilot:return
    for p, in db.execute('select distinct product from context order by product'):
        for state in ('open','closed'):
            rows=db.execute("select id,repo,number from context where product=? and state=? and comments between 2 and 20 order by id",(p,state)).fetchall()
            if not rows:continue
            i,repo,n=random.Random('v3-'+p+state).choice(rows)
            assert re.fullmatch(r'[\w.-]+/[\w.-]+',repo)
            utc=datetime.now(timezone.utc).isoformat()
            url=f'https://api.github.com/repos/{repo}/issues/{n}/comments?per_page=100'
            try:
                time.sleep(1.2)
                with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'InsightCopilot-ContextPilot','Accept':'application/vnd.github+json'}),timeout=12) as res:
                    remaining=int(res.headers.get('X-RateLimit-Remaining',0))
                    items=json.load(res)
                staff=[x for x in items if x.get('author_association') in ('OWNER','MEMBER','COLLABORATOR') and (x.get('user') or {}).get('type')=='User']
                tags={s:x['html_url'] for x in staff for s in signals(x.get('body') or '')}
                db.execute('insert into observations values (?,?,?,?,?,?,?)',(i,utc,'ok',len(items),len(staff),json.dumps(list(tags),ensure_ascii=False),next(iter(tags.values()),staff[0]['html_url'] if staff else None)))
                db.commit()
                print(p,state,n,len(items),len(staff),list(tags),flush=True)
                if remaining<=5:return
            except Exception as exc:
                code=getattr(exc,'code',type(exc).__name__)
                db.execute('insert into observations(issue_id,observed,status) values (?,?,?)',(i,utc,str(code)));db.commit()
                print(p,state,code,flush=True)
                if code in (401,403,429):return
if __name__=='__main__':main()
