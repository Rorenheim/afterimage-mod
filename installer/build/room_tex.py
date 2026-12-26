"""new textures for the temple's interior rooms, 1024 px, in the layout of the originals -> Data/HD/tex (keyed by content). arg: numbers to paint, or all"""
import sys,os,json,struct,numpy as np
import l3d,hdtex
from PIL import Image,ImageDraw,ImageFont
from scipy import ndimage as nd
from scipy.cluster.vq import kmeans2
from cfg import SRC,OUT,pmap;import citadel
ROOMS=citadel.rooms();S=1024
U=['credits_fa0fe8f5', 'savegame_fd71bebc', 'main_fca8b9ac', 'challenge_fb31caf7', 'main_fd3126fc', 'multidome_fa97d909', 'main_f79ccf2a', 'savegame_f762332e', 'optionsdome_2cf4c87', 'challenge_391aed0', 'creature_f6d6db9f', 'main_f5a02727', 'challenge_fb893c87', 'challenge_f87a51d7', 'creature_f8ebb949', 'main_fb6f1fc1', 'creature_fd686c7d', 'savegame_f68e3525', 'credits_3b67909', 'main_f5ee901c', 'challenge_fd6110e9', 'main_fa74081e', 'multidome_1f55c61', 'creature_fdeafd7b', 'optionsdome_fb6d0d18', 'challengedome_18ea68cf', 'creaturewater_2dce06fa', 'creature_fbad8678', 'credits_f7f5a84f', 'creature_f8f44f46', 'creature_f5697c2a', 'main_f5c80790', 'multi_fcfef5c2', 'options_f7bec4a9', 'creaturewater_3000d5bd', 'options_fbb77582', 'challenge_f5fcc7b8', 'mainfloor_1a3fe554', 'creature_f69f3d13', 'mainwater_c04ef58b', 'main_f6a8e424']
G=lambda a,s:nd.gaussian_filter(a,(s,s,0) if a.ndim==3 else s,mode='nearest')
def pick(c):
    a4=np.stack([(c>>s&15)*17 for s in(8,4,0,12)],-1).astype(np.uint8);a5=np.dstack([l3d.tex565(c).astype(np.uint8),np.full((256,256),255,np.uint8)]);a1=np.stack([(c>>10&31)*8,(c>>5&31)*8,(c&31)*8,(c>>15)*255],-1).astype(np.uint8);g=lambda x:np.abs(np.diff(x[...,:3].astype(int),axis=1)).mean();return min((a5,a4,a1),key=g)
def raw(i):
    """original exactly as the renderer decodes it"""
    r,k=U[i].split('_');b=ROOMS[r];sz,=struct.unpack_from('<I',b,8);o=sz
    while struct.unpack_from('<I',b,o)[0]!=int(k,16):o+=131076
    c=np.frombuffer(b,'<u2',65536,o+4).reshape(256,256).astype(int);im=pick(c)
    a4=np.stack([(c>>s&15)*17 for s in(8,4,0,12)],-1).astype(np.uint8);a5=np.dstack([hdtex.x5(c>>11),hdtex.x6(c>>5&63),hdtex.x5(c&31),np.full((256,256),255)]).astype(np.uint8)
    return a4 if (a4==im).all() else a5
def up(a,o=1): return np.clip(nd.zoom(a,(4,4)+(1,)*(a.ndim-2),order=o,mode='nearest',grid_mode=True),0,1)
def crisp(m,s=.8,w=.12): q=up(G(m.astype(float),s),3);return np.clip((q-.5)/w+.5,0,1)
def scan(n,rep=1.,off=0):
    """detail of a photo scan: brightness around 1, height around 0"""
    for d in('ph4','ph3','ph2'):
        for e in('.jpg','_1k.jpg'):
            f=f'{SRC}/{d}/{n}_diff{e}'
            if os.path.exists(f):
                g=lambda q:np.asarray(Image.open(q).convert('L').resize((int(S/rep),)*2,Image.LANCZOS),float)/255;D,H=g(f),g(f.replace('_diff','_disp'));t=int(np.ceil(rep));D=np.roll(np.tile(D,(t,t))[:S,:S],off,(0,1));H=np.roll(np.tile(H,(t,t))[:S,:S],off,(0,1));b=nd.gaussian_filter(D,40,mode='wrap');h=H-nd.gaussian_filter(H,60,mode='wrap');return D/np.maximum(b,.03),h/max(h.std(),1e-3)
    raise SystemExit('no scan '+n)
def light(h,k=1.): gy,gx=np.gradient(h);return np.clip(1+k*(-gx*.7-gy*.9)*-1,.35,1.75)      # lit from the upper left
def bevel(m,r): return np.clip(nd.distance_transform_edt(m>.5)/r,0,1)**.6
def tint(o,s): return up(G(o,s))
def fin(c,a=None): c=np.clip(c,0,1);return Image.fromarray((np.dstack([c,np.ones((S,S)) if a is None else a])*255+.5).astype(np.uint8))
def rnd(i): return np.random.default_rng(i)
def retrace(o,k=12,s=.7,fill=1.6,seed=1,mask=None,sharp=7):
    """redraw flat art: colour regions become clean shapes, filled with their own soft shading"""
    q=nd.median_filter(o,(3,3,1));X=q.reshape(-1,3)*[1,1.1,.9];w=np.ones(len(X),bool) if mask is None else mask.ravel();np.random.seed(seed);C,_=kmeans2(X[w],k,minit='++',seed=seed,iter=25);L=((X[:,None]-C[None])**2).sum(2).argmin(1).reshape(256,256);num=0;den=0
    for j in range(len(C)):
        m=(L==j)*1. if mask is None else ((L==j)&mask)*1.
        if m.sum()<6:continue
        W=up(G(m,s),3)**sharp;f=G(q*m[...,None],fill)/np.maximum(G(m,fill),1e-4)[...,None];num=num+W[...,None]*up(f);den=den+W
    return num/np.maximum(den,1e-9)[...,None]
def rects(rs,gap=5,r=9,jit=0,seed=0):
    """stones: height with rounded edges, id map"""
    H=np.zeros((S,S));I=np.full((S,S),-1);g=rnd(seed);y,x=np.mgrid[:S,:S]
    n1=nd.gaussian_filter(g.normal(size=(S,S)),14)*14*3;n2=nd.gaussian_filter(g.normal(size=(S,S)),14)*14*3
    for i,(x0,y0,x1,y1) in enumerate(rs):
        X,Y=x+n1*jit,y+n2*jit;d=np.minimum(np.minimum(X-x0-gap,x1-gap-X),np.minimum(Y-y0-gap,y1-gap-Y));m=d>0;H[m]=(np.clip(d/r,0,1)**.55)[m];I[m]=i
    return H,I
def stone(o,H,I,det='worn_rock_natural_01',rough=2.6,soft=7,mort=.62,seed=0,sat=1.):
    D,h=scan(det,1.3,seed*97);base=tint(o,soft);q=np.zeros((S,S,3));g=rnd(seed)
    q[:]=base*mort*.9
    for i in range(I.max()+1):
        m=I==i
        if m.any(): c=base[m].mean(0);q[m]=(base[m]*.45+c*.55)*g.uniform(.93,1.07)*(1+g.normal(0,.012,3))
    hh=H*9+h*rough*H+nd.gaussian_filter(h,3)*2*H;l=light(hh,.16);return q*(1+(D-1)*.75)[...,None]*l[...,None]*(.72+.28*np.clip(nd.gaussian_filter(H,5),0,1))[...,None]
FONT=[f'{SRC}/NotoEgypt.ttf'];GL=[c for c in range(0x13000,0x13400)]
def glyphs(size,vertical,seed,fill=.92,line=1.18,rule=False):
    """rows or columns of carved signs"""
    f=ImageFont.truetype(FONT[0],size);im=Image.new('L',(S,S));d=ImageDraw.Draw(im);g=rnd(seed);st=int(size*line);n=int(np.ceil(S/st));st=S/n
    for a in range(n):
        p=2
        while p<S-size*.3:
            c=chr(GL[int(g.integers(len(GL)))]);b=d.textbbox((0,0),c,font=f);w,h=b[2]-b[0],b[3]-b[1]
            if w<size*.12 or h<size*.12 or w>size*1.5:continue
            x,y=(a*st+(st-w)/2,p) if vertical else (p,a*st+(st-h)/2);d.text((x-b[0],y-b[1]),c,fill=255,font=f);p+=(h if vertical else w)+size*.14
        if rule: d.line([(a*st,0),(a*st,S)] if vertical else [(0,a*st),(S,a*st)],fill=255,width=max(2,size//14))
    return np.asarray(im,float)/255
PEOPLE=[0x13000+i for i in(0,1,2,9,13,17,24,27,30,38,52,60,65)]
def frieze(y0,y1,seed=3):
    im=Image.new('L',(S,S));d=ImageDraw.Draw(im);f=ImageFont.truetype(FONT[0],int((y1-y0)*.98));g=rnd(seed);x=10
    while x<S-30:
        c=chr(PEOPLE[int(g.integers(len(PEOPLE)))]);b=d.textbbox((0,0),c,font=f);d.text((x-b[0],y1-(b[3])),c,fill=255,font=f);x+=b[2]-b[0]+int((y1-y0)*.18)
    return np.asarray(im,float)/255
def rows(ys,shift,n=2): return [(x0,a,x1,b) for r,(a,b) in enumerate(zip(ys,ys[1:])) for x0,x1 in ((-20,512),(512,1044)) ] if n==0 else [(x0,a,x1,b) for r,(a,b) in enumerate(zip(ys,ys[1:])) for x0,x1 in (((-20,S*.5),(S*.5,S+20)) if r%2==shift else ((-300,S*.245),(S*.245,S*.745),(S*.745,S+300)))]
def carved(o,g,depth=5.,soft=9,det='old_sandstone_02',tone=.80,seed=1,rough=1.):
    D,h=scan(det,1.,seed*131);b=nd.gaussian_filter(g,1.3);hh=-b*depth+h*rough;return tint(o,soft)*(1+(D-1)*.8)[...,None]*light(hh,.28)[...,None]*(1-(1-tone)*nd.gaussian_filter(g,2.2))[...,None]
def ringstones(cx,cy,r0,r1,a0,a1,n,seed):
    y,x=np.mgrid[:S,:S];rr=np.hypot(x-cx,y-cy);a=np.arctan2(y-cy,x-cx);a=(a-a0)%(2*np.pi);sp=(a1-a0);g=rnd(seed);e=np.cumsum(g.uniform(.8,1.2,n));e=np.r_[0,e/e[-1]]*sp;H=np.zeros((S,S));I=np.full((S,S),-1)
    for i in range(n):
        ro=r1*g.uniform(.96,1.03);d=np.minimum(np.minimum(rr-r0,ro-rr),np.minimum(a-e[i],e[i+1]-a)*rr)-2.5;m=d>0;H[m]=np.clip(d[m]/9,0,1)**.55;I[m]=i
    return H,I
def over(a,b,m): return a*(1-m[...,None])+b*m[...,None]
def metal(o,al,k=10,det=.12,seed=2):
    q=retrace(o,k,.7,1.2,mask=al,sharp=6);D,h=scan('metal_plate_02' if 0 else 'marble_rock_02',1.5);L=q.mean(2);return q*(1+(D-1)*det)[...,None]*(1+.55*(L-nd.gaussian_filter(L,7)))[...,None]
def paint(i):
    A=raw(i);o=A[...,:3]/255.;al=A[...,3]>127;a=None
    if not al.all(): # colours reach under the cut edge
        j=nd.distance_transform_edt(~al,return_distances=False,return_indices=True);o=o[j[0],j[1]];a=crisp(al,.6,.25)
    y,x=np.mgrid[:S,:S]
    if i in(1,17,31,36):
        yb=226*4 if i in(1,17) else 0;base=o
        if i==1:
            c=carved(o,glyphs(44,False,5)*(y<yb-6),4.5,det='old_sandstone_02',tone=.84)
        else:
            g=glyphs({17:50,31:46,36:46}[i],True,i);Y0,Y1=(0,yb-4) if i==17 else (0,222*4) if i==31 else (62*4,222*4);g=g*((y>Y0)&(y<Y1))
            lo=o.min(2)*0+nd.minimum_filter(G(o,.8),(5,5,1)).mean(2);bg=up(G(nd.percentile_filter(o,30,(9,9,1)),5));hi=up(G(nd.percentile_filter(o,88,(9,9,1)),5))
            D,h=scan('old_sandstone_02',1.);g=nd.grey_dilation(g,size=(3,3));gb=nd.gaussian_filter(g,.8);c=(bg*(1+(D-1)*.8)[...,None])*light(-gb*4+h*.8,.25)[...,None];gold=np.clip(hi*[1.25,1.15,.9],0,1)*(.75+.35*light(nd.gaussian_filter(g,2.5)*8,.35))[...,None];wear=np.clip(.86+h*.14,.35,1);c=over(c,gold,gb*wear)
            if i!=17:
                f=frieze(224*4,254*4);fb=nd.gaussian_filter(f,1.1);gc=np.array([.86,.74,.36]);c=over(c,gc*light(nd.gaussian_filter(f,4)*14,.3)[...,None]*(1+(D-1)*.5)[...,None],fb)
            if i==36: t=retrace(o,14,.7,2.);m=np.clip((63*4-y)/12.,0,1);c=over(c,t*(1+(D-1)*.35)[...,None],m)
        if yb:
            H,I=rects([(x0*4,yb,x1*4,S+30) for x0,x1 in zip((-9,20,85,150,215),(20,85,150,215,300))],4,10,1.,i);c=np.where((y>yb)[...,None],stone(o,H,I,seed=i),c)
    elif i in(2,35,29):
        if i==29:return None
        H,I=rects(rows([-8,65*4,130*4,194*4,S+8],0),6,13,1.6,i);c=stone(o,H,I,'worn_rock_natural_01',3.2,seed=i,mort=.86)
        if i==35:
            t=retrace(o,12,.6,1.2);D,h=scan('old_sandstone_02',1.);m=np.zeros((S,S));fr=np.zeros((S,S));bh=np.zeros((S,S))
            for k in range(4):
                cx=(33+64.*k)*4;w=23*4;top=172*4+w;d=np.where(y<top,w-np.hypot(x-cx,y-top),w-np.abs(x-cx));m=np.maximum(m,np.clip(d,0,1));fr=np.maximum(fr,np.clip(d+22,0,1)*(1-np.clip(d,0,1)));bh=np.where(d>0,np.clip(d/30,0,1),bh)
            by=(y//15);bx=((x+(by%2)*17)%34);br=np.clip(np.minimum(np.minimum(bx,34-bx)-1.5,np.minimum(y%15,15-y%15)-1.5)/2.5,0,1);bc=np.array([.70,.50,.38])*(.9+.2*((by*7919+((x+(by%2)*17)//34)*104729)%97/97.))[...,None];ins=bc*(.6+.4*br)[...,None]*(1+(D-1)*.6)[...,None]*(.35+.65*bh)[...,None];an=(np.floor(np.arctan2(y-(172*4+92),((x-33*4+128)%256)-128)*7)%2)*.1+.95
            c=over(c,ins,m);c=over(c,tint(o,6)*[1.15,1.1,1.]*(1+(D-1)*.7)[...,None]*an[...,None]*.95,fr)
    elif i==15:
        c=np.zeros((S,S,3));D,h=scan('old_sandstone_02',1.);n=16;p=(y%(S/n))/(S/n);st=tint(o,8)*(1.12-.85*np.clip((p-.72)/.28,0,1)**1.5+.12*np.exp(-((p-.05)/.05)**2))[...,None]*(1+(D-1)*.8)[...,None]
        rs=[];g=rnd(4);yy=0
        while yy<S:
            hh=int(g.integers(26,58));xx=478-int(g.integers(0,60))
            while xx<S: w=int(g.integers(50,150));rs.append((xx,yy,xx+w,yy+hh));xx+=w
            yy+=hh
        H,I=rects(rs,2,6,.5,4);c=np.where((x<478)[...,None],st,stone(o,H,I,'old_sandstone_02',1.4,5,.7,4))
    elif i in(3,4):
        g=glyphs(44,False,5);c=carved(o,g,4.5,tone=.84)
        if i==3:
            H,I=ringstones(514,480,83*4,106*4,0,2*np.pi,30,3);m=(I>=0)*1.;c=over(c,stone(o,H,I,seed=3,mort=.7),np.clip(nd.gaussian_filter(np.hypot(x-514,y-480)<104*4,1.)*1.,0,1)*(np.hypot(x-514,y-480)>80*4))
            L=G(o,.35).max(2);cell=(L>.2)&(np.hypot(*(np.mgrid[:256,:256]-np.array([119.5,128.])[:,None,None]))<82);lab,n=nd.label(nd.binary_erosion(cell,iterations=1));j=nd.distance_transform_edt(lab==0,return_distances=False,return_indices=True);near=lab[j[0],j[1]];cm=crisp(cell,.55,.25);col=np.array([[0,0,0]]+[np.median(o[lab==q],0) for q in range(1,n+1)]);idx=np.kron(near,np.ones((4,4),int));gl=col[idx];g2=rnd(9);w=nd.gaussian_filter(g2.normal(size=(S,S)),9)*30;w2=nd.gaussian_filter(g2.normal(size=(S,S)),2.5)*6
            gl=np.clip(gl**1.12*1.08,0,1)*light(w+w2*.6,.55)[...,None];gl+=.10*np.clip(w-.35,0,1)[...,None];disc=np.hypot(x-514,y-480)<83*4;lead=np.array([.10,.10,.12])*light(nd.gaussian_filter(1-cm,2.5)*9,.5)[...,None];c=np.where(disc[...,None],over(lead,gl,cm),c)
        else:
            H,I=rects([(-20,-20,68*4,62*4),(68*4,-20,131*4,62*4),(131*4,-20,195*4,62*4),(195*4,-20,S+20,62*4)],4,12,.8,8);M,_=scan('marble_rock_02',1.);b=stone(o,H,I,'worn_rock_natural_01',1.6,4,.6,8);c=np.where((y<66*4)[...,None],b,c)
            cx,cy=128*4,250*4;rr=np.hypot(x-cx,(y-cy)*1.0);inner=retrace(o,6,1.,6.);D,h=scan('old_sandstone_02',.8);c=np.where((rr<108*4)[...,None],tint(o,8)*(1+(D-1)*.8)[...,None]*light(h*.8,.2)[...,None],c);H,I=ringstones(cx,cy,105*4,127*4,np.pi*.98,np.pi*2.02,21,6);c=np.where((I>=0)[...,None],stone(o,H,I,seed=5,mort=.7),c);c=np.where(((rr>104*4)&(rr<128*4)&(I<0)&(y<cy+20))[...,None],c*.72,c)
            t=np.clip((y-80*4)/(64*4),0,1);d=np.minimum(np.minimum((32-8*t)*4-np.abs(x-130*4),y-80*4),145*4-y);K=np.clip(d/12,0,1)**.55*(d>0);D,h=scan('marble_rock_02',1.);c=np.where((d>0)[...,None],tint(o,3)*light(K*10+h*.4,.2)[...,None]*(1+(D-1)*.8)[...,None]*1.03,c)
    elif i in(5,9,18,25):
        t=retrace(o,14,.6,1.5,mask=al if a is not None else None);D,h=scan('lacquered_cherry_wood',1.)
        ang=np.deg2rad(43);u=x*np.cos(-.42)-y*np.sin(-.42);sec=(y<S-x*.915-0)&(i!=25) if 0 else (S-y)>x*.93
        if i==25: a=up(G(A[...,3]/255.,1.));c=up(G(o,1.5))*(1+.06*nd.gaussian_filter(rnd(2).normal(size=(S,S)),3)*8)[...,None]
        else:
            r=np.hypot(x,S-y)*0+(x*.40+ (y)*.0);pu=x*.92+y*.39;pv=-x*.39+y*.92;row=np.floor(pv/26);g=rnd(6);of=g.uniform(0,300,400);ln=np.floor((pu+of[(row.astype(int))%400])/210);v=((row*7919+ln*104729)%101)/101.;joint=np.clip(np.minimum(pv%26,26-pv%26)-.8,0,1.6)/1.6*np.clip(np.minimum((pu+of[row.astype(int)%400])%210,210-(pu+of[row.astype(int)%400])%210)-.8,0,1.6)/1.6
            cols=np.clip(np.stack([(pu%S),(pv*1.+row*311)%S],0),0,S-1).astype(int);wd=D[cols[1],cols[0]];base=retrace(o,10,1.,4.,mask=al if a is not None else None);w=base*(.86+.28*v)[...,None]*(.45+.55*joint)[...,None]*(1+(wd-1)*1.1)[...,None];c=np.where(sec[...,None],w,t*(1+.7*(t.mean(2)-nd.gaussian_filter(t.mean(2),5)))[...,None])
    elif i==6:
        t=retrace(o,12,.55,1.3);D,h=scan('marble_rock_02',1.4);L=t.mean(2);c=t*(1+(D-1)*.55)[...,None]*light((L-nd.gaussian_filter(L,16))*26,.22)[...,None]
        P,ph=scan('worn_rock_natural_01',1.);m=np.clip((x-129*4)/6.,0,1)*np.clip((y-50*4)/6.,0,1)*np.clip(1-(1-(x>140*4)),0,1);c=over(c,tint(o,7)*(1+(P-1)*.45)[...,None]*light(ph*.8,.12)[...,None],m*(x>141*4))
    elif i==7:
        P,ph=scan('worn_rock_natural_01',1.2);white=(o.min(2)>.72);sat=(o.max(2)-o.min(2));sm=nd.gaussian_filter(sat,1.2)>.24;sm=nd.binary_closing(sm,iterations=2)|white;sm=nd.binary_fill_holes(sm);M=crisp(sm,.9,.2);W=crisp(nd.binary_opening(white,iterations=1),.6,.2);bg=tint(np.where(sm[...,None],np.median(o[~sm],0),o),6)*(1+(P-1)*.85)[...,None]*light(ph*2.2,.16)[...,None]
        j=nd.distance_transform_edt(white|~sm,return_distances=False,return_indices=True);pc=tint(o[j[0],j[1]],3)*(1+(P-1)*.35)[...,None]*light(ph*1.2,.12)[...,None];c=over(bg,pc,M*.95);c=c*(1-.55*np.clip(nd.gaussian_filter(np.roll(W,(9,7),(0,1)),6)-W*.0,0,1))[...,None];wh=np.array([.97,.96,.93])*light(bevel(W,16)*9,.16)[...,None]*(1+(scan('marble_rock_02')[0]-1)*.35)[...,None];c=over(c,wh,W)
    elif i in(8,12,22,24,16,21,37):
        c=metal(o,al,{8:12,12:12,22:8,24:14,16:20,21:22,37:10}[i],.10 if i in(8,12,16,22) else .35)
        if i==37:
            D,h=scan('marble_rock_02',2.);T=64.;b=np.clip(np.minimum(np.minimum(x%T,T-x%T),np.minimum(y%T,T-y%T))-1.5,0,5)/5;ch=((x//T+y//T)%2);g=up(G(nd.median_filter(o,(9,9,1)),7));sym=crisp(nd.binary_opening((G(o,.4).mean(2)-G(nd.median_filter(o,(25,25,1)),4).mean(2)>.055)&(np.mgrid[:256,:256][0]>95)&(np.abs(np.mgrid[:256,:256][1]-133)<56)),.7,.25);dk=crisp(nd.binary_opening((G(o,.4).mean(2)-G(nd.median_filter(o,(25,25,1)),4).mean(2)<-.055)&(np.mgrid[:256,:256][0]>165)&(np.abs(np.mgrid[:256,:256][1]-133)<56)),.7,.25)
            c=g*(.93+.14*ch)[...,None]*(.6+.4*b)[...,None]*(1+(D-1)*1.1)[...,None]*light(b*3,.12)[...,None];t=retrace(o,18,.55,1.4);e=np.clip((62*4-np.abs(x-133*4))/24.,0,1)*np.clip((y-94*4)/24.,0,1)*np.clip((246*4-y)/16.,0,1);c=over(c,np.clip((t-.10)*1.25+.08,0,1)*(.75+.25*b)[...,None]*(1+(D-1)*.8)[...,None],e)
            if a is not None: a=up(G(A[...,3]/255.,1.2))
    elif i in(10,38,30,27,14):
        n={10:'rock_face_03',38:'worn_rock_natural_01',30:'sandstone_cracks',27:'worn_rock_natural_01',14:'leafy_grass'}[i]
        if n=='rock_face_03' and not os.path.exists(f'{SRC}/ph3/rock_face_03_disp_1k.jpg'): n='worn_rock_natural_01'
        D,h=scan(n,1. if i!=14 else 1.6);b=retrace(o,10,1.,2.2,mask=al if a is not None else None) if i in(27,) else up(G(o,{10:1.1,38:1.5,30:1.0,14:2.4}[i]),3);L=b.mean(2);c=b*np.clip(1+(D-1)*1.15,.25,2.2)[...,None]*light(h*2.2+(L-nd.gaussian_filter(L,20))*34,.15)[...,None]*(1.12 if i in(10,38) else 1.05)
        if i==14: a=crisp(al,.5,.3)*1.;g=rnd(3);n1=nd.gaussian_filter(g.normal(size=(S,S)),(7,1.6))*9;a=np.clip((up(G(al*1.,1.),1)+n1*.35-.5)*6,0,1)
    elif i==11:
        D,h=scan('marble_rock_02',1.);b=tint(nd.median_filter(o,(9,9,1)),5);c=b*(1+(D-1)*1.6)[...,None]*light(h*1.1,.22)[...,None];L=G(o,.3);star=(L[...,0]+L[...,1]-1.15*L[...,2])>.12;lab,n=nd.label(nd.binary_dilation(star));g=rnd(1);im=np.zeros((S,S))
        for q,(cy,cx) in enumerate(nd.center_of_mass(star*1.+1e-6,lab,range(1,n+1))):
            sz=(lab==q+1).sum();r=np.clip(sz**.5*2.6,5,19);X,Y=x-cx*4-2,y-cy*4-2
            if abs(cx-128)>126 or abs(cy-128)>126:pass
            y0,y1,x0,x1=max(0,int(cy*4-24)),int(cy*4+26),max(0,int(cx*4-24)),int(cx*4+26);X,Y=X[y0:y1,x0:x1],Y[y0:y1,x0:x1];t=np.arctan2(Y,X)+g.uniform(0,1);rr=np.hypot(X,Y);R1=r*(.42+.58*np.abs(np.cos(t*2.5))**3);im[y0:y1,x0:x1]=np.maximum(im[y0:y1,x0:x1],np.clip(R1-rr,0,1.5)/1.5)
        c=over(c,np.array([.98,.86,.42])*light(nd.gaussian_filter(im,2)*7,.4)[...,None],im)
    elif i==13:
        g=glyphs(56,True,13,rule=True);D,h=scan('old_sandstone_02',1.);bg=up(G(nd.percentile_filter(o,30,(13,13,1)),6));c=bg*(1+(D-1)*.8)[...,None]*light(-nd.gaussian_filter(g,1.2)*4+h*.7,.2)[...,None];c*=(1-.35*nd.gaussian_filter(g,1.5))[...,None]
        w=(o.min(2)>.50)&(np.mgrid[:256,:256][0]<240);W=np.clip((up(o.min(2),3)-.40)/.14,0,1)*(y<240*4);gl=nd.gaussian_filter(W,12);c+=gl[...,None]*np.array([1.,.30,.10])*.75;c=over(c,np.array([1.,.95,.84]),W)
    elif i==0:
        P,ph=scan('old_sandstone_02',1.);c=np.zeros((S,S,3));par=tint(o,5)*(1+(P-1)*.5)[...,None]*light(ph*.5,.15)[...,None];X=128*4;t=retrace(o,14,.6,1.4);D,h=scan('marble_rock_02',.5);mb=tint(o,3.);vein=np.clip(1+(D-1)*2.6,.5,1.6);c=mb*vein[...,None];c=np.where((x<126*4)[...,None],par,c);m=((x<8*1)|((x>122*4)&(x<128*4)));c=np.where(m[...,None],t,c);c=np.where(((x>=X)&(x<X+64*4)&(y<64*4))[...,None],t*(1+(P-1)*.35)[...,None],c);c=np.where(((x>=X)&(y>192*4)&(x<X+64*4))[...,None],o[230,150]*np.ones(3),c);c=np.where(((x>=X+64*4)&(y>128*4))[...,None],t*(1+(D-1)*.4)[...,None],c)
    elif i in(26,34,39):
        g=rnd(i);f=np.zeros((S,S))
        for s in(26,13,7): # caustic light: thin bright lines where two waves meet
            a1,b1=(nd.gaussian_filter(g.normal(size=(S,S)),s,mode='wrap') for _ in(0,1));a1/=a1.std();b1/=b1.std();f+=np.exp(-np.abs(a1)*7)*(.5 if s<20 else .7)+np.exp(-np.abs(b1)*7)*.35
        b=up(G(o,6));L=G(o,1.).mean(2);amp=up(G(np.abs(L-G(L[...,None],6)[...,0]),6))*3+.05;c=b*(.80+.0*f)[...,None]+(b*1.3+.06)*(f*np.clip(amp*3,.15,.75))[...,None]
        if i==26: c=retrace(o,8,1.5,3.)*.6+b*.4;st=nd.gaussian_filter(g.normal(size=(S,S)),(40,1.8),mode='wrap');st/=st.std();c=c*(1+.16*st)[...,None];
        if a is not None: a=up(G(A[...,3]/255.,1.));a=np.clip(a*(1+.25*(st if i==26 else (f-f.mean()))),0,1)
    else: return None
    return fin(c,a)
def job(i):
    im=paint(i)
    if im is None:return i,None
    return i,hdtex.write(raw(i),im)
if __name__=='__main__':
    I=list(range(len(U))) if sys.argv[1]=='all' else list(map(int,sys.argv[1:]))
    print(pmap(job,I,8,1.))
