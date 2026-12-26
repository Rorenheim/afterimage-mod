"""the original creature, refined. The game's own mesh, bones, joint weights, moods and body shapes; only finer.
 O=load('ape',4): V {base,evil,good,fat,thin,strong,weak} fine points in blender axes and game units, F faces, W point x bone weights, uv per corner, eyes"""
import sys,os,numpy as np,scipy.sparse as sp
H=os.path.dirname(os.path.abspath(__file__));
import paint as P
from advbase import loop;from cbn import Cbn,species
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree
SW=[0,2,1];SH=('base','evil','good','fat','thin','strong','weak')
def load(n,levels=4,inflate=2,C=None):
    C=C or species(n);pr=C.M['base']['parts'][0]['prims'];cat=lambda s:np.concatenate([v[:,SW] for v in C.verts(C.world(s) if s in C.W else C.world('base'),s)]);X={s:cat(s) for s in SH}
    o=np.cumsum([0]+[len(q['p']) for q in pr]);bo=np.concatenate([q['bone'] for q in pr]).astype(int);uv=np.concatenate([q['uv'] for q in pr]);F=np.concatenate([q['f'].astype(int)+o[i] for i,q in enumerate(pr)]);ly=np.concatenate([np.full(len(q['f']),i) for i,q in enumerate(pr)])
    # points at one place in the normal, evil and good shape are one point
    K=np.concatenate([X[s] for s in SH[:3]],1);k=cKDTree(K).query_pairs(.05,output_type='ndarray');c,l=connected_components(sp.coo_matrix((np.ones(len(k)),(k[:,0],k[:,1])),shape=(len(K),)*2),False);cnt=np.bincount(l,minlength=c);G=l[F];ok=(G[:,0]!=G[:,1])&(G[:,1]!=G[:,2])&(G[:,0]!=G[:,2]);G,F_,ly=G[ok],F[ok],ly[ok];A=sp.csr_matrix((1/cnt[l],(l,np.arange(len(K)))),shape=(c,len(K)))
    u,i_,c_=np.unique(np.sort(G,1),axis=0,return_inverse=True,return_counts=True);i_=i_.ravel()
    if (c_>1).any():                                                    # ear tips of the cats: the same triangle twice, once per side; keep the side that faces forward
        B0=(A@X['base'])[G];ny=np.cross(B0[:,1]-B0[:,0],B0[:,2]-B0[:,0])[:,1];ok=np.ones(len(G),bool)
        for j in np.flatnonzero(c_>1): t=np.flatnonzero(i_==j);ok[t]=False;ok[t[np.argmin(ny[t])]]=True
        G,F_,ly=G[ok],F_[ok],ly[ok]
    M=sp.identity(c,format='csr');f=G;cr=np.zeros((0,2),int);tu=uv[F_].astype(float);lab=np.arange(len(G))
    for _ in range(levels): s_,f,cr=loop(f,M.shape[0],cr);M=s_@M;lab=np.tile(lab,4);a,b,g=tu[:,0],tu[:,1],tu[:,2];x,y,z=(a+b)/2,(b+g)/2,(g+a)/2;tu=np.concatenate([np.stack(t,1) for t in((a,x,z),(x,b,y),(z,y,g),(x,y,z))])
    N=M[:c];I=sp.identity(c,format='csr');Q=I
    for _ in range(inflate): Q=I+(I-N)@Q                              # pushes the smooth surface back out through the original points
    T=(M@Q@A).tocsr();W=(M@A@sp.csr_matrix((np.ones(len(K)),(np.arange(len(K)),bo)),shape=(len(K),len(C.par)))).tocsr();return dict(C=C,V={s:T@X[s] for s in SH},F=f,W=W,uv=tu,tri=lab,lay=ly[lab],X=X,n=[M.shape[0]],e=(G,c))
