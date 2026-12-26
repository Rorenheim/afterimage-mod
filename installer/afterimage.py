"""Afterimage installer. Needs the player's own copy of the game (patch 1.42) and only adds files to it.
    afterimage.py [GAME FOLDER]              install
    afterimage.py --uninstall [GAME FOLDER]  take everything out again
    options: --yes (no questions)  --jobs N (how many pieces to build at once)  --only NAME,NAME (test builds, installs nothing)"""
import sys, os, re, json, time, shutil, struct, hashlib, argparse, subprocess, threading
from concurrent.futures import ThreadPoolExecutor
VERSION = '1.0'
H = os.path.dirname(os.path.abspath(__file__)); BUILD = os.path.join(H, 'build'); ASSETS = os.path.join(H, 'assets')
WORKDIR = '_afterimage_work'; LIST = 'afterimage-files.json'; EXE = 'runafterimage.exe'; NEED_GB = 9
SPECIES = 'ape bear chimp cow gorilla greek horse leopard lion mandrill polar rhino sheep tiger tortoise wolf zebra hand'.split()
LANDS = 'Land1 Land2 Land3 Land4 Land5 LandT MPM_2P_1 MPM_3P_1 MPM_4P_1'.split()
# name -> commands in order, memory in GB
STEPS = [('models', [['models.py', os.path.join(ASSETS, 'models.zip')]], 1.5), ('temple', [['citadel_hd.py']], 5), ('rooms and villagers', [['room_tex.py', 'all'], ['room_light.py'], ['villagers.py']], 5),
         ('good adviser', [['advsculpt.py', 'angel'], ['advexp.py', 'angel']], 6.5), ('evil adviser', [['advsculpt.py', 'demon'], ['advexp.py', 'demon']], 6)]
STEPS += [('creature ' + s, [['creature.py', s]], 6) for s in SPECIES] + [('land ' + s, [['land.py', s], ['lightmap.py', s]], 4.5) for s in LANDS]


class Stop(Exception): pass


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        while (b := f.read(1 << 20)): h.update(b)
    return h.hexdigest()


def real(root, rel):
    """find a file whatever its capitals (matters on Linux)"""
    p = root
    for k in rel.split('/'):
        q = os.path.join(p, k)
        if not os.path.exists(q):
            m = [x for x in (os.listdir(p) if os.path.isdir(p) else []) if x.lower() == k.lower()]
            if not m: return None
            q = os.path.join(p, m[0])
        p = q
    return p


def is_game(p): return bool(p) and os.path.isdir(p) and real(p, 'runblack.exe') and real(p, 'Data/AllMeshes.g3d')


def find_game(arg, yes):
    if arg:
        p = os.path.abspath(os.path.expanduser(arg.strip().strip('"')))
        if not is_game(p): raise Stop(f'This folder is not the game: {p}\nIt must contain runblack.exe and the Data folder.')
        return p
    c = [os.getcwd(), os.path.dirname(H), os.path.dirname(os.path.dirname(H))]
    if os.name == 'nt':
        import winreg
        for root in (winreg.HKEY_CURRENT_USER, winreg.HKEY_LOCAL_MACHINE):
            for k in (r'Software\Lionhead Studios Ltd\Black & White', r'Software\WOW6432Node\Lionhead Studios Ltd\Black & White'):
                try: c.append(winreg.QueryValueEx(winreg.OpenKey(root, k), 'GameDir')[0])
                except OSError: pass
    for p in c:
        if is_game(p):
            p = os.path.abspath(p)
            if yes or ask(f'Found the game here: {p}\nUse this folder?'): return p
    if yes: raise Stop('Could not find the game. Give its folder as an argument.')
    while True:
        p = os.path.abspath(os.path.expanduser(input('Type or paste the folder that contains runblack.exe: ').strip().strip('"')))
        if is_game(p): return p
        print('No runblack.exe and Data folder there. Try again, or close this window.')


def ask(q): return input(q + ' [Y/n] ').strip().lower() in ('', 'y', 'yes')


def check(game):
    need = json.load(open(os.path.join(H, 'originals.json'))); miss = []; other = []
    for rel, h in need['files'].items():
        p = real(game, rel)
        if p is None: miss.append(rel)
        elif sha(p) != h: other.append(rel)
    if 'runblack.exe' in other:
        raise Stop('runblack.exe is not the version this mod was made for.\nIt works only with the English game updated with the unofficial patch 1.42 (April 2019).\nInstall the patches into your own copy first: 1.10, then 1.20, then 1.42, but not 1.30. A program changed by other mods will not work either.')
    if miss: raise Stop('Some of the game\'s files are missing, so the install is not complete:\n  ' + '\n  '.join(miss[:12]) + ('\n  ...' if len(miss) > 12 else ''))
    if 'Data/AllMeshes.g3d' in other: raise Stop('Data/AllMeshes.g3d was changed by another mod or belongs to another edition. Afterimage needs the original file.')
    if other: print('Note: these files differ from the ones the mod was tested with. It will still try:\n  ' + '\n  '.join(other[:12]))


def patch_exe(src, dst):
    """a second program file beside the original: loads AFTRM.dll for drawing and may use 4 GB of memory"""
    s = bytearray(open(src, 'rb').read()); hits = [m.start() for m in re.finditer(rb'ddraw\.dll\0', bytes(s), re.I)]
    pe = struct.unpack_from('<I', s, 0x3c)[0]; p = struct.unpack_from('<I', s, pe + 24 + 104)[0]; opt = struct.unpack_from('<H', s, pe + 20)[0]
    secs = [struct.unpack_from('<IIII', s, pe + 24 + opt + 40 * i + 8) for i in range(struct.unpack_from('<H', s, pe + 6)[0])]
    off = lambda r: next(r - va + raw for vs, va, rs, raw in secs if va <= r < va + max(vs, rs)); p = off(p); done = 0
    while (n := struct.unpack_from('<I', s, p + 12)[0]):
        o = off(n)
        if o in hits: s[o:o + 9] = b'AFTRM.dll'; done += 1
        p += 20
    if done != 1: raise Stop('Could not prepare the program file: unexpected layout.')
    struct.pack_into('<H', s, pe + 22, struct.unpack_from('<H', s, pe + 22)[0] | 0x20); open(dst, 'wb').write(s)


def env(game, work):
    e = dict(os.environ, AFTERIMAGE_GAME=game, AFTERIMAGE_WORK=work, AFTERIMAGE_OUT=os.path.join(work, 'out'), AFTERIMAGE_SRC=os.path.join(H, 'source'), PYTHONDONTWRITEBYTECODE='1', PYTHONIOENCODING='utf-8')
    e.pop('PYTHONPATH', None); return e


running = set(); stopping = threading.Event()


def step(name, cmds, e, work):
    done = os.path.join(work, 'done', name)
    if os.path.exists(done): return 0.
    if stopping.is_set(): return None
    t = time.time(); log = os.path.join(work, 'log', name + '.txt')
    with open(log, 'w', encoding='utf-8') as f:
        for c in cmds:
            p = subprocess.Popen([sys.executable, os.path.join(BUILD, c[0])] + c[1:], env=e, cwd=work, stdout=f, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL); running.add(p); r = p.wait(); running.discard(p)
            if stopping.is_set(): return None
            if r: stopping.set(); raise Stop(f'Building "{name}" failed. Details: {log}\nNothing in the game was changed. Often this is too little memory: close other programs and start the installer again with --jobs 1.\nFinished pieces are kept, so it continues where it stopped.')
    open(done, 'w').close(); return time.time() - t


def build(e, work, jobs, only):
    S = [s for s in STEPS if not only or s[0] in only]; sys.path.insert(0, BUILD)
    if not jobs:
        os.environ.setdefault('AFTERIMAGE_WORK', work); import cfg
        jobs = max(1, min((os.cpu_count() or 2) // 5, int((cfg.free_gb() - 1.5) / 7), 3))
    print(f'Building {len(S)} pieces from your copy of the game, {jobs} at a time. This is the long part; the computer will be busy.', flush=True); n = 0; t0 = time.time(); err = None
    ex = ThreadPoolExecutor(jobs)
    try:
        F = [(s, ex.submit(step, s[0], s[1], e, work)) for s in S]
        from concurrent.futures import as_completed
        names = {f: s[0] for s, f in F}
        for f in as_completed(names):
            try: d = f.result()
            except Stop as x: err = err or x; continue
            if d is None: continue
            n += 1; print(f'  [{n:2}/{len(S)}] {names[f]}' + (f'  ({d:.0f} s)' if d else '  (already done)'), flush=True)
    except BaseException:
        stopping.set()
        for p in list(running): p.terminate()
        raise
    finally: ex.shutdown(wait=True)
    if err: raise err
    print(f'Built in {(time.time() - t0) / 60:.1f} minutes.')


PLAY_CMD = r'''@echo off
setlocal
cd /d "%~dp0"
set "KEY=HKCU\Software\Lionhead Studios Ltd\Black & White"
rem The game looks up its own folder here. Your graphics settings are only filled in when there are none yet.
reg add "%KEY%" /f /t REG_SZ /v GameDir /d "%~dp0." >nul
reg query "%KEY%\BWSetup" /v ScreenW >nul 2>&1
if errorlevel 1 (
  reg add "%KEY%\BWSetup" /f /t REG_DWORD /v ScreenW /d 1920 >nul
  reg add "%KEY%\BWSetup" /f /t REG_DWORD /v ScreenH /d 1080 >nul
  reg add "%KEY%\BWSetup" /f /t REG_DWORD /v ScreenD /d 32 >nul
  reg add "%KEY%\BWSetup" /f /t REG_DWORD /v FullScreen /d 0 >nul
)
start "" /d "%~dp0" "%~dp0runafterimage.exe"
endlocal
'''.replace('\n', '\r\n')
PLAY_SH = r'''#!/bin/bash
# Starts the game with Afterimage through Proton (umu-run) or Wine, in its own prefix. WINEPREFIX and PROTONPATH are respected.
G="$(cd "$(dirname "$(readlink -f "$0")")" && pwd)"; export WINEPREFIX="${WINEPREFIX:-${XDG_DATA_HOME:-$HOME/.local/share}/afterimage/prefix}" WINEDLLOVERRIDES="ddraw=b;$WINEDLLOVERRIDES"
if command -v umu-run >/dev/null; then export GAMEID="${GAMEID:-umu-default}" STORE=none; W=umu-run; elif command -v wine >/dev/null; then W=wine; else echo "Install umu-launcher (Proton) or Wine first."; exit 1; fi
mkdir -p "$WINEPREFIX/dosdevices" || exit 1
if [ ! -e "$WINEPREFIX/.afterimage" ]; then
  $W wineboot -u; K='HKCU\Software\Lionhead Studios Ltd\Black & White'
  $W reg add "$K\\BWSetup" /f /t REG_DWORD /v ScreenW /d "${WIDTH:-1920}"; $W reg add "$K\\BWSetup" /f /t REG_DWORD /v ScreenH /d "${HEIGHT:-1080}"
  $W reg add "$K\\BWSetup" /f /t REG_DWORD /v ScreenD /d 32; $W reg add "$K\\BWSetup" /f /t REG_DWORD /v FullScreen /d 0
  $W reg add "$K" /f /t REG_SZ /v GameDir /d 'G:\.' && touch "$WINEPREFIX/.afterimage"
fi
ln -sfn "$G" "$WINEPREFIX/dosdevices/g:"; cd "$G" && exec $W 'G:\runafterimage.exe' "$@"
'''


def install(game, a):
    if not os.path.exists(os.path.join(ASSETS, 'models.zip')): raise Stop('installer/assets/models.zip is missing. Download the complete package from the Releases page, not the source code.')
    old = os.path.join(game, LIST)
    if not os.path.exists(old) and os.path.exists(os.path.join(game, 'Data', 'HD')): raise Stop('There is already a folder Data/HD in the game that did not come from this installer. Move it away first.')
    print('Checking your copy of the game ...', flush=True); check(game)
    work = os.path.join(game, WORKDIR); free = shutil.disk_usage(game).free / 2**30; have = sum(os.path.getsize(os.path.join(d, f)) for d, _, fs in os.walk(work) for f in fs) / 2**30 if os.path.isdir(work) else 0
    if free + have < NEED_GB: raise Stop(f'Not enough space: {NEED_GB} GB are needed on this drive, {free:.1f} GB are free.')
    stamp = os.path.join(work, 'version'); os.makedirs(work, exist_ok=True)
    if not (os.path.exists(stamp) and open(stamp).read() == VERSION): shutil.rmtree(work)
    for d in ('done', 'log', 'numba', 'out/Data/HD/creatures', 'out/Data/HD/models', 'out/Data/HD/tex'): os.makedirs(os.path.join(work, *d.split('/')), exist_ok=True)
    open(stamp, 'w').write(VERSION); out = os.path.join(work, 'out')
    build(env(game, work), work, a.jobs, a.only and a.only.split(','))
    if a.only: return print('Test build finished in', out)
    for f in sorted(os.listdir(os.path.join(H, 'renderer'))): shutil.copyfile(os.path.join(H, 'renderer', f), os.path.join(out, f) if f.endswith('.dll') else os.path.join(out, 'Data', 'HD', f))
    patch_exe(real(game, 'runblack.exe'), os.path.join(out, EXE))
    open(os.path.join(out, 'Play Afterimage.cmd'), 'w', newline='').write(PLAY_CMD); p = os.path.join(out, 'play-afterimage.sh'); open(p, 'w', newline='\n').write(PLAY_SH); os.chmod(p, 0o755)
    files = sorted(os.path.relpath(os.path.join(d, f), out).replace(os.sep, '/') for d, _, fs in os.walk(out) for f in fs)
    if os.path.exists(old): remove(game)                       # replaces an earlier Afterimage
    clash = [f for f in files if os.path.exists(os.path.join(game, *f.split('/')))]
    if clash: raise Stop('These files are already there and are not ours, so nothing was replaced: ' + ', '.join(clash[:5]))
    json.dump(dict(mod='Afterimage', version=VERSION, files=files), open(old, 'w'), indent=0)   # written first, so an interrupted copy can be undone
    for f in files:
        q = os.path.join(game, *f.split('/')); os.makedirs(os.path.dirname(q), exist_ok=True); os.replace(os.path.join(out, *f.split('/')), q)
    shutil.rmtree(work, ignore_errors=True)
    print(f'\nDone: {len(files)} files added, none of the game\'s own files changed.\nStart the game with "' + ('Play Afterimage.cmd' if os.name == 'nt' else 'play-afterimage.sh') + f'" in {game}')


def remove(game):
    L = os.path.join(game, LIST)
    if not os.path.exists(L): return False
    dirs = set()
    for f in json.load(open(L))['files']:
        k = f.split('/')
        if os.path.isabs(f) or '..' in k: continue
        p = os.path.join(game, *k)
        if os.path.isfile(p): os.remove(p)
        while len(k) > 1: k = k[:-1]; dirs.add('/'.join(k))
    for d in sorted(dirs, key=len, reverse=True):
        try: os.rmdir(os.path.join(game, *d.split('/')))       # only empty folders go
        except OSError: pass
    os.remove(L); return True


def uninstall(game, a):
    if not a.yes and not ask(f'Remove Afterimage from {game}? Your saved games stay.'): return
    r = remove(game)
    for f in ('afterimage.log', 'afterimage.ini'):
        if os.path.exists(os.path.join(game, f)): os.remove(os.path.join(game, f))
    if os.path.isdir(os.path.join(game, WORKDIR)): shutil.rmtree(os.path.join(game, WORKDIR)); r = True
    print('Afterimage was removed. The game is as it was before.' if r else 'Afterimage is not installed in this folder.')


def main():
    for f in (sys.stdout, sys.stderr): f.reconfigure(errors='replace')      # a console that cannot show some letter must not stop the install
    p = argparse.ArgumentParser(description='Afterimage installer'); p.add_argument('game', nargs='?'); p.add_argument('--uninstall', action='store_true'); p.add_argument('--yes', action='store_true'); p.add_argument('--jobs', type=int, default=0); p.add_argument('--only')
    a = p.parse_args()
    try:
        g = find_game(a.game, a.yes); (uninstall if a.uninstall else install)(g, a); return 0
    except Stop as x: print('\n' + str(x))
    except KeyboardInterrupt: print('\nStopped. Finished pieces are kept; start the installer again to continue.')
    except EOFError: print('\nNo answer, nothing done.')
    except PermissionError as x: print(f'\nNo permission to write: {x.filename}\nMove the game out of Program Files, or run the installer as administrator.')
    return 1


if __name__ == '__main__': sys.exit(main())
