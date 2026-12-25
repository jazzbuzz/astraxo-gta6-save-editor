# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these lines and every other credit in this file.
"""WEAR IT NOW, everything together (2.2.0, Trial): what a character wears, asked in one go. Astra XO by JazzBuzz, GPL-3.0.

The owner, 2026-12-21: "everything have to stick to the NPC" and "straight away he can click it and he can press unequip, it will go
away". Until now three writers did a part each: clothes over another character's look (npc_dress), clothes on the own look (neon_outfits:
a copy of the outfit in a place of its own) and NPC clothes with their drawing data (npcwear). They could not go together on the own
look, and nothing took one worn piece off. Here the page says what goes on, what comes off and whether the old clothes stay; this
module writes the shop's pieces and the pieces taken off, the same way on the own look and on another character's, and hands the NPC
clothes to npcwear (app.py runs it right after).

WHICH WAY: the game's own step at a wardrobe (npcwear.py, A SAVED OUTFIT WORN NOW, has the proof: the owner's PS5 loaded a save and wrote
  it again after he changed one piece). Both outfit pointers go to 9d26590d; in that record the piece at the same wardrobe place goes
  out and the new one comes in at the end; in the clothing table the worn marks follow, and the new piece's row gets the way it is worn;
  the render cache stays (a shop's piece needs no drawing record, the game draws it itself). NPC clothes put on this way showed on his
  PS5 (2026-12-19).
  The marks, measured on 418 different saves of this PC on 2026-12-22 (read only): of the pieces worn that have a wardrobe row, 3,115
  of 3,172 rows are marked worn, at every place of the wardrobe; 3,083 of those 3,115 hold the same way of wearing as the outfit does.

WHAT IS WORN NOW (base): the record the character wears for good. Both pointers on one record: that one (9d26590d; one of the 11 saved
  outfits; a place this editor's older "Wear it now" used). The active pointer on clothes the game gave for the moment (a towel, swim
  shorts, a mission's clothes: 171 of the 1,114 characters of 557 different saves): the preferred record, the outfit the game goes back
  to, so these clothes come on now, as Character Swap has always done it. A saved outfit is only read, never changed.

WHAT IS WRITTEN, for each character asked for, and nothing else
  PlayerAppearance 9653b39d: the kits of 9d26590d and, when they are not there, both pointers. Every kit that is no clothing (a look's
  face, hair, body, skin and tattoos; kits nobody knows) stays, in its order. A piece that goes on takes off the piece at its wardrobe
  place, and those the game never wears with it (outfit_catalog.fit 'never': a hoodie and a jacket, ...; ONE below).
  Inventory d3f59a5e: a new wardrobe row for a shop piece the character does not own (as npcwear writes one); the worn mark of every
  piece put on and taken off (when another record was worn: of every piece of both), and the way of wearing of each piece put on.
ONE: a one-piece (dress, boiler suit) has a place of its own, and so has Lucia's bodysuit or swimsuit (2d09b655). 870 different outfits of
  these saves: a one-piece never with a top or bottoms (14 outfits), a bodysuit never with a top (19 of Lucia's, 9 would be chance) but
  often with bottoms. So a one-piece takes off top, bottoms and bodysuit, a bodysuit takes off the top, and the other way round
  (outfit_catalog.fit 'one', which the page follows too).
ONLY ('only': all other clothes come off): underwear, bras and base layers (UNDER) stay on, unless one is taken off by name, a piece goes on at
  its place or the game never wears it with one (a top and Lucia's bra). What stays on must cover the legs (LEGS) and, for Lucia, the
  chest (CHEST), else nothing_left (2026-12-23): a draft with shoes alone never undresses anybody.
TWO AT ONE PLACE: tights under underwear (outfiteditor, TIGHTS UNDER UNDERWEAR) share a place; nothing else does (1 of the 870 outfits).

REFUSED (WearError; app.WEARNOW_SAY has the words; nothing is written): bad_request; layout (the save's outfits or clothes are not laid
  out as known); not_worn (the outfit worn can't be told); look_piece (a look's face, hair or body can't be taken off here); nothing_left
  (the outfit would be empty: the game never leaves it so); too_many; items_limit; slot_twice (two pieces for one place); and for a shop's
  piece the rules this editor has everywhere: npc_only (no shop sells it and there is no drawing data: it would not show), wrong_body,
  bad_state / unknown_state (a way of wearing the game never uses for it: a hoodie in the plain way made a whole outfit vanish on the
  owner's PS5), hides_outfit, not_shown, garment_dropped, story_garment, hideout_watch, stall_locked; verify_failed.
CHECKED ON THE RESULT: every other section byte for byte; both sections parsed are the old ones with exactly the planned kits, pointers,
  marks and rows; the drawing list byte for byte; the look's own pieces all there in their order; every piece asked for on, every piece
  taken off gone; the same request again changes nothing."""
import json
import re

import characters                          # first: this editor's looks go into Save Garage's tables (npc_dress does the same)
import money as M
import neon_outfits as NO
import npc_dress as ND
import npcwear as NW
import outfit_catalog as OC
import play_as as PA
import wear_places_data as WP
from sgx import equip, featurelib as fl, garmentdrops, items as SGI, outfiteditor as OE
from sgx164 import charlooks as CL

WHO, WORN = NW.WHO, NW.WORN
HEX = re.compile(r'[0-9a-f]{8}')
MOST = 60                                  # pieces in one request for a character (2026-12-24 ANY PIECE: the page's draft, up to npcwear.KITS_MAX)
SAFE = frozenset('%08x' % k for k in NO.PRESET_SLOTS)
SEEN_AT = {'7b3dc03d': 'f5da1b9e'}         # Jason's black sports gloves (outfiteditor.PS5_SEEN): no list gives them a place
UNDER = frozenset({'75eb6957', '3edc3c10'})   # underwear, bras and base layers: 'only' leaves them on
# 2026-12-23 the places that cover legs and chest (the page's covers(), ui/look-builder.js): 'only' is refused unless they stay covered
LEGS = frozenset({'7b3af719', '1023711e', '69705384', '2d09b655', '75eb6957'})
CHEST = frozenset({'025dd593', 'f3c4b861', '1023711e', '3edc3c10', '2d09b655'})
_SHOP = {}


class WearError(M.SaveError):
    """code: a word of the module text; detail: the piece (8 hex) or ''; who: 'lucia' | 'jason' or None; slot: its wardrobe place."""

    def __init__(self, code, detail='', who=None, slot=None):
        super().__init__(code)
        self.code, self.detail, self.who, self.slot = code, detail or '', who, slot


# ------------------------------------------------------------------------------------------------------------ reading
def _base(t, s, nth):
    """([(kit, state)], how) the character wears for good (module text): how 'worn' (9d26590d), 'saved' (a saved outfit), 'set' (a
    place of this editor's older Wear it now) or 'moment' (the game gave other clothes for now)."""
    act, pref = s['ptr']
    if act is None or pref is None or None in s['pspans']:
        raise WearError('layout', '', WHO[nth])
    key = act if act == pref or act == WORN or act in NW.SAVED or act in SAFE else pref
    kits = s['worn'][1] if key == WORN else NW._record_kits(t, WHO[nth], key)
    if kits is None:
        raise WearError('not_worn', '', WHO[nth])
    if sorted(kits) == sorted(s['worn'][1]):
        kits = s['worn'][1]                 # the order the game itself wrote
    return list(kits), 'worn' if act == pref == WORN else 'moment' if act != key else 'saved' if key in NW.SAVED else 'set' if key in SAFE else 'worn'


def _place(nth, s, kit):
    """The wardrobe place (8 hex) of a kit: its wardrobe row's or npcwear's lists, else the shops' list, else the list of the player's
    other clothes (place_of); None when nobody knows one."""
    v = s['slots'].get(int(kit, 16)) or _shop(nth).get(int(kit, 16))
    return '%08x' % v if v else SEEN_AT.get(kit) or place_of(nth, kit)


_MORE = {}


def place_of(nth, kit):
    """The place of a piece of clothing no shop list has (wear_places_data: other colours, story and mission clothes), else None."""
    if nth not in _MORE:
        _MORE[nth] = {v[i:i + 8]: place for place, v in WP.PLACES[WHO[nth]].items() for i in range(0, len(v), 8)}
    return _MORE[nth].get(kit)


def _wearable(nth, s, kit):
    """Whether a worn kit is a piece one can take off: clothing, or anything with a wardrobe place, or the model of a garment (a mascot's
    tail, a holster: no place); never a look's own piece, nor a kit nobody knows. (Until the tester found it, 2026-12-22, "only these"
    left the robe of the outfit "Bathrobe" on, and the masks and boots of nine more ready outfits of each: nobody had their place.)"""
    if ND.N.is_clothes(WHO[nth], kit):
        return True
    if ND.N.is_piece(WHO[nth], kit):
        return False
    if _place(nth, s, kit):
        return True
    if _drawn_piece(kit):
        return True
    import anypiece
    return anypiece.garment(kit)


_DRAWN = ('piece', 'animal', 'whole')             # (not body hair: the own look holds it, as the hands and feet: headcodes.PLACES)


def _drawn_piece(kit):
    """2026-12-24 ANY PIECE: a kit of the game's drawing records at a place of clothes, gear, damage, animal or demon parts or whole bodies
    (drawings.part_of), never a head part (headcodes.PLACES: look_parts writes and takes those): one can take it off here."""
    import drawings as DR
    import headcodes as HC
    p = DR.place(kit)
    return bool(p) and p not in HC.PLACES and DR.part_of(p) in _DRAWN and DR.has(kit)


def _state(secs, ia, ii, nth):
    try:
        return NW._state(secs[ia], secs[ii], nth)
    except NW.NpcWearError as e:
        raise WearError(e.code, '', WHO[nth])


def _all(n, s, kits):
    """2026-12-24 ANY PIECE: [[kit, state, slot or None, place or None]] of every piece worn that is no head part (headcodes.PLACES), in the
    outfit's order: slot the wardrobe slot (as 'on' has it, else the piece's own: npcwear.piece), place the game's place (drawings.place)."""
    import anywear
    import drawings as DR
    import headcodes as HC
    out = []
    for k, st in kits:
        p = DR.place(k) or HC.place_of(WHO[n], k) or anywear.listed(k, st)     # (2026-12-25: a shop's piece without a record: the place of the list)
        if p in HC.PLACES:
            continue
        sl = _place(n, s, k) or (NW.piece(k) or {}).get('slot') or None
        out.append([k, st, sl, p or None])
    return out


def read(b):
    """[{'inv', 'who', 'problem' (None | 'layout' | 'not_worn'), 'from' (_base's how), 'look' (another character's pieces are in it),
    'on': [[kit, state, place or None]] the clothes that stay on or can come off, 'rest' (how many other kits), 'all' (2026-12-24, _all):
    [[kit, state, slot or None, place or None]] every piece worn that is no head part}]. Read only."""
    ND._fresh(WearError)
    try:
        _, secs, _, _, _, ia, ii = NW._sections(b)
    except NW.NpcWearError:
        return [{'inv': n, 'who': WHO[n], 'problem': 'layout', 'from': None, 'look': False, 'on': [], 'rest': 0, 'all': []} for n in (0, 1)]
    out = []
    for n, who in enumerate(WHO):
        try:
            s = _state(secs, ia, ii, n)
            kits, how = _base(secs[ia], s, n)
        except WearError as e:
            out.append({'inv': n, 'who': who, 'problem': e.code, 'from': None, 'look': False, 'on': [], 'rest': 0, 'all': []})
            continue
        on = [[k, st, _place(n, s, k)] for k, st in kits if _wearable(n, s, k)]
        out.append({'inv': n, 'who': who, 'problem': None, 'from': how, 'look': bool(ND.N.pieces(who, kits)), 'on': on, 'rest': len(kits) - len(on),
                    'all': _all(n, s, kits)})
    return out


_CARDS = {}
_AT = {'a037e99f': ('hats', 'hats'), '54c8d2be': ('hats', 'hats'), '31ef8d0c': ('hats', 'masks'), '671df70d': ('glasses', 'more'),
       '259c49af': ('jewellery', 'more')}


def names(w, d, cards):
    """{kit: {'name', 'slot', 'pic'}} of the pieces worn now (w: one of read()'s) that neither the Outfit studio's answer d (its tiles and
    pieces) nor the NPC cards name: the page names every piece the character wears. A piece no list names has no entry (the page shows
    its item id)."""
    import npc_card                         # the AI Detection card of a piece: every list this editor has a piece's name in
    have = {v['id'] for t in (*d['tiles'], *cards) for v in t['v']} | set(d.get('pieces') or ())
    out = {}
    for k, _, p in w['on'] if w and not w.get('problem') else ():
        if k in have:
            continue
        try:
            x = npc_card.piece_card(k, w['who'])
        except npc_card.CardError:          # underwear and 18+ pieces: no picture; our own word for it, if we have one
            if k in NO.OWN_NAMES:
                out[k] = {'name': NO.OWN_NAMES[k], 'slot': p, 'pic': None}
            continue
        if x['name']:
            out[k] = {'name': x['name'], 'slot': p or x['slot'], 'pic': x['pic']}
    return out


def npc_cards(nth):
    """The clothes only other characters wear that this editor can show here (npcwear.offers: it has their drawing data), as cards of the
    Outfit studio's catalogue, one a style: [{'k', 'name', 'cat', 'sub', 'slot', 'place', 'words', 'by' (who wears it), 'v': [{'id', 'state',
    'tone', 'rgb', 'npcw': True, 'ways'? (more ways of wearing its drawing data has: Dook's sneakers under his jeans), 'slims'? (Jason's long
    pants: npcwear THE LEGS), 'pic'?}]}]. Their kind is told by the model's name (the catalogue's own rules), else by their wardrobe place."""
    if nth not in _CARDS:
        import outfit_builder as OB
        import outfit_studio as ST
        cards = {}
        for p in NW.offers()['characters'][WHO[nth]]:
            m = re.fullmatch(r'(.*?)\s*\(([^()]*)\)', p['name'])
            name, tone = (m.group(1), m.group(2)) if m and len(m.group(2)) < 24 else (p['name'], None)
            c = cards.setdefault((p['slot'], name), {'k': 'npcw:' + p['kit'], 'name': name, 'cat': 'other', 'sub': 'more', 'slot': p['slot'],
                                                     'place': ST._place(int(p['slot'], 16)), 'words': [], 'by': [], 'v': []})
            if (c['cat'], c['sub']) == ('other', 'more'):       # some of a style's colours have no model name
                c['cat'], c['sub'] = OB._by_type(p['kit'], (p['model'] or '').split('_')[0])
            c['by'] += [w for w in p['wearers'] if w not in c['by']]
            rgb = OB._look(p['kit'])['rgb']
            v = {'id': p['kit'], 'state': p['base'], 'tone': tone, 'rgb': rgb, 'npcw': True}
            if len(p['states']) > 1:
                v['ways'] = list(p['states'])
            if p.get('slims'):                                      # 2026-12-22: Jason's long pants (THE LEGS), so the page can say when his legs stay
                v['slims'] = True
            pic = NO.piece_pic(int(p['kit'], 16)) or NO._pic(p['model'] or '')  # our picture of it or of its model (rims/clothes); the page has more
            c['v'].append(dict(v, pic=pic) if pic else v)
        for c in cards.values():
            if (c['cat'], c['sub']) == ('other', 'more'):
                c['cat'], c['sub'] = _AT.get(c['slot'], ('other', 'more'))
            # a card of one colour keeps its whole name
            if len(c['v']) == 1 and c['v'][0]['tone']:
                c['name'], c['v'][0]['tone'] = '%s (%s)' % (c['name'], c['v'][0]['tone']), None
        _CARDS[nth] = sorted(cards.values(), key=lambda c: c['name'].lower())
    return json.loads(json.dumps(_CARDS[nth]))


# ------------------------------------------------------------------------------------------------------------ the request
def _norm(wants):
    """{inv: {'on': [(kit, state)], 'off': [kit], 'only': bool}} of the page's [{'inv': 0 | 1, 'on': [[kit, state], ...], 'off': [kit, ...],
    'only': true: nothing of the clothes worn now stays but the underwear}], one per character."""
    if not isinstance(wants, list) or not 1 <= len(wants) <= 2:
        raise WearError('bad_request')
    out = {}
    for w in wants:
        inv = w.get('inv') if isinstance(w, dict) else None
        if type(inv) is not int or inv not in (0, 1) or inv in out or set(w) - {'inv', 'on', 'off', 'only', 'stack', 'keep', 'cover', 'settle', 'stay', 'loose', 'auto'}:      # (auto: anywear.split's, see 'only' in apply)
            raise WearError('bad_request')
        on, off, only = w.get('on') or [], w.get('off') or [], w.get('only', False)
        if isinstance(on, list) and len(on) > MOST:
            raise WearError('too_many', '', WHO[inv])
        keep, cover = w.get('keep') or [], w.get('cover') or []   # 2026-12-24 ANY PIECE (engine/anywear.py, the seats): kits worn that no
        #                                            piece of 'on' takes off by its wardrobe place, and the slots other writers cover in the same Prepare
        stay = w.get('stay') or []                    # 2026-12-24 (anywear): kits worn already that this very request asks for: 'only' leaves them on
        loose = w.get('loose') or []                  # 2026-12-25 (anywear): kits of 'off' that nobody has a place of (a pasted code, a costume piece): the player
        #                                            asked for each by name, and none of them is a look's own piece or a head part: they come off too
        if not all(isinstance(x, list) for x in (keep, cover, stay, loose)) or not all(isinstance(x, str) and HEX.fullmatch(x) for x in keep + cover + stay + loose):
            raise WearError('bad_request', '', WHO[inv])
        if type(only) is not bool or not isinstance(on, list) or not isinstance(off, list) or len(off) > NW.KITS_MAX \
                or not (on or off or only and 'cover' in w or w.get('settle') is True) or not all(isinstance(x, (list, tuple)) and len(x) == 2 and all(isinstance(y, str) and HEX.fullmatch(y) for y in x) for x in on) \
                or not all(isinstance(x, str) and HEX.fullmatch(x) for x in off):
            raise WearError('bad_request', '', WHO[inv])
        kits = [k for k, _ in on]
        stack = w.get('stack') or []                  # 2026-12-24 ANY PIECE: ids of 'on' that go on beside what is worn at their place (anywear)
        if not isinstance(stack, list) or not all(isinstance(x, str) for x in stack) or not set(stack) <= set(kits):
            raise WearError('bad_request', '', WHO[inv])
        if len(set(kits)) != len(kits) or set(kits) & set(off):
            raise WearError('bad_request', '', WHO[inv])
        out[inv] = {'on': [(k, st) for k, st in on], 'off': list(dict.fromkeys(off)), 'only': only, 'keep': set(keep), 'cover': set(cover), 'stay': set(stay), 'loose': set(loose) & set(off), 'auto': w.get('auto') is True}
    return out


def _shop(nth):
    """{garment (int): its wardrobe place (int)} a wardrobe row can be given for (clothes and piercings, as the game's own rows are):
    this editor's clothing list, then Save Garage's."""
    if nth not in _SHOP:
        code = SGI.WHO_CODE[WHO[nth]]
        out = {g: int(e['s'], 16) for g, e in SGI.ITEMS.items()
               if e.get('k') in ('clothing', 'piercing') and e.get('l') == 4 and code in e['c'] and e.get('s') and g not in SGI.OWNER_ONLY}
        out.update((x['item'], x['slot']) for x in NO.garment_catalog(nth))
        _SHOP[nth] = out
    return _SHOP[nth]


def _seen(who, kit, state):
    """A costume piece no wardrobe holds that a PS5 showed on this character in this way of wearing (outfiteditor.PS5_SEEN, five of
    Jason's): it goes on without a wardrobe row."""
    return (int(kit, 16), int(state, 16)) in OE.PS5_SEEN[who]


_EV0 = {}


def _before_ev(before, who):
    """outfiteditor's evidence of the save `before` (as the Prepare started from it), once per save and character; None when unreadable."""
    key = (hash(before), len(before), who)
    if key not in _EV0:
        try:
            _, secs, _, _, _, ia, ii = NW._sections(before)
            _EV0.clear() if len(_EV0) > 8 else None
            _EV0[key] = OE._Evidence(secs[ia], secs[ii], who)
        except (NW.NpcWearError, fl.FeatureError, KeyError, IndexError, TypeError, ValueError, AttributeError):
            _EV0[key] = None
    return _EV0[key]


def _why_not(nth, ev, cat, owned, kit, state):
    """The reason a shop's piece can't go on (module text, REFUSED), or None."""
    g, who = int(kit, 16), WHO[nth]
    if g in equip.HIDES.get(who, {}):
        return 'hides_outfit'
    if g in NO.not_shown():
        return 'not_shown'
    if g not in cat and g not in owned:
        return None if _seen(who, kit, state) else 'wrong_body' if kit in NW.PIECES or g in _shop(1 - nth) else 'npc_only'
    if g not in owned:
        if g in garmentdrops.DROPPED or g in (NO.catalog().get('dropped') or ()):
            return 'garment_dropped'
        if g in M.STORY_GARMENTS:
            return 'story_garment'
        if g in M.LUXURY_WATCHES:
            return 'hideout_watch'
        if NO.owner_only(g, nth):
            return 'hides_outfit'
    codes = ev.garment(g, int(state, 16), untested=True)        # a way nobody has seen on it yet: only the editor's own best answer
    codes = ['unknown_state' if c == 'untested_state' else c for c in codes if c != 'untested_state' or int(state, 16) != ev.guess(g)]
    return codes[0] if codes else None


# 2.2.0 WITHOUT A SAVE (the paste box, the share codes): what this module says of a piece for a character who has nothing yet
ONLY_OWNED = frozenset(('story_garment', 'hideout_watch', 'garment_dropped', 'hides_outfit'))    # goes on when the wardrobe has it
_ALONE, _EMPTY = {}, {}


def _empty(nth, full=False):
    """What outfiteditor reads of a save in which character nth wears and has nothing (full: has every piece of the shops' lists): the
    game's own outfits, the ways of wearing real saves and PS5s showed, and nothing else. No save is read."""
    if (nth, full) not in _EMPTY:
        P, who = equip.P, WHO[nth]
        rows = sorted(_shop(nth).items()) if full else []
        t = {fl.CODE: {fl.key(OE.SEC): {OE.O.K_PLAYERS: [{'$key': '0x%08x' % OE.ENTRY[w], OE.O.K_OUTFITS: []} for w in WHO]}}}
        w = dict(zip((equip.money.K_ITEM, equip.money.K_SLOT, equip.money.K_FLAG), ([g for g, _ in rows], [s for _, s in rows], [False] * len(rows))))
        inv = {fl.CODE: {fl.key(equip.money.SEC_INV): {P.K_INVENTORIES: [{P.K_INVENTORY_ID: P.INVENTORY_ID[who], P.K_WARDROBE: w}]}}}
        _EMPTY[(nth, full)] = OE._Evidence(json.dumps(t).encode(), json.dumps(inv).encode(), who)
    return _EMPTY[(nth, full)]


def _best_way(ev):
    """{piece (8 hex): the way it is worn} as the wardrobe pages write it, by what this save and the game's own outfits show."""
    import outfit_builder as OB
    shown, model, guess = ev.shown(), ev.model_states(), ev.guesses()
    return lambda h: (shown.get(h) or [None])[0] or model.get(h) or guess.get(h) or (OB.tryonpieces.BY_ID.get(h) or {}).get('state') or '%08x' % OE.BASE


def ask(b, nth, kits, exact=False):
    """What "Wear it now" says of single pieces in this save, before anybody picks one (the paste box, the share codes): {kit: (state, why)}
    of [(kit, state or None)]: the asked way of wearing where it takes it, else the wardrobe pages' own for this save; why it can't go on
    (REFUSED) or None. {} for a save this module can't read (it says so itself when a piece is put on). Read only. exact (2026-12-24, anywear):
    only the asked way of wearing (its why when it is refused there)."""
    try:
        ND._fresh(WearError)
        _, secs, _, _, _, ia, ii = NW._sections(b)
        s = _state(secs, ia, ii, nth)
        ev = OE._Evidence(secs[ia], secs[ii], WHO[nth])
        now = dict(_base(secs[ia], s, nth)[0])
    except (NW.NpcWearError, WearError, fl.FeatureError, KeyError, IndexError, TypeError, ValueError, AttributeError):
        return {}
    cat, rows, best, out = _shop(nth), {x['item'] for x in s['closet']['rows'] if x['where'] == 'wardrobe'}, _best_way(ev), {}
    for k, st in kits:
        p = NW.PIECES.get(k)
        if p and p['body'] == WHO[nth]:                     # an NPC piece: its drawing record's ways
            out[k] = (st if st in p['states'] else '%08x' % OE.BASE if '%08x' % OE.BASE in p['states'] else p['states'][0], None)
            continue
        for x in dict.fromkeys(y for y in ((st,) if exact and st else (st, now.get(k), best(k))) if y):
            why = None if now.get(k) == x else _why_not(nth, ev, cat, rows, k, x)
            out[k] = (x, why)
            if why is None:
                break
    return out


def alone(nth):
    """{piece (8 hex): (state, why, owned)} of every piece the wardrobe pages show for character nth, in a save where it has nothing: the way
    it is worn, as those pages write it; why it can't go on (REFUSED) or None; owned: it goes on once the wardrobe has it (a mission's or a
    hideout's piece, body armour). Built once."""
    if nth not in _ALONE:
        import outfit_builder as OB
        ev, full, cat, out = _empty(nth), _empty(nth, True), _shop(nth), {}
        best = _best_way(ev)
        for h in OB.static(nth)['look']:
            st = best(h)
            why = _why_not(nth, ev, cat, (), h, st)
            out[h] = (st, why, why in ONLY_OWNED and _why_not(nth, full, cat, full.owned, h, st) is None)
        _ALONE[nth] = out
    return _ALONE[nth]


def way_of(nth, kit, state=None):
    """The way a piece is worn (8 hex): the asked one where this module takes it in any save, else the pages' own; None for a piece they
    do not show."""
    x = alone(nth).get(kit)
    if x and state and HEX.fullmatch(state) and state != x[0]:
        full = x[2]
        if _why_not(nth, _empty(nth, full), _shop(nth), _empty(nth, True).owned if full else (), kit, state) is None:
            return state
    return x[0] if x else None


def _share(a, z):
    """Whether two pieces may share one wardrobe place (TWO AT ONE PLACE): one of the tights with one piece of underwear."""
    both = {int(a, 16), int(z, 16)}
    return len(OE.TIGHTS & both) == 1 and len(OE.UNDIES & both) == 1


def _never(nth):
    """The pairs of places the game never wears together: {(place, place)}, both ways."""
    pairs = [(x['a'], x['b']) for part in ('never', 'one') for x in OC.fit(nth)[part]]
    return {p for a, z in pairs for p in ((a, z), (z, a))}


def clash(b, nth, kits, whole=False, same=True):
    """The pieces worn now that have to come off before kits ([kit]) go on by one of the older ways (NPC clothes: npcwear; "Wear now" over
    a look: npc_dress), which take off only what they know: at a place the game never wears together with one of theirs; same: also a piece
    only other characters wear at the very same place; whole (kits are a whole outfit): every such piece. Kits of 9d26590d, in its order;
    [] for a save this module can't read (that way then says so itself). Our tester, 2026-12-22: two tops at one place, a shirt on a hoodie."""
    try:
        ND._fresh(WearError)
        _, secs, _, _, _, ia, ii = NW._sections(b)
        s = _state(secs, ia, ii, nth)
        base, _ = _base(secs[ia], s, nth)
    except (NW.NpcWearError, WearError):
        return []
    never, who, out = _never(nth), WHO[nth], []
    at = {p for k in kits for p in [NW.PIECES[k]['slot'] if k in NW.PIECES and NW.PIECES[k]['body'] == who else _place(nth, s, k)] if p}
    for k, _ in base:
        p, theirs = _place(nth, s, k), k in NW.PIECES and NW.PIECES[k]['body'] == who
        if k not in kits and p and _wearable(nth, s, k) and (whole and theirs or same and theirs and p in at or any((p, x) in never for x in at)):
            out.append(k)
    return out


# ------------------------------------------------------------------------------------------------------------ the plan
def _plan(ents, secs, ia, ii, nth, w, again, before=None):
    """The plan for one character: {'kits' (9d26590d as it will be), 'edits', 'toks', 'add', 'npc', 'log'}. again: apply's."""
    t, inv_txt, who = secs[ia], secs[ii], WHO[nth]
    s = _state(secs, ia, ii, nth)
    base, how = _base(t, s, nth)
    cat = _shop(nth)
    rows = {}
    for x in s['closet']['rows']:
        if x['where'] == 'wardrobe' and (x['item'] not in rows or x['worn'] and not rows[x['item']]['worn']):
            rows[x['item']] = x             # a piece with two rows: the one marked worn, else the first
    npc = [(k, st) for k, st in w['on'] if k in NW.PIECES and NW.PIECES[k]['body'] == who]
    ours = {k for k, _ in npc}
    now = dict(base)
    try:
        ev = OE._Evidence(t, inv_txt, who)
    except (fl.FeatureError, KeyError, IndexError, TypeError, ValueError, AttributeError):
        raise WearError('layout', '', who)
    place = {}
    for k, st in w['on']:
        g = int(k, 16)
        if k in ours:
            place[k] = NW.PIECES[k]['slot']
            continue
        # worn so already, or (again) worn so in the save this Prepare started from: no question whether it can be worn
        why = None if now.get(k) == st or again and g in rows else _why_not(nth, ev, cat, rows, k, st)
        if why in ('unknown_state', 'bad_state') and before is not None:
            # 2026-12-23 (EVERY vehicles/save02 Jason: Crew Neck T-Shirt f1f4a7c6 in way cf0f312f refused unknown_state only when a Fitting-
            # room outfit went into a saved outfit in the same Prepare: the outfit that showed this way was the one the editor replaced): the
            # ways of wearing are those of the save as the user opened it too
            ev0 = _before_ev(before, who)
            if ev0 is not None and _why_not(nth, ev0, cat, rows, k, st) is None:
                why = None
        place[k] = _place(nth, s, k)
        if why or not (place[k] or k in now):
            raise WearError(why or 'npc_only', k, who, place[k])
    for k in w['off']:
        if k in now and not _wearable(nth, s, k) and k not in w.get('loose', ()):
            raise WearError('look_piece', k, who)
    at = {}                                 # {place: the pieces that go on there}
    for k, _ in w['on']:
        if place[k] is None:                # worn already, and nobody knows its place: it takes nothing off
            continue
        for z in at.get(place[k], ()):
            if not _share(k, z) and not (k in w.get('keep', ()) and z in w.get('keep', ())):
                raise WearError('slot_twice', k, who, place[k])
        at.setdefault(place[k], []).append(k)
    try:
        M.stall_refuse(ents, secs, nth, [int(k, 16) for k, _ in w['on'] if k not in ours and k not in now])
    except M.SaveError as e:
        raise WearError(str(e) or 'stall_locked', '', who)

    never, on, gone = _never(nth), dict(w['on']), set(w['off'])
    for n, (k, _) in enumerate(w['on']):    # a dress and trousers picked together: only one of them would show
        if place[k] and any(place[x] and (place[k], place[x]) in never and not (k in w.get('keep', ()) and x in w.get('keep', ())) for x, _ in w['on'][:n]):      # (keep: the pieces of one outfit of the game)
            raise WearError('never_together', k, who, place[k])

    def goes(k):                            # a piece worn now that comes off
        if k in on or not _wearable(nth, s, k) and k not in w.get('loose', ()):
            return False
        if k in w.get('stay', ()):          # (asked for, and on already)
            return k in gone
        p = _place(nth, s, k)
        if k in w.get('keep', ()):          # (the seats keep it: a hat beside a bandana, a watch beside a bangle)
            return k in gone or w['only'] and p not in UNDER
        return k in gone or w['only'] and p not in UNDER or bool(p) and (any(not _share(k, z) for z in at.get(p, ())) or any((p, x) in never for x in at))
    kits = [(k, on[k] if k in on and k not in ours else st) for k, st in base if not goes(k)]
    have = {k for k, _ in kits}
    kits += [(k, st) for k, st in w['on'] if k not in ours and k not in have]
    if not kits and not npc and not w.get('cover'):
        raise WearError('nothing_left', '', who)
    if w['only']:                           # 2026-12-23 shoes alone with 'only' left 10 of 16 characters bare: legs (and Lucia's chest) must stay covered
        AW = __import__('anywear')
        at_ = lambda k: '1023711e' if AW.one_piece(k) else _place(nth, s, k) or AW.slot(k)      # (2026-12-25 a dress of the shops covers the chest too)
        extra = {NW.PIECES[k]['slot'] for k in ours} | set(w.get('cover', ()))
        for need in (LEGS, CHEST) if nth == 0 else (LEGS,):
            if ({at_(k) for k, _ in kits} | extra) & need:
                continue
            had = [k for k, _ in base if at_(k) in need]
            if not had:                     # (nobody gets barer than they were; who was bare there already stays so)
                if all(at_(k) for k, _ in base):
                    continue
                raise WearError('nothing_left', '', who)
            if not w.get('auto') or all(k in gone for k in had):
                raise WearError('nothing_left', '', who)
            # 2026-12-25 (the owner: "it have to come to the outfit itself"; the page's own requests, anywear.split): an outfit that has nothing for the legs or the
            # chest goes on over what is worn there, no message
            keep_ = {k for k, _ in kits} | {k for k in had if k not in gone}
            on_ = [x for x in kits if x[0] not in {k for k, _ in base}]
            kits = [(k, dict(kits).get(k, st)) for k, st in base if k in keep_] + on_
            have = {k for k, _ in kits}
    if len(kits) + len(ours - have) > NW.KITS_MAX:
        raise WearError('too_many', '', who)

    edits, toks, add = [], {}, []
    if kits != s['worn'][1]:
        edits.append((*s['worn'][0], CL._text(kits)))
    for v, (a, z) in zip(s['ptr'], s['pspans']):
        if v != WORN:
            edits.append((a, z, NW.POINTER % WORN.encode()))
    new, off = dict(kits), [k for k, _ in base if k not in {x for x, _ in kits}]
    # the marks: every piece of the outfit worn before (its record, 9d26590d, what the active pointer names) and of the new one
    before = set(now) | {k for k, _ in s['worn'][1]} | {k for k, _ in (NW._record_kits(t, who, s['ptr'][0]) or [])}
    touched = set(at) | {p for k in (*off, *w['off']) for p in [_place(nth, s, k)] if p}
    for x in s['closet']['rows']:
        if x['where'] != 'wardrobe':
            continue
        k = '%08x' % x['item']
        if k in new and rows[x['item']] is x:
            if not x['worn']:
                toks[(NO.K_FLAG, x['row'])] = (b'false', b'true')
            if (k in on or not x['worn']) and x['state'] != int(new[k], 16):
                toks[(NO.K_WEAR, x['row'])] = (None, NW._tok(int(new[k], 16)))
        elif x['worn'] and not (k in ours and k in now) and (k in new or k in before or k in gone or '%08x' % x['slot'] in touched):
            toks[(NO.K_FLAG, x['row'])] = (b'true', b'false')
    for k, st in w['on']:
        if k not in ours and k not in now and int(k, 16) not in rows and int(k, 16) in cat:
            add.append((int(k, 16), int(place[k], 16), int(st, 16)))
    log = {'what': 'wearnow', 'inv': nth, 'who': who, 'trial': True, 'from': how, 'on': [k for k, st in w['on'] if k not in ours and now.get(k) != st],
           'off': [k for k in off if k not in on], 'added': ['%08x' % it for it, _, _ in add]}
    return {'inv': nth, 'base': base, 'kits': kits, 'edits': edits, 'toks': toks, 'add': add, 'log': log,
            'npc': [{'inv': nth, 'kit': k, 'state': st} for k, st in npc]}


# ------------------------------------------------------------------------------------------------------------ the write
def apply(b, wants, items_max=None, again=False, before=None):
    """-> (new bytes, [one log entry per character changed], [the NPC clothes for npcwear.apply: {'inv', 'kit', 'state'}]). Nothing to
    change here: the same bytes and []. WearError otherwise, nothing written. again (stay_on.kept): the pieces were worn like this in the
    save the Prepare started from; one the character owns goes on as it was, without the rules for a new pick. before (2026-12-23): the
    save as the Prepare started from it: a way of wearing it showed is a way here too (_plan), never fewer than the user saw."""
    out, done, npc = _apply(b, wants, items_max, again, before)
    if done:
        same, more, _ = _apply(out, wants, items_max, again, before)
        if same != out or more:
            raise WearError('verify_failed', 'again')
    return out, done, npc


def _apply(b, wants, items_max, again, before=None):
    ND._fresh(WearError)
    want = _norm(wants)
    try:
        ents, secs, gaps, head, tail, ia, ii = NW._sections(b)
        used = M._used_guids(M._invs(secs[ii]))
    except (NW.NpcWearError, KeyError, TypeError, ValueError, AttributeError):
        raise WearError('layout')
    plans = [_plan(ents, secs, ia, ii, n, want[n], again, before) for n in sorted(want)]
    npc = [x for p in plans for x in p['npc']]
    todo = [p for p in plans if p['edits'] or p['toks'] or p['add']]
    if not todo:
        return b, [], npc
    t2, inv2 = M._splice(secs[ia], [e for p in todo for e in p['edits']]), secs[ii]
    for p in todo:
        n = p['inv']
        try:
            p['toks'] = NW._old_tokens(inv2, n, p['toks'])
            if p['add'] and items_max is not None and NO._closet(M._invs(inv2)[n], n)['items'] + len(p['add']) > items_max:
                raise WearError('items_limit', '', WHO[n])
            p['first'] = NO._closet(M._invs(inv2)[n], n)['n']
            inv2 = NW._set_tokens(inv2, n, p['toks'])
            inv2, p['rows'], p['parent'] = NW._add_rows(inv2, n, p['add'], used)
        except WearError:
            raise
        except (M.SaveError, KeyError, IndexError, TypeError, ValueError):
            raise WearError('layout', '', WHO[n])
    secs2 = list(secs)
    secs2[ia], secs2[ii] = t2, inv2
    out = M._rebuild(head, [list(e) for e in ents], secs2, gaps, tail)
    _verify(b, out, todo, want, ia, ii)
    return out, [p['log'] for p in todo], npc


def _verify(b, out, plans, want, ia, ii):
    """The module text, CHECKED ON THE RESULT."""
    e1, s1, *_ = M._load(b)
    try:
        e2, s2, *_ = M._load(out)
    except M.SaveError:
        raise WearError('verify_failed', 'load')
    if [e[0] for e in e1] != [e[0] for e in e2] or any(x != y for k, (x, y) in enumerate(zip(s1, s2)) if k not in (ia, ii)):
        raise WearError('verify_failed', 'sections')
    try:
        exp_a, got_a, exp_i, got_i = json.loads(s1[ia]), json.loads(s2[ia]), json.loads(s1[ii]), json.loads(s2[ii])
        for p in plans:
            n, who = p['inv'], WHO[p['inv']]
            ent = next(e for e in exp_a[PA.CODE]['$0x%08x' % NW.SEC_LOOKS][PA.K_ENTS] if PA._hash(e['$key']) == PA.PEDS[n])
            rec = next(r for r in ent[PA.K_RECS] if PA._hash(r['$key']) == int(WORN, 16))
            rec[PA.K_KITS] = json.loads(CL._text(p['kits']))
            ent[PA.K_ACTIVE], ent[PA.K_PREF] = {'$data': '0x' + WORN}, {'$data': '0x' + WORN}
            inv = NW._inv_list(exp_i)[n]
            for (col, r), (_, new) in p['toks'].items():
                NW._col(inv, col)[r] = json.loads(new)
            if p['parent'] is not None:
                NW._col(inv, M.K_PARENTS).append(p['parent'])
            if p['rows']:
                pidx = NW._col(inv, M.K_PARENTS).index(NO._closet(M._invs(s1[ii])[n], n)['root'])
                for k, ((g, it, sl), (_, _, st)) in enumerate(zip(p['rows'], p['add'])):
                    for col, v in zip(NO.WARD_COLS, (g, pidx, it, sl, 1, True, st)):
                        NW._col(inv, col).append(v)
                    NW._col(inv, M.K_ITEMS).append(((p['first'] + k) << 4) | NO.LIST_CLOTHING)
            old, s = NW._state(s1[ia], s1[ii], n), NW._state(s2[ia], s2[ii], n)
            on = {k: st for k, st in want[n]['on'] if k not in NW.PIECES or NW.PIECES[k]['body'] != who}
            have, mine = dict(s['worn'][1]), {}
            for x in s['closet']['rows']:
                if x['where'] == 'wardrobe' and x['worn']:
                    mine.setdefault('%08x' % x['item'], []).append(x)
            if s['ptr'] != (WORN, WORN) or s['worn'][1] != p['kits'] or len(have) != len(p['kits']) or s['cache'][1] != old['cache'][1] \
                    or ND.N.pieces(who, [x for x in p['base'] if x[0] not in want[n].get('loose', ())]) != ND.N.pieces(who, p['kits']) or set(want[n]['off']) & (set(have) | set(mine)) \
                    or any(have.get(k) != st or int(k, 16) in s['closet']['owned'] and (len(mine.get(k, ())) != 1 or mine[k][0]['state'] != int(st, 16))
                           for k, st in on.items()):
                raise WearError('verify_failed', 'worn', who)
    except (KeyError, IndexError, TypeError, ValueError, StopIteration, fl.FeatureError, NW.NpcWearError):
        raise WearError('verify_failed', 'read')
    if got_a != exp_a or got_i != exp_i:
        raise WearError('verify_failed', 'parsed')
