import assert from 'node:assert/strict'
import fs from 'node:fs'
import {createHash} from 'node:crypto'


const folder=process.argv[2]
const m=JSON.parse(fs.readFileSync(folder+'/work.json'))
const read=f=>JSON.parse(fs.readFileSync(f))
globalThis.self=globalThis
const {metadata}=await import('./library.mjs')
globalThis.fetch=async file=>new Response(fs.readFileSync(file))
let result
globalThis.postMessage=message=>{result=message}
const {project}=await import('./web/space.js')
const summary=[]
for(const [version,prefix] of [[m,m.prefix],...(m.beforePrefix?[[metadata(m.project+'/'+m.beforeId),m.beforePrefix]]:[])]){
 const lookup=read(version.audit+'/lookup.json')
 const run={mesh:version.audit+'/scan.bin',lookup}
 assert.equal(read(version.audit+'/audit.json').sha256,createHash('sha256').update(fs.readFileSync(version.model)).digest('hex'))
 for(const v of m.plates){
  const cam=v.camera,file=prefix+'-'+v.id+'.png'
  const img=fs.readFileSync(file)
  assert.equal(img.toString('ascii',1,4),'PNG')
  assert.equal(img.readUInt32BE(16),cam.w)
  assert.equal(img.readUInt32BE(20),cam.h)
  await self.onmessage({data:{run,views:[],cam,box:[.05,.05,.9,.9]}})
  const hit=result.result?.hit
  assert.ok(hit,result.error||file)
  const [x,y]=project(cam,...hit.xyz)
  assert.ok(Math.hypot(x-hit.pixel[0],y-hit.pixel[1])<1e-5)
  summary.push({id:v.id,version:version.id,file,sha256:createHash('sha256').update(img).digest('hex'),object:hit.object})
  console.log(file,hit.object)
 }
}
fs.writeFileSync(folder+'/views-checked.json',JSON.stringify(summary,null,2))
