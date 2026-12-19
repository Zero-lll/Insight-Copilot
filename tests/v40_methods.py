"""Synthetic contract checks only, never used for business results."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from v3.methods40 import method
def build(title,rows):
    return method(dict(review39=dict(products=['x']),tables=[(title,[],rows)]))['facts'][0]
change=[['x','2025-02-28','2025-02-28',1,10],['x','2025-03-01','2025-03-01',4,20]]
assert '+10.00' in build('更新前后',change)
change[1][-1]=0
assert '缺少' in build('更新前后',change)
change[1][2]='2025-03-02'
try:build('更新前后',change)
except ValueError:pass
else:raise AssertionError()
m=[['x','2025-0'+str(i),1 if i<4 else 5,12,None,'完整月'] for i in range(1,5)]
assert '2025-04' in build('月度明细',m)
m[-1][-1]='部分月'
assert '不足' in build('月度明细',m)
m[-1][-1]='完整月';m[-1][3]=120
assert '未触发' in build('月度明细',m)
print('6 window, denominator and anomaly assertions passed')
