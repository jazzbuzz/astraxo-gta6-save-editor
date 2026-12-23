# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
"""0.6.2 (2026-12-05), the owner: "how can I know which car is added, I have no idea! It should automatically remove it,
like fix and continue." A phone pick or Garage copy the save already has (or a car picked twice) is left out, named in the
log ('cars_skipped'), and the rest goes in; a car Replace would take out stays when its new car is left out; only when
nothing else is left the edit is refused, naming the cars. Read only: everything stays in memory.
Uses engine/testdata/vehicles (save01-04, save08). Run: python engine\\test_cars_skipped.py"""
import os
import random
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import money                      # noqa: E402
import neon_vehicles as nv        # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
VEH = os.path.join(HERE, 'testdata', 'vehicles')
POL = {'phone': True, 'phone_rule': 'rows', 'phone_trials': True, 'items_max': None, 'replace': True}
OWNER = {'phone': True, 'phone_rule': 'cars', 'phone_trials': True, 'items_max': None}
passed = failed = 0


def check(ok, what, got=None):
    global passed, failed
    if ok:
        passed += 1
    else:
        failed += 1
        print('  FAIL', what, '' if got is None else got, flush=True)
    return ok


def seed(n):
    money._RNG = random.Random(n)


def refused(fn, *a):
    try:
        fn(*a)
    except money.SaveError as e:
        return str(e), getattr(e, 'detail', '')
    return None, None


def state(b):
    ents, secs, *_ = money._load(b)
    return nv._state(secs[money._sec(ents, money.SEC_INV)], secs[money._sec(ents, money.SEC_VEH)])


def skipped_of(log):
    return [x for x in log if isinstance(x, dict) and x.get('what') == 'cars_skipped']


def added_of(log):
    return [a for x in log if isinstance(x, dict) and x.get('what') == 'phonecars' for a in x.get('added') or []]


def main():
    t0 = time.time()
    cat = nv.catalog_data()
    off = sorted(i for i, m in cat['offer'].items() if not m.get('base') and not nv.trial(m))
    name = lambda i: nv._name(cat['offer'][i])
    found = [os.path.join(VEH, 'save0%d.dat' % n) for n in (1, 2, 3, 4) if os.path.isfile(os.path.join(VEH, 'save0%d.dat' % n))]
    check(len(found) == 4, 'testdata/vehicles holds save01-04 (%d found)' % len(found))
    for p in found:
        fn = os.path.basename(p)
        b = open(p, 'rb').read()
        ph = next((x for x in money.scan(b, POL)['items'] if x['kind'] == 'phonecars'), None)
        st = state(b)
        if not check(ph is not None, '%s: a phone row' % fn) or st['rows'] >= nv.LIMIT - 1:
            continue
        owned = nv.owned_ids(b)
        new = [i for i in off if i not in owned][:2]
        have = owned[0]
        ch = lambda pick, **k: dict({'src': 'phone', 'inv': 0, 'idx': 0, 'value': ph['value'], 'newValue': ph['value'] + len(pick), 'pick': pick}, **k)
        # A. one car the save has + one new: the new one goes in, the old one is named
        seed(1)
        out, log = money.patch(b, [ch([have, new[0]])], POL)
        sk = skipped_of(log)
        check(len(sk) == 1 and sk[0]['cars'] == [name(have)] and sk[0]['skipped'][0]['why'] == 'owned'
              and sk[0]['skipped'][0]['list'] == 'phone', '%s: the car it has is left out and named' % fn, sk)
        check(added_of(log) == [new[0]] and new[0] in nv.owned_ids(out) and state(out)['rows'] == st['rows'] + 1,
              '%s: the new car still goes in (one row more)' % fn, added_of(log))
        check(money.scan(out, POL) is not None, '%s: the written save reads' % fn)
        # the same pick without the owned one writes the same save
        seed(1)
        out1, _ = money.patch(b, [ch([new[0]])], POL)
        check(out1 == out, '%s: same bytes as picking only the new car' % fn)
        # B. one car picked twice: once in, the second named
        seed(2)
        out, log = money.patch(b, [ch([new[1], new[1]])], POL)
        sk = skipped_of(log)
        check(added_of(log) == [new[1]] and len(sk) == 1 and sk[0]['skipped'][0]['why'] == 'twice' and sk[0]['cars'] == [name(new[1])],
              '%s: a car picked twice goes in once, the second is named' % fn, sk)
        # C. only cars it has: refused, naming them, nothing written
        code, detail = refused(money.patch, b, [ch([have])], POL)
        check(code == 'phone_duplicate' and name(have) in (detail or ''), '%s: only cars it has: refused and named (%s)' % (fn, detail))
        # D. Replace: the new car is one it has -> the car to go out stays; a real new car still replaces
        # (2026-12-10: pick[i] comes in for swap[i]; this check had the two cars the wrong way round, as the code did)
        mine = nv.my_cars(st)
        outs = [x for x in mine if x['swap'] and not x['last']][:2]
        if len(outs) == 2:
            rch = ch([have, new[0]], swap=[outs[0]['g'], outs[1]['g']], newValue=ph['value'])
            seed(3)
            out, log = money.patch(b, [rch], POL)
            gone = [x for x in log if isinstance(x, dict) and x.get('what') == 'cars_replaced']
            left = {x['g'] for x in nv.my_cars(state(out))}
            check(len(gone) == 1 and gone[0].get('guids') == [outs[1]['g']] and outs[0]['g'] in left and outs[1]['g'] not in left
                  and added_of(log) == [new[0]] and state(out)['rows'] == st['rows'],
                  '%s: Replace with a car it has: that car out stays, the other replace goes on' % fn, gone)
    # E. a Garage copy and the same car on the phone list in one Prepare: the Garage copy is left out and named
    p8 = os.path.join(VEH, 'save08.dat')
    if check(os.path.isfile(p8), 'testdata/vehicles holds save08'):
        b8 = open(p8, 'rb').read()
        items = money.scan(b8, OWNER)['items']
        g = next((i for i in items if i['kind'] == 'car' and i.get('model') == 'tempesta' and not i['value']), None)
        ph = next(i for i in items if i['kind'] == 'phonecars')
        if check(g is not None, 'save08: a Garage copies Tempesta row'):
            gch = {'src': g['src'], 'inv': g['inv'], 'idx': g['idx'], 'value': g['value'], 'newValue': 1}
            for pick in (['tempesta_police'], ['tempesta']):
                seed(4)
                out, log = money.patch(b8, [gch, {'src': 'phone', 'inv': 0, 'idx': 0, 'value': ph['value'],
                                                  'newValue': ph['value'] + 1, 'pick': pick}], OWNER)
                sk = skipped_of(log)
                check(len(sk) == 1 and sk[0]['skipped'][0]['list'] == 'garage' and sk[0]['skipped'][0]['why'] == 'twice'
                      and 'Tempesta' in sk[0]['cars'][0] and added_of(log) == pick and not any(x.get('what') == 'cars' for x in log),
                      'save08: Garage Tempesta + phone %s: the phone one goes in, the Garage copy is named' % pick[0], sk)
        # F. the direct writers still refuse, now naming the car
        code, detail = refused(nv.add_phone_cars, b8, [nv.owned_ids(b8)[0]])
        check(code == 'phone_duplicate' and detail.startswith('Car: '), 'add_phone_cars still refuses a car it has, naming it (%s)' % detail)
    print('%d/%d passed (%.1f s)' % (passed, passed + failed, time.time() - t0))
    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(main())
