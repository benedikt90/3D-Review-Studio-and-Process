"""Compare frozen source paths against reference and same-camera model renders."""
import json,sys
from pathlib import Path
import cv2 as cv
import numpy as np

def measure(manifest):
    file=Path(manifest)
    reports=[]
    for v in json.loads(file.read_text()):
        if not (v.get('registered') and v.get('paths')):continue
        aspect=None
        def edges(key):
            nonlocal aspect
            p=file.parent/v[key]
            a=cv.imread(str(p),cv.IMREAD_GRAYSCALE)
            if a is None:raise ValueError(str(p))
            h,w=a.shape
            if aspect is None:aspect=w/h
            if abs(w/h/aspect-1)>.002:raise ValueError('Match render and plate aspect ratios')
            size=(1120,round(1120/aspect))
            gray=cv.resize(a,size,interpolation=cv.INTER_AREA)
            edge=cv.Canny(cv.GaussianBlur(gray,(5,5),1.),37,91)
            if not np.any(edge):raise ValueError('No edges in '+str(p))
            return cv.distanceTransform(255-edge,cv.DIST_L2,5)
        ref=edges('crop' if v.get('crop') else 'photo')
        mask=np.zeros(ref.shape,np.uint8)
        cv.polylines(mask,[np.int32(np.array(p)*ref.shape[::-1]) for p in v['paths']],False,255,1)
        active=(mask>0)&(ref<=3)
        count=int(active.sum())
        if not count:raise ValueError('No supported trace samples in '+v['title'])
        row=dict(title=v['title'],samples=count,trace_pixels=int((mask>0).sum()))
        for side in ('before','after'):
            if not v.get(side):continue
            d=edges(side)[active]
            row[side]=dict(within5=round(100*float((d<=5).mean()),1),median=round(float(np.median(d)),2),p90=round(float(np.percentile(d,90)),2))
        if 'before' in row:
            a,b=row['before'],row['after']
            row['inspect_regression']=b['within5']<a['within5'] or b['p90']>a['p90'] or b['median']>a['median']
        reports.append(row)
    if not reports:raise ValueError('Provide registered views with paths')
    return reports
if __name__=='__main__':
    print(json.dumps(measure(sys.argv[1]),indent=2))
