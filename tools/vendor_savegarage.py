"""Copy Save Garage's save-editing modules into engine/sgx as one package (0.7.6).

Save Garage (Copyright (C) 2026 NotHGM, GPL-3.0 with the additional terms in NOTICE-SaveGarage,
https://github.com/NotHGM/save-garage) is the engine Sidesave / GTA 6 Unlocks (by JTA2K, github.com/Gabaniasty/sidesave)
builds on. Its feature modules import each other by plain name ("import money"), and our engine has its own modules
with some of the same names (money, garlic, main, app). So they live in a package, engine/sgx, and each import of a
Save Garage module is rewritten to a relative one ("from . import money"). Nothing else in the files changes: no line
of their code is edited, only how the modules find each other. A header line says so in every copied file.

Usage: python -I tools/vendor_savegarage.py <save-garage checkout> [<commit label>]
Writes engine/sgx (replacing it), plus engine/sgx/SOURCE.txt with the commit, and checks every module imports.
Left out: the server, sign-in, updater, workers, firewall, Xbox and cloud parts (we only use the save editors).
"""
import os
import re
import shutil
import subprocess
import sys

SKIP = {'app', 'main', 'garlic', 'updater', 'bootstrap', 'localworker', 'relayworker', 'winfirewall', 'cloudcheck',
        'xboxsave', 'platforms', 'encsave', 'ed25519', 'installtoken', 'poolrouting', 'drafts'}
src_root = os.path.abspath(sys.argv[1])
eng = os.path.join(src_root, 'engine')
here = os.path.dirname(os.path.abspath(__file__))
out = os.path.join(here, '..', 'engine', 'sgx')
mods = {f[:-3] for f in os.listdir(eng) if f.endswith('.py')} - SKIP

try:
    commit = subprocess.run(['git', '-C', src_root, 'log', '-1', '--format=%H %s'], capture_output=True, text=True).stdout.strip()
except OSError:
    commit = ''
commit = sys.argv[2] if len(sys.argv) > 2 else commit

HEADER = ('# Save Garage module (Copyright (C) 2026 NotHGM, GPL-3.0 with the additional terms in NOTICE-SaveGarage,\n'
          '# https://github.com/NotHGM/save-garage), %s. Copied unchanged into Astra XO\'s engine/sgx by\n'
          '# tools/vendor_savegarage.py: only its imports of other Save Garage modules were made relative.\n') % commit[:12]

one = re.compile(r'^(?P<ind>[ \t]*)import (?P<names>[A-Za-z_0-9]+(?:\s+as\s+\w+)?(?:\s*,\s*[A-Za-z_0-9]+(?:\s+as\s+\w+)?)*)(?P<tail>[ \t]*(?:#.*)?)$', re.M)
frm = re.compile(r'^(?P<ind>[ \t]*)from (?P<mod>[A-Za-z_0-9]+) import ', re.M)


def fix_import(m):
    parts = [p.strip() for p in m.group('names').split(',')]
    ours = [p for p in parts if p.split()[0] in mods]
    rest = [p for p in parts if p.split()[0] not in mods]
    if not ours:
        return m.group(0)
    lines = []
    if rest:
        lines.append('%simport %s' % (m.group('ind'), ', '.join(rest)))
    lines.append('%sfrom . import %s%s' % (m.group('ind'), ', '.join(ours), m.group('tail')))
    return '\n'.join(lines)


if os.path.isdir(out):
    shutil.rmtree(out)
os.makedirs(out)
missing = set()
for name in sorted(mods):
    with open(os.path.join(eng, name + '.py'), encoding='utf-8') as f:
        s = f.read()
    s = one.sub(fix_import, s)
    s = frm.sub(lambda m: '%sfrom .%s import ' % (m.group('ind'), m.group('mod')) if m.group('mod') in mods else m.group(0), s)
    for skipped in SKIP:
        if re.search(r'^\s*(?:import|from)\s+%s\b' % skipped, s, re.M):
            missing.add((name, skipped))
    with open(os.path.join(out, name + '.py'), 'w', encoding='utf-8', newline='\n') as f:
        f.write(HEADER + s)
with open(os.path.join(out, '__init__.py'), 'w', encoding='utf-8', newline='\n') as f:
    f.write('"""Save Garage\'s save editors (by NotHGM, GPL-3.0; see SOURCE.txt and NOTICE-SaveGarage), as a package."""\n')
with open(os.path.join(out, 'SOURCE.txt'), 'w', encoding='utf-8', newline='\n') as f:
    f.write('Save Garage by NotHGM, https://github.com/NotHGM/save-garage, GPL-3.0 with the additional terms in\n'
            'NOTICE-SaveGarage. Commit: %s\nFound through Sidesave / GTA 6 Unlocks by JTA2K (github.com/Gabaniasty/sidesave).\n'
            'Copied by tools/vendor_savegarage.py: %d modules, imports made relative, nothing else changed.\n' % (commit, len(mods)))
for name, skipped in sorted(missing):
    print('NOTE %s imports left-out module %s' % (name, skipped))
print('vendored %d modules into %s' % (len(mods), os.path.normpath(out)))
