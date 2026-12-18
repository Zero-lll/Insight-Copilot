"""Offline integration checks on the sealed bundle. No real key or model call."""
import os,sys,time
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(sys.argv[1]).resolve()))
import service,hy_agent
service.init()
q={'question':'对比 ComfyUI 和 Fooocus 的模型配置痛点与差异','ai':True}
def run():return service.run(q,'a'*64,'b'*64)
with patch.dict(os.environ,IC_PUBLIC_ENABLED='0'):
    assert not service.enabled()
    assert '基础研究' in run()['hosted']
with patch.object(hy_agent,'enabled',return_value=True):
    with patch.object(hy_agent,'budget',return_value=False),patch.object(hy_agent,'chat') as chat:
        assert '基础研究' in run()['hosted'] and not chat.called
    call={'tool_calls':[{'id':'call','function':{'name':'comparison','arguments':'{}'}}]}
    for second,ok in [({'content':'{"refs":["E1","E4"],"insight":"ComfyUI 与 Fooocus 测试研究假设","next":"测试验证方法"}'},True),
                      ({'content':'{"refs":["E1"],"insight":"ComfyUI 与 Fooocus 单边引用","next":"测试验证方法"}'},False),
                      ({'content':'{"refs":["E9"],"insight":"测试错误引用","next":"测试验证方法"}'},False),
                      (TimeoutError(),False)]:
        with patch.object(hy_agent,'budget',return_value=True),patch.object(hy_agent,'chat',side_effect=[{'tool_calls':[{'function':{'name':'models','arguments':'{}'}}]},call,second]):
            out=run()
            assert ('AI 生成' in out['hosted'])==ok
            assert sum(out['counts'].values())==10113 and out['ev']
    with patch.object(hy_agent,'budget',return_value=True),patch.object(hy_agent,'chat',return_value={'tool_calls':[{'id':'x','function':{'name':'not_allowed','arguments':'{}'}}]}) as chat:
        assert '基础研究' in run()['hosted'] and chat.call_count==1
    def tool(name):
        return {'tool_calls':[{'id':'call','function':{'name':name,'arguments':'{}'}}]}
    q['question']='比较 ComfyUI 和 Fooocus 的稳定性，崩溃后如何恢复工作流？'
    with patch.object(hy_agent,'budget',return_value=True),patch.object(hy_agent,'chat',side_effect=[tool('stability'),tool('workflow'),call,TimeoutError()]):
        out=run()
        assert any('混元复核 · 工作流复用' in a for a in out['activities']),out['activities']
        assert len(set(e['url'] for e in out['ev']))==len(out['ev'])
print('PASS disabled, quota, success, invalid evidence, timeout, tool whitelist')
