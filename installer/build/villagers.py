"""The villagers' own clothes and faces from the player's game, enlarged four times: smooth enlargement, firmer edges, a little fabric grain.
Everything comes from the player's files; nothing is shipped."""
import numpy as np, hdtex
from PIL import Image
from scipy import ndimage as nd
from cfg import pmap
SKINS = [0x47] + list(range(0x4e, 0x5f))


def calm(f, r=2, s=16.):
    """average with alike neighbours: removes the old compression's speckles, keeps drawn lines"""
    o = 0; W = 0
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            n = np.roll(f, (dy, dx), (0, 1)); w = np.exp(-(nd.gaussian_filter(((n - f) ** 2).sum(2), .8)) / (2 * s * s) - (dy * dy + dx * dx) / 5.)[..., None]; o = o + n * w; W = W + w
    return o / W


def along(u, reach):
    """smooth along the drawn lines only, so that stair steps become clean edges"""
    g = nd.gaussian_filter(u.mean(2), 1.); gy, gx = np.gradient(g); E, F, G = (nd.gaussian_filter(q, 3.5) for q in (gx * gx, gx * gy, gy * gy))
    th = .5 * np.arctan2(2 * F, E - G) + np.pi / 2; k = np.sqrt((E - G) ** 2 + 4 * F * F) / (E + G + 2.); dx, dy = np.cos(th) * k, np.sin(th) * k; y, x = np.mgrid[:u.shape[0], :u.shape[1]].astype(np.float32); o = u.copy(); W = 1.
    for t in range(1, reach + 1):
        w = np.exp(-(t / reach) ** 2 * 1.6)
        for sg in (-t, t): o += w * np.stack([nd.map_coordinates(u[..., c], [y + dy * sg, x + dx * sg], order=1, mode='nearest') for c in range(3)], -1)
        W += 2 * w
    return o / W


def one(t):
    o = hdtex.packtex(t); f = o[..., :3].astype(np.float32); f = calm(f)
    big = lambda a: np.asarray(Image.fromarray(a.astype(np.float32)).resize((a.shape[1] * 4, a.shape[0] * 4), Image.BICUBIC))
    u = np.stack([big(f[..., k]) for k in range(3)], -1); u = along(along(u, 6), 4)
    for _ in range(3):                                                       # firm the edges without halos
        q = u + (u - nd.gaussian_filter(u, (2.2, 2.2, 0))) * 1.1; u = np.clip(q, nd.minimum_filter(u, (5, 5, 1)), nd.maximum_filter(u, (5, 5, 1)))
    u = nd.gaussian_filter(u, (.6, .6, 0)); d = o[..., :3].astype(np.float32) - f; u = u + np.stack([big(nd.gaussian_filter(d[..., k], .6)) for k in range(3)], -1) * .35
    g = np.random.default_rng(t).normal(size=u.shape[:2]); g = nd.gaussian_filter(g, .7) - nd.gaussian_filter(g, 1.8); u = u * (1 + .015 * g / max(g.std(), 1e-6))[..., None]
    a = np.clip((big(o[..., 3]) - 128) * 3 + 128, 0, 255)
    return hdtex.write(o, Image.fromarray(np.dstack([np.clip(u, 0, 255), a]).round().astype(np.uint8)))


if __name__ == '__main__': print(len(pmap(one, SKINS, 6, .5)), 'villager textures')
