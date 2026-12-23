"""Check that the tools work here before relying on them. About a minute. Makes a throwaway wall
with known dimensions, then breaks it on purpose. Every line must say ok.
  python3 selftest.py [font.ttf]      or: blender -b --factory-startup -P selftest.py"""
import sys,os,json,math,tempfile,contextlib,io
from pathlib import Path
H=Path(__file__).resolve().parent;sys.path.insert(0,str(H))
import numpy as np,bpy
import kit,ortho,survey_diff,audit,findings
from kit import *
from mathutils import Vector
from shapely.geometry import box as area
tmp=Path(tempfile.mkdtemp(prefix='reconstruct-selftest-'));bad=[]
def check(name,ok,info=''):
    print('ok  ' if ok else 'FAIL',name,info,flush=True)
    if not ok: bad.append(name)
def clear():
    for d in(bpy.data.objects,bpy.data.meshes,bpy.data.collections):
        for x in list(d): d.remove(x)
    kit.reset()
def wall(shift=0,flat=1):
    "8 m front, inside corner, 3 m return standing forward; one arched window"
    hole=archpoly(3,1.2,2.6,1.2)
    with at(frame((0,shift),(1,0)),'front'):
        rustic('ground',0,6,0,4,[],[hole],n=10,flat=(0,flat));joinery('window',3,1.2,2.6,1.2)
    with at(frame((6,-2),(1,0)),'wing'): rustic('ground',0,2,0,4,[],[],n=10)
    with at(frame((6,shift),(0,-1)),'return'): rustic('ground',0,2+shift,0,4,[],[],n=10,flat=(flat,0))
def save(name):
    to_scene();f=tmp/name;bpy.context.view_layer.update();bpy.ops.wm.save_as_mainfile(filepath=str(f));return f
def run_audit(tag,probes):
    cfg=dict(solid='^(Rustica|Joint|Joinery)$',glass='^Glass$',openings=kit.schedule(),probes=probes);p=tmp/(tag+'.json');p.write_text(json.dumps(cfg))
    with contextlib.redirect_stdout(io.StringIO()):
        try: audit.main(str(p),str(tmp/tag))
        except RuntimeError: pass
    return json.loads((tmp/tag/'audit.json').read_text())['findings']
clear();wall();save('good.blend')
P=[dict([('from',[.7,-3,.6]),('to',[.7,3,.6]),('hit','front ground · Rustica'),('distance',[2.93,3.03])]),dict([('from',[3.35,-3,2]),('to',[3.35,3,2]),('hit','front window glass · Glass'),('distance',[3.27,3.31])])]
q=run_audit('good',P);check('opening clear and probes hit',not q['unapproved'] and not q['failed_probes'],str(q['failed_probes'])[:200]);check('no degenerate faces',q['degenerate']==0)
with contextlib.redirect_stdout(io.StringIO()): near=findings.report(tmp/'good')['near']
m=[r for r in near if 'Rustica' in r[1]+r[2]];check('cut stones do not overlap',not m,str(m[:3]))
# camera, rectification, triangulation
def camera(n,loc,to):
    c=bpy.data.cameras.new(n);o=bpy.data.objects.new(n,c);bpy.context.scene.collection.objects.link(o);o.location=loc;o.rotation_euler=(Vector(to)-Vector(loc)).to_track_quat('-Z','Y').to_euler();c.sensor_width=36;c.lens=36;bpy.context.view_layer.update();return dict(photo=n+'.png',w=800,h=600,f=800.,cx=400.,cy=300.,M=[list(r) for r in o.matrix_world])
C=dict(a=camera('a',(1,-9,1.7),(3,0,2)),b=camera('b',(9,-8,1.7),(3,0,2)))
import cv2
for n,c in C.items():
    i=np.zeros((600,800,3),np.uint8)
    for X in((2,0,1),(4,0,3)): u,v=ortho.project(c,X)[0];cv2.circle(i,(round(u*8),round(v*8)),3*8,(255,255,255),-1,shift=3)
    cv2.imwrite(str(tmp/(n+'.png')),i)
(tmp/'cameras.json').write_text(json.dumps(C));C=ortho.load(tmp/'cameras.json')
r=ortho.rectify(C['a'],(0,0,0),(1,0),6,4,100);ys,xs=np.nonzero(r[:,:300,0]>128);check('rectified point lands within 2 cm',abs(xs.mean()/100-2)<.02 and abs(4-ys.mean()/100-1)<.02,f'{xs.mean()/100:.3f} {4-ys.mean()/100:.3f}')
T=np.array([1.3,-2.2,3.1]);x,m=ortho.nearest([ortho.ray(c,*ortho.project(c,T)[0]) for c in C.values()]);check('two views locate a free point',np.linalg.norm(x-T)<1e-6)
# survey comparison, right and wrong
V=np.array([(x,y,z) for z in(0,4) for x,y in((0,0),(6,0),(6,4),(0,4))],float);F=np.array([(0,1,5),(0,5,4),(1,2,6),(1,6,5),(2,3,7),(2,7,6),(3,0,4),(3,4,7),(4,5,6),(4,6,7)]);np.savez(tmp/'survey.npz',xyz=V,faces=F)
def south():
    with contextlib.redirect_stdout(io.StringIO()): return survey_diff.run(tmp/'survey.npz',tmp/'survey',.2,(.2,-1,5.8,3,.2,3.8))['views']['south']['median_signed']
s=south();check('survey agrees with a correct wall',abs(s)<.04,f'{s} m')
clear();wall(shift=.4);save('shifted.blend');s=south();check('survey exposes a wall 0.40 m too deep',abs(s+.4)<.05,f'{s} m');q=run_audit('shifted',P);check('probe fails when the wall moves',len(q['failed_probes'])==2)
# an inside corner treated as an outside one leaves a slit that a ray can enter
def slit():
    dg=bpy.context.evaluated_depsgraph_get();n=0
    for k in range(40):
        for d in(.004,.012,.02,.03,.04):
            h=bpy.context.scene.ray_cast(dg,Vector((6-d-1,-1,.05+k*.097)),Vector((1,1,0)).normalized(),distance=9);n+=(not h[0]) or h[1].y>.12
    return n
clear();wall();save('corner.blend');a=slit();clear();wall(flat=0);save('slit.blend');b=slit();check('inside corner closed, wrong flag leaks',a==0 and b>0,f'{a} and {b} leaking rays')
# mirrored text and overrun
fonts=[sys.argv[-1]] if sys.argv[-1].endswith(('.ttf','.otf')) else [str(p) for d in('/usr/share/fonts','/System/Library/Fonts/Supplemental','/Library/Fonts') if os.path.isdir(d) for p in sorted(Path(d).rglob('*.ttf')) if 'Serif' in p.name or 'Times New Roman' in p.name][:1]
if fonts:
    clear();g=kit.glyphs('LEFT',.3,fonts[0],700);p=area(-1,-.2,1,.6);out=[]
    for k in(1,-1):
        clear()
        with at(move(s=(k,1,1))): incised('t','Stone',p,g)
        v=[W for key,(W,_,_) in kit.export().items() if 'fill' in key[0]][0];out.append(np.sort(np.round(v[:,0],3)))
    check('text reads the same in a mirrored half',np.array_equal(*out))
    try: incised('t','Stone',area(-.2,-.2,.2,.6),g);check('overrunning text is refused',False)
    except ValueError: check('overrunning text is refused',True)
else: print('skip text, pass a font file')
# figures and finishes
import figures,materials
s=figures.S(.03);w=[];figures.drape(s,(0,0,1.9),(0,0,.05),.27,.5,11,.09);figures.head(s,(0,0,2.9),(0,-1,0),.43,'curly');figures.wing(s,w,(.2,.2,2.4),(.6,.5,3.1),(1,1,3.3),.8,(-.35,-.85,.25));V,F=s.mesh();check('figure polygonises',len(F)>5000 and len(w)==1)
m=materials.stone('Test stone',(.6,.55,.45),ledges=((2,3),));materials.wear(0);a=m.node_tree.nodes['Wear'].outputs[0].default_value;materials.wear(1);check('wear switches off for the control',a==0)
print('\nAll checks passed' if not bad else '\nFAILED: '+', '.join(bad),'·',tmp)
if bad: raise SystemExit(1)
