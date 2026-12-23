"""Extract untextured survey geometry for a small site from Zürich's 2025 3D Tiles ZIP."""
import argparse, hashlib, io, math, posixpath, zipfile
from pathlib import Path
import json,struct
import numpy as np
import pyproj

URL = 'https://www.ogd.stadt-zuerich.ch/geoportal_data_static/3D-Mesh_2025_Stadt_Zuerich_3dtiles.zip'

class Ranges(io.RawIOBase):
    """Bounded, read-only, seekable source. Refuse a full download or a changed object."""
    def __init__(self):
        import requests
        self.http = requests.Session()
        self.http.headers.update({'Accept-Encoding':'identity'})
        with self.http.head(URL, timeout=30) as r:
            r.raise_for_status()
            self.size = int(r.headers['Content-Length'])
            self.etag = r.headers['ETag']
        self.pos = self.start = self.total = 0
        self.block = b''
        self.ahead = 4096

    def seekable(self): return True
    def tell(self): return self.pos
    def seek(self, n, whence=0):
        p = (0,self.pos,self.size)[whence] + n
        if p < 0: raise OSError('Negative position')
        self.pos = p
        return p

    def read(self, n=-1):
        p = self.pos
        end = min(self.size, p+n) if n >= 0 else self.size
        if end <= p: return b''
        if p<self.start or end>self.start+len(self.block):
            stop = min(self.size, max(end, p+self.ahead))
            self.total += stop-p
            if self.total>160_000_000: raise ValueError('Range budget exceeded. Use a smaller site or local archive.')
            headers={'Range':f'bytes={p}-{stop-1}', 'If-Match':self.etag}
            with self.http.get(URL, headers=headers, stream=True, timeout=60) as r:
                expected=f'bytes {p}-{stop-1}/{self.size}'
                if (r.status_code!=206 or r.headers.get('Content-Range')!=expected
                    or r.headers.get('ETag')!=self.etag):
                    raise OSError('Need a stable archive with byte ranges')
                self.block = r.raw.read(stop-p+1)
                if len(self.block)!=stop-p: raise OSError('Range length mismatch')
                self.start=p
        self.pos=end
        return self.block[p-self.start:end-self.start]

    def close(self):
        self.http.close()
        super().close()

def selected(read, roots, bounds):
    """Intersect WGS84 regions and follow external tilesets to the finest available tiles."""
    corners=pyproj.Transformer.from_crs(2056,4326,always_xy=True).transform_bounds(*bounds)
    west,south,east,north=map(math.radians,corners)
    seen=set()
    def visit(path):
        if path in seen: return
        seen.add(path)
        if len(seen)>96: raise ValueError('Too many index files')
        doc=json.loads(read(path))
        if doc['asset'].get('gltfUpAxis','Y')!='Y': raise ValueError('Unexpected glTF axis')
        def walk(n):
            l,b,r,t,_,_=n['boundingVolume']['region']
            if l>east or r<west or b>north or t<south: return
            if 'transform' in n: raise ValueError('Unsupported tile transform')
            if n.get('children'):
                for child in n['children']: yield from walk(child)
            elif 'content' in n:
                c=n['content']
                name=posixpath.normpath(posixpath.join(posixpath.dirname(path),c.get('uri') or c['url']))
                if name.endswith('.json'): yield from visit(name)
                elif name.endswith('.b3dm'): yield name
                else: raise ValueError('Unsupported tile format')
        yield from walk(doc['root'])
    return sorted(set(k for root in roots for k in visit(root)))

def geometry(data):
    """Read the uncompressed single-mesh profile used by Zürich 2025."""
    def require(ok):
        if not ok: raise ValueError("Unsupported b3dm/glTF layout, use a full 3D Tiles reader")
    require(data[:4]==b'b3dm' and struct.unpack_from('<II',data,4)==(1,len(data)))
    a,b,c,d=struct.unpack_from('<IIII',data,12)
    require(b==c==d==0 and json.loads(data[28:28+a])=={'BATCH_LENGTH':0})
    start=28+a
    require(data[start:start+4]==b'glTF' and struct.unpack_from('<I',data,start+4)[0]==2)
    j=start+20
    end=j+struct.unpack_from('<I',data,start+12)[0]
    m=json.loads(data[j:end])
    require(data[end+4:end+8]==b'BIN\0' and len(m['nodes'])==2 and len(m['meshes'])==1)
    leaf,parent=m['nodes']
    require(leaf.get('mesh')==0 and parent['children']==[0] and set(leaf)<={'mesh','name'})
    M=np.array(parent['matrix']).reshape(4,4).T
    def get(i,n,kind,fmt):
        acc=m['accessors'][i]
        v=m['bufferViews'][acc['bufferView']]
        require(v['buffer']==0 and 'byteStride' not in v and acc['componentType']==kind and 'sparse' not in acc)
        pos=end+8+v.get('byteOffset',0)+acc.get('byteOffset',0)
        return np.frombuffer(data,dtype=fmt,count=n*acc['count'],offset=pos).reshape(-1,3)
    verts,faces=[],[]
    for p in m['meshes'][0]['primitives']:
        require(p.get('mode',4)==4)
        v=get(p['attributes']['POSITION'],3,5126,'<f4')
        kind=m['accessors'][p['indices']]['componentType']
        f=get(p['indices'],1,kind,{5121:'u1',5123:'<u2',5125:'<u4'}[kind]).astype(np.int64)
        require(f.max()<len(v))
        faces.append(f+sum(map(len,verts)))
        verts.append(v)
    xyz=np.vstack(verts)@M[:3,:3].T+M[:3,3]
    return np.column_stack((xyz[:,0],-xyz[:,2],xyz[:,1])),np.vstack(faces)
def swiss(xyz):
    t=pyproj.Transformer.from_crs(4978,'EPSG:2056+5728',always_xy=True,allow_ballpark=False,only_best=True)
    return np.column_stack(t.transform(*xyz.T,errcheck=True))

def heights(points, faces, e, n):
    """Return every level along the vertical, including roofs and overhangs."""
    a,b,c=points[faces].transpose(1,0,2)
    ab,ac=b-a,c-a
    def cross(x,y): return x[...,0]*y[...,1]-y[...,0]*x[...,1]
    with np.errstate(divide='ignore', invalid='ignore'):
        d=(e,n)-a[:,:2]
        u=cross(d,ac)/cross(ab,ac)
        v=cross(ab,d)/cross(ab,ac)
        z=a[:,2]+ab[:,2]*u+ac[:,2]*v
        return sorted(set(z[(u>=0)&(v>=0)&(u+v<=1)].round(3).tolist()))

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('output', type=Path)
    p.add_argument('--bounds', nargs=4, type=float, required=True, metavar=('Emin','Nmin','Emax','Nmax'))
    p.add_argument('--probe', nargs=2, type=float, action='append', default=[])
    p.add_argument('--grid-dir', type=Path)
    src=p.add_mutually_exclusive_group(required=True)
    src.add_argument('--archive',type=Path)
    src.add_argument('--remote',action='store_true')
    args=p.parse_args()
    if args.output.exists(): p.error('Use a fresh output path')
    w,s,e,n=args.bounds
    if not (0<e-w<=350 and 0<n-s<=350): p.error('Use a positive site extent up to 350 m per axis')
    if any(not (w<=x<=e and s<=y<=n) for x,y in args.probe): p.error('Probe outside site')
    if args.grid_dir: pyproj.datadir.append_data_dir(str(args.grid_dir.resolve()))
    swiss(np.array([[4280145.,643231.,4669702.]]))  # fail before transfer if no height grid
    vertices,faces,records=[],[],[]
    with (Ranges() if args.remote else args.archive.open('rb')) as archive, zipfile.ZipFile(archive) as z:
        def read(k):
            info=z.getinfo(k)
            if info.file_size>32_000_000: raise ValueError('Unexpectedly large member')
            if args.remote: archive.ahead=info.compress_size+1024
            return z.read(info)
        roots=sorted(k for k in z.namelist() if k.endswith('/tileset.json'))
        keys=selected(read,roots,args.bounds)
        if not keys or len(keys)>512: raise ValueError('No coverage or too many tiles')
        print('Selected',len(keys),'tiles',flush=True)
        for k in keys:
            data=read(k)
            v,f=geometry(data)
            faces.append(f+sum(map(len,vertices)))
            vertices.append(v)
            records.append(dict(tile=k,sha256=hashlib.sha256(data).hexdigest(),vertices=len(v),faces=len(f)))
        if args.remote: print('Range bytes',archive.total)
        meta=dict(source=URL if args.remote else args.archive.name,etag=getattr(archive,'etag',None),
                  crs='EPSG:2056+5728',bounds=args.bounds,tiles=records)
    points=swiss(np.vstack(vertices))
    triangles=np.vstack(faces)
    meta['probes']=[dict(easting=x,northing=y,levels=heights(points,triangles,x,y)) for x,y in args.probe]
    print('Vertices',len(points),'triangles',len(triangles),meta['probes'])
    with args.output.open('xb') as out:
        np.savez_compressed(out,xyz=points,faces=triangles,metadata=json.dumps(meta))

if __name__=='__main__': main()
