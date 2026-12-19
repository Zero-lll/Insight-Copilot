"""Regression only. Feed identical recorded replies, assert matching requests."""
from pathlib import Path
import sys,json
here=Path(__file__).resolve().parent
sys.path[:0]=[str(here.parents[2]),str(Path(sys.argv[2]).resolve())]
import service
from v3 import evidence38 as ev
w=Path(sys.argv[1])
read=lambda p:json.loads(p.read_text('utf8'))
prompt=read(here.parent/'hy36/protocol.json')['prompt']
for task,(payload,docs,kind,terms,pool) in read(w/'pack.json').items():
    saved=read(w/'runs'/(task+'v38.json'))
    logs=iter(saved['logs'])
    def call(messages):
        log=next(logs)
        assert log['messages']==messages
        return log['raw']
    result=ev.study(payload,docs,prompt,lambda p:[d for d in pool[len(docs):] if d['product']==p],call)
    assert next(logs,None) is None and not result['issues']
    final=result['answer']
    assert final['next']==saved['base']['next']
    assert final['counts']==saved['answer']['counts'] and final['delta']==saved['answer']['delta']
    assert final['refs']==saved['answer']['refs']
    print(task,'base' if final==result['base'] else 'bounded update',final['finding'][:68])
