# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
"""The page's scripts and styles, kept by the browser (engine/page_files.py, 2026-12-25). Through the real H.do_GET with the real ui/ folder: index.html
names every script and style with the mark of its bytes, such an address may be kept, everything else is sent as before (not kept); a changed file has
another address; nothing old is ever given as "keep it". Nothing is written into ui/, nothing leaves this PC.
Run: python engine/test_page_files.py"""
import io, os, pathlib, re, sys, tempfile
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
    return f.code, f.sent.get('Cache-Control'), f.wfile.getvalue()

raw = (UI / 'index.html').read_bytes()
tags = re.findall(rb'<script[^>]*\bsrc="([^"?]+\.js)"|<link[^>]*rel="stylesheet"[^>]*href="([^"?]+\.css)"', raw)
want = [(a or b).decode() for a, b in tags]
page_files.warm(UI).join(30)
code, cache, sent = get('/?part=main&live=1')
got = re.findall(rb'(?:src|href)="([^"?]+\.(?:js|css))(?:\?v=([0-9a-f]{16}))?"', sent)
check(code == 200 and cache == 'no-store', 'index.html itself is never kept', (code, cache))
check(len(want) > 150 and [a.decode() for a, _ in got] == want, 'index.html names the same files in the same order', (len(want), len(got)))
check(all(v for _, v in got), 'every script and style of the page has its mark', [a for a, v in got if not v][:5])
check(re.sub(rb'\?v=[0-9a-f]{16}"', b'"', sent) == raw, 'nothing else in index.html is another')
check(get('/index.html')[2] == sent, '/index.html is the same page')

bad = []
for name, v in got:
    name, v = name.decode(), v.decode()
    data = (UI / name).read_bytes()
    c, k, b = get('/%s?v=%s' % (name, v))
    if (c, k, b) != (200, page_files.KEPT, data):
        bad.append((name, c, k, len(b)))
check(not bad, 'each of them by its mark: the bytes of the file, and it may be kept', bad[:4])
c, k, b = get('/app.js')
check((c, k, b) == (200, 'no-store', (UI / 'app.js').read_bytes()), 'without a mark: sent as before, not kept', (c, k))
c, k, b = get('/app.js?v=0123456789abcdef')
check((c, k, b) == (200, 'no-store', (UI / 'app.js').read_bytes()), 'by a mark that is not its own: the bytes, but not kept', (c, k))
for q in ('/app.js?v=', '/app.js?x=1', '/app.js?v=0123', '/app.js?v=ZZZZZZZZZZZZZZZZ'):
    c, k, b = get(q)
    check(c == 200 and k == 'no-store', 'not kept: ' + q, (c, k))
m = dict((a.decode(), v.decode()) for a, v in got)
check(get('/astraxo-mark.png?v=' + m['app.js'])[1] == 'no-store' and get('/sg3d/viewer3d.js')[1] == 'no-store', 'other files of the page: as before')
check(get('/../engine/app.py?v=' + m['app.js'])[0] == 404 and get('/nothing.js?v=' + m['app.js'])[0] == 404, 'the mark opens no door: files outside ui/ and files that are not there stay 404')
check(get('/api/state')[1] == 'no-store', 'the answers about the save are never kept')

# ---- a file that changes: another mark, another address; the old address never keeps the new bytes ----
with tempfile.TemporaryDirectory() as d:
    ui = pathlib.Path(d); (ui / 'sub').mkdir()
    (ui / 'a.js').write_bytes(b'let a = 1;\n'); (ui / 'sub' / 'b.css').write_bytes(b'b{}\n')
    page = (b'<!doctype html>\n<link rel="stylesheet" href="sub/b.css">\n<script src="a.js"></script>\n<script defer src="gone.js"></script>\n'
            b'<script defer src="../secret.js"></script>\n<img src="a.png"><a href="a.js.txt">x</a>\n')
    one = page_files.index(ui, page); a1 = re.search(rb'a\.js\?v=([0-9a-f]{16})', one).group(1).decode()
    check(b'sub/b.css?v=' in one and b'"gone.js"' in one and b'"../secret.js"' in one and b'"a.png"' in one and b'"a.js.txt"' in one, 'only files that are there and inside the page get a mark', one)
    (ui / 'a.js').write_bytes(b'let a = 2; // longer\n')
    two = page_files.index(ui, page); a2 = re.search(rb'a\.js\?v=([0-9a-f]{16})', two).group(1).decode()
    new = (ui / 'a.js').read_bytes()
    check(a1 != a2, 'a changed file has another address', (a1, a2))
    check(page_files.keep('v=' + a1, new) == 'no-store' and page_files.keep('v=' + a2, new) == page_files.KEPT, 'the old address never keeps the new bytes')
    st = (ui / 'a.js').stat(); (ui / 'a.js').write_bytes(b'let a = 3; // longer\n'); os.utime(ui / 'a.js', ns=(st.st_atime_ns, st.st_mtime_ns))
    three = re.search(rb'a\.js\?v=([0-9a-f]{16})', page_files.index(ui, page)).group(1).decode()
    check(page_files.keep('v=' + three, (ui / 'a.js').read_bytes()) == 'no-store', 'a change that hides behind the same time and size: sent, but not kept', three)
    (ui / 'a.js').unlink()
    check(b'"a.js"' in page_files.index(ui, page), 'a file that is gone: the page goes out all the same')
print('%d checks passed, %d failed' % (len(PASS), len(FAIL)))
sys.exit(1 if FAIL else 0)
