# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these lines and every other credit in this file.
# Astra XO by JazzBuzz, GPL-3.0
"""2.2.0 (Trial) MATCH BODY TO HEAD: an option of the face change (only the FACE of another person on Lucia or Jason, Character Swap's
"take: face" of helper PARTS, or a face from IDs). Players: after a face change the neck shows a seam or another skin tone, because the
character's own body skin stays under the new head. XENO's site has a button for it.

WHAT BELONGS TOGETHER (the game's data, CL.PRESETS of our Characters looks)
  The skin of a person is the look's kits of the roles hands and feet (they are the skin of the upper and of the lower body: Lucia's own
  upper-body skin c4a50ff5 has the role hands; they come in skin-tone pairs, e.g. 806b7d17/2d338191, 6675a3a8/06bed6f8), complexion
  (the face's tone, group face) and skinset. Of the 1,284 looks (2026-12-22): every story, cast and saved look but the faceOnly ones has
  its own hands and feet WITH drawing records (334: Lucia 89, Jason 245); the people of the streets (kind 'people', about 930) and
  the faceOnly looks (Andrea, Bella, JOH Hostess, Kent Paul ... 17) have none in our data: for them nothing can be matched from the same
  person (why 'no_skin'), and no colour is guessed.
  Not the skin: 'build' and 'shape' (the body's form and the sliders): they stay the character's own (own_shape).

HOW IT IS WRITTEN (apply, on the save right after the face change, in the same Prepare)
  Tried first (2026-12-22): the face change's list with the skin pieces in it, through today's writer of "NPC from IDs". That writer takes
  the own body form out for a list that brings body pieces and only puts the game's own build back: a save whose form came from body
  sliders or another build was refused (save_playas_unknown, 6 of 12 real cases) or got another build. So not that way.
  Now the skin goes on like a part of look_parts (its writer, _put_on: Save Garage's custom hash): the look's hands and feet take the
  place of the character's hands and feet kits in every look record with a head (Lucia's upper-body skin c4a50ff5 too: next to another
  upper-body skin the game draws hers, as the Vicki save showed, CL.DROP_OWN_KEEP), go into the worn record with their drawing
  records, both outfit pointers on it. Nothing else changes: build, sliders, face, hair, clothes stay (test_look_skin). The complexion
  comes with the face (group face of the look); the street people's looks have no skin of their own in the data: 'no_skin'.
  The way back is the own look's copy of Character Swap (own_looks), as for the face change itself. Not tried in the game yet.
"""
import characters as CH
import look_parts as LP
import money
from sgx import charlooksdata as CD, featurelib as fl
from sgx164 import charlooks as CL

WHO = CL.WHO
ROLES = ('hands', 'feet', 'complexion', 'skinset')         # the skin of a person
SHAPE = ('build', 'shape')                                 # the body's form: always the character's own here


def _role(who, k):
    return CD.OWN[who].get(k) or CL.ROLES.get(k)


def pieces(inv, look):
    """{'ok', 'why': None | 'not_offered' | 'whole' (a look written whole: Niko Bellic) | 'no_skin' (no hands and feet of that person in
    the data, nor a skin of the colour of its face) | 'same' (2026-12-24: the character's own body has the colour of this face already) |
    'no_cache' (one without its drawing record), 'kits': [[kit, state]] the look's skin
    pieces (hands, feet, complexion, skinset, in the look's order), 'hands', 'feet', 'complexion': [kit], 'from': 'own' (the person's own
    body skin) | 'like' (2026-12-23: one of the game's body skins of the colour of its face, look_skindata), 'tone': '#rrggbb' or None}."""
    who = WHO[inv] if inv in (0, 1) else None
    out = {'ok': False, 'why': 'not_offered', 'kits': [], 'hands': [], 'feet': [], 'complexion': [], 'from': None, 'tone': None}
    try:
        p = CH._preset(inv, look)
    except (KeyError, TypeError, ValueError, IndexError, CH.PlayAsError):
        return out
    if CL.recipe_of(p) is not None:
        return dict(out, why='whole')
    kits = [[k, s] for g in CL.GROUPS for k, s in p.get(g) or () if _role(who, k) in ROLES and k not in CD.OWN[who]]
    for r in ('hands', 'feet', 'complexion'):
        out[r] = [k for k, _ in kits if _role(who, k) == r]
    out['kits'] = kits
    if not out['hands'] or not out['feet']:
        if p.get('kind') == 'monster' or p.get('ownBody') or p.get('whole') or p.get('hostess'):
            return dict(out, why='no_skin')
        head = _head(who, p.get('face') or ())
        like = _like(who, head)                              # 2026-12-23 MATCH BODY TO FACE: a face without a body skin of its own
        if not like:
            return dict(out, why='same' if _same(who, head) else 'no_skin')
        out.update(hands=[like[0]], feet=[like[1]], kits=[[like[0], CL.BASE], [like[1], CL.BASE]], tone=like[2])
        out['from'] = 'like'
    else:
        out.update(tone=_tone(who, out['hands'][0]))
        out['from'] = 'own'
    if any(k not in CL.ALL_CACHE for k in out['hands'] + out['feet']):
        return dict(out, why='no_cache')
    return dict(out, ok=True, why=None)


def _head(who, kits):
    return next((x[0] for x in kits if _role(who, x[0]) == 'head'), None)


def _like(who, head):
    """(upper body kit, lower body kit, tone) of the game's body skin of the colour of this head (look_skindata.FACE), or None."""
    import look_skindata as D
    n = D.FACE.get(who, {}).get(head) if head else None
    return tuple(D.SKINS[who][n]) if n is not None else None


def _same(who, head):
    """2026-12-24: a face of the character's own tone: their own body skin goes with it."""
    import look_skindata as D
    return bool(head) and head in D.SAME.get(who, ())


def was(who, head):
    """The body skin an earlier version (until 2.3.1) gave this head, where it is another one now: {upper kit, lower kit}, or an empty set."""
    import look_skindata as D
    n = D.WAS.get(who, {}).get(head) if head else None
    return set(D.SKINS[who][n][:2]) if n is not None else set()


def _tone(who, hands):
    import look_skindata as D
    return D.TONE.get(who, {}).get(hands) or next((t for u, _, t in D.SKINS.get(who, ()) if u == hands), None)


_OWN_BY_HEAD = {}


def by_face(inv, kits):
    """2026-12-23: the body skin for a free list of face kits ([kit] or [[kit, state]]: a face from IDs, a friend's code, a person of the
    crowd): its head kit is the head of a look with a body skin of its own -> that one; else the skin of its colour (look_skindata.FACE);
    a face of the character's own tone: {'ok': False, 'why': 'same', ...}; else None. -> pieces()' form."""
    who = WHO[inv] if inv in (0, 1) else None
    kits = [x if isinstance(x, (list, tuple)) else (x,) for x in kits or ()]
    head = _head(who, kits) if who else None
    if not head:
        return None
    if inv not in _OWN_BY_HEAD:
        got = {}
        for i, cid, *_ in CH._TABLE:
            if i == inv:
                h = _head(who, CH._preset(inv, cid).get('face') or ())
                if h and h not in got:
                    x = pieces(inv, cid)
                    if x['ok'] and x['from'] == 'own':
                        got[h] = x
        _OWN_BY_HEAD[inv] = got
    if head in _OWN_BY_HEAD[inv]:
        return dict(_OWN_BY_HEAD[inv][head])
    like = _like(who, head)
    if not like and _same(who, head):
        return {'ok': False, 'why': 'same', 'kits': [], 'hands': [], 'feet': [], 'complexion': [], 'from': None, 'tone': None}
    if not like or any(k not in CL.ALL_CACHE for k in like[:2]):
        return None
    return {'ok': True, 'why': None, 'kits': [[like[0], CL.BASE], [like[1], CL.BASE]], 'hands': [like[0]], 'feet': [like[1]], 'complexion': [],
            'from': 'like', 'tone': like[2]}


def can(inv, look):
    return pieces(inv, look)['ok']


class SkinError(Exception):
    def __init__(self, code, detail=None):
        super().__init__(code)
        self.code, self.detail = code, detail


def fits(who, kit):
    """A kit the skin takes the place of: the character's body skin (hands, feet), never anything else."""
    return _role(who, kit) in ('hands', 'feet')


def apply(b, inv, look, got=None):
    """The save b with the look's body skin (hands and feet, module text) on character inv -> new bytes. SkinError: pieces()' why, or
    'layout', 'no_look', 'no_cache', 'verify_failed' (as look_parts). got (2026-12-23): a skin of by_face() instead of the look's."""
    got = got or pieces(inv, look)
    if not got['ok']:
        raise SkinError(got['why'])
    who = WHO[inv]
    ons = [({'id': 'skin:%s:%s' % (look, r), 'kind': 'skin' + r, 'who': who, 'kits': got[r], 'colours': []}, None) for r in ('hands', 'feet')]
    e = {'kits': got['hands'] + got['feet']}
    try:
        s0, t = LP._texts(b)
        if _on(LP._state(t, who), who, e['kits']):
            return b                                       # (on already: as it is, the order of its drawing records too)
        t2, _, _ = LP._put_on(t, None, who, ons)
    except LP.PartsError as x:
        raise SkinError(x.code, x.detail) from x
    if t2 == t:
        return b
    s0.set_text(CL.LOOKS, t2)
    out = s0.build()
    end = len(out.rstrip(b'\0'))
    out = out[:end] + b'\0' * money._padding(end)
    try:
        LP._check(b, out, False)
    except LP.PartsError as x:
        raise SkinError(x.code, x.detail) from x
    if not _on(LP._state(fl.Save(out).text(CL.LOOKS), who), who, e['kits']):
        raise SkinError('verify_failed', 'read')
    return out


def _on(st, who, kits):
    """Whether the skin kits are on: in every look record with a head and no other hands or feet there, in the worn record, with their
    drawing records."""
    k = set(kits)
    return (all(k <= {x for x, _ in ks} and not any(fits(who, x) and x not in k for x, _ in ks) for _, _, ks in st['recs'])
            and k <= {x for x, _ in st['st']['kits'][1] or ()} and k <= {CL._kitid(x) for x in st['st']['cache'][1]})


def own_shape(b, inv):
    """[[kit, state]] of the character's own build and slider kits in the save's base look record (else the first with a head)."""
    import look_parts as LP
    who = WHO[inv]
    s = LP._state(LP._texts(b)[1], who)
    rec = next((k for sl, _, k in s['recs'] if sl == CL.BASE_LOOK), None) or (s['recs'][0][2] if s['recs'] else [])
    return [[k, st] for k, st in rec if _role(who, k) in SHAPE]


def for_change(b, c):
    """2026-12-23 MATCH BODY TO FACE: the body skin a change of Character Swap asks for with 'skinMatch' (the page's switch) -> pieces()'
    form, or None where the change does not ask; SkinError(code) where it can't be (SAY has the words):
      a look with 'take' that has the face and not the body: that person's skin (its own, else the one of the colour of its face);
      a look without a body of its own (the people of the streets: face and hair), with or without 'take' (then with the face);
      'npc' (a list from IDs, a friend's code, a person of the crowd) whose body brings no hands or feet: by_face() of its face;
      look None (no new person): the face that is on now in the save b (a look, the person whose face was taken, else by_face)."""
    if not isinstance(c, dict) or c.get('src') != 'characters' or c.get('skinMatch') is not True or type(c.get('inv')) is not int or c['inv'] not in (0, 1):
        return None
    inv, look, take, who = c['inv'], c.get('look'), c.get('take'), WHO[c['inv']]
    if look == 'own':
        raise SkinError('own')
    if look == CH.NPC:
        npc = c.get('npc') if isinstance(c.get('npc'), dict) else {}
        body = [x[0] if isinstance(x, (list, tuple)) else x for x in npc.get('body') or ()]
        if any(fits(who, str(k).lower()) for k in body):
            raise SkinError('npc_body')                    # (its own body skin is in the list: it goes on with it)
        got = by_face(inv, [str(x[0] if isinstance(x, (list, tuple)) else x).lower() for x in npc.get('face') or ()])
        if not got or not got['ok']:
            raise SkinError(got['why'] if got else 'no_skin')
        return got
    if look is None:
        s = CH._state(CH._section(b), inv)
        now = s['now'] if s['now'] not in ('own', 'mixed') else (s.get('took') or (None,))[0]
        if now and (inv, now) in CH._SG:
            tp = CH.take_parts(inv, now)
            if not tp.get('skin'):
                raise SkinError(pieces(inv, now)['why'] or 'whole')
            if s['now'] == now and 'body' in tp['has'] and not s.get('took'):
                raise SkinError('whole_on')                # (the person's own whole body is on: its skin is on)
            return pieces(inv, now)
        if s['now'] == 'own':
            raise SkinError('own')
        got = by_face(inv, [k for k, _ in s['kits'][CH.PA.BASE]])
        if not got or not got['ok']:
            raise SkinError(got['why'] if got else 'no_skin')
        return got
    if not isinstance(look, str) or (inv, look) not in CH._SG:
        raise SkinError('not_offered')
    tp = CH.take_parts(inv, look)
    if take is not None and (not isinstance(take, list) or 'face' not in take or 'body' in take):
        raise SkinError('take')
    if take is None and 'body' in tp['has']:
        raise SkinError('take')                            # (the whole person: its own body comes)
    if not tp.get('skin'):
        got = pieces(inv, look)
        raise SkinError(got['why'] or 'whole')
    return pieces(inv, look)


SAY = {'same': 'your own body has the colour of this face already', 'not_offered': 'this person is not on the list', 'whole': 'this person comes only whole', 'no_skin': 'the body skin for this face is not known',
       'no_cache': 'the game has no drawing data for this skin', 'layout': 'the save is laid out in a way this does not know',
       'verify_failed': 'the check after writing failed',
       'take': 'it goes with a face and your own body only (not with Body ticked)', 'own': 'your own face has your own body skin already',
       'npc_body': 'the list brings a body skin of its own', 'whole_on': 'this person\u2019s own body is on already',
       'not_on': 'no other body skin is on'}


def off(b, inv):
    """2026-12-23 MATCH BODY TO FACE switched off (a change with look None and 'skinMatch': false): the character's own body skin back (the
    game's start skin, as look_parts takes a part off without a copy), everything else stays. SkinError('own') where no other body skin is
    on, 'whole_on' where it is the own body of the whole person that is on (that is the look itself)."""
    who = WHO[inv]
    s = CH._state(CH._section(b), inv)
    face = s['now'] if s['now'] not in ('own', 'mixed') else None
    if face and (inv, face) in CH._SG and not s.get('took') and 'body' in CH.take_parts(inv, face)['has']:
        raise SkinError('whole_on')
    s0, t = LP._texts(b)
    st = LP._state(t, who)
    on = {k for _, _, ks in st['recs'] for k, _ in ks} | {k for k, _ in st['st']['kits'][1] or ()}
    like = sorted(k for k in on if fits(who, k) and k not in CD.OWN[who] and k not in {x for x in CL.OWN_LOOK[who]['body']})
    if not like:
        raise SkinError('not_on')
    t2 = t
    try:
        for kind in ('skinhands', 'skinfeet'):
            ks = [k for k in like if _role(who, k) == kind[4:]]
            if ks:
                t2, _, _ = LP._take_off(t2, None, who, {'id': 'skin-off', 'kind': kind, 'kits': ks, 'colours': []}, None)
    except LP.PartsError as x:
        raise SkinError(x.code, x.detail) from x
    if t2 == t:
        return b
    s0.set_text(CL.LOOKS, t2)
    out = s0.build()
    end = len(out.rstrip(b'\0'))
    out = out[:end] + b'\0' * money._padding(end)
    try:
        LP._check(b, out, False)
    except LP.PartsError as x:
        raise SkinError(x.code, x.detail) from x
    return out
