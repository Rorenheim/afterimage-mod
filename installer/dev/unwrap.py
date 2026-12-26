"""Texture layout of the two advisors, made once by the author in Blender. blender -b --factory-startup -P unwrap.py -- rig.npz uv.npz : texture layout, the head gets twice the resolution"""
import bpy,sys,numpy as np
a=sys.argv[sys.argv.index('--')+1:];Z=np.load(a[0]);v,f=Z['rest'].astype('f4'),Z['f'];us=Z['us'] if 'us' in Z.files else None;hb=None if us is not None else np.isin(np.take_along_axis(Z['b'],Z['w'].argmax(1)[:,None],1)[:,0],(10,11,16,17,18,19,20,21))
bpy.ops.wm.read_factory_settings(use_empty=True);m=bpy.data.meshes.new('s');m.from_pydata(v.tolist(),[],f.tolist());o=bpy.data.objects.new('s',m);bpy.context.scene.collection.objects.link(o);bpy.context.view_layer.objects.active=o;o.select_set(True)
bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT');bpy.ops.uv.smart_project(angle_limit=1.22,island_margin=0.,area_weight=.4,correct_aspect=False,scale_to_bounds=False);bpy.ops.uv.average_islands_scale();bpy.ops.object.mode_set(mode='OBJECT')
u=np.empty(len(f)*6,'f4');m.uv_layers[0].uv.foreach_get('vector',u);u=u.reshape(-1,3,2)
# islands
import collections
key={};par=list(range(len(f)))
def fd(x):
    while par[x]!=x: par[x]=par[par[x]];x=par[x]
    return x
for t in range(len(f)):
    for k in range(3):
        i,j=int(f[t,k]),int(f[t,(k+1)%3]);p,q=tuple(np.round(u[t,k],5)),tuple(np.round(u[t,(k+1)%3],5));e=(min((i,p),(j,q)),max((i,p),(j,q)))
        if e in key: par[fd(t)]=fd(key[e])
        else: key[e]=t
r=np.array([fd(t) for t in range(len(f))]);ht=hb[f].mean(1) if us is None else us
for g in np.unique(r):
    k=r==g
    if us is not None: c=u[k].reshape(-1,2).mean(0);u[k]=(u[k]-c)*ht[k].mean()+c
    elif ht[k].mean()>.5: c=u[k].reshape(-1,2).mean(0);u[k]=(u[k]-c)*1.9+c
m.uv_layers[0].uv.foreach_set('vector',u.ravel());bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT');bpy.ops.uv.select_all(action='SELECT');bpy.ops.uv.pack_islands(margin=.0022,rotate=True);bpy.ops.object.mode_set(mode='OBJECT');u=u.ravel();m.uv_layers[0].uv.foreach_get('vector',u);np.savez(a[1],uv=u.reshape(-1,3,2));print('UV islands',len(np.unique(r)),'range',u.min(),u.max())
