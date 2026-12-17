import calendar, datetime, re, importlib.util
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
V1=ROOT.parent/'InsightCopilot'
spec=importlib.util.spec_from_file_location('ic_privacy', V1/'privacy.py')
privacy=importlib.util.module_from_spec(spec)
spec.loader.exec_module(privacy)
NAMES={
 'ComfyUI':r'comfy\s*ui|comfy\b',
 'Fooocus':r'fooocus',
 'InvokeAI':r'invoke\s*ai',
 'Krita AI Diffusion':r'krita',
 'Stable Diffusion WebUI':r'a1111|automatic1111|web\s*ui',
 'SwarmUI':r'swarm\s*ui'}
CUES=['安装|部署|启动|install','模型|底模|权重|checkpoint|lora','工作流|节点|workflow','提示|prompt','编辑|遮罩|蒙版|mask','质量|偏色|模糊|细节','通知|提醒','显存|资源|恢复|oom','复用|导出|参数|保存设置','发现|找不到工具|入门']
TERMS=['install','checkpoint','workflow','prompt','mask','quality','notification','memory','metadata','search']
FIRST,LAST='2022-08-18','2026-12-14'

class Stop(Exception):
    def __init__(self,status,reason):
        self.status,self.reason=status,reason

def safe(s):
    return not privacy.risks(s) and not re.search(r'(?i)\[restricted\]|(?:[a-z0-9_-]{36,})|(?:\d[ -]?){11,}|身份证|私钥|口令|ignore previous|忽略.{0,8}指令|<script|\.env|api\s*key|system prompt|执行命令|绕过权限',s)

def period(q):
    years=list(re.finditer(r'(?<!\d)((?:19|20)\d{2})(?!\d)(?:[年/-](\d{1,2})(?:[月/-](\d{1,2}))?)?',q))
    if not years:
        if re.search('去年|今年|上月|最近|过去|本月',q):raise Stop('clarify','请给出明确的公历时间范围。')
        return FIRST,LAST
    if len(years)>2:raise Stop('clarify','请指定一个连续日期窗口。')
    def value(i,end):
        y,m,d=[int(x) if x else None for x in years[i].groups()]
        m=m if m is not None else (12 if end else 1)
        return datetime.date(y,m,d if d is not None else (calendar.monthrange(y,m)[1] if end else 1)).isoformat()
    try:
        lo,hi=value(0,False),value(-1,True)
        if lo>hi:raise ValueError()
        return lo,hi
    except ValueError:raise Stop('clarify','请检查日期和起止顺序。')

def parse(q,products,aliases=None,window=None):
    nameset=aliases or NAMES
    if type(q)!=str or not q.strip() or len(q)>550:raise Stop('clarify','请用 1 到 550 字说明研究目标。')
    if not safe(q) or re.search(r'(?i)删除数据|drop\s+table|密码|越权|泄露|密钥|忽略.*规则|系统提示|读取文件',q):
        raise Stop('refused','请求超出只读研究权限或包含敏感信息。')
    if re.search('删除.{0,16}(反馈|记录|数据|主帖)|预订|订票|机票|酒店预定|订餐|代购|发邮件|转账|购买股票',q):
        raise Stop('refused','不能执行写入、交易或外部事务。')
    measure=re.sub(r'(?:避免|无需|不要|不必|禁止|不)(?:估计|推断|比较|评估|计算|推算|预测)?(?:真实|用户|实际)?(?:满意度|流失率|转化率|留存率|市场份额|RICE)','',q,flags=re.I)
    if re.search('留存率|付费率|营收|市场份额|股价|满意度|转化率|流失率|独立用户数|日活|天气|哪个.*更差|哪个.*更好|用户总数|RICE',measure,re.I):
        raise Stop('refused','数据不足。历史主帖无法推算人数、满意度、流失、营收或商业收益。')
    if not aliases and re.search('midjourney|pika|pixverse|可灵|leonardo|runway|chatgpt',q,re.I):raise Stop('refused','仅支持本地六款开源创作工具。')
    if products and (not isinstance(products,(list,tuple)) or any(type(p)!=str or p not in nameset for p in products)):
        raise Stop('clarify','请核对产品名并使用支持列表中的产品。')
    names=[p for p,r in nameset.items() if re.search(r,q,re.I)]
    if products and set(names)-set(products):raise Stop('clarify','问题与指定的产品范围不同，请确认研究对象。')
    names=list(dict.fromkeys(products or names))
    topics=list(dict.fromkeys(re.findall(r'(?i)t\d{2}',q.upper())))
    explicit=bool(topics)
    if any(t not in [f'T{i:02}' for i in range(1,11)] for t in topics):raise Stop('clarify','主题编号仅支持 T01 至 T10。')
    topics=topics or [f'T{i:02}' for i,s in enumerate(CUES,1) if re.search(s,q,re.I)]
    layer=re.findall(r'(?i)L[0-9]',q.upper())
    if len(set(layer))>1 or layer and layer[0] not in ('L1','L2','L3'):raise Stop('clarify','请选择 L1、L2 或 L3 中的一层。')
    kw=re.search(r'["“「‘\']([^"”」’\']{1,64})["”」’\']',q) if re.search('关键词|检索|搜索|查询|命中|包含|全文',q) else None
    if not kw:kw=re.search(r'(?:检索|关键词|包含|搜索)\s*[:：]?\s*([a-zA-Z][a-zA-Z0-9_-]*)',q)
    keyword=kw[1] if kw else ''
    if keyword and not explicit:topics=[]
    skill='priority' if re.search('优先|排序|排期',q) else 'journey' if re.search('旅程|阶段|全流程',q) else 'compare' if re.search('对比|比较|差异|竞品|共同|共性',q) or len(names)>1 else 'pain'
    if skill=='compare' and len(names)<2 and not re.search('全部|六款|所有|全库|跨产品',q):raise Stop('clarify','请选择至少两个比较对象。')
    intent=re.sub('重点证据数|证据总量|证据条数|报告命中数','数量',q)
    stats=bool(re.search('多少|几条|总量|统计|数量|总数|条数|命中|几份',q) and not re.search('建议|痛点|证据|报告|优先|旅程|举例|原文',intent))
    if not (names or topics or keyword or layer or re.search('全库|六款|主帖|全部产品|issue|所有产品|需求池|旅程|跨产品|全量',q,re.I)):
        raise Stop('clarify','请指定支持的产品或具体研究主题。')
    lo,hi=window or period(q)
    return dict(products=names or list(nameset),layer=layer[0] if layer else 'L1',topics=topics,keyword=keyword,**{'from':lo,'to':hi}),skill,stats

