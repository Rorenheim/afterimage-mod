import sys,types,struct,numpy as np;
from cfg import GAME
import skel,ctr
P0=GAME+'/Data/HelpSprite/'
class A:
    def __init__(s,sp):
        s.sp=sp
        if sp=='greek':
            m=ctr.load('greek');s.M=m
            P=m['base']['parts'][0];s.par=P['parent']
        else:
            f=P0+dict(angel='markgood.hd',demon='markevil.hd')[sp];q=skel.loadfile(f);b=open(f,'rb').read();a=b.index(b'L3D0');z=a+struct.unpack_from('<I',b,a+8)[0];s.M={'base':q};s.par=q['parts'][0]['parent'];tx={}
            end=a+struct.unpack_from('<I',b,a-4)[0]
            while z+131076<=end:
                i=struct.unpack_from('<I',b,z)[0];w=np.frombuffer(b,'<u2',65536,z+4).reshape(256,256).astype(int);tx[i]=np.stack([(w>>8&15)*17,(w>>4&15)*17,(w&15)*17,(w>>12)*17],-1).astype(np.uint8);z+=131076
            print(sp,'textures',[hex(i) for i in tx],'left',end-z,[hex(p['skin']) for p in q['parts'][0]['prims']])
            for p in q['parts'][0]['prims']: tx.setdefault(p['skin'],np.full((256,256,4),170,np.uint8))
            q['tex']=tx
    def world(s,sh='base'): return np.array(s.M[sh]['parts'][0]['world'])
    def verts(s,W,sh='base'): return [np.einsum('ij,ijk->ik',p['raw'][:,:3],W[p['bone']][:,:3])+W[p['bone']][:,3] for p in s.M[sh]['parts'][0]['prims']]
