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
 $('caption').textContent=title;$('panel').replaceChildren();$('drawer').showModal();$('drawer').scrollTop=0;return $('panel')
}
$('close').onclick=()=>$('drawer').close()
$('drawer').onclick=e=>{if(e.target.id==="drawer"&&e.clientX<$('drawer').getBoundingClientRect().left)$('drawer').close()}


const post=(path,obj,signal)=>fetch(path,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(obj),signal})
function track(event,task_id,value){return post('/event',{event,task_id,value}).then(r=>r.ok).catch(()=>false)}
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
 try{sessionStorage.setItem(histKey(),JSON.stringify(historyList.slice(0,20)))}catch{add($('result'),'p','浏览器存储不可用，刷新前请导出报告。')}
}
function context(r){
 let ran=r.scope||{},window=[ran.from||meta.dates[0],ran.to||meta.dates[1]].join(' — ')
 if(r.history)return window+'　·　历史研究样本 '+Object.values(r.counts).reduce((a,b)=>a+b,0).toLocaleString('en-US')+' 条主帖（图表仅统计案例链接）'
 if(!Object.keys(r.counts).length)return (ran.version||'历史快照')+'　·　'+window+'　·　仅检索案例，未做总体统计'
 return (ran.version||ran.data_version||'历史快照')+'　·　'+window+'　·　'+(ran.layer||'L1')+' 合计 '+Object.values(r.counts).reduce((a,b)=>a+b,0).toLocaleString('en-US')+(meta.mode==='public'?' 条收录链接':' 条主帖')
}
function tag(r){
 return (r.channel?r.channel+' · ':'')+(r.history?'历史研究案例':meta.mode==='public'?'公开案例来源统计':r.engine==='model'?'AI 辅助研究':r.engine==='model-chart'?'模型选图 · 本地统计':r.engine==='fallback'?'本地结果 · 模型输出未采用':'本地规则研究')+(r.edited?' · 已手动编辑，修改内容未复核':'')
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
function article(r){
 const el=$('result');el.replaceChildren();const a=add(el,'article','')
 const tools=add(a,'div','','controls noprint')
 action(tools,'编辑报告',()=>edit(r));action(tools,'复制报告',e=>copy(e.currentTarget,markdown(r)))
 action(tools,'打印 / PDF',()=>{window.print()});action(tools,'导出研究报告',()=>download(r),'solid')
 add(a,'div',tag(r),'tag');add(a,'h2',r.title);add(a,'p',r.summary,'lead')
 add(a,'small',context(r)+'　/　'+r.ev.length+(meta.mode==='public'?' 条来源链接':' 条展示引文'));if(window.ICCharts)window.ICCharts.mount(add(a,'div',''),r,remember);else chart(a,r.counts)
 const cited=new Set
 function cite(p,i){if(!r.ev[i])return;const b=action(p,'['+(i+1)+']',()=>evidence(r.ev[i],i,r.task_id),'cite');b.setAttribute('aria-label','查看原始证据 '+(i+1));cited.add(i)}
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
 const feedback=add(f,'div','','controls')
 if(r.vote)add(feedback,'small','已记录评价')
 else{
  add(feedback,'small','这份报告对你有帮助吗？')
  for(let [v,t] of [['helpful','有帮助'],['unhelpful','需改进']])action(feedback,t,async()=>{
   if(await track('feedback_submit',r.task_id,v)){r.vote=v;feedback.textContent='已记录评价';remember()}
   else feedback.textContent='未能记录反馈'
  })
 }
 if(meta.engine==='archive'||meta.mode==='public'){action(f,'返回精选案例',()=>home(true));return}
 const follow=add(f,'input','');follow.placeholder='沿用产品和主题，继续提问…';follow.setAttribute('aria-label','追问');follow.maxLength=130
 function deepen(){
  if(!follow.value.trim()){follow.focus();return}
  const topic=(r.scope?.topics||[]).join(' '), previous=topic||r.q.slice(-52)
  const question=previous+' · '+follow.value.trim()
  track('follow_up',r.task_id);run(bound.deep(r,question,follow.value.trim()))
 }
 follow.onkeydown=e=>{if(e.key==='Enter'&&!e.isComposing)deepen()}
 action(f,'深入分析',deepen,'solid');action(f,'重新执行研究',()=>run({question:r.q,products:r.scope?.products||Object.keys(r.counts),from:r.scope?.from,to:r.scope?.to,sources:r.scope?.sources||[],version:'latest'}));action(f,'新建研究',()=>home(true))
}


let active
function stop(){
 if(!active)return
 const prior=active;active=null;current++
 prior.controller.abort();post('/cancel',{task_id:prior.id}).catch(()=>{})
 $('cancel').hidden=true;$('steps').firstChild.textContent='已停止等待'
 failed(prior.req,'已停止接收本次研究，取消请求已发出。')
}
$('cancel').onclick=stop
function home(reset=false){
 stop();current++;document.body.classList.remove('busy');$('work').hidden=true;$('notice').textContent='';window.scrollTo(0,0)
 if(reset===true){bound.reset();$('query').value='';document.querySelectorAll('#menu input:checked').forEach(c=>c.click())}
 draw()
}
$('home').onclick=$('brand').onclick=()=>home(true);$('back').onclick=()=>home()
function work(q){
 $('drawer').close();document.body.classList.add('busy');$('work').hidden=false;$('steps').open=true
 $('steps').firstChild.textContent='研究请求已提交';$('events').replaceChildren();$('result').replaceChildren()
 $('goal').textContent=q;window.scrollTo(0,0)
}
function steps(items){$('steps').open=false;$('steps').firstChild.textContent='查看执行记录 · '+items.length+' 步'}
$('past').onclick=()=>{
 const p=drawer('研究历史')
 add(p,'p',historyList.length?'仅此标签页保存最近 20 份，关闭标签页后清除。':'尚无完成的研究。记录只保存在此标签页。')
 historyList.forEach(([r,items])=>action(p,r.edited?r.title:r.q,()=>{
  stop();current++;work(r.q);steps(items);items.forEach(t=>add($('events'),'li',t));article(r)
 }))
 if(historyList.length)action(p,'清空历史',e=>{
  if(e.currentTarget.textContent==='再次点击确认清空'){historyList=[];remember();$('drawer').close()}
  else e.currentTarget.textContent='再次点击确认清空'
 })
}
$('method').onclick=()=>{
 if(!meta)return
 const p=drawer('研究方法');add(p,'h3','先确认范围，再回到原文')
 add(p,'p','历史精选案例覆盖 '+meta.dates.join(' 至 ')+'。当前各仓库的实际覆盖以研究数据页和报告版本为准。社区活跃度、维护习惯和产品历史不同，主帖数不代表用户数、满意度或市场份额。')
 add(p,'p','主帖经清洗和隔离形成 L1。L2 为探索性 AI 标签，L3 为重点核验摘录。各层有交集，不能相加。AI 标签没有人工金标准。')
 add(p,'p','研究痛点时区分诉求与方案。比较产品时保持同一主题与时间。旅程描述可能的阻断点，优先级以证据和影响假设为依据。')
 if(meta.mode!=='public'){
  add(p,'h3','统计与原文怎么结合')
  add(p,'p','默认按问题选择统计或案例，精确数字从主帖库去重计算。案例默认使用中英词表增强全文检索。选择用户反馈深度研究、综合研究，或明确寻找相似反馈，可同时匹配词语与本地语义向量。主帖和摘录分开计数。')
  add(p,'p','全文和向量都可能遗漏反馈，尤其是隐含诉求与跨语言描述。引用能核对原文，无法保证模型的解读一定成立。')
 }
 add(p,'h3','十个研究主题');Object.entries(meta.topics).forEach(([k,v])=>add(p,'p',k+'　'+v))
}
$('explore').onclick=()=>{
 if(!meta)return
 const p=drawer('探索核验证据')
 function select(label,options){
  const el=add(p,'select','');el.setAttribute('aria-label',label);el.add(new Option(label,''))
  Object.entries(options).forEach(([id,v])=>el.add(new Option(v,id)));return el
 }
 const prod=select('全部产品',Object.fromEntries(meta.products.map(x=>[x,x]))),topic=select('全部主题',meta.topics)
 const input=add(p,'input','');input.placeholder='关键词，例如 checkpoint';input.maxLength=50;input.setAttribute('aria-label','关键词')
 action(p,'搜索证据',search,'solid')
 const out=add(p,'div','');let last=0
 async function search(){
  const id=++last;out.textContent='正在核对…'
  try{
   const res=await fetch('/explore?'+new URLSearchParams({product:prod.value,topic:topic.value,q:input.value.trim()}))
   if(!res.ok)throw Error()
   const data=await res.json();if(last!==id)return
   out.replaceChildren();add(out,'p',data.total?'命中 '+data.total+' 条 · 展示 '+data.items.length+' 条':'暂无匹配证据，请更换筛选条件。')
   data.items.forEach(x=>{
    const row=add(out,'details','');add(row,'summary',sourceText(x));row.ontoggle=()=>{if(row.open)track('evidence_view')}
    proofNode(row,x)
   })
  }catch{out.textContent='未能检索，请检查关键词或稍后重试。'}
 }
 input.onkeydown=e=>{if(e.key==='Enter'&&!e.isComposing)search()};prod.onchange=topic.onchange=search;search()
}
$('lab').onclick=()=>{
 const p=drawer('AI Lab · 离线实验'),lab=meta?.lab
 if(!lab){add(p,'p','暂无可展示的实验。');return}
 add(p,'h3',lab.title);add(p,'p',lab.summary)
 const table=add(p,'table','');const row=add(table,'tr','')
 for(const title of ['方案','通过','均时'])add(row,'th',title)
 for(const g of lab.groups){const r=add(table,'tr','');add(r,'td',g.name);add(r,'td',g.pass+'/'+g.total);add(r,'td',Number(g.seconds).toFixed(2)+' s')}
 for(const note of lab.notes)add(p,'p',note)
 add(p,'small','离线题目结果只反映对应实验条件。没有真实用户投放及线上增长验证。')
}
const names={fulltext:'查找相关资料',hybrid:'查找相关资料',scope:'确定研究范围',synthesis:'归纳研究发现',chart:'绘制图表',coverage:'检查数据覆盖',statistics:'统计样本',themes:'核对主题',evidence:'检索原文',verify:'复核出处',report:'组织报告',search:'检索关键词',journey:'用户旅程',needs:'需求汇总'}
function failed(req,message){
 const el=$('result');el.replaceChildren();add(el,'p',message)
 action(el,'修改问题',()=>{home();$('query').value=req.question||'';$('query').focus()})
 action(el,'重试',()=>run(req),'solid');action(el,'查看历史案例',()=>run({case:0}))
}
async function run(req){
 stop()
 const id=++current,start=()=>{if(id===current)work(req.question||meta.cases[req.case])},items=[]
 if(document.startViewTransition && !matchMedia('(prefers-reduced-motion: reduce)').matches)await document.startViewTransition(start).updateCallbackDone
 else start()
 if(id!==current)return
 const controller=new AbortController(),task_id=crypto.randomUUID().replaceAll('-','')
 active={controller,req,id:task_id};$('cancel').hidden=false
 const timeout=setTimeout(()=>controller.abort(),100000)
 try{
  const res=await post('/query',{...req,task_id},controller.signal)
  if(!res.ok){const x=await res.json().catch(()=>({}));if(id===current)failed(req,x.error||'服务暂时不可用，请稍后重试。');return}
  const reader=res.body.pipeThrough(new TextDecoderStream()).getReader();let buf=''
  while(true){
   const {done,value}=await reader.read();if(id!==current)return;if(done)throw Error()
   buf+=value;const parts=buf.split('\n');buf=parts.pop()
   for(const part of parts){
    if(!part.trim())continue
    const x=JSON.parse(part)
    if(x.update){bound.update(req,x);return}
    if(x.error){$('steps').firstChild.textContent='研究未完成';failed(req,x.error);return}
    if(x.status==='started')$('steps').firstChild.textContent='正在研究'
    if(x.step){
     const t=(names[x.step]||x.step)+'　·　'+x.note
     if(x.status==='running'){add($('events'),'li',t,'pending');continue}
     $('events').querySelector('.pending')?.remove();items.push(t);add($('events'),'li',t)
    }
    if(x.report){
     const r=x.report;r.task_id=task_id;r.limits ||= '历史案例基于定向反馈，不代表全部用户或当前版本缺陷。'
     steps(items);article(r);historyList.unshift([r,items]);historyList.length=Math.min(20,historyList.length);remember();return
    }
   }
  }
 }catch{if(id===current)failed(req,'连接中断或请求超时，请检查服务后重试。')}
 finally{clearTimeout(timeout);if(id===current){$('cancel').hidden=true;active=null}}
}


$('form').onsubmit=e=>{e.preventDefault();if(meta?.engine==='archive'){$('cases').firstChild.focus();return};const q=$('query').value.trim();if(!q){$('notice').textContent='请输入一个研究问题，或选择下方案例。';$('query').focus();return}if(meta)run({question:q,products:[...selected],...bound.range()})}
$('query').onkeydown=e=>{if(e.key==='Enter'&&!e.shiftKey&&!e.isComposing){e.preventDefault();$('form').requestSubmit()}}
fetch('/meta').then(r=>r.json()).then(x=>{
 meta=x;historyList=load('sessionStorage',histKey(),[]);$('go').disabled=false;track('page_view')
 $('source').textContent=(x.mode==='public'?'历史研究　·　':'本机研究样本（含摘要）　·　')+x.products.length+' 款创作工具　·　'+x.count.toLocaleString('en-US')+' 条主帖'
 $('mode').textContent=(x.mode==='test'?'内部测试 · ':'')+({rules:'本地规则研究',model:'AI 辅助研究 · 仅输入公开问题',archive:'仅开放历史案例'}[x.engine]||'')
 if(x.engine==='archive'){$('query').disabled=true;$('query').placeholder='选择下方任一历史案例，追溯研究结论与原始来源';$('go').textContent='浏览案例';$('scope').hidden=true}
 bound.initialize(x)
 x.cases.forEach((q,i)=>{const b=add($('cases'),'button',q,'case');b.insertAdjacentHTML('afterbegin',icon(['book','flow','pair'][i]));b.insertAdjacentHTML('beforeend',icon('arrow'));b.onclick=()=>run({case:i})})
}).catch(()=>{$('notice').textContent='暂时无法连接研究服务，请刷新重试。'})
