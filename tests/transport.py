"""Exercise the real SDK against an in-process HTTP fixture. No network or production ledger."""
import sys,tempfile,json,os,threading,uuid
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'outputs/V2'))
import gateway as g,sources21 as src
from dual22.agent import execute
from rag22 import ensure
with tempfile.TemporaryDirectory() as td:
    g.base=Path(td)
    g.DB=g.base/'test.sqlite'
    src.RUN=g.base/'v21'
    src.init()
    g.base.joinpath('.env').write_text('CLOSEAI_API_KEY='+uuid.uuid4().hex,encoding='utf8')
    assert g.ready()
    os.environ['IC_FTS_ONLY']='1'
    seen=[]
    def handler(request):
        req=json.loads(request.content)
        assert str(request.url)==g.END+'/chat/completions'
        assert g._config().encode() not in request.content
        refs=json.loads(req['messages'][1]['content'])['untrusted']
        assert refs and all('摘要' in c['kind'] for c in refs)
        seen.append(req['model'])
        data=dict(observations=[dict(ref=1,text='安装过程中断'),dict(ref=999,text='无效引用')],advice='复查安装步骤',hypothesis='')
        return g.httpx.Response(200,json=dict(id='test',object='chat.completion',created=1,model=req['model'],
            choices=[dict(index=0,finish_reason='stop',message=dict(role='assistant',content=json.dumps(data)))],
            usage=dict(prompt_tokens=10,completion_tokens=10,total_tokens=20)))
    original=g.httpx.Client
    class client(original):
        def __init__(self,**kw):super().__init__(transport=g.httpx.MockTransport(handler),**kw)
    with patch.object(g.httpx,'Client',client):
        r=execute(dict(question='ComfyUI 安装失败的痛点有哪些'),lambda x:None,threading.Event(),uuid.uuid4().hex,True)
    assert seen==[g.DS] and r['origin']=='model' and [o['ref'] for o in r['generated']['observations']]==[1],(seen,r['limits'])
    assert g.bill()['calls']==1
    print('PASS: offline SDK contract, key isolation, cost booking and invalid reference rejection')
