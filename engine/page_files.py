# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
"""The page's own scripts and styles, kept by the browser (2026-12-25; the owner: "sometimes they are struggling to load things up very fast").

The page is about 175 files (11 MB). Every start asked for all of them, one by one, and in the app twice: once for the left menu, once for the main
part. (Measured: no difference on a quick PC; with the server on one slow core beside two busy programs 7.5 s before, 2.6 s now.) Now index.html, when it is sent, names each script and style with a mark of what is in it (app.js?v=5f0c...), and an answer to such an address
may be kept (KEPT). The next part of the page and every later start then take the file from the browser's own store, without asking.

Nothing old can stay: index.html itself is never kept, a changed file has another mark and so another address, and a file is only given as "keep it"
when the bytes sent are the ones the mark was made of. A file without a mark (a source run while it is being edited, a module another script
imports) is sent as before: not kept."""
import hashlib
import re
import threading

KEPT = 'private, max-age=31536000, immutable'
NOT_KEPT = 'no-store'
TAG = re.compile(rb'(<(?:script defer|script|link rel="stylesheet") (?:src|href)=")([A-Za-z0-9_][A-Za-z0-9_./-]*\.(?:js|css))(")')
ASKED = re.compile(r'(?:^|&)v=([0-9a-f]{16})(?:&|$)')
WAIT = 1.5                      # seconds index.html waits for the marks of the first start; then it goes without the rest of them
_MARKS = {}                     # file -> ((mtime_ns, size), mark)
_LOCK = threading.Lock()


def mark(data):
    return hashlib.blake2b(data, digest_size=8).hexdigest()


def mark_of(f):
    """The mark of one file, made again when the file changed; '' when it can't be read."""
    try:
        st = f.stat()
        key = (st.st_mtime_ns, st.st_size)
        with _LOCK:
            got = _MARKS.get(f)
        if got and got[0] == key:
            return got[1]
        m = mark(f.read_bytes())
    except OSError:
        return ''
    with _LOCK:
        _MARKS[f] = (key, m)
    return m


def names(raw):
    return [m.group(2).decode('ascii') for m in TAG.finditer(raw)]


def index(ui, raw):
    """index.html as it is sent: every script and style it names with its mark."""
    done, todo = {}, names(raw)

    def work():
        for n in todo:
            if '..' not in n.split('/'):
                done[n] = mark_of(ui / n)
    t = threading.Thread(target=work, daemon=True)
    t.start()
    t.join(WAIT)
    got = dict(done)

    def put(m):
        v = got.get(m.group(2).decode('ascii'))
        return m.group(1) + m.group(2) + (b'?v=' + v.encode('ascii') if v else b'') + m.group(3)
    return TAG.sub(put, raw)


def keep(query, data):
    """The Cache-Control of a script or style: kept only when it was asked for by the mark of exactly these bytes."""
    m = ASKED.search(query or '')
    return KEPT if m and m.group(1) == mark(data) else NOT_KEPT


def warm(ui):
    """Makes the marks beside the start of the program, so the first page does not wait for them."""
    def work():
        try:
            for n in names((ui / 'index.html').read_bytes()):
                mark_of(ui / n)
        except OSError:
            pass
    t = threading.Thread(target=work, name='page-files', daemon=True)
    t.start()
    return t
