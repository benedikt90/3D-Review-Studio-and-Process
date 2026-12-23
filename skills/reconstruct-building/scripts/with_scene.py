"""Run a Blender tool without a Blender install, using the bpy module (pip install bpy).
  with_scene.py model.blend tool.py arg1 arg2      same as: blender -b model.blend -P tool.py -- arg1 arg2"""
import sys,runpy,os
import bpy
scene,tool,args=os.path.abspath(sys.argv[1]),os.path.abspath(sys.argv[2]),sys.argv[3:]
bpy.ops.wm.open_mainfile(filepath=scene,use_scripts=False);sys.argv=[tool,'--',*args];sys.path.insert(0,os.path.dirname(tool));runpy.run_path(tool,run_name='__main__')
