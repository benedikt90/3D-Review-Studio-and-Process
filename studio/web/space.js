// Audit stream is little-endian: object header, float positions, indexed triangles with polygon and material.
export function unpack(buffer){
 const h=new Int32Array(buffer),parts=[]
 for(let i=0;i<h.length;){
  const n=h[i++],m=h[i++],id=h[i++]
  if(n<0||m<0||i+3*n+5*m>h.length)throw Error('Invalid audit stream')
  const xyz=new Float32Array(buffer,i*4,n*3);i+=3*n
  parts.push({xyz,faces:h.subarray(i,i+5*m),id});i+=5*m
 }
 return parts
}
export function project({M,f,cx,cy,w,h,ortho},x,y,z){
 x-=M[0][3];y-=M[1][3];z-=M[2][3]
 const dot=i=>x*M[0][i]+y*M[1][i]+z*M[2][i],d=-dot(2)
 return [(cx+f*dot(0)/(ortho?1:d))/w,(cy-f*dot(1)/(ortho?1:d))/h,d]
}
function raster(parts,c){
 const W=960,H=Math.round(W*c.h/c.w),N=W*H
 const depth=new Float32Array(N).fill(Infinity),object=new Int32Array(N),mat=new Int32Array(N),poly=new Int32Array(N),face=new Int32Array(N),part=new Int32Array(N)
 parts.forEach(({xyz,faces,id},j)=>{
  const v=new Float64Array(xyz.length)
  for(let i=0;i<v.length;i+=3){
   const [x,y,d]=project(c,xyz[i],xyz[i+1],xyz[i+2])
   v[i]=x*W-.5;v[i+1]=y*H-.5;v[i+2]=c.ortho?d:1/d
  }
  for(let k=0;k<faces.length;k+=5){
   const a=3*faces[k],b=3*faces[k+1],g=3*faces[k+2]
   if(Math.min(v[a+2],v[b+2],v[g+2])<=0)continue
   const x=v[a],y=v[a+1],u=v[b]-x,t=v[b+1]-y,r=v[g]-x,s=v[g+1]-y,det=u*s-r*t
   const l=Math.max(0,Math.ceil(Math.min(x,v[b],v[g]))),R=Math.min(W-1,Math.floor(Math.max(x,v[b],v[g])))
   if(l>R||Math.abs(det)<1e-9)continue
   const T=Math.max(0,Math.ceil(Math.min(y,v[b+1],v[g+1]))),B=Math.min(H-1,Math.floor(Math.max(y,v[b+1],v[g+1])))
   for(let Y=T;Y<=B;Y++)for(let X=l;X<=R;X++){
    const p=((X-x)*s-(Y-y)*r)/det,q=((Y-y)*u-(X-x)*t)/det
    if(p<0||q<0||p+q>1)continue
    const depthValue=(1-p-q)*v[a+2]+p*v[b+2]+q*v[g+2],d=c.ortho?depthValue:1/depthValue,i=Y*W+X
    if(d>=depth[i])continue
    depth[i]=d;object[i]=id;mat[i]=faces[k+4];poly[i]=faces[k+3];part[i]=j;face[i]=k
   }
  }
 })
 return {W,H,depth,object,mat,poly,part,face}
}
function normal({xyz,faces},k){
 const a=faces[k]*3,vec=n=>[0,1,2].map(i=>xyz[3*faces[k+n]+i]-xyz[a+i])
 const [x,y,z]=vec(1),[u,v,w]=vec(2),n=[y*w-z*v,z*u-x*w,x*v-y*u]
 return n.map(x=>x/(Math.hypot(...n)||1))
}
if(typeof document==='undefined'&&typeof self!=='undefined'){
 let mesh,plates,lookup,parts
 const maps=new Map()
 self.onmessage=async({data:{id,run,views,cam,box,shape}})=>{
  try{
   if(mesh!==run.mesh){
    parts=unpack(await (await fetch(run.mesh)).arrayBuffer());mesh=run.mesh;plates=views;lookup=run.lookup;maps.clear()
   }
   const map=c=>{
    const key=JSON.stringify(c)
    if(!maps.has(key)){
     if(maps.size>10)maps.delete(maps.keys().next().value)
     maps.set(key,raster(parts,c))
    }
    return maps.get(key)
   }
   const {W,H,depth,object,mat,poly,face,part}=map(cam)
   const [x,y,w,h]=box,ox=x+w/2,oy=y+h/2
   let best=Infinity,hit,counts=new Map(),mats=new Map()
   for(let Y=Math.max(0,Math.floor(y*H));Y<Math.min(H,(y+h)*H);Y++)for(let X=Math.max(0,Math.floor(x*W));X<Math.min(W,(x+w)*W);X++){
    const i=Y*W+X,d=depth[i],a=(X+.5)/W,b=(Y+.5)/H
    if(!isFinite(d)||shape==='Circle'&&((a-ox)/w)**2+((b-oy)/h)**2>.25)continue
    counts.set(object[i],1+(counts.get(object[i])||0));mats.set(mat[i],1+(mats.get(mat[i])||0))
    const delta=(a-ox)**2+(b-oy)**2
    if(delta>=best)continue
    best=delta
    const xyz=cam.M.slice(0,3).map(row=>row[3]+(cam.ortho?1:d)*((a*cam.w-cam.cx)/cam.f*row[0]+(cam.cy-b*cam.h)/cam.f*row[1])-d*row[2])
    hit={xyz,normal:normal(parts[part[i]],face[i]),pixel:[a,b],depth:d,polygon:poly[i],object:lookup.objects[object[i]],material:lookup.materials[mat[i]]}
   }
   const other=[]
   if(hit)for(const v of plates){
    const [u,t,d]=project(v.camera,...hit.xyz)
    if(d<=0||u<0||t<0||u>=1||t>=1)continue
    const screen=map(v.camera),index=Math.floor(t*screen.H)*screen.W+Math.floor(u*screen.W)
    if(Math.abs(screen.depth[index]-d)<.16)other.push({view:v.id,at:[u,t]})
   }
   const rank=(m,labels)=>[...m].sort((a,b)=>b[1]-a[1]).slice(0,12).map(([k])=>labels[k])
   postMessage({id,result:{hit,objects:rank(counts,lookup.objects),materials:rank(mats,lookup.materials),other}})
  }catch(e){postMessage({id,error:e.message})}
 }
}
