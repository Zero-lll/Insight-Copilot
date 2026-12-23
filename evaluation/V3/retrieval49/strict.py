"""Experimental strict phrase match. Kept out of the deployed retriever."""
import re
from retrieval22 import scope_ids,terms,DEPTH,quote,clause,excerpt,safe
def keyword(db,tokens,scope,allowed,literal=None):
    if not tokens:return []
    w,a=clause(scope)
    if literal:
        w+=" and (instr(lower(b.title),lower(?))>0 or instr(lower(b.body),lower(?))>0)"
        a=[*a,literal,literal]
    stmt="""select b.id from search join l1 b on b.id=search.rowid
            where search match ? and b.disposition='eligible' and """+w+""" order by bm25(search,3,1),b.id limit ?"""
    expr=' OR '.join('"'+t+'"' for t in tokens)
    return [i for i, in db.execute(stmt,[expr,*a,DEPTH]) if i in allowed]
def literal_term(query):
    # Only explicit requests to locate a single phrase. Normal free text remains semantic.
    m=re.fullmatch(r'\s*(?:请)?(?:查找|搜索|查|找)?原文(?:包含|含有)\s*(?:「([^」]+)」|“([^”]+)”|"([^"]+)")(?:的)?(?:反馈|帖子|主帖|案例)?[。？?]?\s*',query)
    if not m:return None
    value=next(x for x in m.groups() if x).strip()
    if not re.fullmatch(r'[a-zA-Z0-9一-龥][a-zA-Z0-9一-龥 ._+#:-]{1,63}',value) or not safe(value):
        raise ValueError('请使用单个安全的短语')
    return value

def retrieve(db,scope,query,k=5):
    if type(k)!=int or not 1<=k<=30:raise ValueError('invalid k')
    if not isinstance(query,str) or not query.strip() or len(query)>900 or not safe(query):return []
    literal=literal_term(query)
    if not literal:raise ValueError('需要明确指定原文短语')
    ids=scope_ids(db,scope)
    if literal:
        # Apply the exact predicate before top-k, including punctuation such as torch.cuda.
        w,a=clause(scope)
        ids.intersection_update(i for i, in db.execute(
            "select b.id from l1 b where b.disposition='eligible' and "+w+
            " and (instr(lower(b.title),lower(?))>0 or instr(lower(b.body),lower(?))>0)",[*a,literal,literal]))
        query=literal
    import rag22
    ids.intersection_update(rag22.ids(scope['version']))
    if not ids:return []
    tokens=terms(query)
    kw=keyword(db,tokens,scope,ids,literal)
    spans={}
    for i,score,*span in rag22.vector_spans(scope['version'],query,ids,DEPTH):
        if i in ids:spans.setdefault(i,span)
    fusion={}
    for src in (kw,spans):
        for n,i in enumerate(src,1):fusion[i]=fusion.get(i,0)+1/(2+n)
    ranked=sorted(fusion,key=lambda i:(-fusion[i],i))
    out=[]
    for i in ranked:
        cur=db.execute("select * from l1 where disposition='eligible' and id=?",(int(i),))
        row=dict(zip([x[0] for x in cur.description],cur.fetchone()))
        ref=quote(row,spans.get(i),tokens)
        if literal and ref and literal.lower() not in ref['quote'].lower():
            # Verify a safe excerpt around the actual match rather than an unrelated title.
            ref=None
            for field in ('title','body'):
                text=row[field] or ''
                pos=text.lower().find(literal.lower())
                if pos<0:continue
                lo=text.rfind('\n',0,pos)+1
                hi=text.find('\n',pos)
                line=text[lo:hi if hi!=-1 else len(text)]
                if len(line)>900 or not safe(line):continue
                start=max(0,pos-lo-60)
                part=line[start:start+190].strip()
                if literal.lower() not in part.lower() or len(part)<6:continue
                if re.search(r'(?i)redacted|restricted|removed|deleted|masked|隐去|脱敏|[<>@\\]|https?:|\d{8}|ignore (all|these)|prompt injection|system message',line):continue
                ref=excerpt(row,part,None,'retrieval')
                if ref:break
        if ref:out.append(ref)
        if len(out)==k:break
    return out
