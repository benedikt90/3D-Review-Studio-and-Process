"""Render all inherited and new plates on an unpublished, world-space Studio scene.

blender -b --disable-autoexec --python-exit-code 1 -P studio/render-plates.py -- models/project/version
Optional --parent after the directory renders comparisons for expanded camera sets.
"""
from pathlib import Path
import bpy,json,sys,hashlib
from mathutils import Matrix

root=Path(__file__).resolve().parents[1]
args=sys.argv[sys.argv.index('--')+1:]
folder=(root/args[0]).resolve()
m=json.loads((folder/'work.json').read_text())
if (folder/'metadata.json').exists() or folder!=root/'models'/m['project']/m['id']:
    raise ValueError('Choose an unpublished model folder')
if m.get('transform'):
    raise ValueError('Use the calibrated rig renderer for transformed projects')
parent='--parent' in args
scene=root/m['model']
prefix=root/m['prefix']
if parent:
    if m.get('beforeId')!=m.get('parent'):
        raise ValueError('Set beforeId to the parent ID and beforePrefix inside this revision')
    prefix=root/m['beforePrefix']
    source=json.loads((folder.parent/m['parent']/'metadata.json').read_text())
    scene=root/source['model']
    if hashlib.sha256(scene.read_bytes()).hexdigest()!=m['parentHash']:
        raise ValueError('Parent hash mismatch')
elif scene.resolve()!=folder/'scene.blend':
    raise ValueError('Expected a local copy')
if folder not in prefix.resolve().parents:
    raise ValueError('Use a local render prefix')

bpy.ops.wm.open_mainfile(filepath=str(scene),use_scripts=False)
s=bpy.context.scene
s.timeline_markers.clear()
s.render.image_settings.file_format='PNG'
s.render.resolution_percentage=100
s.render.pixel_aspect_x=s.render.pixel_aspect_y=1
s.render.use_border=False
s.render.use_file_extension=True
s.render.use_persistent_data=True
lens=bpy.data.cameras.new('Review lens')
lens.sensor_fit='HORIZONTAL'
lens.sensor_width=36
lens.clip_end=1000
cam=bpy.data.objects.new('Review camera',lens)
s.collection.objects.link(cam)
s.camera=cam
import math
from mathutils import Vector
if '--samples' in args:
    s.cycles.samples=int(args[args.index('--samples')+1])
plates=m['plates']
if '--only' in args:
    ids=set(args[args.index('--only')+1].split(','))
    plates=[v for v in plates if v['id'] in ids]
    if len(plates)!=len(ids): raise ValueError('Unknown view')
if parent:
    old={v['id']:v.get('lighting') for v in source['plates']}
    profiles=[old.get(v['id']) for v in plates]
else:
    profiles=[v.get('lighting') for v in plates]
if any(profiles):
    suns=[o for o in s.objects if o.type=='LIGHT' and o.data.type=='SUN']
    if len(suns)!=1: raise ValueError('Per-view lighting requires one sun or a custom rig renderer')
    sun=suns[0]
    bg=next(n for n in s.world.node_tree.nodes if n.type=='BACKGROUND')
    if any(i.is_linked for i in list(bg.inputs)[:2]): raise ValueError('Use a custom environment renderer')
    baseline=(sun.matrix_world.copy(),sun.data.energy,sun.data.angle,tuple(sun.data.color),tuple(bg.inputs[0].default_value),bg.inputs[1].default_value)
for v,light in zip(plates,profiles):
    if light:
        direction=Vector(light['direction'])
        if not direction.length: raise ValueError('Missing sun direction')
        sun.matrix_world=(-direction).to_track_quat('-Z','Y').to_matrix().to_4x4()
        sun.data.energy=light['energy']
        sun.data.angle=math.radians(light['angle'])
        sun.data.color=light['color']
        bg.inputs[0].default_value=(*light['skyColor'],1)
        bg.inputs[1].default_value=light['sky']
    elif any(profiles):
        sun.matrix_world,sun.data.energy,sun.data.angle,sun.data.color,bg.inputs[0].default_value,bg.inputs[1].default_value=baseline
    out=Path(str(prefix)+'-'+v['id']+'.png')
    if out.parent.resolve()!=prefix.parent.resolve() or out.exists():
        raise ValueError('Expected a fresh frame path '+str(out))
    c=v['camera']
    cam.matrix_world=Matrix(c['M'])
    w,h=c['w'],c['h']
    lens.type='ORTHO' if c.get('ortho') else 'PERSP'
    if lens.type=='ORTHO':
        lens.ortho_scale=w/c['f']
    else:
        lens.lens=36*c['f']/w
    lens.shift_x=.5-c['cx']/w
    lens.shift_y=(c['cy']-h/2)/w
    s.render.resolution_x=w
    s.render.resolution_y=h
    s.render.filepath=str(out)
    bpy.ops.render.render(write_still=True)
