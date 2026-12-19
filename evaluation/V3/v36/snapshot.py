"""Offline metadata gate. Emits aggregate counts only, never raw rows."""
import datetime, hashlib, json, sqlite3, sys
from pathlib import Path
from jsonschema import Draft202012Validator

schema = Draft202012Validator({
    "type":"object","required":["id","product","day","repo","number","disposition","url"],
    "properties":{
        "id":{"type":"integer","minimum":1},"product":{"type":"string","minLength":1},
        "day":{"type":"string","pattern":"^[0-9]{4}-[0-9]{2}-[0-9]{2}$"},
        "repo":{"type":"string","pattern":"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$"},
        "number":{"type":"integer","minimum":1},"disposition":{"const":"eligible"},
        "url":{"type":"string","pattern":"^https://github[.]com/"}
    }})

def check(db):
    rows=db.execute("select id,product,substr(created_at,1,10) day,repo,number,disposition,url from l1")
    ids,urls,repos=set(),set(),{}
    for row in map(dict,rows):
        if not schema.is_valid(row):raise ValueError("metadata schema violation")
        datetime.date.fromisoformat(row['day'])
        if (row['id'] in ids or row['url'] in urls or row['url']!=f"https://github.com/{row['repo']}/issues/{row['number']}"
            or repos.setdefault(row['product'],row['repo'])!=row['repo']):
            raise ValueError("identity, repository or link conflict")
        ids.add(row['id'])
        urls.add(row['url'])
    if not ids:raise ValueError("empty snapshot")
    errors=db.execute("""with daily as (
      select product, substr(created_at,1,10) day, count(*) hits from l1 group by 1,2
    ), all_days as (select product, day, sum(n) n from totals group by 1,2)
    select count(*) from daily left join all_days using(product,day) where n is null or n<hits""").fetchone()[0]
    if errors:raise ValueError("daily denominators inconsistent")
    return dict(products=len(repos),unique_ids=len(ids),unique_urls=len(urls),daily_conflicts=errors,
                total=db.execute("select sum(n) from totals").fetchone()[0])

if __name__=='__main__':
    path=Path(sys.argv[1]).resolve()
    db=sqlite3.connect(path.as_uri()+'?mode=ro',uri=True)
    db.row_factory=sqlite3.Row
    result=check(db)
    result['snapshot']=hashlib.sha256(path.read_bytes()).hexdigest()
    print(result)
    with Path(sys.argv[2]).open('x',encoding='utf8') as out:json.dump(result,out,indent=2)
