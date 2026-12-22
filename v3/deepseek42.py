"""Opt-in local run. Only the fixed, synthetic workflow task may cross the network."""
from pathlib import Path
import http.client,json,time
from . import fixture41,semantic35
from .router33 import AutoPlanner

MODEL='deepseek-v4.1-flash'
GOAL='对比工作流子主题差异，核查反例、状态并提出建议'
PRODUCTS=['InvokeAI','ComfyUI']
CLAIM='实际保存工作流时失败，或保存后重新打开无法恢复。仅导入和复用参数问题不计。'
# Synthetic author expectations, never placed in model messages.
EXPECTED={1:'S',2:'C',3:'U',4:'S',6:'N',7:'S',8:'C',9:'N'}

class Meter:
    def __init__(self,path):
        config=dict(line.split('=',1) for line in Path(path).read_text('utf-8-sig').splitlines()
                    if line.startswith(('CLOSEAI_API_KEY=','CLOSEAI_BASE_URL=')))
        if config.get('CLOSEAI_BASE_URL','').strip('" ').rstrip('/')!='https://api.openai-proxy.org/v1':
            raise ValueError('endpoint')
        self.key=config['CLOSEAI_API_KEY'].strip('" ')
        self.records=[]
        self.reserve=0
    def __call__(self,messages,usage,tools=None):
        body=dict(model=MODEL,temperature=0,stream=False,max_tokens=240 if tools else 700,messages=messages)
        if tools:body.update(tools=tools,tool_choice='auto')
        else:body.update(response_format={'type':'json_object'})
        data=json.dumps(body,ensure_ascii=False).encode()
        # Prior user-confirmed USD/M list prices. Conservative bytes + envelope, CNY 10/USD.
        bound=((len(data)+1024)*.31+body['max_tokens']*1.22)*10/1e6
        if len(data)>12000 or len(self.records)>=3 or self.reserve+bound>=3:
            raise ValueError('limit')
        self.reserve+=bound
        entry=dict(kind='planner' if tools else 'review',reserved_cny=bound)
        self.records.append(entry)
        start=time.monotonic()
        conn=http.client.HTTPSConnection('api.openai-proxy.org',timeout=18)
        try:
            conn.request('POST','/v1/chat/completions',data,{'Authorization':'Bearer '+self.key,'Content-Type':'application/json'})
            response=conn.getresponse()
            entry['http']=response.status
            if response.status!=200:raise RuntimeError('provider')
            obj=json.load(response)
            a,b=(int(obj['usage'][k]) for k in ('prompt_tokens','completion_tokens'))
            usage[0]+=a;usage[1]+=b
            entry.update(tokens=[a,b],estimated_cny=(.31*a+1.22*b)*10/1e6)
            return obj['choices'][0]['message']
        finally:
            conn.close()
            entry['ms']=round(1000*(time.monotonic()-start))

def run(engine,chat):
    if not getattr(engine,'fixture',None):raise ValueError('synthetic only')
    scope=dict(products=PRODUCTS,question=GOAL,to='2025-12-31',**{'from':'2025-01-01'})
    planner=AutoPlanner(chat)
    report=engine.planned(scope,planner,GOAL)
    docs=[]
    with engine.read() as db:
        for p in PRODUCTS:
            for i,body,day,url in db.execute("""select number,body,created_at,url from l1
                where disposition='eligible' and product=? and title like 'workflow %' order by number""",(p,)):
                if i not in EXPECTED or (p,body)!=(fixture41.ROWS[i-1][0],fixture41.ROWS[i-1][3]) or semantic35.RISK.search(body):
                    raise ValueError('scope')
                docs.append(dict(product=p,number=i,lines=[body],day=day,url=url))
    if {d['number'] for d in docs}!=EXPECTED.keys():raise ValueError('pool')
    request=dict(研究目标=GOAL,待核主张=CLAIM,产品=list(enumerate(PRODUCTS,1)),可选搜索方向=[],
        材料=[[i,d['product'],[[1,d['lines'][0]]]] for i,d in enumerate(docs,1)])
    usage=[0,0]
    rows,_=semantic35.request_rows(chat,usage,request,docs,PRODUCTS,[])
    predictions={d['number']:label for d,(_,label) in zip(docs,rows)}
    if not any(v!='?' for v in predictions.values()):raise ValueError('no judgments')
    summary=[]
    for p in PRODUCTS:
        relevant=[predictions[d['number']] for d in docs if d['product']==p]
        summary.append(f"{p} 支持 {relevant.count('S')} 条，反例 {relevant.count('C')} 条")
    report['summary']='DeepSeek 样例判读 · '+'；'.join(summary)+'。仅针对保存与恢复，不能给产品排名。'
    report['parts']=[['核验主张',CLAIM,[]]]
    report['ev']=[]
    for d,(line,label) in zip(docs,rows):
        if label not in ('S','C'):continue
        title=d['product']+' · '+semantic35.DIRECTIONS[label]
        report['parts'].append([title,d['lines'][line-1],[len(report['ev'])]])
        report['ev'].append(dict(product=d['product'],number=d['number'],url=d['url'],day=d['day'],
            label=title,quote=d['lines'][line-1],quality='合成片段 · 方向待复核'))
    report.pop('card',None)
    report.pop('idea',None)
    report['test']='按相同插件与版本验证保存、关闭、重新打开。'
    report['sampleReplay']=True
    dispatch=report['dispatch']
    dispatch['selected_by']=['DeepSeek' if x=='混元' else x for x in dispatch.get('selected_by',[])]
    dispatch['review_tokens']=usage
    report['hosted']='合成题实测回放 · DeepSeek V4.1 Flash · '+('本地调度回退' if planner.error else '工具调度与片段判读')
    report['activities']=[x.replace('混元','DeepSeek') for x in report['activities']]+['核对合成帖号、行号与方向']
    audit=report['audit']
    audit.update(grade='合成样例观察',advice='模型方向未经人工核验，规则命中与判读结果分别统计。')
    for row in audit['rows']:
        labels=[predictions[d['number']] for d in docs if d['product']==row[0]]
        n=labels.count('S')+labels.count('C')
        row[4:]=[len(labels)-labels.count('?'),n,n]
    labels=list(predictions.values())
    audit['metrics'].update(选入=len(docs),实际提交=len(docs),有效判读=len(docs)-labels.count('?'),相关=len(report['ev']),
        无关=labels.count('N'),不确定=labels.count('U'),未完成=labels.count('?'),报告引用=len(report['ev']),**{'AI 直接引用':len(report['ev'])})
    return report,dict(model=MODEL,predictions=predictions,correct=sum(v==EXPECTED[i] for i,v in predictions.items()),
        n=len(EXPECTED),tools=dispatch['tools'],selection=dispatch['selected_by'],error=planner.error)

if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser(description='仅限合成任务，最多三次实际模型调用。')
    parser.add_argument('--env-file',type=Path,required=True)
    parser.add_argument('--paid-synthetic',action='store_true',required=True)
    args=parser.parse_args()
    engine,_,_=fixture41.build()
    try:
        meter=Meter(args.env_file)
        try:
            report,score=run(engine,meter)
            print(json.dumps(score,ensure_ascii=False))
        finally:
            print(json.dumps(meter.records))
    except Exception as exc:
        raise SystemExit('模型试跑未完成 · '+type(exc).__name__) from None
    finally:
        engine.fixture.cleanup()
