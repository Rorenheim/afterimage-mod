"""lightmap.py LAND: how much open sky every spot of an HD island sees -> Data/HD/LAND.lit ("BWL1", width, then 2 bytes a texel: sky, depth below the surroundings)"""
import sys,struct,numpy as np,numba as nb
from scipy.ndimage import uniform_filter
from cfg import OUT
n=sys.argv[1];out=f'{OUT}/Data/HD/{n}.lit'
b=open(f'{OUT}/Data/HD/{n}.hgt','rb').read();w=struct.unpack_from('<I',b,4)[0]
h=np.frombuffer(b,'<u2',w*w,16).reshape(w,w).astype(np.float32)/65535*512-64
h=np.maximum(h.reshape(w//2,2,w//2,2).mean((1,3)),0);N=w//2;C=5120/N
@nb.njit(parallel=True,fastmath=True)
def sky(h,C):
    N=h.shape[0];o=np.empty((N,N),np.float32);A=20
    for z in nb.prange(N):
        for x in range(N):
            s=0.
            for a in range(A):
                t=(a+.5*((x*7+z*13)%4)/4)*2*np.pi/A;dx=np.cos(t);dz=np.sin(t);r=2.*C;m=0.
                while r<900:
                    i=int(x+dx*r/C+.5);j=int(z+dz*r/C+.5)
                    if i<0 or j<0 or i>=N or j>=N: break
                    m=max(m,(h[j,i]-h[z,x])/r);r*=1.22
                s+=1/(1+m*m)          # cos^2 of the horizon = share of the sky's light left in this direction
            o[z,x]=s/A
    return o
s=uniform_filter(sky(h,C),3);d=uniform_filter(h,int(160/C)|1)-h
q=np.stack([np.clip(s*255+.5,0,255),np.clip(d/40*127+128,0,255)],-1).astype(np.uint8)
open(out,'wb').write(b'BWL1'+struct.pack('<I',N)+q.tobytes());print(N,'sky',s.min(),s.mean(),'depth',d.min(),d.max())
