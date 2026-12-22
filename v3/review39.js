// The local report owns its review. No separate tracking store or cloud write.
function reviewText(r){
 const a=r.review39
 if(!a)return ''
 const b=r.decision39||{},s=['','## 竞品评审记录',a.topic+' · '+r.scope.from+' 至 '+r.scope.to+' · '+a.version+' · '+a.fingerprint,
 md(r.audit.grade+' · '+r.audit.advice),
 '规则提及率 = 子主题命中主帖 ÷ 本产品可检索主帖。同一主帖可命中多项。零命中不等于问题不存在。','']
 for(const c of a.cells)s.push('- '+c.product+' / '+c.topic+'　'+c.n+'/'+c.den+'　'+(c.rate==null?'无覆盖':c.rate+'%'))
 s.push('','### 研究者判断 · '+(b.status||'待核实'),md(b.note||'未填写判断'), '下一步　'+md(b.next||'待制定'))
 for(const item of b.pins||[])if(legal(item))s.push('- '+item.label+' · '+item.product+' / '+item.topic+' · '+item.day+' · '+item.url)
 return s.join('\n')
}
function reviewDesk(r,anchor){
 const a=r.review39
 if(!a)return
 const state=r.decision39 ||= {status:'待核实',note:'',next:'',pins:[]}
 const root=document.createElement('section')
 root.className='reviewDesk'
 root.setAttribute('aria-label','竞品评审')
 anchor.before(root)
 const head=add(root,'div','','rvHead')
 add(head,'b',a.topic+' · '+(a.products.length>1?'竞品对照':'主题核查'))
 add(head,'span',r.scope.from+' — '+r.scope.to+'　/　GitHub Issues')
 action(head,'沿用范围新建研究',()=>reuseScope39(a.products,r.scope.from,r.scope.to,r.q))
 const grid=add(root,'div','','rvGrid')
 const main=add(grid,'div','','rvMain')
 const top=add(main,'div','','rvHead')
 add(top,'strong','子主题提及率')
 const unit=add(top,'select','')
 unit.setAttribute('aria-label','对比指标')
 for(const t of ['提及率','主帖数'])unit.add(new Option(t,t))
 const warning=add(main,'div','','rvWarning')
 const matrix=add(main,'div','','rvMatrix')
 const explain=add(main,'div','','rvExplain')
 const spec=add(main,'details','')
 add(spec,'summary','查看指标定义与数据范围')
 add(spec,'p','命中主帖按产品、子主题和原帖编号去重，分母为同期该产品可检索主帖。子主题可重叠。只表示 GitHub 讨论情况，不能推断故障率或满意度。')
 add(spec,'small',a.version+' · 报告指纹 '+a.fingerprint+' · 每格最多保留最近 '+a.limit+' 条索引。')
 const aside=add(grid,'div','','rvSide')
 const notes=add(root,'details','','rvNotes')
 const summary=add(notes,'summary','')
 add(notes,'p','打开原帖核验后再标记。标记表示你对该子主题的判断，不计入规则统计。')
 const fields=add(notes,'div','','rvFields')
 const status=add(add(fields,'label','评审状态'),'select','')
 for(const t of ['待核实','补充研究','进入需求评审','暂缓'])status.add(new Option(t,t))
 status.value=state.status
 const tip=add(notes,'small','仅保存在此浏览器的报告中，清空历史会一并清除。')
 tip.setAttribute('role','status')
 function persist(){
   try{localStorage.setItem(histKey(),JSON.stringify(historyList.slice(0,20)));tip.textContent='已保存到此浏览器 · 导出研究报告可带走记录'}
   catch{tip.textContent='本地存储失败，请立即导出研究报告'}
 }
 action(notes,'导出评审记录',()=>{
   const link=document.createElement('a');link.download='review-'+a.fingerprint+'.md'
   link.href=URL.createObjectURL(new Blob([(V3.fixture?'合成演练 · 非真实反馈\n':'')+'# '+md(r.title)+'\n'+reviewText(r)],{type:'text/markdown;charset=utf-8'}));link.click()
   setTimeout(()=>URL.revokeObjectURL(link.href),2000);track('review_export',r.task_id)
 },'rvExport')
 const pins=add(notes,'div','','rvPins')
 function refresh(){
   summary.textContent='评审记录　·　'+state.status+'　/　已选 '+state.pins.length+' 条线索'
   pins.replaceChildren()
   for(const x of state.pins){
     if(!legal(x))continue
     const row=add(pins,'div','','rvHead')
     const link=add(row,'a',x.product+' #'+x.number+' · '+x.topic+' · '+x.label+' ↗')
     link.href=x.url;link.target='_blank';link.rel='noopener noreferrer'
     action(row,'移除',()=>{state.pins=state.pins.filter(v=>v!==x);persist();refresh();show()})
   }
 }
 status.onchange=()=>{state.status=status.value;persist();refresh()}
 for(const [k,label,ph] of [['note','研究判断','哪些结论有依据？还缺什么？'],['next','下一步验证','准备验证什么，如何判断？']]){
   const input=add(add(fields,'label',label),'textarea','')
   input.placeholder=ph;input.value=state[k];input.maxLength=600
   input.oninput=()=>{state[k]=input.value;persist()}
 }
 let current=a.cells.find(c=>c.product===state.product&&c.topic===state.topic)||a.cells.find(c=>c.n)||a.cells[0],page=0
 function draw(){
   matrix.replaceChildren()
   const table=add(matrix,'table','')
   const header=add(add(table,'thead',''),'tr','')
   add(header,'th','分析维度')
   a.products.forEach(p=>add(header,'th',p))
   const tbody=add(table,'tbody','')
   const value=c=>unit.value==='提及率'?c.rate:c.n
   const max=Math.max(0.01,...a.cells.map(value))
   for(const topic of new Set(a.cells.map(c=>c.topic))){
     const tr=add(tbody,'tr','')
     add(tr,'th',topic)
     for(const c of a.cells.filter(c=>c.topic===topic)){
       const btn=action(add(tr,'td',''),'',()=>{
         current=c;page=0;state.product=c.product;state.topic=c.topic;persist()
         for(const el of matrix.querySelectorAll('button'))el.setAttribute('aria-pressed',String(el===btn))
         show()
         if(innerWidth<860)aside.scrollIntoView({block:'nearest'})
       },'rvCell')
       btn.setAttribute('aria-label',c.product+' '+topic+' '+c.n+' 条')
       btn.setAttribute('aria-pressed',String(c===current))
       add(btn,'b',c.den?(unit.value==='提及率'?c.rate.toFixed(2)+'%':c.n+' 条'):'无覆盖')
       const bar=add(btn,'meter','');bar.min=0;bar.max=max;bar.value=value(c)||0
       add(btn,'small',c.n+' / '+c.den)
     }
   }
 }
 function show(){
   const c=current
   const peers=a.cells.filter(x=>x.topic===c.topic)
   const sizes=peers.map(x=>x.den)
   const risks=[]
   if(!Math.min(...sizes))risks.push('缺少同期覆盖')
   else if(Math.max(...sizes)>=5*Math.min(...sizes))risks.push('可检索样本相差至少 5 倍')
   if(peers.some(x=>x.n<5))risks.push('有产品命中不足 5 条')
   warning.textContent=risks.length?risks.join('，')+'。请核查个案，勿作体验排名。':'规则命中仅说明主题被提及，请核查是否为同一场景。'
   aside.replaceChildren()
   explain.textContent='选择数值核查原帖 · '+(unit.value==='提及率'?'命中主帖 / 可检索主帖':'同帖可命中多个维度')+' · 条形按本表最大值缩放'
   add(aside,'small','来源核查　/　'+c.product)
   add(aside,'strong',c.topic+'　'+c.n+' 条')
   if(!c.n){add(aside,'p',c.den?'未命中当前规则。可扩大时间或换同义词检索，不能据此排除问题。':'所选范围没有可检索主帖，请调整时间。');return}
   const list=c.records
   if(list.length<c.n)add(aside,'small','仅展示最近 '+list.length+' 条')
   for(const [number,day,signal] of list.slice(page*3,page*3+3)){
     const url='https://github.com/'+c.repo+'/issues/'+number
     if(!legal({url}))continue
     const row=add(aside,'div','','rvRow')
     const meta=add(row,'div','')
     const link=add(meta,'a','#'+number+' ↗')
     link.href=url;link.rel='noopener noreferrer';link.target='_blank'
     link.onclick=()=>track('evidence_view',r.task_id)
     add(meta,'small',day+' · '+signal)
     const select=add(row,'select','')
     select.setAttribute('aria-label','标记 '+c.product+' #'+number)
     for(const name of ['加入评审','支持线索','可能反例','待核实'])select.add(new Option(name,name))
     const same=x=>x.url===url&&x.topic===c.topic
     select.selectedIndex=0
     const old=state.pins.find(same)
     if(old)select.value=old.label
     select.onchange=()=>{
       state.pins=state.pins.filter(x=>!same(x))
       if(select.selectedIndex)state.pins.push({product:c.product,number,url,day,topic:c.topic,label:select.value})
       refresh();notes.open=true;persist()
     }
   }
   const pager=add(aside,'div','','rvHead')
   action(pager,'上一页',()=>{page--;show()}).disabled=!page
   add(pager,'span',page+1+' / '+Math.ceil(list.length/3))
   action(pager,'下一页',()=>{page++;show()}).disabled=(page+1)*3>=list.length
 }
 unit.onchange=()=>{draw();show()}
 refresh();draw();show()
 notes.open=!!(state.note||state.next||state.pins.length)
}
const report39=article,export39=markdown
article=r=>{report39(r);const box=$('result').querySelector('.boundary');if(box)reviewDesk(r,box)}
markdown=r=>export39(r)+'\n'+reviewText(r)

function reuseScope39(products,from,to,question){
 home()
 menu(meta.products,products)
 $('chips').querySelectorAll('button').forEach((b,i)=>b.setAttribute('aria-pressed',i===0?!selected.length:selected.includes(b.textContent)))
 $('dateA').value=from
 $('dateB').value=to
 $('period').value='custom'
 $('dateA').onchange()
 choice.value='auto'
 $('query').value=question
 forecast()
 $('query').focus()
 $('query').select()
}
if(V3.full && new URLSearchParams(location.search).get('example')==='workflow'){
 reuseScope39(['InvokeAI','ComfyUI'],'2025-01-01','2025-12-31','对比 InvokeAI 和 ComfyUI 2025 年工作流子主题差异')
}
