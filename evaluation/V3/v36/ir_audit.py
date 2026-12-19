"""Audit immutable ranked lists without rerunning retrieval. Use a separate offline venv."""
import hashlib,json,sys
from collections import defaultdict
from pathlib import Path
import ir_measures as ir
from jsonschema import Draft202012Validator

schema = Draft202012Validator({
    'type':'object', 'required':['mode','task','ids','refs','error','hit','rr','precision','recall'],
    'properties':{
        'mode':{'enum':['R0','R1','R2','R3']},'task':{'type':'string','minLength':1},
        'ids':{'type':'array','maxItems':5,'uniqueItems':True,'items':{'type':'integer'}},
        'refs':{'type':'array','minItems':1,'uniqueItems':True,'items':{'type':'integer'}},
        'error':{'type':'null'},
        **{k:{'type':'number','minimum':0,'maximum':1} for k in ['hit','rr','precision','recall']}
    }})

def audit(path):
    metrics={'hit':ir.Success@5,'rr':ir.RR@5,'precision':ir.P@5,'recall':ir.R@5,'ndcg':ir.nDCG@5}
    truth={}
    runs=defaultdict(dict)
    for line in path.read_text('utf8').splitlines():
        row=json.loads(line)
        schema.validate(row)
        task,mode=row['task'],row['mode']
        labels={str(i):1 for i in row['refs']}
        if task in runs[mode] or truth.setdefault(task,labels)!=labels:
            raise ValueError('Duplicate or conflicting reference')
        runs[mode][task]=row
    if len(truth)!=20 or len(runs)!=4:raise ValueError('Incomplete holdout')
    out={'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'ir_measures':ir.__version__,'arms':{}}
    for mode,rows in runs.items():
        if rows.keys()!=truth.keys():raise ValueError('Inconsistent scope')
        ranking={task:{str(i):5-n for n,i in enumerate(row['ids'])} for task,row in rows.items()}
        values=list(metrics.values())
        raw={(x.query_id,x.measure):x.value for x in ir.iter_calc(values,truth,ranking)}
        mismatch=[]
        for name,metric in metrics.items():
            for task,row in rows.items():
                if name!='ndcg' and abs(raw[task,metric]-row[name])>1e-6:
                    mismatch.append([task,name])
        out['arms'][mode]=dict(n=len(rows),mismatch=mismatch,**{
            k:round(sum(raw[t,m] for t in rows)/len(rows),6) for k,m in metrics.items()})
    return out

if __name__=='__main__':
    result=audit(Path(sys.argv[1]))
    print(result)
    with Path(sys.argv[2]).open('x',encoding='utf8') as f:json.dump(result,f,indent=2)
    if any(v['mismatch'] for v in result['arms'].values()):sys.exit(1)
