# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these lines and every other credit in this file.
"""Garment families and colours (2026-12-10): engine/neon/garment_families.json (from Save Garage 1.56.0, GPL-3.0, NotHGM;
tools/sg_families_extract.py) tells the Clothing page which pieces are one garment in several colours. DISPLAY ONLY: no
choice, check or write may depend on it. Uses saves on this PC read only; nothing is written back or sent.
Run: python engine/test_garment_families.py"""
import ast
import json
import os
import random
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
import money  # noqa: E402
import neon_outfits as N  # noqa: E402

PASS, FAIL = [], []
NEW = ('fam', 'famName', 'colourName', 'rgb', 'est')


def check(ok, name, detail=''):
    (PASS if ok else FAIL).append(name)
    if not ok:
        print('FAIL', name, str(detail)[:400])


# 1. the file
path = HERE / 'neon' / 'garment_families.json'
raw = json.loads(path.read_text(encoding='utf-8'))
meta = json.dumps(raw['_meta'])
check('NotHGM' in meta and 'GPL-3.0' in meta and 'Save Garage' in meta, 'the file says its source and licence', meta)
check(len(raw['items']) >= 4600 and len(raw['families']) >= 2000, 'at least 4,600 clothes in 2,000 families', (len(raw['items']), len(raw['families'])))
check(all(re.fullmatch('[0-9a-f]{8}', h) and len(v) == 4 and 0 <= v[0] < len(raw['families'])
          and (v[2] is None or re.fullmatch('#[0-9a-f]{6}', v[2])) for h, v in raw['items'].items()), 'every entry has the one shape')
text = [x for f in raw['families'] for x in f if x] + [v[1] for v in raw['items'].values() if v[1]] + list(raw['names'].values())
check(all(isinstance(x, str) and 0 < len(x) <= 90 and not re.search(r'[\x00-\x1f<>]', x) for x in text), 'every text is plain (no control characters, no < or >)')
check(len(N.families()['items']) == len(raw['items']), 'the engine reads every entry')

# 2. fields only where the hash matches
h = next(h for h, v in raw['items'].items() if v[1] and v[2])
f = N.family_fields(int(h, 16))
check(tuple(f) == NEW and f['colourName'] == raw['items'][h][1] and f['rgb'] == raw['items'][h][2], 'a known piece gets family, colour name and rgb', f)
free = next(x for x in range(1, 99) if '%08x' % x not in raw['items'])
check(N.family_fields(free) == {}, 'an unknown hash gets nothing (no guessed colour)')

# 3. a damaged or missing file: no families, no error
keep, real = dict(N._FAMS), N._neon_dir
try:
    N._FAMS.clear()
    N._neon_dir = lambda: str(HERE / 'no-such-folder')
    check(N.families()['items'] == {} and N.family_fields(int(h, 16)) == {}, 'a missing file gives no families (no error)')
finally:
    N._neon_dir = real
    N._FAMS.clear()
    N._FAMS.update(keep)

# 4. only the list functions read it
tree = ast.parse((HERE / 'neon_outfits.py').read_text(encoding='utf-8'))
uses = {fn.name: {n.func.id for n in ast.walk(fn) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)} for fn in tree.body if isinstance(fn, ast.FunctionDef)}
who = lambda name: {k for k, v in uses.items() if name in v}  # noqa: E731
# 2026-12-11: a piece's name is looked up in one place now (piece_name): for the lists, and for the words of the log
# 2026-12-12 (final join of 0.9.4): a blocked ready outfit's sentence names its pieces too (_block's 'text'); the check
# below the next one proves that the names change only those words
check(who('families') <= {'family_fields', 'piece_name', '_named_list'} and who('family_fields') == {'wardrobe_list'}
      and who('piece_name') <= {'look_of', '_look_fields', 'named_say', '_block'} and who('_look_fields') <= {'_named_list'} and not who('named_say'),
      'families are read by the list functions only (and the log\'s words)', (who('families'), who('family_fields'), who('piece_name'), who('_look_fields'), who('named_say')))
real_name, two = N.piece_name, [int(h, 16), free]
try:
    blocked = [N._block(c, two, {'name': 'An outfit'}, 'item_limit') for c in ('story_pieces', 'sg_refused')]
    N.piece_name = lambda k: 'Another name'  # noqa: E731
    renamed = [N._block(c, two, {'name': 'An outfit'}, 'item_limit') for c in ('story_pieces', 'sg_refused')]
finally:
    N.piece_name = real_name
check(all(set(a) == set(b) == {'code', 'pieces', 'text'} and (a['code'], a['pieces']) == (b['code'], b['pieces'])
          and a['text'] != b['text'] and 'Another name' in b['text'] for a, b in zip(blocked, renamed)),
      'a blocked outfit: the pieces\' names change only its sentence (text), never its code or pieces', (blocked, renamed))
check(who('look_of') <= {'outfit_list', '_named_list'}, 'look_of is called by the list functions only', who('look_of'))
check(not [p.name for p in HERE.glob('*.py') if not p.name.startswith('test_') and p.name != 'neon_outfits.py' and 'garment_families' in p.read_text(encoding='utf-8', errors='replace')],
      'no other engine module reads the file')


# 5. saves on this PC: nothing but the five fields changed in the list; "All clothing" writes the same bytes without the table
def saves():
    seen = set()
    app = Path.home() / 'GTA6SaveEditor'          # only its folders that hold saves, never the folder itself (config.json is there)
    for root in (app / 'consoles', app / 'swaplib', app / 'community', Path.home() / 'Documents' / 'GTA VI Saves'):
        files = []
        for dp, dirs, fn in os.walk(root):
            dirs[:] = sorted(d for d in dirs if d != '.secrets')       # not even looked into
            files += [Path(dp) / f for f in sorted(fn) if f != 'config.json']
        for p in files:
            if p.stat().st_size < 100000:
                continue
            with p.open('rb') as fh:
                if fh.read(4) != b'JSAV':
                    continue
            b = p.read_bytes()
            if hash(b) not in seen:
                seen.add(hash(b))
                yield b


tried = 0
cover = {}
for b in saves():
    if tried >= 2:
        break
    try:
        info = money.scan(b)
    except money.SaveError:
        continue
    rows = [i for i in info['items'] if i['kind'] == 'wardrobe']
    lack = [r for r in rows if r['value'] < r['max']]
    if len(rows) != 2 or not lack:
        continue
    tried += 1
    ch = [{'src': 'wardrobe', 'inv': r['inv'], 'idx': 0, 'value': r['value'], 'newValue': r['max']} for r in lack]

    def run():
        money._RNG = random.Random(77)
        out, _ = money.patch(b, ch)
        return [N.wardrobe_list(b, n) for n in (0, 1)], out
    full, out1 = run()
    keep = dict(N._FAMS)
    try:
        N._FAMS.clear()
        N._FAMS.update(items={}, missions=frozenset(), names={})
        bare, out2 = run()
    finally:
        N._FAMS.clear()
        N._FAMS.update(keep)
    check(out1 == out2, 'save %d: "All clothing" writes the same bytes with and without the families' % tried)
    for n in (0, 1):
        L = full[n]['items'] if isinstance(full[n], dict) else full[n]
        B = bare[n]['items'] if isinstance(bare[n], dict) else bare[n]
        check([{k: v for k, v in x.items() if k not in NEW} for x in L] == [{k: v for k, v in x.items() if k not in NEW} for x in B]
              and not any(k in x for x in B for k in NEW), 'save %d character %d: the list is the same but for the five fields' % (tried, n))
        cover[n] = (sum(1 for x in L if x.get('fam')), sum(1 for x in L if x.get('rgb')), len(L))
        check(cover[n][0] >= len(L) * .95, 'save %d character %d: at least 95%% of the clothes have a family' % (tried, n), cover[n])
check(tried >= 1, 'at least 1 save on this PC to try', tried)
print('pieces with a family, with a colour, all: Lucia %s, Jason %s' % (cover.get(0), cover.get(1)))

# 6. build and credit
ps, cb = (ROOT / 'update_app.ps1').read_text(encoding='utf-8-sig'), (ROOT / 'tools' / 'compare_build.py').read_text(encoding='utf-8')
check(r"'engine\neon\garment_families.json;engine\neon'" in ps and "'garment_families.json'" in cb and "'--hidden-import', 'sgpics'" in ps and "'sgpics'" in cb,
      'the build carries garment_families.json and sgpics, and compare_build.py knows both')
notice = (ROOT / 'NOTICE.md').read_text(encoding='utf-8')
check('garment_families.json' in notice and 'sg_families_extract.py' in notice and 'Onest-OFL.txt' in notice and 'sgpics.py' in notice, 'NOTICE.md names the data, the fonts and the pictures')

print('%d passed, %d failed' % (len(PASS), len(FAIL)))
sys.exit(1 if FAIL else 0)
