# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
"""Exact people of the crowd (2026-12-22, Trial; Character Swap only). The owner: people post pictures and codes of NPCs ("Oh, what is
this NPC? I found her, I want her"), and "The codes have to be correct with this NPC. Exactly this NPC. Exactly."

ONE MODEL, MANY PEOPLE. A crowd model has many looks (model|look:N): Nine1Nine's club dancer at least 126, the Jack of Hearts hostess
about 70. A model code alone is never one person, and the same head is not the same person either: the posted people have the head
of one of our looks with other hair, brows, lashes and hands. One person here = model + look number = the whole set (crowd_data.py,
made by tools/gen_crowd.py from the lists players exported out of the running game): head, eyes, teeth, eye covers, brows, lashes,
hair with its colours, the skin pieces of the face and the pair of hands and feet. Never their body shape, tattoos or clothes.

people()             every posted person, with 'missing' (part, kit, why) where a piece cannot be written exactly: such a person is
                     listed and never offered
looks()              the people that can be put on, rows of characters.looks() with crowd True and id x_<model>_<look> (CONTRACTS C5)
change(pid, now)     the Character Swap change that puts one on: today's "NPC from IDs" look (characters.py look 'npc', npc_ids.custom)
by_model(model)      every person and look of ours known for a model code (codes: "many people share this model: pick the face")
person(model, look)  one exact person, or None
best(kits)           the person a set of pieces is: exact (every piece) or the nearest with what differs
whole(inv, kits, now)
    READING A SAVE (characters._state): the look a save's records hold, by the WHOLE set. (now, crowd id or None):
    - every piece of a crowd person is there (the one with the most pieces when several are): 'mixed' with that person's id (the
      Characters page has no card id for them; the way back and the next swap go as from any mix); a person who IS one of our
      looks (Bella) reads as that look
    - else a look of ours stays itself only when nothing in the records says otherwise: no piece of a kind our editors never change
      over a look (the hands and feet) that is neither the look's (nor what an older version wrote for it) nor
      the character's own; brows, lashes, eyes, the face's skin and
      hair may be another one's (the barber, the look builder and the eyes put those on over a look: still that look)
    - else 'mixed' (a list with the same head: "a mix", never the wrong name and never "Put it on again")
"""
import os
import re
import sys

import characters as C
from sgx import charlooksdata as CD
from sgx164 import charlooks as CL

try:
    import crowd_data as D
except ImportError:                                          # pragma: no cover - always in a build
    D = None

WHO = C.WHO
FIXED = ('hands', 'feet')                                    # kinds no editor of ours changes over a look (the face's skin: the old
#                                                             Play as writer put its own one in under Vicki, so it is no sign: real save)
_IX = {}


def _role(who, kit):
    return CD.OWN[who].get(kit) or CL.ROLES.get(kit)


def _ix():
    if _IX:
        return _IX
    rows = list(D.PEOPLE) if D else []
    by_id, by_model, by_head = {}, {}, {}
    for x in rows:
        x = dict(x, offer=not x['missing'] and not x['same'])
        x['kits'] = frozenset(k for g in ('face', 'hair', 'body') for k, _ in x['npc'][g])
        by_id[x['id']] = x
        for m in {x['model'], x['modelName'], x['h8'] and '0x' + x['h8'], x['h16'] and '0x' + x['h16']} - {None, ''}:
            by_model.setdefault(m, []).append(x)
        if x['offer'] or x['same']:
            for h in x['parts'].get('head', ()):
                by_head.setdefault(h, []).append(x)
    _IX.update(rows=list(by_id.values()), id=by_id, model=by_model, head=by_head)
    return _IX


def group(x):
    """The name of a person's model, without the look number: 'Jack of Hearts hostess', 'Club dancer (Nine1Nine)'."""
    return re.sub(r'\s+\d+(?=\s|$)', '', x['name'], count=1)


def row(x):
    """A person as a row of the code answers (npc_find's row shape; 'look' None: no card of ours; 'n' the look number)."""
    return {'who': x['who'], 'id': x['id'], 'look': None, 'name': x['name'], 'hash': None, 'part': 'people', 'tested': None, 'clothes': False,
            'crowd': True, 'n': x['look'], 'offer': x['offer'], 'same': x['same'], 'shares': x['shares'],
            'missing': sorted({m[0] for m in x['missing']}), **({'aka': x['aka']} if x['aka'] else {})}


def people():
    return [_public(x) for x in _ix()['rows']]


def _public(x):
    return {k: v for k, v in x.items() if k != 'kits'}


def get(pid):
    x = _ix()['id'].get(pid)
    return _public(x) if x else None


def looks():
    """Rows in the shape of characters.looks() (CONTRACTS C5) for the people that can be put on."""
    out = []
    for x in _ix()['rows']:
        if not x['offer']:
            continue
        out.append({'id': x['id'], 'inv': WHO.index(x['who']), 'name': x['name'], 'seen': '', 'clothes': False, 'body': False,
                    'kind': 'people', 'crowd': True, 'model': x['modelName'] or x['model'], 'look': x['look'], 'h8': x['h8'], 'h16': x['h16'],
                    'shares': x['shares'], **({'aka': x['aka']} if x['aka'] else {}),
                    # (Take from this NPC, characters.take_parts: an exact person comes only whole, their hands with the face; no body shape, no clothes)
                    'has': ['face'] + (['hair'] if x['npc']['hair'] else []), 'why': dict({} if x['npc']['hair'] else {'hair': 'none'}, body='people', clothes='none'),
                    'split': False, 'alone': {'hair': False, 'clothes': 0}})
    return out


_SEVERAL = None


def face3d(x):
    """2026-12-23 the 3D figures' id whose drawn head (Stage3D.faceUrl of its npcInfo hash) is exactly this person's face: the look of
    ours with the very same head piece (gen_crowd 'shares'), only where that drawing proves the head: not a model with several
    faces (ui/detect/faces.json several_faces, helper PROOF) and not NO_3D. None: the card keeps its letters. The hair in the
    drawing is that look's, so the page labels it a drawn head."""
    global _SEVERAL
    sh = x.get('shares')
    if not sh:
        return None
    inv = WHO.index(x['who'])
    if _SEVERAL is None:
        import json
        try:
            top = getattr(sys, '_MEIPASS', None) or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))      # a built program has ui under _MEIPASS
            with open(os.path.join(top, 'ui', 'detect', 'faces.json'), encoding='utf-8') as f:
                _SEVERAL = {(w, i) for w, i in json.load(f).get('several_faces') or ()}
        except (OSError, ValueError):
            _SEVERAL = None
            return None
    try:
        import look_proof
        if sh in look_proof.NO_3D:
            return None
    except ImportError:                                  # pragma: no cover
        return None
    if (inv, sh) in _SEVERAL:
        return None
    return C._SG.get((inv, sh)) or sh


def cards():
    """The people that can be put on, for the cards of Character Swap: {'id', 'inv', 'name', 'n' (the look number), 'aka', 'codes' (the model's
    name and hash codes, small letters, no 0x: the page's search by code), 'npc' (npc(): what the page's "NPC from IDs" pick takes)}."""
    return [{'id': x['id'], 'inv': WHO.index(x['who']), 'name': x['name'], 'n': x['look'], 'aka': x['aka'] or '',
             'codes': sorted({str(c).lower().replace('0x', '') for c in (x['model'], x['modelName'], x['h8'], x['h16']) if c}), 'npc': npc(x['id']),
             'face3d': face3d(x)}
            for x in _ix()['rows'] if x['offer']]


def npc(pid):
    """The pieces of one person as the "NPC from IDs" writer takes them ({'face', 'hair', 'body', 'name'}), or None."""
    x = _ix()['id'].get(pid)
    if not x or not x['offer']:
        return None
    return {'face': [list(p) for p in x['npc']['face']], 'hair': [list(p) for p in x['npc']['hair']],
            'body': [list(p) for p in x['npc']['body']], 'name': x['name'][:40]}


def change(pid, now, inv=None):
    """The Character Swap change that puts person pid on (the page's "NPC from IDs" change, characters.py look 'npc'): own clothes
    and own body stay. None for a person that is not offered."""
    got = npc(pid)
    if got is None:
        return None
    i = WHO.index(_ix()['id'][pid]['who']) if inv is None else inv
    return {'src': 'characters', 'inv': i, 'idx': 0, 'value': 0, 'newValue': 1, 'now': now, 'look': 'npc', 'clothes': False, 'npc': got}


def _key(model):
    m = (model or '').strip().lower()
    if re.fullmatch(r'(?:0x)?[0-9a-f]{16}', m):
        return '0x' + m[-16:]
    if re.fullmatch(r'0x[0-9a-f]{1,8}', m):
        return '0x' + m[2:].zfill(8)
    return m


def by_model(model):
    """Everyone posted for a model code (8 or 16 digits, or its name), best known first: those that can be put on first."""
    return [_public(x) for x in sorted(_ix()['model'].get(_key(model), ()), key=lambda x: (not x['offer'], x['look']))]


def person(model, look):
    """The exact person model|look:N, or None."""
    return next((x for x in by_model(model) if x['look'] == look), None)


_TELL = ('head', 'eyes', 'brows', 'lashes', 'hair', 'hands', 'feet', 'complexion')


def compare(pid, kits):
    """How much of person pid a set of pieces is: {'id', 'name', 'exact', 'share' (0..1 of their pieces, not counting the character's
    own), 'missing' [their pieces not there], 'extra' [pieces of the face, hair and hands there that are none of theirs]}."""
    x = _ix()['id'][pid]
    who, have = x['who'], {k.lower() for k in kits}
    mine = set(x['kits']) - set(CD.OWN[who])
    extra = sorted(k for k in have - x['kits'] if (_role(who, k) or '') in _TELL)
    return {'id': x['id'], 'name': x['name'], 'same': x['same'], 'exact': bool(mine) and mine <= have and not extra and x['offer'],
            'share': round(len(mine & have) / len(mine), 3) if mine else 0.0, 'missing': sorted(mine - have), 'extra': extra}


def best(kits, who='lucia'):
    """The posted person a set of pieces is: {'id', 'name', 'exact' (every piece of theirs is there), 'share' (0..1 of their pieces),
    'missing' [their pieces not there], 'extra' [pieces there that are none of theirs, of the face, hair and hands]}; None when no
    posted person has a head among the pieces. Only a person that can be put on is ever exact."""
    have = {k.lower() for k in kits}
    top = None
    for x in _ix()['rows']:
        if x['who'] != who or not have & set(x['parts'].get('head', ())):
            continue
        cand = compare(x['id'], have)
        if top is None or (cand['exact'], cand['share'], -len(cand['extra'])) > (top['exact'], top['share'], -len(top['extra'])):
            top = cand
    return top


# ---------------------------------------------------------------- reading a save (module text, READING A SAVE)
def _was(p):
    """The kits an older version of the tool wrote for this look (its 'was': Andrés's older hands and feet, a real save)."""
    w = p.get('was') or {}
    return {k for g in CL.GROUPS for k, _ in (w.get(g) or ()) if isinstance(w, dict)}


def whole(inv, kits, now):
    """(now, crowd person id or None) of a save's records (module text, READING A SAVE). kits: every kit of the records with a face."""
    if not D or now == 'own':
        return now, None
    who, have = WHO[inv], set(kits)
    hit = []
    for h in have:
        for x in _ix()['head'].get(h, ()):
            if x['who'] == who and x['kits'] <= have:
                hit.append(x)
    if hit:
        size = max(len(x['kits']) for x in hit)
        top = [x for x in hit if len(x['kits']) == size]
        if len(top) == 1:
            x = top[0]
            if x['same']:
                return (x['same'] if now == x['same'] else now), None
            return 'mixed', x['id']
    if now in ('mixed', None):
        return now, None
    p = C._preset(inv, now)
    theirs = {k for g in CL.GROUPS for k, _ in p.get(g) or ()} | _was(p)
    own = CD.OWN[who]
    for k in have - theirs:
        if k not in own and _role(who, k) in FIXED:
            return 'mixed', None                             # hands, feet or the face's skin of somebody else: not this look
    return now, None
