# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these lines and every other credit in this file.
"""Clothing names (2026-12-05): the Clothing list shows the game's own name of each piece (engine/garment_names.json, from
Save Garage 1.50.0's engine/garmentnames.py, GPL-3.0, NotHGM; its 'game' and 'tested' names). DISPLAY ONLY: what is
written to a save must not depend on the names. Uses saves on this PC read only; nothing is written back or sent.
Run: python engine/test_garment_names.py"""
import hashlib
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

PASS, FAIL = [], []


def check(ok, name, detail=''):
    (PASS if ok else FAIL).append(name)
    if not ok:
        print('FAIL', name, detail)


def saves():
    roots = [Path.home() / 'GTA6SaveEditor', Path.home() / 'Documents' / 'GTA VI Saves']
    seen = set()
    for root in roots:
        for dp, _, fn in os.walk(root):
            if '.secrets' in dp:
                continue
            for f in fn:
                p = Path(dp) / f
                try:
                    if p.stat().st_size < 100000 or p.open('rb').read(4) != b'JSAV':
                        continue
                    b = p.read_bytes()
                except OSError:
                    continue
                h = hashlib.sha1(b).hexdigest()
                if h not in seen:
                    seen.add(h)
                    yield b


# 1. the file
raw = json.loads((HERE / 'garment_names.json').read_text(encoding='utf-8'))
names = raw.get('names') or {}
check('Save Garage' in raw.get('_about', '') and 'Display only' in raw.get('_about', ''), 'the file says where the names come from and that they are display only')
check(len(names) >= 3900, 'the file holds at least 3,900 names', len(names))
check(all(re.fullmatch(r'[0-9a-f]{8}', k) for k in names), 'every key is an item hash of 8 lowercase hex digits')
check(all(isinstance(v, str) and 0 < len(v) <= 80 and v == v.strip() and not re.search(r'[\x00-\x1f<>]', v) for v in names.values()),
      'every name is plain text of 1-80 characters (no control characters, no < or >)')
check(names.get('00663c84') == 'Plain Sports Socks (Black)' and names.get('0008a1ae') == 'Retro Zipped Windbreaker (Earthy Green)',
      'two known pieces carry the game\'s names')
g = money.garment_names()
check({k: v for k, v in g.items() if k} == names, 'money.garment_names() reads the file as it is')

# 2. coverage of the Clothing catalog (unlocks.json)
cat = money.unlocks()['wardrobe']
cover = {n: sum(1 for i, _ in cat[str(n)] if '%08x' % (i & 0xffffffff) in names) for n in (0, 1)}
check(cover[0] >= 2000 and cover[1] >= 1950, 'at least 2,000 of Lucia\'s and 1,950 of Jason\'s catalog pieces have a name', cover)

# 3. display only: only the list functions read the names
#    2026-12-11: and the share codes reader (sharecodes.py), which names the pieces of a pasted outfit code in its answer.
#    engine/test_share_codes.py (section A, 'piece names are display only') shows on the code itself that the kits, the
#    Outfit editor target and the picks are the same with no names and with other names.
for f, allowed in (('money.py', {'garment_names', 'wardrobe_list'}), ('neon_outfits.py', {'wardrobe_list', 'piece_name'}),     # piece_name (2026-12-11): the one look-up of the outfit cards and the log's words; who calls it: test_garment_families.py
                   ('sharecodes.py', {'_garment', '_outfit_info'})):
    src = (HERE / f).read_text(encoding='utf-8')
    fns, cur = set(), None
    for line in src.splitlines():
        m = re.match(r'def (\w+)\(', line)
        if m:
            cur = m.group(1)
        if 'garment_names' in line and not line.lstrip().startswith('#') and not re.match(r'_?GARMENT_NAMES\b|_GARMENT_NAMES = ', line):
            fns.add(cur)
    fns.discard(None)
    check(fns <= allowed, '%s: the names are read only in %s' % (f, ', '.join(sorted(allowed))), fns)
# (2.2.0: fig_left.py too: the words of a worn piece the 3D figure can't draw)
other = [p.name for p in HERE.glob('*.py') if p.name not in ('money.py', 'neon_outfits.py', 'sharecodes.py', 'fig_left.py') and not p.name.startswith('test_')
         and 'garment_names' in p.read_text(encoding='utf-8', errors='replace')]
check(not other, 'no other engine module reads the names', other)

# 4. on saves: every piece has 'game'; Max writes the same bytes with or without the names
tried = 0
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
    for n in (0, 1):
        lst = money.wardrobe_list(b, n)
        check(len(lst) == len(cat[str(n)]) and all('game' in x for x in lst)
              and all(x['game'] == names.get('%08x' % (cat[str(n)][x['i']][0] & 0xffffffff)) for x in lst),
              'save %d character %d: every piece carries its game name (or None)' % (tried, n))
    ch = [{'src': 'wardrobe', 'inv': r['inv'], 'idx': 0, 'value': r['value'], 'newValue': r['max']} for r in lack]
    money._RNG = random.Random(77)
    with_names, _ = money.patch(b, ch)
    keep = dict(money._GARMENT_NAMES)
    money._GARMENT_NAMES.clear()
    money._GARMENT_NAMES.update({k: 'X' * 9 for k in names}, **{'': ''})
    try:
        money._RNG = random.Random(77)
        other_names, _ = money.patch(b, ch)
        poisoned = money.wardrobe_list(b, 0)
    finally:
        money._GARMENT_NAMES.clear()
        money._GARMENT_NAMES.update(keep)
    check(with_names == other_names, 'save %d: "All clothing" writes the same bytes whatever the names say' % tried)
    check(any(x['game'] == 'X' * 9 for x in poisoned), 'save %d: (the swap took effect on the list)' % tried)
check(tried >= 1, 'at least 1 save on this PC with clothes to add', tried)

# 5. a missing file: no names, the list still works
keep = dict(money._GARMENT_NAMES)
money._GARMENT_NAMES.clear()
real = os.path.join
try:
    os.path.join = lambda *a: real(*a).replace('garment_names.json', 'garment_names.missing.json')
    empty = {k: v for k, v in money.garment_names().items() if k}
finally:
    os.path.join = real
    money._GARMENT_NAMES.clear()
    money._GARMENT_NAMES.update(keep)
check(empty == {}, 'a missing names file gives no names (no error)')

# 6. the build carries the file, the credit names it, the page escapes it
ps = (ROOT / 'update_app.ps1').read_text(encoding='utf-8-sig')
cb = (ROOT / 'tools' / 'compare_build.py').read_text(encoding='utf-8')
check(r"'engine\garment_names.json;engine'" in ps and "'engine/garment_names.json'" in cb,
      'update_app.ps1 bundles engine/garment_names.json and compare_build.py checks it')
notice = (ROOT / 'NOTICE.md').read_text(encoding='utf-8')
check('engine/garment_names.json' in notice and 'garmentnames.py' in notice and 'Save Garage' in notice,
      'NOTICE.md credits Save Garage for the names')
js = (ROOT / 'ui' / 'app.js').read_text(encoding='utf-8')
# 2026-12-11 the Clothes page: the card has the garment's name (the game name when it is one piece), its colours panel a line
# for every piece (the colour by name, else the piece text); each of them escaped, and the spoken name too
check("const pieceText = x => x.game ? String(x.game)" in js and "esc(tv(x.owned ? 'wardHave' : 'wardAdd',{name,piece}))" in js
      and "f.name = named ? named.famName : f.pieces.length === 1 && a.game ? String(a.game) :" in js and '<b class="bx-name">${clothesName(f.name)}</b>' in js and 'const clothesName = s => esc(s)' in js
      and '<b>${esc(colourText(x))}</b>' in js and "x.colour != null ? tv('wdColour',{n:x.colour}) : pieceText(x)" in js
      and "pieceBox(n, f.name, x, 'wq')" in js and 'const piece = x.fam ? colourText(x) : pieceText(x)' in js,
      'the page shows the game name as the piece text, escaped')
check('...r.pieces.map(x=>x.game).filter(Boolean)]' in js, 'the search finds a row by the game names of its pieces')

print('%d passed, %d failed' % (len(PASS), len(FAIL)))
sys.exit(1 if FAIL else 0)
