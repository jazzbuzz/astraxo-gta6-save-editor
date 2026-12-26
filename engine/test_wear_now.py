# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
"""2.2.0 WEAR IT NOW, everything together (wear_now.py) and the Prepare's 'wearNow' (app._wearnow_apply). Astra XO by JazzBuzz, GPL-3.0.

The owner, 2026-12-21: "everything have to stick to the NPC" and "he can press unequip, it will go away". On the 8 real saves of
testdata/learn, read only, in memory; the app's own functions run on a temp folder (no PS5, no network, nothing of the user's):
  wear     drafts of up to 7 pieces (shop pieces and NPC clothes mixed, in any place), some worn pieces taken off, sometimes nothing of
           the old clothes kept; on the own look and over another character's. What is worn afterwards is worked out here once more, from
           the rules in words, and compared piece by piece; the game's own marking rule holds (a wardrobe row is marked worn exactly when
           its piece is in the outfit worn); every other record, section and the other character as they were; once more: same bytes
  off      every piece the page can list as worn comes off alone and nothing else does; put on again, the outfit is the same as before
  base     which clothes count as worn: a saved outfit (it stays as it is), clothes the game gave for the moment, an older "Wear it now"
  app      one Prepare with a look, shop pieces, NPC clothes and a piece taken off; a save in the game; another NPC: all of it stays on;
           new shop pieces are shown in the game's wardrobe; the check before Prepare says yes and names the same; the History has it
  refuse   every refusal by its code, with the character, the piece and its place, the same from the check and from Prepare; nothing written
Run: python -B engine/test_wear_now.py [part ...]        (about a minute, 8 processes)"""
import collections
import json
import os
import random
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.stdout.reconfigure(errors='replace')
import anypiece as AP             # noqa: E402
import characters as C            # noqa: E402
import money                      # noqa: E402
import neon_outfits as NO         # noqa: E402
import npc_dress as ND            # noqa: E402
import npcwear as NW              # noqa: E402
import outfit_builder as OB       # noqa: E402
import play_as as PA              # noqa: E402
import test_stay_on as T          # noqa: E402
import wear_now as W              # noqa: E402
import wear_places_data as WP     # noqa: E402
from sgx import outfiteditor as OE   # noqa: E402

T0 = time.time()
BASE, WHO, WORN = '44e21c90', NW.WHO, NW.WORN
TOP, BRA, BOTTOMS, ONEPIECE, BODYSUIT = '025dd593', '3edc3c10', '7b3af719', '1023711e', '2d09b655'
NEVER = {0: [('106d71ba', '022bd537'), ('f3c4b861', '106d71ba'), (TOP, BRA), (ONEPIECE, TOP), (ONEPIECE, BOTTOMS), (ONEPIECE, BODYSUIT), (BODYSUIT, TOP)],
         1: [('106d71ba', '022bd537'), ('f3c4b861', '106d71ba'), (ONEPIECE, TOP), (ONEPIECE, BOTTOMS)]}
# 2026-12-22 (our tester: the robe, masks and boots of ready outfits stayed on with "only these"): the places of the player's other clothes
MORE = [{v[i:i + 8]: p for p, v in WP.PLACES[w].items() for i in range(0, len(v), 8)} for w in WHO]
Tell = T.Tell
# 2026-12-23 (review REVIEW1, wear-now): 'only' is refused unless what stays on covers the legs and, for Lucia, the chest (the page's covers())
LEGS, CHEST = {BOTTOMS, ONEPIECE, '69705384', BODYSUIT, '75eb6957'}, {TOP, 'f3c4b861', ONEPIECE, BRA, BODYSUIT}


def covered(nth, places):
    places = set(places)
    return bool(places & LEGS) and (nth == 1 or bool(places & CHEST))


class Raw:
    """What a save holds for one character, read here from its JSON."""
    def __init__(self, b, nth):
        _, secs, _, _, _, ia, ii = NW._sections(b)
        self.nth, self.t, self.who = nth, secs[ia], WHO[nth]
        doc = json.loads(secs[ia])
        ents = doc[PA.CODE]['$0x%08x' % NW.SEC_LOOKS][PA.K_ENTS]
        ent = next(e for e in ents if PA._hash(e['$key']) == PA.PEDS[nth])
        self.active, self.pref = ('%08x' % PA._hash(ent[k]['$data']) for k in (PA.K_ACTIVE, PA.K_PREF))
        self.recs = {'%08x' % PA._hash(r['$key']): json.dumps(r) for r in ent[PA.K_RECS]}
        self.cache = json.dumps(ent[PA.K_HEAD])
        self.other = json.dumps([e for e in ents if e is not ent])
        self.others = {e[0]: s for e, s in zip(money._load(b)[0], secs) if s is not secs[ia] and s is not secs[ii]}
        closet = NO._closet(money._invs(secs[ii])[nth], nth)
        self.rows = [x for x in closet['rows'] if x['where'] == 'wardrobe']
        s = NW._state(secs[ia], secs[ii], nth)
        shelf = {x['item']: x['slot'] for x in self.rows}                      # the game's own row, else the shops' list, npcwear's, the other clothes'
        self.places = lambda k: next(('%08x' % v for v in (shelf.get(int(k, 16)), W._shop(nth).get(int(k, 16)), s['slots'].get(int(k, 16))) if v), None) or MORE[nth].get(k)
        self.inv_other = json.dumps(NW._inv_list(json.loads(secs[ii]))[1 - nth])

    def kits(self, key=WORN):
        return NW._record_kits(self.t, self.who, key)


def clothes(who, raw, k):
    """A piece of clothing (never a look's face, hair, body or skin): one of the clothes lists, or of the garments that have no place, or (2026-12-26: the
    nose stud f7eb8cb6 of save03, whose record came that night) a piece on a jewellery or clothes card of the big list."""
    import allparts
    card = allparts.piece(k) or {}
    return ND.N.is_clothes(who, k) or not ND.N.is_piece(who, k) and (bool(raw.places(k)) or AP.garment(k) or card.get('place') in STUDS)


STUDS = {'x:nose-studs', 'x:ear-bars', 'x:ear-bars-left', 'x:brow-piercings', 'x:brow-piercings-left', 'x:lip-piercings'}       # (the places of the piercings, by hand)


def pair_off(nth, a, z):
    return (a, z) in NEVER[nth] or (z, a) in NEVER[nth]


def share(a, z):
    x = {int(a, 16), int(z, 16)}
    return len(x & OE.TIGHTS) == 1 and len(x & OE.UNDIES) == 1


def expect(nth, raw, base, want, place):
    """The outfit as the rules in words make it: {kit: state or None (as it was)}."""
    on, out = dict(want['on']), {}
    for k, st in base:
        if clothes(WHO[nth], raw, k) and k not in on:
            p = raw.places(k)
            if want.get('only') and p not in ('75eb6957', '3edc3c10') or k in want.get('off', ()) or any(p and place[x] and (p == place[x] and not share(k, x) or pair_off(nth, p, place[x])) for x in on):
                continue
        out[k] = st
    out.update(on)
    return out


def drafts(b, nth, rnd, n):
    """n random drafts: {'on', 'off', 'only'} and the place of every piece put on."""
    d = OB.studio(b, nth)
    by = collections.defaultdict(list)
    for t in d['tiles']:
        for v in t['v']:
            if not v.get('why') and t['slot'] and W._shop(nth).get(int(v['id'], 16)) in (None, int(t['slot'], 16)):
                by[t['slot']].append((v['id'], v['state']))
    npc = T.by_slot(nth)
    worn = [x for x in next(x for x in W.read(b) if x['inv'] == nth)['on']]
    for i in range(n):
        slots = rnd.sample(sorted(set(by) | set(npc)), rnd.randint(1, 7))
        on, place = [], {}
        for s in slots:
            if any(pair_off(nth, s, p) for p in place.values()):
                continue
            if npc.get(s) and (rnd.random() < .45 or not by.get(s)):
                on.append([rnd.choice(npc[s]), BASE])
            else:
                on.append(list(rnd.choice(by[s])))
            place[on[-1][0]] = s
        off = [k for k, _, _ in worn if k not in place and rnd.random() < .25]
        yield {'on': on, 'off': off, 'only': i % 4 == 3}, place


def check_after(tell, tag, nth, a, z, base, want, place):
    """z: the save after 'want' (a dict on/off/only) on save a, whose outfit worn was base."""
    r0, r1 = Raw(a, nth), Raw(z, nth)
    got, exp = r1.kits(), expect(nth, r0, base, want, place)
    if any(NW.long_pants(k) for k, _ in want['on']):
        got, exp = [x for x in got if x[0] not in NW.sliders()], {k: v for k, v in exp.items() if k not in NW.sliders()}
        base = [x for x in base if x[0] not in NW.sliders()]
    if not tell({k for k, _ in got} == set(exp) and len(got) == len(exp), tag + ': worn is what the rules say',
                ('more', sorted({k for k, _ in got} - set(exp)), 'missing', sorted(set(exp) - {k for k, _ in got}), want)):
        return
    tell(all(st == exp[k] for k, st in got), tag + ': each piece in its way of wearing', [(k, st, exp[k]) for k, st in got if st != exp[k]])
    face = [x for x in base if not clothes(WHO[nth], r0, x[0])]
    tell([x for x in got if x in face] == face, tag + ": the look's own pieces are all there, in their order")
    tell((r1.active, r1.pref) == (WORN, WORN), tag + ': both pointers on the outfit worn', (r1.active, r1.pref))
    other = {k: (r0.recs[k], v) for k, v in r1.recs.items() if k != WORN and v != r0.recs.get(k)}
    if any(NW.long_pants(k) for k, _ in want['on']):            # npcwear, THE LEGS: long NPC pants on Jason set his 4 leg sliders in his look
        legs = lambda r, k: [x for x in r.kits(k) or [] if x[0] not in NW.sliders()]             # noqa: E731
        other = {k: v for k, v in other.items() if legs(r0, k) != legs(r1, k)}
    tell(set(r0.recs) == set(r1.recs) and not other, tag + ': every other outfit record as it was', sorted(other))
    tell(r1.other == r0.other and r1.inv_other == r0.inv_other, tag + ': the other character as before')
    tell(r1.others == r0.others, tag + ': every other section byte for byte')
    # the game's marking rule
    worn, rows = dict(got), collections.defaultdict(list)
    for x in r1.rows:
        rows['%08x' % x['item']].append(x)
    was = {'%08x' % x['item'] for x in r0.rows if x['worn']}
    unmarked = [k for k in worn if k in rows and sum(x['worn'] for x in rows[k]) != 1]
    tell(not unmarked, tag + ': every worn piece with a wardrobe row has exactly one marked worn', unmarked)
    left = [k for k, xs in rows.items() if k not in worn and any(x['worn'] for x in xs)]
    stale = [k for k in left if k not in was or k in {x for x, _ in base} or '%08x' % rows[k][0]['slot'] in place.values()]
    tell(not stale, tag + ': and nothing that came off is still marked', stale)
    state = [k for k, st in want['on'] if k in rows and not any(x['worn'] and x['state'] == int(st, 16) for x in rows[k])]
    tell(not state, tag + ': the rows of the new pieces hold the way they are worn', state)
    lost = [k for k in rows if len(rows[k]) < sum('%08x' % x['item'] == k for x in r0.rows)] + [x['item'] for x in r0.rows if '%08x' % x['item'] not in rows]
    tell(not lost, tag + ': no piece left the wardrobe', lost[:5])


def both(b, want, nth):
    """wear_now, then npcwear for the NPC clothes, as app._patch_one runs them."""
    out, log, npc = W.apply(b, [dict(want, inv=nth)])
    return NW.apply(out, npc)[0] if npc else out, log, npc, out


# ---- wear
def wear(job):
    n, nth, look, seed = job
    rnd, tell, tag = random.Random(seed), Tell(), 'wear save%02d %s %s' % (n, WHO[nth], look or 'own look')
    b = T.save(n)
    if look:
        b = C.apply(b, [{'inv': nth, 'look': look, 'clothes': seed % 2 == 1}])[0]
    now = next(x for x in W.read(b) if x['inv'] == nth)
    tell(now['problem'] is None and now['look'] == bool(look), tag + ': reads', now)
    raw = Raw(b, nth)
    key = raw.active if raw.active in (WORN, *NW.SAVED, *W.SAFE) or raw.active == raw.pref else raw.pref
    base = raw.kits(key)
    tell({k for k, _, _ in now['on']} == {k for k, _ in base if clothes(WHO[nth], raw, k)} and len(now['on']) + now['rest'] == len(base),
         tag + ': read() lists the clothes worn for good', (now['on'], base))
    pieces = 0
    for i, (want, place) in enumerate(drafts(b, nth, rnd, 5)):
        if not want['on']:
            continue
        t2 = '%s, draft %d' % (tag, i)
        if want['only'] and not covered(nth, [place.get(k) or raw.places(k) for k in expect(nth, raw, base, want, place)]):
            try:
                both(b, want, nth)
                tell(False, t2 + ': only, with legs or chest left bare: refused', want)
            except W.WearError as e:
                tell(e.code == 'nothing_left', t2 + ': only, with legs or chest left bare: refused', (e.code, want))
            continue
        try:
            out, log, npc, mid = both(b, want, nth)
        except (W.WearError, NW.NpcWearError) as e:
            tell(False, t2 + ': goes on', (e.code, e.detail, want))
            continue
        pieces += len(want['on'])
        check_after(tell, t2, nth, b, out, base, want, place)
        tell(Raw(mid, nth).cache == raw.cache, t2 + ': wear_now leaves the drawing list alone')
        again = both(out, want, nth)
        tell(again[0] == out and not again[1], t2 + ': asked again, the same bytes', again[1])
        tell(sorted(p['kit'] for p in npc) == sorted(k for k, _ in want['on'] if k in NW.PIECES), t2 + ': the NPC clothes go to npcwear')
    tell.note = {'pieces': pieces}
    return tell.n, tell.bad, tell.note


def wear_jobs():
    rnd, jobs = random.Random(7), []
    for nth in (0, 1):
        looks = [x['id'] for x in C.looks() if x['inv'] == nth and not x.get('whole')]
        for i in range(8):
            jobs += [(1 + i, nth, None, 10 * nth + i), (1 + i, nth, rnd.choice(looks), 100 + 10 * nth + i)]
    return jobs


# ---- off
def off(job):
    n, nth, look = job
    tell, tag = Tell(), 'off save%02d %s %s' % (n, WHO[nth], look or 'own look')
    b = T.save(n)
    if look:
        b = C.apply(b, [{'inv': nth, 'look': look, 'clothes': True}])[0]
    now = next(x for x in W.read(b) if x['inv'] == nth)
    raw = Raw(b, nth)
    key = raw.active if raw.active in (WORN, *NW.SAVED, *W.SAFE) or raw.active == raw.pref else raw.pref
    base = raw.kits(key)
    done = 0
    for k, st, place in now['on']:
        if len(base) == 1:
            continue
        out = W.apply(b, [{'inv': nth, 'off': [k]}])[0]
        check_after(tell, '%s: %s off' % (tag, k), nth, b, out, base, {'on': [], 'off': [k]}, {})
        done += 1
        if k in NW.PIECES or not place or int(k, 16) not in {x['item'] for x in raw.rows} or any(p and pair_off(nth, p, place) for _, _, p in now['on']):
            continue                            # an NPC's own piece has no row: it is that look's, not one to put back here; and a piece
                                                # worn with one the game never wears it with (another tool's save) takes that one off
        try:
            back = W.apply(out, [{'inv': nth, 'on': [[k, st]]}])[0]
        except W.WearError as e:
            tell(e.code in ('hides_outfit', 'not_shown', 'bad_state', 'unknown_state'), '%s: %s on again' % (tag, k), (e.code, e.detail))
            continue
        a, z = Raw(back, nth), Raw(b, nth)
        tell(sorted(a.kits()) == sorted(base), '%s: %s on again: the outfit is the same as before' % (tag, k), (sorted(a.kits()), sorted(base)))
        if (z.active, z.pref) == (WORN, WORN) and sorted(z.kits()) == sorted(base):
            mark = lambda r: sorted((x['item'], x['worn']) for x in r.rows)                    # noqa: E731
            tell(mark(a) == mark(z), '%s: %s on again: the wardrobe marks are the same as before' % (tag, k),
                 sorted(set(mark(a)) ^ set(mark(z)))[:6])
    everything = [k for k, _, _ in now['on']]
    if len(everything) == len(base):
        tell(code(lambda: W.apply(b, [{'inv': nth, 'off': everything}])) == ('nothing_left', None), tag + ': all of it off: refused, the game never leaves an outfit empty')
    elif everything:
        out = W.apply(b, [{'inv': nth, 'off': everything}])[0]
        check_after(tell, tag + ': all clothes off', nth, b, out, base, {'on': [], 'off': everything}, {})
    tell.note = {'off': done}
    return tell.n, tell.bad, tell.note


def code(f):
    try:
        f()
    except W.WearError as e:
        return e.code, e.detail or None
    return None


# ---- base
def set_ptr(b, nth, active, pref):
    """The save with its two outfit pointers on these records (as the game and older versions of this editor leave them)."""
    ents, secs, gaps, head, tail, ia, ii = NW._sections(b)
    s = NW._state(secs[ia], secs[ii], nth)
    ed = [(x, y, NW.POINTER % p.encode()) for (x, y), p in zip(s['pspans'], (active, pref))]
    secs2 = list(secs)
    secs2[ia] = money._splice(secs[ia], ed)
    return money._rebuild(head, [list(e) for e in ents], secs2, gaps, tail)


def base(job):
    n, nth = job
    tell, b0 = Tell(), T.save(n)
    r = Raw(b0, nth)
    saved = [k for k in r.recs if k in NW.SAVED and r.kits(k)]
    safe = [k for k in r.recs if k in W.SAFE and r.kits(k)]
    moment = [k for k in r.recs if k not in NW.SAVED and k not in W.SAFE and k != WORN and r.kits(k)]
    cases = [('worn', WORN, WORN, WORN)] + [('saved', k, k, k) for k in saved[:2]] + [('set', k, k, k) for k in safe[:1]] \
        + [('moment', k, WORN, WORN) for k in moment[:2]] + [('moment', k, x, x) for k in moment[:1] for x in saved[:1]]
    for how, act, pref, key in cases:
        tag = 'base save%02d %s %s %s/%s' % (n, WHO[nth], how, act, pref)
        b = set_ptr(b0, nth, act, pref)
        now = next(x for x in W.read(b) if x['inv'] == nth)
        kits = r.kits(key)
        tell(now['problem'] is None and now['from'] == how, tag + ': known', (now['problem'], now['from']))
        tell({k for k, _, _ in now['on']} == {k for k, _ in kits if clothes(WHO[nth], r, k)}, tag + ': its clothes are the ones worn')
        rnd = random.Random(n * 10 + nth)
        for want, place in list(drafts(b, nth, rnd, 2)):
            if not want['on']:
                continue
            try:
                out = both(b, want, nth)[0]
            except (W.WearError, NW.NpcWearError) as e:
                tell(False, tag + ': goes on', (e.code, e.detail, want))
                continue
            check_after(tell, tag, nth, b, out, kits, want, place)      # (also: the saved outfit itself is as it was)
    tell.note = {how: 1 for how, *_ in cases}
    return tell.n, tell.bad, tell.note


# ---- app
def pick_shop(b, nth, rnd, slots, want_new=True):
    """[[kit, state]] of shop pieces this character does not own yet, one per place."""
    d, own = OB.studio(b, nth), {'%08x' % x['item'] for x in Raw(b, nth).rows}
    out = []
    for s in slots:
        vs = [(v['id'], v['state']) for t in d['tiles'] if t['slot'] == s for v in t['v'] if not v.get('why') and (v['id'] not in own) == want_new]
        if vs:
            out.append(list(rnd.choice(vs)))
    return out


def app(job):
    n, nth, seed = job
    rnd, tell, A = random.Random(seed), Tell(), T.App()
    a, b_ = T.some_looks(nth, rnd, 2)
    b0, npc, theirs = T.save(n), T.by_slot(nth), T.SO._clothes(nth, a) | T.SO._clothes(nth, b_)
    tag = 'app save%02d %s %s -> %s' % (n, WHO[nth], a, b_)
    mine = [[next(k for k in rnd.sample(npc[s], len(npc[s])) if k not in theirs), BASE] for s in (T.BOTTOMS, T.NECK)]
    shop = pick_shop(b0, nth, rnd, ('671df70d', '01add2ee', '85fc2386'))      # glasses, a watch, shoes
    body = {'changes': [A.look(b0, nth, a)], 'wearNow': [{'inv': nth, 'on': mine + shop, 'off': []}]}
    said = A.check(b0, body)
    tell(isinstance(said, dict) and said.get('ok') is True and not A.made, tag + ': the check before Prepare says yes and writes nothing', getattr(said, 'args', said))
    one, hist = A.prepare(b0, body)
    if not tell(isinstance(one, bytes), tag + ': a look, shop pieces and NPC clothes in one Prepare', getattr(one, 'args', one)):
        return tell.n, tell.bad, {}
    kits = {k for k, _ in mine + shop}
    worn = lambda b: {k for k, _ in Raw(b, nth).kits()}                                          # noqa: E731
    tell(kits <= worn(one), tag + ': all of it is on', kits - worn(one))
    tell([h['kind'] for h in hist] == ['characters', 'wearnow', 'npcwear'], tag + ': its History', hist)
    row = next(x for x in C.read(one) if x['inv'] == nth)
    tell(row['now'] == a and not row['again'], tag + ': the look reads as the look that is on', (row['now'], row['again']))
    tell(ND.shown(b0, one)[1] == [], tag + ": the new pieces are shown in the game's wardrobe already")
    played = T.game_saves(one, nth)
    tell(kits <= worn(played), tag + ': all of it stays on after a save in the game', kits - worn(played))
    two, _ = A.prepare(played, {'changes': [A.look(played, nth, b_)]})
    if tell(isinstance(two, bytes), tag + ': the next NPC goes on', getattr(two, 'args', two)):
        tell(kits <= worn(two), tag + ': and all of it is still on', kits - worn(two))
        tell(kits <= worn(T.game_saves(two, nth)), tag + ': and after the next save in the game', kits - worn(T.game_saves(two, nth)))
        # taken off with a click, over the look
        out, hist = A.prepare(two, {'changes': [], 'wearNow': [{'inv': nth, 'off': [mine[1][0], shop[0][0]]}]})
        tell(isinstance(out, bytes) and worn(two) - worn(out) == {mine[1][0], shop[0][0]} and not worn(out) - worn(two),
             tag + ': the chain and the glasses come off, nothing else', getattr(out, 'args', '') if not isinstance(out, bytes) else (worn(two) ^ worn(out)))
        # a piece taken off in the same Prepare as the next look does not come back with it
        out, _ = A.prepare(played, {'changes': [A.look(played, nth, b_)], 'wearNow': [{'inv': nth, 'off': [mine[1][0]]}]})
        tell(isinstance(out, bytes) and mine[1][0] not in worn(out) and mine[0][0] in worn(out), tag + ': taken off now: it does not come back with the next NPC',
             getattr(out, 'args', ''))
        # a piece of the own look taken off over the first NPC stays off with the next one
        mineown = [k for k, _, p in next(x for x in W.read(played) if x['inv'] == nth)['on'] if k not in kits]
        if mineown:
            bare, _ = A.prepare(played, {'changes': [], 'wearNow': [{'inv': nth, 'off': mineown[:1]}]})
            out, _ = A.prepare(bare, {'changes': [A.look(bare, nth, b_)]}) if isinstance(bare, bytes) else (bare, None)
            tell(isinstance(out, bytes) and mineown[0] not in worn(out) and kits <= worn(out), tag + ': taken off over the first NPC: not back with the next one',
                 getattr(out, 'args', '') if not isinstance(out, bytes) else worn(out))
        # the next NPC with their clothes: only what was put on over the first one stays, and only where theirs leave room
        dressed = next((x['id'] for x in C.looks() if x['inv'] == nth and not x.get('whole') and x['clothes'] and x['id'] != a
                        and any(k in NW.PIECES and NW.PIECES[k]['body'] == WHO[nth] for k in T.SO._clothes(nth, x['id']))), None)
        out, _ = A.prepare(played, {'changes': [A.look(played, nth, dressed, True)]})
        if tell(isinstance(out, bytes), tag + ': the next NPC goes on with their clothes', getattr(out, 'args', out)):
            on3 = {k: p for k, _, p in next(x for x in W.read(out) if x['inv'] == nth)['on']}
            lays = {p for k, p in on3.items() if k in T.SO._clothes(nth, dressed) and p}
            tell(lays and not [k for k, p in on3.items() if p and k not in T.SO._clothes(nth, dressed) and any(pair_off(nth, p, q) for q in lays)],
                 tag + ': nothing the game never wears with those clothes stays', on3)
            want = {k for k in kits if Raw(played, nth).places(k) not in lays and not any(pair_off(nth, Raw(played, nth).places(k), q) for q in lays)}
            tell(want <= set(on3), tag + ': what was put on over the first NPC stays where theirs leave room', want - set(on3))
        # nothing of the old clothes
        out, _ = A.prepare(played, {'changes': [A.look(played, nth, b_)], 'wearNow': [{'inv': nth, 'on': shop[:1], 'only': True}]})
        ok = isinstance(out, bytes)
        now = [k for k, _, _ in next(x for x in W.read(out) if x['inv'] == nth)['on']] if ok else None
        at = Raw(played, nth).places(shop[0][0])
        under = [k for k, _, p in next(x for x in W.read(played) if x['inv'] == nth)['on'] if p in ('75eb6957', '3edc3c10') and p != at and not pair_off(nth, p, at)]
        if covered(nth, [Raw(played, nth).places(k) for k in under] + [at]):
            tell(ok and now == under + [shop[0][0]], tag + ': only: just the new piece and the underwear are left of the clothes', now if ok else getattr(out, 'args', ''))
        else:
            # 2026-12-25 (the owner: "when someone choose the outfit, it have to come to the outfit itself"; "Something has to stay on" stopped 3 of 100 outfits): through
            # the app such a pick is no refusal any more: what was worn on the legs and the chest stays on under it (anywear.split), nothing else of the old clothes
            rest = set(now or ()) - set(under) - {shop[0][0]}
            import anywear as AW
            seat = {k: '1023711e' if AW.one_piece(k) else Raw(out, nth).places(k) or AW.slot(k) for k in now or ()}
            tell(ok and shop[0][0] in now and set(under) <= set(now) and (all(seat.get(k) in W.LEGS | W.CHEST for k in rest)),
                 tag + ': only, leaving legs or chest bare: what was worn there stays on, and nothing else of the old clothes', (now if ok else (getattr(out, 'args', out), getattr(out, 'why', None)), under, rest))
    # the library editor never takes this part
    try:
        A.app.job_patch(A.app.LIBEDIT_FILE, [], wearnow=[{'inv': nth, 'off': ['deadbeef']}])
        bad = None
    except A.app.Fail as e:
        bad = e.code
    tell(bad == 'bad_request', tag + ': the library editor refuses it, never drops it', bad)
    # both characters in one Prepare, own looks
    onb = [{'inv': m, 'on': pick_shop(b0, m, rnd, ('671df70d', '85fc2386'))} for m in (0, 1)]
    out, hist = A.prepare(b0, {'changes': [], 'wearNow': onb})
    tell(isinstance(out, bytes) and [h['kind'] for h in hist] == ['wearnow'] and hist[0]['to'] == 2
         and all({k for k, _ in w['on']} <= {k for k, _ in Raw(out, w['inv']).kits()} for w in onb), tag + ': Lucia and Jason in one Prepare', getattr(out, 'args', hist))
    tell.note = {'app': len(kits)}
    return tell.n, tell.bad, tell.note


# ---- refuse
def refuse(job):
    n, nth = job
    rnd, tell, A = random.Random(n), Tell(), T.App()
    b, tag = T.save(n), 'refuse save%02d %s' % (n, WHO[nth])
    looked = C.apply(b, [{'inv': nth, 'look': T.some_looks(nth, rnd, 1)[0], 'clothes': False}])[0]
    r, d = Raw(b, nth), OB.studio(b, nth)
    own = {'%08x' % x['item'] for x in r.rows}
    npc = T.by_slot(nth)
    one = pick_shop(b, nth, rnd, ('85fc2386',))[0]
    shoes2 = next(v for t in d['tiles'] if t['slot'] == '85fc2386' for v in t['v'] if not v.get('why') and v['id'] != one[0])
    import headcodes as HC            # (2026-12-24 the owner, "we can easily remove": a look's brows, lashes, arms and legs come off alone, the way back stays exact
    face = next(k for k, _ in Raw(looked, nth).kits() if HC.place_of(WHO[nth], k) == HC.HEAD)      # (test_any_wear person, test_look_parts); its head never does)
    theirs = next(k for k in rnd.sample(sorted(NW.PIECES), len(NW.PIECES)) if NW.PIECES[k]['body'] == WHO[1 - nth])
    import drawings as DR             # (2026-12-24 ANY PIECE: a piece of the other body WITH the game's drawing record goes on, engine/anywear.py)
    strange = next('%08x' % x['item'] for x in rnd.sample(NO.garment_catalog(1 - nth), 200) if x['item'] not in W._shop(nth) and not DR.has('%08x' % x['item']))
    story = next((g for g in sorted(money.STORY_GARMENTS) if g in W._shop(nth) and '%08x' % g not in own and g not in NO.not_shown()), None)
    from sgx import equip
    hides = next(('%08x' % g for g in equip.HIDES.get(WHO[nth], {})), None)
    me = {'inv': nth}
    cases = [
        ('not a list', b, {'inv': nth}, 'bad_request', None, None),
        ('no character', b, [{'on': [one]}], 'bad_request', None, None),
        ('the same character twice', b, [dict(me, on=[one]), dict(me, off=[one[0]])], 'bad_request', None, None),
        ('nothing asked', b, [dict(me)], 'bad_request', None, None),
        ('a field nobody knows', b, [dict(me, on=[one], wear=True)], 'bad_request', None, None),
        ('on and off at once', b, [dict(me, on=[one], off=[one[0]])], 'bad_request', None, None),
        ('not an id', b, [dict(me, on=[['xyz', BASE]])], 'bad_request', None, None),
        ('two pairs of shoes', b, [dict(me, on=[one, [shoes2['id'], shoes2['state']]])], 'slot_twice', shoes2['id'], '85fc2386'),
        ('an NPC chain and a chain from a shop', b, [dict(me, on=pick_shop(b, nth, rnd, (T.NECK,)) + [[npc[T.NECK][0], BASE]])], 'slot_twice', npc[T.NECK][0], T.NECK),
        ('a piece nobody has', b, [dict(me, on=[['deadbeef', BASE]])], 'no_data', 'deadbeef', None),      # (2026-12-24: anywear's word)
        ("the other character's shop piece", b, [dict(me, on=[[strange, BASE]])], 'wrong_body', strange, None),
        ("a look's face taken off", looked, [dict(me, off=[face])], 'look_piece', face, None),
    ]
    if story:
        cases.append(('a story piece not owned', b, [dict(me, on=[['%08x' % story, BASE]])], 'story_garment', '%08x' % story, None))
    if hides:
        cases.append(('a piece that hides the outfit', b, [dict(me, on=[[hides, BASE]])], 'hides_outfit', hides, None))
    hoodies = [v for t in d['tiles'] if t['slot'] == '106d71ba' for v in t['v'] if not v.get('why') and v['state'] != BASE]
    if hoodies:
        cases.append(('a hoodie worn the wrong way', b, [dict(me, on=[[hoodies[0]['id'], BASE]])], ('bad_state', 'unknown_state'), hoodies[0]['id'], '106d71ba'))
    for what, save, want, why, piece, slot in cases:
        body = {'changes': [], 'wearNow': want}
        x, (y, _) = A.check(save, body), A.prepare(save, body)
        if not tell(isinstance(x, Exception) and isinstance(y, Exception) and not A.made, '%s: %s: both say no, nothing written' % (tag, what),
                    (x if isinstance(x, dict) else getattr(x, 'args', x), 'prepared' if isinstance(y, bytes) else getattr(y, 'args', y))):
            continue
        x, y = T.said(A.app, x), T.said(A.app, y)
        tell(x == y, '%s: %s: the same words' % (tag, what), (x, y))
        tell(x.get('error') == 'wearnow_refused' and x.get('kind') == 'wearnow' and x.get('why') in (why if isinstance(why, tuple) else (why,)),
             '%s: %s: the reason' % (tag, what), x)
        if piece:
            tell(x.get('piece') == piece and x.get('who') == WHO[nth] and (not slot or x.get('slot') == slot), '%s: %s: names the character, the piece, its place' % (tag, what), x)
    tell(set(A.app.WEARNOW_SAY) >= {w for c in cases for w in (c[3] if isinstance(c[3], tuple) else (c[3],))}, tag + ': every reason has words')
    # 2026-12-24 ANY PIECE (the owner: "I want all the pieces to work"): the other character's NPC clothes go on now (until then: wrong_body)
    other, _ = A.prepare(b, {'changes': [], 'wearNow': [dict(me, on=[[theirs, BASE if BASE in NW.PIECES[theirs]['states'] else NW.PIECES[theirs]['states'][0]]])]})
    tell(isinstance(other, bytes) and any(x['kit'] == theirs for x in next(y for y in NW.read(other, legs=False, extra={theirs}) if y['inv'] == nth)['on']),
         tag + ": the other character's NPC clothes go on (Other body types), read back", getattr(other, 'args', other))
    nothing, _ = A.prepare(b, {'changes': [], 'wearNow': [dict(me, off=['deadbeef'])]})
    if (r.active, r.pref) == (WORN, WORN):
        tell(isinstance(nothing, Exception) and nothing.code == 'no_change', tag + ': a piece that is not worn taken off: nothing to change', getattr(nothing, 'args', nothing))
    return tell.n, tell.bad, {}


def only(job):
    """2026-12-23 (review REVIEW1, wear-now): shoes alone with 'only' left 10 of 16 characters with nothing but the shoes. Refused now unless what
    stays on covers the legs (and Lucia's chest); a top and bottoms (or a one-piece) with 'only' still go on and keep the underwear."""
    n, nth = job
    rnd, tell, tag = random.Random(40 + n), Tell(), 'only save%02d %s' % (n, WHO[nth])
    b = T.save(n)
    raw = Raw(b, nth)
    key = raw.active if raw.active in (WORN, *NW.SAVED, *W.SAFE) or raw.active == raw.pref else raw.pref
    base = raw.kits(key)
    shoe = pick_shop(b, nth, rnd, ('85fc2386',), False) or pick_shop(b, nth, rnd, ('85fc2386',))
    for what, on in (('shoes', shoe), ('a top and bottoms', pick_shop(b, nth, rnd, (TOP, BOTTOMS), False)), ('a one-piece', pick_shop(b, nth, rnd, (ONEPIECE,), False) or pick_shop(b, nth, rnd, (ONEPIECE,)))):
        if len(on) < (2 if what == 'a top and bottoms' else 1):
            continue
        want, place = {'on': on, 'off': [], 'only': True}, {k: raw.places(k) for k, _ in on}
        exp = expect(nth, raw, base, want, place)
        ok = covered(nth, [place.get(k) or raw.places(k) for k in exp])
        try:
            out = W.apply(b, [dict(want, inv=nth)])[0]
        except W.WearError as e:
            tell(not ok and e.code == 'nothing_left', '%s: %s with only: %s' % (tag, what, 'goes on' if ok else 'refused'), (e.code, on))
            continue
        if tell(ok, '%s: %s with only: %s' % (tag, what, 'goes on' if ok else 'refused'), (on, sorted(exp))):
            check_after(tell, '%s: %s with only' % (tag, what), nth, b, out, base, want, place)
        tell.note[what] = tell.note.get(what, 0) + 1
    return tell.n, tell.bad, tell.note


PARTS = {'wear': (wear, wear_jobs),
         'off': (off, lambda: [(1 + i, i % 2, None) for i in range(8)] + [(5, 0, 'mandy'), (6, 1, 'dook'), (2, 1, 'dook'), (3, 0, 'mandy')]),
         'base': (base, lambda: [(1 + i, i % 2) for i in range(8)]),
         'app': (app, lambda: [(1 + i, (i + 1) % 2, 300 + i) for i in range(8)]),
         'refuse': (refuse, lambda: [(5, 0), (6, 1), (2, 1), (3, 0)]),
         'only': (only, lambda: [(1 + i, nth) for i in range(8) for nth in (0, 1)])}


def run(x):
    name, job = x
    try:
        return name, PARTS[name][0](job)
    except Exception:  # noqa: BLE001 (a case that breaks is one FAIL; the others run)
        import traceback
        return name, (1, ['%s %r broke: %s' % (name, job, traceback.format_exc()[-1100:])], {})


def main():
    want = [x for x in sys.argv[1:] if x in PARTS] or list(PARTS)
    jobs = [(name, j) for name in want for j in PARTS[name][1]()]
    n, bad, notes = 0, [], collections.Counter()
    with ProcessPoolExecutor(min(8, os.cpu_count() or 1)) as ex:
        for name, (m, b, note) in ex.map(run, jobs):
            n += m
            bad += b
            notes.update(note)
    print('  %s' % dict(notes))
    for x in bad:
        print('    FAIL', x)
    print('test_wear_now: %d/%d passed   (%d jobs, %.0f s)' % (n - len(bad), n, len(jobs), time.time() - T0))
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
