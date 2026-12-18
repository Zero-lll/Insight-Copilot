"""Run once per protocol. Never overwrite an existing freeze."""
import hashlib,json
from pathlib import Path
base=Path(__file__).resolve().parents[1]
products=['ComfyUI','Fooocus','Krita AI Diffusion','InvokeAI','SwarmUI','Stable Diffusion WebUI']
families={
'统计':['主帖数量是多少','按产品统计反馈数量','统计模型配置问题数量'],
'痛点':['找出模型加载失败的案例','定位安装时的 CUDA 报错','查找显存不足 out of memory 反馈','查找无法导出 PNG 的反馈'],
'比较':['比较模型配置痛点与差异','对比新用户安装失败的共同原因','比较插件冲突和第三方责任','对比生成质量差异及反例'],
'趋势':['统计年度主帖趋势','模型配置变化趋势和异常月原因','崩溃问题趋势与可能原因'],
'隐性需求':['工作流恢复背后的需求机会','提示词控制背后的使用痛点','参数复用时有什么潜在机会'],
'综合':['诊断模型加载阻断并找配置反例','比较工作流中断和恢复机会','安装阻断变化与反例及改进建议','比较显存限制原因并排查插件'],
'不可回答':['用户满意度是多少','能计算付费意愿吗','给出市场份额排名']}
rows=[]
for i,(typ,templates) in enumerate(families.items()):
 for j,t in enumerate(templates):
  split=['dev','validation','holdout','dev'][j]
  if i==3 and j==1:split='dev'
  if i==5 and j==0:split='dev'
  for k in range(5):
   ps=[products[(k+i+j)%6]]
   if typ=='比较' or '比较' in t or '按产品' in t:ps.append(products[(k+i+j+2)%6])
   method='拒绝外推' if i==6 else '快速统计' if not i or (i==3 and j==0) else '反馈检索' if i==1 else '综合研究'
   ref={'快速统计':'对所选产品按月汇总 totals；主题按同主题规则去重，不能以命中代替总量','反馈检索':'逐条核验候选原帖与问题相关性','综合研究':'各侧同窗分母、分产品证据、反例和待核假设','拒绝外推':'说明没有行为或市场数据'}[method]
   rows.append(dict(id=f'v3-{i}{j}{k}',family=f'{i}{j}',split=split,role=['创作产品经理','用户研究员','创业团队'][k%3],category=typ,
    request={'products':ps,'question':' 和 '.join(ps)+' · '+t,'from':'2025-01-01','to':'2025-12-31'},query=t,snapshot='006/v2',method=method,
    tools={'快速统计':['SQL'],'反馈检索':['R2'],'综合研究':['SQL','R2','范围核验'],'拒绝外推':[]}[method],
    reference=ref,evidence='私有快照 totals / 判定池按题号查原帖' if i!=6 else '快照无所需字段',forbidden='不能跨来源、推断用户比例、用个案排名或将关闭当修复',
    rubric='V3.0/docs11 全部必需项，缺标待评',origin='Codex 辅助拟题，基于产品场景',status='未人工标注'))
assert len(rows)==120
f=base/'datasets/tasks.json'
with f.open('x',encoding='utf8',newline='\n') as out:json.dump(rows,out,ensure_ascii=False,indent=1)
with (base/'protocols/freeze.json').open('x',encoding='utf8') as out:
 json.dump(dict(sha256=hashlib.sha256(f.read_bytes()).hexdigest(),allowed=['dev','validation'],k=5,
    retrieval=['literal','R0','R1','R2','R3'],agent=['A 同材料 LLM 待评','B 固定','C 路由','D 补证'],rubric='必过范围、事实、引用支持、安全、问题匹配；报告十项各0至2，合计至少16且必过项满分；缺评待核',history='outputs/V2/dual22/dev.json 独立回归档案，不并表'),out,ensure_ascii=False,indent=2)
