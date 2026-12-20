import fs from 'node:fs'
import path from 'node:path'
import {fileURLToPath} from 'node:url'
import {begin,publish,metadata,catalogue} from './library.mjs'
process.chdir(fileURLToPath(new URL('../',import.meta.url)))
const [op,key,name,label]=process.argv.slice(2)
if(op==='new')console.log(begin(key,name,label))
else if(op==='revise'){
 const review=path.resolve(key)
 const link=JSON.parse(fs.readFileSync(review+'/parent.json'))
 const m=metadata(link.key)
 if(m.hash!==link.hash)throw Error('Wrong review parent')
 console.log(begin(m.project,m.title,name,m.id,path.relative('.',review)))
}
else if(op==='fork'){
 const m=metadata(key)
 console.log(begin(m.project,m.title,name,m.id))
}else if(op==='publish')console.log(publish(key))
else if(op==='list')console.table(catalogue())
else throw Error('Use new <building-id> <title> [name], fork <building-id/version> [name], list, revise <review-folder> or publish <folder>')
