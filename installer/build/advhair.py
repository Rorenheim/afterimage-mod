"""strands that follow the hair flow of the dense sculpt. advhair.py NAME count: S [n,seg,3], c colours, i nearest dense point, w width"""
import sys,os,numpy as np;from cfg import WORK
H=os.path.dirname(os.path.abspath(__file__));R0=os.path.dirname(os.path.dirname(H))
from paint import noise,sst,srgb;from scipy.spatial import cKDTree
nrm=lambda a:a/np.maximum(np.linalg.norm(a,axis=-1,keepdims=True),1e-9)
def grow(n,cnt,seg=9,seed=5):
    Z=np.load(f'{WORK}/d_{n}.npz');V,F,N,D,uv,col=Z['V'].astype(float),Z['F'],Z['N'].astype(float),Z['D'].astype(float),Z['uv'],Z['col'];h=Z['r_hair'];rg=np.random.default_rng(seed);f=F[h[F].all(1)];a=np.linalg.norm(np.cross(V[f[:,1]]-V[f[:,0]],V[f[:,2]]-V[f[:,0]]),axis=1)
    c=V[f].mean(1);head=np.zeros(len(f));small=((c[:,2]>38)&(c[:,1]<-5)) if n=='angel' else np.zeros(len(f),bool);must=((c[:,2]<=30)&(c[:,1]<-13)&(c[:,2]>4)) if n=='angel' else small;w=a*np.where(small,3.2,np.where(must,1.5,1.));v_=uv[f].mean(1)[:,1]
    t=rg.choice(len(f),cnt,p=w/w.sum());b=rg.dirichlet((1,1,1),cnt)[...,None];p=(V[f[t]]*b).sum(1);k=np.where(h)[0];kd=cKDTree(V[k]);sm=small[t];L=np.where(sm,rg.uniform(1.6,4.2,cnt),rg.uniform(4,9.5,cnt)) if n=='angel' else rg.uniform(3,8.5,cnt);lift=rg.uniform(.05,.42,cnt)*np.where(sm,.9,1.);S=[];I=[];q=p.copy();cl=noise(p,1.5,7,2);j=rg.normal(0,.10,(cnt,3))
    d=nrm(D[k[kd.query(q)[1]]]);
    for s in range(seg):
        e,i=kd.query(q,k=4,workers=-1);i=k[i];w_=1/(e+.05);w_/=w_.sum(1,keepdims=True);n_=nrm((N[i]*w_[...,None]).sum(1));dd=nrm((D[i]*w_[...,None]).sum(1));far=sst(.35,1.1,e[:,0])[:,None];d=nrm((d*.35+dd*.65)*(1-far)+d*far+j*.35);pl=(V[i]*w_[...,None]).sum(1);off=((q-pl)*n_).sum(1);u=s/(seg-1);want=lift*(.15+.95*np.sin(np.pi*min(u*.62,1)))+.18*cl*u-.12*(s==0)
        r=q+n_*(want-off)[:,None]*(1-far);S.append(r);I.append(i[:,0]);q=r+nrm(d-n_*(d*n_).sum(1,keepdims=True)*(1-far))*(L/(seg-1))[:,None]
    S=np.stack(S,1);I=np.stack(I,1);kc=np.where(h&(Z['r_hair'])&~np.any([Z[q] for q in Z.files if q[:2]=='r_' and q!='r_hair'],0))[0] if n=='angel' else k;cc=col[kc[cKDTree(V[kc]).query(S.reshape(-1,3),workers=-1)[1]]].reshape(S.shape) if n=='angel' else col[I];c=cc*(1+rg.normal(0,.10,cnt))[:,None,None]*np.linspace(.85,1.2,seg)[None,:,None];return S,np.clip(c,0,1),I
