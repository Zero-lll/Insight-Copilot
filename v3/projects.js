// Personal project archive. All notes and evidence decisions stay in this browser.
;(()=>{
if(!V3.full)return
const storage=prefix+'projects40', uuid=()=>crypto.randomUUID(),now=()=>new Date().toISOString()
let db=load('localStorage',storage,{projects:[],rev:0}),current=db.projects[0],tab='研究记录'
const modal=add(document.body,'dialog','','project40'),entry=action($('past').parentElement,'研究项目',()=>open())
$('past').before(entry)
entry.id='projects40'
const el=(p,name,t='',c='')=>add(p,name,t,c)
const btn=(p,t,fn,main=false)=>action(p,t,fn,main?'pPrimary':'pBtn')
const row=p=>el(p,'div','','pRow')
const group=p=>el(p,'div','','pGroup')
const info=(p,t)=>el(p,'small',t)
const text=(p,k,v='',type='text')=>{
 const lb=el(p,'label',k),x=el(lb,type==='long'?'textarea':'input')
 if(type!=='long')x.type=type
 x.value=v;x.maxLength=type==='long'?1800:120
 return x
}
function select(p,name,opts,value){
 const x=el(el(p,'label',name),'select')
 x.setAttribute('aria-label',name)
 for(const t of opts)x.add(new Option(t,t))
 if(opts.includes(value))x.value=value
 return x
}
function warn(t){
 const x=modal.open?modal.querySelector('[role=status]'):$('result').querySelector('.pMessage')
 if(x){x.textContent=t;if(modal.open)modal.scrollTop=0}
}
function commit(){
 try{
   if((JSON.parse(localStorage.getItem(storage))?.rev||0)!==db.rev)throw Error('存在其他窗口的修改，请刷新后重新操作。')
   const next={projects:db.projects,rev:db.rev+1}
   localStorage.setItem(storage,JSON.stringify(next));db=next
   return true
 }catch(e){
   db=load('localStorage',storage,{projects:[],rev:0});current=db.projects.find(x=>x.id===current?.id)||db.projects[0]
   warn(e.message.startsWith('存在')?e.message:'未能保存到浏览器，请导出草稿并检查存储空间。')
   return false
 }
}
function open(page,project){
 if(!modal.open){modal.showModal();db=load('localStorage',storage,db)}
 current=db.projects.find(x=>x.id===(project||current?.id))||db.projects[0]
 modal.replaceChildren();modal.scrollTop=0
 const bar=row(modal)
 el(bar,'b',V3.fixture?'研究项目　/　合成演练 · 非真实反馈':'Insight Copilot　 /　研究项目')
 btn(bar,'关闭工作区',()=>modal.close())
 const banner=el(modal,'div','','pBanner');banner.setAttribute('role','status')
 const grid=el(modal,'div','','pGrid')
 const left=el(grid,'div','','pLeft'),body=el(grid,'div','','pBody')
 btn(left,'＋ 新建项目',()=>create(),true)
 for(const p of db.projects){
   const b=btn(left,p.name,()=>{tab='研究记录';open(null,p.id)})
   b.setAttribute('aria-pressed',String(p.id===current?.id))
 }
 info(left,'仅此浏览器 · 项目快照独立于最近报告，清空报告不会删除项目。')
 if(page){page(body);return}
 if(!current){createForm(body);return}
 const h=row(body)
 el(h,'h2',current.name)
 btn(h,'编辑项目',()=>open(host=>createForm(host,null,current)))
 el(body,'p',current.goal)
 const nav=row(body)
 for(const t of ['研究记录','分析方法','机会池','决策日志']){
   const b=btn(nav,t,()=>{tab=t;open()})
   b.setAttribute('aria-pressed',String(t===tab))
 }
 if(tab==='研究记录')records(body)
 if(tab==='分析方法')methods(body)
 if(tab==='机会池')opportunities(body)
 if(tab==='决策日志'){
   if(!current.log.length)info(body,'保存研究和决策后显示版本记录。')
   for(const x of current.log){
     const d=el(body,'details')
     el(d,'summary',new Date(x.at).toLocaleString('zh-CN')+' · '+x.action)
     el(d,'pre',x.content)
   }
 }
}
function historyEntry(action,content){current.log.unshift({at:now(),action,content})}
function create(report){open(host=>createForm(host,report))}
function createForm(host,report,old){
 el(host,'h2',old?'编辑项目':'建立研究项目')
 info(host,'用一个决策问题串起多次研究。完成研究后，选择原帖并记录验证计划。')
 const title=text(host,'项目名称',old?.name||'')
 title.placeholder='例如，降低首次出图门槛'
 const goal=text(host,'希望做出的产品决策',old?.goal||report?.q||'','long')
 goal.placeholder='要为谁解决什么问题？有哪些可选方案？'
 btn(host,old?'保存修改':'创建项目',()=>{
   if(!title.value.trim()||!goal.value.trim())return warn('请填写项目名称和决策目标。')
   current=old||{id:uuid(),reports:[],ideas:[],log:[]}
   Object.assign(current,{name:title.value.trim(),goal:goal.value.trim()})
   if(!old)db.projects.unshift(current)
   historyEntry(old?'调整项目目标':'建立项目',current.name+' · '+current.goal)
   if(!commit())return
   if(report)return capture(report)
   tab=old?'研究记录':'分析方法';open()
 },true)
}
function pick(r){
 open(host=>{
   el(host,'h2','将当前研究存入项目')
   el(host,'p',r.title)
   info(host,'保留本次口径、已选来源和评审意见。修改后重新存入会形成新快照。')
   for(const p of db.projects)btn(group(host),p.name,()=>{current=p;capture(r)})
   btn(host,'存入新项目',()=>create(r),true)
 })
}
function capture(r){
 const pins=(r.decision39?.pins||[]).filter(x=>legal(x)&&r.review39?.cells.some(c=>c.product===x.product&&x.topic===c.topic&&c.records.some(y=>y[0]===x.number)&&x.url===(V3.fixture?'/fixture/':'https://github.com/')+c.repo+'/issues/'+x.number))
 const snap={metrics:r.audit?.metrics,task:r.task_id,q:r.q,scope:r.scope,method:r.method40||null,fingerprint:r.review39?.fingerprint||r.scope.version,
    topic:r.review39?.topic,summary:r.summary,grade:r.audit?.grade,limit:r.audit?.advice,pins,
    note:r.decision39?.note||'',next:r.decision39?.next||'',report:markdown(r)}
 if(current.reports.some(x=>x.task===snap.task&&x.report===snap.report)){
   tab='研究记录';open();warn('相同报告已存入，没有重复创建。');return
 }
 current.reports.unshift(structuredClone({...snap,id:uuid(),at:now()}))
 historyEntry('存入研究 · '+r.title, String(snap.fingerprint)+' · '+pins.length+' 条已选线索')
 if(!commit())return
 tab='研究记录';open();warn('已保存快照。可继续分析或建立需求机会。')
}
function downloadNote(name,body){
 if(V3.fixture)body='合成演练 · 非真实反馈 · 来源仅在本地样例运行时可打开\n\n'+body
 const a=document.createElement('a')
 a.download=name+'.md';a.href=URL.createObjectURL(new Blob([body],{type:'text/markdown;charset=utf-8'}))
 a.click();setTimeout(()=>URL.revokeObjectURL(a.href),2000)
}
function records(host){
 info(host,'仅保存在当前浏览器。导出含研究快照和当前草稿，不含完整修订日志，不支持恢复。')
 const h=row(host)
 const uniqueTasks=new Set(current.reports.map(s=>s.task))
 el(h,'h3',uniqueTasks.size+' 次研究 · '+current.reports.length+' 份快照')
 btn(h,'开展新研究',()=>{tab='分析方法';open()},true)
 if(current.reports.length)btn(h,'导出项目记录',()=>{
    const content=['# '+md(current.name),md(current.goal),...current.reports.map(s=>s.report),...current.ideas.map(o=>prd(o))]
    downloadNote('project-'+current.id,content.join('\n\n---\n\n'))
 })
 if(!current.reports.length)info(host,'可以直接运行分析方法，也可以从已有报告点「存入项目」。')
 for(const task of uniqueTasks){
   const [s,...previous]=current.reports.filter(x=>x.task===task)
   const g=group(host)
   info(g,(s.method?.name||'反馈研究')+'　/　'+s.scope.from+' — '+s.scope.to+'　/　'+s.pins.length+' 条评审线索')
   el(g,'h3',s.q);el(g,'p',s.summary)
   if(s.note)el(g,'p','研究判断　'+s.note)
   const ops=row(g)
   btn(ops,'阅读快照',()=>open(h=>{
     btn(h,'返回研究记录',()=>open());el(h,'pre',s.report)
     for(const pin of s.pins)source(h,pin)
   }))
   btn(ops,'导出快照',()=>downloadNote('report-'+s.id,s.report))
   btn(ops,'基于此项建机会',()=>open(h=>edit(h,null,s.id)))
   if(previous.length){
     const container=el(g,'details')
     el(container,'summary','查看此前 '+previous.length+' 份快照')
     for(const old of previous){
       const sub=el(container,'details')
       el(sub,'summary',new Date(old.at).toLocaleString('zh-CN')+' · '+old.pins.length+' 条标记')
       el(sub,'pre',old.report)
     }
   }
 }
}
const library=[
 ['竞品差异','定位共同和单侧问题，核查差异是否受样本量影响。',t=>'对比'+t+'子主题差异'],
 ['更新前后','对齐分界日前后等长窗口，检查提及率变化。', (t,d)=>'分析'+t+'更新前后差异，以'+d+'为界'],
 ['异常趋势','逐月检查增长信号，核查同一阶段的反馈与反例。',t=>'按月分析'+t+'异常增长并核查反例']
]
function methods(host){
 const last=current.reports[0],scope=last?.scope
 const gr=group(host)
 const opts=select(gr,'分析方法',library.map(x=>x[0]))
 const desc=el(gr,'p')
 const topics=select(gr,'反馈主题',['工作流','模型配置','安装与启动','稳定性','提示词','生成质量','创作效率','遮罩编辑'],last?.topic)
 const product=el(gr,'fieldset')
 el(product,'legend','研究产品')
 const checks=meta.products.map(name=>{
    const label=el(product,'label'),input=el(label,'input')
    input.type='checkbox';input.checked=(scope?.products||(V3.fixture&&!selected.length?V3.products.map(x=>x[0]):selected)).includes(name)
    label.append(name);return input
 })
 const dates=row(gr),from=text(dates,'起始日期',scope?.from||range.from||(V3.fixture?'2025-01-01':''),'date'),to=text(dates,'结束日期',scope?.to||range.to||(V3.fixture?'2025-12-31':''),'date')
 const cut=text(dates,'分界日','','date')
 const announce=el(gr,'p','','pBanner')
 function sync(){
   desc.textContent=library[opts.selectedIndex][1]
   cut.parentElement.hidden=opts.selectedIndex!==1
   announce.textContent=''
 }
 gr.onchange=sync;sync()
 const start=btn(gr,'核对范围并开始研究',async()=>{
   const index=opts.selectedIndex,ps=meta.products.filter((p,i)=>checks[i].checked)
   if(ps.length<(index===0?2:1)){announce.textContent='请选择至少'+(index===0?'两款':'一款')+'产品。';return}
   if(!from.value||!to.value||from.value>=to.value){announce.textContent='请设置有效起止日期。';return}
   if(index===1&&!(from.value<cut.value&&cut.value<=to.value)){announce.textContent='分界日前后都需要有观察时间。';return}
   const question=library[index][2](topics.value,cut.value)
   const request={question,products:ps,from:from.value,to:to.value,method:'综合研究',project40:current.id}
   start.disabled=true;announce.textContent='正在核对覆盖范围…'
   try{
     const preview=await api('preview',body(request),AbortSignal.timeout(8000))
     if(!modal.open||!host.isConnected)return
     if(!preview.pool)throw Error('没有可检索材料，请扩大时间。')
     if(preview.lo!==request.from||preview.hi!==request.to){
       from.value=preview.lo;to.value=preview.hi
       announce.textContent=(index===1?'已调整为等长对照窗口 ':'已调整为共同覆盖期 ')+preview.lo+' 至 '+preview.hi+'，可检索 '+preview.pool+' 条。请核对后再次开始。'
       return
     }
     modal.close();run(request)
   }catch(e){announce.textContent=e.message}finally{start.disabled=false}
 },true)
 info(gr,'结果自动形成项目快照。标记证据后再次存入项目，保留每次判断。')
}
const phases=['待补证','准备验证','验证中','进入评审','暂缓']
function source(parent,pin){
 if(!legal(pin))return
 const a=el(parent,'a',pin.label+' · '+pin.product+' #'+pin.number+' · '+pin.topic+' ↗')
 a.href=pin.url;a.target='_blank';a.rel='noopener noreferrer'
}
function linked(o){return current.reports.filter(s=>o.ids.includes(s.id))}
function evidenceSet(reports){
 const pins=new Map()
 for(const s of reports)for(const x of s.pins)if(legal(x))pins.set([x.url,x.topic,x.label].join('|'),x)
 return [...pins.values()]
}
function gaps(o){
 const reports=linked(o),pins=evidenceSet(reports)
 const out=[]
 if(pins.some(x=>x.label==='支持线索'&&pins.some(y=>y.label==='可能反例'&&x.url===y.url&&x.topic===y.topic)))out.push('同一主题下同一原帖存在冲突标记，需复核')
 if(!reports.length)out.push('尚未关联研究')
 if(!pins.some(x=>x.label==='支持线索'))out.push('缺少已标记的支持线索')
 if(!pins.some(x=>x.label==='可能反例')&&!o.alt)out.push('尚未检查反例或其他解释')
 if(!o.hypothesis||!o.scenario)out.push('使用场景或假设待补')
 if(!o.solution)out.push('方案待补')
 if(!o.reason)out.push('决策理由待补')
 if(!o.plan||!o.metric)out.push('验证方案或观察指标待补')
 if(!o.accept)out.push('验收条件待定')
 if(!o.outcome)out.push('尚无实际验证记录')
 return out
}
function prd(o){
 const reps=linked(o),pins=evidenceSet(reps),lines=['# PRD 草稿 · '+md(o.title),'项目　'+md(current.name)+'　/　'+o.stage+'　/　修订 '+o.rev,
   '决策目标　'+md(current.goal),'## 研究事实与范围']
 lines.push('关联 '+new Set(reps.map(s=>s.task)).size+' 次研究、'+reps.length+' 份快照。同一研究的不同版本及重叠时间窗不累加。')
 lines.push('验证优先级（研究者判断）　'+(o.priority||'未定'))
 const tasks=new Set()
 for(const s of reps){
   if(tasks.has(s.task)){
     if(s.note)lines.push('同一研究的历史判断　'+md(s.note))
     continue
   }
   tasks.add(s.task)
   lines.push('### '+md(s.q),s.scope.from+' 至 '+s.scope.to+' · '+md(s.scope.products.join('、'))+' · '+s.fingerprint,
    md(s.summary),...(s.method?.facts||[]).map(x=>md(x)),md(s.limit))
   if(s.metrics)lines.push((V3.fixture?'合成主帖':'GitHub Issues')+' · '+['数据库主帖','筛选记录','可检索','初步命中','有效判读'].map(k=>k+' '+(s.metrics[k]??'未知')).join(' / '))
   if(s.note)lines.push('研究者判断　'+md(s.note))
 }
 lines.push('## 线索与反例','按原帖链接去重共 '+new Set(pins.map(x=>x.url)).size+' 帖。标记来自研究者，不能推算独立用户或发生率。')
 for(const x of pins)lines.push('- '+x.label+' · '+md(x.product)+' · '+md(x.topic)+' · '+x.day+' · '+x.url)
 for(const [title,keys] of [['问题和假设',['scenario','hypothesis','alt']],['方案与边界',['solution','exclude','accept']],['验证计划',['plan','metric','outcome','reason']]]){
   lines.push('## '+title)
   for(const k of keys)lines.push('**'+fields[k]+'**　'+md(o[k]||'待补充'))
 }
 const missing=gaps(o)
 lines.push('## 评审准备情况',missing.length?missing.join(' · '):'记录已填写，仍需评审核实。','基于 GitHub Issues 的探索性研究。实际结果由项目使用者填写，不代表需求或收益已经验证。')
 return lines.join('\n\n')
}
function opportunities(host){
 const h=row(host)
 el(h,'h3','产品机会 · '+current.ideas.length)
 btn(h,'新建机会',()=>open(p=>edit(p)),true)
 if(!current.ideas.length)info(host,'把多轮研究归入同一问题，保留支持线索及相反解释。')
 if(!current.ideas.length)return
 const filter=select(host,'筛选阶段',['全部阶段',...phases])
 const list=el(host,'div')
 filter.onchange=draw
 draw()
 function draw(){
 list.replaceChildren()
 for(const o of current.ideas){
   if(filter.selectedIndex&&filter.value!==o.stage)continue
   const box=group(list)
   info(box,o.stage+'　/　'+(o.priority||'未定')+'　/　'+new Set(linked(o).map(s=>s.task)).size+' 次研究　/　修订 '+o.rev)
   el(box,'h3',o.title);el(box,'p',o.hypothesis||'假设待补充')
   info(box,gaps(o).join(' · ')||'评审材料已填写，需核实。')
   const ops=row(box)
   btn(ops,'编辑机会',()=>open(p=>edit(p,o)))
   btn(ops,'查看 PRD 草稿',()=>open(p=>showDraft(p,o)))
 }
 if(!list.children.length)info(list,'这个阶段暂无机会。')
 }
}
function showDraft(host,o){
 const h=row(host)
 btn(h,'返回机会池',()=>{tab='机会池';open()})
 btn(h,'编辑机会',()=>open(p=>edit(p,o)))
 btn(h,'导出 PRD',()=>{downloadNote('PRD-'+o.id+'-v'+o.rev,prd(o));for(const s of linked(o))track('draft_exported',s.task)},true)
 const doc=el(host,'section','','pDraft')
 for(const line of prd(o).split('\n\n')){
   if(line.startsWith('- '))continue
   const clean=line.replace(/^#+ /,'').replaceAll('**','').replaceAll(String.fromCharCode(92),'')
   if(line.startsWith('# '))el(doc,'h2',clean)
   else if(line.startsWith('## ')){
     el(doc,'h3',clean)
     if(clean==='线索与反例')for(const pin of evidenceSet(linked(o)))source(doc,pin)
   }else if(line.startsWith('### '))el(doc,'strong',clean)
   else el(doc,'p',clean)
 }
}
const fields={scenario:'目标用户与使用场景',hypothesis:'需求假设',alt:'反例与其他解释',solution:'拟议方案',exclude:'本期不做',accept:'验收条件',plan:'验证方法与对照',metric:'观察指标及判断标准',outcome:'实际验证记录',reason:'决策理由'}
function edit(host,old,seed){
 const s=current.reports.find(x=>x.id===seed)
 el(host,'h2',old?'更新需求机会':'建立需求机会')
 info(host,'允许保存不完整草稿。研究结果仅作为线索，请保留不同解释。')
 const title=text(host,'机会标题',old?.title||(s?.topic?'验证「'+s.topic+'」使用障碍':''))
 const stage=select(host,'当前阶段',phases,old?.stage)
 const priority=select(host,'验证优先级',['未定','优先验证','常规验证','持续观察'],old?.priority)
 info(host,'由研究者判断验证顺序。请在决策理由中说明阻断程度、替代方案和验证成本。')
 const checklist=el(host,'fieldset')
 el(checklist,'legend','关联研究 · 可多选')
 const choices=current.reports.map(x=>{
   const label=el(checklist,'label'),b=el(label,'input')
   b.type='checkbox';b.checked=old?old.ids.includes(x.id):x===s
   label.append(x.scope.products.join(' / ')+' · '+x.q+' · '+x.pins.length+' 条标记 · '+new Date(x.at).toLocaleString('zh-CN'))
   return b
 })
 const proof=el(host,'div','','pSources')
 const chosen=()=>current.reports.filter((x,i)=>choices[i].checked)
 function refresh(){
   proof.replaceChildren()
   const pins=evidenceSet(chosen())
   if(!pins.length)info(proof,'暂无标记。回到报告核查原帖后再存入项目。')
   for(const x of pins)source(proof,x)
 }
 checklist.onchange=refresh;refresh()
 const form=el(host,'div','','pFields'),inputs={}
 for(const [k,label] of Object.entries(fields)){
   const suggest={hypothesis:s?.note,plan:s?.next||s?.method?.verify}
   inputs[k]=text(form,label,old?.[k]??suggest[k]??'','long')
 }
 const suggest=btn(host,'从所选快照带入判断与验证方法',()=>{
    const pick=chosen().find(x=>x.note)||chosen()[0]
    if(!pick)return warn('请先勾选关联研究。')
    if(!inputs.hypothesis.value.trim())inputs.hypothesis.value=pick.note||''
    if(!inputs.plan.value.trim())inputs.plan.value=pick.next||pick.method?.verify||''
    suggest.textContent='已保留原填写内容并补充可用建议'
 })
 const h=row(host)
 btn(h,'取消',()=>{tab='机会池';open()})
 btn(h,'保存并生成 PRD',()=>{
   const o={id:old?.id||uuid(),rev:(old?.rev||0)+1,stage:stage.value,priority:priority.value,title:title.value.trim(),ids:chosen().map(x=>x.id)}
   if(!o.title){title.focus();return warn('请先填写机会标题。')}
   for(const [k,v] of Object.entries(inputs))o[k]=v.value.trim()
   if(old)current.ideas[current.ideas.indexOf(old)]=o
   else current.ideas.unshift(o)
   historyEntry(o.title+' · '+o.stage+' · 修订 '+o.rev,prd(o))
   if(commit()){for(const s of linked(o))track('decision_saved',s.task);tab='机会池';open(p=>showDraft(p,o))}
 },true)
}
const articleBefore=article,mdBefore=markdown
markdown=r=>{
 const m=r.method40
 return mdBefore(r)+(m?'\n\n## '+m.name+' · '+m.version+'\n'+[m.rule,...m.facts,m.verify].map(t=>md(t)).join('\n\n'):'')
}
article=r=>{
 articleBefore(r)
 const host=$('result').querySelector('article')
 if(!host||!r.audit)return
 const tools=host.querySelector('.controls')
 btn(tools,'存入项目',()=>pick(r),true)
 const message=el(host,'div','','pMessage')
 message.setAttribute('role','status')
 tools.after(message)
 if(r.method40){
   const m=r.method40,section=el(host,'details','','pMethod')
   section.open=m.id!=='compare'
   el(section,'summary',m.name+'　·　'+(m.id==='compare'?'对比口径及下一步':'分析结果与验证建议'))
   for(const fact of m.facts)el(section,'p',fact)
   info(section,m.rule)
   el(section,'p','下一步　'+m.verify)
   host.querySelector('.lead').after(section)
 }
 if(r.project40){
   const project=db.projects.find(x=>x.id===r.project40)
   if(!project)return
   current=project
   if(!current.reports.some(x=>x.task===r.task_id)){
     const snap={metrics:r.audit?.metrics,task:r.task_id,id:uuid(),at:now(),q:r.q,scope:r.scope,method:r.method40||null,fingerprint:r.review39?.fingerprint||r.scope.version,topic:r.review39?.topic,summary:r.summary,grade:r.audit.grade,limit:r.audit.advice,pins:[],note:'',next:'',report:markdown(r)}
     current.reports.unshift(snap)
     historyEntry('方法研究 · '+r.q,snap.fingerprint+' · '+snap.summary)
     if(!commit())return
   }
   message.textContent='项目　'+project.name+'　·　已保存初始快照，标记后可再次存入。'
   btn(message,'返回项目',()=>{tab='研究记录';open(null,project.id)})
 }
}
if(new URLSearchParams(location.search).has("projects"))open()
})()
