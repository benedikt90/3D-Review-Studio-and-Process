export const clamp=(x,a=0,b=1)=>Math.min(b,Math.max(a,x))
export const load=async url=>{const im=new Image();im.src=url;await im.decode();return im}
export function bounds(mark,pad=.005){
 let pts=mark.points
 if(mark.tool==='Arrow')pts=[pts.at(-1)]
 const [a,b]=[0,1].map(i=>pts.map(p=>p[i]))
 const x=clamp(Math.min(...a)-pad),y=clamp(Math.min(...b)-pad)
 return [x,y,clamp(Math.max(...a)+pad)-x,clamp(Math.max(...b)+pad)-y]
}
export function frame(marks){
 const pts=marks.flatMap(m=>m.points)
 const [a,b,w,h]=bounds({points:pts},.008),W=clamp(w*1.5,.12,1),H=clamp(h*1.5,.14,1)
 return [clamp(a+(w-W)/2,0,1-W),clamp(b+(h-H)/2,0,1-H),W,H]
}
export function paint(ctx,mark,rect,id,color,scale=1){
 const [x,y,w,h]=rect,p=mark.points.map(([a,b])=>[x+a*w,y+b*h])
 const [a,b]=p[0],[u,v]=p.at(-1),k=scale
 ctx.save();ctx.strokeStyle=color;ctx.fillStyle=color;ctx.lineWidth=2.6*k;ctx.lineCap='round';ctx.lineJoin='round'
 ctx.shadowBlur=2*k;ctx.shadowColor='#fff'
 ctx.beginPath()
 if(mark.tool==='Circle')ctx.ellipse((a+u)/2,(b+v)/2,Math.abs(u-a)/2,Math.abs(v-b)/2,0,0,Math.PI*2)
 if(mark.tool==='Box')ctx.rect(a,b,u-a,v-b)
 if(mark.tool==='Draw'){ctx.moveTo(a,b);for(const q of p)ctx.lineTo(...q)}
 if(mark.tool==='Arrow'){
  ctx.moveTo(a,b);ctx.lineTo(u,v)
  for(const s of [-.45,.45]){let t=Math.atan2(v-b,u-a)+s;ctx.moveTo(u,v);ctx.lineTo(u-15*k*Math.cos(t),v-15*k*Math.sin(t))}
 }
 if(mark.tool==='Pin'){ctx.moveTo(a,b);ctx.lineTo(a,b-17*k)}
 ctx.stroke()
 const X=mark.tool==='Circle'?(u+a)/2:a,Y=mark.tool==='Pin'?b-22*k:mark.tool==='Circle'?Math.min(b,v):b
 ctx.beginPath();ctx.arc(X,Y,11*k,0,Math.PI*2);ctx.fill();ctx.fillStyle='white';ctx.shadowBlur=0
 ctx.font='bold '+11*k+'px sans-serif';ctx.textAlign='center';ctx.textBaseline='middle';ctx.fillText(+id,X,Y)
 ctx.restore()
}
export function drawImage(ctx,img,[x,y,w,h],pad=1){
 ctx.drawImage(img,x+w*(1-1/pad)/2,y+h*(1-1/pad)/2,w/pad,h/pad)
}
export async function deliver(issues,run,views,runs,post,progress){
 const batch=structuredClone(issues)
 for(const i of batch){
  const v=views.find(v=>v.id===i.view)
  i.credit=v.credit.replace(/<[^>]*>/g,'').replaceAll('&nbsp;',' ')+' '+[...v.credit.matchAll(/href="([^"]+)"/g)].map(m=>m[1]).join(' ')
  i.camera=i.capture?.cam||runs.find(r=>r.id===i.run).cameras[i.view];i.source=v.source;i.pad=v.pad;i.model=runs.find(r=>r.id===i.run).model
  i.sourceHash=runs.find(r=>r.id===i.run).hash
  if(i.capture)i.capture={cam:i.capture.cam}
  if(i.donor){
   const {info}=await (await fetch('/project?key='+encodeURIComponent(i.donor.key))).json()
   const src=info.revisions.find(r=>r.id===info.target)
   if(src.hash!==i.donor.hash)throw Error('Donor has changed. Re-select source.')
   i.donor.image=src.images[i.donor.view];i.donor.crop=frame([i.donor.box])
  }
  Object.assign(i,crops(i))
 }
 const {job}=await post('/start',{issues:batch,run:run.id})
 for(const [n,i] of batch.entries()){
  progress(n+1,batch.length)
  const v=views.find(v=>v.id===i.view),r=runs.find(r=>r.id===i.run)
  const photo=await load(v.photo),model=await load(issues[n].capture?.url||r.images[v.id])
  async function image(name,im,region,side,marked=false,overview=false){
   const [x,y,w,h]=region,pad=side==='photo'?v.pad:1
   const s=Math.min(1,(overview?1920:8192)/(im.width*pad*w),8192/(im.height*pad*h),Math.sqrt(31000000/(im.width*im.height*pad*pad*w*h)))
   const c=document.createElement('canvas');c.width=Math.max(1,Math.round(im.width*pad*w*s));c.height=Math.max(1,Math.round(im.height*pad*h*s))
   const ctx=c.getContext('2d'),rect=[-x*c.width/w,-y*c.height/h,c.width/w,c.height/h]
   ctx.fillStyle='#e0e5df';ctx.fillRect(0,0,c.width,c.height)
   drawImage(ctx,im,rect,pad)
   if(marked)for(const m of name==='donor'?[i.donor.box]:i.marks){
    if(m.side!==side&&(i.capture||i.marks.some(p=>p.side===side)))continue
    paint(ctx,m,rect,i.id,i.category==='Preserve'?'#008060':'#e23816',clamp(c.width/620,.6,4))
   }
   const blob=await new Promise(resolve=>c.toBlob(resolve))
   if(!blob)throw Error('Could not encode '+name)
   await post('/image?job='+job+'&id='+i.id+'&name='+name,blob)
   c.width=1;c.height=1
  }
  if(i.donor){
   const donor=await load(i.donor.image)
   await image('donor-clean',donor,i.donor.crop,'model')
   await image('donor',donor,i.donor.crop,'model',true)
  }
  await image('reference',photo,i.referenceCrop,'photo')
  await image('reference-marked',photo,i.referenceCrop,'photo',true)
  await image('model',model,i.crop,'model')
  await image('annotated',model,i.crop,'model',true)
  await image('context',model,[0,0,1,1],'model',true,true)
  if(i.before&&!i.capture&&i.before!==i.run)await image('previous',await load(runs.find(r=>r.id===i.before).images[v.id]),i.crop,'model')
  if(i.run!==run.id&&!i.capture)await image('candidate',await load(run.images[v.id]),i.crop,'model')
 }
 const result=await post('/finish',{job})
 if(batch.some(i=>i.references?.length)){
  result.prompt='Run node studio/reference-photos.mjs '+JSON.stringify(result.relativePath)+' from the repository root first. Inspect the extra-reference images for each issue and their notes as photographic evidence, separate from any donor instructions. '+result.prompt
 }
 result.prompt+=' Preserve all review photos as sources. Add matched camera views for new angles where possible. Follow studio/REVISION.md for per-photo lighting, verify cast shadows and record uncertainties.'
 return result
}

export function crops({marks,capture}){
 const model=marks.filter(m=>m.side==='model'),photo=marks.filter(m=>m.side==='photo')
 const crop=model.length?frame(model):capture?[0,0,1,1]:frame(photo)
 return {crop,referenceCrop:photo.length?frame(photo):capture?[0,0,1,1]:crop,
  alignment:photo.length&&model.length?'paired':capture?'context only':'estimated'}
}

// Hit test in CSS pixels so the grab area stays constant at every zoom.
export function onOutline(mark,[x,y],w,h){
 const pts=mark.points.map(([a,b])=>[(a-x)*w,(b-y)*h])
 const [[a,b],[u,v]=[a,b]]=pts
 const segment=([x,y],[X,Y])=>{
  const dx=X-x,dy=Y-y,t=clamp(-(x*dx+y*dy)/(dx*dx+dy*dy||1))
  return Math.hypot(x+t*dx,y+t*dy)<=7
 }
 if(mark.tool==='Pin')return Math.hypot(a,b-22)<=13||segment([a,b],[a,b-17])
 if(mark.tool==='Circle'){
  const cx=(a+u)/2,cy=(b+v)/2,rx=Math.abs(a-u)/2,ry=Math.abs(b-v)/2
  if(Math.hypot(cx,Math.min(b,v))<=13)return true
  if(!rx||!ry)return segment([a,b],[u,v])
  const angle=Math.atan2(cy/ry,cx/rx)
  return Math.hypot(cx-rx*Math.cos(angle),cy-ry*Math.sin(angle))<=7
 }
 if(Math.hypot(a,b)<=13)return true
 if(mark.tool==='Box')return segment([a,b],[u,b])||segment([u,b],[u,v])||segment([u,v],[a,v])||segment([a,v],[a,b])
 if(mark.tool==='Arrow'&&Math.hypot(u,v)<=15)return true
 return pts.some((p,i)=>i>0&&segment(pts[i-1],p))
}
export function shiftMark(marks,source,dx,dy,capture,side){
 const [x,y,w,h]=bounds({points:source.points},0)
 dx=clamp(dx,-x,1-x-w);dy=clamp(dy,-y,1-y-h)
 // Materialise both sides before moving the projected copy.
 const paired=marks.slice()
 if(!capture&&(side==='photo'||source.side==='photo')){
  for(const side of ['photo','model'])if(!marks.some(m=>m.side===side))
   paired.push(...marks.map(m=>({...m,side})))
 }
 return paired.map(m=>m.side===side&&m.points===source.points
  ?{...m,points:m.points.map(([a,b])=>[a+dx,b+dy])}:m)
}
