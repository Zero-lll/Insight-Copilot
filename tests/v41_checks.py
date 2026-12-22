"""Independent synthetic inputs. Does not grade real research."""
from pathlib import Path
import sys,json
root=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(root),str(root/'evaluation/V3/v41')]
import routing,archive
from v3 import fixture41,guard41 as guard,methods40,research

def rejects(fn):
    try:fn()
    except ValueError:return
    raise AssertionError('unsafe acceptance')

def run():
    e,_,_=fixture41.build()
    from backend.scope import Stop
    ps=routing.P
    def query(q):return e.run(dict(products=ps,question=q),'live')
    r=query('对比工作流子主题差异')
    assert e.total==12 and r['audit']['metrics']['可检索']==11 and r['audit']['metrics']['有效判读']==0
    assert query('检索 workflow')['ev'] and query('对比生成质量子主题差异')['audit']['metrics']['初步命中']==0
    assert '零命中' in query('对比生成质量子主题差异')['audit']['advice']
    assert not any(x['number']==12 for x in r['ev'])
    try:e.run({'question':'主帖数量','from':'2025-02-01','to':'2025-02-28'},'live')
    except Stop as ex:assert '未收录' in str(ex)
    else:raise AssertionError()
    r['semantic']=dict(groups={p:{'topic':n} for p,n in zip(ps,[52,1])},by_product=dict(zip(ps,[52,1])))
    r['counts']={p:100 for p in ps}
    r['parts'].append(['AI 研究假设','两款都存在主要痛点',[0]])
    research.review(r,total=200)
    assert '补查' in r['audit']['advice'] and '排名' in r['audit']['advice']
    assert r['audit']['grade']=='个案展示' and not any(x[0]=='AI 研究假设' for x in r['parts'])
    assert '关闭不等于修复' in r['limits']
    r=query('对比工作流子主题差异')
    payload=dict(产品顺序=ps,问题=r['q'],待核主张='保存工作流失败',时间=['2025-01-01','2025-12-31'],类别='竞品',
        明细=[[p,'保存与复用',4,n] for p,n in zip(ps,[5,6])])
    with e.read() as db:
        guard.bind(r,payload,'工作流',db)
        rejects(lambda:guard.bind(r,dict(payload,明细=[[p,'保存与复用',2,4] for p in ps]),'工作流',db))
    docs=[dict(product=ps[0],day='2025-01-01',url='https://github.com/ic-fixture/InvokeAI/issues/1',number=1,lines=['Workflow save failed on restart.'])]
    for bad in [dict(product=ps[1]),dict(day='2024-01-01'),dict(number=9),dict(lines=['Invented source.'])]:
        rejects(lambda:e.verify_claim(r,payload,[dict(docs[0],**bad)],'','工作流',[],None))
    def call(v,confirm=False):
        base=dict(finding='全体用户增长99%，B高于A',next='已经解决',refs=[[1,1,'S']])
        replies=iter([json.dumps(base),v if isinstance(v,Exception) or isinstance(v,str) else json.dumps(dict(base,rows=v))])
        def chat(_):
            ans=next(replies)
            if isinstance(ans,Exception):raise ans
            return ans
        key=(payload['待核主张'],ps[0],docs[0]['day'],docs[0]['url'],1,docs[0]['lines'][0])
        out=guard.study(payload,docs,'',lambda p:[],chat,confirmed={key:'S'} if confirm else {})
        a=out['answer']
        assert '+13.33' in a['finding'] and '99' not in str(a) and '已经解决' not in str(a)
        return out
    for v in ('bad',TimeoutError(),[[1,1,'C']],[[1,1,'S'],[1,1,'C']],[[1,7,'S']],[[1,1,'S']]):
        out=call(v)
        assert out['fallback'] and not out['sources']
    assert call('bad',True)['sources'][0]['line']==1
    assert call(TimeoutError(),True)['sources'][0]['line']==1
    assert call([[1,1,'S']],True)['answer']['refs']==[[1,1,'S']]
    assert not call([[1,1,'C']],True)['sources']
    rejects(lambda:guard.validated(dict(payload,明细=[[p,'a',5,4] for p in ps])))
    period=dict(payload,类别='期间',产品顺序=ps[:1],明细=[[f'2025-{m:02d}',int(m<=6),4] for m in range(1,13)])
    assert guard.validated(period)['delta']==-25
    period['明细'][0][1:]=[0,0]
    assert guard.validated(period)['delta'] is None
    period['明细'].reverse()
    rejects(lambda:guard.validated(period))
    rejects(lambda:methods40.method(dict(review39=dict(products=['x']),tables=[('更新前后',[],[
        ['x','2025-01-01','2025-01-01',0,1],['x','2025-01-03','2025-01-03',1,1]])])))
    e.fixture.cleanup()
    history=archive.archive()
    assert history['36']['new']['passed']==2 and history['38']['v38']['passed']==1
    assert not history['tasks']['family_overlap']
    result=routing.main()['arms']
    assert result['mock']['passed']==result['route']['passed']==8 and result['mock']['fallback']==3
    assert all(row['contract'] for row in result['fixed']['rows'][:3])
    print('Archive, 52:1, scope, SQL, FTS5, review failure and 24 route contracts checked.')
if __name__=='__main__':run()
