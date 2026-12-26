"""bone weights for a sculpt. weights(v,f,groups,seg,parent) -> [n,4] bones, [n,4] weights.  blender axes"""
import sys,os,numpy as np
H=os.path.dirname(os.path.abspath(__file__));
import paint as P
from scipy.sparse import coo_matrix,diags
NB=51;JAW,EARL,EARR,HEAD=16,18,21,10
SIDE=dict(arm=((8,31,32,33),(9,22,23,24)),hand=((33,34,35,36,37,38,39),(24,25,26,27,28,29,30)),leg=((2,44,45),(3,40,41)),foot=((45,46,47),(41,42,43)))
MID=dict(torso=(0,4,5,6),neck=(6,7,10),tail=(1,48,49,50),fur=(0,4,5,6,7))
SH=dict(torso=3.,neck=3.,arm=7.,hand=7.,leg=7.,foot=6.,tail=5.,fur=4.)
def segs(Wb,par):
    """bone segments in blender axes from the rest pose: joint to the mean of its children"""
    t=np.array([w[3][[0,2,1]] for w in Wb]);s=[]
    for i in range(len(t)):
        ch=[k for k,p in enumerate(par) if p==i];s.append([t[i],t[ch].mean(0) if ch else t[i]+(t[i]-t[par[i]])*.7])
    s[0][1]=t[4];s[7][1]=t[7]+(0,-3,1.);s[6][1]=t[7];s[10][1]=t[10]+(0,-4,2);s[42][1]=t[43];s[46][1]=t[47];s[24][1]=(t[25]+t[26])/2;s[33][1]=(t[34]+t[35])/2;s[1][1]=t[48]
    for a,b in ((43,42),(47,46)): s[a][1]=t[a]+(0,-3.,0)
    return s
def dseg(X,s): a,b=s;v=b-a;t=np.clip((X-a)@v/max(v@v,1e-9),0,1);return np.linalg.norm(X-a-v*t[:,None],axis=1)
def lap(v,f): i=np.r_[f[:,0],f[:,1],f[:,2],f[:,1],f[:,2],f[:,0]];j=np.r_[f[:,1],f[:,2],f[:,0],f[:,0],f[:,1],f[:,2]];A=coo_matrix((np.ones(len(i)),(i,j)),shape=(len(v),)*2).tocsr();A.data[:]=1;return diags(1/np.maximum(np.asarray(A.sum(1)).ravel(),1))@A
def weights(v,f,G,seg,smooth=9):
    v=np.asarray(v,float);D=P.groups_dist([g for g in G if g.join>=0],v);S=P.soft(D,list(D),.9);W=np.zeros((len(v),NB));d=np.array([dseg(v,s) for s in seg]).T+.35;R=v[:,0]>0
    def put(k,B,sh):
        q=(d[:,B].min(1,keepdims=True)/d[:,B])**sh;q/=q.sum(1,keepdims=True);W[:,B]+=q*k[:,None]
    hd=np.zeros(len(v))
    for n in S:
        if n in SIDE:
            for s,B in enumerate(SIDE[n]): put(S[n]*(R==(s==1)),list(B),SH[n])
        elif n=='fur':          # locks hang on whatever limb they grow from
            for s,B in enumerate(((0,4,5,6,7,8,31,32,2,44,45),(0,4,5,6,7,9,22,23,3,40,41))): put(S[n]*(R==(s==1)),list(B),6.)
        elif n in MID: put(S[n],list(MID[n]),SH[n])
        else: hd+=S[n]
    W[:,HEAD]+=hd
    L=lap(v,f);hold=np.clip(hd*3-2,0,1)[:,None]
    for _ in range(smooth): W=(W*.5+L@W*.5)*(1-hold)+W*hold
    return W,S,D
def top4(W):
    b=np.argsort(-W,1)[:,:4];w=np.take_along_axis(W,b,1);w[w<.004]=0;return b.astype('u1'),(w/w.sum(1,keepdims=True)).astype('f4')
SW=[0,2,1]
def mats(W): M=np.zeros((len(W),4,4));M[:,:4,:3]=W[:,:4][:,:,:3];M[:,3,3]=1;return M
def skin(v,W,rest,pose):
    """v in blender axes, row vector matrices in game axes"""
    K=np.linalg.inv(mats(rest))@mats(pose);h=np.c_[np.asarray(v,float)[:,SW],np.ones(len(v))];o=np.zeros((len(v),3))
    for b in range(NB):
        m=W[:,b]>0
        if m.any(): o[m]+=W[m,b,None]*(h[m]@K[b])[:,:3]
    return o[:,SW]
