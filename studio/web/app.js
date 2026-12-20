let catalog=[]
import {shiftMark,onOutline,load,deliver,paint,bounds,frame,drawImage,clamp} from './export.js'
const $=id=>document.getElementById(id),esc=s=>String(s??'').replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;')
const {info,state,token,error}=await (await fetch('/project'+(globalThis.location?.search||''))).json()
if(error){$('title').textContent=error;throw Error(error)}
const {views,revisions:runs}=info
let version=state.version,issues=state.issues,current=null,view=views[0],run=runs.find(r=>r.id===info.target)||runs.at(-1),previous=runs.find(r=>r.id===info.parent)||runs[0],capture=null
let images,epoch=0,zoom=1,mx=.5,my=.5,tool='Circle',link=false,hide=false,drag,space=false,orbit,notice,history=[],future=[],saveTimer,queue=Promise.resolve(),seq=0,failed=false
const selected=()=>issues.find(i=>i.id===current)
const fields=['category','priority','status','comment']
$('title').textContent=info.title
const categories=['Missing geometry','Incorrect proportions','Missing detail','Material or colour','Insufficient depth','Clipping / Z-fighting','Floating geometry','Incorrect placement','Lighting or shading','Other','Investigate','Preserve']
categories.forEach((s,i)=>$('category').add(new Option((i<10?(i+1)%10+' · ':'')+s,s)))
$('category').selectedIndex=2
for(const r of runs)for(const s of ['run','before'])$(s).add(new Option(r.name,r.id))
$('run').value=run.id
$('before').value=previous.id
for(const option of $("mode").options || []){
 if(runs.length===1&&['Three-way','Wipe','Changes'].includes(option.value))option.disabled=true
 if(option.value==='Depth ties'&&!Object.keys(run.masks).length)option.disabled=true
 if(option.value==='Detached'&&!Object.keys(run.gaps).length)option.disabled=true
}
const workspaceKey=info.key
if(workspaceKey){
 historyURL()
 function historyURL(){window.history.replaceState(null,'','/?key='+encodeURIComponent(workspaceKey))}
 $('run').replaceChildren(new Option(run.name,run.id));$('run').disabled=true
 $('library').onchange=async()=>{
  const key=$('library').value
  if(key===workspaceKey)return
  $('library').disabled=true
  await flush()
  if(!failed)location.assign('/?key='+encodeURIComponent(key))
  else{$('library').disabled=false;$('library').value=workspaceKey}
 }
}
const paths={Circle:'M17 9a8 7 0 1 0-16 0 8 7 0 1 0 16 0',Box:'M2 3H16V15H2Z',Draw:'M2 13L12 3Q14 1 16 4L6 15L2 16Z M10 5L14 8',Arrow:'M2 16L16 2M6 2H16V12',Pin:'M9 17Q-2 6 6 2Q9 0 12 2Q20 6 9 17 M11 7A2 2 0 1 1 7 7A2 2 0 1 1 11 7',Pan:'M9 1V17M1 9H17M6 4L9 1L12 4M6 14L9 17L12 14M4 6L1 9L4 12M14 6L17 9L14 12'}
const icon=k=>'<svg width="17" height="17" viewBox="0 0 18 18" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"><path d="'+paths[k]+'"/></svg>'
for(const k of Object.keys(paths)){
 const b=document.createElement('button');b.title=k;b.innerHTML=icon(k)+'<span>'+k+'</span>';b.className=k===tool?'active':''
 b.onclick=()=>{tool=k;for(const v of $('tools').children)v.classList.toggle('active',v===b);document.querySelectorAll('section canvas').forEach(c=>c.style.cursor=k==='Pan'?'grab':'crosshair')}
 $('tools').append(b)
}
function toast(t){$('toast').textContent=t;$('toast').hidden=false;clearTimeout(notice);notice=setTimeout(()=>$('toast').hidden=true,4200)}
function modal(html){$('content').innerHTML=html;$('modal').showModal()}
async function post(path,data){
 const r=await fetch(path+(path.includes('?')?'&':'?')+'key='+encodeURIComponent(workspaceKey),{method:'POST',headers:{'X-Studio':token},body:data instanceof Blob?data:JSON.stringify(data)})
 const v=await r.json();if(!r.ok)throw Error(v.error);return v
}
function snapshot(){return issues.map(i=>({...i,marks:i.marks.slice()}))}
function record(){history.push(snapshot());future=[];buttons()}
function buttons(){$('undo').disabled=!history.length;$('redo').disabled=!future.length}
function save(){
 clearTimeout(saveTimer);$('save').textContent='Saving…'
 const ticket=++seq
 saveTimer=setTimeout(()=>flush(ticket),320)
}
function flush(ticket=seq){
 clearTimeout(saveTimer)
 const items=structuredClone(issues)
 queue=queue.then(async()=>{
  version=(await post('/save',{issues:items,version})).version
  failed=false;if(ticket===seq)$('save').textContent='✓ Saved locally'
 }).catch(e=>{failed=true;$('save').textContent='Unsaved · '+e.message;toast(e.message)})
 return queue
}
window.onbeforeunload=e=>{if(failed||$('save').textContent==='Saving…'){e.preventDefault();e.returnValue=true}}
function restore(a,b){
 if(!a.length)return
 b.push(snapshot());issues=a.pop();current=selected()?.id||null
 for(const i of issues)if(!i.spatial)locate(i)
 buttons();save();editor();list();draw()
}
$('undo').onclick=()=>restore(history,future);$('redo').onclick=()=>restore(future,history)
const worker=new Worker('/space.js',{type:'module'}),pending=new Map()
worker.onmessage=({data})=>{
 const item=pending.get(data.id);pending.delete(data.id)
 if(!issues.includes(item)||item.request!==data.id)return
 if(data.error)toast(data.error)
 item.spatial=data.result||{error:data.error}
 if(selected()===item)details()
 save()
}
worker.onerror=e=>{toast(e.message);pending.clear()}
function locate(i,moved){
 const r=runs.find(r=>r.id===i.run)
 if(!r?.mesh)return
 const mark=moved||i.marks.filter(m=>m.side==='model').at(-1)||i.marks[0]
 if(i.capture&&mark.side==='photo'){i.spatial={};return}
 const id=crypto.randomUUID()
 i.request=id;i.spatial=null;pending.set(id,i)
 worker.postMessage({id,run:r,views:views.map(v=>({id:v.id,camera:r.cameras[v.id]})),cam:i.capture?.cam||r.cameras[i.view],box:bounds(mark,mark.tool==='Pin'||mark.tool==='Arrow'?.009:.001),shape:mark.tool})
}
function details(){
 const i=selected(),s=i?.spatial,el=$('detail')
 el.replaceChildren()
 if(!i)return
 const h=s?.hit
 el.textContent=h?h.object+' · '+h.material+'  /  '+h.xyz.map(a=>a.toFixed(2)).join(', ')+' m':s?'No surface at this mark':runs.find(r=>r.id===i.run)?.mesh?'Finding surfaces…':'Image-only revision'
 const reply=runs.find(r=>r.id===info.target&&r.responses?.[i.uid])
 if(reply&&!i.capture){
  const b=document.createElement('button');b.textContent='Compare with parent'
  b.onclick=()=>{$('before').value=info.parent;previous=runs.find(r=>r.id===info.parent)||runs[0];$('mode').value='Three-way';refresh()}
  el.append(document.createElement('br'),b,document.createTextNode(' '+reply.responses[i.uid]))
 }
 if(reply&&i.status==='Open'){
  const note=document.createElement('small');note.textContent='Ready for your review';el.append(note)
 }
 if(i.response&&(!reply||i.capture)){let p=document.createElement('p');p.textContent=i.response;el.append(p)}
 if(s?.other?.length){
  el.append(document.createElement('br'))
  for(const p of s.other.filter(p=>p.view!==i.view||i.capture)){
   let b=document.createElement('button');const v=views.find(v=>v.id===p.view);b.textContent=v.title+' ↗'
   b.onclick=()=>{go(v);[mx,my]=p.at;zoom=4;target=p;draw()}
   el.append(b)
  }
 }
}
function editor(){
 const i=selected()
 $('references').disabled=!i
 $('references').textContent=i?.references?.length?'Reference photos ('+i.references.length+') · Edit':'＋ Add reference photos'
 $('donate').disabled=!i
 $('donate').textContent=i?.donor?'Source · '+i.donor.key+' · '+i.donor.mode:'＋ Borrow a component or finish'
 $('pairHint').hidden=!i
 if(i)$('pairHint').textContent=i.marks.some(m=>m.side==='photo')&&i.marks.some(m=>m.side==='model')
  ?'Paired · Drag the left mark to adjust the photo crop.'
  :i.capture?'Context only · Link another mark on the other image.':'Estimated match · Drag the left outline to correct it, or link a new shape.'
 $('heading').textContent=i?'Issue '+i.id+' · '+i.run:'Next mark'
 $('remove').hidden=!i;$('link').disabled=!i
 link=false;$('link').classList.remove('active')
 for(const k of fields)$(k).value=i?i[k]:({category:$('category').value,priority:'Normal',status:'Open',comment:''})[k]
 details()
}
function list(){
 $('count').textContent=issues.length
 const f=$('filter').value
 const visible=issues.filter(i=>f==='All issues'||(f==='This view'&&i.view===view.id)||(f==='Preserved'&&i.category==='Preserve')||(f==='Unresolved'&&i.status!=='Accepted'&&i.category!=='Preserve'))
 $('list').innerHTML=visible.map(i=>'<button data-id="'+i.id+'" class="'+(current===i.id?'current':'')+'"><b>'+i.id+'　'+esc(i.category)+'</b><small>'+esc(i.view)+' · '+esc(i.run)+' · '+esc(i.priority)+' · '+esc(i.status)+'</small>'+esc(i.comment.slice(0,100))+'</button>').join('')||'<div class="empty">'+icon('Circle')+'<b>'+(issues.length?'No matching issues':'Mark a detail to start')+'</b><br>Draw on either image. Scroll to zoom and hold Space to pan.</div>'
 for(const b of $('list').children)if(b.dataset.id)b.onclick=()=>jump(issues.find(i=>i.id===b.dataset.id))
 $('finish').disabled=!issues.length
}
function jump(i){
 run=runs.find(r=>r.id===i.run);$('run').value=run.id
 go(views.find(v=>v.id===i.view),i.capture)
 current=i.id
 const [x,y,w,h]=frame(i.marks);mx=x+w/2;my=y+h/2;zoom=Math.min(6,.75/Math.max(w,h));zoom=Math.max(1,zoom)
 editor();list();draw()
}
for(const k of fields)$(k).oninput=()=>{
 const i=selected();if(!i)return
 record();i[k]=$(k).value;save();draw();list()
}
$('keep').onclick=()=>{$('category').value='Preserve';$('category').oninput()}
$('remove').onclick=()=>{record();issues=issues.filter(i=>i.id!==current);save();$('new').click()}
$('new').onclick=()=>{
 current=null;editor();list();draw()
 if(tool==='Pan')$('tools').firstElementChild.click()
}
$('filter').onchange=list
$('link').onclick=()=>{link=!link;$('link').classList.toggle('active',link);if(link)toast('Draw on either panel to add a mark to this issue.')}
function add(mark){
 record()
 let i=selected()
 if(link&&i&&i.view===view.id&&i.run===run.id){i.marks.push(mark)}
 else{
  const id=String(1+Math.max(0,...issues.map(v=>+v.id))).padStart(3,'0')
  i={id,uid:crypto.randomUUID(),run:run.id,before:previous.id,view:view.id,marks:[mark],capture,...Object.fromEntries(fields.map(k=>[k,$(k).value]))}
  if(current){i.comment='';i.status='Open';i.priority='Normal'}
  issues.push(i);current=id
 }
 hide=false;$('marks').textContent='Hide marks';locate(i);editor();list();draw();save()
}
let target=null
function go(v,shot=null){
 if($('scope')?.value==='changed'&&$('film').children[views.indexOf(v)]?.hidden)resetScope()

 view=v;capture=shot;target=null;current=null;zoom=1;mx=my=.5
 if(shot)$('mode').selectedIndex=0
 $('mode').disabled=!!shot
 for(const b of $('film').children)b.classList.toggle('current',b.dataset.id===v.id)
 $('credit').innerHTML=v.credit
 if(v.approximate)$('credit').prepend('Approximate view · adjust photo marks independently · ')
 $('credit').title=v.note
 $('orbit').disabled=!run.mesh;$('caption').textContent=shot?'3D capture':'Model'
 editor();list();refresh()
}
for(const [j,v] of views.entries()){
 const b=document.createElement('button')
 b.dataset.id=v.id;b.innerHTML='<img alt="" src="'+v.photo+'">'+String(j+1).padStart(2,'0')+'　'+esc(v.title)
 b.title=v.note;b.onclick=()=>go(v);$('film').append(b)
}
async function refresh(){
 $('change').hidden=true;const n=++epoch,m=$('mode').value
 $('oldpanel').hidden=m!=='Three-way'
 $('baseline').hidden=!['Three-way','Wipe','Changes'].includes(m)
 $('slider').hidden=!['Wipe','Photo blend'].includes(m)
 const mask=m==='Depth ties'?run.masks[view.id]:m==='Detached'?run.gaps[view.id]:null
 if(!mask&&['Depth ties','Detached'].includes(m)){toast('No audit overlay for this revision');$('mode').selectedIndex=0}
 images=null;draw()
 try{
  const ims=await Promise.all([view.photo,capture?.url||run.images[view.id],!$('baseline').hidden&&previous.images[view.id],mask].map(u=>u?load(u):null))
  if(n===epoch){images=ims;draw();if(m==='Changes')changeReport(ims[1],ims[2])}
 }catch(e){toast('Could not open this view. '+e.message)}
}
$('mode').onchange=refresh;$('slider').oninput=draw
$('run').onchange=()=>{
 const i=selected();run=runs.find(r=>r.id===$('run').value)
 if(i&&!capture&&i.run!==run.id){
  link=false;$('link').disabled=true;previous=runs.find(r=>r.id===i.run);$('before').value=previous.id;$('mode').value='Three-way'
  $('orbit').disabled=!run.mesh;refresh()
 }else go(view)
}
$('before').onchange=()=>{previous=runs.find(r=>r.id===$('before').value);resetScope();refresh()}
if($('sources'))$('sources').onclick=()=>{
 const photos=[...(info.sources||[]),...views.filter(v=>!info.sources?.some(r=>r.full===v.full))]
 modal('<h2>Reference sources</h2>'+photos.map(v=>
  '<p><b>'+esc(v.issue?'Review '+v.issue+' · '+v.name:v.title)+'</b> '+esc(v.note)+'</p>'+
  '<a target="_blank" rel="noopener" href="'+v.full+'"><img loading="lazy" style="max-height:36vh" src="'+v.full+'"></a><p>'+esc(v.credit)+'</p>'
 ).join(''))
}
$('original').onclick=()=>modal('<img src="'+view.full+'"><p>'+view.credit+'</p>'+esc(view.note))
$('marks').onclick=()=>{hide=!hide;$('marks').textContent=hide?'Show marks':'Hide marks';draw()}
$('expand').onclick=()=>document.fullscreenElement?document.exitFullscreen():document.documentElement.requestFullscreen()

// Pixel deltas are inspection hints only. The mask excludes marked regions.
function changeReport(model,old){
 const c=document.createElement('canvas'),w=c.width=600,h=c.height=Math.round(600*view.aspect)
 const ctx=c.getContext('2d',{willReadFrequently:true})
 const pixels=im=>{ctx.drawImage(im,0,0,w,h);return ctx.getImageData(0,0,w,h).data}
 const a=pixels(model),b=pixels(old)
 const boxes=issues.filter(i=>!i.capture&&i.view===view.id&&[previous.id,run.id].includes(i.run)&&i.category!=='Preserve').flatMap(i=>i.marks.map(m=>bounds({points:m.points},.01)))
 let changed=0,total=0
 for(let j=0;j<w*h;j++){
  const x=(j%w)/w,y=Math.floor(j/w)/h
  if(boxes.some(([u,v,s,t])=>x>=u&&x<=u+s&&y>=v&&y<=v+t))continue
  total++
  const p=j*4
  if(Math.max(...[0,1,2].map(q=>Math.abs(a[p+q]-b[p+q])))>32)changed++
 }
 $('change').textContent=total?(changed/total*100).toFixed(1)+'% changed outside edits · includes lighting':'All pixels marked'
 $('change').hidden=false
}
function rect(c){
 const aspect=c.id!=='photo'&&capture?capture.cam.h/capture.cam.w:view.aspect
 const w=Math.min(c.clientWidth,c.clientHeight/aspect)*zoom,h=w*aspect
 return [c.clientWidth/2-mx*w,c.clientHeight/2-my*h,w,h]
}
function draw(){
 $('zoom').textContent=zoom===1?'Fit':Math.round(zoom*100)+'%'
 for(const key of ['photo','old','model']){
  const c=$(key)
  if(!c.clientWidth)continue
  const ratio=devicePixelRatio
  c.width=c.clientWidth*ratio;c.height=c.clientHeight*ratio
  const ctx=c.getContext('2d');ctx.scale(ratio,ratio)
  if(!images)continue
  const [photo,model,old,mask]=images,r=rect(c),[x,y,w,h]=r
  const layer=(a,p=1)=>drawImage(ctx,a,r,p)
  if(key==='photo')layer(photo,view.pad)
  if(key==='old'&&old)layer(old)
  if(key==='model'){
   layer(model)
   const m=$('mode').value,t=$('slider').value/100
   ctx.save()
   if(m==='Photo blend'){ctx.globalAlpha=t;layer(photo,view.pad)}
   if(m==='Wipe'){const edge=c.clientWidth*t;ctx.fillStyle='#f55b28';ctx.fillRect(edge,0,2,c.clientHeight);ctx.beginPath();ctx.rect(0,0,edge,c.clientHeight);ctx.clip();layer(old)}
   if(m==='Changes'){ctx.globalCompositeOperation='difference';layer(old)}
   if(mask)layer(mask)
   ctx.restore()
  }
  if(!hide){
   for(const i of issues){
    if(i.view!==view.id||i.capture?.url!==capture?.url||!(i.run===run.id||i.id===current))continue
    const marks=drag?.item===i?drag.preview:i.marks
    for(const mark of marks){
     const side=key==='photo'?'photo':'model'
     if(mark.side!==side&&(capture||marks.some(m=>m.side===side)))continue
     ctx.globalAlpha=mark.side===side?1:.55
     if(i.id!==current&&current)ctx.globalAlpha*=.55
     paint(ctx,mark,r,i.id,i.category==='Preserve'||i.status==='Accepted'?'#00775a':'#eb4017')
     ctx.globalAlpha=1
    }
   }
  }
  if(target)paint(ctx,{tool:'Pin',points:[target.at]},r,0,'#1973b0')
  if(drag?.mark&&drag.c===c)paint(ctx,drag.mark,r,current||issues.length+1,'#e64c21')
 }
}
function point(e,c){
 const b=c.getBoundingClientRect(),[x,y,w,h]=rect(c)
 return [(e.clientX-b.left-x)/w,(e.clientY-b.top-y)/h]
}
function magnify(next,p=[mx,my]){
 const z=clamp(next,1,24),shift=a=>clamp(a,.5/z,1-.5/z)
 mx=shift(p[0]+(mx-p[0])*zoom/z);my=shift(p[1]+(my-p[1])*zoom/z);zoom=z;draw()
}
$('minus').onclick=()=>magnify(zoom/1.5);$('plus').onclick=()=>magnify(zoom*1.5);$('zoom').onclick=()=>magnify(1)
for(const c of [$('photo'),$('old'),$('model')]){
 new ResizeObserver(draw).observe(c)
 // Wheel tilt can arrive as horizontal scroll or as browser back/forward buttons.
 function panX(px){
  const width=rect(c)[2]
  if(!width||zoom<=1)return
  mx=clamp(mx+px/width,.5/zoom,1-.5/zoom)
  draw()
 }
 c.addEventListener('wheel',e=>{
  e.preventDefault()
  if(drag)return
  const unit=e.deltaMode===1?32:e.deltaMode===2?c.clientWidth*.8:1
  if(e.shiftKey||Math.abs(e.deltaX)>Math.abs(e.deltaY)){
   const dx=e.deltaX||e.deltaY
   panX(clamp(dx*unit,-c.clientWidth*.75,c.clientWidth*.75))
  }else if(e.deltaY){
   magnify(zoom*Math.exp(-e.deltaY*unit*.002),point(e,c))
  }
 },{passive:false})
 const side=e=>zoom>1&&(e.button===3||e.button===4)
 for(const type of ['mousedown','mouseup','auxclick'])c.addEventListener(type,e=>{
  if(!side(e))return
  e.preventDefault()
  if(type==='mousedown'&&!drag)panX((e.button===3?-1:1)*c.clientWidth*.2)
 })
 function movable(p){
  if(hide||link||space||tool==='Pan'||c.id==='old')return
  if(c.id==='model'){
   const [,,w,h]=rect(c)
   for(const item of issues.slice().reverse()){
    if(item.view!==view.id||item.run!==run.id||item.capture?.url!==capture?.url)continue
    const own=item.marks.filter(m=>m.side==='model')
    const source=(own.length||capture?own:item.marks).findLast(m=>onOutline(m,p,w,h))
    if(source)return {item,source}
   }
   return
  }
  const i=selected()
  if(!i)return
  const photos=i.marks.filter(m=>m.side==='photo')
  const source=(photos.length||capture?photos:i.marks).findLast(m=>{
   const [x,y,w,h]=bounds({points:m.points},.018/zoom)
   return p[0]>=x&&p[0]<=x+w&&p[1]>=y&&p[1]<=y+h
  })
  if(source)return {item:i,source}
 }
 c.onpointerdown=e=>{
  if(drag||side(e))return
  const p=point(e,c),pan=space||tool==='Pan'||e.button!==0||c.id==='old'
  if(!pan&&p.some(q=>q<0||q>1))return
  c.setPointerCapture(e.pointerId)
  const hit=!pan&&movable(p)
  if(hit){
   const {item,source}=hit
   if(current!==item.id){current=item.id;editor();list();draw()}
   drag={c,item,source,start:p,preview:item.marks,x:e.clientX,y:e.clientY}
   return
  }
  drag={c,x:e.clientX,y:e.clientY,mx,my,mark:pan?null:{tool,side:c.id,points:[p]}}
 }
 c.onpointermove=e=>{
  if(!drag){c.style.cursor=space||tool==='Pan'||c.id==='old'?'grab':movable(point(e,c))?'move':'crosshair';return}
  if(drag.c!==c)return
  if(drag.item){
   const [a,b]=point(e,c),{item,start,source}=drag
   drag.preview=shiftMark(item.marks,source,a-start[0],b-start[1],capture,c.id)
   draw();return
  }
  const {mark,x,y}=drag
  if(!mark){
   const [,,w,h]=rect(c);mx=clamp(drag.mx-(e.clientX-x)/w,.5/zoom,1-.5/zoom);my=clamp(drag.my-(e.clientY-y)/h,.5/zoom,1-.5/zoom)
  }else{
   const p=point(e,c).map(a=>clamp(a))
   if(mark.tool==='Draw')mark.points.push(p)
   else if(mark.tool!=='Pin')mark.points[1]=p
  }
  draw()
 }
 c.onpointercancel=()=>{drag=null;draw()}
 c.onpointerup=e=>{
  if(drag?.c!==c)return
  const {mark,x,y,item}=drag
  if(item){
   if(Math.hypot(e.clientX-x,e.clientY-y)>=3){
    c.onpointermove(e)
    const moved=drag.preview.find(m=>m.side==='model'&&!item.marks.includes(m))
    record();item.marks=drag.preview
    if(c.id==='model')locate(item,moved)
    editor();save()
   }
   drag=null;draw();return
  }
  drag=null
  if(!mark)return
  if(Math.hypot(e.clientX-x,e.clientY-y)<4||mark.points.length===1){
   const p=mark.points[0]
   for(const i of issues.slice().reverse())if(!link&&i.view===view.id&&i.run===run.id&&i.capture?.url===capture?.url&&i.marks.some(m=>{
    const [a,b,w,h]=bounds(m,.013/zoom)
    return p[0]>=a&&p[0]<=a+w&&p[1]>=b&&p[1]<=b+h
   })){current=i.id;editor();list();draw();return}
   mark.tool='Pin'
  }
  add(mark)
 }
 c.oncontextmenu=e=>e.preventDefault()
}
window.onkeydown=e=>{
 if(document.querySelector('dialog[open]')||e.isComposing)return
 const editing=e.target.isContentEditable||/TEXTAREA|SELECT|INPUT/.test(e.target.tagName)
 const next=e.key.toLowerCase()==='n'&&!editing&&!e.metaKey&&!e.ctrlKey&&!e.altKey
 if(next||((e.metaKey||e.ctrlKey)&&e.key==='Enter')){
  e.preventDefault()
  if(!e.repeat&&!drag){$('new').click();$('new').focus({preventScroll:true})}
  return
 }
 if(editing)return
 if((e.metaKey||e.ctrlKey)&&e.key.toLowerCase()==='z'){e.preventDefault();$(e.shiftKey?'redo':'undo').click()}
 if(e.code==='Space'){e.preventDefault();space=true}
 if(e.key==='Escape'){drag=null;$('new').click()}
 if(/^\d$/.test(e.key)){$('category').selectedIndex=(+e.key+9)%10;$('category').oninput()}
 if(['ArrowLeft','ArrowRight'].includes(e.key)){
  const visible=Array.from($('film').children).filter(b=>!b.hidden)
  const j=(visible.indexOf($('film').children[views.indexOf(view)])+(e.key==='ArrowLeft'?-1:1)+visible.length)%visible.length
  visible[j].click();visible[j].scrollIntoView({block:'nearest',inline:'nearest'})
 }
}
window.onkeyup=e=>{if(e.code==='Space')space=false};window.onblur=()=>space=false
$('orbit').onclick=async()=>{
 $('live').showModal();$('stage').textContent='Loading geometry…';$('snap').disabled=true
 try{
  const lib=await import('./orbit.js')
  orbit=await lib.orbit(run,$('stage'),capture?.cam||run.cameras[view.id],selected()?.run===run.id&&selected()?.spatial?.hit)
  $('snap').disabled=false
  if(!$('live').open)orbit.close()
 }catch(e){$('stage').textContent='3D unavailable. Check WebGL 2 support. '+e.message}
}
$('exit').onclick=()=>$('live').close()
$('home').onclick=()=>orbit?.reset()
$('live').onclose=()=>{orbit?.close();orbit=null}
$('snap').onclick=()=>{const shot=orbit.capture();$('live').close();go(view,shot);toast('Custom camera. The photo is for context only. Choose a thumbnail to return.')}
$('help').onclick=()=>modal('<h2>Review a view</h2><p>Draw on the photo or render. Drag a line or numbered badge on the model to move its mark. A faint copy estimates the match. Drag it on the photo to reposition it independently. To draw a different shape, choose Link another mark and draw on the other image. Paired crops export separately.<br>Click a mark or a list item to inspect it. Press N for a new mark, or ⌘/Ctrl + Enter from a note. Number keys 1–0 choose issue types. Green marks protect good work.<br>Scroll to zoom. Tilt the wheel left/right or Shift + scroll to pan sideways. Space + drag pans freely. Arrows switch views. Click the zoom percentage to reset.</p><p>Select an issue, then change model for a three-way review. Changes shows raw pixel differences, including lighting.<br>3D captures use simplified materials. Their adjacent photo is not registered. Surface matches are approximate.</p><p>Drafts save locally. Finish review creates a fresh folder and a prompt for your next chat.</p>')
$('finish').onclick=async()=>{
 modal('<h2>Preparing your review</h2><p id="progress">Resolving geometry…</p>')
 $('close').disabled=true;$('modal').oncancel=e=>e.preventDefault()
 try{
  for(let j=0;j<300&&pending.size;j++)await new Promise(r=>setTimeout(r,100))
  if(pending.size)throw Error('Geometry still processing. Retry in a moment.')
  await flush();if(failed)throw Error('Could not save the draft')
  const result=await deliver(issues,run,views,runs,post,(i,n)=>$('progress').textContent='Exporting issue '+i+' of '+n)
  $('content').innerHTML='<h2>Review ready</h2><p>'+esc(result.path)+'</p><textarea id="prompt" readonly rows="5">'+esc(result.prompt)+'</textarea><button id="copy" class="primary">Copy revision prompt</button>'
  $('copy').onclick=async()=>{try{await navigator.clipboard.writeText(result.prompt);$('copy').textContent='Copied ✓'}catch{$('prompt').select()}}
 }catch(e){$('content').textContent=e.message}
 finally{$('close').disabled=false;$('modal').oncancel=null}
}
for(const i of issues){
 const reply=runs.find(r=>r.id===info.target&&r.responses?.[i.uid])
 if(reply&&reply.id!==i.lastResponse){
  if(i.status!=='Accepted'&&i.category!=='Preserve'){i.status='Ready for review';i.response=reply.responses[i.uid]}
  i.lastResponse=reply.id;save()
 }
}
$('clear').onclick=()=>{
 if(!issues.length)return toast('The current draft is empty.')
 modal('<h2>Start a new round?</h2><p>The current draft will be exported first. Previous review folders stay intact.</p><button class="primary" id="archive">Export & start fresh</button>')
 $('archive').onclick=async()=>{
  $('modal').close()
  await $('finish').onclick()
  if(!$('prompt'))return
  record();issues=[];current=null;go(view);save()
 }
}
// Compare the rendered images, including unmarked views that may have regressed.
const scope=$('scope')
let filterRun=0
function resetScope(){
 filterRun++
 scope.value='all'
 for(const b of $('film').children)b.hidden=false
}
if(workspaceKey&&scope){
 $('coverage').textContent=scopeName(info.coverage)
 scope.options[0].textContent='All views ('+views.length+')'
 scope.disabled=runs.length<2
 scope.title=scope.disabled?'No matching comparison renders':'Changed views compare against Before and include lighting differences'
 scope.onchange=async()=>{
  if(scope.value==='all')return resetScope()
  const ticket=++filterRun,baseline=previous
  const opt=scope.options[1]
  const changed=[]
  const c=document.createElement('canvas'),w=c.width=240,h=c.height=180
  const ctx=c.getContext('2d',{willReadFrequently:true})
  const pixels=im=>{ctx.clearRect(0,0,w,h);ctx.drawImage(im,0,0,w,h);return ctx.getImageData(0,0,w,h).data}
  try{
   for(const v of views){
    opt.textContent='Checking '+(changed.length+1)+' / '+views.length
    const pair=await Promise.all([run,baseline].map(r=>load(r.images[v.id])))
    if(ticket!==filterRun)return
    const [a,b]=pair.map(pixels)
    let count=0
    for(let i=0;i<a.length;i+=4)
     if(Math.max(...[0,1,2].map(k=>Math.abs(a[i+k]-b[i+k])))>24)count++
    changed.push(count>w*h*.001)
   }
   if(!changed.some(Boolean)){resetScope();toast('No visible differences above threshold');return}
   Array.from($('film').children).forEach((b,i)=>b.hidden=!changed[i])
   if(!changed[views.indexOf(view)])go(views[changed.indexOf(true)])
   opt.textContent='Changed views ('+changed.filter(Boolean).length+')'
  }catch(e){if(ticket===filterRun){resetScope();toast('Comparison failed. Showing all views.')}}
  finally{if(scope.value==='all')opt.textContent='Changed views'}
 }
}
buttons();go(view)
if(workspaceKey){
 updateLibrary().catch(e=>toast(e.message))
 setInterval(()=>updateLibrary().catch(()=>{}),4000)
}
for(const i of issues)if(!i.spatial)locate(i)



function scopeName(x){
 return ({complete:'Complete model',detail:'Detail study'})[x]||'Coverage unverified'
}
function label(r){
 return r.title+' / '+r.name+' · '+scopeName(r.coverage)+(r.parent?' · revision of '+r.parent:' · original')+' · '+new Date(r.created).toLocaleDateString()
}
async function updateLibrary(){
 const next=await (await fetch('/catalog')).json()
 if(JSON.stringify(next)===JSON.stringify(catalog))return
 if(catalog.length&&next.some(r=>r.ready&&!catalog.some(v=>v.ready&&v.key===r.key)))toast('New model available in Review target')
 catalog=next
 const library=$('library')
 populateModels(library,next,workspaceKey)
 library.title=library.selectedOptions[0]?.textContent||'Review target'
}
function populateModels(select,rows,key){
 const groups=new Map()
 // The catalogue is chronological. Reverse a copy so both selectors show newest first.
 for(const r of rows.slice().reverse()){
  if(!groups.has(r.project)){
   const group=document.createElement('optgroup')
   group.label=r.title
   groups.set(r.project,group)
  }
  const option=new Option((r.ready?'':'Building · ')+label(r),r.key)
  option.disabled=!r.ready
  option.title=r.key+' · '+new Date(r.created).toLocaleString()
  groups.get(r.project).append(option)
 }
 select.replaceChildren(...Array.from(groups.values()).sort((a,b)=>a.label.localeCompare(b.label)))
 select.value=key
}
$('donate').onclick=async()=>{
 const i=selected();if(!i)return
 await updateLibrary()
 modal('<h2>Borrow from another model</h2><div class="row"><select id="donorModel"></select><select id="donorView"></select><select id="kind"><option>Geometry and finish</option><option>Geometry only</option><option>Material only</option><option>Style reference</option></select></div><p>Drag a box around the source. Issue '+i.id+' is the destination. The next agent will apply the transfer to a new copy.</p><canvas id="sourceCanvas"></canvas><div class="row"><button id="attach" class="primary" disabled>Attach source</button><button id="detach">Remove source</button><span id="sourceStatus"></span></div>')
 const select=$('donorModel'),v=$('donorView'),c=$('sourceCanvas'),ctx=c.getContext('2d')
 const ready=catalog.filter(r=>r.ready)
 const alternatives=ready.filter(r=>r.key!==workspaceKey)
 const preferred=alternatives.filter(r=>r.project===info.id).at(-1) || alternatives.at(-1)
 populateModels(select,ready,i.donor?.key||preferred?.key||workspaceKey)
 $('kind').value=i.donor?.mode||'Geometry and finish'
 let source,img,box,start,request=0,rect
 function drawSource(){
  const s=Math.min(c.width/img.width,c.height/img.height),w=img.width*s,h=img.height*s
  rect=[(c.width-w)/2,(c.height-h)/2,w,h]
  ctx.clearRect(0,0,c.width,c.height);ctx.drawImage(img,...rect)
  if(box)paint(ctx,box,rect,i.id,'#e23816',2)
 }
 async function fetchSource(change){
  const seq=++request
  $('attach').disabled=true;img=null;box=null;start=null;ctx.clearRect(0,0,c.width,c.height)
  $('sourceStatus').textContent='Loading…'
  try{
   if(change){
    const data=await (await fetch('/project?key='+encodeURIComponent(select.value))).json()
    if(seq!==request)return
    source=data.info;v.replaceChildren(...source.views.map(a=>new Option(a.title,a.id)))
    const wanted=i.donor?.key===select.value?i.donor.view:i.view
    if(source.views.some(a=>a.id===wanted))v.value=wanted
   }
   const r=source.revisions.find(a=>a.id===source.target)
   const image=await load(r.images[v.value])
   if(seq!==request)return
   img=image;c.width=c.clientWidth*2;c.height=c.clientHeight*2
   if(i.donor?.key===select.value&&i.donor.view===v.value)box=i.donor.box
   drawSource();$('sourceStatus').textContent='';$('attach').disabled=!box
  }catch(e){$('sourceStatus').textContent=e.message}
 }
 const pos=e=>[clamp((e.offsetX*2-rect[0])/rect[2]),clamp((e.offsetY*2-rect[1])/rect[3])]
 c.onpointerdown=e=>{if(img){c.setPointerCapture(e.pointerId);start=pos(e);$('attach').disabled=true}}
 c.onpointermove=e=>{if(start){box={tool:'Box',side:'model',points:[start,pos(e)]};drawSource()}}
 c.onpointerup=e=>{if(!start)return;c.onpointermove(e);start=null;$('attach').disabled=bounds(box,0).slice(2).some(x=>x<.001)}
 $('attach').onclick=()=>{
  const r=source.revisions.find(a=>a.id===source.target)
  record();i.donor={key:source.key,model:r.model,hash:r.hash,view:v.value,camera:r.cameras[v.value],mode:$('kind').value,box,image:r.images[v.value]}
  save();editor();$('modal').close()
 }
 $('detach').disabled=!i.donor
 $('detach').onclick=()=>{record();delete i.donor;save();editor();$('modal').close()}
 select.onchange=()=>fetchSource(true);v.onchange=()=>fetchSource(false)
 await fetchSource(true)
}

// Photos are evidence only. Keep them independent of geometry transfers and paired crops.
$('references').onclick=async()=>{
 const item=selected()
 if(!item)return
 await updateLibrary()
 modal(`<div class="refs"><h2>Reference photos · Issue ${esc(item.id)}</h2>
 <p>Use photos as visual evidence. To reuse geometry or materials, use Borrow instead.</p>
 <div id="attached"></div>
 <label>From this computer <input id="uploads" type="file" accept="image/jpeg,image/png,image/webp" multiple></label>
 <p>Local copies up to 3200 px. Include the date and source in the note if known.</p>
 <label>Photos from another version <select id="refVersion"></select></label>
 <div id="gallery"></div><p id="refStatus" role="status"></p>
 <button class="primary" id="refsDone">Done</button></div>`)
 const picker=$('refVersion'),gallery=$('gallery'),status=$('refStatus'),panel=$('attached')
 const ready=catalog.filter(r=>r.ready)
 const preferred=ready.filter(r=>r.project===info.id&&r.key!==workspaceKey).at(-1)
 populateModels(picker,ready,preferred?.key||workspaceKey)
 const list=()=>item.references||[]
 const commit=refs=>{
  record();item.references=refs;save();editor()
 }
 const url=r=>r.data||r.image
 function preview(r){
  const a=document.createElement('a'),im=new Image()
  im.src=url(r);im.alt=r.name;im.loading='lazy'
  a.append(im);a.title='Open full photo'
  a.target='_blank';a.rel='noopener';a.href=url(r)
  if(r.data)a.onclick=e=>{
   e.preventDefault()
   const w=window.open('','_blank')
   if(w){w.opener=null;w.document.body.append(im.cloneNode())}
  }
  return a
 }
 function refreshRefs(){
  panel.replaceChildren()
  for(const [n,r] of list().entries()){
   const row=document.createElement('div')
   row.className='refRow'
   row.innerHTML='<label>'+esc(r.name)+'<textarea rows="2" placeholder="Date, source, detail to match or ignore"></textarea></label><button>Remove</button>'
   row.prepend(preview(r))
   const field=row.querySelector('textarea')
   field.value=r.note||''
   field.oninput=()=>commit(list().map((x,j)=>j===n?{...x,note:field.value}:x))
   row.querySelector('button').onclick=()=>{commit(list().filter((_,j)=>j!==n));refreshRefs()}
   panel.append(row)
  }
  for(const b of gallery.querySelectorAll('button')){
   b.disabled=list().some(r=>r.image===b.dataset.image)
   b.textContent=b.disabled?'Attached':'＋ Attach'
  }
 }
 function attach(r){
  if(list().some(x=>url(x)===url(r)))return
  if(r.data&&issues.flatMap(i=>i.references||[]).reduce((sum,x)=>sum+(x.data?.length||0),r.data.length)>48e6)
   throw Error('Photo copies exceed the draft limit. Use smaller images or a separate round.')
  commit([...list(),r]);refreshRefs()
  status.textContent='Attached '+r.name
 }
 let seq=0
 async function browse(){
  const ticket=++seq,key=picker.value
  gallery.replaceChildren();status.textContent='Loading photos…'
  try{
   const data=await (await fetch('/project?key='+encodeURIComponent(key))).json()
   if(ticket!==seq)return
   if(!data.info)throw Error(data.error)
   for(const v of data.info.views){
    const card=document.createElement('div')
    const r={key,view:v.id,name:key+' · '+v.title,image:v.full,credit:v.credit}
    const b=document.createElement('button')
    b.dataset.image=r.image;b.onclick=()=>attach(r)
    const caption=document.createElement('span')
    caption.textContent=v.title
    card.append(preview(r),caption,b);gallery.append(card)
   }
   status.textContent='Click a thumbnail to inspect the full photo.'
   refreshRefs()
  }catch(e){status.textContent=e.message}
 }
 picker.onchange=browse
 $('refsDone').onclick=()=>$('modal').close()
 $('uploads').onchange=async e=>{
  const input=e.target,files=[...input.files]
  input.disabled=true;$('refsDone').disabled=true;$('close').disabled=true
  $('modal').oncancel=e=>e.preventDefault()
  try{
   for(const file of files){
    if(!['image/jpeg','image/png','image/webp'].includes(file.type))throw Error('Choose JPEG, PNG or WebP.')
    const src=URL.createObjectURL(file)
    try{
     const im=await load(src),scale=Math.min(1,3200/Math.max(im.width,im.height))
     const c=document.createElement('canvas')
     c.width=Math.max(1,Math.round(im.width*scale));c.height=Math.max(1,Math.round(im.height*scale))
     const ctx=c.getContext('2d');ctx.fillStyle='#fff';ctx.fillRect(0,0,c.width,c.height);ctx.drawImage(im,0,0,c.width,c.height)
     attach({name:file.name,data:c.toDataURL('image/jpeg',.94)})
    }finally{URL.revokeObjectURL(src)}
   }
  }catch(err){status.textContent=err.message}
  finally{input.value='';input.disabled=false;$('refsDone').disabled=false;$('close').disabled=false;$('modal').oncancel=null}
 }
 refreshRefs()
 // Populate media routes for attachments from other versions after a restart.
 for(const key of new Set(list().map(r=>r.key).filter(Boolean)))if(key!==picker.value)
  await fetch('/project?key='+encodeURIComponent(key))
 await browse()
}
