import assert from 'node:assert/strict'
let active,events={},last={},els={}
class El {
 constructor(id){Object.assign(this,{id,style:{},tagName:'BUTTON',clientWidth:600,clientHeight:450,children:[],classList:{toggle(){},remove(){}},value:'',dataset:{}})}
 add(){} append(v){this.children.push(v)} replaceChildren(){this.children=[]}
 focus(){active=this.id}click(){this.onclick?.()}
 getContext(){return {scale(){},drawImage:(im,...rect)=>last[this.id]=rect,save(){},restore(){}}}
 addEventListener(k,f){events[this.id+k]=f}
 getBoundingClientRect(){return {left:0,top:0}}
}
globalThis.window=globalThis
globalThis.document={getElementById:k=>els[k]??=new El(k),createElement:id=>new El(id),querySelector:()=>null,querySelectorAll:()=>[]}
globalThis.devicePixelRatio=1
globalThis.Option=class{}
globalThis.Worker=class{}
globalThis.Image=class{async decode(){}}
globalThis.ResizeObserver=class{observe(){}}
globalThis.fetch=async()=>({json:async()=>({info:{title:'test',views:[{id:'a',aspect:.75}],revisions:[{id:'05',images:{a:'test'}}]},state:{version:0,issues:[]}})})
await import('./web/app.js')
await new Promise(r=>setImmediate(r))
const send=(id,data)=>events[id]({preventDefault(){},deltaMode:0,deltaY:0,deltaX:0,clientX:300,clientY:225,...data})
els.plus.click()
const initial=last.model[0]
send('modelwheel',{deltaX:80,deltaY:.3})
assert.equal(last.model[0],initial-80)
assert.deepEqual(last.model,last.photo)
assert.equal(els.zoom.textContent,'150%')
send('photowheel',{deltaX:-80})
assert.equal(last.model[0],initial)
send('modelmousedown',{button:3});assert.equal(last.model[0],initial+120)
send('modelmousedown',{button:4});assert.equal(last.model[0],initial)
send('modelwheel',{shiftKey:true,deltaY:1,deltaMode:1});assert.equal(last.model[0],initial-32)
send('modelwheel',{deltaX:9999});assert.ok(Math.abs(last.model[0]+300)<1e-8)
send('modelwheel',{deltaY:-80});assert.notEqual(els.zoom.textContent,'150%')
const key=(k,tag='BUTTON',mods={})=>window.onkeydown({key:k,target:{tagName:tag},preventDefault(){},...mods})
key('n','TEXTAREA');key('n','INPUT');key('n','BUTTON',{metaKey:true});assert.equal(active,undefined)
key('n');assert.equal(active,'new');active=null;key('Enter','TEXTAREA',{metaKey:true});assert.equal(active,'new')
console.log('PASS horizontal wheel, tilt buttons, shift-wheel, sync, clamping, vertical zoom, N, note typing, Cmd+Enter')

// Exercise the same pointer handlers and crop calculation used by Finish review.
const {crops}=await import('./web/export.js')
let draft
globalThis.fetch=async(url,opts)=>{draft=JSON.parse(opts.body);return {ok:true,json:async()=>({version:1})}}
for(const c of [els.photo,els.model,els.old]){
 c.setPointerCapture=()=>{}
 c.getContext=()=>new Proxy({},{get:()=>()=>{}})
}
els.zoom.click()
function dragMark(canvas,x,y,X,Y){
 const e=(clientX,clientY)=>({clientX,clientY,button:0,pointerId:1})
 canvas.onpointerdown(e(x,y));canvas.onpointermove(e(X,Y));canvas.onpointerup(e(X,Y))
}
dragMark(els.model,90,90,150,150)
dragMark(els.photo,120,120,480,300)
await new Promise(r=>setTimeout(r,400))
assert.equal(draft.issues.length,1)
const pair=draft.issues[0]
assert.equal(pair.marks.length,2)
const {crop,referenceCrop,alignment}=crops(pair)
assert.equal(alignment,'paired')
assert.ok(Math.abs(crop[0]+crop[2]/2-.2)<1e-6)
assert.ok(Math.abs(referenceCrop[0]+referenceCrop[2]/2-.8)<1e-6)
els.undo.click()
await new Promise(r=>setTimeout(r,400))
assert.equal(crops(draft.issues[0]).alignment,'estimated')
console.log('PASS moving reference keeps model fixed, independent crops and undo')

els.redo.click()
els.new.click()
els.model.onpointermove({clientX:150,clientY:120})
assert.equal(els.model.style.cursor,'move')
dragMark(els.model,150,120,210,165)
await new Promise(r=>setTimeout(r,400))
assert.equal(draft.issues.length,1)
const moved=draft.issues[0]
assert.equal(moved.uid,pair.uid)
assert.deepEqual(moved.marks[1],pair.marks[1])
assert.ok(Math.abs(moved.marks[0].points[0][0]-.25)<1e-6)
assert.ok(Math.abs(moved.marks[0].points[0][1]-.3)<1e-6)
els.undo.click()
await new Promise(r=>setTimeout(r,400))
assert.deepEqual(draft.issues[0].marks,pair.marks)
const {onOutline}=await import('./web/export.js')
for(const tool of ['Box','Circle','Draw','Arrow','Pin']){
 const mark={tool,points:[[.2,.2],[.8,.8]]}
 const p={Box:[.2,.5],Circle:[.8,.5],Pin:[.2,.16]}[tool]||[.5,.5]
 assert.ok(onOutline(mark,p,600,450),tool)
 if(['Circle','Box'].includes(tool))assert.ok(!onOutline(mark,[.5,.5],600,450))
}
console.log('PASS dragging model outlines, independent photo, undo and all five tools')
