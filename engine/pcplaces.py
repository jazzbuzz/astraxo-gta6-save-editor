# Adapted from gta6-save-to-anything by Noamb15 (MIT) and Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3; see LICENSE.
# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these lines and every other credit in this file.
#
# Where VODKA keeps its data folder (its launcher-config.json, the environment variables and the default folders) and
# the running check: Save Garage's engine/vodka.py (https://github.com/NotHGM/save-garage, commit
# d0eb3fda972e5bd9cd8600da6db3a061d503a198), GPL-3.0, which read VODKA (skuza-oss/vodka, GPL-3.0) as documentation only.
# The names of the PC copies' game programs and the data folders each looks in (2026-12-27): gta6-save-to-anything by Noamb15 (https://github.com/Noamb15/gta6-save-to-anything,
# src/victory.rs at commit 86e2310ca2eed4af2d12954a3742ff5862d9d625), under the MIT License; its notice is in pcsave.py.
# No code of any PC copy is used or run: nothing here starts or ends a program.
"""Where the PC copies of GTA VI keep their saves on this computer, and whether their game is open. TRIAL.

Phase 1 (2026-12-24) finds VODKA's data folder by itself, in the order VODKA looks. 2026-12-27: also the folders of the
other PC copies on Windows (more_candidates) and of the owner's own VehicleForge launcher (Runners\\<id>\\session\\data);
any other folder is picked by the player (pcsave.data_root checks it). The running check reads the list of programs only, and knows the game
programs of every PC copy the save converter names (a renamed program is not seen: the page also asks to close the game)."""
import ctypes
import json
import os
import subprocess
import sys
from pathlib import Path

import pcsave as S

LAUNCHER_ID = 'app.skuza.vodka'                 # VODKA's launcher: %APPDATA%\app.skuza.vodka
MAX_CONFIG = 1024 * 1024
NOWIN = getattr(subprocess, 'CREATE_NO_WINDOW', 0)
# the game programs of the PC copies (never their launchers, which write no save), lower case
GAME_EXES = frozenset(n.lower() for n in (
    'vodka.exe', 'larp.exe', 'MiniXS.exe', 'bandaid.exe', 'ReVictory-RDNA3.exe', 'larp-znver5.exe',
    'victory.exe', 'victory-amd.exe', 'game_scarlett_master.exe',
    'JustCity.exe', 'darner.exe', 'darner-3d-rtx-pareto-residency.exe', 'kestrel-next.exe', 'leila.exe',
    'revive-runtime.exe', 'DarlingLucia.exe', 'kelvaroq-engine.exe', 'yotikz.exe', 'clancy.exe', 'palmline.exe',
    'tequila.exe', 'leonida.exe'))


def system_name():
    return 'windows' if sys.platform.startswith('win') else 'linux' if sys.platform.startswith('linux') else 'other'


def launcher_config(path):
    """paths.dataDir and paths.gameDir of a VODKA launcher-config.json, or {}. Nothing else in it is read."""
    try:
        if os.path.getsize(path) > MAX_CONFIG:
            return {}
        raw = Path(path).read_bytes()
        cfg = json.loads(raw[3:] if raw.startswith(b'\xef\xbb\xbf') else raw)
    except (OSError, ValueError):
        return {}
    paths = cfg.get('paths') if isinstance(cfg, dict) else None
    if not isinstance(paths, dict):
        return {}
    return {k: paths[k].strip() for k in ('dataDir', 'gameDir')
            if isinstance(paths.get(k), str) and paths[k].strip() and '\x00' not in paths[k] and os.path.isabs(paths[k].strip())}


def candidates(env=None, system=None):
    """Where VODKA may keep its data folder, in the order VODKA itself looks: [(path, runner, how)], without doubles.
    Only folders that hold a save folder count (found())."""
    env = os.environ if env is None else env
    system = system or system_name()
    get = lambda k: (env.get(k) or '').strip()          # noqa: E731
    out = []
    if system == 'windows':
        if get('LARP_DATA_DIR'):
            out.append((get('LARP_DATA_DIR'), 'vodka', 'env'))
        if get('APPDATA'):
            base = Path(get('APPDATA')) / LAUNCHER_ID
            cfg = launcher_config(base / 'launcher-config.json')
            if cfg.get('dataDir'):
                out.append((cfg['dataDir'], 'vodka', 'launcher'))
            if cfg.get('gameDir'):
                out.append((str(Path(cfg['gameDir']) / 'data'), 'vodka', 'launcher'))
            out.append((str(base / 'data'), 'vodka', 'default'))
        if get('LOCALAPPDATA'):
            out.append((str(Path(get('LOCALAPPDATA')) / 'larp' / 'data'), 'vodka', 'runtime'))
    elif system == 'linux':
        for k in ('LARP_LINUX_DATA', 'LARP_DATA_DIR'):
            if get(k).startswith('/'):
                out.append((get(k), 'vodka', 'env'))
        xdg = get('XDG_DATA_HOME')
        if xdg.startswith('/'):
            out.append((str(Path(xdg) / 'vodka' / 'data'), 'vodka', 'default'))
        if get('HOME').startswith('/'):
            out.append((str(Path(get('HOME')) / '.local' / 'share' / 'vodka' / 'data'), 'vodka', 'default'))
    seen, uniq = set(), []
    for p, runner, how in out:
        if '\x00' in p:                             # a NUL in a path (an environment variable): no folder
            continue
        try:
            key = os.path.normcase(os.path.abspath(p))
        except ValueError:
            continue
        if key not in seen:
            seen.add(key)
            uniq.append((p, runner, how))
    return uniq


def unzip_parents(env):
    """The usual places people unzip a PC copy (the converter's list, victory.rs): Desktop, Downloads, Documents and Games of
    the user's own folder, then Games and the root of the system drive, D: and E:. Only from env (a test's env names none)."""
    get = lambda k: (env.get(k) or '').strip()          # noqa: E731
    out = []
    if get('USERPROFILE'):
        out += [Path(get('USERPROFILE')) / n for n in ('Desktop', 'Downloads', 'Documents', 'Games')]
    if get('SystemDrive'):
        drives = [get('SystemDrive').rstrip('\\/') + '\\', 'D:\\', 'E:\\']
        out += [Path(d) / 'Games' for d in drives] + [Path(d) for d in drives]
    return out


def _called(start, parents, inside=('data',)):
    """<parent>/<a folder whose name starts with start, without - _ and spaces, any case>/<inside>, for each parent."""
    out = []
    for p in parents:
        try:
            with os.scandir(p) as it:
                names = sorted(e.name for e in it if e.is_dir(follow_symlinks=False))
        except OSError:
            continue
        for n in names:
            if n.lower().replace('-', '').replace('_', '').replace(' ', '').startswith(start):
                out.append(str(Path(p, n, *inside)))
    return out


def vehicleforge(env):
    """The owner's own launcher keeps each game it starts in %LOCALAPPDATA%\\VehicleForge\\Runners\\<id>\\session\\data (the
    same layout as VODKA's data folder; its game program is VODKA's larp.exe or game_scarlett_master.exe). Every <id> that
    has that folder, the one saved in last first."""
    base = (env.get('LOCALAPPDATA') or '').strip()
    if not base:
        return []
    runners = Path(base) / 'VehicleForge' / 'Runners'
    try:
        with os.scandir(runners) as it:
            ids = sorted(e.name for e in it if e.is_dir(follow_symlinks=False))
    except OSError:
        return []
    out = [runners / i / 'session' / 'data' for i in ids]
    out = [p for p in out if S.plain_dir(p)]
    return [str(p) for p in sorted(out, key=last_saved, reverse=True)]


def last_saved(root):
    """When a save of this data folder was written last (the newest version folder of any container), or 0."""
    best = 0
    try:
        top = S.data_root(root)
        for prov in S.providers(top) if top is not None else []:
            with os.scandir(prov) as it:
                for c in it:
                    if not S.folder_container(c.name):
                        continue
                    try:
                        with os.scandir(c.path) as vs:
                            for v in vs:
                                if S.VERSION_RE.fullmatch(v.name):
                                    best = max(best, v.stat(follow_symlinks=False).st_mtime)
                    except OSError:
                        continue
    except (OSError, ValueError, TypeError):
        return best
    return best


def more_candidates(env=None, system=None):
    """The data folders of the other PC copies on Windows (gta6-save-to-anything, src/victory.rs, the folders each looks
    in, without their launchers' own setting files), and the owner's VehicleForge launcher: [(path, runner, how)]. The
    VIctory and Leonida folders are listed to read; zip_only() keeps them from being written into."""
    env = os.environ if env is None else env
    if (system or system_name()) != 'windows':
        return []
    get = lambda k: (env.get(k) or '').strip()          # noqa: E731
    local = Path(get('LOCALAPPDATA')) if get('LOCALAPPDATA') else None
    roam = Path(get('APPDATA')) if get('APPDATA') else None
    parents = unzip_parents(env)
    out = [(p, 'vehicleforge', 'runtime') for p in vehicleforge(env)]
    add = lambda p, runner, how='default': out.append((str(p), runner, how))   # noqa: E731
    for k, runner in (('VICTORY_DATA_DIR', 'victory'), ('LEONIDA_DATA_DIR', 'mandy'), ('DARNER_DATA_DIR', 'justcity'),
                      ('KN_DATA_DIR', 'kestrel-next'), ('LEILA_DATA_DIR', 'leila'), ('VICTORYX_DATA_DIR', 'revive'),
                      ('KELVAROQ_DATA_DIR', 'kelvaroq'), ('YOTIKZ_DATA_DIR', 'yotikz'), ('CLANCY_DATA_DIR', 'clancy'),
                      ('PALMLINE_DATA_DIR', 'palmline'), ('TEQUILA_DATA_DIR', 'tequila')):
        if get(k):
            add(get(k), runner, 'env')
    if get('VICTORY_HOME'):
        add(Path(get('VICTORY_HOME')) / 'data', 'victory', 'env')
    if get('DARNER_HOME'):
        add(Path(get('DARNER_HOME')) / 'data', 'justcity', 'env')
    if local is not None:
        for parts, runner in ((('victory', 'data'), 'victory'), (('VIctoryBogdy', 'data'), 'victory-bogdy'),
                              (('revictory', 'data'), 'revictory'), (('Leonida', 'd3d12', 'data'), 'mandy'),
                              (('JustCity', 'data'), 'justcity'), (('darner', 'data'), 'darner'),
                              (('kestrel-next', 'data'), 'kestrel-next'), (('Leila', 'data'), 'leila'),
                              (('VictoryX', 'game', 'data'), 'revive'), (('VictoryX', 'data'), 'revive'),
                              (('DarlingLucia', 'data'), 'darlinglucia'), (('Kelvaroq', 'data'), 'kelvaroq'),
                              (('yotikz', 'data'), 'yotikz'), (('clancy', 'data'), 'clancy'), (('palmline', 'data'), 'palmline'),
                              (('tequila', 'data'), 'tequila')):          # larp\data: VODKA's own list has it
            add(local.joinpath(*parts), runner)
    if roam is not None:
        add(roam / 'app.vglalala.vodka-rdna' / 'data', 'vodka-rdna')
    for p in parents:
        for name, runner in (('Larp', 'larpcity'), ('LarpCity', 'larpcity'), ('MiniXS', 'minixs'), ('larp-amd', 'larp-amd'),
                             ('ReVictory-RDNA3', 'revictory-rdna3'), ('kestrel-next', 'kestrel-next'), ('Gimmzy', 'gimmzy'),
                             ('GIMZZY', 'gimmzy'), ('GimmzyLARP', 'gimmzy'), ('GIMZZY LARP', 'gimmzy'), ('DarlingLucia', 'darlinglucia'),
                             ('vodka-rdna', 'vodka-rdna'), ('vodka-rdna-win64', 'vodka-rdna')):
            add(p / name / 'data', runner, 'unzipped')
    for start, runner, inside in (('yotikz', 'yotikz', ('data',)), ('clancy', 'clancy', ('data',)), ('larpmorebetter', 'larp-more-better', ('data',)),
                                  ('palmline', 'palmline', ('data',)), ('tequila', 'tequila', ('runner', 'data'))):
        for p in _called(start, parents, inside):
            add(p, runner, 'unzipped')
    seen, uniq = set(), []
    for p, runner, how in out:
        if '\x00' in p:
            continue
        try:
            key = os.path.normcase(os.path.abspath(p))
        except ValueError:
            continue
        if key not in seen:
            seen.add(key)
            uniq.append((p, runner, how))
    return uniq


def zip_only(root, env=None):
    """Whether a data folder is VIctory's (and the copies that use VIctory's folders) or Leonida's (Mandy): those take a
    save only through their own Import (VIctory's F1 menu, Leonida's Restore), and a pending import would wipe a save
    written in place (SPEC 1.12), so Astra XO never writes into them. Known by the folders those programs use, and by a
    data folder inside a folder named victory, VIctoryBogdy or Leonida\\d3d12."""
    env = os.environ if env is None else env
    get = lambda k: (env.get(k) or '').strip()          # noqa: E731
    try:
        p = os.path.normcase(os.path.abspath(str(root)))
        mine = []
        for k in ('VICTORY_DATA_DIR', 'LEONIDA_DATA_DIR'):
            if get(k):
                mine.append(get(k))
        if get('VICTORY_HOME'):
            mine.append(str(Path(get('VICTORY_HOME')) / 'data'))
        if get('LOCALAPPDATA'):
            base = Path(get('LOCALAPPDATA'))
            mine += [str(base / 'victory' / 'data'), str(base / 'VIctoryBogdy' / 'data'), str(base / 'Leonida' / 'd3d12' / 'data')]
        if any(p == os.path.normcase(os.path.abspath(m)) for m in mine):
            return True
        parts = [x.lower() for x in Path(p).parts]
    except (ValueError, TypeError):
        return False
    return len(parts) >= 2 and parts[-1] == 'data' and (parts[-2] in ('victory', 'victorybogdy')
                                                       or (parts[-2] == 'd3d12' and len(parts) >= 3 and parts[-3] == 'leonida'))


def found(env=None, system=None):
    """The game folders among the candidates (VODKA's first, then the other PC copies' and VehicleForge's): [{'path',
    'runners', 'how'}], each once."""
    out, seen = [], {}
    for p, runner, how in candidates(env, system) + more_candidates(env, system):
        root = S.data_root(p)
        if root is None:
            continue
        key = os.path.normcase(os.path.abspath(str(root)))
        if key in seen:
            if runner not in seen[key]['runners']:
                seen[key]['runners'].append(runner)
            continue
        seen[key] = {'path': str(root), 'runners': [runner], 'how': how}
        out.append(seen[key])
    return out


def running(names=GAME_EXES, system=None):
    """(state, seen): state True while a PC copy's game program runs on this computer, False when none does, None when
    that can't be told (then nothing is written); seen the names found. Reads the list of programs only."""
    system = system or system_name()
    try:
        import psutil
        listed = set()
        for p in psutil.process_iter(['name']):
            n = (p.info.get('name') or '').lower()
            if n:
                listed.add(n)
        if listed:
            hit = sorted(listed & set(names))
            return bool(hit), hit
    except Exception:                                  # psutil missing or refused: the system's own list below
        pass
    try:
        if system == 'windows':
            r = subprocess.run(['tasklist', '/FO', 'CSV', '/NH'], capture_output=True, timeout=15, creationflags=NOWIN)
            if r.returncode != 0:
                return None, []
            listed = {line.split('","', 1)[0].strip('"').lower() for line in r.stdout.decode('utf-8', 'replace').splitlines() if line}
            if not listed:
                return None, []
            hit = sorted(listed & set(names))
            return bool(hit), hit
        if system == 'linux':
            hit = set()
            pids = [d for d in os.listdir('/proc') if d.isdigit()]
            if not pids:
                return None, []
            for d in pids:
                try:
                    with open('/proc/%s/cmdline' % d, 'rb') as fh:
                        args = fh.read(4096).split(b'\0')[:3]
                except OSError:
                    continue
                for a in args:                       # under Wine/Proton the exe is an argument, as a Windows or Linux path
                    base = a.decode('utf-8', 'replace').replace('\\', '/').rsplit('/', 1)[-1].lower()
                    if base in names:
                        hit.add(base)
            return bool(hit), sorted(hit)
    except (OSError, subprocess.SubprocessError, ValueError):
        return None, []
    return None, []


def running_state():
    """running()'s state alone, for pcsave.write_slot."""
    return running()[0]


def in_package():
    """True when this engine runs with a Windows app-package identity (Microsoft Store, MSIX): such a program's writes
    into AppData may go to its own private copy, which the game never sees."""
    if os.name != 'nt':
        return False
    try:
        n = ctypes.c_uint32(0)
        rc = ctypes.windll.kernel32.GetCurrentPackageFullName(ctypes.byref(n), None)
        return rc != 15700                           # APPMODEL_ERROR_NO_PACKAGE: a plain program
    except (AttributeError, OSError):
        return False


def under_appdata(path, env=None):
    """Whether path is inside %APPDATA% or %LOCALAPPDATA% (where an app package's writes are redirected)."""
    env = os.environ if env is None else env
    p = os.path.normcase(os.path.abspath(str(path)))
    for k in ('APPDATA', 'LOCALAPPDATA'):
        base = (env.get(k) or '').strip()
        if base and (p + os.sep).startswith(os.path.normcase(os.path.abspath(base)).rstrip(os.sep) + os.sep):
            return True
    return False
