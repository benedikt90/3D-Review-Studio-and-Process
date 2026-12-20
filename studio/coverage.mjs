import fs from 'node:fs'
import {unpack} from './web/space.js'

// Compare world-space bounds of the evaluated meshes, excluding studio backdrops.
export function envelope(audit){
 const names=JSON.parse(fs.readFileSync(audit+'/lookup.json')).objects
 const bytes=fs.readFileSync(audit+'/scan.bin')
 const parts=unpack(bytes.buffer.slice(bytes.byteOffset,bytes.byteOffset+bytes.byteLength))
 const lo=[Infinity,Infinity,Infinity],hi=lo.map(x=>-x)
 for(const {xyz,id} of parts){
  if(/Ground plane|Removable studio grade|Square$|Terrain$/i.test(names[id]))continue
  for(let i=0;i<xyz.length;i++){
   const k=i%3
   lo[k]=Math.min(lo[k],xyz[i])
   hi[k]=Math.max(hi[k],xyz[i])
  }
 }
 if(!lo.every(Number.isFinite)||!hi.every(Number.isFinite))throw Error('Missing building geometry')
 return {lo,hi}
}
export function checkExtent(base,next){
 for(let i=0;i<3;i++){
  const span=base.hi[i]-base.lo[i]
  const overlap=Math.min(next.hi[i],base.hi[i])-Math.max(next.lo[i],base.lo[i])
  if(span>0&&overlap<.8*span)
   throw Error('Building coverage dropped on '+ 'XYZ'[i] +'. Check the scene and survey alignment, or publish an independent study.')
 }
}
