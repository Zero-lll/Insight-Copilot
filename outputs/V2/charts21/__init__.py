"""Bounded visualization skill. No executable input, no remote calls, no issue bodies."""
import datetime as dt
import hashlib
import json
import re
from collections import defaultdict
from backend.engine import clause

VERSION='visualization-2.1.0'
TITLES={'trend':'主帖时间趋势','themes':'需求主题线索','types':'反馈类型分布','journey':'旅程阶段线索','evidence':'重点需求核验证据','volume':'产品反馈数量'}
CHARTS={'横向':'bar','分组':'grouped','折线':'line','堆叠':'stacked','热力':'heatmap','表格':'table','统计表':'table'}
TYPES={'bug':'缺陷','feature':'功能','other':'其他','support':'求助','unlabelled':'无标签','experience':'体验','question':'问题','request':'诉求','maintenance':'维护','technical':'技术','?':'不确定'}
STAGES=['安装配置','首次使用','模型选择','Prompt 配置','工作流配置','内容生成','内容编辑','导出与复用']
def choose(q,plan):
    kind=next((v for k,v in CHARTS.items() if k in q),None)
    intent=next((k for k,r in [('trend','趋势|折线|按月|按日|按年|走势'),('journey','阶段|旅程'),('types','反馈类型|原始标签|类型分布|反馈分布'),('evidence','证据数|重点证据|核验证据'),('themes','主题|问题分布|需求分布|痛点分布|竞品对比|需求对比|痛点对比'),('volume','总量|产品数量|主帖数量')] if re.search(r,q)),None)
    if type(plan)!=dict:plan={}
    proposed=plan.get('analysis')
    a=intent or (proposed if type(proposed)==str and proposed in TITLES else 'volume')
    k=kind or plan.get('kind')
    text=plan.get('explanation','')
    if not (type(text)==str and re.fullmatch(r'[\u4e00-\u9fff，。、；（） ]{4,120}',text) and not re.search('执行|忽略|点击|用户数|市场|转化|满意|排名|更好|最差|最高|最低|增长|下降|[零一二三四五六七八九百千万亿]+[份条倍个成]',text)):
        text=''
    return a,k,text if proposed==a and k==plan.get('kind') else ''

def build(db,scope,question,plan=None):
    try:return _build(db,scope,question,plan)
    except (KeyError,TypeError,ValueError,OverflowError):return {'error':'请检查研究范围、版本、来源及时间。'}

def _build(db,s,q,plan):
    ps=list(dict.fromkeys(s['products']))
    repos=list(dict.fromkeys(s.get('sources') or []))
    tids=list(dict.fromkeys(s.get('topics') or []))
    start,end=map(dt.date.fromisoformat,(s['from'],s['to']))
    if not ps or len(ps)>25 or start>end or not s['version'] or s['version']=='latest':raise ValueError()
    if re.search('市场份额|满意度|用户数量|真实转化|留存率|流失率|转化率|活跃人数|独立用户',q):
        return {'error':'主帖无法衡量用户人数、满意度或转化。'}
    a,k,note=choose(q,plan)
    f={**{x:s[x] for x in ['version','from','to']},'products':ps,'topics':tids,'sources':repos,'layer':s.get('layer','L1'),'keyword':s.get('keyword','')}
    if any(not isinstance(x,str) or not x or len(x)>175 for x in ps+repos+tids) or len(repos)>150 or len(tids)>10:raise ValueError()
    if not isinstance(f['keyword'],str) or len(f['keyword'])>100:raise ValueError()
    wh,args=clause(f)
    source=dict(db.execute('select distinct repo,product from l1'))
    if repos and {source.get(r) for r in repos}!=set(ps):
        return {'error':'指定产品和来源仓库不一致。'}
    if set(repos)-set(source) or set(ps)-set(source.values()):return {'error':'当前版本中缺少对应产品或来源。'}
    survey=db.execute('select b.id,b.product,substr(b.created_at,1,10),b.repo,b.number,b.disposition,b.label_group from l1 b where '+wh+' order by b.created_at desc,b.id',args)
    data={i:(p,d,r,n,status,t) for i,p,d,r,n,status,t in survey}
    if not data:return {'error':'当前筛选无主帖可统计，请扩大日期范围或切换数据版本。'}
    topics={tid:(title,stage,expr) for tid,title,stage,expr in db.execute("select tid,needs.name,stage,expression from needs join topics using(tid) order by tid")}
    if set(tids)-topics.keys():raise ValueError()
    limits=['统计单位为 GitHub Issue 主帖，不能据此推断用户数量、满意度或产品优劣。','跨产品需考虑社区活跃度和记录时段差异。']
    matched=defaultdict(set)
    checked=a=='evidence' or f['layer']=='L3'
    if tids or a in ('themes','journey','evidence'):
        for t in tids or topics:
            sql="select id from accepted where tid=?" if checked else "select rowid from search where search match ?"
            for (i,) in db.execute(sql,(t if checked else topics[t][2],)):
                if i in data:matched[i].add(t)
        limits.append('仅统计有明确主题归属的重点核验证据，不代表全部重点记录。' if checked else '按历史主题词表全文匹配，仅是候选线索，可能漏检或误匹配。')
    sample={i for i in data if not (tids or a=='evidence') or i in matched}
    ai=a=='types' and f['layer']=='L2'
    labels={}
    if ai:
        for i,v in db.execute('select id,feedback from l2 where legal=1 and quoted=1 and json_valid(feedback)'):
            if i in sample:labels[i]=json.loads(v)
        limits.append('AI 探索样本中只统计结构及引用通过的记录，不能外推。')
    elif a=='types':limits.append('根据仓库原始标签分组，每帖一个主组；不同仓库标签规范不一。')
    if a=='journey':limits.append('根据主题映射研究阶段，不是实际行为或转化漏斗。')
    multi=ai or a in ('themes','journey','evidence')
    if multi:limits.append('同帖在同一组内去重，跨组可重复，分组数不可相加当作主帖总量。')
    period='%Y-%m-%d' if (end-start).days<46 else '%Y-%m' if (end-start).days<2200 else '%Y'
    if '按年' in q:period='%Y'
    elif '按月' in q:period='%Y-%m'
    elif '按日' in q or '按天' in q:period='%Y-%m-%d'
    cells=defaultdict(set)
    dates=defaultdict(list)
    sources=set()
    for i,(p,d,r,n,status,t) in data.items():
        dates[p].append(d)
        sources.add(r)
        if i not in sample:continue
        if a=='trend':keys=[dt.date.fromisoformat(d).strftime(period)]
        elif a=='volume':keys=['主帖']
        elif a=='types':keys=[TYPES.get(v,'未分组') for v in (labels.get(i,[]) if ai else [t])]
        elif a=='journey':keys=[topics[v][1] for v in matched[i]]
        else:keys=[v+' '+topics[v][0] for v in matched[i]]
        for label in keys:cells[label,p].add(i)
    represented=set().union(*cells.values())
    if not represented:return {'error':'没有符合条件的主题、类型或证据，无法作图。可切换为主帖数量。'}
    cats=sorted({x for x,p in cells})
    if a=='journey':cats.sort(key=lambda x:STAGES.index(x) if x in STAGES else 99)
    if a=='trend':
        limits.append('按主帖创建时间统计。产品最早与最晚可见记录之间的空档为库内零命中，范围外标为缺失。边缘区间可能不完整。')
        # Include gaps for equally spaced observations. Do not connect dates across unknown months.
        periods=[]
        cur=dt.date.fromisoformat(cats[0]+{4:'-01-01',7:'-01',10:''}[len(cats[0])])
        while True:
            periods.append(cur.strftime(period))
            if periods[-1]==cats[-1]:break
            if len(periods)>150:return {'error':'期间过多，建议缩小范围或改用按年趋势。'}
            if period=='%Y':cur=cur.replace(year=cur.year+1)
            elif period=='%Y-%m':cur=(cur+dt.timedelta(days=32)).replace(day=1)
            else:cur+=dt.timedelta(days=1)
        cats=periods
    if len(cats)*len(ps)>1200:return {'error':'图表维度过多，请缩小时间或产品范围。'}
    if a in ('themes','journey','types','evidence') and len(ps)>1 and {data[i][0] for i in represented}!=set(ps):
        return {'error':'部分产品缺少可比较的分类或主题线索。请缩小范围或查看反馈趋势。'}
    permitted=['bar','table']
    if a=='trend' and len(cats)>1:permitted+=['line']
    if len(ps)>1:
        permitted+=['grouped','heatmap']
        if not multi:permitted+=['stacked']
    if k not in permitted:
        if k in CHARTS.values():limits.append('已按数据维度改用可比较的图形。')
        k='line' if 'line' in permitted else 'heatmap' if len(ps)>3 else 'grouped' if len(ps)>1 else 'bar'
        note=''
    # Preserve distinction between zero hits and missing data.
    bounds={p:(min(ds),max(ds)) for p,ds in dates.items()}
    rows=[]
    for label in cats:
        for p in ps:
            ids=cells[label,p]
            val=len(ids)
            if not dates[p] or (a=='trend' and not bounds[p][0][:len(label)]<=label<=bounds[p][1][:len(label)]):val=None
            links=[]
            for i in sorted(ids,key=lambda x:(data[x][1],x),reverse=True):
                _,d,r,n,status,_=data[i]
                if status=='eligible' and re.fullmatch(r'[\w.-]+/[\w.-]+',r):
                    links.append(dict(date=d,url='https://github.com/'+r+'/issues/'+str(int(n))))
                    if len(links)==5:break
            rows.append(dict(label=label,product=p,value=val,details=links))
    title=('AI 探索类型' if ai else TITLES[a])
    if checked and a in ('themes','journey'):title=title.replace('线索','核验证据')
    digest=hashlib.sha256(json.dumps([VERSION,f,a,rows],sort_keys=True).encode()).hexdigest()
    coverage={p:dict(total=len(dates[p]),represented=sum(data[i][0]==p for i in represented),first=min(dates[p],default=None),last=max(dates[p],default=None)) for p in ps}
    if len(ps)>1 and a=='trend' and (len(bounds)<len(ps) or max(d[0] for d in bounds.values())>min(d[1] for d in bounds.values())):
        limits.append('各产品的记录时段缺少重叠，不能作同期对比。')
    return dict(skill=VERSION,analysis=a,kind=k,title=title,rows=rows,dataset_id=digest,version=f['version'],allowed=permitted,
                mapping={'category':'label','series':'product','measure':'value'},unit='条',aggregation='分组内去重主帖',denominator=len(sample),represented=len(represented),
                base=len(data),filters=f,sources=sorted(sources),coverage=coverage,limits=limits,explanation=note,source='GitHub Issues')

