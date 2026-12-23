"""Check eligibility losses in the missing product. Output counts only."""
from pathlib import Path
import sys, json, hashlib
from collections import Counter
from audit import HERE,check,read,sha

def trace(bundle,row,kind):
    sys.path.insert(0,str(bundle))
    import service,web35,semantic_reader as reader
    from v3 import semantic35 as sem
    web35.boot()
    engine=web35.engine
    check(sha(engine.path)==read(HERE/'protocol.json')['snapshot'])
    with engine.read() as db:
        for p,n in zip(row['products'],row['live47']):
            if n:continue
            stats=Counter()
            scope={'products':[p],'sources':[engine.repos[p]],'from':row['period'][0],'to':row['period'][1]}
            for u,num,t,b in db.execute("""select url,number,title,body from l1 where disposition='eligible'
                and product=? and substr(created_at,1,10) between ? and ?""",(p,*row['period'])):
                stats['eligible']+=1
                if any(a.search((t or '')+' '+(b or '')) for _,a,_ in reader.MATCH[kind]):stats['raw_term']+=1
                if reader.snippets(kind,t,b):stats['screened_match']+=1
                if sem.pieces(kind,t,b):stats['piece']+=1
                if sem.fetch(db,scope,kind,p,u,num):stats['ready']+=1
            check([stats['eligible'],stats['ready']]==row['eligible_docs'][p])
            print(p,kind,{k:stats[k] for k in ('eligible','raw_term','screened_match','piece','ready')})
if __name__=='__main__':
    for row in read(HERE/'english25.json')['rows']:
        if row.get('eligible_docs'):
            theme=list(read(HERE/'protocol.json')['queries'])[int(row['id'].split('Q')[1])-1]
            trace(Path(sys.argv[1]).resolve(),row,theme)
