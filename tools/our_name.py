# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
"""Our name on our own source files (2026-12-16, the owner: "anything is done by us, always put like under our name. So if
people want to copy something from the sources, they have to mention us, and they have to put our Discord as well").

  python -I -X utf8 tools/our_name.py            puts the two lines into every own source file that lacks them
  python -I -X utf8 tools/our_name.py --check    changes nothing; names the files without them, exit code 1 when there are any
  ... [--tree <folder>]                          another copy of the source

The credit of others always stands first, ours under it:
  * the files that came from gta6-save-editor by CoreyLyu76 (BASE) get a line that says so;
  * the files another contributor wrote (WRITTEN) get a line with that name;
  * a comment at the top that credits somebody already (Save Garage, Neon Tide ...) stays where it is, above our lines.
Files made by others are never touched (OTHERS): whoever copies those credits their makers, not us.
The test engine/test_our_name.py uses this list, so a new file without the lines fails there."""
import os, re, sys

LINE = 'Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN'
TWO = 'GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.'
MORE = 'GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these lines and every other credit in this file.'
START = ('Started from gta6-save-editor by CoreyLyu76 (https://github.com/CoreyLyu76/gta6-save-editor), GPL-3.0; changed and '
         'extended by Astra XO since November 2026.')
ROOTS = ('engine', 'ui', 'tools')                       # the folders with source files; plus the scripts in the top folder
EXT = ('.py', '.js', '.cjs', '.mjs', '.css', '.html', '.ps1', '.bat', '.sh', '.command')
# Files made by others, and folders that hold no source of ours
OTHERS = ('engine/sgx', 'engine/contrib/', 'engine/neon/', 'ui/vendor/', 'ui/sg3d/', 'tools/studio/mics_raw/')
SKIP = {'__pycache__', 'node_modules', 'testdata', 'test_data', 'build_out', 'backups', '.git'}
# The files that came with the first version (gta6-save-editor by CoreyLyu76)
BASE = {'engine/app.py', 'engine/garlic.py', 'engine/main.py', 'engine/money.py', 'engine/selftest.py', 'engine/workers/dl_worker.py',
        'ui/app.js', 'ui/i18n.js', 'ui/locales.js', 'ui/mock.js', 'ui/ps5-paths.js', 'ui/selftest.cjs',
        'build.bat', 'build_mac.sh', 'start.bat', 'start.command'}
# The files another contributor wrote for this editor (their pull requests), changed here since
WRITTEN = {f: 'Written by lm3dptfy (https://github.com/lm3dptfy), GPL-3.0; changed by Astra XO.' for f in (
    'engine/barber_more.py', 'engine/test_barber_editor.py', 'engine/test_hair_pics.py', 'engine/test_tattoo_editor.py',
    'engine/test_tattoo_pics.py')}
CREDIT = re.compile(r'Copyright|Save Garage|NotHGM|Neon Tide|Whiteshark|lm3dptfy|CoreyLyu76|GarlicTransfer|expcodes|MIT|Apache|adapted', re.I)
NAMES = re.compile(r'NotHGM|Save Garage|Neon ?Tide|Whiteshark|lm3dptfy|CoreyLyu76|earthonion|expcodes|LeeXDA21|RH-J3|Mic Scripts|six\.mics', re.I)
# files whose whole text is fixed (tools/build_editor.ps1 refuses any other line in them)
EXACT = {'engine/build_kind.py', 'ui/index.html', 'ui/styles.css'}   # and the page's two, which must hold no web address at all (ui/selftest.cjs)
# 2026-12-22 (the owner: "always there is like protection, copyright by us or by credited people"): the style sheets and the page itself too.
# No web address may stand in them (ui/selftest.cjs), so they get a short line without one. The fonts' own list names its makers.
PLAIN = 'Astra XO by JazzBuzz. GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps this line.'
PLAIN_MORE = PLAIN[:-1] + ' and every other credit in this file.'      # a sheet that names somebody else anywhere in it
PLAIN_START = 'Started from gta6-save-editor by CoreyLyu76, GPL-3.0; changed and extended by Astra XO since November 2026.'
PLAIN_BASE = {'ui/index.html', 'ui/styles.css'}
HEAD = 60                                               # our line stands within the first lines of a file


def own(root):
    """The own source files under root, as paths with '/'."""
    out = []
    for top in ROOTS:
        for where, dirs, files in os.walk(os.path.join(root, top)):
            dirs[:] = sorted(d for d in dirs if d not in SKIP)
            out += [os.path.relpath(os.path.join(where, f), root).replace(os.sep, '/') for f in files if f.endswith(EXT)]
    out += [f for f in os.listdir(root) if f.endswith(EXT) and os.path.isfile(os.path.join(root, f))]
    return sorted(f for f in out if not f.startswith(OTHERS) and f not in EXACT and not f.endswith(('.css', '.html')))   # style and page files hold no web address (ui/selftest.cjs)


def styles(root):
    """The own style sheets of the page and ui/index.html, as paths with '/': the files that get the short line."""
    out = []
    for where, dirs, files in os.walk(os.path.join(root, 'ui')):
        dirs[:] = sorted(d for d in dirs if d not in SKIP and d != 'fonts')
        out += [os.path.relpath(os.path.join(where, f), root).replace(os.sep, '/') for f in files if f.endswith('.css')]
    return sorted(f for f in out if not f.startswith(OTHERS)) + ['ui/index.html']


def _comment(name, lines):
    """The lines as a comment of this kind of file."""
    if name.endswith('.css'): return ['/* ' + lines[0]] + ['   ' + x for x in lines[1:-1]] + ['   ' + lines[-1] + ' */'] if len(lines) > 1 else ['/* %s */' % lines[0]]
    if name.endswith('.html'): return ['<!-- ' + lines[0]] + ['     ' + x for x in lines[1:-1]] + ['     ' + lines[-1] + ' -->'] if len(lines) > 1 else ['<!-- %s -->' % lines[0]]
    mark = {'.js': '// ', '.cjs': '// ', '.mjs': '// ', '.bat': 'rem '}.get(os.path.splitext(name)[1], '# ')
    return [mark + x for x in lines]


def _first(name, L):
    """How many lines have to stay first: the shell line, the coding line, a style sheet's @charset, the doctype, @echo off."""
    n = 0
    if L and L[0].startswith('#!'): n = 1
    if name.endswith('.py') and len(L) > n and re.match(r'#.*coding[:=]', L[n]): n += 1
    if name.endswith('.css') and L and L[0].lower().startswith('@charset'): n = 1
    if name.endswith('.html') and L and L[0].lower().startswith('<!doctype'): n = 1
    if name.endswith('.bat') and L and L[0].strip().lower() == '@echo off': n = 1
    return n


def _credits(name, L, n):
    """Where the comment at the top that credits somebody ends (the line after it), or n when there is none. The credit ends
    at an empty comment line or where the dated story of the file begins ("2026-12-10 Completion tab ...")."""
    i = n
    while i < len(L) and (not L[i].strip() or i == n and re.match(r"""['"]use strict['"];?$""", L[i].strip())): i += 1
    if i >= len(L): return n
    if name.endswith(('.js', '.cjs', '.mjs', '.css')) and L[i].lstrip().startswith('/*'):
        j = i
        while j < len(L) and '*/' not in L[j]: j += 1
        return j + 1 if j < len(L) and L[j].rstrip().endswith('*/') and CREDIT.search('\n'.join(L[i:j + 1])) else n
    mark = {'.js': '//', '.cjs': '//', '.mjs': '//', '.bat': 'rem', '.css': None, '.html': None}.get(os.path.splitext(name)[1], '#')
    if not mark: return n
    j = i
    while j < len(L) and L[j].lower().startswith(mark):
        if re.match(r'20\d\d-\d\d-\d\d|$', L[j][len(mark):].strip()) and CREDIT.search('\n'.join(L[i:j])): break
        j += 1
    return j if j > i and CREDIT.search('\n'.join(L[i:j])) else n


def named(name, raw):
    """The file's bytes with our lines in it; the same bytes when they are there already."""
    bom = b'\xef\xbb\xbf' if raw.startswith(b'\xef\xbb\xbf') else b''
    text = raw[len(bom):].decode('utf-8')
    L = text.split('\n')
    eol = '\r' if L and L[0].endswith('\r') else ''      # each file keeps its own line ends
    plain = [x.rstrip('\r') for x in L]
    if any(LINE in x for x in plain[:HEAD]): return raw
    n = _first(name, plain); c = _credits(name, plain, n)
    before = [START] if name in BASE else [WRITTEN[name]] if name in WRITTEN else []
    others = before or c > n or NAMES.search('\n'.join(plain[:HEAD]))
    ours = [LINE, MORE if others else TWO]
    if c > n: new = L[:n] + [x + eol for x in (_comment(name, before) if before else [])] + L[n:c] + [x + eol for x in _comment(name, ours)] + L[c:]
    else: new = L[:n] + [x + eol for x in _comment(name, before + ours)] + L[n:]
    return bom + '\n'.join(new).encode('utf-8')


def styled(name, raw):
    """named() for a style sheet or the page: the short line; the same bytes when our name is there already."""
    bom = b'\xef\xbb\xbf' if raw.startswith(b'\xef\xbb\xbf') else b''
    L = raw[len(bom):].decode('utf-8').split('\n')
    eol = '\r' if L and L[0].endswith('\r') else ''
    plain = [x.rstrip('\r') for x in L]
    if any('Astra XO by JazzBuzz' in x for x in plain[:12]): return raw
    n = _first(name, plain)
    new = L[:n] + [x + eol for x in _comment(name, ([PLAIN_START] if name in PLAIN_BASE else []) + [PLAIN_MORE if name in PLAIN_BASE or NAMES.search('\n'.join(plain)) else PLAIN])] + L[n:]
    return bom + '\n'.join(new).encode('utf-8')


def main(argv):
    root = argv[argv.index('--tree') + 1] if '--tree' in argv else os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    todo = []
    for name in own(root) + styles(root):
        path = os.path.join(root, name)
        with open(path, 'rb') as f: raw = f.read()
        new = (styled if name.endswith(('.css', '.html')) else named)(name, raw)
        if new == raw: continue
        todo.append(name)
        if '--check' not in argv:
            with open(path, 'wb') as f: f.write(new)
    print('%d own source files, %d %s our lines' % (len(own(root)) + len(styles(root)), len(todo), 'without' if '--check' in argv else 'got'))
    if '--check' in argv: print('\n'.join(todo))
    return 1 if todo and '--check' in argv else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
