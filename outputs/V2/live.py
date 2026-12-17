"""Local live mode. Scope, citations, trace and budget are controlled by the server."""
from backend.engine import research
from lab.adapter import synthesize
from gateway import bill,BudgetError
import re,time
def research_live(question,products,emit,cancel,task_id,context=None):
    if not re.fullmatch('[0-9a-f]{32}',task_id):raise ValueError('任务标识异常')
    k=('live-v21-' if context else 'live-')+task_id
    start=time.monotonic()
    r=research(question,products,emit,'B4',cancel=cancel,context=context)
    if r['status']!='completed':return r
    def progress(status,summary):
        emit(dict(tool='synthesis',args={},status=status,summary=summary,seconds=time.monotonic()-start))
    if cancel.is_set():return dict(status='cancelled',answer='任务已取消。')
    progress('running','根据核验材料整理研究发现')
    try:
        z=synthesize(question,r,k,dbpath=context['path']) if context else synthesize(question,r,k)
        blocked=z.get('validation',{}).get('blocked',[])
        if any(x=='status' or x.startswith('invalid_') for x in blocked):
            progress('stopped','生成状态冲突或格式异常，停止交付')
            z=dict(status='insufficient',answer='模型未确认可交付的研究结论。请检查研究范围或改用历史案例。',validation={'blocked':blocked})
        elif z.get('origin')=='verified_local_fallback':
            z['limits']=['模型结果未通过程序核验，本报告回退到本地规则摘要。']+z['limits']
            progress('completed','已回退至本地核验摘要')
        elif z.get('origin')=='model':
            body=z['answer']
            z['findings']=[r['findings'][0],body]+[f for f in z['findings'] if f!=body]
            z['limits']=list(dict.fromkeys(z['limits']+r['limits']))
            progress('completed','已核验统计字段及原文链接，语义仍需复核')
        z['method']=r['method']
    except BudgetError:
        z=dict(status='quota',answer='研究额度已用完，请查看历史案例。')
    except Exception:
        z=dict(status='failed',answer='生成服务不可用或材料未通过外发检查，请缩小范围或浏览历史案例。')
    b=bill(k)
    if cancel.is_set() or time.monotonic()-start>=90:z=dict(status='cancelled',answer='任务已停止。')
    z.update(tokens=int(b['inp']+b['out']),cost=b['cost'],elapsed=time.monotonic()-start)
    return z
