"""Optional geometry kit for coursed, moulded and repeated architecture. Metres, Z up.

Author every element on a front wall: x right, y into the building, z up, wall face at y=0.
at(frame(origin, direction)) places it on any elevation. Nothing here knows your building.
Trace profiles, spacings and counts from evidence. The built-in profiles are examples only.

  with at(frame((0,0),(1,0)),'south'):  rustic('ground',0,8,0,4,[],[hole])
  to_scene()                             # or export() for arrays
"""
import numpy as np, math
from contextlib import contextmanager
from shapely.geometry import Polygon, box as sbox, MultiPolygon, GeometryCollection
from shapely.ops import unary_union
from shapely import affinity
import mapbox_earcut as earcut
pi=math.pi
MESH={}; OPEN=[]; STACK=[np.eye(4)]; PREFIX=['']
rng=np.random.default_rng(1891)
def frame(o,u):
    "u = plan direction along the wall seen from outside, left to right"
    u=np.array([u[0],u[1],0.])/math.hypot(*u[:2]); inn=np.array([-u[1],u[0],0.])
    M=np.eye(4);M[:3,0]=u;M[:3,1]=inn;M[:3,3]=[o[0],o[1],o[2] if len(o)>2 else 0];return M
def move(x=0,y=0,z=0,s=1,rz=0,mx=False):
    M=np.eye(4);c,q=math.cos(rz),math.sin(rz);M[:3,:3]=np.array([[c,-q,0],[q,c,0],[0,0,1]])@np.diag([-s if mx else s,s,s] if np.isscalar(s) else s)
    M[:3,3]=[x,y,z];return M
@contextmanager
def at(M,prefix=None):
    STACK.append(STACK[-1]@M)
    if prefix is not None: PREFIX.append(prefix)
    try: yield
    finally:
        STACK.pop()
        if prefix is not None: PREFIX.pop()
def add(name,mat,V,F,seed=None):
    V=np.asarray(V,float)
    if len(V)==0 or len(F)==0: return
    M=STACK[-1];W=V@M[:3,:3].T+M[:3,3]
    if np.linalg.det(M[:3,:3])<0: F=[tuple(reversed(f)) for f in F] if not isinstance(F,np.ndarray) else F[:,::-1]
    k=((PREFIX[-1]+' ' if PREFIX[-1] else '')+name,mat)
    MESH.setdefault(k,[]).append((W,F,float(rng.random()) if seed is None else seed))
def grid(P,cu=False,cv=False,flip=False):
    "P[i,j] points -> verts, quads"
    n,m=P.shape[:2];i,j=np.meshgrid(np.arange(n if cu else n-1),np.arange(m if cv else m-1),indexing='ij');i=i.ravel();j=j.ravel()
    a=i*m+j;b=((i+1)%n)*m+j;c=((i+1)%n)*m+(j+1)%m;d=i*m+(j+1)%m
    F=np.c_[a,b,c,d]
    return P.reshape(-1,3),F[:,::-1] if flip else F
def box(name,mat,x0,x1,y0,y1,z0,z1,skip='',bev=0,seed=None):
    if bev:
        b=min(bev,(x1-x0)/3,(z1-z0)/3)
        # front arrises softened, back open
        A=[(x0,y1,z0),(x1,y1,z0),(x1,y1,z1),(x0,y1,z1)];B=[(x0,y0+b,z0),(x1,y0+b,z0),(x1,y0+b,z1),(x0,y0+b,z1)]
        C=[(x0+b,y0,z0+b),(x1-b,y0,z0+b),(x1-b,y0,z1-b),(x0+b,y0,z1-b)]
        V=A+B+C;F=[(8,9,10,11)]
        for k in range(4):
            q=(k+1)%4;F+=[(4+k,4+q,8+q,8+k),(k,q,4+q,4+k)]
        if 'b' not in skip:F.append((3,2,1,0))
        add(name,mat,V,F,seed);return
    V=[(x,y,z) for z in(z0,z1) for y in(y0,y1) for x in(x0,x1)]
    f={'f':(0,1,5,4),'b':(3,2,6,7),'l':(2,0,4,6),'r':(1,3,7,5),'d':(2,3,1,0),'u':(4,5,7,6)}
    add(name,mat,V,[v for k,v in f.items() if k not in skip],seed)
def polys(g):
    if g.is_empty: return []
    if isinstance(g,Polygon): return [g] if g.area>1e-6 else []
    return [p for q in getattr(g,'geoms',[]) for p in polys(q)]
def tri(p):
    p=p if p.exterior.is_ccw else Polygon(p.exterior.coords[::-1],[r.coords for r in p.interiors])
    R=[np.array(p.exterior.coords)[:-1]]+[np.array(r.coords)[:-1] for r in p.interiors]
    V=np.concatenate(R).astype(np.float64);e=np.cumsum([len(r) for r in R]).astype(np.uint32)
    return V,earcut.triangulate_float64(V,e).reshape(-1,3),R
def prism(name,mat,g,y0,y1,front=True,back=False,sides=True,seed=None,plane='xz'):
    "extrude shapely polygon (x,z) from y0 (outside) to y1"
    for p in polys(g):
        V,T,R=tri(p);A=np.c_[V[:,0],np.full(len(V),y0),V[:,1]];B=A.copy();B[:,1]=y1
        F=[]
        ar=lambda t:(V[t[1]]-V[t[0]])[0]*(V[t[2]]-V[t[0]])[1]-(V[t[1]]-V[t[0]])[1]*(V[t[2]]-V[t[0]])[0]
        T=[tuple(t) if ar(t)>0 else tuple(t[::-1]) for t in T.astype(int)]
        n=len(V)
        if front:F+=T
        if back:F+=[tuple(n+i for i in t[::-1]) for t in T]
        if sides:
            s=0
            for k,r in enumerate(R):
                m=len(r);ccw=Polygon(r).exterior.is_ccw
                for i in range(m):
                    a,b=s+i,s+(i+1)%m
                    q=(a,a+n,b+n,b)
                    F.append(q if (ccw if k==0 else not ccw) == (k==0) or k>0 and not ccw else q[::-1])
                s+=m
        W=np.r_[A,B]
        if plane=='xy': W=W[:,[0,2,1]];F=[f[::-1] for f in F]  # polygon in plan, y0/y1 are heights
        add(name,mat,W,F,seed)
def slab(name,mat,g,z0,z1,top=True,bottom=False,sides=True,seed=None):
    for p in polys(g):
        V,T,R=tri(p);n=len(V);lo=np.c_[V,np.full(n,z0)];hi=np.c_[V,np.full(n,z1)];F=[]
        T=[tuple(int(i) for i in t) for t in T]
        T=[t if np.cross(np.r_[V[t[1]]-V[t[0]],0],np.r_[V[t[2]]-V[t[0]],0])[2]>0 else t[::-1] for t in T]
        if top:F+=[tuple(n+i for i in t) for t in T]
        if bottom:F+=[t[::-1] for t in T]
        if sides:
            s=0
            for r in R:
                m=len(r)
                for i in range(m):
                    a,b=s+i,s+(i+1)%m;F.append((a,b,b+n,a+n))
                s+=m
        add(name,mat,np.r_[lo,hi],F,seed)
def revolve(name,mat,prof,c=(0,0,0),n=24,a0=0,a1=2*pi,seed=None,sq=None):
    full=abs(a1-a0-2*pi)<1e-6;a=np.linspace(a0,a1,n+(not full),endpoint=not full);p=np.array(prof,float)
    P=np.stack([np.outer(np.cos(a),p[:,0]),np.outer(np.sin(a),p[:,0]),np.tile(p[:,1],(len(a),1))],-1)+np.array(c)
    V,F=grid(P,cu=full);add(name,mat,V,F,seed)
def revolve_y(name,mat,prof,c,n=32,a0=0,a1=2*pi,seed=None):
    "profile (r, y) about a horizontal axis normal to the wall"
    full=abs(a1-a0-2*pi)<1e-6;a=np.linspace(a0,a1,n+(not full),endpoint=not full);p=np.array(prof,float)
    P=np.stack([np.outer(np.cos(a),p[:,0]),np.tile(p[:,1],(len(a),1)),np.outer(np.sin(a),p[:,0])],-1)+np.array(c)
    V,F=grid(P,cu=full,flip=True);add(name,mat,V,F,seed)
def offsets(P,closed,side):
    P=np.asarray(P,float);n=len(P);N=np.zeros((n,2))
    d=np.roll(P,-1,0)-P;d/=np.linalg.norm(d,axis=1)[:,None]+1e-15
    nn=np.c_[d[:,1],-d[:,0]]*side
    for i in range(n):
        a=nn[i-1] if (closed or i>0) else nn[i];b=nn[i] if (closed or i<n-1) else nn[i-1]
        m=a+b;m/=np.linalg.norm(m)+1e-12;N[i]=m/max(.25,m@a)
    return N
def sweep_plan(name,mat,path,prof,closed=False,seed=None,caps=False):
    "outside is right of travel. prof (out,z) from bottom to top"
    P=np.asarray(path,float);N=offsets(P,closed,1);q=np.array(prof,float)
    G=np.stack([P[:,None,0]+N[:,None,0]*q[None,:,0],P[:,None,1]+N[:,None,1]*q[None,:,0],np.tile(q[:,1],(len(P),1))],-1)
    V,F=grid(G,cu=closed);add(name,mat,V,F,seed)
    if caps and not closed:
        T=earcut.triangulate_float64(q,np.array([len(q)],np.uint32)).reshape(-1,3)
        for e in(0,-1): add(name,mat,G[e],[tuple(int(i) for i in t) for t in T],seed)
def sweep_wall(name,mat,path,prof,closed=False,seed=None,caps=True):
    "path (x,z) clockwise around an opening; prof (outward, y)"
    P=np.asarray(path,float);N=offsets(P,closed,-1);q=np.array(prof,float)
    G=np.stack([P[:,None,0]+N[:,None,0]*q[None,:,0],np.tile(q[:,1],(len(P),1)),P[:,None,1]+N[:,None,1]*q[None,:,0]],-1)
    V,F=grid(G,cu=closed);add(name,mat,V,F,seed)
    if caps and not closed:
        T=earcut.triangulate_float64(q,np.array([len(q)],np.uint32)).reshape(-1,3)
        for e in(0,-1): add(name,mat,G[e],[tuple(int(i) for i in t) for t in T],seed)
def tube(name,mat,pts,r,n=8,closed=False,seed=None,caps=True):
    P=np.asarray(pts,float);m=len(P);r=np.broadcast_to(np.asarray(r,float),(m,))
    t=np.gradient(P,axis=0) if not closed else np.roll(P,-1,0)-np.roll(P,1,0);t/=np.linalg.norm(t,axis=1)[:,None]+1e-12
    u=np.cross(t[0],[0,0,1]);u=u if np.linalg.norm(u)>.1 else np.cross(t[0],[0,1,0]);u/=np.linalg.norm(u);G=[]
    for i in range(m):
        u=u-t[i]*(u@t[i]);u/=np.linalg.norm(u);w=np.cross(t[i],u);a=np.arange(n)*2*pi/n
        G.append(P[i]+r[i]*(np.outer(np.cos(a),u)+np.outer(np.sin(a),w)))
    V,F=grid(np.array(G),cu=closed,cv=True);F=[tuple(f) for f in F]
    if caps and not closed:F+=[tuple(range(n))[::-1],tuple((m-1)*n+i for i in range(n))]
    add(name,mat,V,F,seed)
def ellipsoid(name,mat,c,r,n=12,R=None,seed=None):
    n=max(n,10)
    a=np.linspace(0,2*pi,n,endpoint=False);b=np.linspace(-pi/2,pi/2,max(7,n//2+1))
    P=np.stack([np.outer(np.cos(a),np.cos(b))*r[0],np.outer(np.sin(a),np.cos(b))*r[1],np.tile(np.sin(b)*r[2],(n,1))],-1)
    if R is not None:P=P@np.asarray(R).T
    V,F=grid(P+np.array(c),cu=True);add(name,mat,V,F,seed)
def arc(cx,cz,r,a0,a1,n):
    a=np.linspace(a0,a1,n);return np.c_[cx+r*np.cos(a),cz+r*np.sin(a)]
def archpath(cx,sill,spring,w,n=20,top=None):
    r=w/2;return np.r_[[[cx-r,sill]],arc(cx,spring,r,pi,0,n),[[cx+r,sill]]]
def archpoly(*a,**k): return Polygon(archpath(*a,**k)).buffer(0)
# ------------------------------------------------------------- noise and rock faces
_h=np.random.default_rng(7).random((64,64,64)).astype(np.float32)
def noise(P):
    P=np.asarray(P);i=np.floor(P).astype(int);f=P-i;f=f*f*(3-2*f);o=0
    for a in(0,1):
        for b in(0,1):
            for c in(0,1):
                o=o+_h[(i[...,0]+a)%64,(i[...,1]+b)%64,(i[...,2]+c)%64]*np.abs(1-a-f[...,0])*np.abs(1-b-f[...,1])*np.abs(1-c-f[...,2])
    return o*2-1
def rockblock(name,mat,x0,x1,z0,z1,cut=None,depth=.075,amp=.032,cell=.115,rough=True,mit=(0,0)):
    "quarry-faced ashlar with a drafted margin; cut is a shapely area to remove"
    j,ch=(.011,.016) if rough else (.005,.009);full=sbox(x0+j,z0+j,x1-j,z1-j);sd=float(rng.random());off=rng.random(3)*50
    def rel(X,Z,D):
        q=np.stack([X*3.1+off[0],Z*4.3+off[1],np.full_like(X,off[2])],-1)
        return -(np.clip((D-.03)/.05,0,1))*(.013+amp*(.55*noise(q)+.45*noise(q*2.7)+.25))
    if cut is None or not cut.intersects(full):
        a,b,c,d=x0+j,x1-j,z0+j,z1-j
        xs=np.r_[a+ch,a+ch+.035,np.linspace(a+ch+.085,b-ch-.085,max(2,int((b-a)/cell))),b-ch-.035,b-ch] if b-a>.3 else np.linspace(a+ch,b-ch,3)
        zs=np.r_[c+ch,c+ch+.03,np.linspace(c+ch+.075,d-ch-.075,3),d-ch-.03,d-ch]
        X,Z=np.meshgrid(xs,zs,indexing='ij');D=np.minimum(np.minimum(X-a-ch,b-ch-X),np.minimum(Z-c-ch,d-ch-Z))
        Y=rel(X,Z,D) if rough else np.zeros_like(X)
        V,F=grid(np.stack([X,Y,Z],-1));F=[tuple(f) for f in F];n=len(V);m=len(zs)
        ring=[i*m for i in range(len(xs))]+[(len(xs)-1)*m+k for k in range(1,m)]+[i*m+m-1 for i in range(len(xs)-2,-1,-1)]+[k for k in range(m-2,0,-1)]
        R=V[ring];E=R.copy();E[:,0]=np.where(R[:,0]<=a+ch+1e-9,a,np.where(R[:,0]>=b-ch-1e-9,b,R[:,0]));E[:,2]=np.where(R[:,2]<=c+ch+1e-9,c,np.where(R[:,2]>=d-ch-1e-9,d,R[:,2]))
        E[:,0]+=np.where(E[:,0]<=a+1e-9,.010*mit[0],0)-np.where(E[:,0]>=b-1e-9,.010*mit[1],0);E1=E.copy();E1[:,1]=ch;E2=E.copy();E2[:,1]=depth;E2[:,0]+=np.where(E[:,0]<=a+.0101,mit[0]*(depth-ch),0)-np.where(E[:,0]>=b-.0101,mit[1]*(depth-ch),0)
        # neighbours of a mitred corner may not lie beyond the mitre, or the bed folds over itself
        E2[:,0]=np.clip(E2[:,0],a+mit[0]*(.010+depth-ch),b-mit[1]*(.010+depth-ch));k=len(ring);W=np.r_[V,E1,E2]
        for i in range(k):
            q=(i+1)%k;F+=[(n+i,n+q,ring[q],ring[i]),(n+k+i,n+k+q,n+q,n+i)]
        add(name,mat,W,F,sd);return
    for p in polys(full.difference(cut.buffer(.002,join_style=2))):
        if p.area<.004: continue
        s=p.buffer(-ch,join_style=2)
        prism(name,mat,p.simplify(.002),ch,depth,seed=sd)
        for q in polys(s):
            Q=q.simplify(.002);prism(name,mat,Q,0,ch+.004,front=False,seed=sd)
            VV=[];FF=[];ix={}
            x=np.arange(Q.bounds[0],Q.bounds[2]+cell,cell);z=np.arange(Q.bounds[1],Q.bounds[3]+.09,.09)
            for a in range(len(x)-1):
                for b in range(len(z)-1):
                    for c in polys(Q.intersection(sbox(x[a],z[b],x[a+1],z[b+1]))):
                        v,t,_=tri(c);loc=[]
                        for w in v:
                            key=(round(w[0],5),round(w[1],5))
                            if key not in ix:ix[key]=len(VV);VV.append(w)
                            loc.append(ix[key])
                        for f in t:
                            A,B,C=v[f[0]],v[f[1]],v[f[2]];s_=(B-A)[0]*(C-A)[1]-(B-A)[1]*(C-A)[0]
                            f=[loc[int(i)] for i in f];FF.append(tuple(f if s_>0 else f[::-1]))
            VV=np.array(VV)
            if not len(VV):continue
            import shapely
            D=shapely.distance(shapely.points(VV),Q.boundary)
            Y=rel(VV[:,0],VV[:,1],D) if rough else np.zeros(len(VV))
            add(name,mat,np.c_[VV[:,0],Y,VV[:,1]],FF,sd)
def leaf(name,mat,c,ang,w,h,curl,seed=None,lean=.12,nu=7,nt=11):
    "acanthus leaf rising from c, facing direction ang in plan"
    nt=16;nu=9;t=np.linspace(0,1,nt);u=np.linspace(-1,1,nu)
    q=np.clip((t-.62)/.38,0,1);out=lean*h*np.minimum(t,.62)/.62*.55+curl*np.sin(q*pi*.78)+.02;up=h*(np.minimum(t,.62)/.62*.80+.20*np.sin(q*pi*.80)-.10*q**3)
    lob=np.abs(np.sin(t*pi*3.5));wd=w/2*np.where(t<.7,.80+.28*t,.996*np.sqrt(np.clip(1-((t-.7)/.32)**2,0,1)))*(.72+.34*lob)
    P=np.zeros((nt,nu,3))
    for i in range(nt):
        rib=.055*w*np.exp(-(u*4.5)**2)-.035*w*np.cos(u*pi*4)*(1-abs(u))-.10*w*np.abs(u)**1.5*lob[i]
        P[i,:,0]=u*wd[i];P[i,:,1]=-(out[i]+.10*w+rib);P[i,:,2]=up[i]-.05*h*np.abs(u)*(1-lob[i])
    a=ang+pi/2;R=np.array([[math.cos(a),-math.sin(a),0],[math.sin(a),math.cos(a),0],[0,0,1]])
    V,F=grid(P@R.T+np.array(c),flip=True);add(name,mat,V,F,seed)
def spiral(name,mat,c,ax,up,r,turns=1.6,th=.25,hand=1,seed=None,n=26,dy=(0,0,0)):
    "volute wound in the plane of ax and up"
    t=np.linspace(0,1,n);a=t*turns*2*pi;R=r*(1-.82*t);ax=np.array(ax,float);up=np.array(up,float)
    P=np.array(c)+np.outer(np.cos(a)*R*hand,ax)+np.outer(np.sin(a)*R,up)
    tube(name,mat,P,r*th*(1-.55*t),10,seed=seed)

# ------------------------------------------------------------- lettering
from pathlib import Path
_F={}
def font(path,w=400):
    from fontTools.ttLib import TTFont
    if (path,w) not in _F:
        f=TTFont(path)
        if 'fvar' in f:
            from fontTools.varLib.instancer import instantiateVariableFont
            f=instantiateVariableFont(f,{a.axisTag:(w if a.axisTag=='wght' else a.defaultValue) for a in f['fvar'].axes})
        _F[path,w]=f
    return _F[path,w]
def glyphs(txt,h,path,w=400,track=.12,n=5):
    "text as shapely area, cap height h, centred on x=0, baseline 0"
    from fontTools.pens.recordingPen import DecomposingRecordingPen
    f=font(path,w);gs=f.getGlyphSet();cm=f.getBestCmap();cap=getattr(f['OS/2'],'sCapHeight',0) or .7*f['head'].unitsPerEm;k=h/cap;x=0;out=[]
    for ch in txt:
        g=cm.get(ord(ch),'space');pen=DecomposingRecordingPen(gs);gs[g].draw(pen);C=[];cur=[]
        for op,a in pen.value:
            if op=='moveTo':cur=[a[0]]
            elif op=='lineTo':cur.append(a[0])
            elif op=='qCurveTo':
                p0=cur[-1];pts=list(a)
                for i in range(len(pts)-1):
                    c=pts[i];e=pts[i+1] if i==len(pts)-2 else ((pts[i][0]+pts[i+1][0])/2,(pts[i][1]+pts[i+1][1])/2)
                    for t in np.linspace(0,1,n+1)[1:]:cur.append(tuple((1-t)**2*p0[j]+2*t*(1-t)*c[j]+t*t*e[j] for j in(0,1)))
                    p0=e
            elif op=='curveTo':
                p0=cur[-1];c1,c2,e=a
                for t in np.linspace(0,1,n+3)[1:]:cur.append(tuple((1-t)**3*p0[j]+3*t*(1-t)**2*c1[j]+3*t*t*(1-t)*c2[j]+t**3*e[j] for j in(0,1)))
            elif op in('closePath','endPath') and len(cur)>2:C.append(cur);cur=[]
        a=Polygon()
        for c in sorted((Polygon(c).buffer(0) for c in C),key=lambda q:-q.area): a=a.symmetric_difference(c) if a.contains(c.representative_point()) else a.union(c)
        if not a.is_empty: out.append(affinity.translate(affinity.scale(a,k,k,origin=(0,0)),x,0))
        x+=gs[g].width*k+track*h
    return affinity.translate(unary_union(out),-(x-track*h)/2,0).simplify(.0008)
def mirrored(): return np.linalg.det(STACK[-1][:3,:3])<0
def incised(name,mat,panel,letters,y=0,d=.02,fill='Gilding'):
    """cut letters into a panel standing at y; fill lies on the pocket floor. Text authored in a
    mirrored frame is flipped back about the panel centre, so a mirrored half never reads backwards"""
    c=panel.centroid
    if mirrored(): letters=affinity.scale(letters,-1,1,origin=(c.x,c.y))
    if not panel.buffer(1e-6).contains(letters): raise ValueError('Letters overrun the panel: '+name)
    L=letters.buffer(0);prism(name,mat,panel.difference(L),y,y+.06);prism(name+' fill',fill,L.buffer(.004),y+d,y+d+.03,sides=False)
# ------------------------------------------------------------- orders, courses, openings
def torus(r,z,h,n=5): return [(r+h/2*math.sin(t)-0,z+h/2-h/2*math.cos(t)) for t in np.linspace(0,pi,n)]

def attic(d,z,h):   # column or pilaster base rising from z, d is the shaft radius or 0 for a path
    return [(d+.10,z)]+torus(d+.075,z+.0,h*.36)+[(d+.05,z+h*.40),(d+.035,z+h*.52),(d+.05,z+h*.62)]+torus(d+.035,z+h*.64,h*.22)+[(d+.02,z+h*.90),(d,z+h)]

def column(name,mat,x,y,z0,z1,r0,r1,base=.3,doric=False,n=28):
    bz=z0+base;b=r0*1.42
    box(name,mat,x-b,x+b,y-b,y+b,z0,z0+base*.33,skip='d')
    t=np.linspace(0,1,9);shaft=[(r0-(r0-r1)*max(0,(u-.25)/.75)**1.6,bz+(z1-bz)*u) for u in t]
    p=[(a,c) for a,c in attic(r0,z0+base*.31,base*.69)]
    if doric:
        k=z1;q=[(r1,k-.40),(r1+.03,k-.385),(r1+.03,k-.36),(r1,k-.345),(r1,k-.24),(r1+.025,k-.225),(r1+.045,k-.20),(r1+.10,k-.15),(r1+.125,k-.11),(r1+.125,k-.09)]
        shaft=[s for s in shaft if s[1]<k-.42]+q;revolve(name,mat,p+shaft,(x,y,0),n,seed=.5);a=r1+.15;box(name,mat,x-a,x+a,y-a,y+a,z1-.095,z1+.01)
    else: revolve(name,mat,p+shaft+[(r1+.03,z1+.01),(r1+.035,z1+.035),(r1,z1+.055)],(x,y,0),n,seed=.5)

def capital(name,mat,path,z0,z1,closed=False):
    "Corinthian capital along a plan path, outside on the right; round shafts pass a polygonal ring"
    h=z1-z0;P=np.asarray(path,float)
    sweep_plan(name,mat,P,[(-.02,z0-.01),(.012,z0),(.02,z0+.1*h),(.035,z0+.45*h),(.07,z0+.70*h),(.13,z0+.86*h),(.10,z0+.88*h)],closed,seed=.5)
    ab=[(.02,z0+.865*h),(.17,z0+.885*h),(.165,z0+.93*h),(.20,z0+.945*h),(.205,z0+1.0*h),(-.02,z0+1.0*h)]
    N=len(P);seg=[(P[i],P[(i+1)%N]) for i in range(N if closed else N-1)]
    if closed:   # round: square abacus with hollow sides
        c=P.mean(0);r=np.linalg.norm(P-c,axis=1).mean();a=r+.235;Q=[]
        for k in range(4):
            q=k*pi/2-pi/4
            for u in np.linspace(-.88,.88,7): 
                e=a*(1-.17*(1-(u/.88)**2));d=np.array([math.sin(q+pi/4),-math.cos(q+pi/4)]);t=np.array([-d[1],d[0]]);Q.append(c+d*e+t*u*a)
        sweep_plan(name,mat,Q,[(-.05,z0+.865*h),(-.03,z0+.885*h),(-.035,z0+.93*h),(0,z0+.945*h),(0,z0+h),(-.3,z0+h)],True,seed=.5)
        for row,(n,ph) in enumerate(((8,0),(8,.5))):
            for i in range(n):
                q=2*pi*(i+ph)/n;leaf(name,mat,(*(c+np.array([math.cos(q),math.sin(q)])*(r+.02+.005*row)),z0+.01),q,2*pi*r/8*1.22,h*(.44 if row==0 else .74),.155,.5,.22)
        for k in range(4):
            q=k*pi/2+pi/4;d=np.array([math.cos(q),math.sin(q)])
            for s in(-1,1):
                t=np.array([-d[1],d[0]])*s;spiral(name,mat,(*(c+d*(r+.155)+t*.045),z0+.775*h),(d[0]*.9+t[0]*.45,d[1]*.9+t[1]*.45,0),(0,0,1),.092,1.7,.30,1,.5)
        return
    sweep_plan(name,mat,P,ab,False,seed=.5)
    for i,(a,b) in enumerate(seg):
        L=np.linalg.norm(b-a);d=(b-a)/L;o=np.array([d[1],-d[0]]);q=math.atan2(o[1],o[0])
        if L<.16: continue
        n=max(1,round(L/.30))
        for row in(0,1):
            m=n+(row==1)
            for k in range(m):
                t=(k+.5)/n if row==0 else k/n;t=min(max(t,.04),.96)
                leaf(name,mat,(*(a+d*L*t+o*(.02+.006*row)),z0+.01),q,L/n*1.12*(1 if 0<k<m-1 or row==0 else .8),h*(.44 if row==0 else .74),.16,.5,.22)
        if L>.32:
            for e,s in((a,-1),(b,1)):
                spiral(name,mat,(*(e+o*.115-d*s*.035),z0+.775*h),(d[0]*s,d[1]*s,0),(0,0,1),.092,1.7,.30,1,.5)

def rhythm(P,closed,pitch,off,f,ends=.12,skip=()):
    P=np.asarray(P,float);N=len(P)
    for i in range(N if closed else N-1):
        if i in skip: continue
        a,b=P[i],P[(i+1)%N];L=np.linalg.norm(b-a);d=(b-a)/L;o=np.array([d[1],-d[0]])
        def turn(j):
            u=P[j]-P[(j-1)%N];v=P[(j+1)%N]-P[j];return u[0]*v[1]-u[1]*v[0]
        e0=off if (closed or i>0) and turn(i)>0 else -off if (closed or i>0) else 0;e1=off if (closed or i<N-2) and turn((i+1)%N)>0 else -off if (closed or i<N-2) else 0
        l0,l1=-e0+ends,L+e1-ends
        if l1-l0<pitch*.5 or L<.7: continue
        n=max(1,round((l1-l0)/pitch))
        for k in range(n+1):
            t=l0+(l1-l0)*k/n;f(a+d*t,d,o)

def block_at(name,mat,p,d,o,w,o0,o1,z0,z1,seed=.5):
    q=[p-d*w/2+o*o0,p+d*w/2+o*o0,p+d*w/2+o*o1,p-d*w/2+o*o1]
    V=[(*c,z) for z in(z0,z1) for c in q];add(name,mat,V,[(3,2,1,0),(1,2,6,5),(2,3,7,6),(3,0,4,7)],seed)

BAL=[(.052,0),(.052,.035),(.036,.05),(.034,.075),(.05,.10),(.066,.16),(.069,.21),(.058,.28),(.036,.36),(.029,.40),(.034,.425),(.046,.445),(.036,.465),(.046,.50),(.05,.515),(.05,.55)]
def balustrade(name,mat,x0,x1,y,z,h=.92,th=.24,posts=(),pw=.5,rail=True,pitch=.215,solid=(),prof=BAL):
    "between x0 and x1, centred on y. posts are centre positions"
    b=.13;r=.155;a=th/2
    if rail:
        box(name,mat,x0,x1,y-a,y+a,z-.01,z+b,skip='d',seed=.5);box(name,mat,x0,x1,y-a+.02,y+a-.02,z+b-.005,z+b+.03,skip='d',seed=.5)
        for zz,q in((0,0),(.045,.03),(.105,.045)): box(name,mat,x0,x1,y-a-q,y+a+q,z+h-r+zz-.002,z+h-r+zz+(.047,.062,.05)[(0,.045,.105).index(zz)],seed=.5)
    P=sorted(posts);edges=[x0]+[v for p in P for v in(p-pw/2,p+pw/2)]+[x1]
    for p in P:
        box(name,mat,p-pw/2,p+pw/2,y-a-.035,y+a+.035,z-.012,z+h-.10,skip='d',seed=.4);box(name,mat,p-pw/2-.05,p+pw/2+.05,y-a-.085,y+a+.085,z+h-.105,z+h+.02,seed=.4)
        box(name,mat,p-pw/2-.02,p+pw/2+.02,y-a-.055,y+a+.055,z-.013,z+.10,skip='d',seed=.4)
    k=(h-b-r)/.55
    for i in range(0,len(edges),2):
        u,v=edges[i],edges[i+1]
        if v-u<.12: continue
        if i//2 in solid: box(name,mat,u-.01,v+.01,y-a+.05,y+a-.05,z+b-.02,z+h-r+.02,seed=.4);continue
        n=max(1,round((v-u)/pitch));
        for j in range(n):
            c=u+(v-u)*(j+.5)/n;revolve(name,mat,[(q,w*k) for q,w in prof],(c,y,z+b),10,seed=.5)
def joinery(name,cx,sill,spring,w,transoms=(),mull=True,y=.27,back='Blind',by=.20,glass='Glass',door=None,rect=False,probe=True,mw=.05):
    "painted frame, bars, thin glass and a blind; the schedule entry feeds the opening audit"
    F='Joinery';path=archpath(cx,sill,spring,w,22) if not rect else np.array([[cx-w/2,sill],[cx-w/2,spring],[cx+w/2,spring],[cx+w/2,sill]])
    top=spring+(0 if rect else w/2);n=name+' frame'
    sweep_wall(n,F,path,[(.03,y-.03),(-.045,y-.03),(-.05,y-.01),(-.075,y-.005),(-.075,y+.07),(.03,y+.07)],seed=.5)
    box(n,F,cx-w/2-.01,cx+w/2+.01,y-.03,y+.07,sill-.01,sill+.09,seed=.5)
    if not rect and spring-sill>.2: box(n,F,cx-w/2-.01,cx+w/2+.01,y-.06,y+.07,spring-.07,spring+.05,seed=.5);box(n,F,cx-w/2-.01,cx+w/2+.01,y-.08,y+.03,spring+.03,spring+.065,seed=.5)
    for t in transoms: box(n,F,cx-w/2-.01,cx+w/2+.01,y-.05,y+.065,t-.05,t+.05,seed=.5)
    if mull: box(n,F,cx-mw,cx+mw,y-.04,y+.066,sill,spring,seed=.5)
    A=Polygon(path).buffer(0) if not rect else sbox(cx-w/2,sill,cx+w/2,spring)
    if door:
        zt=door;box(n,F,cx-w/2,cx+w/2,y-.05,y+.068,zt-.08,zt+.08,seed=.5)
        for s in(-1,1):
            a,b=sorted((cx+s*.03,cx+s*(w/2-.05)))
            box(n,F,a,b,y-.015,y+.05,sill+.02,sill+.72,seed=.5)
            for q,r in((a,a+.10),(b-.10,b)): box(n,F,q,r,y-.024,y+.058,sill+.03,zt,seed=.5)
            box(n,F,a+.16,b-.16,y-.035,y,sill+.2,sill+.58,bev=.02,seed=.5);box(n,F,a,b,y-.02,y+.046,zt-.2,zt-.05,seed=.5)
        revolve_y(name+' handle','Brass',[(0,y-.10),(.028,y-.10),(.03,y-.07),(.012,y-.05),(.012,y)],(cx+.075,0,sill+1.05),10)
    prism(name+' glass',glass,A.buffer(.01),y+.02,y+.032,back=True,seed=.5)
    if back: prism(name+' backing',back,A.buffer(.08),y+by,y+by+.02,sides=False,seed=.5)
    if probe:
        M=STACK[-1];x0=cx+(.22 if door else mw+.05 if mull else -w/2+.12);x1=cx+w/2-(.24 if door else .12);zt=[sill]+sorted([*transoms,*([door] if door else [])])+[spring if not rect else spring]
        k=max(range(len(zt)-1),key=lambda i:zt[i+1]-zt[i]);z0=zt[k]+.17;z1=zt[k+1]-(.30 if door else .15)
        if door: z0=max(z0,sill+.80)
        if M[0,0]*M[1,1]-M[0,1]*M[1,0]<0: x0,x1=x1,x0
        P=[M[:3,:3]@np.array([a,y+.02,b])+M[:3,3] for a,b in((x0,z0),(x1,z0),(x1,z1),(x0,z1))]
        OPEN.append((PREFIX[-1]+' '+name,P))
def archivolt(name,mat,cx,spring,w,ow=.32,y=0,imp=.42,jamb=None,n=26):
    q=[(-.004,y+.12),(-.004,y-.035),(.03,y-.05),(.05,y-.05),(.055,y-.07),(.15,y-.07),(.155,y-.095),(.23,y-.10),(.26,y-.135),(ow-.02,y-.14),(ow,y-.12),(ow,y+.02)]
    sweep_wall(name,mat,arc(cx,spring,w/2,pi,0,n),q,seed=.5)
    for s in(-1,1):
        a,b=sorted((cx+s*(w/2-.02),cx+s*(w/2+imp)))
        box(name,mat,a,b,y-.13,y+.05,spring-.20,spring-.11,seed=.5);box(name,mat,a-.02,b+.02,y-.165,y+.05,spring-.115,spring-.045,seed=.5);box(name,mat,a-.035,b+.035,y-.18,y+.05,spring-.05,spring+.004,seed=.5)
        if jamb is not None: box(name,mat,a+.02,b-.03,y-.09,y+.05,jamb,spring-.19,seed=.5);box(name,mat,a,b,y-.11,y+.05,jamb-.01,jamb+.12,seed=.5)
def rustic(name,x0,x1,z0,z1,cuts,openings,n=12,L=1.02,y=0,mat='Rustica',rough=True,wallmat='Joint',depth=.74,flat=(0,0),amp=.032):
    """masonry field: core wall with real reveals plus individually cut blocks.
    flat=(left,right) says how each end meets its neighbour:
    0 outside corner, blocks mitred and core held back
    1 inside corner, core carried on behind the neighbouring wall so no slit opens
    2 same plane continues"""
    end={0:.070,1:-.070,2:0};core=sbox(x0+end[flat[0]],z0,x1-end[flat[1]],z1)
    for o in openings: core=core.difference(o)
    prism(name+' core',wallmat,core,y+.062,y+depth,seed=.5)
    cut=unary_union([*cuts,*openings]) if (cuts or openings) else None;h=(z1-z0)/n
    with at(move(y=y)):
        for k in range(n):
            a=z0+k*h;W=x1-x0;m=max(1,round(W/L));l=W/m;E=[x0]+[x0+l*(i+.5) for i in range(m)]+[x1] if k%2 and m>1 else [x0+l*i for i in range(m+1)]
            for i in range(len(E)-1):
                if cut is not None and cut.contains(sbox(E[i],a,E[i+1],a+h)): continue
                rockblock(name,mat,E[i],E[i+1],a,a+h,cut,rough=rough,amp=amp,mit=(i==0 and not flat[0],i==len(E)-2 and not flat[1]))
def split(path,cuts,closed=True):
    "break a closed plan path where doors pass through it; cuts are (x,y,half width)"
    P=[np.array(p,float) for p in path];out=[];cur=[P[0]]
    for i in range(len(P)):
        a,b=P[i],P[(i+1)%len(P)];L=np.linalg.norm(b-a);d=(b-a)/L;iv=[]
        for x,y,w in cuts:
            q=np.array([x,y])-a;t=q@d
            if 0<t<L and abs(q@np.array([d[1],-d[0]]))<.12: iv.append((max(0,t-w),min(L,t+w)))
        for u,v in sorted(iv): cur.append(a+d*u);out.append(cur);cur=[a+d*v]
        cur.append(b)
    if out and closed: out[0]=cur[:-1]+out[0]
    else: out.append(cur)
    return out
# ------------------------------------------------------------- output
def export(eps=2e-5):
    "weld each part, drop degenerate and duplicate faces. returns {(object,material): (V,F,seed)}"
    out={}
    for key,parts in MESH.items():
        V=[];F=[];S=[];k=0
        for W,f,s in parts:
            V.append(W);F+=[[int(i)+k for i in q] for q in f];S+=[s]*len(f);k+=len(W)
        V=np.concatenate(V);_,ix,inv=np.unique(np.round(V/eps).astype(np.int64),axis=0,return_index=True,return_inverse=True);inv=inv.ravel();G=[];H=[];seen=set()
        for f,q in zip(F,S):
            f=[int(inv[i]) for i in f];f=[a for i,a in enumerate(f) if a!=f[i-1]]
            if len(f)<3 or len(set(f))<len(f): continue
            p=V[ix[f]];n=sum(np.cross(p[i]-p[0],p[i+1]-p[0]) for i in range(1,len(f)-1))
            if n@n<4e-14: continue
            t=tuple(sorted(f))
            if t not in seen: seen.add(t);G.append(f);H.append(q)
        if G: out[key]=(V[ix].astype(np.float32),G,np.array(H,np.float32))
    return out
def schedule():
    "clear pane areas recorded by joinery(), as audit.py openings with the glass 0.10 m inside the mask"
    out=[];used={}
    for n,P in OPEN:
        P=np.array(P);c=P.mean(0);r=P[1]-P[0];w=np.linalg.norm(r)/2;r=r/np.linalg.norm(r);h=(P[2][2]-P[0][2])/2;used[n]=used.get(n,0)+1
        if min(w,h)<.05: raise ValueError('Opening too small to test: '+n)
        o=c+np.cross(r,[0,0,1])*.10;out.append(dict(id=n if used[n]==1 else f'{n} {used[n]}',origin=[float(v) for v in o],right=[float(v) for v in r],outline=[[-w,-h],[w,-h],[w,h],[-w,h]],depth=.10))
    return out
def to_scene(meshes=None,materials=None,group=lambda name:'Building'):
    "link meshes into the open Blender scene. materials maps name to bpy material; faces carry a 'seed' attribute"
    import bpy
    sc=bpy.context.scene;sc.unit_settings.system='METRIC';sc.unit_settings.scale_length=1
    for (n,m),(V,F,S) in (meshes or export()).items():
        me=bpy.data.meshes.new(n);L=np.array([len(f) for f in F]);me.vertices.add(len(V));me.vertices.foreach_set('co',V.ravel());me.loops.add(int(L.sum()));me.loops.foreach_set('vertex_index',np.concatenate([np.array(f) for f in F]))
        me.polygons.add(len(F));me.polygons.foreach_set('loop_start',np.r_[0,np.cumsum(L)[:-1]]);me.update(calc_edges=True);a=me.attributes.new('seed','FLOAT','FACE');a.data.foreach_set('value',S);me.validate(clean_customdata=False)
        me.polygons.foreach_set('use_smooth',np.ones(len(me.polygons),bool));me.set_sharp_from_angle(angle=math.radians(38))
        me.materials.append((materials or {}).get(m) or bpy.data.materials.get(m) or bpy.data.materials.new(m));o=bpy.data.objects.new(n+' · '+m,me);g=group(n)
        c=bpy.data.collections.get(g)
        if c is None: c=bpy.data.collections.new(g);sc.collection.children.link(c)
        c.objects.link(o)
def reset(): MESH.clear();OPEN.clear();del STACK[1:],PREFIX[1:]
