"""Production model boundary. Only fixed tool names and anonymous aggregate counts leave the planner."""
import re
from .router33 import AutoPlanner, CROSS, GAP, IDEA, COUNTER, STATUS, TREND, ALERT, EVENT

class AggregatePlanner(AutoPlanner):
    def __init__(self,chat,provider):
        super().__init__(chat)
        self.provider=provider

    def prepare(self,goal,cut,ps,data):
        super().prepare(goal,cut,ps,data)
        # Explicit sequencing is a constraint, never send the raw instruction to the model.
        self.order=[]
        for a,b in re.findall(r'(?:先|优先)(?:检查|核对|查找|检索|核查)?(补查|补证|反例|证据缺口|弱侧)[^。！？]{0,20}?(?:再|然后)(?:看|检查|核对|查找|检索|核查)?(补查|补证|反例|证据缺口|弱侧)',goal):
            x,y=[COUNTER if w=='反例' else GAP for w in (a,b)]
            if x!=y and x in self.todo and y in self.todo:self.order=[x,y]

    def choose(self,goal,scope,summary,options):
        # Rebuild, never redact a serialized report. No free text, product names, dates or IDs.
        coverage=[list(v) for v in scope['各侧覆盖'].values()]
        if not all(len(v)==2 and all(type(n)==int and n>=0 for n in v) for v in coverage):
            raise ValueError('unexpected aggregate')
        stats={}
        for tool,x in summary.items():
            if tool==CROSS:values=[row[-2:] for row in x]
            elif tool==GAP:values=[[len(x['弱侧']),x['新增待查']]]
            elif tool==TREND:values=[[v['月数'],v['峰值']] for v in x.values()]
            elif tool==STATUS:values=[[sum(x.values())]]
            elif tool==EVENT:values=[row[-2:] for row in x]
            elif tool==ALERT:values=[[len(x) if isinstance(x,dict) else 0]]
            else:values=[]
            stats[tool]=[[n if type(n)==int else None for n in pair] for pair in values]
        return super().choose('按证据缺口选择下一步，先检查反例再提出建议。任务类别：'+'、'.join(self.todo),
            {'各侧可检索与命中':coverage},stats,options)

    def select(self,goal,scope,results,options):
        pending=set(self.todo)-results.keys()
        if self.order and set(self.order)<=pending and not pending.intersection((EVENT,CROSS,TREND,ALERT)):
            if self.order[0] not in options:raise ValueError('dependency')
            self.actual.append('指定顺序')
            return self.order[0]
        # For open opportunity research allow one discretionary check before recommending.
        # A model may omit this optional step, never a required one.
        if (self.chat and not self.degraded and self.route=='agent' and IDEA in self.todo
            and COUNTER not in self.todo and IDEA not in results and len(self.calls)<2
            and set(self.todo)-results.keys()<={IDEA,STATUS} and COUNTER in options):
            try:
                chosen=self.choose(goal,scope,results,{k:options[k] for k in (COUNTER,IDEA)})
                if chosen==COUNTER:self.todo.insert(self.todo.index(IDEA),COUNTER)
                self.actual.append('混元')
                return chosen
            except Exception as ex:
                self.error=type(ex).__name__
                self.degraded=True
        return super().select(goal,scope,results,options)

    def attach(self,r):
        r=super().attach(r)
        d=r['dispatch']
        d['selected_by']=[self.provider if x=='混元' else x for x in self.actual]
        d['provider']=self.provider if self.calls else None
        d['decisions']=[{'available':x['options'],'selected':x.get('choice'),'ms':x['ms']} for x in self.calls]
        r['hosted']=r['hosted'].replace('混元',self.provider)
        r['activities']=[s.replace('混元选择',self.provider+'选择') if s.startswith('混元选择') else
            s.replace('混元 · ',self.provider+' · ') if s.startswith('混元 · ') else s for s in r['activities']]
        r['plan']['version']='4.3'
        return r
