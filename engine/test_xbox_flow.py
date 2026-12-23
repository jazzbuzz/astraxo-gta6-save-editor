# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these lines and every other credit in this file.
"""Xbox cloud saves (Trial), end to end in the engine: download, open in the editor, Prepare, Send to Xbox, Restore backup,
back to the PS5's session. The cloud is a stand-in kept in memory (the idea of Save Garage's tests/test_xbox_cloud.py by
LotteWS, GPL-3.0); the saves in it are real Xbox saves (GTA VI Chapters 1-3 - Save Data on the Desktop). Nothing contacts
Xbox, no server is started, and everything is written to a temporary folder.

Run:  python engine/test_xbox_flow.py
"""
import copy, io, json, os, shutil, sys, tempfile, time, uuid
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import app, money, xboxsave as X
from xbox_cloud.common import GTA6_TITLE_ID, ToolError
from xbox_cloud.controller import Controller

SAVES = Path.home() / 'Desktop' / 'GTA VI Chapters 1-3 - Save Data'
KEYS = Path.home() / 'GTA6SaveEditor' / 'xbox' / 'keys.json'
PICK = ['Ch03 - Xbox story slots/SARC0002-v86', 'Ch01 - Xbox story slots/SARC0015-v580', 'Ch01 - Xbox story slots/SARC0004-v5']
FAILS = []


def check(ok, what, detail=''):
    print(('PASS ' if ok else 'FAIL ') + what + ('' if ok or detail == '' else '  -> %r' % (detail,)), flush=True)
    if not ok:
        FAILS.append(what)


class MemoryStorage:
    """Connected Storage in memory: containers of atoms, an etag per container, one lock."""
    def __init__(self, raws):
        self.target = {'xuid': '1000', 'title_id': GTA6_TITLE_ID, 'scid': '00000000-0000-0000-0000-00007952987a',
                       'pfn': 'Example.Game_0000000000000', 'name': 'Grand Theft Auto VI'}
        self.identity = SimpleNamespace(xuid='1000', validate=lambda: None)
        self.http = SimpleNamespace(audit=SimpleNamespace(environment='mock'), mock=True, close=lambda: None)
        self.objects, self.entries, self.versions, self.writes, self.locked = {}, {}, {}, [], False
        for raw in raws:
            h = X.parse_header(raw)
            self.add(h.slot + ',savedGame', {X.BLOB_DATA: raw, X.BLOB_HEADER: X.save_game_header(raw)})
        self.add('Profile,savedGame', {'settings': b'not a story save'})

    def add(self, name, files):
        atoms = []
        for k, data in files.items():
            ident = str(uuid.uuid4()).upper() + ',binary'
            self.objects[ident] = data
            atoms.append({'name': k, 'atom': ident, 'size': len(data)})
        self.entries[name] = {'atoms': atoms}
        self.versions[name] = 1

    def list_containers(self):
        return ([{'fileName': n, 'displayName': n, 'etag': str(self.versions[n])} for n in self.entries], [])

    def manifest(self, name):
        m = copy.deepcopy(self.entries[name])
        return m, SimpleNamespace(content=json.dumps(m).encode(), headers={'etag': str(self.versions[name])})

    def download(self, atom):
        return self.objects[atom]

    def acquire_lock(self):
        self.locked = True

    def release_lock(self, uploaded=False):
        self.locked = False

    def upload_atom(self, ident, raw, progress):
        self.objects[ident + ',binary'] = raw

    def update(self, container, manifest, etag):
        name = container['fileName']
        if str(self.versions[name]) != etag:
            raise ToolError('stale version')
        self.entries[name] = copy.deepcopy(manifest)
        self.versions[name] += 1
        self.writes.append(name)

    def blob(self, name, which=X.BLOB_DATA):
        return self.objects[next(a['atom'] for a in self.entries[name]['atoms'] if a['name'] == which)]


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


def wait_job(seconds=60):
    end = time.time() + seconds
    while app.JOB['status'] == 'running' and time.time() < end:
        time.sleep(0.05)
    return dict(app.JOB)


def main():
    if not SAVES.is_dir() or not KEYS.is_file():
        print('SKIP: needs %s and %s' % (SAVES, KEYS))
        return
    raws = [(SAVES / p / (p.split('/')[-1].split('-')[0] + '.asav')).read_bytes() for p in PICK]
    tmp = Path(tempfile.mkdtemp(prefix='xbox-flow-'))
    (tmp / 'xbox').mkdir()
    shutil.copyfile(KEYS, tmp / 'xbox' / 'keys.json')
    old_state, old_job = copy.deepcopy(app.STATE), copy.deepcopy(app.JOB)
    ps5 = {'session': str(tmp / 'previous-ps5-session'), 'slots': [], 'user': {'id': 'ps5-user', 'name': 'PS5 user'},
           'entryId': 7, 'title': 'PPSA01234', 'readyToUpload': False, 'exportDir': None}
    try:
        with patch.object(app, 'DATA', tmp):
            app.STATE.update(ps5, localEdit=False)
            app.STATE.pop('xboxCloudSession', None)
            app.JOB.update(status='idle')
            app.LOCAL_PREVIOUS.clear()
            c = Controller(app)
            app.XBOX_CTRL['c'] = c
            cloud = c.storage = MemoryStorage(raws)
            keys = app.xbox_keys()
            check(keys is not None, 'T1 the key file in the data folder reads (xbox_keys)')

            # T2 download: the story saves of the cloud, the profile container stays in the raw backup only
            c.download()
            got = sorted((s['slot'], s['title'], s['percent']) for s in c.saves)
            want = sorted((X.parse_header(r).slot, X.parse_header(r).title, round(X.parse_header(r).percent, 2)) for r in raws)
            check(got == want, 'T2 download: the three story saves with their slot, title and percent; the profile is left out', got)

            # T3 open in the editor: the Xbox saves are the session, the PS5's waits
            c.open_editor()
            slots = app.STATE['slots']
            check(app.xbox_open() and app.STATE['localEdit'] and len(slots) == 3 and all(s['items'] and not s['locked'] for s in slots)
                  and app.LOCAL_PREVIOUS.get('user', {}).get('id') == 'ps5-user',
                  'T3 open: three readable slots in the editor, the PS5 session kept aside', [s['file'] for s in slots])
            st = app.public_state()
            xc = st['xboxCloud']
            check(xc['open'] and xc['editorActive'] and xc['keys'] and len(xc['saves']) == 3 and 'xboxCloudSession' not in st
                  and 'localEdit' not in st and (xc.get('identity') is None or 'xuid' not in xc['identity']),
                  'T3 state: xboxCloud says open, the editor is active, the key is there; no XUID on the page', xc)

            # T4 the PS5's own steps wait while the Xbox saves are open; Xbox upload needs the page's yes. (Never /api/download
            # or /api/pair here: past a broken guard they would start a PS5 job. /api/upload has nothing ready, so it starts none.)
            code, body = post('/api/upload')
            check(code == 409 and body['error'] == 'xbox_ps5_only', 'T4 /api/upload (PS5) while Xbox is open: refused (xbox_ps5_only)', (code, body))
            code, body = post('/api/swap', {'source': 'x', 'slot': slots[0]['file']})
            check(code == 409 and body['error'] == 'xbox_ps5_only', 'T4 /api/swap (Save Swap) while Xbox is open: refused', (code, body))
            code, body = post('/api/mysaves', {})
            check(code == 409 and body['error'] == 'xbox_ps5_only', 'T4 /api/mysaves while Xbox is open: refused', (code, body))
            code, body = post('/api/xbox', {'action': 'upload'})
            check(code == 409 and body['error'] == 'xbox_confirm_needed' and app.JOB['status'] != 'running',
                  'T4 Send to Xbox without the page\'s confirmation: refused, no job', (code, body))
            code, body = post('/api/xbox', {'action': 'prepared'})
            check(code == 409 and body['error'] == 'bad_request', 'T4 Save Garage\'s "prepared" import is not offered', (code, body))

            # T5 Prepare a bank change on the first save through the editor's own job_patch (no GarlicSaves, no PS5)
            slot = next(s for s in slots if s['inner'] == 'SARC0002')
            bank = next(i for i in slot['items'] if i['kind'] == 'bank')
            to = bank['value'] + 1000 if bank['value'] + 1000 <= bank['max'] else bank['value'] - 1000
            app.job_patch(slot['file'], [{'inv': bank['inv'], 'idx': bank['idx'], 'value': bank['value'], 'newValue': to}])
            sess = Path(app.STATE['session'])
            edited = sess / 'edited' / 'SARC0002'
            data = edited.read_bytes() if edited.is_file() else b''
            again = next((i for i in money.scan(data, app.money_policy())['items'] if i['kind'] == 'bank'), {}) if data else {}
            check(slot['modified'] and app.STATE['readyToUpload'] and again.get('value') == to and not (sess / 'mod' / (slot['file'] + '.zip')).exists(),
                  'T5 Prepare: the edited save waits in session/edited, the bank reads the new amount, no PS5 zip', (again.get('value'), to))
            X.check_jsav(data)
            check(app._doctor_src(slot).read_bytes() == data, 'T5 Save Doctor and Inspect save read the prepared file')

            # T6 Restore original on Xbox: the waiting edit goes, nothing was sent
            code, body = post('/api/restore')
            job = wait_job()
            check(code == 200 and job['kind'] == 'xbox-undo' and job['status'] == 'done' and not slot['modified'] and not edited.exists() and not app.STATE['readyToUpload']
                  and cloud.writes == [], 'T6 Restore original: the edit is gone from this PC, the cloud untouched', (code, job.get('error')))
            app.job_patch(slot['file'], [{'inv': bank['inv'], 'idx': bank['idx'], 'value': bank['value'], 'newValue': to}])
            data = edited.read_bytes()

            # T7 Send to Xbox: only the edited container is written, the cloud gives back exactly the edited save
            before = {n: copy.deepcopy(cloud.entries[n]) for n in cloud.entries}
            c.upload()
            up = cloud.blob('SARC0002,savedGame')
            back, h = X.decode(up, keys)
            orig_h = X.parse_header(raws[0])
            check(c.transfer['status'] == 'verified' and cloud.writes == ['SARC0002,savedGame'] and back == data and h.version == X.XBOX
                  and h.slot == orig_h.slot and h.title == orig_h.title and cloud.blob('SARC0002,savedGame', X.BLOB_HEADER) == X.save_game_header(up)
                  and all(cloud.entries[n] == before[n] for n in cloud.entries if n != 'SARC0002,savedGame') and not cloud.locked,
                  'T7 Send to Xbox: one container written, verified, the cloud holds the edited JSAV in an Xbox ASAV (same slot, title, header blob)',
                  (c.transfer, cloud.writes))
            check(c.public()['canRestore'], 'T7 after the send, Restore backup is offered')

            # T8 a new Prepare on the same download is refused: the cloud is newer now
            try:
                app.job_patch(slot['file'], [{'inv': bank['inv'], 'idx': bank['idx'], 'value': bank['value'], 'newValue': to}])
                check(False, 'T8 Prepare after a send: refused')
            except app.Fail as e:
                check(e.code == 'xbox_download_again', 'T8 Prepare after a send: refused (xbox_download_again)', e.code)
            try:
                app._import_slot(slot, data, [])
                check(False, 'T8 _import_slot after a send: refused')
            except app.Fail as e:
                check(e.code == 'xbox_download_again', 'T8 _import_slot after a send: xbox_download_again', e.code)

            # T9 Restore backup: the cloud gets the save of before the send back
            c.upload(restore=True)
            check(c.transfer['status'] == 'verified' and cloud.blob('SARC0002,savedGame') == raws[0],
                  'T9 Restore backup: the cloud holds the original save again, byte for byte')

            # T10 a job that fails says why in the page's words (no real broker is started)
            with patch.object(Controller, 'sign_in', lambda self: (_ for _ in ()).throw(ToolError('Could not start the native Xbox package-context broker'))):
                c.dispatch('signin', {})
                job = wait_job()
            check(job['status'] == 'error' and job['error']['code'] == 'xbox_app_failed', 'T10 the Xbox app not answering: xbox_app_failed', job.get('error'))
            with patch.object(Controller, 'download', lambda self: (_ for _ in ()).throw(ToolError('Cloud save changed since download; download a fresh copy before editing'))):
                c.dispatch('download', {})
                job = wait_job()
            check(job['status'] == 'error' and job['error']['code'] == 'xbox_cloud_changed', 'T10 the cloud changed meanwhile: xbox_cloud_changed', job.get('error'))
            with patch.object(Controller, 'download', lambda self: (_ for _ in ()).throw(OSError('pipe broken'))):
                c.dispatch('download', {})
                job = wait_job()
            check(job['status'] == 'error' and job['error']['code'] == 'xbox_cloud_failed', 'T10 anything else: xbox_cloud_failed with its detail', job.get('error'))

            # T11 leave: the PS5's session is back as it was
            c.dispatch('leave', {})
            job = wait_job()
            check(job['status'] == 'done' and not app.xbox_open() and not app.STATE.get('localEdit') and app.STATE['session'] == ps5['session']
                  and app.STATE['user'] == ps5['user'] and app.STATE['entryId'] == 7 and not c.public()['editorActive'],
                  'T11 leave: the PS5 session, user and entry are back; the Xbox editor is closed', app.STATE.get('session'))
            check(job['kind'] == 'xbox-leave' and [r['m'] for r in job['log']] == ['xbox: the Xbox saves are closed in the editor'],
                  'T11 leave (2.1.12): its task log says the Xbox saves were closed (View logs, Copy log)', job.get('log'))
            c.dispatch('leave', {})
            job = wait_job()
            # no PS5 chosen here. 2.1.11 (the owner: edit a save without the PS5): Save Swap needs no PS5 any more, so the PS5's
            # own Save Swap job runs and refuses the slot itself (bad_slot); never the Xbox's
            code, body = post('/api/swap', {'source': 'none', 'slot': 'no-such-slot'})
            job = wait_job() if code == 200 else {}
            check(code == 200 and job.get('kind') == 'patch' and (job.get('error') or {}).get('code') == 'bad_slot' and not app.xbox_open(),
                  'T11 after leave Save Swap is the PS5\'s again: its own job refuses the slot (here: no PS5 chosen)', (code, body, job.get('error')))
    finally:
        app.STATE.clear(); app.STATE.update(old_state)
        app.JOB.clear(); app.JOB.update(old_job)
        app.LOCAL_PREVIOUS.clear()
        app.XBOX_CTRL['c'] = None
        shutil.rmtree(tmp, ignore_errors=True)
    print('\n%s: %d failed' % ('test_xbox_flow', len(FAILS)))
    if FAILS:
        sys.exit(1)


if __name__ == '__main__':
    main()
