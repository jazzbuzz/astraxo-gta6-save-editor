"""Story clothes (2026-12-05 audit; Save Garage 1.50.0 refresh): "All clothing" and the tiers leave out the 193 garments
the story hands out (money.STORY_GARMENTS, from Save Garage's catalogue; owning one early can stop Bird in the Hand's
wardrobe step or the Mud Club race) and the 26 luxury watches gang hideouts hand out (money.LUXURY_WATCHES), unless the
character already owns it. Pieces picked by hand in the Unlocks panel still go in. Uses saves on this PC read only;
nothing is written back, nothing is sent anywhere.
Run: python engine/test_story_clothes.py"""
import hashlib
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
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


def owned(b, nth):
    ents, secs, *_ = money._load(b)
    inv = money._invs(secs[money._sec(ents, money.SEC_INV)])[nth]
    return money._wardrobe_owned(inv, money._wardrobe_root(inv))


cat = money.unlocks()['wardrobe']
story_in_cat = {n: [(i, s) for i, s in cat.get(str(n), []) if (i & 0xffffffff) in money.STORY_GARMENTS] for n in (0, 1)}
watch_in_cat = {n: [(i, s) for i, s in cat.get(str(n), []) if (i & 0xffffffff) in money.LUXURY_WATCHES] for n in (0, 1)}
HELD = money.STORY_GARMENTS | money.LUXURY_WATCHES
held_in_cat = {n: [(i, s) for i, s in cat.get(str(n), []) if (i & 0xffffffff) in HELD] for n in (0, 1)}
MUD_CLUB_AND_CAP = {0x2ee206ee, 0x3a8aaeef, 0x57091078, 0x6970846a, 0x8d2fbcf5, 0x9c4880c9, 0xac0c448a, 0xaec558f3, 0xf927f34a}
check(len(money.STORY_GARMENTS) == 193 and MUD_CLUB_AND_CAP <= money.STORY_GARMENTS,
      'the list holds the 193 story garments, the 8 Mud Club race pieces and the Cellerica cap among them')
check(len(money.LUXURY_WATCHES) == 26 and not money.LUXURY_WATCHES & money.STORY_GARMENTS, 'the 26 luxury watches, none a story piece')
check(len(story_in_cat[0]) == 71 and len(story_in_cat[1]) == 92, 'the catalog holds 71 story pieces for Lucia, 92 for Jason',
      {n: len(v) for n, v in story_in_cat.items()})
check(len(watch_in_cat[0]) == 10 and len(watch_in_cat[1]) == 8, 'the catalog holds 10 luxury watches for Lucia, 8 for Jason',
      {n: len(v) for n, v in watch_in_cat.items()})
# the lists match Save Garage's catalogue when its copy is on this PC (tags 'story' and 'watch')
_sg = Path.home() / 'Desktop' / 'save-garage-main' / 'engine' / 'itemcatalog.py'
if _sg.exists():
    import re
    _src = _sg.read_text(encoding='utf-8')
    _tags = [(int(m.group(1), 16), m.group(2)) for m in re.finditer(r'\{"id":"([0-9a-f]{8})"[^\n]*?"tg":\[([^\]]*)\]', _src)]
    check(len(_tags) > 4000 and {i for i, t in _tags if '"story"' in t} == money.STORY_GARMENTS, "STORY_GARMENTS = Save Garage's story tags")
    check({i for i, t in _tags if '"watch"' in t} == money.LUXURY_WATCHES, "LUXURY_WATCHES = Save Garage's watch tags")

tried = 0
for b in saves():
    if tried >= 4:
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
    for r in rows:
        have = owned(b, r['inv'])
        not_owned_held = sum(1 for i, _ in held_in_cat[r['inv']] if i not in have)
        check(r['max'] == len(cat[str(r['inv'])]) - not_owned_held,
              'save %d %s: the row counts every piece but the story ones and watches not owned yet' % (tried, r['name']))
    # Max on both rows (what "All clothing" sends)
    ch = [{'src': 'wardrobe', 'inv': r['inv'], 'idx': 0, 'value': r['value'], 'newValue': r['max']} for r in lack]
    out, _log = money.patch(b, ch)
    for r in lack:
        before, after = owned(b, r['inv']), owned(out, r['inv'])
        added = after - before
        check(added and not any((i & 0xffffffff) in HELD for i in added),
              'save %d %s: Max adds clothes, none of them story clothes or luxury watches' % (tried, r['name']), len(added))
        r2 = next(i for i in money.scan(out)['items'] if i['kind'] == 'wardrobe' and i['inv'] == r['inv'])
        check(r2['value'] == r2['max'], 'save %d %s: after Max the row is full' % (tried, r['name']), (r2['value'], r2['max']))
    # a tier (a part of the missing pieces) adds no story clothes either
    r = lack[0]
    out, _ = money.patch(b, [{'src': 'wardrobe', 'inv': r['inv'], 'idx': 0, 'value': r['value'], 'newValue': r['value'] + 5}])
    added = owned(out, r['inv']) - owned(b, r['inv'])
    check(len(added) == min(5, r['max'] - r['value']) and not any((i & 0xffffffff) in HELD for i in added),
          'save %d: a part (5 more) adds 5, no story clothes or watches' % tried, len(added))
    # a story piece picked by hand still goes in
    have = owned(b, r['inv'])
    k = next((k for k, (i, _) in enumerate(cat[str(r['inv'])]) if (i & 0xffffffff) in money.STORY_GARMENTS and i not in have), None)
    if k is not None:
        out, _ = money.patch(b, [{'src': 'wardrobe', 'inv': r['inv'], 'idx': 0, 'value': r['value'], 'newValue': r['value'] + 1,
                                  'pick': [k]}])
        added = owned(out, r['inv']) - have
        check(added == {cat[str(r['inv'])][k][0]}, 'save %d: a story piece picked by hand is still added' % tried, len(added))
    k = next((k for k, (i, _) in enumerate(cat[str(r['inv'])]) if (i & 0xffffffff) in money.LUXURY_WATCHES and i not in have), None)
    if k is not None:
        out, _ = money.patch(b, [{'src': 'wardrobe', 'inv': r['inv'], 'idx': 0, 'value': r['value'], 'newValue': r['value'] + 1,
                                  'pick': [k]}])
        added = owned(out, r['inv']) - have
        check(added == {cat[str(r['inv'])][k][0]}, 'save %d: a luxury watch picked by hand is still added' % tried, len(added))
check(tried >= 2, 'at least 2 saves on this PC with clothes to add', tried)

print('%d passed, %d failed' % (len(PASS), len(FAIL)))
sys.exit(1 if FAIL else 0)
