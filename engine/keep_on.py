# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these lines and every other credit in this file.
# The PS5 test this leans on is public: Superpouik's, on GitHub, Save Garage (by NotHGM) issue 636, 19 to 24 December 2026. No code of theirs.
"""KEEP IT ON (Trial, 2026-12-27): no hat or glasses found in the street can push the clothes or the face the user put on out any more.

Players, many times: "it was fine, then the vest, the jeans, the face were gone". stay_on.py THE FOUND HATS has the whole of it: the drawing
data of what the game does not sell stands in the places of the 10 hats and 10 glasses a player can collect. The next one he picks up takes
the first empty row of the collection, and its data goes over the piece at that place. A place whose row is filled is left alone, and with
10 of 10 the game takes no more.

WHAT THIS DOES: it fills the empty rows beside the user's pieces, and only those.
  - The row of a hat, or of glasses, that no shop sells gets that piece itself. That is what the game writes when a hat is found (465 hats and
    643 glasses in 482 real saves stand so): it is on the item wheel then, and can be put on again there after the game took it off.
  - Every other row gets a hat (glasses) the shops sell (FILL): the game draws those without any data of ours. All of them were on the item
    wheel of real saves for that character. Shop hats stand in this very list too, where people in the street wear them (4b2cdd70 in 39 saves,
    46ade77b in 30, 5 more): those are not taken, so a row with one of FILL was filled here and nobody loses a hat he found himself.
  - A row it filled with a shop hat is emptied again when no piece of the user stands beside it any more, or when he switches it off ('off').
    The row a hat of the user got for itself stays: it is on his wheel now like one he found.
What the user notices: some hats and glasses more on the wheel, and fewer (or no) new ones can be picked up from the street. The rows still
empty can be filled in the game as always.

THE STATE IT WRITES is one the game knows: the list has 10 rows, all different, in one run (962 of 962); a row with another piece at its place
was kept by the owner's PS5 over 20 copies of a save, by Superpouik's over saves, restarts and with 10 of 10 filled; rows filled with an empty
one before them are in his test too. A character who never picked anything up has no list yet: then it is made, 10 rows after that
character's other rows, as the game does (the order of the lists is free: it differs from save to save). A wheel nobody has used yet (the
first minutes of the story: neither a row nor a choice on it) is left alone: no real save has rows on it before there is a choice.
NOT KNOWN, so it is a Trial: how the game takes a row this editor filled; whether putting a filled hat on from the wheel writes its data over
the piece beside it (the page says: leave them).

read(b)         -> [{'inv', 'who', 'problem' (None | 'no_wheel': the list can't be read), 'pieces' (of the user's, in a place), 'open': [{'at', 'kit'}]
                   (whose place the next find takes), 'late': [kits] (no place at all: stay_on.late), 'on' (nothing open), 'filled' (rows this
                   filled with a shop hat), 'found' (rows with a hat or glasses of his own: found, or one of 'pieces' in its own row), 'vest' (a vest no shop sells is worn while the character owns the shops'
                   body armour: the game looks after that one and puts it on instead, player_world.py ARMOUR OFF)}], [] for a save that can't be read
apply(b, wants) -> (new bytes, log); wants {0 | 1: True (fill) | False (empty the filled rows)}; the pieces must stand in their places
                   already (stay_on.order). log [{'inv', 'who', 'fill': [[place, kit]], 'own': [[place, kit]], 'free': [[place, kit]]}]
Refusals (KeepOnError, str(e) = the code): bad_request, no_wheel, verify_failed. Checked on the result: every other section byte for byte, the
selected rows and every row not named in the log as they were."""
import json

import drawings as D
import maskwheel as MW
import money as M
import npcwear as NW
import stay_on as SO

WHO = NW.WHO
HAT = NW.THEIRS[0]                                     # the game's place of a hat (stay_on.SHADES: of glasses)
VEST_SLOT = NW.VEST_SLOT                               # the wardrobe slot of torso armour
# {character: {list: hats (glasses) of the shops: the ones seen most on the item wheel of real saves, never one seen in this list itself}}
FILL = {0: {'7f201a24': ('1b90c4ab', '3df62253', 'eb02335a', '76022fba', '40b78e1f', '49e1b68a', '15746c4c', '285d9472', 'a6882921', '768309d3',
                         '2bc06506', '2f07ec52', '06ce9b27', '6091bfd3'),
            '8a5f032a': ('a695e5f7', '7c0f552b', 'af02f583', '53aac432', 'dd11a726', 'aea8aef5', '44584a99', 'e5fda97b', '0609c70b', 'ad0814b3',
                         'c2f2dd65', '0e8a9c30', 'fd042ce6', '772adda7', 'df4c7173', '2eb37292')},
        1: {'7f201a24': ('c8c19db6', '5933376f', 'ada0be94', 'b6f0db87', 'b7d93472', 'b825f7b9', '555f1e19', '495f806a', 'a0ee4a34', 'd17e27ff',
                         '64c75659', '70734e91', '1d8893fd', '95440700'),
            '8a5f032a': ('81b55be3', '14d06dca', 'cee6f64d', '7386601b', '94525fe2', 'd674658b', '65271a3d', '872c1332', 'e0b83b9a', 'a413af92',
                         '63ea6bd1', 'c9e08882', '4de8a2c7', '063f058e', '30860462', '5eef21e2')}}


class KeepOnError(M.SaveError):
    def __init__(self, code, detail=''):
        super().__init__(code)
        self.code, self.detail = code, detail


def _load(b):
    """(the parsed container, the number of the wheel's section, its text, its rows, its selected rows)."""
    try:
        got = M._load(b)
        i = M._sec(got[0], MW.SEC)
        return got, i, got[1][i], *MW._parse(got[1][i])
    except (MW.MaskWheelError, M.SaveError, IndexError, ValueError):
        raise KeepOnError('no_wheel')


def _vests(b):
    """{character: read()'s 'vest'}."""
    import anywear
    shop = NW.shop_vests()
    return {nth: any(r['item'] in shop for r in s['closet']['rows']) and any(anywear.slot(k) == VEST_SLOT and int(k, 16) not in shop for k, _ in s['worn'][1])
            for nth, s in SO._states(b, (0, 1))[1]}


def _seats(b):
    """{character: ({place: kit} of the user's pieces in use that stand in 2..21 and are not in a row of their own, found() of the character,
    {place} of the hats and glasses that stand beside their own row, how many of those are the user's pieces in use)}."""
    (ents, secs, *_), states = SO._states(b, (0, 1))
    rows, out = SO.found(ents, secs), {}
    if not rows or not any(any(r.values()) for r in (*_load(b)[3], *_load(b)[4])):       # (a wheel nobody has used yet)
        raise KeepOnError('no_wheel')
    for nth, s in states:
        old, wheel = s['cache'][1], rows[nth]
        group = SO.ranks(nth, s, wheel)
        at = {i: NW._kitid(old[i]) for i in (*SO.GLASSES, *SO.HATS) if old[i] != SO.BLANK}
        out[nth] = ({i: k for i, k in at.items() if wheel[i] != k and group.get(k, (7, 0))[0] < 7 and (i in SO.HATS or SO._guest(i, old[i], wheel))},
                    wheel, {i for i, k in at.items() if wheel[i] == k},
                    sum(wheel[i] == k and group.get(k, (7, 0))[0] < 7 and SO.ours(k, old[i]) for i, k in at.items()))
    return out


def _cat(place):
    return next(cat for cat, places in SO.FOUND if place in places)


def _filled(nth, wheel, theirs):
    """The places whose row holds one of FILL without its data beside it: this filled it."""
    return {p for p, k in wheel.items() if k in FILL[nth][_cat(p)] and p not in theirs}


def read(b):
    """The module text."""
    try:
        seats = _seats(b)
        late, vests = {x['inv']: [k['kit'] for k in x['late']] for x in SO.late(b)}, _vests(b)
    except KeepOnError as e:
        return [{'inv': n, 'who': w, 'problem': e.code, 'pieces': 0, 'open': [], 'late': [], 'on': False, 'filled': 0, 'found': 0, 'vest': False} for n, w in enumerate(WHO)]
    except (M.SaveError, NW.fl.FeatureError):
        return []
    out = []
    for nth, (mine, wheel, theirs, own) in sorted(seats.items()):
        gaps, fill = [{'at': p, 'kit': k} for p, k in sorted(mine.items()) if not wheel[p]], _filled(nth, wheel, theirs)
        out.append({'inv': nth, 'who': WHO[nth], 'problem': None, 'pieces': len(mine) + own, 'open': gaps, 'late': late.get(nth, []), 'on': len(mine) + own > 0 and not gaps,
                    'filled': len(fill), 'found': sum(bool(v) for v in wheel.values()) - len(fill), 'vest': vests.get(nth, False)})
    return out


def _plan(nth, on, mine, wheel, theirs):
    """({place: what its row holds then}, the log's three lists) for the rows that change."""
    fill, want, log = _filled(nth, wheel, theirs), {}, {'fill': [], 'own': [], 'free': []}
    for p in sorted(fill):
        if not on or p not in mine:
            want[p] = ''
            log['free'].append([p, wheel[p]])
    if on:
        for cat, places in SO.FOUND:
            have = {want.get(p, wheel[p]) for p in places}
            more = (k for k in FILL[nth][cat] if k not in have)
            for p in places:
                k = mine.get(p)
                if not k or wheel[p]:
                    continue
                own = (D.place(k) == HAT if places is SO.HATS else D.place(k) in SO.SHADES) and k not in have
                want[p] = k if own else next(more)      # (14 to choose from for 10 rows)
                have.add(want[p])
                log['own' if own else 'fill'].append([p, want[p]])
    return want, log


def _row(nth, cat, kit):
    return {MW.K_INV: MW.INV[WHO[nth]], MW.K_CAT: MW._s32(int(cat, 16)), MW.K_ITEM: MW._s32(int(kit, 16)) if kit else 0}


def _is(r, nth, cat):
    return r[MW.K_INV] == MW.INV[WHO[nth]] and r[MW.K_CAT] & MW.MASK == int(cat, 16)


def _rows(rows, plans):
    """The rows of the wheel with the plans {character: {place: kit or ''}} in them. A list the character does not have yet comes after that
    character's other rows (Lucia's stand before Jason's in every save); the one empty row of a wheel nobody used goes."""
    out = [dict(r) for r in rows if any(r.values())] if len(rows) == 1 else [dict(r) for r in rows]
    for nth, want in sorted(plans.items()):
        for cat, places in SO.FOUND:
            todo = {p: k for p, k in want.items() if p in places}
            if not todo:
                continue
            at = [i for i, r in enumerate(out) if _is(r, nth, cat)]
            if not at:
                last = [i for i, r in enumerate(out) if r[MW.K_INV] == MW.INV[WHO[nth]]]
                i = last[-1] + 1 if last else 0 if nth == 0 else len(out)
                out[i:i] = [_row(nth, cat, '') for _ in places]
                at = list(range(i, i + len(places)))
            if len(at) != len(places) or at != list(range(at[0], at[0] + len(at))):
                raise KeepOnError('no_wheel')
            for p, k in todo.items():
                out[at[places.index(p)]] = _row(nth, cat, k)
    return out


def apply(b, wants):
    """The module text."""
    if not isinstance(wants, dict) or not wants or any(n not in (0, 1) or type(on) is not bool for n, on in wants.items()):
        raise KeepOnError('bad_request')
    (ents, secs, gaps, head, tail), i_sec, txt, rows, sel = _load(b)
    seats, plans, log = _seats(b), {}, []
    for nth, on in sorted(wants.items()):
        if nth not in seats:
            continue
        want, did = _plan(nth, on, *seats[nth][:3])
        if want:
            plans[nth] = want
            log.append(dict({'inv': nth, 'who': WHO[nth]}, **did))
    if not plans:
        return b, []
    new = _rows(rows, plans)
    from sgx import featurelib as F
    s, z = F.walk(txt, MW.K_TOP, MW.K_SEC, MW.K_PAY, MW.K_ROWS)
    text = lambda r: json.dumps(r, separators=(',', ':')).encode()                               # noqa: E731
    if txt[s:z] != b'[' + b','.join(text(r) for r in rows) + b']':
        raise KeepOnError('no_wheel')                  # (the game's own form: every save's rows are written like this)
    secs2 = list(secs)
    secs2[i_sec] = txt[:s] + b'[' + b','.join(text(r) for r in new) + b']' + txt[z:]
    out = M._rebuild(head, [list(e) for e in ents], secs2, gaps, tail)
    _verify(b, out, i_sec, rows, sel, plans)
    return out, log


def _verify(b, out, i_sec, rows, sel, plans):
    try:
        (e1, s1, g1, _, t1), ((e2, s2, g2, _, t2), i2, _, rows2, sel2) = M._load(b), _load(out)
        same = i2 == i_sec and g1 == g2 and t1 == t2 and [e[0] for e in e1] == [e[0] for e in e2] and sel == sel2 \
            and all(x == y for k, (x, y) in enumerate(zip(s1, s2)) if k != i_sec)
        was, now = SO.found(e1, s1), SO.found(e2, s2)
        ours = [(nth, cat) for nth, want in plans.items() for cat, places in SO.FOUND if any(p in places for p in want)]
        rest = lambda rs: [r for r in rs if any(r.values()) and not any(_is(r, *x) for x in ours)]        # noqa: E731
        if not same or rest(rows) != rest(rows2) or any(now[n][p] != plans.get(n, {}).get(p, was[n][p]) for n in (0, 1) for p in was[n]):
            raise ValueError
    except (KeepOnError, M.SaveError, ValueError, KeyError, IndexError):
        raise KeepOnError('verify_failed')
