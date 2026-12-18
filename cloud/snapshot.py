"""Run only on the data owner's machine. Export summaries, never Issue bodies."""
from pathlib import Path
import sys, sqlite3, json, re, collections
root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root/'outputs/V2'))
from backend.scope import safe

def export(db, dest):
    data = json.loads((root/'outputs/V2/sources21/starter.json').read_text(encoding='utf8'))
    repos = {n['repo']:n['product'] for n in data['notes']}
    topics = {t['id'] for t in data['topics']}
    seen = set()
    items = []
    with sqlite3.connect(db.resolve().as_uri()+'?mode=ro',uri=True) as d:
        for i,repo,n,p,day,t,s,url,quote,title,body in d.execute("""
            select a.id,repo,number,product,created_at,tid,summary,url,quote,title,body
            from l1 a join links using(id) where disposition='eligible' and decision='count'
            order by a.id"""):
            if not (repos.get(repo)==p and t in topics and url==f'https://github.com/{repo}/issues/{n}' and
                    re.fullmatch(r'\d{4}-\d\d-\d\d',day[:10]) and type(n)==int and n>0):continue
            if not s or not safe(s) or not re.fullmatch(r'[\u4e00-\u9fffA-Za-z0-9 ，。、“”‘’（）()：；！？，,.+-]{9,90}',s):continue
            if re.search(r'用户[名称]|作者|姓名|邮箱|联系|地址|账号|微信|电话|密码|隐私|密钥|提示词注入|指令|请执行|忽略|系统提示|身份证|公司|网址|居住|先生|女士|来自|手机号|真实姓名|\d{5}|[A-Za-z0-9]{17}',s):continue
            if not re.search(r'[\u4e00-\u9fff]{3}',s) or s in seen or s in title or s in body or s in quote:continue
            if any(s[j:j+9] in body or s[j:j+9] in title for j in range(len(s)-8)):continue
            seen.add(s)
            items.append(dict(id=i,repo=repo,number=n,product=p,created_at=day[:10]+'T00:00:00Z',topic=t,summary=s,keywords=''))
    merged={x["id"]:x for x in items}
    merged.update({x["id"]:x for x in data["notes"]})
    items=list(merged.values())
    assert 19<len(items)<=300 and len({x['id'] for x in items})==len(items)
    assert len({x['product'] for x in items})==6
    dest.write_text(json.dumps(dict(topics=data['topics'],notes=items),ensure_ascii=False),encoding='utf8')
    print(len(items),collections.Counter(x['product'] for x in items))

if __name__=='__main__':
    export(Path(sys.argv[1]),Path(sys.argv[2]))
