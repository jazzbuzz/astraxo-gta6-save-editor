# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
"""2.2.0 SWAP AGAIN (characters.py): another look on a save that has one on, again and again. Astra XO by JazzBuzz, GPL-3.0.

The owner, 2026-12-21, of his users: "people when they swap one NPC, and then they go in game and they want to swap again on the same
save, another NPC, it will give them this error ... It have to work." (save_playas_verify_failed: "The new look did not pass its own
check, so nothing was changed."). On the 8 real saves of testdata/learn and the car saves of testdata/vehicles, read only, in memory:
  found     the swaps 2.1.25 refused on these very saves, cut down to the pieces that matter: an NPC with a face only (SINGLE), and one
            made of three pieces with a card after it (PAIRS). Each goes in, reads as asked, and the same choice again changes nothing
  chains    card, NPC of mixed parts, card with its clothes, card, the own look: five swaps in a row on every save, for Lucia and for
            Jason, with the kept copy as the app does it (own_looks.with_copies): none refused; the other character's data keeps its
            bytes all the way; the save after the own look back holds the look records the save had
  rows      a character with two hair colour rows (a colour bought while a look was on; "Add everything" of another tool): a look goes
            on, one row is left; the hairstyle rows are never more than before
  homes     a save with the leftover of an old car change in Lucia's inventory (test_lucia_layout.old_remove, what 2.1.18 wrote): a
            look goes on for both, the leftover is gone, the log says so
  long way  the second road (_by_own: the own look back first) is taken when the first does not pass, keeps the clothes of a look
            picked again, tells the right look before, and gives the first refusal when it does not pass either
  says why  a refusal keeps its code (money, page) and says which check said no (detail)
Run: python -B engine/test_second_swap.py            (about a minute, 8 processes)"""
import os
import random
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import characters as C            # noqa: E402
import money                      # noqa: E402
import play_as as PA              # noqa: E402
from sgx164 import barber as BB   # noqa: E402

T0 = time.time()
ROOTS = [HERE / 'testdata', Path.home() / 'Desktop' / 'gta6-save-editor-main' / 'engine' / 'testdata']     # (a worktree has no testdata)
B = C.CL.BASE
# (save, character, [pieces: a head only]): refused by 2.1.25 on the very first swap
SINGLE = [(6, 0, 'e94af79e'), (1, 0, '572c87dd'), (2, 1, '071fde68'), (8, 1, '693adc76'), (5, 1, '28b5c0fc'), (6, 1, 'dc1f4f5d'), (1, 1, 'f5e88365'), (1, 1, '507d99b2')]
# (save, character, [face, hair, body] of the NPC, the card after it, with its clothes): the card was refused by 2.1.25
PAIRS = [(1, 0, (['d33f74d7'], ['c2f6d435'], ['806b7d17', '2d338191']), 'ped_df6ef5a4', True),
         (4, 1, (['6b1ffa92'], ['814e4530'], ['2bf65238', '2199dbd1']), 's_m_x_yh_yhotelstaffsecurityinterior_00', False),
         (2, 0, (['5af9d36f'], ['afb9de0c'], []), 's_f_x_wb_policedispatch_00', True),
         (1, 1, (['fb7f05c4'], ['f1eabab8'], ['41d08dc6', '6834c5ba']), 'dealergoon_milton', True),
         (8, 1, (['b41a1f5e'], ['d0be3137'], []), 's_m_x_wb_policeambient_00', False)]


def save(n):
    return next(p for p in (r / 'learn' / ('save%02d.dat' % n) for r in ROOTS) if p.is_file()).read_bytes()


def npc(face, hair=(), body=(), name='Mix'):
    return {'name': name, 'outfit': [], **{g: [[k, B] for k in ks] for g, ks in (('face', face), ('hair', hair), ('body', body))}}


class Tell:
    """The checks of one job: how many passed, and the ones that did not."""
    def __init__(self):
        self.n, self.bad = 0, []

    def __call__(self, ok, what, more=''):
        self.n += 1
        if not ok:
            self.bad.append('%s %s' % (what, str(more)[:300]))
        return ok


def swap(tell, b, w, what):
    """w on b: the new save, or b when it was refused (told)."""
    try:
        out, log = C.apply(b, [w])
    except C.PlayAsError as e:
        tell(False, what + ': refused', (str(e), getattr(e, 'detail', '')))
        return b
    tell(bool(log) and log[0]['who'] == C.WHO[w['inv']], what + ': goes in', log)
    return out


def right(tell, b, out, w, what, own):
    """out reads as w asked; the other character's data keeps its bytes; the same again (with this save's own look kept, as the app
    has it from the first swap on) changes nothing."""
    inv, s = w['inv'], C._state(C._section(out), w['inv'])
    if w['look'] == C.NPC:
        have = [set(k for k, _ in s['kits'][r]) for r in s['faces']]
        want = {k for g in ('face', 'body') for k, _ in w['npc'][g] if not C.LH.is_beard(C.WHO[inv], k)}
        tell(PA.BASE in s['faces'] and all(want <= x for x in have), what + ': its face and body are in every look record', [sorted(want - x) for x in have])
    else:
        tell(s['now'] == w['look'], what + ': reads as it', s['now'])
    if C._dressed(inv, w['look'], w.get('clothes')) if w['look'] not in ('own', C.NPC) else False:
        tell(s['clothes'], what + ': its clothes are on')
    a, z = (C.je.members(x) for x in (C._section(b), C._section(out)))
    tell([k for k, _ in a] == [k for k, _ in z], what + ': the section has the same parts')
    o0, o1 = (C._state(C._section(x), 1 - inv) for x in (b, out))
    tell(o0['ent'] == o1['ent'], what + ': the other character is as before')
    try:
        tell(C.apply(out, [w if w['look'] == 'own' or w.get('own') else dict(w, own=own, here=True)])[0] == out, what + ': the same again changes nothing')
    except C.PlayAsError as e:
        tell(False, what + ': the same again', e)


def found(tell):
    todo = [(n, inv, [{'inv': inv, 'look': C.NPC, 'npc': npc([k]), 'clothes': False}]) for n, inv, k in SINGLE]
    todo += [(n, inv, [{'inv': inv, 'look': C.NPC, 'npc': npc(*g), 'clothes': cl}, {'inv': inv, 'look': card, 'clothes': cl}]) for n, inv, g, card, cl in PAIRS]
    return todo


def job_found(j):
    n, inv, wants = found(None)[j]
    tell, b = Tell(), save(n)
    own = C.own(b, inv)
    for k, w in enumerate(wants):
        what = 'found: save%02d %s, swap %d (%s)' % (n, C.NAME[inv], k + 1, w['look'])
        b, was = swap(tell, b, w, what), b
        right(tell, was, b, w, what, own)
    return tell.n, tell.bad


def cards(inv):
    """The looks a chain picks from: not Niko's recipe (written whole, test_characters), not one with a body of its own (test_new_looks)."""
    return [x for x in C.looks() if x['inv'] == inv and not x.get('whole') and not x.get('ownBody') and x['id'] != C.HOSTESS]


def job_chain(j):
    n, inv = j
    tell, rnd, b0 = Tell(), random.Random(n * 10 + inv), save(n)
    L, own, b = cards(inv), C.own(b0, inv), b0
    dressed = [x for x in L if x['clothes']]
    p, q = (C._preset(inv, rnd.choice(L)['id']) for _ in range(2))
    mix = {'name': 'Mix', 'face': [list(x) for x in p['face']], 'hair': [list(x) for x in p['hair']], 'body': [list(x) for x in q['body']], 'outfit': []}
    seen = set()
    for g in ('face', 'hair', 'body'):
        mix[g] = [x for x in mix[g] if not (x[0] in seen or seen.add(x[0]))]
    steps = [{'look': rnd.choice(L)['id'], 'clothes': False}, {'look': C.NPC, 'npc': mix, 'clothes': False}, {'look': rnd.choice(dressed)['id'], 'clothes': True},
             {'look': rnd.choice(L)['id'], 'clothes': False}, {'look': 'own'}]
    for k, w in enumerate(steps):
        w = dict(w, inv=inv)
        if b is not b0:                                      # as the app does it: this save's own look, kept before the first one
            w.update(own=own, here=True)
            more = C.with_rest(own, b, inv)
            if more:
                w['own'] = more
        what = 'chain: save%02d %s, swap %d (%s)' % (n, C.NAME[inv], k + 1, w['look'])
        b, was = swap(tell, b, w, what), b
        right(tell, was, b, w, what, own)
    a, z = C._state(C._section(b0), inv), C._state(C._section(b), inv)
    if a['now'] == 'own' and not a['fell']:
        tell({r: a['kits'][r] for r in a['faces']} == {r: z['kits'][r] for r in a['faces']}, 'chain: save%02d %s: the own look back is the one the save had' % (n, C.NAME[inv]))
    return tell.n, tell.bad


def second_row(b, inv, kind, rnd):
    """b with a second row of this barber kind: a copy of the first with another item and a number of its own, as a shop adds one; None
    where the save has not exactly one."""
    who, items = C.WHO[inv], C.items
    t = C._text_of(b, C.INV)
    slot = C.CL.STYLE_SLOT if kind == 'style' else BB.SLOT[kind]
    _, invs = C.guns._inventories(t)
    rows = BB._rows(BB._state(invs, who), slot)
    if len(rows) != 1:
        return None
    r = rows[0]
    _, cols = BB._inv_spans(t, who)
    toks = [items._array_tokens(t, cvs) for _, cvs, _ in cols]
    high, used, low = items._console(invs)
    g = low + 1
    while (high << 32 | g) in used:
        g += 1
    other = rnd.choice(sorted(x for x in BB.BY_ID[who][kind] if int(x, 16) != r['item'] & 0xffffffff))
    new = [x[r['pos']] for x in toks]
    for k, (ck, _, _) in enumerate(cols):
        new[k] = b'%d' % int(other, 16) if ck == items.I else b'%d' % items._signed(high << 32 | g) if ck == items.G else new[k]
    t2 = t
    for (_, cvs, _), old, tok in reversed(list(zip(cols, toks, new))):
        t2 = items._rewrite_array(t2, cvs, old + [tok])
    vs = next(vs for k, vs, _ in BB._inv_spans(t2, who)[0] if k == money.K_ITEMS)
    t2 = items._rewrite_array(t2, vs, items._array_tokens(t2, vs) + [b'%d' % (len(toks[0]) << 4 | 1)])
    return C._file(b, {C.INV: t2})


def n_rows(b, inv, kind):
    slot = C.CL.STYLE_SLOT if kind == 'style' else BB.SLOT[kind]
    return len(BB._rows(BB._state(C.guns._inventories(C._text_of(b, C.INV))[1], C.WHO[inv]), slot))


def job_rows(j):
    n, inv, kind, when = j
    tell, rnd, b = Tell(), random.Random(n * 100 + inv * 10 + len(kind)), save(n)
    L, what = cards(inv), 'rows: save%02d %s, two rows of the %s, %s' % (n, C.NAME[inv], kind, when)
    a, z = rnd.sample([x['id'] for x in L], 2)
    own = C.own(b, inv)
    if when == 'between two looks':
        b = swap(tell, b, {'inv': inv, 'look': a, 'clothes': False}, what + ': the first look')
    two = second_row(b, inv, kind, rnd)
    if two is None:
        return tell.n, tell.bad
    w = {'inv': inv, 'look': z, 'clothes': False}
    out = swap(tell, two, w, what)
    right(tell, two, out, w, what, own)
    tell(n_rows(two, inv, kind) == 2 and n_rows(out, inv, kind) <= (1 if kind == 'colour' else 2), what + ': rows after it', n_rows(out, inv, kind))
    return tell.n, tell.bad


def job_homes(_):
    import neon_vehicles as NV
    import test_lucia_layout as LY
    tell, done, gone = Tell(), 0, 0
    saves = sorted(p for r in ROOTS[::-1] if (r / 'vehicles').is_dir() for p in (r / 'vehicles').glob('save*.dat'))
    for p in saves[:6]:
        b = p.read_bytes()
        lone = [c for c in LY.cars(b) if c[2] == 1]
        if not lone or done == 2:
            continue
        done += 1
        old = LY.old_remove(b, lone[0][0])
        tell(NV.empty_homes(old) == 1 and LY.lucia_ok(old) == 'inventory_damaged', 'homes: %s: the save has the leftover' % p.name)
        for inv in (0, 1):
            w, what = {'inv': inv, 'look': cards(inv)[3]['id'], 'clothes': False}, 'homes: %s %s' % (p.name, C.NAME[inv])
            out = swap(tell, old, w, what)
            log = C.apply(old, [w])[1]
            tell(NV.empty_homes(out) == 0 and LY.lucia_ok(out) == 'ok' and all(x.get('homes') is True for x in log)
                 or inv == 1 and LY.inv0(out) == LY.inv0(old) and not any('homes' in x for x in log),
                 what + ': the leftover is gone and the log says so (or his look never read her inventory, and it is as it was)', log)
            gone += NV.empty_homes(out) == 0
            tell(C._state(C._section(out), inv)['now'] == w['look'], what + ': the look is on')
            tell('homes' not in C.apply(b, [w])[1][0], what + ': a clean save gets no such line')
    tell(done > 0 and gone > 0, 'homes: a save with a car alone in its garage was found, and a look that needed the repair', (len(saves), gone))
    return tell.n, tell.bad


def raised(fn, *a, **kw):
    try:
        fn(*a, **kw)
    except money.SaveError as e:
        return e
    return None


def job_long(_):
    tell, b = Tell(), save(1)
    real, rside, rby = C._whole, C._check_side, C._by_own
    for inv in (0, 1):
        L = cards(inv)
        first, clothed = L[2]['id'], next(x['id'] for x in L if x['clothes'] and x['id'] != L[2]['id'])
        on = C.apply(b, [{'inv': inv, 'look': first, 'clothes': False}])[0]
        calls = []

        def whole(b_, todo):                                 # the first road never passes: only a look on the own look does
            calls.append([w['look'] for w in todo])
            if len(calls) == 1:
                raise C._bad('a test')
            return real(b_, todo)
        C._whole = whole
        try:
            out, log = C.apply(on, [{'inv': inv, 'look': clothed, 'clothes': False}])
        finally:
            C._whole = real
        tell(calls == [[clothed], ['own'], [clothed]], 'long way %s: the own look back first, then the look' % C.NAME[inv], calls)
        tell(log[0]['was'] == first and C._state(C._section(out), inv)['now'] == clothed, 'long way %s: the log names the look before' % C.NAME[inv], log)
        # the look that is on, with its clothes, picked again: its clothes stay on, on this road too
        dressed = C.apply(b, [{'inv': inv, 'look': clothed, 'clothes': True}])[0]
        if C._state(C._section(dressed), inv)['clothes']:
            old = C._write(C._section(dressed), C._state(C._section(dressed), inv)['li'], [])
            s = C._state(old, inv)
            half = C._file(dressed, {C.SEC: C._write(old, s['li'], [C._set(s, PA.BASE, s['kits'][PA.BASE][:-1])])})      # a piece short: a repair
            got = C._by_own(half, C._wants(half, [{'inv': inv, 'look': clothed, 'clothes': False}]))
            tell(got is not None and C._state(C._section(got[0]), inv)['clothes'] and C._state(C._section(got[0]), inv)['now'] == clothed,
                 'long way %s: a look picked again keeps its clothes on' % C.NAME[inv])
        # neither road passes: the first refusal, with its reason
        C._check_side = lambda *a: False
        try:
            e = raised(C.apply, on, [{'inv': inv, 'look': clothed, 'clothes': False}])
        finally:
            C._check_side = rside
        tell(str(e) == 'verify_failed' and e.detail == 'the inventory', 'says why %s: the check that said no' % C.NAME[inv], (e, getattr(e, 'detail', None)))
    # the way to the page: the code as before, the reason beside it
    C._by_own, C._whole = (lambda *a: None), (lambda *a: (_ for _ in ()).throw(C._bad('the barber: hair and beard')))
    try:
        x = cards(0)[2]
        e = raised(money.patch, b, [{'src': 'characters', 'inv': 0, 'idx': 0, 'value': 0, 'newValue': 1, 'now': 'own', 'look': x['id'], 'clothes': False}],
                   {'characters': True, 'playas': True})
    finally:
        C._by_own, C._whole = rby, real
    tell(str(e) == 'playas_verify_failed' and getattr(e, 'detail', '') == 'the barber: hair and beard', 'says why: money.patch hands it on', (e, getattr(e, 'detail', None)))
    x = C._bad('the writer of the look', 'layout', C._bad('inside'))
    tell(isinstance(x, money.SaveError) and str(x) == 'layout' and x.detail == 'the writer of the look (inside)', 'says why: the error inside it too', x.detail)
    return tell.n, tell.bad


def run(j):
    return globals()['job_' + j[0]](j[1])


def main():
    if not any((r / 'learn').is_dir() for r in ROOTS):
        print('test_second_swap: no test saves here')
        return 1
    jobs = [('homes', 0), ('long', 0)] + [('chain', (n, inv)) for n in range(1, 9) for inv in (0, 1)] + [('found', k) for k in range(len(found(None)))]
    jobs += [('rows', (n, inv, kind, when)) for k, (inv, kind) in enumerate(((0, 'colour'), (1, 'colour'), (0, 'style'), (1, 'style'), (1, 'beard')))
             for when in ('before the first look', 'between two looks') for n in (1 + k, 1 + (k + 4) % 8)]
    n, bad = 0, []
    with ProcessPoolExecutor(int(os.environ.get('PROCS') or 8)) as ex:
        for a, x in ex.map(run, jobs):
            n, bad = n + a, bad + x
    for x in bad:
        print('FAIL', x)
    print('test_second_swap: %d/%d passed   (%d jobs, %.0f s)' % (n - len(bad), n, len(jobs), time.time() - T0))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
