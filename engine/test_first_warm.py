# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
r"""2026-12-27 SMOOTH: the page's first /api/state no longer works out the catalogue (400 files) and the list of looks: main()
starts app.first_warm beside the start, and a request that comes earlier waits for it.

  python -I engine/test_first_warm.py

  W1 after it, what the first state asks of both is there at once; W2 a request that comes while it runs waits for it, and the
  catalogue is worked out once, not twice; W3 a fault in it changes nothing: the request works it out itself; W4 without main()
  (every test, every tool) nothing waits; W5 main() starts it once, before the page can ask.
Offline: reads the engine's own files only; no save, no PS5, no LAN, no internet."""
import os, sys, tempfile, threading, time
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
for _k in [k for k in os.environ if k.upper().startswith(('DT_', 'AXO_', 'GSE_'))]:
    del os.environ[_k]
_T = tempfile.TemporaryDirectory(prefix='gse-warm-', ignore_cleanup_errors=True)
for _k in ('LOCALAPPDATA', 'APPDATA', 'USERPROFILE', 'HOME'):
    os.environ[_k] = _T.name
sys.path[:0] = [str(HERE), str(HERE.parent / 'vendor')]
import app  # noqa: E402
PASSED, FAILED = [], []


def check(ok, name, detail=''):
    (PASSED if ok else FAILED).append(name)
    print(('ok   ' if ok else 'FAIL ') + name + ('' if ok else '  --  ' + repr(detail)[:400]))


def main():
    made, real, slow = [], app.neon_catalog.summary, threading.Event()

    def counted():
        made.append(threading.current_thread().name)
        slow.wait(.4)
        return real()
    check(app.FIRST_WARM is None, 'W4 without main() no thread of it is there, and nothing waits', app.FIRST_WARM)
    app.neon_catalog.summary = counted
    try:
        app.FIRST_WARM = threading.Thread(target=app.first_warm, daemon=True, name='first-warm')
        app.FIRST_WARM.start()
        time.sleep(.05)
        got, order = [], []
        ask = threading.Thread(target=lambda: (got.append(app.catalog_summary()), order.append(app.FIRST_WARM.is_alive())))
        ask.start(); ask.join(60)
        check(got and got[0].get('ok') is True and order == [False] and made[:1] == ['first-warm'], 'W2 a request that comes while it runs waits until it is over', (got, order, made))
    finally:
        app.neon_catalog.summary = real
    t = time.perf_counter(); s = app.catalog_summary(); k = app.characters_looks(); ms = (time.perf_counter() - t) * 1000
    check(s.get('ok') is True and k.get('key') and len(k.get('looks') or []) > 100 and ms < 60, 'W1 after it the catalogue and the looks are there at once', (s, len(k.get('looks') or []), round(ms, 1)))

    def broken():
        raise RuntimeError('a test')
    looks, app.characters_looks, said, log = app.characters_looks, broken, [], app.log
    app.log = said.append
    try:
        app.FIRST_WARM = threading.Thread(target=app.first_warm, daemon=True); app.FIRST_WARM.start(); app.FIRST_WARM.join(30)
    finally:
        app.characters_looks, app.log = looks, log
    check(app.catalog_summary() == s and app.characters_looks()['key'] == k['key'] and any('first warm' in x for x in said), 'W3 a fault in it changes nothing for the page, and stands in the log', said)
    src = (HERE / 'app.py').read_text('utf-8'); m = src[src.index('\ndef main():'):]
    check(m.count('FIRST_WARM = threading.Thread(target=first_warm') == 1 and m.index('FIRST_WARM.start()') < m.index('serve_forever()'), 'W5 main() starts it once, before the page can ask')
    print('\n%d passed, %d failed' % (len(PASSED), len(FAILED)))
    return 1 if FAILED else 0


if __name__ == '__main__':
    sys.exit(main())
