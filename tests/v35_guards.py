
"""Offline validation only. No model or network."""
from pathlib import Path
import json,sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from v3.semantic35 import parse
docs=[{'lines':['x']},{'lines':['x','y']}]
def check(rows,nxt=None):
    return parse(json.dumps(dict(rows=rows,next=nxt)),docs,['p'],['x'])
assert check([[1,2,'S'],[2,2,'C']])[0]==[(0,'?'),(2,'C')]
assert check([[1,1,'S'],[1,1,'C']])[0][0]==(0,'?')
assert check([[1,1,'wrong']])[0][0]==(0,'?')
assert check([], [2,1,'样本不足'])[1]==[]
assert check([], [1,1,'样本不足'])[1]==[1,1,'样本不足']
assert check([], [1,1,'run'])[1]==[]
print('6 checks passed')

