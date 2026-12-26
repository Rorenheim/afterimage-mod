"""resculpts only the face, hands and feet of the original creature. The body, bones, weights and silhouette stay the game's own.
 face.py SPECIES MOOD ; specs per species in facespec.py"""
import sys,os,numpy as np,scipy.sparse as sp
H=os.path.dirname(os.path.abspath(__file__));R=os.path.dirname(os.path.dirname(H))
import paint as P,orig;from paint import sst,noise;from scipy.spatial import cKDTree;from scipy.interpolate import PchipInterpolator
from scipy.ndimage import gaussian_filter1d as gf
nrm=lambda a:a/np.maximum(np.linalg.norm(a,axis=-1,keepdims=True),1e-9)
def refine(F,n,X,want,uv,lay,rounds=4):
    """splits edges longer than want(point) ; returns matrix new<-old, faces, corner uv, face layer"""
    M=sp.identity(n,format='csr')
    for _ in range(rounds):
        E=np.concatenate([F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]]);S=np.sort(E,1);U,inv=np.unique(S,axis=0,return_inverse=True);inv=inv.ravel();sp_=np.zeros(len(U),bool)
        for X_,w_ in zip(X,want): x=M@X_;w=M@w_;sp_|=np.linalg.norm(x[U[:,0]]-x[U[:,1]],axis=1)>np.minimum(w[U[:,0]],w[U[:,1]])
        if not sp_.any(): break
        k=M.shape[0];nid=np.full(len(U),-1);nid[sp_]=k+np.arange(sp_.sum());u=U[sp_];m=len(u);A=sp.csr_matrix((np.full(2*m,.5),(np.repeat(np.arange(m),2),u.ravel())),shape=(m,k));M=sp.vstack([sp.identity(k,format='csr'),A]).tocsr()@M
        e=nid[inv].reshape(3,-1).T;c=(e>=0).sum(1);oF=[F[c==0]];oU=[uv[c==0]];oL=[lay[c==0]];mid=lambda t,i,j:(t[:,i]+t[:,j])/2
        for r in range(3):                                              # one split edge: r -> r+1
            i,j,q=r,(r+1)%3,(r+2)%3;g=(c==1)&(e[:,r]>=0);f,t,z=F[g],uv[g],e[g,r];tm=mid(t,i,j);oF+=[np.c_[f[:,i],z,f[:,q]],np.c_[z,f[:,j],f[:,q]]];oU+=[np.stack([t[:,i],tm,t[:,q]],1),np.stack([tm,t[:,j],t[:,q]],1)];oL+=[lay[g]]*2
            g=(c==2)&(e[:,q]<0);f,t=F[g],uv[g];a,b=e[g,i],e[g,j];ta,tb=mid(t,i,j),mid(t,j,q);oF+=[np.c_[a,f[:,j],b],np.c_[f[:,i],a,b],np.c_[f[:,i],b,f[:,q]]];oU+=[np.stack([ta,t[:,j],tb],1),np.stack([t[:,i],ta,tb],1),np.stack([t[:,i],tb,t[:,q]],1)];oL+=[lay[g]]*3
        g=c==3;f,t=F[g],uv[g];a,b,d=e[g].T;ta,tb,td=mid(t,0,1),mid(t,1,2),mid(t,2,0);oF+=[np.c_[f[:,0],a,d],np.c_[a,f[:,1],b],np.c_[d,b,f[:,2]],np.c_[a,b,d]];oU+=[np.stack(q,1) for q in((t[:,0],ta,td),(ta,t[:,1],tb),(td,tb,t[:,2]),(ta,tb,td))];oL+=[lay[g]]*4
        F,uv,lay=np.concatenate(oF),np.concatenate(oU),np.concatenate(oL)
    return M,F,uv,lay
class Body:
    def __init__(s,n,m,head,jaw,lv=3,hs=.10,ls=.13,fine=None,feet=(),keep=False,fe=None):
        s.n,s.m,s.skull,s.jaw=n,m,head,jaw;O=s.O=orig.load(n,lv);C=s.C=O['C'];s.par=np.array(C.par);nb=len(s.par);s.kids=[[j for j in range(nb) if s.par[j]==i] for i in range(nb)]
        def tree(i): return [i]+[k for j in s.kids[i] for k in tree(j)]
        s.tree=tree;s.headset=tree(head);W=O['W'];s.bw=np.array(C.world(m if m in C.W else 'base'))[:,3][:,[0,2,1]]
        # hands and feet: joints with two or more chains below the end of a limb
        s.paws=[]
        for i in range(nb):
            if i in s.headset or len(s.kids[i])<2 or i==0: continue
            if any(len(s.kids[j])>=2 for j in tree(i)[1:]): continue
            s.paws.append(i)
        s.paws+=list(feet);s.feet=list(feet)
        want=np.full(W.shape[0],9.);hw=np.asarray(W[:,s.headset].sum(1)).ravel();want=np.where(hw>.3,hs,want)
        for p in s.paws: w=np.asarray(W[:,tree(p)].sum(1)).ravel();want=np.where(w>.3,ls,want)
        wants=[]                                                         # one mesh for the three moods: an edge is split when any mood needs it
        for q_ in('base','evil','good'):
            y=want*1.
            for f_ in((fine[q_],) if fine and q_ in fine else ()): x_=O['V'][q_];y=np.where((np.abs(x_[:,0])<f_[2])&(np.abs(x_[:,2]-f_[1])<f_[3])&(x_[:,1]<f_[0])&(hw>.3),f_[4],y)
            if fe: x_=O['V'][q_];e_=np.array(s.C.eye(q_)[0][0])[[0,2,1]] if len(fe)<3 else np.array(fe[2][q_]);y=np.where((np.minimum(np.linalg.norm(x_-e_*(1,1,1),axis=1),np.linalg.norm(x_-e_*(-1,1,1),axis=1))<fe[1])&(hw>.3),np.minimum(y,fe[0]),y)
            wants.append(y)
        M,F,uv,lay=refine(O['F'],W.shape[0],[O['V'][q_] for q_ in('base','evil','good')],wants,O['uv'],O['lay'],6);s.M=M;s.F=F;s.uv=uv;s.lay=lay;s.W=(M@W).tocsr();s.O_V={k:M@v for k,v in O['V'].items()};s.V=s.O_V[m]*1.;k=len(s.V)
        I=F.ravel();J=np.roll(F,1,1).ravel();A=sp.csr_matrix((np.ones(len(I)*2),(np.r_[I,J],np.r_[J,I])),shape=(k,k));A.data[:]=1;s.L=sp.diags(1/np.maximum(np.asarray(A.sum(1)).ravel(),1))@A
        s.hw=np.asarray(s.W[:,s.headset].sum(1)).ravel();s.jw=np.asarray(s.W[:,tree(jaw)].sum(1)).ravel();s.lw=np.zeros(k)
        for p in s.paws: s.lw=np.maximum(s.lw,np.asarray(s.W[:,tree(p)].sum(1)).ravel())
        s.loose=np.zeros(k);s.parts=[]                                    # separate teeth and claws of the original stay as they are
        if keep:
            from scipy.sparse.csgraph import connected_components as cc
            c,l=cc(A,False);big=np.ptp(s.O_V['base'][:,2])
            for i in range(c):
                j=np.flatnonzero(l==i)
                if np.ptp(s.O_V['base'][j],axis=0).max()<.10*big and len(j)<k*.05: s.loose[j]=1;s.parts.append(j)
        q=np.clip(np.maximum(s.hw,s.lw)*1.6-.3,0,1)*(1-s.loose)
        for _ in range(3): s.V=s.V+((s.L@s.V)-s.V)*(q*.5)[:,None]       # rounds the points that splitting put on flat faces
        B_=np.sort(np.concatenate([F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]]),1);u_,c_=np.unique(B_,axis=0,return_counts=True);bd=np.zeros(k);bd[u_[c_==1].ravel()]=1
        for _ in range(6): bd=np.maximum(bd,s.L@bd)
        s.inner=np.clip(1-bd*1.5,0,1)*(1-s.loose);w_=np.clip(s.hw*1.6-.3,0,1)*s.inner
        for _ in range(8): s.V=s.V+(s.L@s.V-s.V)*(w_*.7)[:,None]
        s.S0=s.V*1.;s.cav=np.zeros(k);s.hard=np.zeros(k);s.extra=[];s.h=np.zeros(k);s.upd()
    def upd(s): s.N=P.normals(s.V,s.F);s.kd=cKDTree(s.V)
    def push(s,mask=1.): s.h*=1-s.loose;s.V=s.V+s.N*(s.h*mask)[:,None];s.h[:]=0;s.upd()
    def smooth(s,w,n):
        for _ in range(n): s.V=s.V+(s.L@s.V-s.V)*w[:,None]
        s.upd()
    def relax(s,n=3,lim=14.):
        """evens out stretched, ribbed or folded spots"""
        for _ in range(3):
            f=s.F;e=np.stack([np.linalg.norm(s.V[f[:,i]]-s.V[f[:,(i+1)%3]],axis=1) for i in range(3)],1);fn=np.cross(s.V[f[:,1]]-s.V[f[:,0]],s.V[f[:,2]]-s.V[f[:,0]]);ar=np.linalg.norm(fn,axis=1);bad=(e.max(1)**2/np.maximum(ar,1e-9)> lim)|((fn*s.N[f].sum(1)).sum(1)<.15*3*ar);w=np.zeros(len(s.V));w[f[bad].ravel()]=1;w*=(s.hw>.5)
            w=np.maximum(w,s.L@w).clip(0,1)
            s.smooth(w*.75,n)
    def at(s,p,side=None,w=.3,g=None):
        """front: (x,z) -> the point of the head seen there. side=+-1: (y,z)"""
        a=s.V[:,[0,2]] if side is None else s.V[:,[1,2]];q=np.array(p,float);k=(s.hw>.5)&(s.loose<.5)&(np.linalg.norm(a-q,axis=1)<w)
        if side: k&=s.V[:,0]*side>0
        if g is not None: k&=g
        i=np.where(k)[0]
        if not len(i): return None if w>3 else s.at(p,side,w*1.6,g)
        i=i[np.argmin(s.V[i,1])] if side is None else i[np.argmax(np.abs(s.V[i,0]))];return s.V[i]*1.
    def line(s,pts,w,d,ridge=.4,side=None,mir=True,taper=.6,cl=None,g=None,wob=0.):
        """groove (d>0) or raised line (d<0) through points; 2d points are read from the front (or side), 3d ones as they are"""
        for m in((1,-1) if mir else (1,)):
            c=[]
            for q in pts:
                if len(q)==3: c.append(np.array(q)*(m,1,1))
                else: r=s.at((q[0]*m,q[1]) if side is None else q,None if side is None else side*m,g=g);c.append(r)
            c=np.array([x for x in c if x is not None])
            if len(c)<2: continue
            t=np.r_[0,np.cumsum(np.linalg.norm(np.diff(c,axis=0),axis=1))+np.arange(1,len(c))*1e-6];n=max(int(t[-1]/.05),6);u=np.linspace(0,t[-1],n);q=PchipInterpolator(t,c)(u)
            if wob: q=q+wob*np.stack([noise(np.c_[u,u*0+len(pts)*3.7+w*11,u*0],.8,31+j,2) for j in range(3)],1)
            for _ in range(2): q=.4*q+.6*s.V[s.kd.query(q,k=4)[1]].mean(1);q=gf(q,2,axis=0,mode='nearest')
            tp=np.maximum(np.sin(np.linspace(.1,np.pi-.1,n)),1e-3)**taper;k=cKDTree(q);i=np.unique(np.concatenate([np.array(x,int) for x in s.kd.query_ball_point(q[::3],3*w+.1)]))
            if not len(i): continue
            e,j=k.query(s.V[i]);a=np.exp(-(e/(w*.55))**2);b=np.exp(-((e-w*1.4)/(w*.7))**2);z=tp[j]*d*(-a+ridge*b)
            if g is not None: z=z*g[i]
            s.h[i]+=z;s.cav[i]=np.maximum(s.cav[i],tp[j]*a*(d>0))
    def dome(s,c,r,d,mir=True,p=2.,side=None):
        for m in((1,-1) if mir else (1,)):
            q=np.array(c)*(m,1,1) if len(c)==3 else s.at((c[0]*m,c[1]) if side is None else c,None if side is None else side*m);e=np.linalg.norm((s.V-q)/np.array(r),axis=1);s.h+=d*np.exp(-e**p)*(s.hw>.3)
    def eye(s,c2,r,up,lo,tilt=0.,out=0.,sink=.62,fold=1.,cr=None,side=False,look=None):
        """ball behind the skin with thick lids round an almond opening. c2 (x,z) from the front or 3d point; r ball radius; up,lo lid heights / r"""
        s.eyes=[];p0=np.array(c2,float) if len(c2)==3 else s.at(c2,w=.12)
        if len(c2)==2: p0[0]=c2[0]
        for m in(1,-1):
            p=p0*(m,1,1);i=s.kd.query_ball_point(p,r*1.0);f=nrm(s.N[i].mean(0));f=nrm(f+(0,-.35,0) if look is None else np.array(look)*(m,1,1));c=p-f*r*sink;t=nrm(np.cross((0,0,1.),f));u=np.cross(f,t);t=t*m                                   # t points outward from the nose
            if t[0]*m<0 and not side: t=-t
            tl=np.radians(tilt);t,u=t*np.cos(tl)+u*np.sin(tl),u*np.cos(tl)-t*np.sin(tl);j=np.array(s.kd.query_ball_point(p,r*3.2));d=s.V[j]-c;l=np.linalg.norm(d,axis=1);dr=d/l[:,None];fr=dr@f;k=(fr>.05)&(l<r*2.9);j,dr,l,fr=j[k],dr[k],l[k],fr[k]
            a,b=dr@t,dr@u;x=np.clip(np.abs(a)/.93,0,1);top=up*(1-x**2.3)**.75;bot=-lo*(1-x**2.0)**.8;sd=np.where(b>(top+bot)/2,b-top,bot-b);sd=np.where(np.abs(a)>.93,np.maximum(sd,np.abs(a)-.93),sd)              # >0 on the lids
            lid=1.12+.05*np.exp(-(sd/.12)**2);ang=np.arccos(np.clip(fr,-1,1));mix=sst(1.45,.75,ang);tgt=np.where(sd>0,np.maximum(lid*r,l*(1-mix)+lid*r*mix),.78*r);tgt=np.where((sd>0)&(l<lid*r),lid*r*mix+l*(1-mix),tgt);own=sst(.0,.42*abs(p0[0]),s.V[j,0]*m) if abs(p0[0])>.05 else 1.;tgt=l+(tgt-l)*own
            s.V[j]=c+dr*tgt[:,None];s.cav[j]=np.maximum(s.cav[j],np.exp(-(np.maximum(sd,0)/.10)**2));s.eyes.append([*c,r,*f])
            s.h[j]+=-.10*r*fold*np.exp(-((sd-.36)/.09)**2)*(b>0)*sst(1.5,1.0,ang)-.05*r*fold*np.exp(-((sd-.30)/.10)**2)*(b<0)*sst(1.4,.9,ang);s.cav[j]=np.maximum(s.cav[j],.6*np.exp(-((sd-.36)/.08)**2)*(b>0)*sst(1.4,1.,ang))
        s.upd();s.push();s.relax()
    def pit(s,c,r,depth,rim=.35,to=(0,.6,.8),mir=True,side=None):
        """hole with a raised rim (nostril, ear canal)"""
        p0=s.at((c[0],c[1]),w=.12) if side is None else s.at(c,side);R_=np.array(r,float) if np.ndim(r) else np.array((r,r,r));V0=s.V*1.
        if side is None: p0[0]=c[0]
        for m in((1,-1) if mir else (1,)):
            to_=nrm(np.array(to,float)*(m,1,1));e=np.linalg.norm((V0-p0*(m,1,1))/R_,axis=1);k=np.flatnonzero(e<3);sp_=sst(.02,.45*abs(p0[0]),V0[k,0]*m) if mir else 1.;a=np.exp(-e[k]**4)*sp_;s.V[k]+=to_*(a*depth)[:,None]+s.N[k]*(rim*R_.min()*np.exp(-((e[k]-1.45)/.42)**2)*sp_)[:,None];s.cav[k]=np.maximum(s.cav[k],np.exp(-(e[k]/.95)**4)*1.3*sp_)
        s.upd()
    def paw(s,kind,claw=None,fat=1.,thick=0.,up=None,wr=1.,web=0.,skip=0,back=None,toe=0.):
        """fingers and toes: joints, creases, pads, tendons, nails (kind 'nail') or claws. claw: (length, thickness, curl)"""
        s.digits=[];bdir=back
        for p in s.paws:
            sg=np.sign(s.bw[p,0]) or 1;foot=s.bw[p,2]<np.ptp(s.V[:,2])*.16+s.V[:,2].min();W=s.W
            ch=[]
            for k in s.kids[p]:
                c=[k]
                while len(s.kids[c[-1]])==1: c.append(s.kids[c[-1]][0])
                ch.append(c)
            ch=[c[skip:] for c in ch];foot=foot and bdir is None
            top=np.asarray(W.argmax(1)).ravel();tips=[]
            for c in ch:
                i=np.where(np.isin(top,c))[0]
                if len(i)<20: tips.append(None);continue
                a=s.bw[c[0]];d=nrm(s.V[i].mean(0)-s.bw[p]) if len(c)<2 else nrm(s.bw[c[-1]]-a);d=nrm(s.V[i[np.argsort((s.V[i]-a)@d)[-12:]]].mean(0)-a);tips.append((s.V[i]-a)@d);tips[-1]=(i,a,d,a+d*tips[-1].max())
            ok=[t for t in tips if t is not None]
            if not ok: continue
            D=nrm(np.mean([t[2] for t in ok],0));q=np.array([t[3] for t in ok]);q=q-q.mean(0);q=q-np.outer(q@D,D);ac=np.linalg.svd(q)[2][0] if len(ok)>1 else np.array((0,1.,0));bk=nrm(np.cross(D,ac));bk=bk*np.sign(bk@(np.array(bdir,float) if bdir is not None else np.array((0,-.2,1)) if foot else np.array((sg*.8,0,.6))))
            hand=np.asarray(W[:,s.tree(p)].sum(1)).ravel()
            for n_,(c,t) in enumerate(zip(ch,tips)):
                if t is None: continue
                i,a,d,tip=t;a0=a;jn=[s.bw[b] for b in c];ax=[*jn,tip]
                j=np.where((hand>.55)&(np.linalg.norm(s.V-a,axis=1)<np.linalg.norm(tip-a)*1.7+.5))[0];v=s.V[j];ln=np.linalg.norm(tip-a)
                b_=nrm(bk-d*(bk@d));sd=np.cross(d,b_);w=v-a;x=w@d;y=w@b_;z=w@sd;rad=np.percentile(np.abs(((s.V[i]-a)@sd)),70);near=np.exp(-(np.maximum(np.abs(z)-rad*.95,0)/(rad*.35+1e-6))**2)*sst(-.35*ln,.05*ln,x);own=np.isin(top[j],c);near=np.where(own,1,near*sst(.25*ln,-.05*ln,x));ang=y/np.maximum(np.hypot(y,z),1e-6);back,palm=np.clip(ang,0,1),np.clip(-ang,0,1);h=np.zeros(len(j));cv=np.zeros(len(j))
                js=[(0.,1.)]+[((q_-a)@d,.85) for q_ in jn[1:]]
                if len(jn)<3: js.append(((js[-1][0]+ln)/2 if len(jn)>1 else ln*.55,.7))
                for g_,am in js:
                    e=(x-g_)/(rad*.75);h+=near*rad*.20*am*fat*np.exp(-e**2)*(back*.9+.35)                      # joint
                    if g_>0 or foot is False:
                        for o_ in(-.42,-.05,.34): e2=(x-g_-o_*rad)/(rad*.10);q=np.exp(-e2**2);h-=near*rad*.075*wr*q*back**.6;cv=np.maximum(cv,near*q*back*.7)
                    if g_>0: e2=(x-g_)/(rad*.09);q=np.exp(-e2**2);h-=near*rad*.12*q*palm**.5;cv=np.maximum(cv,near*q*palm)
                for g0,g1 in zip([q_[0] for q_ in js],[q_[0] for q_ in js[1:]]+[ln]): c_=(g0+g1)/2;e=(x-c_)/((g1-g0)*.36+1e-6);h+=near*np.exp(-e**2)*(rad*.13*palm*fat-rad*.05*back)     # flesh pads below, slimmer above
                e=(x-ln+rad*.75)/(rad*.8);h+=near*own*np.exp(-e**2)*rad*(.14*palm+.10*np.abs(z)/np.maximum(np.hypot(y,z),1e-6))*fat                                                           # broad finger end
                h+=near*own*thick*(not foot)*rad*sst(.1*ln,.8*ln,x)
                if toe and foot:                                       # fuller toes: along the whole line foot bone - toe joint - tip, fading in behind the knuckles
                    o_=s.bw[p];e_=a-o_;t_=np.clip((v-o_)@e_/(e_@e_),0,1);q1=np.linalg.norm(v-o_-t_[:,None]*e_,axis=1);u_=np.clip(x/ln,0,1);q2=np.linalg.norm(v-a-(u_*ln)[:,None]*d,axis=1);on2=q2<q1
                    g_=np.where(on2,1,sst(.35,.8,t_))*np.exp(-(np.maximum(np.minimum(q1,q2)-rad*1.1,0)/(rad*.5))**2);h+=g_*toe*rad*np.where(on2,1-.25*u_,1)
                e=z/(rad*.30);tl=near*0+np.exp(-e**2)*(hand[j]>.7)*sst(0,-.4*ln,x)*sst(-1.25*ln,-.7*ln,x)*(np.clip(s.N[j]@b_,0,1));h+=tl*rad*.13                                                 # tendon to the wrist
                s.h[j]+=h;s.cav[j]=np.maximum(s.cav[j],cv);s.digits.append(dict(paw=p,foot=bool(foot),i=i,a=a,d=d,b=b_,sd=sd,tip=tip,rad=rad,ln=ln,bone=c[-1]))
        s.push()
        for t in s.digits:
            i=t['i'];v=s.V[i];w=v-t['tip'];x=w@t['d'];y=w@t['b'];z=w@t['sd'];r=min(t['rad'],1.15*np.median([q_['rad'] for q_ in s.digits if q_['paw']==t['paw']]));k=(np.linalg.norm(v-t['tip'],axis=1)<r*2.4);end=v[k] if k.any() else v;hi=np.percentile((end-t['tip'])@t['b'],95)
            if kind=='none': continue
            if kind=='nail':                                               # flat nail bedded in the finger's back
                yy=(x+r*.62)/(r*.62);zz=z/(r*.66);e=(np.abs(yy)**3+np.abs(zz)**3)**(1/3);up_=np.clip(s.N[i]@t['b'],0,1)>.12;a=sst(1.02,.90,e)*up_;s.h[i]+=a*r*.09-np.exp(-((e-1.10)/.10)**2)*up_*r*.10;s.hard[i]=np.maximum(s.hard[i],a);s.cav[i]=np.maximum(s.cav[i],np.exp(-((e-1.08)/.09)**2)*up_)
            else:
                L_,th,cu=claw;n=20;u=np.linspace(0,1,n)[:,None];ro=t['tip']-t['d']*r*.75+t['b']*r*.18;dn=-t['b']
                q=ro+t['d']*(u*L_*r)+dn*(cu*L_*r*u**2);T=nrm(np.gradient(q,axis=0));ru=th*r*(1-u**1.6)**.8+.01*r;sdv=t['sd'];g=np.linspace(0,2*np.pi,18,endpoint=False);up2=np.cross(sdv,T)
                X=(q[:,None]+ru[:,None]*(.62*np.cos(g)[None,:,None]*sdv+1.05*np.sin(g)[None,:,None]*up2[:,None])).reshape(-1,3);m=18;f=np.array([(a_*m+b,a_*m+(b+1)%m,(a_+1)*m+(b+1)%m,(a_+1)*m+b) for a_ in range(n-1) for b in range(m)]);f=np.concatenate([f[:,[0,1,2]],f[:,[0,2,3]]]);s.extra.append(('claw',X,f,t['bone'],u.repeat(m,1).ravel()))
                e=np.linalg.norm(v-(ro+t['d']*r*.55),axis=1)/(th*r*1.25);s.h[i]+=r*.13*np.exp(-((e-1.15)/.3)**2);s.cav[i]=np.maximum(s.cav[i],np.exp(-(e/1.0)**4)*.8)
        s.push()
    def mouth(s,up,lo,jaw,skull,n=(5,5),inset=.42,h=(.42,.36),w=.40,fang=(2,1.5),depth=3.0,fang_lo=(2,1.3),drop=.06,tongue=(1.5,.42),follow=.5):
        """teeth in gums along both lips, tongue and dark mouth lining. up, lo: (x,z) points of the lip edges from the middle outwards"""
        def tube(c,ru,rv,U,V,m=14):
            g=np.linspace(0,2*np.pi,m,endpoint=False);X=(c[:,None]+(np.cos(g)[None,:,None]*U[:,None]*ru[:,None,None]+np.sin(g)[None,:,None]*V[:,None]*rv[:,None,None])).reshape(-1,3);k=len(c);f=np.array([(a*m+b,a*m+(b+1)%m,(a+1)*m+(b+1)%m,(a+1)*m+b) for a in range(k-1) for b in range(m)]);X=np.r_[X,c[:1],c[-1:]];e0,e1=k*m,k*m+1;return X,np.concatenate([f[:,[0,1,2]],f[:,[0,2,3]],[(e0,(b+1)%m,b) for b in range(m)],[(e1,(k-1)*m+b,(k-1)*m+(b+1)%m) for b in range(m)]])
        arch={}
        for nm,pts,sg,bone,cnt,hh,fg in(('U',up,1,skull,n[0],h[0],fang),('L',lo,-1,jaw,n[1],h[1],fang_lo)):
            if not pts: continue
            c=np.array([np.array(q,float) if len(q)==3 else s.at(q,w=.12) for q in pts]);c[:,0]=[q[0] for q in pts];c=c[np.argsort(c[:,0])];t=np.r_[0,np.cumsum(np.linalg.norm(np.diff(c,axis=0),axis=1))];half=PchipInterpolator(t,c)(np.linspace(0,t[-1]*.97,40));half=gf(half,3,axis=0,mode='nearest');half[:,0]-=half[0,0];setattr(s,'lip'+nm,np.concatenate([half,half*(-1,1,1)]))
            cen=np.array((0,half[-1,1]+1.,0));out=half*(1,1,0)-cen*(1,1,0);out=nrm(out);q=half-out*((inset if sg>0 else inset+w*.30) if np.ndim(inset)==0 else inset[0 if sg>0 else 1]);q[:,2]=half[:,2]+(drop if sg>0 else hh*.55);q[:,2]=follow*q[:,2]+(1-follow)*q[0,2]                      # one plane, following the lips a little
            full=np.concatenate([q[:0:-1]*(-1,1,1),q]);of=np.concatenate([out[:0:-1]*(-1,1,1),out]);arch[nm]=full;up_=np.array((0,0,1.))
            g=gf(full,1.5,axis=0,mode='nearest')+up_*sg*hh*.62;tg=nrm(np.gradient(g,axis=0));sd=nrm(np.cross(tg,up_));lob=1+.10*np.cos(np.linspace(-cnt,cnt,len(g))*2*np.pi);gv=hh*(.62 if sg>0 else .40);g=g+(0,0,.0 if sg>0 else hh*.25);X,f=tube(g,.20*lob,np.full(len(g),gv),sd,np.repeat(up_[None],len(g),0));s.extra.append(('gum'+nm,X,f,bone,None))
            L=np.r_[0,np.cumsum(np.linalg.norm(np.diff(q,axis=0),axis=1))];rng=np.random.default_rng(5+sg);x=w*.5*.92
            for k in range(cnt):
                fgk=(k==fang[0] if sg>0 else k==fang_lo[0]);wd=w*(1.0 if k<2 else(1.08 if fgk else 1.15))*(.9 if sg<0 else 1)
                if x>L[-1]: break
                i=np.searchsorted(L,x);x+=wd*.98
                for m in(1,-1):
                    c0=q[min(i,len(q)-1)]*(m,1,1);o_=out[min(i,len(q)-1)]*(m,1,1);sw=nrm(np.cross(o_,up_));H_=hh*(fg[1] if fgk else 1.)*rng.uniform(.92,1.06);u=np.linspace(0,1,11);pr=np.clip(1-u**(2.0 if fgk else 5.5),0,1)**(.62 if fgk else .5);pr=np.maximum(pr*(.86+.22*np.sin(np.pi*np.clip(u*1.15,0,1))),.03);cc=c0+up_*sg*hh*.5*(1-0*u)[:,None]-up_*(sg*(H_+hh*.45)*u)[:,None]-o_*(.10*u**2*(-1 if fgk else 1)*wd)[:,None];cc=cc+sw*rng.normal(0,.015)
                    X,f=tube(cc,wd*.5*pr,wd*.36*pr,np.repeat(sw[None],11,0),np.repeat(o_[None],11,0));s.extra.append(('tooth'+nm,X,f,bone,np.r_[np.repeat(u,14),0,1]))
        if tongue is None: return
        A=arch['L'];y0,y1=A[len(A)//2,1],A[0,1];W_=np.abs(A[:,0]).max();u=np.linspace(0,1,22);c=np.c_[0*u,y0+.35+u*(depth+y1-y0),A[len(A)//2,2]+.10+.32*np.sin(np.pi*np.clip(u*1.1,0,1))*tongue[1]-.25*u**2];c[:,2]+=(0 if follow<=.5 else (A[0,2]-A[len(A)//2,2])/max(A[0,1]-A[len(A)//2,1],.1)*(c[:,1]-y0));c[:,2]+=(tongue[2] if len(tongue)>2 else 0);wd=np.minimum(tongue[0],W_*.62)*np.clip(1-(1-np.clip(u*3.2,0,1))**2,.05,1)**.6
        X,f=tube(c,wd,tongue[1]*.55*np.clip(.35+u*3,0,1),np.repeat([[1.,0,0]],22,0),np.repeat([[0,0,1.]],22,0),24);X[:,2]-=.10*np.exp(-(X[:,0]/.14)**2)*(X[:,2]>np.interp(X[:,1],c[:,1],c[:,2]));s.extra.append(('tongue',X,f,jaw,None))
    def jaws(s,show=.5,tongue=(1.,.4)):
        """original loose teeth: the lower row stands clear of the gum, the lining follows the row it touches, and a tongue lies between"""
        W=s.W.toarray();P=[(np.asarray(j),W[j].mean(0)) for j in s.parts if s.hw[j].mean()>.5]
        lo=[j for j,w in P if w[s.jaw]>.6];up=[j for j,w in P if w[s.jaw]<=.6 and w[s.skull]+W[j][:,s.tree(s.skull)].sum(1).mean()>.6]
        skin=np.flatnonzero((s.loose<.5)&(s.hw>.3));T=cKDTree(s.V[skin])
        for j in lo:                                                     # height of each tooth above the gum right under it
            v=s.V[j];z0,z1=v[:,2].min(),v[:,2].max();c=v.mean(0);k=skin[np.linalg.norm(s.V[skin][:,:2]-c[:2],axis=1)<.35];k=k[(s.V[k,2]<z1+.6)&(s.V[k,2]>z0-.6)&(s.N[k,2]>.2)]
            g=s.V[k,2].max() if len(k) else z0+.4*(z1-z0);up_=np.clip(show-(z1-g),0,show+.3);H_=max(z1-z0,.1);s.V[j,2]=z0+(v[:,2]-z0)*(1+.55*up_/H_)+.45*up_
        ru=np.array([s.V[j][s.V[j,2]>np.quantile(s.V[j,2],.75)].mean(0) for j in up]);rl=np.array([s.V[j][s.V[j,2]<np.quantile(s.V[j,2],.25)].mean(0) for j in lo])
        def dens(R): o=[];[o.append(np.linspace(a,b,12)) for m in(1,-1) for R_ in[R[R[:,0]*m>0]] for R_ in[R_[np.argsort(R_[:,1])]] for a,b in zip(R_[:-1],R_[1:])];return np.concatenate(o)
        U,L=dens(ru),dens(rl);v=s.V[skin];du=cKDTree(U).query(v)[0];dl=cKDTree(L).query(v)[0]
        ax=np.interp(v[:,1],np.sort(L[:,1]),np.abs(L[np.argsort(L[:,1]),0]))+.45;inn=sst(.25,-.05,np.abs(v[:,0])-np.maximum(ax,np.interp(v[:,1],np.sort(U[:,1]),np.abs(U[np.argsort(U[:,1]),0]))+.35))
        wj=W[skin][:,s.tree(s.jaw)].sum(1);wu=W[skin][:,s.skull]+W[skin][:,[b_ for b_ in s.tree(s.skull) if b_ not in s.tree(s.jaw) and b_!=s.skull]].sum(1);side=sst(.30,.62,wj/np.maximum(wj+wu,1e-6));k=inn*sst(1.5,.5,np.minimum(du,dl))
        b=np.zeros((2,W.shape[1]));b[0,s.skull]=1;b[1,s.jaw]=1;t=b[0]*(1-side)[:,None]+b[1]*side[:,None];W[skin]=W[skin]*(1-k)[:,None]+t*k[:,None];s.W=sp.csr_matrix(W)
        y0,y1=L[:,1].min(),L[:,1].max();Wd=np.abs(L[:,0]).max();u=np.linspace(0,1,26);zf=np.interp(y0+.3+u*(y1-y0+1.),np.sort(L[:,1]),gf(L[np.argsort(L[:,1]),2],6));h=tongue[1]
        c=np.c_[0*u,y0+.45+u*(y1-y0+1.),zf+.30*h+h*.7*np.sin(np.pi*np.clip(u*1.1,0,1))];wd=np.minimum(tongue[0],Wd*.66)*np.clip(1-(1-np.clip(u*2.6,0,1))**2,.03,1)**.6;th=h*np.clip(.30+u*2.4,0,1)*.62
        g=np.linspace(0,2*np.pi,28,endpoint=False);X=(c[:,None]+np.stack([np.cos(g)[None]*wd[:,None],0*g[None]+0*wd[:,None],np.sin(g)[None]*th[:,None]],2)).reshape(-1,3);X[:,2]-=.12*h/.4*np.exp(-(X[:,0]/.16)**2)*(X[:,2]>np.interp(X[:,1],c[:,1],c[:,2]))
        q=np.array([(a*28+b_,a*28+(b_+1)%28,(a+1)*28+(b_+1)%28,(a+1)*28+b_) for a in range(25) for b_ in range(28)]);n=len(X);X=np.r_[X,c[:1],c[-1:]];f=np.concatenate([q[:,[0,1,2]],q[:,[0,2,3]],[(n,(b_+1)%28,b_) for b_ in range(28)],[(n+1,25*28+b_,25*28+(b_+1)%28) for b_ in range(28)]])
        s.extra.append(('tongue',X,f,s.jaw,None));s.rigid=len(s.extra)-1
    def bind(s,lid=.8,lip=.72):
        """lids stay mostly with the skull so the ball never pops out; teeth, gums and lining ride partly with the lips in front of them"""
        NB=len(s.par);sk=np.zeros(NB);sk[s.skull]=1;W=s.W.tolil();D=np.full(len(s.V),9.)
        for e in s.eyes: D=np.minimum(D,np.linalg.norm(s.V-np.array(e[:3]),axis=1)/e[3])
        i=np.flatnonzero(D<3.4);k=lid*sst(3.3,1.35,D[i]);d=s.W[i].toarray();d=d*(1-k[:,None])+sk*k[:,None];W[i]=d;s.W=W.tocsr()
        up,lo=getattr(s,'lipU',None),getattr(s,'lipL',None);s.xw={}
        if lo is None: return
        def row(pts,base,k):                                             # each row of teeth is stiff: the skull or jaw, plus a share of the lip's middle
            mx=getattr(s,'mx',0.);c=pts[np.abs(pts[:,0]-mx)<np.abs(pts[:,0]-mx).max()*.55];L=np.asarray(s.W[s.kd.query(c,k=8)[1].ravel()].toarray()).mean(0);L=L+L[s.mirror];L/=L.sum();b=np.zeros(NB);b[base]=1;return L*k+b*(1-k)
        s.mirror=np.array([int(np.argmin(np.linalg.norm(s.bw*(-1,1,1)+(2*getattr(s,'mx',0.)*(a in s.headset),0,0)-q,axis=1)+5*(np.arange(NB)!=a)*(abs(q[0])<.02))) for a,q in enumerate(s.bw)]);U,L_=row(up,s.skull,lip*.6) if up is not None else None,row(lo,s.jaw,lip*.25)
        for i,(nm,X,f,b,u) in enumerate(s.extra):
            if i==getattr(s,'rigid',-1): continue
            if nm in('gumU','toothU'): s.xw[i]=np.repeat(U[None],len(X),0)
            elif nm in('gumL','toothL','tongue'): s.xw[i]=np.repeat(L_[None],len(X),0)
    def hoof(s,cor=1.7,cleft=.34,flare=.12,hand=.42,fat=.5,ring=.035,single=False):
        """horn shoes on feet (bones in feet) and on hand digits: coronet, growth rings, cleft, dewclaws"""
        gz=s.V[:,2].min();q=np.zeros(len(s.V))
        for p in s.feet:
            w=np.asarray(s.W[:,[p]].sum(1)).ravel();i=np.flatnonzero((w>.3)&(s.V[:,2]<gz+cor*2.6));v=s.V[i];z=v[:,2]-gz;lowr=v[z<cor*.6];cx=(lowr[:,0].min()+lowr[:,0].max())/2;hx=np.ptp(lowr[:,0])/2;y0,y1=lowr[:,1].min(),lowr[:,1].max();x=(v[:,0]-cx)/hx;fr=np.clip((v[:,1]-y0)/(y1-y0),0,1)
            cz=cor*(1-.38*fr)+.05*noise(v,.5,17,2);out=s.N[i]*(1,1,0);up=np.clip(1-np.abs(s.N[i,2]),0,1);d=z-cz
            s.h[i]+=up*(flare*np.exp(-((d-.28)/.26)**2)-.13*np.exp(-(d/.10)**2)+flare*.8*np.clip(1-z/cor,0,1)*(d<0));s.h[i]+=up*(d<-.08)*ring*np.sin(z*19+1.5*noise(v,1.2,19,1))
            s.hard[i]=np.maximum(s.hard[i],sst(.03,-.05,d));s.cav[i]=np.maximum(s.cav[i],np.exp(-(d/.09)**2)*.8)
            if not single:
                g=np.exp(-(x*hx/.20)**2)*sst(.62,.35,fr)*sst(cor*1.55,cor*.9,z)*(s.N[i,1]<.3);s.V[i]+=np.array((0,1.,0))*(g*cleft*1.5)[:,None];s.cav[i]=np.maximum(s.cav[i],g)
                for m in(1,-1): e=np.linalg.norm((v-(cx+m*hx*.48,y1-.25,gz+cor*1.30))/(.42,.55,.46),axis=1);b=np.exp(-e**4);s.h[i]+=.30*b;s.hard[i]=np.maximum(s.hard[i],sst(.55,.75,b));s.cav[i]=np.maximum(s.cav[i],np.exp(-((e-1.15)/.2)**2)*.6)
        s.push()
        for t in getattr(s,'digits',[]):
            i=t['i'];w=s.V[i]-t['a'];x=(w@t['d'])/t['ln'];y=w@t['b'];z=w@t['sd'];r=t['rad'];d=(x-hand-.05*noise(s.V[i],.4,18,2))*t['ln'];s.h[i]+=sst(-.25*t['ln'],.1*t['ln'],d)*r*fat*np.clip(1.15-x,0,1)*.5-.06*np.exp(-(d/.09)**2)+.05*np.exp(-((d+.24)/.2)**2)+(d>.06)*ring*.35*np.sin(d*16);s.hard[i]=np.maximum(s.hard[i],sst(-.03,.05,d));s.cav[i]=np.maximum(s.cav[i],np.exp(-(d/.08)**2)*.8)
        s.push()
    def toes(s,n=4,amp=.5,wide=None):
        """toes with knuckles and cleft between them on feet that are one block; follows the original claws when there are any"""
        gz=s.V[:,2].min()
        for p in s.feet:
            w=np.asarray(s.W[:,s.tree(p)].sum(1)).ravel();sg=np.sign(s.bw[p,0]);H_=np.ptp(s.V[:,2]);i=np.flatnonzero((w>.3)&(s.V[:,2]<gz+.085*H_)&(s.loose<.5));v=s.V[i];cl=[s.V[j] for j in s.parts if s.V[j,2].mean()<gz+.06*H_ and s.V[j,0].mean()*sg>0];y0=v[:,1].min()
            if len(cl)>=3: c=np.array([[q[:,0].mean(),q[:,1].max()] for q in cl]);c=c[np.argsort(c[:,0])]
            else:
                f=v[v[:,1]<y0+.35*np.ptp(v[:,1])];x0,x1=f[:,0].min(),f[:,0].max();e=np.linspace(x0,x1,n+1);c=np.array([[(a+b)/2,f[(f[:,0]>=a)&(f[:,0]<=b),1].min()+.03*H_] for a,b in zip(e,e[1:])])
            g=np.diff(c[:,0]).mean();up=np.clip(s.N[i,2]*.8+.35-.5*s.N[i,1],0,1)*sst(gz+.082*H_,gz+.050*H_,v[:,2])
            for a in c:
                d=(v-(a[0],a[1]+g*.35,gz+g*.75))/(g*.50,g*1.25,g*.85);s.h[i]+=amp*up*np.exp(-(d**2).sum(1)**1.3)
                d=(v-(a[0],a[1]+g*1.25,gz+g*1.25))/(g*.42,g*.42,g*.9);s.h[i]+=amp*.45*up*np.exp(-(d**2).sum(1))
            for a,b in zip(c,c[1:]):
                m=(a+b)/2;d=np.abs(v[:,0]-m[0]-(v[:,1]-m[1])*.03);l=sst(m[1]+g*3.0,m[1]+g*1.2,v[:,1]);q=np.exp(-(d/(g*.13))**2)*l*up;s.h[i]-=amp*1.0*q;s.cav[i]=np.maximum(s.cav[i],q)
        s.push()
    def toes_dir(s,n=5,amp=.5,share=(.30,.20,.18,.17,.15),nail=.10):
        """human toes on a block foot, along the foot's own direction; share: widths from the big toe outwards"""
        gz=s.V[:,2].min();H_=np.ptp(s.V[:,2])
        for p in s.feet:
            sg=np.sign(s.bw[p,0]);w=np.asarray(s.W[:,s.tree(p)].sum(1)).ravel();i=np.flatnonzero((w>.25)&(s.V[:,2]<gz+.10*H_));v=s.V[i]
            top=v[v[:,2]<gz+.05*H_];c0=top.mean(0)*(1,1,0);d_=(top-c0)[:,:2];e=np.linalg.svd(d_-d_.mean(0),full_matrices=False)[2][0];b=(s.bw[p]-s.bw[s.par[p]])[:2] if hasattr(s,'par') else np.array((sg*.4,-1.));f=b/np.linalg.norm(b);f=np.array((*f,0.));l=np.array((-f[1],f[0],0.));l*=np.sign(l[0])*sg     # l: outwards, towards the small toe
            q=v-c0;a,t=q@f,q@l;fr=a>np.percentile(a,97)-.22*np.ptp(a);t0,t1=np.percentile(t[fr],2),np.percentile(t[fr],98);W_=t1-t0;ed=t0+W_*np.r_[0,np.cumsum(share)]/sum(share)
            nn=s.N[i];up=np.clip(nn[:,2]+.45*(nn@f)+.25,0,1)
            for k in range(n):
                m,hw=(ed[k]+ed[k+1])/2,(ed[k+1]-ed[k])/2;z=(t-m)/hw;b_=(np.abs(z)<.7);tip=a[b_&(v[:,2]<gz+hw*2.4)].max();x=(a-tip)/hw;own=np.exp(-np.abs(z)**4)
                s.h[i]+=amp*hw*up*own*(.42*np.exp(-((x+.9)/1.0)**2)+.26*np.exp(-((x+3.2)/.8)**2)-.12*np.exp(-((x+2.1)/.5)**2))
                r=np.percentile(v[b_&(np.abs(x+.9)<.4),2],96) if (b_&(np.abs(x+.9)<.4)).any() else gz+hw*2
                E=(np.abs((x+.75)/.62)**3+np.abs(z/.60)**3)**(1/3);g=nn[:,2]>.05;s.h[i]+=(sst(1.04,.9,E)*nail*hw-np.exp(-((E-1.12)/.12)**2)*nail*hw*.8)*g;s.hard[i]=np.maximum(s.hard[i],sst(1.04,.9,E)*g);s.cav[i]=np.maximum(s.cav[i],np.exp(-((E-1.1)/.11)**2)*g)
                if k<n-1:
                    y=(t-ed[k+1])/hw;q_=np.exp(-(y/.16)**2)*sst(-3.6,-2.2,x)*np.clip(up+.3,0,1);s.h[i]-=amp*hw*.62*q_;s.cav[i]=np.maximum(s.cav[i],q_)
        s.push()
    def nails(s,ang,size,z=.75,h=.22):
        """broad flat nails round the front of feet that are single blocks"""
        gz=s.V[:,2].min()
        for p in s.feet:
            w=np.asarray(s.W[:,s.tree(p)].sum(1)).ravel();k=np.flatnonzero((s.V[:,2]<gz+size[1]*2.6)&(np.sign(s.V[:,0])==np.sign(s.bw[p,0]))&(s.hw<.1)&(np.abs(s.V[:,0]-s.bw[p,0])<9));v=s.V[k];b=v[v[:,2]<gz+.4];cx,x1=(b[:,0].min()+b[:,0].max())/2,np.ptp(b[:,0])/2;y0=b[:,1].min();cy=y0+x1*1.05
            t=np.degrees(np.arctan2((v[:,0]-cx)*np.sign(s.bw[p,0]),-(v[:,1]-cy)))
            for q in ang:
                i=k[(np.abs(t-q)<6)&(np.abs(v[:,2]-gz-z)<.3)]
                if not len(i): continue
                c=s.V[i[np.argmax(np.hypot(s.V[i,0]-cx,s.V[i,1]-cy))]];n=nrm((c-(cx,cy,c[2]))*(1,1,0));sd=np.array((-n[1],n[0],0));d=v-c;e=(np.abs(d@sd/size[0])**3+np.abs((d[:,2]-.1)/size[1])**3)**(1/3);f=sst(-1.2,-.6,d@n)*(d@n>-1.4);a=sst(1.04,.90,e)*f
                s.h[k]+=a*h*(1-.25*(d@sd/size[0])**2)-np.exp(-((e-1.12)/.12)**2)*f*h*.45;s.hard[k]=np.maximum(s.hard[k],a);s.cav[k]=np.maximum(s.cav[k],np.exp(-((e-1.10)/.11)**2)*f)
        s.push()
    def skin(s,a,w,mask):
        """fine creased skin"""
        q=s.V;r=1-np.abs(noise(q,w,61,2))*2.2;s.h+=mask*a*(np.clip(r,0,1)-.4)*s.inner;s.push()
COL=dict(cla=(.62,.55,.40,.35),gum=(.36,.10,.09,.3),too=(.70,.60,.42,.25),ton=(.42,.12,.11,.35),lin=(.05,.012,.012,.8))
def ball(n=(24,48)):
    a=np.linspace(0,np.pi,n[0]+1);b=np.linspace(0,2*np.pi,n[1],endpoint=False);S=np.stack([np.sin(a)[:,None]*np.cos(b),np.sin(a)[:,None]*np.sin(b),np.cos(a)[:,None]*np.ones(n[1])],-1).reshape(-1,3);f=np.array([(i*n[1]+j,(i+1)*n[1]+j,(i+1)*n[1]+(j+1)%n[1],i*n[1]+(j+1)%n[1]) for i in range(n[0]) for j in range(n[1])]);return S,np.concatenate([f[:,[0,1,2]],f[:,[0,2,3]]])
