# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
"""YOUR HAIR BEFORE (2.2.0, Trial; the owner: "everything we equip has to work"; EVERY, 2026-12-23: the hair a save starts with could not
be picked again after a new one: look hair and story kits (ec0326d7, 49ac91c5, e88e29d4 ...) are no hair the barber sells, so the Barber
refused them, "isn't one this version offers", and a player who tried a new hair had no way back).

WHAT IS KEPT (snapshot): before a Prepare changes a character's hair, beard, brows, lashes or hair colour, on this PC (DATA/hair_before,
one file per PSN account, as own_looks and look_parts keep theirs), for that save slot and game (characters.game) and character:
  * of each look record the Barber reads (sgx164 barber._records: the base look and its copies, saved outfits left out) the number of its
    kits and, for every kit the Barber calls hair (style, colour, beard, beard colour, shade, brows, lashes, other colour), its place in
    the list and its text, byte for byte;
  * of each barber place of the wardrobe (hairstyle, hair colour, beard, beard colour) the one row there, every column's token and its
    Items entry (the copy sgx164 barber.style_row makes for the hairstyle row), or that there was none;
  * what the Barber read as worn (barber_shop.read 'current').
WHAT PUT BACK WRITES (put): exactly that, nothing else: in each of those records the hair kits of now come out and the kept ones go in at
their old places (the record's other kits stay as they are, in their order); each kept row is written back in its place, a row the save had
not then comes out, a row it had and has not now goes in again with its own tokens. Read back: the records' hair and the rows are byte for
byte the kept ones, every other section and the other character as they were. When the records are not the same any more (another look,
a record more or less: the kits besides the hair are not as many as then) or a row can't be put back in its place: HairBeforeError
('changed'), nothing written (the words: bring the own look back first, then pick the hair before).
No colour: a save that had no hair colour kit gets none again (the colour a look of another character brought comes out). Never an
invented record: only bytes this save had."""
import json
import os
import time
from pathlib import Path

from game_face import SECOND_KITS                      # 2.2.0: the further kits of a hairstyle (the Dutch Braids' headband) are hair too

HAIR = ('style', 'colour', 'beard', 'beardColour', 'shade', 'brows', 'lashes', 'otherColour')
WHO = ('lucia', 'jason')


class HairBeforeError(Exception):
    def __init__(self, code, who=None, detail=None):
        super().__init__(code)
        self.code, self.who, self.detail = code, who, detail


# ---------------------------------------------------------------- reading
def _texts(BB, b):
    s = BB.fl.Save(b)
    return s, s.text(BB.LOOKS), s.text(BB.money.SEC_INV)


def _records(BB, t, who):
    """{record hex: {'n': kits, 'hair': [[index, kit text]]}} of the records the Barber reads; HairBeforeError('layout') on an odd one."""
    out = {}
    for r in BB._records(t, who):
        if r['slot'] is None:
            continue
        if r['odd']:
            raise HairBeforeError('layout', who, 'record %08x' % r['slot'])
        hair = sorted({i for k, ix in r['by'].items() if k in HAIR for i in ix} | {i for i, k in enumerate(r['kits']) if k and '%08x' % k[0] in SECOND_KITS})
        out['%08x' % r['slot']] = {'n': len(r['kits']), 'hair': [[i, t[r['kits'][i][2][0]:r['kits'][i][2][1]].decode()] for i in hair]}
    return out


def row_copy(BB, t, who, slot):
    """The copy of the one row at a barber place (as sgx164 barber.style_row makes it for the hairstyle row), None when there is none;
    HairBeforeError('rows') for several, one with rows under it, or a layout that can't be read."""
    try:
        top, invs = BB.guns._inventories(t)
        st = BB._state(invs, who)
    except (BB.fl.FeatureError, KeyError, ValueError, IndexError, TypeError) as e:
        raise HairBeforeError('rows', who, 'layout') from e
    rows = BB._rows(st, slot)
    if not rows:
        return None
    if len(rows) > 1 or st.kids.get(rows[0]['guid']):
        raise HairBeforeError('rows', who, 'several' if len(rows) > 1 else 'kids')
    r = rows[0]
    mem, cols = BB._inv_spans(t, who)
    toks = [BB.items._array_tokens(t, cvs) for _, cvs, _ in cols]
    n = len(toks[0])
    its = BB.items._array_tokens(t, next(vs for k, vs, _ in mem if k == BB.money.K_ITEMS))
    at = [i for i, x in enumerate(its) if int(x) == (r['pos'] << 4) | 1]
    if any(len(x) != n for x in toks) or not 0 <= r['pos'] < n or len(at) != 1:
        raise HairBeforeError('rows', who, 'layout')
    return {'pos': r['pos'], 'row': [x[r['pos']].decode() for x in toks], 'at': at[0], 'entry': its[at[0]].decode(), 'n': n,
            'items': len(its), 'item': '%08x' % r['item'], 'guid': str(r['guid'])}


def snapshot(BB, b, who):
    """What makes the character's hair now (module text, WHAT IS KEPT)."""
    import barber_shop
    s, t, it = _texts(BB, b)
    rows = {kind: row_copy(BB, it, who, BB.SLOT[kind]) for kind in BB.KINDS[who] if kind in BB.SLOT}
    c = next((x for x in barber_shop.read(BB, b)['characters'] if x['key'] == who), {})
    import characters
    look = next((x.get('now') for x in characters.read(b) if x['inv'] == WHO.index(who)), None)
    cur = c.get('current') or {}
    offered = BB.BY_ID[who]
    sold = all(k not in offered or v.get('id') in offered[k] or v.get('shop') in offered[k] for k, v in cur.items())
    return {'records': _records(BB, t, who), 'rows': rows, 'current': {k: v.get('id') for k, v in cur.items()},
            'names': {k: v.get('name') for k, v in cur.items()}, 'look': look, 'sold': sold}


def worth(old, new):
    """2026-12-23 WHICH HAIR IS KEPT: whether `new` (the hair a Prepare changes now) takes the place of the kept `old`. Not when the kept
    one holds hair the Barber does not sell (the save's own start: look hair, a story kit) and the new one is only what the Barber offers,
    on the same look: that one can be picked from the Barber any time, the old one never again."""
    if not old:
        return True
    return not (old.get('sold') is False and new.get('sold') is True and old.get('look') == new.get('look'))


# ---------------------------------------------------------------- the copy on this PC
def _file(folder, account):
    return Path(folder) / ('%s.json' % (''.join(ch for ch in str(account or 'none') if ch.isalnum()) or 'none'))


def _read(folder, account):
    try:
        d = json.loads(_file(folder, account).read_text('utf-8'))
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def kept(folder, account, slot, game, who):
    """The kept snapshot of this slot, game and character, or None."""
    x = ((_read(folder, account).get(slot) or {}).get(game) or {}).get(who)
    return x if isinstance(x, dict) and isinstance(x.get('records'), dict) and isinstance(x.get('rows'), dict) else None


def keep(folder, account, slot, game, who, snap):
    """Write the snapshot (one file per account, a new file that takes the old one's place) and read it back; OSError when that did not
    work: then the hair does not change in this Prepare (app.py)."""
    d = _read(folder, account)
    d.setdefault(slot, {}).setdefault(game, {})[who] = dict(snap, at=int(time.time()))
    p = _file(folder, account)
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix('.tmp')
    tmp.write_text(json.dumps(d, sort_keys=True), 'utf-8')
    os.replace(tmp, p)
    back = kept(folder, account, slot, game, who)
    if not back or {k: back[k] for k in snap} != json.loads(json.dumps(snap)):
        raise OSError('the hair kept does not read back')


def offer(snap, now):
    """The page's card {'current': {kind: id}, 'names': {kind: name}} when the kept hair is not what the character wears now, else None."""
    if not snap or snap.get('current') == now:
        return None
    return {'current': dict(snap.get('current') or {}), 'names': dict(snap.get('names') or {})}


# ---------------------------------------------------------------- the writer
def _put_records(BB, t, who, want):
    now = _records(BB, t, who)
    if set(now) != set(want):
        raise HairBeforeError('changed', who, 'records')
    spans = {('%08x' % r['slot']): r for r in BB._records(t, who) if r['slot'] is not None}
    cuts = []
    for sl, w in want.items():
        r, cur = spans[sl], now[sl]
        if cur['hair'] == w['hair']:
            continue
        hair_now = {i for i, _ in cur['hair']}
        rest = [t[k[2][0]:k[2][1]] for i, k in enumerate(r['kits']) if i not in hair_now]
        # the kept hair at its old places; the record's other kits as they are now, in their order (a tattoo or a shop piece put on since
        # stays): only where every old place still is in the list
        out, at = [], dict((i, x.encode()) for i, x in w['hair'])
        total = len(rest) + len(at)
        it = iter(rest)
        late = [at[i] for i in sorted(at) if i >= total]   # (a save in the game took kits out of the record: these go at its end, in their order)
        for i in range(total - len(late)):
            out.append(at[i] if i in at else next(it))
        out += late
        a, z = r['at']
        cuts.append((a, z, b'[' + b','.join(out) + b']'))
    for a, z, new in sorted(cuts, reverse=True):
        t = t[:a] + new + t[z:]
    return t


def _put_row(BB, t, who, slot, want):
    """The inventory text with the barber place `slot` as `want` (a row copy or None)."""
    items, money, guns = BB.items, BB.money, BB.guns
    cur = row_copy(BB, t, who, slot)
    if cur == want:
        return t
    mem, cols = BB._inv_spans(t, who)
    toks = [items._array_tokens(t, cvs) for _, cvs, _ in cols]
    if want is None:                                      # a row the save had not then: out (items.py's Remove, as barber.cut_style)
        top, invs = guns._inventories(t)
        return items._remove_edit(t, guns.NTH[who], invs[guns.NTH[who]], [cur['pos']])
    if cur is not None:                                   # the same place, in place: every column's token and the Items entry as then
        if (cur['pos'], cur['at']) != (want['pos'], want['at']) or len(cols) != len(want['row']):
            raise HairBeforeError('changed', who, 'row %08x' % slot)
        for (ck, cvs, _), old, tok in reversed(list(zip(cols, toks, want['row']))):
            new = list(old)
            new[want['pos']] = tok.encode()
            t = items._rewrite_array(t, cvs, new)
        mem, _ = BB._inv_spans(t, who)
        ivs = next(vs for k, vs, _ in mem if k == money.K_ITEMS)
        its = items._array_tokens(t, ivs)
        if its[want['at']].decode() != want['entry']:
            its = list(its)
            its[want['at']] = want['entry'].encode()
            t = items._rewrite_array(t, ivs, its)
        return t
    # a row the save had then and has not now: back in its place (barber.put_style's way, for this place)
    copy = dict(want)
    ivs = next(vs for k, vs, _ in mem if k == money.K_ITEMS)
    its = items._array_tokens(t, ivs)
    pos = copy['pos']
    if len(cols) != len(copy['row']) or any(len(x) != len(toks[0]) for x in toks) or not pos <= len(toks[0]) or not copy['at'] <= len(its):
        raise HairBeforeError('changed', who, 'row %08x' % slot)
    new_its = [b'%d' % (((int(x) >> 4) + 1) << 4 | 1) if int(x) & 0xf == 1 and int(x) >> 4 >= pos else x for x in its]
    new_its.insert(copy['at'], copy['entry'].encode())
    for (ck, cvs, _), old, tok in reversed(list(zip(cols, toks, copy['row']))):
        t = items._rewrite_array(t, cvs, old[:pos] + [tok.encode()] + old[pos:])
    mem2, _ = BB._inv_spans(t, who)
    return items._rewrite_array(t, next(vs for k, vs, _ in mem2 if k == money.K_ITEMS), new_its)


def _row_bytes(c):
    """What of a row copy is the row itself (its tokens, Items entry, item and guid), not how many other rows the inventory has."""
    return None if c is None else {k: c[k] for k in ('row', 'entry', 'item', 'guid', 'pos')}


def put(BB, b, snap, who):
    """(new bytes, log) with the character's hair as in snap (module text, WHAT PUT BACK WRITES); b itself when it is so already.
    HairBeforeError('changed' | 'rows' | 'layout' | 'verify_failed'), nothing written."""
    s, t0, it0 = _texts(BB, b)
    import characters
    now = next((x.get('now') for x in characters.read(b) if x['inv'] == WHO.index(who)), None)
    if 'look' in snap and now != snap['look']:            # another face on now than then: its hair is not the one kept
        raise HairBeforeError('changed', who, 'look %s, then %s' % (now, snap['look']))
    try:
        t = _put_records(BB, t0, who, snap['records'])
        it = it0
        kinds = [k for k in BB.KINDS[who] if k in BB.SLOT and k in snap['rows']]
        # the rows the save had not then, and those that moved (another place in the list now), come out first; then those in place get
        # their old tokens; then the kept ones that are not there go back at their old places, the first place first
        moved = lambda c, w: c is not None and w is not None and (c['pos'], c['at']) != (w['pos'], w['at'])   # noqa: E731
        for kind in kinds:
            want, cur = snap['rows'][kind], row_copy(BB, it, who, BB.SLOT[kind])
            if cur is not None and (want is None or moved(cur, want)):
                it = _put_row(BB, it, who, BB.SLOT[kind], None)
        for kind in kinds:
            want, cur = snap['rows'][kind], row_copy(BB, it, who, BB.SLOT[kind])
            if want is not None and cur is not None:
                it = _put_row(BB, it, who, BB.SLOT[kind], want)
        for kind in sorted(kinds, key=lambda k: (snap['rows'][k] or {}).get('pos', -1)):
            want, cur = snap['rows'][kind], row_copy(BB, it, who, BB.SLOT[kind])
            if want is not None and cur is None:
                it = _put_row(BB, it, who, BB.SLOT[kind], want)
    except (BB.fl.FeatureError, KeyError, ValueError, IndexError, TypeError) as e:
        raise HairBeforeError('changed', who, str(e)) from e
    if t == t0 and it == it0:
        return b, []
    if t != t0:
        s.set_text(BB.LOOKS, t)
    if it != it0:
        s.set_text(BB.money.SEC_INV, it)
    out = s.build()
    # read back: the hair byte for byte as kept, every other section and the other character as they were
    got = snapshot(BB, out, who)
    if {k: [x for _, x in v['hair']] for k, v in got['records'].items()} != {k: [x for _, x in v['hair']] for k, v in snap['records'].items()} \
            or {k: _row_bytes(got['rows'].get(k)) for k in snap['rows']} != {k: _row_bytes(v) for k, v in snap['rows'].items()}:
        raise HairBeforeError('verify_failed', who)
    s0, s2 = BB.fl.Save(b), BB.fl.Save(out)
    keep_ = {s0.index(BB.LOOKS), s0.index(BB.money.SEC_INV)}
    if len(s0.secs) != len(s2.secs) or any(x != y for i, (x, y) in enumerate(zip(s0.secs, s2.secs)) if i not in keep_):
        raise HairBeforeError('verify_failed', who, 'sections')
    other = WHO[1 - WHO.index(who)]
    if _records(BB, s0.text(BB.LOOKS), other) != _records(BB, s2.text(BB.LOOKS), other) \
            or BB.guns._inventories(s0.text(BB.money.SEC_INV))[1][BB.guns.NTH[other]] != BB.guns._inventories(it)[1][BB.guns.NTH[other]]:
        raise HairBeforeError('verify_failed', who, 'the other character')
    return out, [{'who': who, 'kind': 'before', 'from': snap.get('current'), 'names': snap.get('names')}]
