"""V3 local policy and evidence checks. Does not accept SQL, tools or filesystem paths from clients."""
import collections, contextlib, datetime, json, re, sqlite3, time, hashlib, os
from pathlib import Path

if __package__:
    from . import strategy, analysis36
else:
    import strategy, analysis36
REVIEW=json.loads(Path(__file__).with_name('reviewed.json').read_text('utf8'))
def route(q,skill=None):
    if re.search('满意度|市场份额|留存率|多少用户|多少人|付费意愿|独立账号|用户数|故障率|谁最好|体验排名',q):return '拒绝外推'
    if skill or (re.search('多少|主帖数|数量|趋势|统计|分布',q) and not re.search('成因|为什么|原因|建议|机会|异常|反例|诊断',q)):return '快速统计'
    if re.search('对比|比较|差异|共同|机会|反例|异常|诊断|原因|建议|优先|变化|痛点|反复|影响|为何|为什么',q):return '综合研究'
    return '反馈检索'

def confidence(ns,compare=False):
    if not ns or min(ns)==0:return '证据不足','补充缺失侧或扩大时间范围，再判断。'
    if min(ns)==1:return '个案展示','至少一方只有一个案例，不推断主要痛点或体验排名。先补查弱侧原帖，或切换为单产品研究。'
    if compare and max(ns)>=5*min(ns):return '样本失衡','样本量相差至少五倍，不能排名。先核实覆盖期与重复问题。'
    if min(ns)<5:return '样本定性观察','只描述已见案例，扩大检索主题，并主动寻找反例。'
    return '探索性需求假设','请独立核验多条同向材料、问题状态与反例，不能外推用户占比。'

def status(x,db):
    fallback=dict(state='未知',kind='信息不足',resolution='未核验',version='未知',reply='未核验')
    if db is None:return fallback
    a=db.execute('select id,state,kind,reason,closed,updated,synced,comments,reactions,version,duplicate_of,pr from context where url=?',(x['url'],)).fetchone()
    if not a:return fallback
    i,st,k,reason,closed,updated,at,comments,reactions,v,dup,pr=a
    obs=db.execute("select signals,source from observations where issue_id=? and status='ok' order by observed desc limit 1",(i,)).fetchone()
    return dict(state=st,kind=k,resolution='已关闭，修复未知' if st=='closed' else '未核验',version=v or '未知',
                synced=at,closed=closed,updated=updated,comments=comments,reactions=reactions,reason=reason,pr=pr,duplicate=dup,
                reply=('、'.join(json.loads(obs[0])) or '未检测到明确信号') if obs else '未核验',reply_url=obs[1] if obs else None)

def review(r,db=None,total=25238):
    """Safe for old 006 reports too. Restrict model text before rendering or exporting."""
    s=r['scope'];ps=list(r['counts']);profile=r.get('profile',{})
    sem=r.get('semantic') or {}
    seen=set()
    for e in r['ev']:
        if (e['product'] not in ps or (s.get('sources') and len(s['sources'])==len(ps) and not e['url'].lower().startswith(('https://github.com/'+s['sources'][ps.index(e['product'])]+'/issues/').lower())) or not s['from']<=e['day']<=s['to'] or e['url'] in seen
            or not re.fullmatch(r'https://github\.com/[\w.-]+/[\w.-]+/issues/\d+',e['url'])):raise ValueError('invalid source')
        seen.add(e['url'])
        e['check']=dict(status(e,db),**REVIEW.get(e['url'],{}))
    # Scope and text are separate checks. Do not permit universal claims on sparse samples.
    counts=collections.Counter(e['product'] for e in r['ev'])
    judged=sem.get('by_product',{})
    rows=[]
    for p,n in r['counts'].items():
        v=profile.get(p,{})
        rel=sum(sem['groups'].get(p,{}).values()) if sem else None
        rows.append([p,n,v.get('searchable'),v.get('matched'),judged.get(p,0),rel,counts[p]])
    basis=[x[5] if sem else (x[3] if x[3] is not None else x[6]) for x in rows]
    grade,advice=confidence(basis,len(ps)>1)
    if r.get('plan',{}).get('method')=='快速统计' and not profile:
        grade='数据库精确统计';advice='仅描述快照中的记录规模，不能推断当前活跃用户。'
    elif not sem and grade in ('探索性需求假设','样本定性观察'):
        grade='规则命中线索' if profile else '待核查检索候选'
        advice='仅定位可能相关的原帖，尚未验证语义或当前版本。'
    if sem and (min(basis,default=0)<5 or grade=='样本失衡'):
        r['parts']=[x for x in r['parts'] if x[0] not in ('AI 研究假设','语义结果汇总','样本差异')]
        r['summary']='仅展示各产品的样本观察。'+advice
        r['idea']='先补充较少一方的同主题证据。'
    refs={i for _,_,ids in r['parts'] for i in ids}
    if any(type(i)!=int or not 0<=i<len(r['ev']) for i in refs):raise ValueError('invalid citation')
    metrics={'数据库主帖' if total!=19 else '启动摘要':total,'筛选记录':sum(r['counts'].values()),
             '可检索':sum(x[2] for x in rows) if all(x[2] is not None for x in rows) else None,
             '初步命中':sum(x[3] for x in rows) if profile else None,
             '候选':sem.get('candidates',r.get('candidates')),'选入':sem.get('selected',0),
             '实际提交':sem.get('submitted',0 if not sem else None),'缓存':sem.get('cached',0),'有效判读':sem.get('classified',0),
             '相关':sem.get('related'),'无关':sem.get('off_topic'),'不确定':sem.get('uncertain'),
             '未完成':sem.get('failed',0),'报告引用':len(refs),'AI 直接引用':len({i for h,_,ids in r['parts'] if h=='AI 研究假设' for i in ids})}
    r['audit']=dict(grade=grade,advice=advice,rows=rows,metrics=metrics)
    r['limits']=advice+' '+r['limits']+' 关闭不等于修复；主帖、问题和账号不能互换。'
    if not sem and r.get('plan',{}).get('method')!='快速统计' and r['ev']:
        r['summary']='；'.join(f'{p} 在 {den} 条可检索主帖中有 {hit} 条规则命中' if hit is not None else f'{p} 返回 {n} 条待核候选' for p,_,den,hit,_,_,n in rows)+'。'
    return r

def card(r,topic,alt):
    if not r['ev']:return
    pick=list(dict.fromkeys(x['product'] for x in r['ev']))
    ids=[next(i for i,x in enumerate(r['ev']) if x['product']==p) for p in pick]
    check=[r['ev'][i]['check'] for i in ids]
    paths={'模型配置':('导入并选择本地模型','目录提示与加载诊断能否帮助完成导入','首次成功选中模型的比例、耗时'),
           '安装与启动':('首次安装与启动','环境预检能否减少启动阻断','首次进入工作区的比例'),
           '工作流':('重开已有工作流','恢复向导能否减少重建步骤','恢复耗时与错误次数'),
           '稳定性':('生成任务中断','资源提示能否降低意外中断','中断后恢复任务的比例')}
    scene,hyp,kpi=paths.get(topic,(topic or '核验用户反馈','提供针对该环节的任务示例能否减少操作障碍','独立完成率与操作时间'))
    facts='；'.join(f"{r['ev'][i]['product']} #{r['ev'][i]['number']} · {r['ev'][i]['label']}" for i in ids)
    r['card']=dict(title=scene+' · 值得验证吗？',refs=ids,fields={
        '事实观察':facts,'涉及产品':'、'.join(pick),'用户场景（待核）':scene,
        '问题线索（显性诉求待核）':'；'.join(r['ev'][i]['quote'] for i in ids),
        '状态与版本':'；'.join(f"{a['kind']} / {a['state']} / {a['resolution']} / 版本线索（待核）{a['version']}" for a in check),
        '范围':r['scope']['from']+' 至 '+r['scope']['to']+f" · 关联来源 {len(ids)} 条 · "+r['audit']['grade'],
        '研究推断':'存在可复查的使用线索，尚不能确定普遍性与根因。','反例与其他解释':alt,
        '产品机会假设':hyp+'？','行动建议':'先复核版本与讨论，再让目标用户分别用当前流程和改动版完成相同任务。',
        '观察指标':kpi,'证据限制':r['audit']['advice']})

class Bound:
    def __init__(self,seconds=22):
        self.seconds=seconds
        self.start=time.monotonic();self.steps=[];self.done=set()
    def call(self,key,fn):
        if key in self.done or len(self.steps)>=8 or time.monotonic()-self.start>self.seconds:raise ValueError('已达到研究边界')
        self.done.add(key)
        for n in range(2):
            t=time.monotonic()
            try:
                val=fn()
                self.steps.append([key,'完成',round((time.monotonic()-t)*1000)])
                return val
            except (TimeoutError,sqlite3.OperationalError):
                self.steps.append([key,'中断',round((time.monotonic()-t)*1000)])
                if n or len(self.steps)>=8 or time.monotonic()-self.start>self.seconds:raise

class Research:
    def __init__(self,context=None):
        import sources21
        self.path=sources21.dbpath('v2');self.context=context
        with self.read() as d:
            self.total=d.execute('select sum(n) from totals').fetchone()[0]
            self.repos=dict(d.execute('select product,repo from l1 group by product'))
    def read(self):
        import sources21
        return contextlib.closing(sources21.read(self.path))
    def resolve(self,req):
        import research_router
        from backend.scope import safe
        q=req.get('question','')
        if not isinstance(q,str) or not 1<=len(q)<=220 or not safe(q) or re.search(r'@|https?://|[\\/]|手机号|联系人|微信|sk-|token|账户|身份证',q,re.I):raise ValueError()
        if type(req.get('products',[]))!=list or len(set(req.get('products',[])))!=len(req.get('products',[])):raise ValueError()
        return research_router.resolve(dict(req,ai=False))
    def planned(self,req,planner,goal):
        # goal is a server-approved research prompt. Never forward arbitrary browser input.
        try:
            report=self.run(req,'live',planner=planner,goal=goal)
            if not planner.trace:raise ValueError('unsupported')
        except Exception as ex:
            planner.error=type(ex).__name__
            planner.stop='调度或验证失败'
            report=self.run(req,'live')
        return planner.attach(report)

    def run(self,req,arm='D',preview=False,planner=None,goal=None,selector=None,hybrid=None):
        import topic_evidence as te,research_private as rp,retrieval22 as rr,analysis_skill
        from backend.scope import Stop
        b=Bound(100 if planner else 22)
        original=req.get('question','')
        if not isinstance(original,str) or len(original)>220:raise ValueError()
        cuts=strategy.CUT.findall(original)
        if len(cuts)>1:raise Stop('clarify','一次请指定一个分界日。')
        cut=cuts[0] if cuts else None
        normalized=re.sub('比较|对比|差异','分析',strategy.CUT.sub('',original)) if cut else original
        halves=arm=='live' and not cut and not req.get('skill') and analysis36.HALVES.search(original)
        if halves:normalized=analysis36.time_intent(normalized)
        packet,ctx,label=b.call('确认研究范围',lambda:self.resolve(dict(req,question=normalized)))
        s=dict(ctx['parsed'][0]);ps=s['products'];q=packet['question']
        if s['layer']!='L1' or not set(ps)<=self.repos.keys():raise ValueError()
        s.update(sources=[self.repos[p] for p in ps],version='v2')
        method=route(q,req.get('skill'))
        kind=te.topic(q)
        advanced=strategy.decide(original,kind) if arm=='live' and not req.get('skill') else None
        if arm=='live' and re.search('版本对比|更新前后|版本前后|升级前后',q) and not cut:
            raise Stop('clarify','请提供更新分界日，例如「以 2025-07-01 为界」，并核实发布日期。')
        if cut:
            try:datetime.date.fromisoformat(cut)
            except ValueError:raise Stop('clarify','请使用有效日期，例如以 2025-07-01 为界。')
        if cut and not s['from']<cut<=s['to']:raise Stop('clarify','分界日两侧均需在研究时间内。')
        if method=='拒绝外推':raise Stop('clarify','缺少行为、账号或市场数据，不能用主帖推断该指标。请改查反馈数量。')
        if advanced:method=advanced
        override=req.get('method','auto')
        if override not in ('auto','快速统计','反馈检索','综合研究'):raise ValueError()
        if override!='auto' and not req.get('skill'):
            if override=='快速统计' and method!='快速统计':raise Stop('clarify','请明确统计指标，例如主帖数量或年度趋势。')
            method=override
        if halves and (not kind or method=='反馈检索'):
            raise Stop('clarify','请指定分期主题，例如模型配置，并选择自动推荐。')
        if advanced and method!='反馈检索':
            label=None
        elif method=='反馈检索':advanced=None
        if advanced and cut:
            mid=datetime.date.fromisoformat(cut)
            days=min((mid-datetime.date.fromisoformat(s['from'])).days,(datetime.date.fromisoformat(s['to'])-mid).days+1,90)
            s.update({'from':(mid-datetime.timedelta(days=days)).isoformat(),'to':(mid+datetime.timedelta(days=days-1)).isoformat()})
        if not advanced and method=='快速统计' and label is None and not kind and not s.get('keyword'):label='年度趋势' if '趋势' in q else '反馈量对比'
        if method=='快速统计' and not req.get('skill') and kind and re.search('问题|痛点|加载|配置|安装|工作流|崩溃|稳定|生成质量',q):label=None
        if not req.get('skill') and method!='快速统计':label=None
        counts,groups,pool=b.call('SQL 核对分母',lambda:rp.totals(tuple(ps),s['from'],s['to']))
        if not sum(counts.values()):raise Stop('insufficient','该时间范围未收录记录，请扩大时间。')
        if advanced and not kind and not re.search('主帖|反馈量|反馈数量|总量|全部反馈',q):
            raise Stop('clarify','请明确统计主题，例如模型配置、工作流或全部主帖。')
        automatic=arm=='live' and planner is None and override=='auto' and advanced and kind
        if automatic:
            from .router33 import AutoPlanner, route_scope
            planning_goal=original+' 月度趋势' if halves else original
            mode,goals=route_scope(planning_goal,len(ps)>1,cut)
            if goals:
                if selector and mode=='agent' and not preview:
                    from .dispatch43 import AggregatePlanner
                    planner=AggregatePlanner(*selector)
                else:planner=AutoPlanner()
                goal=planning_goal
            else:automatic=False
        if halves:
            span=list(strategy.months(s['from'],s['to']))
            if len(span)!=12 or not all(x[1] for x in span):
                raise Stop('clarify','请在产品共同覆盖期内选择连续十二个完整自然月。')
        if preview:return dict(route=mode if automatic else ('sql' if method=='快速统计' else 'workflow'),method=method,counts=counts,pool=pool,lo=s['from'],hi=s['to'],ai=False)
        method_name='固定' if arm=='B' else method
        if label and method=='快速统计':
            r=b.call('范围统计工具',lambda:analysis_skill.run(dict(packet,skill=label),rp.totals,rp.chart))
        else:
            plots=[rp.chart(s,counts,groups,x) for x in [False,True]]
            r=dict(q=q,title=q,scope=s,counts=counts,ev=[],parts=[['研究范围','、'.join(f'{p} {n} 条' for p,n in counts.items()),[]]],
                   chart=plots[int('趋势' in q)],plots=plots,summary=f'所选范围 {sum(counts.values()):,} 条主帖，其中 {pool:,} 条可检索。',
                   activities=[],limits='GitHub 仅反映公开社区。',idea='',test='核对来源及版本。')
        r['hosted']='本地只读 · 未调用大模型'
        s=r['scope'];s['version']='v2'
        s['sources']=[self.repos[p] for p in r['counts']]
        if isinstance(s.get('topics'),list) and not label:s['topics']=[]
        r['plan']=dict(method=method_name,steps=b.steps,version='V3.0',stop='完成范围内检查')
        with self.read() as d:
            # Only live single-product Top-5 searches opt in. Comparisons and the 24-document
            # follow-up use their frozen R2 path. The server owns this switch.
            local=getattr(self,'live_retriever',None)
            upgraded=arm=='live' and len(ps)==1 and (hybrid is not None or local is not None) and os.getenv('IC_RRF_LEGACY')!='1'
            ranking='R0' if getattr(self,'lexical',False) else ('R4' if upgraded else 'R2')
            if hybrid is not None:hybrid['ranking']=ranking
            def search(query,subset):
                z=dict(s,products=subset,sources=[self.repos[p] for p in subset])
                return (local if upgraded and local else rr.retrieve)(d,z,query,mode=ranking,k=5)
            # Merge a single bounded follow-up for unrepresented products. Preview and historical protocols stay unchanged.
            if hybrid is not None:
                try:
                    def retrieve_scope():
                        primary=list(search(q,ps))
                        missing=[p for p in ps if counts[p] and not any(h['product']==p for h in primary)]
                        if missing and len(missing)<len(ps):
                            try:
                                extra=search(q,missing)
                                primary.extend(h for h in extra if h['product'] in missing)
                                hybrid['supplement']='已补查未覆盖产品'
                            except Exception:
                                hybrid['supplement']='补查未完成，保留首轮候选'
                        return primary
                    hits=b.call('全文检索' if getattr(self,'lexical',False) else '混合检索',retrieve_scope)
                    hybrid.update(hits=hits,mode='全文检索' if getattr(self,'lexical',False) else '混合检索')
                except Exception:
                    hybrid.update(hits=[],mode='检索失败')
            found=[]
            if advanced:
                r.update(q=original,title=original)
                if halves:r['_keep_months']=True
                data={}
                if kind:
                    b.call('核对主题与产品交叉分布',lambda:te.enrich(r,kind,rp.notes))
                    data=te.scan(tuple(ps),s['from'],s['to'],kind)
                if planner and kind:
                    cm=contextlib.closing(sqlite3.connect(self.context.as_uri()+'?mode=ro',uri=True)) if self.context else contextlib.nullcontext()
                    with cm as side:alt=planner.run(d,side,r,kind,data,cut,search,status,REVIEW,goal)
                else:
                    alt=strategy.analyze(b,d,r,kind,data,cut,search,method=='综合研究')
                r['candidates']=len({x['url'] for x in r['ev']}|{u for _,items in data.values() for _,u,_,_ in items})
            elif arm=='B' or method!='快速统计':
                found=hybrid['hits'] if hybrid is not None else b.call('FTS5 全文检索' if getattr(self,'lexical',False) else '混合检索',lambda:search(q,ps))
                if arm in ('live','D') and method=='综合研究':
                    thin=[p for p in ps if sum(x['product']==p for x in found)<2]
                    if thin and not (hybrid is not None and ('supplement' in hybrid or not found)):
                        extra=b.call('弱侧补查',lambda:search((kind or q)+' '+q,thin))
                        found=list({x['url']:x for x in found+extra}.values())
                for x in found:
                    row=d.execute('select repo,number,substr(created_at,1,10),title,body from l1 where id=? and product=? and url=?',(x['issue_id'],x['product'],x['url'])).fetchone()
                    if not row or not s['from']<=row[2]<=s['to'] or row[0]!=self.repos[x['product']]:continue
                    if x['quote'] not in (row[3] or '') and x['quote'] not in (row[4] or ''):continue
                    a=rp.notes.get(x['issue_id'])
                    r['ev'].append(dict(product=x['product'],number=row[1],day=row[2],url=x['url'],label=(rp.topics[a['topic']] if a else '检索候选'),quality='摘要' if a else '仅链接',quote=a['summary'] if a else '需打开原帖核验。'))
                if r['ev']:r['parts'].append(['检索线索','仅作检索候选，未确认语义支持。',list(range(len(r['ev'])))])
                r['candidates']=len(found)
            if not advanced and kind and not label and method!='反馈检索':
                original=list(r['ev'])
                b.call('同主题去重',lambda:te.enrich(r,kind,rp.notes))
                if arm in ('live','D') and method=='综合研究':
                    for product in ps:
                        if not any(x['product']==product for x in r['ev']):
                            more=[x for x in original if x['product']==product][:2]
                            if more:
                                ids=list(range(len(r['ev']),len(r['ev'])+len(more)))
                                r['ev'].extend(more)
                                r['parts'].append([product+' · 待排查候选','无同主题规则命中。补充检索返回的原帖尚未验证，不支持比较结论。',ids])
                matches=te.scan(tuple(ps),s['from'],s['to'],kind)
                r['candidates']=len({x['url'] for x in found}|{u for _,items in matches.values() for _,u,_,_ in items})
                if re.search('月|异常|趋势|变化',q):
                    monthly=collections.Counter((p,day[:7]) for p,(_,items) in matches.items() for day,*_ in items)
                    labels=sorted({m for p,m in monthly})
                    if labels:
                        r['parts'].append(['月度核查','；'.join(f'{p} {m} 命中 {n} 条' for (p,m),n in monthly.most_common(3))+'。仅为观测峰值，首尾可能不完整，不能推断版本因果。',[]])
                        if '趋势' in q or '变化' in q:
                            rows=[dict(product=p,label=m,value=monthly[p,m],details=[]) for m in labels for p in ps]
                            r['chart']=dict(r['chart'],rows=rows,title=kind+' · 月度命中（仅有命中的月份）',kind='line',allowed=['line','table'],analysis='trend',dataset_id=hashlib.sha256(json.dumps(rows).encode()).hexdigest())
                            r['plots'][1]=r['chart']
            if not advanced:alt='尚未核实维护者回复；版本、配置或第三方插件也可能解释现象。'
            if not advanced and method=='综合研究' and arm in ('live','D') and r['ev']:
                def check():
                    # Check already scoped, eligible cases. No free text leaves this query.
                    flags=collections.Counter()
                    for e in r['ev']:
                        t=d.execute("select title||' '||body from l1 where url=?",(e['url'],)).fetchone()
                        for name,expr in [('修复或恢复表述','fixed|resolved|works now|已修复'),('插件或依赖','custom node|plugin|extension|插件'),('资源约束','out of memory|oom|显存')]:
                            if t and re.search(expr,t[0] or '',re.I):flags[name]+=1
                    return flags
                flags=b.call('反例与其他解释',check)
                if flags:alt='候选中发现 '+ '、'.join(f'{k} {v} 条' for k,v in flags.items())+'，请核对原帖。'+alt
                r['parts'].append(['反例检查',alt,[]])
        cm=contextlib.closing(sqlite3.connect(self.context.as_uri()+'?mode=ro',uri=True)) if self.context else contextlib.nullcontext()
        with cm as db:
            if advanced and not planner and r['ev']:b.call('回查问题与讨论状态',lambda:strategy.issue_status_check(r,db,status,REVIEW))
            b.call('校验范围与引文',lambda:review(r,db,self.total))
        if advanced:
            r['plan']['version']='V3.1'
            if r.get('headline'):r['summary']=r['headline'].rstrip('。')+'。'+r['summary']
            if not kind:
                r['audit'].update(grade='数据库精确统计',advice='仅统计主帖数量，不推断根因或用户体验。')
        r['audit']['metrics']['可检索']=pool
        with self.read() as d:
            for row in r['audit']['rows']:
                if row[2] is None:
                    row[2]=d.execute('select count(*) from l1 where product=? and substr(created_at,1,10) between ? and ? and disposition=?',(row[0],s['from'],s['to'],'eligible')).fetchone()[0]
        r['audit']['metrics']['可检索']=sum(x[2] for x in r['audit']['rows'])
        if label and method=='快速统计' and r.get('matrix') and len(r['matrix'][0])>2:
            r['audit']['grade']='规则命中线索'
            r['audit']['advice']='矩阵按列统计命中，多列可能重复，不能合计。'
        if advanced and cut and kind and any((row[3] or 0)<2 for title,_,rows in r['tables'] if title.startswith('更新前后') for row in rows):
            r['audit'].update(grade='证据不足',advice='至少一个时间窗不足两条同主题案例，不推断前后体验变化。')
            r['limits']=r['audit']['advice']+r['limits']
        if planner and cut and not any(t.startswith('更新前后') for t,_,_ in r['tables']):
            r['parts'].append(['未完成','缺少分界日对照，不能判断前后变化。',[]])
        if planner and 'proposal' not in r:r['idea']=''
        if automatic and method!='快速统计' and 'proposal' not in r:
            # Preserve the local evidence card without inventing an opportunity or running another tool.
            card(r,kind,alt)
            if r.get('card'):
                for name in ('产品机会假设','观察指标','行动建议'):
                    r['card']['fields'].pop(name,None)
        if (not planner and method!='快速统计') or (planner and 'proposal' in r):
            card(r,kind,alt)
            if advanced:strategy.opportunity_extraction(r)
            if planner and r.get('card'):r['card']['fields']['产品机会假设']=r['proposal']
        if r['audit']['grade'] in ('个案展示','证据不足','样本失衡'):
            r['plan']['stop']='已到证据边界，停止外推'
            r['idea']=r['audit']['advice']
        r['activities']=[f'{k} · {v} · {ms} ms' for k,v,ms in b.steps]+[r['plan']['stop']]
        if arm=='live' and advanced and kind:
            series=r.pop('_period_series',None)
            if r.pop('_keep_months',False) and series is None:
                raise Stop('clarify','未取得完整月度表，请单独查询该主题的月度变化。')
            analysis36.apply(r,data,series,original)
        if automatic:r=planner.attach(r)
        if r.get('analysis36'):
            r['activities'].extend(x['name']+' · '+x['version'] for x in r['analysis36'])
        missing=[x[0] for x in r['audit']['rows'] if not x[2]]
        if missing:
            r['audit']['advice']='、'.join(missing)+' 无可检索覆盖，不能解释为零命中。'+r['audit']['advice']
        elif r['audit']['metrics']['初步命中']==0:
            r['audit']['advice']='有可检索主帖，但规则零命中。请扩展关键词或改查原帖。'
        if getattr(self,'lexical',False):
            for part in r['parts']:
                if isinstance(part,list):part[1]=part[1].replace('语义检索','全文检索')
            r['hosted']='合成演练 · 无向量权重，仅全文检索与 SQL · 模型判读 0 条'
            r['scope']['version']='synthetic-41'
            r['limits']='合成样例，不代表真实产品。'+r['limits']
        if automatic:return r
        if arm=='live' and planner is None:
            r['dispatch']=dict(mode='sql' if method=='快速统计' else 'workflow',calls=0,
                tools=[step[0] for step in b.steps],tokens=[0,0],stop=r['plan']['stop'])
        return r

    def verify_claim(self,report,payload,docs,prompt,kind,terms,chat,*,resilient=True,confirmed=None):
        """Local approved tasks only. Never expose inputs or private fragments to clients."""
        from . import evidence37 as ev
        scope=report['scope']
        if payload['产品顺序']!=scope['products'] or payload['时间']!=[scope['from'],scope['to']]:
            raise ValueError('scope')
        with self.read() as db:
            for d in docs:
                if ev.sem.fetch(db,scope,kind,d['product'],d['url'],d['number'])!=d:raise ValueError('source')
            seen={d['url'] for d in docs}
            from . import guard41
            guard41.bind(report,payload,kind,db)
            def lookup(p):return ev.search(db,scope,kind,p,terms,seen)
            if resilient:
                result=guard41.study(payload,docs,prompt,lookup,chat,confirmed=confirmed)
            else:  # explicit historical v37 comparator, never a UI option
                result=ev.study(payload,docs,prompt,lookup,chat)
        result.pop('pool')
        return result
