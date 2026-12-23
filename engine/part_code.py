# -*- coding: utf-8 -*-
# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
"""2.2.0 (Trial) A CODE THAT IS NO CLOTHES (Paste anything, engine/anypiece.py). Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor),
Discord https://discord.gg/vmpcVMerAN, GPL-3.0.

The owner, 2026-12-22: "everything, all the codes have to work". Players do not only pass on clothes: of 725 codes posted in one channel
about hair, faces and tattoos, 607 are in this tool's own lists, and the paste box said "unknown" to 485 of them. This names them:

read(kit) -> [row], the one that can go on first; [] for a code no list has (kit: 8 hex)
  {'kind', 'who': 0 | 1 | None (both), 'how', 'id', 'name', 'from': [names of the characters that have it], 'more': how many others, 'at',
   'look': of a 'body' the first of them (its id in Character Swap)}
  kind   'hair' 'colour' 'beard' 'beardColour' 'brows' 'lashes'      hair; 'colour' and 'beardColour' are its colours
         'eyes'   (2.2.0) another character's eyes that go on alone (look_parts kind 'eyes': the 28 of npc_ids.eye_choices), 'from' first
                  the character they are named after, 'colour' the iris ('#rrggbb' or None). Any other eye code is a 'body' row ('id'
                  'eyes'): whose eyes they are, never put on alone
         'tattoo' one of the salon's (or the game's own)    'tattoos' 'skin' of another character (look_parts.py): 2026-12-23 the one
                  piece the code is, 'what' the game says it is ('tattoo' 'makeup' ''), 'part' its place ('chest', 'lipstick' ...)
         'slider' one position of a body slider ('id' the slider, 'at' its value, 'name' its name)
         'body'   a piece of a face or a body that comes with its whole character only ('id' its role: eyes, hands, complexion ..., or the
                  game's own word for its place where no role is known: 'lashes' of 18 men, a monster's 'beard'; '' without a word)
         'layer'  no piece: the place a piece sits (the second number of a mod menu's ITEM:LAYER)
  how    'bb' the barber's (id of barber.OFFER)   'lp' another character's (id of look_parts.offer)   'ink' the Tattoo editor's
         'body' the body sliders'   None nothing here can put it on alone

Only names and numbers this tool already has (barber_shop, look_parts, sgx.tattoos, bodysliders, npc_code); nothing is guessed."""
import threading

import characters as C
import look_parts as LP
import npc_code
import tattoo_places as TP
from sgx164 import barber as BB, bodysliders as BS, charlooks as CL

WHO = ('lucia', 'jason')
BB_KIND = {'style': 'hair', 'colour': 'colour', 'beard': 'beard', 'beardColour': 'beardColour', 'brows': 'brows', 'lashes': 'lashes'}
# a piece of a character npc_code finds a wearer of: only what a role says, so clothes stay clothes
BODY = frozenset(('head', 'eyes', 'hands', 'feet', 'teeth', 'eyecaps', 'complexion', 'overlay', 'decal', 'bodydecal', 'build', 'haircolour', 'hair', 'brows', 'lashes', 'tattoo'))
MOST = 3                               # names said of the characters that have it
_LOCK, _AT = threading.Lock(), {}


def _row(kind, who, how, id_, name='', names=(), at=None, look=''):
    names = list(dict.fromkeys(x for x in names if x))
    return {'kind': kind, 'who': who, 'how': how, 'id': id_, 'name': str(name or ''), 'from': names[:MOST], 'more': max(0, len(names) - MOST), 'at': at, 'look': look}


def _index():
    """{kit: [(rank, row)]}, once."""
    with _LOCK:
        if _AT:
            return _AT
        import barber_shop                 # noqa: F401  (it puts 13 beards more in barber.OFFER)
        from sgx import tattoos
        out = {}
        put = lambda kit, rank, row: out.setdefault(str(kit).lower(), []).append((rank, row))          # noqa: E731
        for n, who in enumerate(WHO):
            for kind, rows in BB.OFFER[who].items():
                if kind not in BB_KIND:
                    continue
                for r in rows:
                    if r['source'] == 'more':                # (beards the barber's way did not show on a PS5, app._barber_visible: a character's
                        continue                             # own beard, with its drawing data, is the way that is offered: look_parts below)
                    row = _row(BB_KIND[kind], n, 'bb', r['id'], r['name'])
                    put(r['id'], 0, row)
                    for k in {r.get('model'), r.get('wears'), r.get('rowItem'), *(r.get('pieces') or ()), *(r.get('shades') or ())} - {None, '', r['id']}:
                        put(k, 2, row)
            for r in LP.offer()[who]:
                row = _row(r['kind'], n, 'lp', r['id'], '', r['names'])
                if r['kind'] == 'eyes':                      # 2.2.0: the iris colour for the card's dot (None: not read safely)
                    row['colour'] = r.get('colour')
                if r['kind'] in LP.SETS:                     # 2026-12-23 what the game says it is, and the place of a piece alone
                    row['what'], row['part'] = r['what'], r['parts'][0] if len(r['kits']) == 1 else ''
                for k in r['kits']:
                    put(k, 1 if len(r['kits']) == 1 else 3 + len(r['kits']), row)
        for r in tattoos.offer():
            put(r['id'], 0, _row('tattoo', WHO.index(r['who']), 'ink', r['id'], r['name']))
        names = {s['id']: s['name'] for s in BS.DATA['sliders']}
        for s in BS.DATA['sliders']:
            for at, kit in s['opts']:
                put(kit, 0, _row('slider', None, 'body', s['id'], s['name'], at=at))
        for kit, layer in BS.DATA['layers'].items():        # (a position the slider has no stop for, and the slider's own number)
            if kit not in out and layer in names:
                put(kit, 5, _row('slider', None, None, layer, names[layer]))
        for layer, name in names.items():
            put(layer, 6, _row('slider', None, None, layer, name))
        _AT.update(out)
        return _AT


def read(kit):
    """Every way this tool knows the code (the module text)."""
    kit = str(kit or '').lower()
    if len(kit) != 8 or not kit.strip('0123456789abcdef') == '':
        return []
    seen, out = set(), []
    for _, row in sorted(_index().get(kit) or (), key=lambda x: x[0]):
        key = row['who'], row['how'], row['id']
        if key not in seen:                                  # (one piece in several sets of tattoos: the smallest set of each character)
            if any(o['who'] == row['who'] and o['kind'] == row['kind'] for o in out):
                continue
            seen.add(key)
            out.append(row)
    if out:
        return out[:4]
    role = next((r for r in (C._role(w, kit) for w in WHO) if r), None)
    if role in BODY:
        said = 'beard' if role == 'brows' and TP.word(kit) in LP.BEARD_WORDS else role           # (his lists have beards and brows as one role)
        try:
            got = npc_code.read(kit)
        except Exception:                                    # noqa: BLE001  (a word more on a card, never a fault)
            got = None
        rows = (got or {}).get('rows') or []
        for n, who in enumerate(WHO):
            mine = [r for r in rows if r['who'] == who]
            if mine:
                out.append(_row('body', n, None, said, '', [r['name'] for r in mine], look=mine[0]['look']))
        if out:
            return out
        n = next(i for i, w in enumerate(WHO) if C._role(w, kit) == role)
        return [_row('body', n, None, said)]
    if role is None and kit in CL.ALL_CACHE and TP.word(kit) not in TP.CLOTHES:
        # 2026-12-23 a face or body piece Save Garage's list has no role for: whose it is, by our characters' own looks (not the worn list
        # alone: that holds their clothes)
        for n, who in enumerate(WHO):
            mine = [(name, cid) for inv, cid, sg, name, _ in C._TABLE if inv == n and any(k == kit for g in CL.GROUPS for k, _ in CL.PRESETS[(who, sg)][g])]
            if mine:
                out.append(_row('body', n, None, TP.word(kit), '', [name for name, _ in mine], look=mine[0][1]))
        if out:
            return out
    import anypiece
    if kit in anypiece._data()['layers']:
        return [_row('layer', None, None, kit)]
    return []
