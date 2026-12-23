# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
# Astra XO by JazzBuzz, GPL-3.0
"""FIX IT FOR ME (2.2.0, Trial): every refusal of Prepare says, as data, how the picks can be changed so the next Prepare passes.

The owner, 2026-12-22: "no errors where people get stuck ... if anything, it can fix it". app._fail_more sends a refusal's 'fix' with its
code and names; the page's "Fix it for me" button (ui/fixit.js) changes the picks that way and asks again. fix_for never raises and never
guesses: any doubt is None, and then the page shows the old words only. who is 'lucia' | 'jason', a piece or a place 8 hex digits.

THE FIXES (fix_for)
  drop    {'do', 'part', 'who', 'slot'?, 'piece'}: leave out only that piece (the rest of the picks stays). Parts of other characters
          (parts_barber): piece is the part's id (look_parts 'l-hair-...'), the Hair editor's pick stays (2026-12-23).
  state   {'do', 'part', 'who', 'slot'?, 'piece', 'state'}: the same piece in a way of wearing this save takes: npcwear.PIECES' own ways for
          NPC clothes; for a shop's piece the way wear_now.ask finds for this save (the Outfit editor: the way a save or a PS5 showed it,
          else its model's, as _oe_pieces writes it). None of those: drop.
  other   {'do', 'part', 'who' (the right character), 'piece', 'state'}: a piece made for the other character goes on that one.
  npc     {'do', 'who', 'piece', 'state'}: a piece only other characters wear goes on as NPC clothes ('npcWear'), with its drawing data.
  wearnow {'do', 'who', 'on': [[kit, state]]}: clothes over a look on a character who has no look to dress (no_look): the same pieces
          through Wear it now ('wearNow'), which dresses the own look too.
  free    {'do', 'who', 'piece', 'free': [{'kit', 'name'}]}: no place left for the drawing data of NPC clothes: places that can be freed now
          (npcwear.read 'places', free True), those not worn now first; the page adds {'inv', 'free': kit} to 'npcWear'. None: drop.
  fewer   {'do', 'part', 'who', 'now', 'most', 'add'}: too many things for the save (now: what the character holds, most: the limit, add:
          what the picks add; None where it is not known). file_too_big: the part of the picks that adds the most ('big': True).
  unpin   {'do', 'who', 'slot'}: the saved outfit worn now can't change; with 'autoFix': {'unpin': [who]} it is no longer the one worn
          (Fix B below), and the list or the Outfit editor can change it.
  two     {'do', 'who', 'first': 'look' | 'outfits', 'own'?: True}: a look and saved outfits for one character, in two steps of one
          Prepare ('autoFix': {'two': {who: first}}, Fix C); own: the page adds the own look back first (a look is on in the save).
  own     {'do', 'who'}: the hair or parts can't change over another character's look: the own look back in the same Prepare (it goes on
          before the Hair editor and the parts, _patch_one).
  place   {'do', 'who', 'from', 'replace': [{'slot', 'name', 'kits', 'worn'}]} (the Outfit editor: a saved outfit the new one may take
          the place of, never the one worn) or {'do', 'who', 'drop': [{'slot', 'preset', 'name'}]} (saved outfits of the list: those
          neon_outfits._droppable lets go).
  value   {'do', 'row', 'to'}: a number out of range, and the most it takes.
  hairfirst {'do', 'who', 'style', 'name', 'own'}: a hair colour alone on a look whose own hair takes none: pick that hairstyle with
          it (first), or the own look back ('own': True, second) (2026-12-23).
  keep    {'do', 'who', 'pieces': [{'part', 'piece', 'name'}, {...}]}: two picks of one Prepare that can't be worn together (Wear it now
          and NPC clothes, why 'clash'): the player keeps one, the page drops the other (2026-12-23).
  off     {'do', 'part' ('parts' | 'cosmetics'), 'who', 'piece'}: a WORN piece taken off in the same Prepare (2026-12-23 parts_nails: long nails and
          the shop's polish, the older of the two; the newest pick wins).
  download {'do'}: the save on this PC is not the one the picks were made on, or the game holds it in a way only a new download reads.

FIX B, UNPIN (unpin): both outfit pointers of the character on a saved outfit whose kits the worn record 9d26590d holds too: both go to
  9d26590d, the game's own step at a wardrobe that npcwear already writes (A SAVED OUTFIT WORN NOW, npcwear._takeover), nothing else.
  Read back: both pointers 9d26590d, the worn kits as before, every other byte of the save as before (only the two values changed).
  The kits differ: autofix_refused, why 'unpin_differs' (nothing written).
FIX C, TWO STEPS (two): the look changes of the character and its saved outfits ('preset', 'outfitwear' rows) in two passes of the list,
  in the order asked; each pass is money.patch as it always is. Why one pass refuses (money.py OUTFIT_KINDS, playas_with_outfits): a
  guard of the older Play as writer, which also wrote the worn outfit's places. The look of Character Swap (characters.apply) writes
  only the look records, the worn record 9d26590d, its pointers and the drawing list; a saved outfit is only read (_wear copies the
  one worn into 9d26590d first). So outfits then look is what two uploads in a row write. Look then outfits: the list itself allows
  saved outfits on a character with a look on only without wearing them (npc_dress.guard holds the look), so that order is offered
  only then. A 'playas' row (the older writer) is never split: no fix."""
import collections
import re

WHO = ('lucia', 'jason')
HEX = re.compile(r'[0-9a-f]{8}')
PART_ID = re.compile(r'[lj]-[a-z]+-[0-9a-z]{1,40}')     # a part of another character (look_parts.offer 'id')
WORN = '9d26590d'

# the part (app.FAIL_KIND) -> the body key of /api/patch the page changes
PART_KEY = {'npcwear': 'npcWear', 'dress': 'npcDress', 'wearnow': 'wearNow', 'outfit': 'outfitEditor', 'hair': 'barber', 'parts': 'parts',
            'tattoos': 'tattoos', 'look': 'changes'}
DOWNLOAD = frozenset(('stale', 'stale_item', 'layout', 'layout_changed', 'looks_layout', 'equip_layout', 'outfits_layout', 'items_layout',
                      'barber_layout', 'tattoo_layout', 'consumables_layout', 'levels_layout', 'not_worn', 'saved_differs', 'not_free',
                      'download_old', 'inventory_damaged', 'restore_mismatch'))   # restore_mismatch: 2026-12-23 round 4, the kept hairstyle is not the save's
DROP = frozenset(('story_garment', 'hideout_watch', 'not_shown', 'hides_outfit', 'not_compatible', 'garment_dropped', 'unowned_garment',
                  'unverified_garment', 'look_garment', 'stall_locked', 'cache_conflict', 'row_conflict', 'unknown_kit', 'slot_twice',
                  'slot_clash', 'never_together', 'look_piece', 'unwritten_garment', 'parts_barber',
                  'already', 'not_offered'))      # 2026-12-23 round 4 (REVIEW2): a piece worn already or no longer offered: only it leaves the picks
STATE = frozenset(('bad_state', 'unknown_state', 'untested_state'))
FEWER = frozenset(('items_limit', 'item_limit', 'too_many', 'too_many_kits', 'wheel_full', 'phone_full', 'garage_full'))
OWN = frozenset(('barber_no_hair', 'barber_look_hair', 'barber_look_face', 'whole_look'))


def fix_for(e, raw, body, kind=None, items_max=None):
    """The fix of refusal e (a Fail with code, why, who, piece, slot, row), or None. raw: the save as Prepare started from it (bytes, or
    None), body: the picks as /api/patch got them (its keys). Never raises."""
    try:
        fix = _fix(e, raw if isinstance(raw, (bytes, bytearray)) else None, body if isinstance(body, dict) else {}, kind, items_max)
    except Exception:  # noqa: BLE001 - a fix is a help only: any doubt, none
        return None
    return fix if isinstance(fix, dict) else None


def _hex(v):
    v = str(v or '').lower().removeprefix('0x')
    return v if HEX.fullmatch(v) else None


def _fix(e, raw, body, kind, items_max):
    code = str(getattr(e, 'code', '') or '')
    why = str(getattr(e, 'why', None) or '')
    who = getattr(e, 'who', None) if getattr(e, 'who', None) in WHO else None
    piece, slot, row = _hex(getattr(e, 'piece', None)), _hex(getattr(e, 'slot', None)), getattr(e, 'row', None)
    kind = kind or getattr(e, 'kind', None)
    if code.startswith('save_'):
        why = why or code[5:]
    if code == 'save_playas_take' and why == 'two_hairs' and who and piece is None and getattr(e, 'piece', None):
        return _two_hairs(who, str(e.piece), getattr(e, 'hair', None) or [])
    if code == 'save_outfit_blocked' and isinstance(getattr(e, 'blocked', None), dict):
        return None                                  # an outfit of the game's list that can't go in: the page says why, no fix
    if code in ('save_playas_with_outfits', 'save_playas_look_on') or why in ('playas_with_outfits', 'playas_look_on'):
        return _two(code, why, who, row, raw, body)
    if why == 'outfit_worn' or code == 'save_outfit_worn' or why == 'slot_worn':
        return _unpin(who, row, slot, raw)
    if why in ('list_full', 'hidden_place') or code == 'save_no_outfit_slot':
        return _place(code, who, slot, row, raw)
    if code == 'save_out_of_range':
        return _value(row, body)
    if code == 'file_too_big':                                          # 2026-12-23 (REVIEW-9): the part that adds the most, its newest out
        return _biggest(body)
    if code == 'save_download_old' or why in DOWNLOAD or code in ('save_stale_item', 'save_layout_changed', 'save_layout') \
            or code.endswith('_layout'):
        return {'do': 'download'}
    if code.startswith('save_') and code.endswith('_verify_failed') and not code.startswith('save_playas_'):     # 2026-12-23 (REVIEW-3): a writer's own check said no: the newest copy
        return {'do': 'download'}
    if kind == 'parts' and why == 'parts_nails':                        # 2026-12-23 (COSFIG): long nails and the shop's polish: the older one off
        o = getattr(e, 'older', None) or {}
        part, pc = o.get('part'), o.get('piece')
        ok = who and (part == 'parts' and isinstance(pc, str) and PART_ID.fullmatch(pc) or part == 'cosmetics' and _hex(pc))
        if not ok:
            return None
        return {'do': 'off', 'part': part, 'who': who, 'piece': pc} if o.get('worn') else {'do': 'drop', 'part': part, 'who': who, 'piece': pc}
    if kind == 'parts' and why == 'parts_barber':                       # 2026-12-23 (REVIEW-2): the part out, the Hair editor's pick stays
        pid = getattr(e, 'pid', None)
        return {'do': 'drop', 'part': 'parts', 'who': who, 'piece': pid} if who and isinstance(pid, str) and PART_ID.fullmatch(pid) else None
    if why == 'before_changed':                              # 2026-12-23 YOUR HAIR BEFORE: the look changed since: the own look back first
        return _own(who, raw, body)
    if why == 'barber_look_hair' or code == 'barber_look_hair':     # 2026-12-23: a hairstyle with the colour first, the own look back second
        return _hairfirst(who or _one_who(body.get('barber')), raw, body)
    if why in OWN or code in OWN or kind == 'parts' and why == 'no_look' or kind == 'hair' and why.startswith('barber_look'):
        return _own(who, raw, body)
    if why in FEWER:
        return _fewer(kind, why, who, raw, body, items_max)
    if kind == 'dress' and why in ('no_look', 'no_npc_look'):
        return _wearnow(who, body)
    if code == 'cosmetics_worn_unknown' and who and piece:   # 2026-12-23: a make-up worn that the editor can't take off: the pick out, the worn one named
        return _cos_old(who, piece, _hex(getattr(e, 'old', None)))
    if why == 'barber_no_kind' and kind == 'hair':           # 2026-12-23: brows or lashes the look in place brings itself: leave the pick out
        return _drop('hair', who, None, piece)
    if why == 'clash' and kind == 'wearnow':
        return _keep(who, piece, _hex(getattr(e, 'other', None)))
    if why == 'no_cache_room':
        return _free(who, piece, raw, body)
    if why == 'wrong_body' or kind == 'dress' and why == 'not_compatible' and piece:
        return _other(kind, who, piece, raw, body) or _drop(kind, who, slot, piece)
    if why == 'npc_only':
        return _npc(kind, who, piece, body) or _drop(kind, who, slot, piece)
    if why in STATE:
        return _state(kind, who, slot, piece, raw, body) or _drop(kind, who, slot, piece)
    if why in DROP:
        if why == 'unknown_kit' and not piece and kind == 'npcwear' and who:     # (app names no piece nobody offers: the first such)
            import npcwear as NW
            piece = next((_hex(w.get('kit')) for w in body.get('npcWear') or [] if isinstance(w, dict) and w.get('inv') == _inv(who)
                          and w.get('kit') and _hex(w.get('kit')) not in NW.PIECES), None)
        if why in ('slot_clash',) and not piece and kind == 'outfit':
            piece = _clash_piece(raw, who, slot, body)
        return _drop(kind, who, slot, piece)
    return None


# ------------------------------------------------------------------------------------------------- the picks as sent
def _inv(who):
    return WHO.index(who)


def _asked(body, kind, who, piece, slot=None):
    """The way of wearing the picks ask for `piece` of character who in that part, or None."""
    n = _inv(who)
    if kind == 'npcwear':
        for w in body.get('npcWear') or []:
            if isinstance(w, dict) and w.get('inv') == n and _hex(w.get('kit')) == piece:
                return _hex(w.get('state')) or '44e21c90'
    if kind in ('dress', 'wearnow'):
        for w in body.get('npcDress' if kind == 'dress' else 'wearNow') or []:
            if isinstance(w, dict) and w.get('inv') == n:
                for k in ('add', 'kits', 'on'):
                    for x in w.get(k) or []:
                        if isinstance(x, (list, tuple)) and len(x) == 2 and _hex(x[0]) == piece:
                            return _hex(x[1])
    if kind == 'outfit':
        c = (body.get('outfitEditor') or {}).get(who) or {}
        for sk, x in (c.get('slots') or {}).items() if isinstance(c, dict) else ():
            if slot and _hex(sk) != slot or not isinstance(x, dict):
                continue
            for k in x.get('kits') or []:
                if isinstance(k, (list, tuple)) and len(k) == 2 and _hex(k[0]) == piece:
                    return _hex(k[1])
    return None


def _cos_old(who, piece, old):
    import cosmetics as K
    fix = {'do': 'drop', 'part': 'cosmetics', 'who': who, 'piece': piece}
    if old:
        fix['old'] = {'piece': old, 'name': (K._by().get(who, {}).get(old) or {}).get('name') or old.upper()}
    return fix


def _two_hairs(who, look, hair):
    """2026-12-23: Take from this NPC: hair, and a hairstyle or colour of the Hair editor, for one character: keep the NPC's hair (the Hair
    editor's picks leave), or keep my hairstyle (that NPC's hair leaves: the page's 'fix:unlook')."""
    import characters as C
    hair = [h for h in hair if _hex(h)]
    if not hair:
        return None
    name = next((x.get('name') for x in C.looks() + C.heads() if x['inv'] == _inv(who) and x['id'] == look), None) or look
    return {'do': 'keep', 'who': who, 'pieces': [
        {'part': 'look', 'code': 'fix:unlook', 'piece': look, 'name': name, 'word': 'fxKeepNpcHair'},
        {'part': 'hair', 'piece': _hex(hair[0]), 'also': [_hex(h) for h in hair[1:]], 'name': name, 'word': 'fxKeepMyHair'}]}


def _keep(who, piece, other):
    """2026-12-23: a piece of Wear it now and an NPC piece of the same Prepare can't be worn together: the player keeps one of the two
    (the page drops the other one of the picks). Only the piece known: drop it."""
    if not who or not piece:
        return None
    if not other:
        return _drop('wearnow', who, None, piece)
    import neon_outfits as NO
    import npcwear as NW
    name = lambda k: (NW.PIECES.get(k) or {}).get('name') or NO.piece_name(int(k, 16)) or k.upper()     # noqa: E731
    return {'do': 'keep', 'who': who, 'pieces': [{'part': 'wearnow', 'piece': piece, 'name': name(piece)},
                                                 {'part': 'npcwear', 'piece': other, 'name': name(other)}]}


def _drop(kind, who, slot, piece):
    if not who or not piece or kind not in PART_KEY:
        return None
    return dict({'do': 'drop', 'part': kind, 'who': who, 'piece': piece}, **({'slot': slot} if slot else {}))


# ------------------------------------------------------------------------------------------------- ways of wearing
def _npc_state(p, asked):
    return asked if asked in p['states'] else '44e21c90' if '44e21c90' in p['states'] else p['states'][0]


def _state(kind, who, slot, piece, raw, body):
    if not who or not piece or kind not in ('npcwear', 'dress', 'wearnow', 'outfit'):
        return None
    import npcwear as NW
    asked = _asked(body, kind, who, piece, slot)
    p = NW.PIECES.get(piece)
    if kind == 'npcwear' or p and p['body'] == who and kind != 'outfit':
        if not p or p['body'] != who:
            return None
        st = _npc_state(p, None)
        return None if st == asked else dict({'do': 'state', 'part': kind, 'who': who, 'piece': piece, 'state': st}, **({'slot': slot} if slot else {}))
    if raw is None:
        return None
    st = _oe_way(raw, who, piece) if kind == 'outfit' else _shop_way(raw, who, piece, asked)
    if not st or st == asked:
        return None
    return dict({'do': 'state', 'part': kind, 'who': who, 'piece': piece, 'state': st}, **({'slot': slot} if slot else {}))


def _shop_way(raw, who, piece, asked):
    """A way of wearing a shop's piece that wear_now takes in this save (wear_now.ask: the one asked, the one worn now, the wardrobe
    pages' own), never the one refused."""
    import wear_now
    got = wear_now.ask(raw, _inv(who), [(piece, asked or None)]).get(piece)
    if not got or got[1] is not None or got[0] == asked:
        tries = [x for x in (wear_now.way_of(_inv(who), piece),) if x and x != asked]
        for st in tries:
            g2 = wear_now.ask(raw, _inv(who), [(piece, st)]).get(piece)
            if g2 and g2[1] is None:
                return g2[0]
        return None
    return got[0]


def _oe_way(raw, who, piece):
    """The way the Outfit editor writes `piece` for character who where a save or a PS5 showed it, else its model's (_oe_pieces' order
    without the guesses): only a proven way."""
    from sgx import featurelib, money as sgmoney, outfiteditor as OE
    s = featurelib.Save(raw)
    ev = OE._Evidence(s.text(OE.SEC), s.text(sgmoney.SEC_INV), who)
    shown, model = ev.shown(), ev.model_states()
    st = (shown.get(piece) or [None])[0] or model.get(piece)
    return _hex(st)


def _other(kind, who, piece, raw, body):
    """The piece made for the other character, on that one in the same part."""
    import npcwear as NW
    if not who or not piece or kind not in ('npcwear', 'wearnow', 'dress'):
        return None
    other = WHO[1 - _inv(who)]
    asked = _asked(body, kind, who, piece)
    p = NW.PIECES.get(piece)
    if p:
        me = next((x for x in NW.read(raw, legs=False) if x['inv'] == 1 - _inv(who)), None) if raw is not None else None
        if p['body'] != other or not me or me['problem'] or me['why']:
            return None                              # (the other character can't take NPC clothes now: leave it out instead)
        return {'do': 'other', 'part': kind if kind != 'dress' else 'npcwear', 'who': other, 'piece': piece, 'state': _npc_state(p, asked)}
    if kind == 'npcwear' or raw is None:
        return None
    import wear_now
    got = wear_now.ask(raw, 1 - _inv(who), [(piece, asked)]).get(piece)
    if not got or got[1] is not None:
        return None
    return {'do': 'other', 'part': 'wearnow', 'who': other, 'piece': piece, 'state': got[0]}


def _npc(kind, who, piece, body):
    import npcwear as NW
    p = NW.PIECES.get(piece or '')
    if not who or not p or p['body'] != who or kind not in ('dress', 'wearnow', 'outfit'):
        return None
    return {'do': 'npc', 'who': who, 'piece': piece, 'state': _npc_state(p, _asked(body, kind, who, piece))}


def _clash_piece(raw, who, slot, body):
    """Two pieces at one place in an outfit of the Outfit editor: the later one (lookcodes.clash, as _oe_refused names it)."""
    if raw is None or not who or not slot:
        return None
    import lookcodes
    c = (body.get('outfitEditor') or {}).get(who) or {}
    for sk, x in (c.get('slots') or {}).items():
        if _hex(sk) == slot and isinstance(x, dict):
            kits = [[k[0], k[1]] for k in x.get('kits') or [] if isinstance(k, (list, tuple)) and len(k) == 2 and _hex(k[0])]
            return _hex(lookcodes.clash(raw, who, kits))
    return None


# ------------------------------------------------------------------------------------------------- the others
def _wearnow(who, body):
    """Clothes over a look on a character without a look to dress: the same pieces through Wear it now."""
    if not who:
        return None
    on = []
    for w in body.get('npcDress') or []:
        if isinstance(w, dict) and w.get('inv') == _inv(who):
            on = [[_hex(x[0]), _hex(x[1])] for x in (w.get('add') or w.get('kits') or []) if isinstance(x, (list, tuple)) and len(x) == 2]
    if not on or not all(a and b for a, b in on) or len(on) > 24:
        return None
    return {'do': 'wearnow', 'who': who, 'on': on}


def _free(who, piece, raw, body):
    import npcwear as NW
    if not who or raw is None:
        return None
    n = _inv(who)
    busy = {_hex(w.get('kit')) for w in body.get('npcWear') or [] if isinstance(w, dict) and w.get('inv') == n} | \
           {_hex(w.get('free')) for w in body.get('npcWear') or [] if isinstance(w, dict) and w.get('inv') == n}
    me = next((x for x in NW.read(raw, legs=False) if x['inv'] == n), None)
    rank = {'saved': 0, 'worn_saved': 1, 'worn': 2}
    places = sorted((x for x in (me or {}).get('places') or [] if x.get('free') and x.get('kit') not in busy),
                    key=lambda x: (rank.get(x['kind'], 3), x['at']))
    if not places:
        return _drop('npcwear', who, None, piece)
    return dict({'do': 'free', 'who': who, 'free': [{'kit': x['kit'], 'name': x['name']} for x in places[:10]]}, **({'piece': piece} if piece else {}))


def _items_now(raw, n):
    import money as M
    ents, secs, *_ = M._load(raw)
    return len(M._data(M._invs(secs[M._sec(ents, M.SEC_INV)])[n].get(M.K_ITEMS)))


def _fewer(kind, why, who, raw, body, items_max):
    import npcwear as NW
    if not who:
        return None
    n, now, most = _inv(who), None, None
    add = None
    if kind == 'npcwear':
        add = sum(1 for w in body.get('npcWear') or [] if isinstance(w, dict) and w.get('inv') == n and w.get('kit'))
    elif kind in ('dress', 'wearnow'):
        for w in body.get('npcDress' if kind == 'dress' else 'wearNow') or []:
            if isinstance(w, dict) and w.get('inv') == n:
                add = len(w.get('add') or w.get('kits') or w.get('on') or [])
    elif kind == 'outfit':
        c = (body.get('outfitEditor') or {}).get(who) or {}
        add = sum(len(x.get('kits') or []) for x in (c.get('slots') or {}).values() if isinstance(x, dict))
    if why in ('too_many', 'too_many_kits'):
        most = NW.KITS_MAX
        if raw is not None and kind in ('npcwear', 'wearnow', 'dress'):
            _, secs, _, _, _, ia, ii = NW._sections(raw)
            now = len(NW._worn_kits(secs[ia], NW._state(secs[ia], secs[ii], n), n))
    else:
        most = items_max or NW.ITEMS_MAX
        if raw is not None:
            now = _items_now(raw, n)
    return {'do': 'fewer', 'part': kind, 'who': who, 'now': now, 'most': most, 'add': add}


def _biggest(body):
    """2026-12-23 (REVIEW-9): a save too big for its PS5 slot: of the picks that add pieces (NPC clothes, Wear it now, tattoos, the shop's
    cosmetics, parts of others, another character's look, new cars), the part and character with the most; 'fewer' takes its newest one out (the page), and the check asks again. None: nothing
    of these was picked (then the words say what to do)."""
    n = collections.Counter()
    for w in body.get('npcWear') or []:
        if isinstance(w, dict) and w.get('inv') in (0, 1) and w.get('kit'):
            n['npcwear', WHO[w['inv']]] += 1
    for w in body.get('wearNow') or []:
        if isinstance(w, dict) and w.get('inv') in (0, 1):
            n['wearnow', WHO[w['inv']]] += len(w.get('on') or [])
    for x in (body.get('tattoos') or {}).get('add') or [] if isinstance(body.get('tattoos'), dict) else []:
        if isinstance(x, dict) and x.get('owner') in WHO:
            n['tattoos', x['owner']] += 1
    for who, c in (body.get('cosmetics') or {}).items() if isinstance(body.get('cosmetics'), dict) else []:
        if who in WHO and isinstance(c, dict):
            n['cosmetics', who] += len(c.get('on') or [])
    for who, c in (body.get('parts') or {}).items() if isinstance(body.get('parts'), dict) else []:     # 2026-12-23 round 4: parts of others,
        if who in WHO and isinstance(c, dict):                                                            # looks and cars too
            n['parts', who] += len(c.get('on') or [])
    for c in body.get('changes') or []:
        if not isinstance(c, dict) or c.get('newValue') == c.get('value'):
            continue
        if c.get('src') in ('characters', 'playas') and c.get('inv') in (0, 1) and c.get('look') not in (None, 'own'):
            n['look', WHO[c['inv']]] += 1
        elif c.get('src') in ('phone', 'car') and isinstance(c.get('newValue'), int) and isinstance(c.get('value'), int):
            n['car', None] += max(0, c['newValue'] - c['value'])
    if not n:
        return None
    (part, who), k = n.most_common(1)[0]
    return {'do': 'fewer', 'part': part, 'who': who, 'now': None, 'most': None, 'add': k, 'big': True} if k else None


def _own(who, raw, body):
    """The own look back in this Prepare, when the save has another character's look on that character and the picks bring none."""
    import money as M
    if not who or raw is None:
        return None
    n = _inv(who)
    if any(isinstance(c, dict) and c.get('src') in ('characters', 'playas') and c.get('inv') == n for c in body.get('changes') or []):
        return None
    row = next((x for x in M.npc_look_items(raw) if x.get('inv') == n), None)
    if not row or row.get('now') in (None, 'own') or row.get('problem'):
        return None
    return {'do': 'own', 'who': who}


def _one_who(part):
    got = [w for w in WHO if isinstance(part, dict) and part.get(w)]
    return got[0] if len(got) == 1 else None


def _hairfirst(who, raw, body):
    """A hair colour alone on a look whose own hair takes none (barber_look_hair): {'do': 'hairfirst', 'who', 'style', 'name', 'own'}: the
    hairstyle to pick with it (the barber hair of that look, look_hair_data; else the player's own bought hairstyle, the barber row of the
    save) and whether the own look back is the other way (another character's look is on or picked). Neither: None."""
    import sys
    import characters as C
    import money as M
    if not who:
        return None
    n = _inv(who)
    ch = next((c for c in body.get('changes') or [] if isinstance(c, dict) and c.get('src') == 'characters' and c.get('inv') == n
               and isinstance(c.get('look'), str)), None)
    look = ch['look'] if ch else None
    if look is None and raw is not None:
        row = next((x for x in M.npc_look_items(raw) if x.get('inv') == n), None)
        look = row.get('now') if row and not row.get('problem') else None
    if look in (None, 'own'):
        return None
    A = next((m for m in (sys.modules.get('app'), sys.modules.get('__main__')) if m is not None and hasattr(m, '_barber_mod')), None)
    if A is None:
        return None
    BB, _ = A._barber_mod()
    offered = BB.BY_ID[who]['style']
    style = (C._barber_of(n, look) or {}).get('style') if look != 'npc' else None
    if (not style or style not in offered) and raw is not None:
        import barber_shop
        c = next((x for x in barber_shop.read(BB, raw)['characters'] if x['key'] == who), {})
        style = next((i for i in (c.get('rows') or {}).get('style') or [] if i in offered), None)
    if style not in offered:
        style = None
    if not style:
        return {'do': 'own', 'who': who}
    return {'do': 'hairfirst', 'who': who, 'style': style, 'name': offered[style].get('name') or style.upper(), 'own': True}


def _value(row, body):
    if not isinstance(row, dict):
        return None
    c = next((c for c in body.get('changes') or [] if isinstance(c, dict) and c.get('src', 'inv') == row.get('src')
              and c.get('inv') == row.get('inv') and c.get('idx') == row.get('idx')), None)
    if c is None or not isinstance(c.get('newValue'), (int, float)):
        return None
    to = min(max(int(c['newValue']), 0), 2147483647)
    return None if to in (c['newValue'], c.get('value')) else {'do': 'value', 'row': row, 'to': to}


def _place(code, who, slot, row, raw):
    if raw is None:
        return None
    if code == 'save_no_outfit_slot':
        n = row.get('inv') if isinstance(row, dict) else _inv(who) if who else None
        if n not in (0, 1) or isinstance(row, dict) and row.get('src') not in ('preset', None):
            return None
        import money as M
        import neon_outfits as N
        ents, secs, *_ = M._load(raw)
        e = N._outfit_entries(secs[M._sec(ents, N.SEC_LOOKS)]).get(n)
        if e is None:
            return None
        drop = []
        for x in e['slots']:
            k = x['key']
            if N._droppable(e, n, N._kinds(None), k):
                p = next((p for p in N.catalog()['presets'] if p['nth'] == n and p['kits'] == x['kits']), None)
                if p is not None:
                    drop.append({'slot': '%08x' % k, 'preset': p.get('i'), 'name': p.get('name') or N._summary(n, x['kits'])})
        return {'do': 'place', 'who': WHO[n], 'drop': drop} if drop else None
    if not who or not slot:
        return None
    from sgx import outfiteditor as OE
    c = next(x for x in OE.read(raw)['characters'] if x['key'] == who)
    cur = c.get('current') or {}
    worn = {cur.get('slot'), cur.get('preferred')}
    out = []
    for x in c.get('slots') or []:
        if x['slot'] == slot or not x.get('listed', True) or x.get('unknown') or x['slot'] in worn or not x.get('kits'):
            continue
        out.append({'slot': x['slot'], 'name': x.get('labelName') or None,
                    'kits': [[k.get('hash') or k.get('id'), k.get('state')] for k in x['kits']], 'worn': False})
    return {'do': 'place', 'who': who, 'from': slot, 'replace': out} if out else None


def _unpin(who, row, slot, raw):
    import npcwear as NW
    if not who and isinstance(row, dict) and row.get('inv') in (0, 1):
        who = WHO[row['inv']]
    if not who or raw is None:
        return None
    n = _inv(who)
    _, secs, _, _, _, ia, ii = NW._sections(raw)
    s = NW._state(secs[ia], secs[ii], n)
    try:
        at = NW._takeover(secs[ia], s, n)
    except NW.NpcWearError:
        return None
    if at is None:
        return None
    return {'do': 'unpin', 'who': who, 'slot': at}


def _two(code, why, who, row, raw, body):
    """FIX C's order for this refusal (module text), or None."""
    if not who and isinstance(row, dict) and row.get('inv') in (0, 1):
        who = WHO[row['inv']]
    if not who or raw is None:
        return None
    n = _inv(who)
    mine = [c for c in body.get('changes') or [] if isinstance(c, dict) and c.get('inv') == n]
    if any(c.get('src') == 'playas' for c in mine):
        return None                                  # the older writer: never split (module text, FIX C)
    looks = [c for c in mine if c.get('src') == 'characters' and c.get('look') is not None]
    outfits = [c for c in mine if c.get('src') in ('preset', 'outfitwear')]
    if not outfits or len(looks) > 1:
        return None
    plain = all(c.get('src') == 'preset' and c.get('wear') is None and not c.get('pieces') for c in outfits)
    import money as M
    now = next((x for x in M.npc_look_items(raw) if x.get('inv') == n), None)
    look_now = bool(now) and now.get('now') not in (None, 'own')
    if looks and looks[0].get('look') == 'own':
        return {'do': 'two', 'who': who, 'first': 'look'}         # the own look back, then the outfits on it
    if looks:                                    # another look: the outfits first, on the look the save has now
        return {'do': 'two', 'who': who, 'first': 'outfits'} if plain or not look_now else None
    if look_now and not now.get('problem'):      # a look on in the save, outfits worn: the own look back first
        return {'do': 'two', 'who': who, 'first': 'look', 'own': True}
    return None


# ------------------------------------------------------------------------------------------------- FIX B: unpin
class AutoFixError(Exception):
    def __init__(self, code, detail=''):
        super().__init__(code)
        self.code, self.detail = code, detail


def unpin(b, whos):
    """FIX B (module text): (new bytes, [{'who', 'slot'}]) with both outfit pointers of each character in whos on 9d26590d, where they
    named a saved outfit the worn record matches. AutoFixError('unpin_differs' | 'unpin_layout' | 'unpin_verify') otherwise."""
    import money as M
    import npcwear as NW
    if not isinstance(whos, list) or not whos or not all(w in WHO for w in whos) or len(set(whos)) != len(whos):
        raise AutoFixError('bad_request')
    try:
        ents, secs, gaps, head, tail, ia, ii = NW._sections(b)
    except NW.NpcWearError:
        raise AutoFixError('unpin_layout')
    t, edits, done = secs[ia], [], []
    for who in whos:
        n = _inv(who)
        try:
            s = NW._state(t, secs[ii], n)
            at = NW._takeover(t, s, n)
        except NW.NpcWearError as e:
            raise AutoFixError('unpin_differs' if e.code == 'saved_differs' else 'unpin_layout', who)
        if at is None:
            continue                                 # worn already: nothing to do
        edits += [(a, z, NW.POINTER % WORN.encode()) for a, z in s['pspans']]
        done.append({'who': who, 'slot': at, 'kits': sorted(s['worn'][1])})
    if not edits:
        return b, []
    t2 = M._splice(t, edits)
    secs2 = list(secs)
    secs2[ia] = t2
    out = M._rebuild(head, [list(e) for e in ents], secs2, gaps, tail)
    # read back: the same sections but the one; in it only the pointer values; both on 9d26590d, the worn kits as before
    try:
        e2, s2, *_ = M._load(out)
    except (M.SaveError, ValueError, IndexError, TypeError):
        raise AutoFixError('unpin_verify')
    if [x[0] for x in ents] != [x[0] for x in e2] or any(s2[k] != secs[k] for k in range(len(secs)) if k != ia):
        raise AutoFixError('unpin_verify')
    if len(s2[ia]) != len(t) + sum(len(r) - (z - a) for a, z, r in edits):
        raise AutoFixError('unpin_verify')
    pos, last = 0, 0
    for a, z, r in sorted(edits):                    # every byte outside the pointer values as before
        if s2[ia][last + pos:a + pos] != t[last:a]:
            raise AutoFixError('unpin_verify')
        pos += len(r) - (z - a)
        last = z
    if s2[ia][last + pos:] != t[last:]:
        raise AutoFixError('unpin_verify')
    for x in done:
        n = _inv(x['who'])
        s = NW._state(s2[ia], s2[ii], n)
        if s['ptr'] != (WORN, WORN) or sorted(s['worn'][1]) != x['kits']:
            raise AutoFixError('unpin_verify')
    return out, [{'who': x['who'], 'slot': x['slot']} for x in done]


# ------------------------------------------------------------------------------------------------- FIX C: two steps
def two_passes(todo, two):
    """FIX C (module text): (first pass, second pass) of the list's changes for 'autoFix' {'two': {who: 'look' | 'outfits'}}, or None
    when nothing is to split. AutoFixError('bad_request') for a request it does not take."""
    if not isinstance(two, dict) or not two or not all(w in WHO and v in ('look', 'outfits') for w, v in two.items()):
        raise AutoFixError('bad_request')
    later = []
    for who, first in two.items():
        n = _inv(who)
        if any(isinstance(c, dict) and c.get('src') == 'playas' and c.get('inv') == n for c in todo):
            raise AutoFixError('bad_request')
        if first == 'look':
            later += [c for c in todo if isinstance(c, dict) and c.get('src') in ('preset', 'outfitwear') and c.get('inv') == n]
        else:
            later += [c for c in todo if isinstance(c, dict) and c.get('src') == 'characters' and c.get('inv') == n]
    if not later:
        return None
    return [c for c in todo if not any(c is x for x in later)], later
