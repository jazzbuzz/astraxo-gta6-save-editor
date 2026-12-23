# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these lines and every other credit in this file.
"""Build from IDs (Trial, editor 2.1.3; the owner: "I want my users to be ... very smooth to find other, to build their own like [NPC]",
"when they add like the hashes", "the same editors we are using ... not a new editor"). A list of piece ids as players share them
(Mic Scripts' lists on their Discord, a whole message pasted as it is) read into the look of another character for Lucia or Jason:
each piece sorted into Face, Hair, Body, Skin, Tattoos or Clothes, with what is known of it. NOTHING HERE WRITES A SAVE: such a
look is written by characters.apply (look 'npc'), the Characters writer with all its checks, exactly as the looks of its cards.
Astra XO's own code; the tables it reads are Save Garage's (engine/sgx164, engine/sgx, by NotHGM, GPL-3.0), VIce Studio's
(new_looks_data.py, by Loomirr, GPL-3.0) and six.mics.dev's clothes ids (engine/neon/clothes_ids.json, Mic Scripts, with permission).

READING (read(who, text))
  Every id of 8 hex digits in the text (0x or not; at most MAX_IDS), in its order, each once. A state written right after an id
  belongs to it ('· base', '· 0xED8CF9C6', '0x932B8C0A.0xED8CF9C6', 'state 0x...'); an id right after '->' or 'print' is what
  Mic's lists name as the decoration or the print of the piece before it, and no piece. Each id gets:
    'cat'    the part of the page: face (head, eyes, eye caps, teeth, brows, lashes and Jason's beards), hair (the hairstyle
             and its colours), body (hands, feet, build and the body's shape), skin (skin, skin details, make-up, body marks),
             tattoos, clothes; '' for an id that is none of these
    'role'   what our tables say it is (Save Garage's roles: head, eyes, shape ...; 'garment' for clothes)
    'name'   a name where a table has one
    'seen'   'own' (the character's own piece), 'looks' (the looks of our Characters page that wear it: 'by', best known
             first, at most SHOW, and 'more'), 'game' (a look of Save Garage's that our page leaves out, or the barber),
             'clothes' (a garment six.mics.dev or the game's item list knows), '' (never seen here)
    'ok'     it can go into the look: a piece our tables give a role and that a look of this character, the character's own data
             or the barber has (a hair colour with a role is enough: it is no part of a body); else 'why': 'unknown' (no table of
             ours knows it for this character: the writer could not place it, or it could be made for the other body, and "back to
             the own look" could not take it out again), 'other' (a piece of the other character), 'item' (a
             weapon, a car part, a phone item: no piece of a look), 'shop' (a tattoo or make-up the parlours and the salon
             sell: those go on with the Tattoo editor), 'state' (a state no look writes), 'child' (the head of a child),
             'private' (also a piece only looks the Characters page leaves out have), 'whole' (the head of a look written whole,
             Niko Bellic's recipe: only as its card), 'deco' (a decoration or a print of the piece before it), 'many' (past MAX_PIECES)
  'match': the look of our Characters page whose head is in the list and of which the list holds the most (its share, and
  'same' when the list is that look: every piece of its face, hair and body but its colour kits, and its clothes).
  'npc': the pieces that can go in, by group as the writer takes them ({'face', 'hair', 'body', 'outfit'}), and 'problems':
  why the whole look cannot go in yet ('no_head': no face; 'own_head': the character's own face, no other character's;
  'two_heads', 'two_eyes', 'two_hair', 'half_body': one hand or one foot only).
  2.1.17: each clothes piece also says 'shows' (_shows): it goes on with "With their clothes", or it is left out (no drawing data).
  'eyes' (2.1.17, Trial; a list with a face that is not the character's own): the eyes it can have instead (EYES below).

THE LOOK FOR THE WRITER (custom(who, npc))
  The page sends {'face', 'hair', 'body', 'outfit': [[id, state]], 'name'}; this checks it all again (nothing of the page is
  taken on trust) and gives the look as Save Garage's writer takes a look of his table ('src' 'gen': the player's own skin
  marks stay as for every generated look). Refused (NpcError, nothing written) unless: every piece of a group is one whose role
  puts it in that very group for this character and that a look of the game or the character's own data has (so the writer can
  place it and the way back can take it out); the state is base (a hairstyle may be in the state in which it is not drawn, as
  some looks have it); exactly one head, not the character's own and no child's; at most one eyes and one hairstyle (no eyes:
  the character's own, as the looks of VIce Studio get them); hands and feet together; no piece twice; at most MAX_PIECES in
  the groups and MAX_CLOTHES clothes, each a garment for this character's body. A hair colour or beard colour of the barber
  in it also goes into the barber's row (characters.py, WHAT ELSE IN THE SAVE), so the game shows it.
"""
import hashlib
import json
import re
import unicodedata

import characters as CH
import new_looks
from sgx import charlooksdata as CD, hairdata, items
from sgx164 import barber as BB, charlooks as CL

try:                                                         # the clothes ids of six.mics.dev (Mic Scripts), as typed codes find them
    import neon_outfits
except ImportError:                                          # pragma: no cover - always in a build
    neon_outfits = None
try:
    import npcindex
except ImportError:                                          # pragma: no cover
    npcindex = None
try:                                                         # 2.1.4: the item ids the clothes box knows (Save Garage 1.64.0's lists,
    import item_id                                           # the game's item database, NotHGM's hash database): one rule for both
except ImportError:                                          # pragma: no cover
    item_id = None

WHO = CH.WHO
MAX_TEXT = 20000                                             # characters of a pasted text read
MAX_IDS = 160                                                # ids read from one text
MAX_PIECES = 64                                              # face, hair and body pieces of one look
MAX_CLOTHES = 24
NAME_MAX = 40
SHOW = 3                                                     # looks named per piece
BASE = CL.BASE
HIDDEN_STATE = '612d31ea'                                    # a hairstyle in the state in which it is not drawn (new_looks.HIDDEN)
CHILD = frozenset({'2aeb9589', '802d1754', '383870c5', 'c645e647', 'd3167a24', '144e6ee3'})      # tools/gen_new_looks.py CHILD
PRIVATE = frozenset({'8c8f5410', '2a7a13a4'})                # the drawing groups of hair of the private parts (gen_new_looks PRIVATE)
CATS = ('face', 'hair', 'body', 'skin', 'tattoos', 'clothes')
CAT = {'head': 'face', 'eyes': 'face', 'eyecaps': 'face', 'teeth': 'face', 'brows': 'face', 'lashes': 'face',
       'hair': 'hair', 'haircolour': 'hair', 'hands': 'body', 'feet': 'body', 'build': 'body', 'shape': 'body',
       'complexion': 'skin', 'overlay': 'skin', 'decal': 'skin', 'skinset': 'skin', 'bodydecal': 'skin', 'tattoo': 'tattoos'}
NOT_PIECE = frozenset({'weapon', 'weapon_kit', 'attachment', 'camo', 'finish', 'phone_wallpaper', 'phone_case', 'phone_ringtone',
                       'phone_tint'})
SHOP = frozenset({'tattoo', 'makeup'})                       # sold by the parlours and the salon: written by the Tattoo editor
FIT = {'fr1': 'lucia', 'mr1': 'jason'}
_ID = re.compile(r'(?<![0-9A-Za-z])(?:0[xX])?([0-9a-fA-F]{8})(?![0-9A-Za-z])')
# the state of the id before it: after a middle dot ('· base', '• 0x...'), a full stop with nothing between ('0x...A.0x...'), or the
# word state; never after a comma, a bar or a space alone (those part one piece from the next in players' lists)
_STATE_AFTER = re.compile(r'(?:\s*[·•]\s*|\.|\s*,?\s*\bstate\s*:?\s*)(?:(base)\b|(?:0[xX])?([0-9a-fA-F]{8})(?![0-9A-Za-z]))', re.I)
_DECO_BEFORE = re.compile(r'(?:->|→|=>|\bprint\s*:?)\s*$', re.I)


class NpcError(Exception):
    def __init__(self, code, detail=None):
        super().__init__(code)
        self.code, self.detail = code, detail


# ---------------------------------------------------------------- reading a text
def parse(text):
    """[(id, state or None, 'deco' or None)] of a pasted text, in order, each id once (its first place)."""
    if not isinstance(text, str):
        raise NpcError('bad_request')
    t, out, seen, at = text[:MAX_TEXT], [], set(), 0
    while len(out) < MAX_IDS:
        m = _ID.search(t, at)
        if not m:
            break
        kit, at = m.group(1).lower(), m.end()
        st = _STATE_AFTER.match(t, at)
        state = None
        if st:
            state, at = (BASE if st.group(1) else st.group(2).lower()), st.end()
        deco = 'deco' if _DECO_BEFORE.search(t[max(0, m.start() - 12):m.start()]) else None
        if kit not in seen:                                  # (a state is never read as a piece of its own)
            seen.add(kit)
            out.append((kit, state, deco))
    return out


# ---------------------------------------------------------------- 2.1.10 saved NPCs: Kerosene lines and NPC dumps
# The owner, 2026-12-19 ("can't we build something that we start catching the specific character IDs ... we're gonna be the first";
# then "Yes, add it"): a street person is in no save (jankam's SARC0003 and six more, every section: only the story characters), but
# Kerosene (ACDevkit, MIT; a story-mode menu for the game's Xbox build on PC) keeps the person the player faces in saved_npcs.ini,
# one line each,
#     npc.<N>=<MODEL>|look:<K>,=<KIT>:<CATEGORY>,=<KIT>:<CATEGORY>,...
# and a PS5 menu's character dump (SixNG / Vice Outfit JSON) holds {"model_hash64", "name", "items": [{"item", "var"}],
# "hair_color_primary", "hair_color_secondary"}. Save Garage 1.65.0 (charlooksadd.py, kerosene-165) found what the fields are: a
# line's 2nd field is the kit's CATEGORY, never a state, so each kit of a line is at the base state; a dump's "var" is the kit's
# state. This is our own reader of the two formats (no code of his): it only hands the kits to read() as a pasted list of ids is
# handed, so every piece is placed by OUR tables and checked as any other (a category is never read as a piece). Untrusted text:
# capped (MAX_PASTE, MAX_PEOPLE, MAX_IDS a person), each kit and state exactly 8 hex digits, the model a name or a hash in shape;
# anything else is dropped, never fixed or guessed. A text that is neither is read as before (parse).
MAX_PASTE = 64000                                            # a whole saved_npcs.ini (20 people) fits
MAX_PEOPLE = 32
_KER = re.compile(r'^[ \t]*npc[ \t]*\.[ \t]*(\d{1,4})[ \t]*=[ \t]*([^|\r\n]{0,80}?)[ \t]*\|([^\r\n]*)$', re.I | re.M)
_KER_LOOK = re.compile(r'\s*look\s*:\s*(\d{1,6})\s*,?', re.I)
_KER_PAIR = re.compile(r'(?<![0-9A-Za-z])(?:0[xX])?([0-9a-fA-F]{8})\s*:\s*(?:0[xX])?([0-9a-fA-F]{8})(?![0-9A-Za-z])')
_MODEL_NAME = re.compile(r'[a-z][a-z0-9_]{2,63}')
_MODEL_HASH = re.compile(r'0x[0-9a-f]{1,16}')
_LABELS = {}


def _hex8(v):
    """An 8-hex-digit kit or state as text ('0x' or not, lower case), or None; 0 is none."""
    if isinstance(v, int) and not isinstance(v, bool):
        v = '%08x' % (v & 0xffffffff) if -0x80000000 <= v <= 0xffffffff else ''
    t = v.strip().lower() if isinstance(v, str) else ''
    t = t[2:] if t.startswith('0x') else t
    return t if re.fullmatch(r'[0-9a-f]{8}', t) and t != '00000000' else None


def _model(v):
    """A model as written in a paste: a model name (cs_vicki, a_f_y_...) or a 0x hash, lower case; '' for anything else."""
    t = v.strip().lower() if isinstance(v, str) else ''
    if _MODEL_HASH.fullmatch(t):
        return t if int(t, 16) else ''
    return t if _MODEL_NAME.fullmatch(t) else ''


def label(model):
    """Our name for a model (the Characters page's names, by its model key: cs_vicki -> Vicki), or ''."""
    if not _LABELS:
        for (_inv, key), name in sorted(CH._NAMES.items()):
            _LABELS.setdefault(key.lower(), name)
    m = model or ''
    keys = [m, re.sub(r'^(?:csb|cs|ig|hc)_', '', m)]
    if re.fullmatch(r'0x[0-9a-f]{8}', m):
        keys.append('ped_' + m[2:])
    return next((_LABELS[k] for k in keys if k in _LABELS), '')


def _dump(t):
    """The one person of an NPC dump (JSON), or None when the text is no such dump."""
    try:
        d = json.loads(t)
    except (ValueError, RecursionError):
        return None
    if not isinstance(d, dict) or not isinstance(d.get('items'), list):
        return None
    kits, seen = [], set()
    for it in d['items'][:MAX_IDS * 4]:
        if not isinstance(it, dict):
            continue
        kit = _hex8(it.get('item', it.get('kit')))
        if kit and kit not in seen and len(kits) < MAX_IDS:
            seen.add(kit)
            kits.append((kit, _hex8(it.get('var', it.get('state'))) or BASE))
    for key in ('hair_color_primary', 'hair_color_secondary', 'hair_colour_primary', 'hair_colour_secondary'):
        kit = _hex8(d.get(key))
        if kit and kit not in seen and len(kits) < MAX_IDS:
            seen.add(kit)
            kits.append((kit, BASE))
    if not kits:
        return None
    model = _model(d.get('model_hash64') if d.get('model_hash64') is not None else d.get('model'))
    return {'n': 1, 'model': model, 'label': label(model), 'look': None, 'name': _clean_name(d.get('name')), 'kits': kits, 'src': 'dump'}


def people(text):
    """The people of a pasted Kerosene file (or some of its lines), or of an NPC dump: [{'n', 'model', 'label', 'look', 'name',
    'kits': [(kit, state)], 'src': 'kerosene' | 'dump'}], [] when the text is neither (it is then read as a list of ids)."""
    if not isinstance(text, str):
        raise NpcError('bad_request')
    t = text[:MAX_PASTE].strip()
    if t[:1] == '{':
        d = _dump(t)
        return [d] if d else []
    out = []
    for m in _KER.finditer(t):
        if len(out) >= MAX_PEOPLE:
            break
        model, rest = _model(m.group(2)), m.group(3)
        lk = _KER_LOOK.match(rest)
        look = int(lk.group(1)) if lk else None
        kits, seen = [], set()
        for p in _KER_PAIR.finditer(rest[lk.end():] if lk else rest):
            kit = p.group(1).lower()                         # (p.group(2), the category, is never a piece)
            if kit != '00000000' and kit not in seen:
                seen.add(kit)
                kits.append((kit, BASE))
                if len(kits) >= MAX_IDS:
                    break
        if kits:
            out.append({'n': int(m.group(1)), 'model': model, 'label': label(model), 'look': look, 'name': '', 'kits': kits,
                        'src': 'kerosene'})
    return out


# ---------------------------------------------------------------- what our tables know
_KNOWN = {}


def _known(who):
    """{'by': {kit: [our looks' names, best known first]}, 'other': {kit} of Save Garage's other looks of this character (not on our
    cards), 'left': {kit} that only the looks our page leaves out have (characters._NOT), 'states': {kit: {states looks write}},
    'outfit': {kit} the clothes of looks, 'wear': {kit: [our looks' names]} of their clothes, 'whole': {the heads of looks written
    whole}}, for one character; read once."""
    if who not in _KNOWN:
        inv = WHO.index(who)
        by, states, outfit, wear = {}, {}, set(), {}
        for n, cid, sg, name, _seen in sorted(CH._TABLE, key=lambda x: CH.SEEN.index(x[4])):
            if n != inv:
                continue
            p = CL.PRESETS[(who, sg)]
            for g in CL.GROUPS:
                for k, s in p[g]:
                    if name not in by.setdefault(k, []):
                        by[k].append(name)
            for k, _ in p.get('outfit') or ():
                if name not in wear.setdefault(k, []):
                    wear[k].append(name)
        other, left = set(), set()
        for (w, sg), p in CL.PRESETS.items():
            if w == who and sg != 'own':
                out = (inv, sg) not in CH._OURS and bool(CH._NOT.search(p.get('name') or ''))     # a look the page leaves out
                for g in CL.GROUPS:
                    for k, s in p[g]:
                        states.setdefault(k, set()).add(s)
                        if k not in by:
                            (left if out else other).add(k)
                if not out:
                    outfit.update(k for k, _ in p.get('outfit') or ())
        heads = {k for n, cid, sg, *_ in CH._TABLE if n == inv and CL.PRESETS[(who, sg)].get('whole')
                 for k, _ in CL.PRESETS[(who, sg)]['face'] if _role(who, k) == 'head'}
        _KNOWN[who] = {'by': by, 'other': frozenset(other), 'left': frozenset(left - other - set(CD.OWN[who])), 'states': states,
                       'outfit': frozenset(outfit | set(wear)), 'wear': wear, 'whole': frozenset(heads)}
    return _KNOWN[who]


def _role(who, kit):
    return CD.OWN[who].get(kit) or CL.ROLES.get(kit)


def _private(kit):
    rec = CL.ALL_CACHE.get(kit)
    m = re.search(rb'"\$0xb53667be":\{"\$data":"0x([0-9a-f]{8})"\}', rec) if rec else None
    return bool(m and m.group(1).decode() in PRIVATE)


def _garment(who, kit):
    """(the body it is made for: 'lucia', 'jason' or 'other', its name) of a garment a table knows, else None."""
    h = int(kit, 16)
    e = items.ITEMS.get(h)
    if e and e.get('k') not in NOT_PIECE and e.get('k') not in SHOP and e.get('k') != 'hair':
        code = e.get('c', '')
        body = who if items.WHO_CODE[who] in code else 'other' if code else None
        return body, e.get('t') or e.get('n') or ''
    k = neon_outfits.known_ids().get(h) if neon_outfits is not None else None
    if k:
        return FIT.get(k[1], 'other'), k[2]
    n = npcindex.info(kit) if npcindex is not None else None
    if n:
        return n.get('body') or 'other', n.get('kind') or ''
    # 2.1.4: a garment of the game's item database, of Save Garage's own list of other characters' pieces (1.64.0) or one the hash
    # database names (item_id.known and its body rule, made_for): whose body it is made for, else 'other'
    if item_id is not None and item_id.known(h) and not item_id.not_clothing(h):
        return item_id.made_for(h) or 'other', item_id._name(h) or ''
    return None


def _hashdb_kind(kit):
    """2.1.4: what NotHGM's hash database says an id is when it is no piece of a look: 'weapon', 'vehicle', 'phone' or 'item', else
    None (a garment, hair, a tattoo or make-up, or a row without a grade: those go by our own tables)."""
    x = item_id.hashdb(int(kit, 16)) if item_id is not None else None
    k = item_id.hashdb_kind(x[0]) if x else None
    return k if k in ('weapon', 'vehicle', 'phone', 'item') else None


def _name(who, kit, role):
    n = hairdata.NAMES.get(int(kit, 16))
    if n:
        return n
    if role in ('hair', 'haircolour', 'brows', 'lashes') or CL._bkind(who, kit):
        try:
            n = BB.name(kit) or ''
        except Exception:                                    # noqa: BLE001 - a name is only shown
            n = ''
        if n:
            return n
    x = item_id.hashdb(int(kit, 16)) if item_id is not None else None
    return x[1] if x else ''                                 # 2.1.4: the game's own text, from the hash database (a graded row)


def piece(who, kit, state=None, deco=None):
    """What is known of one id for this character (module text, READING)."""
    other = WHO[1 - WHO.index(who)]
    k = _known(who)
    out = {'id': kit, 'state': state or BASE, 'cat': '', 'role': '', 'name': '', 'seen': '', 'ok': False}
    if deco:
        return dict(out, why='deco')
    e = items.ITEMS.get(int(kit, 16))
    if e and e.get('k') in NOT_PIECE:
        return dict(out, role=e['k'], name=e.get('t') or '', why='item')
    role = _role(who, kit)
    group = CL.group_of(who, kit)
    if e and e.get('k') in SHOP and not role:
        return dict(out, cat='tattoos' if e['k'] == 'tattoo' else 'skin', role=e['k'], seen='game', why='shop')
    if role or (group and (kit in k['by'] or kit in k['other'] or _barber(who, kit))):
        cat = CAT.get(role or '') or {'face': 'face', 'hair': 'hair', 'body': 'body'}.get(group, '')
        if role in ('tattoo', 'decal'):                      # 2026-12-23: what it is by its place in the game (tattoo_places): the women's role
            import tattoo_places as TP                       # 'tattoo' is make-up, their 'decal' real tattoos. Only the category shown; where
            cat = {'tattoo': 'tattoos', 'makeup': 'skin'}.get(TP.what(kit), cat)     # it goes in the look stays its group's
        x = dict(out, cat=cat, role=role or group, name=_name(who, kit, role))
        by = k['by'].get(kit, [])
        x['seen'] = 'own' if kit in CD.OWN[who] else 'looks' if by else 'game' if (kit in k['other'] or _barber(who, kit)) else ''
        if by:
            x['by'], x['more'] = by[:SHOW], max(0, len(by) - SHOW)
        if kit in CHILD:
            return dict(x, why='child')
        if _private(kit) or kit in k['left']:                # (only looks the Characters page leaves out have it: not offered)
            return dict(x, why='private')
        if kit in k['whole']:                                # the head of a recipe written whole (Niko Bellic): only as its card
            return dict(x, why='whole')
        if kit not in CD.OWN[who] and kit not in k['by'] and kit not in k['other'] and not _barber(who, kit):
            mine = _known(other)
            if kit in CD.OWN[other] or kit in mine['by'] or kit in mine['other']:
                return dict(x, why='other')
            if role != 'haircolour':                         # a hair colour is no part of a body: it goes on any hair; anything
                return dict(x, why='unknown', **_never([role] if role in CL.GROUP and kit not in CHILD else []))
                # else no look of this character has could be made for the other body (2.1.4: never seen on this character:
                # Use anyway as what its role says, USE ANYWAY below)
        if group is None or role and CL.GROUP.get(role) != group:
            return dict(x, why='unknown')                    # (the writer would put it where its role does not say)
        st = state or BASE
        if st != BASE and not (st == HIDDEN_STATE and CL.is_style_kit(who, kit)) and st not in k['states'].get(kit, ()):
            return dict(x, why='state')
        return dict(x, ok=True, state=st)
    g = _garment(who, kit)
    if g:
        body, name = g
        x = dict(out, cat='clothes', role='garment', name=name, seen='clothes', state=state or BASE)
        if k['wear'].get(kit):
            x['seen'], x['by'], x['more'] = 'looks', k['wear'][kit][:SHOW], max(0, len(k['wear'][kit]) - SHOW)
        if body != who:
            return dict(x, why='other')
        return dict(x, ok=True)
    mine = _known(other)
    if kit in CD.OWN[other] or kit in mine['by'] or kit in mine['other']:
        return dict(out, cat=CAT.get(_role(other, kit) or '', ''), role=_role(other, kit) or '', why='other')
    ani = _animal(kit)                                       # 2026-12-23: an animal's piece of the game (animals_data.XENO_PARTS): named, never
    if ani:                                                  # 'Use anyway' (no drawing record of it here: it would draw nothing, animals.py)
        return dict(out, cat='animal', role=ani[1], name=ani[0], why='animal')
    kind = _hashdb_kind(kit)                                 # 2.1.4: a weapon, a car part, a phone item ... by the hash database
    if kind:
        return dict(out, role=kind, name=item_id.hashdb(int(kit, 16))[1], why='item')
    if kit in CHILD or _private(kit):
        return dict(out, why='unknown')
    return dict(out, why='unknown', **_never(ANYWAY))         # 2.1.4: nothing knows it: Use anyway as any part (USE ANYWAY)


_ANIMALS = {}


def _animal(kit):
    """(name, part) of an animal's piece of the game's animal models (animals_data.XENO_PARTS: 1,240 codes), or None."""
    if not _ANIMALS:
        import animals
        import animals_data
        got = {}
        for model, part, _, codes in animals_data.XENO_PARTS:
            for k in codes:
                got.setdefault(k.lower(), (animals._xeno_name(model, part), part))
        _ANIMALS.update(got or {'': None})
    return _ANIMALS.get(kit.lower())


# ---------------------------------------------------------------- USE ANYWAY (2.1.4, Trial)
# The owner (through the lead, 2026-12-18): "maybe sometimes they get [IDs] from other people ... not identified in our tool ... say
# like never seen, but use anyways ... you can confirm". An id no table of ours places for this character ('unknown') may go into
# the look anyway as the part the user picks ('anyway': the parts it may be; one whose role our tables know only as that role):
# the parts the look writer places (charlooks GROUP: face, hair, body) and clothes (the outfit worn). custom() takes it only with
# that pick ('anyway' {id: part}), at the base state, at most ANYWAY_MAX of them; characters.apply only where "back to the own
# look" gives the save back byte for byte (the own look is on, or this save's own copy is kept: characters._wants). Still
# refused: weapons, car parts, phone items (item), the other character's pieces (other), a child's head, the hair of the private
# parts, a state, a decoration, and everything the writer's own checks and read-back refuse.
ANYWAY = {**CL.GROUP, 'garment': 'outfit'}                  # part -> where the writer puts it
ANYWAY_MAX = 8


def _never(parts):
    return {'never': True, 'anyway': [p for p in ANYWAY if p in parts]}


def _barber(who, kit):
    return any(o.get('id') == kit for lst in BB.OFFER.get(who, {}).values() for o in lst)


# ---------------------------------------------------------------- the look and the match
def _groups(who, pieces):
    """{'face', 'hair', 'body', 'outfit'}: the pieces that can go in, in the writer's groups, in their order."""
    out = {'face': [], 'hair': [], 'body': [], 'outfit': []}
    for x in pieces:
        if not x['ok']:
            continue
        if x.get('used'):                                    # 2.1.4 Use anyway: where the part the user picked goes
            out[ANYWAY[x['used']]].append([x['id'], x['state']])
        elif x['cat'] == 'clothes':
            out['outfit'].append([x['id'], x['state']])
        else:
            out[CL.group_of(who, x['id'])].append([x['id'], x['state']])
    return out


def _problems(who, look, extra=None):
    """extra (2.1.4 USE ANYWAY): {id: the part the user picked} of the never-seen pieces, which no table gives a role."""
    role = lambda k: (extra or {}).get(k) or _role(who, k)  # noqa: E731
    roles = [role(k) if not CL.is_style_kit(who, k) else 'hair' for g in CL.GROUPS for k, _ in look[g]]
    heads = [k for k, _ in look['face'] if role(k) == 'head']
    out = []
    if not heads:
        out.append('no_head')
    elif len(heads) > 1:
        out.append('two_heads')
    elif CD.OWN[who].get(heads[0]) == 'head':
        out.append('own_head')
    if roles.count('eyes') > 1:
        out.append('two_eyes')
    if roles.count('hair') > 1:
        out.append('two_hair')
    if roles.count('hands') > 1 or roles.count('feet') > 1 or ('hands' in roles) != ('feet' in roles):
        out.append('half_body')
    if sum(len(look[g]) for g in CL.GROUPS) > MAX_PIECES or len(look['outfit']) > MAX_CLOTHES:
        out.append('many')
    return out


def _plain(p, who):
    """A look's kits of the three groups that are not colours, and not the character's own."""
    return {k for g in CL.GROUPS for k, _ in p[g] if k not in CD.OWN[who] and _role(who, k) != 'haircolour' and not CL._bkind(who, k) in ('colour', 'beardColour', 'shade')}


def match(who, look):
    """The look of our Characters page whose head is among the pieces and of which they hold the most, or None (module text)."""
    inv = WHO.index(who)
    have = {k for g in CL.GROUPS for k, _ in look[g]}
    best = None
    for k in have:
        cid = CH._HEADS[inv].get(k)
        if not cid:
            continue
        p = CH._preset(inv, cid)
        if (inv, cid) in CH._ONLY:                           # 2.2.0 FACES AND HEADS: the card is that face and nothing else
            p = dict(p, hair=(), body=(), outfit=())
        mine, got = _plain(p, who), _plain(look, who)
        share = len(mine & got) / len(mine) if mine else 0.0
        if best is None or share > best['share']:
            name = CH._NAMES[(inv, cid)]
            out = {k2 for k2, _ in look['outfit']}
            theirs = {k2 for k2, _ in p.get('outfit') or ()}
            best = {'id': cid, 'name': name, 'share': round(share, 3), 'missing': sorted(mine - got), 'extra': sorted(got - mine),
                    'clothes': bool(theirs) and theirs <= out, 'same': mine == got and out <= theirs}
    return best


def _picks(anyway):
    """2.1.4 USE ANYWAY: the page's {id: part} for never-seen pieces, checked for its shape (NpcError bad_request), or {}."""
    if anyway is None:
        return {}
    if not isinstance(anyway, dict) or len(anyway) > ANYWAY_MAX or not all(
            isinstance(k, str) and re.fullmatch(r'[0-9a-f]{8}', k) and isinstance(v, str) and v in ANYWAY for k, v in anyway.items()):
        raise NpcError('bad_request')
    return dict(anyway)


# ---------------------------------------------------------------- 2.1.17 EYES (Trial)
# Players proved on a PS5 (2026-12-20, through the owner) that PG Tattoo Artist's eyes became blue when her look was written with
# Sam Billysgang's eye kit 56fa904d in the place of her own 854153b3: the look writer wore the new kit in the records with a face
# and in the worn record, with its render-cache entry, as it does for any eye kit of a list (custom(), charlooks). So Build from
# IDs offers other eyes for a list with a face (not the character's own face: "not yet"):
#   the choices  the eye kits (role 'eyes') made for this character's body (fr1 Lucia, mr1 Jason): every look that wears the kit
#                is of that body (none wears one of both; a kit no look wears is left out, its body unknown), it can go in (piece()
#                'ok'), and its drawing record is known (CL.ALL_CACHE; the writer wears no kit without one). The colour of an eye kit
#                is the texture of its base state, the Albedo of state 44e21c90 in that record, not a tint: one choice a texture,
#                its kit the one the best-known character of that texture wears (a look of our Characters page first; then a story
#                character as the game has it, a look of Save Garage's from saves, the game or the community (Mandy, Billy,
#                Halifax ...); then another story or cast look; then a street person; then the rest; then the best known as _known
#                orders our looks, then the page's order), and named after that character ('name', the card's name without
#                brackets and marks; the page says "<name>'s eyes"). Never a kit of a look written whole (CL.RECIPE: Niko Bellic's
#                8ef98587, whose record in the confirmed recipe is not the one the writer has for it): another wearer of its
#                texture stands for it ('n' still counts it); a texture of such kits only is no choice.
#                No colour is named but the one players saw: the texture of 56fa904d is 'blue', its kit 56fa904d itself on Lucia
#                ('ps5': seen on a PS5); on Jason a kit of the same texture, if there is one (not tried on a PS5 yet).
#                [{'kit', 'name', 'blue', 'ps5', 'n' (the eye kits of that texture)}]: blue first, then the most kits first.
#   read(eyes=)  the kit picked goes in the place of the list's eye kit, as a piece 'picked' with 'was' (the kit it replaces);
#                another eye kit of the list then stays out (why 'eyes'; a never-seen one put in with Use anyway loses its
#                'anyway': it would only stay out again); a list without one gets it after its head. Anything but a choice for
#                this character is a bad request; a list without a face keeps its pieces as they are.
#   'eyes'       {'now': the eye kit of the look (the pick, else the list's own or None), 'own': the list's own, 'choices'}.
EYES_BLUE = '56fa904d'                                       # Sam Billysgang's eyes: blue on a PS5 (players, 2026-12-20)
K_STATES, K_STATE_NAME, K_ASSET, K_ALBEDO = '$0xebacf18c', '$0x3eaddcd7', '$0xe7cb9e1b', '$0xead733fc'   # States, StateName, Asset, Albedo
RECIPE_KITS = frozenset(k for r in CL.RECIPE.values() for k in getattr(r, 'CACHE_KITS', ()))   # the kits of looks written whole
_EYES = {}


def _albedo(kit):
    """The texture of a kit's base state: the Albedo of state 44e21c90 in its drawing record (CL.ALL_CACHE), or None."""
    rec = CL.ALL_CACHE.get(kit)
    try:
        d = json.loads(rec) if rec else None
    except (ValueError, RecursionError):
        return None
    states = d.get(K_STATES) if isinstance(d, dict) else None
    for s in states if isinstance(states, list) else ():
        if isinstance(s, dict) and s.get(K_STATE_NAME) == {'$data': '0x' + BASE}:
            a = s.get(K_ASSET).get(K_ALBEDO) if isinstance(s.get(K_ASSET), dict) else None
            v = a.get('$data') if isinstance(a, dict) else None
            return v[2:] if isinstance(v, str) and re.fullmatch(r'0x[0-9a-f]{16}', v) and int(v, 16) else None
    return None


def _eye_name(name):
    """A character's name for "<name>'s eyes": without what is in brackets, emoji and marks (JOH Hostess (blonde, fit): JOH Hostess)."""
    s = re.sub(r'\s*\([^)]*\)', '', name if isinstance(name, str) else '')
    return _clean_name(''.join(c for c in s if unicodedata.category(c)[0] in 'LMNZ' or c in "’'.-&"))


def _eye_wearers(who):
    """({eye kit: [(rank, name)] of the looks of this character that wear it}, {eye kit: {the characters whose looks wear it}})."""
    inv = WHO.index(who)
    ours = {(x[0], x[2]): (i, x[3], x[4]) for i, x in enumerate(CH._TABLE)}       # (inv, his id): (the page's order, name, seen)
    wear, bodies = {}, {}
    for (w, sg), p in CL.PRESETS.items():
        if sg == 'own':
            continue
        for k, _ in p.get('face') or ():
            if CL.ROLES.get(k) != 'eyes':
                continue
            bodies.setdefault(k, set()).add(w)
            o = ours.get((inv, sg)) if w == who else None
            name = o[1] if o else re.sub(r'\s*#\d+(?: \([0-9a-f]{8}\))?$|\bGay\b', '', p.get('name') or '')
            if w != who or not _eye_name(name) or not o and CH._NOT.search(name):
                continue
            kind = 0 if p.get('src') in ('save', 'game', 'community') else 1 if p.get('kind') in ('story', 'cast') else 2 if p.get('kind') == 'people' else 3
            seen = CH.SEEN.index(o[2]) if o and o[2] in CH.SEEN else len(CH.SEEN)
            wear.setdefault(k, []).append(((o is None, kind, seen, o[0] if o else len(CH._TABLE), _eye_name(name).lower(), k), _eye_name(name)))
    return wear, bodies


def eye_choices(who):
    """{'choices': [{'kit', 'name', 'blue', 'ps5', 'n'}], 'kits': {kit: its choice}} for one character (module text, EYES); read once."""
    if who not in _EYES:
        wear, bodies = _eye_wearers(who)
        groups = {}
        for k in wear:
            if bodies.get(k) == {who} and k not in CD.OWN[who] and k in CL.ALL_CACHE and piece(who, k)['ok']:
                tex = _albedo(k)
                if tex:
                    groups.setdefault(tex, []).append(k)
        blue, out = _albedo(EYES_BLUE), []
        for tex, ks in groups.items():
            can = [k for k in ks if k not in RECIPE_KITS]        # (no kit of a look written whole stands for its texture)
            if not can:
                continue
            (_, name), kit = (min(wear[EYES_BLUE]), EYES_BLUE) if EYES_BLUE in can else min((min(wear[k]), k) for k in can)
            out.append({'kit': kit, 'name': name, 'blue': tex == blue, 'ps5': kit == EYES_BLUE, 'n': len(ks)})
        out.sort(key=lambda c: (not c['blue'], -c['n'], c['name'].lower(), c['kit']))
        _EYES[who] = {'choices': out, 'kits': {c['kit']: c for c in out}}
    return _EYES[who]


def _eyes_put(who, pieces, kit, used):
    """The pieces with the eye kit picked in the place of the list's eye kit (module text, EYES); `used` (USE ANYWAY) loses an id
    that was put in as eyes and goes now."""
    mine, out, done = dict(piece(who, kit), picked=True), [], False
    for x in pieces:
        if not (x['ok'] and x['role'] == 'eyes'):
            out.append(x)
            continue
        used.pop(x['id'], None)
        if done:                                             # (one pair of eyes: the pick; no Use anyway: it would stay out again)
            x = dict(x, ok=False, why='eyes')
            x.pop('used', None)
            x.pop('anyway', None)
            out.append(x)
        else:
            out.append(dict(mine, was=x['id']))
            done = True
    if not done:                                             # (no eyes in the list: the pick after its head)
        out.insert(next((i + 1 for i, x in enumerate(out) if x['ok'] and x['role'] == 'head'), len(out)), mine)
    return out


def _any_lines(text):
    """2026-12-22 Paste anything (engine/anypiece.py lines): a text with a form the list reader does not read (a six.mics.dev link
    or line, a number, 16 hex digits, item/state, a model's name) is read as the ids it names, one '0x<id>[.0x<state>]' a line;
    any other text as it is."""
    try:
        import anypiece
        got = anypiece.lines(text)
    except Exception:                                        # noqa: BLE001 - the new reader never takes the old one away
        got = None
    return text if got is None else got


def read(who, text, anyway=None, pick=None, eyes=None):
    """The pasted text read for character who (module text, READING): {'who', 'pieces', 'counts' {cat: n}, 'npc', 'problems',
    'match', 'left' (how many ids were past MAX_IDS: 0)}. anyway (2.1.4 USE ANYWAY): {id: part} the user picked for never-seen
    pieces: such a piece goes in as that part ('used', 'never' True) when it may ('anyway' of piece()) and is at the base state;
    'npc' then has 'anyway' {id: part}, as custom() takes it.
    2.1.10 SAVED NPCS: a Kerosene file or line, or an NPC dump (people()), is read as the list of the kits of ONE person: the one at
    place pick (0 when none is given; NpcError bad_request past the last), and the answer also has 'people' [{'n', 'model', 'label',
    'look', 'name', 'count'}] (all of them, for the page to offer), 'pick' and 'src' ('kerosene' or 'dump').
    2.1.17 EYES: eyes, the eye kit picked under Eyes (a choice of eye_choices, else NpcError bad_request), goes in the place of the
    list's eye kit; a list with a face that is not the character's own has 'eyes' {'now', 'own', 'choices'} (module text, EYES)."""
    if who not in WHO:
        raise NpcError('bad_request')
    picks = _picks(anyway)
    if eyes is not None and (not isinstance(eyes, str) or eyes not in eye_choices(who)['kits']):
        raise NpcError('bad_request')
    folks = people(text)
    if folks:
        pick = 0 if pick is None else pick
        if not isinstance(pick, int) or isinstance(pick, bool) or not 0 <= pick < len(folks):
            raise NpcError('bad_request')
        got = [(k, s, None) for k, s in folks[pick]['kits']]
    else:
        got = parse(_any_lines(text))
    pieces, n, used = [], 0, {}
    for kit, state, deco in got:
        x = piece(who, kit, state, deco)
        part = picks.get(kit)
        if not x['ok'] and part and part in (x.get('anyway') or ()) and (state or BASE) == BASE and len(used) < ANYWAY_MAX:
            x = dict(x, ok=True, used=part, role=part, cat='clothes' if part == 'garment' else CAT.get(part, ''), state=BASE, why=None)
            used[kit] = part
        if x['ok'] and x['cat'] != 'clothes':
            n += 1
            if n > MAX_PIECES:
                x = dict(x, ok=False, why='many')
                used.pop(kit, None)
        pieces.append(x)
    look = _groups(who, pieces)
    face = not {'no_head', 'own_head'} & set(_problems(who, look, used))     # 2.1.17 EYES: a face of another character
    own_eyes = next((x['id'] for x in pieces if x['ok'] and x['role'] == 'eyes'), None)
    if eyes and face:
        pieces = _eyes_put(who, pieces, eyes, used)
        look = _groups(who, pieces)
    _shows(who, pieces, look['outfit'])                      # 2.1.17: which clothes can show (characters.py LOOK CLOTHES THAT SHOW)
    counts = {c: sum(1 for x in pieces if x['cat'] == c) for c in CATS}
    npc = dict(look, anyway=used) if used else look
    out = {'who': who, 'pieces': pieces, 'counts': counts, 'npc': npc, 'problems': _problems(who, look, used), 'match': match(who, look)}
    if face:                                                 # 2.1.17 EYES
        out['eyes'] = {'now': eyes or own_eyes, 'own': own_eyes, 'choices': [dict(c) for c in eye_choices(who)['choices']]}
        import look_skin                                     # 2026-12-23 MATCH BODY TO FACE: a list without a body skin of its own: the
        if not any(look_skin.fits(who, k) for k, _ in look.get('body') or ()):      # colour of its face (the page shows the switch)
            sk = look_skin.by_face(WHO.index(who), look.get('face') or ())
            if sk and sk.get('tone'):
                out['skinTone'] = sk['tone']
    if folks:                                                # 2.1.10 SAVED NPCS
        out.update(people=[{'n': f['n'], 'model': f['model'], 'label': f['label'], 'look': f['look'], 'name': f['name'],
                            'count': len(f['kits'])} for f in folks], pick=pick, src=folks[pick]['src'])
    return out


def _shows(who, pieces, outfit):
    """2.1.17 (characters.py LOOK CLOTHES THAT SHOW): each clothes piece read gets 'shows': True when it goes on with "With their
    clothes" (engine/npcwear.py has its drawing record for this body: characters._fit of the look's clothes), else False (left
    out: no drawing data, so the character's own clothes stay there)."""
    on = {k for k, _ in CH._fit(WHO.index(who), p={'outfit': outfit})[0]}
    for x in pieces:
        if x['cat'] == 'clothes':
            x['shows'] = bool(x['ok']) and x['id'] in on


def _clean_name(name):
    s = re.sub(r'[\x00-\x1f\x7f-\x9f​-‏ -‮⁦-⁩﻿<>]', ' ', name if isinstance(name, str) else '')
    return re.sub(r'\s+', ' ', s).strip()[:NAME_MAX]


def custom(who, npc):
    """The look characters.apply writes for a list the page sends (module text, THE LOOK FOR THE WRITER), or NpcError."""
    if who not in WHO or not isinstance(npc, dict) or set(npc) - {'face', 'hair', 'body', 'outfit', 'name', 'anyway'}:
        raise NpcError('bad_request')
    asked = npc.get('anyway', {})                            # 2.1.4 USE ANYWAY: {id: part} of never-seen pieces, checked below
    if not isinstance(asked, dict) or len(asked) > ANYWAY_MAX or not all(
            isinstance(k, str) and re.fullmatch(r'[0-9a-f]{8}', k) and isinstance(v, str) and v in ANYWAY for k, v in asked.items()):
        raise NpcError('bad_request')
    look, every, extra = {}, [], {}
    for g in ('face', 'hair', 'body', 'outfit'):
        lst = npc.get(g, [])
        if not isinstance(lst, list) or len(lst) > (MAX_CLOTHES if g == 'outfit' else MAX_PIECES):
            raise NpcError('bad_request')
        look[g] = []
        for x in lst:
            if not isinstance(x, list) or len(x) != 2 or not all(isinstance(y, str) and re.fullmatch(r'[0-9a-f]{8}', y) for y in x):
                raise NpcError('bad_request')
            p = piece(who, x[0], x[1])
            if not p['ok'] and x[0] in asked:                # never seen, put in as the part the user picked (engine-checked)
                part = asked[x[0]]
                if part not in (p.get('anyway') or ()) or ANYWAY[part] != g or x[1] != BASE:
                    raise NpcError('refused', '%s: %s' % (x[0], 'anyway_' + part))
                extra[x[0]] = part
                look[g].append((x[0], BASE))
                every.append(x[0])
                continue
            if not p['ok']:
                raise NpcError('refused', '%s: %s' % (x[0], p.get('why')))
            if x[0] in asked:                                # a piece that is known needs no pick
                raise NpcError('refused', '%s: known' % x[0])
            if (g == 'outfit') != (p['cat'] == 'clothes') or g != 'outfit' and CL.group_of(who, x[0]) != g:
                raise NpcError('refused', '%s: not %s' % (x[0], g))
            look[g].append((x[0], p['state']))
            every.append(x[0])
    if len(every) != len(set(every)) or set(asked) - set(extra):
        raise NpcError('refused', 'twice' if len(every) != len(set(every)) else 'anyway')
    if not any(_role(who, k) == 'eyes' or extra.get(k) == 'eyes' for k, _ in look['face']):
        eyes = next(k for g in CL.GROUPS for k in CL.OWN_LOOK[who][g] if CD.OWN[who].get(k) == 'eyes')
        look['face'].append((eyes, BASE))                    # (as the looks of VIce Studio without eyes get them)
    # 2.2.0: a body without hands and feet (a list with body shapes only) keeps the character's own two: the look's body takes the
    # place of the whole one, and no look of the game is without them
    if look['body'] and not any((_role(who, k) or extra.get(k)) in ('hands', 'feet') for k, _ in look['body']):
        look['body'] += [(k, BASE) for k in CL.OWN_LOOK[who]['body'] if CD.OWN[who].get(k) in ('hands', 'feet')]
    bad = _problems(who, look, extra)
    if bad:
        raise NpcError('refused', bad[0])
    if sum(len(look[g]) for g in CL.GROUPS) > MAX_PIECES:
        raise NpcError('refused', 'many')
    key = hashlib.sha256(repr((who, [look[g] for g in ('face', 'hair', 'body', 'outfit')]) + ((sorted(extra.items()),) if extra else ())).encode()).hexdigest()[:12]
    p = {'id': 'npc_' + key, 'who': who, 'name': _clean_name(npc.get('name')) or 'NPC', 'model': '', 'fit': 'fr1' if who == 'lucia' else 'mr1',
         'about': '', 'src': 'gen', 'gen': True, 'kind': 'npc', 'outfits': 1,
         **{g: [list(x) for x in look[g]] for g in CL.GROUPS}, 'outfit': [list(x) for x in look['outfit']]}
    p['worn'], p['faceOnly'] = CL.worn_of(p), CL.face_only(p)
    if extra:                                                # 2.1.4: the never-seen pieces and the parts picked for them
        p['anyway'] = dict(sorted(extra.items()))
        if any(extra.get(k) in ('hands', 'feet') for k, _ in look['body']):
            p['faceOnly'] = False                            # (a body of its own: hands and feet the user put in)
        for k, part in extra.items():                        # the writer places a kit of no role by the group of the looks that hold
            if ANYWAY[part] in CL.GROUPS:                    # it (charlooks.group_of: _PRESET_KITS), and "back" takes such a kit out:
                CL._PRESET_KITS.setdefault(k, ANYWAY[part])  # so the picked part's group, for this run of the editor
    if tuple(new_looks.HIDDEN[who]) in {tuple(x) for x in look['hair']}:      # no hair: the hairstyle that is not drawn (characters._tidy)
        p['hidden'] = True
    rows = {}
    for kind, grp in (('colour', 'hair'), ('beardColour', 'face')):
        ids = {o['id'] for o in BB.OFFER.get(who, {}).get(kind, []) if o.get('source') == 'barber'}
        got = [k for k, _ in look[grp] if k in ids]
        if len(got) == 1:
            rows[kind] = got[0]
    if rows:
        p['rows'] = rows
    return p


def same_as_card(who, npc):
    """The id of the look of our Characters page that this list IS (match 'same'), or None: such a list goes in as that card."""
    look = {g: [tuple(x) for x in npc.get(g, [])] for g in ('face', 'hair', 'body', 'outfit')}
    m = match(who, look)
    return m['id'] if m and m['same'] else None


NEW_HIDDEN = new_looks.HIDDEN                               # (for the tests: the hidden hairstyle of each character)
