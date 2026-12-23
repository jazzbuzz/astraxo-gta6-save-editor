# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these lines and every other credit in this file.
"""2026-12-07 Trial: saved car looks (neon_vehicles "Saved car looks", app car_looks). Runs on the decrypted saves on this
PC, read only: every change is made in memory and never written to a save file.
python engine/test_car_looks.py"""
import glob, os, sys, tempfile, time
from pathlib import Path
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import neon_vehicles as nv


def _plate_words():
    # 0.8.3 (car audit, Save Garage PLATE WORD): the game's plate_text words, read from the vendored data file itself
    import importlib.util
    sp = importlib.util.spec_from_file_location('gp_data', os.path.join(str(HERE), 'sgx', 'garageplates.py'))
    mod = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(mod)
    return frozenset(mod.PLATE_TEXT_WORDS)


PLATE_WORDS = _plate_words()

passed = failed = 0
def check(ok, name, info=''):
    global passed, failed
    passed, failed = passed + bool(ok), failed + (not ok)
    print('PASS' if ok else 'FAIL', name, '' if ok else info)

t0 = time.time()
files, seen = [], set()
for f in sorted(glob.glob(os.path.expanduser('~/GTA6SaveEditor/consoles/*/sessions/*/dec/*/SARC*')), key=os.path.getmtime, reverse=True):
    st = os.stat(f)
    if (st.st_size, int(st.st_mtime)) in seen or st.st_size < 100000:
        continue
    seen.add((st.st_size, int(st.st_mtime)))
    files.append(f)
    if len(files) >= 14:
        break
saves = []
for f in files:
    b = open(f, 'rb').read()
    try:
        saves.append((f, b, nv.save_cars(b)))
    except Exception as e:                      # noqa: BLE001 - a save this editor cannot read is skipped
        print('  (skipped %s: %r)' % (f, e))
check(len(saves) >= 3, 'saves on this PC to test with', len(saves))

# A. reading a look
f0, b0, cars0 = next((s for s in saves if any(c['look'] for c in s[2])), (None, None, []))
lk = nv.car_look(b0, next(c['look'] for c in cars0 if c['look'])) if b0 else None
check(lk and lk['n'] >= 20 and len(lk['parts']) == 8 * lk['n'] and nv.look_parts(lk['parts']) is not None, 'A. a car look: its whole parts list', lk and lk['n'])
check(nv.look_hex(nv.look_parts(lk['parts'])) == lk['parts'], 'A. look text <-> parts round trip')
check(all(nv.look_parts(x) is None for x in ('', 'abc', 'zzzzzzzz', 'ABCDEF01', '0' * (8 * (nv.LOOK_MAX + 1)), '%08x' % nv.OMITTED_PART,
                                               '%08x' % next(iter(nv.TRACKER_PARTS)))), 'A. a bad look text is refused (empty, not hex, upper case, too long, omitted or tracker part)')
check(nv.car_look(b0, 'ffffffff') is None and nv.car_look(b0, 'nothex!!') is None, 'A. a key that is no car: no look')
check(nv.pick_entry(lk['id'] + '|x=' + lk['parts'])['build']['parts'] == nv.look_parts(lk['parts']), 'A. pick "<id>|x=<look>" carries the look')
check(nv.pick_entry(lk['id'] + '|x=' + lk['parts'] + '|r=00000000') is None and nv.pick_entry(lk['id'] + '|x=zz') is None, 'A. a look with other options, or a bad one: refused')

# B/C. a new car with the look, in a save without that model; a save with it refuses a second one
added = dup = None
for f, b, cars in saves:
    if f == f0:
        continue
    has = any(c['id'] == lk['id'] for c in cars)
    try:
        nb, log = nv.add_phone_cars(b, [lk['id'] + '|x=' + lk['parts']])
    except nv.SaveError as e:
        if has and str(e) == 'phone_duplicate' and dup is None:
            dup = f
        continue
    if added is None and not has:
        added = (f, b, nb)
lkB = lk
if added is None:   # 2026-12-08: the newest saves may all have this model already or a full app (40/40): try the other looks
    for fx, bx, carsx in saves:
        for cx in carsx:
            ly = nv.car_look(bx, cx['look']) if cx['look'] else None
            if not ly or ly['id'] == lk['id']:
                continue
            for f, b, cars in saves:
                if f == fx or any(c['id'] == ly['id'] for c in cars):
                    continue
                try:
                    nb, log = nv.add_phone_cars(b, [ly['id'] + '|x=' + ly['parts']])
                except nv.SaveError:
                    continue
                added, lkB = (f, b, nb), ly
                break
            if added:
                break
        if added:
            break
check(added is not None, 'B. the look goes into another save as a new phone car')
if added:
    f, b, nb = added
    back = [nv.car_look(nb, c['look']) for c in nv.save_cars(nb) if c['id'] == lkB['id'] and c['look']]
    want = nv.look_hex([p for p in nv.look_parts(lkB['parts']) if p not in PLATE_WORDS])     # 0.8.3: a plate word would hide our plate
    check(any(x and x['parts'] == want for x in back), 'B. read back: the new car has exactly that look (less any plate word)')
    check(len(nv.save_cars(nb)) == len(nv.save_cars(b)) + 1, 'B. one car more, nothing else gone')
if dup is None:     # 2026-12-11: this test takes the 14 newest saves, a set that changes with every download; that day none of the
    # other 13 had the first look's model and C found no case (on unchanged code). A save's own car, offered to that same
    # save, is the same case: it has the model, so a second one is refused.
    for f, b, cars in saves:
        ly = next((x for x in (nv.car_look(b, c['look']) for c in cars if c['look']) if x), None)
        if not ly:
            continue
        try:
            nv.add_phone_cars(b, [ly['id'] + '|x=' + ly['parts']])
        except nv.SaveError as e:
            if str(e) == 'phone_duplicate':
                dup = f
                break
check(dup is not None, 'C. a save that has the model refuses a second one (phone_duplicate): the page offers Replace instead')

# D. replace: the look onto a car of the same model the save has (tune "<key>|x=<look>")
import money


def under_of(bb, key):            # review 2: the rows under one car (their guids are new): item, slot, quantity, flag
    _, secs, _, _, _, ii, iv = nv._sections(bb)
    st = nv._state(secs[ii], secs[iv])
    inv = money._invs(secs[ii])[0]
    car = {st['cols']['guid'][r] for r in range(st['rows']) if '%08x' % st['row_keys'][r] == key}
    parents = money._data(inv.get(money.K_PARENTS))
    return sorted((r[money.K_ITEM], r[money.K_SLOT], r[money.K_QTY], r[money.K_FLAG]) for r in money._rows(inv, money.K_MAIN)
                  if 0 <= r[money.K_PARENT] < len(parents) and parents[r[money.K_PARENT]] in car)


# The first car that fits, as before. 2026-12-11: when that car has no bought-part row the known gap below cannot show (the
# newest saves change with every download; that day the first such car had none), so the search goes on to the first
# fitting car that has one and takes that instead.
done = None
for f, b, cars in saves:
    mine_list = None
    for c in cars:
        if not c['look']:
            continue
        mine = nv.car_look(b, c['look'])
        if not mine:
            continue
        other = next((nv.car_look(b2, c2['look']) for f2, b2, cars2 in saves if f2 != f for c2 in cars2
                      if c2['id'] == mine['id'] and c2['look'] and nv.car_look(b2, c2['look'])['parts'] != mine['parts']), None)
        if not other:
            continue
        if mine_list is None:
            mine_list = nv.my_cars(nv._state(*[nv._sections(b)[1][i] for i in nv._sections(b)[5:7]]))
        my = next((x for x in mine_list if x.get('k') == c['look']), None)
        if other and my:
            rows = under_of(b, c['look'])
            if done is None or rows:
                done = (f, b, c, mine, other)
            if rows:
                break
    if done and under_of(done[1], done[2]['look']):
        break
check(done is not None, 'D. a model in two saves with two different looks, one of them on the player\'s list')
if done:
    f, b, c, mine, other = done
    nb, log = nv.tune_cars(b, [c['look'] + '|x=' + other['parts']])
    after = nv.car_look(nb, c['look'])
    check(after and after['parts'] == other['parts'] and log['tuned'] == 1, 'D. Replace: your car now has the other look')
    check(after['plate'] == mine['plate'], 'D. Replace: its plate stays')
    keep = lambda bb: [(x['name'], x['look'] and nv.car_look(bb, x['look'])['parts']) for x in nv.save_cars(bb) if x['look'] != c['look']]
    check(keep(nb) == keep(b), 'D. Replace: every other car is byte for byte the same')
    nb2, _ = nv.tune_cars(nb, [c['look'] + '|x=' + mine['parts']])
    # 0.8.9: a changed bought part gets a new row under the car (C-review 2; the game never reuses a row's guid), so the
    # inventory holds new part rows after the way back; everything else, and the car's whole record, is as before
    e0, s0 = money._load(b)[:2]; e1, s1 = money._load(nb2)[:2]
    i_inv = money._sec(e0, money.SEC_INV)
    same_rows = lambda bb: [c2 for c2 in (dict(x) for x in nv.save_cars(bb))]

    def outside(bb):                  # every main inventory row but those under this car (its bought-part rows)
        _, secs, _, _, _, ii, iv = nv._sections(bb)
        st = nv._state(secs[ii], secs[iv])
        inv = money._invs(secs[ii])[0]
        car = {st['cols']['guid'][r] for r in range(st['rows']) if '%08x' % st['row_keys'][r] == c['look']}
        parents = money._data(inv.get(money.K_PARENTS))
        return [r for r in money._rows(inv, money.K_MAIN) if not (0 <= r[money.K_PARENT] < len(parents) and parents[r[money.K_PARENT]] in car)]
    check(all(x == y for k, (x, y) in enumerate(zip(s0, s1)) if k != i_inv) and len(s0) == len(s1) and same_rows(nb2) == same_rows(b)
          and nv.car_look(nb2, c['look']) == mine and outside(nb2) == outside(b) and len(outside(b)) > 100,
          'D. Replace back: the save is as before, every main row outside the car too, but for new part rows under the car')

    under = lambda bb: under_of(bb, c['look'])         # the rows under this car (under_of above: the same reading as before)
    # Replace takes out the row of a slot the other look leaves empty (or fills with a part no shop sells: log partRows
    # [put, out]). KNOWN GAP (review 3, reported to the owner): Replace back puts the part back in the record but makes no
    # row for it, so exactly those rows stay out and the car holds a bought part without its row. That is not normal in
    # the game's own cars: review 3 counted, over 80 different saves (cars with rows), a wheel_rim_size part with its row
    # 342 times and without one 73. Every other row comes back with the same item, slot, quantity and flag.
    from collections import Counter
    out_slots = Counter(x[1] for x in under(b)) - Counter(x[1] for x in under(nb))
    kept = sorted(x for x in under(b) if x[1] not in out_slots)
    check(len(under(b)) > 0 and under(nb2) == kept and sum(out_slots.values()) == log['partRows'][1],
          'D. KNOWN GAP: Replace back does not restore the %d bought-part row(s) Replace took out; every other row under the car '
          'holds the same item, slot, quantity and flag as before (%d rows)' % (sum(out_slots.values()), len(under(b))), (len(under(b)), len(under(nb2)), dict(out_slots)))
    try:
        nv.tune_cars(b, [c['look'] + '|x=' + other['parts'] + '|r=00000000'])
        check(False, 'D. a tune with a look and more: refused')
    except nv.SaveError:
        check(True, 'D. a tune with a look and more: refused')

# E. the app's list of saved looks (a temporary file)
import app
real = app.CAR_LOOKS
try:
    app.CAR_LOOKS = Path(tempfile.mkdtemp(prefix='looks-')) / 'car_looks.json'
    check(app.car_looks() == {'looks': []}, 'E. no file: no looks')
    app._looks_write([{'id': 'a1', 'model': lk['id'], 'name': 'Mine', 'parts': lk['parts'], 'n': lk['n']},
                      {'id': 'b2', 'model': lk['id'], 'name': 'Bad', 'parts': 'zz'}, {'id': 'c3', 'model': 'no_such_car', 'name': 'X', 'parts': lk['parts']}])
    check([x['id'] for x in app.car_looks()['looks']] == ['a1'], 'E. a bad look or an unknown car in the file is left out')
    check(app.car_look_delete('a1') == {'looks': []}, 'E. delete')
    app.CAR_LOOKS.write_text('not json', 'utf-8')
    check(app.car_looks() == {'looks': []}, 'E. a broken file: no looks, no crash')
    # F. 2026-12-08: a XenoKing .xkcar car file (testdata\carfiles, the owner's download) becomes a saved look
    xk = Path(__file__).resolve().parent.parent / 'testdata' / 'carfiles' / 'Pegassi_Tempesta.xkcar'
    if xk.exists():
        import json as _j
        t = xk.read_text('utf-8')
        f = nv.car_look_file(t)
        check(f and f['id'] == 'tempesta' and f['n'] == 129 and nv.look_parts(f['parts']) is not None, 'F. the Tempesta car file reads: tempesta, 129 parts')
        app.CAR_LOOKS.write_text('[]', 'utf-8')
        r = app.car_look_import(t)
        check(not r['had'] and r['look']['model'] == 'tempesta' and 'XenoKing' in r['look']['from'] and [x['id'] for x in app.car_looks()['looks']] == [r['look']['id']],
              'F. import: one saved look, credited via XenoKing')
        check(app.car_look_import(t)['had'] is True and len(app.car_looks()['looks']) == 1, 'F. the same file again: no duplicate')
        d = _j.loads(t); d['format'] = 'other'
        bad = [_j.dumps(d), '{}', 'x', '', 'a' * (70 * 1024)]
        d2 = _j.loads(t); e = _j.loads(d2['car']['entry']); k = next(k for k, v in e.items() if isinstance(v, dict)); e[k]['$data'] = e[k]['$data'][:30]; d2['car']['entry'] = _j.dumps(e)
        bad.append(_j.dumps(d2))
        check(all(nv.car_look_file(x) is None for x in bad), 'F. not a car file, another format, cut bytes or too big: refused')
        try:
            app.car_look_import('{}'); check(False, 'F. import of a bad file raises')
        except app.Fail:
            check(True, 'F. import of a bad file raises')
    else:
        print('skip F: no testdata car file')
    # G. 2026-12-08 (owner: Save look "not working"): Save Swap's cars carry the id their look gets when saved, so the page
    # shows Saved by id (whatever the plate, from whichever save); every car with a look has one, and only those
    ok = True
    for f, b, cars in saves:
        for c in cars:
            if not c['look']:
                ok &= c['lookId'] is None
                continue
            x = nv.car_look(b, c['look'])
            ok &= bool(x) and c['lookId'] == nv.look_id(x['id'], x['parts']) and len(c['lookId']) == 12
    check(ok, 'G. every Save Swap car: lookId = the id of its look (none without a look)')
    real_src = app.swap_sources
    try:
        app.swap_sources = lambda limit=None: [{'id': 'g1', 'path': str(f0), 'user': 'Test', 'subtitle': 'G'}]
        app.CAR_LOOKS.write_text('[]', 'utf-8')
        cs = [c for c in cars0 if c['look']]
        r1 = [app.car_look_save('g1', c['look']) for c in cs]
        check(all(r['look']['id'] == c['lookId'] for r, c in zip(r1, cs)) and {x['id'] for x in app.car_looks()['looks']} == {c['lookId'] for c in cs},
              'G. Save look on each car of a save: the saved look has the id the page was told, all listed', len(cs))
        r2 = app.car_look_save('g1', cs[0]['look'])
        check(r2['had'] is True and r2['look']['id'] == cs[0]['lookId'] and len(app.car_looks()['looks']) == len({c['lookId'] for c in cs}),
              'G. pressed again: the same look (had), no second copy')
        try:
            app.car_look_save('nope', cs[0]['look']); check(False, 'G. a save not on this PC: refused')
        except app.Fail as e:
            check(e.code == 'save_stale_item', 'G. a save not on this PC: refused')
    finally:
        app.swap_sources = real_src
finally:
    app.CAR_LOOKS = real
print('%d passed, %d failed (%.0f s)' % (passed, failed, time.time() - t0))
sys.exit(1 if failed else 0)
