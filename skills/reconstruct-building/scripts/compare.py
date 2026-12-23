"""Photo and render side by side at the same crop. Needs OpenCV.
  compare.py out.jpg photo.jpg render.png [--crop x0 y0 x1 y1] [--width 940]      crop in fractions
Look at the whole frame, then at every crop that holds text, a corner, a contact or a face."""
import argparse
def sheet(out,photo,render,crop=(0,0,1,1),width=940):
    import cv2,numpy as np
    I=[]
    for f in(photo,render):
        i=cv2.imread(f)
        if i is None: raise FileNotFoundError(f)
        I.append(i)
    a,b=[i.shape[1]/i.shape[0] for i in I]
    if abs(a/b-1)>.01: raise ValueError(f'Aspect differs, {a:.3f} and {b:.3f}. Pad or crop to one frame first')
    P=[]
    for i in I:
        H,W=i.shape[:2];j=i[int(crop[1]*H):int(crop[3]*H),int(crop[0]*W):int(crop[2]*W)];k=width/j.shape[1];P.append(cv2.resize(j,None,fx=k,fy=k,interpolation=cv2.INTER_AREA if k<1 else cv2.INTER_CUBIC))
    h=min(p.shape[0] for p in P)
    if not cv2.imwrite(out,np.hstack([P[0][:h],np.full((h,8,3),255,np.uint8),P[1][:h]]),[1,92]): raise OSError(out)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter);p.add_argument('out');p.add_argument('photo');p.add_argument('render');p.add_argument('--crop',nargs=4,type=float,default=(0,0,1,1));p.add_argument('--width',type=int,default=940)
    a=p.parse_args();sheet(a.out,a.photo,a.render,a.crop,a.width);print(a.out)
