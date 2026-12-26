"""original creature with resculpted face and limbs -> Data/HD/creatures/SPECIES.bin (CTR4). creature.py SPECIES
 body, bones, weights, moods and body shapes are the game's own (orig.py, face.py, facespec.py); textures are painted new over the original's regional tones, in the original's texture layout"""
import sys,os,struct,numpy as np;from cfg import OUT,dxt5,pmap
H=os.path.dirname(os.path.abspath(__file__));R=os.path.dirname(os.path.dirname(H));import paint as P;
from paint import sst,mix,noise,srgb;import grit,rig,marks,hide;from meshkit import raster,nrm,SH,PS,DS,SW,N;from scipy.spatial import cKDTree;import scipy.sparse as sp
SK,FUR,EYE,TOOTH,GUM,TONG,CLAW,PAD,WHISK=range(9);MO=('base','evil','good');TY=dict(tooth=TOOTH,gum=GUM,tongue=TONG,claw=CLAW)
def tone(s,m,n_face=10,n_body=5):
    """the original's colour under every point, averaged over the surface round it so that no old pixel survives"""
    C=s.C;pr=C.M[m]['parts'][0]['prims'];K=np.zeros((len(s.V),3));w=np.zeros(len(s.V))
    for i,q in enumerate(pr):
        k=s.lay==i;im=grit.lin(C.M[m]['tex'][q['skin']][...,:3]/255.);h,wd=im.shape[:2];f=s.F[k].ravel();u=s.uv[k].reshape(-1,2)%1;x,y=u[:,0]*wd-.5,u[:,1]*h-.5;x0,y0=np.floor(x).astype(int),np.floor(y).astype(int);fx,fy=(x-x0)[:,None],(y-y0)[:,None];g=lambda a,b:im[b.clip(0,h-1),a.clip(0,wd-1)]
        c=(g(x0,y0)*(1-fx)+g(x0+1,y0)*fx)*(1-fy)+(g(x0,y0+1)*(1-fx)+g(x0+1,y0+1)*fx)*fy;np.add.at(K,f,c);np.add.at(w,f,1)
    K/=np.maximum(w,1)[:,None]
    for e in s.eyes:                                                      # the painted eye itself must not stain the lids
        d=np.linalg.norm(s.V-np.array(e[:3]),axis=1)/e[3];r=(d>1.9)&(d<2.6)&(s.hw>.5);a=sst(2.1,1.5,d)[:,None]
        if r.any(): K=K*(1-a)+np.median(K[r],0)*a
    for i in range(max(n_face,n_body)): b=np.clip(s.hw+s.lw,0,1) if i>=n_body else 1.;K=K+((s.L@K)-K)*(np.ones(len(K))*b)[:,None]
    return K
def inside(s):
    """points of the mouth's own lining: hidden from the front and from the side, near the lips"""
    if not hasattr(s,'lipL'): return np.zeros(len(s.V))
    mx=getattr(s,'mx',0.);l=getattr(s,'lipU',s.lipL)-(mx,0,0);h=s.hw>.5;z0,z1=min(l[:,2].min(),s.lipL[:,2].min())-1.6,l[:,2].max()+1.6;g=.12;v=s.V-(mx,0,0);k=np.flatnonzero(h&(v[:,2]>z0)&(v[:,2]<z1)&(np.abs(v[:,0])<np.abs(l[:,0]).max()+.5)&(v[:,1]<l[:,1].max()+2.5));a,b,c=np.floor(np.c_[v[k,0],v[k,1],v[k,2]]/g).astype(int).T;f={};q={}
    for i,(x,y,z) in enumerate(zip(a,b,c)):
        for dx in(-1,0,1): t=(x+dx,z);f[t]=min(f.get(t,99.),v[k[i],1]);t=(y+dx,z,v[k[i],0]>0);q[t]=max(q.get(t,0.),abs(v[k[i],0]))
    fr=np.array([v[k[i],1]-f[(a[i],c[i])] for i in range(len(k))]);sd=np.array([q[(b[i],c[i],v[k[i],0]>0)]-abs(v[k[i],0]) for i in range(len(k))]);o=np.zeros(len(v));o[k]=(fr>.28)&(sd>.28)
    for _ in range(3): o=s.L@o
    return sst(.35,.65,o)
def one(a):
    n,m=a;import facespec;s=facespec.build(n,m);s.bind();V=s.V;Nr=P.normals(V,s.F);K=tone(s,m);ins=inside(s);A=facespec.coat(s,m,V,Nr,K);bare=np.clip(np.maximum(A['bare'],ins),0,1);LU=grit.LU
    ref=np.median(grit.hsv(grit.points(s.C,m,30000)[1])[1]);d=((s.L@V-V)*Nr).sum(1);e=np.maximum(np.asarray(np.linalg.norm(s.L@np.abs(V-s.L@V),axis=1)),1e-5)
    for _ in range(2): d=s.L@d
    cu=d/np.percentile(np.abs(d[(s.hw>.5)|(s.lw>.5)]),96);cav=np.clip(np.maximum(np.clip(cu,0,1)*.55,s.cav*.75),0,1)
    n1,n2,n3=noise(V,5,211,3),noise(V,1.7,212,3),noise(V,.5,213,2);c=K*(1+.22*n1+.20*n2+.14*n3)[:,None];l=(c@LU)[:,None];c=l+(c-l)*A.get('sat',.95)
    c=mix(c,srgb(A.get('dark','150a07')),cav*(.35+.45*bare));c*=(1+.30*np.clip(-cu,0,1)*bare)[:,None];c*=(1-.18*sst(-.1,-.8,Nr[:,2]))[:,None]
    c=mix(c,srgb('2a1b12'),(np.clip(s.lw*(.22+.35*n2+.2*n1)+.22*sst(6,0,V[:,2]+2*n1),0,.5)*A.get('dirt',1.)));red=ins[:,None];c=c*(1-red)+(c*.45+srgb('3a0c0c')*.5)*red
    h=s.hard;c=mix(c,(A['nailc'] if 'nailc' in A else srgb(A.get('nail','5a4636')))*(1+(.25 if s.n!='hand' else .10)*n3)[:,None],h*.85);tk=getattr(s,'tusk',None);c=c if tk is None else mix(c,srgb('9c8a60')*(1+.30*n3)[:,None],sst(.35,.75,tk)*.95);c=np.clip(c*(A.get('tone',.86)**2.2),0,1)
    s_,v_=grit.hsv(c[::7]);print(n,m,'points',len(V),'faces',len(s.F),'original v %.2f now %.2f'%(ref,np.median(v_)),'bare %.2f'%bare.mean(),'lining %d'%(ins>.5).sum(),flush=True)
    D=[s.O_V[q]-s.O_V['base'] for q in SH[2:]] if m=='base' else None
    return dict(mod=np.clip((c+.004)/(K+.004),.15,1.7),keep=np.clip(1.15*np.maximum.reduce([bare*(s.hw*.0+A.get('bkeep',1.)),h,ins]),0,1),V=V,N=Nr,col=c,bare=bare,len=A['len']*(1-bare)*(1-h),dir=A['dir'],lift=A['lift'],dens=A['dens'],eyes=np.array(s.eyes),extra=[(q[0],q[1],q[2],s.xw.get(i),q[3]) for i,q in enumerate(s.extra)],pal=A['pal'],F=s.F,uv=s.uv,lay=s.lay,W=s.W,D=D,skull=s.skull,hw=s.hw,lw=s.lw,feat=A.get('feat',.5),hide=A.get('hide'),hsize=A.get('hsize',(.75,.24,1.)),gloss=A.get('gloss',1.),curl=A.get('curl'),fade=getattr(s,'fade',None))
def main(sp_):
    Q=dict(zip(MO,pmap(one,[(sp_,m) for m in MO],3,3.)))
    from cbn import species
    C=species(sp_);KS=getattr(C,'K',1.);B=Q['base'];F,uv,lay,W=B['F'],B['uv'].astype(float),B['lay'],B['W'];NB=len(C.par);pr=C.M['base']['parts'][0]['prims'];assert all((Q[m]['F']==F).all() for m in MO)
    ids=list(C.M['base']['tex']);uq=list(dict.fromkeys(ids.index(q['skin']) for q in pr));Lp=np.array([uq.index(ids.index(q['skin'])) for q in pr]);ly=Lp[lay];T=len(uq)
    print('shape worlds same as base',[bool(np.allclose(C.world(q),C.world('base'),atol=1e-3)) if q in C.W else True for q in SH[2:]])
    at=uv.copy()
    for i in range(T): k=ly==i;a,b=uv[k].min((0,1)),uv[k].max((0,1));b=np.maximum(b-a,1e-6);at[k]=((uv[k]-a)/b*(.996,.996)+.002)*(1/T,1)+(i/T,0)
    # points: one per place and texture position
    key=np.c_[F.ravel(),np.rint(at.reshape(-1,2)*65535).astype(int)];_,ix,inv=np.unique(key,axis=0,return_index=True,return_inverse=True);inv=inv.ravel();vi=F.ravel()[ix];U1=at.reshape(-1,2)[ix];U2=(uv.reshape(-1,2)%1.00001)[ix];X=np.zeros((len(vi),4),'u1');X[:,3]=np.repeat(ly,3)[ix];X[:,1]=0 if B['fade'] is None else np.rint(B['fade'][vi]*255)
    Wd=W.toarray() if W.shape[0]*NB<9e7 else None;b4=np.argsort(-Wd,1)[:,:4];w4=np.take_along_axis(Wd,b4,1);w4/=w4.sum(1,keepdims=True);dl=np.stack(B['D'],1)
    DT=np.dtype([('p','<i2',(3,4)),('n','i1',(3,4)),('d','<u4',4),('b','u1',4),('w','u1',4),('uv','<u2',2),('u2','<u2',2),('x','u1',4)])
    def vb(p,n,d,b,w,uv_,u2,x):
        o=np.zeros(len(b),DT)
        for i in range(3): o['p'][:,i,:3]=np.rint(np.clip(p[i][:,SW]/PS,-1,1)*32767);o['n'][:,i,:3]=np.rint(np.clip(n[i][:,SW],-1,1)*127)
        q=np.rint(np.clip(d/DS*.5+.5,0,1)*1023).astype('u4');o['d']=q[...,0]|q[...,1]<<10|q[...,2]<<20;o['b']=b;k=np.rint(w*255).astype(int);k[:,0]+=255-k.sum(1);o['w']=k;o['uv']=np.rint(np.clip(uv_,0,1)*65535);o['u2']=np.rint(np.clip(u2,0,1)*65535);o['x']=x;return o
    dg=dl[...,SW];VB=[vb([Q[m]['V'][vi] for m in MO],[Q[m]['N'][vi] for m in MO],dg[vi],b4[vi],w4[vi],U1,U2,X)];IB=[inv.reshape(-1,3)];nv=len(vi)
    def add(vv,ii):
        nonlocal nv
        VB.append(vv);IB.append(ii+nv);nv+=len(vv)
    # teeth, gums, tongue, claws: matched by name and order; what a mood does not have shrinks to nothing inside the skin
    E={m:{} for m in MO}
    for m in MO:
        c={}
        for e in Q[m]['extra']: i=c.get(e[0],0);c[e[0]]=i+1;E[m][e[0],i]=e
    kv={m:cKDTree(Q[m]['V']) for m in MO};nt=0
    for ky in dict.fromkeys(k for m in MO for k in E[m]):
        rf=next(m for m in MO if ky in E[m]);nm,x,q,xw,bone=E[rf][ky];M_=[]
        j=kv[rf].query(x.mean(0))[1]
        for m in MO:
            if ky in E[m] and len(E[m][ky][1])==len(x): M_.append(E[m][ky][1])
            else: M_.append(np.repeat((Q[m]['V'][j]-Q[m]['N'][j]*.25)[None],len(x),0)+(x-x.mean(0))*.01)
        if xw is None: w_=np.zeros((len(x),NB));w_[:,bone]=1
        else: w_=xw
        bb=np.argsort(-w_,1)[:,:4];ww=np.take_along_axis(w_,bb,1);ww=ww/ww.sum(1,keepdims=True);ty=TY[next(k for k in TY if nm.startswith(k))];e=np.zeros((len(x),4),'u1');e[:,0]=ty;z=x[:,2] if ty!=CLAW else -np.linalg.norm(x-x[0],axis=1);e[:,1]=(z-z.min())/max(np.ptp(z),1e-6)*255
        add(vb(M_,[P.normals(y,q) for y in M_],np.repeat(dg[j][None],len(x),0)*(ty==CLAW),bb,ww,np.zeros((len(x),2)),np.zeros((len(x),2)),e),q);nt+=len(q)
    # eyes: delta slot 0 holds the direction inside the eye
    NU,NW=40,28;AA,BB=np.meshgrid(np.linspace(0,2*np.pi,NU+1),np.linspace(0,np.pi,NW+1));dr=np.stack([np.sin(BB)*np.cos(AA),np.sin(BB)*np.sin(AA),np.cos(BB)],-1).reshape(-1,3);q=np.array([(a_,a_+1,a_+NU+1,a_+1,a_+NU+2,a_+NU+1) for j in range(NW) for a_ in range(j*(NU+1),j*(NU+1)+NU)]).reshape(-1,3)
    for sd in range(len(B['eyes'])):
        M_=[]
        for m in MO: e=Q[m]['eyes'][sd];lk=nrm(e[4:]*(.55,1,1));u=nrm(np.cross(lk,(0,0,1.)));up=np.cross(u,lk);bl=1+.05*np.clip((dr[:,2]-.75)/.25,0,1)**1.2;M_.append(e[:3]+(dr[:,:1]*u+dr[:,1:2]*up+dr[:,2:]*lk)*e[3]*.985*bl[:,None])
        d=np.zeros((len(dr),4,3));d[:,0]=dr*DS;e=np.zeros((len(dr),4),'u1');e[:,0]=EYE;bn=np.tile([B['skull'],0,0,0],(len(dr),1));add(vb(M_,[nrm(y-y.mean(0)) for y in M_],d,bn,np.tile([1.,0,0,0],(len(dr),1)),np.zeros((len(dr),2)),np.zeros((len(dr),2)),e),q)
    # fur
    x0=B['V'];ar=np.linalg.norm(np.cross(x0[F[:,1]]-x0[F[:,0]],x0[F[:,2]]-x0[F[:,0]]),axis=1);fw=0
    for m in MO: ln=Q[m]['len'][F].mean(1);fw=np.maximum(fw,np.sqrt(np.maximum(Q[m]['dens'],0))[F].mean(1)/np.clip(ln,.28,1.)**.8*(ln>.05)*(Q[m]['bare'][F].max(1)<.7))
    hairy=float((ar*(fw>.05)).sum()/ar.sum());fr=float(np.clip(hairy*1.15,.004,1));fw=ar*fw+(1e-9 if hairy<.001 else 0);S_=float(np.ptp(x0[:,2]))/50
    def tufts(cnt,wide,sg_,seed):
        r=np.random.default_rng(seed);t=np.sort(r.choice(len(F),cnt,p=fw/fw.sum()));u=r.random((cnt,2));k=u.sum(1)>1;u[k]=1-u[k];b=np.c_[1-u.sum(1),u];I=F[t];g=lambda x:(x[I]*(b[...,None] if x.ndim>1 else b)).sum(1);r1,r2,ro,rw,rn=r.uniform(.8,1.2,cnt),r.normal(0,.13,(cnt,3)),r.normal(0,.5,cnt)[:,None],r.uniform(.8,1.25,cnt),r.random(cnt);s_=np.linspace(0,1,sg_+1);Pm=[];Nm=[]
        for m in MO:
            a=Q[m];p,n=g(a['V']),nrm(g(a['N']));l=g(a['len'])*r1*1.1*(g(a['bare'])<.55)+.012;d=g(a['dir'])+r2;d=nrm(d-n*(d*n).sum(1,keepdims=True));li=g(a['lift']);sd=nrm(np.cross(n,d));sd=sd*np.cos(ro)+n*np.sin(ro);wd=(np.clip(l*.20,.05,.24)*S_*wide*rw*(l>.04))[:,None]*.5;y=p-n*.035;pts=[y];cu=None if a.get('curl') is None else g(a['curl'])[:,None]
            if cu is not None: an=(9*noise(p,1.25,71,2)+1.1*(r1-1))[:,None];s0=nrm(np.cross(n,d));wd=wd*(1+.5*cu)
            for k in range(1,sg_+1): um=(s_[k]+s_[k-1])/2;h=nrm(d+n*(li*(1-1.05*um)+.09)[:,None]+np.array([0,0,-.20])*(um*np.minimum(l,1.4)/1.4)[:,None]);h=h if cu is None else nrm(h+cu*1.15*(np.cos(an+2.3*um*3)*s0+.45*np.sin(an+2.3*um*3)*n));y=y+h*(l/sg_)[:,None];i=kv[m].query(y,workers=-1)[1];nn=a['N'][i];sdv=((y-a['V'][i])*nn).sum(1);y=y+nn*np.clip((.03+.05*s_[k])-sdv,0,.8)[:,None]*(l>.05)[:,None];pts.append(y)
            Pm.append(np.stack([z for k,y in enumerate(pts) for z in(y-sd*wd*(1-.15*s_[k]),y+sd*wd*(1-.15*s_[k]))],1).reshape(-1,3));Nm.append(np.repeat(n,2*sg_+2,0))
        W_=(Wd[I]*b[...,None]).sum(1);bb=np.argsort(-W_,1)[:,:4];ww=np.take_along_axis(W_,bb,1);ww/=ww.sum(1,keepdims=True);rp=lambda x:np.repeat(x,2*sg_+2,0);e=np.zeros((cnt*(2*sg_+2),4),'u1');e[:,0]=FUR;e[:,1]=np.tile(np.repeat(s_*255,2),cnt);e[:,2]=np.rint(rp(rn)*127)*2+np.tile([0,1],cnt*(sg_+1));e[:,3]=rp(ly[t]);j=np.arange(cnt)[:,None]*(2*sg_+2);q=np.concatenate([x for k in range(sg_) for x in(np.c_[j+2*k,j+2*k+1,j+2*k+2],np.c_[j+2*k+1,j+2*k+3,j+2*k+2])])
        return vb(Pm,Nm,rp(g(dg.reshape(len(dg),-1)).reshape(-1,4,3)),rp(bb),rp(ww),rp((at[t]*b[...,None]).sum(1)),rp((uv[t]*b[...,None]).sum(1)%1.00001),e),q
    body=sum(len(i)*3 for i in IB);HR=[]
    for px,cnt,wd,sg_ in((330,96000,1.,3),(130,30000,1.9,2),(0,7000,3.8,1)): s0=sum(len(i)*3 for i in IB);v_,i_=tufts(max(60,int(cnt*fr)),wd,sg_,7);add(v_,i_);HR.append((px,s0,len(i_)*3))
    VBf,IBf=np.concatenate(VB),np.concatenate(IB).astype('<u4');print('hairy %.2f'%hairy,'parts',nt,'body tris',body//3,'fur',[h[2]//3 for h in HR],'verts',len(VBf),'MB',round(VBf.nbytes/1e6+IBf.nbytes/1e6))
    # textures: regional tones from the points, everything finer drawn here
    Im,Bm=raster(at,N);ok=Im>=0;t=Im[ok];b_=np.c_[1-Bm[ok].sum(1),Bm[ok]].astype('f4');from scipy.ndimage import distance_transform_edt as edt;fi=edt(~ok,return_distances=False,return_indices=True);I=F[t];g=lambda x:np.einsum('ij...,ij->i...',x.astype('f4')[I],b_);e1,e2=at[:,1]-at[:,0],at[:,2]-at[:,0];dt=e1[:,0]*e2[:,1]-e1[:,1]*e2[:,0];dt=np.where(abs(dt)<1e-12,1e-12,dt);tex=[];nm=[]
    p=g(x0);fine_=np.clip(g(np.clip(B['hw']+B['lw'],0,1)),0,1);sc=B['feat']
    def hgt(q): a=1-np.abs(noise(q,.62*sc,61,2))*2.3;b=1-np.abs(noise(q,.21*sc,62,2))*2.2;return np.clip(a,0,1)*.030*sc+np.clip(b,0,1)*.013*sc
    h0=hgt(p);G=np.stack([(hgt(p+d)-h0)/.03 for d in np.eye(3)*.03],1);por=noise(p,.09*sc,63,2);mot=noise(p,.30*sc,64,3);cre=np.clip((h0/(.043*sc)-.35)*1.6,-1,1)
    HD=B['hide'] is not None
    if HD:                                                               # plates of hide: warped a little, stretched along nothing, two sizes
        s1,s2,am=B['hsize'];wv=lambda q:q+np.stack([noise(q,s1*1.6,70+i,2) for i in range(3)],1)*s1*.38
        def hh(q):
            q=wv(q).astype('f4');d,r=hide.cells(q,s1,5);d2,_=hide.cells(q,s2,9);return .075*s1*am*sst(0,.30,d)+.060*s2*am*sst(0,.32,d2),d,d2,r
        H0,d1_,d2_,r_=hh(p);GH=np.stack([(hh(p+d)[0]-H0)/.03 for d in np.eye(3)*.03],1);hc=(-.55*sst(.20,.02,d1_)-.28*sst(.22,.03,d2_)+.22*(r_-.5)+.10)[:,None]
    for m in MO:
        a=Q[m];ba=np.clip(g(a['bare']),0,1);n=nrm(g(a['N']));k=ba*(.35+.65*fine_);cb=np.clip(g(a['col']),0,1)
        if sp_ in marks.CFG: mr=marks.paint(sp_,C,m,uv,lay,t,b_,pr,p,S_);mk=mr[0];kp=np.clip(g(a['keep']),0,1)[:,None];cb=cb*kp+np.clip(mk*g(a['mod']),0,1)*(1-kp)
        co=cb*(1+k*(.13*mot+.10*por+.22*cre)+(1-ba)*.16*por)[:,None];hm=np.clip(g(a['hide']),0,1) if HD else None;co=co*(1+hc*hm[:,None]) if HD else co;bo=ba*(1-hm)*B['gloss']+.41*hm if HD else ba;br_=np.clip((.5+.5*bo-.62)/.26,0,1);co=co/(.62+.38*br_*br_*(3-2*br_))[:,None]*(1-(1-hm)[:,None]*0) if HD else co;im=np.zeros((N,N,4),'f4');im[ok]=np.c_[np.clip(co,0,1)**(1/2.2),.5+.5*bo];tex.append((im[tuple(fi)]*255+.5).astype('u1'))
        q=a['V'][F];dp=lambda k_:q[:,k_]-q[:,0];Tt=((dp(1)*e2[:,1:]-dp(2)*e1[:,1:])/dt[:,None])[t];Bt=((dp(2)*e1[:,:1]-dp(1)*e2[:,:1])/dt[:,None])[t];Tn=nrm(Tt-n*(Tt*n).sum(1,keepdims=True));Bn=nrm(Bt-n*(Bt*n).sum(1,keepdims=True)-Tn*(Bt*Tn).sum(1,keepdims=True));rl=0
        if sp_ in marks.CFG and len(mr)>2:                               # drawn lines become grooves and ridges
            from scipy.ndimage import gaussian_filter as gf2
            hi=np.zeros((N,N),'f4');hi[ok]=mr[2]*(1-kp[:,0]*.85);hi=gf2(hi[tuple(fi)],2.2)*marks.CFG[sp_]['relief']*S_;gu=(np.roll(hi,-1,1)-np.roll(hi,1,1))[ok]/2*N;gv=(np.roll(hi,-1,0)-np.roll(hi,1,0))[ok]/2*N;ln=lambda q_:np.maximum(np.linalg.norm(q_,axis=1),1e-3);ru,rv=gu/ln(Tt),gv/ln(Bt);rl=np.c_[-ru,-rv].clip(-.7,.7)
        nn=-G*(k*1.5)[:,None]-(GH*hm[:,None]*1.35 if HD else 0);im=np.zeros((N,N,2),'f4');im[ok]=np.nan_to_num(np.c_[(nn*Tn).sum(1),(nn*Bn).sum(1)]+rl);nm.append(np.rint(np.clip(im[tuple(fi)],-.8,.8)*127).astype('i1'))
    raw={q:np.concatenate([z['raw'][:,:3]/KS for z in C.M[q]['parts'][0]['prims']]) for q in('base',)+SH};ob=np.concatenate([q['bone'] for q in pr]);A=np.stack([(raw[q]-raw['base']).ravel() for q in SH],1);pinv=np.linalg.pinv(A);cnt=[len(q['p']) for q in pr]+[0,0];pal=np.zeros((10,3,4),'f4');hx=lambda *a:np.array([srgb(q) for q in a])
    dflt={TOOTH:(hx('b39a6e','8f6d34','c9bb9a'),.25),GUM:(hx('6c2f2e','38100f','8c4844'),.25),TONG:(hx('833a37','5c1a1b','a05656'),.3),CLAW:(hx('5e4c3a','4a3a26','a8967a'),.3),PAD:(hx('4c2f2a','1a1110','8f625c'),.6)}
    for ty,(c,r) in dflt.items(): pal[ty,:,:3]=c;pal[ty,:,3]=r
    for k,m in enumerate(MO):
        i1,i2,sl=Q[m]['pal'];pal[EYE,k]=[*(srgb(i1)*.62),(.34,.26,.36)[k]];pal[9,k]=[*(srgb(i2)*.62),float(sl)]
        if not len(Q[m]['eyes']):
            if B['fade'] is not None: j=(B['fade']>.02)&(B['fade']<.5);pal[FUR,k,:3]=np.median(Q[m]['col'][j],0)
            continue
        e=Q[m]['eyes'][0];j=kv[m].query_ball_point(e[:3],e[3]*2.6) or [0];pal[FUR,k,:3]=np.median(Q[m]['col'][j],0)*.9;pal[WHISK,k]=[.4,.35,.3,.5]
    iv=np.stack([np.linalg.inv(rig.mats(C.world(q)))[:,:,:3] for q in MO]).astype('<f4')/KS;fn=f'{OUT}/Data/HD/creatures/{sp_}.bin';fo=open(fn+'.new','wb');fo.write(struct.pack('<4s13I f',b'CTR4',len(pr),*cnt[:3],NB,2 if sp_=='hand' else 0,0,0,body,len(VBf),IBf.size,len(HR),N,1.));wr=lambda a_,ty:fo.write(np.ascontiguousarray(a_).astype(ty).tobytes())
    wr(ob,'<u4');wr(raw['base'],'<f4');wr(pinv,'<f4');wr(A.T,'<f4');wr(np.array([len(uq)]+uq),'<u4');[wr(C.M[q]['raw4'][i],'<u2') for q in MO for i in uq];wr(iv,'<f4');wr(pal,'<f4')
    for h in HR: fo.write(struct.pack('<f3I',h[0],h[1],h[2],0))
    fo.write(VBf.tobytes());fo.write(IBf.tobytes())
    Z=[dxt5(q) for q in tex]
    fo.write(struct.pack('<I',len(Z[0])));[fo.write(q) for q in Z];[fo.write(q.tobytes()) for q in nm]
    from meshkit import strands
    im=strands();fo.write(struct.pack('<I',im.shape[0])+im.tobytes());fo.close();os.replace(fn+'.new',fn);print('file MB',round(os.path.getsize(fn)/1e6))
if __name__=='__main__': main(sys.argv[1])
