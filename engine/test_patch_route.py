# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
"""2.2.0 The way of a Prepare from the page into the engine: no part may be lost on it.

2026-12-23: gold teeth, nail polish, a piercing and make-up were picked in the Character Studio, the check before Prepare said yes, the page
said "done", and the made save had none of them: /api/patch did not hand 'cosmetics' on to job_patch, and nothing said so. So here every
field of app.PATCH_PARTS goes through the real HTTP handler on 127.0.0.1 (job_patch stubbed), alone and all together, and must arrive
under its name; the library editor refuses each one instead of dropping it; and what the page can send is read out of ui/app.js: every
field there is one the engine knows. A new part that is forgotten on the way fails here.
Needs no save and no PS5, contacts nothing but 127.0.0.1. Run: python -I -B -X utf8 engine/test_patch_route.py"""
import inspect
import json
import re
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.stdout.reconfigure(errors='replace')
import app  # noqa: E402

PASS, FAIL = [], []


def check(ok, what, detail=''):
    (PASS if ok else FAIL).append(what)
    print(('PASS ' if ok else 'FAIL ') + what + ('' if ok else ' -- ' + str(detail)[:600]), flush=True)
    return bool(ok)


TMP = Path(tempfile.mkdtemp(prefix='patch_route_'))
app.DATA = TMP / 'data'
app.DATA.mkdir()
calls, real, SLOT = [], app.job_patch, 'sdimg_SAVEDATASARC0001'
SIG = inspect.signature(real)
app.job_patch = lambda *a, **k: calls.append(SIG.bind(*a, **k).arguments)
app.STATE.update(console={'host': '127.0.0.1', 'name': 'PS5', 'hostId': 'TESTHOST', 'firmware': '0'}, session=str(TMP),
                 user={'id': 'ABCD1234', 'name': 'user'}, slots=[])
srv = ThreadingHTTPServer(('127.0.0.1', 0), app.H)
threading.Thread(target=srv.serve_forever, daemon=True).start()
OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def post(body):
    """(status, answer, what job_patch got or None): one /api/patch and its job to the end."""
    calls.clear()
    r = urllib.request.Request('http://127.0.0.1:%d/api/patch' % srv.server_address[1], data=json.dumps(body).encode(),
                               headers={'Content-Type': 'application/json'})
    try:
        with OPENER.open(r, timeout=60) as f:
            code, said = f.status, json.loads(f.read())
    except urllib.error.HTTPError as e:
        code, said = e.code, json.loads(e.read() or b'{}')
    for _ in range(400):
        if app.JOB['status'] != 'running':
            break
        time.sleep(0.02)
    return code, said, dict(calls[-1]) if calls else None


try:
    mark = {k: {'lucia': [k]} for k in app.PATCH_PARTS}      # another value for every field, so a mix-up shows as well
    check(set(app.PATCH_PARTS.values()) <= set(SIG.parameters), 'every part of PATCH_PARTS is a word job_patch knows',
          set(app.PATCH_PARTS.values()) - set(SIG.parameters))
    for key, name in app.PATCH_PARTS.items():
        code, said, got = post({'slot': SLOT, 'changes': [], key: mark[key]})
        others = {v: got.get(v) for v in app.PATCH_PARTS.values() if v != name and got.get(v)} if got else None
        check(code == 200 and got is not None and got.get(name) == mark[key] and not others, "/api/patch hands '%s' on" % key, (code, said, got))
    code, said, got = post(dict({'slot': SLOT, 'changes': [{'src': 'x'}]}, **mark))
    lost = [k for k, v in app.PATCH_PARTS.items() if not got or got.get(v) != mark[k]]
    check(code == 200 and not lost and got['changes'] == [{'src': 'x'}], 'all of them together: each arrives as it was sent', (code, said, lost))

    # the library editor: refused by the route or by job_patch itself, never taken without a word
    for key, name in app.PATCH_PARTS.items():
        code, said, got = post({'slot': app.LIBEDIT_FILE, 'changes': [], key: mark[key]})
        by_route = code != 200 and said.get('error') == 'bad_request' and got is None
        by_job = None
        if got and got.get(name) == mark[key]:
            try:
                real(app.LIBEDIT_FILE, [], **{name: mark[key]})
            except app.Fail as e:
                by_job = e.code
        check(by_route or by_job == 'bad_request', "the library editor refuses '%s', it is never dropped" % key, (code, said, got, by_job))
finally:
    app.job_patch = real
    srv.shutdown()

# what the page sends
js = (HERE.parent / 'ui' / 'app.js').read_text('utf-8')
line = js[js.index('const patchBody = () =>'):]
line = line[:line.index('\n')]
sent = set(re.findall(r'\?\s*\{\s*([A-Za-z]+)\s*:', line)) - {'libName', 'repair'}     # libName/libMode: the library editor's own two; repair: inside a change
# 2026-12-24: and what the Look builder's merge adds to that body (app.js lbExtra -> LookBuilder.aniMerge in ui/look-builder.js: 'maskWheel', 'changes', and
# 'gameOutfits', the game's own outfits of ui/npc-wardrobe.js); only when app.js really hands its body to that merge
lb = (HERE.parent / 'ui' / 'look-builder.js').read_text('utf-8')
merge = lb[lb.index('  function aniMerge(b) {'):]
merge = merge[:merge.index('\n  }\n')]
check('lbExtra({slot:selected' in line and 'window.LookBuilder.aniMerge(b)' in js, "app.js hands Prepare's body to the Look builder's merge")
sent |= set(re.findall(r'\bout\.([A-Za-z]+)\s*=', merge)) - {'changes'}     # 'changes' is the body's own list, not a part
# 2026-12-27: and what "Keep it on" adds to that body (ui/keep-on.js body(): 'keepOn', and the vest as a part of 'player'); only when app.js really hands its body to it
ko = (HERE.parent / 'ui' / 'keep-on.js').read_text('utf-8')
own = ko[ko.index('  function body(b) {'):]
own = own[:own.index('\n  }\n')]
check('(KO && selected !== LIB ? KO.body : b=>b)(lbExtra(' in line and 'window.KeepOn({' in js, "app.js hands Prepare's body to Keep it on")
sent |= set(re.findall(r'\{\.\.\.(?:b|out), ([A-Za-z]+):', own))
check(len(sent) >= 14 and sent <= set(app.PATCH_PARTS), 'every part the page can send is one the engine hands on', sent - set(app.PATCH_PARTS))
check(set(app.PATCH_PARTS) <= sent, 'and the page can send every part the engine knows', set(app.PATCH_PARTS) - sent)

print('\npatch_route: %d passed, %d failed' % (len(PASS), len(FAIL)))
sys.exit(1 if FAIL else 0)
