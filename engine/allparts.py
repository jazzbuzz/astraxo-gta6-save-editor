# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these lines and every other credit in this file.
"""The Custom Build page's lists (2026-12-23, Trial): every part, every NPC, every outfit, and the exact pictures of the pieces.

The owner: "photocopy, with every tab, with every details, with everything", "make sure we have all the Xeno like outfits". READ ONLY: nothing
here reads or writes a save, and there is no new way of writing. The page (ui/npc-*.js) puts everything on through the Look builder's one entry
point (LookBuilder.take), so Prepare's own writers check every piece again.

The lists: engine/others/allparts.json and allpeople.json (tools/gen_allparts.py says what stands in them and how each code goes on). The pictures:
engine/rims/gtator (exact colours, shown with "GTATor" under each photo) and engine/rims/models (the exact model; the credit is in NOTICE.md).

THE 18+ SWITCH: every answer leaves the 18+ rows out unless it is asked with adult=True, and says how many there are ('adult': n), so with the
switch off the page never holds them. The switch itself lives on the page, in memory only: off at every start.

POST /api/all_parts   {adult?}                                 -> parts(): the places and every card of both characters (the page keeps it)
POST /api/all_people  {adult?}                                 -> people(): NPCs, NPC faces and ideas, without their pieces
POST /api/all_outfits {who, group?, q?, start?, count?, adult?} -> outfits(): one page of outfits, with the main pieces of each for its picture
POST /api/all_show    {kind: npc | face | idea, ids, adult?}     -> show(): the main pieces of up to 120 people, for the pictures of their cards
POST /api/all_pick    {kind, id, adult?}                       -> pick(): one NPC, face, outfit, idea or numbered look with all its pieces
POST /api/all_pics    {adult?}                                 -> pics(): which items and models have a picture (for the whole page)
GET  /pic/gt/<item>.webp, /pic/x/<model>.webp                  -> picture(): the bytes, only what the lists name, checked by their sha256"""
import hashlib
import json
import os
import re
import sys
import threading

import allparts_data as D
import allpeople_data as P

WHO = ('lucia', 'jason')
BASE = '44e21c90'
HEX8 = re.compile(r'[0-9a-f]{8}')
MODEL = re.compile(r'[a-z0-9_]{1,96}')
PIC = re.compile(r'/pic/(gt|x)/([a-z0-9_]{1,96})\.webp')
FOLDERS = {'gt': 'gtator', 'x': 'models'}
KINDS = ('npc', 'face', 'outfit', 'idea', 'look')
PAGE = 60                                                    # outfits in one answer
PAGE_MAX = 120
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
    """{'gt': [items with a photo], 'x': [models with a picture], 'z': {model: [x, y, side]} the part of it to show}: asked for once; every small picture of the page looks here. The models of the
    18+ cards are named only when the switch is on (adult), as everywhere"""
    grown = _once('grown', lambda: {c[3] for c in D.CARDS if c[5] & 1} - {c[3] for c in D.CARDS if not c[5] & 1})
    return {'gt': sorted(_pics('gt')), 'x': sorted(m for m in _pics('x') if adult or m not in grown),
            'z': {m: v for m, v in _zoom().items() if adult or m not in grown}}


def picture(path):
    """The bytes of /pic/gt|x/<name>.webp, or None: only a picture its list names, with the very bytes the list was made with."""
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


def _items():
    """{item: (card index, place label)} of every code of the cards"""
    def make():
        names = [x[2] for x in D.PLACES]
        out = {}
        for i, c in enumerate(D.CARDS):
            for v in c[6]:
                out.setdefault(v[0], (i, names[c[0]]))
        return out
    return _once('items', make)


def known(item):
    """2026-12-24 (the owner: "all the codes we have to have them, I mean, registered"): what a code of the cards is, for the reader of pasted
    codes (engine/anypiece.py, 'listed'), or None: {'code', 'id', 'state', 'name', 'place' ('x:bras'), 'label' ('Bras'), 'who' (0, 1 or None: both),
    'how' (g f p s c u, tools/gen_allparts.py), 'ref', 'adult'}. A code no card has but an NPC is made of (its own hands, feet, brows, lashes) is
    known too, with 'how' b and no name or place: it only comes with its whole NPC"""
    at = _items().get(item)
    if at is None:
        own = _once('bodies', lambda: {x[:8] for x in P.CODES} - set(_items()))
        return {'code': '0x' + item.upper(), 'id': item, 'state': BASE, 'name': '', 'place': '', 'label': '', 'who': None, 'how': 'b', 'ref': '', 'adult': False} if item in own else None
    c = D.CARDS[at[0]]
    v = next(x for x in c[6] if x[0] == item)
    return {'code': '0x' + item.upper(), 'id': item, 'state': v[1] or BASE, 'name': c[1] or c[2], 'place': D.PLACES[c[0]][0], 'label': at[1],
            'who': {'l': 0, 'L': 0, 'j': 1, 'J': 1}.get(c[4]), 'how': v[3], 'ref': v[4], 'adult': bool(c[5] & 1)}


def parts(adult=False):
    cards = [[i, *c] for i, c in enumerate(D.CARDS) if adult or not c[5] & 1]
    return {'trial': True, 'places': [list(x) for x in D.PLACES], 'cards': cards, 'adult': sum(1 for c in D.CARDS if c[5] & 1)}


def _open(flags, adult):
    return adult or not flags & 1


def people(adult=False):
    """NPCs [id, name, other names, group, who, look, flags, pieces], faces [place, name, who, look, flags], ideas [place, name, who, look, flags]"""
    return {'trial': True, 'groups': list(P.GROUPS.get('npc', ())),
            'people': [[*x[:7], len(x[7])] for x in P.PEOPLE if _open(x[6], adult)],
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
    at, out = _items(), []
    for it, st in codes:
        i, place = at.get(it, (None, ''))
        out.append((MAIN.index(place) if place in MAIN else len(MAIN), it, st, D.CARDS[i][3] if i is not None else '', place))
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


def outfits(who, group=None, q=None, start=None, count=None, adult=False):
    """One page of his outfits for a character: {'total', 'groups': [[name, how many]], 'rows': [{'id', 'name', 'group', 'who', 'flags', 'n', 'go',
    'near', 'show': [[item, state, model, place]]}]}. q: words of the name or the group, a number of the list, or an item's code (8 digits; its
    first signs are enough, from 4 on; several codes: the outfits that have them all). First the outfits that go on whole, then those with some
    of their pieces, last those with none; in each of the three the list's own order."""
    n = _who(who)
    start, count = _count(start, 0, 10 ** 6, 0), _count(count, 1, PAGE_MAX, PAGE)
    if group is not None and not isinstance(group, str) or q is not None and (not isinstance(q, str) or len(q) > 200):
        raise AllError('bad_request')
    names, words = P.GROUPS.get('outfit', ()), (q or '').lower().split()
    has = _having(words)

    def fits(x):
        if x[3] != n or not _open(x[4], adult):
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


def pick(kind, key, adult=False):
    """{'kind', 'id', 'name', 'who', 'look' (ours with this head, or ''), 'only' (just the face of it), 'group', 'pieces': [[item, state, place, how]],
    'clothes': [[item, state]], 'sum'}: one row of the lists, its pieces told apart: the clothes, and the rest (face, hair, body)."""
    if kind not in KINDS or not isinstance(key, int) or isinstance(key, bool):
        raise AllError('bad_request')
    name, who, look, flags, codes, group = _row(kind, key)
    if not _open(flags, adult):
        raise AllError('bad_request', '18')
    at, pieces, clothes = _items(), [], []
    for it, st in map(_code, codes):
        i, place = at.get(it, (None, ''))
        sec = D.PLACES[D.CARDS[i][0]][1] if i is not None else ''
        how = next((v[3] for v in D.CARDS[i][6] if v[0] == it), 'u') if i is not None else 'u'
        pieces.append([it, st, place, how])
        if sec not in ('', 'head', 'monsters', 'bodyhair', 'damage', 'animals') and place != 'Eye covers':
            clothes.append([it, st])
    return {'trial': True, 'kind': kind, 'id': key, 'name': name, 'who': who, 'look': look, 'only': bool(flags & 4), 'group': group,
            'pieces': pieces, 'clothes': clothes[:24]}


def route(path, body):
    """The POST routes above for engine/app.py. AllError: a refusal."""
    adult = body.get('adult') is True
    if path == '/api/all_parts':
        return parts(adult)
    if path == '/api/all_people':
        return people(adult)
    if path == '/api/all_outfits':
        return outfits(body.get('who'), body.get('group'), body.get('q'), body.get('start'), body.get('count'), adult)
    if path == '/api/all_find':
        return find(body.get('codes'), adult)
    if path == '/api/all_show':
        return show(body.get('kind'), body.get('ids'), adult)
    if path == '/api/all_pick':
        return pick(body.get('kind'), body.get('id'), adult)
    if path == '/api/all_pics':
        return pics(adult)
    raise AllError('bad_request')
