"""Rest pose of a skinned mesh: bones (parent, world 4x3), vertices in model space with bone ids/weights. usage: skel.py NAME... prints; load(name) returns dict"""
import struct,sys,os
import numpy as np
import l3d
def parse(b,a):
    """a = offset of an L3D0 mesh inside b"""
    u=lambda q,k=1:struct.unpack_from(f'<{k}I',b,a+q);H=u(0,19);out=dict(flags=H[1],parts=[])
    for so in u(H[4],H[3]) if H[3] else ():
        fl,np_,po,nb,bo=u(so,5);bn=[]
        for i in range(nb):
            p,c,s=u(bo+i*0x3c,3);m=np.array(struct.unpack_from('<12f',b,a+bo+i*0x3c+12)).reshape(4,3);bn.append([p,m])
        W=[]
        for p,m in bn:
            if p<nb and p<len(W): q=W[p];r=np.empty((4,3));r[:3]=m[:3]@q[:3];r[3]=m[3]@q[:3]+q[3]
            else: r=m.copy()
            W.append(r)
        part=dict(physics=(fl>>13)&1,lod=fl>>29,status=(fl>>4)&63,parent=[p if p<nb else -1 for p,_ in bn],local=[m for _,m in bn],world=W,prims=[])
        for q in u(po,np_) if np_ else ():
            t,cut,skin,col,nv,vo,nt,to,ng,go,nbl,blo=u(q,12);v=np.frombuffer(b,'<f4',nv*8,a+vo).reshape(nv,8);f=np.frombuffer(b,'<u2',nt*3,a+to).reshape(nt,3);bi=np.zeros(nv,int);k=0
            for g in range(ng): c,i=struct.unpack_from('<2H',b,a+go+4*g);bi[k:k+c]=i;k+=c
            P=v[:,:3].copy();N=v[:,5:8].copy()
            if W and nb: 
                M=np.stack(W);P=np.einsum('ij,ijk->ik',v[:,:3],M[bi][:,:3])+M[bi][:,3];N=np.einsum('ij,ijk->ik',v[:,5:8],M[bi][:,:3])
            bl=[struct.unpack_from('<2Hf',b,a+blo+8*i) for i in range(nbl)] if nbl and blo<0xffffffff else []
            part['prims'].append(dict(skin=skin,cut=cut,p=P,n=N,raw=v,uv=v[:,3:5],f=f,bone=bi,blends=bl,groups=k))
        out['parts'].append(part)
    return out
def loadfile(f): b=open(f,'rb').read();return parse(b,b.index(b'L3D0'))
