"""Signed distance between the open scene and survey geometry, from above and from four sides.

  blender -b model.blend -P survey_diff.py -- survey.npz outdir [step] [xmin ymin xmax ymax zmin zmax]
  python3 with_scene.py model.blend survey_diff.py survey.npz outdir .25 -18 -1 18 67 1 34
survey.npz holds local model metres: xyz (n,3) and triangles faces (m,3). Default bounds are the survey's.
Give building bounds, or streets and neighbours dominate. Writes survey.json, survey-diff.npz and a
heat map (needs matplotlib). Positive from above: model too high. Positive from a side: model face
stands too far out. 'only' counts rays that hit one of the two, which is where volumes are missing.
Read the map. One broad colour is a wrong datum or a whole form; edge lines are survey blur. Trees,
neighbours and openings seen through one surface but not the other saturate the side views and ruin
their p90, so check share_over_2m and judge those sides by the median and the picture."""
import sys,json,hashlib
from pathlib import Path
import numpy as np
def run(survey,out,step=.25,bounds=None):
    import bpy
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    d=np.load(survey,allow_pickle=False);V=np.asarray(d['xyz'],float);F=np.asarray(d['faces'],int)
    if abs(V).max()>5000: raise ValueError('Move the survey into the local model frame first')
    lo,hi=(V.min(0),V.max(0)) if bounds is None else (np.array([bounds[0],bounds[1],bounds[4]],float),np.array([bounds[2],bounds[3],bounds[5]],float))
    tree=BVHTree.FromPolygons(V.tolist(),F.tolist(),all_triangles=True);sc=bpy.context.scene;dg=bpy.context.evaluated_depsgraph_get()
    span=float(np.linalg.norm(hi-lo))+20;Z=np.array([0,0,1.])
    views=dict(top=(2,0,1,1),south=(1,0,2,-1),north=(1,0,2,1),west=(0,1,2,-1),east=(0,1,2,1));res={};raw={}
    for n,(k,i,j,s) in views.items():
        A=np.arange(lo[i]+step/2,hi[i],step);B=np.arange(lo[j]+step/2,hi[j],step);M=np.full((len(B),len(A)),np.nan);S=M.copy();dr=np.zeros(3);dr[k]=-s;dv=Vector(dr);start=hi[k]+10 if s>0 else lo[k]-10;reach=(hi[k]-lo[k])+10
        for b,q in enumerate(B):
            for a,p in enumerate(A):
                o=np.zeros(3);o[k],o[i],o[j]=start,p,q;o=Vector(o);h=sc.ray_cast(dg,o,dv,distance=reach)
                if h[0]: M[b,a]=s*h[1][k]
                h=tree.ray_cast(o,dv,reach)
                if h[0] is not None: S[b,a]=s*h[0][k]
        D=M-S;v=D[np.isfinite(D)];both=len(v);mo,so=int((np.isfinite(M)&~np.isfinite(S)).sum()),int((np.isfinite(S)&~np.isfinite(M)).sum())
        res[n]=dict(rays=both,median_signed=round(float(np.median(v)),3),median_abs=round(float(np.median(abs(v))),3),p90_abs=round(float(np.percentile(abs(v),90)),3),share_over_2m=round(float((abs(v)>2).mean()),3),model_only=mo,survey_only=so) if both else dict(rays=0,model_only=mo,survey_only=so)
        raw[n]=D;raw[n+'_a']=A;raw[n+'_b']=B
    out=Path(out);out.mkdir(parents=True,exist_ok=True);np.savez_compressed(out/'survey-diff.npz',**raw)
    f=bpy.data.filepath;rep=dict(scene_sha256=hashlib.sha256(Path(f).read_bytes()).hexdigest() if f else None,step=step,lo=lo.tolist(),hi=hi.tolist(),views=res);(out/'survey.json').write_text(json.dumps(rep,indent=1))
    try:
        import matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
        g,ax=plt.subplots(2,3,figsize=(17,11))
        for x,n in zip(ax.flat,views):
            A,B=raw[n+'_a'],raw[n+'_b'];m=x.imshow(raw[n],origin='lower',extent=(A[0],A[-1],B[0],B[-1]),cmap='RdBu',vmin=-1.5,vmax=1.5);x.set_title(f"{n}: median {res[n].get('median_signed')} m, p90 {res[n].get('p90_abs')} m")
        ax.flat[-1].axis('off');g.colorbar(m,ax=ax.flat[-1],label='model minus survey, m');g.tight_layout();g.savefig(out/'survey-diff.png',dpi=75);plt.close(g)
    except ImportError: print('matplotlib missing, no heat map')
    for n,r in res.items(): print(n,r)
    return rep
if __name__=='__main__':
    a=sys.argv[sys.argv.index('--')+1:];n=list(map(float,a[2:]))
    if len(n) not in(0,1,7): raise SystemExit(__doc__)
    run(a[0],a[1],n[0] if n else .25,n[1:] or None)
