// Explicit consent per paid research. Basic functions never depend on inference.
const options=add($('mode'),'div','')
const mode=add(options,'select','')
mode.setAttribute('aria-label','研究方式')
mode.add(new Option('浏览器分析 · '+notes.length+' 条','local'))
const indicator=add(options,'p','正在检查研究库…')
let hostedCount=0, serial=0
function describe(){
 indicator.textContent=['ai','deep'].includes(mode.value)?'混元按需判读脱敏短片段，每次最多 '+(mode.value==='deep'?56:16)+' 条。仅支持已配置主题，其他问题使用汇总或摘要。每天最多 5 次，请勿输入个人信息。':
 mode.value==='sql'?'25,238 条历史主帖 · 24,395 条可检索 · 研究数据面板提供 132 条精选摘要。':'本机计算 · 不调用大模型'
}
mode.onchange=describe
fetch('./api/state',{signal:AbortSignal.timeout(9000)}).then(x=>x.json()).then(x=>{
 hostedCount=x.count
 mode.add(new Option('全库研究 · '+x.count+' 条','sql'))
 if(x.ai){
  mode.add(new Option('AI 标准研究 · 混元','ai'))
  mode.add(new Option('AI 深度研究 · 混元','deep'))
 }
 mode.value='sql';describe()
 if(x.ai){
  const enable=add(options,'button','启用混元分析')
  enable.type='button'
  enable.onclick=()=>{mode.value='ai';mode.onchange();$('query').focus()}
  mode.onchange=()=>{enable.hidden=['ai','deep'].includes(mode.value);describe()}
 }
}).catch(()=>indicator.textContent='研究库暂不可用，可继续浏览器分析。')
function stop(){serial++}
async function run(req){
 const id=++serial
 if(!req.skill&&mode.value==='local'||req.case!=null||req.exact)return offlineReport(req)
 const ai=['ai','deep'].includes(mode.value)&&!req.skill
 const depth=ai?(mode.value==='deep'?'deep':'standard'):undefined
 let q=req.parent?req.parent+' · '+req.question:req.question
 work(q)
 $('steps').firstChild.textContent='' + (ai?'正在请求混元研究，完成后可查看实际判读记录…':'正在核对主帖范围与检索证据…') + ''
 const fallback=()=>{
  failed(req,'研究服务暂不可用。可切换到浏览器分析继续。')
  action($('result'),'改用浏览器分析',()=>offlineReport(req))
 }
 try{
  const res=await fetch('./api/research',{method:'POST',headers:{'Content-Type':'application/json'},
   body:JSON.stringify({skill:req.skill,question:q,products:req.products,from:req.from,to:req.to,ai,depth}),signal:AbortSignal.timeout(95000)})
  const r=await res.json()
  if(id!==serial)return
  if(!res.ok){
   $('steps').firstChild.textContent='未完成研究'
   if(res.status>=500)return fallback()
   const conflict=/时间冲突：问题指定 (\d{4}-\d{2}-\d{2}) 至 (\d{4}-\d{2}-\d{2})/.exec(r.error||'')
   if(conflict){
    $('steps').firstChild.textContent='请确认研究日期'
    add($('result'),'p',r.error)
    action($('result'),'按问题日期分析',()=>{
      $('dateA').value=conflict[1];$('dateB').value=conflict[2];$('period').value='custom';$('dateA').onchange()
      run({...req,from:conflict[1],to:conflict[2]})
    },'solid')
    action($('result'),'返回修改问题',()=>{home();$('query').value=req.question})
    return
   }
   failed(req,r.error||'请检查研究范围。')
   action($('result'),'使用浏览器摘要',()=>offlineReport(req))
   return
  }
  r.scope.version='历史主帖 '+hostedCount+' 条'
  r.limits=r.limits.replace('本机','服务端')
  offlineReport({question:q,response:r,retry:req})
 }catch{if(id===serial)fallback()}
}
const ex=document.getElementById('examples')
ex.insertAdjacentHTML('beforebegin','<button class="descend" type="button">往下看研究案例 ↓</button>')
ex.insertAdjacentHTML('afterbegin','<small>02　/　FIELD NOTES</small><h2>从一个具体问题出发</h2>')
ex.insertAdjacentHTML('beforeend','<button class="descend">查看反馈分布 ↓</button>')
const stats=document.createElement('section')
stats.id='distribution'
ex.after(stats)
const counts=[['ComfyUI',9257],['Stable Diffusion WebUI',7702],['InvokeAI',4063],['Krita AI Diffusion',1747],['Fooocus',1438],['SwarmUI',1031]]
stats.innerHTML='<small>03　/　SOURCES</small><h2>研究依据来自哪里？</h2><p>六款工具，共 25,238 条 GitHub 主帖。数量反映收录规模，不能代表用户满意度。</p>'+counts.map(([name,n])=>'<div class="distrow"><span>'+name+'</span><i style="width:'+n/92.57+'%"></i><b>'+n.toLocaleString()+'</b></div>').join('')+'<aside>核验一条反馈 · Stable Diffusion WebUI<br>摘要　JPEG 输出的 EXIF 中缺少提示词文本。<br><a target="_blank" rel="noopener" href="https://github.com/AUTOMATIC1111/stable-diffusion-webui/issues/270">查看 GitHub 原帖 ↗</a></aside><button class="descend">回到提问 ↑</button>'
document.querySelectorAll('.descend').forEach((b,i)=>b.onclick=()=>[ex,stats,document.body][i].scrollIntoView({behavior:matchMedia('(prefers-reduced-motion:reduce)').matches?'instant':'smooth'}))
const spread=document.createElement('div')
spread.className='spread'
spread.innerHTML='<div class="readings"></div><div class="side"><small>研究方法　/　HOW IT WORKS</small><h3>从反馈到判断</h3><p>01　限定产品和日期，核对样本范围。</p><p>02　检索使用场景，回到原帖核验。</p><p>03　区分事实与假设，提出验证方案。</p><button data-nav="about">查看完整研究方法 ↗</button><hr><strong>最近的研究</strong><p id="recentNote"></p><button data-nav="past">打开历史研究 ↗</button></div>'
ex.insertBefore(spread,ex.querySelector('.descend'))
spread.firstChild.append(ex.querySelector('.sub'),document.getElementById('cases'))
function recentPreview(){document.getElementById('recentNote').textContent=historyList.length?historyList[0][0].title||historyList[0][0].q:'完成首份报告后，可以从这里继续研究。'}
recentPreview()
new IntersectionObserver(recentPreview).observe(spread)
const grid=document.createElement('div')
grid.className='spread datawide'
grid.innerHTML='<div><h3>按产品查看</h3></div><div><h3>年度反馈趋势</h3><div class="years">'+[4016,7332,5944,4480,3466].map((v,i)=>'<div><b>'+v.toLocaleString()+'</b><i style="height:'+v/48+'px"></i>'+(2022+i)+'</div>').join('')+'</div><small>按创建年份汇总 · 首尾年份覆盖不完整</small></div>'
stats.querySelector('aside').before(grid)
grid.firstChild.append(...stats.querySelectorAll('.distrow'))
grid.firstChild.insertAdjacentHTML('beforeend','<button data-nav="library">浏览精选反馈 ↗</button>')
grid.lastChild.insertAdjacentHTML('beforeend','<button data-nav="analysis">进入数据分析 ↗</button>')
document.querySelectorAll('[data-nav]').forEach(b=>b.onclick=()=>document.getElementById(b.dataset.nav).click())
const destinations={
 library:['浏览反馈','查找用户反馈','筛选 132 条精选摘要，点击来源核验原帖，或将筛选结果生成图表。'],
 analysis:['看图表','反馈分布',''],
 past:['我的报告','继续上次研究','在本机重新打开报告，查看引用或继续编辑。'],
 about:['研究说明','研究结论从何而来？','了解数据范围、研究步骤和证据边界。']
}
const surface=document.getElementById('drawer')
const topNav=id=>document.querySelectorAll('nav button').forEach(b=>b.classList.toggle('selected',b.id===id))
function leavePage(){
 if(surface.open)surface.close()
 delete surface.dataset.page
 topNav('home')
}
function openWorkspace(title){
 const key={'研究数据':'library','研究历史':'past','研究方法':'about'}[title]
 leavePage()
 if(!key){surface.showModal();return}
 surface.dataset.page=key
 topNav(key)
 document.getElementById('caption').textContent=destinations[key][1]
 surface.querySelector('.introline').textContent=destinations[key][2]
 surface.show()
 window.scrollTo(0,0)
}
document.querySelector('main').before(surface)
const hint=document.createElement('p')
hint.className='introline'
surface.firstElementChild.after(hint)
surface.addEventListener('close',()=>{if(!surface.open)leavePage()})
document.addEventListener('keydown',e=>{if(e.key==='Escape'&&surface.dataset.page)leavePage()})
for(const [id,[label]] of Object.entries(destinations))document.getElementById(id).textContent=label
for(const id of ['brand','home'])document.getElementById(id).addEventListener('click',leavePage,true)
const chartAction=document.getElementById('analysis').onclick
document.getElementById('analysis').onclick=()=>{
 leavePage()
 if(document.body.classList.contains('busy'))return chartAction()
 topNav('analysis')
 stats.scrollIntoView({block:'start'})
}
grid.querySelector('[data-nav="analysis"]').onclick=()=>chartAction()
document.addEventListener('scroll',()=>{if(!surface.open&&!document.body.classList.contains('busy'))topNav(stats.getBoundingClientRect().top<innerHeight*.42?'analysis':'home')},{passive:true})
;(()=>{const bench=document.createElement('section')
bench.id='bench'
bench.innerHTML='<div class="scopeLine"><strong>01　研究范围</strong><label>数据源　<select aria-label="数据源"><option>GitHub Issues</option></select></label><label>起始日期　<input type="date" id="dateA"></label><label>结束日期　<input type="date" id="dateB"></label></div><div id="chips"><span>研究产品</span></div><div class="quick"><strong>02　选择分析</strong></div>'
$('form').before(bench)
bench.append($('fox'))
const chips=$('chips')
function syncChips(){
 chips.querySelectorAll('button').forEach((b,i)=>b.setAttribute('aria-pressed',i===0?!selected.length:selected.includes(b.textContent)))
}
for(const name of ['全部产品',...meta.products]){
 const b=add(chips,'button',name)
 b.onclick=()=>{menu(meta.products,name==='全部产品'?[]:selected.includes(name)?selected.filter(x=>x!==name):[...selected,name]);syncChips()}
}
syncChips()
const dates=()=>{range={};if($('dateA').value)range.from=$('dateA').value;if($('dateB').value)range.to=$('dateB').value
 const ok=!range.from||!range.to||range.from<=range.to
 $('notice').textContent=ok?'':'结束日期不能早于起始日期';return ok}
$('dateA').onchange=$('dateB').onchange=dates
for(const [name,q] of [['反馈量对比','按产品统计反馈数量'],['年度趋势','按年统计主帖数量趋势'],['竞品对比','竞品对比'],['稳定性反馈','分析崩溃、卡死与生成中断的使用痛点'],['生成效果反馈','分析生成质量和画面瑕疵的使用痛点'],['创作效率反馈','分析工作流复用和创作效率痛点']]){
 const b=add(bench.querySelector('.quick'),'button',name)
 b.onclick=()=>{if(dates())run({skill:name,question:q,products:[...selected],...range})}
}
$('query').placeholder='或者直接提问，比如：模型配置时，新手最容易卡在哪里？'
$('form').addEventListener('submit',e=>{if(!dates()){e.stopImmediatePropagation();e.preventDefault()}},true)
for(const id of ['home','brand'])$(id).addEventListener('click',()=>{$('dateA').value=$('dateB').value='';syncChips()})
const bundles=[]
const keep=action($('mode'),'button','查看合并报告（0）',()=>{
 if(!bundles.length)return
 const panel=drawer('合并报告')
 bundles.forEach(t=>add(panel,'p',t.split('\n')[0]))
 action(panel,'导出合并报告',()=>{const link=document.createElement('a');link.download='研究合集.md';link.href=URL.createObjectURL(new Blob([bundles.join('\n\n---\n\n')],{type:'text/markdown'}));link.click();setTimeout(()=>URL.revokeObjectURL(link.href),2000)},'solid')
})
keep.hidden=true
new MutationObserver(()=>{
 const bar=document.querySelector('#result .controls')
 if(!bar||bar.querySelector('.join'))return
 if(shown.matrix){
 const box=document.createElement('div');box.style.overflowX='auto'
 const table=add(box,'table','','metrics')
 shown.matrix.forEach((row,i)=>{const tr=add(table,'tr','');row.forEach(v=>add(tr,i?'td':'th',String(v)))})
 document.querySelector('#result .lead').after(box)
 }
 const b=action(bar,'加入报告',()=>{bundles.push(markdown(shown));b.disabled=true;b.textContent='已加入';keep.hidden=false;keep.textContent='查看合并报告（'+bundles.length+'）'},'join')
}).observe($('result'),{childList:true})

})();
;(()=>{
 const pick=document.createElement('select')
 pick.id='period';pick.setAttribute('aria-label','快捷时间')
 for(const [n,t] of [['1','近一个月'],['3','近三个月'],['6','近半年'],['12','近一年'],['all','全部时间'],['custom','自定义']])pick.add(new Option(t,n))
 const a=$('dateA'),b=$('dateB')
 b.parentElement.after(pick)
 pick.onchange=()=>{
  if(pick.value==='custom'){a.focus();return}
  if(!pick.value||pick.value==='all'){a.value=b.value=''}
  else{
   const now=new Date(),y=now.getFullYear(),m=now.getMonth(),d=now.getDate(),target=m-Number(pick.value)
   const format=t=>t.toISOString().slice(0,10)
   const last=new Date(Date.UTC(y,target+1,0)).getUTCDate()
   a.value=format(new Date(Date.UTC(y,target,Math.min(d,last)+1)))
   b.value=format(new Date(Date.UTC(y,m,d)))
  }
  a.onchange()
 }
 for(const field of [a,b])field.addEventListener('input',()=>{pick.value=a.value||b.value?'custom':'all'})
 for(const id of ['brand','home'])$(id).addEventListener('click',()=>{pick.value='1';pick.onchange()})
 pick.value='1';pick.onchange()
})()
