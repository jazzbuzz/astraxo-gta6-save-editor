# -*- coding: utf-8 -*-
# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
"""Tests of Wraps & stickers (Trial, 2026-12-16): engine/wraps.py, engine/neon/wraps.json and the body colour rule in car_editor.
Real saves are read from this PC, changed in memory only (a copy of their bytes) and read back; nothing is written to disk, no
PS5 and no network is used.

  python -I -X utf8 engine\\test_wraps.py [--saves <json {sha: [path, ..]}>] [--max N]

A  the data: every word sits in its place, every name is the game's text, the internal name or our own words (marked)
B  what may go on: a factory colour of the model yes, another model's colour no, a colour can come off again
C  real saves: a wrap, a paint design, company writing, every sticker, badge and sign place, a factory paint, the body colours and
   a paint type put on through the Car Editor's normal way (a tune with f= and t=, neon_vehicles.tune_cars and car_editor.plan),
   written, read back with our reader and Save Garage's (engine/sgx/garage.py), every other car and every other byte of the
   record the same; then undone (the old words back) and compared byte for byte."""
import json, os, random, struct, sys, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import car_editor as ce, money, neon_vehicles as nv, wraps  # noqa: E402
from sgx import garage as sgg  # noqa: E402

OK = BAD = 0
SAVES = str(Path.home() / 'Desktop' / 'gta6-save-editor-main' / 'build_out' / 'saves_here.json')      # made by tools/saves_here.py


def check(x, what, extra=None):
    global OK, BAD
    if x:
        OK += 1
    else:
        BAD += 1
        print('    FAIL', what, '' if extra is None else str(extra)[:400])


def data():
    print('-- A the data')
    d = wraps.load()
    check(d is not None and d['format'] == 'astra-wraps/1', 'A wraps.json is there and ours')
    names = {int(w, 16): n for w, n in ce.raw()['names'].items()}
    places = {p for p, _, _ in d['places']}
    wrong = [w for w, x in d['w'].items() if ce.place_of(int(w, 16)) not in places]
    check(not wrong, 'A every word belongs to one of the panel\'s places', wrong[:5])
    bad = [w for w, x in d['w'].items() if x[1] == 'g' and names.get(int(w, 16)) != x[0]]
    check(not bad, 'A a name marked as the game\'s text is the game\'s text', bad[:5])
    check(all((x[0] == '') == (x[1] == '') for x in d['w'].values()), 'A a word has a name exactly when it has a source')
    check(all(x[2] in ('Racing', 'Camo', 'Flames', 'Stripes', 'Company', 'Art', 'Plain', 'Other') for x in d['w'].values()), 'A kinds')
    own = [(h, p, w) for h, o in d['cars'].items() for p, x in o.items() for w in wraps._words(x) if w not in d['w']]
    check(not own, 'A every word of a car is in the word list', own[:5])
    lists = ce.load()['cars']
    lost = [(h, p) for h, o in lists.items() for p, ws in o.items() if p in places
            and not {'%08x' % w for w in ws} <= set(wraps._words(d['cars'].get('%08x' % h, {}).get(p, '')))]
    check(not lost, 'A every word of a car\'s own list is offered for it', lost[:5])
    r = wraps.for_car('36f2d2cf', more=True)
    check(r and r['ok'] and r['places'][0][0] == 'paint1_colour' and r['finishes'], 'A the panel\'s answer for a car')
    check(wraps.for_car('xyz') is None and wraps.for_car(None) is None, 'A a model that does not check: no answer')
    by = {}
    for w, x in d['w'].items():
        q = by.setdefault(ce.place_of(int(w, 16)), [0, 0, 0])
        q[0] += 1; q[1] += bool(x[0]); q[2] += x[4]
    print('    words / named / drawn:', ', '.join('%s %d/%d/%d' % (p, *by.get(p, (0, 0, 0))) for p, _, _ in d['places']))


def rules():
    print('-- B what may go on')
    d = wraps.load()
    car = next(h for h, o in d['cars'].items() if 'paint1_colour' in o and len(wraps._words(o['paint1_colour'])) > 1)
    mh = int(car, 16)
    mine = [int(w, 16) for w in wraps._words(d['cars'][car]['paint1_colour'])]
    other = next(int(w, 16) for h, o in d['cars'].items() for w in wraps._words(o.get('paint1_colour', '')) if int(w, 16) not in mine)
    check(ce.may(mh, 'car', mine[0]) is None and wraps.factory_colour(mh, mine[0]), 'B a factory colour of the model may go on')
    check(ce.may(mh, 'car', other) is None and not wraps.factory_colour(mh, other), 'B a common colour of the game may go on too (not the model\'s factory one)')
    check(ce.may(mh, 'car', 0x12345678) == 'unknown' and not wraps.known_colour(mh, mine[0] ^ 1), 'B a word that is no colour')
    t = 0xfb76ceb1                                   # cmn_paint1_type_gloss
    check(ce.place_of(t) == 'paint1_type' and ce.may(mh, 'car', t) == 'never', 'B a paint type word alone still may not (t= does the three)')
    parts = [mine[0]]
    check(ce.plan(parts, mh, 'car', off=[mine[0]])[0] == [], 'B a colour can come off again')
    check(ce.plan(parts, mh, 'car', put=[mine[1]])[0] == [mine[1]], 'B one colour a place')
    import neon_vehicles as nvm
    bad, n = [], 0
    for m in list(nvm.catalog_data()['offer'].values())[::7]:
        kind, fac = nvm.body_kind(m), ['%08x' % (p & 0xffffffff) for p in m['build']['parts']]
        r = wraps.for_car('%08x' % m['hash'], True, kind, fac)
        for p in (r or {}).get('places', []):
            for row in p[3] + (p[4] if len(p) > 4 else []):
                n += 1
                why = ce.may(m['hash'], kind, int(row[0], 16), (), [int(w, 16) for w in fac])
                if why:
                    bad.append((m['id'], kind, row[0], why))
    check(n > 10000 and not bad, 'B the panel offers only what may go on (every kind, aircraft too): %d offers' % n, bad[:5])
    check(ce.may(mh, 'plane', mine[0]) == 'own_only' and ce.may(mh, 'plane', mine[0], (), [mine[0]]) is None, 'B an aircraft keeps its own colour')


def saves(path, n):
    out = []
    try:
        d = json.load(open(path, encoding='utf-8'))
        out = [Path(v[0]) for v in d.values() if v]
    except (OSError, ValueError):
        pass
    if not out:                                     # another PC: the test saves of the repository
        out = sorted((HERE / 'testdata').rglob('save*.dat'))
    random.Random(16).shuffle(out)
    return out[:n] if n else out


def read(b):
    _, secs, _, _, _, ii, iv = nv._sections(b)
    return nv._state(secs[ii], secs[iv]), secs[ii], secs[iv]


def rest(blob):
    """Every byte of a record but its length and section 1 (the parts)."""
    n = struct.unpack_from('<I', blob, 38)[0]
    return blob[4:26] + blob[42 + 4 * n:]


COLOURS = __import__('re').compile(r'^(paint[123]_colour|manufacturer_paint)$')
from sgx import garagemods as _gm  # noqa: E402
LOOSE_LIVERY = frozenset(int(x[k:k + 8], 16) for x in [_gm.LOOSE.get('livery', '')] if isinstance(x, str) for k in range(0, len(x), 8))
ORDER = ('livery', 'livery_roof', '46268fee', '080c1e2a', 'stickers_body_main', 'stickers_windscreen_rear', 'stickers_windows_side',
         'stickers_windscreen_front', 'stickers_bumper_rear', 'stickers_bumper_front', 'sticker', 'mudflaps_stickers', 'tyres_sidewall_sticker',
         'calipers_sticker', 'badges_sticker', 'badges', 'sign_mesh', 'manufacturer_paint', 'paint1_colour', 'paint2_colour', 'paint3_colour')


def real(path, most):
    print('-- C real saves')
    rnd, d = random.Random(7), wraps.load()
    files = done = undone = same_bytes = factory_back = sg_ok = rows_same = 0
    places_done, models, why_not, refused, t0 = {}, set(), {}, {}, time.time()
    too_many = 0
    sprays = liv_cars = liv_two = 0
    for f in saves(path, most):
        try:
            b = f.read_bytes()
            st, inv0, _ = read(b)
        except Exception:
            continue
        if st['why'] == 'layout' or not st.get('recs'):
            continue
        files += 1
        keys = set(st['row_keys'])
        cars = [r for r in st['recs'] if nv._model_id(r['model']) and nv._tunable(r, keys) and '%08x' % r['model'] in d['cars']]
        rnd.shuffle(cars)
        took = 0
        for rec in cars:
            if took >= 4 or (rec['model'] in models and rnd.random() < 0.8):
                continue
            k, mh = rec['key'], rec['model']
            parts = [p & 0xffffffff for p in nv._parts_of(rec['blob'])]
            r = next(x for x in range(st['rows']) if st['row_keys'][x] == k)
            e, factory = nv._factory_of(rec, nv._row_preset(st, r))
            factory = [p & 0xffffffff for p in factory]
            kind = nv.car_kind(e, mh)
            if kind in ce.AIR:
                continue
            now = {ce.place_of(p): p for p in parts if ce.place_of(p)}
            put = []
            for p in ORDER:
                ws = [int(w, 16) for w in wraps._words(d['cars']['%08x' % mh].get(p, ''))]
                # (not the factory's own word on a car without one there: d= could not take it off again, plan keeps the factory's)
                ws = [w for w in ws if w != now.get(p) and ce.may(mh, kind, w, parts, factory) is None and (p in now or w not in factory)]
                if ws:
                    put.append(rnd.choice(ws))
            # a paint type only where the car's own is a known one: else the old one can not be put back with t= (told in the report)
            t = '%08x' % rnd.choice(sorted(ce.garagepaint.FINISHES)) if ce.finish_now(parts) else None
            sprayed = nv._sprayed(st, r, nv._model_id(mh))
            colours = [w for w in put if COLOURS.match(ce.place_of(w) or '')]
            if sprayed and (colours or t):              # review S2: a Pay 'n' Spray car keeps its colour and its finish
                one = '%08x' % k + '|f=' + ','.join('%08x' % w for w in (colours or put)) + ('|t=' + t if t else '')
                try:
                    nv.tune_cars(b, [one])
                    check(False, 'C a colour or finish on a Pay \'n\' Spray car is refused', one[:70])
                except money.SaveError as x:
                    check(str(x) == 'paint_pns', 'C a colour or finish on a Pay \'n\' Spray car is refused', (one[:70], x))
                    sprays += 1
                put, t = [w for w in put if w not in colours], None
            if not put:
                continue
            # join 2026-12-16 (cars-fit): at most 211 words a car (car_editor.MAX_WORDS). A car near it (an Elegy with 209) can not
            # take three new colour places: the engine must refuse that tune, then the test puts on fewer words
            try:
                ce.plan(parts, mh, kind, put, (), t, factory)
            except ValueError as y:
                if str(y) == 'too_many':
                    over = '%08x' % k + '|f=' + ','.join('%08x' % w for w in put) + ('|t=' + t if t else '')
                    try:
                        nv.tune_cars(b, [over])
                        check(False, 'C a tune over 211 words a car is refused', over[:70])
                    except money.SaveError as x:
                        check(str(x) == 'not_in_catalog', 'C a tune over 211 words a car is refused', (over[:70], x))
                    too_many += 1
                    while put and len(put) + len(parts) > ce.MAX_WORDS:
                        put.pop()
                    if not put:
                        continue
            tune = '%08x' % k + '|f=' + ','.join('%08x' % w for w in put) + ('|t=' + t if t else '')
            try:
                new, log = nv.tune_cars(b, [tune])
            except money.SaveError as x:
                why_not[str(x)] = why_not.get(str(x), 0) + 1
                check(str(x) == 'car_rows_changed', 'C a wrap tune is written', (f.name[:6], tune[:70], x))
                continue
            took += 1
            models.add(mh)
            done += 1
            st2, inv2, _ = read(new)
            got = [p & 0xffffffff for p in nv._parts_of(st2['by_key'][k]['blob'])]
            want = ce.plan(parts, mh, kind, put, (), t, factory)[0]
            check(got == want and all(w in got for w in put), 'C read back: the words are on', (tune[:70],))
            check(all(sum(ce.place_of(p) == ce.place_of(w) for p in got) == 1 for w in put), 'C one word a place', tune[:70])
            # review S1/S7: a shared shop livery (Save Garage LOOSE) the place map may not know counts as a livery too
            livs = [p for p in got if ce.place_of(p) == 'livery' or p in LOOSE_LIVERY]
            if any(ce.place_of(w) == 'livery' for w in put):
                liv_cars += 1
                two = len(livs) > 1
                liv_two += two
                check(not two, 'C one livery on the car, shared shop liveries counted (cars-engine maps them)', (tune[:40], ['%08x' % p for p in livs]))
            for w in put:
                places_done[ce.place_of(w)] = places_done.get(ce.place_of(w), 0) + 1
            check(rest(st2['by_key'][k]['blob']) == rest(rec['blob']), 'C no other byte of the record changes', tune[:70])
            check(all(a['blob'] == z['blob'] for a, z in zip(st['recs'], st2['recs']) if a['key'] != k) and len(st['recs']) == len(st2['recs']),
                  'C every other car is byte for byte the same')
            sgw = sgg.record_words(st2['by_key'][k]['blob'])
            check(sgw is not None and [w & 0xffffffff for w in sgw] == got and sgg.record_plate(st2['by_key'][k]['blob'])[::2] == sgg.record_plate(rec['blob'])[::2],
                  'C Save Garage\'s reader reads the same words and plate', tune[:70])
            sg_ok += sgw is not None
            # undo: the old word back where there was one, off where there was none, the old paint type
            back = [now[ce.place_of(w)] for w in put if ce.place_of(w) in now]
            off = [w for w in put if ce.place_of(w) not in now]
            old_t = ce.finish_now(parts) if t else None
            undo = '%08x' % k + ('|f=' + ','.join('%08x' % w for w in back) if back else '') + ('|d=' + ','.join('%08x' % w for w in off) if off else '') \
                + ('|t=' + old_t if old_t else '')
            if '|' not in undo:
                continue
            try:
                b3, _ = nv.tune_cars(new, [undo])
            except money.SaveError as x:
                r2 = next(x for x in range(st2['rows']) if st2['row_keys'][x] == k)      # the factory the engine reads now
                f2 = [p & 0xffffffff for p in nv._factory_of(st2['by_key'][k], nv._row_preset(st2, r2))[1]]
                try:
                    ce.plan(got, mh, kind, back, off, old_t, f2)
                    why = 'plan ok'
                except ValueError as y:
                    why = str(y) + ('' if f2 == factory else ' (factory changed)')
                # the old word was one the rules do not let a user put on (a car word on a bike the game itself put there), or d= would
                # take off what the engine now reads as the factory's own word (_factory_of finds the closest build by the parts, so
                # a new colour can change it): the page's undo gives the saved bytes back instead; told, not hidden
                refused[why] = refused.get(why, 0) + 1
                # join 2026-12-16: + 'no_place' (cars-fit: a body part where the model has no such place, a rule reason like own_only)
                check(why.split(' ')[0] in ('bike', 'never', 'own_only', 'not_foreign', 'no_place'), 'C an undo the rules refuse says why (a colour that turned factory is a fail)', (undo[:70], x, why))
                continue
            undone += 1
            st3, inv3, _ = read(b3)
            blob3 = st3['by_key'][k]['blob']
            if blob3 == rec['blob']:
                same_bytes += 1
            else:
                end = [p & 0xffffffff for p in nv._parts_of(blob3)]
                extra = [p for p in end if p not in parts]
                build = {ce.place_of(p): p for p in factory if ce.place_of(p)}
                # d= puts the factory's own word back where the car had none of its own (car_editor.plan): that is the only allowed difference
                ok = sorted(p for p in end if p not in extra) == sorted(parts) and all(build.get(ce.place_of(p)) == p for p in extra)
                factory_back += ok and bool(extra)
                check(ok and rest(blob3) == rest(rec['blob']), 'C undo gives the same words (or the factory\'s own back)', (undo[:70], [('%08x' % p, ce.place_of(p)) for p in extra][:4]))
            rows_same += inv3 == inv0
        if files % 20 == 0:
            print('    %d saves, %d cars, %d s' % (files, done, time.time() - t0), flush=True)
    print('    %d saves, %d cars of %d models written and read back, %d undone: %d byte for byte, %d with the factory\'s own word back; '
          'inventory the same after undo %d; Save Garage read %d; not written %s; undo refused by the rules %s'
          % (files, done, len(models), undone, same_bytes, factory_back, rows_same, sg_ok, why_not, refused))
    print('    tunes over 211 words refused, then fewer words put on: %d' % too_many)
    print('    Pay \'n\' Spray cars refused a colour or finish: %d; livery put on %d cars, two liveries after it on %d (shared shop liveries)' % (sprays, liv_cars, liv_two))
    print('    places put on:', ', '.join('%s %d' % (p, places_done[p]) for p in ORDER if p in places_done))
    check(files >= 100 or most and most < 100, 'C at least 100 real saves', files)
    check(done >= 100 and len(models) >= 40, 'C many cars of many models', (done, len(models)))
    for p in ('livery', '46268fee', 'stickers_body_main', 'stickers_windscreen_rear', 'badges_sticker', 'paint1_colour', 'manufacturer_paint'):
        check(places_done.get(p, 0) >= 5, 'C put on and read back: ' + p, places_done.get(p, 0))


if __name__ == '__main__':
    a = sys.argv[1:]
    path = a[a.index('--saves') + 1] if '--saves' in a else SAVES
    most = int(a[a.index('--max') + 1]) if '--max' in a else 0
    data()
    rules()
    real(path, most)
    print('wraps: %d passed, %d failed' % (OK, BAD))
    sys.exit(1 if BAD else 0)
