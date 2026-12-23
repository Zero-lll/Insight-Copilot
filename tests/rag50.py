"""Offline retrieval → model contract → published answer with real SQLite source checks."""
import sys, json, sqlite3
from pathlib import Path
from contextlib import nullcontext
from types import SimpleNamespace
from unittest.mock import patch

root=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(root),str(root/'cloud'),str(root/'outputs/V2')]
import web35 as w
import retrieval22

db=sqlite3.connect(':memory:')
db.execute('create table l1(id integer primary key,product,repo,number,url,created_at,disposition,title,body)')
hits=[]
for i,p in enumerate('ABB',1):
    url=f'https://github.com/org/{p}/issues/{i}'
    body='The generated image always looks blurry with these settings.' if i<3 else 'The generated image is not blurry and works fine now.'
    db.execute("insert into l1 values(?,?,?,?,?,'2025-05-05','eligible','',?)",(i,p,'org/'+p,i,url,body))
    hits.append(dict(issue_id=i,product=p,url=url))
scope=dict(products=['A','B'],sources=['org/A','org/B'],**{'from':'2025-01-01','to':'2025-12-31'})
base=dict(scope=scope,ev=[],parts=[],activities=[],limits='',q='private question',
          audit=dict(rows=[['A',1,1,1],['B',2,2,2]],metrics={}),_focus50=['画面模糊'])
action=2
from v3 import grounded50 as g
assert g.guard_rows([(1,'S'),(1,'S')],[{'lines':['Inpaint failed with incompatible ControlNet.']},{'lines':['The mask editor displays only black.']}],'遮罩编辑',['遮罩绘制'])==[(1,'U'),(1,'S')]
try:
    json.loads('{"findings":[1],"findings":[]}',object_pairs_hook=g.unique_fields)
except ValueError:pass
else:raise AssertionError('repeated JSON field')

def answer(rows,findings,nxt=None):
    return {'content':json.dumps(dict(rows=rows,findings=findings,next=nxt or []))}
def run(second):
    calls=[]
    def chat(messages,usage):
        assert 'private question' not in str(messages) and 'github.com' not in str(messages)
        assert 'findings' in messages[0]['content']
        docs=json.loads(messages[1]['content'])['材料']
        calls.append(len(docs))
        if len(calls)==1:
            return answer(
                [[1,1,'S'],[2,1,'U']],[['画面模糊',[1],action],['画面模糊',[2],action],['画面模糊',[9],action]],
                [2,1,'样本不足'])
        if second is None:raise TimeoutError()
        return second
    with patch.object(w.hy,'chat',side_effect=chat):
        result=w.judge(base,'生成质量','local','local')
    assert calls==[2,1],calls
    assert result and 'generated image' not in str(result)
    assert result['rag50']['sources']==dict(retrieval=2,rule=0,extra=1)
    return result
with patch.object(w,'engine',SimpleNamespace(read=lambda:nullcontext(db))),patch.object(w.hy,'enabled',return_value=True),patch.object(w.hy,'budget',return_value=True),patch.object(retrieval22,'retrieve',return_value=hits):
    w.add_candidates(base,dict(hits=hits[:2],mode='模拟检索'))
    r=run(answer([[1,1,'C']],[['画面模糊',[1],action],['画面失真',[1],action],['画面模糊',[1],'unsafe']]))
    assert r['rag50']['rejected']==4
    parts=[p for p in r['parts'] if p[0].startswith('模型归纳')]
    assert [p[2] for p in parts]==[[0],[1]] and '反例' in parts[1][1]
    assert r['ev'][1]['url']==hits[2]['url']
    for bad in (None,{'content':'{'},answer([[1,99,'S']],[['画面模糊',[1],action]])):
        assert run(bad)['rag50']['findings']==1
    base['_counter50']=True
    def no_counter(messages,usage):
        docs=json.loads(messages[-1]['content'])['材料']
        return answer([[i,1,'S' if len(docs)>1 else 'U'] for i,_,_ in docs],[])
    with patch.object(w.hy,'chat',side_effect=no_counter):
        r=w.judge(base,'生成质量','local','local')
        assert '缺少反例' in str(r['activities']) and '反例核查' in str(r['parts'])
db.close()
print('RAG50 OK: cited synthesis, counterexample, rejected IDs, wrong facet, timeout, malformed JSON, invalid line')

# Recompute the public regression table without credentials or private text.
runs=json.loads((root/'evaluation/V3/rag50/results.json').read_text('utf8'))['runs']
assert len(runs)==14 and len({(x['round'],x['model'],x['task']) for x in runs})==14
for task in (1,2):
    assert len({x['first_context_sha256_prefix'] for x in runs if x['task']==task})==1
for arm,n,passed in [('a',4,0),('b',4,4),('c',4,3),('d',2,2)]:
    group=[x for x in runs if x['round']==arm]
    assert len(group)==n and sum(bool(x['findings']) for x in group)==passed
for x in runs:
    assert x['calls']==x['metrics']['模型请求']<=2
    assert x['generation']['findings']==len(x['findings'])
    refs={url for part in x['findings'] for url in part['refs']}
    assert x['generation']['cited']==len(refs)
    if x['round']=='d':
        assert x['metrics']['支持']==1 and refs=={'https://github.com/Comfy-Org/ComfyUI/issues/10462'}
    if x['round']=='c' and x['task']==1:
        assert x['supplement'] and x['metrics']['反例']==0
print('RAG50 archived calls and attribution checked')
