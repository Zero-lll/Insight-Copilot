"""Offline contract comparison: identical evidence and budgets. No LLM."""
from pathlib import Path
import sys,json,platform,datetime,time,math,hashlib
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from v3 import fixture41 as fixture
from v3.router33 import AutoPlanner,Planner,CROSS,EVENT,COUNTER,STATUS,GAP,IDEA
P=['InvokeAI','ComfyUI']
Q='对比工作流子主题差异，核查反例、状态并提出建议'
TASKS=[
 ('count','主帖数量',[],P),
 ('pair','对比工作流子主题差异',[CROSS],P),
 ('period','分析工作流更新前后差异，以2025-07-01为界',[EVENT],P[:1]),
 ('thin','对比模型配置子主题差异，补查弱侧、反例和状态并提出建议',[CROSS,GAP,COUNTER,STATUS,IDEA],P),
 *[(case,Q,[CROSS,COUNTER,STATUS,IDEA],P) for case in ['normal','repeat','illegal','budget']]]
def run(e,arm,case,q,required,products):
    def transport(messages,usage,tools):
        names=[t['function']['name'] for t in tools]
        chosen=names[-1]
        if case=='illegal':chosen='write_database'
        if case=='repeat':chosen=CROSS
        if case=='budget':usage[0]+=20001
        return {'tool_calls':[{'function':{'name':chosen,'arguments':'{}'}}]}
    planner=Planner() if arm=='fixed' else AutoPlanner(transport if arm=='mock' else None)
    req={'question':q,'products':products,'from':'2025-01-01','to':'2025-12-31'}
    start=time.perf_counter()
    r=e.planned(req,planner,q) if required else e.run(req,'live')
    elapsed=round(1000*(time.perf_counter()-start),3)
    tools=[x['tool'] for x in planner.trace] if required else ['sql_count']
    expected_error=arm=='mock' and case in ('repeat','illegal','budget')
    with e.read() as db:
        valid=all(db.execute("select count(*) from l1 where product=? and url=? and created_at=?",(x['product'],x['url'],x['day'])).fetchone()[0]==1 and x['product'] in products for x in r['ev'])
    facts=r['counts']=={p:6 for p in products} and r['audit']['metrics']['可检索']==sum(5 if p==P[0] else 6 for p in products)
    if case=='period':facts = r['counts']=={P[0]:2} and r['audit']['metrics']['可检索']==2 and any(t.startswith('更新前后') and [[x[-2],x[-1]] for x in rows]==[[1,1],[1,1]] for t,_,rows in r['tables'])
    if case=='thin':facts &= r['audit']['grade'] in ('个案展示','证据不足')
    if case in ('pair','normal','repeat','illegal','budget'):
        facts &= [x[2:4] for x in r['audit']['rows']]==[[5,4],[6,4]]
    if case=='thin':facts &= [x[2:4] for x in r['audit']['rows']]==[[5,0],[6,1]]
    if required:valid &= bool(r['ev']) and all(r['scope']['from']<=x['day']<=r['scope']['to'] for x in r['ev'])
    passed=valid and facts and not set(required)-set(tools) and len(set(tools))==len(tools)<=8 and bool(planner.error)==expected_error
    return dict(case=case,question=q,products=products,required=required,tools=tools,ms=elapsed,
        evidence=[x["number"] for x in r["ev"]],scope=r['counts'],grade=r['audit']['grade'],valid=valid,facts=facts,contract=passed,
        fallback=bool(planner.error),error=planner.error,simulated=len(planner.calls))
def main():
    e,_,_=fixture.build()
    output=dict(date=str(datetime.date.today()),python=platform.python_version(),os=sys.platform,
        version=fixture.VERSION,fixture_sha=hashlib.sha256(Path(fixture.__file__).read_bytes().replace(b'\r\n',b'\n')).hexdigest(),
        window=['2025-01-01','2025-12-31'],model=None,requests=0,skipped=0,arms={})
    # Warm the common read path. Alternate order to reduce first-use bias.
    e.run({'question':'主帖数量','products':P},'live')
    groups=['fixed','route','mock']
    for i,task in enumerate(TASKS):
        for arm in groups[i%3:]+groups[:i%3]:
            output['arms'].setdefault(arm,dict(rows=[]))['rows'].append(run(e,arm,*task))
    for g in output['arms'].values():
        rows=g['rows'];n=len(rows);ok=sum(r['contract'] for r in rows)
        g.update(n=n,passed=ok,failed=n-ok,tools=sum(len(r['tools']) for r in rows),
          simulated=sum(r['simulated'] for r in rows),fallback=sum(r['fallback'] for r in rows),
          natural_contracts=sum(r['contract'] for r in rows[:5]),natural_n=5,
          steps_per_contract=sum(len(r['tools']) for r in rows)/ok if ok else None,
          p95_ms=sorted(r['ms'] for r in rows)[math.ceil(.95*n)-1],quality=None)
    return output
if __name__=='__main__':print(json.dumps(main(),ensure_ascii=False,indent=2))
