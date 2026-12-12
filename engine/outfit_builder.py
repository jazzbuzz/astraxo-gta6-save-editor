"""The new Outfit editor's data (Trial, 2026-12-11, the owner on Save Garage's Outfit editor: "lets do the same and bring
everything ... inside our loader and even more organized and very user friendly"). READ ONLY: nothing here writes a save or
decides what may be written.

POST /api/outfit_studio {slot, who} (app.outfit_studio_read) keeps everything engine/outfit_studio.py gives and adds build()'s keys:

  cats    [{id, n}]          the picker's categories, in its order (npc: worn by other characters; a tile's own cat is never npc)
  subs    {cat: [{id, n}]}   the sub categories that hold something, in order ('more': the rest); a category with one kind has none
  tiles   one tile = one style of the game with its colours (Save Garage's garment families):
            k        its key, the same for every save            name       the game's name of the style
            cat, sub                                              words      what its model is (long sleeves, fingerless ...)
            slot     the wardrobe slot of its colours in this save, place its body place. slotGuess: true when no list says
                     the slot and it is the one of the other clothes of its kind (the Outfit editor compares known slots only).
                     2026-12-12: colours a save keeps at another slot (the vest in an armour locker) are a tile of their own,
                     k '<k>@<that slot>' (_by_slot)
            pic      the picture every one of its colours has (then no colour names one)
            npc      true: characters of the game wear it; by: their names (at most 8); find: more words a search finds it by
            v        its colours in the game's order: id, state (the way of wearing the Outfit editor would write), tone and rgb
                     (or null), why (null: the Outfit editor would write it; else its first reason, as outfit_studio gives it),
                     and only where they say something: code, pic, guess, owned, worn, story, watch, trial, sg, allow
                     guess  the colour's word was worked out by Save Garage, it is not the game's
                     pic    the stem of OUR picture (GET /pic/g/<stem>.webp): this colour's, else its style's
                     sg     this build may ask savegarage.dev for a picture (GET /pic/sg/<who>/<id>.webp; it can still be missing)
                     allow  why is unverified_garment or unowned_garment, and the Outfit editor's allowUnwritten lets it through
          never a colour made for the other character's body, nor (2026-12-11) one no console has shown on the character
          (neon_outfits.not_shown: the Outfit editor refuses it, not_shown)
  outfits all 11 outfit places in the save's order: slot, pos, name, label, flag, kits [[id, state]], listed (false: the game's
          wardrobe never shows it), worn, empty, unknown, lock (null, 'worn' or 'unknown': no change is possible)
  now     {slot, kits, over: [{id, off}]}    what the character wears; over: kept on top of the outfit, off: can be taken off
  pieces  {id: {name, tone, rgb, slot, place, cat, sub, pic, sg}}   the pieces of outfits, now, bare and looks no tile has
  bare    {kits, label, flag} or null        the game's bare look
  tips    {mask, armour, trunk, bare: [ids]}       of the pieces in this answer only
  space   {outfits: {used, max}, clothes: {used, max, usual, owned}, bytes}   clothes: the character's whole item list (clothes,
          guns, everything), as the game counts it; owned: the clothes in the wardrobe
  states  [{id, name}]   the ways of wearing a piece this save knows; name: plain words, null when nobody knows what it is
  ways    {id: [state id, ...]}   the ways the Outfit editor would write for a piece, only where there are two or more: those
          seen on it, and those the game's own outfits give it or its kind (a hoodie's hood, a T-shirt tucked in)

The categories are a port of Save Garage 1.57.0's (ui/app.js W3E_TOP, W3E_SUBS, W3E_EQUIP, W3E_WD_CAT, w3eCatOf1; Copyright (C)
2026 NotHGM, GPL-3.0 with the additional terms in NOTICE-SaveGarage). It knows a garment's body part from its 3D model list;
here that comes from the type word of the garment's own name, and from its readable name when it has none. Two changes for
a player's eye: denim shorts are shorts (not jeans), and a name that says plainly what the piece is wins over a type word that
says less (_NAMED: a tank on a T-shirt model, a romper on a dress model).
"""
import hashlib
import json
import os
import re
import sys

import money as M
import neon_outfits as N
import outfit_studio as ST
from sgx import equip
from sgx import featurelib as fl
from sgx import garmentdrops
from sgx import garmentfamilies as GF
from sgx import garmentnames
from sgx import items
from sgx import money as sgmoney
from sgx import npcgarments
from sgx import outfitdata as D
from sgx import outfiteditor as OE
from sgx import tryonpieces

WHO = ST.WHO
CATS = (('tops', 'Tops'), ('bottoms', 'Bottoms'), ('shoes', 'Shoes'), ('hats', 'Hats & masks'), ('glasses', 'Glasses'),
        ('jewellery', 'Jewellery'), ('under', 'Underwear & swim'), ('full', 'Full outfits'), ('other', 'Other'),
        ('npc', 'Worn by other characters'))
# the type words of each part: the first that matches names the sub category (Save Garage's W3E_SUBS, its order kept)
_SUBS = {
    'tops': (('jackets', 'Jackets', 'jacket|coat|blazer|bomber|parka|windbreaker|puffer|anorak'), ('gilets', 'Gilets', 'gilet|vest'),
             ('hoodies', 'Hoodies', 'hood'), ('sweat', 'Sweatshirts', 'sweat|jumper|sweater|cardigan|pullover'), ('crop', 'Crop Tops', 'crop'),
             ('tshirts', 'T-Shirts', 'tshirt|teeshirt'), ('tanks', 'Tank Tops', 'tank|camisole|singlet'), ('bras', 'Bras & Bikini Tops', 'bra|bikini'),
             ('shirts', 'Shirts', 'shirt|blouse|polo'), ('swim', 'Swimsuits', 'swim'), ('base', 'Base Layers', 'base|thermal'),
             ('corsets', 'Corsets & Lingerie', 'corset|lingerie|bodysuit|bustier')),
    'bottoms': (('shorts', 'Shorts', 'short'), ('skirts', 'Skirts', 'skirt'), ('jeans', 'Jeans', 'jean'),
                ('tights', 'Leggings & Tights', 'legging|tight|stocking|basebottoms'),
                ('under', 'Underwear', 'brief|boxer|thong|string|knicker|undie|panty'), ('trousers', 'Trousers', 'pant|trouser|chino|cargo|jogger|slack')),
    'full': (('dresses', 'Dresses', 'dress|gown'),
             ('jumpsuits', 'Jumpsuits & Overalls', 'jumpsuit|overall|boiler|coverall|onesie|scrub|romper|flightsuit|fullbody')),
    'feet': (('sneakers', 'Sneakers', 'sneaker|trainer|runner|skate'), ('boots', 'Boots', 'boot'), ('sandals', 'Sandals & Flip-flops', 'sandal|flip|slide'),
             ('socks', 'Socks', 'sock'), ('shoes', 'Shoes', 'shoe|loafer|heel|flat|pump|oxford|stiletto|slipon')),
    'acc': (('hats', 'Hats', 'hat|cap|beanie|helmet|bandana|visor'), ('glasses', 'Glasses', 'glass|shade|goggle|specs'),
            ('masks', 'Masks', 'mask|balaclava|gaiter'), ('neckwear', 'Neckwear', 'neckwear|necktie|bowtie|cravat|stethoscope'),
            ('neck', 'Necklaces', 'neck|chain|choker|scarf|pendant|tie'), ('ears', 'Earrings', 'earring|piercing|stud|hoop'),
            ('wrist', 'Watches & Bracelets', 'watch|bracelet|bangle|wrist'), ('gloves', 'Gloves', 'glove'), ('bags', 'Bags', 'bag|backpack|purse|satchel')),
    'equip': (('belts', 'Belts', 'belt|attachment|pouch'), ('holsters', 'Holsters', 'holster'), ('armour', 'Armour', 'armou?r|kevlar|plate'),
              ('badges', 'Badges & Patches', 'badge|patch')),
}
SUBS = {p: tuple((k, n, re.compile(r)) for k, n, r in xs) for p, xs in _SUBS.items()}
SUB_NAME = {k: n for xs in SUBS.values() for k, n, _ in xs}
# which of them a category's chips show, in order
CAT_SUBS = {'tops': ('jackets', 'gilets', 'hoodies', 'sweat', 'crop', 'tshirts', 'tanks', 'shirts', 'base'),
            'bottoms': ('jeans', 'shorts', 'skirts', 'tights', 'trousers'), 'shoes': ('sneakers', 'boots', 'sandals', 'socks', 'shoes'),
            'hats': ('hats', 'masks'), 'glasses': (), 'jewellery': ('neck', 'neckwear', 'ears', 'wrist'),
            'under': ('bras', 'under', 'swim', 'corsets'), 'full': ('dresses', 'jumpsuits'),
            'other': ('gloves', 'bags', 'belts', 'holsters', 'armour', 'badges')}
EQUIP = re.compile(r'holster|armou?r|kevlar|badge|patch|beltattachment|dutybelt|radio')
WD_CAT = {'tops': 'tops', 'bottoms': 'bottoms', 'shoes': 'feet', 'hats': 'acc', 'glasses': 'acc', 'jewellery': 'acc', 'piercings': 'acc',
          'underwear': 'under', 'bags': 'acc'}
# where a garment goes that no list gives a category, by its type word (Save Garage reads it from its 3D models); the
# parts of the end without '^' are for a readable name ('Sports shorts'), which has no type word at its start
PARTS = tuple((p, re.compile(r)) for p, r in (
    ('full', r'^(dress(?!ing|pant|shirt)|fullbody|costumebondage|jumpsuit|coverall|romper|hospitalgown)'),
    ('under', r'^(undies|bra(?!celet)|bikini|lingerie|swimsuit|tapepasties|thong|bodice)'),
    ('feet', r'^(shoe|boot|sock|sneaker)|boots$|shoes'),
    ('acc', r'^(hat|helmet|mask|wrap|bandana|shades|specs|goggles|glove|watch|bracelet|necklace|neckwear|piercing|backpack|camerahelmet|schelmet)|goggles|waistbag'),
    ('tops', r'^(jacket|coat|gilet|hoodie|sweat|tshirt|shirt|tanktop|basetop|blazer|scuppergarment)|jacket|shirt|tanktop|top$|toplayer|blazer|straptop'),
    ('bottoms', r'^(pants|shorts|skirt|basebottom|jeans)|jeans|trousers|shorts|leggings')))
# (the sub category the type word gave, what the readable name says, the category and sub category it is then)
_NAMED = tuple((a, re.compile(r, re.I), to) for a, r, to in (
    (('tshirts',), r'\btank$', ('tops', 'tanks')), (('tshirts',), r'\bcrop top$', ('tops', 'crop')), (('tshirts',), r'\bsweatshirt$', ('tops', 'sweat')),
    (('more',), r'\bjersey$', ('tops', 'tshirts')), (('tights', 'jeans'), r'\b(shorts|cutoffs)$', ('bottoms', 'shorts')),
    (('trousers',), r'\bjeans$', ('bottoms', 'jeans')), (('dresses',), r'\b(jumpsuit|romper)$', ('full', 'jumpsuits')),
    (('hats',), r'\bmask$', ('hats', 'masks')), (('under',), r'\bonesie$', ('full', 'jumpsuits')), (('under',), r'\b(bathrobe|towel)$', ('under', 'more'))))
# the readable name is wrong for what the piece is: Lucia's Dirt Bike helmet ('Dirt Bike jacket'), and headphones of Jason the
# game itself calls 'Topolski 15 Jersey'. By their 3D model's type word and their wardrobe slot
_NAME = {'dbde4a3f': 'Motocross helmet', 'a4d436fa': 'Headphones'}
# plain words for the ways of wearing the engine has a word for (equip.STATES); no word here: the page says 'Way 2'
WAYS = {'base': 'Usual', 'down': 'Down', 'raised': 'Raised', 'open': 'Open', 'hooddown': 'Hood down', 'hoodup': 'Hood up', 'hatcapbackwards': 'Backwards',
        'no_belt': 'No belt', 'tucked_short_tshirt': 'Tucked in', 'tucked_mid_tshirt': 'Tucked in, medium', 'tucked_long_tshirt': 'Tucked in, long'}
# no clothes: hair, nails, skin and look settings. Never a tile (an outfit that holds one names it under 'pieces'), but for
# the pieces Save Garage offers to try on (Lucia's demon claws)
_NO_TILE_TYPE = re.compile(r'^(hair|fingernails|toenails|beard|eyebrow|makeup)')
_NO_TILE_NAME = re.compile(r'^hair\b|hair colour|look setting|no mesh|buzz cut|slick back|goatee|nudist|^piece [0-9a-f]{8}$', re.I)
DROPPED = {'%08x' % (g & 0xffffffff) for g in garmentdrops.DROPPED} - {'%08x' % (g & 0xffffffff) for g in tryonpieces.DROPPED_OK}
MESH = ('fingerless', 'long sleeves', 'short sleeves', 'sleeveless')


def _item(h):
    """The catalogue's row of a piece of clothing, {} for anything else."""
    e = items.ITEMS.get(int(h, 16))
    return e if e and e['l'] == 4 else {}


def type_word(h):
    """A garment's type word ('hoodiepullover'): from its own name, else its family's model, else ''."""
    m = re.match(r'garment_s01_([a-z]+)_', _item(h).get('n') or '')
    f = GF.family(h)
    return m.group(1) if m else (f and f['type']) or ''


def categorize(h, label=''):
    """(category, sub category) of a garment: its type word's (_by_type), unless its readable name says more (_NAMED)."""
    c, name = _by_type(h, label), _NAME.get(h) or _name(label)
    return next((to for a, rx, to in _NAMED if c[1] in a and (c[0] != 'other') and rx.search(name)), c)


def _by_type(h, label=''):
    """(category, sub category) of a garment: Save Garage's w3eCatOf (see the module docstring). Display only."""
    t, cat = type_word(h), _item(h).get('cat')
    if cat and _NO_TILE_TYPE.match(t):                           # a name that can't be right: the catalogue's word is
        t = ''
    words = t or re.sub(r'[^a-z]', '', ST._label(label).lower())  # no type word: its readable name, letters only

    def sub(part):
        return next((k for k, _, rx in SUBS[part] if rx.search(words)), 'more')

    def under():
        return 'bras' if re.search('bra|bikinitop|racerback|pasties', words) else 'swim' if 'swimsuit' in words \
            else 'corsets' if re.search('corset|lingerie|bustier|bodice', words) else 'under'

    x = items.TRY_ON.get(h)
    if x:                                                        # a try-on piece brings its category
        top = x.get('cat') or 'full'
        part = {'shoes': 'feet', 'hats': 'acc', 'glasses': 'acc', 'other': 'equip' if EQUIP.search(words) else 'acc'}.get(top, top)
        s = x.get('sub') or (under() if top == 'under' else sub(part) if part in SUBS else 'more')
        return top, s if s in CAT_SUBS.get(top, ()) else 'more'
    derived = next((p for p, rx in PARTS if rx.search(words)), None)
    if EQUIP.search(words):
        part = 'equip'
    elif 'sock' in words:
        part = 'feet'
    elif derived == 'full' and cat in (None, 'tops', 'bottoms', 'underwear') and (t or not cat):
        part = 'full'
    elif cat in (None, 'bottoms', 'underwear') and re.search('basebottoms|legging', words):
        part = 'bottoms'
    else:
        part = WD_CAT.get(cat) or derived or 'other'
    if part == 'under':
        return 'under', under()
    if cat == 'hats':
        return 'hats', 'masks' if re.search('mask|balaclava|gaiter', words) else 'hats'
    if cat == 'glasses':
        return 'glasses', 'more'
    if cat == 'piercings':
        return 'jewellery', 'ears'
    if cat == 'jewellery':
        s = 'more' if words.startswith('rings') else 'wrist' if words.startswith(('bracelet', 'watch')) else next((k for k, _, rx in SUBS['acc'] if rx.search(words)), 'wrist')
        return 'jewellery', s if s in CAT_SUBS['jewellery'] else 'more'
    if part == 'acc' and words.startswith(('bracelet', 'watch')):     # as the jewellery rule above, for a colour without a
        return 'jewellery', 'wrist'                                   # catalogue row (1.57.0's new ones): a chain bracelet is no necklace
    if part == 'other':
        return 'other', 'more'
    if part == 'equip':
        return 'other', sub('equip')
    s = sub(part)
    if part == 'tops':
        return ('under', s) if s in ('bras', 'swim', 'corsets') else ('tops', s)
    if part == 'bottoms':
        return ('under', 'under') if s == 'under' else ('bottoms', s)
    if part == 'feet':
        return 'shoes', s
    if part == 'full':
        return 'full', s
    if re.search('mask|balaclava|gaiter', words):                # 'helmet' and 'cap' come first in the list above
        s = 'masks'
    top = 'hats' if s in ('hats', 'masks') else 'glasses' if s == 'glasses' else 'jewellery' if s in CAT_SUBS['jewellery'] else 'other'
    return top, s if s in CAT_SUBS[top] else 'more'


_ITEM_PICS = None


def item_pics():
    """engine/rims/clothes_items.json, loaded once: {item id: picture stem}, only stems clothes.json lists ({} without the file)."""
    global _ITEM_PICS
    if _ITEM_PICS is None:
        d = {}
        try:
            base = getattr(sys, '_MEIPASS', None)
            root = os.path.join(base, 'engine') if base else os.path.dirname(os.path.abspath(__file__))
            with open(os.path.join(root, 'rims', 'clothes_items.json'), encoding='utf-8') as f:
                d = json.load(f)
        except (OSError, ValueError):
            pass
        have = N.pics()
        _ITEM_PICS = {k: v for k, v in d.items() if re.fullmatch(r'[0-9a-f]{8}', k) and isinstance(v, str) and v and have.get(v)} if isinstance(d, dict) else {}
    return _ITEM_PICS


def _look(h, g=None):
    """What never changes with the save, for one piece: {label, tone, rgb, guess, pic, cat, sub}. g: our catalogue's row."""
    label = garmentnames.label(int(h, 16)) or ''
    v = GF.VARIANTS.get(h)
    tone = (v and v[1]) or ST._tone(label)
    if tone and not (v and v[1]):                                # the brackets of a readable name are not always a colour
        tone = re.sub(r'^(mascot )?costume, ', '', tone, flags=re.I)
        tone = None if re.search(r'\b[0-9a-f]{8}$|^costume$|^likely', tone, re.I) else tone[:1].upper() + tone[1:]
    if tone and v and v[1] and v[2] != 'game':
        tone = tone[:1].upper() + tone[1:]
    f = GF.family(h)
    # 2026-12-11: clothes_items.json knows every piece with a picture; the older ways below it gave wrong ones (leggings for
    # two bike shorts, an empty picture for an earring), so they only count where that file is missing
    pic = (item_pics().get(h) if item_pics() else (g or {}).get('pic') or N._item_pic(int(h, 16)) or (f and N._pic(f['model']))) or None
    cat, sub = ('other', 'more') if _not_clothes(h, label) else categorize(h, label)
    return {'label': label, 'tone': tone or None, 'rgb': v[3] if v and v[3] else None, 'guess': bool(v and v[1] and v[2] == 'derived'),
            'pic': pic, 'cat': cat, 'sub': sub}


def _name(label):
    """The style's name in a readable name: outfit_studio's, less a ', colour 4' the label ends with."""
    return ST._model_name(re.sub(r',\s*(style|colour|variant) \d+.*$', '', label or ''), '')


def _not_clothes(h, label):
    if h in items.TRY_ON:
        return False
    return bool(_NO_TILE_NAME.search(label or 'Piece ' + h) or _item(h).get('cat') == 'cosmetics'
                or (_NO_TILE_TYPE.match(type_word(h)) and not _item(h).get('cat')))


_STATIC = {}


def static(nth):
    """Character nth's styles, worked out once: {'tiles': [{k, name, cat, sub, words, npc, by, find, ids, slot (guessed from
    its kind, hex or None)}], 'look': {id: _look}, 'own': {id: our catalogue's row}}."""
    if nth in _STATIC:
        return _STATIC[nth]
    who = WHO[nth]
    own = {'%08x' % (g['item'] & 0xffffffff): g for g in N.garment_catalog(nth)}
    fams = {k: list(f[6]) for k, f in GF.FAMILIES.items() if f[0] == who}
    at = {h for xs in fams.values() for h in xs}
    for h in own:                                                # a piece of ours no family has: a style of its own
        if h not in at:
            fams['%s:i%s' % (who[0].upper(), h)] = [h]
    # a style whose colours have no model name stands in the table once a colour ('L:i<item>:<style>', 'L:d<drawable>...'):
    # it joins the family of the game's same style, the one of its model number when there are more. One tile a style
    # (never two wardrobe slots in one tile: split flared leggings come in two)
    def slot_of(k):
        return next((s for s in (equip._kit_slot(int(h, 16), {}) for h in fams[k]) if s is not None), None)
    whole, loose = {}, {}
    for k in sorted(fams):
        f = GF.FAMILIES.get(k)
        name = (f and f[4]) or _name(garmentnames.label(int(fams[k][0], 16)) or '')
        if re.match(r'[LJ]:[id][0-9a-f]{8}(:|$)', k):
            loose.setdefault(name, []).append(k)
        elif f and f[4]:
            whole.setdefault(name, []).append(k)
    for name, ks in loose.items():
        kept = []                                                # its loose ones that stay a style of their own
        if not name or ' piece' in name or name not in whole and not all((GF.FAMILIES.get(k) or [None] * 5)[4] for k in ks):
            continue
        for k in ks:
            style = (garmentnames.parts(int(fams[k][0], 16)) or [None] * 2)[1]
            near = [w for w in whole.get(name, ()) if isinstance(style, int) and w.split(':')[1].endswith('_%03d' % style)]
            to = near[:1] or ([max(whole[name], key=lambda w: len(fams[w]))] if name in whole else [])
            to = next((w for w in to + kept if slot_of(k) in (None, slot_of(w))), None)
            if to:
                fams[to] = fams[to] + fams.pop(k)
            else:
                kept.append(k)
    look, tiles = {}, []
    for k, xs in fams.items():
        xs = [h for h in xs if not own.get(h, {}).get('dropped')]
        for h in xs:
            look[h] = _look(h, own.get(h))
        xs = [h for h in xs if not _not_clothes(h, look[h]['label'])]
        if not xs:
            continue
        f = GF.FAMILIES.get(k)
        name = _NAME.get(xs[0]) or (f and f[4]) or next((x for x in (_name(look[h]['label']) for h in xs) if x), '') or 'Piece %s' % xs[0]
        c = {}
        for h in xs:
            c[(look[h]['cat'], look[h]['sub'])] = c.get((look[h]['cat'], look[h]['sub']), 0) + 1
        cat, sub = max(c, key=lambda x: (c[x], x[1] != 'more'))
        by, find = [], set()
        for h in xs:
            x = items.TRY_ON.get(h)
            for n in npcgarments.WORN_BY.get(h, []) + npcgarments.SAME_MODEL.get(h, []) + (tryonpieces.BY_ID.get(h) or {}).get('worn', []):
                if n not in by:
                    by.append(n)
            find.update((x or {}).get('words', ()))
            v = GF.VARIANTS.get(h)
            if v and v[5] and v[5] not in (look[h]['tone'] or '').lower():
                find.add(v[5])
        tiles.append({'k': k, 'name': name, 'cat': cat, 'sub': sub, 'words': [w for w in (f[5] if f else []) if w in MESH], 'ids': xs,
                      'npc': bool(by) or any(h in items.TRY_ON for h in xs), 'by': by[:8], 'find': sorted(find), 'slot': None})
    # the slot of a piece no list gives one: that of its type, else of its sub category, when nearly all of them share it
    count = {}
    for t in tiles:
        for h in t['ids']:
            s = equip._kit_slot(int(h, 16), {})
            if s is not None:
                for key in (('type', type_word(h)), (t['cat'], t['sub'])):
                    n = count.setdefault(key, {})
                    n[s] = n.get(s, 0) + 1
    for t in tiles:
        for key in (('type', type_word(t['ids'][0])), (t['cat'], t['sub'])):
            n = count.get(key) if key[1] and key[1] != 'more' else None
            if n and max(n.values()) >= 0.9 * sum(n.values()):
                t['slot'] = ST._hex(max(n, key=n.get))
                break
    tiles.sort(key=lambda t: (re.sub(r'\W+', ' ', t['name']).strip().lower(), t['k']))
    _STATIC[nth] = {'tiles': tiles, 'look': look, 'own': own}
    return _STATIC[nth]


def ids(who):
    """Every item id the Outfit editor can show for a character ('lucia' or 'jason'): its tiles and its looks' pieces."""
    out = {h for t in static(WHO.index(who))['tiles'] for h in t['ids']}
    out.update(g for o in D.OUTFITS if o['who'] == who for g, _ in o['kits'])
    return out


def _sg(who):
    """The ids savegarage.dev may be asked for a picture of, in this build (empty when its switch is off)."""
    try:
        import sgpics
        if sgpics.on():
            return {h for h in sgpics.allowed(who) if (who, h) not in sgpics._MISSING}
    except Exception:                    # noqa: BLE001 - pictures only
        pass
    return frozenset()


def _items_count(inv, nth):
    try:
        return len(M._data(M._invs(inv)[nth][N.K_ITEMS]))
    except Exception:                    # noqa: BLE001 - a number to show only
        return None


def _by_slot(T, v, rowmap):
    """A tile of static() in one save: [(key, slot, slotGuess, its colours)], one entry a wardrobe slot its colours v are at.
    2026-12-12: a colour is at the slot the engine gives it in this save (equip._kit_slot: the character's wardrobe row for
    it, else the catalogue's), the slot the Outfit editor checks (one piece a wardrobe slot) and outfit_studio files it
    under. A save can keep one colour of a style at another slot than the rest (the armour vest in a locker,
    slotid_locker_armor_01; a bangle on the other wrist): that colour gets a tile of its own, key '<key>@<slot>', and the
    slot of most of the style's colours in the catalogue keeps the key (one wardrobe slot a tile, as static() joins styles).
    A colour no list gives a slot stays in that first tile. When no colour has a slot: the one of the style's other
    pieces, else the one of its kind (a guess)."""
    at = {y['id']: equip._kit_slot(int(y['id'], 16), rowmap) for y in v}
    known = list(dict.fromkeys(s for s in at.values() if s is not None))
    if not known:
        slots = {}
        for h in T['ids']:
            s = equip._kit_slot(int(h, 16), rowmap)
            if s is not None:
                slots[s] = slots.get(s, 0) + 1
        slot = max(slots, key=slots.get) if slots else int(T['slot'], 16) if T['slot'] else None
        return [(T['k'], slot, slot is not None and not slots, v)]
    usual = [equip._kit_slot(int(h, 16), {}) for h in T['ids']]
    first = max(known, key=lambda s: (usual.count(s), sum(x == s for x in at.values())))
    return [(T['k'], first, False, [y for y in v if at[y['id']] in (first, None)])] \
        + [('%s@%s' % (T['k'], ST._hex(s)), s, False, [y for y in v if at[y['id']] == s]) for s in known if s != first]


_CACHE = {}


def studio(b, nth):
    """What /api/outfit_studio answers: outfit_studio.studio(b, nth) with build()'s keys. The last few saves are kept; the
    added part is the kept one itself (the route only sends it, nobody changes it). 2026-12-12 (speed): the save's
    outfits are read once (OE.read) for outfit_studio's part and ours; two reads were a sixth of a first answer."""
    key = (hashlib.sha1(b).hexdigest(), nth)
    add = _CACHE.get(key)
    r = OE.read(b) if add is None and nth in (0, 1) else None
    d = ST.studio(b, nth, r)
    if add is None:
        add = build(b, nth, d, r)
        if len(_CACHE) >= 4:
            _CACHE.pop(next(iter(_CACHE)), None)
        _CACHE[key] = add
    return dict(d, **add)


def build(b, nth, d=None, r=None):
    """The new Outfit editor's keys (module docstring) for character nth of save bytes b. d: outfit_studio.studio's answer.
    r: what OE.read(b) gives, when the caller has read it (only read here)."""
    d = ST.studio(b, nth, r) if d is None else d
    who = WHO[nth]
    out = {'cats': [{'id': k, 'n': n} for k, n in CATS], 'subs': {}, 'tiles': [], 'outfits': [], 'now': None, 'pieces': {}, 'bare': None,
           'tips': {'mask': [], 'armour': [], 'trunk': [], 'bare': []}, 'space': {'outfits': None, 'clothes': None, 'bytes': len(b)},
           'states': [], 'ways': {}}
    if d.get('problem'):
        return out
    r = OE.read(b) if r is None else r
    c = r['characters'][nth]
    out['states'] = [{'id': x['hash'], 'name': WAYS.get(x['name'])} for x in c.get('states') or []]
    s = fl.Save(b)
    t, inv = s.text(OE.SEC), s.text(sgmoney.SEC_INV)
    ev = OE._Evidence(t, inv, who)
    shown, model, guess = c.get('shown') or {}, c.get('modelStates') or {}, c.get('guessStates') or {}
    owned, worn, S, sg = set(c.get('owned') or []), {'%08x' % g for g in ev.worn}, static(nth), _sg(who)
    today = {v['id']: v for m in d['models'] for v in m['v']}

    def colour(h):
        """One colour of a tile, as the docstring says."""
        g, L, v0 = int(h, 16), S['look'][h], today.get(h)
        if v0:
            st, why = v0['state'], v0['why']
        else:
            st = (shown.get(h) or [None])[0] or model.get(h) or guess.get(h) or (tryonpieces.BY_ID.get(h) or {}).get('state') or ST._hex(OE.BASE)
            codes = ev.garment(g, int(st, 16))
            why = codes[0] if codes else None
            if h not in owned and g in M.STORY_GARMENTS:
                why = 'story_garment'
            elif h not in owned and g in M.LUXURY_WATCHES:
                why = 'hideout_watch'
            if why is None and h in DROPPED:                     # the PS5 deletes it after a load: not offered today either
                why = 'garment_dropped'
        e = {'id': h, 'state': st, 'tone': L['tone'], 'rgb': L['rgb'], 'why': why}
        row = S['own'].get(h) or {}
        flags = {'code': row.get('code'), 'pic': L['pic'], 'guess': L['guess'], 'owned': h in owned, 'worn': h in worn,
                 'story': bool(row.get('story')) or g in M.STORY_GARMENTS, 'watch': g in M.LUXURY_WATCHES,
                 'trial': bool(row.get('trial')) or h in items.TRY_ON, 'sg': h in sg,
                 'allow': why in ('unverified_garment', 'unowned_garment') and h not in DROPPED
                 and ev.garment(g, int(st, 16), allow=True) == ['unwritten_garment']}
        e.update((k, x) for k, x in flags.items() if x)
        return e

    subs = {}
    shy = {'%08x' % g for g in N.not_shown()}     # 2026-12-11 (Trial): never shown on the character by a console, never written
    shy |= set((getattr(tryonpieces, 'NOT_SHOWN', None) or {}).get(who) or ())    # Save Garage 1.57.0 no longer offers them: the
    # game drops them on the character (Vicki's dancer boots on Lucia, tryonpieces NOT_SHOWN, GitHub #263): no colour either
    for T in S['tiles']:
        v = [x for x in map(colour, T['ids']) if x['why'] != 'not_compatible' and x['id'] not in shy]   # nor the other body's
        if not v:
            continue
        for key, slot, slot_guess, vs in _by_slot(T, v, ev.rowmap):
            x = {'k': key, 'name': T['name'], 'cat': T['cat'], 'sub': T['sub'], 'slot': ST._hex(slot) if slot is not None else None,
                 'place': ST._place(slot), 'words': T['words'], 'v': vs}
            if slot_guess:
                x['slotGuess'] = True
            if len({y.get('pic') for y in vs}) == 1 and vs[0].get('pic'):        # one name for all of them: the answer is 50 kB less
                x['pic'] = vs[0]['pic']
                for y in vs:
                    del y['pic']
            x.update((k, T[k]) for k in ('npc', 'by', 'find') if T[k])
            subs.setdefault(T['cat'], set()).add(T['sub'])
            out['tiles'].append(x)
    out['subs'] = {k: [{'id': x, 'n': SUB_NAME[x]} for x in CAT_SUBS[k] if x in subs[k]] + ([{'id': 'more', 'n': 'Other'}] if 'more' in subs[k] else [])
                   for k, _ in CATS if subs.get(k, set()) - {'more'}}

    def kits(xs):
        return [[k['id'], k['state']] for k in xs or []]
    cur = c.get('current') or {}
    for i, sl in enumerate(c.get('slots') or []):
        is_worn = sl['slot'] == cur.get('slot')
        out['outfits'].append({'slot': sl['slot'], 'pos': i + 1, 'name': sl.get('labelName'), 'label': sl['label'], 'flag': sl['flag'],
                               'kits': kits(sl.get('kits')), 'listed': sl.get('listed') is not False, 'worn': is_worn, 'empty': not sl.get('kits'),
                               'unknown': bool(sl.get('unknown')), 'lock': 'worn' if is_worn else 'unknown' if sl.get('unknown') else None})
    off = set(cur.get('takeOff') or [])
    out['now'] = {'slot': cur.get('slot'), 'kits': kits(cur.get('kits')), 'over': [{'id': h, 'off': h in off} for h in cur.get('wornElsewhere') or []]}
    bare = c.get('barePreset')
    if bare:
        out['bare'] = {'kits': [list(k) for k in bare['kits']], 'label': bare['label'], 'flag': 0}

    have = {v['id'] for x in out['tiles'] for v in x['v']}
    looks = out['outfits'] + [out['now']] + ([out['bare']] if bare else []) + d['looks']
    for h in dict.fromkeys([k[0] for o in looks for k in o['kits']] + [x['id'] for x in out['now']['over']]):
        if h in have:
            continue
        L, x = S['look'].get(h) or _look(h), ev.component(int(h, 16), OE.BASE)
        y = {'name': _NAME.get(h) or _name(L['label']) or ST._clean(x.get('name')) or 'Piece %s' % h, 'tone': L['tone'], 'rgb': L['rgb'],
             'slot': x.get('slot'), 'place': ST._place(int(x['slot'], 16) if x.get('slot') else None), 'cat': L['cat'], 'sub': L['sub'], 'pic': L['pic']}
        if h in sg:
            y['sg'] = True
        out['pieces'][h] = y
    here = have | set(out['pieces'])
    for h, st in [(v['id'], v['state']) for x in out['tiles'] for v in x['v']] + [(h, None) for h in out['pieces']]:
        g = int(h, 16)
        ws = {int(x, 16) for x in (shown.get(h) or []) + ([st] if st else [])}.union(ev.game_states(g), ev.kind_states(g), ev.story_states.get(g, ()))
        if len(ws) < 2:                  # one way: nothing to offer. 2026-12-12 (speed): the check below only for the others;
            continue                     # for every piece it was a third of a first answer (2.6 MB save: 2,905 checks, 65 needed)
        # 2026-12-11 (Save Garage 1.57.0): a piece its check takes alone in its own way (a costume piece a PS5 showed in that
        # way, outfiteditor.PS5_SEEN) gets only the ways its check takes alone too: its other story ways are unowned_garment
        # there (Jason's be0ca13f in 30f6ae8b). A piece only a whole game outfit takes keeps the ways a whole outfit takes
        alone = not ev.garment(g, int(st or (shown.get(h) or [ST._hex(OE.BASE)])[0], 16))
        ws = [x for x in ws if not ev.garment(g, x, whole=not alone)]
        if len(ws) > 1:
            out['ways'][h] = [ST._hex(x) for x in sorted(ws, key=lambda x: (x != OE.BASE, x))]
    known = {x['id'] for x in out['states']}                     # a way only the game's own outfits have: no name for it
    out['states'] += [{'id': x, 'name': None} for x in sorted({x for xs in out['ways'].values() for x in xs} - known)]
    out['tips'] = {k: [h for h in r.get(n) or [] if h in here]
                   for k, n in (('mask', 'maskPieces'), ('armour', 'armourPieces'), ('trunk', 'trunkPieces'), ('bare', 'barePieces'))}
    listed, n = [o for o in out['outfits'] if o['listed']], _items_count(inv, nth)
    out['space'] = {'outfits': {'used': sum(not o['empty'] for o in listed), 'max': len(listed)}, 'bytes': len(b),
                    'clothes': None if n is None else {'used': n, 'max': sgmoney.item_cap(n), 'usual': sgmoney.ITEM_SEEN, 'owned': len(owned)}}
    return out
