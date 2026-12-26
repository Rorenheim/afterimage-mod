"""fine sculpt, painting and hair flow on the subdivided original. advsculpt.py angel|demon -> work folder (dense), printed checks"""
import sys,os,numpy as np;from cfg import WORK
H=os.path.dirname(os.path.abspath(__file__));R0=os.path.dirname(os.path.dirname(H))
import paint as P,advbase,grit;from paint import srgb,sst,mix,noise;from scipy.spatial import cKDTree;import scipy.sparse as sp
nrm=lambda a:a/np.maximum(np.linalg.norm(a,axis=-1,keepdims=True),1e-9)
class S:
    def __init__(s,n,lv):
        s.n=n;B=s.B=advbase.load(n,lv);s.V=B['V'].astype(float);s.F=B['F'];s.N=P.normals(s.V,s.F);k=len(s.V);s.h=np.zeros(k);s.cav=np.zeros(k)
        s.r={}
        for i,m in enumerate(B['names']): q=np.zeros(k,bool);q[B['F'][B['R']==i].ravel()]=1;s.r[m]=q
        s.uv=np.zeros((k,2));s.uv[s.F.ravel()]=B['uv'].reshape(-1,2)
        if 'hair' in s.r: f=s.r['hair'][s.F].all(1)&(B['R']==B['names'].index('hair'));s.uv[s.F[f].ravel()]=B['uv'][f].reshape(-1,2)
        s.edge=np.zeros(k)
        for a,b in ((a,b) for a in s.r for b in s.r if a<b): s.edge=np.maximum(s.edge,s.r[a]&s.r[b])
        s.kd=cKDTree(s.V)
        I=s.F.ravel();J=np.roll(s.F,1,1).ravel();A=sp.csr_matrix((np.ones(len(I)*2),(np.r_[I,J],np.r_[J,I])),shape=(k,k));A.data[:]=1;s.L=sp.diags(1/np.maximum(A.sum(1).A1 if hasattr(A.sum(1),'A1') else np.asarray(A.sum(1)).ravel(),1))@A
    def front(s,x,z,w=.35,side=None):
        """point on the surface seen from the front (or, with side, from the side: x means y)"""
        a=s.V[:,[0,2]] if side is None else s.V[:,[1,2]]
        if not hasattr(s,'ka'): s.ka={}
        t=s.ka.setdefault(side is None,cKDTree(a));o=[]
        for q in np.c_[x,z]:
            i=np.array(t.query_ball_point(q,w));i=i[~(s.r['hair']|s.r['eye'])[i]] if len(i) and 'hair' in s.r else i
            if side is not None and len(i): i=i[s.V[i,0]*side>0]
            if not len(i): continue
            o.append(s.V[i[np.argmin(s.V[i,1])] if side is None else i[np.argmax(np.abs(s.V[i,0]))]])
        return np.array(o)
    def stroke(s,pts,w,d,ridge=.45,side=None,mir=True,wob=.0,seed=1,on=None):
        """groove of width w and depth d (negative d: a raised line) with soft shoulders. pts: (x,z) from the front, or 3d"""
        p=np.array(pts,float);t=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))];n=max(int(t[-1]/.12),4);u=np.linspace(0,t[-1],n)
        from scipy.interpolate import PchipInterpolator as I
        q=I(t,p)(u)
        if wob: q=q+wob*np.stack([noise(np.c_[u,u*0+seed*7,u*0],1.7,seed+j,2) for j in range(q.shape[1])],1)
        for m in ((1,-1) if mir else (1,)):
            if q.shape[1]==2:
                c=q.copy()
                if side is None: c[:,0]*=m
                c=s.front(c[:,0],c[:,1],side=None if side is None else side*m)
            else: c=s.V[s.kd.query(q*(m,1,1))[1]]
            if len(c)<3: continue
            from scipy.ndimage import gaussian_filter1d as gf
            c=gf(c,min(5.,len(c)/5),axis=0,mode='nearest');c=.5*c+.5*gf(s.V[s.kd.query(c,k=8)[1]].mean(1),3,axis=0,mode='nearest')
            tp=np.sin(np.linspace(0.12,np.pi-.12,len(c)))**.6;k=cKDTree(c);i=np.unique(np.concatenate([np.array(x,int) for x in s.kd.query_ball_point(c[::4],3.2*w+.3)]));e,j=k.query(s.V[i]);g=(tp[j] if on is None else tp[j]*s.r[on][i])
            a=np.exp(-(e/(w*.55))**2);b=np.exp(-((e-w*1.35)/(w*.75))**2);s.h[i]+=.8*g*d*(-a+ridge*b);s.cav[i]=np.maximum(s.cav[i],g*a*(d>0))
    def dome(s,c,r,d,mir=True,p=2.):
        for m in ((1,-1) if mir else (1,)): e=np.linalg.norm((s.V-np.array(c)*(m,1,1))/np.array(r),axis=1);s.h+=d*np.exp(-e**p)
    def sm(s,x,n):
        for _ in range(n): x=s.L@x
        return x
    def push(s): s.V=s.V+s.N*s.h[:,None];s.N=P.normals(s.V,s.F);s.kd=cKDTree(s.V);s.h[:]=0
    def flow(s,m):
        """strand direction: along v of the original layout"""
        F=s.F;f=F[s.r[m][F].all(1)];uv=s.B['uv'][s.r[m][F].all(1)];p=s.V[f];e1,e2=p[:,1]-p[:,0],p[:,2]-p[:,0];a,b=uv[:,1]-uv[:,0],uv[:,2]-uv[:,0];dt=a[:,0]*b[:,1]-a[:,1]*b[:,0];dt=np.where(np.abs(dt)<1e-12,1e-12,dt);T=(e2*a[:,:1]-e1*b[:,:1])/dt[:,None];T=nrm(T);D=np.zeros_like(s.V)
        for k in range(3): np.add.at(D,f[:,k],T)
        for _ in range(12): D=s.L@D+D*.0+0;D=nrm(D)*s.r[m][:,None]
        return D
def curv(s):
    d=((s.L@s.V-s.V)*s.N).sum(1);e=np.linalg.norm(s.V[s.F[:,0]]-s.V[s.F[:,1]],axis=1).mean();return s.sm(d/e**2,2)     # + in creases, - on ridges
def unfold(s,on):
    """deep strokes can push the skin through itself; ease those spots until they lie flat again"""
    for k in range(4):
        Q=s.V[s.F];n=nrm(np.cross(Q[:,1]-Q[:,0],Q[:,2]-Q[:,0]));N=s.N.copy()
        for _ in range(6): N=s.L@N
        N=nrm(N);d=(n*N[s.F].mean(1)).sum(1);d*=np.sign(np.median(d));m=np.zeros(len(s.V));m[np.unique(s.F[d<.38])]=1;m*=on
        if not m.any(): break
        for _ in range(10): m=np.maximum(m,np.minimum(1,1.6*(s.L@m)))
        m=np.minimum(m,1)*on;print('unfold',k,int((d<.38).sum()),'faces,',int((m>.5).sum()),'points eased')
        for _ in range(14): s.V=s.V+m[:,None]*.8*(s.L@s.V-s.V)
        s.cav*=1-.6*m;s.N=P.normals(s.V,s.F)
    s.kd=cKDTree(s.V)
def nails(s,reg,hands=True):
    """nail beds on the back of the last joint of every finger and toe"""
    W=s.B['W'];C=s.B['C'];par=np.array(C.par);bw=np.array(C.world())[:,3][:,[0,2,1]];leaf=[b for b in range(len(par)) if b not in par];o=np.zeros(len(s.V))
    top=W.argmax(1).A1 if hasattr(W.argmax(1),'A1') else np.asarray(W.argmax(1)).ravel()
    for b in leaf:
        i=np.where((top==b)&s.r[reg])[0]
        if len(i)<20: continue
        d=nrm(bw[b]-bw[par[b]]);t=(s.V[i]-bw[b])@d;yield b,i,d,t,bw[b]
def angel():
    s=S('angel',LV);V=s.V;ax=np.abs(V[:,0]);r=s.r;skin=r['face']|r['ear']|r['hand']|r['foot']|r['neck']|r['lid'];wet=r['lip']|r['teeth']|r['tongue']
    # ---- larger forms: cheekbones, brow bone, bags, nose wings, chin
    s.dome((11.2,-10,30.6),(3.2,4,2.4),.55);s.dome((6.0,-13.5,31.3),(3.0,3,1.1),.55);s.dome((0,-22.5,28.4),(3.4,3.2,3.0),.45,False);s.dome((5.4,-17.5,28.),(1.5,2.8,1.9),.75)
    s.dome((2.7,-19.2,25.7),(1.15,1.5,1.0),-1.3);s.dome((6.5,-14.,41.2),(4.,3,1.4),.35);s.dome((0,-16.5,39.6),(1.5,3,1.6),-.35,False);s.h*=~(r['hair']|r['eye']|wet|r['foot']);s.h=s.sm(s.h,2);s.push()
    K=s.stroke
    K([(6.9,31.0),(7.5,29.2),(6.6,27.2),(5.2,26.3)],.42,.42);K([(4.6,29.9),(3.9,28.6),(3.9,27.2)],.45,.16)                          # wing of the nose
    K([(6.4,31.9),(8.0,29.6),(9.2,27.0),(10.0,24.2)],.55,.55);K([(8.6,31.4),(10.2,29.0),(11.2,26.5),(11.4,25.0)],.36,.22)            # cheek folds
    for i,(a,b,d) in enumerate(((31.9,33.3,.36),(30.9,32.3,.30),(30.1,31.4,.20))): K([(2.7+i*.4,33.6-i*.5),(5.0,a),(7.8,a+.1),(10.6+i*.3,b)],.30,d,wob=.10,seed=i)   # bags
    for i,(z1,x1) in enumerate(((38.6,14.2),(36.8,14.6),(35.0,14.5),(33.2,13.9),(31.7,13.2))): K([(10.6,35.2-.25*i),(12.3,(z1+35)/2),(x1,z1)],.24,.26,wob=.12,seed=20+i)   # crow's feet
    for i,z in enumerate((43.0,44.3,45.6,46.8)): K([(-9.6+i*.8,z-1.3),(-6,z+.25),(-2.2,z-.15),(0,z-.45),(2.2,z-.15),(6,z+.25),(9.6-i*.8,z-1.3)],.42-.04*i,.40-.06*i,mir=False,wob=.35,seed=30+i)
    K([(.9,38.4),(1.15,40.0),(1.0,41.6)],.32,.42,wob=.1);K([(2.2,38.9),(2.4,40.2),(2.1,41.3)],.24,.20)
    for i,z in enumerate((36.9,36.0,35.2)): K([(-1.9,z+.2),(0,z-.1),(1.9,z+.2)],.24,.18,mir=False,wob=.08,seed=40+i)
    for i in range(5): K([(-9.2-.2*i,32.2+i*1.75+.4*(i%2)),(-6,36.6+i*1.2),(-2.6,34.6+i*1.45)] if False else [(3.0,37.6+i*.8),(6,39.0+i*.72),(9.3,37.6+i*.72)],.20,.17,wob=.07,seed=50+i,on='lid')
    rg=np.random.default_rng(4)
    for i in range(26):                                             # short fine lines on the cheeks and temples
        x,z=rg.uniform(8.5,14),rg.uniform(26,40);a=rg.uniform(-1.2,.5);l=rg.uniform(.9,2.2);K([(x,z),(x+l*np.cos(a)*.5,z+l*np.sin(a)*.5+.1),(x+l*np.cos(a),z+l*np.sin(a))],.13,.09,wob=.12,seed=60+i)
    # ears, seen from the side: (y,z)
    E=lambda p,w,d,**k:s.stroke(p,w,d,side=1,on='ear',**k)
    rim=[(1.6,31.0),(2.2,34.2),(4.8,36.2),(8.0,36.2),(10.6,34.0),(11.6,30.4),(10.8,26.4),(9.0,22.6)];E(rim,.8,-.55,ridge=0);E([(3.0,31.5),(3.6,33.7),(5.4,34.7),(7.8,34.6),(9.4,32.8),(10.1,30.0),(9.4,26.6),(8.0,23.8)],.55,.75,ridge=.1)
    E([(7.7,33.2),(7.9,30.6),(7.6,27.6),(6.6,24.8),(5.2,23.6)],.75,-.55,ridge=0);E([(7.7,30.8),(6.0,32.4),(4.6,32.9)],.55,-.35,ridge=0)
    for m in (1,-1):
        i=r['ear']&(V[:,0]*m>0);e=np.hypot((s.V[:,1]-5.2)/1.9,(s.V[:,2]-27.6)/2.9);out=sst(.05,.5,s.N[:,0]*m);s.h-=i*out*1.7*np.exp(-e**2.6);s.cav=np.maximum(s.cav,i*out*np.exp(-e**2.6)*1.)
        e=np.hypot((s.V[:,1]-2.9)/.9,(s.V[:,2]-27.2)/1.3);s.h+=i*out*.7*np.exp(-e**2)
    E([(4.4,20.2),(6.0,19.2),(7.2,20.4)],.5,.16)
    # hands and feet
    nail=np.zeros(len(V));kn=np.zeros(len(V));pal=s.uv[:,0]<.765
    for reg in('hand',):
        for b,i,d,t,c in nails(s,reg):
            tip=np.percentile(t,99.5);up=(s.N[i][(~pal[i]) if reg=='hand' else (s.N[i][:,2]>.3)]).sum(0);up=nrm(up-d*(up@d));sd=np.cross(d,up);q=s.V[i]-c;l=max(tip,.8);wd=np.percentile(np.abs(q@sd-np.median(q@sd)),95);y=q@sd-np.median(q@sd);n=s.N[i]@up;e=np.maximum(np.abs(y)/(wd*.80),np.abs(t-(tip-.42*min(l,2.2)))/(.46*min(l,2.2)));e=(np.abs(y/(wd*.85))**2.6+np.abs((t-(tip-.42*min(l,2.2)))/(.50*min(l,2.2)))**2.6)**(1/2.6);k=sst(1.02,.90,e)*sst(.15,.45,n);nail[i]=np.maximum(nail[i],k);s.h[i]+=.10*k-.13*sst(.16,.0,np.abs(e-1.04))*sst(.05,.35,n);s.cav[i]=np.maximum(s.cav[i],.8*sst(.14,.0,np.abs(e-1.05))*sst(.05,.35,n))
    C=s.B['C'];bw=np.array(C.world())[:,3][:,[0,2,1]];W=s.B['W'];hb=[b for b in range(52,87) if b not in(58,69,76)]
    for b in hb:
        if C.par[b]<0: continue
        d=nrm(bw[b]-bw[C.par[b]]) if np.linalg.norm(bw[b]-bw[C.par[b]])>.2 else None
        if d is None: continue
        i=np.array(s.kd.query_ball_point(bw[b],2.0),int);i=i[r['hand'][i]]
        if not len(i): continue
        q=s.V[i]-bw[b];t=q@d;rr=np.linalg.norm(q-np.outer(t,d),axis=1);dor=sst(.1,.5,-(s.N[i]@np.array([0,0,-1.])));w=np.exp(-(t/.55)**2);s.h[i]+=.16*w*dor;kn[i]=np.maximum(kn[i],w)
        for o_ in(-.22,.05,.3): g=np.exp(-((t-o_+.06*noise(s.V[i],.6,b,2))/.075)**2);s.h[i]-=.055*g;s.cav[i]=np.maximum(s.cav[i],.4*g)
    tend=noise(s.V*[1.,.22,1.],.9,7,2);s.h+=r['hand']*(~pal)*.10*tend+r['foot']*.03*tend
    fi=np.where(r['foot'])[0];q=s.V[fi];side=np.sign(q[:,0])
    for a_,t_,d_,u_,hw in s.B['toes']:                                # toes: nail, joint creases, pad, tendon on the instep
        ln=np.linalg.norm(t_-a_);sd=np.cross(d_,u_);w=q-a_;x=w@d_;y=w@sd;z=w@u_;m=side==np.sign(a_[0]);n=s.N[fi]@u_;near=m*np.exp(-(np.maximum(np.abs(y)-hw*.95,0)/(.12*hw))**2)*(x>0)
        nl=.36*ln if hw>1.3 else .27*ln;xc=ln*.985-nl;e=(np.abs(y/(hw*.70))**2.8+np.abs((x-xc)/nl)**2.8)**(1/2.8);dn=sst(.12,.40,n);k=near*sst(1.02,.90,e)*dn;nail[fi]=np.maximum(nail[fi],k);v=near*np.exp(-((e-1.07)/.085)**2)*dn;s.h[fi]+=.13*k*(hw/1.2)-.17*v*(hw/1.2);s.cav[fi]=np.maximum(s.cav[fi],.85*v)
        for g,am in((.42,1.),(.10,.7)):
            for o_ in(-.055,0,.055): l=np.exp(-((x-(g+o_)*ln-.05*noise(q,.7,int(hw*50),2))/(.018*ln+.03))**2)*near*sst(.1,.6,n);s.h[fi]-=.075*am*l;s.cav[fi]=np.maximum(s.cav[fi],.55*am*l)
        kn[fi]=np.maximum(kn[fi],near*np.exp(-((x-.45*ln)/(.16*ln))**2)*sst(0,.6,n));kn[fi]=np.maximum(kn[fi],.7*near*sst(.7*ln,ln,x))
        l=np.exp(-(y*(1+.0*x)/(.30*hw+.12))**2)*m*sst(-8.,-3.,x)*sst(.6,-1.6,x)*sst(.3,.8,n);s.h[fi]+=.17*l                    # tendon
    for o,R in s.B['feet']:                                            # ankle bones, heel, veins, sole creases
        m=side==np.sign(o[0]);p=(q-o)@R.T
        for c,rr,am in(((-3.2,4.0,1.3),(1.6,1.4,1.5),.55),((-3.6,-2.7,.4),(1.5,1.4,1.4),.60),((9.5,5.4,1.2),(2.2,1.2,1.8),.30),((-4.6,.6,-4.2),(2.4,2.4,2.2),.30)): s.h[fi]+=m*am*np.exp(-(((p-np.array(c))/np.array(rr))**2).sum(1))
        ns=s.N[fi]@R[2];ve=sst(.90,.985,1-np.abs(noise(p*[.55,1,1],2.6,117,2)))*sst(.35,.8,ns)*sst(-1,2,p[:,0])*sst(10,7,p[:,0]);s.h[fi]+=m*.10*ve;so=sst(-.4,-.8,ns);l=sst(.88,.97,1-np.abs(noise(p*[.35,1.4,1],1.5,118,2)))*so;s.h[fi]-=m*.028*l;s.cav[fi]=np.maximum(s.cav[fi],m*.12*l)
    # robe: soft hanging folds, tighter near the arms, and a hem
    q=s.V;a=np.arctan2(q[:,0],-(q[:,1]-6));fo=lambda k,sx,sz,sd:1-np.abs(noise(np.c_[a*sx*3+.6*noise(q,9,sd,2),q[:,2]*sz,a*0+sd],1.,sd,2))*2.2
    rb=r['robe'];arm=sst(14,20,ax);h=.85*fo(1,1.5,.07,71)+.35*fo(1,3.1,.13,72)+.12*noise(q,1.6,73,2);h=h*(1-arm)+arm*(.7*(1-2*np.abs(noise(np.c_[q[:,2]*.55+q[:,0]*.35,q[:,1]*.18,q[:,0]*.05],1.,74,2)))+.1*noise(q,1.3,75,2));s.h+=rb*(s.sm(h,2)-.45)*.75
    # skin grain
    s.h+=skin*(.028*noise(s.V,.32,81,2)+.05*noise(s.V,1.5,82,3))+r['face']*np.exp(-np.linalg.norm((s.V-(0,-21,28.5))/(6,5,4),axis=1)**2)*-.05*sst(.25,.6,noise(s.V,.28,83))
    li=r['lip'];pl=1-np.abs(noise(np.c_[s.V[:,0]*2.3,s.V[:,2]*.28,s.V[:,0]*0],1.,119,2))*2;s.h+=li*(.045*pl+.02*noise(s.V,.3,120,2));s.cav=np.maximum(s.cav,li*.5*sst(-.2,-.8,pl))
    rim=r['robe']|skin|r['mouth']|r['dia']|li;s.h*=rim;ek=s.edge.copy();ek=np.clip(s.sm(ek,14)*3,0,1);ek=np.maximum(ek,s.edge);s.h*=1-ek;hz=np.zeros(len(V));D=s.flow('hair')
    # beard surface: long locks
    u=s.uv;lk=1-np.abs(noise(np.c_[u[:,0]*46,u[:,1]*1.6,u[:,0]*0],1.,91,2))*2;s.h+=r['hair']*(.45*lk+.16*(1-np.abs(noise(np.c_[u[:,0]*150,u[:,1]*3,u[:,0]*0],1.,92,2))*2))*sst(0,.05,u[:,1])*(1-ek)
    s.push();
    for x0,z0,z1,n in ((1.5,42.6,49.5,70),(3.2,37.4,41.9,7)):      # the centre line of the forehead and the two frown cuts
        m=(1-sst(x0*.6,x0*1.25,np.abs(s.V[:,0])))*sst(z0-.8,z0+.3,s.V[:,2])*(1-sst(z1-.3,z1+.8,s.V[:,2]))*(s.V[:,1]<-4)*r['face']
        for _ in range(n): s.V=s.V+m[:,None]*.85*(s.L@s.V-s.V)
        s.cav*=1-.6*m
    s.N=P.normals(s.V,s.F);unfold(s,r['face']&~(r['mouth']|wet));cu=curv(s);cu/=np.percentile(np.abs(cu[skin]),95);crv=np.clip(cu,-1,1)
    # ---- paint. broad tones measured on the original, everything finer is new
    X,Kc=grit.points(s.B['C'],'base',60000);kx=cKDTree(X);dd,ii=kx.query(s.V,k=40,workers=-1);w=np.exp(-(dd/1.6)**2)+1e-9;w/=w.sum(1,keepdims=True);br=(Kc[ii]*w[...,None]).sum(1)
    base=srgb('b9834f');lum=np.clip((br@grit.LU)/(base@grit.LU),.55,1.25);n1,n2,n3=noise(s.V,5,101,3),noise(s.V,1.4,102,3),noise(s.V,.45,103,2);sk=base*(.35+.65*lum)[:,None]*(1+.10*n1+.09*n2+.06*n3)[:,None]
    red=np.exp(-np.linalg.norm((s.V-(0,-21.5,28.3))/(5,5,3.4),axis=1)**2)*.8+.55*np.exp(-np.linalg.norm((np.c_[ax,s.V[:,1:]]-(11.5,-11,30))/(3.2,5,2.6),axis=1)**2)+.5*r['ear']+.35*kn+r['lid']*.45+.25*sst(.2,.7,n1);sk=mix(sk,srgb('a4553a'),np.clip(red*(.62+.3*n2),0,.8))
    spot=sst(.52,.66,noise(s.V,1.1,111,2))*sst(38,43,s.V[:,2])*r['face'];sk=mix(sk,srgb('7c4a26'),spot*.55);vein=sst(.88,.97,1-np.abs(noise(s.V,1.7,112,2))*1.)*r['hand']*(~pal);sk=mix(sk,srgb('6f6a62'),vein*.22)
    dk=np.clip(.75*s.cav+.45*np.clip(crv,0,1),0,.92);sk=mix(sk,srgb('4a2414'),dk*.85);sk=sk*(1+.22*np.clip(-crv,0,1))[:,None];sk=mix(sk,srgb('d9ae8c')*(1+.1*n3[:,None]),nail*.8);sk=mix(sk,srgb('5e2b22'),r['neck']*.25)
    ro=np.where(nail>.5,.35,.52-.12*np.clip(red,0,1))
    cl=srgb('d6d2cb')*(1+.05*n2)[:,None]*(.62+.38*np.clip(lum*0+1,0,1))[:,None]*(1+.0*n1)[:,None];cl=mix(cl,srgb('8d8791'),np.clip(crv*.75+.12*n1,0,.8));cl=cl*(1+.12*np.clip(-crv,0,1))[:,None];weave=noise(s.V*[1,1,1],.16,121)*.05;cl*=(1+weave)[:,None];cl=mix(cl,srgb('77685a'),sst(-9,-17,s.V[:,2]+2*n1)*.45*np.clip(.6+n2,0,1))
    rb_=r['robe'][:,None]
    hue=lambda t:np.stack([np.interp(t%1,np.linspace(0,1,8),c) for c in np.array([srgb(h) for h in('d88f9c','a98fd0','6f86cf','74b9c4','7fc48e','cfd07f','dfa878','d88f9c')]).T],1)
    hv=np.clip(u[:,1]/.61,0,1);gr=mix(np.broadcast_to(srgb('98938d'),s.V.shape),srgb('f1eeea'),sst(.0,.30,hv+.1*n2));gr=gr*(1+.16*noise(np.c_[u[:,0]*230,u[:,1]*2,u[:,0]*0],1.,93,2))[:,None];hr=mix(gr,hue((u[:,0]-.52)/.41*1.0+.05*n1)*1.0,sst(.42,.98,hv+.06*n2)*.80);hr=hr*(1-.4*np.clip(crv,0,1))[:,None]
    mo=mix(np.broadcast_to(srgb('4a1512'),s.V.shape),srgb('1a0706'),sst(-15,-9,s.V[:,1]));col=np.where(rb_,cl,np.where(r['hair'][:,None],hr,np.where((r['mouth']|r['dia'])[:,None],mo,sk)));lip=r['mouth']*sst(-15.2,-16.6,s.V[:,1]);col=mix(col,srgb('95503f'),lip*.9)
    ro=np.where(r['robe'],.85,np.where(r['hair'],.7,np.where(r['mouth'],.4,ro)))
    # lips fade into the skin at their outer edge; old ivory teeth, tongue
    v=s.V;wu=np.asarray(s.B['W'][:,[8,28,31,32]].sum(1)).ravel();wd_=np.asarray(s.B['W'][:,[22,23,24,30,33]].sum(1)).ravel();up=wu>=wd_;o_=np.where(up,sst(.30,.86,s.N[:,2]),sst(-.25,-.80,s.N[:,2]));lc=srgb('9c6047')*(1+.16*n2+.10*n3-.25*sst(-.1,-.9,pl))[:,None];lc=mix(lc,sk*.92,np.clip(o_*1.0+.18,0,1));lc=mix(lc,srgb('3a1410'),.6*np.where(up,sst(-.45,-.95,s.N[:,2]),sst(.5,.98,s.N[:,2])));col=np.where(li[:,None],lc,col)
    tc=srgb('d3c39a')*(1+.10*n2+.05*n3)[:,None];root=np.where(up,sst(20.6,21.5,v[:,2]),sst(20.1,19.7,v[:,2]));tc=mix(tc,srgb('8a6236'),.65*root);tc=mix(tc,srgb('6e4a2a'),.35*sst(.3,.7,noise(v,.5,122,2)));col=np.where(r['teeth'][:,None],tc,col);col=np.where(r['tongue'][:,None],srgb('9c4a45')*(1+.15*n3)[:,None],col)
    ro=np.where(li,.40+.1*o_,np.where(r['teeth'],.24,np.where(r['tongue'],.30,ro)))
    return s,np.clip(col,0,1),ro,D
def demon():
    s=S('demon',LV);r=s.r;V=s.V;ax=np.abs(V[:,0]);soft=r['skin']|r['limb'];K=s.stroke
    hd=sst(33,42,V[:,2])*sst(14,4,V[:,1])
    # ---- larger forms: brow bones, cheek bags, nose, lips, belly and thigh fat
    s.dome((5.5,-9.5,63.6),(4.2,3.5,1.5),.75);s.dome((0,-9,62.4),(1.8,3,1.8),.45,False);s.dome((9.2,-7,54.5),(3.0,4,3.6),.8);s.dome((0,-13,53.6),(2.6,3,1.8),.7,False);s.dome((3.4,-10.5,53.6),(1.5,2.4,1.4),.75);s.dome((1.7,-12.8,52.3),(.95,1.3,.75),-1.0);s.dome((0,-9,38.5),(5.5,5,3.0),.8,False)
    s.dome((0,-2,20),(9,7,7),.9,False);s.dome((12,2,27),(6,7,4),.7);s.h*=soft;s.h=s.sm(s.h,2);s.push();V=s.V
    # ---- folds and wrinkles
    K([(.6,60.4),(3,61.4),(6,62.6),(9.6,62.6),(11.8,60.8)],.7,-.55,ridge=0);K([(1.0,63.8),(4,65.2),(7.5,66.0),(10.6,65.3)],.5,.5,wob=.2)
    for i,z in enumerate((67.0,68.6,70.2)): K([(1.2,z-.6),(4.2,z+.5),(8,z+.3),(10.8,z-1.4)],.42,.36-.06*i,wob=.35,seed=3+i)
    K([(1.0,61.0),(1.3,63.5),(.9,66.0)],.40,.5,wob=.15);K([(2.6,61.9),(3.0,63.6)],.3,.3)
    for i in range(4): K([(-2.2,57.8-i*.95),(0,57.4-i*.95),(2.2,57.8-i*.95)],.28,.26,mir=False,wob=.1,seed=10+i)
    for i,(a,b,d) in enumerate(((56.6,57.4,.42),(55.4,56.0,.32),(54.2,54.7,.22))): K([(2.6+i*.5,57.2-i),(5.4,a),(8.2,a+.2),(10.4+.3*i,b)],.36,d,wob=.15,seed=14+i)
    K([(3.9,55.8),(5.9,54.0),(8.4,50.4),(10.4,47.0),(11.2,43.6)],.70,.85);K([(6.8,55.6),(9.4,52.4),(11.6,48.8),(12.6,45.4)],.50,.42,wob=.2);K([(9.0,46.6),(10.2,44.4),(9.6,41.6),(7.2,38.6)],.45,.42)
    for i in range(4): K([(10.8,59.4-.6*i),(12.8,60.4-1.6*i),(14.6,61.6-2.6*i)],.3,.3,wob=.15,seed=20+i)
    for i,x in enumerate(np.linspace(0,7.4,9)): K([(x,51.0-.12*x),(x*1.08+.05,48.9-.06*x)],.26,.26,wob=.08,seed=30+i,mir=x>0);K([(x*.95,43.4+.16*x*.6),(x,41.2+.2*x)],.26,.24,wob=.08,seed=45+i,mir=x>0)   # lip pleats
    K([(-8.2,46.0),(-4,43.9),(0,43.0),(4,43.9),(8.2,46.0)],.6,-.4,ridge=0,mir=False);K([(-6.8,40.6),(-3,39.8),(0,39.5),(3,39.8),(6.8,40.6)],.42,.45,mir=False,wob=.15)
    rg=np.random.default_rng(6)
    for i in range(34): x,z=rg.uniform(3,14),rg.uniform(36,66);a=rg.uniform(.9,2.2);l=rg.uniform(1.2,3.);K([(x,z),(x+l*np.cos(a)*.5+.1,z+l*np.sin(a)*.5),(x+l*np.cos(a),z+l*np.sin(a))],.17,.13,wob=.2,seed=60+i)
    # belly folds
    K([(-15,31.5),(-9,29.4),(0,28.4),(9,29.4),(15,31.5)],.9,.8,mir=False,wob=.4);K([(-14,17.0),(-7,13.6),(0,12.6),(7,13.6),(14,17.0)],.8,.75,mir=False,wob=.4);K([(-8,24),(0,22.9),(8,24)],.5,.35,mir=False,wob=.4);s.dome((0,-4.5,20.4),(.9,3,.7),-1.1,False)
    q=s.V;a_=np.arctan2(q[:,0],-(q[:,1]-14));ridg=lambda p,sc,sd:1-2*np.abs(noise(p,sc,sd,3))
    body=soft*(1-.6*hd);s.h+=body*(.30*ridg(np.c_[q[:,0]*1.1,q[:,1]*1.1,q[:,2]*.34],3.4,71)+.17*ridg(np.c_[q[:,0],q[:,1],q[:,2]*.45],1.4,72));s.h+=soft*hd*(.10*ridg(np.c_[q[:,0],q[:,1],q[:,2]*.5],1.1,73))
    # warts, pores and leathery cells
    p=q[soft];w=rg.choice(len(p),260,replace=False);R=rg.uniform(.22,.62,260);k=cKDTree(p[w]);d,i=k.query(q);e=d/R[i];s.h+=soft*(1-.75*hd)*.42*R[i]*np.exp(-e**2*1.6);wart=np.exp(-e**2*1.6)*soft*(1-.75*hd)
    w=rg.choice(len(p),42000,replace=False);d,_=cKDTree(p[w]).query(q,k=2,workers=-1);cell=sst(0,.13,d[:,1]-d[:,0]);s.h+=soft*(.075*cell+.03*noise(q,.25,74));s.cav=np.maximum(s.cav,soft*.35*(1-cell))
    # spine bumps
    for z in np.arange(24,66,3.1): i=np.argmax(np.where((ax<1.2)&(np.abs(q[:,2]-z)<.6)&soft,q[:,1],-99));s.dome(q[i],(1.0,1.6,1.1),.8,False)
    # horns, claws, tusks: rings and lengthwise grooves; wings: ribs and veins
    C=s.B['C'];hx=s.uv;s.h+=r['horn']*(.16*ridg(np.c_[hx[:,0]*40,hx[:,1]*5,hx[:,0]*0],1.,81)+.10*np.sin(np.linalg.norm(q-np.array([0,8,60.]),axis=1)*3.2+2*noise(q,2,82)))
    wr=np.where(r['wing'],1,0);rt=np.array([0,12.5,46.]);wa=np.arctan2(q[:,2]-rt[2],np.hypot(q[:,0],q[:,1]-rt[1]));vw=np.maximum(np.clip(1-np.abs(np.mod(wa*7.5+.25*noise(q,3,83,2),1)-.5)*2*1.15,0,1)*1.0,(1-np.abs(noise(q,3.4,84,2))*2.4)*.9);s.h+=r['wing']*(.30*sst(.72,.98,vw));s.h*=~(r['eye']|r['mouth']);ek=np.clip(s.sm(s.edge.copy(),10)*2.5,0,1);s.h*=1-.8*ek;s.push()
    cu=curv(s);cu/=np.percentile(np.abs(cu[soft]),95);crv=np.clip(cu,-1,1);q=s.V;n1,n2,n3=noise(q,6,101,3),noise(q,1.6,102,3),noise(q,.4,103,2)
    X,Kc=grit.points(C,'base',90000);kx=cKDTree(X);dd,ii=kx.query(q,k=48,workers=-1);w=np.exp(-(dd/1.25)**2)+1e-9;w/=w.sum(1,keepdims=True);br=(Kc[ii]*w[...,None]).sum(1);l=(br@grit.LU)[:,None];sk=np.clip(l+(br-l)*1.08,0,1)*1.05
    sk=sk*(1+.22*n1+.20*n2+.08*n3)[:,None];sk=mix(sk,srgb('5a1430')*.9,.22*sst(0,.6,noise(q,4,104,2)));sk=mix(sk,srgb('1c060a'),np.clip(.62*np.clip(crv,0,1)+.5*s.cav,0,.85));sk=sk*(1+.55*np.clip(-crv,0,1))[:,None];sk=mix(sk,srgb('b0485a'),wart*.35);vein=sst(.90,.985,1-np.abs(noise(q,3.2,105,2)))*(1-hd);sk=mix(sk,srgb('3a0f3c'),vein*.45)
    lip=soft*np.exp(-((q[:,2]-(43.4+.030*q[:,0]**2))/1.5)**2)*(ax<9.5)*(q[:,1]<-4);sk=mix(sk,srgb('9c4468')*(1+.25*n2-.3*np.clip(crv,0,1))[:,None],lip*.6)
    bone=mix(br*1.15,srgb('b89a6c')*(1+.2*n2)[:,None],.45*sst(.08,.3,l[:,0]));bone=mix(bone,srgb('3a2416'),np.clip(.55*np.clip(crv,0,1)+.25*sst(.2,.8,n2),0,.8))
    wg=mix(np.broadcast_to(srgb('3c1210'),q.shape),srgb('8a2c22'),np.clip(sst(.72,.98,vw)*.8+.2*n1,0,1));mo=np.broadcast_to(srgb('240608'),q.shape)
    col=np.where(r['horn'][:,None],bone,np.where(r['wing'][:,None],wg,np.where(r['mouth'][:,None],mo,sk)));ro=np.where(r['horn'],.38,np.where(r['wing'],.6,.48-.10*lip+.1*n2))
    cr=soft&(q[:,2]>64)&(ax<5.6+.6*n2+.10*(q[:,2]-64))&(q[:,1]<16)&(s.N[:,2]>-.2);s.r['hair']=cr;col=mix(col,srgb('1c140d')*(1+.3*n3[:,None]),np.clip(s.sm(cr*1.,8),0,1)*.92);D=np.array([0,1.,.55])+np.stack([.5*np.sign(q[:,0])*np.clip(ax/6,0,1),q[:,0]*0,q[:,0]*0],1);D=nrm(D-s.N*(D*s.N).sum(1,keepdims=True))*cr[:,None]
    return s,np.clip(col,0,1),ro,D
if __name__=='__main__':
    n=sys.argv[1];LV=int(sys.argv[2]) if len(sys.argv)>2 else 5;s,col,ro,D=globals()[n]()
    W=s.B['W'].toarray();b=np.argsort(-W,1)[:,:4];w=np.take_along_axis(W,b,1);w/=w.sum(1,keepdims=True)
    np.savez(f'{WORK}/d_{n}.npz',b=b.astype('u1'),w=w.astype('f4'),V=s.V.astype('f4'),F=s.F,N=s.N.astype('f4'),col=col.astype('f4'),ro=ro.astype('f4'),D=D.astype('f4'),uv=s.uv.astype('f4'),**{'r_'+k:v for k,v in s.r.items()});print(n,'dense',len(s.V),'nan',int(np.isnan(col).sum()),'offset ok')
