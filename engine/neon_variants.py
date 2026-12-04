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
exactly those states changed, and reading the result finds nothing left to raise."""
import json

import money
import neon_weapons as nw

M32 = 0xffffffff
OWNED = 15
CODE = '$0x7a47cb05'
K_IDS, K_STATES = '$0xc17a88eb', '$0xd681b464'
P_IDS = b'"%s":{"$content":"int_array","$data":[' % K_IDS.encode()
P_STATES = b'"%s":{"$content":"char_array","$data":[' % K_STATES.encode()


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


def _plan(b):
    ents, secs, gaps, head, tail = money._load(b)
    have = _owned(b)
    found = _lists(ents, secs) if have else {}
    todo, unlisted = {}, []
    for k in sorted(have):
        if k not in found:
            unlisted.append(k)
            continue
        n, pos, old = found[k]
        if old | OWNED != old:
            todo[k] = (n, pos, old, old | OWNED)
    return (ents, secs, gaps, head, tail), have, todo, unlisted


def read(b):
    """{'state': 'hidden' (owned variants the game hides) | 'shown' (none hidden) | 'none' (no variant owned) |
    'layout', 'owned': n, 'hidden': n, 'unlisted': n, 'ids': [hex of the hidden ones]}"""
    try:
        _, have, todo, unlisted = _plan(b)
    except money.SaveError:
        return {'state': 'layout', 'owned': 0, 'hidden': 0, 'unlisted': 0, 'ids': []}
    st = 'none' if not have else 'hidden' if todo else 'shown'
    return {'state': st, 'owned': len(have), 'hidden': len(todo), 'unlisted': len(unlisted),
            'ids': ['%08x' % k for k in todo]}


def apply(b):
    """b -> (new bytes, log). Raises VariantError('layout' | 'verify_failed'), writing nothing."""
    (ents, secs, gaps, head, tail), have, todo, unlisted = _plan(b)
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
    return out, [{'what': 'variants', 'id': '%08x' % k, 'from': o, 'to': new, 'who': have[k]}
                 for k, (_, _, o, new) in sorted(todo.items())]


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
        _, _, todo2, _ = _plan(out)
        if todo2:
            raise VariantError('verify_failed')
    except VariantError:
        raise
    except (money.SaveError, ValueError, KeyError, IndexError, TypeError):
        raise VariantError('verify_failed')
