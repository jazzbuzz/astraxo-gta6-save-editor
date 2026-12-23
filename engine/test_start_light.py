# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
r"""2.1.17: the engine starts light (the audit of 2026-12-20): nothing heavy before its first answer, and no PowerShell in
its first seconds.

  python -I engine/test_start_light.py

  I  `import app` in a fresh Python (home, AppData and TEMP in a temp folder, a dead proxy) makes no SSL context and starts
     no process (no PowerShell). Before 2.1.17 it made seven contexts: two with certifi's list at import (2.1.15,
     engine/sgpics.py and engine/stage3d.py, about 0.25 s each here), one more for Velocity (2.1.4, engine/velocity.py,
     about 0.15 s) and one with Windows' own list for each urllib opener (sgpics, stage3d, Velocity, engine/sgbridge.py).
     The ways in are made at the first request now (engine/tlsretry.py Lazy; engine/test_tlsretry.py checks them). A
     control in the same Python shows the counting works.
  V  Velocity: no SSL context and no way in until its first request; then two ways (certifi's list, then Windows' own),
     made once
  L  lan_start (each of its reads starts a hidden Windows PowerShell) does not run before the page's first /api/state, also
     with pings meanwhile; it runs once, LAN_START_DELAY s after it (app.lan_start_later, its own thread); a second
     /api/state does not run it again; main() starts that thread on Windows only and never runs lan_start itself
  E  the engine itself, started from source the way engine/test_lifecycle.py T4f starts it (python -I main.py in a copy of
     the engine folder, so its data folder is the copy's own; a spare loopback port; home, AppData and TEMP in a temp
     folder; a dead proxy), as Astra XO starts it (its key, this test as its loader): it answers /api/ping, and no
     powershell.exe of its own runs in its first seconds, before the page asks, nor in the first seconds after the page's
     first /api/state (before 2.1.17 one started at once)

Offline: no PS5, no LAN, no internet (a dead proxy). Loopback and spare ports only (437xx), never 1004-1006 or 46606. The
engine this test starts may end no process (app.CLEANUP_SCOPE), and this test stops only the processes it started (by
handle, or by pid and creation time). Not part of the build (build_editor.ps1 leaves engine/test_*.py out of its snapshot).
"""
import http.client, json, os, secrets, shutil, socket, ssl, subprocess, sys, tempfile, threading, time, traceback
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
for _k in [k for k in os.environ if k.upper().startswith(('DT_', 'AXO_', 'GSE_'))]:
    del os.environ[_k]                              # this process only: no port, key service or mode from outside
sys.path[:0] = [str(HERE), str(HERE.parent / 'vendor')]

NOWIN = 0x08000000 if os.name == 'nt' else 0
PASSED, FAILED = [], []
TMP = Path(tempfile.mkdtemp(prefix='gse-light-'))


def check(ok, name, detail=''):
    (PASSED if ok else FAILED).append(name)
    print(('PASS ' if ok else 'FAIL ') + name + ('' if ok or detail == '' else '\n     ' + str(detail)[:1500]), flush=True)
    return ok


def spare_port(first):
    for p in range(first, first + 60):
        if p in (1004, 1005, 1006, 46606):
            continue
        s = socket.socket()
        try:
            s.bind(('127.0.0.1', p))
            return p
        except OSError:
            continue
        finally:
            s.close()
    raise RuntimeError('no spare port')


def home_env(name):
    """This process's environment without outside ports, keys, Python settings or proxies; home, AppData and TEMP in a temp
    folder; a dead proxy, so nothing can reach the internet."""
    home = TMP / name
    for d in ('Local', 'Roaming', 'temp'):
        (home / d).mkdir(parents=True, exist_ok=True)
    env = {k: v for k, v in os.environ.items()
           if not k.upper().startswith(('AXO_', 'GSE_', 'DT_', 'PYTHON')) and 'PROXY' not in k.upper()}
    env.update(USERPROFILE=str(home), HOME=str(home), LOCALAPPDATA=str(home / 'Local'), APPDATA=str(home / 'Roaming'),
               TEMP=str(home / 'temp'), TMP=str(home / 'temp'), HTTP_PROXY='http://127.0.0.1:9', HTTPS_PROXY='http://127.0.0.1:9')
    return env


def get(port, path, token=None, timeout=2.0):
    c = http.client.HTTPConnection('127.0.0.1', port, timeout=timeout)
    try:
        c.request('GET', path, headers={'X-Astra-Token': token} if token else {})
        r = c.getresponse()
        return r.status, r.read()
    finally:
        c.close()


# ---------------------------------------------------------------------------------------------------------------------
# I: import app
PROBE = r'''
import json, os, ssl, subprocess, sys, traceback
eng = sys.argv[1]
sys.path[:0] = [eng, os.path.join(eng, 'workers'), os.path.join(os.path.dirname(eng), 'vendor')]
made, started = [], []
_new = ssl.SSLContext.__new__
def counted(cls, *a, **k):
    made.append(''.join(traceback.format_stack(limit=7)[:-1]))
    return _new(cls, *a, **k)
ssl.SSLContext.__new__ = counted
def no_process(*a, **k):
    started.append(repr(a[:1])[:300])
    raise OSError('test_start_light: no process may start while app is imported')
def popen_init(self, *a, **k):
    self._child_created = False
    no_process(*(a[:1] or [k.get('args')]))
subprocess.Popen.__init__ = popen_init
os.system = no_process
if hasattr(os, 'startfile'):
    os.startfile = no_process
import app
out = {'contexts': len(made), 'where': made[:10], 'processes': list(started), 'version': app.VERSION}
n, m = len(made), len(started)
ssl.create_default_context()                    # the controls: a context and a process start are seen
try:
    subprocess.run([sys.executable, '-c', 'pass'])
except OSError:
    pass
out['control'] = [len(made) - n, len(started) - m]
print('RESULT ' + json.dumps(out), flush=True)
'''


def t_import():
    r = subprocess.run([sys.executable, '-I', '-c', PROBE, str(HERE)], cwd=str(TMP), env=home_env('import'), capture_output=True,
                       text=True, encoding='utf-8', errors='replace', timeout=300, creationflags=NOWIN)
    line = [x for x in r.stdout.splitlines() if x.startswith('RESULT ')]
    res = json.loads(line[-1][7:]) if line else {}
    check(r.returncode == 0 and res.get('version'), 'I1 app imports in a fresh Python (home, AppData and TEMP in a temp folder)',
          (r.returncode, r.stdout[-500:], r.stderr[-1500:]))
    check(res.get('control') == [1, 1], 'I2 control: the count sees an SSL context and a process start made after the import', res.get('control'))
    check(res.get('contexts') == 0, 'I3 importing app makes no SSL context (before 2.1.17: seven, certifi\'s list three times)',
          '%s contexts, made at:\n%s' % (res.get('contexts'), '\n'.join(res.get('where') or [])))
    check(res.get('processes') == [], 'I4 importing app starts no process (no PowerShell)', res.get('processes'))


# ---------------------------------------------------------------------------------------------------------------------
# V: Velocity's ways in
def t_velocity():
    import velocity
    made = []
    real_new = ssl.SSLContext.__new__

    def counted(cls, *a, **k):
        made.append(1)
        return real_new(cls, *a, **k)
    ssl.SSLContext.__new__ = counted
    try:
        v = velocity.Velocity(base='http://127.0.0.1:9')
        at_init = len(made)
        ways = v._opens
        at_first = len(made)
        again = v._opens
        at_second = len(made)
    finally:
        ssl.SSLContext.__new__ = real_new
    import importlib.util
    want = 2 if importlib.util.find_spec('certifi') else 1      # certifi's list and Windows' own; Windows' alone without it
    check(at_init == 0 and v._open is None, 'V1 Velocity() makes no SSL context and no way in (app.py makes one at import)', at_init)
    check(len(ways) == want and at_first >= 1 and again is ways and at_second == at_first,
          'V2 at the first request: certifi\'s list and Windows\' own, made once and kept', (len(ways), at_first, at_second))


# ---------------------------------------------------------------------------------------------------------------------
# L: lan_start waits for the page
def t_lan():
    import app
    from http.server import ThreadingHTTPServer
    app.DATA = TMP / 'appdata'                      # never the editor's real data folder
    app.DATA.mkdir(parents=True, exist_ok=True)
    app.AXO_TOKEN = ''
    app.G.server = 'http://127.0.0.1:9'             # nothing here may reach GarlicSaves, the PS5 or the LAN
    app.G.reachable = lambda: True
    app.probe_host = lambda host: None
    app.run_tool = lambda args, timeout=120: ''
    srv = ThreadingHTTPServer(('127.0.0.1', 0), app.H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    port = srv.server_address[1]
    real = (app.STATE_ASKED, app.LAN_START_DELAY, app.lan_start)
    ran = []
    try:
        check(5 <= app.LAN_START_DELAY <= 60, 'L1 LAN_START_DELAY is a short wait after the page is up (%s s)' % app.LAN_START_DELAY)
        app.STATE_ASKED, app.LAN_START_DELAY = threading.Event(), 1.0       # a fresh start; a short wait for the test
        app.lan_start = lambda: ran.append(time.monotonic())
        t = threading.Thread(target=app.lan_start_later, daemon=True)
        t.start()
        pings = []
        end = time.monotonic() + 2.5
        while time.monotonic() < end:
            pings.append(get(port, '/api/ping')[0])
            time.sleep(0.25)
        check(not ran and t.is_alive() and pings and set(pings) == {200},
              'L2 lan_start does not run before the page\'s first /api/state (2.5 s, pings answered meanwhile)', (ran, len(pings)))
        t_state = time.monotonic()
        code = get(port, '/api/state', timeout=60)[0]
        t.join(10)
        check(code == 200 and len(ran) == 1 and ran[0] - t_state >= 0.95 and not t.is_alive(),
              'L3 then it runs once, LAN_START_DELAY s after the first /api/state', (code, [round(x - t_state, 2) for x in ran]))
        get(port, '/api/state', timeout=60)
        time.sleep(1.3)
        check(len(ran) == 1, 'L4 a second /api/state does not run it again', len(ran))
    finally:
        app.STATE_ASKED, app.LAN_START_DELAY, app.lan_start = real
        srv.shutdown()
    src = (HERE / 'app.py').read_text('utf-8')
    main = src[src.find('\ndef main():'):]
    i = main.find('threading.Thread(target=lan_start_later, daemon=True).start()')
    above = main[:i].rstrip(' ').splitlines()[-1] if i > 0 else ''
    check(i > 0 and above.strip().startswith('if lan_access is not None and lan_access.WINDOWS:')
          and 'target=lan_start,' not in main and 'lan_start()' not in main,
          'L5 main() starts lan_start_later in its own thread, on Windows only, and never runs lan_start itself', above)


# ---------------------------------------------------------------------------------------------------------------------
# E: the engine itself, from source
BOOT = ("import os, runpy, sys\n"
        "main_py = sys.argv[1]\n"
        "eng = os.path.dirname(main_py)\n"
        "sys.path[:0] = [eng, os.path.join(eng, 'workers'), os.path.join(os.path.dirname(eng), 'vendor')]\n"
        "sys.argv = [main_py]\n"
        "import app\n"
        "app.CLEANUP_SCOPE = lambda proc: False      # this engine may end no process (none is its to end)\n"
        "runpy.run_path(main_py, run_name='__main__')\n")


def t_engine():
    import psutil
    root = TMP / 'engine-copy'
    shutil.copytree(HERE, root / 'engine', ignore=shutil.ignore_patterns('__pycache__', 'test_*', 'testdata'))
    env = home_env('engine')
    port, token = spare_port(43730), secrets.token_urlsafe(24)
    env.update(GSE_PORT=str(port), GSE_NO_OPEN='1', AXO_PS5_TOKEN=token, AXO_LOADER_PID=str(os.getpid()))
    err = open(TMP / 'engine.err', 'w', encoding='utf-8')
    t0 = time.monotonic()
    p = subprocess.Popen([sys.executable, '-I', '-c', BOOT, str(root / 'engine' / 'main.py')], cwd=str(root), env=env,
                         stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=err, creationflags=NOWIN)
    try:
        born = psutil.Process(p.pid).create_time()
    except psutil.Error:
        born = None
    seen, shells = {}, []

    def family():
        try:
            pr = psutil.Process(p.pid)
            if born is not None and abs(pr.create_time() - born) < 1e-3:
                return [(k, k.create_time()) for k in pr.children(recursive=True)]
        except psutil.Error:
            pass
        return []

    def look():
        for k, ct in family():
            if (k.pid, ct) in seen:
                continue
            try:
                seen[(k.pid, ct)] = k.name().lower()
            except psutil.Error:
                continue
            if seen[(k.pid, ct)] == 'powershell.exe':
                shells.append(round(time.monotonic() - t0, 2))

    def watch(sec):
        end = time.monotonic() + sec
        while time.monotonic() < end and p.poll() is None:
            look()
            time.sleep(0.05)
    try:
        ping = None
        while time.monotonic() - t0 < 90 and p.poll() is None:
            look()
            try:
                st, body = get(port, '/api/ping', timeout=1.0)
                if st == 200 and json.loads(body).get('app') == 'gta6-save-editor':
                    ping = time.monotonic() - t0
                    break
            except (OSError, http.client.HTTPException, ValueError):
                pass
            time.sleep(0.05)
        err.flush()
        check(ping is not None, 'E1 the engine from source answers /api/ping (%s s after its start)' % (ping and round(ping, 2)),
              (p.poll(), (TMP / 'engine.err').read_text('utf-8', 'replace')[-1500:]))
        if ping is None:
            return
        watch(4)
        check(not shells and p.poll() is None, 'E2 no PowerShell in its first seconds, before the page asks (4 s after its first answer)', shells)
        t_state = time.monotonic()
        st = get(port, '/api/state', token, timeout=60)[0]
        watch(6)
        check(st == 200 and not shells and p.poll() is None,
              'E3 nor in the first 6 s after the page\'s first /api/state (lan_start waits LAN_START_DELAY s)',
              (st, shells, round(t_state - t0, 2)))
    finally:
        kids = family()
        if p.poll() is None:
            p.kill()                                # this test's own engine, by its handle
        try:
            p.wait(10)
        except subprocess.TimeoutExpired:
            pass
        for k, ct in kids:                          # only processes of that engine (pid and creation time)
            try:
                if k.is_running() and abs(k.create_time() - ct) < 1e-3:
                    k.kill()
            except psutil.Error:
                pass
        err.close()


def main():
    t0 = time.monotonic()
    try:
        for name, fn in (('I import app', t_import), ('V Velocity', t_velocity), ('L lan_start', t_lan), ('E the engine', t_engine)):
            print('---- ' + name, flush=True)
            t1 = time.monotonic()
            try:
                fn()
            except Exception:
                check(False, '%s raised' % name, traceback.format_exc()[-1500:])
            print('     (%.1f s)' % (time.monotonic() - t1), flush=True)
    finally:
        shutil.rmtree(TMP, ignore_errors=True)
    print('%d/%d passed (%.0f s)' % (len(PASSED), len(PASSED) + len(FAILED), time.monotonic() - t0))
    sys.exit(1 if FAILED else 0)


if __name__ == '__main__':
    main()
