"""Score a completely reviewed blind pool only. python score.py OUT_DIR ANNOTATED.csv"""
import sys,json,csv,statistics,math,collections
from pathlib import Path
root=Path(sys.argv[1])
def rows(path):
 with open(path,encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
expected={(x['id'],x['url']) for x in rows(root/'blind.csv')}
grades={}
for x in rows(sys.argv[2]):
 key=x['id'],x['url']
 if key in grades or x['relevance'] not in ('相关','部分相关','无关') or any(not x[k].strip() for k in ('annotator','version','support','omission','error')):
  sys.exit('有重复或未完成标注，暂停评分')
 grades[key]={'相关':2,'部分相关':1,'无关':0}[x['relevance']]
if not expected or expected!=set(grades):sys.exit('盲池与标注不一致')
out=collections.defaultdict(list)
skip=0
def dcg(vals):return sum((2**v-1)/math.log2(i+2) for i,v in enumerate(vals[:5]))
for line in (root/'raw.jsonl').read_text('utf8').splitlines():
 r=json.loads(line)
 if 'urls' not in r:continue
 i=r['id'];truth=sorted([n for (q,u),n in grades.items() if q==i],reverse=True)
 g=[grades[i,url] for url in r['urls'][:5]]
 if 2 not in truth:skip+=1;continue
 out[r['arm']].append([int(2 in g),g.count(2)/5,g.count(2)/truth.count(2),1/(g.index(2)+1) if 2 in g else 0,dcg(g)/dcg(truth)])
print('无完全相关参照的题组数',skip)
for arm,data in out.items():print(arm,len(data),'Hit P R MRR nDCG',*[round(statistics.mean(x),4) for x in zip(*data)])
