# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
"""Safe swap (2026-12-10): the user's own save is kept before any other save replaces it, and can be put back later.

  python engine/test_safe_swap.py

The editor's real job_swap, job_comm_get, safe_backup, safe_backups and job_backup_restore on real GTA VI saves of this PC
(read only; copies in a temp folder). Encrypting (GarlicSaves) and the PS5 are never reached: _import_slot and run_tool are
recorded. The user's editor data is never touched.
"""
import hashlib, json, os, shutil, sys, tempfile, threading, time, traceback, zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import app
# 2.1.23: Velocity is on by default since 2.1.21; these checks stand in for GarlicSaves (Enc), so Velocity is off here, in a switch
# file of this test's own (as test_no_key; never the real api.vty.dev, never the project's data folder)
app.VELOCITY_FILE = Path(tempfile.mkdtemp(prefix='gse-vty-')) / 'velocity.json'
app.VELOCITY_FILE.write_text('{"on": false}', 'utf-8')

PASSED, FAILED = [], []


def check(ok, name, detail=''):
    (PASSED if ok else FAILED).append(name)
    print(('PASS ' if ok else 'FAIL ') + name + ('' if ok else ' :: %s' % (detail,)))


def raises(fn, code, name):
    try:
        fn()
        check(False, name, 'no error')
    except app.Fail as e:
        check(e.code == code, name, (e.code, e.detail))


def real_saves(n):
    out, seen = [], set()
    for dp, _, fn in os.walk(app.documents_dir() / 'GTA VI Saves'):      # the dated copies only, never the editor's own folder
        for f in fn:
            p = Path(dp) / f
            try:
                if p.stat().st_size < 100000:
                    continue
                b = p.read_bytes()
                if b[:4] != b'JSAV':
                    continue
                app.money.scan(b); app._repad(b)
            except Exception:
                continue
            h = hashlib.sha256(b).hexdigest()
            if h not in seen:
                seen.add(h); out.append(b)
            if len(out) >= n:
                return out
    return out


tmp = Path(tempfile.mkdtemp(prefix='axo-safe-test-'))
try:
    app.DATA = tmp / 'data'
    app.SWAP_LIB = app.DATA / 'swaplib'
    HOURS, app.RESTORE_HOURS = app.RESTORE_HOURS, 1e6       # the downloads here carry fixed dates; its own test is below
    app.FRIENDS = app.DATA / 'friends'
    app.FRIEND_SENT, app.FRIEND_BACKUPS = app.FRIENDS / 'sent.json', app.FRIENDS / 'backups'
    saves = real_saves(6)
    # 2.2.0 (test_no_key K5): the zero bytes after a Prepare (app._padded)
    def padded(raw, data):
        try: return app._padded(raw, data)
        except Exception as ex: return type(ex).__name__
    check(bool(saves) and all(padded(b, b + bytes(18)) == app._repad(b)[0] for b in saves), 'Prepare: after the save the zero bytes the game writes', len(saves))
    check(padded(b'made up', b'made up edited') == b'made up edited', 'Prepare: a save that could never be read that way stays as it was written')
    check(bool(saves) and isinstance(padded(saves[0], saves[0][:-60] + b'}' * 20 + saves[0][-40:]), str), 'Prepare: a save that a writer broke is never handed out')
    os.environ['GSE_DOCUMENTS'] = str(tmp / 'docs')
    imports, tools, REAL_IMPORT = [], [], app._import_slot

    def fake_import(slot, data, changes, label=None, list_param=None):      # as _import_slot, without GarlicSaves
        mod = Path(app.STATE['session']) / 'mod' / Path(slot['dir']).name
        shutil.rmtree(mod, ignore_errors=True)
        shutil.copytree(slot['dir'], mod)
        (mod / slot['inner']).write_bytes(data)
        imports.append({'slot': slot['file'], 'data': data, 'label': label})
        with app.LOCK:
            slot['modified'] = True; slot['changes'] = changes
            app.STATE['readyToUpload'] = True
    app._import_slot = fake_import
    app.run_tool = lambda args, *a, **k: tools.append(args)

    check(len(saves) >= 6, 'fixture: 6 distinct real saves on this PC', len(saves))
    MAIN, SPARE, SHARED, SHARED2, EDIT, OTHER = saves[:6]

    def download(name, uid, files, when):
        """One PS5 download of `name`: {slot: bytes}."""
        sess = tmp / 'sess' / when
        (sess / 'orig').mkdir(parents=True, exist_ok=True)
        slots = []
        for file, (data, sub) in files.items():
            d = sess / 'dec' / file
            (d / 'sce_sys').mkdir(parents=True)
            (d / 'SARC0001').write_bytes(data)
            (d / 'sce_sys' / 'param.sfo').write_bytes(b'\0PSF' + name.encode() * 8)
            (d / 'sce_sys' / 'keystone').write_bytes(b'KEY')
            (sess / 'orig' / file).write_bytes(b'ENC-' + hashlib.sha256(data).digest())
            slots.append({'file': file, 'dir': str(d), 'inner': 'SARC0001', 'locked': False, 'modified': False, 'changes': [],
                          'subtitle': sub, 'account': 'acc', 'progress': 50})
        app.STATE.update(console=None, slots=slots, session=str(sess), user={'id': uid, 'name': name}, entryId='1', title='PPSA01547',
                         readyToUpload=False)
        return slots

    def lib(name, data, kind='community'):
        d = app.SWAP_LIB / name / 'save'
        d.mkdir(parents=True)
        (d / 'SARC0001').write_bytes(data)
        (d.parent / 'source.json').write_text(json.dumps({'label': name, 'kind': kind, 'subtitle': 'Shared ' + name}), 'utf-8')
        os.utime(d / 'SARC0001', (1790000000 + len(data) % 1000, 1790000000 + len(data) % 1000))
        return next(s['id'] for s in app.swap_sources() if Path(s['path']) == d / 'SARC0001')

    A, B = 'sdimg_SAVEDATASARC0001', 'sdimg_SAVEDATASARC0002'
    rows = lambda: app._safe_rows()
    data_of = lambda r: r['path'].read_bytes()

    # ---- a swap keeps the user's own save first
    main, spare = download('bob', 'u-bob', {A: (MAIN, 'Main game'), B: (SPARE, 'Spare game')}, '20261210-100000')
    check(app.safe_backups() == {'items': []}, 'nothing kept yet: an empty list, no error')
    s1, s2 = lib('one', SHARED), lib('two', SHARED2)
    app.job_swap(s1, B)
    r = rows()
    check(len(r) == 1 and data_of(r[0]) == SPARE and r[0]['slot'] == B and r[0]['save'] == 'Spare game' and r[0]['before'] == 'Shared one',
          'a swap keeps the save it replaces, byte for byte, with what came in', [(x['save'], x['before']) for x in r])
    check((r[0]['path'].parent / 'sce_sys' / 'param.sfo').is_file() and not (r[0]['path'].parent / 'sce_sys' / 'keystone').exists(),
          'kept with its name for the game menu, without the console key')
    check(imports[-1]['data'] == app._repad(SHARED)[0] and imports[-1]['slot'] == B, 'the shared save went into the picked slot only')
    # a second try on top of the first: the user's OWN save stays the backup, not the shared one they tried
    app.job_swap(s2, B)
    r = rows()
    check(len(r) == 1 and data_of(r[0]) == SPARE and r[0]['before'] == 'Shared two', 'trying a second save keeps the own save, never the one just tried', len(r))
    pub = app.safe_backups()['items']
    check(len(pub) == 1 and pub[0]['mine'] is True and not {'path', 'sha', 'userId'} & set(pub[0]) and str(tmp) not in json.dumps(pub),
          'the page gets no path and no account id', pub[0].keys())
    # ---- back to exactly what the PS5 gave (before any upload): the PS5's own file, no new encryption
    n = len(imports); tools.clear()
    app.job_backup_restore(r[0]['id'], B)
    check(len(imports) == n and tools and tools[-1][-1].endswith(B) and 'orig' in tools[-1][-1] and not spare['modified'] and 'base' not in spare,
          'put back in the same download: the untouched PS5 file goes back', tools)
    raises(lambda: app.job_backup_restore(r[0]['id'], B), 'no_change', 'put back twice: says nothing to change')
    check(app.STATE['readyToUpload'] is True and main['modified'] is False, 'the other save was never touched')

    # ---- edits waiting for Upload are kept too
    fake_import(main, EDIT, [{'kind': 'cash'}])
    app.job_swap(s1, A)
    got = {hashlib.sha256(data_of(x)).hexdigest(): x for x in rows()}
    check({hashlib.sha256(x).hexdigest() for x in (MAIN, EDIT, SPARE)} == set(got) and got[hashlib.sha256(EDIT).hexdigest()]['edited'] is True
          and got[hashlib.sha256(MAIN).hexdigest()]['edited'] is False, 'an edited save: the PS5\'s own and the edited one are both kept', len(got))

    # ---- days later: a new download holds the shared save; the old one goes back into it
    slots = download('bob', 'u-bob', {A: (SHARED, 'Shared one'), B: (OTHER, 'New game')}, '20261212-100000')
    bid = got[hashlib.sha256(MAIN).hexdigest()]['id']
    app.job_backup_restore(bid, A)
    check(imports[-1]['data'] == app._repad(MAIN)[0] and imports[-1]['label'] == 'Main game' and imports[-1]['slot'] == A,
          'days later: the kept save goes back byte for byte, with its own name')
    check(any(data_of(x) == SHARED for x in rows()), '...and the save it replaced is kept first too (so it can go forward again)')
    check(slots[0]['swappedFrom']['user'] == 'your backup' and slots[0]['swappedFrom']['subtitle'] == 'Main game', 'the Upload page says it is the backup')
    raises(lambda: app.job_backup_restore('../../etc', A), 'backup_gone', 'an id that is not in the list')
    raises(lambda: app.job_backup_restore(bid, 'nope'), 'bad_slot', 'a slot that is not on the page')

    # ---- another PS5 user on this PC
    download('amy', 'u-amy', {A: (MAIN, 'Amy copy')}, '20261213-100000')
    check(app.safe_backups()['items'] and not any(x['mine'] for x in app.safe_backups()['items']), 'another user: bob\'s saves are not "mine"')
    app.job_swap(s2, A)
    mine = [x for x in app.safe_backups()['items'] if x['mine']]
    check(len(mine) == 1 and mine[0]['save'] == 'Amy copy', 'the same game of two users is kept once for each')

    # ---- nothing is replaced when the copy cannot be made
    download('cat', 'u-cat', {A: (OTHER, 'Cat game')}, '20261214-100000')
    n, real = len(imports), app._safe_put

    def full(*a):
        raise OSError(28, 'No space left on device')
    app._safe_put = full
    raises(lambda: app.job_swap(s1, A), 'backup_failed', 'disk full: the swap stops')
    app._safe_put = real
    check(len(imports) == n and not app.STATE['slots'][0]['modified'], '...and nothing was replaced')

    # ---- a backup damaged on the disk is never offered; the number kept has a limit per user
    app.job_swap(s1, A)
    r = next(x for x in rows() if x['user'] == 'cat')
    b = bytearray(data_of(r)); b[-1000] ^= 1; r['path'].write_bytes(bytes(b))
    check(not any(x['user'] == 'cat' for x in rows()), 'a damaged backup is left out of the list')
    keep, app.SAFE_KEEP = app.SAFE_KEEP, 2
    others = len([x for x in rows() if x['user'] != 'dan'])
    for i, d in enumerate((MAIN, SPARE, EDIT)):
        download('dan', 'u-dan', {A: (d, 'Game %d' % i)}, '2026121%d-110000' % (5 + i))
        app.job_swap(s1, A)
        for x in rows():                    # a minute passes between two swaps
            if x['user'] == 'dan':
                j = x['path'].parent / 'info.json'; v = json.loads(j.read_text('utf-8')); v['when'] -= 60; j.write_text(json.dumps(v), 'utf-8')
    app.SAFE_KEEP = keep
    dan = [x['save'] for x in rows() if x['user'] == 'dan']
    check(dan == ['Game 2', 'Game 1'] and len([x for x in rows() if x['user'] != 'dan']) == others, 'the newest stay, other users keep theirs', dan)

    # ---- the copies Share with Friends made before are listed as well
    d = app.FRIEND_BACKUPS / '20261207-010101-SARC0009'
    (d / 'sce_sys').mkdir(parents=True)
    (d / 'SARC0001').write_bytes(SHARED2)
    (d / 'info.json').write_text(json.dumps({'slot': A, 'save': 'Old friend copy', 'user': 'dan', 'when': 1796600000}), 'utf-8')
    check(any(x['save'] == 'Old friend copy' and x['mine'] for x in app.safe_backups()['items']), 'older Share with Friends backups are in the list')

    # ==== the independent review of 2026-12-10, one check for each finding
    has = lambda data, **k: [x for x in rows() if data_of(x) == data and all(x[a] == b for a, b in k.items())]
    SAVED = app.swap_info

    # 1. after an Upload the editor knows which save holds somebody else's game, until the user plays on in it
    sl = download('eve', 'u-eve', {A: (MAIN, 'Eve main'), B: (SPARE, 'Eve spare')}, '20261215-100000')
    app.job_swap(s1, B); sl[1]['editedAt'] = 1796000001
    app.note_took(app.STATE['session'])
    again = lambda t: app.mark_took([{'file': A, 'gameSaved': 5}, {'file': B, 'gameSaved': t}], 'u-eve', 'PPSA01547')
    check(again(1796000001)[1].get('took') == 'Shared one' and 'took' not in again(1796000001)[0], 'review 1: the next download knows the shared save')
    check('took' not in again(1796009999)[1], 'review 1: played on in it: an ordinary save again')
    check('took' not in app.mark_took([{'file': B, 'gameSaved': 1796000001}], 'u-bob', 'PPSA01547')[0], 'review 1: only for that PS5 user')
    app.job_backup_restore(has(SPARE, user='eve')[0]['id'], B); sl[1].update(modified=True, base='x', swappedFrom={'user': 'your backup'})
    app.note_took(app.STATE['session'])
    check('took' not in again(1796000001)[1], 'review 1: the own save put back and uploaded: the note is gone')

    # 2. a download that was uploaded, or is too old, replaces nothing
    sl = download('fay', 'u-fay', {A: (MAIN, 'Fay main')}, '20261216-100000')
    app.job_swap(s1, A); bid = has(MAIN, user='fay')[0]['id']
    (Path(app.STATE['session']) / 'uploaded').touch(); n = len(imports)
    check(app.download_old() is True, 'review 2: uploaded: the page is told to download again')
    raises(lambda: app.job_backup_restore(bid, A), 'save_download_old', 'review 2: My backups after an Upload asks for a new download')
    raises(lambda: app.job_comm_get({'id': 'c0ffee000001', 'sha256': 'a' * 64}, A), 'save_download_old', 'review 2: Community the same')
    raises(lambda: app.job_friend_get('ABCD-EFGH', A), 'save_download_old', 'review 2: Share with Friends the same')
    check(len(imports) == n, 'review 2: nothing was replaced')
    app.RESTORE_HOURS = HOURS
    download('fay', 'u-fay2', {A: (MAIN, 'x')}, time.strftime('%Y%m%d-%H%M%S', time.localtime(time.time() - HOURS * 3600 - 60)))
    check(app.download_old() is True, 'review 2: too old')
    download('fay', 'u-fay3', {A: (MAIN, 'x')}, time.strftime('%Y%m%d-%H%M%S'))
    check(app.download_old() is False, 'review 2: a new download is fine')
    app.RESTORE_HOURS = 1e6

    # 4 and 7 with the real _import_slot; only GarlicSaves (encrypt) and the transfer tool are replaced
    class Enc:
        def __init__(self, g): self.g, self.down = g, False
        def __getattr__(self, k): return getattr(self.g, k)
        def encrypt(self, z, acc, out, on_status=None):
            if self.down: raise app.Fail('garlic_unreachable')
            return out
    G0, app.G, app._import_slot, fake = app.G, Enc(app.G), REAL_IMPORT, app._import_slot
    names0 = app.sfo_set_text, app.sfo_set_raw                  # the param.sfo files here are not real ones
    app.sfo_set_text = app.sfo_set_raw = lambda *a: False
    sl = download('gil', 'u-gil', {A: (MAIN, 'Gil main')}, '20261217-100000')[0]
    app._import_slot(sl, EDIT, [{'kind': 'cash'}])
    # 2026-12-11 review (a refused Prepare left half a state): the new file is built beside the prepared one and takes its
    # place only after the encrypt and the import. A Prepare that is refused leaves everything as the one before made it.
    moddir = Path(app.STATE['session']) / 'mod'
    stamped = lambda data: app.money.stamp_saved(data, sl['editedAt'])[0]
    with zipfile.ZipFile(moddir / (A + '.zip')) as zf:
        names, inside = sorted(zf.namelist()), zf.read(A + '/SARC0001')
    check(names == [A + '/SARC0001', A + '/sce_sys/keystone', A + '/sce_sys/param.sfo'] and inside == stamped(EDIT),
          'repair: the zip for GarlicSaves holds the save folder under its own name, with the new file', names)

    def prepared():
        return ((moddir / A / 'SARC0001').read_bytes(), sorted(str(q.relative_to(moddir)) for q in moddir.rglob('*') if q.suffix != '.zip'),
                sl.get('editedAt'), sl.get('modified'), json.dumps(sl.get('changes')), (moddir / (A + '.json')).read_text('utf-8'),
                app._doctor_src(sl).read_bytes(), app.STATE.get('readyToUpload'))
    was = prepared()
    check(was[0] == stamped(EDIT) and was[3] is True and was[4] == '[{"kind": "cash"}]' and json.loads(was[5]).get('editedAt') == sl['editedAt'],
          'repair, fixture: the first Prepare is the prepared file, with its time, change list and note', was[1:6])
    time.sleep(1.1)                                               # a later Prepare would carry a later saved-at time
    app.G.down = True
    raises(lambda: app._import_slot(sl, OTHER, [{'kind': 'bank'}]), 'garlic_unreachable', 'repair: GarlicSaves refuses the next Prepare')
    app.G.down = False
    check(prepared() == was, 'repair: a refused Prepare leaves the prepared file, its saved-at time, the change list and the note as they were',
          [a == b for a, b in zip(prepared(), was)])
    tool0 = app.run_tool

    def tool_refuses(args, *a, **k):
        raise app.Fail('upload_failed', 'the transfer tool stopped')
    app.run_tool = tool_refuses
    raises(lambda: app._import_slot(sl, OTHER, [{'kind': 'bank'}]), 'upload_failed', 'repair: the transfer library refuses the import')
    app.run_tool = tool0
    check(prepared() == was, 'repair: the same when the import into the transfer library fails', [a == b for a, b in zip(prepared(), was)])
    check(not (moddir / '.new').exists(), 'repair: nothing is left of the refused tries', sorted(str(q) for q in moddir.rglob('*'))[:8])
    # a reader (Inspect save, Save Doctor) that holds the old file for a moment only delays the change of folders
    held = open(moddir / A / 'SARC0001', 'rb')
    threading.Timer(0.5, held.close).start()
    t0 = time.time()
    app._import_slot(sl, OTHER, [{'kind': 'bank'}])
    took = time.time() - t0
    now = prepared()
    check(now[0] == stamped(OTHER) and now[2] > was[2] and now[4] == '[{"kind": "bank"}]' and json.loads(now[5]).get('editedAt') == now[2]
          and now[6] == now[0] and not (moddir / '.new').exists() and (os.name != 'nt' or took >= 0.3),
          'repair: the next Prepare that goes through replaces the file, the time, the change list and the note, also while a reader held the old file',
          (round(took, 2), now[1:6]))
    # 2026-12-11 second review: once the transfer library holds the new save, nothing may fail the Prepare any more.
    # (a) a set-aside folder of an earlier Prepare that could not be deleted (another program holds a file of it)
    was = now
    stuck = moddir / '.new' / (A + '.old')
    stuck.mkdir(parents=True); (stuck / 'x').write_bytes(b'x')
    left_open = open(stuck / 'x', 'rb')
    (moddir / A / 'old.mark').write_bytes(b'm')                  # only the folder of the Prepare before holds this file
    time.sleep(1.1)

    def goes(data, changes):
        t0 = time.time()
        try:
            app._import_slot(sl, data, changes)
            return None, time.time() - t0
        except BaseException as e:
            return repr(e)[:120], time.time() - t0

    def note_ok(v):                                               # the note names this prepared file and its time
        return json.loads(v[5]) == {'sha': hashlib.sha256(v[0]).hexdigest(), 'editedAt': v[2], 'kinds': sorted(c['kind'] for c in json.loads(v[4]))}
    failed, took = goes(EDIT, [{'kind': 'cash'}])
    left_open.close()
    now = prepared()
    check(failed is None and now[0] == stamped(EDIT) and now[2] > was[2] and now[3] is True and now[4] == '[{"kind": "cash"}]'
          and note_ok(now) and now[6] == now[0] and now[7] is True and not (moddir / A / 'old.mark').exists() and not (moddir / (A + '.dat')).exists(),
          'repair 2: an old set-aside folder that could not be deleted is not in the way: the new folder takes the place at once, nothing is copied over the old one',
          (failed, round(took, 2), now[1:6]))
    # (b) a reader that holds the old file longer than the 3 s of tries: the new files are copied over the old ones
    was = now
    time.sleep(1.1)
    held = open(moddir / A / 'SARC0001', 'rb')
    failed, took = goes(OTHER, [{'kind': 'bank'}])
    held.close()
    now = prepared()
    check(failed is None and now[0] == stamped(OTHER) and now[2] > was[2] and now[3] is True and now[4] == '[{"kind": "bank"}]'
          and note_ok(now) and now[6] == now[0] and now[7] is True and not (moddir / '.new').exists() and (os.name != 'nt' or took >= 2.5),
          'repair 2: a reader that holds the old file for good does not fail a Prepare the library took: the file, its time, the change list and the note are the new ones',
          (failed, round(took, 2), now[1:6]))
    # (c) even when the old files cannot be written either: the Prepare stands (Upload sends it), the page says so, and
    # the note names the new save, so safe_backup never keeps the older prepared file as this one
    was = now
    time.sleep(1.1)
    said, log0, copy0 = [], app.log, app.shutil.copyfile

    def no_copy(a, b, *k, **kw):
        if Path(b).parent == moddir / A:
            raise PermissionError(13, 'held')
        return copy0(a, b, *k, **kw)
    app.log, app.shutil.copyfile = (lambda m, *a, **k: said.append(str(m))), no_copy
    held = open(moddir / A / 'SARC0001', 'rb')
    failed, took = goes(EDIT, [{'kind': 'cash'}])
    held.close()
    app.log, app.shutil.copyfile = log0, copy0
    now = prepared()
    with zipfile.ZipFile(moddir / (A + '.zip')) as zf:
        sent = zf.read(A + '/SARC0001')                             # what the library holds now
    check(failed is None and sent == stamped(EDIT) and now[2] > was[2] and now[3] is True and now[4] == '[{"kind": "cash"}]' and now[7] is True
          and json.loads(now[5]) == {'sha': hashlib.sha256(sent).hexdigest(), 'editedAt': now[2], 'kinds': ['cash']}
          and (os.name != 'nt' or (now[0] == was[0] and any('could not take the new files' in m for m in said)
                                   and (moddir / (A + '.dat')).read_bytes() == sent)) and now[6] == sent,
          'repair 2: a prepared file that cannot be replaced at all still leaves the Prepare standing, with its time, change list and note; the log says so, and Save Doctor reads the save the library holds',
          (failed, round(took, 2), now[0] == was[0], now[6] == sent, said[-2:], now[1:6]))
    app.G.down = True
    raises(lambda: app._import_slot(sl, OTHER, [{'kind': 'bank'}]), 'garlic_unreachable', 'repair 3: GarlicSaves refuses a Prepare after that one')
    app.G.down = False
    check(prepared()[2:] == now[2:] and app._doctor_src(sl).read_bytes() == sent,
          'repair 3: a refused Prepare after it leaves the time, the change list and the note, and Save Doctor still reads the save the library holds',
          [a == b for a, b in zip(prepared(), now)])
    # (d) the engine ends between the import and the change of folders: the note is written by then
    was = now
    time.sleep(1.1)
    take0 = app._take_place

    def dies(new, live):
        raise KeyboardInterrupt
    app._take_place = dies
    failed, took = goes(OTHER, [{'kind': 'bank'}])
    app._take_place = take0
    with zipfile.ZipFile(moddir / (A + '.zip')) as zf:
        sent = zf.read(A + '/SARC0001')
    left = json.loads((moddir / (A + '.json')).read_text('utf-8'))
    check(failed == 'KeyboardInterrupt()' and left.get('sha') == hashlib.sha256(sent).hexdigest() and left.get('kinds') == ['bank']
          and left.get('editedAt') > was[2] and sent == app.money.stamp_saved(OTHER, left['editedAt'])[0]
          and (moddir / A / 'SARC0001').read_bytes() != sent and app._doctor_src(sl).read_bytes() == sent,
          'repair 2: the note and the game file are written before the folders change places, so after an engine that ends there the note names what the library holds and Save Doctor reads it',
          (failed, left.get('kinds'), left.get('editedAt'), (moddir / (A + '.dat')).exists()))
    # (e) third review: an error of any other kind in the change of folders does not fail the Prepare either
    was = prepared()
    time.sleep(1.1)
    take0 = app._take_place

    def breaks(new, live):
        raise RuntimeError('not an OSError')
    app._take_place = breaks
    failed, took = goes(EDIT, [{'kind': 'cash'}])
    app._take_place = take0
    now = prepared()
    check(failed is None and now[2] > was[2] and now[3] is True and now[4] == '[{"kind": "cash"}]' and now[7] is True
          and now[6] == app.money.stamp_saved(EDIT, now[2])[0] and json.loads(now[5]).get('sha') == hashlib.sha256(now[6]).hexdigest(),
          'repair 3: an error of another kind in the change of folders leaves the Prepare standing too, and Save Doctor reads the save the library holds',
          (failed, now[1:6]))
    (moddir / (A + '.dat')).write_bytes(b'JSAV, but not the save the note names')     # (a kept file a full disk cut short)
    check(app._doctor_src(sl).read_bytes() == (moddir / A / 'SARC0001').read_bytes(),
          'repair 3: a kept game file that is not the one the note names is never read')
    (moddir / (A + '.dat')).unlink()
    # 2026-12-11 third review: _take_place alone, on folders of its own (3 tries here, not 30). The prepared folder is
    # never missing or half built, whatever holds a file, and a copy takes every file, also into a folder that is new.
    def tree(d):
        return {str(q.relative_to(d)).replace(os.sep, '/'): q.read_bytes() for q in sorted(d.rglob('*')) if q.is_file()}

    def folders(old):
        top = Path(tempfile.mkdtemp(prefix='axo-take-'))
        new, live = top / '.new' / 'F', top / 'F'
        for d, tag in ((new, b'new'), (live, b'old')) if old else ((new, b'new'),):
            (d / 'sce_sys').mkdir(parents=True)
            (d / 'SARC0001').write_bytes(tag * 9); (d / 'sce_sys' / 'param.sfo').write_bytes(tag + b' sfo'); (d / 'sce_sys' / 'keystone').write_bytes(tag + b' key')
        return top, new, live, tree(new), (tree(live) if old else {})

    def no_sharing(q):                                            # Windows: the file opened so that nobody else can read or move it
        import ctypes
        from ctypes import wintypes
        k = ctypes.WinDLL('kernel32', use_last_error=True)
        k.CreateFileW.restype, k.CreateFileW.argtypes = wintypes.HANDLE, [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, wintypes.LPVOID, wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE]
        h = k.CreateFileW(str(q), 0x80000000, 0, None, 3, 0, None)
        assert h and h != wintypes.HANDLE(-1).value, ctypes.get_last_error()
        return lambda: k.CloseHandle(wintypes.HANDLE(h))
    top, new, live, want, _ = folders(old=False)                  # a first Prepare, and a reader holds a file of the new folder
    held = open(new / 'SARC0001', 'rb')
    got = app._take_place(new, live, 3)
    held.close()
    check(got is True and tree(live) == want, 'repair 3: a first Prepare whose new folder cannot move is copied whole into the prepared folder', (got, sorted(tree(live))))
    shutil.rmtree(top, ignore_errors=True)
    top, new, live, want, _ = folders(old=True)                   # a reader holds the old game file for good
    held = open(live / 'SARC0001', 'rb')
    got = app._take_place(new, live, 3)
    held.close()
    check(got is True and tree(live) == want, 'repair 3: the copy over a held prepared folder takes every file, sce_sys too', (got, tree(live) == want, sorted(tree(live))))
    shutil.rmtree(top, ignore_errors=True)
    if os.name == 'nt':
        top, new, live, want, old = folders(old=True)             # a program holds a file of the NEW folder and lets nobody read it
        free, said, log0 = no_sharing(new / 'sce_sys' / 'param.sfo'), [], app.log
        app.log = lambda m, *a, **k: said.append(str(m))
        try:
            got = app._take_place(new, live, 3)
        finally:
            app.log = log0; free()
        now_live = tree(live)
        check(got is False and sorted(now_live) == sorted(old) and now_live['sce_sys/param.sfo'] == old['sce_sys/param.sfo']
              and all(now_live[n] in (old[n], want[n]) for n in old) and any('could not take the new files' in m for m in said),
              'repair 3: when the new folder can neither move nor be copied, the prepared folder keeps every file (the old one went back), the answer is False and the log says so',
              (got, sorted(now_live), said[-1:]))
        shutil.rmtree(top, ignore_errors=True)
    app._import_slot(sl, EDIT, [{'kind': 'cash'}])                # as the checks below expect it
    mine_edit = app.money.stamp_saved(EDIT, sl['editedAt'])[0]
    app.G.down = True
    raises(lambda: app.job_swap(s1, A), 'garlic_unreachable', 'review 4: GarlicSaves is down, the swap stops')
    app.G.down = False
    app.job_swap(s1, A)
    gil = [x for x in rows() if x['user'] == 'gil']
    check(len(gil) == 2 and data_of(next(x for x in gil if x['edited'])) == mine_edit and any(data_of(x) == MAIN for x in gil),
          'review 4: the try again keeps the own edits, never the half done shared save', [(x['save'], x['edited']) for x in gil])
    app._import_slot(sl, OTHER, [{'kind': 'swap'}, {'kind': 'cash'}])              # edited after the swap, not uploaded
    worked = app.money.stamp_saved(OTHER, sl['editedAt'])[0]
    app.job_swap(s2, A)
    check(len(has(worked, user='gil', edited=True, save='Shared one')) == 1, 'review 7: edits made on a shared save are kept too, under its name')
    app.job_swap(s1, A)
    check(len([x for x in rows() if x['user'] == 'gil']) == 3, 'review 7: a shared save only tried is still not kept')
    # 1, with the real bytes: the time written into the save is the time the next download reads
    app.note_took(app.STATE['session'])
    f = Path(app.STATE['session']) / 'mod' / A / 'SARC0001'
    check(app.mark_took([{'file': A, 'gameSaved': app.swap_info(f)[1]}], 'u-gil', 'PPSA01547')[0].get('took') == 'Shared one', 'review 1: found again by the time in the real save')
    # 8. an editor restart before Upload: what came in is still known, and the time written into it
    check(app._prepared(app.STATE['session'], A).get('editedAt') == sl['editedAt'], 'second review 3: the time written into the save survives a restart')
    side = app._swap_file(Path(app.STATE['session']), 'u-gil', A)
    check(json.loads(side.with_name(side.name + '.json').read_text('utf-8'))['subtitle'] == 'Shared one', 'review 8: what came in is written next to it')
    app.G, app._import_slot = G0, fake
    app.sfo_set_text, app.sfo_set_raw = names0

    # 5. a friend's save after a Community save: the copy is the user's own
    sl = download('hal', 'u-hal', {A: (MAIN, 'Hal main')}, '20261218-100000')[0]
    app.job_swap(s1, A)
    d = app._friend_backup(sl)
    check((d / 'SARC0001').read_bytes() == MAIN and not has(SHARED, user='hal') and len(has(MAIN, user='hal')) == 1, 'review 5: the own save, listed once')

    # 6. putting back the oldest one when the list is full: it is there until the end, and stays
    keep, app.SAFE_KEEP = app.SAFE_KEEP, 1
    download('ida', 'u-ida', {A: (MAIN, 'Ida 1')}, '20261219-100000'); app.job_swap(s1, A)
    first = has(MAIN, user='ida')[0]
    app.sfo_fields, real_sfo = (lambda f: {'SAVEDATA_LIST_PARAM': b'\1\2\3\4', '_account': ''} if Path(f).is_file() else real_sfo(f)), app.sfo_fields
    sl = download('ida', 'u-ida', {A: (SPARE, 'Ida 2')}, '20261220-100000')[0]
    app.job_backup_restore(first['id'], A)
    app.sfo_fields = real_sfo
    check(sl['swappedFrom']['listParam'] == '01020304' and first['path'].is_file() and has(SPARE, user='ida'), 'review 6: the backup put back keeps its Load menu entry and is not deleted')
    app.SAFE_KEEP = keep

    # the same second: the clock's whole second stands still, the newer one still counts as newer and stays
    keep, app.SAFE_KEEP, real_time = app.SAFE_KEEP, 1, time.time
    app.time.time = lambda: 1800000000.5
    real_ns, n0 = time.time_ns, [1800000000 * 10 ** 9]
    def ns():
        n0[0] += 1000
        return n0[0]
    app.time.time_ns = ns
    try:
        for i, d in enumerate((MAIN, SPARE, EDIT, OTHER)):
            download('pam', 'u-pam', {A: (d, 'P%d' % i)}, '2027020%d-100000' % (i + 1)); app.job_swap(s1, A)
            check([x['save'] for x in rows() if x['user'] == 'pam'] == ['P%d' % i], 'same second: the newest one stays (%d)' % i)
    finally:
        app.time.time, app.time.time_ns, app.SAFE_KEEP = real_time, real_ns, keep

    # 9. two PS5 users with the same name
    for uid in ('u-j1', 'u-j2'):
        download('user', uid, {A: (EDIT, 'Same')}, '20261221-1%s0000' % uid[-1]); app.job_swap(s1, A)
    check(len(has(EDIT, user='user')) == 2 and len([x for x in app.safe_backups()['items'] if x['mine']]) == 1, 'review 9: each keeps their own')

    # ==== the second review of 2026-12-10: what a save holds is written new at every Upload, and never guessed
    def up():                                # the end of an Upload
        app.note_took(app.STATE['session']); (Path(app.STATE['session']) / 'uploaded').touch()

    def next_day(name, uid, files, when, saved):
        sl = download(name, uid, files, when)
        for s in sl:
            s['gameSaved'] = saved[s['file']]
        return app.mark_took(sl, uid, app.STATE['title'])
    two = lambda a, b: {A: (a, 'K a'), B: (b, 'K b')}
    k = next_day('kim', 'u-kim', two(MAIN, SPARE), '20270101-100000', {A: 100, B: 200})
    app.job_swap(s1, B); k[1]['editedAt'] = 300; up()
    k = next_day('kim', 'u-kim', two(MAIN, SHARED), '20270102-100000', {A: 100, B: 300})
    check(k[1].get('took') == 'Shared one' and not {'took', 'tookWas'} & set(k[0]), 'second review: the shared save is known')
    up()
    k = next_day('kim', 'u-kim', two(MAIN, SHARED), '20270103-100000', {A: 100, B: 300})
    check(k[1].get('took') == 'Shared one', '...and still after an Upload that did not change it')
    k = next_day('kim', 'u-kim', two(MAIN, SHARED), '20270104-100000', {A: 100, B: 999})
    check('took' not in k[1] and k[1].get('tookWas') == 'Shared one', 'second review 4: played on in it: not forgotten, the page asks')
    app._import_slot(k[1], EDIT, [{'kind': 'cash'}]); k[1]['editedAt'] = 1500; up()
    k = next_day('kim', 'u-kim', two(MAIN, EDIT), '20270105-100000', {A: 100, B: 1500})
    check('took' not in k[1] and 'tookWas' in k[1], 'second review 1: an edit and Upload never turns it into an untouched shared save')
    mine = has(SPARE, user='kim')[0]
    app.job_backup_restore(mine['id'], B); up()
    k = next_day('kim', 'u-kim', two(MAIN, SPARE), '20270106-100000', {A: 100, B: 200})
    check(not {'took', 'tookWas'} & set(k[1]), 'second review 1: the own save put back: an ordinary save again')
    # the original put back after an Upload of a shared save
    k = next_day('lea', 'u-lea', {A: (MAIN, 'L')}, '20270107-100000', {A: 100})
    app.job_swap(s1, A); k[0]['editedAt'] = 300; up(); app.job_restore(); up()
    k = next_day('lea', 'u-lea', {A: (MAIN, 'L')}, '20270108-100000', {A: 100})
    check(not {'took', 'tookWas'} & set(k[0]), 'second review 1: Restore original and Upload: the note is gone')
    # 2. whose it is: the user's own older save, a folder, another user
    w = lambda who: app._whose({'user': who})
    check([w('Community: x'), w('Friend: y'), w('lea'), w('your backup'), w('Folder: z'), w('someone'), w('')] == ['shared', 'shared', 'was', 'own', 'was', 'was', 'was'],
          'second review 2: a kept save is own; an older download, a folder or another user is asked about')
    # 5. a backup that holds a shared save says so again when it is put back
    k = next_day('max', 'u-max', {A: (MAIN, 'M')}, '20270109-100000', {A: 100})
    app.job_swap(s1, A); k[0]['editedAt'] = 300; up()
    k = next_day('max', 'u-max', {A: (SHARED, 'Shared one')}, '20270110-100000', {A: 300})
    app.job_swap(s2, A); k[0]['editedAt'] = 400; up()
    k = next_day('max', 'u-max', {A: (SHARED2, 'Shared two')}, '20270111-100000', {A: 400})
    app.job_backup_restore(has(SHARED, user='max')[0]['id'], A); k[0]['editedAt'] = 500; up()
    k = next_day('max', 'u-max', {A: (SHARED, 'Shared one')}, '20270112-100000', {A: 500})
    check(k[0].get('took') == 'Shared one', 'second review 5: a shared save put back from My backups is still a shared save')
    # third look: a save that could not be unlocked keeps its note; two game versions of one user stay apart
    k = next_day('oli', 'u-oli', two(MAIN, SPARE), '20270114-100000', {A: 100, B: 200})
    app.job_swap(s1, B); k[1]['editedAt'] = 300; up()
    next_day('oli', 'u-oli', {A: (MAIN, 'O')}, '20270115-100000', {A: 100}); up()                       # B was not unlocked that day
    k = next_day('oli', 'u-oli', two(MAIN, SHARED), '20270116-100000', {A: 100, B: 300})
    check(k[1].get('took') == 'Shared one', 'third review A: a save that was not on the page keeps its note')
    check('took' not in app.mark_took([{'file': B, 'gameSaved': 300}], 'u-oli', 'PPSA99999')[0], 'third review B: the other game version has its own notes')
    app.STATE['title'] = 'PPSA99999'; app.note_took(app.STATE['session']); app.STATE['title'] = 'PPSA01547'
    check('took' in app.mark_took([{'file': B, 'gameSaved': 300}], 'u-oli', 'PPSA01547')[0], '...and its Upload does not wipe these')
    # 7. a copy in the friends folder (20 kept) does not replace the one here (60 kept)
    k = download('ned', 'u-ned', {A: (MAIN, 'N')}, '20270113-100000')
    app._friend_backup(k[0]); app.job_swap(s1, A)
    check(len(list(x for x in app._safe_dir().glob('*/info.json') if json.loads(x.read_text('utf-8'))['user'] == 'ned')) == 1 and len(has(MAIN, user='ned')) == 1,
          'second review 7: it has its own copy, listed once')

    # 10. a backup deleted while the list is made
    app.swap_info = lambda f: (_ for _ in ()).throw(FileNotFoundError(str(f)))
    check(app.safe_backups() == {'items': []}, 'review 10: left out, no error'); app.swap_info = SAVED
except Exception:
    traceback.print_exc()
    FAILED.append('crash')
finally:
    shutil.rmtree(tmp, ignore_errors=True)

print('%d/%d passed' % (len(PASSED), len(PASSED) + len(FAILED)))
sys.exit(1 if FAILED else 0)
