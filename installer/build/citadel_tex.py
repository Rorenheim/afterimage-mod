"""temple surfaces: the original atlas' own layout (measured in its 64-pixel cells) and colours, drawn new from CC0 photo scans (Poly Haven).
build() -> relief in metres [civil, evil] x 9, colours [evil, neutral, good] x 9 x RGBA (alpha: fence cut-out)"""
import os,glob,numpy as np
from PIL import Image
from scipy import ndimage as nd
from cfg import SRC,pmap
S=1024;PX=S/64
sg=lambda h:np.array([int(h[i:i+2],16)/255 for i in(0,2,4)])
x,y=np.meshgrid((np.arange(S)+.5)/PX,(np.arange(S)+.5)/PX)            # original pixels, y down
def sm(a,b,v): t=np.clip((v-a)/(b-a),0,1);return t*t*(3-2*t)
def mix(m,a,b): return a+(b-a)*np.clip(m,0,1)[...,None]
import functools
@functools.lru_cache(None)
def noi(f,seed,oc=4):
    r=np.random.default_rng(seed);o=np.zeros((S,S));t=0
    for k in range(oc):
        n=int(f*2**k);g=np.pad(r.random((n,n)),1,mode='wrap');c=(np.arange(S)+.5)/S*n+.5;o+=nd.map_coordinates(g,np.meshgrid(c,c,indexing='ij'),order=1)*.5**k;t+=.5**k
    return o/t
def load(n):
    f=lambda t:np.asarray(Image.open(glob.glob(f'{SRC}/{n}_{t}_2k.*')[0]))
    d=f('diff')[...,:3].astype(np.float32)/255;h=f('disp').astype(np.float32);h=h if h.ndim==2 else h[...,0];h=np.asarray(Image.fromarray(h).resize(d.shape[1::-1]));lo,hi=np.percentile(h,[1,99]);h=np.clip((h-lo)/(hi-lo),0,1)
    lo=np.stack([nd.zoom(nd.gaussian_filter(d[::8,::8,k],17,mode='wrap'),8,order=1) for k in range(3)],-1);return d/np.maximum(lo,.02),h-nd.zoom(nd.gaussian_filter(h[::8,::8],25,mode='wrap'),8,order=1)
def take(p,rx,ry,ox=0,oy=0,wx=0,wy=0):
    """photo repeated rx, ry times over the cell"""
    n=p[1].shape[0];c=[((y/64*ry+oy+wy)*n)%n,((x/64*rx+ox+wx)*n)%n];g=[nd.zoom(q,1,order=0) for q in ()];b=max(rx,ry)*n/S/2.5
    hb=nd.gaussian_filter(p[1],b,mode='wrap') if b>.4 else p[1];return np.stack([nd.map_coordinates(nd.gaussian_filter(p[0][...,k],b,mode='wrap') if b>.4 else p[0][...,k],c,order=1,mode='wrap') for k in range(3)],-1),nd.map_coordinates(hb,c,order=1,mode='wrap')
def block(d,seed,soft=.55): return sm(0,soft,d)           # rounded block edge from the distance to its joint
def tint(ph,mean,con,sat=.6):
    g=ph.mean(-1,keepdims=True);q=g+(ph-g)*sat;q=q/q.mean((0,1));return np.clip(mean*np.clip(q,.05,3)**con,0,1)
WALL=dict(e='4a0d07',n='c6ab82',g='efecda');QUO=dict(e='9a450e',n='d6bc9a',g='f3f4ea');JO=dict(e='140402',n='5a4c3a',g='a2aba6');COL=dict(e='b01508',n='c9674c',g='ecc3a4');CAP=dict(e='d9b070',n='eee3d2',g='fbf8f0');DEEP=dict(e='060101',n='14100a',g='28302e')
SPOT=dict(e=['7a1a08','8a4a10','3a0503','66200a'],n=['b5a679','c2a068','b98c74','a88f6e'],g=['eef0cf','f6eed0','f0e2d6','e2ede2'])
ROOF=dict(e=['3c150d','440f08','43230b','331618'],n=['82706f','7b6876','8a7a66','7f5d56','70605f'],g=['a8979b','a08fa2','aea289','a5857d','978888'])
ROWS=[4.6,12.3,20.3,27.2,31.8,40.4,47.6,52.4,60.2]
PH={}
def part(kis):
    P=PH;H=np.zeros((2,10,S,S),np.float32);C=np.zeros((3,10,S,S,4),np.float32);C[...,3]=0
    n1,n2,n3=noi(4,1),noi(12,2),noi(48,3,3);cq=take(P['worn_rock_natural_01'],1.6,1.6);cr=take(P['rock_face_03'],2.2,2.2,.3,.1);wig=(noi(9,5)-.5)*.5
    for ki in kis:
        if ki==9:                        # swatches for the modelled parts
            G=np.clip(cr[0].mean(-1),.3,1.7)**.6*(.9+.2*n3);cell=np.floor(y/16).astype(int)*4+np.floor(x/16).astype(int)
            SWC=dict(e=['a01208','c9a060','3a3230','2c1a10','4a0808','4a2a18','ff7a18','7a1008','6a5436','1a0c08','cdbb95'],n=['c9674c','e6d8c0','8c6a38','4f7030','8a2f38','6e4a2a','2a3038','c86a7a','a08a5c','14100a','cbb998'],g=['ecc8ac','fbf8f0','e2b23c','5f9038','3f6fb0','a07a4c','8fc4e0','f4a0b8','c8b070','28302e','f6f2e6'])
            for ci,p in enumerate('eng'):
                P9=np.array([sg(c) for c in SWC[p]+(ROOF[p]+ROOF[p][:1])[:5]]);C[ci,9,...,:3]=np.clip(P9[cell]*G[...,None],0,1);C[ci,9,...,3]=(cell==6)*dict(e=1.,n=.0,g=.0)[p]
                gold=(cell==4)&((x%16<2.2)|(x%16>13.8)|(y%16<2.2)|(np.abs(np.hypot(x%16-8,y%16-8)-3.2)<.8));C[ci,9,...,:3]=np.where(gold[...,None],sg(SWC[p][2])*G[...,None],C[ci,9,...,:3])
            continue
        r=np.random.default_rng(20+ki);ox,oy=r.random(2)
        for ev in(0,1):
            # rubble wall
            ph,wh=take(P['rock_wall_10' if ev else 'yellow_stone_wall'],1.5 if ev else 2.,2,ox,oy);h=wh*(.16 if ev else .11);joint=sm(-.08,-.26,wh)
            q=np.zeros((S,S));qd=np.full((S,S),9.);qid=np.zeros((S,S),int);sh=np.zeros((S,S))         # q: chiselled block, qd distance to its joint
            def blocks(m,d,i): 
                nonlocal q,qd,qid
                qd=np.where(m,d,qd);qid=np.where(m,i,qid);q=np.where(m,1.,q)
            X=x+wig;Y=y+wig[::-1]*.7
            if ki in(0,1,2,4,5,7):       # corner stones at both sides, joints every 16 pixels at 7,23,39,55; every second a little longer
                k=np.floor((Y+9)/16).astype(int)%4;f=(Y+9)%16;long_=(k%2)*1.1
                for left in(1,0):
                    e=(7.4+long_-X) if left else (X-(56.4-long_));blocks(e>0,np.minimum(e,np.minimum(f,16-f)),k+4*(1-left) if 0 else k)
                    sh=np.maximum(sh,sm(1.6,0,-e)*(e<=0)*(1 if left else .45))
            bt=4.2 if ki in(2,3,4,5,6,7) else 0;bb=60.8 if ki in(5,6) else 57.2 if ki==3 else 99
            if bt: f=(X+1)%16;d=np.minimum(np.minimum(f,16-f),bt-Y);blocks(Y<bt,d,9+np.floor((X+1)/16).astype(int)%4);sh=np.maximum(sh,sm(3.4 if ev else 2.2,0,Y-bt)*(Y>=bt))
            if bb<64: f=(X+1)%16;d=np.minimum(np.minimum(f,16-f),Y-bb);blocks(Y>bb,d,15+np.floor((X+1)/16).astype(int)%4)
            tone=r.random(64)[qid%64];edge=block(qd,0,.9 if ev else .7)
            slope=((X*.6+Y)*.9+qid*2.1);chis=nd.gaussian_filter(np.abs(((slope+n2*9)*.42)%1-.5),1.5)*2       # slanting chisel strokes, as in the original
            hq=edge*((.22 if ev else .15)+.05*tone)+edge*(cq[1]*.10+(chis-.5)*(.022 if ev else .018)+(n2-.5)*(.12 if ev else .04));h=np.where(q>0,hq,h-.02)
            deep=np.zeros((S,S));tr=np.zeros((S,S));cm=np.zeros((S,S));cap=np.zeros((S,S));lit=np.ones((S,S));rows=None;a=np.zeros((S,S))
            W=[(cx,38.,2.35,15.) for cx in(21.,31.,41.)] if ki in(1,2) else [(31.4,36.4,2.3,16.)] if ki==4 else []
            for cx,sy,w,hh in W:         # pointed windows with a dressed stone frame
                U=x-cx;V=sy-y;sp=hh-w*1.75;k=V-sp;dd=np.where(k<0,np.minimum(w-np.abs(U),V),2*w-np.hypot(np.abs(U)+w,np.maximum(k,0)));fr=sm(-1.35,-1.1,dd)*sm(.12,-.05,dd)*(V>-.2);h=np.where(fr>.02,np.maximum(h,.07*fr+.03*cq[1]+(.02 if not ev else .05)),h);kk=sm(0,.5,dd);h=h*(1-kk)-.14*kk;deep=np.maximum(deep,sm(-.05,.7,dd));tr=np.maximum(tr,fr);joint=joint*(1-fr)
                sl=sm(w+2.,w+1.7,np.abs(U))*sm(-.1,.15,-V)*sm(1.7,1.4,-V);h=np.where(sl>.02,np.maximum(h,sl*.13),h);tr=np.maximum(tr,sl);sh=np.maximum(sh,.7*sm(3,0,-V-1.6)*(-V>1.6)*(np.abs(U)<w+1.8))
            if ki==3:                    # plain lit wall behind the real columns
                q=q*(y>57.2);qk=sm(1.5,5.,y)*sm(61.5,58.5,y);lit=np.where(y<57.3,.30+.70*sm(8,40,y),1.);h=h*.4-1.62*qk
                for c0 in(16.,48.):
                    dw=np.minimum(3.2-np.abs(x-c0),np.minimum(y-24,57.5-y));lit=lit*(1-.75*sm(-.1,.5,dw));fr=sm(-1.3,-1.,dw)*sm(.2,0,dw);tr=np.maximum(tr,fr)
            if 0:                        # gallery: round arches, slim columns with white capitals, a lit wall behind
                U=np.minimum(np.minimum(np.abs(x),np.abs(x-32)),np.abs(x-64));V=57.2-y;w=12.6;sp=32.6;dd=np.where(V>sp,w-np.hypot(U,V-sp),np.minimum(w-U,V));k=sm(0,.6,dd);inn=(dd>0)&(y<57.3)
                fr=sm(-2.3,-2.,dd)*sm(.1,-.15,dd)*(V>sp-.2);ang=np.arctan2(V-sp,U);vs=np.minimum((ang*6.4)%1,1-(ang*6.4)%1);h=np.where(fr>.02,.06*fr*sm(0,.12,vs)+.05*cq[1]+.02,h);tr=np.maximum(tr,fr);joint=joint*(1-fr)
                h=np.where(q>0,h,h*(1-k)-1.05*k+k*wh*.05);lit=np.where(q>0,1,1-k*(1-np.clip(sm(14,32,y)*sm(13.4,3.5,U)*(1.05 if not ev else 1.0)*(1-.30*sm(42,57,y))+(.10 if not ev else 0),0,1)))
                dw=np.minimum(1.5-np.abs(x-32),np.minimum(y-18.6,28.4-y));dk=sm(-.1,.4,dw)*k;lit=lit*(1-.9*dk);h=h-.0*dk     # small window in the back wall
                for c0 in(15.8,47.8):
                    cu=np.abs(x-c0);rr=2.35+.18*np.cos((y-43)/15*1.3);base=sm(55.2,56.2,y)*.8+sm(53.9,54.3,y)*sm(55.2,54.8,y)*.45;cp=(y>25.2)&(y<29);wd=rr+base+np.where(cp,.35+.75*sm(28.8,26.,y),0);on=(cu<wd)&(y>25.2)&(y<57.4);pr=np.sqrt(np.clip(1-(cu/wd)**2,0,1))*wd*.075
                    if 1: pr=np.where(cp,np.minimum(pr*1.6,.23),pr)
                    h=np.where(on,pr-.06+.01*cq[1],h);cm=np.where(on,1,cm);cap=np.where(on&(cp|(y>55.2)),1,cap);lit=np.where(on,(.62+.38*sm(1,.3,cu/wd))*np.where(cp,1,.8+.2*sm(29,33,y)),lit);tr=tr*(1-on);q=q*(1-on);joint=joint*(1-on);deep=deep*(1-on)
            if ki==6:                    # tiles in the original's uneven rows
                rw=np.clip(np.searchsorted(ROWS,(y+(noi(7,8)-.5)*.35).ravel()).reshape(S,S)-1,0,7);top=np.array(ROWS)[rw];bot=np.array(ROWS)[rw+1];t=np.clip((y-top)/(bot-top),0,1);lab=np.zeros((S,S),int);dx=np.zeros((S,S));tilt=np.zeros((S,S));rr=np.random.default_rng(77)
                for i in range(8):
                    n=10;e=np.cumsum(rr.uniform(.7,1.35,n));e=e/e[-1]*64;o=rr.uniform(0,6);xx=(x-o)%64;j=np.searchsorted(e,xx.ravel()).reshape(S,S).clip(0,n-1);l=np.concatenate([[0],e])[j];m=rw==i;lab=np.where(m,i*n+j,lab);dx=np.where(m,np.minimum(xx-l,e[j]-xx),dx)
                rv=rr.random((90,4));lip=.80+.14*rv[lab,2];body=sm(0,.28,dx)*sm(lip+.05,lip,t);ht=(.05+.15*t+.05*(rv[lab,1]-.5)+.04*(rv[lab,3]-.5)*(dx/3))*body+cr[1]*.03*body;tl=q==0;h=np.where(tl,ht,h);joint=np.where(tl,1-body,joint);rows=(lab,t,body,tl);sh=np.where(tl,.85*sm(.30,0,t),sh)
            if ki==7: k=sm(22,52,x);deep=np.maximum(deep,k);h=h*(1-k)
            if ki==8:                    # lashed poles
                hp=np.full((S,S),-1.);kn=np.zeros((S,S))
                for c0,wd in((.0,1.),(8.4,1.15),(17.5,1.),(28.,1.25),(37.6,1.05),(47.5,1.2),(55.,1.),(64.,1.)):
                    cu=np.abs(x-c0-.35*np.sin(y*.13+c0));o=(cu<wd)&(y>2.+(c0*7%3))&(y<63.2);hp=np.where(o,np.maximum(hp,np.sqrt(np.clip(1-(cu/wd)**2,0,1))),hp)
                    for y0 in(7.,58.):
                        d=(np.abs((x-c0)/2.15)**3+np.abs((y-y0)/2.6)**3)**(1/3);o=d<1;hp=np.where(o,1.15+.12*np.sin((x+y)*5.),hp);kn=np.where(o,1,kn)
                for y0 in(7.,58.):
                    cu=np.abs(y-y0-.4*np.sin(x*.0982*2));o=(cu<1.75)&(kn==0);hp=np.where(o,.4+np.sqrt(np.clip(1-(cu/1.75)**2,0,1)),hp)
                a=(hp>-.5)*1.;h=np.clip(hp,0,2)*.05;H[ev,8]=h
                bk=take(P['rock_face_03'],3,1.,.2,.2)[0]
                for ci,p in enumerate('eng'):
                    if (p=='e')!=bool(ev):continue
                    B=tint(bk,sg('8a6a42' if p!='e' else '6a4628'),1.1,.3)*(.45+.6*np.clip(hp,0,1.2))[...,None];B=mix(kn,B,sg('b29a66')*(.55+.5*np.clip(hp-.6,0,1))[...,None]);B=B*(.85+.3*n3[...,None]);C[ci,8,...,:3]=np.clip(nd.maximum_filter(B*a[...,None],(5,5,1))*(1-a[...,None])+B*a[...,None],0,1);C[ci,8,...,3]=a
                continue
            f=lambda s:nd.gaussian_filter(h,s*PX);ao=np.clip(1+(f(.12)-f(1.2))*3.2,.45,1.12)*np.clip(1+(h-f(.35))*3.5,.7,1.15)
            H[ev,ki]=h*sm(0,.5,y)*sm(64,63.5,y)*np.where(q>0,1,sm(0,.5,x)*sm(64,63.5,x)) if ki!=3 else h
            for ci,p in enumerate('eng'):
                if (p=='e')!=bool(ev):continue
                con=dict(e=1.5,n=.95,g=.32)[p];B=tint(ph,sg(WALL[p]),con,.8)
                for i,c in enumerate(SPOT[p]): B=mix(sm(.56,.70,noi(11,30+i,2))*(.55 if p!='e' else .7),B,sg(c)*np.clip(ph.mean(-1,keepdims=True),.2,1.6)**con)      # olive, ochre and rose stones between the tan ones
                B=mix(joint*dict(e=.75,n=.38,g=.22)[p],B,sg(JO[p]))
                Q=tint(cq[0],sg(QUO[p]),dict(e=1.6,n=1.1,g=.45)[p],.2)*(1+dict(e=.42,n=.15,g=.05)[p]*((tone-.5)+(chis-.5)*(.45 if p=='e' else 1.)+(n2-.5)*1.4))[...,None];Q=mix(sm(.42,.05,qd),Q,sg(JO[p]));B=np.where((q>0)[...,None],Q,B)
                if rows is not None:
                    lab,t,body,tl=rows;pal=np.array([sg(c) for c in ROOF[p]]);rv=np.random.default_rng(9).random((90,3));T=pal[(rv[:,0]*len(pal)).astype(int)][lab]*(.82+.36*rv[lab,1])[...,None]*np.clip(cr[0].mean(-1,keepdims=True),.3,1.8)**.75;T=T*(1-.35*sm(.35,0,t)+.12*sm(.6,.8,t))[...,None];T=mix(1-body,T,sg('1a1014' if p!='g' else '4a3f45')*(.4 if p=='e' else 1));B=np.where(tl[...,None],T,B)
                    if p=='e': B=np.where(tl[...,None],B*(.35+.65*sm(6,26,y))[...,None],B)
                B=mix(tr,B,tint(cq[0],sg(QUO[p]),.9,.5)*(.95 if p!='e' else .8));K=tint(cr[0],sg(COL[p]),.35 if p!='g' else .2,.3);B=mix(cm,B,K);B=mix(cap,B,sg(CAP[p])*(.9+.2*n3[...,None]))
                B=mix(sh*dict(e=.92,n=.55,g=.30)[p],B,sg(JO[p]))
                if p=='e' and ki in(0,1,2,4,5): B=np.where((q>0)[...,None],B,B*(.45+.55*sm(5,24,x))[...,None]*((.35+.65*sm(4,20,y)) if bt else np.ones((S,S)))[...,None])
                B=B*np.where(ki==3,mix(1-lit,np.ones((S,S,3)),sg(DEEP[p])*1.5),1.)
                B=B*(ao**dict(e=1.2,n=1,g=.6)[p])[...,None]*(.93+.14*n1[...,None]);B=mix(deep,B,sg(DEEP[p]));C[ci,ki,...,:3]=np.clip(B,0,1)
    return H[:,kis],C[:,kis]
def scans():
    if not PH:
        for n in('yellow_stone_wall','rock_wall_10','worn_rock_natural_01','rock_face_03'): PH[n]=load(n)
def build():
    o=pmap(part,[[k] for k in range(10)],5,1.5,scans);return np.concatenate([a[0] for a in o],1),np.concatenate([a[1] for a in o],1)
