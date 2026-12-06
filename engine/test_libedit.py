r"""Library editor (owner's ask 2026-12-02): edit a save from the Save Swap list before any PS5 user is loaded, keep the
result as a NEW save in Documents\GTA VI Saves, which Save Swap then lists. A plain script, PASS/FAIL counts, exit 0 only
when every check passes. No network, no PS5, no GarlicSaves: one OS-chosen 127.0.0.1 port for app.H, every folder under
testdata\libedit (removed at the end). The source is a COPY of a real decrypted save (GSE_LIBEDIT_SAVE, or the first
SARC/memory.dat in Documents\GTA VI Saves); the original is only read.

  A owner gate   the user build: no Tools entry (libeditAvailable false), open and the LIBRARY patch refused, no copy
  B open         POST /api/libedit_open with no PS5 user (no session): the library slot, items, dir hidden, the policy
                 without Test mode (even while Test mode is on for a user), the source unchanged
  C save         POST /api/patch slot LIBRARY: a new folder "<date> - <name>" with the edited file and the source's sce_sys,
                 the source byte for byte as before, no transfer-library import, no upload state, the page's slots untouched
  D swap list    the new copy is in swap_sources under its name and reads back with the new value; Save Swap's own code path
                 (job_swap's _repad) takes it
  E trials       a new-kind pick is refused (not_released) in the library even while Test mode is on for the loaded user
  F again/close  a second save makes a second copy (never overwrites the first); names are cleaned; close clears the slot
"""
import hashlib, json, os, shutil, sys, threading, time, urllib.error, urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.stdout.reconfigure(errors='replace')
import app, money  # noqa: E402

PASSED, FAILED = [], []
TMP = HERE / 'testdata' / 'libedit' / ('tmp-%d' % os.getpid())


def check(ok, name, detail=''):
    (PASSED if ok else FAILED).append(name)
    if not ok:
        print('    FAIL', name, ('-- ' + str(detail)[:300]) if detail != '' else '', flush=True)


def find_source():
    env = os.environ.get('GSE_LIBEDIT_SAVE')
    if env and Path(env).is_file():
        return Path(env)
    docs = Path.home() / 'Documents' / 'GTA VI Saves'
    for f in sorted(docs.glob('*/*/SARC*')) + sorted(docs.glob('*/*/memory.dat')):
        try:
            if f.read_bytes()[:4] == b'JSAV':
                money.scan(f.read_bytes())
                return f
        except (OSError, money.SaveError, ValueError, IndexError, KeyError):
            continue
    return None


def wait_job(timeout=120):
    end = time.time() + timeout
    while time.time() < end:
        if app.JOB['status'] != 'running':
            return dict(app.JOB)
        time.sleep(0.05)
    return dict(app.JOB)


def main():
    real = find_source()
    if not real:
        print('SKIP: no decrypted GTA VI save on this PC (set GSE_LIBEDIT_SAVE)')
        return 0
    real_hash = hashlib.sha256(real.read_bytes()).hexdigest()
    shutil.rmtree(TMP, ignore_errors=True)
    docs = TMP / 'docs'
    src_dir = docs / 'GTA VI Saves' / '2026-01-01 10-00 - Tester' / ('Test Save (%s)' % real.name)
    src_dir.mkdir(parents=True)
    src = src_dir / real.name
    shutil.copy2(real, src)
    (src_dir / 'sce_sys').mkdir()
    (src_dir / 'sce_sys' / 'keep.bin').write_bytes(b'sce_sys stays as it was')
    src_bytes = src.read_bytes()

    # every folder the engine reads or writes is under TMP; tested.json releases nothing (the starting policy)
    app.documents_dir = lambda: docs
    app.console_dir = lambda: TMP / 'console'
    app.SWAP_LIB = TMP / 'swaplib'
    app.tested_doc = lambda: {}
    imports = []
    app._import_slot = lambda *a, **k: imports.append(a)        # an upload import must never happen here
    real_slot = {'file': 'sdimg_SAVEDATASARC0001', 'inner': 'x', 'dir': str(TMP), 'items': [], 'locked': False,
                 'modified': False, 'changes': [], 'account': '00', 'subtitle': 'theirs', 'revision': '1', 'ledger': None}
    app.STATE.update(console=None, session=None, user=None, slots=[real_slot], readyToUpload=False, libedit=None)

    srv = ThreadingHTTPServer(('127.0.0.1', 0), app.H)
    port = srv.server_address[1]
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    op = urllib.request.build_opener(urllib.request.ProxyHandler({}))

    def post(path, body):
        r = urllib.request.Request('http://127.0.0.1:%d%s' % (port, path), data=json.dumps(body).encode(),
                                   headers={'Content-Type': 'application/json'})
        try:
            with op.open(r, timeout=60) as f:
                return f.status, json.loads(f.read())
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read() or b'{}')

    def state():
        return app.public_state()

    try:
        sid = next(s['id'] for s in app.swap_sources() if s['path'] == str(src))
        cash = next(i for i in app.scan_save(src_bytes, app.money_policy(app.policy_now(test=False)))['items'] if i['kind'] == 'cash')
        change = {'inv': cash['inv'], 'idx': cash['idx'], 'value': cash['value'],     # as the page sends it: no src for a plain row
                  'newValue': cash['value'] - 1 if cash['value'] > 0 else 1}      # always a real change (cash may sit at its max)
        if cash.get('src'):
            change['src'] = cash['src']

        # A user build
        app.OWNER_BUILD = False
        check(state()['libeditAvailable'] is False, 'A user build: no Tools entry (libeditAvailable false)')
        post('/api/libedit_open', {'source': sid}); j = wait_job()
        check(j['status'] == 'error' and (j.get('error') or {}).get('code') == 'libedit_owner', 'A user build: open refused (libedit_owner)', j.get('error'))
        check(app.STATE['libedit'] is None, 'A user build: no library slot')
        post('/api/patch', {'slot': 'LIBRARY', 'changes': [change]}); j = wait_job()
        check(j['status'] == 'error' and (j.get('error') or {}).get('code') == 'bad_slot', 'A user build: LIBRARY patch refused (bad_slot)', j.get('error'))
        check(not list((docs / 'GTA VI Saves').glob('* - Edited*')), 'A user build: no copy written')

        # B open, owner build, no PS5 user, Test mode "on" for whoever would be loaded
        app.OWNER_BUILD = True
        app.test_mode_on = lambda: True
        check(state()['libeditAvailable'] is True, 'B owner build: Tools entry (libeditAvailable true)')
        code, r = post('/api/libedit_open', {'source': sid}); j = wait_job()
        check(code == 200 and j['status'] == 'done', 'B open with no PS5 user: job done', (code, r, j.get('error')))
        lib = app.STATE['libedit']
        check(bool(lib) and lib['file'] == 'LIBRARY' and lib['items'] and lib['library']['user'] == 'Tester', 'B the library slot holds the save', lib and lib.get('library'))
        s = state()
        check(s['libedit']['dir'] is None and 'account' not in s['libedit'], 'B public_state hides the folder')
        check(s['libedit']['policy']['testMode']['on'] is False and s['policy']['testMode']['on'] is True,
              'B the library policy has no Test mode while the page policy has it')
        check(not any(it.get('kind') in ('phonecars', 'gunkits', 'presets', 'outfitwear', 'garments') for it in s['libedit']['items']),
              'B no rows of unreleased kinds in the library slot')
        check(src.read_bytes() == src_bytes, 'B opening changes nothing')

        # E trials: a new-kind pick is refused even while Test mode is on
        post('/api/patch', {'slot': 'LIBRARY', 'changes': [{'src': 'phone', 'inv': 0, 'idx': 0, 'value': 0, 'newValue': 1}]}); j = wait_job()
        check(j['status'] == 'error' and (j.get('error') or {}).get('code') == 'not_released', 'E a phone car is refused in the library (not_released)', j.get('error'))

        # C save
        before = set((docs / 'GTA VI Saves').iterdir())
        code, r = post('/api/patch', {'slot': 'LIBRARY', 'libMode': 'new', 'libName': 'Rich ..\\/:*? copy', 'changes': [change]}); j = wait_job()
        check(code == 200 and j['status'] == 'done', 'C save: job done', (code, r, j.get('error')))
        made = [d for d in (docs / 'GTA VI Saves').iterdir() if d not in before and not d.name.startswith('.')]
        check(len(made) == 1, 'C one new folder', made)
        top = made[0] if made else TMP
        name = top.name.split(' - ', 1)[-1]
        check(name.startswith('Rich') and not any(ch in name for ch in '\\/:*?'), 'C the name is cleaned', name)
        new_file = top / src_dir.name / src.name
        check(new_file.is_file() and (top / src_dir.name / 'sce_sys' / 'keep.bin').read_bytes() == b'sce_sys stays as it was',
              'C the copy has the edited file and the source sce_sys')
        check(src.read_bytes() == src_bytes, 'C the source save is byte for byte as before')
        check(hashlib.sha256(real.read_bytes()).hexdigest() == real_hash, 'C the real save on this PC is untouched')
        nb = new_file.read_bytes() if new_file.is_file() else b''
        got = next((i['value'] for i in money.scan(nb, app.money_policy(app.policy_now(test=False)))['items'] if i['kind'] == 'cash'), None) if nb else None
        check(got == change['newValue'], 'C the copy holds the new cash', (got, change['newValue']))
        check(not imports and app.STATE['readyToUpload'] is False and app.STATE['slots'] == [real_slot],
              'C no import, no upload state, the page slots untouched')
        check(app.STATE['libedit']['library']['savedName'] == name and app.STATE['libedit']['modified'] is True,
              'C the page is told where it went')
        check(not list((docs / 'GTA VI Saves').glob('.libedit-*')), 'C no work folder left behind')

        # D the Save Swap list, unchanged code
        e = next((x for x in app.swap_sources() if x['path'] == str(new_file)), None)
        check(bool(e) and e['user'] == name, 'D the copy is in the Save Swap list under its name', e)
        try:
            out, had, now = app._repad(nb)
            check(out == nb, 'D Save Swap takes it as the game writes it (_repad: no change)')
        except Exception as ex:  # noqa: BLE001
            check(False, 'D Save Swap reads it (_repad)', repr(ex))

        # F again, close
        change2 = dict(change, value=change['newValue'], newValue=change['newValue'] + 1)
        post('/api/patch', {'slot': 'LIBRARY', 'libMode': 'new', 'changes': [change2]}); j = wait_job()
        now_made = [d for d in (docs / 'GTA VI Saves').iterdir() if d not in before and not d.name.startswith('.')]
        check(j['status'] == 'done' and len(now_made) == 2 and new_file.read_bytes() == nb,
              'F a second save makes a second copy, the first stays', (j.get('error'), len(now_made)))
        second = [d for d in now_made if d != top]
        check(bool(second) and second[0].name.split(' - ', 1)[-1].startswith('Edited'), 'F no name given: "Edited <save name>"',
              second and second[0].name)
        # G hide: only a list of ids; nothing deleted; Save Swap still lists it; the user build cannot
        app.LIBEDIT_HIDDEN = TMP / 'libedit_hidden.json'
        files_before = sorted(str(p) for p in docs.rglob('*') if p.is_file())
        code, r = post('/api/libedit_hide', {'ids': [sid, 'not-an-id', 5], 'hide': True})
        check(code == 200 and r.get('libeditHidden') == [sid] and json.loads(app.LIBEDIT_HIDDEN.read_text('utf-8')) == [sid],
              'G hide stores only the valid id', (code, r.get('libeditHidden')))
        check(sorted(str(p) for p in docs.rglob('*') if p.is_file()) == files_before and src.read_bytes() == src_bytes,
              'G hide deletes and changes no file')
        check(any(x['id'] == sid for x in app.swap_sources()), 'G Save Swap still lists a hidden save')
        code, r = post('/api/libedit_hide', {'ids': [sid], 'hide': False})
        check(code == 200 and r.get('libeditHidden') == [], 'G show again')
        app.OWNER_BUILD = False
        code, r = post('/api/libedit_hide', {'ids': [sid], 'hide': True})
        check(code != 200 and app.libedit_hidden() == [] and app.public_state()['libeditHidden'] == [], 'G user build: hide refused, nothing listed', code)
        app.OWNER_BUILD = True

        code, r = post('/api/libedit_close', {})
        check(code == 200 and app.STATE['libedit'] is None and r.get('libedit') is None, 'F close clears the library slot')
        check(len([d for d in (docs / 'GTA VI Saves').iterdir() if not d.name.startswith('.')]) == 3, 'F the copies stay after close')
        # H overwrite (owner's ask: Save writes over the save being edited): a fresh source with two twins (a dated
        # Documents copy and an added folder, same name, size and time), shown as one save
        osrc_dir = docs / 'GTA VI Saves' / '2026-01-03 09-00 - Owner' / ('Over (%s)' % real.name)
        osrc_dir.mkdir(parents=True)
        osrc = osrc_dir / real.name
        osrc.write_bytes(src_bytes)
        os.utime(osrc, (1790000000, 1790000000))
        twin1 = docs / 'GTA VI Saves' / '2026-01-03 09-05 - Owner' / ('Over (%s)' % real.name) / real.name
        twin2 = TMP / 'swaplib' / 'Over-folder' / '0-over' / real.name
        for t in (twin1, twin2):
            t.parent.mkdir(parents=True)
            shutil.copy2(osrc, t)
        (TMP / 'swaplib' / 'Over-folder' / 'source.json').write_text(json.dumps({'label': 'Over'}), 'utf-8')
        same = lambda: [x for x in app.swap_sources() if Path(x['path']).name == real.name and Path(x['path']).parent.name.startswith(('Over', '0-over'))]
        check(len(same()) == 1, 'H before: the three copies are one save in the list', same())
        oid = same()[0]['id'] if same() else ''
        post('/api/libedit_open', {'source': oid}); j = wait_job()
        check(j['status'] == 'done', 'H open the save to overwrite', j.get('error'))
        # refused while one of its copies belongs to the PS5 user open now
        sess_dir = TMP / 'console' / 'sessions' / '20260103-090000'
        stwin = sess_dir / 'dec' / 'slot' / real.name
        stwin.parent.mkdir(parents=True)
        shutil.copy2(osrc, stwin)
        app.STATE['session'] = str(sess_dir)
        post('/api/patch', {'slot': 'LIBRARY', 'changes': [change]}); j = wait_job()
        check(j['status'] == 'error' and (j.get('error') or {}).get('code') == 'libedit_in_use', "H refused for the open PS5 user's save", j.get('error'))
        check(all(p.read_bytes() == src_bytes for p in (osrc, twin1, twin2, stwin)), 'H refused: no copy changed')
        app.STATE['session'] = None
        shutil.rmtree(sess_dir)
        app.LIBEDIT_BACKUPS = TMP / 'libedit_backups'
        code, r = post('/api/patch', {'slot': 'LIBRARY', 'changes': [change]}); j = wait_job()
        check(code == 200 and j['status'] == 'done', 'H Save (no mode = overwrite): job done', j.get('error'))
        nb2 = osrc.read_bytes()
        got2 = next((i['value'] for i in money.scan(nb2, app.money_policy(app.policy_now(test=False)))['items'] if i['kind'] == 'cash'), None)
        check(got2 == change['newValue'], 'H the save holds the new cash', (got2, change['newValue']))
        check(twin1.read_bytes() == nb2 and twin2.read_bytes() == nb2, 'H every copy of it got the same edit')
        mt = {int(p.stat().st_mtime) for p in (osrc, twin1, twin2)}
        check(len(mt) == 1 and len(same()) == 1, 'H after: still one save in the list, the edited one', mt)
        bk = list((TMP / 'libedit_backups').glob('*/' + real.name))
        check(len(bk) == 1 and bk[0].read_bytes() == src_bytes, 'H a backup of the old version is kept')
        wj = json.loads((bk[0].parent / 'where.json').read_text('utf-8')) if bk else {}
        check(len(wj.get('paths', [])) == 3, 'H the backup says where it was', wj)
        lb = app.STATE['libedit']['library']
        check(bool(bk) and lb['overwritten'] == 3 and lb['backup'] == str(bk[0].parent), 'H the page is told (3 copies, backup folder)', lb)
        check(not list(TMP.rglob('*.libedit-tmp')), 'H no temporary file left')
        check(hashlib.sha256(real.read_bytes()).hexdigest() == real_hash, 'H the real save on this PC is untouched')
        post('/api/libedit_close', {})
        # I Clear history (owner's ask): the list is moved aside, not deleted; saves untouched
        app.HISTORY_FILE = TMP / 'history.jsonl'
        app.HISTORY_CLEARED = TMP / 'history-cleared'
        lines = [json.dumps({'t': 1790000000 + k, 'account': 'A%d' % k, 'slots': []}) for k in range(3)]
        app.HISTORY_FILE.write_text('\n'.join(lines) + '\n', 'utf-8')
        app.STATE['console'] = {'host': '127.0.0.1', 'name': 'PS5', 'hostId': 'TESTHOST', 'firmware': '0'}
        code, r = post('/api/history', {})
        check(code == 200 and len(r.get('items', [])) == 3, 'I history lists 3 uploads', (code, r))
        files_before = sorted(str(p) for p in docs.rglob('*') if p.is_file())
        code, r = post('/api/history_clear', {})
        check(code == 200 and r.get('cleared') == 3 and r.get('items') == [], 'I clear: 3 cleared, the list is empty', (code, r))
        kept = list((TMP / 'history-cleared').glob('history-*.jsonl'))
        check(len(kept) == 1 and kept[0].read_text('utf-8').splitlines() == lines and not app.HISTORY_FILE.exists(),
              'I the old list is kept in history-cleared')
        check(sorted(str(p) for p in docs.rglob('*') if p.is_file()) == files_before, 'I no save touched')
        code, r = post('/api/history_clear', {})
        check(code == 200 and r.get('cleared') == 0 and len(list((TMP / 'history-cleared').glob('*'))) == 1, 'I clearing an empty History does nothing')
        app.STATE['console'] = None
    finally:
        srv.shutdown()
        shutil.rmtree(TMP, ignore_errors=True)
        try:
            (HERE / 'testdata' / 'libedit').rmdir()
        except OSError:
            pass
    print('%d passed, %d failed' % (len(PASSED), len(FAILED)))
    return 1 if FAILED else 0


if __name__ == '__main__':
    sys.exit(main())
