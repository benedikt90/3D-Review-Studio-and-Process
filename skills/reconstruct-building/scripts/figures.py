"""Optional figure sculpture. Smooth unions of capsules and ellipsoids, polygonised with
marching cubes (scikit-image). x viewer right, -y towards the viewer, z up, metres.

Set the pose from at least two photographs before adding hair, drapery or feathers. The heads
are generic: hair, beard and turn distinguish them, they are not portraits. Say so when used.

  s=S(.02); out=[]; drape(s,(0,0,1.9),(0,0,.05),.27,.5,11,.09); head(s,(0,0,2.9),(0,-1,0),.43,'curly')
  V,F=s.mesh()
"""
import numpy as np, math
from skimage.measure import marching_cubes
A=lambda *v:np.array(v,float)
class S:
    def __init__(s,h=.02): s.p=[];s.h=h;s.extra=[]
    def cap(s,a,b,ra,rb=None,k=.05,fold=None,cut=False,flat=None):
        s.p.append(('c',A(*a),A(*b),ra,ra if rb is None else rb,k,fold,cut,flat));return s
    def ell(s,c,r,k=.05,R=None,cut=False):
        s.p.append(('e',A(*c),A(*r),np.eye(3) if R is None else np.array(R),k,cut));return s
    def box(s,c,r,k=.02,rd=.02,R=None,cut=False):
        s.p.append(('b',A(*c),A(*r),np.eye(3) if R is None else np.array(R),k,rd,cut));return s
    def path(s,pts,rs,k=.05,**kw):
        rs=np.broadcast_to(rs,(len(pts),))
        for i in range(len(pts)-1): s.cap(pts[i],pts[i+1],rs[i],rs[i+1],k,**kw)
        return s
    def bb(s,q):
        if q[0]=='c':
            r=max(q[3],q[4])*1.35;return np.minimum(q[1],q[2])-r,np.maximum(q[1],q[2])+r
        r=np.linalg.norm(q[2]) if q[0]=='b' else max(q[2]);return q[1]-r,q[1]+r
    def mesh(s):
        B=[s.bb(q) for q in s.p if not q[-2 if q[0]=='c' else -1]];lo=np.min([b[0] for b in B],0)-.06;hi=np.max([b[1] for b in B],0)+.06
        h=s.h;n=np.ceil((hi-lo)/h).astype(int)+1;D=np.full(n,.5,np.float32)
        ax=[lo[i]+h*np.arange(n[i]) for i in range(3)]
        for q in s.p:
            b0,b1=s.bb(q);k=q[5] if q[0]=='c' else q[4];m=k+.1
            i0=np.clip(np.floor((b0-m-lo)/h).astype(int),0,n-1);i1=np.clip(np.ceil((b1+m-lo)/h).astype(int)+1,1,n)
            sl=tuple(slice(a,b) for a,b in zip(i0,i1));X=np.stack(np.meshgrid(*[ax[i][sl[i]] for i in range(3)],indexing='ij'),-1).astype(np.float32)
            if q[0]=='c':
                _,a,b,ra,rb,k,fold,cut,flat=q;d=b-a;L=d@d+1e-12;t=np.clip(((X-a)@d)/L,0,1);v=X-a-t[...,None]*d
                if flat is not None:
                    fd=A(*flat[:3]);fd/=np.linalg.norm(fd);w=v@fd;v=v+(w*(flat[3]-1))[...,None]*fd
                r=ra+(rb-ra)*t
                if fold:
                    nf,am,ph=fold;u=np.cross(d,[0,1,0]);u=u if np.linalg.norm(u)>1e-3 else A(1,0,0);u/=np.linalg.norm(u);w=np.cross(d/np.sqrt(L),u)
                    th=np.arctan2(v@w,v@u);wv=nf*th+ph+1.6*np.sin(2*th+ph)+t*1.7;r=r*(1+am*(.35+.65*t)*(np.sin(wv)+.45*np.sin(2.13*wv+1)))
                e=np.linalg.norm(v,axis=-1)-r
            elif q[0]=='e':
                _,c,r,R,k,cut=q;v=(X-c)@R;w=np.linalg.norm(v/r,axis=-1);e=w*(w-1)/(np.linalg.norm(v/r**2,axis=-1)+1e-9)
            else:
                _,c,r,R,k,rd,cut=q;v=np.abs((X-c)@R)-r+rd;e=np.linalg.norm(np.maximum(v,0),axis=-1)+np.minimum(v.max(-1),0)-rd
            T=D[sl];e=e.astype(np.float32)
            if cut: e=-e;g=np.clip(.5-.5*(e-T)/k,0,1) if k else (e>T)*1.;g=np.clip(.5+.5*(e-T)/k,0,1);D[sl]=T*(1-g)+e*g+k*g*(1-g)
            else: g=np.clip(.5+.5*(T-e)/k,0,1);D[sl]=T*(1-g)+e*g-k*g*(1-g)
        # restrained tooling so the carving is not glassy
        V,F,_,_=marching_cubes(D,0,spacing=(h,h,h));return V+lo,F[:,::-1]
def nrm(v): v=A(*v);return v/np.linalg.norm(v)
def basis(f,up=(0,0,1)):
    "columns: right, back, up for a head looking along f"
    b=-nrm(f);r=np.cross(b,nrm(up));r=nrm(r);u=np.cross(r,b);return np.c_[r,b,u]
def head(s,c,f=(0,-1,0),h=.4,hair='crown',up=(0,0,1),beard=False,age=0):
    "h is chin to crown"
    R=basis(f,up);c=A(*c);q=lambda x,y,z:c+R@(A(x,y,z)*h);e=lambda p,r,k=.05,cut=False:s.ell(q(*p),A(*r)*h,k*h,R,cut)
    e((0,.06,.12),(.34,.42,.38),.1);e((0,-.10,-.16),(.255,.28,.33),.14)      # skull and jaw
    e((0,-.30,-.40),(.10,.08,.075),.08)                                          # chin
    e((0,-.33,.13),(.24,.07,.055),.08)                                           # brow
    for x in(-1,1):
        e((x*.125,-.375,.045),(.072,.06,.045),.045,True);e((x*.125,-.325,.04),(.055,.05,.04),.015)
        e((x*.17,-.25,-.12),(.09,.10,.09),.1);e((x*.335,.05,-.02),(.045,.09,.11),.03)
    s.cap(q(0,-.36,.09),q(0,-.475,-.085),.032*h,.055*h,.05*h);e((0,-.41,-.10),(.075,.05,.035),.04)
    e((0,-.385,-.215),(.095,.045,.028),.03);e((0,-.375,-.275),(.08,.045,.03),.03);e((0,-.44,-.243),(.10,.03,.007),.012,True)
    s.cap(q(0,.08,-.25),q(0,.12,-.66),.20*h,.22*h,.1*h)
    g=np.random.default_rng(abs(hash(hair))%999 if 0 else sum(map(ord,hair)))
    def curls(n,rad,zlo,zhi,yfront=-.3,sz=.09,k=.03,spread=1.06):
        for i in range(n):
            a=i*2.399;z=zhi-(zhi-zlo)*((i+.5)/n);w=math.sqrt(max(0,1-min(1,abs(z-.1)/.46)**2)) if z>.1 else 1
            x,y=math.sin(a)*rad*w,math.cos(a)*rad*1.18*w+.06
            if y<yfront or (z<.2 and y<-.12): continue
            e((x*spread,y*spread,z),(sz*(.8+.5*g.random()),sz*(.8+.5*g.random()),sz*.85),k)
    if hair in('crown','laurel'):
        e((0,.09,.20),(.375,.43,.36),.06);curls(46,.36,-.25,.5,sz=.085);e((0,.52,.05),(.17,.16,.16),.05)
        for i in range(11):
            a=-1.9+3.8*i/10;p=(math.sin(a)*.38,-math.cos(a)*.42+.05,.36);s.cap(q(*p),q(p[0]*1.10,p[1]*1.10,.50),.055*h,.022*h,.02*h)
    elif hair=='curly': e((0,.08,.18),(.37,.43,.36),.05);curls(60,.37,-.30,.52,sz=.10)
    elif hair=='long':
        e((0,.08,.23),(.39,.45,.37),.015);curls(44,.36,-.2,.52,sz=.085)
        for x in(-1,1):
            s.path([q(x*.30,.02,.25),q(x*.38,.08,-.1),q(x*.36,.10,-.45),q(x*.40,.06,-.75)],A(.10,.13,.12,.06)*h,.05*h)
        s.path([q(0,.38,.2),q(0,.42,-.3),q(0,.36,-.75)],A(.2,.24,.14)*h,.08*h)
    elif hair=='swept': e((0,.12,.24),(.385,.44,.36),.015);curls(44,.37,-.28,.52,yfront=-.24,sz=.085)
    elif hair=='wig':
        e((0,.09,.25),(.385,.445,.38),.012);curls(22,.36,.2,.55,sz=.07,k=.05)
        for x in(-1,1):
            for z in(-.02,-.16): s.cap(q(x*.38,-.02,z),q(x*.38,.22,z),.075*h,.075*h,.02*h)
        s.path([q(0,.45,.1),q(0,.50,-.25),q(0,.42,-.65)],A(.12,.10,.06)*h,.05*h)
    elif hair=='bald':
        for x in(-1,1): s.path([q(x*.34,.02,.12),q(x*.37,.10,-.12),q(x*.34,.14,-.36)],A(.07,.11,.08)*h,.05*h)
        s.path([q(0,.42,.05),q(0,.44,-.3)],A(.16,.14)*h,.08*h)
    elif hair=='cap':  # beret-like
        e((.05,.10,.30),(.43,.47,.20),.05);curls(18,.36,-.3,.0,sz=.08)
    elif hair=='hat':
        e((0,.10,.22),(.36,.42,.30),.05);e((0,.02,.34),(.46,.52,.055),.03);e((0,.08,.42),(.30,.34,.14),.05);e((0,.50,.05),(.19,.17,.17),.05)
    if beard:
        e((0,-.30,-.45),(.15,.12,.16),.05);e((0,-.41,-.19),(.13,.05,.03),.02)
        for x in(-1,1): e((x*.17,-.20,-.32),(.09,.13,.14),.05)
    return s
def hand(s,c,d,palm=(0,0,1),h=.4,open_=True):
    d=nrm(d);w=nrm(np.cross(d,palm));c=A(*c);u=np.cross(w,d);R=np.c_[w,u,d]
    s.ell(c+d*.10*h,A(.115,.055,.15)*h,.03*h,R)
    for i in range(4):
        o=(i-1.5)*.062*h;b=c+d*.2*h+w*o
        if open_: s.path([b,b+d*.13*h+u*.01*h,b+d*.25*h-u*.03*h],A(.034,.03,.022)*h,.012*h)
        else: s.path([b,b+d*.07*h-u*.07*h,b-u*.13*h-d*.02*h],A(.034,.034,.03)*h,.012*h)
    s.path([c+d*.05*h+w*.10*h,c+d*.17*h+w*.17*h],A(.04,.026)*h,.02*h);return s
def limb(s,a,b,c,r,k=.04): s.path([a,(A(*a)*.6+A(*b)*.4),b,(A(*b)*.62+A(*c)*.38),c],A(r[0],r[0]*1.05,r[1]*.92,r[1]*1.02,r[2]),k);return s
def feathers(root,elbow,tip,size,normal,drop=(0,0,-1),rows=((13,1.0),(12,.64),(10,.38))):
    """rows of carved feathers behind a curved leading edge. Width follows the spacing between
    neighbours, so blades overlap at every point of the wing instead of splaying into gaps"""
    root,elbow,tip,n=A(*root),A(*elbow),A(*tip),nrm(normal);drop=nrm(drop);V=[];F=[];c=0
    along=lambda t:(1-t)**2*root+2*t*(1-t)*elbow+t*t*tip
    end=nrm(tip-elbow)
    for row,(cnt,ln) in enumerate(rows):
        base=[];dirs=[];ls=[]
        for i in range(cnt):
            t=.02+.96*i/(cnt-1);f=t**1.5;base.append(along(t));dirs.append(nrm(drop*(1-.62*f)+end*f*.75));ls.append(size*ln*(.62+.38*math.sin(pi*min(1,.25+t*.62))))
        for i in range(cnt):
            p,d,L=base[i],dirs[i],ls[i];k=min(i+1,cnt-1);j=k-1;w=nrm(np.cross(n,d))
            gap=lambda s:np.linalg.norm((base[k]+dirs[k]*ls[k]*s)-(base[j]+dirs[j]*ls[j]*s))
            a=1-(1-np.linspace(0,1,10))**1.7;b=np.linspace(-1,1,7);lift=(.045*row+.010*(i%2))*size
            for side in(1,-1):
                P=np.zeros((10,7,3))
                for u,s_ in enumerate(a):
                    W=min(.72*gap(s_),.13*size)*math.sqrt(max(0,1-max(0,(s_-.60)/.40)**2.4))
                    for v,e in enumerate(b):
                        th=.045*size*(1-e*e)*(1-.6*s_)+(.014*size if v==3 else 0);P[u,v]=p+d*L*(s_-.05)+w*W*e+n*(side*th*.5+lift-.04*size*s_*s_)
                q=np.arange(70).reshape(10,7)+c;q=np.stack([q[:-1,:-1],q[1:,:-1],q[1:,1:],q[:-1,1:]],-1).reshape(-1,4)
                V.append(P.reshape(-1,3));F+=[tuple(int(m) for m in x) for x in (q if side>0 else q[:,::-1])];c+=70
    return np.concatenate(V),F
pi=math.pi
def wing(s,out,root,elbow,tip,size,normal,drop=(0,0,-1)):
    "arm goes into the solid s, feather sheets are appended to out as (V,F)"
    r,e,t=A(*root),A(*elbow),A(*tip);P=[(1-u)**2*r+2*u*(1-u)*e+u*u*t for u in np.linspace(0,1,7)]
    s.path(P,np.linspace(.13,.05,7)*size,.05);s.ell(r*.7+e*.3,A(.16,.12,.22)*size,.08);out.append(feathers(root,elbow,tip,size,normal,drop))
def drape(s,a,b,ra,rb,n=9,am=.10,ph=0,k=.05,flat=None): s.cap(a,b,ra,rb,k,fold=(n,am,ph),flat=flat);return s
def putto(s,o,h=1.5,face=(0,-1,0),lean=0,arms=None,legs=None,hair='curly',z=1):
    "chubby child, o is the ground point"
    o=A(*o);u=h/1.5;p=lambda x,y,zz:o+A(x,y,zz)*u
    s.ell(p(0,.0,.72),A(.20,.17,.20)*u,.06);s.ell(p(0,-.02,.93),A(.20,.16,.20)*u,.06);s.ell(p(0,-.08,.76),A(.15,.12,.13)*u,.06)
    head(s,p(0,-.04,1.29),face,.36*u,hair);legs=legs or [((-.10,0,.62),(-.20,-.16,.34),(-.18,.02,.05)),((.10,0,.62),(.12,-.05,.33),(.10,0,.05))]
    for a,b,c in legs:
        limb(s,p(*a),p(*b),p(*c),A(.125,.09,.05)*u);s.cap(p(*c),p(c[0],c[1]-.16,c[2]-.02),.05*u,.035*u)
    for a,b,c in (arms or [((-.2,0,1.03),(-.34,-.15,.85),(-.2,-.32,.95)),((.2,0,1.03),(.34,-.15,.85),(.2,-.32,.95))]):
        limb(s,p(*a),p(*b),p(*c),A(.075,.062,.04)*u);hand(s,p(*c),nrm(A(*c)-A(*b)),h=.24*u)
    return s
