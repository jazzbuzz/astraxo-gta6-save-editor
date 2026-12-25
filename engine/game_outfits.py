# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these lines and every other credit in this file.
"""THE GAME'S OWN OUTFITS (Trial, 2026-12-24; the owner: "People are speaking a lot about the gym clothes. They are limited ... Make them like all
available"). Players asked for a gym outfit of their own and for other sleepwear. In the game the gym outfit is picked from a few clothes and the
sleepwear not at all: the save keeps them in outfit places of their own (engine/neon_outfits.py SLOT_KEYS), which the game draws as they stand.
This module writes what the user's figure wears into such a place, exactly, and takes it back.

THE PLACES (read on 55 of the owner's autosaves from 8 Dec to 24 Dec, both characters, 110 entries; checked on 22 more saves of this PC):
  gym    41e5e6b6  full in 110/110, never Active or Preferred; 3 to 5 shop pieces: training leggings / shorts, a sports top, socks, runners. The story
                   puts new gym clothes in at some points (Lucia: dipped-waistband leggings set in chapter 2/3, the Santo Capra set from the end of 4).
  sleep  1116fccb  full in 110/110; Lucia a crew neck T-shirt and lounge shorts, Jason joggers. Active once (Lucia, 1 of 55): the game wears it.
  home   fad4d047  full in 109/110, never Active or Preferred; a hoodie or sweatshirt with briefs / track shorts.
  beach  44a72b72  full in 110/110, never Active or Preferred; swimwear, shades, slides.
  Left out on purpose: d7dcbfc1, 548503aa, 85cfe63f (the editor's own preset places since 0.4.0: what stands there in these saves is partly ours,
  e.g. a nudist piece and a G-string), the diving places 1d58649e / 687cb981 (air tank, mask, flippers: gear the swimming needs), the underwear,
  towel and bathrobe places, ebb951c3 / 765d2dbe (the last clothes of a job, the outfit before) and the whole sets 3db5f65a / 13cbed55 / 2750d0b2 /
  a714bf1a (head, hair and body records too).

WHAT IS WRITTEN (one place = {key, IncludedKits, $0x890aca98, label, $0xd690d968}): only that place's IncludedKits, the game's own text for
it (neon_outfits._kits_text); its label, number and every other byte stay. Clothes the character does not own get a wardrobe row first, the way
the Outfit editor's outfits get them (neon_outfits._add_garments: money._add_wardrobe's row; the vest's flag as neon_outfits._garments_into sets it).
Never a row taken out, never a place emptied, never Active / Preferred moved, never the closet's lists.
  Pieces: only the shops' clothes of that character (neon_outfits.garment_catalog), 1 to MOST of them, one a clothing place (anywear.hits: two
  pieces that take each other off on the figure are never written together: "a big dress shirt over it"). A piece of the head, hair, body,
  a tattoo, another character's piece, a costume / NPC piece (it needs its drawing record, which these places do not carry), a piece the game
  deletes, one no console showed, body armour not owned, a story piece or a hideout watch not owned: these stay out, by name (OUT).
  States: the shoes (slotid_wardrobe_footwear_02, 85fc2386) as the game writes them: 0x1e2f0834 when the shoe's drawing record has that state or
  the save shows the shoe in it (the game's gym places: 110 of 110 shoes in 0x1e2f0834, every other piece in base). 0x1e2f0834 is a footwear
  state of 2 of 3 shoes of that slot (its word is not known; Save Garage calls it the boots' "laced" state); the wardrobe row of a shoe worn so
  holds it as well. Any other piece: the figure's state when the save or the piece's record shows it, else base 0x44e21c90.
  The game's own pieces of these places (GAME_SEEN: Lucia's track trousers, briefs, swimsuit ...) go in as the game has them, without a row.
  Covered: a place gets a lower piece (bottoms, leggings, a dress or one-piece); Lucia also an upper one, unless the lower one is a dress,
  romper, jumpsuit or one-piece (COVER): the game draws only what stands there.

THE REQUEST (/api/patch 'gameOutfits'): {'lucia' | 'jason': {'<place key, 8 hex>': [[id, state], ...]}}.
  read(b)                       -> both characters' places: what stands there now, by name; can / why
  check(b, edit, items_max)     -> {'ok', 'places': [{who, slot, place, in, out, add}], 'refused': {code, who, slot, piece} | None}; nothing written
  apply(b, edit, items_max)     -> (new bytes, record, log); refused: GameOutfitError (code, who, slot, piece)
  undo(b, record)               -> new bytes: exactly the old kits back and the rows this added taken out again (stale_item when the save moved on)
REFUSALS: bad_request, layout, not_offered, place_worn (Active or Preferred is there: the game wears it now), place_empty (the game has not set
this place up in this save), nothing_left (every piece stays out), too_many, slot_clash, needs_top, needs_bottom, items_limit, verify_failed."""
import collections
import re

import money as M
import neon_outfits as NO

WHO = ('lucia', 'jason')
PLACES = (('gym', 0x41e5e6b6), ('sleep', 0x1116fccb), ('home', 0xfad4d047), ('beach', 0x44a72b72))
PLACE_OF = {k: name for name, k in PLACES}
MOST = 24
BASE = 0x44e21c90
LACED = 0x1e2f0834
FOOT = 0x85fc2386                                            # slotid_wardrobe_footwear_02
LOWER = frozenset((0x7b3af719, 0x75eb6957, 0x2d09b655))      # lower layer 02, undergarments lower, the one-piece kit slot
UPPER = frozenset((0x025dd593, 0xf3c4b861, 0x022bd537, 0x106d71ba, 0x3edc3c10, 0x2d09b655))   # upper layers 02/03/06/05, undergarments upper
WHOLE = re.compile(r'\b(dress(?! (pants|shirt|shoes|watch|trousers))|romper|jumpsuit|overalls?|bodysuit|one-?piece|swimsuit|gown|onesie|catsuit|leotard)\b', re.I)
OUT_SAY = {'not_clothes': 'not a shop piece of this character (head, hair, body, tattoo, costume or another character\'s piece)',
           'dropped': 'the game deletes it at the next load', 'not_shown': 'no console showed it on this character',
           'owner_only': 'body armour only an owner can wear', 'story': 'a story piece not owned yet', 'watch': 'a hideout watch not owned yet',
           'unproven': 'no save showed this piece yet', 'twice': 'the same piece twice'}
SAY = {'bad_request': 'the change was not understood', 'layout': 'this save\'s outfits or clothes are not laid out as expected',
       'not_offered': 'that outfit place is not one this editor writes', 'place_worn': 'the game wears this outfit now. Wear something else in the game first',
       'place_empty': 'the game has not set this outfit place up in this save yet', 'nothing_left': 'none of these pieces can go into this outfit',
       'too_many': 'at most %d pieces go into this outfit' % MOST, 'slot_clash': 'two pieces go in the same place',
       'needs_top': 'put on a top first (or a dress)', 'needs_bottom': 'put on a bottom first (pants, shorts, a skirt or a dress)',
       'items_limit': 'this character\'s list of things is full, so no new clothes can be added', 'verify_failed': 'the check after the change did not match',
       'stale_item': 'the save changed since this was written'}
HEX8 = re.compile(r'[0-9a-f]{8}')
# THE GAME'S OWN PIECES (2026-12-24): pieces no shop sells (or the shop list keeps out: dropped / not proven) that the game itself keeps in these
# four places: found in the 55 autosaves above and 30 more saves of this PC (8 learn, 22 real). Lucia's early gym outfit (chapter 2/3) holds the
# track trousers 9e94c8cc and the bikini top e715a5e9, her home wear the briefs b86d267c, her beach outfit the Santo Capra swimsuit; Jason's sleep
# and home wear boxers. They go in as the game has them: no wardrobe row (the game keeps none for them either), their place counts for "covered".
# piece -> 'lower' | 'upper' | 'both' | '' (neither)
GAME_SEEN = ({'9e94c8cc': 'lower', 'e715a5e9': 'upper', 'fada7f2b': '', '39d4343a': 'upper', '3dfbafe8': 'upper', '68b65f37': 'lower', '843b3916': '',
              'a08c4ee2': 'lower', 'ec191b81': 'lower', 'b86d267c': 'lower', '3bd7493f': 'both'},
             {'6afb626b': 'lower', 'c0d28e14': '', '4fd679c7': '', 'd0142c97': 'lower'})


class GameOutfitError(Exception):
    def __init__(self, code, who=None, slot=None, piece=None):
        super().__init__(code)
        self.code, self.who, self.slot, self.piece = code, who, slot, piece
        self.detail = piece or ''


def _hex(v):
    return '%08x' % (v & 0xffffffff)


def _id(v):
    s = str(v or '').lower()
    s = s[2:] if s.startswith('0x') else s
    return int(s, 16) if HEX8.fullmatch(s) else None


def _load(b):
    try:
        ents, secs, gaps, head, tail = M._load(b)
        i_inv, i_look = M._sec(ents, NO.SEC_INV), M._sec(ents, NO.SEC_LOOKS)
    except (M.SaveError, KeyError, ValueError, IndexError, TypeError):
        raise GameOutfitError('layout')
    return ents, secs, gaps, head, tail, i_inv, i_look


def _cat(nth):
    return {g['item']: g for g in NO.garment_catalog(nth)}


def _record_states(item):
    try:
        import drawings as DR
        h = _hex(item)
        return [int(s, 16) for s in DR.states(h)] if DR.has(h) else []
    except Exception:                    # noqa: BLE001 - without the records: what the save shows, else base
        return []


def _seen(e, cl, item):
    """The states of `item` in this character's 31 places now (most used first) and its wardrobe rows' state (0: never worn)."""
    c = collections.Counter(st for s in e['slots'] for it, st in s['kits'] if it == item)
    rows = {x['state'] for x in cl['rows'] if x['item'] == item and x['state']}
    return c, rows


def state_for(e, cl, item, slot, want):
    """The state written for one piece (module text, States)."""
    seen, rows = _seen(e, cl, item)
    rec = _record_states(item)
    if slot == FOOT:
        if LACED in rec or LACED in seen or LACED in rows:
            return LACED
        return seen.most_common(1)[0][0] if seen else BASE
    if want == BASE or want in seen or want in rows or want in rec:
        return want
    return BASE


def _piece_info(nth, item):
    import anywear as AW
    h = _hex(item)
    return (h, AW.slot(h), AW.place(h) or AW.listed(h))


def _plan_one(e, cl, nth, key, raw):
    """{'in': [(item, state)], 'out': [{'id', 'why', 'name'}], 'add': [items not owned]} for one place, or GameOutfitError."""
    who = WHO[nth]
    if key not in PLACE_OF:
        raise GameOutfitError('not_offered', who, _hex(key))
    if key in (e['active'], e['preferred']):
        raise GameOutfitError('place_worn', who, _hex(key))
    place = next(s for s in e['slots'] if s['key'] == key)
    if not place['kits']:
        raise GameOutfitError('place_empty', who, _hex(key))
    if not isinstance(raw, list) or not raw or len(raw) > NO.KITS_MAX:
        raise GameOutfitError('bad_request', who, _hex(key))
    cat, owned = _cat(nth), cl['owned']
    shy = NO.not_shown()
    import money as MM
    kept, out, seen_ids = [], [], set()
    for x in raw:
        if not isinstance(x, (list, tuple)) or len(x) != 2:
            raise GameOutfitError('bad_request', who, _hex(key))
        it, st = _id(x[0]), _id(x[1]) if x[1] not in (None, '') else BASE
        if it is None or st is None:
            raise GameOutfitError('bad_request', who, _hex(key))
        g = cat.get(it)
        own = GAME_SEEN[nth].get(_hex(it))              # one of the game's own pieces of these places (THE GAME'S OWN PIECES)
        why = None
        if it in seen_ids:
            why = 'twice'
        elif own is not None and (g is None or g['dropped'] or g['trial']):
            seen_ids.add(it)
            kept.append((it, st, _id(_piece_info(nth, it)[1]) or 0, {'group': '', 'name': NO.piece_name(it) or '', 'cover': own, 'game': True}))
            continue
        elif g is None:
            why = 'not_clothes'
        elif g['dropped']:
            why = 'dropped'
        elif it in shy:
            why = 'not_shown'
        elif it not in owned and NO.owner_only(it, nth):
            why = 'owner_only'
        elif it not in owned and (g['story'] or it in MM.STORY_GARMENTS):
            why = 'story'
        elif it not in owned and (g['watch'] or it in MM.LUXURY_WATCHES):
            why = 'watch'
        elif g['trial'] and it not in owned:
            why = 'unproven'
        if why:
            if why != 'twice':
                out.append({'id': _hex(it), 'why': why, 'name': NO.piece_name(it) or None})
            continue
        seen_ids.add(it)
        kept.append((it, st, g['slot'] & 0xffffffff, g))
    if not kept:
        raise GameOutfitError('nothing_left', who, _hex(key), out[0]['id'] if out else None)
    if len(kept) > MOST:
        raise GameOutfitError('too_many', who, _hex(key))
    import anywear as AW
    never = AW._never(nth)
    info = [_piece_info(nth, it) for it, _, _, _ in kept]
    for i in range(len(info)):
        for j in range(i):
            if AW.hits(nth, info[i], info[j], never=never):
                raise GameOutfitError('slot_clash', who, _hex(key), info[i][0] + ',' + info[j][0])
    lower = [g for it, _, sl, g in kept if sl in LOWER or g.get('cover') in ('lower', 'both')]
    upper = [g for it, _, sl, g in kept if sl in UPPER or g.get('cover') in ('upper', 'both')]
    if not lower:
        raise GameOutfitError('needs_bottom', who, _hex(key))
    if nth == 0 and not upper and not any(g['group'] == 'One-pieces' or WHOLE.search(g['name'] or '') for g in lower if not g.get('game')):
        raise GameOutfitError('needs_top', who, _hex(key))
    kits = [(it, state_for(e, cl, it, sl, st)) for it, st, sl, g in kept]
    add = [it for it, _, _, g in kept if it not in owned and not g.get('game')]
    return {'in': kits, 'out': out, 'add': add, 'old': list(place['kits'])}


def _norm(edit):
    """[(nth, key, raw kits)] of the request, in the characters' order and the order of the places."""
    if not isinstance(edit, dict) or not edit or set(edit) - set(WHO):
        raise GameOutfitError('bad_request')
    out = []
    for nth, who in enumerate(WHO):
        c = edit.get(who)
        if c is None:
            continue
        if not isinstance(c, dict) or not c:
            raise GameOutfitError('bad_request', who)
        for k, raw in c.items():
            key = _id(k)
            if key is None:
                raise GameOutfitError('bad_request', who)
            if key not in PLACE_OF:
                raise GameOutfitError('not_offered', who, _hex(key))
            out.append((nth, key, raw))
    if len(out) > len(PLACES) * 2:
        raise GameOutfitError('bad_request')
    return out


def _work(b, edit, items_max=None):
    """(ents, secs, gaps, head, tail, plans, record, log) with the change made in secs (nothing returned to the caller as bytes yet)."""
    want = _norm(edit)
    ents, secs, gaps, head, tail, i_inv, i_look = _load(b)
    rec = {'v': 1, 'kind': 'gameOutfits', 'places': [], 'rows': {}}
    plans, log = [], []
    for nth in (0, 1):
        mine = [(k, raw) for n, k, raw in want if n == nth]
        if not mine:
            continue
        e = NO._outfit_entries(secs[i_look]).get(nth)
        try:
            cl = NO._closet(M._invs(secs[i_inv])[nth], nth)
        except (M.SaveError, KeyError, IndexError, TypeError, ValueError):
            cl = None
        if e is None or cl is None:
            raise GameOutfitError('layout', WHO[nth])
        ps = [(k, _plan_one(e, cl, nth, k, raw)) for k, raw in mine]
        add = []
        for _, p in ps:
            add += [it for it in p['add'] if it not in add]
        if add:
            r = {'v': 1, 'inv': nth, 'garments': {'rows': [], 'parent': None}, 'vest': False}
            try:
                NO._garments_into(secs, i_inv, i_look, nth, add, items_max, r)
            except M.SaveError as x:
                raise GameOutfitError('items_limit' if str(x) == 'items_limit' else 'layout' if str(x) in ('layout_changed', 'not_in_catalog') else 'verify_failed', WHO[nth])
            rec['rows'][str(nth)] = {'rows': [[str(g), it, sl] for g, it, sl in r['garments']['rows']], 'parent': None if r['garments']['parent'] is None else str(r['garments']['parent']), 'vest': r['vest']}
        old = secs[i_look]
        e = NO._outfit_entries(old).get(nth)
        if e is None:
            raise GameOutfitError('layout', WHO[nth])
        by = {s['key']: s for s in e['slots']}
        edits, slots = [], {}
        for k, p in ps:
            if by[k]['kits'] != p['old']:
                raise GameOutfitError('verify_failed', WHO[nth], _hex(k))
            if p['in'] == p['old']:
                continue
            edits.append(by[k]['span'] + (NO._kits_text(p['in']),))
            slots[k] = p['in']
            rec['places'].append({'inv': nth, 'slot': _hex(k), 'old': [[a, c] for a, c in p['old']], 'new': [[a, c] for a, c in p['in']]})
        if edits:
            new = M._splice(old, edits)
            try:
                NO._check_outfits(old, new, nth, slots, None)
            except M.SaveError:
                raise GameOutfitError('verify_failed', WHO[nth])
            secs[i_look] = new
        for k, p in ps:
            plans.append({'who': WHO[nth], 'slot': _hex(k), 'place': PLACE_OF[k], 'in': [[_hex(a), _hex(c)] for a, c in p['in']],
                          'out': p['out'], 'add': [_hex(a) for a in p['add']], 'same': p['in'] == p['old'],
                          'names': {_hex(a): NO.piece_name(a) or None for a, _ in p['in']}})
            log.append({'who': WHO[nth], 'place': PLACE_OF[k], 'pieces': len(p['in']), 'added': len(p['add']), 'out': p['out'], 'same': p['in'] == p['old']})
    return ents, secs, gaps, head, tail, plans, rec, log


def apply(b, edit, items_max=None):
    """(new bytes, record, log): the places of `edit` hold the figure's clothes (module text). Nothing else changes."""
    ents, secs, gaps, head, tail, plans, rec, log = _work(b, edit, items_max)
    if not rec['places'] and not rec['rows']:
        return b, rec, log
    out = M._rebuild(head, ents, secs, gaps, tail)
    _verify(b, out, rec)
    rec['pad'] = _pad(b)
    return out, rec, log


def _end(b):
    ents, secs, gaps, head, tail = M._load(b)
    return ents[-1][3] + ents[-1][4] + len(tail)


def _pad(b):
    """The zero bytes the save has after its JSON (the game's own number; money._rebuild writes its own): undo puts the same number back."""
    try:
        end = _end(b)
        return len(b) - end if not b[end:].strip(b'\0') else None
    except (M.SaveError, ValueError, IndexError, TypeError):
        return None


def check(b, edit, items_max=None):
    """What apply would do, nothing written: {'ok', 'places', 'refused'}."""
    try:
        plans = _work(b, edit, items_max)[5]
    except GameOutfitError as e:
        return {'ok': False, 'places': [], 'refused': {'code': e.code, 'who': e.who, 'slot': e.slot, 'piece': e.piece, 'text': SAY.get(e.code, e.code)}}
    return {'ok': True, 'places': plans, 'refused': None}


def _verify(b, out, rec):
    """Every section but the two changed reads back byte for byte; the places hold exactly the new kits."""
    e0, s0, *_ = M._load(b)
    e1, s1, *_ = M._load(out)
    i_inv, i_look = M._sec(e0, NO.SEC_INV), M._sec(e0, NO.SEC_LOOKS)
    if len(s0) != len(s1) or any(x != y for i, (x, y) in enumerate(zip(s0, s1)) if i not in (i_inv, i_look)):
        raise GameOutfitError('verify_failed')
    if not rec['rows'] and s0[i_inv] != s1[i_inv]:
        raise GameOutfitError('verify_failed')
    ents = NO._outfit_entries(s1[i_look])
    for p in rec['places']:
        e = ents.get(p['inv'])
        got = next((s['kits'] for s in e['slots'] if s['key'] == int(p['slot'], 16)), None) if e else None
        if got != [tuple(k) for k in p['new']]:
            raise GameOutfitError('verify_failed', WHO[p['inv']], p['slot'])


def undo(b, record):
    """Exactly what apply wrote goes back: each place's old kits (while it still holds the new ones), the wardrobe rows it added (while they are
    still as written and nothing else points at them). stale_item and nothing changes otherwise."""
    try:
        places = [(int(p['inv']), int(p['slot'], 16), [tuple(int(v) for v in k) for k in p['old']], [tuple(int(v) for v in k) for k in p['new']])
                  for p in record['places']]
        rows = {int(n): ([[int(g), int(it), int(sl)] for g, it, sl in r['rows']], None if r['parent'] is None else int(r['parent']), bool(r.get('vest'))) for n, r in record['rows'].items()}
    except (KeyError, TypeError, ValueError, AttributeError):
        raise GameOutfitError('stale_item')
    ents, secs, gaps, head, tail, i_inv, i_look = _load(b)
    for nth in (0, 1):
        mine = [(k, old, new) for n, k, old, new in places if n == nth]
        if mine:
            txt = secs[i_look]
            e = NO._outfit_entries(txt).get(nth)
            if e is None:
                raise GameOutfitError('stale_item', WHO[nth])
            by = {s['key']: s for s in e['slots']}
            if any(k not in PLACE_OF or by[k]['kits'] != new or not old for k, old, new in mine):
                raise GameOutfitError('stale_item', WHO[nth])
            new_txt = M._splice(txt, [by[k]['span'] + (NO._kits_text(old),) for k, old, _ in mine])
            try:
                NO._check_outfits(txt, new_txt, nth, {k: old for k, old, _ in mine}, None)
            except M.SaveError:
                raise GameOutfitError('stale_item', WHO[nth])
            secs[i_look] = new_txt
        if nth in rows and rows[nth][0]:
            r, parent, vest = rows[nth]
            old_inv = secs[i_inv]
            try:
                secs[i_inv], went = NO._remove_garments(old_inv, nth, r, parent)
                NO._check_garments(old_inv, secs[i_inv], nth, removed=r, parent=parent if went else None)
            except M.SaveError:
                raise GameOutfitError('stale_item', WHO[nth])
            if vest:
                secs[i_look], _ = NO._vest_cache(secs[i_look], nth, False)
    out = M._rebuild(head, ents, secs, gaps, tail)
    pad = record.get('pad')
    if type(pad) is int and 0 <= pad <= 4096:        # the save's own zero bytes again, so the undo is the save as it was, byte for byte
        end = _end(out)
        if not out[end:].strip(b'\0'):
            out = out[:end] + b'\0' * pad
    return out


def read(b):
    """Both characters' places for the page: {'characters': [{who, ok, places: [{place, slot, pieces, kits: [{id, state, name}], worn, can, why}]}]}."""
    try:
        ents, secs, gaps, head, tail, i_inv, i_look = _load(b)
        E = NO._outfit_entries(secs[i_look])
        invs = M._invs(secs[i_inv])
    except (GameOutfitError, M.SaveError, KeyError, IndexError, TypeError, ValueError):
        return {'characters': [{'who': w, 'ok': False, 'places': []} for w in WHO]}
    out = []
    for nth, who in enumerate(WHO):
        e = E.get(nth)
        try:
            cl = NO._closet(invs[nth], nth) if nth < len(invs) else None
        except (M.SaveError, KeyError, IndexError, TypeError, ValueError):
            cl = None
        if e is None or cl is None:
            out.append({'who': who, 'ok': False, 'places': []})
            continue
        ps = []
        for name, k in PLACES:
            s = next(x for x in e['slots'] if x['key'] == k)
            worn = k in (e['active'], e['preferred'])
            why = 'place_worn' if worn else 'place_empty' if not s['kits'] else None
            ps.append({'place': name, 'slot': _hex(k), 'pieces': len(s['kits']), 'worn': worn, 'can': why is None, 'why': why,
                       'kits': [{'id': _hex(it), 'state': _hex(st), 'name': NO.piece_name(it) or None, 'owned': it in cl['owned']} for it, st in s['kits']]})
        out.append({'who': who, 'ok': True, 'places': ps})
    return {'characters': out, 'most': MOST, 'trial': True}


def say(log):
    """Lines for the job's log."""
    lines = []
    for x in log:
        if x['same']:
            continue
        line = 'Game outfits (Trial): %s %s outfit: %d %s%s.' % (x['who'].capitalize(), x['place'], x['pieces'], 'piece' if x['pieces'] == 1 else 'pieces',
                                                              ', %d new in the wardrobe' % x['added'] if x['added'] else '')
        if x['out']:
            line += ' Left out: %s.' % ', '.join('%s (%s)' % (o['name'] or o['id'].upper(), OUT_SAY.get(o['why'], o['why'])) for o in x['out'][:8])
        lines.append(line)
    return lines
