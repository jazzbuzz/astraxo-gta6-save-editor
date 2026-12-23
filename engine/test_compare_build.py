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
  3 paths   (2026-12-22) frozen_paths(): on a made-up engine the paths made from __file__ without sys._MEIPASS that a build
            lacks are named (not sys.path, not the ones the build has, not of a module nothing imports); compare_build.main()
            names a data file right in engine and a new data folder the build lacks; this tree passes against a stand-in of its
            build's layout (folder links to the source; only the links are removed)
Nothing is written outside the temp folder; nothing leaves this PC.
Run: python -I engine/test_compare_build.py"""
import contextlib, io, json, marshal, os, subprocess, sys, tempfile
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


# ---- 3 (2026-12-22, Character Studio build check) paths from __file__, and data the build lacks ----
# In a build a module's __file__ is _internal\<name>.py: a path made from it without sys._MEIPASS points at another folder
# (1.2.0's Car Editor; animals.py, npc_card.py and item_id.py until 2026-12-22). And every data file or data folder of engine
# is compared, so one that update_app.ps1 does not bundle is named.
MADE = {
    'engine/main.py': 'import a\nimport good\nimport pk.m\n',
    'engine/app.py': "VERSION = '0.0.0'\n",                       # compare_build.main() reads the version of the copy
    'engine/a.py': ("import os, sys\nHERE = os.path.dirname(os.path.abspath(__file__))\n"
                    "UI = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'ui')\n"                    # 3: wrong in a build
                    "sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))\n"                              # 4: no data
                    "def _here():\n    return os.path.dirname(os.path.abspath(__file__))\n"                       # 6: _internal, no rims there
                    "def load():\n    return open(os.path.join(HERE, 'rims', 'x.json')).read()\n"                # 8: _internal/rims/x.json
                    "def gone():\n    return os.path.join(HERE, 'nothing.json')\n"                               # not beside the source either
                    "def listed():\n    return os.listdir(os.path.dirname(__file__))\n"),                       # a folder handed on: no data path
    'engine/good.py': ("import os, sys\n"
                       "def base():\n    b = getattr(sys, '_MEIPASS', None)\n"
                       "    return os.path.join(b, 'engine') if b else os.path.dirname(os.path.abspath(__file__))\n"
                       "def ui():\n    return os.path.join(getattr(sys, '_MEIPASS', None) or os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'ui')\n"),
    'engine/lone.py': "import os\nUI = os.path.join(os.path.dirname(__file__), '..', 'ui')\n",                  # nothing imports it
    'engine/pk/__init__.py': '',
    'engine/pk/m.py': ("from pathlib import Path\nSCRIPTS = Path(__file__).parent / 'windows'\n"               # the build has it there
                       "TABLE = Path(__file__).resolve().parent / 'table.json'\n"),                           # 3: the build has not
    'engine/pk/windows/s.ps1': '', 'engine/pk/table.json': '{}', 'engine/rims/x.json': '{}', 'engine/new.json': '{}',
    'engine/newdata/y.bin': 'y', 'ui/index.html': '<p>',
}
BUILT = ('_internal/pk/windows/s.ps1', '_internal/engine/rims/x.json', '_internal/ui/index.html')
with tempfile.TemporaryDirectory(prefix='gse-cb-fp-') as tmp:
    copy, build = Path(tmp, 'copy'), Path(tmp, 'build')
    for rel, text in MADE.items():
        p = copy / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding='utf-8')
    for rel in BUILT:
        p = build / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes((copy / ('engine/' + rel[len('_internal/'):] if rel.startswith('_internal/pk') else rel[len('_internal/'):])).read_bytes())
    eng, internal = str(copy / 'engine'), str(build / '_internal')
    need_made = cb.app_modules(eng, ['main', 'a', 'good', 'lone'])
    got = cb.frozen_paths(eng, need_made, internal)
    where = sorted(x.split(':')[0] for x in got)
    want = ['a.py line 3 (<module>)', 'a.py line 6 (_here)', 'a.py line 8 (load)', 'pk/m.py line 3 (<module>)']
    check(where == want, 'made-up engine: the paths from __file__ a build lacks are named (not sys.path, not with sys._MEIPASS, '
          'not one the build has, not of a module nothing imports)', got)
    check(any('_internal/rims/x.json' in x for x in got) and any('lacks' in x and 'rims' in x for x in got), 'they say where the build looks', got)

    def run_made():
        class Pyz:
            toc = {n: (0, 0, 0) for n in need_made - {'main'}}
            def extract(self, n):
                p = cb.package_modules(eng).get(n) or os.path.join(eng, n + '.py')
                return cb.compile_src(open(p, 'rb').read(), p)
        class Car:
            def __init__(self, exe):
                self.toc = {'PYZ.pyz': (0, 0, 0, 0, 0, 'z'), 'main': (0, 0, 0, 0, 0, 's')}
            def open_embedded_archive(self, n):
                return Pyz()
            def extract(self, n):
                return marshal.dumps(cb.compile_src(open(os.path.join(eng, 'main.py'), 'rb').read(), os.path.join(eng, 'main.py')))
        keep = cb.CArchiveReader, sys.argv
        out = os.path.join(tmp, 'report.json')
        open(build / cb.EXE, 'wb').close()
        try:
            cb.CArchiveReader = Car
            sys.argv = ['compare_build.py', '--build', str(build), '--copy', str(copy), '--json', out]
            with contextlib.redirect_stdout(io.StringIO()):
                cb.main()
        finally:
            cb.CArchiveReader, sys.argv = keep
        with open(out, encoding='utf-8') as f:
            return json.load(f)
    rep = run_made()
    files = {k.replace(os.sep, '/'): v for k, v in rep['files'].items()}
    fp = next((c for c in rep['checks'] if c['check'] == 'frozen paths'), None)
    check(files.get('engine/new.json') == 'ONLY IN COPY' and files.get('engine/newdata/y.bin') == 'ONLY IN COPY'
          and files.get('engine/rims/x.json') == 'identical', 'a data file right in engine and a new data folder the build lacks are named', files)
    check(fp is not None and not fp['ok'] and len(fp['details']) == 4, 'compare_build.main() runs the frozen paths check and fails it', fp)
    for rel in ('engine/new.json', 'engine/newdata/y.bin'):
        (build / '_internal' / rel).parent.mkdir(parents=True, exist_ok=True)
        (build / '_internal' / rel).write_bytes((copy / rel).read_bytes())
    rep = run_made()
    files = {k.replace(os.sep, '/'): v for k, v in rep['files'].items()}
    check('ONLY IN COPY' not in files.values() and all(files.get(f) == 'identical' for f in ('engine/new.json', 'engine/newdata/y.bin', 'engine/rims/x.json', 'ui/index.html')),
          'with them in the build: no data file of the copy is missing (the fixed names the made-up copy has not are on neither side)', files)

# this tree against a stand-in of its build's layout: _internal\engine, ui, vendor and xbox_cloud are links to the source
# folders (a directory junction on Windows). Only the links are removed afterwards; the folder is left if one cannot be.
tmp = Path(tempfile.mkdtemp(prefix='gse-cb-tree-'))
internal, links = tmp / '_internal', []
internal.mkdir()
for name, target in (('engine', ROOT / 'engine'), ('ui', ROOT / 'ui'), ('vendor', ROOT / 'vendor'), ('xbox_cloud', ROOT / 'engine' / 'xbox_cloud')):
    try:
        os.symlink(target, internal / name, target_is_directory=True)
        links.append(internal / name)
    except OSError:
        if os.name == 'nt' and subprocess.run(['cmd', '/c', 'mklink', '/J', str(internal / name), str(target)], capture_output=True).returncode == 0:
            links.append(internal / name)
if len(links) == 4:
    got = cb.frozen_paths(ENG, need, str(internal))
    check(not got, "this tree: every path a module the app imports makes from __file__ is there in a build's layout", got)
else:
    print('NOTE this tree: the folder links could not be made here, so the tree part of 3 did not run')
left = []
for p in links:
    try:
        os.rmdir(p) if os.name == 'nt' else os.unlink(p)        # the link only, never what it points at
    except OSError:
        left.append(str(p))
if left:
    print('NOTE left in place (remove the links by hand, then the folder):', ', '.join(left))
else:
    os.rmdir(internal)
    os.rmdir(tmp)

print('%d passed, %d failed' % (len(PASS), len(FAIL)))
sys.exit(1 if FAIL else 0)
