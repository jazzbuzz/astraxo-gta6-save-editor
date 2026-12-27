# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
"""PC copy (Trial), end to end in the engine (pccopy.py through the routes, as the page uses them): the folder, open in the
editor, the PS5's steps waiting, a Prepare, Restore, Save into the game's folder, Save again, a slot the game saved
meanwhile, the game open, Put back, leave, a copy folder, the phone. The game folder is a copy of the owner's VODKA saves
(Desktop\\Astra XO\\PC-SAVES) in a temporary folder: the real one is never found, read or written here (pcplaces.found is
replaced), and the test proves that the real one stayed as it was. No server is started; no PS5 or network.

Run:  python -I -X utf8 engine/test_pccopy_flow.py"""
import copy, hashlib, io, json, os, shutil, sys, tempfile, time
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import app, money, pccopy, pcplaces, pcsave as S, xboxsave as X

HOME = Path.home()                     # (F18 checks that no error shows it: the page gets ~ instead)
VODKA_COPY = HOME / 'Desktop' / 'Astra XO' / 'PC-SAVES' / 'vodka-2026-12-21' / 'saves'
CH01 = HOME / 'Desktop' / 'GTA VI Chapters 1-3 - Save Data' / 'Ch01 - Xbox story slots' / 'saves'
KEYS = HOME / 'GTA6SaveEditor' / 'xbox' / 'keys.json'
REAL = Path(os.environ.get('APPDATA', '')) / 'app.skuza.vodka' / 'data' / S.TITLE_ID / 'saves'
REL = S.USER + '/' + S.SCID
FAILS, N = [], [0]


def check(ok, what, detail=''):
    N[0] += 1
    print(('PASS ' if ok else 'FAIL ') + what + ('' if ok or detail == '' else '  -> %r' % (detail,)), flush=True)
    if not ok:
        FAILS.append(what)


class FakeH(app.H):
    """The page's POST as the engine's handler answers it, with no socket and no server."""
    def __init__(self, path, body):
        raw = json.dumps(body).encode()
        self.path, self.headers, self.rfile, self.sent = path, {'Content-Length': str(len(raw))}, io.BytesIO(raw), None

    def _local_only(self):
        return True

    def _authorized(self):
        return True

    def _send(self, code, obj=None, **kw):
        self.sent = (code, obj)


def post(path, body=None):
    h = FakeH(path, body or {})
    h.do_POST()
    return h.sent


def wait_job(seconds=120):
    end = time.time() + seconds
    while app.JOB['status'] == 'running' and time.time() < end:
        time.sleep(0.05)
    return dict(app.JOB)


def pc(action, **body):
    code, out = post('/api/pccopy', dict(body, action=action))
    if code == 200 and isinstance(out, dict) and 'job' in out:
        return code, out, wait_job()
    return code, out, None


def tree(root):
    out = {}
    if not Path(root).is_dir():
        return out
    for d, _, fs in os.walk(root):
        for f in fs:
            p = Path(d) / f
            out[str(p.relative_to(root))] = (p.stat().st_size, p.stat().st_mtime_ns)
    return out


def bank_of(slot):
    """The money row edited here: the bank account, or the cash early in the story (the owner's VODKA save has no bank yet)."""
    return next((i for i in slot['items'] if i['kind'] == 'bank'), None) or next(i for i in slot['items'] if i['kind'] == 'cash')


def main():
    if not VODKA_COPY.is_dir() or not KEYS.is_file():
        print('SKIP: needs %s and %s' % (VODKA_COPY, KEYS))
        return
    real_before = tree(REAL)
    tmp = Path(tempfile.mkdtemp(prefix='pccopy-flow-'))
    (tmp / 'xbox').mkdir()
    shutil.copyfile(KEYS, tmp / 'xbox' / 'keys.json')
    root = tmp / 'vodka' / 'data'
    shutil.copytree(VODKA_COPY, root / S.TITLE_ID / 'saves')
    cdir0 = root / S.TITLE_ID / 'saves' / S.USER / S.SCID / S.container_folder('SARC0000')
    old_state, old_job = copy.deepcopy(app.STATE), copy.deepcopy(app.JOB)
    ps5 = {'session': str(tmp / 'previous-ps5-session'), 'slots': [], 'user': {'id': 'ps5-user', 'name': 'PS5 user'},
           'entryId': 7, 'title': 'PPSA01234', 'readyToUpload': False, 'exportDir': None}
    game_open = {'v': False}
    try:
        with patch.object(app, 'DATA', tmp), \
                patch.object(pcplaces, 'found', lambda env=None, system=None: [{'path': str(root), 'runners': ['vodka'], 'how': 'launcher'}]), \
                patch.object(pcplaces, 'running', lambda names=None, system=None: (game_open['v'], ['vodka.exe'] if game_open['v'] else [])), \
                patch.object(pcplaces, 'running_state', lambda: game_open['v']), \
                patch.object(pcplaces, 'in_package', lambda: False):
            app.STATE.update(ps5, localEdit=False)
            for k in ('xboxCloudSession', 'pcCopySession'):
                app.STATE.pop(k, None)
            app.JOB.update(status='idle')
            app.LOCAL_PREVIOUS.clear()
            pccopy.MEM['session'] = None
            pccopy._forget_cache()
            keys = app.xbox_keys()

            # F1 the state: the folder found, its saves, writable
            st = app.public_state()
            pcs = st['pcCopy']
            rows = {r['slot']: r for r in pcs.get('saves', [])}
            check(pcs['supported'] and pcs['chosen'] == str(root) and pcs['game'] and pcs['writable'] and pcs['why'] is None and pcs['keys']
                  and pcs['running'] is False and pcs['open'] is None and set(rows) == {'SARC0000', 'SARC0015'} and all(r['editable'] for r in rows.values())
                  and 'pcCopySession' not in st and st['xboxCloud'].get('open') is False,
                  'F1 state.pcCopy: the VODKA folder, its two saves editable, writable, the key there, nothing open', pcs)

            # F2 open both in the editor: their own session, the PS5's kept aside, the Autosave as memory.dat
            code, out, job = pc('open', provider=REL, slots=['SARC0000', 'SARC0015'], fetchKeys=False)
            slots = app.STATE['slots']
            check(code == 200 and job and job['kind'] == 'pccopy-open' and job['status'] == 'done' and app.xbox_open()
                  and app.STATE['localEdit'] and sorted(s['inner'] for s in slots) == ['SARC0000', 'memory.dat']
                  and all(s['items'] and not s['locked'] for s in slots) and app.LOCAL_PREVIOUS.get('user', {}).get('id') == 'ps5-user',
                  'F2 open: both saves readable in the editor (the Autosave as memory.dat), the PS5 session kept aside', (code, out, job and job.get('error')))
            st = app.public_state()
            check(st['pcCopy']['open'] == {'provider': REL, 'root': str(root), 'slots': ['SARC0000', 'SARC0015'], 'changed': []} and st['xboxCloud']['open'] is False
                  and 'pcCopySession' not in st, 'F2 state: pcCopy.open lists both, the cloud is not open, no session token on the page', st['pcCopy']['open'])

            # F3 the PS5's own steps wait; Save needs the page's yes; nothing changed yet
            code, body = post('/api/upload')
            check(code == 409 and body['error'] == 'xbox_ps5_only', 'F3 /api/upload (PS5) while the PC saves are open: refused', (code, body))
            code, body = post('/api/swap', {'source': 'x', 'slot': slots[0]['file']})
            check(code == 409 and body['error'] == 'xbox_ps5_only', 'F3 /api/swap while the PC saves are open: refused', (code, body))
            code, body, _ = pc('write')
            check(code == 409 and body['error'] == 'pc_confirm_needed' and app.JOB['status'] != 'running', 'F3 Save without the page\'s yes: refused, no job', (code, body))
            code, body, job = pc('write', confirmed=True)
            check(job and job['status'] == 'error' and job['error']['code'] == 'pc_no_change', 'F3 Save with nothing changed: pc_no_change', job and job.get('error'))
            check(sorted(os.listdir(cdir0)) == ['v1'], 'F3 nothing written yet', os.listdir(cdir0))

            # F4 a Prepare through the editor's own job_patch, then Restore takes it away
            slot = next(s for s in slots if s['inner'] == 'SARC0000')
            bank = bank_of(slot)
            to = bank['value'] + 1000 if bank['value'] + 1000 <= bank['max'] else bank['value'] - 1000
            app.job_patch(slot['file'], [{'inv': bank['inv'], 'idx': bank['idx'], 'value': bank['value'], 'newValue': to}])
            sess = Path(app.STATE['session'])
            edited = sess / 'edited' / 'SARC0000'
            check(slot['modified'] and edited.is_file() and app.public_state()['pcCopy']['open']['changed'] == ['SARC0000'],
                  'F4 Prepare: the edited save waits in session/edited, pcCopy.open says SARC0000 changed')
            code, body = post('/api/restore')
            job = wait_job()
            check(code == 200 and job['kind'] == 'xbox-undo' and job['status'] == 'done' and not slot['modified'] and not edited.exists()
                  and sorted(os.listdir(cdir0)) == ['v1'], 'F4 Restore: the edit is gone, the game folder untouched', (code, job.get('error')))

            # F5 Save: the edited save goes into the game's folder as v2, dated now, the old v1 kept, a copy made first
            app.job_patch(slot['file'], [{'inv': bank['inv'], 'idx': bank['idx'], 'value': bank['value'], 'newValue': to}])
            want = edited.read_bytes()
            v1 = {f.name: f.read_bytes() for f in (cdir0 / 'v1').iterdir()}
            t_before = X.parse_header(v1['0']).time
            code, body, job = pc('write', confirmed=True)
            got = (cdir0 / 'v2' / '0').read_bytes() if (cdir0 / 'v2' / '0').is_file() else b''
            gh = X.parse_header(got) if got else None
            last = json.loads((tmp / 'pc-copy' / 'last-write.json').read_text('utf-8')) if (tmp / 'pc-copy' / 'last-write.json').is_file() else {}
            check(job and job['kind'] == 'pccopy-write' and job['status'] == 'done' and got and X.decode(got, keys)[0] == want
                  and gh.time > t_before and gh.title == X.parse_header(v1['0']).title
                  and (cdir0 / 'v2' / '1').read_bytes() == X.save_game_header(got) and (cdir0 / 'v2' / 'blobs').read_bytes() == b'\x02\0\0\0'
                  and {f.name: f.read_bytes() for f in (cdir0 / 'v1').iterdir()} == v1,
                  'F5 Save: v2 holds the edited save, dated later, same title, its header and blobs file; v1 kept byte for byte', job and job.get('error'))
            check(last.get('results') and last['results'][0]['slot'] == 'SARC0000' and last['results'][0]['version'] == 2
                  and Path(last['results'][0]['backup']).is_dir() and (Path(last['results'][0]['backup']) / 'info.json').is_file(),
                  'F5 the write is recorded with its copy of the saves', last)
            fresh = next(s for s in app.STATE['slots'] if s['inner'] == 'SARC0000')
            check(not fresh['modified'] and bank_of(fresh)['value'] == to and not edited.exists(),
                  'F5 after Save the editor starts from the saved save (the new amount, nothing left to save)', bank_of(fresh)['value'])

            # F6 Save again after another edit: v3, from the save written last
            to2 = to + 500 if to + 500 <= bank['max'] else to - 500
            app.job_patch(fresh['file'], [{'inv': bank['inv'], 'idx': bank['idx'], 'value': to, 'newValue': to2}])
            code, body, job = pc('write', confirmed=True)
            got3 = (cdir0 / 'v3' / '0').read_bytes() if (cdir0 / 'v3' / '0').is_file() else b''
            again = next((i for i in money.scan(X.decode(got3, keys)[0], app.money_policy())['items'] if i['kind'] == bank['kind']), {}) if got3 else {}
            check(job and job['status'] == 'done' and again.get('value') == to2, 'F6 a second Save is v3 with the second amount', (job and job.get('error'), again.get('value')))

            # F7 the game saved the slot meanwhile (a v4 of its own): the next Save is refused, nothing more written
            shutil.copytree(cdir0 / 'v3', cdir0 / 'v4')
            fresh = next(s for s in app.STATE['slots'] if s['inner'] == 'SARC0000')
            app.job_patch(fresh['file'], [{'inv': bank['inv'], 'idx': bank['idx'], 'value': to2, 'newValue': to}])
            code, body, job = pc('write', confirmed=True)
            check(job and job['status'] == 'error' and job['error']['code'] == 'pc_changed' and sorted(os.listdir(cdir0)) == ['v1', 'v2', 'v3', 'v4'],
                  'F7 the slot changed since it was opened: pc_changed, nothing written', (job and job.get('error'), os.listdir(cdir0)))
            shutil.rmtree(cdir0 / 'v4')

            # F8 the game open: Save refused, the state says it
            game_open['v'] = True
            pccopy._forget_cache()
            code, body, job = pc('write', confirmed=True)
            check(job and job['status'] == 'error' and job['error']['code'] == 'pc_running' and app.public_state()['pcCopy']['running'] is True
                  and sorted(os.listdir(cdir0)) == ['v1', 'v2', 'v3'], 'F8 the game open: pc_running, nothing written', job and job.get('error'))
            game_open['v'] = False
            pccopy._forget_cache()

            # F9 Put back: the save from before the last write (v2) comes back as v4; the open session closes
            code, body, job = pc('putback', slot='SARC0000')
            check(code == 409 and body['error'] == 'pc_confirm_needed', 'F9 Put back without the page\'s yes: refused', (code, body))
            code, body, job = pc('putback', slot='SARC0000', confirmed=True)
            v2 = (cdir0 / 'v2' / '0').read_bytes()
            got4 = (cdir0 / 'v4' / '0').read_bytes() if (cdir0 / 'v4' / '0').is_file() else b''
            check(job and job['status'] == 'done' and got4 == v2 and (cdir0 / 'v3').is_dir() and not app.xbox_open()
                  and app.STATE.get('user', {}).get('id') == 'ps5-user', 'F9 Put back: v4 is the save of before the last write, v3 kept; the PS5 session is back',
                  (job and job.get('error'), sorted(os.listdir(cdir0))))

            # F10 open and leave: the PS5 session comes back, no token left
            code, out, job = pc('open', provider=REL, slots=['SARC0015'], fetchKeys=False)
            ok1 = job and job['status'] == 'done' and app.xbox_open()
            code, out, _ = pc('leave')
            check(ok1 and code == 200 and not app.xbox_open() and 'pcCopySession' not in app.STATE and out['open'] is None
                  and app.STATE.get('user', {}).get('id') == 'ps5-user', 'F10 open the Autosave, then leave: the PS5 session is back', out.get('open'))

            # F11 a copy of saves (no game folders above it): opens, never written
            if CH01.is_dir():
                code, out, _ = pc('choose', folder=str(CH01))
                rows = out.get('saves', []) if isinstance(out, dict) else []
                check(code == 200 and out['game'] is False and out['writable'] is False and out['why'] == 'pc_copy_only' and len(rows) == 14,
                      'F11 a copy folder: 14 saves listed, not writable (pc_copy_only)', (code, out.get('why') if isinstance(out, dict) else out))
                code, o2, job = pc('open', provider='', slots=['SARC0004'], fetchKeys=False)
                s4 = app.STATE['slots'][0] if app.STATE.get('slots') else {}
                bank4 = bank_of(s4) if s4 else None
                if bank4:
                    app.job_patch(s4['file'], [{'inv': bank4['inv'], 'idx': bank4['idx'], 'value': bank4['value'],
                                                'newValue': bank4['value'] + 1 if bank4['value'] < bank4['max'] else bank4['value'] - 1}])
                code, b3, job3 = pc('write', confirmed=True)
                check(job and job['status'] == 'done' and job3 and job3['status'] == 'error' and job3['error']['code'] == 'pc_copy_only',
                      'F11 a copy opens in the editor, and Save says pc_copy_only', (job and job.get('error'), job3 and job3.get('error')))
                pc('leave')
                code, out, _ = pc('forget')
                check(code == 200 and out['chosen'] == str(root), 'F11 forget the picked folder: back to the found one', out.get('chosen'))
            else:
                print('SKIP F11: no Ch01 copy')

            # F12 a folder with no saves: refused
            empty = tmp / 'empty'
            empty.mkdir()
            code, body, _ = pc('choose', folder=str(empty))
            check(code == 409 and body['error'] == 'pc_no_folder', 'F12 a folder with no saves of a PC copy: pc_no_folder', (code, body))

            # F13 the phone never gets this route
            check('/api/pccopy' in app.PHONE_ONLY_PC, 'F13 /api/pccopy is for this PC only (refused on the phone)')

            # ---- the review of 2026-12-24 (one pass): its findings, each checked here
            # F15 leave while a task runs: busy, the PC session stays (a Prepare must end in its own session)
            code, out, job = pc('open', provider=REL, slots=['SARC0000', 'SARC0015'], fetchKeys=False)
            app.JOB['status'] = 'running'
            code, body = post('/api/pccopy', {'action': 'leave'})
            app.JOB['status'] = 'done'
            check(code == 409 and body['error'] == 'busy' and app.xbox_open(), 'F15 leave while a task runs: busy, the PC saves stay open', (code, body))

            # F16 two slots, the second one refused: the first is written AND recorded, the error names the second
            slots = app.STATE['slots']
            s0, s15 = next(s for s in slots if s['inner'] == 'SARC0000'), next(s for s in slots if s['inner'] == 'memory.dat')
            for s in (s0, s15):
                m = bank_of(s)
                app.job_patch(s['file'], [{'inv': m['inv'], 'idx': m['idx'], 'value': m['value'],
                                           'newValue': m['value'] + 7 if m['value'] + 7 <= m['max'] else m['value'] - 7}])
            c15 = root / S.TITLE_ID / 'saves' / S.USER / S.SCID / S.container_folder('SARC0015')
            shutil.copytree(c15 / 'v13', c15 / 'v14')          # the game saved the Autosave meanwhile
            (tmp / 'pc-copy' / 'last-write.json').unlink(missing_ok=True)
            before0 = sorted(os.listdir(cdir0))
            code, body, job = pc('write', confirmed=True)
            last = json.loads((tmp / 'pc-copy' / 'last-write.json').read_text('utf-8')) if (tmp / 'pc-copy' / 'last-write.json').is_file() else {}
            after0 = sorted(os.listdir(cdir0))
            check(job and job['status'] == 'error' and job['error']['code'] == 'pc_changed' and len(after0) == len(before0) + 1
                  and [r['slot'] for r in last.get('results', [])] == ['SARC0000'] and sorted(os.listdir(c15)) == ['v13', 'v14'],
                  'F16 slot 1 written and recorded, slot 2 (the game saved it) refused with pc_changed and not written',
                  (job and job.get('error'), after0, last))
            shutil.rmtree(c15 / 'v14')
            pc('leave')

            # F17 an open that fails half way puts the PS5's session back (no half-open session)
            real_read = app.read_slot
            calls = {'n': 0}

            def flaky(*a, **k):
                calls['n'] += 1
                if calls['n'] == 2:
                    raise OSError('the second slot could not be read')
                return real_read(*a, **k)
            with patch.object(app, 'read_slot', flaky):
                code, out, job = pc('open', provider=REL, slots=['SARC0000', 'SARC0015'], fetchKeys=False)
            check(job and job['status'] == 'error' and not app.xbox_open() and not app.STATE.get('localEdit')
                  and app.STATE.get('user', {}).get('id') == 'ps5-user' and pccopy.MEM['session'] is None,
                  'F17 a failed open: the error, and the PS5 session back (nothing half open)', job and job.get('error'))

            # F18 a refused write tells the page its folder (error.info, the home folder as ~)
            code, out, job = pc('open', provider=REL, slots=['SARC0000'], fetchKeys=False)
            s0 = app.STATE['slots'][0]
            m = bank_of(s0)
            app.job_patch(s0['file'], [{'inv': m['inv'], 'idx': m['idx'], 'value': m['value'],
                                        'newValue': m['value'] + 3 if m['value'] + 3 <= m['max'] else m['value'] - 3}])

            def denied(path, data):
                raise PermissionError(13, 'Access is denied', str(path))
            with patch.object(S, 'write_flushed', denied):
                code, body, job = pc('write', confirmed=True)
            err = (job or {}).get('error') or {}
            check(err.get('code') == 'pc_write_denied' and isinstance(err.get('info'), dict) and str(err['info'].get('path', '')).startswith('~')
                  and str(HOME).lower() not in (str(err.get('detail', '')) + ' ' + ' '.join(str(v) for v in err['info'].values())).lower(), 'F18 a refused write: pc_write_denied with the folder in error.info, as ~ (no account name)', err)
            pc('leave')

            # F19 a VIctory folder (and Leonida's) is never written in place: pc_zip_only
            vic = tmp / 'victory' / 'data'
            shutil.copytree(VODKA_COPY, vic / S.TITLE_ID / 'saves')
            code, out, _ = pc('choose', folder=str(vic))
            check(code == 200 and out['game'] is True and out['writable'] is False and out['why'] == 'pc_zip_only',
                  'F19 a VIctory data folder: listed, opened, never written (pc_zip_only)', (code, out.get('why') if isinstance(out, dict) else out))
            pc('forget')

            # F20 the state is made outside app.LOCK: while it reads 14 saves for the first time, the lock stays free
            if CH01.is_dir():
                big = tmp / 'big' / 'data'
                shutil.copytree(CH01, big / S.TITLE_ID / 'saves')
                pc('choose', folder=str(big))
                S._READ.clear()
                pccopy._forget_cache()
                import threading
                waits = []
                done = threading.Event()

                def poll():
                    t0 = time.time()
                    app.public_state()
                    waits.append(('state', time.time() - t0))
                    done.set()
                th = threading.Thread(target=poll)
                th.start()
                while not done.is_set():
                    t0 = time.time()
                    with app.LOCK:
                        pass
                    waits.append(('lock', time.time() - t0))
                    time.sleep(0.02)
                th.join()
                first = next(t for k, t in waits if k == 'state')
                worst = max([t for k, t in waits if k == 'lock'] or [0])
                pccopy._forget_cache()
                t0 = time.time()
                app.public_state()
                again = time.time() - t0
                check(worst < 0.25 and again < first, 'F20 the first read of 14 saves (%.2f s) never holds the app\'s lock (longest wait %.3f s); '
                      'the next one uses what was read (%.2f s)' % (first, worst, again), (first, worst, again))
                pc('forget')
            else:
                print('SKIP F20: no Ch01 copy')

            # F21 a launcher file with a NUL in its folder: no folder, no failure
            bad_appdata = tmp / 'appdata'
            (bad_appdata / 'app.skuza.vodka').mkdir(parents=True)
            (bad_appdata / 'app.skuza.vodka' / 'launcher-config.json').write_text(json.dumps({'paths': {'dataDir': 'C:\\bad\u0000folder'}}), 'utf-8')
            try:
                got = pcplaces.candidates({'APPDATA': str(bad_appdata)}, 'windows')
                ok21 = not any('\u0000' in p for p, _, _ in got) and all(S.data_root(p) is None for p, _, _ in got)   # (pcplaces.found is replaced in this test)
            except Exception as e:
                ok21 = False
                got = repr(e)
            check(ok21, 'F21 a NUL in VODKA\'s launcher file: that folder is left out, nothing fails', got)
    finally:
        app.STATE.clear(); app.STATE.update(old_state)
        app.JOB.clear(); app.JOB.update(old_job)
        app.LOCAL_PREVIOUS.clear()
        pccopy.MEM['session'] = None
        shutil.rmtree(tmp, ignore_errors=True)
    check(tree(REAL) == real_before, 'F14 the real VODKA folder of this PC is exactly as before (never written here)')
    print('\ntest_pccopy_flow: %d checks, %d failed' % (N[0], len(FAILS)))
    if FAILS:
        sys.exit(1)


if __name__ == '__main__':
    main()
