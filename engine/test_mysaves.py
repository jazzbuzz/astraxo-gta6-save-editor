# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
r"""My saves (Trial, 2.1.8: engine/mysaves.py): saves downloaded once, edited again with no download.

  python -I engine/test_mysaves.py

  A  the list: every download of this PC as a kept save (its newest save, whose, when, which PS5), the newest per user
  B  Edit again: a working copy (<time>-my) of the newest version, opened as the page's session; the download is never written
  C  edits stack: a cash edit (real job_patch, real _import_slot), Edit again, an ammo edit on top: the last copy holds both,
     and the transfer library (what Upload sends) holds exactly that save, locked for the save's own account
  D  versions and Go back: each round is a version; Go back copies an older one (the newer stays); Edit again on a copy with
     nothing in it opens that one again (no new copy)
  E  Send to my PS5: the PS5 check. No check: Upload refused (mysaves_check, also through /api/upload, before any job). The
     PS5 newer than the copy: refused until Send anyway; same, none: allowed; an old check (30 min) or a failed one: refused;
     after an Upload of the copy, its time counts; a download that is not a copy: Upload as before
  F  Save to a file / Open a save file: the game file round-trips byte for byte (ZIP, then Save Swap's Add a folder), the
     card says whose save it was; Keep as profile: a folder of its own that Save Swap lists
  G  another account's save: Use in my save is Save Swap (job_swap): the target keeps its sce_sys and account, the user's own
     save is kept first, the library gets the save locked for the target's account
  H  the hooks: Save Swap's list, the time-zone guess and restore_session leave working copies alone; the phone may not open
     the PC's file window; an unfinished version is refused; no half copy is left
  S  Skip the check (2.1.10): with no check, /api/mysaves_skip clears the gate as Send anyway does after a check (noted
     'skipped', Send anyway given for it); nothing else changes (no PS5 read, no upload, no file but mysaves.json); the job
     log and the upload's History line say it; 30 minutes as a check; refused while a check answer is on the page and when
     the copy's last check found the PS5 newer; a real check replaces it; a download that is no copy: as before. Review:
     refused when this PC knows of newer progress for the kept save (a newer check, also after Send again or Go back, also
     with no PS5 time; a later download of the user; a newer check of another download of the same user, unless that user
     went up since), while a task runs, and when the page's copy or time is not this one's

No network, no PS5, no GarlicSaves, no key: lock_save and the transfer-library import are stood in (the stand-in "locks" a
save as ENC0 + account + the game file, so the test reads back what Upload would send), and so is the PS5's helper (the save
list it would send). Real saves of this PC: copies of engine\testdata\vehicles in a temp folder; the data folder and the
Documents folder are temp folders.
"""
import hashlib, json, os, shutil, sqlite3, struct, sys, tempfile, threading, time, types, urllib.error, urllib.request, zipfile
from http.server import ThreadingHTTPServer
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.stdout.reconfigure(errors='replace')
import app, money, mysaves  # noqa: E402
# 2.1.23: Velocity is on by default since 2.1.21; these checks stand in for GarlicSaves, so Velocity is off here, in a switch
# file of this test's own (as test_no_key; never the real api.vty.dev, never the project's data folder)
import tempfile as _tf
app.VELOCITY_FILE = __import__('pathlib').Path(_tf.mkdtemp(prefix='gse-vty-')) / 'velocity.json'
app.VELOCITY_FILE.write_text('{"on": false}', 'utf-8')

PASSED, FAILED = [], []
SAVES = HERE / 'testdata' / 'vehicles'
HOST = 'aabbccddeeff'
CONSOLE = {'host': '127.0.0.1', 'name': 'PS5 test', 'hostId': HOST, 'firmware': '00000000'}   # never contacted
U1, U2, TITLE = '1e3b5404', '1e3b5429', 'PPSA01547'
ACC1, ACC2 = 'a1b2c3d4e5f60718', '0f1e2d3c4b5a6978'     # the accounts in the saves' param.sfo (made up)
T0 = 1797580000                                         # the PS5's save time of the downloads (made up, 2026-12-18)
A1, A2, AUTO = 'sdimg_SAVEDATASARC0001', 'sdimg_SAVEDATASARC0002', 'sdimg_sce_sdmemory'


def check(ok, name, detail=''):
    (PASSED if ok else FAILED).append(name)
    print(('PASS ' if ok else 'FAIL ') + name + ('' if ok else ' :: %s' % (str(detail)[:600],)), flush=True)
    return bool(ok)


def sfo(subtitle, account, saved):
    """A small param.sfo as sfo_fields reads it: SUBTITLE, TITLE_ID, SAVEDATA_LIST_PARAM, PARAMS (+0x68 the save time),
    the account at 0x15c."""
    rows = [('PARAMS', 0x0004, struct.pack('<104xQ8x', saved), 0x80), ('SAVEDATA_LIST_PARAM', 0x0004, b'\x07\x00\x00\x2a', 4),
            ('SUBTITLE', 0x0204, subtitle.encode('utf-8') + b'\0', 128), ('TITLE_ID', 0x0204, TITLE.encode() + b'\0', 16)]
    keys, offs = b'', []
    for k, *_ in rows:
        offs.append(len(keys))
        keys += k.encode() + b'\0'
    kt, dt = 20 + 16 * len(rows), 0x200
    p = bytearray(0x400)
    struct.pack_into('<4sIIII', p, 0, b'\0PSF', 0x101, kt, dt, len(rows))
    at = 0
    for i, (k, fmt, data, mx) in enumerate(rows):
        struct.pack_into('<HHIII', p, 20 + 16 * i, offs[i], fmt, len(data), mx, at)
        p[dt + at:dt + at + len(data)] = data
        at += mx
    p[kt:kt + len(keys)] = keys
    p[0x15c:0x164] = bytes.fromhex(account)
    return bytes(p)


def lock(account, data):
    """The stand-in of a locked save image: what Upload would send, readable again by unlock()."""
    return b'ENC0' + account.encode() + b'\0' + data


def unlock(raw):
    assert raw[:4] == b'ENC0', raw[:8]
    acc, _, data = raw[4:].partition(b'\0')
    return acc.decode(), data


def tree(p):
    """Every file under p with its sha256 (to see that nothing changed)."""
    p = Path(p)
    return {str(f.relative_to(p)): hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted(p.rglob('*')) if f.is_file()}


def metadata(db, rows):
    """A PS5 save list (metadata.db) with users_savedata_tbl as the PS5 sends it: rows {(owner, title): last_modified_time}."""
    db.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(str(db))
    con.execute('CREATE TABLE users_savedata_tbl (user_id INTEGER, title_id TEXT, path_to_title_id TEXT, size INTEGER, bu_size INTEGER, '
                'format_type INTEGER, upload_setting INTEGER, already_exists INTEGER, last_modified_time INTEGER)')
    for (owner, title), t in rows.items():
        con.execute('INSERT INTO users_savedata_tbl VALUES (?, ?, ?, 0, 0, 1, 1, 0, ?)', (int(owner, 16), title, title, t))
    con.commit()
    con.close()


def download(name, owner, account, accname, files, ps5_time):
    """One PS5 download as job_download and load_account leave it (the images "locked" by the stand-in)."""
    sess = app.DATA / 'consoles' / HOST / 'sessions' / name
    saves = sess / 'lib' / 'Saves' / owner / TITLE
    saves.mkdir(parents=True)
    metadata(sess / 'lib' / 'Transfer-Metadata' / 'metadata.db', {(owner, TITLE): ps5_time, ('1e3b5408', 'PPSA06016'): ps5_time - 99})
    (sess / 'orig').mkdir()
    for slot, (data, sub, saved) in files.items():
        d = sess / 'dec' / slot
        (d / 'sce_sys').mkdir(parents=True)
        (d / 'sce_sys' / 'param.sfo').write_bytes(sfo(sub, account, saved))
        (d / mysaves._inner(slot)).write_bytes(data)
        (saves / slot).write_bytes(lock(account, data))
        shutil.copyfile(saves / slot, sess / 'orig' / slot)
    acc = {'entryId': 57, 'owner': owner, 'title': TITLE, 'name': accname, 'saved': ps5_time, 'downloaded': True, 'new': False}
    (sess / 'account.json').write_text(json.dumps(acc), 'utf-8')
    (sess / 'accounts.json').write_text(json.dumps([acc]), 'utf-8')
    (sess / 'decrypted').write_text(owner, 'utf-8')
    return sess


class Worker:
    """The PS5's helper (dl_worker, metadataOnly) as the check sees it: power, the list, the save list in its output folder."""
    def __init__(self, args, rows, error=None):
        opts = json.loads(args[1])
        assert args[0] == 'dl_worker' and opts['metadataOnly'] is True and opts['owner'] == '' and opts['ask'] is False, args
        self.pid, self.returncode = 0, 0
        lines = [{'type': 'powerRequired'}, {'type': 'status', 'step': 3}]
        if error:                                   # the power button was asked for, then nothing came (the PS5's 5 minutes)
            lines = [{'type': 'powerRequired'}, {'type': 'error', 'message': error}]
        else:
            metadata(Path(opts['output']) / 'Transfer-Metadata' / 'metadata.db', rows)
            lines.append({'type': 'entries', 'entries': [{'id': 9, 'owner': o, 'title': t, 'kind': 'save'} for (o, t) in rows], 'users': []})
        self.stdout = iter([json.dumps(x) + '\n' for x in lines])

    def wait(self, *a):
        return 0

    def poll(self):
        return 0


def main():
    names = ('save05.dat', 'save06.dat', 'save07.dat', 'save08.dat')
    if not all((SAVES / n).is_file() for n in names):
        check(False, 'the save copies engine\\testdata\\vehicles\\save05-08.dat are there (untracked test data)')
        return
    S05, S06, S07, S08 = ((SAVES / n).read_bytes() for n in names)
    tmp = Path(tempfile.mkdtemp(prefix='axo-mysaves-test-'))
    srv = None
    saved_attrs = {k: getattr(app, k) for k in ('DATA', 'SWAP_LIB', 'FRIENDS', 'FRIEND_SENT', 'FRIEND_BACKUPS', 'SWAP_LABELS', 'HISTORY_FILE',
                                                 'CFG', 'AXO_TOKEN', 'documents_dir', 'lock_save', 'run_tool', 'spawn', 'svc', 'need_key',
                                                 'relay', 'prefix_path', 'known_users', 'job_upload', 'open_folder')}
    try:
        app.DATA = tmp / 'data'
        app.SWAP_LIB = app.DATA / 'swaplib'
        app.FRIENDS = app.DATA / 'friends'
        app.FRIEND_SENT, app.FRIEND_BACKUPS = app.FRIENDS / 'sent.json', app.FRIENDS / 'backups'
        app.SWAP_LABELS, app.HISTORY_FILE = app.DATA / 'swap_labels.json', app.DATA / 'history.jsonl'
        app.CFG, app.AXO_TOKEN = {}, ''
        docs = tmp / 'docs'
        app.documents_dir = lambda: docs
        locks, imports, uploads = [], [], []

        def lock_save(z, account, out, tree_):
            with zipfile.ZipFile(z) as zf:
                game = [n for n in zf.namelist() if n.split('/')[-1] in ('memory.dat',) or n.split('/')[-1].startswith('SARC')]
                data = zf.read(game[0])
            locks.append((Path(out).name, account))
            Path(out).write_bytes(lock(account, data))
            return str(out)
        app.lock_save = lock_save

        def run_tool(args, timeout=120):
            assert list(args[:2]) == ['poc.dt_local_saves', 'import'], args
            lib, slot, src = Path(args[2]), args[4], Path(args[5])
            user = app.STATE['user']['id']
            imports.append(slot)
            shutil.copyfile(src, lib / 'Saves' / user / app.STATE['title'] / slot)
            return ''
        app.run_tool = run_tool
        app.svc = lambda: types.SimpleNamespace(reachable=lambda: True)
        app.need_key = lambda keys_only=False: None
        app.relay = lambda: types.SimpleNamespace(port=1)
        app.prefix_path = lambda: tmp / 'pairing.bin'
        app.known_users = lambda: None
        app.job_upload = lambda: uploads.append(app.STATE['session'])
        app.open_folder = lambda d: None
        ps5 = {'rows': {}, 'error': None}
        app.spawn = lambda args, env=None, stdin_text=None: Worker(args, ps5['rows'], ps5['error'])
        app.STATE.update(console=dict(CONSOLE), paired=True, session=None, slots=[], user=None, entryId=None, title=None, accounts=[],
                         readyToUpload=False, libedit=None, exportDir=None)
        mp = app.money_policy()

        # ------------------------------------------------------------------------------------------------ A: the list
        print('A. the list', flush=True)
        d1 = download('20261218-090000', U1, ACC1, 'VicePlayer', {A1: (S05, 'The End of the Road', T0 - 60), A2: (S06, 'Hot Pursuit', T0 - 86400)}, T0)
        d2 = download('20261218-091500', U2, ACC2, 'SecondUser', {A1: (S08, 'Starting Over', T0 - 30)}, T0 + 10)
        before = {d.name: tree(d) for d in (d1, d2)}
        L = mysaves.listing(app)
        k1 = next((k for k in L['kept'] if k['id'] == '%s/%s' % (HOST, d1.name)), None)
        k2 = next((k for k in L['kept'] if k['id'] == '%s/%s' % (HOST, d2.name)), None)
        check(len(L['kept']) == 2 and k1 and k2 and L['here'] == HOST, 'A two downloads, two kept saves of this PS5', [k['id'] for k in L['kept']])
        check(k1 and k1['main']['name'] == 'The End of the Road' and k1['main']['file'] == A1 and k1['main']['character'] == 'lucia'
              and k1['main']['progress'] == 36.4 and k1['account'] == 'VicePlayer' and k1['ps5'] == 'PS5 test' and k1['here'] is True,
              'A the kept save says its newest save (the game\'s name), Lucia, 36.4 %, whose and which PS5', k1 and {k: k1[k] for k in ('main', 'account', 'ps5')})
        check(k2 and k2['main']['character'] == 'jason' and k1['downloaded'] == mysaves._name_time(d1.name) and k1['edited'] is None and k1['sent'] is None
              and [v['kind'] for v in k1['versions']] == ['download'] and k1['newest'] and k2['newest'],
              'A when it was downloaded, not edited yet, one version, the newest download of each user', k1 and k1['versions'])
        hv = mysaves.home_view(app)
        ps = app.public_state()
        check(hv == {'n': 2, 'chain': '%s/%s' % (HOST, d2.name), 'name': 'Starting Over', 'file': A1, 'account': 'SecondUser', 'downloaded': mysaves._name_time(d2.name)}
              and ps['mySavesHome'] == hv and ps['mySaves'] is None, 'A state.mySavesHome: the Download page\'s card names the newest kept save (no request of the page)', hv)
        app.STATE['console'] = None
        none1 = mysaves.home_view(app)
        app.STATE['console'] = dict(CONSOLE)

        # ------------------------------------------------------------------------------------------------ B: Edit again
        print('B. Edit again', flush=True)
        mysaves.job_open(app, chain=k1['id'], mode='edit')
        w1 = Path(app.STATE['session'])
        m = json.loads((w1 / mysaves.MARK).read_text('utf-8'))
        check(mysaves.WORK_RE.fullmatch(w1.name) and w1.parent == d1.parent and m['root'] == d1.name and m['from'] == d1.name and m['ps5Saved0'] == T0,
              'B a working copy beside the download (<time>-my), marked with where it came from and the PS5\'s save time', (w1.name, m))
        check(app.STATE['user'] == {'id': U1, 'name': 'VicePlayer'} and app.STATE['title'] == TITLE and app.STATE['entryId'] == 57
              and [s['file'] for s in app.STATE['slots']] == [A1, A2] and app.STATE['readyToUpload'] is False and not any(s['modified'] for s in app.STATE['slots']),
              'B it is the page\'s session now: the same user, game and entry, both saves, nothing prepared', [s['file'] for s in app.STATE['slots']])
        check((w1 / 'dec' / A1 / 'SARC0001').read_bytes() == S05 and (w1 / 'dec' / A2 / 'SARC0002').read_bytes() == S06
              and tree(w1 / 'lib' / 'Saves') == tree(d1 / 'lib' / 'Saves') and tree(w1 / 'orig') == tree(d1 / 'lib' / 'Saves' / U1 / TITLE),
              'B its saves and its transfer library are the download\'s, its orig\\ is that library')
        check(tree(d1) == before[d1.name] and app.uploaded() is False and app.download_old() is False and not (w1.parent.parent / 'mysaves-new').exists(),
              'B the download is not written; the copy is no old upload; no half copy left')
        check(not app.public_state()['mySaves']['cleared'] and app.public_state()['mySaves']['work'] is True, 'B state.mySaves: a copy, not cleared for an Upload')
        check(none1 is None and mysaves.home_view(app) is None, 'B no card with no PS5 chosen, nor with a session open (the edit page)')

        # ------------------------------------------------------------------------------------------------ C: edits stack
        print('C. edits stack', flush=True)
        sa = next(s for s in app.STATE['slots'] if s['file'] == A1)
        cash = next(i for i in sa['items'] if i['kind'] == 'cash' and i['inv'] == 0)
        ammo = next(i for i in sa['items'] if i['kind'] == 'ammo' and i['inv'] == 0 and i['idx'] == 372)
        ch1 = [{k: cash[k] for k in ('inv', 'idx', 'value')} | {'newValue': 15000}]
        app.job_patch(A1, ch1)
        val = lambda data, it: next(i['value'] for i in app.scan_save(data, mp)['items'] if (i['kind'], i['inv'], i['idx']) == (it['kind'], it['inv'], it['idx']))
        acc_, sent1 = unlock((w1 / 'lib' / 'Saves' / U1 / TITLE / A1).read_bytes())
        check(sa['modified'] and acc_ == ACC1 and val(sent1, cash) == 15000 and val(sent1, ammo) == 96 and locks[-1] == (A1, ACC1),
              'C edit 1 (cash 20,000 -> 15,000): prepared in the copy, locked for the save\'s own account', (acc_, val(sent1, cash), locks[-1:]))
        L = mysaves.listing(app)
        k1 = next(k for k in L['kept'] if k['id'] == '%s/%s' % (HOST, d1.name))
        check(k1['latest'] == '%s/%s' % (HOST, w1.name) and k1['edited'] and k1['open'] and [v['kind'] for v in k1['versions']] == ['download', 'edit']
              and k1['versions'][1]['kinds'] == ['cash'] and k1['versions'][1]['open'], 'C the list: last edited now, 2 versions, the copy is open', k1['versions'])
        mysaves.job_open(app, chain=k1['id'], mode='edit')
        w2 = Path(app.STATE['session'])
        g2 = (w2 / 'dec' / A1 / 'SARC0001').read_bytes()
        sa = next(s for s in app.STATE['slots'] if s['file'] == A1)
        check(w2 != w1 and json.loads((w2 / mysaves.MARK).read_text('utf-8'))['from'] == w1.name and g2 == sent1 and val(g2, cash) == 15000
              and next(i for i in sa['items'] if i['kind'] == 'cash' and i['inv'] == 0)['value'] == 15000 and not sa['modified'],
              'C Edit again: a new copy of the last version: it starts with 15,000 cash (no download, nothing prepared yet)', w2.name)
        ch2 = [{k: ammo[k] for k in ('inv', 'idx', 'value')} | {'newValue': 100}]
        app.job_patch(A1, ch2)
        acc_, sent2 = unlock((w2 / 'lib' / 'Saves' / U1 / TITLE / A1).read_bytes())
        check(val(sent2, cash) == 15000 and val(sent2, ammo) == 100 and acc_ == ACC1,
              'C edit 2 (ammo 96 -> 100) builds on edit 1: what Upload sends holds both', (val(sent2, cash), val(sent2, ammo)))
        check(unlock((w2 / 'lib' / 'Saves' / U1 / TITLE / A2).read_bytes())[1] == S06 and unlock((w1 / 'lib' / 'Saves' / U1 / TITLE / A1).read_bytes())[1] == sent1,
              'C the other save goes up as downloaded, and the older copy still holds edit 1 alone')

        # ------------------------------------------------------------------------------------------------ D: versions, Go back
        print('D. versions and Go back', flush=True)
        L = mysaves.listing(app)
        k1 = next(k for k in L['kept'] if k['id'] == '%s/%s' % (HOST, d1.name))
        check([v['id'].split('/')[1] for v in k1['versions']] == [d1.name, w1.name, w2.name] and [v['kinds'] for v in k1['versions']] == [[], ['cash'], ['ammo']],
              'D three versions: as downloaded, edit 1 (cash), edit 2 (ammo)', k1['versions'])
        tw2 = tree(w2)
        mysaves.job_open(app, version='%s/%s' % (HOST, w1.name), mode='edit')
        w3 = Path(app.STATE['session'])
        g3 = (w3 / 'dec' / A1 / 'SARC0001').read_bytes()
        check(w3 not in (w1, w2) and g3 == sent1 and val(g3, ammo) == 96 and val(g3, cash) == 15000 and tree(w2) == tw2,
              'D Go back to edit 1: a new copy holds edit 1 alone; edit 2 is still there, unchanged')
        n0 = len(list(d1.parent.iterdir()))
        mysaves.job_open(app, chain=k1['id'], mode='edit')
        check(Path(app.STATE['session']) == w3 and len(list(d1.parent.iterdir())) == n0, 'D Edit again on a copy with nothing in it yet opens that one again (no new copy)')
        L = mysaves.listing(app)
        k1 = next(k for k in L['kept'] if k['id'] == '%s/%s' % (HOST, d1.name))
        check([v['id'].split('/')[1] for v in k1['versions']] == [d1.name, w1.name, w2.name, w3.name] and k1['versions'][-1]['open'] and L['open'] == '%s/%s' % (HOST, w3.name),
              'D the list: the open copy with nothing in it is shown (open), as the newest')

        # ------------------------------------------------------------------------------------------------ E: Send to my PS5
        print('E. Send to my PS5: the PS5 check', flush=True)
        mysaves.job_open(app, chain=k1['id'], mode='send')
        sa = {s['file']: s for s in app.STATE['slots']}
        check(Path(app.STATE['session']) == w3 and app.STATE['readyToUpload'] is True and sa[A1]['modified'] and sa[A1]['changes'] == [{'kind': 'mysaves', 'from': 0, 'to': 1}]
              and not sa[A2]['modified'], 'E Send: ready to upload; the save that differs from the download is named, the other not')

        def refused():
            try:
                mysaves.gate(app)
                return None
            except app.Fail as e:
                return e.code
        check(refused() == 'mysaves_check', 'E no check yet: Upload refused (mysaves_check)')
        srv = ThreadingHTTPServer(('127.0.0.1', 0), app.H)
        port = srv.server_address[1]
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        op = urllib.request.build_opener(urllib.request.ProxyHandler({}))

        def post(path, body):
            req = urllib.request.Request('http://127.0.0.1:%d%s' % (port, path), data=json.dumps(body).encode(), headers={'Content-Type': 'application/json'})
            try:
                with op.open(req, timeout=120) as f:
                    return f.status, json.loads(f.read())
            except urllib.error.HTTPError as e:
                return e.code, json.loads(e.read() or b'{}')

        def wait_job():
            end = time.time() + 120
            while app.JOB['status'] == 'running' and time.time() < end:
                time.sleep(0.05)
            return app.JOB['status'], app.JOB.get('error') or {}
        n_up = len(uploads)
        code, res = post('/api/upload', {})
        check(code == 409 and res.get('error') == 'mysaves_check' and len(uploads) == n_up, 'E /api/upload refuses it before any job starts', (code, res))
        ps5['rows'] = {(U1, TITLE): T0 + 7200}                     # played two hours after the download
        code, res = post('/api/mysaves_check', {})
        st, err = wait_job()
        ms = app.public_state()['mySaves']
        check(code == 200 and st == 'done' and ms['check']['verdict'] == 'newer' and ms['check']['ps5Saved'] == T0 + 7200 and ms['check']['base'] == T0
              and not ms['cleared'] and refused() == 'mysaves_check', 'E the PS5 is newer than the copy: said (its time) and Upload stays refused', (st, err, ms))
        code, res = post('/api/upload', {})
        check(code == 409 and res.get('error') == 'mysaves_check' and len(uploads) == n_up, 'E ...also through /api/upload')
        code, res = post('/api/mysaves_anyway', {})
        check(code == 200 and res['cleared'] and res['anyway'] and refused() is None, 'E Send anyway (for that check): Upload allowed', res)
        code, res = post('/api/upload', {})
        st, err = wait_job()
        check(code == 200 and st == 'done' and uploads[n_up:] == [str(w3)], 'E ...and /api/upload starts the same job_upload as ever', (code, res, st, err))
        ps5['rows'] = {(U1, TITLE): T0 + 60}                       # nothing played since the download (the clocks 1 min apart)
        mysaves.job_check(app)
        ms = app.public_state()['mySaves']
        check(ms['check']['verdict'] == 'same' and ms['cleared'] and not ms['anyway'] and refused() is None, 'E the PS5 has nothing newer: allowed (a new check drops Send anyway)', ms)
        ps5['rows'] = {('1e3b5408', TITLE): T0 + 9999}             # this user has no GTA VI save on the PS5 now (deleted it)
        mysaves.job_check(app)
        check(app.public_state()['mySaves']['check']['verdict'] == 'none' and refused() is None, 'E no GTA VI save of this user on the PS5: allowed')
        m = json.loads((w3 / mysaves.MARK).read_text('utf-8'))
        m['check']['at'] -= 31 * 60
        (w3 / mysaves.MARK).write_text(json.dumps(m), 'utf-8')
        check(refused() == 'mysaves_check', 'E a check older than 30 minutes no longer counts')
        ps5['error'] = 'TimeoutError: timed out'
        try:
            mysaves.job_check(app)
            code = None
        except app.Fail as e:
            code = e.code
        ms = app.public_state()['mySaves']
        check(code == 'power_timeout' and ms['check']['verdict'] == 'failed' and refused() == 'mysaves_check', 'E a check that could not read the PS5: said, Upload refused', (code, ms))
        mysaves.anyway(app)
        check(refused() is None, 'E ...until Send anyway')
        ps5['error'] = None
        (w3 / 'uploaded').touch()
        os.utime(w3 / 'uploaded', (T0 + 3600, T0 + 3600))           # the copy went up an hour after the download
        ps5['rows'] = {(U1, TITLE): T0 + 3600 + 60}
        mysaves.job_check(app)
        same = app.public_state()['mySaves']['check']
        ps5['rows'] = {(U1, TITLE): T0 + 3600 + 900}
        mysaves.job_check(app)
        newer = app.public_state()['mySaves']['check']
        check(same['verdict'] == 'same' and same['base'] == T0 + 3600 and newer['verdict'] == 'newer',
              'E after an Upload of the copy, the PS5 holds it: newer means played after that Upload', (same, newer))
        (w3 / 'uploaded').unlink()
        slots0 = app.STATE['slots']
        app.STATE.update(session=str(d2), slots=[{'file': A1, 'modified': True, 'changes': [], 'items': []}], readyToUpload=True, user={'id': U2, 'name': 'SecondUser'})
        n_up = len(uploads)
        code, res = post('/api/upload', {})
        wait_job()
        check(code == 200 and uploads[n_up:] == [str(d2)] and app.public_state()['mySaves'] is None, 'E a download that is no copy: Upload as before (no check asked)', (code, res))
        app.STATE.update(session=str(w3), slots=slots0, readyToUpload=True, user={'id': U1, 'name': 'VicePlayer'})

        # ------------------------------------------------------------------------------------------------ F: files, profiles
        print('F. Save to a file, Open a save file, Keep as profile', flush=True)
        r = mysaves.export(app, {'version': '%s/%s' % (HOST, w2.name), 'slot': A1})
        z = docs / 'GTA VI Saves' / mysaves.SHARED / r['name']
        with zipfile.ZipFile(z) as zf:
            card, inside = json.loads(zf.read(mysaves.CARD)), zf.read('save/SARC0001')
            names_in = sorted(zf.namelist())
        check(inside == sent2 and card['from'] == 'VicePlayer' and card['name'] == 'The End of the Road' and card['sha256'] == hashlib.sha256(sent2).hexdigest()
              and names_in == [mysaves.CARD, 'save/SARC0001'], 'F Save to a file: one ZIP, the game file of that version (no sce_sys) and its card', (names_in, card))
        mysaves.job_file(app, str(z))
        tops = [d for d in app.SWAP_LIB.iterdir() if d.is_dir() and not d.name.startswith('.')]
        got = [f for d in tops for f in d.rglob('SARC*')]
        came = json.loads((tops[0] / mysaves.FROM_MARK).read_text('utf-8')) if tops else {}
        check(len(got) == 1 and got[0].read_bytes() == sent2 and came.get('ok') is True and came.get('from') == 'VicePlayer',
              'F Open a save file: the save comes back byte for byte (Save Swap\'s Add a folder), and whose it was', (got, came))
        L = mysaves.listing(app)
        f1 = L['files'][0] if L['files'] else {}
        check(len(L['files']) == 1 and f1.get('who') == 'VicePlayer' and f1.get('source') and any(s['id'] == f1['source'] for s in app.swap_sources()),
              'F the list: Opened files names it, with an id Save Swap knows', L['files'])
        try:
            mysaves.make_profile(app, {'version': '%s/%s' % (HOST, w2.name), 'slot': A1, 'name': '   '})
            code = None
        except app.Fail as e:
            code = e.code
        check(code == 'mysaves_name', 'F Keep as profile needs a name', code)
        p = mysaves.make_profile(app, {'version': '%s/%s' % (HOST, w2.name), 'slot': A1, 'name': '100% save'})
        pf = list((docs / 'GTA VI Saves' / p['id']).rglob('SARC0001'))
        L = mysaves.listing(app)
        pr = next((x for x in L['profiles'] if x['id'] == p['id']), {})
        check(len(pf) == 1 and pf[0].read_bytes() == sent2 and pr.get('label') == '100% save' and pr.get('character') == 'lucia'
              and any(s['id'] == pr.get('source') and s['path'] == str(pf[0]) for s in app.swap_sources()),
              'F Keep as profile: its own folder in Documents\\GTA VI Saves, the same bytes; My saves and Save Swap list it', (p, pr))

        # ------------------------------------------------------------------------------------------------ G: another account
        print('G. another account\'s save goes in through Save Swap', flush=True)
        mysaves.job_open(app, chain='%s/%s' % (HOST, d2.name), mode='edit')
        w4 = Path(app.STATE['session'])
        nb, nl = len(app._safe_rows()), len(locks)
        app.job_swap(f1['source'], A1)
        acc_, put = unlock((w4 / 'lib' / 'Saves' / U2 / TITLE / A1).read_bytes())
        mod_sfo = app.sfo_fields(w4 / 'mod' / A1 / 'sce_sys' / 'param.sfo')
        kept_rows = [r for r in app._safe_rows() if r['userId'] == U2]
        same = lambda x: money.stamp_saved(x, 1800000000)[0]          # Prepare stamps the saved-at time: the rest byte for byte
        check(acc_ == ACC2 and locks[nl:] == [(A1, ACC2)] and mod_sfo['_account'] == ACC2 and same(put) == same(app._repad(sent2)[0]) and put != S08,
              'G the save of VicePlayer goes into SecondUser\'s save locked for SecondUser\'s account, which keeps its own param.sfo', (acc_, locks[nl:], mod_sfo['_account']))
        check(len(app._safe_rows()) == nb + 1 and kept_rows and kept_rows[0]['sha'] == hashlib.sha256(S08).hexdigest(),
              'G SecondUser\'s own save is kept first (safe swap)', len(kept_rows))
        check(tree(d1) == before[d1.name] and tree(d2) == before[d2.name], 'G neither download was written by any of it (A-G)')

        # ------------------------------------------------------------------------------------------------ H: the hooks
        print('H. the hooks', flush=True)
        where = [s['where'] for s in app.swap_sources()]
        check(not any(mysaves.WORK_RE.fullmatch(w or '') for w in where) and d1.name in where and d2.name in where,
              'H Save Swap\'s list leaves the working copies out (the downloads stay)', where)
        check([n for n, *_ in app._tz_sessions(app.DATA / 'consoles' / HOST)] == [d1.name, d2.name], 'H the PS5 time-zone guess reads downloads only')
        cur = app.STATE['session']
        app.STATE.update(session=None, slots=[])
        app.restore_session()
        check(app.STATE['session'] is None, 'H restore_session does not open a working copy as a download')
        app.STATE.update(session=cur)
        try:
            mysaves.api(app, '/api/mysaves_file', {'path': str(z)}, handler=object.__new__(app.PH))
            code = None
        except app.Fail as e:
            code = e.code
        check(code == 'phone_pc_only', 'H the phone may not open the PC\'s file window', code)
        bad = download('20261218-093000', U1, ACC1, 'VicePlayer', {A1: (S07, 'Broken', T0 - 10)}, T0)
        (bad / 'lib' / 'Saves' / U1 / TITLE / A1).write_bytes(lock(ACC1, S07 + b'x'))     # a library file no finished Prepare made
        n0 = len(list(bad.parent.iterdir()))
        try:
            mysaves.job_open(app, chain='%s/%s' % (HOST, bad.name), mode='edit')
            code = None
        except app.Fail as e:
            code = e.code
        check(code == 'mysaves_unfinished' and len(list(bad.parent.iterdir())) == n0 and not (bad.parent.parent / 'mysaves-new').exists(),
              'H a version with an unfinished change is refused; no copy, no half copy', code)
        other = dict(CONSOLE, hostId='ffeeddccbbaa')
        app.STATE['console'] = other
        try:
            mysaves.job_open(app, chain=k1['id'], mode='send')
            code = None
        except app.Fail as e:
            code = e.code
        app.STATE['console'] = dict(CONSOLE)
        check(code == 'mysaves_ps5', 'H a kept save of another PS5 is sent only with that PS5 (2.1.11: Edit again needs no PS5, section N)', code)
        for bad_id in ('../x/20261218-090000', '%s/../../x' % HOST, '%s/20261218-090000-x' % HOST, 'C:/x/20261218-090000'):
            try:
                mysaves._resolve(app, bad_id)
                code = None
            except app.Fail as e:
                code = e.code
            if code != 'save_stale_item':
                break
        check(code == 'save_stale_item', 'H a version id only names a session folder inside the data folder', bad_id)

        # ------------------------------------------------------------------------------------------------ S: Skip the check
        print('S. Skip the check (2.1.10)', flush=True)
        # a kept save with no check yet (d1's has section E's checks; its last one found the PS5 newer, so it offers no Skip now)
        dS = download('20261218-100000', U1, ACC1, 'VicePlayer', {A1: (S05, 'The End of the Road', T0 - 60), A2: (S06, 'Hot Pursuit', T0 - 86400)}, T0)
        kS = '%s/%s' % (HOST, dS.name)
        mysaves.job_open(app, chain=kS, mode='send')               # a copy with nothing in it, no check yet
        wS = Path(app.STATE['session'])
        mark = lambda: json.loads((wS / mysaves.MARK).read_text('utf-8'))
        but_mark = lambda p: {k: v for k, v in tree(p).items() if k != mysaves.MARK}
        spawned, spawn0 = [], app.spawn
        app.spawn = lambda args, env=None, stdin_text=None: (spawned.append(args[0]), spawn0(args, env, stdin_text))[1]
        # re-check of 002dcf8: d1's kept save, another download of the same PS5 user, still has section E's newer check (PS5 time
        # T0 + 4500, no Upload of that user since): no Skip on this one either. Then an Upload of that user after that check (d1's
        # copy w3 goes up) lets it go: the rest of S runs from there
        msx, kx = app.public_state()['mySaves'], getattr(mysaves, '_newer_known', None)
        code, res = post('/api/mysaves_skip', {k: msx.get(k) for k in ('copy', 'base')})
        check(msx.get('canSkip') is False and code == 409 and res.get('error') == 'mysaves_check' and 'check' not in mark()
              and kx and kx(app, wS, mark(), T0, None) == 'check',
              'S another kept save of the same PS5 user found the PS5 newer (section E), no Upload of the user since: no Skip here either', (msx, code, res))
        (w3 / 'uploaded').touch()
        check(app.public_state()['mySaves'].get('canSkip') is True and kx and kx(app, wS, mark(), T0, None) == '',
              'S ...after an Upload of that user (d1\'s copy w3 went up after that check): Skip offered')
        m0, ms = mark(), app.public_state()['mySaves']
        check(Path(app.STATE['session']) == wS and 'check' not in m0 and 'anyway' not in m0 and app.STATE['readyToUpload'] is True and refused() == 'mysaves_check'
              and ms['cleared'] is False and ms.get('canSkip') is True and ms.get('base') == T0 and ms.get('skipped') is False,
              'S a copy to send with no check: Upload refused; Skip offered, for the download\'s PS5 time (state.mySaves base, canSkip)', ms)
        # 2026-12-24 the page's question names the moment by this PC's clock: the download (got), or the kept save's last Upload (sent)
        check(ms.get('got') == int(time.mktime(time.strptime(m0['root'][:15], '%Y%m%d-%H%M%S'))) and ms.get('sent') is None,
              'S ...and the moment for the question: when this save was downloaded (got, this PC\'s clock), never sent', (m0.get('root'), ms))
        t_wS, t_dS, slots0, n_up, n_hist = but_mark(wS), tree(dS), json.dumps(app.STATE['slots'], sort_keys=True), len(uploads), len(app.read_history())
        sk = {'copy': ms.get('copy'), 'base': ms.get('base')}          # what the page sends back: this copy and the time it shows
        sb = lambda: {k: (app.public_state()['mySaves'] or {}).get(k) for k in ('copy', 'base')}
        code, res = post('/api/mysaves_skip', sk)
        m1 = mark()
        c1, a1 = m1.get('check') or {}, m1.get('anyway') or {}
        check(code == 200 and res.get('cleared') is True and res.get('skipped') is True and res.get('anyway') is False and refused() is None
              and c1.get('verdict') == 'skipped' and c1.get('base') == T0 and c1.get('ps5Saved') is None and 0 <= time.time() - c1['at'] < 5
              and a1 == {'at': c1['at'], 'for': c1['at'], 'skip': True}, 'S /api/mysaves_skip with no check: cleared, as Send anyway after a check (skipped, Send anyway given for it)', (code, res, m1))
        check(not spawned and but_mark(wS) == t_wS and tree(dS) == t_dS and json.dumps(app.STATE['slots'], sort_keys=True) == slots0 and app.STATE['readyToUpload'] is True
              and len(uploads) == n_up and len(app.read_history()) == n_hist and {k: v for k, v in m1.items() if k not in ('check', 'anyway')} == m0,
              'S nothing else changes: no PS5 read, no upload, no History line yet; the copy\'s files, the download and the rest of mysaves.json as they were', spawned)
        check(any('skipped by the user' in x['m'] and '%s' % time.strftime('%Y-%m-%d %H:%M', time.localtime(T0)) in x['m'] for x in app.JOB['log'][-3:]),
              'S the job log says the check was skipped by the user, and for which time', app.JOB['log'][-2:])
        code, res = post('/api/mysaves_skip', sk)
        check(code == 409 and res.get('error') == 'mysaves_check' and mark() == m1, 'S a second Skip (the check already answered): refused, nothing written', (code, res))
        code, res = post('/api/upload', {})
        st, err = wait_job()
        check(code == 200 and st == 'done' and uploads[n_up:] == [str(wS)], 'S /api/upload: the same job_upload as ever', (code, res, st, err))
        app.record_history(wS, dict(CONSOLE))
        h1 = app.read_history()[0]
        check(h1.get('mySaves') == 'checkSkipped' and h1.get('session') == wS.name, 'S the upload\'s History line says the check was skipped (mySaves)', h1)
        m = mark()
        if isinstance(m.get('check'), dict):
            m['check']['at'] -= 31 * 60
        (wS / mysaves.MARK).write_text(json.dumps(m), 'utf-8')
        ms = app.public_state()['mySaves']
        check(refused() == 'mysaves_check' and ms.get('canSkip') is True and not ms.get('skipped'), 'S a skip counts 30 minutes, as a check (then Skip is offered again)', ms)
        up = wS / 'uploaded'                                        # this copy went up 15 minutes after its download's PS5 time
        had = up.exists()
        if not had:
            up.touch()
            os.utime(up, (T0 + 900, T0 + 900))
            mU = app.public_state()['mySaves']
            up.unlink()
        check(not had and mU.get('sent') == T0 + 900 and mU.get('base') == T0 + 900 and mU.get('canSkip') is True and app.public_state()['mySaves'] == ms,
              'S ...and once it went up, the question is about that Upload (sent, and base the same)', (had, ms))
        ps5['rows'] = {(U1, TITLE): T0 + 7200}                     # played two hours after the download: a check finds it
        mysaves.job_check(app)
        m2, ms = mark(), app.public_state()['mySaves']
        check(m2['check']['verdict'] == 'newer' and 'anyway' not in m2 and ms.get('canSkip') is False and 'skipped' in ms and not ms['skipped'] and refused() == 'mysaves_check',
              'S a real check replaces the skip (its Send anyway goes); newer: no Skip offered', ms)
        code, res = post('/api/mysaves_skip', sb())
        check(code == 409 and res.get('error') == 'mysaves_check' and mark() == m2, 'S the PS5 found newer: Skip refused, nothing written (Send anyway on the newer page names it)', (code, res))
        m2['check']['at'] -= 31 * 60
        (wS / mysaves.MARK).write_text(json.dumps(m2), 'utf-8')
        code, res = post('/api/mysaves_skip', sb())
        check(code == 409 and res.get('error') == 'mysaves_check' and app.public_state()['mySaves'].get('canSkip') is False and mark() == m2, 'S ...also after 30 minutes: this copy\'s last check found the PS5 newer', (code, res))
        ps5['error'] = 'TimeoutError: timed out'
        try:
            mysaves.job_check(app)
        except app.Fail:
            pass
        ps5['error'] = None
        m3 = mark()
        code, res = post('/api/mysaves_skip', sb())
        check(m3['check']['verdict'] == 'failed' and code == 409 and res.get('error') == 'mysaves_check' and mark() == m3, 'S a check that failed (on its page: Send anyway, Try again): no Skip', (code, res))
        ps5['rows'] = {(U1, TITLE): T0 + 60}
        mysaves.job_check(app)
        m4 = mark()
        code, res = post('/api/mysaves_skip', sk)
        check(m4['check']['verdict'] == 'same' and code == 409 and res.get('error') == 'mysaves_check' and mark() == m4 and getattr(mysaves, 'history_note', lambda s: None)(wS) == {} and refused() is None,
              'S a check that found nothing newer: cleared as ever, no Skip; its History line says nothing of a skip', (code, res))
        app.record_history(wS, dict(CONSOLE))
        check('mySaves' not in app.read_history()[0], 'S ...nor does the History line of an upload after a real check', app.read_history()[0])
        cur = app.STATE['session']
        app.STATE.update(session=str(dS))
        code, res = post('/api/mysaves_skip', {})
        app.record_history(dS, dict(CONSOLE))
        check(code == 409 and res.get('error') == 'bad_request' and 'mySaves' not in app.read_history()[0] and tree(dS) == t_dS,
              'S a download that is no copy: no Skip (nothing written there), its History line as before', (code, res))
        app.STATE.update(session=cur)

        # S, review of 2.1.10: what this PC already knows of newer progress on the PS5 blocks Skip for the whole kept save
        known = getattr(mysaves, '_newer_known', None)
        mark_of = lambda p: json.loads((p / mysaves.MARK).read_text('utf-8'))
        mysaves.job_open(app, chain=kS, mode='send')          # Send to my PS5 again: the same copy, opened without its check
        m5, ms = mark(), app.public_state()['mySaves']
        code, res = post('/api/mysaves_skip', sb())
        check(Path(app.STATE['session']) == wS and 'check' not in m5 and ms.get('canSkip') is False and code == 409 and res.get('error') == 'mysaves_check'
              and refused() == 'mysaves_check' and mark() == m5 and known and known(app, wS, m5, T0, None) == 'check',
              'S review: the PS5 found newer, then Send to my PS5 again (the copy opens again without its check): no Skip, refused', (ms, code, res))
        mysaves.job_open(app, version='%s/%s' % (HOST, dS.name), mode='send')     # Go back to the download: a new copy, no check
        w5 = Path(app.STATE['session'])
        m6, ms = mark_of(w5), app.public_state()['mySaves']
        code, res = post('/api/mysaves_skip', sb())
        check(w5 != wS and 'check' not in m6 and 'newer' not in m6 and ms.get('canSkip') is False and code == 409 and res.get('error') == 'mysaves_check'
              and refused() == 'mysaves_check' and mark_of(w5) == m6, 'S review: the PS5 found newer, then Go back (a new copy with no check): no Skip, refused', (ms, code, res))

        class NoTime(Worker):
            """The PS5 lists this user's GTA VI save but its save list has no time for it: verdict newer, no PS5 time."""
            def __init__(self, args, rows, error=None):
                super().__init__(args, rows, error)
                lines = [json.loads(x) for x in self.stdout]
                for x in lines:
                    if x.get('type') == 'entries':
                        x['entries'].append({'id': 10, 'owner': U1, 'title': TITLE, 'kind': 'save'})
                self.stdout = iter([json.dumps(x) + '\n' for x in lines])
        dN = download('20261219-080000', U1, ACC1, 'VicePlayer', {A1: (S07, 'Later', T0 + 90000 - 60)}, T0 + 90000)    # a kept save with no check yet
        mysaves.job_open(app, chain='%s/%s' % (HOST, dN.name), mode='send')
        wN, sp = Path(app.STATE['session']), app.spawn
        app.spawn = lambda args, env=None, stdin_text=None: NoTime(args, {('1e3b5408', 'PPSA06016'): T0}, None)
        try:
            mysaves.job_check(app)
        finally:
            app.spawn = sp
        mN = mark_of(wN)
        mN['check']['at'] -= 31 * 60
        (wN / mysaves.MARK).write_text(json.dumps(mN), 'utf-8')
        ms = app.public_state()['mySaves']
        code, res = post('/api/mysaves_skip', sb())
        check(mN['check']['verdict'] == 'newer' and mN['check']['ps5Saved'] is None and ms.get('canSkip') is False and code == 409 and res.get('error') == 'mysaves_check'
              and refused() == 'mysaves_check' and mark_of(wN) == mN, 'S review: the PS5 found newer with no time of its own, 31 minutes later: no Skip, refused', (mN['check'], ms, code, res))
        dO = download('20261217-090000', U1, ACC1, 'VicePlayer', {A1: (S05, 'Old', T0 - 86400 - 60)}, T0 - 86400)       # older than d1 and dN
        mysaves.job_open(app, chain='%s/%s' % (HOST, dO.name), mode='send')
        wO = Path(app.STATE['session'])
        mO, ms = mark_of(wO), app.public_state()['mySaves']
        code, res = post('/api/mysaves_skip', sb())
        check(ms.get('base') == T0 - 86400 and 'check' not in mO and ms.get('canSkip') is False and code == 409 and res.get('error') == 'mysaves_check'
              and refused() == 'mysaves_check' and mark_of(wO) == mO and known and known(app, wO, mO, T0 - 86400, None) == 'download',
              'S review: an older download while this PC has a later one of the same PS5 user (its PS5 time is later): no Skip, refused', (ms, code, res))
        mysaves.job_open(app, chain='%s/%s' % (HOST, d2.name), mode='send')       # SecondUser: nothing known newer, Skip offered
        w6 = Path(app.STATE['session'])
        m7, ms, good = mark_of(w6), app.public_state()['mySaves'], sb()
        st0 = app.JOB['status']
        app.JOB['status'] = 'running'
        try:
            code5, res5 = post('/api/mysaves_skip', good)
        finally:
            app.JOB['status'] = st0
        same7 = mark_of(w6) == m7
        check(ms.get('canSkip') is True and code5 == 409 and res5.get('error') == 'busy' and same7 and refused() == 'mysaves_check',
              'S review: Skip while a task runs: refused (busy), nothing written', (ms, code5, res5))
        r6 = [post('/api/mysaves_skip', b) for b in (dict(good, copy='%s/%s' % (HOST, wS.name)), dict(good, base=(good.get('base') or 0) + 3600), {})]
        check(all(c == 409 and r.get('error') == 'mysaves_stale' for c, r in r6) and mark_of(w6) == m7 and refused() == 'mysaves_check',
              'S review: the page\'s copy or time is not this copy\'s now (a second window, an old phone page), or none sent: refused, nothing written', r6)
        code, res = post('/api/mysaves_skip', good)
        check(code == 200 and res.get('skipped') is True and refused() is None, 'S review: the same Skip with this copy and its time, no task running: taken', (code, res))
        # re-check of 002dcf8: two downloads of one PS5 user at the same PS5 time; a check of one finds the PS5 newer
        U3 = 'aa11bb22'
        e1 = download('20261219-090000', U3, ACC1, 'ThirdUser', {A1: (S05, 'A', T0 + 500 - 60)}, T0 + 500)
        e2 = download('20261219-091000', U3, ACC1, 'ThirdUser', {A1: (S05, 'A', T0 + 500 - 60)}, T0 + 500)
        mysaves.job_open(app, chain='%s/%s' % (HOST, e2.name), mode='send')
        we2 = Path(app.STATE['session'])
        ps5['rows'] = {(U3, TITLE): T0 + 9000}
        mysaves.job_check(app)
        v2 = mark_of(we2)['check']['verdict']
        mysaves.job_open(app, chain='%s/%s' % (HOST, e1.name), mode='send')
        we1 = Path(app.STATE['session'])
        me1, ms = mark_of(we1), app.public_state()['mySaves']
        code, res = post('/api/mysaves_skip', sb())
        check(v2 == 'newer' and ms.get('base') == T0 + 500 and ms.get('canSkip') is False and code == 409 and res.get('error') == 'mysaves_check'
              and refused() == 'mysaves_check' and mark_of(we1) == me1 and known and known(app, we1, me1, T0 + 500, None) == 'check',
              'S re-check: two downloads of one PS5 user at the same PS5 time, a check of one found the PS5 newer: no Skip on the other, refused', (v2, ms, code, res))
        (we2 / 'uploaded').touch()                                  # that user's copy went up after the check
        ms = app.public_state()['mySaves']
        code, res = post('/api/mysaves_skip', sb())
        check(ms.get('canSkip') is True and code == 200 and res.get('skipped') is True, 'S re-check: ...after an Upload of that user, Skip offered and taken again', (ms, code, res))
        app.spawn = spawn0

        # ------------------------------------------------------------------------------------------------ N: no PS5 (2.1.11)
        # the owner: "edit your save without needing to download it from the PlayStation ... or browse from the folders as well"
        print('N. Edit a save with no PS5 (2.1.11)', flush=True)
        con0, paired0, owner0 = app.STATE['console'], app.STATE['paired'], app.OWNER_BUILD
        try:
            app.STATE.update(console=None, paired=False)
            n_up = len(uploads)
            code0, res0 = post('/api/mysaves', {})
            code, res = post('/api/mysaves_open', {'chain': '%s/%s' % (HOST, d2.name), 'mode': 'edit'})
            st_, err_ = wait_job()
            wn = Path(app.STATE['session'])
            mn = json.loads((wn / mysaves.MARK).read_text('utf-8'))
            check(code0 == 200 and any(k['id'] == '%s/%s' % (HOST, d2.name) for k in res0.get('kept') or []) and code == 200 and st_ == 'done'
                  and mn.get('root') == d2.name and mn.get('mode') == 'edit' and app.STATE['user']['id'] == U2,
                  'N no PS5 chosen: My saves lists the kept saves, and Edit again opens one (a copy of SecondUser\'s download)', (code0, code, res, st_, err_))
            sa = next(s for s in app.STATE['slots'] if s['file'] == A1)
            cash = next(i for i in sa['items'] if i['kind'] == 'cash' and i['inv'] == 0)
            want = cash['value'] - 1 if cash['value'] > 0 else 1
            code, res = post('/api/patch', {'slot': A1, 'changes': [{k: cash[k] for k in ('inv', 'idx', 'value')} | {'newValue': want}]})
            st_, err_ = wait_job()
            acc_, put = unlock((wn / 'lib' / 'Saves' / U2 / TITLE / A1).read_bytes())
            check(code == 200 and st_ == 'done' and acc_ == ACC2 and val(put, cash) == want and app.STATE['readyToUpload'] is True,
                  'N Prepare changes with no PS5: the edited save is made on this PC, locked for its own account', (code, st_, err_, acc_, want))
            cp_, rp_ = post('/api/pair', {})
            cd_, rd_ = post('/api/download', {})
            check(cp_ == 409 and rp_.get('error') == 'no_console' and cd_ == 409 and rd_.get('error') == 'no_console',
                  'N ...while the PS5\'s own steps still need a PS5 chosen (pair, download: no_console)', (rp_, rd_))
            ms = app.public_state()['mySaves']
            code, res = post('/api/upload', {})
            try:
                mysaves.job_open(app, chain='%s/%s' % (HOST, d2.name), mode='send')
                code2 = None
            except app.Fail as e:
                code2 = e.code
            try:
                mysaves.job_check(app)
                code3 = None
            except app.Fail as e:
                code3 = e.code
            code4, res4 = post('/api/mysaves_skip', {k: ms.get(k) for k in ('copy', 'base')})
            check(code == 409 and res.get('error') == 'no_console' and code2 == 'mysaves_ps5' and code3 == 'mysaves_ps5' and code4 == 409 and res4.get('error') == 'mysaves_ps5'
                  and ms.get('here') is False and ms.get('canSkip') is False and len(uploads) == n_up,
                  'N sending asks for the PS5: Upload no_console; Send to my PS5, Check my PS5 and Skip mysaves_ps5; nothing went up', (res, code2, code3, res4, ms))
            app.STATE.update(console=dict(CONSOLE, hostId='ffeeddccbbaa'), paired=True)
            code5, res5 = post('/api/upload', {})
            app.STATE.update(console=dict(CONSOLE), paired=False)
            code6, res6 = post('/api/upload', {})
            app.STATE.update(paired=True)
            code7, res7 = post('/api/upload', {})
            check(code5 == 409 and res5.get('error') == 'mysaves_ps5' and code6 == 409 and res6.get('error') == 'not_paired'
                  and code7 == 409 and res7.get('error') == 'mysaves_check' and len(uploads) == n_up,
                  'N ...another PS5 chosen: mysaves_ps5; its own PS5 not paired: not_paired; paired: the PS5 check as ever', (res5, res6, res7))
            # a save file on this PC: the library editor of a users' build, no PS5, no session; a new copy, never over the file
            app.STATE.update(console=None, paired=False, session=None, slots=[], user=None, readyToUpload=False)
            app.OWNER_BUILD = False
            src = next(s for s in app.swap_sources() if s['id'] == f1['source'])
            raw0, before_docs = Path(src['path']).read_bytes(), {d.name for d in (docs / 'GTA VI Saves').iterdir()}
            code, res = post('/api/libedit_open', {'source': f1['source']})
            st_, err_ = wait_job()
            lib = app.STATE.get('libedit')
            check(code == 200 and st_ == 'done' and lib and lib['file'] == 'LIBRARY' and app.public_state()['libeditAvailable'] is False,
                  'N a save file opens for editing with no PS5 and no session (users\' build; no Tools entry for its list)', (code, res, st_, err_))
            lc = next(i for i in (lib or {}).get('items', []) if i['kind'] == 'cash')
            lw = lc['value'] - 1 if lc['value'] > 0 else 1
            code, res = post('/api/patch', {'slot': 'LIBRARY', 'changes': [dict({k: lc[k] for k in ('inv', 'idx', 'value')}, newValue=lw, **({'src': lc['src']} if lc.get('src') else {}))],
                                            'libMode': 'overwrite', 'libName': 'Edited at home'})
            st_, err_ = wait_job()
            new = sorted({d.name for d in (docs / 'GTA VI Saves').iterdir()} - before_docs)
            got = [f for d in new for f in (docs / 'GTA VI Saves' / d).rglob(src['file'])]
            check(code == 200 and st_ == 'done' and len(new) == 1 and new[0].endswith(' - Edited at home') and len(got) == 1
                  and val(got[0].read_bytes(), lc) == lw and Path(src['path']).read_bytes() == raw0 and len(uploads) == n_up,
                  'N Prepare of a save file: a NEW copy in Documents\\GTA VI Saves with the edit (a users\' build never saves over the file, even when asked)', (code, st_, err_, new))
            post('/api/libedit_close', {})
            # the Done page's Edit again (2.1.11): the kept save the session on the page belongs to, none with no session
            app.STATE.update(session=str(d1))
            o1 = app.public_state().get('mySavesOpen')
            app.STATE.update(session=str(wn))
            o2 = app.public_state().get('mySavesOpen')
            app.STATE.update(session=None)
            o3 = app.public_state().get('mySavesOpen')
            check(o1 == '%s/%s' % (HOST, d1.name) and o2 == '%s/%s' % (HOST, wn.name) and o3 is None,
                  'N the Done page\'s Edit again: state.mySavesOpen names exactly the version of the session (a download, a copy: its own folder), none with no session', (o1, o2, o3))
        finally:
            app.OWNER_BUILD = owner0
            app.STATE.update(console=con0, paired=paired0)

        # ------------------------------------------------------------------------------------------------ R: review of 2.1.11
        print('R. review of 2.1.11: Connect my PS5 keeps the copy, the exact version, the PS5 of the folder', flush=True)
        con0, paired0 = app.STATE['console'], app.STATE['paired']
        keep_r = {k: getattr(app, k) for k in ('probe_host', 'tz_guess_view')}
        app.tz_guess_view = lambda host_id: None               # no time-zone work in the background of this test
        try:
            # R1 (MEDIUM-1): a copy edited and prepared with no PS5, then Connect my PS5 (its own PS5, use_console): the copy
            # stays open as it was, ready to send; it goes up after its PS5 check with nothing done again
            app.STATE.update(console=None, paired=False, session=None, slots=[], user=None, readyToUpload=False)
            code, res = post('/api/mysaves_open', {'chain': '%s/%s' % (HOST, d1.name), 'mode': 'edit'})
            st_, err_ = wait_job()
            wr = Path(app.STATE['session'])
            sa = next(s for s in app.STATE['slots'] if s['file'] == A1)
            cash = next(i for i in sa['items'] if i['kind'] == 'cash' and i['inv'] == 0)
            want = cash['value'] - 1 if cash['value'] > 0 else 1
            code2, _ = post('/api/patch', {'slot': A1, 'changes': [{k: cash[k] for k in ('inv', 'idx', 'value')} | {'newValue': want}]})
            st2, err2 = wait_job()
            look = lambda: (app.STATE['session'], app.STATE['readyToUpload'], [(s['file'], bool(s['modified']), len(s.get('changes') or [])) for s in app.STATE['slots']],
                            (app.STATE['user'] or {}).get('id'))
            was = look()
            app.use_console(dict(CONSOLE))
            ms = app.public_state()['mySaves'] or {}
            check(code == 200 and st_ == 'done' and code2 == 200 and st2 == 'done' and was[0] == str(wr) and was[1] is True and look() == was
                  and app.STATE['console']['hostId'] == HOST and ms.get('here') is True and ms.get('copy') == '%s/%s' % (HOST, wr.name),
                  'R1 a copy edited with no PS5, then its own PS5 connected (use_console): the copy stays open as it was, its Prepare ready to send',
                  (code, st_, err_, code2, st2, err2, was, look(), ms))
            app.STATE['paired'] = True                             # (pairing is a PS5 step of its own)
            ps5['rows'], ps5['error'] = {}, None                   # the PS5 has no GTA VI save of this user now
            n_up = len(uploads)
            code3, _ = post('/api/mysaves_check', {})
            st3, err3 = wait_job()
            code4, res4 = post('/api/upload', {})
            st4, err4 = wait_job()
            acc_, put = unlock((wr / 'lib' / 'Saves' / U1 / TITLE / A1).read_bytes())
            check(code3 == 200 and st3 == 'done' and code4 == 200 and st4 == 'done' and uploads[n_up:] == [str(wr)] and acc_ == ACC1 and val(put, cash) == want,
                  'R1 ...and goes up after its PS5 check (Check my PS5, then Upload): this copy, with its edit', (code3, st3, err3, code4, res4, st4, err4, uploads[n_up:]))
            # R2 (LOW-5): at start (auto_connect), another PS5 that answers never closes a copy open with no PS5; its own does not either
            (app.DATA / 'last_console.json').write_text(json.dumps({'host': '127.0.0.1'}), 'utf-8')
            app.STATE.update(console=None, paired=False)
            was = look()
            app.probe_host = lambda host: dict(CONSOLE, hostId='ffeeddccbbaa')
            app.auto_connect(tries=1, wait=0)
            other = app.STATE['console'] is None and look() == was
            app.probe_host = lambda host: dict(CONSOLE)
            app.auto_connect(tries=1, wait=0)
            check(other and (app.STATE['console'] or {}).get('hostId') == HOST and look() == was,
                  'R2 at start (auto_connect): another PS5 that answers is not connected over a copy open with no PS5; its own PS5 is, and the copy stays open',
                  (other, app.STATE['console'], look(), was))
            # R3 (LOW-1): the Done page's Edit again opens exactly the version just sent, not the newest folder of its kept save
            newest = mysaves._target(app, chain='%s/%s' % (HOST, d1.name))['name']
            app.STATE.update(session=str(w1))                     # an older version of d1's kept save, as if it had just gone up
            o4 = app.public_state().get('mySavesOpen')
            code5, res5 = post('/api/mysaves_open', {'version': o4, 'mode': 'edit'})
            st5, err5 = wait_job()
            wx = Path(app.STATE['session'])
            mx = json.loads((wx / mysaves.MARK).read_text('utf-8')) if (wx / mysaves.MARK).is_file() else {}
            c1 = mysaves._content(app, w1, U1, TITLE)
            check(newest != w1.name and o4 == '%s/%s' % (HOST, w1.name) and code5 == 200 and st5 == 'done' and wx not in (w1, wr) and mx.get('from') == w1.name
                  and mx.get('root') == d1.name and mx.get('mode') == 'edit' and app.STATE['readyToUpload'] is False
                  and all((wx / 'dec' / k / mysaves._inner(k)).read_bytes() == v['file'].read_bytes() for k, v in c1.items()),
                  'R3 the Done page\'s Edit again: state.mySavesOpen names the version on the page, and /api/mysaves_open {version, edit} copies exactly it (not the newest of its kept save)',
                  (newest, w1.name, o4, code5, res5, st5, err5, mx))
            # R4 (LOW-4): /api/upload refuses a session of another PS5's folder also when its mysaves.json is gone or damaged
            app.STATE.update(session=str(wr), readyToUpload=True, console=dict(CONSOLE, hostId='ffeeddccbbaa'), paired=True)
            mk = (wr / mysaves.MARK).read_bytes()
            n_up = len(uploads)
            try:
                (wr / mysaves.MARK).unlink()
                code6, res6 = post('/api/upload', {})
                wait_job()
                (wr / mysaves.MARK).write_text('{not json', 'utf-8')
                code7, res7 = post('/api/upload', {})
                wait_job()
            finally:
                (wr / mysaves.MARK).write_bytes(mk)
            app.STATE.update(session=str(d1), console=dict(CONSOLE))      # a download of the PS5 in use: Upload as ever
            code8, res8 = post('/api/upload', {})
            wait_job()
            check(code6 == 409 and res6.get('error') == 'mysaves_ps5' and code7 == 409 and res7.get('error') == 'mysaves_ps5'
                  and code8 == 200 and uploads[n_up:] == [str(d1)],
                  'R4 /api/upload: a save of another PS5\'s folder is refused (mysaves_ps5) also with its mysaves.json gone or damaged; a download of the PS5 in use goes as ever',
                  (code6, res6, code7, res7, code8, res8, uploads[n_up:]))
        finally:
            for k, v in keep_r.items():
                setattr(app, k, v)
            app.STATE.update(console=con0, paired=paired0)
    finally:
        if srv is not None:
            srv.shutdown()
            srv.server_close()
        for k, v in saved_attrs.items():
            setattr(app, k, v)
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == '__main__':
    t0 = time.time()
    main()
    print('%d/%d passed (%.0f s)' % (len(PASSED), len(PASSED) + len(FAILED), time.time() - t0))
    sys.exit(1 if FAILED else 0)
