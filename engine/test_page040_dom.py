# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
"""The 0.4.0 catalog page prototype (ui-040) as Chromium draws it: engine\\page040_dom.cjs opens ui-040\\index.html in a
hidden Electron window and checks it; this script runs it and reports. No network (every http, https and ws request is
cancelled and must not happen), no port, no PS5, no save. It writes only Electron's scratch profile, in
testdata\\page\\electron-profile under the work copy, and removes it afterwards.

  python engine/test_page040_dom.py [<electron.exe>]

Electron: the argument, else PAGE040_ELECTRON, else the Astra XO loader's own copy on this PC.
What is checked (engine\\page040_dom.cjs, sections A-H):
  A the Vehicles tab: three tabs with their panes; 31 tiles; 30 pictures each with exactly one credit, the data's label
    (24 'via GTA Wiki', 6 'via XenoKing'); pulsebike without picture or credit, 'No picture yet'; every picture decodes;
    trial badges with their reason on exactly the 14 trial cars; the owned car ticked, locked, no badge; chips from the
    data in the plan's order; the 35 / 40 bar; every credit label shown in full at 1500x950, 1100x800 and 820x900, each at
    100, 125 and 150 % (not hidden, >= 11px, inside its picture, not cut, nothing over it)
  B Hide trials; five picks fill the 40: the rest locked with 'The phone list is full (40 of 40).', the trial note, the
    basket lines; taking one out unlocks again
  C search: words ANDed over name, maker, id and class ('GROTTI', "'95", 'helicopter', 'declasse akane', 'classics',
    'zzz'); typing resets the chip to All; the search box stays the same element and keeps the focus
  D a credit click: one toast, no request, the tile unchanged; a second click within 1.5 s does nothing
  E weapons: 6 pictures with '(c) GTABase.com', 3 without; owned, not addable, trial kit; parts & finish panel: finishes,
    one list per part slot, Trial on unseen parts, the basket line; Back to stock; owned weapon: finish only
  F saved outfits within the free slots, body sets locked; clothing rows, search, Add all, Show pieces
  G Undo all; H every prototype view (?state=...) renders cleanly
  and: unique ids, every input labelled, no 'undefined' / 'NaN' / 'null', no role=switch, no img element and no web
  address in the markup, every file loaded from ui-040, none failed, no console error.
"""
import json, os, shutil, subprocess, sys, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
W = HERE.parent
PAGE = W / 'ui-040' / 'index.html'
PROFILE = Path(os.environ.get('PAGE040_PROFILE') or W / 'testdata' / 'page' / 'electron-profile')   # a scratch profile, removed after
DEFAULT = Path.home() / 'Desktop' / 'Astra XO' / 'Astra XO Project' / 'loader' / 'node_modules' / 'electron' / 'dist' / 'electron.exe'
sys.stdout.reconfigure(errors='replace')


def main():
    t0 = time.monotonic()
    exe = Path(sys.argv[1] if len(sys.argv) > 1 else os.environ.get('PAGE040_ELECTRON') or DEFAULT)
    if not exe.is_file():
        print('    FAIL electron not found: %s (give its path as the argument)' % exe)
        print('0/1 passed')
        sys.exit(1)
    shutil.rmtree(PROFILE, ignore_errors=True)
    PROFILE.mkdir(parents=True, exist_ok=True)
    page = Path(os.environ.get('PAGE040_PAGE') or PAGE)     # another copy of the page, for a mutation check
    env = dict(os.environ, P040_PAGE=str(page), P040_UD=str(PROFILE), P040_NEON=str(HERE / 'neon'),
               P040_UNLOCKS=str(HERE / 'unlocks.json'), ELECTRON_ENABLE_LOGGING='')
    env.pop('ELECTRON_RUN_AS_NODE', None)
    try:
        run = subprocess.run([str(exe), str(HERE / 'page040_dom.cjs')], env=env, capture_output=True, text=True,
                             encoding='utf-8', errors='replace', timeout=300)
        out = run.stdout
    except subprocess.TimeoutExpired as e:
        out = e.stdout or ''
        if isinstance(out, bytes):
            out = out.decode('utf-8', 'replace')
    finally:
        shutil.rmtree(PROFILE, ignore_errors=True)
        if PROFILE.parent.is_dir() and not any(PROFILE.parent.iterdir()):
            PROFILE.parent.rmdir()
    line = next((x for x in out.splitlines() if x.startswith('RESULTS ')), None)
    if not line:
        print('    FAIL the check script printed no results:\n' + out[-3000:])
        print('0/1 passed')
        sys.exit(1)
    data = json.loads(line[len('RESULTS '):])
    passed = [r for r in data['results'] if r['ok']]
    for r in data['results']:
        if not r['ok']:
            print('    FAIL', r['name'], '--', r['detail'])
    section = None
    for r in data['results']:
        s = r['name'].split(':')[0].split(' ')[0]
        if s != section:
            section = s
            n = [x for x in data['results'] if x['name'].split(':')[0].split(' ')[0] == s]
            print('  %-3s %3d checks, %d failed' % (s, len(n), sum(1 for x in n if not x['ok'])))
    dev = sum(1 for w in data['warnings'] if 'Electron Security Warning' in w)   # Electron's own note for unpackaged apps
    other = [w for w in data['warnings'] if 'Electron Security Warning' not in w]
    print('  %d files loaded from ui-040; console warnings: %d from Electron itself (dev build only), %d others%s'
          % (data['files'], dev, len(other), (': ' + ' | '.join(other)[:400]) if other else ''))
    print('%d/%d passed (PASS %d, FAIL %d; %.0f s)' % (len(passed), len(data['results']), len(passed),
                                                       len(data['results']) - len(passed), time.monotonic() - t0))
    sys.exit(0 if len(passed) == len(data['results']) else 1)


if __name__ == '__main__':
    main()
