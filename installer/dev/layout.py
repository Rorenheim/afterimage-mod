"""Author's tool, not needed to install: writes build/layout_angel.npz and layout_demon.npz (flat texture layout, one u,v per triangle corner).
Run after advsculpt.py with the same AFTERIMAGE_ settings. Needs Blender."""
import sys, os, subprocess, numpy as np
H = os.path.dirname(os.path.abspath(__file__)); B = os.path.join(os.path.dirname(H), 'build'); sys.path.insert(0, B)
from cfg import WORK
src = open(B + '/advexp.py').read(); a = src.index("u3=np.load(")
for n in sys.argv[1:]:
    sys.argv[1] = n; g = {'__file__': B + '/advexp.py', '__name__': 'x'}; exec(src[:a], g)
    n3, f3, k3, D = g['n3'], g['f3'], g['k3'], g['D']; i, o = f'{WORK}/u_{n}_i.npz', f'{WORK}/u_{n}_o.npz'
    np.savez(i, rest=g['V5'][:n3], f=f3[k3], b=D['b'][:n3], w=D['w'][:n3], us=g['sc'][k3])
    subprocess.run(['blender', '-b', '--factory-startup', '-P', H + '/unwrap.py', '--', i, o], check=True, capture_output=True)
    u = np.load(o)['uv']; print(n, u.shape, u.min(), u.max()); np.savez_compressed(f'{B}/layout_{n}.npz', uv=np.rint(u.clip(0, 1) * 65535).astype('<u2'))
