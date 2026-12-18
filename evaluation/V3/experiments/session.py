"""Local paired study. No names, no telemetry upload. Results require independent scoring."""
import argparse,csv,time
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument('destination',type=Path)
p.add_argument('subject',type=int)
a=p.parse_args()
if any((d/'.git').exists() for d in a.destination.resolve().parents):raise ValueError('private folder only')
tasks=['对比 ComfyUI 与 Fooocus 的模型配置反馈','比较 InvokeAI 与 SwarmUI 的安装反馈']
with a.destination.open('x',encoding='utf-8-sig',newline='') as f:
 w=csv.writer(f)
 w.writerow('anonymous_id,order,tool,task,seconds,outcome,evidence_checks,edits,rater,score,critical_error'.split(','))
 for i in (0,1):
  tool=['SQL+检索','V3'][i^(a.subject%2)]
  task=tasks[i^((a.subject//2)%2)]
  print(tool,task,'。固定 2025 年。说明两侧分母、至少两条来源、一个反例和验证建议。')
  input('回车开始');start=time.monotonic()
  result=input('结束回车，未完成填 0：')
  seconds=round(time.monotonic()-start,2)
  w.writerow([a.subject,i+1,tool,task,seconds,'unfinished' if result or seconds>900 else 'submitted',int(input('核验次数：')),int(input('修改次数：')),'','',''])
  f.flush()
