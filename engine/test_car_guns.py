# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
"""2.1.25 Guns on any vehicle (engine/car_guns.py; Trial). Real saves of this PC, read only (copies in memory; never config.json
or a .secrets folder):
  A  the data: ten guns, each one word of its own vehicle, in the place the Car Editor knows; the armed builds of the game differ
     from the unarmed ones of their model by that word;
  B  every vehicle of the catalog with every gun: each road vehicle and bicycle takes each of them, the car's other parts as they
     were, only when the user said yes to the warning (option a); aircraft take none; two in one place refused, two places fine;
     a vehicle with a gun of its own gets that one back when the other comes off;
  C  20 saves: a bicycle, a motorcycle and a car with a gun each come in as the page sends them (money.patch), read back word
     for word, a full tank, Save Doctor sees nothing new, and Undo gives the save back byte for byte;
  D  cars that are in a save already: the gun goes on (one word more in the record, no row of the save more or less) and off
     again byte for byte; without the yes it is refused.
Run: python -I -B -X utf8 engine/test_car_guns.py"""
import collections
import glob
import hashlib
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import money  # noqa: E402
import neon_vehicles as nv  # noqa: E402
import save_doctor as sd  # noqa: E402
import car_editor as ce  # noqa: E402
import car_guns as cg  # noqa: E402
import garage_air as ga  # noqa: E402

PASS, FAIL = [], []
T0 = time.time()
M32 = 0xffffffff
SAVE_GLOB = str(Path.home() / 'GTA6SaveEditor' / 'consoles' / '*' / 'sessions' / '*' / 'dec' / 'sdimg_SAVEDATASARC*' / 'SARC*')
POL = {'phone': True, 'phone_rule': 'rows', 'phone_trials': True, 'items_max': None, 'replace': True}
WANT_SAVES = 20


def check(ok, name, detail=''):
    (PASS if ok else FAIL).append(name)
    if not ok:
        print('FAIL ' + name + '  ' + str(detail)[:400], flush=True)


def why(fn, *a, **k):
    try:
        fn(*a, **k)
    except (money.SaveError, ValueError) as e:
        return str(e)
    return ''


def u32(ps):
    return [p & M32 for p in ps or ()]


def state(b):
    _, secs, _, _, _, ii, iv = nv._sections(b)
    return nv._state(secs[ii], secs[iv])


cat = nv.catalog_data()
offer = cat['offer']
hx = lambda w: '%08x' % (w & M32)                                                                          # noqa: E731
gun = lambda i, *ks: i + '|f=%s|a=%s' % ((','.join(hx(cg.GUNS[k][0]) for k in ks),) * 2)                   # noqa: E731

# ---------------------------------------------------------------- A: the data
check(len(cg.GUNS) == len(cg.WORDS) == 10, 'A ten guns, ten words', len(cg.GUNS))
for k, (w, place, own, what, box) in cg.GUNS.items():
    check(own in offer and ce.place_of(w) == place and ce.own(offer[own]['hash'] & M32, w), 'A %s: a part of its own vehicle (%s), in the place %s' % (k, own, place), ce.place_of(w))
    others = [i for i, m in offer.items() if i != own and (m.get('base') or i) != own and ce.own(m['hash'] & M32, w) and m['hash'] != offer[own]['hash']]
    check(not others, 'A %s: no other vehicle has it' % k, others[:5])
    check(len(box) == 6 and all(box[n] < box[n + 3] for n in range(3)) and all(abs(v) < 300 for v in box), 'A %s: its box' % k, box)
check(set(cg.WORDS) - set(ga.weapon_mounts()) == {0x341de5d4, 0xc94ce5e2} and all(ga.STOCK.get(k) == w for w, k in cg.WORDS.items() if k == 'ridgway'),
      'A they are the weapon mounts of the Armed versions, the Ridgway\'s and the Rhino\'s', [hx(w) for w in set(cg.WORDS) - set(ga.weapon_mounts())])
check([p[0] for p in cg.page()] == list(cg.GUNS) and all(len(p) == 6 and len(p[1]) == 8 for p in cg.page()), 'A page(): what the Car Editor reads')
check(ce._fit_page(ce.raw())['guns'] == cg.page(), 'A the page gets it with the part lists')

# ---------------------------------------------------------------- B: every vehicle, every gun
n = collections.Counter()
for i, m in sorted(offer.items()):
    kind, fac, h = nv.body_kind(m), u32(m['build']['parts']), m['hash'] & M32
    air = bool((m.get('build') or {}).get('air')) or kind in cg.NOT_ON
    for k, (w, place, own, what, box) in cg.GUNS.items():
        if ce.own(h, w):
            n['own'] += 1
            continue
        e, bare = nv.pick_entry(gun(i, k)), nv.pick_entry('%s|f=%s' % (i, hx(w)))
        n['bare'] += bare is None
        if air:
            n['air refused'] += e is None
            n['air'] += 1
            continue
        n['road'] += 1
        ps = u32(e['build']['parts']) if e and not e.get('refused') else []
        n['taken'] += ps.count(w) == 1 and [p for p in ps if p != w] == [p for p in fac if ce.place_of(p) != place] and e['custom']['editor'].get('any') == 1
check(n['road'] > 2000 and n['taken'] == n['road'], 'B every road vehicle and bicycle takes every gun, all its other parts as they were', dict(n))
check(n['air'] > 150 and n['air refused'] == n['air'], 'B no plane and no helicopter takes a gun of another vehicle', dict(n))
check(n['bare'] == n['road'] + n['air'], 'B without the yes to the warning none goes on', dict(n))
check('bmx' in offer and nv.body_kind(offer['bmx']) == 'bicycle', 'B the BMX is a bicycle of the list')
check(nv.pick_entry(gun('bmx', 'ridgway', 'apc')) is None, 'B two guns in one place are refused')
two = nv.pick_entry(gun('bmx', 'ridgway', 'buzzard', 'valkyrie', 'seasparrow_r'))
check(two is not None and not two.get('refused') and [w for w in u32(two['build']['parts']) if w in cg.WORDS] == [cg.GUNS[k][0] for k in ('ridgway', 'buzzard', 'valkyrie', 'seasparrow_r')],
      'B four guns in their four places go on together', two and two.get('refused'))
check(nv.pick_entry('bmx|f=%s|a=%s' % (hx(cg.GUNS['apc'][0]), hx(cg.GUNS['ridgway'][0]))) is None, 'B a yes for another part does not count')
r = offer['ridgway']
fac, h = u32(r['build']['parts']), r['hash'] & M32
on, _, _ = ce.plan(fac, h, 'military', [cg.GUNS['patriot3'][0]], (), None, fac, [cg.GUNS['patriot3'][0]])
off, _, _ = ce.plan(on, h, 'military', (), [cg.GUNS['patriot3'][0]], None, fac)
check(cg.held(fac) == ['ridgway'] and cg.held(on) == ['patriot3'] and off == fac, 'B the Ridgway: another gun takes the place of its own, and off again gives its own back')

# ---------------------------------------------------------------- the saves: distinct, room for 3
saves, seen = [], set()
for f in sorted(glob.glob(SAVE_GLOB)):
    if '.secrets' in f or len(saves) >= WANT_SAVES:
        continue
    b = Path(f).read_bytes()
    x = hashlib.sha1(b).hexdigest()
    if x in seen or len(b) < 100000:
        continue
    seen.add(x)
    try:
        st, ph = state(b), nv.phone_state(b, 'rows', None, True)
    except (money.SaveError, ValueError, KeyError, IndexError, TypeError):
        continue
    if st.get('why') or not st.get('cols') or (ph.get('room') or 0) < 3 or ph.get('why'):
        continue
    saves.append((f, b))
check(len(saves) == WANT_SAVES, 'C %d real saves with room for three more vehicles' % len(saves))

# ---------------------------------------------------------------- C: coming in with a gun, as the page sends it
by = collections.defaultdict(list)
for i, m in sorted(offer.items()):
    if not m.get('base') and not m.get('unique_of') and not (m.get('build') or {}).get('air') and nv.trial(m) != 'crash':
        by[nv.body_kind(m)].append(i)
cars = [i for k in ('sports', 'suv', 'pickup', 'van', 'muscle', 'sedan', 'super') for i in by[k][:4]]
keys, done = list(cg.GUNS), collections.Counter()
for t, (f, b) in enumerate(saves):
    owned = set(nv.owned_ids(b))
    free = lambda l: [i for i in l if i not in owned]                                                        # noqa: E731
    picks = [(l[t % len(l)], keys[(t * 3 + q) % len(keys)]) for q, l in enumerate((free(by['bicycle']), free(by['motorcycle']), free(cars))) if l]
    ph = next(x for x in money.scan(b, POL)['items'] if x['kind'] == 'phonecars')
    change = {'src': 'phone', 'inv': 0, 'idx': 0, 'value': ph['value'], 'newValue': ph['value'] + len(picks), 'pick': [gun(i, k) for i, k in picks]}
    try:
        b2, log = money.patch(b, [change], POL)
    except money.SaveError as e:
        check(False, 'C save %02d: %s added' % (t, picks), e)
        continue
    st, st2 = state(b), state(b2)
    new = {k: v for k, v in st2['by_key'].items() if k not in st['by_key']}
    check(len(new) == len(picks) and st2['rows'] == st['rows'] + len(picks) and all(st2['by_key'][k]['blob'] == v['blob'] for k, v in st['by_key'].items()),
          'C save %02d: %d vehicles more, every other one as it was' % (t, len(picks)))
    found = {p['id'] for p in sd.scan(b2)['problems']} - {p['id'] for p in sd.scan(b)['problems']}
    check(not found, 'C save %02d: Save Doctor finds nothing new' % t, found)
    for i, k in picks:
        m, w = offer[i], cg.GUNS[k][0]
        rec = [v for v in new.values() if v['model'] & M32 == m['hash'] & M32]
        want = [p for p in u32(nv._no_plate_words([p for p in m['build']['parts'] if p != nv.OMITTED_PART])) if ce.place_of(p) != cg.GUNS[k][1]]
        ps = u32(nv._parts_of(rec[0]['blob'])) if len(rec) == 1 else []
        check(ps.count(w) == 1 and [p for p in ps if p != w] == want and ga.fuel_of(rec[0]['blob']) == 1.0,
              'C save %02d %s with %s: its record holds the gun once and the car\'s own parts, a full tank' % (t, i, k), len(rec))
        done[k] += 1
    back, _ = nv.remove_phone_cars(b2, list(new))
    check(back == b, 'C save %02d: Undo gives the save back byte for byte' % t)
check(len(done) == 10 and min(done.values()) >= 3, 'C every gun came in on 3 saves or more', dict(done))

# ---------------------------------------------------------------- D: cars that are in the save already
tuned, kinds = 0, collections.Counter()
for t, (f, b) in enumerate(saves):
    st = state(b)
    rows = set(st['row_keys'])
    recs = [r for r in st['recs'] if nv._tunable(r, rows) and cat['by_hash'].get(r['model']) and not nv.is_air(r['model']) and not cg.held(nv._parts_of(r['blob']))]
    for q, rec in enumerate(recs[:3]):
        k = keys[(t + q * 3) % len(keys)]
        w, key, was = hx(cg.GUNS[k][0]), hx(rec['key']), u32(nv._parts_of(rec['blob']))
        kind = nv.car_kind(cat['by_hash'].get(rec['model']), rec['model'])
        try:
            on, log = nv.tune_cars(b, ['%s|f=%s|a=%s' % (key, w, w)])
        except money.SaveError as e:
            check(False, 'D save %02d %s: %s goes on' % (t, kind, k), e)
            continue
        s2 = state(on)
        got = u32(nv._parts_of(s2['by_key'][rec['key']]['blob']))
        check(got.count(int(w, 16)) == 1 and [p for p in got if p != int(w, 16)] == was and s2['row_keys'] == st['row_keys'] and s2['rows'] == st['rows']
              and all(s2['by_key'][x]['blob'] == v['blob'] for x, v in st['by_key'].items() if x != rec['key']),
              'D save %02d %s with %s: one word more in its record, nothing else' % (t, kind, k), (len(was), len(got)))
        off, _ = nv.tune_cars(on, ['%s|d=%s' % (key, w)])
        check(off == b, 'D save %02d %s: off again, byte for byte' % (t, kind))
        check(why(nv.tune_cars, b, ['%s|f=%s' % (key, w)]) == 'not_in_catalog', 'D save %02d %s: refused without the yes' % (t, kind))
        tuned += 1
        kinds[kind] += 1
check(tuned >= 30, 'D a gun on and off again on 30 cars of the saves or more', tuned)

print('guns came in: %s; on cars already there: %d (%s)' % (dict(done), tuned, dict(kinds)))
print('test_car_guns: %d passed, %d failed (%.0f s)' % (len(PASS), len(FAIL), time.time() - T0))
sys.exit(1 if FAIL else 0)
