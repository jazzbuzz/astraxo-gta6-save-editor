# Ported from Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3; see LICENSE.
# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these lines and every other credit in this file.
#
# The way the saves open in the editor and come back follows engine/xbox_cloud/controller.py (from Save Garage's
# xbox_cloud by LotteWS, GPL-3.0); an edited save is dated now as Save Garage's engine/platforms.py newest() does (at
# commit d0eb3fda972e5bd9cd8600da6db3a061d503a198). The folders and the writing are pcsave.py's and pcplaces.py's.
"""PC copy (Trial): the saves of a PC copy of GTA VI (VODKA and the like) in the normal editor.

state.pcCopy (status) and POST /api/pccopy (dispatch); the contract with the page: Desktop\\Astra XO\\pc-copy-mode\\CONTRACT.md.
The saves open in their own session, as the Xbox saves do (the PS5's waits in LOCAL_PREVIOUS); app.xbox_open() is true
for them too, so every edit writes the game file to session\\edited\\<inner> and nothing goes to the PS5. Save writes each
changed slot back into the game's folder as a new version (pcsave.write_slot: the game closed, every save copied first,
read back after), dated now; an unchanged save is never written.

The review of 2026-12-24 (one pass, 8 findings) is in: leave waits for a running task (busy); the state is made outside
app.LOCK and the strict read of each save is kept until its files change (pcsave.list_folder); nothing is logged while
STATE_LOCK is held; every slot written is recorded at once, also when a later one is refused; the error's info reaches
the page; VIctory's and Leonida's folders are never written in place (pc_zip_only); a failed open puts the PS5's
session back.

PS5 <-> PC (2026-12-27, Trial; pcps5.py): ps5source {from: 'editor'} or {path} reads the PS5 saves (the PS5 download open in
the editor with its prepared edits, or a decrypted PS5 save the user chose); ps5plan {token, folder, slots} says what each
slot of that game folder holds now (state.pcCopy.plan); ps5put {token, confirmed} writes them with write_slot, read back
and decoded, recorded as a Save is (Put back works on them); ps5files {source: 'open' | 'saves', provider, slots, dest,
template: 'editor' | 'none' | path} makes the PS5 files in a new folder in dest (state.pcCopy.lastFiles); ps5forget.

place {path} (2026-12-27) only looks: what a path chosen under "Open a save file" is among a PC game's saves (place_of); 'game': the game's own data folder.

pcfiles {source: 'open' | 'ps5', token, slots, dest} (2026-12-28, Trial): the saves as the PC game keeps them, in a new folder in dest, any folder the user
chose, for a backup or to put into the game by hand (pcsave.write_folder; state.pcCopy.lastPcFiles). The game may be open: nothing of it is touched."""
import hashlib
import json
import math
import os
import re
import secrets
import shutil
import threading
import time
from datetime import datetime, timezone
from pathlib import Path

import pcplaces as P
import pcps5 as Q
import pcsave as S

TTL = 3.0                                     # state.pcCopy is asked for on every poll: the folder is looked at again after this
STATE_LOCK = threading.RLock()                # only around MEM's cache: never held while app.LOCK is taken (no app.log in it)
MEM = {'session': None, 'cache': None, 'cacheAt': 0.0, 'ps5': None, 'plan': None, 'swapplan': None}
# ps5: the PS5 saves read to go into the PC game {'token', 'from', 'label', 'got'}; plan: what Put into the PC game will write
# {'token', 'root', 'rows': [{'slot', 'rel', 'expect', 'replaces'}]} (2026-12-27, PS5 <-> PC)
# session: {'token', 'root', 'rel', 'game', 'bases': {slot: {'number', 'sha', 'asav', 'title'}}}
HOME = str(Path.home())


def short(p):
    """A text for the log and the page's details with the user's home folder as ~, wherever it stands in it (users copy the
    log to ask for help, and it holds the Windows account name)."""
    s = str(p)
    return re.sub(re.escape(HOME), lambda m: '~', s, flags=re.I) if HOME else s


def _dir(app):
    return app.DATA / 'pc-copy'


def backups_dir(app):
    return _dir(app) / 'backups'


def _read_json(p):
    try:
        v = json.loads(Path(p).read_text('utf-8'))
        return v if isinstance(v, dict) else None
    except (OSError, ValueError):
        return None


def _write_json(p, obj):
    p = Path(p)
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix('.tmp')
    tmp.write_text(json.dumps(obj), 'utf-8')
    os.replace(tmp, p)


def _forget_cache():
    with STATE_LOCK:
        MEM['cache'], MEM['cacheAt'] = None, 0.0
        MEM['found'], MEM['foundAt'] = None, 0.0


AUTO = ('vodka', 'vehicleforge')              # the PC copies whose folder the page takes by itself (the owner's); others are chosen
FOUND_TTL = 60.0                              # the folders are looked for again after this, on Look again, or when the page opens


def _found():
    """pcplaces.found() with each folder's last save time, kept FOUND_TTL seconds: the 3-second poll never walks the
    drives or reads every container again."""
    with STATE_LOCK:
        got, at = MEM.get('found'), MEM.get('foundAt') or 0.0
    if got is not None and time.monotonic() - at < FOUND_TTL:
        return [dict(f) for f in got]
    fs = []
    for f in P.found():
        root = S.data_root(f['path'])
        fs.append(dict(f, lastSaved=int(P.last_saved(root)) if root is not None else 0))
    with STATE_LOCK:
        MEM['found'], MEM['foundAt'] = fs, time.monotonic()
    return [dict(f) for f in fs]


def supported(app):
    return os.name == 'nt' and getattr(app, 'xboxsave', None) is not None


def name_of(slot):
    """The file name a slot opens as in the editor: memory.dat for the Autosave (the page calls it the Autosave), else
    SARCnnnn."""
    return 'memory.dat' if slot == S.AUTOSAVE else slot


def slot_of(inner):
    return S.AUTOSAVE if inner == 'memory.dat' else inner


# ---------------------------------------------------------------- the folder
def folders(app):
    """The game folders found on this PC, and the folder the player picked (a game folder or a copy), each once. A
    picked folder that is not there any more stays, marked missing: never a silent change to another folder."""
    out = [dict(f, game=True) for f in _found()]
    picked = _read_json(_dir(app) / 'folder.json')
    if picked and isinstance(picked.get('path'), str):
        try:
            key = os.path.normcase(os.path.abspath(picked['path']))
        except ValueError:
            key = None
        same = next((f for f in out if key and os.path.normcase(os.path.abspath(f['path'])) == key), None)
        if same:
            same['how'] = 'picked'
        elif S.data_root(picked['path']) is not None:
            out.insert(0, {'path': picked['path'], 'runners': [], 'how': 'picked', 'game': True})
        elif S.copy_root(picked['path']) is not None:
            out.insert(0, {'path': picked['path'], 'runners': [], 'how': 'picked', 'game': False})
        else:
            out.insert(0, {'path': picked['path'], 'runners': [], 'how': 'picked', 'game': False, 'missing': True})
    return out


def chosen(app, fs=None):
    """(folder row, the folder the saves are read from: a game folder's root, or a copy's folder of containers; None
    when the picked one is gone)."""
    fs = folders(app) if fs is None else fs
    auto = sorted((x for x in fs if x.get('game') and not x.get('missing') and set(x.get('runners') or []) & set(AUTO)),
                  key=lambda x: -(x.get('lastSaved') or 0))     # 2026-12-27: by itself only VODKA's or VehicleForge's, saved in last first
    f = next((x for x in fs if x['how'] == 'picked'), None) or (auto[0] if auto else None)
    if f is None or f.get('missing'):
        return f, None
    if f['game']:
        return f, S.data_root(f['path'])
    return f, S.copy_root(f['path'])


def _rows(f, where):
    if f is None or where is None:
        return {'saves': [], 'other': 0, 'legacy': [], 'damaged': []}
    if f['game']:
        return S.list_saves(where)
    got = S.list_folder(where)
    got['saves'] = [dict(r, provider='') for r in got['saves']]
    return got


def place_of(path):
    """What a folder or file the player chose is among the saves of a PC game: {'folder': what `choose` takes, 'slot': the
    story save it points at, or ''} for one inside a game's save folders or a copy of them; {'folder': '', 'slot': '',
    'alone': True} for the files of one save without their folders (nothing can be saved back there); None for anything else.
    (2026-12-27, a player: "I tried using My Saves, Open a Save File, but it doesn't seem to recognize saves": VODKA's saves
    lie in folders of their own, and the PS5's way found no save in them.)"""
    try:
        path = Path(os.path.abspath(path))
        if not path.exists():
            return None
        folder = path.is_dir()
        here = path if folder else path.parent
        # a version folder (v12) or the save's own folder (SARC0015~<hash>): then that save is meant
        own = next((q for q in (here, here.parent) if S.folder_container(q.name)), None)
        slot = S.folder_container(own.name) if own else ''
        slot = slot if S.is_story(slot) else ''
        root = S.data_root(here)
        if root is not None and (folder or here.is_relative_to(root / S.TITLE_ID)):
            return {'folder': str(root), 'slot': slot}
        # a copy: never further up, and a file only inside a save's own folder. Other things may lie beside a copy
        q = own.parent if own else here if folder else None
        if q is not None and S.copy_root(q) is not None:
            return {'folder': str(q), 'slot': slot}
        blob = path if path.is_file() else here / '0'
        if blob.is_file():
            with open(blob, 'rb') as fh:
                if fh.read(8) == b'ASAV' + (2).to_bytes(4, 'little'):          # the Xbox form, as every PC copy keeps it
                    return {'folder': '', 'slot': '', 'alone': True}
    except (OSError, ValueError, TypeError):
        pass
    return None


def writable(f, where):
    """(bool, why): whether Save may write into this folder now (the game being open is told apart)."""
    if f is None or where is None:
        return False, 'pc_no_folder'
    if not f['game']:
        return False, 'pc_copy_only'
    if P.zip_only(where):
        return False, 'pc_zip_only'           # VIctory and Leonida take saves through their own Import (SPEC 1.12)
    if P.in_package() and P.under_appdata(where):
        return False, 'pc_packaged'
    return True, None


def status(app):
    """state.pcCopy (CONTRACT.md). Looked at again at most every TTL seconds, at once after an action. Called outside
    app.LOCK (app.public_state), and it never takes app.LOCK while STATE_LOCK is held."""
    with STATE_LOCK:
        cached = dict(MEM['cache']) if MEM['cache'] is not None and time.monotonic() - MEM['cacheAt'] < TTL else None
    if cached is None:
        note = None
        cached = {'supported': supported(app), 'trial': True}
        if cached['supported']:
            try:
                fs = folders(app)
                f, where = chosen(app, fs)
                rows = _rows(f, where)
                ok, why = writable(f, where)
                cached.update(folders=fs, chosen=f['path'] if f else None, game=bool(f and f['game'] and where is not None),
                              saves=rows['saves'], other=rows['other'], legacy=rows['legacy'], damaged=rows['damaged'],
                              running=P.running()[0], writable=ok, why=why, targets=targets(fs))
            except Exception as e:              # never let the poll fail: the page shows the folder as not found
                note = '%s: %s' % (type(e).__name__, short(e))
                cached.update(folders=[], chosen=None, game=False, saves=[], other=0, legacy=[], damaged=[],
                              running=None, writable=False, why='pc_no_folder', targets=[])
        with STATE_LOCK:
            MEM['cache'], MEM['cacheAt'] = dict(cached), time.monotonic()
        if note:
            app.log('pc copy: the folder could not be read: %s' % note)      # outside STATE_LOCK (app.log takes app.LOCK)
    out = cached
    out['keys'] = app.xbox_keys() is not None if supported(app) else False
    out['backups'] = str(backups_dir(app))
    s = MEM['session']
    if s and app.STATE.get('pcCopySession') == s['token']:
        out['open'] = {'provider': s['rel'], 'root': str(s['root']), 'slots': sorted(s['bases']),
                       'changed': sorted(slot_of(x['inner']) for x in list(app.STATE.get('slots') or []) if x.get('modified'))}
    else:
        out['open'] = None
    out['lastWrite'] = _read_json(_dir(app) / 'last-write.json')
    out['ps5Editor'] = ps5_session(app)[0] is not None
    src = MEM['ps5']
    out['ps5'] = None if src is None else {'token': src['token'], 'from': src['from'], 'label': src['label'],
                                           'saves': [{k: r[k] for k in ('slot', 'title', 'time', 'percent', 'edited')} for r in src['got']['saves']],
                                           'skipped': [{k: x[k] for k in ('slot', 'why')} for x in src['got']['skipped']]}
    plan = MEM['plan']
    out['plan'] = None if plan is None else {'token': plan['token'], 'folder': str(plan['root']), 'rows': [
        {'slot': r['slot'], 'title': r['title'], 'replaces': r['replaces']} for r in plan['rows']]}
    out['lastFiles'] = _read_json(_dir(app) / 'last-files.json')
    out['lastPcFiles'] = _read_json(_dir(app) / 'last-pcfiles.json')
    sp = MEM.get('swapplan')
    out['swapPlan'] = None if sp is None else {k: sp[k] for k in ('token', 'slot', 'title', 'mods', 'unknown', 'ps5')}
    return out


def targets(fs):
    """The game folders a PS5 save can go into, the one saved in last first (2026-12-27, the owner: "detect the folder and
    it will send it exactly to the save spot"): [{'path', 'runners', 'lastSaved', 'writable', 'why'}]."""
    out = []
    for f in fs:
        if not f.get('game') or f.get('missing'):
            continue
        root = S.data_root(f['path'])
        if root is None:
            continue
        ok, why = writable(f, root)
        last = f['lastSaved'] if 'lastSaved' in f else int(P.last_saved(root))
        out.append({'path': str(root), 'runners': list(f.get('runners') or []), 'lastSaved': last, 'writable': ok, 'why': why})
    out.sort(key=lambda r: (not r['writable'], -r['lastSaved']))
    return out


# ---------------------------------------------------------------- the editor
def is_open(app):
    s = MEM['session']
    return bool(s and app.STATE.get('pcCopySession') == s['token'])


def _back_to_ps5(app):
    """The PS5's session (kept in LOCAL_PREVIOUS) is the page's again."""
    with app.LOCK:
        app.STATE.update(app.LOCAL_PREVIOUS, localEdit=False)
        app.STATE.pop('pcCopySession', None)
        app.LOCAL_PREVIOUS.clear()
        app.CACHE.clear()


def leave(app):
    """The PC saves close in the editor; the PS5's session comes back."""
    if app.STATE.get('pcCopySession'):
        _back_to_ps5(app)
        app.log('pc copy: the PC saves are closed in the editor')
    MEM['session'] = None


def _keys(app, fetch):
    keys = app.xbox_keys()
    if keys is None and fetch:
        app.xbox_fetch_keys()
        keys = app.xbox_keys()
    if keys is None:
        raise app.Fail('xbox_keys_missing')
    return keys


def open_slots(app, rel, slots, fetch_keys):
    """Decode these slots of the chosen folder and open them in the editor, in a session of their own."""
    X = app.xboxsave
    slots = list(dict.fromkeys(str(s) for s in slots or []))
    if not slots or any(not S.is_story(s) for s in slots):
        raise app.Fail('pc_bad_slot')
    if app.STATE.get('xboxCloudSession'):
        raise app.Fail('busy')                   # the Xbox cloud's saves are open: the page leaves them first
    if app.STATE.get('pcCopySession'):
        leave(app)
    if app.STATE.get('localEdit'):
        raise app.Fail('busy')
    f, where = chosen(app)
    if f is None or where is None:
        raise app.Fail('pc_no_folder')
    keys = _keys(app, fetch_keys)
    app.stage('pc_opening')
    opened = []
    for slot in slots:
        if f['game']:
            asav, h, v = S.read_slot(where, rel, slot)
        else:
            cdir = S.container_dir(where, slot)
            if cdir is None:
                raise S.PcError('pc_no_save', slot)
            asav, h, v = S.read_current(cdir)
        try:
            jsav, _ = X.decode(asav, keys)
        except X.XboxSaveError as e:
            raise S.PcError('pc_unreadable', '%s: %s %s' % (slot, e.code, e.detail), {'why': e.code})
        app.validate_recovery(jsav)
        opened.append((slot, asav, h, v, jsav))
    first = opened[0]
    saved = lambda h: datetime.fromtimestamp(h.time, timezone.utc).isoformat()   # noqa: E731
    percent = lambda h: round(h.percent, 2) if math.isfinite(h.percent) else None  # noqa: E731
    app.open_decrypted(name_of(first[0]), first[4], first[2].title, saved_at=saved(first[2]), in_job=True)
    try:                                         # from here the PS5's session waits aside: any failure puts it back
        session = Path(app.STATE['session'])
        rows, bases = [], {}
        for slot, asav, h, v, jsav in opened:
            inner = name_of(slot)
            name = 'sdimg_sce_sdmemory' if inner == 'memory.dat' else 'sdimg_SAVEDATA' + inner
            folder = session / 'dec' / name
            folder.mkdir(parents=True, exist_ok=True)
            (folder / inner).write_bytes(jsav)
            row = app.read_slot(name, folder, standalone=True)
            row.update(subtitle=h.title, savedAt=saved(h), percent=percent(h), pcSlot=slot)
            rows.append(row)
            bases[slot] = {'number': v['number'], 'sha': hashlib.sha256(asav).hexdigest(), 'asav': asav, 'title': h.title}
        token = secrets.token_hex(8)
        MEM['session'] = {'token': token, 'root': where, 'rel': rel if f['game'] else '', 'game': f['game'], 'bases': bases}
        with app.LOCK:
            app.STATE.update(slots=rows, fileCount=len(rows), pcCopySession=token)
    except BaseException:
        MEM['session'] = None
        _back_to_ps5(app)
        raise
    _forget_cache()
    app.log('pc copy: %s open in the editor (%s)' % (', '.join(slots), short(f['path'])))
    app.stage('pc_open_ready')


def _changed(app):
    out = []
    session = Path(app.STATE['session'])
    for row in list(app.STATE.get('slots') or []):
        if not row.get('modified'):
            continue
        p = session / 'edited' / row['inner']
        if p.is_file():
            out.append((row, p.read_bytes()))
    return out


def _record(app, results):
    try:
        _write_json(_dir(app) / 'last-write.json', {'at': int(time.time()), 'results': results})
    except OSError as e:                      # the slots are written; only Put back will not find this write
        app.log('pc copy: the last write could not be recorded: %r' % (e,))


def _refresh(app, row, jsav, when):
    """The written save is the slot's save now: the editor starts from it, nothing is left to Save."""
    top = Path(row['dir'])
    tmp = top / (row['inner'] + '.tmp')
    tmp.write_bytes(jsav)
    os.replace(tmp, top / row['inner'])
    (Path(app.STATE['session']) / 'edited' / row['inner']).unlink(missing_ok=True)
    fresh = app.read_slot(top.name, top, standalone=True)
    fresh.update({k: row[k] for k in ('subtitle', 'percent', 'pcSlot') if k in row},
                 savedAt=datetime.fromtimestamp(when, timezone.utc).isoformat())
    with app.LOCK:
        app.STATE['slots'] = [fresh if x is row else x for x in app.STATE['slots']]
        app.STATE['readyToUpload'] = any(x.get('modified') for x in app.STATE['slots'])


def write(app, now=None):
    """Every changed slot of the open PC saves back into the game's folder, one after the other: packed, dated now, and
    written as a new version (pcsave.write_slot). Each slot written is recorded at once; at the first refusal the job
    stops, and the slots written before it stay written and recorded."""
    X = app.xboxsave
    s = MEM['session']
    if not is_open(app):
        raise app.Fail('pc_not_open')
    if not s['game']:
        raise app.Fail('pc_copy_only')
    ok, why = writable({'game': s['game']}, s['root'])
    if not ok:
        raise app.Fail(why)
    changed = _changed(app)
    if not changed:
        raise app.Fail('pc_no_change')
    keys = _keys(app, False)
    results = []
    for row, jsav in changed:
        slot = slot_of(row['inner'])
        base = s['bases'][slot]
        app.stage('pc_packing', progress={'slot': slot})
        X.check_jsav(jsav)
        app.validate_recovery(jsav)
        asav = X.encode(jsav, base['asav'], keys, version=X.XBOX)
        asav = S.newest(asav, jsav, keys, now)
        app.stage('pc_writing', progress={'slot': slot})
        res = S.write_slot(s['root'], s['rel'], slot, asav, backups_dir(app), P.running_state,
                           expect=(base['number'], base['sha']), now=now)
        base.update(number=res['version'], sha=res['sha256'], asav=asav)
        results.append({k: res[k] for k in ('slot', 'version', 'previous', 'folder', 'backup', 'title', 'time')})
        _record(app, results)                 # at once: a later slot's refusal never hides this one
        app.log('pc copy: %s written as v%d (before: %s), copy in %s' % (slot, res['version'], res['previous'], short(res['backup'])))
        app.stage('pc_checking', progress={'slot': slot})
        try:
            _refresh(app, row, jsav, res['time'])
        except Exception as e:                # written and recorded; the editor can't show it: open it again
            app.log('pc copy: %s is written, the editor could not take it: %r' % (slot, e))
            leave(app)
            raise app.Fail('pc_not_open', '%s is written as v%d; open it again to go on' % (slot, res['version'])) from None
    _forget_cache()
    app.stage('pc_written', progress={'slots': [r['slot'] for r in results]})


def put_back(app, slot, now=None):
    """The slot's save from before our last write goes back into the game's folder, as a new, higher version (the copy
    we kept is read strictly; the save we wrote stays as an older version)."""
    if not S.is_story(slot):
        raise app.Fail('pc_bad_slot')
    last = _read_json(_dir(app) / 'last-write.json') or {}
    r = next((x for x in last.get('results') or [] if isinstance(x, dict) and x.get('slot') == slot), None)
    f, where = chosen(app)
    if r is not None and r.get('root'):              # a PS5 save put into a folder that is not the one chosen (2026-12-27)
        game = S.data_root(r['root'])
        if game is not None and os.path.normcase(os.path.abspath(str(game))) == os.path.normcase(os.path.abspath(str(r['root']))):
            f, where = {'game': True, 'path': str(game)}, game
    if r is None or f is None or where is None:
        raise app.Fail('pc_no_backup')
    ok, why = writable(f, where)
    if not ok:
        raise app.Fail(why)
    app.stage('pc_putting_back', progress={'slot': slot})
    info, cdir, rel = {}, None, None
    try:
        info = _read_json(Path(r['backup']) / 'info.json') or {}
        rel = info.get('provider')
        if rel and os.path.normcase(str(info.get('root'))) == os.path.normcase(str(where)):
            cdir = S.container_dir(Path(r['backup']) / Path(rel), slot)
    except (S.PcError, OSError, TypeError, ValueError):
        cdir = None
    if r.get('previous') is None and r.get('sha256') and rel:     # the slot had no save before a PS5 save went in: empty again
        res = S.empty_slot(where, rel, slot, r['version'], r['sha256'], backups_dir(app), P.running_state, now=now)
        last['results'] = [x for x in last.get('results') or [] if not (isinstance(x, dict) and x.get('slot') == slot)]
        _write_json(_dir(app) / 'last-write.json', last)
        if is_open(app) and slot in MEM['session']['bases']:
            leave(app)
        _forget_cache()
        app.log('pc copy: %s is empty again, as before (its save moved into %s)' % (slot, short(res['backup'])))
        app.stage('pc_emptied', progress={'slot': slot})
        return
    if cdir is None:
        raise app.Fail('pc_no_backup')
    old, _, _ = S.read_current(cdir)
    now_asav, _, v = S.read_slot(where, rel, slot)
    if v['number'] != r['version']:
        raise app.Fail('pc_changed', 'v%d now, v%s written by us' % (v['number'], r['version']))
    res = S.write_slot(where, rel, slot, old, backups_dir(app), P.running_state,
                       expect=(v['number'], hashlib.sha256(now_asav).hexdigest()), now=now)
    last['results'] = [x for x in last.get('results') or [] if not (isinstance(x, dict) and x.get('slot') == slot)]
    _write_json(_dir(app) / 'last-write.json', last)
    if is_open(app) and slot in MEM['session']['bases']:
        leave(app)                                    # the open save is not the slot's any more: open it again
    _forget_cache()
    app.log('pc copy: %s put back as v%d' % (slot, res['version']))
    app.stage('pc_put_back', progress={'slot': slot, 'version': res['version']})


# ---------------------------------------------------------------- PS5 <-> PC (2026-12-27, Trial)
def ps5_session(app):
    """(the session folder, the slot rows) of the PS5 download open in the editor (it waits in LOCAL_PREVIOUS while the
    PC or Xbox saves are open), or (None, None)."""
    src = app.LOCAL_PREVIOUS if (app.STATE.get('pcCopySession') or app.STATE.get('xboxCloudSession')) else app.STATE
    sess = src.get('session')
    try:
        if not sess or not (Path(sess) / 'dec').is_dir():
            return None, None
    except (OSError, TypeError, ValueError):
        return None, None
    return Path(sess), list(src.get('slots') or [])


def _prepared(sess, row):
    """The game file a Prepare made for a PS5 slot (the editor's edit), or None."""
    side = sess / 'mod' / (str(row.get('file') or '') + '.dat')
    live = sess / 'mod' / Path(str(row.get('dir') or '')).name / str(row.get('inner') or '')
    for p in (side, live):
        if row.get('file') and row.get('inner') and p.is_file():
            return p.read_bytes()
    return None


def read_editor(app):
    """The PS5 saves open in the editor, with their prepared edits: pcps5.read_source of its dec folder."""
    sess, rows = ps5_session(app)
    if sess is None:
        raise app.Fail('pc_ps5_no_editor')
    got = Q.read_source(sess / 'dec')
    for s in got['saves']:
        s['edited'] = False
        row = next((r for r in rows if r.get('file') == Q.slot_dir(s['slot'])), None)
        if row and row.get('modified'):
            data = _prepared(sess, row)
            if data is not None and data[:4] == b'JSAV':
                s['jsav'], s['edited'] = data, True
    return got


def read_xbox(app):
    """2026-12-27 (the owner: "when people edit and finish, then they have an option to save it, so it will convert to PC"): the
    Xbox saves open in the editor, with their prepared edits. An Xbox and the PC game keep a save in the same form (ASAV
    version 2), so pcps5.to_pc hands an unedited one over byte for byte. The Xbox download is only read."""
    ctrl = app.xbox_controller() if app.STATE.get('xboxCloudSession') else None
    if ctrl is None or not ctrl.batch:
        raise app.Fail('pc_ps5_no_editor')
    from xbox_cloud.common import safe_file
    X, sess, saves = app.xboxsave, Path(app.STATE['session']), []
    of = {s['container']: s for s in ctrl.saves}
    for row in list(app.STATE.get('slots') or []):
        s = of.get(row.get('xboxContainer'))
        if s is None:
            continue
        raw = safe_file(ctrl.batch, s['original']).read_bytes()
        h = X.parse_header(raw)
        X.check_story_header(h, len(raw))
        p = sess / 'edited' / row['inner']
        jsav = p.read_bytes() if row.get('modified') and p.is_file() else None
        saves.append(dict(Q._row(h.slot, raw, h, raw, jsav, [], ''), edited=jsav is not None))
    if not saves:
        raise app.Fail('pc_ps5_none')
    return {'saves': saves, 'skipped': []}


def ps5_source(app, body):
    """Read the saves to put into the PC game: the PS5's or (from: 'xbox') the Xbox's open in the editor, or a PS5 save from a
    folder, zip or file the user chose."""
    app.stage('pc_reading_ps5')
    if body.get('from') == 'xbox':
        got, how = read_xbox(app), 'xbox'
        label = str(((app.xbox_status() or {}).get('identity') or {}).get('gamertag') or '')[:80]
    elif body.get('from') == 'editor':
        got, how, label = read_editor(app), 'editor', ''
        user = (app.LOCAL_PREVIOUS if (app.STATE.get('pcCopySession') or app.STATE.get('xboxCloudSession')) else app.STATE).get('user') or {}
        label = str(user.get('name') or '')[:80] if isinstance(user, dict) else ''
    else:
        path = str(body.get('path') or '').strip().strip('"')
        if not path or not os.path.isabs(path):
            raise app.Fail('pc_ps5_none')
        got, how, label = Q.read_source(path), 'file', Path(path).name[:80]
    for s in got['saves']:
        s.setdefault('edited', None)                  # a file's: told when it is put in (its decrypted copy may be an edit)
    MEM['ps5'], MEM['plan'] = {'token': secrets.token_hex(8), 'from': how, 'label': label, 'got': got}, None
    app.log('pc copy: %d PS5 save(s) read to go into the PC game (%s)' % (len(got['saves']), how))


def _target(app, folder):
    """The game folder a PS5 save goes into: one of the folders found or picked, a game folder, writable now."""
    fs = folders(app)
    want = os.path.normcase(os.path.abspath(str(folder or '')))
    f = next((x for x in fs if x.get('game') and not x.get('missing') and S.data_root(x['path']) is not None
              and os.path.normcase(os.path.abspath(str(S.data_root(x['path'])))) == want), None)
    if f is None:
        raise app.Fail('pc_no_folder')
    root = S.data_root(f['path'])
    ok, why = writable(f, root)
    if not ok:
        raise app.Fail(why)
    return root


def ps5_plan(app, body):
    """What Put into the PC game will do, slot by slot, for the page to ask first: a slot that has a save names it (it
    stays as the older version, and in the copy made first)."""
    src = MEM['ps5']
    if src is None or body.get('token') != src['token']:
        raise app.Fail('pc_ps5_none')
    want = [str(x) for x in body.get('slots') or []]
    saves = [s for s in src['got']['saves'] if s['slot'] in want]
    if not saves:
        raise app.Fail('pc_bad_slot')
    root = _target(app, body.get('folder'))
    rows = []
    for s in saves:
        rel = S.default_provider(root, s['slot'])
        if rel is None:
            raise app.Fail('pc_ps5_no_place')
        prov = S.provider_at(root, rel)
        cdir = S.container_dir(prov, s['slot'])
        expect = replaces = None
        if cdir is not None and S.current(cdir) is not None:
            asav, h, v = S.read_current(cdir)            # strict: a slot that does not read is never written over
            expect = (v['number'], hashlib.sha256(asav).hexdigest())
            replaces = {'title': h.title, 'time': h.time, 'version': v['number']}
        else:
            S.blobs_for_new(prov)                        # pc_blobs_unknown now, before the question (write_slot asks again)
        rows.append({'slot': s['slot'], 'title': s['title'], 'rel': rel, 'expect': expect, 'replaces': replaces})
    MEM['plan'] = {'token': secrets.token_hex(8), 'src': src['token'], 'root': root, 'rows': rows}


def ps5_put(app, token, fetch_keys=False, now=None):
    """Put into the PC game: each planned PS5 save into its slot of the game's folder, as a new version (pcsave.write_slot:
    the game closed, all saves copied first, read back after), then read once more and decoded: the very game data.
    Recorded as a Save is (last-write.json), so Put back brings the slot's save before it back."""
    plan, src = MEM['plan'], MEM['ps5']
    if plan is None or src is None or token != plan['token'] or plan['src'] != src['token']:
        raise app.Fail('pc_ps5_no_plan')
    keys = _keys(app, fetch_keys)
    ok, why = writable({'game': True}, plan['root'])
    if not ok:
        raise app.Fail(why)
    by = {s['slot']: s for s in src['got']['saves']}
    results, started = [], plan['token']
    for r in plan['rows']:
        slot = r['slot']
        app.stage('pc_packing', progress={'slot': slot})
        asav, jsav, edited = Q.to_pc(by[slot], keys, now)
        app.validate_recovery(jsav)
        app.stage('pc_writing', progress={'slot': slot})
        res = S.write_slot(plan['root'], r['rel'], slot, asav, backups_dir(app), P.running_state, expect=r['expect'], now=now)
        results.append(dict({k: res[k] for k in ('slot', 'version', 'previous', 'folder', 'backup', 'title', 'time', 'sha256')},
                            root=str(plan['root']), fromPs5=True, edited=edited, job=started))
        _record(app, results)                         # at once: a written save is always recorded (Put back finds it)
        app.stage('pc_checking', progress={'slot': slot})
        back, bh, bv = S.read_slot(plan['root'], r['rel'], slot)
        if back != asav or app.xboxsave.decode(back, keys)[0] != jsav or bv['number'] != res['version']:
            raise S.PcError('pc_verify_failed', '%s v%d does not decode to the PS5 save' % (slot, res['version']), {'path': str(plan['root'])})
        app.log('pc copy: the PS5 save %s put into the PC game as v%d (before: %s), copy in %s'
                % (slot, res['version'], res['previous'], short(res['backup'])))
    MEM['plan'] = None
    s = MEM['session']
    if is_open(app) and os.path.normcase(str(s['root'])) == os.path.normcase(str(plan['root'])) and set(s['bases']) & {r['slot'] for r in results}:
        leave(app)                                    # the PC save open in the editor is not the slot's any more
    _forget_cache()
    app.stage('pc_written', progress={'slots': [r['slot'] for r in results]})


HOW_TO = """This is your GTA VI save for the PC game, made with Astra XO (GTA VI Save Editor).

To play it:
1. Close the game.
2. Copy the folder 7952987A from here into the data folder of your PC game.
   If Windows asks, let it put both folders together. (Make a copy of the game's folder first.)
   With Vodka the data folder is: %%APPDATA%%\\app.skuza.vodka\\data
3. Start the game and load: %s

It is a backup too: in Astra XO, My saves, Open a PC save opens this folder again.
"""


def slot_words(slot):
    """A slot as the game's Load menu calls it, for the text beside the save."""
    return 'Autosave' if slot == S.AUTOSAVE else 'Manual save %d' % (int(slot[4:]) + 1)


def pc_files(app, body, now=None):
    """2026-12-28 Save to PC into any folder: the PS5 or Xbox saves read for the PC game (source 'ps5', {token, slots}), or the PC saves open in the editor with their
    edits (source 'open'), packed as Put into the PC game and Save pack them, in a new folder in the folder the user chose; each read back and decoded: the very game data."""
    X = app.xboxsave
    dest = str(body.get('dest') or '').strip().strip('"')
    if not dest or not os.path.isabs(dest) or not S.plain_dir(dest):
        raise app.Fail('pc_folder_failed', 'no such folder')
    keys, made = _keys(app, body.get('fetchKeys') is True), []                      # made: (slot, as the PC game keeps it, the game data, edited)
    app.stage('pc_packing')
    if body.get('source') == 'open':
        s = MEM['session']
        if not is_open(app):
            raise app.Fail('pc_not_open')
        edits = {slot_of(row['inner']): data for row, data in _changed(app)}
        for slot, base in sorted(s['bases'].items()):
            jsav = edits.get(slot)
            if jsav is None:
                made.append((slot, base['asav'], X.decode(base['asav'], keys)[0], False))
                continue
            X.check_jsav(jsav)
            made.append((slot, S.newest(X.encode(jsav, base['asav'], keys, version=X.XBOX), jsav, keys, now), jsav, True))
    else:
        src = MEM['ps5']
        if src is None or body.get('token') != src['token']:
            raise app.Fail('pc_ps5_none')
        want = [str(x) for x in body.get('slots') or []]
        for one in src['got']['saves']:
            if one['slot'] in want:
                made.append((one['slot'], *Q.to_pc(one, keys, now)))
    if not made:
        raise app.Fail('pc_bad_slot')
    for _, _, jsav, _ in made:
        app.validate_recovery(jsav)
    when = now or time.time()
    app.stage('pc_writing')
    out = S.write_folder(dest, 'GTA VI PC save %s' % time.strftime('%Y-%m-%d %H-%M-%S', time.localtime(when)), [(slot, asav) for slot, asav, _, _ in made], int(when),
                         ('HOW TO USE.txt', (HOW_TO % ', '.join(slot_words(slot) for slot, _, _, _ in made)).replace('\n', '\r\n')))
    app.stage('pc_checking')
    for slot, asav, jsav, _ in made:
        back = S.read_current(S.container_dir(Path(out['containers']), slot))[0]
        if back != asav or X.decode(back, keys)[0] != jsav:
            shutil.rmtree(out['folder'], ignore_errors=True)                       # (made here, a moment ago)
            raise S.PcError('pc_verify_failed', '%s does not decode to the save' % slot, {'path': dest})
    out.update(at=int(when), slots=[{'slot': slot, 'title': X.parse_header(asav).title, 'edited': edited} for slot, asav, _, edited in made])
    try:
        _write_json(_dir(app) / 'last-pcfiles.json', out)
    except OSError as e:
        app.log('pc copy: the folder is made; where it is could not be noted: %r' % (e,))
    app.log('pc copy: %d save(s) for the PC game in a folder of the user: %s' % (len(made), short(out['folder'])))
    app.stage('pc_written', progress={'slots': [m[0] for m in made]})


def _template(app, which):
    """The user's own PS5 save, for its account files: the PS5 download open in the editor, a folder or zip, or None."""
    if which in (None, '', 'none'):
        return None
    if which == 'editor':
        sess, _ = ps5_session(app)
        if sess is None:
            raise app.Fail('pc_ps5_no_editor')
        return Q.read_source(sess / 'dec')
    if not os.path.isabs(str(which)):
        raise app.Fail('pc_ps5_none')
    return Q.read_source(str(which))


def ps5_files(app, body, now=None):
    """For a PS5, as files: the PC saves open in the editor (their edits too: source 'open') or ticked in the folder (source
    'saves', {provider, slots}) as PS5 game files, into a new folder in the folder the user chose (pcps5.write_files)."""
    X = app.xboxsave
    dest = str(body.get('dest') or '').strip()
    if not dest or not os.path.isabs(dest) or not S.plain_dir(dest):
        raise app.Fail('pc_files_failed', 'choose a folder')
    keys = _keys(app, body.get('fetchKeys') is True)
    app.stage('pc_reading_saves')
    picked = []
    if body.get('source') == 'open':
        s = MEM['session']
        if not is_open(app):
            raise app.Fail('pc_not_open')
        edits = {slot_of(row['inner']): data for row, data in _changed(app)}
        for slot in sorted(s['bases']):
            base = s['bases'][slot]
            jsav = edits.get(slot)
            picked.append((slot, base['asav'], jsav if jsav is not None else X.decode(base['asav'], keys)[0], jsav is not None))
    else:
        f, where = chosen(app)
        if f is None or where is None:
            raise app.Fail('pc_no_folder')
        slots = list(dict.fromkeys(str(x) for x in body.get('slots') or []))
        if not slots or any(not S.is_story(x) for x in slots):
            raise app.Fail('pc_bad_slot')
        for slot in slots:
            if f['game']:
                asav, h, v = S.read_slot(where, str(body.get('provider') or ''), slot)
            else:
                cdir = S.container_dir(where, slot)
                if cdir is None:
                    raise S.PcError('pc_no_save', slot)
                asav, h, v = S.read_current(cdir)
            picked.append((slot, asav, X.decode(asav, keys)[0], False))
    if body.get('slot'):                              # Send to PS5 from the edit page: the save shown there only
        picked = [x for x in picked if x[0] == str(body['slot'])]
        if not picked:
            raise app.Fail('pc_bad_slot')
    template = _template(app, body.get('template'))
    items = []
    for slot, asav, jsav, edited in picked:
        app.stage('pc_making_files', progress={'slot': slot})
        app.validate_recovery(jsav)
        ps5, _ = Q.to_ps5(asav, jsav, keys, edited, now)
        items.append({'slot': slot, 'ps5': ps5, 'jsav': jsav, 'title': X.parse_header(ps5).title})
    out = Q.write_files(items, dest, keys, template=template, now=now)
    out['at'] = int(time.time())
    try:
        _write_json(_dir(app) / 'last-files.json', out)
    except OSError as e:
        app.log('pc copy: the files are made; where they are could not be noted: %r' % (e,))
    app.log('pc copy: %d save(s) for a PS5 as files in %s' % (len(items), short(out['folder'])))
    app.stage('pc_files_ready', progress={'folder': out['folder']})


# ---------------------------------------------------------------- Send to PS5 from a PC save (2026-12-27, Trial)
TO_PS5_KEPT = 10                              # the folders made for Save Swap in DATA\pc-copy\to-ps5 (Save Swap keeps its own copy)


def mod_cars(jsav):
    """The cars of a save whose model is not one of the game's (a car a PC mod added: it exists only on the PC), by name or
    model; None when the save's cars can't be read (then nothing is said)."""
    try:
        import neon_vehicles
        rows = neon_vehicles.vehicles(jsav)['rows']
    except Exception:                                 # noqa: BLE001 - another layout: can't be told
        return None
    return sorted({str(r.get('name') or r.get('model')) for r in rows if r.get('model') and not r.get('id')})


def _open_jsav(app, slot, keys):
    s = MEM['session']
    edits = {slot_of(row['inner']): data for row, data in _changed(app)}
    if slot in edits:
        return edits[slot]
    return app.xboxsave.decode(s['bases'][slot]['asav'], keys)[0]


def ps5_swap_plan(app, body):
    """What Send to PS5 of an open PC save will do, for the page to ask first: the save, the cars that exist only on the
    PC (a mod's), and whether a PS5 download is on this PC (else the page offers the files)."""
    if not is_open(app):
        raise app.Fail('pc_not_open')
    slot = str(body.get('slot') or '')
    if slot not in MEM['session']['bases']:
        raise app.Fail('pc_bad_slot')
    keys = _keys(app, body.get('fetchKeys') is True)
    mods = mod_cars(_open_jsav(app, slot, keys))
    MEM['swapplan'] = {'token': secrets.token_hex(8), 'slot': slot, 'title': MEM['session']['bases'][slot]['title'],
                       'mods': mods or [], 'unknown': mods is None, 'ps5': ps5_session(app)[0] is not None}


def ps5_swap(app, token, fetch_keys=False, now=None):
    """Send to PS5 from an open PC save: its PS5 form in the program's own place (DATA\\pc-copy\\to-ps5), the PC saves
    given back (the PS5 download comes back), that form added to Save Swap; lastFiles.swapId is the Save Swap source to
    pick, so only the PS5 save to replace and the existing Send to PS5 are left."""
    plan = MEM.get('swapplan')
    if plan is None or token != plan['token'] or not is_open(app):
        raise app.Fail('pc_ps5_no_plan')
    dest = _dir(app) / 'to-ps5'
    dest.mkdir(parents=True, exist_ok=True)
    ps5_files(app, {'source': 'open', 'slot': plan['slot'], 'dest': str(dest), 'fetchKeys': fetch_keys,
                    'template': 'editor' if ps5_session(app)[0] is not None else 'none'}, now=now)
    lf = _read_json(_dir(app) / 'last-files.json') or {}
    leave(app)                                        # the PC saves go back; the PS5 download is the editor's again
    MEM['swapplan'] = None
    app.job_swap_folder(lf['decrypted'])
    lib = Path(app.SWAP_LIB)
    tops = [d for d in lib.glob('*') if d.is_dir() and not d.name.startswith('.') and (_read_json(d / 'source.json') or {}).get('path') == str(Path(lf['decrypted']))]
    want = Q.game_name(plan['slot'])
    sid = next((s['id'] for s in app.swap_sources() if any(str(s.get('path') or '').startswith(str(top)) for top in tops)
                and Path(str(s.get('path') or '')).name == want), None)
    lf.update(swapId=sid, swapSlot=plan['slot'])
    _write_json(_dir(app) / 'last-files.json', lf)
    made = sorted((d for d in dest.iterdir() if d.is_dir() and d.name.startswith('GTA VI for PS5 ')), key=lambda d: d.stat().st_mtime, reverse=True)
    for old in made[TO_PS5_KEPT:]:
        shutil.rmtree(old, ignore_errors=True)        # only our own folders here; Save Swap has its own copy
    app.log('pc copy: %s made for a PS5 and added to Save Swap' % plan['slot'])
    app.stage('pc_swap_ready', progress={'slot': plan['slot']})


# ---------------------------------------------------------------- the route
def _fail(app, e):
    """A pcsave or xboxsave refusal as the app's Fail, with its why and its info (paths as ~), for the page."""
    f = app.Fail(e.code, short(e.detail))
    info = {k: (short(v) if isinstance(v, str) else v) for k, v in (getattr(e, 'info', None) or {}).items()}
    if info.get('why'):
        f.why = info['why']
    if info:
        f.info = info
    return f


def dispatch(app, body):
    body = body if isinstance(body, dict) else {}
    action = str(body.get('action') or '')
    if not supported(app):
        raise app.Fail('xbox_windows_required')
    if action == 'scan':
        _forget_cache()
        return status(app)
    if action == 'place':                             # reads names and at most 8 bytes; chooses nothing yet
        path = app._clean_path(str(body.get('path') or ''))
        got = (place_of(path) if path else None) or {'folder': '', 'slot': ''}
        return dict(got, game=bool(got['folder']) and S.data_root(got['folder']) is not None)
    if action == 'choose':
        folder = str(body.get('folder') or '').strip()
        game = S.data_root(folder) if folder else None
        root = game or (S.copy_root(folder) if folder else None)
        if root is None:
            raise app.Fail('pc_no_folder')
        _write_json(_dir(app) / 'folder.json', {'path': str(game) if game else folder, 'game': game is not None})
        _forget_cache()
        return status(app)
    if action == 'forget':
        try:
            (_dir(app) / 'folder.json').unlink()
        except FileNotFoundError:
            pass
        _forget_cache()
        return status(app)
    if action == 'leave':
        if app.JOB['status'] == 'running':
            raise app.Fail('busy')                    # a task on these saves (a Prepare, Restore) ends in their session
        leave(app)
        _forget_cache()
        return status(app)
    if action == 'ps5forget':
        MEM['ps5'] = MEM['plan'] = None
        return status(app)
    if action == 'ps5swapplan':
        if app.JOB['status'] == 'running':
            raise app.Fail('busy')
        try:
            ps5_swap_plan(app, body)
        except app.xboxsave.XboxSaveError as e:
            raise _fail(app, e) from None
        return status(app)
    if action == 'ps5plan':
        if app.JOB['status'] == 'running':
            raise app.Fail('busy')
        try:
            ps5_plan(app, body)
        except app.xboxsave.XboxSaveError as e:
            raise _fail(app, e) from None
        _forget_cache()
        return status(app)
    if action == 'folder':
        which = body.get('which')
        if which in ('files', 'pcfiles'):
            last = _read_json(_dir(app) / ('last-%s.json' % which)) or {}
            p = Path(str(last.get('folder') or ''))
            if not last.get('folder') or not S.plain_dir(p):
                raise app.Fail('pc_files_gone')
            os.startfile(str(p))
            return {'opened': True}
        if which == 'backups':
            p = backups_dir(app)
            p.mkdir(parents=True, exist_ok=True)
        elif which == 'saves':
            f, where = chosen(app)
            if where is None:
                raise app.Fail('pc_no_folder')
            p = Path(where)
        else:
            raise app.Fail('bad_request')
        os.startfile(str(p))
        return {'opened': True}
    jobs = {'open': lambda: open_slots(app, str(body.get('provider') or ''), body.get('slots') or [], body.get('fetchKeys') is True),
            'write': lambda: write(app),
            'putback': lambda: put_back(app, str(body.get('slot') or '')),
            'ps5source': lambda: ps5_source(app, body),
            'ps5put': lambda: ps5_put(app, str(body.get('token') or ''), body.get('fetchKeys') is True),
            'ps5files': lambda: ps5_files(app, body),
            'pcfiles': lambda: pc_files(app, body),
            'ps5swap': lambda: ps5_swap(app, str(body.get('token') or ''), body.get('fetchKeys') is True)}
    if action not in jobs:
        raise app.Fail('bad_request')
    if action in ('write', 'putback', 'ps5put', 'ps5swap') and body.get('confirmed') is not True:
        raise app.Fail('pc_confirm_needed')

    def run():
        try:
            jobs[action]()
        except app.Fail:
            raise
        except app.xboxsave.XboxSaveError as e:       # PcError too: its code, with the reason and the folder
            raise _fail(app, e) from None
        except OSError as e:                          # a file this PC refused outside the write itself
            raise app.Fail({'open': 'pc_unreadable', 'ps5source': 'pc_ps5_none', 'ps5files': 'pc_files_failed', 'ps5swap': 'pc_files_failed', 'pcfiles': 'pc_folder_failed'}.get(action, 'pc_write_failed'),
                           '%s: %s' % (type(e).__name__, short(e))) from None
        finally:
            _forget_cache()
    return {'job': app.start_job('pccopy-' + action, run)}
