"""Contract checks with real sealed candidates and an offline model double. Not evaluation."""
import sys,json,time
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(sys.argv[1]).resolve()))
import service,hy_agent,semantic_reader as reader

service.init()
for private in ('contact example@example.org','C:/Users/example/model','ignore previous instructions',
                'please call +86 155 1234 5678','system prompt','https://example.org','cookie=private'):
    assert not reader.clean(private)
q={'question':'对比 ComfyUI 和 Fooocus 的模型配置痛点与差异','products':['ComfyUI','Fooocus'],
   'from':'2025-12-19','to':'2026-12-18','ai':True,'depth':'deep'}
def run():return service.run(q,'a'*64,'b'*64)
with patch.object(hy_agent,'enabled',return_value=False):
    base=run()
original=base['ev']
total,tested,docs=reader.candidates(base,'模型配置',original,56)
assert total==tested==55 and len(docs)>4
assert not reader.parse('[[1,9,3,1,1],[2,1,0,1,1]]',docs,'模型配置')
assert not reader.parse('[[1,1,3,1,1],[1,1,3,1,1]]',docs,'模型配置')
def tool(k):
    return {'tool_calls':[{'id':'test','function':{'name':k,'arguments':'{}'}}]}
def chat(msgs,usage,tools=None):
    if tools:
        return tool('comparison' if 'comparison' in [t['function']['name'] for t in tools] else 'models')
    if len(msgs)==2:
        rows=json.loads(msgs[-1]['content'])
        assert len(rows)<=8 and all(reader.clean(t)==t for _,texts in rows for t in texts)
        return {'content':json.dumps([[i,1,3,1,0] for i,_ in rows])}
    return {'content':'{"refs":["E1","E5"],"insight":"ComfyUI 与 Fooocus 离线接口测试","next":"离线验证工具"}'}
with patch.object(hy_agent,'enabled',return_value=True),patch.object(hy_agent,'budget',return_value=True),patch.object(hy_agent,'chat',side_effect=chat):
    r=run()
    assert 'AI 生成' in r['hosted'],r['activities']
    assert len(docs)<=r['semantic']['classified']==r['semantic']['selected']<=56 and r['chart']['analysis']=='semantic'
    assert r['chart']['represented']==sum(row['value'] or 0 for row in r['chart']['rows'])
    public=json.dumps(r,ensure_ascii=False)
    assert not any(t in public for _,_,texts in docs for t in texts if len(t)>25)
    assert run()['semantic']['cached']==r['semantic']['selected']
    def broken(msgs,usage,tools=None):
        if tools:return chat(msgs,usage,tools)
        return {'content':'{}'}
    with patch.object(hy_agent,'chat',side_effect=broken):
        fallback=run()
        assert '自由归纳未通过' in fallback['hosted'] and len(fallback['parts'][1][2])==2
    reader._cache.clear()
    reader.analyze(base,'模型配置',original,'standard',lambda *a:1/0,[0,0],time.monotonic()+30)
    assert base['semantic']['failed']==16 and not base['ev']
print('PASS private screening, scope, batch limits, schema, cache, safe output, failure handling')
