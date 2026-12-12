"""0.9.5 (2026-12-12): the network check asks GarlicSaves' public statistics, not its front page.

Since 2026-12-12 garlicsaves.com answers its front page "/" with Cloudflare's browser check (403, text/html "Just a
moment...", cf-mitigated: challenge) to every program, while its API (/api/v1/...) answers as before. The editor's
network check, garlic.py Garlic.reachable, asked "/" and wanted 200: every user's page said "Cannot reach the decryption
service" and downloads stopped with garlic_unreachable. It now asks /api/v1/stats (JSON, no key; GarlicTransfer 0.4.26
reads it for its status) and asks the front page only when the statistics give another HTTP answer.

A made-up GarlicSaves on 127.0.0.1 (a port the system picks), real curl, no internet, no key:
  R1 front page behind the browser check, statistics open (tonight's garlicsaves.com): reachable, one request, to
     /api/v1/stats, with no key
  R2 control: garlic.py of 0.9.4 (backups\\before-0.9.5) says "not reachable" for that same server
  R3 the statistics moved (404), front page 200: reachable (the front page is asked second, as before)
  R4 both behind the browser check: not reachable
  R5 the statistics fail (500), front page behind the check: not reachable
  R6 nothing listens on the port: not reachable after one try, at once (an offline PC waits no longer than before)
  R7 a proxy setting goes into every request (-x)
"""
import importlib.util, json, socket, subprocess, sys, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import garlic

ROOT = Path(__file__).resolve().parent.parent
OLD = ROOT / 'backups' / 'before-0.9.5' / 'engine' / 'garlic.py'
ok = bad = 0


def check(c, m, why=None):
    global ok, bad
    ok += bool(c); bad += not c
    print(('PASS ' if c else 'FAIL ') + m + ('' if c or why is None else '  -> %r' % (why,)), flush=True)


CHALLENGE = (403, 'text/html; charset=UTF-8', b'<!DOCTYPE html><html lang="en-US"><head><title>Just a moment...</title>'
             b'</head><body></body></html>', {'cf-mitigated': 'challenge'})
STATS = (200, 'application/json', json.dumps({'queued': 3, 'workers_online': 20, 'health': 'online'}).encode(), {})


class Fake:
    """GarlicSaves as tonight: `pages` maps a path to (code, content type, body, extra headers); anything else 404."""

    def __init__(self, pages):
        self.pages, self.reqs = pages, []
        fake = self

        class H(BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def do_GET(self):
                fake.reqs.append({'path': self.path, 'key': self.headers.get('X-Worker-Key')})
                code, kind, body, extra = fake.pages.get(self.path, (404, 'application/json', b'{"error":"Not found"}', {}))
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


def ask(mod, pages, proxy=''):
    """mod.Garlic(...).reachable() against a Fake with `pages`: (answer, the paths asked, the keys sent, seconds)."""
    fake = Fake(pages)
    try:
        g = mod.Garlic(server=fake.url, key='', proxy=proxy)
        t = time.monotonic()
        out = g.reachable()
        return out, [q['path'] for q in fake.reqs], [q['key'] for q in fake.reqs], time.monotonic() - t
    finally:
        fake.close()


def main():
    # R1 tonight's garlicsaves.com
    out, paths, keys, _ = ask(garlic, {'/': CHALLENGE, '/api/v1/stats': STATS})
    check(out is True and paths == ['/api/v1/stats'] and keys == [None],
          'R1 front page behind the browser check, statistics open: reachable, one request to /api/v1/stats, no key',
          (out, paths, keys))

    # R2 control: the 0.9.4 check on the same server
    if OLD.is_file():
        spec = importlib.util.spec_from_file_location('garlic_before_095', OLD)
        old = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(old)
        out, paths, _, _ = ask(old, {'/': CHALLENGE, '/api/v1/stats': STATS})
        check(out is False and paths == ['/'],
              'R2 control: garlic.py of 0.9.4 said "not reachable" for that server (it asked only the front page)', (out, paths))
    else:
        print('SKIP R2 control: no %s' % OLD, flush=True)

    # R3 the statistics moved, front page open again
    out, paths, _, _ = ask(garlic, {'/': (200, 'text/html', b'<html></html>', {})})
    check(out is True and paths == ['/api/v1/stats', '/'],
          'R3 statistics moved (404), front page 200: reachable, the front page asked second', (out, paths))

    # R4 both behind the browser check
    out, paths, _, _ = ask(garlic, {'/': CHALLENGE, '/api/v1/stats': CHALLENGE})
    check(out is False and paths == ['/api/v1/stats', '/'], 'R4 both behind the browser check: not reachable', (out, paths))

    # R5 the statistics fail
    out, paths, _, _ = ask(garlic, {'/': CHALLENGE, '/api/v1/stats': (500, 'application/json', b'{}', {})})
    check(out is False and paths == ['/api/v1/stats', '/'], 'R5 statistics 500, front page behind the check: not reachable',
          (out, paths))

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
        g = garlic.Garlic(server='http://127.0.0.1:%d' % port, key='', proxy='')
        t = time.monotonic()
        out = g.reachable()
        dt = time.monotonic() - t
    finally:
        subprocess.run = real
    check(out is False and len(runs) == 1 and dt < 8,
          'R6 nothing listens: not reachable after one try (%d curl, %.1f s)' % (len(runs), dt), (out, runs))

    # R7 the proxy goes into every request
    runs.clear()
    subprocess.run = spy
    try:
        out, paths, _, _ = ask(garlic, {'/': CHALLENGE}, proxy='http://127.0.0.1:9')   # port 9: nothing there, curl fails
    finally:
        subprocess.run = real
    check(runs and all('-x' in c and c[c.index('-x') + 1] == 'http://127.0.0.1:9' for c in runs) and out is False,
          'R7 a proxy setting goes into every request (%d curl)' % len(runs), runs)

    print('%d passed, %d failed' % (ok, bad), flush=True)
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
