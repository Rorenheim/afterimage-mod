"""HD texture replacements. key = the renderer's hash of the decoded original. write(rgba original, HD image) -> Data/HD/tex/<hash>.dds"""
import sys,os,struct,numpy as np;from cfg import OUT,dds
import l3d
from PIL import Image
x5=lambda v:(v<<3)|(v>>2);x6=lambda v:(v<<2)|(v>>4)
def bc(b,w,h,cc):
    """decode exactly like renderer/image.cpp"""
    bs=8 if cc==b'DXT1' else 16;n=(w//4)*(h//4);d=np.frombuffer(b,np.uint8,n*bs).reshape(n,bs);c=d[:,-8:].astype(int);c0=c[:,0]|c[:,1]<<8;c1=c[:,2]|c[:,3]<<8
    P=np.zeros((n,4,4),int);P[...,3]=255
    for j,q in((0,c0),(1,c1)):P[:,j,0]=x5(q>>11);P[:,j,1]=x6(q>>5&63);P[:,j,2]=x5(q&31)
    k=((c0>c1)|(bs==16))[:,None];a,e=P[:,0,:3],P[:,1,:3];P[:,2,:3]=np.where(k,(2*a+e)//3,(a+e)//2);P[:,3,:3]=np.where(k,(a+2*e)//3,0);P[:,3,3]=np.where(k[:,0],255,0)
    bits=c[:,4]|c[:,5]<<8|c[:,6]<<16|c[:,7]<<24;px=P[np.arange(n)[:,None],(bits[:,None]>>(2*np.arange(16)))&3]
    if bs==16:
        if cc==b'DXT3':px[...,3]=np.stack([(d[:,i//2].astype(int)>>(4*(i&1))&15)*17 for i in range(16)],1)
    return px.astype(np.uint8).reshape(h//4,w//4,4,4,4).transpose(0,2,1,3,4).reshape(h,w,4)
def packtex(skin,_c={}):
    if not _c:_c['b'],_c['B']=l3d.pack()
    b=_c['b'];o,s=_c['B'][f'{skin:x}'];sz,=struct.unpack_from('<I',b,o+12);d=b[o+16:o+16+sz];h,w=struct.unpack_from('<2I',d,8);return bc(d[124:],w,h,d[80:84])
def key(a):
    h=1469598103934665603;M=(1<<64)-1
    for v in np.ascontiguousarray(a).view('<u4').ravel().tolist():h=((h^v)*1099511628211)&M
    return f'{h:016x}'
def write(orig,im):
    k=key(orig);p=f'{OUT}/Data/HD/tex';os.makedirs(p,exist_ok=True);open(f'{p}/{k}.dds','wb').write(dds(np.asarray(im.convert('RGBA'))));return k
