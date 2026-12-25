# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
"""The page's files and their types (2026-12-10). GET of a file of ui/ answers with a Content-Type the app knows by the
file's ending (app.PAGE_TYPES), not with what the Windows registry says: mimetypes asks the registry before its own
table, and on some PCs the registry says .js is text/plain. A browser refuses a module script of such a type, so the
Outfit studio's 3D viewer (ui/sg3d and ui/vendor/three are ES modules, loaded through ui/stage3d.js's import map) would
not load there, and a style sheet that is not text/css is refused the same way.
Checked through the real H.do_GET with a stand-in request, with mimetypes spoiled on purpose; the files and the bytes
are the real ui/ folder's. Nothing is written, nothing leaves this PC.
Run: python engine/test_page_types.py"""
import io, json, mimetypes, os, re, sys
os.environ.pop('AXO_PS5_TOKEN', None)                    # a source run needs no Astra XO key; never take one from the shell
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import app, page_files

PASS, FAIL = [], []
def check(ok, name, detail=''):
    (PASS if ok else FAIL).append(name)
    if not ok:
        print('FAIL', name, detail)

H, UI = app.H, app.UI
class Fake:
    """A request of the local page, answered by the real do_GET, _local_only, _authorized and _send."""
    _send, _local_only, _authorized = H._send, H._local_only, H._authorized
    client_address = ('127.0.0.1', 50000)
    def __init__(self, path):
        self.path, self.headers = path, {'Host': '127.0.0.1:8765'}
        self.wfile, self.code, self.sent = io.BytesIO(), None, {}
    def send_response(self, c): self.code = c
    def send_header(self, k, v): self.sent[k] = v
    def end_headers(self): pass
def get(path):
    f = Fake(path); H.do_GET(f)
    return f.code, f.sent.get('Content-Type'), f.wfile.getvalue()
# (2026-12-25: index.html is sent with the mark of each script and style behind its name, engine/page_files.py; without the marks it is the file, byte for byte)
def of(p):
    raw = p.read_bytes()
    return page_files.index(UI, raw) if p == UI / 'index.html' else raw
check(re.sub(rb'\?v=[0-9a-f]{16}"', b'"', page_files.index(UI, (UI / 'index.html').read_bytes())) == (UI / 'index.html').read_bytes(), 'index.html without the marks is the file')

files = sorted(p for p in UI.rglob('*') if p.is_file() and '__pycache__' not in p.parts)
url = lambda p: '/' + p.relative_to(UI).as_posix()
WANT = {'.html': 'text/html; charset=utf-8', '.js': 'text/javascript; charset=utf-8', '.css': 'text/css; charset=utf-8',
        '.png': 'image/png', '.webp': 'image/webp'}
JS = ('text/javascript; charset=utf-8',)

# ---- the table itself ----
T = app.PAGE_TYPES
check(all(e == e.lower() and e.startswith('.') for e in T), 'PAGE_TYPES: the endings are lower case and start with a dot')
check(T.get('.js') == 'text/javascript' and T.get('.mjs') == 'text/javascript' and T.get('.css') == 'text/css' and T.get('.html') == 'text/html',
      'PAGE_TYPES: scripts, modules, style sheets and the page have their own types')
own = mimetypes.MimeTypes()                               # Python's own table: only init() reads the registry, not this
diff = {e: (t, own.guess_type('x' + e)[0]) for e, t in T.items() if own.guess_type('x' + e)[0] not in (None, t)}
check(not diff, "PAGE_TYPES: each value is what Python's own table says (nothing changes on a PC whose registry is right)", diff)
loads = {p.suffix.lower() for p in files} & {'.html', '.js', '.mjs', '.css', '.json', '.svg', '.wasm', '.png', '.webp'}
check(loads <= set(T), 'every ending of ui/ that a page loads has its type in PAGE_TYPES', sorted(loads - set(T)))

# ---- as the PC is: the right types, the real bytes ----
def sweep(label):
    n, bad = 0, []
    for p in files:
        want = WANT.get(p.suffix.lower())
        if not want:
            continue
        n += 1
        code, ctype, body = get(url(p))
        if code != 200 or ctype != want or body != of(p):
            bad.append((url(p), code, ctype))
    check(n >= 25 and not bad, '%s: %d files of ui/ (page, scripts, style sheets, pictures) come with their type and their bytes' % (label, n), bad[:5])
    return n
sweep('as this PC is')
code, ctype, body = get('/')
check(code == 200 and ctype == 'text/html; charset=utf-8' and body == of(UI / 'index.html'), 'GET / is the page, text/html')

# ---- the 3D viewer's modules: what ui/stage3d.js's import map and viewer3d.js ask for ----
src = (UI / 'stage3d.js').read_text(encoding='utf-8')
m3 = re.search(r"three: BASE \+ '([^']+)'", src)
ma = re.search(r"'three/addons/': BASE \+ '([^']+)'", src)
mm = re.search(r"\[BASE \+ 'sg3d/vendor/meshoptimizer/'\]: BASE \+ '([^']+)'", src)
mv = re.search(r"import\(BASE \+ '(sg3d/viewer3d\.js)'\)", src)
check(bool(m3 and ma and mm and mv), 'ui/stage3d.js: the import map (three, three/addons/, the meshopt decoder) and the viewer import are found')
viewer = (UI / 'sg3d' / 'viewer3d.js').read_text(encoding='utf-8')
asked = re.findall(r"^import .*? from '([^']+)';", viewer, re.M)
mods = []
if m3 and ma and mm and mv:
    mods.append('/' + mv.group(1))
    for a in asked:
        if a == 'three':
            mods.append('/' + m3.group(1))
        elif a.startswith('three/addons/'):
            mods.append('/' + ma.group(1) + a[len('three/addons/'):])
        elif a.startswith('./vendor/meshoptimizer/'):
            mods.append('/' + mm.group(1) + a[len('./vendor/meshoptimizer/'):])
        else:
            mods.append('?' + a)
check(len(asked) >= 8 and len(mods) == len(asked) + 1 and not any(x.startswith('?') for x in mods),
      "viewer3d.js: each of its imports is one the import map sends to a file of ui/", [x for x in mods if x.startswith('?')])
def modules_ok(label):
    bad = [(u, get(u)[:2]) for u in mods if get(u)[:2] != (200, JS[0])]
    check(mods and not bad, '%s: the 3D viewer and its %d modules come as text/javascript' % (label, max(0, len(mods) - 1)), bad[:4])
modules_ok('as this PC is')
# the modules those modules import in turn (relative paths), so the whole graph is covered
def graph(start):
    seen, todo = set(), list(start)
    while todo:
        u = todo.pop()
        if u in seen or u.startswith('?'):
            continue
        seen.add(u)
        p = UI / u.lstrip('/')
        if not p.is_file():
            continue
        for a in re.findall(r"""(?:^|[;\s])(?:import|export)\s[^'"]*?from\s*['"]([^'"]+)['"]""", p.read_text(encoding='utf-8', errors='replace'), re.M):
            if a.startswith('.'):
                r = os.path.normpath(os.path.join(os.path.dirname(u.lstrip('/')), a)).replace(os.sep, '/')
                if mm and r.startswith('sg3d/vendor/meshoptimizer/'):     # the import map sends this folder to ui/vendor
                    r = mm.group(1) + r[len('sg3d/vendor/meshoptimizer/'):]
                todo.append('/' + r)
            elif a == 'three' and m3:
                todo.append('/' + m3.group(1))
            elif a.startswith('three/addons/') and ma:
                todo.append('/' + ma.group(1) + a[len('three/addons/'):])
    return sorted(seen)
allmods = graph(mods)
missing = [u for u in allmods if not (UI / u.lstrip('/')).is_file()]
check(len(allmods) >= len(mods) and not missing, 'every module the viewer reaches (%d) is a file of ui/' % len(allmods), missing[:5])

# ---- a PC whose registry has the page's types wrong: spoil mimetypes as such a registry does ----
check(mimetypes.guess_type('x.js')[0] == 'text/javascript', 'before: mimetypes says .js is text/javascript on this PC')
for e in T:
    mimetypes.add_type('text/plain', e)
check(mimetypes.guess_type('x.js')[0] == 'text/plain' and mimetypes.guess_type('x.css')[0] == 'text/plain',
      'spoiled: mimetypes now says .js and .css are text/plain (what such a registry does)')
sweep('with the types spoiled')
modules_ok('with the types spoiled')
bad = [(u, get(u)[:2]) for u in allmods if get(u)[:2] != (200, JS[0])]
check(not bad, 'with the types spoiled: all %d modules the viewer reaches still come as text/javascript' % len(allmods), bad[:4])
code, ctype, _ = get('/')
check(code == 200 and ctype == 'text/html; charset=utf-8', 'with the types spoiled: GET / is still text/html')

# ---- what did not change: an ending the table does not know, a missing file, a path out of ui/ ----
lic = UI / 'vendor' / 'three' / 'LICENSE'
code, ctype, body = get(url(lic))
check(lic.is_file() and code == 200 and ctype == 'application/octet-stream' and body == lic.read_bytes(),
      'a file with no ending is sent as before (application/octet-stream)', (code, ctype))
for badp in ('/nope.js', '/sg3d', '/sg3d/', '/../engine/app.py', '/vendor/../../engine/app.py', '/..%2fengine/app.py', '/sg3d/../../NOTICE.md'):
    code, ctype, body = get(badp)
    ok = code == 404 and ctype == 'application/json; charset=utf-8' and json.loads(body.decode('utf-8')) == {'error': 'not_found'}
    check(ok, 'not a file of ui/: %s is 404' % badp, (code, ctype))

# ---- 2026-12-11 review (network-privacy-4/5): stream names, backslashes, drive letters, Windows aliases are 404 ----
def is404(p):
    try:
        code, ctype, body = get(p)
    except Exception as e:
        return 'raised %s' % type(e).__name__
    return code == 404 and ctype == 'application/json; charset=utf-8' and json.loads(body.decode('utf-8')) == {'error': 'not_found'} or (code, ctype)
REFUSE = ['/index.html:Zone.Identifier', '/app.js::$DATA', '/app.js:x', '/sg3d/viewer3d.js::$DATA',          # NTFS data streams
          '/..\\engine\\app.py', '/sg3d\\..\\..\\engine\\app.py', '/sg3d\\viewer3d.js', '/\\..\\engine\\app.py',   # backslashes
          '/C:/Windows/win.ini', '/C:\\Windows\\win.ini', '/C:..\\engine\\app.py', '/c:index.html',              # drive letters
          '/index.html%3AZone.Identifier', '/..%5Cengine%5Capp.py', '/%2e%2e/engine/app.py', '/sg3d/%2e%2e/%2e%2e/engine/app.py',
          '/C%3A/Windows/win.ini', '/%5C%5Chost%5Cshare%5Cx.js',                                                   # percent forms
          '/index.html.', '/index.html ', '/app.js...', '/sg3d./viewer3d.js', '/sg3d /viewer3d.js', '/index.html. ',  # Windows aliases
          '/CON', '/NUL', '/con.js', '/NUL.html', '/sg3d/CON', '/AUX', '/COM1']                                    # device names
for p in REFUSE:
    r = is404(p)
    check(r is True, 'refused: %r is 404' % p, r)
for p in ('/index.html', '/app.js', '/sg3d/viewer3d.js', '/sg3d/../index.html', '/./app.js'):     # still served, as before
    code, _, body = get(p)
    check(code == 200 and body == of(UI / os.path.normpath(p.lstrip('/'))), 'still served: %s' % p, code)
# a UNC path must be refused before the disk is asked: the test fails if resolve, realpath or stat runs for it
import pathlib
UNC = ['/\\\\unc-test-host.invalid\\share\\x.js', '/\\\\?\\UNC\\unc-test-host.invalid\\share\\x.js', '/\\\\.\\C:\\Windows\\win.ini',
       '/\\\\unc-test-host.invalid@SSL\\DavWWWRoot\\x.js', '//\\\\unc-test-host.invalid\\share\\x.js',
       # 2026-12-11 repair: a '..' path out of ui/ is refused before the disk too (the normpath check, not only resolve())
       '/../engine/app.py', '/vendor/../../engine/app.py', '/sg3d/../../NOTICE.md', '/a/b/../../../engine/app.py']
disk = []
def spy(name):
    def f(*a, **k):
        disk.append((name, str(a[0]) if a else ''))
        raise OSError('test: the disk was asked (%s)' % name)
    return f
saved = [(pathlib.Path, 'resolve', pathlib.Path.resolve), (os.path, 'realpath', os.path.realpath), (os, 'stat', os.stat),
         (os, 'lstat', os.lstat), (os.path, 'isfile', os.path.isfile), (os.path, 'exists', os.path.exists)]
for p in UNC:
    disk.clear()
    for obj, name, _ in saved:
        setattr(obj, name, spy(name))
    try:
        r = is404(p)
    finally:
        for obj, name, fn in saved:
            setattr(obj, name, fn)
    check(r is True and not disk, '%r: 404 before resolve/realpath/stat is called' % p, (r, disk[:3]))

print('%d passed, %d failed' % (len(PASS), len(FAIL)))
sys.exit(1 if FAIL else 0)
