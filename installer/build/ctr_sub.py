"""triangle edge lists"""
import numpy as np
def edges(F):
    E=np.concatenate([F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]]);U,inv,c=np.unique(np.sort(E,1),axis=0,return_inverse=True,return_counts=True);return U,inv.reshape(3,-1).T,c
