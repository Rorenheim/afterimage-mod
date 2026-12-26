"""Author's tool: finished models -> release archive without the original's numbers. pack_models.py FINISHED/Data/HD ARCHIVE"""
import sys, os, json, struct, zipfile, numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'build'))
import models, l3d
from scipy.spatial import cKDTree
src, out = sys.argv[1:3]; b, B = l3d.pack(); T = dict(bones={}, corners=[], windows=[]); R = {}; J = []
SK = {}
for j in range(struct.unpack_from('<I', b, B['MESHES'][0] + 4)[0]):
    try: SK[j] = models.bones(b, B, j)
    except Exception: pass                                   # meshes without a skeleton
w = open(src + '/models/windows.bin', 'rb').read(); o = 4
for _ in range(struct.unpack_from('<I', w)[0]): i, k = struct.unpack_from('<2I', w, o); T['windows'].append(i); o += 8 + 48 * k
print('windows rebuilt identically:', models.windows(b, B, T['windows']) == w)
for n in sorted(os.listdir(src + '/models')):
    if n == 'windows.bin' or not n.endswith(('.hdm', '.bin')): continue
    d = open(f'{src}/models/{n}', 'rb').read()
    if n.endswith('.hdm'):
        i = int(n[:-4].split('s')[0]); bo, k, o, nv, st = models.layout(d)
        if k:
            t = np.frombuffer(d, '<f4', 12 * k, bo); best = min((float(np.abs(np.frombuffer(r, '<f4') - t).max()), abs(j - i), j) for j, r in SK.items() if len(r) == 48 * k)
            assert best[0] < 1e-4, (n, best); T['bones'][n] = best[2]; d = d[:bo] + bytes(48 * k) + d[bo + 48 * k:]
        C = models.corners(b, B, i)
        if len(C):
            a = np.frombuffer(bytearray(d), 'u1'); v = a[o:o + nv * st].reshape(nv, st); P = v[:, :12].copy().view('<f4'); q = cKDTree(P).query(np.unique(C, axis=0))[0]; hits = int((q < 2e-3).sum())
            if hits >= 4 or hits / len(q) > .04:
                ref = cKDTree(C).query(P)[1]; assert len(C) < 65536; v[:, :12] = (P.view('<i4') - C.view('<i4')[ref]).astype('<i4').view('u1').reshape(nv, 12)
                d = a.tobytes(); R[n] = ref.astype('<u2').tobytes(); T['corners'].append(n); print(n, 'shares', hits, 'of', len(q), 'corners')
    J.append((f'Data/HD/models/{n}', d))
J.append(('Data/HD/ground.bin', open(src + '/ground.bin', 'rb').read()))
with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED, compresslevel=6) as z:
    z.writestr('fill.json', json.dumps(T))
    for n, r in R.items(): z.writestr('refs/' + n, r)
    for n, d in J: z.writestr(n, d)
print(len(J), 'files', os.path.getsize(out) >> 20, 'MB;', len(T['bones']), 'skeletons and', len(T['corners']), 'corner sets left out')
