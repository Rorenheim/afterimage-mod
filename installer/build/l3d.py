"""Read the game's mesh pack"""
import struct,re,os,sys,json
import numpy as np
from cfg import GAME
def pack():
    b=open(GAME+'/Data/AllMeshes.g3d','rb').read();assert b[:8]==b'LiOnHeAd';o=8;B={}
    while o<len(b): n=b[o:o+32].split(b'\0')[0].decode();s,=struct.unpack_from('<I',b,o+32);B[n]=(o+36,s);o+=36+s
    return b,B
def tex565(c): r,g,b=(c>>11)&31,(c>>5)&63,c&31;return np.stack([r*255//31,g*255//63,b*255//31],-1).astype(np.int32)
def dds(b):
    h,w=struct.unpack_from('<2I',b,8);cc=b[80:84];d=np.frombuffer(b,np.uint8,offset=124);bs=8 if cc==b'DXT1' else 16;n=(w//4)*(h//4);d=d[:n*bs].reshape(n,bs);c=d[:,-8:]
    c0=c[:,0].astype(int)|c[:,1].astype(int)<<8;c1=c[:,2].astype(int)|c[:,3].astype(int)<<8;p0,p1=tex565(c0),tex565(c1);pal=np.zeros((n,4,4),int);pal[...,3]=255;pal[:,0,:3]=p0;pal[:,1,:3]=p1
    k=(c0>c1)|(bs==16);pal[:,2,:3]=np.where(k[:,None],(2*p0+p1)//3,(p0+p1)//2);pal[:,3,:3]=np.where(k[:,None],(p0+2*p1)//3,0);pal[:,3,3]=np.where(k,255,0)
    bits=c[:,4:].copy().view('<u4')[:,0];idx=(bits[:,None]>>(2*np.arange(16)))&3;px=pal[np.arange(n)[:,None],idx].astype(np.uint8)
    if bs==16:
        a=d[:,:8]
        if cc==b'DXT3': px[...,3]=np.stack([(a[:,i//2]>>(4*(i&1)))&15 for i in range(16)],1)*17
    return px.reshape(h//4,w//4,4,4,4).transpose(0,2,1,3,4).reshape(h,w,4)
def mesh(b,B,i):
    o,_=B['MESHES'];n,=struct.unpack_from('<I',b,o+4);a=o+struct.unpack_from('<I',b,o+8+4*i)[0];assert b[a:a+4]==b'L3D0',(i,b[a:a+4]);u=lambda q,k=1:struct.unpack_from(f'<{k}I',b,a+q)
    H=u(0,19);out=dict(flags=H[1],parts=[],extra=[]);
    for so in u(H[4],H[3]) if H[3] else ():
        fl,np_,po,nb,bo=u(so,5);part=dict(status=(fl>>4)&63,window=(fl>>12)&1,physics=(fl>>13)&1,lod=fl>>29,bones=nb,prims=[])
        for q in u(po,np_) if np_ else ():
            t,cut,skin,col,nv,vo,nt,to=u(q,8);v=np.frombuffer(b,'<f4',nv*8,a+vo).reshape(nv,8);f=np.frombuffer(b,'<u2',nt*3,a+to).reshape(nt,3);part['prims'].append(dict(type=t,cut=cut&255,cull=cut>>8&255,skin=skin,color=col,v=v,f=f))
        out['parts'].append(part)
    if H[16] and H[17]<0xffffffff: out["extra"]=np.frombuffer(b,"<f4",H[16]*3,a+H[17]).reshape(-1,3).tolist()
    return out
def texture(b,B,skin):
    k=f'{skin:x}'
    if k not in B: return None
    o,s=B[k];sz,=struct.unpack_from('<I',b,o+12);return dds(b[o+16:o+16+sz])
