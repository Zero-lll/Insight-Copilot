"""Shared scope and intent gate. No model can change products or dates."""
from contextlib import closing
from datetime import date, timedelta, datetime, timezone
import re, calendar
from backend.scope import Stop,period,NAMES
from backend.bounded import interval
from dual22 import agent
import sources21, analysis_skill as analysis

PATTERNS={'稳定性反馈':'稳定|可靠性|闪退|崩溃|卡死|中断|crash',
          '生成效果反馈':'生成效果|生成质量|出图质量|画质|模糊|畸变|偏色',
          '创作效率反馈':'创作效率|生成效率|出图效率|生成速度|耗时|等待时长'}

def explicit(q):
    if re.search(r'(?<!\d)(?:19|20)\d\d(?!\d)',q):
        a,b=period(q)
        if '上半年' in q:b=a[:4]+'-06-30'
        if '下半年' in q:a=b[:4]+'-07-01'
        return a,b
    m=re.search(r'(?:最近|近|过去)(?:的)?(一个月|三个月|半年|一年|1个月|3个月|6个月|12个月)',q)
    if m:
        months={'一个月':1,'三个月':3,'半年':6,'一年':12}.get(m[1]) or int(m[1][:-2])
        end=datetime.now(timezone(timedelta(hours=8))).date()
        y,k=divmod(end.year*12+end.month-1-months,12)
        start=date(y,k+1,min(end.day,calendar.monthrange(y,k+1)[1]))+timedelta(days=1)
        return start.isoformat(),end.isoformat()
    return interval(q,{}) if re.search('去年|今年|本月|上月|近一周|近七天|近三十天|近[0-9]+天',q) else None

def resolve(req):
    q=req['question']
    buttons=req.get('skill')
    if buttons is not None and buttons not in analysis.LABELS:raise ValueError()
    if buttons:q=buttons
    with closing(sources21.read(sources21.dbpath('v2'))) as db:
        bounds={p:(a,b) for p,a,b in db.execute('select product,min(day),max(day) from totals group by product')}
    picked=req.get('products',[])
    if not set(picked)<=bounds.keys():raise ValueError()
    mentioned=[p for p in bounds if re.search(NAMES.get(p,re.escape(p)),q,re.I)]
    if picked and mentioned and set(mentioned)!=set(picked):
        raise Stop('clarify','问题与已选产品不同，请先统一产品范围。')
    ps=picked or mentioned or list(bounds)
    if '两款' in q and len(ps)!=2:raise Stop('clarify','请明确选择两款要比较的产品。')
    a,b=req.get('from'),req.get('to')
    asked=explicit(q)
    if asked:
        if (a and a!=asked[0]) or (b and b!=asked[1]):
            raise Stop('clarify','时间冲突：问题指定 '+asked[0]+' 至 '+asked[1]+'，筛选为 '+(a or '不限')+' 至 '+(b or '不限')+'。请选择要使用的日期。')
        a,b=asked
    if a:a=date.fromisoformat(a).isoformat()
    if b:b=date.fromisoformat(b).isoformat()
    if a and b and a>b:raise ValueError()
    keys=[k for k,v in PATTERNS.items() if re.search(v,q,re.I)]
    label=buttons
    if not label:
        if len(keys)==1:label=keys[0]
        elif keys or re.search('竞品对比|综合对比|全面比较',q):label='竞品对比'
        elif not re.search('安装|配置|新手|工作流|提示词|编辑|痛点|关键词|检索|搜索|障碍|原因|建议|为何|为什么',q):
            if re.search('年度|按年|趋势|逐年',q):label='年度趋势'
            elif re.search('反馈量|多少|几条|总量|数量|条数|总数',q):label='反馈量对比'
    common=label not in ('反馈量对比','年度趋势') and len(ps)>1
    first=(max if common else min)(bounds[p][0] for p in ps)
    last=(min if common else max)(bounds[p][1] for p in ps)
    lo,hi=max(a or first,first),min(b or last,last)
    if lo>hi:raise Stop('clarify','所选产品在该时段没有共同记录范围，请调整日期或产品。')
    # Resolve relative expressions just once, including calendar-month boundaries.
    normalized=re.sub(r'(?:最近|近|过去)(?:的)?(一个月|三个月|半年|一年|[0-9]+个月|一周|七天|三十天|[0-9]+天)','所选时间',q)
    packet={'question':normalized,'products':ps,'from':lo,'to':hi,'version':'v2','limited':True}
    ctx=agent.prepare(packet)
    if ctx['parsed'][0]['layer']!='L1':raise Stop('clarify','在线研究仅支持主帖库。')
    return packet,ctx,label
