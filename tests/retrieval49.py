"""Public no-key replay of aggregate gates plus a synthetic fusion regression."""
from pathlib import Path
import hashlib,sys
from unittest.mock import patch
from types import SimpleNamespace
ROOT=Path(__file__).resolve().parents[1]
D=ROOT/'evaluation/V3/retrieval49'
sys.path[:0]=[str(D),str(ROOT/'outputs/V2')]
from bench import read,select,summarize,compare,digest,SRC
from literal import summary
import retrieval22 as rr
import strict
dev=read(D/'dev.json')
proxy=read(D/'proxy.json')
assert dev['inputs']==proxy['inputs']
assert digest(read(D/'protocol.json'))==dev['inputs']['protocol']
assert hashlib.sha256(SRC.read_bytes().replace(b'\r\n',b'\n')).hexdigest()==dev['inputs']['code']
for data,n in [(dev,20),(proxy,102)]:
    rows=data['rows']
    assert n==len(rows)==len(set(r['id'] for r in rows))
    assert all(summarize(rows,m)==stats for m,stats in data['stats'].items())
    assert not data['skipped'] and not any(x['errors'] for x in data['stats'].values())
assert select(dev['stats'])==dev['selected']=='R4'
assert compare(proxy['rows'],'R4')==proxy['paired'] and proxy['paired']['gate']
for p,results in proxy['by_product'].items():
    for m in results:
        assert summarize([r for r in proxy['rows'] if r['product']==p],m)==results[m]
mentions=read(D/'mentions.json')
assert digest(read(D/'literal.json'))==mentions['protocol']
assert len({(r['term'],r['product']) for r in mentions['rows']})==108
assert all(summary(mentions['rows'],m)==v for m,v in mentions['stats'].items())
assert mentions['stats']['R6']['hit']<mentions['stats']['R4']['hit']
assert strict.literal_term('查找原文包含「torch.cuda」的反馈')=='torch.cuda'
assert strict.literal_term('相似报错 CUDA out of memory') is None
try:strict.literal_term('原文包含「bad; DROP」')
except ValueError:pass
else:raise AssertionError('unsafe literal')
# One strong head match versus a document at position 10 in both channels.
class DB:
    def execute(self,query,params):
        assert 'eligible' in query and params[0] in range(1,21)
        return SimpleNamespace(description=[('id',)],fetchone=lambda:params)
def vec(_,q,allowed,k):
    return [(i,.5,'title',0,4) for i in [*range(11,20),10,10,999]]
fake=SimpleNamespace(ids=lambda _:range(1,21),vector_spans=vec)
with patch.dict(sys.modules,rag22=fake),patch.object(rr,'scope_ids',side_effect=lambda *_:set(range(1,21))),patch.object(rr,'keyword',return_value=list(range(1,11))),patch.object(rr,'quote',side_effect=lambda r,*_:r):
    def retrieve(m):return [v['id'] for v in rr.retrieve(DB(),dict(version='fixed'),'test',m)]
    assert retrieve('R2')[0]==10
    assert retrieve('R4')[:2]==[1,11]
    assert 999 not in retrieve('R4')
print('V4.9 rank, cross-split checks, exact-term negative result and rollout gate OK')

before=read(D.parent/'rag48/paired.json')
all_r4=read(D/'flow-all-r4.json')
final=read(D/'flow-final.json')
assert all(r['n']==12 and not r['failed'] and not r['skipped'] for r in [before,all_r4,final])
assert before['protocol']==all_r4['protocol']==final['protocol']
assert {r['id']:r['live47'] for r in before['rows']}=={r['id']:r['live47'] for r in final['rows']}
assert sum(sum(r['live47']) for r in all_r4['rows'])==77
assert sum(sum(r['live47']) for r in final['rows'])==78
