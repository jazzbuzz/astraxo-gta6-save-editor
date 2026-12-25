# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these lines and every other credit in this file.
"""STAYS ON (2.2.0, Trial): the clothes and chains put on another character keep the places the game keeps.

The owner, 2026-12-21: "everything have to stick to the NPC" (players: a chain or clothes put on an NPC look go away again).

What the game does (read only, the owner's PS5 on 2026-12-11: session 20261211-101743, SARC0005, sent with 27 drawing records; the same
save read back after a save in the game: session 20261211-105543, 23 records). A character's drawing list (render cache, $0xcabbe057)
has 23 places in every save the game wrote after it: 0..11 and 22 are the game's own, 12..21 hold what this editor and Save Garage put
there. All 10 records in 12..21 came back and their pieces were still worn. All 4 past place 22 were gone, and the pieces only those
records drew were no longer in the outfit worn. So a piece whose record sits past 22 shows once, until the next save in the game; one in
12..21 stays. (One pair of saves: Trial. A piece from a shop needs no record, the game draws it itself.)

Who gets the 10 places until now: Save Garage's look writer puts a look's face, hair, hands, feet, lashes and teeth first, then what was
there, then make-up, skin details and tattoos (charlooks.cache_for). Clothes put on after a look (npcwear) only find what is left, and
the rest goes past 22. Of 150 looks a character (a sample of this page's), without their clothes, 143 (Lucia) and 144 (Jason) leave
nothing past 22; Jason has 2 to 6 of the 10 places left then, Lucia 5 to 8.

What this does, as the last step of a Prepare that changed a look or clothes (order): the same records, each one byte for byte, in
another order. Nothing is made, changed or left out, and entries 0..11 and 22 are never touched. The 10 places go to, in this order
  1. what makes the face: head, eyes, hair, brows, hands (and feet, while no shoes are worn; 2026-12-24: the kit of the feet is the legs too, so
     also while the clothes leave the legs bare: LEGS),
  2. the clothes worn, by what is missed most when it comes off: bottoms, one-piece, tops, shoes, necklace, jackets, hats, glasses,
     armour, gloves, watch, bracelet, rings, piercing, headphones, socks, underwear, then a piece no list places,
  3. the look's skin tone, tattoos (its own and those of other people's sets) and body marks, then its hair colour,
  4. feet under shoes and trousers, lashes, teeth, eye caps, then (2026-12-24, the people of the big list: leg hair had its place before the legs) nails, toe
     nails and the hair of the body (SMALL_AT), unless one of them was picked by itself,
  5. skin details (overlays, and a look's records no list names that draw no shape of their own),
  6. body shape and build,
  7. records of pieces that are neither worn now nor in a look record: first those kept in a saved outfit (the wardrobe's 11: players,
     "the trunk saves the outfit glitched"), then the rest (the caps the game keeps after they were taken off),
  8. the second record of a piece that has two (_twice): one draws it (the owner's download "SARC0013 (3)(1)": 8 pieces of Petra stood
     there twice and took all 10 places, and 8 of the 23 pieces would come off at the next save in the game).
When a record must come into the ten, the whole list is written in one order for its set of records (by rank, then by kit: 2026-12-23,
whatever way they came); when everything that ranks in the ten sits there already, nothing moves.

WHY SKIN TONE AND TATTOOS BEFORE BODY SHAPE (2026-12-22; players on Discord about Vicki with another tool: "skin and body right but no
tattoos", or "tattoos but sunburnt dark skin"; it worked without her hair, or with both skins kept). Read only, his 559 real saves (1,886
copies): the one pair of the same slot before and after a save in the game with a look on and records past 22 (Mandy, 20261211-101743
SARC0005, 27 records -> 105543, 23): the game kept 0..11, 22 and the 10 places byte for byte and in their order, and every kit whose only
record sat past 22 (her tattoo 58ed26d1, the mark d7ecebfc) went out of ALL FIVE records (the base look 3db5f65a, 2750d0b2, 13cbed55,
a714bf1a and the outfit worn): the look loses it for good. A kit of the look with no record at all stayed (21 of 23 there: shapes, the
skin tone, the build). In the 46 saves with a look on and 23 places, places 0..11 never hold a kit of the look (the game's own, as
above), and 656 body shape, 38 skin tone and 54 hair colour kits of looks are drawn with no record at all; a record past 22 is the only
way they are lost. With the old order a whole look like Vicki with her clothes (30 records) left 19 waiting: 8 body shape ones, both her
tattoos and her skin tone among them (and her skin tone, a tattoo, her hair colour and 4 shapes were taken for pieces not worn, as they
are in her base look only). Which is missed more is the player's eye, not data: the skin tone of the whole body and the tattoos show
from afar, the shape controls are small changes of a body that is drawn anyway.

LEAN (2026-12-23, the lead's count of the 559 real saves, scratchpad chain/rec.py): in the 1,050 own looks none of the 1,236 body-shape kits has
a drawing record, and the Body editor's sliders, the same kits of the game's own body table (npcwear.sliders(), sgx164/bodysliders.py),
are written without one and were seen working on the owner's PS5 (2026-12-16, TEST 13B). Save Garage's look table gives 24 of them a
record (239 records in 64 looks; Vicki has 9), and in the one real pair above a kit whose only record sat past 22 went out of all five
records: so such a record is what LOSES the body shape for good, without it the shape stays. lean() takes those records out of 12..21
(the place is left empty) and past 22 (the list gets shorter), only where the text is byte for byte the look writer's (CL.ALL_CACHE);
the kit stays in every look record, 0..11 and 22 are never touched. It runs right after a look goes on (so clothes find room) and in
the last step. Other kinds stay as they are: for brows, lashes and the like no PS5 test shows them drawn without a record. same() and
characters._sorted count such a record for nothing (lean_json), so the look picked once more is the same look.

THE TWO DEMONS (2026-12-23; a whole round on a copy of the owner's newest save: a tank top, a chain and a tattoo put on Lord Demon cost him
his helmet at the next save in the game). save_looks copies both from a player's save, which the owner saw right on his PS5. No clothes
list places the pieces of their costumes, so all ranked last, by their number. COSTUME says what each one is, from its name in the game's
files (schelmetdemon, schornsdemon, scuppergarmentdemon, scupperaccsdemon, scloweraccsdemon, sc_fast_demon_fingernailscostume, pantscargo,
bootscombat, undiesswimming: all Lord Demon wears below; tapepasties and undiesgstring: under her garment and trousers); only 7289d0e5 has
no name anywhere: its record hides the same parts of the body as tank tops and shirts do. The horns and the helmet are the head: right after
the face. Trousers, boots and the upper garment rank as any do, but with another top on the garment stands under it: after the accessories.
And the save they come from has NO drawing record for their hair, its colour and, on Lucia, skin tone, skin details and tattoos (Mandy's hair
and Vicki's skin: what that player had on before). Save Garage's look writer adds one, because those looks have it. lean() takes those out
too while the demon is on whole (its head and its horns: HORNS), byte for byte the look writer's only: the list is then the one of the
save they come from, and all ten main pieces of each demon sit in the ten places.

SPARE (2026-12-23): when 12..21 and past 22 hold npcwear.CACHE_MAX entries, a new piece takes the place of the record this order puts
last (second records, then what is worn nowhere, body shape, skin details, small pieces, skin tone and tattoos; never the face or
clothes worn, never a piece of the same Prepare): the game would throw that one out at its next save anyway. The log names it.

MORE ROOM (2026-12-23, prepared and SWITCHED OFF: MORE_ROOM). Places 2..11 are the game's list of glasses as 12..21 is its list of hats;
in the 559 real saves 7..11 are always empty (tools/ps5test/more_room.py). Two saves hint that the game keeps other pieces there too;
the owner's PS5 test E3 decides it. With MORE_ROOM True: gather() takes OUR records (byte for byte npcwear's or the look writer's,
CL.ALL_CACHE) out of 7..11 and puts them after the last entry, before any reader or writer sees the save, and order() puts the records
that rank right after the ten (never a second record or one of a piece worn nowhere) back into the empty places 11, 10, 9, 8, 7. Never
an entry of the game's own. With False every byte is as without it; a save written with True reads right with False (test_stay_on
moreroom): a record in 7..11 is then simply one of the game's part to every reader.

late() says which pieces worn now still sit past 22: they show, but may come off after the next save in the game (the page says so,
by name, before Prepare and after it).

Checked on the result: every other section byte for byte; in PlayerAppearance only that list, the same records, 0..11 and 22 in their
places. 'verify_failed' otherwise, nothing written.

OVER THE NEXT SWAP (kept): with NPC B the character wore again what the own look wore before NPC A: glasses, a watch or shoes put on NPC A
went away, and so did NPC clothes (Save Garage's look writer takes off every piece that is clothes of any look in his table, 91 of the 135
pieces of NPC clothes). Now the clothes stay as they are in the save:
  NPC clothes worn (their drawing record there, their wardrobe row marked worn) and shop pieces worn go on again, when the new look took
    them off; not the clothes of the look that was on (they go with it), not where this Prepare picks something itself or where a piece
    that came with the new look is, and nothing the game never wears together with such a piece;
  when the new look brings its clothes, only shop pieces put on over the look before: not those the own look has (the copy kept on this
    PC says which), for whoever picks an NPC with the clothes wants to see those;
  a piece of the own look taken off over NPC A does not come back with NPC B (only when both go on without their clothes: else nobody
    can tell what was taken off);
  a piece of the own look that the game never wears with a piece that came with the new look, or with one picked in this Prepare, comes
    off (Dook's denim jacket went over Jason's sweatshirt; a dress picked with a look, over the own trousers: wear_now's rules,
    outfit_catalog.fit);
  nothing goes on over a monster picked with its own body (demon_save: its body is its outfit; two of its pieces have a wardrobe place,
    3edc3c10 and 75eb6957, so it is named in BODY_OUTFIT, 2026-12-23).
They go on and off with wear_now and npcwear, with all their checks. After a look built from ids or parts ('mixed') nobody can tell
whose a piece is: then only the last rule counts."""
import json
import re

import drawings as D
import money as M
import npcwear as NW
import play_as as PA
from sgx import featurelib as fl
from sgx164 import charlooks as CL

money_error = M.SaveError
ZONE, CACHE_N, BLANK, WHO, WORN = NW.ZONE, NW.CACHE_N, NW.BLANK, NW.WHO, NW.WORN
FACE = frozenset(('head', 'eyes', 'hair', 'brows', 'hands', 'bodydecal'))                       # group 1 (and 'feet' without shoes)
SKIN = ('complexion', 'skinset', 'tattoo', 'decal', 'haircolour', 'makeup')                     # group 3, in this order (make-up last: 2026-12-23)
SMALL = ('feet', 'lashes', 'teeth', 'eyecaps')                                                  # group 4, in this order
SMALL_AT = {'b7f3eca1': 4, 'c9469a2b': 5, '775184b7': 6, 'a228cc57': 7, '904bb7ce': 8, '13cf4b00': 9}                        # ... nails, toe nails, chest, body, leg, armpit hair
ALONE = 6                                                                                       # (up to so many pieces in a Prepare: picked one by one)
SHAPE = frozenset(('shape', 'build'))                                                           # group 6
LOOKS = (PA.BASE, PA.LOOK2, PA.BOTH, PA.LOOK3)                                                  # the look records
SHOES = '85fc2386'
KINDS = ('7b3af719', '1023711e', '025dd593', 'f3c4b861', SHOES, 'a94cdcc3', '022bd537', '106d71ba', 'f3d6b88d', 'a037e99f', '31ef8d0c',
         '54c8d2be', '671df70d', '9fd13851', 'f5da1b9e', '01add2ee', '0c065c44', '259c49af', '5f8d7725', '1078a25f', '74b680fb',
         '3edc3c10', '75eb6957')                                                                # group 2 (npcwear.SLOT_NAME)
# (module text, THE TWO DEMONS) {kit: (its place among KINDS, what late() calls it)}; -1: before all clothes, past len(KINDS): after them
COSTUME = {'9851d678': (-1, 'Demon Helmet'), '566c6919': (-1, 'Demon Horns'), '759d771d': (-1, 'Demon Horns'),
           '5de8bb60': (0, 'Swim Briefs'), 'a660c309': (0, 'Cargo Pants'), '854ed3b9': (4, 'Combat Boots'),
           '7289d0e5': (2, 'Demon Upper Garment'), '356158ca': (2, 'Demon Upper Garment'),
           'b2f0a042': (24, 'Demon Upper Accessory'), '85aaf5d4': (24, 'Demon Upper Accessory'),
           '0e5542fb': (25, 'Demon Lower Accessory'), 'bbbeca1a': (25, 'Demon Lower Accessory'), 'b44fbbd1': (26, 'Demon Claws'),
           'c0c41438': (28, ''), 'de83cfed': (28, '')}                                          # (worn under the rest: 'clothes of the look')
UNDER_TOP, UNDERWEAR = 27, 28
HORNS = {'d1f89b0b': '759d771d', '7ad74ac5': '566c6919'}                                       # {the demon's head: its horns}


SAY = {'teeth': 'teeth', 'feet': 'feet', 'lashes': 'eyelashes', 'eyecaps': 'eyes (a detail)', 'overlay': 'skin details', 'decal': 'skin details',
       'tattoo': 'tattoos', 'makeup': 'make-up', 'complexion': 'skin tone', 'haircolour': 'hair colour', 'shape': 'body shape', 'build': 'body shape',
       'skinset': 'skin tone', 'head': 'face', 'eyes': 'eyes', 'hair': 'hair', 'brows': 'eyebrows', 'hands': 'hands', 'bodydecal': 'skin',
       '': 'clothes of the look'}                                                             # (late(): a record of the look no list names, with a shape)


def changed(b0, b1):
    """{0, 1}: the characters whose drawing list is not the same text in the two saves."""
    a, z = (NW._sections(b) for b in (b0, b1))
    out = set()
    for nth, who in enumerate(WHO):
        try:
            x, y = (CL.worn_state(s[1][s[5]], who)['cache'] for s in (a, z))
        except fl.FeatureError:
            continue
        if (x and x[1]) != (y and y[1]):
            out.add(nth)
    return out


# 2026-12-23 (review REVIEW1): looks whose clothes are their body although some of them have wardrobe places (the Demon's c0c41438 at
# 3edc3c10, de83cfed at 75eb6957): a chain and cap of NPC A went on over the Demon
BODY_OUTFIT = frozenset({(0, 'demon_save')})


def kept(b0, b1, looks, busy=(), own=None):
    """[{'inv', 'on': [[kit, state]], 'off': [kit]}] for wear_now.apply: the module text, OVER THE NEXT SWAP. b0: the save before the
    Prepare; b1: with the looks on; looks {inv: (the look picked: an id or 'npc', the kits of the clothes it brings: a set, empty when it
    goes on without them)}; busy {(inv, wardrobe place or kit)}: what this Prepare writes itself; own {inv: characters.own() as kept on
    this PC}: the own look from before the look that was on."""
    import characters as C
    import take_out
    import wear_now as W
    was = {x['inv']: x for x in C.read(b0)}
    drawn = {x['inv']: {y['kit'] for y in x['on'] if y['row'] == 'worn' and y['record'] != 'none' and y['state'] in NW.PIECES[y['kit']]['states']}
             for x in NW.read(b0, legs=False) if not x['problem']}
    w0, w1 = ({x['inv']: x for x in W.read(b)} for b in (b0, b1))
    out = []
    for nth, (look, new) in sorted(looks.items()):
        now, a, z = (was.get(nth) or {}).get('now'), w0[nth], w1[nth]
        if look in (None, 'own') or a['problem'] or z['problem'] or z['from'] != 'worn' or nth not in drawn:
            continue
        known = now not in (None, 'mixed')                            # whose the clothes worn before were can be told
        s = next((x for n, x in _states(b1, (nth,))[1]), None)
        if s is None:
            continue
        rows = {'%08x' % x['item'] for x in s['closet']['rows'] if x['where'] == 'wardrobe'}
        theirs = set() if now == 'own' else _clothes(nth, now)
        worn, had = {k: p for k, _, p in z['on']}, {k for k, _, _ in a['on']}
        lays = {p for k, p in worn.items() if k in new and p}         # the places of the clothes that came with the new look
        if new and ((nth, look) in BODY_OUTFIT or not lays and new <= {k for k, _ in s['worn'][1]}):
            continue                                                  # its outfit is its body (a monster)
        mine = {'%08x' % g for g in take_out.look_pieces((own or {}).get(nth))} or None
        never, mind = W._never(nth), set(busy)
        picked = {x for n, x in mind if n == nth}
        clash = lambda p: any((p, q) in never for q in lays | picked)                           # noqa: E731
        free = lambda k, p: not {(nth, p), (nth, k)} & mind                                      # noqa: E731
        on = [(k, st, p) for k, st, p in a['on'] if known and p and k not in theirs and k not in worn and free(k, p) and p not in lays and not clash(p)
              and (k in drawn[nth] if k in NW.PIECES and NW.PIECES[k]['body'] == WHO[nth]
                   else (k in rows or k in W.SEEN_AT) and (not lays or mine is not None and k not in mine))]
        put = {p for _, _, p in on}
        off = [k for k, _, p in z['on'] if k not in new and p not in put and free(k, p)
               and (clash(p) or known and now != 'own' and not lays and not theirs & had and k not in had)]
        if on or off:
            out.append({'inv': nth, 'on': [[k, st] for k, st, _ in on], 'off': off})
    return out


def next_swap(b, own=None, who=(0, 1)):
    """{inv: {'theirs': bool, 'stays': {kit: 1 | 2}}}: what kept() does with the clothes worn now when another person goes on, told before one is
    picked, for the studio's figure (2026-12-23, seen live: Mandy over Vicki with a chain, glasses and a bandana put on; the save kept them
    on, the figure showed none; and with Vicki's own clothes on, a person who comes without clothes gets the own ones back, while the figure
    went on in Vicki's). 'theirs': the clothes of the person on now are worn (they go with the look, the own ones come back); 'stays': 2 goes
    on again also over a person who brings clothes, 1 only over one without. The places of the new person's clothes, and what never goes
    together, the page looks at itself (ui/look-wear.js over, the same rules). own: as in kept(). Read only; test_next_swap.py holds it
    against real Prepares."""
    import characters as C
    import take_out
    import wear_now as W
    drawn = {x['inv']: {y['kit'] for y in x['on'] if y['row'] == 'worn' and y['record'] != 'none' and y['state'] in NW.PIECES[y['kit']]['states']}
             for x in NW.read(b, legs=False) if not x['problem']}
    t, worn, out = C._section(b), {x['inv']: x for x in W.read(b)}, {}
    for nth, s in _states(b, who)[1]:
        now, a = C._state(t, nth)['now'] if C.game(b, nth) else None, worn[nth]      # (characters.read's 'now', without the rest of its row)
        if now in (None, 'mixed') or a['problem'] or nth not in drawn:
            continue
        rows = {'%08x' % x['item'] for x in s['closet']['rows'] if x['where'] == 'wardrobe'}
        theirs = set() if now == 'own' else _clothes(nth, now)
        mine = {'%08x' % g for g in take_out.look_pieces((own or {}).get(nth))} or None
        stays = {}
        for k, _, p in a['on']:
            if not p or k in theirs:
                continue
            if k in NW.PIECES and NW.PIECES[k]['body'] == WHO[nth]:
                if k in drawn[nth]:
                    stays[k] = 2
            elif k in rows or k in W.SEEN_AT:
                stays[k] = 2 if mine is not None and k not in mine else 1
        out[nth] = {'theirs': bool(theirs & {k for k, _, _ in a['on']}), 'stays': stays}
    return out


def bare(nth, look):
    """Whether this look has a body of its own that shows when its clothes are asked for (the Alien, the Ravager: characters.ownBody)."""
    import characters as C
    try:
        return bool(C._preset(nth, look).get('ownBody'))
    except (KeyError, money_error):
        return False


def added(b, dress):
    """{(inv, slot)}: the wardrobe places of single pieces put on over a look in the same Prepare (npcDress 'add': [[kit, state]])."""
    out = set()
    for nth, s in _states(b, sorted({w.get('inv') for w in dress if w.get('inv') in (0, 1)}))[1]:
        for w in dress:
            if w['inv'] == nth:
                out |= {(nth, '%08x' % s['slots'].get(int(str(x[0]), 16), 0)) for x in w['add'] if isinstance(x, (list, tuple)) and x}
    return out


def _clothes(nth, look):
    """The kits of a look's clothes (its outfit and what stands in the outfit worn), for a look of this page."""
    import characters as C
    try:
        p = C._preset(nth, look)
    except (KeyError, money_error):
        return set()
    return {k for part in ('outfit', 'worn') for k, _ in p.get(part) or ()}


def whole(nth, look):
    """A look that comes only whole, clothes and all (Niko Bellic's recipe)."""
    import characters as C
    try:
        return bool(C._preset(nth, look).get('whole'))
    except (KeyError, money_error):
        return False


_STATE = re.compile(rb'"\$0x3eaddcd7":\{"\$data":"0x([0-9a-f]{8})"\}')


def _twice(s):
    """The places (12..21, past 22) of every record of a piece after the one that draws it: one in 0..11 or 22 with the very same text (a
    monster's data written there by another tool), else the first with the state it is worn in, else the first."""
    old, worn, at = s['cache'][1], dict(s['worn'][1]), {}
    spots = set(NW._spots(old))
    fixed = {e for i, e in enumerate(old) if i not in spots and e != BLANK}
    out = {i for i in spots if old[i] in fixed}
    for i in sorted(spots - out):
        if old[i] != BLANK:
            at.setdefault(NW._kitid(old[i]), []).append(i)
    for k, spots in at.items():
        if len(spots) > 1:
            st = str(worn.get(k, '')).encode()
            main = next((i for i in spots if st in _STATE.findall(old[i])), spots[0])
            out.update(i for i in spots if i != main)
    return out


def _role(nth, kit):
    """The role of a kit of a look. 2026-12-23 (tattoo_places, the place its drawing record names): a real tattoo is 'tattoo', make-up
    (lipstick, eye shadow, eyeliner, blush) is 'makeup'; before, every kit of another person's tattoo set counted as a tattoo, and for
    Lucia those are make-up (55 of 59): "Vicki loses the tattoo 4ddc4266" was her lipstick. Else the role characters gives."""
    import characters as C
    import inks
    import tattoo_places as TP
    w = TP.what(kit) or ('tattoo' if inks.place(kit) else '')            # (2026-12-24: a tattoo at a place whose word nobody knows)
    return w if w in ('tattoo', 'makeup') else C._role(WHO[nth], kit)


def _groups(nth, s, fresh=()):
    """{kit: (group, place in it)} of the drawing records of character nth (npcwear._state), and [kits worn]. A kit of a look record
    counts as worn (2026-12-22: Vicki's skin tone, a tattoo and her hair colour are in her base look only, not in the outfit worn)."""
    worn = [k for k, _ in s['worn'][1]]
    have, ways = set(worn) | s.get('body', set()), dict(s['worn'][1])
    def slot(k):                                      # (2026-12-24 ANY PIECE: a piece just picked with no wardrobe row: the slot of its place)
        x = s['slots'].get(int(k, 16))
        if x or k not in fresh:
            return '%08x' % (x or 0)
        import anywear
        return anywear.slot(k) or '00000000'
    shoes, top = _shoes(worn, slot), any(slot(k) in KINDS[1:4] for k in worn)
    out, bare = {}, None
    for i in NW._spots(s['cache'][1]):
        k = NW._kitid(s['cache'][1][i])
        role = _role(nth, k)
        if k not in have:
            out[k] = (6, 1) if k in s.get('saved', ()) else (7, 0)          # (kept in a saved outfit: after all that is worn, 2026-12-23)
        elif role == 'feet' and shoes:
            bare = _bare_legs(s, worn, ways, slot) if bare is None else bare
            out[k] = (1, 0) if bare else (4, 0)
        elif role in FACE or role == 'feet':
            out[k] = (1, 0)
        elif role in SKIN:
            out[k] = (3, SKIN.index(role))
        elif role in SMALL or not role and D.place(k) in ('83a664e7', '637bc818'):            # (lashes no list of ours names)
            out[k] = (4, SMALL.index(role or 'lashes'))
        elif k not in COSTUME and D.place(k) in SMALL_AT and not (k in fresh and len(fresh) <= ALONE):          # (the demon's claws are nails too)
            out[k] = (4, SMALL_AT[D.place(k)])
        elif role in SHAPE:
            out[k] = (6, 0)
        elif role or slot(k) not in KINDS and not _mesh(s['cache'][1][i], ways.get(k)):      # (a skin detail of a look no list names: Nicole has nine)
            out[k] = (5, 0)
        else:
            out[k] = (2, _costume(k, top) if k in COSTUME else KINDS.index(slot(k)) if slot(k) in KINDS else len(KINDS))
            if k in fresh:                            # 2026-12-24 ANY PIECE: the pieces just picked first (FRESH), by kind among them
                out[k] = (2, out[k][1] - 200)
    return out, worn


LEGS, LEG_BITS = re.compile(rb'"\$key":\s*"0xe0622b84",\s*"\$data":\s*\[([^\]]*)\]'), 236       # (the legs' mesh is cut in 236 pieces: every hide row of the game's records)
BARE = re.compile(r'short|skirt|cutoff|trunk|brief|thong|swim|dress|romper|hot pants|bikini', re.I)


def _bare_legs(s, worn, ways, slot):
    """2026-12-24: the legs are seen although shoes are on: more than a fifth of their mesh is left by the clothes worn (the hide rows of their drawing records;
    a shop's trousers have none here: they go by their name). Without the record of the legs they would be gone after the next save in the game."""
    from sgx import garmentnames
    text = {NW._kitid(s['cache'][1][i]): s['cache'][1][i] for i in NW._spots(s['cache'][1]) if s['cache'][1][i] != BLANK}
    hid = 0
    for k in worn:
        rec = text.get(k) or (D.record(k) if D.has(k) else None)
        if not rec:
            if slot(k) == KINDS[0] and not BARE.search(garmentnames.label(int(k, 16)) or ''):
                return False
            continue
        parts = _STATE.split(rec)
        way = dict(zip(parts[1::2], parts[2::2])).get(str(ways.get(k, '')).encode(), parts[2] if len(parts) > 2 else b'')
        for row in LEGS.findall(way):
            for j, x in enumerate(re.findall(rb'0x([0-9A-Fa-f]{8})', row)):
                hid |= int(x, 16) << (32 * j)
    return bin(hid).count('1') < 0.8 * LEG_BITS


def _shoes(worn, slot):
    """Whether shoes are worn: a piece in their place, or the demon's boots, which no list places."""
    return any(slot(k) == SHOES or COSTUME.get(k, (0,))[0] == KINDS.index(SHOES) for k in worn)


def _costume(kit, top):
    """The place of a piece of a demon's costume among the clothes (COSTUME); top: another top or a one-piece is worn."""
    at = COSTUME[kit][0]
    return UNDER_TOP if at == 2 and top else at


def _mesh(entry, state):
    """Whether a drawing record has a shape of its own in the way it is worn ($0x41acf8eb, its drawable); a tattoo or a skin detail has none
    (nor has the piece of Lord Demon that only draws something in its second way)."""
    ways = _STATE.split(entry or b'')                     # [before, way, its text, way, its text, ...]
    text = dict(zip(ways[1::2], ways[2::2])).get(str(state).encode(), ways[2] if len(ways) > 2 else b'')
    return any(int(x, 16) for x in _DRAW.findall(text))


_DRAW = re.compile(rb'"\$0x41acf8eb":\s*(?:\{"\$data":\s*)?"0x([0-9a-f]{16})"')


def small(b, nth):
    """None while one of the 10 places is free for character nth (empty, a piece not worn now, a second record); else a test (kit, its
    way of wearing, its drawing record) for the kits of a look that stand after the clothes (groups 3 to 6 of the module text): with the
    10 places taken the game drops those first, and the look put on once more would lose them again (characters._dropped)."""
    s = next((s for _, s in _states(b, (nth,))[1]), None)
    if s is None:
        return None
    old, (group, worn), twice = s['cache'][1], _groups(nth, s), _twice(s)
    if any(old[i] == BLANK or i in twice or group[NW._kitid(old[i])][0] == 7 for i in ZONE):
        return None
    import characters as C
    slot = lambda k: '%08x' % s['slots'].get(int(k, 16), 0)                                     # noqa: E731
    face = FACE if _shoes(worn, slot) else FACE | {'feet'}
    top, last = any(slot(k) in KINDS[1:4] for k in worn), max(group[NW._kitid(old[i])] for i in ZONE)

    def test(k, state, entry=None):
        if k in COSTUME:                              # (a demon's piece that ranks after all ten in the places: they would keep it out again)
            return (2, _costume(k, top)) > last
        return (C._role(WHO[nth], k) or ('overlay' if entry and not _mesh(entry, state) else 'head')) not in face
    return test


def _states(b, who):
    """[(nth, npcwear._state)] of the characters whose drawing list this may order: read whole, the outfit worn is 9d26590d."""
    ents, secs, gaps, head, tail, ia, ii = NW._sections(b)
    out = []
    for nth in who:
        try:
            s = NW._state(secs[ia], secs[ii], nth)
        except NW.NpcWearError:
            continue
        if s['ptr'] == (WORN, WORN):
            out.append((nth, dict(s, body=_body(secs[ia], nth), saved=_saved(secs[ia], nth))))
    return (ents, secs, gaps, head, tail, ia), out


def _body(t, nth):
    """{kit} of the look records of character nth (LOOKS); empty when they can't be read."""
    try:
        _, ent, recs = PA._where(t, nth)
        return {k[PA.K_KIT]['$data'][2:] for r in LOOKS for k in ent[PA.K_RECS][recs[r]][PA.K_KITS]}
    except (PA.PlayAsError, KeyError, TypeError, IndexError, AttributeError):
        return set()


def _saved(t, nth):
    """{kit} of the character's saved outfits (the wardrobe's 11, CL.OUTFIT_SLOTS) whose drawing record is in the list (2026-12-22, players:
    "the trunk saves the outfit glitched": an NPC piece kept in a saved outfit only lost its record past 22 to the next look)."""
    try:
        _, ent, recs = PA._where(t, nth)
        return {k[PA.K_KIT]['$data'][2:] for r, i in recs.items() if r in CL.OUTFIT_SLOTS for k in ent[PA.K_RECS][i][PA.K_KITS]}
    except (PA.PlayAsError, KeyError, TypeError, IndexError, AttributeError):
        return set()


def _best(s, group):
    """The entries of a drawing list in the order of the module text (as they are when nothing moves). 2026-12-23: one order for one set
    of records, whatever way they came (by rank, then by kit): a part taken off gives the look exactly back, and one Prepare gives the
    same as two (test_look_parts F: with LEAN the writers left the same records in other places). Nothing moves when nothing must."""
    old, twice = s['cache'][1], _twice(s)
    full = sorted((i for i in NW._spots(old) if old[i] != BLANK), key=lambda i: ((8, 0) if i in twice else group[NW._kitid(old[i])], NW._kitid(old[i]), i))
    if not [i for i in full[:len(ZONE)] if i >= CACHE_N]:
        return old                                    # everything that ranks in the ten sits there: nothing moves (a part's way back
    zone = [old[i] for i in full[:len(ZONE)]]         # keeps its places: test_look_parts F, a beard of another on a street look)
    new = list(old[:ZONE[0]]) + zone + [BLANK] * (len(ZONE) - len(zone)) + [old[CACHE_N - 1]] + [old[i] for i in full[len(ZONE):]]
    return old if new == list(old) else new


def order(b, who=(0, 1), before=None):
    """b with the drawing lists of the characters who in the order of the module text -> (new bytes, [{'inv', 'who', 'in': [the kits
    that got one of the 10 places], 'out': [the kits that gave one up]}]). Nothing to move: (b, []). npcwear.NpcWearError otherwise.
    before (2026-12-24 ANY PIECE, FRESH): the save as the Prepare started from it: the pieces worn now that were not worn there are the
    newest picks; among the clothes they get the ten places first (the game keeps those at its next save, the rest past 22 goes)."""
    (ents, secs, gaps, head, tail, ia), states = _states(b, who)
    fresh = _fresh(before, b) if before is not None else {}
    edits, log, want = [], [], {}
    for nth, s in states:
        span, old = s['cache']
        group = _groups(nth, s, fresh.get(nth, ()))[0]
        new = _best(s, group)
        new = _more(s, group, new) if MORE_ROOM else new                                         # (module text, MORE ROOM)
        if new is old or list(new) == list(old):
            continue
        kits = lambda e: {NW._kitid(e[i]) for i in ZONE if e[i] != BLANK}                       # noqa: E731
        edits.append((span[0], span[1], b'[' + b','.join(new) + b']'))
        want[nth] = new
        log.append({'inv': nth, 'who': WHO[nth], 'in': sorted(kits(new) - kits(old)), 'out': sorted(kits(old) - kits(new))})
    if not edits:
        return b, []
    secs2 = list(secs)
    secs2[ia] = M._splice(secs[ia], edits)
    out = M._rebuild(head, [list(e) for e in ents], secs2, gaps, tail)
    _verify(b, out, want, ia)
    return out, log


def _fresh(before, b):
    """{inv: {kit}}: the pieces worn in b (wear_now.read 'all') that were not worn in before."""
    import wear_now as W
    try:
        was = {x['inv']: {k for k, *_ in x['all']} for x in W.read(before)}
        return {x['inv']: {k for k, *_ in x['all']} - was.get(x['inv'], set()) for x in W.read(b)}
    except Exception:  # noqa: BLE001 - read only: no fresh pieces, the order of the module text
        return {}


def _verify(b, out, want, ia, gathered=False, force=False):
    """The module text, Checked on the result. MORE ROOM: an empty place of 7..11 may take one of our records (order), or give one of
    ours back (gathered)."""
    e1, s1, *_ = M._load(b)
    try:
        e2, s2, *_ = M._load(out)
    except M.SaveError:
        raise NW.NpcWearError('verify_failed', 'load')
    if [e[0] for e in e1] != [e[0] for e in e2] or any(x != y for k, (x, y) in enumerate(zip(s1, s2)) if k != ia):
        raise NW.NpcWearError('verify_failed', 'sections')
    try:
        exp, got = json.loads(s1[ia]), json.loads(s2[ia])
        for nth, new in want.items():
            old = CL.worn_state(s1[ia], WHO[nth])['cache'][1]
            fixed = lambda i: new[i] == old[i] or (MORE_ROOM or force) and i in EXTRA and (                       # noqa: E731
                ours(NW._kitid(old[i]), old[i]) and new[i] == BLANK if gathered else old[i] == BLANK and ours(NW._kitid(new[i]), new[i]))
            if CL.worn_state(s2[ia], WHO[nth])['cache'][1] != new or not all(fixed(i) for i in (*range(12), 22)) \
                    or sorted(e for e in new if e != BLANK) != sorted(e for e in old if e != BLANK) or len(new) > len(old) + (len(EXTRA) if gathered else 0):
                raise NW.NpcWearError('verify_failed', 'order')
            ent = next(e for e in exp[PA.CODE]['$0x%08x' % NW.SEC_LOOKS][PA.K_ENTS] if PA._hash(e['$key']) == PA.PEDS[nth])
            ent[PA.K_HEAD] = [json.loads(x) for x in new]
    except (KeyError, IndexError, TypeError, ValueError, StopIteration, fl.FeatureError):
        raise NW.NpcWearError('verify_failed', 'read')
    if exp != got:
        raise NW.NpcWearError('verify_failed', 'parsed')


def same(b0, b1, looks=False):
    """Whether two saves say the same but for the order of the pieces in the outfit worn (9d26590d) and of the drawing records in 12..21
    and past 22, and the pieces worn that sit past place 22 are the same ones: then nothing was changed. The look that is on, picked once
    more with what is worn over it, only puts them in another order. looks: the order in the look records counts for nothing either."""
    if b0 == b1:
        return True
    try:
        (e1, s1, *_), (e2, s2, *_) = M._load(b0), M._load(b1)
        ia = M._sec(e1, NW.SEC_LOOKS)
        if [e[0] for e in e1] != [e[0] for e in e2] or any(x != y for k, (x, y) in enumerate(zip(s1, s2)) if k != ia):
            return False
        a, z = json.loads(s1[ia]), json.loads(s2[ia])
        for t in (a, z):
            for ent in t[PA.CODE]['$0x%08x' % NW.SEC_LOOKS][PA.K_ENTS]:
                if PA._hash(ent['$key']) not in PA.PEDS:
                    continue
                gone = lean_json(ent)
                for r in ent[PA.K_RECS]:
                    if PA._hash(r['$key']) == PA.MAIN or looks and PA._hash(r['$key']) not in CL.OUTFIT_SLOTS:
                        r[PA.K_KITS] = sorted(json.dumps(x, sort_keys=True) for x in r[PA.K_KITS])
                head = [json.dumps(x, sort_keys=True) for x in ent[PA.K_HEAD]]
                ent[PA.K_HEAD] = [head[:12], head[22:23], sorted(x for x in head[12:22] + head[23:] if x != _BLANK and x not in gone)]
        return a == z and [{k['kit'] for k in x['late']} for x in late(b0)] == [{k['kit'] for k in x['late']} for x in late(b1)]
    except (KeyError, IndexError, TypeError, ValueError, fl.FeatureError, M.SaveError):
        return False


_BLANK = json.dumps(json.loads(BLANK), sort_keys=True)

MORE_ROOM = False                                     # (module text, MORE ROOM: True only once the owner's PS5 test E3 proves it)
EXTRA = (11, 10, 9, 8, 7)                             # the empty end of the game's list of glasses, from the back


def ours(kit, entry):
    """Whether a drawing record is byte for byte one of ours: npcwear's (in any text it accepts) or the look writer's (CL.ALL_CACHE)."""
    if entry is None or entry == BLANK:
        return False
    if bytes(entry) == CL.ALL_CACHE.get(kit):
        return True
    try:
        return kit in NW.PIECES and NW._ours(kit, bytes(entry))
    except KeyError:
        return False


def gather(b, who=(0, 1), force=False):
    """MORE ROOM: b with our records out of 7..11, after the last entry (BLANK left there) -> (new bytes, [{'inv', 'who', 'out': [kits]}]).
    With MORE_ROOM False (and not force), or nothing of ours there: (b, []). force: also with the switch off, for a save written while it
    was on (characters.read's "again" reads such a save right only after it: test_stay_on moreroom). npcwear.NpcWearError('verify_failed')
    when the result is not exactly that."""
    if not (MORE_ROOM or force):
        return b, []
    ents, secs, gaps, head, tail, ia, ii = NW._sections(b)
    edits, log, want = [], [], {}
    for nth in who:
        try:
            s = NW._state(secs[ia], secs[ii], nth)
        except NW.NpcWearError:
            continue
        span, old = s['cache']
        if len(old) < CACHE_N:
            continue
        move = [i for i in sorted(EXTRA) if ours(NW._kitid(old[i]), old[i])]
        if not move:
            continue
        new = [BLANK if i in move else e for i, e in enumerate(old)] + [old[i] for i in move]
        edits.append((span[0], span[1], b'[' + b','.join(new) + b']'))
        want[nth] = new
        log.append({'inv': nth, 'who': WHO[nth], 'out': [NW._kitid(old[i]) for i in move]})
    if not edits:
        return b, []
    secs2 = list(secs)
    secs2[ia] = M._splice(secs[ia], edits)
    out = M._rebuild(head, [list(e) for e in ents], secs2, gaps, tail)
    _verify(b, out, want, ia, gathered=True, force=force)
    return out, log


def _more(s, group, new):
    """MORE ROOM: the list new with the records that rank right after the ten in the empty places 11, 10, 9, 8, 7 (only ours, never a
    second record or one of a piece worn nowhere)."""
    if not MORE_ROOM or len(new) <= CACHE_N:
        return new
    twice = _twice(dict(s, cache=(s['cache'][0], list(new))))
    free = [i for i in EXTRA if new[i] == BLANK]
    rank = lambda i: group.get(NW._kitid(new[i]), (7, 0))                                       # noqa: E731
    come = sorted((i for i in range(CACHE_N, len(new)) if i not in twice and rank(i)[0] < 7 and ours(NW._kitid(new[i]), new[i])),
                  key=lambda i: (rank(i), NW._kitid(new[i]), i))
    if not free or not come:
        return new
    out = list(new)
    for j, i in zip(free, come):
        out[j], out[i] = new[i], None
    return out[:CACHE_N] + [e for e in out[CACHE_N:] if e is not None]


# ---- LEAN (module text)
def leanable(kit, entry):
    """Whether the drawing record `entry` of `kit` may go (LEAN): a kit of the game's body-slider table, as the look writer writes it."""
    return kit in NW.sliders() and entry is not None and bytes(entry) == CL.ALL_CACHE.get(kit)


def recordless(have):
    """(module text, THE TWO DEMONS) {kit}: the pieces of the demon that is on, its head and its horns among the kits have, that have no
    drawing record in the save it comes from but one in the look writer's table; empty for every other look."""
    if not _BARE:
        import characters                             # noqa: F401 (the tables are whole only once it is loaded)
        import save_looks_data as D
        _BARE.update({next(k for k, _ in d['face'] if k in HORNS): frozenset(k for g in CL.GROUPS for k, _ in d[g] if k in CL.ALL_CACHE and k not in d['cache'])
                      for d in D.LOOKS.values()})     # (whole at once: the check and a job may ask at the same moment)
    return next((_BARE[head] for head, horns in HORNS.items() if head in have and horns in have), frozenset())


def lean_json(ent=None):
    """{the records LEAN takes out, as json.dumps(sort_keys=True)}: for same() and characters._sorted. ent: the character's entry as json
    (as it is in the save), whose look records say whether a demon is on."""
    if not _LEAN:
        _LEAN.update({json.dumps(json.loads(e), sort_keys=True) for k, e in CL.ALL_CACHE.items() if k in NW.sliders()})
    more = recordless({k[PA.K_KIT]['$data'][2:] for r in ent[PA.K_RECS] if isinstance(r, dict) for k in r.get(PA.K_KITS) or ()}) if ent else ()
    return _LEAN | {json.dumps(json.loads(CL.ALL_CACHE[k]), sort_keys=True) for k in more} if more else _LEAN


_LEAN, _BARE = set(), {}


def _lean_list(old, more=()):
    """The drawing list without the records LEAN takes out: BLANK in 12..21, gone past 22. more: recordless() of the character."""
    out = []
    for i, e in enumerate(old):
        if (i in ZONE or i >= CACHE_N) and e != BLANK and (leanable(NW._kitid(e), e) or NW._kitid(e) in more and bytes(e) == CL.ALL_CACHE.get(NW._kitid(e))):
            if i in ZONE:
                out.append(BLANK)
            continue
        out.append(e)
    return out


def lean(b, who=(0, 1)):
    """b without the drawing records of body-slider kits (LEAN), and of those pieces of a demon that have none in its own save -> (new
    bytes, [{'inv', 'who', 'out': [kits]}]); (b, []) when there is none. npcwear.NpcWearError('verify_failed') when the result is not
    exactly that."""
    ents, secs, gaps, head, tail, ia, ii = NW._sections(b)
    edits, log, want, less = [], [], {}, {}
    for nth in who:
        try:
            s = NW._state(secs[ia], secs[ii], nth)
        except NW.NpcWearError:
            continue
        span, old = s['cache']
        less[nth] = recordless({k for k, _ in s['worn'][1]} | _body(secs[ia], nth))
        new = _lean_list(old, less[nth])
        if new == list(old):
            continue
        edits.append((span[0], span[1], b'[' + b','.join(new) + b']'))
        want[nth] = new
        log.append({'inv': nth, 'who': WHO[nth], 'out': sorted({NW._kitid(e) for e in old} - {NW._kitid(e) for e in new})})
    if not edits:
        return b, []
    secs2 = list(secs)
    secs2[ia] = M._splice(secs[ia], edits)
    out = M._rebuild(head, [list(e) for e in ents], secs2, gaps, tail)
    e1, s1, *_ = M._load(b)
    try:
        e2, s2, *_ = M._load(out)
        if [e[0] for e in e1] != [e[0] for e in e2] or any(x != y for k, (x, y) in enumerate(zip(s1, s2)) if k != ia):
            raise NW.NpcWearError('verify_failed', 'sections')
        exp, got = json.loads(s1[ia]), json.loads(s2[ia])
        for nth, new in want.items():
            old = CL.worn_state(s1[ia], WHO[nth])['cache'][1]
            if CL.worn_state(s2[ia], WHO[nth])['cache'][1] != new or new != _lean_list(old, less[nth]) or [new[i] for i in (*range(12), 22)] != [old[i] for i in (*range(12), 22)]:
                raise NW.NpcWearError('verify_failed', 'lean')
            ent = next(e for e in exp[PA.CODE]['$0x%08x' % NW.SEC_LOOKS][PA.K_ENTS] if PA._hash(e['$key']) == PA.PEDS[nth])
            ent[PA.K_HEAD] = [json.loads(x) for x in new]
    except (KeyError, IndexError, TypeError, ValueError, StopIteration, fl.FeatureError, M.SaveError):
        raise NW.NpcWearError('verify_failed', 'lean read')
    if exp != got:
        raise NW.NpcWearError('verify_failed', 'lean parsed')
    return out, log


# ---- SPARE (module text)
def spare(t, s, nth, entries, busy=()):
    """The place (12..21 or past 22) of the drawing record this order puts last, for a new piece when the list is full (SPARE), or None
    when only the face, clothes worn or pieces of this Prepare are left. t: the appearance text; s: npcwear._state; entries: the list
    as the piece would find it; busy: kits of this Prepare."""
    s = dict(s, cache=(s['cache'][0], list(entries)), body=_body(t, nth), saved=_saved(t, nth))
    group, twice = _groups(nth, s)[0], _twice(s)
    best = None
    for i in NW._spots(entries):
        e = entries[i]
        if e == BLANK or NW._kitid(e) in busy:
            continue
        rank = (8, 0) if i in twice else group.get(NW._kitid(e), (7, 0))
        if rank[0] >= 3 and (best is None or (rank, i) > best[0]):
            best = ((rank, i), i)
    return best and best[1]


def say(nth, kit):
    """A piece's name in plain words, as late() gives it (for the log of SPARE)."""
    return (NW.PIECES.get(kit) or {}).get('name') or COSTUME.get(kit, (0, ''))[1] or SAY.get(_role(nth, kit) or '', 'a detail of the look')


def at_risk(b, nth):
    """2026-12-23 (a look an older version put on: the owner's two demons): the names, '' where no list has one, of the main pieces character
    nth wears (face, hair, clothes: groups 1 and 2) that the next save in the game takes off, while in the order of this module fewer of
    them go. [] when there is nothing to win, or the save can't be read. characters.read() tells the page ('risk': "Put it on again"), and
    a Prepare that touches one character's looks puts the other one's pieces in order too (app._stay_on)."""
    def main(x):
        return {k['kit']: k['name'] for r in late(x, (nth,)) for k in r['late'] if k['group'] <= 2}
    try:
        was = main(b)
        left = main(order(lean(b, (nth,))[0], (nth,))[0]) if was else {}
    except (NW.NpcWearError, M.SaveError, fl.FeatureError):
        return []
    return sorted({name for k, name in was.items() if k not in left}) if len(left) < len(was) else []


def _said(k, group, who):
    """2026-12-24 for the page's words: {'place'} the place of a piece of the big list ('x:rings': the page has its name in ten languages), {'seen': False} for what
    nobody sees go: legs and feet under trousers and shoes, eye covers, toe nails, the hair of the body, a man's lashes."""
    out = {}
    if group[0] == 4 and (group[1] in (0, 3) or group[1] >= 5 or group[1] == 1 and who == 'jason'):
        out['seen'] = False
    if not (NW.PIECES.get(k) or {}).get('name') and k not in COSTUME:
        try:
            import allparts
            x = allparts.piece(k)
        except Exception:  # noqa: BLE001 - only words
            x = None
        if x:
            out.update(name=x['name'], place=x['place'])
    return out


def late(b, who=(0, 1)):
    """[{'inv', 'who', 'free' (places 12..21 still empty), 'late': [{'kit', 'group' (1..6, the module text), 'role', 'name', 'place', 'seen' (_said)}]}]: the
    pieces each character wears now, or has in a look record, whose drawing record sits past place 22 (they may come off after the next
    save in the game, out of every look record too). role: characters._role, 'tattoo' for other people's sets; a record of a look that no
    list names and that draws no shape of its own is 'overlay' (a skin detail: SAY), one with a shape '' (clothes of the look)."""
    out = []
    for nth, s in _states(b, who)[1]:
        old, (group, worn) = s['cache'][1], _groups(nth, s)
        ids, have = [NW._kitid(e) for e in old], set(worn) | s['body']
        rows = [dict({'kit': k, 'group': group[k][0], 'role': _role(nth, k) or ('overlay' if group[k][0] == 5 else ''), 'name': (NW.PIECES.get(k) or {}).get('name') or COSTUME.get(k, (0, ''))[1]},
                     **_said(k, group[k], WHO[nth]))
                for i, k in enumerate(ids) if i >= CACHE_N and k in have and k not in ids[:CACHE_N]]
        out.append({'inv': nth, 'who': WHO[nth], 'free': sum(old[i] == BLANK for i in ZONE), 'late': sorted(rows, key=lambda r: r['group'])})
    return out
