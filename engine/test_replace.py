# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these lines and every other credit in this file.
"""Replace and Your cars (2026-12-03): on the test saves in testdata/vehicles, a car of the save goes out and a picked car
comes in as one phone change; nothing else on the list moves. Read only: everything stays in memory.
Run: python engine\\test_replace.py"""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import money                      # noqa: E402
import neon_vehicles as nv        # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
SAVES = [os.path.join(HERE, 'testdata', 'vehicles', 'save0%d.dat' % n) for n in (1, 2, 3, 4)]
POL = {'phone': True, 'phone_rule': 'rows', 'phone_trials': True, 'items_max': None, 'replace': True}
passed = failed = 0


def check(ok, what):
    global passed, failed
    if ok:
        passed += 1
    else:
        failed += 1
        print('  FAIL', what, flush=True)


def state(b):
    ents, secs, *_ = money._load(b)
    return nv._state(secs[money._sec(ents, money.SEC_INV)], secs[money._sec(ents, money.SEC_VEH)])


def main():
    t0 = time.time()
    off = sorted(i for i, m in nv.catalog_data()['offer'].items() if not m.get('base') and not nv.trial(m))
    found = [p for p in SAVES if os.path.isfile(p)]
    check(len(found) == 4, 'testdata/vehicles holds the 4 test saves (%d found)' % len(found))
    done = 0
    for p in found:
        name = os.path.basename(p)
        b = open(p, 'rb').read()
        st = state(b)
        mine = nv.my_cars(st)
        check(len(mine) == st['rows'] and all(set(c) >= {'g', 'id', 'name', 'where', 'swap', 'last', 'spot'} for c in mine),
              '%s: my_cars lists every row with its fields' % name)
        cars = nv.save_cars(b)
        check(len(cars) == len(mine) and all(c['pic'] is None or c['pic'].replace('_', '').isalnum() for c in cars),
              '%s: save_cars lists the same cars with safe picture stems' % name)
        ph = next((x for x in money.scan(b, POL)['items'] if x['kind'] == 'phonecars'), None)
        check(ph is not None, '%s: a phone row' % name)
        if not ph:
            continue
        owned = set(nv.owned_ids(b))
        new_id = next(i for i in off if i not in owned)
        # 0.8.3: and not a character's only driven car (that is refused as vehicle_active, as Save Garage does)
        ents, secs, *_ = money._load(b)
        drv = nv.my_cars(st, secs[money._sec(ents, nv.SEC_TRACK)])
        c = next((x for x, d in zip(mine, drv) if x['swap'] and not x['last']
                  and all(d['driveN'][t] > 1 for t in d['drive'])), None)
        if c is None:
            continue
        ch = {'src': 'phone', 'inv': 0, 'idx': 0, 'value': ph['value'], 'newValue': ph['value'], 'pick': [new_id], 'swap': [c['g']]}
        # fails closed without the policy key
        try:
            money.patch(b, [ch], dict(POL, replace=False))
            check(False, '%s: replace without the policy key is refused' % name)
        except money.SaveError as e:
            check('replace' in str(e) or 'not_enabled' in str(e), '%s: replace without the policy key is refused (%s)' % (name, e))
        if st['rows'] > nv.LIMIT:
            # over 40 already (0.8.5e): one out, one in puts the new car in the old car's row, so a car in #1..#40 can be
            # swapped and the list keeps its length; a car past #40 is not in the game, so swapping it is refused
            r = next(i for i, x in enumerate(mine) if x['g'] == c['g'])
            check(r < nv.LIMIT, '%s: the car picked to go out (row %d) is one of the first %d' % (name, r, nv.LIMIT))
            out, log = money.patch(b, [ch], POL)
            before, after = nv.vehicles(b)['rows'], nv.vehicles(out)['rows']
            keep = [(v['row'], v['name'], v['plate'], v['key'], v['where'], v['garage']) for v in before if v['row'] != r]
            got = [(v['row'], v['name'], v['plate'], v['key'], v['where'], v['garage']) for v in after if v['row'] != r]
            check(len(after) == len(before) and got == keep and after[r]['id'] == new_id,
                  '%s: %d rows (over %d): the new car (%s) takes the old car\'s row %d, every other car keeps its row'
                  % (name, st['rows'], nv.LIMIT, new_id, r))
            check(any(isinstance(x, dict) and x.get('what') == 'swap_places' and x.get('rows') == [[len(before) - 1, r]] for x in log)
                  and any(isinstance(x, dict) and x.get('what') == 'cars_replaced' and x.get('guids') == [c['g']] for x in log),
                  '%s: over %d: the log names the replaced car and the move to row %d' % (name, nv.LIMIT, r))
            check(c['g'] not in {x['g'] for x in nv.my_cars(state(out))} and money.scan(out, POL) is not None,
                  '%s: over %d: the old car is gone and the result reads again' % (name, nv.LIMIT))
            try:
                money.patch(b, [dict(ch, swap=[mine[nv.LIMIT]['g']])], POL)
                check(False, '%s: %d rows (over %d): swapping the car past #%d is refused' % (name, st['rows'], nv.LIMIT, nv.LIMIT))
            except money.SaveError as e:
                check(str(e) == 'phone_full', '%s: %d rows (over %d): swapping the car past #%d is refused as phone_full (%s)'
                      % (name, st['rows'], nv.LIMIT, nv.LIMIT, e))
            continue
        out, log = money.patch(b, [ch], POL)
        check(any(isinstance(x, dict) and x.get('what') == 'cars_replaced' and x.get('guids') == [c['g']] for x in log),
              '%s: the log names the replaced car' % name)
        r = next(i for i, x in enumerate(mine) if x['g'] == c['g'])
        before, after = nv.vehicles(b)['rows'], nv.vehicles(out)['rows']
        keep = [(v['name'], v['plate'], v['key'], v['where'], v['garage']) for v in before if v['row'] != r]
        got = [(v['name'], v['plate'], v['key'], v['where'], v['garage']) for v in after]
        check(got[:len(keep)] == keep and len(got) == len(keep) + 1, '%s: the other cars stay as they were, one row more' % name)
        check(after[-1]['id'] == new_id, '%s: the new car (%s) is the last row' % (name, new_id))
        check(c['g'] not in {x['g'] for x in nv.my_cars(state(out))}, '%s: the old car is gone' % name)
        check(money.scan(out, POL) is not None, '%s: the result reads again' % name)
        # a guid that is not in the save is refused
        try:
            money.patch(b, [dict(ch, swap=['123'])], POL)
            check(False, '%s: an unknown guid is refused' % name)
        except money.SaveError:
            check(True, '')
        done += 1
    check(done >= 2, 'replace ran on at least 2 test saves (%d)' % done)
    print('test_replace.py: %d/%d passed (%.1f s)' % (passed, passed + failed, time.time() - t0))
    return failed == 0


if __name__ == '__main__':
    sys.exit(0 if main() else 1)
