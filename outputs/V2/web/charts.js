/* Report-local charts. Data and permitted encodings come only from the server. */
window.ICCharts=(()=>{
 const kinds={bar:'横向柱状图',grouped:'分组柱状图',line:'折线图',stacked:'堆叠柱状图',heatmap:'热力图',table:'统计表'}
 const choices=['查看问题分布','查看反馈趋势','生成竞品对比图','查看反馈类型','查看旅程阶段','查看重点证据','查看主帖数量']
 const el=(p,tag,s='',cl='')=>{const x=document.createElement(tag);x.textContent=s;x.className=cl;p.append(x);return x}
 function btn(p,name,f){const x=el(p,'button',name);x.type='button';x.onclick=f;return x}
 function download(name,blob){let x=document.createElement('a');x.download=name;x.href=URL.createObjectURL(blob);x.click();setTimeout(()=>URL.revokeObjectURL(x.href),10000)}
 const text=x=>x==null?'—':String(x)
 const field=x=>'"'+(/^\s*[=+@-]/.test(x)?"'":"")+String(x).replaceAll('"','""')+'"'
 const esc=x=>text(x).replaceAll('|','\\|').replace(/[\n\r]/g,' ')
 const desc=c=>c.source+' · '+c.version+' · '+c.filters.from+' 至 '+c.filters.to+' · '+c.filters.layer+' · 范围 '+c.denominator+' 条 · 入图 '+c.represented+' 条'
 const measure=c=>c.version==='links'?'链接数':'主帖数'
 const csv=c=>'\uFEFF'+[['分组','产品',measure(c),'范围分母','入图记录','版本','起始日','截止日','来源仓库','数据集'],...c.rows.map(x=>[x.label,x.product,x.value??'',c.denominator,c.represented,c.version,c.filters.from,c.filters.to,c.sources.join(' '),c.dataset_id])].map(r=>r.map(field).join(',')).join('\r\n')
 function markdown(c){
  if(!c?.rows)return ''
  return '\n\n### '+esc(c.title)+'\n\n'+esc(desc(c))+'\n\n'+c.sources.map(esc).join('、')+'\n\n|分组|产品|'+measure(c)+'|\n|---|---|---:|\n'+c.rows.map(r=>'|'+[r.label,r.product,r.value].map(esc).join('|')+'|').join('\n')+'\n\n'+c.limits.map(esc).join(' ')+'\n'
 }
 function graph(c,kind,onPick){
  const P=c.version==="links"?[...new Set(c.rows.map(r=>r.product))]:c.filters.products,L=[...new Set(c.rows.map(x=>x.label))],n=P.length
  const matrix=L.map((l,i)=>c.rows.slice(i*n,i*n+n))
  const root=document.createElementNS('http://www.w3.org/2000/svg','svg')
  const ink='#2e4039',gray='#68736a',grid='#dedfd5',paper='#fffdf7'
  const cols=['#365e50','#975953','#94815f','#597486','#774c66','#689183','#a46533','#524d42']
  if(document.documentElement.classList.contains('red'))[cols[0],cols[1]]=[cols[1],cols[0]]
  function svg(name,attrs={},content='',p=root){
   const node=document.createElementNS(root.namespaceURI,name)
   Object.entries(attrs).forEach(([k,v])=>node.setAttribute(k,v));if(content!=='')node.textContent=content
   p.append(node);return node
  }
  const label=(x,y,s,a='start',color=ink,sz=12)=>svg('text',{x,y,'font-size':sz,'text-anchor':a,fill:color,'font-family':'Microsoft YaHei, sans-serif'},s)
  const line=(x,y,u,v,color=grid,t=1)=>svg('line',{x1:x,y1:y,x2:u,y2:v,stroke:color,'stroke-width':t})
  const heat=kind==='heatmap',table=kind==='table',trend=kind==='line',bars=kind==='bar',stack=kind==='stacked',group=kind==='grouped'
  const top=85+Math.ceil(n/3)*26, left=bars||heat||table?280:64
  let step=bars?n*22+20:42
  const w=Math.max(825,trend?120+L.length*18:heat||table?left+135*n:bars?830:95+L.length*Math.max(100,n*19))
  const h=top+(bars||heat||table?L.length*step+42:376)
  root.setAttribute('viewBox','0 0 '+w+' '+h);root.setAttribute('width',w);root.setAttribute('height',h)
  root.setAttribute('aria-label',c.title+'，单位为'+measure(c)+'，可展开统计明细查看各值。')
  root.style.minWidth=Math.min(w,Math.max(690,w*.8))+'px'
  svg('rect',{width:w,height:h,fill:paper})
  label(22,29,c.title+'  /  条','start',ink,17);label(22,52,desc(c),'start',gray,12)
  P.forEach((p,i)=>{const x=22+(i%3)*258,y=79+26*Math.floor(i/3);svg('circle',{cx:x+4,cy:y-4,r:4,fill:cols[i%8]});label(x+16,y,(i+1)+'  '+p)})
  const max=Math.max(1,...matrix.map(a=>stack?a.reduce((v,r)=>v+(r.value||0),0):Math.max(...a.map(r=>r.value))))
  function pick(o,r){svg('title',{},r.label+' · '+r.product+' · '+text(r.value)+(r.value==null?' 缺少覆盖':' 条'),o);o.onclick=()=>onPick(r);o.style.cursor='pointer'}
  if(bars||heat||table){
   const cw=(w-left-22)/n
   if(!bars)P.forEach((p,i)=>label(left+cw*(i+.5),top-3,i+1,'middle'))
   matrix.forEach((a,i)=>{
    let y=top+step*i
    line(20,y+step-2,w-20,y+step-2)
    label(20,y+step/2+4,L[i])
    a.forEach((r,j)=>{
     const v=r.value,col=cols[j%8]
     if(bars){
      let u=y+9+22*j,sz=(w-left-80)*v/max
      pick(svg('rect',{x:left,y:u,width:Math.max(3,sz),height:14,rx:2,fill:v?col:grid}),r)
      label(left+sz+8,u+12,text(v))
     }else{
      let x=left+cw*j
      pick(svg('rect',{x,y:y+2,width:cw-3,height:step-6,fill:heat?cols[0]:paper,opacity:v==null?0:0.04+.94*v/max}),r)
      const t=label(x+cw/2,y+24,text(v),'middle',heat&&v/max>.68?paper:ink,13);pick(t,r)
     }
    })
   })
  }else{
   const bottom=top+257,dx=(w-left-28)/L.length,scale=240/Math.max(4,Math.ceil(max/4)*4)
   for(let j=0;j<=4;j++){
    const y=bottom-60*j;line(left,y,w-24,y);label(left-12,y+4,Math.round(60*j/scale),'end',gray)
   }
   const prev=[]
   matrix.forEach((a,i)=>{
    const x=left+dx*(i+.5),y=bottom+17
    if(!trend||i%Math.max(1,Math.ceil(80/dx))===0)label(x,y,L[i].split(' ')[0],'middle',gray)
    let total=0
    a.forEach((r,j)=>{
     const v=r.value,color=cols[j%8]
     if(v==null){prev[j]=null;return}
     if(trend){
      const y1=bottom-v*scale
      if(prev[j])line(...prev[j],x,y1,color,2)
      prev[j]=[x,y1]
      pick(svg('circle',{cx:x,cy:y1,r:4,stroke:paper,fill:color}),r)
     }else{
      const unit=Math.min(48,dx*.77/(group?n:1)),x1=x+(group?j-n/2:-.5)*unit
      pick(svg('rect',{x:x1,y:bottom-(total+v)*scale,width:Math.max(2,unit-2),height:Math.max(1,v*scale),fill:v?color:grid}),r)
      if(stack)total+=v
     }
    })
   })
   if(L.some(s=>/^T\d+ /.test(s)))label(22,bottom+45,'主题编号对应名称见统计明细。','start',gray)
  }
  label(22,h-13,'仅反映开源社区记录，不代表用户数量或体验优劣。缺失用 — 表示。','start',gray,11)
  return root
 }
 async function png(root){
  const canvas=document.createElement('canvas'),img=new Image()
  const scale=Math.min(2,4096/Math.max(root.width.baseVal.value,root.height.baseVal.value))
  canvas.width=root.width.baseVal.value*scale;canvas.height=root.height.baseVal.value*scale
  img.src='data:image/svg+xml;charset=utf-8,'+encodeURIComponent(new XMLSerializer().serializeToString(root))
  await img.decode();canvas.getContext('2d').drawImage(img,0,0,canvas.width,canvas.height)
  const blob=await new Promise(r=>canvas.toBlob(r,'image/png'));if(!blob)throw Error()
  download('Insight-chart.png',blob)
 }
 function mount(div,report,onSave){
  div.classList.add('ic-chart')
  const shelf=el(div,'div','','ic-chart-tools'),msg=el(div,'div','','ic-chart-msg'),stage=el(div,'div','','ic-chart-stage')
  msg.setAttribute('role','status')
  async function request(q){
   const bs=shelf.querySelectorAll('button');bs.forEach(b=>b.disabled=true);msg.textContent='正在核对统计范围…'
   try{
    const res=await fetch('/chart',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({scope:report.scope,question:q})})
    const data=await res.json();msg.textContent=''
    if(!res.ok||!data.chart?.rows){msg.textContent=data.chart?.error||data.error||'该范围暂无图表数据。';return}
    render(data.chart)
   }catch{msg.textContent='未能加载图表，请稍后重试。'}
   finally{bs.forEach(b=>b.disabled=false)}
  }
  if(report.scope&&(meta?.mode!=='public'||meta?.engine!=='archive')){
   const more=el(shelf,'select');more.setAttribute('aria-label','分析维度')
   const links=meta?.mode==='public';(links?['查看链接数量']:choices).forEach(x=>el(more,'option',x));more.hidden=links;btn(shelf,links?'查看链接数量':'生成分析图表',()=>request(more.value))
  }
  function render(c){
   stage.replaceChildren()
   if(!c?.rows){msg.textContent=c?.error||'';return}
   const nav=el(stage,'div','','ic-chart-tools'),sel=el(nav,'select');sel.setAttribute('aria-label','切换图表')
   c.allowed.forEach(k=>{const o=el(sel,'option',kinds[k]);o.value=k});sel.value=c.kind
   const scroll=el(stage,'div','','ic-chart-scroll'),info=el(stage,'p','','ic-chart-note')
   if(c.explanation)el(stage,'p',c.explanation)
   const details=el(stage,'details'),summary=el(details,'summary','查看统计明细')
   const tbl=el(el(details,'div','','ic-chart-scroll'),'table')
   const head=el(tbl,'tr')
   ;['分组','产品',measure(c),'公开原帖示例'].forEach(v=>el(head,'th',v))
   const rows=new Map()
   c.rows.forEach(r=>{
    const tr=el(tbl,'tr');rows.set(r,tr)
    ;[r.label,r.product,text(r.value)].forEach(v=>el(tr,'td',v))
    const links=el(tr,'td')
    for(const x of r.details||[]){
     if(!/^https:\/\/github\.com\/[\w.-]+\/[\w.-]+\/issues\/\d+$/.test(x.url))continue
     const a=el(links,'a','#'+x.url.split('/').pop()+' ');a.href=x.url;a.rel='noreferrer noopener';a.target='_blank';a.title=x.date
    }
    if(!links.childElementCount)links.textContent='—'
   })
   function pick(r){
    details.open=true
    rows.forEach((tr,row)=>tr.classList.toggle('picked',r===row))
    rows.get(r).scrollIntoView({block:'center'})
   }
   const foot=el(stage,'details');el(foot,'summary','查看统计口径与来源')
   el(foot,'p',desc(c)+' · '+c.aggregation+' · '+c.dataset_id.slice(0,10))
   el(foot,'p',c.sources.join('、'));if(c.filters.keyword)el(foot,'p','关键词 · '+c.filters.keyword);if(c.filters.topics?.length)el(foot,'p','研究主题 · '+c.filters.topics.join('、'))
   Object.entries(c.coverage||{}).forEach(([p,x])=>el(foot,'p',p+' · '+(x.first?x.first+' 至 '+x.last:'无记录')+' · 入图 '+x.represented+' / 范围内 '+x.total))
   c.limits.forEach(t=>el(foot,'p',t))
   let svg
   const save=btn(nav,'加入研究报告',()=>{
    report.chart={...c,kind:sel.value};onSave?.(report);save.disabled=true;save.textContent='已加入报告';stage.classList.remove('ic-unsaved')
   })
   btn(nav,'导出 PNG',async e=>{const b=e.currentTarget;b.disabled=true;try{await png(svg);msg.textContent='图表已导出。'}catch{msg.textContent='图片导出失败，请重试。'}finally{b.disabled=false}})
   btn(nav,'导出 CSV',()=>download('Insight-data.csv',new Blob([csv(c)],{type:'text/csv;charset=utf-8'})))
   const refresh=()=>{
    const done=report.chart?.dataset_id===c.dataset_id&&report.chart?.kind===sel.value
    save.disabled=done;save.textContent=done?'已加入报告':'加入研究报告'
    stage.classList.toggle('ic-unsaved',!done)
    scroll.replaceChildren(svg=graph(c,sel.value,pick))
    info.textContent='入图 '+c.represented+' / '+c.denominator+' 条 · '+c.version+' · '+(c.limits.find(x=>x.includes('线索')||x.includes('AI 探索')||x.includes('证据'))||c.limits[0])
   }
   sel.onchange=refresh;refresh()
  }
  render(report.chart)
 }
 return {mount,markdown,csv}
})()

