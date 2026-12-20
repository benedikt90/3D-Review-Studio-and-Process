import fs from 'node:fs'
import {createHash} from 'node:crypto'
const read=f=>JSON.parse(fs.readFileSync(f))
const multiply=(a,b)=>a.map(row=>row.map((_,i)=>row.reduce((v,x,j)=>v+x*b[j][i],0)))
export function project(extra,source){
 const p=source
 if(extra)p.runs.push(extra)
 for(const key of [p.id,...p.plates.map(v=>v.id),...p.runs.map(v=>v.id)])if(!/^[\w-]+$/.test(key))throw Error('Invalid ID')
 const media=new Map()
 const asset=f=>{if(!fs.statSync(f).isFile())throw Error(f);const key='/media/'+createHash("sha256").update(f).digest("hex");media.set(key,f);return key}
 for(const list of [p.runs,p.plates])if(new Set(list.map(r=>r.id)).size!==list.length)throw Error("Duplicate revision or view")
 const views=p.plates.map(v=>({...v,source:v.photo,photo:asset(v.photo),full:asset(v.full||v.photo)}))
 const revisions=p.runs.map(r=>{
  const transform=r.transform
  const cameras=Object.fromEntries(views.map(v=>[v.id,{...v.camera,M:transform?multiply(transform,v.camera.M):v.camera.M}]))
  const out={hash:r.hash,id:r.id,name:r.name,model:r.model,cameras,images:{},masks:{},gaps:{}}
  for(const v of views){
   out.images[v.id]=asset(r.prefix+'-'+v.id+'.png')
   if(r.mask)out.masks[v.id]=asset(r.mask.replace('{id}',v.id))
   if(r.detached)out.gaps[v.id]=asset(r.detached.replace('{id}',v.id))
  }
  if(r.responses)out.responses=read(r.responses)
  if(r.audit){
   out.hash=read(r.audit+'/audit.json').sha256
   if(createHash('sha256').update(fs.readFileSync(r.model)).digest('hex')!==out.hash)throw Error('Audit does not match '+r.model)
   out.lookup=read(r.audit+'/lookup.json')
   out.mesh=asset(r.audit+'/scan.bin')
  }
  return out
 })
 return {media,info:{id:p.id,title:p.title,views,revisions}}
}
