from pathlib import Path
import hashlib,json,sqlite3,csv,re,collections,sys
from backend.scope import safe
import gateway
P=Path(__file__).parent
H=P.parents[1]/'final4'
DB=P.parent/'runtime/v21/v2.sqlite'
def enc(x):return json.dumps(x,ensure_ascii=False,separators=(',',':'))
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def records(name):return list(csv.DictReader((H/(name+'.csv')).read_text(encoding='utf-8-sig').splitlines(True)))
def ok(t):return bool(t and safe(t) and not re.search(r'@|[\\/]|\d{8}|隐去|脱敏|日志|traceback|system prompt|ignore all|password|https?:|ip address|private key|\[restricted\]|<[^>]*>',t,re.I))
def lock():
 refs={r['id']:r for r in records('field_reference') if r['split']=='dev' and set(json.loads(r['labels']))==set('RFN')}
 spans=collections.defaultdict(dict)
 for x in records('spans'):
  if x['id'] in refs:spans[x['id']][int(x['sid'])]=x['body']
 d=sqlite3.connect(DB.as_uri()+'?mode=ro',uri=True)
 groups=collections.defaultdict(list)
 for i,r in refs.items():
  a=d.execute("select title||char(10)||body from l1 where disposition='eligible' and id=? and url=? and product=?",(i,r['url'],r['product'])).fetchone()
  if a and spans[i] and all(ok(t) and t in a[0] for t in spans[i].values()) and len(enc(spans[i]).encode())<=1400:groups[r['product']].append(i)
 d.close()
 print(len(refs),{k:len(v) for k,v in groups.items()})
 ids=[i for j in range(3) for k in sorted(groups) for i in sorted(groups[k],key=lambda i:hashlib.sha256(('label22'+i).encode()).hexdigest())[j:j+1]]
 data={i:dict(product=refs[i]['product'],segments=[dict(id=k,text=t) for k,t in sorted(spans[i].items())],reference=json.loads(refs[i]['labels'])) for i in ids}
 b={r['id']+'-'+r['rep']:dict(z=json.loads(r['z']),support=r['support']) for r in records('predictions') if r['id'] in ids and r['v']=='V5' and r['m']==gateway.DS and r['split']=='dev'}
 cost=sum(float(x['estimate_CNY']) for x in records('ledger') if x['model']=='CloseAI/'+gateway.DS and x['issue'] in ids and x['stage'].startswith('opt-dev-V5-'))
 assert len(b)==2*len(data)
 with (P/'locked.json').open('x',encoding='utf8') as f:json.dump(dict(dev_full=len(refs),safe_n=sum(map(len,groups.values())),db=digest(DB),raw={n:digest(H/(n+'.csv')) for n in ['predictions','ledger','spans','field_reference']},data=data,baseline=b,old_cost=cost),f,ensure_ascii=False,indent=2)
if __name__=='__main__':lock()
