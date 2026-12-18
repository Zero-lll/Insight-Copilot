// Public research has no server, credentials or API fallbacks.
const unique=a=>[...new Set(a)]
const notes=sample.notes.map(x=>({
 product:x.product,number:x.number,day:x.created_at.slice(0,10),tid:x.topic,
 url:'https://github.com/'+x.repo+'/issues/'+x.number,label:sample.topics[x.topic],
 quote:'研究摘要 · '+x.summary,quality:'公开摘要，逐字原文请查 GitHub',keywords:x.keywords
}))
const dates=notes.map(x=>x.day).sort()
meta={mode:'browser.v1',products:unique(notes.map(x=>x.product)),topics:sample.topics,dates:[dates[0],dates.at(-1)]}
const rules={
 T01:[/安装|下载|启动|部署|install/i,'安装中断时，用户需要知道失败环节和如何继续。','按下载、依赖、启动分段展示错误与重试入口。'],
 T02:[/模型|路径|目录|权重|配置|识别|checkpoint|model/i,'文件已在本地，用户仍可能无法找到或加载权重。','提供目录扫描结果、格式要求和加载失败原因。'],
 T05:[/局部|重绘|遮罩|蒙版|编辑|mask|inpaint/i,'选择编辑区域与控制调整范围可能需要额外操作。','在遮罩面板提供可预览的范围控制，并分别验证触屏和桌面操作。'],
 T08:[/显存|内存|中断|cuda|vram|oom/i,'资源不足可能使连续生成中断。','在批处理前提示资源需求，验证降低批次大小后能否继续。'],
 T09:[/复用|导出|元数据|参数|恢复|工作流|png|lora|metadata/i,'作品导出再打开后，原有设置可能难以还原。','显示参数兼容性和未能恢复的字段，测试导出再导入。']
}
const aliases=[/comfy/i,/invoke/i,/fooocus/i,/krita/i,/swarm/i,/webui|a1111|automatic1111|stable diffusion/i]
const byName=Object.fromEntries(['ComfyUI','InvokeAI','Fooocus','Krita AI Diffusion','SwarmUI','Stable Diffusion WebUI'].map((p,i)=>[p,aliases[i]]))
const limit='公开摘要为定向选取的 19 条 GitHub 主帖线索，不代表历史 25,237 条研究记录的分布、独立用户数或当前版本缺陷。'
const match=(x,k)=>[x.quote,x.keywords,x.label,x.product,'#'+x.number].join(' ').toLowerCase().includes(k.toLowerCase())
let range={}
const bound={reset(){range={};menu(meta.products,[]);$('range').textContent='来源与时间'},range:()=>({...range})}

function cDefault(chart){return chart?.title.split(' · ').at(-1)||'按主题分布'}
function distribution(r,q){
 const kind=q.includes('年份')?'年份':q.includes('产品')?'产品':'主题'
 const group=x=>kind==='年份'?x.day.slice(0,4):kind==='产品'?'合计':x.label
 const products=r.history?unique(r.ev.map(x=>x.product)):r.scope.products
 const rows=unique(r.ev.map(group)).sort().flatMap(label=>products.map(product=>{
  const details=r.ev.filter(x=>x.product===product&&group(x)===label).map(x=>({url:x.url,date:x.day}))
  return {label,product,value:details.length,details}
 }))
 return {rows,title:(r.history?'案例链接':'公开摘要')+' · 按'+kind+'分布',kind:products.length>2&&kind!=='产品'?'heatmap':'bar',
  allowed:['bar','heatmap','table'],version:r.history?'links':'公开 v1',source:'GitHub',sources:unique(r.ev.map(x=>x.url.split('/issues/')[0])),
  filters:{...r.scope,products,layer:r.history?'仅案例链接':'命中摘要'},aggregation:'每条主帖计一次',dataset_id:r.task_id+'-'+kind,
  denominator:r.ev.length,represented:r.ev.length,limits:['仅统计本报告关联来源，不推断整体趋势。']}
}
function build(req){
 if(req.case!=null){
  const r=structuredClone(sample.cases[req.case])
  r.ev=r.urls.map(u=>notes.find(x=>x.url===u))
  return r
 }
 const q=req.question, named=meta.products.filter(p=>byName[p].test(q))
 if(/满意度|市场份额|转化率|流失率|留存率|用户总数|谁更好|密钥|密码|midjourney|sora|pixverse|可灵/i.test(q))
  throw Error('公开样本无法回答该问题。可查看六款工具的摘要数量、主题与来源。')
 const available=req.products?.length?req.products:meta.products
 if(named.some(p=>!available.includes(p)))throw Error('问题中的产品超出选定范围，请调整产品选择。')
 const products=named.length?named:available
 const years=q.match(/20\d\d/g)||[]
 const from=req.from||meta.dates[0],to=req.to||meta.dates[1]
 const start=years.length?[from,years[0]+'-01-01'].sort()[1]:from
 const end=years.length?[to,years.at(-1)+'-12-31'].sort()[0]:to
 const keys=Object.keys(rules).filter(t=>rules[t][0].test(q))
 const topics=req.exact|| (keys.length?keys:req.topics||[])
 const keyword=q.match(/[“"「]([^”"」]+)[”"」]/)?.[1]||req.keyword||''
 const base=notes.filter(x=>products.includes(x.product)&&x.day>=start&&x.day<=end)
 const ev=base.filter(x=>(!topics.length||topics.includes(x.tid))&&match(x,keyword))
 if(!ev.length)throw Error('此范围没有匹配摘要。可放宽产品或时间限制，或在研究数据中查找主题。')
 if(!topics.length&&!keyword&&!named.length&&!years.length&&!/主题|全部|统计|趋势|按年|数量|对比|痛点|问题分布|反馈|需求|多少|障碍|分析|卡在/.test(q))
  throw Error('暂未识别该问题。试试“安装和模型配置有哪些障碍？”或用双引号指定关键词。')
 const counts=Object.fromEntries(products.map(p=>[p,ev.filter(x=>x.product===p).length]))
 const groups=unique(ev.map(x=>x.tid)).sort()
 const parts=groups.map(t=>{
  const ids=ev.flatMap((x,i)=>x.tid===t?[i]:[])
  const examples=ids.slice(0,2).map(i=>ev[i].product+' · '+ev[i].quote.slice(7)).join(' ')
  return [meta.topics[t]+' · '+ids.length+' 条',examples+' 需求假设：'+rules[t][1],ids]
 })
 const byYear=unique(ev.map(x=>x.day.slice(0,4))).sort().map(y=>y+' 年 '+ev.filter(x=>x.day.startsWith(y)).length+' 条')
 return {q,title:req.parent?req.parent+' · '+q:q,counts,ev,parts,scope:{products,topics,keyword,from:start,to:end,version:'公开 v1',layer:'命中'},
  summary:'所选产品与时间范围内共 '+base.length+' 条摘要，匹配 '+ev.length+' 条。'+Object.entries(counts).map(([p,n])=>p+' '+n+' 条').join('，')+'。'+(/年|趋势/.test(q)?byYear.join('，')+'。':'')+'涉及'+groups.map(t=>meta.topics[t]).join('、')+'。',
  idea:groups.map(t=>rules[t][2]).join(' '),test:'按产品、日期、'+(topics.length?'主题（'+topics.map(t=>meta.topics[t]).join('、')+'）':'全部主题')+(keyword?'及关键词“'+keyword+'”':'')+'筛选，按主帖链接去重。建议来自预设主题规则，需核对原帖。',limits:limit}
}
let shown
function run(req){
 const items=[]
 work(req.question||sample.cases[req.case].q)
 try{
  const r=build(req)
  r.request=req;r.task_id=crypto.randomUUID()
  items.push(r.history?'打开历史案例，沿用原有研究范围':'按产品、日期和主题筛选公开摘要')
  if(!r.ev.every(x=>legal(x)&&r.scope.products.includes(x.product))||unique(r.ev.map(x=>x.url)).length!==r.ev.length)throw Error('来源范围校验失败')
  items.push('核对产品与来源链接，保留 '+r.ev.length+' 条，不检查外站可用性')
  r.chart=distribution(r,/年|趋势/.test(r.q)?'年份':/对比|产品/.test(r.q)?'产品':'主题')
  items.push('按关联来源生成图表')
  steps(items);items.forEach(t=>add($('events'),'li',t));article(r)
  historyList.unshift([r,items]);historyList.length=Math.min(20,historyList.length);remember()
 }catch(e){$('steps').firstChild.textContent='未生成报告';failed(req,e.message)}
}
function deepenReport(r,question){
 const {products,topics,keyword,from,to}=r.scope
 run({question,products,topics,keyword,from,to,parent:r.q.slice(0,60)})
}
function library(){
 const p=drawer('研究数据')
 add(p,'p',limit)
 function select(label,options){
  const s=add(p,'select','');s.setAttribute('aria-label',label);s.add(new Option(label,''))
  for(const [id,name] of Object.entries(options))s.add(new Option(name,id))
  return s
 }
 const prod=select('全部产品',Object.fromEntries(meta.products.map(p=>[p,p]))),topic=select('全部主题',meta.topics)
 const k=add(p,'input','');k.placeholder='搜索摘要、关键词或 #编号';k.maxLength=50;k.setAttribute('aria-label','关键词')
 const start=action(p,'分析筛选结果',()=>run({question:'筛选结果 · 主题分析',products:prod.value?[prod.value]:[],keyword:k.value.trim(),exact:topic.value?[topic.value]:[]}),'solid')
 const out=add(p,'section','')
 function refresh(){
  const list=notes.filter(x=>(!prod.value||prod.value===x.product)&&(!topic.value||topic.value===x.tid)&&match(x,k.value.trim()))
  start.disabled=!list.length;out.replaceChildren();add(out,'p','匹配 '+list.length+' / '+notes.length+' 条')
  list.forEach(x=>proofNode(add(out,'div','','record'),x))
 }
 prod.onchange=topic.onchange=k.oninput=refresh;refresh()
}
$('range').onclick=()=>{
 const p=drawer('来源与时间')
 add(p,'p','GitHub Issues · 仅公开样本，按主帖创建日期筛选。')
 const fields=['from','to'].map((key,i)=>{
  const l=add(p,'label',i?'截止日期':'开始日期','editlabel'),f=add(l,'input','')
  f.type='date';f.value=range[key]||meta.dates[i];return f
 })
 const msg=add(p,'p','')
 action(p,'应用范围',()=>{
  const [from,to]=fields.map(f=>f.value)
  if(!from||!to||from>to){msg.textContent='请填写有效的起止日期。';return}
  range={from,to};$('range').textContent='已限定时间';$('drawer').close()
 },'solid')
 action(p,'不限时间',()=>{range={};$('range').textContent='来源与时间';$('drawer').close()})
}
$('about').onclick=()=>{
 const p=drawer('研究方法')
 add(p,'h3','先看范围，再核实原帖')
 add(p,'p',limit)
 add(p,'p','在线版只在浏览器计算。支持按产品、年份、主题词和双引号中的关键词筛选。多主题取并集。未识别的修饰词不会自动成为筛选条件，请核对报告口径。')
 add(p,'p','历史案例保留原研究结论，图表只统计所附链接。追问转为公开样本分析。记录保留在当前浏览器，请勿输入私人信息。')
 add(p,'p','完整 SQL、Hybrid RAG、研究 Skill、受限 Agent 和 GitHub 增量同步在本地版运行，需要自行准备数据和相应配置。')
 action(p,'查看公开摘要',library,'solid')
}
$('library').onclick=library
$('analysis').onclick=()=>{
 if(!$('work').hidden&&shown&&$('result').querySelector('.ic-chart')){
  $('result').querySelector('.ic-chart').scrollIntoView({block:'center'})
  $('result').querySelector('.ic-chart select')?.focus({preventScroll:true})
 }else run({question:'按产品统计反馈数量',products:[...selected],...range})
}
bound.reset()
const stored=load('localStorage',histKey(),[])
historyList=Array.isArray(stored)?stored.filter(x=>Array.isArray(x)&&Array.isArray(x[0]?.ev)&&Array.isArray(x[1])).slice(0,20):[]
$('go').disabled=false
$('mode').textContent='公开版 · 19 条摘要 · 浏览器本地分析，无需 AI'
$('source').textContent='GitHub Issues　·　6 款创作工具　·　历史案例与公开样本分开统计'
$('query').placeholder='试试「安装和模型配置有哪些障碍？」'
sample.cases.forEach(({q},i)=>{
 const b=action($('cases'),q,()=>run({case:i}),'case')
 b.insertAdjacentHTML('afterbegin',icon(['book','flow','pair'][i]));b.insertAdjacentHTML('beforeend',icon('arrow'))
})
