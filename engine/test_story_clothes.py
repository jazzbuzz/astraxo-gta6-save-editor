# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these lines and every other credit in this file.
"""Story clothes (2026-12-05 audit; Save Garage 1.52.0 refresh on 2026-12-10): "All clothing" and the tiers leave out the
191 garments the story hands out or sells once (money.STORY_GARMENTS, from Save Garage's catalogue, with its 47 story
weapon kits: 238 ids; owning one early can stop Bird in the Hand's wardrobe step, the Mud Club race, or Thrillbillies,
which asks you to buy an outfit at the Mud Club merch stall) and the 26 luxury watches gang hideouts hand out
(money.LUXURY_WATCHES), unless the character already owns it. Pieces picked by hand in the Unlocks panel still go in.
2026-12-10: the 44 garments of the Mud Club merch stall and Jason's Blue Surgeon Gloves were missing (the list was Save
Garage 1.50.0's) and "All clothing" added 42 of the stall's pieces: a softlock Whiteshark reported with the 44 ids
(STALL below). Uses saves on this PC read only; nothing is written back, nothing is sent anywhere.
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


def saves(roots=None):
    roots = roots or [Path.home() / 'GTA6SaveEditor', Path.home() / 'Documents' / 'GTA VI Saves']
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
# The Mud Club merch stall in Thrillbillies: the 44 ids Whiteshark sent on 2026-12-10 ("exclude all, they are softlocks")
STALL = {int(h, 16) for h in """
    03a335c5 0894970c 26f77cef 31d5a7e2 33c695c7 342b975b 349c8d36 37327447 434e35a0 4665b0c8 5028444d 5090d025 5871bdc2
    62ae0a73 6413ce09 65540ede 6ec63d37 70bbc12e 7f18c348 8126e940 84054c40 87421b52 87ddef72 8d88af91 916767e5 91e0d92f
    9319ea69 94af362c 96178be5 a76cb8ab b5efd5b1 bdfd1079 c019b5a0 c0eac5b3 c4d5737c d4ffd87f d7af164b d9dae922 e055d3ce
    ea653bb7 f03ef4fc f0ec9058 f5f852dd fc7c62c9""".split()}
GLOVES = 0x8c8642bf                              # Jason's Blue Surgeon Gloves (Fresh Evidence; Save Garage 1.51.0)
check(len(money.STORY_GARMENTS) == 238 and MUD_CLUB_AND_CAP <= money.STORY_GARMENTS,
      'the list holds the 238 story ids (191 garments, 47 weapon kits), the 8 Mud Club race pieces and the Cellerica cap among them')
check(len(STALL) == 44 and STALL <= money.STORY_GARMENTS and GLOVES in money.STORY_GARMENTS,
      'the 44 Mud Club merch stall garments (the softlock ids) and the Blue Surgeon Gloves are story pieces',
      sorted('%08x' % i for i in STALL - money.STORY_GARMENTS))
check(len(money.LUXURY_WATCHES) == 26 and not money.LUXURY_WATCHES & money.STORY_GARMENTS, 'the 26 luxury watches, none a story piece')
check(len(story_in_cat[0]) == 93 and len(story_in_cat[1]) == 112, 'the catalog holds 93 story pieces for Lucia, 112 for Jason',
      {n: len(v) for n, v in story_in_cat.items()})
stall_in_cat = {n: {i & 0xffffffff for i, _ in cat.get(str(n), [])} & STALL for n in (0, 1)}
check(len(stall_in_cat[0]) == 22 and len(stall_in_cat[1]) == 20, 'the catalog holds 22 stall pieces for Lucia, 20 for Jason '
      '(the 42 "All clothing" added before this fix)', {n: len(v) for n, v in stall_in_cat.items()})
check(len(watch_in_cat[0]) == 10 and len(watch_in_cat[1]) == 8, 'the catalog holds 10 luxury watches for Lucia, 8 for Jason',
      {n: len(v) for n, v in watch_in_cat.items()})
# the lists match Save Garage's catalogue (tags 'story' and 'watch'): the copy the editor ships (engine/sgx, Save Garage
# 1.52.0), always; and the copy on this PC's Desktop when there is one (an older one, 1.50.0: its tags are all in ours)
import re  # noqa: E402


def _sg_tags(path):
    src = path.read_text(encoding='utf-8')
    return [(int(m.group(1), 16), m.group(2)) for m in re.finditer(r'\{"id":"([0-9a-f]{8})"[^\n]*?"tg":\[([^\]]*)\]', src)]


_tags = _sg_tags(HERE / 'sgx' / 'itemcatalog.py')
check(len(_tags) > 4000 and {i for i, t in _tags if '"story"' in t} == money.STORY_GARMENTS,
      "STORY_GARMENTS = the story tags of the Save Garage copy the editor ships (engine/sgx/itemcatalog.py)")
check({i for i, t in _tags if '"watch"' in t} == money.LUXURY_WATCHES,
      "LUXURY_WATCHES = the watch tags of the Save Garage copy the editor ships")
_sg = Path.home() / 'Desktop' / 'save-garage-main' / 'engine' / 'itemcatalog.py'
if _sg.exists():
    _old = _sg_tags(_sg)
    check(len(_old) > 4000 and {i for i, t in _old if '"story"' in t} <= money.STORY_GARMENTS,
          "every story tag of the Save Garage copy on this PC is in STORY_GARMENTS")
    check({i for i, t in _old if '"watch"' in t} == money.LUXURY_WATCHES, "LUXURY_WATCHES = Save Garage's watch tags (the copy on this PC)")

from sgx import player as _sgp, itemcatalog as _sgcat  # noqa: E402
_SG_KIND = {int(e['id'], 16): e['k'] for e in _sgcat.ITEMS}
from sgx import items as _sgitems  # noqa: E402
_SG_VESTS = {x & 0xffffffff for x in _sgitems.VEST_GARMENTS}             # 2026-12-18: ONE VEST ROW (Save Garage 1.64.0)
_VEST_SLOT = _sgitems.VEST_WORN_SLOT & 0xffffffff


def _sec_text(b, h):
    e, s_, *_ = money._load(b)
    return s_[money._sec(e, h)]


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
        # 1.2.5 (Save Garage 1.58.0 by NotHGM, WORN NOW): and the garments of the outfit worn now not owned yet, read here
        # on their own (Save Garage's player._active_outfit_kits and its catalogue's kind 'clothing')
        _lt = _sec_text(b, 0x9653b39d)
        _r = _sgp._active_outfit_kits(_lt, ('lucia', 'jason')[r['inv']])
        _worn = {h & 0xffffffff for h in (_r[2] if _r else ()) if h is not None}
        not_owned_worn = sum(1 for i, _ in cat[str(r['inv'])] if i not in have and (i & 0xffffffff) not in HELD
                             and (i & 0xffffffff) in _worn and _SG_KIND.get(i & 0xffffffff) == 'clothing')
        # 2026-12-18 (Save Garage 1.64.0 by NotHGM, ONE VEST ROW): and the body armour vests not owned, read here by Save
        # Garage's own list (items.VEST_GARMENTS at slotid_wardrobe_armor_torso)
        not_owned_vest = sum(1 for i, s in cat[str(r['inv'])] if i not in have and (i & 0xffffffff) not in HELD
                             and not ((i & 0xffffffff) in _worn and _SG_KIND.get(i & 0xffffffff) == 'clothing')
                             and (i & 0xffffffff) in _SG_VESTS and s & 0xffffffff == _VEST_SLOT)
        check(r['max'] == len(cat[str(r['inv'])]) - not_owned_held - not_owned_worn - not_owned_vest,
              'save %d %s: the row counts every piece but the story ones, watches, pieces of the worn outfit and vests not owned yet'
              % (tried, r['name']), (r['max'], len(cat[str(r['inv'])]), not_owned_held, not_owned_worn))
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
    # a story piece picked by hand still goes in (2026-12-10: one that is not a Mud Club stall piece, which stays locked on
    # a save before Thrillbillies: see the stall checks below)
    have = owned(b, r['inv'])
    k = next((k for k, (i, _) in enumerate(cat[str(r['inv'])]) if (i & 0xffffffff) in money.STORY_GARMENTS - STALL and i not in have), None)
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

# 2026-12-10 (the owner's yes): the Mud Club merch stall pieces stay locked until Thrillbillies is done. On a save without
# the Thrillbillies record (or whose records cannot be read) a hand pick of one the character does not own is refused
# (stall_locked), the whole change with it, nothing written; one it owns changes nothing; after Thrillbillies it is added
# as before. The rows (money.wardrobe_list, neon_outfits.wardrobe_list) carry locked: 'thrillbillies' on exactly those
# pieces, before the mission only. Saves: Documents\GTA VI Saves only, read into memory.
import save_doctor  # noqa: E402
import neon_outfits  # noqa: E402
M32 = 0xffffffff
THRILL = save_doctor.MISSION['thrillbillies'][0]
STALL_OF = save_doctor.SET['stall']
check(STALL_OF[0] | STALL_OF[1] == STALL and not STALL_OF[0] & STALL_OF[1], "save_doctor's stall set: the 44 ids (23 Lucia, 21 Jason)")


def mission_done(b):
    ents, secs = money._load(b)[:2]
    d = save_doctor._done_ids(ents, secs)
    return None if d is None else THRILL in d


def refused(fn, *a):
    try:
        fn(*a)
    except money.SaveError as e:
        return str(e)
    return None


def wrow(b, n):
    return next((i for i in money.scan(b)['items'] if i['kind'] == 'wardrobe' and i['inv'] == n), None)


def pick(b, n, ks):
    r = wrow(b, n)
    return [{'src': 'wardrobe', 'inv': n, 'idx': 0, 'value': r['value'], 'newValue': min(r['max'], r['value'] + len(ks)), 'pick': list(ks)}]


def rows_flag_ok(b, n, want_locked):
    """money's and neon_outfits' rows: locked == 'thrillbillies' exactly on the stall pieces not owned (want_locked), else on none."""
    a, z = money.wardrobe_list(b, n), neon_outfits.wardrobe_list(b, n)
    exp_a = [want_locked and (cat[str(n)][x['i']][0] & M32) in STALL_OF[n] and not x['owned'] for x in a]
    exp_z = [want_locked and int(x['item'], 16) in STALL_OF[n] and not x['owned'] for x in z]
    return ([x.get('locked') == 'thrillbillies' for x in a] == exp_a and [x.get('locked') == 'thrillbillies' for x in z] == exp_z
            and all(x.get('locked') in (None, 'thrillbillies') for x in a + z), sum(exp_a), sum(exp_z))


stats = dict(pre=0, post=0, owned=0, garment=0, unread=0, gpatch=0, typed=0, wear=0, typed_post=0)
check(money.STALL_GARMENTS == {0: STALL_OF[0], 1: STALL_OF[1]} and len(STALL_OF[0]) == 23 and len(STALL_OF[1]) == 21,
      "one list: save_doctor's stall set is money.STALL_GARMENTS (23 Lucia, 21 Jason)")
# 2026-12-10 (review): the same through money.patch, as the page sends it: an extra-garment pick, a typed code and "Wear it
# now". POL opens the garment and outfit rows; TYPED = the stall pieces that are in no clothes list (only a typed code
# reaches them; today Jason's 7f18c348), SLOT = a slot a typed code may name.
POL = {'garments': True, 'presets': True}
TYPED = sorted(STALL - {g['item'] for n in (0, 1) for g in neon_outfits.garment_catalog(n)})
SLOT = neon_outfits.custom_slots()[0]['slot']
check(len(TYPED) >= 1, 'at least one stall piece is in no clothes list, so the typed-code path is tested', ['%08x' % i for i in TYPED])


def nrow(b, kind, n):
    return next((i for i in money.scan(b, POL)['items'] if i['kind'] == kind and i['inv'] == n), None)
for b in saves([Path.home() / 'Documents' / 'GTA VI Saves']):
    if stats['pre'] >= 3 and stats['post'] >= 3 and stats['owned'] >= 1 and stats['garment'] >= 1:
        break
    try:
        done = mission_done(b)
        rows = [wrow(b, n) for n in (0, 1)]
    except money.SaveError:
        continue
    if done is None or None in rows:
        continue
    for n in (0, 1):
        r, have = rows[n], owned(b, n)
        free = [k for k, (i, _) in enumerate(cat[str(n)]) if (i & M32) in STALL_OF[n] and i not in have]
        mine = [k for k, (i, _) in enumerate(cat[str(n)]) if (i & M32) in STALL_OF[n] and i in have]
        if r['value'] >= r['max'] or not free:
            continue
        who = '%s %s' % ('before Thrillbillies:' if not done else 'after Thrillbillies:', ('Lucia', 'Jason')[n])
        if not done and stats['pre'] < 3:
            stats['pre'] += 1
            sha = hashlib.sha1(b).hexdigest()
            plain = next(k for k, (i, _) in enumerate(cat[str(n)]) if (i & M32) not in HELD and i not in have)
            code = refused(money.patch, b, pick(b, n, [plain, free[0]]))
            check(code == 'stall_locked' and hashlib.sha1(b).hexdigest() == sha,
                  '%s %d: a stall piece picked by hand (with a plain piece) is refused: stall_locked, nothing written' % (who, stats['pre']), code)
            ok, na, nz = rows_flag_ok(b, n, True)
            check(ok and na == len(free) and nz >= na, '%s %d: the rows carry locked on the %d stall pieces not owned, on no other' % (who, stats['pre'], na), (na, nz))
            k2 = next((k for k, (i, _) in enumerate(cat[str(n)]) if (i & M32) in money.STORY_GARMENTS - STALL and i not in have), None)
            if k2 is not None:
                out, _ = money.patch(b, pick(b, n, [k2]))
                check(owned(out, n) - have == {cat[str(n)][k2][0]}, '%s %d: a story piece that is not a stall piece is still added by hand' % (who, stats['pre']))
            if mine:
                stats['owned'] += 1
                out, _ = money.patch(b, pick(b, n, [mine[0]]))
                check(owned(out, n) == have, '%s %d: a stall piece the character owns already: no refusal, no change' % (who, stats['pre']))
            if n == 0:                               # the one stall piece of Lucia's the garments.json extras hold
                ents, secs = money._load(b)[:2]
                g = next((x for x in neon_outfits.unlock_rows(ents, secs) if x['src'] == 'garment' and x['inv'] == 0), None)
                gi = next((x['i'] for x in neon_outfits.garment_catalog(0) if x['item'] in STALL_OF[0] and x['src'] == 'neon'), None)
                if g is not None and gi is not None and neon_outfits.garment_catalog(0)[gi]['item'] not in {i & M32 for i in have}:
                    stats['garment'] += 1
                    work, before = list(secs), list(secs)
                    code = refused(neon_outfits.apply_changes, ents, work, [{'src': 'garment', 'inv': 0, 'idx': 0, 'value': g['value'],
                                                                           'newValue': g['value'] + 1, 'pick': [gi]}], [])
                    check(code == 'stall_locked' and work == before, '%s %d: the stall piece among the extra garments is refused too (garment pick)' % (who, stats['pre']), code)
            have32 = {i & M32 for i in have}
            g, pr = nrow(b, 'garments', n), nrow(b, 'presets', n)
            if g is not None:
                gi = next((x['i'] for x in neon_outfits.garment_catalog(n) if x['src'] == 'neon' and x['item'] in STALL_OF[n] and x['item'] not in have32), None)
                if gi is not None:
                    stats['gpatch'] += 1
                    code = refused(money.patch, b, [dict(src='garment', inv=n, idx=0, value=g['value'], newValue=g['value'] + 1, pick=[gi])], POL)
                    check(code == 'stall_locked' and hashlib.sha1(b).hexdigest() == sha,
                          '%s %d: money.patch refuses the extra-garment stall pick too' % (who, stats['pre']), code)
                for it in TYPED[:1]:
                    stats['typed'] += 1
                    code = refused(money.patch, b, [dict(src='garment', inv=n, idx=0, value=g['value'], newValue=g['value'] + 1, custom=[['%08x' % it, SLOT]])], POL)
                    check(code == 'stall_locked' and hashlib.sha1(b).hexdigest() == sha,
                          '%s %d: the typed code %08x (a stall piece of %s, in no clothes list) is refused' % (who, stats['pre'], it, 'this character' if it in STALL_OF[n] else 'the other character'), code)
            worn = next((x['item'] for x in neon_outfits.garment_catalog(n) if x['item'] in STALL_OF[n] and x['item'] not in have32), None)
            if pr is not None and worn is not None:
                stats['wear'] += 1
                # both counts the page can send with a worn piece (it edits the worn outfit, or puts a new one): the engine
                # before this check wrote one of the two
                code = [refused(money.patch, b, [dict(src='preset', inv=n, idx=0, value=pr['value'], newValue=pr['value'] + extra, pieces=['%08x' % worn])], POL)
                        for extra in (0, 1)]
                check(code == ['stall_locked', 'stall_locked'] and hashlib.sha1(b).hexdigest() == sha,
                      '%s %d: "Wear it now" on a stall piece the character does not own is refused' % (who, stats['pre']), code)
        elif done and stats['post'] < 3:
            stats['post'] += 1
            out, _ = money.patch(b, pick(b, n, [free[0]]))
            check(owned(out, n) - have == {cat[str(n)][free[0]][0]}, '%s %d: after Thrillbillies a stall piece picked by hand is added' % (who, stats['post']))
            ok, na, nz = rows_flag_ok(b, n, False)
            check(ok and na == nz == 0, '%s %d: after Thrillbillies no row carries locked' % (who, stats['post']))
            pr = nrow(b, 'presets', n)
            worn = next((x['item'] for x in neon_outfits.garment_catalog(n) if x['item'] in STALL_OF[n] and x['item'] not in {i & M32 for i in have}), None)
            if pr is not None and worn is not None:
                code = [refused(money.patch, b, [dict(src='preset', inv=n, idx=0, value=pr['value'], newValue=pr['value'] + extra, pieces=['%08x' % worn])], POL)
                        for extra in (0, 1)]
                check('stall_locked' not in code and None in code,
                      '%s %d: after Thrillbillies "Wear it now" on a stall piece is written, as before' % (who, stats['post']), code)
            if not stats['unread']:
                ents, secs = money._load(b)[:2]
                blind = [[0x0bad0bad] + e[1:] if e[0] == save_doctor.SEC_DONE else e for e in ents]
                stats['unread'] += 1
                check(money.stall_lock(ents, secs) == {} and money.stall_lock(blind, secs) == {0: STALL_OF[0], 1: STALL_OF[1]}
                      and refused(money.stall_refuse, blind, secs, n, [cat[str(n)][free[0]][0]]) == 'stall_locked'
                      and refused(money.stall_refuse, ents, secs, n, [cat[str(n)][free[0]][0]]) is None,
                      'records that cannot be read (no completion section): the stall stays locked, as before Thrillbillies')
check(stats['pre'] >= 2 and stats['post'] >= 2 and stats['owned'] >= 1 and stats['garment'] >= 1 and stats['unread'] == 1,
      'stall lock: at least 2 saves before and 2 after Thrillbillies, one owning a stall piece, one garment pick, the unread case', stats)
# after Thrillbillies a typed stall code is added, as before (the first such save where the character does not own it)
for b in saves([Path.home() / 'Documents' / 'GTA VI Saves']):
    try:
        if mission_done(b) is not True:
            continue
        who_n = next((n for n in (1, 0) if TYPED and TYPED[0] in STALL_OF[n]), None)
        g = None if who_n is None else nrow(b, 'garments', who_n)
    except money.SaveError:
        continue
    if g is None or TYPED[0] in {i & M32 for i in owned(b, who_n)}:
        continue
    stats['typed_post'] += 1
    out, _ = money.patch(b, [dict(src='garment', inv=who_n, idx=0, value=g['value'], newValue=g['value'] + 1, custom=[['%08x' % TYPED[0], SLOT]])], POL)
    check(TYPED[0] in {i & M32 for i in owned(out, who_n)}, 'after Thrillbillies: the typed code %08x is added, as before' % TYPED[0])
    break
check(stats['gpatch'] >= 1 and stats['typed'] >= 1 and stats['wear'] >= 1 and stats['typed_post'] == 1,
      'stall lock through money.patch: an extra-garment pick, a typed code and "Wear it now" before Thrillbillies, a typed code after', stats)

print('%d passed, %d failed' % (len(PASS), len(FAIL)))
sys.exit(1 if FAIL else 0)
