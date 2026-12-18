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
    for second,ok in [({'content':'{"refs":["E1"],"insight":"测试研究假设","next":"测试验证方法"}'},True),
                      ({'content':'{"refs":["E9"],"insight":"测试错误引用","next":"测试验证方法"}'},False),
                      (TimeoutError(),False)]:
        with patch.object(hy_agent,'budget',return_value=True),patch.object(hy_agent,'chat',side_effect=[call,second]):
            out=run()
            assert ('AI 生成' in out['hosted'])==ok
            assert sum(out['counts'].values())==10694 and out['ev']
    with patch.object(hy_agent,'budget',return_value=True),patch.object(hy_agent,'chat',return_value={'tool_calls':[{'id':'x','function':{'name':'not_allowed','arguments':'{}'}}]}) as chat:
        assert '基础研究' in run()['hosted'] and chat.call_count==1
print('PASS disabled, quota, success, invalid evidence, timeout, tool whitelist')
