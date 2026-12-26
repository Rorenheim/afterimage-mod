"""helpers shared by the creature builders: triangle painter and the hair picture"""
import numpy as np
from numba import njit
nrm=lambda a:a/np.maximum(np.linalg.norm(a,axis=-1,keepdims=True),1e-9)
PS=100.;DS=12.;SW=[0,2,1];SH=("evil","good","fat","thin","strong","weak");N=2048;SK,FUR,EYE,TOOTH,GUM,TONG,CLAW,PAD,WHISK=range(9)
@njit(cache=True)
def raster(uv,n):
    I=np.full((n,n),-1,np.int32);B=np.zeros((n,n,2),np.float32)
    for t in range(len(uv)):
        a,b,c=uv[t,0]*n,uv[t,1]*n,uv[t,2]*n;d=(b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
        if abs(d)<1e-9: continue
        for y in range(max(0,int(min(a[1],b[1],c[1])-2)),min(n,int(max(a[1],b[1],c[1])+3))):
            for x in range(max(0,int(min(a[0],b[0],c[0])-2)),min(n,int(max(a[0],b[0],c[0])+3))):
                px,py=x+.5,y+.5;u=((px-a[0])*(c[1]-a[1])-(py-a[1])*(c[0]-a[0]))/d;w=((b[0]-a[0])*(py-a[1])-(b[1]-a[1])*(px-a[0]))/d;m=min(u,w,1-u-w)
                if m>=-1e-4 or (I[y,x]<0 and m>-.6): I[y,x]=t;B[y,x,0]=u;B[y,x,1]=w
    return I,B
def strands():
    """four locks of fine hair, roots at the bottom; colour = light and dark hairs, alpha = hairs"""
    from PIL import Image,ImageDraw
    r=np.random.default_rng(9);S=4096;A=Image.new('L',(S,S),0);B=Image.new('L',(S,S),140);a,b=ImageDraw.Draw(A),ImageDraw.Draw(B)
    for k in range(4):
        cx=(k+.5)*S/4
        for i in range(120):
            x0=np.clip(r.normal(0,.17),-.40,.40);ln=r.uniform(.45,.985)*(1-.55*abs(x0));g=int(np.clip(r.normal(165,42),60,255));cl=-x0*r.uniform(.1,.95);bend=r.normal(0,.05);wv=r.uniform(.002,.012);ph=r.uniform(0,6);T=np.linspace(0,1,26);x=cx+(np.clip(x0+cl*T**1.4+bend*T*T+wv*np.sin(T*9+ph),-.47,.47))*S/4;y=S-T*ln*S;th=r.uniform(9,17)
            for j in range(25): w=max(2,int(th*(1-T[j]**2.2)+2));a.line([(x[j],y[j]),(x[j+1],y[j+1])],fill=255,width=w);b.line([(x[j],y[j]),(x[j+1],y[j+1])],fill=g,width=w)
    a=np.asarray(A.resize((1024,1024),Image.LANCZOS));b=np.asarray(B.resize((1024,1024),Image.LANCZOS));return np.ascontiguousarray(np.dstack([b,b,b,a]))
