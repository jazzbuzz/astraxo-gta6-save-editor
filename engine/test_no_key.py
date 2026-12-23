# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
r"""Offline test of the 0.3.2 no-key rule (merge checklist item 5, engine part). A PC without its own GarlicSaves key
(config.json workerKey) no longer falls back to GarlicTransfer's shared key: GarlicSaves has refused that key since
2026-11-26, and such a PC got confusing failures after long waits.

  python -I engine/test_no_key.py [--keep]

  G  garlic.py: no fallback key; every call that would send the key (decrypt, encrypt, a new job, a job's status or
     result, the PS5 transfer key) raises GarlicNoKey (no_key) at once: no curl, no request, no wait, no derive thread,
     no keys.log line; reachable() needs no key and still asks. Control: garlic.py before this item sent the shared key
  R  the key relay: without a key a helper's request is answered at once (closed without a byte; dt_ppr_client stops
     at once instead of waiting up to 180 s), GarlicSaves is not asked; a key set later on the same Garlic is used by
     the same relay at once. Control: the relay before this item asked GarlicSaves with the shared key
  A  app.py through its own HTTP handler (a spare 127.0.0.1 port), without a key: pairing, download, the PS5 user list
     refresh and upload end at once as job error no_key, an account switch as HTTP 409 no_key; nothing before that: no
     save held (user build), no helper, no relay, GarlicSaves not asked, nothing written. Control: the same actions
     before this item went on without a key
  K  key-free actions without a key are as before: History, the health check (its no-key line now points to "Log in to
     GarlicSaves"), garlic_site, the network check, an edit (encryption stood in), Save Swap from a folder of decrypted
     saves, Restore original; a GarlicSaves call inside them fails at once with no_key (an edit with GarlicSaves' own
     encryption, a folder of PS5 save images); their code is line for line as before
  S  a key saved later is used without a restart: POST /api/garlic_key (checked by the fake GarlicSaves) and the device
     login POST /api/garlic_login (a fake device flow; the browser is never opened): hasKey, config.json in the temp data
     folder, the next download and upload go on, the relay made before the key brings a key. 0.3.2 review: POST
     /api/garlic_login while that login waits opens its code page again (the key card's "Open the page again": the page
     inside Astra XO cannot open a window itself), asks for no new code; never a page off garlicsaves.com. Control: the
     garlic_login before the review did nothing then
  W  with a key (the owner's PC) nothing changes: each action makes the same helper calls and writes the same job log
     lines as the code before this item (backups\before-0.3.2-merge), GarlicSaves gets the same curl command lines, the
     relay and keys.log say the same; app.py differs from before only by the no-key lines

No PS5, no LAN, no GarlicSaves, no Astra XO, no browser: GarlicSaves is a fake on 127.0.0.1, helpers and the Astra XO
bridge are stood in, the data folder is a temp folder. Printed: counts and codes only, never a key.
Not part of the build (build_editor.ps1 leaves engine/test_*.py out of its snapshot).
"""
import ast, hashlib, itertools, json, os, re, shutil, socket, subprocess, sys, tempfile, threading, time, traceback, types
import urllib.error, urllib.request, webbrowser, zipfile
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from pathlib import Path

sys.dont_write_bytecode = True                      # nothing is written beside the sources or into backups
os.environ['PYTHONDONTWRITEBYTECODE'] = '1'
os.environ['NO_PROXY'] = '*'                        # curl talks to the fake GarlicSaves directly, never through a proxy
sys.stdout.reconfigure(errors='replace')
for _k in [k for k in os.environ if k.upper().startswith(('DT_', 'AXO_', 'GSE_'))]:
    del os.environ[_k]                              # this process only: no port, key service, bridge or mode from outside
HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
BEFORE = ROOT / 'backups' / 'before-0.3.2-merge' / 'engine'     # app.py and garlic.py as they were before this item
OPENED = []
webbrowser.open = lambda url, *a, **k: OPENED.append(url) or True       # nothing here ever opens a browser
sys.path[:0] = [str(HERE), str(ROOT / 'vendor')]
import garlic
garlic.DEFAULT_SERVER = 'http://127.0.0.1:9'        # nothing here may reach the real GarlicSaves, not even by mistake
import app
app.TRIALS_ALWAYS_OPEN = False   # 2026-12-03: these checks test the tested.json policy (the users' path); trials always open: test_api040 I
import axo_limits

PASSED, FAILED, SKIPPED = [], [], []
TMP = Path(tempfile.mkdtemp(prefix='gse-nokey-'))
# 2.1.21: Velocity is on by default now; these checks are of the GarlicSaves path (no key), so Velocity is off here, in a
# switch file of this test's own (never the real api.vty.dev, never the project's data folder)
app.VELOCITY_FILE = TMP / 'velocity.json'
app.VELOCITY_FILE.write_text('{"on": false}', 'utf-8')
HOST, FW, OWNER, OTHER, TITLE = 'A1B2C3D4E5F6', '14230000', '1a2b3c4d', '5e6f7a8b', 'PPSA01547'     # made up
SLOT = 'sdimg_SAVEDATASARC0001'
TOKEN = 'test-token-' + 'n' * 20
PASTED, DEVICE = 'pasted-key-' + 'p' * 24, 'device-key-' + 'd' * 24       # made-up worker keys
DEVICE_URL = 'https://garlicsaves.com/device?user_code=WDJB-MJHT'       # only noted, never opened
COUNTER = itertools.count(1)
CLIENT, SERVER = os.urandom(16), os.urandom(16)
QUICK = 1.0         # s: "at once", with room for a slow PC (a GarlicSaves job takes seconds to minutes, DERIVE_TIMEOUT 170 s)
FAKE = STAND = SRV = None


def check(ok, name, detail=''):
    (PASSED if ok else FAILED).append(name)
    print(('ok   ' if ok else 'FAIL ') + name + ('' if ok or detail == '' else '  --  ' + str(detail)[:1500]), flush=True)
    return ok


def skip(name, why):
    SKIPPED.append(name)
    print('skip %s: %s' % (name, why), flush=True)


def wait_for(pred, timeout):
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        if pred():
            return True
        time.sleep(0.02)
    return pred()


def key_of(jid):
    return hashlib.sha512(jid.encode()).digest()[:40]


def tree(root):
    """{relative path: (is a folder, size, mtime)} of everything under `root`."""
    root = Path(root)
    out = {}
    for p in root.rglob('*') if root.exists() else []:
        try:
            st = p.stat()
            out[str(p.relative_to(root))] = (p.is_dir(), 0 if p.is_dir() else st.st_size, 0 if p.is_dir() else st.st_mtime_ns)
        except OSError:
            pass
    return out


def defs(src):
    return {n.name: ast.get_source_segment(src, n) for n in ast.parse(src).body if isinstance(n, (ast.FunctionDef, ast.ClassDef))}


# 0.3.2 review (the key card's "Open the page again"): garlic_login's first lines, which returned while a login waited, now
# open that login's code page in the browser again (S5b, S5c); every other line of it is as before (K8, W5)
REOPEN_OLD = ("    with LOCK:\n"
              "        if LOGIN['status'] == 'pending':\n"
              "            return\n")
REOPEN_NEW = ("    with LOCK:\n"
              "        waiting, again = LOGIN['status'] == 'pending', str(LOGIN['url'] or '')\n"
              "    if waiting:\n"
              "        # 0.3.2 review: a login already waits for its code: open that code's page in the browser again, no new code (the\n"
              "        # key card's \"Open the page again\"; the page inside Astra XO cannot open a window itself: no allow-popups)\n"
              "        if again.startswith('https://garlicsaves.com/'):\n"
              "            try:\n"
              "                import webbrowser\n"
              "                webbrowser.open(again)\n"
              "            except Exception:\n"
              "                pass\n"
              "        return\n")


def reopened(text):
    """garlic_login's source with exactly the review's lines put back as they were (unchanged when they are not there once)."""
    return text.replace(REOPEN_NEW, REOPEN_OLD, 1) if text and text.count(REOPEN_NEW) == 1 else text


# 0.8.9 ("Get a new key"): a login a newer key or "Keep my old key" ended no longer counts, so garlic_login numbers its
# login and its poll stops, says nothing and saves nothing once the number moved on (C2, C5, C6); the rest is as before (W5)
RUN_LINES = (
    ("        if not waiting:\n            LOGIN_RUN['n'] += 1\n        run = LOGIN_RUN['n']\n", ""),
    ("        if run != LOGIN_RUN['n']:\n            return\n"
     "        LOGIN.update(status='pending', code=c['user_code'], url=url, error=None, replaced=None, approved=False)\n",
     "        LOGIN.update(status='pending', code=c['user_code'], url=url, error=None)\n"),
    ("    def failed(why):\n        with LOCK:\n            if run == LOGIN_RUN['n']:\n                LOGIN.update(status='error', error=why)\n\n", ""),
    ("            if run != LOGIN_RUN['n']:\n                return\n", ""),
    ("                try:\n                    _save_key(r, run)\n                except Fail as e:\n"
     "                    failed(e.detail)\n                return\n"
     "            return failed(str(r.get('error') or r.get('status') or st))\n"
     "        failed('the code expired; click the button again')\n",
     "                _save_key(r); return\n            with LOCK:\n"
     "                LOGIN.update(status='error', error=str(r.get('error') or r.get('status') or st))\n            return\n"
     "        with LOCK:\n            LOGIN.update(status='error', error='the code expired; click the button again')\n"))


def unnumbered(src):
    """garlic_login without 0.8.9's lines (each must be there exactly once), or None."""
    for new, old in RUN_LINES:
        if not src or src.count(new) != 1:
            return None
        src = src.replace(new, old)
    return src


V6 = 'ipv6'            # 0.9.1: the health check's new line. Named here, so every other line must still be as before


def before_v6(text):
    """diagnose() without 0.9.1's IPv6 line: over_ipv6, its place in the pool and its place in the order, each there exactly
    once; None otherwise. Everything else stays and is compared. engine\\test_ipv6.py checks what the line says."""
    for new, old in (('(internet, console, network, over_ipv6, other_apps)', '(internet, console, network, other_apps)'),
                     ("'network', 'ipv6', 'apps'", "'network', 'apps'")):
        if text.count(new) != 1:
            return None
        text = text.replace(new, old)
    text, n = re.subn(r'(?ms)^    def over_ipv6\(\):.*?(?=^    def other_apps\(\):)', '', text)
    return text if n == 1 else None


DOWN_101 = ("        if not ok and getattr(G, 'server_down', False) is True:     # 1.0.1: GarlicSaves' own server fails (HTTP 5xx); this PC reached it\n"
            "            put('internet', 'Internet and GarlicSaves', 'fail', 'GarlicSaves is down right now: its server answers with an error',\n"
            "                'Not your PC or Astra XO. Wait a few minutes, then run the check again.')\n"
            "            return\n")


JOBERR_101 = ("    if code == 'garlic_unreachable' and detail and garlic_down_now():   # 1.0.1: no key came (Upload, Download): GarlicSaves down?\n"
              "        return {'code': 'garlic_down', 'detail': ''}\n")


def before_101_je(text):
    """_job_error() without 1.0.1's two lines (a transfer whose key did not come while GarlicSaves' own server fails says
    garlic_down): there exactly once, else None. engine\\test_garlic_down.py D8 checks what they do."""
    if text is None or text.count(JOBERR_101) != 1:
        return None
    return text.replace(JOBERR_101, '')


def before_101(text):
    """diagnose() without 1.0.1's GarlicSaves-down line (2026-12-12, the owner: "add the GarlicSaves is down when server are
    down"): those four lines, there exactly once; None otherwise. Everything else stays and is compared.
    engine\\test_garlic_down.py checks what the line says, engine\\test_garlic_reach.py when server_down is set."""
    if text is None or text.count(DOWN_101) != 1:
        return None
    return text.replace(DOWN_101, '')


def old_def(old_src, name):
    """A function or class of app.py as it was before this item, run with this app module's globals (the same temp
    folders and stand-ins): the controls."""
    node = next(n for n in ast.parse(old_src).body if isinstance(n, (ast.FunctionDef, ast.ClassDef)) and n.name == name)
    ns = {}
    exec(compile(ast.Module(body=[node], type_ignores=[]), str(BEFORE / 'app.py'), 'exec'), app.__dict__, ns)
    return ns[name]


def load_old_garlic():
    """garlic.py as it was before this item (the same as 0.3.1's), as a module of its own; None when not there."""
    f = BEFORE / 'garlic.py'
    if not f.is_file():
        return None
    m = types.ModuleType('garlic_before_no_key')
    m.__file__ = str(f)
    exec(compile(f.read_text('utf-8'), str(f), 'exec'), m.__dict__)          # not imported: nothing written beside it
    m.DEFAULT_SERVER = 'http://127.0.0.1:9'
    return m


# ================= the fake GarlicSaves =================
class FakeGarlicSaves:
    """GarlicSaves on 127.0.0.1, as far as this test needs it; every request is recorded (method, path, X-Worker-Key).
    `keys`: the worker keys it takes, any other key gets 401 {"error": "Invalid API key"} (as GarlicSaves answers a
    revoked or made-up one). A new job is a PS5 transfer key job, done at once; a made-up job id gets 404 "Job not found"
    (how POST /api/garlic_key checks a pasted key); the device login hands out `device_key` at once; GET / says 200, and
    so do GarlicSaves' public statistics, GET /api/v1/stats (what reachable() asks since 0.9.5)."""

    def __init__(self, keys=()):
        self.keys, self.device_key, self.reqs, self.jobs, self.lock = set(keys), None, [], [], threading.Lock()
        fake = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def do_GET(self):
                fake.serve(self, 'GET')

            def do_POST(self):
                fake.serve(self, 'POST')
        self.srv = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
        self.srv.daemon_threads = True
        self.url = 'http://127.0.0.1:%d' % self.srv.server_address[1]
        threading.Thread(target=self.srv.serve_forever, kwargs={'poll_interval': 0.05}, daemon=True).start()

    def close(self):
        self.srv.shutdown()
        self.srv.server_close()

    def keyed(self, since=0):
        return [q['key'] for q in self.reqs[since:] if q['key'] is not None]

    def serve(self, h, method):
        n = int(h.headers.get('Content-Length') or 0)
        if n:
            h.rfile.read(n)
        key, path = h.headers.get('X-Worker-Key'), h.path
        with self.lock:
            self.reqs.append({'method': method, 'path': path, 'key': key})

        def answer(code, obj):
            data = json.dumps(obj).encode()
            h.send_response(code)
            h.send_header('Content-Type', 'application/json')
            h.send_header('Content-Length', str(len(data)))
            h.end_headers()
            h.wfile.write(data)
        if path == '/' and method == 'GET':
            return answer(200, {})
        if path == '/api/v1/stats' and method == 'GET':
            return answer(200, {'queued': 0, 'workers_online': 1, 'health': 'online'})
        if path == '/api/v1/device/code' and method == 'POST':
            return answer(200, {'device_code': 'dc-1', 'user_code': 'WDJB-MJHT', 'interval': 1, 'expires_in': 60,
                                'verification_uri_complete': DEVICE_URL})
        if path == '/api/v1/device/token' and method == 'POST':
            if not self.device_key:
                return answer(202, {'status': 'authorization_pending'})
            return answer(200, {'status': 'authorized', 'worker_key': self.device_key, 'installation_id': 'i-1', 'username': 'tester'})
        if not path.startswith('/api/v1/jobs'):
            return answer(404, {'error': 'Not found'})
        if key not in self.keys:
            return answer(401, {'error': 'Invalid API key'})
        if path == '/api/v1/jobs' and method == 'POST':
            with self.lock:
                jid = '%08x-0000-4000-8000-000000000000' % (len(self.jobs) + 1)
                self.jobs.append(jid)
            return answer(200, {'job_id': jid, 'job_token': 'tok', 'status': 'queued'})
        m = re.fullmatch(r'/api/v1/jobs/([0-9a-f-]+)(/result)?', path)
        if m and m.group(1) in self.jobs:
            if m.group(2):
                k = key_of(m.group(1))
                return answer(200, {'key1': k[:16].hex(), 'key2': k[16:32].hex(), 'nonce1': k[32:36].hex(), 'nonce2': k[36:].hex()})
            return answer(200, {'job_id': m.group(1), 'status': 'done'})
        return answer(404, {'error': 'Job not found'})


class Spy:
    """subprocess.run (how garlic.py and app.py start curl), recorded while in place; the real one still runs."""

    def __enter__(self):
        self.calls, self.real = [], subprocess.run
        subprocess.run = self.run
        return self

    def run(self, cmd, *a, **k):
        self.calls.append([str(x) for x in cmd])
        return self.real(cmd, *a, **k)

    def __exit__(self, *a):
        subprocess.run = self.real


def transfer_side(port, timeout=30):
    """As vendor/poc/dt_ppr_client.py: connect, send the 32 bytes, read until the relay closes: (bytes, seconds)."""
    t = time.monotonic()
    with socket.create_connection(('127.0.0.1', port), timeout=5) as s:
        s.settimeout(timeout)
        s.sendall(CLIENT + SERVER)
        got = b''
        while True:
            x = s.recv(64)
            if not x:
                return got, time.monotonic() - t
            got += x


def settle(limit=10.0):
    """Waits until no derive job thread runs any more."""
    return wait_for(lambda: not any(t.name == 'garlic-derive' and t.is_alive() for t in threading.enumerate()), limit)


# ================= G: garlic.py =================
def t_garlic(old):
    src = (HERE / 'garlic.py').read_text('utf-8') + (HERE / 'app.py').read_text('utf-8')
    shared = getattr(old, 'DEFAULT_KEY', None) if old else None
    g = garlic.Garlic(server='http://127.0.0.1:9', proxy='')
    check(g.key == '' and garlic.Garlic(key=None, proxy='').key == '' and not hasattr(garlic, 'DEFAULT_KEY')
          and (shared is None or shared not in src),
          'G1 no fallback: a Garlic without a key has none (no DEFAULT_KEY; the shared key is in neither garlic.py nor app.py)')
    if old:
        check(old.Garlic(proxy='').key == shared and re.fullmatch(r'[0-9a-f]{64}', shared or ''),
              'G1 control: garlic.py before this item fell back to the shared GarlicTransfer key')
    else:
        skip('G1 control', 'no %s' % (BEFORE / 'garlic.py'))
    work = TMP / 'g'
    work.mkdir()
    img = work / SLOT
    img.write_bytes(b'\0' * 4096)
    wz = work / 'workspace.zip'
    wz.write_bytes(b'PK\5\6' + bytes(18))
    fake = FakeGarlicSaves(keys={'test-key'})
    try:
        g = garlic.Garlic(server=fake.url, key='', proxy='')
        said = []
        g.note, g.key_log, g.on_wait = said.append, said.append, lambda s: said.append('wait %s' % s)
        g._last_job = time.monotonic()      # a job was just made: a call that got as far as pacing would wait JOB_GAP s
        jid = '0123abcd-0000-4000-8000-000000000001'
        calls = [('decrypt_many (unlock saves)', lambda: g.decrypt_many([str(img)], str(work / 'out'))),
                 ('encrypt (an edit)', lambda: g.encrypt(str(wz), '0102030405060708', str(work / 'enc'))),
                 ('_submit (a new job)', lambda: g._submit({'operation': 'decrypt', 'platform': 'ps5'}, [(str(img), img.name)])),
                 ('_json (a new job)', lambda: g._json(['-X', 'POST', fake.url + '/api/v1/jobs'], timeout=20)),
                 ('_wait (a job\'s status)', lambda: g._wait(jid, timeout=30)),
                 ('_curl (a job\'s result)', lambda: g._curl([fake.url + '/api/v1/jobs/%s/result' % jid, '-o', str(work / 'r.zip')])),
                 ('derive (the PS5 transfer key)', lambda: g.derive(CLIENT.hex(), SERVER.hex()))]
        threads = {t.ident for t in threading.enumerate()}
        for name, fn in calls:
            with Spy() as spy:
                t = time.monotonic()
                try:
                    fn()
                    out = None
                except Exception as e:
                    out = e
                dt = time.monotonic() - t
            check(isinstance(out, garlic.GarlicNoKey) and getattr(out, 'code', None) == 'no_key' and dt < 0.25 and not spy.calls,
                  'G2 %s without a key: GarlicNoKey (no_key) at once, no curl started (%r, %.3f s, %d curl)' % (name, out, dt, len(spy.calls)))
        started = [t.name for t in threading.enumerate() if t.ident not in threads]
        check(not fake.reqs and not said and 'garlic-derive' not in started,
              'G2 GarlicSaves was not asked, nothing waited or logged (no keys.log line), no derive thread', (fake.reqs, said, started))
        n = len(fake.reqs)
        check(g.reachable() is True and len(fake.reqs) == n + 1 and fake.reqs[-1]['path'] == '/api/v1/stats'
              and fake.reqs[-1]['key'] is None,
              'G3 reachable() needs no key: still asks GarlicSaves (the page\'s network check; its public statistics since '
              '0.9.5), one request, with no key in it')
    finally:
        fake.close()
    if old:
        fake = FakeGarlicSaves(keys={'test-key'})
        try:
            g = old.Garlic(server=fake.url, proxy='')
            try:
                g.decrypt_many([str(img)], str(work / 'out-old'))
                out = None
            except Exception as e:
                out = e
            check(isinstance(out, old.GarlicError) and 'invalid api key' in str(out).lower() and fake.keyed() == [shared],
                  'G4 control: garlic.py before this item sent the shared key to GarlicSaves and got "Invalid API key" back '
                  '(how GarlicSaves answers it since 26 Nov)', (out, len(fake.reqs)))
        finally:
            fake.close()


# ================= R: the key relay =================
def t_relay(old):
    fake = FakeGarlicSaves(keys={'test-key'})
    try:
        g = garlic.Garlic(server=fake.url, key='', proxy='')
        lines, keys = [], []
        g.note, g.key_log = lines.append, keys.append
        relay = garlic.OracleRelay(g, lines.append)
        got, dt = transfer_side(relay.port)
        check(got == b'' and dt < QUICK, 'R1 no key: the relay answers a helper at once, closing without a byte (%.3f s, %r)' % (dt, got))
        wait_for(lambda: lines, 2)
        check(not fake.reqs and not keys and any('key derive failed' in m and 'GarlicNoKey' in m for m in lines)
              and not any('getting the transfer key' in m for m in lines),
              'R1 GarlicSaves not asked, no keys.log line, the log says why', (fake.reqs, keys, lines))
        try:
            from poc.dt_ppr_client import derive_with_oracle         # the helpers' own way to ask the relay
        except ImportError as e:
            skip('R2', 'vendor/poc cannot be imported here (%s)' % e)
        else:
            t = time.monotonic()
            try:
                derive_with_oracle('127.0.0.1', relay.port, CLIENT, SERVER)
                out = None
            except Exception as e:
                out = e
            dt = time.monotonic() - t
            check(isinstance(out, EOFError) and dt < QUICK,
                  'R2 dt_ppr_client (pairing, download, upload) stops at once, not after up to 180 s: %r after %.3f s' % (out, dt))
        g.key = 'test-key'                  # what app._save_key does when a key is saved
        got, dt = transfer_side(relay.port)
        check(len(got) == 40 and fake.jobs and got == key_of(fake.jobs[0]) and fake.keyed() == ['test-key'] * len(fake.keyed())
              and len(fake.keyed()) == 3 and len(keys) == 1 and keys[0].startswith('key ok |'),
              'R3 a key set later on the same Garlic: the same relay brings the 40-byte key with it at once (%s)' % keys)
    finally:
        settle()
        fake.close()
    if old:
        fake = FakeGarlicSaves(keys={'test-key'})
        try:
            g = old.Garlic(server=fake.url, proxy='')
            g.key_log = lambda line: None
            relay = old.OracleRelay(g)
            got, dt = transfer_side(relay.port)
            check(got == b'' and fake.keyed() == [old.DEFAULT_KEY],
                  'R4 control: the relay before this item asked GarlicSaves with the shared key (%d request)' % len(fake.reqs))
        finally:
            settle()
            fake.close()


# ================= the editor: data folder, stand-ins, its HTTP handler =================
class Stand:
    """Stand-ins for whatever would reach a helper, the PS5, the Astra XO bridge or the page's GarlicSaves check; each call
    is recorded in order. A helper is never started: spawn ends the job right there (Fail stood_in)."""

    NAMES = ('spawn', 'run_tool', 'relay', 'hold_save', 'load_account', 'probe_host', 'same_subnet', 'ipv6_view', 'record_history')
    LIMITS = ('bridge_port', 'hold', 'spend', 'refund', 'access')

    def __init__(self):
        self.calls = []
        self.saved = {k: getattr(app, k) for k in self.NAMES}
        self.saved_limits = {k: getattr(axo_limits, k) for k in self.LIMITS}
        real_hold = self.saved['hold_save']
        rec = self.calls_add

        def spawn(args, env=None, stdin_text=None):
            rec('spawn %s' % args[0])
            raise app.Fail('stood_in', 'helper %s not started (test)' % args[0])
        app.spawn = spawn
        app.run_tool = lambda args, timeout=120: rec('run_tool %s' % args[0]) or ''
        app.relay = lambda: rec('relay') or types.SimpleNamespace(port=9)
        app.hold_save = lambda: rec('hold_save') or real_hold()
        app.load_account = lambda sess, acc: rec('load_account %s' % acc.get('owner'))
        app.probe_host = lambda host: rec('probe_host') or None
        app.same_subnet = lambda host: True
        app.ipv6_view = lambda: {'ok': False, 'adapter': 'Ethernet', 'windows': True, 'fix': True, 'need': None, 'busy': False,
                                 'last': None}      # 0.9.1: never this PC's own network adapters
        app.ipv6.run_as_admin = lambda *a, **k: rec('WINDOWS ASKED')      # 0.9.2: an upload must never ask Windows in a test
        app.record_history = lambda sess, c: rec('record_history')
        app.G.reachable = lambda: rec('reachable') or True
        axo_limits.bridge_port = lambda: 1
        axo_limits.hold = lambda psn, detail='': rec('bridge hold') or {'ticket': 'b' * 32, 'mode': 'limited', 'left': 4}
        axo_limits.spend = lambda ticket: rec('bridge spend') or {'ok': True, 'left': 4}
        axo_limits.refund = lambda ticket: rec('bridge refund') or {'ok': True, 'left': 5}
        axo_limits.access = lambda: None

    def calls_add(self, what):
        self.calls.append(what)

    def restore(self):
        for k, v in self.saved.items():
            setattr(app, k, v)
        for k, v in self.saved_limits.items():
            setattr(axo_limits, k, v)
        app.G.__dict__.pop('reachable', None)


class AppServer:
    """The editor's own HTTP handler (class H, or the one before this item) on a spare 127.0.0.1 port."""

    def __init__(self, handler):
        self.srv = ThreadingHTTPServer(('127.0.0.1', 0), handler)
        self.srv.daemon_threads = True
        self.base = 'http://127.0.0.1:%d' % self.srv.server_address[1]
        threading.Thread(target=self.srv.serve_forever, kwargs={'poll_interval': 0.05}, daemon=True).start()

    def close(self):
        self.srv.shutdown()
        self.srv.server_close()


OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))     # loopback: never through a proxy


def post(path, body=None, srv=None):
    """POST as the page does: (HTTP status, JSON)."""
    headers = {'Content-Type': 'application/json'}
    if app.AXO_TOKEN:
        headers['X-Astra-Token'] = app.AXO_TOKEN
    req = urllib.request.Request((srv or SRV).base + path, data=json.dumps(body or {}).encode(), method='POST', headers=headers)
    try:
        with OPENER.open(req, timeout=60) as r:
            return r.status, json.loads(r.read() or b'{}')
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read() or b'{}')


def get_state():
    req = urllib.request.Request(SRV.base + '/api/state', headers={'X-Astra-Token': app.AXO_TOKEN} if app.AXO_TOKEN else {})
    with OPENER.open(req, timeout=30) as r:
        return json.loads(r.read())


def wait_job(timeout=15):
    """GET /api/state's job once the job is no longer running."""
    wait_for(lambda: app.JOB['status'] != 'running', timeout)
    return get_state()['job']


def norm(m):
    return m.replace(str(app.DATA), '<data>')


def run_job(kind, fn, timeout=15):
    """A job through the editor's own job framework (start_job): what it called, how it ended, its log lines."""
    app.JOB['status'] = 'idle'
    STAND.calls.clear()
    app.start_job(kind, fn)
    wait_for(lambda: app.JOB['status'] != 'running', timeout)
    with app.LOCK:
        job = json.loads(json.dumps(app.JOB))
    return {'calls': list(STAND.calls), 'status': job['status'], 'error': job['error'], 'stage': job['stage'],
            'log': [norm(x['m']) for x in job['log']]}


def later_second():
    """job_download and job_refresh_users name a folder after the second they start in: wait for the next second."""
    s = time.strftime('%Y%m%d-%H%M%S')
    while time.strftime('%Y%m%d-%H%M%S') == s:
        time.sleep(0.02)


def no_key():
    app.G.key = ''
    app.CFG.pop('workerKey', None)
    app.KEY_BAD['job'] = None


def with_key(key='test-key'):
    app.G.key = key
    app.CFG['workerKey'] = key


def build(kind):
    """'standalone' (no Astra XO), 'user' (the user build under Astra XO: an upload holds a save) or 'owner'."""
    app.AXO_TOKEN, app.OWNER_BUILD = {'standalone': ('', False), 'user': (TOKEN, False), 'owner': (TOKEN, True)}[kind]


def session(paired=True):
    """A console and one downloaded account in a session folder (a second account on the PS5 is not downloaded), as the
    editor holds them after a download, with one edited slot: the transfer library differs from orig\\."""
    sess = app.DATA / 'consoles' / HOST / 'sessions' / ('20261201-%06d' % next(COUNTER))
    saves = sess / 'lib' / 'Saves' / OWNER / TITLE
    saves.mkdir(parents=True)
    (sess / 'orig').mkdir()
    for n in (SLOT, 'sdimg_sce_sdmemory'):
        (saves / n).write_bytes(b'library copy of ' + n.encode())
        (sess / 'orig' / n).write_bytes(b'as the PS5 sent ' + n.encode())
    d = sess / 'dec' / SLOT
    d.mkdir(parents=True)
    (d / 'SARC0001').write_bytes(b'JSAV' + bytes(60))
    accs = [{'entryId': 82, 'owner': OWNER, 'title': TITLE, 'name': 'tester', 'saved': 2, 'downloaded': True, 'new': False},
            {'entryId': 83, 'owner': OTHER, 'title': TITLE, 'name': 'other', 'saved': 1, 'downloaded': False, 'new': False}]
    (sess / 'account.json').write_text(json.dumps(accs[0]), 'utf-8')
    slots = [{'file': SLOT, 'inner': 'SARC0001', 'dir': str(d), 'account': '0102030405060708', 'modified': True,
              'changes': [{'kind': 'bank', 'from': 1, 'to': 2}], 'items': [], 'locked': False, 'subtitle': 'Mission'}]
    with app.LOCK:
        app.STATE.update(console={'host': '127.0.0.1', 'name': 'Test PS5', 'hostId': HOST, 'firmware': FW, 'ps5Pro': False},
                         paired=paired, session=str(sess), user={'id': OWNER, 'name': 'tester'}, entryId=82, title=TITLE,
                         slots=slots, readyToUpload=True, accounts=accs, exportDir=None)
        app.JOB['status'] = 'idle'
    return sess


# ================= A: the PS5 actions without a key =================
def t_actions(old_src):
    no_key()
    cases = [('pairing', '/api/pair', 'standalone', False), ('download', '/api/download', 'standalone', True),
             ('download, not paired either', '/api/download', 'standalone', False),
             ('the PS5 user list refresh', '/api/refresh_users', 'standalone', True),
             ('upload, user build', '/api/upload', 'user', True), ('upload, owner build', '/api/upload', 'owner', True),
             ('upload outside Astra XO', '/api/upload', 'standalone', True)]
    try:
        for label, path, kind, paired in cases:
            build(kind)
            session(paired)
            before, r0, n0 = tree(app.DATA), len(FAKE.reqs), app.JOB['id']
            STAND.calls.clear()
            with Spy() as spy:
                t = time.monotonic()
                code, out = post(path)
                job = wait_job()
                dt = time.monotonic() - t
            check(code == 200 and out.get('job') == n0 + 1 and job['status'] == 'error'
                  and job['error'] == {'code': 'no_key', 'detail': app.NO_KEY_DETAIL} and dt < QUICK,
                  'A %s without a key: job error no_key at once (HTTP %s, %s, %.2f s)' % (label, code, job.get('error'), dt))
            check(STAND.calls == [] and not spy.calls and len(FAKE.reqs) == r0 and tree(app.DATA) == before and job['stage'] == 'starting'
                  and [x['m'] for x in job['log']] == ['FAIL no_key ' + app.NO_KEY_DETAIL] and app.STATE['readyToUpload'] is True,
                  'A %s: refused first: no save held, no helper or relay, GarlicSaves not asked, nothing written' % label,
                  (STAND.calls, spy.calls, FAKE.reqs[r0:], [x['m'] for x in job['log']]))
        build('user')
        for label, entry in (('an account not on this PC yet (it would be downloaded)', 83), ('an account already downloaded', 82)):
            session()
            before, n0 = tree(app.DATA), app.JOB['id']
            STAND.calls.clear()
            t = time.monotonic()
            code, out = post('/api/account', {'entryId': entry})
            dt = time.monotonic() - t
            check(code == 409 and out == {'error': 'no_key', 'detail': app.NO_KEY_DETAIL} and dt < QUICK and app.JOB['id'] == n0
                  and app.JOB['status'] == 'idle' and STAND.calls == [] and tree(app.DATA) == before,
                  'A switching to %s without a key: HTTP 409 no_key at once, no job, nothing loaded or written' % label, (code, out, STAND.calls))
        build('standalone')
        code, out = post('/api/account', {'entryId': 999})
        check(code == 409 and out.get('error') == 'no_key', 'A the account switch says no_key before it looks at the account (%s)' % out)
        if not old_src:
            return skip('A control', 'no %s' % (BEFORE / 'app.py'))
        # control: the same actions before this item, without a key, went on (to GarlicSaves' check, the relay, a helper)
        for name, kind, how, want in (('job_pair', 'pair', 'standalone', ['relay', 'spawn poc.dt_pair']),
                                      ('job_download', 'download', 'standalone', ['reachable', 'relay', 'spawn dl_worker']),
                                      ('job_refresh_users', 'refresh_users', 'standalone', ['reachable', 'relay', 'spawn dl_worker']),
                                      ('job_upload', 'upload', 'user', ['hold_save', 'bridge hold', 'run_tool poc.dt_metadata', 'relay',
                                                                         'spawn poc.dt_source', 'bridge refund'])):
            build(how)
            session(paired=kind != 'pair')
            later_second()
            r = run_job(kind, old_def(old_src, name))
            check(r['error'] and r['error']['code'] == 'stood_in' and r['calls'] == want,
                  'A control: %s before this item went on without a key: %s' % (name, ', '.join(r['calls'])), r['error'])
        build('standalone')
        session()
        old_srv = AppServer(old_def(old_src, 'H'))
        try:
            STAND.calls.clear()
            n0 = app.JOB['id']
            code, out = post('/api/account', {'entryId': 82}, srv=old_srv)
            wait_for(lambda: app.JOB['status'] != 'running', 15)
            check(code == 200 and out.get('job') == n0 + 1 and STAND.calls == ['load_account %s' % OWNER],
                  'A control: the account switch before this item went on without a key (%s, %s)' % (code, STAND.calls))
        finally:
            old_srv.close()
    finally:
        build('standalone')


# ================= K: key-free actions without a key =================
def t_keyfree(old_src):
    no_key()
    build('standalone')
    session()
    STAND.calls.clear()
    code, out = post('/api/history')
    check(code == 200 and out == {'items': []} and STAND.calls == [], 'K1 History without a key: as before (%s)' % code)
    code, out = post('/api/diagnose')
    checks = {c['id']: c for c in out.get('checks', [])} if code == 200 else {}
    k = checks.get('key', {})
    check(code == 200 and k.get('status') == 'fail' and (k.get('detail'), k.get('fix')) == app.NO_KEY_HEALTH
          and 'Log in to GarlicSaves' in k.get('fix', '') and 'GarlicSaves key' in k.get('detail', ''),
          'K2 health check without a key: its GarlicSaves key line fails, says what the key is for and points to '
          '"Log in to GarlicSaves" (%s)' % k)
    if old_src:
        old = {c['id']: c for c in old_def(old_src, 'diagnose')()}
        same = [i for i in old if i not in ('key', 'disk')]
        check(set(checks) - set(old) == {V6} and set(old) <= set(checks) and all(old[i] == checks[i] for i in same) and old['key']['detail'] == 'No key on this PC yet'
              and old['key']['status'] == 'fail',
              'K2 every other line of the health check as before (0.9.1 added its IPv6 line); before this item its no-key line said '
              'only "No key on this PC yet"',
              (old.get('key'), [i for i in same if old[i] != checks.get(i)]))
    code, out = post('/api/garlic_site')
    check(code == 200 and out == {'url': app.GARLIC_KEY_PAGE} and OPENED[-1:] == [app.GARLIC_KEY_PAGE],
          'K3 garlic_site without a key: as before (its page only noted here, never opened)')
    STAND.calls.clear()
    code, out = post('/api/network')
    check(code == 200 and out == {'ok': True, 'proxy': False} and STAND.calls == ['reachable'], 'K4 the network check without a key: as before')
    # an edit: not refused; its GarlicSaves step (encryption) fails at once with no_key
    real_patch = app.money.patch
    app.money.patch = lambda data, changes, policy=None: (data + b' edited', ['edited'])   # a made-up save: money stood in (0.4.0: policy too)
    change = {'slot': SLOT, 'changes': [{'inv': 0, 'idx': 1, 'value': 5, 'newValue': 5}]}
    try:
        app.G.encrypt = lambda src, account, out, on_status=None: (Path(out).write_bytes(b'encrypted'), out)[1]
        STAND.calls.clear()
        code, out = post('/api/patch', change)
        job = wait_job()
        check(code == 200 and job['status'] == 'done' and job['stage'] == 'ready_to_upload' and STAND.calls == ['run_tool poc.dt_local_saves'],
              'K5 an edit without a key (encryption stood in): not refused, done as before (%s, %s)' % (job.get('error'), STAND.calls))
        del app.G.encrypt                                   # GarlicSaves' own encryption
        r0 = len(FAKE.reqs)
        STAND.calls.clear()
        with Spy() as spy:
            t = time.monotonic()
            code, out = post('/api/patch', change)
            job = wait_job()
            dt = time.monotonic() - t
        check(job['status'] == 'error' and job['error'] == {'code': 'no_key', 'detail': app.NO_KEY_DETAIL} and job['stage'] == 'encrypting'
              and dt < QUICK and not spy.calls and len(FAKE.reqs) == r0 and STAND.calls == [],
              'K5 the same edit with GarlicSaves\' encryption: no_key at once when it gets there, no curl, nothing sent (%.2f s)' % dt,
              (job.get('error'), job.get('stage'), spy.calls))
    finally:
        app.money.patch = real_patch
        app.G.__dict__.pop('encrypt', None)
    # Save Swap from a folder: decrypted saves need no GarlicSaves; PS5 save images do (no_key at once)
    real_scan = app.money.scan
    app.money.scan = lambda data: {'items': [], 'ledger': None}                     # made-up saves: money stood in
    try:
        plain = TMP / 'folders' / 'plain' / 'save1'
        plain.mkdir(parents=True)
        (plain / 'memory.dat').write_bytes(b'JSAV' + os.urandom(2044))
        r0 = len(FAKE.reqs)
        STAND.calls.clear()
        code, out = post('/api/swap_folder', {'path': str(plain.parent)})
        job = wait_job()
        made = [d for d in app.SWAP_LIB.glob('*') if (d / 'source.json').is_file()]
        check(code == 200 and job['status'] == 'done' and len(made) == 1 and len(FAKE.reqs) == r0 and STAND.calls == [],
              'K6 Save Swap from a folder of decrypted saves without a key: added as before, GarlicSaves not needed (%s)' % job.get('error'))
        images = TMP / 'folders' / 'images'
        images.mkdir(parents=True)
        (images / 'sdimg_SAVEDATASARC0000').write_bytes(os.urandom((1 << 20) + 7))
        with Spy() as spy:
            t = time.monotonic()
            code, out = post('/api/swap_folder', {'path': str(images)})
            job = wait_job()
            dt = time.monotonic() - t
        check(job['status'] == 'error' and job['error'] == {'code': 'no_key', 'detail': app.NO_KEY_DETAIL} and dt < QUICK
              and not spy.calls and len(FAKE.reqs) == r0,
              'K6 a folder of PS5 save images without a key: no_key at once when they would go to GarlicSaves, no curl, nothing sent '
              '(%.2f s)' % dt, (job.get('error'), spy.calls))
    finally:
        app.money.scan = real_scan
    session()
    STAND.calls.clear()
    code, out = post('/api/restore')
    job = wait_job()
    check(code == 200 and job['status'] == 'done' and job['stage'] == 'ready_to_upload' and STAND.calls
          and set(STAND.calls) == {'run_tool poc.dt_local_saves'},
          'K7 Restore original without a key: done as before, on this PC only (%s)' % STAND.calls)
    if not old_src:
        return skip('K8', 'no %s' % (BEFORE / 'app.py'))
    old, new = defs(old_src), defs((HERE / 'app.py').read_text('utf-8'))
    same = ['job_patch', '_patch_one', '_import_slot', 'job_swap', 'job_swap_folder', 'unlock_slots', 'load_account', 'job_restore',
            'restore_by_content', 'read_history', 'garlic_set_key', 'garlic_login', '_garlic_post', '_save_key', 'public_state',
            'discover', 'probe_host', 'use_console', 'restore_session', 'start_job', 'hold_save', 'upload_check', '_send_upload',
            'record_history', 'answer_account', 'relay', 'spawn', 'run_tool']
    # 0.6.4 (the owner: "the engine tests that fail now ... how to fix it?"): pinned to the last published editor, line for
    # line (engine\test_pins.py: 0.6.3, plus this update's own lines); every update since this round changed some of these
    # definitions on purpose, each with its own tests, so the old base could never pass again
    import test_pins
    diff = test_pins.drift('app.py', same) + [k for k in same if old.get(k) is None]
    check(not diff, 'K8 app.py: the key-free actions and the plumbing (%d definitions: %s ...) are as in %s, line for line (but for '
          'this update\'s pinned lines)' % (len(same), ', '.join(same[:6]), test_pins.BASE_NAME), diff)


# ================= S: a key saved later =================
def t_saved_later(old_src=None):
    no_key()
    build('standalone')
    session()
    saved_gap = garlic.JOB_GAP
    garlic.JOB_GAP = 0.3                                # several transfer keys within seconds: no 10 s gap between them
    real_relay = STAND.saved['relay']
    try:
        app.RELAY['r'] = None
        relay = real_relay()                            # the editor's own relay, made while there is no key
        got, dt = transfer_side(relay.port)
        check(got == b'' and dt < QUICK, 'S1 no key yet: the editor\'s relay closes at once (%.3f s)' % dt)
        code, out = post('/api/download')
        job = wait_job()
        check(job['error'] and job['error']['code'] == 'no_key', 'S1 no key yet: download no_key (%s)' % job.get('error'))
        r0 = len(FAKE.reqs)
        with Spy() as spy:
            code, out = post('/api/garlic_key', {'key': '  ' + PASTED + '\n'})
        cfg = json.loads((app.DATA / 'config.json').read_text('utf-8')) if (app.DATA / 'config.json').is_file() else {}
        check(code == 200 and out['garlic']['hasKey'] is True and out['garlic']['login']['status'] == 'done' and app.G.key == PASTED
              and app.CFG.get('workerKey') == PASTED and cfg.get('workerKey') == PASTED and FAKE.keyed(r0) == [PASTED] and len(spy.calls) == 1,
              'S2 POST /api/garlic_key: GarlicSaves checks the key once, it is saved (config.json in the data folder), hasKey true, in use at once',
              (code, out.get('garlic'), FAKE.reqs[r0:]))
        later_second()
        STAND.calls.clear()
        code, out = post('/api/download')
        job = wait_job()
        check(job['error'] and job['error']['code'] == 'stood_in' and STAND.calls == ['reachable', 'relay', 'spawn dl_worker'],
              'S3 the next download goes on, no restart (%s)' % STAND.calls)
        r0 = len(FAKE.reqs)
        got, dt = transfer_side(relay.port)
        check(len(got) == 40 and got == key_of(FAKE.jobs[-1]) and FAKE.keyed(r0) == [PASTED] * 3,
              'S4 the relay made before the key now brings the transfer key, asking GarlicSaves with the new key')
        # the device login (as GarlicTransfer 0.4): a key approved in the browser is used as soon as the poll gets it
        no_key()
        (app.DATA / 'config.json').unlink()
        # 0.3.2 review: a waiting login whose page is not on garlicsaves.com (the engine never keeps one): nothing opens
        app.LOGIN.update(status='pending', code='ABCD-EFGH', url='https://example.invalid/device', error=None)
        device = lambda since: [q['path'] for q in FAKE.reqs[since:] if q['path'].startswith('/api/v1/device/')]
        r0, o0 = len(FAKE.reqs), len(OPENED)
        code, out = post('/api/garlic_login')
        check(code == 200 and OPENED[o0:] == [] and not device(r0) and out['garlic']['login']['code'] == 'ABCD-EFGH',
              'S5c POST /api/garlic_login while a login waits with a page off garlicsaves.com: nothing opens, no new code',
              (code, OPENED[o0:], device(r0)))
        app.LOGIN.update(status=None, code=None, url=None, error=None)
        FAKE.device_key = None                          # GarlicSaves says "pending" until S5b is done
        d0 = len(FAKE.reqs)
        code, out = post('/api/garlic_login')
        login = out.get('garlic', {}).get('login', {})
        check(code == 200 and login.get('status') == 'pending' and login.get('code') == 'WDJB-MJHT' and login.get('url') == DEVICE_URL
              and out['garlic']['hasKey'] is False and OPENED[-1:] == [DEVICE_URL],
              'S5 POST /api/garlic_login: the code and its page on the state (the page only noted here), no key yet', login)
        # 0.3.2 review: "Open the page again" asks the engine while the login waits: the same page again, no new code
        r0, o0 = len(FAKE.reqs), len(OPENED)
        code, out = post('/api/garlic_login')
        again = out.get('garlic', {}).get('login', {})
        asked = [p for p in device(r0) if p == '/api/v1/device/code']
        check(code == 200 and OPENED[o0:] == [DEVICE_URL] and not asked and again == login and out['garlic']['hasKey'] is False,
              'S5b POST /api/garlic_login while the login waits: its code page opens again (only noted here), no new code, '
              'the login as it was', (code, OPENED[o0:], asked, again))
        if old_src:
            o0 = len(OPENED)
            old_def(old_src, 'garlic_login')()
            check(len(OPENED) == o0 and app.LOGIN['status'] == 'pending' and device(d0).count('/api/v1/device/code') == 1,
                  'S5b control: before this review, garlic_login did nothing while a login waited (only the page\'s link opened the page)',
                  (OPENED[o0:], device(d0)))
        FAKE.device_key = DEVICE
        wait_for(lambda: app.LOGIN['status'] != 'pending', 15)
        st = get_state()
        cfg = json.loads((app.DATA / 'config.json').read_text('utf-8')) if (app.DATA / 'config.json').is_file() else {}
        check(st['garlic']['hasKey'] is True and st['garlic']['login']['status'] == 'done' and app.G.key == DEVICE and cfg.get('workerKey') == DEVICE,
              'S5 the approved key: saved by the login\'s own poll, hasKey true, in use at once (%s)' % st['garlic'])
        STAND.calls.clear()
        code, out = post('/api/upload')
        job = wait_job()
        check(job['error'] and job['error']['code'] == 'stood_in'
              and STAND.calls == ['hold_save', 'run_tool poc.dt_metadata', 'relay', 'spawn poc.dt_source'],
              'S6 the next upload goes on, no restart (%s)' % STAND.calls)
        r0 = len(FAKE.reqs)
        got, dt = transfer_side(relay.port)
        check(len(got) == 40 and FAKE.keyed(r0) == [DEVICE] * 3, 'S7 the same relay now asks GarlicSaves with the key from the login')
    finally:
        garlic.JOB_GAP = saved_gap
        settle()
        no_key()
        app.LOGIN.update(status=None, code=None, url=None, error=None)


# ================= C: a new key for a PC that has one (0.8.9: "Get a new key") =================
def t_change_key():
    build('standalone')
    session()
    old, calm = 'old-key-0123456789abcdef', dict(status=None, code=None, url=None, error=None, replaced=None, approved=False)
    cfg_file = app.DATA / 'config.json'
    saved_keys, saved_device = FAKE.keys, FAKE.device_key
    cfg = lambda: json.loads(cfg_file.read_text('utf-8'))
    codes = lambda since: [q for q in FAKE.reqs[since:] if q['path'] == '/api/v1/device/code']

    def start():
        app.LOGIN.update(calm)
        with_key(old)
        app.DATA.mkdir(parents=True, exist_ok=True)
        cfg_file.write_text(json.dumps({'workerKey': old, 'proxy': 'kept', 'installationId': 'i-old'}), 'utf-8')
    try:
        start()
        FAKE.device_key = None
        r0, o0 = len(FAKE.reqs), len(OPENED)
        code, out = post('/api/garlic_login')
        g = out['garlic']
        check(code == 200 and len(codes(r0)) == 1 and OPENED[o0:] == [DEVICE_URL] and g['hasKey'] is True and g['login']['status'] == 'pending',
              'C1 with a key saved, POST /api/garlic_login asks for a code and opens the GarlicSaves page', g)
        check(app.G.key == old and cfg()['workerKey'] == old, 'C1 the old key stays in use and in config.json while the login waits')
        code, out = post('/api/garlic_login_cancel')
        FAKE.device_key = DEVICE                        # approved too late: nobody asks any more
        r0 = len(FAKE.reqs)
        time.sleep(4.5)
        check(code == 200 and out['garlic']['login']['status'] is None and out['garlic']['hasKey'] is True and app.G.key == old and cfg()['workerKey'] == old
              and not FAKE.reqs[r0:], 'C2 Keep my old key: the wait ends, GarlicSaves is not asked again, the old key stays', (out['garlic'], FAKE.reqs[r0:]))
        code, out = post('/api/garlic_login')
        wait_for(lambda: app.LOGIN['status'] != 'pending', 15)
        st = get_state()['garlic']
        check(st['login']['status'] == 'done' and st['login']['replaced'] == 'new' and app.G.key == DEVICE == cfg()['workerKey'] == app.CFG['workerKey']
              and cfg()['installationId'] == 'i-1' and cfg()['proxy'] == 'kept', 'C3 approved: the new key replaces the old one, the other settings stay', st)
        check(old not in json.dumps(get_state()) and DEVICE not in json.dumps(get_state()), 'C3 no key on the state the page gets')
        post('/api/garlic_login')
        wait_for(lambda: app.LOGIN['status'] != 'pending', 15)
        check(app.LOGIN['replaced'] == 'same' and app.G.key == DEVICE, 'C4 GarlicSaves gives the same key again: the page is told so')
        # a task that runs when the approval comes keeps its key to its end
        start()
        post('/api/garlic_login')
        with app.LOCK:
            app.JOB['status'] = 'running'
        try:
            time.sleep(5)
            check(app.G.key == old and cfg()['workerKey'] == old and app.LOGIN['status'] == 'pending' and get_state()['garlic']['login']['approved'] is True, 'C5 approved while a task runs: the task keeps the old key')
            # 2026-12-11 review: the approved key is not thrown away, and the engine does not close before it is written
            post('/api/garlic_login_cancel')
            check(app.LOGIN['status'] == 'pending' and app.LOGIN['approved'] is True, 'C5b "Keep my old key" after the approval changes nothing: the approved key still waits for the task', dict(app.LOGIN))

            class Quit(Exception):
                pass

            def watch(fn):
                me, n, sleep0, kill0 = threading.get_ident(), [0], time.sleep, app.kill_proc

                def nap(s):
                    if threading.get_ident() != me:
                        return sleep0(s)
                    n[0] += 1
                    if n[0] > 3:
                        raise Quit('stays')

                def quits():
                    raise Quit('closes')
                time.sleep, app.kill_proc = nap, quits
                try:
                    fn()
                except Quit as e:
                    return str(e)
                finally:
                    time.sleep, app.kill_proc = sleep0, kill0
            job0, quit0, seen0, log0 = app.JOB['status'], app.QUIT_WHEN_IDLE['on'], app.LAST_SEEN['t'], dict(app.LOGIN)
            app.JOB['status'], app.QUIT_WHEN_IDLE['on'], app.LAST_SEEN['t'] = 'done', True, 0
            waits = [watch(app.loader_watch), watch(app.idle_watch)]
            app.LOGIN['approved'] = False
            free = [watch(app.loader_watch), watch(app.idle_watch)]
            app.LOGIN.update(log0)
            app.JOB['status'], app.QUIT_WHEN_IDLE['on'], app.LAST_SEEN['t'] = job0, quit0, seen0
            check(waits == ['stays', 'stays'] and free == ['closes', 'closes'], 'C5c the engine stays open while an approved key is not written yet, and closes as before without one', (waits, free))
            # and an answer that is no JSON never shows its text (a page or a mark around a valid answer would carry the key)
            real_sp = app.subprocess
            app.subprocess = types.SimpleNamespace(TimeoutExpired=real_sp.TimeoutExpired, run=lambda *a, **k: types.SimpleNamespace(
                returncode=0, stdout=b'\xef\xbb\xbf{"status":"authorized","worker_key":"made-up-key-123"}\n200'))
            try:
                raw = app._garlic_post('/api/v1/device/token', {})
            finally:
                app.subprocess = real_sp
            check(raw == (200, {'error': 'GarlicSaves answered HTTP 200'}), 'C5d an answer of GarlicSaves that is no JSON is named by its number, never by its text', raw)
            code, out = post('/api/garlic_key', {'key': PASTED})
            check(code == 409 and out['error'] == 'busy' and app.G.key == old, 'C5 a pasted key is refused while a task runs', (code, out))
        finally:
            with app.LOCK:
                app.JOB['status'] = 'idle'
        wait_for(lambda: app.LOGIN['status'] != 'pending', 5)
        check(app.G.key == DEVICE == cfg()['workerKey'] and app.LOGIN['replaced'] == 'new' and app.LOGIN['approved'] is False, 'C5 the task over: the new key is in use')
        # a pasted key ends a login that waits: a late approval must not replace it
        start()
        FAKE.device_key = None
        post('/api/garlic_login')
        code, out = post('/api/garlic_key', {'key': PASTED})
        FAKE.device_key = DEVICE
        time.sleep(4.5)
        check(code == 200 and out['garlic']['login']['replaced'] == 'new' and app.G.key == PASTED == cfg()['workerKey'] and app.LOGIN['status'] == 'done',
              'C6 a pasted priority key is used, and the login that waited no longer counts', app.LOGIN)
        start()
        code, out = post('/api/garlic_key', {'key': 'wrong-key-0123456789abcdef'})
        check(code == 409 and app.G.key == old and cfg()['workerKey'] == old, 'C7 a key GarlicSaves refuses: the old key stays', (code, out))
        app.LOGIN.update(status='error', error='expired')
        post('/api/garlic_login_cancel')
        check(app.LOGIN['status'] is None and app.LOGIN['error'] is None and app.G.key == old, 'C8 Keep my old key after a failed login: the message goes, the key stays')
        check('/api/garlic_login_cancel' in app.PHONE_ONLY_PC, 'C9 the login for a new key is started and ended on the PC only')
        # 0.8.9 review: a save that fails leaves the old key on disk, byte for byte
        start()
        before, real_write = cfg_file.read_bytes(), Path.write_text

        def full(self, *a, **k):
            self.write_bytes(b'')                       # as a full disk: the file is opened and emptied, then nothing fits
            raise OSError(28, 'No space left on device')
        Path.write_text = full
        try:
            code, out = post('/api/garlic_key', {'key': PASTED})
            pasted = code == 409 and out['error'] == 'login_failed' and cfg_file.read_bytes() == before and app.G.key == old
            post('/api/garlic_login')
            wait_for(lambda: app.LOGIN['status'] != 'pending', 15)
        finally:
            Path.write_text = real_write
        check(pasted and app.LOGIN['status'] == 'error' and app.G.key == old and cfg_file.read_bytes() == before and not list(app.DATA.glob('config.json.*')),
              'C10 the disk is full: a pasted and an approved key are refused, the old key stays in use and in config.json', (code, out, app.LOGIN))
        start()
        app.G.refused_until = app.G.rate_limited_at = 9e9
        post('/api/garlic_key', {'key': PASTED})
        check(app.G.key == PASTED and not app.G.refused_until and not app.G.rate_limited_at, 'C11 a slow-down of the old key does not hold the new one')
        # cancelled while GarlicSaves is still making the code; a task that starts while a pasted key is checked
        start()
        real_post, o0 = app._garlic_post, len(OPENED)

        def slow(path, body):
            app.garlic_login_cancel()
            return real_post(path, body)
        app._garlic_post = slow
        try:
            post('/api/garlic_login')
        finally:
            app._garlic_post = real_post
        check(app.LOGIN['status'] is None and OPENED[o0:] == [] and app.G.key == old, 'C12 cancelled while the code is asked for: no page opens, nothing waits', app.LOGIN)
        with app.LOCK:
            app.JOB['status'] = 'running'
        try:
            app._save_key({'worker_key': PASTED})
            refused = False
        except app.Fail as e:
            refused = e.code == 'busy'
        finally:
            with app.LOCK:
                app.JOB['status'] = 'idle'
        check(refused and app.G.key == old, 'C13 a task that started while the pasted key was checked: refused at once, no silent wait')
        with app.LOCK:
            cfg_file.write_text('{ broken', 'utf-8')
            app.CFG['proxy'] = 'kept'
        post('/api/garlic_key', {'key': PASTED})
        check(cfg()['workerKey'] == PASTED and cfg()['proxy'] == 'kept', 'C14 a config.json that cannot be read: the other settings stay')
        app.CFG.pop('proxy', None)
    finally:
        FAKE.keys, FAKE.device_key = saved_keys, saved_device
        settle()
        no_key()
        app.LOGIN.update(calm)


# ================= W: with a key nothing changes =================
def curl_lines(mod, action, out_dir):
    """The curl command lines (with the timeout given to subprocess.run) of action(g, out_dir) with `mod`'s Garlic (key
    test-key), every curl answered as GarlicSaves would: no process, no network."""
    seen, jid = [], '0123abcd-0000-4000-8000-000000000001'

    def fake_run(cmd, **kw):
        cmd = [str(a) for a in cmd]
        seen.append((cmd, kw.get('timeout')))
        url = next(a for a in cmd if a.startswith('http'))
        if '-o' in cmd and url.endswith('/result'):         # a decrypt or encrypt result: a ZIP
            with zipfile.ZipFile(cmd[cmd.index('-o') + 1], 'w') as zf:
                zf.writestr(SLOT + '/SARC0001', b'JSAV' + bytes(0x1000))
            return subprocess.CompletedProcess(cmd, 0, b'', b'')
        if url.endswith(('/', '/api/v1/stats')) and '%{http_code}' in cmd:       # reachable() (the statistics since 0.9.5)
            return subprocess.CompletedProcess(cmd, 0, b'200', b'')
        if 'POST' in cmd:
            body = {'job_id': jid, 'job_token': 'tok', 'status': 'queued'}
        elif url.endswith('/result'):
            k = key_of(jid)
            body = {'key1': k[:16].hex(), 'key2': k[16:32].hex(), 'nonce1': k[32:36].hex(), 'nonce2': k[36:].hex()}
        else:
            body = {'job_id': jid, 'status': 'done'}
        return subprocess.CompletedProcess(cmd, 0, json.dumps(body).encode() + b'\n#gse#200 ', b'')
    shutil.rmtree(out_dir, ignore_errors=True)
    out_dir.mkdir(parents=True)
    real = subprocess.run
    subprocess.run = fake_run
    try:
        g = mod.Garlic(server='http://127.0.0.1:9', key='test-key', proxy='')
        g.curl = 'curl'
        lines = []
        g.note = g.key_log = lines.append
        try:
            res = action(g, out_dir)
        except Exception as e:
            res = repr(e)
        settle()
    finally:
        subprocess.run = real
    return seen, res, [re.sub(r'\d+\.\d', 'N', x) for x in lines]


def t_with_key(old_src, old_garlic):
    if not old_src or not old_garlic:
        return skip('W', 'no %s' % BEFORE)
    with_key()
    try:
        # W1 GarlicSaves gets the same requests: the curl command lines of every call that sends the key
        work = TMP / 'w'
        work.mkdir()
        img, wz = work / SLOT, work / 'workspace.zip'
        img.write_bytes(b'\0' * 4096)
        wz.write_bytes(b'PK\5\6' + bytes(18))
        actions = {'decrypt_many': lambda g, d: g.decrypt_many([str(img)], str(d)),
                   'encrypt': lambda g, d: g.encrypt(str(wz), '0102030405060708', str(d / 'enc')),
                   'derive': lambda g, d: g.derive(CLIENT.hex(), SERVER.hex()),
                   'reachable': lambda g, d: g.reachable()}
        for name, fn in actions.items():
            new, old = curl_lines(garlic, fn, work / 'out'), curl_lines(old_garlic, fn, work / 'out')
            if name == 'reachable':     # 0.9.5: the same one request, to the public statistics instead of the front page
                old = ([([a[:-1] + '/api/v1/stats' if a.startswith('http') and a.endswith('/') else a for a in c], t)
                        for c, t in old[0]],) + tuple(old[1:])
            keyed = [c for c, _ in new[0] if any(a.startswith('X-Worker-Key') for a in c)]
            check(new[0] and new == old and all('X-Worker-Key: test-key' in c for c in keyed) and (keyed or name == 'reachable'),
                  'W1 %s with a key: the same curl command lines (%d), result and log lines as before' % (name, len(new[0])),
                  (new[1], old[1], new[2], old[2]))
        # W2 the relay: the same log lines and keys.log line as before
        out = {}
        for label, mod in (('new', garlic), ('old', old_garlic)):
            fake = FakeGarlicSaves(keys={'test-key'})
            try:
                g = mod.Garlic(server=fake.url, key='test-key', proxy='')
                lines, keys = [], []
                g.note, g.key_log = lines.append, keys.append
                relay = mod.OracleRelay(g, lines.append)
                got, dt = transfer_side(relay.port)
                settle()
                out[label] = (len(got), [re.sub(r'\d+\.\d+', 'N', x) for x in lines], [re.sub(r'\d+\.\d', 'N', x) for x in keys],
                              [(q['method'], re.sub(r'[0-9a-f-]{36}', 'JOB', q['path']), q['key']) for q in fake.reqs])
            finally:
                fake.close()
        check(out['new'] == out['old'] and out['new'][0] == 40, 'W2 the relay with a key: the same requests, log lines and keys.log line as before',
              out)
        # W3 each action through the job framework: the same calls and job log lines as the code before this item
        for name, kind, how, paired in (('job_pair', 'pair', 'standalone', False), ('job_download', 'download', 'standalone', True),
                                        ('job_download', 'download', 'standalone', False),
                                        ('job_refresh_users', 'refresh_users', 'standalone', True),
                                        ('job_upload', 'upload', 'user', True), ('job_upload', 'upload', 'owner', True),
                                        ('job_upload', 'upload', 'standalone', True)):
            build(how)
            res = []
            for fn in (getattr(app, name), old_def(old_src, name)):
                session(paired)
                later_second()
                res.append(run_job(kind, fn))
            check(res[0] == res[1] and res[0]['calls'] if paired or kind == 'pair' else res[0] == res[1],
                  'W3 %s with a key (%s%s): as before: %s -> %s' % (name, how, '' if paired else ', not paired', ', '.join(res[0]['calls']) or '-',
                                                                     (res[0]['error'] or {}).get('code')), (res[0], res[1]))
        build('standalone')
        old_srv = AppServer(old_def(old_src, 'H'))
        try:
            res = []
            for srv in (SRV, old_srv):
                session()
                STAND.calls.clear()
                n0 = app.JOB['id']
                code, out = post('/api/account', {'entryId': 82}, srv=srv)
                wait_for(lambda: app.JOB['status'] != 'running', 15)
                res.append((code, out.get('job') == n0 + 1, app.JOB['kind'], app.JOB['status'], list(STAND.calls)))
            check(res[0] == res[1] and res[0][-1] == ['load_account %s' % OWNER], 'W3 an account switch with a key: as before (%s)' % (res,))
        finally:
            old_srv.close()
        # W4 the health check with a key, and with a key GarlicSaves refused: as before
        session()
        old_diag = old_def(old_src, 'diagnose')
        for label, bad in (('a key', None), ('a key GarlicSaves refused', 7)):
            app.KEY_BAD['job'] = bad
            new, old = app.diagnose(), old_diag()
            new_l = [c for c in new if c['id'] not in ('disk', V6)]
            old_l = [c for c in old if c['id'] != 'disk']
            ids = [c['id'] for c in new]
            check(new_l == old_l and ids.count(V6) == 1 and [i for i in ids if i != V6] == [c['id'] for c in old],
                  'W4 health check with %s: as before, plus 0.9.1\'s one IPv6 line (%s)' % (label, next((c['detail'] for c in new if c['id'] == 'key'), None)))
        app.KEY_BAD['job'] = None
        # W5 app.py differs from before only by the no-key lines (and, later and on purpose: garlic_login in the 0.3.2 review;
        # guard_detail and the new no_save_to_use in the 0.3.2 final check, where upload_changed's detail leaves Upload again
        # out for an account with no save to use; engine\test_paid_by_content.py V3b checks what they do; garlic_job and
        # unlock_line, the 0.3.3 GarlicSaves wait hooks, are new: engine\test_garlic_wait.py checks what they do)
        o, n = defs(old_src), defs((HERE / 'app.py').read_text('utf-8'))
        changed = sorted(k for k in set(o) | set(n) if o.get(k) != n.get(k))
        # 0.6.4 (the owner: "the engine tests that fail now ... how to fix it?"): pinned to the last published editor, line for
        # line (engine\test_pins.py: 0.6.3, plus this update's own lines); every update since this round changed some of these
        # definitions on purpose, each with its own tests, so the old base could never pass again
        import test_pins
        nokey = ['H', '_job_error', 'diagnose', 'garlic_login', 'job_download', 'job_pair', 'job_refresh_users', 'job_upload', 'need_key']
        drifted = test_pins.drift('app.py')
        check(set(nokey) <= set(changed) and not drifted and test_pins.module_same('app.py'),
              'W5 app.py: the no-key definitions differ from before 0.3.2, and every definition and the module code are as in %s, '
              'line for line (but for this update\'s pinned lines)' % test_pins.BASE_NAME, ([k for k in nokey if k not in changed], drifted))
        line = '[guard] not sent: sdimg_SAVEDATASARC0001 (changed after Upload was pressed)'
        old_detail, same_detail = old_def(old_src, 'guard_detail')(line), []
        for kind in ('owner', 'standalone'):
            build(kind)
            same_detail.append(app.guard_detail(line) == app.guard_detail(line, no_save=False) == old_detail)
        check(all(same_detail), 'W5 guard_detail in the owner\'s copy, outside Astra XO and with a save to use: as before (the 0.3.2 '
              'final check changed it only for an account with no save to use)', same_detail)
        check(n.get('garlic_login') != o.get('garlic_login') and reopened(unnumbered(n.get('garlic_login'))) == o.get('garlic_login'),
              'W5 garlic_login: as before but for the 0.3.2 review\'s first lines (a waiting login\'s code page opens again) and 0.8.9\'s numbered login')
        stripped = {}
        for k in ('job_pair', 'job_download', 'job_refresh_users', 'job_upload', 'H'):
            lines = n[k].splitlines()
            keyed = [i for i, x in enumerate(lines) if x.split('#')[0].strip() == 'need_key()']
            stripped[k] = '\n'.join(x for i, x in enumerate(lines) if i not in keyed) if len(keyed) == 1 else None
        check(all(stripped[k] is not None for k in stripped) and not test_pins.drift('app.py', list(stripped)),
              'W5 pairing, download, refresh, upload and H: one need_key() line each, and as in %s, line for line' % test_pins.BASE_NAME,
              [k for k in stripped if stripped[k] is None] + test_pins.drift('app.py', list(stripped)))
        je_src = before_101_je(n['_job_error']) or ''
        je = [x for x in je_src.splitlines() if x not in o['_job_error'].splitlines()]
        diag = before_101(before_v6(n['diagnose'])) or ''
        dg = [x for x in diag.splitlines() if x not in o['diagnose'].splitlines()]
        check(len(je) == 2 and 'GarlicNoKey' in je[0] and "'no_key'" in je[1] and len(dg) == 2 and 'not has_key' in dg[0] and 'NO_KEY_HEALTH' in dg[1]
              and len(je_src.splitlines()) == len(o['_job_error'].splitlines()) + 2
              and len(diag.splitlines()) == len(o['diagnose'].splitlines()) + 2,
              'W5 _job_error: as before plus GarlicNoKey -> no_key (and 1.0.1\'s two garlic_down lines); diagnose: as before plus the no-key line (2 lines each), '
              '0.9.1\'s IPv6 line and 1.0.1\'s GarlicSaves-down line', (je, dg))
    finally:
        build('standalone')
        no_key()


# ================= main =================
def main():
    global FAKE, STAND, SRV
    t0 = time.monotonic()
    keep = '--keep' in sys.argv[1:]
    old_src = (BEFORE / 'app.py').read_text('utf-8') if (BEFORE / 'app.py').is_file() else None
    old_garlic = load_old_garlic()
    data_before = tree(ROOT / 'data')
    saved = {k: getattr(app, k) for k in ('DATA', 'HISTORY_FILE', 'UNLOCKED', 'SWAP_LIB', 'OUTFIT_NAMES', 'AXO_TOKEN', 'OWNER_BUILD',
                                          'CLEANUP_SCOPE')}
    saved_g = (app.G.server, app.G.key, app.G.proxy)
    app.DATA = TMP / 'data'                             # never the editor's real data folder
    app.DATA.mkdir(parents=True)
    app.HISTORY_FILE = app.DATA / 'history.jsonl'
    app.UNLOCKED, app.SWAP_LIB = app.DATA / 'cache' / 'unlocked', app.DATA / 'swaplib'
    app.OUTFIT_NAMES = app.DATA / 'outfit_names.json'
    app.CLEANUP_SCOPE = lambda proc: False              # the editor's cleanup may end nothing here
    os.environ['GSE_DOCUMENTS'] = str(TMP / 'documents')  # documents_dir(): never the real Documents
    FAKE = FakeGarlicSaves(keys={'test-key', PASTED, DEVICE})
    app.G.server, app.G.proxy = FAKE.url, ''            # anything that would go to GarlicSaves comes here
    no_key()
    build('standalone')
    STAND = Stand()
    SRV = AppServer(app.H)
    try:
        for name, fn in (('G garlic.py', lambda: t_garlic(old_garlic)), ('R the key relay', lambda: t_relay(old_garlic)),
                         ('A the PS5 actions without a key', lambda: t_actions(old_src)),
                         ('K key-free actions without a key', lambda: t_keyfree(old_src)),
                         ('S a key saved later', lambda: t_saved_later(old_src)),
                         ('C a new key for a PC that has one', t_change_key),
                         ('W with a key nothing changes', lambda: t_with_key(old_src, old_garlic))):
            print('---- ' + name, flush=True)
            t1 = time.monotonic()
            try:
                fn()
            except Exception:
                check(False, '%s raised' % name, traceback.format_exc()[-2000:])
            print('     (%.1f s)' % (time.monotonic() - t1), flush=True)
    finally:
        wait_for(lambda: app.JOB['status'] != 'running', 15)
        settle()
        SRV.close()
        FAKE.close()
        STAND.restore()
        app.G.server, app.G.key, app.G.proxy = saved_g
        for k, v in saved.items():
            setattr(app, k, v)
        check(tree(ROOT / 'data') == data_before, 'Z nothing written in the project\'s own data folder')
        check(not BEFORE.is_dir() or not list(BEFORE.rglob('__pycache__')), 'Z nothing written into backups\\before-0.3.2-merge')
        check(set(OPENED) <= {app.GARLIC_KEY_PAGE, DEVICE_URL}, 'Z no browser opened: the pages it would open were only noted', OPENED)
        if keep:
            print('kept: %s' % TMP)
        else:
            shutil.rmtree(TMP, ignore_errors=True)
    print('%d/%d passed, %d skipped (%.0f s)' % (len(PASSED), len(PASSED) + len(FAILED), len(SKIPPED), time.monotonic() - t0))
    sys.exit(1 if FAILED else 0)


if __name__ == '__main__':
    main()
