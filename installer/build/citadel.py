"""the player's own temple files, unpacked in memory"""
import struct,zlib,os,l3d
from cfg import GAME
D=GAME+'/Data/Citadel/'
def raw(p): b=open(D+p,'rb').read();n,=struct.unpack_from('<I',b);r=zlib.decompress(b[4:]);assert len(r)==n;return r
def names(): return sorted(f[:-8] for f in os.listdir(D+'OutsideMeshes') if f.lower().startswith('b_temple') and f.lower().endswith('_l3d.zzz') and len(f)==18)
def load(n):
    m=l3d.mesh(struct.pack('<3I',0,1,12)+raw(f'OutsideMeshes/{n}_l3d.zzz'),{'MESHES':(0,0)},0)
    for p in m['parts']:
        for q in p['prims']: q['v']=q['v'].astype(float);q['f']=q['f'].astype(int)
    return m
def rooms(): return {f[:-8]:raw('engine/'+f) for f in sorted(os.listdir(D+'engine')) if f.endswith('_l3d.zzz')}
