"""Read-only V3 gateway for the approved CloudBase bundle. No local replay files."""
import json,threading,uuid,os,re,time,copy
import semantic_reader as reader
from v3.provider44 import Transport
import hy_agent as hy
import research_private as legacy
import topic_evidence as topics
from v3.research import Research,route
from v3.strategy import decide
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

def strategy(req,mode):
    q=req.get('question','')
    if not isinstance(q,str):raise ValueError()
    kind=topics.topic(q)
    if req.get('skill') or req.get('method') in ('快速统计','反馈检索'):return 'basic',kind
    if mode in ('verify','dsverify'):return 'verify',kind
    if mode in ('standard','deep'):return mode,kind
    evidence=re.search('核验|核实|补证|反例|证据|举例|是否真的',q)
    if not evidence and route(q)=='快速统计':return 'basic',kind
    if kind in TERMS and (evidence or re.search('痛点|失败|受阻|障碍|异常|失真|模糊|缓慢|排队|耗时|问题|困难|为何|为什么|对比|比较|如何|分析|需求|验证|补查|原因',q)):
        return 'verify',kind
    if mode=='agent' and kind in reader.NEED:
        if re.search('深入|深度|综合|根因|补查|反例|多维|交叉|优先级',q):return 'deep',kind
        if re.search('标准研究|需求|痛点|障碍|困难|原因|如何|为何|建议|为什么|差异|分析',q):return 'standard',kind
    return 'tools',kind

def enrich(base,kind,depth,chat,remaining):
    # Keep the validated report and its citation offsets intact on partial failure.
    draft=copy.deepcopy(base)
    reader.analyze(draft,kind,base['ev'],depth,chat,[0,0],time.monotonic()+44,max_batches=remaining)
    stats=draft['semantic']
    if not stats['classified']:return False
    # Reuse a source across tools without renumbering existing citations.
    positions={e['url']:i for i,e in enumerate(base['ev'])}
    refs=[]
    for e in draft['ev']:
        if e['url'] in positions and base['ev'][positions[e['url']]]['product']!=e['product']:
            return False
    for e in draft['ev']:
        i=positions.setdefault(e['url'],len(base['ev']))
        if i==len(base['ev']):
            base['ev'].append(e)
        else:
            old=base['ev'][i]
            base['ev'][i]=dict(old,quote=old['quote']+' ｜ '+e['quote'])
        refs.append(i)
    for title,body,ids in draft['parts']:
        if title not in ('研究范围','样本差异'):
            base['parts'].append([title,body,list(dict.fromkeys(refs[i] for i in ids))])
    base['semantic']=stats
    base['plots']=draft['plots']
    base['activities']=draft['activities']
    base['limits']=draft['limits']
    title='深入分析' if depth=='deep' else '主题分析'
    base['hosted']='混元 Agent · '+title+(' · 部分未完成' if stats['failed'] else '')
    base['summary']+=f" 混元有效判读 {stats['classified']} 条，其中 {stats['related']} 条涉及{kind}。"
    a=base['audit']
    for row in a['rows']:
        row[4:]=[stats['by_product'][row[0]],sum(stats['groups'][row[0]].values()),sum(e['product']==row[0] for e in base['ev'])]
    a['metrics'].update(实际提交=stats['submitted'],有效判读=stats['classified'],相关=stats['related'],缓存=stats['cached'],
        无关=stats['off_topic'],不确定=stats['uncertain'],未完成=stats['failed'],报告引用=len(base['ev']))
    return True

def dynamic(req,client,network,deepseek=False,depth='tools',kind=None):
    # No reservation for SQL, fixed methods or a single valid tool.
    task=dict(job=str(uuid.uuid4()),visitor_hash=client,net_hash=network)
    booked=False
    state='fallback'
    usage=[0,0]
    transport=None
    attempts=0
    lock=threading.Lock()
    def request(messages,counts,tools=None):
        nonlocal booked,transport,attempts
        with lock:
            if attempts>=2 or (deepseek and not tools):raise RuntimeError('tool limit')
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
        before=counts[:]
        try:
            if tools:return (transport if deepseek else hy.chat)(messages,counts,tools)
            return hy.chat(messages,counts)
        finally:
            with lock:
                for i in (0,1):usage[i]+=counts[i]-before[i]
    try:
        result=engine.run(req,arm='live',selector=(request,'DeepSeek' if deepseek else '混元'))
        failed=result.get('dispatch',{}).get('error')
        if not failed:state='ok'
        if depth in ('standard','deep') and not failed and result.get('profile') and attempts<2 and not getattr(engine,'fixture',False):
            try:
                if not enrich(result,kind,depth,request,2-attempts) or result['semantic']['failed']:
                    state='fallback'
            except Exception:
                state='fallback'
            if state=='fallback' and not result.get('semantic'):
                result['activities'].append('没有可用的片段判读，保留统计与检索结果')
                result['hosted']='片段判读未完成 · 已保留原报告'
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
    depth,kind=strategy(req,mode) if mode!='off' else ('basic',None)
    q=req.get('question','')
    if depth in ('standard','deep','verify') and kind and req.get('method','auto')=='auto' and route(q)=='反馈检索' and not decide(q,kind):
        req=dict(req,method='综合研究')
    if preview:
        data=engine.run(req,arm='live',preview=True)
        data['approach']={'standard':'主题分析','deep':'深入分析','verify':'核验证据','tools':'按需选工具','basic':'基础研究'}[depth]
        return data
    if depth in ('tools','standard','deep'):
        return dynamic(req,client,network,mode=='deepseek',depth,kind)
    report=engine.run(req,arm='live')
    report['hosted']='基础研究 · 统计与证据检索'
    if depth=='verify':
        if kind in TERMS and report.get('profile'):
            result=judge(report,kind,client,network,mode in ('deepseek','dsverify'))
            if result:return result
        report['hosted']='证据核验未完成或不适用 · 已保留基础研究'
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
