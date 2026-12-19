import json,sys,hashlib,os
from pathlib import Path
here=Path(__file__).resolve().parent
protocol=here/'protocol.json'
def read(p):return json.loads(p.read_text('utf8'))
def packets(w):
    spec=read(protocol)
    arms={k:read(w/(k+'.json')) for k in spec['versions']}
    for i,(id,a,z,ps,kind,q,claim,*sub) in enumerate(spec['tasks']):
        old,new=[x[id] for x in arms.values()]
        assert old['primary']==new['primary'] and old['truth']==new['truth']
        groups=[[d for d in old['refs'] if d['product']==p and d in new['refs']] for p in ps]
        docs=[g[n] for n in range(8) for g in groups if n<len(g)][:4]
        for key in (['old','new'] if i in (0,3,4,7) else ['new','old']):
            row=arms[key][id]
            payload=dict(问题=q,类别='竞品' if sub else '期间',产品顺序=ps,时间=[a,z],待核主张=claim,
                明细列='产品 子主题 命中 可检索' if sub else '月份 命中 可检索',明细=row['primary'],
                文档=[[j,d['product'],list(enumerate(d['lines'],1))] for j,d in enumerate(docs,1)])
            if row['extra']:
                payload['辅助列']='子主题 产品 命中 可检索 率% 首减本款百分点' if sub else '产品 期间 命中 可检索 率% 后减前百分点'
                payload['辅助']=row['extra']
            msgs=[dict(role='system',content=spec['prompt']),dict(role='user',content=json.dumps(payload,ensure_ascii=False))]
            yield id,key,msgs,docs,old['truth']
if __name__=='__main__':
    for i,k,m,d,t in packets(Path(sys.argv[1])):
        if k=='old':
            print(i)
            for j,x in enumerate(d,1):
                print(j,x['product'],x['lines'])
