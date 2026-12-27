# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
"""2.2.0: every fault our tester found on 2026-12-22 as a check of its own. Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor),
Discord https://discord.gg/vmpcVMerAN, GPL-3.0.

The tester worked like a user: one Prepare after the other on one save, swaps, clothes, hair and tattoos of others, the way back. Each
case below is one of those chains, through the app's own Prepare on a temp folder (test_stay_on.App: no PS5, no network, nothing of the
user's), on the saves of testdata/learn. After every step the file ends with 2 to 17 zero bytes, as the game's own saves do.
  body      N1   a monster with a body of its own, with its clothes: nothing the player wore stays on
  together  N2   a piece picked in the same Prepare as a swap is on, and what never goes with it (the one-piece worn before) is off
  never     N5   two pieces the game never wears together (a one-piece and trousers) are refused with their name; O10, O11: the older ways
                 (NPC clothes, single pieces, a whole outfit) take off what does not go with the new piece
  words     N6   what may come off is called by its name: tattoos, not skin details
  same      N7, O6   the same edit sent once more is "nothing to change"
  twice     N9   drawing records that are there twice never take the places the game keeps
  again     O2   "Put it on again" is not asked because of the player's own clothes, nor of hair, a beard, brows or tattoos put on over the
                 look since; it still is when a piece of the look itself is gone
  part      O3   hair or tattoos of another character over a look: the look keeps its own drawing records
  own       O4, O5, O9   the way back: the own hair colour and beard rows, also after a hairstyle of the barber's over the look, and the
                 own hands and feet
  other     O1, O7   saves of other tools: a hairstyle in every outfit record does not stop a swap and goes out on the way back; the own
                 clothes come back after two swaps, worn and marked
  marks     O12  after a second swap on a save with a mixed look every piece worn is marked as worn in the wardrobe
  robe      N12  clothes only a ready outfit has (a bathrobe, a mascot's head and tail) are in the list of what is worn, and come off
Run: python -B engine/test_swap_faults.py [case ...]       (about a minute, 8 processes)
     SWAP_FAULTS_ENGINE=<another engine folder> runs the same cases on that engine (2.2.0 before the fixes fails every case)."""
import json
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
ENGINE = os.environ.get('SWAP_FAULTS_ENGINE') or str(HERE)
sys.path.insert(0, ENGINE)
sys.stdout.reconfigure(errors='replace')
import characters as C            # noqa: E402
import money                      # noqa: E402
import npcwear as NW              # noqa: E402
import play_as as PA              # noqa: E402
import stay_on as SO              # noqa: E402
import test_stay_on as TS         # noqa: E402
import wear_now as W              # noqa: E402
import worn_marks as WM           # noqa: E402
from sgx import guns              # noqa: E402
from sgx164 import barber as BB, charlooks as CL   # noqa: E402

T0 = time.time()
BASE, WHO = '44e21c90', NW.WHO
if ENGINE != str(HERE):
    TS.ROOTS.append(HERE / 'testdata')
TOP, SHIRT, HOODIE, JACKET, LEGS, FULL, NECK, RINGS, HAT, SHOES = ('025dd593', 'f3c4b861', '106d71ba', '022bd537', '7b3af719', '1023711e', 'a94cdcc3', '259c49af',
                                                                   'a037e99f', '85fc2386')
WATCH, BRACELET, GLASSES = '01add2ee', '0c065c44', '671df70d'


class Way:
    """One save, one Prepare after the other, as a user does it."""
    def __init__(self, tell, b, nth, tag):
        self.tell, self.b, self.nth, self.tag, self.A, self.no = tell, b, nth, tag, TS.App(), None

    def go(self, what, want=True, **body):
        """want True: it has to be made; False: it has to be refused; None: either. -> made or not (self.no: (code, detail, the rest))"""
        body.setdefault('changes', [])
        z, hist = self.A.prepare(self.b, body)
        ok = isinstance(z, bytes)
        self.no = None if ok else (getattr(z, 'code', '') or (z.args[0] if z.args else ''), str(getattr(z, 'detail', '') or (z.args[1:] or ''))[:300], vars(z))
        if want is not None:
            self.tell(ok == want, '%s: %s: %s' % (self.tag, what, 'goes through' if want else 'is refused'), self.no)
        if ok:
            zeros = len(z) - len(z.rstrip(b'\0'))
            self.tell(2 <= zeros <= 17, '%s: %s: the file ends as the game ends it (O8, N10)' % (self.tag, what), '%d zero bytes' % zeros)
            self.b, self.hist = z, hist
        return ok

    def look(self, look, clothes=False, what='', want=True, **body):
        return self.go(what or 'swap to %s' % look, want, changes=[self.A.look(self.b, self.nth, look, clothes)], **body)

    def wear(self, on=(), off=(), what='wear now', want=True, **more):
        return self.go(what, want, wearNow=[{'inv': self.nth, 'on': [[k, st] for k, st in on], 'off': list(off), **more}])

    @property
    def row(self):
        return next(x for x in C.read(self.b) if x['inv'] == self.nth)

    @property
    def state(self):
        return C._state(C._section(self.b), self.nth)

    @property
    def clothes(self):
        """{piece: its wardrobe place} of what is worn"""
        return {k: s for k, _, s in W.read(self.b)[self.nth]['on'] if s}

    @property
    def drawn(self):
        return [NW._kitid(x) for x in TS.entries(self.b, self.nth)]

    @property
    def bag(self):
        return C._text_of(self.b, C.INV)

    def marks(self):
        """{piece worn: marked in the wardrobe} for the pieces the wardrobe holds"""
        rows, on = WM.rows(self.bag, WHO[self.nth])[1], TS.worn(self.b, self.nth)
        out = {}
        for i, _, f in rows:
            k = '%08x' % i
            if k in on:
                out[k] = out.get(k, False) or f
        return out


# two shop pieces a place that go on in any save, in the way they are worn
SHOP = {(0, TOP): ('002530c0', '004a0f51'), (0, SHIRT): ('12289416', '1d93b99c'), (0, HOODIE): ('05aaf38d', '011ebbef:47dd78c2'), (0, LEGS): ('00897030', '008eb657'),
        (0, FULL): ('5eb877b8', '60740e83'), (0, NECK): ('058d22f6', '0767b679'), (0, HAT): ('00da247c', '01e19206'),
        (1, TOP): ('0051bc8c', '00233eb5:cf0f312f'), (1, SHIRT): ('043f3284', '01054c8c:d0e9dcbf'), (1, HOODIE): ('00cf3d69', '01400238'), (1, LEGS): ('00ab5523', '0100faef'),
        (1, FULL): ('6452d4d5', 'fe635241'), (1, NECK): ('1f1e3ca3', '3874b7f7'), (1, HAT): ('03800c02', '04317fa0')}


def shop(nth, slot, n=0):
    k = SHOP[nth, slot][n]
    return (k[:8], k[9:] or BASE)


def npcs(nth, *slots):
    """The NPC pieces with drawing data of those places."""
    return [(k, p.get('state') or BASE) for k, p in sorted(NW.PIECES.items()) if p.get('body') == WHO[nth] and p['slot'] in slots]


def groom(b, nth):
    """{kind: [the barber's rows of the inventory: hairstyle, hair colour, beard ...]}"""
    st = BB._state(guns._inventories(C._text_of(b, C.INV))[1], WHO[nth])
    return {str(kind): sorted('%08x' % (r['item'] & 0xffffffff) for r in BB._rows(st, slot)) for kind, slot in BB.SLOT.items()}


# ---------------------------------------------------------------- N1
def body(tell, _):
    for n, nth, look in ((5, 1, 'alien'), (6, 1, 'demon_boss'), (2, 1, 'demon_exploder'), (4, 0, 'demon_save')):
        w = Way(tell, TS.save(n), nth, 'N1 save%02d %s' % (n, look))
        w.wear([shop(nth, LEGS), shop(nth, NECK)], what='trousers and a necklace first')
        had = set(w.clothes)
        w.look(look, clothes=True)
        tell(had and not had & set(w.clothes) and w.row['now'] == look, w.tag + ': nothing the player wore is on over its body', (sorted(had), w.clothes))


# ---------------------------------------------------------------- N2
def together(tell, _):
    for n, nth, look, first, piece in ((5, 0, 'andrea', FULL, LEGS), (3, 0, 'rosella_gallo', FULL, TOP), (6, 1, 'dook', FULL, TOP), (2, 1, 'savon', FULL, LEGS)):
        for old_way in (False, True):
            w = Way(tell, TS.save(n), nth, 'N2 save%02d %s%s' % (n, look, ' (single pieces)' if old_way else ''))
            one, (k, st) = shop(nth, first), shop(nth, piece)
            w.wear([one], what='a one-piece')
            more = {'npcDress': [{'inv': nth, 'add': [[k, st]]}]} if old_way else {'wearNow': [{'inv': nth, 'on': [[k, st]], 'off': []}]}
            w.look(look, what='%s and the piece %s at once' % (look, k), **more)
            tell(w.clothes.get(k) == piece and one[0] not in w.clothes and w.row['now'] == look, w.tag + ': the piece picked with it is on, the one-piece off', w.clothes)
            tell(len([x for x, slot in w.clothes.items() if slot == piece]) == 1, w.tag + ': and alone at its place', w.clothes)


# ---------------------------------------------------------------- N5, O10, O11
def never(tell, _):
    w = Way(tell, TS.save(5), 0, 'N5 save05')
    one, legs = shop(0, FULL), shop(0, LEGS)
    if w.wear([one, legs], what='a one-piece and trousers at once', want=False) is False:
        tell(w.no[0] == 'wearnow_refused' and w.no[2].get('why') in ('never_together', 'slot_twice') and w.no[2].get('piece') in (one[0], legs[0]) and w.no[2].get('who') == 'lucia',
             'N5 the refusal names the character, the piece and why', w.no)       # (2026-12-24: a one-piece of the list stands at the trousers' own place: 'slot_twice')
    w.wear([shop(0, TOP), legs], what='a top and trousers at once')
    for nth, a, b in ((0, HOODIE, SHIRT), (1, HOODIE, SHIRT)):
        npc = next((k for k, _ in npcs(nth, b)), None)
        w = Way(tell, TS.save(4), nth, 'O10 save04 %s' % WHO[nth])
        w.wear([shop(nth, a)], what='a hoodie')
        if npc:                                                                                        # the older way "NPC clothes"
            w.go('a shirt of an NPC through NPC clothes', npcWear=[{'inv': nth, 'kit': npc, 'state': NW.PIECES[npc].get('state') or BASE}])
            tell(npc in w.clothes and not [k for k, s in w.clothes.items() if s == a], w.tag + ': the shirt is on, the hoodie off', w.clothes)
        w.look(('andrea', 'dook')[nth])                                                                    # (single pieces go over a look)
        w.wear([shop(nth, a, 1)], what='another hoodie')
        k, st = shop(nth, b)
        w.go('a shirt through single pieces', npcDress=[{'inv': nth, 'add': [[k, st]]}])                  # the older way "Wear now", one piece
        tell(k in w.clothes and not [x for x, s in w.clothes.items() if s == a], w.tag + ': the shirt is on, the hoodie off (single pieces)', w.clothes)
    w = Way(tell, TS.save(5), 0, 'O11 save05')
    w.look('andrea')
    w.wear([('e71417a8', BASE)], what="an NPC's top")
    w.go('a whole outfit through Wear now', npcDress=[{'inv': 0, 'kits': [[k, BASE] for k in ('83e2d60a', '797659da', '31605944', 'a1beb279')]}])
    tell('e71417a8' not in w.clothes and sum(s == TOP for s in w.clothes.values()) == 1, "O11 the outfit's own top is on, the NPC's is off", w.clothes)


# ---------------------------------------------------------------- N6
def words(tell, _):
    w = Way(tell, TS.save(5), 1, 'N6 save05')
    w.look('jeremy')
    w.wear([p[0] for p in (npcs(1, s) for s in (TOP, LEGS, NECK, HAT, SHOES, RINGS, WATCH, BRACELET, GLASSES)) if p], what='nine pieces of NPCs')     # (2026-12-27:
    w.go("tattoos of another NPC", parts={'jason': {'on': [{'id': 'j-tattoos-7cd3d0078c'}]}})              # 20 places now: more has to be on before a tattoo waits)
    import look_parts as LP
    ink = set(LP.entry('jason', 'j-tattoos-7cd3d0078c')['kits'])
    late = [x for y in SO.late(w.b) if y['inv'] == 1 for x in y['late'] if x['kit'] in ink]
    tell(ink and late and all(x['role'] == 'tattoo' for x in late), 'N6 what may come off is called tattoos', late[:4])


# ---------------------------------------------------------------- N7, O6
def same(tell, _):
    for n, nth, look in ((3, 0, 'nicole'), (3, 0, 'andrea'), (5, 1, 'dook'), (5, 1, 'savon'), (1, 0, 'vicki')):
        w = Way(tell, TS.save(n), nth, 'N7 save%02d %s' % (n, look))
        piece = shop(nth, HAT)
        if not w.look(look, what='the swap with a hat', wearNow=[{'inv': nth, 'on': [list(piece)], 'off': []}]):
            continue
        tell(w.row['now'] == look and not w.row['again'], w.tag + ': it reads as that look, nothing to put on again (O2)', (w.row['now'], w.row['again']))
        made = w.look(look, what='the very same once more', want=None, wearNow=[{'inv': nth, 'on': [list(piece)], 'off': []}])
        tell(not made and w.no[0] == 'no_change', w.tag + ': the same edit once more is nothing to change', w.no or 'made')
    for n in (5, 6):                                                                                        # O6: NPC pieces over a look, twice
        w = Way(tell, TS.save(n), 1, 'O6 save%02d' % n)
        body_ = {'npcWear': [{'inv': 1, 'kit': k, 'state': st} for k, st in npcs(1, LEGS)[:1]]}
        w.look('dook')
        w.go('an NPC piece over the look', **body_)
        made = w.go('the same NPC piece once more', want=None, **body_)
        tell(not made and w.no[0] == 'no_change', w.tag + ': the same NPC piece once more is nothing to change', w.no or 'made')


# ---------------------------------------------------------------- N9
def twice(tell, _):
    """A drawing list with the same records twice, as one old save has them: the second ones wait past the places the game keeps."""
    for n, nth, look in ((3, 0, 'petra_navarro'), (5, 1, 'dook')):
        w = Way(tell, TS.save(n), nth, 'N9 save%02d %s' % (n, look))
        w.look(look)
        t = C._section(w.b)
        s, ents = C._state(t, nth), [bytes(x) for x in CL.worn_state(t, WHO[nth])['cache'][1]]
        real = [e for e in ents[12:22] if NW._kitid(e) and set(NW._kitid(e)) != {'0'}]
        more = ents[:22] + ents[22:23] + real[:6] + ents[23:]                                      # the doubles first in the extra places
        b = C._file(w.b, C._write(t, s['li'], [([PA.K_HEAD], b'[' + b','.join(more) + b']')]))
        z = SO.order(b, (nth,))[0]
        got = [NW._kitid(x) for x in TS.entries(z, nth)]
        first = {}
        for i, k in enumerate(got):
            if k and set(k) != {'0'}:
                first.setdefault(k, i)
        waits = [k for k, i in first.items() if i > 22]
        dup = [k for i, k in enumerate(got[:22]) if k and set(k) != {'0'} and first[k] != i]
        tell(not (waits and dup), w.tag + ': no record that is there twice takes a kept place while another piece waits', (dup, waits))
        lost = TS.worn(b, nth) - TS.worn(TS.game_saves(z, nth), nth)
        tell(lost <= set(waits), w.tag + ': after a save in the game only what has no place is gone', sorted(lost))


# ---------------------------------------------------------------- O2
def ask(b, nth):
    return next(x for x in C.read(b) if x['inv'] == nth)['again']


def again(tell, _):
    for n, nth, look in ((1, 1, 's_m_x_aa_coastguard_00'), (5, 1, 'karim'), (6, 0, 'nicole')):
        w = Way(tell, TS.save(n), nth, 'O2a save%02d %s' % (n, look))
        w.wear(npcs(nth, LEGS)[:1], what='trousers of an NPC')
        w.look(look)
        tell(w.row['now'] == look and not w.row['again'], w.tag + ': no question after a swap over them', (w.row['now'], w.row['again']))
    for n, nth, look in ((3, 0, 'nicole'), (3, 0, 'vicki'), (3, 0, 'mandy'), (5, 1, 'savon')):
        w = Way(tell, TS.save(n), nth, 'O2b save%02d %s' % (n, look))
        w.look(look, clothes=True)
        w.wear([shop(nth, HAT)], what='a hat')
        tell(w.row['now'] == look and not w.row['again'], w.tag + ': no question because of a hat', (w.row['now'], w.row['again']))
    w = Way(tell, TS.save(3), 0, 'O2c save03 farm_monster')
    w.look('farm_monster')
    top = npcs(0, TOP)[2]
    w.wear([top], what="an NPC's top on")
    w.wear(off=[top[0]], what='and off')
    tell(w.row['now'] == 'farm_monster' and not w.row['again'], w.tag + ': no question after an NPC top went on and off', (w.row['now'], w.row['again']))
    for n, nth, look, what, more in (                                                       # O2 d: what the player put on over the look since
            (3, 1, 'dook', "a hairstyle of the barber's", {'barber': {'jason': {'style': 'c3b55dbd'}}}),
            (5, 1, 'karim', 'hair of another character', {'parts': {'jason': {'on': [{'id': 'j-hair-d31d5851', 'colour': 'its'}]}}}),
            (5, 1, 'savon', 'tattoos of another character', {'parts': {'jason': {'on': [{'id': 'j-tattoos-7cd3d0078c'}]}}}),
            (6, 0, 'vicki', 'hair of another character', {'parts': {'lucia': {'on': [{'id': 'l-hair-b2daa974', 'colour': 'its'}]}}}),
            (5, 0, 'andrea', "a hairstyle of the barber's", {'barber': {'lucia': {'style': '%s' % next(iter(BB.OFFER['lucia']['style']))['id']}}}),
            (2, 0, 'joh_hostess', "a hairstyle of the barber's", {'barber': {'lucia': {'style': '%s' % next(iter(BB.OFFER['lucia']['style']))['id']}}})):
        w = Way(tell, TS.save(n), nth, 'O2d save%02d %s' % (n, look))
        w.look(look)
        if not w.go(what, **more):
            continue
        tell(w.row['now'] == look and not w.row['again'], w.tag + ': no question after ' + what, (w.row['now'], w.row['again']))
        t = C._section(w.b)                                                                             # ... and the test still sees a fault:
        s = C._state(t, nth)                                                                            # a piece of the face gone from one record
        head = next(k for k, _ in s['kits'][C.PA.BASE] if C._role(WHO[nth], k) == 'head')
        rec = next(r for r in s['recs'] if r != C.PA.BASE and head in {k for k, _ in s['kits'][r]})
        b = C._file(w.b, C._write(t, s['li'], [C._set(s, rec, [x for x in s['kits'][rec] if x[0] != head])]))
        row = next(x for x in C.read(b) if x['inv'] == nth)
        tell(row['again'], w.tag + ': a head missing in one record is still asked about', (row['now'], row['again']))
    # O2 e (the tester's second round, S1; 18 of 80 stories): a look, five clothes, a save in the game, then something of another person.
    # The game has no place for the last small pieces of the look: the page does not ask to put it on again, which took the new hair off
    extra = {(3, 1): ('beard', 'j-beard-1071ee71'), (5, 1): ('beard', 'j-beard-1071ee71'), (6, 0): ('hair', 'l-hair-a726e171'), (2, 0): ('hair', 'l-hair-b2daa974'),
             (3, 0): ('hair', 'l-hair-a726e171')}
    some, frees = [], []
    for n, nth, look in ((3, 1, 'mattia'), (5, 1, 'enrique_romero'), (6, 0, 'ali'), (2, 0, 'monalisa'), (3, 0, 'vicki')):
        w = Way(tell, TS.save(n), nth, 'O2e save%02d %s' % (n, look))
        w.look(look)
        w.b = TS.game_saves(w.b, nth)
        five = [p[0] for p in (npcs(nth, s) for s in (TOP, LEGS, NECK, JACKET, HAT, SHOES, RINGS, WATCH, BRACELET, GLASSES)) if p]       # (2026-12-27: 20 places now: ten)
        if not w.wear(five, what='ten pieces of NPCs'):
            continue
        fit = TS.worn(w.b, nth)
        tell(not w.row['again'], w.tag + ': no question after the clothes', (w.row['now'], w.row['again']))
        w.b = TS.game_saves(w.b, nth)
        tell(w.row['now'] == look and not w.row['again'], w.tag + ': no question after a save in the game', (w.row['now'], w.row['again']))
        before, lost = w.b, fit - TS.worn(w.b, nth)                                                     # (the look and the clothes, nothing of another person yet)
        kind, part = extra[n, nth]
        if w.go('%s of another person' % kind, parts={WHO[nth]: {'on': [{'id': part, **({'colour': 'its'} if kind == 'hair' else {})}]}}):
            w.b = TS.game_saves(w.b, nth)
            tell(w.row['now'] == look and not w.row['again'], w.tag + ': no question after %s of another person and a save in the game' % kind, (w.row['now'], w.row['again']))
            tell(part[-8:] in TS.worn(w.b, nth), w.tag + ': it is still on', part)
        t = C._section(w.b)                                                                             # ... and a fault is still seen:
        s = C._state(t, nth)
        main = s['kits'][C.PA.MAIN]
        head = next(k for k, _ in main if C._role(WHO[nth], k) == 'head')                               # the face not worn
        tell(ask(C._file(w.b, C._write(t, s['li'], [C._set(s, C.PA.MAIN, [x for x in main if x[0] != head])])), nth), w.tag + ': the face missing in the outfit worn is asked about')
        its = {x for x, *_ in C._preset(nth, look)['face']}
        rec, skin = next(((r, k) for r in s['recs'] if r not in (C.PA.BASE, C.PA.MAIN) and r in s['faces'] for k, _ in s['kits'][r]
                          if k in its and C._role(WHO[nth], k) not in SO.FACE), (None, None))
        some.append(rec)
        if rec:                                                                                         # a small piece gone from a record of the look
            tell(ask(C._file(w.b, C._write(t, s['li'], [C._set(s, rec, [x for x in s['kits'][rec] if x[0] != skin])])), nth),
                 w.tag + ': a small piece missing in a record of the look is asked about', skin)
        def one_free(b):                                                                                # and with one of the ten places free
            t = C._section(b)
            s = C._state(t, nth)
            ents, on = [bytes(x) for x in CL.worn_state(t, WHO[nth])['cache'][1]], {k for k, _ in s['kits'][C.PA.MAIN]}
            gone = {k for r in s['faces'] for k, _ in s['kits'].get(r) or ()} - on
            if not gone or not lost or not SO.small(b, nth):                                            # (lost: the game really had no place for something)
                return None, gone, on
            at = next(i for i in SO.ZONE if ents[i] != SO.BLANK and C._role(WHO[nth], NW._kitid(ents[i])) in (None, 'tattoo', 'decal', 'bodydecal'))
            return C._file(b, C._write(t, s['li'], [([C.PA.K_HEAD], b'[' + b','.join(ents[:at] + [SO.BLANK] + ents[at + 1:]) + b']')])), gone, on
        s0, gone, _ = one_free(before)
        if s0:
            frees.append(look)
            tell(ask(s0, nth), w.tag + ': with a place free the small pieces are asked about: now they stay', sorted(gone)[:4])
        # 2026-12-24: the body's skin stands among the ten now, its feet stay on. So with the hair of another person over the look only small pieces are missing,
        # and those are no fault then (_differs: putting the look on again would throw that hair away); the feet missing (as before) are one
        s0, gone, on = one_free(w.b)
        feet = {k for r in s['faces'] for k, _ in s['kits'].get(r) or () if C._role(WHO[nth], k) == 'feet'}
        if s0:
            tell(ask(s0, nth) == bool(feet - on), w.tag + ': the same with %s of another person over the look: asked about only where the feet are missing' % kind, (sorted(feet - on), sorted(gone)[:4]))
    tell(sum(map(bool, some)) >= 3, 'O2e: (three of the looks have small pieces of their own)', some)
    tell(len(frees) >= 3, 'O2e: (a place could be freed for three of the looks)', frees)


# ---------------------------------------------------------------- O3
def part(tell, _):
    for n, look, what in ((5, 'ped_08de1fab', 'j-hair-68132566'), (5, 'nolan_crockett', 'j-tattoos-fba3518de0'), (1, 'ped_08de1fab', 'j-tattoos-fba3518de0')):
        w = Way(tell, TS.save(n), 1, 'O3 save%02d %s + %s' % (n, look, what))
        w.look(look)
        own = {k for k in w.drawn if k and set(k) != {'0'}} & {k for k in TS.worn(w.b, 1) | {k for k, _ in w.state['kits'][C.PA.BASE]}}
        if w.go('the part', parts={'jason': {'on': [{'id': what, 'colour': 'its'} if '-hair-' in what else {'id': what}]}}):
            import look_parts as LP
            kinds = {'hair'} if '-hair-' in what else {'tattoo'}
            gone = {k for k in own - set(w.drawn) if k not in LP.entry('jason', what)['kits']}
            left = {k for k in gone if k in {x for x, _ in w.state['kits'][C.PA.BASE]}}                    # still part of the look, no longer drawn
            tell(w.row['now'] == look and not left, w.tag + ': the look keeps its drawing records', (w.row['now'], sorted(left), kinds))


# ---------------------------------------------------------------- O4, O5, O9
def own(tell, _):
    for n, nth, looks in ((5, 0, ('ines_denis', 'demon_save')), (1, 0, ('vicki', 'demon_save')), (5, 1, ('raul', 'cal')), (3, 1, ('ped_d5cd49bd', 'mangrove_hunter')), (6, 1, ('jeremy', 'demon_boss'))):
        w = Way(tell, TS.save(n), nth, 'O4 save%02d %s' % (n, WHO[nth]))
        had = groom(w.b, nth)
        w.look(looks[0])
        w.wear([shop(nth, NECK)], what='a necklace between the swaps')
        for x in looks[1:]:
            w.look(x, clothes=True)
        w.look('own')
        tell(any(had.values()) and groom(w.b, nth) == had and w.row['now'] == 'own', w.tag + ': the hair, hair colour and beard rows are as they were (O4, O5)', (had, groom(w.b, nth)))
    for n, look, style in ((1, 'lc_racer_06', 'c3b55dbd'), (1, 'ped_a53fd03e', '1db87671')):             # a look with a beard, a new hairstyle over it
        w = Way(tell, TS.save(n), 1, 'O4b save%02d %s' % (n, look))
        had = groom(w.b, 1)
        w.look(look)
        w.go("a hairstyle of the barber's over the look", barber={'jason': {'style': style}})
        w.look('own')
        got = groom(w.b, 1)
        tell(any(had.values()) and got['beard'] == had['beard'] and got['beardColour'] == had['beardColour'] and w.row['now'] == 'own',
             w.tag + ": Jason's own beard is back, not the look's", (had, got))
    q = C._preset(1, 'ped_a701323b')
    w = Way(tell, TS.save(5), 1, 'O9 save05')
    npc = {'face': [list(x) for x in q['face']], 'hair': [list(x) for x in q['hair']], 'body': [], 'outfit': [], 'name': 'x'}
    ch = dict(w.A.look(w.b, 1, 'npc'), npc=npc)
    w.go('a character built from ids without hands and feet', changes=[ch])
    s = w.state
    hands = {k if isinstance(k, str) else k[0] for k in CL.OWN_LOOK['jason']['body']}
    tell(len(hands) == 2 and all(hands <= {k for k, _ in s['kits'][r]} for r in s['faces']), 'O9 Jason keeps his own hands and feet', (sorted(hands), len(s['faces'])))


# ---------------------------------------------------------------- O1, O7
def other(tell, _):
    for n, nth, looks in ((5, 0, ('nicole', 'andrea', 'jess')), (6, 1, ('karim', 'dook', 'dunk'))):
        first = Way(tell, TS.save(n), nth, 'O1 save%02d %s' % (n, WHO[nth]))
        first.look(looks[0], clothes=True)
        t = C._section(first.b)                                                                     # as the other tool leaves a save: the look's
        s = C._state(t, nth)                                                                              # hair in every record of the story too
        hair = [x for x in s['kits'][C.PA.BASE] if BB._kind(WHO[nth], int(x[0], 16)) in ('style', 'colour', 'beard', 'beardColour')]
        rest = [k for k in s['recs'] if k not in CL.OUTFIT_SLOTS and k not in C.FIVE and k not in s['faces'] and s['kits'][k]]
        tell(hair and rest, first.tag + ': the made-up save has hair to spread', (hair, len(rest)))
        b = C._file(first.b, C._write(t, s['li'], [C._set(s, k, s['kits'][k] + hair) for k in rest]))
        for x in looks[1:]:
            for clothes in (False, True):
                w = Way(tell, b, nth, first.tag + ' as another tool leaves it, %s%s' % (x, ' with clothes' if clothes else ''))
                w.look(x, clothes=clothes)
                tell(w.row['now'] == x and not w.row['again'], w.tag + ': the look is on, with nothing to repair', (w.row['now'], w.row['again']))
                w.look('own')
                z = w.state
                left = {k for r in rest for k, _ in z['kits'][r] if BB._kind(WHO[nth], int(k, 16)) == 'style'}
                face = {k for r in z['faces'] for k, _ in z['kits'][r] if BB._kind(WHO[nth], int(k, 16)) == 'style'}
                tell(not left and len(face) <= 1, w.tag + ': on the way back no outfit of the story holds a hairstyle, the face records one', (left, face))
    for n, nth in ((5, 0), (6, 0), (5, 1)):                                                                                          # O7
        a, b_ = ('nicole', 'jess') if nth == 0 else ('karim', 'dook')
        made = Way(tell, TS.save(n), nth, 'O7 save%02d %s made elsewhere' % (n, WHO[nth]))
        made.wear([shop(nth, TOP), shop(nth, LEGS)], what='own clothes')
        made.look(a)
        mine = {k: s for k, s in made.clothes.items() if s in (TOP, LEGS)}
        w = Way(tell, made.b, nth, 'O7 save%02d %s' % (n, WHO[nth]))                                        # a new folder: no copy of the own look
        w.look(a, clothes=True, want=None)
        w.look(b_)
        w.look('own')
        tell({k: s for k, s in w.clothes.items() if s in (TOP, LEGS)} == mine and all(w.marks().get(k, True) for k in mine),
             w.tag + ': the own clothes are back after two swaps, worn and marked', (mine, w.clothes, w.marks()))


# ---------------------------------------------------------------- O12
def marks(tell, _):
    for n, nth, part_, looks, own_ in ((2, 0, 'l-hair-d67dccd1', ('ped_26f83f69', 'ped_50753f9d'), ('058d22f6', 'f800af82')), (6, 0, 'l-hair-d67dccd1', ('andrea', 'jess'), ('26f77cef', 'c62b1d1b')),
                                       (2, 1, 'j-hair-68132566', ('dook', 'savon'), ('3874b7f7', '252e869b')), (5, 1, 'j-hair-68132566', ('ped_08de1fab', 'dunk'), ('14d06dca', '507530ed'))):
        made = Way(tell, TS.save(n), nth, 'O12 save%02d %s made elsewhere' % (n, WHO[nth]))
        if not made.go('hair of somebody else', parts={WHO[nth]: {'on': [{'id': part_, 'colour': 'its'}]}}):
            continue
        tell(made.row['now'] == 'mixed', made.tag + ': it reads as a mixed look', made.row['now'])
        w = Way(tell, made.b, nth, 'O12 save%02d %s' % (n, WHO[nth]))
        w.look(looks[0])
        if not tell(set(own_) <= {'%08x' % i for i, _, _ in WM.rows(w.bag, WHO[nth])[1]}, w.tag + ': the wardrobe owns the two pieces') or not w.wear(
                [(k, BASE) for k in own_], what='own pieces over the look'):
            continue
        w.look(looks[1])
        m = w.marks()
        tell(all(k in w.clothes and m.get(k) for k in own_), w.tag + ': after the next swap they are on and marked as worn', (own_, m))
        w.look('own')
        m = w.marks()
        tell(all(m.get(k, True) for k in own_ if k in w.clothes), w.tag + ': and after the way back', (own_, m))


# ---------------------------------------------------------------- N12
def robe(tell, _):
    """A ready outfit with clothes no shop has: they are in the list of what is worn, with their place; "only these" takes them off, but
    underwear, which comes off by name."""
    under = {'75eb6957', '3edc3c10'}
    for n, nth, i, name, pieces in ((3, 0, 18, 'Bathrobe', ['b577082f']), (4, 1, 44, 'Bathrobe', ['bc1d3923']), (5, 0, 9, 'Underwear', ['b2613700', 'b86d267c']),
                                    (6, 0, 59, 'Black Cat', ['1aaa794b', 'ba879245']), (6, 1, 35, 'Boxers', ['08006a1c'])):
        w = Way(tell, TS.save(n), nth, 'N12 save%02d %s %s' % (n, WHO[nth], name))
        x = next(x for x in money.scan(w.b, w.A.app.money_policy())['items'] if x.get('src') == 'preset' and x['inv'] == nth)
        if not w.go('the outfit ' + name, changes=[{'src': 'preset', 'inv': nth, 'idx': x['idx'], 'value': x['value'], 'newValue': x['value'] + 1, 'pick': [i], 'wear': i}]):
            continue
        on = {k: s for k, _, s in W.read(w.b)[nth]['on']}
        tell(set(pieces) <= set(on), w.tag + ': all of it is in the list of what is worn', on)
        new = [shop(nth, TOP), shop(nth, LEGS)]
        w.wear(new, what='a top and trousers and nothing else', only=True)
        left = {k: s for k, _, s in W.read(w.b)[nth]['on'] if k not in {a for a, _ in new}}
        tell(all(s in under for s in left.values()) and not [k for k in pieces if on.get(k) not in under and k in TS.worn(w.b, nth)],
             w.tag + ': nothing of it stays on but underwear', left)
        if left:
            w.wear(off=list(left), what='the underwear off by name')
            tell(not set(left) & TS.worn(w.b, nth), w.tag + ': and that comes off by name', w.clothes)


CASES = {'body': body, 'together': together, 'never': never, 'words': words, 'same': same, 'twice': twice, 'again': again, 'part': part, 'own': own,
         'other': other, 'marks': marks, 'robe': robe}


def run(name):
    import contextlib
    import io
    tell, said = TS.Tell(), io.StringIO()
    try:
        with contextlib.redirect_stdout(said):
            CASES[name](tell, None)
    except Exception:  # noqa: BLE001 (a case that breaks is one FAIL; the others run)
        import traceback
        tell(False, name + ' broke', traceback.format_exc()[-900:])
    return name, tell.n, tell.bad


def main():
    want = [x for x in sys.argv[1:] if x in CASES] or list(CASES)
    n, bad = 0, []
    with ProcessPoolExecutor(min(8, os.cpu_count() or 1)) as ex:
        for name, m, b in ex.map(run, want):
            n += m
            bad += b
            print('  %-9s %3d checks, %d failed' % (name, m, len(b)))
            for x in b:
                print('    FAIL', x)
    print('test_swap_faults: %d/%d passed   (%d cases, %.0f s)' % (n - len(bad), n, len(want), time.time() - T0))
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
