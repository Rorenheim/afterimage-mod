"""creature control files (.CBN): eye placement and the creature's own animations. All in game axes.
 C=Cbn('tiger'); C.eyes -> dict; C.names[i]; C.pose(set,anim,frame,shape) -> world matrices [bones,4,4] column form"""
import os,sys,struct,numpy as np
from cfg import GAME

import ctr
FN=dict(polar='polarbear',tortoise='tort')
def yxz(y,x,z):
    """row-vector rotation Ry*Rx*Rz as the engine's SetYXZMatrixOnly"""
    x,y,z=-x,-y,-z                                                     # as in the game's program (0x7FAC10)
    cx,sx,cy,sy,cz,sz=np.cos(x),np.sin(x),np.cos(y),np.sin(y),np.cos(z),np.sin(z)
    X=np.array([[1,0,0],[0,cx,sx],[0,-sx,cx]]);Y=np.array([[cy,0,-sy],[0,1,0],[sy,0,cy]]);Z=np.array([[cz,sz,0],[-sz,cz,0],[0,0,1]]);return Z@X@Y
class Cbn:
    def __init__(s,sp):
        D=GAME+'/Data/';f={x.lower():x for x in os.listdir(D+'CTR')}[f'b{FN.get(sp,sp)}.cbn'];s.b=b=open(D+'CTR/'+f,'rb').read();s.M=ctr.load(sp);s.sp=sp
        L=[l.strip() for l in open(D+'ctrspec27.txt',encoding='latin1')][1:];s.names=[];c=''
        for l in L:
            if l=='E' or not l: continue
            if l[0]=='=': c=l[1:]
            else: s.names.append(c+'/'+l[1:])
        n=len(s.names);s.sets=[];p=0x118
        # one table per anim set; each table ends with the segment offset where the next one starts
        while len(s.sets)<3:
            t=struct.unpack_from(f'<{n+1}I',b,p);s.sets.append(t[:n]);p=44+t[n]
        s.P=s.M['base']['parts'][0];s.par=s.P['parent'];s.W={k:np.array([w[:3] for w in m['parts'][0]['world']]) for k,m in s.M.items()}
        s.eyes=s._eyes()
    def anim(s,k,i):
        o=s.sets[k][i]
        if not o: return None
        o+=44;h=struct.unpack_from('<2I5f4I',s.b,o);fc,nb,na,np_=h[7:];o+=44;ab=struct.unpack_from(f'<{na}I',s.b,o);o+=4*na;pb=struct.unpack_from(f'<{np_}I',s.b,o);o+=4*np_
        F=np.frombuffer(s.b,'<f4',fc*(na+np_)*3,o).reshape(fc,na+np_,3);return dict(dur=h[0],n=fc,ab=ab,pb=pb,A=F[:,:na],P=F[:,na:])
    def pose(s,k,i,f,shape='base'):
        st=s.anim(k,0);a=s.anim(k,i);f=min(f,a['n']-1);nb=len(s.par);A=st['A'][0].copy();P=st['P'][0].copy();A[list(a['ab'])]=a['A'][f];P[list(a['pb'])]=a['P'][f];B=s.W[shape];W=np.zeros((nb,4,3))
        for b in range(nb):
            p=s.par[b];m=B[b]@yxz(A[b][1],A[b][0],A[b][2])
            if p<0: W[b,:3]=m;W[b,3]=P[b]
            else: m=m@np.linalg.inv(B[p]);W[b,:3]=m@W[p,:3];W[b,3]=P[b]@W[p,:3]+W[p,3]
        return W
    def verts(s,W,shape='base'):
        o=[]
        for q in s.M[shape]['parts'][0]['prims']: r=q['raw'][:,:3];o.append(np.einsum('ij,ijk->ik',r,W[q['bone']][:,:3])+W[q['bone']][:,3])
        return o
    def _eyes(s):
        # record: scale, 4x(primitive,3 vertices,3 groups,u,v,present,offset), 3x(wide,closed,open)
        for o in range(len(s.b)-2000 if len(s.b)>200000 else 44,len(s.b)-216): pass
        for o in range(len(s.b)-20000&~3,len(s.b)-216,4):
            r=[struct.unpack_from('<7I2fIf',s.b,o+4+44*k) for k in range(4)];es=struct.unpack_from('<f',s.b,o)[0]
            if .05<es<50 and all(x[0]<4 and max(x[1:4])<3000 and max(x[4:7])<130 and -.01<=x[7]<=1.01 and -.01<=x[8]<=1.01 and x[9]<2 for x in r) and r[0][9] and max(r[0][1:4])>0 and r[0][1]!=r[0][2]: return dict(scale=es,pts=r,lids=struct.unpack_from('<9f',s.b,o+180))
    def eye(s,shape,W=None):
        """[(position,outward normal)] left/right eye centre, left/right lid corner"""
        if s.eyes is None: return []
        v=s.verts(s.world(shape) if W is None else W,shape);o=[]
        for r in s.eyes['pts']:
            a,b,c=(v[r[0]][i] for i in r[1:4]);n=np.cross(c-a,b-a);n/=max(np.linalg.norm(n),1e-9);o.append((a+(b-a)*r[7]+(c-a)*r[8]-n*r[10],-n))
        return o
    def world(s,shape): return np.array([w for w in s.M[shape]['parts'][0]['world']])

class Hand(Cbn):
    """the player's hand: the creatures' mesh format, no animation file, no body shapes. K scales it to a creature's size"""
    K=1/12.8
    def __init__(s,sp='hand'):
        import copy,struct;D=GAME+'/Data/CreatureMesh/';s.sp=sp;s.M={};s.names=[];s.sets=[];s.eyes=None
        import skel
        for m,f in dict(base='Base',evil='Evil',good='Good').items():
            p=f'{D}Hand_Boned_{f}2.l3d';b=open(p,'rb').read();o=skel.loadfile(p);q=struct.unpack_from('<I',b,8)[0];i=struct.unpack_from('<I',b,q)[0];w=np.frombuffer(b,'<u2',65536,q+4).reshape(256,256).astype(int);o['raw4']=[w.astype('<u2')];o['tex']={i:np.stack([(w>>8&15)*17,(w>>4&15)*17,(w&15)*17,(w>>12)*17],-1).astype(np.uint8)}
            P=o['parts'][0]
            for x in P['prims']:
                x['skin']=i;r=np.array(x['raw'],float);r[:,:3]*=s.K;x['raw']=r
            W=np.array([np.array(w_)[:4,:3] for w_ in P['world']],float);W[:,3]*=s.K;P['world']=list(W);s.M[m]=o
        for m in('fat','thin','strong','weak'): s.M[m]=s.M['base']
        s.P=s.M['base']['parts'][0];s.par=s.P['parent'];s.W={k:np.array([w[:3] for w in m['parts'][0]['world']]) for k,m in s.M.items()}
def species(n): return Hand() if n=='hand' else Cbn(n)
