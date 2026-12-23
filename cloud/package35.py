"""Build from the sealed authorized 006 ZIP, not a running deployment."""
from pathlib import Path
import sys,zipfile,hashlib,shutil,threading,urllib.request
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root))
from preview_v3 import serve
archive,dest=map(lambda p:Path(p).resolve(),sys.argv[1:])
if any((p/'.git').exists() for p in (dest,*dest.parents)):raise ValueError()
if hashlib.sha256(archive.read_bytes()).hexdigest() not in ('7a6eeb365838a092f3b48866598ad35471a2cb5536ebea6d2404ee0eaf45be79','59b8f31bc1877952a381f17f1fe6ca282f31940a4b3b571230c3b11fac387c43'):raise ValueError('expected private bundle 006')
dest.mkdir(exist_ok=False)
with zipfile.ZipFile(archive) as z:z.extractall(dest)
srv=serve(0,dest)
threading.Thread(target=srv.serve_forever,daemon=True).start()
site=dest/'site'
for name in ('index.html','client.js','ui.js','online.css','v3.css','v3.js'):
    s=urllib.request.urlopen('http://127.0.0.1:'+str(srv.server_port)+'/'+name,timeout=8).read().decode()
    if name=='client.js':s=s.replace('const V3={','const V3={"cloud":true,',1)
    s=s.replace('本地研究记录','研究记录').replace('当前为本地验证。关闭生成模型，只展示明确的统计和待核线索。','云端统计与检索基于历史快照。混元可选，未判读时仅展示线索。')
    s=s.replace('本机研究库 · 生成模型关闭，使用统计、向量检索与规则核验','云端研究库 · 统计、检索与证据核验')
    (site/name).write_text(s,'utf8')
srv.shutdown();srv.server_close()
# Keep the sealed snapshot and encoder. Update query ranking from the working tree.
shutil.copyfile(root/'outputs/V2/retrieval22/__init__.py',dest/'outputs/V2/retrieval22/__init__.py')
(dest/'v3').mkdir()
for key in ('period-analysis','competitor-analysis','analysis-review'):
    dst=dest/'v3'/'skills'/key
    dst.mkdir(parents=True)
    shutil.copyfile(root/'v3'/'skills'/key/'contract.json',dst/'contract.json')
for name in ('provider44.py','guard41.py','evidence37.py','evidence38.py','methods40.py','review39.py','dispatch43.py','analysis36.py','research.py','reviewed.json','router33.py','planner.py','strategy.py','semantic35.py','evidence_report.py','grounded50.py'):
    shutil.copyfile(root/'v3'/name,dest/'v3'/name)
for name in ('web35.py','semantic_reader.py'):shutil.copyfile(root/'cloud'/name,dest/name)
p=dest/'service.py'
s=p.read_text('utf8').replace('import hy_agent','import hy_agent,web35').replace('data.js client.js','data.js client.js v3.js v3.css')
s=s.replace("dict(count=COUNT,ai=enabled())","dict(count=COUNT,ai=enabled(),ready=web35.ready.is_set(),deepseek=web35.deepseek_enabled(),version='5.0')")
s=s.replace("path!='/api/research'","path not in ('/api/research','/api/preview')")
s=s.replace("return reply(run(req,digest('client:'+visitor),network))","return reply(web35.workspace(req,digest('client:'+visitor),network,path=='/api/preview'))")
s=s.replace("    init()\n    if '--prepare' not in sys.argv:", """    if '--prepare' in sys.argv:init()
    else:
        threading.Thread(target=web35.boot,daemon=True).start()""")
if 'target=web35.boot' not in s:raise RuntimeError()
p.write_text(s,'utf8')
p=dest/'Dockerfile'
p.write_text(p.read_text('utf8').replace('COPY service.py','COPY v3/ v3/\nCOPY web35.py semantic_reader.py service.py'),'utf8')
print('prepared',sum(f.stat().st_size for f in dest.rglob('*') if f.is_file()))
