# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these lines and every other credit in this file.
"""CLEAN WITH SOMEBODY ELSE ON (Trial, 2026-12-25; the owner: "Always the face is not there when I change", "all the NPC should work").

Why. Read on every save of this PC (1,496 files; 29 times another person's head was in the outfit worn of an upload and the game saved again
after it):
  the character had no sweat and no dirt in the upload          the person stayed in the outfit worn: 6 of 6
  the character was sweaty or dirty                             the person was gone after the game's next save: 20 of 23
  ... with a piece in the outfit that has a row in the wardrobe 4 of 4 stayed when clean, 13 of 13 went when not
Jason, the one the save starts with, both times beside pieces with a row: dirty the head went, clean it stayed. The Niko recipe that players
confirmed on a PS5 clears the same three values (sgx164/nikolookdata.py FIELDS). So: whoever wears somebody else is clean when a save of ours loads, also
when the Prepare only adds money: that save is loaded too.
NOT PROVEN: only one of the clean ones was the character the save starts with, and nobody has tried it for this. In play the character gets dirty
again, so what happens at the load after that is open. Trial.

How. The last step of a Prepare that changes anything: for a character whose outfit worn then holds a face, hair or body piece of somebody else, the entry's sweat and dirt ($0x86a96822: 0a320cad, 7f35453e, 00621e80) become 0.000000, 0 and 0, the very text the game
writes for a clean character. Nothing else in the save changes, and it never refuses: where it can't be done, the save stays as it is."""
import json

import characters as C
import money as M
import play_as as PA
from sgx import items as IT
from sgx164 import charlooks as CL

ON = True
FIELDS = dict(CL.NK.FIELDS)                  # {"$0x0a320cad": "0.000000", "$0x7f35453e": "0", "$0x00621e80": "0"}
ERRORS = (M.SaveError, PA.PlayAsError, CL.fl.FeatureError, KeyError, IndexError, TypeError, ValueError, AttributeError, StopIteration)


def foreign(who, kit):
    """A face, hair or body piece that is not the character's own and no garment of the shops (some shoes and tops have a group too)."""
    return bool(CL.group_of(who, kit)) and kit not in C.CD.OWN[who] and (IT.ITEMS.get(int(kit, 16)) or {}).get('k') != 'clothing'


def somebody(s, nth):
    """Whether the outfit worn holds a face, hair or body piece of somebody else (s: characters._state)."""
    return any(foreign(C.WHO[nth], k) for k, _ in s['kits'].get(PA.MAIN, []))


def dirt(t, nth):
    """{key: its text} of the three values of character nth, as they stand."""
    return {k: tok.decode('ascii') for k, (_, tok) in CL.field_spans(t, C.WHO[nth]).items() if k in FIELDS}


def _put(t, nths):
    """(the section text t with these characters clean, those that were not)"""
    todo, who = [], []
    for n in nths:
        mine = [(sp[0], sp[1], FIELDS[k].encode()) for k, (sp, tok) in CL.field_spans(t, C.WHO[n]).items() if k in FIELDS and tok != FIELDS[k].encode()]
        if mine:
            todo += mine
            who.append(n)
    t = bytes(t)
    for x, y, tok in sorted(todo, reverse=True):
        t = t[:x] + tok + t[y:]
    return t, who


def washed(b, nths=(0, 1)):
    """The save b with these characters clean and nothing else changed."""
    return C._file(b, _put(C._section(b), nths)[0])


def same_but_clean(new, start):
    """Whether every section of the save new is that of the save start byte for byte, but for characters that are clean in new (the tests: a way back
    gives the save as at the start; who wore somebody else in between stays clean)."""
    secs = lambda b: (lambda e, s, *_: ([x[0] for x in e], s))(*M._load(b))                                                # noqa: E731
    a, z = C._section(new), C._section(start)
    return secs(washed(new)) == secs(washed(start)) and all(dirt(a, n) in (dirt(z, n), {k: FIELDS[k] for k in dirt(z, n)}) for n in (0, 1))


def apply(raw, data):
    """(data with the characters clean that wear somebody else, [their numbers]); raw: the save this Prepare started from (nothing changed: as it is)."""
    if not ON or data == raw:
        return data, []
    z = C._section(data)
    on = []
    for n in (0, 1):
        try:
            if somebody(C._state(z, n), n):
                on.append(n)
        except ERRORS:
            continue
    t, who = _put(z, on)
    if not who:
        return data, []
    # checked on the result: parsed, only these values of these characters are others
    was, now = json.loads(z), json.loads(t)
    for n in who:
        for ent in was[PA.CODE]['$0x%08x' % C.SEC][PA.K_ENTS]:
            if PA._hash(ent['$key']) == PA.PEDS[n]:
                ent[CL.K_RPG].update({k: json.loads(v) for k, v in FIELDS.items() if k in ent[CL.K_RPG]})
    if was != now:
        return data, []
    return C._file(data, t), who
