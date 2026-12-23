"""Shadow candidate policy. Never expands product, time, model or disclosure limits."""
def supplement(db,base,kind,query,initial,retrieve,sem):
    s=base['scope']
    ps=s['products']
    groups={p:[] for p in ps}
    seen=set()
    for doc in initial:
        if doc['url'] not in seen:
            groups[doc['product']].append(doc)
            seen.add(doc['url'])
    missing=[p for p in ps if not groups[p]]
    if not missing:return initial,0
    repos=dict(zip(ps,s['sources'],strict=True))
    scope=dict(s,products=missing,sources=[repos[p] for p in missing])
    for h in retrieve(db,scope,query,mode='R2',k=24):
        p,url=h['product'],h['url']
        if p not in missing or url in seen:continue
        number=url.rsplit('/',1)[-1]
        if not number.isdigit() or url!=f'https://github.com/{repos[p]}/issues/{number}':continue
        doc=sem.fetch(db,s,kind,p,url,int(number))
        if not doc:continue
        seen.add(url)
        groups[p].append(doc)
    ranked=[g[i] for i in range(8) for g in groups.values() if i<len(g)]
    return ranked[:8],1
