// All text received from repositories is untrusted. Render through textContent only.
const bound=(()=>{
 let range={},latest
 const readonly=()=>meta.mode==='public'||meta.engine==='archive'
 const fmt=x=>x===null||x===undefined?'未知':x.toLocaleString('zh-CN')
 const date=(offset=0)=>new Date(Date.now()-offset*86400000).toISOString().slice(0,10)
 const msg=(p,text)=>{const el=add(p,'p',text,'dataNote');el.setAttribute('role','status');return el}
 function field(p,name,value='',opts=null,type='text'){
  const l=add(p,'label',name,'editlabel'),i=add(l,opts?'select':'input','')
  i.setAttribute('aria-label',name)
  if(opts)for(const [k,t] of opts)i.add(new Option(t,k))
  else i.type=type
  i.value=value||'';return i
 }
 async function get(url,args){
  const r=await fetch(url+'?'+new URLSearchParams(args))
  const value=await r.json()
  if(!r.ok||value.error)throw Error(value.error||'请求失败，请重试。')
  return value
 }
 const catalog=(version='latest')=>get('/catalog',{version})
 function menu(products,keep){
  $('menu').replaceChildren();selected=[]
  const choice=()=>{$('scope').querySelector('span').textContent=selected.length===1?selected[0].replace('Stable Diffusion WebUI','SD WebUI'):selected.length?selected.length+' 款产品':'全部产品'}
  products.forEach(p=>{
   const l=add($('menu'),'label',''),c=add(l,'input','');c.type='checkbox';l.append(p)
   c.onchange=()=>{selected=c.checked?[...selected,p]:selected.filter(n=>n!==p);choice();if(range.sources?.length){range.sources=[];$('range').textContent='来源与时间'}}
   if(keep.includes(p)){c.checked=true;selected.push(p)}
  });choice()
 }
 const names=d=>[...new Set(d.sources.map(s=>s.product))]
 function reset(){range={};$('range').textContent='来源与时间';if(meta)menu(meta.products,[])}
 function summary(d){
  latest=d
  const rows=d.sources.reduce((n,x)=>n+x.count,0)
  meta.products=names(d)
  $('source').textContent='GitHub · '+meta.products.length+' 款创作工具 · '+fmt(rows)+(readonly()?' 个案例来源链接':' 条本机样本（含研究摘要）')+' · '+d.version
 }
 function initialize(x){
  menu(x.products,[])
  if(readonly()){
   $('range').hidden=true
   $('mode').textContent='公开预演 · 仅收录精选案例与来源链接'
   if(x.engine!=='archive'){
    $('mode').textContent='公开预演 · 仅统计精选案例的来源链接，可按产品对比数量'
    $('query').placeholder='例如，统计每款产品收录的案例来源链接数量'
   }
  }
  catalog().then(d=>{summary(d);if(!range.version)menu(meta.products,selected)}).catch(()=>{$('notice').textContent='研究数据暂不可用，请稍后刷新。'})
 }
 function dates(p,preset='all',lo='',hi='',research=false){
  const f=field(p,'时间范围',preset,[['30','最近 30 天'],['90','最近 90 天'],['365','最近一年'],['manual','自定义时间'],['all',research?'全部可用反馈':'全部历史反馈']])
  const box=add(p,'div','','dateGrid'),a=field(box,'起始日期',lo,null,'date'),b=field(box,'结束日期',hi,null,'date')
  function show(){
   box.hidden=f.value!=='manual'
   if(!box.hidden){a.value||=date(89);b.value||=date()}
  }
  show();f.onchange=show
  return ()=>{
   if(f.value==='all')return research?{}:{from:'all',to:date()}
   if(f.value!=='manual')return {from:date(Number(f.value)-1),to:date()}
   if(!a.value||!b.value||a.value>b.value)throw Error('请检查日期范围。')
   return {from:a.value,to:b.value}
  }
 }
 function open(title,wide=false){
  const p=drawer(title);$('drawer').classList.toggle('wide',wide);return add(p,'div','','dataBook')
 }
 async function ranges(){
  const p=open('选择研究范围')
  const status=msg(p,'正在读取数据版本…')
  try{
   const d=await catalog();summary(d)
   const v=field(p,'数据版本',range.version||'latest',[['latest','最新 · '+d.version],...d.versions.slice().reverse().map(s=>[s,s])])
   const analysis=readonly()?null:field(p,'分析方式',range.analysis||'auto',[['auto','自动选择分析方式'],['stats','数据统计分析'],['deep','用户反馈深度研究'],['both','综合研究']])
   const time=dates(p,range.from?'manual':'all',range.from,range.to,true)
   const repos=add(p,'div','')
   const save=action(p,'应用研究范围',()=>{},'solid')
   async function refresh(){
    const target=v.value;save.disabled=true;repos.replaceChildren()
    try{
     const source=target==='latest'?d:await catalog(target)
     if(target!==v.value)return
     status.textContent='仅使用已登记的公开 GitHub Issues。未勾选仓库时按所选产品研究。日期按 UTC 计算。'
     add(repos,'h3','GitHub 仓库')
     for(const s of source.sources){
      const l=add(repos,'label','','repoChoice'),c=add(l,'input','');c.type='checkbox';c.value=s.repo;c.checked=range.sources?.includes(s.repo)||false;l.append(s.repo)
     }
     save.disabled=false
     save.onclick=()=>{
      try{
       const sources=Array.from(repos.querySelectorAll('input:checked'),c=>c.value)
       const products=names(source)
       if(!sources.length&&selected.some(n=>!products.includes(n)))throw Error('此版本没有部分所选产品，请选择可用仓库。')
       const datesChosen=time()
       menu(products,sources.length?source.sources.filter(s=>sources.includes(s.repo)).map(s=>s.product):selected)
       range={version:target,sources,analysis:analysis?.value||'auto',...datesChosen}
       $('range').textContent=[analysis&&analysis.value!=='auto'?analysis.selectedOptions[0].textContent:'',target==='latest'?'':target,sources.length?sources.length+' 仓':'',range.from?'限定时间':''].filter(Boolean).join(' · ')||'来源与时间'
       $('drawer').close()
      }catch(e){status.textContent=e.message}
     }
    }catch(e){status.textContent=e.message}
   }
   v.onchange=refresh;await refresh()
  }catch(e){status.textContent=e.message}
 }
 function actions(p){return add(p,'div','','dataActions')}
 function runLine(x){return [x.version,x.repo,x.at,'新增 '+fmt(x.added),'更新 '+fmt(x.updated),'重复 '+fmt(x.duplicates),'隔离 '+fmt(x.isolated),fmt(x.requests)+' 次请求',fmt(x.seconds)+' 秒'].join(' · ')}
 async function library(){
  if(!meta)return
  const p=open('研究数据',true),note=msg(p,'正在读取数据…')
  try{
   const d=await catalog();summary(d)
   note.textContent=(readonly()?'仅统计公开案例收录的链接，不代表仓库全部反馈。':'仅收录公开 GitHub 主帖，分类覆盖为探索性标签。')+' 当前版本 '+d.version
   const tools=actions(p)
   if(!readonly()){
    action(tools,'添加研究产品',()=>admin(),'solid')
    action(tools,'添加数据来源',()=>admin(null,null,true))
    action(tools,'查看同步记录',()=>{
     const log=open('同步记录');action(log,'返回研究数据',library)
     if(!d.runs.length)msg(log,'暂无增量同步记录。')
     d.runs.forEach(r=>add(log,'p',runLine(r)))
    })
   }
   action(tools,'查看原始证据',()=>{$('drawer').classList.remove('wide');$('explore').click()})
   for(const s of d.sources){
    const block=add(p,'section','','sourceEntry')
    const head=add(block,'div','','sourceHead')
    add(head,'strong',s.product);add(head,'b',fmt(s.count)+(readonly()?' 个链接':' 条主帖'))
    add(block,'p','GitHub · '+s.repo)
    if(s.first&&s.last)add(block,'p','实际发帖 '+s.first.slice(0,10)+' — '+s.last.slice(0,10))
    add(block,'small',(readonly()?'链接日期 ': '采集窗口 ')+(s.from==='2008-01-01'?'全部历史':s.from||'未知')+' — '+(s.to||'未知'))
    add(block,'small','更新于 '+(s.updated_at||'未知').replace('T',' ').replace('Z',' UTC'),'updatedAt')
    if(!readonly()){
     add(block,'p',(s.quality||'待核对')+'　·　探索分类 '+fmt(s.classified)+' / '+fmt(s.count))
    }
    const row=actions(block)
    action(row,'浏览用户反馈',()=>browse(s,d.version))
    if(!readonly()){
     action(row,'更新反馈数据',()=>admin(s))
     action(row,'研究此产品',()=>{$('drawer').close();home(true);menu(meta.products,[s.product]);$('query').focus()})
    }
   }
  }catch(e){note.textContent=e.message;action(p,'重新加载',library)}
 }
 function browse(s,version){
  const p=open(s.product+' · 用户反馈')
  action(p,'返回研究数据',library)
  const q=field(p,readonly()?'检索原帖编号':'检索反馈');q.maxLength=80
  const go=action(p,'检索反馈',search,'solid'),out=add(p,'div','')
  async function search(){
   if(go.disabled)return
   go.disabled=true;out.textContent='正在检索…'
   try{
    const d=await get('/feedback',{repo:s.repo,q:q.value.trim(),version})
    out.replaceChildren();msg(out,version+' · 共 '+fmt(d.total)+' 条，展示 '+d.items.length+' 条')
    for(const x of d.items){
     const entry=add(out,'section','','sourceEntry')
     add(entry,'small',sourceText(x)+' · '+x.quality);add(entry,'p',x.title||'原帖来源')
     if(legal(x)){const link=add(entry,'a','查看原始证据 ↗');link.href=x.url;link.target='_blank';link.rel='noopener noreferrer';link.onclick=()=>track('evidence_view')}
    }
   }catch(e){out.textContent=e.message}finally{go.disabled=false}
  }
  q.onkeydown=e=>{if(e.key==='Enter')search()};search()
 }
 function admin(s,resume,attach=false){
  if(readonly())return
  const p=open(s?'更新反馈数据':attach?'添加数据来源':'添加研究产品')
  action(p,'返回研究数据',library)
  msg(p,'GitHub · 仅支持生成式 AI 创作工具的公开仓库。日期按 UTC 计算，仅在确认采集后写入数据。')
  const fields=add(p,'fieldset','')
  const product=field(fields,'产品名称',s?.product||'',attach?[['','选择产品'],...meta.products.map(n=>[n,n])]:null)
  const repo=field(fields,'GitHub 仓库地址',s?.repo)
  repo.placeholder='https://github.com/owner/repository';repo.maxLength=180
  if(s){product.readOnly=true;repo.readOnly=true}
  const time=s?()=>({}):dates(fields,'90')
  const key=field(p,'本机管理口令','',null,'password');key.autocomplete='off';key.placeholder='本机 runtime/v21/admin.txt'
  $('drawer').addEventListener('close',()=>{key.value=''},{once:true})
  const note=msg(p,''),out=add(p,'div','')
  const preview=action(p,'检查数据来源',check,'solid')
  fields.oninput=()=>{out.replaceChildren();note.textContent=''}
  async function send(path,data){
   const r=await fetch(path,{method:'POST',headers:{'Content-Type':'application/json','X-Admin':key.value.trim()},body:JSON.stringify(data)})
   if(!r.ok){const val=await r.json().catch(()=>({}));throw Error(val.error||'请检查管理口令和仓库信息。')}
   return r
  }
  async function check(){
   out.replaceChildren();note.textContent='正在检查数据来源…';preview.disabled=fields.disabled=true
   try{
    const payload={product:product.value.trim(),repo:repo.value.trim(),mode:s?'delta':'add',...time()}
    if(!payload.product||!payload.repo||!key.value.trim())throw Error('请填写产品名称、仓库和本机管理口令。')
    const r=await (await send('/preview',payload)).json()
    if(r.error)throw Error(r.error)
    note.textContent='来源检查完成，确认后开始'+(s?'更新。':'采集。')
    add(out,'h3',r.product+' · '+r.repo)
    add(out,'p',r.description||'公开 GitHub Issues')
    add(out,'p',(r.from==='all'?'全部历史':r.from||'最近同步点')+' — '+(r.to||'当前'))
    add(out,'p','预计主帖 '+fmt(r.estimated)+' 条 · 请求 '+fmt(r.requests)+' 次 · 耗时 '+fmt(r.seconds)+' 秒 · 模型费用 '+fmt(r.cost)+' 元')
    if(r.estimate_note)add(out,'small',r.estimate_note)
    let c
    if(r.needs_confirmation){
     const l=add(out,'label','','repoChoice');c=add(l,'input','');c.type='checkbox';l.append('已确认仓库属于生成式 AI 创作工具')
    }
    action(out,s?'确认更新反馈':'开始采集',async()=>{
     if(c&&!c.checked){note.textContent='请确认产品所属领域。';return}
     const task_id=crypto.randomUUID().replaceAll('-','')
     fields.disabled=key.disabled=preview.disabled=true
     out.replaceChildren();note.textContent='正在提交授权请求…'
     const log=add(out,'ol','')
     const cancel=action(out,'停止同步',async()=>{
      cancel.disabled=true
      try{const r=await post('/cancel',{task_id});note.textContent=r.ok?'停止请求已提交，等待同步状态。':'未能提交停止请求。'}catch{note.textContent='无法确认停止，请查看同步记录。'}
     })
     try{
      const response=await send('/sync',{...payload,confirm:true,token:r.token,domain_confirmed:!!c?.checked,task_id})
      const reader=response.body.pipeThrough(new TextDecoderStream()).getReader()
      let buf=''
      while(true){
       const {done,value}=await reader.read()
       buf+=value||'';const parts=buf.split('\n');buf=done?'':parts.pop()
       for(const part of parts){
        if(!part.trim())continue
        const x=JSON.parse(part)
        if(x.error)throw Error(x.error)
        if(x.done){
         add(log,'li',runLine(x.done));note.textContent=x.done.vector_pending?'主帖同步完成，语义索引待更新。':'同步完成。';cancel.hidden=preview.hidden=true
         key.value=''
         action(out,'查看研究数据',library)
         if(resume)action(out,'继续研究',()=>{$('drawer').close();run({...resume,version:'latest'})},'solid')
         else action(out,'研究此产品',()=>{$('drawer').close();home(true);menu(meta.products,[r.product]);$('query').focus()},'solid')
         try{summary(await catalog());if(!range.version||range.version==='latest')menu(meta.products,selected)}catch{msg(out,'请刷新页面以加载最新目录。')}
         return
        }
        const text=x.summary||x.message||x.stage||x.status
        if(text){note.textContent=text;if(log.lastChild?.textContent!==text)add(log,'li',text)}
       }
       if(done)throw Error('同步连接已中断，请查看同步记录后重试。')
      }
     }catch(e){
      note.textContent=e.message;cancel.hidden=true
      fields.disabled=key.disabled=preview.disabled=false
     }
    },'solid')
   }catch(e){note.textContent=e.message}
   finally{fields.disabled=preview.disabled=false}
  }
 }
 async function update(req,x){
  $('steps').firstChild.textContent='等待确认数据范围'
  const root=$('result');root.replaceChildren()
  add(root,'h3','当前数据尚未覆盖全部研究时间')
  msg(root,x.update)
  const row=actions(root)
  action(row,'仅使用已有数据',()=>run({...req,limited:true}))
  action(row,'修改问题',()=>home())
  if(readonly()){msg(root,'公开预演不允许采集，可通过反馈提出更新建议。');return}
  try{
   const d=await catalog()
   d.sources.filter(s=>(!x.products?.length||x.products.includes(s.product))&&(!req.sources?.length||req.sources.includes(s.repo))).forEach(s=>action(row,'更新反馈数据 · '+s.repo,()=>admin(s,req),'solid'))
  }catch(e){msg(root,e.message)}
 }
 function deep(r,question,newText){
  const scope=r.scope||{}
  const expand=/加入|加上|增加|新增|和.+对比/.test(newText)
  const products=[...(scope.products||Object.keys(r.counts))]
  if(expand)for(const name of meta.products)if(newText.toLowerCase().includes(name.toLowerCase())&&!products.includes(name))products.push(name)
  const body={question,products,parent_id:r.task_id,version:scope.version||scope.data_version||'latest',sources:expand?[]:scope.sources||scope.source_ids||[]}
  if(!/最近|近\s*\d+|本周|本月|今年|20\d\d/.test(newText))Object.assign(body,{from:scope.from,to:scope.to})
  return body
 }
 document.addEventListener('DOMContentLoaded',()=>{
  $('library').onclick=library;$('range').onclick=ranges
  $('about').onclick=()=>{
   const p=open('关于产品')
   add(p,'h3','Insight Copilot')
   add(p,'p','面向生成式 AI 创作工具的反馈研究助手。以公开主帖为线索，比较产品、寻找痛点和核验依据。')
   action(p,'查看研究方法',()=>$('method').click())
   action(p,'查看 AI 效果与评测',()=>$('lab').click())
   add(p,'h3','产品演进')
   add(p,'p','从多模块运营工作台，到围绕研究任务组织证据与报告，再到支持按版本分析多个公开仓库。')
   add(p,'h3','技术与权限')
   add(p,'p','研究过程只读查询 SQLite，图表以程序统计结果为准。管理员须预览并授权后才能更新。历史研究仅保存在当前浏览器标签页。')
  }
 })
 return {range:()=>({...range}),initialize,update,reset,deep}
})()
