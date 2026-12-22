"""Read-only research using a sealed v2 corpus. Private text never reaches the response."""
import json,hashlib,contextlib,sqlite3,re,threading,uuid,functools
from pathlib import Path
from backend.scope import Stop,safe,CUES
import sources21
from dual22 import agent

BASE=Path(__file__).resolve().parent/'outputs/V2'
REVIEWED='70b1dbd2c5409a23bffa7793852ceac88fe61ce986cf52fe213189d02b7d6e98'
def init():
    import rag22
    global notes,topics
    if sources21.versions()!=['v2'] or rag22.digest(sources21.dbpath('v2'))!=REVIEWED:raise RuntimeError('Snapshot integrity')
    if len(rag22.ids('v2'))!=24395:raise RuntimeError('Index mismatch')
    rag22.model()
    data=json.loads((BASE/'sources21/starter.json').read_text(encoding='utf8'))
    notes={x['id']:x for x in data['notes']}
    topics={x['id']:x['name'] for x in data['topics']}

@functools.lru_cache(maxsize=48)
def totals(products,lo,hi):
    with contextlib.closing(sources21.read(sources21.dbpath('v2'))) as db:
        cond='product in ('+','.join('?' for p in products)+')'
        args=[*products,lo,hi]
        groups=db.execute('select product,substr(day,1,4),sum(n) from totals where '+cond+' and day between ? and ? group by 1,2',args).fetchall()
        pool=db.execute('select count(*) from l1 where '+cond+' and substr(created_at,1,10) between ? and ?',args).fetchone()[0]
    counts={p:sum(n for prod,y,n in groups if prod==p) for p in products}
    return counts,groups,pool

def chart(s,counts,groups,years):
    labels=sorted({x[1] for x in groups}) if years else ['合计']
    values={(p,y):n for p,y,n in groups}
    rows=[dict(product=p,label=y,value=values.get((p,y)) if years else counts[p],details=[]) for y in labels for p in s['products']]
    n=sum(counts.values())
    return dict(rows=rows,analysis='trend' if years else 'volume',title='年度主帖数量' if years else '产品主帖数量',
        allowed=['bar','heatmap','table']+(['line'] if years else []),kind='line' if years and len(labels)>1 else 'bar',
        version='v2',dataset_id=hashlib.sha256(json.dumps([s,rows],sort_keys=True).encode()).hexdigest(),
        filters=s,sources=s['sources'],aggregation='按产品和创建日期汇总',denominator=n,represented=n,
        source='GitHub Issues',limits=['全范围统计，非检索命中数。首尾年度可能不完整，空白表示无记录。'])

def run(req,client,network):
    import analysis_skill, research_router
    if set(req)-{'skill','question','products','from','to','ai','depth'} or type(req.get('ai',False))!=bool:raise ValueError()
    depth=req.get('depth')
    if depth not in (None,'standard','deep'):raise ValueError()
    want_ai=req.get('ai',False)
    req=dict(req,ai=False)
    q=req['question']
    if not isinstance(q,str) or not 1<=len(q)<=300 or not safe(q) or re.search(r'@|https?://|[\\/]|手机号|联系人|微信|sk-|token|账户|身份证',q,re.I):raise ValueError()
    ps=req.get('products',[])
    if type(ps)!=list or len(ps)>6 or not all(type(p)==str for p in ps):raise ValueError()
    packet,ctx,label=research_router.resolve(req)
    if want_ai and depth and not req.get('skill') and label not in ('反馈量对比','年度趋势') and re.search('原因|痛点|需求|为何|建议|困难|差异|如何|为什么',q):
        import topic_evidence
        if topic_evidence.topic(q):label=None
    def execute(tool=None):
        if label:
            out=analysis_skill.run(dict(packet,skill=label),totals,chart)
            out['q']=q
        else:
            out=detail(packet,ctx)
        if tool and tool!='baseline':
            supplement(out,packet,tool)
        return out
    def finalize(out):
        import topic_evidence
        kind=topic_evidence.topic(q)
        # Keep explicit keywords, trends and quick comparisons on their own denominators.
        if kind and not label and not out['scope'].get('keyword') and not re.search('按年|趋势|逐年',q):
            topic_evidence.enrich(out,kind,notes)
        return out
    if want_ai and not req.get('skill') and label not in ('反馈量对比','年度趋势'):
        import hy_agent
        return hy_agent.plan(packet,ctx,label,execute,finalize,lambda r,t:supplement(r,packet,t),client,network,depth)
    return finalize(execute())

SEARCH={'install':'安装启动失败','models':'模型路径配置','workflow':'工作流复用','quality':'生成质量模糊',
        'stability':'生成崩溃卡死任务中断','speed':'生成等待和创作效率','edit':'遮罩编辑','prompt':'提示词控制'}
def supplement(out,packet,tool):
    extra=dict(packet,question=SEARCH[tool]+'痛点与原文案例')
    other=detail(extra,agent.prepare(extra))
    seen={x['url'] for x in out['ev']}
    indices=[]
    for x in other['ev']:
        if x['url'] in seen or x['product'] not in out['counts'] or not packet['from']<=x['day']<=packet['to']:continue
        seen.add(x['url'])
        indices.append(len(out['ev']))
        out['ev'].append(x)
    if indices:out['parts'].append(['补充线索',SEARCH[tool]+' · 请核验原帖，关联不代表因果。',indices])
    out['activities'].append('同范围检索 · '+SEARCH[tool]+' · 新增来源 '+str(len(indices)))
    out['summary']=re.sub('本次列出 [0-9]+ 个来源。','',out['summary'])

def detail(packet,ctx):
    q=packet['question']
    s,key,_=ctx['parsed']
    if s['layer']!='L1':raise Stop('clarify','在线版只支持历史主帖库，暂不开放内部分类表。')
    if s['keyword'] and len(s['keyword'])<3:raise ValueError()
    if s['keyword'] and re.search('多少|统计|数量|占比',q):
        raise Stop('clarify','关键词仅支持查找相关案例。请移除关键词做范围统计，或改问使用场景。')
    counts,groups,pool=totals(tuple(s['products']),s['from'],s['to'])
    n=sum(counts.values())
    if not n:raise Stop('insufficient','该范围未收录主帖，请调整研究时间或产品。')
    sql,rag=agent.route(q,ctx,'A3')
    rag=rag or bool(s['keyword'] or s['topics'])
    activities=['按产品与日期核对历史主帖 · '+str(n)+' 条']
    rules=agent.engine.registry()[key]
    parts=[['研究范围','、'.join(f'{p} {v:,} 条' for p,v in counts.items())+'。统计分母包含只参与汇总的记录。',[]]]
    ev=[]
    if rag and pool:
        def emit(e):
            if e['status']=='completed' and e['tool'] in ('hybrid','verify','search','evidence'):
                activities.append({'hybrid':'全文与语义检索','verify':'核对产品、日期和来源','search':'补查关键词','evidence':'检索主题线索'}[e['tool']])
        r=agent.execute(dict(packet,analysis='deep'),emit,threading.Event(),uuid.uuid4().hex,False)
        for c in r.get('citations',[])[:5]:
            if c['product'] not in counts or not re.fullmatch(r'https://github\.com/[\w.-]+/[\w.-]+/issues/\d+',c['url']):continue
            a=notes.get(c['issue_id'])
            if a and c['url']!=f"https://github.com/{a['repo']}/issues/{a['number']}":continue
            tid=a['topic'] if a else next((f'T{i:02}' for i,expr in enumerate(CUES,1) if re.search(expr,c['quote'],re.I)),None)
            label=topics.get(tid,'相关反馈')
            quote=a['summary'] if a else '仅展示来源链接，请前往 GitHub 核验原帖。'
            ev.append(dict(product=c['product'],day=c['created_at'][:10],number=c['number'],url=c['url'],
                 label=label,quality='经筛查的研究摘要' if a else '仅链接',quote=quote))
        if s['topics'] and not s['keyword']:
            extra=[]
            with contextlib.closing(sources21.read(sources21.dbpath('v2'))) as db:
                for product in s['products']:
                    for tid in s['topics']:
                        a=next((a for a in notes.values() if a['topic']==tid and a['product']==product and
                                s['from']<=a['created_at'][:10]<=s['to'] and db.execute('select 1 from l1 where id=? and repo=? and number=?',(a['id'],a['repo'],a['number'])).fetchone()),None)
                        if not a:continue
                        extra.append(dict(product=product,day=a['created_at'][:10],number=a['number'],url=f"https://github.com/{a['repo']}/issues/{a['number']}",
                                          label=topics[tid],quality='精选摘要 · 按主题补查',quote=a['summary']))
            if extra:
                activities.append('按主题补查精选摘要并核对记录编号')
                seen=set()
                ev=[x for x in extra+ev if x['url'] not in seen and not seen.add(x['url'])][:6]
        for p in s['products']:
            refs=[i for i,x in enumerate(ev) if x['product']==p]
            if refs:
                labels='、'.join(dict.fromkeys(ev[i]['label'] for i in refs))
                summary=' '.join(ev[i]['quote'] for i in refs if ev[i]['quality']!='仅链接')
                parts.append([p+' · 反馈线索',labels+'。'+(summary or '可按引用逐条核查问题场景及当前版本。'),refs])
    if rag and not ev:parts.append(['证据不足','没有找到可核验的来源，保留范围统计，不推断具体诉求。',[]])
    plots=[chart(s,counts,groups,t) for t in [False,True]]
    scope=dict(s,topics=[topics[t] for t in s['topics']])
    result=dict(q=q,title=q,hosted='受控研究 · '+('统计与检索' if rag else '数据统计')+' · 未调用商业模型',
        activities=activities,scope=scope,counts=counts,summary=f'所选范围共 {n:,} 条历史主帖，其中 {pool:,} 条可检索。'+(f'本次列出 {len(ev)} 个来源。' if rag else ''),
        parts=parts,ev=ev,idea=rules['next'] if ev else '',test=rules['method'] if rag else '按仓库和主帖创建日期汇总，按主帖去重。',
        plots=plots,chart=plots[int(bool(re.search('按年|年度|趋势',q)))],
        limits='统计和图表反映产品与时间范围，不能代表主题占比或用户规模。检索主题为候选线索，未获准展示的内容仅链接到来源。')

    return result
