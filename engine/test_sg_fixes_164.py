# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these lines and every other credit in this file.
"""Fixes Save Garage (by NotHGM, GPL-3.0, https://github.com/NotHGM/save-garage) made up to 1.64.0 that the editor still
had (2026-12-18, branch f213-sg-fixes). Each part runs the editor's own write path on the real saves in
engine/testdata (copies, in memory; nothing is written to disk, nothing is sent anywhere) and checks what the save holds
after it. Every part failed on the editor of 2.1.1 before its fix (the counts are in the commit messages).

  V  One vest row (SG 15a79d3, 5b773fd): "All clothing" (no picks, and the page's picks), a category's Add all and picks
     never write a second body armour vest at slotid_wardrobe_armor_torso; a bought colour stays the one the save has.
  W  Worn now on every add (SG c656f43): a garment the outfit the character has on holds and the character does not own
     gets no row through picks either (1.2.5 guarded only the count of "All clothing").
  N  Boost crash (SG c85324a, 0173ad7): no new nitrous/KERS boost on the MTL Pumper (firetruk2) or the wheelchair: a Garage
     copy, a Car Studio pick or tune, the Car Editor, a share code or saved look, and Car upgrades.
  T  Trunks of Garage copies (SG 281e81b, d5cec50): every Garage copy of a model the game gives a trunk gets one trunk row;
     Save Doctor finds the copies an older version wrote without one, the Emerus too.
  P  Playtime (SG 4384676): the game counts each character's time in 32-bit milliseconds: at most 596 hours each.
  S  Magazine styles (SG f04a4d8): "All collectibles" unlocks the salon styles of the hair and make-up magazine groups it
     completes and leaves the 17 tattoo magazines for WAiNK (their tattoos can't be written), and the Completion tab
     offers SG's two repairs for saves marked before.
  C  Cards (SG 1f4deaa, 06b37d3): "All collectibles" leaves one player of each card set on the map (SG's CARD SETS plan),
     so a pickup can still complete the set (Don't Touch My Deck).
  H  Cheats (SG 4384676, challenges.apply_cheats): "Cheats unlocked: all 62" unlocks the cheats, not only their trackers.

Run: python -I -B -X utf8 engine/test_sg_fixes_164.py
config.json and .secrets folders are never opened: only engine/testdata is read."""
import json
import random
import struct
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import money  # noqa: E402
import neon_vehicles as nv  # noqa: E402

PASS, FAIL = [], []
M32 = 0xffffffff


def check(ok, name, detail=''):
    (PASS if ok else FAIL).append(name)
    if not ok:
        print('FAIL', name, str(detail)[:300], flush=True)


SAVES = sorted(p for p in (HERE / 'testdata').rglob('*.dat') if p.read_bytes()[:4] == b'JSAV')
DATA = {p.parent.name + '/' + p.stem: p.read_bytes() for p in SAVES}
print('saves:', len(DATA), flush=True)


def item(b, kind, inv=0, name=None):
    return next((x for x in money.scan(b)['items'] if x['kind'] == kind and x['inv'] == inv
                 and (name is None or x.get('name') == name)), None)


def patch(b, changes, seed=7):
    money._RNG = random.Random(seed)
    return money.patch(b, changes)


def inv_txt(b):
    ents, secs, *_ = money._load(b)
    return secs[money._sec(ents, money.SEC_INV)]


VEST_SLOT = money.joaat('slotid_wardrobe_armor_torso') & M32


def vest_rows(b, nth):
    """[(item hex, worn)] of character nth's wardrobe-list rows at the vest slot."""
    inv = money._invs(inv_txt(b))[nth]
    w = inv.get(money.K_WARD_LIST) or {}
    return [('%08x' % (i & M32), f) for i, s, f in zip(money._data(w.get(money.K_ITEM)), money._data(w.get(money.K_SLOT)),
                                                       money._data(w.get(money.K_FLAG))) if s & M32 == VEST_SLOT]


def owned_items(b, nth):
    inv = money._invs(inv_txt(b))[nth]
    root = money._wardrobe_root(inv)
    return {x & M32 for x in money._wardrobe_owned(inv, root)} if root is not None else set()


def log_has(log, what, key=None):
    return [x for x in log if isinstance(x, dict) and x.get('what') == what and (key is None or x.get(key))]


# ------------------------------------------------------------------------------------------------------------------- V
print('V  one vest row (SG 15a79d3, 5b773fd)', flush=True)
WARD = money.unlocks()['wardrobe']
VEST_IDX = {n: [k for k, (i, s) in enumerate(WARD[str(n)]) if s & M32 == VEST_SLOT] for n in (0, 1)}
check(len(VEST_IDX[0]) == 5 and len(VEST_IDX[1]) == 4, 'V0 the catalog holds 5 vest colours for Lucia, 4 for Jason', VEST_IDX)
n_v = 0
for name, b in DATA.items():
    ward = [w for w in (item(b, 'wardrobe', n) for n in (0, 1)) if w and w['max'] > w['value']]
    if not ward:
        continue
    n_v += 1
    before = {n: vest_rows(b, n) for n in (0, 1)}
    # V1 "All clothing" as the count (the rows raised to their max, no picks)
    out, log = patch(b, [dict(w, newValue=w['max']) for w in ward])
    for w in ward:
        n = w['inv']
        check(vest_rows(out, n) == before[n], 'V1 %s %s: "All clothing" leaves the vest rows as the save has them'
              % (name, 'LJ'[n]), (len(before[n]), len(vest_rows(out, n))))
    # V2 every vest colour picked with one other piece (a category's Add all of an older page, or picks by hand): one vest
    # row at most, and a character that has one keeps exactly it
    picks = []
    for w in ward:
        have = owned_items(b, w['inv'])
        other = next(k for k, (i, s) in enumerate(WARD[str(w['inv'])]) if i & M32 not in have and s & M32 != VEST_SLOT
                     and i & M32 not in money.STORY_GARMENTS and i & M32 not in money.LUXURY_WATCHES)
        picks.append(dict(w, newValue=w['value'] + 1, pick=VEST_IDX[w['inv']] + [other]))
    try:
        out, log = patch(b, picks)
    except money.SaveError as e:
        out, log = b, []
        check(False, 'V2 %s: the picks go through' % name, e)
    for w in ward:
        n = w['inv']
        got = vest_rows(out, n)
        if before[n]:
            check(got == before[n], 'V2 %s %s: a character with a vest keeps exactly its row(s), no new colour'
                  % (name, 'LJ'[n]), (before[n], got))
        else:
            check(len(got) == 1, 'V2 %s %s: a character without a vest gets one vest row, not %d'
                  % (name, 'LJ'[n], len(got)), got)
    check(bool(log_has(log, 'wardrobe', 'vestLeft')), 'V3 %s: the left-out colours are named in the log' % name)
check(n_v >= 15, 'V4 the saves with clothes to add were checked', n_v)
app_js = (HERE.parent / 'ui' / 'app.js').read_text('utf-8')
rules = app_js[app_js.index('function wardRules(n)'):app_js.index('const pieceOpen')]
check("'9fd13851'" in rules or 'VEST_SLOT' in rules, 'V5 the page: "Add all", "All clothing" and Max everything leave the vest slot out (wardRules bulk)')

# ------------------------------------------------------------------------------------------------------------------- W
print('W  worn now, every add (SG c656f43)', flush=True)
CLOTHING = money._sg_clothing()
n_w = 0
for name, b in DATA.items():
    ents, secs, *_ = money._load(b)
    worn = money.worn_kits(ents, secs)
    for n in (0, 1):
        w = item(b, 'wardrobe', n)
        if not w:
            continue
        have = owned_items(b, n)
        idx = [k for k, (i, s) in enumerate(WARD[str(n)]) if i & M32 in worn[n] and i & M32 in CLOTHING
               and i & M32 not in have]
        if not idx:
            continue
        n_w += 1
        free = next(k for k, (i, s) in enumerate(WARD[str(n)]) if i & M32 not in have and i & M32 not in worn[n]
                    and i & M32 not in money.STORY_GARMENTS and i & M32 not in money.LUXURY_WATCHES and s & M32 != VEST_SLOT)
        out, log = patch(b, [dict(w, newValue=min(w['max'], w['value'] + len(idx) + 1), pick=idx + [free])])
        got = owned_items(out, n)
        check(not {WARD[str(n)][k][0] & M32 for k in idx} & got,
              'W1 %s %s: the %d garments of the outfit worn now are not added by a pick' % (name, 'LJ'[n], len(idx)),
              ['%08x' % (WARD[str(n)][k][0] & M32) for k in idx if WARD[str(n)][k][0] & M32 in got])
        check(WARD[str(n)][free][0] & M32 in got, 'W2 %s %s: the other piece picked is added' % (name, 'LJ'[n]))
        check(bool(log_has(log, 'wardrobe', 'wornLeft')), 'W3 %s %s: the garments left out are named in the log' % (name, 'LJ'[n]))
check(n_w >= 2, 'W4 saves with such garments were checked (learn/save05 and save07 have them)', n_w)
check('x.worn' in rules, 'W5 the page: a category\'s Add all leaves out a garment of the outfit worn now (wardRules bulk)')

# ------------------------------------------------------------------------------------------------------------------- N
print('N  boost on the MTL Pumper and the wheelchair (SG c85324a, 0173ad7)', flush=True)
NITRO, KERS = 0x587b20f4, 0x1b6f6504
BOOST = {NITRO, KERS}
FT = money.joaat('firetruk2') & M32
CAR_IDX = {c['model']: k for k, c in enumerate(money.unlocks()['cars'])}


def new_records(b0, b1):
    _, s0, _, _, _, i0, v0 = nv._sections(b0)
    _, s1, _, _, _, i1, v1 = nv._sections(b1)
    old = {r['key'] for r in nv._state(s0[i0], s0[v0])['recs']}
    return [r for r in nv._state(s1[i1], s1[v1])['recs'] if r['key'] not in old]


n_n = 0
for name in ('learn/save06', 'vehicles/save05'):
    b = DATA[name]
    car = next(x for x in money.scan(b)['items'] if x['kind'] == 'car' and x['model'] == 'firetruk2')
    out, log = patch(b, [dict(car, newValue=1)])
    recs = [r for r in new_records(b, out) if r['model'] == FT]
    n_n += 1
    check(len(recs) == 1 and not BOOST & set(nv._parts_of(recs[0]['blob']) or ()),
          'N1 %s: a Garage copy of the MTL Pumper is written without the nitrous its donor record holds' % name,
          [('%08x' % w) for r in recs for w in nv._parts_of(r['blob']) or () if w in BOOST])
for w in BOOST:
    e = nv.pick_entry('firetruk2|m=%08x' % w)
    check(e is None or e.get('refused'), 'N2 the Car Studio refuses a %s boost on a new MTL Pumper' % ('nitrous' if w == NITRO else 'KERS'))
    e = nv.pick_entry('firetruk2|f=%08x' % w)
    check(e is None or e.get('refused'), 'N3 the Car Editor refuses a %s boost on a new MTL Pumper' % ('nitrous' if w == NITRO else 'KERS'))
for mid in ('firetruk2', 'wheelchair'):
    check('boost' not in nv._studio_slots(mid), 'N4 the Car Studio offers no boost slot for %s' % mid, sorted(nv._studio_slots(mid)))
pumper = nv.catalog_data()['offer']['firetruk2']['build']['parts']
check(nv._tuned_parts(list(pumper), 'firetruk2', {'m': '%08x' % NITRO}) is None, 'N5 a tune of an owned MTL Pumper refuses a new boost')
check(nv.pick_entry('banshee|m=%08x' % NITRO) is not None or nv.pick_entry('elegy|m=%08x' % NITRO) is not None,
      'N6 a car the game is fine with still takes a boost')
import sharecodes as S  # noqa: E402
b4 = DATA['vehicles/save04']                       # the owner's own MTL Pumper (record e9719721), parked, nitrous on
_, s4, g4, h4, t4, ii, iv = nv._sections(b4)
st4 = nv._state(s4[ii], s4[iv])
rec = st4['by_key'][0xe9719721]
blob = rec['blob']
ws = nv._parts_of(blob)
check(rec['model'] == FT and NITRO in ws, 'N0 vehicles/save04 holds the owner\'s MTL Pumper with nitrous')
r = S.read(S.car_code(b4, 'e9719721')['code'])
xs = r['pick'].split('|x=')[1] if r.get('pick') else ''
words = [int(xs[i:i + 8], 16) for i in range(0, len(xs), 8)]
check(bool(r.get('pick')) and not BOOST & set(words) and (r.get('notCarried') or {}).get('boost'),
      'N7 a share code of a nitrous MTL Pumper: the car comes without the boost, and the card says so',
      (bool(r.get('pick')), [('%08x' % w) for w in words if w in BOOST], r.get('notCarried')))
e = nv.pick_entry('firetruk2|x=' + nv.look_hex(ws))
check(e is not None and not e.get('refused') and not BOOST & set(e['build']['parts']),
      'N8 a saved look with a boost, on a new MTL Pumper: the car comes without the boost',
      e and [('%08x' % w) for w in e['build']['parts'] if w in BOOST])
# Car upgrades: the owner's Pumper with its boost word taken out (in memory): Nitrous is not offered
import neon_upgrades as nu  # noqa: E402
nb = nv._retuned(blob, [w for w in ws if w not in BOOST])
s4b = list(s4)
s4b[iv] = s4[iv].replace(nv._record_text(rec['key'], blob), nv._record_text(rec['key'], nb))
b4n = money._rebuild(h4, [list(e) for e in money._load(b4)[0]], s4b, g4, t4)
u = [c for c in nu.read(b4n)['cars'] if c['key'] == 'e9719721']
check(len(u) == 1 and 'nitrous' not in u[0]['canAdd'] and 'nitrous' not in u[0]['installed'],
      'N9 Car upgrades offers no Nitrous for an MTL Pumper', u)
u0 = [c for c in nu.read(b4)['cars'] if c['key'] == 'e9719721']
check(len(u0) == 1 and 'nitrous' in u0[0]['installed'], 'N10 the owner\'s MTL Pumper keeps the nitrous it has (left alone)', u0)

# ------------------------------------------------------------------------------------------------------------------- T
print('T  trunks of Garage copies (SG 281e81b, d5cec50)', flush=True)
TRUNK_MODELS = ('coquette2', 'emerus', 'marshall', 'car_629d02cc')     # the '64 Coquette, Emerus, Marshall, '64 Mamba GT
import save_doctor as sd  # noqa: E402
import vehicle_doctor as vd  # noqa: E402


def car_rows(b, model_hash):
    _, s, _, _, _, i, v = nv._sections(b)
    st = nv._state(s[i], s[v])
    out = []
    for r in range(st['rows']):
        k = st['row_keys'][r]
        rec = st['by_key'].get(k) if k else None
        if rec is not None and rec['model'] == model_hash:
            out.append((r, rec, nv._rows_under(st, r)[1]))
    return st, out


for name in ('learn/save06', 'vehicles/save05'):
    b = DATA[name]
    cars = {x['model']: x for x in money.scan(b)['items'] if x['kind'] == 'car'}
    out, log = patch(b, [dict(cars[m], newValue=1) for m in TRUNK_MODELS])
    for m in TRUNK_MODELS:
        c = money.unlocks()['cars'][CAR_IDX[m]]
        mh = struct.unpack_from('<I', bytes.fromhex(c['record']), 20)[0] if c.get('record') else money._stock_build(m, c.get('item'))[1]
        _, rows = car_rows(out, mh)
        new = [x for x in rows if x[1]['key'] not in {y[1]['key'] for y in car_rows(b, mh)[1]}]
        tr = [g for g in (new[0][2] or []) if g[1] == nv.TRUNK_SLOT & M32] if len(new) == 1 else []
        check(len(new) == 1 and len(tr) == 1 and tr[0][0] == nv.TRUNK_ITEM[nv.trunk_size(mh)] & M32,
              'T1 %s: the Garage copy of %s gets its model\'s trunk (%d places)' % (name, m, nv.trunk_size(mh)), len(tr))
    # T2 Save Doctor finds the copies an older version wrote without a trunk (written here as it wrote them)
    keep = nv.trunk_size
    nv.trunk_size = lambda model: 0
    try:
        old, _ = patch(b, [dict(cars[m], newValue=1) for m in TRUNK_MODELS])
    finally:
        nv.trunk_size = keep
    _, s, _, _, _, i, v = nv._sections(old)
    found, plans = vd.trunks(nv._state(s[i], s[v]))
    names = sorted(x['carId'] for x in found)
    check(len(found) == 4, 'T2 %s: Save Doctor finds all 4 Garage copies without a trunk (the Emerus too)' % name, names)
    fixed, flog = sd.fix(old, [x['id'] for x in found])
    _, s2, _, _, _, i2, v2 = nv._sections(fixed)
    check(not vd.trunks(nv._state(s2[i2], s2[v2]))[0], 'T3 %s: after the fix none is left without a trunk' % name)
# T4 (review): the donor of the Emerus copies is a game car: the owner's Emerus 'FX7  50U' in vehicles/save01 and save02,
# with that very record and rows. Save Doctor never lists it; a copy written there the old way is still found
for name in ('vehicles/save01', 'vehicles/save02'):
    b = DATA[name]
    _, s, _, _, _, i, v = nv._sections(b)
    st = nv._state(s[i], s[v])
    game = [r for r in range(st['rows']) if (st['by_key'].get(st['row_keys'][r]) or {}).get('plate') == 'FX7  50U']
    check(len(game) == 1 and not [x for x in vd.trunks(st)[0] if x['carId'].startswith('emerus')],
          'T4 %s: the game\'s own Emerus (the donor) is not listed as a Garage copy without a trunk' % name,
          [x['carId'] for x in vd.trunks(st)[0]])
    keep = nv.trunk_size
    nv.trunk_size = lambda model: 0              # a copy as an older version wrote it: no trunk row
    try:
        money._RNG = random.Random(11)
        inv2, veh2, _ = money._add_cars(s[i], s[v], ['emerus'], money._used_guids(money._invs(s[i])))
    finally:
        nv.trunk_size = keep
    st2 = nv._state(inv2, veh2)
    em = [x for x in vd.trunks(st2)[0] if x['carId'].startswith('emerus')]
    check(len(em) == 1 and int(em[0]['id'].split(':')[1], 16) != st['row_keys'][game[0]],
          'T4 %s: beside it, a copy without a trunk is found, and only the copy' % name, em)

# ------------------------------------------------------------------------------------------------------------------- P
print('P  playtime at most 596 hours a character (SG 4384676)', flush=True)
for name in ('learn/save01', 'vehicles/save05'):
    b = DATA[name]
    pt = [x for x in money.scan(b)['items'] if x['kind'] == 'playtime']
    if len(pt) != 2:
        check(False, 'P0 %s has playtime rows' % name)
        continue
    for bad in (596 * 60 + 1, 597 * 60, 1000 * 60):
        try:
            patch(b, [dict(pt[0], newValue=bad)])
            ok = False
        except money.SaveError as e:
            ok = str(e) == 'out_of_range'
        check(ok, 'P1 %s: %dh %02dm for Lucia is refused (the game wraps 32-bit milliseconds)' % (name, bad // 60, bad % 60))
    out, _ = patch(b, [dict(pt[0], newValue=596 * 60), dict(pt[1], newValue=596 * 60)])
    pt2 = [x for x in money.scan(out)['items'] if x['kind'] == 'playtime']
    check([x['value'] for x in pt2] == [596 * 60] * 2, 'P2 %s: 596 hours each is written' % name)
    check(all(x['max'] == 596 * 60 for x in pt), 'P3 %s: the rows offer 596 hours at most' % name, [x['max'] for x in pt])
check('max="99999"' not in app_js[app_js.index('function playPane()'):app_js.index('function playEdit(')],
      'P4 the page: the hours field no longer offers 99,999 hours')

# ------------------------------------------------------------------------------------------------------------------- S
print('S  magazine styles (SG f04a4d8)', flush=True)
from sgx import collectibles2 as c2, featurelib as fl, magstyleunlocks as MU  # noqa: E402
import completion  # noqa: E402


def mag_status(b):
    s = fl.Save(b)
    tabs = c2._tables(s.text(c2.SEC))
    return MU.status(s, c2._magstyle_complete(tabs)), c2._magstyle_complete(tabs)


n_s = 0
for name, b in DATA.items():
    col = item(b, 'collect')
    if not col or col['max'] <= col['value']:
        continue
    st0, comp0 = mag_status(b)
    if all(comp0.values()):
        continue
    out, log = patch(b, [dict(col, newValue=col['max'])])
    st1, comp1 = mag_status(out)
    done = [g for g in MU.GROUP_ITEMS if comp1[g]]
    if not done:
        continue
    n_s += 1
    check(all(not st1[g]['locked'] for g in done), 'S1 %s: "All collectibles" unlocks the salon styles of the magazine groups it completes'
          % name, {g: len(st1[g]['locked']) for g in done})
    t0, t1 = (c2._tables(fl.Save(x).text(c2.SEC)) for x in (b, out))
    tattoo = [k for n, k in c2.MAGSTYLES.items() if n.startswith('tattoo') and not c2._found(t0, 'U', [k])[0]]
    check(tattoo and not any(c2._found(t1, 'U', [k])[0] for k in tattoo),
          'S6 %s: the %d tattoo magazines stay on the map for WAiNK (no file says which tattoos they give)' % (name, len(tattoo)))
    check((item(out, 'collect') or {}).get('heldStyles') == len(tattoo), 'S7 %s: the row says how many style magazines are left' % name)
check(n_s >= 5, 'S2 saves where "All collectibles" completes the magazine groups were checked', n_s)
b = DATA['learn/save01']                               # all 39 found by a bulk edit, the 22 styles still locked
st0, _ = mag_status(b)
check(sum(len(x['locked']) for x in st0.values()) == 22, 'S3 learn/save01 holds the stuck shape: 22 styles locked')
try:
    out, log = completion.apply(b, {'collectibles': {'categories': [], 'repair': ['magazine_styles_unlock'],
                                                     'experimental': ['magstyleunlock']}})
    st1, _ = mag_status(out)
    ok = sum(len(x['locked']) for x in st1.values()) == 0
except Exception as e:
    ok = False
    print('   ', type(e).__name__, e, getattr(e, 'part', ''), getattr(e, 'detail', ''))
check(ok, 'S4 Completion: the repair "magazine styles unlock" unlocks the 22 styles of a save marked before')
try:
    out, log = completion.apply(b, {'collectibles': {'categories': [], 'repair': ['magazine_styles_back'],
                                                     'experimental': ['magstylesback']}})
    s = fl.Save(out)
    tabs = c2._tables(s.text(c2.SEC))
    back = [n for n, k in c2.MAGSTYLES.items() if n.startswith('tattoo') and not c2._found(tabs, 'U', [k])[0]]
    ok = len(back) > 0
except Exception as e:
    ok, back = False, []
    print('   ', type(e).__name__, e, getattr(e, 'part', ''), getattr(e, 'detail', ''))
check(ok, 'S5 Completion: the repair "magazine styles back" puts bulk-marked tattoo magazines back on the map', back)
# S8 (review): a save Save Garage's strict reader refuses (collectibles2._tables): "All collectibles" is never refused for
# the salon styles; it writes what 2.1.1 wrote there, less the cards and the style magazines (left alone: no plan, no unlock)
b = DATA['learn/save03']
col = item(b, 'collect')
real_tables = c2._tables


def _refuse(*a, **k):
    raise fl.FeatureError('layout_changed')


c2._tables = _refuse
try:
    ents, secs, *_ = money._load(b)
    tabs = money._collectibles(secs[money._sec(ents, money.SEC_COLL)])
    import murals1010  # noqa: E402
    held_211 = murals1010.held(ents, secs) | money.kenton_held(ents, secs)        # 2.1.1's call: no cards, no magazines
    every_card_mag = {k & M32 for k in c2.CARDS} | {v & M32 for v in c2.MAGSTYLES.values()}
    want = [(t, n) for t, n in money._coll_open(tabs, money._coll_gate(ents, secs)[0], held_211)
            if tabs[t][money.K_CKEYS][n] & M32 not in every_card_mag]
    col = item(b, 'collect')
    out, log = patch(b, [dict(col, newValue=col['max'])])
    tabs1 = money._collectibles(money._load(out)[1][money._sec(money._load(out)[0], money.SEC_COLL)])
    got = [(t, n) for t in ('U', 'I') for n, f in enumerate(tabs1[t][money.K_CFLAGS]) if f and not tabs[t][money.K_CFLAGS][n]]
    ok = sorted(got) == sorted(want) and not log_has(log, 'magazine_styles_unlocked') and log_has(log, 'collectibles')
except money.SaveError as e:
    ok, got, want = False, str(e), []
finally:
    c2._tables = real_tables
check(ok, 'S8 learn/save03, Save Garage\'s reader refusing: "All collectibles" still writes (2.1.1\'s entries less the cards '
      'and magazines), no salon unlock tried', (len(got) if isinstance(got, list) else got, len(want)))

# ------------------------------------------------------------------------------------------------------------------- C
print('C  card sets (SG 1f4deaa, 06b37d3)', flush=True)
n_c = 0
for name, b in DATA.items():
    col = item(b, 'collect')
    if not col or col['max'] <= col['value']:
        continue
    s = fl.Save(b)
    plan = c2._sets_plan(c2._tables(s.text(c2.SEC)))
    if not any(p['player'] for p in plan):
        continue
    n_c += 1
    out, log = patch(b, [dict(col, newValue=col['max'])])
    t1 = c2._tables(fl.Save(out).text(c2.SEC))
    left = [p for p in plan if p['player'] and all(not any(c2._entry(t1, 'I', t1['I']['pos'][k][0])) for k in p['leftOut'])]
    check(len(left) == sum(1 for p in plan if p['player']),
          'C1 %s: "All collectibles" leaves one player of each of the %d card sets on the map' % (name, sum(1 for p in plan if p['player'])),
          len(left))
    marked = [k for p in plan for k in p['mark'] if c2._entry(t1, 'I', t1['I']['pos'][k][0])[1] in (c2.DONE, c2.RETURNED)]
    check(len(marked) == sum(len(p['mark']) for p in plan), 'C2 %s: the other cards are marked found as before' % name)
    col2 = item(out, 'collect')
    check(col2 and (col2.get('heldCards') or 0) == sum(len(p['leftOut']) for p in plan if p['player']),
          'C3 %s: the row says how many cards are left for the trophy' % name, col2 and col2.get('heldCards'))
check(n_c >= 5, 'C4 saves with card sets to leave were checked', n_c)

# ------------------------------------------------------------------------------------------------------------------- H
print('H  cheats unlocked, not only their trackers (SG 4384676, challenges.apply_cheats)', flush=True)
from sgx import challenges  # noqa: E402
n_h = 0
for name, b in DATA.items():
    row = item(b, 'trophyset', name='Cheat unlocks')
    if not row or row['value'] >= row['max']:
        continue
    before = challenges.read_cheats(b)
    if before['problem']:
        continue
    n_h += 1
    out, log = patch(b, [dict(row, newValue=row['max'])])
    after = challenges.read_cheats(out)
    check(after['unlocked'] == 62 and after['done'] == 62, 'H1 %s: "Cheats unlocked: all 62" unlocks all 62 cheats'
          % name, (before['unlocked'], after['unlocked'], after['done']))
    check((after['storyFlag'] or {}).get('state') == (before['storyFlag'] or {}).get('state'),
          'H2 %s: the story flag stays as it was (Completion > Cheats sets it on request)' % name)
check(n_h >= 10, 'H3 saves with the cheats card open were checked', n_h)

print('\n%d passed, %d failed' % (len(PASS), len(FAIL)))
sys.exit(1 if FAIL else 0)
