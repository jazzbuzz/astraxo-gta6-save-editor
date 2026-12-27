# Cases after the ideas of Save Garage's tests/test_vodka_161.py and test_vodkawrite_162.py (Copyright (C) 2026 NotHGM, GPL-3.0), written new.
# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these lines and every other credit in this file.
"""Where the PC copies keep their saves, and whether their game is open (engine/pcplaces.py, TRIAL): VODKA's data folder
in the order VODKA looks (the environment, its launcher-config.json, the default folders), only folders that really
hold a game folder, the Linux places, AppData and app packages, and the running check.

Every environment here is made up and every folder is synthetic, in a temporary folder removed at the end: nothing reads
the real %APPDATA%, %LOCALAPPDATA% or a VODKA folder (candidates and found always get a made-up env). The running check is
fed made-up process lists (a stand-in psutil, tasklist's output, /proc); its one real call only prints what it sees.

  P1 candidates on Windows: the order, the launcher config, no doubles
  P2 launcher_config: absolute paths only, at most 1 MiB, bad JSON, a byte order mark
  P3 found: only folders data_root takes, doubles merged
  P4 candidates on Linux
  P5 under_appdata and in_package
  P6 running: psutil, tasklist, /proc, the game programs; one real call (printed, not judged)
  P7 the other PC copies' folders and the owner's VehicleForge launcher (2026-12-27)

Run:  python -I -X utf8 engine/test_pcplaces.py     (exit code 1 when a check fails)
"""
import ctypes
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import traceback
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))     # python -I leaves the script's folder out
import pcplaces as P                                                # noqa: E402
import pcsave as S                                                  # noqa: E402

TMP = Path(tempfile.mkdtemp(prefix='astraxo-pcplaces-'))
COUNT = {'pass': 0, 'fail': 0, 'skip': 0}
FAILS = []
HIDE = [(f(p), name) for p, name in ((TMP, '<tmp>'), (Path.home(), '~'))
        for f in (str, lambda p: str(p).replace('\\', '\\\\'), lambda p: p.as_posix())]
WIN = os.name == 'nt'


def check(ok, what, detail=''):
    if ok:
        COUNT['pass'] += 1
    else:
        COUNT['fail'] += 1
        FAILS.append(what)
    said = '' if ok or detail == '' else '  -> %r' % (detail,)
    for text, name in HIDE:
        said = said.replace(text, name)
    print(('PASS ' if ok else 'FAIL ') + what + said, flush=True)


def skip(what, why):
    COUNT['skip'] += 1
    print('SKIP %s (%s)' % (what, why), flush=True)


def fresh(name):
    p = TMP / name
    p.mkdir()
    return p


def game_folder(data):
    """A data folder the way the copies make it: 7952987A/saves/<user>/<config>/ (data_root needs no more)."""
    (Path(data) / S.TITLE_ID / 'saves' / S.USER / S.SCID).mkdir(parents=True)
    return Path(data)


def launcher(roaming, cfg, bom=False):
    d = Path(roaming) / P.LAUNCHER_ID
    d.mkdir(parents=True, exist_ok=True)
    raw = cfg if isinstance(cfg, bytes) else json.dumps(cfg).encode('utf-8')
    (d / 'launcher-config.json').write_bytes((b'\xef\xbb\xbf' if bom else b'') + raw)
    return d


# ---------------------------------------------------------------- P1 candidates on Windows
def part_windows():
    t = fresh('windows')
    roaming, local = t / 'Roaming', t / 'Local'
    game_dir, data_dir, env_dir = t / 'Games' / 'GTA VI', t / 'D' / 'vodka-data', t / 'env'
    base = launcher(roaming, {'paths': {'gameDir': str(game_dir), 'dataDir': str(data_dir), 'cacheDir': str(t / 'cache')},
                              'language': 'en'}, bom=True)
    env = {'APPDATA': str(roaming), 'LOCALAPPDATA': str(local), 'LARP_DATA_DIR': str(env_dir)}
    got = P.candidates(env, 'windows')
    want = [(str(env_dir), 'vodka', 'env'), (str(data_dir), 'vodka', 'launcher'), (str(game_dir / 'data'), 'vodka', 'launcher'),
            (str(base / 'data'), 'vodka', 'default'), (str(local / 'larp' / 'data'), 'vodka', 'runtime')]
    check(got == want, "P1 VODKA's order: LARP_DATA_DIR, the launcher's paths.dataDir, paths.gameDir\\data, %APPDATA%\\app.skuza.vodka\\data, "
          "%LOCALAPPDATA%\\larp\\data (nothing else of the config read)", got)
    got = P.candidates({'APPDATA': str(t / 'other'), 'LOCALAPPDATA': str(local)}, 'windows')
    check(got == [(str(t / 'other' / P.LAUNCHER_ID / 'data'), 'vodka', 'default'), (str(local / 'larp' / 'data'), 'vodka', 'runtime')],
          'P1 no launcher config and no LARP_DATA_DIR: the launcher\'s default folder, then the runtime\'s own', got)
    check(P.candidates({'LOCALAPPDATA': str(local)}, 'windows') == [(str(local / 'larp' / 'data'), 'vodka', 'runtime')] and
          P.candidates({}, 'windows') == [] and P.candidates({'LARP_DATA_DIR': '   ', 'APPDATA': ' ', 'LOCALAPPDATA': ''}, 'windows') == [],
          'P1 only what the environment has: no APPDATA, nothing at all, blank values')
    launcher(t / 'only-game', {'paths': {'gameDir': str(game_dir)}})
    got = P.candidates({'APPDATA': str(t / 'only-game')}, 'windows')
    check(got == [(str(game_dir / 'data'), 'vodka', 'launcher'), (str(t / 'only-game' / P.LAUNCHER_ID / 'data'), 'vodka', 'default')],
          'P1 a launcher config with only paths.gameDir: its data folder, then the default', got)
    # doubles: the same folder named twice is listed once, where it comes first
    same = dict(env, LARP_DATA_DIR=str(base / 'data') + os.sep)
    got = P.candidates(same, 'windows')
    check([p for p, _, _ in got].count(str(base / 'data')) == 0 and len(got) == 4 and got[0] == (str(base / 'data') + os.sep, 'vodka', 'env'),
          'P1 no doubles: LARP_DATA_DIR naming the default folder (with a trailing separator) is listed once, as env', got)
    launcher(t / 'dup', {'paths': {'dataDir': str(local / 'larp' / 'data')}})
    got = P.candidates({'APPDATA': str(t / 'dup'), 'LOCALAPPDATA': str(local)}, 'windows')
    check(got == [(str(local / 'larp' / 'data'), 'vodka', 'launcher'), (str(t / 'dup' / P.LAUNCHER_ID / 'data'), 'vodka', 'default')],
          'P1 no doubles: a launcher dataDir that is the runtime\'s folder is listed once, as launcher', got)
    if WIN:
        got = P.candidates(dict(env, LARP_DATA_DIR=str(base / 'data').upper()), 'windows')
        check(len(got) == 4 and got[0][2] == 'env' and all(h != 'default' for _, _, h in got),
              'P1 no doubles on Windows: the same folder in other case is one folder', got)
    check(P.candidates(env, 'other') == [], 'P1 another system: no candidates')


# ---------------------------------------------------------------- P2 launcher_config
def part_launcher():
    t = fresh('launcher')
    a, b = str(t / 'a'), str(t / 'b')

    def read(name, raw):
        p = t / name
        p.write_bytes(raw)
        return P.launcher_config(p)
    good = json.dumps({'paths': {'dataDir': a, 'gameDir': b}}).encode('utf-8')
    check(read('plain.json', good) == {'dataDir': a, 'gameDir': b}, 'P2 launcher_config: paths.dataDir and paths.gameDir')
    check(read('bom.json', b'\xef\xbb\xbf' + good) == {'dataDir': a, 'gameDir': b}, 'P2 a UTF-8 byte order mark is accepted')
    got = read('rel.json', json.dumps({'paths': {'dataDir': 'relative\\data', 'gameDir': b}}).encode())
    check(got == {'gameDir': b}, 'P2 a relative path is left out, the other kept', got)
    got = read('rel2.json', json.dumps({'paths': {'dataDir': '..\\up', 'gameDir': 'data'}}).encode())
    check(got == {}, 'P2 only relative paths: nothing', got)
    check(read('big.json', good + b' ' * (P.MAX_CONFIG + 1 - len(good))) == {}, 'P2 a file over 1 MiB is not read')
    check(read('full.json', good + b' ' * (P.MAX_CONFIG - len(good))) == {'dataDir': a, 'gameDir': b}, 'P2 a file of exactly 1 MiB still is')
    for i, (what, raw) in enumerate([('bad JSON', b'{not json'), ('bad UTF-8', b'{"paths": {"dataDir": "\xff\xfe"}}'), ('a list', b'[1, 2]'),
                      ('paths that is no object', json.dumps({'paths': [a, b]}).encode()), ('no paths', json.dumps({'language': 'en'}).encode()),
                      ('values that are no text', json.dumps({'paths': {'dataDir': 5, 'gameDir': [b]}}).encode()),
                      ('blank values', json.dumps({'paths': {'dataDir': '', 'gameDir': '   '}}).encode()), ('an empty file', b'')]):
        got = read('bad-%d.json' % i, raw)
        check(got == {}, 'P2 %s: nothing' % what, got)
    check(P.launcher_config(t / 'missing.json') == {} and P.launcher_config(t) == {}, 'P2 no such file, or a folder: nothing')


# ---------------------------------------------------------------- P3 found
def part_found():
    t = fresh('found')
    roaming, local = t / 'Roaming', t / 'Local'
    default = game_folder(roaming / P.LAUNCHER_ID / 'data')
    (local / 'larp' / 'data').mkdir(parents=True)                       # there, but no save folder in it
    env = {'APPDATA': str(roaming), 'LOCALAPPDATA': str(local)}
    got = P.found(env, 'windows')
    check(got == [{'path': str(default), 'runners': ['vodka'], 'how': 'default'}], 'P3 found: only the folder that holds 7952987A\\saves', got)
    got = P.found(dict(env, LARP_DATA_DIR=str(default / S.TITLE_ID)), 'windows')
    check(got == [{'path': str(default), 'runners': ['vodka'], 'how': 'env'}],
          'P3 LARP_DATA_DIR naming 7952987A inside the same folder: one folder (data_root\'s), found first by the environment', got)
    got = P.found(dict(env, LARP_DATA_DIR='relative\\data'), 'windows')
    check(got == [{'path': str(default), 'runners': ['vodka'], 'how': 'default'}], 'P3 a relative LARP_DATA_DIR is left out', got)
    other = game_folder(t / 'D' / 'vodka-data')
    launcher(roaming, {'paths': {'dataDir': str(other), 'gameDir': str(t / 'Games' / 'no-data-here')}})
    got = P.found(env, 'windows')
    check(got == [{'path': str(other), 'runners': ['vodka'], 'how': 'launcher'}, {'path': str(default), 'runners': ['vodka'], 'how': 'default'}],
          'P3 two game folders: both, in VODKA\'s order; the gameDir without a data folder left out', got)
    check(P.found({'APPDATA': str(t / 'none'), 'LOCALAPPDATA': str(t / 'none2')}, 'windows') == [] and P.found({}, 'windows') == [],
          'P3 nothing there: nothing found')


# ---------------------------------------------------------------- P4 candidates on Linux
def part_linux():
    def norm(got):
        return [(Path(p), r, h) for p, r, h in got]
    got = P.candidates({'HOME': '/home/p'}, 'linux')
    check(norm(got) == [(Path('/home/p/.local/share/vodka/data'), 'vodka', 'default')], 'P4 Linux: ~/.local/share/vodka/data', got)
    got = P.candidates({'HOME': '/home/p', 'XDG_DATA_HOME': '/xdg', 'LARP_LINUX_DATA': '/games/saves', 'LARP_DATA_DIR': 'Z:\\not\\linux'}, 'linux')
    check(norm(got) == [(Path('/games/saves'), 'vodka', 'env'), (Path('/xdg/vodka/data'), 'vodka', 'default'),
                        (Path('/home/p/.local/share/vodka/data'), 'vodka', 'default')] and got[0][0] == '/games/saves',
          'P4 Linux order: LARP_LINUX_DATA, $XDG_DATA_HOME/vodka/data, ~/.local/share/vodka/data; a Windows LARP_DATA_DIR left out', got)
    got = P.candidates({'LARP_LINUX_DATA': '/a', 'LARP_DATA_DIR': '/b'}, 'linux')
    check(got == [('/a', 'vodka', 'env'), ('/b', 'vodka', 'env')], 'P4 both variables, LARP_LINUX_DATA first', got)
    got = P.candidates({'HOME': '/home/p', 'XDG_DATA_HOME': '/home/p/.local/share'}, 'linux')
    check(len(got) == 1 and norm(got)[0][0] == Path('/home/p/.local/share/vodka/data'), 'P4 no doubles: XDG_DATA_HOME at its usual place is one folder', got)
    check(P.candidates({'HOME': 'home/p', 'XDG_DATA_HOME': 'xdg', 'LARP_LINUX_DATA': 'games', 'LARP_DATA_DIR': ''}, 'linux') == [],
          'P4 relative or blank values are left out')
    check(P.candidates({'APPDATA': 'C:\\Users\\x\\AppData\\Roaming', 'LOCALAPPDATA': 'C:\\Users\\x\\AppData\\Local'}, 'linux') == [],
          'P4 the Windows variables mean nothing on Linux')


# ---------------------------------------------------------------- P5 under_appdata, in_package
class FakeOs:
    """os for pcplaces, with some names replaced."""

    def __init__(self, **over):
        self.over = over

    def __getattr__(self, k):
        return self.over[k] if k in self.over else getattr(os, k)


def part_appdata():
    t = fresh('appdata')
    env = {'APPDATA': str(t / 'Roaming'), 'LOCALAPPDATA': str(t / 'Local')}
    yes = [t / 'Roaming' / P.LAUNCHER_ID / 'data', t / 'Local' / 'larp' / 'data', t / 'Roaming', str(t / 'Local' / 'x')]
    no = [t / 'RoamingX' / 'data', t / 'Games' / 'data', t, t / 'Local2']
    check(all(P.under_appdata(p, env) for p in yes), 'P5 under_appdata: a folder inside %APPDATA% or %LOCALAPPDATA%, or that folder itself',
          [str(p) for p in yes if not P.under_appdata(p, env)])
    check(not any(P.under_appdata(p, env) for p in no), 'P5 under_appdata: not a folder beside them whose name starts the same, nor above',
          [str(p) for p in no if P.under_appdata(p, env)])
    check(not P.under_appdata(t / 'Roaming' / 'x', {}) and P.under_appdata(t / 'Roaming' / 'x', {'APPDATA': str(t / 'Roaming') + os.sep}),
          'P5 under_appdata: no variables, False; a variable with a trailing separator still counts')
    if WIN:
        check(P.under_appdata(str(t / 'roaming' / 'X').upper(), env), 'P5 under_appdata on Windows: without case')
    got = P.in_package()
    print('     in_package() on this PC: %r' % (got,), flush=True)
    check(isinstance(got, bool), 'P5 in_package gives True or False', got)

    class Kernel:
        def __init__(self, rc):
            self.rc = rc

        def GetCurrentPackageFullName(self, n, buf):
            return self.rc
    fake = lambda rc: SimpleNamespace(c_uint32=ctypes.c_uint32, byref=ctypes.byref, windll=SimpleNamespace(kernel32=Kernel(rc)))  # noqa: E731
    with patch.object(P, 'os', FakeOs(name='nt')):
        with patch.object(P, 'ctypes', fake(15700)):
            plain = P.in_package()
        with patch.object(P, 'ctypes', fake(122)):
            packed = P.in_package()
        with patch.object(P, 'ctypes', SimpleNamespace(c_uint32=ctypes.c_uint32, byref=ctypes.byref)):
            old = P.in_package()
    with patch.object(P, 'os', FakeOs(name='posix')):
        posix = P.in_package()
    check((plain, packed, old, posix) == (False, True, False, False), 'P5 in_package: no package (15700) False; a package identity (122, its '
          'name needs a buffer) True; no such call (older Windows) False; not Windows False', (plain, packed, old, posix))


# ---------------------------------------------------------------- P6 running
def psutil_with(names=None, fails=False):
    def process_iter(attrs=None):
        if fails:
            raise RuntimeError('access denied')
        return [SimpleNamespace(info={'name': n}) for n in names]
    return SimpleNamespace(process_iter=process_iter)


def tasklist(out=b'', code=0, raises=None):
    if raises is not None:
        return patch.object(P.subprocess, 'run', side_effect=raises)
    return patch.object(P.subprocess, 'run', return_value=subprocess.CompletedProcess(['tasklist'], code, out, b''))


def proc(table, listing=None):
    """/proc for the Linux check: listing (or an error) for os.listdir('/proc'), table {pid: cmdline bytes}."""
    def listdir(p):
        if p != '/proc':
            return os.listdir(p)
        if isinstance(listing, Exception):
            raise listing
        return list(table) + ['self', 'net'] if listing is None else list(listing)

    def opener(path, mode='r', *a, **k):
        pid = str(path).split('/')[2] if str(path).startswith('/proc/') else None
        if pid in table and str(path).endswith('/cmdline'):
            return io.BytesIO(table[pid])
        raise FileNotFoundError(path)
    return patch.object(P, 'os', FakeOs(listdir=listdir)), patch.object(P, 'open', opener, create=True)


def part_running():
    state, seen = P.running()
    print('     running() on this PC: %r (not judged: it depends on what runs here)' % ((state, seen),), flush=True)
    check(state in (True, False, None) and isinstance(seen, list) and all(isinstance(n, str) for n in seen),
          'P6 running() gives (True, False or None, a list of names)', (state, seen))
    spec = ['vodka.exe', 'larp.exe', 'MiniXS.exe', 'bandaid.exe', 'ReVictory-RDNA3.exe', 'victory.exe', 'victory-amd.exe', 'JustCity.exe',
            'darner.exe', 'darner-3d-rtx-pareto-residency.exe', 'kestrel-next.exe', 'leila.exe', 'revive-runtime.exe', 'DarlingLucia.exe',
            'kelvaroq-engine.exe', 'yotikz.exe', 'clancy.exe', 'larp-znver5.exe', 'palmline.exe', 'tequila.exe', 'leonida.exe',
            'game_scarlett_master.exe']
    check(all(n == n.lower() for n in P.GAME_EXES) and {n.lower() for n in spec} <= P.GAME_EXES and not any('launcher' in n for n in P.GAME_EXES),
          'P6 GAME_EXES: the game programs of every PC copy in SPEC 1.9 and VIctory\'s game_scarlett_master.exe, lower case, no launcher',
          sorted({n.lower() for n in spec} - P.GAME_EXES))
    cases = [('psutil sees VODKA.exe', dict(names=['System', 'explorer.exe', 'VODKA.exe', None, 'vodka-launcher.exe']), (True, ['vodka.exe'])),
             ('psutil sees two game programs', dict(names=['larp.exe', 'Victory.exe']), (True, ['larp.exe', 'victory.exe'])),
             ('psutil sees only launchers and other programs', dict(names=['vodka-launcher.exe', 'explorer.exe', 'python.exe']), (False, []))]
    for what, kw, want in cases:
        with patch.dict(sys.modules, {'psutil': psutil_with(**kw)}):
            got = P.running(system='windows')
        check(got == want, 'P6 %s: %r' % (what, want), got)
    with patch.dict(sys.modules, {'psutil': psutil_with(names=['Custom.exe'])}):
        got = P.running(names={'custom.exe'}, system='windows')
    check(got == (True, ['custom.exe']), 'P6 running(names=...) looks for those names', got)
    with patch.dict(sys.modules, {'psutil': psutil_with(names=['LARP.EXE'])}):
        check(P.running_state() is True, 'P6 running_state: running()\'s state alone')
    out = (b'"System Idle Process","0","Services","0","8 K"\r\n"VODKA.exe","4242","Console","1","9,000,000 K"\r\n'
           b'"vodka-launcher.exe","4243","Console","1","90,000 K"\r\n')
    for what, mod in (('psutil missing', None), ('psutil refused', psutil_with(fails=True)), ('psutil seeing nothing', psutil_with(names=[]))):
        with patch.dict(sys.modules, {'psutil': mod}), tasklist(out) as run:
            got = P.running(system='windows')
        args = run.call_args
        check(got == (True, ['vodka.exe']) and args[0][0][0] == 'tasklist' and args[1].get('creationflags') == P.NOWIN and args[1].get('timeout'),
              'P6 %s: tasklist\'s list read instead (no window, a timeout): VODKA.exe seen' % what, got)
    with patch.dict(sys.modules, {'psutil': None}):
        for what, ctx, want in [('only a launcher', tasklist(b'"vodka-launcher.exe","1","Console","1","1 K"\r\n"explorer.exe","2","Console","1","1 K"\r\n'), (False, [])),
                                ('tasklist failing (exit code 1)', tasklist(b'"vodka.exe","1"\r\n', code=1), (None, [])),
                                ('tasklist listing nothing', tasklist(b''), (None, [])),
                                ('no tasklist', tasklist(raises=OSError('no tasklist')), (None, [])),
                                ('tasklist hanging', tasklist(raises=subprocess.TimeoutExpired('tasklist', 15)), (None, []))]:
            with ctx:
                got = P.running(system='windows')
            check(got == want, 'P6 tasklist with %s: %r' % (what, want), got)
        check(P.running(system='other') == (None, []), 'P6 another system without psutil: can\'t tell (None)')
        for what, table, listing, want in [
                ('VODKA under Wine as a Windows path', {'1': b'/sbin/init\0', '20': b'Z:\\games\\vodka\\VODKA.exe\0--console\0series-s\0'}, None, (True, ['vodka.exe'])),
                ('larp.exe as the third word of wine\'s', {'7': b'/usr/bin/wine64-preloader\0/usr/bin/wine64\0C:\\GTA\\larp.exe\0'}, None, (True, ['larp.exe'])),
                ('only the launcher', {'1': b'/sbin/init\0', '30': b'/opt/vodka/vodka-launcher\0--x\0'}, None, (False, [])),
                ('a process that ends meanwhile', {'1': b'/sbin/init\0'}, ['1', '99'], (False, [])),
                ('no process at all', {}, [], (None, [])),
                ('no /proc', {}, FileNotFoundError('/proc'), (None, []))]:
            a, b = proc(table, listing)
            with a, b:
                got = P.running(system='linux')
            check(got == want, 'P6 Linux /proc with %s: %r' % (what, want), got)


# ---------------------------------------------------------------- P7 the other PC copies and VehicleForge (2026-12-27)
def part_more():
    t = fresh('more')
    roaming, local, home = t / 'Roaming', t / 'Local', t / 'Home'
    runners = local / 'VehicleForge' / 'Runners'
    old = game_folder(runners / 'aaaa' / 'session' / 'data')
    new = game_folder(runners / 'bbbb' / 'session' / 'data')
    (runners / 'cccc' / 'VehicleForge').mkdir(parents=True)                 # a runner with no session yet
    for d, when in ((old, 1000), (new, 2000)):
        v = d / S.TITLE_ID / 'saves' / S.USER / S.SCID / S.container_folder('SARC0000') / 'v1'
        v.mkdir(parents=True)
        os.utime(v, (when, when))
    vic = game_folder(local / 'victory' / 'data')
    unz = game_folder(home / 'Desktop' / 'MiniXS' / 'data')
    yot = game_folder(home / 'Downloads' / 'Yotikz-1.2' / 'data')
    env = {'APPDATA': str(roaming), 'LOCALAPPDATA': str(local), 'USERPROFILE': str(home)}
    got = P.vehicleforge(env)
    check(got == [str(new), str(old)], 'P7 VehicleForge: every runner with a session data folder, the one saved in last first', got)
    found = {f['path']: f for f in P.found(env, 'windows')}
    check(set(found) == {str(new), str(old), str(vic), str(unz), str(yot)} and found[str(new)]['runners'] == ['vehicleforge']
          and found[str(vic)]['runners'] == ['victory'] and found[str(unz)]['runners'] == ['minixs'] and found[str(yot)]['runners'] == ['yotikz'],
          'P7 found: the VehicleForge sessions, VIctory\'s folder, a MiniXS unzipped on the Desktop, a yotikz folder in Downloads', found)
    check(P.zip_only(vic, env) and not P.zip_only(new, env) and not P.zip_only(unz, env),
          'P7 VIctory\'s folder is read only (its own Import); VehicleForge\'s and MiniXS\'s are written in place')
    check(P.last_saved(new) == 2000 and P.last_saved(t / 'nothing') == 0, 'P7 last_saved: the newest version folder\'s time, 0 for no folder')
    check(P.more_candidates(env, 'linux') == [] and P.more_candidates({}, 'windows') == [] and P.vehicleforge({}) == [],
          'P7 nothing on Linux, nothing with no environment')
    check(P.candidates(env, 'windows') == [(str(roaming / P.LAUNCHER_ID / 'data'), 'vodka', 'default'), (str(local / 'larp' / 'data'), 'vodka', 'runtime')],
          'P7 VODKA\'s own list stays as it was (the other copies come after it, in found)', P.candidates(env, 'windows'))


PARTS = [part_windows, part_launcher, part_found, part_linux, part_appdata, part_running, part_more]


def main():
    started = time.time()
    try:
        for part in PARTS:
            print('-- %s' % part.__name__[5:], flush=True)
            try:
                part()
            except Exception:                      # noqa: BLE001 - a part that breaks is a failure, the others still run
                traceback.print_exc()
                check(False, '%s ran to its end without an unexpected error' % part.__name__)
    finally:
        shutil.rmtree(TMP, ignore_errors=True)
    total = sum(COUNT.values())
    print('\ntest_pcplaces: %d checks, %d passed, %d failed, %d skipped (%.0f s)' % (total, COUNT['pass'], COUNT['fail'], COUNT['skip'], time.time() - started))
    for f in FAILS:
        print('  FAILED: ' + f)
    sys.exit(1 if COUNT['fail'] else 0)


if __name__ == '__main__':
    main()
