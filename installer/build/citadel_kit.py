"""temple parts. A vertex = anchor (u, v inside a cell of the game's own mesh; v down) + offset (a along the wall, b up, z out) in units of the
cell's own scale S. Big extents use anchors and stretch with the cell, thickness uses offsets and keeps its proportions.
mode: 0 always, 1 evil only, 2 neutral and good, 3 good only"""
import numpy as np
RG=lambda s:np.random.default_rng(s)
SW=lambda i:(9,(i%4+.5)/4,(i//4+.5)/4,.085)      # colour swatches, layer 9
COLM,CAPM,METAL,LEAF,CLOTH,WOOD,GLASS,FLOWER,DARK,BONE=map(SW,range(10));QUOIN=(0,.055,.5,.045);WALLS=(0,.5,.5,.3)
class Kit:
    def __init__(s): s.A=[];s.O=[];s.N=[];s.T=[];s.K=[];s.I=[];s.n=0;s.mode=0;s.up=0
    def add(s,anc,off,nor,tex,f,ao=1.,uv=None):
        anc=np.asarray(anc,float).reshape(-1,2);n=len(anc);off=np.broadcast_to(np.asarray(off,float),(n,3));nor=np.asarray(nor,float).reshape(-1,3);nor=nor/np.maximum(np.linalg.norm(nor,axis=1,keepdims=True),1e-9);k,tu,tv,r=tex
        if uv is None: uv=np.stack([tu+np.clip((off[:,0]+anc[:,0]*.7)*1.3%1-.5,-.5,.5)*2*r,tv+np.clip((off[:,1]+anc[:,1]*.7+off[:,2])*1.3%1-.5,-.5,.5)*2*r],1) if k!=9 else np.stack([tu+np.clip(off[:,0]*2+off[:,2],-1,1)*r,tv+np.clip(off[:,1]*2,-1,1)*r],1)
        s.A.append(anc);s.O.append(np.c_[off,np.broadcast_to(ao,(n,))]);s.N.append(np.broadcast_to(nor,(n,3)));s.T.append(uv);s.K.append(np.full(n,k|s.mode<<4|s.up<<10));s.I.append(np.asarray(f).reshape(-1,3)+s.n);s.n+=n
    def grid(s,anc,off,tex,closed=False,ao=1.,flip=1,uv=None,est=(1.,1.)):
        """surface from arrays [i][j]; normals from the shape itself (est = cell width, height in S)"""
        anc=np.asarray(anc,float);off=np.asarray(off,float);P=off.copy();P[...,0]+=anc[...,0]*est[0];P[...,1]-=anc[...,1]*est[1];n,m=P.shape[:2]
        du=np.gradient(P,axis=0) if n>2 else np.repeat((P[1:]-P[:1]),2,0);dv=(np.roll(P,-1,1)-np.roll(P,1,1)) if closed else (np.gradient(P,axis=1) if m>2 else np.repeat(P[:,1:]-P[:,:1],2,1));N=np.cross(du,dv)*flip
        f=[(i*m+j,i*m+(j+1)%m,(i+1)*m+j) for i in range(n-1) for j in range(m if closed else m-1)]+[(i*m+(j+1)%m,(i+1)*m+(j+1)%m,(i+1)*m+j) for i in range(n-1) for j in range(m if closed else m-1)]
        s.add(anc.reshape(-1,2),off.reshape(-1,3),N.reshape(-1,3),tex,f,np.broadcast_to(ao,(n,m)).ravel() if np.ndim(ao) else ao,uv)
    def block(s,u0,v0,u1,v1,z0,z1,tex,g=(0,0,0,0),bev=.012,ao=1.,uvbox=False,tilt=0.):
        """bevelled stone between two anchors; g = extra offsets (left, right, bottom, top)"""
        c=[(u0,v1,g[0],g[2],1,1,0),(u1,v1,g[1],g[2],-1,1,0),(u1,v0,g[1],g[3],-1,-1,1),(u0,v0,g[0],g[3],1,-1,1)];anc=[(x[0],x[1]) for x in c]
        R0=[(x[2],x[3],z0) for x in c];R1=[(x[2],x[3],z1-bev-tilt*x[6]) for x in c];R2=[(x[2]+x[4]*bev,x[3]+x[5]*bev,z1-tilt*x[6]) for x in c];nn=[(0,-1,0),(1,0,0),(0,1,0),(-1,0,0)]
        uv=None
        if uvbox: uv=np.array(anc)
        s.add(anc,R2,[(0,tilt*3,1)]*4,tex,[(0,1,2),(0,2,3)],ao,uv)
        for i in range(4):
            j=(i+1)%4;a=[anc[i],anc[j],anc[j],anc[i]];e=np.array(nn[i]);v2=uv[[i,j,j,i]] if uvbox else None
            if bev>0: s.add(a,[R1[i],R1[j],R2[j],R2[i]],[tuple(e*.7+np.array([0,0,.7]))]*4,tex,[(0,1,2),(0,2,3)],ao*1.05,v2)
            s.add(a,[R0[i],R0[j],R1[j],R1[i]],[nn[i]]*4,tex,[(0,1,2),(0,2,3)],np.array([.55,.55,1,1])*ao,v2)
    def course(s,v,prof,tex,u0=0.,u1=1.,n=8,ao=1.):
        """moulding along the wall; prof = [(b, z)] from bottom to top"""
        prof=np.array(prof,float)
        for a,b in zip(prof,prof[1:]):
            e=b-a;N=(0,-e[1],e[0]);U=np.linspace(u0,u1,n+1);anc=np.array([(u,v) for u in U for _ in(0,1)]);off=np.array([(0,)+tuple(q) for _ in U for q in(a,b)]);s.add(anc,off,[N]*len(anc),tex,[t for i in range(n) for t in((2*i,2*i+2,2*i+3),(2*i,2*i+3,2*i+1))],ao)
    def lathe(s,u,prof,tex,z=0.,n=12,a=0.,ao=1.):
        """round post; prof = [(v anchor, b, radius)] from bottom to top"""
        t=np.linspace(0,2*np.pi,n,endpoint=False);anc=[[(u,p[0])]*n for p in prof];off=[[(a+p[2]*np.cos(x),p[1],z+p[2]*np.sin(x)) for x in t] for p in prof];s.grid(anc,off,tex,True,ao)
    def tube(s,anc,off,r,tex,n=6,ao=1.,est=(1.,1.)):
        """rod along a path of anchors and offsets"""
        anc=np.asarray(anc,float);off=np.asarray(off,float);r=np.broadcast_to(np.asarray(r,float),(len(off),));P=off.copy();P[:,0]+=anc[:,0]*est[0];P[:,1]-=anc[:,1]*est[1];t=np.gradient(P,axis=0);t/=np.maximum(np.linalg.norm(t,axis=1,keepdims=True),1e-9);ref=np.where(np.abs(t[:,2:])>.8,[[0,1.,0]],[[0,0,1.]]);x=np.cross(t,ref);x/=np.maximum(np.linalg.norm(x,axis=1,keepdims=True),1e-9);y=np.cross(t,x);h=np.linspace(0,2*np.pi,n,endpoint=False)
        O=off[:,None]+(x[:,None]*np.cos(h)[None,:,None]+y[:,None]*np.sin(h)[None,:,None])*r[:,None,None];s.grid(np.repeat(anc[:,None],n,1),O,tex,True,ao,est=est)
    def horn(s,u,v,b,z,d,L,r,tex,cur=(0,.6,0),k=9,n=8):
        t=np.linspace(0,1,k)[:,None];d=np.array(d,float);d/=np.linalg.norm(d);c=np.array([[0,b,z]])+d*L*t+np.array([cur])*L*t**2;s.tube([(u,v)]*k,c,r*(1-t[:,0]**1.3)*(1+.13*np.cos(t[:,0]*44))+.002,tex,n)
    def ball(s,u,v,a,b,z,r,tex,n=8):
        t=np.linspace(-np.pi/2,np.pi/2,n//2+1);s.lathe(u,[(v,b+r*np.sin(x),r*np.cos(x)+1e-4) for x in t],tex,z,n,a)
    def window(s,cx,sy,w,h,d,glow=True):
        """pointed window: moulded frame, sill on brackets, lead bars"""
        cx,sy,w,h=cx/64,sy/64,w/64*1.12,h/64;sp=sy-h*.62;n=10 if d>1 else 5;t=np.linspace(0,1,n);R=[(cx+w*(1-x**1.7),sp-h*.42*np.sin(x*np.pi/2)**.8) for x in t];L=[(2*cx-u,v) for u,v in R][::-1];path=[(cx+w,sy)]+R+L[1:]+[(cx-w,sy)];path=np.array(path)
        c=np.array([cx,(sp+sy)/2]);
        for r0,r1,z0,z1 in((0.,.032,.055,.055),(.032,.05,.055,.0),(0.,0.,-.05,.055)):      # face, outer slope, inner side
            out=np.zeros((len(path),2));g=np.gradient(path*[1,1],axis=0);nr=np.stack([-g[:,1],-g[:,0]],1);nr/=np.maximum(np.linalg.norm(nr,axis=1,keepdims=True),1e-9);nr*=np.sign(((path-c)*[1,-1]*nr).sum(1,keepdims=True)+1e-9)
            s.grid(np.stack([path,path],1),np.stack([np.c_[nr*r0,np.full(len(path),z0)],np.c_[nr*r1,np.full(len(path),z1)]],1),QUOIN,ao=1.0 if r1 else .6)
        s.block(cx-w,sy,cx+w,sy,0,.085,QUOIN,(-.055,.055,-.05,.0),.01)
        if d>1:
            for x in(-w,w): s.block(cx+x,sy,cx+x,sy,0,.055,QUOIN,(-.02,.02,-.11,-.05),.008)
            s.tube([(cx,sy),(cx,sy-h)],[(0,0,.0),(0,0,.0)],.006,METAL,4)
            for q in(.3,.6): s.tube([(cx-w,sy-h*q),(cx+w,sy-h*q)],[(0,0,.0),(0,0,.0)],.006,METAL,4)
        P=np.vstack([path,[(cx,sy-.01)]]);m=len(path);s.add(P,[(0,0,-.012)]*len(P),[(0,0,1)]*len(P),GLASS,[(i,i+1,m) for i in range(m-1)])
def swag(k,u0,u1,v,z,sag,d):
    """hanging chain when evil, flower garland when good"""
    n=15 if d>1 else 8;t=np.linspace(0,1,n);b=-sag*4*t*(1-t);r=RG(3)
    k.mode=1
    for i in range(n):
        a=np.linspace(0,2*np.pi,7);w=i%2;off=[(.018*np.cos(x)*1.3,b[i]+.018*np.sin(x)*(1-w),z+.018*np.sin(x)*w) for x in a];k.tube([(u0+(u1-u0)*t[i],v)]*7,off,.006,METAL,4)
    k.mode=3;k.tube(np.c_[u0+(u1-u0)*t,np.full(n,v)],np.c_[t*0,b,t*0+z],.016,LEAF,5)
    for i in range(n*3):
        x=r.random();y=-sag*4*x*(1-x);k.ball(u0+(u1-u0)*x,v,r.normal(0,.008),y+r.normal(0,.014),z+.012+r.random()*.012,.011+.009*r.random(),FLOWER if i%3==0 else LEAF,6)
    k.mode=0
def pilaster(k,d,seed,v0=0.,v1=1.,n=4,w=.105,z=.075):
    r=RG(seed)
    for i in range(n):
        a=v0+(v1-v0)*i/n;b=v0+(v1-v0)*(i+1)/n;q=w*(1.18 if i%2 else .92);zz=z*(1+.25*r.random());k.block(0,a,0,b,-.02,zz,(0,.055,(i+.5)/4*.9+.05,.045),(-q,q,.007,-.007),.018 if d else 0,.95+.1*r.random())
CORN=[(-.10,.0),(-.095,.05),(-.06,.055),(-.05,.085),(-.02,.12),(.0,.125),(.012,.15),(.04,.15),(.05,.12),(.05,.0)]
def cornice(k,d,v=0.,dent=True,sc=1.):
    k.course(v,[(b*sc,z*sc) for b,z in(CORN if d>1 else CORN[::3]+[CORN[-1]])],QUOIN,n=8 if d else 4)
    if dent and d>1:
        for i in range(7): u=(i+.5)/7;k.block(u,v,u,v,0,.105*sc,QUOIN,(-.032*sc,.032*sc,-.145*sc,-.10*sc),.006)
def wall(k,d,seed,rough=9):
    if d<2:return
    r=RG(seed)
    for i in range(rough): # single stones standing proud of the rubble
        u,v=r.uniform(.17,.83),r.uniform(.13,.93);a,b=r.uniform(.045,.09),r.uniform(.028,.05);k.block(u,v,u,v,-.01,r.uniform(.018,.04),(0,u,v,.03),(-a,a,-b,b),.012)
def corbels(k,d):
    n=6 if d>1 else 4
    for i in range(n): # brackets that carry the gallery above
        u=(i+.5)/n;w=.042;P=[(-.26,.0),(-.25,.03),(-.19,.045),(-.14,.085),(-.10,.15),(-.08,.17),(-.03,.17)]
        for sx in(-1,1):
            m=len(P);pts=[(sx*w,b,z) for b,z in P]+[(sx*w,b,-.02) for b,z in P];k.add([(u,0)]*2*m,pts,[(sx,0,0)]*2*m,QUOIN,[t for j in range(m-1) for t in((j,j+1,m+j),(j+1,m+j+1,m+j))],.9)
        k.grid([[(u,0)]*2]*len(P),[[(-w,b,z),(w,b,z)] for b,z in P],QUOIN,ao=.95)
def gallery(k,d,seed):
    n=14 if d>1 else 8 if d else 4;ru=.205;cap=.41;top=.075;sill=.89;zb=-.40;ns=16 if d>1 else 9 if d else 5
    arch=lambda x:cap-.235*np.sqrt(np.maximum(0,1-(x/ru)**2)) if abs(x)<ru else cap
    U=np.unique(np.r_[np.linspace(0,ru,n),.25,np.linspace(.5-ru,.5+ru,2*n-1),.75,np.linspace(1-ru,1,n)]);Y=np.array([arch(min(abs(u),abs(u-.5),abs(u-1))) for u in U]);m=len(U)
    tri=[t for i in range(m-1) for t in((2*i,2*i+2,2*i+3),(2*i,2*i+3,2*i+1))];anc=np.array([(u,q) for u,y in zip(U,Y) for q in(y,top)]);k.add(anc,(0,0,0),[(0,0,1)]*len(anc),WALLS,tri,1.,np.c_[.15+.7*anc[:,0],anc[:,1]])      # spandrels
    k.grid([[(u,y)]*2 for u,y in zip(U,Y)],[[(0,0,0),(0,0,-.17)]]*m,QUOIN,ao=np.array([[.8,.4]]*m));k.add(anc,(0,0,-.17),[(0,0,-1)]*len(anc),QUOIN,tri,.35)     # soffit and back
    for c,a0,a1 in((0,0,np.pi/2),(.5,0,np.pi),(1,np.pi/2,np.pi)):         # arch stones
        q=int(round((a1-a0)/np.pi*(9 if d else 5)));e=np.linspace(a0,a1,q+1)
        for i in range(q):
            t=np.linspace(e[i]+.012,e[i+1]-.012,4 if d>1 else 2);A=[(c+ru*np.cos(x),cap-.235*np.sin(x)) for x in t];key=.012*((i+seed)%2);C=[[(0,0,0),(0,0,.035+key),(.075*np.cos(x),.075*np.sin(x),.035+key),(.075*np.cos(x),.075*np.sin(x),0)] for x in t]
            for j in range(3): k.grid([[x]*2 for x in A],[y[j:j+2] for y in C],QUOIN,flip=-1)
    k.block(0,sill,1,1,zb,.05,(3,.5,.95,.02),(0,0,0,0),.012);  # sill bed
    for i in range(4): k.block(i/4,sill+.01,(i+1)/4,1.,-.02,.085,(3,(i+.5)/4,.94,.03),(.006,-.006,0,.012),.016 if d else 0)
    for u in(.25,.75):
        z=-.055;r=.047;P=[(sill,.0,.078),(sill,.022,.078),(sill,.03,.066),(sill,.045,.069),(sill,.056,.052),(sill,.07,r*1.04)]+[(sill+(cap-sill)*t,0,r*(1.04-.14*t+.03*np.sin(t*np.pi))) for t in(.15,.35,.55,.75,.9)]
        k.lathe(u,P[:6] if d else P[4:6],CAPM,z,ns);k.lathe(u,P[5:]+[(cap,-.10,r*.9)],COLM,z,ns);k.lathe(u,[(cap,-.10,r*1.05),(cap,-.09,r*1.15),(cap,-.075,r*.98),(cap,-.04,r*1.3),(cap,-.015,r*1.75)],CAPM,z,ns);k.block(u,cap,u,cap,z-.095,z+.10,CAPM,(-.095,.095,-.016,.022),.008)
        if d>1:
            for i in range(8): a=i*np.pi/4+.39;k.horn(u,cap,-.075,z,(np.cos(a)*.6,1,np.sin(a)*.6),.05,.016,CAPM,(np.cos(a)*.9,-.2,np.sin(a)*.9),5,5)     # capital leaves
    rail=.715
    for u0,u1 in((0.,.25),(.25,.75),(.75,1.)):
        k.block(u0,rail,u1,rail,-.085,-.02,CAPM,(.03 if u0 else 0,-.03 if u1<1 else 0,-.014,.018),.006)
        if d:
            q=6 if u1-u0>.3 else 3
            for i in range(q): u=u0+(u1-u0)*(i+.5)/q;k.lathe(u,[(sill,0,.018),(sill,.02,.013),((sill+rail)/2+.03,0,.022),((sill+rail)/2-.02,0,.012),(rail,-.012,.017)],CAPM,-.055,7 if d>1 else 5)
    cornice(k,d,.035,True,.95)
    if d and seed%2==0: swag(k,.27,.73,rail,.0,.075,d)
    if d>1: # lantern in the middle arch
        k.tube([(.5,.2),(.5,.2)],[(0,.03,-.12),(0,-.05,-.12)],.004,METAL,4);k.lathe(.5,[(.2,-.13,.006),(.2,-.12,.028),(.2,-.065,.032),(.2,-.045,.005)],GLASS,-.12,6);k.lathe(.5,[(.2,-.07,.042),(.2,-.045,.02),(.2,-.03,.004)],METAL,-.12,6)
ROWS=np.array([0,4.6,12.3,20.3,27.2,31.8,40.4,47.6,52.4,60.2,64.])/64
def roof(k,d,seed,eave,main):
    r=RG(seed);k.mode=0 if main else 2        # the parts of the roof that turn into the evil spikes lose their tiles as they stretch
    if d:
        for i in range(9): # single tiles, lapped over the row below
            n=9 if d>1 else 6;e=np.cumsum(r.uniform(.75,1.3,n));e=np.r_[0,e/e[-1]]
            for j in range(n):
                z=.036+.016*r.random();k.block(e[j],ROWS[i],e[j+1],ROWS[i+1],-.01,z,SW(11+int(r.integers(5))),(.004,-.004,-.035-.02*r.random(),0),.007 if d>1 else 0,.95+.08*r.random(),uvbox=False,tilt=.03)
    k.mode=0
    if not main and d:
        k.mode=1
        k.horn(.5,.62,0,-.01,(0,.5,1),.13,.03,BONE,(0,.3,0))
        k.mode=0
    if main and d: # ridge tiles over every corner
        for i in range(7): a,b=i/7,(i+1)/7;t=np.linspace(0,np.pi,6);k.grid([[(0,b)]*6,[(0,a)]*6],[[(.058*np.cos(x),-.02,.03+.066*np.sin(x)) for x in t],[(.046*np.cos(x),0,.018+.052*np.sin(x)) for x in t]],SW(11+i%5),flip=-1)
    if eave:
        k.mode=0 if main else 2
        k.course(1.,[(-.03,-.14),(-.05,.03),(-.045,.075),(.0,.08),(.01,.05)],WOOD,n=6)
        if d:
            for i in range(6): u=(i+.5)/6;k.block(u,1.,u,1.,-.22,.045,WOOD,(-.022,.022,-.095,-.04),.006)        # rafter ends
            if not main: k.mode=0;return
            k.mode=1;k.horn(0,1.,0,.05,(0,-.25,1),.34,.05,METAL,(0,.75,0));k.horn(.5,1.,0,.05,(0,-.5,1),.2,.03,METAL,(0,.5,0))
            k.mode=3;k.lathe(0,[(1.,.02,.02),(1.,.05,.03),(1.,.065,.018)],METAL,.09,10);k.ball(0,1.,0,.105,.09,.045,METAL,10);k.horn(0,1.,.14,.09,(0,1,0),.10,.018,METAL,(0,0,0));k.mode=0
def dormer(k,d):
    if not d:return
    u,v=.5,.62;w=.13;H=.25;k.up=1;k.mode=2;k.block(u,v,u,v,-.2,.23,WALLS,(-w,w,-.03,H),.01);a=np.array([(-w-.05,H-.03,0),(0,H+.17,0),(w+.05,H-.03,0)])
    for i in(0,1):
        p,q=a[i],a[i+1]
        for j in range(4):
            x=p+(q-p)*(j/4 if i==0 else (3-j)/4);y=p+(q-p)*((j+1.12)/4 if i==0 else (3-j+1.12)/4);y=np.where(1,y,y);k.add([(u,v)]*4,[(x[0],x[1]+.02-.004*j,.29),(y[0],y[1]+.01,.29),(y[0],y[1]+.01,-.25),(x[0],x[1]+.02-.004*j,-.25)],[(-1 if i==0 else 1,1,0)]*4,SW(11+j),[(0,1,2),(0,2,3)])
    k.add([(u,v)]*3,[(-w,H,.232),(w,H,.232),(0,H+.15,.232)],[(0,0,1)]*3,WALLS,[(0,1,2)]);ww=.055
    k.block(u,v,u,v,.2,.245,GLASS,(-ww,ww,.05,.2),0)
    for g in((-ww-.02,-ww,.04,.21),(ww,ww+.02,.04,.21),(-ww-.02,ww+.02,.2,.225),(-ww-.03,ww+.03,.02,.045),(-.006,.006,.05,.2)): k.block(u,v,u,v,.2,.262,QUOIN,g,.004)
    k.mode=0;k.up=0
def banner(k,d):
    if not d:return
    n=9;t=np.linspace(0,1,n);U=np.linspace(-.13,.13,7);z=lambda x,y:.10+.012*np.sin(x*40+y*3)*(.3+y);k.tube([(.5,.16)]*2,[(-.17,0,.10),(.17,0,.10)],.012,METAL,6)
    for x in(-.17,.17): k.ball(.5,.16,x,0,.10,.022,METAL,8)
    k.grid([[(.5,.16+.52*y)]*7 for y in t],[[(x,-.10*(y>.99)*(1-abs(x)/.13),z(x,y)) for x in U] for y in t],CLOTH,uv=np.array([[(CLOTH[1]+x/.13*.115,CLOTH[2]-.115+.23*y) for x in U] for y in t]).reshape(-1,2))
def fence(k,d):
    n=9 if d else 3
    for i,(c,w) in enumerate(((.0,.018),(.13,.02),(.27,.018),(.44,.022),(.59,.018),(.74,.021),(.86,.018))):
        t=np.linspace(0,1,n);k.tube(np.c_[np.full(n,c),1.02-(.98+.05*(i%3))*t],np.c_[.008*np.sin(t*9+i),t*0,.004*np.cos(t*7+i)],w*(1.1-.35*t),WOOD,7 if d>1 else 4)
        if d>1:
            for v in(.11,.905): k.ball(c,v,0,0,.012,.034,SW(8),6)
    for v in(.11,.905): t=np.linspace(0,1,n+3);k.tube(np.c_[t,np.full(n+3,v)],np.c_[t*0,.01*np.sin(t*6.283),t*0+.022],.02,WOOD,7 if d>1 else 4)
def scaffold(k,d,sd):
    """timber staging, only while the temple is being built (mode 4)"""
    if not d:return
    k.mode=4;r=RG(sd);z=.42;n=4
    for u,o in((0.,.0),(.5,.0)): k.tube([(u,1.05),(u,-.05)],[(o+r.normal(0,.01),0,z+r.normal(0,.015)),(o+r.normal(0,.01),0,z+r.normal(0,.015))],.024,WOOD,5)
    for v in(.98,.48):
        for q in(z,.12): k.tube([(-.04,v),(1.04,v)],[(0,.02,q),(0,.02+r.normal(0,.01),q)],.018,WOOD,5)
        for u in(0.,.5): k.tube([(u,v)]*2,[(0,0,-.02),(0,0,z+.07)],.018,WOOD,5)
        for j in range(3): k.block(0,v,1,v,.13+j*.1,.13+j*.1+.085,WOOD,(-.02*r.random(),.02*r.random(),.035,.055),.004)
        if d>1:
            for u in(0.,.5): k.ball(u,v,0,.02,z,.036,SW(8),6)
    a=(0.,.5) if sd%2 else (.5,0.);k.tube([(a[0],.98),(a[1],.48)],[(0,0,z+.03)]*2,.016,WOOD,5);k.tube([(.5+a[1],.48),(.5+a[0],-.02)],[(0,0,z+.03)]*2,.016,WOOD,5);k.mode=0
def build_cell(kind,row,i,d,info):
    """parts for one cell; i = place around the tower"""
    k=Kit();sd=row*17+i
    if kind in(0,1,2,4,5):
        pilaster(k,d,sd)
        if info['tower']:
            scaffold(k,d,sd);wall(k,d,sd,10 if kind!=5 else 8);cornice(k,d,0.,kind in(4,5),.8)
            if kind in(1,2):
                corbels(k,d)
                if d: [k.window(cx,38.,2.35,15.,d) for cx in(21.,31.,41.)]
                if d and i%2==0: k.mode=1;k.horn(0,.35,0,.06,(0,.1,1),.42,.07,BONE,(0,.9,0));k.mode=0
            if kind==4 and d: k.window(31.4,36.4,2.6,16.,d); swag(k,.0,1.,.93,.09,.10,d) if i%2 else None
            if kind==0 and info['big'] and i%2==0: banner(k,d)
            if kind==5: k.course(1.,[(-.02,.13),(.07,.13),(.09,.10),(.13,.10),(.16,.0)],QUOIN,n=8)
    if kind==3: gallery(k,d,i)
    if kind==8: fence(k,d)
    if kind==6:
        roof(k,d,sd,info['eave'],info['main'])
        if info['dorm'] and i%2==0: dormer(k,d)
    return k

def pier(k,u,d,seed,v0,v1,n=4,w=.10,z=.085):
    r=RG(seed)
    for i in range(n):
        a=v0+(v1-v0)*i/n;b=v0+(v1-v0)*(i+1)/n;q=w*(1.15 if i%2 else .92);k.block(u,a,u,b,-.03,z*(1+.25*r.random()),(0,.055,(i+.5)/4*.9+.05,.045),(-q,q,.006,-.006),.016 if d else 0,.95+.1*r.random())
def finial(k,u,v,d,h=1.):
    """what stands on a wall: stone ball, gold ball and garland, or a claw"""
    k.block(u,v,u,v,-.05,.34*h,QUOIN,(-.36*h,.36*h,-.36*h,.36*h),.04);k.block(u,v,u,v,.30*h,.42*h,QUOIN,(-.46*h,.46*h,-.46*h,.46*h),.04)
    t=np.linspace(-1.35,np.pi/2,8 if d>1 else 5);a=np.linspace(0,2*np.pi,14 if d>1 else 8,endpoint=False)
    def bl(R,z0,tex): k.grid([[(u,v)]*len(a)]*len(t),[[(R*np.cos(x)*np.cos(y),R*np.cos(x)*np.sin(y),z0+R*np.sin(x)) for y in a] for x in t],tex,True,flip=-1)
    k.mode=2;bl(.36*h,.72*h,QUOIN);k.mode=3;bl(.38*h,.74*h,METAL)
    k.tube([(u,v)]*13,[(.44*h*np.cos(x),.44*h*np.sin(x),.45*h) for x in np.linspace(0,2*np.pi,13)],.07*h,LEAF,5)
    if d>1:
        for x in np.arange(0,6.28,.55): k.tube([(u,v)]*3,[(.47*h*np.cos(x),.47*h*np.sin(x),q*h) for q in(.44,.5,.55)],[.03*h,.06*h,.02*h],FLOWER,5)
    k.mode=1;k.horn(u,v,0,.3*h,(0,.15,1),.95*h,.17*h,BONE,(0,.4,0));k.mode=0
def base_cell(c,d):
    """root walls, pen walls and gate posts"""
    k=Kit();part,i=c['part'];sd=part*40+i;r=RG(sd);uv=np.concatenate(c['uv'])
    if part==2: # round post around the axis of the thin original one
        if i%5!=1:return k
        n=(20,10,6)[2-d];z=-.5;P=[(1.,0,2.7),(1.,.7,2.7),(1.,.8,2.45),(1.,1.5,2.4),(1.,1.75,2.0),(1.,2.0,1.95)]
        for q in np.linspace(.84,.16,4): P+=[(q+.008,0,1.86-.25*(1-q)),(q+.004,0,1.80-.25*(1-q)),(q-.004,0,1.80-.25*(1-q)),(q-.008,0,1.86-.25*(1-q))] if d>1 else [(q,0,1.9-.25*(1-q))]
        P+=[(0,-1.5,1.7),(0,-1.3,2.0),(0,-1.1,1.75),(0,-.6,2.1),(0,-.1,2.7),(0,.35,2.75),(0,.45,2.4),(0,.6,1.0)];k.lathe(.5,P[:6],QUOIN,z,n);t=np.linspace(0,2*np.pi,n+1);Q=P[5:-8];h=np.array([q[0]-q[1]/18 for q in Q]);k.grid([[(.5,q[0])]*(n+1) for q in Q],[[(q[2]*np.cos(x),q[1],z+q[2]*np.sin(x)) for x in t] for q in Q],WALLS,uv=np.array([[(.5+.33*np.cos(x/2),.12+.76*y) for x in t] for y in h]).reshape(-1,2));k.lathe(.5,P[-9:],QUOIN,z,n)
        k.lathe(.5,[(.52,-.5,1.8),(.52,-.4,2.05),(.52,.1,2.05),(.52,.2,1.8)],QUOIN,z,n)
        for m,t,R in((2,QUOIN,1.45),(3,METAL,1.5)):
            k.mode=m;x=np.linspace(-1.3,np.pi/2,9 if d>1 else 5);k.lathe(.5,[(0,1.9+R*np.sin(a),R*np.cos(a)+1e-3) for a in x],t,z,n)
        k.mode=1
        for a in np.arange(4)*np.pi/2+.4: k.horn(.5,0,.2,z,(np.cos(a)*.75,1,np.sin(a)*.75),5.5,.62,BONE,(-np.cos(a)*.55,.1,-np.sin(a)*.55),9,8)
        k.mode=3
        for h in((.45,.0) if d>1 else(.45,)):
            t=np.linspace(0,12.6,40 if d>1 else 14);k.tube(np.c_[np.full(len(t),.5),.8-.6*t/12.6],np.c_[1.95*np.cos(t+h*7),t*0,z+1.95*np.sin(t+h*7)],.2,LEAF,5)
        k.mode=0;return k
    if part==5:
        u0,u1=uv[:,0].min(),uv[:,0].max();v0,v1=uv[:,1].min(),uv[:,1].max()
        if u1-u0<.3:return k
        if c['up']>.6: # coping slabs, laid across the wall
            n=6 if d>1 else 4;e=np.linspace(u0,u1,n+1)
            for j in range(n): k.block(e[j],v0,e[j+1],v1,-.05,.055+.018*r.random(),QUOIN,(.007,-.007,-.055,.055),.014 if d else 0,.93+.1*r.random())
            if len(c['t'])>2 or i<30: k.block((u0+u1)/2,(v0+v1)/2,(u0+u1)/2,(v0+v1)/2,.03,.11,QUOIN,(-.1,.1,-.1,.1),.012)
            k.mode=1;k.horn((u0+u1)/2,(v0+v1)/2,0,.05,(0,0,1),.55,.085,BONE,(.3,0,0));k.mode=0
        elif c['up']>-.4 and v1-v0>.6:
            for u in(u0+.02,(u0+u1)/2,u1-.02): pier(k,u,d,sd+int(u*9),v0+.02,v1-.01,4,.07 if d else .08,.07)
            n=5 if d>1 else 3;e=np.linspace(u0,u1,n+1)
            for j in range(n): k.block(e[j],v1-.01,e[j+1],v1-.01,-.03,.075+.015*r.random(),QUOIN,(.006,-.006,-.05,.09),.014 if d else 0)
            if d>1:
                for _ in range(12): u,v=r.uniform(u0+.08,u1-.08),r.uniform(v0+.15,v1-.15);a,b=r.uniform(.03,.06),r.uniform(.02,.035);k.block(u,v,u,v,-.01,r.uniform(.02,.035),(0,u,v,.03),(-a,a,-b,b),.01)
        return k
    seg,f=(divmod(i,5) if i<25 else (5,i-25)) # root wall: faces side, top, side, two underneath
    if f==1:
        n=(7,4,2)[2-d];sc=1.
        for j in range(n): k.block(0,j/n,1,(j+1)/n,-.12,.17+.06*r.random(),QUOIN,(-.17,.17,.025,-.025),.05 if d else 0,.93+.1*r.random())
        if seg in(0,2,4): finial(k,.5,.02,d,(1.25,1.,.85)[seg//2])
        if seg>=2: k.mode=1;k.horn(.5,.5,0,.1,(0,.2,1),.75,.13,BONE,(0,.5,0));k.mode=0
    elif f in(0,2):
        bot=0. if f==0 else 1.;sg=1 if f==0 else -1;n=(4,3,2)[2-d];m=4
        for j in range(n): g=(-.10,.12) if f==0 else (-.12,.10);k.block(bot,j/n,bot,(j+1)/n,-.03,.075+.02*r.random(),QUOIN,(*g,.007,-.007),.016 if d else 0,.93+.1*r.random())
        for j in range(m): # stepped buttress at every joint
            q=.115*(1.12 if j%2 else .93);h=(m-j)/m;a,b=(j/m,(j+1)/m) if f==0 else (1-(j+1)/m,1-j/m);k.block(a,1.,b,1.,-.03,.06+.085*h,(0,.055,(j+.5)/4*.9+.05,.045),(.006,-.006,-q,q),.018 if d else 0,.95+.1*r.random())
        if d>1:
            for _ in range(9): u,v=r.uniform(.2,.85) if f==0 else r.uniform(.15,.8),r.uniform(.1,.85);a,b=r.uniform(.022,.04),r.uniform(.045,.085);k.block(u,v,u,v,-.01,r.uniform(.022,.04),(0,u,v,.03),(-a,a,-b,b),.012)
    return k
def archstones(c,d):
    """dressed stones around the mouth of the entrance: tied to the outer edge of the opening"""
    E={}
    for n,t in enumerate(c['t']):
        for a in range(3): e=(t[a],t[(a+1)%3]);E.setdefault(tuple(sorted(e)),[]).append((n,a,(a+1)%3))
    out=[];r=RG(5);W=[];T=[];O=[];N=[];UVs=[];F=[];nv=0;rim=[]
    for v in E.values():
        if len(v)==1:
            n,a,b=v[0];u=c['uv'][n]
            if u[a][0]<.035 and u[b][0]<.035: rim.append((n,a,b,np.linalg.norm(c['X'][n][a]-c['X'][n][b])))
    for n,a,b,L in rim:
        m=max(1,int(round(L/(.75 if d>1 else 1.3))))
        for j in range(m):
            s0,s1=(j+.015)/m,(j+.985)/m;h=.075 if j%2 else .10;z=.05+.02*(j%2);C=[(s,x,y) for s in(s0,s1) for x in(-.035,h) for y in(-.05,z)]
            for q,nn in(((0,1,3,2),(0,-1,0)),((4,5,7,6),(0,1,0)),((0,1,5,4),(-1,0,0)),((2,3,7,6),(1,0,0)),((1,3,7,5),(0,0,1)),((0,2,6,4),(0,0,-1))):
                for w in q:
                    s,x,y=C[w];g=np.zeros(3);g[a]=1-s;g[b]=s;W.append(g);T.append(n);O.append((x,0,y,.95 if y>0 else .6));N.append(nn);UVs.append((.055+.04*(s-s0)*m-.02,.1+.8*((j*.37)%1)+x*.3))
                F+=[(nv,nv+1,nv+2),(nv,nv+2,nv+3)];nv+=4
    if not F:return None
    return np.array(T),np.array(W),0,np.array(UVs),np.array(O),np.array(N,float),np.array(F)
