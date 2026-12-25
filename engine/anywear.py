# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these lines and every other credit in this file.
"""ANY PIECE OF THE LIST GOES ON (Trial, 2026-12-24; the owner: "I want all the pieces to work"). The page's Custom Build sends every card the
user pressed as [id, state] in its 'wearNow' list; this module says which of the editor's writers puts each one into the save, and what each
one takes off. It writes nothing itself: every writer keeps its own checks (read back, all or nothing, the way back).

THE REQUEST (/api/patch 'wearNow', one entry a character):
  {'inv': 0 | 1, 'on': [[id, state], ...] (at most MOST), 'off': [id, ...], 'only': bool, 'stack': [id of 'on', ...]}
  'stack': these go on BESIDE what is worn at their place (a second belt piece, a gag with a mask).
  'suit': [id of 'on', ...] (2026-12-24): these are one outfit of the game's own list: they stay together as the game wears them (shorts over leggings);
  'one': True (2026-12-24): the pieces of 'on' are one person's own: they stay together as the game wears them on that person (a corset over a bra),
  and no code of somebody else stays at a head place this person does not name (app._person_base brings the own look back first, where this PC has it).
  'empty': [place, ...] of MAY_EMPTY: that person has nothing there (no hair, no beard, bald legs): the character's own piece goes, none comes. The own
  ones come back when that person's face goes (another face, or its 'off'), as when a whole body leaves.

THE SPLIT (split()), for each [id, state] of 'on', in the page's order:
  0. worn_fix (engine/others/worn_fix.json, wornfix_data.SWAP): 61 codes are swapped for the better one of the same piece.
  1. a head part (headcodes.PLACES: head, eyes, hair, wig, beards, brows, lashes, teeth, eye covers, grills, colours, nails, toe nails; and of
     the body: torso, legs, chest, body, leg and armpit hair, which the game holds in the look records too):
     - a hairstyle, beard or the brows/lashes the barber sells to this character (sgx164.barber BY_ID, source 'barber'): the Barber's way ('barber');
     - grillz, nail polish, toenail polish of the shops (items slot 6c67c3c3 / 908ce235 / 6d815602) that cosmetics.py offers: 'cosmetics';
     - else look_parts' code entry {'kit', 'state'} ('parts'), checked here first (headcodes.make) so a refusal names the card.
  2. what the shops sell and Wear it now takes for this character in this state (wear_now.ask: why None): 'wearNow', as today.
  3. any other piece with the game's drawing record of that state (engine/drawings.py): npcwear's way ({'any': True}), a wardrobe row only
     where the wardrobe has a slot for it. Also a shop piece whose shop way is refused here when its record has the state.
  4. else refused: 'no_data' (or the shop's own word) with the piece named.
  'off': a kit worn now goes to the writer that holds it (a head part: look_parts 'off' {'kit'}, a shop cosmetic: cosmetics 'off'; the
  rest: wear_now 'off'); a kit that is not worn is nothing to do.

THE SEATS (what takes what off; the lead's count of 17,291 of the game's own looks, the page does the same: SEATS, seats()):
  SLOT of a piece: the shop item's own wardrobe slot (items.ITEMS), else the slot of its place (drawings.slot_of), else none.
  PLACE: drawings.place(kit). The newer piece takes the older one off when
  1. same PLACE (not when the newer one is in 'stack');
  2. same SLOT and the slot is one of CLOTHES, but not tights with underwear (wear_now._share) and not a base top 34596ce1 with a bra
     a997270c (TOGETHER: the game wears them together in 40 of 96 looks);
  3. same SLOT and one of the two has no known PLACE;
  4. the 'never' / 'one' pairs of slots (outfit_catalog.fit: a dress and a top ...);
  5. hair 864b03ae and retro hair 37ffddaf (PAIRS);
  6. a whole body 8821ab7c takes off every clothes piece and what WHOLE_TAKES names (head parts: their foreign codes, look_parts 'off' by
     place, the own ones stay: no writer takes the player's own head off); a full animal body (ac82ad6b with an animal's model, cr?_...)
     takes off every piece worn; a later piece at a seat the body took off takes the body off again. Nothing comes back by itself.
  So one of each place can be worn together at one slot: hats and bandanas, helmets, masks and wraps, glasses and goggles, headphones, a
  watch and a bangle, bracelets, rings, necklaces, piercings and earrings, gloves.

THE BODY'S OWN SKIN: torso and legs (17 pieces) and body hair (30 versions, since 2026-12-24) take the place of the player's own ones in the
look records (headcodes 'torso', 'legs', 'chesthair', 'bodyhair', 'leghair', 'armpithair'), never a second one beside them; the own one
comes back with "Take off".

REFUSALS (AnyWearError: code, piece, who, slot; app.WEARNOW_SAY has the words): bad_request, too_many, no_data, other_body,
not_offered, slot_twice and the writers' own (headcodes.CodeError codes: shop_piece, not_offered, other_body; wear_now's)."""
import re

import drawings as DR
import headcodes as HC
import inks
from sgx import items as SI

WHO = ('lucia', 'jason')
BASE = '44e21c90'
HEX8 = re.compile(r'[0-9a-f]{8}')
MOST = 60                                                   # pieces a character in one request (npcwear.KITS_MAX)
CLOTHES = ('025dd593', 'f3c4b861', '022bd537', '106d71ba', '7b3af719', '85fc2386', '1023711e', '2d09b655', '3edc3c10', '75eb6957',
           '74b680fb', 'f3d6b88d', '9fd13851')
ACCESSORIES = ('a037e99f', '54c8d2be', '31ef8d0c', '671df70d', '1078a25f', 'a94cdcc3', '0c065c44', '259c49af', '5f8d7725', 'f5da1b9e', '01add2ee')
TOGETHER = (('34596ce1', 'a997270c'), ('4e347dc1', '768bc00a'), ('4e347dc1', 'b26e035d'))   # places of one clothes slot the game wears
#                                                             together (a base top and a bra; tights or leggings with underwear or lingerie)
PAIRS = (('864b03ae', '37ffddaf'),)                         # places that take each other off
WHOLE = '8821ab7c'
ANIMAL_BODY = 'ac82ad6b'
WHOLE_TAKES = ('378ad10c', 'ea24b45e', '864b03ae', '50fa3613', '44d2709f', '1a19ee85', 'f693cf81', '129c4311', '7c50ad43', '0242a48f',
               '83a664e7', '637bc818', '96edae5c', '3817131d', '44925bfd', '775184b7', 'a228cc57', '904bb7ce', '13cf4b00',
               '37ffddaf', '596dbab8', '565051d5', '908852af')
# the head places a whole body or a full animal leaves empty (look_parts 'off' {'place', 'none'}, helper E's): never the head and the eyes
# (the base look record always holds them: look_parts says face_needed); the animal's own head, eyes, teeth come as codes in the request
EMPTY = ('864b03ae', '50fa3613', '7c50ad43', '0242a48f', '83a664e7', '637bc818', '44d2709f', '1a19ee85', 'f693cf81', '129c4311', '96edae5c',
         'f87ba513', '3817131d', '44925bfd', '775184b7', 'a228cc57', '904bb7ce', '13cf4b00', 'c9469a2b', 'b1b19590')
# ... and the ones a person of the list may leave empty: hair, wig, retro hair, the four beards, brows, lashes, the body's hair (each of the game's people names
# all they have there). Not the teeth, eye covers, make-up and nails: a list that names none leaves the character's own
MAY_EMPTY = ('864b03ae', '50fa3613', '44d2709f', '1a19ee85', 'f693cf81', '129c4311', '7c50ad43', '83a664e7', '775184b7', 'a228cc57', '904bb7ce', '13cf4b00')
SHOP_COSMETIC = HC.SHOP_SLOTS
# the shop way's refusals a drawing record goes around (a way of wearing the shop way does not take, a piece of the other body or no shop's);
# never story_garment, hideout_watch, garment_dropped, hides_outfit, not_shown, stall_locked: those are about the save, not the drawing
BY_RECORD = ('unknown_state', 'bad_state', 'npc_only', 'wrong_body', 'unverified_garment', 'unowned_garment')      # (the last two, 2026-12-24: a piece of
#                                                             somebody else the save has met before: refused the second time it went on)
BARBER_KIND = {'864b03ae': 'style', '44d2709f': 'beard', '7c50ad43': 'brows', '83a664e7': 'lashes'}
CLASH = {'hair': ('style', 'colour'), 'beard': ('beard', 'beardColour'), 'brows': ('brows',), 'lashes': ('lashes',)}      # app._PARTS_CLASH: what one upload never takes from both
ANIMAL = re.compile(r'cr[a-z]_')
NAILS = 'b7f3eca1'                                          # long nails (headcodes 'worn' place)
SUIT_PLACE, SUITS = '596dbab8', {'costumeanimal_': '1023711e', 'costumetail_': '7b3af719'}      # 2026-12-25 the fur suits and the fish tail: the game's list has no wardrobe slot
#                                                             for them, but they are worn like a one-piece and like trousers (the jeans came through the suit). The page has the same (allparts.parts 'suits')
DRESSES = 'e067789f'                                        # the game's place of the dresses (their wardrobe slot is the trousers')
ONE_PIECE, LEGS_SLOT, ONE_PLACES = '1023711e', '7b3af719', (DRESSES, ANIMAL_BODY)      # (ac82ad6b: people's rompers and jumpsuits too)
_GARMENT = re.compile(r'garment_s\d+_(?:dress|fullbody)')      # the shops' own names of dresses, rompers and jumpsuits


class AnyWearError(Exception):
    def __init__(self, code, piece=None, who=None, slot=None):
        super().__init__(code)
        self.code, self.piece, self.who, self.slot, self.detail = code, piece, who, slot, piece or ''


# ---------------------------------------------------------------- what a piece is
def place(kit):
    return DR.place(kit) or inks.place(kit)                    # (a tattoo whose record names no place: the list's, inks.py)


def listed(kit, state=None):
    """The place the big list has a piece at ('' for a head part, those go by their record): for a piece without a drawing record. 2026-12-25 (found by random looks
    in the real page): 2,000 pieces of the shops have none, so the engine took a shop's stud and an ear bar, a cap and a bandana for two pieces of one
    place (slot_twice, "Send to PS5" stopped), or took the one that was worn off without a word; the page, which knows the place by the card, kept both."""
    p = _list_place(kit, state)
    return '' if p in HC.PLACES else p


def one_piece(kit):
    """A dress, a romper, a jumpsuit: it covers the chest and the legs, though its wardrobe slot is the trousers'. 2026-12-25 (the owner: "Something has to
    stay on. Keep one piece", "I'm afraid it's for all the outfits like this"): 83 of them are pieces of the shops without a drawing record, so they
    were trousers only: an outfit with such a dress was refused (nothing_left), or the top worn before stayed on under it."""
    return (place(kit) or listed(kit)) in (DRESSES, ANIMAL_BODY) or bool(_GARMENT.match(str((SI.ITEMS.get(int(kit, 16)) or {}).get('n') or '')))


def suit_slot(kit, p=None):
    """The slot a fur suit or a tail takes the place of (SUITS), else ''."""
    if (place(kit) or listed(kit) if p is None else p) != SUIT_PLACE:
        return ''
    m = _model(kit)
    return next((s for a, s in SUITS.items() if m.startswith(a)), '')


def slot(kit, row_slot=None):
    """The wardrobe slot of a piece (module text, THE SEATS): the shop item's own, else the one of its place, else the save's row, else ''."""
    it = SI.ITEMS.get(int(kit, 16)) or {}
    if it.get('s') and it.get('k') in ('clothing', 'piercing'):
        return it['s']
    # (2026-12-25, test_next_swap: 17 T-shirts, tops and trousers of the first NPC clothes have a wardrobe slot in npcwear but no place in the game's list:
    # the own T-shirt stayed on under such a one)
    return suit_slot(kit) or DR.slot_of(place(kit) or listed(kit)) or (__import__('npcwear').PIECES.get(kit) or {}).get('slot') or row_slot or ''


def _model(kit):
    import allparts as AP
    x = AP.piece(kit)
    return (x or {}).get('model') or ''


def animal_body(kit):
    return place(kit) == ANIMAL_BODY and bool(ANIMAL.match(_model(kit)))


def _never(nth):
    import wear_now as W
    return W._never(nth)


def _share(a, z):
    import wear_now as W
    return W._share(a, z)


def hits(nth, new, old, stack=False, never=None):
    """The newer piece `new` takes the older `old` off (module text, THE SEATS). new, old: (kit, slot, place)."""
    nk, ns, np = new
    ok, os_, op = old
    if nk == ok:
        return True
    if np and np == op and not stack:
        return True
    if ns and ns == os_:
        if not np or not op:
            return True
        if ns in CLOTHES and not _share(nk, ok) and (np, op) not in TOGETHER and (op, np) not in TOGETHER:
            return True
    if ns and os_ and (ns, os_) in (never if never is not None else _never(nth)):
        return True
    # 2026-12-25 (seen: the old crop top came through the new dress): a dress has the trousers' wardrobe slot, but it is worn like a one-piece
    n1, o1 = (ONE_PIECE if x[1] == LEGS_SLOT and (x[2] in ONE_PLACES or not x[2] and one_piece(x[0])) else x[1] for x in (new, old))
    if n1 and o1 and (n1, o1) != (ns, os_) and (n1, o1) in (never if never is not None else _never(nth)):
        return True
    if any({np, op} == set(p) for p in PAIRS):
        return True
    if np == WHOLE and (op in WHOLE_TAKES or os_ in CLOTHES):
        return True
    if op == WHOLE and (np in WHOLE_TAKES or ns in CLOTHES):
        return True
    if animal_body(nk) and not ANIMAL.match(_model(ok)) or animal_body(ok) and not ANIMAL.match(_model(nk)):
        return True
    return False


def seats():
    """The rule as data for the page (/api/outfit_studio 'wear.seats'): page and engine can never differ."""
    places = {p: {'slot': v[0], 'part': v[1], 'head': p in HC.PLACES} for p, v in DR.PLACES.items()}
    return {'onePiece': {'slot': ONE_PIECE, 'of': LEGS_SLOT, 'places': list(ONE_PLACES)}, 'clothes': list(CLOTHES), 'accessories': list(ACCESSORIES), 'together': [list(x) for x in TOGETHER], 'pairs': [list(x) for x in PAIRS],
            'never': {n: sorted([list(x) for x in _never(n)]) for n in (0, 1)}, 'whole': {'place': WHOLE, 'takes': list(WHOLE_TAKES), 'clothes': True},
            'animal': {'place': ANIMAL_BODY, 'model': '^cr[a-z]_', 'takes': 'all'}, 'places': places, 'headPlaces': sorted(HC.PLACES),
            'most': MOST}


SEATS = None                                                # seats(), made at the first use (it reads outfit_catalog)


# ---------------------------------------------------------------- worn_fix
def better(kit, state):
    """(kit, state) of the better code worn_fix names for this one (wornfix_data.SWAP), only where the game's record has that state."""
    import wornfix_data as WF
    z = WF.SWAP.get(kit + state)
    if z and DR.has(z[:8]) and z[8:] in DR.states(z[:8]):
        return z[:8], z[8:]
    return kit, state


# ---------------------------------------------------------------- the split
def _barber_has(who, kit):
    try:
        from sgx164 import barber as BB
    except ImportError:                                     # pragma: no cover
        return None
    kind = BARBER_KIND.get(HC.place_of(who, kit))
    if not kind or kind not in BB.KINDS[who]:
        return None
    for o in BB.BY_ID[who][kind].values():
        if o.get('source') == 'barber' and kit in (o['id'], o.get('wears')):
            return kind, o['id']
    return None


def _cosmetic(who, kit):
    import cosmetics as CO
    it = SI.ITEMS.get(int(kit, 16)) or {}
    if it.get('s') not in SHOP_COSMETIC:
        return None
    r = CO._by()[who].get(kit)
    return r if r and r['ok'] else False


def split(raw, wearnow, parts=None, barber=None, cosmetics=None, npcwear=None, barber_ok=None, heads=None, looks=False, emptied=None):
    """-> {'wearNow', 'parts', 'barber', 'cosmetics', 'npcWear', 'from': {(who, id): writer}, 'swapped': [[who, asked, put]]}: the page's
    'wearNow' split over the writers (module text), merged into what the request has for them already (a place: the wearNow piece wins).
    raw: the save as the Prepare starts from it (read only). barber_ok(who) -> bool: this save's barber can write (app._barber_locked).
    heads: {inv: {head kit: look id}} (characters._HEADS). looks: the same Prepare puts a look on first (Character Swap): then a piece worn
    now is not taken as worn after it. emptied(who) -> the places a body emptied in this save, whose copies are kept (look_parts 'none-<place>'):
    they get back what was there, a wig or a moustache of a code too. AnyWearError on a piece that can go nowhere; nothing is written here."""
    import npcwear as NW
    import wear_now as W
    if not wearnow:
        return {'wearNow': None, 'parts': parts, 'barber': barber, 'cosmetics': cosmetics, 'npcWear': npcwear, 'from': {}, 'swapped': []}
    if not isinstance(wearnow, list) or not 1 <= len(wearnow) <= 2:
        raise AnyWearError('bad_request')
    parts = {w: dict(v) for w, v in (parts or {}).items()} if isinstance(parts, dict) else parts
    barber = {w: dict(v) for w, v in (barber or {}).items()} if isinstance(barber, dict) else barber
    cosmetics = {w: dict(v) for w, v in (cosmetics or {}).items()} if isinstance(cosmetics, dict) else cosmetics
    if parts is not None and not isinstance(parts, dict) or barber is not None and not isinstance(barber, dict) \
            or cosmetics is not None and not isinstance(cosmetics, dict):
        raise AnyWearError('bad_request')
    npc = list(npcwear or [])
    out_w, came, swapped, inside = [], {}, [], []
    worn_all = {x['inv']: x for x in W.read(raw)}
    for w in wearnow:
        inv = w.get('inv') if isinstance(w, dict) else None
        if type(inv) is not int or inv not in (0, 1) or set(w) - {'inv', 'on', 'off', 'only', 'stack', 'one', 'empty', 'suit'} or any(x.get('inv') == inv for x in out_w):
            raise AnyWearError('bad_request')
        who = WHO[inv]
        on, off, only, stack = w.get('on') or [], w.get('off') or [], w.get('only', False), w.get('stack') or []
        one, bald, suit = w.get('one', False), w.get('empty') or [], w.get('suit') or []
        if not isinstance(suit, list) or not all(isinstance(k, str) for k in suit):
            raise AnyWearError('bad_request', None, who)
        if not isinstance(on, list) or not isinstance(off, list) or not isinstance(stack, list) or type(only) is not bool or type(one) is not bool \
                or not isinstance(bald, list) or not all(isinstance(p, str) and p in MAY_EMPTY for p in bald) or len(set(bald)) != len(bald):
            raise AnyWearError('bad_request', None, who)
        if len(on) > MOST:
            raise AnyWearError('too_many', None, who)
        if not all(isinstance(x, (list, tuple)) and len(x) == 2 and all(isinstance(y, str) and HEX8.fullmatch(y) for y in x) for x in on) \
                or not all(isinstance(x, str) and HEX8.fullmatch(x) for x in off + stack):
            raise AnyWearError('bad_request', None, who)
        kits = [k for k, _ in on]
        if not (on or off or only or bald) or len(set(kits)) != len(kits) or set(kits) & set(off) or not set(stack) <= set(kits):
            raise AnyWearError('bad_request', None, who)
        now = worn_all.get(inv) or {}
        if now.get('problem') and on:
            raise AnyWearError(now['problem'], None, who)
        rows = {k: (sl, p) for k, _, sl, p in now.get('all') or []}
        ask = W.ask(raw, inv, [(k, st) for k, st in on], exact=True) or {}
        shop_on, npc_on, head_on, seats_new, stay = [], [], [], [], []
        kept_as = __import__('allparts').kept_as(inv, on) if one else {}               # (2026-12-24 a person's teeth ... that are the own ones: no place of the ten for them)
        for k, st in on:
            k2, st2 = kept_as.get((k, st)) or better(k, st)
            if (k2, st2) != (k, st) and (k, st) not in kept_as:
                swapped.append([who, k + st, k2 + st2])
            p = place(k2) or HC.place_of(who, k2) or listed(k2, st2)
            sl = slot(k2, (rows.get(k2) or (None,))[0])
            if p in HC.PLACES or _cosmetic(who, k2):          # (a shop's grillz or polish goes to cosmetics, wherever its place)
                head_on.append((k, k2, st2, p or NAILS if (SI.ITEMS.get(int(k2, 16)) or {}).get('s') == '908ce235' else p))
                continue
            if not looks and any(x[0] == k2 and x[1] == st2 for x in now.get('all') or []):
                came[(who, k)] = 'worn'                           # (on already, in this way: nothing to do, the same request changes nothing)
                stay.append(k2)                                   # ("only these" had taken it off: a pasted outfit came without the T-shirt that was on)
                continue
            st_shop, why = ask.get(k2, (None, 'npc_only')) if k2 == k else (W.ask(raw, inv, [(k2, st2)], exact=True) or {}).get(k2, (None, 'npc_only'))
            if why is None and st_shop == st2 and k2 not in __import__('npcwear').PIECES:
                shop_on.append((k2, st2))
                came[(who, k)] = 'wearNow'
            elif why in (None, *BY_RECORD) and (NW.piece(k2) or {}).get('states') and st2 in NW.piece(k2)['states']:
                npc_on.append({'inv': inv, 'kit': k2, 'state': st2, 'any': True, **({'stack': True} if k in stack else {})})
                came[(who, k)] = 'npcWear'
            elif why in ('unknown_state', 'bad_state') and way(inv, k, st) == 'shop' and ((W.ask(raw, inv, [(k2, None)]) or {}).get(k2) or (None, why))[1] is None:
                st3 = W.ask(raw, inv, [(k2, None)])[k2][0]        # (2026-12-24 no dead end: the shops' own way of this piece, but this save shows it worn in
                shop_on.append((k2, st3))                         # another one, an open polo shirt: the way the save knows; 0 to 11 pieces a save)
                swapped.append([who, k + st, k2 + st3])
                came[(who, k)] = 'wearNow'
            elif why and why not in ('npc_only',):
                raise AnyWearError(why, k, who, sl or None)     # (the shops' safety words: a story piece, a hideout watch ... never by the record)
            else:
                raise AnyWearError('no_data', k, who, sl or None)
            seats_new.append((k2, sl, p, k in stack, k))
        # the head parts: barber, cosmetics, else look_parts' code entry (checked here: a refusal names the card)
        by_barber = {}
        for k, k2, st2, p in head_on:
            b = _barber_has(who, k2) if (barber_ok is None or barber_ok(who)) and st2 == BASE and not one else None      # (a person's: after the head)
            c = _cosmetic(who, k2)
            if b:
                if barber is None:
                    barber = {}
                barber.setdefault(who, {})[b[0]] = b[1]
                came[(who, k)] = 'barber'
                by_barber[b[0]] = (k, k2, st2)
            elif c:
                if cosmetics is None:
                    cosmetics = {}
                cw = cosmetics.setdefault(who, {})
                cw['on'] = [x for x in cw.get('on') or [] if x != k2] + [k2]
                came[(who, k)] = 'cosmetics'
                if c.get('kind') == 'nails' and NAILS in _foreign(raw, who):     # the shop's polish takes long nails of a code off
                    if parts is None:
                        parts = {}
                    pw = parts.setdefault(who, {})
                    if {'place': NAILS} not in (pw.get('off') or []):
                        pw['off'] = list(pw.get('off') or []) + [{'place': NAILS}]
            else:
                try:
                    HC.make(who, k2, st2, True, (heads or {}).get(inv))
                except HC.CodeError as e:
                    raise AnyWearError(e.code if e.code != 'shop_piece' or c is not False else 'not_offered', k, who, None)
                if parts is None:
                    parts = {}
                pw = parts.setdefault(who, {})
                keep = [x for x in pw.get('on') or [] if not (isinstance(x, dict) and 'kit' in x and HC.place_of(who, x['kit']) == p)]
                pw['on'] = keep + [{'kit': k2, 'state': st2}]
                came[(who, k)] = 'parts'
                if p == NAILS:                                    # long nails take the shop's nail polish off (app._nails_clash: never both)
                    for c0 in _cos_worn(raw, who, 'nails'):
                        cosmetics = cosmetics or {}
                        cw = cosmetics.setdefault(who, {})
                        if c0 not in (cw.get('on') or []):
                            cw['off'] = [x for x in cw.get('off') or [] if x != c0] + [c0]
            seats_new.append((k2, '', p, False, k))
        # 2026-12-25 (random looks: a beard of the barber and somebody's moustache in one go, "the Hair editor changes the same thing in this upload", and
        # "Send to PS5" stopped): the barber's own pick goes in as a part too, beside the other part of the same request
        if by_barber and (parts or {}).get(who):
            import look_parts as LP
            taken = {x for y in parts[who].get('on') or [] for x in CLASH.get(LP.clash_kind(who, y), ())}
            for kind, (k, k2, st2) in by_barber.items():
                if kind not in taken:
                    continue
                try:
                    HC.make(who, k2, st2, True)
                except HC.CodeError:
                    continue                                      # (no record of the shop's own: the refusal names it, as before)
                pw, p = parts[who], place(k2) or HC.place_of(who, k2)
                pw['on'] = [x for x in pw.get('on') or [] if not (isinstance(x, dict) and 'kit' in x and HC.place_of(who, x['kit']) == p)] + [{'kit': k2, 'state': st2}]
                barber[who].pop(kind, None)
                came[(who, k)] = 'parts'
            if not barber[who]:
                del barber[who]
                barber = barber or None
        # what the new pieces take off (THE SEATS): the pieces worn now, and an earlier piece of this request
        never, offs, keeps, loose = _never(inv), [], set(), []
        worn = [(k, sl or suit_slot(k, p or ''), p or '') for k, _, sl, p in now.get('all') or []]
        for i, (k, sl, p, stk, asked) in enumerate(seats_new):
            for k0, sl0, p0, _, asked0 in seats_new[:i]:
                if p in HC.PLACES or p0 in HC.PLACES or animal_body(k) and ANIMAL.match(_model(k0)) or animal_body(k0) and ANIMAL.match(_model(k)):
                    continue              # (a head part and a body go on together: the page sends a whole body's or an animal's own pieces)
                pair = {k, k0} if sl and sl == sl0 else set()     # (2026-12-25 both new, two places of one wardrobe slot: a cap and a bandana, a watch and a bangle,
                # 2026-12-25 (the owner: "when someone choose the outfit, it have to come to the outfit itself"): so do the pieces of a whole outfit ('only'): the game's
                # own people wear overalls over a T-shirt, a skirt over tights, a sports bra under a shirt; 5 of 100 outfits were refused (slot_twice). What the
                # user mixes is sorted out on the page before (the same rule, look-wear.js hits)
                if p0 == WHOLE and p in WHOLE_TAKES or one or only or asked in suit and asked0 in suit:              # by the shops' way: wear_now is told that they
                    keeps |= pair or ({k, k0} if hits(inv, (k, sl, p), (k0, sl0, p0), stk, never) else set())        # go together; it said slot_twice)
                    continue              # (a whole body's own pieces, its 'mate', come right behind it: Kent Paul's retro hair; one person's own pieces)
                if hits(inv, (k, sl, p), (k0, sl0, p0), stk, never):
                    raise AnyWearError('slot_twice', asked, who, sl or None)
                keeps |= pair
            for k0, sl0, p0 in worn:
                if k0 == k:
                    continue
                if hits(inv, (k, sl, p), (k0, sl0, p0), stk, never):
                    if _look_own(raw, inv, k0):
                        continue                                  # (2026-12-25 a piece of the look that is on, Raul's own bandana: it can't come off here; the new one goes
                    offs.append(k0)                               # over it. It was refused, look_piece, and "Send to PS5" stopped)
                elif sl and sl == sl0:
                    keeps.add(k0)                                 # the seats keep it, though it shares the wardrobe slot
        # THE BODY'S HEAD PLACES (module text): a whole body or a full animal empties every head place that has no code of its own in this
        # request (look_parts 'off' {'place', 'none'}); one leaving gives the own pieces (or the copy) back at every place that is empty now
        heads_off, empty, back = [], [], []
        bodies = [x for x in seats_new if x[2] == WHOLE or animal_body(x[0])]
        mine = {x[2] for x in seats_new if x[2] in HC.PLACES}
        if bodies:
            empty = [p for p in EMPTY if p not in mine]
            for k, _, p, _, asked in bodies:
                if p == WHOLE and HC.HEAD not in mine:
                    inside.append([who, asked, (AP_piece(k) or {}).get('name') or k])
        else:
            gone = [k0 for k0, _, p0 in worn if (p0 == WHOLE or animal_body(k0)) and (k0 in offs or k0 in off)]
            face = HC.HEAD in mine or any((place(k) or HC.place_of(who, k)) == HC.HEAD for k in off)      # (a person's face comes or goes: what another left empty)
            if gone or face and not looks:
                codes = _codes(raw, who)
                was = emptied(who) if emptied else ()
                back = [p for p in EMPTY if (codes.get(p) == [] or codes.get(p) is None and p in was) and p not in mine and p not in bald]
                # (2026-12-25 the very face that is on already is no new one: the clean chin it came with stays. The own beard and lashes came back on Bones' face with
                # every second change)
                face_on = (codes.get(HC.HEAD) or [''])[0]                              # (somebody else's; the own face asked again gives back what is missing, as before)
                if not gone and face_on and not HC.own(who, face_on) and face_on in {x[0] for x in seats_new if x[2] == HC.HEAD}:
                    back = []
            empty = [p for p in bald if p not in mine]
        if not bodies and any(p == '37ffddaf' for _, _, p, _, _ in seats_new):
            heads_off = [p for p in _foreign(raw, who) if p == '864b03ae']
        # 'off' asked: by the writer that holds the kit
        for k in off:
            p = place(k) or HC.place_of(who, k)
            c = _cosmetic(who, k)
            if p in HC.PLACES and p not in (HC.HEAD, HC.EYES) and _look_own(raw, inv, k):      # 2026-12-24: one piece of somebody who is on (the hair,
                parts = parts or {}                               # the beard ...): the character's own one comes there (it was refused: a dead end)
                pw = parts.setdefault(who, {})
                pw['off'] = [x for x in pw.get('off') or [] if not (isinstance(x, dict) and x.get('kit') == k)] + [{'kit': k, 'own': True}]
                came[(who, k)] = 'off'
                continue
            if k in rows or _look_own(raw, inv, k):
                offs.append(k)                                    # (a look's own face: wear_now says look_piece; Character Swap takes it off)
                if k in rows and p not in HC.PLACES and DR.has(k) and not _look_own(raw, inv, k):
                    loose.append(k)                               # (2026-12-25 a piece nobody has a place of went on and could never come off, look_piece: found by test_every_piece)
            elif p in HC.PLACES or c:
                if c and _cos_on(raw, who, k):
                    cosmetics = cosmetics or {}
                    cw = cosmetics.setdefault(who, {})
                    cw['off'] = [x for x in cw.get('off') or [] if x != k] + [k]
                elif _head_on(raw, who, k):
                    parts = parts or {}
                    pw = parts.setdefault(who, {})
                    pw['off'] = [x for x in pw.get('off') or [] if x != {'kit': k}] + [{'kit': k}]
                came[(who, k)] = 'off'
        if one and not looks:                                     # (a whole person: a code of somebody else at a place this one does not name goes)
            on_now = _codes(raw, who)
            alien = [p for p in _foreign(raw, who) if p not in mine and p not in bald and p not in back and p not in (HC.HEAD, HC.EYES)
                     and not HC.own(who, (on_now.get(p) or ['']) [0])]
            if alien:
                parts = parts or {}
                pw = parts.setdefault(who, {})
                pw['off'] = [x for x in pw.get('off') or [] if x not in [{'place': p} for p in alien]] + [{'place': p} for p in alien]
        if empty or back:
            parts = parts or {}
            pw = parts.setdefault(who, {})
            pw['off'] = [x for x in pw.get('off') or [] if not (isinstance(x, dict) and x.get('kit') and HC.place_of(who, x['kit']) in empty)
                         and not (isinstance(x, dict) and x.get('place') in empty + back)] \
                + [{'place': p, 'none': True} for p in empty] + [{'place': p} for p in back]
            if not pw['off']:
                del pw['off']
        for p in heads_off:
            parts = parts or {}
            pw = parts.setdefault(who, {})
            if any(isinstance(x, dict) and x.get('kit') and HC.place_of(who, x['kit']) == p for x in pw.get('off') or []):
                continue                                          # (the page named that code itself)
            if {'place': p} not in (pw.get('off') or []):
                pw['off'] = list(pw.get('off') or []) + [{'place': p}]
        offs = [k for k in dict.fromkeys(offs) if k not in {x for x, _ in shop_on}]
        keeps -= set(offs)
        cover = {x['kit'] and slot(x['kit']) for x in npc_on} - {''} | ({'1023711e'} if bodies else set())           # (a body covers like a one-piece)
        if any(one_piece(k) for k in [x['kit'] for x in npc_on] + [k for k, _ in shop_on]):                          # (and so does a dress: the list's sit at the legs' place;
            cover.add('1023711e')                                                                                  # 2026-12-24: 100 women in one were refused, nothing_left)
        if only:
            # 2026-12-24 somebody whose trousers (or top) nobody has the data of, 17 of the men (Kent Paul, Francisco): the own ones stay on under the rest
            # (2026-12-25: for every outfit, not only a whole person: a helmet, gloves and boots alone said "Something has to stay on")
            got = cover | {slot(k) for k, _ in shop_on}
            for need, ok in ((W.LEGS, got & W.LEGS), (W.CHEST, inv or got & W.CHEST)):
                for x in () if ok else now.get('on') or ():
                    at = x[2] or slot(x[0])                       # (swim briefs no wardrobe knows the place of: the list's)
                    if at in need and x[0] not in stay and x[0] not in off:
                        stay.append(x[0])
                        cover |= {at} - {x[2]}
        cover = sorted(cover)
        settle = bool(npc_on) and now.get('from') not in (None, 'worn')   # (npcwear writes on 9d26590d: wear_now takes the outfit worn there first)
        if shop_on or offs or only or settle:
            out_w.append(dict({'inv': inv, 'on': [list(x) for x in shop_on], 'off': offs, 'only': only}, **({'auto': True} if only else {}), **({'settle': True} if settle else {}),
                              **({'keep': sorted(keeps)} if keeps else {}), **({'loose': loose} if loose else {}), **({'stay': sorted(stay)} if stay and only else {}), **({'cover': cover} if cover or only else {})))
        npc += npc_on
    return {'wearNow': out_w or None, 'parts': parts, 'barber': barber, 'cosmetics': cosmetics, 'npcWear': npc or None, 'from': came,
            'swapped': swapped, 'inside': inside}


def AP_piece(kit):
    import allparts as AP
    return AP.piece(kit)


def _codes(raw, who):
    """look_parts.read's 'codes' of the character: {place: [kit, state] | [] (empty on purpose) | None}; {} when it can't be read."""
    try:
        import look_parts as LP
        return next((c.get('codes') or {}) for c in LP.read(raw)['characters'] if c['who'] == who)
    except Exception:  # noqa: BLE001 - read only
        return {}


_LOOKS = {}                                                 # {(the save, who): the own pieces of the look on now}, the last few


def _look_own(raw, inv, kit):
    """The kit is one of the own pieces of the Character Swap look on now (its face, hair or body, characters._preset): it is not taken off
    here (wear_now refuses it: look_piece; use Character Swap). A code put on by look_parts is no look's own (it comes off)."""
    key = (hash(raw), len(raw), inv)
    if key not in _LOOKS:
        try:
            import characters as C
            now = next((x.get('now') for x in C.read(raw) if x['inv'] == inv), None)
            p = {} if now in (None, 'own', 'mixed') else C._preset(inv, now)
            got = frozenset(k for g in ('face', 'hair', 'body') for k, _ in p.get(g) or ())
        except Exception:  # noqa: BLE001
            got = frozenset()
        while len(_LOOKS) > 7:
            _LOOKS.pop(next(iter(_LOOKS)), None)
        _LOOKS[key] = got
    return kit in _LOOKS[key]


def _wn_state(raw, inv):
    import npcwear as NW
    _, secs, _, _, _, ia, ii = NW._sections(raw)
    return secs[ia], NW._state(secs[ia], secs[ii], inv), inv


def _foreign(raw, who):
    """The head places where a code that is not the player's own is on now (headcodes.codes of the look records, read only)."""
    try:
        import look_parts as LP
        from sgx import charlooksdata as CD
        _, t = LP._texts(raw)
        s = LP._state(t, who)
        got = HC.codes(who, s['recs'], s['st']['kits'][1] if s['st']['kits'] else None)
        return [p for p, x in got.items() if x and x[0] not in CD.OWN[who]]
    except Exception:  # noqa: BLE001 - read only: a save look_parts can't read gets no such 'off' (look_parts says why itself)
        return []


def _head_on(raw, who, kit):
    try:
        import look_parts as LP
        _, t = LP._texts(raw)
        s = LP._state(t, who)
        base = LP._base_of(s)
        return any(k == kit for k, _ in list(base) + list(s['st']['kits'][1] or []))
    except Exception:  # noqa: BLE001
        return False


def _cos_worn(raw, who, kind=None):
    """[id] of the shop's cosmetics worn now (cosmetics.view 'have'), of one kind ('nails') or all."""
    try:
        import cosmetics as CO
        have = ((CO.view(raw).get('characters') or {}).get(who) or {}).get('have', {})
        kinds = {r['id']: r['kind'] for r in CO.offer()[who]}
        return [k for k, v in have.items() if v.get('worn') and (kind is None or kinds.get(k) == kind)]
    except Exception:  # noqa: BLE001 - read only: cosmetics says what is wrong itself
        return []


def _cos_on(raw, who, kit):
    return kit in _cos_worn(raw, who)


def way(n, it, st, cat=None):
    """Without a save: the writer a version of the big list goes to for character n ('parts', 'barber', 'cosmetics', 'npc', 'shop'), or why it goes
    nowhere there ('parts:<why>', 'shop:<why>', 'no_data'). cat: its place in the list, when the caller knows it."""
    import wear_now as W
    who = WHO[n]
    k2, st2 = better(it, st)
    if (place(k2) or (_list_place(it, st) if cat is None else cat)) in HC.PLACES:
        if _barber_has(who, k2) and st2 == BASE:
            return 'barber'
        if _cosmetic(who, k2):
            return 'cosmetics'
        try:
            HC.make(who, k2, st2, True)
            return 'parts'
        except HC.CodeError as e:
            return 'parts:' + e.code
    if DR.has(k2) and st2 in DR.states(k2):
        # (2026-12-24 a story piece, one that hides an outfit when it is not owned ...: refused by name with a record too (split, BY_RECORD): 205
        # ways of 45 pieces were offered and refused in a save without them, and a person in such socks was refused whole)
        x = W.alone(n).get(k2)
        if not x:                                      # (2026-12-25 four pieces of Lucia's shop and two of Jason's: the PS5 deletes them at the next load, as split says; and
            #                                            what never showed on a PS5 (the orange mascot suit, its tail), also for the other body)
            x = (st2, W._why_not(n, W._empty(n), W._shop(n), (), k2, st2))
        return 'npc' if not x or x[1] is None or x[1] in BY_RECORD else 'shop:' + x[1]
    if int(k2, 16) in W._shop(n) or int(k2, 16) in SI.ITEMS:
        x = W.alone(n).get(k2)
        why = x[1] if x else 'not_shown'
        # (2026-12-24 NO DEAD ENDS, found by pressing the first card of every place in the real page: Lucia's hoodie 2f617c6d in way a03cdd16 was
        # 'shop' here and refused by the Prepare: the shop takes only its own ways of wearing a piece, wear_now.way_of; 72 of 72 such tried in 3
        # saves were refused, unknown_state or bad_state)
        if why is None and st2 != x[0] and W.way_of(n, k2, st2) != st2:
            why = 'unknown_state'
        return 'shop' if why is None else 'shop:' + why
    # 2026-12-25 (the owner, about the clothes of the site he knows: "add them"): what other characters wear and npcwear has the drawing data of goes on the body it is made for
    if st2 in _npc_pieces(n).get(k2, ()):
        return 'npc'
    return 'shop:wrong_body' if k2 in _npc_pieces(1 - n) else 'no_data'


_NPCW = {}


def _npc_pieces(n):
    """{piece: its ways of being worn} of the clothes of other characters that npcwear can put on character n (npcwear.offers)"""
    if n not in _NPCW:
        import npcwear as NW
        _NPCW[n] = {p['kit']: frozenset([p['base'], *(p.get('states') or ())]) for p in NW.offers()['characters'][WHO[n]]}
    return _NPCW[n]


def _list_place(it, st):
    import allparts as AP
    x = AP.piece(it, st)
    return x['cat'] if x else ''


def goes(how):
    """way()'s answer names a writer"""
    return ':' not in how and how != 'no_data'


def check_list():
    """Without a save: every version of every card of the big list and the writer it goes to (way()), counted: {writer: n}, [(id, state, who, why)]
    of those that go nowhere for any body the card is for (a card of both bodies counts once, by the first body it goes on)."""
    import allparts as AP
    out, bad = {}, []
    for it, vs in AP._rows().items():
        for st, _, _ in vs:
            x = AP.piece(it, st)
            tried = []
            for n in ([x['who']] if x['who'] is not None else [0, 1]):
                tried.append((WHO[n], way(n, it, st)))
                if goes(tried[-1][1]):
                    break
            who, how = next(((w, h) for w, h in tried if goes(h)), tried[-1])
            out[how] = out.get(how, 0) + 1
            if not goes(how):
                bad.append((it, st, who, how))
    return out, bad


# ---------------------------------------------------------------- what the page leaves out
def closed():
    """2026-12-24 NO DEAD ENDS: [rows for Lucia, rows for Jason], a row [card, version, ...]: the versions of the big list no writer puts on for this
    character while the save does not have the piece already (a mission's own, a hideout's watch, what only the shops of the other body sell, a face of
    the other body); [card] alone: all of them. tools/gen_allparts.py keeps it in the list (CLOSED): the page leaves these cards and versions out."""
    import allparts_data as D
    out = []
    for n in (0, 1):
        rows, had = [], {}
        for i, c in enumerate(D.CARDS):
            v, bad = c[8], []
            for k in range(0, len(v), 6):
                key = ('%08x' % v[k], D.STATES[v[k + 1]], D.PLACES[c[0]][3][c[1]])
                if key not in had:
                    had[key] = goes(way(n, *key[:2], key[2]))
                if not had[key]:
                    bad.append(k // 6)
            if bad:
                rows.append([i] if len(bad) * 6 == len(v) else [i, *bad])
        out.append(rows)
    return out


def _closed_codes(n):
    """{item: [state, ...]} of closed()'s rows for character n, from the list the page has"""
    if n not in _CLOSED:
        import allparts_data as D
        out = {}
        for i, *ks in (D.CLOSED[n] if len(D.CLOSED) == 2 else ()):
            v = D.CARDS[i][8]
            for k in ks or range(len(v) // 6):
                L = out.setdefault('%08x' % v[k * 6], [])
                st = D.STATES[v[k * 6 + 1]]
                if st not in L:
                    L.append(st)
        _CLOSED[n] = out
    return _CLOSED[n]


_CLOSED = {}


def opens(b, n):
    """[item + state]: the versions closed() names that THIS save takes all the same for character n, because its wardrobe has the piece (read only)."""
    import npcwear as NW
    import wear_now as W
    codes = _closed_codes(n)
    try:
        _, secs, _, _, _, ia, ii = NW._sections(b)
        s = NW._state(secs[ia], secs[ii], n)
    except (NW.NpcWearError, KeyError, IndexError, TypeError, ValueError, AttributeError):
        return []
    have = {x['item'] for x in s['closet']['rows'] if x['where'] == 'wardrobe'}
    mine = [k for k in codes if int(k, 16) in have or k in have]
    out = []
    for j in range(max((len(codes[k]) for k in mine), default=0)):
        ask = [(k, codes[k][j]) for k in mine if j < len(codes[k])]
        got = W.ask(b, n, ask, exact=True)
        out += [k + st for k, st in ask if got.get(k, (None, 'none'))[1] is None and got[k][0] == st]
    return out
