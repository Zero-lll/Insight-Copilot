"""Build only reviewed public assets. No service configuration or database access."""
from pathlib import Path
import json, re

here = Path(__file__).resolve().parent
base = here.parent / "outputs/V2"
web = base / "web"
out = here.parent / "site"
out.mkdir(exist_ok=True)


def read(path):
    return path.read_text(encoding="utf-8-sig")


def write(name, data):
    if re.search(r"(?:sk-[\w-]{24,}|github_pat_|ghp_\w{20}|BEGIN .*PRIVATE KEY|[\w.-]+@[\w.-]+\.\w+)", data):
        raise ValueError(name)
    (out / name).write_text(data, encoding="utf8", newline="\n")


def cut(src, first, last, insert=""):
    start = src.index(first)
    return src[:start] + insert + src[src.index(last, start):]


starter = json.loads(read(base / "sources21/starter.json"))
archive = json.loads(read(base / "deploy/public.json"))
notes = [{k: x[k] for k in "repo number product created_at topic summary keywords".split()}
         for x in starter["notes"]]
urls = {f"https://github.com/{x['repo']}/issues/{x['number']}" for x in notes}
cases = [{k: x[k] for k in "q title summary parts idea test counts scope limits".split()}
         | {"history": True, "urls": [a["url"] for a in x["ev"]]} for x in archive["cases"]]
assert len(urls) == len(notes) == 19 and len(cases) == 3
assert all(re.fullmatch(r"https://github.com/[\w.-]+/[\w.-]+/issues/\d+", u) for u in urls)
assert all(set(c["urls"]) <= urls for c in cases)
topics = {x["id"]: x["name"] for x in starter["topics"] if x["id"] in {r["topic"] for r in notes}}
write("data.js", "const sample=" + json.dumps(dict(notes=notes, cases=cases, topics=topics), ensure_ascii=False))
for name in ("fox.svg", "ui.css", "charts.css", "bounded.css"):
    write(name, read(web / name))
write(".nojekyll", "")
write("online.css", read(here / "online.css"))
html = read(web / "index.html").replace("关于产品", "研究方法").replace(
    '<button id="past"', '<button id="analysis">数据分析</button><button id="past"')
html = html.replace('<script defer src="bounded.js"></script>', '''
<link rel="stylesheet" href="online.css"><link rel="icon" href="fox.svg">
<script defer src="data.js"></script>''')
write("index.html", html.replace("<title>", """<meta http-equiv="Content-Security-Policy" content="default-src 'self'; connect-src 'none'; style-src 'self' 'unsafe-inline'; img-src 'self' blob: data:; object-src 'none'; base-uri 'none'; form-action 'none'"><title>"""))
charts = cut(read(web / "charts.js"), " const choices=", " const el=",
             " const choices=['按主题分布','按年份分布','按产品分布']\n")
charts = cut(charts, "    const res=await fetch", "    render(data.chart)",
             "    const data={chart:distribution(report,q)};msg.textContent=''\n")
charts = charts.replace("more.hidden=links", "more.value=cDefault(report.chart);more.hidden=links")
write("charts.js", charts.replace("?'链接数':'主帖数'", "?'链接数':'摘要数'"))
# Compose shared editor, report, history and menu with a browser-only controller.
ui = read(web / "ui.js")
ui = cut(ui, "const post=", "function action", "function track(){}\n")
ui = cut(ui, " const feedback=", " const follow=", " add(f,'small','在公开摘要中追问，例如“按年份对比”。')\n")
ui = cut(ui, "  const topic=(r.scope", " }\n follow.onkeydown", "  deepenReport(r,follow.value.trim())\n")
ui = cut(ui, "action(f,'重新研究'", "action(f,'新建研究'", "action(f,'重新研究',()=>run(r.request));")
ui = cut(ui, "let active", "function home", "function stop(){}\n")
ui = cut(ui, "$('method').onclick", "function failed")
ui = cut(ui, "async function run", "$('form').onsubmit")
ui = ui[:ui.index("fetch('/meta')")]
menu = read(web / "bounded.js")
ui += menu[menu.index(" function menu("):menu.index(" const names=d=>")]
for key, val in [
    ("function article(r){", "function article(r){shown=r;"), ("sessionStorage", "localStorage"), ("仅此标签页保存最近 20 份，关闭标签页后清除。", "当前浏览器自动保存最近 20 份，可随时清空。"),
    ("只保存在此标签页", "只保存在此浏览器"), ("本地规则研究", "公开样本分析 · 浏览器计算"),
    (" 条展示引文", " 条来源链接"), (" 条主帖')", " 条摘要')"),
    ("沿用产品和主题，继续提问", "在公开样本中深入分析"),
    ("在公开摘要中追问", "报告自动保存到本机历史。在公开摘要中追问"), ("'研究请求已提交'", "'整理公开样本'")]:
    ui = ui.replace(key, val)
assert "fetch(" not in ui + charts
write("ui.js", ui + "\n" + read(here / "research.js"))
print("Public build:", len(notes), "summaries,", len(cases), "cases")
