"""HD player's temple -> Data/HD/citadel.bin
A fine mesh is tied to the original cage (3 cage vertices + weights), so the game's own good/evil/size blending drives it. Surfaces: citadel_tex.py"""
import sys,os,json,struct,numpy as np
from scipy import ndimage as nd
from cfg import OUT,GAME,pmap;import citadel;S=1024;
sg=lambda h:np.array([int(h[i:i+2],16)/255 for i in(0,2,4)])
import citadel_tex
KIND={(0,0):0,(1,0):1,(2,0):2,(3,0):3,(0,1):4,(1,1):5,(2,1):6,(3,1):7,(0,2):8}
DT=np.dtype([('i','<u2',4),('b','<u2',2),('uv','<u2',2),('o','<f2',4),('n','i1',4)])
def mesh():
    """cage vertices with their place in the cell, and the cells: triangles that share vertices"""
    d=citadel.load('b_temple22');P=[];UV=[];cells=[];o=0
    for pi,p in enumerate(d['parts']):
        if p['physics']:continue
        for qi,q in enumerate(p['prims']):
            v=np.array(q['v']);uv=np.zeros((len(v),2))
            if not p['status']:
                pol=pi==3 and qi<6;par=list(range(len(v)))
                def find(a):
                    while par[a]!=a:a=par[a]
                    return a
                for t in q['f']:
                    for a in t[1:]:par[find(a)]=find(t[0])
                g={}
                for t in q['f']:
                    m=v[t,3:5].mean(0)*4;fl=np.floor(m);g.setdefault((find(t[0]),KIND[(int(fl[0]),int(fl[1]))],tuple(fl)),[]).append(t);uv[t]=np.clip(v[t,3:5]*4-fl,0,1)
                for ci,((_,k,_f),T) in enumerate(g.items()):
                    T=np.array(T);
                    if pi==2: # gate posts: the original maps every face to one line of the texture, the parts need whole faces
                        q=np.unique(T);uv[q]=[(0,1),(1,1),(1,0),(0,0)]
                    if T.shape[0]: X=v[np.unique(T),:3];c=X.mean(0);y0=X[:,1].min();near=lambda *a:any(abs(y0-b)<.12 for b in a);main=pol and k==6 and near(27.,33.2,45.7,56.5) and len(T)==2
                    e1=v[T[:,1],:3]-v[T[:,0],:3];e2=v[T[:,2],:3]-v[T[:,0],:3];nm=np.cross(e1,e2).sum(0);nm=nm/max(np.linalg.norm(nm),1e-9)
                    cells.append(dict(part=(pi,ci),up=float(nm[1]),X=v[T,:3].copy(),t=T+o,uv=uv[T].copy(),k=k,i=int(round(np.arctan2(c[2],c[0])/(2*np.pi/14)))%14,row=int(y0*3)%97,pol=pol,info=dict(tower=pol,eave=pol and k==6 and near(27.,33.2,45.7,56.5),main=main,dorm=main and near(27.,45.7),big=pol and near(14.7))))
            P.append(v[:,:3]);UV.append(uv);o+=len(v)
    return np.concatenate(P),np.concatenate(UV),cells
def locate(c,a):
    """anchors (u, v) -> triangle of the cell and weights; ok = inside the cell"""
    best=np.full(len(a),-9.);ti=np.zeros(len(a),int);W=np.zeros((len(a),3))
    for n,q in enumerate(c['uv']):
        M=np.array([[*q[0],1],[*q[1],1],[*q[2],1]]).T
        if abs(np.linalg.det(M))<1e-6:continue
        w=(np.linalg.inv(M)@np.c_[a,np.ones(len(a))].T).T;m=w.min(1);b=m>best+1e-6;best=np.where(b,m,best);ti=np.where(b,n,ti);W=np.where(b[:,None],w,W)
    W=np.clip(W,0,None);return ti,W/np.maximum(W.sum(1,keepdims=True),1e-9),best>-.06
def pack(c,ti,w,k,uv,off,nor):
    a=np.zeros(len(ti),DT);a['i'][:,:3]=c['t'][ti];a['i'][:,3]=k;a['b']=np.round(w[:,:2]*65535);a['uv']=np.round(np.clip(uv,0,1)*65535);a['o']=off;a['n'][:,:3]=np.round(nor*127);return a
def cellmesh(j):
    import citadel_kit
    c,d=j;V=[];I=[];nv=0;fl=int(c['pol'])<<8;k=c['k'];N=(1 if k==8 else (14,8,4)[2-d] if c['pol'] else (16,8,3)[2-d])
    arm=6<=c['part'][0]<=10
    if k!=8 and c['part'][0]!=2:
        g=[(i,j) for i in range(N+1) for j in range(N+1-i)];ix={x:n for n,x in enumerate(g)};b=np.array([[i/N,j/N,1-(i+j)/N] for i,j in g]);f=np.array([(ix[i,j],ix[i+1,j],ix[i,j+1]) for i in range(N) for j in range(N-i)]+[(ix[i+1,j],ix[i+1,j+1],ix[i,j+1]) for i in range(N) for j in range(N-1-i)])
        for n,q in enumerate(c['uv']): V.append(pack(c,np.full(len(b),n),b,k|fl|512,(b@q)*([.6,1] if arm else [1,1])+([.2,0] if arm else [0,0]),(0,0,0,1),np.zeros((len(b),3))));I.append(f+nv);nv+=len(b)
    if k==7:
        a=citadel_kit.archstones(c,d)
        if a: ti,w,tex,uv,off,nor,F=a;V.append(pack(c,ti,w,tex|fl,uv,off,nor));I.append(F+nv);nv+=len(ti)
    K=citadel_kit.base_cell(c,d) if c['part'][0] in(2,5,6,7,8,9,10) else citadel_kit.build_cell(k,c['row'],c['i'],d,c['info'])
    if K.n:
        A=np.concatenate(K.A);ti,w,ok=locate(c,A);F=np.concatenate(K.I);F=F[ok[F].all(1)]
        if len(F): u,inv=np.unique(F,return_inverse=True);V.append(pack(c,ti[u],w[u],np.concatenate(K.K)[u]|fl,np.concatenate(K.T)[u],np.concatenate(K.O)[u],np.concatenate(K.N)[u]));I.append(inv.reshape(-1,3)+nv);nv+=len(u)
    return np.concatenate(V) if V else np.zeros(0,DT),np.concatenate(I) if I else np.zeros((0,3),int)
def cells_(q): return [cellmesh(x) for x in q]
def main():
    
    H,C=citadel_tex.build();P,UV,cells=mesh();ks=[]
    # cage vertices at the same place share one normal; the engine blends 16 shapes, so test the grouping on all of them
    for f in citadel.names():
        d=citadel.load(f);q=np.concatenate([np.array(x['v'])[:,:3] for p in d['parts'] if not p['physics'] for x in p['prims']]);assert len(q)==len(P);ks.append(np.unique(q.round(2),axis=0,return_inverse=True)[1].ravel())
    grp=np.unique(np.stack(ks,1),axis=0,return_inverse=True)[1].ravel();ct=np.concatenate([c['t'] for c in cells]);pol=np.concatenate([[c['pol']]*len(c['t']) for c in cells])
    V=[];I=[];L=[];nv=ni=0
    J=pmap(cells_,[[(c,d) for c in cells[k::16]] for d in(2,1,0) for k in range(16)],8,.6)
    for m,(px,d) in enumerate(((420,2),(150,1),(0,0))):
            s=ni;o=[None]*len(cells)
            for k in range(16): o[k::16]=J[m*16+k]
            for v,f in o: V.append(v);I.append((f+nv).astype(np.uint32).ravel());nv+=len(v);ni+=f.size
            L.append((px,s,ni-s))
    V=np.concatenate(V);I=np.concatenate(I)
    with open(f'{OUT}/Data/HD/citadel.bin','wb') as f:
        f.write(struct.pack('<4s6I',b'BWC2',S,len(P),len(ct),len(V),len(I),len(L)))
        for a in L:f.write(struct.pack('<fII',*a))
        f.write(grp.astype('<u4').tobytes());f.write((ct|(pol[:,None].astype(np.int64)<<16)).astype('<u4').tobytes());f.write(UV.astype('<f4').tobytes());f.write(V.tobytes());f.write(I.astype('<u4').tobytes());f.write(np.round(np.clip((H+1.25)/2,0,1)*65535).astype('<u2').tobytes());f.write(np.round(np.clip(C,0,1)*255).astype(np.uint8).tobytes())
    print('cells',len(cells),'triangles',[x[2]//3 for x in L],'vertices',len(V),'MB',os.path.getsize(f'{OUT}/Data/HD/citadel.bin')>>20)
if __name__=='__main__': main()
