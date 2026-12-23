let serial=0, pending, active, delay, seq=0
const prefix='ic.v3.'+(V3.fixture?'fixture41.':'')+(new URLSearchParams(location.search).has('test')?'test.':'local.')+V3.n+'.'
const session=load('sessionStorage',prefix+'session',null)||crypto.randomUUID()
try{sessionStorage.setItem(prefix+'session',JSON.stringify(session))}catch{}
function saveLocal(key,data){
 try{localStorage.setItem(prefix+key,JSON.stringify(data));return true}catch{return false}
}
track=function(name,task,ms,answer){
 if(!['有帮助','证据不足','答非所问'].includes(answer))answer=undefined
 const key='events',list=load('localStorage',prefix+key,[])
 list.push({session,task,kind:(V3.fixture||!V3.full||navigator.webdriver||prefix.includes('.test.'))?'demo':'local',name:({report_export:'report_exported',evidence_view:'evidence_opened'})[name]||name,at:Date.now(),ms,answer})
 saveLocal(key,list.slice(-500))
}
track('page_view')
function usageSummary(events){
 const real=events.filter(x=>x.kind==='local'&&x.task)
 const tasks=name=>new Set(real.filter(x=>x.name===name).map(x=>x.task))
 const started=tasks('research_started'), rendered=tasks('research_completed')
 const out={发起:started.size}
 for(const [name,key] of Object.entries({已呈现:'research_completed',失败:'research_failed',打开证据:'evidence_opened',已评审:'quality_accepted',已存决策:'decision_saved',已导出草稿:'draft_exported',已反馈:'feedback_submitted'})){
   out[name]=[...tasks(key)].filter(t=>started.has(t)&&(key==='research_failed'||rendered.has(t))).length
 }
 return out
}
const settings=add($('desk'),'section','','settings')
$('form').before(settings)
settings.setAttribute('aria-label','研究设置')
const bench=$('bench')
settings.append(bench)
bench.querySelector('.scopeLine strong').textContent='研究范围'
const tasks=add($('desk'),'section','','tasks')
$('form').after(tasks)
tasks.setAttribute('aria-label','选择分析')
const quick=bench.querySelector('.quick')
tasks.append(quick)
quick.querySelector('strong').textContent='一键分析'
quick.querySelectorAll('button')[2].textContent='竞品指标对比'
const starter=add(tasks,'div','','starter')
add(starter,'strong','示例提问')
for(const [label,q] of [
 V3.fixture?['对比工作流反馈','对比 InvokeAI 和 ComfyUI 工作流子主题差异']:['两款工具的模型配置有何差异？','对比 ComfyUI 和 Fooocus 的模型配置痛点与差异'],
 V3.fixture?['找保存反馈','查找工作流保存反馈']:['ComfyUI 安装时卡在哪里？','查找 ComfyUI 安装失败的反馈'],
 V3.fixture?['定位模型加载线索','对比模型配置子主题差异']:V3.full?['模型配置反馈何时突增？','分析 ComfyUI 近一年模型配置反馈是否异常增长，核查原因与反例']:['InvokeAI 反馈量如何变化？','按年统计 InvokeAI 的反馈数量趋势']]){
 action(starter,label,()=>{$('query').value=q;track('example_selected');forecast();$('query').focus()})
}
const choice=add(add(bench.querySelector('.scopeLine'),'label','研究方式　'),'select','')
choice.setAttribute('aria-label','研究方式')
choice.add(new Option('自动推荐','auto'))
if(V3.full)for(const v of ['快速统计','反馈检索','综合研究'])choice.add(new Option(v,v))
const line=add($('form').querySelector('.bar'),'span','','forecast')
line.setAttribute('role','status')
$('go').before(line)
$('query').placeholder='想了解用户在哪一步遇到困难？例如，对比 ComfyUI 和 Fooocus 的模型配置问题'
const info=add($('mode'),'p',V3.full?(V3.fixture?'合成演练 · 2025 年 · SQL 与 FTS5 全文检索，未加载向量或生成模型':'本机研究库 · 生成模型关闭，使用统计、向量检索与规则核验'):'公开摘要版 · 仅 '+notes.length+' 条，不代表全库。生成模型关闭。')
let aiMode
if(V3.full&&!V3.fixture){
 const count=V3.products.reduce((n,p)=>n+p[1],0).toLocaleString()
 const scope=add(bench,'small','','source43')
 scope.textContent='GitHub Issues · '+V3.products.length+' 款产品 · '+count+' 条真实主帖。浏览反馈仅展示 '+notes.length+' 条公开摘要，研究按所选范围查询。'
 if(V3.localAgent){
   aiMode=add(add(bench.querySelector('.scopeLine'),'label','分析助手　'),'select','')
   aiMode.setAttribute('aria-label','分析助手')
   aiMode.add(new Option('基础研究','off'))
   aiMode.add(new Option('DeepSeek Agent','agent'))
   aiMode.onchange=()=>{
     info.textContent=aiMode.value==='agent'?'复杂问题有多个可选工具时，DeepSeek 根据汇总数字选下一步。问题和原帖留在本机。':'本地统计与检索 · 不调用生成模型'
   }
   aiMode.onchange()
   action(starter,'对比工作流并核查反例',()=>{
     $('query').value='对比工作流子主题差异，核查反例、状态并提出建议'
     choice.value='auto';forecast();$('query').focus()
   })
 }
}
if(V3.cloud){
 aiMode=add(add(bench.querySelector('.scopeLine'),'label','分析助手　'),'select','')
 aiMode.setAttribute('aria-label','分析助手')
 const hy=new Option('混元 Agent','agent'),ds=new Option('DeepSeek Agent','deepseek')
 aiMode.add(hy);aiMode.add(ds)
 aiMode.value='agent'
 hy.disabled=ds.disabled=true
 info.textContent='正在连接研究库…'
 aiMode.onchange=()=>{
  forecast()
  info.textContent=hy.disabled&&ds.disabled?'AI 暂不可用，仍可查询、检索和导出。':
    (aiMode.value==='deepseek'?'DeepSeek 经 CloseAI':'混元')+' · 每次研究都查统计与相关原帖。模型核对汇总，授权主题可判读脱敏片段。每日共享 5 次，请勿输入个人信息。'
 }
 async function checkService(attempt=0){
  try{
   const resp=await fetch('/api/state',{signal:AbortSignal.timeout(45000)})
   const state=await resp.json()
   if(!state.ready){
    if(attempt<12){setTimeout(()=>checkService(attempt+1),2000);return}
    throw Error()
   }
   hy.disabled=!state.ai
   ds.disabled=!state.deepseek
   if(hy.disabled&&!ds.disabled)aiMode.value="deepseek"
   aiMode.onchange()
  }catch{
   info.textContent='研究库正在启动或连接中断，请稍后重试。'
   if(!info.querySelector('button'))action(info,'重新连接',()=>checkService())
  }
 }
 checkService()
}
const archiveLinks=add($('mode'),'div','','archiveLinks')
if(V3.replay)action(archiveLinks,V3.fixture?'回看 DeepSeek 实测':'回看混元案例',async()=>{
 try{
  const r=await (await fetch('/api/archive')).json()
  offlineReport({question:r.q,response:r,retry:{question:r.q,products:r.scope.products,from:r.scope.from,to:r.scope.to}})
 }catch{$('notice').textContent='历史案例不可用，请改为本地研究。'}
})
const routeName={agent:'动态研究',workflow:'标准研究流程',sql:'直接统计'}
if(V3.comparison?.length)action(archiveLinks,'对照实验回放',()=>{
 const el=drawer('同题对照实验')
 const tabs=add(el,'div','','archiveLinks')
 const body=add(el,'section','')
 function render(prefix){
 body.replaceChildren()
 const el=body
 add(el,'h3',prefix==='routing'?'V3.3 · 按问题选择路径':'V3.2 · 混元逐步选工具')
 add(el,'p','历史实测 · 四题同库对照。混元只选工具，报告由本地生成。通过表示指定交付项齐全，未评判洞察质量。')
 const titles={trend_analysis:'月度趋势',anomaly_detection:'异常检测',cross_analysis:'子主题对比',evidence_gap_check:'弱侧补查',counter_evidence_search:'反例检查',issue_status_check:'原帖状态',version_comparison:'更新前后',opportunity_extraction:'机会提炼'}
 for(const [i,question] of V3.paired.tasks){
  add(el,'h3',question)
  for(const arm of ['fixed',prefix==='routing'?'auto':'hy']){
   const path='api/'+prefix+'/'+i+arm
   if(!V3.comparison.includes(path))continue
   const x=V3.paired.records.find(v=>v.id===i&&v.arm===arm&&v.prefix===prefix)
   const label=arm==='hy'?'混元':arm==='auto'?'自动':'固定'
   add(el,'p',label+(arm==='auto'?' · '+routeName[x.route]:'')+' · '+(x.passed?'通过':'未通过')+' · '+(x.ms/1000).toFixed(2)+' 秒 · '+x.calls+' 次模型请求')
   add(el,'p',x.tools.map(k=>titles[k]).join(' → '))
   action(el,'查看'+label+'报告',async()=>{
    try{
     const res=await fetch('/'+path)
     if(!res.ok)throw Error()
     const r=await res.json()
     r.hosted='历史实验回放 · '+r.hosted
     $('drawer').close()
     offlineReport({question:r.q,response:r,retry:{question:r.q,products:r.scope.products,from:r.scope.from,to:r.scope.to}})
    }catch{add(el,'p','无法打开此报告，请重新载入。')}
   })
  }
 }
 }
 if(V3.semanticTasks)action(tabs,'语义核验实验',()=>{
  body.replaceChildren()
  add(body,'h3','混元能读懂反例吗？')
  add(body,'p','历史实测 · 先看第 2 题的黑屏反例，再对比第 1 题把生成正常误读为速度正常的情况。原判断保留，不代表已核实。')
  for(const [id,q] of V3.semanticTasks){
   add(body,'h3',id+' · '+q)
   const buttons=add(body,'div','','archiveLinks')
   for(const [arm,label] of [['A','规则报告'],['B','混元判读'],['C','按需补查']]){
    action(buttons,label,async()=>{
     try{
      const res=await fetch('/api/semantic/'+id+arm)
      if(!res.ok)throw Error()
      const r=await res.json()
      $('drawer').close()
      offlineReport({question:r.q,response:r,retry:{question:r.q,products:r.scope.products,from:r.scope.from,to:r.scope.to}})
     }catch{add(body,'p','本地记录不可用。')}
    })
   }
  }
 })
 const newest=V3.comparison.some(x=>x.startsWith('api/routing/'))
 if(newest)action(tabs,'本轮自动分流',()=>render('routing'))
 if(V3.comparison.some(x=>x.startsWith('api/comparison/')))action(tabs,'上轮混元调度',()=>render('comparison'))
 render(newest?'routing':'comparison')
})
const stats41=add($('mode'),'details','','usage41')
add(stats41,'summary','本机任务统计')
function update41(){
 const rows=load('localStorage',prefix+'events',[])
 const counts=usageSummary(rows)
 stats41.querySelectorAll('p').forEach(x=>x.remove())
 add(stats41,'p',counts.发起?Object.entries(counts).map(([k,n])=>k+' '+n).join('　'):'暂无可统计的真实任务')
 add(stats41,'p','仅本浏览器最近 500 个事件。按任务去重，排除样例与自动化。已评审指使用者核对范围、原帖和结论后主动确认。清除事件不影响报告与项目。')
}
stats41.ontoggle=update41
action(stats41,'清除本机事件',()=>{localStorage.removeItem(prefix+'events');update41()})
if(V3.fixture){
 $('query').placeholder='例如，比较两款产品的工作流反馈'
 const host=$('cases')
 action(host,'在研究项目中练习竞品对比',()=>$('projects40').click())
 add(host,'p','合成练习 · 选择 2025 年和两款产品，核对反例，把判断和验证指标写进草稿。')
}
const saved=()=>load('localStorage',prefix+'saved',[])
action(archiveLinks,'收藏的洞察',()=>{
 const el=drawer('收藏的洞察')
 if(!saved().length)add(el,'p','还没有收藏。打开研究结果，点击「收藏洞察」。')
 for(const item of saved()){
  add(el,'h3',item.title);add(el,'pre',item.text,'saved')
  action(el,'导出洞察',()=>exportCard(item))
  action(el,'移除',()=>{saveLocal('saved',saved().filter(x=>x.task!==item.task));$('drawer').close()})
 }
},'bookmark')
function body(req){
 return {question:req.parent?req.parent+' · '+req.question:req.question,products:req.products||[],from:req.from,to:req.to,skill:req.skill,method:req.method||choice.value}
}
async function api(key,data,signal){
 const res=await fetch('/api/'+key,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data),signal})
 if(!res.ok&&!res.headers.get('content-type')?.includes('json'))throw Error('研究服务暂不可用，请稍后重试。')
 const x=await res.json()
 if(!res.ok)throw Error(x.error||'服务暂不可用，请重试')
 return x
}
function forecast(){
 clearTimeout(delay)
 const token=++seq
 const q=$('query').value.trim()
 line.textContent='核对范围中…'
 delay=setTimeout(async()=>{
  try{
   const req={question:q||'统计主帖数量',products:[...selected],...range}
   let text
   if(V3.full){
    const request=body(req)
    if(V3.cloud)request.model='full_'+aiMode.value
    const x=await api('preview',request,AbortSignal.timeout(6000))
    const reason={'快速统计':'可直接计数','反馈检索':'先查相关案例','综合研究':'需核对多项证据'}
    const names=Object.keys(x.counts)
    text=(q?(x.approach || (routeName[x.route]||x.method)+' · '+reason[x.method])+' ｜ ':'')+(names.length>3?names.length+' 款工具':names.join('、'))+' · '+x.lo+' 至 '+x.hi+' · 可检索 '+x.pool.toLocaleString()+' 条'
    if(Math.min(...Object.values(x.counts))<5)text+=' · 部分产品记录少'
   }else{
    const a=build(req)
    text='摘要筛选 · '+a.scope.products.join('、')+' · '+a.scope.from+' 至 '+a.scope.to+' · '+a.ev.length+' 条'
   }
   if(token===seq)line.textContent=text
  }catch(e){if(token===seq)line.textContent=e.message}
 },280)
}
for(const event of ['input','change','click'])bench.addEventListener(event,forecast)
$('query').oninput=forecast
for(const id of ['brand','home','back'])$(id).addEventListener('click',forecast)
forecast()
function stop(){serial++;pending?.abort();$('cancel').hidden=true}
$('cancel').onclick=()=>{stop();home();$('notice').textContent='已停止等待结果。'}
function publicResult(req){
 const r=build(req)
 const rows=r.scope.products.map(p=>[p,notes.filter(x=>x.product===p&&x.day>=r.scope.from&&x.day<=r.scope.to).length,null,r.counts[p],0,null,r.counts[p]])
 const grade=Math.min(...Object.values(r.counts))<2?'证据不足或仅有个案':'摘要线索'
 r.audit={grade,advice:'定向选取摘要，请逐条查原帖，不推断总体。',metrics:{公开摘要:notes.length,筛选记录:rows.reduce((s,x)=>s+x[1],0),命中:r.ev.length,实际提交:0,报告引用:r.ev.length},rows}
 r.card={title:r.ev[0].label+' · 核查线索',refs:[0],fields:{事实观察:r.ev[0].quote,研究推断:'仅代表样本',产品机会假设:r.idea,其他解释:'配置、插件或旧版本差异尚未排除',行动建议:'先核对版本和回复，再复现任务。'}}
 return r
}
async function run(req){
 stop()
 if(req.case!=null||req.exact)return offlineReport(req)
 const id=serial,t=performance.now(),task=crypto.randomUUID()
 if(req.parent)track('followup_submitted',task)
 track('research_started',task)
 work(req.question);$('cancel').hidden=false
 $('steps').firstChild.textContent='正在查询所选反馈…'
 pending=new AbortController()
 try{
  const data=body(req)
  if(aiMode)data.model=V3.cloud?'full_'+aiMode.value:(req.skill?'off':aiMode.value)
  const r=V3.full?await api('research',data,AbortSignal.any([pending.signal,AbortSignal.timeout(V3.cloud||V3.localAgent?90000:30000)])):publicResult(data)
  if(id!==serial)return
  if(req.project40)r.project40=req.project40
  offlineReport({question:req.question,response:r,retry:req,task})
  if(!$('result').querySelector('article'))throw Error('无法呈现报告，请重试')
  track('research_completed',task,Math.round(performance.now()-t))
 }catch(e){
  if(id!==serial)return
  track('research_failed',task,Math.round(performance.now()-t))
  $('steps').firstChild.textContent='请检查研究范围'
  failed(req,e.name==='TimeoutError'?'研究超时，请缩小范围后重试。':e.message)
 }finally{if(id===serial)$('cancel').hidden=true}
}
function cardData(r){
 const c=r.card
 return {task:r.task_id,title:c.title,text:['## '+md(c.title),md(r.q),...Object.entries(c.fields).map(([k,v])=>'**'+k+'**　'+md(v)),...c.refs.map(i=>r.ev[i]).filter(legal).map(x=>x.url)].join('\n\n')}
}
function exportCard(x){
 const a=document.createElement('a')
 a.href=URL.createObjectURL(new Blob([(V3.fixture?'合成演练 · 非真实反馈\n':'')+x.text],{type:'text/markdown'}));a.download='产品洞察.md';a.click()
 setTimeout(()=>URL.revokeObjectURL(a.href),2000)
 track('insight_exported',x.task)
}
const oldMd=markdown,oldArticle=article,oldEvidence=evidence
markdown=r=>(r.sampleReplay?'合成题 · DeepSeek 历史实测回放\n\n':V3.fixture?'合成演练 · 非真实反馈 · 未使用模型\n\n':'')+oldMd(r)+(r.audit?'\n\n## 证据边界\n'+md(r.audit.grade+' · '+r.audit.advice)+'\n'+Object.entries(r.audit.metrics).map(([k,v])=>k+' '+(v??'未知')).join(' / ')+'\n产品 · 范围 · 可检索 · 命中 · 判读 · 相关 · 来源\n'+r.audit.rows.map(x=>x.map(i=>i??'—').join(' · ')).join('\n'):'')+(r.tables||[]).map(([title,header,rows])=>'\n\n## '+md(title)+'\n\n'+[header,header.map(()=>'---'),...rows].map(row=>'| '+row.map(x=>md(String(x??'—'))).join(' | ')+' |').join('\n')).join('')+(r.card?'\n\n'+cardData(r).text:'')
evidence=(x,i,task)=>{
 oldEvidence(x,i,task)
 if(x.check?.pr)add($('panel'),'p','正文提到 PR #'+x.check.pr+'，实际关联及合并状态待核。')
 if(x.check?.reply_url&&/^https:\/\/github\.com\/[\w.-]+\/[\w.-]+\/issues\/\d+(#issuecomment-\d+)?$/.test(x.check.reply_url)){
  const link=add($('panel'),'a','核对讨论 ↗');link.href=x.check.reply_url;link.target='_blank';link.rel='noopener noreferrer'
 }
 if(x.check)add($('panel'),'p',[x.check.state,x.check.kind,x.check.resolution,'回复线索 · '+x.check.reply,'同步时间 · '+(x.check.synced||'未知')].join(' / '))
}
article=r=>{
 oldArticle(r)
 if(!r.audit)return
 const a=r.audit,box=add($('result').querySelector('article'),'section','','boundary')
 $('result').querySelector('.lead').after(box)
 if(V3.fixture){
   box.open=true
   if(r.sampleReplay)add(box,'p','历史实测 · 一次工具选择，一次逐帖判读。本次打开未调用模型。')
   add(box,'p','合成演练 · #12 与 #1 重复，仅计入主帖总量。可检索数为去重后主帖，判读仅计模型实际完成量。')
 }
 add(box,'b',a.grade+'　'+a.advice)
 if(r.plan?.version?.startsWith('IC-S35'))add(box,'p','仅检验一个具体障碍。支持与反例均为模型原始判断，未通过人工核验。图表仍按规则统计。')
 if(r.rag50){
   const x=r.rag50
   add(box,'p',x.unavailable?'未完成片段判读，保留检索与统计，不生成结论。':
    x.findings?'模型归纳 '+x.findings+' 项 · 关联 '+x.cited+' 条原帖。验证建议尚未实测，请对照下方支持与反例。':'仅有逐帖判读，没有通过检查的模型归纳。')
   if(x.rejected)add(box,'p','未采用 '+x.rejected+' 项重复或未通过核查的归纳。')
 }
 if(r.verification45){
   const v=r.verification45
   add(box,'p',v.provider+' · '+v.rounds.map((x,i)=>(i?'补查':'首轮')+'判读 '+x.judged+'/'+x.selected+' 条，支持或反例 '+x.added+' 条'+(x.error?'（未完成）':'')).join('；'))
 }
 if(r.retrieval47){
   const {mode,counts,supplement}=r.retrieval47
   add(box,'p',mode+(supplement?' · '+supplement:'')+' · 候选原帖 '+Object.entries(counts).map(([name,n])=>name+' '+n+' 条').join(' / ')+'。候选不代表模型已判读。')
   if(r.aggregate47)add(box,'p',r.aggregate47.provider+' 选择了'+(r.aggregate47.tool==='sample_check'?'候选覆盖检查':'可检索范围检查')+'，仅使用匿名汇总。')
 }
 if(r.dispatch&&routeName[r.dispatch.mode])add(box,'p',routeName[r.dispatch.mode]+' · '+r.dispatch.calls+' 次模型调度尝试 · '+r.dispatch.stop)
 if(r.dispatch?.selected_by?.length){
   const names={trend_analysis:'时间趋势',anomaly_detection:'异常检测',cross_analysis:'产品交叉分析',evidence_gap_check:'弱侧补查',counter_evidence_search:'反例检索',issue_status_check:'问题状态',version_comparison:'前后窗口',opportunity_extraction:'机会提炼'}
   const steps=add(box,'details','')
   add(steps,'summary','查看分析路径 · '+r.dispatch.tools.length+' 步')
   for(const [i,t] of r.dispatch.tools.entries())add(steps,'p',(i+1)+'　'+(names[t]||t)+'　·　'+(r.dispatch.selected_by[i]||'本地')+'选择')
   if(r.dispatch.error)add(box,'p','模型调度未完成，已用本地规则继续。')
 }
 if(r.plan)add(box,'p',r.scope.from+' 至 '+r.scope.to+'　·　范围 '+a.metrics.筛选记录+' 条　·　可检索 '+a.metrics.可检索+' 条　·　'+r.plan.method)
 if(r.monthly){
  for(const o of document.querySelectorAll('#result option'))if(o.text==='按年份分布'){o.value=o.text;o.text='按月份分布'}
 }
 if(r.plan?.version==='V3.1'){
  add(box,'small',r.plan.steps.map(x=>x[0]).join(' → '),'pathline')
 }
 for(const [title,head,rows] of r.tables||[]){
  if(!rows.length)continue
  const panel=add(box,'details','','dataPanel')
  panel.open=title.includes('更新前后')||['分期提及率','共同子主题'].includes(title)
  add(panel,'summary',title)
  if(title==='共同子主题'){
   const ref=rows[0][1]
   add(panel,'p','各产品规则命中数 ÷ 该产品可检索主帖数。差值用 '+ref+' 减其他产品，不用于体验排名。')
   for(const [topic,name,n,,rate,delta] of rows){
    if(delta==null)continue
    const diff=delta>0?'高 '+delta:delta<0?'低 '+Math.abs(delta):'相差 0'
    add(panel,'p',topic+' · '+ref+' 比 '+name+' '+diff+' 个百分点'+(n<5||rows.some(x=>x[0]===topic&&x[2]<5)?'（命中不足 5 条的一侧请逐帖核实）':''))
   }
  }
  if(title==='证据从哪里来')add(panel,'p','检索候选与规则等来源合并去重，筛查后分轮送审。有效表示返回了合法方向和行号，语义仍需核对。支持和反例可以回查原帖。')
  if(title==='分期提及率')add(panel,'p','按期汇总命中数和分母后相除。缺月不计算，差值使用舍入前的比率。')
  const tbl=add(add(panel,'div','','wideTable'),'table','')
  for(const [i,row] of [head,...rows].entries()){
   const tr=add(tbl,'tr','');row.forEach(x=>add(tr,i?'td':'th',String(x??'—')))
  }
 }
 const detail=add(box,'details','')
 add(detail,'summary','核查样本分布与研究口径')
 const table=add(add(detail,'div','','wideTable'),'table','')
 for(const [i,row] of [['产品','范围','可检索','命中','判读','相关','来源'],...a.rows].entries()){
  const tr=add(table,'tr','');row.forEach(x=>add(tr,i?'td':'th',String(x??'—')))
 }
 add(detail,'p',Object.entries(a.metrics).map(([k,v])=>k+' '+(v??'—')).join('　·　'))
 add(detail,'small','— 表示未取得或不适用。规则命中、引用及主帖数量均不能当作独立用户数。')
 if(r.card){
  const c=add(box,'section','','insight')
  add(c,'small','产品洞察　/　待验证');add(c,'h3',r.card.title)
  const more=add(c,'details','');add(more,'summary','展开场景、证据与其他解释')
  for(const [k,v] of Object.entries(r.card.fields)){
   const p=add(['事实观察','产品机会假设','行动建议','异常月待查'].includes(k)?c:more,'p','')
   add(p,'strong',k+'　');p.append(v)
  }
  for(const i of r.card.refs)action(c,sourceText(r.ev[i]),()=>evidence(r.ev[i],i,r.task_id),'origin')
  const ops=add(c,'div','','ops noprint')
  action(ops,'收藏洞察',e=>{
   const x=cardData(r)
   if(saveLocal('saved',[x,...saved().filter(a=>a.task!==x.task)].slice(0,40))){track('insight_saved',x.task);e.target.textContent='已收藏'}
   else e.target.textContent='保存失败，请导出'
  })
  action(ops,'导出洞察',()=>exportCard(cardData(r)))
  action(ops,'继续核查反例',()=>deepenReport(r,'核查反例和其他可能原因'))
 }
 const f=add(box,'div','这份结果能支持下一步判断吗？','vote noprint')
 if(V3.full)action(f,'已核对范围、原帖与结论',e=>{
   const opened=load('localStorage',prefix+'events',[]).some(x=>x.task===r.task_id&&x.name==='evidence_opened')
   if(!opened){e.currentTarget.textContent='请先打开证据再确认';return}
   track('quality_accepted',r.task_id);e.currentTarget.textContent='已记录个人复核';e.currentTarget.disabled=true
 })
 for(const v of ['有帮助','证据不足','答非所问'])action(f,v,e=>{track('feedback_submitted',r.task_id,undefined,v);e.currentTarget.textContent='反馈已记录';e.currentTarget.disabled=true})
}
