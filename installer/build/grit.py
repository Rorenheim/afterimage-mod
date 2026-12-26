"""darkens and dirties a finished coat until it carries the colours of the original creature.
The original is measured, never copied: its skin gives one broad regional colour per spot (blurred over a hand's width);
stripes, hair and details stay those of the new coat."""
import sys,os,numpy as np
H=os.path.dirname(os.path.abspath(__file__));
import paint as P;from paint import srgb,sst,mix,noise;from cbn import Cbn;from scipy.spatial import cKDTree
SW=[0,2,1];LU=np.array([.2126,.7152,.0722]);lin=lambda c:np.where(c<=.04045,c/12.92,((c+.055)/1.055)**2.4)
def points(C,sh,n=60000):
    """evenly spread points on the original with their colour (linear), blender axes"""
    r=np.random.default_rng(2);X=[];K=[];ar=[]
    V=C.verts(C.world(sh),sh)
    for v,q in zip(V,C.M[sh]['parts'][0]['prims']):
        v=v[:,SW];f=q['f'].astype(int);a=np.linalg.norm(np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]),axis=1);t=r.choice(len(f),n,p=a/a.sum());u=r.random((n,2));k=u.sum(1)>1;u[k]=1-u[k];b=np.c_[1-u.sum(1),u][...,None]
        uv=(q['uv'][f[t]]*b).sum(1)%1;im=C.M[sh]['tex'][q['skin']];h,w=im.shape[:2];X.append((v[f[t]]*b).sum(1));K.append(lin(im[(uv[:,1]*h).astype(int)%h,(uv[:,0]*w).astype(int)%w,:3]/255.));ar.append(a.sum())
    ar=np.array(ar);m=[int(n*x/ar.sum()) for x in ar];return np.concatenate([x[:i] for x,i in zip(X,m)]),np.concatenate([x[:i] for x,i in zip(K,m)])
def hsv(c):
    c=np.clip(c,0,1)**(1/2.2);v=c.max(1);return np.where(v>0,1-c.min(1)/np.maximum(v,1e-6),0),v
def apply(sp,mood,v,N,fur,skin,bare,limb,dirt=1.,rad=3.2,k=None,tone=None,sat=None):
    """v: rest points; fur, skin: linear colours; bare 0..1; limb 0..1 where hands and feet are"""
    k=k or dict(good=.55).get(mood,.92);tone=tone or dict(C=.84,evil=.88,good=.74).get(mood,.84);sat=sat or dict(good=.85).get(mood,.95)
    C=Cbn(sp) if isinstance(sp,str) else sp;sh=dict(C='base').get(mood,mood);X,K=points(C,sh);v=np.asarray(v,float);r=np.random.default_rng(3);s=r.choice(len(v),min(len(v),50000),replace=False)
    kx,ks=cKDTree(X),cKDTree(v[s]);q=v[s[:14000]]
    def broad(t,c,p,m=160):
        d,i=t.query(p,k=m,workers=-1);w=np.exp(-(d/rad)**2)+1e-9*np.exp(-d);w/=w.sum(1,keepdims=True);return (c[i]*w[...,None]).sum(1)
    A,B=broad(kx,K,q),broad(ks,fur[s],q);kq=cKDTree(q);d,i=kq.query(v,k=12,workers=-1);w=1/(d+.15)**2;w/=w.sum(1,keepdims=True);A=(A[i]*w[...,None]).sum(1);B=(B[i]*w[...,None]).sum(1)
    g=np.clip((A+.004)/(B+.004),.06,2.2);out=fur*g**k;ref=hsv(K)
    if mood=='good': l=(out@LU)[:,None];out=np.clip(l+(out-l)*.62,0,1)*np.array([1.03,1.,.90])
    # pure black marks stay black, everything else gets uneven, weathered and dirty
    a,b,c=noise(v,9,211,3),noise(v,3.2,212,3),noise(v,.9,213,2);up=np.clip(N[:,2],-1,1)
    tn=1+.30*a+.20*b+.10*c;tn*=1-.20*sst(-.05,-.75,up)
    mud=np.clip(sst(.25,.95,limb+.30*b)*.75+sst(.35,.75,a*.6+b*.6)*.35+sst(9,0,v[:,2]+3*b)*.45,0,.85)*dirt
    mc=srgb({'C':'2e2013','evil':'120b09','good':'5a4a3c'}.get(mood,'2e2013'));out=out*tn[:,None];out=mix(out,mc*(1+.35*c[:,None]),mud*(.75 if mood!='good' else .5))
    # last: typical brightness and saturation the same as the original's
    for _ in range(3):
        S,V=hsv(out[s]);out=out*np.clip((np.median(ref[1])*tone/np.median(V))**2.2,.4,1.6);l=(out@LU)[:,None];S,_v=hsv(out[s]);out=np.clip(l+(out-l)*np.clip(np.median(ref[0])*sat/max(np.median(S),.02),.6,1.25),0,1)
    S,V=hsv(out[s]);print(sp if isinstance(sp,str) else '',mood,'original s %.2f v %.2f (%.2f-%.2f)'%(np.median(ref[0]),np.median(ref[1]),*np.percentile(ref[1],[10,90])),'now s %.2f v %.2f (%.2f-%.2f)'%(np.median(S),np.median(V),*np.percentile(V,[10,90])))
    gs=np.clip(g**(k*.75),.10,1.5);sk=skin*gs*(1+.25*b+.12*c)[:,None];l=(sk@LU)[:,None];sk=(l+(sk-l)*.62)*.62;sk=mix(sk,mc,mud*.45);return out,np.clip(sk,0,1)
