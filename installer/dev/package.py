"""Author's tool: builds release/Afterimage-VERSION.zip (Windows and Linux) and CHECKSUMS.txt. package.py PORTABLE_PYTHON_FOLDER"""
import sys, os, re, zipfile, hashlib, stat
A = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); py = sys.argv[1]; V = re.search(r"VERSION = '(.+?)'", open(A + '/installer/afterimage.py').read())[1]
name = f'Afterimage-{V}'; out = f'{A}/release/{name}.zip'; os.makedirs(A + '/release', exist_ok=True); L = []
for d, ds, fs in os.walk(A):
    ds[:] = sorted(x for x in ds if x not in ('.git', '.venv', 'release', '__pycache__', 'python', 'dev'))
    L += [(os.path.join(d, f), os.path.relpath(os.path.join(d, f), A)) for f in sorted(fs) if f not in ('.gitignore', 'CHECKSUMS.txt')]
for d, ds, fs in os.walk(py):
    ds[:] = sorted(x for x in ds if x not in ('__pycache__', 'tests')); L += [(os.path.join(d, f), 'python/' + os.path.relpath(os.path.join(d, f), py)) for f in sorted(fs)]
with zipfile.ZipFile(out, 'w') as z:
    for p, r in L:
        i = zipfile.ZipInfo(f'{name}/{r}', (2026, 12, 26, 12, 0, 0)); i.compress_type = zipfile.ZIP_STORED if r.endswith(('.zip', '.jpg', '.png', '.npz')) else zipfile.ZIP_DEFLATED
        i.external_attr = (0o100755 if r.endswith('.sh') else 0o100644) << 16; i.create_system = 3
        with open(p, 'rb') as f, z.open(i, 'w', force_zip64=True) as g:
            while (b := f.read(1 << 22)): g.write(b)
h = hashlib.sha256()
with open(out, 'rb') as f:
    while (b := f.read(1 << 22)): h.update(b)
open(A + '/CHECKSUMS.txt', 'w').write(f'SHA-256\n{h.hexdigest()}  {name}.zip\n{hashlib.sha256(open(A + "/installer/renderer/AFTRM.dll", "rb").read()).hexdigest()}  installer/renderer/AFTRM.dll\n')
print(out, len(L), 'files', os.path.getsize(out) >> 20, 'MB'); assert os.path.getsize(out) < 2**31 - 1, 'too big for a GitHub release file'
