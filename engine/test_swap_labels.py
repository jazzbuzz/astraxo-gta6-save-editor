# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
"""0.5.0 Save Swap list: star, a name of his own, Delete (Deleted puts it back) per save. Run: python test_swap_labels.py

  A store      swap_labels() reads only well-formed entries; set_swap_label() writes fav / name / del per id and drops
               empty entries; a name needs exactly one id; bad ids and empty changes are refused
  B no files   no save file is changed, moved or deleted by any of it (Delete only takes a save off the list)
  C the API    POST /api/swap_sources sends the labels beside the items (no path); POST /api/swap_label answers with
               the labels; a bad body is a 4xx with nothing written
Safety: no PS5, no LAN, no GarlicSaves. The engine's HTTP handler on 127.0.0.1 with a port the system picks. Every folder
the engine reads or writes here is a temp folder under testdata (deleted at the end). Printed: counts only."""
import json, os, shutil, sys, threading, time, urllib.error, urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True
sys.stdout.reconfigure(errors='replace')
import app  # noqa: E402

PASSED, FAILED = [], []
TMP = HERE / 'testdata' / 'swaplabels' / ('tmp-%d' % os.getpid())


def check(ok, name, detail=''):
    (PASSED if ok else FAILED).append(name)
    if not ok:
        print('    FAIL', name, ('-- ' + str(detail)[:300]) if detail != '' else '', flush=True)


def files(root):
    return {str(p): (p.stat().st_size, p.read_bytes()) for p in sorted(root.rglob('*')) if p.is_file()}


def main():
    t0 = time.time()
    shutil.rmtree(TMP, ignore_errors=True)
    docs = TMP / 'docs'
    saves = []
    for k, name in enumerate(('memory.dat', 'SARC0002', 'SARC0003')):
        d = docs / 'GTA VI Saves' / '2026-01-01 10-00 - Tester' / ('Test Save %d' % k)
        d.mkdir(parents=True)
        f = d / name
        f.write_bytes(b'JSAV' + bytes([k]) * 2000)           # enough for swap_sources (JSAV, 1 KiB); not a real save
        os.utime(f, (1700000000 + 11 * k, 1700000000 + 11 * k))      # its own time: swap_sources keeps one per (size, time)
        saves.append(f)
    app.documents_dir = lambda: docs
    app.console_dir = lambda: TMP / 'console'
    app.SWAP_LIB = TMP / 'swaplib'
    app.SWAP_LABELS = TMP / 'data' / 'swap_labels.json'
    before = files(docs)
    ids = {Path(s['path']).name: s['id'] for s in app.swap_sources()}
    check(sorted(ids) == ['SARC0002', 'SARC0003', 'memory.dat'] and all(app.SWAP_ID.fullmatch(v) for v in ids.values()),
          'the 3 test saves are listed, each with a 16-hex id', ids)
    a, b, c = ids['memory.dat'], ids['SARC0002'], ids['SARC0003']

    # ---------------- A. the store
    print('A. store', flush=True)
    check(app.swap_labels() == {}, 'A1 no file: no labels')
    r = app.set_swap_label({'ids': [a], 'fav': True})
    check(r == {a: {'fav': True}} and json.loads(app.SWAP_LABELS.read_text('utf-8')) == r, 'A2 star one save: written as {fav: true}', r)
    r = app.set_swap_label({'ids': [a], 'name': '  My   best\trun  '})
    check(r == {a: {'fav': True, 'name': 'My best run'}}, 'A3 a name: spaces tidied, kept beside the star', r)
    r = app.set_swap_label({'ids': [a], 'name': 'x' * 60})
    check(r[a]['name'] == 'x' * 40, 'A4 a name is cut to 40 characters', len(r[a].get('name', '')))
    now = int(time.time())
    r = app.set_swap_label({'ids': [b, c, b, 'nothex', 7, 'ABCDEF0123456789'], 'del': True})
    check(set(r) == {a, b, c} and all(now - 5 <= r[k]['del'] <= now + 5 for k in (b, c)) and 'del' not in r[a],
          'A5 Delete two saves: their time is kept; repeated, bad and upper-case ids are left out', r)
    r = app.set_swap_label({'ids': [b], 'del': False})
    check(b not in r and 'del' in r[c], 'A6 Restore one: with nothing left its entry goes', r)
    r = app.set_swap_label({'ids': [a], 'name': '', 'fav': False})
    check(a not in r and set(r) == {c}, 'A7 name off + star off: the entry goes', r)
    for body, why in (({'ids': [a, b], 'name': 'two'}, 'a name for 2 saves'), ({'ids': [], 'fav': True}, 'no id'),
                      ({'ids': ['zz'], 'fav': True}, 'only a bad id'), ({'ids': [a]}, 'nothing to change'),
                      ({'ids': 'abc', 'fav': True}, 'ids not a list')):
        keep = app.SWAP_LABELS.read_text('utf-8')
        try:
            app.set_swap_label(body)
            ok = False
        except app.Fail as e:
            ok = e.code == 'bad_ids'
        check(ok and app.SWAP_LABELS.read_text('utf-8') == keep, 'A8 refused, nothing written: ' + why)
    app.SWAP_LABELS.write_text(json.dumps({a: {'fav': True, 'name': 7, 'del': True}, b: {'name': ' Hi ', 'del': -3},
                                           'not-an-id': {'fav': True}, c: 'x', ('%016x' % 1): {}}), 'utf-8')
    check(app.swap_labels() == {a: {'fav': True}, b: {'name': 'Hi'}}, 'A9 a hand-edited file: only well-formed parts are read',
          app.swap_labels())
    app.SWAP_LABELS.write_text('{not json', 'utf-8')
    check(app.swap_labels() == {}, 'A10 a broken file reads as no labels')
    r = app.set_swap_label({'ids': [c], 'fav': True})
    check(r == {c: {'fav': True}}, 'A11 a broken file is replaced on the next change', r)

    # ---------------- B. no save file touched
    print('B. no files', flush=True)
    check(files(docs) == before, 'B1 no save file changed, moved or deleted')
    check(sorted(p.name for p in (TMP / 'data').iterdir()) == ['swap_labels.json'], 'B2 only swap_labels.json is written (no .tmp left)')

    # ---------------- C. the API
    print('C. API', flush=True)
    keep_state = dict(app.STATE)       # Save Swap is there once a PS5 is paired: a stand-in (loopback, never contacted)
    app.STATE.update(console={'host': '127.0.0.1', 'name': 'Test PS5', 'hostId': 'TESTHOST', 'firmware': '0'})
    srv = ThreadingHTTPServer(('127.0.0.1', 0), app.H)
    port = srv.server_address[1]
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    op = urllib.request.build_opener(urllib.request.ProxyHandler({}))

    def post(path, body):
        q = urllib.request.Request('http://127.0.0.1:%d%s' % (port, path), data=json.dumps(body).encode(),
                                   headers={'Content-Type': 'application/json'})
        try:
            with op.open(q, timeout=60) as f:
                return f.status, json.loads(f.read())
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read() or b'{}')

    try:
        code, r = post('/api/swap_label', {'ids': [b], 'del': True})
        check(code == 200 and set(r) == {'labels'} and set(r['labels']) == {b, c} and 'del' in r['labels'][b], 'C1 swap_label answers with the labels', (code, r))
        code, r = post('/api/swap_sources', {})
        check(code == 200 and r.get('labels') == app.swap_labels() and len(r.get('items') or []) == 3
              and not any('path' in x for x in r['items']), 'C2 swap_sources: the items (no path) and the labels beside them', (code, list(r)))
        keep = app.SWAP_LABELS.read_text('utf-8')
        code, r = post('/api/swap_label', {'ids': [a, b], 'name': 'x'})
        check(400 <= code < 500 and app.SWAP_LABELS.read_text('utf-8') == keep, 'C3 a bad body: a 4xx, nothing written', (code, r))
        code, r = post('/api/swap_label', {'ids': [b], 'del': False, 'fav': True, 'name': 'Moses'})
        check(code == 200 and r['labels'][b] == {'fav': True, 'name': 'Moses'}, 'C4 one call: restore, star and name', (code, r))
        check(files(docs) == before, 'C5 still no save file changed, moved or deleted')
    finally:
        srv.shutdown()
        srv.server_close()
        app.STATE.clear()
        app.STATE.update(keep_state)
    shutil.rmtree(TMP, ignore_errors=True)
    print('PASS %d, FAIL %d (%d s)' % (len(PASSED), len(FAILED), time.time() - t0))
    return 1 if FAILED else 0


if __name__ == '__main__':
    sys.exit(main())
