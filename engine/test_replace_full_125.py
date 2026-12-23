# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
"""1.2.5 review: one garage spot stays free (KEEP_FREE, the Scooter Bros ride crash), but a Replace (a car out, one in)
still works on a full garage, as in 1.2.4; only cars on top of the ones replaced need the free spot.
Runs on engine/testdata/vehicles (made-up saves): fill the garages (with KEEP_FREE 0, as the game or an old editor
leaves them), then: Replace on the full garage works and leaves it full; Replace plus one more car is garage_full;
with exactly one spot free, adding a car is garage_full and a Replace works and keeps that spot free."""
import sys
from pathlib import Path
E = Path(__file__).resolve().parent
sys.path.insert(0, str(E))
import money, neon_vehicles as nv
POL = dict(nv.OWNER_POLICY, replace=True)
P = F = 0


def check(ok, what, info=''):
    global P, F
    if ok:
        P += 1
    else:
        F += 1
        print('FAIL', what, info)


def free(b):
    _, s, _, _, _, i, v = nv._sections(b)
    return len(money._garage_spots(money._invs(s[i])[0]))


def run(f, *a):
    try:
        out = f(*a)
        return 'ok', (out[0] if isinstance(out, tuple) else out)
    except money.SaveError as e:
        return str(e.args[0] if e.args else e), None


def ch(c, swap=None):
    d = {'src': c['src'], 'inv': c['inv'], 'idx': c['idx'], 'value': 0, 'newValue': 1}
    if swap:
        d['swap'] = [swap]
    return d


def fill(b, leave):
    """b with all but `leave` free spots taken by catalog cars (KEEP_FREE 0 while filling)."""
    n = free(b) - leave
    cars = [i for i in money.scan(b, POL)['items'] if i['kind'] == 'car' and not i['value']][:n]
    if len(cars) < n:
        return 'too few'                         # not enough catalog cars left to fill this save: it is not tried
    money.KEEP_FREE = 0
    try:
        r, out = run(money.patch, b, [ch(c) for c in cars], POL)
    finally:
        money.KEEP_FREE = 1
    return out if r == 'ok' and free(out) == leave else None


def swappable(b):
    _, sec, _, _, _, i, v = nv._sections(b)
    return [c['g'] for c in nv.my_cars(nv._state(sec[i], sec[v])) if c['where'] == 'garage' and c['swap']]


assert money.KEEP_FREE == 1
done = 0
for p in sorted((E / 'testdata' / 'vehicles').glob('save*.dat')):
    b = p.read_bytes()
    if free(b) < 3:
        continue
    for leave in (0, 1):
        x = fill(b, leave)
        if x == 'too few':
            print('skip %s: too few catalog cars to fill' % p.name); continue
        if x is None:
            check(False, '%s: filled to %d free' % (p.name, leave)); continue
        sw = swappable(x)
        picks = [i for i in money.scan(x, POL)['items'] if i['kind'] == 'car' and not i['value']]
        if not sw or len(picks) < 2:
            continue
        done += 1
        r, out = run(money.patch, x, [ch(picks[0], sw[0])], POL)
        check(r == 'ok' and free(out) == leave, '%s, %d free: Replace works and leaves %d free' % (p.name, leave, leave), (r, out and free(out)))
        r, _ = run(money.patch, x, [ch(picks[0], sw[0]), ch(picks[1])], POL)
        check(r == 'garage_full', '%s, %d free: Replace plus one more car is garage_full' % (p.name, leave), r)
        if leave == 1:
            r, _ = run(money.patch, x, [ch(picks[0])], POL)
            check(r == 'garage_full', '%s, 1 free: adding a car is garage_full (the spot stays free)' % p.name, r)
check(done >= 2, 'at least two saves tried', done)
print('%d passed, %d failed' % (P, F))
sys.exit(1 if F else 0)
