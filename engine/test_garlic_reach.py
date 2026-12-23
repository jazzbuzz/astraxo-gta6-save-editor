# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
"""The network check asks GarlicSaves' API, not its front page (0.9.5, 2026-12-12; sturdier in 0.9.6).

Since 2026-12-12 garlicsaves.com answers its front page "/" with Cloudflare's browser check (403, text/html "Just a
moment...", cf-mitigated: challenge) to every program, while its API (/api/v1/...) answers as before. The editor's network
check, garlic.py Garlic.reachable, asked "/" and wanted 200: every user's page said "Cannot reach the decryption service"
and downloads stopped with garlic_unreachable. 0.9.5 asks /api/v1/stats (JSON, no key; GarlicTransfer 0.4.26 reads it for
its status). 0.9.6 (the review of 0.9.5): a 429 from the statistics counts as an answer, and when the statistics give
another HTTP answer the second question goes to the jobs API (a made-up job, no key: GarlicSaves answers JSON 401), never to
the front page, which could not say yes any more.

A made-up GarlicSaves on 127.0.0.1 (a port the system picks), real curl, no internet. The Garlic under test has a made-up
key, so "no key in the request" means something:
  R1  tonight's garlicsaves.com (front page behind the check, statistics 200): reachable, one request, to /api/v1/stats,
      no key
  R2  control: garlic.py of 0.9.4 (backups\\before-0.9.5) says "not reachable" for that same server
  R3  statistics moved (404 HTML), jobs API answers JSON 401: reachable, the jobs API asked second, no key in either
  R4  both behind the browser check: not reachable
  R5  statistics 500, jobs API 502 (Cloudflare's HTML): not reachable
  R6  nothing listens on the port: not reachable after one try, at once (an offline PC waits no longer than before)
  R7  a proxy setting goes into both requests (-x)
  R8  statistics 429 (asked too often): reachable, one request
  R9  statistics and jobs API both gone (HTML 404): not reachable
  R10 statistics redirect (301; curl does not follow): the jobs API decides (JSON 401: reachable)
  R11 statistics 503, jobs API JSON 404 "Job not found": reachable
  R12 the front page is never asked (R1, R3-R5, R8-R11, R13-R18)
1.0.1 (2026-12-12, GarlicSaves' own server was down for a few minutes: Cloudflare answered both questions "502 Bad Gateway"
and the page said "Check your network or proxy"): server_down says the check said no because GarlicSaves' side fails.
  R13 Cloudflare 502 to both questions (text/plain "error code: 502"): not reachable, server_down
  R14 statistics 500, jobs API 503: server_down
  R15 both behind the browser check (403): not reachable, not server_down (it may be this PC's VPN)
  R16 statistics 502, jobs API gone (HTML 404): not server_down (only one question failed on the server)
  R17 statistics 503, jobs API JSON 401: reachable, not server_down
  R18 the same Garlic, down and then back: server_down True, then False
  R19 nothing listens (R6, offline): not server_down (the page keeps "check your network")
  R20 the same Garlic, down and then offline, or down and then behind the browser check: server_down False again
1.2.1 (2026-12-14, a user on v1.6.86: "Cannot reach the decryption service" and no login): a curl of Cygwin or MSYS2 earlier in
PATH takes the { } out of its arguments, so '%{http_code}' came back as '%http_code'.
  R21 Windows: with such a curl first in PATH the editor takes Windows' own; control: the one from PATH says not reachable
  R22 no curl in System32: the one in PATH, else plain 'curl'
"""
import importlib.util, json, os, shutil, socket, subprocess, sys, tempfile, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
sys.dont_write_bytecode = True          # the R2 control loads a backup: no .pyc into backups\
os.environ.update(NO_PROXY='*', no_proxy='*')    # a proxy set for this PC must not catch the requests to 127.0.0.1
import garlic

ROOT = Path(__file__).resolve().parent.parent
OLD = ROOT / 'backups' / 'before-0.9.5' / 'engine' / 'garlic.py'
STATS, JOBS = '/api/v1/stats', '/api/v1/jobs/00000000-0000-0000-0000-000000000000'
KEY = 'made-up-key-not-real'
ok = bad = 0


def check(c, m, why=None):
    global ok, bad
    ok += bool(c); bad += not c
    print(('PASS ' if c else 'FAIL ') + m + ('' if c or why is None else '  -> %r' % (why,)), flush=True)


def page(code, kind, body, **extra):
    return code, kind, body if isinstance(body, bytes) else json.dumps(body).encode(), extra


CHALLENGE = page(403, 'text/html; charset=UTF-8', b'<!DOCTYPE html><html lang="en-US"><head><title>Just a moment...</title>'
                 b'</head><body></body></html>', **{'cf-mitigated': 'challenge'})
STATS_OK = page(200, 'application/json', {'queued': 3, 'workers_online': 20, 'health': 'online'})
NO_KEY = page(401, 'application/json', {'error': 'Missing X-Worker-Key header'})
GONE = page(404, 'text/html; charset=utf-8', b'<!doctype html><title>404 Not Found</title><h1>Not Found</h1>')
GONE_JSON = page(404, 'application/json', {'error': 'Job not found'})


class Fake:
    """GarlicSaves as tonight: `pages` maps a path to (code, content type, body, extra headers); anything else: GONE."""

    def __init__(self, pages):
        self.pages, self.reqs = pages, []
        fake = self

        class H(BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def do_GET(self):
                fake.reqs.append({'path': self.path, 'key': self.headers.get('X-Worker-Key')})
                code, kind, body, extra = fake.pages.get(self.path, GONE)
                self.send_response(code)
                self.send_header('Content-Type', kind)
                self.send_header('Content-Length', str(len(body)))
                for k, v in extra.items():
                    self.send_header(k, v)
                self.end_headers()
                self.wfile.write(body)
        self.srv = ThreadingHTTPServer(('127.0.0.1', 0), H)
        self.srv.daemon_threads = True
        self.url = 'http://127.0.0.1:%d' % self.srv.server_address[1]
        threading.Thread(target=self.srv.serve_forever, kwargs={'poll_interval': 0.05}, daemon=True).start()

    def close(self):
        self.srv.shutdown()
        self.srv.server_close()


ASKED = []      # the paths of R1, R3-R5, R8-R11 (R12: never the front page)


def ask(mod, pages, proxy=''):
    """mod.Garlic(...).reachable() against a Fake with `pages`: (answer, the paths asked, the keys sent)."""
    fake = Fake(pages)
    try:
        g = mod.Garlic(server=fake.url, key=KEY, proxy=proxy)
        out = g.reachable()
        paths = [q['path'] for q in fake.reqs]
        if mod is garlic:
            ASKED.extend(paths)
        return out, paths, [q['key'] for q in fake.reqs]
    finally:
        fake.close()


def down(pages):
    """1.0.1: (reachable(), server_down) of a Garlic against a Fake with `pages`."""
    fake = Fake(pages)
    try:
        g = garlic.Garlic(server=fake.url, key=KEY, proxy='')
        out = g.reachable()
        ASKED.extend(q['path'] for q in fake.reqs)
        return out, g.server_down
    finally:
        fake.close()


def main():
    # R1 tonight's garlicsaves.com
    out, paths, keys = ask(garlic, {'/': CHALLENGE, STATS: STATS_OK, JOBS: NO_KEY})
    check(out is True and paths == [STATS] and keys == [None],
          'R1 front page behind the browser check, statistics open: reachable, one request to /api/v1/stats, no key',
          (out, paths, keys))

    # R2 control: the 0.9.4 check on the same server
    if OLD.is_file():
        spec = importlib.util.spec_from_file_location('garlic_before_095', OLD)
        old = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(old)
        out, paths, _ = ask(old, {'/': CHALLENGE, STATS: STATS_OK, JOBS: NO_KEY})
        check(out is False and paths == ['/'],
              'R2 control: garlic.py of 0.9.4 said "not reachable" for that server (it asked only the front page)', (out, paths))
    else:
        print('SKIP R2 control: no %s' % OLD, flush=True)

    out, paths, keys = ask(garlic, {'/': CHALLENGE, JOBS: NO_KEY})
    check(out is True and paths == [STATS, JOBS] and keys == [None, None],
          'R3 statistics moved (404 HTML), jobs API JSON 401: reachable, the jobs API asked second, no key in either', (out, paths, keys))

    out, paths, _ = ask(garlic, {'/': CHALLENGE, STATS: CHALLENGE, JOBS: CHALLENGE})
    check(out is False and paths == [STATS, JOBS], 'R4 both behind the browser check: not reachable', (out, paths))

    out, paths, _ = ask(garlic, {'/': CHALLENGE, STATS: page(500, 'application/json', {}),
                                 JOBS: page(502, 'text/html', b'<html>Bad gateway</html>')})
    check(out is False and paths == [STATS, JOBS], 'R5 statistics 500, jobs API 502: not reachable', (out, paths))

    # R6 nothing listens: one try, at once
    s = socket.socket()
    s.bind(('127.0.0.1', 0))
    port = s.getsockname()[1]
    s.close()
    runs, real = [], subprocess.run

    def spy(cmd, **kw):
        runs.append([str(a) for a in cmd])
        return real(cmd, **kw)
    subprocess.run = spy
    try:
        g = garlic.Garlic(server='http://127.0.0.1:%d' % port, key=KEY, proxy='')
        t = time.monotonic()
        out = g.reachable()
        dt = time.monotonic() - t
    finally:
        subprocess.run = real
    check(out is False and len(runs) == 1 and dt < 8,
          'R6 nothing listens: not reachable after one try (%d curl, %.1f s)' % (len(runs), dt), (out, runs))
    check(g.server_down is False, 'R19 nothing listens (offline): not server_down (the page keeps "check your network")', g.server_down)

    # R7 the proxy goes into both requests (curl answered by a stand-in: the statistics 404, the jobs API JSON 401)
    runs.clear()
    said = iter([b'404', b'401 application/json'])

    def stand_in(cmd, **kw):
        runs.append([str(a) for a in cmd])
        return subprocess.CompletedProcess(cmd, 0, next(said, b'000'), b'')
    subprocess.run = stand_in
    try:
        out = garlic.Garlic(server='http://127.0.0.1:9', key=KEY, proxy='http://127.0.0.1:9').reachable()
    finally:
        subprocess.run = real
    check(out is True and len(runs) == 2 and all('-x' in c and c[c.index('-x') + 1] == 'http://127.0.0.1:9' for c in runs)
          and not any('X-Worker-Key' in a for c in runs for a in c),
          'R7 a proxy setting goes into both requests (%d curl), and no key header' % len(runs), runs)

    out, paths, _ = ask(garlic, {'/': CHALLENGE, STATS: page(429, 'application/json', {'error': 'rate limit'}), JOBS: NO_KEY})
    check(out is True and paths == [STATS], 'R8 statistics 429 (asked too often): reachable, one request', (out, paths))

    out, paths, _ = ask(garlic, {'/': CHALLENGE})
    check(out is False and paths == [STATS, JOBS], 'R9 statistics and jobs API both gone (HTML 404): not reachable', (out, paths))

    out, paths, _ = ask(garlic, {'/': CHALLENGE, STATS: page(301, 'text/html', b'', Location='/api/v2/stats'), JOBS: NO_KEY})
    check(out is True and paths == [STATS, JOBS], 'R10 statistics redirect (301), jobs API JSON 401: reachable', (out, paths))

    out, paths, _ = ask(garlic, {'/': CHALLENGE, STATS: page(503, 'application/json', {}), JOBS: GONE_JSON})
    check(out is True and paths == [STATS, JOBS], 'R11 statistics 503, jobs API JSON 404 "Job not found": reachable', (out, paths))

    # 1.0.1: GarlicSaves' own server down (2026-12-12, a few minutes: Cloudflare's 502 to every question)
    cf502 = page(502, 'text/plain; charset=UTF-8', b'error code: 502', **{'CF-RAY': '0000000000000000-XXX'})
    got = down({'/': CHALLENGE, STATS: cf502, JOBS: cf502})
    check(got == (False, True), 'R13 Cloudflare 502 to both questions: not reachable, server_down', got)
    got = down({'/': CHALLENGE, STATS: page(500, 'application/json', {}), JOBS: page(503, 'text/html', b'<html>busy</html>')})
    check(got == (False, True), 'R14 statistics 500, jobs API 503: not reachable, server_down', got)
    got = down({'/': CHALLENGE, STATS: CHALLENGE, JOBS: CHALLENGE})
    check(got == (False, False), 'R15 both behind the browser check (403): not reachable, not server_down', got)
    got = down({'/': CHALLENGE, STATS: cf502})
    check(got == (False, False), 'R16 statistics 502, jobs API gone (HTML 404): not reachable, not server_down', got)
    got = down({'/': CHALLENGE, STATS: page(503, 'application/json', {}), JOBS: NO_KEY})
    check(got == (True, False), 'R17 statistics 503, jobs API JSON 401: reachable, not server_down', got)
    fake = Fake({'/': CHALLENGE, STATS: cf502, JOBS: cf502})
    try:
        g = garlic.Garlic(server=fake.url, key=KEY, proxy='')
        first = (g.reachable(), g.server_down)
        fake.pages = {'/': CHALLENGE, STATS: STATS_OK, JOBS: NO_KEY}
        second = (g.reachable(), g.server_down)
        ASKED.extend(q['path'] for q in fake.reqs)
    finally:
        fake.close()
    check(first == (False, True) and second == (True, False), 'R18 the same Garlic, down and then back: server_down True, then False',
          (first, second))
    fake = Fake({'/': CHALLENGE, STATS: cf502, JOBS: cf502})
    try:
        g = garlic.Garlic(server=fake.url, key=KEY, proxy='')
        seen = [(g.reachable(), g.server_down)]
        fake.pages = {'/': CHALLENGE, STATS: CHALLENGE, JOBS: CHALLENGE}
        seen.append((g.reachable(), g.server_down))
        fake.pages = {'/': CHALLENGE, STATS: cf502, JOBS: cf502}
        seen.append((g.reachable(), g.server_down))
        ASKED.extend(q['path'] for q in fake.reqs)
    finally:
        fake.close()
    g.server = 'http://127.0.0.1:%d' % port          # R6's port: nothing listens there
    seen.append((g.reachable(), g.server_down))
    check(seen == [(False, True), (False, False), (False, True), (False, False)],
          'R20 the same Garlic: down, then the browser check (not down), down again, then offline (not down)', seen)

    if os.name == 'nt':
        with tempfile.TemporaryDirectory() as d:
            Path(d, 'strip.py').write_text("import subprocess, sys\nsys.exit(subprocess.run([%r] + [a.replace('{', '').replace('}', '') for a in sys.argv[1:]]).returncode)\n"
                                           % os.path.join(os.environ['SystemRoot'], 'System32', 'curl.exe'))
            Path(d, 'curl.cmd').write_text('@"%s" -I "%s" %%*\n' % (sys.executable, Path(d, 'strip.py')))
            path, root = os.environ['PATH'], os.environ['SystemRoot']
            fake = Fake({'/': CHALLENGE, STATS: STATS_OK, JOBS: NO_KEY})
            try:
                os.environ['PATH'] = d + os.pathsep + path
                first = shutil.which('curl')
                g = garlic.Garlic(server=fake.url, key=KEY, proxy='')
                new, g.curl = (g.reachable(), g.curl), first
                old = g.reachable()
                ASKED.extend(q['path'] for q in fake.reqs)
                os.environ['SystemRoot'] = d
                none = garlic.find_curl()
                os.environ['PATH'] = ''
                bare = garlic.find_curl()
            finally:
                os.environ['PATH'], os.environ['SystemRoot'] = path, root
                fake.close()
        check(first.lower().startswith(d.lower()) and new[0] is True and new[1].lower().endswith('system32\\curl.exe') and old is False,
              "R21 a curl that eats { } is first in PATH: Windows' own is used, reachable (control: the other one, not reachable)", (first, new, old))
        check(none == first and bare == 'curl', "R22 no curl in System32: the one in PATH, else 'curl'", (none, bare))

    check(ASKED and '/' not in ASKED, 'R12 the front page was never asked (%d requests)' % len(ASKED), ASKED)

    print('%d passed, %d failed' % (ok, bad), flush=True)
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
