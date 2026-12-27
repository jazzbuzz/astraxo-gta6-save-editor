# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
"""KEEP IT ON (keep_on.py) and the step of a Prepare that uses it (app._keep_on). On the 8 real saves of testdata/learn, in memory; the app's own
functions run on a temp folder (no PS5, no network, nothing of the user's). The player who picks up hats and glasses is test_stay_on.finds: what 482
real saves and a public PS5 test show the game do.
  lock     a look with its clothes, an NPC chain and rings through the app with 'keepOn': the player picks up 12 hats and 12 glasses and not one piece
           goes; he can take as many as rows were left empty; without it pieces go. Every row filled is a shop's hat (glasses) of that character
           or the piece itself, all different; every other section, the selected rows and the other character's rows byte for byte
  own      a hat and shades only NPCs wear: they stand on the wheel themselves, their drawing data at their row's place, as the game writes a found one
  off      switched off: the rows it filled are empty again, the hats he found stay; the pieces do not move
  follow   a character whose rows were filled: another look, then the own look back: the rows follow without being asked, none is left behind
  alone    'keepOn' and nothing else: an old look (written with the pieces at the front, as 2.6.2 did) gets the safe places and the lock; a second time
           there is nothing to change; money alone moves nothing
  tools    a save where another tool put clothes into the glasses' places, one of a character without any list, one nobody used the wheel in
  vest     a vest no shop sells beside the shops' body armour: read() says so; "Take body armour out" with it in one Prepare: the shops' vests and the armour
           points go, the modded vest stays on in its place, and read() has nothing more to say
  second   what the second look at this change asked for (review, 2026-12-27): what the page sends of its own accord touches only the character the Prepare
           changes, the other one keeps list and rows text for text; the same Prepare twice gives the same places; a piece taken off in the game keeps its
           data while there is a place; the piece missed most never stands beside a found hat without data while another place is there; the counts; with
           nothing of ours in use the list stays as it was, pieces in the glasses' places too; two rows with one hat; a character whose looks can't be read whole; a wheel in its first minutes
  refuse   a wheel that is not laid out as known: nothing is written to it, Prepare goes on; wrong requests; keep_on.apply alone refuses
Run: python -B engine/test_keep_on.py [part ...]"""
import json
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor

import test_stay_on as T

SO, NW, C, PA, CL, money, BASE, WHO = T.SO, T.NW, T.C, T.PA, T.CL, T.money, T.BASE, T.WHO
import keep_on as KO              # noqa: E402
import maskwheel as MW            # noqa: E402
from sgx import items as SI       # noqa: E402

T0 = time.time()


def parts(b):
    return money._load(b)[1]


def wheel_at(b):
    ents = money._load(b)[0]
    return money._sec(ents, MW.SEC)


def rows(b):
    return MW._parse(parts(b)[wheel_at(b)])


def put_rows(b, new, sel=None):
    """b with other rows on the wheel, in the game's own form."""
    ents, secs, gaps, head, tail = money._load(b)
    i = wheel_at(b)
    old, was = MW._parse(secs[i])
    secs = list(secs)
    secs[i] = json.dumps({MW.K_TOP: {MW.K_SEC: {MW.K_PAY: {MW.K_ROWS: new, MW.K_SEL: was if sel is None else sel}}}}, separators=(',', ':')).encode()
    return money._rebuild(head, [list(e) for e in ents], secs, gaps, tail)


def save(n):
    """T.save(n). Save 7 is from the first minutes of the story, nobody has used the item wheel in it yet: with a choice on it, as every later save has
    (refuse and second look at it as it is)."""
    b = T.save(n)
    return b if any(any(r.values()) for rs in rows(b) for r in rs) else put_rows(b, rows(b)[0], rows(T.save(4))[1])


def put_list(b, nth, entries):
    t = C._section(b)
    return C._file(b, C._write(t, C._state(t, nth)['li'], [([PA.K_HEAD], b'[' + b','.join(entries) + b']')]))


def used(b, nth):
    return {k for k, r in T.rank_of(b, nth).items() if r[0] < 7}


def row_of(b, nth):
    return next(x for x in KO.read(b) if x['inv'] == nth)


def same_rest(tell, a, z, nth, tag):
    """Only the wheel's rows of character nth differ between a and z."""
    i, (r1, s1), (r2, s2) = wheel_at(a), rows(a), rows(z)
    tell(all(x == y for k, (x, y) in enumerate(zip(parts(a), parts(z))) if k != i), tag + ': every other section byte for byte')
    not_mine = lambda rs: [r for r in rs if any(r.values()) and (r[MW.K_INV] != MW.INV[WHO[nth]] or '%08x' % (r[MW.K_CAT] & MW.MASK) not in dict(SO.FOUND))]      # noqa: E731
    tell(s1 == s2 and not_mine(r1) == not_mine(r2), tag + ': the selected rows and all other rows as they were')
    inv = [r[MW.K_INV] for r in r2]
    tell(inv == sorted(inv), tag + ": Lucia's rows stand before Jason's")
    tell(json.dumps(json.loads(parts(z)[i]), separators=(',', ':')).encode() == parts(z)[i], tag + ": the game's own form")


def shape(tell, b, nth, tag):
    """The two lists as the game has them: 10 rows, all different; ours are hats (glasses) of the shops for that character."""
    w = T.wheel(b, nth)
    for cat, places in SO.FOUND:
        have = [w[p] for p in places if w[p]]
        tell(len(have) == len(set(have)), tag + ': all different', have)
        for k in set(have) & set(KO.FILL[nth][cat]):
            it = SI.ITEMS.get(int(k, 16)) or {}
            tell(it.get('s') == ('a037e99f' if places is SO.HATS else '671df70d') and it.get('c') == 'LJ'[nth], tag + ': a hat (glasses) of the shops for this character', (k, it))


def lock(job):
    n, nth, look = job
    tell, A, b0, slots = T.Tell(), T.App(), save(n), T.by_slot(nth)
    tag = 'lock save%02d %s %s' % (n, WHO[nth], look)
    ask = {'changes': [A.look(b0, nth, look, True)], 'npcWear': [{'inv': nth, 'kit': sorted(slots[s])[n % len(slots[s])], 'state': BASE} for s in (T.NECK, T.RINGS) if slots.get(s)]}
    plain, _ = A.prepare(b0, ask)
    said = A.check(b0, dict(ask, keepOn={WHO[nth]: True}))
    z, hist = A.prepare(b0, dict(ask, keepOn={WHO[nth]: True}))
    if not tell(isinstance(z, bytes) and isinstance(plain, bytes), tag + ': goes on', getattr(z, 'args', z)):
        return tell.n, tell.bad, {}
    later, _ = A.prepare(plain, {'changes': [], 'keepOn': {WHO[nth]: True}})
    tell({NW._kitid(e) for e in T.entries(z, nth)[:NW.CACHE_N]} == {NW._kitid(e) for e in T.entries(plain, nth)[:NW.CACHE_N]} and sorted(T.entries(z, nth)) == sorted(T.entries(plain, nth)), tag + ': the same pieces have a place as without the lock')
    tell(isinstance(later, bytes) and T.entries(later, nth) == T.entries(z, nth) and T.wheel(later, nth) == T.wheel(z, nth), tag + ': the lock asked for later gives the very same')
    same_rest(tell, plain, KO.apply(plain, {nth: True})[0], nth, tag)
    shape(tell, z, nth, tag)
    pieces, have = used(z, nth), {NW._kitid(e) for e in T.entries(z, nth)[:NW.CACHE_N]}
    empty = sum(not v for v in T.wheel(z, nth).values())
    left, took = T.finds(z, nth, 12, 12)
    tell(pieces & have <= left, tag + ': 12 hats and 12 glasses found: not one piece goes', sorted(pieces & have - left))
    tell(took == empty, tag + ': he can take as many as rows are empty', (took, empty))
    lost = pieces & have - T.finds(plain, nth, 12, 12)[0]
    tell(bool(lost), tag + ': without it pieces go', len(lost))
    r = row_of(z, nth)
    tell(r['on'] and not r['open'] and r['pieces'] and r['found'] == row_of(plain, nth)['found'] + r['pieces'] * 0 + len(KO.apply(plain, {nth: True})[1][0]['own']),
         tag + ': it reads as on, the hats he found are counted alone', (r, row_of(plain, nth)))
    tell([h['kind'] for h in hist or []][-1:] == ['keepon'], tag + ': its History', hist)
    tell(said.get('keep') == A.slot.get('keep') == [{'who': WHO[nth], 'pieces': r['pieces'], 'on': True, 'found': r['found'], 'open': 0}], tag + ': the check and Prepare say the same', (said.get('keep'), A.slot.get('keep')))
    row = next(x for x in C.read(z) if x['inv'] == nth)
    tell(row['now'] == look and not row['again'] and not row['risk'], tag + ': the look is on, nothing to repair', (row['now'], row['again'], row['risk']))
    g = T.game_saves(z, nth, looks=True)
    tell(row_of(g, nth)['on'] and pieces & have <= used(g, nth), tag + ': and after a save in the game')
    return tell.n, tell.bad, {'pieces': len(pieces), 'lost': len(lost)}


def own(job):
    import drawings as D
    n, nth = job
    tell, A, b0, slots = T.Tell(), T.App(), save(n), T.by_slot(nth)
    tag = 'own save%02d %s' % (n, WHO[nth])
    hat = next(k for k in sorted(slots[T.HATS]) if D.place(k) == KO.HAT and int(k, 16) not in SI.ITEMS)
    shades = next(k for k in sorted(slots[T.GLASSES]) if D.place(k) in SO.SHADES and int(k, 16) not in SI.ITEMS)
    z, _ = A.prepare(b0, {'changes': [], 'npcWear': [{'inv': nth, 'kit': k, 'state': BASE} for k in (hat, shades)], 'keepOn': {WHO[nth]: True}})
    if not isinstance(z, bytes):                       # (a save where NPC clothes can't go on: its own refusal)
        return tell.n, tell.bad, {}
    w, ids = T.wheel(z, nth), [NW._kitid(e) for e in T.entries(z, nth)]
    for k, places in ((hat, SO.HATS), (shades, SO.GLASSES)):
        at = [p for p in places if w[p] == k]
        tell(len(at) == 1 and ids[at[0]] == k and ids.count(k) == 1, tag + ': %s is on the wheel, its data at its row' % k, (at, [i for i, x in enumerate(ids) if x == k]))
    tell({hat, shades} <= T.worn(z, nth) and {hat, shades} <= T.finds(z, nth, 12, 12)[0], tag + ': both worn, and they stay')
    off, _ = A.prepare(z, {'changes': [], 'wearNow': [{'inv': nth, 'off': [hat]}]})
    tell(isinstance(off, bytes) and hat not in T.worn(off, nth) and any(T.wheel(off, nth)[p] == hat for p in SO.HATS), tag + ': taken off, it is still on the wheel, as a found hat',
         getattr(off, 'args', ''))
    return tell.n, tell.bad, {}


def off(job):
    n, nth, look = job
    tell, A, b0 = T.Tell(), T.App(), save(n)
    tag = 'off save%02d %s %s' % (n, WHO[nth], look)
    plain, _ = A.prepare(b0, {'changes': [A.look(b0, nth, look, True)]})
    z, _ = A.prepare(b0, {'changes': [A.look(b0, nth, look, True)], 'keepOn': {WHO[nth]: True}})
    back, _ = A.prepare(z, {'changes': [], 'keepOn': {WHO[nth]: False}})
    if not tell(isinstance(back, bytes), tag + ': it can be switched off alone', getattr(back, 'args', back)):
        return tell.n, tell.bad, {}
    own_ = {k for _, k in KO.apply(plain, {nth: True})[1][0]['own']}
    want = {p: k for p, k in T.wheel(plain, nth).items()}
    tell({p: '' if k in own_ else k for p, k in T.wheel(back, nth).items()} == want, tag + ': the rows are empty again, the hats he found are there', (T.wheel(back, nth), want))
    tell(C._section(back) == C._section(z), tag + ': no piece moves')
    again, _ = A.prepare(back, {'changes': [], 'keepOn': {WHO[nth]: False}})
    tell(getattr(again, 'code', '') == 'no_change', tag + ': off twice is nothing to change', getattr(again, 'args', 'saved'))
    return tell.n, tell.bad, {}


def follow(job):
    n, nth, a, z = job
    tell, A, b0 = T.Tell(), T.App(), save(n)
    tag = 'follow save%02d %s %s -> %s' % (n, WHO[nth], a, z)
    one, _ = A.prepare(b0, {'changes': [A.look(b0, nth, a, True)], 'keepOn': {WHO[nth]: True}})
    two, _ = A.prepare(one, {'changes': [A.look(one, nth, z, True)]})                          # (not asked: an older page, a look from elsewhere)
    if not tell(isinstance(two, bytes), tag + ': the second look goes on', getattr(two, 'args', two)):
        return tell.n, tell.bad, {}
    r = row_of(two, nth)
    tell(r['on'] and not r['open'], tag + ': the rows follow', r)
    shape(tell, two, nth, tag)
    mine = {i for i, e in enumerate(T.entries(two, nth)) if NW._kitid(e) in used(two, nth)}
    w = T.wheel(two, nth)
    tell(all(p in mine for cat, places in SO.FOUND for p in places if w[p] in KO.FILL[nth][cat]), tag + ': no row is filled beside an empty place', w)
    home, _ = A.prepare(two, {'changes': [A.look(two, nth, 'own')]})
    tell(isinstance(home, bytes) and not row_of(home, nth)['open'], tag + ': the own look comes back', getattr(home, 'args', ''))
    if isinstance(home, bytes):
        left = [k for cat, places in SO.FOUND for p in places for k in [T.wheel(home, nth)[p]] if k in KO.FILL[nth][cat]]
        tell(len(left) <= row_of(home, nth)['pieces'], tag + ': none of its rows is left behind', (left, row_of(home, nth)))
    return tell.n, tell.bad, {}


def alone(job):
    n, nth, look = job
    tell, A, b0 = T.Tell(), T.App(), save(n)
    tag = 'alone save%02d %s %s' % (n, WHO[nth], look)
    old = SO.lean(C.apply(b0, [{'inv': nth, 'look': look, 'clothes': True}])[0], (nth,))[0]     # the look writer's order: the face at 12, what does not fit past 22
    before = row_of(old, nth)
    tell(before['open'] and not before['on'], tag + ': an old look is not safe', before)
    z, hist = A.prepare(old, {'changes': [], 'keepOn': {WHO[nth]: True}})
    if not tell(isinstance(z, bytes), tag + ': the button alone does it', getattr(z, 'args', z)):
        return tell.n, tell.bad, {}
    tell([h['kind'] for h in hist or []] == ['keepon'], tag + ': one change in the History', hist)
    r, pieces = row_of(z, nth), used(old, nth)
    tell(r['on'] and len(r['late']) <= len(before['late']) and set(r['late']) <= set(before['late']), tag + ': safe now', (before['late'], r))
    tell(pieces - set(r['late']) <= T.finds(z, nth, 12, 12)[0], tag + ': and nothing goes when he picks up hats')
    tell(T.worn(z, nth) == T.worn(old, nth) and T.body(z, nth) == T.body(old, nth) and T.entries(z, 1 - nth) == T.entries(old, 1 - nth), tag + ': not one piece changed, the other character neither')
    again, _ = A.prepare(z, {'changes': [], 'keepOn': {WHO[nth]: True}})
    tell(getattr(again, 'code', '') == 'no_change', tag + ': a second time there is nothing to change', getattr(again, 'args', 'saved'))
    cash = next(x for x in money.scan(z, A.app.money_policy())['items'] if 'src' not in x and x.get('kind') in ('stash', 'cash') and x['value'] < x['max'])
    m, _ = A.prepare(z, {'changes': [dict({k: cash[k] for k in ('inv', 'idx', 'value')}, newValue=cash['value'] + 1)]})
    tell(isinstance(m, bytes) and C._section(m) == C._section(z) and parts(m)[wheel_at(m)] == parts(z)[wheel_at(z)], tag + ': money alone moves nothing', getattr(m, 'args', ''))
    return tell.n, tell.bad, {}


def tools(job):
    n, nth, look = job
    tell, A, b0 = T.Tell(), T.App(), save(n)
    tag = 'tools save%02d %s %s' % (n, WHO[nth], look)
    old = SO.lean(C.apply(b0, [{'inv': nth, 'look': look, 'clothes': True}])[0], (nth,))[0]
    es, w = T.entries(old, nth), T.wheel(old, nth)
    free, move = [i for i in range(11, 1, -1) if es[i] == NW.BLANK], [i for i in range(21, 11, -1) if es[i] != NW.BLANK and w[i] != NW._kitid(es[i])]
    new = list(es)
    for a, z in zip(free, move):                       # another tool: clothes in the glasses' places, one of them written in its own way
        new[a], new[z] = es[z], NW.BLANK
    k0 = NW._kitid(new[free[0]])
    new[free[0]] = new[free[0]].replace(b'"$content":"int_array"', b'"$content": "int_array"', 1) if b'"$content":"int_array"' in new[free[0]] else new[free[0]]
    odd = put_list(old, nth, new)
    out, _ = A.prepare(odd, {'changes': [], 'keepOn': {WHO[nth]: True}})
    if tell(isinstance(out, bytes), tag + ': clothes of another tool in the places 2..11: goes through', getattr(out, 'args', out)):
        ids = [NW._kitid(e) for e in T.entries(out, nth)]
        tell(sorted(e for e in T.entries(out, nth) if e != NW.BLANK) == sorted(e for e in new if e != NW.BLANK), tag + ': the same records, that one in its own text too')
        tell(row_of(out, nth)['on'] and used(odd, nth) - set(row_of(out, nth)['late']) <= T.finds(out, nth, 12, 12)[0] and (k0 in ids[2:22] or k0 not in used(odd, nth)), tag + ': all safe', row_of(out, nth))
        swap, _ = A.prepare(out, {'changes': [A.look(out, nth, 'own')]})
        tell(isinstance(swap, bytes) and next(x for x in C.read(swap) if x['inv'] == nth)['now'] == 'own', tag + ': and the own look comes back', getattr(swap, 'args', ''))
    # a character without these lists, without any list, and a wheel nobody ever used
    all_, _sel = rows(old)
    mine = lambda r: r[MW.K_INV] == MW.INV[WHO[nth]]                                            # noqa: E731
    two = [r for r in all_ if not (mine(r) and '%08x' % (r[MW.K_CAT] & MW.MASK) in dict(SO.FOUND))]
    for what, rs in (('no list of found ones', two), ('no list at all', [r for r in all_ if not mine(r)]), ('a wheel nobody used', [{MW.K_INV: 0, MW.K_CAT: 0, MW.K_ITEM: 0}])):
        b = put_rows(old, rs)
        b = SO.order(b, (nth,))[0]
        z, log = KO.apply(b, {nth: True})
        t = '%s, %s' % (tag, what)
        same_rest(tell, b, z, nth, t)
        shape(tell, z, nth, t)
        tell(log and row_of(z, nth)['on'] and used(z, nth) & {NW._kitid(e) for e in T.entries(z, nth)[:23]} <= T.finds(z, nth, 12, 12)[0], t + ': made, and safe', row_of(z, nth))
        tell(len(rows(z)[0]) == len([r for r in rs if any(r.values())]) + 20 or len(rows(z)[0]) == len([r for r in rs if any(r.values())]) + 10, t + ': 10 rows a list', len(rows(z)[0]))
    return tell.n, tell.bad, {}


def row_added(b, nth, kit, worn=True):
    """b with a wardrobe row of this vest at the place for torso armour, as this editor wrote it up to 2.6.2 (not marked worn: it hangs there)."""
    ents, secs, gaps, head, tail = money._load(b)
    i, secs = money._sec(ents, NW.SEC_INV), list(secs)
    secs[i] = NW._add_rows(secs[i], nth, [(int(kit, 16), int(KO.VEST_SLOT, 16), int(BASE, 16))], set())[0]
    if not worn:
        at = next(x['row'] for x in NW.NO._closet(money._invs(secs[i])[nth], nth)['rows'] if x['item'] == int(kit, 16))
        secs[i] = NW._set_tokens(secs[i], nth, {(NW.NO.K_FLAG, at): (b'true', b'false')})
    return money._rebuild(head, [list(e) for e in ents], secs, gaps, tail)


def vest(job):
    n, nth = job
    tell, A, b0 = T.Tell(), T.App(), save(n)
    tag = 'vest save%02d %s' % (n, WHO[nth])
    shop = {'%08x' % v for v in NW.shop_vests()}
    owned = lambda b: {'%08x' % r['item'] for r in next(s for _, s in SO._states(b, (nth,))[1])['closet']['rows']} & shop        # noqa: E731
    kits = sorted(k for k in T.by_slot(nth).get(KO.VEST_SLOT, []) if k not in shop)
    if not kits:
        import drawings as D
        import headcodes as HC
        kits = sorted(k for k in D.kits() if D.place(k) == 'f8bb65be' and k not in shop and HC.body(k) == WHO[nth])[:1]
    if not tell(bool(kits), tag + ': (there is a vest no shop sells for this character)'):
        return tell.n, tell.bad, {}
    tell(not row_of(b0, nth)['vest'], tag + ': nothing to say of a save as the game wrote it')
    z, _ = A.prepare(b0, {'changes': [], 'wearNow': [{'inv': nth, 'on': [[kits[0], BASE]]}], 'keepOn': {WHO[nth]: True}})
    if not isinstance(z, bytes):                       # (clothes can't go on in this save: its own refusal)
        return tell.n, tell.bad, {}
    at_vest = lambda b: ['%08x' % r['item'] for r in next(s for _, s in SO._states(b, (nth,))[1])['closet']['rows'] if '%08x' % r['slot'] == KO.VEST_SLOT and r['where'] == 'wardrobe']   # noqa: E731
    tell(kits[0] not in at_vest(z) and at_vest(z) == at_vest(b0), tag + ": it gets no wardrobe row beside the shops' (ONE VEST ROW)", (at_vest(b0), at_vest(z)))
    # up to 2.6.2 it got one. Beside another vest that row goes and the vest stays on; alone it stays; one that hangs there and is not worn stays too
    was, hang = row_added(z, nth, kits[0]), row_added(b0, nth, kits[0], False)
    tell(kits[0] in at_vest(was) and kits[0] in at_vest(hang), tag + ': (saves of 2.6.2: its row is there)', at_vest(was))
    top = sorted(k for k in T.by_slot(nth)[T.TOPS])[0]
    for what, ask in (('a top put on', {'wearNow': [{'inv': nth, 'on': [[top, BASE]]}], 'keepOn': {WHO[nth]: True}}), ('the button', {'keepOn': {WHO[nth]: True}}),
                      ('put on once more', {'wearNow': [{'inv': nth, 'on': [[kits[0], BASE], [top, BASE]]}]})):
        x, _ = A.prepare(was, dict(ask, changes=[]))
        if what == 'the button' and not at_vest(b0):
            tell(getattr(x, 'code', '') == 'no_change', '%s: a save of 2.6.2, %s: its row alone there: nothing to change' % (tag, what), getattr(x, 'args', 'saved'))
        elif tell(isinstance(x, bytes), '%s: a save of 2.6.2, %s: goes through' % (tag, what), getattr(x, 'args', '')):
            tell(at_vest(x) == (at_vest(b0) or [kits[0]]) and kits[0] in T.worn(x, nth) and kits[0] in {NW._kitid(e) for e in T.entries(x, nth)[:23]},
                 "%s: a save of 2.6.2, %s: beside another vest the row goes, alone it stays; the vest stays on, the others hang there" % (tag, what), (at_vest(b0), at_vest(x)))
    x, _ = A.prepare(hang, {'changes': [], 'wearNow': [{'inv': nth, 'on': [[top, BASE]]}], 'keepOn': {WHO[nth]: True}})
    tell(isinstance(x, bytes) and at_vest(x) == at_vest(hang) and kits[0] not in T.worn(x, nth), tag + ': a vest that hangs there and is not worn stays, with the lock on too', getattr(x, 'args', '') or at_vest(x))
    if owned(was):
        x, _ = A.prepare(was, {'changes': [], 'player': {'armourOff': [WHO[nth]]}})
        tell(isinstance(x, bytes) and not at_vest(x) and not owned(x) and kits[0] in T.worn(x, nth), tag + ': a save of 2.6.2, the armour out: no row left, the vest stays on', getattr(x, 'args', '') or at_vest(x))
    # one of the later versions of the shops' vest, worn: the armour button takes it off the outfit too
    secs_, ia, ii = (lambda s: (s[1], s[5], s[6]))(NW._sections(b0))
    base = NW._state(secs_[ia], secs_[ii], nth)['ptr'] == (NW.WORN, NW.WORN)                    # (saves 1 and 2: a saved outfit is worn, the base one is not what he has on)
    if base:
        late = '%08x' % (SI.J('garment_s01_armortorsomilitary_%s_000_006' % ('fr1', 'mr1')[nth]) & 0xffffffff)
        st = C._state(C._section(b0), nth)
        six = row_added(C._file(b0, C._write(C._section(b0), st['li'], [C._set(st, PA.MAIN, [*st['kits'][PA.MAIN], type(st['kits'][PA.MAIN][0])((late, BASE))])])), nth, late)
        x, _ = A.prepare(six, {'changes': [], 'player': {'armourOff': [WHO[nth]]}})
        tell(late in T.worn(six, nth) and isinstance(x, bytes) and late not in T.worn(x, nth) and not owned(x) and T.worn(x, nth) == T.worn(six, nth) - {late} - owned(six), tag + ': version 6 of the vest, worn: out of the rows and off the outfit', getattr(x, 'args', ''))
    tell(row_of(z, nth)['vest'] == bool(owned(z)), tag + ": said while he owns the shops' too", (owned(z), row_of(z, nth)['vest']))
    if not owned(z):
        return tell.n, tell.bad, {}
    out, _ = A.prepare(z, {'changes': [], 'player': {'armourOff': [WHO[nth]]}, 'keepOn': {WHO[nth]: True}})
    if tell(isinstance(out, bytes), tag + ': the armour comes out', getattr(out, 'args', out)):
        tell(not owned(out) and kits[0] in T.worn(out, nth) and kits[0] in {NW._kitid(e) for e in T.entries(out, nth)[:23]}, tag + ": the shops' vests are gone, the modded one is worn with its data")
        r = row_of(out, nth)
        tell(not r['vest'] and r['on'], tag + ': nothing more to say, and all safe', r)
        both, _ = A.prepare(b0, {'changes': [], 'wearNow': [{'inv': nth, 'on': [[kits[0], BASE]]}], 'player': {'armourOff': [WHO[nth]]}, 'keepOn': {WHO[nth]: True}})
        tell(isinstance(both, bytes) and not owned(both) and kits[0] in T.worn(both, nth) and T.entries(both, nth) == T.entries(out, nth), tag + ': the same in one Prepare', getattr(both, 'args', ''))
    return tell.n, tell.bad, {'vests': 1, 'version6': int(base)}


def more_of(b, A):
    """One dollar more: a change that has nothing to do with clothes."""
    c = next(x for x in money.scan(b, A.app.money_policy())['items'] if 'src' not in x and x.get('kind') in ('stash', 'cash') and x['value'] < x['max'])
    return [dict({k: c[k] for k in ('inv', 'idx', 'value')}, newValue=c['value'] + 1)]


def second(job):
    n, nth, look = job
    tell, A, b0, slots, o = T.Tell(), T.App(), save(n), T.by_slot(nth), 1 - nth
    tag, page = 'second save%02d %s %s' % (n, WHO[nth], look), {'changed': {'lucia': True, 'jason': True}}
    # the other character wears a look whose places are open: a Prepare for this one leaves list and rows alone, text for text
    theirs = {0: 'vicki', 1: 'dook'}[o]
    b1, _ = A.prepare(b0, {'changes': [A.look(b0, o, theirs, True)]})
    if not tell(isinstance(b1, bytes) and row_of(b1, o)['open'], tag + ': (the other one has a look with open places)', getattr(b1, 'args', '')):
        return tell.n, tell.bad, {}
    ask = {'changes': [A.look(b1, nth, look, True)], 'npcWear': [{'inv': nth, 'kit': sorted(slots[s])[n % len(slots[s])], 'state': BASE} for s in (T.NECK, T.RINGS, T.TOPS, T.HATS) if slots.get(s)]}
    z, _ = A.prepare(b1, dict(ask, keepOn=page))
    if not tell(isinstance(z, bytes), tag + ': goes on', getattr(z, 'args', '')):
        return tell.n, tell.bad, {}
    tell(T.entries(z, o) == T.entries(b1, o) and T.wheel(z, o) == T.wheel(b1, o) and T.worn(z, o) == T.worn(b1, o), tag + ': the character nobody touched keeps list and rows, text for text')
    by_name, _ = A.prepare(b1, dict(ask, keepOn={WHO[nth]: True}))
    tell(row_of(z, nth)['on'] and by_name == z or isinstance(by_name, bytes) and T.entries(by_name, nth) == T.entries(z, nth) and T.wheel(by_name, nth) == T.wheel(z, nth), tag + ': the one it changes is safe, as when asked for by name')
    plain, _ = A.prepare(b1, ask)
    tell(row_of(plain, nth)['pieces'] == row_of(z, nth)['pieces'], tag + ': as many pieces as without the lock', (row_of(plain, nth), row_of(z, nth)))
    no, _ = A.prepare(b1, dict(ask, keepOn={'changed': {w: False for w in WHO}}))
    tell(isinstance(no, bytes) and T.wheel(no, nth) == T.wheel(plain, nth) and T.wheel(no, o) == T.wheel(b1, o), tag + ': switched off, no row changes')
    # money with it: whoever the Prepare does not change stays as he is; and the same again gives the same places
    cash = next(x for x in money.scan(z, A.app.money_policy())['items'] if 'src' not in x and x.get('kind') in ('stash', 'cash') and x['value'] < x['max'])
    more = [dict({k: cash[k] for k in ('inv', 'idx', 'value')}, newValue=cash['value'] + 1)]
    m, _ = A.prepare(b1, {'changes': [dict({k: c[k] for k in ('inv', 'idx', 'value')}, newValue=c['value'] + 1) for c in [next(x for x in money.scan(b1, A.app.money_policy())['items']
                          if 'src' not in x and x.get('kind') in ('stash', 'cash') and x['value'] < x['max'])]], 'keepOn': page})
    tell(isinstance(m, bytes) and C._section(m) == C._section(b1) and parts(m)[wheel_at(m)] == parts(b1)[wheel_at(b1)], tag + ': money alone, sent with it: no look and no row changes', getattr(m, 'args', ''))
    two, _ = A.prepare(z, {'changes': more, 'keepOn': {WHO[nth]: True}})
    tell(isinstance(two, bytes) and C._section(two) == C._section(z) and parts(two)[wheel_at(two)] == parts(z)[wheel_at(z)], tag + ': the lock once more gives the very same places and rows', getattr(two, 'args', ''))
    free, _ = A.prepare(z, {'changes': more, 'keepOn': {WHO[nth]: False}})
    tell(isinstance(free, bytes) and T.entries(free, nth) == T.entries(z, nth) and row_of(free, nth)['pieces'] == row_of(z, nth)['pieces'] and not row_of(free, nth)['filled'], tag + ': let go: no piece moves, as many pieces, no filled row left', getattr(free, 'args', ''))
    # who stands beside a found hat whose data is gone
    ids, w, rank = [NW._kitid(e) for e in T.entries(z, nth)], T.wheel(plain, nth), T.rank_of(z, nth)
    bad = [(p, q) for p in SO.HATS if w[p] and ids[p] != w[p] and rank.get(ids[p], (7, 0))[0] < 7
           for q in SO.HATS if not w[q] and ids[q] in rank and (rank[ids[q]], ids[q]) > (rank[ids[p]], ids[p])]
    tell(not bad, tag + ': no piece stands beside a found hat without data while one missed less has a better place', bad)
    # taken off in the game: the data stays while there is a place
    st = C._state(C._section(z), nth)
    main, note = [tuple(x) for x in st['kits'][PA.MAIN]], {}
    mine = [i for i in SO.GLASSES if T.entries(z, nth)[i] != NW.BLANK and ids[i] in {k for k, _ in main} and ids[i] not in T.body(z, nth) and SO._guest(i, T.entries(z, nth)[i], T.wheel(z, nth))]
    for i in mine[:2]:
        k = ids[i]
        less = C._file(z, C._write(C._section(z), st['li'], [C._set(st, PA.MAIN, [x for x in st['kits'][PA.MAIN] if x[0] != k])]))
        out, _ = A.prepare(less, {'changes': more, 'keepOn': {WHO[nth]: True}})
        now = [NW._kitid(e) for e in T.entries(out, nth)] if isinstance(out, bytes) else []
        tell(k in now[:NW.CACHE_N] and len(now) == NW.CACHE_N or bool(now) and NW.BLANK not in T.entries(out, nth)[2:22], tag + ': %s, taken off in the game: its data keeps a place' % k, now.index(k) if k in now else 'gone')
        note = {'off': 1}
    # nothing of ours in use, data of three pieces in the glasses' places (left by another tool): a Prepare that touches this character leaves the list as it was
    es, kits = T.entries(b0, nth), [k for s in (T.NECK, T.RINGS, T.TOPS) for k in sorted(slots.get(s, []))[:1] if k not in T.worn(b0, nth)]
    free = [i for i in SO.GLASSES if es[i] == NW.BLANK and not T.wheel(b0, nth)[i]]
    for i, k in zip(free, kits):
        es[i] = NW.record_of(k)
    left = put_list(b0, nth, es)
    if kits and free and not used(left, nth):
        tell(SO.gather(left)[0] != left, tag + ': (they count as pieces somebody put there)')
        out, _ = A.prepare(left, {'changes': more_of(left, A), 'keepOn': {WHO[nth]: True}})
        tell(isinstance(out, bytes) and T.entries(out, nth) == es, tag + ': nothing of ours in use: the list stays as it was, text for text', getattr(out, 'args', ''))
        note = dict(note, left=1)
    read = NW._state
    def blind(t, inv, i):
        if i == nth:
            raise NW.NpcWearError('layout', 'x')
        return read(t, inv, i)
    NW._state = blind
    try:
        tell(all(x['inv'] != nth for x in SO.gather(z)[1]), tag + ': a character whose looks can\'t be read whole: nothing is lifted')
    finally:
        NW._state = read
    # two rows with one hat (a tool): the pieces still get their order
    have = [(p, k) for p, k in T.wheel(z, nth).items() if k and p in SO.HATS and ids[p] == k]
    if have:
        all_, i = [dict(r) for r in rows(z)[0]], next(i for i, r in enumerate(rows(z)[0]) if KO._is(r, nth, '7f201a24'))
        q = next(p for p in SO.HATS if p != have[0][0])
        all_[i + SO.HATS.index(q)][MW.K_ITEM] = MW._s32(int(have[0][1], 16))
        twin, _ = A.prepare(put_rows(z, all_), {'changes': more, 'keepOn': {WHO[nth]: True}})
        tell(isinstance(twin, bytes) and [NW._kitid(e) for e in T.entries(twin, nth)].count(have[0][1]) == 1 and sorted(T.entries(twin, nth)) == sorted(T.entries(z, nth)), tag + ': two rows with one hat: its data stands once, nothing is lost', getattr(twin, 'args', ''))
        note = dict(note, twins=1)
    return tell.n, tell.bad, note


def refuse(job):
    n = job
    tell, A, b0 = T.Tell(), T.App(), save(n)
    tag = 'refuse save%02d' % n
    look = [A.look(b0, 1, 'dook', True)]
    good, _ = A.prepare(b0, {'changes': look})
    all_, _sel = rows(b0)
    short = [r for i, r in enumerate(all_) if not (r[MW.K_CAT] & MW.MASK == 0x7f201a24 and (i == len(all_) - 1 or all_[i + 1][MW.K_CAT] != r[MW.K_CAT]))]       # (9 rows)
    if len(short) == len(all_):
        short = all_ + [{MW.K_INV: MW.INV['jason'], MW.K_CAT: 0x7f201a24, MW.K_ITEM: 0}]
    odd = put_rows(b0, short)
    z, _ = A.prepare(odd, {'changes': look, 'keepOn': {'jason': True}})
    tell(isinstance(z, bytes) and parts(z)[wheel_at(z)] == parts(odd)[wheel_at(odd)], tag + ': a wheel in another form: the look goes on, the wheel stays', getattr(z, 'args', ''))
    tell(isinstance(z, bytes) and T.entries(z, 1)[:12] == T.entries(odd, 1)[:12], tag + ': and nothing goes into the places 2..11 then')
    tell([x['problem'] for x in KO.read(odd)] == ['no_wheel'] * 2, tag + ': it reads as not readable')
    for bad in ({}, {2: True}, {0: 1}, [], None, {0: True, 'jason': True}):
        try:
            KO.apply(good, bad)
            tell(False, tag + ': refused', bad)
        except KO.KeepOnError as e:
            tell(e.code == 'bad_request', tag + ': bad_request', (bad, e.code))
    try:
        KO.apply(odd, {1: True})
        tell(False, tag + ': refused')
    except KO.KeepOnError as e:
        tell(e.code == 'no_wheel', tag + ': no_wheel', e.code)
    for ask in ('yes', {'lucia': 'yes'}, {'niko': True}, [1]):
        z, _ = A.prepare(b0, {'changes': look, 'keepOn': ask})
        tell(isinstance(z, bytes) and parts(z)[wheel_at(z)] == parts(good)[wheel_at(good)], tag + ': an odd request changes no row', (ask, getattr(z, 'args', '')))
    new = T.save(7)                                    # (nobody has used the wheel yet: neither a row nor a choice)
    z, _ = A.prepare(new, {'changes': [A.look(new, 1, 'dook', True)], 'keepOn': {'jason': True}})
    tell(isinstance(z, bytes) and parts(z)[wheel_at(z)] == parts(new)[wheel_at(new)] and [x['problem'] for x in KO.read(z)] == ['no_wheel'] * 2 and A.slot.get('keep') is None,
         tag + ': a wheel in its first minutes: the look goes on, the wheel stays', getattr(z, 'args', ''))
    tell(KO.read(b'not a save') == [] or all(x['problem'] for x in KO.read(b'not a save')), tag + ': no save, no answer')
    return tell.n, tell.bad, {}


PAIRS = [(1, 0, 'vicki'), (2, 1, 'dook'), (3, 0, 'mandy'), (4, 1, 'raul'), (5, 0, 'valentina'), (6, 1, 'bush'), (7, 0, 'nicole'), (8, 1, 'raymond')]
PARTS = {'lock': (lock, lambda: PAIRS + [(5, 1, 'lord_demon'), (6, 0, 'demon_save')]),
         'own': (own, lambda: [(n, nth) for n in range(1, 9) for nth in (0, 1)]),
         'off': (off, lambda: PAIRS[:6]),
         'follow': (follow, lambda: [(1, 0, 'vicki', 'mandy'), (2, 1, 'dook', 'raul'), (5, 0, 'nicole', 'valentina'), (6, 1, 'bush', 'dook')]),
         'alone': (alone, lambda: PAIRS),
         'tools': (tools, lambda: PAIRS),
         'vest': (vest, lambda: [(n, nth) for n in (1, 2, 5, 6, 8) for nth in (0, 1)]),
         'second': (second, lambda: PAIRS + [(5, 1, 'bush'), (3, 1, 'raul')]),
         'refuse': (refuse, lambda: [1, 5])}


def run(x):
    name, job = x
    try:
        return name, PARTS[name][0](job)
    except Exception:  # noqa: BLE001 (a case that breaks is one FAIL; the others run)
        import traceback
        return name, (1, ['%s %r broke: %s' % (name, job, traceback.format_exc()[-900:])], {})


def main():
    want = [x for x in sys.argv[1:] if x in PARTS] or list(PARTS)
    jobs = [(name, j) for name in want for j in PARTS[name][1]()]
    n, bad, notes = 0, [], {}
    with ProcessPoolExecutor(min(8, os.cpu_count() or 1)) as ex:
        for name, (m, b, note) in ex.map(run, jobs):
            n += m
            bad += b
            for k, v in note.items():
                notes[k] = notes.get(k, 0) + v
    if 'vest' in want:
        n += 1
        if not notes.get('vests') or not notes.get('version6'):
            bad.append('vest: (no save of them has a modded vest beside the shops\' own, or wears the base outfit)')
    if 'second' in want:
        for k, what in (('off', 'a piece taken off in the game'), ('left', "data of pieces worn nowhere in the glasses' places"), ('twins', 'two rows with one hat')):
            n += 1
            if not notes.get(k):
                bad.append('second: (no save of them shows: %s)' % what)
    if notes.get('pieces'):
        print('  12 hats and 12 glasses found: %d of %d pieces go without the lock, 0 with it' % (notes['lost'], notes['pieces']))
    for x in bad:
        print('    FAIL', x)
    print('test_keep_on: %d/%d passed   (%d jobs, %.0f s)' % (n - len(bad), n, len(jobs), time.time() - T0))
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
