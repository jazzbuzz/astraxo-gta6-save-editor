# -*- coding: utf-8 -*-
# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
"""2.1.8 Any part on any car (Trial; the owner, 2026-12-18: "Even like parts that doesn't go on the car, people still can add
them, but they say like not tested yet") on about 20 real saves of this PC. Saves are read only: every change is in memory; no
PS5, no network.

  A rules    car_editor.may(anyway=True): only own_only (a place nobody proved), no_place and bike go, and only in any_places;
             what is known to break stays refused (another model's body, chassis or turret; wheels; paint, plate, tracker, wear
             and dirt; the police kit; two body shells; more than 211 words; every part of another model on an aircraft, a boat
             or a bicycle; a part only aircraft have); plan(anyway=) refuses a word it does not put on; the page carries
             anyPlaces, anyBike and anyAir
  W writers  per car of ~20 saves: up to 3 parts may() refuses only as untested, written with f= and a= by
             neon_vehicles.tune_cars (the tune ui/app.js studioPick makes); read back with ours and Save Garage's reader; the
             rest of the record and every other car byte for byte; the log counts them ('any'); Save Doctor finds nothing new;
             then Undo (the old words again) gives the old record back; the same parts without a= are refused by the writer
  K          what is known to break, sent with a= through the writer on real cars: refused (not_in_catalog); a new car of the
             list (pick_entry) takes an untested part only with a=

    python -I -X utf8 engine/test_car_any.py [--saves 20]"""
import collections, random, re, struct, sys, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import car_editor as ce, money, neon_vehicles as nv, save_doctor as sd, test_car_editor as tce       # noqa: E402
from sgx import garage as sg                                                                         # noqa: E402

OK = BAD = 0
FAILS = []
COUNT = collections.Counter()


def check(x, what, extra=None):
    global OK, BAD
    if x:
        OK += 1
    else:
        BAD += 1
        if len(FAILS) < 40:
            FAILS.append('%s %s' % (what, '' if extra is None else str(extra)[:300]))


def hx(w):
    return '%08x' % (w & 0xffffffff)


def read(b):
    _, secs, _, _, _, ii, iv = nv._sections(b)
    return nv._state(secs[ii], secs[iv])


def tail(raw):
    t = sg.record_tlvs(raw)
    return None if t is None else (raw[16:26], [(tag, flag, raw[o:o + n]) for tag, o, n, flag in t])


def problems(b):
    x = sd.scan(b)
    return {p['id'] for p in x.get('problems') or () if p.get('level') != 'tip'}


# ---------------------------------------------------------------- A the rules
def case_rules():
    print('-- A rules', flush=True)
    cat, L = nv.catalog_data()['offer'], ce.load()
    ap = ce.any_places()
    check(len(ap) >= 60 and {'bumper_f', 'bumper_r', 'spoiler', 'skirts', 'bonnet', 'roof', 'exhaust', 'grill', 'wing_l', 'wing_r', 'bullbars',
                             'roof_attachments', 'arch_covers', 'lights_roof', 'sidesteps', 'splitter', 'diffuser'} <= ap,
          'A every kind of body part the owner named is an any place (bumpers, spoilers, skirts, hoods, roofs, exhausts, grilles, fenders, lights, bars, racks, arches)', sorted(ap)[:20])
    check(not ap & {'livery', '46268fee', 'chassis', 'bodyshell', 'heli_body', 'turret', 'rims', 'tyres', 'plate_base', 'cargo', 'kits', 'wear', 'dirt'}
          and not any(re.fullmatch(r'[0-9a-f]{8}', s) for s in ap), 'A never a paint job, sticker, body, wheel, plate, cargo, wear word or a place without a name')
    # the three untested refusals go with anyway, in any place; what is known to break stays, for every word of every list on a
    # 4x4 (Caracara 4x4), a sports car (Tempesta), a motorcycle (Sanchez) and an aircraft (Buzzard)
    picks = {}
    for i, m in cat.items():
        picks.setdefault(m['hash'] & 0xffffffff, m)
    lifted, kept, total = collections.Counter(), collections.Counter(), 0
    import car_guns
    GUNS, guns = set(car_guns.WORDS), collections.Counter()
    check(len(GUNS) == 10 and all(ce.may(0x1044926f, 'super', w) and ce.may(0x1044926f, 'super', w ^ 1, anyway=True) == 'unknown' for w in GUNS), 'A ten guns, none without the yes')
    for h in (0xf3a5f200, 0x1044926f, 0x2ef89e46, 0x2f03547b):
        m = picks.get(h)
        if m is None:
            continue
        kind, fac = nv.body_kind(m), [p & 0xffffffff for p in m['build']['parts']]
        for o in L['cars'].values():
            for s, ws in o.items():
                for w in ws[:4]:
                    a = ce.may(h, kind, w, fac, fac)
                    z = ce.may(h, kind, w, fac, fac, anyway=True)
                    total += 1
                    if a and w in GUNS:                 # 2.1.25 Guns on any vehicle: the one exception, the ten guns by name, never on an aircraft
                        guns[(kind, z is None)] += 1
                        check((z is None) == (kind not in ce.AIR + ('boat',)), 'A a gun of an armed vehicle goes on every road vehicle with the yes, never on an aircraft', (hx(h), s, hx(w), a, z))
                        continue
                    if a and not z:
                        lifted[a] += 1
                        check(a in ce.ANY_WHY and s in ce.any_places() and kind not in ce.AIR + ce.OWN_ONLY and w not in ce.air_only(),
                              'A only an untested refusal goes, in an any place', (hx(h), s, hx(w), a))
                    elif a:
                        kept[a if a == z else '%s->%s' % (a, z)] += 1
                        check(z == a or (a in ce.ANY_WHY and z in ce.ANY_WHY + ('too_many',)), 'A anyway never changes a known refusal', (hx(h), s, hx(w), a, z))
                    else:
                        check(z is None, 'A what goes on goes on with anyway too', (hx(h), hx(w), z))
    print('   %d judgements: lifted %s; still refused %s' % (total, dict(lifted), dict(kept.most_common(8))))
    check(lifted['no_place'] > 100 and lifted['own_only'] > 100, 'A many untested parts are offered now', dict(lifted))
    check(kept['not_foreign'] > 0 and kept['never'] > 0 and kept['own_only'] > 0, 'A the known-bad refusals are there and stay', dict(kept))
    # one by one, the known-bad
    tempesta, buzzard, bmx = 0x1044926f, 0x2f03547b, 0x43779c54
    shell = next(w for o in L['cars'].values() for w in o.get('bodyshell', ()) if not ce.own(tempesta, w))
    check(ce.may(tempesta, 'super', shell, anyway=True) == 'not_foreign', 'A another model\'s body shell never (crash study 3c)')
    chassis = next(w for h, o in L['cars'].items() if h != tempesta for w in o.get('chassis', ()))
    check(ce.may(tempesta, 'super', chassis, anyway=True) == 'not_foreign', 'A another model\'s chassis never')
    check(ce.may(0x36f2d2cf, 'sedan', 0x5d95d924, anyway=True) == 'police_kit' and ce.may(0x0bba2261, 'sports', 0xb7ec0dd7, anyway=True) == 'police_kit',
          'A another model\'s police light bar never (crash study 3b)')
    rim = next(iter(nv.rims_data()['rims']))
    check(ce.may(tempesta, 'super', rim & 0xffffffff, anyway=True) in ('never', 'unknown'), 'A a rim never by f= (r= does rims)')
    bump = next(w for h, o in L['cars'].items() if h != buzzard for w in o.get('bumper_f', ()))
    check(ce.may(buzzard, 'helicopter', bump, anyway=True) == 'own_only', 'A nothing of another model on an aircraft (it never came)')
    check(ce.may(bmx, 'bicycle', bump, anyway=True) == 'own_only', 'A nothing of another model on a bicycle')
    # a part only aircraft have, refused on a car as untested: Any part on any car does not let it on
    air = [w for w in sorted(ce.air_only()) if ce.may(tempesta, 'super', w) in ce.ANY_WHY and ce.place_of(w) in ce.any_places()]
    check(air and all(ce.may(tempesta, 'super', w, anyway=True) is not None for w in air), 'A a part only aircraft have: never by Any part on any car', len(air))
    try:
        ce.plan([], tempesta, 'super', [bump], (), None, (), anyway=[bump, chassis])
        check(False, 'A plan refuses an anyway word it does not put on')
    except ValueError as e:
        check(str(e) == 'unknown', 'A plan refuses an anyway word it does not put on', str(e))
    import json
    pg = json.loads(ce.page())
    check(set(pg['anyPlaces']) == ap and 'bike_forks' in pg['anyBike'] and len(pg['anyAir']) == 8 * len(ce.air_only()), 'A the page gets anyPlaces, anyBike and anyAir')


# ---------------------------------------------------------------- W the writer on real cars
def untested_for(rec, kind, parts, factory, rnd, most=3):
    """Up to `most` words of other models may() refuses only as untested on this car, in places it has none of yet or one other."""
    L, out, used = ce.load(), [], set()
    places = sorted(ce.any_places())
    rnd.shuffle(places)
    for s in places:
        if len(out) >= most:
            break
        if any(ce._clash(s, x) or s == x for x in used):
            continue
        words = sorted({w for h, o in L['cars'].items() if h != ce.base_model(rec['model']) for w in o.get(s, ())})
        rnd.shuffle(words)
        rest = [p for p in parts if ce.place_of(p) != s]
        for w in words[:40]:
            a = ce.may(rec['model'], kind, w, rest, factory)
            if a in ce.ANY_WHY and ce.may(rec['model'], kind, w, rest, factory, anyway=True) is None and w not in parts:
                out.append(w)
                used.add(s)
                break
    return out


def case_writers(n_saves):
    print('-- W writers on real cars (%d saves)' % n_saves, flush=True)
    files, used, rnd = tce.saves(), [], random.Random(218)
    stride = max(1, len(files) // (n_saves * 2))
    why_seen = collections.Counter()
    for k, f in enumerate(files):
        if k % stride or len(used) >= n_saves:
            continue
        try:
            b = f.read_bytes()
            st = read(b)
        except Exception:
            continue
        if st['why'] == 'layout' or not st['recs']:
            continue
        keys, n_cars = set(st['row_keys']), 0
        before = None
        for rec in st['recs']:
            if n_cars >= 3 or nv._model_id(rec['model']) is None or not nv._tunable(rec, keys):
                continue
            rs = [x for x in range(st['rows']) if st['row_keys'][x] == rec['key']]
            e, factory = nv._factory_of(rec, nv._row_preset(st, rs[0]))
            factory = [p & 0xffffffff for p in factory]
            kind = nv.car_kind(e, rec['model'])
            if kind in ce.AIR + ce.OWN_ONLY:
                continue
            parts = [p & 0xffffffff for p in nv._parts_of(rec['blob'])]
            ws = untested_for(rec, kind, parts, factory, rnd)
            if not ws:
                COUNT['a car with no untested part to try'] += 1
                continue
            for w in ws:
                why_seen[ce.may(rec['model'], kind, w, [p for p in parts if ce.place_of(p) != ce.place_of(w)], factory)] += 1
            n_cars += 1
            if before is None:
                before = problems(b)
                used.append(f.name)
            key, f_txt = hx(rec['key']), ','.join(hx(w) for w in ws)
            # without a=: the writer refuses (as before 2.1.8)
            try:
                nv.tune_cars(b, [key + '|f=' + f_txt])
                check(False, 'W untested parts without a= are refused by the writer', (f.name, key, f_txt))
            except money.SaveError as x:
                check(str(x) == 'not_in_catalog', 'W untested parts without a= are refused by the writer', str(x))
            # with a=: written, read back two ways, nothing else changed
            try:
                new, log = nv.tune_cars(b, [key + '|f=' + f_txt + '|a=' + f_txt])
            except money.SaveError as x:
                check(False, 'W untested parts with a= are written', (f.name, key, f_txt, str(x)))
                continue
            st2 = read(new)
            raw1, raw2 = rec['blob'], st2['by_key'][rec['key']]['blob']
            got = [p & 0xffffffff for p in nv._parts_of(raw2)]
            plan = ce.plan(parts, rec['model'], kind, ws, (), None, factory, ws)
            check(got == plan[0], 'W our reader gives the words plan() says', (f.name, key))
            check(all(w in got for w in ws), 'W every untested part is on')
            check(ce.doubled(got) <= ce.doubled(parts), 'W no place holds two parts', sorted(ce.doubled(got) - ce.doubled(parts)))
            sgw = sg.record_words(raw2)
            check(sgw is not None and [w & 0xffffffff for w in sgw] == got, 'W Save Garage\'s reader gives the same words')
            check(tail(raw1) is not None and tail(raw1)[1] == tail(raw2)[1] and raw1[16:26] == raw2[16:26], 'W nothing else in the record changed (plate, damage, place, footer)')
            check(all(a['blob'] == z['blob'] for a, z in zip(st['recs'], st2['recs']) if a['key'] != rec['key']) and len(st['recs']) == len(st2['recs']), 'W every other car byte for byte')
            check(len(raw2) == len(raw1) + 4 * (len(got) - len(parts)) and struct.unpack_from('<I', raw2)[0] == len(raw2), 'W the record length is right')
            car = log['cars'][0]
            check((car.get('editor') or {}).get('any') == len(ws), 'W the log counts the untested parts (any)', car.get('editor'))
            new_problems = problems(new) - before
            check(not new_problems, 'W Save Doctor finds nothing new', sorted(new_problems))
            COUNT['written: untested parts on a car'] += 1
            COUNT['untested parts written'] += len(ws)
            # Undo: the old word of each place again (with a= where that word is untested too), off where the car had none
            back_f = [x for x in parts if x not in got]
            back_d = [w for w in got if w not in parts and ce.place_of(w) not in {ce.place_of(x) for x in back_f}]
            if set(back_d) & set(factory):
                COUNT['undo: a factory word the record lacked (never taken off)'] += 1
                continue
            back_a = [x for x in back_f if ce.may(rec['model'], kind, x, [p for p in got if ce.place_of(p) != ce.place_of(x)], factory) is not None]
            t2 = key + ('|f=' + ','.join(hx(w) for w in back_f) if back_f else '') + ('|d=' + ','.join(hx(w) for w in back_d) if back_d else '') + ('|a=' + ','.join(hx(w) for w in back_a) if back_a else '')
            try:
                b3, _ = nv.tune_cars(new, [t2])
            except money.SaveError as x:
                check(False, 'W Undo is written', (f.name, key, t2[:120], str(x)))
                continue
            raw3 = read(b3)['by_key'][rec['key']]['blob']
            w1, w3 = [p & 0xffffffff for p in nv._parts_of(raw1)], [p & 0xffffffff for p in nv._parts_of(raw3)]
            extra = set(w3) - set(w1)
            if extra and extra <= set(factory) and not set(w1) - set(w3):
                COUNT['undo: back to the factory word (the editor\'s rule)'] += 1
                continue
            check(sorted(w1) == sorted(w3) and tail(raw1) == tail(raw3), 'W Undo gives the old words and the old record', (f.name, key, [hx(x) for x in set(w1) ^ set(w3)][:6]))
            check(not problems(b3) - before, 'W Save Doctor finds nothing new after Undo')
            COUNT['undone'] += 1
    print('   saves: %d; the untested refusals the parts had: %s' % (len(used), dict(why_seen)))
    for k, v in sorted(COUNT.items()):
        print('   %-62s %d' % (k, v))
    check(len(used) >= min(n_saves, 15), 'W enough saves', len(used))
    check(COUNT['written: untested parts on a car'] >= 20 and COUNT['undone'] >= 10, 'W written and undone on enough cars', dict(COUNT))
    return used


# ---------------------------------------------------------------- K known-bad through the writer, and a new car
def case_known_bad(names):
    print('-- K known-bad parts with a= through the writer', flush=True)
    L = ce.load()
    done = collections.Counter()
    for f in tce.saves():
        if f.name not in names or sum(done.values()) >= 24:
            continue
        b = f.read_bytes()
        st = read(b)
        keys = set(st['row_keys'])
        for rec in st['recs']:
            if nv._model_id(rec['model']) is None or not nv._tunable(rec, keys):
                continue
            kind = nv.car_kind(None, rec['model'])
            parts = [p & 0xffffffff for p in nv._parts_of(rec['blob'])]
            base = ce.base_model(rec['model'])
            bad = {
                'shell': next((w for h, o in L['cars'].items() if h != base for w in o.get('bodyshell', ()) if w not in parts), None),
                'chassis': next((w for h, o in L['cars'].items() if h != base for w in o.get('chassis', ()) if w not in parts), None),
                'police': 0x5d95d924 if 0x5d95d924 not in parts and not ce.own(rec['model'], 0x5d95d924) else None,
                'air': next((w for w in sorted(ce.air_only()) if ce.place_of(w) in ce.any_places() and w not in parts and ce.may(rec['model'], kind, w, parts, parts) in ce.ANY_WHY), None),
                'paint': next((w for w in sorted(L['home']) if (L['home'][w] or '').startswith('paint1_type') and w not in parts and not ce.own(rec['model'], w)), None)}
            for what, w in bad.items():
                if w is None or done[what] >= 4:
                    continue
                t = hx(rec['key']) + '|f=' + hx(w) + '|a=' + hx(w)
                try:
                    nv.tune_cars(b, [t])
                    check(False, 'K %s with a= is refused by the writer' % what, (f.name, t))
                except money.SaveError as x:
                    check(str(x) == 'not_in_catalog', 'K %s with a= is refused by the writer' % what, str(x))
                done[what] += 1
            # a= with a word that is not one of f=, and a= alone
            fw = next((p for p in parts if ce.place_of(p)), None)
            if fw is not None and done['a-not-f'] < 3:
                for t in (hx(rec['key']) + '|a=' + hx(fw), hx(rec['key']) + '|f=' + hx(fw) + '|a=' + hx(fw) + ',' + hx(0x5d95d924)):
                    try:
                        nv.tune_cars(b, [t])
                        check(False, 'K a= must be words of f=', t)
                    except money.SaveError as x:
                        check(str(x) == 'not_in_catalog', 'K a= must be words of f=', str(x))
                done['a-not-f'] += 1
    print('   refused through the writer: %s' % dict(done))
    check(all(done[k] >= 1 for k in ('shell', 'chassis', 'air', 'a-not-f')), 'K each kind tried at least once', dict(done))
    # a new car of the list: the untested part only with a=
    cat = nv.catalog_data()['offer']
    m = next(m for i, m in sorted(cat.items()) if m['hash'] & 0xffffffff == 0xf3a5f200 and not i.endswith(nv.POLICE_SUFFIX) and nv.PV_SEP not in i)
    kind, fac = nv.body_kind(m), [p & 0xffffffff for p in m['build']['parts']]
    w = next(w for o in ce.load()['cars'].values() for w in o.get('spoiler', ()) if ce.may(m['hash'], kind, w, fac, fac) in ce.ANY_WHY and ce.may(m['hash'], kind, w, fac, fac, anyway=True) is None)
    check(nv.pick_entry(m['id'] + '|f=' + hx(w)) is None, 'K a new Caracara 4x4 without a=: the untested spoiler is refused')
    e = nv.pick_entry(m['id'] + '|f=' + hx(w) + '|a=' + hx(w))
    check(e is not None and w in [p & 0xffffffff for p in e['build']['parts']] and (e.get('custom') or {}).get('editor', {}).get('any') == 1 and not e.get('refused'),
          'K with a=: on the new car, counted as untested', e and e.get('custom'))


def main(argv):
    n = int(argv[argv.index('--saves') + 1]) if '--saves' in argv else 20
    t0 = time.time()
    case_rules()
    names = case_writers(n)
    case_known_bad(set(names))
    for x in FAILS:
        print('    FAIL', x)
    print('test_car_any: %d passed, %d failed (%.0f s)' % (OK, BAD, time.time() - t0))
    return 1 if BAD else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
