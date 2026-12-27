"""Roads: every flat spot a building fits on, every settlement and every quest spot gets a smooth way to the main ground of its island."""
import sys, os, re
import numpy as np
from scipy import ndimage as nd
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra
import access, reach
from access import M, C
GRADE, HALF, BANK = np.tan(np.radians(16.5)), 11., np.tan(np.radians(46))           # steepest road, half of its flat width in metres
STEPS = [(1, 0), (0, 1), (1, 1), (1, -1), (2, 1), (1, 2), (2, -1), (1, -2), (3, 1), (1, 3), (3, -1), (1, -3), (3, 2), (2, 3), (3, -2), (2, -3)]
class Net:
    """walking graph over the land cells only, refreshed after every road"""
    def __init__(s, land, mul):
        s.id = np.full((M, M), -1); s.cell = np.flatnonzero(land); s.id.ravel()[s.cell] = np.arange(len(s.cell)); s.E = []
        for dx, dz in STEPS:
            a, b = np.unravel_index(s.cell, (M, M)); ok = (a + dx < M) & (b + dz >= 0) & (b + dz < M); f = s.cell[ok]; t = f + dx * M + dz; k = land.ravel()[t]; f, t = f[k], t[k]; s.E.append((f, t, np.full(len(f), C * np.hypot(dx, dz)), (mul.ravel()[f] + mul.ravel()[t]) / 2))
        s.f, s.t, s.L, _ = [np.concatenate(v) for v in zip(*s.E)]; s.i, s.j = s.id.ravel()[s.f], s.id.ravel()[s.t]; s.n = len(s.cell); s.weigh(mul)
    def weigh(s, mul): m = mul.ravel(); s.m = (m[s.f] + m[s.t]) / 2
    def route(s, hc, src, goal, steep=12):
        h = hc.ravel(); w = (s.L + steep * np.maximum(np.abs(h[s.f] - h[s.t]) - GRADE * s.L, 0)) * s.m; G = coo_matrix((np.r_[w, w], (np.r_[s.i, s.j], np.r_[s.j, s.i])), shape=(s.n, s.n)).tocsr()
        D, pre, _ = dijkstra(G, indices=s.id.ravel()[src], min_only=True, return_predecessors=True); g = s.id.ravel()[goal]; g = g[g >= 0]
        if not len(g) or not np.isfinite(D[g].min()): return None
        p = [g[D[g].argmin()]]
        while pre[p[-1]] >= 0: p.append(pre[p[-1]])
        i, j = np.unravel_index(s.cell[p[::-1]], (M, M)); n = np.maximum(np.abs(np.diff(i)), np.abs(np.diff(j))); t = np.concatenate([np.arange(k) / k + a for a, k in enumerate(n)] + [[len(n)]]) if len(n) else np.zeros(1)      # every cell on the way
        u = np.arange(len(i)); return np.rint(np.interp(t, u, i)).astype(int) * M + np.rint(np.interp(t, u, j)).astype(int)
def profile(z, top, d):
    """nearest profile through the ground no steeper than a road, fixed at both ends, below the camera lines"""
    L = d[-1]; z0, z1 = z[0], z[-1]; t = max(GRADE, abs(z1 - z0) / max(L, 1) * 1.02); r = t * np.abs(d[:, None] - d[None]); z = ((z[None] + r).min(1) + (z[None] - r).max(1)) / 2; z = np.minimum(z, (top[None] + r).min(1))
    return np.clip(z, np.maximum(z0 - t * d, z1 - t * (L - d)), np.minimum(z0 + t * d, z1 + t * (L - d))), t
def carve(h, hc, p, land, keep, cap, lock, inland, rough):
    """lay one road into the 1.25 m map h (and its 5 m copy hc)"""
    ij = np.array(np.unravel_index(p, (M, M))).T.astype(float); s = np.r_[0, np.cumsum(np.hypot(*np.diff(ij, axis=0).T))]; u = np.linspace(0, s[-1], max(2, int(s[-1]) + 1)); q = np.stack([np.interp(u, s, ij[:, k]) for k in (0, 1)], 1)
    ends = np.minimum(np.arange(len(q)), np.arange(len(q))[::-1])
    if len(q) > 6: g = nd.gaussian_filter1d(q, 2.2, axis=0, mode='nearest'); q = q + (g - q) * np.clip(ends / 4, 0, 1)[:, None]      # round the corners, ends stay
    d = np.r_[0, np.cumsum(np.hypot(*np.diff(q, axis=0).T) * C)]; at = lambda a: nd.map_coordinates(a, q.T, order=1, mode='nearest'); z = at(hc); z, t = profile(z, np.maximum(at(cap[1::4, 1::4]) - .4, z), d)
    if len(z) > 8: g = nd.gaussian_filter1d(z, 1.6, mode='nearest'); z = z + (g - z) * np.clip(ends / 3, 0, 1)
    v = np.linspace(0, d[-1], int(d[-1] * 2) + 2); a = (np.interp(v, d, q[:, 0]) * 4 + 1.5).astype(int).clip(0, 4095); b = (np.interp(v, d, q[:, 1]) * 4 + 1.5).astype(int).clip(0, 4095); zz = np.interp(v, d, z)
    x0, x1 = max(0, (a.min() - 92) // 4 * 4), min(4096, (a.max() + 96) // 4 * 4); y0, y1 = max(0, (b.min() - 92) // 4 * 4), min(4096, (b.max() + 96) // 4 * 4); W = (slice(x0, x1), slice(y0, y1)); g = h[W]
    mark = np.zeros(g.shape, bool); val = np.zeros(g.shape, np.float32); mark[a - x0, b - y0] = True; val[a - x0, b - y0] = zz
    dist, (ia, ib) = nd.distance_transform_edt(~mark, return_indices=True); dist = dist.astype(np.float32) * 1.25; target = val[ia, ib]; near = np.exp(-(dist / 5) ** 2)
    target = np.where(near > 1e-3, nd.gaussian_filter(target * near, 3) / np.maximum(nd.gaussian_filter(near, 3), 1e-6), target)
    far = np.maximum(dist - HALF, 0); room = far * BANK + far * far * .02                          # cut and fill banks: ground further off only moves where the bank meets it
    bed = target + (g - nd.gaussian_filter(g, 3)) * .15; new = np.clip(g, bed - room, bed + room)
    new = new + rough[W] * np.clip(np.abs(new - g) / 4, 0, 1) * np.clip((dist - HALF - 2) / 8, 0, 1)     # banks stay rocky
    k = np.clip(nd.gaussian_filter((np.abs(new - g) > .05).astype(np.float32), 2) * 1.5, 0, 1) * np.clip((dist - HALF + 2) / 4, 0, 1); new = new + (nd.gaussian_filter(new, 1.5) - new) * k * .5
    w = nd.zoom(inland[x0 // 4:x1 // 4, y0 // 4:y1 // 4], 4, order=1, grid_mode=True, mode='nearest') * (1 - lock[W]) * np.clip((110 - dist) / 10, 0, 1).astype(np.float32)
    for x, z, r, f in keep:
        if x0 * 1.25 - r - f < x < x1 * 1.25 + r + f and y0 * 1.25 - r - f < z < y1 * 1.25 + r + f:
            X, Z = np.ogrid[x0:x1, y0:y1]; w = w * np.clip((np.hypot(X * 1.25 - x, Z * 1.25 - z) - r) / f, 0, 1)
    new = g * (1 - w) + np.maximum(new, .3) * w; h[W] = np.minimum(new, np.maximum(g, cap[W])); hc[x0 // 4:x1 // 4, y0 // 4:y1 // 4] = h[W].reshape(g.shape[0] // 4, 4, g.shape[1] // 4, 4).mean((1, 3)); lock[W] = np.maximum(lock[W], np.clip((HALF + 1 - dist) / 4, 0, 1)); return t
def steep(h, ij, pad=12):
    """slope test of the 5 m cells ij, as in reach.look, on the window around them -> window, their local indices, too steep?"""
    a, b = [np.maximum(v.min() - pad, 0) for v in ij], [np.minimum(v.max() + pad + 1, M) for v in ij]; W = (slice(a[0] * 4, b[0] * 4), slice(a[1] * 4, b[1] * 4)); k, l = b[0] - a[0], b[1] - a[1]
    gx, gz = np.gradient(nd.gaussian_filter(h[W], 1.6), 1.25); q = np.partition(np.degrees(np.arctan(np.hypot(gx, gz))).reshape(k, 4, l, 4).transpose(0, 2, 1, 3).reshape(k, l, 16), 12, -1)[..., 12]
    ok = nd.binary_opening(q <= reach.WALK, np.ones((2, 2))); at = (ij[0] - a[0], ij[1] - a[1]); return W, at, ~ok[at]
def mend(h, hc, p, cap, keep, tries=5):
    """ease the spots of a new road that came out too steep (hairpins, junctions) -> number of its cells in order that can be walked"""
    ij = np.unravel_index(p, (M, M))
    for t in range(tries + 1):
        W, at, bad = steep(h, ij)
        if not bad.any(): return len(p)
        if t == tries: return int(bad.argmax())
        g = h[W]; m = np.zeros((g.shape[0] // 4, g.shape[1] // 4), bool); m[at[0][bad], at[1][bad]] = True
        d = nd.zoom(nd.distance_transform_edt(~m).astype(np.float32), 4, order=1, grid_mode=True, mode='nearest') * C; w = np.clip((20 + 4 * t - d) / 14, 0, 1)
        for x, z, r, f in keep:
            if W[0].start * 1.25 - 20 < x < W[0].stop * 1.25 + 20 and W[1].start * 1.25 - 20 < z < W[1].stop * 1.25 + 20: X, Z = np.ogrid[W[0], W[1]]; w = w * np.clip((np.hypot(X * 1.25 - x, Z * 1.25 - z) - r) / f, 0, 1)
        w = w * np.clip((g - .2) / .5, 0, 1); new = np.maximum(g + (nd.gaussian_filter(g, 6 + 2 * t) - g) * w, np.minimum(g, .5)); h[W] = np.minimum(new, np.maximum(g, cap[W])); hc[W[0].start // 4:W[0].stop // 4, W[1].start // 4:W[1].stop // 4] = h[W].reshape(m.shape[0], 4, m.shape[1], 4).mean((1, 3))
def wanted(bad): return [b for b in bad if b[0] != 'site' or b[3] >= 4]
def fix(h, land_name, P, orig, cams, objs, landmarks=(), say=print, passes=10):
    cap = access._ceiling(orig, cams); view = np.maximum(h, np.minimum(cap, 1e4) - .3).astype(np.float32); tight = np.where(nd.maximum_filter((h - cap)[1::4, 1::4], 3) > -1, 4., 1.); cap = np.where(h > cap + 2, 1e4, cap).astype(np.float32); rough = np.clip((h - nd.gaussian_filter(h, 5)) * .7, -4, 4); keep = [(x, z, min(r, 11), 9) for x, z, r in objs if 8 <= r < 60]; X, Z = np.ogrid[:M, :M]
    built = np.zeros((M, M), bool); first = best = None
    for x, z, r, f in keep: built |= np.hypot(X * C - x, Z * C - z) < r + 8
    for it in range(passes + 1):
        np.minimum(h, view, out=h); hc, land, g, wide, lab, site = reach.look(h); isle, area, main, s2, bad = reach.targets(land_name, hc, land, lab, site, P); bad = wanted(bad); first = first or bad; cost = sum(1 if b[0] in ('site', 'QUEST') else 5 for b in bad)
        if best is None or cost < best[0]: best = cost, h.copy(), bad, it
        say(f'  pass {it}: {len(bad)} cut off ({sum(b[0] == "site" for b in bad)} building spots)', flush=True)
        if not bad or it == passes or it - best[3] > 2: return best[1], first, best[2]
        mul = np.where(built, 30., 1.) * np.where(nd.binary_erosion(land, reach.disc(3)), 1., 5.) * tight; net = Net(land, mul); road = main.copy(); hc = hc.copy(); inland = np.clip(nd.distance_transform_edt(land) / 2 - .2, 0, 1).astype(np.float32)
        lock = nd.zoom(np.clip(nd.gaussian_filter((nd.binary_erosion(main, reach.disc(1)) | (site & ~nd.binary_dilation(~site))).astype(np.float32), .7) * 1.6 - .3, 0, 1), 4, order=1, grid_mode=True, mode='nearest'); away = nd.distance_transform_edt(~main); n = 0; worst = 0; short = 0
        for kind, a, b, size in sorted(bad, key=lambda q: away[q[1], q[2]]):
            if kind == 'site':
                m = s2 == s2[a, b]; i = nd.binary_erosion(m, reach.disc(1)); goal = i if i.any() else m
            else:
                r = np.hypot(X - a, Z - b); goal = land & (r <= reach.R.get(kind, 2)); goal = goal & ~built if (goal & ~built).any() else goal
                if not goal.any(): goal = r == np.where(land, r, 1e9).min()
            if (goal & road).any(): continue
            home = isle == isle[tuple(np.argwhere(goal)[0])]; ends = np.flatnonzero(goal); rise = lambda p: abs(np.diff(hc.ravel()[p[[0, -1]]])[0]) / max(1, C * np.hypot(*np.diff(np.array(np.unravel_index(p, (M, M))), axis=1)).sum())
            if not (road & home).any(): continue
            for go in range(4):
                src = np.flatnonzero(road & home); p = net.route(hc, src, ends)
                if p is None or len(p) < 2: break
                if rise(p) > GRADE * 1.05:                                                         # too short for its climb: go by the lie of the land and take a longer way
                    soft = nd.gaussian_filter(hc, 2.5)
                    for f in (30, 120):
                        q = net.route(soft, src, ends, f); p = q if rise(q) < rise(p) else p
                q = np.array(np.unravel_index(p, (M, M))); B = tuple(slice(max(0, v.min() - 25), v.max() + 26) for v in q); F = tuple(slice(v.start * 4, v.stop * 4) for v in B); old = h[F].copy(), hc[B].copy(), lock[F].copy()
                t = carve(h, hc, p, land, keep, cap, lock, inland, rough); k = mend(h, hc, p, cap, keep)
                if k == len(p) or go == 3: road.ravel()[p[:k]] = True; n += 1; short += k < len(p); worst = max(worst, t); break
                h[F], hc[B], lock[F] = old; x, z = q[:, k]; mul = np.where(np.hypot(X - x, Z - z) < 5, mul * 5, mul); net.weigh(mul)      # does not work out here: try another way round
        say(f'  {n} roads, {short} unfinished, steepest {np.degrees(np.arctan(worst)):.0f} degrees', flush=True)
