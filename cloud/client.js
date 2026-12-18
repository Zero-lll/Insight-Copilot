// Explicit consent per paid research. Basic functions never depend on inference.
const options=add($('mode'),'div','')
const mode=add(options,'select','')
mode.setAttribute('aria-label','研究方式')
mode.add(new Option('浏览器分析 · '+notes.length+' 条','local'))
const indicator=add(options,'p','正在检查研究库…')
let hostedCount=0, serial=0
function describe(){
 indicator.textContent=mode.value==='ai'?'公开问题和检索摘要将通过 CloseAI 发给 DeepSeek。每天最多 5 次，请勿提交个人信息。':
 mode.value==='sql'?'服务器只读查询 · 不调用大模型。可在研究数据面板筛选摘要。':'本机计算 · 不调用大模型'
}
mode.onchange=describe
fetch('./api/state',{signal:AbortSignal.timeout(9000)}).then(x=>x.json()).then(x=>{
 hostedCount=x.count
 mode.add(new Option('统计与语义检索 · '+x.count+' 条','sql'))
 if(x.ai)mode.add(new Option('AI 研究 · '+x.count+' 条','ai'))
 mode.value='sql';describe()
}).catch(()=>indicator.textContent='研究库暂不可用，可继续浏览器分析。')
function stop(){serial++}
async function run(req){
 const id=++serial
 if(mode.value==='local'||req.case!=null||req.exact)return offlineReport(req)
 const ai=mode.value==='ai'
 let q=req.parent?req.parent+' · '+req.question:req.question
 work(q)
 $('steps').firstChild.textContent='正在查询公开研究库…'
 const fallback=()=>{
  failed(req,'研究服务暂不可用。可切换到浏览器分析继续。')
  action($('result'),'改用浏览器分析',()=>offlineReport(req))
 }
 try{
  const res=await fetch('./api/research',{method:'POST',headers:{'Content-Type':'application/json'},
   body:JSON.stringify({question:q,products:req.products,from:req.from,to:req.to,ai}),signal:AbortSignal.timeout(95000)})
  const r=await res.json()
  if(id!==serial)return
  if(!res.ok){
   $('steps').firstChild.textContent='未完成研究'
   if(res.status>=500)return fallback()
   failed(req,r.error||'请检查研究范围。')
   action($('result'),'使用浏览器摘要',()=>offlineReport(req))
   return
  }
  r.scope.version='公开摘要 '+hostedCount+' 条'
  r.limits=r.limits.replace('本机','服务端')
  offlineReport({question:q,response:r,retry:req})
 }catch{if(id===serial)fallback()}
}
