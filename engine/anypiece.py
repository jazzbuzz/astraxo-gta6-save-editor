# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
"""Paste anything (Trial, 2026-12-22; the owner: "they can implement the codes straight ... with the picture", "things we don't
have as well ... And also with the ones we have as well, they have to work as well, all the hashes, colors, everything",
"always credit him"). Whatever a user copies of a piece of clothing (on six.mics.dev, GTA VI Explorer by Mic Scripts, used with
permission, credit "via six.mics.dev"; in a Discord message; from another tool) is read here into the pieces it names, each with
its picture, name, colours, body and place, and an honest word whether the game can show it on Lucia or Jason, with the
closest piece that can. READ ONLY AND PURE: no save is read (here(): what "Wear it now" says of these pieces in the open save), nothing
is written, nothing is fetched (a link is only read as text).

read(text, who=None, slot=None, limit=60) -> {'ok': True, 'items': [item], 'more': n, 'said': [codes], 'unknown': ['0x..'],
                                               'npc': [{'model', 'label', 'outfit'}], 'outfits': [outfit], 'person', 'parts'}
  who    0 / 1: the character open now (a name search shows that body's pieces first; a piece of another body gets that
         character's closest piece as 'use')
  slot   a place (8 hex digits of a save slot, or a clothes category like 'shoes'): a name search keeps to it
  said   other codes found in the text (cars SGV, car parts SGP, bodies XOBODY/AXBODY/SGBODY, characters XONPC/AXNPC): those stay with the readers
         that read them (share_route.detect); nothing here reads them
  outfits  2.2.0 (the owner: "he can give him the full outfit, what he's wearing ... he will wear everything"): the outfit codes in the
         text, ours (XO1, engine/xo_codes.py) and Save Garage's (SG1, SG2): {'code', 'who', 'name', 'look': {'id', 'name'} | None,
         'lookGone': a look this version does not have, 'items': [item, 'as' 'code'], 'left': pieces of it no list knows as clothing,
         'problem': '' | why the code can't be read}. An XO1 code of one piece is a card of its own, like that piece's id
  person  2.2.0 the NPC the text names by their hash code, model name, face or whole list of pieces (_person, engine/npc_code.py), or None
  parts  2.2.0 (the owner: "all the codes have to work"): the codes that are no clothes: hair, beards, brows, lashes, tattoos, skin details, body
         sliders, eyes ... [{'code': '0x..', 'rows': [what it is, engine/part_code.py]}]; all slider positions of a text are one part
  unknown  8-hex ids no list here knows (not on the site, not in our catalogue, no NPC piece, no part)
  heard  2026-12-23 those of them players have a word for (PLAYERS_SAID): [{'code', 'said', 'why', 'like'}]
  npc    the characters a text names (a mod menu's look line's ped model, an outfit link of the site): a reference only
  item   {'in': the text it was read from, 'as': 'item' | 'file' | 'number' | 'model' | 'link' | 'picture' | 'line' | 'id16' |
          'template' | 'name' | 'menu', 'id', 'state' (as the text says it: 'named', else the way the piece is worn) | None, 'named', 'model' | None, 'style' | None, 'name', 'body': 'lucia' | 'jason' |
          'other', 'who': 0 | 1 | None, 'place': {'cat', 'slot'}, 'colour': {'n', 'name', 'c': ['#rrggbb']} | None,
          'template': bool, 'pic' (a picture stem, as the page's picBox takes it) | None, 'credit' | None, 'url' | None,
          'way', 'why': why it can't go on (wear_now's word) | None, 'use': {'id', 'state', 'src': 'shop' | 'npc', 'name', 'c'} | None (what
          goes on, in the way it is worn: the piece itself for 'shop' and 'npc'),
          'colours': [{'id', 'state', 'name', 'c', 'way'}], 'like': [{'id', 'state', 'name', 'pic', 'way', 'use'}]}

WHAT CAN SHOW (way). The game shows (1) a piece of the wardrobe pages that "Wear it now" takes in any save (wear_now.alone, the same
check with its way of wearing): 'shop'; (2) a piece only NPCs wear that has a drawing record (engine/npcwear.py PIECES): 'npc', Trial;
(3) nothing else. No drawing record is ever made up here. The rest: 'owned' (a mission's or a hideout's piece, body armour: it goes on
only in a save that has it, 'why'; 'use': the closest that always can), 'same' (this colour cannot show, the same style in
another colour can: 'use'), 'near' (the closest style of the same kind for that body: 'use'), 'none' (known, nothing close
can show), 'other' (made for another body than Lucia's (fr1) or Jason's (mr1); 'use': that character's closest piece).
2.2.0: every piece the wardrobe pages show is known here, whether the site has it or not (our tester: 202 pieces of real wardrobes
were not, and some others were called fit to wear in a way the game does not wear them, or though only an owner can).
A template id (a row the game copies colours from) is never offered: its model's colours are.

WHAT IS READ, in the text's order, each piece once (the text is a stranger's: cut at MAX_TEXT, at most MAX_FOUND pieces):
  ids     8 hex digits (0x or not, any case): an item id of the site's list, our catalogue or the NPC pieces ('item'), or a
          model's file hash, the joaat of its name ('file'); with a state after it ('· 0x...', '.0x...', 'state ...', a state's
          name) or as 'item:state', 'item/state', 'item+state'; 16 hex digits are an item and its state ('id16': XENO's form)
  numbers a plain number, also negative (a signed 32-bit one): an item id or a file hash ('number'); only one our lists know
          (a number alone could be anything)
  names   a model's name, also of its other versions (alt, cut, style), or a style (<type>_<rig>_<3 digits>) ('model')
  links   six.mics.dev's clothes?item=<model> (also q=, type=, body=), /customize?o=<base64url of {who, items: [{m, k, c, s,
          st}]}> (as the site builds it), /clothes/outfits?model=<ped>&o=<i> (a character reference), a picture's address
          /img/renders/clothes/<model>_t.webp ('picture'); any other link is skipped whole (no id is read out of it)
  lines   the site's copied lines 'Slot: Label (model) · item 0x… · colour · state …' ('line': the item id, its state, the
          colour word picks the colour of a line with no id)
  menus   a mod menu's look line npc.<N>=<ped model>|look:<K>,=<ITEM>:<LAYER>,... ('menu': each ITEM at the base state; LAYER is
          the piece's drawing layer, sitepieces_data's layers, never a state), and an NPC dump {"items": [{"item", "var"}]}
  words   a short text with none of these ("black cargo pants"): the pieces whose names have every word ('name')
"""
import same_names
import base64
import binascii
import html
import json
import re
import threading
import urllib.parse
import zlib

BASE = '44e21c90'
MAX_TEXT = 64000                 # characters read (a whole saved_npcs.ini fits)
MAX_FOUND = 400                  # pieces read from one text
LIMIT_MAX = 200
COLOURS_MAX = 40                 # colours listed on one card
LIKE_MAX = 6
SEARCH_MAX = 24                  # pieces a name search gives
WORDS_MAX = 80                   # characters of a text read as a name search
CUSTOM_MAX = 8000                # characters of a customize link's o= read
SITE = 'https://six.mics.dev'
CREDIT = 'via six.mics.dev'
WHO = ('lucia', 'jason')
RIG_BODY = {'fr1': 'lucia', 'mr1': 'jason'}
OTHER_RIG = {'fb1': 'lucia', 'fo1': 'lucia', 'mb1': 'jason', 'mo1': 'jason'}   # whose closest piece another body's piece gets
STYLE = re.compile(r'(?:^|_)([a-z0-9]+)_(mr1|fr1|mb1|fb1|mo1|fo1)_(\d{3})(?=_|$)')
HEX8 = re.compile(r'[0-9a-f]{8}')
GROUP_KEY = {'Headwear': 'headwear', 'Glasses': 'glasses', 'Headphones': 'headphones', 'One-pieces': 'onepiece',
             'Tops': 'tops', 'Outerwear': 'outerwear', 'Bottoms': 'bottoms', 'Socks': 'socks', 'Shoes': 'shoes',
             'Underwear': 'underwear', 'Jewellery': 'jewellery', 'Gloves': 'gloves', 'Armour': 'armour'}   # page040_mock.GROUP_KEY
# the site's headings -> the Clothes page's categories, for a piece no slot of ours names
SUB_CAT = {'Body Armor': 'armour', 'Masks': 'headwear', 'Hats & Helmets': 'headwear', 'Glasses': 'glasses', 'Piercings': 'jewellery',
           'Watches & Jewellery': 'jewellery', 'Chains & Ties': 'jewellery', 'T-shirts & Undershirts': 'tops', 'Tops & Jackets': 'outerwear',
           'Pants, Shorts & Skirts': 'bottoms', 'Dresses & Full Body': 'onepiece', 'Shoes': 'shoes', 'Bags & Holsters': 'other',
           'Gloves & Nails': 'gloves', 'Badges & Belts': 'other'}

# ---- the patterns (each one-line; a stranger's text: no pattern may run long)
CODE = re.compile(r'(?<![A-Za-z0-9_/-])(?:SG[VP]?\s?\d{1,3}\s?-|(?:SG|AX|X[O0])BODY\d{1,2}-|(?:AX|X[O0])NPC\d{1,3}-)[^\s]{0,6000}', re.I)
SG_OUTFIT = re.compile(r'(?<![A-Za-z0-9_/-])_*SG\s?\d{1,3}\s?[-\u2010-\u2015\u2212]', re.I)      # an outfit code of Save Garage's
SG_WORD = re.compile(r'_*SG\s?\d{1,3}\s?[-\u2010-\u2015\u2212]\s?(?:[LJ]\s?[-\u2010-\u2015\u2212]\s?)?\S*', re.I)      # one that can't be read, as shown: without the words behind it
SETS_MAX = 8                     # outfit codes read in one text
SET_PIECES = 40                  # pieces of one shown
PARTS_MAX = 24                   # hair, tattoos ... of one text shown
LISTED_MAX = 60                  # codes only the big list has (_listed) of one text shown
URL = re.compile(r'(?:https?://|www\.)[^\s<>"\'`]{1,4000}|(?<![\w./-])six\.mics\.dev/[^\s<>"\'`]{0,4000}', re.I)
SITE_HOST = re.compile(r'^(?:www\.)?six\.mics\.dev$', re.I)
PIC_PATH = re.compile(r'^/img/renders/clothes/([a-z0-9_]{3,120}?)(?:_t|_m|_l|_hq|_\d{2,4})?\.(?:webp|png|jpe?g)$', re.I)
MENU = re.compile(r'^[ \t]*npc[ \t]*\.[ \t]*(\d{1,4})[ \t]*=[ \t]*([^|\r\n]{0,80}?)[ \t]*\|([^\r\n]{0,20000})$', re.I | re.M)
MENU_LOOK = re.compile(r'\s*look\s*:\s*(\d{1,6})\s*,?', re.I)
MENU_PAIR = re.compile(r'(?<![0-9A-Za-z])(?:0[xX])?([0-9a-fA-F]{8})\s*:\s*(?:0[xX])?([0-9a-fA-F]{8})(?![0-9A-Za-z])')
PED = re.compile(r'[a-z][a-z0-9_]{2,63}|0x[0-9a-f]{1,16}')
LINE_ITEM = re.compile(r'\bitem\s*(?:id\s*)?:?\s*(?:0[xX])?([0-9a-fA-F]{8})(?![0-9A-Za-z])', re.I)
LINE_STATE = re.compile(r'\bstate\s*:?\s*((?:0[xX])?[0-9a-fA-F]{8}(?![0-9A-Za-z])|[a-z][a-z0-9_]{1,40})', re.I)
LINE_MODEL = re.compile(r'\(([a-z0-9_]{4,120})\)')
OUTFIT_LINE = re.compile(r'\(([a-z0-9_]{3,64})\)\s*·\s*outfit\s*#(\d{1,4})', re.I)
TOKEN = re.compile(
    r'(?P<id16>(?<![0-9A-Za-z])(?:0[xX])?[0-9a-fA-F]{16}(?![0-9A-Za-z]))'
    r'|(?P<pair>(?<![0-9A-Za-z])(?:0[xX])?[0-9a-fA-F]{8}[ \t]*[:/+][ \t]*(?:0[xX])?[0-9a-fA-F]{8}(?![0-9A-Za-z]))'
    r'|(?P<hex>(?<![0-9A-Za-z])(?:0[xX])?[0-9a-fA-F]{8}(?![0-9A-Za-z]))'
    r'|(?P<num>(?<![\w.#$/:-])-?\d{4,10}(?![\w.:/]))'
    r'|(?P<name>(?<![A-Za-z0-9_])[A-Za-z][A-Za-z0-9]*_[A-Za-z0-9_]{2,118}(?![A-Za-z0-9_]))')
STATE_AFTER = re.compile(r'(?:[ \t]*[·•][ \t]*|\.|[ \t]*,?[ \t]*\bstate[ \t]*:?[ \t]*)(?:(base)\b|(?:0[xX])?([0-9a-fA-F]{8})(?![0-9A-Za-z]))', re.I)
STATE_NAME = re.compile(r'[ \t]*(?:[·•,][ \t]*)?\bstate[ \t]*:?[ \t]*([a-z][a-z0-9_]{1,40})\b', re.I)
WORD = re.compile(r"[a-z0-9]+(?:'[a-z]+)?")
STOP = frozenset('a an the and or of for with in on to my his her their your this that these those is are be it its me i you we '
                 'some any please pls plz want need like get give show find look looking new old one two pair set from by at as '
                 'lucia jason item items id ids code codes clothes clothing piece pieces outfit outfits wear no yes ok okay lol lmao omg thx thanks '
                 'thank bro bruh guys hey hi hello yo nice cool good great best bad what why how where when who which here there now '
                 'just also too very much more less game save ps5 xbox pc mod menu tool site link pic picture photo image'.split())

_D = {}                           # the site's data, read once (_data)
_L = {}                           # what our own lists say, read once (_live)
_LOCK = threading.Lock()


class AnyError(Exception):
    def __init__(self, code, detail=None):
        super().__init__(code)
        self.code, self.detail = code, detail


def joaat(s):
    h = 0
    for ch in s.lower().encode('utf-8'):
        h = (h + ch) & 0xffffffff
        h = (h + (h << 10)) & 0xffffffff
        h ^= h >> 6
    h = (h + (h << 3)) & 0xffffffff
    h ^= h >> 11
    return (h + (h << 15)) & 0xffffffff


def _style(name):
    m = STYLE.search(name or '')
    return m.groups() if m else None


# ---------------------------------------------------------------- the site's data (engine/sitepieces_data.py)
def _data():
    """The index of the site's clothes, built once: models, ids, hashes, names, styles."""
    if _D:
        return _D
    with _LOCK:
        if _D:
            return _D
        import hashlib
        import sitepieces_data as S
        raw = zlib.decompress(base64.b64decode(''.join(S.DATA_Z)))
        if hashlib.sha256(raw).hexdigest() != S.SHA:
            raise AnyError('layout', 'sitepieces_data')
        d = json.loads(raw)
        tags = [''] + d['tags']
        models, by_id, by_hash, by_name, by_style, by_type = [], {}, {}, {}, {}, {}
        for i, (name, pretty, sub, fm, img, alts, sts, rows) in enumerate(d['m']):
            st = _style(name)
            rig = st[1] if st else ''
            m = {'i': i, 'name': name, 'pretty': pretty, 'sub': d['subs'][sub], 'fm': fm, 'img': bool(img), 'alts': alts, 'sts': sts,
                 'style': '%s_%s_%s' % st if st else None, 'type': st[0] if st else None, 'rig': rig,
                 'num': int(st[2]) if st else None, 'body': RIG_BODY.get(rig, 'other'),
                 'plain': bool(st) and name.startswith('%s_%s_%s_' % st),
                 'rows': [{'id': r[0], 'kind': r[1], 'tag': tags[r[2]], 'c': ['#' + x for x in (r[3], r[4]) if x], 'who': r[5]} for r in rows]}
            models.append(m)
            if m['style']:
                by_style.setdefault(m['style'], []).append(i)
                by_type.setdefault((m['type'], rig), []).append(i)
            for k, r in enumerate(m['rows']):
                by_id.setdefault(r['id'], []).append((i, k))
        for own in (True, False):                        # a name is its own model's first (versions of a piece are models too)
            for m in models:
                for x in [m['name']] if own else m['alts']:
                    by_name.setdefault(x, m['i'])
                    by_hash.setdefault(joaat(x), (m['i'], x))
        for v in by_id.values():                         # an id of several models: a whole, plain one first
            v.sort(key=lambda p: (not models[p[0]]['plain'], models[p[0]]['rows'][p[1]]['kind'] == 't', p[0]))
        states = {BASE, *d['sn']} | {s for m in models for v in m['sts'].values() for s in v}
        words = {}
        try:                                             # (the site's names of the ids too: "Court shoes")
            import neon_outfits
            known = neon_outfits.known_ids()
        except ImportError:                              # pragma: no cover - always in a build
            known = {}
        for m in models:
            k = next((known.get(int(r['id'], 16)) for r in m['rows'] if known.get(int(r['id'], 16))), None)
            for w in set(_words(' '.join((m['pretty'], m['sub'], m['type'] or '', k[2] if k else '')))):
                words.setdefault(w, set()).add(m['i'])
        _D.update(models=models, id=by_id, hash=by_hash, name=by_name, style=by_style, type=by_type, sn=d['sn'],
                  sn_r={v: k for k, v in d['sn'].items()}, states=frozenset(states), layers=frozenset(d['layers']), words=words,
                  subs=d['subs'])
    return _D


def _words(s):
    return [w for w in WORD.findall((s or '').lower().replace('&', ' ')) if len(w) > 1]


# ---------------------------------------------------------------- what our own lists say (catalogue, NPC pieces, pictures)
def _live():
    """Our catalogue's pieces (shop), the NPC pieces with drawing data (npc), the pictures, the slots and the pieces that can
    show by style, by kind and by place: built once from the lists the app ships (nothing of a save)."""
    if _L:
        return _L
    D = _data()
    with _LOCK:
        if _L:
            return _L
        import neon_outfits as N
        import npcwear
        import outfit_builder as OB
        import wear_now as W
        pics = N.pics()
        known = N.known_ids()
        groups = {k & 0xffffffff: v for k, v in (N.catalog().get('groups') or {}).items()}
        tile = {}                                         # every piece of the wardrobe pages (our catalogue and Save Garage's names)
        for n in (0, 1):
            ours, S, how, at = {'%08x' % (g['item'] & 0xffffffff): g for g in N.garment_catalog(n)}, OB.static(n), W.alone(n), W._shop(n)
            of = {h: T for T in S['tiles'] for h in T['ids']}
            for h in dict.fromkeys((*ours, *of)):
                g, T, k, look, x = ours.get(h) or {}, of.get(h) or {}, known.get(int(h, 16)), S['look'].get(h) or {}, tile.get(h)
                st = next((y for y in map(_style, (g.get('code') or '', *(T.get('k') or '').split(':')[1:])) if y), None)
                style = '%s_%s_%s' % st if st else '%s_%s_%03d' % (k[0], k[1], k[4]) if k else None
                if x and (not style or RIG_BODY.get(style.split('_')[-2]) != WHO[n]):
                    continue                             # (a piece in both lists: the one of its own body)
                state, why, own = how.get(h) or (BASE, 'npc_only', False)
                slot = g.get('slot') or at.get(int(h, 16))
                tile[h] = {'n': n, 'name': g.get('name') or S['names'].get(h) or T.get('name') or '', 'slot': '%08x' % (slot & 0xffffffff) if slot else T.get('slot') or '',
                           'group': g.get('group') or '', 'pic': g.get('pic') or look.get('pic'), 'style': style, 'colour': g.get('colour'),
                           'state': state, 'why': why, 'own': own, 'tone': look.get('tone'), 'c': [look['rgb']] if look.get('rgb') else [], 'ids': T.get('ids') or [h]}
        shop = {h: x for h, x in tile.items() if x['why'] is None}
        owned = {h: x for h, x in tile.items() if x['own']}
        npc = {}
        for kit, p in npcwear.PIECES.items():
            if p.get('body') not in WHO:
                continue
            st = _style((p.get('model') or '') + '_')
            states = p.get('states') or []
            npc[kit] = {'n': WHO.index(p['body']), 'name': p.get('name') or '', 'slot': p.get('slot') or '', 'model': p.get('model') or '',
                        'style': '%s_%s_%s' % st if st else None, 'state': BASE if BASE in states or not states else states[0], 'states': tuple(states)}
        for m in D['models']:                             # 15 ids the site files as colour patterns only (templates) are pieces of
            for r in m['rows']:                           # our lists (seen worn in real saves, or with a drawing record): pieces
                if r['kind'] == 't' and (r['id'] in shop or r['id'] in npc or r['id'] in owned):
                    r['kind'] = 'c'
        slot_of = {}                                      # model -> its slot (the most of its ids'), (type, rig) -> the same
        type_slot = {}
        for m in D['models']:
            c = {}
            for r in m['rows']:
                k = known.get(int(r['id'], 16))
                s = tile.get(r['id'], {}).get('slot') or npc.get(r['id'], {}).get('slot') or ('%08x' % k[3] if k and k[3] else None)
                if s:
                    c[s] = c.get(s, 0) + 1
            if c:
                best = max(sorted(c), key=c.get)
                slot_of[m['i']] = best
                if m['type']:
                    t = type_slot.setdefault((m['type'], m['rig']), {})
                    t[best] = t.get(best, 0) + 1
        type_slot = {k: max(sorted(v), key=v.get) for k, v in type_slot.items()}
        pool = {}                                         # style -> the pieces of it that can show (on that style's body only:
        fits = lambda st, n: RIG_BODY.get(st.split('_')[-2]) == WHO[n]      # an id some list files under the other body is not one)
        for h, s in shop.items():
            if s['style'] and fits(s['style'], s['n']):
                pool.setdefault(s['style'], {})[h] = 'shop'
        for h, s in npc.items():
            if s['style'] and fits(s['style'], s['n']):
                pool.setdefault(s['style'], {}).setdefault(h, 'npc')
        for m in D['models']:
            for r in m['rows']:
                x = shop.get(r['id']) or npc.get(r['id'])
                if r['kind'] != 't' and m['style'] and x and fits(m['style'], x['n']):
                    pool.setdefault(m['style'], {}).setdefault(r['id'], 'shop' if r['id'] in shop else 'npc')
        _L.update(pics=pics, known=known, groups=groups, shop=shop, npc=npc, owned=owned, tile=tile, slot=slot_of, type_slot=type_slot,
                  pool=pool, N=N, W=W)
    return _L


def _rgb(c):
    try:
        return tuple(int(c[k:k + 2], 16) for k in (1, 3, 5))
    except (ValueError, TypeError, IndexError):
        return None


def _far(a, b):
    """How far two colours ('#rrggbb' lists) are apart (the first colour of each); unknown: far."""
    x, y = _rgb(a[0]) if a else None, _rgb(b[0]) if b else None
    if not x or not y:
        return 1e6
    rm = (x[0] + y[0]) / 2
    return (2 + rm / 256) * (x[0] - y[0]) ** 2 + 4 * (x[1] - y[1]) ** 2 + (2 + (255 - rm) / 256) * (x[2] - y[2]) ** 2


# ---------------------------------------------------------------- one piece, as the page shows it
def _site_of(h):
    """(model, row) of an id on the site's list, or (None, None)."""
    D = _data()
    p = D['id'].get(h)
    if not p:
        return None, None
    m = D['models'][p[0][0]]
    return m, m['rows'][p[0][1]]


def _pic_of(m=None, style=None, shop_pic=None):
    pics = _live()['pics']
    if shop_pic and shop_pic in pics:
        return shop_pic
    style = style or (m and m['style'])
    if not style:
        return None
    story = m is not None and not m['plain'] and not m['name'].startswith(('cs_', 'fchar_'))
    for s in ((('story_' + style,) if story else ()) + (style + '_full', style) + (() if story else ('story_' + style,))):
        if s in pics:
            return s
    return None


def _name_of(h, m=None):
    L = _live()
    x = None
    try:
        x = L['N'].piece_name(int(h, 16)) if h else None
    except (ValueError, TypeError, KeyError):
        x = None
    if x:
        return x
    for src in ('tile', 'npc'):
        if h in L[src] and L[src][h]['name']:
            n, tone = L[src][h]['name'], L[src][h].get('tone')
            return '%s (%s)' % (n, tone) if tone and tone not in n else n
    k = L['known'].get(int(h, 16)) if h else None         # six.mics.dev's word order ("Court shoes"), before its heading's
    if m is not None:                                    # ("Shoes Courts")
        return (k and k[2]) or m['pretty'] or m['name']
    return (k and k[2]) or ''


def _state_of(m, name=None):
    """The state that draws a model (its main look: the base state when that is one of them)."""
    if m is None:
        return BASE
    sts = m['sts'].get(name or m['name']) or m['sts'].get(m['name']) or []
    return BASE if not sts or BASE in sts else sts[0]


def _src(h):
    L = _live()
    return 'shop' if h in L['shop'] else 'npc' if h in L['npc'] else None


def _worn(h, m=None, state=None, name=None):
    """The way a piece is worn: the text's own state where "Wear it now" takes it, else the wardrobe pages' for a piece of theirs, the
    drawing record's for an NPC piece, the model's for any other (a text's state stays there: nothing is put on)."""
    L = _live()
    if h in L['npc'] and h not in L['shop']:
        x = L['npc'][h]
        return state if state in x['states'] else x['state']
    x = L['tile'].get(h)
    if x and (x['why'] is None or x['own']):
        return L['W'].way_of(x['n'], h, state) or x['state']
    return state or _state_of(m, name)


def _cand(h, state=None):
    """A piece that can show, for 'use' and 'like': {'id', 'state', 'src', 'name', 'c', 'pic'}."""
    L = _live()
    m, r = _site_of(h)
    src = _src(h)
    s = L['shop'].get(h) or {}
    st = _worn(h, m, state)
    return {'id': h, 'state': st, 'src': src, 'name': _name_of(h, m), 'c': list(r['c']) if r else list(s.get('c') or ()),
            'pic': _pic_of(m, s.get('style') or L['npc'].get(h, {}).get('style'), s.get('pic'))}


def _best(ids, c, num=None, styles=None):
    """Of pieces that can show ({id: src}), the closest: shop before npc, the nearest colour, the nearest style number."""
    def key(h):
        x = _cand(h)
        st = (styles or {}).get(h)
        return (_far(c, x['c']) if c else 0, abs(st - num) if num is not None and st is not None else 0, x['src'] != 'shop', h)
    return min(ids, key=key) if ids else None


def _styles_of(body, typ):
    """{style: {id: src}} of the styles of one kind (type) that can show on one body."""
    L = _live()
    rig = {'lucia': 'fr1', 'jason': 'mr1'}.get(body)
    if not rig or not typ:
        return {}
    pre = '%s_%s_' % (typ, rig)
    return {s: v for s, v in L['pool'].items() if s.startswith(pre)}


# 2.2.0 THE CLOSEST PIECE (the owner: "everything have to stick to the NPC"). Of the 6,584 clothes pieces of the 1,254 characters whose
# clothes nobody has seen work, 267 can show on Lucia or Jason (a shop piece, or one with a drawing record). For the others closest() names
# the pieces that can and come nearest: the same style in another colour (2,468 of them), else another style of the same kind, or of a kind
# that looks like it (SISTER: only kinds no shop has for that body). The game draws a shop piece itself, so it shows and stays on.
SISTER = {k: v.split() for k, v in {
    'pantspyjama': 'pantstrack pantschinos', 'pantswork': 'pantscargo pantsjeans', 'pantschinos': 'pantsdress pantsjeans', 'pantsduty': 'pantstactical pantscargo pantsdress',
    'pantsleggings': 'pantstrack', 'pantsturnout': 'pantscargo pantswork', 'pantstactical': 'pantscargo', 'pantsscrubs': 'pantstrack', 'skirtboho': 'skirtpencil skirttube',
    'skirtcustom': 'skirtpencil', 'skirtpleated': 'skirttube skirtpencil', 'shortsswim': 'shortssports shortscasual', 'shortsboard': 'shortssports shortscasual', 'shortswork': 'shortscargo',
    'shortscasual': 'shortschinos shortscargo', 'shoesboat': 'shoesloafers shoesmoccasin shoescanvas', 'shoesloafers': 'shoesmoccasin shoescanvas', 'shoesoxford': 'shoesbrogues shoesloafers bootsankle',
    'shoesbrogues': 'shoesoxford shoesloafers', 'shoesballet': 'shoesslippers shoescanvas', 'bootsankle': 'bootslogger bootswork', 'bootscowboy': 'bootslogger bootswork', 'bootscombat': 'bootstactical bootslogger',
    'bootslong': 'bootskneehigh', 'bootshiking': 'bootslogger bootswork', 'bootscasual': 'bootslogger bootswork', 'tshirtpolo': 'tshirtcrewneck', 'tshirtscoop': 'tshirtcrewneck', 'tshirtvneck': 'tshirtcrewneck',
    'tshirtoffshoulder': 'tshirtcrop', 'tshirtcrop': 'tanktopcropped', 'tshirtscrubs': 'tshirtcrewneck', 'basetopscrew': 'tshirtcrewneck', 'shirtblouse': 'shirtcasual shirtdress', 'shirtduty': 'shirttactical shirtcasual',
    'shirtcrop': 'tshirtcrop', 'sweatshirtturtleneck': 'sweatshirtcrewneck', 'sweatshirtvneck': 'sweatshirtcrewneck', 'jacketsuit': 'jacketblazer', 'jacketbiker': 'jacketracer jacketbomber', 'jacketcardigan': 'hoodiezip',
    'jacketleather': 'jacketbiker jacketracer', 'jacketduty': 'jacketbomber', 'jacketwindbreaker': 'jackettrack', 'swimsuitplunge': 'swimsuitsport', 'fullbodyoveralls': 'fullbodyboilersuit',
    'watchsmart': 'watchcasual', 'watchdress': 'watchcasual', 'watchmedici': 'watchcasual', 'watchsports': 'watchcasual', 'ringsassort': 'ringssignet', 'ringsmulti': 'ringssignet ringsassort',
    'ringsice': 'ringssignet ringsassort', 'ringssignet': 'ringsassort', 'necklacemulti': 'necklacechain', 'necklaceriviere': 'necklacechain', 'necklacerosary': 'necklacebead necklacechain',
    'necklacepearl': 'necklacebead necklacechain', 'necklacebead': 'necklacechain', 'piercingsmulti': 'piercinginvearlobesmulti piercinginvearlobeshoop', 'piercingshoop': 'piercinginvearlobeshoop',
    'piercingsdangle': 'piercingsdrop piercinginvearlobeshoop', 'piercingsdrop': 'piercinginvearlobeshoop', 'braceletdiamond': 'braceletchain', 'braceletmulti': 'braceletchain braceletbeaded',
    'specsround': 'specsrectangle shadesround', 'specssquare': 'specsrectangle', 'gloveswork': 'glovessports', 'glovestactical': 'glovessports', 'glovesmotor': 'glovessports', 'armortorsoswat': 'armortorsomilitary',
    'hattrucker': 'hatcapcasual', 'hatcappolice': 'hatcapcasual', 'hatstraw': 'hatfedora hatsun', 'hatflatcap': 'hatcapcasual', 'hatpanama': 'hatfedora', 'helmetpolice': 'helmettactical'}.items()}


def _kinds():
    """{(body, kind): {id: its style's number}} of the pieces that can show, built once."""
    L = _live()
    if 'kinds' not in L:
        out = {}
        for style, ids in L['pool'].items():
            t, rig, num = style.rsplit('_', 2)
            for h in ids:
                out.setdefault((RIG_BODY.get(rig), t), {}).setdefault(h, int(num))
        L['kinds'] = out
    return L['kinds']


def closest(h, n=5):
    """The pieces that can show and come nearest to one that cannot (above), best first, at most n: [{'id', 'state', 'src', 'name', 'c',
    'pic', 'how': 'same' | 'near', 'slot'}]. The nearest colour comes first, then the nearest style. [] when nothing is like it."""
    m, r = _site_of(h)
    if m is not None:
        typ, body, style, num, c = m['type'], m['body'], m['style'], m['num'], list(r['c']) if r else []
    else:                                                # a piece of the game's own lists that the site does not have: its kind and body
        import item_id
        t, x = item_id._type_of(int(h, 16)), _live()['tile'].get(h) or {}
        typ, body, style, num, c = t[0], RIG_BODY.get(t[1]), x.get('style'), None, list(x.get('c') or ())
        if style:
            typ, num, body = style.rsplit('_', 2)[0], int(style[-3:]), RIG_BODY.get(style.split('_')[-2])
    if body not in WHO or not typ:
        return []
    same, kinds, seen, out = _live()['pool'].get(style) or {}, _kinds(), {h}, []

    def add(ids, how):
        def key(x):
            row = _site_of(x)[1]
            return (_far(c, row['c'] if row else (_live()['tile'].get(x) or {}).get('c') or []) if c else 0, abs(ids[x] - num) if num is not None else 0, _src(x) != 'shop', x)
        for x in sorted((x for x in ids if x not in seen), key=key)[:n - len(out)]:
            seen.add(x)
            y = _cand(x)
            out.append(dict(y, how=how, slot=(_live()[y['src']].get(x) or {}).get('slot') or None))
    add({x: num or 0 for x in same}, 'same')
    for t in (typ, *SISTER.get(typ, ())):
        if len(out) >= n:
            break
        add(kinds.get((body, t)) or {}, 'near')
    return out


def _way(h, m, r):
    """(way, use) of one id (see WHAT CAN SHOW)."""
    L = _live()
    if h in L['shop']:
        return 'shop', _use(h)
    if h in L['npc']:
        return 'npc', _use(h)
    if m is None or h in L['owned']:                     # not the site's (or only for a save that has it): the closest of our lists
        x = next(iter(closest(h, 1)), None)
        return 'owned' if h in L['owned'] else x['how'] if x else 'none', _use(x and x['id'])
    c = r['c'] if r else []
    if m['body'] == 'other':
        body = OTHER_RIG.get(m['rig']) or ('lucia' if m['fm'] == 'F' else 'jason')
        near = _styles_of(body, m['type'])
        ids = {k: v for s in near.values() for k, v in s.items()}
        nums = {k: int(s[-3:]) for s, v in near.items() for k in v}
        b = _best(ids, c, m['num'], nums)
        return 'other', _use(b) if b else None
    same = L['pool'].get(m['style']) if m['style'] else None
    if same:
        return 'same', _use(_best(same, c))
    near = _styles_of(m['body'], m['type'])
    if near:
        ids = {k: v for s in near.values() for k, v in s.items()}
        nums = {k: int(s[-3:]) for s, v in near.items() for k in v}
        return 'near', _use(_best(ids, c, m['num'], nums))
    return 'none', None


def _use(h):
    if not h:
        return None
    x = _cand(h)
    return {'id': x['id'], 'state': x['state'], 'src': x['src'], 'name': x['name'], 'c': x['c']}


def _place(h, m):
    L = _live()
    slot = (L['tile'].get(h) or L['npc'].get(h) or {}).get('slot')
    if not slot and h:
        k = L['known'].get(int(h, 16))
        slot = '%08x' % k[3] if k and k[3] else None
    if not slot and m is not None:
        slot = L['slot'].get(m['i']) or L['type_slot'].get((m['type'], m['rig']))
    if not slot:
        slot = (_plain(h) or (None, None))[1]
    group = L['groups'].get(int(slot, 16)) if slot else None
    cat = GROUP_KEY.get(group) if group else None
    if not cat and m is not None:
        cat = SUB_CAT.get(m['sub'])
    return {'cat': cat or 'other', 'slot': slot}


# Colour names the lists get wrong, seen on a picture of the piece: kai's racer jacket (Discord, 2026-12-22) is lime green, not white
TAGS = {'4c919e47': 'lime green, white and red', 'ddd0a6f5': 'lime green, white and red'}


def _colours(m, h=None):
    """The colours of a site model; without one (m None), of the wardrobe pages' style piece h belongs to."""
    L, out = _live(), []
    if m is None:
        rows = [{'id': x, 'kind': 'c', 'tag': y['tone'], 'c': y['c']} for x in (L['tile'].get(h) or {}).get('ids') or () for y in [L['tile'].get(x)] if y]
        pool = L['pool'].get((L['tile'].get(h) or {}).get('style'))
        rows.sort(key=lambda r: r['id'] != h)
    else:
        rows, pool = m['rows'], L['pool'].get(m['style'])
    for r in rows:
        if r['kind'] == 't' or any(x['id'] == r['id'] for x in out):
            continue
        w = _src(r['id']) or ('owned' if r['id'] in L['owned'] else 'same' if pool else 'none')
        out.append({'id': r['id'], 'state': _worn(r['id'], m), 'name': TAGS.get(r['id']) or r['tag'] or None, 'c': list(r['c']), 'way': w})
        if len(out) >= COLOURS_MAX:
            break
    return out


def _like(h, m, use, who):
    """A few pieces that can show and look like this one: other colours of its style, other styles of its kind, its place."""
    L = _live()
    if m is None:
        xs = closest(h, LIKE_MAX + 1) if h in L['tile'] else []
        return [{'id': x['id'], 'state': x['state'], 'name': x['name'], 'pic': x['pic'], 'way': x['src'], 'use': _use(x['id'])}
                for x in xs if not use or x['id'] != use['id']][:LIKE_MAX]
    body = m['body'] if m['body'] != 'other' else (OTHER_RIG.get(m['rig']) or ('lucia' if m['fm'] == 'F' else 'jason'))
    seen, out = {h, use and use['id']}, []
    ids = list((L['pool'].get(m['style']) or {}) if m['body'] != 'other' else {})
    near = sorted(_styles_of(body, m['type']).items(), key=lambda kv: (abs(int(kv[0][-3:]) - (m['num'] or 0)), kv[0]))
    ids += [k for _, v in near for k in v]
    for x in ids:
        if x in seen:
            continue
        seen.add(x)
        c = _cand(x)
        out.append({'id': x, 'state': c['state'], 'name': c['name'], 'pic': c['pic'], 'way': c['src'], 'use': _use(x)})
        if len(out) >= LIKE_MAX:
            break
    return out


def _item(as_, inp, h=None, state=None, model=None, tag=None):
    """One card. h: the item id (8 hex, small letters) or None; model: a site model (its name) the text named; tag: a colour word
    that picks the colour of a model."""
    D, L = _data(), _live()
    m, r = _site_of(h) if h else (None, None)
    if model is not None and (m is None or m['name'] != model):
        mi = D['name'].get(model)
        m2 = D['models'][mi] if mi is not None else None
        if m2 is not None and h and any(x['id'] == h for x in m2['rows']):
            m, r = m2, next(x for x in m2['rows'] if x['id'] == h)
        elif m2 is not None and not h:
            m = m2
    template = bool(r and r['kind'] == 't')
    if m is not None and (not h or template):        # a model (or a template): one of its colours, the one the text names, else
        rows = [x for x in m['rows'] if x['kind'] != 't']   # the first that can show, else the first
        pick = next((x for x in rows if tag and x['tag'] == tag), None) or next((x for x in rows if _src(x['id'])), None) or (rows[0] if rows else None)
        if pick:
            if template:
                as_ = 'template'
            h, r = pick['id'], pick
        else:
            r = None
            if not template:
                h = None
    alt = model if model and m is not None and model != m['name'] and model in m['alts'] else None
    said = state                                         # the text's own way of wearing stays on the card; 'use' has the one that goes on
    if state is None:
        state = _worn(h, m, None, alt) if h else _state_of(m, alt) if m is not None else None
    s = L['tile'].get(h) if h else None
    n = L['npc'].get(h) if h else None
    body = ('lucia', 'jason')[s['n']] if s and (m is None or h in L['shop'] or h in L['owned']) else ('lucia', 'jason')[n['n']] if n else m['body'] if m is not None else 'other'
    style = (m and m['style']) or (s and s['style']) or (n and n['style'])
    way, use = _way(h, m, r) if h else (('none', None) if m is None else _way_model(m))
    if use and use['id'] == h:
        use['state'] = _worn(h, m, said)
    rows = [x for x in m['rows'] if x['kind'] != 't'] if m is not None else []
    colour = None
    if r is not None and r['kind'] != 't':
        colour = {'n': next((k + 1 for k, x in enumerate(rows) if x['id'] == r['id']), 1), 'name': TAGS.get(r['id']) or r['tag'] or None, 'c': list(r['c'])}
    elif s and (s.get('colour') or s['tone'] or s['c']):
        colour = {'n': int(s['colour']) if s.get('colour') else s['ids'].index(h) + 1 if h in s['ids'] else 1, 'name': s['tone'], 'c': list(s['c'])}
    name = (_name_of(h, m) if h else '') or (m and (m['pretty'] or m['name'])) or (n and n['name']) or ''
    pic = _pic_of(m, style, s and s.get('pic'))
    out = {'in': (inp or '')[:80], 'as': as_, 'id': h, 'state': state, 'named': said is not None, 'model': m['name'] if m is not None else (n and n['model']) or None,
            'style': style, 'name': name, 'body': body, 'who': WHO.index(body) if body in WHO else None, 'place': _place(h, m),
            'colour': colour, 'template': template, 'pic': pic, 'credit': CREDIT if pic or m is not None else None,
            'url': SITE + '/clothes?item=' + urllib.parse.quote(m['name']) if m is not None else None,
            'way': way, 'why': s['why'] if s and way not in ('shop', 'npc') and s['why'] != 'npc_only' else None, 'use': use,
            'colours': _colours(m, h) or ([{'id': h, 'state': state, 'name': None, 'c': [], 'way': way}] if h and way in ('shop', 'npc') else []),
            'like': _like(h, m, use, None)}
    same_names.colours(out)   # 2026-12-22 HOOK (SEARCH): its colours of one name ("Gilet Biker" black: 9300B144, 4C172372 ...) are "black 1", "black 2" ...
    return out


def _way_model(m):
    rows = [x for x in m['rows'] if x['kind'] != 't']
    if rows:
        return _way(rows[0]['id'], m, rows[0])
    L = _live()
    if m['style'] and L['pool'].get(m['style']):
        return 'same', _use(_best(L['pool'][m['style']], []))
    return _way('', m, None) if m['body'] == 'other' else ('none', None)


def _known(h):
    """Whether any list here knows an id as clothing."""
    L = _live()
    return h in _data()['id'] or h in L['tile'] or h in L['npc'] or _npc_only(h) or _plain(h) is not None


# 2026-12-23 HOOK (SHELF, the owner's wish EVERYTHING-17): the pieces of the site's list for one body that no list of ours can put on
# (no wardrobe tile, no NPC drawing data): only a name and a code. {cat: {'n', 'list': [[id, name]]}} by the Clothes page's categories, once a body
_UNSEEN, UNSEEN_MAX = {}, 300


def unseen(who):
    if who not in (0, 1):
        raise AnyError('bad_request', 'who')
    if who in _UNSEEN:
        return _UNSEEN[who]
    D, L, body, out, seen = _data(), _live(), ('lucia', 'jason')[who], {}, set()
    for m in D['models']:
        if m['body'] != body:
            continue
        for r in m['rows']:
            h = r['id']
            if r['kind'] == 't' or h in seen or h in L['tile'] or h in L['npc'] or h in L['shop']:
                continue
            seen.add(h)
            name = _name_of(h, m)
            if name:
                out.setdefault(_place(h, m)['cat'], []).append([h, name])
    for v in out.values():
        v.sort(key=lambda x: (x[1].lower(), x[0]))
    _UNSEEN[(who, 'all')] = out
    out = {k: {'n': len(v), 'list': v[:UNSEEN_MAX]} for k, v in out.items()}   # (thousands a kind: the first ones; the search finds any: unseen_find)
    _UNSEEN[who] = out
    return out


def unseen_find(who, q, limit=200):
    """2026-12-23 HOOK (SHELF round 5): those pieces whose name has every typed word, or whose code was typed. -> {'n', 'list': [[id, name, cat]]}"""
    if not isinstance(q, str) or not q.strip() or len(q) > 80:
        return {'n': 0, 'list': []}
    unseen(who)
    words = _words(q)
    code = q.strip().lower()
    code = code[2:] if code.startswith('0x') else code
    hit = [[h, name, cat] for cat, v in _UNSEEN[(who, 'all')].items() for h, name in v
           if (HEX8.fullmatch(code) and h == code) or (words and all(w in name.lower() for w in words))]
    return {'n': len(hit), 'list': hit[:limit]}


def garment(h):
    """Whether an id is a garment of the site's lists (wear_now: a piece worn that has no wardrobe place)."""
    return h in _data()['id']


def _plain(h, who=None):
    """(whose, place) of a piece of the player's clothes that no list has a name or a model for (wear_places_data), else None. who: the
    character asked for, where both have one."""
    import wear_now
    return next(((n, wear_now.place_of(n, h)) for n in ((1, 0) if who == 1 else (0, 1)) if wear_now.place_of(n, h)), None) if h else None


def _npc_only(h):
    try:
        import npcindex
        return bool(npcindex.info(h))
    except ImportError:                                  # pragma: no cover - always in a build
        return False


def _npc_item(as_, inp, h, state, who=None):
    """A piece only NPCs wear that has no drawing record and is not on the site's list (npcindex), or one of the player's clothes of which
    only the place is known (_plain): known, cannot show."""
    import npcindex
    x, plain = npcindex.info(h) or {}, _plain(h, who)
    body = x.get('body') if x.get('body') in WHO else WHO[plain[0]] if plain else 'other'
    return {'in': (inp or '')[:80], 'as': as_, 'id': h, 'state': state or BASE, 'named': state is not None, 'model': x.get('model') or None, 'style': None,
            'name': x.get('kind') or _name_of(h), 'body': body, 'who': WHO.index(body) if body in WHO else None,
            'place': _place(h, None), 'colour': None, 'template': False, 'pic': None, 'credit': None, 'url': None,
            'way': 'none', 'why': None, 'use': None, 'colours': [], 'like': []}


# ---------------------------------------------------------------- reading the text
def _state_word(w, m=None):
    """A state as the site writes it after 'state': 8 hex digits, or a state's name ('opencollar'); None when unknown."""
    D = _data()
    w = (w or '').strip().lower()
    w = w[2:] if w.startswith('0x') else w
    if HEX8.fullmatch(w):
        return w
    if w in D['sn_r']:
        return D['sn_r'][w]
    h = '%08x' % joaat(w)
    return h if h in D['states'] else None


class _Read:
    """The pieces of one text, in its order: (where, kind, payload)."""

    def __init__(self):
        self.found, self.said, self.unknown, self.npc, self.links = [], [], [], [], []

    def add(self, at, as_, inp, h=None, state=None, model=None, tag=None, end=None):
        """end: where the text of this piece ends, for lines() to write it as an id (None: lines() leaves that text as it is)."""
        if len(self.found) < MAX_FOUND:
            self.found.append((at, as_, inp, h, state, model, tag, end))

    def ped(self, model, outfit=None, at=0):
        if model and len(self.npc) < 32 and not any(x['model'] == model and x['outfit'] == outfit for x in self.npc):
            self.npc.append({'model': model, 'label': _label(model), 'outfit': outfit})


def _label(model):
    """Our name of a character model (the Characters page's: cs_vicki -> Vicki), or ''."""
    if model in ('player_story000_00', 'player_story000_01'):
        return ('Lucia', 'Jason')[int(model[-1])]
    try:
        import npc_ids
        return npc_ids.label(model)
    except Exception:                                    # noqa: BLE001 - a name is only shown
        return ''


def _blank(t, a, b):
    return t[:a] + ' ' * (b - a) + t[b:]


def _hexid(s):
    s = s.strip().lower()
    return s[2:] if s.startswith('0x') else s


def _site_link(R, url, at, end=None):
    """A six.mics.dev link: what it names."""
    D = _data()
    try:
        u = urllib.parse.urlsplit(url if '://' in url else 'https://' + url)
    except ValueError:
        return
    if not SITE_HOST.match(u.hostname or ''):
        return
    q = urllib.parse.parse_qs(u.query[:CUSTOM_MAX + 200], keep_blank_values=False)
    path = urllib.parse.unquote(u.path or '/').rstrip('/') or '/'
    one = lambda k: (q.get(k) or [''])[0][:200]
    pm = PIC_PATH.match(path)
    if pm:
        name = pm.group(1).lower()
        if name in D['name']:
            R.add(at, 'picture', url, model=name, end=end)
        return
    if path == '/clothes/outfits':
        model = one('model').lower()
        o = one('o')
        if model in D['name']:
            R.add(at, 'link', url, model=model, end=end)
        elif PED.fullmatch(model):
            R.ped(model, int(o) if o.isdigit() else None)
        return
    if path == '/customize':
        _customize(R, (q.get('o') or [''])[0][:CUSTOM_MAX + 1], url, at, end)
        return
    if path == '/clothes':
        item = one('item').lower()
        if item in D['name']:
            R.add(at, 'link', url, model=item, end=end)
        elif one('q'):
            R.add(at, 'search', url, model=one('q'), tag=(one('type'), one('body')))
        elif one('type') or one('body'):
            R.add(at, 'search', url, model='', tag=(one('type'), one('body')))


def _customize(R, o, url, at, end=None):
    """/customize?o=<base64url of {who, items: [{m, k, c, s, st}]}> (outfit-builder.js shareUrl, sixdb.js Outfit.link)."""
    D = _data()
    if not o or len(o) > CUSTOM_MAX:
        return
    try:
        raw = base64.urlsafe_b64decode(o + '=' * (-len(o) % 4))
        d = json.loads(raw.decode('utf-8'))
    except (binascii.Error, ValueError, UnicodeDecodeError, RecursionError):
        return
    _outfit_json(R, d, url, at, end)


def _outfit_json(R, d, inp, at, end=None):
    D = _data()
    if not isinstance(d, dict) or not isinstance(d.get('items'), list):
        return False
    got = False
    for x in d['items'][:80]:
        if not isinstance(x, dict):
            continue
        m = str(x.get('m') or '')[:120].lower()
        k = _hexid(str(x.get('k') or x.get('item') or ''))
        st = x.get('st') if x.get('st') is not None else x.get('var')
        state = _state_word(str(st)[:40]) if st not in (None, '') else None
        tag = str(x.get('c') or '')[:40].lower() or None
        if isinstance(x.get('item'), int) and not isinstance(x.get('item'), bool):
            k = '%08x' % (x['item'] & 0xffffffff)
        if isinstance(st, int) and not isinstance(st, bool):
            state = '%08x' % (st & 0xffffffff)
        if HEX8.fullmatch(k) and k != '00000000':
            R.add(at, 'link' if inp.startswith(('http', 'www', 'six')) else 'menu', inp, h=k, state=state, model=m if m in D['name'] else None, end=end)
            got = True
        elif m in D['name']:
            R.add(at, 'link' if inp.startswith(('http', 'www', 'six')) else 'model', inp, model=m, tag=tag, end=end)
            got = True
    return got


def _menu(R, t):
    """Mod menu look lines (npc.N=<ped>|look:K,=<ITEM>:<LAYER>,...) and an NPC dump: their items, then the text without them."""
    D = _data()
    for m in MENU.finditer(t):
        ped, rest = m.group(2).strip().lower(), m.group(3)
        if PED.fullmatch(ped):
            R.ped(ped, None, m.start())
        lk = MENU_LOOK.match(rest)
        for p in MENU_PAIR.finditer(rest[lk.end():] if lk else rest):
            h = p.group(1).lower()
            if h != '00000000':                          # (p.group(2), the layer, is never a piece nor a state)
                R.add(m.start() + p.start(), 'menu', p.group(0), h=h, state=BASE)
        t = _blank(t, m.start(), m.end())
    s = t.strip()
    if s[:1] == '{' and s[-1:] == '}':
        try:
            d = json.loads(s)
        except (ValueError, RecursionError):
            d = None
        if isinstance(d, dict) and isinstance(d.get('items'), list):
            if _outfit_json(R, d, 'json', 0):
                return ''
    return t


def _lines(R, t):
    """The site's copied lines: 'Slot: Label (model) · item 0x… · colour · state …', and its outfit titles."""
    D = _data()
    out, at = [], 0
    for line in t.split('\n'):
        o = OUTFIT_LINE.search(line)
        if o:
            model = o.group(1).lower()
            if model not in D['name']:
                R.ped(model, int(o.group(2)), at)
                line = ' ' * len(line)
        if '·' in line or '•' in line:
            it, st, mm = LINE_ITEM.search(line), LINE_STATE.search(line), LINE_MODEL.search(line)
            model = mm.group(1).lower() if mm and mm.group(1).lower() in D['name'] else None
            parts = [p.strip().lower() for p in re.split(r'[·•]', line)]
            tag = next((p for p in parts[1:] if p in set(x['tag'] for x in D['models'][D['name'][model]]['rows'])), None) if model else None
            state = _state_word(st.group(1), D['models'][D['name'][model]] if model else None) if st else None
            if it:
                R.add(at, 'line', line.strip(), h=it.group(1).lower(), state=state, model=model, end=at + len(line))
                line = ' ' * len(line)
            elif model and (tag or 'no item id' in line.lower() or ':' in line.split('(')[0]):
                R.add(at, 'line', line.strip(), model=model, tag=tag)
                line = ' ' * len(line)
        out.append(line)
        at += len(line) + 1
    return '\n'.join(out)


def _tokens(R, t):
    D = _data()
    skip = 0
    for m in TOKEN.finditer(t):
        g, s, at = m.lastgroup, m.group(0), m.start()
        if at < skip:                                    # (the state read with the id before it)
            continue
        if g == 'id16':
            x = _hexid(s)
            h, st = x[:8], x[8:]
            if st != '00000000' and h != '00000000' and (_known(h) or st in D['states'] or _list_known(h, st)):   # (2026-12-24: the big list's too)
                R.add(at, 'id16', s, h=h, state=st, end=m.end())
        elif g == 'pair':
            a, sep, b = re.match(r'(?:0[xX])?([0-9a-fA-F]{8})[ \t]*([:/+])[ \t]*(?:0[xX])?([0-9a-fA-F]{8})', s).groups()
            a, b = a.lower(), b.lower()
            if b in D['layers']:                         # ITEM:LAYER (a mod menu's pair): the item at its base state
                R.add(at, 'menu', s, h=a, state=BASE, end=m.end())
            elif b in D['states'] and not _known(b):
                R.add(at, 'item', s, h=a, state=b, end=m.end())
            else:
                _one_hex(R, at, '0x' + a, a, None)       # (no end, 2026-12-23: 'a/b' stays as it is, the readers of today read both ids)
                _one_hex(R, at + 1, '0x' + b, b, None)
        elif g == 'hex':
            h = _hexid(s)
            sa = STATE_AFTER.match(t, m.end())
            state = (BASE if sa.group(1) else sa.group(2).lower()) if sa else None
            sn = None if sa else STATE_NAME.match(t, m.end())
            end = None                                   # (a plain id is read as it is by the readers of today)
            if sn and _state_word(sn.group(1)):          # 'state opencollar': a state by its name
                sa, state, end = sn, _state_word(sn.group(1)), sn.end()
            if state and (_known(state) or state not in D['states'] and int(state, 16) in D['hash']):
                state = None                             # '· 0x<next id>' in a list joined with dots: the next piece, not a state
            if state:
                skip = sa.end()
            if s.isdigit() and not _known(h) and int(h, 16) not in D['hash'] and not _is_part(h) and (not _on_list(h) or _custom(h) and _is_number(s)):      # (2026-12-28: a custom is the last thing 8 digits can be)
                _number(R, at, s, m.end())               # 8 digits that are no id we know: maybe a number
            else:
                _one_hex(R, at, s, h, state, end)
        elif g == 'num':
            _number(R, at, s, m.end())
        elif g == 'name':
            w = s.lower()
            if w in D['name']:
                R.add(at, 'model', s, model=w)
                continue
            st = _style(w)
            key = '%s_%s_%s' % st if st else None
            if key in D['style'] and w.startswith(key):
                ms = [D['models'][i] for i in D['style'][key]]
                ms = [x for x in ms if x['name'].startswith(w)] or (ms if w == key else [])
                if ms:
                    R.add(at, 'model', s, model=next((x['name'] for x in ms if x['plain']), ms[0]['name']))


def _custom(h):
    """2026-12-28 a piece made of others (engine/customs.py): it has no name of its own anywhere else"""
    import allparts
    return bool((allparts.piece(h) or {}).get('custom'))


def _is_number(s):
    """8 digits that are, as a plain number, an id or a file hash our lists know"""
    v = int(s)
    h = '%08x' % v
    return v in _data()['hash'] or _known(h) or _list_known(h) and not _custom(h)


def _number(R, at, s, end=None):
    """A plain number (also a signed 32-bit one): an item id or a file hash that our lists know, else nothing."""
    D = _data()
    v = int(s)
    if not -0x80000000 <= v <= 0xffffffff or v == 0:
        return
    h = '%08x' % (v & 0xffffffff)
    if _known(h) or _list_known(h) and not _custom(h):    # (2026-12-26: the big list's too: 5,636 pieces only it has gave no answer as a number; 2026-12-28: a custom is only told by its hex digits)
        R.add(at, 'number', s, h=h, end=end)
    elif v & 0xffffffff in D['hash']:
        R.add(at, 'number', s, model=D['hash'][v & 0xffffffff][1])


def _one_hex(R, at, s, h, state, end=None):
    D = _data()
    if h == '00000000':
        return
    if _known(h) or state and not _clothing(h) and _list_known(h) and _list_exact(h, state):       # (2026-12-26: a piece only the big list has, with its state behind it: that very version)
        R.add(at, 'item', s, h=h, state=state, end=end)
    elif int(h, 16) in D['hash'] and not _list_known(h):  # (2026-12-26: a top and a chain have the very id a model's file name hashes to: the piece, not "can't show this one")
        R.add(at, 'file', s, model=D['hash'][int(h, 16)][1])
    elif ('0x' + h.upper()) not in R.unknown and len(R.unknown) < 200 and (s[:2].lower() == '0x' or re.search('[a-f]', h) or _is_part(h) or _on_list(h)):
        R.unknown.append('0x' + h.upper())


def _search(q, who=None, slot=None, filt=None, limit=SEARCH_MAX):
    """Pieces whose names have every word of q (a colour word picks the colour): [(model name, tag)]."""
    D, L = _data(), _live()
    words = [w for w in _words(q) if w not in STOP and len(w) >= 3]
    tags = {x['tag'] for m in D['models'] for x in m['rows'] if x['tag']}
    colour = next((w for w in words if w in tags), None)
    words = [w for w in words if w not in tags]
    typ, body = (filt or ('', ''))
    if not words and not typ and not body:
        return []
    hits = None
    for w in words:
        got = set()
        for k, v in D['words'].items():
            if k == w or (len(w) >= 3 and (k.startswith(w) or (w.endswith('s') and k.startswith(w[:-1])) or (len(w) >= 4 and w in k))):
                got |= v
        hits = got if hits is None else hits & got
        if not hits:
            return []
    ms = [D['models'][i] for i in (hits if hits is not None else range(len(D['models'])))]
    if typ:
        ms = [m for m in ms if m['sub'].lower() == typ.lower()]
    if body:
        ms = [m for m in ms if m['fm'] == ('F' if body.lower().startswith(('f', 'w', 'l')) else 'M')]
    if slot:
        ms = [m for m in ms if _place(None, m)['slot'] == slot or _place(None, m)['cat'] == slot]
    if colour:
        ms = [m for m in ms if any(x['tag'] == colour for x in m['rows'])]
    want = WHO[who] if who in (0, 1) else None
    def rank(m):
        rows = [x for x in m['rows'] if x['kind'] != 't']
        can = any(_src(x['id']) for x in rows)
        return (m['body'] != want if want else False, m['body'] == 'other', not can, not (m['style'] and L['pool'].get(m['style'])),
                not m['plain'], m['name'])
    out = []
    seen = set()
    for m in sorted(ms, key=rank):
        if m['style'] in seen:                           # one card a style (its versions are the same piece)
            continue
        seen.add(m['style'] or m['name'])
        out.append((m['name'], colour))
        if len(out) >= limit:
            break
    return out


def _scan(text):
    """(what a text names: _Read, the text as read: CRLF as LF, our codes and every link blanked out)."""
    _data(), _live()
    t = text[:MAX_TEXT].replace('\r\n', '\n').replace('\r', '\n')
    R = _Read()
    for m in list(CODE.finditer(t)):                     # our codes and Save Garage's: the readers of today read them
        code = m.group(0).rstrip('.,;:)]}>\'"')
        if len(R.said) < 20 and code not in R.said:
            R.said.append(code)
        t = _blank(t, m.start(), m.end())
    for m in list(URL.finditer(t)):                      # links: the site's are read, any other skipped whole
        url = html.unescape(m.group(0)).rstrip('.,;:)]}>\'"')
        _site_link(R, url, m.start(), m.end())
        R.links.append((m.start(), m.end()))
        t = _blank(t, m.start(), m.end())
    t = _menu(R, t)
    t = _lines(R, t)
    _tokens(R, t)
    return R, t


def _set_item(kit, state):
    """2026-12-24 (seen: a shared Roxy, "the game can't show 7 of them, the closest pieces go on"): the card of one piece of an outfit code, by the very rules of a code
    pasted alone (read()): a code of the big list, a head's too, and a piece the game draws by its record are that very piece. None: no list knows it."""
    inp = '0x' + kit.upper()
    if not _known(kit):
        return _list_item(inp, kit, state) if not _clothing(kit) and _list_known(kit, state) else None
    it = _npc_item('code', inp, kit, state) if not _clothing(kit) else _item('code', inp, kit, state)
    _drawn_too(it)
    return _own_card(it, inp, kit, state)


def _own_card(it, inp, h, state):
    """2026-12-25 A CODE IS ITS OWN PIECE (found by pasting one code of every place in the real page: a fur hat, a vest, a helmet copied from its own card came back as
    "a colour pattern, the game can't show it", or as another colour of it; every eleventh version of the big list): where the big list has this very version and the
    game's record draws it, the card is that piece, not the colour pattern of the clothes site and not its closest one. A shop's own card of the same id stays."""
    if (it['id'] != h or it['way'] not in ('shop', 'npc', 'owned')) and _list_exact(h, state):
        li = _list_item(inp, h, state)
        if li['way'] == 'npc':                           # (only by the game's record: a shop piece Wear it now can't put on stays as it is)
            import allparts
            if it.get('name') and li['name'] == (allparts.piece(h, state) or {}).get('label'):       # (2026-12-26: no name of the game, only the word on its card: the
                li['name'] = li['use']['name'] = re.sub(r'\s*\([^()]*\)$', '', it['name'])           #  clothes site's word then, "Nightgown", not "nightgown 1")
            return li
    return _named_piece(it, h, state)


def _named_piece(it, h, state):
    """2026-12-25 (the owner, with a friend's code of the nightgown: 3FE6FCE8 was "a colour pattern, not a piece. Here is the piece: the game can't show this one, and nothing close", and
    the code to copy led to the same card): a colour pattern of the clothes site that the big list has as a piece IS that piece, by its own code; and a piece nobody has the game's record
    of names one that goes on in its place (_stand_in), as a code of the big list does. 945 of the 953 codes that said "nothing close" have one."""
    import allparts
    x = allparts.known(h, state) if it['template'] else None
    if it['way'] == 'none':
        got = _stand_in(h, it)
        if got:
            it['way'], it['use'] = got
            it['why'] = None
    elif it['way'] == 'owned' and not it['use']:           # (2026-12-26: a mission's or a hideout's piece names the closest one too, for who does not have it)
        it['use'] = (_stand_in(h, it) or (None, None))[1]
    k = allparts.known(h, state) if it['way'] in ('near', 'same') else None
    if k and k['how'] == 'c' and k['place']:                 # (its shelf there: a nightgown is a dress, the clothes site's word was "Bottoms")
        it['place'] = {'cat': k['place'], 'slot': it['place']['slot'], 'where': k['label']}
    if x and x['how'] == 'c' and it['use']:
        it['way'] = {'shop': 'same', 'npc': 'same', 'owned': 'near', 'other': 'near'}.get(it['way'], it['way'])       # (what goes on is another colour of it, or a piece like it)
        it.update({'as': 'item', 'template': False, 'id': h, 'state': state or BASE, 'named': state is not None, 'colour': None, 'colours': [],
                   'name': _name_of(h, None) or re.sub(r'\s*\([^()]*\)$', '', it['name'] or '') or x['name']})
    return it


def _stand_in(h, it):
    """(way, use) from the big list for a piece that can't go into a save: another colour of its shape that can ('same'), else the piece that list names for this code, else for another
    colour of its shape ('near'); only what goes on the character it is made for. None: nothing."""
    import allparts
    import anywear as AW
    m, r = _site_of(h)
    rows = m['rows'] if m is not None else ()
    kits = [h, *(x['id'] for x in rows if x['id'] != h)]
    own = allparts.known(h)
    hue = next((x['c'][0] for x in ((r,) if r else ()) + tuple(rows) if x and x['c']), None) or _tone(h, (own or {}).get('state'))      # (a colour pattern has none of its own: the first of its shape)
    who = it['who'] if it.get('who') in (0, 1) else (own or {}).get('who')
    whos = [who] if who in (0, 1) else [0, 1]

    def use(kit, st):
        y = allparts.piece(kit, st)
        if y is None or y['adult'] and not (own and own['adult']) or not any(AW.goes(AW.way(n, y['id'], y['state'])) for n in whos):
            return None
        import drawings
        src = 'npc' if drawings.has(y['id']) and y['state'] in drawings.states(y['id']) else 'shop'
        return {'id': y['id'], 'state': y['state'], 'src': src, 'name': y['name'] or it.get('name') or '', 'c': []}

    for kit in kits:
        x = allparts.known(kit)
        u = use(kit, x['state']) if x and x['how'] == 'g' else None
        if u:
            return 'same', u
    for kit in kits:
        y = allparts.near(kit)
        u = y and next((u for u in (use(*v) for v in _by_colour(*y['near'], hue)) if u), None)
        if u:
            return 'near', u
    # no list names one (14 shapes: blouses, work shorts, V-necks, a doctor's coat ...): a piece of the same shelf for this character, the closest colour
    kind = (m['type'] or m['name']) if m is not None else ''
    place = next((x for w, x in SHELF if kind.startswith(w)), None) or (own or {}).get('place')      # (2026-12-26: a shape the clothes site has not: its place in the big list)
    if place and it.get('who') in (0, 1):
        import allparts_data as D
        best = []
        for c in D.CARDS:
            if D.PLACES[c[0]][0] == place and c[4] in ('lb', 'jb')[it['who']] and not c[5] & 5:
                k, st = allparts.start_code(c)[:8], allparts.start_code(c)[8:]
                best += [(d, k2, s2) for d, k2, s2 in _by_colour(k, st, hue, True)[:1]]
        for _, k, st in sorted(best):
            u = use(k, st)
            if u:
                return 'near', u
    return None


SHELF = (('tshirt', 'x:t-shirts'), ('tanktop', 'x:tank-tops'), ('shirt', 'x:shirts'), ('hoodie', 'x:hoodies'), ('sweatshirt', 'x:sweatshirts'), ('jacket', 'x:jackets'), ('coat', 'x:coats'), ('vest', 'x:vests'),
         ('shorts', 'x:shorts'), ('pants', 'x:pants'), ('skirt', 'x:skirts'), ('dress', 'x:dresses'), ('armortorso', 'x:body-armour'), ('armorleg', 'x:leg-armour'), ('boots', 'x:boots'), ('shoes', 'x:shoes'))


def _card(kit, st):
    """The card of the big list a version stands on (a row of allparts_data.CARDS), or None."""
    import allparts_data as D
    if not _CARDS:
        for c in D.CARDS:
            for i in range(0, len(c[8]), 6):
                _CARDS.setdefault(('%08x' % c[8][i], c[8][i + 1]), c)
    return _CARDS.get((kit, D.STATES.index(st))) if st in D.STATES else None


def _tone(kit, st):
    """The colour ('#rrggbb') of a version of the big list, or None."""
    import allparts_data as D
    c = _card(kit, st)
    i = next((i for i in range(0, len(c[8]), 6) if '%08x' % c[8][i] == kit and D.STATES[c[8][i + 1]] == st), None) if c else None
    return '#' + D.TONES[c[8][i + 3]].split(',')[0].lstrip('#') if i is not None and D.TONES[c[8][i + 3]] else None


def _by_colour(kit, st, hue, far=False):
    """[(piece, state)]: the versions of the card a piece of the big list stands on, the closest to a colour ('#rrggbb') first; without a colour that piece alone. (The pink nightgown: the
    light pink T-shirt dress, not the grey one.) far: [(how far its colour is, piece, state)]"""
    import allparts_data as D
    c = _card(kit, st) if hue else None
    rgb = lambda x: [int(x[i:i + 2], 16) for i in (0, 2, 4)]                              # noqa: E731
    if c is None:
        return [(1e9, kit, st)] if far else [(kit, st)]
    want, out = rgb(hue.lstrip('#')), []
    for i in range(0, len(c[8]), 6):
        v, tone = c[8][i:i + 6], D.TONES[c[8][i + 3]].split(',')[0]
        if tone and not v[5] & 384 and v[5] & 7 < 3:                                     # (not one shoe of a pair, not a form the game does not use)
            out.append((sum((a - b) ** 2 for a, b in zip(rgb(tone), want)), ('%08x' % v[0], D.STATES[v[1]]) != (kit, st), i, '%08x' % v[0], D.STATES[v[1]]))
    out.sort()
    return ([(d, k, s) for d, *_, k, s in out] or [(1e9, kit, st)]) if far else [(k, s) for *_, k, s in out] + [(kit, st)]


_CARDS = {}


def _set(nth, kits, code, name='', look=None, look_name=None, gone=False, problem='', parts=(), npc=None):
    """One outfit code as the page shows it (the module text, 'outfits'). 2026-12-23 (XO2, the whole look): 'parts' [{'code', 'rows': [one row
    as part_code's, 'how' the way it goes on: 'bb' 'lp' 'ink' 'cos' 'body']}], 'npc' (an NPC from IDs: its pieces) and 'leftNames' (what of it
    this version can't put on, each {'how', 'kind', 'id', 'name'}: never left out without a word)."""
    items, left, rows, names = [], 0, [], []
    for kit, state in kits[:SET_PIECES]:
        it = _set_item(kit, state)
        got = _kit_part(nth, kit) if it is None else None        # (hair, a tattoo ... in an outfit code of another tool: as itself)
        if it is not None:
            # (2026-12-25 a man's piece in a code made on Lucia, a mascot suit: "0 go on now, the game has no drawing data for it", while its card puts it on her)
            if nth in (0, 1) and it.get('who') in (0, 1) and it['who'] != nth and it.get('id'):
                import anywear as AW
                if AW.goes(AW.way(nth, it['id'], it.get('state') or BASE)):
                    it['here'] = nth
            items.append(it)
        elif got:
            rows.append(got)
        else:
            left += 1                                    # a piece no list here knows
    if parts and nth in (0, 1):
        got, gone_ = _xo_parts(nth, parts)
        rows += got
        names += gone_
    if npc is not None and nth not in (0, 1):
        npc = None
    return {'code': code[:4000], 'who': nth, 'name': (name or '')[:60], 'look': {'id': look, 'name': look_name or look} if look else None,
            'lookGone': bool(gone), 'items': items, 'left': left + max(0, len(kits) - SET_PIECES), 'problem': problem, 'parts': rows[:PARTS_MAX * 4],
            'npc': npc if isinstance(npc, dict) else None, 'leftNames': names[:40], 'skin': any(isinstance(p, dict) and p.get('how') == 'skin' for p in parts or ()),
            'without': [p['id'] for p in parts or () if isinstance(p, dict) and p.get('how') == 'without' and look]}   # 2026-12-23 Take from this NPC: what of the look does not come


def _kit_part(nth, kit):
    """A piece of an outfit code that is no clothes but a part of ours that goes on alone (part_code.read): {'code', 'rows'} or None."""
    import part_code
    rows = [r for r in part_code.read(kit) if r['how'] in ('bb', 'lp', 'ink') and r['who'] in (None, nth)]
    return {'code': '0x' + kit.upper(), 'rows': rows[:1]} if rows else None


def _xo_parts(nth, parts):
    """The parts of an XO2 code (xo_codes 'parts') as the page's rows, and the names of those this version does not have."""
    import cosmetics as CO
    import look_parts as LP
    import part_code
    from sgx import tattoos
    from sgx164 import barber as BB
    who, rows, gone = WHO[nth], [], []
    lp = {r['id']: r for r in LP.offer()[who]}
    in_sets = {k for x in parts if x['how'] == 'lp' and len((lp.get(x['id']) or {}).get('kits') or ()) > 1 for k in lp[x['id']]['kits']}
    parts = [x for x in parts if not (x['how'] == 'lp' and len((lp.get(x['id']) or {}).get('kits') or ()) == 1 and lp[x['id']]['kits'][0] in in_sets)]   # (a set and one of its pieces: each kit once)
    ink = {r['id']: r for r in tattoos.offer() if r['who'] == who}
    cos = CO._by()[who]
    for x in parts:
        how = x['how']
        if how == 'bb':
            o = next((r for r in BB.OFFER[who].get(x['kind']) or () if r['id'] == x['id']), None)
            kind = part_code.BB_KIND.get(x['kind'])
            if o and kind:
                rows.append({'code': '0x' + x['id'].upper(), 'rows': [part_code._row(kind, nth, 'bb', x['id'], o['name'])]})
            else:
                gone.append(_gone_name(x))
        elif how == 'lp':
            e = lp.get(x['id'])
            if e:
                rows.append({'code': '0x' + e['kits'][0].upper() if len(e['kits']) == 1 else '', 'rows': [part_code._row(e['kind'], nth, 'lp', e['id'], '', e['names'])]})
            else:
                gone.append(_gone_name(x))
        elif how == 'ink':                               # (one the save wears that no parlour sells: the page finds it in that save's list)
            e = ink.get(x['id'])
            rows.append({'code': '0x' + x['id'].upper(), 'rows': [part_code._row('tattoo', nth, 'ink', x['id'], e['name'] if e else '')]})
        elif how == 'cos':
            r = cos.get(x['id'])
            if r and r.get('ok') is not False:
                rows.append({'code': '0x' + x['id'].upper(), 'rows': [dict(part_code._row(r['kind'], nth, 'cos', x['id'], r.get('name') or ''), colour=r.get('colour'))]})
            else:
                gone.append(_gone_name(x, r.get('name') if r else ''))
        elif how == 'body':
            shape = {}
            for k in x['kits']:
                b = next((r for r in part_code.read(k) if r['how'] == 'body'), None)
                if b:
                    shape[b['id']] = k
            if shape:
                rows.append({'code': '', 'rows': [{'kind': 'sliders', 'who': nth, 'how': 'body', 'id': '', 'name': '', 'from': [], 'more': 0, 'at': None, 'n': len(shape),
                                                   'shape': shape, 'whole': bool(x.get('whole'))}]})
            if len(shape) < len(x['kits']):
                gone.append(_gone_name({'how': 'body'}))
    return rows, gone


def _gone_name(x, name=''):
    """A part this version does not have, as the card names it (the page has the words for its kind): {'how', 'kind', 'id', 'name'}."""
    return {'how': x['how'], 'kind': x.get('kind') or '', 'id': (x.get('id') or '')[:40], 'name': (name or '')[:60]}


def _sets(text):
    """(the text without its outfit codes, [(where, outfit)]): ours first (an XO1 code of one piece is written as that piece's id, so it is a
    card like any other), then Save Garage's."""
    import sharescan
    import xo_codes
    t, out, moved = text[:MAX_TEXT], [], []              # moved: (where a code stood, how much longer the text got there)
    for x in reversed(xo_codes.find(t)):
        new = ' '
        if x.get('problem'):
            out.append((x['at'], _set(None, [], x['code'], problem=x['problem'])))
        elif len(x['kits']) == 1 and not x['look'] and not x['lookGone'] and not x.get('parts') and not x.get('npc'):
            new = ' ' + xo_codes.ids(x['kits'])[0] + ' '
        else:                                            # its own name, else the words before it on its line
            line = t[t.rfind('\n', 0, x['at']) + 1:x['at']]
            name = x['name'] or ('' if CODE.search(line) or xo_codes.HEAD.search(line) else sharescan._name(line, label_end=True))
            out.append((x['at'], _set(x['nth'], x['kits'], x['code'], name, x['look'], x['lookName'], x['lookGone'], parts=x.get('parts') or (), npc=x.get('npc'))))
        t = t[:x['at']] + new + t[x['end']:]
        moved.append((x['at'], len(new), len(new) - (x['end'] - x['at'])))

    def place(p):                                        # a place in the text as it is now -> in the text as it was pasted: their order
        far = 0
        for at, n, d in reversed(moved):
            if p < at + far + n:
                break
            far += d
        return p - far
    if SG_OUTFIT.search(t):
        from sgx import featurelib
        try:
            got = sharescan.scan(t)['items']
        except featurelib.FeatureError:
            got = []
        for x in got:
            r = x.get('read') or {}
            if x['kind'] == 'outfit':
                nth = 1 if r.get('nth') == 1 or r.get('who') == 'jason' else 0
                name = x.get('title') or (r.get('labelName') if r.get('label') not in (None, 'cbe62f7c') else '') or ''       # ("Outfit": no name)
                out.append((place(int(x.get('at') or 0)), _set(nth, [(k['item'], k['state']) for k in r.get('kits') or []], r.get('code') or x['code'], name)))
            elif x['kind'] == 'bad' and SG_OUTFIT.match(x.get('code') or ''):
                out.append((place(int(x.get('at') or 0)), _set(None, [], SG_WORD.match(x['code']).group(0), problem=str(x.get('problem') or 'share_bad_code'))))
    once = {}
    for _, x in sorted(out, key=lambda y: y[0]):
        once.setdefault((x['code'], x['problem']), x)    # (the same code twice: one card)
    out = list(once.values())
    return t, out[:SETS_MAX], len(out) - SETS_MAX if len(out) > SETS_MAX else 0


def _clothing(h):
    return h in _data()['id'] or h in _live()['tile'] or h in _live()['npc']


def _is_part(h):
    """Hair, a tattoo, a body slider ...: a code of ours that is no clothes (part_code.py)."""
    import part_code
    return not _clothing(h) and bool(part_code.read(h))


def _parts(R, person):
    """2.2.0 (module text, 'parts'): what the codes that are no clothes are (part_code.py). They leave 'unknown'; every position of a body
    slider in the text is one part (a body); what only comes with its whole character, and the numbers of a place, are left out where the
    text names the character itself."""
    import part_code
    out, shape, left, names, lone = [], {}, [], [], None
    for u in R.unknown:
        rows = part_code.read(u[2:])
        if not rows:
            left.append(u)
        elif rows[0]['how'] == 'body':
            shape[rows[0]['id']] = u[2:].lower()
            names.append((rows[0]['name'], rows[0]['at']))
        elif rows[0]['how'] is None and rows[0]['kind'] in ('layer', 'slider') or person and rows[0]['kind'] == 'body':
            lone = lone or {'code': u, 'rows': rows}
        else:
            out.append({'code': u, 'rows': rows})
    if shape:
        out.append({'code': '', 'rows': [{'kind': 'sliders', 'who': None, 'how': 'body', 'id': '', 'name': names[0][0] if len(names) == 1 else '', 'from': [], 'more': 0,
                                          'at': names[0][1] if len(names) == 1 else None, 'n': len(shape), 'shape': shape}]})
    if lone and not out and not left and not R.found and not person:
        out.append(lone)
    R.unknown = left
    return sorted(out, key=lambda x: x['rows'][0]['kind'] == 'body')      # (what can go on first)


# 2026-12-23 CODES NOBODY HAS A RECORD OF (CODES-6, EVERYTHING-11): what players of the owner's Discord called a code no list of ours has
# (reports DISCORD.md, DISCORD2.md, read by a helper in the channel exports). A pasted one says it, and honestly that it can't go on yet and
# why ('norecord': no drawing data for it anywhere; 'typo': one letter off a code we have, 'like'; 'misread': read off a photo). Their words
# are a player's, never a record: nothing here makes one up, and nothing of this is ever written into a save.
PLAYERS_SAID = {
    'ebfaec96': ('hair of "Julia", the Cuban dancer', 'norecord', ''),
    '8dce80f3': ('facial overlay 2 (make-up) of that dancer', 'norecord', ''),
    '99d36c78': ('spider web chest tattoos (an NPC tattoo)', 'norecord', ''),
    '5d9474ef': ('octopus tattoo', 'norecord', ''),
    'f66a1dc0': ('a tattoo over the whole chest (an NPC tattoo)', 'norecord', ''),       # (DISCORD3: first read as a part of a club woman)
    'af993df4': ('a tattoo over the whole chest (worn by the model 0x0D709010C326EC67, look 16)', 'norecord', ''),
    '52d4228a': ('Lucia fishnet dress', 'norecord', ''),
    '045dece2': ('Lucia fishnet dress', 'norecord', ''),
    '00b91c72': ('a hair, for the face "CMP ectasy"', 'norecord', ''),
    '9c005408': ('a hair', 'norecord', ''),
    'f3d6756b': ('Knee High Leather Boots (Black Patent Crocodile)', 'misread', ''),
    'c3eec734': ('', 'typo', 'c3eec7e4'),
}


def _heard(unknown):
    """[{'code', 'said', 'why', 'like'}] of the unknown codes players named (PLAYERS_SAID)."""
    out = []
    for u in unknown:
        x = PLAYERS_SAID.get(u[2:].lower())
        if x:
            out.append({'code': u, 'said': x[0], 'why': x[1], 'like': '0x' + x[2].upper() if x[2] else ''})
    return out


def read(text, who=None, slot=None, limit=60):
    """What a pasted text names (the module text). Never raises for a text: AnyError only for a broken build ('layout')."""
    if not isinstance(text, str):
        raise AnyError('bad_request')
    text, sets, unread = _sets(text)
    who = who if who in (0, 1) else None
    slot = slot.lower() if isinstance(slot, str) and (HEX8.fullmatch(slot.lower()) or slot.lower() in GROUP_KEY.values() or slot == 'other') else None
    limit = max(1, min(LIMIT_MAX, limit if isinstance(limit, int) and not isinstance(limit, bool) else 60))
    R, _ = _scan(text)
    todo, keys = [], set()
    for at, as_, inp, h, state, model, tag, _end in sorted(R.found, key=lambda x: x[0]):
        if h and not _known(h) and not _clothing(h) and _list_known(h, state):
            if (h, state) not in keys:                   # 2026-12-24 ANY PIECE: a code of the big list is a card that goes on
                keys.add((h, state))
                todo.append(('list', inp, h, state, None, None))
            continue
        if h and (_is_part(h) or not _known(h) and not _clothing(h)):      # hair with its state behind it, and ids no list has: no cards of clothes
            if '0x' + h.upper() not in R.unknown:
                R.unknown.append('0x' + h.upper())
            continue
        for as2, inp2, h2, st2, model2, tag2 in (((as_, inp, h, state, model, tag),) if as_ != 'search'
                                                 else (('link', inp, None, None, n, c) for n, c in _search(model, who, slot, tag))):
            key = (h2, st2) if h2 else ('m', model2, tag2)
            if key in keys or (h2 and (h2, None) in keys):
                continue
            keys.add(key)
            todo.append((as2, inp2, h2, st2, model2, tag2))
    for u in list(R.unknown):                            # 2026-12-24 ANY PIECE: a code only the big list has is a card that goes on too
        h = u[2:].lower()
        if _list_known(h) and (h, None) not in keys:      # (a head part too: wearNow gives it to look_parts, engine/anywear.py)
            keys.add((h, None))
            todo.append(('list', u, h, None, None, None))
            R.unknown.remove(u)
    if sets:                                             # (an outfit code is read above: said has the other kinds only)
        R.said = [c for c in R.said if not SG_OUTFIT.match(c)]
    if not todo and not sets and not R.said and not R.unknown and not R.npc and len(text.strip()) <= WORDS_MAX:
        todo = [('name', text.strip(), None, None, name, colour) for name, colour in _search(text, who, slot)]
    items, seen, left = [], set(), 0
    for k, (as_, inp, h, state, model, tag) in enumerate(todo):
        if len(items) >= limit:                          # (more: what is left, before a template could fall onto a colour shown)
            left = len(todo) - k
            break
        it = _list_item(inp, h, state) if as_ == 'list' else _npc_item(as_, inp, h, state, who) if h and not _clothing(h) \
            else _item(as_, inp, h, state, model, tag)
        _drawn_too(it)
        if h and as_ != 'list' and not tag:               # (a colour named beside the code, the clothes site's: that colour)
            it = _own_card(it, inp, h, state)
        key = (it['id'], it['state']) if h and it['id'] else ('m', it['model'], (it['colour'] or {}).get('name'), it['id'])
        if key not in seen:                              # a template and its colour, a model and its colour's id: one card
            seen.add(key)
            if it['id'] and _adult(it['id']):
                it['adult'] = True
            items.append(it)
    p = _person(text, R, bool(items or sets))
    parts = _parts(R, bool(p and p['rows'])) if R.unknown else []
    listed = _listed(R)                                  # (2026-12-24: always [] now: the big list's codes are cards, _list_item)
    left += max(0, len(parts) - PARTS_MAX)
    return {'ok': True, 'items': items, 'more': left + unread, 'said': R.said, 'unknown': R.unknown, 'npc': R.npc, 'outfits': sets, 'person': p, 'parts': parts[:PARTS_MAX],
            'heard': _heard(R.unknown), 'listed': listed}


def _list_known(h, state=None):
    """2026-12-24 ANY PIECE: a code of the big list (allparts.known) that is no head part: 'g' it goes on, 'c' a stand-in goes on."""
    import allparts
    x = allparts.known(h, state)
    return bool(x and x['how'] in ('g', 'c'))


def _list_exact(h, state):
    """The big list has this very version (its state, or the base one when none is named)."""
    import allparts
    x = allparts.piece(h, state)
    return bool(x) and x['state'] == (state or BASE)


def _list_item(inp, h, state):
    """2026-12-24 ANY PIECE (the owner: "I want all the pieces to work"): a code of the big list as a card that goes on: its name, place, id,
    state and 'use' {id, state, src, name}: the piece itself ('npc': the game's drawing record, engine/npcwear.py; 'shop': the shops sell
    it), or for a code nobody has the game's record of (allparts how 'c') the piece that stands in for it ('near', its name in 'use')."""
    import allparts
    import drawings
    x = allparts.known(h, state)
    ref = allparts.piece(*allparts.near(h, state)['near']) if x['how'] == 'c' else allparts.piece(h, x['state'])
    st = x['state']
    src = 'npc' if drawings.has(ref['id']) and ref['state'] in drawings.states(ref['id']) else 'shop'
    use = {'id': ref['id'], 'state': ref['state'], 'src': src, 'name': ref['name'], 'c': []}
    who = x['who']
    out = {'in': (inp or '')[:80], 'as': 'item', 'id': h, 'state': st, 'named': state is not None, 'model': (ref or {}).get('model') or None, 'style': None,
           'name': x['name'] or ref['name'], 'body': WHO[who] if who in (0, 1) else 'other', 'who': who,
           'place': {'cat': x['place'], 'slot': ref['slot'] or None, 'where': x['label']}, 'colour': None, 'template': False, 'pic': None,
           'credit': None, 'url': None, 'way': 'npc' if x['how'] == 'g' and src == 'npc' else 'shop' if x['how'] == 'g' else 'near', 'why': None, 'use': use,
           'colours': [{'id': h, 'state': st, 'name': None, 'c': [], 'way': 'npc'}] if x['how'] == 'g' and src == 'npc' else [], 'like': []}
    if x['adult']:
        out['adult'] = True
    return out


def _goes_for(who, kit, state):
    """Whether a piece goes on for the character a code is for (None: for one of the two). 2026-12-26: a body armour of Lucia only shows when she owns it; its one
    colour with a record was offered for the other six, and "Put it on" was refused."""
    import anywear as AW
    return any(AW.goes(AW.way(n, kit, state)) for n in ((who,) if who in (0, 1) else (0, 1)))


def _drawn_too(it):
    _drawn_one(it)
    if it.get('id') and re.fullmatch(r'[a-z0-9]+(?:_[a-z0-9]+){3,}', it.get('name') or ''):       # (a file's name is no name for a user: the word of its card)
        import allparts
        x = allparts.piece(it['id'], it.get('state') or BASE)
        if x and x['name']:
            it['name'] = x['name']
    if it.get('template') and it.get('way') not in ('shop', 'npc'):    # a template: another colour of its model that the game draws by its record
        import drawings
        for c in it.get('colours') or []:
            st = c.get('state') or BASE
            if c.get('id') and drawings.has(c['id']) and st in drawings.states(c['id']) and _goes_for(it.get('who'), c['id'], st):
                it['way'], it['why'] = 'same', None            # (this colour can't show; the same style in that colour can: anypiece's 'same')
                it['use'] = {'id': c['id'], 'state': st, 'src': 'npc', 'name': c.get('name') or it.get('name') or '', 'c': list(c.get('c') or [])}
                c['way'] = 'npc'
                break


def _drawn_one(it):
    """2026-12-24 ANY PIECE: a card of another list whose piece cannot show by the shops or the 142 NPC pieces, but has the game's drawing
    record in that way of wearing (engine/drawings.py), goes on that way ('npc', the piece itself in 'use')."""
    import drawings
    h = it.get('id')
    if not h or it.get('way') in ('shop', 'npc', 'owned') or it.get('template'):
        return                                           # ('owned': a story piece, a hideout watch ...: only a save that has it, never by a record)
    st = it.get('state') or BASE
    if drawings.has(h) and st in drawings.states(h):
        it['way'], it['why'] = 'npc', None
        it['use'] = {'id': h, 'state': st, 'src': 'npc', 'name': it.get('name') or '', 'c': []}


def _on_list(h):
    import allparts
    return allparts.known(h) is not None


def _adult(h):
    """2026-12-24 a piece the big list shows only while the 18+ switch is on: a pasted code of one says so, without its name."""
    import allparts
    x = allparts.known(h)
    return x is not None and x['adult']


def _listed(R):
    """2026-12-24 (the owner: "all the codes we have to have them, I mean, registered"): the unknown codes that a card of the big list has
    (engine/allparts.py known): named, with their place, never "a code we do not know". They leave 'unknown'. Nothing here says that the game
    can draw one ('how': 'u' = not checked yet): the page shows it on the figure only."""
    import allparts
    out, left = [], []
    for u in R.unknown:
        x = allparts.known(u[2:].lower())
        (out if x and x['how'] not in ('g', 'c') else left if not x else []).append(x or u)
    R.unknown = left
    return out[:LISTED_MAX]


def _person(text, R, more):
    """2.2.0 The NPC a pasted text names (npc_code.read): by their own hash code or model name, by their face, or by a list of their pieces
    (at least half of them theirs): {'kind', 'code', 'h8', 'h16', 'model', 'name', 'same', 'total', 'rows': [up to 8 looks]}; None for clothes,
    words and codes nobody knows, and, when the text holds pieces too (more), for an NPC no look can be put on for."""
    import npc_code
    c = npc_code.read(text)
    if not c or c['kind'] in ('piece', 'none') or (c['kind'] == 'list' and (c['share'] < .5 or c.get('noface'))):
        return None
    c['rows'] = [r for r in c['rows'] if r.get('look')][:8]          # (a crowd's model has up to eight faces)
    if c.get('people'):                                  # 2026-12-22 (engine/crowd.py): the people players exported, those that can go on
        c['people'] = [r for r in c['people'] if r.get('offer')][:8]
    if not c['rows'] and not c.get('people') and (more or c['kind'] in ('face', 'list')):
        return None
    if c['rows'] or c.get('people'):                     # what it is made of is the NPC's: no "codes we do not know"
        own = {x.upper() for x in (c['h8'], c['code']) if x}
        R.unknown = [] if c['kind'] == 'list' else [u for u in R.unknown if u[2:] not in own]
    return c


def here(r, say):
    """read()'s answer for the save that is open (2.2.0): say(who, [(id, state)]) -> {id: (state, why)}, wear_now.ask for that save. A
    mission's or a hideout's piece the save has goes on there ('shop'); so does one no list can show that the character wears now (its own
    code, copied and pasted back); every piece's way of wearing is the one that save takes."""
    want, every = {0: {}, 1: {}}, r['items'] + [it for x in r.get('outfits') or [] for it in x['items']]
    for it in every:
        if it['who'] is not None:
            for x in (it, *it['colours'], *it['like'], *([it['use']] if it['use'] else [])):
                if x['id'] and (x is not it or it['way'] != 'other'):       # no way named: that save's own
                    want[it['who']].setdefault(x['id'], it['state'] if x is it and it['named'] else None)
    got = {n: say(n, list(v.items())) for n, v in want.items() if v}
    import npcwear
    drawn = lambda it: it['way'] == 'npc' and it['id'] not in npcwear.PIECES                    # noqa: E731  (2026-12-24: a drawn piece of any body)
    lone = [it for it in every if it['id'] and (it['way'] == 'none' and it['model'] is None or drawn(it)) and it['who'] is not None
            and (got.get(it['who']) or {}).get(it['id'], (None, 'none'))[1]]
    for n in (0, 1):                                     # a piece no list tells whose it is: whoever wears it in this save
        mine = [it for it in lone if it['who'] == 1 - n]
        for k, (st, why) in (say(n, [(it['id'], it['state'] if it['named'] else None) for it in mine]) if mine else {}).items():
            if why is None:
                got.setdefault(n, {})[k] = (st, None)
                for it in mine:
                    if it['id'] == k:
                        it['who'], it['body'] = n, WHO[n]
    import anywear
    import wear_now
    for it in every:                                     # (2026-12-24: a drawn piece the open save refuses for a reason no record goes around)
        why = ((got.get(it['who']) or {}).get(it['id']) or (None, None))[1]
        if drawn(it) and why and why not in anywear.BY_RECORD:
            use = (_stand_in(it['id'], it) or (None, None))[1]              # (2026-12-26: never without the closest one that goes on)
            it['way'], it['why'], it['use'] = 'owned' if why in wear_now.ONLY_OWNED else 'near' if use else 'none', why, use
    for it in every:
        g = got.get(it['who']) or {}
        for x in (*it['colours'], *it['like'], *([it['use']] if it['use'] else [])):
            st, why = g.get(x['id']) or (None, 'none')
            if why is None:
                x['state'] = st
                if x.get('way') == 'owned':
                    x['way'] = 'shop'
                if isinstance(x.get('use'), dict) and x['use']['id'] == x['id']:
                    x['use'] = dict(x['use'], state=st)
        st, why = g.get(it['id']) or (None, 'none')
        if why is None and it['way'] != 'other':
            if it['way'] not in ('shop', 'npc'):         # this save has it, or its character wears it now
                it['way'], it['why'], it['use'] = 'shop', None, dict(_use(it['id']), src='shop', state=st)
            elif it['use'] and it['use']['id'] == it['id']:
                it['use']['state'] = st
    return r


def lines(text):
    """For the readers of today (share_route.detect, npc_ids.read): the text with what only this module reads written the way they
    read ids, IN ITS PLACE ('0x<id>' or '0x<id>.0x<state>'): a number, 16 hex digits, item/state (item:layer), an id with a state
    by its name, a line of the site, a link of the site (any other link taken out: no id is read out of it); everything else
    stays as it is (names, states, '->' decorations, the face and hair ids this module does not know). None when nothing had to
    change, and for an NPC dump (npc_ids.people reads it). A model (several colours) is not written: its colour is the user's pick."""
    if not isinstance(text, str) or not text.strip() or text.lstrip()[:1] == '{' or not _new_forms(text[:MAX_TEXT]):
        return None
    R, _ = _scan(text)
    t = text[:MAX_TEXT].replace('\r\n', '\n').replace('\r', '\n')
    D = _data()
    put = {}                                             # (start, end) -> the ids written there
    for at, as_, inp, h, state, model, tag, end in R.found:
        if end is None:
            continue
        put.setdefault((at, end), [])
        p = D['id'].get(h) if h else None
        if not h or (p and D['models'][p[0][0]]['rows'][p[0][1]]['kind'] == 't'):
            continue                                     # (a model, or a colour pattern: not written as a piece)
        put[(at, end)].append('0x%s%s' % (h.upper(), '.0x' + state.upper() if state else ''))
    for a, b in R.links:
        put.setdefault((a, b), [])
    if not put:
        return None
    kept = []                                            # 2026-12-23: a range inside another (a site link in a site line) is folded into it,
    for (a, b), ids in sorted(put.items(), key=lambda x: (x[0][0], -x[0][1])):   # else the splices use old places and eat the lines after it
        if kept and a < kept[-1][1]:
            kept[-1][1] = max(kept[-1][1], b)
            kept[-1][2] += [x for x in ids if x not in kept[-1][2]]
        else:
            kept.append([a, b, list(ids)])
    for a, b, ids in reversed(kept):
        t = t[:a] + ' ' + ' '.join(ids) + ' ' + t[b:]
    return t


_NEW = re.compile(r'six\.mics\.dev|\bstate[ \t]*:?[ \t]*[a-z][a-z0-9_]{1,40}|(?<![0-9A-Za-z])(?:0[xX])?[0-9a-fA-F]{16}(?![0-9A-Za-z])|(?<![0-9A-Za-z])(?:0[xX])?[0-9a-fA-F]{8}[ \t]*[/+][ \t]*(?:0[xX])?[0-9a-fA-F]{8}(?![0-9A-Za-z])'
                  r'|(?<![\w.#$/:-])-?\d{4,10}(?![\w.:/])|[a-z0-9]_(?:fr1|mr1|fb1|mb1|fo1|mo1)_\d{3}|\bitem\s+0x[0-9a-f]{8}', re.I)


def _new_forms(t):
    """Whether a text holds anything the readers of today do not read: a site link, 16 hex digits, item/state, a number, a model
    name or a site line. A Kerosene line or NPC dump (npc_ids.people reads those) and our codes are not new."""
    return bool(_NEW.search(t))
