"""which building ground and quest spots can be reached by a smooth way. reach.py DIR LAND...  (picture: cache/reach_LAND.png)
smooth = at least 10 m wide and nowhere steeper than 24 degrees"""
import sys, os
import numpy as np
from scipy import ndimage as nd
import access
M, C = access.M, access.C
WALK, FLAT = 24., 2.6                     # degrees; most a building site may rise or fall from its middle (m, 10 m around)
R = dict(CITADEL=8, PLANNED_CITADEL=8, ARENA=8, TOWN_CENTRE=6, TOWN=6, WORSHIP_SITE=5)
disc = lambda r: np.hypot(*np.ogrid[-r:r+1, -r:r+1]) <= r + .3
def grade(h4):
    """steepest slope in degrees near each 5 m cell, small bumps under a metre ignored"""
    s = nd.gaussian_filter(h4, 1.6); gx, gz = np.gradient(s, 1.25); g = np.degrees(np.arctan(np.hypot(gx, gz)))
    return np.sort(g.reshape(M, 4, M, 4).transpose(0, 2, 1, 3).reshape(M, M, 16), -1)[..., 12]
def look(h):
    hc = access._coarse(h); land = hc > .4; g = grade(h); ok = land & (g <= WALK)
    wide = nd.binary_opening(ok, np.ones((2, 2)))                                                   # 10 m wide everywhere
    lab, n = nd.label(wide, np.ones((3, 3))); f = disc(2); m = hc
    site = land & (nd.maximum_filter(m, footprint=f) - m < FLAT) & (m - nd.minimum_filter(m, footprint=f) < FLAT) & nd.minimum_filter(land, footprint=f)
    return hc, land, g, wide, lab, site
def targets(land_name, hc, land, lab, site, P):
    """-> isles, main way of each isle, list of (kind, cell x, cell z, size) that are cut off"""
    isle, n = nd.label(land, np.ones((3, 3))); area = np.bincount(isle.ravel()); area[0] = 0; bad = []; hub = np.zeros(n + 1, int)
    cnt = {}
    T = [(int(x / C), int(z / C)) for k, x, z in P if k in ('TOWN_CENTRE', 'TOWN', 'CITADEL', 'PLANNED_CITADEL')]
    for i in np.nonzero(area > 160)[0]:                                                    # islands over 4000 square metres
        c = np.bincount(lab[isle == i]); c[0] = 0
        w = np.zeros(len(c))
        for a, b in T:
            if isle[a, b] == i:
                q = lab[max(0, a-6):a+7, max(0, b-6):b+7]; q = q[q > 0]
                if len(q): w[np.bincount(q).argmax()] += 1
        hub[i] = (w * 1e7 + c).argmax() if len(c) > 1 else 0
    main = (hub[isle] == lab) & (lab > 0)
    s2, k = nd.label(site & (area[isle] > 160), np.ones((3, 3))); near = nd.binary_dilation(main, disc(2))
    size = np.bincount(s2.ravel()); hit = np.unique(s2[near]); 
    for j, sl in enumerate(nd.find_objects(s2), 1):
        if size[j] >= 2 and j not in hit:
            a, b = np.nonzero(s2[sl] == j); q = np.argmin((a - a.mean())**2 + (b - b.mean())**2); bad.append(('site', sl[0].start + a[q], sl[1].start + b[q], int(size[j])))
    wd = nd.distance_transform_edt(~main)
    for kind, x, z in P:
        a, b = min(int(x / C), M-1), min(int(z / C), M-1)
        if area[isle[a, b]] > 160 and wd[a, b] > R.get(kind, 2.9): bad.append((kind, a, b, 0))
    return isle, area, main, s2, bad
