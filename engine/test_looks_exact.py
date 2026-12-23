# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these lines and every other credit in this file.
"""Every look exactly by name (Characters, Trial, editor 2.1.8; the owner: "I want all my characters when we switch NPCs. They have
to work." "Don't add them randomly ... add them by name"; "check Save Garage how he's doing them"). engine/characters.py with
Save Garage 1.64.0's writer (engine/sgx164), engine/new_looks.py (ONE OF EACH, no barber colour in the place of the character's
own), engine/colour_rows.py (the hair colour's row out with the look's hair, and back). Real saves of this PC, read only; every
edit is in memory, nothing is written back or sent.

PART A, the data: Bella is exactly Mic Scripts' list (hair 9e2dd625 with its colour 45225f28, brows 59ba7f9e with 103632d5, lashes
  6fc9c623 with 72c83830, skin f9b17643 and e77a427d, lip colour 39ea9a83, three tattoos, make-up), nothing in the place of one;
  no look of the page has a barber colour its source does not have (Save Garage's table as he ships it, read in a fresh process,
  with new_looks_data FIXED; or the generated row); the colour kinds of the data name Lucia's 776b20b8 (brows) and 72c83830 (lashes).
  2.1.9: every look with hair of its own gets the barber's hair, each item the barber's with a row (A5); Bella's is long, straight
  and blonde (A6).
PART B, every look of the page on one of the saves (in turn), and the first 33, the 27 new ones and every 25th other one on all of
  them, without and (where it has some) with its clothes: it reads as that look and the same again changes nothing; every record
  with a face holds the look's head and no other, one eyes, at most one hairstyle and that one the look's, of every colour kind the
  look brings only its own kits (no colour of the player's or of another look beside them), every piece of the look in the base
  record with its state, no piece of another look; the outfit worn holds the look's drawn pieces with both pointers on it and the
  render cache has the entry of every one of them that has one (the head first of all: the face is drawn from there); "Back" with
  the kept copy gives the whole save back byte for byte; Save Doctor finds what it found before, nothing new.
  2.1.9 BARBER HAIR (characters.py; the owner's PS5, 2026-12-19: a look's own hair kit drew as a bald head with a bandana, the barber's
  rows drew): a look with the barber's hair (look_hair.of) has the barber's hairstyle row and, where the save has the row, its colour
  row (Jason: beard and beard colour too), the barber's hairstyle in every record with a face, one hair colour of the barber's, and its
  own hair kits (and Jason's own beard) in no look record and not in the outfit worn. 2.1.8 wanted the look's own hair kits there and
  both barber rows out: that rule stays for the looks without the barber's hair (the hidden ones).
PART C, one look after another: A, then B, then C, then the own look, with the copy kept before A, on 6 saves and both characters:
  each step reads as its look with no piece of the one before, and the end is the save, byte for byte.
PART D, the owner's Bella save (scratchpad bella-check/mod.sav, written by 2.1.3's Bella, with his copy of the own look of that
  slot from C:/Users/<you>/GTA6SaveEditor/own_looks, read only): Bella again gives exactly her face and body with the barber's hair
  (2.1.9: Straight Classic, Bleach Blonde; rows and kits), one of each colour; "Back" gives his own look of the copy; Save Doctor
  finds nothing new.
PART E (with --sg <Save Garage 1.64.0 checkout>): our write against Save Garage's own apply() (his charlooks, run in a process of
  its own) on 3 saves for the first 33 looks and every 20th other one of his: the character's PlayerAppearance entry differs only in
  what is ours on purpose: the pieces new_looks_data FIXED adds or takes out (each named), the player's own colours of a kind the
  look brings (ONE OF EACH), the clothes of the outfit worn (_wear: she keeps what she wore), and the order of Jason's beard
  (_tidy, Save Garage's issue 202), and (2.1.9) the barber's hair in the place of the look's own; every other difference is a failure.

Run: python -B engine/test_looks_exact.py [--sg <checkout>] [--bella <mod.sav>] [--quick]"""
import collections
import hashlib
import json
import os
import random
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import characters as C  # noqa: E402
import colour_rows as CR  # noqa: E402
import look_hair as LH  # noqa: E402
import money  # noqa: E402
import new_looks as N  # noqa: E402
import play_as as PA  # noqa: E402
import save_doctor as SD  # noqa: E402
from sgx import charlooksdata as CD  # noqa: E402
from sgx164 import barber as BB, charlooks as CL  # noqa: E402

PASS, FAIL = [], []
T0 = time.time()
SESSIONS = next(iter(sorted((Path.home() / 'GTA6SaveEditor' / 'consoles').glob('*/sessions'))), Path('-'))   # the PS5's sessions on this PC
# 12 real saves of the PC beside the 8 of testdata/learn: other games, other players, the owner's own (pick_saves of the work notes)
PICKED = ('20261216-170045/dec/sdimg_SAVEDATASARC0001/SARC0001', '20261216-170045/dec/sdimg_SAVEDATASARC0005/SARC0005',
          '20261216-192626/dec/sdimg_SAVEDATASARC0001/SARC0001', '20261205-234720/dec/sdimg_SAVEDATASARC0001/SARC0001',
          '20261204-224442/dec/sdimg_SAVEDATASARC0000/SARC0000', '20261204-181646/dec/sdimg_SAVEDATASARC0005/SARC0005',
          '20261203-220920/dec/sdimg_SAVEDATASARC0000/SARC0000', '20261202-201213/dec/sdimg_SAVEDATASARC0000/SARC0000',
          '20261201-181135/dec/sdimg_SAVEDATASARC0001/SARC0001', '20261130-171625/dec/sdimg_SAVEDATASARC0000/SARC0000',
          '20261129-202430/dec/sdimg_SAVEDATASARC0000/SARC0000', '20261127-102129/dec/sdimg_SAVEDATASARC0002/SARC0002')
BELLA = {'face': 'a392aad2 9489247f 9a20772d adb206b7 59ba7f9e 6fc9c623 f9b17643 e77a427d 83129b21 cbc16c0c',
         'hair': '9e2dd625 45225f28 103632d5 72c83830',
         'body': '6675a3a8 06bed6f8 3fb179c9 62edb869 0a4780c5 bc186131 55bc168d 53f9a174 8418f394 4f49ac80 01f83d44 78dbdd55 '
                 'e2cf81e3 3c70ef3c a5ae809c e98904df 39ea9a83 2f1b9ce7 a5c67adc'}


def check(ok, name, detail=''):
    (PASS if ok else FAIL).append(name)
    if not ok:
        print('FAIL', name, str(detail)[:600], flush=True)


def arg(name, default=None):
    return sys.argv[sys.argv.index(name) + 1] if name in sys.argv else default


def all_saves():
    out = []
    for d in (HERE / 'testdata' / 'learn', Path.home() / 'Desktop' / 'gta6-save-editor-main' / 'engine' / 'testdata' / 'learn'):
        got = sorted(d.glob('save0[1-8].dat')) if d.is_dir() else []
        if len(got) == 8:
            out = got
            break
    return out + [SESSIONS / x for x in PICKED if SESSIONS.is_dir() and (SESSIONS / x).is_file()]


def whole(b):
    """The save as money writes it (the zero bytes at the end as the game writes them)."""
    ents, secs, gaps, head, tail = money._load(b)
    return money._rebuild(head, [list(e) for e in ents], secs, gaps, tail)


_DOC = {}


def doctor(b):
    """Save Doctor's problems, as (id, kind) pairs."""
    key = hashlib.sha256(b).digest()
    if key not in _DOC:
        _DOC[key] = sorted((x.get('id'), x.get('kind')) for x in SD.scan(b).get('problems', []))
    return _DOC[key]


def rows_of(b, who):
    return {k: v['item'] for k, v in CR.rows(C._text_of(b, C.INV), who).items()}


def look_kits(inv, look):
    """Every kit the look may hold anywhere: its groups, clothes, worn pieces, and how an older version wrote it."""
    p = C._preset(inv, look)
    return {k for q in (p, p.get('was', {})) for part in (*CL.GROUPS, 'outfit', 'worn', 'pieces') for k, _ in q.get(part) or ()}


def own_hair(inv, look):
    """2.1.9 BARBER HAIR: the look's own hair kits (its hair group, and on Jason its own beard where the barber gives one) that are
    never written now, less what the barber writes itself."""
    who, p, bh = C.WHO[inv], C._preset(inv, look), LH.of(inv, look)
    if not bh:
        return set()
    out = {k for k, _ in p['hair']} | ({k for k, _ in p['face'] if LH.is_beard(who, k)} if bh.get('beard') else set())
    return out - LH.kits(inv, look) - set(CD.OWN[who])        # (the character's own strand colours stay: they are no look's)


def pieces(out, inv, look, clothes=False, prev=(), had=frozenset()):
    """What is wrong with the look on the save `out` (module text, PART B): [] when nothing. had: the kits of the own look's
    records of the save before (the player's own pieces that some looks have too stay where they were)."""
    who, p, bad = C.WHO[inv], C._preset(inv, look), []
    s = C._state(C._section(out), inv)
    mine, cw = look_kits(inv, look), bool(p.get('cw'))
    if p.get('whole'):                                       # Niko Bellic's recipe: its lists as the recipe holds them
        mine |= {k for ks in CL.NK.RECORDS.values() for k in ks}
    bh, gone = LH.of(inv, look), own_hair(inv, look) - set(had)     # 2.1.9 BARBER HAIR (module text, PART B; a kit the player's own
    #                                                                 look records had, a barber colour she bought, is hers)
    heads = {k for k, _ in p['face'] if C._role(who, k) == 'head'}
    styles = {bh['style']} if bh else {k for g in CL.GROUPS for k, _ in p[g] if CL.is_style_kit(who, k)}
    barber = LH.kits(inv, look) if bh else set()            # (2.1.9: what the barber writes, and the look as its writer gets it)
    written = LH.with_barber_beard(p, bh['beard']) if bh and bh.get('beard') else p
    kinds = N._brings_kinds(who, p)
    own_kits = C._LOOK_KITS[inv]                           # (kits that only a look puts on)
    for k in s['faces']:
        ids = [x for x, _ in s['kits'][k]]
        if {x for x in ids if C._role(who, x) == 'head'} != heads:
            bad.append(('heads', '%08x' % k, [x for x in ids if C._role(who, x) == 'head']))
        if sum(C._role(who, x) == 'eyes' for x in ids) != 1:
            bad.append(('eyes', '%08x' % k, [x for x in ids if C._role(who, x) == 'eyes']))
        st = [x for x in ids if CL.is_style_kit(who, x)]
        if len(st) > 1 or styles and st and not set(st) <= styles:
            bad.append(('hairstyles', '%08x' % k, st))
        if bh:                                               # its own hair is not written: one hair colour (the barber's), one beard
            for kind in ('colour', 'beardColour'):           # colour (the barber's), and of every colour kind the look brings: only its
                got = [x for x in ids if BB._kind(who, int(x, 16)) == kind]     # own kits where it writes that kind (face, body), else
                if len(got) > 1:                                                 # at most one (the player's own, as Lucia's brows colour
                    bad.append(('two of the barber\'s', kind, '%08x' % k, got))  # where the look's was in its hair)
            for kind in kinds if not cw else ():
                got = {x for x in ids if N.colour_kind(x) == kind} - barber
                theirs = {x for g in ('face', 'body') for x, _ in written[g] if N.colour_kind(x) == kind}
                if theirs and not got <= theirs or not theirs and len(got) > 1:
                    bad.append(('colour', kind, '%08x' % k, sorted(got - theirs)))
            if gone & set(ids):
                bad.append(('its own hair is in a look record', '%08x' % k, sorted(gone & set(ids))))
        elif not cw:
            for kind in kinds:
                got = {x for x in ids if N.colour_kind(x) == kind}
                theirs = {x for g in CL.GROUPS for x, _ in p[g] if N.colour_kind(x) == kind}
                if not got <= theirs:
                    bad.append(('colour', kind, '%08x' % k, sorted(got - theirs)))
        left = [x for x in ids if x in own_kits and x not in mine and x not in had]
        if left:
            bad.append(('a piece of another look', '%08x' % k, left[:6], prev))
    base = set(s['kits'][PA.BASE])
    want = {(x, y) for g in CL.GROUPS if not (bh and g == 'hair') for x, y in p[g] if x not in gone}
    if p.get('ownSkin'):
        want = set()
    if not want <= base:
        bad.append(('missing in the base record', sorted(x for x, _ in want - base)[:8]))
    if bh:                                                   # the barber's hairstyle, and Jason's barber beard, in its place (the barber
        need = {x for kind in ('style', 'beard') if bh.get(kind)     # keeps the state of the kit it swaps)
                for x in BB.BY_ID[who][kind][bh[kind]].get('pieces') or [BB.BY_ID[who][kind][bh[kind]]['wears']]}
        if not need <= {x for x, _ in base}:
            bad.append(('the barber\'s hair is missing in the base record', sorted(need - {x for x, _ in base})))
    worn = {x for x, _ in s['kits'][PA.MAIN]}
    drawn = {x for x, _ in p.get('worn') or ()} - (set() if clothes else {x for x, _ in p.get('outfit') or ()}) - gone   # (a working save's look
    #                                                         wears its clothes there too: only with them)
    if gone & worn:
        bad.append(('its own hair is worn', sorted(gone & worn)))
    if drawn and not drawn <= worn:
        bad.append(('not worn', sorted(drawn - worn)))
    if drawn and {PA._hash(s['ent'][PA.K_ACTIVE]), PA._hash(s['ent'][PA.K_PREF])} != {PA.MAIN}:
        bad.append('the pointers')
    cache = {e['$0x65121749']['$data'][2:] for e in s['ent'][PA.K_HEAD]}
    need = {x for x in drawn if x in CL.ALL_CACHE}
    if not need <= cache and not p.get('whole'):             # (the recipe's cache is its own text, CL.NK.CACHE)
        bad.append(('no drawing data', sorted(need - cache)))
    if heads & set(CL.ALL_CACHE) and not heads & cache:
        bad.append(('the head is not in the render cache', sorted(heads)))
    return bad


def undrawn(b, inv, look):
    """The clothes of that look (those that can show) that the outfit worn has without a drawing record in the save."""
    p, t = C._preset(inv, look), C._section(b)
    mine = {x for x, _ in (C._fit(inv, look)[0] if C._tried(p) else C._worn_too(inv, look))}
    drawn = set(map(CL._kitid, (CL.worn_state(t, C.WHO[inv])['cache'] or (None, []))[1]))
    return sorted((mine & {x for x, _ in C._state(t, inv)['kits'].get(PA.MAIN, [])}) - drawn)


def one(path, inv, look, clothes):
    """One look on one save, back with the copy (module text, PART B): [] or what failed; None when the save has no own look."""
    b = Path(path).read_bytes()
    who = C.WHO[inv]
    if C.read(b)[inv]['now'] != 'own':
        return None
    own = C.own(b, inv, tattoos=look == C.HOSTESS)           # 2.1.8: as own_looks.py keeps it for the JOH Hostess (her tattoo rows)
    if not own:
        return ['no copy of the own look']
    p, bad = C._preset(inv, look), []
    try:
        out, log = C.apply(b, [{'inv': inv, 'look': look, 'clothes': clothes, 'own': own}])
    except PA.PlayAsError as e:                              # (2.1.9: a refusal is a failure of its job, the other jobs still run)
        return [('refused', str(e))]
    r = C.read(out)[inv]
    if not clothes and r['clothes'] and r['again'] and r['now'] == look and undrawn(out, inv, look):
        # 2026-12-23: the save's own outfit wears the look's clothes already (Yolanda's scrubs trousers), put on by an older version without
        # their drawing data: to ask for the look once more is right, and doing so puts the data in and ends it
        o2, _ = C.apply(out, [{'inv': inv, 'look': look, 'clothes': True, 'own': own}])
        r2 = C.read(o2)[inv]
        if (r2['now'], r2['again'], r2['fell'], undrawn(o2, inv, look)) != (look, False, None, []):
            bad.append(('put on once more and still asked for', r2['now'], r2['again'], r2['fell'], undrawn(o2, inv, look)))
    elif (r['now'], r['again'], r['fell']) != (look, False, None):
        bad.append(('reads', r['now'], r['again'], r['fell']))
    if C.apply(out, [{'inv': inv, 'look': look, 'clothes': clothes, 'own': own}]) != (out, []):
        bad.append('the same again changes something')
    s0 = C._state(C._section(b), inv)
    had = {x for k in s0['faces'] for x, _ in s0['kits'][k]}
    bad += pieces(out, inv, look, clothes, had=had)
    hair = bool(CL.cuts_style(who, p, list(CL.GROUPS)) or inv == 1 and p['hair'])
    bh = LH.of(inv, look)
    if bh:                                                   # 2.1.9 BARBER HAIR: the barber's rows in (where the save had the row)
        if (C._row(out, who) or {}).get('item') != bh['style']:
            bad.append(('the barber\'s hairstyle row', (C._row(out, who) or {}).get('item'), bh['style']))
        for kind, item in LH.rows(inv, look).items():
            if kind in rows_of(b, who) and rows_of(out, who).get(kind) != item:
                bad.append(('the barber\'s row', kind, rows_of(out, who).get(kind), item))
        t0, t1 = C._text_of(b, C.INV), C._text_of(out, C.INV)
        if bh.get('beard') and C._beard_row(t0) and (C._beard_row(t1) or {}).get('item') != bh['beard']:
            bad.append(('the barber\'s beard row', C._beard_row(t1), bh['beard']))
    elif hair:
        if C._row(out, who) is not None:
            bad.append('the hairstyle row is still there')
        if own.get('more', {}).get('colourRow') and 'colour' in rows_of(out, who):
            bad.append('the hair colour row is still there')
    back, _ = C.apply(out, [{'inv': inv, 'look': 'own', 'own': own}])
    if back != whole(b):
        bad.append('back with the copy is not the same save')
    if doctor(out) != doctor(b):
        bad.append(('Save Doctor', sorted(set(doctor(out)) - set(doctor(b)))))
    return bad


def chain(path, inv, seq):
    """A, B, C, then the own look (module text, PART C)."""
    b = Path(path).read_bytes()
    if C.read(b)[inv]['now'] != 'own':
        return None
    own, cur, bad, prev = C.own(b, inv), b, [], 'own'
    s0 = C._state(C._section(b), inv)
    had = {x for k in s0['faces'] for x, _ in s0['kits'][k]}
    for look in seq:
        if look == C.HOSTESS:                                # 2.1.8: as own_looks.py adds her tattoo rows to the kept copy first
            own = C.with_tattoos(own, cur, inv) or own
        try:
            cur, _ = C.apply(cur, [{'inv': inv, 'look': look, 'clothes': False, 'own': own}])
        except PA.PlayAsError as e:                          # (2.1.9: a refusal is a failure of this chain)
            return bad + [('refused', look, str(e))]
        r = C.read(cur)[inv]
        if (r['now'], r['again']) != (look, False):
            bad.append(('reads', look, r['now'], r['again']))
        bad += [(look, x) for x in pieces(cur, inv, look, prev=prev, had=had)]
        prev = look
    back, _ = C.apply(cur, [{'inv': inv, 'look': 'own', 'own': own}])
    if back != whole(b):
        bad.append('back with the copy is not the same save')
    return bad


# ---- PART A ----

def part_a():
    p = C._preset(0, 'bella')
    check(all(sorted(x for x, _ in p[g]) == sorted(BELLA[g].split()) for g in CL.GROUPS) and all(y == CL.BASE for g in CL.GROUPS for _, y in p[g]),
          'A1 Bella: exactly Mic Scripts\' pieces by name, each at base (hair colour 45225f28, tattoos and make-up in)', {g: [x for x, _ in p[g]] for g in CL.GROUPS})
    check('f9eb6d74' not in {x for g in CL.GROUPS for x, _ in p[g]} and not N.D.NEW[-1][8].count('f9eb6d74'),
          'A2 Bella: no barber colour (Blonde Bleach 002, f9eb6d74) in the place of hers')
    check(N.colour_kind('45225f28') == 'hair' and N.colour_kind('103632d5') == 'brows' and N.colour_kind('72c83830') == 'lashes'
          and N.colour_kind('776b20b8') == 'brows', 'A3 the colour kinds: 45225f28 hair, 103632d5 and Lucia\'s 776b20b8 brows, 72c83830 lashes')
    # his table as he ships it, in a fresh process (characters.py changes it in memory)
    code = ('import sys, json; sys.path.insert(0, sys.argv[1]); from sgx164 import charlooks as CL; '
            'print(json.dumps({"%s/%s" % k: {g: [x for x, _ in p.get(g) or ()] for g in ("face", "hair", "body")} for k, p in CL.PRESETS.items()}))')
    his = json.loads(subprocess.run([sys.executable, '-I', '-B', '-c', code, str(HERE)], capture_output=True, text=True, check=True).stdout)
    sold = {k for w in CL.WHO for o in CL.BB.OFFER[w]['colour'] for k in [o['id']]} | {'%08x' % x for x in CL.BB.BC_ITEMS} | {
        '%08x' % x for v in CL.BB.BC_ITEMS.values() for x in v}
    bad, checked = [], 0
    for inv, i, sg, name, seen in C._TABLE:
        who, q = C.WHO[inv], C._preset(inv, i)
        key = '%s/%s' % (who, sg)
        if q.get('new'):
            row = next(x for x in N.D.NEW if x[1] == i)
            src = {g: [x[:8] for x in t.split()] for g, t in zip(CL.GROUPS, row[7:10])}
        elif key in his:
            out, more = N.D.FIXED.get(key, ('', ''))
            src = {g: [x for x in his[key][g] if x not in out.split()] for g in CL.GROUPS}
            src['face'] += [x[:8] for x in more.split()]
        else:
            continue
        checked += 1
        have = {x for g in CL.GROUPS for x, _ in q[g]}
        extra = sorted(x for x in have - {x for g in CL.GROUPS for x in src[g]} if x in sold)
        if extra and not q.get('cw') and i not in ('vicki',):
            bad.append((key, extra))
    check(not bad and checked > 1200, 'A4 no look of the page (%d read) has a barber colour its source (his table with FIXED, or the '
          'generated row) does not have' % checked, bad[:8])
    # 2.1.9 BARBER HAIR: the barber's hair of every look with hair of its own (engine/look_hair_data.py)
    miss, wrong = [], []
    for inv, i, *_ in C._TABLE:
        who, q = C.WHO[inv], C._preset(inv, i)
        styled = any(CL.is_style_kit(who, k) for k, _ in q['hair'])
        bh, why = LH.of(inv, i), LH.D.LEFT.get('%s/%s' % (who, i))
        if bh is None:                                       # left out only with why (look_hair_data LEFT): its hair is not drawn,
            # 2026-12-22 'ps5': the two demons of 2.1.21, proven on the PS5 with their own hair (tools/gen_look_hair.py PS5_OWN)
            if styled and not (why == 'hidden' and q.get('hidden') or why == 'recipe' and q.get('whole') or why == 'writer'
                               or why == 'ps5' and '%s/%s' % (who, i) in ('jason/lord_demon', 'lucia/demon_save')):
                miss.append('%s/%s' % (who, i))              # Niko Bellic's recipe, or the writer could not leave the hair out
            continue
        for kind, item in bh.items():
            o = BB.BY_ID[who][kind].get(item) or {}
            if o.get('source') != 'barber' or not o.get('row') or kind == 'beard' and len(o.get('pieces') or [o['wears']]) != 1:
                wrong.append(('%s/%s' % (who, i), kind, item))
    check(not miss and not wrong and sorted(set(LH.D.LEFT.values())) == ['hidden', 'ps5', 'recipe', 'writer'] and list(LH.D.LEFT.values()).count('writer') == 1
          and sorted(k for k, v in LH.D.LEFT.items() if v == 'ps5') == ['jason/lord_demon', 'lucia/demon_save'],
          'A5 every look with hair of its own gets the barber\'s hair, each a barber item with a row (beards: of one piece); left out only the '
          'hidden ones, Niko Bellic, Donnie 2 (the writer) and the two demons the PS5 showed with their own hair', (miss[:6], wrong[:6], LH.D.LEFT))
    bella = LH.of(0, 'bella')
    st = LH.D.STYLES.get(bella['style'], ('', ''))[1]
    check(st.startswith('hairlob_fr1_') and '_straight_l0' in st and int(st[-2:]) >= 8 and 'blonde' in BB.name(bella['colour']).lower()
          and LH.line(0, 'bella') == {'hair': 'Straight Classic, Bleach Blonde', 'parts': {'style': 'Straight Classic', 'colour': 'Bleach Blonde'}},
          'A6 the dancer Bella: a long straight barber style (hairlob_fr1_041_straight_l09 is hers) and a blonde colour', (st, LH.line(0, 'bella')))


# ---- PART D ----

def part_d(path):
    path = Path(path)
    b = path.read_bytes() if path.is_file() else b''
    copies = [c['look'] for f in sorted((Path.home() / 'GTA6SaveEditor' / 'own_looks').glob('*-lucia.json'))
              for c in json.loads(f.read_text('utf-8')).get('copies', []) if b and c['slot'] == 'sdimg_SAVEDATASARC0001'
              and c['look'].get('game') == C.game(b, 0)]
    if not copies:
        print('(the owner\'s Bella save or his kept copy is not on this PC: PART D skipped)')
        return
    copy = copies[-1]
    check(C.copy_ok(copy, 0) and copy['game'] == C.game(b, 0), 'D1 his copy of the own look of that slot is whole and of that game')
    r = C.read(b)[0]
    check((r['now'], r['again']) == ('bella', True), 'D2 his save reads as Bella, written by an older version (again)', r['now'])
    own = C.with_rest(copy, b, 0) or copy
    check(own['more'].get('colourRow', {}).get('item') == C._own_colours(0, {int(k, 16): C._kits({PA.K_KITS: json.loads(v)}) for k, v in copy['records'].items()})['colour'],
          'D3 the copy gets the colour row back with the colour its own look records say (2.1.3 changed only its colour and number)')
    out, log = C.apply(b, [{'inv': 0, 'look': 'bella', 'clothes': False, 'own': own}])
    r = C.read(out)[0]
    check(log and (r['now'], r['again']) == ('bella', False), 'D4 Bella again: it reads as Bella, nothing more to write', r)
    s = C._state(C._section(out), 0)
    ok = True
    # 2.1.9 BARBER HAIR (the owner's PS5, 2026-12-19: her own hair kit drew as a bald head with a bandana; the barber's rows drew): her
    # hair is the barber's "Straight Classic" e5b081a3 with "Bleach Blonde" f9eb6d74 (rows and kits), not her own 9e2dd625 with 45225f28
    # and 103632d5 (2.1.8's D5 and D6 wanted those and both rows out); Lucia's own brows and lashes colours stay, one of each
    for k in s['faces']:
        ids = [x for x, _ in s['kits'][k]]
        kinds = {kind: sorted(x for x in ids if N.colour_kind(x) == kind) for kind in ('brows', 'lashes')}
        ok &= all(len(v) <= 1 for v in kinds.values()) and [x for x in ids if CL.is_style_kit('lucia', x)] == ['e5b081a3'] \
            and [x for x in ids if BB._kind('lucia', int(x, 16)) == 'colour'] == ['f9eb6d74'] and not {'9e2dd625', '45225f28', '103632d5'} & set(ids)
    check(ok and not pieces(out, 0, 'bella'), 'D5 every record with her face: the barber\'s Straight Classic e5b081a3 and Bleach Blonde '
          'f9eb6d74, at most one brows and one lashes colour (Lucia\'s own), none of her own hair kits (9e2dd625, 45225f28, 103632d5)',
          pieces(out, 0, 'bella'))
    check((C._row(out, 'lucia') or {}).get('item') == 'e5b081a3' and rows_of(out, 'lucia').get('colour') == 'f9eb6d74',
          'D6 the barber\'s hairstyle and hair colour rows: Straight Classic, Bleach Blonde', (C._row(out, 'lucia'), rows_of(out, 'lucia')))
    check(doctor(out) == doctor(b), 'D7 Save Doctor finds nothing new')
    back, blog = C.apply(out, [{'inv': 0, 'look': 'own', 'own': own}])
    rb = C.read(back)[0]
    check(blog and blog[0].get('back') == 'copy' and rb['now'] == 'own' and C.mark(C._look(C._state(C._section(back), 0))) == C.mark(copy)
          and rows_of(back, 'lucia').get('colour') == own['more']['colourRow']['item'],
          'D8 back: his own look of the copy, record for record, and the colour row back', (blog, rb['now']))


# ---- PART E ----

SG_RUN = r'''
import sys, json, os
sys.path.insert(0, sys.argv[1])
import charlooks as L
b = open(sys.argv[2], 'rb').read()
for arg in sys.argv[4:]:
    who, pid = arg.split(':', 1)
    try:
        out, log = L.apply(b, {'experimental': True, who: {'preset': pid, 'parts': ['face', 'hair', 'body']}})
        open(os.path.join(sys.argv[3], '%s_%s.bin' % (who, pid)), 'wb').write(out)
    except Exception as e:
        open(os.path.join(sys.argv[3], '%s_%s.err' % (who, pid)), 'w').write('%s %s' % (type(e).__name__, e))
'''


def vs_sg(sg, path, jobs):
    """Our write against his on one save (module text, PART E): {(inv, look): [unexplained differences] or None (his refused)}."""
    b = Path(path).read_bytes()
    tmp = tempfile.mkdtemp()
    try:
        his = ['%s:%s' % (C.WHO[inv], C._SG[(inv, i)]) for inv, i in jobs]
        subprocess.run([sys.executable, '-I', '-B', '-c', SG_RUN, str(Path(sg) / 'engine'), str(path), tmp] + his, check=True, timeout=1800)
        res = {}
        for (inv, i), h in zip(jobs, his):
            who, pid = h.split(':', 1)
            f = Path(tmp) / ('%s_%s.bin' % (who, pid))
            if not f.is_file() or C.read(b)[inv]['now'] != 'own':
                res[(inv, i)] = None
                continue
            res[(inv, i)] = explain(b, f.read_bytes(), inv, i)
        return res
    finally:
        import shutil
        shutil.rmtree(tmp, ignore_errors=True)


def explain(b, sgb, inv, look):
    """The differences of our write against his that are not ours on purpose (module text, PART E)."""
    who, p = C.WHO[inv], C._preset(inv, look)
    own = C.own(b, inv)
    ours, _ = C.apply(b, [{'inv': inv, 'look': look, 'clothes': False, 'own': own}])
    s0, s1, s2 = (C._state(C._section(x), inv) for x in (b, sgb, ours))
    key = '%s/%s' % (who, C._SG[(inv, look)])
    out_, more = N.D.FIXED.get(key, ('', ''))
    added, gone = {x[:8] for x in more.split()}, set(out_.split())
    kinds = N._brings_kinds(who, p)
    own_cols = {x for x in {y for k in s0['faces'] for y, _ in s0['kits'][k]} if N.colour_kind(x) in kinds}
    pref = PA._hash(s0['ent'][PA.K_PREF])
    clothes = {x for x, _ in s0['kits'].get(pref, [])} | {x for x, _ in s0['kits'].get(PA.MAIN, [])}
    if C._SG[(inv, look)] in N.D.STORY.split():               # people of the story with their body (new_looks STORY): his 'people'
        own_cols |= {x for k in s0['faces'] for x, _ in s0['kits'][k] if CL.group_of(who, x) == 'body'}   # look keeps the player's
    if LH.of(inv, look):                                      # 2.1.9 BARBER HAIR: his write has the look's own hair (and Jason's beard),
        gone |= own_hair(inv, look)                           # ours the barber's in the place of the player's own hair
        added |= LH.kits(inv, look) | {x for k in s0['faces'] for x, _ in s0['kits'][k] if CL.group_of(who, x) == 'hair'}
    bad = []
    for k in sorted(set(s1['kits']) | set(s2['kits'])):
        a, z = s1['kits'].get(k, []), s2['kits'].get(k, [])
        if a == z:
            continue
        sa, sz = {x for x, _ in a}, {x for x, _ in z}
        ok_more = added | (clothes if k == PA.MAIN else set())
        ok_less = gone | own_cols | (clothes if k == PA.MAIN else set())
        if not (sz - sa <= ok_more and sa - sz <= ok_less):
            bad.append(('%08x' % k, 'ours only', sorted(sz - sa - ok_more), 'his only', sorted(sa - sz - ok_less)))
        elif sa == sz and who != 'jason':
            bad.append(('%08x' % k, 'another order'))
    c1 = {e['$0x65121749']['$data'][2:] for e in s1['ent'][PA.K_HEAD]}
    c2 = {e['$0x65121749']['$data'][2:] for e in s2['ent'][PA.K_HEAD]}
    if not (c2 - c1 <= added | clothes and c1 - c2 <= gone | clothes):
        bad.append(('cache', sorted(c2 - c1 - added - clothes), sorted(c1 - c2 - gone - clothes)))
    e1 = {e['$0x65121749']['$data'][2:]: json.dumps(e, sort_keys=True) for e in s1['ent'][PA.K_HEAD]}
    e2 = {e['$0x65121749']['$data'][2:]: json.dumps(e, sort_keys=True) for e in s2['ent'][PA.K_HEAD]}
    ours_ = set(N.D.DRAW_SHA)                                 # the drawing records of new_looks (DRAW: heads whose record named no group)
    other = [x for x in set(e1) & set(e2) if x != '00000000' and e1[x] != e2[x] and x not in ours_]
    if other:
        bad.append(('a cache entry of another text', sorted(other)))
    return bad


def main():
    quick = '--quick' in sys.argv
    parts = arg('--parts', 'ABCDE')                           # (to run some of them again)
    saves = all_saves()
    print('%d saves' % len(saves), flush=True)
    if 'A' in parts:
        part_a()
        print('PART A done (%d s)' % (time.time() - T0), flush=True)
    if 'D' in parts:
        part_d(arg('--bella', str(HERE.parent.parent / 'bella-check' / 'mod.sav')))
        print('PART D done (%d s)' % (time.time() - T0), flush=True)
    jobs = []
    table = list(C._TABLE)
    key = [x[:2] for x in table[:33]] + [(inv, i) for inv, i, *_ in table if C._preset(inv, i).get('new')]
    for n, (inv, i, *_rest) in enumerate(table):
        on = saves if (inv, i) in key or n % 25 == 0 else [saves[n % len(saves)]]
        if quick:
            on = on[:1]
        for f in on:
            for cl in ((False, True) if C._worn_too(inv, i) or C._preset(inv, i).get('ownBody') else (False,)):
                jobs.append((str(f), inv, i, cl))
    if 'B' not in parts:
        jobs = []
    print('PART B: %d jobs' % len(jobs), flush=True)
    seen = collections.Counter()
    with ProcessPoolExecutor(max_workers=max(2, min(14, (os.cpu_count() or 4) // 2))) as ex:
        for job, bad in zip(jobs, ex.map(one, *zip(*jobs), chunksize=4)):
            if bad is None:
                seen['skipped (no own look)'] += 1
                continue
            seen['run'] += 1
            check(not bad, 'B %s on %s %s (%s)' % (job[2], C.NAME[job[1]], 'with its clothes' if job[3] else 'without', Path(job[0]).name), bad)
    print('PART B done: %s (%d s)' % (dict(seen), time.time() - T0), flush=True)
    rnd = random.Random(218)
    cjobs = [] if 'C' in parts else None
    for f in saves[:6] if cjobs is not None else ():
        for inv in (0, 1):
            ids = [i for n, i, *_ in table if n == inv and not C._preset(inv, i).get('whole')]
            cjobs.append((str(f), inv, tuple(rnd.sample(ids, 3))))
    if cjobs:
        with ProcessPoolExecutor(max_workers=12) as ex:
            for job, bad in zip(cjobs, ex.map(chain, *zip(*cjobs))):
                if bad is not None:
                    check(not bad, 'C %s then %s then %s, then the own look, on %s (%s)' % (*job[2], C.NAME[job[1]], Path(job[0]).name), bad)
        print('PART C done (%d s)' % (time.time() - T0), flush=True)
    sg = arg('--sg')
    if 'E' in parts and sg and Path(sg, 'engine', 'charlooks.py').is_file():
        his = [(inv, i) for inv, i, sgid, *_ in table if not C._preset(inv, i).get('new') and not C._preset(inv, i).get('whole')]
        pick = [x for n, x in enumerate(his) if n < 33 or n % 20 == 0]
        n_ok = n_his_refused = 0
        for f in saves[:3]:
            for inv in (0, 1):
                got = vs_sg(sg, f, [x for x in pick if x[0] == inv])
                for (inv_, i), bad in got.items():
                    if bad is None:
                        n_his_refused += 1
                        continue
                    n_ok += not bad
                    check(not bad, 'E %s on %s (%s): ours as his but for what is ours on purpose' % (i, C.NAME[inv_], f.name), bad)
        print('PART E done: %d compared, %d without his write (%d s)' % (n_ok, n_his_refused, time.time() - T0), flush=True)
    else:
        print('(no --sg <Save Garage 1.64.0 checkout>: PART E skipped)')
    print('%d passed, %d failed (%d s)' % (len(PASS), len(FAIL), time.time() - T0))
    sys.exit(1 if FAIL else 0)


if __name__ == '__main__':
    main()
