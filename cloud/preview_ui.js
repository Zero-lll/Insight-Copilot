const $=id=>document.getElementById(id)
const paths={clock:'M3 5v5h5 M3 10a9 9 0 1 1 2 8M12 7v5l4 2',left:'M20 12H4l7-7M4 12l7 7',arrow:'M3 12h18l-7-7m7 7-7 7',stack:'M2 8l10-5 10 5-10 5Z M3 12l9 5 9-5M3 16l9 5 9-5',x:'M5 5l14 14M19 5 5 19',book:'M2 4q5-1 10 2 5-3 10-2v15q-5-1-10 2-5-3-10-2ZM12 6v15',flow:'M3 3h7v6H3zm11 12h7v6h-7zM6 9v6q0 3 3 3h5M14 4h6v6h-6zM10 6h4',pair:'M15 12a6.5 6.5 0 1 0 0 .01M22 12a6.5 6.5 0 1 0 0 .01'}
const icon=n=>'<svg aria-hidden="true" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"><path d="'+paths[n]+'"/></svg>'
document.querySelectorAll('[data-i]').forEach(b=>b.insertAdjacentHTML('afterbegin',icon(b.dataset.i)))
function add(parent,type,s,cls=''){let el=document.createElement(type);el.className=cls;el.textContent=s;parent.append(el);return el}
function load(storage,key,fallback){try{return JSON.parse(window[storage].getItem(key))??fallback}catch{return fallback}};let red=location.search?location.search.includes('red'):load('localStorage','ic.color',false),meta,selected=[],current=0,historyList=[]
function theme(){document.documentElement.classList.toggle('red',red);$('switch').lastElementChild.textContent=red?'学术红':'墨绿';draw()}
$('switch').onclick=()=>{red=!red;try{localStorage.setItem('ic.color',JSON.stringify(red))}catch{};history.replaceState(null,'',red?'?red':'?forest');theme()}
function draw(){
let c=$('land'),ctx=c.getContext('2d'),W=c.clientWidth,H=c.clientHeight,seed=472,rand=()=>((seed=seed*16807%2147483647)/2147483647)
c.width=W*2;c.height=H*2;ctx.scale(2,2)
let ink=red?'119,75,65':'56,85,68',color=a=>'rgba('+ink+','+a+')'
function line(x,y,u,v,a,w=.7){ctx.strokeStyle=color(a);ctx.lineWidth=w;ctx.beginPath();ctx.moveTo(x,y);ctx.lineTo(u,v);ctx.stroke()}
function fir(x,y,h,a){
 line(x,y,x,y-h,a,1)
 for(let j=1;j<33;j++){let k=j/36,r=h*(k*.16+.015)*(.45+.55*rand()),l=y-h+k*h*.93
 for(let s of [-1,1]){let u=x+s*r,v=l+(rand()+.35)*r*.7;line(x,l,u,v,a,1)
 for(let z=0;z<7;z++){let t=rand();line(x+(u-x)*t,l+(v-l)*t,x+(u-x)*t+s*r*.25,l+(v-l)*t+r*rand()*.6,a,.7)}}}}
for(let n=0;n<4;n++){
 let y=0,last=0,points=[],noise=0
 for(let x=0;x<=W;x+=2){
 let t=x/W,m=Math.pow(Math.abs(2*t-1),1.7)
 noise=noise*.955+(rand()-.5)*2.9
 y=H*(.96+.075*n-(.68-.063*n)*m)+noise+Math.sin(t*16+n*13)*12+Math.cos(t*34+n*7)*6
 points.push(y);if(x)line(x-2,last,x,y,.18);last=y
 if(n<2)for(let j=0;j<6;j++){let z=y+rand()*45;line(x,z,x+rand()*14,z+rand()*5,.08)}
 if(n>0&&rand()<.4)fir(x,y+6,(rand()*.8+.2)*[0,18,46,118][n]*(m+.2),.09+n*.044)
 }
 ctx.beginPath();ctx.moveTo(0,H);points.forEach((y,i)=>ctx.lineTo(i*2,y));ctx.lineTo(W,H);ctx.fillStyle=color(.045+.015*n);ctx.fill()
}
for(let x of [13,42,74,W-90,W-51,W-15])fir(x,H+8,H*(.38+rand()*.43),.36)
}
window.addEventListener('resize',draw);theme()
function hideMenu(){ $('menu').hidden=true;$('scope').setAttribute('aria-expanded','false') }
$('scope').onclick=()=>{let v=$('menu').hidden;$('menu').hidden=!v;$('scope').setAttribute('aria-expanded',v)}
document.addEventListener('click',e=>{if(!e.target.closest('#scope,#menu'))hideMenu()})
document.addEventListener('keydown',e=>{if(e.key==='Escape')hideMenu()})
function drawer(title){$("drawer").classList.remove("wide");
 $('caption').textContent=title;$('panel').replaceChildren();openWorkspace(title);$('drawer').scrollTop=0;return $('panel')
}
$('close').onclick=()=>$('drawer').close()
$('drawer').onclick=e=>{if(e.target.id==="drawer"&&e.clientX<$('drawer').getBoundingClientRect().left)$('drawer').close()}


function track(){}
function action(p,t,fn,cls=''){const b=add(p,'button',t,cls);b.type='button';b.onclick=fn;return b}
function legal(x){return /^https:\/\/github\.com\/[\w.-]+\/[\w.-]+\/issues\/\d+$/.test(x.url)}
function sourceText(x){return x.product+' #'+x.number+' · '+(x.day||x.created_at?.slice(0,10)||'')}
function proofNode(p,x){
 add(p,'small',sourceText(x));add(p,'h3',x.label||meta.topics[x.tid]||'原文摘录')
 add(add(p,'p',''),'mark',x.quote)
 add(p,'p',(x.quality==='retrieval'?'原文已核对 · 相关性需判断':x.quality||'L3')+' · '+(x.field==='title'?'标题':x.field==='body'?'正文':'研究证据')+(Number.isInteger(x.offset)?' · 起始位置 '+x.offset:''),'note')
 if(legal(x)){let a=add(p,'a','打开 GitHub 原帖 ↗');a.href=x.url;a.target='_blank';a.rel='noreferrer'}
}
function evidence(x,i,task){
 track('evidence_view',task)
 proofNode(drawer((x.quality==='link-only'?'原帖来源':'核验来源')+'　/　'+(i+1)),x)
}
const histKey=()=> 'ic.research.'+(meta?.mode||'local')
function remember(){
 try{localStorage.setItem(histKey(),JSON.stringify(historyList.slice(0,20)))}catch{add($('result'),'p','浏览器存储不可用，刷新前请导出报告。')}
}
function context(r){if(r.hosted)return r.scope.from+' 至 '+r.scope.to+' · GitHub Issues · 产品与日期口径';
 let ran=r.scope||{},window=[ran.from||meta.dates[0],ran.to||meta.dates[1]].join(' — ')
 if(r.history)return window+'　·　历史研究样本 '+Object.values(r.counts).reduce((a,b)=>a+b,0).toLocaleString('en-US')+' 条主帖（图表仅统计案例链接）'
 if(r.hosted&&!Object.keys(r.counts).length)return ran.version+' · '+window+' · 仅展示关联摘要，图表另按范围统计';if(!Object.keys(r.counts).length)return (ran.version||'历史快照')+'　·　'+window+'　·　仅检索案例，未做总体统计'
 return (ran.version||ran.data_version||'历史快照')+'　·　'+window+'　·　'+(ran.layer||'L1')+' 合计 '+Object.values(r.counts).reduce((a,b)=>a+b,0).toLocaleString('en-US')+(meta.mode==='public'?' 条收录链接':' 条摘要')
}
function tag(r){if(r.hosted)return r.hosted+(r.edited?' · 已手动编辑，修改未复核':'');
 return (r.channel?r.channel+' · ':'')+(r.history?'历史研究案例':meta.mode==='public'?'公开案例来源统计':r.engine==='model'?'AI 辅助研究':r.engine==='model-chart'?'模型选图 · 本地统计':r.engine==='fallback'?'本地结果 · 模型输出未采用':'公开样本分析 · 浏览器计算')+(r.edited?' · 已手动编辑，修改内容未复核':'')
}
function md(t){return String(t||'').replace(/[\\<>\[\]()*_\x60#!|]/g,c=>'\\'+c)}
function refs(r,ids){return ids.filter(i=>r.ev[i]).map(i=>'['+(i+1)+']').join(' ')}
function markdown(r){
 return ['# '+md(r.title),tag(r),context(r),Object.entries(r.counts).map(([p,n])=>md(p)+' '+n).join(' · '),md(r.summary),
 ...r.parts.map(([h,s,ids])=>'## '+md(h)+'\n\n'+md(s)+' '+refs(r,ids)),...(r.idea?['## 产品建议',md(r.idea)]:[]),
 r.history?'## 下一步验证':'## 研究方法',md(r.test),r.chart?window.ICCharts.markdown(r.chart):'','## 局限',md(r.limits), '## 来源 · GitHub Issues',
 ...r.ev.map((x,i)=>'['+(i+1)+'] '+md(sourceText(x))+' '+(legal(x)?x.url:'')+'\n\n> '+md(x.quote).replaceAll('\n','\n> '))].join('\n\n')
}
function copy(b,s){
 const original=b.textContent
 navigator.clipboard?.writeText(s).then(()=>{b.textContent='已复制';setTimeout(()=>b.textContent=original,1800)}).catch(()=>{b.textContent='请允许复制'})
}
function download(r){
 const a=document.createElement('a')
 a.href=URL.createObjectURL(new Blob([markdown(r)],{type:'text/markdown;charset=utf-8'}));a.download='Insight-'+r.task_id.slice(0,8)+'.md';a.click()
 setTimeout(()=>URL.revokeObjectURL(a.href),2000);track('report_export',r.task_id)
}
function edit(r){
 const p=drawer('编辑本页报告')
 add(p,'small','保留原引用编号和出处，编辑后的正文需自行核验。')
 const fields=[]
 function field(name,obj,key,short=false){
  const l=add(p,'label',name,'editlabel'),f=add(l,short?'input':'textarea','')
  f.value=obj[key]||'';f.required=true;f.maxLength=short?140:2500;f.setAttribute('aria-label',name);fields.push([obj,key,f])
 }
 field('研究标题',r,'title',true);field('核心结论',r,'summary')
 r.parts.forEach((part,i)=>field('洞察 '+(i+1)+' · '+part[0],part,1))
 if(r.idea)field('产品建议',r,'idea')
 action(p,'保存修改',()=>{for(const [,,f] of fields){if(!f.value.trim()){f.focus();return}}
  fields.forEach(([o,k,f])=>o[k]=f.value.trim());r.edited=true;remember();$('drawer').close();article(r)
 },'solid')
}
function chart(root,counts){
 const max=Math.max(...Object.values(counts))
 if(!max||Object.keys(counts).length<2)return
 const fig=add(root,'figure','')
 add(fig,'figcaption','研究范围内的主帖数 · 不代表满意度或用户规模')
 Object.entries(counts).forEach(([name,n])=>{
  const row=add(fig,'div','','barrow');add(row,'span',name)
  const line=add(row,'span','','rail');add(line,'i','').style.width=n/max*100+'%'
  add(row,'strong',n.toLocaleString('en-US'))
 })
}
function article(r){shown=r;
 const el=$('result');el.replaceChildren();const a=add(el,'article','')
 const tools=add(a,'div','','controls noprint')
 action(tools,'编辑报告',()=>edit(r));action(tools,'复制报告',e=>copy(e.currentTarget,markdown(r)))
 action(tools,'打印 / PDF',()=>{window.print()});action(tools,'导出研究报告',()=>download(r),'solid')
 add(a,'div',tag(r),'tag');add(a,'h2',r.title);add(a,'p',r.summary,'lead')
 add(a,'small',context(r)+'　/　'+r.ev.length+(meta.mode==='public'?' 条来源链接':' 条来源链接'));if(window.ICCharts)window.ICCharts.mount(add(a,'div',''),r,remember);else chart(a,r.counts)
 const cited=new Set
 function cite(p,i){if(!r.ev[i])return;const b=action(p,'['+(i+1)+']',()=>evidence(r.ev[i],i,r.task_id),'cite');b.setAttribute('aria-label','查看来源 '+(i+1));cited.add(i)}
 r.parts.forEach(([h,s,ids])=>{
  const heading=add(a,'div','','heading');add(heading,'h3',h)
  action(heading,'复制洞察',e=>copy(e.currentTarget,[h,s,...ids.map(i=>legal(r.ev[i])?r.ev[i].url:'')].join('\n')),'noprint')
  const p=add(a,'p',s);ids.forEach(i=>cite(p,i))
 })
 if(cited.size<r.ev.length){const p=add(a,'p','更多证据　');r.ev.forEach((_,i)=>{if(!cited.has(i))cite(p,i)})}
 if(r.idea){add(a,'h3','产品建议');add(a,'p',r.idea)}
 add(a,'h3',r.history?'下一步验证':'研究方法');add(a,'p',r.test)
 add(a,'p',r.limits,'note')
 if(r.versions?.retriever){
  const details=add(a,'details','');add(details,'summary','查看检索方法')
  const desc={R0:'全文检索',R1:'本地多语言语义检索',R2:'全文与语义检索，按名次融合',R3:'全文与语义检索，融合后再排序'}
  add(details,'p',r.limits.includes('降级')?'语义索引不可用，本次只显示全文线索。':(desc[r.versions.retriever]||'本地原帖检索')+'。查找前按产品、来源、时间和版本限定范围。引用逐字回查，无法据此确定所有反馈的发生比例。')
 }
 const print=add(a,'div','','onlyprint')
 r.ev.forEach((x,i)=>add(print,'p','['+(i+1)+'] '+sourceText(x)+'　'+x.quote+'　'+(legal(x)?x.url:'')))
 const f=add(a,'section','','follow noprint')
 add(f,'small','报告仅保存在本机。追问沿用当前模式和产品，例如“按年份对比”。')
 const follow=add(f,'input','');follow.placeholder='在公开样本中深入分析…';follow.setAttribute('aria-label','追问');follow.maxLength=130
 function deepen(){
  if(!follow.value.trim()){follow.focus();return}
  deepenReport(r,follow.value.trim())
 }
 follow.onkeydown=e=>{if(e.key==='Enter'&&!e.isComposing)deepen()}
 action(f,'深入分析',deepen,'solid');action(f,'重新研究',()=>run(r.request));action(f,'新建研究',()=>home(true))
}



function home(reset=false){
 stop();current++;document.body.classList.remove('busy');$('work').hidden=true;$('notice').textContent='';window.scrollTo(0,0)
 if(reset===true){bound.reset();$('query').value='';document.querySelectorAll('#menu input:checked').forEach(c=>c.click())}
 draw()
}
$('home').onclick=$('brand').onclick=()=>home(true);$('back').onclick=()=>home()
function work(q){
 $('drawer').close();document.body.classList.add('busy');$('work').hidden=false;$('steps').open=true
 $('steps').firstChild.textContent='整理公开样本';$('events').replaceChildren();$('result').replaceChildren()
 $('goal').textContent=q;window.scrollTo(0,0)
}
function steps(items){$('steps').open=false;$('steps').firstChild.textContent='查看执行记录 · '+items.length+' 步'}
$('past').onclick=()=>{
 const p=drawer('研究历史')
 add(p,'p',historyList.length?'当前浏览器自动保存最近 20 份，可随时清空。':'尚无完成的研究。记录只保存在此浏览器。')
 historyList.forEach(([r,items])=>action(p,r.edited?r.title:r.q,()=>{
  stop();current++;work(r.q);steps(items);items.forEach(t=>add($('events'),'li',t));article(r)
 }))
 if(historyList.length)action(p,'清空历史',e=>{
  if(e.currentTarget.textContent==='再次点击确认清空'){historyList=[];remember();$('drawer').close()}
  else e.currentTarget.textContent='再次点击确认清空'
 })
}
function failed(req,message){
 const el=$('result');el.replaceChildren();add(el,'p',message)
 action(el,'修改问题',()=>{home();$('query').value=req.question||'';$('query').focus()})
 action(el,'重试',()=>run(req),'solid');action(el,'查看精选案例',()=>run({case:0}))
}
$('form').onsubmit=e=>{e.preventDefault();if(meta?.engine==='archive'){$('cases').firstChild.focus();return};const q=$('query').value.trim();if(!q){$('notice').textContent='请输入一个研究问题，或选择下方案例。';$('query').focus();return}if(meta)run({question:q,products:[...selected],...bound.range()})}
$('query').onkeydown=e=>{if(e.key==='Enter'&&!e.shiftKey&&!e.isComposing){e.preventDefault();$('form').requestSubmit()}}
 function menu(products,keep){
  $('menu').replaceChildren();selected=[]
  const choice=()=>{$('scope').querySelector('span').textContent=selected.length===1?selected[0].replace('Stable Diffusion WebUI','SD WebUI'):selected.length?selected.length+' 款产品':'全部产品'}
  products.forEach(p=>{
   const l=add($('menu'),'label',''),c=add(l,'input','');c.type='checkbox';l.append(p)
   c.onchange=()=>{selected=c.checked?[...selected,p]:selected.filter(n=>n!==p);choice();if(range.sources?.length){range.sources=[];$('range').textContent='来源与时间'}}
   if(keep.includes(p)){c.checked=true;selected.push(p)}
  });choice()
 }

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
 T03:[/工作流|节点|workflow/i,'已有工作流的局部修改可能需要重复操作。','提供局部执行入口，复测修改单一节点后的运行范围。'],
 T04:[/提示词|prompt/i,'用户可能需要保留并找回已有提示词。','提供提示词历史，用重新打开任务验证可恢复性。'],
 T06:[/画质|模糊|细节|质量/i,'用户关注生成结果的清晰度与细节。','固定输入，对比不同参数的细节保留情况。'],
 T07:[/通知|提醒|长任务/i,'长任务可能需要用户反复检查进度。','测试完成通知能否帮助及时返回任务。'],
 T10:[/发现|搜索|功能入口/i,'已有功能可能难以定位。','测试按创作目标查找入口是否更容易。'],
 T01:[/安装|下载|启动|部署|install/i,'安装中断时，用户需要知道失败环节和如何继续。','按下载、依赖、启动分段展示错误与重试入口。'],
 T02:[/模型|路径|目录|权重|配置|识别|checkpoint|model/i,'文件已在本地，用户仍可能无法找到或加载权重。','提供目录扫描结果、格式要求和加载失败原因。'],
 T05:[/局部|重绘|遮罩|蒙版|编辑|mask|inpaint/i,'选择编辑区域与控制调整范围可能需要额外操作。','在遮罩面板提供可预览的范围控制，并分别验证触屏和桌面操作。'],
 T08:[/显存|内存|中断|cuda|vram|oom/i,'资源不足可能使连续生成中断。','在批处理前提示资源需求，验证降低批次大小后能否继续。'],
 T09:[/复用|导出|元数据|参数|恢复|png|lora|metadata/i,'作品导出再打开后，原有设置可能难以还原。','显示参数兼容性和未能恢复的字段，测试导出再导入。']
}
const aliases=[/comfy/i,/invoke/i,/fooocus/i,/krita/i,/swarm/i,/webui|a1111|automatic1111|stable diffusion/i]
const byName=Object.fromEntries(['ComfyUI','InvokeAI','Fooocus','Krita AI Diffusion','SwarmUI','Stable Diffusion WebUI'].map((p,i)=>[p,aliases[i]]))
const limit='公开摘要为定向选取的 132 条 GitHub 主帖线索，不代表历史 25,237 条研究记录的分布、独立用户数或当前版本缺陷。'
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
function offlineReport(req){
 const items=[]
 work(req.question||sample.cases[req.case].q)
 try{
  const r=req.response||build(req)
  r.request=req.retry||req;r.task_id=crypto.randomUUID()
  if(r.activities)items.push(...r.activities);else items.push(r.history?'打开历史案例，沿用原有研究范围':'按产品、日期和主题筛选公开摘要')
  if(!r.ev.every(x=>legal(x)&&r.scope.products.includes(x.product))||unique(r.ev.map(x=>x.url)).length!==r.ev.length)throw Error('来源范围校验失败')
  items.push('核对产品与来源链接，保留 '+r.ev.length+' 条，不检查外站可用性')
  if(!r.hosted)r.chart=distribution(r,/年|趋势/.test(r.q)?'年份':/对比|产品/.test(r.q)?'产品':'主题')
  items.push(r.hosted?'按产品与年份汇总主帖图表':'按关联来源生成图表')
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
 add(p,'p','浏览器分析模式只在本机计算。支持按产品、年份、主题词和双引号中的关键词筛选。多主题取并集。未识别的修饰词不会自动成为筛选条件，请核对报告口径。')
 add(p,'p','历史案例保留原研究结论，图表只统计所附链接。追问转为公开样本分析。记录保留在当前浏览器，请勿输入私人信息。')
 add(p,'p','全库研究基于 25,238 条主帖汇总、24,395 条可检索反馈，调用受控统计、检索和来源核验工具。可选 AI 研究使用腾讯混元 HY4 Flash，模型只接收研究意图、产品范围、公开摘要或汇总数据。AI 生成的假设需要核验。GitHub 同步仅限本地版。')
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
$('mode').textContent=''
$('source').textContent='GitHub Issues　·　6 款创作工具　·　历史案例与公开样本分开统计'
$('query').placeholder='试试「安装和模型配置有哪些障碍？」'
sample.cases.forEach(({q},i)=>{
 const b=action($('cases'),q,()=>run({case:i}),'case')
 b.insertAdjacentHTML('afterbegin',icon(['book','flow','pair'][i]));b.insertAdjacentHTML('beforeend',icon('arrow'))
})
