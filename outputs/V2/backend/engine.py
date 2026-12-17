"""Local planner. B2 fixed, B3 adaptive, B4 adaptive + independent readback."""
from .scope import *
import sqlite3,json,uuid,contextlib,time,hashlib,functools

DB=V1/'data/business.sqlite'
def registry():
    return json.loads((ROOT/'skills/registry.json').read_text(encoding='utf-8-sig'))

@functools.lru_cache(2)
def snapshot(mtime):
    return hashlib.sha256(DB.read_bytes()).hexdigest()

def tokens(k):
    words=re.findall(r'\w+',k)
    if not words:raise Stop('clarify','请输入有效关键词。')
    return ' AND '.join('"'+w+'"' for w in words)

def clause(scope):
    p=scope['products']
    w="b.product in ("+','.join('?'*len(p))+") and b.created_at between ? and ?"
    a=p+[scope['from'],scope['to']+'T23:59:59Z']
    if scope.get('sources'):
        w+=' and b.repo in ('+','.join('?'*len(scope['sources']))+')';a+=scope['sources']
    if scope['layer']!='L1':
        w+=' and b.id in (select id from '+{'L2':'l2','L3':'l3'}[scope['layer']]+')'
    k=scope['keyword']
    if k:
        if re.search('[一-龥]',k):
            w+=' and instr(lower(b.title||char(10)||b.body),lower(?))>0';a.append(k)
        else:
            w+=' and b.id in (select rowid from search where search match ?)';a.append(tokens(k))
    return w,a

def collect(d,scope):
    w,a=clause(scope)
    counts=dict.fromkeys(scope['products'],0)
    counts.update(dict(d.execute('select b.product,count(*) from l1 b where '+w+' group by 1',a)))
    return counts

def topics(d,scope):
    w,a=clause(scope)
    rows=[dict(r) for r in d.execute('select tid,name,stage,scene,request,pain,impact,grade,solution,limits from needs order by tid') if not scope['topics'] or r['tid'] in scope['topics']]
    counts={x['tid']:dict.fromkeys(scope['products'],0) for x in rows}
    for t,p,n in d.execute('select a.tid,b.product,count(distinct b.id) from accepted a join l1 b using(id) where '+w+' group by 1,2',a):
        if t in counts:counts[t][p]=n
    return rows,counts

def excerpt(r,q,tid,quality):
    field='title' if q in r['title'] else 'body'
    pos=r[field].find(q)
    if not q or pos<0 or not safe(q) or r['url']!='https://github.com/'+r['repo']+'/issues/'+str(r['number']):return
    return dict(product=r['product'],issue_id=r['id'],tid=tid,quote=q,url=r['url'],created_at=r['created_at'],number=r['number'],quality=quality,offset=pos,field=field)

def evidence(d,scope):
    w,a=clause(scope)
    if scope['topics']:
        w+=' and a.tid in ('+','.join('?'*len(scope['topics']))+')';a+=scope['topics']
    data=[]
    for r in d.execute("select b.*,a.tid,a.quote from accepted a join l1 b using(id) where b.disposition='eligible' and a.product=b.product and a.url=b.url and "+w+" order by b.created_at desc limit 300",a):
        item=excerpt(r,r['quote'],r['tid'],'L3')
        if item:data.append(item)
    return data

def supplement(d,scope,missing):
    data=[]
    for product in missing:
        k=scope['keyword']
        if not k and scope['topics']:k=TERMS[int(scope['topics'][0][1:])-1]
        w,a=clause(dict(scope,products=[product],keyword=k))
        for r in d.execute("select b.* from l1 b where b.disposition='eligible' and "+w+" order by b.created_at desc limit 8",a):
            if k and k.casefold() not in r['title'].casefold():continue
            item=excerpt(r,r['title'][:160],None,'keyword-only')
            if item:data.append(item);break
    return data

def verify(d,scope,counts,table,items):
    w,a=clause(scope)
    good=[]
    for c in items:
        row=d.execute("select b.* from l1 b where b.id=? and b.disposition='eligible' and "+w,[c['issue_id']]+a).fetchone()
        if not row or c['product']!=row['product'] or c['url']!=row['url'] or c['created_at']!=row['created_at']:continue
        if c['quality']=='L3':
            if scope['topics'] and c['tid'] not in scope['topics']:continue
            if not d.execute('select 1 from accepted where id=? and tid=? and quote=?',(c['issue_id'],c['tid'],c['quote'])).fetchone():continue
        if excerpt(row,c['quote'],c['tid'],c['quality'])==c:good.append(c)
    # Recount distinct IDs and separately rebuild the topic matrix.
    truth=dict.fromkeys(scope['products'],0)
    truth.update(dict(d.execute('select b.product,count(distinct b.id) from l1 b where '+w+' group by 1',a)))
    tc={t:dict.fromkeys(scope['products'],0) for t in table}
    for t,p,_ in d.execute('select distinct x.tid,b.product,b.id from l1 b join accepted x using(id) where '+w,a):
        if t in tc:tc[t][p]+=1
    if truth!=counts or tc!=table:raise Stop('failed','统计复算不一致，已停止交付。')
    return good

def report(out,rows,key,skill,stats):
    s=out['scope'];table=out['topic_counts'];find=out['findings'];advice=out['recommendations']
    out['title']='、'.join(s['products'])+' · '+('反馈统计' if stats else skill['goal'])
    body='、'.join(f'{p} {n} 条' for p,n in out['counts'].items())
    find.append(f"{s['from']} 至 {s['to']}，{s['layer']} "+('检索 '+s['keyword'] if s['keyword'] else '范围内')+f"共 {out['total']} 条主帖。{body}。")
    if 'version' not in s and (s['from']<FIRST or s['to']>LAST):out['limits'].append('实际样本仅覆盖 '+FIRST+' 至 '+LAST+'，边界可能不完整。')
    if not out['total']:raise Stop('insufficient','数据不足，所选范围没有覆盖。')
    available=[x for x in rows if sum(table[x['tid']].values())]
    available.sort(key=lambda x:(key=='priority' and x['impact']=='阻断',sum(table[x['tid']].values())),reverse=True)
    if key=='journey':
        n=sum(sum(v.values()) for v in table.values())
        find.append(f"本次旅程主题合计 {n} 条关联，同一主帖可能关联多个主题。")
        out['limits'].append('阶段来自研究映射，不能解释为转化漏斗。')
    if key=='priority':out['limits'].append('先看研究标注的任务阻断，再看范围内主帖量。缺少成本、收益与用户基数。')
    if key=='compare':out['limits'].append('社区活跃度、仓库规则、使用人群、技术复杂度与覆盖时长均有差异。')
    for x in available if not stats or s['topics'] else []:
        t=x['tid'];n=sum(table[t].values())
        ids=[str(i+1) for i,c in enumerate(out['citations']) if c['tid']==t]
        by='，'.join(f'{p} {n}' for p,n in table[t].items())
        find.append(f"{t} {x['name']} · {x['stage']}，主题核验 {n} 条（{by}）"+(' 见 ['+']['.join(ids)+']' if ids else ''))
        if ids and not stats:
            find.append(f"研究假设 · {x['scene']}。诉求可能是{x['request']}。历史影响判断为{x['impact']}，证据等级 {x['grade']}。")
            advice.append(x['solution'])
    if not stats:advice.append(skill['next'])
    if not stats and not available and not out['citations']:raise Stop('insufficient','数据不足，缺少对应主题的安全引文。')
    if any(c['quality']=='keyword-only' for c in out['citations']):out['limits'].append('补查结果只是候选线索，未纳入核验主题计数。')
    clues=[(i,c) for i,c in enumerate(out['citations'],1) if c['quality']=='keyword-only']
    if s.get('version') and clues:
        for i,c in clues:
            find.append(f"{c['product']} · 未经主题核验的原帖标题 [{i}] {c['quote']}")
        out['limits'].append('补充检索仅取符合筛查条件的较新标题，每产品最多两条。线索只能用于探索。比较时分开看原帖与已核验主题，不据此判断优劣。')
        if key=='priority':advice.append('缺少核验的线索暂不排序，先复现阻断步骤。')
        if key=='journey':advice.append('未分类标题仅用于定位待查环节，不据此推断旅程流失。')
    if s['topics'] and not available and not (s.get('version') and (clues or stats)):raise Stop('insufficient','数据不足，主题库没有相符的核验案例。')
    if key=='compare' and not stats:
        gaps=[p for p in s['products'] if not any(c['product']==p and (c['tid'] or s.get('version')) for c in out['citations'])]
        if gaps:raise Stop('insufficient','证据不足，缺少 '+ '、'.join(gaps)+' 的主题引文，不能对比。')
    if not stats and not out['citations']:raise Stop('insufficient','暂无可核验引用。')
    out['answer']='\n'.join(find+advice+out['limits'])

def research(question, products=None, emit=None, mode='B4', *, cancel=None, fail_tool=None, context=None):
    dbpath=context['path'] if context else DB
    start=time.monotonic();seen=set();reg=registry()
    out=dict(task_id=uuid.uuid4().hex,status='failed',scope={},total=None,counts={},topic_counts={},citations=[],trace=[],title='研究结果',answer='',findings=[],recommendations=[],limits=['GitHub 主帖不能代表全部创作者、用户人数或满意度。','主题库只覆盖部分主帖，零条仅表示未纳入。'],validation={},versions={'snapshot':context['hash'] if context else snapshot(DB.stat().st_mtime_ns),'mode':mode,'engine':'0.2','model':None,'prompt':None},tokens=0,cost=0)
    def stopped():
        return cancel is not None and cancel.is_set()
    def guard():
        if stopped():raise Stop('cancelled','本次研究已取消。')
        if time.monotonic()-start>90:raise Stop('timeout','研究已超时。')
    def step(tool,fn,params=None):
        guard()
        args=params or s
        marker=(tool,json.dumps(args,sort_keys=True))
        if marker in seen or len(seen)>=12 or tool not in allowed:raise Stop('failed','工具调用不符合当前任务约束。')
        seen.add(marker)
        e=dict(tool=tool,args=args,status='running',seconds=0,summary='执行中')
        begin=time.monotonic()
        if emit:emit(dict(e))
        try:
            guard()
            if fail_tool==tool:raise Stop('failed','工具不可用，未生成推断。')
            r=fn()
            guard()
            e.update(status='completed',summary={ 'statistics':lambda:f'{sum(r.values())} 条','themes':lambda:f'{len(r[0])} 个主题','report':lambda:'已组织研究结果'}.get(tool,lambda:f'{len(r)} 条线索')())
            return r
        except Exception:
            e.update(status='failed',summary='操作未完成');raise
        finally:
            e['seconds']=time.monotonic()-begin;out['trace'].append(e)
            if emit:emit(dict(e))
    try:
        guard()
        if mode not in ('B2','B3','B4'):raise Stop('failed','未知执行模式。')
        s,key,stats=context['parsed'] if context else parse(question,products);out['scope']=s;out['skill']=key
        if context:
            out['versions'].update(engine='2.1',data=s['version'],sources=s['sources'])
            out['limits']+=context['limits']
        skills=[key,'report']+(['verify'] if mode=='B4' else [])
        allowed=set(t for k in skills for t in reg[k]['tools'])
        out['versions']['skills']={k:reg[k]['version'] for k in skills}
        out['method']=reg[key]['method']
        with contextlib.closing(sqlite3.connect(dbpath.as_uri()+'?mode=ro',uri=True,timeout=3)) as d:
            d.execute('pragma query_only=ON');d.row_factory=sqlite3.Row
            d.set_progress_handler(lambda:int(stopped() or time.monotonic()-start>90),4000)
            out['counts']=step('statistics',lambda:collect(d,s));out['total']=sum(out['counts'].values())
            rows=[];items=[]
            if mode=='B2' or out['total'] and (not stats or s['topics']) and not (context and context['chart_only']):
                rows,out['topic_counts']=step('themes',lambda:topics(d,s))
                items=step('evidence',lambda:evidence(d,s))
                missing=[p for p in s['products'] if not any(c['product']==p for c in items)]
                if mode=='B2' or missing and not stats:
                    targets=s['products'] if mode=='B2' else missing
                    extra=step('search',lambda:context['extra'](d,s,targets) if context else supplement(d,s,targets),dict(s,products=targets))
                    items.extend(c for c in extra if c['product'] in missing)
                # Round-robin allocation prevents a large repository crowding out smaller ones.
                buckets={}
                for c in items:buckets.setdefault((c['product'],c['tid']),[]).append(c)
                items=[b[i] for i in range(2) for b in buckets.values() if len(b)>i][:24]
            if mode=='B4':
                checked=step('verify',lambda:verify(d,s,out['counts'],out['topic_counts'],items))
                out['validation']=dict(counts=True,citations=len(checked),removed=len(items)-len(checked))
                items=checked
            out['citations']=items if not stats else []
            step('report',lambda:report(out,rows,key,reg[key],stats))
            if not set(reg['report']['schema'])<=out.keys():raise Stop('failed','报告字段不完整。')
            out['status']='completed'
    except Stop as e:
        out.update(status=e.status,answer=e.reason)
    except sqlite3.Error:
        out.update(status='cancelled' if stopped() else 'timeout' if time.monotonic()-start>90 else 'failed',answer='只读查询未完成。')
    out['elapsed']=time.monotonic()-start
    return out


