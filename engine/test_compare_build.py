# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
"""tools/compare_build.py's module check (2026-12-11 review, build-real-app-2): the engine modules the app imports must be
in the exe's PYZ archive and identical, now with the modules of the engine's packages too (sgx.models3d, sgx.itemcatalog,
contrib.*). stage3d and neon_outfits load those inside try/except, so a build without one would fail quietly at run time.
  1 names   app_modules() on this source tree demands sgx.models3d and sgx.itemcatalog (and lists all it demands); on a
            small made-up engine it follows 'import pk.x', 'from pk import x', imports inside functions and relative
            imports ('from . import x', 'from .x import y', 'from .. import x'), and leaves out a module nothing imports
  2 compare compare_build.main() on a stand-in exe (no build is made or run: CArchiveReader is a fake whose PYZ holds a
            hand-made list of names, each compiled from this source): the complete list passes, a list without
            sgx.models3d fails and names it, a stale sgx.itemcatalog is named as different
Nothing is written outside the temp folder; nothing leaves this PC.
Run: python -I engine/test_compare_build.py"""
import contextlib, io, json, marshal, os, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ENG = str(ROOT / 'engine')
sys.path.insert(0, str(ROOT / 'tools'))
import compare_build as cb  # noqa: E402

PASS, FAIL = [], []
def check(ok, name, detail=''):
    (PASS if ok else FAIL).append(name)
    if not ok:
        print('FAIL', name, str(detail)[:600])


# ---- 1 the names it demands ----
mods = sorted(f[:-3] for f in os.listdir(ENG) if f.endswith('.py'))
need = cb.app_modules(ENG, mods)
pkg = sorted(m for m in need if m not in mods)
check({'sgx', 'sgx.models3d', 'sgx.itemcatalog'} <= need, 'this tree: the app needs sgx.models3d and sgx.itemcatalog', pkg)
check({'main', 'app', 'stage3d', 'neon_outfits', 'inspect_save', 'outfit_studio'} <= need, 'this tree: the top-level modules are still demanded',
      sorted(set(mods) - need))
check(any(m.startswith('contrib.') for m in need), 'this tree: the contrib modules the app imports are demanded', pkg)
print('demanded: %d modules, %d top-level, %d of the packages:' % (len(need), len(need) - len(pkg), len(pkg)))
print('  ' + ', '.join(pkg))

with tempfile.TemporaryDirectory(prefix='gse-cb-') as tmp:
    files = {'main.py': 'import a\nfrom pk import m1\nimport pk.m2\n',
             'a.py': 'def f():\n    from pk.sub import m5\n    return m5\n\nimport q.deep.m8\n',   # 2026-12-11 repair: Python runs
             'q/__init__.py': '', 'q/deep/__init__.py': '', 'q/deep/m8.py': '',   # q and q.deep's __init__ first, so they are needed
             'lone.py': 'import pk.m6\n',                           # nothing imports lone, so neither it nor m6 is needed
             'pk/__init__.py': 'from . import m3\n',
             'pk/m1.py': 'from .m4 import x\n', 'pk/m2.py': '', 'pk/m3.py': '', 'pk/m4.py': 'x = 1\n', 'pk/m6.py': '',
             'pk/m7.py': '', 'pk/sub/__init__.py': '', 'pk/sub/m5.py': 'from .. import m7\n',
             'workers/w.py': 'import pk.m6\n'}                        # a folder without __init__.py is no package
    for rel, text in files.items():
        p = Path(tmp, rel)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding='utf-8')
    got = cb.app_modules(tmp, ['main', 'a', 'lone'])
    want = {'main', 'a', 'pk', 'pk.m1', 'pk.m2', 'pk.m3', 'pk.m4', 'pk.sub', 'pk.sub.m5', 'pk.m7', 'q', 'q.deep', 'q.deep.m8'}
    check(got == want, "made-up engine: 'import pk.x', 'from pk import x', inside a function, relative imports; not what nothing imports",
          (sorted(got - want), sorted(want - got)))


# ---- 2 the compare part, on hand-made archive names ----
def src_of(name):
    return cb.package_modules(ENG).get(name) or os.path.join(ENG, name + '.py')          # a package (sgx, sgx164, contrib) or a module


def run(names, stale=()):
    """compare_build.main() --build <stand-in> --copy <this tree>, its PYZ holding names: -> (exit code, report)."""
    class Pyz:
        toc = {n: (0, 0, 0) for n in names}
        def extract(self, n):
            p = src_of(n)
            data = open(p, 'rb').read() + (b'\n_stale = 1\n' if n in stale else b'')
            return cb.compile_src(data, p)
    class Car:
        def __init__(self, exe):
            self.toc = {'PYZ.pyz': (0, 0, 0, 0, 0, 'z'), 'main': (0, 0, 0, 0, 0, 's')}
        def open_embedded_archive(self, n):
            return Pyz()
        def extract(self, n):
            return marshal.dumps(cb.compile_src(open(src_of('main'), 'rb').read(), src_of('main')))
    keep = cb.CArchiveReader, sys.argv
    with tempfile.TemporaryDirectory(prefix='gse-cb-build-') as b:
        open(os.path.join(b, cb.EXE), 'wb').close()
        os.mkdir(os.path.join(b, '_internal'))
        out = os.path.join(b, 'report.json')
        try:
            cb.CArchiveReader = Car
            sys.argv = ['compare_build.py', '--build', b, '--copy', str(ROOT), '--json', out]
            with contextlib.redirect_stdout(io.StringIO()):
                code = cb.main()
        finally:
            cb.CArchiveReader, sys.argv = keep
        with open(out, encoding='utf-8') as f:
            return code, json.load(f)


def mod_check(rep):
    return next((c for c in rep['checks'] if c['check'] == 'engine modules'), None)


full = sorted(need - {'main'})
code, rep = run(full)
c = mod_check(rep)
check(c is not None and c['ok'] and all(rep['modules'].get(m, {}).get('status') == 'identical' for m in full),
      'the complete list: engine modules ok, every needed module identical (%d)' % len(full), c and c['summary'])
check(rep['modules'].get('sgx.models3d', {}).get('status') == 'identical' and rep['modules'].get('contrib', {}).get('status') == 'identical',
      'the package modules are compared, not only listed', {k: v.get('status') for k, v in rep['modules'].items() if k.startswith(('sgx', 'contrib'))})
code, rep = run([m for m in full if m != 'sgx.models3d'])
c = mod_check(rep)
check(code == 1 and c is not None and not c['ok'] and 'sgx.models3d' in c['summary'] and rep['modules']['sgx.models3d']['status'] == 'NOT IN BUILD',
      'without sgx.models3d: engine modules FAIL and name it', c and c['summary'])
code, rep = run(full, stale=('sgx.itemcatalog',))
c = mod_check(rep)
check(c is not None and not c['ok'] and 'sgx.itemcatalog' in c['summary'] and rep['modules']['sgx.itemcatalog']['status'] == 'DIFFERS',
      'a stale sgx.itemcatalog: engine modules FAIL and name it as different', c and c['summary'])
code, rep = run([m for m in full if m != 'contrib.fishing_log'])
c = mod_check(rep)
check(c is not None and not c['ok'] and 'contrib.fishing_log' in c['summary'], 'without a contrib module the app imports: FAIL, named',
      c and c['summary'])

print('%d passed, %d failed' % (len(PASS), len(FAIL)))
sys.exit(1 if FAIL else 0)
