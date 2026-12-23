# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these lines and every other credit in this file.
"""AI Detection: the card of one NPC look (2026-12-22, Trial; display only: nothing here reads or writes a save).

A user drops a game photo; the page's face finder (ui/detect, on the user's PC) names the closest looks by their look id, and
POST /api/npc_card {who, id} gives everything known of that look: its name, who it is in the story, where it works, its face,
eyes, hair, brows, beard, make-up, skin, every piece it wears (picture, place, code, whether Lucia or Jason can wear it) and
the codes to copy (our AXNPC1 look code, which our own reader takes back: share_route.npc_decode).
POST /api/npc_card {piece} gives the same for one clothes or hair id (the page's clothes finder names pieces by their id).

THE RULE: never guess. A field no list here knows is None (the page says "not known in our lists"). Every field comes from
a named source:
  * the looks, their pieces and names: Save Garage's look table (engine/sgx164 charlooks.PRESETS, by NotHGM, GPL-3.0) as our
    Characters page reads it (characters.looks(): our names, what was tested); the 1,304 looks of the 3D list and their face
    hash: npc_card_data.LOOKS (npc/index.json)
  * piece names, roles and bodies: npc_ids.piece, item_id (the game's item lists, Save Garage's names, six.mics.dev's ids),
    npcindex (who else wears a piece), the barber's names (look_hair); pictures: our clothes pictures (via six.mics.dev)
  * who they are: npc_card_data.STORY, our own words from GTABase's characters page ((c) GTABase.com, with the site's permission)
    and six.mics.dev's character pages (via six.mics.dev), missions by engine/storydata.py's ids and chapters
  * where they work: npc_card_data.WHERE, six.mics.dev's "who works where" list, only where a row's name is the look's name
  * the street people's part ('police', 'gang', 'shop', 'club', 'street'): the game's own model name and look name words
NOTHING 18+: the looks our Characters page leaves out (characters._NOT: nudists, sexual names) give no card
('npc_hidden'), and underwear-only and adult pieces (ADULT_TYPE / ADULT_NAME below, the same words as the Outfit studio's
"night" list and outfit_builder's underwear group; swimwear stays, as a plain clothes row) are left out of every card and code.
"""
import os
import re
import sys

import characters as C
import item_id
import look_hair as LH
import look_parts as LP
import npc_ids
import npcindex
import npcwear
import storydata
import tattoo_places as TP
from share_route import npc_encode, NPC_MAX
try:                                             # 2026-12-23: tattoo or make-up by the game's own place (cs-lead)
    import tattoo_places as _tp
except ImportError:                              # pragma: no cover
    _tp = None

try:
    import npc_card_data as D
except ImportError:                       # a build without the data: our own looks only, no story lines
    D = None

WHO = ('lucia', 'jason')
CL = C.CL
HEX8 = re.compile(r'[0-9a-f]{8}')
LOOK_ID = re.compile(r'[a-z0-9_]{1,64}')
BASE = '44e21c90'
PARTS = ('story', 'mission', 'street', 'club', 'shop', 'gang', 'police', 'monster', 'unknown')
# underwear-only and adult pieces, by the game's type word of the model (item_id._type_of) and by name; swimwear stays
ADULT_TYPE = re.compile(r'^(?:undies(?!swimming|jammers)|bodice|lingerie|tapepasties|brabondage|brastrapless|brabalcony|bodychains|costumebondage)')
ADULT_NAME = re.compile(r'lingerie|\bthong|g-?string|pasties|bondage|nipple|panties|knickers|bustier|corset|underwear|\bbriefs\b|\bboxers?\b(?! shorts)|nudist|naked|\bnude\b', re.I)
# the place a piece goes, as the page names it: wardrobe slot (item_id.kind_slot) -> word key; else npcindex's group
SLOT_PLACE = {'7b3af719': 'bottoms', '85fc2386': 'shoes', '025dd593': 'top', 'f3c4b861': 'top', '022bd537': 'jacket', '106d71ba': 'jacket',
              'f3d6b88d': 'jacket', 'a94cdcc3': 'necklace', '5f8d7725': 'piercing', '01add2ee': 'watch', '0c065c44': 'bracelet',
              '259c49af': 'rings', '671df70d': 'glasses', '1023711e': 'onepiece', '74b680fb': 'socks', 'a037e99f': 'hat', '31ef8d0c': 'hat',
              '54c8d2be': 'hat', '1078a25f': 'headphones', 'f5da1b9e': 'gloves', '3edc3c10': 'swim', '75eb6957': 'swim', '9fd13851': 'armour',
              '2d09b655': 'acc'}
GROUP_PLACE = {'tops': 'top', 'bottoms': 'bottoms', 'feet': 'shoes', 'acc': 'acc', 'under': 'swim', 'full': 'onepiece'}
TESTED = {'ps5': 'ps5', 'players': 'players'}
# 2026-12-22 (the owner: the makers whose data we use are credited on GitHub only, NOTICE.md and README, not in the tool): no
# credit of Save Garage's looks or of six.mics.dev's pictures and lists reaches the page; GTABase wants its name shown with its words
CREDIT_SRC = {'g': '(c) GTABase.com'}
_OURS = {}
_MISSIONS = {m[0]: (m[1], m[2]) for m in storydata.MISSIONS}


class CardError(ValueError):
    """A refusal with a code the page has words for: bad_request, not_in_catalog, npc_hidden."""
    def __init__(self, code, detail=None):
        super().__init__(code)
        self.code, self.detail = code, detail


def _ours():
    """{(who, Save Garage's id): the look of our Characters page} (characters.looks(): our name, what was tested), built once."""
    if not _OURS:
        for lk in C.looks():
            _OURS[(WHO[lk['inv']], C._SG.get((lk['inv'], lk['id']), lk['id']))] = lk
    return _OURS


def ids():
    """Every look a card can be asked for: [(who, id)], the 3D list's 1,304 looks and every look of our Characters page."""
    out = set(_ours())
    if D is not None:
        out |= {(w, k) for w in D.LOOKS for k in D.LOOKS[w] if (w, k) not in getattr(C, '_TAKEN', {})}   # (2026-12-22: those are a story card now)
    return sorted(out)


# 2026-12-22 THE PICTURE OF THE PERSON YOU GET (the page: the 3D face when there, else the story picture with its credit, else the
# initials): the story picture of our Characters page (app.characters_looks names the same file), never one helper PROOF found to
# show somebody else (look_proof_data.BAD_PICS), and 'no3d' where the 3D face is not the head the look writes (NO_3D)
UI = os.path.join(getattr(sys, '_MEIPASS', None) or os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'), 'ui')   # 2026-12-22: a built program has ui under _MEIPASS
_PIC_AS = {'kyle_monster': 'hulk'}                        # (the owner's own PS5 photo of Hulk, app._CH_PICS)
try:
    import look_proof_data as _LP
except ImportError:                                      # (helper PROOF's module is not merged yet)
    _LP = None


def _proof(name, who, look):
    s = getattr(_LP, name, None) or ()
    return bool(look) and (look in s or (who, look) in s)


def story_pic(who, look):
    """'characters/<id>.webp' (or Mandy's own) of our look id when this build has the file and it shows the person; else None."""
    if not look or not LOOK_ID.fullmatch(look) or _proof('BAD_PICS', who, look):
        return None
    pic = 'playas-mandy.webp' if look == 'mandy' else 'characters/%s.webp' % _PIC_AS.get(look, look)
    return pic if os.path.isfile(os.path.join(UI, pic)) else None


_HEADS = {}


def same_head(who, sg):
    """[{'id', 'look', 'name'}]: the other looks a card can be asked for that have this look's head (one face, two looks: the face
    finder cannot tell them apart), our page's looks only."""
    if not _HEADS:
        for w, k in ids():
            try:
                w2, s2 = _resolve(w, k)
            except CardError:
                continue
            lk = _ours().get((w2, s2))
            if lk is None or C._NOT.search(lk['name']):
                continue
            for h in C._heads_of(w2, CL.PRESETS[(w2, s2)]):
                row = {'id': s2, 'look': lk['id'], 'name': lk['name']}
                if row not in _HEADS.setdefault((w2, h), []):
                    _HEADS[(w2, h)].append(row)
    out = []
    for h in sorted(C._heads_of(who, CL.PRESETS[(who, sg)])):
        out += [r for r in _HEADS.get((who, h), ()) if r['id'] != sg and r not in out]
    return out


def _resolve(who, look):
    """(who, Save Garage's id) for a look id of the 3D list or our own id (characters: 'cesar' for 'cesar_navarro')."""
    if who not in WHO or not isinstance(look, str) or not LOOK_ID.fullmatch(look):
        raise CardError('bad_request', 'who' if who not in WHO else 'id')
    if (who, look) in CL.PRESETS:
        return who, look
    sg = C._SG.get((WHO.index(who), look))
    if sg and (who, sg) in CL.PRESETS:
        return who, sg
    sg = getattr(C, '_TAKEN', {}).get((who, look))           # 2026-12-22: a street look whose head a story look took (Sprunk Security: Chuck)
    if sg and (who, sg) in CL.PRESETS:
        return who, sg
    raise CardError('not_in_catalog', look)


def _clean(name):
    """A look's name without the table's marks (as characters._more writes them): '(F)', '(M, young)', '#3'."""
    n = re.sub(r'\s*\((?:F|M)(?:, \w+)?\)|\s*#\d+(?: \([0-9a-f]{8}\))?$|\bGay\b', '', name or '').replace('Finalchapter', 'Final Chapter')
    return re.sub(r'\s+', ' ', n).strip().replace("'", '’')


def _adult(kit, name):
    t = item_id._type_of(int(kit, 16))[0] or ''
    if ADULT_TYPE.match(t):
        return True
    swim = bool(name and re.search(r'\bswim|bikini', name, re.I))          # swim briefs are swimwear: a plain clothes row
    return bool(name and not swim and (ADULT_NAME.search(name) or C._NOT.search(name)))


def _place(kit, nth):
    g = int(kit, 16)
    s = item_id.kind_slot(item_id._type_of(g)[0], nth)
    if s is not None and '%08x' % s in SLOT_PLACE:
        return SLOT_PLACE['%08x' % s]
    x = npcindex.info(g)
    return GROUP_PLACE.get((x or {}).get('group'))


def _slot(kit, nth):
    """The wardrobe place (8 hex) this piece sits at on character nth, as the clothes pages have it (the boxes beside the figure and
    "one piece a place" go by it); None when it is not known."""
    p = npcwear.PIECES.get(kit)
    if p and p.get('slot'):
        return p['slot']
    s = item_id.kind_slot(item_id._type_of(int(kit, 16))[0], nth)
    if s is not None:
        return '%08x' % s
    import wear_now                                      # clothes no list has the model of: their place is known all the same
    return wear_now.place_of(nth, kit)


def _pic(kit):
    try:
        import neon_outfits as N
        return N.piece_pic(int(kit, 16)) or None
    except Exception:                                    # no picture list in this build: no picture, never an error
        return None


def _can(kit, who):
    """'shop': a piece of the wardrobe pages "Wear it now" takes in any save (wear_now.alone: one the game sells or gives the player);
    'npc': a piece of another character with drawing data for this character's body (npcwear: NPC clothes, Trial);
    'no': neither (the game shows a default piece instead, or nothing; a mission's piece goes on only in a save that has it)."""
    import wear_now
    g, x = int(kit, 16), wear_now.alone(WHO.index(who)).get(kit)
    if x and x[1] is None:
        return 'shop'
    p = npcwear.PIECES.get(kit)
    if p and (p.get('who') in (None, who) and item_id.made_for(g) in (None, who)):
        return 'npc'
    return 'no'


def _piece_name(who, kit, x=None):
    """The piece's name: npc_ids' (the looks' own lists), else item_id's (the game's item lists, Save Garage's names); a raw game
    name ('garment_s01_shadesround_mr1_002_003') gives way to the plain kind word of the NPC pieces' index or six.mics.dev's list."""
    x = x or npc_ids.piece(who, kit)
    g = int(kit, 16)
    name = item_id.N.OWN_NAMES.get(kit) or x.get('name') or item_id._name(g) or None
    if name and re.match(r'(?:garment|bodypart|groom|stock)_', name):
        k = item_id.N.known_ids().get(g)
        name = (npcindex.info(g) or {}).get('kind') or (k[2] if k and k[2] else None) or name
    return name


# places where one piece may stand in for a piece of the other: either wrist, a hat or a head wrap, a top or a base layer
NEXT_TO = [{'01add2ee', '0c065c44'}, {'a037e99f', '31ef8d0c', '54c8d2be'}, {'025dd593', '3edc3c10', 'f3c4b861'}, {'7b3af719', '75eb6957'}]


def _like(kit, who):
    """For a piece the game has no drawing data for (can 'no'): the pieces this character can show that come nearest, best first
    (anypiece.closest: the same style in another colour, else a near style), so a look can be dressed nearly as in the game:
    [{'id', 'state', 'name', 'slot', 'pic', 'src': 'shop' | 'npc', 'how': 'same' | 'near'}]. The same place first, never a piece of a
    place far from it (an ear hoop our list files with the rings), never an 18+ piece."""
    import anypiece
    slot, out = _slot(kit, WHO.index(who)), []
    for x in anypiece.closest(kit, 8):
        s = x['slot']
        if _adult(x['id'], x['name']) or _can(x['id'], who) != x['src'] or not s or slot and s != slot and not any({s, slot} <= g for g in NEXT_TO):
            continue
        out.append({'id': x['id'], 'state': x['state'], 'name': x['name'], 'slot': s, 'pic': x['pic'], 'src': x['src'], 'how': x['how']})
    out.sort(key=lambda x: (x['how'] != 'same', bool(slot) and x['slot'] != slot))
    return out[:5]


def _wear_row(who, kit, state):
    x = npc_ids.piece(who, kit, state)
    name = _piece_name(who, kit, x)
    row = {'id': kit, 'state': state, 'name': name, 'place': _place(kit, WHO.index(who)), 'slot': _slot(kit, WHO.index(who)), 'pic': _pic(kit),
           'can': _can(kit, who), 'role': x.get('role') or None}
    if row['can'] == 'shop':                             # the way of wearing the wardrobe takes (the look's own where it does)
        import wear_now
        row['state'] = wear_now.way_of(WHO.index(who), kit, state)
    if row['can'] == 'no' and row['role'] in (None, 'garment'):
        row['like'] = _like(kit, who)
    return row


def _part(p, lk, story):
    """The look's part in the game (PARTS)."""
    kind = (lk or {}).get('kind') or p.get('kind')
    if kind == 'monster':
        return 'monster'
    if story and story[3]:
        return 'mission' if not story[0] else 'story'
    if p.get('kind') != 'people':
        return 'story'
    words, model = (p.get('name') or '').lower(), (p.get('model') or '').lower()
    if re.search(r'police|sheriff|\bcop\b|trooper|swat|dispatch|correction|prison guard', words):
        return 'police'
    if model.startswith('g_') or re.search(r'\bgang\b|cartel|final ?chapter', words):
        return 'gang'
    if re.search(r'bar staff|bartender|bouncer|\bclub\b|\bdj\b|nightlife', words):
        return 'club'
    if model.startswith('s_') and re.search(r'shop|store|clerk|teller|barista|staff|cashier|vendor|food|deli|waffle|ammu', words):
        return 'shop'
    return 'street'


def _one(lst, *roles, beard=None):
    of = [x for x in lst if x['role'] in roles and (beard is None or x['beard'] == beard)]
    for x in sorted(of, key=lambda x: (not x['name'], TP.word(x['id']) == 'chops')):       # (two beards, like Delights DJ's stubble and moustache:
        # the one with a name; Wax's beard before his sideburns)
        return {'name': x['name'], 'id': x['id'], 'state': x['state']}
    return None


def npc_codes(who, sg):
    """2.2.0 the NPC's own hash codes: {'h8', 'h16', 'model'} (npc_code.codes), each None when not known."""
    import npc_code
    return npc_code.codes(who, sg)


def card(who, look):
    """The card of one look (module text). CardError: bad_request, not_in_catalog, npc_hidden (a look our page leaves out)."""
    who, sg = _resolve(who, look)
    n, p, lk = WHO.index(who), CL.PRESETS[(who, sg)], _ours().get((who, sg))
    if lk is None and C._NOT.search(p.get('name') or ''):
        raise CardError('npc_hidden', sg)
    key = '%s/%s' % (who, sg)
    story = (D.STORY.get(key) if D is not None else None)
    where = (D.WHERE.get(key) if D is not None else None) or ((), ())
    in3d = D.LOOKS.get(who, {}).get(sg) if D is not None else None
    name = lk['name'] if lk else _clean(p.get('name')) or sg
    other = []
    for x in (story[1] if story else '', _clean(p.get('name'))):
        if x and x.casefold() != name.casefold() and x not in other:
            other.append(x)
    # the face: every kit of its face group, with its role and name where a list has one
    face = []
    for kit, st in p.get('face') or ():
        x = npc_ids.piece(who, kit, st)
        nm = x.get('name') or None
        face.append({'id': kit, 'state': st, 'role': x.get('role') or None, 'name': nm,
                     'beard': (TP.word(kit) or ('beard' if LH.is_beard(who, kit) else '')) in LP.BEARD_WORDS})       # (2026-12-23 the game's own word)
    hair_kits = []
    for kit, st in p.get('hair') or ():
        x = npc_ids.piece(who, kit, st)
        hair_kits.append({'id': kit, 'state': st, 'role': x.get('role') or None, 'name': x.get('name') or None, 'beard': False})
    barber = LH.line(n, lk['id'] if lk else sg) or {}
    bparts = barber.get('parts') or {}
    # the look's own hair and beard (their names where a list has one), and beside them the barber's style and colour our
    # Characters page gives with this look (look_hair: the closest the barber has; its own line on that page's card)
    hair = _one(hair_kits, 'hair')
    if hair:
        hair['name'] = LP._called(who, hair['id']) or hair['name']
        hair['colour'] = next((x['name'] for x in hair_kits if x['role'] == 'haircolour' and x['name']), None)
        hair['barber'] = barber.get('hair') or None
    beard = _one(face, 'brows', 'beard', beard=True) or _one(hair_kits, 'beard')
    if beard:
        beard['name'] = LP._called(who, beard['id']) or beard['name']
        beard['barber'] = barber.get('beard') or None
    body = []
    for kit, st in p.get('body') or ():
        x = npc_ids.piece(who, kit, st)
        body.append({'id': kit, 'state': st, 'role': x.get('role') or None, 'name': x.get('name') or item_id._name(int(kit, 16)) or None})
    wears, left, outfit = [], 0, []
    for kit, st in p.get('outfit') or ():
        row = _wear_row(who, kit, st)
        if row['role'] not in (None, 'garment'):         # a lash or brow kit the table keeps with the clothes: the face's
            face.append({'id': kit, 'state': st, 'role': row['role'], 'name': row['name'], 'beard': False})
            outfit.append([kit, st])
            continue
        if _adult(kit, row['name']):
            left += 1
            continue
        del row['role']
        wears.append(row)
        outfit.append([kit, st])
    dressed = 0 < len(outfit) <= NPC_MAX['outfit']
    npc = {g: [[k, s] for k, s in p.get(g) or ()] for g in ('face', 'hair', 'body')}
    npc['outfit'] = outfit if dressed else []
    npc['name'] = name
    code = npc_encode(who, npc, dressed)
    srcs = [CREDIT_SRC[c] for c in (story[2] if story else '') if c in CREDIT_SRC]
    credit = list(srcs)
    # 2026-12-23 (lead): tattoo or make-up by the place the game names in the piece's own drawing record (tattoo_places.what);
    # Save Garage's roles only where that says nothing: for women its 'tattoo' rows are lipstick and eye shadow, its 'decal' rows the
    # real tattoos. 'armour' is clothes: in neither list. Each row tells its place ('part', '' unknown)
    def _what(x):
        w = _tp.what(x['id']) if _tp else ''
        if w:
            return w
        return 'tattoo' if x['role'] == 'tattoo' else 'makeup' if x['role'] in ('overlay', 'decal', 'makeup') else ''
    def _part_of(x):
        p_ = _tp.part(x['id']) if _tp else ''
        return p_ if re.fullmatch(r'[a-z]+', p_ or '') else ''
    seen_tm = set()
    tattoos, makeup = [], []
    for x in face + body:
        w = _what(x)
        if w not in ('tattoo', 'makeup') or x['id'] in seen_tm:
            continue
        seen_tm.add(x['id'])
        (tattoos if w == 'tattoo' else makeup).append({'id': x['id'], 'state': x['state'], 'name': x['name'], 'part': _part_of(x)})
    return {
        'id': sg, 'who': who, 'look': lk['id'] if lk else None, 'name': name, 'other': other,
        'kind': (lk or {}).get('kind') or ('people' if p.get('kind') == 'people' else 'monster' if p.get('kind') == 'monster' else 'story'),
        'hash': in3d[0] if in3d else None, 'in3d': bool(in3d), 'no3d': _proof('NO_3D', who, lk['id'] if lk else sg),
        'pic': story_pic(who, lk['id']) if lk else None, 'same': same_head(who, sg),
        'story': {'part': _part(p, lk, story), 'line': story[0] if story and story[0] else None,
                  'missions': [{'name': _MISSIONS[m][0], 'chapter': _MISSIONS[m][1]} for m in (story[3] if story else ()) if m in _MISSIONS],
                  'where': list(where[0]), 'jobs': list(where[1]), 'source': ' · '.join(srcs) or None},
        'face': {'head': _one(face, 'head'), 'pieces': [{k: v for k, v in x.items() if k != 'beard'} for x in face]},
        'eyes': _one(face, 'eyes'),
        'hair': hair,
        'brows': _one(face, 'brows', beard=False),
        'beard': beard,
        'makeup': makeup,
        'skin': [{'id': x['id'], 'state': x['state'], 'role': x['role'], 'name': x['name']} for x in face + body if x['role'] in ('complexion', 'skinset', 'bodydecal', 'hands', 'feet') and x['id'] not in seen_tm and (not _tp or _tp.what(x['id']) != 'armour')],
        'tattoos': tattoos,
        'wears': wears, 'left': left,
        'hashes': npc_codes(who, sg),
        'codes': {'npc': code, 'face': [k for k, _ in npc['face']], 'hair': [k for k, _ in npc['hair']],
                  'body': [k for k, _ in npc['body']], 'clothes': [k for k, _ in outfit]},
        'dressed': dressed,
        'tested': TESTED.get((lk or {}).get('seen')),
        'credit': credit,
        'trial': True,
    }


def piece_card(kit, who=None):
    """One clothes or hair id (8 hex, 0x optional) the clothes finder named: {'id', 'name', 'for' ('lucia' / 'jason' / None),
    'place', 'pic', 'can': {'lucia', 'jason'}, 'wearers', 'more', 'role', 'credit'}. CardError bad_request; an id no list here
    knows still gets its card with name None (the page says "not known"); an 18+ piece: npc_hidden."""
    m = re.fullmatch(r'\s*(?:0[xX])?([0-9a-fA-F]{8})\s*', kit) if isinstance(kit, str) else None
    if not m or (who is not None and who not in WHO):
        raise CardError('bad_request', 'piece')
    h, g = m.group(1).lower(), int(m.group(1), 16)
    body = item_id.made_for(g)
    w = who or body or 'lucia'
    x = npc_ids.piece(w, h)
    name = _piece_name(w, h, x)
    if _adult(h, name):
        raise CardError('npc_hidden', h)
    info = npcindex.info(g) or {}
    pic = _pic(h)
    return {'id': h, 'name': name, 'for': body, 'place': _place(h, WHO.index(w)), 'slot': _slot(h, WHO.index(w)), 'pic': pic,
            'can': {c: _can(h, c) for c in WHO}, 'wearers': [n for n in info.get('by') or () if not C._NOT.search(n)], 'more': info.get('more') or 0,
            'role': x.get('role') or None, 'credit': [], 'trial': True}


def wears(who, kits):
    """The clothes of an NPC built from ids ([[id, state], ...], at most 24): the same rows as a card's 'wears'. CardError bad_request."""
    ok = who in WHO and isinstance(kits, list) and 0 < len(kits) <= 24 and all(
        isinstance(x, list) and len(x) == 2 and all(isinstance(y, str) and HEX8.fullmatch(y) for y in x) for x in kits)
    if not ok:
        raise CardError('bad_request', 'kits')
    out = []
    for kit, state in dict(map(tuple, kits)).items():
        row = _wear_row(who, kit, state)
        if row.pop('role') in (None, 'garment') and not _adult(kit, row['name']):
            out.append(row)
    return out


def route(body):
    """POST /api/npc_card: {who, id} -> {'card'}; {piece, who?} -> {'piece'}; {who, kits} -> {'wears'}; {find, part?, who?, start?} ->
    {'found'} (npc_find: everyone by name, 2026-12-22). CardError for a refusal."""
    if not isinstance(body, dict):
        raise CardError('bad_request')
    if body.get('piece') is not None:
        return {'ok': True, 'piece': piece_card(body.get('piece'), body.get('who'))}
    if body.get('kits') is not None:
        return {'ok': True, 'wears': wears(body.get('who'), body.get('kits'))}
    import npc_find
    if body.get('find') is not None:
        return npc_find.route(body)
    if isinstance(body.get('id'), str) and npc_find.ID.fullmatch(body['id']):
        return {'ok': True, 'card': npc_find.card(body.get('who'), body['id'])}
    return {'ok': True, 'card': card(body.get('who'), body.get('id'))}
