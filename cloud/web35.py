"""Read-only V3 gateway for the approved CloudBase bundle. No local replay files."""
import json,threading,uuid,os
from v3.provider44 import Transport
import hy_agent as hy
import research_private as legacy
import topic_evidence as topics
from v3.research import Research
from v3.evidence_report import investigate
from v3.semantic35 import TERMS

CLAIMS={'遮罩编辑':'遮罩编辑或局部重绘实际失败、结果异常','创作效率':'排队等待或实际生成耗时过长',
        '提示词':'提示词复用或提示词控制实际受阻','生成质量':'生成结果失真、模糊或出现伪影'}
ready=threading.Event()
engine=None

def boot():
    global engine
    legacy.init()
    engine=Research()
    ready.set()

def public_projection(result,provider='混元'):
    # Do not deliver screened private snippets to visitors, even through Markdown.
    refs=result['ev']
    for e in refs:
        e['quality']=provider+'片段判断 · 需复核'
        e['quote']=provider+'判为「'+e['label']+'」，请在 GitHub 原帖核实语境。'
    result['hosted']=result['hosted'].replace('混元',provider)
    result['parts']=[[title,refs[ids[0]]['quote'] if ids else text,ids] for title,text,ids in result['parts']]
    return result

def judge(base,kind,client,network,deepseek=False):
    if deepseek and not deepseek_enabled():return None
    if not hy.enabled() or not hy.slots.acquire(False):return None
    task=dict(job=str(uuid.uuid4()),visitor_hash=client,net_hash=network)
    booked=False
    state='fallback'
    usage=[0,0]
    try:
        booked=hy.budget(task,'reserve',usage)
        if not booked:return None
        transport=Transport(os.environ['IC_DEEPSEEK_KEY']) if deepseek else hy.chat
        attempts=0
        def metered(messages,counts):
            nonlocal attempts
            if attempts>=2:raise RuntimeError('call limit')
            attempts+=1
            try:return transport(messages,counts)
            finally:usage[:]=counts
        result,trace=investigate(engine,base,kind,'核对'+kind+'障碍的支持证据及反例',CLAIMS[kind],metered)
        metrics=result['audit']['metrics']
        if not metrics['有效判读']:return None
        if not metrics['未判'] and not any(row.get('error') or row.get('retrieval_error') for row in trace['log']):
            state='ok'
        provider='DeepSeek' if deepseek else '混元'
        result['verification45']=dict(provider=provider,tokens=usage[:],ms=trace['ms'],
            rounds=[dict(selected=len(x['docs']),judged=sum(v!='?' for _,v in x['rows']),
                         added=sum(v in ('S','C') for _,v in x['rows']),error=bool(x.get('error') or x.get('retrieval_error')))
                    for x in trace['log']])
        return public_projection(result,provider)
    except Exception:
        return None
    finally:
        if booked:
            try:hy.budget(task,state,usage)
            except Exception:pass
        hy.slots.release()

def deepseek_enabled():
    return hy.enabled() and bool(os.getenv('IC_DEEPSEEK_KEY','').strip())

def dynamic(req,client,network,deepseek=False):
    # No reservation for SQL, fixed methods or a single valid tool.
    task=dict(job=str(uuid.uuid4()),visitor_hash=client,net_hash=network)
    booked=False
    state='fallback'
    usage=[0,0]
    transport=None
    attempts=0
    def choose(messages,counts,tools):
        nonlocal booked,transport,attempts
        if not tools or attempts>=2:raise RuntimeError('tool limit')
        attempts+=1
        if deepseek and transport is None:
            if not deepseek_enabled():raise RuntimeError('unavailable')
            transport=Transport(os.environ['IC_DEEPSEEK_KEY'])
        if not booked:
            if not hy.enabled() or not hy.slots.acquire(False):raise RuntimeError('unavailable')
            try:
                booked=hy.budget(task,'reserve',usage)
                if not booked:raise RuntimeError('limit')
            finally:
                if not booked:hy.slots.release()
        try:return (transport if deepseek else hy.chat)(messages,counts,tools)
        finally:usage[:]=counts
    try:
        result=engine.run(req,arm='live',selector=(choose,'DeepSeek' if deepseek else '混元'))
        if not result.get('dispatch',{}).get('error'):state='ok'
        return result
    finally:
        if booked:
            try:hy.budget(task,state,usage)
            except Exception:pass
            finally:hy.slots.release()

def handle(req,client,network,preview):
    if not ready.wait(15):raise RuntimeError()
    mode=req.pop('model','off')
    if mode not in ('off','agent','deepseek','standard','deep','verify','dsverify'):raise ValueError()
    if set(req)-{'question','products','from','to','skill','method'}:raise ValueError()
    if preview:return engine.run(req,arm='live',preview=True)
    if mode in ('agent','deepseek'):return dynamic(req,client,network,mode=='deepseek')
    if mode in ('standard','deep') and not req.get('skill') and hy.enabled():
        engine.run(req,arm='live',preview=True)
        old=dict(req,ai=True,depth=mode)
        old.pop('method',None)
        try:return legacy.run(old,client,network)
        except Exception:pass
    report=engine.run(req,arm='live')
    report['hosted']='在线研究 · 统计与证据检索'
    if mode!='off' and not req.get('skill'):
        kind=topics.topic(req['question'])
        if mode in ('verify','dsverify') and kind in TERMS and report.get('profile'):
            result=judge(report,kind,client,network,mode=='dsverify')
            if result:return result
        report['hosted']=('证据核验支持遮罩、效率、提示词与画质主题 · 已保留基础研究'
                         if mode in ('verify','dsverify') and kind not in TERMS else 'AI 未完成或不适用 · 已保留基础研究')
    return report

def workspace(req,client,network,preview):
    result=handle(req,client,network,preview)
    if not preview and not result.get('verification45') and result.get('profile') and result.get('audit'):
        from v3.review39 import attach
        from v3.methods40 import method
        try:
            attach(result,engine)
            if result.get('review39'):result['method40']=method(result)
        except (KeyError,TypeError,ValueError,IndexError):
            result.pop('review39',None)
            result.setdefault('activities',[]).append('明细未通过核验，保留原报告')
    return result
