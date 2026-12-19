"""Bounded analytical decisions, no database writes or model requests."""
from collections import Counter, defaultdict
from datetime import date, timedelta
import calendar, hashlib, json, re

CUT=re.compile(r'以\s*(\d{4}-\d\d-\d\d)\s*(?:为界|为分界点|为分界)')
TEMPORAL=r'月度|按月|每月|环比|异常增长|突增|趋势|变化|激增|哪些月份|增长|下降|波动'
EXPLAIN=r'为什么|为何|异常|原因|反例|建议|机会|诊断|激增|突增|比较|对比|已解决|修复|反复|状态|差异|交叉|排查'
FLAGS={'恢复或修复表述':r'\b(fixed|resolved|works now|solved)\b|已修复|已解决',
       '插件或扩展':r'\b(custom nodes?|plugins?|extension)\b|插件',
       '显存限制':r'\b(out of memory|oom)\b|显存不足'}

def decide(q,kind):
    if CUT.search(q):return '综合研究'
    if re.search(TEMPORAL,q) and (kind or re.search(r'按月|月度|环比|异常|突增|每月',q)):
        return '综合研究' if re.search(EXPLAIN,q) else '快速统计'
    if kind and re.search(EXPLAIN,q):return '综合研究'

def months(lo,hi):
    day=date.fromisoformat(lo).replace(day=1)
    while day.isoformat()<=hi:
        end=day.replace(day=calendar.monthrange(day.year,day.month)[1])
        yield day.isoformat()[:7],lo<=day.isoformat() and end.isoformat()<=hi
        day=end+timedelta(days=1)

def trend_analysis(db,scope,kind,data):
    lo,hi=scope['from'],scope['to']
    out={}
    for p in scope['products']:
        total=dict(db.execute("select substr(day,1,7),sum(n) from totals where product=? and day between ? and ? group by 1",(p,lo,hi)))
        eligible=dict(db.execute("select substr(created_at,1,7),count(*) from l1 where product=? and substr(created_at,1,10) between ? and ? and disposition='eligible' group by 1",(p,lo,hi)))
        hits=Counter(x[0][:7] for x in data[p][1]) if kind else total
        if kind and sum(eligible.values())!=data[p][0]:raise ValueError('分母不一致')
        rows=[]
        for m,complete in months(lo,hi):
            den=(eligible if kind else total).get(m,0)
            n=hits.get(m,0) if den else None
            prev=rows[-1] if rows else {}
            diff=None
            if complete and n is not None and prev.get('full') and prev.get('n'):
                diff=round(100*(n/prev['n']-1),1)
            rows.append(dict(month=m,full=complete,n=n,den=den,total=total.get(m,0),change=diff))
        out[p]=rows
    return out

def anomaly_detection(series,topic):
    alerts={}
    for p,rows in series.items():
        eligible=[]
        for i in range(3,len(rows)):
            window=rows[i-3:i+1]
            if not all(x['full'] and x['den']>=10 for x in window):continue
            prev,now=window[:-1],window[-1]
            base=sum(x['n'] for x in prev)/3
            share=sum(x['n'] for x in prev)/sum(x['den'] for x in prev)
            if now['n']>=base+3 and now['n']>=base*1.5 and (not topic or now['n']/now['den']>share):
                eligible.append(dict(month=now['month'],n=now['n'],baseline=round(base,2),
                    preceding=[v['month'] for v in prev],delta=now['n']-base))
        if eligible:alerts[p]=max(eligible,key=lambda x:x['delta'])
    return alerts

def version_comparison(db,scope,data,cut,topic):
    lo,hi=map(date.fromisoformat,(scope['from'],scope['to']))
    mid=date.fromisoformat(cut)
    days=min((mid-lo).days,(hi-mid).days+1,90)
    if days<1:raise ValueError('分界日期不在范围内')
    periods=[]
    for a,b in [(mid-timedelta(days=days),mid-timedelta(days=1)),(mid,mid+timedelta(days=days-1))]:
        for p in scope['products']:
            t=(p,a.isoformat(),b.isoformat())
            if topic:
                n=sum(t[1]<=x[0]<=t[2] for x in data[p][1])
                d=db.execute("select count(*) from l1 where product=? and substr(created_at,1,10) between ? and ? and disposition='eligible'",t).fetchone()[0]
            else:
                d=n=db.execute("select coalesce(sum(n),0) from totals where product=? and day between ? and ?",t).fetchone()[0]
            periods.append([p,t[1],t[2],n if d else None,d])
    return periods

def cross_analysis(data):
    labels=sorted({k for _,hits in data.values() for x in hits for k in x[3]})
    return [[p,label,sum(label in x[3] for x in hits) if d else None,d]
            for p,(d,hits) in data.items() for label in labels]

def evidence_gap_check(data):
    return [p for p,(_,hits) in data.items() if len(hits)<2]

def cite(r,p,item,why):
    day,url,num,signals=item
    for i,e in enumerate(r['ev']):
        if e['url']==url:return i
    r['ev'].append(dict(product=p,day=day,url=url,number=num,label=next(iter(signals)),
        quality='待查线索 · 非原文',quote=why+'，请回原帖核对场景与版本。'))
    return len(r['ev'])-1

def counter_evidence_search(db,r,data,alerts):
    lines=[]
    for p,(_,hits) in data.items():
        if not hits:continue
        alert=alerts.get(p)
        pool={x[1]:x for x in hits if not alert or x[0][:7]==alert['month']}
        for name,expr in FLAGS.items():
            # Read only previously admitted URLs, in bounded chunks.
            urls=list(pool)
            for start in range(0,len(urls),200):
                ids=urls[start:start+200]
                sql="select url,title,body from l1 where product=? and disposition='eligible' and url in ("+','.join('?' for _ in ids)+") order by created_at desc,id"
                row=next((u for u,t,b in db.execute(sql,[p,*ids]) if re.search(expr,(t or '')+' '+(b or '')[:5000],re.I)),None)
                if row:
                    idx=cite(r,p,pool[row],name)
                    lines.append((p+' · '+name,idx))
                    del pool[row]
                    break
    return lines

def inspect(db,r,data,alerts,gaps,search):
    supplement(db,r,gaps,search)
    trace_months(r,data,alerts)
    return counter_report(db,r,data,alerts)

def issue_status_check(r,db,status,reviewed):
    for e in r['ev']:
        e['check']=dict(status(e,db),**reviewed.get(e['url'],{}))
    tally=Counter(e['check']['state'] for e in r['ev'])
    if tally:
        r['parts'].append(['引用状态核验','、'.join(f'{k} {n} 条' for k,n in tally.items())+'。仅为来源样本的快照状态。关闭不代表已修复。',[]])

def analyze(b,db,r,kind,data,cut,search,deep):
    s=r['scope'];multi=len(s['products'])>1
    panels=r['tables']=[]
    if kind and multi:
        panels.append(['产品与子主题 · 每帖可涉及多项',['产品','子主题','命中','可检索'],cross_analysis(data)])
    alt='版本、环境或插件差异尚未排除。'
    alerts={}
    if cut:
        pairs=b.call('按分界日比较等长窗口',lambda:version_comparison(db,s,data,cut,kind))
        event_report(r,kind,data,cut,pairs)
    elif r.get('_keep_months') or re.search(TEMPORAL,r['q']):
        series=b.call('按月核对分母与环比',lambda:trend_analysis(db,s,kind,data))
        month_report(r,kind,data,series)
        if deep:
            alerts=b.call('检查是否触发异常追查',lambda:anomaly_detection(series,kind))
            alert_report(r,alerts)
    if deep and kind:
        gaps=evidence_gap_check(data)
        key='、'.join([*(['异常月与前期取证'] if alerts else []),*(['弱侧补证'] if gaps else []),'同主题反例检索'])
        alt=b.call(key,lambda:inspect(db,r,data,alerts,gaps,search))
        r['plan']['weak']=gaps
    elif deep and not kind:
        r['parts'].append(['解释边界','仅支持总体数量变化。请指定模型配置、安装或稳定性等主题后再核查具体原因。',[]])
    return alt

def opportunity_extraction(r):
    card=r.get('card')
    if not card:return
    checks=r.get('opportunities',[])
    if checks:
        card['fields']['异常月待查']='；'.join(f"{x['product']} {x['month']} · {x['focus']} {x['n']} 条规则提及" for x in checks)
        card['refs']=list(dict.fromkeys(card['refs']+[x['ref'] for x in checks]))
        card['fields']['行动建议']='按异常月的高频子主题核对当月和前三月的原帖、发布记录和运行环境，再对照复现。不要把发布时间当安装版本。'
    if r['audit']['grade'] in ('个案展示','样本失衡','证据不足'):
        card['fields']['行动建议']=r['audit']['advice']+' '+card['fields']['行动建议']
    card['fields']['范围']=r['scope']['from']+' 至 '+r['scope']['to']+f" · 关联来源 {len(card['refs'])} 条 · "+r['audit']['grade']


def supplement(db,r,gaps,search):
    seen={x['url'] for x in r['ev']}
    more=search(' '.join(r['scope']['topics'])+' 使用障碍',gaps) if gaps else []
    for p in gaps:
        ids=[]
        for x in more:
            if x['url'] in seen or x['product']!=p:continue
            row=db.execute("select number,substr(created_at,1,10),title,body from l1 where disposition='eligible' and product=? and id=? and url=?",(p,x['issue_id'],x['url'])).fetchone()
            if not row or not any(x['quote'] in (text or '') for text in row[2:]):continue
            ids.append(cite(r,p,(row[1],x['url'],row[0],{'待核查候选':1}),'仅语义检索候选，不计入主题命中'))
            seen.add(x['url'])
            if len(ids)==2:break
        r['parts'].append([p+' · 弱侧补查',f'新增 {len(ids)} 个待核来源。该侧规则证据不足，不能推断主要痛点。',ids])

def trace_months(r,data,alerts):
    for p,a in alerts.items():
        items=data[p][1]
        for name,interval in [('异常月',[a['month']]),('前三月',a['preceding'])]:
            cases=[x for x in items if x[0][:7] in interval]
            counts=Counter(k for x in cases for k in x[3])
            line='、'.join(f'{k} {n} 条' for k,n in counts.most_common(3)) or '缺少同主题案例'
            ids=[cite(r,p,x,name+'规则命中') for x in cases[:2]]
            if name=='异常月' and counts:
                focus=counts.most_common(1)[0][0]
                primary=next(x for x in cases if focus in x[3])
                ref=cite(r,p,primary,'异常月子主题')
                if ref not in ids:ids.append(ref)
                r.setdefault('opportunities',[]).append(dict(product=p,month=a['month'],focus=focus,n=counts[focus],ref=ref))
            r['parts'].append([p+' · '+name+' '+interval[0]+' 至 '+interval[-1],line+'。按子主题计数可重叠。',ids])

def counter_report(db,r,data,alerts):
    signals=counter_evidence_search(db,r,data,alerts)
    msg='、'.join(t for t,i in signals) or '没有找到明确的反向词，仍需查维护者回复'
    alt=msg+'。仅为同帖共现，不能据此认定根因或已修复。'
    r['parts'].append(['反例与替代解释',alt,[i for t,i in signals]])
    return alt

def event_report(r,kind,data,cut,pairs):
    panels=r["tables"];s=r["scope"]
    panels.append(['更新前后 · 每侧最多 90 天',['产品','起始','截止','命中' if kind else '主帖','分母'],pairs])
    r['headline']='；'.join(f'{x[0]} 前窗 {x[3]}/{x[4]}，后窗 {y[3]}/{y[4]}' if x[4] and y[4] else x[0]+' 缺少单侧分母' for x,y in zip(pairs,pairs[len(pairs)//2:])) if kind else '；'.join(f"{x[0]} 前窗 {x[4]} 条主帖，后窗 {y[4]} 条主帖" if x[4] and y[4] else x[0]+' 缺少单侧分母' for x,y in zip(pairs,pairs[len(pairs)//2:]))
    if kind:
        for i,(product,a,z,n,den) in enumerate(pairs):
            label='前窗' if i<len(pairs)//2 else '后窗'
            cases=[x for x in data[product][1] if a<=x[0]<=z]
            refs=[cite(r,product,x,label+'命中') for x in cases[:2]]
            r['parts'].append([product+' · '+label,a+' 至 '+z+'，'+(f'命中 {n} 条，可检索 {den} 条。' if den else '无分母。'),refs])
    r['parts'].append(['版本边界',f'{cut} 由提问者指定，归入后窗。按发帖日期分组，未核实安装版本，不能推断更新造成变化。',[]])

def month_report(r,kind,data,series):
    if r.get("_keep_months"):r["_period_series"]=series
    panels=r["tables"];s=r["scope"]
    metric='规则命中' if kind else '主帖'
    rows=[dict(product=p,label=x['month'],value=x['n'],details=[]) for p,v in series.items() for x in v]
    panels.append(['月度明细 · 不完整月份不计算环比',['产品','月份',metric,'分母','环比','窗口'],
        [[p,x['month'],x['n'],x['den'],str(x['change'])+'%' if x['change'] is not None else None,'完整月' if x['full'] else '部分月'] for p,v in series.items() for x in v]])
    limits='无分母留空，有覆盖但未命中记 0。环比以上月条数为基准，基数为零不计算。'
    total=sum(x['den'] for v in series.values() for x in v)
    if kind:
        facets=[]
        for p,items in series.items():
            counts=Counter((day[:7],k) for day,_,_,labels in data[p][1] for k in labels)
            keys=sorted({k for _,k in counts})
            for x in items:
                for k in keys:facets.append([p,x['month'],k,counts[x['month'],k] if x['den'] else None,x['den']])
        if facets:panels.append(['按月交叉核查 · 子主题可重叠',['产品','月份','子主题','命中','可检索'],facets])
    r['monthly']=True
    r['chart']=dict(r['plots'][1],title=(kind or '全部反馈')+' · 月度'+metric,rows=rows,
        denominator=total,represented=sum(x['value'] or 0 for x in rows),limits=[limits],aggregation='按月去重主帖',
        dataset_id=hashlib.sha256(json.dumps([s,rows,kind]).encode()).hexdigest())
    r['plots'][1]=r['chart']
    r['parts'].append(['月度口径',limits,[]])

def alert_report(r,alerts):
    panels=r["tables"];s=r["scope"]
    msg='；'.join(f"{p} {x['month']} 有 {x['n']} 条，前三个月月均 {x['baseline']} 条" for p,x in alerts.items())
    r['headline']=msg or '未发现符合筛查条件的增长月份，可能受覆盖期或样本量限制。'
    r['parts'].append(['异常筛查',r['headline']+'。仅列各产品增量最大的月份。连续四个完整月各有至少 10 条分母，比前三月月均多至少 3 条且达到 1.5 倍，主题还须提及率上升。这是探索阈值，不能证明因果。',[]])
