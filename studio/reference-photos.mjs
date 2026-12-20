import fs from 'node:fs'
import path from 'node:path'
import {fileURLToPath} from 'node:url'
import {metadata} from './library.mjs'

export function exportPhotos(item,folder){
 if(!/^\d+$/.test(item.id))throw Error('Invalid issue ID')
 for(const [index,ref] of (item.references||[]).entries()){
  let bytes,ext
  if(ref.key){
   const view=metadata(ref.key).plates.find(v=>v.id===ref.view)
   if(!view)throw Error('Missing source photo '+ref.key)
   const source=view.full||view.photo
   ext=path.extname(source).toLowerCase()
   if(!['.jpg','.jpeg','.png','.webp'].includes(ext))throw Error('Unsupported photo format')
   bytes=fs.readFileSync(source)
   ref.credit=view.credit
   ref.source=source
  }else{
   if(!ref.data?.startsWith('data:image/jpeg;base64,'))throw Error('Missing attached photo')
   bytes=Buffer.from(ref.data.split(',')[1],'base64')
   if(bytes.readUInt16BE(0)!==0xffd8)throw Error('Invalid JPEG')
   ext='.jpg'
  }
  ref.file='extra-reference-'+(index+1)+ext
  const file=path.join(folder,'issues',item.id,ref.file)
  if(fs.existsSync(file)){
   if(!fs.readFileSync(file).equals(bytes))throw Error('Existing reference differs '+file)
  }else fs.writeFileSync(file,bytes,{flag:'wx'})
  delete ref.data
 }
}

// Older running servers embed the photos in issues.json. Materialise them once on export handoff.
if(process.argv[1]===fileURLToPath(import.meta.url)){
 const folder=path.resolve(process.argv[2])
 process.chdir(fileURLToPath(new URL('../',import.meta.url)))
 for(const issue of JSON.parse(fs.readFileSync(path.join(folder,'issues.json')))){
  if(!issue.references?.length)continue
  if(!issue.references.every(r=>r.file))exportPhotos(issue,folder)
  for(const r of issue.references)console.log(issue.id,r.file,r.name,r.note||'')
 }
}
