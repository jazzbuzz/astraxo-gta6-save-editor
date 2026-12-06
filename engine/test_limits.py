"""Offline test of the Astra XO save limits (axo_limits.py + job_upload). No PS5, no Astra XO, no network:
a fake loader bridge on a spare 127.0.0.1 port signs its answers, and the PS5 transfer is mocked.

The server's private key is never read (nothing under any .secrets folder is opened). The bridge signs with a throwaway
Ed25519 key made at the start of every run, and axo_limits.PUBLIC_KEY_B64 is set to its public half for the run. The key
the editor ships is checked on its own: it must equal the public copy that the Astra XO server's own test pins as "the
one built into the editor contract" (server/tests/ps5_limits.mjs, outside .secrets; that test ties it to the real key).

  python engine/test_limits.py ["<path to the Astra XO server's tests/ps5_limits.mjs>"]

Not part of the build (nothing imports it). Never touches the user's editor data: job_upload's history write is mocked.
"""
import base64, json, os, re, sys, tempfile, threading, time, traceback
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import axo_limits
import app
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey


def names_secrets(path):
    """True when `path` lies in a folder named .secrets as Windows reads names: any case, trailing dots and spaces
    dropped (".secrets." and ".secrets " are that folder), ".." applied. A string check only (os.path.abspath): nothing
    is opened."""
    return any(part.lower().rstrip('. ') == '.secrets' for p in (Path(path), Path(os.path.abspath(path))) for part in p.parts)


SERVER_TEST = Path(sys.argv[1] if len(sys.argv) > 1 else
                   r'C:\Users\BL3-B\Desktop\Astra XO\Astra XO Project\server\tests\ps5_limits.mjs')
if names_secrets(SERVER_TEST):
    raise SystemExit('test_limits.py reads nothing under .secrets: give it the server\'s tests/ps5_limits.mjs')
BUILT_IN_KEY = axo_limits.PUBLIC_KEY_B64            # the key the editor ships: checked against the server's public copy
SERVER_KEY = Ed25519PrivateKey.generate()           # throwaway: stands in for the server's signing key in this run only
OTHER_KEY = Ed25519PrivateKey.generate()
TOKEN = 'test-token-' + 'x' * 20
PASSED, FAILED = [], []


def public_b64(key):
    raw = key.public_key().public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)
    return base64.b64encode(raw).decode('ascii')


def server_public_copy(path):
    """The public key the server's test pins as "the one built into the editor contract", or None."""
    try:
        text = path.read_text('utf-8')
    except (OSError, UnicodeDecodeError):
        return None
    found = re.findall(r'built into the editor contract["\'][^\n]*?={2,3}\s*["\']([A-Za-z0-9+/]{43}=)["\']', text)
    return found[0] if len(found) == 1 else None


axo_limits.PUBLIC_KEY_B64 = public_b64(SERVER_KEY)  # this run verifies the bridge's answers with the throwaway key


def check(ok, name):
    (PASSED if ok else FAILED).append(name)
    if not ok:
        print('FAIL', name)


check([names_secrets(os.path.join(tempfile.gettempdir(), *case.split('/')))
       for case in ('a/.secrets/k', 'a/.SECRETS./k', 'a/.secrets /k', 'a/b/../.secrets/k',     # caught
                    'a/secrets/k', 'a/.secretsx/k', 'a/x.secrets/k')] == [True] * 4 + [False] * 3,   # not caught
      '.secrets refusal: any case, trailing dots or spaces and ".." are caught; other folder names are not')


# ---------------- the fake loader bridge ----------------
BRIDGE = {'mode': 'good', 'calls': [], 'left': 11}


def signed_answer(nonce, key=SERVER_KEY, exp=None, sign_nonce=None, ticket='a' * 32):
    exp = int(time.time()) + 900 if exp is None else exp
    text = axo_limits.signed_text(sign_nonce or nonce, ticket, 7, exp)
    return {'ok': True, 'ticket': ticket, 'user_id': 7, 'exp': exp, 'mode': 'limited', 'left': BRIDGE['left'],
            'proof': base64.b64encode(key.sign(text.encode('utf-8'))).decode('ascii')}


class Bridge(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _send(self, code, obj):
        body = json.dumps(obj).encode('utf-8')
        self.send_response(code); self.send_header('Content-Type', 'application/json'); self.send_header('Content-Length', str(len(body)))
        self.end_headers(); self.wfile.write(body)

    def _handle(self, method):
        n = int(self.headers.get('Content-Length') or 0)
        body = json.loads(self.rfile.read(n) or b'{}') if n else {}
        BRIDGE['calls'].append((self.path, body))
        if self.headers.get('X-Astra-Token') != TOKEN:
            return self._send(401, {'ok': False, 'code': 'bad_key'})
        m = BRIDGE['mode']
        if self.path == '/ps5/access' and method == 'GET':
            return self._send(200, {'ok': True, 'mode': 'limited', 'limit': 20, 'used': 9, 'left': 11})
        if self.path == '/ps5/hold' and method == 'POST':
            nonce = body.get('nonce', '')
            if m == 'good':
                return self._send(200, signed_answer(nonce))
            if m == 'badsig':
                return self._send(200, signed_answer(nonce, key=OTHER_KEY))
            if m == 'badnonce':
                return self._send(200, signed_answer(nonce, sign_nonce='0' * 32))
            if m == 'expired':
                return self._send(200, signed_answer(nonce, exp=int(time.time()) - axo_limits.SKEW - 5))
            if m == 'off':
                return self._send(403, {'ok': False, 'code': 'PS5_OFF', 'error': 'not switched on'})
            if m == 'none':
                return self._send(409, {'ok': False, 'code': 'PS5_NO_SAVES', 'error': 'no saves left', 'limit': 20, 'used': 20})
            if m == 'notready':
                return self._send(503, {'ok': False, 'code': 'NOT_READY', 'error': 'not set up'})
            if m == 'signin':
                return self._send(401, {'ok': False, 'code': 'signin'})
            if m == 'offline_server':
                return self._send(503, {'ok': False, 'code': 'OFFLINE', 'error': 'Cannot reach the Astra XO server.'})
        if self.path in ('/ps5/spend', '/ps5/refund') and method == 'POST':
            return self._send(200, {'ok': True, 'left': BRIDGE['left']})
        self._send(404, {'ok': False, 'code': 'NOT_FOUND'})

    def do_GET(self):
        self._handle('GET')

    def do_POST(self):
        self._handle('POST')


def free_port():
    import socket
    s = socket.socket(); s.bind(('127.0.0.1', 0)); p = s.getsockname()[1]; s.close()
    return p


srv = ThreadingHTTPServer(('127.0.0.1', 0), Bridge)
threading.Thread(target=srv.serve_forever, daemon=True).start()
PORT = srv.server_address[1]


def calls():
    return [p for p, _ in BRIDGE['calls']]


def reset(mode='good'):
    BRIDGE.update(mode=mode, calls=[])


# ---------------- 1. the signature check itself ----------------
# the key the editor ships is the server's: its public copy is pinned by the server's own test (never .secrets here)
SERVER_COPY = server_public_copy(SERVER_TEST)
check(SERVER_COPY is not None and BUILT_IN_KEY == SERVER_COPY,
      'built-in key: axo_limits.PUBLIC_KEY_B64 is the Astra XO server\'s public key (pinned in server/tests/ps5_limits.mjs)')
if SERVER_COPY is None:
    print('  no single pinned public key found in %s' % SERVER_TEST)
nonce = 'ab' * 16
good = signed_answer(nonce)
check(axo_limits.check_hold(nonce, good) == 'a' * 32, 'check_hold: a signed answer is accepted')


def refused(fn, code):
    try:
        fn()
    except axo_limits.LimitError as e:
        return e.code == code
    except Exception:
        traceback.print_exc()
        return False
    return False


check(refused(lambda: axo_limits.check_hold(nonce, signed_answer(nonce, key=OTHER_KEY)), 'saves_bad_answer'), 'check_hold: another key is refused')
axo_limits.PUBLIC_KEY_B64 = BUILT_IN_KEY
check(refused(lambda: axo_limits.check_hold(nonce, good), 'saves_bad_answer'),
      'check_hold: the built-in key refuses an answer signed by another key (this run\'s throwaway key)')
axo_limits.PUBLIC_KEY_B64 = public_b64(SERVER_KEY)
check(refused(lambda: axo_limits.check_hold('cd' * 16, good), 'saves_bad_answer'), 'check_hold: an answer for another nonce is refused (no replay)')
check(refused(lambda: axo_limits.check_hold(nonce, dict(good, left=999, ticket='b' * 32)), 'saves_bad_answer'), 'check_hold: a changed ticket breaks the signature')
check(refused(lambda: axo_limits.check_hold(nonce, dict(good, user_id='7')), 'saves_bad_answer'), 'check_hold: user_id must be a number')
check(refused(lambda: axo_limits.check_hold(nonce, dict(good, ok=False)), 'saves_bad_answer'), 'check_hold: ok must be true')
check(refused(lambda: axo_limits.check_hold(nonce, dict(good, proof='%%%')), 'saves_bad_answer'), 'check_hold: a broken signature is refused')
check(refused(lambda: axo_limits.check_hold(nonce, signed_answer(nonce, exp=int(time.time()) - axo_limits.SKEW - 5)), 'saves_bad_answer'), 'check_hold: an expired answer is refused')
check(axo_limits.check_hold(nonce, signed_answer(nonce, exp=int(time.time()) - 60)) == 'a' * 32, 'check_hold: a minute of clock skew is fine')

# ---------------- 2. hold / spend / refund / access through the bridge ----------------
axo_limits.configure(PORT, TOKEN)
reset('good')
r = axo_limits.hold('Player', '1 save: bank')
check(r['ticket'] == 'a' * 32 and r['left'] == 11 and r['mode'] == 'limited', 'hold: good answer gives the ticket and saves left')
check(BRIDGE['calls'][0][1]['psn'] == 'Player' and len(BRIDGE['calls'][0][1]['nonce']) == 32, 'hold: sends the PS5 user and a 32-char nonce')
n1 = BRIDGE['calls'][0][1]['nonce']; axo_limits.hold('Player'); check(BRIDGE['calls'][1][1]['nonce'] != n1, 'hold: a fresh nonce every time')
for mode, code in [('badsig', 'saves_bad_answer'), ('badnonce', 'saves_bad_answer'), ('expired', 'saves_bad_answer'), ('off', 'saves_off'),
                   ('none', 'saves_none'), ('notready', 'saves_not_ready'), ('signin', 'saves_signin'), ('offline_server', 'saves_offline')]:
    reset(mode)
    check(refused(lambda: axo_limits.hold('Player'), code), 'hold: %s -> %s' % (mode, code))
axo_limits.configure(PORT, 'wrong-token')
reset('good'); check(refused(lambda: axo_limits.hold('Player'), 'saves_signin'), 'hold: the bridge refusing our key -> saves_signin')
axo_limits.configure(free_port(), TOKEN)
check(refused(lambda: axo_limits.hold('Player'), 'saves_offline'), 'hold: nothing listening -> saves_offline')
check(axo_limits.spend('a' * 32) is None and axo_limits.access() is None, 'spend/access: nothing listening -> None, no exception')
axo_limits.configure(None, TOKEN)
check(refused(lambda: axo_limits.hold('Player'), 'saves_old_loader'), 'hold: no bridge port (old Astra XO) -> saves_old_loader')
axo_limits.configure(PORT, TOKEN)
reset('good')
check(axo_limits.spend('a' * 32) == {'ok': True, 'left': 11} and calls() == ['/ps5/spend'], 'spend: posts the ticket')
reset('good')
check(axo_limits.refund('a' * 32) == {'ok': True, 'left': 11} and calls() == ['/ps5/refund'], 'refund: posts the ticket')
reset('good')
check(axo_limits.spend('not-a-ticket') is None and calls() == [], 'spend: a malformed ticket is never sent')
check(axo_limits.access() == {'mode': 'limited', 'limit': 20, 'used': 9, 'left': 11}, 'access: mode, limit, used, left')

# ---------------- 3. job_upload ----------------
tmp = Path(tempfile.mkdtemp(prefix='gse-limits-'))
sent, history = [], []
real_send, real_history, real_sleep = app._send_upload, app.record_history, app.time.sleep


def fake_send(c, lib, up):
    BRIDGE['calls'].append(('SEND', None))
    sent.append(lib)
    if BRIDGE.get('send_fails'):
        raise app.Fail('upload_failed', 'process ended')


app._send_upload = fake_send
app.record_history = lambda sess, c: history.append(sess.name)
app.time.sleep = lambda s: None if s == 3 else real_sleep(s)
app.G.key = 'test-key'      # 0.3.2: an upload needs this PC's GarlicSaves key, else no_key; the transfer is mocked, nothing sent
real_subnet, routes = app.same_subnet, []
app.same_subnet = lambda host: routes.append(host) or True   # 0.3.3: public_state() never looks up a route to the PS5 port (1006)


def setup(modified=True):
    sess = tmp / ('s%d' % len(list(tmp.iterdir())))
    (sess / 'lib').mkdir(parents=True)
    app.STATE.update(console={'host': '127.0.0.1', 'name': 'PS5 test', 'hostId': 'TEST00000000', 'firmware': '00000000'}, paired=True,
                     session=str(sess), user={'id': 'u1', 'name': 'Player'}, entryId=1, title='PPSA01547', readyToUpload=True,
                     slots=[{'file': 'sdimg_SAVEDATASARC0001', 'modified': modified, 'items': [],
                             'changes': [{'kind': 'bank'}, {'kind': 'cash'}] if modified else []}])
    return sess


def run_upload():
    try:
        app.job_upload()
        return None
    except app.Fail as e:
        return e.code


app.AXO_TOKEN = TOKEN
BRIDGE['send_fails'] = False
reset('good'); sess = setup(True)
check(run_upload() is None, 'upload: an edited save uploads')
check(calls() == ['/ps5/hold', 'SEND', '/ps5/spend'], 'upload: hold before sending, spend after (%s)' % calls())
check(BRIDGE['calls'][0][1]['detail'] == '1 save: bank, cash', 'upload: hold detail names the edits')
check((sess / 'uploaded').exists() and app.STATE['readyToUpload'] is False and history[-1] == sess.name, 'upload: finishes as before')

reset('good'); setup(True); BRIDGE['send_fails'] = True
check(run_upload() == 'upload_failed', 'failed upload: the original error comes back')
check(calls() == ['/ps5/hold', 'SEND', '/ps5/refund'], 'failed upload: the save is given back (%s)' % calls())
check(app.STATE['readyToUpload'] is True, 'failed upload: still ready to upload')
BRIDGE['send_fails'] = False

for mode, code in [('none', 'saves_none'), ('off', 'saves_off'), ('badsig', 'saves_bad_answer'), ('signin', 'saves_signin')]:
    reset(mode); setup(True)
    check(run_upload() == code and calls() == ['/ps5/hold'], 'refused hold (%s): nothing goes to the PS5, no spend/refund' % mode)

reset('none'); setup(False)
check(run_upload() is None and calls() == ['SEND'], 'free upload (nothing edited): no save asked even with none left')

axo_limits.configure(None, TOKEN)
reset('good'); setup(True)
check(run_upload() == 'saves_old_loader' and calls() == [], 'old Astra XO (no bridge): an edited upload is refused before sending')
reset('good'); setup(False)
check(run_upload() is None and calls() == ['SEND'], 'old Astra XO: a free upload still works')
axo_limits.configure(PORT, TOKEN)

app.AXO_TOKEN = ''
reset('none'); setup(True)
check(run_upload() is None and calls() == ['SEND'], 'standalone editor: no limits at all')
app.AXO_TOKEN = TOKEN

# through the job framework: the saves_* code reaches the page like every other error
reset('none'); setup(True)
app.JOB['status'] = 'idle'
app.start_job('upload', app.job_upload)
for _ in range(100):
    if app.JOB['status'] != 'running':
        break
    real_sleep(0.05)
check(app.JOB['status'] == 'error' and app.JOB['error']['code'] == 'saves_none', 'job: error code saves_none reaches the page (%s)' % app.JOB.get('error'))

# ---------------- 4. limits on the page ----------------
app.LIMITS.update(t=0.0, v=None, busy=False)
reset('good'); setup(True)
first = app.limits_state()
for _ in range(100):
    if app.LIMITS['t']:
        break
    real_sleep(0.05)
check(first is None and app.limits_state() == {'mode': 'limited', 'limit': 20, 'used': 9, 'left': 11}, 'limits: fetched in the background, then shown')
n = len(BRIDGE['calls']); app.limits_state(); app.limits_state()
check(len(BRIDGE['calls']) == n, 'limits: cached for 20 s')
state = app.public_state()
check(state['limits'] == {'mode': 'limited', 'limit': 20, 'used': 9, 'left': 11}, 'public_state carries limits')
BRIDGE['left'] = 10; reset('good'); setup(True); run_upload()
check(app.LIMITS['v']['left'] == 10 and app.LIMITS['v']['used'] == 10 and app.LIMITS['t'] == 0.0, 'limits: an upload updates saves left at once')
app.AXO_TOKEN = ''
check(app.limits_state() is None and app.public_state()['limits'] is None, 'standalone: no limits on the page')
check(routes and set(routes) == {'127.0.0.1'}, 'public_state: its PS5 route lookup is stubbed (no socket to port 1006)')
app.AXO_TOKEN = TOKEN
axo_limits.configure(None, TOKEN)
check(app.limits_state() is None, 'old Astra XO: no limits on the page')

app._send_upload, app.record_history, app.time.sleep = real_send, real_history, real_sleep
app.same_subnet = real_subnet
axo_limits.PUBLIC_KEY_B64 = BUILT_IN_KEY
srv.shutdown()
print('%d/%d passed' % (len(PASSED), len(PASSED) + len(FAILED)))
sys.exit(1 if FAILED else 0)
