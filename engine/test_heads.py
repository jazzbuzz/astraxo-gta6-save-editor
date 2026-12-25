# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
"""FACES AND HEADS (2.2.0, characters.py heads()): the cards that are a face and nothing else. In memory, on saves of this PC.
Run: python engine/test_heads.py [PROCS=n]"""
import collections
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import characters as C      # noqa: E402
import test_clean_on as TC  # noqa: E402
import play_as as PA        # noqa: E402
import test_game_face as T  # noqa: E402

SAVES = [HERE / 'testdata' / 'learn' / ('save0%d.dat' % n) for n in (1, 3, 5)]


def head_kits(inv, i):
    return {k for k, _ in C._preset(inv, i)['face'] if C._role(C.WHO[inv], k) == 'head'}


def table(tell):
    H, L = C.heads(), C.looks()
    n = collections.Counter(x['inv'] for x in H)
    tell(n[0] >= 38 and n[1] >= 25, 'heads: 38 or more for Lucia, 25 or more for Jason', dict(n))
    tell(not {(x['inv'], x['id']) for x in H} & {(x['inv'], x['id']) for x in L}, 'heads: none is a card of Character Swap')
    tell(all(x['only'] == 'face' and x['has'] == ['face'] and not x['clothes'] for x in H), 'heads: the face is all that can be taken')
    tell(not [x['name'] for x in H if C._NOT.search(x['name'])], 'heads: no name the page leaves out')
    for inv in (0, 1):
        names = [x['name'].lower() for x in H + L if x['inv'] == inv]
        tell(len(set(names)) == len(names) or not {x['name'].lower() for x in H if x['inv'] == inv} & {k for k, v in collections.Counter(names).items() if v > 1}, 'heads: no name twice (%d)' % inv)
        ks = [k for x in H + L if x['inv'] == inv for k in head_kits(inv, x['id'])]
        tell(all(k in C.CL.ALL_CACHE for x in H if x['inv'] == inv for k in head_kits(inv, x['id'])), 'heads: each has its drawing record in the game (%d)' % inv)
        mine = [k for x in H if x['inv'] == inv for k in head_kits(inv, x['id'])]
        tell(len(mine) == len(set(mine)) and not [k for k in mine if ks.count(k) > 1], 'heads: no head is on two cards (%d)' % inv)


def codes(tell):
    """Each card's code (share_route.card_code) holds its face alone and, pasted, is that very card; so does our own share code."""
    import share_route as R
    import xo_codes as X
    b = SAVES[0].read_bytes()
    for x in C.heads():
        who = C.WHO[x['inv']]
        r = R.card_code(who, x['id'])
        it = R.detect(b, r['code'])['items']
        tell({p['group'] for p in r['pieces']} == {'face'} and not r['dressed'], '%s: its code is the face alone' % x['id'])
        tell(len(it) == 1 and it[0]['read']['card'] == x['id'] and it[0]['name'] == x['name'] and not it[0]['problem'], '%s: the code pasted is that card' % x['id'], it[:1])
        tell(X._looks().get(X.look_hash(x['inv'], x['id']), ())[:2] == (x['inv'], x['id']), '%s: a whole look shared with it finds it' % x['id'])


def one(job):
    path, inv, i, deep = job
    tell, b0, A = T.Tell(), Path(path).read_bytes(), T.App()
    who, tag = C.WHO[inv], '%s %s %s' % (Path(path).name, C.WHO[inv], i)
    if C.game(b0, inv) is None or T.row(b0, inv)['now'] not in ('own', 'mixed'):
        return tell.n, tell.bad
    s0 = C._state(C._section(b0), inv)
    z, _ = A.prepare(b0, {'changes': [dict(A.look(b0, inv, i, False), take=['face'])]})
    if not tell(isinstance(z, bytes), tag + ': the face goes on', T.why(A, z)):
        return tell.n, tell.bad
    s = C._state(C._section(z), inv)
    base = {k for k, _ in s['kits'][PA.BASE]}
    tell(head_kits(inv, i) <= base and not C._own_head(inv, s), tag + ': its head is the one in the save')
    body = lambda x: {k for k, _ in x['kits'][PA.BASE] if C._role(who, k) in ('hands', 'feet', 'build', 'shape')}
    tell(body(s) == body(s0), tag + ': the body stays the own one', (sorted(body(s) ^ body(s0))))
    clothes = {k for g in ('body', 'outfit') for k, *_ in C._preset(inv, i).get(g) or ()} - {k for v in s0['kits'].values() for k, _ in v or []} - {k for k, *_ in C._preset(inv, i)['face']}
    tell(not clothes & {k for v in s['kits'].values() for k, _ in v or []}, tag + ': nothing of its body or clothes came', sorted(clothes & base)[:4])
    r = T.row(z, inv)
    tell(not r.get('again'), tag + ': nothing to put on again', (r['now'], r.get('took')))
    if deep:
        w, _ = A.prepare(b0, {'changes': [A.look(b0, inv, i, True)]})     # asked as a whole person: still only the face
        tell(isinstance(w, bytes) and C._section(w) == C._section(z), tag + ': asked whole it is the face alone', T.why(A, w))
        two = 'raul' if inv else 'mandy'
        y, _ = A.prepare(z, {'changes': [A.look(z, inv, two, True)]})
        if tell(isinstance(y, bytes), tag + ': another person after it', T.why(A, y)):
            t = C._state(C._section(y), inv)
            left = {k for k, *_ in C._preset(inv, i)['face']} - {k for g in (*C.CL.GROUPS, 'outfit', 'worn') for k, *_ in C._preset(inv, two).get(g) or ()} - {k for v in s0['kits'].values() for k, _ in v or []}
            tell(T.row(y, inv)['now'] == two and not left & {k for f in t['faces'] for k, _ in t['kits'][f]}, tag + ': that one reads as itself, nothing of the head is left')
            back, _ = A.prepare(y, {'changes': [A.look(y, inv, 'own')]})
            tell(isinstance(back, bytes) and C._section(TC.undirty(back, b0, z, y)) == C._section(b0), tag + ': back to %s: the look records byte for byte' % who, T.why(A, back))   # (undirty: who wore somebody else stays clean, 2.4.1)
    return tell.n, tell.bad


def main():
    tell = T.Tell()
    table(tell)
    codes(tell)
    if '--quick' in sys.argv:                               # (the table and the codes, no save written)
        print('test_heads --quick: %d/%d passed %s' % (tell.n - len(tell.bad), tell.n, tell.bad[:5]))
        return 1 if tell.bad else 0
    n, bad = tell.n, list(tell.bad)
    jobs = [(str(SAVES[k % len(SAVES)]), x['inv'], x['id'], k % 6 == 0) for k, x in enumerate(C.heads())]
    with ProcessPoolExecutor(int(os.environ.get('PROCS') or 6)) as ex:
        for a, b in ex.map(one, jobs):
            n, bad = n + a, bad + b
    for x in bad[:20]:
        print('FAIL', x)
    print('test_heads: %d/%d passed (%d heads)' % (n - len(bad), n, len(jobs)))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
