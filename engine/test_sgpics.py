# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
"""Pictures of clothes from savegarage.dev (engine/sgpics.py): the switch per build, the guard, the checks, the cache. A
loopback server plays the site: the real one is never contacted. Run: python engine/test_sgpics.py"""
import hashlib
import http.server
import json
import os
import re
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import build_kind  # noqa: E402
import neon_outfits as N  # noqa: E402
import sgpics as S  # noqa: E402

OK = BAD = 0


def check(v, what):
    global OK, BAD
    OK, BAD = OK + bool(v), BAD + (not v)
    if not v:
        print('FAIL', what)


def webp(n=400):
    body = b'WEBPVP8 ' + b'\0' * (n - 16)
    return b'RIFF' + len(body).to_bytes(4, 'little') + body


SEEN, NOW, PEAK, LOCK, PLAN = [], [0], [0], threading.Lock(), {}


class Site(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_GET(self):
        with LOCK:
            SEEN.append((self.path, dict(self.headers)))
            NOW[0] += 1
            PEAK[0] = max(PEAK[0], NOW[0])
        try:
            item = self.path.rsplit('/', 1)[1][:8]
            how = PLAN.get(item, 'ok')
            if how == 'slow':
                time.sleep(.15)
            if how in ('drip', 'driphead'):                    # one byte at a time: every read is quick, the whole never ends
                try:
                    if how == 'driphead':
                        self.wfile.write(b'HTTP/1.0 200 OK\r\nContent-Type: image/webp\r\nX-Slow: ')
                    else:
                        self.send_response(200); self.send_header('Content-Type', 'image/webp'); self.send_header('Content-Length', '4000'); self.end_headers()
                    for _ in range(80):
                        self.wfile.write(b'R'); self.wfile.flush(); time.sleep(.05)
                except OSError:
                    pass
                return
            if how == 'redirect':
                self.send_response(302); self.send_header('Location', 'http://127.0.0.1:%d/elsewhere.webp' % PORT); self.end_headers(); return
            if how == 'missing':
                self.send_response(404); self.end_headers(); return
            if how == 'error':
                self.send_response(500); self.end_headers(); return
            b = {'html': b'<html>no picture</html>', 'big': webp(S.FILE_MAX + 100), 'cut': webp()[:-9]}.get(how, webp())
            self.send_response(200)
            self.send_header('Content-Type', 'text/html' if how == 'type' else 'image/webp')
            if how != 'big':
                self.send_header('Content-Length', str(len(b)))
            self.end_headers()
            try:
                self.wfile.write(b)
            except OSError:
                pass
        finally:
            with LOCK:
                NOW[0] -= 1


srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Site)
PORT = srv.server_address[1]
threading.Thread(target=srv.serve_forever, daemon=True).start()
REAL, ASKED = S.OPEN, []


def to_loopback(url, headers, timeout):
    """The one way out goes to the stand-in; the address the module wanted is kept for the checks."""
    ASKED.append(url)
    r = REAL(url.replace('https://savegarage.dev/', 'http://127.0.0.1:%d/' % PORT), headers, timeout)
    r.geturl = lambda: url
    return r


S.OPEN = to_loopback
tmp = tempfile.TemporaryDirectory()
CACHE = Path(tmp.name) / 'sgpics'
items = ['%08x' % g['item'] for g in N.garment_catalog(0)]
only_jason = next(h for h in ('%08x' % g['item'] for g in N.garment_catalog(1)) if h not in S.allowed('lucia'))
owner0 = build_kind.OWNER_BUILD


def ask(h, who='lucia', headers=None):
    return S.answer('/pic/sg/%s/%s.webp' % (who, h), headers or {}, CACHE)


# ---- the switch: one table, on for the owner build only
check(S.SWITCH == {'owner': True, 'user': False, 'free': False}, 'the switch: on for the owner build, off for the users\' and the free one')
src = ''.join(p.read_text('utf-8') for p in [HERE / 'app.py', HERE / 'sgpics.py'])
check(len(re.findall(r'^SWITCH = ', src, re.M)) == 1, 'the switch is in one place')
build_kind.OWNER_BUILD = False
check(S.kind() == 'user' and not S.on(), 'a users\' build: off')
check(ask(items[0])[0] == 404 and not ASKED and not CACHE.exists(), 'off: the route says 404, nothing is asked, nothing is kept')
build_kind.FREE_BUILD = True
check(S.kind() == 'free' and not S.on(), 'the free build: off')
del build_kind.FREE_BUILD
build_kind.OWNER_BUILD = True
check(S.kind() == 'owner' and S.on(), 'the owner build: on')

# ---- on: one exact address, nothing personal, checked, kept
code, b, ctype = ask(items[0])
check(code == 200 and b == webp() and ctype == 'image/webp', 'on: the picture comes back')
check(ASKED == ['https://savegarage.dev/assets3d/thumbs/lucia/%s.webp' % items[0]], 'exactly the one https address was asked')
h = {k.lower(): v for k, v in SEEN[-1][1].items()}
check(h.get('user-agent') == 'clothes-pictures/1.0' and not {'cookie', 'referer', 'origin', 'authorization', 'x-astra-token'} & set(h), 'a generic client name; no cookie, referrer or key')
check((CACHE / 'lucia' / (items[0] + '.webp')).read_bytes() == webp(), 'kept in the cache folder')
ask(items[0])
check(len(ASKED) == 1, 'the second time it comes from the cache')
(CACHE / 'lucia' / (items[0] + '.webp')).write_bytes(b'broken')
check(ask(items[0])[0] == 200 and len(ASKED) == 2, 'a damaged cache file is fetched again')

# ---- only our own lists, only our own page, only that shape of address
n = len(ASKED)
check(ask('00000001')[0] == 404 and ask(only_jason)[0] == 404 and ask(only_jason, 'jason')[0] == 200 and len(ASKED) == n + 1, 'a hash outside this character\'s lists is never asked')
for p in ('/pic/sg/lucia/../%s.webp' % items[1], '/pic/sg/trevor/%s.webp' % items[1], '/pic/sg/lucia/%s.webp' % items[1][:7], '/pic/sg/lucia/%s.png' % items[1],
          '/pic/sg/lucia/%s.webp' % items[1].upper().replace('0', 'G'), '/pic/sg/lucia/%s.webp\n' % items[1], '/pic/sg/'):
    check(S.answer(p, {}, CACHE)[0] == 404, 'refused: %r' % p)
check(ask(items[1], headers={'Sec-Fetch-Site': 'cross-site'})[0] == 403, 'a page of another site is refused')
check(len(ASKED) == n + 1, 'none of those asked the site')

# ---- bad answers: no redirect, no other type, no big or cut file; nothing kept; the page gets 404 and shows its own
for k, how in enumerate(('redirect', 'missing', 'html', 'type', 'big', 'cut', 'error')):
    S.forget()
    PLAN[items[10 + k]] = how
    code, b, _ = ask(items[10 + k])
    check(code == 404 and b.startswith(b'{"error": "sgpics_') and not (CACHE / 'lucia' / (items[10 + k] + '.webp')).exists(), '%s: refused, not kept (%s)' % (how, b))
check(not any(p == '/elsewhere.webp' for p, _ in SEEN), 'the redirect was not followed')
S.forget(); n = len(ASKED)
ask(items[11]); ask(items[11])
check(len(ASKED) == n + 1, 'a picture the site does not have is asked once')

# ---- at most 4 at a time; no internet: after 3 failures it waits a minute
S.forget(); PEAK[0] = 0
many = items[40:64]
PLAN.update({h: 'slow' for h in many})
got = []
ts = [threading.Thread(target=lambda h=h: got.append(ask(h)[0])) for h in many]
[t.start() for t in ts]; [t.join() for t in ts]
check(got == [200] * len(many) and 1 < PEAK[0] <= 4, 'never more than 4 at a time (%d)' % PEAK[0])

# ---- the time limit holds while the site drips (in the picture and in its headers); a full house says 'busy' soon
check(S.DEADLINE == 10 and S.WAIT <= 3, 'limits: 10 s for a whole picture, at most 3 s for a turn')
was = S.DEADLINE, S.WAIT
S.DEADLINE, S.WAIT = 1, .3
for k, how in enumerate(('drip', 'driphead')):
    S.forget(); PLAN[items[100 + k]] = how
    t0 = time.monotonic(); code, b, _ = ask(items[100 + k]); took = time.monotonic() - t0
    check(code == 404 and b'sgpics_offline' in b and .9 < took < 1.8, '%s: given up at the limit (%.2f s of 1 s), %s' % (how, took, b))
    check(not (CACHE / 'lucia' / (items[100 + k] + '.webp')).exists(), '%s: nothing kept' % how)
for _ in range(100):                                           # the dripping threads end, their places come free
    if S._GATE._value == S.PARALLEL:
        break
    time.sleep(.1)
check(S._GATE._value == S.PARALLEL, 'every place is free again after the slow ones')
S.forget()
PLAN.update({h: 'drip' for h in items[110:114]})
ts = [threading.Thread(target=ask, args=(h,)) for h in items[110:114]]
[t.start() for t in ts]; time.sleep(.2)
t0 = time.monotonic(); code, b, _ = ask(items[120]); took = time.monotonic() - t0
check(code == 503 and b'sgpics_busy' in b and took < .8, 'four slow ones: the fifth is told "busy" soon (%.2f s), %s' % (took, b))
[t.join() for t in ts]
for _ in range(100):
    if S._GATE._value == S.PARALLEL:
        break
    time.sleep(.1)
S.DEADLINE, S.WAIT = was
S.forget()
check(ask(items[120])[0] == 200, 'and gets its picture when asked again')


def offline(url, headers, timeout):
    ASKED.append(url)
    raise OSError('no internet')


S.OPEN = offline; S.forget(); n = len(ASKED)
codes = [ask(h)[0] for h in items[70:80]]
check(len(ASKED) == n + 3 and codes[:3] == [404] * 3 and set(codes[3:]) == {503}, 'no internet: 3 tries, then a minute of quiet')
check(ask(many[0])[0] == 200, 'offline: the kept ones still show')
S.OPEN = to_loopback; S.forget()

# ---- through the app's own page server, both states
import app  # noqa: E402
app.DATA = Path(tmp.name) / 'data'
app.AXO_TOKEN, app.ASTRAXO_ONLY = '', False
web = http.server.ThreadingHTTPServer(('127.0.0.1', 0), app.H)
threading.Thread(target=web.serve_forever, daemon=True).start()


def get(path, headers=None):
    try:
        r = urllib.request.urlopen(urllib.request.Request('http://127.0.0.1:%d%s' % (web.server_address[1], path), headers=headers or {}), timeout=10)
        return r.status, r.read(), r.headers
    except urllib.error.HTTPError as e:
        return e.code, e.read(), e.headers


url = '/pic/sg/lucia/%s.webp' % items[90]
build_kind.OWNER_BUILD = False
check(get(url)[0] == 404 and app.public_state()['sgPics'] is False, 'page server, users\' build: 404, and the page is told no')
build_kind.OWNER_BUILD = True
code, b, hd = get(url)
check(code == 200 and b == webp() and hd['Content-Type'] == 'image/webp' and app.public_state()['sgPics'] is True, 'page server, owner build: the picture, and the page is told yes')
check((app.DATA / 'cache' / 'sgpics' / 'lucia' / (items[90] + '.webp')).is_file(), 'kept in the app\'s cache folder')
check(get(url, {'Origin': 'https://example.invalid'})[0] == 403 and get(url, {'Sec-Fetch-Site': 'cross-site'})[0] == 403, 'another site\'s page is refused')
for f in ('onest-text.woff2', 'archivo-display.woff2', 'archivo-display-italic.woff2'):
    code, b, hd = get('/fonts/' + f)
    check(code == 200 and hd['Content-Type'] == 'font/woff2' and b[:4] == b'wOF2', 'the page server sends %s as font/woff2' % f)
check(get('/fonts/fonts.css')[2]['Content-Type'].startswith('text/css'), 'and fonts.css as CSS')
build_kind.OWNER_BUILD = owner0

# ---- no picture of Save Garage is in the source: none with a hash as its name, none in a folder git tracks
try:
    files = subprocess.run(['git', 'ls-files', '-co', '--exclude-standard'], cwd=HERE.parent, capture_output=True, text=True, timeout=60).stdout.split('\n')
except OSError:
    files = []
files = files if len(files) > 50 else [str(p.relative_to(HERE.parent)) for p in HERE.parent.rglob('*.webp')]
# 1.1.0: the tattoo pictures are Game8's, named by the tattoo: only those tattoos.json lists, byte for byte (test_tattoo_pics has the rest)
tt = json.loads((HERE / 'rims' / 'tattoos.json').read_text('utf-8'))
ours = {'engine/rims/tattoos/%s.webp' % i for i, sha in tt['pics'].items()
        if hashlib.sha256((HERE / 'rims' / 'tattoos' / (i + '.webp')).read_bytes()).hexdigest() == sha} if tt['source']['page'].startswith('https://game8.co/') else set()
check(len(ours) == len(tt['pics']) > 500, 'the tattoo pictures are the ones of tattoos.json, from Game8')
# 1.2.2: the hair pictures are Game8's too, the same way: only those hair.json lists, byte for byte (test_hair_pics has the rest)
hp = json.loads((HERE / 'rims' / 'hair.json').read_text('utf-8'))
hair = {'engine/rims/hair/%s.webp' % i for i, sha in hp['pics'].items()
        if hashlib.sha256((HERE / 'rims' / 'hair' / (i + '.webp')).read_bytes()).hexdigest() == sha} if hp['source']['page'].startswith('https://game8.co/') else set()
check(len(hair) == len(hp['pics']) > 200, 'the hair pictures are the ones of hair.json, from Game8')
# 2.3.0: GTATor's photos of the shop clothes are named by the item code, the same way: only those gtator.json lists, byte for byte (test_allparts has the rest)
gp = json.loads((HERE / 'rims' / 'gtator.json').read_text('utf-8'))
gtator = {'engine/rims/gtator/%s.webp' % i for i, sha in gp['pics'].items()
          if hashlib.sha256((HERE / 'rims' / 'gtator' / (i + '.webp')).read_bytes()).hexdigest() == sha} if gp['source']['page'].startswith('https://gtator.com/') else set()
check(len(gtator) == len(gp['pics']) > 4000, 'the photos named by an item code are the ones of gtator.json, from GTATor')
# 2.4.0: the pictures of the game's own tattoos (XENO's, with his permission: NOTICE.md) are named by the tattoo's code: only those inkcards.json lists, byte for byte (test_inks has the rest)
ip = json.loads((HERE / 'rims' / 'inkcards.json').read_text('utf-8'))
inkcards = {'engine/rims/inkcards/%s.webp' % i for i, sha in ip['pics'].items() if hashlib.sha256((HERE / 'rims' / 'inkcards' / (i + '.webp')).read_bytes()).hexdigest() == sha}
check(len(inkcards) == len(ip['pics']) > 1000, 'the pictures named by a tattoo\'s code are the ones of inkcards.json')
# 2026-12-27: GTA 6 Fits' photos (with its permission: NOTICE.md) are named by the item code too: only those gtafits.json lists, byte for byte (test_allparts has the rest)
fp = json.loads((HERE / 'rims' / 'gtafits.json').read_text('utf-8'))
gtafits = {'engine/rims/gtafits/%s.webp' % i for i, sha in fp['pics'].items()
           if hashlib.sha256((HERE / 'rims' / 'gtafits' / (i + '.webp')).read_bytes()).hexdigest() == sha} if fp['source']['page'].startswith('https://gtafits.com/') else set()
check(len(gtafits) == len(fp['pics']) > 1000, 'the photos of GTA 6 Fits are the ones of gtafits.json')
files = [f for f in files if f.replace('\\', '/') not in ours | hair | gtator | inkcards | gtafits]
check(not [f for f in files if re.search(r'(^|[\\/])[0-9a-f]{8}\.webp$', f) or 'thumbs/lucia' in f or 'thumbs/jason' in f or 'sgpics/' in f], 'no picture file of his is in the source')
web.shutdown(); srv.shutdown(); tmp.cleanup()
print('%s: test_sgpics, %d checks, %d failed' % ('FAIL' if BAD else 'PASS', OK + BAD, BAD))
sys.exit(1 if BAD else 0)
