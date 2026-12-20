"""Estimate a perspective camera from 3D controls or a metric plane from 2D controls."""
import json, sys
from pathlib import Path
import cv2 as cv
import numpy as np

def solve(data):
    rows=np.array(data['fit'],dtype=float)
    tests=np.array(data.get('test',[]),dtype=float)
    out={}
    if not np.isfinite(rows).all(): raise ValueError("Invalid control")
    if data['mode']=='plane':
        if rows.shape[1]!=4 or len(rows)<4:raise ValueError('Need four or more X Z u v rows')
        h,_=cv.findHomography(rows[:,:2],rows[:,2:],0)
        if h is None or np.linalg.matrix_rank(h)!=3:raise ValueError("Degenerate control layout")
        out['metres_to_pixels']=h.tolist();out['pixels_to_metres']=np.linalg.inv(h).tolist()
        def project(p):return cv.perspectiveTransform(p[:,None,:].copy(),h)[:,0,:]
    elif data['mode']=='camera':
        if rows.shape[1]!=5 or len(rows)<6 or np.linalg.matrix_rank(rows[:,:3]-rows[0,:3])<3:
            raise ValueError("Spread six or more XYZ u v controls over multiple depths")
        f,cx,cy=data['intrinsics']
        K=np.array([[f,0,cx],[0,f,cy],[0,0,1]],float)
        if f<=0:raise ValueError('Use focal length in pixels')
        ok,r,t=cv.solvePnP(rows[:,:3].copy(),rows[:,3:].copy(),K,None,flags=cv.SOLVEPNP_ITERATIVE)
        if not ok:raise ValueError("PnP failed")
        R=cv.Rodrigues(r)[0];M=np.eye(4)
        M[:3,:3]=R.T@np.diag([1,-1,-1]);M[:3,3]=(-R.T@t).ravel()
        out['blender_matrix_world']=M.tolist()
        def project(p):
            if np.min((p@R.T+t.ravel())[:,2])<=0:raise ValueError("Control behind camera")
            return cv.projectPoints(p.copy(),r,t,K,None)[0][:,0,:]
    else:raise ValueError('Choose plane or camera')
    for key,a in [('fit',rows),('test',tests)]:
        if not len(a):
            out[key]='No independent check';continue
        delta=project(a[:,:-2])-a[:,-2:]
        d=np.linalg.norm(delta,axis=1)
        out[key]={'residual_xy_px':delta.round(3).tolist(),'median_px':float(np.median(d)),'p90_px':float(np.percentile(d,90)),'max_px':float(d.max())}
    return out
if __name__=='__main__':
    print(json.dumps(solve(json.loads(Path(sys.argv[1]).read_text())),indent=2,allow_nan=False))
