# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
"""2026-12-23: stay_on.next_swap (the page's /api/outfit_studio: wear.theirs, wear.stays) says what the next swap leaves on, held against real
Prepares: a person goes on (with or without clothes), shop pieces over them, the made save is opened; then the next person goes on by a real
Prepare, with and without clothes, and the clothes worn after it must be what the figure shows (ui/look-builder.js nextNow, staysOver, base; here
in Python with the engine's own rule for what never goes together). Nothing of the user's is read or written.
python -B -X utf8 test_next_swap.py [--saves 1,2,...] [--pairs 3] [--seed 7]"""
import argparse, random, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import test_stay_on as T   # noqa: E402
import characters as C     # noqa: E402
import stay_on as SO       # noqa: E402
import wear_now as W       # noqa: E402

UNDER = {'75eb6957', '3edc3c10'}


def over(nth, base, picks):
    """ui/look-wear.js over(): what of base stays on under the picks (rows [kit, place])."""
    never = W._never(nth)
    hits = lambda p, q: p and q and (p == q or (p, q) in never)                              # noqa: E731
    return [x for x in base if x[0] not in {y[0] for y in picks} and not any(hits(x[1], y[1]) for y in picks)]


def figure(A, b, nth, look, clothes):
    """The kits the studio's figure shows for that pick on this save, as the page reckons them."""
    A.put(b)
    now = [[k, p] for k, _, p in next(x['on'] for x in W.read(b) if x['inv'] == nth)]
    d = A.app._next_swap(A.slot, b, nth)
    puts = next((x.get('puts') for x in C.looks() if x['inv'] == nth and x['id'] == look), None) if clothes else None
    if puts:                                                                                 # base(), a look of whose clothes only a part goes on (Kodak's chain): over what is
        if d.get('theirs'):                                                                  # worn then (nextNow), like a piece put on (2026-12-24)
            own, put = [[k, p] for k, _, p in A.app.own_now(A.slot['file'], nth)['worn']], [x for x in now if x[0] in d['stays']]
            now = over(nth, own, put) + put
        s = W._state(W.NW._sections(b)[1], *W.NW._sections(b)[5:7], nth); new = [[k, W._place(nth, s, k)] for k in puts]
        return {k for k, _ in over(nth, now, new)} | set(puts), new
    if clothes:                                                                              # base(), a look that brings its clothes
        new = [[k, W.place_of(nth, k)] for k in sorted(SO._clothes(nth, look))]
        s = W._state(W.NW._sections(b)[1], *W.NW._sections(b)[5:7], nth)
        new = [[k, W._place(nth, s, k)] for k, _ in new]
        if not any(p and p not in UNDER for _, p in new) or 'stays' not in d:
            return {k for k, _ in new}, new
        return {k for k, _ in over(nth, [x for x in now if d['stays'].get(x[0]) == 2], new)} | {k for k, _ in new}, new
    if d.get('theirs'):                                                                      # nextNow()
        own = [[k, p] for k, _, p in A.app.own_now(A.slot['file'], nth)['worn']]
        put = [x for x in now if x[0] in d['stays']]
        return {k for k, _ in over(nth, own, put)} | {k for k, _ in put}, []
    return {k for k, _ in now}, []


def one(job):
    n, nth, seed = job
    rnd, A, out = random.Random(seed), T.App(), []
    b0 = T.save(n)
    looks = [x for x in C.looks() if x['inv'] == nth]
    dressed = [x['id'] for x in looks if x.get('clothes') and not x.get('try') and not x.get('ownBody') and not x.get('whole')]     # (they bring their clothes)
    plain = [x['id'] for x in looks if not x.get('whole') and not x.get('ownBody')]
    slots = T.by_slot(nth)
    a = rnd.choice(dressed) if rnd.random() < .75 else rnd.choice(plain)
    made, _ = A.prepare(b0, {'changes': [A.look(b0, nth, a, a in dressed)]})
    if isinstance(made, Exception):
        return [('skip', '%02d %s first %s: %s' % (n, T.WHO[nth], a, made.args[:1]))]
    theirs = SO._clothes(nth, a)
    kits = [k for s in rnd.sample(sorted(slots), min(3, len(slots))) for k in [next((k for k in rnd.sample(slots[s], len(slots[s])) if k not in theirs), None)] if k]
    for k in kits:                                                                           # shop pieces put on over them, one by one (a piece that can't go on: left)
        r, _ = A.prepare(made, {'wearNow': [{'inv': nth, 'on': [[k, W.way_of(nth, k) or '44e21c90']], 'off': []}]})
        made = made if isinstance(r, Exception) else r
    parts = [x['id'] for x in looks if x.get('puts') and x['id'] != a]                       # (Kodak: every time, one of whose clothes goes on)
    for look, clothes in ((rnd.choice([x for x in dressed if x != a] or dressed), True), (rnd.choice([x for x in plain if x != a]), False), *((x, True) for x in parts)):
        tag = '%02d %s %s%s +%s -> %s%s' % (n, T.WHO[nth], a, ' dressed' if a in dressed else '', ','.join(kits), look, ' dressed' if clothes else '')
        fig, new = figure(A, made, nth, look, clothes)
        r, _ = A.prepare(made, {'changes': [A.look(made, nth, look, clothes)]})
        if isinstance(r, Exception):
            out.append(('skip', tag + ': %s' % (r.args[:1],))); continue
        got = {k for k, _, _ in next(x['on'] for x in W.read(r) if x['inv'] == nth)}
        loose = {k for k, p in new if not p}                                                 # (pieces of theirs without a wardrobe place: read or not, not on the page)
        out.append(('ok' if got - loose == fig - loose else 'FAIL', tag + ' | save only %s | figure only %s' % (sorted(got - fig - loose), sorted(fig - got - loose))))
    return out


def main():
    from concurrent.futures import ProcessPoolExecutor
    ap = argparse.ArgumentParser(); ap.add_argument('--saves', default='1,2,3,4,5,6,7,8,9,10'); ap.add_argument('--pairs', type=int, default=2); ap.add_argument('--seed', type=int, default=7); ap.add_argument('-j', type=int, default=8)
    o = ap.parse_args()
    have = [int(n) for n in o.saves.split(',') if any((r / 'learn' / ('save%02d.dat' % int(n))).is_file() for r in T.ROOTS)]      # (not every number has a save here)
    print('saves here:', have)
    jobs = [(n, nth, o.seed * 1000 + n * 10 + i * 100 + nth) for n in have for nth in (0, 1) for i in range(o.pairs)]
    count = {'ok': 0, 'FAIL': 0, 'skip': 0}
    with ProcessPoolExecutor(o.j) as ex:
        for rows in ex.map(one, jobs):
            for kind, text in rows:
                count[kind] += 1
                if kind != 'ok':
                    print(kind, text)
    print('what the next swap leaves on, told = made: %(ok)d same, %(FAIL)d failures, %(skip)d skipped' % count)
    sys.exit(1 if count['FAIL'] or not count['ok'] else 0)


if __name__ == '__main__':
    main()
