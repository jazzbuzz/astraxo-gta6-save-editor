# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
"""Offline test of Community saves in the editor (engine/community.py and app.py's comm_* glue). No PS5, no Astra XO, no
network: one fake server on a spare 127.0.0.1 port plays both Astra XO's loopback bridge (POST /community/pass) and the
Astra XO server (/api/community/*). The full three-way run (the REAL worker + the REAL loader bridge) is the server's
tests/community_three_way.py.

  python engine/test_community.py

Not part of the build (nothing imports it). Draft photos go to a temp folder; the user's editor data is never touched.
"""
import base64, hashlib, json, os, socket, sys, tempfile, threading, traceback
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import axo_limits
import community
import app

PASSED, FAILED = [], []
START = __import__('time').time() - 1


def check(cond, name, detail=''):
    (PASSED if cond else FAILED).append(name)
    print(('PASS ' if cond else 'FAIL ') + name + ('' if cond else ' :: %s' % (detail,)))


def raises(fn, code, name):
    try:
        fn()
        check(False, name, 'no error')
    except (community.CommError, app.Fail) as e:
        check(e.code == code, name, (e.code, getattr(e, 'detail', '')))


SAVE = b'JSAV' + os.urandom(70 * 1024)
WEBP = b'RIFF' + (24).to_bytes(4, 'little') + b'WEBPVP8 ' + b'\0' * 16
GOOD_PASS = 'cp1.7.1999999999.' + 'a' * 64
SEEN = []                       # (path, headers, body) the fake server got
PLAN = {}                       # what the fake answers: set per check


class Fake(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _send(self, status, obj=None, raw=None, headers=None):
        b = raw if raw is not None else json.dumps(obj or {}).encode()
        self.send_response(status)
        self.send_header('Content-Type', 'application/octet-stream' if raw is not None else 'application/json')
        for k, v in (headers or {}).items():
            self.send_header(k, v)
        self.send_header('Content-Length', str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def _go(self):
        n = int(self.headers.get('Content-Length') or 0)
        body = self.rfile.read(n) if n else b''
        SEEN.append((self.path, dict(self.headers), body))
        if self.path == '/community/pass':
            return self._send(*PLAN.get('pass', (200, {'ok': True, 'pass': GOOD_PASS, 'exp': 1999999999, 'user_id': 7, 'name': 'ann',
                                                       'admin': False, 'api': 'http://127.0.0.1:%d' % PORT})))
        if self.path == '/api/community/signin':     # 2026-12-06: the free edition's sign-in
            j = json.loads(body or b'{}')
            PLAN['signins'] = PLAN.get('signins', []) + [j]
            if 'signin' in PLAN:
                return self._send(*PLAN['signin'])
            return self._send(200, {'ok': True, 'pass': PLAN.get('good', GOOD_PASS), 'exp': 1999999999, 'user_id': 9,
                                    'name': j.get('username', '').lower(), 'admin': False, 'made': j.get('create') is True})
        if self.path.startswith('/api/community/'):
            if self.headers.get('X-Community-Pass') != PLAN.get('good', GOOD_PASS):
                return self._send(401, {'ok': False, 'code': 'PASS_EXPIRED'})
            if self.path.startswith('/api/community/list'):
                return self._send(200, {'ok': True, 'items': [{'id': 'c0ffee000001', 'title': 'x'}, {'id': 'NOT-AN-ID'}], 'more': False})
            if self.path.startswith('/api/community/get/'):
                b = PLAN.get('file', SAVE)
                return self._send(200, raw=b, headers={'x-sha256': PLAN.get('sha', hashlib.sha256(b).hexdigest()), 'x-size': str(len(b))})
            if self.path == '/api/community/share':
                return self._send(*PLAN.get('share', (200, {'ok': True, 'id': 'c0ffee0000aa'})))
            if self.path.startswith('/api/community/photo/'):
                PLAN['photo_calls'] = PLAN.get('photo_calls', 0) + 1
                return self._send(200, raw=PLAN.get('photo', WEBP))
            return self._send(200, {'ok': True})
        return self._send(404, {'ok': False, 'code': 'not_found'})

    do_GET = do_POST = _go


srv = ThreadingHTTPServer(('127.0.0.1', 0), Fake)
PORT = srv.server_address[1]
threading.Thread(target=srv.serve_forever, daemon=True).start()
tmp = Path(tempfile.mkdtemp(prefix='axo-comm-test-'))


def fresh(**plan):
    PLAN.clear(); PLAN.update(plan); SEEN.clear(); community.reset()


try:
    # ---- the pass
    axo_limits.configure(port=None)
    fresh()
    raises(community.get_pass, 'comm_old_loader', 'not opened from Astra XO: comm_old_loader')
    s = socket.socket(); s.bind(('127.0.0.1', 0)); dead = s.getsockname()[1]; s.close()
    axo_limits.configure(port=dead, token='t')
    raises(community.get_pass, 'comm_offline', 'Astra XO not answering: comm_offline')
    axo_limits.configure(port=PORT, token='t')
    fresh(**{'pass': (404, {'ok': False, 'code': 'not_found'})})
    raises(community.get_pass, 'comm_old_loader', 'an Astra XO without /community/pass (before 1.6.42): comm_old_loader')
    fresh(**{'pass': (403, {'ok': False, 'code': 'PS5_OFF'})})
    raises(community.get_pass, 'saves_off', 'PS5 use off for this account: saves_off')
    fresh(**{'pass': (401, {'ok': False, 'code': 'NO_TOKEN'})})
    raises(community.get_pass, 'saves_signin', 'signed out of Astra XO: saves_signin')
    for bad, name in (({'api': 'http://evil.example/path'}, 'an api with a path'), ({'pass': 'cp1.x'}, 'a pass of the wrong shape'),
                      ({'exp': '1999999999'}, 'exp not a number')):
        ans = {'ok': True, 'pass': GOOD_PASS, 'exp': 1999999999, 'api': 'http://127.0.0.1:%d' % PORT}
        ans.update(bad)
        fresh(**{'pass': (200, ans)})
        raises(community.get_pass, 'comm_bad_answer', 'pass refused: ' + name)
    fresh()
    p = community.get_pass(); community.get_pass()
    check(p['api'] == 'http://127.0.0.1:%d' % PORT and p['me'] == {'id': 7, 'name': 'ann', 'admin': False}
          and len([x for x in SEEN if x[0] == '/community/pass']) == 1, 'a good pass is kept (one ask for two uses)', p)
    check(SEEN[0][1].get('X-Astra-Token') == 't', 'the bridge is asked with the editor key')

    # ---- calls with the pass
    fresh()
    l = community.listing('weird-sort', 'q' * 200, -5)
    q = [x[0] for x in SEEN if x[0].startswith('/api/community/list')][0]
    check([i['id'] for i in l['items']] == ['c0ffee000001'], 'list: rows with a bad id are dropped', l)
    check('sort=new' in q and 'offset=0' in q and q.count('q') <= 70, 'list: sort, search and offset are cleaned', q)
    check(SEEN[-1][1].get('X-Community-Pass') == GOOD_PASS and SEEN[-1][1].get('User-Agent') == community.UA, 'calls carry the pass, not the Astra XO sign-in')
    check(not any('Authorization' in h or 'X-Astra-Token' in h for path, h, b in SEEN if path.startswith('/api/')), 'the Astra XO token never goes to the server')
    fresh(good='cp1.7.1999999999.' + 'b' * 64)          # the server stopped taking our pass
    community._PASS.update({'pass': GOOD_PASS, 'exp': 9e12, 'api': 'http://127.0.0.1:%d' % PORT, 'me': {}})
    PLAN['pass'] = (200, {'ok': True, 'pass': PLAN['good'], 'exp': 1999999999, 'api': 'http://127.0.0.1:%d' % PORT})
    check(community.listing()['items'], 'a refused pass is asked again by itself, then it works')
    fresh(good='never')
    raises(community.listing, 'saves_signin', 'a pass refused twice: no loop, saves_signin')

    # ---- get
    fresh()
    check(community.fetch('c0ffee000001', hashlib.sha256(SAVE).hexdigest(), len(SAVE)) == SAVE, 'get: the file, checked')
    fresh(sha='0' * 64)
    raises(lambda: community.fetch('c0ffee000001'), 'comm_bad_file', 'get: a sha256 other than the server says')
    fresh()
    raises(lambda: community.fetch('c0ffee000001', 'f' * 64), 'comm_bad_file', 'get: a sha256 other than the list said')
    fresh(file=b'XSAV' + SAVE[4:])
    raises(lambda: community.fetch('c0ffee000001'), 'comm_bad_file', 'get: not a GTA VI save')
    fresh(file=b'JSAV' + b'\0' * 100)
    raises(lambda: community.fetch('c0ffee000001'), 'comm_bad_file', 'get: too small to be a save')
    fresh()
    raises(lambda: community.fetch('../../etc'), 'comm_gone', 'get: a bad id never reaches the server')
    check(not SEEN, 'nothing sent for a bad id')

    # ---- share
    fresh()
    raises(lambda: community.share(SAVE[:100], 'Title'), 'comm_bad_file', 'share: a cut file is refused here')
    raises(lambda: community.share(SAVE, ' a\x07 '), 'comm_bad_title', 'share: a title under 3 letters')
    raises(lambda: community.share(SAVE, 'Title', photos=[b'\xff\xd8\xff' + b'\0' * 30]), 'comm_bad_photo', 'share: a JPEG is refused (the page makes WebP)')
    raises(lambda: community.share(SAVE, 'Title', photos=[WEBP] * 5), 'comm_bad_photo', 'share: 5 photos refused')
    raises(lambda: community.share(SAVE, 'Title', photos=[WEBP + b'\0' * community.PHOTO_MAX]), 'comm_bad_photo', 'share: a photo over 512 KB')
    check(not SEEN, 'nothing sent for a refused share')
    cid = community.share(SAVE, '  My\tsave  ', 'line\n\n\n\nline', ['Cars', '', 'x' * 40] + ['t'] * 9, {'mission': 'M'}, True, [WEBP, WEBP])
    path, hdr, body = [x for x in SEEN if x[0] == '/api/community/share'][0]
    meta = json.loads(body.split(b'name="meta"\r\n\r\n', 1)[1].split(b'\r\n--', 1)[0])
    check(cid == 'c0ffee0000aa', 'share: the id')
    check(meta['title'] == 'My save' and meta['body'] == 'line\n\nline' and meta['tags'][0] == 'cars' and len(meta['tags']) <= 6
          and all(len(t) <= 24 for t in meta['tags']) and meta['checked'] is True and meta['sha256'] == hashlib.sha256(SAVE).hexdigest(),
          'share: the card is cleaned (title, text, tags) and carries the sha256', meta)
    check(body.count(b'name="save"') == 1 and body.count(b'name="photo') == 2 and SAVE in body and b'sce_sys' not in body
          and hdr.get('Content-Type', '').startswith('multipart/form-data; boundary=axo'), 'share: only the game file and the photos go')
    fresh(share=(409, {'ok': False, 'code': 'ALREADY_SHARED', 'id': 'c0ffee000001'}))
    try:
        community.share(SAVE, 'Again')
        check(False, 'already shared')
    except community.CommError as e:
        check(e.code == 'comm_already' and e.extra == {'id': 'c0ffee000001'}, 'share twice: comm_already with that id', (e.code, e.extra))
        f = app._comm_fail(e)
        check(f.code == 'comm_already' and f.detail == 'c0ffee000001', 'the page gets that id as the detail (it opens that save)', (f.code, f.detail))
    fresh(share=(409, {'ok': False, 'code': 'ALREADY_SHARED', 'id': '<script>'}))
    try:
        community.share(SAVE, 'Again')
    except community.CommError as e:
        check(e.extra == {} and app._comm_fail(e).detail != '<script>', 'an id of the wrong shape is never passed on')
    fresh(share=(429, {'ok': False, 'code': 'TOO_MANY_SHARES'}))
    raises(lambda: community.share(SAVE, 'Title'), 'comm_too_many_shares', 'share: the daily limit')

    # ---- thread: votes, comments, the admin's thumbs (checked here before anything is sent)
    fresh()
    raises(lambda: community.vote('c0ffee000001', 'sideways'), 'bad_request', 'vote: only up, down or none')
    raises(lambda: community.comment('c0ffee000001', ' \x07 \n '), 'comm_bad_comment', 'comment: an empty one is refused here')
    raises(lambda: community.comment_delete('c0ffee000001', '3'), 'comm_comment_gone', 'comment delete: n must be a number')
    for bad in ((-1, 0), (1.5, 0), (True, 0), (2000000, 0)):
        raises(lambda: community.set_votes('c0ffee000001', *bad), 'bad_request', 'admin thumbs refused: %r' % (bad,))
    check(not SEEN, 'nothing sent for a refused vote, comment or thumbs')
    community.vote('c0ffee000001', 'up'); community.comment('c0ffee000001', 'Nice\x07  save\n\n\n\nthanks' + 'x' * 600)
    community.set_votes('c0ffee000001', 500, 0); community.comment_delete('c0ffee000001', 4)
    sent = {x[0]: json.loads(x[2] or b'{}') for x in SEEN}
    check(sent.get('/api/community/vote') == {'id': 'c0ffee000001', 'vote': 'up'} and sent.get('/api/community/votes') == {'id': 'c0ffee000001', 'ups': 500, 'downs': 0}
          and sent.get('/api/community/comment_delete') == {'id': 'c0ffee000001', 'n': 4}, 'vote, thumbs and comment delete: what goes', sent)
    cm = sent.get('/api/community/comment', {}).get('body', '')
    check(cm.startswith('Nice save\n\nthanks') and len(cm) == community.COMMENT_MAX, 'comment: cleaned and cut to 500', cm[:40])
    fresh()
    r = community.comments('c0ffee000001', -3)
    q = [x[0] for x in SEEN if x[0].startswith('/api/community/comments')][0]
    check(r == {'items': [], 'more': False, 'count': 0} and 'offset=0' in q and 'id=c0ffee000001' in q, 'comments: asked with id and offset', (r, q))
    raises(lambda: community.comments('nope'), 'comm_gone', 'comments: a bad id never reaches the server')

    # ---- photos: kept on this PC, checked
    fresh()
    check(community.photo('c0ffee000001', 0, tmp / 'pics') == WEBP and community.photo('c0ffee000001', 0, tmp / 'pics') == WEBP
          and PLAN.get('photo_calls') == 1, 'photo: fetched once, then from this PC')
    fresh(photo=b'<html>not a picture</html>')
    raises(lambda: community.photo('c0ffee000002', 1, tmp / 'pics'), 'comm_bad_answer', 'photo: not WebP is refused')
    raises(lambda: community.photo('c0ffee000002', 4, tmp / 'pics'), 'comm_gone', 'photo: only 0 to 3')

    # ---- app.py: drafts and the picture routes
    app.COMM_DRAFTS = tmp / 'drafts'
    r = app.comm_photo_put({'data': base64.b64encode(WEBP).decode()})
    stem = r.get('stem') if isinstance(r, dict) else None
    check(isinstance(stem, str) and app.DRAFT_RE.fullmatch(stem) and app.comm_draft(stem) == WEBP, 'draft photo: kept by its hash, read back', r)
    raises(lambda: app.comm_photo_put({'data': base64.b64encode(b'\x89PNG' + b'\0' * 40).decode()}), 'comm_bad_photo', 'draft photo: a PNG is refused')
    raises(lambda: app.comm_photo_put({'data': '***'}), 'comm_bad_photo', 'draft photo: not base64')
    (app.COMM_DRAFTS / ('0' * 16 + '.webp')).write_bytes(WEBP)
    check(app.comm_draft('0' * 16) is None and app.comm_draft('../x') is None, 'draft photo: a file whose hash is not its name, or a bad name, is never used')
    check(app.COMM_ROUTE.fullmatch('/pic/k/c0ffee000001_3.webp') and not app.COMM_ROUTE.fullmatch('/pic/k/c0ffee000001_4.webp')
          and not app.COMM_ROUTE.fullmatch('/pic/k/../x_0.webp') and app.DRAFT_ROUTE.fullmatch('/pic/d/' + 'a' * 16 + '.webp')
          and not app.DRAFT_ROUTE.fullmatch('/pic/d/' + 'a' * 15 + '.webp'), 'picture routes: strict names only')

    # ---- 2026-12-06: the free edition (no axo_limits, so no bridge): sign in to the server itself
    real_limits, real_server = community.axo_limits, community.SERVER
    community.axo_limits, community.SERVER = None, 'http://127.0.0.1:%d' % PORT
    try:
        fresh()
        check(community.uses_bridge() is False and community.signed_in() is None, 'free: no bridge, nobody signed in')
        raises(community.get_pass, 'comm_login', 'free: before signing in, Community asks for the sign-in')
        raises(lambda: community.listing(), 'comm_login', 'free: the list asks for the sign-in too')
        check(not SEEN, 'free: nothing is sent before signing in', SEEN)
        fresh(signin=(401, {'ok': False, 'code': 'BAD_LOGIN', 'error': 'Wrong username or password.'}))
        raises(lambda: community.signin('Ann', 'wrong-pass'), 'comm_login_bad', 'free: a wrong password: comm_login_bad')
        check(community.signed_in() is None, 'free: a wrong password keeps nobody signed in')
        for code, mine in (('TOO_MANY_LOGINS', 'comm_login_wait'), ('TAKEN', 'comm_login_taken'), ('TOO_MANY_ACCOUNTS', 'comm_login_many'),
                           ('BANNED', 'comm_banned'), ('EXPIRED', 'comm_expired')):
            fresh(signin=(403, {'ok': False, 'code': code}))
            raises(lambda: community.signin('Ann', 'right-pass1'), mine, 'free: server %s -> %s' % (code, mine))
        fresh()
        raises(lambda: community.signin('', ''), 'comm_login_missing', 'free: empty fields are not sent')
        raises(lambda: community.signin('a', 'long-enough-1', create=True), 'comm_login_name', 'free: a bad new name is not sent')
        raises(lambda: community.signin('newbie', 'short', create=True), 'comm_login_password', 'free: a short new password is not sent')
        check(not PLAN.get('signins'), 'free: refused here, nothing was sent')
        r = community.signin('Ann', 'right-pass1')
        sent = PLAN.get('signins', [])
        hdrs = [h for path, h, _ in SEEN if path == '/api/community/signin']
        check(r == {'name': 'ann', 'made': False} and sent == [{'username': 'Ann', 'password': 'right-pass1', 'create': False}],
              'free: sign in sends only username, password and create', (r, sent))
        check(hdrs and not any(k.lower().startswith('x-') for k in hdrs[0]), 'free: no extra headers (no computer id, no key)', hdrs)
        check(community.signed_in() == 'ann', 'free: signed in as the server says')
        items = community.listing()['items']
        check([i['id'] for i in items] == ['c0ffee000001'] and len(PLAN['signins']) == 1, 'free: the list works with the pass, no second sign-in', items)
        with community._LOCK:
            community._PASS['exp'] = 0                      # the pass ran out: a new one with the kept sign-in, no question
        community.listing()
        check(len(PLAN['signins']) == 2 and PLAN['signins'][1]['password'] == 'right-pass1', 'free: an ended pass is renewed by itself')
        PLAN['signin'] = (401, {'ok': False, 'code': 'BAD_LOGIN'})
        with community._LOCK:
            community._PASS['exp'] = 0
        raises(lambda: community.listing(), 'comm_login_bad', 'free: password changed elsewhere: asks again')
        check(community.signed_in() is None and community._LOGIN == {'username': None, 'password': None}, 'free: ...and forgets the old sign-in')
        fresh()
        r = community.signin('newbie', 'long-enough-1', create=True)
        check(r == {'name': 'newbie', 'made': True} and PLAN['signins'][-1]['create'] is True, 'free: New account sends create: true', r)
        community.signout()
        check(community.signed_in() is None and community._PASS['pass'] is None and community._LOGIN['password'] is None, 'free: Sign out forgets pass and password')
        # app.py glue
        fresh()
        st = app.public_state() if hasattr(app, 'public_state') else None
        check(st is None or (st.get('community') is True and st.get('commLogin') is True and st.get('commUser') is None), 'free: the page is told to ask for the sign-in', st and {k: st.get(k) for k in ('community', 'commLogin', 'commUser')})
        r = app.comm_signin({'username': 'Ann', 'password': 'right-pass1'})
        check(r['name'] == 'ann' and community.signed_in() == 'ann', 'free: /api/comm_signin signs in')
        st = app.public_state() if hasattr(app, 'public_state') else None
        check(st is None or st.get('commUser') == 'ann', 'free: the page sees who is signed in')
        app.comm_signout()
        check(community.signed_in() is None, 'free: /api/comm_signout signs out')
        fresh(signin=(401, {'ok': False, 'code': 'BAD_LOGIN'}))
        raises(lambda: app.comm_signin({'username': 'Ann', 'password': 'x'}), 'comm_login_bad', 'free: /api/comm_signin passes the reason on')
        # 0.7.7b (owner: "this should save!"): on Windows the sign-in is remembered, DPAPI-locked, until Sign out
        if sys.platform == 'win32':
            remf = Path(tmp) / 'remember' / 'community_login.bin'
            real_rem = community.REMEMBER_FILE
            community.REMEMBER_FILE = remf
            try:
                fresh()
                community.signin('Ann', 'right-pass1')
                blob = remf.read_bytes() if remf.is_file() else b''
                check(blob and b'right-pass1' not in blob and b'Ann' not in blob, 'remember: the sign-in is kept, locked (no text on disk)')
                community.reset()                                   # = the editor closed and opened again
                n0 = len(PLAN.get('signins', []))
                check(community.signed_in() == 'ann' and len(PLAN.get('signins', [])) == n0, 'remember: next start shows the name, nothing sent yet')
                community.listing()
                check(PLAN['signins'][-1] == {'username': 'Ann', 'password': 'right-pass1', 'create': False}, 'remember: the kept sign-in gets a new pass by itself')
                community.reset()
                PLAN['signin'] = (401, {'ok': False, 'code': 'BAD_LOGIN'})
                raises(lambda: community.listing(), 'comm_login_bad', 'remember: password changed elsewhere: asks again')
                check(not remf.exists() and community.signed_in() is None, 'remember: ...and the kept sign-in is deleted')
                fresh()
                community.signin('Ann', 'right-pass1')
                community.signout()
                check(not remf.exists(), 'remember: Sign out deletes the kept sign-in')
                community.reset()
                check(community.signed_in() is None, 'remember: after Sign out the next start asks again')
                remf.parent.mkdir(parents=True, exist_ok=True)
                remf.write_bytes(b'not a dpapi blob')
                community.reset()
                check(community.signed_in() is None, 'remember: a broken file is ignored (asks again)')
            finally:
                community.REMEMBER_FILE = real_rem
                community.reset()
        disk = [f for f in Path(app.DATA).rglob('*') if f.is_file() and f.stat().st_mtime > START and 'right-pass1'.encode() in f.read_bytes()] if Path(app.DATA).exists() else []
        check(not disk, 'free: the password is never written to disk', disk)
    finally:
        community.axo_limits, community.SERVER = real_limits, real_server
    fresh()
    raises(lambda: app.comm_signin({'username': 'Ann', 'password': 'x'}), 'comm_old_loader', 'Astra XO builds: /api/comm_signin is refused (the loader signs in)')
except Exception:
    traceback.print_exc()
    FAILED.append('crash')
finally:
    srv.shutdown()
    import shutil
    shutil.rmtree(tmp, ignore_errors=True)

print('%d/%d passed' % (len(PASSED), len(PASSED) + len(FAILED)))
sys.exit(1 if FAILED else 0)
