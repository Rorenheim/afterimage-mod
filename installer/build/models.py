"""Completes the mod's models with numbers that are only in the player's own copy of the game.
Some models rest on corners of an original building, and moving models hang on the original skeleton. The mod does not ship those numbers:
its files hold a reference and a remainder that mean nothing without the original mesh pack. usage: models.py ARCHIVE"""
import sys, os, json, struct, zipfile, numpy as np
import l3d, skel
from cfg import OUT


def corners(b, B, i):
    """every corner of an original mesh, in file order"""
    v = [q['v'][:, :3] for p in l3d.mesh(b, B, i)['parts'] if not p['physics'] for q in p['prims'] if len(q['v'])]
    return np.concatenate(v).astype('<f4') if v else np.zeros((0, 3), '<f4')


def bones(b, B, i):
    o, _ = B['MESHES']; W = skel.parse(b, o + struct.unpack_from('<I', b, o + 8 + 4 * i)[0])['parts'][0]['world']; r = b''
    for w in W: m = np.linalg.inv(w[:3]); r += np.concatenate([m, (-w[3] @ m)[None]]).astype('<f4').tobytes()
    return r


def layout(d):
    """where bones and vertices start: (bone table, bone count, vertices, vertex count, vertex size)"""
    nv, ni, nl = struct.unpack_from('<3I', d, 4); o = 24
    for _ in range(nl): o += 8 + 16 * struct.unpack_from('<I', d, o + 4)[0]
    if d[:4] != b'BWM2': return o, 0, o, nv, 24
    k, = struct.unpack_from('<I', d, o); return o + 4, k, o + 4 + 48 * k, nv, 32


def windows(b, B, ids):
    """where light shines out of each building at night: read from the original's own window faces"""
    unit = lambda a: a / max(np.linalg.norm(a), 1e-9); D = b''
    for i in ids:
        P = []; W = []; k = 0
        for p in l3d.mesh(b, B, i)['parts']:
            if p['window']:
                for q in p['prims']:
                    if len(q['f']): P.append(q['v'].astype(float)[q['f']][:, :, :3])
        P = np.concatenate(P)
        while k < len(P):
            p = P[k]; quad = k + 1 < len(P) and sum(min(np.linalg.norm(x - y) for y in P[k + 1]) < .02 for x in p) == 2
            if quad:
                A = np.concatenate([p, P[k + 1]]); lo, hi = A.min(0), A.max(0); mid = (lo[1] + hi[1]) / 2; e = np.ptp(A, axis=0)[[0, 2]]
                ends = lambda X: (X[np.argmin(X[:, [0, 2]] @ e)], X[np.argmax(X[:, [0, 2]] @ e)]); a, z = ends(A[A[:, 1] < mid]); c, d = ends(A[A[:, 1] >= mid])
            else: j = np.argsort(p[:, 1]); a, z = p[j[0]], p[j[1]]; c = d = p[j[2]]
            cen = (a + z + c + d) / 4 if quad else ((a + z) / 2 + c) / 2; ux = (z - a) / 2; vx = ((c + d) / 2 - (a + z) / 2) / 2
            W.append(np.concatenate([cen, [0 if quad else 1], ux / (ux @ ux), [0], vx / (vx @ vx), [0]]).astype('<f4')); k += 2 if quad else 1
        D += struct.pack('<2I', i, min(len(W), 16)) + b''.join(w.tobytes() for w in W[:16])
    return struct.pack('<I', len(ids)) + D


def main(archive):
    b, B = l3d.pack(); out = f'{OUT}/Data/HD/models'; os.makedirs(out, exist_ok=True)
    with zipfile.ZipFile(archive) as z:
        T = json.loads(z.read('fill.json'))
        for e in z.infolist():
            if not e.filename.startswith('Data/'): continue
            n = os.path.basename(e.filename); d = z.read(e); i = int(n.split('s')[0].split('.')[0]) if n.endswith('.hdm') else -1
            if n in T['bones']: o, k, *_ = layout(d); r = bones(b, B, T['bones'][n]); assert len(r) == 48 * k, n; d = d[:o] + r + d[o + 48 * k:]
            if n in T['corners']:
                *_, o, nv, st = layout(d); C = corners(b, B, i).view('<i4'); a = np.frombuffer(bytearray(d), 'u1'); v = a[o:o + nv * st].reshape(nv, st)
                ref = np.frombuffer(z.read(f'refs/{n}'), '<u2'); v[:, :12] = (v[:, :12].copy().view('<i4') + C[ref]).astype('<i4').view('u1').reshape(nv, 12); d = a.tobytes()
            p = os.path.join(OUT, *e.filename.split('/')); os.makedirs(os.path.dirname(p), exist_ok=True); open(p, 'wb').write(d)
        open(out + '/windows.bin', 'wb').write(windows(b, B, T['windows']))
    print('models finished')


if __name__ == '__main__': main(sys.argv[1])
