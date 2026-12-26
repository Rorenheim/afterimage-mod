"""where every feature sits, read off the original skins. One function per creature; m is the mood"""
import numpy as np
from face import Body,sst,noise
def ape(m):
    s=Body('ape',m,10,19,hs=.10,ls=.155,fine=dict(base=(-4.4,46.3,2.1,1.9,.05),evil=(-4.4,45.2,2.1,1.9,.05),good=(-4.4,46.2,2.1,1.9,.05)));g=lambda **k:k.get(m,k['base'])
    dz=g(base=0,evil=-1.0,good=-.08);ex,ez=g(base=(.93,46.88),evil=(1.0,45.88),good=(.92,46.78));V=s.V
    # brow bone, eye hollows, cheekbones, nose, muzzle
    s.dome((.95,ez+.66),(1.0,1.3,.42),g(base=.38,evil=.16,good=.26));s.dome((0,ez+.5),(.5,1,.3),g(base=.15,evil=-.22,good=.05),False);s.dome((ex,ez),(.75,1,.42),-.34);s.dome((1.5,ez-1.05),(.8,1.2,.45),.20)
    s.dome((0,ez-1.05),(.50,.9,.42),.26,False);s.dome((.34,ez-1.40),(.30,.6,.24),.20);s.dome((1.4,43.6+dz),(1.4,1.6,1.0),g(base=.16,evil=.05,good=.2));s.push()
    s.eye((ex,ez),g(base=.56,evil=.58,good=.50),g(base=.34,evil=.30,good=.44),g(base=.30,evil=.20,good=.34),tilt=g(base=-6,evil=24,good=-10),fold=g(base=1.,evil=1.2,good=.9),sink=g(base=.70,evil=.66,good=.98))
    # nose
    nz=g(base=45.36,evil=44.12,good=45.27);nx=g(base=.30,evil=.27,good=.32);s.dome((nx+.08,nz+.12),(.26,.6,.24),.15);s.push();s.pit((nx,nz),(g(base=.19,evil=.17,good=.18),.5,g(base=.14,evil=.25,good=.13)),.50,.40,to=(.1,1.,.25));s.line([(nx+.30,nz-.12),(nx+.38,nz+.12),(nx+.20,nz+.36)],.10,.07);s.line([(0,nz+.22),(0,nz-.25)],.09,.05,mir=False)
    # lips along the mouth
    my=g(base=[(0,42.0),(1.2,42.12),(2.3,42.32),(3.1,42.42)],evil=[(0,41.52),(1.0,41.52),(1.8,41.42),(2.4,41.3)],good=[(0,42.45),(1.3,42.42),(2.4,42.42),(3.2,42.42)]);up=lambda o:[(x,z+o*(1-.5*(i/3)**2)) for i,(x,z) in enumerate(my)];lo=lambda o:[(x*.95,z-o*(1-.6*(i/3)**2)-.18) for i,(x,z) in enumerate(my)]
    s.line(up(.14),.20,-.13,ridge=0);s.line(up(.44),.13,.07);s.line(lo(.26),.22,-.12,ridge=0);s.line(lo(.66),.16,.09);s.line([(0,nz-.35),(0,my[0][1]+.6)],.16,.07,mir=False)
    for i in range(13):                                             # fine upright creases of the long upper lip
        x=.18+i*.215;z=np.interp(x,[a for a,_ in my],[b for _,b in my]);s.line([(x,z+.42),(x*1.02,z+.42+.35+.3*((i*7)%5)/5)],.045,.028,wob=.03);s.line([(x*.9,z-.40),(x*.88,z-.72)],.045,.026,wob=.03)
    s.push()
    # folds: under the eyes, cheek to mouth, forehead
    for k,(a,b) in enumerate(((.46,.09),(.68,.075),(.90,.055))): s.line([(ex-.62,ez-a*.72),(ex-.1,ez-a*1.0),(ex+.62,ez-a*.72)],.075,b*g(base=1,evil=1.2,good=.7),wob=.02)
    s.line([(.62,nz+.30),(1.35,nz-.25),(2.25,nz-1.05),(2.8,nz-1.9)],.34,.17,ridge=.25,wob=.04)
    for a in(.94,1.14,1.34,1.56): s.line([(0,ez+a),(.55,ez+a+.10),(1.25,ez+a-.02)],.14,.07*g(base=1,evil=1.5,good=.7),ridge=.25,wob=.06)
    if m=='evil':
        s.line([(.16,ez+.25),(.24,ez+.7),(.50,ez+1.1)],.11,.12);s.line([(.36,ez+.05),(.75,ez+.55),(1.4,ez+.85)],.12,.10)
        for a in(.0,.22,.44): s.line([(.12,nz+.75+a),(.45,nz+.62+a)],.07,.07)
    s.push()
    # finer life: crow's feet, wrinkled nose bridge, lip border, chin
    for i,a in enumerate((-.30,-.08,.14)): s.line([(ex+.72,ez+a*.6),(ex+1.0,ez+a*1.3),(ex+1.28,ez+a*2.2-.05)],.065,.055*g(base=1,evil=1.2,good=.8),wob=.02)
    for i,a in enumerate((.42,.62,.84)): s.line([(-.34+.05*i,nz+a),(0,nz+a+.05),(.34-.05*i,nz+a)],.07,.05*g(base=1,evil=1.6,good=.7),mir=False,wob=.02)
    s.line([(nx+.16,nz+.42),(nx+.42,nz+.22),(nx+.46,nz-.06)],.12,.09);s.line([(.18,nz-.45),(.30,nz-1.0),(.34,nz-1.7)],.12,-.05,ridge=0)
    s.line(up(.30),.07,-.05,ridge=0);s.line(lo(.46),.08,-.05,ridge=0)
    for i in range(7): x=.35+i*.33;s.line([(x*.8,my[0][1]-1.05+.05*i),(x*.8+.16,my[0][1]-1.18+.05*i)],.07,.035,wob=.03)
    s.line([(my[-1][0]-.12,my[-1][1]+.38),(my[-1][0]+.20,my[-1][1]+.02),(my[-1][0]+.12,my[-1][1]-.45)],.17,.13);s.push()
    s.mouth([(x,z+.10) for x,z in my],[(x*.96,z-.22) for x,z in my],19,10,n=(6,6),inset=g(base=.62,evil=.58,good=.62),h=g(base=(.46,.40),evil=(.52,.46),good=(.46,.40)),w=.50,fang=(2,g(base=1.45,evil=2.3,good=1.15)),fang_lo=(2,g(base=1.35,evil=1.9,good=1.1)))
    # ears: rim, inner fold, hollow
    if m=='evil': rim=[(3.0,43.9),(4.2,44.4),(5.0,45.6),(5.3,47.0),(5.45,48.4)];inn=[(3.3,44.6),(3.9,45.1),(4.3,46.1),(4.6,47.2)];hol=(3.95,45.2);r=.55
    else: rim=[(3.25,44.75),(3.55,45.4),(3.62,46.2),(3.3,46.95),(2.75,47.15),(2.45,46.8)];inn=[(3.1,45.3),(3.25,45.9),(3.12,46.45),(2.85,46.65)];hol=(2.88,45.9);r=.30
    s.line(rim,.24,-.19,ridge=0);s.line(inn,.20,-.10,ridge=0);s.dome(hol,(r*.9,1.,r*1.6),-.20);s.push();s.pit(hol,(r*.42,.6,r*.6),.22,.2,to=(-.6,.6,0))
    s.paw('claw' if m=='evil' else 'nail',claw=(2.9,.62,.42),fat=1.15,thick=.45 if m=='evil' else 0.,toe=.62 if m=='evil' else 0.);bare=np.clip(np.maximum(s.lw,s.hw*(s.V[:,1]<-4.2)),0,1);s.relax();s.skin(.010,.30,bare)
    return s
def cow(m):
    q=lambda **k:k.get(m,k['base'])
    s=Body('cow',m,12,22,hs=.135,ls=.14,fine=dict(base=(-3.6,44.9,3.5,3.7,.070),evil=(-3.6,45.2,3.7,4.0,.070),good=(-3.6,44.9,3.7,3.7,.070)),feet=(41,44))
    ex,ey,ez=q(base=(2.31,-5.41,46.64),evil=(2.6,-5.41,46.42),good=(2.69,-5.47,46.72));L=lambda pts,w,d,**k:s.line(pts,w,d,side=1,**k);nz=q(base=42.95,evil=42.78,good=43.62);ny=q(base=-10.5,evil=-10.4,good=-10.35);evil=m=='evil'
    i=s.kd.query((ex,ey,ez))[1];e0=s.V[i]*(np.sign(s.V[i,0]),1,1);d=np.minimum(np.linalg.norm(s.V-e0,axis=1),np.linalg.norm(s.V-e0*(-1,1,1),axis=1));s.smooth(np.exp(-(d/1.5)**4)*.8*(s.hw>.5)*(s.V[:,1]<-3.0),60)
    # skull: brow shelf, hollow above the eye, cheek crest, chewing muscle, nasal bone
    s.dome((ey-.1,ez+.95),(1.4,1.3,.45),q(base=.26,evil=.40,good=.22),side=1);s.dome((ey+1.5,ez+.9),(.9,.8,.7),-.22,side=1);s.dome((ey-.2,ez-1.35),(1.2,1.6,.40),.20,side=1);s.dome((-7.5,44.6),(1.2,1.5,.38),.17,side=1)
    s.dome((-4.2,43.6),(1.4,1.7,1.6),.24,side=1);s.dome((-7.2,43.3),(1.2,1.1,.75),-.16,side=1);s.dome((0,46.8),(.9,1.8,2.2),.10,False);s.dome((1.15,45.6),(.45,2.2,1.3),-.10);s.push()
    i=s.kd.query((ex,ey,ez))[1];s.eye(tuple(s.V[i]*(np.sign(s.V[i,0]),1,1)),q(base=.72,evil=.72,good=.76),q(base=.48,evil=.36,good=.54),q(base=.38,evil=.28,good=.42),tilt=q(base=-10,evil=-24,good=-6),fold=q(base=1.1,evil=1.4,good=1.),sink=q(base=.80,evil=.74,good=.84),side=True,look=(.94,-.30,.10))
    # lids: folds above and below, tear groove towards the nose
    for k,(a,b) in enumerate(((.62,.09),(.86,.075),(1.10,.055))): L([(ey-.8,ez-a*.62),(ey,ez-a),(ey+.85,ez-a*.62)],.08,b*q(base=1,evil=1.4,good=.75),wob=.03)
    for k,(a,b) in enumerate(((.78,.10),(1.02,.07))): L([(ey-.9,ez+a*.70),(ey,ez+a),(ey+1.0,ez+a*.55)],.09,b*q(base=1,evil=1.5,good=.8),wob=.03)
    L([(ey-.72,ez-.10),(ey-1.05,ez-.40),(ey-1.3,ez-.85)],.13,.09);s.push()
    # nose: wide wet pad, comma nostrils with a raised wing, groove to the lip
    s.dome((ny+.10,nz+.45),(.8,.9,.45),.16,side=1);s.push();s.pit((ny,nz),(.7,q(base=.36,evil=.40,good=.36),q(base=.30,evil=.34,good=.28)),.62,.45,to=(-.75,.62,.15),side=1);L([(ny+.45,nz+.25),(ny+.85,nz-.05),(ny+.70,nz-.55)],.14,.12)
    s.line([(0,nz+.35),(0,nz-.4),(0,41.6)],.13,.10,mir=False);0
    for a in(.0,.32,.66): L([(ny+1.05+a,nz+.85),(ny+1.35+a,nz+.2),(ny+1.30+a,nz-.55)],.10,.055*q(base=1,evil=1.8,good=.7),wob=.05)
    up=q(base=[(-10.9,41.75),(-9.8,41.45),(-8.6,41.75),(-7.3,42.05)],evil=[(-10.6,41.55),(-9.4,41.6),(-8.3,41.95),(-7.2,42.05)],good=[(-10.6,41.3),(-9.6,41.45),(-8.6,41.85),(-7.4,42.2)])
    L([(a,b+.18) for a,b in up],.15,-.08,ridge=0);L([(a,b+.45) for a,b in up],.13,.07);L([(-7.2,42.1),(-6.7,42.25),(-6.3,42.0)],.15,.12);L([(-7.0,42.75),(-6.55,42.2),(-6.6,41.5)],.14,.10,wob=.04);s.push()
    # brow and snout: wrinkles, deep on the evil one
    N_=7 if evil else 4;rj=np.random.default_rng(3)
    for k in range(N_): a=ez-1.9+k*.47+rj.uniform(-.08,.08) if evil else ez+.55+k*.42;w_=1.8-.09*k if evil else 1.45;s.line([(-w_,a-rj.uniform(.1,.4)),(-.75,a+rj.uniform(0,.2)),(0,a+rj.uniform(-.12,.12)),(.75,a+rj.uniform(0,.2)),(w_,a-rj.uniform(.1,.4))],.16,(rj.uniform(.07,.14) if evil else .05)*q(base=1,evil=1,good=.6),ridge=.45,mir=False,wob=.12 if evil else .05)
    if evil: L([(ey-1.3,ez+.55),(ey-.4,ez+.95),(ey+.9,ez+.75)],.24,-.22,ridge=0);s.line([(.35,48.0),(.5,48.8),(.35,49.6)],.16,.14)
    # veins over the cheek and the jaw's edge
    for pts in([(-6.0,45.0),(-6.4,44.2),(-7.0,43.5)],[(-5.0,45.0),(-5.4,44.0),(-5.2,43.0)]): L(pts,.10,-.055,ridge=0,wob=.06)
    s.push()
    # ears: thick rim, ribs inside, hollow
    a,b,r_=q(base=((3.2,48.1),(5.6,48.9),.55),evil=((3.1,48.4),(4.5,49.9),.34),good=((3.5,48.5),(5.8,49.9),.6));a,b=np.array(a),np.array(b);t=(b-a)/np.linalg.norm(b-a);u=np.array((-t[1],t[0]))
    s.dome(tuple((a*.6+b*.4)),(1.1,1.2,r_),-.20);s.push()
    for o in(-.5,0,.5): s.line([tuple(a+t*.15+u*o*r_*.5),tuple((a+b)/2+u*o*r_),tuple(b-t*.3+u*o*r_*.4)],.11,-.07,ridge=0,wob=.03)
    s.push()
    # lower teeth only, as cattle have; the tongue is the original's
    lo=q(base=[(0,-9.45,40.25),(.75,-9.15,40.42),(1.25,-8.4,40.95),(1.5,-7.6,41.5)],evil=[(0,-9.3,40.2),(.75,-9.0,40.4),(1.2,-8.3,40.85),(1.45,-7.6,41.4)],good=[(0,-9.4,40.3),(.75,-9.1,40.45),(1.25,-8.4,40.95),(1.5,-7.6,41.5)])
    s.mouth([],lo,22,12,n=(0,5),inset=.10,h=(.4,.34),w=.44,fang_lo=(3,q(base=1.05,evil=2.6,good=1.)),tongue=None);s.eyes=s.eyes
    # horns: growth rings
    V=s.V;hz=q(base=50.15,evil=50.4,good=50.25);hn=(s.hw>.5)*np.where(np.abs(V[:,0])>1.15,1,0)*sst(hz,hz+.25,V[:,2]+q(base=.35,evil=0,good=.45)*(np.abs(V[:,0])>2.05))*(V[:,1]>-4.2);s.horn=hn;s.h+=hn*.020*np.sin((np.abs(V[:,0])+V[:,2])*8+2*noise(V,1.,27,1));s.push()
    s.paw('none',fat=.25,wr=0.);s.hoof(fat=.35);pad=np.clip(s.hw*sst(-9.6,-10.3,s.V[:,1]),0,1);s.relax();s.skin(.016,.16,pad);s.skin(.008,.34,np.clip(s.hw-pad,0,1)*.7);return s
CAT=dict(
 lion=dict(base=dict(e=(2.35,77.2),nt=73.75,nw=1.95,nb=72.0,nn=(.95,73.05),pad=(1.75,72.2),lip=[(0,71.2),(1.4,70.75),(2.7,70.35)],ear=(5.1,80.6)),
  evil=dict(e=(2.75,60.4),nt=57.0,nw=2.5,nb=54.3,nn=(1.15,55.9),pad=(2.5,54.6),lip=[(0,51.9),(1.6,52.3),(3.2,53.0)],ear=(5.2,65.0)),good=dict(e=(2.9,87.9),nt=82.2,nw=2.6,nb=80.0,nn=(1.1,81.2),pad=(2.4,79.4),lip=[(0,78.1),(1.8,77.5),(3.6,77.0)],ear=(8.3,91.5))),
 leopard=dict(base=dict(e=(2.6,77.5),nt=73.8,nw=1.5,nb=72.,nn=(.8,73.1),pad=(1.5,72.1),lip=[(0,71.1),(1.2,70.8),(2.1,70.4)],ear=(4.6,81.)),
  evil=dict(e=(2.7,60.3),nt=56.4,nw=2.2,nb=54.2,nn=(1.,55.6),pad=(2.0,54.6),lip=[(0,52.4),(1.5,53.0),(2.9,53.6)],ear=(4.2,65.)),good=dict(e=(2.95,86.5),nt=81.8,nw=2.3,nb=79.3,nn=(1.,81.),pad=(1.9,79.5),lip=[(0,78.),(1.4,77.8),(2.8,77.3)],ear=(6.8,92.))),
 tiger=dict(base=dict(e=(2.55,77.),nt=73.7,nw=1.9,nb=72.,nn=(.95,73.05),pad=(1.9,72.),lip=[(0,71.6),(1.6,71.1),(2.9,70.6)],ear=(4.9,81.)),
  evil=dict(e=(2.75,60.1),nt=57.,nw=2.0,nb=54.3,nn=(1.,55.9),pad=(2.3,54.7),lip=[(0,52.9),(1.6,53.1),(3.2,53.6)],ear=(4.2,64.5)),good=dict(e=(2.95,86.1),nt=81.3,nw=2.6,nb=79.5,nn=(1.2,80.7),pad=(2.6,79.4),lip=[(0,78.3),(1.9,77.9),(3.8,77.2)],ear=(7.3,91.5))),
 wolf=dict(base=dict(e=(2.6,77.9),nt=73.8,nw=1.9,nb=71.6,nn=(.95,72.9),pad=(1.6,71.5),lip=[(0,70.9),(1.2,70.4),(2.1,70.1)],ear=(5.,82.5)),
  evil=dict(e=(2.2,59.4),nt=57.2,nw=1.6,nb=54.9,nn=(.8,56.4),pad=(1.9,54.9),lip=[(0,53.4),(1.5,53.7),(3.,53.9)],ear=(4.2,65.)),good=dict(e=(3.9,88.),nt=83.2,nw=2.9,nb=80.4,nn=(1.4,82.),pad=(2.6,80.5),lip=[(0,79.6),(1.4,78.8),(3.,78.3)],ear=(7.,93.))))
def cat(n,m):
    q=lambda **k:k.get(m,k['base']);L=CAT[n][m];dog=n=='wolf';evil=m=='evil'
    s=Body(n,m,10,16,hs=.46,ls=.31,fine=dict(base=(-20.5,74.8,4.6,5.6,.13),evil=(-27.5,57,5.6,6.6,.13),good=(-15.,84,5.8,7.6,.13)),feet=(42,46),keep=True)
    ex,ez=L['e'];nt,nw,nb=L['nt'],L['nw'],L['nb'];px,pz=L['pad'];lip=L['lip'];nx,nz=L['nn'];hn=nt-nb;mid=(ez+nt)/2
    if m=='good':                                                       # the deep square socket of the original gets a soft edge first
        for g_ in(1,-1): d=np.linalg.norm((s.V-s.at((g_*ex,ez+1.6),w=.4))/(2.4,2.6,2.2),axis=1);s.smooth(np.exp(-d**4)*.85*(s.hw>.5)*(1-s.loose),90)
    # skull: brow ridge, sockets, cheekbones, bridge
    s.dome((ex*.95,ez+1.55),(1.9,2.4,.80),q(base=.50,evil=.75,good=.08));s.dome((0,ez+1.3),(.55,2,.9),q(base=-.16,evil=-.45,good=-.06),False);s.dome((ex,ez-.05),(1.5,2.2,.95),-.60);s.dome((ex+1.2,ez-2.1),(1.7,2.2,.85),.38);s.dome((0,mid),(1.0,2.2,(ez-nt)*.45),.26,False)
    s.push()
    s.eye((ex,ez),1.12,q(base=.52,evil=.42,good=.62),q(base=.42,evil=.30,good=.46),tilt=q(base=9,evil=20,good=6),fold=q(base=1.1,evil=1.4,good=.9),sink=q(base=.78,evil=.74,good=.82))
    for k,(a,b) in enumerate(((.72,.13),(1.02,.10),(1.36,.07))): s.line([(ex-1.0,ez-a*.75),(ex,ez-a),(ex+1.1,ez-a*.55)],.13,b*q(base=1,evil=1.4,good=.7),wob=.04)
    s.line([(ex-1.02,ez-.38),(ex-1.30,ez-1.1),(max(ex-1.55,.75),ez-2.0)],.22,.17);s.line([(ex+1.0,ez+.25),(ex+1.55,ez+.45),(ex+2.1,ez+.75)],.17,.12);s.push()
    # nose leather with wings, comma nostrils, split below
    s.dome((0,(nt+nb)/2+.15*hn),(nw*.85,1.4,hn*.55),.34 if dog else .24,False);s.push()
    w=lambda t:(nw*(1-.05*t) if t<.15 else nw*(.95-.78*((t-.15)/.85)**.9)) if not dog else nw*np.sqrt(max(1-(2*t-1)**2*.92,.05))
    out=[(0,nt+.02)]+[(w(t)+.06,nt-t*hn) for t in(.04,.2,.4,.6,.8,.97)];s.line(out,.17,.15,ridge=.35)
    s.pit((nx,nz),(.36*nw/1.9+.05,.6,.24*hn/1.75),.62,.40,to=(-.12,1.,.35));s.line([(nx+.15,nz-.10),(nx+.52*nw/1.9,nz-.02),(nx+.70*nw/1.9,nz+.28)],.15,.13)
    s.line([(0,nz+.35),(0,nb+.2),(0,(nb+lip[0][1])/2),(0,lip[0][1]+.1)],.17,.19,mir=False);s.push()
    # whisker pads with rows of roots, lips, chin
    s.dome((px,pz),(1.25*nw/1.9,1.8,.95),.44);s.dome((0,lip[0][1]-1.9),(1.3,1.6,.8),.26,False);s.push()
    for r_ in range(4):
        for k in range(5): s.dome((px-.55*nw/1.9+.36*k+.12*(r_%2),pz+.62-.36*r_-.05*k),(.13,.5,.12),-.085)
        s.line([(px-.7*nw/1.9,pz+.80-.36*r_),(px+.2,pz+.78-.36*r_),(px+1.2*nw/1.9,pz+.58-.36*r_)],.12,.05,wob=.03)
    s.line([(x,z+.16) for x,z in lip],.16,-.11,ridge=0);s.line([(x,z+.50) for x,z in lip],.16,.09);x,z=lip[-1];s.line([(x+.05,z+.5),(x+.35,z+.1),(x+.25,z-.5)],.20,.13)
    s.line([(px+1.15*nw/1.9,pz+1.4),(px+1.55*nw/1.9,pz+.3),(px+1.45*nw/1.9,pz-.9)],.30,.20,ridge=.3,wob=.05);s.push()
    # brow and snarl folds
    for k,a in enumerate((.40,.78,1.18)): s.line([(.30+.16*k,ez+.1+a*.4),(.42+.24*k,ez+1.3+a*.5),(.75+.40*k,ez+2.5+a*.4)],.18,.11*q(base=1,evil=1.9,good=.5),wob=.07)
    rj=np.random.default_rng(4);K_=6 if evil else 3
    for k in range(K_):
        z=nt+.35+(ez-nt-.6)*(k+.4)/K_ if evil else ez-.7-.55*k;b=1.5+.12*k;s.line([(-b,z+rj.uniform(.05,.5)),(-.6,z+rj.uniform(0,.12)),(0,z-rj.uniform(0,.12)),(.6,z+rj.uniform(0,.12)),(b,z+rj.uniform(.05,.5))],.18,(rj.uniform(.12,.20) if evil else .05),ridge=.45,mir=False,wob=.08)
    if evil:
        for a in(0,.5,1.0): s.line([(nw*.9+a*.3,nt-.1+a*.8),(nw*1.25+a*.4,nt-1.0+a*.6),(nw*1.35+a*.6,nt-2.0+a*.4)],.20,.16,wob=.05)
    s.push()
    x,z=L['ear'];s.dome((x,z),(1.1,1.8,.95),-.42);s.push()
    s.paw('claw',claw=(1.5,.50,.42) if not evil else (2.2,.55,.45),fat=1.0,wr=.6,thick=.12);s.toes(amp=.5)
    c=np.array([s.at((a,b),w=.2) for a,b in lip]);s.lipU=np.concatenate([c,c*(-1,1,1)]);s.lipL=s.lipU-(0,0,1.)
    v=s.V;t=np.clip((nt-v[:,2])/hn,0,1);ww=np.array([w(a) for a in np.linspace(0,1,30)]);s.pad=sst(1.10,.93,np.abs(v[:,0])/np.interp(t,np.linspace(0,1,30),ww))*sst(nt+.22,nt-.02,v[:,2])*sst(nb-.15,nb+.05,v[:,2])*(s.hw>.5)*(1-s.loose)*sst(c[0,1]+3.2,c[0,1]+2.2,v[:,1])
    s.jaws(q(base=.55,evil=.9,good=.5),q(base=(.95,.38),evil=(1.2,.5),good=(1.1,.42)))
    s.relax();s.skin(.014,.17,s.pad);s.skin(.010,.45,np.clip(s.hw+s.lw-s.pad,0,1)*.7);return s
def bear(m,n='bear'):
    s=Body(n,m,11,16,hs=.15,ls=.17,fine=dict(base=(-6.9,51.9,2.1,2.5,.053),evil=(-6.9,51.8,2.1,2.5,.053),good=(-6.9,52.1,2.3,2.7,.053)));g=lambda **k:k.get(m,k['base']);pg=n=='polar' and m=='good'
    x,y,z=np.abs(s.V[:,0]),s.V[:,1],s.V[:,2]                             # the original's fangs are spikes of skin: melted away, real teeth follow
    q=np.zeros(len(x))
    for c,r in g(base=[((.72,-9.85,51.15),(.55,.6,.5)),((.62,-9.2,50.65),(.6,.6,.5))],evil=[((.68,-9.65,51.0),(.5,.55,.95)),((.6,-9.5,51.1),(.5,.8,.5))],good=[((.75,-9.4,51.25),(.55,.5,.35)),((.7,-8.9,50.55),(.7,.5,.35))]): q=np.maximum(q,np.exp(-(np.linalg.norm(np.c_[x-c[0],y-c[1],z-c[2]]/r,axis=1)/1.05)**6))
    s.smooth(q*.9*(s.hw>.3),500)
    ex,ez=g(base=(1.10,53.30),evil=(1.10,53.20),good=(1.24,53.45));nt,nb,nw=g(base=(52.92,52.02,.64),evil=(52.62,51.82,.62),good=(53.0 if not pg else 53.1,52.02 if not pg else 52.15,.74));nx,nz=g(base=(.29,52.42),evil=(.28,52.14),good=(.33,52.42 if not pg else 52.55));lz=g(base=51.42,evil=51.42,good=51.52)
    # skull: brow, hollows, cheekbones, muzzle ridge and sides
    s.dome((ex+.05,ez+.72),(.95,1.3,.38),g(base=.24,evil=.42,good=.12));s.dome((0,ez+.75),(.32,1.2,.7),g(base=-.10,evil=-.20,good=-.04),False);s.dome((ex,ez-.02),(.62,.95,.42),-.24);s.dome((ex+.95,ez-.95),(.85,1.2,.55),.20);s.dome((0,(ez+nt)/2+.1),(.42,1.1,.35),.10,False)
    s.dome((ex-.25,ez-.85),(.35,.8,.45),-.12);s.push()
    s.eye((ex,ez),g(base=.40,evil=.40,good=.45),g(base=.50,evil=.40,good=.60),g(base=.40,evil=.28,good=.46),tilt=g(base=8,evil=22,good=2),fold=g(base=1.1,evil=1.4,good=.9),sink=g(base=.78,evil=.72,good=.84))
    for a,b in((.52,.055),(.74,.045),(1.0,.035)): s.line([(ex-.50,ez-a*.75),(ex-.02,ez-a),(ex+.5,ez-a*.62)],.07,b*g(base=1,evil=1.5,good=.7),wob=.025)
    s.line([(ex-.42,ez-.16),(ex-.56,ez-.5),(ex-.62,ez-.95)],.10,.075);s.line([(ex+.42,ez+.10),(ex+.70,ez+.22),(ex+.98,ez+.42)],.08,.055);s.push()
    # nose leather: a broad pad with wings, comma nostrils, groove down to the lip
    h=nt-nb;s.dome((0,(nt+nb)/2+.1),(nw*.85,.6,h*.5),.13,False);s.push()
    w=lambda t:nw*np.sqrt(max(1-abs(2*t-.86)**2.4*.80,.04));out=[(0,nt+.03)]+[(w(t),nt-t*h) for t in(.05,.22,.45,.68,.88)]+[(.10,nb)]
    def pad(o=0.,e=.05):
        v=s.V;t=np.clip((nt+o-v[:,2])/(h+2*o),0,1);u=np.linspace(0,1,40);W_=np.interp(t,u,[w(a) for a in u])+o;yf=v[(s.hw>.5)&(v[:,2]>nb),1].min();return sst(e,-e,np.abs(v[:,0])-W_)*sst(nt+o+e,nt+o-e,v[:,2])*sst(nb-o-e,nb-o+e,v[:,2])*(s.hw>.5)*sst(yf+1.25,yf+.95,v[:,1])
    a=pad();s.h+=.085*a-.055*(pad(.11)-a).clip(0,1);s.cav=np.maximum(s.cav,.8*(pad(.08)-a).clip(0,1));s.push();s.pit((nx,nz),(.155*nw/.64,.4,.13),.34,.36,to=(-.10,1.,.30));s.line([(nx+.06,nz-.06),(nx+.24,nz-.02),(nx+.31,nz+.15)],.07,.065)
    s.line([(0,nz+.20),(0,nb),(0,(nb+lz)/2),(0,lz+.06)],.085,.10,mir=False);s.push()
    # whisker pads, loose upper lip, chin
    s.dome((.62,(nb+lz)/2+.05),(.48,.8,.34),.13);s.dome((.95,-9.0,51.5),(.45,.8,.35),.10);s.push()
    U=g(base=[(0,-10.1,51.42),(.55,-10.0,51.40),(.95,-9.6,51.27),(1.2,-9.0,51.17),(1.42,-8.3,51.02)],evil=[(0,-9.85,51.42),(.5,-9.75,51.42),(.85,-9.4,51.24),(1.15,-9.0,51.17),(1.5,-8.4,51.02)],good=[(0,-9.65,51.52),(.6,-9.55,51.46),(1.05,-9.3,51.27),(1.4,-8.8,51.12),(1.65,-8.3,51.0)])
    D=g(base=[(0,-9.5,50.36),(.55,-9.35,50.40),(.95,-9.0,50.42),(1.25,-8.5,50.42),(1.5,-7.9,50.5)],evil=[(0,-10.0,50.45),(.6,-9.85,50.42),(1.05,-9.5,50.42),(1.35,-9.0,50.42),(1.6,-8.3,50.46)],good=[(0,-9.05,50.45),(.6,-8.95,50.45),(1.1,-8.75,50.42),(1.4,-8.4,50.42),(1.65,-7.9,50.5)])
    sn=lambda P_:[tuple(s.V[s.kd.query(np.array(a))[1]]*(1 if a[0] else 0,1,1)) for a in P_];U_,D_=sn(U),sn(D)
    s.line(U_,.10,-.055,ridge=0);s.line([(a,b,c+.22) for a,b,c in U_],.08,.05);s.line(D_,.11,-.06,ridge=0);s.line([(a,b,c-.26) for a,b,c in D_],.09,.055)
    for r_ in range(3):
        for k in range(5): s.dome((.34+.16*k+.05*(r_%2),lz+.36-.13*r_-.03*k),(.045,.3,.04),-.035)
    s.push()
    # snarl folds on the bridge, forehead
    r=np.random.default_rng(6);K_=6 if m=='evil' else 3
    for k in range(K_):
        c=nt+.18+(ez-.05-nt)*(k+.5)/K_;b=.50+.05*k;s.line([(-b,c+r.uniform(.02,.12)),(0,c-r.uniform(0,.05)),(b,c+r.uniform(.02,.12))],.08,(.075 if m=='evil' else .030),ridge=.45,mir=False,wob=.03)
    for k,a in enumerate((.35,.62,.92)): s.line([(.16+.05*k,ez+.2+a*.4),(.24+.08*k,ez+.7+a*.5),(.42+.14*k,ez+1.3+a*.4)],.09,.055*g(base=1,evil=1.8,good=.5),wob=.03)
    if m=='evil':
        for a in(0,.24,.48): s.line([(.72+a*.4,nt+.05+a),(.90+a*.4,nt-.30+a),(.98+a*.5,nt-.65+a)],.10,.055,wob=.02)
    s.push()
    s.mouth([(a,b+.03,c) for a,b,c in U_],[(a,b+.03,c) for a,b,c in D_],16,11,n=(7,7),inset=.20,h=(g(base=.30,evil=.34,good=.27),g(base=.17,evil=.19,good=.15)),w=.215,fang=(3,g(base=1.9,evil=2.7,good=1.4)),fang_lo=(3,g(base=2.4,evil=3.4,good=1.8)),depth=1.6,drop=.03,tongue=(.62,.26))
    # ears: rolled rim round a deep hollow
    if m=='evil': s.line([(2.25,54.6),(2.7,55.2),(3.5,55.75),(4.25,56.1)],.14,-.10,ridge=0);s.line([(2.7,54.3),(3.3,54.7),(3.9,55.4)],.14,-.08,ridge=0);s.dome((3.1,54.95),(.45,.8,.40),-.22);s.line([(2.75,54.75),(3.2,55.1),(3.7,55.55)],.12,.09)
    else: a,b=g(base=(2.80,54.5),good=(3.95,54.15) if not pg else (3.62,54.6));t=g(base=1.,good=1.3 if not pg else 1.05);s.line([(a-.42*t,b-.45*t),(a-.55*t,b+.1*t),(a-.30*t,b+.62*t),(a+.22*t,b+.72*t),(a+.56*t,b+.30*t),(a+.52*t,b-.32*t)],.15,-.10,ridge=0);s.dome((a,b),(.36*t,.7,.42*t),-.24)
    s.push();s.paw('claw',claw=g(base=(3.0,.72,.34),evil=(3.9,.76,.40),good=(2.5,.68,.32)),fat=1.1,wr=.25,thick=.05)
    s.pad=pad(.02,.04)
    s.relax();s.skin(.008,.09,s.pad);s.skin(.006,.28,np.clip(s.hw+s.lw-s.pad,0,1)*.7);return s
def polar(m): return bear(m,'polar')
def rhino(m):
    q=lambda **k:k.get(m,k['base']);evil=m=='evil'
    s=Body('rhino',m,12,22,hs=.18,ls=.20,fe=(.075,2.3),feet=(41,44),keep=True,fine=dict(base=(-7.,41.8,4.2,2.6,.095),evil=(-7.,41.8,5.,3.,.095),good=(-7.,41.8,6.6,2.6,.10)))
    ex,ey,ez=q(base=(3.65,-5.9,45.75),evil=(2.6,-7.45,45.75),good=(4.0,-5.3,47.1));L=lambda pts,w,d,**k:s.line(pts,w,d,side=1,**k);fo=q(base=1.,evil=1.5,good=.75)
    i=s.kd.query((ex,ey,ez))[1];e0=s.V[i]*(np.sign(s.V[i,0]),1,1)
    x,y,z=np.abs(s.V[:,0]),s.V[:,1],s.V[:,2];Y,Z=q(base=([-12.4,-11.4,-10.2,-9.8,-7.6],[44.3,45.1,45.75,46.2,47.5]),evil=([-15.,-13.,-11.8,-11.2,-9.],[43.4,45.2,46.0,46.5,47.35]),good=([-13.4,-11.5,-10.6,-8.,-7.7],[46.2,47.6,47.5,48.2,48.4]))
    b=z-np.interp(y,Y,Z);b=np.where(y<Y[0],z-Z[0]+np.maximum(Y[0]-y,0)*.0+.2,b);X=q(base=1.75,evil=2.1,good=1.7);cn=(s.hw>.5)*(y<Y[-1]+.25)*sst(X+.35,X,x);s.horn=cn*sst(-.05,.22,b)
    tk=(s.hw>.5)*(y<-7.2)*(z<41.3)*sst(2.35,2.6,x)*(s.jw<.3)*sst(-.1,.1,-(z-41.2)) if evil else 0*x
    # horns: thick rough collar, bundled fibres that follow the curve, worn rings
    s.h+=cn*.16*np.exp(-((b+.22)/.26)**2)*(1+.5*noise(s.V,.35,31,2));ax=noise(np.c_[s.V[:,0]*3.2,(y+z*.0)*.35,b*.22],.5,32,3);s.h+=s.horn*(.055*ax+.03*noise(np.c_[s.V[:,0]*7,y*.7,b*.4],.5,33,2)-.05*np.exp(-((b%1.15-.5)/.10)**2)*sst(3.2,.6,b));s.cav=np.maximum(s.cav,s.horn*np.clip(-ax*1.6,0,1)*.7);s.push()
    s.dome((ey-.2,ez+1.35),(1.6,1.4,.6),q(base=.42,evil=.60,good=.34),side=1);s.dome((ey+1.9,ez+.6),(1.0,.9,.9),-.26,side=1);s.dome((ey+.2,ez-1.7),(1.5,1.6,.55),.28,side=1);s.dome((ey+2.6,ez-2.6),(1.5,1.8,1.7),.26,side=1);s.dome((ey-2.6,ez-1.4),(1.4,1.3,.9),-.20,side=1);s.push()
    i=s.kd.query((ex,ey,ez))[1];s.eye(tuple(s.V[i]*(np.sign(s.V[i,0]),1,1)),q(base=.70,evil=.72,good=.76),q(base=.44,evil=.34,good=.54),q(base=.36,evil=.26,good=.44),tilt=q(base=-8,evil=-22,good=-4),fold=q(base=1.2,evil=1.5,good=1.),sink=q(base=.84,evil=.78,good=.88),side=True,look=(.95,-.30,.08))
    # hide in rings round the eye
    for k,a in enumerate((.78,1.12,1.50,1.95,2.45)):
        L([(ey-a*.95,ez-a*.42),(ey-.1,ez-a*.86),(ey+a*1.0,ez-a*.40)],.12,.105*fo*(1-.10*k),wob=.05);L([(ey-a*.95,ez+a*.30),(ey-.1,ez+a*.82),(ey+a*1.05,ez+a*.34)],.12,.095*fo*(1-.12*k),wob=.05)
    L([(ey-.68,ez-.10),(ey-1.1,ez-.42),(ey-1.5,ez-1.0)],.15,.12);s.push()
    # nostrils: long commas on the sides, heavy lips, the pointed upper lip
    ny,nz=q(base=(-10.75,41.65),evil=(-12.0,42.2),good=(-11.6,41.5));s.dome((ny+.1,nz+.55),(1.0,1.1,.5),.24,side=1);s.dome((0,ny-.4,nz-.7),(1.1,1.2,.7),.20,False);s.push()
    s.pit((ny,nz),(.62,q(base=.62,evil=.70,good=.66),q(base=.34,evil=.40,good=.33)),.80,.42,to=(-.85,.45,.10),side=1);L([(ny+.45,nz+.20),(ny+1.0,nz+.05),(ny+1.35,nz-.45)],.17,.15);L([(ny-.65,nz+.45),(ny+.1,nz+.78),(ny+.95,nz+.62)],.15,.10);s.push()
    U=q(base=[(0,-11.6,40.2),(1.5,-11.35,40.15),(2.5,-10.75,40.15),(3.05,-9.9,40.15),(3.4,-8.9,40.35)],evil=[(0,-13.2,41.1),(1.5,-12.95,40.6),(2.6,-12.4,40.75),(3.2,-11.7,41.0),(3.9,-8.0,42.1)],good=[(0,-11.8,39.9),(1.8,-11.45,39.9),(3.0,-10.6,40.0),(3.8,-9.4,40.0),(4.1,-8.2,40.15)])
    D=q(base=[(0,-10.45,40.2),(1.5,-10.3,40.25),(2.3,-9.7,40.3),(2.75,-8.9,40.35),(3.3,-8.2,40.7)],evil=[(0,-11.6,38.55),(1.4,-11.4,38.6),(2.2,-10.6,39.2),(2.6,-9.6,39.8),(2.95,-8.8,40.3)],good=[(0,-9.9,39.95),(1.6,-9.7,39.98),(2.5,-9.2,40.02),(3.1,-8.5,40.15),(3.6,-7.8,40.35)])
    sn=lambda P_:[tuple(s.V[s.kd.query(np.array(a))[1]]*(1 if a[0] else 0,1,1)) for a in P_];U_,D_=sn(U),sn(D)
    s.line(U_,.18,-.10,ridge=0);s.line([(a,b,c+.42) for a,b,c in U_],.14,.10,wob=.04);s.line(D_,.18,-.10,ridge=0);s.line([(a,b,c-.46) for a,b,c in D_],.14,.09,wob=.04)
    for a in range(11): u=.18+a*.29;c=np.array(U_);t=np.interp(u,c[:,0],np.arange(len(c)));w=np.array([np.interp(t,np.arange(len(c)),c[:,j]) for j in range(3)]);s.line([tuple(w+(0,0,.18)),tuple(w*(1.02,1,1)+(0,0,.62+.3*((a*7)%5)/5))],.075,.055,wob=.04)
    yc,zc=q(base=(-8.0,41.2),evil=(-7.3,42.2),good=(-7.4,41.2))
    for a in(0,.42,.88,1.4): L([(yc+a,zc+1.0+a*.3),(yc+.32+a,zc+.1),(yc+.1+a,zc-.9-a*.2)],.16,.12*fo,wob=.06)
    s.push()
    # bridge folds behind the horns, forehead, jaw
    r=np.random.default_rng(8);top=Y[-1]+.35
    for k in range(6 if evil else 4): a=np.interp(top+k*.62,np.linspace(-9,-2,8),[s.at((0,0),w=99.)[2]*0+v for v in np.linspace(47.3,51.5,8)]);L([(top+k*.62,ez+2.6+.18*k),(top+k*.62-.25,ez+1.9),(top+k*.62-.1,ez+1.2)],.15,.10*fo,wob=.06)
    for a in(.0,.55,1.15): L([(ny+1.7+a,nz+2.4),(ny+2.0+a,nz+1.5),(ny+1.9+a,nz+.5)],.15,.09*fo,wob=.07)
    s.push()
    # ears: thick rim, hollow, ribs
    a,b,r_=q(base=((4.2,49.2),(7.5,52.4),.75),evil=((3.0,49.0),(5.2,51.9),.55),good=((4.2,50.7),(6.5,54.0),.75));a,b=np.array(a),np.array(b);t=(b-a)/np.linalg.norm(b-a);u=np.array((-t[1],t[0]));s.dome(tuple(a*.55+b*.45),(1.1,1.4,1.1),-.20);s.push()
    for o in(-1,1): s.line([tuple(a+t*.3+u*o*r_*.7),tuple((a+b)/2+u*o*r_*.95),tuple(b-t*.35+u*o*r_*.18)],.16,-.12,ridge=0)
    for o in(-.35,.1,.45): s.line([tuple(a+t*.7+u*o*r_*.6),tuple((a+b)/2+u*o*r_),tuple(b-t*1.0+u*o*r_*.5)],.09,.05,wob=.03)
    s.push()
    s.mouth(U_,D_,22,12,n=(6,6),inset=q(base=1.35,evil=1.2,good=1.4),h=(q(base=.42,evil=.55,good=.42),q(base=.36,evil=.44,good=.36)),w=.62,fang=(9,1.),fang_lo=(9,1.),depth=.8,drop=.05,tongue=(1.2,.36))
    s.paw('nail',fat=1.1,wr=1.1,thick=.05);s.nails((-46,0,46),(1.05,.85),z=.80,h=.24)
    s.tusk=tk;s.pad=0*x;s.relax();s.skin(.014,.42,np.clip(s.hw+s.lw-s.horn-s.hard-tk,0,1));return s
def tortoise(m):
    q=lambda **k:k.get(m,k['base']);evil=m=='evil';fo=q(base=1.,evil=1.5,good=.75)
    s=Body('tortoise',m,12,22,hs=.17,ls=.21,keep=True,fe=(.085,2.4),fine=dict(base=(-9.,44.2,3.3,2.2,.09),evil=(-9.,43.8,4.3,2.6,.095),good=(-8.5,44.,3.4,2.4,.09)))
    e=np.array(s.C.eye(m)[0][0])[[0,2,1]]*1.;e[0]=abs(e[0]);sk=np.flatnonzero((s.loose<.5)&(s.hw>.5));j=sk[np.argmin(np.linalg.norm(s.V[sk]*(1,1,1)-e,axis=1))];p=s.V[j]*(np.sign(s.V[j,0]),1,1);ey,ez=p[1],p[2]
    L=lambda pts,w,d,**k:s.line(pts,w,d,side=1,**k)
    d=np.minimum(np.linalg.norm(s.V-p,axis=1),np.linalg.norm(s.V-p*(-1,1,1),axis=1));s.smooth(np.exp(-(d/2.9)**4)*.9*(s.hw>.5)*(1-s.loose),320)      # the empty socket fills with a heavy, folded lid
    j=sk[np.argmin(np.linalg.norm(s.V[sk]-p,axis=1))];s.dome(tuple(s.V[j]*(np.sign(s.V[j,0]),1,1)),(2.1,2.1,1.8),q(base=.75,evil=.55,good=.80));s.push()
    s.dome((ey-.2,ez+2.0),(2.1,1.5,.7),q(base=.14,evil=.50,good=.08),side=1);s.push()
    j=sk[np.argmin(np.linalg.norm(s.V[sk]-p,axis=1))];s.eye(tuple(s.V[j]*(np.sign(s.V[j,0]),1,1)),q(base=1.0,evil=1.0,good=1.12),q(base=.42,evil=.30,good=.58),q(base=.40,evil=.28,good=.48),tilt=q(base=6,evil=-20,good=0),fold=q(base=1.4,evil=1.6,good=1.1),sink=q(base=.76,evil=.72,good=.80),side=True,look=(.75,-.45,.05))
    for k,a in enumerate((.98,1.24,1.52,1.84)):
        L([(ey-a*.95,ez-a*.40),(ey,ez-a*.92),(ey+a*1.0,ez-a*.40)],.10,.10*fo*(1-.10*k),wob=.04);L([(ey-a*.95,ez+a*.34),(ey,ez+a*.92),(ey+a*1.0,ez+a*.34)],.10,.09*fo*(1-.12*k),wob=.04)
    s.push()
    # beak: hard edge over the mouth, small nostrils high in front, folds at the corner
    U=q(base=[(0,43.95),(1.1,43.85),(2.0,43.62),(2.7,43.35)],evil=[(0,44.0),(1.4,44.15),(2.5,44.0),(3.3,43.7)],good=[(0,43.15),(1.2,43.12),(2.1,43.02),(2.7,42.8)]);nx,nz=q(base=(.52,45.35),evil=(.62,45.5),good=(.62,45.6))
    s.dome((nx,nz+.12),(.55,.8,.36),.14);s.push();s.pit((nx,nz),(.20,.5,.17),.42,.40,to=(.15,1.,.10));s.line([(0,nz+.5),(0,nz-.4),(0,U[0][1]+.35)],.12,.08,mir=False)
    s.line([(a,b+.12) for a,b in U],.13,-.10,ridge=0);s.line([(a,b+.42) for a,b in U],.10,.09,wob=.02);a,b=U[-1];s.line([(a+.1,b+.5),(a+.38,b),(a+.25,b-.6)],.15,.13)
    for k in range(4 if evil else 2): s.line([(-.9-.1*k,nz+.75+.42*k),(0,nz+.70+.42*k),(.9+.1*k,nz+.75+.42*k)],.12,.08*fo,mir=False,wob=.06)
    s.push()
    # the original's flat tooth plates step back behind real teeth
    W=s.W.toarray();A={}
    for t in s.parts:
        if s.hw[t].mean()+s.jw[t].mean()<.4 or np.ptp(s.O_V['base'][t,0])<2.4: continue
        A['L' if W[t][:,s.tree(s.jaw)].sum(1).mean()>.5 else 'U']=t
    arc={}
    for nm,t in A.items():
        v=s.V[t];xm=np.abs(v[:,0]).max();o=[]
        for f in(0,.35,.65,.88):
            k=np.abs(np.abs(v[:,0])-f*xm)<.09*xm;y=v[k,1].min();z=v[k&(v[:,1]<y+.5),2];o.append((f*xm,y-.10,z.min()+q(base=.50,evil=.62,good=.50)*.98 if nm=='U' else z.min()+.12))
        arc[nm]=o;c=v.mean(0);s.V[t]=c+(v-c)*(.80,.80,.55)+(0,.42,.12 if nm=='U' else -.12)
    s.upd();s.mouth(arc['U'],arc['L'],12,22,n=(6,6),inset=.06,h=(q(base=.50,evil=.62,good=.50),q(base=.40,evil=.50,good=.40)),w=.52,fang=(3,q(base=1.05,evil=1.5,good=1.)),fang_lo=(3,q(base=1.1,evil=1.7,good=1.)),depth=.6,drop=0.,tongue=(.95,.34))
    s.paw('none',fat=1.0,wr=1.2,thick=0.);s.horn=s.loose*(s.hw+s.jw>.5);s.pad=0*s.hw
    s.relax();s.skin(.016,.40,np.clip(s.hw+s.lw-s.loose,0,1));return s
EQ=dict(                                                             # nostril (y,z), upper and lower tooth lines, corner of the lips
 horse=dict(base=dict(n=(-10.25,49.0),up=[(0,-10.2,47.45),(.8,-9.9,47.45),(1.25,-9.2,47.65),(1.45,-8.4,48.4)],lo=[(0,-9.45,47.35),(.75,-9.15,47.5),(1.15,-8.5,48.0),(1.4,-7.8,48.5)],c=(-6.0,49.7)),
  evil=dict(n=(-10.05,49.2),up=[(0,-9.85,47.35),(.9,-9.6,47.35),(1.4,-9.0,47.75),(1.6,-8.2,48.45)],lo=[(0,-8.85,46.45),(.8,-8.6,46.55),(1.3,-8.0,46.95),(1.5,-7.3,47.4)],c=(-6.3,49.9)),
  good=dict(n=(-10.25,49.0),up=[(0,-10.2,47.45),(.8,-9.9,47.45),(1.2,-9.2,47.65),(1.3,-8.4,48.4)],lo=[(0,-9.45,47.35),(.75,-9.15,47.5),(1.1,-8.5,48.0),(1.3,-7.8,48.5)],c=(-6.0,49.7))),
 zebra=dict(base=dict(n=(-10.1,47.8),up=[(0,-10.0,45.95),(.7,-9.7,45.85),(1.1,-9.1,45.85),(1.3,-8.3,46.35)],lo=[(0,-8.85,45.95),(.7,-8.55,46.1),(1.1,-7.9,46.6),(1.35,-7.2,47.15)],c=(-5.8,48.4)),
  evil=dict(n=(-10.1,48.9),up=[(0,-9.95,46.6),(.9,-9.65,46.5),(1.4,-9.0,46.4),(1.6,-8.2,46.6)],lo=[(0,-8.95,45.75),(.5,-8.65,46.1),(.8,-7.9,46.65),(1.0,-7.2,47.1)],c=(-5.8,48.4)),
  good=dict(n=(-9.55,48.0),up=[(0,-9.5,46.65),(.6,-9.2,46.5),(1.,-8.6,46.35),(1.2,-7.9,46.65)],lo=[(0,-8.3,45.95),(.6,-8.0,46.35),(.95,-7.5,46.75),(1.15,-6.9,47.2)],c=(-5.8,48.5))))
def equine(n,m):
    q=lambda **k:k.get(m,k['base']);evil=m=='evil';fo=q(base=1.,evil=1.6,good=.8);D=EQ[n];d_=D[m];ny,nz=d_['n']
    s=Body(n,m,12,22,hs=.135,ls=.15,keep=True,fe=(.08,1.7),fine={k:(-7.4,v['n'][1]-1.6,2.6,2.6,.075) for k,v in D.items()},feet=(41,44))
    e=np.array(s.C.eye(m)[0][0])[[0,2,1]]*1.;e[0]=abs(e[0]);sk=np.flatnonzero((s.loose<.5)&(s.hw>.5));near=lambda p:s.V[sk[np.argmin(np.linalg.norm(s.V[sk]-p,axis=1))]]*1.
    p=near(e);ey,ez=p[1],p[2];d=np.minimum(np.linalg.norm(s.V-p,axis=1),np.linalg.norm(s.V-p*(-1,1,1),axis=1));s.smooth(np.exp(-(d/1.6)**4)*.85*(s.hw>.5)*(1-s.loose),90)
    E=np.array((ey,ez));T=np.array((ny,nz))-E;ln=np.linalg.norm(T);T/=ln;U=np.array((T[1],-T[0]))                                  # along the face, and square to it towards the bridge
    G=lambda t,o:tuple(E+T*t*ln+U*o);L=lambda pts,w,d,**k:s.line([G(*a) for a in pts],w,d,side=1,**k);B=lambda t,o,r,h:s.dome(G(t,o),r,h,side=1)
    # skull: brow bone, hollow above it, cheek crest, flat chewing muscle, long nasal bone, soft hollow before the nostril
    B(-.02,.85,(.9,1.1,.42),q(base=.24,evil=.30,good=.20));B(-.24,.75,(.8,.65,.65),-.24);B(.10,-1.15,(1.1,1.1,.42),.17);B(.42,-1.0,(1.0,1.5,.36),.17);B(-.12,-2.4,(1.2,1.5,1.5),.24);B(.55,.05,(.9,1.5,.6),-.15);B(.74,.55,(.8,.9,.4),-.08);s.push()
    if evil: s.smooth(np.exp(-(np.linalg.norm((np.abs(s.V)-(1.6,0,0))*(1,0,0)+(s.V-(0,*G(.02,1.0)))*(0,1,1),axis=1)/1.7)**4)*.7*(s.hw>.5)*(1-s.loose),45)
    s.eye(tuple(near(p)*(np.sign(p[0]) or 1,1,1)),q(base=.74,evil=.70,good=.80),q(base=.56,evil=.36,good=.62),q(base=.42,evil=.30,good=.46),tilt=q(base=-14,evil=-30,good=-10),fold=q(base=1.1,evil=1.4,good=1.),sink=q(base=.80,evil=.76,good=.82),side=True,look=(.93,-.33,.12))
    Y=lambda pts,w,d,**k:s.line([(ey+a,ez+b) for a,b in pts],w,d,side=1,**k)
    for a,b in((.62,.09),(.86,.07),(1.10,.05)): Y([(-.8,-a*.72),(0,-a),(.85,-a*.5)],.08,b*fo,wob=.03)
    for a,b in((.82,.10),(1.08,.07)): Y([(-.95,a*.45),(-.1,a),(1.0,a*.62)],.09,b*fo,wob=.03)
    Y([(-.72,-.22),(-1.05,-.55),(-1.35,-1.05)],.13,.09)
    if evil: Y([(-1.2,.35),(-.4,.95),(.9,1.0)],.26,-.12,ridge=0)
    s.push()
    # nostril: a long comma with a raised wing, wrinkles behind it
    s.dome((ny+.15,nz+.35),(.8,.85,.5),.15,side=1);s.push();s.pit((ny,nz),(.8,q(base=.33,evil=.42,good=.33),q(base=.46,evil=.52,good=.44)),.60,.45,to=(-.72,.66,.1),side=1);N_=lambda pts,w,d,**k:s.line([(ny+a,nz+b) for a,b in pts],w,d,side=1,**k)
    N_([(-.05,.62),(.42,.45),(.62,-.05),(.40,-.55)],.13,.10)
    for a in(.0,.34,.70): N_([(.75+a,.75),(1.02+a,.1),(.92+a,-.6)],.10,.055*fo,wob=.05)
    # lips: full rims, the fold at the corner, a groove under the nose, whisker bumps on the chin
    u=np.array(d_['up'])[1:];cy,cz=d_['c'];up=[(b,c) for _,b,c in u]
    s.line([(a,b+.30) for a,b in up],.17,-.09,side=1,ridge=0);s.line([(a,b+.62) for a,b in up],.13,.07,side=1);s.line([(cy-1.0,cz-.5),(cy-.3,cz+.05),(cy+.15,cz-.05)],.15,.10,side=1);s.line([(cy-.75,cz+.65),(cy+.25,cz+.35),(cy+.40,cz-.65)],.15,.11*fo,side=1,wob=.04)
    s.line([(0,nz+.5),(0,nz-.4),(0,d_['up'][0][2]+.35)],.13,.07,mir=False);s.push()
    k=s.hw*np.exp(-(np.linalg.norm((s.V-(0,ny+.5,d_['up'][0][2]-.2))/(1.7,1.6,1.3),axis=1))**4);s.h+=k*.022*np.maximum(noise(s.V,.30,33,1),0)*2;s.push()
    for t in(range(6) if evil else range(3)): L([(.30+.105*t if evil else .72+.08*t,1.5),(.28+.105*t if evil else .70+.08*t,.55)],.13,(.10 if evil else .05)*fo,wob=.08)
    # veins over cheek and nose
    for pts in([(.18,-1.4),(.36,-1.75),(.55,-1.45),(.72,-1.0)],[(.36,-1.75),(.30,-2.4),(.22,-3.0)],[(.30,.9),(.48,.55),(.66,.25)]): L(pts,.10,-.06*q(base=1,evil=1.4,good=.8),ridge=0,wob=.07)
    s.push()
    # ears: hollow with a rolled rim and ribs
    w=np.asarray(s.W[:,[14,15]].sum(1)).ravel()
    for sg in(1,-1):
        i=np.flatnonzero((w>.6)&(s.V[:,0]*sg>0));v=s.V[i];r0=s.bw[14 if s.bw[14,0]*sg>0 else 15];ax=nrm(v[np.argmax(np.linalg.norm(v-r0,axis=1))]-r0);t=(v-r0)@ax;lt=t.max();op=np.array((0,-1.,0));op=nrm(op-ax*(op@ax));fr=s.N[i]@op;sd=nrm(np.cross(ax,op));x=(v-r0-t[:,None]*ax)@sd;hx=np.interp(t,np.linspace(0,lt,12),[max(np.abs(x[np.abs(t-a)<lt*.1]).max() if (np.abs(t-a)<lt*.1).any() else .3,.12) for a in np.linspace(0,lt,12)]);x/=hx
        f=sst(.1,.6,fr)*sst(0,.25,t/lt);s.h[i]+=f*(-.16*np.clip(1-x**2,0,1)*np.sqrt(np.clip(1-t/lt,0,1))+.05*np.cos(x*9)*np.clip(1-np.abs(x),0,1));s.cav[i]=np.maximum(s.cav[i],f*np.clip(1-x**2,0,1)*.6)
    s.push()
    # the original's flat strip of teeth goes behind real ones
    for t in s.parts: v=s.V[t];c=v.mean(0);s.V[t]=c+(v-c)*(.5,.3,.3)+(0,1.1,.3)
    s.upd();hu,hl=(q(base=.34,evil=.95,good=.34),q(base=.32,evil=.62,good=.32)) if n=='horse' else (.32,.32);rs=0 if n=='horse' and evil else .22;d_=dict(d_,up=[(a*.92,b,c+rs) for a,b,c in d_['up']],lo=[(a*.92,b,c+(.14 if n=='horse' else .24)) for a,b,c in d_['lo']]);s.mouth(d_['up'],d_['lo'],22,12,n=(6,6),inset=.34 if rs else .22,follow=.97,h=(hu,hl),w=.42,fang=(4,1. if rs else 1.2),fang_lo=(4,1. if rs else 1.35),depth=1.3,drop=0.,tongue=(.85,.40,.32));s.tusk=0*s.hw
    # the unicorn's horn
    s.horn=0*s.hw
    if n=='horse' and m=='good':
        k=np.flatnonzero(s.hw>.5);a=s.V[k[np.argmax((s.V[k,2]-s.V[k,1])-9*(np.abs(s.V[k,0]-s.V[k,0].mean())>1.))]];b=np.array((a[0]*.3,-5.7,56.7));ax=nrm(a-b);v=s.V-b;t=v@ax;r=v-t[:,None]*ax;rr=np.linalg.norm(r,axis=1);lt=np.linalg.norm(a-b);sd=nrm(np.cross(ax,(1.,0,0)));an=np.arctan2(r@sd,r[:,0]);h_=(s.hw>.5)*sst(.10,.18,t/lt)*(rr<1.5*(1.15-t/lt)+.25)*(w<.3);s.horn=h_;s.h+=h_*(.075*np.abs(np.sin(an/2+t*2.1))-.04)*np.clip(1.25-t/lt,0,1);s.cav=np.maximum(s.cav,h_*.7*(1-np.abs(np.sin(an/2+t*2.1)))**3);s.push();print('horn',round(lt,1),int((h_>.5).sum()))
    s.smooth(np.clip(s.lw*1.8-.8,0,1)*.6*(np.abs(s.V[:,0])>11),14);s.paw('none',fat=.25,wr=0.);s.hoof(fat=.35,single=True,ring=.018,flare=.075)
    s.pad=np.clip(s.hw*sst(2.9,1.7,np.linalg.norm((s.V-(0,ny,nz-.9))*(.8,1,1),axis=1)),0,1)*(1-s.loose);s.relax();s.skin(.014,.16,s.pad*.8);s.skin(.008,.34,np.clip(s.hw-s.pad-s.horn,0,1)*.7);return s
def horse(m): return equine('horse',m)
def zebra(m): return equine('zebra',m)
def coat_equine(s,m,V,N,K):
    q=lambda **k:k.get(m,k['base']);n=s.n;x,y,z=np.abs(V[:,0]),V[:,1],V[:,2];n1,n2=noise(V,1.6,11,3),noise(V,.6,12,2);w=lambda b:np.asarray(s.W[:,b].sum(1)).ravel();er=w([14,15]);ear=er*sst(-.1,-.5,N[:,1])*.55;tl=w([45,46,47]);tr=np.clip(1-s.hw,0,1)
    bare=np.clip(np.maximum.reduce([s.pad*.85,ear,s.hard,s.horn,s.loose]),0,1);nk=np.clip(w([8,9,12,13]),0,1);man=nk*sst(.95,.45,x)*sst(.25,.6,N[:,1]*.8+N[:,2]*.6)*(1-er)*sst(-4.4,-3.2,y)*(1-s.horn);fet=sst(5.2,3.2,z)*(1-s.hard)*(1-s.hw)
    l=(.20*s.hw+.34*tr+q(base=1.9,evil=2.3,good=2.1)*(.62 if n=='zebra' else 1.)*man+.05*er+2.6*tl+(.8 if n=='horse' else .15)*fet)*(1+.3*n1)*q(base=1,evil=1.25,good=.95)
    P_=dict(horse=dict(base=('2a1a0c','0c0804',0),evil=('e0300c','6a0a04',1),good=('b08a1c','4a3408',0)),zebra=dict(base=('3a200c','120a04',0),evil=('e8b80c','8a4a04',1),good=('5a8ac0','24487c',0)))[n][m]
    return dict(bare=bare,len=np.maximum(l,.08),dir=lie(s,V,(0,-10.5,EQ[n][m]['n'][1])),lift=.09+(.42 if n=='zebra' else .20)*man,dens=1.1+.3*s.hw+.6*man,pal=P_,nail=dict(base='6a5c40',evil='3a1610' if n=='horse' else '241c14',good='7a7050')[m],sat=q(base=.92,evil=.90,good=.66 if n=='horse' else .8),tone=q(base=.86,evil=.98,good=.80))
coat_horse=coat_zebra=coat_equine
def sheep(m):
    q=lambda **k:k.get(m,k['base']);evil=m=='evil';good=m=='good';fo=q(base=1.,evil=1.8,good=.8)
    s=Body('sheep',m,12,22,hs=.155,ls=.17,keep=True,fe=(.08,1.9),fine=dict(base=(-8.6,42.0,2.4,2.6,.075),evil=(-9.6,42.8,3.6,2.6,.085),good=(-9.6,43.2,2.7,3.0,.08)),feet=(41,44))
    e=np.array(s.C.eye(m)[0][0])[[0,2,1]]*1.;e[0]=abs(e[0]);er=np.asarray(s.W[:,[14,15]].sum(1)).ravel();x=np.abs(s.V[:,0]);y,z=s.V[:,1],s.V[:,2]
    # horns: everything of the head beside or above the ears
    hz=q(base=(4.2,-5.6,2.6),evil=(4.2,-5.6,3.0),good=(4.6,-8.6,2.9));hn=(s.hw>.5)*(er<.25)*(s.loose<.5)*np.clip(sst(hz[0]-.9,hz[0]-.1,x)*((z>q(base=43.6,evil=46.0,good=44.6))|(x>hz[0]+1.2)),0,1)*(np.asarray(s.W[:,s.tree(22)].sum(1)).ravel()<.3);hn=np.maximum(hn,(s.hw>.5)*(er<.25)*sst(hz[2],hz[2]+.4,x)*sst(q(base=47.4,evil=48.8,good=48.9),q(base=47.9,evil=49.3,good=49.3),z)*sst(-5.6,-5.0,y));s.horn=hn
    sk=np.flatnonzero((s.loose<.5)&(s.hw>.5)&(hn<.2)&(er<.2));near=lambda p:s.V[sk[np.argmin(np.linalg.norm(s.V[sk]-p,axis=1))]]*1.
    p=near(e);d=np.minimum(np.linalg.norm(s.V-p,axis=1),np.linalg.norm(s.V-p*(-1,1,1),axis=1));s.smooth(np.exp(-(d/1.9)**4)*.9*(s.hw>.5)*(1-s.loose)*(1-hn),140);p=near(e);p[0]=abs(p[0]);ex,ey,ez=p
    s.dome((ex-.15,ey-.2,ez+1.0) if False else tuple(near(p+(-.1,-.1,1.05))*(1,1,1)),(1.3,1.2,.5),q(base=.24,evil=.42,good=.18));s.dome(tuple(near(p+(.25,.2,-1.4))),(1.2,1.4,.5),.18);s.push()
    s.eye(tuple(near(p)),q(base=.72,evil=.72,good=.82),q(base=.54,evil=.36,good=.62),q(base=.42,evil=.30,good=.46),tilt=q(base=4,evil=-18,good=0),fold=q(base=1.1,evil=1.4,good=1.),sink=q(base=.78,evil=.74,good=.82),side=True,look=(.80,-.58,.06))
    t_=np.array((.58,.80,0));P3=lambda a,b:tuple(near(p+t_*a+np.array((0,0,b))));C3=lambda pts,w,d_,**k:s.line([P3(*a) for a in pts],w,d_,**k)
    for a,b in((.62,.09),(.86,.07),(1.12,.05)): C3([(-.8,-a*.72),(0,-a),(.85,-a*.5)],.08,b*fo,wob=.03)
    for a,b in((.80,.10),(1.06,.07)): C3([(-.9,a*.5),(-.05,a),(.95,a*.55)],.09,b*fo,wob=.03)
    C3([(-.72,-.2),(-1.05,-.6),(-1.4,-1.3)],.13,.10);s.push()
    # nose: Y-shaped groove, slanting comma nostrils, split lip
    nz,nx,lz=q(base=(41.95,.52,40.62),evil=(42.75,.75,41.15),good=(43.0,.70,40.75));top=q(base=42.6,evil=43.6,good=43.9)
    s.dome((0,nz+.15),(nx*1.7,1.2,.62),.12,False);s.push();s.pit((nx,nz),(.34,.7,.20),.55,.42,to=(-.2,1.,.25));s.line([(nx-.18,nz-.30),(nx+.22,nz-.12),(nx+.46,nz+.28)],.12,.12)
    s.line([(0,nz+.25),(0,nz-.4),(0,lz+.05)],.15,.17,mir=False);s.line([(0,nz-.35),(nx*.8,nz-.5),(nx*1.7,nz-.25)],.12,.09);s.push()
    U=q(base=[(0,40.6),(.7,40.62),(1.3,40.7)],evil=[(0,41.1),(1.2,41.12),(2.5,41.3)],good=[(0,40.7),(.8,40.65),(1.6,40.7)])
    s.line([(a,b+.18) for a,b in U],.14,-.09,ridge=0);s.line([(a,b+.48) for a,b in U],.12,.07)
    rj=np.random.default_rng(6);K_=8 if evil else 4;zt=ez-.4
    for k in range(K_): a=top+.2+(zt-top)*(k+.5)/K_;w_=(1.9 if evil else 1.1)-.05*k;s.line([(-w_,a+rj.uniform(-.3,.1)),(-w_*.45,a+rj.uniform(0,.2)),(0,a-rj.uniform(0,.15)),(w_*.45,a+rj.uniform(0,.2)),(w_,a+rj.uniform(-.3,.1))],.16,(rj.uniform(.11,.17) if evil else .045)*q(base=1,evil=1,good=.7),ridge=.45,mir=False,wob=.12 if evil else .05)
    c=(q(base=(-9.0,42.2),evil=(-9.6,43.0),good=(-9.2,42.6)))
    for k in range(4 if evil else 3): s.line([(c[0]-.9+.62*k,c[1]+.9),(c[0]-.55+.62*k,c[1]+.2),(c[0]-.6+.62*k,c[1]-.4)],.15,.075*fo,side=1,wob=.07)
    s.push()
    # ears: hollow, rolled rim, ribs
    for sg in(1,-1):
        i=np.flatnonzero((er>.6)&(s.V[:,0]*sg>0));v=s.V[i];r0=s.bw[14 if s.bw[14,0]*sg>0 else 15];ax=nrm(v[np.argmax(np.linalg.norm(v-r0,axis=1))]-r0);t=(v-r0)@ax;lt=t.max();op=np.array((0,-1.,0));op=nrm(op-ax*(op@ax));fr=s.N[i]@op;sd=nrm(np.cross(ax,op));X=(v-r0-t[:,None]*ax)@sd;hx=np.interp(t,np.linspace(0,lt,12),[max(np.abs(X[np.abs(t-a)<lt*.1]).max() if (np.abs(t-a)<lt*.1).any() else .3,.12) for a in np.linspace(0,lt,12)]);X/=hx
        f=sst(.1,.6,fr)*sst(.1,.35,t/lt);s.h[i]+=f*(-.17*np.clip(1-X**2,0,1)*np.sqrt(np.clip(1-t/lt,0,1))+.05*np.cos(X*9)*np.clip(1-np.abs(X),0,1));s.cav[i]=np.maximum(s.cav[i],f*np.clip(1-X**2,0,1)*.6)
    s.push()
    # horns: deep growth ribs square to the curl. the curl is measured, distance from the root over the horn's own surface
    from scipy.sparse.csgraph import dijkstra;import scipy.sparse as sp
    for sg in(1,-1):
        i=np.flatnonzero((hn>.5)&(s.V[:,0]*sg>0))
        if len(i)<200: continue
        G_=s.L[i][:,i].tocoo();w_=np.linalg.norm(s.V[i][G_.row]-s.V[i][G_.col],axis=1);G_=sp.csr_matrix((w_,(G_.row,G_.col)),shape=(len(i),len(i)));src=np.flatnonzero(np.abs(s.V[i,0])<np.quantile(np.abs(s.V[i,0]),.02));g=dijkstra(G_,directed=False,indices=src,min_only=True);g[~np.isfinite(g)]=0
        k=np.full(len(s.V),0.);k[i]=g;mk=np.zeros(len(s.V));mk[i]=1
        for _ in range(12): k=np.where(mk>0,(s.L@k)/np.maximum(s.L@mk,1e-6),0)
        g=k[i];fr=np.clip(g/g.max(),0,1);ph=g*(5.2+3.2*fr)+1.1*noise(s.V[i],1.1,41,2);r=np.abs(np.sin(ph/1.0));s.h[i]+=hn[i]*((.115 if not evil else .17)*(1-.75*fr**3)*(r**.7-.62)+.03*noise(s.V[i],.35,43,2));s.cav[i]=np.maximum(s.cav[i],(1-r)**3*.8);s.horn[i]*=1
    s.push()
    c=np.array([s.at((a_,b_),w=.2) for a_,b_ in U]);s.lipU=np.concatenate([c,c*(-1,1,1)]);s.lipL=s.lipU+(0,.8,q(base=-1.1,evil=-3.4,good=-1.1))
    s.jaws(q(base=.62,evil=.95,good=.55),q(base=(.62,.34),evil=(1.0,.45),good=(.62,.34)))
    s.paw('none',fat=.25,wr=0.);s.hoof(cor=2.1,fat=.35,ring=.022,flare=.09)
    s.pad=np.clip(s.hw*sst(nx*2.3,nx*1.5,x)*sst(top+.15,top-.25,s.V[:,2])*sst(lz-.3,lz+.1,s.V[:,2])*(s.V[:,1]<(-10.2 if m=='base' else -11.2)),0,1)*(1-s.loose)
    s.relax();s.skin(.012,.14,s.pad);s.skin(.010 if not evil else .022,.32,np.clip(s.hw-s.pad-s.horn,0,1));return s
def coat_sheep(s,m,V,N,K):
    q=lambda **k:k.get(m,k['base']);x,y,z=np.abs(V[:,0]),V[:,1],V[:,2];n1,n2=noise(V,1.3,11,3),noise(V,.5,12,2);w=lambda b:np.asarray(s.W[:,b].sum(1)).ravel();er=w([14,15]);ear=er*sst(-.1,-.5,N[:,1])*.55
    lb=lambda r:w(s.tree(r));arm=np.clip(lb(26)+lb(33)+.35*(w([25,32])),0,1);leg=np.clip((lb(40)+lb(43))+w([39,42])*sst(15,11,z),0,1);tr=np.clip(1-s.hw,0,1)*(1-arm)*(1-leg);back=s.hw*(1-s.horn)*(1-er)*sst(-4.2,-2.6,y)
    bare=np.clip(np.maximum.reduce([s.pad,ear,s.hard,s.horn,s.loose]),0,1);wool=np.clip(tr+back,0,1)
    l=(.16*s.hw+.24*(arm+leg)+1.15*wool*(1+.5*n1)+.08*er)*q(base=1,evil=1.25,good=1.05)
    return dict(bare=bare,len=np.maximum(l,.08),dir=lie(s,V,(0,-11.5,42.)),lift=.10+.34*wool,dens=1.1+.3*s.hw,pal=dict(base=('a8781c','4a2c08',0),evil=('f0c010','a04004',1),good=('b0801c','4a2c06',0))[m],nail=q(base='6a5a3c',evil='17100c',good='8a6a1c'),curl=wool*q(base=1.,evil=.35,good=.8),sat=q(base=.90,evil=.88,good=.72),tone=q(base=.86,evil=1.0,good=.82))
MK=dict(                                                             # e eye, r ball, n nostril, my upper lip, lo lower lip (None: closed on the upper one)
 gorilla=dict(base=dict(e=(1.22,47.30),r=.52,n=(.72,45.0),my=[(0,42.02),(1.2,42.12),(2.3,42.32),(3.1,42.42)]),
  evil=dict(e=(1.24,47.0),r=.52,n=(.74,45.52),my=[(0,43.62),(1.2,43.62),(2.2,43.35),(3.1,42.85)],lo=[(0,41.75),(1.1,41.8),(2.1,41.85),(2.9,42.0)]),
  good=dict(e=(1.24,47.72),r=.56,n=(.72,45.0),my=[(0,42.15),(1.2,42.22),(2.3,42.5),(3.3,43.0)])),
 mandrill=dict(base=dict(e=(1.12,47.38),r=.46,n=(.50,44.55),my=[(0,41.72),(.8,41.85),(1.7,42.05),(2.6,42.28)]),
  evil=dict(e=(1.18,47.15),r=.46,n=(.52,44.95),my=[(0,42.72),(1.0,42.95),(2.0,43.2),(2.8,43.2)],lo=[(0,41.1),(1.0,41.25),(1.9,41.45),(2.6,41.75)]),
  good=dict(e=(1.50,47.45),r=.50,n=(.50,44.45),my=[(0,41.95),(.8,42.05),(1.5,42.4),(2.2,43.0)])),
 chimp=dict(base=dict(e=(.86,46.88),r=.56,n=(.30,45.22),my=[(0,41.95),(1.2,42.12),(2.2,42.3),(3.0,42.38)]),
  evil=dict(e=(1.05,45.82),r=.60,n=(.24,43.95),my=[(0,41.52),(1.0,41.48),(1.8,41.35),(2.4,41.1)]),
  good=dict(e=(.84,46.80),r=.52,n=(.31,45.24),my=[(0,42.12),(1.3,42.2),(2.4,42.32),(3.1,42.4)])))
def monkey(n,m):
    g=lambda **k:k.get(m,k['base']);D=MK[n][m];ex,ez=D['e'];nx,nz=D['n'];my=D['my'];evil=m=='evil';gor,man,chi=(n==a for a in('gorilla','mandrill','chimp'));fy=dict(gorilla=-4.6,mandrill=-2.6,chimp=-4.4)[n]
    s=Body(n,m,10,19,hs=.115,ls=.165,keep=not chi,fine={k:(fy,(v['e'][1]+v['n'][1])/2+.2,2.3,2.0,.055) for k,v in MK[n].items()});fo=g(base=1.,evil=1.5,good=.75);face=(s.hw>.5)*(1-s.loose)
    V=s.V;d=np.minimum(np.linalg.norm((V[:,[0,2]]-(ex,ez)),axis=1),np.linalg.norm((V[:,[0,2]]-(-ex,ez)),axis=1));s.smooth(np.exp(-(d/1.1)**4)*.8*face*(V[:,1]<fy+1.0),60)
    # brow bone with the furrow between, sockets, cheekbones, nose bridge, muzzle
    s.dome((ex,ez+.95),(1.2,1.5,.42),g(base=.34,evil=.30,good=.22) if not chi else g(base=.34,evil=.20,good=.24));s.dome((0,ez+.85),(.42,1.2,.45),g(base=-.08,evil=-.20,good=-.03),False);s.dome((ex,ez),(.85,1.2,.50),-.26 if not chi else -.32);s.dome((ex+.75,ez-1.05),(.9,1.3,.48),.20)
    s.dome((0,(ez+nz)/2+.1),(.42,1.1,.7),.14 if man else .20,False);s.dome((1.45,my[1][1]+1.45),(1.4,1.7,.95),g(base=.16,evil=.08,good=.18));s.push()
    s.eye((ex,ez),D['r'],g(base=.42 if not chi else .36,evil=.32,good=.52),g(base=.34,evil=.24,good=.40),tilt=g(base=-4,evil=22,good=-8),fold=g(base=1.,evil=1.3,good=.9),sink=g(base=.74,evil=.70,good=.80))
    for a,b in((.46,.085),(.68,.07),(.92,.055)): s.line([(ex-.60,ez-a*.72),(ex-.1,ez-a),(ex+.62,ez-a*.70)],.075,b*fo,wob=.025)
    s.line([(ex-.55,ez+.34),(ex,ez+.52),(ex+.62,ez+.30)],.09,.07);s.line([(ex-.60,ez-.12),(ex-.80,ez-.45),(ex-.92,ez-.95)],.10,.07)
    for a in(-.28,-.06,.16): s.line([(ex+.68,ez+a*.6),(ex+.95,ez+a*1.3),(ex+1.2,ez+a*2.2-.05)],.065,.055*fo,wob=.02)
    s.push()
    # nose
    if gor:                                                          # broad, two rings joined over the lip
        s.dome((nx+.05,nz+.05),(.95,1.0,.72),.18);s.push();s.pit((nx,nz),(.50,.7,.33),.72,.42,to=(-.10,1.,.32));s.line([(.12,nz+.95),(.75,nz+.88),(1.32,nz+.55),(1.52,nz-.05),(1.30,nz-.55)],.24,-.17,ridge=0);s.line([(.45,nz+1.30),(1.05,nz+1.18),(1.70,nz+.70),(1.92,nz-.05),(1.80,nz-.75)],.20,.15,wob=.03);s.line([(0,nz+.95),(0,nz+.3),(0,nz-.55)],.20,.13,mir=False)
    elif man:                                                        # long red ridge, pig-like tip, swollen ribs on both sides
        s.dome((0,nz+.55),(.75,1.0,.40),.14,False);s.push();s.pit((nx,nz),(.24,.6,.17),.48,.45,to=(-.1,1.,.3));s.line([(nx+.30,nz-.15),(nx+.42,nz+.12),(nx+.18,nz+.40)],.12,.10);s.line([(0,nz+.45),(0,nz-.35)],.12,.08,mir=False)
        R=g(base=[[(-7.4,45.25),(-5.6,45.9),(-4.1,46.7)],[(-7.5,44.95),(-5.6,45.35),(-3.7,45.75)],[(-7.4,44.55),(-5.5,44.8),(-3.5,45.05)],[(-7.3,44.15),(-5.5,44.25),(-3.5,44.4)],[(-7.1,43.8),(-5.4,43.75),(-3.9,43.85)]],
            evil=[[(-8.0,45.85),(-5.6,46.1),(-3.5,46.7)],[(-8.1,45.45),(-5.5,45.6),(-3.0,45.9)],[(-8.1,45.0),(-5.5,45.05),(-2.9,45.0)],[(-8.0,44.6),(-5.5,44.55),(-2.9,44.4)],[(-7.8,44.2),(-5.4,44.05),(-3.1,43.85)]],
            good=[[(-6.7,45.2),(-5.4,45.95),(-4.5,46.6)],[(-6.7,44.8),(-5.2,45.5),(-3.7,45.2)],[(-6.7,44.45),(-5.1,45.0),(-3.6,44.65)],[(-6.6,44.1),(-5.1,44.55),(-3.7,44.2)]])
        for r_ in R: s.line(r_,.30,-.17*fo**.5,side=1,ridge=.25,taper=.45,wob=.03)
        s.push()
        for a,b in zip(R[:-1],R[1:]): s.line([((x+u)/2,(z+w)/2) for (x,z),(u,w) in zip(a,b)],.10,.13,side=1,ridge=0,taper=.4)
    else:
        s.dome((nx+.08,nz+.12),(.26,.6,.24),.15);s.dome((0,nz+.45),(.42,.8,.30),.12,False);s.push();s.pit((nx,nz),(g(base=.19,evil=.17,good=.18),.5,g(base=.14,evil=.25,good=.13)),.50,.40,to=(.1,1.,.25));s.line([(nx+.30,nz-.12),(nx+.38,nz+.12),(nx+.20,nz+.36)],.10,.07);s.line([(0,nz+.22),(0,nz-.25)],.09,.05,mir=False)
    s.push()
    # lips
    lo_=D.get('lo');lw_=[(x*.95,z-.18) for x,z in my] if lo_ is None else lo_;up=lambda o:[(x,z+o*(1-.5*(i/3)**2)) for i,(x,z) in enumerate(my)];lo=lambda o:[(x,z-o*(1-.6*(i/3)**2)) for i,(x,z) in enumerate(lw_)]
    s.line(up(.14),.20,-.12,ridge=0);s.line(up(.44),.13,.07);s.line([(0,nz-.45),(0,my[0][1]+.45)],.16,.07 if not man else .12,mir=False)
    if lo_ is None:
        s.line(lo(.26),.22,-.12,ridge=0);s.line(lo(.66),.16,.09)
        for i in range(13): x=.18+i*.215;z=np.interp(x,[a for a,_ in my],[b for _,b in my]);s.line([(x,z+.42),(x*1.02,z+.77+.3*((i*7)%5)/5)],.045,.028,wob=.03);s.line([(x*.9,z-.40),(x*.88,z-.72)],.045,.026,wob=.03)
    x,z=my[-1];s.line([(x-.10,z+.38),(x+.20,z+.02),(x+.10,z-.45)],.17,.13);s.push()
    # folds: cheek to mouth, forehead, bridge
    if not man: s.line([(max(nx+.35,.62)+(.95 if gor else 0),nz+.30),(1.9 if gor else 1.35,nz-.45),(2.35,nz-1.2),(2.8,nz-1.9)],.32,.17,ridge=.25,wob=.04)
    for a in(1.30,1.55,1.80): s.line([(0,ez+a),(.55,ez+a+.10),(1.2,ez+a-.02)],.14,.065*fo,ridge=.25,wob=.06)
    for i in range(5 if evil else 3): a=(ez-.55)-(ez-nz-1.3)*(i+.3)/(5 if evil else 3);w=.75 if not man else .55;s.line([(-w,a-.10),(0,a+.05),(w,a-.10)],.09,.055*fo,mir=False,wob=.05)
    if evil:
        s.line([(.16,ez+.25),(.24,ez+.7),(.50,ez+1.1)],.12,.12)
        if not man:
            for a in(0,.4,.8): s.line([(1.95+a*.5,nz+.45+a*.3),(2.45+a*.45,nz-.35),(2.8+a*.35,nz-1.2)],.16,.13,wob=.05)
    s.push()
    # teeth: the original's small loose ones step back behind full rows
    for t in s.parts:
        if s.hw[t].mean()<.4: continue
        v=s.V[t];c=v.mean(0);s.V[t]=c*(.4,1,1)+(v-c)*.12+(0,1.6,.1)
    s.upd();fa=dict(gorilla=(1.35,2.0,1.15),mandrill=(1.7,2.9,1.3),chimp=(1.4,1.9,1.1))[n][dict(base=0,evil=1,good=2)[m]];h=(.46,.40) if not evil or chi else (.80,.66)
    s.mouth([(x,z+(.10 if lo_ is None else -.20)) for x,z in my],[(x*(.96 if lo_ is None else 1.),z-(.04 if lo_ is None else -.38)) for x,z in lw_],19,10,n=(6,6),inset=.60 if lo_ is None else (.50,.22),h=h,w=.62 if lo_ else .48 if man else .52,fang=(2,fa*(.82 if lo_ else 1)),fang_lo=(2,fa*(.75 if lo_ else .85)),depth=2.6,tongue=(1.5,.42,0. if lo_ is None else .25))
    s.horn=0*s.hw
    if chi:                                                          # ears and, on the evil one, horns
        if evil: rim=[(3.6,43.8),(4.5,44.4),(5.2,45.4),(5.8,46.6)];inn=[(3.8,44.6),(4.4,45.2),(5.0,46.2)];hol=(4.0,45.3);r=.55
        else: rim=[(3.25,44.7),(3.55,45.4),(3.55,46.2),(3.2,46.95),(2.7,47.2),(2.45,46.9)];inn=[(3.1,45.3),(3.25,45.9),(3.12,46.45),(2.85,46.7)];hol=(2.9,45.9);r=.30
        s.line(rim,.24,-.17,ridge=0);s.line(inn,.20,-.09,ridge=0);s.dome(hol,(r*.9,1.,r*1.6),-.20);s.push();s.pit(hol,(r*.42,.6,r*.6),.22,.2,to=(-.6,.6,0))
        if evil: x=np.abs(s.V[:,0]);z=s.V[:,2];s.horn=(s.hw>.5)*sst(47.55,47.95,z)*sst(1.35,1.6,x)*sst(3.4,3.2,x);s.h+=s.horn*.05*np.sin(z*11+noise(s.V,.6,29,2)*2);s.push()
    s.paw('claw' if evil else 'nail',claw=(2.9,.62,.42),fat=1.15,thick=.45 if evil else 0.);bare=np.clip(np.maximum(s.lw,s.hw*(s.V[:,1]<fy)),0,1)*(1-s.loose);s.relax();s.skin(.010 if not gor else .016,.30,bare)
    return s
def gorilla(m): return monkey('gorilla',m)
def mandrill(m): return monkey('mandrill',m)
def chimp(m): return monkey('chimp',m)
def greek(m):
    """the ogre: one eye, a hooked nose, tusks, a horn. his head sits turned and off the middle, so it is sculpted in its own frame"""
    s=Body('greek','base',10,19,hs=.155,ls=.21,feet=(59,62),fine=dict(base=(-8.0,70.6,3.3,2.0,.085)));s.m=m
    s.paw('nail',fat=.75,wr=1.4,thick=.10);s.toes_dir()
    a,b,mx=-.042,-.011,1.427;R=np.array([[np.cos(b),0,np.sin(b)],[0,1,0],[-np.sin(b),0,np.cos(b)]])@np.array([[np.cos(a),-np.sin(a),0],[np.sin(a),np.cos(a),0],[0,0,1]]);c0,c1=np.array((mx,-8.,69.)),np.array((0,-8.,69.));s.V=(s.V-c0)@R.T+c1;s.upd()
    V=s.V;x,y,z=np.abs(V[:,0]),V[:,1],V[:,2];hd=s.hw>.5
    s.tusk=np.clip(hd*(s.jw>.45)*sst(66.65,67.0,z)*sst(1.7,2.0,x)*(y<-8.6),0,1);s.horn=hd*sst(73.7,74.5,z+.35*noise(V,.8,51,2))
    # brow roof, socket, cheeks, muzzle
    s.dome((.75,71.95),(1.0,1.2,.36),.24);s.dome((0,71.1),(1.25,1.6,.55),-.35,False);s.dome((2.1,69.6),(1.1,1.5,.65),.30);s.dome((1.5,67.7),(1.0,1.3,.6),.18);s.push()
    s.eye((0.,-9.15,71.08),.90,.62,.46,tilt=0,fold=1.2,sink=.66,look=(0,-1.,-.02));s.eyes=s.eyes[:1]
    for a_,b_ in((.62,.10),(.90,.085),(1.18,.06)): s.line([(-1.3,71.08-a_*.35),(-.75,71.08-a_*.80),(-.45,71.08-a_*.95)],.10,b_,wob=.03)
    for a_ in(.85,1.15,1.5): s.line([(-1.5,71.0+a_*.75),(-.6,71.1+a_),(0,71.0+a_*.94),(.6,71.1+a_),(1.5,71.0+a_*.75)],.15,.12,mir=False,wob=.08)
    for k in range(3): s.line([(1.25+.2*k,70.95-.18*k),(1.75+.2*k,70.75-.35*k),(2.2+.2*k,70.3-.5*k)],.11,.09,wob=.04)
    for a_ in(-.35,0,.35): s.line([(a_*.8,72.2),(a_,72.7),(a_*1.2,73.2)],.15,.10,mir=False,wob=.06)
    s.push()
    # nose: swollen hook, flared wings, open nostrils, wrinkled bridge, a wart
    s.dome((0,68.75),(.75,1.0,.60),.24,False);s.dome((.62,68.75),(.40,.9,.42),.24);s.push();s.pit((.40,68.32),(.24,.6,.20),.50,.40,to=(-.05,.75,.75))
    s.line([(.78,68.35),(.98,68.75),(.80,69.25),(.55,69.6)],.14,.13)
    for k in range(4): s.line([(-.55,69.55+.30*k),(0,69.65+.30*k),(.55,69.55+.30*k)],.11,.085,mir=False,wob=.06)
    s.dome((.34,69.35),(.17,.4,.17),.17,False);s.push()
    # lips, cheek folds, chin
    my=[(0,66.78),(1.0,66.74),(1.9,66.62),(2.7,66.45)]
    s.line([(a_,b_+.25) for a_,b_ in my],.22,-.13,ridge=0);s.line([(a_,b_+.60) for a_,b_ in my],.15,.09);s.line([(a_*.92,b_-.62) for a_,b_ in my],.26,-.14,ridge=0);s.line([(a_*.9,b_-1.15) for a_,b_ in my],.20,.13);s.line([(1.05,68.6),(1.75,68.0),(2.45,67.2),(2.8,66.3)],.30,.20,ridge=.3,wob=.05)
    for k in range(9): a_=-1.6+.4*k;s.line([(a_,67.12),(a_*1.03,67.45)],.06,.045,mir=False,wob=.04)
    s.dome((0,65.0),(1.0,1.4,.6),.16,False);s.push()
    # tusks: smooth ivory with a rim of gum; full rows of teeth behind the lips
    s.smooth(s.tusk*.5,10);t=s.tusk;ed_=np.exp(-((t-.45)/.25)**2);s.h+=ed_*.05;s.h+=(t>.8)*.015*np.sin(s.V[:,2]*16);s.cav=np.maximum(s.cav,ed_*.6);s.push()
    yy=(-11.0,-10.65,-9.9,-8.9);s.mouth([(a_*.92,y_,b_+.02) for (a_,b_),y_ in zip(my,yy)],[(a_*.90,y_,b_+.18) for (a_,b_),y_ in zip(my,yy)],19,10,n=(6,6),inset=(.75,.55),h=(.50,.46),w=.60,fang=(2,1.35),fang_lo=(4,1.2),depth=2.8,tongue=(1.4,.45,.1))
    # ears and the horn's growth rings
    s.line([(3.0,69.4),(3.9,69.7),(4.6,70.7),(4.95,71.9)],.24,-.15,ridge=0);s.dome((3.9,70.7),(.75,1.2,.65),-.26);s.push()
    q=s.V;az=np.arctan2(q[:,1]+6.5,q[:,0]);s.h+=s.horn*np.clip((83.5-q[:,2])/6,.15,1)*(.085*np.abs(np.sin(q[:,2]*2.6+.35*np.sin(az)+.6*noise(q,1.4,52,2)))-.05+.03*noise(q*(1,1,.25),.30,53,2));s.cav=np.maximum(s.cav,s.horn*.6*(1-np.abs(np.sin(q[:,2]*2.6+.35*np.sin(az)+.6*noise(q,1.4,52,2))))**4);s.push()
    s.relax();s.skin(.020,.34,np.clip(s.hw-s.horn-s.tusk,0,1));s.hdf=s.V*1.;s.pad=0*s.hw
    # back to where the head belongs
    B=lambda X:(np.asarray(X)-c1)@R+c0
    s.V=B(s.V);s.extra=[(e_[0],B(e_[1]),*e_[2:]) for e_ in s.extra];s.eyes=[[*B(np.array(e_[:3])[None])[0],e_[3],*(np.array(e_[4:7])@R)] for e_ in s.eyes];s.lipU,s.lipL=B(s.lipU),B(s.lipL);s.mx=mx;s.upd();return s
def coat_greek(s,m,V,N,K):
    q=s.hdf;x,y,z=np.abs(q[:,0]),q[:,1],q[:,2];n1,n2=noise(V,1.3,11,3),noise(V,.6,12,2);o=np.ones(len(V))
    mouth=sst(2.9,2.4,x+.3*n2)*sst(65.3,65.8,z+.3*n2);hair=(s.hw>.4)*(1-s.horn)*(1-s.tusk)*(1-mouth)*sst(69.9,69.0,z+.5*n2+.35*(x-3))*sst(-3.6,-4.6,y+.4*n2)*sst(1.0,1.6,np.maximum(x,(66.3-z)*2))*(1-sst(.3,.7,s.hard))
    skin=np.clip(1-np.maximum.reduce([s.horn,s.tusk,s.hard,hair]),0,1)
    return dict(bare=np.clip(1-hair,0,1),len=np.maximum(hair*(1.5+.4*n1+.5*sst(66,62,z)),.08),dir=lie(s,V,(1.4,-10.5,69.)),lift=o*.16+.10*hair,dens=o*1.3,hide=skin*.75,hsize=(.42,.16,.55),gloss=.75,feat=1.2,dark='120d06',pal=('e8a418','7a2c04',0),nail='4e4426',sat=.90,tone=.98)
from paint import srgb;from scipy.interpolate import PchipInterpolator;from scipy.spatial import cKDTree
def hand(m):
    """the player's hand. veins and palm lines follow the original picture's layout (back on its left half, palm on the right)"""
    s=Body('hand',m,1,1,lv=5,ls=.17);s.eyes=[];s.digits=[];q=lambda **k:k.get(m,k['base']);V=s.V
    s.paw('nail' if m!='evil' else 'none',fat=q(base=.95,evil=1.5,good=.75),wr=q(base=.85,evil=1.4,good=.55),thick=q(base=.04,evil=-.06,good=0.),skip=1,back=(0,-1.,0))
    # texture position of every point, on its own half
    f=s.F.ravel();u=s.uv.reshape(-1,2);k=u[:,0]<.5;pu=[]
    for g in(k,~k): c=np.maximum(np.bincount(f[g],minlength=len(s.V)),1e-6);pu.append(np.stack([np.bincount(f[g],u[g,j],len(s.V))/c for j in(0,1)],1)*512/[1,1]);pu[-1][np.bincount(f[g],minlength=len(s.V))==0]=-999
    dors=sst(.15,-.35,s.N[:,1]);palm=sst(-.15,.35,s.N[:,1]);n0=noise(s.V,2.,81,2)
    def draw(half,pts,w,d,cav=1.,taper=.5,ridge=0.):
        q_=pu[half];P_=np.array(pts,float);t=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P_,axis=0),axis=1))];x=np.linspace(0,t[-1],160);c=PchipInterpolator(t,P_)(x);e,j=cKDTree(c).query(q_+n0[:,None]*(1.6,-1.2));a=(1-taper*np.abs(2*x[j]/t[-1]-1)**3);mk=(dors if half==0 else palm);e=e/(w*a);h=np.exp(-e**2)*mk*a;s.h+=h*d-(np.exp(-((e-1.7)/.8)**2)*mk*a*d*ridge)
        if d<0: s.cav=np.maximum(s.cav,h*cav)
    B,Q=0,1;vn=q(base=.34,evil=.55,good=.16)
    for pts,w in(([(134,205),(128,250),(121,300),(100,332),(82,352),(68,378),(62,420),(60,470)],3.6),([(72,212),(66,250),(58,290),(60,335),(66,372)],2.6),([(100,208),(104,250),(98,290),(84,350)],2.4),([(158,212),(146,262),(122,300)],2.8),([(196,318),(160,330),(128,352),(108,392),(100,450)],2.6),([(121,300),(140,345),(134,400),(120,470)],2.2)): draw(B,pts,w*q(base=1,evil=1.25,good=1),vn)
    crd=q(base=-.27,evil=-.60,good=-.20)
    for pts,w in(([(292,272),(322,276),(348,262),(366,238),(388,228)],2.4),([(420,250),(392,262),(362,290),(338,318),(306,338)],2.2),([(420,246),(384,258),(360,292),(348,335),(346,372),(352,402)],2.6),([(332,300),(336,340),(332,385)],1.6),([(296,384),(330,390),(384,392),(410,380)],2.2),([(300,394),(340,400),(392,402)],1.6),([(398,196),(412,214),(424,226)],1.6)): draw(Q,pts,w,crd,ridge=.12)
    # mounds of the palm: ball of the thumb, heel, pads below the fingers
    def mound(c,r,a): d=np.linalg.norm((pu[1]-c)/r,axis=1);s.h+=a*palm*np.exp(-d**2.4)
    fl=q(base=.55,evil=.75,good=.5);mound((398,335),(34,52),fl*1.2);mound((320,350),(26,48),fl*.9)
    for c in((316,212),(344,204),(376,206),(405,222)): mound(c,(13,17),fl*.55)
    s.push()
    # finest skin: criss-cross creases on the back, flowing lines on the palm
    v=s.V;L1=np.abs(noise(v*(1,1,.45),.62,82,2));L2=np.abs(noise(v*(.5,1,1),.50,83,2));fine=(np.clip(1-L1*2.3,0,1)+.7*np.clip(1-L2*2.3,0,1));s.h-=fine*q(base=.034,evil=.03,good=.016)*(1-s.hard);s.cav=np.maximum(s.cav,np.clip(fine-.9,0,1)*.45*(1-s.hard))
    if m=='evil':                                                        # flayed muscle: strands along fingers and tendons; black talons grow out of the fingertips
        fib=np.zeros(len(v));fib=noise(v*(3.4,2.2,.42),1.0,84,3);r=1-np.abs(fib)*2.6;s.h+=(np.clip(r,0,1)-.45)*.15*sst(-41,-36,v[:,2]);s.cav=np.maximum(s.cav,np.clip(-r*1.2+.2,0,1)*.8);s.push()
        for t in s.digits:
            i=t['i'];x=(s.V[i]-t['tip'])@t['d'];r_=t['rad'];h=sst(-r_*1.9,-r_*1.45,x+.25*r_*noise(s.V[i],.5,85,2));s.hard[i]=np.maximum(s.hard[i],h);ax=t['tip']+np.outer(x,t['d']);g=np.clip((x+r_*1.7)/(r_*1.7),0,1);w_=s.V[i]-ax;s.V[i]=ax+w_*(1-.62*g**1.3)[:,None]*1.+(np.outer(g**2,t['d'])*1.35-np.outer(g**2,t['b'])*.42)*r_;s.cav[i]=np.maximum(s.cav[i],np.exp(-((x+r_*1.7)/(r_*.18))**2))
        s.upd()
    s.relax();s.lw=np.ones(len(s.V));s.fade=sst(-37.0,-44.0,s.O_V['base'][:,2]+.6*noise(s.V,2.2,86,2));return s
def coat_hand(s,m,V,N,K):
    q=lambda **k:k.get(m,k['base']);o=np.ones(len(V));c=np.repeat(srgb(q(base='c08a62',evil='17120f',good='d8c8b0'))[None],len(V),0)
    if m=='good':
        for t,h in zip(sorted(s.digits,key=lambda t:-t['tip'][0]),('c03448','4a78b8','189a88','2c9a46','b89040')): c[t['i']]=srgb(h)
    return dict(bare=o,len=o*0,dir=lie(s,V,(0,-9,0)),lift=o*.1,dens=o*0,pal=('5a3a1c','20120a',0),nailc=c,feat=.42,dirt=q(base=.25,evil=.3,good=0.),gloss=q(base=.55,evil=.95,good=.55),dark=q(base='3a1408',evil='0c0303',good='6a3a1c'),sat=q(base=.72,evil=.90,good=.62),tone=q(base=.96,evil=1.0,good=.95))
def build(n,m):
    if n in CAT: return cat(n,m)
    return globals()[n](m)
# ---------------------------------------------------------------- coats: bare skin, hair length and lie
nrm=lambda a:a/np.maximum(np.linalg.norm(a,axis=-1,keepdims=True),1e-9)
def lie(s,V,nose):
    """hair runs down the trunk, along the limbs towards hand and foot, and away from the nose on the head"""
    nb=len(s.par);ax=np.zeros((nb,3))
    for b in range(nb): k=s.kids[b];ax[b]=nrm(s.bw[k].mean(0)-s.bw[b]) if k else (nrm(s.bw[b]-s.bw[s.par[b]]) if s.par[b]>=0 else (0,0,-1.))
    side=np.abs(s.bw[:,0])>.06*np.ptp(V[:,2]);ax[~side]=(0,.12,-1.);d=s.W@ax*.75+np.array((0,.1,-.6));h=np.clip(s.hw,0,1)[:,None];q=nrm(V-np.array(nose))+(0,.5,-.15);return nrm(d*(1-h)+q*h)
def coat_cow(s,m,V,N,K):
    x,y,z=np.abs(V[:,0]),V[:,1],V[:,2];n1,n2=noise(V,1.6,11,3),noise(V,.6,12,2);w=lambda b:np.asarray(s.W[:,b].sum(1)).ravel()
    pad=s.hw*sst(-9.7,-10.4,y+.25*n2);er=w([14,15]);ear=sst(.35,.8,er)*sst(-.05,-.45,N[:,1])*.75;bare=np.clip(np.maximum.reduce([pad,ear,s.hard,s.horn]),0,1)
    tail=sst(.3,.8,w([47]));tr=np.clip(1-s.hw,0,1);top=s.hw*sst(48.6,49.8,z)*sst(1.8,.6,x)*(s.horn<.1);belly=tr*sst(-5,-7,y)
    l=(.24*s.hw+.42*tr+.75*top+.10*er+1.5*tail)*(1+.3*n1)*(1-.3*belly)*dict(base=1,evil=1.45,good=.95)[m]
    return dict(bare=bare,len=np.maximum(l,.08),dir=lie(s,V,(0,-10.5,43.5)),lift=.10+.15*top,dens=1.1+.3*s.hw,pal=dict(base=('2a160a','120904',0),evil=('d8541a','7a1206',1),good=('3a1c0c','160a04',0))[m],nail=dict(base='6e6346',evil='4a1c0c',good='8a7448')[m],sat=dict(base=.88,evil=.85,good=.80)[m],tone=dict(base=.86,evil=.95,good=.90)[m])
def coat_cat(s,m,V,N,K):
    n=s.n;L=CAT[n][m];q=lambda **k:k.get(m,k['base']);x,y,z=np.abs(V[:,0]),V[:,1],V[:,2];n1,n2=noise(V,2.8,11,3),noise(V,1.0,12,2);w=lambda b:np.asarray(s.W[:,b].sum(1)).ravel();ex,ez=L['e']
    er=w([19,20])*sst(L['ear'][1]-1.6,L['ear'][1]-.4,z);ear=er*sst(-.1,-.6,N[:,1])*.45;bare=np.clip(np.maximum.reduce([s.pad,s.loose,ear,s.hard]),0,1);tr=np.clip(1-s.hw,0,1);tail=w([48,49,50]);tuft=sst(.55,.95,w([50]));belly=tr*sst(-7,-10,y)*(1-w([22,23,24,31,32,33]).clip(0,1));lim=np.clip(s.lw,0,1)
    yf=q(base=-21.6,evil=-28.6,good=-17.4);back=sst(yf-.3,yf+1.3,y+.9*np.maximum(z-(ez+2.6),0)+.4*n2);muz=s.hw*(1-back)*np.exp(-(np.linalg.norm((V-(0,V[s.hw>.5,1].min()+2,L['pad'][1]))/(4.,5.,3.),axis=1))**2)
    face=.42*(1-.5*muz);body=.95
    if n=='lion': mane=np.clip(s.hw*back+w([7])*.9+w([6])*.35,0,1)*(1-er);l=face*s.hw*(1-back)+body*tr+q(base=4.2,evil=5.0,good=3.8)*mane+3.6*tuft
    elif n=='wolf': l=(.55*(1-back)+2.0*back)*s.hw+1.65*tr+1.0*w([7])+1.6*tail
    else: l=(face*(1-back)+1.25*back)*s.hw+body*tr+.4*w([7]);mane=0
    l=l*(1+.3*n1)*(1+.25*belly)*(1-.45*lim)*(1-.55*er)*q(base=1,evil=1.18,good=1.)
    P_=dict(lion=dict(base=('d0902e','6a3c10',0),evil=('e8a018','8a2a04',1),good=('d8962c','6e380c',0)),leopard=dict(base=('b4b04a','5a5a1c',0),evil=('a8d838','2c5a10',1),good=('6f9a4a','2a4a1c',0)),tiger=dict(base=('b07a18','5a3408',0),evil=('e8b020','9a3a04',1),good=('5f94c8','24507c',0)),wolf=dict(base=('b0862a','4a300c',0),evil=('f0c828','9a4a08',1),good=('7a9ad0','2c4a80',0)))
    return dict(bare=bare,len=np.maximum(l,.14),dir=lie(s,V,(0,V[s.hw>.5,1].min(),L['nt'])),lift=.16+(.36*mane if n=='lion' else .10*back*s.hw),dens=1.+.6*s.hw*(1-back),pal=P_[n][m],nail='3a2e26',sat=dict(base=.86,evil=.86,good=.74)[m],tone=dict(base=.94,evil=.96,good=.90)[m])
def coat(s,m,V,N,K):
    if s.n in CAT: return coat_cat(s,m,V,N,K)
    return globals()['coat_'+s.n](s,m,V,N,K)
def coat_ape(s,m,V,N,K):
    dz=dict(base=0,evil=-1.0,good=-.08)[m];x,y,z=np.abs(V[:,0]),V[:,1],V[:,2]-dz;n1,n2=noise(V,1.6,11,3),noise(V,.6,12,2)
    ed=np.interp(z,[40.2,41.0,42.3,44.,45.4,46.6,47.6,48.1],dict(base=[.2,1.6,3.5,2.9,2.3,2.15,1.7,0],good=[.2,1.6,3.5,2.9,2.3,2.15,1.7,0],evil=[.2,1.9,2.6,2.5,2.4,2.5,2.2,.9])[m]);face=sst(.35,-.35,x-ed+.3*n2)*sst(-3.2,-3.9,y)*(s.hw>.5)*sst(40.2,40.7,z)
    ear=np.asarray(s.W[:,[24,25]].sum(1)).ravel();ear=sst(.3,.7,ear);bare=np.clip(face+ear+sst(.45,.85,s.lw+.12*n2),0,1);horn=np.zeros(len(V))
    if m=='evil': Z=V[:,2];horn=(s.hw>.5)*np.maximum(sst(47.75,48.15,Z)*sst(1.55,1.75,x)*sst(3.1,2.95,x)*sst(-3.9,-4.3,y),sst(49.0,49.3,Z));bare=np.maximum(bare,horn)
    tr=np.clip(1-s.hw-s.lw,0,1);arm=np.clip(np.asarray(s.W[:,[b for r in(26,44) for b in s.tree(r)]].sum(1)).ravel(),0,1);belly=tr*(1-arm)*sst(-4.5,-6.5,y)*sst(36,31,V[:,2]);cheek=s.hw*sst(2.2,3.4,x)*sst(45.5,43.5,z)
    l=(.50*s.hw+.75*cheek+tr*(1.25+.35*sst(0,3,y))+1.0*arm)*(1-.55*belly)*(1+.25*n1)*dict(base=1,evil=1.15,good=1.)[m];l*=sst(.95,.3,s.lw)
    return dict(bare=bare,len=np.maximum(l,.12),dir=lie(s,V,(0,-7.2,44.8+dz)),lift=.22+.12*cheek,dens=1.*(1-.55*belly)*(1+1.2*s.hw),pal=dict(base=('6a4522','2e1a0c',0),evil=('e03a14','8a1006',1),good=('6f9fd0','35608f',0))[m],sat=dict(base=.74,evil=.80,good=.72)[m],tone=dict(base=.86,evil=.90,good=.90)[m])

def coat_monkey(s,m,V,N,K):
    n=s.n;q=lambda **k:k.get(m,k['base']);x,y,z=np.abs(V[:,0]),V[:,1],V[:,2];n1,n2=noise(V,1.6,11,3),noise(V,.6,12,2)
    T=dict(gorilla=q(base=([40.4,41.2,42.4,44.,45.5,46.6,47.6,48.3,48.9],[.2,1.6,3.3,2.5,2.4,2.8,2.8,2.4,.2]),evil=([39.8,41.0,42.6,44.,45.5,46.4,47.2,47.7,48.2],[.6,3.2,3.9,2.4,2.4,2.8,2.8,2.4,.2]),good=([40.4,41.2,42.6,44.,45.5,46.8,48.0,49.0,49.6],[.2,1.8,3.5,2.6,2.4,2.8,2.8,2.4,.2])),
      mandrill=q(base=([40.3,41.2,42.3,44.,46.3,47.2,48.0,48.5],[.4,1.8,2.9,3.0,2.8,2.5,2.2,.4]),evil=([39.0,40.2,42.5,44.,46.3,46.9,47.7,48.1],[1.6,3.0,3.6,3.5,2.9,2.5,2.2,.4]),good=([40.6,41.4,43.,44.5,46.4,47.5,49.0,49.6],[.4,1.6,2.6,3.0,3.0,3.0,2.8,.6])),
      chimp=q(base=([40.6,41.3,42.3,44.,45.2,46.6,47.6,48.3,48.9],[.2,1.8,3.2,2.6,2.1,2.1,2.0,1.4,0]),evil=([39.4,40.3,41.3,43.,44.2,45.6,46.6,47.4,48.0],[.2,1.8,2.7,2.3,2.3,2.4,2.4,1.8,.6]),good=([40.6,41.3,42.4,44.,45.2,46.6,47.6,48.1,48.6],[.2,1.8,3.0,2.4,1.9,2.0,1.8,1.2,0])))[n]
    fy=dict(gorilla=-4.0,mandrill=-1.6,chimp=-4.0)[n];face=sst(.35,-.35,x-np.interp(z,*T)+.3*n2)*sst(fy+.4,fy-.4,y)*(s.hw>.5)*sst(T[0][0]-.3,T[0][0]+.2,z)
    ear=sst(.3,.7,np.asarray(s.W[:,[24,25]].sum(1)).ravel()) if n=='chimp' else 0*x;tr=np.clip(1-s.hw-s.lw,0,1);arm=np.clip(np.asarray(s.W[:,[b for r in(26,44) for b in s.tree(r)]].sum(1)).ravel(),0,1);front=tr*(1-arm)*sst(-.15,-.55,N[:,1])
    chest=front*sst(17.5,20.5,z)*sst(q(base=39.5,evil=39.,good=39.5),37.0,z)*sst(8.2,6.2,x+.6*n2) if n=='gorilla' else 0*x;rump=tr*sst(.25,.7,N[:,1])*sst(22.5,20.5,z)*sst(12.5,14.5,z)*sst(5.,3.6,x)*(y>2.) if n=='mandrill' else 0*x
    bare=np.clip(np.maximum.reduce([face,ear*(sst(.1,-.4,N[:,1]) if m=='good' else 1.),sst(.45,.85,s.lw+.12*n2),chest*.75,rump,s.horn,s.loose]),0,1);belly=front*sst(36,31,z);cheek=s.hw*sst(2.4,3.4,x)*sst(47,44,z)
    l=(.50*s.hw+(.75 if n!='mandrill' else 1.5)*cheek+tr*(1.25+.35*sst(0,3,y))+(1.15 if n!='chimp' else 1.0)*arm)*(1-.50*belly)*(1+.25*n1)*q(base=1,evil=1.12,good=1.);l*=sst(.95,.3,s.lw)
    pal=dict(gorilla=dict(base=('6a3a14','241006',0),evil=('e8b010','8a2a04',1),good=('9a6a1c','3a2406',0)),mandrill=dict(base=('b0741c','4a2808',0),evil=('e8e010','8a5a04',1),good=('b88a14','4a3406',0)),chimp=dict(base=('5a3214','200e04',0),evil=('60c8d8','0c4a5a',1),good=('7a9ad0','34508a',0)))[n][m]
    return dict(bare=bare,len=np.maximum(l,.12),dir=lie(s,V,(0,-7.6,MK[n][m]['n'][1])),lift=.20+.14*cheek,dens=1.*(1-.5*belly)*(1+1.2*s.hw),feat=.62 if n=='gorilla' else .5,pal=pal,nail=q(base='4a3c30',evil='241a16',good='5a4a38'),sat=dict(gorilla=(.85,.80,.70),mandrill=(.88,.82,.66),chimp=(.80,.85,.74))[n][dict(base=0,evil=1,good=2)[m]],tone=dict(gorilla=(1.02,.80,.82),mandrill=(.95,.92,.82),chimp=(.98,1.0,.86))[n][dict(base=0,evil=1,good=2)[m]])
coat_gorilla=coat_mandrill=coat_chimp=coat_monkey
def coat_bear(s,m,V,N,K):
    q=lambda **k:k.get(m,k['base']);x,y,z=np.abs(V[:,0]),V[:,1],V[:,2];n1,n2=noise(V,2.0,11,3),noise(V,.7,12,2);w=lambda b:np.asarray(s.W[:,b].sum(1)).ravel();white=s.n=='polar'
    hd=s.hw;tip=V[hd>.5,1].min();back=sst(tip+2.2,tip+5.2,y+.35*n2);er=hd*sst(q(base=2.15,evil=2.5,good=2.9),q(base=2.5,evil=2.9,good=3.3),x)*sst(53.4,53.9,z)*sst(-4.9,-4.2,y);ear=er*sst(-.15,-.65,N[:,1])*.5
    pb=[b for r in(28,) for b in s.tree(r)];sole=s.lw*sst(3.75,3.35,z);bare=np.clip(np.maximum.reduce([s.pad,s.hard,ear,sole]),0,1);tr=np.clip(1-hd-s.lw,0,1);belly=tr*sst(-6,-9,y)*sst(40,34,z)
    l=(.16+.80*back)*hd*(1-.45*er)+1.30*tr+.62*np.clip(s.lw,0,1);l*=(1+.28*n1)*(1-.25*belly)*(1.12 if white else 1.)*q(base=1,evil=1.25,good=1.)
    eb=np.min([np.linalg.norm(V-np.array(e[:3]),axis=1)/e[3] for e in s.eyes],0);l*=.12+.88*sst(1.15,3.3,eb)
    lk=K@np.array((.2126,.7152,.0722));spot=tr*sst(.45,.25,lk/np.maximum(np.median(lk[tr>.8]),1e-6))*sst(3.5,2.5,x)*sst(20,18,z)
    P_=dict(bear=dict(base=('7a4a1c','2c1606',0),evil=('e8a818','8a2404',1),good=('3f9a8e','14504a',0)),polar=dict(base=('4a3418','1e1206',0),evil=('b8c838','4a5a10',1),good=('4a7a9a','18384e',0)))
    return dict(bare=bare,len=np.maximum(l,.10),dir=lie(s,V,(0,tip,52.4)),lift=.20+.10*back*hd,dens=(1.+1.6*hd*(1-back))*sst(1.1,1.7,eb)*(1-spot),pal=P_[s.n][m],nail='2e2620',sat=q(base=.84 if not white else .8,evil=.86,good=.80),tone=q(base=.95,evil=1.,good=.93))
coat_polar=coat_bear

def coat_rhino(s,m,V,N,K):
    q=lambda **k:k.get(m,k['base']);n2=noise(V,.7,12,2);o=np.ones(len(V));w=lambda b:np.asarray(s.W[:,b].sum(1)).ravel();er=w([14,15]);inn=er*sst(-.1,-.6,N[:,1]);tuft=sst(.985,1.,w([46,47]))*0
    hd=np.clip(1-np.maximum.reduce([s.horn,s.hard,s.tusk,s.loose,inn*.7]),0,1)
    return dict(bare=o,len=o*0+.08,dir=lie(s,V,(0,-12,42)),lift=o*.1,dens=o*0,hide=hd,hsize=(.80,.25,1.),feat=1.1,dark='120b08',pal=dict(base=('5a3a1c','20120a',0),evil=('f0b018','a03004',1),good=('5a7ab0','203a60',0))[m],nail=q(base='6e6452',evil='3a2420',good='a8a498'),sat=q(base=.95,evil=.88,good=.62),tone=q(base=.98,evil=1.,good=.90))

def coat_tortoise(s,m,V,N,K):
    q=lambda **k:k.get(m,k['base']);o=np.ones(len(V));w=lambda R:np.clip(np.asarray(s.W[:,sorted({b for r in R for b in s.tree(r)})].sum(1)).ravel(),0,1);head=w([12]);limb=w([26,37,1,2]);soft=np.clip((w([11])+limb+w([4])*.7)*1.6-.3,0,1)
    return dict(bare=o,bkeep=np.clip(head*.55+.25*soft,0,1),len=o*0+.08,dir=lie(s,V,(0,-13,45)),lift=o*.1,dens=o*0,hide=soft*(1-s.loose)*.95,hsize=(.62,.22,1.),feat=1.,dark='100c05',pal=dict(base=('a8741c','4a2c08',0),evil=('f0a010','a02404',1),good=('2f9a6a','0c4a34',0))[m],nail='8a7a58',gloss=.60,sat=q(base=.92,evil=.88,good=.66),tone=q(base=.98,evil=1.0,good=.84))
