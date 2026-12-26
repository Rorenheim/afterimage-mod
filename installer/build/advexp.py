"""angel / demon -> Data/HD/creatures/NAME.bin (CTR4 with one mood). advexp.py NAME"""
import sys,os,struct,numpy as np;from cfg import WORK,OUT,dxt5
H=os.path.dirname(os.path.abspath(__file__));R=os.path.dirname(os.path.dirname(H))
import paint as P,advbase,rig,advhair;from meshkit import raster,nrm,SK,FUR,EYE,TOOTH,GUM,TONG,CLAW,PAD,WHISK,SW,PS;from paint import srgb
from scipy.ndimage import distance_transform_edt as edt
n=sys.argv[1];N=4096;ang=n=='angel';D=np.load(f'{WORK}/d_{n}.npz');V5,N5=D['V'].astype(float),D['N'].astype(float);B3=advbase.load(n,3);B4=advbase.load(n,4);C=B3['C'];LAY=os.path.dirname(os.path.abspath(__file__));LS=1.
f3=B3['F'];rn=B3['names'];n3,n4=len(B3['V']),len(B4['V']);ey=rn.index('eye');k3=B3['R']!=ey
us={'hair':.45,'robe':.75,'face':1.75,'ear':1.5,'lid':1.75,'hand':1.35,'foot':1.1,'neck':.7,'mouth':1.,'horn':.9,'wing':1.,'limb':1.,'skin':1.,'lip':1.9,'teeth':1.2,'tongue':1.}
cz=V5[f3].mean(1);sc=np.array([us.get(rn[i],1.) for i in B3['R']])
if not ang: sc=np.where((cz[:,2]>36)&(cz[:,1]<6)&(np.abs(cz[:,0])<16),1.9,sc)
u3=np.load(f'{LAY}/layout_{n}.npz')['uv'].astype(float)/65535*LS;assert len(u3)==k3.sum();u3[...,1]=1-u3[...,1]
a,b,g=u3[:,0],u3[:,1],u3[:,2];x,y,z=(a+b)/2,(b+g)/2,(g+a)/2;uv=np.concatenate([np.stack(t,1) for t in((a,x,z),(x,b,y),(z,y,g),(x,y,z))]);F=B4['F'][np.tile(k3,4)];V=V5[:n4];Nv=P.normals(V,F);print('uv',uv.min().round(3),uv.max().round(3),'tris',len(F))
DT=np.dtype([('p','<i2',(3,4)),('n','i1',(3,4)),('d','<u4',4),('b','u1',4),('w','u1',4),('uv','<u2',2),('u2','<u2',2),('x','u1',4)]);VB=[];IB=[];nv=0
def add(p,nn,b,w,uv_,x,q,d0=None):
    global nv
    o=np.zeros(len(p),DT);o['p'][:,:,:3]=np.rint(np.clip(p[:,SW]/PS,-1,1)*32767)[:,None];o['n'][:,:,:3]=np.rint(np.clip(nn[:,SW],-1,1)*127)[:,None];d=np.full((len(p),4,3),.5)
    if d0 is not None: d[:,0]=d0*.5+.5
    k=np.rint(d*1023).astype('u4');o['d']=k[...,0]|k[...,1]<<10|k[...,2]<<20;o['b']=b;k=np.rint(w*255).astype(int);k[:,0]+=255-k.sum(1);o['w']=k;o['uv']=np.rint(np.clip(uv_,0,1)*65535);o['x']=x;VB.append(o);IB.append(np.asarray(q)+nv);nv+=len(o)
key=np.c_[F.ravel(),np.rint(uv.reshape(-1,2)*65535)].astype(np.int64);_,i,j=np.unique(key[:,0]*2**34+key[:,1]*2**17+key[:,2],return_index=True,return_inverse=True);c=F.ravel()[i];add(V[c],Nv[c],D['b'][c],D['w'][c],uv.reshape(-1,2)[i],np.zeros((len(c),4),'u1'),j.reshape(-1,3))
NU,NW=48,36;AA,BB=np.meshgrid(np.linspace(0,2*np.pi,NU+1),np.linspace(0,np.pi,NW+1));dr=np.stack([np.sin(BB)*np.cos(AA),np.sin(BB)*np.sin(AA),np.cos(BB)],-1).reshape(-1,3);q=np.array([(a_,a_+1,a_+NU+1,a_+1,a_+NU+2,a_+NU+1) for j in range(NW) for a_ in range(j*(NU+1),j*(NU+1)+NU)]).reshape(-1,3)
for s in(1,-1):
    k=D['r_eye']&(V5[:,0]*s>0);e=V5[k];c0=(e.min(0)+e.max(0))/2;r=np.ptp(e[:,2])/2*.955;lk=np.array((0,-1.,0));u=np.array((1.,0,0));up=np.array((0,0,1.));p=(dr[:,:1]*u+dr[:,1:2]*up+dr[:,2:]*lk);bl=1+.05*np.clip((dr[:,2]-.88)/.12,0,1)**1.2;i=np.argmax(k);x=np.zeros((len(dr),4),'u1');x[:,0]=EYE;add(c0+p*r*bl[:,None],p,np.tile(D['b'][i],(len(dr),1)),np.tile(D['w'][i],(len(dr),1)),np.zeros((len(dr),2)),x,q,dr);print('eye',c0.round(2),'r',r.round(2),'bone',D['b'][i][0])
body=sum(len(i)*3 for i in IB)
# strands as cards, coloured at every point from the surface under them
uvd=np.zeros((n4,2));uvd[F.ravel()]=uv.reshape(-1,2)
from scipy.spatial import cKDTree
hs=np.zeros(n4,bool);hm=D['r_hair'][:n4][F].all(1);hf=F[hm];huv=uv[hm];hs[hf.ravel()]=1;uvh=np.zeros((n4,2));uvh[hf.ravel()]=huv.reshape(-1,2);hi=np.where(hs)[0];kh=cKDTree(V[hi])
Sg=9 if ang else 7;HR=[]
for px,cnt,wd in((420,34000,.36),(150,13000,.62),(0,4500,1.1)) if ang else((420,11000,.34),(150,5000,.55),(0,2000,.9)):
    X,hc,I=advhair.grow(n,cnt,Sg);T=nrm(np.gradient(X,axis=1));nn=N5[I];rg=np.random.default_rng(8);ro=rg.normal(0,.55,cnt)[:,None,None];sd=nrm(np.cross(nn,T));sd=sd*np.cos(ro)+nn*np.sin(ro);t=np.linspace(0,1,Sg);w_=(wd*rg.uniform(.7,1.25,cnt))[:,None,None]*.5*np.interp(t,[0,.15,.6,1],[.7,1,.9,.35])[None,:,None]
    pp=np.stack([X-sd*w_,X+sd*w_],2).reshape(-1,3);rp=lambda y:np.repeat(y.reshape(cnt*Sg,-1),2,0);nr=hi[kh.query(V5[I].reshape(-1,3))[1]];x=np.zeros((cnt*Sg*2,4),'u1');x[:,0]=FUR;x[:,1]=np.tile(np.repeat(np.rint(t*255),2),cnt);x[:,2]=np.repeat(rg.integers(0,127,cnt),Sg*2)*2+np.tile([0,1],cnt*Sg);j=np.arange(cnt)[:,None]*Sg*2;s0=sum(len(i)*3 for i in IB);qq=np.concatenate([y for k in range(Sg-1) for y in(np.c_[j+2*k,j+2*k+1,j+2*k+2],np.c_[j+2*k+1,j+2*k+3,j+2*k+2])])
    add(pp,rp(nn),rp(D['b'][I].reshape(-1,4)),rp(D['w'][I].reshape(-1,4)).astype(float),np.repeat(uvh[nr],2,0),x,qq,np.repeat(np.sqrt(np.clip(hc.reshape(-1,3),0,1)),2,0));HR.append((px,s0,len(qq)*3))
VBf,IBf=np.concatenate(VB),np.concatenate(IB).astype('<u4');print('verts',len(VBf),'body tris',body//3,'hair tris',[h[2]//3 for h in HR],'MB',round(VBf.nbytes/1e6))
Im,Bm=raster(uv,N);ok=Im>=0;t=Im[ok];b_=np.c_[1-Bm[ok].sum(1),Bm[ok]][...,None];fi=edt(~ok,return_distances=False,return_indices=True);p=(V[F[t]]*b_).sum(1);nn=nrm((Nv[F[t]]*b_).sum(1));print('texels %.2f'%ok.mean())
dst,i=cKDTree(V5).query(p,k=4,workers=-1);g=(N5[i]*nn[:,None]).sum(2)>-.1;w=(g+1e-4)/(dst+.02)**2;w/=w.sum(1,keepdims=True);s=lambda A:(A[i]*(w[...,None] if A.ndim>1 else w)).sum(1)
rough=s(D['ro']);co=s(D['col'])
from paint import noise
nz=noise(p,.11,201,2);co=co*(1+.09*nz)[:,None]
im=np.zeros((N,N,4),'f4');im[ok]=np.c_[np.clip(co,0,1)**(1/2.2),1-.5*np.clip((rough-.45)/.35,0,1)];tx=(im[tuple(fi)]*255+.5).astype('u1')
e1,e2=uv[:,1]-uv[:,0],uv[:,2]-uv[:,0];q=V[F];dp=lambda k:q[:,k]-q[:,0];dt=e1[:,0]*e2[:,1]-e1[:,1]*e2[:,0];dt=np.where(abs(dt)<1e-12,1e-12,dt);Tt=((dp(1)*e2[:,1:]-dp(2)*e1[:,1:])/dt[:,None])[t];Bt=((dp(2)*e1[:,:1]-dp(1)*e2[:,:1])/dt[:,None])[t];Tn=nrm(Tt-nn*(Tt*nn).sum(1,keepdims=True));Bn=nrm(Bt-nn*(Bt*nn).sum(1,keepdims=True)-Tn*(Bt*Tn).sum(1,keepdims=True))
gr=np.stack([noise(p+d_,.10,202,2) for d_ in((.03,0,0),(0,.03,0),(0,0,.03))],1)-noise(p,.10,202,2)[:,None];ns=nrm(s(N5)-gr*.22);im=np.zeros((N,N,2),'f4');im[ok]=np.c_[(ns*Tn).sum(1),(ns*Bn).sum(1)];nm=np.rint(im[tuple(fi)]*127).astype('i1')
pr=C.M['base']['parts'][0]['prims'];ob=np.concatenate([q['bone'] for q in pr]);raw=np.concatenate([q['raw'][:,:3] for q in pr]);nr=len(ob);nb=len(C.par);cnt=[len(q['p']) for q in pr]+[0,0];pal=np.zeros((10,3,4),'f4')
pal[EYE,:,:3]=srgb('6fc49a' if ang else 'f07a18');pal[EYE,:,3]=.21 if ang else .19;pal[9,:,:3]=srgb('2f7a5c' if ang else '8e1a06');pal[9,:,3]=0;pal[1,:,:3]=srgb('ddd6cb' if ang else 'b98040');pal[1,:,3]=.54
iv=np.repeat(np.linalg.inv(rig.mats(C.world()))[None,:,:,:3],3,0).astype('<f4')
fn=f'{OUT}/Data/HD/creatures/{n}.bin';fo=open(fn+'.new','wb');wr=lambda a_,ty:fo.write(np.ascontiguousarray(a_).astype(ty).tobytes())
fo.write(struct.pack('<4s13I f',b'CTR4',len(pr),*cnt[:3],nb,1,0,0,body,len(VBf),IBf.size,len(HR),N,1.));wr(ob,'<u4');wr(raw,'<f4');wr(np.zeros(12*nr*3),'<f4');wr(np.zeros(1),'<u4');wr(iv,'<f4');wr(pal,'<f4')
for h in HR: fo.write(struct.pack('<f3I',*h,0))
fo.write(VBf.tobytes());fo.write(IBf.tobytes())
b=dxt5(tx);fo.write(struct.pack('<I',len(b)));fo.write(b);fo.write(nm.tobytes())
from meshkit import strands
im=strands();fo.write(struct.pack('<I',im.shape[0])+im.tobytes());fo.close();os.replace(fn+'.new',fn);print(n,'file MB',round(os.path.getsize(fn)/1e6))
