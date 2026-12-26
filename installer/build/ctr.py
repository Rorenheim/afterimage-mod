"""creature meshes: load(species)->{shape:parsed skel dict + 'tex' [(256,256,4) u8]}, blender axes helper. usage: ctr.py ape  dumps textures"""
import os,sys,struct,numpy as np
import skel
from cfg import GAME;D=GAME+'/Data/CreatureMesh/'
F=dict(ape='C_Ape_Boned_%s.L3D',chimp='C_CHIMP_%s.l3d',cow='C_Cow_%s.l3d',gorilla='C_gorilla_boned_%s.l3d',mandrill='C_mandrill_boned_%s.l3d',leopard='C_leopard_%s.l3d',lion='C_Lion_%s.l3d',tiger='A_Tiger2_%s.l3d',polar='C_Polar_Bear_%s.L3D',bear='A_Bear_Boned_%s.L3D',rhino='C_rhino_%s.l3d',sheep='C_Sheep_%s.l3d',tortoise='C_Tortoise_%s.l3d',wolf='C_wolf_%s.l3d',zebra='C_zebra_%s.l3d',horse='A_horse_%s.l3d',greek='A_Greek_Boned_Base_%s.L3D')
X={'c_cow_base.l3d':'c_cow_boned.l3d','c_wolf_evil.l3d':'c_wolf_evil2.l3d','a_horse_base.l3d':'a_horse_boned.l3d','a_greek_boned_base_base.l3d':'a_greek_boned_base.l3d'}
def load(sp):
    fs={f.lower():f for f in os.listdir(D)};o={}
    for s in ('base','evil','good','fat','thin','strong','weak'):
        k=(F[sp]%s).lower();p=D+fs[X.get(k,k)];m=skel.loadfile(p);b=open(p,'rb').read();sz=struct.unpack_from('<I',b,8)[0];m['tex']={};q=sz
        while q+4+131072<=len(b):
            i=struct.unpack_from('<I',b,q)[0];w=np.frombuffer(b,'<u2',65536,q+4).reshape(256,256).astype(int);m.setdefault('raw4',[]).append(w.astype('<u2'));m['tex'][i]=np.stack([(w>>8&15)*17,(w>>4&15)*17,(w&15)*17,(w>>12)*17],-1).astype(np.uint8);q+=4+131072
        o[s]=m
    return o
