"""the rooms' baked light maps: 16-bit, blocky -> smoothed 1024 px versions"""
import sys,os,struct,glob,numpy as np
import l3d,hdtex
from PIL import Image
from scipy import ndimage as nd
from cfg import OUT,pmap;import citadel
T={}
for f,r in citadel.rooms().items():
    sz,=struct.unpack_from('<I',r,8)
    for o in range(sz,len(r)-131075,131076): T[r[o+4:o+131076]]=f
def one(b):
    c=np.frombuffer(b,'<u2').reshape(256,256).astype(int);a4=np.stack([(c>>s&15)*17 for s in(8,4,0,12)],-1).astype(np.uint8);a5=np.dstack([hdtex.x5(c>>11),hdtex.x6(c>>5&63),hdtex.x5(c&31),np.full((256,256),255)]).astype(np.uint8)
    g=lambda x:np.abs(np.diff(x[...,:3].astype(int),axis=1)).mean();A=a5 if g(a5)<=g(a4) else a4;k=hdtex.key(A)
    if os.path.exists(f'{OUT}/Data/HD/tex/{k}.dds'):return None
    q=A.astype(float)/255;tile=(q[...,:3].max(2)<.02);w=q.copy()
    # smooth inside each patch only: a neighbour counts when it is alike
    out=np.zeros_like(q);W=0
    for dy in range(-2,3):
        for dx in range(-2,3):
            n=np.roll(q,(dy,dx),(0,1));e=np.abs(n-q).max(2);v=np.exp(-(dy*dy+dx*dx)/3.)*np.clip(1-e/.30,.0,1);out+=n*v[...,None];W=W+v
    s=out/W[...,None];u=np.clip(nd.zoom(s,(4,4,1),order=1,mode='nearest',grid_mode=True),0,1);u=nd.gaussian_filter(u,(1.6,1.6,0));Image.fromarray((u*255+.5).astype(np.uint8)).save('/dev/null','PNG') if 0 else None
    hdtex.write(A,Image.fromarray((u*255+.5).astype(np.uint8)));return k
if __name__=='__main__':
    R=[x for x in pmap(one,list(T),8,.5) if x]
    print(len(T),'textures in the rooms,',len(R),'light maps smoothed')
