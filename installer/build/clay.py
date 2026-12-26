"""volume clay: a sculpt is a list of groups; every group a list of strokes (ellipsoid / tapered capsule) added, carved or creased with its own blend width.
 Blender axes: x side, -y front, z up. Strokes with sym=True are mirrored in x."""
import numpy as np
from numba import njit,prange
def _rot(e):
    x,y,z=np.radians(e);cx,sx,cy,sy,cz,sz=np.cos(x),np.sin(x),np.cos(y),np.sin(y),np.cos(z),np.sin(z)
    return np.array([[cz,-sz,0],[sz,cz,0],[0,0,1]])@np.array([[cy,0,sy],[0,1,0],[-sy,0,cy]])@np.array([[1,0,0],[0,cx,-sx],[0,sx,cx]])
class Clay:
    """k: blend width. op 0 add, 1 carve, 2 clip (keep only inside)"""
    def __init__(s,name='',join=.6): s.S=[];s.name=name;s.join=join;s.late=[];s.blur=0.
    def _add(s,row,sym):
        s.S.append(row)
        if sym:
            r=row.copy()
            if r[0]!=1:
                r[3]*=-1;M=r[9:18].reshape(3,3);F=np.diag([-1.,1,1]);r[9:18]=(M@F).ravel()   # world->local of the mirrored blob
            else: r[3]*=-1;r[6]*=-1
            s.S.append(r)
    def ball(s,c,r,rot=(0,0,0),k=.8,op=0,sym=True):
        w=np.zeros(20);w[0]=0;w[1]=op;w[2]=k;w[3:6]=c;w[6:9]=r if np.ndim(r) else (r,)*3;w[9:18]=_rot(rot).T.ravel();s._add(w,sym and abs(c[0])>1e-6 or (sym and any(rot[1:])));return s
    def cap(s,a,b,ra,rb=None,k=.8,op=0,sym=True,flat=1.):
        w=np.zeros(20);w[0]=1;w[1]=op;w[2]=k;w[3:6]=a;w[6:9]=b;w[9]=ra;w[10]=ra if rb is None else rb;w[11]=flat;s._add(w,sym and (abs(a[0])>1e-6 or abs(b[0])>1e-6));return s
    def almond(s,c,er,n,sd,up,w,hu,hl,peak=0.,k=.1):
        """carved eyelid opening on a ball: half width w, heights hu/hl (all in radii), peak shifts the highest point"""
        q=np.zeros(20);q[0]=2;q[1]=1;q[2]=k;q[3:6]=c;q[6:9]=er,hu,hl;q[9:12]=sd;q[12:15]=n;q[15:18]=up;q[18]=w;q[19]=peak;s._add(q,True);return s
    def path(s,P,R,k=.5,op=0,sym=True,n=5):
        """smooth curve through points"""
        P=np.array(P,float);R=np.broadcast_to(np.array(R,float),(len(P),));Q=[];q=[]
        E=np.vstack([2*P[0]-P[1],P,2*P[-1]-P[-2]])
        for i in range(len(P)-1):
            a,b,c,d=E[i:i+4]
            for t in np.linspace(0,1,n,endpoint=False): Q.append(.5*(2*b+(c-a)*t+(2*a-5*b+4*c-d)*t*t+(3*b-a-3*c+d)*t**3));q.append(R[i]*(1-t)+R[i+1]*t)
        Q.append(P[-1]);q.append(R[-1])
        for i in range(len(Q)-1): s.cap(Q[i],Q[i+1],max(q[i],.02),max(q[i+1],.02),k,op,sym)
        return s
    def crease(s,P,R,k=.15,op=1,sym=True,off=0.):
        """path drawn on the finished surface: points are pulled onto it first; off>0 sits outside"""
        s.late.append([np.array(P,float),R,k,op,sym,off]);return s
    def lock(s,a,d,l,w,lift=.5):
        """tapered tuft lying on the surface, its tip lifts off"""
        a=np.array(a,float);d=np.array(d,float);d/=np.linalg.norm(d);s.late.append([np.array([a,a+d*l*.5,a+d*l]),np.array([w*.75,w*.85,.03]),w*.7,0,True,w*lift]);return s
    def turn(s,piv,deg):
        """swing about a sideways axis through piv (jaw hinge); positive opens downward"""
        a=np.radians(deg);M=np.array([[1,0,0],[0,np.cos(a),-np.sin(a)],[0,np.sin(a),np.cos(a)]]);piv=np.array(piv,float)
        for w in s.S:
            w[3:6]=M@(w[3:6]-piv)+piv
            if w[0]==1: w[6:9]=M@(w[6:9]-piv)+piv
            else: w[9:18]=(w[9:18].reshape(3,3)@M.T).ravel()
        for q in s.late: q[0]=(q[0]-piv)@M.T+piv
        return s
    def move(s,f):
        """scale/shift about a pivot: f=(scale3,pivot,shift)"""
        sc,p,d=(np.array(x,float) if np.ndim(x) else x for x in f)
        for w in s.S:
            m=float(np.mean(sc))
            w[3:6]=(w[3:6]-p)*sc+p+d
            if w[0]==0: w[6:9]*=m
            elif w[0]==2: w[6]*=m
            else: w[6:9]=(w[6:9]-p)*sc+p+d;w[9]*=m;w[10]*=m
            w[2]*=m
        for q in s.late: q[0]=(q[0]-p)*sc+p+d;q[1]=np.array(q[1],float)*float(np.mean(sc));q[5]*=float(np.mean(sc))
        return s
@njit(fastmath=True,cache=True)
def _prim(w,x,y,z):
    if w[0]==0:
        a=x-w[3];b=y-w[4];c=z-w[5]
        u=(w[9]*a+w[10]*b+w[11]*c);v=(w[12]*a+w[13]*b+w[14]*c);t=(w[15]*a+w[16]*b+w[17]*c)
        k0=np.sqrt((u/w[6])**2+(v/w[7])**2+(t/w[8])**2);k1=np.sqrt((u/w[6]**2)**2+(v/w[7]**2)**2+(t/w[8]**2)**2)
        if k1<1e-9: return -min(w[6],w[7],w[8])
        return k0*(k0-1)/k1
    if w[0]==2:
        a=x-w[3];b=y-w[4];c=z-w[5];u=w[9]*a+w[10]*b+w[11]*c;v=w[12]*a+w[13]*b+w[14]*c;t=w[15]*a+w[16]*b+w[17]*c
        if v<w[6]*.05: return w[6]
        u/=v;t/=v;W=w[18]*1.;e=u/W;pk=w[19];q=1-e*e;up=w[7]*q*(1-pk*e);lo=w[8]*q*(1+pk*e*.8)
        return max(t-up,-t-lo)*w[6]*.85
    dx=w[6]-w[3];dy=w[7]-w[4];dz=w[8]-w[5];l=dx*dx+dy*dy+dz*dz;px=x-w[3];py=y-w[4];pz=z-w[5];h=min(1.,max(0.,(px*dx+py*dy+pz*dz)/max(l,1e-9)))
    return np.sqrt((px-dx*h)**2+(py-dy*h)**2+(pz-dz*h)**2)-(w[9]+(w[10]-w[9])*h)
@njit(fastmath=True,cache=True)
def _sm(a,b,k):
    if k<=1e-6: return min(a,b)
    h=max(k-abs(a-b),0.)/k;return min(a,b)-h*h*h*k/6
@njit(fastmath=True,cache=True)
def _field(S,G,J,x,y,z):
    D=1e9
    for g in range(len(J)):
        d=1e9
        if J[g]<0:                                  # carve through everything before it
            for i in range(G[g],G[g+1]): D=-_sm(-D,_prim(S[i],x,y,z),S[i][2])
            continue
        for i in range(G[g],G[g+1]):
            w=S[i];p=_prim(w,x,y,z)
            if w[1]==0: d=_sm(d,p,w[2])
            elif w[1]==1: d=-_sm(-d,p,w[2])
            else: d=-_sm(-d,-p,w[2])
        D=d if g==0 else _sm(D,d,J[g])
    return D
@njit(parallel=True,fastmath=True,cache=True)
def _grid(S,G,J,o,h,n):
    V=np.empty((n[0],n[1],n[2]),np.float32)
    # coarse blocks skip empty space
    B=8
    for bi in prange((n[0]+B-1)//B):
        for bj in range((n[1]+B-1)//B):
            for bk in range((n[2]+B-1)//B):
                c=_field(S,G,J,o[0]+(bi*B+3.5)*h,o[1]+(bj*B+3.5)*h,o[2]+(bk*B+3.5)*h);far=abs(c)>B*h*3.2
                for i in range(bi*B,min(n[0],bi*B+B)):
                    for j in range(bj*B,min(n[1],bj*B+B)):
                        for k in range(bk*B,min(n[2],bk*B+B)): V[i,j,k]=c if far else _field(S,G,J,o[0]+i*h,o[1]+j*h,o[2]+k*h)
    return V
@njit(parallel=True,fastmath=True,cache=True)
def field(S,G,J,P):
    o=np.empty(len(P))
    for i in prange(len(P)): o[i]=_field(S,G,J,P[i,0],P[i,1],P[i,2])
    return o
def pack(groups):
    S=np.array([w for g in groups for w in g.S]);G=np.cumsum([0]+[len(g.S) for g in groups]);return S,G,np.array([float(g.join) for g in groups])
def bounds(groups,pad=1.):
    A=np.array([w for g in groups for w in g.S if w[1]==0]);b=A[:,0]==0;r=A[b][:,6:9].max(1)[:,None];C=A[~b];P=np.concatenate([A[b][:,3:6]-r,A[b][:,3:6]+r,C[:,3:6]-C[:,9:10],C[:,3:6]+C[:,9:10],C[:,6:9]-C[:,10:11],C[:,6:9]+C[:,10:11]]);return P.min(0)-pad,P.max(0)+pad
@njit(parallel=True,fastmath=True,cache=True)
def _join(A,B,k):
    for i in prange(A.shape[0]):
        for j in range(A.shape[1]):
            for l in range(A.shape[2]): A[i,j,l]=_sm(A[i,j,l],B[i,j,l],k)
@njit(parallel=True,fastmath=True,cache=True)
def _strokes(V,S,o,h):
    """apply strokes to a finished field, each only near itself"""
    for q in range(len(S)):
        w=S[q];a=np.empty(3,np.int64);b=np.empty(3,np.int64)
        for d in range(3):
            if w[0]!=1: r=(max(w[6],w[7],w[8])+w[2] if w[0]==0 else w[6]*1.7);lo=w[3+d]-r;hi=w[3+d]+r
            else: r=max(w[9],w[10])+w[2];lo=min(w[3+d],w[6+d])-r;hi=max(w[3+d],w[6+d])+r
            a[d]=max(0,int((lo-o[d])/h));b[d]=min(V.shape[d],int((hi-o[d])/h)+2)
        for i in prange(a[0],b[0]):
            for j in range(a[1],b[1]):
                for l in range(a[2],b[2]):
                    p=_prim(w,o[0]+i*h,o[1]+j*h,o[2]+l*h);V[i,j,l]=_sm(V[i,j,l],p,w[2]) if w[1]==0 else -_sm(-V[i,j,l],p,w[2])
def sculpt(groups,h,lo=None,hi=None):
    """groups with the same blur are merged and softened together, softest first; then crisp groups; then creases"""
    from scipy.ndimage import gaussian_filter1d
    if lo is None: lo,hi=bounds(groups)
    lo,hi=np.array(lo,float),np.array(hi,float);n=np.ceil((hi-lo)/h).astype(np.int64)+1;V=None
    for bl in sorted({g.blur for g in groups if g.S and g.join>=0},reverse=True):
        L=[g for g in groups if g.blur==bl and g.S and g.join>=0];S,G,J=pack(L);W=_grid(S,G,J,lo,h,n)
        if bl>0:
            from concurrent.futures import ThreadPoolExecutor
            for ax in range(3):
                ch=np.array_split(np.arange(n[(ax+1)%3]),12);ot=(ax+1)%3
                def f(c):
                    sl=[slice(None)]*3;sl[ot]=slice(c[0],c[-1]+1);sl=tuple(sl);W[sl]=gaussian_filter1d(W[sl],bl/h,axis=ax,truncate=3.,mode='nearest')
                with ThreadPoolExecutor(12) as e: list(e.map(f,ch))
        if V is None: V=W
        else: _join(V,W,float(J[0]))
        del W
    for g in groups:
        if g.join<0 and g.S: _strokes(V,np.array(g.S),lo,h)
    for g in groups:
        for P,Rr,k,op,sym,off in g.late:
            Q=snap(V,lo,h,resample(P,.12 if op else np.linalg.norm(P[-1]-P[0])/6))-0.;t=np.linspace(0,1,len(Q));r=np.interp(t,np.linspace(0,1,len(P)),np.broadcast_to(np.array(Rr,float),(len(P),)));N=grad(V,lo,h,Q);c=Clay();Q=Q+N*(off if op else np.linspace(-.3,1,len(Q))[:,None]*off)
            for i in range(len(Q)-1): c.cap(Q[i],Q[i+1],max(r[i],.01),max(r[i+1],.01),k,op,sym)
            _strokes(V,np.array(c.S),lo,h)
    return V,lo
def resample(P,d):
    c=Clay();c.path(P,.1,sym=False,n=12);Q=np.array([w[3:6] for w in c.S]+[c.S[-1][6:9]]);l=np.r_[0,np.cumsum(np.linalg.norm(np.diff(Q,axis=0),axis=1))];t=np.linspace(0,l[-1],max(3,int(l[-1]/d)+1));return np.stack([np.interp(t,l,Q[:,i]) for i in range(3)],1)
def samp(V,o,h,P):
    from scipy.ndimage import map_coordinates
    return map_coordinates(V,((P-o)/h).T,order=1,mode='nearest')
def grad(V,o,h,P):
    e=1.5*h;g=np.stack([samp(V,o,h,P+np.eye(3)[i]*e)-samp(V,o,h,P-np.eye(3)[i]*e) for i in range(3)],1);return g/(np.linalg.norm(g,axis=1)[:,None]+1e-9)
def snap(V,o,h,P):
    for _ in range(14): P=P-grad(V,o,h,P)*np.clip(samp(V,o,h,P),-.6,.6)[:,None]*.8
    return P
def polyg(V,lo,h):
    from skimage.measure import marching_cubes
    e=.03*h;V=np.where(np.abs(V)<e,np.where(V<0,-e,e),V)                  # no slivers
    v,f,_,_=marching_cubes(V,0.);return (v*h+lo).astype(np.float32),f[:,::-1].astype(np.int32)
def mesh(groups,h,lo=None,hi=None): V,lo=sculpt(groups,h,lo,hi);return polyg(V,lo,h)
