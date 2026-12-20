import {test} from 'node:test'
import assert from 'node:assert/strict'
import fs from 'node:fs'
import os from 'node:os'
import path from 'node:path'
import {spawn,execFileSync} from 'node:child_process'
import {once} from 'node:events'
import {fileURLToPath} from 'node:url'
process.chdir(fileURLToPath(new URL('../',import.meta.url)))
const tmp=fs.mkdtempSync(path.join(os.tmpdir(),'studio-branches-'))
const port=19000+Math.floor(Math.random()*8000)
const env={...process.env,STUDIO_MODELS:tmp+'/models',STUDIO_OUTPUT:tmp+'/reviews',PORT:String(port)}
const cli=(...args)=>execFileSync(process.execPath,['studio/model.mjs',...args],{env,encoding:'utf8',stdio:['ignore','pipe','pipe']}).trim()
const read=f=>JSON.parse(fs.readFileSync(f))
const png=Buffer.from([137,80,78,71,13,10,26,10])
function build(folder){
 const m=read(folder+'/work.json')
 if(!m.parent){
  fs.writeFileSync(m.model,'fixture')
  fs.writeFileSync(folder+'/photo.png',png)
  m.coverage='complete'
  m.plates=[{id:'front',title:'Front',photo:folder+'/photo.png',aspect:1,camera:{w:1,h:1,M:[[1,0,0,0],[0,1,0,0],[0,0,1,0],[0,0,0,1]]}}]
  fs.writeFileSync(folder+'/work.json',JSON.stringify(m))
 }
 fs.writeFileSync(m.prefix+'-front.png',png)
 return cli('publish',folder)
}
test('live publication, isolated drafts, transfers, siblings and grandchildren',async()=>{
 const root=cli('new','alpha','Alpha'),a=build(root)
 const srv=spawn(process.execPath,['studio/server.mjs'],{env})
 try{
  await once(srv.stdout,'data')
  const url='http://127.0.0.1:'+port
  let token
  async function request(route,key,body,code=200){
   const res=await fetch(url+route+(route.includes('?')?'&':'?')+'key='+key,body?{method:'POST',headers:{Origin:url,'X-Studio':token},body:Buffer.isBuffer(body)?body:JSON.stringify(body)}:{})
   const v=await res.json()
   assert.equal(res.status,code,JSON.stringify(v));return v
  }
  token=(await request('/project',a)).token
  const other=cli('new','beta','Beta')
  assert.equal((await request('/catalog',a)).filter(x=>x.ready).length,1)
  const b=build(other)
  assert.equal((await request('/catalog',a)).filter(x=>x.ready).length,2)
  const donor=(await request('/project',b)).info.revisions[0]
  const issues=[{id:'001',uid:'u1',view:'front',run:a.split('/')[1],marks:[],donor:{key:b,model:donor.model,hash:donor.hash,view:'front',mode:'Geometry only'}}]
  const jpeg=Buffer.from([255,216,255,217])
  issues[0].references=[{key:b,view:'front',name:'Other view',note:'Use the new windows'},
    {name:'upload.jpg',data:'data:image/jpeg;base64,'+jpeg.toString('base64')}]
  await request('/save',a,{version:0,issues})
  await request('/save',a,{version:0,issues:[]},400)
  assert.equal((await request('/project',b)).state.issues.length,0)
  const {job}=await request('/start',a,{run:issues[0].run,issues})
  for(const name of ['reference','model','annotated','context','donor','donor-clean'])await request('/image?job='+job+'&id=001&name='+name,a,png)
  const result=await request('/finish',a,{job})
  assert.ok(result.prompt.includes("skills/reconstruct-building/SKILL.md"))
  assert.ok(fs.existsSync("skills/reconstruct-building/SKILL.md"))
  assert.match(fs.readFileSync(result.path+'/REVIEW.md','utf8'),/Geometry only/)
  const dir=result.path+'/issues/001/'
  assert.deepEqual(fs.readFileSync(dir+'extra-reference-1.png'),png)
  assert.deepEqual(fs.readFileSync(dir+'extra-reference-2.jpg'),jpeg)
  assert.match(fs.readFileSync(result.path+'/REVIEW.md','utf8'),/Use the new windows/)
  assert.match(fs.readFileSync(result.path+'/overview.html','utf8'),/extra-reference-1.png/)
  assert.ok(!read(dir+'issue.json').references[1].data)
  const legacy=tmp+'/legacy'
  fs.mkdirSync(legacy+'/issues/001',{recursive:true})
  fs.writeFileSync(legacy+'/issues.json',JSON.stringify(issues))
  for(const folder of [legacy,legacy,result.path])
   execFileSync(process.execPath,['studio/reference-photos.mjs',folder],{env})
  assert.deepEqual(fs.readFileSync(legacy+'/issues/001/extra-reference-1.png'),png)
  assert.deepEqual(fs.readFileSync(legacy+'/issues/001/extra-reference-2.jpg'),jpeg)
  const left=cli('revise',result.path),right=cli('revise',result.path)
  assert.notEqual(left,right)
  fs.appendFileSync(left+'/scene.blend',' edited')
  assert.equal(fs.readFileSync(right+'/scene.blend','utf8'),'fixture')
  const draft=read(left+'/work.json')
  assert.equal(draft.coverage,'complete')
  const reject=(patch,pattern)=>{
   fs.writeFileSync(left+'/work.json',JSON.stringify({...draft,...patch}))
   assert.throws(()=>cli('publish',left),pattern)
  }
  reject({coverage:'detail'},/separate detail study/)
  reject({plates:[{...draft.plates[0],id:'new'}]},/inherited view/)
  reject({plates:[{...draft.plates[0],photo:'other.jpg'}]},/inherited view/)
  reject({prefix:root+'/frames/model'},/new revision folder/)
  reject({},/Render front/)
  assert.equal(draft.sources.length,2)
  assert.deepEqual(fs.readFileSync(draft.sources[1].photo),jpeg)
  const child=build(left)
  const sources=(await request('/project',child)).info.sources
  assert.equal(sources[0].note,'Use the new windows')
  assert.ok(sources[1].full.startsWith('/media/'))
  assert.deepEqual((await request('/project',child)).state.issues,[])
  assert.deepEqual((await request('/project',a)).state.issues,issues)
  const own=[{...issues[0],uid:'child-only',run:child.split('/')[1]}]
  await request('/save',child,{version:0,issues:own})
  assert.deepEqual((await request('/project',child)).state.issues,own)
  assert.deepEqual((await request('/project',build(right))).state.issues,[])
  const grand=cli('fork',child);build(grand)
  const inherited=read(grand+'/metadata.json').sources
  assert.equal(inherited.length,2)
  assert.ok(inherited[1].photo.startsWith(grand+'/sources/'))
  assert.deepEqual(fs.readFileSync(inherited[1].photo),jpeg)
  assert.equal(read(grand+'/metadata.json').parent,child.split('/')[1])
  assert.equal(fs.readFileSync(root+'/scene.blend','utf8'),'fixture')
  assert.throws(()=>cli('publish',grand))
 }finally{srv.kill();fs.rmSync(tmp,{recursive:true,force:true})}
})

test('whole-building envelope rejects a tower-only replacement',async()=>{
 const {checkExtent}=await import('./coverage.mjs')
 const church={lo:[-23,-17,0],hi:[23,16,66]}
 assert.throws(()=>checkExtent(church,{lo:[10,-4,30],hi:[23,9,66]}),/coverage dropped/)
 assert.throws(()=>checkExtent(church,{lo:[-23,-17,30],hi:[23,16,66]}),/on Z/)
 checkExtent(church,{lo:[-23,-17,0],hi:[23,16,66.2]})
})
