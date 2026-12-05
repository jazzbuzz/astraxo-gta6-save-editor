"""Story clothes (2026-12-05 audit): "All clothing" and the tiers leave out the 184 garments the story hands out
(money.STORY_GARMENTS, from Save Garage's catalogue; owning one early can stop Bird in the Hand's wardrobe step), unless
the character already owns it. Pieces picked by hand in the Unlocks panel still go in. Uses saves on this PC read only;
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
check(len(money.STORY_GARMENTS) == 184, 'the list holds the 184 story garments')
check(len(story_in_cat[0]) == 68 and len(story_in_cat[1]) == 86, 'the catalog holds 68 of them for Lucia, 86 for Jason',
      {n: len(v) for n, v in story_in_cat.items()})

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
        not_owned_story = sum(1 for i, _ in story_in_cat[r['inv']] if i not in have)
        check(r['max'] == len(cat[str(r['inv'])]) - not_owned_story,
              'save %d %s: the row counts every piece but the story ones not owned yet' % (tried, r['name']))
    # Max on both rows (what "All clothing" sends)
    ch = [{'src': 'wardrobe', 'inv': r['inv'], 'idx': 0, 'value': r['value'], 'newValue': r['max']} for r in lack]
    out, _log = money.patch(b, ch)
    for r in lack:
        before, after = owned(b, r['inv']), owned(out, r['inv'])
        added = after - before
        check(added and not any((i & 0xffffffff) in money.STORY_GARMENTS for i in added),
              'save %d %s: Max adds clothes, none of them story clothes' % (tried, r['name']), len(added))
        r2 = next(i for i in money.scan(out)['items'] if i['kind'] == 'wardrobe' and i['inv'] == r['inv'])
        check(r2['value'] == r2['max'], 'save %d %s: after Max the row is full' % (tried, r['name']), (r2['value'], r2['max']))
    # a tier (a part of the missing pieces) adds no story clothes either
    r = lack[0]
    out, _ = money.patch(b, [{'src': 'wardrobe', 'inv': r['inv'], 'idx': 0, 'value': r['value'], 'newValue': r['value'] + 5}])
    added = owned(out, r['inv']) - owned(b, r['inv'])
    check(len(added) == min(5, r['max'] - r['value']) and not any((i & 0xffffffff) in money.STORY_GARMENTS for i in added),
          'save %d: a part (5 more) adds 5, no story clothes' % tried, len(added))
    # a story piece picked by hand still goes in
    have = owned(b, r['inv'])
    k = next((k for k, (i, _) in enumerate(cat[str(r['inv'])]) if (i & 0xffffffff) in money.STORY_GARMENTS and i not in have), None)
    if k is not None:
        out, _ = money.patch(b, [{'src': 'wardrobe', 'inv': r['inv'], 'idx': 0, 'value': r['value'], 'newValue': r['value'] + 1,
                                  'pick': [k]}])
        added = owned(out, r['inv']) - have
        check(added == {cat[str(r['inv'])][k][0]}, 'save %d: a story piece picked by hand is still added' % tried, len(added))
check(tried >= 2, 'at least 2 saves on this PC with clothes to add', tried)

print('%d passed, %d failed' % (len(PASS), len(FAIL)))
sys.exit(1 if FAIL else 0)
