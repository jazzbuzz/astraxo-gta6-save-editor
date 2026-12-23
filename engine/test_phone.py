# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
r"""Use on phone (owner's ask 2026-12-02): the phone's own door into the editor. A plain script, PASS/FAIL counts, exit 0
only when every check passes. No PS5, no GarlicSaves, no home network: the phone door is opened on 127.0.0.1 (the test
switch PHONE_TEST_LOOPBACK; the real one binds this PC's home-network address), every folder is under testdata\phone.

  A qr          engine\qr.py: QR codes OpenCV reads back exactly (when OpenCV is installed), L and M, versions 1-10
  B owner       the user build cannot start it; the PC page's state says whether it is there and on, never the key
  C door        nothing without the key (page, /api/state, /api/ping); a wrong key opens nothing; the right key sets an
                HttpOnly SameSite=Lax cookie once (the phone opens the link from its camera app: a Strict cookie is
                not sent on the redirect after it); then the API answers; a wrong Host or Origin is refused
  D pc only     Quit, the folder dialog, opening pages/folders on the PC and phone on/off are refused from the phone
  E folders     /api/fs_list: the places, then a folder's subfolders and save-like files only (no hidden, no .secrets,
                no other files); a .secrets path is refused
  F upload      a file from the phone is kept as data in the phone inbox under a safe name, then Save Swap's folder job
  G stop        Stop closes the door; a new start makes a new key and the old cookie opens nothing
  H pc door     the PC page's door is unchanged: a request with another Host is still refused
"""
import json, os, shutil, sys, threading, time, urllib.error, urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.stdout.reconfigure(errors='replace')
import app, qr  # noqa: E402

PASSED, FAILED = [], []
TMP = HERE / 'testdata' / 'phone' / ('tmp-%d' % os.getpid())


def check(ok, name, detail=''):
    (PASSED if ok else FAILED).append(name)
    if not ok:
        print('    FAIL', name, ('-- ' + str(detail)[:300]) if detail != '' else '', flush=True)


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None


OP = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect)


def call(port, path, method='GET', body=None, headers=None, raw=None):
    h = {'Host': '127.0.0.1:%d' % port}
    h.update(headers or {})
    data = raw if raw is not None else (json.dumps(body).encode() if body is not None else None)
    if data is not None and 'Content-Type' not in h:
        h['Content-Type'] = 'application/json'
    r = urllib.request.Request('http://127.0.0.1:%d%s' % (port, path), data=data, headers=h, method=method)
    try:
        with OP.open(r, timeout=20) as f:
            return f.status, dict(f.headers), f.read()
    except urllib.error.HTTPError as e:
        return e.code, dict(e.headers), e.read()


def js(b):
    try:
        return json.loads(b or b'{}')
    except ValueError:
        return {}


def case_qr():
    print('-- A qr', flush=True)
    try:
        import cv2, numpy as np
    except ImportError:
        print('    (OpenCV not installed: decode checks skipped)')
        cv2 = None
    texts = ['http://192.168.1.23:47201/p/' + 'k' * 32, 'HELLO', 'x' * 120]
    for ecl in ('L', 'M'):
        for t in texts:
            rows = qr.matrix(t, ecl)
            n = len(rows)
            check(n in range(21, 58, 4) and all(len(r) == n and set(r) <= {'0', '1'} for r in rows),
                  'A %s %d chars: a square of 0/1, version 1-10' % (ecl, len(t)))
            if cv2 is not None:
                img = np.full(((n + 8) * 6, (n + 8) * 6), 255, np.uint8)
                for y, r in enumerate(rows):
                    for x, c in enumerate(r):
                        if c == '1':
                            img[(y + 4) * 6:(y + 5) * 6, (x + 4) * 6:(x + 5) * 6] = 0
                got, _, _ = cv2.QRCodeDetector().detectAndDecode(img)
                check(got == t, 'A %s %d chars: OpenCV reads it back exactly' % (ecl, len(t)), got[:40])
    try:
        qr.matrix('x' * 400, 'M'); check(False, 'A too long text is refused')
    except ValueError:
        check(True, 'A too long text is refused')


def main():
    shutil.rmtree(TMP, ignore_errors=True)
    TMP.mkdir(parents=True)
    case_qr()
    app.phone_ip = lambda: '127.0.0.1'
    app.PHONE_TEST_LOOPBACK = True
    app.PHONE_INBOX = TMP / 'inbox'
    jobs = []
    real_start_job = app.start_job
    app.start_job = lambda kind, fn: jobs.append((kind, fn)) or {'kind': kind}

    # B owner
    print('-- B owner', flush=True)
    app.OWNER_BUILD = False
    try:
        app.phone_start(); check(False, 'B user build: start refused')
    except app.Fail as e:
        check(e.code == 'not_found', 'B user build: start refused', e.code)
    check(app.PHONE['srv'] is None and app.public_state()['phone'] == {'available': False, 'on': False, 'seen': 0},
          'B user build: off, and the state says not available', app.public_state().get('phone'))
    app.OWNER_BUILD = True
    info = app.phone_start()
    port, key = app.PHONE['port'], app.PHONE['key']
    try:
        check(info['on'] and info['url'] == 'http://127.0.0.1:%d/p/%s' % (port, key) and 47200 <= port < 47300
              and len(key) >= 32, 'B owner: on, the link holds the key, a port in 47200-47299', info.get('url'))
        st = app.public_state()
        check(st['phone'] == {'available': True, 'on': True, 'seen': 0} and key not in json.dumps(st),
              'B the state says on, and never holds the key')
        check(app.phone_start()['url'] == info['url'], 'B a second start keeps the same door and key')

        # C door
        print('-- C door', flush=True)
        c, h, b = call(port, '/')
        check(c == 403 and b'Scan the QR code again' in b, 'C no key: the page says scan again', c)
        check(call(port, '/api/state')[0] == 401, 'C no key: /api/state 401')
        check(call(port, '/api/ping')[0] == 401, 'C no key: even /api/ping 401')
        check(call(port, '/api/download', 'POST', {})[0] == 401, 'C no key: a POST 401')
        check(call(port, '/p/' + 'x' * len(key))[0] == 403, 'C a wrong key opens nothing')
        c, h, b = call(port, '/p/' + key)
        ck = h.get('Set-Cookie', '')
        check(c == 302 and h.get('Location') == '/' and ck.startswith('gse_phone=%s;' % key) and 'HttpOnly' in ck
              and 'SameSite=Lax' in ck, 'C the right key: 302 to / with an HttpOnly SameSite=Lax cookie (sent on the camera app redirect)', (c, ck))
        cookie = {'Cookie': 'gse_phone=' + key}
        c, h, b = call(port, '/api/state', headers=cookie)
        check(c == 200 and isinstance(js(b).get('slots'), list), 'C with the cookie: /api/state answers', c)
        check(call(port, '/', headers=cookie)[0] == 200, 'C with the cookie: the page itself')
        check(app.PHONE['seen'] > 0 and app.PHONE['phones'] == 1, 'C the PC page sees the phone (seen, phones 1)')
        check(call(port, '/api/state', headers=dict(cookie, Host='evil.example:%d' % port))[0] == 403,
              'C another Host (DNS rebinding) is refused')
        check(call(port, '/api/fs_list', 'POST', {}, headers=dict(cookie, Origin='http://evil.example'))[0] == 403,
              'C another Origin is refused')
        check(call(port, '/api/state', headers={'Cookie': 'gse_phone=nope'})[0] == 401, 'C a wrong cookie: 401')

        # D pc only
        print('-- D pc only', flush=True)
        for p in ('/api/quit', '/api/pick_folder', '/api/garlic_site', '/api/garlic_login', '/api/open_export',
                  '/api/open_credit', '/api/phone_start', '/api/phone_stop', '/api/phone_info'):
            c, h, b = call(port, p, 'POST', {}, headers=cookie)
            check(c == 409 and js(b).get('error') == 'phone_pc_only', 'D %s refused from the phone' % p, (c, b[:80]))
        check(app.PHONE['srv'] is not None, 'D the door is still open after those')

        # E folders
        print('-- E folders', flush=True)
        c, h, b = call(port, '/api/fs_list', 'POST', {'path': ''}, headers=cookie)
        names = [x['name'] for x in js(b).get('places', [])]
        check(c == 200 and 'Desktop' in names and 'Documents' in names, 'E the places to start', names)
        f = TMP / 'pick'
        (f / 'Sub').mkdir(parents=True); (f / '.secrets').mkdir(); (f / '.hidden').mkdir()
        for n in ('SARC0004', 'memory.dat', 'sdimg_SAVEDATASARC0000', 'saves.zip', 'notes.txt', 'config.json', 'a.exe'):
            (f / n).write_bytes(b'x')
        c, h, b = call(port, '/api/fs_list', 'POST', {'path': str(f)}, headers=cookie)
        d = js(b)
        check(c == 200 and [x['name'] for x in d.get('dirs', [])] == ['Sub'], 'E only the visible subfolder (no .secrets, no hidden)', d.get('dirs'))
        check(sorted(x['name'] for x in d.get('files', [])) == ['SARC0004', 'memory.dat', 'saves.zip', 'sdimg_SAVEDATASARC0000'],
              'E only save-like files and ZIPs', d.get('files'))
        check(d.get('parent') == str(f.parent) and d.get('path') == str(f), 'E the folder and its parent')
        c, h, b = call(port, '/api/fs_list', 'POST', {'path': str(f / '.secrets')}, headers=cookie)
        check(c == 409 and js(b).get('error') == 'phone_no_folder', 'E a .secrets path is refused', (c, b[:80]))
        check(call(port, '/api/fs_list', 'POST', {'path': str(f / 'nope')}, headers=cookie)[0] == 409, 'E a missing folder is refused')

        # F upload
        print('-- F upload', flush=True)
        jobs.clear()
        c, h, b = call(port, '/api/phone_upload', 'POST', raw=b'PK\x03\x04 a zip', headers=dict(cookie, **{
            'Content-Type': 'application/octet-stream', 'X-File-Name': '..%2F..%2Fevil%20save%3F.zip'}))
        kept = list((TMP / 'inbox').rglob('*'))
        files = [x for x in kept if x.is_file()]
        check(c == 200 and jobs and jobs[0][0] == 'swap_folder', 'F the upload starts the Save Swap folder job', (c, b[:120]))
        check(len(files) == 1 and files[0].name == 'evil save_.zip' and files[0].read_bytes() == b'PK\x03\x04 a zip'
              and (TMP / 'inbox') in files[0].parents, 'F kept in the inbox under a safe name, bytes as sent', [str(x) for x in files])
        c, h, b = call(port, '/api/phone_upload', 'POST', raw=b'', headers=dict(cookie, **{'Content-Type': 'application/octet-stream'}))
        check(c == 409, 'F an empty upload is refused', c)
        check(call(port, '/api/phone_upload', 'POST', raw=b'x', headers={'Content-Type': 'application/octet-stream'})[0] == 401,
              'F no key: upload refused')

        # G stop
        print('-- G stop', flush=True)
        app.phone_stop()
        time.sleep(0.5)
        try:
            call(port, '/api/state', headers=cookie)
            down = False
        except OSError:
            down = True
        check(down and app.PHONE['key'] is None and app.public_state()['phone']['on'] is False, 'G Stop closes the door')
        info2 = app.phone_start()
        check(app.PHONE['key'] != key, 'G a new start makes a new key')
        check(call(app.PHONE['port'], '/api/state', headers=cookie)[0] == 401, 'G the old cookie opens nothing')
        check(call(app.PHONE['port'], '/p/' + key)[0] == 403, 'G the old QR link opens nothing')
    finally:
        app.phone_stop()

    # H pc door
    print('-- H pc door', flush=True)
    srv = ThreadingHTTPServer(('127.0.0.1', 0), app.H)
    pp = srv.server_address[1]
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        check(call(pp, '/api/ping')[0] == 200, 'H the PC door answers 127.0.0.1')
        check(call(pp, '/api/ping', headers={'Host': '192.168.1.23:%d' % pp})[0] == 403, 'H the PC door still refuses another Host')
        c, h, b = call(pp, '/api/phone_info', 'POST', {})
        check(c == 200 and js(b).get('on') is False, 'H the PC page can read phone_info')
        # I What's new: the phone notice shows until it is closed or followed, then never again on this PC
        app.NEWS_FILE = TMP / 'news_seen.json'
        check(app.public_state()['news'] == {'phone': False, 'discord': False, 'discord2': False}, 'I the notice is not seen yet (0.6.3: nor the Discord welcome)')
        c, h, b = call(pp, '/api/news_seen', 'POST', {'id': 'phone'})
        check(c == 200 and js(b).get('news') == {'phone': True, 'discord': False, 'discord2': False} and json.loads(app.NEWS_FILE.read_text()) == ['phone'],
              'I closing it is remembered by the engine', (c, b[:80]))
        check(call(pp, '/api/news_seen', 'POST', {'id': 'other'})[0] == 409, 'I an unknown notice id is refused')
        check(app.public_state()['news'] == {'phone': True, 'discord': False, 'discord2': False}, 'I still seen after that (the Discord welcome untouched)')
        # 2.1.15: the Discord reminder for everyone (discord2): not seen until news_seen, then kept; the others untouched
        c, h, b = call(pp, '/api/news_seen', 'POST', {'id': 'discord2'})
        check(c == 200 and js(b).get('news') == {'phone': True, 'discord': False, 'discord2': True} and json.loads(app.NEWS_FILE.read_text()) == ['discord2', 'phone'],
              'I news_seen accepts discord2 (the Discord reminder) and keeps it', (c, b[:80]))
        check(app.public_state()['news'] == {'phone': True, 'discord': False, 'discord2': True}, 'I the reminder stays seen; the first Discord welcome untouched')
    finally:
        srv.shutdown()
    app.start_job = real_start_job
    shutil.rmtree(TMP, ignore_errors=True)


if __name__ == '__main__':
    main()
    print('phone: %d passed, %d failed' % (len(PASSED), len(FAILED)))
    sys.exit(1 if FAILED else 0)
