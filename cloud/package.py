"""Build a minimal container context outside the repo. Use a fresh directory."""
import sys, shutil, subprocess, json, hashlib
from pathlib import Path
root=Path(__file__).resolve().parents[1]
target=Path(sys.argv[2]).resolve()
target.mkdir(exist_ok=False)
def copy(src,dst):
    dst.parent.mkdir(exist_ok=True,parents=True)
    shutil.copyfile(src,dst)

subprocess.run([sys.executable,'online/build.py'],cwd=root,check=True)
for f in 'backend/__init__.py backend/scope.py backend/engine.py backend/bounded.py charts21/__init__.py retrieval22/__init__.py retrieval22/selected.json sources21/__init__.py sources21/schema.sql sources21/starter.py skills/registry.json rag22/__init__.py rag22/bootstrap.py dual22/agent.py gateway.py'.split():
    copy(root/'outputs/V2'/f,target/'outputs/V2'/f)
copy(root/'outputs/InsightCopilot/privacy.py',target/'outputs/InsightCopilot/privacy.py')
for f in ('privacy.py','mask.py','templates.py'):copy(root/'outputs/stage3'/f,target/'outputs/stage3'/f)
for f in 'ui.css bounded.css charts.css online.css charts.js ui.js index.html fox.svg data.js'.split():
    copy(root/'site'/f,target/'site'/f)
for f in ['service.py','Dockerfile','client.js','quota.py']:
    copy(root/'cloud'/f,target/f if f!='client.js' else target/'site'/f)
path=target/'site/index.html'
path.write_text(path.read_text(encoding='utf8').replace("connect-src 'none'","connect-src 'self'").replace('</head>','<script defer src="client.js"></script></head>'),encoding='utf8')
path=target/'site/ui.js'
src=path.read_text(encoding='utf8')
assert 'function run(req){' in src
def transform(path, edits):
    src=path.read_text(encoding="utf8")
    for a,b in edits:
        if src.count(a)!=1:raise RuntimeError(a)
        src=src.replace(a,b)
    path.write_text(src,encoding="utf8")
transform(path,[
 ("function stop(){}",""),
 ("function run(req){","function offlineReport(req){"),
 ("const r=build(req)","const r=req.response||build(req)"),
 ("r.request=req;","r.request=req.retry||req;"),
 ("items.push(r.history?", "if(r.activities)items.push(...r.activities);else items.push(r.history?"),
 ("r.chart=distribution", "if(!r.hosted)r.chart=distribution"),
 ("function tag(r){","function tag(r){if(r.hosted)return r.hosted+(r.edited?' · 已手动编辑，修改未复核':'');"),
 ("报告自动保存到本机历史。在公开摘要中追问","报告仅保存在本机。追问沿用当前模式和产品"),
 ("完整 SQL、Hybrid RAG、研究 Skill、受限 Agent 和 GitHub 增量同步在本地版运行，需要自行准备数据和相应配置。","服务器模式基于独立公开摘要库做只读统计与混合检索。模型可用时能选择工具、归纳证据。GitHub 同步仅限本地版。"),
 ("在线版只在浏览器计算。","浏览器分析模式只在本机计算。"),
 ("if(!Object.keys(r.counts).length)", "if(r.hosted&&!Object.keys(r.counts).length)return ran.version+' · '+window+' · 仅展示关联摘要，图表另按范围统计';if(!Object.keys(r.counts).length)"),
 ("const rules={",'''const rules={
 T03:[/工作流|节点|workflow/i,'已有工作流的局部修改可能需要重复操作。','提供局部执行入口，复测修改单一节点后的运行范围。'],
 T04:[/提示词|prompt/i,'用户可能需要保留并找回已有提示词。','提供提示词历史，用重新打开任务验证可恢复性。'],
 T06:[/画质|模糊|细节|质量/i,'用户关注生成结果的清晰度与细节。','固定输入，对比不同参数的细节保留情况。'],
 T07:[/通知|提醒|长任务/i,'长任务可能需要用户反复检查进度。','测试完成通知能否帮助及时返回任务。'],
 T10:[/发现|搜索|功能入口/i,'已有功能可能难以定位。','测试按创作目标查找入口是否更容易。'],'''),
 ("恢复|工作流|png","恢复|png"),
 ("$('mode').textContent='公开版 · 19 条摘要 · 浏览器本地分析，无需 AI'","$('mode').textContent=''")
])
transform(target/'site/charts.js',[
 ("chart:distribution(report,q)", "chart:report.hosted?report.plots[Number(q.includes('年份'))]:distribution(report,q)"),
 ("choices).forEach","report.hosted?['按产品分布','按年份分布']:choices).forEach"),
 ("more.value=cDefault(report.chart)","more.value=report.hosted?(report.chart?.analysis==='trend'?'按年份分布':'按产品分布'):cDefault(report.chart)")
])
notes=Path(sys.argv[1]).read_bytes()
data=json.loads(notes)
if hashlib.sha256(notes).hexdigest()!='cbcd1fc60db826d044c7ef8a07cd366bd14ce13529a4eeddce38c44c3ca4718f':raise ValueError('unreviewed snapshot')
assert 19<len(data['notes'])<=300
assert all(set(r)==set('id repo number product created_at topic summary keywords'.split()) for r in data['notes'])
(target/'outputs/V2/sources21/starter.json').write_bytes(notes)
print('snapshot',hashlib.sha256(notes).hexdigest())

# Share only projected, screened summaries with the browser. Keep the archive intact.
path=target/'site/data.js'
public=json.loads(path.read_text(encoding='utf8').split('=',1)[1])
public['notes']=[{k:v for k,v in x.items() if k!='id'} for x in data['notes']]
public['topics']={x['id']:x['name'] for x in data['topics']}
path.write_text('const sample='+json.dumps(public,ensure_ascii=False),encoding='utf8')
path=target/'site/ui.js'
path.write_text(path.read_text(encoding='utf8').replace('19 条',str(len(public['notes']))+' 条'),encoding='utf8')
