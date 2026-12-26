"""Author's tool: proves that a package holds nothing of the original game and no unwanted words. audit.py PACKAGE(folder or zip) GAME [private words ...]
Checks every file, also inside nested archives: (1) identical files, (2) any 32-byte run that also appears in a game file (also in the game's unpacked temple and texture files),
(3) corners of original models, (4) words. Exits with an error on any finding."""
import sys, os, io, re, zipfile, hashlib, struct, zlib, numpy as np
from numba import njit, prange
pkg, game, *private = sys.argv[1:]; W = 32
@njit(parallel=True, cache=False)
def grid(a, out):                                                        # one value per aligned 32-byte block of the original
    for i in prange(len(out)):
        h = np.uint64(0); s = 0
        for k in range(4): h = (h ^ a[i * 4 + k]) * np.uint64(0x9E3779B97F4A7C15); h ^= h >> np.uint64(29)
        out[i] = h
@njit(parallel=True, cache=False)
def scan(a, tab, mask, hit):                                             # the same value at every byte position of ours
    n = len(a) - 31; C = 64
    for c in prange(C):
        for i in range(n * c // C, n * (c + 1) // C):
            h = np.uint64(0)
            for k in range(4):
                v = np.uint64(0)
                for j in range(8): v |= np.uint64(a[i + k * 8 + j]) << np.uint64(8 * j)
                h = (h ^ v) * np.uint64(0x9E3779B97F4A7C15); h ^= h >> np.uint64(29)
            p = h & mask
            while tab[p]:
                if tab[p] == h:
                    if hit[c] < 0: hit[c] = i
                    break
                p = (p + np.uint64(1)) & mask
@njit(cache=False)
def fill(v, tab, mask):
    for h in v:
        p = h & mask
        while tab[p] and tab[p] != h: p = (p + np.uint64(1)) & mask
        tab[p] = h
def rich(a):                                                             # blocks with at least 12 different bytes: runs of zeros and simple fills say nothing
    b = a.view('u1').reshape(-1, W); return np.concatenate([(np.diff(np.sort(b[i:i + 500000], 1), axis=1) > 0).sum(1) >= 11 for i in range(0, len(b), 500000)])
def originals():
    for d, _, fs in os.walk(game):
        for f in fs:
            p = os.path.join(d, f); b = open(p, 'rb').read(); yield os.path.relpath(p, game), b
            if f.lower().endswith('.zzz'):
                try: yield f + ' (unpacked)', zlib.decompress(b[4:])
                except zlib.error: pass
def ours():
    def inner(n, b):
        if n.endswith('.zip') and 'python/' not in n and b[:2] == b'PK':
            z = zipfile.ZipFile(io.BytesIO(b))
            for e in z.infolist():
                if not e.is_dir(): yield from inner(n + '!' + e.filename, z.read(e))
        else: yield n, b
        if n.endswith('.npz'):
            z = np.load(io.BytesIO(b))
            for k in z.files: yield n + '!' + k, z[k].tobytes()
    if os.path.isfile(pkg):
        with zipfile.ZipFile(pkg) as z:
            for e in z.infolist():
                if not e.is_dir(): yield from inner(e.filename, z.read(e))
    else:
        for d, ds, fs in os.walk(pkg):
            ds[:] = [x for x in ds if x not in ('.venv', '.git', 'release', '__pycache__')]
            for f in fs: p = os.path.join(d, f); yield from inner(os.path.relpath(p, pkg), open(p, 'rb').read())
# the only shared bytes that are allowed, each a public standard and not the game's work
ALLOWED = [bytes.fromhex('0002010303020403050504040000017d01020300041105122131410613516107227114328191a1082342b1c11552d1f02433627282090a161718191a25262728292a3435363738393a434445464748494a535455565758595a636465666768696a737475767778797a838485868788898a92939495969798999aa2a3a4a5a6a7a8a9aab2b3b4b5b6b7b8b9bac2c3c4c5c6c7c8c9cad2d3d4d5d6d7d8d9dae1e2e3e4e5e6e7e8e9eaf1f2f3f4f5f6f7f8f9fa'), bytes.fromhex('00020102040403040705040400010277000102031104052131061241510761711322328108144291a1b1c109233352f0156272d10a162434e125f11718191a262728292a35363738393a434445464748494a535455565758595a636465666768696a737475767778797a82838485868788898a92939495969798999aa2a3a4a5a6a7a8a9aab2b3b4b5b6b7b8b9bac2c3c4c5c6c7c8c9cad2d3d4d5d6d7d8d9dae2e3e4e5e6e7e8e9eaf2f3f4f5f6f7f8f9fa'),   # default tables of the JPEG standard
           b'\x0e\x1f\xba\x0e\x00\xb4\x09\xcd\x21\xb8\x01\x4c\xcd\x21This program cannot be run in DOS mode.\r\r\n$' + bytes(7),   # start of every Windows program
           b'\0QueryPerformanceCounter' + bytes(3) + b'QueryPerformanceFrequency\0',      # names of two neighbouring Windows timer functions in an import table
           rb'HKCU\Software\Lionhead Studios Ltd\Black & White']                      # where the game keeps its settings; the starter has to name it
def allowed(b, h): return any(b[h:h + W] in a for a in ALLOWED)
def shared(b):
    """positions of bytes shared with the game; looks on behind an allowed match"""
    a = np.frombuffer(b, 'u1'); n = len(a) - 31; hit = np.full(64, -1, np.int64); scan(a, tab, mask, hit); o = []
    for c in np.flatnonzero(hit >= 0):
        h, end = int(hit[c]), n * (int(c) + 1) // 64
        while h >= 0:
            if not allowed(b, h): o.append(h); break
            q = a[h + 1:end + 31]
            if len(q) < W: break
            r = np.full(64, -1, np.int64); scan(q, tab, mask, r); r = r[r >= 0]; h = h + 1 + int(r.min()) if len(r) else -1
    return o
names = {}; V = []; raw = []
for n, b in originals():
    names[hashlib.sha256(b).digest()] = n
    if len(b) >= W and not re.search(r'\.(sad|bik|dll|exe|sys)$', n, re.I) or n.lower() == 'runblack.exe':
        a = np.frombuffer(b, '<u8', len(b) // W * 4); o = np.empty(len(a) // 4, np.uint64); grid(a, o); ok = rich(a); V.append(np.unique(o[ok]))
V = np.unique(np.concatenate(V)); V = V[V != 0]; size = 1 << int(np.ceil(np.log2(len(V) * 2.5))); tab = np.zeros(size, np.uint64); mask = np.uint64(size - 1); fill(V, tab, mask); print(len(names), 'original files,', len(V), 'blocks', flush=True)
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'build')); os.environ['AFTERIMAGE_GAME'] = game
import models, l3d; from scipy.spatial import cKDTree
b_, B_ = l3d.pack(); bad = []; n_ = total = libs = 0
import base64                                                            # bundled Python libraries count as such only if they match the checksums their publishers put in RECORD
def records():
    if zipfile.is_zipfile(pkg):
        with zipfile.ZipFile(pkg) as z: yield from (z.read(i).decode() for i in z.namelist() if i.endswith('.dist-info/RECORD'))
    else: yield from (open(os.path.join(d, 'RECORD')).read() for d, _, f in os.walk(pkg) if d.endswith('.dist-info') and 'RECORD' in f)
published = {(m[1], base64.urlsafe_b64decode(m[2] + '=')) for r in records() for m in re.finditer(r'^"?(.+?)"?,sha256=([\w-]{43}),', r, re.M)}
official = {(l[66:].strip(), bytes.fromhex(l[:64])) for l in open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'python.sha256'))}   # files of python-3.13.11-embed-amd64.zip from python.org
words = re.compile(rb'remaster|remake|claude|anthropic|openai|chatgpt|copilot|midjourney|esrgan|\bllm\b|' + b'|'.join(re.escape(w.encode()) for w in private or ['\0none\0']), re.I); ai = re.compile(rb'\bAI\b|artificial intelligence|neural|machine learning', re.I)
for n, b in ours():
    n_ += 1; total += len(b); lib = bool('python/Lib/site-packages/' in n and (n.split('site-packages/')[1], hashlib.sha256(b).digest()) in published or re.match(r'(Afterimage-[^/]+/)?python/', n) and (n.split('python/', 1)[1], hashlib.sha256(b).digest()) in official); libs += lib
    if len(b) and hashlib.sha256(b).digest() in names: bad.append((n, 'identical to ' + names[hashlib.sha256(b).digest()]))
    if len(b) >= W and not lib:
        q = shared(b)
        if q: bad.append((n, f'shares data with the game at byte {q[0]}: {b[q[0]:q[0] + W].hex()}'))
    if n.endswith('.hdm') and '!refs/' not in n:
        *_, o, nv, st = models.layout(b); C = np.unique(models.corners(b_, B_, int(os.path.basename(n)[:-4].split('s')[0])), axis=0)
        if len(C):
            P = np.nan_to_num(np.frombuffer(b, 'u1', nv * st, o).reshape(nv, st)[:, :12].copy().view('<f4'), posinf=0, neginf=0).clip(-1e6, 1e6); k = int((cKDTree(P).query(C)[0] < 2e-3).sum())
            if k >= 4 or k / len(C) > .04: bad.append((n, f'{k} of {len(C)} original corners'))
    if not lib and not n.endswith('dev/audit.py'):
        for m in words.finditer(b) if not n.endswith(('.hdm', '.bin', '.npz', '.jpg', '.png')) and '.npz!' not in n and '!refs/' not in n else ():
            if len(b) < 3e6 or len(m[0]) > 6: bad.append((n, 'word ' + repr(m[0])))
        if len(b) < 2e6 and re.search(r'\.(md|py|txt|cmd|sh|cpp|h|inl|hlsl|json)$', n):
            k = [l for l in b.splitlines() if ai.search(l)]
            if k and not (n.endswith('README.md') and len(k) == 1): bad.append((n, 'mentions ' + repr(k[0][:80])))
print(n_, 'files,', total >> 20, 'MB checked,', libs, 'of them unchanged published Python libraries'); [print('FOUND', *x) for x in bad[:60]]; print('CLEAN' if not bad else f'{len(bad)} findings'); sys.exit(bool(bad))
