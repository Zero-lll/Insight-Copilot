"""Reproduce public ranks and test evidence integrity without a model or private bundle."""
from pathlib import Path
import sys
from unittest.mock import patch
root=Path(__file__).resolve().parents[1]
d=root/'evaluation/V3/rag48'
sys.path[:0]=[str(root),str(d)]
from audit import replay,read,metrics
from agree import compare
from refill import supplement
from v3 import evidence_report as rep,semantic35 as sem

def rejects(fn):
    try:fn()
    except ValueError:return
    raise AssertionError('expected rejection')

a=read(d/'replay.json')
assert replay(a['ranks'])==a['results']
rejects(lambda:replay(a['ranks'][:-1]))
rejects(lambda:metrics(dict(positions=[3,3],references=2)))
assert a['results']['paired']['R2_vs_R0']['loss']==['H18']
for item,path in zip(a['pools'],['dev3','val']):
    old=read(d.parent/'v41'/(path+'.json'))
    assert all(item[k]==old[k] for k in ['sha256','pairs','pending','arms'])
    assert item['top5_overlap']['fused']==5*item['questions']
for name in ['paired','english25','english24']:
    data=read(d/(name+'.json'))
    assert not data['failed'] and not data['skipped'] and len(data['rows'])==data['n']==12
    for arm in ['live47','refill48']:
        assert data[arm]['both']==sum(all(r[arm]) for r in data['rows'])
        assert data[arm]['docs']==sum(sum(r[arm]) for r in data['rows'])
def review(who,grades):
    return {i:dict(annotator=who,version='v',relevance=k) for i,k in enumerate(grades)}
a=review('A','012')
assert compare(a,review('B','021'))['cohen_kappa']==0
assert compare(a,review('B','012'))['cohen_kappa']==1
assert compare(review('A','0'),review('B','0'))['cohen_kappa'] is None
rejects(lambda:compare(a,a))
rejects(lambda:compare(a,review('B','01?')))

def doc(p,n):
    return dict(product=p,url=f'https://github.com/org/{p}/issues/{n}',day='2025-01-01',number=n,lines=['synthetic'])
ds=[doc('A',1),doc('B',2),doc('B',3)]
base=dict(scope=dict(products=['A','B'],sources=['org/A','org/B']),ev=ds,
          retrieval47=dict(counts={'A':1,'B':2}),limits='',audit=dict(rows=[['A',2,2,1],['B',2,2,2]],metrics={}))
def retrieve(db,s,q,mode,k):
    assert s['products']==['B'] and s['sources']==['org/B'] and mode=='R2' and k==24
    return [ds[0],dict(ds[1],url='https://github.com/org/A/issues/2'),ds[1],ds[1]]
def fetch(db,s,kind,p,url,n):return ds[n-1]
with patch.object(sem,'fetch',fetch):
    got,n=supplement(None,base,'提示词','q',[ds[0]],retrieve,sem)
    assert n==1 and got==ds[:2]
    assert supplement(None,base,'提示词','q',got,None,sem)==(got,0)

def apply(rows,docs=ds,sent=True):
    trace=dict(claim='demo',version='test',log=[dict(docs=docs,rows=rows,sent=sent,next=[])])
    with patch.object(rep,'fetch',fetch):
        return rep.apply(None,base,'提示词',trace)
r=apply([(1,'S'),(1,'C'),(99,'S')])
assert len(r['ev'])==2 and r['audit']['metrics']['未判']==1
assert r['tables'][0][2][1]==['B',2,2,2,0,2,1,1,0,1,0,0]
assert not apply([(1,'S')],sent=False)['ev']
assert not apply([(True,'S')])['ev']
assert any(t=='材料缺口' for t,_,_ in apply([(1,'N')],ds[:1])['parts'])
rejects(lambda:apply([],ds+ds))
rejects(lambda:apply([],[dict(ds[0],product='B')]))
rejects(lambda:apply([],[dict(ds[0],lines=['wrong'])]))
print('RAG: archived ranks, candidate pools, paired coverage, agreement and evidence guards OK')

# Real SQLite + FTS5 and production RRF. Only dense ranks are synthetic here.
import sqlite3,tempfile,contextlib
from types import SimpleNamespace
sys.path.insert(0,str(root/'outputs/V2'))
import retrieval22 as rr
with tempfile.TemporaryDirectory() as folder,contextlib.closing(sqlite3.connect(str(Path(folder)/'x.sqlite'))) as db:
    db.executescript("""
    create table l1(id integer primary key,product,repo,number,url,created_at,disposition,title,body);
    create virtual table search using fts5(title,body);
    """)
    for i,title in enumerate(['mask failure','mask failure','paint selection','mask wrong product','mask older case','mask hidden'],1):
        repo='org/B' if i==4 else 'org/A'
        date='2024-12-31' if i==5 else '2025-12-31T23:59:59Z'
        db.execute('insert into l1 values (?,?,?,?,?,?,?,?,?)',(i,repo[-1],repo,i,f'https://github.com/{repo}/issues/{i}',date,'hidden' if i==6 else 'eligible',title,''))
        db.execute('insert into search(rowid,title,body) values (?,?,?)',(i,title,''))
    s={'version':'t','products':['A'],'sources':['org/A'],'from':'2025-01-01','to':'2025-12-31','layer':'L1','keyword':''}
    def vectors(version,q,allowed,k):
        assert allowed=={1,2,3}
        return [(i,score,'title',0,12) for i,score in [(4,1),(3,.9),(3,.8),(2,.3),(6,.1)]]
    module=SimpleNamespace(ids=lambda v:set(range(1,7)),vector_spans=vectors)
    with patch.object(rr,'dbpath',return_value=Path(folder)/'x.sqlite'),patch.dict(sys.modules,rag22=module):
        def ids(m):return [h['issue_id'] for h in rr.retrieve(db,s,'遮罩',m,5)]
        assert ids('R0')==[1,2] and ids('R1')==[3,2]
        # ID 2 occurs twice at rank 2, ahead of either rank-1 singleton.
        assert ids('R2')==[2,1,3] and set(ids('R3'))=={1,2,3}
        assert rr.retrieve(db,s,' ','R2',5)==[]
        rejects(lambda:rr.retrieve(db,s,'mask','R2',0))
        rejects(lambda:rr.retrieve(db,dict(s,version='latest'),'mask','R2',5))
print('SQLite FTS5 and RRF with simulated dense ranks OK')
