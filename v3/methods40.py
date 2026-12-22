"""Read-only research methods on top of the existing validated report tables."""
from datetime import date, timedelta
from .strategy import anomaly_detection

METHODS={
    'compare':('竞品差异','同主题逐款计算，缺少一侧时保留线索，不做体验排名。','对照两侧原帖，分开记录功能建议、环境差异和实际障碍。'),
    'change':('更新前后','以分界日计入后窗，每侧等长且最多 90 天。日期不代表用户版本。','检查发布记录与使用版本，固定工作流和环境复现，再判断变化原因。'),
    'signal':('异常趋势','最近完整月与前三月对照，逐月扫描。各月至少 10 条分母，增量至少 3 条、达到基线 1.5 倍且提及率上升。','对照异常月与前三个月的同类主帖，排查重复提交、版本及插件变动。')
}

def method(r):
    a=r.get('review39')
    if not a:return
    tables={t.split(' · ')[0]:rows for t,h,rows in r.get('tables',[])}
    ps=a['products']
    facts=[]
    if '更新前后' in tables:
        key='change'
        for p in ps:
            before,after=[row for row in tables['更新前后'] if row[0]==p]
            _,lo,end,x,m=before
            _,start,hi,y,n=after
            if lo>end or date.fromisoformat(end)+timedelta(days=1)!=date.fromisoformat(start):
                raise ValueError('discontinuous windows')
            if any(type(z)!=int or z<0 for z in (m,n)) or any(d and (type(v)!=int or not 0<=v<=d) for v,d in [(x,m),(y,n)]):
                raise ValueError('counts')
            if (date.fromisoformat(end)-date.fromisoformat(lo))!=(date.fromisoformat(hi)-date.fromisoformat(start)):
                raise ValueError('unequal windows')
            if not m or not n:
                facts.append(p+' 缺少可检索分母，暂不比较。')
                continue
            facts.append(f'{p}　{lo} 至 {end} 为 {x}/{m}，{start} 至 {hi} 为 {y}/{n}。后减前 {100*(y/n-x/m):+.2f} 个百分点。')
    elif '月度明细' in tables:
        key='signal'
        for p in ps:
            seq=[dict(month=m,n=n,den=d,full=flag=='完整月') for name,m,n,d,_,flag in tables['月度明细'] if name==p]
            spans=sum(all(x['full'] and x['den']>=10 for x in seq[i-3:i+1]) for i in range(3,len(seq)))
            hit=anomaly_detection({p:seq},True).get(p)
            if hit:
                facts.append(f"{p}　{spans} 个可比窗口中增量最大的是 {hit['month']}，命中 {hit['n']} 条，前三月月均 {hit['baseline']} 条。")
            else:
                facts.append(p+(f'　{spans} 个可比窗口均未触发增长条件。' if spans else '　不足四个连续且分母达标的完整月，暂不能判断。'))
    elif len(ps)>1:
        key='compare'
        for t in dict.fromkeys(c['topic'] for c in a['cells']):
            group=[c for c in a['cells'] if c['topic']==t]
            status=('覆盖不足' if any(not c['den'] for c in group) else '共同提及' if all(c['n'] for c in group)
                    else '部分产品提及' if any(c['n'] for c in group) else '无命中')
            facts.append(t+' · '+status+'　'+'，'.join(f"{c['product']} {c['n']}/{c['den']}" for c in group))
    else:return
    title,rule,check=METHODS[key]
    return dict(id=key,version='4.0',name=title,rule=rule,facts=facts,verify=check)
