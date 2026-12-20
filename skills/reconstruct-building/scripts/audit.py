"""Blender background entry point. Read a saved scene and report without editing."""
import bpy, json, math, hashlib, os, re, struct, subprocess, sys, tempfile
import numpy as np
from pathlib import Path
from mathutils import Vector, Matrix

def texture_nodes(tree, seen):
    if tree and tree not in seen:
        seen.add(tree)
        for n in tree.nodes:
            if n.type in ("TEX_IMAGE","TEX_ENVIRONMENT"): yield n.name
            if n.type=="GROUP": yield from texture_nodes(n.node_tree, seen)

def export(path, cfg):
    scene=bpy.context.scene
    dg=bpy.context.evaluated_depsgraph_get()
    names=[]; mats=[]; textured=set()
    rotate=Matrix.Rotation(-math.radians(cfg.get("yaw",0)),4,"Z")
    factor=scene.unit_settings.scale_length
    instances=0
    with path.open("wb") as out:
        for inst in dg.object_instances:
            obj=inst.object
            if obj.type not in {"MESH","FONT","CURVE","SURFACE","META"} or obj.hide_render: continue
            if not inst.show_self: continue
            mesh=obj.to_mesh()
            if mesh is None: continue
            try:
                mesh.calc_loop_triangles()
                if not mesh.loop_triangles: continue
                vertices=np.empty((len(mesh.vertices),3),np.float32)
                mesh.vertices.foreach_get("co",vertices.ravel())
                M=np.array(rotate @ inst.matrix_world)
                vertices=np.ascontiguousarray((vertices@M[:3,:3].T+M[:3,3])*factor,dtype='=f4')
                if not np.isfinite(vertices).all(): raise ValueError("Nonfinite coordinates")
                if np.max(np.abs(vertices))>5000: raise ValueError("Use a nearby local origin in metres")
                tri=mesh.loop_triangles
                polygons=np.empty(len(tri),'i')
                tri.foreach_get("polygon_index",polygons)
                indices=np.empty((len(tri),3),'i')
                tri.foreach_get("vertices",indices.ravel())
                material_ids=np.empty(len(mesh.polygons),'i')
                mesh.polygons.foreach_get("material_index",material_ids)
                slots=[]
                for slot in obj.material_slots:
                    mat=slot.material
                    name=mat.name if mat else "(unassigned)"
                    if mat and any(texture_nodes(mat.node_tree,set())): textured.add(name)
                    if name not in mats: mats.append(name)
                    slots.append(mats.index(name))
                if not slots:
                    if "(unassigned)" not in mats: mats.append("(unassigned)")
                    slots.append(mats.index("(unassigned)"))
                data=np.column_stack((indices,polygons,np.array(slots,'i')[material_ids[polygons]]))
                out.write(struct.pack("=3i",len(vertices),len(tri),len(names)))
                out.write(vertices.tobytes());out.write(data.astype('=i4').tobytes())
                names.append(obj.original.name)
                instances+=int(inst.is_instance)
            finally: obj.to_mesh_clear()
    if not names: raise ValueError("Empty scene or excluded collection")
    if scene.world and any(texture_nodes(scene.world.node_tree,set())): textured.add("(world)")
    return names,mats,sorted(textured),instances

def rays(cfg,path):
    counts=[0,0]
    with path.open("w") as stream:
        for n,a in enumerate(cfg.get("openings",[])):
            # Local right axis and vertical. Outward normal is right cross up.
            o=Vector(a["origin"]);u=Vector(a["right"]).normalized();z=Vector(a.get("up",[0,0,1])).normalized()
            if abs(u.dot(z))>1e-5 or min(u.length,z.length)<.99: raise ValueError(a)
            outward=u.cross(z)
            poly=a["outline"]
            def inside(x,y):
                return all((c-l)*(y-h)>=(d-h)*(x-l)-1e-9 for (l,h),(c,d) in zip(poly,poly[1:]+poly[:1]))
            if not all(inside(*p) for p in poly): raise ValueError("Split nonconvex outlines into CCW cells")
            low,bottom=map(min,zip(*poly));high,top=map(max,zip(*poly))
            width=high-low;height=top-bottom
            face=a.get("stand",.65); stop=a["depth"]-a.get("clearance",.015)
            if min(face,stop,width,height)<=0: raise ValueError(a)
            length=face+stop; before=counts.copy()
            for k,(dx,dy) in enumerate([(0,0),(1,0),(-1,0),(0,1),(0,-1)]):
                nx,ny=(13,21) if k==0 else (11,17)
                du=dx*min(length*.61,.189*width);dv=dy*min(length*.51,.149*height)
                for i in range(nx):
                    for j in range(ny):
                        x=low+width*(i+.5)/nx;y=bottom+height*(j+.5)/ny
                        if not inside(x,y) or not inside(x+du,y+dv): continue
                        start=o+u*(x+du)+z*(y+dv)+outward*face
                        step=-outward-(u*du+z*dv)/length
                        print(n,k*1000+i*ny+j,*start,*step,length,file=stream)
                        counts[int(k>0)]+=1
            if any(a==b for a,b in zip(counts,before)): raise ValueError("Unsampled cell")
    return counts

def probe(cfg):
    scene=bpy.context.scene;dg=bpy.context.evaluated_depsgraph_get()
    rot=Matrix.Rotation(math.radians(cfg.get("yaw",0)),3,"Z")
    units=scene.unit_settings.scale_length
    failures=[]
    for q in cfg.get("probes",[]):
        a=rot@Vector(q["from"])/units;b=rot@Vector(q["to"])/units
        if (a-b).length==0: raise ValueError(q)
        yes,point,normal,index,obj,_=scene.ray_cast(dg,a,(b-a).normalized(),distance=(b-a).length)
        result=obj.name if yes else None
        dist=(point-a).length*units if yes else None
        lo,hi=q.get("distance",[0,1e9])
        if result!=q["hit"] or (yes and not lo<=dist<=hi):
            failures.append(dict(probe=q,actual=result,metres=dist))
    return failures

def main(config,output):
    cfg=json.loads(Path(config).read_text())
    folder=Path(output).resolve();folder.mkdir(parents=True,exist_ok=True)
    path=folder/"scan"
    def lines(ext):return path.with_suffix(ext).read_text().splitlines()
    names,mats,images,instances=export(path.with_suffix(".bin"),cfg)
    (folder/"lookup.json").write_text(json.dumps(dict(objects=names,materials=mats),indent=2))
    def selected(key):
        return {i for i,m in enumerate(mats) if re.search(cfg[key],m,re.I)}
    glass=selected("glass");solid=selected("solid")
    if not solid or glass&solid or (cfg.get("expect_glass",True) and not glass):
        raise ValueError("Check material groups against lookup.json")
    counts=rays(cfg,path.with_suffix(".angles"))
    def ids(vals):return " ".join(map(str,sorted(vals)))
    with tempfile.TemporaryDirectory() as temp:
        exe=str(Path(temp)/"mesh")
        subprocess.run([os.getenv("CXX","c++"),"-std=c++17","-O3",str(Path(__file__).with_name("mesh.cpp")),"-o",exe],check=True)
        subprocess.run([exe,str(path),ids(glass),ids(solid)],check=True)
    tri,_,loose,flat,area,crossings,zero=lines(".stats")[0].split()
    maximum,wide=lines(".width")[0].split()
    risks=[];ties=0
    near,far=cfg.get("clip",[.15,650])
    distances=cfg.get("distances",[2,10,36,54])
    if not distances or not all(0<near<d<far for d in distances):raise ValueError("Check clipping range")
    def depth(d):return round((1-near/d)*far/(far-near)*(2**24-1))
    for row in lines(".near"):
        vals=row.split()
        area,w,visible=map(float,vals[8:11]);gap=abs(float(vals[-1]))
        if visible and w>=.002 and area>=.000025:
            if gap<=.0016:risks.append(row)
            ties+=sum(depth(d)==depth(d+gap/math.cos(math.radians(i))) for d in distances for i in range(-75,76,5))
    path.with_suffix(".risk").write_text("\n".join(risks))
    blocked=[]
    for row in lines(".obstructed"):
        n,k,o,_,m=map(int,row.split()[:5])
        blocked.append([cfg["openings"][n]["id"],k,names[o],mats[m]])
    ids_open=[a["id"] for a in cfg.get("openings",[])]
    if len(set(ids_open))!=len(ids_open): raise ValueError("Duplicate opening ID")
    allowed=cfg.get("approved",[])
    if any(not a.get("evidence") for a in allowed):raise ValueError("Missing evidence for accepted occlusion")
    expected=[a["ray"] for a in allowed]
    fail=dict(isolated=int(loose),degenerate=int(zero),wide_flat=int(wide),near=len(risks),tie_samples=ties,
              pane_crossings=len(lines(".panes")),image_nodes=images,unapproved=[x for x in blocked if x not in expected],
              missing_approved=[x for x in expected if x not in blocked],failed_probes=probe(cfg))
    coverage=[]
    if not ids_open: coverage.append("No opening tests")
    if not cfg.get("probes"):coverage.append("No feature probes")
    summary=dict(scene=Path(bpy.data.filepath).name,sha256=hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest(),
        config_sha256=hashlib.sha256(Path(config).read_bytes()).hexdigest(),triangles=int(tri),instances=instances,
        max_flat_width_mm=float(maximum)*1000,raw_crossings=int(crossings),frontal=counts[0],oblique=counts[1],
        approved=len(expected),openings=len(ids_open),probes=len(cfg.get("probes",[])),coverage_warnings=coverage,
        glass=[mats[i] for i in sorted(glass)],solid=[mats[i] for i in sorted(solid)],findings=fail)
    (folder/"audit.json").write_text(json.dumps(summary,indent=2))
    print("Audit",folder,counts,{k:len(v) if isinstance(v,list) else v for k,v in fail.items()},coverage)
    if any(fail.values()) or coverage:raise RuntimeError("Inspect audit.json and scan.*")
if __name__=="__main__":main(*sys.argv[sys.argv.index("--")+1:])
