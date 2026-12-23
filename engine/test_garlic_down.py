# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
"""1.0.1 (2026-12-12): the engine says GarlicSaves is down when GarlicSaves' own server fails.

GarlicSaves' own server was down for a few minutes (Cloudflare's "502 Bad Gateway" to every request) and every page said
"Cannot reach the decryption service. Check your network or proxy." The owner: "add the GarlicSaves is down when server are
down". garlic.py's reachable() sets server_down then (engine/test_garlic_reach.py R13-R19); here app.py's answers to it,
with app.G stood in by a made-up GarlicSaves (no network, no PS5, no key of this PC used, nothing written):
  D1 server down: garlic_fail() is garlic_down with its message; net_state(False) adds down: True
  D2 no answer: garlic_unreachable, and net_state(False) is {'ok': False, 'proxy': ...} exactly as before
  D3 GarlicSaves answers: net_state(True) is {'ok': True, 'proxy': ...} exactly (no down key), even with server_down left True
  D4 a stand-in G without server_down, or with a value that is truthy but not True (a test double): never garlic_down
  D5 the health check: its GarlicSaves line says it is down and that it is not this PC; else the lines as before
  D6 Download and the user-list refresh stop at their GarlicSaves check with garlic_down / garlic_unreachable
  D7 a pasted key that gets HTTP 502: garlic_down, nothing saved; 0 (no answer): garlic_unreachable as before
  D8 a transfer that stopped because no key came (garlic_unreachable with its detail): garlic_down when GarlicSaves' own
     server fails now, else as before; the Download check's own garlic_unreachable (no detail) is not asked again
"""
import subprocess, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.dont_write_bytecode = True
import app  # noqa: E402
import tempfile  # noqa: E402

# 2.1.23: Velocity is on by default since 2.1.21; these checks are of GarlicSaves' "down" path, so Velocity is off here, in a
# switch file of this test's own (as test_no_key; never the real api.vty.dev, never the project's data folder)
app.VELOCITY_FILE = Path(tempfile.mkdtemp(prefix='gse-gdown-')) / 'velocity.json'
app.VELOCITY_FILE.write_text('{"on": false}', 'utf-8')

ok = bad = 0


def check(c, m, why=None):
    global ok, bad
    ok += bool(c); bad += not c
    print(('PASS ' if c else 'FAIL ') + m + ('' if c or why is None else '  -> %r' % (why,)), flush=True)


class StandIn:
    """GarlicSaves as the engine sees it: reachable() answers `ok`; server_down as garlic.py would set it."""
    curl, server = 'curl', 'http://127.0.0.1:9'

    def __init__(self, ok, down=False, proxy='', has_down=True):
        self.ok, self.proxy, self.key, self.calls = ok, proxy, 'made-up-key-not-real', 0
        if has_down:
            self.server_down = down

    def reachable(self):
        self.calls += 1
        return self.ok


def code_of(fn):
    try:
        fn()
    except app.Fail as e:
        return e.code, e.detail
    return None, None


def main():
    real_g, real_console, real_paired = app.G, app.STATE.get('console'), app.STATE.get('paired')
    real_run = app.subprocess.run
    try:
        app.G = StandIn(False, True, proxy='http://127.0.0.1:9')
        f = app.garlic_fail()
        check(f.code == 'garlic_down' and f.detail == '' and 'down right now' in app.GARLIC_DOWN_MSG and 'not your PC' in app.GARLIC_DOWN_MSG,
              'D1 server down: garlic_fail() is garlic_down, with no English detail under the page\'s own text', (f.code, f.detail))
        check(app.net_state(False) == {'ok': False, 'proxy': True, 'down': True}, 'D1 server down: net_state(False) adds down: True',
              app.net_state(False))

        app.G = StandIn(False, False)
        f = app.garlic_fail()
        check(f.code == 'garlic_unreachable' and f.detail == '', 'D2 no answer: garlic_unreachable, as before', (f.code, f.detail))
        check(app.net_state(False) == {'ok': False, 'proxy': False}, 'D2 no answer: net_state(False) exactly as before', app.net_state(False))

        app.G = StandIn(True, True)
        check(app.net_state(True) == {'ok': True, 'proxy': False}, 'D3 GarlicSaves answers: net_state(True) exactly as before, no down key',
              app.net_state(True))

        got = []
        for g in (StandIn(False, has_down=False), StandIn(False, down=1), StandIn(False, down='yes')):
            app.G = g
            got.append((app.garlic_fail().code, app.net_state(False)))
        check(all(c == 'garlic_unreachable' and n == {'ok': False, 'proxy': False} for c, n in got),
              'D4 a stand-in without server_down, or a truthy value that is not True: never garlic_down', got)

        app.STATE['console'] = None          # the health check then asks no PS5 (its PS5 line says none is selected)
        lines = {}
        for name, g in (('down', StandIn(False, True)), ('none', StandIn(False, False)), ('ok', StandIn(True, True))):
            app.G = g
            lines[name] = next(x for x in app.diagnose() if x['id'] == 'internet')
        d, n, y = lines['down'], lines['none'], lines['ok']
        check(d['status'] == 'fail' and d['title'] == 'Internet and GarlicSaves' and d['detail'].startswith('GarlicSaves is down right now')
              and d['fix'].startswith('Not your PC or Astra XO'), 'D5 health check, server down: its GarlicSaves line says so', d)
        check(n == {'id': 'internet', 'title': 'Internet and GarlicSaves', 'status': 'fail', 'detail': 'garlicsaves.com did not answer',
                    'fix': 'Check this PC’s internet, VPN or proxy, then run the check again.'}, 'D5 health check, no answer: as before', n)
        check(y == {'id': 'internet', 'title': 'Internet and GarlicSaves', 'status': 'ok', 'detail': 'garlicsaves.com answers', 'fix': ''},
              'D5 health check, GarlicSaves answers: as before', y)

        app.STATE['console'] = {'hostId': 'made-up', 'host': '127.0.0.1', 'name': 'test', 'firmware': 0}
        app.STATE['paired'] = True
        jobs = {}
        for name, g in (('down', StandIn(False, True)), ('none', StandIn(False, False))):
            for job in (app.job_download, app.job_refresh_users):
                app.G = g
                jobs[(name, job.__name__)] = (code_of(job)[0], g.calls)
        check(jobs == {('down', 'job_download'): ('garlic_down', 1), ('down', 'job_refresh_users'): ('garlic_down', 2),
                       ('none', 'job_download'): ('garlic_unreachable', 1), ('none', 'job_refresh_users'): ('garlic_unreachable', 2)},
              'D6 Download and the user-list refresh stop at their GarlicSaves check: garlic_down / garlic_unreachable', jobs)

        said = []

        def answer(code):
            def run(cmd, **kw):
                said.append([str(a) for a in cmd])
                return subprocess.CompletedProcess(cmd, 0, code, b'')
            return run
        app.G = StandIn(True)
        saved, app._save_key = app._save_key, lambda *a, **k: said.append('SAVED')
        try:
            app.subprocess.run = answer(b'502')
            c502 = code_of(lambda: app.garlic_set_key('A' * 32))
            app.subprocess.run = answer(b'000')
            c000 = code_of(lambda: app.garlic_set_key('A' * 32))
        finally:
            app._save_key = saved
            app.subprocess.run = real_run
        check(c502 == ('garlic_down', app.GARLIC_DOWN_MSG) and c000[0] == 'garlic_unreachable' and 'SAVED' not in said
              and len(said) == 2 and all(c[0] == 'curl' for c in said),
              'D7 a pasted key that gets HTTP 502: garlic_down, nothing saved; no answer: garlic_unreachable as before', (c502, c000, len(said)))

        rows = []
        for name, g, detail in (('down', StandIn(False, True), app.KEY_NONE_MSG), ('none', StandIn(False, False), app.KEY_NONE_MSG),
                                ('up', StandIn(True, True), app.KEY_NONE_MSG), ('check', StandIn(False, True), '')):
            app.G = g
            rows.append((name, app._job_error('garlic_unreachable', detail, app.Fail('garlic_unreachable', detail)), g.calls))
        check(rows == [('down', {'code': 'garlic_down', 'detail': ''}, 1),
                       ('none', {'code': 'garlic_unreachable', 'detail': app.KEY_NONE_MSG}, 1),
                       ('up', {'code': 'garlic_unreachable', 'detail': app.KEY_NONE_MSG}, 1),
                       ('check', {'code': 'garlic_unreachable', 'detail': ''}, 0)],
              'D8 no key came: garlic_down when GarlicSaves\' own server fails now, else as before; the Download check\'s own error not asked again',
              rows)
    finally:
        app.G, app.STATE['console'], app.STATE['paired'] = real_g, real_console, real_paired
        app.subprocess.run = real_run
    print('%d passed, %d failed' % (ok, bad), flush=True)
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
