# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these lines and every other credit in this file.
"""The Custom Build page's lists (2026-12-23, Trial): every part, every NPC, every outfit, and the exact pictures of the pieces.

The owner: "photocopy, with every tab, with every details, with everything", "make sure we have all the Xeno like outfits". READ ONLY: nothing
here reads or writes a save, and there is no new way of writing. The page (ui/npc-*.js) puts everything on through the Look builder's one entry
point (LookBuilder.take), so Prepare's own writers check every piece again.

The lists: engine/others/allparts.json and allpeople.json (tools/gen_allparts.py says what stands in them). 2026-12-24 (the owner: "exactly the
same as him"): only what can go into a save is in them, every version of a part in its one card. The pictures: engine/rims/parts (the picture of every
card: his, tools/parts_pictures.py), engine/rims/drawn (our own figure's picture of a card whose photo shows another version or another colour than the
one a press puts on: the owner, 2026-12-24: "exactly the same as in the photo"; tools/drawn_pictures.py), engine/rims/gtator (exact colours, shown with
"GTATor" under each photo) and engine/rims/models (the exact model; all the credits are in NOTICE.md). 2026-12-27: engine/rims/gtafits, GTA 6 Fits'
photos of the colours nobody else here has, and of whole outfits, by the item's own code (tools/gtafits_pictures.py).

THE 18+ SWITCH: every answer leaves the 18+ rows out unless it is asked with adult=True, and says how many there are ('adult': n), so with the
switch off the page never holds them. The switch itself lives on the page, in memory only: off at every start.

POST /api/all_parts   {adult?}                                 -> parts(): the places and every card of both characters (the page keeps it)
POST /api/all_people  {adult?}                                 -> people(): NPCs, NPC faces and ideas, without their pieces
POST /api/all_outfits {who, group?, q?, start?, count?, adult?} -> outfits(): one page of outfits, with the main pieces of each for its picture
POST /api/all_show    {kind: npc | face | idea, ids, adult?}     -> show(): the main pieces of up to 120 people, for the pictures of their cards
POST /api/all_pick    {kind, id, adult?}                       -> pick(): one NPC, face, outfit, idea or numbered look with all its pieces
POST /api/all_pics    {adult?}                                 -> pics(): which items and models have a picture (for the whole page)
POST /api/all_customs {}                                       -> customs.lists(): the pieces, pictures, cloths and prints of the mixer (engine/customs.py; /pic/cl, /pic/cu: its pictures)
GET  /pic/p/<item + state>.webp, /pic/o/<item + state>.webp, /pic/gt/<item>.webp, /pic/gf/<item>.webp, /pic/x/<model>.webp -> picture(): the bytes, only what the lists name, checked by their sha256"""
import hashlib
import json
import os
import re
import sys
import threading

import allparts_data as D
import allpeople_data as P
import customs
import drawings
import inks

WHO = ('lucia', 'jason')
BASE = '44e21c90'
HEX8 = re.compile(r'[0-9a-f]{8}')
MODEL = re.compile(r'[a-z0-9_]{1,96}')
PIC = re.compile(r'/pic/(gt|gf|x|p|o|n|i|j|pr|cl|cu)/([a-z0-9_]{1,96})\.webp')
FOLDERS = {'gt': 'gtator', 'gf': 'gtafits', 'x': 'models', 'p': 'parts', 'o': 'drawn', 'n': 'people', 'i': 'ink', 'j': 'inkcards', 'pr': 'prints', 'cl': 'cloths', 'cu': 'customs'}
SIX = 6                                                      # numbers a version takes in a card's row (tools/gen_allparts.py)
KINDS = ('npc', 'face', 'outfit', 'idea', 'look')
PAGE = 60                                                    # outfits in one answer
PAGE_MAX = 120
IDS_MAX = 4000                                                # outfits asked for by their numbers (the page's favourites)
SHOW = 5                                                     # the pieces of an outfit whose pictures make its card
# the places that say most about an outfit, the first ones first (its card's picture)
MAIN = ('Full outfits', 'Dresses', 'Jackets', 'Coats', 'Hoodies', 'Sweatshirts', 'Shirts', 'T-shirts', 'Tank tops', 'Vests', 'Tactical vests', 'Corsets',
        'Swimsuits', 'Bodysuits', 'Bras', 'Body armour', 'Pants', 'Shorts', 'Skirts', 'Leggings', 'Underwear & swim', 'Shoes', 'Boots', 'Helmets',
        'Special helmets', 'Masks', 'Hats', 'Balaclavas & wraps', 'Bandanas', 'Shades', 'Glasses', 'Goggles', 'Headphones', 'Necklaces', 'Gloves', 'Belt gear')
_L, _LOCK = {}, threading.RLock()


class AllError(Exception):
    """code: 'bad_request' (what the page sent is not a request of its own)"""

    def __init__(self, code, detail=''):
        super().__init__(detail or code)
        self.code, self.detail = code, detail


def _once(key, make):
    with _LOCK:
        if key not in _L:
            _L[key] = make()
        return _L[key]


def _folder():
    base = getattr(sys, '_MEIPASS', None)
    return os.path.join(base, 'engine', 'rims') if base else os.path.join(os.path.dirname(os.path.abspath(__file__)), 'rims')


def _pics(kind):
    """{stem: sha256} of a picture folder; {} when it is not here (the public source before tools/get_pictures.py)."""
    def make():
        try:
            with open(os.path.join(_folder(), FOLDERS[kind] + '.json'), encoding='utf-8') as f:
                got = json.load(f)['pics']
        except (OSError, ValueError, KeyError, TypeError):
            return {}
        return {k: v for k, v in got.items() if isinstance(k, str) and MODEL.fullmatch(k) and isinstance(v, str)}
    return _once('pics-' + kind, make)


def _people_zoom():
    """{'near': [people drawn as head and shoulders], 'whole': [from head to foot]}: where the head is in the picture of a person (tools/people_pictures.py)"""
    def make():
        try:
            with open(os.path.join(_folder(), FOLDERS['n'] + '.json'), encoding='utf-8') as f:
                got = json.load(f)
        except (OSError, ValueError):
            got = {}
        return {k: [x for x in got.get(k) or () if x in _pics('n')] for k in ('near', 'whole')}
    return _once('people zoom', make)


def _zoom():
    """{model: [x, y, side]}: the square of its picture (256 x 256) that shows the piece itself (a ring: the hand)"""
    def make():
        try:
            with open(os.path.join(_folder(), FOLDERS['x'] + '.json'), encoding='utf-8') as f:
                got = json.load(f).get('zoom') or {}
        except (OSError, ValueError, AttributeError):
            return {}
        fits = lambda v: isinstance(v, list) and len(v) == 3 and all(type(i) is int for i in v) and v[0] >= 0 and v[1] >= 0 and v[2] >= 16 and max(v[0], v[1]) + v[2] <= 256
        return {k: v for k, v in got.items() if k in _pics('x') and fits(v)}
    return _once('zoom', make)


def pics(adult=False):
    """{'gt': [items with a photo], 'gf': [items with a photo of GTA 6 Fits], 'x': [models with a picture], 'z': {model: [x, y, side]} the part of it to show}: asked for once; every small picture of the page looks here. The models of the
    18+ cards are named only when the switch is on (adult), as everywhere"""
    grown = _once('grown', lambda: {c[3] for c in D.CARDS if c[5] & 1} - {c[3] for c in D.CARDS if not c[5] & 1})
    return {'gt': sorted(_pics('gt')), 'gf': sorted(i for i in _pics('gf') if adult or i not in _grown_items()), 'x': sorted(m for m in _pics('x') if adult or m not in grown),
            'n': sorted(_pics('n')), 'nz': _people_zoom(), 'z': {m: v for m, v in _zoom().items() if adult or m not in grown}}


def _grown_items():
    """The items only 18+ cards have"""
    def make():
        items = lambda c: {'%08x' % c[8][k] for k in range(0, len(c[8]), SIX)}
        return set().union(*(items(c) for c in D.CARDS if c[5] & 1)) - set().union(*(items(c) for c in D.CARDS if not c[5] & 1))
    return _once('grown items', make)


def picture(path):
    """The bytes of /pic/p|o|gt|x/<name>.webp, or None: only a picture its list names, with the very bytes the list was made with."""
    m = PIC.fullmatch(path)
    want = _pics(m.group(1)).get(m.group(2)) if m else None
    if not want:
        return None
    try:
        with open(os.path.join(_folder(), FOLDERS[m.group(1)], m.group(2) + '.webp'), 'rb') as f:
            data = f.read()
    except OSError:
        return None
    return data if hashlib.sha256(data).hexdigest() == want else None


def _rows():
    """{item: [(state, card, which of its versions), ...]} of every version of the cards, the cards as they come"""
    def make():
        states, out = D.STATES, {}
        for i, c in enumerate(D.CARDS):
            v = c[8]
            for k in range(0, len(v), SIX):
                out.setdefault('%08x' % v[k], []).append((states[v[k + 1]], i, k // SIX))
        return out
    return _once('rows', make)


def at(item, state=None):
    """(card, which of its versions) of a code, or None. An item can stand in two cards (a hat, and the same hat the other way round): its state says
    which; a state no card has: the version the item's first card starts with"""
    rows = _rows().get(item)
    if not rows:
        return None
    for s, i, k in rows:
        if s == (state or BASE):
            return i, k
    return (rows[0][1], rows[0][2]) if state else next(((i, k) for s, i, k in rows if k == D.CARDS[i][7]), (rows[0][1], rows[0][2]))


def piece(item, state=None):
    """What a code is, for the rest of the engine, or None: {'id', 'state', 'name' (the game's own, else his word for it), 'label', 'place' ('x:bras'),
    'where' ('Bras'), 'sec', 'cat' (the game's slot of it), 'slot', 'part' (engine/drawings.py PLACES), 'who' (0, 1 or None: both), 'body', 'model', 'adult'}"""
    got = at(item, state)
    if got is None:
        return _custom(item)
    c, k = D.CARDS[got[0]], got[1] * SIX
    key, sec, label, cats = D.PLACES[c[0]]
    slot, part = drawings.PLACES.get(cats[c[1]], ('', ''))
    return {'id': item, 'state': D.STATES[c[8][k + 1]], 'name': D.NAMES[c[8][k + 4]] or c[2], 'label': c[2], 'place': key, 'where': label, 'sec': sec, 'cat': cats[c[1]], 'slot': slot,
            'part': part, 'who': {'l': 0, 'L': 0, 'j': 1, 'J': 1}.get(c[4]), 'body': c[4], 'model': c[3], 'adult': bool(c[5] & 1)}


def card_of(model):
    """the first card of the list with this shape (a custom borrows its place, label and picture), or None"""
    return _once('models', lambda: {c[3]: i for i, c in reversed(list(enumerate(D.CARDS)))}).get(model)


def _custom(item):
    """2026-12-28 a piece made of others (engine/customs.py) as piece() tells it, or None"""
    x = customs.read(item)
    i = card_of(customs.model(x['cut'])) if x else None
    if i is None:
        return None
    c = D.CARDS[i]
    key, sec, label, cats = D.PLACES[c[0]]
    cat = customs.place(item)
    slot, part = drawings.PLACES.get(cat, ('', ''))
    return {'id': item, 'state': customs.state(item), 'name': customs.title(item), 'label': c[2], 'place': key, 'where': label, 'sec': sec, 'cat': cat, 'slot': slot, 'part': part,
            'who': {'l': 0, 'L': 0, 'j': 1, 'J': 1}.get(c[4]), 'body': c[4], 'model': c[3], 'adult': bool(c[5] & 1), 'custom': True}


def near(item, state=None):
    """A code of his page that nobody has the game's record of, so it can't go into a save: {'name', 'where', 'near': [item, state]} the piece that
    stands in for it here (the same part in the nearest colour, else the part most like it), or None. A state nobody lists: the item's first row"""
    def make():
        out, r, S = {}, D.NEAR, D.STATES
        for k in range(0, len(r), SIX):
            out.setdefault('%08x' % r[k], []).append((S[r[k + 1]], '%08x' % r[k + 2], S[r[k + 3]], r[k + 4], r[k + 5]))
        return out
    rows = _once('near', make).get(item)
    if not rows:
        return None
    s, it, st, place, name = next((x for x in rows if x[0] == (state or BASE)), rows[0])
    return {'id': item, 'state': s, 'name': D.NAMES[name], 'where': D.PLACES[place][2], 'place': D.PLACES[place][0], 'near': [it, st]}


def known(item, state=None):
    """2026-12-24 (the owner: "all the codes we have to have them, I mean, registered"): what a code of the cards is, for the reader of pasted
    codes (engine/anypiece.py), or None: {'code', 'id', 'state', 'name', 'place' ('x:bras'), 'label' ('Bras'), 'who' (0, 1 or None: both), 'how' (g: it
    goes on; c: 'ref' stands in for it, near()), 'ref', 'adult'}. A code no card has but an NPC is made of (its own hands, feet) is known too, with 'how' b
    and no name or place: it only comes with its whole NPC"""
    x = piece(item, state)
    if x is None:
        y = near(item, state)
        if y:
            z = piece(*y['near'])
            return {'code': '0x' + item.upper(), 'id': item, 'state': y['state'], 'name': y['name'] or z['name'], 'place': y['place'], 'label': y['where'], 'who': z['who'], 'how': 'c',
                    'ref': y['near'][0], 'adult': z['adult']}
        own = _once('bodies', lambda: set(P.BODIES))
        return {'code': '0x' + item.upper(), 'id': item, 'state': BASE, 'name': '', 'place': '', 'label': '', 'who': None, 'how': 'b', 'ref': '', 'adult': False} if item in own else None
    return {'code': '0x' + item.upper(), 'id': item, 'state': x['state'], 'name': x['name'], 'place': x['place'], 'label': x['where'], 'who': x['who'], 'how': 'g', 'ref': '', 'adult': x['adult']}


def _plain_names():
    """NAMES without those only an 18+ card has"""
    def make():
        used = {n for c in D.CARDS if not c[5] & 1 for n in c[8][4::SIX]}
        return [x if i in used else '' for i, x in enumerate(D.NAMES)]
    return _once('names', make)


def parts(adult=False):
    """The big list for the page (it keeps it): 'places' [key, section, label, [[slot of the game, wardrobe slot, what it is] ...]], the word tables and
    'cards' [its number, then its row of CARDS], 'drawn' the numbers of the cards that show our own picture (/pic/o/ + item + state of the version a
    press puts on). 18+ off: neither those cards nor the names only they have. 2026-12-24 NO DEAD ENDS: 'closed' [rows for Lucia, rows for Jason] of
    the cards sent (CLOSED: [card] all its versions, [card, version, ...] those): no writer puts them on unless the save has the piece (the page leaves
    them out, but for what /api/outfit_studio 'wear.opens' names); [[], []] for a list made before CLOSED"""
    cards = [[i, *c] for i, c in enumerate(D.CARDS) if adult or not c[5] & 1]
    sent = {c[0] for c in cards}
    closed = [[list(r) for r in rows if r and r[0] in sent] for rows in (D.CLOSED if len(D.CLOSED) == 2 else ([], []))]
    names = D.NAMES if adult else _plain_names()
    return {'trial': True, 'places': [[key, sec, label, [[c, *drawings.PLACES.get(c, ('', ''))] for c in cats]] for key, sec, label, cats in D.PLACES],
            'states': D.STATES, 'maps': D.MAPS, 'tones': D.TONES, 'names': names, 'cards': cards, 'adult': sum(1 for c in D.CARDS if c[5] & 1 and not c[5] & 4),
            'drawn': [i for i, *c in cards if start_code(c) in _pics('o')], 'grown': [] if adult else _grown_codes(), 'closed': closed, 'skins': skins(), 'hues': hues(), 'inks': inks.rows(),
            'suits': __import__('anywear').SUITS, 'chrome': chrome()}


def chrome():
    """2026-12-25 the Chrome section (the owner: "we can do like a Chrome section for all the Chromes ... Chrome tops and same style"): [[group (0 the pants, 1 the tops, 2 the
    same style), item, state, name, picture ('p' its photo, 'o' our own figure's: where the photo's colour is not the game's)], ...], one card a colour, in their
    order: engine/others/chrome.json. Only what the list has and what has its picture"""
    def make():
        import others_data
        try:
            with open(os.path.join(others_data.FOLDER or others_data.folder(), 'chrome.json'), encoding='utf-8') as f:
                rows = json.load(f)['rows']
        except (OSError, ValueError, KeyError, TypeError) as e:
            others_data.missing('chrome', e, '.json')
            return []
        have = {(k, s) for k, L in _rows().items() for s, _, _ in L}
        pic = lambda c: next((k for k in 'op' if c in _pics(k)), '')
        return [[*r[:4], pic(r[1] + r[2])] for r in rows if (r[1], r[2]) in have and pic(r[1] + r[2])]
    return _once('chrome', make)


def skins():
    """2026-12-24 the body's skin of each face (look_skindata), for Lucia and for Jason: {'line': [[upper body, legs, middle colour], one a tone], 'face':
    [the faces of each line, 9 characters a face], 'same': the faces whose colour the own body has already, 'own': [upper body, legs], 'mine': the
    other skins the game itself gives the character (Lucia's tan), 'tone': [[colour, upper bodies, legs]]: every body skin of the game, so that one in a
    save or in a pasted code is known}"""
    def make():
        import look_skindata as K
        from sgx import charlooksdata as CD
        out = []
        for who in WHO:
            by, tones = {}, {}
            for k, n in K.FACE[who].items():
                by.setdefault(n, []).append(k)
            for k, t in K.TONE[who].items():
                tones.setdefault(t, ([], []))[drawings.place(k) == '44925bfd'].append(k)
            last = max(by)
            out.append({'line': [list(x) for x in K.SKINS[who][:last + 1]], 'face': [' '.join(by.get(n, ())) for n in range(last + 1)], 'same': ' '.join(sorted(K.SAME[who])),
                        'own': list(K.OWN[who]), 'mine': [k for k, r in sorted(CD.OWN[who].items()) if r in ('hands', 'feet') and k not in K.OWN[who]], 'tone': [[t, ' '.join(u), ' '.join(l)] for t, (u, l) in sorted(tones.items())]})
        return out
    return _once('skins', make)


def _hair_colours(n, look):
    """[(kit, state)] of one of our looks: its hair colour and its brow colour (one of each)"""
    import characters as CH
    import headcodes as HC
    try:
        p = CH._preset(n, look)
    except Exception:                                        # (a row without a preset of its own: its colour is not known)
        return []
    out = {}
    for k, st in p.get('hair') or ():
        out.setdefault(HC.place_of(WHO[n], k), (k, st))
    return [out[x] for x in HC.COLOURS if x in out]


_BY_HEAD = {}


def who_is(n, on):
    """2026-12-24 (the owner: "Easy way to remove any NPC we switched"; seen live: Roxy Rashad was on in the save and the page said "Shanese", whose arms she has):
    the one of the game's people (PEOPLE) character n wears in a save: {'id', 'name', 'look' (ours with this face or ''), 'own' (that look is this very
    person), 'parts': [] for the whole person, else those of 'face', 'hair', 'body', 'clothes' that are on}, or None. on: {item, ...} of the base look
    record and the outfit worn. By the face; of several with that face: the hair, then the clothes, then the arms and legs. Read only."""
    import anywear as AW
    import headcodes as HC
    from story_near import STAND
    who = WHO[n]
    if not _BY_HEAD:
        for r in P.PEOPLE:
            for i in r[7]:
                k, st = _code(i)
                if (drawings.place(k) or HC.place_of(WHO[r[4]], k)) == '378ad10c':        # (the heads of our looks have no record in the list's file: by their role)
                    _BY_HEAD.setdefault((r[4], AW.better(k, st)[0]), []).append(r)
                    break
        _BY_HEAD[None] = []
    best = None
    for r in {id(r): r for k in on for r in _BY_HEAD.get((n, k), ())}.values():
        hair = clothes = of = 0
        has_hair = False
        for i in r[7]:
            k, st = _code(i)
            p = drawings.place(k) or HC.place_of(who, k) or ''
            if p == '864b03ae':
                has_hair, hair = True, AW.better(k, st)[0] in on
            elif AW.slot(k) and p not in SKIN_DEEP + MAY_EMPTY:
                of += 1
                clothes += AW.better(k, st)[0] in on or STAND.get((who, k, st), ('',))[0] in on
        if not has_hair:
            hair = not any((drawings.place(k) or HC.place_of(who, k)) == '864b03ae' for k in on)
        body = len(r[8]) == 2 and all(_code(i)[0] in on for i in r[8])
        rank = (bool(hair), clothes / of if of else 0, body, bool(r[6] & 8))
        if best is None or rank > best[0]:
            best = (rank, r, bool(hair), body, clothes >= 0.6 * of)
    if not best:
        return None
    _, r, hair, body, dressed = best
    parts = ['face'] + ['hair'] * hair + ['body'] * body + ['clothes'] * dressed
    return {'id': r[0], 'name': r[1], 'look': r[5], 'own': bool(r[6] & 8 and r[5]), 'parts': [] if len(parts) == 4 else parts}


OWN_TOO = ('96edae5c', 'f87ba513', '83a664e7', '7c50ad43', 'ea24b45e')          # teeth, eye covers, lashes, brows, eyes
_TWIN = {}


def _own_twin(who, kit, state, place):
    """The character's own piece that is the very same thing to look at (seen(): shape, colours, relief), or None. The game draws the own ones by itself;
    everybody else's piece needs one of the ten places of its drawing list, and what finds none is gone after the next save in the game (stay_on.py): the
    teeth of 3,593 of the 3,596 people and the eye covers of all of them are the own ones, the brows of 888 women, the lashes of 780 (2026-12-24)."""
    from sgx import charlooksdata as CD
    import headcodes as HC
    if place not in OWN_TOO or kit in CD.OWN[who]:
        return None
    k = (who, kit, state)
    if k not in _TWIN:
        s = seen(kit, state)
        _TWIN[k] = next((o for o in CD.OWN[who] if s and HC.place_of(who, o) == place and seen(o) == s), None)
    return _TWIN[k]


def _stays(n, put, body):
    """2026-12-24 (the owner: "everything have to stick to the NPC"): the game keeps ten drawing records of others at its next save (stay_on.py); what has none by
    then is gone, brows and jacket alike. Where the face, eyes, hair, arms, bare legs and the main clothes of somebody fill the ten places, that person gets the
    character's own brows (the game draws them by itself, they stay), and the own lashes where those would be left over: a small line of the face for a
    jacket or a hat. put: exact()'s rows [item, state, place, how]; changed in place."""
    import anywear as AW
    import headcodes as HC
    import headcodes_data as HD
    import stay_on as SO
    from sgx import charlooksdata as CD
    who = WHO[n]
    own = CD.OWN[who]
    head = next((x for x in put if x[2] == '378ad10c'), None)
    if not head:
        return
    main = SO.KINDS[:10]
    need = 1 + sum(1 for k, _, p, how, *_ in put if k not in own and drawings.has(k) and (p in ('ea24b45e', '864b03ae', '50fa3613', '44d2709f', '1a19ee85', 'f693cf81', '129c4311')
                                                                                 or how == 'npc' and AW.slot(k) in main))
    need += not any(x[2] == 'ea24b45e' for x in put) and HD.EYES.get(head[0]) is not None and HD.EYES[head[0]][0] not in own
    if body:
        hid = 0
        for k, st, _, how, *_ in put:
            k2, st2 = AW.better(k, st)
            if drawings.has(k2):
                for s in json.loads(drawings.record(k2)).get('$0xebacf18c') or ():
                    if s['$0x3eaddcd7']['$data'][2:] == st2:
                        for r in s.get('$0x35ff19d7') or ():
                            if r['$key'] == '0xe0622b84':
                                for j, x in enumerate(r['$data']):
                                    hid |= int(x, 16) << (32 * j)
            elif how == 'shop' and AW.slot(k) == SO.KINDS[0] and not SO.BARE.search(_label(k)):
                hid = (1 << SO.LEG_BITS) - 1
        need += 1 + (bin(hid).count('1') < 0.8 * SO.LEG_BITS)
    for p in ('7c50ad43', '83a664e7'):
        x = next((x for x in put if x[2] == p and x[0] not in own and drawings.has(x[0])), None)
        if not x:
            continue
        mine = (HC.fill(who, p, 'own_only') or [None])[0]
        if need >= 10 and mine:
            x[0], x[1] = mine[0], BASE
        else:
            need += 1


def kept_as(n, on):
    """{(item, state): (item, state)}: what a save gets in place of some pieces of one person (on: [[item, state], ...], the arms and legs among them): the
    character's own piece where it is the very same thing to look at (_own_twin), and the own brows or lashes where the ten places are full (_stays). The page
    keeps the person's own codes: the figure, the names and a shared code are theirs (engine/anywear.py split, 'one')."""
    import anywear as AW
    import headcodes as HC
    who, out, rows, body = WHO[n], {}, [], []
    for k, st in on:
        p = drawings.place(k) or HC.place_of(who, k) or ''
        if p in ('3817131d', '44925bfd'):
            body.append([k, st])
            continue
        t = _own_twin(who, k, st, p)
        if t:
            out[(k, st)] = (t, BASE)
        rows.append([t or k, BASE if t else st, p, AW.way(n, k, st), (k, st)])
    _stays(n, rows, body)
    for k, st, p, _, was in rows:
        if (k, st) != was:
            out[was] = (k, st)
    return out


def _label(k):
    from sgx import garmentnames
    return garmentnames.label(int(k, 16)) or ''


def _shape(n, look):
    """{body slider: kit} of one of our looks: the form of that person's own body, as Body Sliders reads it (part_code); {} when it has none"""
    import characters as CH
    import part_code
    try:
        kits = [k for k, _ in CH._preset(n, look).get('body') or ()]
    except Exception:
        return {}
    out = {}
    for k in kits:
        b = next((r for r in part_code.read(k) if r['how'] == 'body'), None)
        if b and b['id']:
            out[b['id']] = k
    return out


def hues():
    """2026-12-24 {hair colour kit: [root, tip or None]}: about what colour the hair colours of our looks are. The game's files say no RGB (sgx164/barber.py): the
    barber's own by its name; another one as the looks with it are drawn (stage3d.tones: the barber's colour nearest to it), what most of them have."""
    def make():
        import characters as CH
        import headcodes as HC
        import stage3d as S3
        from sgx164 import barber
        got = {}
        for i, cid, *_ in CH._TABLE:
            k = next((k for k, _ in _hair_colours(i, cid) if HC.place_of(WHO[i], k) == HC.COLOURS[0]), None)
            t = (S3.tones(WHO[i], cid) or {}).get('hair') if k else None
            if t:
                c = got.setdefault(k, {})
                c[tuple(t)] = c.get(tuple(t), 0) + 1
        out = {k: list(max(c.items(), key=lambda x: (x[1], str(x[0])))[0]) for k, c in got.items()}
        for k in list(got):
            t = barber.swatch(k)
            if t:
                out[k] = list(t)
        return out
    return _once('hues', make)


def start_code(c):
    """item + state of the version a card (a row of CARDS) starts with"""
    return '%08x%s' % (c[8][c[7] * SIX], D.STATES[c[8][c[7] * SIX + 1]])


def _grown_codes():
    """the bare codes (item + state) of the 18+ cards: with the switch off the page leaves such a piece out of a kept or pasted look, without a name or a picture"""
    return _once('grown codes', lambda: sorted({'%08x%s' % (c[8][o], D.STATES[c[8][o + 1]]) for c in D.CARDS if c[5] & 1 for o in range(0, len(c[8]), 6)}))


def _open(flags, adult):
    return adult or not flags & 1


def _twins():
    """2026-12-24 {number: (the other number, 1 when both wear the same)}: 359 people stand in the list twice, as a named character and as one of the story
    (Roxy Rashad: 10273 and 13): the same name, the same head. The page shows one card for both; what only the other one names of the body (its hair, toe
    nails) goes on too (exact)"""
    def make():
        by, out = {}, {}
        for x in P.PEOPLE:
            by.setdefault((x[4], x[1].strip().lower()), []).append(x)
        for v in by.values():
            if len(v) == 2:
                a, b = ([_code(i) for i in x[7]] for x in v)
                if [k for k, _ in a if drawings.place(k) == '378ad10c'] == [k for k, _ in b if drawings.place(k) == '378ad10c'] != []:
                    same = int({tuple(x) for x in a if drawings.place(x[0]) not in MAY_EMPTY + SKIN_DEEP} == {tuple(x) for x in b if drawings.place(x[0]) not in MAY_EMPTY + SKIN_DEEP})
                    out[v[0][0]], out[v[1][0]] = (v[1][0], same), (v[0][0], same)
        return out
    return _once('twins', make)


def _has(row):
    """what of a person of the list goes on: 1 the face, 2 the hair, 4 arms and legs (the page's buttons of a card)"""
    at = {drawings.place(_code(i)[0]) for i in row[7]}
    return ('378ad10c' in at) + 2 * bool({'864b03ae', '50fa3613'} & at) + 4 * (len(row[8]) == 2)


def people(adult=False):
    """NPCs [id, name, other names, group, who, look, flags, pieces, the number of the same person once more or 0, both wear the same, _has], faces [place, name, who, look, flags], ideas [place, name, who, look, flags]"""
    return {'trial': True, 'groups': list(P.GROUPS.get('npc', ())),
            'people': [[*x[:7], len(x[7]), *_twins().get(x[0], (0, 0)), _once('has', lambda: {r[0]: _has(r) for r in P.PEOPLE})[x[0]]] for x in P.PEOPLE if _open(x[6], adult)],
            'faces': [[i, *x[:4]] for i, x in enumerate(P.FACES) if _open(x[3], adult)],
            'ideas': [[i, *x[:4]] for i, x in enumerate(P.IDEAS) if _open(x[3], adult)],
            'looks': len(P.LOOKS), 'adult': sum(1 for x in P.PEOPLE if x[6] & 1)}


def _code(i):
    s = P.CODES[i]
    return [s[:8], s[8:] or BASE]


def _who(who):
    if who in WHO:
        return WHO.index(who)
    if who in (0, 1) and not isinstance(who, bool):
        return who
    raise AllError('bad_request', 'who')


def _count(v, low, high, start):
    if v is None:
        return start
    if not isinstance(v, int) or isinstance(v, bool):
        raise AllError('bad_request')
    return max(low, min(high, v))


def _main(codes):
    """the pieces of an outfit that make its card's picture: [[item, state, model, place], ...]"""
    out = []
    for it, st in codes:
        got = at(it, st)
        c = D.CARDS[got[0]] if got else None
        place = D.PLACES[c[0]][2] if c else ''
        out.append((MAIN.index(place) if place in MAIN else len(MAIN), it, st, c[3] if c else '', place))
    out.sort(key=lambda x: x[0])
    return [[it, st, model, place] for rank, it, st, model, place in out if rank < len(MAIN)][:SHOW]


def _having(words):
    """for each word that is an item's code (8 digits, or its first 4 to 7): the places in CODES that begin with it; [] when one word is none"""
    codes = [w.removeprefix('0x') for w in words[:24]]
    if not codes or not all(re.fullmatch('[0-9a-f]{4,8}', c) for c in codes) or len(codes) > 1 and any(len(c) < 8 for c in codes):
        return []
    return [{i for i, s in enumerate(P.CODES) if s.startswith(c)} for c in codes]


def find(codes, adult=False):
    """Who has these pieces (all of them): {'npc': [numbers], 'face': [...], 'idea': [...]}. codes: item codes (one may be its first 4 to 7 signs)."""
    if not isinstance(codes, list) or not 1 <= len(codes) <= 24 or any(not isinstance(c, str) for c in codes):
        raise AllError('bad_request')
    has = _having([c.lower() for c in codes])
    fits = lambda flags, pieces: bool(has) and _open(flags, adult) and all(any(i in h for i in pieces) for h in has)
    return {'trial': True, 'npc': [x[0] for x in P.PEOPLE if fits(x[6], x[7])], 'face': [i for i, x in enumerate(P.FACES) if fits(x[3], x[4])],
            'idea': [i for i, x in enumerate(P.IDEAS) if fits(x[3], x[4])]}


def outfits(who, group=None, q=None, start=None, count=None, adult=False, ids=None):
    """One page of his outfits for a character: {'total', 'groups': [[name, how many]], 'rows': [{'id', 'name', 'group', 'who', 'flags', 'n', 'go',
    'near', 'show': [[item, state, model, place]]}]}. q: words of the name or the group, a number of the list, or an item's code (8 digits; its
    first signs are enough, from 4 on; several codes: the outfits that have them all). First the outfits that go on whole, then those with some
    of their pieces, last those with none; in each of the three the list's own order. ids: only these numbers of the list (the user's favourites)."""
    n = _who(who)
    start, count = _count(start, 0, 10 ** 6, 0), _count(count, 1, PAGE_MAX, PAGE)
    if group is not None and not isinstance(group, str) or q is not None and (not isinstance(q, str) or len(q) > 200):
        raise AllError('bad_request')
    if ids is not None and (not isinstance(ids, list) or len(ids) > IDS_MAX or any(not isinstance(i, int) or isinstance(i, bool) for i in ids)):
        raise AllError('bad_request', 'ids')
    only = None if ids is None else set(ids)
    names, words = P.GROUPS.get('outfit', ()), (q or '').lower().split()
    has = _having(words)

    def fits(x):
        if x[3] != n or not _open(x[4], adult) or only is not None and x[0] not in only:
            return False
        if has and all(any(i in h for i in x[5]) for h in has):
            return True
        text = '%s %s #%d' % (x[1].lower(), names[x[2]].lower(), x[0])
        return all(int(w[1:]) == x[0] if w[0] == '#' and w[1:].isdigit() else w in text for w in words)

    all_ = [x for x in P.OUTFITS if fits(x)]
    groups = [[g, sum(1 for x in all_ if x[2] == i)] for i, g in enumerate(names)]
    got = sorted((x for x in all_ if group in (None, '', names[x[2]])), key=lambda x: 0 if x[6] + x[7] >= len(x[5]) else 1 if x[6] + x[7] else 2)
    rows = [{'id': x[0], 'name': x[1], 'group': names[x[2]], 'who': x[3], 'flags': x[4], 'n': len(x[5]), 'go': x[6], 'near': x[7],
             'show': _main([_code(i) for i in x[5]])} for x in got[start:start + count]]
    return {'trial': True, 'total': len(got), 'groups': [g for g in groups if g[1]], 'rows': rows, 'start': start}


def _row(kind, key):
    """(name, who, look, flags, places in CODES, group) of one row of the lists; AllError when there is none"""
    if kind in ('npc', 'outfit', 'look'):
        x = _once('by-' + kind, lambda: {r[0]: r for r in {'npc': P.PEOPLE, 'outfit': P.OUTFITS, 'look': P.LOOKS}[kind]}).get(key)
    else:
        rows = P.FACES if kind == 'face' else P.IDEAS
        x = rows[key] if 0 <= key < len(rows) else None
    if x is None:
        raise AllError('bad_request', 'id')
    if kind == 'npc':
        return x[1], x[4], x[5], x[6], x[7], P.GROUPS['npc'][x[3]]
    if kind == 'outfit':
        return x[1], x[3], '', x[4], x[5], P.GROUPS['outfit'][x[2]]
    if kind == 'look':
        return '#%d' % x[0], x[1], x[2], 0, x[3], ''
    return x[0], x[1], x[2], x[3], x[4], ''


def show(kind, ids, adult=False):
    """{'show': {id: [[item, state, model, place]]}}: the main pieces of these people, as outfits() gives them for an outfit"""
    if kind not in KINDS or not isinstance(ids, list) or len(ids) > PAGE_MAX or any(not isinstance(i, int) or isinstance(i, bool) for i in ids):
        raise AllError('bad_request')
    out = {}
    for i in ids:
        flags, codes = _row(kind, i)[3:5]
        if _open(flags, adult):
            out[i] = _main([_code(c) for c in codes])
    return {'trial': True, 'kind': kind, 'show': out}


_SEEN = {}


def seen(kit, state=BASE):
    """What a piece looks like, from the game's own record of this form of it: (shape, colour picture, relief picture, plain colour), or None. Two codes with
    the same answer are the same thing to look at (the game has most of its faces, brows and hair twice: for the story and for its streets)."""
    import drawings as DR
    k = (kit, state)
    if k not in _SEEN:
        _SEEN[k] = None
        for s in (json.loads(DR.record(kit)).get('$0xebacf18c') or ()) if DR.has(kit) else ():
            if s['$0x3eaddcd7']['$data'][2:] == state:
                e = s['$0xe7cb9e1b']
                _SEEN[k] = (*(e[x]['$data'][2:] for x in ('$0x41acf8eb', '$0xead733fc', '$0xd689b17f')), s['$0x46d26d93'][2:])
                break
    return _SEEN[k]


MAY_EMPTY = ('864b03ae', '50fa3613', '44d2709f', '1a19ee85', 'f693cf81', '129c4311', '7c50ad43', '83a664e7', '775184b7', 'a228cc57', '904bb7ce', '13cf4b00')   # (anywear.MAY_EMPTY)
SKIN_DEEP = ('b7f3eca1', 'c9469a2b', '83a664e7', '637bc818')      # (nails, toe nails, lashes)
UNDER = ('3edc3c10', '75eb6957')                             # (the slots of underwear: what is seen last)


def exact(kind, key):
    """2026-12-24 (the owner: "check if everything the correct codes and stuff, same look. This is very important"): how one of the game's people goes on whole:
    {'put': [[item, state, place of the game]] every piece of theirs that a save takes, the face first, 'form': [[item, state, the state put]] (a shop's shirt the
    person wears tucked in: the shops only have it their own way), 'left': [[item, state, why]], 'body': [[item, state], [item, state]] or [] (arms, legs),
    'tone': the middle colour of that skin or '', 'empty': [the head places where this person has nothing], 'near': [item + state] (the nearest one that
    can go on, for a piece whose data nobody has), 'shape': {body slider: kit} of somebody whose own look we have}. Nothing is written here."""
    import anywear as AW
    import headcodes as HC
    import look_skindata as K
    import wear_now as W
    from story_near import STAND
    name, n, look, flags, codes, _ = _row(kind, key)
    who, row = WHO[n], next((r for r in P.PEOPLE if r[0] == key), None) if kind == 'npc' else None
    near = {''.join(_code(i)) for i in (row[9] if row else ())}
    want, have = [tuple(_code(i)) for i in codes], set()
    place = lambda k: drawings.place(k) or HC.place_of(who, k) or ''            # noqa: E731
    have = {place(k) for k, _ in want}
    if flags & 8 and look:                                   # (our look is this very person: what the list does not name of the head is known from it)
        mine = next((r[3] for r in P.LOOKS if r[1] == n and r[2] == look), ())
        want += [(k, st) for k, st in map(tuple, map(_code, mine)) if place(k) in MAY_EMPTY and place(k) not in have]
    if kind == 'npc' and key in _twins():                    # (the same person once more in the list: body hair, toe nails)
        other = next(r for r in P.PEOPLE if r[0] == _twins()[key][0])
        want += [(k, st) for k, st in map(tuple, map(_code, other[7])) if place(k) in MAY_EMPTY + SKIN_DEEP and place(k) not in have]
        have |= {place(k) for k, _ in want}
    if kind == 'npc':                                        # 2026-12-24 their tattoos (840 people have some), one a place, seen last: behind everything else
        for k in inks.worn_by(key):
            if place(k) not in have:
                want.append((k, (HC.states(k) or ['44e21c90'])[0]))
                have.add(place(k))
    if look:                                                 # the hair colour of our look with this very head: the list never says one
        want += [(k, st) for k, st in _hair_colours(n, look) if place(k) not in have]
    put, form, left = [], [], []
    for k, st in dict.fromkeys(want):                        # (16 people have the same lashes or brows named twice)
        if AW.goes(AW.way(n, k, st)):
            put.append([k, st, place(k), AW.way(n, k, st)])
            continue
        instead = STAND.get((who, k, st))                    # (a piece of the story's own: the closest one that goes on)
        if instead and AW.goes(AW.way(n, *instead)):
            put.append([*instead, place(instead[0]), AW.way(n, *instead)])
            near.add(''.join(instead))
            continue
        st2 = W.way_of(n, k)
        if st2 and st2 != st and AW.goes(AW.way(n, k, st2)):
            put.append([k, st2, place(k), AW.way(n, k, st2)])
            form.append([k, st, st2])
        else:
            left.append([k, st, AW.way(n, k, st)])
    never = AW._never(n)                                     # two of the shops' own pieces the shops never put on together: what is seen last stays out
    for a in list(put):
        for b in list(put):
            if a is not b and a in put and b in put and a[3] == b[3] == 'shop' and AW.hits(n, (a[0], AW.slot(a[0]), a[2]), (b[0], AW.slot(b[0]), b[2]), False, never):
                out = b if AW.slot(b[0]) in UNDER else a
                put.remove(out)
                left.append([out[0], out[1], 'under'])
    put.sort(key=lambda x: (x[2] != '378ad10c', x[2] != 'ea24b45e', x[2] in HC.INK, x[2] not in HC.PLACES))
    body = [list(_code(i)) for i in (row[8] if row else ())]
    body = body if len(body) == 2 and all(AW.goes(AW.way(n, k, st)) for k, st in body) else []
    seat = {x[2]: i for i, x in enumerate(put) if x[2] in HC.PLACES}      # (one place of the head holds one piece: Buddy Krever is named two kinds of leg hair)
    put = [x for i, x in enumerate(put) if seat.get(x[2], i) == i]
    got = {x[2] for x in put}
    face = kind != 'outfit' and ('378ad10c' in got or bool(look))
    return {'put': [x[:3] for x in put], 'form': form, 'left': left, 'body': body, 'tone': K.TONE[who].get(body[0][0], '') if body else '',
            'empty': [p for p in MAY_EMPTY if p not in got and p not in have] if face else [], 'near': sorted(near & {x[0] + x[1] for x in put}),
            'shape': _shape(n, look) if flags & 8 and look else {}}


def pick(kind, key, adult=False):
    """{'kind', 'id', 'name', 'who', 'look' (ours with this head, or ''), 'only' (just the face of it), 'group', 'pieces': [[item, state, place, how]],
    'clothes': [[item, state]], 'sum'}: one row of the lists, its pieces told apart: the clothes, and the rest (face, hair, body); a person: 'exact' too."""
    if kind not in KINDS or not isinstance(key, int) or isinstance(key, bool):
        raise AllError('bad_request')
    name, who, look, flags, codes, group = _row(kind, key)
    if not _open(flags, adult):
        raise AllError('bad_request', '18')
    pieces, clothes = [], []
    for it, st in map(_code, codes):
        x = piece(it, st)
        place = x['where'] if x else ''
        pieces.append([it, st, place, 'g' if x else 'b'])
        if x and x['sec'] not in ('head', 'monsters', 'bodyhair', 'damage', 'animals') and place != 'Eye covers':
            clothes.append([it, st])
    return {'trial': True, 'kind': kind, 'id': key, 'name': name, 'who': who, 'look': look, 'only': bool(flags & 4), 'group': group,
            'pieces': pieces, 'clothes': clothes[:24], 'exact': exact(kind, key)}


def route(path, body):
    """The POST routes above for engine/app.py. AllError: a refusal."""
    adult = body.get('adult') is True
    if path == '/api/all_parts':
        return parts(adult)
    if path == '/api/all_people':
        return people(adult)
    if path == '/api/all_outfits':
        return outfits(body.get('who'), body.get('group'), body.get('q'), body.get('start'), body.get('count'), adult, body.get('ids'))
    if path == '/api/all_find':
        return find(body.get('codes'), adult)
    if path == '/api/all_show':
        return show(body.get('kind'), body.get('ids'), adult)
    if path == '/api/all_pick':
        return pick(body.get('kind'), body.get('id'), adult)
    if path == '/api/all_pics':
        return pics(adult)
    if path == '/api/all_customs':
        return customs.lists()
    raise AllError('bad_request')
