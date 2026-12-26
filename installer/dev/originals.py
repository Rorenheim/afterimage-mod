"""Author's tool: checksums (no content) of the original files that the builders read -> installer/originals.json. originals.py GAME"""
import sys, os, re, json, hashlib
G = sys.argv[1]; pat = [r'runblack\.exe', r'Data/AllMeshes\.g3d', r'Data/ctrspec27\.txt', r'Data/CTR/b\w+\.cbn', r'Data/CreatureMesh/.*\.l3d', r'Data/HelpSprite/mark(good|evil)\.hd', r'Data/Citadel/engine/.*\.zzz', r'Data/Citadel/OutsideMeshes/b_temple\d\d_l3d\.zzz',
    r'Data/Landscape/Land[1-5T]\.lnd', r'Data/Landscape/Multi_Player/MPM_\dP_1\.lnd', r'Scripts/Land[1-5T]\.txt', r'Scripts/Playgrounds/(Two|Three|Four)Gods\.txt', r'Scripts/Quests/challenge\.chl']
o = {}
for d, _, fs in os.walk(G):
    for f in fs:
        r = os.path.relpath(os.path.join(d, f), G)
        if any(re.fullmatch(p, r, re.I) for p in pat): o[r] = hashlib.sha256(open(os.path.join(d, f), 'rb').read()).hexdigest()
json.dump(dict(files=dict(sorted(o.items()))), open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'originals.json'), 'w'), indent=0); print(len(o), 'files')
