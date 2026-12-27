"""The player's own island heights -> 4096x4096 height map (1.25 m), keeping gameplay ground and camera views. usage: land.py Land1"""
import sys, os, re, struct, time
import numpy as np
from numba import njit, prange, set_num_threads
from scipy import ndimage as nd
import chl, access, roads
from cfg import GAME,OUT
set_num_threads(min(12,os.cpu_count() or 1))
BW = GAME
N, CS = 4096, 1.25; t0 = time.time()
def say(*a): print(f'{time.time()-t0:5.1f}s', *a, flush=True)
def load_lnd(land):
    b = open(f'{BW}/Data/Landscape/{lnd(land)}.lnd', 'rb').read(); n, = struct.unpack_from('<I', b, 0); lr = struct.unpack_from('<6I', b, 1028)[5]; off = 1052
    for _ in range(lr): off += 16 + struct.unpack_from('<I', b, off + 16)[0]
    H = np.zeros((513, 513), np.float32); W = np.ones((513, 513), bool)
    for k in range(n - 1):
        o = off + k * 2520; c = np.frombuffer(b, np.uint8, 17 * 17 * 8, o).reshape(17, 17, 8); gx, gz = struct.unpack_from('<2i', b, o + 0x914)
        H[gx*16:gx*16+17, gz*16:gz*16+17] = np.maximum(H[gx*16:gx*16+17, gz*16:gz*16+17], c[..., 4]); W[gx*16:gx*16+16, gz*16:gz*16+16] = (c[:16, :16, 6] & 0x10) > 0
    return H, W
KIND = []
MP = dict(MPM_2P_1='TwoGods', MPM_3P_1='ThreeGods', MPM_4P_1='FourGods')
def lnd(land): return f'Multi_Player/{land}' if land in MP else land
def script(land): return f'{BW}/Scripts/Playgrounds/{MP[land]}.txt' if land in MP else f'{BW}/Scripts/{land}.txt'
# designed landmarks that must keep their shape: (x, z, radius, fade)
KEEP = dict(Land3=[(2440, 3120, 130, 45)], Land5=[(3920, 2160, 190, 70)])
def positions(land):
    """fixed things on the land: (x, z, radius)"""
    rad = dict(CREATE_ABODE=16, CREATE_TOWN_CENTRE=30, CREATE_NEW_TOWN_FIELD=22, CREATE_PLANNED_CITADEL=75, CREATE_ARENA=60, CREATE_STREAM_POINT=5, CREATE_NEW_FEATURE=14, CREATE_VILLAGER_POS=8, CREATE_DRINK_WAYPOINT=6, CREATE_PLANNED_ABODE=16, CREATE_BONFIRE=8, CREATE_TOWN_FISH_FARM=18, CREATE_ANIMATED_STATIC=25, CREATE_MOBILE_STATIC=4, CREATE_MOBILEOBJECT=4, CREATE_POT=5, CREATE_STREET_LANTERN=4, CREATE_CITADEL=75, CREATE_WORSHIP_SITE=32, CREATE_SPELL_DISPENSER=14, SET_TOWN_CONGREGATION_POS=20, START_CAMERA_POS=10, CREATE_TOWN_VILLAGER=8, CREATE_TOWN=20) if land != 'Land1' else dict(CREATE_ABODE=16, CREATE_TOWN_CENTRE=30, CREATE_NEW_TOWN_FIELD=22, CREATE_PLANNED_CITADEL=75, CREATE_ARENA=60, CREATE_STREAM_POINT=5, CREATE_NEW_FEATURE=14, CREATE_VILLAGER_POS=8, CREATE_DRINK_WAYPOINT=6, CREATE_PLANNED_ABODE=16, CREATE_BONFIRE=8, CREATE_TOWN_FISH_FARM=18, CREATE_ANIMATED_STATIC=25, CREATE_MOBILE_STATIC=4, CREATE_MOBILEOBJECT=4, CREATE_POT=5, CREATE_STREET_LANTERN=4)
    P = []
    for m in re.finditer(r'^([A-Z_]+)\(.*?"(\d+\.?\d*),(\d+\.?\d*)"', open(script(land), errors='ignore').read(), re.M):
        if m[1] in rad and float(m[2]) > 1: P.append((float(m[2]), float(m[3]), rad[m[1]])); KIND.append(m[1])
    return P
def cameras(land, h):
    """(camera, focus) pairs that make sense on this land"""
    if land in MP: return [], []
    other = [f'land{i}' for i in '12345t' if f'land{i}' != land.lower()] + [f'landcontrol{i}' for i in '12345t' if f'land{i}' != land.lower()] + [f'l{i}.txt' for i in '12345' if f'land{i}' != land.lower()]
    r = [x for x in chl.load(f'{BW}/Scripts/Quests/challenge.chl') if not any(o in x[1].lower() for o in other)]; at = lambda p: h[min(4095, int(p[0] / CS)), min(4095, int(p[2] / CS))]
    cam = []; pos = foc = None; pts = []
    for name, file, nat, line, p in r:
        if nat in (1, 3): pos = (name, line, p)
        elif nat in (2, 4): foc = (name, line, p)
        else: pts.append(p); continue
        if pos and foc and pos[0] == foc[0] and abs(pos[1] - foc[1]) < 4: cam.append((pos[2], foc[2])); 
    ok = [(a, b) for a, b in cam if a[1] > at(a) + .3 and at(a) + at(b) > 0]
    return ok, [p for p in pts if at(p) > 0 and abs(p[1] - at(p)) < 25 or p[1] == 0 and at(p) > 0]
@njit(parallel=True, fastmath=True, cache=True)
def noise(n, freq, ox, oz, seed, wx, wz, ridged):
    o = np.empty((n, n), np.float32)
    def h(i, j):
        v = (i * 374761393 + j * 668265263 + seed * 974634777) & 0xffffffff; v = ((v ^ (v >> 13)) * 1274126177) & 0xffffffff; a = ((v ^ (v >> 16)) & 0xffff) * 9.58738e-5; return np.cos(a), np.sin(a)
    for x in prange(n):
        for z in range(n):
            px = (x + wx[x, z]) * freq + ox; pz = (z + wz[x, z]) * freq + oz; i = int(np.floor(px)); j = int(np.floor(pz)); fx = px - i; fz = pz - j
            u = fx*fx*fx*(fx*(fx*6-15)+10); v = fz*fz*fz*(fz*(fz*6-15)+10)
            a = h(i, j); b = h(i+1, j); c = h(i, j+1); d = h(i+1, j+1)
            r = (a[0]*fx+a[1]*fz)*(1-u)*(1-v)+(b[0]*(fx-1)+b[1]*fz)*u*(1-v)+(c[0]*fx+c[1]*(fz-1))*(1-u)*v+(d[0]*(fx-1)+d[1]*(fz-1))*u*v
            r *= 1.5; o[x, z] = (1 - abs(r) * 2) if ridged else r
    return o
Z = np.zeros((N, N), np.float32)
def fbm(size, octaves, seed, wx=Z, wz=Z, gain=.5, ridged=False):
    s = np.zeros((N, N), np.float32); a = 1.; t = 0.; f = CS / size; w = None
    for k in range(octaves):
        n = noise(N, f, 17.3 * k + seed, 5.1 * k, seed + k, wx, wz, ridged)
        if ridged: n = n * n if w is None else n * n * np.clip(w * 1.6, 0, 1); w = n
        s += a * n; t += a; a *= gain; f *= 2.03
    return s / t
@njit(parallel=True, fastmath=True, cache=True)
def erode(h, free, hard, drops, steps, seed, B):
    """water droplets; each tile block runs alone, blocks are offset between rounds"""
    n = h.shape[0]; K = n // B
    for rnd in range(4):
        sx = (rnd & 1) * B // 2; sz = (rnd >> 1) * B // 2
        for t in prange(K * K):
            np.random.seed(seed + t * 7 + rnd * 100003); bx = (t // K) * B + sx; bz = (t % K) * B + sz
            for _ in range(drops):
                x = bx + np.random.random() * B; z = bz + np.random.random() * B; dx = 0.; dz = 0.; v = 1.; w = 1.; s = 0.
                for _ in range(steps):
                    i = int(x); j = int(z)
                    if i < max(2, bx) or j < max(2, bz) or i >= min(n - 3, bx + B) or j >= min(n - 3, bz + B): break
                    fx = x - i; fz = z - j; a = h[i, j]; b = h[i+1, j]; c = h[i, j+1]; d = h[i+1, j+1]
                    gx = (b-a)*(1-fz)+(d-c)*fz; gz = (c-a)*(1-fx)+(d-b)*fx; ho = a*(1-fx)*(1-fz)+b*fx*(1-fz)+c*(1-fx)*fz+d*fx*fz
                    dx = dx*.12-gx*.88; dz = dz*.12-gz*.88; L = (dx*dx+dz*dz)**.5
                    if L < 1e-5: break
                    dx /= L; dz /= L; x2 = x+dx; z2 = z+dz; i2 = int(x2); j2 = int(z2)
                    if i2 < 1 or j2 < 1 or i2 >= n-2 or j2 >= n-2: break
                    fx2 = x2-i2; fz2 = z2-j2; hn = h[i2,j2]*(1-fx2)*(1-fz2)+h[i2+1,j2]*fx2*(1-fz2)+h[i2,j2+1]*(1-fx2)*fz2+h[i2+1,j2+1]*fx2*fz2
                    dh = hn-ho; cap = max(-dh, .008)*v*w*5.
                    if s > cap or dh > 0:
                        q = min(dh, s) if dh > 0 else (s-cap)*.25; s -= q
                        h[i,j] += q*(1-fx)*(1-fz); h[i+1,j] += q*fx*(1-fz); h[i,j+1] += q*(1-fx)*fz; h[i+1,j+1] += q*fx*fz
                    else:
                        q = min((cap-s)*.3*hard[i,j], -dh)*free[i,j]; s += q
                        for p in range(-1, 3):
                            for r in range(-1, 3):
                                k = max(0., 1.9-((p-fx)**2+(r-fz)**2)**.5)*.105; h[i+p,j+r] -= q*k
                    v = (max(0., v*v-dh*3))**.5; v = min(v, 6.); w *= .985; x = x2; z = z2
    return h
@njit(parallel=True, fastmath=True, cache=True)
def talus(h, free, lim, it):
    n = h.shape[0]
    for _ in range(it):
        g = h.copy()
        for x in prange(1, n-1):
            for z in range(1, n-1):
                s = 0.
                for dx, dz in ((1,0),(-1,0),(0,1),(0,-1)):
                    d = g[x+dx,z+dz]-g[x,z]; l = lim[x,z]
                    if d > l: s += (d-l)
                    elif d < -l: s += (d+l)
                h[x,z] += s*.18*free[x,z]
    return h
@njit(fastmath=True, cache=True)
def rivers(h, U, k, crit, fixed, dx, it):
    """uplift against river cutting (stream power law, implicit), slopes limited by rock strength: gives branching valleys and ridges"""
    n = h.shape[0]; NN = n*n; H = h.ravel().astype(np.float64); u = U.ravel(); kk = k.ravel(); cr = crit.ravel(); fx = fixed.ravel()
    rec = np.empty(NN, np.int64); ds = np.empty(NN); cnt = np.empty(NN+1, np.int64); don = np.empty(NN, np.int64); st = np.empty(NN, np.int64); A = np.empty(NN)
    for _ in range(it):
        for i in range(NN): rec[i] = i; ds[i] = dx
        for x in range(1, n-1):
            for z in range(1, n-1):
                i = x*n+z
                if fx[i]: continue
                b = 0.
                for a in range(-1, 2):
                    for c in range(-1, 2):
                        if a == 0 and c == 0: continue
                        d = dx*(1.41421356 if a*c != 0 else 1.); s = (H[i]-H[i+a*n+c])/d
                        if s > b: b = s; rec[i] = i+a*n+c; ds[i] = d
        cnt[:] = 0
        for i in range(NN):
            if rec[i] != i: cnt[rec[i]+1] += 1
        for i in range(NN): cnt[i+1] += cnt[i]
        pos = cnt[:-1].copy()
        for i in range(NN):
            if rec[i] != i: don[pos[rec[i]]] = i; pos[rec[i]] += 1
        m = 0
        for i in range(NN):
            if rec[i] == i: st[m] = i; m += 1
        q = 0
        while q < m:
            i = st[q]; q += 1
            for j in range(cnt[i], cnt[i+1]): st[m] = don[j]; m += 1
        A[:] = dx*dx
        for q in range(m-1, -1, -1):
            i = st[q]
            if rec[i] != i: A[rec[i]] += A[i]
        for q in range(m):
            i = st[q]
            if fx[i]: continue
            H[i] += u[i]; r = rec[i]
            if r != i:
                F = kk[i]*A[i]**.45/ds[i]; v = (H[i]+F*H[r])/(1+F); H[i] = max(min(v, H[r]+cr[i]*ds[i]), H[r]) if v > H[r] else v
    return H.reshape(n, n).astype(np.float32)
sm = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1)).astype(np.float32)
def up(a, order=3):
    """513 or 512 grid (10 m) -> 4096 grid"""
    c = np.arange(N, dtype=np.float32) / 8; f = nd.spline_filter(a.astype(np.float32), order) if order > 1 else a.astype(np.float32); M = nd.zoom if 0 else None
    A = nd.map_coordinates(f, np.meshgrid(np.arange(a.shape[0]), c, indexing='ij'), order=order, prefilter=False, mode='nearest', output=np.float32) if order > 1 else None
    if A is None: return nd.map_coordinates(f, np.meshgrid(c, c, indexing='ij'), order=1, mode='nearest', output=np.float32)
    return nd.map_coordinates(nd.spline_filter1d(A, 3, 0), np.meshgrid(c, np.arange(N), indexing='ij'), order=order, prefilter=False, mode='nearest', output=np.float32) if False else nd.map_coordinates(f, np.meshgrid(c, c, indexing='ij'), order=order, prefilter=False, mode='nearest', output=np.float32)
def slope(h): gx, gz = np.gradient(h, CS); return np.degrees(np.arctan(np.hypot(gx, gz)))
def main(land):
    A, W = load_lnd(land); H0 = np.where(A <= 3, 0, A * .67).astype(np.float32); orig = up(H0, 1)          # what the game walks on now
    # remove the 0.67 m steps, then a smooth surface
    Hs = nd.gaussian_filter(A * .67, .75); Hs = np.clip(Hs, A * .67 - .5, A * .67 + .5); base = up(Hs, 3); say('loaded', A.max() * .67)
    cams, pts = cameras(land, orig); objs = positions(land); say(len(cams), 'camera shots', len(pts), 'script points', len(objs), 'objects')
    # coast: smooth line through the water cells, then a natural profile across it
    wet = up(nd.gaussian_filter(W[:512, :512].astype(np.float32), .8), 3) if False else up(nd.gaussian_filter((A <= 3).astype(np.float32), .85), 3)
    c1 = fbm(90, 4, 11); c2 = fbm(18, 3, 12); sea = wet + c1 * .22 + c2 * .06 > .5
    lab, k = nd.label(sea); big = np.bincount(lab.ravel()); big[0] = 0; sea = big[lab] > 4000
    dist = (nd.distance_transform_edt(sea) - nd.distance_transform_edt(~sea)).astype(np.float32) * CS; say('coast')
    sl0 = nd.gaussian_filter(slope(nd.gaussian_filter(base, 6)), 6)
    keep = np.zeros((N, N), np.float32)                                                     # 1 = ground that must not move
    def disk(x, z, r, f):
        a, b = int((x-r-f)/CS), int((x+r+f)/CS)+1; c, d = int((z-r-f)/CS), int((z+r+f)/CS)+1; a, c = max(a, 0), max(c, 0); X, Zz = np.ogrid[a:min(b, N), c:min(d, N)]
        q = np.sqrt((X*CS-x)**2+(Zz*CS-z)**2); keep[a:b, c:d] = np.maximum(keep[a:b, c:d], np.clip(1-(q-r)/f, 0, 1))
    for x, z, r in objs: disk(x, z, r, 18)
    for p in pts: disk(p[0], p[2], 8, 16)
    for q in KEEP.get(land, []): disk(*q)
    okeep = nd.gaussian_filter(keep, 1.5)
    near = nd.gaussian_filter(nd.maximum_filter(keep[::4, ::4], 37), 6); near = up(np.pad(near[::2, ::2], (0, 1), mode='edge'), 1); wild = sm(38, 60, nd.gaussian_filter(base, 8)) * (1 - np.clip(near * 1.5, 0, 1))
    keep = np.maximum(keep, (1 - sm(11, 26, sl0)) * (1 - wild)); free = np.clip(1 - keep, 0, 1); free = nd.gaussian_filter(free, 3) * (keep < .98); say('free ground %.0f%% of land' % (100 * free[~sea].mean()))
    # height ceiling from every clear camera line, widening with distance
    cap = np.full((N, N), 1e4, np.float32); bad = 0
    for a, b in cams:
        a, b = np.array(a), np.array(b); L = np.hypot(*(b - a)[[0, 2]]); n = max(2, int(L / CS)); T = np.linspace(0, 1, n); P = a + (b - a) * T[:, None]; i = np.clip((P[:, [0, 2]] / CS).astype(int), 0, N - 1); g = orig[i[:, 0], i[:, 1]]
        clear = (P[:, 1] > g - .3).cumprod().astype(bool); bad += not clear.all(); P = P[clear]
        for q, t in zip(P[::4], T[clear][::4]):
            r = 14 + min(t * L * .30, 45); x0, x1 = max(0, int((q[0]-r)/CS)), int((q[0]+r)/CS)+1; z0, z1 = max(0, int((q[2]-r)/CS)), int((q[2]+r)/CS)+1; X, Zz = np.ogrid[x0:min(x1, N), z0:min(z1, N)]; d = np.sqrt((X*CS-q[0])**2+(Zz*CS-q[2])**2)
            v = np.where(d < r, q[1] - 1.2, 1e4); cap[x0:x1, z0:z1] = np.minimum(cap[x0:x1, z0:z1], v)
    line = cap; cap = np.maximum(cap, np.minimum(base, orig)); say('camera limits;', bad, 'shots already cut by the original land')
    # ---- mountains
    w1, w2 = fbm(240, 3, 21) * 60, fbm(240, 3, 22) * 60; hi = sm(10, 48, nd.gaussian_filter(base, 10)); m = free * hi
    big = nd.gaussian_filter(base, 28); r1 = fbm(420, 4, 31, w1, w2); goal = big * 1.28 + r1 * 34                                     # broad mass of each mountain
    n1 = fbm(60, 5, 33, w1 * .3, w2 * .3); soft = 1 + 1.1 * fbm(150, 4, 35)                                                    # rough start, uneven rock
    def level(f, h, it, amp):
        q = lambda a: a[f//2::f, f//2::f] if f > 1 else a
        fx = (q(free) < .04) | q(sea); up_ = np.where(fx, 0, q(m) * np.clip(q(goal) / 90, .25, 1.7) * amp + .05 * q(free)); kk = .085 * np.clip(q(soft), .35, 2.2) * np.clip(q(m) * 1.4, 0, 1)
        crit = np.tan(np.radians(47 + 17 * np.clip(q(fbm(110, 4, 37)) * 2.2, -1, 1)))
        r = rivers(np.where(fx, q(base), h), up_, kk, crit, fx, CS * f, it); g = (np.arange(N, dtype=np.float32) - f // 2) / f
        return nd.map_coordinates(r, np.meshgrid(g, g, indexing='ij'), order=3, mode='nearest', output=np.float32)
    s0 = base * (1 - .45 * m) + n1 * 26 * m; e = level(8, s0[4::8, 4::8], 110, 2.6); say('river valleys 10 m', e.max())
    e = e + n1 * 5 * m; e = level(4, e[2::4, 2::4], 45, 2.6); say('5 m', e.max()); e = e + fbm(16, 3, 34) * 2.2 * m; e = level(2, e[1::2, 1::2], 12, 2.4)
    B1 = nd.gaussian_filter(np.where(sea, 0, e), 60); G1 = nd.gaussian_filter(np.where(sea, 0, goal), 60); fit = np.clip((G1 + 8) / (B1 + 8), .6, 1.6); e = e * (1 + (fit - 1) * m)
    b = sm(.03, .75, m); h = base * (1 - b) + np.maximum(e, base * (.45 + .5 * (1 - b))) * b; h = np.minimum(h, cap); h = np.where(free > 0, h, base); say('ridges, peak', h.max())
    # ---- layered rock on steep parts, tilted and broken
    st = free * sm(30, 48, slope(nd.gaussian_filter(h, 4))); tilt = (np.arange(N)[:, None] * .10 + np.arange(N)[None] * -.06) * CS; br = fbm(75, 4, 51) * 26 + fbm(14, 3, 52) * 3
    for step, amt in ((21., .55), (8., .50)):
        q = (h + tilt * .35 + br) / step; f = q - np.floor(q); h = h + st * amt * step * (sm(.30, .92, f) - f)
    hard = (.35 + .9 * sm(-.25, .3, fbm(60, 4, 61))) .astype(np.float32); f32 = free.astype(np.float32); h = h.astype(np.float32)
    h = erode(h, f32, hard, 2200, 60, 5, 256); say('water erosion')
    h = talus(h, f32, (np.where(st > .35, 3.4, .95) * CS).astype(np.float32), 24); h = erode(h, f32, hard, 900, 40, 9, 256)
    crag = fbm(26, 5, 74, w1 * .25, w2 * .25, .55, True) - .35; h += free * st * (crag * 6.5 + fbm(11, 3, 75, gain=.6) * 2.6); h += free * (.25 + st) * fbm(9, 4, 71) * 1.5 + (.10 * fbm(14, 4, 72) + .22 * fbm(46, 3, 73)) ; say('scree and roughness')
    # ---- beach, dunes and sea floor
    d = dist + c2 * 2; low = sm(9, 3, base) * (1 - m); prof = np.where(d < 0, .10 + np.minimum(-d, 60) * .055, 0)
    dune = sm(8, 22, -d) * sm(75, 40, -d) * low * np.clip(fbm(34, 4, 81, w1 * .3, w2 * .3, .45, True) - .25, 0, 1) * 3.2 * (1 - .8 * keep)
    shore = sm(42, 6, -d) * sm(12, 4, base); h = np.where(~sea, h * (1 - shore) + (prof + .12 * c2) * shore + dune, h); h = np.where(~sea, np.maximum(h, .05), h)
    # rocky coast keeps its cliffs, but steps into the sea; floor falls away
    floor = -(.12 + .060 * d + .00065 * d * d); floor = np.maximum(floor, -38) + sm(4, 40, d) * (fbm(70, 5, 91) * 5 + fbm(20, 4, 92) * 1.2); h = np.where(sea, np.minimum(floor, -.12), h)
    # ---- promises to the game
    tol = .3; hard_keep = keep > .97; lim = np.clip(h, orig - tol, orig + tol); fade = sm(.70, .97, keep) * (1 - shore) ; h = np.where(sea, h, h * (1 - fade) + (np.clip(h, base - tol, base + tol)) * fade); k = sm(.35, .9, okeep); h = np.where(sea, h, h * (1 - k) + np.clip(h, np.maximum(base, .05) - tol, base + tol) * k); h = np.minimum(h, cap).astype(np.float32); say('done, peak %.0f' % h.max())
    L = ~sea; print('protected ground: mean change %.2f m, 99%% %.2f m' % (np.abs(h - orig)[L & hard_keep].mean(), np.percentile(np.abs(h - orig)[L & hard_keep], 99)))
    print('free ground: mean change %.1f m, max up %.0f, max down %.0f' % (np.abs(h - orig)[L & (free > .5)].mean(), (h - orig)[L].max(), (orig - h)[L].max()))
    ow = up((A <= 3).astype(np.float32), 1) > .5; print('shore: %.1f%% of map differs from water cells' % (100 * (ow != sea).mean()))
    n = blocked = under = 0
    for a, b in cams:
        a, b = np.array(a), np.array(b); T = np.linspace(0, 1, 200)[:, None]; P = a + (b - a) * T; i = np.clip((P[:, [0, 2]] / CS).astype(int), 0, N - 1); go, gn = orig[i[:, 0], i[:, 1]], h[i[:, 0], i[:, 1]]; n += 1; under += gn[0] > a[1] - .2; clear = (go <= P[:, 1] - .3).cumprod().astype(bool); blocked += bool(((gn > P[:, 1]) & clear)[:-8].any())
    ob = [abs(h[int(x/CS), int(z/CS)] - orig[int(x/CS), int(z/CS)]) for x, z, _ in objs]; print(land, f'cameras {n}: under land {under}, newly blocked {blocked};  objects: median move {np.median(ob):.2f} m, over 1 m: {sum(o > 1 for o in ob)} of {len(ob)}')
    from collections import Counter; print('moved over 1 m:', dict(Counter(k for k, o in zip(KIND, ob) if o > 1)))
    h = access.fix(h, orig, script(land), cams, pts, KEEP.get(land, []), say)
    at = lambda p: orig[min(4095, int(p[0] / CS)), min(4095, int(p[2] / CS))]; near = [p for p in pts if p[1] == 0 or abs(p[1] - at(p)) < 6]
    h, first, left = roads.fix(h, land, access._places(script(land), near), orig, cams, objs, say=lambda *a, **k: say(*a)); say(f'roads: {len(first)} cut-off spots, {len(left)} left')
    with open(f'{OUT}/Data/HD/{land}.hgt', 'wb') as f:
        f.write(struct.pack('<4sIff', b'BWH1', N, CS, 0)); key = 2166136261
        f.write(np.round((h.T + 64) / 512 * 65535).clip(0, 65535).astype('<u2').tobytes()); f.write(np.round((orig + 64) / 512 * 65535).astype('<u2')[::8, ::8].T.tobytes()); say('saved')
if __name__ == '__main__': main(sys.argv[1])
