# Contains material adapted from Save Garage: Copyright (C) 2026 NotHGM (Save Garage, GPL-3.0, with the
# additional terms in NOTICE-SaveGarage), https://github.com/NotHGM/save-garage
# Based on Save Garage by NotHGM (https://github.com/NotHGM/save-garage)
# Modified by Astra XO (JazzBuzz), 2026-11 to 2026-12. This is a modified version, not the official Save Garage;
# NotHGM does not make, check or support it. See NOTICE.md.
# Weapon-variant unlock state from Save Garage.
"""Weapon variants shown in game (Trial, 2026-12-04): a weapon variant (one of the 130 named finishes in
engine/neon/weapons.json: edition, character, reward and shop kits) that a character owns is listed by the game under
Progress > Weapons > Variants and can be equipped only when its state in the save's unlock lists is 15.

Found by Save Garage (GPL-3.0, NotHGM, engine/weaponunlocks.py; PS5-confirmed by Necrul on Discord: state 0 -> 15 made
two added variants equippable). Checked here on 117 distinct saves on the owner's PC (2026-12-04): an owned variant is
at 15 1,932 times; at 0 only in 19 edited saves (705 times); a variant nobody owns is at 15 only 5 times. The owner's
"The End of the Road" save has exactly 37 owned variants at 0: the 37 the game showed as missing.
Our own code; only those facts were taken.

The unlock lists: CodeSaveBlocks sections holding UnlockItemHashArray ($0xc17a88eb, int_array) and
UnlockItemPackedDataArray ($0xd681b464, char_array, one state per id). Each id is in at most one list.
apply(): every owned variant whose state lacks a bit of 15 gets state | 15 (higher bits stay). Nothing is added or
moved: a variant in no list is left alone (the game decides where an id goes) and only counted as 'unlisted'.
Checked before it is returned: every other section keeps its bytes, the changed sections parse to the old ones with
exactly those states changed, and reading the result finds nothing left to raise.

Clothes (0.6.5): an owned garment whose id is listed at state 0 is hidden in the wardrobe too. Save Garage's pull request
#100 (Flailes, merged 3 Dec 2026): a player's 13 watches with a wardrobe row at state 0 did not show on a PS5 and did
after 0 -> 15 (the game then wrote 14, its "seen" state); the game itself writes 0 -> 15 when it hands out a garment
(the basketball reward); a game-written save never has an owned garment listed at 0; a PS5 kept 138 garments raised
0 -> 15. So apply() also raises every owned garment listed at exactly 0 to 15. Other states (1, 2, 14, 30, 31 ...) and
unlisted garments are left alone. Owned = a row under the character's wardrobe root (neon_goldcamo.owned_clothes);
garment = one this editor's wardrobe offers (neon_outfits.garment_catalog), never a piercing, a phone item or one of
the game's default pieces (SKIP_SLOTS).
Old saves edited before clothes_shown (2026-12-04) are where this matters: their added clothes stayed at 0."""
import json

import money
import neon_weapons as nw

M32 = 0xffffffff
OWNED = 15
CODE = '$0x7a47cb05'
K_IDS, K_STATES = '$0xc17a88eb', '$0xd681b464'
P_IDS = b'"%s":{"$content":"int_array","$data":[' % K_IDS.encode()
P_STATES = b'"%s":{"$content":"char_array","$data":[' % K_STATES.encode()
# Never raised: joaat('slotid_wardrobe_piercing'), joaat('slotid_wardrobe_phone'), and slot 20f5cbcb, whose 2 pieces a
# character (28b9713f, f31883a7) are owned at state 0 in 314 of the 330 saves on the owner's PC, game-written ones too:
# the game's own default pieces, kept at 0 (Save Garage's item catalogue does not list them as clothing).
SKIP_SLOTS = frozenset((0x5f8d7725, 0x6e6ba5fe, 0x20f5cbcb))


class VariantError(money.SaveError):
    pass


def _isint(x):
    return isinstance(x, int) and not isinstance(x, bool)


def _span(t, pat):
    """(start, end) of the inside of the one "$data":[ ... ] after pat in section t (a flat list of numbers)."""
    if t.count(pat) != 1:
        raise VariantError('layout')
    a = t.index(pat) + len(pat)
    z = t.index(b']', a)
    return a, z


def _lists(ents, secs):
    """{id: (section index, position, state)} over every unlock list. Raises VariantError('layout')."""
    found = {}
    for n, (e, t) in enumerate(zip(ents, secs)):
        has = (b'"%s"' % K_IDS.encode()) in t, (b'"%s"' % K_STATES.encode()) in t
        if not any(has):
            continue
        if not all(has):
            raise VariantError('layout')
        try:
            blk = json.loads(t)[CODE]['$0x%08x' % e[0]]
            ids, st = blk[K_IDS], blk[K_STATES]
        except (ValueError, KeyError, TypeError):
            raise VariantError('layout')
        if not (isinstance(ids, dict) and isinstance(st, dict)):
            raise VariantError('layout')
        if '$data' not in ids and '$data' not in st:             # an empty list is written with no "$data"
            continue
        ids, st = ids.get('$data'), st.get('$data')
        if not isinstance(ids, list) or not isinstance(st, list) or len(ids) != len(st):
            raise VariantError('layout')
        if not ids:
            continue
        # the text spans must hold exactly these numbers, so a state can be rewritten in place
        a, z = _span(t, P_STATES)
        toks = t[a:z].split(b',')
        if len(toks) != len(st):
            raise VariantError('layout')
        for i, (k, s) in enumerate(zip(ids, st)):
            if not (_isint(k) and _isint(s) and 0 <= s <= 255) or toks[i] != b'%d' % s:
                raise VariantError('layout')
            u = k & M32
            if u in found:
                raise VariantError('layout')
            found[u] = (n, i, s)
    return found


def _owned(b):
    """{variant kit: [character numbers that own it]}: a kit row of it under any gun of Lucia (0) or Jason (1)."""
    fins = set(nw.catalog()['fin_all'])
    out = {}
    for nth in (0, 1):
        try:
            _, secs, _, _, _, i = nw._inventory_txt(b)
            st = nw._Inv(secs[i], nth, strict=False)
            guns = st.guns()
        except (money.SaveError, ValueError, KeyError, IndexError, TypeError):
            continue
        for g in guns:
            for k in g['kits']:
                if k['item'] in fins:
                    out.setdefault(k['item'], [])
                    if nth not in out[k['item']]:
                        out[k['item']].append(nth)
    return out


_GARMENTS = []


def _garments():
    """The clothes this editor's wardrobe offers (both characters), less piercings and phone items (SKIP_SLOTS)."""
    if not _GARMENTS:
        import neon_outfits as no
        _GARMENTS.append(frozenset(g['item'] for nth in (0, 1) for g in no.garment_catalog(nth)
                                   if g['slot'] not in SKIP_SLOTS))
    return _GARMENTS[0]


def _owned_garments(b):
    """{garment: [character numbers that own it]}: a row of it under a character's wardrobe root (_garments only)."""
    import neon_goldcamo
    want, out = _garments(), {}
    for nth, items in sorted(neon_goldcamo.owned_clothes(b).items()):
        for k in sorted(items & want):
            out.setdefault(k, []).append(nth)
    return out


def _plan(b):
    """(loaded save, owned variants, {id: (section, position, old, new)} to raise, [unlisted variants], owned garments)."""
    ents, secs, gaps, head, tail = money._load(b)
    have = _owned(b)
    wear = _owned_garments(b)
    found = _lists(ents, secs) if have or wear else {}
    todo, unlisted = {}, []
    for k in sorted(have):
        if k not in found:
            unlisted.append(k)
            continue
        n, pos, old = found[k]
        if old | OWNED != old:
            todo[k] = (n, pos, old, old | OWNED)
    for k in sorted(wear):                      # 0.6.5: an owned garment listed at exactly 0 -> 15 (Save Garage #100)
        if k not in have and k in found and found[k][2] == 0:
            n, pos, _ = found[k]
            todo[k] = (n, pos, 0, OWNED)
    return (ents, secs, gaps, head, tail), have, todo, unlisted, wear


def read(b):
    """{'state': 'hidden' (owned variants or clothes the game hides) | 'shown' (none hidden) | 'none' (no variant owned,
    no garment hidden) | 'layout', 'owned': owned variants, 'hidden': hidden variants, 'unlisted': n, 'ids': [hex of the
    hidden variants], 'clothes': hidden garments (0.6.5), 'clothesIds': [hex of them]}"""
    try:
        _, have, todo, unlisted, _ = _plan(b)
    except money.SaveError:
        return {'state': 'layout', 'owned': 0, 'hidden': 0, 'unlisted': 0, 'ids': [], 'clothes': 0, 'clothesIds': []}
    var = [k for k in todo if k in have]
    cl = [k for k in todo if k not in have]
    st = 'hidden' if todo else 'none' if not have else 'shown'
    return {'state': st, 'owned': len(have), 'hidden': len(var), 'unlisted': len(unlisted),
            'ids': ['%08x' % k for k in var], 'clothes': len(cl), 'clothesIds': ['%08x' % k for k in cl]}


def apply(b):
    """b -> (new bytes, log). Raises VariantError('layout' | 'verify_failed'), writing nothing."""
    (ents, secs, gaps, head, tail), have, todo, unlisted, wear = _plan(b)
    if not todo:
        return b, []
    old = list(secs)
    per = {}
    for k, (n, pos, o, new) in todo.items():
        per.setdefault(n, []).append((pos, o, new))
    for n, edits in per.items():
        t = secs[n]
        a, z = _span(t, P_STATES)
        toks = t[a:z].split(b',')
        for pos, o, new in edits:
            if toks[pos] != b'%d' % o:
                raise VariantError('verify_failed')
            toks[pos] = b'%d' % new
        secs[n] = t[:a] + b','.join(toks) + t[z:]
    out = money._rebuild(head, [list(e) for e in ents], secs, gaps, tail)
    _verify(old, ents, out, per, todo)
    return out, [{'what': 'variants', 'id': '%08x' % k, 'from': o, 'to': new, 'who': have.get(k) or wear.get(k),
                  'kind': 'variant' if k in have else 'garment'} for k, (_, _, o, new) in sorted(todo.items())]


def _verify(old, ents, out, per, todo):
    try:
        ents2, secs2, _, _, _ = money._load(out)
        if [e[0] for e in ents2] != [e[0] for e in ents] or len(secs2) != len(old):
            raise VariantError('verify_failed')
        for i, (a, c) in enumerate(zip(old, secs2)):
            if i not in per and a != c:
                raise VariantError('verify_failed')
        for n, edits in per.items():
            exp = json.loads(old[n])
            data = exp[CODE]['$0x%08x' % ents[n][0]][K_STATES]['$data']
            for pos, o, new in edits:
                data[pos] = new
            if json.loads(secs2[n]) != exp:
                raise VariantError('verify_failed')
        _, _, todo2, _, _ = _plan(out)
        if todo2:
            raise VariantError('verify_failed')
    except VariantError:
        raise
    except (money.SaveError, ValueError, KeyError, IndexError, TypeError):
        raise VariantError('verify_failed')
