"""Read-only rollups. Never export bodies, prompts, source links or model text."""
import sys,json,hashlib,platform,datetime,collections
from pathlib import Path
V=Path(__file__).resolve().parents[1]
ROOT=V.parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/'cloud'),str(ROOT/'outputs/V2')]
from v3 import guard41

def read(p):return json.loads(Path(p).read_text('utf-8-sig'))
def manifest():
    raw=(V/'datasets/tasks.json').read_bytes().replace(b'\r\n',b'\n')
    digest=hashlib.sha256(raw).hexdigest()
    assert digest==read(V/'protocols/freeze.json')['sha256']
    tasks=json.loads(raw)
    assert len(set(x['id'] for x in tasks))==len(tasks)==120
    def overlap(key):
        groups=collections.defaultdict(set)
        for r in tasks:groups[r[key]].add(r['split'])
        return sum(len(x)>1 for x in groups.values())
    return dict(sha256=digest,split=collections.Counter(t['split'] for t in tasks),
                family_overlap=overlap('family'),exact_query_overlap=overlap('query'),
                holdout_inference=0,metadata_only=True)
def archive():
    out={'date':datetime.date.today().isoformat(),'python':platform.python_version(),'platform':sys.platform,'tasks':manifest()}
    for k in (36,38):
        obj=read(V/f'hy{k}/result.json')
        fields=['analysis','conclusion'] if k==36 else ['numeric','quality']
        out[str(k)]={}
        for arm,summary in obj['summary'].items():
            rows=[x for x in obj['rows'] if x['arm']==arm]
            assert len(rows)==len(set(x['id'] for x in rows))==8
            counts={key:sum(int(x[key]) for x in rows) for key in fields+['evidence','passed']}
            assert all(counts[k]==summary[k] for k in counts)
            assert all(bool(x['passed'])==all(x[key] for key in fields+['evidence']+(['complete'] if k==38 else [])) for x in rows)
            out[str(k)][arm]=dict(counts,n=len(rows),failed=len(rows)-counts['passed'],skipped=0,
                empty_success=[x['id'] for x in rows if x['evidence'] and not x['cited'] and not x['known']])
    assert set(out['36']['new']['empty_success'])=={'C1','P2'}
    return out

def replay(private,bundle=None):
    engine=None
    if bundle:
        sys.path.insert(0,str(bundle.resolve()))
        import service
        service.init()
        from v3.research import Research
        engine=Research()
        assert hashlib.sha256(engine.path.read_bytes()).hexdigest()==read(V/'hy38/protocol.json')['snapshot']
    pack=read(private/'pack.json')
    rows={}
    labels=read(V/'hy38/reference.json')
    for task,(payload,docs,kind,terms,pool) in pack.items():
        x=read(private/'runs'/(task+'v38.json'))
        logs=iter(x['logs'])
        def chat(messages):
            log=next(logs)
            # Compare excerpts actually supplied, including order and line numbers.
            assert json.loads(log['messages'][1]['content'])['文档']==json.loads(messages[1]['content'])['文档']
            return log['raw']
        def lookup(p):return [d for d in pool[len(docs):] if d['product']==p]
        if engine:
            ps=payload['产品顺序']
            report=dict(q=payload['问题'],scope={'products':ps,'sources':[engine.repos[p] for p in ps],
                'from':payload['时间'][0],'to':payload['时间'][1]})
            r=engine.verify_claim(report,payload,docs,'',kind,terms,chat)
        else:r=guard41.study(payload,docs,'',lookup,chat)
        assert next(logs,None) is None
        assert r['answer']['counts']==x['answer']['counts'] and r['answer']['delta']==x['answer']['delta']
        assert not r['sources'] and r['fallback']
        assert r['answer']['finding'] not in [x['answer']['finding'],x['base']['finding']]
        # With no direct citations a correct empty result requires zero eligible gold sources.
        active=len(docs)+r['supplement']
        known=[int(n) for n in labels[task] if int(n)<=active]
        rows[task]=dict(known=len(known),strict_empty=not known,text_changed=x['base']['finding']!=x['answer']['finding'],
                        refs_changed=x['base']['refs']!=x['answer']['refs'],
                        validation_changed=x['base']['next']!=x['answer']['next'],
                        fallback=r['fallback'],proposed=len(r['pending']),direct=len(r['sources']),
                        counts_preserved=True,quality='未验证')
    assert sorted(rows)==[f'T{i}' for i in range(1,9)]
    return dict(version='HY38 frozen responses / guard41',sql_checked=bool(engine),rows=rows,skipped=0,requests=0,refusals=0,
                strict_empty=sum(r['strict_empty'] for r in rows.values()),
                fallback=sum(r['fallback'] for r in rows.values()),passed=0,not_passed=len(rows))
if __name__=='__main__':
    result=archive()
    if len(sys.argv)>1:result['replay']=replay(*map(Path,sys.argv[1:]))
    print(json.dumps(result,ensure_ascii=False,indent=2))
