"""Goal-based selection. No access to experiment ids, score keys or user credentials."""
import re
from .planner import Planner, TOOLS
from .strategy import TEMPORAL, evidence_gap_check

TREND, ALERT, CROSS, GAP, COUNTER, STATUS, EVENT, IDEA = TOOLS
LABELS={'sql':'直接统计','workflow':'标准研究流程','agent':'动态研究'}

def route_scope(q, multi, cut):
    wants=lambda pat: bool(re.search(pat,q))
    spike=wants('异常|突增|激增|暴增|突升|突降|增长原因')
    trend=spike or wants(TEMPORAL) and (not cut or wants('按月|环比|月度'))
    investigate=wants('反例|原因|为什么|为何|解释|根因|排查|诊断|归因')
    opportunity=wants('机会|建议|方案|下一步|验证方法|如何改善')
    gap=wants('弱侧|证据缺口|补查|补证|证据不足')
    state=wants('状态|已解决|修复|维护者|关闭|未解决')
    dims=wants('子主题|细分|交叉|差异|痛点|障碍')
    cross=multi and (dims or not (trend or cut))
    goals=[t for t,yes in [(EVENT,cut),(CROSS,cross),(TREND,trend),(ALERT,spike),
             (GAP,gap),(COUNTER,investigate),(STATUS,state),(IDEA,opportunity)] if yes]
    complex_task=(investigate or opportunity or (spike and (cross or cut)))
    if complex_task:route='agent'
    elif not goals or goals==[TREND]:route='sql'
    else:route='workflow'
    return route,goals

class AutoPlanner(Planner):
    def prepare(self,goal,cut,ps,data):
        self.route,self.todo=route_scope(goal,len(ps)>1,cut)
        if len(ps)>1 and CROSS in self.todo and evidence_gap_check(data) and GAP not in self.todo:
            self.todo.insert(self.todo.index(CROSS)+1,GAP)
        self.actual=[]
        self.degraded=False

    def select(self,goal,scope,results,options):
        left=[k for k in self.todo if k not in results]
        if not left:
            self.stop='目标已完成'
            return 'finish'
        # Compute denominators and dependent checks first. Status must include all added sources.
        first=[k for k in left if k in (EVENT,CROSS,TREND,ALERT)]
        if first:valid=first[:1]
        else:
            valid=[k for k in left if k!=STATUS] or [STATUS]
            if GAP in valid and IDEA in valid:valid.remove(IDEA)
        if not set(valid)<=options.keys():raise ValueError('unavailable dependency')
        key=valid[0]
        source='本地'
        if self.route=='agent' and len(valid)>1 and self.chat and not self.degraded and len(self.calls)<2:
            try:
                key=self.choose(goal,scope,dict(results),{k:options[k] for k in valid})
                source='混元'
            except Exception as ex:
                # Recover at the current step. Never replay completed tools.
                self.error=type(ex).__name__
                self.degraded=True
        self.actual.append(source)
        return key

    def attach(self,r):
        super().attach(r)
        if not hasattr(self,'actual') or not self.trace:return r
        used='混元' in self.actual
        mode=self.route
        label=LABELS[mode]
        if self.error:label+=' · 调度失败，已降级'
        elif used:label+=' · 混元选工具'
        elif mode=='agent':label+=' · 本地规则，未调用模型'
        else:label+=' · 未调用模型'
        r['dispatch'].update(mode=mode,selected_by=self.actual,requested=self.todo)
        r['hosted']=label
        r['plan']['version']='V3.3'
        r['activities']=[s for s in r['activities'] if not s.startswith(('固定执行 · ','混元选择 · '))]
        if not self.error or self.degraded:
            r['activities'][3:3]=[a+' · '+TOOLS[t['tool']].split('，')[0] for a,t in zip(self.actual,self.trace)]
        return r
