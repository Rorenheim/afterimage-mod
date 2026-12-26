"""cracked hide: plates between creases, drawn in 3d so it never stretches or shows a seam"""
import numpy as np;from numba import njit,prange
@njit(cache=True)
def _h(i,j,k,s):
    n=(i*374761393+j*668265263+k*2147483647+s*1274126177)&0xffffffff;n=((n^(n>>13))*1274126177)&0xffffffff;return n^(n>>16)
@njit(parallel=True,cache=True,fastmath=True)
def cells(p,a,seed):
    """distance to the nearest border between plates (in plate sizes) and a random number per plate"""
    n=len(p);D=np.empty(n,np.float32);R=np.empty(n,np.float32)
    for q in prange(n):
        x,y,z=p[q,0]/a,p[q,1]/a,p[q,2]/a;i0,j0,k0=int(np.floor(x)),int(np.floor(y)),int(np.floor(z));f1=f2=9.;id_=0
        for i in range(i0-1,i0+2):
            for j in range(j0-1,j0+2):
                for k in range(k0-1,k0+2):
                    h=_h(i,j,k,seed);d=((i+(h&1023)/1023.*.9+.05-x)**2+(j+((h>>10)&1023)/1023.*.9+.05-y)**2+(k+((h>>20)&1023)/1023.*.9+.05-z)**2)**.5
                    if d<f1: f2=f1;f1=d;id_=h
                    elif d<f2: f2=d
        D[q]=f2-f1;R[q]=((id_*7919)&4095)/4095.
    return D,R
