"""Three public assistant modes. No keys or model traffic."""
from pathlib import Path
from unittest.mock import patch, Mock
import sys
root=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(root),str(root/'cloud'),str(root/'outputs/V2')]
import web35 as w

def route(q,mode='agent',**kw):
    return w.strategy(dict(question=q,**kw),mode)[0]

for mode in ('agent','deepseek'):
    for topic in ('提示词','生成质量','遮罩编辑','创作效率'):
        assert route('分析'+topic+'障碍并核查反例',mode)=='verify',topic
    assert route('统计工作流反馈数量',mode)=='basic'
    assert route('分析提示词障碍',mode,method='反馈检索')=='basic'
    assert route('分析提示词障碍',mode,skill='volume')=='basic'
assert route('分析模型配置需求')=='standard'
assert route('深入分析工作流痛点')=='deep'
assert route('深入分析工作流痛点','deepseek')=='tools'
for legacy in ('standard','deep','verify','dsverify'):
    assert route('提示词障碍',legacy)==legacy.removeprefix('ds')

fake=Mock(fixture=False)
with patch.object(w,'engine',fake),patch.object(w,'ready') as ready,patch.object(w.hy,'budget') as budget,patch.object(w.hy,'chat') as chat:
    fake.run.return_value={}
    preview=w.handle(dict(model='agent',question='深度分析工作流痛点'),'a','b',True)
    assert preview['approach']=='深入分析'
    w.handle(dict(model='agent',question='统计工作流反馈数量'),'a','b',False)
    budget.assert_not_called()
    chat.assert_not_called()
    def run(req,arm,selector):
        selector[0]([], [0,0], ['tool'])
        return dict(profile=True,activities=[])
    fake.run.side_effect=run
    def read(report,kind,depth,request,remaining):
        assert remaining==1
        request([], [0,0])
        try:request([], [0,0])
        except RuntimeError as exc:assert str(exc)=='tool limit'
        else:raise AssertionError('third request permitted')
        return False
    with patch.object(w.hy,'enabled',return_value=True),patch.object(w,'enrich',side_effect=read):
        result=w.dynamic({},'a','b',False,'deep','工作流')
        assert '已保留' in result['hosted'] and chat.call_count==2
        assert [c.args[1] for c in budget.call_args_list]==['reserve','fallback']
print('V4.6 automatic modes and shared two-call cap OK')

# A dynamic tool and the semantic reader can both cite the same post.
base=dict(ev=[dict(url='a',product='A',quote='original')],parts=[['first','',[0]]],
          summary='',audit=dict(rows=[['A',1,1,1]],metrics={}))
def overlap(draft,*args,**kwargs):
    draft.update(ev=[dict(url=u,product='A',quote='review') for u in ('b','a')],
                 semantic=dict(classified=2,failed=0,by_product={'A':2},groups={'A':{'x':2}},
                               related=2,submitted=2,cached=0,off_topic=0,uncertain=0),
                 parts=[['second','',[0,1]]],activities=[],plots=[],limits=[])
with patch.object(w.reader,'analyze',side_effect=overlap):
    assert w.enrich(base,'工作流','deep',None,1)
assert [e['url'] for e in base['ev']]==['a','b']
assert [p[2] for p in base['parts']]==[[0],[1,0]]
assert base['audit']['metrics']['报告引用']==2
assert all(q in base['ev'][0]['quote'] for q in ('original','review'))
print('V4.6 overlapping evidence and citation remapping OK')
