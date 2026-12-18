"""Extract only same-project numeric references. These are mentions, never resolution facts."""
from pathlib import Path
import collections,re,sqlite3,sys
raw,side,out=[Path(x).resolve() for x in sys.argv[1:]]
if out.exists() or any((p/'.git').exists() for p in out.parents):raise ValueError('fresh private path required')
src=sqlite3.connect(raw.as_uri()+'?mode=ro',uri=True)
prev=sqlite3.connect(side.as_uri()+'?mode=ro',uri=True)
db=sqlite3.connect(out)
prev.backup(db)
lookup={(repo.lower(),n) for repo,n in db.execute('select repo,number from context')}
def parse(row):
 i,repo,n,title,body=row
 text=(title or '')+'\n'+(body or '')[:5000]
 dup=re.search(r'(?im)^\s*(?:duplicate of|duplicates|重复于)\s*#(\d{1,7})\b',text)
 pr=re.search(r'https://github\.com/'+re.escape(repo)+r'/pull/(\d{1,7})\b',text,re.I)
 if not pr:pr=re.search(r'(?i)\b(?:PR|pull request)\s*#(\d{1,7})\b',text)
 product=re.escape(repo.split('/')[-1]).replace(r'\-',r'[\s_-]?')
 v=re.search(r'(?im)^[#* \t-]*(?:'+product+r'\s+version|product version|app version|应用版本)[ \t*]*[:：]?\s*v?(\d{1,4}\.\d{1,4}(?:\.\d{1,4})?)\b',text)
 return (v[1] if v else None,int(dup[1]) if dup and (repo.lower(),int(dup[1])) in lookup and int(dup[1])!=n else None,int(pr[1]) if pr else None,i)
rows=src.execute("select id,repo,number,title,body from issues where status='kept' and bot=0 order by id")
batch=[]
for row in rows:
 vals=parse(row)
 if any(vals[:3]):batch.append(vals)
db.executemany('update context set version=?,duplicate_of=?,pr=? where id=?',batch)
db.commit()
print(db.execute('select count(version),count(duplicate_of),count(pr) from context').fetchone())
