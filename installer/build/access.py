"""Last step of a land: every town, temple, worship site and quest spot that could be walked to on the original island
can still be walked to. Where the new mountains cut a way off, a ramp is cut along the line that needs the least digging."""
import re
import numpy as np
from scipy import ndimage as nd
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra, connected_components
M, C = 1024, 5.0                                   # walking grid: 5 m
CHECK, RAMP = (30, 40), 26                         # slopes (degrees) that must stay connected; slope of a new ramp
SETTLED = 'ABODE|PLANNED_ABODE|TOWN_CENTRE|NEW_TOWN_FIELD|CITADEL|PLANNED_CITADEL|WORSHIP_SITE|ARENA|SPELL_DISPENSER|NEW_FEATURE|ANIMATED_STATIC|STREET_LANTERN|BONFIRE'
KINDS = 'TOWN_CENTRE|CITADEL|PLANNED_CITADEL|WORSHIP_SITE|ARENA|SPELL_DISPENSER|TOWN'
def _edges(h, land):
    idx = np.arange(M * M).reshape(M, M); I, J, L, D = [], [], [], []
    for dx, dz in ((1, 0), (0, 1), (1, 1), (1, -1)):
        a = (slice(0, M - dx), slice(max(0, -dz), M - max(0, dz))); b = (slice(dx, M), slice(max(0, dz), M - max(0, -dz))); ok = land[a] & land[b]
        I.append(idx[a][ok]); J.append(idx[b][ok]); L.append(np.full(ok.sum(), C * np.hypot(dx, dz))); D.append(np.abs(h[a] - h[b])[ok])
    return [np.concatenate(v) for v in (I, J, L, D)]
def _graph(I, J, W): return coo_matrix((np.r_[W, W], (np.r_[I, J], np.r_[J, I])), shape=(M * M, M * M)).tocsr()
def _places(script, pts):
    P = [(m[1], float(m[2]), float(m[3])) for m in re.finditer(rf'^CREATE_({KINDS})\(.*?"(\d+\.?\d*),(\d+\.?\d*)"', open(script, errors='ignore').read(), re.M)]
    for p in pts:
        if not any(np.hypot(p[0] - x, p[2] - z) < 25 for _, x, z in P): P.append(('QUEST', p[0], p[2]))
    return P
def _snap(x, z, ok, r=4):
    i, j = int(x / C), int(z / C)
    c = [(a * a + b * b, (i + a) * M + j + b) for a in range(-r, r + 1) for b in range(-r, r + 1) if 0 <= i + a < M and 0 <= j + b < M and ok[i + a, j + b]]
    return min(c)[1] if c else None
def blocked(h, o, P, deg):
    """places cut off (or a far longer walk) compared with the original: [(hub cell, place cell, place)]"""
    land = o > .3; I, J, L, D = _edges(o, land); t = np.tan(np.radians(deg)); Go = _graph(I, J, np.where(D <= t * L, L, 0)); Go.eliminate_zeros()
    lab = connected_components(Go, directed=False)[1]; big = (np.bincount(lab)[lab] > 400).reshape(M, M)
    I2, J2, L2, D2 = _edges(h, land); ok = D2 <= t * L2; Gh = _graph(I2[ok], J2[ok], L2[ok])
    groups, bad = {}, []
    for q in P:
        k = _snap(q[1], q[2], big)
        if k is not None: groups.setdefault(lab[k], []).append((q, k))
    for g in groups.values():
        hub = next((k for q, k in g if q[0] in ('TOWN_CENTRE', 'CITADEL', 'PLANNED_CITADEL', 'TOWN')), g[0][1])
        do, dh = dijkstra(Go, indices=hub), dijkstra(Gh, indices=hub)
        bad += [(hub, k, q) for q, k in g if not dh[k] <= do[k] * 1.35 + 40]
    return bad
def _coarse(h): return h.reshape(M, 4, M, 4).mean((1, 3))
def _ceiling(orig, cams):
    """highest ground under each story camera line (as in the land generator)"""
    cap = np.full((4096, 4096), 1e4, np.float32)
    for a, b in cams:
        a, b = np.array(a), np.array(b); L = np.hypot(*(b - a)[[0, 2]]); T = np.linspace(0, 1, max(2, int(L / 1.25))); P = a + (b - a) * T[:, None]
        i = np.clip((P[:, [0, 2]] / 1.25).astype(int), 0, 4095); clear = (P[:, 1] > orig[i[:, 0], i[:, 1]] - .3).cumprod().astype(bool)
        for q, t in zip(P[clear][::4], T[clear][::4]):
            r = 14 + min(t * L * .30, 45); x0, x1 = max(0, int((q[0] - r) / 1.25)), min(4096, int((q[0] + r) / 1.25) + 1); z0, z1 = max(0, int((q[2] - r) / 1.25)), min(4096, int((q[2] + r) / 1.25) + 1)
            X, Z = np.ogrid[x0:x1, z0:z1]; cap[x0:x1, z0:z1] = np.minimum(cap[x0:x1, z0:z1], np.where(np.hypot(X * 1.25 - q[0], Z * 1.25 - q[2]) < r, q[1] - 1.2, 1e4))
    return cap
def _ramps(h, o, bad, keep, cap):
    """cut every blocked way into the 4096 height map h"""
    land = o > .3; hc = _coarse(h); I, J, L, D = _edges(hc, land); t = np.tan(np.radians(RAMP))
    G = _graph(I, J, L + 25 * np.maximum(D - t * L, 0)); paths = []
    for hub in {b[0] for b in bad}:
        _, pre = dijkstra(G, indices=hub, return_predecessors=True); done = set()
        for h0, k, _q in bad:
            if h0 != hub: continue
            p = [k]
            while p[-1] != hub and pre[p[-1]] >= 0 and p[-1] not in done: p.append(pre[p[-1]])
            done.update(p); paths.append(p[::-1])
    mark = np.zeros((4096, 4096), bool); val = np.zeros((4096, 4096), np.float32); tot = np.zeros((4096, 4096), np.float32)
    zc = hc.ravel().copy()
    for p in paths:
        ij = np.array(np.unravel_index(p, (M, M))).T.astype(float)
        if len(ij) < 2: continue
        d = np.r_[0, np.cumsum(np.hypot(*np.diff(ij, axis=0).T) * C)]; z = zc[p]
        reach = t * np.abs(d[:, None] - d[None]); z = ((z[None] + reach).min(1) + (z[None] - reach).max(1)) / 2   # nearest profile no steeper than the ramp
        zc[p] = z                                                                                                   # later ways join this one
        q = ij * 4 + 1.5; s = np.r_[0, np.cumsum(np.hypot(*np.diff(q, axis=0).T))]; u = np.linspace(0, s[-1], int(s[-1] * 2) + 1)
        a, b = np.interp(u, s, q[:, 0]).astype(int), np.interp(u, s, q[:, 1]).astype(int); mark[a, b] = True; val[a, b] = np.interp(u, s, z)
    if not mark.any(): return h
    dist, (a, b) = nd.distance_transform_edt(~mark, return_indices=True); dist = dist.astype(np.float32) * 1.25
    target = val[a, b]; cut = np.abs(nd.gaussian_filter(h, 4) - target)
    fade = nd.gaussian_filter(np.maximum(10, 1.6 * cut).astype(np.float32), 6)
    w = np.clip(1 - (dist - 7) / fade, 0, 1); w = w * w * (3 - 2 * w)
    target = nd.gaussian_filter(target, 3)
    rough = (h - nd.gaussian_filter(h, 3)) * .5                              # keep some grain on the ramp
    land4 = np.repeat(np.repeat(land, 4, 0), 4, 1); w = np.where(land4, w, 0)
    for x, z, r, f in keep:                                                  # settled ground and landmarks stay as they are
        a0, a1 = max(0, int((x - r - f) / 1.25)), min(4096, int((x + r + f) / 1.25) + 2); b0, b1 = max(0, int((z - r - f) / 1.25)), min(4096, int((z + r + f) / 1.25) + 2)
        X, Z = np.ogrid[a0:a1, b0:b1]
        w[a0:a1, b0:b1] *= np.clip((np.hypot(X * 1.25 - x, Z * 1.25 - z) - r) / f, 0, 1)
    new = h * (1 - w) + np.maximum(target + rough, .05) * w
    return np.minimum(new, np.maximum(h, cap)).astype(np.float32)           # never raise ground into a camera shot
def fix(h, orig, script, cams, pts, keep=(), say=print):
    """h, orig: 4096x4096 (x, z); pts: quest script points (x, y, z)"""
    c = (np.arange(M) * 4 + 1.5) / 8; o = nd.map_coordinates(orig[::8, ::8], np.meshgrid(c, c, indexing='ij'), order=1, mode='nearest')
    P = _places(script, pts)
    built = re.findall(rf'^CREATE_(?:{SETTLED})\(.*?"(\d+\.?\d*),(\d+\.?\d*)"', open(script, errors='ignore').read(), re.M)
    keep = list(keep) + [(float(x), float(z), 12, 14) for x, z in set(built)]
    cap = _ceiling(orig, cams)
    for it in range(4):
        bad = {}
        for deg in CHECK:
            for b in blocked(_coarse(h), o, P, deg): bad[b[1]] = b
        say(f'ways to {len(P)} places, pass {it}: {len(bad)} blocked')
        if not bad: break
        h = _ramps(h, o, list(bad.values()), keep, cap)
    return h
