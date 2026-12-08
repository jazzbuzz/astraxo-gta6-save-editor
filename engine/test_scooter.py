"""My Scooter Bros App Cars (2026-12-08, owner: "make it work in game ... when we swap, it swaps the cars inside").
On the test saves in testdata/vehicles, exactly what the page sends (one phone change: pick = new cars, swap = row guids
of the cars going out) is written with money.patch and the finished save is read again:
  - a list with room: 3 swaps + 2 adds -> +2 cars, the 3 gone, all 5 new in, every other car the same;
  - a full list (40/40): 3 swaps -> still 40, the 3 gone, the 3 new in; an add with no swap is refused (phone_full);
  - a list over 40 (41): a swap is refused (phone_full), so the page hides Swap there;
  - the finished save reads again, and a second Swap on it works too (the list the page shows next time).
Read only: everything stays in memory.
Run: python engine\\test_scooter.py"""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import money                      # noqa: E402
import neon_vehicles as nv        # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
SAVE = lambda n: os.path.join(HERE, 'testdata', 'vehicles', 'save0%d.dat' % n)
POL = {'phone': True, 'phone_rule': 'rows', 'phone_trials': True, 'items_max': None, 'replace': True}
passed = failed = 0


def check(ok, what):
    global passed, failed
    if ok:
        passed += 1
    else:
        failed += 1
        print('  FAIL', what, flush=True)


def mine_of(b):
    ents, secs, *_ = money._load(b)
    return nv.my_cars(nv._state(secs[money._sec(ents, money.SEC_INV)], secs[money._sec(ents, money.SEC_VEH)]))


def phone_row(b):
    return next((x for x in money.scan(b, POL)['items'] if x['kind'] == 'phonecars'), None)


def change(b, pick, swap):
    ph = phone_row(b)
    return {'src': 'phone', 'inv': 0, 'idx': 0, 'value': ph['value'], 'newValue': ph['value'] + len(pick) - len(swap),
            'pick': list(pick), **({'swap': list(swap)} if swap else {})}


def fresh_ids(b, n):
    off = sorted(i for i, m in nv.catalog_data()['offer'].items() if not m.get('base') and not nv.trial(m))
    owned = set(nv.owned_ids(b))
    return [i for i in off if i not in owned][:n]


def refused(b, ch, code, what):
    try:
        money.patch(b, [ch], POL)
        check(False, what + ' (written)')
    except money.SaveError as e:
        check(str(e) == code, '%s (%s)' % (what, e))


def keep_street(cars):
    """The page's rule on a full list: every car that can go out, the street cars last, one street car always kept."""
    st = [c for c in cars if c['swap'] and c['street']]
    return [c for c in cars if c['swap'] and not c['street']] + st[:-1]


def swap_case(name, b, n_swap, n_add, pick=None):
    before = mine_of(b)
    outs = (pick or (lambda cs: [c for c in cs if c['swap'] and not c['last']]))(before)[:n_swap]
    check(len(outs) == n_swap, '%s: %d cars can be swapped out' % (name, n_swap))
    new = fresh_ids(b, n_swap + n_add)
    out, log = money.patch(b, [change(b, new, [c['g'] for c in outs])], POL)
    after = mine_of(out)
    gone = {c['g'] for c in outs}
    check(len(after) == len(before) - n_swap + n_swap + n_add, '%s: %d -> %d cars' % (name, len(before), len(after)))
    check(not gone & {c['g'] for c in after}, '%s: the swapped cars are gone' % name)
    got = [c['id'] for c in after]
    check(all(i in got for i in new), '%s: every new car is on the list (%s)' % (name, ', '.join(new)))
    keep = [(c['g'], c['name'], c['plate'], c['where']) for c in before if c['g'] not in gone]
    check([(c['g'], c['name'], c['plate'], c['where']) for c in after][:len(keep)] == keep,
          '%s: every other car is the same, in the same order' % name)
    check(any(isinstance(x, dict) and x.get('what') == 'cars_replaced' and sorted(x.get('guids', [])) == sorted(gone) for x in log),
          '%s: the log names the swapped cars' % name)
    ph = phone_row(out)
    check(ph is not None and ph['value'] == len(after), '%s: the finished save reads again, the app count is %d' % (name, len(after)))
    # the next visit: the page lists the new save, a car on it is swapped again
    nxt = keep_street([c for c in after if c['g'] not in gone])[:1]
    new2 = fresh_ids(out, 1)
    out2, _ = money.patch(out, [change(out, new2, [nxt[0]['g']])], POL)
    after2 = mine_of(out2)
    check(len(after2) == len(after) and nxt[0]['g'] not in {c['g'] for c in after2} and new2[0] in [c['id'] for c in after2],
          '%s: a second swap on the finished save works too' % name)
    return out


def main():
    t0 = time.time()
    for n in (1, 3, 4):
        check(os.path.isfile(SAVE(n)), 'testdata/vehicles/save0%d.dat is here' % n)
    # a list with room (save01: 21/40)
    b = open(SAVE(1), 'rb').read()
    check(len(mine_of(b)) == 21, 'save01: 21 cars')
    swap_case('save01 room: 3 swaps + 2 adds', b, 3, 2)
    swap_case('save01 room: 1 swap', b, 1, 0)
    # a full list (save03: 40/40)
    b = open(SAVE(3), 'rb').read()
    check(len(mine_of(b)) == nv.LIMIT, 'save03: %d cars (full)' % nv.LIMIT)
    check(sum(c['street'] for c in mine_of(b)) == 2, 'save03: 2 cars out on the street')
    swap_case('save03 full: 3 swaps (not street)', b, 3, 0, keep_street)
    swap_case('save03 full: 1 street car + 2 more (one street car kept)', b, 3, 0,
              lambda cs: [c for c in cs if c['street']][:1] + [c for c in cs if c['swap'] and not c['street']][:2])
    swap_case('save03 full: 10 swaps', b, 10, 0, keep_street)
    # what the page prevents: on a full list every street car out at once leaves no place for the new cars
    outs = [c['g'] for c in mine_of(b) if c['street']]
    refused(b, change(b, fresh_ids(b, len(outs)), outs), 'no_street_vehicle',
            'save03 full: every street car out at once is refused (the page keeps one)')
    # with room the new cars go in first: swapping every street car works there
    b1 = open(SAVE(1), 'rb').read()
    swap_case('save01 room: every street car swapped', b1, sum(c['street'] for c in mine_of(b1)), 0, lambda cs: [c for c in cs if c['street']])
    refused(b, change(b, fresh_ids(b, 1), []), 'phone_full', 'save03 full: an add with no swap is refused')
    outs = [c['g'] for c in keep_street(mine_of(b))][:1]
    refused(b, change(b, fresh_ids(b, 2), outs), 'phone_full', 'save03 full: 2 in for 1 out is refused')
    # over the limit (save04: 41)
    b = open(SAVE(4), 'rb').read()
    m = mine_of(b)
    check(len(m) == nv.LIMIT + 1, 'save04: %d cars (over)' % (nv.LIMIT + 1))
    outs = [c['g'] for c in keep_street(m)][:1]
    refused(b, change(b, fresh_ids(b, 1), outs), 'phone_full', 'save04 over 40: a swap is refused (the page hides Swap)')
    print('test_scooter.py: %d/%d passed (%.1f s)' % (passed, passed + failed, time.time() - t0))
    return failed == 0


if __name__ == '__main__':
    sys.exit(0 if main() else 1)
