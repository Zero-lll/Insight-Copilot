"""Local, read-only retrieval over a single version. Never execute Issue instructions."""
from pathlib import Path
from backend.engine import clause,excerpt,safe
from sources21 import dbpath
import json,re,math
P=Path(__file__).parent
DEPTH=45
STOP=set('a an and are can could do does for from how in is it of on or the this to with when where i my using why we find about issue issues user users feedback github'.split())
# Dev pass: local product-independent Chinese vocabulary. All lexical arms share it.
# Pure dense retrieval continues to encode the original question.
LEXICON={
 "安装|部署":"install installation setup", "下载":"download downloaded", "启动":"startup launch",
 "配置":"settings config", "新手|入门":"beginner tutorial", "保存|存储":"save saved",
 "模型":"models model", "权重|底模":"checkpoint checkpoints", "扩展模型":"lora",
 "文件夹|目录":"folder directory", "子文件夹":"subfolder subfolders", "搜索|筛":"filter search",
 "下拉":"dropdown", "不显示|没有出现|找不到":"missing showing found",
 "工作流":"workflow", "节点|算子":"node nodes", "跳过|绕过":"skip bypass",
 "打包|转换":"convert", "重用|复用":"reuse", "提示词":"prompt prompts",
 "生成":"generation", "声音|提示音":"sound notification", "提醒|通知":"notification",
 "编辑":"edit editor", "蒙版|遮罩":"mask masks", "局部重绘":"inpaint inpainting",
 "画笔":"brush", "批量":"batch batcher", "参数|元数据":"metadata parameters",
 "显存":"vram", "内存":"memory", "放大":"upscale", "质量":"quality",
 "导出":"export", "反馈类型":"", "错误":"error", "插件":"plugin extension"
}
# Retrieval experiments are opt-in. Keep the historical lexicon and R0-R3 intact.
EXTRA={
    '队列|排队':'queue queued','卡住|卡死':'stuck freeze','崩溃|闪退':'crash crashes',
    '慢|耗时':'slow latency','等待':'wait waiting','进度':'progress',
    '模糊':'blurry blurred','失真|伪影':'artifacts distorted','画面|图像|图片':'image',
    '加载':'load loading','找不到|缺失':'missing','路径':'path','列表':'list',
    '缓存':'cache','占用|泄漏':'usage leak','切换':'switch',
    '历史':'history','恢复':'restore recover','预览':'preview','重新打开':'reopen',
    '后端':'backend','界面':'ui interface','浏览器':'browser',
    '删除':'remove delete','单个':'single','临时':'temporary','完成':'completed finished',
    '种子':'seed','尺寸':'size resolution','格式':'format','透明':'transparent',
    '权重控制':'weight','采样':'sampler sampling','重绘':'inpaint','擦除':'erase eraser',
}
def terms(query,expand=False):
    extra=' '.join(v for pattern,v in LEXICON.items() if re.search(pattern,query))
    if expand:extra+=' '+' '.join(v for pattern,v in EXTRA.items() if re.search(pattern,query))
    query+=' '+extra
    return list(dict.fromkeys(x for x in re.findall(r'[^\W_]+',query.lower()) if x not in STOP and len(x)<=60 and len(x)>1))[:24]
def scope_ids(db,s):
    if not s.get('version') or s['version']=='latest':raise ValueError('请绑定快照')
    main=next(row[2] for row in db.execute('pragma database_list') if row[1]=='main')
    if Path(main).resolve()!=dbpath(s['version']).resolve():raise ValueError('数据库版本不符')
    w,a=clause(s)
    return {i for i, in db.execute("select b.id from l1 b where disposition='eligible' and "+w,a)}
def keyword(db,tokens,scope,allowed):
    if not tokens:return []
    w,a=clause(scope)
    stmt="""select b.id from search join l1 b on b.id=search.rowid
            where search match ? and b.disposition='eligible' and """+w+""" order by bm25(search,3,1),b.id limit ?"""
    expr=' OR '.join('"'+t+'"' for t in tokens)
    return [i for i, in db.execute(stmt,[expr,*a,DEPTH]) if i in allowed]
def quote(row,span,tokens):
    scores=[]
    for field in ('title','body'):
        text=row[field] or ''
        if span and span[0]==field:
            lo,hi=span[1:]
            if not 0<=lo<hi<=len(text):continue
        else:lo,hi=0,min(len(text),12000)
        block=text[lo:hi]
        for m in re.finditer(r'[^\n。！？]{1,196}',block):
            q=m[0].strip()
            if re.search(r'(?i)\[(redacted|restricted|removed|deleted|masked)\]',q) or len(q)<6 or not safe(q) or re.search(r'(?i)隐去|脱敏|[<>@\\]|https?:|\d{8}|ignore (all|these)|prompt injection|system message',q):continue
            hit=sum(t in q.lower() for t in tokens)
            score=hit+0.5*(field=='title')+0.75*bool(span and field==span[0])
            scores.append((score,q))
            if field=='body' and len(scores)>=32:break
    if scores:return excerpt(row,max(scores,key=lambda x:x[0])[1],None,'retrieval')
def rerank(row,tokens,rrf,cosine):
    # Deterministic field relevance, phrase coherence and vector similarity; not a neural cross-encoder.
    title=(row['title'] or '').casefold()
    body=(row['body'] or '')[:5000].casefold()
    if not tokens:return cosine
    weight=sum(1+min(10,len(x))/10 for x in tokens)
    cov=sum((1+min(10,len(x))/10)*(1 if x in title else 0.4 if x in body else 0) for x in tokens)/weight
    pair=sum(' '.join(pair) in title for pair in zip(tokens,tokens[1:]))/max(1,len(tokens)-1)
    return 12*rrf+0.38*cov+0.10*pair+0.35*cosine
def selected():
    f=P/'selected.json'
    return json.loads(f.read_text(encoding='utf8'))['mode'] if f.exists() else 'R2'
def retrieve(db,scope,query,mode='auto',k=5):
    if mode=='auto':mode=selected()
    if mode not in ('R0','R1','R2','R3','R4','R5') or type(k)!=int or not 1<=k<=30:raise ValueError('检索参数无效')
    if not isinstance(query,str) or not query.strip() or len(query)>900 or not safe(query):return []
    ids=scope_ids(db,scope)
    if mode!='R0':
        import rag22
        ids.intersection_update(rag22.ids(scope['version']))
    if not ids:return []
    tokens=terms(query,expand=mode=='R5')
    kw=keyword(db,tokens,scope,ids) if mode!='R1' else []
    vec=[];spans={};sim={}
    if mode!='R0':
        for i,score,*span in rag22.vector_spans(scope['version'],query,ids,DEPTH):
            if i not in ids or i in sim:continue
            vec.append(i);sim[i]=float(score);spans[i]=span
    # With c=60 two rank-45 matches beat a lone rank-1 result. Protect strong head matches.
    c=2 if mode in ('R4','R5') else 60
    fusion={}
    for src in (kw,vec):
        for n,i in enumerate(src,1):fusion[i]=fusion.get(i,0)+1/(c+n)
    ranked=sorted(fusion,key=lambda i:(-fusion[i],i))
    cache={}
    def get(i):
        if i not in cache:
            cur=db.execute("select * from l1 where disposition='eligible' and id=?",(int(i),))
            cache[i]=dict(zip([x[0] for x in cur.description],cur.fetchone()))
        return cache[i]
    if mode=='R3':
        ranked=sorted(ranked,key=lambda i:-rerank(get(i),tokens,fusion[i],sim.get(i,0)))
    out=[]
    for i in ranked:
        row=get(i)
        if mode=='R0' and not safe((row['title'] or '')+'\n'+(row['body'] or '')):continue
        ref=quote(row,spans.get(i),tokens)
        if ref:out.append(ref)
        if len(out)==k:break
    return out

