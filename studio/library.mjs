import fs from 'node:fs'
import {envelope,checkExtent} from './coverage.mjs'
import {isDeepStrictEqual} from 'node:util'
import path from 'node:path'
import {createHash,randomUUID} from 'node:crypto'
import {project} from './project.mjs'
export const root=process.env.STUDIO_MODELS||'models'
const read=f=>JSON.parse(fs.readFileSync(f))
const hash=f=>createHash('sha256').update(fs.readFileSync(f)).digest('hex')
const valid=x=>{if(typeof x!=='string'||!/^\w[\w-]*$/.test(x))throw Error('Use a simple project or version ID');return x}
const dir=(p,id)=>path.join(root,valid(p),valid(id))
function publishFile(file,data){
 const temp=file+'.'+randomUUID()
 fs.writeFileSync(temp,JSON.stringify(data,null,2))
 try{fs.linkSync(temp,file)}finally{fs.unlinkSync(temp)}
}
function check(m){
 if(!fs.statSync(m.model).size||hash(m.model)!==m.hash)throw Error('Source changed: '+m.model)
 project(null,{id:m.project,title:m.title,plates:m.plates,runs:[m]})
}
function coverage(m){return m.coverage||'unverified'}
export function catalogue(){
 const all=[]
 if(!fs.existsSync(root))return all
 for(const p of fs.readdirSync(root))if(/^\w[\w-]*$/.test(p))
 for(const id of fs.readdirSync(path.join(root,p)))if(/^\w[\w-]*$/.test(id)){
  const d=dir(p,id),ready=fs.existsSync(d+'/metadata.json')
  if(!ready&&!fs.existsSync(d+'/work.json'))continue
  let entry
  try{entry=read(d+(ready?'/metadata.json':'/work.json'))}
  catch(e){if(!ready)continue;throw e}
  const {title,name,parent,created,kind}=entry
  all.push({project:p,id,title,name,parent,created,kind,coverage:coverage(entry),ready,key:p+'/'+id})
 }
 return all.sort((a,b)=>a.created.localeCompare(b.created)||a.key.localeCompare(b.key))
}
export function metadata(key){
 const [p,id]=key.split('/')
 return read(dir(p,id)+'/metadata.json')
}
export function openProject(key){
 const m=metadata(key)
 const siblings=catalogue().filter(r=>r.ready&&r.project===m.project).map(r=>metadata(r.key))
 const runs=siblings.filter(r=>m.id===r.id||m.plates.every(v=>r.plates.some(w=>w.id===v.id&&w.photo===v.photo&&isDeepStrictEqual(w.camera,v.camera))))
 // Historical reports rendered the earlier scene again with the new camera set.
 const before=siblings.find(r=>r.id===m.beforeId)
 if(before&&m.beforePrefix&&!runs.some(r=>r.id===before.id))
  runs.unshift({...before,prefix:m.beforePrefix,mask:null,detached:null})
 const {info,media}=project(null,{id:m.project,title:m.title,plates:m.plates,runs})
 info.sources=(m.sources||[]).map(({photo,...item})=>{
  const url='/media/'+createHash('sha256').update(photo).digest('hex')
  media.set(url,photo)
  return {...item,full:url}
 })
 info.coverage=coverage(m);info.key=key;info.target=m.id;info.parent=m.parent
 return {info,media,m}
}
// Preserve review evidence independently of editable issue markers and calibrated cameras.
export function collectSources(m,d){
 const sources=[],seen=new Set()
 for(let r=m;r;r=r.parent?metadata(r.project+'/'+r.parent):null){
  for(const item of r.sources||[]) add(item,item.photo)
  if(r.sourcesArchived)break
  if(!r.review||!fs.existsSync(r.review+'/issues.json'))continue
  for(const issue of read(r.review+'/issues.json')){
   for(const [i,ref] of (issue.references||[]).entries()){
    if(!/^\d+$/.test(issue.id))throw Error('Invalid issue number')
    const base=path.join(r.review,'issues',issue.id,'extra-reference-'+(i+1))
    let photo=['.jpg','.jpeg','.png','.webp'].map(e=>base+e).find(f=>fs.existsSync(f))
    if(!photo&&ref.key){
     const view=metadata(ref.key).plates.find(v=>v.id===ref.view)
     photo=view?.full||view?.photo
     ref.credit=view?.credit
    }
    if(!photo&&ref.data?.startsWith('data:image/jpeg;base64,')){
     const bytes=Buffer.from(ref.data.split(',')[1],'base64')
     if(bytes.readUInt16BE(0)!==0xffd8)throw Error('Invalid JPEG')
     photo=path.join(d,'sources',createHash('sha256').update(bytes).digest('hex')+'.jpg')
     fs.mkdirSync(path.dirname(photo),{recursive:true})
     if(!fs.existsSync(photo))fs.writeFileSync(photo,bytes,{flag:'wx'})
    }
    if(!photo)throw Error('Materialise missing references with node studio/reference-photos.mjs '+JSON.stringify(r.review))
    add({review:r.review,issue:issue.id,index:i+1,name:ref.name,note:ref.note,credit:ref.credit,key:ref.key,view:ref.view},photo)
   }
  }
 }
 function add(item,file){
  const id=JSON.stringify([item.review,item.issue,item.index])
  if(seen.has(id))return
  seen.add(id)
  const digest=hash(file),photo=path.join(d,'sources',digest+path.extname(file))
  fs.mkdirSync(path.dirname(photo),{recursive:true})
  if(!fs.existsSync(photo))fs.copyFileSync(file,photo,fs.constants.COPYFILE_EXCL)
  if(hash(photo)!==digest)throw Error('Reference changed '+photo)
  sources.push({...item,photo,digest})
 }
 return sources
}
export function begin(p,title,name,parent=null,review=null){
 const id='v'+new Date().toISOString().replace(/\D/g,'').slice(0,14)+'-'+randomUUID().slice(0,8)
 const d=dir(p,id),src=parent?metadata(p+'/'+parent):null
 if(src&&hash(src.model)!==src.hash)throw Error('Parent hash mismatch')
 fs.mkdirSync(path.dirname(d),{recursive:true});fs.mkdirSync(d)
 const m={project:p,id,title:src?.title||title,name:name||id,created:new Date().toISOString(),kind:src?'revision':'original',parent,parentHash:src?.hash,review,model:d+'/scene.blend',prefix:d+'/frames/model',plates:src?.plates||[],transform:src?.transform}
 m.sources=collectSources(m,d)
 m.sourcesArchived=true
 m.coverage=src?coverage(src):'unverified'
 if(src)fs.copyFileSync(src.model,m.model,fs.constants.COPYFILE_EXCL|fs.constants.COPYFILE_FICLONE)
 fs.mkdirSync(d+'/frames');publishFile(d+'/work.json',m)
 return d
}
export function publish(d){
 const m=read(d+'/work.json')
 if(path.resolve(d)!==path.resolve(dir(m.project,m.id))||path.resolve(m.model)!==path.resolve(d,'scene.blend'))throw Error('Wrong workspace')
 if(fs.existsSync(d+'/metadata.json'))throw Error('Already published')
 if(fs.lstatSync(m.model).isSymbolicLink())throw Error('Scene must be a real copy')
 if(!m.plates.length||!m.title||!m.name)throw Error('Missing photos, title or name')
 if(!['complete','detail','unverified'].includes(coverage(m)))throw Error('Unknown coverage')
 if(m.parent){
  const parent=metadata(m.project+'/'+m.parent)
  if(hash(parent.model)!==m.parentHash)throw Error('Parent changed')
  if(coverage(parent)==='complete'&&m.coverage!=='complete')throw Error('Create a separate detail study instead of reducing a complete model')
  for(const v of parent.plates){
   const w=m.plates.find(x=>x.id===v.id)
   if(!w||w.photo!==v.photo||!isDeepStrictEqual(w.camera,v.camera)||w.aspect!==v.aspect||w.pad!==v.pad)
    throw Error('Keep inherited view '+v.id+' intact. Add new cameras separately.')
  }
  if(coverage(parent)==='complete'&&parent.audit){
   if(!m.audit)throw Error('A complete revision needs an evaluated mesh audit')
   m.bounds=envelope(m.audit)
   checkExtent(envelope(parent.audit),m.bounds)
  }
  if(!isDeepStrictEqual(m.transform,parent.transform))throw Error('Keep the inherited camera transform')
  const folder=fs.realpathSync(d)+path.sep
  for(const v of m.plates){
   valid(v.id)
   const file=m.prefix+'-'+v.id+'.png'
   if(!fs.existsSync(file)||!fs.realpathSync(file).startsWith(folder)||!fs.statSync(file).size||!fs.lstatSync(file).isFile())
    throw Error('Render '+v.id+' in the new revision folder')
  }
  if(m.beforePrefix){
   if(m.beforeId!==parent.id)throw Error('Incorrect comparison parent')
   for(const v of m.plates)if(!fs.statSync(m.beforePrefix+'-'+v.id+'.png').size)throw Error('Missing comparison '+v.id)
  }
 }
 if(m.parent){
  const expected=collectSources({project:m.project,parent:m.parent,review:m.review},d)
  if(expected.length){
   m.sources=expected
   m.sourcesArchived=true
  }
 }
 if(m.sourcesArchived){
  for(const item of m.sources){
   if(hash(item.photo)!==item.digest)throw Error('Reference changed '+item.photo)
  }
 }
 m.hash=hash(m.model);m.published=new Date().toISOString()
 for(const v of m.plates){
  if(!v.camera?.M||!v.aspect||!v.photo)throw Error('Incomplete plate '+v.id)
  v.pad??=1;v.credit??='';v.note??=''
 }
 check(m);publishFile(d+'/metadata.json',m)
 return m.project+'/'+m.id
}
