"""Tiny synthetic qrels for metric arithmetic, never human labels."""
import sys,tempfile,json,csv,math
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'evaluation/V3/v41'))
import pool
def reject(fn):
    try:fn()
    except ValueError:return
    raise AssertionError('expected rejection')
def run(path):
    groups={q:{a:dict(urls=rank,ms=i+1) for a in pool.ARMS} for i,(q,rank) in enumerate([
        ('q',['b','a','c']),('negative',['x']),('partial',['y']),('empty',[])])}
    groups['q']['R1']['urls']=['d']
    grades={'a':2,'b':0,'c':1,'d':2,'x':0,'y':1}
    keys={(q,u):q for q,g in groups.items() for arm in g.values() for u in arm['urls']}
    out=path/'merged.csv'
    pool.export(keys,path/'blank')
    assert 'R1' not in (path/'blank').read_text('utf-8-sig')
    reject(lambda:pool.sheet(path/'blank',keys))
    def fill(file,grader,pairs,wrong=False):
        pool.write(file,[dict(id=q,url=u,question=q,relevance=0 if wrong and u=='a' else grades[u],annotator=grader,version='synthetic') for q,u in pairs])
    a,b,c=(path/x for x in 'abc')
    fill(a,'script1',keys);fill(b,'script2',keys,True)
    reject(lambda:pool.merge(keys,a,a,out))
    reject(lambda:pool.merge(keys,a,b,out))
    assert Path(str(out)+'.pending.csv').exists()
    fill(c,'script3',[('q','a')])
    reject(lambda:pool.sheet(c,keys))
    pool.merge(keys,a,b,out,c)
    result=pool.score(groups,pool.sheet(out,keys))
    m=result['literal']['quality']
    for k,v in dict(hit5=1,precision5=.2,recall_pool5=.5,mrr5=.5,false_alarm=1).items():
        assert m[k]['n']==1 and m[k]['mean']==v
    assert result['R1']['quality']['mrr5']['mean']==1
    assert math.isclose(m['ndcg5']['mean'],(1+(3/math.log2(3)+.5)/(3+3/math.log2(3)+.5))/2)
    assert result['literal']['empty_pool']==result['literal']['partial_only']==1
    assert result['literal']['p95_ms']==4
    for i,rows in enumerate([list(keys)*2,[('q','bad')]]):
        bad=path/str(i);fill(bad,'script',rows,True) if i==0 else pool.write(bad,[dict(id='q',url='bad',question='q')])
        reject(lambda:pool.sheet(bad,keys))
    return result
if __name__=='__main__':
    with tempfile.TemporaryDirectory() as p:
        result=run(Path(p))
        print(json.dumps(dict(version='pool41-synthetic',questions=4,k=5,failed=0,skipped=0,
            timing='fixed synthetic input, not benchmark',arms=result),indent=2))
