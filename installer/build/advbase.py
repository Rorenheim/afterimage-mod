"""the original angel / demon mesh -> fine, smooth surface that keeps its bones. coordinates: blender axes at the game's rest pose
 B=load('angel'): V fine points, F faces, R region of each face (names in B['names']), W sparse point x bone weights, sharp edges kept where materials meet"""
import sys,os,numpy as np,scipy.sparse as sp
H=os.path.dirname(os.path.abspath(__file__));R0=os.path.dirname(os.path.dirname(H));
import advref,ctr_sub as S
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree
SW=[0,2,1]
RA=[('hair',.52,.93,0,.61),('lid',0,.19,.22,.376),('eye',0,.18,.376,.533),('ear',0,.19,.534,.75),('neck',.19,.52,.55,.70),('mouth',.405,.545,.655,.80),('dia',.19,.31,.69,.81),('foot',.54,1,.605,.80),('hand',.52,1,.80,1),('robe',0,.53,.76,1),('face',0,.53,0,.54)]
def region(n,u,v,box):
    if n=='angel':
        for k,a,b,d,e in RA:
            if a<=u<=b and d<=v<=e: return k
        return 'misc'
    if v<.5: return 'skin'
    if u<.5: return 'skin'
    if v<.75: return 'eye' if u>.75 else ('wing' if box[1]>25 else 'mouth')
    return 'skin' if u<.75 else ('horn' if v>.87 else 'limb')
def loop(F,n,cre):
    """one step with sharp edges. cre: set array of sorted vertex pairs (m,2)"""
    U,FE,c=S.edges(F);m=len(U);key=lambda e:e[:,0].astype(np.int64)*n+e[:,1];sh=(c!=2)|np.isin(key(U),key(np.sort(cre,1)) if len(cre) else [])
    I=[];J=[];V=[]
    def add(i,j,v): i=np.asarray(i);I.append(i);J.append(np.asarray(j));V.append(np.broadcast_to(v,i.shape).astype(float))
    e=np.arange(m);w=np.where(sh,.5,.375);add(n+e,U[:,0],w);add(n+e,U[:,1],w)
    for k in range(3): q=FE[:,k];g=~sh[q];add(n+q[g],F[g,(k+2)%3],.125)
    ns=np.bincount(U[sh].ravel(),minlength=n);val=np.bincount(U.ravel(),minlength=n);sm=ns<2;cu=ns==2;d=np.maximum(val,3);beta=(5/8-(3/8+np.cos(2*np.pi/d)/4)**2)/d;v=np.arange(n)
    add(v[sm],v[sm],1-(val*beta)[sm]);add(v[cu],v[cu],.75);add(v[~sm&~cu],v[~sm&~cu],1.)
    for a,b in((0,1),(1,0)): g=sm[U[:,a]];add(U[g,a],U[g,b],beta[U[g,a]]);g=cu[U[:,a]]&sh;add(U[g,a],U[g,b],.125)
    M=sp.csr_matrix((np.concatenate(V),(np.concatenate(I),np.concatenate(J))),shape=(n+m,n));A,B,C=F.T;x,y,z=(FE+n).T;s=np.where(sh)[0]
    return M,np.concatenate([np.stack(t,1) for t in((A,x,z),(x,B,y),(z,y,C),(x,y,z))]),np.concatenate([np.c_[U[s,0],n+s],np.c_[U[s,1],n+s]])
def load(n,levels=3,inflate=2):
    C=advref.A(n);P=C.M['base']['parts'][0]['prims'];Vs=[v[:,SW] for v in C.verts(C.world())];o=np.cumsum([0]+[len(v) for v in Vs]);V=np.concatenate(Vs);uv=np.concatenate([q['uv'] for q in P]);bo=np.concatenate([q['bone'] for q in P]).astype(int);F=np.concatenate([q['f'].astype(int)+o[i] for i,q in enumerate(P)])
    k=cKDTree(V).query_pairs(.02,output_type='ndarray')
    lab=[]
    for t in F: c=uv[t].mean(0);lab.append(region(n,c[0],c[1],V[t].mean(0)))
    names=sorted(set(lab));lab=np.array([names.index(x) for x in lab])
    # points of one place join when they move with the same bone; else keep both (eyes, lids sit inside the head)
    solid=np.array([names.index(x) for x in('eye','lid') if x in names]);vr=np.zeros(len(V),int);vr[F.ravel()]=np.repeat(np.isin(lab,solid)*(lab+1),3);k=k[vr[k[:,0]]==vr[k[:,1]]]
    c,l=connected_components(sp.coo_matrix((np.ones(len(k)),(k[:,0],k[:,1])),shape=(len(V),)*2),False);cnt=np.bincount(l,minlength=c);G=l[F];ok=(G[:,0]!=G[:,1])&(G[:,1]!=G[:,2])&(G[:,0]!=G[:,2]);G=G[ok];lab=lab[ok]
    A=sp.csr_matrix((1/cnt[l],(l,np.arange(len(V)))),shape=(c,len(V)));v0=A@V
    w0=A@sp.csr_matrix((np.ones(len(V)),(np.arange(len(V)),bo)),shape=(len(V),len(C.par)));tu=uv[F][ok].astype(float);toes=fr=None
    if n=='angel':                                                       # feet with five toes, lips, teeth and tongue replace or join the old mesh
        import advparts;k=lab!=names.index('foot');G,lab,tu=G[k],lab[k],tu[k];i=np.unique(G);m=np.full(c,-1);m[i]=np.arange(len(i));G=m[G];v0=v0[i];w0=w0[i];O_,toes,fr=advparts.parts(np.array(C.world())[:,3][:,SW])
        for nm,pv,pf,pw in O_:
            if nm not in names: names.append(nm)
            G=np.r_[G,pf+len(v0)];lab=np.r_[lab,np.full(len(pf),names.index(nm))];tu=np.r_[tu,np.zeros((len(pf),3,2))];v0=np.r_[v0,pv];w0=sp.vstack([w0,sp.csr_matrix(pw)])
        c=len(v0)
    e=np.concatenate([np.sort(G[:,[i,(i+1)%3]],1) for i in range(3)]);el=np.tile(lab,3);q=e[:,0]*c+e[:,1];i=np.argsort(q);q,el,e=q[i],el[i],e[i];d=(q[1:]==q[:-1])&(el[1:]!=el[:-1]);cr=e[1:][d]
    M=sp.identity(c,format='csr');f=G
    for _ in range(levels): s_,f,cr=loop(f,M.shape[0],cr);M=s_@M;lab=np.tile(lab,4);a,b,g=tu[:,0],tu[:,1],tu[:,2];x,y,z=(a+b)/2,(b+g)/2,(g+a)/2;tu=np.concatenate([np.stack(t,1) for t in((a,x,z),(x,b,y),(z,y,g),(x,y,z))])
    K=M[:c];I=sp.identity(c,format='csr');Q=I
    for _ in range(inflate): Q=I+(I-K)@Q
    W=M@w0;O=dict(toes=toes,feet=fr,uv=tu,V=(M@Q@v0),F=f,R=lab,names=names,W=W.tocsr(),C=C,v0=v0,G=G,uv0=uv,F0=F,V0=V)
    return O
