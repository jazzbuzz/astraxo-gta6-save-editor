# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these lines and every other credit in this file.
"""2.1.5 Aircraft & military (engine/garage_air.py; Trial). Runs on about 20 REAL saves of this PC (read only: copies in
memory, nothing is written back; never config.json or a .secrets folder):
  A  the data: Save Garage's armed configurations read back word for word, each one taken by pick_entry as it is (an
     aircraft's weapon words are its own now: air_foreign), a foreign word still refused; the tracker map; fuel_of;
  B  each Armed version (Buzzard, Valkyrie, Sea Sparrow, APC, '92 Patriot) and plain aircraft and military vehicles added to
     real saves: record (model, spec, parts, a full tank, our plate, laid out 1,5,7), row (a borrowed item and a "Flying"
     name for an aircraft, its own item for a land vehicle), Save Doctor sees no foreign aircraft parts, the garage spots
     stay as they were (KEEP_FREE is about them), and Undo gives the save back byte for byte;
  C  the 40 rows: aircraft and military vehicles count as any car; the 41st is refused (phone_full);
  D  the Remove car trackers switch with a new Armed Buzzard in the same Prepare: its military tracker word goes, its
     weapons stay; without the switch the word stays (the game's own configuration).
  E  2.1.10 turret builds (garage_air.EXTRA, Whiteshark's find): the Caracara 4x4 with the APC turret mount, and with the
     Armed APC's whole list, on saves without a Caracara and beside a plain one (a second car of that model); the same
     armed car twice, a plain second Caracara and its plain look stay refused; Trials off as before.
  F  2.1.24 the Armed Brigade (garage_air.MORE), the Ridgway that comes armed as it is (STOCK) and the Garda that stays out: the
     turrets are the Car Editor's own of each model, by the game's own names; the Brigade's list is a whole car of that model;
     a damaged entry is left out; both cars go into all the saves the way the page sends them (money.patch), read back with
     their turret, bring Save Doctor nothing new, and Undo gives each save back byte for byte; the Armed Brigade beside a
     plain one, never twice; a Garda is refused.
Run: python -I -B -X utf8 engine/test_garage_air.py"""
import glob
import hashlib
import struct
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import money  # noqa: E402
import neon_vehicles as nv  # noqa: E402
import save_doctor as sd  # noqa: E402
import vehicle_doctor as vdoc  # noqa: E402
import car_editor as ce  # noqa: E402
import garage_air as ga  # noqa: E402
from sgx import garagearmed  # noqa: E402

PASS, FAIL = [], []
T0 = time.time()
M32 = 0xffffffff
SAVE_GLOB = str(Path.home() / 'GTA6SaveEditor' / 'consoles' / '*' / 'sessions' / '*' / 'dec' / 'sdimg_SAVEDATASARC*' / 'SARC*')
POL = {'phone': True, 'phone_rule': 'rows', 'phone_trials': True, 'items_max': None, 'replace': True}
ARMED = ('apc', 'brigade', 'buzzard', 'patriot3', 'seasparrow', 'valkyrie')      # 2.1.24: the Brigade is ours (garage_air.MORE)
SRC = {**ga.MORE, **garagearmed.ARMED}
WANT_SAVES = 20


def check(ok, name, detail=''):
    (PASS if ok else FAIL).append(name)
    if not ok:
        print('FAIL ' + name + '  ' + str(detail)[:400], flush=True)


def raises(code, fn, *a, **k):
    try:
        fn(*a, **k)
    except money.SaveError as e:
        return str(e) == code
    return False


def state(b):
    _, secs, _, _, _, ii, iv = nv._sections(b)
    return nv._state(secs[ii], secs[iv])


def words_of(d):
    """Save Garage's parts_hex read our own way (the record's bytes: little-endian words)."""
    raw = bytes.fromhex(d['parts_hex'])
    return [struct.unpack_from('<I', raw, k)[0] for k in range(0, len(raw), 4)]


# ---------------------------------------------------------------- A: the data
cat = nv.catalog_data()
info = ga.page_info()
arm = ga.armed()
check(set(info) == {'armed', 'extra', 'stock', 'tracker', 'seen', 'fuel'} and info['fuel'] == 1.0 and info['seen'] == ['polmav', 'rhino'],
      'A page_info: armed, extra (2.1.10, E), stock (2.1.24, F), tracker, seen (Police Maverick, Rhino Tank), a full tank', sorted(info))
check(sorted(arm) == list(ARMED) and sorted(info['armed']) == list(ARMED), 'A the six Armed versions check', sorted(arm))
check(len(garagearmed.ARMED) == 5 and len(ga.MORE) == 1 and not set(ga.MORE) & set(garagearmed.ARMED),
      'A five are Save Garage\'s own list, unchanged; ours has only a model that list has not')
for i in ARMED:
    a, m = arm.get(i) or {}, cat['offer'].get(i) or {}
    d = SRC.get(m.get('hash'))
    game = words_of(d) if d else None
    e = nv.pick_entry(i + '|x=' + nv.look_hex(game or []))
    check(game is not None and a.get('parts') == game and info['armed'][i]['x'] == nv.look_hex(game)
          and info['armed'][i]['weapons'] == len(d['weapons']) and set(w & M32 for w in d['weapons']) <= set(game)
          and m['build']['spec'] & M32 == d['spec'] & M32,
          'A %s: the game\'s configuration %s word for word (%d words, %d weapon mounts), on our build\'s spec'
          % (i, d and d['configNumber'], len(game or []), len(d['weapons']) if d else 0))
    check(e is not None and not e.get('refused') and e['build']['parts'] == game and e['custom'] == {'look': True},
          'A %s: pick_entry takes the Armed list as it is' % i, e and e.get('refused'))
    if m['build'].get('air'):
        check(not nv.air_foreign(m['hash'], game), 'A %s: its weapon words are the aircraft\'s own (air_foreign)' % i)
        livery = next(p for x in cat['offer'].values() if not x['build'].get('air') for p in x['build']['parts']
                      if p not in nv._AIR_WORDS.get(m['hash'], ()) and p not in game)
        bad = nv.pick_entry(i + '|x=' + nv.look_hex(game + [livery]))
        check(bad is not None and bad.get('refused') == 'aircraft_parts', 'A %s: a word of a road car is still refused' % i)
trk = {i: k for i, k in info['tracker'].items()}
should = {i: next(vdoc.MIL_WORDS[p & M32] for p in m['build']['parts'] if p & M32 in vdoc.MIL_WORDS)
          for i, m in cat['offer'].items() if any(p & M32 in vdoc.MIL_WORDS for p in m['build']['parts'])}
check(trk == should and {'buzzard', 'lazer', 'rhino', 'apc'} <= set(trk) and trk.get('nimbus') == 'aircraft',
      'A the tracker map names every offered build with a military or aircraft tracker word (%d)' % len(trk))
rec157 = nv.build_record(0x1234, 0x5678, [1, 2, 3], b'AXO12345', 2)
rec17 = nv.build_record(0x1234, 0x5678, [1, 2, 3], b'AXO12345', 2, layout=(1, 7))
check(ga.fuel_of(rec157) == 1.0 and ga.fuel_of(rec17) is None, 'A fuel_of: a full tank in a 1,5,7 record, none in a parked one')

# ---------------------------------------------------------------- the saves: distinct, room for 3, a street car
saves, seen = [], set()
for f in sorted(glob.glob(SAVE_GLOB)):
    if '.secrets' in f or len(saves) >= WANT_SAVES:
        continue
    b = Path(f).read_bytes()
    h = hashlib.sha1(b).hexdigest()
    if h in seen or len(b) < 100000:
        continue
    seen.add(h)
    try:
        st = state(b)
        ph = nv.phone_state(b, 'rows', None, True)
    except (money.SaveError, ValueError, KeyError, IndexError, TypeError):
        continue
    if st.get('why') or not st.get('cols') or (ph.get('room') or 0) < 3 or ph.get('why'):
        continue
    saves.append((f, b))
check(len(saves) == WANT_SAVES, 'B %d real saves with room for three more vehicles' % len(saves))

# ---------------------------------------------------------------- B: adds and read-back
PLAIN = ('lazer', 'rhino', 'polmav', 'cargobob', 'dodo', 'ridgway', 'maverick', 'nimbus')
done = {i: 0 for i in ARMED + PLAIN}
for n, (f, b) in enumerate(saves):
    picks = [ARMED[n % len(ARMED)], ARMED[(n + 2) % len(ARMED)], PLAIN[n % len(PLAIN)]]
    st0 = state(b)
    owned = set(nv.owned_ids(b))
    picks = [p for p in picks if p not in owned]
    ids = [p + '|x=' + arm[p]['hex'] if p in arm else p for p in picks]
    spots0 = len(money._garage_spots(st0['invs'][0]))
    try:
        b2, log = nv.add_phone_cars(b, ids, 'rows', True)
    except money.SaveError as e:
        check(False, 'B save %02d: %s added' % (n, picks), e)
        continue
    st2 = state(b2)
    by_key = {v['key']: v for v in log['vehicles']}
    check(len(by_key) == len(picks) and log['rows'][1] == log['rows'][0] + len(picks), 'B save %02d: %d rows more' % (n, len(picks)))
    found = {p['id'] for p in sd.scan(b2)['problems']}
    for pick, (key, v) in zip(picks, by_key.items()):
        m = cat['offer'][pick]
        # as every add writes a car: without the build's plate_text words (the '92 Patriot's armed list holds one), so the
        # plate written shows (neon_vehicles 0.8.3)
        want = nv._no_plate_words(arm[pick]['parts'] if pick in arm else [p for p in m['build']['parts'] if p != nv.OMITTED_PART])
        rec = st2['by_key'].get(key)
        r = st2['row_keys'].index(key) if key in st2['row_keys'] else None
        air = bool(m['build'].get('air'))
        check(rec is not None and rec['model'] == m['hash'] and rec['spec'] == m['build']['spec'] and nv._parts_of(rec['blob']) == want
              and rec['layout'] == (1, 5, 7) and (rec['plate'] or '').startswith(nv.PLATE_PREFIX),
              'B save %02d %s%s: its record (model, spec, parts, laid out 1,5,7, our plate)' % (n, pick, ' armed' if pick in arm else ''))
        check(rec is not None and ga.fuel_of(rec['blob']) == 1.0, 'B save %02d %s: added with a full tank' % (n, pick))
        if r is not None:
            nick = (st2['cols']['nick1'][r], st2['cols']['nick2'][r])
            name = nv.app_name(*nick)
            check((air and nick[0] == nv.NICK_FLYING and (name or '').startswith('Flying ') and st2['cols']['item'][r] & M32 != m['build']['item'] & M32)
                  or (not air and nick == (0, 0) and st2['cols']['item'][r] & M32 == m['build']['item'] & M32),
                  'B save %02d %s: its row (%s)' % (n, pick, name or 'its own name'), (nick, name))
        check('aircraft:%08x' % key not in found, 'B save %02d %s: Save Doctor sees no foreign aircraft part' % (n, pick))
        k = ga.tracker_kind({'build': {'parts': want}})
        check(('miltrack:%08x' % key in found) == bool(k), 'B save %02d %s: Save Doctor lists its tracker word exactly when it has one (%s)' % (n, pick, k))
        if pick in arm:
            check(all(w in nv._parts_of(rec['blob']) for w in SRC[m['hash']]['weapons']), 'B save %02d %s: the weapon mounts are in' % (n, pick))
        done[pick] = done.get(pick, 0) + 1
    check(len(money._garage_spots(st2['invs'][0])) == spots0, 'B save %02d: no garage spot taken (the phone list is not a garage)' % n)
    back, _ = nv.remove_phone_cars(b2, list(by_key))
    check(back == b, 'B save %02d: Undo gives the save back byte for byte' % n)
check(all(done[i] >= 3 for i in ARMED) and sum(done[i] for i in PLAIN) >= 15, 'B every Armed version on 3+ saves, plain ones on 15+', done)

# ---------------------------------------------------------------- C: the 40 rows count aircraft and tanks like any car
c_done = False
road = sorted(i for i, m in cat['offer'].items() if not m.get('base') and not nv.trial(m) and not m['build'].get('air'))
for f, b in saves:
    st = state(b)
    left = nv.LIMIT - st['rows']
    owned = set(nv.owned_ids(b))
    mil = [i for i in ('rhino', 'apc', 'buzzard', 'lazer') if i not in owned]
    cars = [i for i in road if i not in owned and i not in mil]
    if not 4 <= left <= len(cars) + 2 or len(mil) < 3:
        continue
    fill = cars[:left - 2] + mil[:2]                  # road cars, then a tank and the APC (or an aircraft) last
    b40, log = nv.add_phone_cars(b, fill, 'rows', True)
    check(state(b40)['rows'] == nv.LIMIT and [v['id'] for v in log['vehicles']][-2:] == mil[:2],
          'C %d vehicles, the last two %s, fill the list to exactly 40 rows' % (left, mil[:2]))
    check(raises('phone_full', nv.add_phone_cars, b40, [mil[2]], 'rows', True), 'C the 41st (%s) is refused: phone_full' % mil[2])
    check(raises('phone_full', nv.add_phone_cars, b, fill + [mil[2]], 'rows', True), 'C %d at once on a list with room for %d: phone_full' % (left + 1, left))
    c_done = True
    break
check(c_done, 'C a save with room for 4 or more rows was found')

# ---------------------------------------------------------------- D: Remove car trackers and a new Armed Buzzard together
d_done = 0
for f, b in saves:
    if d_done >= 3:
        break
    if 'buzzard' in set(nv.owned_ids(b)):
        continue
    rows = money.scan(b, POL)['items']
    trow = next((x for x in rows if x['kind'] == 'tracker'), None)
    ph = next((x for x in rows if x['kind'] == 'phonecars'), None)
    if not trow or trow['value'] != 0 or not ph:
        continue
    pick = 'buzzard|x=' + arm['buzzard']['hex']
    phone = {'src': 'phone', 'inv': 0, 'idx': 0, 'value': ph['value'], 'newValue': ph['value'] + 1, 'pick': [pick]}
    track = {'src': 'tracker', 'inv': 0, 'idx': 0, 'value': trow['value'], 'newValue': 1}
    plain, _ = money.patch(b, [phone], POL)
    both, log = money.patch(b, [phone, track], POL)
    new = lambda x: [r for r in state(x)['recs'] if r['model'] == cat['offer']['buzzard']['hash'] and (r['plate'] or '').startswith(nv.PLATE_PREFIX)]
    p1, p2 = new(plain), new(both)
    weapons = garagearmed.ARMED[cat['offer']['buzzard']['hash']]['weapons']
    check(len(p1) == 1 and nv._parts_of(p1[0]['blob']) == arm['buzzard']['parts'], 'D without the switch the Armed Buzzard keeps the game\'s own list (its military tracker too)')
    check(len(p2) == 1 and nv._parts_of(p2[0]['blob']) == [w for w in arm['buzzard']['parts'] if w & M32 not in vdoc.MIL_WORDS]
          and all(w in nv._parts_of(p2[0]['blob']) for w in weapons) and ga.fuel_of(p2[0]['blob']) == 1.0,
          'D with the switch: its military tracker word is out, its weapons and its full tank stay')
    st = state(both)
    check(not [p for p in vdoc.mil_trackers(st)[0] if p['fix']] and not [c for c in sd.tracker_cars(both) if c['fix']],
          'D after the switch no car, aircraft or military vehicle keeps a tracker it can take out')
    check(any(x.get('what') == 'untrack' for x in log), 'D the job log says what the switch took out')
    d_done += 1
check(d_done >= 3, 'D the switch was tried with an Armed Buzzard on %d saves' % d_done)

# ---------------------------------------------------------------- E: 2.1.10 turret builds (garage_air.EXTRA, Whiteshark's find)
# the Caracara 4x4 with the APC's turret mount, and carrying the Armed APC's whole list: each checks; on a save without a
# Caracara 4x4 it comes like any car; beside a plain one it comes as a second car of that model (Trial); the same armed car
# twice, a plain second Caracara and a plain look of it are still refused; with Trials off an owned model is refused as before
# 2.1.13: the list's Caracara 4x4 card is the Truth & Justice Caracara (its preset 1220ebb7; test_standouts E), so beside plain
# Caracaras only (preset 0) it comes as a second car too, and only a save that has it already refuses it and its look. The
# refusals below were bare calls (their answer was never checked); they are checks now
ex = ga.extra()
TUR = ga.APC_TURRET
cara = cat['offer']['caracara4x4']
check(sorted(ex) == ['caracara4x4_apcparts', 'caracara4x4_apcturret'] and all(e['id'] == 'caracara4x4' and TUR in e['parts'] for e in ex.values())
      and ex['caracara4x4_apcturret']['parts'] == [w for w in cara['build']['parts'] if w != TUR] + [TUR]
      and ex['caracara4x4_apcparts']['parts'] == words_of(garagearmed.ARMED[cat['offer']['apc']['hash']]),
      'E the two turret builds check: the Caracara\'s own list plus the APC turret mount, and the Armed APC\'s whole list')
pi = ga.page_info()
check(sorted(pi.get('extra', {})) == sorted(ex) and all(pi['extra'][k]['x'] == ex[k]['hex'] and pi['extra'][k]['name'] == ex[k]['name'] for k in ex),
      'E page_info names them for the page (airInfo.extra)')
pick = {k: 'caracara4x4' + nv.CUSTOM_SEP + 'x=' + e['hex'] for k, e in ex.items()}
plain_look = 'caracara4x4' + nv.CUSTOM_SEP + 'x=' + nv.look_hex(cara['build']['parts'])
# saves that have a plain Caracara 4x4 already, with room for one more (the 20 above may have none)
owners = []
for f in sorted(glob.glob(SAVE_GLOB)):
    if '.secrets' in f or len(owners) >= 3:
        continue
    b = Path(f).read_bytes()
    h = hashlib.sha1(b).hexdigest()
    if h in seen or len(b) < 100000:
        continue
    seen.add(h)
    try:
        if 'caracara4x4' not in nv.owned_ids(b) or (nv.phone_state(b, 'rows', None, True).get('room') or 0) < 1:
            continue
    except (money.SaveError, ValueError, KeyError, IndexError, TypeError):
        continue
    owners.append((f, b))
fresh = beside = 0
for f, b in saves + owners:
    owned = 'caracara4x4' in nv.owned_ids(b)
    for k, p in pick.items():
        try:
            nb, log = nv.add_phone_cars(b, [p])
        except money.SaveError as e:
            check(False, 'E %s on %s: refused %s' % (k, Path(f).name, e))
            continue
        recs = [r for r in state(nb)['recs'] if r['model'] == cara['hash']]
        with_t = [r for r in recs if TUR in (nv._parts_of(r['blob']) or ())]
        check(len(with_t) == 1 and nv._parts_of(with_t[0]['blob']) == ex[k]['parts'] and len(recs) == (2 if owned else 1),
              'E %s read back on %s: one Caracara 4x4 with that very list%s' % (k, Path(f).name, ' beside the plain one' if owned else ''))
        check(raises('phone_duplicate', nv.add_phone_cars, nb, [pick['caracara4x4_apcturret']])
              and raises('phone_duplicate', nv.add_phone_cars, nb, [pick['caracara4x4_apcparts']]),
              'E %s on %s: no armed Caracara a second time' % (k, Path(f).name))
        if owned:
            beside += 1
        else:
            fresh += 1
    if owned:
        if nv._plain_only(cara, state(b)):
            nb, _ = nv.add_phone_cars(b, ['caracara4x4'])
            sn = state(nb)
            tj = [r for r, k in enumerate(sn['row_keys']) if k and (sn['by_key'].get(k) or {}).get('model') == cara['hash']
                  and nv._row_preset(sn, r) == cara['build']['preset']]
            check(len(tj) == 1 and raises('phone_duplicate', nv.add_phone_cars, nb, ['caracara4x4'])
                  and raises('phone_duplicate', nv.add_phone_cars, nb, [plain_look]),
                  'E %s (plain Caracaras only): the Truth & Justice Caracara comes beside them once, then it and its look are refused' % Path(f).name)
        else:
            check(raises('phone_duplicate', nv.add_phone_cars, b, ['caracara4x4']) and raises('phone_duplicate', nv.add_phone_cars, b, [plain_look]),
                  'E %s (has the Truth & Justice Caracara): it and its look are refused' % Path(f).name)
        check(raises('phone_duplicate', nv.add_phone_cars, b, [pick['caracara4x4_apcturret']], allow_trials=False),
              'E %s: Trials off, an owned Caracara 4x4 model refuses the turret one' % Path(f).name)
check(fresh >= 2 and beside >= 2, 'E tried on %d saves without a Caracara 4x4 and %d beside a plain one' % (fresh, beside))

# 2.1.13 (the lead, 2026-12-19): the two turret builds were tested on the owner's PS5 as 2.1.10 wrote them (TEST 12A, 12B):
# whatever the catalog's looks do now (a look of a model whose card is a one-off takes the plain preset 0, test_standouts E2),
# they write the very same bytes as release-2.1.10, the card's preset 1220ebb7 too: byte for byte, on a save without a
# Caracara 4x4 and on one beside a plain one (testdata vehicles save01, save09). So a save with one still refuses a second
# Truth & Justice Caracara, by the rule of 2.1.10
import io, random, subprocess, tarfile, tempfile, shutil   # noqa: E402
OLD210 = 'release-2.1.10'
TD = HERE.parent / 'testdata' / 'vehicles'
tmp = Path(tempfile.mkdtemp(prefix='garage_air_210_'))
try:
    excl = ['engine/rims/mods', 'engine/rims/thumbs', 'engine/rims/cars', 'engine/rims/clothes', 'engine/neon/pictures', 'engine/testdata']
    tar = subprocess.run(['git', '-C', str(HERE.parent), 'archive', OLD210, 'engine'] + [':(exclude)' + x for x in excl],
                         capture_output=True, check=True, timeout=600).stdout
    with tarfile.open(fileobj=io.BytesIO(tar)) as t:
        t.extractall(tmp, filter='data')
    # the new car's record key, row guid and serial come from money._RNG: one seed for both engines, so the bytes can be compared
    OLD_TUR = ("import sys, random; sys.path.insert(0, sys.argv[1]); import money, neon_vehicles as nv, garage_air as ga; money._RNG = random.Random(80); "
               "b = open(sys.argv[2], 'rb').read(); e = ga.extra()[sys.argv[3]]; sys.stdout.buffer.write(nv.add_phone_cars(b, ['caracara4x4|x=' + e['hex']])[0])")
    rng = money._RNG
    same = []
    for f in ('save01.dat', 'save09.dat'):
        for k, e in sorted(ex.items()):
            r = subprocess.run([sys.executable, '-I', '-B', '-c', OLD_TUR, str(tmp / 'engine'), str(TD / f), k], capture_output=True, timeout=900)
            old = r.stdout if not r.returncode else None
            money._RNG = random.Random(80)
            try:
                new = nv.add_phone_cars((TD / f).read_bytes(), ['caracara4x4|x=' + e['hex']])[0]
            finally:
                money._RNG = rng
            snew = state(new)
            tp = [nv._row_preset(snew, r_) for r_, k_ in enumerate(snew['row_keys']) if k_ and (snew['by_key'].get(k_) or {}).get('model') == cara['hash']
                  and ga.APC_TURRET in (nv._parts_of(snew['by_key'][k_]['blob']) or ())]
            same.append((f, k, old is not None and old == new, tp))
            check(old is not None and old == new and tp == [cara['build']['preset']],
                  'E %s on %s: the same bytes as release-2.1.10 (the PS5-tested turret build), preset 1220ebb7' % (k, f), (len(old or b''), len(new), tp, r.stderr[-200:]))
    b9 = (TD / 'save09.dat').read_bytes()
    nt = nv.add_phone_cars(b9, ['caracara4x4|x=' + ex['caracara4x4_apcturret']['hex']])[0]
    check(raises('phone_duplicate', nv.add_phone_cars, nt, ['caracara4x4']),
          'E save09 with the turret Caracara (preset 1220ebb7, as 2.1.10): a second Truth & Justice Caracara is refused, as in 2.1.10')
finally:
    shutil.rmtree(tmp, ignore_errors=True)

# ---------------------------------------------------------------- F: 2.1.24 the Armed Brigade, the Ridgway as it is, no Garda
BRIG, RIDG, GARDA = 0x5a9ec131, 0x45990315, 0xf0e46aee
GUN = {'brigade': 0x4dabe7f6, 'ridgway': 0x341de5d4}
turrets = lambda h: set(ce.load()['cars'][h].get('turret') or ())
check(turrets(BRIG) == {GUN['brigade']} and turrets(RIDG) == {GUN['ridgway'], 0xdf4d406f} and turrets(GARDA) == {0xf412faf2},
      'F the turrets are the ones the Car Editor lists for each model')
check([nv.joaat(n) for n in ('brigade_turret_1mod', 'ridgway_turret_mod', 'coastguard_base_turret1')] == [GUN['brigade'], GUN['ridgway'], 0xf412faf2],
      'F and their numbers are the game\'s own names of them')
bp, plain = arm['brigade']['parts'], [p & M32 for p in cat['offer']['brigade']['build']['parts']]
places = [ce.place_of(w) for w in bp]
check(GUN['brigade'] in bp and not turrets(BRIG) & set(plain) and places.count('turret') == 1 and {'rims', 'tyres'} <= set(places) and len(set(bp)) == len(bp) == 117
      and not nv.places_twice(bp, bp) and not {0x41c9fac3, *nv.TRACKER_PARTS, *vdoc.MIL_WORDS} & set(bp) and info['armed']['brigade']['weapons'] == 1,
      'F the Armed Brigade: one turret, which the normal one lacks, its wheels, one word per place, no marker, no tracker')
check(hashlib.sha1(bytes.fromhex(ga.MORE[BRIG]['parts_hex'])).hexdigest() == 'add3a2d86885f75b612039edb82dc16cddca12f0',
      'F the Armed Brigade: the list as it was read from the game\'s configuration 2 (2026-12-21), nothing changed since')
foreign = [w for w in bp if ce.place_of(w) in ('turret', 'chassis', 'bodyshell', 'bumper_f', 'bonnet', 'grill', 'cargo', 'livery', 'badges_sticker') and not ce.own(BRIG, w)]
check(not foreign, 'F the Armed Brigade: its body parts are the Brigade\'s own', ['%08x' % w for w in foreign])
check(ga.stock() == info['stock'] == ['ridgway'] and 'ridgway' not in arm and GUN['ridgway'] in [p & M32 for p in cat['offer']['ridgway']['build']['parts']],
      'F the Ridgway comes with its gun turret as it is: named as armed, no second card with the same car')
# fails closed: a damaged list, a car's tracker word in it, or a Ridgway build without its gun is never offered as armed
keep, more, st0 = dict(ga._ARMED), dict(ga.MORE), dict(ga.STOCK)
try:
    for what, d in (('a word too few', {'parts_hex': more[BRIG]['parts_hex'][:-8]}), ('another spec', {'spec': 0x12345678}), ('no turret in it', {'weapons': (0x07b616d2,)}),
                    ('another car\'s hash', {'model': RIDG})):
        ga.MORE = {BRIG: dict(more[BRIG], **d)}
        ga._ARMED.clear()
        check('brigade' not in ga.armed() and len(ga.armed()) == 5, 'F a damaged Brigade entry (%s) is left out, the other five stay' % what, sorted(ga.armed()))
    ga.STOCK = {'ridgway': 0xdf4d406f, 'coastguard': 0xf412faf2, 'brigade': GUN['brigade']}
    check(ga.stock() == [], 'F only a build that holds the gun is named as armed', ga.stock())
finally:
    ga.MORE, ga.STOCK = more, st0
    ga._ARMED.clear()
    ga._ARMED.update(keep)
# the Garda: a boat without a build in our catalog; the editor offers no boat (Scooter Bros does not deliver them)
g = cat['by_hash'][GARDA]
check(g['id'] == 'coastguard' and g['class'] == 'Boat' and 'coastguard' not in cat['offer'] and not [i for i, m in cat['offer'].items() if m.get('class') == 'Boat']
      and nv.pick_entry('coastguard') is None and raises('not_in_catalog', nv.add_phone_cars, saves[0][1], ['coastguard']),
      'F the Garda is a boat: no boat is on the list, and the writer refuses it')
f_n = {'brigade': 0, 'ridgway': 0}
for n, (f, b) in enumerate(saves):
    owned = set(nv.owned_ids(b))
    ids = [i for i in ('brigade', 'ridgway') if i not in owned]
    ph = next((x for x in money.scan(b, POL)['items'] if x['kind'] == 'phonecars'), None)
    if not ids or not ph:
        continue
    pick = [i + ('|x=' + info['armed'][i]['x'] if i in info['armed'] else '') for i in ids]        # what the page sends (ui/app.js scAddArmed, scAdd)
    try:
        nb, _ = money.patch(b, [{'src': 'phone', 'inv': 0, 'idx': 0, 'value': ph['value'], 'newValue': ph['value'] + len(ids), 'pick': pick}], POL)
    except money.SaveError as e:
        check(False, 'F save %02d: %s added as the page sends them' % (n, ids), e)
        continue
    s0, s1 = state(b), state(nb)
    old = {r['key'] for r in s0['recs']}
    new = [r for r in s1['recs'] if r['key'] not in old]
    check(len(new) == len(ids) and s1['rows'] == s0['rows'] + len(ids) and all(r['key'] in s1['row_keys'] for r in new)
          and all(s1['by_key'][r['key']]['blob'] == r['blob'] for r in s0['recs']), 'F save %02d: %d new car(s), every other car as it was' % (n, len(ids)))
    for i in ids:
        r = next((x for x in new if x['model'] == cat['offer'][i]['hash']), None)
        p = [w & M32 for w in nv._parts_of(r['blob'])] if r else []
        want = nv._no_plate_words(bp) if i == 'brigade' else [w & M32 for w in cat['offer'][i]['build']['parts'] if w != nv.OMITTED_PART]
        check(p == want and p.count(GUN[i]) == 1 and [ce.place_of(w) for w in p].count('turret') == 1 and ga.fuel_of(r['blob']) == 1.0, 'F save %02d %s: read back with its turret, whole and in order, a full tank' % (n, i))
        f_n[i] += 1
    new_ids = {'%08x' % r['key'] for r in new}
    worse = {p['id'] for p in sd.scan(nb)['problems']} - {p['id'] for p in sd.scan(b)['problems']}
    check(not [x for x in worse if any(k in x for k in new_ids)], 'F save %02d: Save Doctor has nothing to say about them' % n, sorted(worse)[:4])
    check(nv.remove_phone_cars(nb, [r['key'] for r in new])[0] == b, 'F save %02d: taken out again, the save is as it was, byte for byte' % n)
check(f_n['brigade'] >= 15 and f_n['ridgway'] >= 15, 'F tried on 15 or more real saves each', f_n)
# beside a plain Brigade the save has already: the Armed one is a second car of that model (as a turret Caracara, E), never twice
pair = 0
for f in sorted(glob.glob(SAVE_GLOB)):
    if '.secrets' in f or pair >= 3:
        continue
    b = Path(f).read_bytes()
    h = hashlib.sha1(b).hexdigest()
    if h in seen or len(b) < 100000:
        continue
    seen.add(h)
    try:
        if 'brigade' not in nv.owned_ids(b) or (nv.phone_state(b, 'rows', None, True).get('room') or 0) < 1 \
                or any(GUN['brigade'] in (nv._parts_of(r['blob']) or ()) for r in state(b)['recs'] if r['model'] == BRIG):
            continue
    except (money.SaveError, ValueError, KeyError, IndexError, TypeError):
        continue
    look = 'brigade|x=' + info['armed']['brigade']['x']
    nb, log = nv.add_phone_cars(b, [look])
    two = [r for r in state(nb)['recs'] if r['model'] == BRIG]
    check(len([r for r in two if GUN['brigade'] in nv._parts_of(r['blob'])]) == 1 and raises('phone_duplicate', nv.add_phone_cars, nb, [look])
          and nv.remove_phone_cars(nb, [v['key'] for v in log['vehicles']])[0] == b, 'F %s: the Armed Brigade beside a plain one, never twice, and out again' % Path(f).name)
    pair += 1
print('F: brigade on %d saves, ridgway on %d, beside a plain Brigade on %d' % (f_n['brigade'], f_n['ridgway'], pair))

print('%d passed, %d failed (%.1f s)' % (len(PASS), len(FAIL), time.time() - T0))
sys.exit(1 if FAIL else 0)
