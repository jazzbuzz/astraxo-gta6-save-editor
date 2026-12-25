# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these lines and every other credit in this file.
"""ANY CODE OF THE HEAD (Trial, 2026-12-24; the owner: "I want all the pieces to work"). Every face, eyes, hair, wig, beard, brow, lash,
tooth, grill, make-up, colour and nail code of the game's list goes on Lucia or Jason as ONE piece of its place, through look_parts.apply
(choice entries {'kit', 'state'}; the id of such an entry is 'k-<kit>-<state>'). This module says WHERE a code goes and HOW; look_parts.py
writes it, keeps its copy and takes it off. Astra XO by JazzBuzz, GPL-3.0.

Based on Save Garage by NotHGM (https://github.com/NotHGM/save-garage), 1.68.0: the way one code is written is his "Custom hash"
(charlookshash.py: _put, apply): in every look record with a head in the place of the kit it replaces (else after the last kit of its group;
a record without a kit of the group gets none), in the outfit the character wears (9d26590d) in the same place (else at the end) with its
drawing record, both outfit pointers on that outfit. A kit of the player's own is not worn there (it only takes out what it replaces); a
skin or hair colour stays in the look records. His versions ('state'): only a state the kit's own drawing record lists.

HOW THE GAME HOLDS EACH PLACE (measured 2026-12-24 over the 464 different real saves on this PC, 926 characters, read only; E/scan_places.py):
  place      what            look records 3db5f65a.. (one per record)         worn record 9d26590d           drawing record
  378ad10c   head            every record, 1, base state                       only with another person's     yes then (12, 14)
                                                                                face on (53 of 926)
  ea24b45e   eyes            the same, always beside the head                  the same                       yes then (13, 15)
  864b03ae   hair            656 records (look:2 three times: the Barber's      17                             with another's (14, 33, 25)
                             second piece, game_face.SECOND)
  50fa3613   wig             none in any save (6 codes; worn WITH the hair)
  44d2709f   beard           992 (Jason; the own and the barber's: no record)   3 (other people's)            other people's only
  1a19ee85 f693cf81 129c4311 moustache, chops, stubble: look records only (8 and 33), never worn, never a record
  7c50ad43   brows           every record; 0242a48f (brows2) 69 Lucia records: dc1fc815, a kit of the shop make-up Sultry Grunge
  83a664e7   lashes          every record; 637bc818 (lashes2) 9 records (shop make-up kits)
  96edae5c   teeth           every record, the own teeth, never a drawing record (27 worn records of an old swap without one)
  f87ba513   eye covers      every record, the own ones, the same
  9f7ce58f d45cc3ce 424f80a0 8cbffd53  lipstick, make-up, eyeliner, eyeshadow: look records (look:2 up to 11 times) and, with another's face,
                             the worn record with their drawing records (past entry 15)
  83bc550a bc5d1108  hair and brow colour: every record (Lucia two brow colours in 44: her strand colour), the worn record 5 and 31 times
  b7f3eca1   long nails      the worn record only (17), with a record in 9
  c9469a2b   toe nails       Lucia's look records (1,033), never worn with a record
  b1b19590   grills          none in any save (the shop's go in the look records, cosmetics.py)
  3817131d 44925bfd  torso and arms, legs and feet (the body's skin; asked 2026-12-24): EVERY look record holds exactly one of each (2,069;
                             twice in 3), the player's own without a drawing record (Lucia 492eee75/07d27af3 in 940, her 6675a3a8/06bed6f8
                             in 64; Jason b9bab173/25789079 in 1,015); another person's in 77 look records, 65 of them with its record in
                             the cache (places 12-17), and then in the worn record too (17 of 19 with the record). Our looks with a body
                             (cast, people, own-body) write theirs the same way (worn 301 times, every one with its record). So the same way
                             as a head: in place of the own one, worn, with its record; Take off gives the own one (or the copy).
  775184b7 a228cc57 904bb7ce 13cf4b00  chest, body, leg and armpit hair (asked 2026-12-24; 462 different saves): the player's own stands in EVERY
                             look record as a brow does, under any head and any body of a look (Lucia 1058a252 in 1,006 of 1,006; Jason's
                             leg hair c8c73da0 in 1,022 of 1,022, his chest hair b2024167 in 870 of them), never in the outfit worn and
                             never with a drawing record; the game's people carry theirs in the outfit they wear, with its record. So the
                             same way as torso and legs. No save holds armpit hair on Lucia or Jason.
So each code goes as the look writer wears another person's piece of that place: look records + worn record + drawing record ('look'),
hair and brow colours in the look records only ('records'), long nails in the worn record only ('worn'). ONE piece per place: a code takes
the place of every kit of its place (so a second brow colour or a make-up's second lipstick goes with it).

THE BODY: the drawing record's gender tag ($0x3a57a0fc: 'male' 1c2b2213 and the builds mo/mb, 'female' 6d155a1b and fo/fb; 3a0eb4fd is
both). Only what is surely the other body's is refused (other_body): a record without a tag goes on both (the list shows what fits).

A HEAD: the head and its own eyes (EYES: the game's list gives each head its eyes; 1,727 of 1,757). A head of one of our looks (characters'
_HEADS) goes on the way our tested "only the face" puts it (characters._put_on with take face: head, eyes, brows, lashes, beard, make-up,
skin tone of that person). Another person's face makes the player's shop make-up go (game_face.py: the owner's PS5); its marks come back
with the own head.

EMPTY (2026-12-24, for a whole body or a full animal that brings its own head: the game's people with such a body wear nothing else on the
head): an 'off' entry {'place', 'none': True} takes every kit of that place out of the look records and the worn record and puts nothing in;
the normal {'place'} later gives the own piece back (the copy, else the own kit after the place's group). NOT for the head and the eyes
(face_needed): the base look record holds a head and eyes in every one of the 926 characters of the 464 saves on this PC, and our readers
and writers find a look record by its head or eyes (charlooks.records, the Characters page: 'layout' without a head, Save Garage's writer:
no_look): emptied, the save could no longer be read or put back by the editor. Teeth, eye covers, torso and legs were never seen empty
in a game-written save (they stand in every look record): an empty one is not known to the game, a Trial. What was NOT there when the
places were emptied (a shaved Jason's beard, the chest hair one Jason in seven has not) has no copy beside the others' copies: giving the
places back leaves it empty (look_parts._apply), so nobody grows a beard by trying a demon on.

READING the save with such a piece: our readers know a kit by its role (charlooks.ROLES); a record whose head no reader knows is no face
to them (records(), the Characters page's 'layout'). register() gives the heads, eyes, hair, brows, beards, lashes, teeth, eye covers,
colours and make-up of the drawing records that no list of ours names (no look of ours has them) the role of their place, once."""
import re
import threading

import drawings as D
import inks
import headcodes_data as HD
from sgx import charlooksdata as CD, items
from sgx164 import charlooks as CL

BASE = CL.BASE
HEX8 = re.compile(r'^[0-9a-f]{8}$')
# place -> (name, group of the look records, how, what "Take off" gives back: 'own' the own kit of that place, 'hair' the own hair, '' nothing)
PLACES = {
    '378ad10c': ('head', 'face', 'look', 'own'), 'ea24b45e': ('eyes', 'face', 'look', 'own'),
    '864b03ae': ('hair', 'hair', 'look', 'hair'), '50fa3613': ('wig', 'hair', 'look', ''),
    '44d2709f': ('beard', 'face', 'look', ''), '1a19ee85': ('moustache', 'face', 'look', ''), 'f693cf81': ('chops', 'face', 'look', ''),
    '129c4311': ('stubble', 'face', 'look', ''),
    '7c50ad43': ('brows', 'face', 'look', 'own'), '0242a48f': ('brows2', 'face', 'look', 'own'),
    '83a664e7': ('lashes', 'face', 'look', 'own'), '637bc818': ('lashes2', 'face', 'look', 'own'),
    '96edae5c': ('teeth', 'face', 'look', 'own'), 'b1b19590': ('grills', 'face', 'look', ''), 'f87ba513': ('eyecovers', 'face', 'look', 'own'),
    '9f7ce58f': ('lipstick', 'face', 'look', ''), 'd45cc3ce': ('makeup', 'face', 'look', ''), '424f80a0': ('eyeliner', 'face', 'look', ''),
    '8cbffd53': ('eyeshadow', 'face', 'look', ''),
    '83bc550a': ('haircolour', 'hair', 'records', 'own'), 'bc5d1108': ('browcolour', 'hair', 'records', 'own'),
    'b7f3eca1': ('nails', 'body', 'worn', ''), 'c9469a2b': ('toenails', 'body', 'look', 'own'),
    '3817131d': ('torso', 'body', 'look', 'own'), '44925bfd': ('legs', 'body', 'look', 'own'),
    '775184b7': ('chesthair', 'body', 'look', 'own'), 'a228cc57': ('bodyhair', 'body', 'look', 'own'),
    '904bb7ce': ('leghair', 'body', 'look', 'own'), '13cf4b00': ('armpithair', 'body', 'look', 'own')}
# 2026-12-24 (the owner: "check tattoos ... you can press X and remove them all and add new ones"): the places of the tattoos the game's people wear (inks.py:
# left sleeve, right forearm, chest, neck ...). None is the character's own, so nothing comes back when one goes; the parlours' tattoos have no place here
INK = {p: ('ink:' + p, 'body', 'look', '') for p in inks.places()}
PLACES.update(INK)
BY_NAME = {v[0]: k for k, v in PLACES.items()}
HEAD, EYES, HAIR = '378ad10c', 'ea24b45e', '864b03ae'
BEARDS = ('44d2709f', '1a19ee85', 'f693cf81', '129c4311')
SKIN = '2b7f9bc8'                                           # the skin tone: "only the face" brings the person's, Take off gives the own
# the place a role says, for kits whose record names none (the player's own, older lists)
_ROLE_PLACE = {'head': HEAD, 'eyes': EYES, 'teeth': '96edae5c', 'eyecaps': 'f87ba513', 'lashes': '83a664e7', 'complexion': SKIN}
# the role register() gives a kit of a place (module text, READING); none for wigs, grills, nails and body hair (no group of the look writer has
# them: a look of Character Swap leaves the body hair as it is, as it leaves the player's own)
_PLACE_ROLE = {HEAD: 'head', EYES: 'eyes', HAIR: 'hair', '7c50ad43': 'brows', '0242a48f': 'brows', '83a664e7': 'lashes', '637bc818': 'lashes',
               '96edae5c': 'teeth', 'f87ba513': 'eyecaps', '83bc550a': 'haircolour', 'bc5d1108': 'haircolour',
               '9f7ce58f': 'overlay', 'd45cc3ce': 'overlay', '424f80a0': 'overlay', '8cbffd53': 'overlay', **{p: 'brows' for p in BEARDS},
               '3817131d': 'hands', '44925bfd': 'feet'}
# the own kits of a place that the own look of the game holds and no list of ours names (the own look records of the saves on this PC, of
# 458 Jason and 431 Lucia: Jason's lashes in all 458, Lucia's toe nails in 383; body hair: module text): what "Take off" gives back there
# without a copy, and own pieces like those of CD.OWN: never worn with a record (own())
OWN_MORE = {('jason', '83a664e7'): '5d08bce5', ('lucia', 'c9469a2b'): '70dae552', ('lucia', 'a228cc57'): '1058a252',
            ('jason', '904bb7ce'): 'c8c73da0', ('jason', '775184b7'): 'b2024167'}
SHOP_SLOTS = ('6c67c3c3', '908ce235', '6d815602')           # grillz, nail polish, toenail polish: cosmetics.py's
GENDER = '3a57a0fc'
FEMALE = frozenset({'6d155a1b', '5c0bdd1f', '581034ce'})
MALE = frozenset({'1c2b2213', '69bf94f9', 'ec8426cf'})
TAG = re.compile(rb'\{"\$key":"0x3a57a0fc","\$0x063fa3f2":\{"\$data":"0x([0-9a-f]{8})"\}\}')
STATE = re.compile(rb'\{"\$0x3eaddcd7":\{"\$data":"0x([0-9a-f]{8})"\}')
WHO = CL.WHO
_LOCK = threading.RLock()


class CodeError(Exception):
    def __init__(self, code, detail=None):
        super().__init__(code)
        self.code, self.detail = code, detail


# ---------------------------------------------------------------- what a kit is
def place_of(who, kit):
    """The place of a kit (8 hex), '' when nothing says it: its drawing record, our list (PLACE), its role."""
    p = D.place(kit) or HD.PLACE.get(kit, '') or inks.place(kit)
    if p:
        return p
    r = CD.OWN[who].get(kit) or CL.ROLES.get(kit)
    if r == 'brows':
        if who == 'jason' and (CL._bkind(who, kit) == 'beard' or int(kit, 16) in CL._BEARD):
            return '44d2709f'
        return '7c50ad43'
    if r == 'hair' or r is None and CL.is_style_kit(who, kit):
        return HAIR
    return _ROLE_PLACE.get(r, '')


def same(who, kit, place):
    """A kit of a record is of this place (what a code of it takes the place of)."""
    p = place_of(who, kit)
    if p == place:
        return True
    return place == HAIR and not p and CL.is_style_kit(who, kit)


def own(who, kit):
    """The kit is the player's own piece: the game holds it in the look records without a drawing record in the outfit worn."""
    return kit in CD.OWN[who] or any(w == who and k == kit for (w, _), k in OWN_MORE.items())


def record(kit):
    """The drawing record: CL.ALL_CACHE's bytes first (as Save Garage does), then the game's (drawings)."""
    r = CL.ALL_CACHE.get(kit)
    if r is not None:
        return r
    with _LOCK:
        for x in _EXTRA:
            if kit in x:
                return x[kit]
    return D.record(kit)


def states(kit):
    r = record(kit)
    if not r:
        return []
    out = []
    for m in STATE.findall(r):
        if m.decode() not in out:
            out.append(m.decode())
    return out


def body(kit):
    """'lucia', 'jason' or '' (both, or the record does not say)."""
    r = record(kit)
    v = {m.decode() for m in TAG.findall(r)} if r else set()
    f, m = bool(v & FEMALE), bool(v & MALE)
    return 'lucia' if f and not m else 'jason' if m and not f else ''


COLOURS = ('83bc550a', 'bc5d1108')           # hair and brow colour


def colours(who):
    """{colour kit: how many of our looks of this body have it}: the game gives the same hair colours to women and men, Lucia's own 4ad582bc to 41 men"""
    if who not in _COLOURS:
        got = {}
        for (w, _), p in CL.PRESETS.items():
            for k, _ in (p.get('hair') or ()) if w == who else ():
                if place_of(who, k) in COLOURS:
                    got[k] = got.get(k, 0) + 1
        _COLOURS[who] = got
    return _COLOURS[who]


_COLOURS = {}


def _other_body(who, kit):
    other = WHO[1 - WHO.index(who)]
    if kit in CD.OWN[other] and kit not in CD.OWN[who]:
        return kit not in colours(who)
    b = body(kit)
    if b:
        return b != who
    if kit in CD.OWN[who]:
        return False
    worn = {w for (w, _), p in CL.PRESETS.items() for g in CL.GROUPS if any(k == kit for k, _ in p.get(g) or ())}
    return worn == {other}


# ---------------------------------------------------------------- an entry
def eid(kit, state):
    return 'k-%s-%s' % (kit, state)


ID = re.compile(r'^k-([0-9a-f]{8})-([0-9a-f]{8})$')


def make(who, kit, state=None, check=True, heads=None):
    """The entry of a code (look_parts' shape): {'id', 'kind': 'code', 'code': True, 'who', 'place', 'name' (the place's), 'kits' [the kit,
    and a head's eyes], 'states' {kit: state}, 'look' (a head of our looks: its id) or None, 'names', 'labels', 'seen': '', 'trial': True}.
    check False (taking off what the save wears): no question about the record. CodeError: bad_request, shop_piece, no_data, other_body,
    not_offered (a place this does not serve). heads: {head kit: look id} of our looks (characters._HEADS of the character)."""
    if who not in WHO or not isinstance(kit, str) or not HEX8.match(kit) or kit == '00000000':
        raise CodeError('bad_request', str(kit)[:12])
    if state is not None and (not isinstance(state, str) or not HEX8.match(state)):
        raise CodeError('bad_request', str(state)[:12])
    place = place_of(who, kit)
    if check:
        it = items.ITEMS.get(int(kit, 16))
        if it and it.get('s') in SHOP_SLOTS:
            raise CodeError('shop_piece', kit)
        own = kit in CD.OWN[who]
        if not own and record(kit) is None:
            raise CodeError('shop_piece' if it else 'no_data', kit)
        if place not in PLACES:
            raise CodeError('not_offered', kit)
        if _other_body(who, kit) and place not in INK:         # (a tattoo is paint on the skin: 73 of the game's people wear one whose record names the other body)
            raise CodeError('other_body', kit)
        sts = states(kit) or [BASE]
        state = state or sts[0]
        if state not in sts:
            raise CodeError('bad_request', 'state %s' % state)
    else:
        state = state or BASE
    e = {'id': eid(kit, state), 'kind': 'code', 'code': True, 'who': who, 'place': place, 'name': PLACES.get(place, ('',))[0],
         'kits': [kit], 'states': {kit: state}, 'look': None, 'names': ['%s %s' % (PLACES.get(place, ('piece',))[0], kit)],
         'labels': {}, 'models': {}, 'seen': '', 'trial': True, 'colours': []}
    if place == HEAD:
        look = (heads or {}).get(kit)
        if look:
            e['look'] = look
        else:
            ey = HD.EYES.get(kit)
            if ey and ey[0] != kit and (not check or not _other_body(who, ey[0]) and (record(ey[0]) is not None or ey[0] in CD.OWN[who])):
                e['kits'].append(ey[0])
                e['states'][ey[0]] = ey[1]
    return e


def worn_too(who, kit, place):
    """The kit goes into the outfit worn too (with its drawing record): a 'look' or 'worn' place, never the player's own kit, never a kit
    the game keeps as the player's own facial hair (the barber's beards, brows, lashes: charlooks.grooming)."""
    how = PLACES.get(place, ('', '', 'look'))[2]
    return how in ('look', 'worn') and not own(who, kit) and not CL.grooming(who, kit)


# ---------------------------------------------------------------- putting one in (his _put, by place)
def put(who, kits, e, worn=False):
    """The kits with the code's kits put in (a look record; worn=True: the worn record). An EMPTY place (e['none']): its kits out, none in."""
    out = list(kits)
    if e.get('none'):
        return [x for x in out if not same(who, x[0], e['place'])]
    for kit in e['kits']:
        place = e['place'] if kit == e['kits'][0] else place_of(who, kit)
        st = e['states'][kit]
        how = PLACES.get(place, ('', 'face', 'look'))[2]
        if worn and how == 'records' or not worn and how == 'worn':
            continue
        gone = [i for i, (k, _) in enumerate(out) if k != kit and same(who, k, place)]
        rest = [x for i, x in enumerate(out) if i not in gone]
        if any(k == kit for k, _ in out):
            out = [(k, st) if k == kit else (k, s) for k, s in rest]
            continue
        if worn and not worn_too(who, kit, place):
            out = rest                                     # (the own kit is not worn: it only takes out what it replaces)
            continue
        if gone:
            at = gone[0]
        elif worn:
            at = len(out)
        else:
            grp = own(who, kit) and CL.group_of(who, kit) or PLACES.get(place, ('', 'face'))[1]      # (an own piece goes where the own look has it: two of Jason's tattoos stand with his face)
            g = [i for i, (k, _) in enumerate(out) if CL.group_of(who, k) == grp or place_of(who, k) in PLACES and PLACES[place_of(who, k)][1] == grp]
            if not g:                                      # (a record holding nothing of the group gets none, as for a look; but a face whose
                if not any(same(who, k, HEAD) for k, _ in out):          # hair or body pieces were all taken out by a whole body gets it back:
                    continue                               # behind the groups before it. The game's own faces hold all three: 772 saves)
                old = CL.GROUPS[:CL.GROUPS.index(grp)]
                g = [i for i, (k, _) in enumerate(out) if (CL.group_of(who, k) or PLACES.get(place_of(who, k), ('', ''))[1]) in old]
            at = g[-1] + 1 if g else 0
        at -= sum(1 for i in gone if i < at)
        out = rest[:at] + [(kit, st)] + rest[at:]
    return out


def fill(who, place, look=None, every=False):
    """[(kit, state)] that "Take off" puts back at a place (module text of look_parts, ANY CODE): the own kit of that place (over a look of
    Character Swap that look's own), the own hair for hair, else []."""
    back = PLACES.get(place, ('', '', '', ''))[3] if place != SKIN else 'own'
    if every and not back:                                 # (an EMPTY place back: the own look's piece of any place, a beard too)
        back = 'own'
    if not back:
        return []
    p = None
    if look not in (None, 'own', 'mixed'):
        try:
            import characters as CH
            p = CH._preset(WHO.index(who), look)
        except Exception:  # noqa: BLE001 - a look we cannot read: the own one
            p = None
    if look == 'own_only':
        p = None
    for src in ([p] if p else []) + [CL.OWN_LOOK[who]]:
        if src is CL.OWN_LOOK[who]:
            ks = [(k, BASE) for g in CL.GROUPS for k in src[g]]
        else:
            ks = [(k, s) for g in CL.GROUPS for k, s in src.get(g) or ()]
        got = [x for x in ks if same(who, x[0], place)]
        if back == 'hair':
            got = [x for x in got if CL.is_style_kit(who, x[0])][:1]
        if got:
            return got
    more = OWN_MORE.get((who, place))
    return [(more, BASE)] if more else []


def owns(who, look=None):
    """{place: [kit, state]}: what "Take off" gives back at each place (fill over the look that is on); places without one are left out."""
    out = {}
    for place in PLACES:
        if place in INK:
            continue
        f = fill(who, place, look if look not in ('own', 'mixed') else None)
        if f:
            out[place] = list(f[0])
    return out


def take(who, kits, e, look=None, worn=False):
    """The kits with the code's kits taken out; at a place that has nothing of it left, what fill() gives, at the place of the first one
    taken out (the worn record: only another look's own piece with its drawing record, as the look writer wears it)."""
    out = list(kits)
    mine = set(e['kits'])
    if e.get('look'):
        mine |= {k for k, _ in look_kits(who, e['look'])}
    places = {}
    for i, (k, _) in enumerate(out):
        if k in mine:
            places.setdefault(place_of(who, k) or ('?' + k), i)
    rest = [x for x in out if x[0] not in mine]
    adds = []
    for place, i in sorted(places.items(), key=lambda x: x[1]):
        if any(same(who, k, place) for k, _ in rest) or place.startswith('?'):
            continue
        f = fill(who, place, look)
        if not f and place in INK and not worn and look in (None, 'own', 'mixed'):      # (2026-12-25 a tattoo over one of the player's own two: that one comes back, also on another
            f = fill(who, place, 'own_only', True)                                     # PC without the kept copy; taken off himself he stays without it)
        if any(x[0] in mine for x in f):                   # (the look on has that very piece: the own one comes back)
            f = fill(who, place, 'own_only')
        f = [x for x in f if x[0] not in {k for k, _ in rest} and x[0] not in mine]
        if worn:
            f = [x for x in f if not own(who, x[0]) and record(x[0]) is not None and worn_too(who, x[0], place)]
        if f:
            adds.append((i, f))
    for i, f in sorted(adds, key=lambda x: -x[0]):
        at = i - sum(1 for j, (k, _) in enumerate(out[:i]) if k in mine)
        rest = rest[:at] + f + rest[at:]
    return rest


def look_kits(who, look):
    """The face kits of one of our looks (a look-head code brings them)."""
    try:
        import characters as CH
        return list(CH._preset(WHO.index(who), look).get('face') or ())
    except Exception:  # noqa: BLE001
        return []


def on(who, recs, worn, e):
    """The code is on: its kit with its state in the base look record (else the first with a head), or, for a place the game holds in the
    worn record only, there. An empty place is on when nothing of the place is there, in the outfit worn neither (an older look or another
    tool wore a hair colour there too: 5 of 926)."""
    if e.get('none'):
        base = next((k for sl, _, k in recs if sl == CL.BASE_LOOK), None) or (recs[0][2] if recs else [])
        return not any(same(who, k, e['place']) for k, _ in [*(base or ()), *(worn or ())])
    kit, st = e['kits'][0], e['states'][e['kits'][0]]
    if PLACES.get(e['place'], ('', '', 'look'))[2] == 'worn':
        return (kit, st) in (worn or ())
    base = next((k for sl, _, k in recs if sl == CL.BASE_LOOK), None) or (recs[0][2] if recs else [])
    return (kit, st) in (base or ())


def alone(who, recs, worn, e):
    """The code is on and nothing else is at its place (some looks wear two eyeliners, two eye shadows ...: a press leaves the one)."""
    if not on(who, recs, worn, e):
        return False
    if e.get('none') or e.get('look'):
        return True
    base = next((k for sl, _, k in recs if sl == CL.BASE_LOOK), None) or (recs[0][2] if recs else [])
    src = worn if PLACES.get(e['place'], ('', '', 'look'))[2] == 'worn' else base
    return not any(same(who, k, e['place']) for k, _ in src or () if k not in e['kits'])


def codes(who, recs, worn, look=None):
    """{place (8 hex, as PLACES): [kit, state], [] (EMPTY: nothing there where the own look has a piece: emptied) or None (nothing, and the
    own look has nothing there either)}: what is on now at each place (read's 'codes')."""
    base = next((k for sl, _, k in recs if sl == CL.BASE_LOOK), None) or (recs[0][2] if recs else []) or []
    out = {}
    for place, (name, _, how, _) in PLACES.items():
        src = worn or [] if how == 'worn' else base
        x = next(((k, s) for k, s in src if same(who, k, place)), None)
        if place in INK and not x:                             # (80 places, most of them empty: only the tattoos that are there)
            continue
        out[place] = list(x) if x else [] if fill(who, place, 'own_only', True) else None
    return out


NOT_EMPTY = (HEAD, EYES)                                    # (module text, EMPTY)


def none_entry(who, place):
    """The entry that leaves a place EMPTY: id 'none-<place>' (module text, EMPTY)."""
    name = PLACES[place][0]
    return {'id': 'none-' + place, 'kind': 'code', 'code': True, 'none': True, 'who': who, 'place': place, 'name': name, 'kits': [],
            'states': {}, 'look': None, 'names': ['%s: none' % name], 'labels': {}, 'models': {}, 'seen': '', 'trial': True, 'colours': []}


# ---------------------------------------------------------------- the drawing records of this write (module text of look_parts, ANY CODE)
_EXTRA = []


class records_in:
    """with records_in(kits): the drawing records of these kits are in CL.ALL_CACHE while a write runs (Save Garage 1.68.0 passes his
    CUSTOM_CACHE to the cache writer for the same; our copy of his writer reads ALL_CACHE), then out again. Only kits not there already."""
    def __init__(self, kits):
        self.kits = kits

    def __enter__(self):
        _LOCK.acquire()
        add = {}
        for k in self.kits:
            if k not in CL.ALL_CACHE:
                r = D.record(k)
                if r:
                    add[k] = r
        self.add = add
        CL.ALL_CACHE.update(add)
        _EXTRA.append(add)
        return self

    def __exit__(self, *a):
        for k in self.add:
            CL.ALL_CACHE.pop(k, None)
        _EXTRA.remove(self.add)
        _LOCK.release()
        return False


# ---------------------------------------------------------------- the roles (module text, READING)
_DONE = []


def register():
    """Once: the role of its place for every kit of the drawing records at the places of _PLACE_ROLE that no list of ours names (not in
    charlooks.ROLES, not the player's own, in no look of ours: so no look is written another way)."""
    with _LOCK:
        if _DONE:
            return 0
        _DONE.append(1)
        import game_face as GF
        own = set(CD.OWN['lucia']) | set(CD.OWN['jason'])
        # (never the kits of the shop's make-up, a hairstyle's second piece or the unnamed kits of the own looks: game_face.py; never a shop
        # item's kit (cosmetics.py); never one a list of ours puts in a group already)
        keep = GF.KITS | GF.SECOND_KITS | GF.UNNAMED
        n = 0
        for k in sorted(D.kits() | set(HD.PLACE)):
            r = _PLACE_ROLE.get(D.place(k) or HD.PLACE.get(k, ''))
            if (not r or k in CL.ROLES or k in own or k in CL._PRESET_KITS or k in keep or int(k, 16) in items.ITEMS
                    or CL.group_of('lucia', k) or CL.group_of('jason', k)):
                continue
            CL.ROLES[k] = r
            n += 1
        return n
