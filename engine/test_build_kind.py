"""Offline test of the two build kinds (engine/build_kind.py; tools/build_editor.ps1 writes it into its snapshot).

  python engine/test_build_kind.py ["<path to the Astra XO server's tests/ps5_limits.mjs>"]

Each kind gets its own copy of the engine folder with build_kind.py written byte for byte as build_editor.ps1 writes it.
Every case runs in a fresh Python process started the way Astra XO starts the editor: AXO_PS5_TOKEN set, with or without
AXO_PS5_BRIDGE_PORT. A fake loader bridge on a spare 127.0.0.1 port records every request it gets, and the child records
every bridge request it tries. The PS5 transfer is mocked: no PS5, no helper processes, nothing beyond 127.0.0.1, and
the copies keep their data in their own temp folder.
The server's private key is never read (nothing under any .secrets folder is opened). The bridge signs its holds with a
throwaway Ed25519 key made at the start of the run; each child gets the public half on its command line and puts it in
its copy's axo_limits.PUBLIC_KEY_B64 (no shipped code changes). The key built into each copy is checked on its own
against the public copy the Astra XO server's own test pins (server/tests/ps5_limits.mjs, outside .secrets).

  owner: edited saves upload with no bridge request at all, with or without a bridge port, even when the bridge would
         refuse (switched off, none left); limits stay None, so the page shows no saves line.
  user : the 0.3.0 behaviour: no bridge port -> saves_old_loader before anything is sent; hold, spend and refund through
         the bridge; a refused hold sends nothing, nor does a yes signed by another key; and the whole test_limits.py
         suite passes in the user copy.
  both : "Astra XO only" is compiled in (ASTRAXO_ONLY = True): a packaged copy (sys.frozen and sys._MEIPASS as the exe
         sets them, its home and AppData in a temp folder) with astraxo_only.flag deleted still serves nothing without
         Astra XO's key; a build from the tree's file is Astra XO only just while it carries the flag.
Not part of the build (build_editor.ps1 removes engine/test_*.py from its snapshot).
"""
import base64, json, os, re, shutil, subprocess, sys, tempfile, threading, time
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from pathlib import Path

HERE = Path(__file__).resolve().parent
KIND_SOURCE = {'owner': b'OWNER_BUILD = True\nASTRAXO_ONLY = True\n',          # exactly what build_editor.ps1 writes
               'user': b'OWNER_BUILD = False\nASTRAXO_ONLY = True\n'}
TREE_SOURCE = b'OWNER_BUILD = False\n'                                         # the tree's own file
TOKEN = 'test-token-' + 'k' * 20
SERVER_TEST = r'C:\Users\BL3-B\Desktop\Astra XO\Astra XO Project\server\tests\ps5_limits.mjs'   # pins the server's public key


# ================= child: one editor process of one build kind =================
def child(kind_dir, plan, public_key):
    sys.path.insert(0, str(Path(kind_dir) / 'engine'))
    import app, axo_limits, build_kind
    out = {'owner_build': app.OWNER_BUILD, 'kind_file': os.path.abspath(build_kind.__file__),
           'bridge_port': axo_limits.bridge_port(), 'token_set': bool(app.AXO_TOKEN), 'uploads': [], 'events': [],
           'built_in_key': axo_limits.PUBLIC_KEY_B64}
    axo_limits.PUBLIC_KEY_B64 = public_key           # this run's throwaway key: the parent's bridge signs with its private half
    events = out['events']
    real_call = axo_limits._call

    def recording_call(method, path, *a, **k):       # every bridge request (hold, spend, refund, access) passes here
        events.append(['bridge', method, path])
        return real_call(method, path, *a, **k)
    axo_limits._call = recording_call

    fails = {'on': False}

    def fake_send(c, lib, up):
        events.append(['SEND'])
        if fails['on']:
            raise app.Fail('upload_failed', 'process ended')
    app._send_upload = fake_send
    app.record_history = lambda sess, c: None
    app.G.key = 'test-key'                           # 0.3.2: an upload needs this PC's GarlicSaves key, else no_key (never sent)
    app.same_subnet = lambda host: True              # public_state() never looks up a route to the PS5 port
    real_sleep = app.time.sleep
    app.time.sleep = lambda s: None if s == 3 else real_sleep(s)
    sessions = Path(kind_dir) / 'sessions'

    def setup(modified):
        sess = sessions / ('s%d' % (len(list(sessions.iterdir())) if sessions.exists() else 0))
        (sess / 'lib').mkdir(parents=True)
        app.STATE.update(console={'host': '127.0.0.1', 'name': 'PS5 test', 'hostId': 'TEST00000000', 'firmware': '00000000'},
                         paired=True, session=str(sess), user={'id': 'u1', 'name': 'Player'}, entryId=1, title='PPSA01547',
                         readyToUpload=True,
                         slots=[{'file': 'sdimg_SAVEDATASARC0001', 'modified': modified, 'items': [],
                                 'changes': [{'kind': 'bank'}] if modified else []}])

    for case in plan:
        mark = len(events)
        setup(case['modified'])
        fails['on'] = case.get('fails', False)
        try:
            app.job_upload()
            code = None
        except app.Fail as e:
            code = e.code
        out['uploads'].append({'name': case['name'], 'code': code, 'events': events[mark:],
                               'ready': app.STATE['readyToUpload']})
    fails['on'] = False

    # the page: limits_state() and /api/state's limits (a user build fetches them in the background)
    first = app.limits_state()
    started = app.LIMITS['busy']
    for _ in range(200):
        if not app.LIMITS['busy']:
            break
        real_sleep(0.025)
    out['limits'] = {'first': first, 'second': app.limits_state(), 'refresh_started': started,
                     'state': app.public_state()['limits']}
    for _ in range(200):                             # let any refresh the second call started finish before the job
        if not app.LIMITS['busy']:
            break
        real_sleep(0.025)

    # one edited upload through the job framework, as the page starts it
    mark = len(events)
    setup(True)
    app.JOB['status'] = 'idle'
    app.start_job('upload', app.job_upload)
    for _ in range(200):
        if app.JOB['status'] != 'running':
            break
        real_sleep(0.025)
    out['job'] = {'status': app.JOB['status'], 'code': (app.JOB.get('error') or {}).get('code'), 'events': events[mark:]}
    print(json.dumps(out))


def packaged_child(kind_dir):
    """As the packaged exe imports app (sys.frozen, sys._MEIPASS = the copy, so astraxo_only.flag is looked up there),
    with no Astra XO key. Its home and AppData are a temp folder (the parent sets USERPROFILE, LOCALAPPDATA, APPDATA):
    a packaged app keeps its data in the home folder. Never calls main()."""
    sys.frozen, sys._MEIPASS = True, str(kind_dir)
    sys.path.insert(0, str(Path(kind_dir) / 'engine'))
    import app

    class NoKey:
        headers = {}
    print(json.dumps({'frozen': app.FROZEN, 'astraxo_only': app.ASTRAXO_ONLY, 'token': bool(app.AXO_TOKEN),
                      'served_without_key': app.H._authorized(NoKey()), 'data': str(app.DATA),
                      'owner_build': app.OWNER_BUILD}))


# ================= parent =================
PASSED, FAILED = [], []


def check(ok, name, detail=''):
    (PASSED if ok else FAILED).append(name)
    if not ok:
        print('FAIL', name, detail)


BRIDGE = {'mode': 'good', 'calls': []}


def make_keys():
    """This run's throwaway Ed25519 keys: the one the bridge signs with (each child gets its public half), and another."""
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    return Ed25519PrivateKey.generate(), Ed25519PrivateKey.generate()


def public_b64(key):
    from cryptography.hazmat.primitives import serialization
    raw = key.public_key().public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)
    return base64.b64encode(raw).decode('ascii')


def server_public_copy(path):
    """The public key the server's test pins as "the one built into the editor contract", or None."""
    try:
        text = Path(path).read_text('utf-8')
    except (OSError, UnicodeDecodeError):
        return None
    found = re.findall(r'built into the editor contract["\'][^\n]*?={2,3}\s*["\']([A-Za-z0-9+/]{43}=)["\']', text)
    return found[0] if len(found) == 1 else None


def names_secrets(path):
    """True when `path` lies in a folder named .secrets as Windows reads names: any case, trailing dots and spaces
    dropped (".secrets." and ".secrets " are that folder), ".." applied. A string check only (os.path.abspath): nothing
    is opened."""
    return any(part.lower().rstrip('. ') == '.secrets' for p in (Path(path), Path(os.path.abspath(path))) for part in p.parts)


class Bridge(BaseHTTPRequestHandler):
    """The loader's bridge as Astra XO 1.6.36 runs it, with a fixed answer per mode ('badsig': a yes signed by another key)."""
    key = other_key = None

    def log_message(self, *a):
        pass

    def _send(self, code, obj):
        body = json.dumps(obj).encode('utf-8')
        self.send_response(code); self.send_header('Content-Type', 'application/json'); self.send_header('Content-Length', str(len(body)))
        self.end_headers(); self.wfile.write(body)

    def _handle(self, method):
        n = int(self.headers.get('Content-Length') or 0)
        body = json.loads(self.rfile.read(n) or b'{}') if n else {}
        BRIDGE['calls'].append([method, self.path])
        if self.headers.get('X-Astra-Token') != TOKEN:
            return self._send(401, {'ok': False, 'code': 'BAD_TOKEN'})
        m = BRIDGE['mode']
        if self.path == '/ps5/access' and method == 'GET':
            return self._send(200, {'good': {'ok': True, 'mode': 'limited', 'limit': 20, 'used': 9, 'left': 11},
                                    'none': {'ok': True, 'mode': 'limited', 'limit': 20, 'used': 20, 'left': 0},
                                    'off': {'ok': True, 'mode': 'off', 'limit': 0, 'used': 0, 'left': 0}}['good' if m == 'badsig' else m])
        if self.path == '/ps5/hold' and method == 'POST':
            if m == 'off':
                return self._send(403, {'ok': False, 'code': 'PS5_OFF', 'error': 'not switched on'})
            if m == 'none':
                return self._send(409, {'ok': False, 'code': 'PS5_NO_SAVES', 'error': 'no saves left', 'limit': 20, 'used': 20})
            import axo_limits
            exp, ticket = int(time.time()) + 900, 'c' * 32
            key = self.other_key if m == 'badsig' else self.key
            proof = key.sign(axo_limits.signed_text(body.get('nonce', ''), ticket, 7, exp).encode('utf-8'))
            return self._send(200, {'ok': True, 'ticket': ticket, 'user_id': 7, 'exp': exp, 'mode': 'limited', 'left': 10,
                                    'proof': base64.b64encode(proof).decode('ascii')})
        if self.path in ('/ps5/spend', '/ps5/refund') and method == 'POST':
            return self._send(200, {'ok': True, 'left': 10})
        self._send(404, {'ok': False, 'code': 'NOT_FOUND'})

    def do_GET(self):
        self._handle('GET')

    def do_POST(self):
        self._handle('POST')


def make_copy(root, kind):
    """A copy of the engine as build_editor.ps1 snapshots it: no caches, no tests, build_kind.py written for the kind
    ('tree': the tree's own file, as update_app.ps1 or build.bat would build it)."""
    dst = root / kind
    shutil.copytree(HERE, dst / 'engine', ignore=shutil.ignore_patterns('__pycache__', 'test_*.py'))
    (dst / 'engine' / 'build_kind.py').write_bytes(TREE_SOURCE if kind == 'tree' else KIND_SOURCE[kind])
    return dst


def run_packaged(kind_dir, home, tmp):
    """packaged_child in a fresh process: no Astra XO key, home and AppData in the test's temp folder."""
    env = {k: v for k, v in os.environ.items() if not k.startswith(('AXO_', 'GSE_', 'PYTHON'))}
    env.update(USERPROFILE=str(home), LOCALAPPDATA=str(home / 'Local'), APPDATA=str(home / 'Roaming'), TEMP=str(tmp), TMP=str(tmp))
    r = subprocess.run([sys.executable, '-I', str(Path(__file__).resolve()), '--packaged-child', str(kind_dir)],
                       env=env, capture_output=True, text=True, timeout=120)
    try:
        return json.loads(r.stdout.strip().splitlines()[-1])
    except (IndexError, ValueError):
        return {'error': (r.stdout[-1500:], r.stderr[-1500:])}


def run_child(kind_dir, plan, port):
    env = {k: v for k, v in os.environ.items() if not k.startswith(('AXO_', 'GSE_', 'PYTHON'))}
    env['AXO_PS5_TOKEN'] = TOKEN                     # Astra XO mode, as the loader starts the editor
    if port:
        env['AXO_PS5_BRIDGE_PORT'] = str(port)       # Astra XO 1.6.36 passes its bridge; 1.6.35 does not
    BRIDGE['calls'] = []
    r = subprocess.run([sys.executable, '-I', str(Path(__file__).resolve()), '--child', str(kind_dir), json.dumps(plan),
                        public_b64(Bridge.key)], env=env, capture_output=True, text=True, timeout=120)
    try:
        res = json.loads(r.stdout.strip().splitlines()[-1])
    except (IndexError, ValueError):
        print(r.stdout[-2000:], r.stderr[-3000:])
        raise SystemExit('child process failed (exit %s)' % r.returncode)
    res['bridge_got'] = list(BRIDGE['calls'])
    return res


def bridge_events(evs):
    return [e for e in evs if e[0] == 'bridge']


PLAN = [{'name': 'edited', 'modified': True}, {'name': 'free', 'modified': False},
        {'name': 'edited, transfer fails', 'modified': True, 'fails': True}]
HOLD, SPEND, REFUND, ACCESS = ['bridge', 'POST', '/ps5/hold'], ['bridge', 'POST', '/ps5/spend'], ['bridge', 'POST', '/ps5/refund'], ['bridge', 'GET', '/ps5/access']


def main():
    server_test = sys.argv[1] if len(sys.argv) > 1 else SERVER_TEST
    if names_secrets(server_test):
        raise SystemExit('test_build_kind.py reads nothing under .secrets: give it the server\'s tests/ps5_limits.mjs')
    check([names_secrets(os.path.join(tempfile.gettempdir(), *case.split('/')))
           for case in ('a/.secrets/k', 'a/.SECRETS./k', 'a/.secrets /k', 'a/b/../.secrets/k',     # caught
                        'a/secrets/k', 'a/.secretsx/k', 'a/x.secrets/k')] == [True] * 4 + [False] * 3,   # not caught
          '.secrets refusal: any case, trailing dots or spaces and ".." are caught; other folder names are not')
    Bridge.key, Bridge.other_key = make_keys()       # throwaway keys for this run; the server's private key is never read
    server_key = server_public_copy(server_test)     # the server's public key, as its own test pins it (outside .secrets)
    sys.path.insert(0, str(HERE))                    # the parent signs holds with axo_limits.signed_text

    # ---- the tree keeps its one-line file (OWNER_BUILD = False, nothing compiled in about Astra XO) ----
    check((HERE / 'build_kind.py').read_bytes() == TREE_SOURCE, 'tree: engine/build_kind.py is exactly "OWNER_BUILD = False"')

    srv = ThreadingHTTPServer(('127.0.0.1', 0), Bridge)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    port = srv.server_address[1]
    tmp = Path(tempfile.mkdtemp(prefix='gse-kinds-'))
    try:
        owner, user = make_copy(tmp, 'owner'), make_copy(tmp, 'user')

        # ---- owner: never asks the bridge, under Astra XO 1.6.35 (no bridge) and 1.6.36 (a bridge that would say no) ----
        owner_keys = []
        for label, with_port, mode in [('no bridge port (Astra XO 1.6.35)', False, 'off'),
                                       ('bridge says switched off', True, 'off'), ('bridge says none left', True, 'none')]:
            BRIDGE['mode'] = mode
            r = run_child(owner, PLAN, port if with_port else None)
            owner_keys.append(r['built_in_key'])
            ups = {u['name']: u for u in r['uploads']}
            n = 'owner, %s: ' % label
            check(r['owner_build'] is True and r['kind_file'].startswith(str(owner)), n + 'OWNER_BUILD from the copy\'s build_kind.py', r['kind_file'])
            check(r['token_set'] and r['bridge_port'] == (port if with_port else None), n + 'started like Astra XO (token, bridge port %s)' % ('set' if with_port else 'absent'))
            check(ups['edited']['code'] is None and ups['edited']['events'] == [['SEND']] and ups['edited']['ready'] is False,
                  n + 'an edited save uploads, with nothing but the transfer', ups['edited'])
            check(ups['free']['code'] is None and ups['free']['events'] == [['SEND']], n + 'a free upload works', ups['free'])
            check(ups['edited, transfer fails']['code'] == 'upload_failed' and ups['edited, transfer fails']['events'] == [['SEND']],
                  n + 'a failed transfer gives its own error, no refund asked', ups['edited, transfer fails'])
            check(r['limits'] == {'first': None, 'second': None, 'refresh_started': False, 'state': None},
                  n + 'limits None on the page, never fetched', r['limits'])
            check(r['job']['status'] == 'done' and r['job']['events'] == [['SEND']], n + 'the upload job finishes', r['job'])
            check(bridge_events(r['events']) == [] and r['bridge_got'] == [], n + 'no bridge request tried or received',
                  (bridge_events(r['events']), r['bridge_got']))
        check(server_key is not None and owner_keys == [server_key] * 3,
              'owner copy: its built-in public key is the Astra XO server\'s (pinned in server/tests/ps5_limits.mjs)',
              (owner_keys, server_key, server_test))

        # ---- user: exactly the 0.3.0 limits ----
        BRIDGE['mode'] = 'good'
        r = run_child(user, PLAN, None)
        ups = {u['name']: u for u in r['uploads']}
        check(server_key is not None and r['built_in_key'] == server_key,
              'user copy: its built-in public key is the Astra XO server\'s (pinned in server/tests/ps5_limits.mjs)',
              (r['built_in_key'], server_key, server_test))
        n = 'user, no bridge port: '
        check(r['owner_build'] is False and r['kind_file'].startswith(str(user)), n + 'OWNER_BUILD False from the copy\'s build_kind.py', r['kind_file'])
        check(ups['edited']['code'] == 'saves_old_loader' and ups['edited']['events'] == [] and ups['edited']['ready'] is True,
              n + 'an edited upload is refused before anything is sent (saves_old_loader)', ups['edited'])
        check(ups['free']['code'] is None and ups['free']['events'] == [['SEND']], n + 'a free upload still works', ups['free'])
        check(r['limits']['state'] is None and r['limits']['refresh_started'] is False, n + 'no limits on the page', r['limits'])
        check(r['job']['status'] == 'error' and r['job']['code'] == 'saves_old_loader' and r['job']['events'] == [],
              n + 'the upload job ends with saves_old_loader', r['job'])
        check(r['bridge_got'] == [], n + 'nothing reached the bridge', r['bridge_got'])

        BRIDGE['mode'] = 'good'
        r = run_child(user, PLAN, port)
        ups = {u['name']: u for u in r['uploads']}
        n = 'user, bridge with saves left: '
        check(ups['edited']['code'] is None and ups['edited']['events'] == [HOLD, ['SEND'], SPEND],
              n + 'hold before sending, spend after', ups['edited'])
        check(ups['free']['code'] is None and ups['free']['events'] == [['SEND']], n + 'a free upload asks no save', ups['free'])
        check(ups['edited, transfer fails']['code'] == 'upload_failed' and ups['edited, transfer fails']['events'] == [HOLD, ['SEND'], REFUND],
              n + 'a failed transfer gives the save back', ups['edited, transfer fails'])
        check(r['limits']['first'] is None and r['limits']['refresh_started'] is True
              and r['limits']['second'] == {'mode': 'limited', 'limit': 20, 'used': 9, 'left': 11}
              and r['limits']['state'] == r['limits']['second'], n + 'limits fetched in the background and shown', r['limits'])
        check(r['job']['status'] == 'done' and r['job']['events'] == [HOLD, ['SEND'], SPEND], n + 'the upload job holds and spends', r['job'])
        check([e[1:] for e in bridge_events(r['events'])] == r['bridge_got'] and ['GET', '/ps5/access'] in r['bridge_got'],
              n + 'the bridge got exactly the requests the editor made', (r['events'], r['bridge_got']))

        for mode, code in [('none', 'saves_none'), ('off', 'saves_off'), ('badsig', 'saves_bad_answer')]:
            BRIDGE['mode'] = mode
            r = run_child(user, PLAN[:2], port)
            ups = {u['name']: u for u in r['uploads']}
            n = 'user, bridge says %s: ' % {'none': 'none left', 'off': 'switched off', 'badsig': 'yes, signed by another key'}[mode]
            check(ups['edited']['code'] == code and ups['edited']['events'] == [HOLD] and ups['edited']['ready'] is True,
                  n + 'the edited upload is refused (%s) and nothing goes to the PS5' % code, ups['edited'])
            check(ups['free']['code'] is None and ups['free']['events'] == [['SEND']], n + 'a free upload still works', ups['free'])
            check(r['job']['status'] == 'error' and r['job']['code'] == code and r['job']['events'] == [HOLD], n + 'the job error reaches the page', r['job'])

        # ---- both kinds: Astra XO only is compiled in, so a packaged copy without astraxo_only.flag (deleted) still
        # serves nothing without Astra XO's key; a build from the tree's file is Astra XO only just through the flag ----
        tree, home = make_copy(tmp, 'tree'), tmp / 'home'
        for d in ('Local', 'Roaming', 'temp'):
            (home / d).mkdir(parents=True, exist_ok=True)
        for label, d, flag, only in (('owner build, flag deleted', owner, False, True), ('user build, flag deleted', user, False, True),
                                     ('tree build without the flag', tree, False, False), ('tree build with the flag', tree, True, True)):
            f = d / 'astraxo_only.flag'
            if flag:
                f.write_text('Packaged into the Astra XO build only\n')
            elif f.exists():
                f.unlink()
            r = run_packaged(d, home, home / 'temp')
            check(r.get('frozen') is True and r.get('token') is False and str(r.get('data', '')).startswith(str(home)),
                  'packaged %s: runs as the exe would, its data in the temp home folder, no key' % label, r)
            check(r.get('astraxo_only') is only and r.get('served_without_key') is (not only),
                  'packaged %s: %s' % (label, 'Astra XO only, nothing served without its key' if only else
                                       'a standalone editor (as before)'), r)

        # ---- user: the whole save-limits suite in the user copy ----
        shutil.copyfile(HERE / 'test_limits.py', user / 'engine' / 'test_limits.py')
        env = {k: v for k, v in os.environ.items() if not k.startswith(('AXO_', 'GSE_', 'PYTHON'))}
        (tmp / 'tmp').mkdir()
        env['TEMP'] = env['TMP'] = str(tmp / 'tmp')     # its own temp folders go away with ours
        t = subprocess.run([sys.executable, '-I', str(user / 'engine' / 'test_limits.py'), str(server_test)], env=env,
                           capture_output=True, text=True, timeout=300)
        last = (t.stdout.strip().splitlines() or [''])[-1]
        check(t.returncode == 0 and last.endswith('passed') and last.split('/')[0] == last.split('/')[1].split()[0],
              'user copy: test_limits.py passes (%s)' % last, t.stdout[-1500:] + t.stderr[-1500:])
    finally:
        srv.shutdown()
        shutil.rmtree(tmp, ignore_errors=True)
    print('%d/%d passed' % (len(PASSED), len(PASSED) + len(FAILED)))
    sys.exit(1 if FAILED else 0)


if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == '--child':
        child(sys.argv[2], json.loads(sys.argv[3]), sys.argv[4])
    elif len(sys.argv) > 1 and sys.argv[1] == '--packaged-child':
        packaged_child(sys.argv[2])
    else:
        main()
