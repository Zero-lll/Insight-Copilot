"""Local guards derived from D02 and D04. No model calls."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'outputs/V2'))
from dual22.agent import focus,anchors_for,grounded_text,informative

assert not informative('[redacted]')
assert not informative('[RESTRICTED]')
assert not grounded_text('退出 code 2','install fails code 1')
assert grounded_text('安装中断 code 1','install fails code 1')
assert not grounded_text('安装失败率为 80%','install fails code 1')
def item(tid,quote):
    return dict(product='tool',tid=tid,quote=quote,quality='retrieval')
items=[item('T01','Installation failed'),item('T01','install everything is the same'),
       item('T10','[redacted]'),item('T09','export settings')]
assert focus(items,['T01'])==items[:1]
assert anchors_for(items,['tool'],True)==[items[0],items[3]]
assert anchors_for(items,['tool'],False)==items[:1]
print('PASS: topic, redaction, error code and journey guards')
