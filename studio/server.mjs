import fs from 'node:fs'
import {exportPhotos} from './reference-photos.mjs'
import http from 'node:http'
import path from 'node:path'
import {fileURLToPath} from 'node:url'
import {randomUUID} from 'node:crypto'
process.chdir(fileURLToPath(new URL('../',import.meta.url)))
import {catalogue,openProject} from './library.mjs'
const media=new Map(),sessions=new Map()

const port=Number(process.env.PORT||4322),host='127.0.0.1:'+port
const token=randomUUID()
function workspace(key){
 if(!sessions.has(key)){
  const {info,media:assets,m}=openProject(key)
  for(const [url,file] of assets)media.set(url,file)
  const base=path.resolve(process.env.STUDIO_OUTPUT||'reviews',info.id)
  const draft=base+'/revision-'+m.id+'/draft.json'
  fs.mkdirSync(path.dirname(draft),{recursive:true})
  if(!fs.existsSync(draft)){
   const legacy=base+'/draft.json'
   const original=fs.existsSync(legacy)?read(legacy).issues.filter(i=>i.run===m.id):[]
   // The exported review belongs to the source. Only restore this target's own legacy marks.
   if(original.length)write(draft,json({version:0,issues:original}))
  }
  sessions.set(key,{info,base,draft})
 }
 return sessions.get(key)
}
const stateOf=f=>fs.existsSync(f)?read(f):{version:0,issues:[]}
const read=f=>JSON.parse(fs.readFileSync(f)),json=x=>JSON.stringify(x,null,2)
const write=(f,data)=>{fs.writeFileSync(f+'.tmp',data);fs.renameSync(f+'.tmp',f)}
const pending=new Map()
const esc=s=>String(s).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;')
function finish(job){
 const {folder,issues,revision,info}=job
 const dst=path.relative(process.cwd(),job.dst)
 let md='# '+info.title+' · '+revision.name+'\n\nModel '+revision.model+'\n\nUse the revision workflow in studio/REVISION.md. Treat annotations as observations. Inspect each original crop and the wider context.\n'
 let html='<meta charset=utf-8><title>Review</title><style>body{font:17px system-ui;margin:4%;background:#f5f4ee;color:#17342f}img{width:32%;vertical-align:top}section{margin-bottom:50px}p{white-space:pre-wrap}</style><h1>'+esc(info.title)+' · '+esc(revision.name)+'</h1>'
 for(const i of issues){
  const prefix='issues/'+i.id+'/'
  for(const f of ['reference','model','annotated','context',...(i.donor?['donor','donor-clean']:[])])if(!fs.existsSync(folder+'/'+prefix+f+'.png'))throw Error('Missing image '+prefix+f)
  if(i.capture)write(folder+'/'+prefix+'capture.jpg',Buffer.from(job.captures[i.id].split(',')[1],'base64'))
  exportPhotos(i,folder)
  write(folder+'/'+prefix+'issue.json',json(i))
  const title='#'+i.id+' · '+i.category+' · '+i.priority+' · '+i.status
  const body=(i.donor?'Transfer '+i.donor.mode+' from '+i.donor.key+' · '+i.donor.model+' · '+i.donor.view+' (see donor.png and issue.json)\n':'')+i.view+' / '+i.run+(i.capture?' (custom 3D camera, photo for context only)':'')+'\n'+i.comment+'\n'+(i.response||'')+'\n'+(i.spatial?.objects||[]).join(', ')
  md+='\n## '+title+'\n\n'+body+'\n\n[Evidence]('+prefix+'issue.json) · [Annotated]('+prefix+'annotated.png)\n'
  for(const ref of i.references||[])md+='\n[Extra reference]('+prefix+ref.file+') · '+ref.name+' · '+(ref.note||'')+'\n'
  html+='<section><h2>'+esc(title)+'</h2><p>'+esc(body)+'</p>'+['reference','model','annotated','context','reference-marked','previous','candidate','donor','donor-clean'].filter(k=>fs.existsSync(folder+'/'+prefix+k+'.png')).map(k=>'<a href="'+prefix+k+'.png"><img title="'+k+'" src="'+prefix+k+'.png"></a>').join(' ')+'<p>'+esc(i.credit)+'</p>'+ (i.references||[]).map(r=>'<a href="'+prefix+r.file+'"><img src="'+prefix+r.file+'"></a><p>'+esc(r.name)+' · '+esc(r.note||'')+'</p>').join('')+'</section>'
 }
 write(folder+'/responses-template.json',json(Object.fromEntries(issues.filter(i=>i.uid).map(i=>[i.uid,'']))))
 write(folder+'/parent.json',json({key:info.key,hash:revision.hash,created:new Date().toISOString()}))
 write(folder+'/issues.json',json(issues))
 write(folder+'/cameras.json',json(info.views.map(({id,source,pad,credit})=>({id,camera:revision.cameras[id],source,pad,credit}))))
 write(folder+'/REVIEW.md',md);write(folder+'/overview.html',html)
 fs.renameSync(folder,dst)
 return {path:dst,relativePath:dst,prompt:'Use skills/reconstruct-building/SKILL.md for the modelling work. Read studio/REVISION.md and '+dst+'/REVIEW.md. Run node studio/model.mjs revise "'+dst+'" to branch from '+info.key+'. Apply all issues and donor instructions only to the new copy. Render, audit and publish the child with node studio/model.mjs publish <folder>. Return the child ID and issue responses.'}
}
const types={'.png':'image/png','.jpg':'image/jpeg','.html':'text/html','.js':'text/javascript','.css':'text/css','.json':'application/json'}
const files=new Map(['index.html','style.css','app.js','space.js','orbit.js','export.js'].map(f=>['/'+f,'studio/web/'+f]))
for(const f of ['build/three.module.js','build/three.core.js','examples/jsm/controls/OrbitControls.js'])files.set('/'+path.basename(f),'studio/node_modules/three/'+f)
const server=http.createServer(async(req,res)=>{
 const send=x=>{res.setHeader('Content-Type','application/json');res.end(JSON.stringify(x))}
 try{
  if(req.headers.host!==host||req.headers['sec-fetch-site']==='cross-site')throw Error('Local access only')
  const u=new URL(req.url,'http://'+host),route=u.pathname
  res.setHeader('Cache-Control','no-store');res.setHeader('X-Frame-Options','DENY')
  if(req.method==='GET'){
   if(route==='/catalog')return send(catalogue())
   if(route==='/project'){
    const key=u.searchParams.get('key')||catalogue().filter(x=>x.ready).at(-1)?.key
    if(!key)return send({error:'No published models yet. Follow README.md to publish your first view, then reload.'})
    const {info,draft}=workspace(key)
    return send({info,state:stateOf(draft),token})
   }
   const f=media.get(route)||files.get(route==='/'?'/index.html':route)
   if(!f||!fs.existsSync(f)){res.writeHead(404);return res.end()}
   res.setHeader('Content-Type',types[path.extname(f)]||'application/octet-stream')
   return fs.createReadStream(f).pipe(res)
  }
  if(req.method!=='POST'||req.headers.origin!=='http://'+host||req.headers['x-studio']!==token)throw Error('Reload this page')
  const chunks=[];let n=0
  for await(const b of req){if((n+=b.length)>100e6)throw Error('Request too large');chunks.push(b)}
  const data=Buffer.concat(chunks)
  if(route==='/image'){
   const {job,id,name}=Object.fromEntries(u.searchParams),j=pending.get(job)
   if(!j||!j.issues.some(i=>i.id===id)||!['reference','reference-marked','model','annotated','context','previous','candidate','donor','donor-clean'].includes(name)||data.readUInt32BE(0)!==0x89504e47)throw Error('Unknown image')
   write(j.folder+'/issues/'+id+'/'+name+'.png',data);return send({})
  }
  const x=JSON.parse(data)
  const {info,base,draft}=workspace(u.searchParams.get('key'))
  if(route==='/save'){
   const state=stateOf(draft)
   if(state.version!==x.version)throw Error('Draft changed elsewhere. Reload before editing.')
   const next={version:state.version+1,issues:x.issues}
   write(draft,json(next));return send({version:next.version})
  }
  if(route==='/start'){
   const revision=info.revisions.find(r=>r.id===x.run)
   if(info.target!==x.run||!revision||!x.issues.length||!x.issues.every(i=>/^\d+$/.test(i.id)))throw Error('Invalid review')
   const key=randomUUID(),folder=base+'/.writing-'+key
   const dst=base+'/revision-'+revision.id+'/review-'+new Date().toISOString().replaceAll(':','-')
   fs.mkdirSync(path.dirname(dst),{recursive:true})
   for(const i of x.issues)fs.mkdirSync(folder+'/issues/'+i.id,{recursive:true})
   const captures=Object.fromEntries(stateOf(draft).issues.filter(i=>i.capture).map(i=>[i.id,i.capture.url]))
   pending.set(key,{captures,info,folder,dst,revision,issues:x.issues})
   return send({job:key})
  }
  if(route==='/finish'&&pending.has(x.job)){
   const result=finish(pending.get(x.job));pending.delete(x.job);return send(result)
  }
  throw Error('Unknown action')
 }catch(e){res.statusCode=400;send({error:e.message})}
})
server.listen(port,'127.0.0.1',()=>console.log('Review Studio  http://'+host))
