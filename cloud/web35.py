"""Read-only V3 gateway for the approved CloudBase bundle. No local replay files."""
import json,threading,uuid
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

def public_projection(result):
    # Do not deliver screened private snippets to visitors, even through Markdown.
    refs=result['ev']
    for e in refs:e['quote']='混元判为「'+e['label']+'」，请在 GitHub 原帖核实语境。'
    result['parts']=[[title,refs[ids[0]]['quote'] if ids else text,ids] for title,text,ids in result['parts']]
    return result

def judge(base,kind,client,network):
    if not hy.enabled() or not hy.slots.acquire(False):return None
    task=dict(job=str(uuid.uuid4()),visitor_hash=client,net_hash=network)
    booked=False
    state='fallback'
    usage=[0,0]
    try:
        booked=hy.budget(task,'reserve',usage)
        if not booked:return None
        def metered(messages,counts):
            try:return hy.chat(messages,counts)
            finally:usage[:]=counts
        result,trace=investigate(engine,base,kind,'核对'+kind+'障碍的支持证据及反例',CLAIMS[kind],metered)
        if any(row.get('error') for row in trace['log']):return None
        state='ok'
        return public_projection(result)
    except Exception:
        return None
    finally:
        if booked:
            try:hy.budget(task,state,usage)
            except Exception:pass
        hy.slots.release()

def handle(req,client,network,preview):
    if not ready.wait(15):raise RuntimeError()
    mode=req.pop('model','off')
    if mode not in ('off','standard','deep','verify'):raise ValueError()
    if set(req)-{'question','products','from','to','skill','method'}:raise ValueError()
    if preview:return engine.run(req,arm='live',preview=True)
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
        if mode=='verify' and kind in TERMS and report.get('profile'):
            result=judge(report,kind,client,network)
            if result:return result
        report['hosted']=('证据核验支持遮罩、效率、提示词与画质主题 · 已保留基础研究'
                         if mode=='verify' and kind not in TERMS else 'AI 未完成或不适用 · 已保留基础研究')
    return report
