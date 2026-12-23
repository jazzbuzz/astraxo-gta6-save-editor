# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these lines and every other credit in this file.
r"""Console Settings in the PS5's Data Transfer (1.2.5): the editor never sends a console setting to the PS5.

  python -I engine/test_console_settings.py

Ported from Save Garage 1.61.0 by NotHGM (GitHub issue #436 "PS5 Bricked"). When the player ticks Console Settings next to
User data, the PS5 asks the source for its own console settings with 0xB4 after the last save file. Until 1.2.4
vendor\poc\dt_source.py answered every one with zeros (1 for key 0x02020000), and the PS5 took those as its own settings
(video output, no game sound). Now it sends nothing for it, ends the transfer, and the upload stops with the error
'console_settings' (untick Console Settings, then try again).

  S  the source: no code is left that builds a console-setting answer (the GRP5 descriptor, key 0x02020000)
  D  data connection, 0xB4 after the last file: not one byte comes back for it, the connection ends, the [refused] line
     says console_settings (channel data, 1 file), and the control connection is ended too
  C  control connection, 0xB4: not one byte comes back for it, the connection ends, and the data connection is ended too
  N  a transfer without 0xB4: every record on the data and the control connection is byte for byte what 1.2.4 sent
     (backups\before-1.2.5\vendor\poc\dt_source.py), and the helper prints the same lines
  E  app.py: the [refused] line stops the upload with Fail('console_settings') and its English text; without it the
     upload ends as before; the page has a text for console_settings in every language
  R  a real dt_source helper, started by app.spawn through _send_upload (ports 44404-44406, never 1004-1006), and the fake
     PS5 on 127.0.0.1: one file, then 0xB4: nothing comes back for it and the upload stops with console_settings

No PS5 and no LAN address: everything runs on 127.0.0.1 with the fake PS5 and fake key service of engine\test_ps5pro.py.
Temp files only. Not part of the build (build_editor.ps1 leaves engine/test_*.py out of its snapshot).
"""
import ast, json, os, shutil, socket, sqlite3, struct, subprocess, sys, tempfile, threading, time, traceback, types
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path[:0] = [str(HERE), str(ROOT / 'vendor')]
import test_ps5pro as P5                            # its fake PS5 and key service; its main() is not run
from test_ps5pro import FLAG, check, skip, synthetic, wait_for, PASSED, FAILED, SKIPPED

NEW_SOURCE = ROOT / 'vendor' / 'poc' / 'dt_source.py'
OLD_SOURCE = ROOT / 'backups' / 'before-1.2.5' / 'vendor' / 'poc' / 'dt_source.py'    # 1.2.4, as published
P = 44404                                           # the real helper: TCP 44404 / 44405 and UDP 44406 stand in for 1004-1006
GRP5 = struct.pack('<IIQ', 0x02020000, 0, 4)        # a 0xB4 body: console setting 0x02020000, 4 bytes
GRP5_SOUND = struct.pack('<IIQ', 0x0A010000, 0, 4)  # a made-up second setting
TMP = Path(tempfile.mkdtemp(prefix='gse-consettings-'))


def head(cmd, sub=2, size=0, version=0x140):
    return struct.pack('<BBHIQ', cmd, sub, version, 0, size)


def drain(sock, timeout=10):
    """Every raw byte the PC still sends on `sock` until it ends the connection: (bytes, ended)."""
    sock.settimeout(timeout)
    got = b''
    try:
        while True:
            part = sock.recv(65536)
            if not part:
                return got, True
            got += part
    except (ConnectionResetError, ConnectionAbortedError):
        return got, True
    except socket.timeout:
        return got, False


def setup_module(mod):
    """A loaded dt_source with its files in TMP: the metadata (type 1, also the user registry) and an empty manifest."""
    meta = TMP / 'metadata.db'
    if not meta.exists():
        db = sqlite3.connect(meta)
        db.execute('CREATE TABLE user_info_tbl (user_id INTEGER, login_id TEXT)')
        db.execute('INSERT INTO user_info_tbl VALUES (?, ?)', (0x1A2B3C4D, 'tester'))
        db.commit()
        db.close()
    mod.METADATA_PATH = str(meta)
    os.environ['DT_ASSETS'] = str(TMP / 'assets')
    os.environ['DT_MANIFEST'] = str(TMP / 'assets' / 'no-manifest.json')     # none: a file is sent as "noent", final header only
    mod.COMMAND_STATE.update(active=False, sock=None)
    mod.COMMAND_STATE.pop('data_sock', None)
    del mod.LINES[:]


def data_run(mod, oracle, requests, read_each=False):
    """mod.serve_data on one loopback connection. The fake PS5 sends `requests` [(header, body)]; then it reads every record
    the PC sends until the PC ends the connection. Returns (records, raw bytes after the last request, ended, error)."""
    srv = socket.socket()
    srv.bind(('127.0.0.1', 0))
    srv.listen(1)
    res = {'error': None}

    def serve():
        conn, _ = srv.accept()
        with conn:
            try:
                mod.serve_data(conn, '127.0.0.1', oracle.port)
            except Exception as e:
                res['error'] = e
    t = threading.Thread(target=serve, daemon=True)
    t.start()
    recs, raw, ended = [], b'', False
    with socket.create_connection(('127.0.0.1', srv.getsockname()[1]), timeout=15) as s:
        ch, _ = P5.data_hello(s)
        for n, (h, body) in enumerate(requests):
            last = n == len(requests) - 1
            ch.send(h)
            if body:
                ch.send(body)
            if not last and read_each:
                want = read_each[n]
                for _ in range(want):
                    recs.append(ch.recv())
        if read_each:
            raw, ended = drain(s)
        else:
            s.settimeout(15)
            while True:
                try:
                    recs.append(ch.recv())
                except Exception:
                    ended = True
                    break
    t.join(15)
    srv.close()
    return recs, raw, ended, res['error']


def refused_events(mod):
    out = []
    for x in mod.LINES:
        if x.startswith('[refused] '):
            try:
                out.append(json.loads(x[len('[refused] '):]))
            except ValueError:
                out.append(x)
    return out


# ================= S: the source =================
def t_source():
    src = NEW_SOURCE.read_text('utf-8')
    ints = {n.value for n in ast.walk(ast.parse(src)) if isinstance(n, ast.Constant) and isinstance(n.value, int)}
    check(0x35505247 not in ints and 0x02020000 not in ints,
          'S1 dt_source.py: no code left that builds a console-setting answer (no GRP5 descriptor 0x35505247, no key 0x02020000)')
    check('NotHGM' in src and '#436' in src, 'S2 dt_source.py credits Save Garage 1.61.0 by NotHGM, GitHub issue #436')


# ================= D: 0xB4 on the data connection =================
def t_data(new, oracle):
    setup_module(new)
    a, b = socket.socketpair()                      # stands in for the control connection of this transfer
    new.COMMAND_STATE.update(active=True, sock=a)
    try:
        # the PS5: the save file (type 2, id 7), then the first console setting
        reqs = [(head(0xB2, 3, 8), struct.pack('<II', 2, 7)), (head(0xB4, 3, len(GRP5)), GRP5), (head(0xB4, 3, len(GRP5_SOUND)), GRP5_SOUND)]
        recs, raw, ended, err = data_run(new, oracle, reqs[:2], read_each=[2])
        check(len(recs) == 2 and recs[0] == head(0xB2, 3) and len(recs[1]) == 1304,
              'D1 the save file goes as before (its answer, then its final header)', [len(r) for r in recs])
        check(raw == b'' and ended, 'D2 0xB4 (Console Settings ticked): not one byte comes back for it, and the PC ends the data '
                                    'connection', (len(raw), ended))
        check(err is None, 'D2 serve_data ends without an error', err)
        ev = refused_events(new)
        check(ev == [{'issue': 'console_settings', 'channel': 'data', 'cmd': '0xb4', 'files': 1}],
              'D3 one [refused] line: console_settings, on the data connection, after 1 file', ev)
        b.settimeout(5)
        try:
            gone = b.recv(1) == b''
        except OSError:
            gone = True
        check(gone, 'D4 the control connection of the transfer is ended too (the PS5 stops before any setting reaches it)')
        check(not any('GRP5' in x for x in new.LINES), 'D5 no "GRP5 key=" answer line any more', [x for x in new.LINES if 'GRP5' in x])
        # the 1.2.4 source, same requests: it answered with a value (the bug), so this test sees the difference
        old = P5.load(OLD_SOURCE, 'dt_source_124_d') if OLD_SOURCE.is_file() else None
        if old is not None:
            setup_module(old)
            recs, raw, ended, err = data_run(old, oracle, reqs[:2], read_each=[2])
            check(len(raw) > 0, 'D6 control: 1.2.4 answered the same 0xB4 with bytes (a made-up console setting)', len(raw))
    finally:
        a.close()
        b.close()
        new.COMMAND_STATE.update(active=False, sock=None)


# ================= C: 0xB4 on the control connection =================
def t_control(new, oracle):
    setup_module(new)
    x, y = socket.socketpair()                      # stands in for the open data connection
    new.COMMAND_STATE['data_sock'] = x
    srv = socket.socket()
    srv.bind(('127.0.0.1', 0))
    srv.listen(1)
    res = {'error': None, 'returned': False}

    def serve():
        conn, _ = srv.accept()
        with conn:
            conn.settimeout(15)
            try:
                new.serve_command(conn, '127.0.0.1', oracle.port)
                res['returned'] = True
            except Exception as e:
                res['error'] = e
    t = threading.Thread(target=serve, daemon=True)
    t.start()
    try:
        with socket.create_connection(('127.0.0.1', srv.getsockname()[1]), timeout=15) as s:
            ch = P5.command_hello(s)
            ch.send(head(0xB4, 2, len(GRP5)))
            ch.send(GRP5)
            raw, ended = drain(s)
        t.join(15)
        check(raw == b'' and ended and res['returned'] and res['error'] is None,
              'C1 0xB4 on the control connection: not one byte comes back for it, and the PC ends the connection', (len(raw), ended, res))
        ev = refused_events(new)
        check(ev == [{'issue': 'console_settings', 'channel': 'control', 'cmd': '0xb4', 'files': 0}],
              'C2 one [refused] line: console_settings, on the control connection', ev)
        y.settimeout(5)
        try:
            gone = y.recv(1) == b''
        except OSError:
            gone = True
        check(gone and new.COMMAND_STATE['active'] is False, 'C3 the data connection is ended too; the command session is over')
    finally:
        srv.close()
        x.close()
        y.close()


# ================= N: a transfer without 0xB4 is unchanged =================
def t_normal(old, new, oracle):
    if not check(old is not None, 'N0 the 1.2.4 source to compare with is there (%s)' % OLD_SOURCE.relative_to(ROOT)):
        return
    user_reg = struct.pack('<IIIIQ', 0x1A2B3C4D, 0x101, 1, 0, 32)
    data_reqs = [(head(0xA0, 1), b''), (head(0xB2, 3, 8), struct.pack('<II', 1, 0)), (head(0xB2, 3, 8), struct.pack('<II', 2, 7)),
                 (head(0xB2, 3, 8), struct.pack('<II', 2, 9)), (head(0xB5, 4, len(user_reg)), user_reg), (head(0xB1, 4), b''),
                 (head(0xB3, 4), b'')]
    got = {}
    for name, mod in (('old', old), ('new', new)):
        setup_module(mod)
        recs, _, ended, err = data_run(mod, oracle, data_reqs)
        lines = [x for x in mod.LINES if not x.startswith('[data] session ended')]
        got[name] = (recs, ended, err, lines)
    o, n = got['old'], got['new']
    check(o[0] and o[0] == n[0] and n[1] and o[2] is None and n[2] is None,
          'N1 data connection without 0xB4 (0xA0, metadata, two files, user registry 0xB5, 0xB1, 0xB3): %d records, byte for byte '
          'as 1.2.4' % len(n[0]), (len(o[0]), len(n[0]), o[2], n[2]))
    check(o[3] == n[3], 'N2 the same helper lines as 1.2.4 (%d)' % len(n[3]),
          [x for x in n[3] if x not in o[3]][:4] + ['--'] + [x for x in o[3] if x not in n[3]][:4])
    check(not refused_events(new), 'N3 no [refused] line in a normal transfer')
    # the control connection: 0xB3 then DisconnectPS5, and 0xB0, 0xB1, 0x92 alone
    for reqs, bye, name in (([(0xB3, 2, 0x140, b'')], True, '0xB3 then 0x94'), ([(0xB0, 2, 0x140, b'')], False, '0xB0'),
                            ([(0xB1, 2, 0x140, b'')], False, '0xB1'), ([(0x92, 2, 0x140, b'abcd')], False, '0x92 (echo)')):
        r = {}
        for which, mod in (('old', old), ('new', new)):
            setup_module(mod)
            r[which] = P5.command_session(mod, reqs, oracle, bye=bye)
        check(r['old']['records'] and r['old']['records'] == r['new']['records'] and r['new']['error'] is None and r['new']['client'] is None
              and r['old']['lines'] == r['new']['lines'],
              'N4 control connection, %s: byte for byte and line for line as 1.2.4' % name,
              (len(r['old']['records']), len(r['new']['records']), r['new']['error'], r['new']['client']))


# ================= E: app.py and the page =================
class FakeProc:
    def __init__(self, lines):
        self.stdout, self.pid, self.returncode = iter([x + '\n' for x in lines]), 0, 0

    def poll(self):
        return 0

    def wait(self, *a):
        return 0


def app_setup(app):
    host_id = 'A1B2C3D4E5F6'
    app.STATE['console'] = {'host': '127.0.0.1', 'name': 'Test PS5', 'hostId': host_id, 'firmware': '14230000'}
    sess = app.console_dir() / 'sessions' / ('test%d' % time.monotonic_ns())
    (sess / 'lib' / 'Saves' / '1a2b3c4d' / 'PPSA01547').mkdir(parents=True, exist_ok=True)
    (sess / 'upload').mkdir(parents=True, exist_ok=True)
    app.STATE.update(session=str(sess), user={'id': '1a2b3c4d', 'name': 'tester'}, entryId=1, title='PPSA01547')
    app.JOB.update(id=app.JOB['id'] + 1, kind='upload', status='running', stage='preparing', hint=None, log=[], error=None)
    return app.STATE['console'], sess / 'lib', sess / 'upload'


def upload_end(app, lines):
    real = app.spawn
    app.spawn = lambda args, env=None, stdin_text=None: FakeProc(lines)
    try:
        c, lib, up = app_setup(app)
        app._send_upload(c, lib, up)
        return 'returned', ''
    except app.Fail as e:
        return e.code, str(e.detail)
    finally:
        app.spawn = real


def t_app(app):
    start = ["[tcp] connection from ('127.0.0.1', 50000)", '[data] GFP5 id=1 type=2 path=x size=1', '[data] GFP5 file complete id=1 bytes=1']
    refused = '[refused] {"issue": "console_settings", "channel": "data", "cmd": "0xb4", "files": 1}'
    compat = ('[compat] the PS5 asked for a console setting (cmd=0xb4 sub=3 key=0x2020000 on the data connection): Console '
              'Settings is ticked in Data Transfer. The editor never sends console settings, so it sent nothing for it and ends '
              'this transfer')
    end = ['[cmd] response complete cmd=0xb3', '[cmd] response complete cmd=0x94']
    code, detail = upload_end(app, start + [refused, compat] + end)
    check(code == 'console_settings' and 'untick' in detail.lower() and 'Console Settings' in detail and 'try again' in detail.lower(),
          'E1 the [refused] line stops the upload: console_settings, its text says untick Console Settings and try again', (code, detail))
    code2, _ = upload_end(app, start + ['[dt] ' + refused] + end)
    check(code2 == 'console_settings', 'E2 also when the helper\'s "[dt] " prompt shares the line', code2)
    check(upload_end(app, start + end) == ('returned', ''), 'E3 without it the upload finishes as before')
    check(upload_end(app, start + [refused.replace('console_settings', 'something_else')] + end) == ('returned', ''),
          'E4 another [refused] issue does not stop it as console_settings')
    # the page: a text for console_settings in every language (node runs i18n.js and locales.js with a stand-in window)
    node = shutil.which('node')
    if not node:
        skip('E5', 'node is not on this PC')
        return
    js = ("const fs=require('fs');global.window={};for(const f of ['i18n.js','locales.js'])"
          "eval(fs.readFileSync(require('path').join(process.argv[1],f),'utf8'));"
          "const out={};for(const id of Object.keys(window.UI_LANGUAGES))out[id]=((window.UI_COPY[id]||{}).errors||{}).console_settings||null;"
          "console.log(JSON.stringify(out));")
    try:
        r = subprocess.run([node, '-e', js, str(ROOT / 'ui')], capture_output=True, text=True, encoding='utf-8', timeout=60)
        texts = json.loads(r.stdout.strip().splitlines()[-1])
    except Exception as e:
        texts = {'error': repr(e)}
    check(len(texts) == 10 and all(isinstance(v, str) and len(v) > 20 for v in texts.values())
          and len(set(texts.values())) == 10 and 'untick' in (texts.get('en') or '').lower(),
          'E5 the page has a console_settings text in all %d languages (English: untick Console Settings)' % len(texts),
          {k: (v or '')[:60] for k, v in texts.items()})


# ================= R: a real helper =================
def t_real_helper(app, oracle, real_spawn):
    if os.name != 'nt':
        skip('R1-R4', 'Windows only (job objects)')
        return
    if not check(P5.ports_free(P), 'R1 the spare ports %d-%d are free' % (P, P + 2)):
        return
    app.PS5_TCP, app.PS5_UDP = (P, P + 1), (P + 2,)
    app.CLEANUP_SCOPE = lambda proc: False
    seen = {}

    def spawn(args, env=None, stdin_text=None):
        env = dict(env or {}, DT_PORT=str(P), DT_DATA_PORT=str(P + 1), DT_DISCOVERY_PORT=str(P + 2))
        if {env['DT_PORT'], env['DT_DATA_PORT'], env['DT_DISCOVERY_PORT']} & {'1004', '1005', '1006', '46606'}:
            raise RuntimeError('refusing a PS5 port')
        env.pop('DT_CONSOLE_IP', None)                  # never told to announce itself to any address
        seen['p'] = real_spawn(args, env=env, stdin_text=stdin_text)
        return seen['p']
    app.spawn = spawn
    c, lib, up = app_setup(app)
    res = {}

    def run():
        try:
            app._send_upload(c, lib, up)
            res['end'] = ('returned', '')
        except app.Fail as e:
            res['end'] = (e.code, str(e.detail))
        except Exception as e:
            res['end'] = (repr(e), '')
    t = threading.Thread(target=run, daemon=True)
    t.start()
    log = up / 'dt-source.log'
    text = lambda: log.read_text('utf-8', 'replace') if log.is_file() else ''
    try:
        if not check(wait_for(lambda: ('source listening on %d' % P) in text(), 30), 'R2 the helper listens on %d' % P, text()[-600:]):
            return
        with socket.create_connection(('127.0.0.1', P), timeout=15) as cs:
            ch = P5.command_hello(cs)
            P5.ask(ch, 0x93, 6, 0x140, synthetic(3, bytes(4), seed=41))      # the original reply: data over IPv4
            with socket.create_connection(('127.0.0.1', P + 1), timeout=15) as ds:
                dch, _ = P5.data_hello(ds)
                dch.send(head(0xB2, 3, 8))
                dch.send(struct.pack('<II', 2, 7))
                file_recs = [dch.recv(), dch.recv()]
                dch.send(head(0xB4, 3, len(GRP5)))
                dch.send(GRP5)
                raw, ended = drain(ds)
            craw, cended = drain(cs)
        check(len(file_recs) == 2 and raw == b'' and ended,
              'R3 a real helper: the file goes, then 0xB4 gets not one byte and the data connection ends', (len(raw), ended))
        check(craw == b'' and cended, 'R3 the control connection ends too, with nothing more sent', (len(craw), cended))
        t.join(30)
        end = res.get('end', ('still running', ''))
        check(end[0] == 'console_settings' and 'untick' in end[1].lower(),
              'R4 the upload stops with console_settings (untick Console Settings, try again)', end)
        check('"issue": "console_settings"' in text() and '0x35505247' not in text(), 'R4 the helper log has the [refused] line')
    finally:
        app.kill_proc()
        t.join(30)
        app.spawn = real_spawn


def main():
    t0 = time.monotonic()
    saved_env = {k: os.environ.get(k) for k in ('DT_ASSETS', 'DT_MANIFEST')}
    new = P5.load(NEW_SOURCE, 'dt_source_new')
    old = P5.load(OLD_SOURCE, 'dt_source_124') if OLD_SOURCE.is_file() else None
    oracle = P5.Oracle()
    import app
    app.DATA = TMP / 'data'                             # never the editor's real data folder
    app.DATA.mkdir(parents=True)
    app.AXO_TOKEN = ''
    app.G.key = 'test-key'                              # never sent: no GarlicSaves call is made here
    app.G.server = 'http://127.0.0.1:9'
    app.same_subnet = lambda host: True
    app.run_tool = lambda args, timeout=120: ''
    app.relay = lambda: types.SimpleNamespace(port=oracle.port)
    app.CLEANUP_SCOPE = lambda proc: False
    real_spawn = app.spawn
    try:
        for name, fn in (('S source', t_source), ('D data connection', lambda: t_data(new, oracle)),
                         ('C control connection', lambda: t_control(new, oracle)), ('N normal transfer', lambda: t_normal(old, new, oracle)),
                         ('E app.py and page', lambda: t_app(app)), ('R real helper', lambda: t_real_helper(app, oracle, real_spawn))):
            print('---- ' + name, flush=True)
            try:
                fn()
            except Exception:
                check(False, '%s raised' % name, traceback.format_exc()[-1500:])
            finally:
                app.spawn = real_spawn
    finally:
        app.kill_proc()
        for k, v in saved_env.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        shutil.rmtree(TMP, ignore_errors=True)
        shutil.rmtree(P5.TMP, ignore_errors=True)
    print('%d/%d passed, %d skipped (%.0f s)' % (len(PASSED), len(PASSED) + len(FAILED), len(SKIPPED), time.monotonic() - t0))
    sys.exit(1 if FAILED else 0)


if __name__ == '__main__':
    main()
