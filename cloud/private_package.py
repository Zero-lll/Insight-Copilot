"""Generate a private CloudBase bundle outside the source tree. Never commit output."""
from pathlib import Path
import shutil,sys,subprocess,hashlib,zipfile
here=Path(__file__).resolve().parent
assets,dest,notes=[Path(x).resolve() for x in sys.argv[1:4]]
if any((p/'.git').exists() for p in [dest,*dest.parents]):raise ValueError('private destination only')
subprocess.run([sys.executable,str(here/'package.py'),str(notes),str(dest)],check=True)
for name in ['v21/v2.sqlite','rag22/model_quantized.onnx','rag22/tokenizer.json','rag22/v2/ready.json','rag22/v2/data.faiss','rag22/v2/rows.json']:
    p=dest/'outputs/V2/runtime'/name
    p.parent.mkdir(exist_ok=True,parents=True)
    shutil.copyfile(assets/name,p)
shutil.copyfile(here/'research_private.py',dest/'research_private.py')
shutil.copyfile(here/'hy_agent.py',dest/'hy_agent.py')
p=dest/'service.py'
s=p.read_text(encoding='utf8').replace('import quota, gateway, sources21, rag22, charts21','import quota, research_private')
s=s[:s.index('tools={')]+"""COUNT=25238
import hy_agent
enabled=hy_agent.enabled
salt=hashlib.sha256(os.getenv("IC_PUBLIC_API_KEY","").encode()).hexdigest()
run=research_private.run

"""+s[s.index('def digest('):]
s=s[:s.index('def init():')]+'init=research_private.init\n\n'+s[s.index("if __name__=="):]
s=s.replace("if not os.getenv('IC_ORIGIN') or env.get('HTTP_ORIGIN')!=os.environ['IC_ORIGIN']", """origin=os.getenv('IC_ORIGIN') or 'https://'+env.get('HTTP_HOST','')
    if not origin.startswith(('https://','http://127.0.0.1:')) or env.get('HTTP_ORIGIN')!=origin""")
p.write_text(s,encoding='utf8')
p=dest/'site/client.js'
s=p.read_text(encoding='utf8').replace('公开摘要 ','历史主帖 ').replace('正在查询公开研究库','正在核对主帖范围与检索证据').replace('服务器只读查询 · 不调用大模型。可在研究数据面板筛选摘要。','25,238 条历史主帖 · 24,395 条可检索 · 研究数据面板提供 132 条精选摘要。').replace('统计与语义检索 · ','全库研究 · ')
s=s.replace('公开问题和检索摘要将通过 CloseAI 发给 DeepSeek。每天最多 5 次，请勿提交个人信息。','腾讯混元 HY4 Flash 根据研究范围、意图和精选摘要生成假设。每日最多 5 次，额度不足自动回到基础研究。请勿输入个人信息。').replace('AI 研究 · ','AI 研究 · 混元 · ').replace('正在核对主帖范围与检索证据…',"' + (ai?'正在检索证据并准备混元分析…':'正在核对主帖范围与检索证据…') + '")
p.write_text(s,encoding='utf8')
p=dest/'site/ui.js'
s=p.read_text(encoding='utf8').replace("function context(r){","function context(r){if(r.hosted)return r.scope.from+' 至 '+r.scope.to+' · GitHub Issues · 产品与日期口径';").replace('服务器模式基于独立公开摘要库做只读统计与混合检索。模型可用时能选择工具、归纳证据。','全库研究基于 25,238 条主帖汇总、24,395 条可检索反馈，调用受控统计、检索和来源核验工具。可选 AI 研究使用腾讯混元 HY4 Flash，模型只接收研究意图、产品范围、公开摘要或汇总数据。AI 生成的假设需要核验。').replace('图表仅统计案例链接','图表仅统计案例链接').replace("items.push('按关联来源生成图表')","items.push(r.hosted?'按产品与年份汇总主帖图表':'按关联来源生成图表')")
p.write_text(s,encoding='utf8')
p=dest/'site/charts.js'
p.write_text(p.read_text(encoding='utf8').replace("?'链接数':'摘要数'","?'链接数':c.version==='v2'?'主帖数':'摘要数'"),encoding='utf8')
s=p.read_text('utf8')
for old,new in [
    ("report.plots[Number(q.includes('年份'))]", "report.plots[q==='按语义需求'?3:q==='按研究主题'?2:Number(q.includes('年份'))]"),
    ("report.hosted?['按产品分布','按年份分布']", "report.hosted?[...(report.plots[3]?['按语义需求']:[]),...(report.plots[2]?['按研究主题']:[]),'按产品分布','按年份分布']"),
    ("report.chart?.analysis==='trend'?", "report.chart?.analysis==='semantic'?'按语义需求':report.chart?.analysis==='facets'?'按研究主题':report.chart?.analysis==='trend'?")]:
    if old not in s:raise ValueError('chart adapter mismatch')
    s=s.replace(old,new)
p.write_text(s,encoding='utf8')
p=dest/'site/online.css'
with p.open('a',encoding='utf8') as f:
    f.write('\n#mode select{padding:6px 9px;background:var(--paper);color:var(--ink);border:1px solid var(--line);border-radius:8px}#mode p{margin:6px 0;line-height:1.6}\n')
shutil.copyfile(here/'research_router.py',dest/'research_router.py')
shutil.copyfile(here/'semantic_reader.py',dest/'semantic_reader.py')
shutil.copyfile(here/'topic_evidence.py',dest/'topic_evidence.py')
shutil.copyfile(here/'analysis_skill.py',dest/'analysis_skill.py')
for f in ['client.js','online.css','ui.js']:
    shutil.copyfile(here/('preview_'+f),dest/'site'/f)
p=dest/'Dockerfile'
p.write_text("""FROM python:3.13-slim
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 IC_BIND=0.0.0.0 PORT=8080 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1
RUN pip install --no-cache-dir --only-binary=:all: 'numpy>=2,<3' 'onnxruntime>=1.21,<2' 'tokenizers==0.21.4' 'faiss-cpu>=1.10,<2' 'psutil>=7,<8' packaging waitress==3.0.2
COPY outputs/ outputs/
COPY site/ site/
COPY service.py quota.py research_private.py hy_agent.py analysis_skill.py research_router.py topic_evidence.py semantic_reader.py ./
USER 10001
RUN python service.py --prepare
EXPOSE 8080
CMD ["python","service.py"]
""",encoding='utf8')
z=dest.with_suffix('.zip')
with zipfile.ZipFile(z,'x',zipfile.ZIP_DEFLATED,compresslevel=2) as out:
    for p in sorted(dest.rglob('*')):
        if p.is_file():out.write(p,p.relative_to(dest).as_posix())
print(z.name,z.stat().st_size,hashlib.sha256(z.read_bytes()).hexdigest())
