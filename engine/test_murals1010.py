# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
"""The 1010 mission and its five murals (murals1010.py, 2026-12-14). Saves on this PC are read only, edits in memory.
Run: python engine/test_murals1010.py [how many saves, 60]"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import glob, hashlib
import completion as C
import explore_trials as X
import money
import murals1010 as M
from sgx import collectibles2 as c2, featurelib as fl, socialposts

PASS, FAIL = [], []
def check(ok, name, detail=''):
    (PASS if ok else FAIL).append(name)
    if not ok:
        print('FAIL', name, detail, flush=True)

HERE = os.path.dirname(os.path.abspath(__file__))
MOST = int(sys.argv[1]) if len(sys.argv) > 1 else 60
PICK = {'missedEvents': {'collab1010': True}}
MUR = set(M.MURALS)
check([c2.SCAN146.index(k) + 1 for k in sorted(MUR, key=c2.SCAN146.index)] == [99, 100, 101, 102, 103], 'the murals are #099 to #103')

def tables(b):
    return C._coll_state(b)[0]

def entries(b):
    tabs = tables(b)
    return {(n, k, i): c2._entry(tabs, n, i) for n in ('U', 'I') for k, ps in tabs[n]['pos'].items() for i in ps}

def murals(b):
    return [v for k, v in sorted(entries(b).items()) if k[0] == 'U' and k[1] in MUR]

def put(b, times):
    """b with the first len(times) murals found at these times."""
    s = fl.Save(b); t = s.text(c2.SEC); tabs = c2._tables(t)
    at = [tabs['U']['pos'][k][0] for k in M.MURALS[:len(times)]]
    s.set_text(c2.SEC, c2._write(t, tabs, {('U', c2.K_TIME): {i: b'%d' % x for i, x in zip(at, times)},
                                           ('U', c2.K_FLAGS): {i: b'5' for i in at}}))
    return s.build()

def event(b):
    out = {'missedEvents': socialposts.read(b)}
    C._offer_murals(b, out)
    return M.collab(out['missedEvents'])

def secs_changed(a, b):
    e, s1, *_ = money._load(a)
    _, s2, *_ = money._load(b)
    return {e[i][0] & 0xffffffff for i, (x, y) in enumerate(zip(s1, s2)) if x != y}

files = sorted(glob.glob(os.path.join(HERE, 'testdata', '**', '*.dat'), recursive=True))
files += [p for p in sorted(glob.glob(os.path.join(os.path.expanduser('~'), 'GTA6SaveEditor', 'cache', 'unlocked', '*', '*'))) if os.path.isfile(p)]
seen, n = set(), {}
full, lines = {'done': 0, 'missed': 0, 'gate': 0}, {'full': 0, 'half': 0}
for p in files:
    b = open(p, 'rb').read()
    h = hashlib.sha1(b).hexdigest()
    if h in seen:
        continue
    seen.add(h)
    try:
        tabs = C._coll_state(b)[0]
        e0, s0, *_ = money._load(b)
    except Exception:
        continue
    st = M.state(b)
    n[st] = n.get(st, 0) + 1
    check(bool(M.held(e0, s0)) == (st == 'opened'), 'held from loaded sections = open mission', p)
    if st not in ('missed', 'unopened'):
        check(M.reset_keys(tabs, st) == [] or st == 'opened', 'nothing goes back on a mission that is ' + str(st), p)
        if st == 'done' and full['done'] < 5:
            full['done'] += 1
            check(not event(b).get('canReoffer') and event(b)['murals'] == 0, 'done: not offered', p)
        continue
    if full['missed'] >= MOST:
        continue
    had = {k for k, v in entries(b).items() if k[0] == 'U' and k[1] in MUR and v != (0, 0)}
    gate = money._coll_gate(e0, s0)[0]
    if not had and full['missed'] > MOST // 2:
        continue
    full['missed'] += 1
    ev = event(b)
    check(ev['canReoffer'] and ev['murals'] == len(had), 'the page is told how many go back', (p, ev))
    old = entries(b)
    nb, log = C.apply(b, PICK)
    new = entries(nb)
    check(murals(nb) == [(0, 0)] * 5, 'the murals are not found after it', p)
    check({k for k in old if old[k] != new[k]} == had, 'no other collectible changed', p)
    check(M.state(nb) == 'opened', 'the mission is open', p)
    check(any(x.get('what') == 'murals_1010_reset' and x['murals'] == len(had) for x in log) == bool(had), 'the log says so', p)
    check(secs_changed(b, nb) <= {x & 0xffffffff for x in (socialposts.SEC, c2.SEC, fl.STATS)}, 'only the post, the collectibles and the figure', p)
    check(not event(nb).get('canReoffer'), 'then it is offered no more', p)
    # a player's own photos on an open mission stay; a tool's five go back
    for times, back in (((1795000000, 1795000400, 1795000900), 0), ((1795000000, 1795000400, 1795000900, 1795001500, 1795002000), 0),
                        ((1795000000,) * 3, 0), ((1795000000,) * 5, 5), ((1795000000, 1795000003, 1795000006, 1795000009, 1795000012), 0)):
        o = put(nb, times)
        ev = event(o)
        check(bool(ev.get('canReoffer')) == bool(back) and ev['murals'] == back, 'open mission: offered once more only after a tool', (p, times))
        o2, _ = C.apply(o, PICK)
        check((entries(o2) == new) if back else (o2 == o), 'open mission: own photos stay, a tool\'s go back', (p, times))
    # "mark all" in the same edit or a later one leaves the open mission's murals alone, and has an end
    if gate and full['gate'] < 4:
        full['gate'] += 1
        o, _ = X.apply(nb, ['waink'])
        check(murals(o) == [(0, 0)] * 5, 'WAiNK leaves the murals', p)
        check(all(entries(o)[k] != (0, 0) for k in old if k[0] == 'U' and k[1] in set(c2.SCAN146) - MUR), 'WAiNK marks the other 141', p)
        st1 = C._coll_state(o)[1]
        check(all(c2._line(st1, x)['percent'] == 100.0 for x in ('waink', 'underwater')), 'the WAiNK and underwater lines are full', p)
        check([r for r in X.rows(o) if r['src'] == 'waink'][0]['value'] == 1, 'the WAiNK card is done', p)
        row = [r for r in money.scan(nb)['items'] if r['kind'] == 'collect'][0]
        check(row.get('heldMurals') == 5 and row['held'] >= 5, 'the Collectibles row says the murals are left', (p, row))
        if row['max'] > row['value']:
            o, _ = money.patch(nb, [dict(row, newValue=row['max'])])
            check(murals(o) == [(0, 0)] * 5, 'All collectibles leaves the murals', p)
            row = [r for r in money.scan(o)['items'] if r['kind'] == 'collect'][0]
            check(row['value'] == row['max'], 'All collectibles is done after it', (p, row))
            if row['held'] == 5:
                lines['full'] += 1
                check(all(c2._line(C._coll_state(o)[1], x)['percent'] == 100.0 for x in ('waink', 'underwater')), 'and its lines are full', p)
        # something left to collect and the lines not full: All collectibles finishes them with the mission open too
        s = fl.Save(nb); t = s.text(c2.SEC); tb = c2._tables(t)
        at = [tb['U']['pos'][k][0] for k in c2.SCAN146[:6]]
        s.set_text(c2.SEC, c2._write(t, tb, {('U', c): {i: b'0' for i in at} for c in (c2.K_TIME, c2.K_FLAGS)}))
        sts = fl.Stats(s.text(fl.STATS)); sts.set(c2.TP, c2.checklist.BY_KEY['waink']['qual'], 50.0, 'test'); s.set_text(fl.STATS, sts.apply()[0])
        part = s.build()
        row = [r for r in money.scan(part)['items'] if r['kind'] == 'collect'][0]
        if row['held'] == 5:
            lines['half'] += 1
            o, _ = money.patch(part, [dict(row, newValue=row['max'])])
            check(c2._line(C._coll_state(o)[1], 'waink')['percent'] == 100.0, 'an open mission does not keep the lines short', p)
            check(murals(o) == [(0, 0)] * 5, 'and its murals stay', p)
        o, _ = X.apply(b, ['waink'])
        check(len([1 for v in murals(o) if v != (0, 0)]) == 5, 'a mission not brought back: all 146 as before', p)
for k in ('missed', 'done', 'gate'):
    check(full[k] > 0, 'at least one save: ' + k, full)
check(lines['half'] > 0, 'at least one save: lines half way', lines)
print('states', n, 'tested', full, lines)
print('%d passed, %d failed' % (len(PASS), len(FAIL)))
sys.exit(1 if FAIL else 0)
