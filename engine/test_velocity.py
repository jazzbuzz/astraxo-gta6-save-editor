"""Velocity save service, loopback only (2026-12-16).

The editor can unlock, lock, and ask for pairing keys through Velocity. GarlicSaves stays the
default. These checks use made-up servers on 127.0.0.1 (a port the system picks). They never call
api.vty.dev, a PS5, or the LAN. No real save, key, or console id.

  V1  URL rules: empty API uses the public HTTPS address; HTTP only on this computer; a manager may
      be HTTP on a private address; userinfo, query, or a public HTTP manager is refused
  V2  a stored zip keeps the files and uses method 0; a path with .. is refused
  V3  pairing keys: 80 hex characters become 40 bytes; anything else is refused
  V4  health: the API answers {"ok": true}; HTTP 500 sets server_down
  V5  decrypt: submit with no bearer, attach the file with the job token, poll, download save-tree
  V6  encrypt: the workspace is sent as a stored zip; save-image comes back; a PK zip is refused
  V7  pairing-keys: the 32-byte handshake goes out as two hex values, with the PlayStation address
  V8  a manager that answers contract v1 is used first; if it fails, the API is used
  V9  the default service is GarlicSaves; need_key() still asks for a GarlicSaves key
  V10 Velocity mode: need_key() returns, saves() is the Velocity client, and the four PS5 jobs still
      call need_key() first
  V11 a running job refuses a service change; a bad URL is refused; the choice is saved
"""
import ast, io, json, os, sys, tempfile, threading, zipfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import garlic
import velocity

ok = bad = 0


def check(c, m, why=None):
    global ok, bad
    ok += bool(c)
    bad += not c
    print(('PASS ' if c else 'FAIL ') + m + ('' if c or why is None else '  -> %r' % (why,)), flush=True)


class Fake:
    def __init__(self, handler):
        self.handler = handler
        self.reqs = []
        fake = self

        class H(BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def _read(self):
                n = int(self.headers.get('Content-Length') or 0)
                return self.rfile.read(n) if n else b''

            def do_GET(self):
                fake._go(self, 'GET')

            def do_POST(self):
                fake._go(self, 'POST')

        self.httpd = ThreadingHTTPServer(('127.0.0.1', 0), H)
        self.port = self.httpd.server_address[1]
        self.url = 'http://127.0.0.1:%d' % self.port
        threading.Thread(target=self.httpd.serve_forever, daemon=True).start()

    def _go(self, req, method):
        body = req._read() if method == 'POST' else b''
        self.reqs.append({'method': method, 'path': req.path, 'headers': {k: req.headers.get(k) for k in req.headers}, 'body': body})
        code, kind, payload = self.handler(method, req.path, req.headers, body, self)
        req.send_response(code)
        req.send_header('Content-Type', kind)
        req.send_header('Content-Length', str(len(payload)))
        req.end_headers()
        req.wfile.write(payload)

    def close(self):
        self.httpd.shutdown()
        self.httpd.server_close()


def json_bytes(obj):
    return json.dumps(obj).encode('utf-8')


TOKEN = 'tok-made-up-read'
JOB = 'job-made-up-1'
KEYS = '00112233445566778899aabbccddeeff' + 'ffeeddccbbaa99887766554433221100' + '01020304' + '05060708'
IMAGE = b'S' * 0x1200


def tree_zip(name='sdimg_test'):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, 'w', compression=zipfile.ZIP_STORED) as z:
        z.writestr(name + '/sce_sys/param.sfo', b'param')
        z.writestr(name + '/data.bin', b'save-bytes')
    return buf.getvalue()


def api_handler(mode='ok'):
    def handle(method, path, headers, body, fake):
        if path == '/v1/health':
            if mode == 'down':
                return 500, 'text/plain', b'down'
            return 200, 'application/json', json_bytes({'ok': True, 'accounts': False})
        if method == 'POST' and path == '/v1/jobs':
            data = json.loads(body.decode('utf-8'))
            fake.last_job = data
            if data.get('operation') == 'pairing-keys':
                return 200, 'application/json', json_bytes({'job_id': JOB, 'state': 'queued', 'read_token': TOKEN})
            return 200, 'application/json', json_bytes({'job_id': JOB, 'state': 'holding', 'read_token': TOKEN})
        if method == 'POST' and path == '/v1/artifacts':
            fake.artifact = body
            fake.artifact_headers = {k.lower(): headers.get(k) for k in headers}
            return 200, 'application/json', json_bytes({'artifact_id': 'art-1', 'size': len(body), 'sha256': '0' * 64})
        if method == 'GET' and path == '/v1/jobs/%s/result' % JOB:
            job = getattr(fake, 'last_job', {}) or {}
            if job.get('operation') == 'pairing-keys':
                return 200, 'application/json', json_bytes({'job_id': JOB, 'state': 'completed', 'result': {'keys': KEYS}})
            out = 'save-tree' if job.get('operation') == 'decrypt' else 'save-image'
            return 200, 'application/json', json_bytes({'job_id': JOB, 'state': 'completed', 'result': {'outputs': [{'id': out}]}})
        if method == 'GET' and path == '/v1/jobs/%s/outputs/save-tree' % JOB:
            return 200, 'application/zip', tree_zip()
        if method == 'GET' and path == '/v1/jobs/%s/outputs/save-image' % JOB:
            blob = b'PK' + b'x' * 0x1200 if mode == 'pk' else IMAGE
            return 200, 'application/octet-stream', blob
        if method == 'POST' and path.endswith('/cancel'):
            return 200, 'application/json', json_bytes({'ok': True, 'state': 'cancelled'})
        return 404, 'application/json', json_bytes({'error': {'message': 'no'}})
    return handle


def manager_handler(ok_decrypt=True):
    def handle(method, path, headers, body, fake):
        if path == '/v1/status':
            return 200, 'application/json', json_bytes({'contract': 'v1', 'product': 'velocity-savemgr'})
        if path == '/v1/capabilities':
            return 200, 'application/json', json_bytes({'encrypt': True, 'decrypt': True})
        if method == 'POST' and path == '/v1/uploads':
            if not ok_decrypt:
                return 500, 'application/json', json_bytes({'error': {'message': 'no'}})
            fake.upload_name = headers.get('X-Filename')
            return 200, 'application/json', json_bytes({'id': 'upl-1', 'needs_decrypt': True})
        if path == '/v1/saves/upl-1/files':
            return 200, 'application/json', json_bytes({'needs_decrypt': True, 'files': [{'path': 'data.bin'}]})
        if method == 'POST' and path == '/v1/jobs':
            data = json.loads(body.decode('utf-8'))
            fake.mgr_job = data
            out = 'save-image' if data.get('operation') == 'encrypt' else 'save-tree'
            return 200, 'application/json', json_bytes({'job_id': 'mgr-1', 'state': 'completed', 'outputs': [{'id': out}]})
        if path == '/v1/saves/upl-1/archive':
            return 200, 'application/zip', tree_zip('sdimg_test')
        if path == '/v1/jobs/mgr-1/outputs/save-image':
            return 200, 'application/octet-stream', IMAGE
        return 404, 'application/json', json_bytes({'error': {'message': 'no'}})
    return handle


# V1
check(velocity.clean_api_url('') == velocity.DEFAULT_API, 'V1 empty API address uses the public HTTPS address')
check(velocity.clean_api_url('http://127.0.0.1:9') == 'http://127.0.0.1:9', 'V1 HTTP is allowed on this computer')
try:
    velocity.clean_api_url('http://example.com')
    check(False, 'V1 public HTTP API is refused')
except velocity.VelocityError:
    check(True, 'V1 public HTTP API is refused')
try:
    velocity.clean_api_url('https://user:pass@example.com')
    check(False, 'V1 API userinfo is refused')
except velocity.VelocityError:
    check(True, 'V1 API userinfo is refused')
check(velocity.clean_manager_url('') == '', 'V1 empty manager address means no manager')
check(velocity.clean_manager_url('http://10.0.0.8:8888') == 'http://10.0.0.8:8888', 'V1 manager HTTP is allowed on a private address')
try:
    velocity.clean_manager_url('http://8.8.8.8:8888')
    check(False, 'V1 public HTTP manager is refused')
except velocity.VelocityError:
    check(True, 'V1 public HTTP manager is refused')

# V2
with tempfile.TemporaryDirectory() as tmp:
    src = Path(tmp) / 'work.zip'
    with zipfile.ZipFile(src, 'w', compression=zipfile.ZIP_DEFLATED) as z:
        z.writestr('folder/sce_sys/param.sfo', b'abc')
        z.writestr('folder/chives.json', b'{}')
    dest = velocity.stored_zip(src, Path(tmp) / 'stored.zip')
    with zipfile.ZipFile(dest) as z:
        infos = z.infolist()
        check(all(i.compress_type == zipfile.ZIP_STORED for i in infos) and z.read('folder/chives.json') == b'{}',
              'V2 stored zip keeps the files and uses method 0')
    badzip = Path(tmp) / 'bad.zip'
    with zipfile.ZipFile(badzip, 'w') as z:
        z.writestr('../escape', b'x')
    try:
        velocity.stored_zip(badzip, Path(tmp) / 'out.zip')
        check(False, 'V2 a path with .. is refused')
    except velocity.VelocityError:
        check(True, 'V2 a path with .. is refused')

# V3
check(velocity.keys_from_hex(KEYS) == bytes.fromhex(KEYS) and len(velocity.keys_from_hex(KEYS)) == 40, 'V3 80 hex characters become 40 bytes')
try:
    velocity.keys_from_hex('abcd')
    check(False, 'V3 a short key is refused')
except velocity.VelocityError:
    check(True, 'V3 a short key is refused')

# V4-V7 API
api = Fake(api_handler())
try:
    v = velocity.Velocity(api.url, '')
    check(v.reachable() is True and v.server_down is False, 'V4 API health ok')
    down = Fake(api_handler('down'))
    try:
        vd = velocity.Velocity(down.url, '')
        check(vd.reachable() is False and vd.server_down is True, 'V4 HTTP 500 is not reachable and sets server_down')
    finally:
        down.close()

    with tempfile.TemporaryDirectory() as tmp:
        image = Path(tmp) / 'sdimg_test'
        image.write_bytes(b'encrypted-image')
        out = v.decrypt_many([str(image)], str(Path(tmp) / 'dec'))
        folder = out.get('sdimg_test')
        check(folder and (Path(folder) / 'data.bin').read_bytes() == b'save-bytes', 'V5 decrypt unpacks save-tree', out)
        submit = next(r for r in api.reqs if r['path'] == '/v1/jobs')
        check('Authorization' not in submit['headers'] and json.loads(submit['body'])['operation'] == 'decrypt',
              'V5 decrypt submit has no bearer')
        art = next(r for r in api.reqs if r['path'] == '/v1/artifacts')
        check(art['headers'].get('Authorization') == 'Bearer ' + TOKEN and art['headers'].get('X-Velocity-Job') == JOB
              and art['body'] == b'encrypted-image', 'V5 the save is attached with the job token')

        work = Path(tmp) / 'workspace.zip'
        with zipfile.ZipFile(work, 'w', compression=zipfile.ZIP_DEFLATED) as z:
            z.writestr('folder/sce_sys/param.sfo', b'param')
            z.writestr('folder/chives.json', b'{}')
        locked = Path(tmp) / 'locked.bin'
        v.encrypt(str(work), '0123456789abcdef', str(locked))
        check(locked.read_bytes() == IMAGE, 'V6 encrypt writes the save image')
        sent = api.artifact
        with zipfile.ZipFile(io.BytesIO(sent)) as z:
            check(all(i.compress_type == zipfile.ZIP_STORED for i in z.infolist()), 'V6 encrypt sends a stored zip')
        pk = Fake(api_handler('pk'))
        try:
            vp = velocity.Velocity(pk.url, '')
            try:
                vp.encrypt(str(work), '0123456789abcdef', str(Path(tmp) / 'no.bin'))
                check(False, 'V6 a zip encrypt result is refused')
            except velocity.VelocityError:
                check(True, 'V6 a zip encrypt result is refused')
        finally:
            pk.close()

        v.set_console('127.0.0.1', 'host-made-up')
        blob = v.derive('00112233445566778899aabbccddeeff', 'ffeeddccbbaa99887766554433221100')
        check(blob == bytes.fromhex(KEYS), 'V7 pairing returns the 40-byte key')
        pair = [r for r in api.reqs if r['path'] == '/v1/jobs' and json.loads(r['body']).get('operation') == 'pairing-keys'][-1]
        body = json.loads(pair['body'])
        check(body['address'] == '127.0.0.1' and body['client_value'] == '00112233445566778899aabbccddeeff'
              and 'Authorization' not in pair['headers'], 'V7 pairing-keys carries the handshake and the address')
finally:
    api.close()

# V8 manager first, API fallback
api = Fake(api_handler())
mgr = Fake(manager_handler(True))
try:
    v = velocity.Velocity(api.url, mgr.url)
    with tempfile.TemporaryDirectory() as tmp:
        image = Path(tmp) / 'sdimg_test'
        image.write_bytes(b'encrypted-image')
        out = v.decrypt_many([str(image)], str(Path(tmp) / 'dec'))
        check(out.get('sdimg_test') and not any(r['path'] == '/v1/jobs' for r in api.reqs), 'V8 manager decrypt is used when it answers', out)
        work = Path(tmp) / 'workspace.zip'
        with zipfile.ZipFile(work, 'w') as z:
            z.writestr('folder/chives.json', b'{}')
        locked = Path(tmp) / 'locked.bin'
        v.encrypt(str(work), '0123456789abcdef', str(locked))
        check(locked.read_bytes() == IMAGE and mgr.mgr_job.get('operation') == 'encrypt', 'V8 manager encrypt is used when it answers')
finally:
    mgr.close()
    api.close()

api = Fake(api_handler())
mgr = Fake(manager_handler(False))
try:
    v = velocity.Velocity(api.url, mgr.url)
    notes = []
    v.note = notes.append
    with tempfile.TemporaryDirectory() as tmp:
        image = Path(tmp) / 'sdimg_test'
        image.write_bytes(b'encrypted-image')
        out = v.decrypt_many([str(image)], str(Path(tmp) / 'dec'))
        check(out.get('sdimg_test') and any(r['path'] == '/v1/jobs' for r in api.reqs) and notes,
              'V8 a manager failure falls back to the API', (out, notes))
finally:
    mgr.close()
    api.close()

# V9-V11 engine selection
import app

check(app.save_service() == 'garlic' and app.saves() is app.G, 'V9 the default save service is GarlicSaves')
old_key = app.G.key
app.G.key = None
app.CFG.pop('saveService', None)
try:
    app.need_key()
    check(False, 'V9 Garlic mode still needs a key')
except app.Fail as e:
    check(e.code == 'no_key', 'V9 Garlic mode still needs a key', getattr(e, 'code', e))
app.G.key = old_key

src = Path(__file__).with_name('app.py').read_text('utf-8')
tree = ast.parse(src)
defs = {n.name: n for n in tree.body if isinstance(n, ast.FunctionDef)}
for name in ('job_pair', 'job_download', 'job_refresh_users', 'job_upload'):
    fn = defs[name]
    body = fn.body[1:] if ast.get_docstring(fn) else fn.body
    first = body[0]
    ok_first = isinstance(first, ast.Expr) and isinstance(first.value, ast.Call) and getattr(first.value.func, 'id', None) == 'need_key'
    check(ok_first, 'V10 %s still calls need_key() first' % name)
diag = defs['diagnose']
ifs = [i for i, n in enumerate(diag.body) if isinstance(n, ast.If) and ast.unparse(n.test) == 'not has_key']
check(len(ifs) == 1 and ast.unparse(diag.body[ifs[0] - 1]).startswith("put('key', 'GarlicSaves key',"),
      'V10 diagnose still puts the no-key line right after the GarlicSaves key line')

tmp = Path(tempfile.mkdtemp())
old_data, old_cfg = app.DATA, dict(app.CFG)
app.DATA = tmp
app.CFG.clear()
app.CFG.update(old_cfg)
try:
    app.set_save_service({'service': 'velocity', 'apiUrl': 'http://127.0.0.1:9', 'managerUrl': ''})
    check(app.save_service() == 'velocity' and app.saves() is app.V, 'V10 Velocity mode uses the Velocity client')
    app.G.key = None
    app.need_key()
    check(True, 'V10 Velocity mode does not need a GarlicSaves key')
    app.G.key = old_key
    app.JOB['status'] = 'running'
    try:
        app.set_save_service({'service': 'garlic'})
        check(False, 'V11 a running job refuses a service change')
    except app.Fail as e:
        check(e.code == 'busy', 'V11 a running job refuses a service change', getattr(e, 'code', e))
    app.JOB['status'] = 'idle'
    try:
        app.set_save_service({'service': 'velocity', 'apiUrl': 'http://example.com'})
        check(False, 'V11 a bad API address is refused')
    except app.Fail as e:
        check(e.code == 'bad_request', 'V11 a bad API address is refused', getattr(e, 'code', e))
    saved = json.loads((tmp / 'config.json').read_text('utf-8'))
    check(saved.get('saveService') == 'velocity', 'V11 the Velocity choice is saved')
    st = app.public_state()
    check(st.get('velocity', {}).get('service') == 'velocity', 'V11 state names the Velocity service')
finally:
    app.JOB['status'] = 'idle'
    app.DATA = old_data
    app.CFG.clear()
    app.CFG.update(old_cfg)
    app.V.set_urls(old_cfg.get('velocityApiUrl'), old_cfg.get('velocityManagerUrl'))
    app.G.key = old_key

print('%d passed, %d failed' % (ok, bad))
sys.exit(1 if bad else 0)
