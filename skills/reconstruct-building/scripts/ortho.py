"""Read metres off registered photographs. Needs NumPy and OpenCV.

cameras.json: {"front":{"photo":"front.jpg","w":1480,"h":1000,"f":3323,"cx":770,"cy":627,"M":[4x4]}}
w, h, f, cx, cy share one pixel scale, which may differ from the file size at the same aspect.
M is camera to world, camera looking along -Z with Y up (Blender). Photo paths are relative to the JSON.

  plane      rectify one facade plane with a metric grid
             ortho.py plane cameras.json front out.png --origin -20 4.6 0 --along 1 0 --size 40 22 --ppm 50
  locate     intersect rays from two or more views, for lamps, statues and poles
             ortho.py locate cameras.json front:812,440 lake:301,522
  onplane    where one ray meets a known plane:  ortho.py onplane cameras.json front:812,440 --z 2.8
  pose       viewing position of each camera. A camera below grade is a wrong fit, whatever its residual

Pixels are given at the photo's own size, or at any preview width through --width. Grid lines hold
only for features lying in the chosen plane. A cornice in front of it reads too high and too wide.
"""
import argparse,json
from pathlib import Path
import numpy as np
def load(path):
    C=json.loads(Path(path).read_text())
    for c in C.values(): c['photo']=str(Path(path).resolve().parent/c['photo'])
    return C
def project(c,X):
    M=np.array(c['M'],float);q=(np.atleast_2d(np.asarray(X,float))-M[:3,3])@M[:3,:3]
    if (q[:,2]>=0).any(): raise ValueError('Point behind the camera')
    return np.c_[c['cx']-c['f']*q[:,0]/q[:,2],c['cy']+c['f']*q[:,1]/q[:,2]]
def ray(c,u,v):
    M=np.array(c['M'],float);d=M[:3,:3]@np.array([(u-c['cx'])/c['f'],-(v-c['cy'])/c['f'],-1.]);return M[:3,3],d/np.linalg.norm(d)
def nearest(rays):
    "least-squares point and its miss distance to every ray"
    A=np.zeros((3,3));b=np.zeros(3)
    for p,d in rays: Q=np.eye(3)-np.outer(d,d);A+=Q;b+=Q@p
    if np.linalg.cond(A)>1e6: raise ValueError('Rays nearly parallel. Use a view from another side')
    x=np.linalg.solve(A,b);return x,[float(np.linalg.norm(np.cross(x-p,d))) for p,d in rays]
def rectify(c,origin,along,w,h,ppm):
    import cv2
    img=cv2.imread(c['photo'])
    if img is None: raise FileNotFoundError(c['photo'])
    k=img.shape[1]/c['w']
    if abs(img.shape[0]/k-c['h'])>.01*c['h']: raise ValueError('Photo and camera aspect differ')
    o=np.array(origin,float);u=np.r_[np.array(along,float)/np.linalg.norm(along),0];z=np.array([0,0,1.]);st=[(0,0),(w,0),(w,h),(0,h)]
    src=(project(c,[o+s*u+t*z for s,t in st])*k).astype(np.float32);dst=np.float32([(s*ppm,(h-t)*ppm) for s,t in st])
    return cv2.warpPerspective(img,cv2.getPerspectiveTransform(src,dst),(round(w*ppm),round(h*ppm)))
def grid(img,s0,z0,ppm):
    import cv2
    H,W=img.shape[:2];img=img.copy()
    for a in np.arange(np.ceil(s0),s0+W/ppm):
        x=int((a-s0)*ppm);cv2.line(img,(x,0),(x,H),(0,0,230) if a%5==0 else (0,150,255),1);cv2.putText(img,f'{a:g}',(x+2,12),0,.42,(0,0,200),1)
    for a in np.arange(np.ceil(z0),z0+H/ppm):
        y=int(H-(a-z0)*ppm);cv2.line(img,(0,y),(W,y),(230,0,0) if a%5==0 else (255,150,0),1);cv2.putText(img,f'{a:g}',(2,y-3),0,.42,(200,0,0),1)
    return img
def main():
    p=argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter);p.add_argument('mode',choices=['plane','locate','onplane','pose']);p.add_argument('cameras');p.add_argument('items',nargs='*')
    p.add_argument('--origin',nargs=3,type=float);p.add_argument('--along',nargs=2,type=float);p.add_argument('--size',nargs=2,type=float);p.add_argument('--ppm',type=float,default=50);p.add_argument('--start',type=float,help='grid label at the left edge')
    p.add_argument('--width',type=float);p.add_argument('--x',type=float);p.add_argument('--y',type=float);p.add_argument('--z',type=float);a=p.parse_args();C=load(a.cameras)
    def pixel(s):
        n,uv=s.split(':');u,v=map(float,uv.split(','));c=C[n]
        if a.width: W=a.width
        else:
            import cv2
            W=cv2.imread(c['photo']).shape[1]
        return ray(c,u*c['w']/W,v*c['w']/W)
    if a.mode=='pose':
        for n,c in C.items(): print(n,np.round(np.array(c['M'])[:3,3],2).tolist())
    elif a.mode=='plane':
        import cv2
        n,out=a.items;s0=a.start if a.start is not None else float(np.dot(a.origin[:2],np.array(a.along)/np.linalg.norm(a.along)))
        if not cv2.imwrite(out,grid(rectify(C[n],a.origin,a.along,*a.size,a.ppm),s0,a.origin[2],a.ppm)): raise OSError(out)
        print(out)
    elif a.mode=='locate':
        x,miss=nearest([pixel(s) for s in a.items]);print(json.dumps(dict(point=np.round(x,3).tolist(),miss_m=np.round(miss,3).tolist())))
    else:
        o,d=pixel(a.items[0]);k,v=[(i,q) for i,q in enumerate((a.x,a.y,a.z)) if q is not None][0];t=(v-o[k])/d[k]
        if t<=0: raise ValueError('Plane is behind the camera')
        print(json.dumps(dict(point=np.round(o+d*t,3).tolist(),grazing_deg=round(float(np.degrees(np.arcsin(abs(d[k])))),1))))
if __name__=='__main__': main()
