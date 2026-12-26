"""redraws stripes, spots and patches: finds where the original skin is locally light or dark and what those two colours are, then draws the border anew
at the resolution of the new texture, ragged like fur. No old pixel is enlarged."""
import numpy as np,grit;from paint import sst,noise,mix;from scipy.ndimage import gaussian_filter as gf,map_coordinates as mc;from PIL import Image,ImageDraw
CFG=dict(tortoise=dict(fine=.75,wide=6.,warp=.22,edge=1.1,conf=(.06,.20),relief=.11),tiger=dict(fine=.85,wide=9.,warp=.55,edge=.22,conf=(.10,.24)),leopard=dict(fine=.70,wide=7.,warp=.50,edge=.25,conf=(.10,.24)),zebra=dict(fine=.8,wide=9.,warp=.45,edge=.18,conf=(.10,.24)),horse=dict(fine=.55,wide=3.6,warp=.35,edge=.75,conf=(.02,.09)),cow=dict(fine=1.6,wide=22.,warp=1.3,edge=.20,conf=(.22,.45)))
def fields(C,m,skin,tri,c):
    """tri: corner uv of the faces that use this skin"""
    im=grit.lin(C.M[m]['tex'][skin][...,:3]/255.);h,w=im.shape[:2];I=Image.new('L',(w,h));d=ImageDraw.Draw(I)
    for t in tri: t=t-np.floor(t.mean(0));d.polygon([(a*w-.5,b*h-.5) for a,b in t],fill=1,outline=1)
    o=np.asarray(I)>0;o=o.astype(float)+1e-4;B=lambda x,s:gf(x*(o if x.ndim==2 else o[...,None]),(s,s) if x.ndim==2 else (s,s,0));nb=lambda x,s:B(x,s)/(gf(o,s) if x.ndim==2 else gf(o,s)[...,None])
    L=(im@grit.LU)**.5;S=nb(L,c['fine']);mu=nb(L,c['wide']);sd=np.sqrt(np.maximum(nb((S-mu)**2,c['wide']),1e-8));z=(S-mu)/(sd+.012);wl=sst(.0,.6,z)+1e-3;wd=sst(.0,-.6,z)+1e-3
    side=lambda q:nb(im*q[...,None],c['wide']*.6)/np.maximum(nb(q,c['wide']*.6),1e-5)[...,None]
    return np.concatenate([z[...,None],(sd/np.maximum(mu,.05))[...,None],side(wl),side(wd),nb(im,c['wide']*.5)],2)
def paint(n,C,m,uv,lay,t,b,pr,p,sc):
    """colour for every texture pixel (face t, barycentric b, place p) and how sure it is"""
    c=CFG[n];q=np.einsum('ijk,ij->ik',uv[t],b);rel=np.zeros(len(t),'f4');out=np.zeros((len(t),3),'f4');cf=np.zeros(len(t),'f4');w1,w2=noise(p,.55*sc,301,3)*c['warp']*1.6,noise(p,.55*sc,302,3)*c['warp']*1.6;rag=noise(p,.16*sc,303,2)
    for i,g in enumerate(C.M[m]['parts'][0]['prims']):
        k=np.flatnonzero(lay[t]==i)
        if not len(k): continue
        f=fields(C,m,g['skin'],uv[lay==i],c);h,w=f.shape[:2];x=(q[k,0]%1)*w-.5+w1[k];y=(q[k,1]%1)*h-.5+w2[k];s=lambda j,o=1:mc(f[...,j],[y,x],order=o,mode='wrap')
        z=s(0,3)+.35*rag[k];M=sst(c['edge'],-c['edge'],z)[:,None];li=np.stack([s(j) for j in(2,3,4)],1);da=np.stack([s(j) for j in(5,6,7)],1);me=np.stack([s(j) for j in(8,9,10)],1);a=sst(*c['conf'],s(1));out[k]=me*(1-a[:,None])+(li*(1-M)+da*M)*a[:,None];cf[k]=a;rel[k]=np.clip(z,-1.3,1.3)*a
    return (np.clip(out,0,1),cf) if 'relief' not in c else (np.clip(out,0,1),cf,rel)
