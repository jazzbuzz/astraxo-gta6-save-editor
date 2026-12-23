# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
"""2.2.0 TATTOOS STICK: shop tattoos and other people's tattoo sets through Character Swap. Astra XO by JazzBuzz, GPL-3.0.

The owner, 2026-12-22: "Tattoos are very important. Whatever we put on the body, they have to stick." and "everything has to stick to
the NPC". The app's own Prepare (test_stay_on.App, a temp folder: no PS5, no network, nothing of the user's) on about 20 real saves
(testdata/learn 1-8, testdata/vehicles 1-10), read only, in memory. A save in the game is test_stay_on.game_saves with looks=True
(the one real pair: a kit whose only record waits past place 22 goes out of every look record too).
  stick    8 shop tattoos, one of every body part, on the own look; a save in the game; swap to a story or street look; a save; a
           second swap; a save; the own look back; then the other way round (the swap first, the tattoos after) and both in one
           Prepare: the 8 and every tattoo worn before stay worn and owned, nothing else of the tattoos moves
  npc      "NPC from IDs" (a look built from a person's face, body and hair ids) and 8 tattoos in one Prepare, a save in the game
  clothes  a look WITH its clothes and 8 tattoos in one Prepare, a save in the game, the next look with its clothes
  set      another person's tattoos (parts kind 'tattoos': a set or a single one) with 4 shop tattoos over a look or the own look; a save;
           two swaps and the own look back: they come along every time; then "off" leaves no trace
  putall   tattoos owned but not worn (the row without its kit, as 136 of the real saves have them for Jason) put on all at once,
           over the own look and over a look
  off      single tattoos taken off while a look is on: those go (row and kit), the rest and the look stay
  combo    tattoos + hair (barber) + NPC clothes + body sliders in one Prepare
  limits   18, 25 and 40 tattoos worn, and the base look past the 60 pieces seen: what Prepare does and what it says
Every save made is also checked for the layout the game writes (in all 559 real saves): one wardrobe row per tattoo, the last
worn tattoo row the only one flagged, the worn tattoos in the base look 3db5f65a, in 13cbed55 / 2750d0b2 / a714bf1a all or none,
and every tattoo in the way the game wears it (44e21c90). The game puts what it adds later after the old tattoos (all of
testdata's saves), so "at the END" is checked where it is written: a tattoo added goes after everything a record held before,
and the record's earlier kits keep their order (exact).
Run: python -B engine/test_tattoo_stick.py [part ...]        (8 processes at most)"""
import collections
import os
import random
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.stdout.reconfigure(errors='replace')
import test_stay_on as T          # noqa: E402

T0 = time.time()
WHO = ('lucia', 'jason')
BASE = '44e21c90'


def vsave(n):
    return next(p for p in (r / 'vehicles' / ('save%02d.dat' % n) for r in T.ROOTS) if p.is_file()).read_bytes()


def load(src):
    kind, n = src
    return T.save(n) if kind == 'learn' else vsave(n)


def TT():
    import app
    return app._tattoo_mod()[0]


def tats(b, who):
    """({worn}, {owned}) tattoo ids of a character, or None when the save's tattoos cannot be read."""
    c = TT().read(b)['characters'][who]
    if c['problem']:
        return None
    every = {**c['have'], **c['otherHave']}
    return {i for i, v in every.items() if v['worn']}, {i for i, v in every.items() if v['owned']}


def layout(b, who):
    """[what is not as the game writes it] for the tattoos of one character (module text)."""
    import money
    from sgx import featurelib as fl, guns
    M = TT()
    s = fl.Save(b)
    _, invs = guns._inventories(s.text(money.SEC_INV))
    ch = M._character(invs, s.text(M.LOOKS), who)
    bad = []
    base = [k for k, _, _ in ch['recs'][M.BASE_RECORD][1]]
    is_tat = lambda k: k in M.OFFER or M._is_tattoo(k)                                          # noqa: E731
    worn = {k for k in base if is_tat(k)}
    rows = sorted(ch['rows'], key=lambda r: (r['list'], r['pos']))
    items = collections.Counter(r['item'] for r in rows)
    shop = {k for k in worn if k in M.OFFER}
    if [k for k, n in items.items() if n > 1]:
        bad.append('two rows for one tattoo: %s' % ['%08x' % k for k, n in items.items() if n > 1])
    if shop - set(items):
        bad.append('worn without a row: %s' % ['%08x' % k for k in shop - set(items)])
    flagged = [r for r in rows if ch['st'].eq.get(r['guid']) is True]
    wr = [r for r in rows if r['item'] in worn]
    if wr and (len(flagged) != 1 or flagged[0] is not wr[-1]):
        bad.append('flag: %s, last worn row %08x' % (['%08x' % r['item'] for r in flagged], wr[-1]['item']))
    for rec in M.FOLLOW_RECORDS:
        kits = (ch['recs'].get(rec) or (None, None))[1] or []
        ks = [k for k, _, _ in kits]
        here = shop & set(ks)
        if rec == M.BASE_RECORD and here != shop:
            bad.append('base look misses %s' % ['%08x' % k for k in shop - here])
        if here and here != shop:
            bad.append('%08x holds %d of the %d tattoos' % (rec, len(here), len(shop)))
        if here:
            if any(st != int(BASE, 16) for k, st, _ in kits if k in here):
                bad.append('%08x: a tattoo not in the way the game wears it' % rec)
    return bad




def recs(b, who):
    """{record: [kit ids]} of the records tattoos follow."""
    import money
    from sgx import featurelib as fl, guns
    M = TT()
    sv = fl.Save(b)
    _, invs = guns._inventories(sv.text(money.SEC_INV))
    ch = M._character(invs, sv.text(M.LOOKS), who)
    return {'%08x' % r: [k for k, _, _ in (ch['recs'].get(r) or (None, None))[1] or []] for r in M.FOLLOW_RECORDS}


def appended(a, z, who, new):
    """[faults] of a Prepare that only adds tattoos: every record that holds tattoos is its old kits, in their order, then the new ones."""
    x, y, bad = recs(a, who), recs(z, who), []
    want = [int(i, 16) for i in new]
    for r in x:
        if set(want) & set(y[r]):
            if y[r] != x[r] + [k for k in want if k not in x[r]]:
                bad.append('%s: not the old kits then the new tattoos' % r)
        elif y[r] != x[r]:
            bad.append('%s changed' % r)
    return bad


def picks(b, who, n, many=8):
    """`many` shop tattoos the character does not have, one of each body part in turn (seed n)."""
    import app
    import player_tattoos
    M = TT()
    tp, c = app.tattoo_pics(), M.read(b)['characters'][who]
    z = collections.defaultdict(list)
    for x in sorted(M.OFFER.values(), key=lambda x: x['id']):
        if x['who'] == who and x['shelf'] and not x['retired'] and x['id'] not in c['have'] and x['id'] not in c['otherHave']:
            z[tp['zone'].get(x['id']) or player_tattoos.ZONE.get(x['id']) or 'none'].append(x['id'])
    rnd, out = random.Random(n), []
    for v in z.values():
        rnd.shuffle(v)
    while len(out) < many and any(z.values()):
        for k in sorted(z):
            if z[k] and len(out) < many:
                out.append(z[k].pop())
    return out


def add(who, ids):
    return {'add': [{'owner': who, 'item': i} for i in ids], 'remove': []}


def looks(nth, kind, rnd, k=2, clothes=None):
    import characters as C
    out = sorted(x['id'] for x in C.looks() if x['inv'] == nth and x['kind'] == kind and not x.get('whole')
                 and (clothes is None or bool(x['clothes']) == clothes))
    return rnd.sample(out, k)


def use(A):
    """The app's slot and folder are those of A (2026-12-23: a second test_stay_on.App in one process takes them over; the next Prepare of the
    first one then read the second one's save: the "save_stale_item" of part setnext was this, not a fault of the editor)."""
    A.app.DATA = A.tmp / 'data'
    A.app.STATE['slots'] = [A.slot]
    A.app._import_slot = lambda s, data, ch, *a, **k: A.made.append((bytes(data), ch))
    A.app.uploaded = lambda: False


class Run:
    """One job: the app on a temp folder, the checks, and what a save of the game does."""
    def __init__(self, src, nth):
        self.A, self.tell, self.nth, self.who = T.App(), T.Tell(), nth, WHO[nth]
        self.b0, self.tag = load(src), '%s%02d %s' % (src[0][0], src[1], WHO[nth])
        self.notes = {}

    def prep(self, b, body, look=None, clothes=False, more=None):
        use(self.A)
        ch = [dict(self.A.look(b, self.nth, look, clothes), **(more or {}))] if look else []
        self.A.app.JOB['log'] = []
        z, _ = self.A.prepare(b, dict(body, changes=ch + list(body.get('changes') or [])))
        self.said = [x['m'] for x in self.A.app.JOB['log']]
        return z

    def ok(self, z, what):
        return self.tell(isinstance(z, bytes), '%s %s: Prepare' % (self.tag, what), getattr(z, 'code', '') + ' ' + str(getattr(z, 'detail', z))[:300])

    def stays(self, z, want, what, before=(), look=None):
        """want: tattoo ids that must be worn and owned; before: worn before, still worn; look: the look that must read as on."""
        import characters as C
        r = tats(z, self.who)
        if not self.tell(r is not None, '%s %s: the tattoos read' % (self.tag, what)):
            return
        w, o = r
        self.tell(set(want) <= w and set(want) <= o, '%s %s: the %d tattoos are worn and owned' % (self.tag, what, len(want)),
                  sorted(set(want) - (w & o)))
        if before:
            self.tell(set(before) <= w, '%s %s: the %d worn before stay' % (self.tag, what, len(before)), sorted(set(before) - w))
        lay = layout(z, self.who)
        self.tell(not lay, '%s %s: laid out as the game writes them' % (self.tag, what), lay)
        if look:
            row = next(x for x in C.read(z) if x['inv'] == self.nth)
            self.tell(row['now'] == look and not row['again'], '%s %s: the look %s is on, nothing to repair' % (self.tag, what, look), (row['now'], row['again']))

    def game(self, z):
        return T.game_saves(z, self.nth)

    def played(self, z, want, what, before=(), look=None):
        """A save in the game, both ways: as test_stay_on has it (the look records keep their kits), and the stricter way of the one real
        pair (a kit whose only record waited past 22 goes out of every look record): the tattoos must stay in both. -> the first one."""
        g = self.game(z)
        self.stays(g, want, what + ', a save in the game', before, look)
        self.stays(T.game_saves(z, self.nth, looks=True), want, what + ', a save in the game (the strict way)', before)
        return g


# ---- stick
def stick(job):
    src, nth, kind = job
    R = Run(src, nth)
    b, who = R.b0, R.who
    r0 = tats(b, who)
    if r0 is None:
        return R.tell.n, R.tell.bad, {'skip': 1}
    was, rnd = r0[0], random.Random(src[1] * 10 + nth)
    new = picks(b, who, src[1] * 2 + nth)
    L1, L2 = looks(nth, kind, rnd)
    R.tag += ' %s %s -> %s' % (kind, L1, L2)
    one = R.prep(b, {'tattoos': add(who, new)})
    if not R.ok(one, 'own look + 8'):
        return R.tell.n, R.tell.bad, {}
    R.stays(one, new, 'own look + 8', was)
    ap = appended(b, one, who, new)
    R.tell(not ap, R.tag + ' own look + 8: each new tattoo at the end of every record that holds tattoos, the rest as it was', ap)
    x = R.played(one, new, 'own look + 8', was)
    for i, L in enumerate((L1, L2)):
        y = R.prep(x, {}, L)
        if not R.ok(y, 'swap %d' % (i + 1)):
            return R.tell.n, R.tell.bad, {}
        R.stays(y, new, 'swap %d' % (i + 1), was, L)
        x = R.played(y, new, 'swap %d' % (i + 1), was, L)
    y = R.prep(x, {}, 'own')
    if R.ok(y, 'back to the own look'):
        R.played(y, new, 'back to the own look', was, 'own')
    y = R.prep(b, {}, L1)
    if R.ok(y, 'swap first'):
        z = R.prep(y, {'tattoos': add(who, new)})
        if R.ok(z, 'swap first, then the 8'):
            R.stays(z, new, 'swap first, then the 8', was, L1)
            R.played(z, new, 'swap first, then the 8', was, L1)
    z = R.prep(b, {'tattoos': add(who, new)}, L1)
    if R.ok(z, 'swap and 8 in one Prepare'):
        R.stays(z, new, 'swap and 8 in one Prepare', was, L1)
        R.played(z, new, 'swap and 8 in one Prepare', was, L1)
    return R.tell.n, R.tell.bad, {}


# ---- npc
def npc(job):
    src, nth = job
    import characters as C
    import npc_ids
    from sgx164 import charlooks as CL
    R = Run(src, nth)
    b, who = R.b0, R.who
    if tats(b, who) is None:
        return R.tell.n, R.tell.bad, {'skip': 1}
    rnd = random.Random(src[1] + 50 * nth)
    L = looks(nth, 'story', rnd, 1)[0]
    p = C._preset(nth, L)
    ids = npc_ids.read(who, '\n'.join('0x' + k for g in ('face', 'hair', 'body') for k, _ in p[g]))['npc']
    R.tag += ' npc from the ids of %s' % L
    new = picks(b, who, src[1] + 3)
    z = R.prep(b, {'tattoos': add(who, new)}, 'npc', False, {'npc': ids})
    if R.ok(z, 'NPC from IDs + 8'):
        R.stays(z, new, 'NPC from IDs + 8', tats(b, who)[0])
        g = R.played(z, new, 'NPC from IDs + 8', tats(b, who)[0])
        # (2026-12-23: the NPC from IDs alone already reads as "put it on again" on these saves, tattoos or not: not a tattoo fault, told to
        # the lead; here the tattoos must add nothing to repair)
        alone = R.prep(b, {}, 'npc', False, {'npc': ids})
        row, was_ = (next(x for x in C.read(y) if x['inv'] == nth) for y in (g, T.game_saves(alone, nth)))
        R.tell(row['now'] not in (None, 'own') and row['now'] == was_['now'] and row['again'] == was_['again'],
               R.tag + ': the NPC is still on, the tattoos add nothing to repair', (row['now'], row['again'], was_['again']))
        _ = CL
    return R.tell.n, R.tell.bad, {}


# ---- clothes
def clothes(job):
    src, nth = job
    R = Run(src, nth)
    b, who = R.b0, R.who
    if tats(b, who) is None:
        return R.tell.n, R.tell.bad, {'skip': 1}
    L1, L2 = looks(nth, 'story', random.Random(src[1] + 7 * nth), 2, True)
    R.tag += ' with clothes %s -> %s' % (L1, L2)
    new, was = picks(b, who, src[1] + 11), tats(b, who)[0]
    z = R.prep(b, {'tattoos': add(who, new)}, L1, True)
    if not R.ok(z, 'look with clothes + 8'):
        return R.tell.n, R.tell.bad, {}
    R.stays(z, new, 'look with clothes + 8', was, L1)
    g = R.played(z, new, 'look with clothes + 8', was, L1)
    y = R.prep(g, {}, L2, True)
    if R.ok(y, 'the next look with clothes'):
        R.stays(y, new, 'the next look with clothes', was, L2)
        R.played(y, new, 'the next look with clothes', was, L2)
    return R.tell.n, R.tell.bad, {}


# ---- set
def tset(job, nextlook=False):
    """Another person's tattoos (look_parts kind 'tattoos': a set, or a single one) with 4 shop tattoos, over a look or the own look: a
    save in the game, a second swap, the own look back: they come along every time, as the parlour's do (2026-12-23); then "off" takes
    all of it off without a trace."""
    src, nth, many, start = job
    import characters as C
    import look_parts as LP
    import stay_on as SO
    import tattoo_places as TP
    R = Run(src, nth)
    b, who = R.b0, R.who
    if tats(b, who) is None:
        return R.tell.n, R.tell.bad, {'skip': 1}
    rnd = random.Random(src[1] * 3 + nth + len(many))
    L1, L2 = looks(nth, 'story', rnd, 2)
    its = {k for L in (L1, L2) for g in C.CL.GROUPS for k, _ in C._preset(nth, L)[g]}
    sets = [e for e in LP.offer()[who] if e['kind'] == 'tattoos' and not its & set(e['kits']) and (len(e['kits']) > 1) == (many == 'set')]
    sets = [e for e in sets if any(TP.what(k) == 'tattoo' for k in e['kits'])] or sets          # (a real tattoo where there is one)
    e = rnd.choice(sets)
    first = L1 if start == 'look' else None
    R.tag += ' %s %s (%d pieces) over %s -> %s -> %s -> own' % (many, e['id'], len(e['kits']), first or 'the own look', L1 if not first else L2, L2 if not first else 'own')
    new, was = picks(b, who, src[1] + 17, 4), tats(b, who)[0]
    z = R.prep(b, {'tattoos': add(who, new), 'parts': {who: {'on': [{'id': e['id']}]}}}, first)
    if not R.ok(z, 'the tattoos of another + 4 shop tattoos'):
        return R.tell.n, R.tell.bad, {}
    R.stays(z, new, 'on', was)
    have = lambda x: {k for k, _ in C._state(C._section(x), nth)['kits'].get(C.PA.BASE, [])}    # noqa: E731
    on = lambda x: e['id'] in {q['id'] for q in LP.read_text(LP._texts(x)[1], who)}            # noqa: E731
    R.tell(set(e['kits']) <= have(z) and on(z), R.tag + ': they are on', sorted(set(e['kits']) - have(z)))
    late = {k['kit'] for x in SO.late(z, (nth,)) for k in x['late']}
    g = R.played(z, new, 'on', was)
    lost = set(e['kits']) - have(g)
    R.tell(not lost or lost <= late, R.tag + ': after a save in the game they are whole, or the Review named what goes', (sorted(lost), sorted(late)))
    steps = [L2, 'own'] if first else [L1, L2, 'own']
    x = g
    for L in steps:
        y = R.prep(x, {}, L)
        if not R.ok(y, 'then ' + L):
            return R.tell.n, R.tell.bad, {}
        R.stays(y, new, 'then ' + L, was, L if L != 'own' else None)
        if L == 'own':                                                # (the own look with a part of another reads 'mixed')
            row = next(q for q in C.read(y) if q['inv'] == nth)
            R.tell(row['now'] in ('own', 'mixed') and not row['again'], R.tag + ': the own look is back, nothing to repair', (row['now'], row['again']))
        R.tell(on(y) and set(e['kits']) <= have(y), '%s then %s: they came along' % (R.tag, L), sorted(set(e['kits']) - have(y)))
        x = R.played(y, new, 'then ' + L, was, L if L != 'own' else None)
        R.tell(on(x), '%s then %s, a save in the game: still on' % (R.tag, L))
    y = R.prep(x, {'parts': {who: {'off': [e['id']]}}})
    if R.ok(y, 'off'):
        st = C._state(C._section(y), nth)
        left = {k for r, v in st['kits'].items() for k, _ in v} & set(e['kits'])
        drawn = {NW_kit(q) for q in T.entries(y, nth)} & set(e['kits'])
        R.tell(not on(y) and not left and not drawn, R.tag + ': "off" takes all of it off without a trace', (sorted(left), sorted(drawn)))
        R.stays(y, new, 'off', was)
        A2, p = T.App(), b                                            # the same steps without the tattoos of another: the same save
        use(A2)
        p = A2.prepare(p, {'changes': [A2.look(p, nth, first)] if first else [], 'tattoos': add(who, new)})[0]
        for L in steps:
            p = T.game_saves(p, nth) if isinstance(p, bytes) else p
            use(A2)
            p = A2.prepare(p, {'changes': [A2.look(p, nth, L)]})[0] if isinstance(p, bytes) else p
        p = T.game_saves(p, nth) if isinstance(p, bytes) else p
        R.tell(isinstance(p, bytes) and p.rstrip(b'\0') == y.rstrip(b'\0'), R.tag + ': "off" gives byte for byte the save the same steps give without them')
        if not nextlook:
            return R.tell.n, R.tell.bad, {'set_jobs': 1}
        use(A2)
        p2 = A2.prepare(p, {'changes': [A2.look(p, nth, L1)]})[0] if isinstance(p, bytes) else p
        y2 = R.prep(y, {}, L1)
        R.tell(isinstance(y2, bytes) and not on(y2) or not isinstance(y2, bytes) and getattr(y2, 'code', 1) == getattr(p2, 'code', 2),
               R.tag + ': taken off, it does not come back with the next look (or the next look is refused as without them)',
               (getattr(y2, 'code', ''), getattr(p2, 'code', 'saved'), isinstance(y2, bytes) and on(y2)))
        R.notes = {'set_jobs': 1, 'next_look_refused_%s' % getattr(y2, 'code', 'none'): 1}
    return R.tell.n, R.tell.bad, R.notes or {'set_jobs': 1}


def setnext(job):
    """part 'setnext': after "off" the next look goes on and they stay off."""
    return tset(job, True)


def NW_kit(e):
    import npcwear as NW
    return NW._kitid(e)


# ---- putall
def putall(job):
    src, nth, L = job
    R = Run(src, nth)
    b, who = R.b0, R.who
    c = TT().read(b)['characters'][who]
    idle = sorted(i for i, v in c['have'].items() if v['owned'] and not v['worn'])
    if not R.tell(idle, R.tag + ': this save has tattoos owned but not worn', len(idle)):
        return R.tell.n, R.tell.bad, {}
    R.tag += ' put all %d on%s' % (len(idle), ' over ' + L if L else '')
    if L:
        L = looks(nth, 'story', random.Random(src[1]), 1)[0]
        alone = R.prep(b, {}, L)
        if not isinstance(alone, bytes):                              # (an early save: no look can go on, tattoos or not)
            R.tell(getattr(alone, 'code', '') == 'save_playas_unknown', R.tag + ': the look alone is refused the same way', getattr(alone, 'code', alone))
            return R.tell.n, R.tell.bad, {'putall_no_look': 1}
    z = R.prep(b, {'tattoos': add(who, idle)}, L)
    if R.ok(z, 'Put all on'):
        R.stays(z, idle, 'Put all on', look=L or None)
        R.played(z, idle, 'Put all on', look=L or None)
        rows = TT().read(z)['characters'][who]['have']
        R.tell(sum(v['owned'] for v in rows.values()) == sum(v['owned'] for v in c['have'].values()), R.tag + ': no tattoo is owned twice or lost')
        R.notes = {'putall_said': int(any('tattoo' in m.lower() and ('most' in m or 'show' in m) for m in R.said))}
    return R.tell.n, R.tell.bad, R.notes


# ---- off
def off(job):
    src, nth = job
    R = Run(src, nth)
    b, who = R.b0, R.who
    if tats(b, who) is None:
        return R.tell.n, R.tell.bad, {'skip': 1}
    L = looks(nth, 'story', random.Random(src[1] + 29 * nth), 1)[0]
    new, was = picks(b, who, src[1] + 23), sorted(tats(b, who)[0])
    R.tag += ' over %s' % L
    z = R.prep(b, {'tattoos': add(who, new)}, L)
    if not R.ok(z, 'look + 8'):
        return R.tell.n, R.tell.bad, {}
    z = R.game(z)
    go = new[:2] + was[:1]
    y = R.prep(z, {'tattoos': {'add': [], 'remove': [{'owner': who, 'item': i} for i in go]}})
    if R.ok(y, 'take %d off while the look is on' % len(go)):
        w, o = tats(y, who)
        R.tell(not set(go) & (w | o), R.tag + ': those are gone, row and kit', sorted(set(go) & (w | o)))
        R.stays(y, [i for i in new if i not in go], 'take some off', [i for i in was if i not in go], L)
        R.played(y, [i for i in new if i not in go], 'take some off', [i for i in was if i not in go], L)
    return R.tell.n, R.tell.bad, {}


# ---- combo
def combo(job):
    src, nth, L = job
    import characters as C
    import npcwear as NW
    from sgx164 import barber as BB, charlooks as CL
    R = Run(src, nth)
    b, who = R.b0, R.who
    if tats(b, who) is None:
        return R.tell.n, R.tell.bad, {'skip': 1}
    rnd = random.Random(src[1] + 31 * nth)
    L = L and looks(nth, 'story', rnd, 1)[0]
    R.tag += ' tattoos + hair + clothes + sliders' + (' over ' + L if L else '')
    new, was = picks(b, who, src[1] + 37, 6), tats(b, who)[0]
    style = rnd.choice(sorted(k for k, v in BB.BY_ID[who]['style'].items() if v['row']))
    kit = rnd.choice(sorted(T.by_slot(nth)[T.NECK]))
    row = next(x for x in C.read(b) if x['inv'] == nth)
    shape = {s['id']: s['opts'][-1][1] for s in CL.SLIDERS[:3]}
    ch = {'src': 'characters', 'inv': nth, 'idx': 0, 'value': 0, 'newValue': 1, 'now': row['now'], 'look': L or None, 'clothes': False,
          'shape': shape, 'shapeNow': row['shape']}
    z = R.prep(b, {'changes': [ch], 'tattoos': add(who, new), 'barber': {who: {'style': style}}, 'npcWear': [{'inv': nth, 'kit': kit, 'state': BASE}]})
    if not R.ok(z, 'all in one Prepare'):
        return R.tell.n, R.tell.bad, {}
    R.stays(T.game_saves(z, nth, looks=True), new, 'all in one Prepare, a save in the game (the strict way)', was)
    for tag, x in (('all in one Prepare', z), ('all in one Prepare, a save in the game', R.game(z))):
        R.stays(x, new, tag, was)
        r = next(y for y in C.read(x) if y['inv'] == nth)
        R.tell(r['shape'] == shape, '%s %s: the sliders are set' % (R.tag, tag), r['shape'])
        R.tell(kit in T.on(x, nth), '%s %s: the NPC piece is on' % (R.tag, tag))
        R.tell(int(style, 16) in {k for k, _ in C._state(C._section(x), nth)['kits'].get(C.PA.BASE, [])} or
               style in {k for k, _ in C._state(C._section(x), nth)['kits'].get(C.PA.BASE, [])}, '%s %s: the hair is in the look' % (R.tag, tag))
        R.tell(not L or r['now'] == L, '%s %s: the look is on' % (R.tag, tag), r['now'])
    _ = NW
    return R.tell.n, R.tell.bad, {}


# ---- limits
def limits(job):
    src, nth, many = job
    R = Run(src, nth)
    b, who = R.b0, R.who
    r0 = tats(b, who)
    if r0 is None:
        return R.tell.n, R.tell.bad, {'skip': 1}
    M = TT()
    k0 = M.read(b)['characters'][who]['lookKits']
    want = many - len(r0[0]) if many > 0 else M.KITS_MOST + 1 - k0            # many 0: one past the 60 pieces
    new = picks(b, who, src[1] + many, want)
    R.tag += ' %d worn (%d new, %d pieces before)' % (len(r0[0]) + len(new), len(new), k0)
    z = R.prep(b, {'tattoos': add(who, new)})
    said = [m for m in R.said if 'most seen' in m or 'may not show' in m.lower()]
    R.notes = {'limit:%s:%d:%d' % (who, len(r0[0]) + len(new), M.read(z)['characters'][who]['lookKits'] if isinstance(z, bytes) else -1):
               (('saved' if isinstance(z, bytes) else 'refused: ' + str(getattr(z, 'detail', z))[:160]) + ' | ' + ' / '.join(said)[:300])}
    if R.ok(z, 'Prepare'):
        R.stays(z, new, 'past the most seen', r0[0])
        R.played(z, new, 'past the most seen', r0[0])
        past = len(r0[0]) + len(new) > M.SEEN_MOST or M.read(z)['characters'][who]['lookKits'] > M.KITS_MOST
        R.tell(not past or said, R.tag + ': Show details says it is more than the game was seen with', R.said[-6:])
    return R.tell.n, R.tell.bad, R.notes


L_, V_ = 'learn', 'vehicles'
PARTS = {'stick': (stick, [((L_, n), k, ('story', 'people')[(n + k) % 2]) for n in range(1, 9) for k in (0, 1)]
                   + [((V_, n), n % 2, ('story', 'people')[n % 2]) for n in (5, 6, 7, 8)]),
         'npc': (npc, [((L_, 2), 0), ((L_, 6), 1), ((V_, 5), 1)]),
         'clothes': (clothes, [((L_, 3), 1), ((L_, 7), 0), ((V_, 6), 1)]),
         'set': (tset, [((L_, 4), 0, 'set', 'look'), ((L_, 8), 1, 'set', 'own'), ((V_, 7), 0, 'single', 'look'), ((L_, 1), 1, 'single', 'own'),
                       ((L_, 2), 0, 'set', 'own'), ((L_, 5), 1, 'set', 'look'), ((L_, 6), 0, 'single', 'own'), ((L_, 3), 1, 'single', 'look')]),
         'setnext': (setnext, [((L_, 4), 0, 'set', 'look'), ((L_, 6), 0, 'single', 'own')]),
         'putall': (putall, [((V_, 1), 0, ''), ((V_, 2), 1, ''), ((V_, 1), 1, 'story'), ((V_, 2), 0, 'story')]),
         'off': (off, [((L_, 5), 0), ((V_, 8), 1), ((L_, 1), 0)]),
         'combo': (combo, [((L_, 2), 1, ''), ((L_, 6), 0, ''), ((V_, 10), 1, 'look')]),
         'limits': (limits, [((L_, 4), k, m) for k in (0, 1) for m in (18, 25, 40, 0)] + [((V_, 3), 0, 25), ((V_, 3), 1, 25)])}


def run(x):
    name, job = x
    try:
        return name, PARTS[name][0](job)
    except Exception:  # noqa: BLE001 (a case that breaks is one FAIL; the others run)
        import traceback
        return name, (1, ['%s %r broke: %s' % (name, job, traceback.format_exc()[-900:])], {})


def main():
    want = [x for x in sys.argv[1:] if x in PARTS] or list(PARTS)
    jobs = [(name, j) for name in want for j in PARTS[name][1]]
    n, bad, notes = 0, [], collections.Counter()
    said = []
    with ProcessPoolExecutor(min(8, os.cpu_count() or 1)) as ex:
        for name, (m, b, note) in ex.map(run, jobs):
            n += m
            bad += b
            for k, v in note.items():
                if isinstance(v, int):
                    notes[k] += v
                else:
                    said.append('%s  %s' % (k, v))
    for x in sorted(said):
        print('  ' + x)
    if notes:
        print('  ' + ', '.join('%s %d' % kv for kv in sorted(notes.items())))
    for x in bad:
        print('    FAIL', x)
    print('test_tattoo_stick: %d/%d passed   (%d jobs, %.0f s)' % (n - len(bad), n, len(jobs), time.time() - T0))
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
