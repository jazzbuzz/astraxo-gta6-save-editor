# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these lines and every other credit in this file.
"""Shop cosmetics (2.2.0, Trial; the owner: "Do we also have teeth ... To change their teeth, you know?", "literally everything we can do
on the faces", "whatever we put on has to stick"). Astra XO by JazzBuzz, GPL-3.0.

The game's own shop pieces of the face and hands, put on and taken off the way the game writes them: grillz ('teeth'), nail polish
('nails'), toenail polish ('toenails'), make-up ('makeup') and face piercings ('piercings'). The facts and their proof are in
cosmetics_data.py (559 real saves of this PC, read only, 2026-12-22). Uses Save Garage's readers and writers (engine/sgx, engine/sgx164,
by NotHGM, GPL-3.0, unchanged): barber._state, charlooks._slots/records, items._Plan/_layout/_edit/_verify, items._array_tokens.

HOW THE GAME HOLDS ONE (every kind the same way)
  * one row per piece the character owns, in the main list (1) under the wardrobe, at the kind's wardrobe place, quantity 1; its
    EquippedFlags is True for the worn one, False for the others (at most one row of a place is flagged in any save; piercings too,
    though several are worn: the flag is the last one put on);
  * the piece's kits, each with its state, in the look records: always in the base look 3db5f65a, and in each other look record that is a
    copy of the base look (the same kits apart from this kind): of 296 such records with a worn piece none lacked it, while records with
    other kits (a look the game keeps from earlier) hold it or not (both seen often). The game adds a piece at the end of the list
    (a grill sits before the tattoos bought after it). Never in the worn outfit record 9d26590d, never a drawing record.
  * taken off in the game: the row stays, False, and the kits are gone from the base look (and its copies); older records keep theirs.
WHAT IS WRITTEN HERE: exactly that. A piece put on: its row flagged (a new row when it is not owned, items.py's writer), the other rows
of its place not flagged; in the base look and its copies the worn piece of the same kind (for piercings: of the same part of the face)
comes out and the new kits go at the end. Taken off: its row stays, not flagged, its kits come out of the base look and its copies.
What is worn already, or not worn, is left as it is: the same choice again changes nothing. All or nothing; the looks section parses to
the old one with exactly the planned kits, the inventory to the old one with exactly the planned flags and rows, every other section is
byte for byte the same, and the save reads back with the choice.

OVER A CHARACTER SWAP (real saves and the look writer, 2026-12-22): a look of another character keeps the player's grill and nail polish
in the look records (as the working look saves keep her own teeth and nails: charlooks WHAT A WORKING SAVE HOLDS), so they stay on over
a swap and a second swap. MAKE-UP DOES NOT (2026-12-23, the owner's PS5: game_face.py): it belongs to the face. Until then it stayed on
too, and every person looked like Lucia in Sultry Grunge. It goes out when another face goes on and comes back with the own look; one
picked for the person goes on that person, after the look (but Sultry Grunge, which draws Lucia's own brows: 'look_face'). A look takes
the shop face piercings out (charlooks THE PLAYER'S SHOP PIERCINGS, GitHub #400), so piercings are not put on another character's face
here either ('look_face'). Back to the own look, the copy kept on this PC comes back as it was before the swap: carry() then puts the
grill and polish the save wore before that Prepare on it again, so what was put on during the swap comes back with the own look.
Not tried on a PS5 yet: a Trial."""
import copy
import json
import re

import cosmetics_data as D
from sgx import featurelib as fl
from sgx import gamenames as GN
from sgx import guns
from sgx import charlooksdata as CLD
from sgx import items
from sgx import money as SM
from sgx import player as P
from sgx164 import barber as BB
from sgx164 import charlooks as CL

WHO = ('lucia', 'jason')
KINDS = ('teeth', 'nails', 'toenails', 'makeup', 'piercings')
ONE = ('teeth', 'nails', 'toenails', 'makeup')       # one worn at a time; piercings: one per part of the face
SLOT = {'teeth': 0x6c67c3c3, 'nails': 0x908ce235, 'toenails': 0x6d815602, 'makeup': 0xd1845892, 'piercings': 0x5f8d7725}
CAT_KIND = {'grillz': 'teeth', 'nail_polish': 'nails', 'toenail_polish': 'toenails', 'makeup': 'makeup', 'piercing': 'piercings'}
BASE_REC = 0x3db5f65a
LOOK_RECS = (0x3db5f65a, 0x2750d0b2, 0x13cbed55, 0xa714bf1a)
CARRY = ('teeth', 'nails')                           # what carry() brings back with the own look
HEX8 = re.compile(r'^[0-9a-f]{8}$')
LOOKS = CL.LOOKS


class CosmeticsError(Exception):
    """code (cosmetics_<code> on the page), and who, kind, piece where it is about one."""

    def __init__(self, code, who=None, kind=None, piece=None, detail=None):
        super().__init__(code)
        self.code, self.who, self.kind, self.piece, self.detail = code, who, kind, piece, detail


# ---------------------------------------------------------------- the offer
def _rows_of_catalogue():
    """{item: catalogue row} of the five kinds (Save Garage's itemcatalog, read as items.py reads it)."""
    return {e['id']: e for e in items.ITEMS.values() if e.get('k') in CAT_KIND}


def _model(i):
    import hashdb_save as H
    return (H.ITEMS.get(i) or ('',))[0]


def _zone(i):
    m = re.match(r'garment_s01_piercinginv([a-z]+)_', _model(i))
    if not m:
        return None
    return next((z for p, z in D.PIERCING_ZONE if m.group(1).startswith(p)), None)


def _body(i, e):
    """Whose piece: the model's body (_fr1_ Lucia, _mr1_ Jason) where the game's name has one, else the catalogue's."""
    m = re.search(r'_(fr1|mr1)_', _model(i))
    if m:
        return 'lucia' if m.group(1) == 'fr1' else 'jason'
    return {'L': 'lucia', 'J': 'jason'}.get(e.get('c'))


def _colour(name, kind):
    if kind not in ('nails', 'toenails') or not name:
        return None
    n = name.lower()
    return next((c for w, c in D.COLOUR_WORDS if w in n), None)


def _group(i, kind):
    if kind == 'piercings':
        return _zone(i)
    if kind in ('nails', 'toenails'):
        m = _model(i)
        return 'short' if '_short' in m else 'medium' if '_medium' in m else None
    return None


def _wears(i, kind, e):
    """(kits [(kit, state)], why) of one piece: what the game writes for it, or why it is not offered."""
    if kind == 'teeth':
        if i in D.TEETH_STATE:
            return [(i, D.TEETH_STATE[i])], None
        return None, 'state_unknown'
    if kind == 'nails':
        return [(i, D.BASE)], None
    if kind == 'toenails':
        return None, 'never_worn'
    if kind == 'makeup':
        if i in D.MAKEUP_WORN:
            return [(k, D.BASE) for k in D.MAKEUP_WORN[i]], None
        return None, 'worn_piece_unknown'
    if e.get('l') != 1:
        return None, 'with_clothes'                  # an earring of the wardrobe list: worn with the clothes (the Ears box)
    if _zone(i) is None:
        return None, 'place_unknown'
    return [(i, D.BASE)], None


_OFFER = {}


def offer():
    """{who: [row]} (CONTRACTS.md C2) with the private keys '_kits' and '_zone'; built once."""
    if _OFFER:
        return _OFFER
    out = {w: [] for w in WHO}
    for i, e in sorted(_rows_of_catalogue().items()):
        kind = CAT_KIND[e['k']]
        who = _body(i, e)
        if who not in WHO:
            continue
        name = GN.text(i)
        kits, why = _wears(i, kind, e)
        if not name:
            kits, why = None, why or 'no_name'
        seen = 'worn' if i in D.SEEN_WORN else 'owned' if i in D.SEEN_OWNED else ''
        out[who].append({'id': i, 'kind': kind, 'name': name or None, 'group': _group(i, kind), 'colour': _colour(name, kind),
                         'seen': seen, 'ok': kits is not None, 'why': why, '_kits': kits, '_zone': _zone(i) if kind == 'piercings' else None})
    order = {k: n for n, k in enumerate(KINDS)}
    for w in WHO:
        out[w].sort(key=lambda r: (order[r['kind']], r['seen'] != 'worn', r['name'] or '~', r['id']))
    _OFFER.update(out)
    return _OFFER


def _by():
    return {w: {r['id']: r for r in offer()[w]} for w in WHO}


def _kind_kits(who, kind):
    """{kit: item} of every piece of this kind the game is known to write for the character."""
    return {k: r['id'] for r in offer()[who] if r['kind'] == kind and r['ok'] for k, _ in r['_kits']}


def public(r):
    return {k: v for k, v in r.items() if not k.startswith('_')}


# ---------------------------------------------------------------- reading
def _texts(b):
    try:
        s = fl.Save(b)
        return s, s.text(LOOKS), s.text(SM.SEC_INV)
    except Exception as e:
        raise CosmeticsError('layout', detail='section') from e


def _char(t, invs, who):
    """{'st', 'rows': {kind: [main-list row with 'eq']}, 'worn4': {kind: a wardrobe-list row of the place is flagged (an earring worn with the
    clothes)}, 'recs': {slot: (span, kits)}, 'heads': [slot], 'face': True when another character's face is on} of one character, or
    CosmeticsError('layout')."""
    try:
        st = BB._state(invs, who)
        recs = CL._slots(t, who)
        heads = [sl for sl, _, _ in CL.records(t, who)]
    except (fl.FeatureError, KeyError, IndexError, TypeError, ValueError) as e:
        raise CosmeticsError('layout', who=who, detail=str(e)) from e
    if BASE_REC not in recs or recs[BASE_REC][1] is None:
        raise CosmeticsError('layout', who=who, detail='base look')
    inv = invs[guns.NTH[who]]
    flags = {li: items._column((inv.get(L) or {}).get(items.F)) for li, L in enumerate(guns.LISTS, 1)}
    rows, worn4 = {}, {}
    for r in st.view['rows']:
        kind = next((k for k, s in SLOT.items() if s == r['slot']), None)
        if not kind or r['parent_guid'] != st.wardrobe:
            continue
        eq = bool(flags[r['list']][r['pos']]) if r['pos'] < len(flags[r['list']]) else False
        if r['list'] == 1:
            rows.setdefault(kind, []).append(dict(r, eq=eq))
        elif eq:
            worn4[kind] = True
    try:
        face = any(x['slot'] == BASE_REC and x['by'].get('lookHead') for x in BB._records(t, who))
    except (fl.FeatureError, KeyError, IndexError, TypeError, ValueError):
        face = False
    return {'st': st, 'rows': rows, 'worn4': worn4, 'recs': recs, 'heads': heads, 'face': face}


def _worn(c, who, kind):
    """The items of this kind the base look wears: all of their kits in it with their states."""
    return [r['id'] for r in offer()[who] if r['kind'] == kind and r['ok'] and _all_in(r, c)]


def _all_in(r, c):
    kits = c['recs'][BASE_REC][1]
    have, ids = set(kits), {k for k, _ in kits}
    return bool(r['_kits']) and all(tuple(k) in have or k[0] in D.ANY_STATE and k[0] in ids for k in r['_kits'])


def _on_theirs(c, r):
    """2026-12-23 THEIRS: a piece of the other character (r['_theirs']) whose kits are all in this character's base look."""
    if not r.get('_theirs') or not r.get('_kits'):
        return False
    return _all_in(r, c)


def _theirs(c, who):
    """2026-12-23 THEIRS (a player had Lucia's piercing on Jason, from another tool, and no way to take it off but Save Garage's 'remove
    all'): {id: {'owned', 'worn'}} of the other character's pieces worn here: all of their kits in the base look, or their row flagged in
    this inventory. Shown to be taken off, never offered to put on."""
    other = WHO[1 - WHO.index(who)]
    out = {}
    flagged = {'%08x' % x['item'] for rs in c['rows'].values() for x in rs if x['eq']}
    owned = {'%08x' % x['item'] for rs in c['rows'].values() for x in rs}
    for r in offer()[other]:
        if not r['ok']:
            continue
        on = _all_in(r, c) or r['id'] in flagged
        if on:
            out[r['id']] = {'owned': r['id'] in owned, 'worn': True, 'theirs': True}
    return out


def _blocked(c, who, have):
    """2026-12-23 (CODES-2: vehicles/save02 Lucia wears make-up 6f7e211c, Subtle Natural, whose kits no list knows): {kind: {'id', 'name',
    'why': 'worn_unknown'}} of the kinds no new piece can go on now, said BEFORE Prepare (_plan refuses the same, worn_unknown). Only
    make-up has this rule. A make-up of the other character worn here (have[id]['theirs']) blocks too, with why 'theirs': taken off in the
    same Prepare ('off'), a new one can go on."""
    out = {}
    for kind in ('makeup',):
        for x in c['rows'].get(kind, []):
            i = '%08x' % x['item']
            if x['eq'] and not (_by()[who].get(i) or {}).get('ok'):
                r = _by()[who].get(i) or next((_by()[w].get(i) for w in WHO if _by()[w].get(i)), None) or {}
                out[kind] = {'id': i, 'name': r.get('name') or GN.text(i) or None, 'why': 'theirs' if (have.get(i) or {}).get('theirs') else 'worn_unknown'}
                break
    return out


def read(b):
    """{'characters': {who: {'problem': None | code, 'have': {id: {'owned', 'worn', 'theirs'?}}}}}; 'theirs': True for a piece of the other
    character worn here (_theirs), which only 'off' takes."""
    s, t, it = _texts(b)
    try:
        _, invs = guns._inventories(it)
    except Exception:
        return {'characters': {w: {'problem': 'layout', 'have': {}} for w in WHO}}
    out = {}
    for who in WHO:
        try:
            c = _char(t, invs, who)
        except CosmeticsError as e:
            out[who] = {'problem': e.code, 'have': {}}
            continue
        have = {}
        for kind in KINDS:
            for r in c['rows'].get(kind, []):
                have.setdefault('%08x' % r['item'], {'owned': True, 'worn': False})
            for i in _worn(c, who, kind):
                have.setdefault(i, {'owned': False, 'worn': False})['worn'] = True
        for i, v in _theirs(c, who).items():
            have[i] = dict(have.get(i) or {}, **v)       # (review 2026-12-23: its row may be here too, setdefault left it 'not worn' then)
        out[who] = {'problem': None, 'have': have, 'face': c['face'], 'blocked': _blocked(c, who, have)}
    return {'characters': out}


def view(b):
    """/api/cosmetics: {'offer': {who: [row]}, 'characters': {who: {'problem', 'have'}}} (CONTRACTS.md C2)."""
    r = read(b)
    by = _by()
    return {'offer': {w: [public(x) for x in offer()[w]] for w in WHO},
            'characters': {w: {'problem': v['problem'], 'have': v['have'], 'blocked': v.get('blocked') or {}} for w, v in r['characters'].items()},
            # 2026-12-23 THEIRS: the rows of the other character's pieces worn here (have[id]['theirs']): shown as worn, "Take off" only
            'theirs': {w: [public(by[WHO[1 - WHO.index(w)]][i]) for i, h in v['have'].items() if h.get('theirs')] for w, v in r['characters'].items()}}


# ---------------------------------------------------------------- the choice
def _choice(choice):
    """{who: (on [row], off [row])}; bad_request, not_offered, two_of_kind."""
    if not isinstance(choice, dict) or any(w not in WHO for w in choice):
        raise CosmeticsError('bad_request')
    by, out = _by(), {}
    for who, c in choice.items():
        if c is None:
            continue
        if not isinstance(c, dict) or set(c) - {'on', 'off'}:
            raise CosmeticsError('bad_request', who=who)
        on, off = c.get('on') or [], c.get('off') or []
        if not isinstance(on, list) or not isinstance(off, list) or len(on) + len(off) > 40:
            raise CosmeticsError('bad_request', who=who)
        rows = []
        for x in on + off:
            if not isinstance(x, str) or not HEX8.match(x.lower()):
                raise CosmeticsError('bad_request', who=who)
            r = by[who].get(x.lower())
            other = next((w for w in WHO if w != who and x.lower() in by[w]), None)
            if r is None and other and len(rows) >= len(on) and by[other][x.lower()]['ok']:
                r = dict(by[other][x.lower()], _theirs=other)   # 2026-12-23 THEIRS: the other character's piece worn here, only to take off
            if r is None:
                raise CosmeticsError('not_offered', who=who, piece=x.lower(), detail=other and 'theirs')
            if not r['ok']:
                raise CosmeticsError('not_offered', who=who, kind=r['kind'], piece=r['id'], detail=r['why'])
            rows.append(r)
        ons, offs = rows[:len(on)], rows[len(on):]
        ids = [r['id'] for r in rows]
        if len(set(ids)) != len(ids):
            raise CosmeticsError('bad_request', who=who, piece=next(i for i in ids if ids.count(i) > 1))
        seen = set()
        for r in ons:
            key = (r['kind'], r['_zone']) if r['kind'] == 'piercings' else r['kind']
            if key in seen:
                raise CosmeticsError('two_of_kind', who=who, kind=r['kind'], piece=r['id'])
            seen.add(key)
        if ons or offs:
            out[who] = (ons, offs)
    return out


# ---------------------------------------------------------------- planning
def _without(kits, kind_kits):
    return [k for k in kits if k[0] not in kind_kits]


def _copies(c, kind_kits):
    """The other look records (with a head) that are a copy of the base look apart from these kits (module docstring)."""
    base = sorted(_without(c['recs'][BASE_REC][1], kind_kits))
    return [sl for sl in LOOK_RECS if sl != BASE_REC and sl in c['heads'] and sl in c['recs'] and c['recs'][sl][1] is not None
            and sorted(_without(c['recs'][sl][1], kind_kits)) == base]


def _plan(c, who, ons, offs):
    """({record: new kits}, {row pos: new flag}, [new rows (slot, item)]) for one character."""
    recs = {sl: list(v[1]) for sl, v in c['recs'].items() if v[1] is not None}
    flags, adds = {}, []
    by_kind = {}
    for r in ons:
        by_kind.setdefault(r['kind'], ([], []))[0].append(r)
    for r in offs:
        by_kind.setdefault(r['kind'], ([], []))[1].append(r)
    for kind, (kon, koff) in by_kind.items():
        kk = _kind_kits(who, kind)
        targets = [BASE_REC] + _copies(c, kk)
        worn = _worn(c, who, kind)
        rows = c['rows'].get(kind, [])
        unknown = [x for x in rows if x['eq'] and not (_by()[who].get('%08x' % x['item']) or {}).get('ok')
                   and '%08x' % x['item'] not in {r['id'] for r in koff}]     # (THEIRS: a piece of the other character taken off now is known)
        if kind == 'makeup' and unknown and (kon or koff):                      # what that one wears is not known: it could stay on
            # 2026-12-23: the piece named is the one picked (Fix it for me leaves it out), the worn one goes as detail (its kits are not known,
            # so it can't be taken off here: never guessed)
            raise CosmeticsError('worn_unknown', who=who, kind=kind, piece=(kon or koff)[0]['id'], detail='%08x' % unknown[0]['item'])
        if kind == 'piercings' and kon and c['face']:
            raise CosmeticsError('look_face', who=who, kind=kind, piece=kon[0]['id'])
        own = next((r['id'] for r in kon if r['id'] in D.OWN_FACE), None)
        if own and c['face']:                                                   # 2.2.0: it would draw Lucia's face over the person's
            raise CosmeticsError('look_face', who=who, kind=kind, piece=own)
        go, put = set(), []
        # 2026-12-22: in no save is a face piercing's row flagged while an earring of the place is flagged (130 saves): beside one the new
        # piercing is worn with its row not flagged, as the game holds most piercings it wears
        flag = not (kind == 'piercings' and c['worn4'].get(kind))
        first, last = len(adds), None
        for r in kon:
            if _done(c, who, r):
                continue                                                        # worn already: nothing changes
            last = None
            if kind == 'piercings':
                go |= {k for i in worn if _by()[who][i]['_zone'] == r['_zone'] and i != r['id'] for k, _ in _by()[who][i]['_kits']}
            else:
                go |= {k for i in worn if i != r['id'] for k, _ in _by()[who][i]['_kits']}
            have = dict(c['recs'][BASE_REC][1])
            odd = next((k for k, st_ in r['_kits'] if k in have and have[k] != st_ and k not in go and k not in D.ANY_STATE), None)
            if odd:                                                             # the game's kit there in another state: not known
                raise CosmeticsError('kit_state', who=who, kind=kind, piece=r['id'], detail=odd)
            if r['id'] not in worn:
                put += r['_kits']
            mine = [x for x in rows if '%08x' % x['item'] == r['id']]
            if len(mine) > 1:
                raise CosmeticsError('several_rows', who=who, kind=kind, piece=r['id'])
            for x in rows:                                                       # the game keeps one flagged row at a place
                want = flag and bool(mine) and x is mine[0]
                if not flag and x is not (mine or [None])[0]:
                    continue
                # 2026-12-23: always measured against the save's own flag, so what an earlier pick of this Prepare planned for the row counts
                # again: two owned ones, an owned and a new one, two new ones beside one worn (each was refused before, verify_failed)
                if x['eq'] != want:
                    flags[x['pos']] = want
                else:
                    flags.pop(x['pos'], None)
            if not mine:
                adds.append((SLOT[kind], int(r['id'], 16), flag))
                last = len(adds) - 1
        # 2026-12-23 (test_all_at_once: two new piercings in one Prepare were refused, verify_failed): the game keeps one flagged row at a
        # place, the last one put on; so a new row flagged before another one of this Prepare is not flagged
        adds[first:] = [a if i + first == last else a[:2] + (False,) for i, a in enumerate(adds[first:])]
        for r in koff:
            if r['id'] in worn or _on_theirs(c, r):
                go |= {k for k, _ in r['_kits']}
            for x in rows:
                if '%08x' % x['item'] == r['id'] and x['eq']:
                    flags[x['pos']] = False
        if not go and not put:
            continue
        for sl in targets:
            kits = [k for k in recs[sl] if k[0] not in go]
            have = {k[0] for k in kits}
            recs[sl] = kits + [k for k in put if k[0] not in have]
    changed = {sl: v for sl, v in recs.items() if v != c['recs'][sl][1]}
    return changed, flags, adds


def _done(c, who, r):
    """Whether a piece is on already: worn and (but a piercing) its row flagged."""
    if r['id'] not in _worn(c, who, r['kind']):
        return False
    return r['kind'] == 'piercings' and any('%08x' % x['item'] == r['id'] for x in c['rows'].get(r['kind'], [])) or \
        _row_eq(c['rows'].get(r['kind'], []), r['id'])


def _row_eq(rows, i):
    return any('%08x' % x['item'] == i and x['eq'] for x in rows)


# ---------------------------------------------------------------- writing
def _write_looks(t, who, changed):
    """The looks section with each changed record's kits list rewritten: the old kits' own bytes, the new ones as the game writes them."""
    spans = CL._slots(t, who)
    cuts = []
    for sl, kits in changed.items():
        (a, z), _ = spans[sl]
        els, raw = {}, []
        for ka, kz in fl.elements(t, a):
            k = CL.KIT.fullmatch(t[ka:kz])
            raw.append(bytes(t[ka:kz]))
            els.setdefault((k.group(1).decode(), k.group(2).decode()), []).append(raw[-1])
        if b'[' + b','.join(raw) + b']' != bytes(t[a:z]):     # only a list written the game's way (no spaces) is rewritten
            raise CosmeticsError('layout', who=who, detail='record %08x' % sl)
        toks = [els[k].pop(0) if els.get(k) else BB._kit_token(int(k[0], 16), int(k[1], 16)) for k in kits]
        cuts.append((a, z, b'[' + b','.join(toks) + b']'))
    for a, z, new in sorted(cuts, key=lambda x: -x[0]):
        t = t[:a] + new + t[z:]
    return t


def _expect_looks(t, plans):
    exp = json.loads(t)
    for who, changed in plans.items():
        e = next(x for x in exp[fl.CODE][fl.key(LOOKS)][CL.K_OUTFITS] if x.get('$key') == '0x%08x' % P.OUTFIT_KEY[who])
        for r in e[CL.K_SAVED]:
            if isinstance(r, dict) and isinstance(r.get('$key'), str) and int(r['$key'], 16) in changed:
                r[CL.K_KITS] = [{CL.K_KIT: {'$data': '0x' + k}, CL.K_STATE: {'$data': '0x' + s}} for k, s in changed[int(r['$key'], 16)]]
    return exp


def _write_flags(it, invs, flags):
    """{who: {pos: flag}}: the main list's EquippedFlags of those rows, every other token as it was, checked."""
    t = it
    for who in sorted(flags, key=lambda w: -guns.NTH[w]):
        if not flags[who]:
            continue
        s, _ = fl.walk(t, fl.CODE, fl.key(items.SEC), items.K_INVS)
        a, _ = fl.elements(t, s)[guns.NTH[who]]
        mem = {k: (vs, ve) for k, vs, ve in fl.members(t, a)}
        cols = {k: (vs, ve) for k, vs, ve in fl.members(t, mem[guns.LISTS[0]][0])}
        vs = cols[items.F][0]
        toks = items._array_tokens(t, vs)
        for pos, v in flags[who].items():
            toks[pos] = b'true' if v else b'false'
        t = items._rewrite_array(t, vs, toks)
    top0, inv0 = guns._inventories(it)
    top1, inv1 = guns._inventories(t)
    if {k: v for k, v in top0.items() if k != guns.K_INVS} != {k: v for k, v in top1.items() if k != guns.K_INVS} or len(inv0) != len(inv1):
        raise CosmeticsError('verify_failed', detail='flags')
    for i, (o, n) in enumerate(zip(inv0, inv1)):
        who = next((w for w, k in guns.NTH.items() if k == i), None)
        exp = copy.deepcopy(o)
        col = items._column(exp[guns.LISTS[0]][items.F])
        for pos, v in (flags.get(who) or {}).items():
            col[pos] = v
        if exp != n:
            raise CosmeticsError('verify_failed', who=who, detail='flags')
        if who in flags:
            guns._view(n, who)
    return t


def _write_adds(it, adds, items_max=None):
    """{who: [(slot, item, flagged)]}: new main-list rows under the wardrobe (items.py's writer and its check). items_max: the app's Items
    rule (money_policy 'items_max_new'); None (trials open) stops nothing. 2026-12-23 (test_all_at_once): Save Garage's own stop
    (items.item_over, 5,792, and never past what a save holds) refused every new grill, polish or make-up for a Lucia who carries more,
    as the owner's PS5 saves do (7,164 to 7,217 Items), while the tattoos and the hair go on there (app _TattooItems, _BarberItems)."""
    if not any(adds.values()):
        return it
    top, invs = guns._inventories(it)
    high, used, low = items._console(invs)
    box = {'low': low}

    def next_guid():
        while True:
            box['low'] += 1
            if box['low'] > fl.M32:
                raise CosmeticsError('guid_overflow')
            u = (high << 32) | box['low']
            if u not in used:
                used.add(u)
                return items._signed(u)
    plans, laid = {}, {}
    for who, rows in adds.items():
        if not rows:
            continue
        st = BB._state(invs, who)
        p = items._Plan(who, st)
        for slot, h, eq in rows:
            p.add(1, h, slot, ('old', st.wardrobe), eq=eq)
        nth = guns.NTH[who]
        n_items = len(items._column(invs[nth][SM.K_ITEMS]))
        if items_max is not None and n_items + len(p.rows) > max(items_max, n_items):
            k = next(k for k, v in SLOT.items() if v == rows[0][0])
            raise CosmeticsError('items_limit', who=who, kind=k, piece='%08x' % rows[0][1])
        plans[who], laid[who] = p, None
    for who in sorted(plans, key=lambda w: guns.NTH[w]):
        laid[who] = items._layout(plans[who], invs[guns.NTH[who]], next_guid)
    t = it
    for who in sorted(plans, key=lambda w: -guns.NTH[w]):
        values, new_parents, new_items, _ = laid[who]
        t = items._edit(t, guns.NTH[who], invs[guns.NTH[who]], values, new_parents, new_items, [])
    top2, invs2 = guns._inventories(t)
    if {k: v for k, v in top2.items() if k != guns.K_INVS} != {k: v for k, v in top.items() if k != guns.K_INVS}:
        raise CosmeticsError('verify_failed', detail='rows')
    for i, (a, z) in enumerate(zip(invs, invs2)):
        who = next((w for w, n in guns.NTH.items() if n == i), None)
        if who not in plans:
            if a != z:
                raise CosmeticsError('verify_failed', detail='rows')
            continue
        values, new_parents, new_items, _ = laid[who]
        items._verify(a, z, who, values, new_parents, new_items, [], plans[who])
    return t


def apply(b, choice, items_max=None):
    """choice {'lucia'|'jason': {'on': [id], 'off': [id]}} -> (bytes, log [{'who', 'kind', 'id', 'name', 'did': 'on'|'off'}]); items_max:
    _write_adds."""
    picks = _choice(choice)
    if not picks:
        return b, []
    s, t0, it0 = _texts(b)
    try:
        _, invs = guns._inventories(it0)
    except Exception as e:
        raise CosmeticsError('layout', detail='inventory') from e
    plans, flags, adds, log = {}, {}, {}, []
    for who, (ons, offs) in picks.items():
        c = _char(t0, invs, who)
        changed, fl_, ad = _plan(c, who, ons, offs)
        if changed:
            plans[who] = changed
        flags[who], adds[who] = fl_, ad
        for r in ons:
            if not _done(c, who, r):
                log.append({'who': who, 'kind': r['kind'], 'id': r['id'], 'name': r['name'], 'did': 'on'})
        for r in offs:
            if r['id'] in _worn(c, who, r['kind']) or _on_theirs(c, r) or _row_eq(c['rows'].get(r['kind'], []), r['id']):
                log.append({'who': who, 'kind': r['kind'], 'id': r['id'], 'name': r['name'], 'did': 'off'})
    if not plans and not any(flags.values()) and not any(adds.values()):
        return b, []
    try:
        t = t0
        for who, changed in plans.items():
            t = _write_looks(t, who, changed)
        if t != t0 and json.loads(t) != _expect_looks(t0, plans):
            raise CosmeticsError('verify_failed', detail='looks')
        it = _write_flags(it0, invs, flags)
        it = _write_adds(it, adds, items_max)
    except fl.FeatureError as e:
        raise CosmeticsError('verify_failed' if str(e) == 'verify_failed' else 'layout', detail=str(e)) from e
    if t != t0:
        s.set_text(LOOKS, t)
    if it != it0:
        s.set_text(SM.SEC_INV, it)
    out = s.build()
    s0, s2 = fl.Save(b), fl.Save(out)                 # every other section byte for byte
    keep = {s0.index(LOOKS), s0.index(SM.SEC_INV)}
    if len(s0.secs) != len(s2.secs) or any(x != y for i, (x, y) in enumerate(zip(s0.secs, s2.secs)) if i not in keep):
        raise CosmeticsError('verify_failed', detail='sections')
    _check(out, picks)
    return out, log


def _check(out, picks):
    """Read back: each piece put on worn with its row flagged, each one taken off not worn and not flagged."""
    _, t, it = _texts(out)
    _, invs = guns._inventories(it)
    for who, (ons, offs) in picks.items():
        c = _char(t, invs, who)
        for r in ons:
            rows = c['rows'].get(r['kind'], [])
            if not _done(c, who, r) or sum(x['eq'] for x in rows) > 1:
                raise CosmeticsError('verify_failed', who=who, kind=r['kind'], piece=r['id'])
            if r['kind'] in ONE and (len(_worn(c, who, r['kind'])) != 1 or not _row_eq(rows, r['id'])):
                raise CosmeticsError('verify_failed', who=who, kind=r['kind'], piece=r['id'])
            if r['kind'] == 'piercings' and len({_by()[who][i]['_zone'] for i in _worn(c, who, r['kind'])}) != len(_worn(c, who, r['kind'])):
                raise CosmeticsError('verify_failed', who=who, kind=r['kind'], piece=r['id'])
        for r in offs:
            if r['id'] in _worn(c, who, r['kind']) or _on_theirs(c, r) or _row_eq(c['rows'].get(r['kind'], []), r['id']):
                raise CosmeticsError('verify_failed', who=who, kind=r['kind'], piece=r['id'])


# ---------------------------------------------------------------- over a swap
def _heads(c, who):
    return [k for k, _ in c['recs'][BASE_REC][1] if int(k, 16) in BB.LOOK_HEADS[who] or CLD.OWN[who].get(k) == 'head']


def carry(raw, data, again=()):
    """{who: {'on': [id], 'off': [id]}}: where the base look's grill or nail polish of `data` (after this Prepare's looks) is not
    what `raw` (the save before them) wore, the way back to it (module docstring OVER A CHARACTER SWAP). Only for a character whose face
    changed between the two, or (again, 2026-12-24) whose same look this Prepare wrote once more: Niko Bellic's recipe takes the place of
    whole records, so put on a second time it left the player's own grill out. Then a piece only comes back, none goes off. {} when nothing
    is to be done or a save cannot be read (the writers say so then)."""
    try:
        _, t0, i0 = _texts(raw)
        _, t1, i1 = _texts(data)
        if t0 == t1:
            return {}
        inv0, inv1 = guns._inventories(i0)[1], guns._inventories(i1)[1]
    except Exception:
        return {}
    out = {}
    for who in WHO:
        try:
            a, z = _char(t0, inv0, who), _char(t1, inv1, who)
        except CosmeticsError:
            continue
        same = _heads(a, who) == _heads(z, who)
        if same and who not in again:
            continue
        on, off = [], []
        for kind in CARRY:
            was, now = _worn(a, who, kind), _worn(z, who, kind)
            if was == now:
                continue
            if was:
                on.append(was[0])
            elif not same:
                off += now
        if on or off:
            out[who] = {'on': on, 'off': off}
    return out


def prepare(raw, data, choice, changes=None, items_max=None):
    """_patch_one's step (app.py): carry() over a look change of this Prepare, then the page's choice (it wins for its kinds).
    -> (bytes, log)."""
    again = {WHO[c['inv']] for c in changes or [] if isinstance(c, dict) and c.get('src') == 'characters' and c.get('inv') in (0, 1) and c.get('look') not in (None, 'own')}
    want = carry(raw, data, again) if raw is not data else {}
    if choice is not None and not isinstance(choice, dict):
        raise CosmeticsError('bad_request')
    for who, c in (choice or {}).items():
        if not isinstance(c, dict):
            raise CosmeticsError('bad_request', who=who)
        mine = want.get(who)
        if mine:
            by = _by().get(who, {})
            kinds = {by[i]['kind'] for i in (c.get('on') or []) + (c.get('off') or []) if isinstance(i, str) and i in by}
            mine = {'on': [i for i in mine['on'] if by[i]['kind'] not in kinds], 'off': [i for i in mine['off'] if by[i]['kind'] not in kinds]}
            c = {'on': list(c.get('on') or []) + mine['on'], 'off': list(c.get('off') or []) + mine['off']}
        want[who] = c
    if not want:
        return data, []
    if not choice:                    # only the way back over a look change: it never stops the swap; said in the log instead
        try:
            return apply(data, want, items_max)
        except CosmeticsError as e:
            return data, [{'who': e.who or '', 'kind': e.kind or '', 'id': e.piece or '', 'name': 'not brought back (%s)' % e.code, 'did': 'kept'}]
    return apply(data, want, items_max)
