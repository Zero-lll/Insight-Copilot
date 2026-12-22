"""Offline blind pool. Inputs and annotation sheets stay outside the repository."""
from pathlib import Path
import csv,json,sys,math,statistics,random,datetime,hashlib
from archive import read,V,ROOT,manifest

ARMS=('literal','R0','R1','R2','R3')
FIELDS='id question url relevance support omission error annotator version'.split()
def require(condition,reason):
    if not condition:raise ValueError(reason)

def load(path):
    tasks=read(V/'datasets/tasks.json')
    groups={};config=None
    with (path/'raw.jsonl').open(encoding='utf-8-sig') as f:
        for line in f:
            x=json.loads(line)
            if x['arm'] in ('B','C','D'):continue
            config=config or x['config']
            require(x['config']==config and x['arm'] in ARMS,'incompatible arm or snapshot')
            q=x['id']; group=groups.setdefault(q,{})
            require(x['arm'] not in group and x['task']['id']==q and 0<=x['ms']<math.inf,'duplicate or invalid time')
            urls=x['urls']
            require(len(set(urls))==len(urls)<=5 and all(u.startswith('https://github.com/') for u in urls),'invalid rank')
            group[x['arm']]=x
    require(config and config['split'] in ('dev','validation') and config['protocol']==manifest()['sha256'],'protocol')
    frozen=read(V/'v41'/('dev3.json' if config['split']=='dev' else 'val.json'))
    require(config==frozen['config'] and hashlib.sha256((path/'raw.jsonl').read_bytes()).hexdigest()==frozen['sha256'],'not archived pool')
    exp={x['id']:x for x in tasks if 'R2' in x['tools'] and x['split']==config['split']}
    require(groups.keys()==exp.keys(),'missing query')
    keys={}
    for q,group in groups.items():
        require(set(group)==set(ARMS) and all(x['task']==exp[q] for x in group.values()),'missing arm or altered request')
        for x in group.values():
            for u in x['urls']:keys[q,u]=exp[q]['request']['question']
    sheet(path/'blind.csv',keys,False)
    return config,groups,keys

def sheet(file,keys,graded=True):
    rows={}
    with Path(file).open(encoding='utf-8-sig',newline='') as f:
        r=csv.DictReader(f)
        require(r.fieldnames==FIELDS,'columns')
        for row in r:
            k=row['id'],row['url']
            require(k in keys and keys[k]==row['question'] and k not in rows and None not in row and None not in row.values(),'unknown, malformed or duplicate')
            if graded:
                require(row['relevance'] in ('0','1','2') and row['annotator'].strip() and row['version'].strip(),'pending or invalid grade')
            rows[k]=row
    require(rows.keys()==keys.keys(),'incomplete pool')
    if graded:require(len({(x['annotator'].strip(),x['version'].strip()) for x in rows.values()})==1,'mixed reviewers')
    return rows

def write(file,rows):
    require(ROOT not in Path(file).resolve().parents,'private output only')
    with open(file,'x',encoding='utf-8-sig',newline='') as f:
        writer=csv.DictWriter(f,FIELDS);writer.writeheader();writer.writerows(rows)
def export(keys,file):
    pairs=list(keys);random.Random(4101).shuffle(pairs)
    write(file,[dict(id=q,url=u,question=keys[q,u]) for q,u in pairs])
def merge(keys,a,b,out,third=None):
    aa,bb=sheet(a,keys),sheet(b,keys)
    conflicts={k:keys[k] for k in keys if aa[k]['relevance']!=bb[k]['relevance']}
    reviewers=[next(iter(t.values()))['annotator'].strip() for t in [aa,bb]]
    require(len(set(reviewers))==2,'same reviewer')
    if conflicts and not third:
        export(conflicts,str(out)+'.pending.csv')
        raise ValueError(f'{len(conflicts)} conflicts require independent adjudication')
    cc=sheet(third,conflicts) if conflicts else {}
    require(not any(x['annotator'].strip() in reviewers for x in cc.values()),'adjudicator')
    # Only relevance is adjudicated. Do not carry the first rater’s support/omission labels.
    write(out,[dict(id=k[0],url=k[1],question=keys[k],relevance=cc.get(k,aa[k])['relevance'],
                    annotator='adjudicated',version='pool41') for k in keys])
def score(groups,grades=None):
    result={}
    for arm in ARMS:
        times=sorted(g[arm]['ms'] for g in groups.values())
        n=len(times)
        obj=result[arm]=dict(n=n,mean_ms=round(statistics.mean(times),3),p95_ms=times[math.ceil(.95*n)-1],
                            returned=sum(bool(g[arm]['urls']) for g in groups.values()),quality=None)
        if grades is None:continue
        metrics={k:[] for k in ('hit5','precision5','recall_pool5','mrr5','ndcg5','false_alarm')}
        partial=empty=0
        def dcg(g):return sum((2**v-1)/math.log2(i+2) for i,v in enumerate(g[:5]))
        for q,g in groups.items():
            pool={url:int(r['relevance']) for (i,url),r in grades.items() if i==q}
            ranks=[pool[u] for u in g[arm]['urls']]
            count=list(pool.values()).count(2)
            if not pool:empty+=1;continue
            if max(pool.values())==0:
                metrics['false_alarm'].append(int(bool(ranks)));continue
            metrics['ndcg5'].append(dcg(ranks)/dcg(sorted(pool.values(),reverse=True)))
            if not count:partial+=1;continue
            hit=ranks.count(2)
            metrics['hit5'].append(int(hit>0))
            metrics['precision5'].append(hit/5)
            metrics['recall_pool5'].append(hit/count)
            metrics['mrr5'].append(1/(ranks.index(2)+1) if hit else 0)
        obj.update(partial_only=partial,empty_pool=empty,quality={k:dict(n=len(v),sum=sum(v),mean=statistics.mean(v) if v else None) for k,v in metrics.items()})
    return result
if __name__=='__main__':
    cmd,d,*args=sys.argv[1:]
    path=Path(d)
    config,groups,keys=load(path)
    if cmd=='export':export(keys,*args)
    elif cmd=='merge':merge(keys,*args)
    else:
        require(cmd in ('audit','score'),'command')
        grades=sheet(args[0],keys) if cmd=='score' else None
        print(json.dumps(dict(date=str(datetime.date.today()),python=sys.version.split()[0],config=config,
            sha256=hashlib.sha256((path/'raw.jsonl').read_bytes()).hexdigest(),k=5,pairs=len(keys),
            pending=sum(not x['relevance'] for x in sheet(path/'blind.csv',keys,False).values()) if grades is None else 0,
            failed=0,skipped=0,arms=score(groups,grades)),indent=2,ensure_ascii=False))
