"""Shared settings for the builders. The installer sets three folders in the environment:
AFTERIMAGE_GAME (the player's own copy, only read), AFTERIMAGE_WORK (scratch) and AFTERIMAGE_OUT (finished files).
AFTERIMAGE_SRC holds the public-domain photo scans and the font that come with the mod."""
import os, sys, struct, numpy as np
_h = os.path.dirname(os.path.abspath(__file__))
GAME = os.environ.get('AFTERIMAGE_GAME', '')
WORK = os.environ.get('AFTERIMAGE_WORK', '')
OUT = os.environ.get('AFTERIMAGE_OUT', '')
SRC = os.environ.get('AFTERIMAGE_SRC', os.path.join(os.path.dirname(_h), 'source'))
if WORK: os.environ.setdefault('NUMBA_CACHE_DIR', os.path.join(WORK, 'numba'))
from numba import njit, prange


def workers(most, gb_each):
    """how many helpers to start: limited by processor and by free memory"""
    return max(1, min(most, os.cpu_count() or 1, int(max(0., free_gb() - 1.5) / gb_each)))


def free_gb():
    try:
        if os.name == 'nt':
            import ctypes
            class M(ctypes.Structure):
                _fields_ = [('n', ctypes.c_ulong), ('load', ctypes.c_ulong)] + [(k, ctypes.c_ulonglong) for k in ('tot', 'free', 'tp', 'fp', 'tv', 'fv', 'x')]
            m = M(); m.n = ctypes.sizeof(M); ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m)); return m.free / 2**30
        for l in open('/proc/meminfo'):
            if l.startswith('MemAvailable'): return int(l.split()[1]) / 2**20
    except Exception: pass
    return 4.


def pmap(f, items, most, gb_each, init=None):
    """run f over items in helper processes; also works where processes cannot be forked"""
    import multiprocessing as mp
    items = list(items); n = min(workers(most, gb_each), len(items))
    if n < 2:
        if init: init()
        return [f(x) for x in items]
    with mp.get_context('spawn').Pool(n, initializer=init) as p: return p.map(f, items, chunksize=1)


@njit(parallel=True, cache=True)
def _bc3(px, W, H, out):
    bw, bh = W // 4, H // 4
    for b in prange(bw * bh):
        bx, by = (b % bw) * 4, (b // bw) * 4
        c = np.empty((16, 3), np.float32); a = np.empty(16, np.int32)
        for i in range(16):
            y, x = by + i // 4, bx + i % 4
            for k in range(3): c[i, k] = px[y, x, k]
            a[i] = px[y, x, 3]
        o = b * 16
        # transparency: eight steps between the extremes
        hi, lo = a.max(), a.min(); out[o] = hi; out[o + 1] = lo; bits = 0
        if hi > lo:
            for i in range(16):
                q = int((hi - a[i]) * 7 / (hi - lo) + .5); code = 0 if q == 0 else (1 if q == 7 else q + 1); bits |= code << (3 * i)
        for k in range(6): out[o + 2 + k] = (bits >> (8 * k)) & 255
        # colour: line through the block's main direction, end points then refined once
        m = np.zeros(3, np.float32)
        for i in range(16):
            for k in range(3): m[k] += c[i, k] / 16
        C = np.zeros((3, 3), np.float32)
        for i in range(16):
            for j in range(3):
                for k in range(3): C[j, k] += (c[i, j] - m[j]) * (c[i, k] - m[k])
        v = np.ones(3, np.float32)
        for _ in range(6):
            w = np.zeros(3, np.float32)
            for j in range(3):
                for k in range(3): w[j] += C[j, k] * v[k]
            n = max(abs(w[0]), abs(w[1]), abs(w[2]))
            if n < 1e-6: break
            v = w / n
        n = (v[0] * v[0] + v[1] * v[1] + v[2] * v[2]) ** .5; v = v / n
        t0, t1 = 1e9, -1e9
        for i in range(16):
            t = 0.
            for k in range(3): t += (c[i, k] - m[k]) * v[k]
            t0 = min(t0, t); t1 = max(t1, t)
        e0 = m + v * t1; e1 = m + v * t0; best = 1e30; r0 = r1 = 0; ri = 0
        for it in range(3):
            q0 = q1 = 0
            for k in range(3):
                s = 63 if k == 1 else 31; q0 = (q0 << (6 if k == 1 else 5)) | int(min(max(e0[k], 0.), 255.) * s / 255 + .5); q1 = (q1 << (6 if k == 1 else 5)) | int(min(max(e1[k], 0.), 255.) * s / 255 + .5)
            if q0 < q1: q0, q1 = q1, q0
            p = np.empty((4, 3), np.float32)
            for j, q in ((0, q0), (1, q1)):
                r, g, bl = q >> 11, (q >> 5) & 63, q & 31; p[j, 0] = (r << 3) | (r >> 2); p[j, 1] = (g << 2) | (g >> 4); p[j, 2] = (bl << 3) | (bl >> 2)
            for k in range(3): p[2, k] = (2 * p[0, k] + p[1, k]) / 3; p[3, k] = (p[0, k] + 2 * p[1, k]) / 3
            err = 0.; idx = 0; aa = ab = bb = 0.; X = np.zeros(3, np.float32); Y = np.zeros(3, np.float32)
            for i in range(16):
                d = 1e30; jb = 0
                for j in range(4):
                    e = (c[i, 0] - p[j, 0]) ** 2 + (c[i, 1] - p[j, 1]) ** 2 + (c[i, 2] - p[j, 2]) ** 2
                    if e < d: d = e; jb = j
                err += d; idx |= jb << (2 * i); w0 = 1. if jb == 0 else 0. if jb == 1 else 2 / 3 if jb == 2 else 1 / 3; w1 = 1 - w0
                aa += w0 * w0; ab += w0 * w1; bb += w1 * w1
                for k in range(3): X[k] += w0 * c[i, k]; Y[k] += w1 * c[i, k]
            if err < best: best = err; r0 = q0; r1 = q1; ri = idx
            det = aa * bb - ab * ab
            if q0 == q1 or abs(det) < 1e-6: break
            e0 = (X * bb - Y * ab) / det; e1 = (Y * aa - X * ab) / det
        if r0 == r1: ri = 0
        out[o + 8] = r0 & 255; out[o + 9] = r0 >> 8; out[o + 10] = r1 & 255; out[o + 11] = r1 >> 8
        for k in range(4): out[o + 12 + k] = (ri >> (8 * k)) & 255


def dxt5(im):
    """RGBA picture (height, width, 4 bytes) -> DXT5 blocks with all smaller sizes"""
    a = np.ascontiguousarray(im); r = []
    while True:
        h, w = a.shape[:2]; p = a
        if h < 4 or w < 4: p = np.ascontiguousarray(np.pad(a, ((0, max(0, 4 - h)), (0, max(0, 4 - w)), (0, 0)), mode='edge'))
        o = np.empty(p.shape[0] * p.shape[1], np.uint8); _bc3(p, p.shape[1], p.shape[0], o); r.append(o.tobytes())
        if h == 1 and w == 1: return b''.join(r)
        f = a.astype(np.float32); H, W = max(1, h // 2), max(1, w // 2)
        a = np.ascontiguousarray((f.reshape(H, h // H, W, w // W, 4).mean((1, 3)) + .5).astype(np.uint8))


def dds(im):
    """a complete .dds file"""
    h, w = im.shape[:2]; n = max(h, w).bit_length()
    return struct.pack('<4s7I44x', b'DDS ', 124, 0xA1007, h, w, w * h, 0, n) + struct.pack('<2I4s5I5I', 32, 4, b'DXT5', 0, 0, 0, 0, 0, 0x401008, 0, 0, 0, 0) + dxt5(im)
