# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
"""Velocity (Trial, 2.1.1, engine/velocity.py and its switch in app.py): every call against a stand-in of Velocity's API on
127.0.0.1 (a spare port; nothing leaves this PC, no PS5). python -I engine/test_velocity.py
  A  the PS5 transfer key: 40 bytes, the job as Velocity's Desktop sends it (address, host id), keys.log
  B  a key job that fails, never ends (timeout, then cancelled), or nobody waits for any more (abort: cancelled at once)
  C  unlock one save: the save's files in out/<image name>, Velocity's own files in .velocity, never beside the save
  D  unlock several at once; one that fails is left out; all failing raises
  E  an archive with a path out of the folder, or not a zip: refused, nothing written outside
  F  lock: the stored zip Velocity gets (no top folder, no .velocity folder, the sidecars at its root), the image back
  G  lock of a save whose original image is not on this PC: RELOCK, nothing sent; a bad account id: refused
  H  Velocity busy (429), unreachable, reachable; save files refused as the real one did on 2026-12-17 (VelocityClosed)
  J  2.1.23: a save GarlicSaves unlocked, locked by Velocity; the geometry's two names (a user's error of 2026-12-20); a worker
     that fails, another one asked; a worker that never finishes; a broken download fetched again, a wrong image refused;
     Cancel while a file goes out; no test job any more; how busy it is (its public page)
  I  app.py: the switch (velocity.json), need_key, svc(), the relay's key source, the unlock cache apart, copies without
     .velocity; unlock_files and lock_save: Velocity where it takes save files, GarlicSaves where it does not (or the save
     came from GarlicSaves); the Free key and Velocity never on together; 2.1.2: no build has the Free key any more (no switch,
     state.sg None, an old switch file changes nothing, a download it made is not opened again)"""
import hashlib
import io
import json
import os
import re
import shutil
import sys
import tempfile
import threading
import time
import zipfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
os.environ.setdefault('GSE_OFFLINE', '1')          # never the real service
import velocity as VV  # noqa: E402

PASSED, FAILED = [], []


def check(ok, name, detail=''):
    (PASSED if ok else FAILED).append(name)
    print(('ok   ' if ok else 'FAIL ') + name + ('' if ok or not detail else '  --  %r' % (detail,)), flush=True)


def raises(fn, *a, **k):
    try:
        fn(*a, **k)
    except VV.VelocityError as e:
        return str(e)
    except Exception as e:                      # noqa: BLE001 (another kind is a failure the checks name)
        return 'OTHER %r' % e
    return None


SFO = b'\x00PSF' + b'\x00' * 60


def geometry(image, me='chives.json'):
    """A worker's geometry file, as the real ones write it (0.4.4: chives.json, 0.4.5: vty.json)."""
    own = [{'path': p, 'uid': 0, 'gid': 0, 'mode': 511} for p in (me, 'SARC0006', 'sce_sys', 'sce_sys/keystone', 'sce_sys/param.sfo')]
    return json.dumps({'schema_version': 1, 'platform': 'PS5', 'title_id': 'PPSA01547', 'save_directory': 'SAVEDATASARC0006', 'save_format': 'ppr',
                       'encrypted_name': 'sdimg_velocity', 'original_image_size_bytes': len(image),
                       'pfs': {'version': 2, 'block_size_bytes': 65536, 'block_count': 128, 'mode_raw': 13, 'backup_header_count': 1, 'fs_ext': 64},
                       'sfo': {'savedata_blocks': 64, 'system_blocks': 64}, 'ownership': own})


def tree_zip(image, top=None, extra=()):
    """What Velocity's worker sends back for a decrypt: the save's files, sce_sys, and its sidecars."""
    b = io.BytesIO()
    pre = (top + '/') if top else ''
    with zipfile.ZipFile(b, 'w') as z:
        z.writestr(pre + 'sce_sys/param.sfo', SFO)
        z.writestr(pre + 'sce_sys/keystone', b'K' * 96)
        z.writestr(pre + 'SARC0006', b'SAVE' + hashlib.sha256(image).digest())
        z.writestr(pre + 'PS5IMAGE', image)
        z.writestr(pre + 'chives.json', geometry(image))
        z.writestr(pre + 'PARAM.SFO', SFO)
        for n, d in extra:
            z.writestr(n, d)
    return b.getvalue()


class Api:
    """A stand-in of api.vty.dev: jobs, artifacts, results, outputs, cancel. mode per operation."""
    def __init__(self):
        self.jobs, self.n, self.mode, self.cancels, self.bodies, self.lock = {}, 0, {}, [], [], threading.Lock()
        self.submit_code = None
        self.closed, self.full = False, 0          # full: so many files are refused, "artifact store full"
        self.fails, self.stuck, self.cut, self.reads = 0, False, 0, 0      # workers that fail first; one that never finishes; downloads cut short
        self.save_bytes, self.probes = 0, 0
        api = self

        class H(BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def _send(self, code, obj=None, raw=None):
                data = raw if raw is not None else json.dumps(obj).encode()
                self.send_response(code)
                self.send_header('Content-Type', 'application/octet-stream' if raw is not None else 'application/json')
                self.send_header('Content-Length', str(len(data)))
                self.end_headers()
                self.wfile.write(data)

            def _job(self):
                m = re.match(r'/v1/jobs/([^/]+)/', self.path)
                j = api.jobs.get(m.group(1)) if m else None
                if not j or self.headers.get('Authorization') != 'Bearer ' + j['token']:
                    return None
                return j

            def do_GET(self):
                if self.path == '/v1/status':
                    return self._send(404, {'error': {'message': 'not found'}})
                if self.path == '/v1/health':
                    return self._send(200, {'ok': True, 'queue': {'queued': 36, 'claimed': 2, 'completed': 433, 'failed': 326}})
                j = self._job()
                if j is None:
                    return self._send(404, {'error': {'message': 'not found'}})
                if self.path.endswith('/result'):
                    with api.lock:
                        j['polls'] += 1
                        mode = j['mode']
                        waiting = j['state'] in ('queued', 'holding') and (j['artifact'] is not None or j['op'] == 'pairing-keys')
                        if waiting and j.get('told'):                    # as the real one: in the queue once, then a worker has it
                            j['state'] = 'claimed'
                        elif waiting:
                            j['told'] = True
                        elif j['state'] == 'claimed' and mode != 'slow' and not api.stuck and j['polls'] >= 2:
                            api.finish(j)
                        st = j['state']
                    return self._send(200, {'job_id': j['id'], 'state': st, 'result': j.get('result')})
                m = re.match(r'/v1/jobs/[^/]+/outputs/(.+)$', self.path)
                if m and m.group(1) in j.get('outs', {}):
                    raw = j['outs'][m.group(1)]
                    api.reads += 1
                    if api.cut > 0:                                  # cut on the way: shorter than Velocity said
                        api.cut -= 1
                        raw = raw[:len(raw) // 2]
                    return self._send(200, raw=raw)
                return self._send(404, {'error': {'message': 'no such output'}})

            def do_POST(self):
                n = int(self.headers.get('Content-Length') or 0)
                body = self.rfile.read(n)
                if self.path == '/v1/jobs':
                    if api.closed and json.loads(body).get('operation') != 'pairing-keys':
                        return self._send(401, {'error': {'message': 'submit token required'}})   # save jobs closed to apps
                    if api.submit_code:
                        return self._send(api.submit_code, {'error': {'message': 'slow down'}})
                    v = json.loads(body)
                    with api.lock:
                        api.n += 1
                        jid = 'api-%d' % api.n
                        api.bodies.append(v)
                        api.jobs[jid] = {'id': jid, 'token': 't%032x' % api.n, 'op': v['operation'], 'body': v, 'state': 'holding',
                                         'artifact': None, 'polls': 0, 'mode': api.mode.get(v['operation'], 'ok')}
                    return self._send(200, {'job_id': jid, 'state': 'holding', 'read_token': api.jobs[jid]['token']})
                if self.path == '/v1/artifacts':
                    if self.headers.get('X-Velocity-Job'):
                        api.save_bytes += len(body)                  # what of a save went to Velocity
                    else:
                        api.probes += 1
                    if api.closed:                                   # as api.vty.dev answered apps on 2026-12-17
                        if not self.headers.get('X-Velocity-Job'):
                            return self._send(401, {'error': {'message': 'submit token required'}})
                        return self._send(400, {'error': {'message': 'save file could not be attached'}})
                    if not self.headers.get('X-Velocity-Job'):
                        return self._send(200, {'artifact_id': 'art-%d' % api.probes})
                    j = api.jobs.get(self.headers.get('X-Velocity-Job') or '')
                    if api.full > 0:
                        api.full -= 1
                        return self._send(400, {'error': {'message': 'artifact store full'}})
                    if not j or self.headers.get('Authorization') != 'Bearer ' + j['token'] or not self.headers.get('X-Velocity-Name'):
                        return self._send(400, {'error': {'message': 'save file could not be attached'}})
                    j['artifact'], j['state'] = body, 'queued'
                    return self._send(200, {'ok': True})
                j = self._job()
                if j is not None and self.path.endswith('/cancel'):
                    j['state'] = 'cancelled'
                    api.cancels.append(j['id'])
                    return self._send(200, {'ok': True, 'state': 'cancelled'})
                return self._send(404, {'error': {'message': 'not found'}})

        self.srv = ThreadingHTTPServer(('127.0.0.1', 0), H)
        self.base = 'http://127.0.0.1:%d' % self.srv.server_address[1]
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()

    def finish(self, j):
        op, mode, b = j['op'], j['mode'], j['body']
        if self.fails > 0 and op != 'pairing-keys':
            self.fails -= 1
            j['state'], j['result'] = 'failed', {'state': 'failed', 'error': {'code': 'IO', 'message': 'failed to mount the save image'}}
            return
        if mode == 'fail':
            j['state'], j['result'] = 'failed', {'state': 'failed', 'error': {'code': 'IO_ERROR', 'message': 'mount failed', 'detail': 'test'}}
            return
        if op == 'pairing-keys':
            j['state'], j['result'] = 'completed', {'state': 'completed', 'keys': self.key(b['client_value'], b['server_value']).hex()}
            return
        if op == 'decrypt':
            img = j['artifact']
            if mode == 'notzip':
                outs = {'save-tree': b'not a zip at all'}
            elif mode == 'evil':
                outs = {'save-tree': tree_zip(img, extra=(('../escaped.txt', b'x'),))}
            elif img.startswith(b'BAD'):
                j['state'], j['result'] = 'failed', {'state': 'failed', 'error': {'message': 'not a save image'}}
                return
            else:
                outs = {'save-tree': tree_zip(img, top='save' if mode == 'top' else None)}
            j['outs'] = outs
            j['state'], j['result'] = 'completed', {'state': 'completed', 'outputs': [{'id': k} for k in outs] + [{'id': 'transform-report'}]}
            return
        if op == 'encrypt':
            z = zipfile.ZipFile(io.BytesIO(j['artifact']))
            j['seen'] = sorted(i.filename for i in z.infolist())
            j['stored'] = all(i.compress_type == zipfile.ZIP_STORED for i in z.infolist())
            need = {'new': 'vty.json'}.get(mode, 'chives.json')      # 'new': a worker that reads vty.json only
            if need not in j['seen']:
                j['state'], j['result'] = 'failed', {'state': 'failed', 'error': {'message': 'PS5 encrypt needs saved image geometry', 'detail': '/data/velocity/work/api-129447/save'}}
                return
            old = z.read('PS5IMAGE')
            img = (b'ASAV' + hashlib.sha256(j['artifact']).digest()).ljust(len(old), b'\x00')
            if mode == 'wrong':
                img = img[:-512]
            j['outs'] = {'save-image': img}
            j['state'], j['result'] = 'completed', {'state': 'completed', 'outputs': [
                {'id': 'save-image', 'media_type': 'application/x-playstation-save-image', 'size_bytes': len(img), 'sha256': hashlib.sha256(img).hexdigest()}]}

    @staticmethod
    def key(c, s):
        return hashlib.sha512(bytes.fromhex(c) + bytes.fromhex(s)).digest()[:40]


def main():
    api = Api()
    VV.POLL, VV.POLL_KEY = 0.05, 0.05
    v = VV.Velocity(base=api.base)
    keylog, unlog = [], []
    v.key_log, v.unlock_log = keylog.append, unlog.append
    v.address = lambda: ('192.0.2.10', 'abcdef0123456789')
    C, S = '11' * 16, '22' * 16

    # ---- A the PS5 transfer key
    print('-- A transfer key', flush=True)
    k = v.derive(C, S)
    check(k == Api.key(C, S) and len(k) == 40, 'A: the 40-byte key Velocity made')
    b = api.bodies[-1]
    check(b == {'platform': 'ps5', 'operation': 'pairing-keys', 'client_value': C, 'server_value': S, 'address': '192.0.2.10',
                'host_id': 'abcdef0123456789'}, 'A: the job as Velocity\'s Desktop sends it (values, the PS5\'s address and host id)', b)
    check(keylog and keylog[-1].startswith('velocity: key ok in'), 'A: one keys.log line, no key in it', keylog[-1:])
    check(keylog and C not in keylog[-1] and k.hex() not in keylog[-1], 'A: the log line holds neither a value nor the key')
    v.address = None
    v.derive(C.upper(), S)
    check('address' not in api.bodies[-1] and api.bodies[-1]['client_value'] == C, 'A: no address known: none sent; hex in lower case')
    check(raises(v.derive, 'zz' * 16, S) is not None and raises(v.derive, C, S[:30]) is not None, 'A: a value that is not 16 bytes: refused')
    n = len(api.bodies)
    raises(v.derive, 'zz', S)
    check(len(api.bodies) == n, 'A: ... and nothing was sent for it')

    # ---- B key jobs that fail, hang, or are no longer wanted
    print('-- B failed, slow, aborted', flush=True)
    api.mode['pairing-keys'] = 'fail'
    e = raises(v.derive, C, S)
    check(e and 'mount failed' in e, 'B: a failed job: VelocityError with Velocity\'s own words', e)
    check(keylog[-1].startswith('velocity: key failed'), 'B: keys.log says it failed')
    api.mode['pairing-keys'] = 'slow'
    t0 = time.monotonic()
    e = raises(v.derive, C, S, timeout=0.6)
    check(e and 'in time' in e and time.monotonic() - t0 < 5, 'B: no key in time: VelocityError at the deadline', e)
    check(api.cancels and api.cancels[-1] == 'api-%d' % api.n, 'B: ... and the job was cancelled (nobody waits for it)')
    stop = {'at': time.monotonic() + 0.3}
    t0 = time.monotonic()
    e = raises(v.derive, C, S, timeout=60, abort=lambda: time.monotonic() > stop['at'])
    check(e and 'nobody waits' in e and time.monotonic() - t0 < 3, 'B: the transfer side hung up: stopped at once', e)
    check(api.cancels[-1] == 'api-%d' % api.n, 'B: ... and that job was cancelled too')
    api.mode['pairing-keys'] = 'ok'

    tmp = Path(tempfile.mkdtemp(prefix='vty-test-'))
    try:
        imgs = []
        for i in range(4):
            p = tmp / 'lib' / ('sdimg_SAVEDATASARC000%d' % i)
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(b'ENCIMAGE%d' % i + os.urandom(5000))
            imgs.append(p)

        # ---- C unlock one save
        print('-- C unlock one', flush=True)
        out = tmp / 'dec'
        steps = []
        got = v.decrypt_many([str(imgs[0])], str(out), on_status=steps.append)
        f = Path(got.get(imgs[0].name, ''))
        check(list(got) == [imgs[0].name] and f == out / imgs[0].name, 'C: {image name: its folder}', got)
        check((f / 'sce_sys' / 'param.sfo').read_bytes() == SFO and (f / 'SARC0006').is_file(), 'C: the save\'s files in it')
        check((f / '.velocity' / 'PS5IMAGE').read_bytes() == imgs[0].read_bytes() and (f / '.velocity' / 'chives.json').is_file(),
              'C: Velocity\'s own files in .velocity (the original image, its geometry)')
        check(not (f / 'PS5IMAGE').exists() and not (f / 'chives.json').exists() and not (f / 'PARAM.SFO').exists(),
              'C: none of them beside the save\'s own files, nor the worker\'s second param.sfo')
        check(not [p for p in out.iterdir() if p.name != imgs[0].name], 'C: nothing else left in the folder (no part files)', list(out.iterdir()))
        check(any('free Velocity worker' in s for s in steps) and any('worker is on it' in s for s in steps), 'C: the page heard the steps', steps)
        check(unlog and unlog[-1].startswith('velocity: unlock ok'), 'C: one unlocks.log line', unlog[-1:])
        b = api.bodies[-1]
        check(b == {'platform': 'ps5', 'operation': 'decrypt', 'inputs': [{'id': 'save', 'artifact_id': 'pending'}]}, 'C: the decrypt job as Velocity\'s Desktop sends it', b)
        api.mode['decrypt'] = 'top'
        got = v.decrypt_many([str(imgs[1])], str(out))
        f = Path(got[imgs[1].name])
        check((f / 'sce_sys' / 'param.sfo').is_file() and (f / '.velocity' / 'PS5IMAGE').is_file() and not (f / 'save').exists(),
              'C: a result with one folder around the save: the same layout')
        api.mode['decrypt'] = 'ok'

        # ---- D several at once
        print('-- D several', flush=True)
        bad = tmp / 'lib' / 'sdimg_SAVEDATASARC0009'
        bad.write_bytes(b'BAD' + os.urandom(100))
        got = v.decrypt_many([str(p) for p in imgs] + [str(bad)], str(tmp / 'dec2'))
        check(sorted(got) == sorted(p.name for p in imgs) and all((Path(x) / 'sce_sys').is_dir() for x in got.values()),
              'D: the four that came back, the failed one left out', sorted(got))
        check(raises(v.decrypt_many, [str(bad), str(bad)], str(tmp / 'dec3')) is not None, 'D: none came back: raised')
        check(raises(v.decrypt_many, [str(bad)], str(tmp / 'dec4')) is not None, 'D: one image that fails: raised')

        # ---- E unsafe or broken archives
        print('-- E unsafe archives', flush=True)
        api.mode['decrypt'] = 'evil'
        e = raises(v.decrypt_many, [str(imgs[2])], str(tmp / 'dec5' / 'x'))
        check(e and 'unsafe' in e and not (tmp / 'dec5' / 'escaped.txt').exists() and not (tmp / 'escaped.txt').exists(),
              'E: a path out of the folder: refused, nothing written outside', e)
        api.mode['decrypt'] = 'notzip'
        e = raises(v.decrypt_many, [str(imgs[2])], str(tmp / 'dec6'))
        check(e and 'no unlocked files' in e, 'E: not a zip: refused', e)
        check(not list((tmp / 'dec6').iterdir()), 'E: ... and no folder or part file left', list((tmp / 'dec6').iterdir()))
        api.mode['decrypt'] = 'ok'

        # ---- F lock
        print('-- F lock', flush=True)
        f = out / imgs[0].name
        ws = tmp / 'mod' / 'ws.zip'
        ws.parent.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(ws, 'w', zipfile.ZIP_DEFLATED) as z:                    # as app.py packs a prepared save
            for p in sorted(f.rglob('*')):
                if p.is_file():
                    z.write(p, p.relative_to(f.parent).as_posix())
            z.writestr(f.name + '/SARC0006', b'EDITED')                              # the edit (a second entry wins in a zip...)
        ws2 = tmp / 'mod' / 'ws2.zip'
        with zipfile.ZipFile(ws2, 'w', zipfile.ZIP_DEFLATED) as z:                   # ...so a clean one: edited save, no .velocity
            z.writestr(f.name + '/sce_sys/param.sfo', SFO)
            z.writestr(f.name + '/sce_sys/keystone', b'K' * 96)
            z.writestr(f.name + '/SARC0006', b'EDITED')
        res = v.encrypt(str(ws2), '0123456789abcdef', str(tmp / 'enc' / 'img'), sidecars=f / '.velocity') if (tmp / 'enc').mkdir() is None else None
        j = api.jobs['api-%d' % api.n]
        check(j['op'] == 'encrypt' and j['body'].get('options') == {'account_id': 'efcdab8967452301'},
              'F: an encrypt job for that account, its bytes the other way round (Velocity writes the number little-endian)', j['body'])
        raw = bytes.fromhex('0123456789abcdef')
        num = j['body']['options']['account_id']
        le = bytes(int(num[(7 - i) * 2:(7 - i) * 2 + 2], 16) for i in range(8))     # what Velocity's decode_account_le writes
        check(le == raw, 'F: ... so the save gets exactly the 8 bytes it had (as GarlicSaves writes them)', le.hex())
        check(j['seen'] == sorted(['PS5IMAGE', 'SARC0006', 'chives.json', 'sce_sys/keystone', 'sce_sys/param.sfo']),
              'F: Velocity got the files at the zip\'s root, its own files with them, no .velocity folder', j.get('seen'))
        check(j['stored'], 'F: stored, no compression (as Velocity packs one)')
        check(res == str(tmp / 'enc' / 'img') and Path(res).read_bytes()[:4] == b'ASAV', 'F: the save image Velocity made, written')
        check(not list((tmp / 'enc').glob('*.vstore.zip')), 'F: the zip it sent is gone')
        v.encrypt(str(ws), '0x0123456789ABCDEF', str(tmp / 'enc' / 'img2'), sidecars=f / '.velocity')
        j = api.jobs['api-%d' % api.n]
        check(not [n for n in j['seen'] if n.startswith('.velocity')] and j['seen'].count('PS5IMAGE') == 1,
              'F: a prepared save that still holds .velocity: left out, the sidecars once', j.get('seen'))
        check(j['body']['options']['account_id'] == 'efcdab8967452301', 'F: account id 0x... and upper case: the same')

        # ---- G lock without sidecars, bad account
        print('-- G refusals', flush=True)
        n = len(api.bodies)
        e = raises(v.encrypt, str(ws2), '0123456789abcdef', str(tmp / 'enc' / 'img3'), sidecars=tmp / 'nothing')
        check(e == VV.RELOCK and len(api.bodies) == n, 'G: a save with no original image and no geometry here: RELOCK, nothing sent', e)
        e = raises(v.encrypt, str(ws2), '0123456789abcdef', str(tmp / 'enc' / 'img3'), sidecars=None)
        check(e == VV.RELOCK, 'G: no sidecar folder given: RELOCK')
        e = raises(v.encrypt, str(ws2), 'user@example', str(tmp / 'enc' / 'img3'), sidecars=f / '.velocity')
        check(e and 'account id' in e and len(api.bodies) == n, 'G: an account id that is not 16 hex: refused, nothing sent', e)

        # ---- H busy, unreachable
        print('-- H busy, unreachable', flush=True)
        api.submit_code = 429
        e = raises(v.derive, C, S)
        check(e and 'busy' in e, 'H: Velocity busy (429): it says so', e)
        api.submit_code = None
        check(v.reachable() is True, 'H: reachable: its API answers (404 in JSON counts)')
        gone = VV.Velocity(base='http://127.0.0.1:9')
        check(gone.reachable() is False, 'H: nothing listens: not reachable')
        e = raises(gone.derive, C, S, timeout=5)
        check(e and 'could not be reached' in e, 'H: a key with Velocity unreachable: says so', e)
        check(v.need_key() is None and v.key, 'H: no key to ask for')
        api.closed = True
        n = len(api.cancels)
        e = None
        try:
            v.decrypt_many([str(imgs[0])], str(tmp / 'dec7'))
        except VV.VelocityClosed as x:
            e = str(x)
        check(e and 'does not take save files' in e and len(api.cancels) == n, 'H: save jobs closed to apps: VelocityClosed at the job, no file sent, nothing to cancel', e)
        e = None
        try:
            v.decrypt_many([str(p) for p in imgs[:3]], str(tmp / 'dec8'))
        except VV.VelocityClosed as x:
            e = str(x)
        check(e is not None, 'H: ... also with several saves at once (VelocityClosed, not a plain failure)')
        check(v.derive(C, S) == Api.key(C, S), 'H: ... while transfer keys still come (no file in those)')
        api.closed = False

        # ---- J 2.1.23
        print('-- J one kind of save folder, workers that fail', flush=True)
        more_checks(api, v, tmp, imgs, SFO)

        # ---- I app.py
        print('-- I app.py', flush=True)
        app_checks(api, tmp)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
        api.srv.shutdown()
    print('test_velocity.py: %d/%d passed' % (len(PASSED), len(PASSED) + len(FAILED)), flush=True)
    return 1 if FAILED else 0


def more_checks(api, v, tmp, imgs, sfo):
    img = imgs[0]
    raw = img.read_bytes()
    # a folder as GarlicSaves leaves it: its two files beside the save, no .velocity
    g = tmp / 'g' / img.name
    (g / 'sce_sys').mkdir(parents=True)
    (g / 'sce_sys' / 'param.sfo').write_bytes(sfo)
    (g / 'SARC0006').write_bytes(b'EDITED')
    (g / 'chives.json').write_bytes(VV.geometry_text(geometry(raw), img.name))
    (g / 'chives.dat').write_bytes(VV.slayer('SARC0006', b'ASAV' + b'x' * 400))
    ws = tmp / 'g' / 'ws.zip'
    with zipfile.ZipFile(ws, 'w') as z:
        for p in sorted(g.rglob('*')):
            if p.is_file():
                z.write(p, p.relative_to(g.parent).as_posix())
        z.writestr(img.name + '/PARAM.SFO', sfo)
    out = str(tmp / 'enc' / 'j1')
    acc = '0123456789abcdef'
    v.encrypt(str(ws), acc, out, folder=g, image=img)
    j = api.jobs['api-%d' % api.n]
    check(j['seen'] == ['PS5IMAGE', 'SARC0006', 'chives.json', 'sce_sys/param.sfo'] and len(Path(out).read_bytes()) == len(raw),
          'J: a save GarlicSaves unlocked is locked by Velocity: the original image and the geometry go along, no chives.dat or PARAM.SFO in the save', j['seen'])
    check(json.loads(zipfile.ZipFile(io.BytesIO(j['artifact'])).read('chives.json'))['original_image_size_bytes'] == len(raw), 'J: ... with the geometry GarlicSaves kept')
    # the user's error of 2026-12-20: a worker that reads the geometry under the other name only
    api.mode['encrypt'] = 'new'
    n, said = api.n, []
    v.encrypt(str(ws), acc, out, folder=g, image=img, on_status=said.append)
    seen = [api.jobs['api-%d' % k]['seen'] for k in range(n + 1, api.n + 1)]
    check(len(seen) == 2 and 'vty.json' not in seen[0] and 'vty.json' in seen[1] and 'chives.json' in seen[1],
          'J: "PS5 encrypt needs saved image geometry": sent again by itself under both names, and locked', (seen, said))
    api.mode['encrypt'] = 'ok'
    api.fails, n = 2, api.n
    v.encrypt(str(ws), acc, out, folder=g, image=img)
    check(api.n - n == 3 and api.fails == 0, 'J: two workers fail: the third one locks it, no error', api.n - n)
    api.fails, n = 9, api.n
    e = raises(v.encrypt, str(ws), acc, str(tmp / 'enc' / 'j2'), folder=g, image=img)
    check(e and api.n - n == VV.SAVE_TRIES and not (tmp / 'enc' / 'j2').exists(), 'J: every worker fails: it ends after %d, nothing written' % VV.SAVE_TRIES, (e, api.n - n))
    api.fails, n = 1, api.n
    got = v.decrypt_many([str(img)], str(tmp / 'jdec'))
    check(list(got) == [img.name] and api.n - n == 2 and api.fails == 0, 'J: an unlock whose worker fails: another worker does it')
    api.fails = 0
    api.mode['encrypt'] = 'wrong'
    Path(out).write_bytes(b'the last good one')
    e = raises(v.encrypt, str(ws), acc, out, folder=g, image=img)
    check(e and 'not a save image' in e and Path(out).read_bytes() == b'the last good one', 'J: an image of another size is never used, the file there stays', e)
    api.mode['encrypt'] = 'ok'
    api.cut, api.reads = 1, 0
    v.encrypt(str(ws), acc, out, folder=g, image=img)
    check(api.reads == 2 and len(Path(out).read_bytes()) == len(raw), 'J: a result cut on its way here is fetched again (its size and sum)', api.reads)
    real, VV.CLAIM_MAX = VV.CLAIM_MAX, 0.3
    api.stuck, n = True, api.n
    e = raises(v.encrypt, str(ws), acc, out, folder=g, image=img)
    check(e and 'did not finish' in e and api.n - n == VV.SAVE_TRIES and len(set(api.cancels[-3:])) == 3, 'J: a worker that takes the job and never ends: cancelled, others asked, then an end', (e, api.n - n))
    api.stuck, VV.CLAIM_MAX = False, real
    # Cancel while a big file goes out
    big = tmp / 'lib' / 'sdimg_SAVEDATASARC0008'
    big.write_bytes(os.urandom(3 << 20))
    parts, stop = [], threading.Event()

    def step(s, sent=0, all=0):
        if s == 'send' and sent:
            parts.append((sent, all))
            if sent > 1 << 20:
                stop.set()
    n, e = len(api.cancels), None
    try:
        v._decrypt_one(str(big), str(tmp / 'jbig'), lambda m: None, abort=stop.is_set, on_step=step)
    except VV.VelocityCancelled as x:
        e = str(x)
    check(e and parts and parts[-1][0] < 3 << 20 and parts[-1][1] == 3 << 20 and len(api.cancels) == n + 1,
          'J: Cancel while the file goes out: it stops there, the job is cancelled at Velocity', (e, parts[-1:], len(api.cancels) - n))
    # no test job, and how busy it is
    n = len(api.bodies)
    w = VV.Velocity(base=api.base)
    check(w.saves_open() is True and len(api.bodies) == n, 'J: is Velocity open? Yes until it refuses a real job: no test job is made for that')
    check(w.health() == {'queued': 36, 'claimed': 2} and VV.Velocity(base='http://127.0.0.1:9').health() is None, 'J: how busy it is, from its public page; None when it does not answer')
    check(VV._artifact_name('x' * 200) == 'x' * 60, 'J: a file name of 60 characters at most (its rule)')
    # on a slow line the newest save must be there first: two files on their way at the same time, never all of them
    now, most, real_up = [0], [0], w._upload

    def up(*a, **k):
        now[0] += 1
        most[0] = max(most[0], now[0])
        time.sleep(0.15)
        try:
            return real_up(*a, **k)
        finally:
            now[0] -= 1
    w._upload = up
    many = []
    for i in range(6):
        p = tmp / ('sdimg_SAVEDATASARC01%02d' % i)
        p.write_bytes(b'ENC' + os.urandom(5000 + i))
        many.append(str(p))
    got = w.decrypt_many(many, str(tmp / 'six'))
    check(len(got) == 6 and most[0] == VV.SEND_AT_ONCE == 2, 'J: six saves: two files on their way at a time, all come back', (len(got), most[0]))
    del w._upload
    pause, VV.FULL_PAUSE = VV.FULL_PAUSE, (0.2, 0.3)
    api.full, n, steps, said = 2, len(api.cancels), [], []
    got = w._decrypt_one(many[1], str(tmp / 'room'), said.append, on_step=lambda s, **k: steps.append((s, k.get('wait'))))
    check(Path(got).is_dir() and [s for s in steps if s[0] == 'full'] == [('full', 0.2), ('full', 0.3)] and len(api.cancels) == n + 2 and any('no room' in m for m in said),
          'J: "artifact store full" (live, 2026-12-21): the refused job is given back, the save sent again after a pause until there is room', (steps, len(api.cancels) - n))
    api.full = 99
    t0 = time.monotonic()
    e = raises(w._decrypt_one, many[1], str(tmp / 'room2'), said.append, end=time.monotonic() + 5.5)
    check(e and 'no room' in e and time.monotonic() - t0 < 4, 'J: ... and no longer than the task has time: it says why', (e, round(time.monotonic() - t0, 1)))
    api.full = 0
    VV.FULL_PAUSE = pause
    stop = threading.Event()
    held = [w._slots.acquire(timeout=1) for _ in range(VV.SEND_AT_ONCE)]
    threading.Timer(0.4, stop.set).start()
    n = len(api.cancels)
    e = raises(w._decrypt_one, many[0], str(tmp / 'late'), lambda m: None, abort=stop.is_set)
    for _ in held:
        w._slots.release()
    check(all(held) and e and 'waits' in e and len(api.cancels) == n + 1, 'J: Cancel while a save waits for its turn to be sent: it stops there, and its job is cancelled at Velocity', (e, len(api.cancels) - n))
    # both kinds of folder become the same one
    t = tmp / 'twin' / img.name
    (t / '.velocity').mkdir(parents=True)
    (t / 'SARC0006').write_bytes(b'JSAV')
    (t / '.velocity' / 'vty.json').write_text(geometry(raw, 'vty.json'), 'utf-8')
    (t / '.velocity' / 'ASAV.template').write_bytes(b'ASAV' + b'x' * 400)
    ok = VV.twin(t, img.name)
    check(ok and (t / 'chives.dat').read_bytes() == (g / 'chives.dat').read_bytes() and (t / 'chives.json').read_bytes() == (g / 'chives.json').read_bytes(),
          'J: a save 2.1.22 unlocked with Velocity gets GarlicSaves\' two files, the same bytes')
    kit = VV.lock_kit(t, img)
    check(kit and kit['image'] == str(img) and kit['key'] is None and kit['template'] == b'ASAV' + b'x' * 400, 'J: what Velocity needs to lock it is found: the image, the geometry, the container', kit and {k: str(x)[:40] for k, x in kit.items()})
    check(VV.lock_kit(t, tmp / 'nothing') is None and VV.lock_kit(tmp, img) is None, 'J: no original image, or no geometry: it cannot (nothing is sent)')
    other = tmp / 'lib' / 'other'
    other.write_bytes(raw + b'1')
    check(VV.lock_kit(t, other) is None, 'J: an image of another size than the geometry says: not this save\'s')


def app_checks(api, tmp):
    import app
    # its own switch file: other tests run beside this one in the same data folder (test_sgbridge's Free key on turns
    # Velocity off in velocity.json), so the switch of this test is a file of its own
    real_file, real_logs = app.VELOCITY_FILE, (app.V.key_log, app.V.unlock_log)
    app.VELOCITY_FILE = tmp / 'velocity.json'
    app.V.key_log = app.V.unlock_log = lambda m: None      # nothing written in the project's data folder (test_no_key Z)
    was = None
    key0, cfg0 = app.G.key, dict(app.CFG)
    server0, bridge0 = app.G.server, (app.BRIDGE_OK, app.BRIDGE_FILE)
    app.G.server = 'http://127.0.0.1:9'         # velocity_set's network check of GarlicSaves (a thread): loopback, nobody listens
    try:
        app.VELOCITY_FILE.unlink(missing_ok=True)
        check(app.velocity_on() is True and app.svc() is app.V, 'I: 2.1.21 no switch file: Velocity on (the owner: "Only use velocity")')
        app.VELOCITY_FILE.write_text('{"on": false}', 'utf-8')
        check(app.velocity_on() is False and app.svc() is app.G, 'I: the switch turned off: GarlicSaves works, as before')
        app.G.key = None
        e = None
        try:
            app.need_key()
        except app.Fail as x:
            e = x.code
        check(e == 'no_key', 'I: off and no GarlicSaves key: no_key as before')
        app.V.base = api.base                       # the stand-in, never the real api.vty.dev (velocity_set checks it is reachable)
        app.velocity_set(True)
        check(json.loads(app.VELOCITY_FILE.read_text('utf-8')) == {'on': True, 'only_garlic': False} and app.velocity_on(), 'I: the switch on: velocity.json {"on": true, "only_garlic": false}')
        check(app.svc() is app.V, 'I: ... Velocity works now (svc)')
        app.V.saves_ok = False
        try:
            app.need_key(keys_only=True)
            ok = True
        except app.Fail:
            ok = False
        check(ok, 'I: ... and no GarlicSaves key is needed for a task of transfer keys only (pairing, Refresh, Upload)')
        e = None
        api.closed, app.V._probe = True, None       # Velocity takes no save jobs (as on 2026-12-17): learned from a real one
        raises(app.V.decrypt_many, [__file__], str(tmp / 'refused'))
        try:
            app.need_key()
        except app.Fail as x:
            e = x.code
        check(e == 'no_key', 'I: ... but a download still needs it once Velocity refused a save job (GarlicSaves does those)', e)
        api.closed, app.V._probe = False, None      # 2.1.21: Velocity takes them
        n = len(api.bodies)
        try:
            app.need_key()
            ok = True
        except app.Fail:
            ok = False
        check(ok and len(api.bodies) == n, 'I: 2.1.21 ... and needs none while Velocity unlocks and locks (2.1.23: no test job for that)')
        app.V._probe = None
        app.V.saves_ok = True
        try:
            app.need_key()
            ok = True
        except app.Fail:
            ok = False
        app.V.saves_ok = False
        check(ok, 'I: ... and needs none once Velocity unlocked a save in this run')
        src = app._KeySource()
        src.need_key()
        k = src.derive('11' * 16, '22' * 16, timeout=20)
        check(k == Api.key('11' * 16, '22' * 16), 'I: the relay\'s key source asks Velocity for the PS5 transfer key')
        check(str(app._unlocked('sdimg_SAVEDATASARC0001', 'abc')).endswith('abc-sdimg_SAVEDATASARC0001'), 'I: 2.1.23 one unlock cache, whoever unlocked the save')
        d = tmp / 'slot'
        (d / 'sce_sys').mkdir(parents=True)
        (d / 'sce_sys' / 'param.sfo').write_bytes(SFO)
        (d / '.velocity').mkdir()
        (d / '.velocity' / 'PS5IMAGE').write_bytes(b'x')
        shutil.copytree(d, tmp / 'copy', ignore=app.NO_SIDE)
        check((tmp / 'copy' / 'sce_sys' / 'param.sfo').is_file() and not (tmp / 'copy' / '.velocity').exists(), 'I: a copy of a save folder leaves .velocity out (NO_SIDE)')
        z = tmp / 'p.zip'
        with zipfile.ZipFile(z, 'w') as zf:
            zf.writestr('slot/SARC0001', b'x')
        calls = []
        real_enc, real_dec = app.G.encrypt, app.G.decrypt_many
        app.G.encrypt = lambda *a, **k: calls.append(('G.encrypt', a[1])) or 'garlic'
        app.G.decrypt_many = lambda files, out, **k: calls.append(('G.decrypt', len(files))) or {}
        try:
            app.VELOCITY_FILE.write_text('{"on": false, "only_garlic": true}', 'utf-8')
            r = app.lock_save(z, '0123456789abcdef', tmp / 'o', d)
            check(r == 'garlic' and calls == [('G.encrypt', '0123456789abcdef')], 'I: GarlicSaves only: lock_save asks GarlicSaves', calls)
            app.VELOCITY_FILE.write_text('{"on": true}', 'utf-8')
            del calls[:]
            img_dir = tmp / 'u'
            img_dir.mkdir()
            img = img_dir / 'sdimg_SAVEDATASARC0003'
            img.write_bytes(b'ENC' + os.urandom(5000))
            got = app.unlock_files([str(img)], str(tmp / 'udec'), lambda m: None, lambda m: None)
            f = Path(got[img.name])
            check(not calls and (f / '.velocity' / 'PS5IMAGE').is_file(), 'I: unlock_files with the switch on: Velocity unlocks (where it takes save files)', calls)
            ws = tmp / 'w.zip'
            with zipfile.ZipFile(ws, 'w') as zf:
                zf.writestr(f.name + '/sce_sys/param.sfo', SFO)
                zf.writestr(f.name + '/SARC0006', b'EDITED')
            r = app.lock_save(ws, '0123456789abcdef', tmp / 'o2', f)
            check(not calls and Path(r).read_bytes()[:4] == b'ASAV', 'I: lock_save of a save Velocity unlocked, no GarlicSaves key: Velocity locks it', calls)
            # 2.1.23, the whole way of a download with the real client. A live run on 2026-12-21 found what the stand-ins of
            # test_smart could not: nobody made the folder the saves come back to, so every unlock failed after the wait
            sess, real_read, real_unl = tmp / 'sess', app.read_slot, app.UNLOCKED
            (sess / 'orig').mkdir(parents=True)
            files = [sess / 'orig' / ('sdimg_SAVEDATASARC%04d' % i) for i in (1, 2, 3)]
            for i, p in enumerate(files):
                p.write_bytes(b'ENC' + os.urandom(5000 + i))
            app.read_slot = lambda name, top, standalone=False: {'file': name, 'dir': str(top), 'locked': not (Path(top) / 'sce_sys' / 'param.sfo').is_file()}
            app.UNLOCKED = tmp / 'ucache'
            app.UNLOCKED.mkdir()
            try:
                app.JOB.update(id=77, status='running', stage='decrypting')
                got = app.unlock_slots(sess, files)
                check(sorted((s['file'], s['locked']) for s in got) == [(p.name, False) for p in files] and app.LAST_UNLOCK['left'] == [] and not calls
                      and not (sess / 'dec' / '.work').exists() and sorted(p.name for p in (sess / 'dec').iterdir()) == [p.name for p in files],
                      'I: a download with no GarlicSaves key, the real client: every save comes back into its folder, nothing half-made stays', (got, app.LAST_UNLOCK))
                again = tmp / 'sess2'
                n = len(api.bodies)
                got = app.unlock_slots(again, files)
                check(len(got) == 3 and len(api.bodies) == n, 'I: ... and the same saves again come from this PC: no job')
            finally:
                app.read_slot, app.UNLOCKED = real_read, real_unl
                app.JOB.update(status='idle', stage=None)
            tries = []
            real_replace = os.replace
            VV.os.replace = lambda a, b: (_ for _ in ()).throw(PermissionError(5, 'held')) if Path(a).name.endswith('.vpart') and not tries.append(1) and len(tries) < 3 else real_replace(a, b)
            try:
                f2 = Path(app.unlock_files([str(img)], str(tmp / 'uheld'), lambda m: None, lambda m: None)[img.name])
                check(len(tries) == 3 and (f2 / 'sce_sys' / 'param.sfo').is_file(), 'I: an antivirus holds the new files for a moment: tried again, the save is not lost', tries)
            finally:
                VV.os.replace = real_replace
            api.closed = True
            app.V.saves_closed, app.V._probe = False, None
            sent, probes = api.save_bytes, api.probes
            got = app.unlock_files([str(img)], str(tmp / 'udec2'), lambda m: None, lambda m: None)
            check(calls == [('G.decrypt', 1)] and app.V.saves_closed is True, 'I: Velocity refuses save files: GarlicSaves unlocks them, as before', calls)
            check(api.save_bytes == sent, 'I: ... refused at the job, before the file: not one byte of the save went to Velocity',
                  (api.save_bytes - sent, api.probes - probes))
            del calls[:]
            n, probes = len(api.bodies), api.probes
            app.unlock_files([str(img)], str(tmp / 'udec3'), lambda m: None, lambda m: None)
            check(calls == [('G.decrypt', 1)] and len(api.bodies) == n and api.probes == probes, 'I: ... and later unlocks go to GarlicSaves at once (the answer is kept: nothing sent, not even the probe)', calls)
            api.closed = False
            app.V._probe = (app.V._probe[0] - VV.CLOSED_FOR - 1, False)
            del calls[:]
            got = app.unlock_files([str(img)], str(tmp / 'udec5'), lambda m: None, lambda m: None)
            check(not calls and app.V.saves_ok, 'I: 15 minutes later Velocity takes save files again: asked again, and Velocity unlocks', calls)
            app.V.saves_closed, app.V._probe = False, None
            app.velocity_set(False)
            del calls[:]
            app.unlock_files([str(img)], str(tmp / 'udec4'), lambda m: None, lambda m: None)
            check(calls == [('G.decrypt', 1)], 'I: the switch off: GarlicSaves unlocks', calls)
            del calls[:]
            (f / 'chives.dat').write_bytes(VV.slayer('SARC0006', b'ASAV' + b'x' * 400))
            app.lock_save(ws, '0123456789abcdef', tmp / 'o3', f)
            check(calls == [('G.encrypt', '0123456789abcdef')], 'I: 2.1.23 ... and locks a save that Velocity unlocked too (before: Velocity only)', calls)
            app.velocity_set(True)
        finally:
            app.G.encrypt, app.G.decrypt_many = real_enc, real_dec
        st = app.public_state() if hasattr(app, 'public_state') else {}
        check({k: v for k, v in (st.get('velocity') or {}).items() if k != 'saves'} == {'on': True, 'onlyGarlic': False, 'mode': 'auto'}
              and st['velocity'].get('saves') is True, 'I: the page sees the switch (state.velocity: Automatic, and whether Velocity takes saves)', st.get('velocity'))
        app.velocity_request({'onlyGarlic': True})
        st = app.public_state()
        check({k: v for k, v in (st.get('velocity') or {}).items() if k != 'saves'} == {'on': False, 'onlyGarlic': True, 'mode': 'garlic'} and app.svc() is app.G, 'I: 2.1.8 GarlicSaves only: the page sees it (state.velocity.onlyGarlic), Velocity off', st.get('velocity'))
        app.velocity_request({'on': True})
        check(dict(app.public_state().get('velocity'), saves=None) == {'on': True, 'onlyGarlic': False, 'saves': None, 'mode': 'auto'}, 'I: 2.1.8 ... and Velocity on turns it off again')
        # 2.1.23: the three choices
        got = []
        for m in ('velocity', 'garlic', 'auto'):
            app.velocity_request({'mode': m})
            got.append((app.service_mode(), app.velocity_on(), app.garlic_only(), app.velocity_only()))
        check(got == [('velocity', True, False, True), ('garlic', False, True, False), ('auto', True, False, False)], 'I: 2.1.23 Automatic, Velocity only, GarlicSaves only', got)
        app.G.key = 'stand-in key'
        app.velocity_request({'mode': 'velocity'})
        one = app._KeySource.order()
        app.velocity_request({'mode': 'auto'})
        both = app._KeySource.order()
        app.G.key = None
        check(one == [app.V] and both == [app.V, app.G], 'I: ... Velocity only never asks GarlicSaves; Automatic has both', (len(one), len(both)))
        bad = 0
        for body in ({'mode': 'both'}, {'mode': 1}, {'mode': 'auto', 'on': True}, {'mode': None}):
            try:
                app.velocity_request(body)
            except app.Fail as x:
                bad += x.code == 'bad_request'
        check(bad == 4 and app.service_mode() == 'auto', 'I: ... any other request is refused', bad)
        app.VELOCITY_FILE.write_text('{"on": false, "only_garlic": false}', 'utf-8'); app.services_migrate(); a = app.service_mode()
        app.VELOCITY_FILE.write_text('{"on": false, "only_garlic": true}', 'utf-8'); app.services_migrate(); b = app.service_mode()
        app.VELOCITY_FILE.write_text('{"on": true}', 'utf-8'); app.services_migrate(); c = app.service_mode()
        check((a, b, c) == ('auto', 'garlic', 'auto'), 'I: ... an older switch file at the start: Automatic; GarlicSaves only stays', (a, b, c))
        app.velocity_set(False)
        check(app.velocity_on() is False and app.svc() is app.G and str(app._unlocked('n', 'f')).endswith('f-n'), 'I: off again: GarlicSaves, its cache as before')
        app.JOB['status'] = 'running'
        e = None
        try:
            app.velocity_set(True)
        except app.Fail as x:
            e = x.code
        app.JOB['status'] = 'done'
        check(e == 'busy' and app.velocity_on() is False, 'I: not while a task runs (busy)')
        # 2.1.2 (the owner, 2026-12-18: "remove the save garage made by NotHGM ... Remove it"): no build has the Free key any
        # more. An old switch file that says on changes nothing; the switch is refused; Velocity's switch is there
        app.BRIDGE_FILE = tmp / 'sg_bridge.json'
        app.BRIDGE_FILE.write_text(json.dumps({'on': True}), 'utf-8')
        st = app.public_state()
        e = None
        try:
            app.sg_switch(True)
        except app.Fail as x:
            e = x.code
        check(app.BRIDGE_OK is False and st.get('sg') is None and app.bridge_on() is False and e == 'bad_request' and dict(st.get('velocity') or {}, saves=None) == {'on': False, 'onlyGarlic': False, 'saves': None, 'mode': 'off'},
              'I: this build has no Free key: no switch (state.sg None), off even with an old sg_bridge.json that says on, refused; the Velocity switch is there',
              (app.BRIDGE_OK, st.get('sg'), e, st.get('velocity')))
        # ... and the last download, when the Free key made it, is not opened again (it could go back only through Save Garage)
        sess = tmp / 'console' / 'sessions' / time.strftime('%Y%m%d-%H%M%S')
        sess.mkdir(parents=True)
        (sess / 'account.json').write_text('{}', 'utf-8')
        (sess / 'bridge.json').write_text(json.dumps({'key': 'abc/20260102-030405', 'hostId': '0A1B2C3D4E5F'}), 'utf-8')
        real_cd, sess0 = app.console_dir, app.STATE.get('session')
        app.console_dir = lambda: tmp / 'console'
        app.STATE['session'] = e = None
        try:
            app.restore_session()
        except Exception as x:                  # noqa: BLE001 (it went on to read the download: a failure the check names)
            e = repr(x)
        finally:
            app.console_dir = real_cd
        check(e is None and app.STATE.get('session') is None, 'I: ... a download the Free key made is not opened again after the update: the user downloads again',
              (e, app.STATE.get('session')))
        app.STATE['session'] = sess0
        app.BRIDGE_OK = True                    # its code is kept (test_sgbridge, test_sginstall): turned on here for this one check
        try:
            app.VELOCITY_FILE.write_text(json.dumps({'on': True}), 'utf-8')
            started = []
            real = app.threading.Thread
            app.threading.Thread = lambda *a, **k: type('T', (), {'start': lambda self: started.append(k.get('target'))})()
            try:
                app.sg_switch(True)
            finally:
                app.threading.Thread = real
            check(app.velocity_on() is False and started, 'I: the Free key on turns Velocity off (never both)')
            with app.LOCK:
                app.SG_SETUP.update(step=None)
        finally:
            app.BRIDGE_OK = bridge0[0]
    finally:
        app.G.key = key0
        app.G.server = server0
        app.BRIDGE_OK, app.BRIDGE_FILE = bridge0
        app.CFG.clear(); app.CFG.update(cfg0)
        app.VELOCITY_FILE = real_file
        app.V.key_log, app.V.unlock_log = real_logs


if __name__ == '__main__':
    sys.exit(main())
