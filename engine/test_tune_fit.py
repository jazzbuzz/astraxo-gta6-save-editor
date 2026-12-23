# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
"""2.1.21 (the owner: "let it put it anyway", then "Yes, build it"): a car change that does not fit its car is left out of the
Prepare and every other change is written (neon_vehicles._tune_fitting, money.patch's last rule). Real saves of this PC.
python -I engine/test_tune_fit.py
  A  a rim that fits and a paint job of another car: the rim is written, the paint job left out and named (log 'left')
  B  two cars: one change fits nothing, the other car's change is written as asked
  C  nothing fits at all: refused as before (not_in_catalog), the detail now names the car and what does not fit
  D  refusals of another kind still stop the Prepare (plate_taken between two cars); tune_cars stays all-or-nothing
  E  what is written passes every check _tune_cars runs: the result equals the strict answer for the options kept"""
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import money  # noqa: E402
import neon_vehicles as nv  # noqa: E402

PASSED, FAILED = [], []
POL = dict(nv.OWNER_POLICY, replace=True)


def check(ok, name, detail=''):
    (PASSED if ok else FAILED).append(name)
    print(('ok   ' if ok else 'FAIL ') + name + ('' if ok or detail == '' else '  --  %r' % (detail,)), flush=True)


def find():
    """(save bytes, state, [(car, model, info), ...]) of a save with two owned cars that have a rim, paint jobs and parts."""
    places = [Path.home() / 'Documents' / 'GTA VI Saves', HERE / 'testdata']
    for root in places:
        for f in sorted(root.rglob('*')) if root.is_dir() else []:
            if not f.is_file() or f.suffix not in ('.dat', '') or f.stat().st_size < 100000:
                continue
            try:
                b = f.read_bytes()
                _, secs, _, _, _, ii, iv = nv._sections(b)
                st = nv._state(secs[ii], secs[iv])
            except Exception:
                continue
            if st['why'] == 'layout':
                continue
            cars = []
            for m in nv.catalog_data()['offer'].values():
                if m.get('base'):
                    continue
                info = nv.studio_info(m)
                for c in nv.own_copies(st, m):
                    if c['rim'] and info['paints'] and len(info['paints']) > 1:
                        cars.append((c, m, info))
                        break
                if len(cars) >= 2:
                    return b, st, cars, f.name
    return None


def sections(b):
    ents, secs, gaps, head, tail, ii, iv = nv._sections(b)
    return secs[ii], secs[iv]


def main():
    got = find()
    if not got:
        print('SKIP: no save on this PC with two owned cars that have a rim and paint jobs')
        return 0
    b, st, cars, name = got
    print('save %s, cars %s' % (name, [c['k'] for c, _, _ in cars]), flush=True)
    rd = nv.rims_data()
    (c1, m1, i1), (c2, m2, i2) = cars[:2]
    rim1 = next(h for h, x in sorted(rd['rims'].items()) if x['m'] != c1['rim'])
    foreign = next(p for mid, s in rd['liveries'].items() if mid != m1['id'] for p in s if p not in rd['liveries'].get(m1['id'], set()))
    inv, veh = sections(b)

    # A: a rim that fits, a paint job of another car
    t = '%s|r=%08x|l=%08x' % (c1['k'], rim1, foreign)
    ni, nvh, log = nv.patch_tune(inv, veh, [t], POL)
    si, sv, slog = nv._tune_cars(inv, veh, ['%s|r=%08x' % (c1['k'], rim1)])
    check(ni == si and nvh == sv, 'A the result is exactly the strict answer for the rim alone (every check of _tune_cars ran)')
    left = log.get('left') or [{}]
    check(len(log.get('left', [])) == 1 and left[0].get('key') == c1['k'] and left[0].get('why') == 'not_in_catalog'
          and len(left[0].get('what', [])) == 1 and left[0]['what'][0].startswith('paint job '),
          'A the paint job is left out and named (the item itself), with the car', log.get('left'))
    check(log['tuned'] == 1 and 'Car' not in log['left'][0]['car'] and log['left'][0]['car'], 'A one car tuned; the name is the car\'s', log['left'])
    try:
        nv.tune_cars(b, [t])
        strict = None
    except money.SaveError as e:
        strict = str(e)
    check(strict == 'not_in_catalog', 'D tune_cars (tools, tests) still refuses the whole tune', strict)

    # B: two cars; the first one fits nothing, the second one's rim is written
    rim2 = next(h for h, x in sorted(rd['rims'].items()) if x['m'] != c2['rim'])
    bad = '%s|l=%08x' % (c1['k'], foreign)
    good = '%s|r=%08x' % (c2['k'], rim2)
    ni, nvh, log = nv.patch_tune(inv, veh, [bad, good], POL)
    si, sv, _ = nv._tune_cars(inv, veh, [good])
    check(ni == si and nvh == sv and log['tuned'] == 1, 'B the other car\'s rim is written as asked, the first car stays as it was')
    check([x['key'] for x in log.get('left', [])] == [c1['k']] and log['left'][0]['what'][0].startswith('paint job '), 'B the first car is named', log.get('left'))

    # C: nothing fits at all: nothing of the tunes is written, money.patch refuses with the car and the reason
    ni, nvh, log = nv.patch_tune(inv, veh, [bad], POL)
    check(ni == inv and nvh == veh and log['tuned'] == 0 and log['left'][0]['what'][0].startswith('paint job '), 'C nothing fits: the save text is as it was', log)
    logs = [{'what': 'tunecars', 'tuned': 0, 'left': log['left']}]
    e = None
    try:
        _money_rule(logs)
    except money.SaveError as x:
        e = x
    check(e is not None and str(e) == 'not_in_catalog' and 'paint job ' in getattr(e, 'detail', '') and 'not fit this car' in getattr(e, 'detail', '')
          and getattr(e, 'car', {}).get('key') == c1['k'], 'C money.patch\'s last rule: refused, naming the car and what', getattr(e, 'detail', e))

    # E: a list of parts with one that fits and one of another car: the one that fits goes in, only the other is named
    mods = [(s, d) for s, d in i1['mods'].items() if d['opts']]
    if mods:
        slot, d = mods[0]
        part = next((o[0] for o in d['opts'] if o[0] != c1['mods'].get(slot)), None)
        if part:
            t = '%s|m=%s,%08x' % (c1['k'], part, foreign)
            ni, nvh, log = nv.patch_tune(inv, veh, [t], POL)
            si, sv, _ = nv._tune_cars(inv, veh, ['%s|m=%s' % (c1['k'], part)])
            check(ni == si and nvh == sv, 'E the part that fits is written exactly as alone')
            check(len(log.get('left', [{}])[0].get('what', [])) == 1 and log['left'][0]['what'][0].startswith('part '),
                  'E only the other car\'s item is left out, by name', log.get('left'))
    else:
        print('    (E skipped: the first car has no part lists)')

    # D: a plate taken by another car is not a "does not fit": the Prepare stops as before
    if c2.get('plate'):
        try:
            nv.patch_tune(inv, veh, ['%s|p=%s' % (c1['k'], c2['plate'].replace('  ', ' ').strip())], POL)
            res = None
        except money.SaveError as x:
            res = str(x)
        check(res == 'plate_taken', 'D a plate another car has still stops the Prepare (plate_taken)', res)
    print('test_tune_fit.py: %d/%d passed' % (len(PASSED), len(PASSED) + len(FAILED)), flush=True)
    return 1 if FAILED else 0


def _money_rule(log):
    """money.patch's last rule, run on a log as patch would hold it (the rule is the code below 'want_playtime' there)."""
    src = Path(money.__file__).read_text('utf-8')
    a = src.index("    if log and all(x.get('what') == 'cars_skipped' or (x.get('what') == 'tunecars'")
    z = src.index("    if log and all(x.get('what') == 'cars_skipped' for x in log):   # 0.6.2")
    body = 'def rule(log):\n' + src[a:z]
    ns = {'SaveError': money.SaveError}
    exec(body, ns)
    ns['rule'](log)


if __name__ == '__main__':
    sys.exit(main())
