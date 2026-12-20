import * as T from 'three'
import {OrbitControls} from '/OrbitControls.js'
import {unpack} from './space.js'
export async function orbit(run,el,cam,hit){
 const renderer=new T.WebGLRenderer({antialias:true,preserveDrawingBuffer:true})
 const scene=new T.Scene(),camera=new T.PerspectiveCamera(43,1,.05,600)
 scene.background=new T.Color(0xdfe6e7)
 camera.up.set(0,0,1)
 const parts=unpack(await (await fetch(run.mesh)).arrayBuffer())
 const palette=run.lookup.materials.map(name=>new T.Color(/glaz|glass/i.test(name)?0x31495a:/zinc|roof|slate|iron|bronze/i.test(name)?0x47515b:/gild|gold/i.test(name)?0xcc9343:/stone|plaster/i.test(name)?0xe8d9bf:0xc5b7a3))
 const bounds=new T.Box3()
 const mat=new T.MeshStandardMaterial({vertexColors:true,flatShading:true,side:T.DoubleSide})
 for(const {xyz,faces,id} of parts){
  const geo=new T.BufferGeometry(),colors=new Float32Array(xyz.length),idx=new Uint32Array(faces.length/5*3)
  for(let k=0,j=0;k<faces.length;k+=5)for(let a=0;a<3;a++){
   const n=idx[j++]=faces[k+a];(palette[faces[k+4]]||palette[0]).toArray(colors,n*3)
  }
  geo.setAttribute('position',new T.BufferAttribute(xyz,3));geo.setAttribute('color',new T.BufferAttribute(colors,3));geo.setIndex(new T.BufferAttribute(idx,1))
  geo.computeBoundingBox()
  if(!/Ground plane|Removable studio grade|Square$|Terrain$/i.test(run.lookup.objects[id]))bounds.union(geo.boundingBox)
  scene.add(new T.Mesh(geo,mat))
 }
 const sky=new T.HemisphereLight(0xfffffc,0xd7d9ea,1.75);sky.position.set(0,0,1);scene.add(sky)
 const sun=new T.DirectionalLight(0xfff5e0,2.25);sun.position.set(-35,-38,60);scene.add(sun)
 el.replaceChildren(renderer.domElement)
 const controls=new OrbitControls(camera,renderer.domElement)
 const center=bounds.getCenter(new T.Vector3())
 function reset(){
  controls.target.copy(center)
  camera.position.copy(center).add(new T.Vector3(.52,-1,.42).multiplyScalar(bounds.getSize(new T.Vector3()).length()*.71))
  controls.update()
 }
 const draw=()=>renderer.render(scene,camera)
 const resize=()=>{camera.aspect=el.clientWidth/el.clientHeight;camera.updateProjectionMatrix();renderer.setSize(el.clientWidth,el.clientHeight);draw()}
 const ob=new ResizeObserver(resize);ob.observe(el)
 controls.addEventListener('change',draw);reset()
 if(hit){
  controls.target.fromArray(hit.xyz)
  camera.position.set(...cam.M.slice(0,3).map(r=>r[3])).sub(controls.target).normalize().multiplyScalar(10).add(controls.target)
  controls.update()
 }
 resize()
 return {reset,capture(){
  draw()
  const w=renderer.domElement.width,h=renderer.domElement.height
  const M=[0,1,2,3].map(i=>[0,1,2,3].map(j=>camera.matrixWorld.elements[4*j+i]))
  return {url:renderer.domElement.toDataURL('image/jpeg',.95),cam:{w,h,cx:w/2,cy:h/2,f:h/2/Math.tan(camera.fov*Math.PI/360),M}}
 },close(){ob.disconnect();controls.dispose();scene.traverse(o=>o.geometry?.dispose());mat.dispose();renderer.dispose();renderer.forceContextLoss();el.replaceChildren()}}
}
