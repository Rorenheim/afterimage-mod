"""new parts of the sage that the 2001 mesh lacks: feet with five toes, lips, teeth, tongue. Coarse cages, one bone mix per point;
advbase subdivides them with the rest. parts(bw) -> [(name, V, F, W)], toes [(root, tip, dir, up, half width)]"""
import numpy as np
nrm=lambda a:a/np.linalg.norm(a)
def vol(v,f): return np.einsum('ij,ij->',v[f[:,0]],np.cross(v[f[:,1]],v[f[:,2]]))
def quad(a,b,c,d): return [(a,b,c),(a,c,d)]
def foot(bw,leg,ank,ts,nb):
    o=bw[ank];f=nrm(bw[ts[1]]-o);m=bw[ts[0]]-bw[ts[2]];m=nrm(m-f*(m@f));u=np.cross(m,f)
    if u[1]>0: u=-u                                                      # instep looks forward
    R=np.stack([f,m,u]);P=[];W=[];F=[]
    def pt(p,*bn):
        P.append(o+np.array(p,float)@R);w=np.zeros(nb)
        for b,x in bn: w[b]+=x
        W.append(w);return len(P)-1
    th=np.radians(np.r_[np.linspace(9,171,11),np.linspace(189,351,11)]);rings=[]
    for c,w,p,ht,hb,l in(((-10.8,.9,6.9),2.5,(.55,.83),2.5,2.5,1),((-7.2,.9,4.3),2.5,(.55,.83),2.6,2.6,1),((-4.3,.9,2.0),2.8,(.62,.78),2.9,3.5,.4),((-2.2,.8,.2),3.2,(.50,.87),3.6,6.0,0),((.7,.7,.6),3.5,(.12,.99),3.6,5.1,0),((4.,.6,1.0),4.3,(0,1),3.45,3.3,0),((7.5,.4,1.2),5.0,(0,1),3.1,2.6,0)):
        r=[]
        for t in th: h=np.sin(t)*(ht if np.sin(t)>0 else hb);k=np.cos(t)*w;h*=1-.16*(k<0)*(h>0)*abs(np.cos(t))*(c[0]>2);r.append(pt((c[0]+p[0]*h,c[1]+k,c[2]+p[1]*h),(leg,l),(ank,1-l)))
        rings.append(r)
    b=[5.7,2.55,.62,-1.22,-3.02,-4.95];wf=[11.4,12.5,12.3,11.8,11.0,10.0];tm=[3.9,3.35,3.1,2.8,2.4];bm=[-1.2,-.95,-.9,-.85,-.8]
    top=[];bot=[]
    for j in range(6):
        a_=[k for k in(j-1,j) if 0<=k<5];ut=np.mean([tm[k] for k in a_]);ub=np.mean([bm[k] for k in a_]);e=j in(0,5)
        top.append(pt((wf[j],b[j],ut-(1.3 if e else .75)),(ank,1)));bot.append(pt((wf[j],b[j],ub+(.9 if e else .75)),(ank,1)))
        if j<5: x=(wf[j]+wf[j+1])/2-.3;y=(b[j]+b[j+1])/2;top.append(pt((x,y,tm[j]),(ank,1)));bot.append(pt((x,y,bm[j]),(ank,1)))
    rings.append(top+bot[::-1])
    for r,s in zip(rings,rings[1:]):
        for k in range(22): F+=quad(r[k],r[(k+1)%22],s[(k+1)%22],s[k])
    c=pt((-12.6,.9,8.1),(leg,1));F+=[(rings[0][(k+1)%22],rings[0][k],c) for k in range(22)]
    toes=[];tips=[18.6,18.0,16.9,15.6,14.2];hw=[1.62,1.0,.95,.92,1.0];hh=[1.62,1.12,1.06,1.0,1.02];cu=[1.35,1.2,1.1,1.0,.85];sp=[.35,.12,0,-.14,-.42]
    for k in range(5):
        bn=ts[0] if k==0 else ts[1] if k<3 else ts[2];y0=(b[k]+b[k+1])/2;x0=(wf[k]+wf[k+1])/2;L=tips[k]-x0;r=[top[2*k],top[2*k+1],top[2*k+2],bot[2*k+2],bot[2*k+1],bot[2*k]]
        for g,sw,sh,du in((.24,.90,.92,.18),(.50,1.0,1.0,.30),(.78,1.08,1.02,-.05),(.955,.80,.72,-.22)):
            c=np.array((x0+L*g,y0+sp[k]*g,cu[k]+du*hh[k]));w,h=hw[k]*sw,hh[k]*sh
            s=[pt(c+(0,dy*w,dz*h),(bn,1 if g>.3 else .6),(ank,0 if g>.3 else .4)) for dy,dz in((.86,.52),(0,1.02),(-.86,.52),(-.86,-.52),(0,-1.0),(.86,-.52))]
            for i in range(6): F+=quad(r[i],r[(i+1)%6],s[(i+1)%6],s[i])
            r=s
        c=pt((tips[k],y0+sp[k],cu[k]-.26*hh[k]),(bn,1));F+=[(r[i],r[(i+1)%6],c) for i in range(6)]
        a=o+np.array((x0,y0,cu[k]))@R;t=o+np.array((tips[k],y0+sp[k],cu[k]-.1))@R;toes.append((a,t,nrm(t-a),u,hw[k]))
    V=np.array(P);F=np.array(F);F=F if vol(V-V.mean(0),F)<0 else F[:,::-1];return V,F,np.array(W),toes,(o,R)
def path(pts,bones,n,nb):
    """smooth line through points; every point of it mixes the bones of its two neighbours"""
    from scipy.interpolate import PchipInterpolator as I
    p=np.array(pts,float);t=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))];u=np.linspace(0,t[-1],n);w=np.zeros((n,nb))
    for i,b in enumerate(bones): w[:,b]+=np.interp(u,t,np.eye(len(t))[i])
    return I(t,p)(u),w,u/t[-1]
def tube(c,ry,rz,w,m=8):
    """closed tube; cross-section across the line's own direction, seen in the y/z sense for lips"""
    T=np.gradient(c,axis=0);T/=np.linalg.norm(T,axis=1,keepdims=True);up=np.array((0,0,1.));N=np.cross(T,up);N/=np.linalg.norm(N,axis=1,keepdims=True);B=np.cross(N,T);g=np.arange(m)*2*np.pi/m;n=len(c)
    V=(c[:,None]+N[:,None]*(np.cos(g)[None,:,None]*np.asarray(ry)[:,None,None])+B[:,None]*(np.sin(g)[None,:,None]*np.asarray(rz)[:,None,None])).reshape(-1,3);F=[]
    for i in range(n-1):
        for k in range(m): F+=quad(i*m+k,i*m+(k+1)%m,(i+1)*m+(k+1)%m,(i+1)*m+k)
    V=np.r_[V,c[:1],c[-1:]];e=n*m;F+=[((k+1)%m,k,e) for k in range(m)]+[((n-1)*m+k,(n-1)*m+(k+1)%m,e+1) for k in range(m)];F=np.array(F)
    return V,F if vol(V-V.mean(0),F)<0 else F[:,::-1],np.r_[np.repeat(w,m,0),w[:1],w[-1:]]
def box(c,x,y,z,sx,sy,sz,w):
    """tooth: a box, narrower at the root"""
    s=np.array([(a,b,d) for a in(-1,1) for b in(-1,1) for d in(-1,1)],float);V=c+s[:,:1]*sx*x*np.where(s[:,2:]>0,.80,1.)+s[:,1:2]*sy*y+s[:,2:]*sz*z
    F=[]
    for a in((0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)): F+=quad(*a)
    F=np.array(F);F=F if vol(V-c,F)<0 else F[:,::-1];return V,F,np.tile(w,(8,1))
def parts(bw):
    nb=len(bw);O=[];toes=[];fr=[]
    for a in((87,88,(89,90,91)),(92,93,(94,95,96))): V,F,W,t,f=foot(bw,*a,nb);O.append(('foot',V,F,W));toes+=t;fr.append(f)
    X=-.15;one=lambda *b:sum(np.eye(nb)[i] for i in b)/len(b)
    # lips: along the points that the game itself moves when he talks
    c,w,u=path([(-6.3,-12.9,20.75),(-3.9,-15.4,20.95),(-1.6,-17.2,21.12),(X,-17.95,20.92),(1.3,-17.2,21.12),(3.6,-15.4,20.95),(6.0,-12.9,20.75)],(26,32,32,28,31,31,27),17,nb);k=np.sin(np.pi*np.clip(u,.02,.98))**.55;c[:,2]+=.10*np.exp(-((c[:,0]-X)/.35)**2)*-1
    O.append(('lip',*tube(c,.70*k,.74*k,w,10)))
    c,w,u=path([(-6.3,-12.9,20.35),(-3.6,-16.35,20.2),(-1.5,-17.25,19.72),(X,-17.5,19.55),(1.2,-17.25,19.72),(3.3,-16.35,20.2),(6.0,-12.9,20.35)],(26,33,23,24,22,30,27),17,nb);k=np.sin(np.pi*np.clip(u,.02,.98))**.55
    O.append(('lip',*tube(c,.92*k,.92*k,w,10)))
    # teeth on two arches, tongue between them
    def arch(n,r,y0,dy,z,sz,wd,wt):
        for i in range(n):
            a=(i-(n-1)/2)*wd/r;c=np.array((X+r*np.sin(a),y0+dy*(1-np.cos(a)),z+.03*(i%2)));x=np.array((np.cos(a),np.sin(a)*dy/r,0));x/=np.linalg.norm(x);O.append(('teeth',*box(c,x,np.array((-x[1],x[0],0)),np.array((0,0,1.)),wd*.47*(1.12 if abs(i-(n-1)/2)<1 else .92),.30,sz,wt)))
    arch(8,3.7,-16.3,5.4,20.95,.80,1.08,one(8))
    n=7;c=np.stack([np.full(n,X),np.linspace(-15.5,-9.8,n),20.58+.22*np.linspace(0,1,n)],1);g=np.linspace(0,1,n)[:,None];g=np.clip((c[:,1:2]+11.9)/-5.7,0,1);w=one(22,23,24)*g+one(8)*(1-g);r=np.sin(np.pi*np.linspace(.12,.80,n))**.5
    O.append(('tongue',*tube(c,2.1*r,.50*r,w,10)))
    return O,toes,fr
