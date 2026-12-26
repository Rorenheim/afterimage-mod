"""shared painting and grooming tools for all creatures (numpy/numba). Colours are linear RGB functions of the NORMAL rest pose;
 evil/good sculpts are carried back to it with warp(), so one pattern fits every mood."""
import numpy as np
from numba import njit,prange
from clay import _prim,pack,field
def srgb(h): c=np.array([int(h[i:i+2],16) for i in (0,2,4)])/255;return np.where(c<=.04045,c/12.92,((c+.055)/1.055)**2.4)
def sst(a,b,x): t=np.clip((x-a)/(b-a),0,1);return t*t*(3-2*t)
def mix(a,b,t): t=np.asarray(t)[...,None];return a*(1-t)+b*t
@njit(cache=True)
def _h(i,j,k,s): n=(i*374761393+j*668265263+k*2147483647+s*1274126177)&0xffffffff;n=((n^(n>>13))*1274126177)&0xffffffff;return ((n^(n>>16))&0xffff)/32767.5-1
@njit(parallel=True,cache=True)
def _noise(P,s):
    o=np.empty(len(P))
    for q in prange(len(P)):
        x,y,z=P[q];i,j,k=int(np.floor(x)),int(np.floor(y)),int(np.floor(z));u,v,w=x-i,y-j,z-k;u=u*u*u*(u*(u*6-15)+10);v=v*v*v*(v*(v*6-15)+10);w=w*w*w*(w*(w*6-15)+10);r=0.
        for a in range(2):
            for b in range(2):
                for c in range(2): r+=_h(i+a,j+b,k+c,s)*(u if a else 1-u)*(v if b else 1-v)*(w if c else 1-w)
        o[q]=r
    return o
def noise(P,scale,seed=0,oct=1): return sum(_noise(np.ascontiguousarray(np.asarray(P,float)/scale*2**i),seed+i)*.5**i for i in range(oct))/sum(.5**i for i in range(oct))
def groups_dist(G,P):
    """distance of every point to each named group"""
    o={}
    for g in G:
        A=[w for w in g.S if w[1]==0]
        if not A or g.join<0: continue
        c=type(g)();c.S=A;S,I,J=pack([c]);d=field(S,I,J,P);o[g.name]=np.minimum(o[g.name],d) if g.name in o else d
    return o
def soft(D,names,tau=.6):
    X=np.stack([D[n] for n in names]);w=np.exp(-(X-X.min(0))/tau);return dict(zip(names,w/w.sum(0)))
def chain(P,C):
    """nearest place on a polyline: (length along it, distance, tangent, offset vector)"""
    C=np.array(C,float);L=np.r_[0,np.cumsum(np.linalg.norm(np.diff(C,axis=0),axis=1))];bd=np.full(len(P),1e9);s=np.zeros(len(P));T=np.zeros((len(P),3));O=np.zeros((len(P),3))
    for i in range(len(C)-1):
        v=C[i+1]-C[i];l=np.linalg.norm(v);t=(P-C[i])@v/l**2;tc=np.clip(t,0 if i else -9,1 if i<len(C)-2 else 9);q=P-C[i]-tc[:,None]*v;d=np.linalg.norm(q,axis=1);k=d<bd;bd[k]=d[k];s[k]=L[i]+tc[k]*l;T[k]=v/l;O[k]=q[k]
    return s,bd,T,O
@njit(parallel=True,cache=True)
def _lines(P,A,B,ra,rb):
    o=np.empty(len(P))
    for q in prange(len(P)):
        m=1e9
        for i in range(len(A)):
            v=B[i]-A[i];l=v@v;t=min(1.,max(0.,((P[q]-A[i])@v)/max(l,1e-9)));e=P[q]-A[i]-v*t;d=np.sqrt(e@e)-(ra[i]+(rb[i]-ra[i])*t)
            if d<m: m=d
        o[q]=m
    return o
def curves(P,L):
    """signed distance to hand-drawn tapered brush lines: [(points,widths)]"""
    from clay import Clay
    A,B,a,b=[],[],[],[]
    for pts,w in L:
        c=Clay();c.path(pts,w,sym=False,n=6)
        for r in c.S: A.append(r[3:6]);B.append(r[6:9]);a.append(r[9]);b.append(r[10])
    return _lines(np.ascontiguousarray(P),np.array(A),np.array(B),np.array(a),np.array(b))
@njit(parallel=True,cache=True)
def _warp(P,A,B,R,tau):
    n=len(A);O=np.empty_like(P)
    for q in prange(len(P)):
        d=np.empty(n);m=1e9
        for i in range(n):
            d[i]=_prim(A[i],P[q,0],P[q,1],P[q,2])
            if d[i]<m: m=d[i]
        s=np.zeros(3);W=0.
        for i in range(n):
            e=(d[i]-m)/tau
            if e>7: continue
            w=np.exp(-e);a=A[i];b=B[i];v=P[q]-a[3:6]
            if a[0]==0:
                l=np.empty(3)
                for k in range(3): l[k]=(a[9+3*k]*v[0]+a[10+3*k]*v[1]+a[11+3*k]*v[2])*b[6+k]/a[6+k]
                y=np.empty(3)
                for k in range(3): y[k]=b[3+k]+b[9+k]*l[0]+b[12+k]*l[1]+b[15+k]*l[2]
            else:
                ua=a[6:9]-a[3:6];la=np.sqrt(ua@ua)+1e-6;ua=ua/la;ub=b[6:9]-b[3:6];lb=np.sqrt(ub@ub)+1e-6;ub=ub/lb;t=v@ua;pr=v-ua*t;h=min(1.,max(0.,t/la));rs=(b[9]+(b[10]-b[9])*h)/(a[9]+(a[10]-a[9])*h);M=R[i];al=t*lb/la if 0<=t<=la else (t*rs if t<0 else lb+(t-la)*rs)
                y=np.empty(3)
                for k in range(3): y[k]=b[3+k]+ub[k]*al+(M[k,0]*pr[0]+M[k,1]*pr[1]+M[k,2]*pr[2])*rs
            s+=y*w;W+=w
        O[q]=s/W
    return O
def match(GA,GB):
    """pairs of strokes shared by two moods"""
    A,B=[],[]
    for a,b in zip([g for g in GA if g.join>=0],[g for g in GB if g.join>=0]):
        assert a.name==b.name;x=[w for w in a.S if w[1]==0 and w[19]==0];y=[w for w in b.S if w[1]==0 and w[19]==0];assert len(x)==len(y),(a.name,len(x),len(y));A+=x;B+=y
    return np.array(A),np.array(B)
def warp(P,A,B,tau=.5):
    R=np.tile(np.eye(3),(len(A),1,1))
    for i,(a,b) in enumerate(zip(A,B)):
        if a[0]==1:
            u=a[6:9]-a[3:6];v=b[6:9]-b[3:6];u=u/(np.linalg.norm(u)+1e-9);v=v/(np.linalg.norm(v)+1e-9);c=np.cross(u,v);d=u@v
            if d>-.99: K=np.array([[0,-c[2],c[1]],[c[2],0,-c[0]],[-c[1],c[0],0]]);R[i]=np.eye(3)+K+K@K/(1+d)
    return _warp(np.ascontiguousarray(np.asarray(P,float)),A,B,R,tau)
def normals(v,f):
    n=np.zeros_like(v,float);k=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]])
    for i in range(3):
        for c in range(3): n[:,c]+=np.bincount(f[:,i],k[:,c],len(v))
    if (v[f[:,0]]*np.cross(v[f[:,1]],v[f[:,2]])).sum()<0: n=-n                      # always outward
    return n/(np.linalg.norm(n,axis=1)[:,None]+1e-12)
def groom(v,f,N,att,seed=1,K=7,clump=.6,cd=.07,frizz=.05,mult=1.):
    """att per vertex: dens (hairs per square unit), len, dir (3), lift, col(3). returns strand points [n,K,3], colours, radius scale"""
    rng=np.random.default_rng(seed);ar=np.linalg.norm(np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]),axis=1)/2;e=ar*att['dens'][f].mean(1)*mult;c=np.floor(e+rng.random(len(e))).astype(int);t=np.repeat(np.arange(len(f)),c)
    a,b=rng.random((2,len(t)));k=a+b>1;a[k]=1-a[k];b[k]=1-b[k];w=np.stack([1-a-b,a,b],1);I=f[t];g=lambda x:(x[I]*(w[...,None] if x.ndim>1 else w)).sum(1)
    p,n,d,l,li,col=g(v),g(N),g(att['dir']),g(att['len']),g(att['lift']),g(att['col']);n/=np.linalg.norm(n,axis=1)[:,None]+1e-9;l=l*rng.uniform(.72,1.12,len(l));d=d+rng.normal(0,.13,d.shape);d-=n*(d*n).sum(1)[:,None];d/=np.linalg.norm(d,axis=1)[:,None]+1e-9
    s=np.linspace(0,1,K);X=np.empty((len(p),K,3));X[:,0]=p-n*.02;q=X[:,0]
    for i in range(1,K):
        u=(s[i]+s[i-1])/2;r=d+n*(li*(1-1.15*u)+.05)[:,None]+np.array([0,0,-.22])*(u*np.minimum(l,2)/2)[:,None];r/=np.linalg.norm(r,axis=1)[:,None];q=q+r*(l/(K-1))[:,None];X[:,i]=q
    from scipy.spatial import cKDTree
    m=rng.random(len(p))<cd;J=np.flatnonzero(m);_,j=cKDTree(p[J]).query(p,workers=-1);j=J[j];o=X[j]+(p-p[j])[:,None]*.25;cl=clump*np.clip(l/.9,.25,1)
    z=(cl[:,None]*s[None]**1.4)[...,None];sc=np.minimum(1,l/np.maximum(l[j],1e-6))[:,None,None];tip=p[:,None]+(o-p[:,None])*1.;X=X*(1-z)+(tip*sc+X*(1-sc))*z;X[:,1:]+=np.cumsum(rng.normal(0,frizz,(len(p),K-1,3))*(l/(K-1))[:,None,None],1);return X.astype('f4'),(col*(1+rng.normal(0,.09,len(p)))[:,None]).clip(0,1).astype('f4'),l.astype('f4')
