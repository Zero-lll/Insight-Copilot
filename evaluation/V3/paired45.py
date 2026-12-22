"""Local-only paired evaluation of a sealed deployment package. No source text in results."""
from pathlib import Path
import json,sys,time,hashlib,argparse,os,getpass
from collections import Counter
from unittest.mock import patch
proto=Path(__file__).with_name('protocol45.json')
spec=json.loads(proto.read_text('utf-8-sig'))
def digest(x):return hashlib.sha256(json.dumps(x,ensure_ascii=False,sort_keys=True).encode()).hexdigest()

def evaluate(web,base,kind,chat,model,live):
    from v3 import semantic35 as sem,evidence_report as rep
    seen=set()
    def bounded(messages,counts):
        if len(seen)>=2 or digest(messages) in seen:raise RuntimeError('cap')
        seen.add(digest(messages))
        return chat(messages,counts)
    with web.engine.read() as db:
        first=sem.initial(db,base,kind)
        out=dict(model=model,kind=kind,first_count=len(first),first_hash=digest(first),
                 counts=[row[:4] for row in base['audit']['rows']])
        if not live:return out
        study=sem.study(db,base,kind,'核对'+kind+'障碍的支持证据及反例',web.CLAIMS[kind],bounded)
        report=rep.apply(db,base,kind,study)
        refs=report['ev']
        records=[]
        for step,log in enumerate(study['log']):
            for i,d in enumerate(log['docs']):
                line,label=log['rows'][i] if i<len(log['rows']) else (0,'?')
                records.append([step,digest(d['url']),d['product'],line,label])
        checks=[]
        a=report['audit']
        checks.append(report['scope']==base['scope'] and [r[:4] for r in a['rows']]==out['counts'])
        checks.append(bool(a['metrics']['有效判读']) and not a['metrics']['未判'] and not any(
            'error' in x or 'retrieval_error' in x for x in study['log']))
        support=[r for r in records if r[-1] in ('S','C')]
        checks.append(bool(refs) and len(refs)==len(support) and all(
            e['product']==p and digest(e['url'])==uid and sem.DIRECTIONS[l]==e['label'] and
            e['quote']==sem.fetch(db,report['scope'],kind,p,e['url'],e['number'])['lines'][line-1]
            for e,(_,uid,p,line,l) in zip(refs,support)))
        def matches(p):
            c=Counter(x[-1] for x in support if x[2]==p)
            s=f"{p} 有 {c['S']} 条支持、{c['C']} 条反例" if c else p+' 缺少直接证据'
            return s in report['summary']
        checks.append(all(matches(p) for p in report['scope']['products']))
        weak=[p for p in report['scope']['products'] if sum(x[2]==p for x in support)<2]
        checks.append(bool(report['test']) and '不作产品排名' in report['limits'] and
                      (not weak or a['grade']=='证据不足' and all(any(t=='优先补证' and p in v for t,v,_ in report['parts']) for p in weak)))
        out.update(checks=checks,passed=all(checks),records=records,summary=report['summary'],
                   test=report['test'],metrics=a['metrics'],tokens=study['tokens'],ms=study['ms'],
                   supplement=study['log'][0]['next'],local_gap=study['log'][0].get('local_gap',False),
                   extra_refs=sum(bool(r[0]) for r in support),
                   errors=[x.get('error') or x.get('retrieval_error') for x in study['log'] if x.get('error') or x.get('retrieval_error')])
        return out

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('package',type=Path)
    parser.add_argument('out',type=Path)
    parser.add_argument('--live',action='store_true')
    parser.add_argument('--config',type=Path)
    args=parser.parse_args()
    args.out.mkdir(exist_ok=False)
    sys.path.insert(0,str(args.package.resolve()))
    import service,web35 as web
    web.boot()
    if args.live:
        assert os.environ.get('IC_ENV') and args.config
        key=next(v.split('=',1)[1].strip().strip('"') for v in args.config.read_text('utf-8-sig').splitlines() if v.startswith('CLOSEAI_API_KEY='))
        print('EVAL_READY',flush=True)
        os.environ['IC_PUBLIC_API_KEY']=getpass.getpass('Temporary credential: ')
    results=[]
    for i,(qid,kind,products,start,end,question) in enumerate(spec['tasks']):
        req={'products':products,'from':start,'to':end,'question':question}
        base=web.engine.run(req,'live')
        assert web.topics.topic(question)==kind and base.get('profile') and set(base['scope']['products'])==set(products)
        for model in (spec['arms'][::(-1 if i%2 else 1)] if args.live else ['preflight']):
            chat=None if not args.live else web.hy.chat if model==spec['arms'][0] else web.Transport(key)
            try:result=evaluate(web,base,kind,chat,model,args.live)
            except Exception as exc:result=dict(model=model,passed=False,errors=[type(exc).__name__])
            result.update(qid=qid,protocol=digest(spec))
            print(qid,model,result.get('first_count'),result.get('checks'),result.get('errors'),flush=True)
            results.append(result)
            (args.out/'runs.json').write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding='utf8')
            if sum(bool(x.get('errors')) for x in results)>=2:raise SystemExit('two errors, paused')
        if args.live:assert results[-1].get('first_hash')==results[-2].get('first_hash')
if __name__=='__main__':main()
