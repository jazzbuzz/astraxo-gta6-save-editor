# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
"""2.1.17 LOOK CLOTHES THAT SHOW (Trial, engine/characters.py with engine/npcwear.py): Character Swap's "with their clothes" for a look
whose clothes nobody has seen work puts on only the clothes that have a drawing record, the way NPC clothes puts a piece on, and
leaves the others out (the player's own clothes stay there). About 20 real saves of this PC, newest first (the editor's decrypted
downloads under ~/GTA6SaveEditor/consoles; a .secrets folder and config.json are never opened), READ ONLY: every edit is made in
memory, nothing is written back or sent, no PS5 is contacted.

  A  no save: looks() 'fit' {show, of} of every look whose clothes nobody has seen work is this test's own count of its clothes
     that npcwear has a record for on that body (one a slot); Dook 7 of 7, Bella 0 of 8; such a look with none has no clothes to
     put on (_dressed); Build from IDs marks each clothes piece 'shows'; the page's demo (ui/mock.js) has the same numbers.
  B  Jason as Dook with his own outfit, his own look kept first (as app.py keeps it), on every save: all 7 of Dook's pieces worn
     with npcwear's record and their row marked worn; each record once in the cache, entries 0..11 and 22 as they were, never more
     than 45 entries, and with 12..21 full records past entry 22 (also on a save whose 12..21 is filled on purpose first); his
     other clothes as they were where Dook has no piece; it reads as Dook with his clothes, nothing to put on again; the log says
     which went on; the same again changes nothing; "Back to Jason" with the kept copy gives the save back byte for byte; only
     PlayerAppearance and the inventory change, in the inventory only Jason's, and in his wardrobe only the rows of Dook's pieces
     (added at the end, or marked) and the worn marks; no row taken out; without the copy the clothes stay, with their records.
  C  looks with some clothes without a record (Bush, Andres, Hulk; Lucia's Andrea; Lucia's uncle, whose one piece that can show is
     Niko's cargo pants 0e88fd75, for which the look writer has a record of its own, the one Niko's look writes: it takes the place
     of npcwear's, one record, characters._drawn): only those with one go on, the left-out list is right (names as Build from IDs
     shows them, else the code); where npcwear refuses (the item cap of a save) the look goes on without them and the log says
     why; a look with none (Billy): with clothes is byte for byte without.
  D  Build from IDs with clothes (Dook's face and four of his pieces, Cal's hair, one piece with no record): the four on, the
     fifth left out, the same again nothing, back byte for byte; the editor's own Prepare (money.patch with the page's change).
  E  byte for byte what editor 2.1.16 writes (its engine from this repository, commit fd5f853, in a folder of its own, run apart,
     both engines with the same random numbers): the working saves' looks (Mandy, Vicki, Sexyy Red, Valentina, Nicole) with and
     without their clothes, Niko Bellic's recipe, Kodak's chain, and the looks of C without their clothes; and (review of 69080f3)
     back to Lucia and Lucia to Vicki with the copy, from Mandy, and from Mandy with a cap from NPC clothes on top (G's saves).
     Skipped (said) where git or that commit is not there. 2.1.17 CLEAN REFUSAL: a look on a save whose inventory of that character
     sgx's reader refuses is refused by both, now with 'inventory' where 2.1.16 said 'layout' (exactly that may differ).
     2.2.0 THE NEW FACE SHOWS (on purpose, game_face.py): a choice has one more step at its end. What is compared is what 2.1.16
     writes with exactly that step on it (faced), byte for byte, so nothing but that step may differ.
  F  the app's words for the Upload step (app._fit_said), with the piece a refusal named.
  G  the review of 69080f3: each row a look's clothes add has the GUID made from the game, the character, the piece and its slot
     (characters._fit_guid); back with the copy and a look switch take out only such rows: a cap from NPC clothes (one the game
     also sells) put on over Jason as Dook, or over Lucia as Mandy, stays (it went before), and the wardrobe check lets only such
     rows come or go (_look_rows_only); Jason in a saved outfit that 9d26590d does not hold, with a piece of Bush's that cannot
     show: Bush goes on, the same again changes nothing, back byte for byte (_old_clothes); body sliders alone on Dook with his
     clothes change only the sliders; the item cap is the Prepare's (apply's items_max, money.patch's policy); a record of one of
     Dook's pieces in the game's part of the cache: the look goes on without the clothes and that piece is named.

Run: python -I -B -X utf8 engine/test_lookfit.py      (some minutes)"""
import glob
import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import time
from pathlib import Path

T0 = time.time()
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import characters as C  # noqa: E402
import money as M  # noqa: E402
import neon_outfits as NO  # noqa: E402
import npc_ids as I  # noqa: E402
import npcwear as N  # noqa: E402
from sgx164 import charlooks as CL  # noqa: E402

OK, BAD = [], []
OLD = 'fd5f853'                                              # editor 2.1.16 (this branch's base)


def check(ok, name, detail=''):
    (OK if ok else BAD).append(name)
    print(('PASS ' if ok else 'FAIL ') + name + ('' if ok else ' ' + str(detail)[:400]), flush=True)


def saves(most=20, inv=1):
    """The newest real saves of this PC, each once, whose Jason (inv 1; Lucia: 0) can take a look (characters.read: no problem, own
    look)."""
    home = Path.home()
    found = glob.glob(str(home / 'GTA6SaveEditor' / 'consoles' / '*' / 'sessions' / '*' / 'dec' / 'sdimg_SAVEDATASARC*' / 'SARC*'))
    found = [f for f in found if '.secrets' not in f and os.path.basename(f).lower() != 'config.json' and os.path.isfile(f)]
    seen, out = set(), []
    for f in sorted(found, key=os.path.getmtime, reverse=True):
        b = Path(f).read_bytes()
        h = hashlib.sha256(b).hexdigest()
        if b[:4] != b'JSAV' or h in seen:
            continue
        seen.add(h)
        try:
            r = C.read(b)
        except Exception:                                    # noqa: BLE001 - not a save the editor reads
            continue
        if len(r) == 2 and r[inv]['problem'] is None and r[inv]['now'] == 'own':
            out.append((h[:10], f, b))
        if len(out) >= most:
            break
    return out


def whole(b):
    """The save as the editor writes any save back unchanged (money._rebuild: the game's zero padding)."""
    ents, secs, gaps, head, tail = M._load(b)
    return M._rebuild(head, [list(e) for e in ents], secs, gaps, tail)


def sections(b):
    ents, secs, *_ = M._load(b)
    return [e[0] for e in ents], secs


def look_sec(b):
    ids, secs = sections(b)
    return secs[ids.index(N.SEC_LOOKS)]


def inv_sec(b):
    ids, secs = sections(b)
    return secs[ids.index(N.SEC_INV)]


def state(b, who):
    """(the kits of the record each pointer names: active, preferred; the worn record 9d26590d's kits; the cache's entries)"""
    t = look_sec(b)
    st = CL.worn_state(t, who)
    m = CL._entry(t, who)
    recs = {}
    for ra, _ in N.fl.elements(t, m[CL.K_SAVED][0]):
        rm = {k: (vs, ve) for k, vs, ve in N.fl.members(t, ra)}
        if '$key' in rm and CL.K_KITS in rm and t[rm[CL.K_KITS][0]] == ord('['):
            key = t[slice(*rm['$key'])].decode().strip('"')[2:]
            recs[key] = [(CL.KIT.fullmatch(t[a:z]).group(1).decode(), CL.KIT.fullmatch(t[a:z]).group(2).decode()) for a, z in N.fl.elements(t, rm[CL.K_KITS][0])]
    act, pref = (st['ptr'].get(k, (None, None))[1] for k in (CL.K_ACTIVE, CL.K_LAST))
    return recs.get(act) or [], recs.get(pref) or [], st['kits'][1], st['cache'][1]


def rows(b, n):
    return NO._closet(M._invs(inv_sec(b))[n], n)['rows']


def fit_own(inv, clothes):
    """This test's own reading of which clothes can show: [(kit, state)] of the pieces npcwear has a record for on this body, one
    a wardrobe slot, at the look's state where the record has it, else base; and the others."""
    who, on, out, slots = C.WHO[inv], [], [], set()
    for k, st in clothes:
        p = N.PIECES.get(k)
        if p and p['body'] == who and p['slot'] not in slots:
            on.append((k, st if st in p['states'] else N.BASE))
            slots.add(p['slot'])
        else:
            out.append((k, st))
    return on, out


W = N.written()

# ------------------------------------------------------------------------------------------------- A
LOOKS = C.looks()
bad = []
for l in LOOKS:
    p = C._preset(l['inv'], l['id'])
    tried = l.get('try') and not l.get('ownBody')
    if tried:
        on, out = fit_own(l['inv'], C._worn_too(l['inv'], l['id']))
        if l.get('fit') != {'show': len(on), 'of': len(on) + len(out)}:
            bad.append((l['id'], l.get('fit'), len(on), len(out)))
        if C._dressed(l['inv'], l['id'], True) != bool(on):
            bad.append((l['id'], 'dressed'))
    elif 'fit' in l:
        bad.append((l['id'], 'fit on a look whose clothes are known (or none)'))
byid = {(l['inv'], l['id']): l for l in LOOKS}
some = [l for l in LOOKS if l.get('fit', {}).get('show')]
check(not bad and byid[(1, 'dook')]['fit'] == {'show': 7, 'of': 7} and byid[(0, 'bella')]['fit'] == {'show': 0, 'of': 8}
      and len(some) >= 50 and all(byid[(0, i)].get('fit') is None for i in ('mandy', 'vicki', 'sexyy_red', 'valentina', 'nicole'))
      and byid[(1, 'hitman')].get('fit') is None and byid[(1, 'tal_kb')].get('fit') is None,
      "A: looks() 'fit' {show, of} of every look whose clothes nobody saw work = this test's count of its clothes with a record (one a "
      "slot); Dook 7 of 7, Bella 0 of 8, %d looks with some; none on the working saves' looks, Niko's recipe, Kodak's chain" % len(some), bad[:8])
check(C._dressed(1, 'billy', True) is False and C._dressed(1, 'dook', True) is True and C._dressed(1, 'dook', False) is False
      and C._dressed(0, 'vicki', True) is True and C._dressed(1, 'hitman', False) is True,
      'A: a look with none of its clothes that can show has no clothes to put on; the others as asked (Niko always)')
dook = [tuple(x) for x in C._worn_too(1, 'dook')]
billy0 = tuple(C._worn_too(1, 'billy')[0])
text = ' '.join('0x%s' % k for k, _ in dook) + ' 0x%s' % billy0[0]
rd = I.read('jason', text)
sh = {x['id']: x.get('shows') for x in rd['pieces'] if x['cat'] == 'clothes'}
check(sh == dict({k: True for k, _ in dook}, **{billy0[0]: False}),
      "A: Build from IDs: each clothes piece says whether it can show ('shows'): Dook's 7 yes, Billy's bracelet no", sh)
mock = (HERE.parent / 'ui' / 'mock.js').read_text('utf-8')
mfit = json.loads(mock.split('const CH_FIT = ', 1)[1].split(';\n', 1)[0]) if 'const CH_FIT = ' in mock else {}
check(mfit and all(byid.get((inv, k), {}).get('fit') == {'show': v[0], 'of': v[1]} for k, v in mfit.items() for inv in (0, 1) if (inv, k) in byid)
      and mfit.get('dook') == [7, 7], "A: the page's demo (ui/mock.js CH_FIT) has the engine's numbers", mfit)

# ------------------------------------------------------------------------------------------------- B
S = saves(20)
print('saves: %d (%.0f s)' % (len(S), time.time() - T0), flush=True)
check(len(S) >= 15, 'about 20 real saves of this PC were found', len(S))
DOOK_ON = fit_own(1, dook)[0]
D_SLOTS = {N.PIECES[k]['slot'] for k, _ in DOOK_ON}
names = [[k, N.PIECES[k]['name']] for k, _ in DOOK_ON]


def only_pa_inv(tag, b, out, inv=1):
    (i1, s1), (i2, s2) = sections(b), sections(out)
    check(i1 == i2 and all(x == y for k, x, y in zip(i1, s1, s2) if k not in (N.SEC_LOOKS, N.SEC_INV)),
          '%s: only PlayerAppearance and the inventory change' % tag)
    check(M._invs(inv_sec(b))[1 - inv] == M._invs(inv_sec(out))[1 - inv], "%s: %s's inventory stays" % (tag, C.NAME[1 - inv]))


def dook_checks(tag, b, deep=True):
    copy = C.own(b, 1)
    act0, pref0, worn0, c0 = state(b, 'jason')
    r0 = rows(b, 1)
    out, log = C.apply(b, [{'inv': 1, 'look': 'dook', 'clothes': True, 'own': copy}])
    act1, pref1, worn1, c1 = state(out, 'jason')
    me = log[0] if log else {}
    check(len(log) == 1 and me.get('clothes') is True and me.get('fit') == {'on': names, 'out': []},
          '%s: the log: Dook with his clothes, all 7 pieces went on (named), none left out' % tag, me.get('fit'))
    nw = {o['kit']: o for o in ({x['inv']: x for x in N.read(out, legs=False)}[1]['on'])}
    check(all(k in nw and nw[k]['state'] == st and nw[k]['record'] == 'same' and nw[k]['row'] == 'worn' for k, st in DOOK_ON)
          and act1 == worn1 and set(DOOK_ON) <= set(worn1),
          "%s: Dook's 7 pieces worn (the record both pointers name), each with npcwear's record and its row marked worn" % tag,
          {k: nw.get(k) for k, _ in DOOK_ON})
    recs = [i for i, e in enumerate(c1) if CL._kitid(e) in dict(DOOK_ON)]
    check(all(c1.count(W[k]) == 1 and sum(CL._kitid(e) == k for e in c1) == 1 for k, _ in DOOK_ON) and c1[:12] == c0[:12] and c1[22] == c0[22]
          and len(c1) <= N.CACHE_MAX and (not any(i > 22 for i in recs) or N.BLANK not in c1[12:22]),
          '%s: each record once, as written; entries 0..11 and 22 as they were; at most 45 entries; records past entry 22 only with '
          '12..21 full (%d of 7 past 22 here)' % (tag, sum(i > 22 for i in recs)), (len(c1), recs))
    own = {x['item']: x['slot'] for x in r0}
    mine = [x for x in pref0 if CL.group_of('jason', x[0]) is None and not CL.shop_piercing(x[0]) and int(x[0], 16) in own
            and '%08x' % own[int(x[0], 16)] not in D_SLOTS]
    check(all(x in worn1 for x in mine), "%s: his other clothes as they were where Dook has no piece (%d)" % (tag, len(mine)),
          [x for x in mine if x not in worn1])
    r = {x['inv']: x for x in C.read(out)}[1]
    check((r['now'], r['clothes'], r['again'], r['problem']) == ('dook', True, False, None),
          '%s: it reads as Dook with his clothes, nothing to put on again' % tag, (r['now'], r['clothes'], r['again']))
    only_pa_inv(tag, b, out)
    r1 = rows(out, 1)
    by1 = {x['guid']: x for x in r1}
    kept_rows = all(x['guid'] in by1 and (by1[x['guid']]['item'], by1[x['guid']]['slot'], by1[x['guid']]['qty'], by1[x['guid']]['where'])
                    == (x['item'], x['slot'], x['qty'], x['where']) for x in r0)
    new = [x for x in r1 if x['guid'] not in {y['guid'] for y in r0}]
    had = {x['item'] for x in r0}
    want_new = [(int(k, 16), int(N.PIECES[k]['slot'], 16), int(st, 16)) for k, st in DOOK_ON if int(k, 16) not in had]
    check(kept_rows and len(r1) == len(r0) + len(new) and [(x['item'], x['slot'], x['state']) for x in new] == want_new and all(x['worn'] for x in new)
          and [x['row'] for x in new] == list(range(len(r0), len(r1)))
          and all(sum(1 for x in r1 if x['item'] == int(k, 16)) == 1 for k, _ in DOOK_ON)
          and all(sum(1 for x in r1 if '%08x' % x['slot'] == s and x['worn']) == 1 for s in D_SLOTS),
          "%s: Jason's wardrobe: every row stays (none taken out), a row for each of Dook's pieces he did not own, at the end, marked "
          "worn with its state; one worn row a slot of Dook's" % tag, ([(x['item'], x['slot'], x['state']) for x in new], want_new))
    g = C.game(b, 1)                                         # review of 69080f3: the way back knows these rows by their GUID
    check(bool(g) and all(x['guid'] == C._fit_guid(g, 'jason', x['item'], x['slot']) for x in new)
          and not any(x['guid'] == C._fit_guid(g, 'jason', x['item'], x['slot']) for x in r0),
          "%s: each row Dook's clothes added has the GUID made from the game, Jason, the piece and its slot (characters._fit_guid); no "
          "row of before has one" % tag, [(x['guid'], x['item']) for x in new])
    again = C.apply(out, [{'inv': 1, 'look': 'dook', 'clothes': True, 'own': copy}])
    check(again == (out, []), '%s: the same again changes nothing' % tag, again[1])
    back, blog = C.apply(out, [{'inv': 1, 'look': 'own', 'own': copy}])
    check(back == whole(b) and blog and blog[0].get('back') == 'copy', '%s: "Back to Jason" with the kept copy: the save byte for byte' % tag)
    if deep:
        start, slog = C.apply(out, [{'inv': 1, 'look': 'own'}])
        nws = {o['kit']: o for o in ({x['inv']: x for x in N.read(start, legs=False)}[1]['on'])}
        check(slog and slog[0].get('back') == 'start' and C.read(start)[1]['now'] == 'own'
              and all(nws.get(k, {}).get('record') == 'same' and nws[k]['row'] == 'worn' for k, _ in DOOK_ON),
              '%s: back without a copy: his own face, Dook\'s clothes stay on with their records (as every look\'s clothes)' % tag)
    return out


done = 0
for k, (h, f, b) in enumerate(S):
    t = time.time()
    try:
        dook_checks('B save %s' % h, b, deep=k < 6)
        done += 1
    except Exception as e:                                   # noqa: BLE001
        check(False, 'B save %s: Jason as Dook could not be checked' % h, repr(e)[:300])
    print('  %2d %s  %.1f s' % (k + 1, h, time.time() - t), flush=True)
check(done >= 15, 'B: Jason as Dook with his own outfit on %d real saves' % done)

# a save whose 12..21 is full of another piece's entries before the look: Dook's records go past entry 22
h, f, b = S[0]
ents, secs, gaps, head, tail = M._load(b)
ia = M._sec(ents, N.SEC_LOOKS)
st = CL.worn_state(secs[ia], 'jason')
spans = list(N.fl.elements(secs[ia], st['cache'][0][0]))
filler = N.BLANK.replace(b'0x00000000', b'0x12345678', 1)
s2 = list(secs)
s2[ia] = M._splice(secs[ia], [(spans[i][0], spans[i][1], filler) for i in range(12, 22) if st['cache'][1][i] == N.BLANK])
fullb = M._rebuild(head, [list(e) for e in ents], s2, gaps, tail)
try:
    out = dook_checks('B save %s, 12..21 filled first' % h, fullb, deep=False)
    c1 = state(out, 'jason')[3]
    check(sum(1 for i, e in enumerate(c1) if i > 22 and CL._kitid(e) in dict(DOOK_ON)) >= 1 and N.BLANK not in c1[12:22],
          "B: 12..21 full: Dook's records go past entry 22 (npcwear's PAST ENTRY 22)", [CL._kitid(e) for e in c1])
except Exception as e:                                       # noqa: BLE001
    check(False, 'B: the save with 12..21 filled could not be checked', repr(e)[:300])

# ------------------------------------------------------------------------------------------------- C
# the pieces of npcwear for which the look writer has another record of its own (charlooks ALL_CACHE): Niko's cargo pants and
# sneakers; the look writer puts its own in the place of npcwear's (characters._drawn)
LW_OWN = {k for k in N.PIECES if k in CL.ALL_CACHE and CL.ALL_CACHE[k] != W[k]}
check(LW_OWN == {'0e88fd75', 'c13e6c56'}, 'C: the look writer has another record of its own for two pieces of npcwear only (Niko\'s cargo pants and sneakers)', sorted(LW_OWN))


def drawn_ok(out, inv, k, o):
    """o (npcwear.read's row for the piece k): its record npcwear's, or for LW_OWN the look writer's own, once in the cache."""
    have = [e for e in CL.worn_state(look_sec(out), C.WHO[inv])['cache'][1] if CL._kitid(e) == k]
    return o['record'] == 'same' or k in LW_OWN and o['record'] == 'other' and have == [CL.ALL_CACHE[k]]


def some_checks(tag, b, inv, look):
    copy = C.own(b, inv) if C.read(b)[inv]['now'] == 'own' else None
    clothes = [tuple(x) for x in C._worn_too(inv, look)]
    on, out_ = fit_own(inv, clothes)
    act0, pref0, worn0, c0 = state(b, C.WHO[inv])
    out, log = C.apply(b, [{'inv': inv, 'look': look, 'clothes': True, 'own': copy}])
    me = log[0] if log else {}
    fit = me.get('fit') or {}
    said_out = [[k, (N.PIECES[k]['name'] if k in N.PIECES else (I.piece(C.WHO[inv], k).get('name') or k.upper()))] for k, _ in out_]
    check(fit.get('on') == [[k, N.PIECES[k]['name']] for k, _ in on] and fit.get('out') == said_out,
          '%s: the log names the %d that can show and the %d left out (names as Build from IDs shows them, else the code)' % (tag, len(on), len(out_)), fit)
    r = C.read(out)[inv]
    if fit.get('why'):
        check(me.get('clothes') is False and r['now'] == look and not r['clothes'] and fit['why'] in ('items_limit', 'not_worn', 'saved_differs', 'row_conflict', 'no_cache_room', 'too_many'),
              '%s: npcwear refused its clothes (%s): the look goes on without them, the log says why' % (tag, fit['why']))
    else:
        worn1 = state(out, C.WHO[inv])[2]
        nw = {o['kit']: o for o in ({x['inv']: x for x in N.read(out, legs=False)}[inv]['on'])}
        check(me.get('clothes') is True and r['now'] == look and r['clothes'] and set(on) <= set(worn1)
              and all(drawn_ok(out, inv, k, nw[k]) and nw[k]['row'] == 'worn' for k, _ in on)
              and not ({k for k, _ in out_} - {k for k, _ in worn0}) & {k for k, _ in worn1},
              '%s: only those that can show go on, each with its record and row; none of the left-out ones' % tag, (on, worn1))
        if {k for k, _ in on} & LW_OWN:
            check(all(nw[k]['record'] == 'other' for k, _ in on if k in LW_OWN), '%s: Niko\'s piece with the look writer\'s own record (one, in '
                  'the place of npcwear\'s)' % tag, [(k, nw[k]['record']) for k, _ in on])
    check(C.apply(out, [{'inv': inv, 'look': look, 'clothes': True, 'own': copy}]) == (out, []), '%s: the same again changes nothing' % tag)
    if copy:
        check(C.apply(out, [{'inv': inv, 'look': 'own', 'own': copy}])[0] == whole(b), '%s: back with the kept copy: byte for byte' % tag)
    only_pa_inv(tag, b, out, inv)


for k, (h, f, b) in enumerate(S[:3]):
    for inv, look in ((1, 'bush'), (1, 'andres'), (1, 'kyle_monster'), (0, 'andrea'), (1, 'lucias_uncle')):
        if C.read(b)[inv]['problem'] or C.read(b)[inv]['now'] not in ('own', 'mixed'):
            continue                                     # (a save whose Lucia has a look of another tool on: not this test's matter)
        try:
            some_checks('C save %s, %s' % (h, look), b, inv, look)
        except C.PlayAsError as e:                           # refused: so it must be without its clothes too (not this test's matter:
            try:                                             # e.g. the barber's hair of a look on an inventory it cannot read)
                C.apply(b, [{'inv': inv, 'look': look, 'clothes': False}])
                why = None
            except C.PlayAsError as e2:
                why = str(e2)
            check(why == str(e), 'C save %s, %s: refused (%s) with its clothes only where it is refused without them too' % (h, look, e), why)
        except Exception as e:                               # noqa: BLE001
            check(False, 'C save %s, %s: could not be checked' % (h, look), repr(e)[:300])
    with_, wl = C.apply(b, [{'inv': 1, 'look': 'billy', 'clothes': True}])
    without = C.apply(b, [{'inv': 1, 'look': 'billy', 'clothes': False}])[0]
    check(with_ == without and wl and wl[0]['clothes'] is False and 'fit' not in wl[0],
          'C save %s: Billy (none of his 6 pieces can show): with clothes is byte for byte without; the log says no clothes' % h)

# ------------------------------------------------------------------------------------------------- D
dk, cal = C._preset(1, 'dook'), C._preset(1, 'cal')
npc = {'face': [list(x) for x in dk['face']], 'hair': [list(x) for x in cal['hair']], 'body': [list(x) for x in dk['body']],
       'outfit': [list(x) for x in dook[:4]] + [list(billy0)], 'name': 'Dook from IDs'}
p = I.custom('jason', npc)
on_d, out_d = fit_own(1, [tuple(x) for x in p['outfit']])
for k, (h, f, b) in enumerate(S[:3]):
    try:
        copy = C.own(b, 1)
        out, log = C.apply(b, [{'inv': 1, 'look': 'npc', 'npc': npc, 'clothes': True, 'own': copy}])
        me = log[0] if log else {}
        worn1 = state(out, 'jason')[2]
        nw = {o['kit']: o for o in ({x['inv']: x for x in N.read(out, legs=False)}[1]['on'])}
        check(me.get('npc') == p['id'] and me.get('clothes') is True and [x[0] for x in me['fit']['on']] == [x for x, _ in on_d] == [x for x, _ in dook[:4]]
              and [x[0] for x in me['fit']['out']] == [billy0[0]] and set(on_d) <= set(worn1) and billy0[0] not in {x for x, _ in worn1}
              and all(nw[x]['record'] == 'same' and nw[x]['row'] == 'worn' for x, _ in on_d),
              'D save %s: a look from ids with clothes: the four with a record on, with their records and rows; the fifth left out, named' % h, me.get('fit'))
        check(C.apply(out, [{'inv': 1, 'look': 'npc', 'npc': npc, 'clothes': True, 'own': copy}]) == (out, []), 'D save %s: the same again changes nothing' % h)
        check(C.apply(out, [{'inv': 1, 'look': 'own', 'own': copy}])[0] == whole(b), 'D save %s: back with the kept copy: byte for byte' % h)
        bare = C.apply(b, [{'inv': 1, 'look': 'npc', 'npc': npc, 'clothes': False, 'own': copy}])[0]
        dressed, dl = C.apply(bare, [{'inv': 1, 'look': 'npc', 'npc': npc, 'clothes': True, 'own': copy}])
        check(dl and dl[0].get('clothes') is True and set(on_d) <= set(state(dressed, 'jason')[2]),
              'D save %s: the look from ids on without its clothes, then with them: they go on (the look stays)' % h)
        if k == 0:                                         # the editor's own Prepare: money.patch with the page's change, the copy beside it
            ch = {'src': 'characters', 'inv': 1, 'idx': 0, 'value': 0, 'newValue': 1, 'now': 'own', 'look': 'npc', 'clothes': True, 'npc': npc, 'own': copy, 'here': True}
            mo, mlog = M.patch(b, [ch], {'characters': True})
            line = next((x for x in mlog if x.get('what') == 'characters'), {})
            check(line.get('fit', {}).get('on') == me['fit']['on'] and line.get('clothes') is True
                  and all(o['record'] == 'same' for o in {x['inv']: x for x in N.read(mo, legs=False)}[1]['on'] if o['kit'] in dict(on_d)),
                  "D: the editor's own Prepare (money.patch, the page's change): the same pieces on, the log line with 'fit'", line.get('fit'))
    except Exception as e:                                   # noqa: BLE001
        check(False, 'D save %s: could not be checked' % h, repr(e)[:300])

# ------------------------------------------------------------------------------------------------- G
# review of 69080f3 (its blocker): "Back" with this save's own copy, and a look switch with it, take out only the rows a look's clothes
# added (their GUID, characters._fit_guid); a row added since by NPC clothes, here of a cap the game also sells in its shops (npcwear
# source 'game'), stays: with a working save's look (Lucia as Mandy, then Vicki) and with looks whose clothes can show (Dook, then Bush)
def wardrobe(b, n):
    return [(x['guid'], x['item'], x['slot']) for x in rows(b, n)]


def ours(g, who, x):
    return x[0] == C._fit_guid(g, who, x[1], x[2])


BUSH_ON = [k for k, _ in C._fit(1, 'bush')[0]]
CAP_J = next(k for k, p in N.PIECES.items() if p['body'] == 'jason' and p.get('src') == 'game' and k not in dict(DOOK_ON)
             and p['slot'] not in D_SLOTS | {N.PIECES[x]['slot'] for x in BUSH_ON})
CAP_L = next(k for k, p in N.PIECES.items() if p['body'] == 'lucia' and p.get('src') == 'game')
TAB, gdone = {}, {'jason': 0, 'lucia': 0}
for k, (h, f, b) in enumerate(S[:3]):
    try:
        g, copy = C.game(b, 1), C.own(b, 1)
        on, _ = C.apply(b, [{'inv': 1, 'look': 'dook', 'clothes': True, 'own': copy}])
        tab, tl = N.apply(on, [{'inv': 1, 'kit': CAP_J}], items_max=None)    # (as the app's NPC clothes while trials are open)
        roomed = any(p.get('over') for x in tl for p in x['pieces'])     # (ROOM took a place: that piece's rows went with it)
        cap = [x for x in wardrobe(tab, 1) if x not in wardrobe(on, 1)]
        check(len(cap) == 1 and cap[0][1] == int(CAP_J, 16) and not ours(g, 'jason', cap[0]),
              'G save %s: NPC clothes puts %s (a cap the game also sells) on Jason as Dook: a row of its own, with a random GUID'
              % (h, N.PIECES[CAP_J]['name']), cap)
        back, bl = C.apply(tab, [{'inv': 1, 'look': 'own', 'own': copy}])
        wb = wardrobe(back, 1)
        check(bl and bl[0].get('back') == 'copy' and C.read(back)[1]['now'] == 'own' and look_sec(back) == look_sec(b)
              and wb == [x for x in wardrobe(tab, 1) if not ours(g, 'jason', x)] and (roomed or wb == wardrobe(b, 1) + cap)
              and not next(x for x in rows(back, 1) if x['guid'] == cap[0][0])['worn'],
              'G save %s: Back to Jason with the copy: his own look and outfit back, the rows of Dook\'s clothes go, the row NPC clothes added '
              'stays, not worn (review of 69080f3: it went too)' % h, (len(wb), len(wardrobe(b, 1))))
        check(C.apply(back, [{'inv': 1, 'look': 'own', 'own': copy}]) == (back, []), 'G save %s: back, the same again changes nothing' % h)
        sw, sl = C.apply(tab, [{'inv': 1, 'look': 'bush', 'clothes': True, 'own': copy}])
        ws = wardrobe(sw, 1)
        mine = [x[1] for x in ws if ours(g, 'jason', x)]
        check(sl and sl[0].get('clothes') is True and [x for x in ws if not ours(g, 'jason', x)] == [x for x in wardrobe(tab, 1) if not ours(g, 'jason', x)]
              and cap[0] in ws and sorted(mine) == sorted(int(x, 16) for x in BUSH_ON if int(x, 16) not in {y[1] for y in wardrobe(b, 1)}),
              'G save %s: Dook to Bush with the copy: Dook\'s rows go, Bush\'s come (each with its GUID), the row NPC clothes added stays' % h,
              (mine, cap))
        check(C.apply(sw, [{'inv': 1, 'look': 'bush', 'clothes': True, 'own': copy}]) == (sw, []), 'G save %s: Bush, the same again changes nothing' % h)
        x0 = M._invs(inv_sec(on))[1]
        check(C._look_rows_only(M._invs(inv_sec(b))[1], x0, 1) and not C._look_rows_only(M._invs(inv_sec(tab))[1], x0, 1)
              and not C._look_rows_only(M._invs(inv_sec(tab))[1], M._invs(inv_sec(b))[1], 1),
              "G save %s: the check of the wardrobe (_check_side) lets only rows with a look's GUID come or go: Dook's added, yes; the row of "
              "NPC clothes taken out, no" % h)
        gdone['jason'] += 1
    except (C.PlayAsError, N.NpcWearError) as e:
        print('  G save %s: Jason not checked here: %r' % (h, e))
# (Lucia on the newest saves where she has her own look: on the newest saves of B she mostly wears a look)
SL0 = saves(6, inv=0)
print('G: %d saves with Lucia\'s own look' % len(SL0), flush=True)
for h, f, b in SL0:
    if gdone['lucia'] >= 2:
        break
    try:
        copy0 = C.own(b, 0)
        m, _ = C.apply(b, [{'inv': 0, 'look': 'mandy', 'clothes': True, 'own': copy0}])
        tab0, _ = N.apply(m, [{'inv': 0, 'kit': CAP_L}], items_max=None)     # (the same: some of her saves are over npcwear's cap)
        cap0 = [x for x in wardrobe(tab0, 0) if x not in wardrobe(m, 0)]
        back0, bl0 = C.apply(tab0, [{'inv': 0, 'look': 'own', 'own': copy0}])
        check(len(cap0) == 1 and bl0 and C.read(back0)[0]['now'] == 'own' and wardrobe(back0, 0) == wardrobe(tab0, 0) and cap0[0] in wardrobe(back0, 0),
              'G save %s: Lucia as Mandy with the copy, %s from NPC clothes, Back to Lucia: no wardrobe row goes, that one stays (review of '
              '69080f3: it went)' % (h, N.PIECES[CAP_L]['name']), cap0)
        sw0, _ = C.apply(tab0, [{'inv': 0, 'look': 'vicki', 'clothes': True, 'own': copy0}])
        check(wardrobe(sw0, 0) == wardrobe(tab0, 0), 'G save %s: Mandy to Vicki with the copy: no wardrobe row goes, that one stays' % h)
        TAB[h] = (m, tab0, copy0)
        gdone['lucia'] += 1
    except (C.PlayAsError, N.NpcWearError) as e:
        print('  G save %s: Lucia not checked here: %r' % (h, e))
check(gdone['jason'] >= 2 and gdone['lucia'] >= 1, 'G: checked on real saves: Jason on %d (of 3), Lucia on %d (of %d)' % (gdone['jason'], gdone['lucia'], min(2, len(SL0))))

# review of 69080f3 (a nit): a saved outfit worn whose kits 9d26590d does not hold, with a piece in it that a look also has but cannot
# show: the look goes on (her outfit into 9d26590d, _wear), and the same again does not take it off and on again (_old_clothes reads
# the copy's outfit with the records its pointers name)
h, f, b = S[0]
try:
    t = look_sec(b)
    st = CL.worn_state(t, 'jason')
    m_ = CL._entry(t, 'jason')
    spans = {}
    for ra, _ in N.fl.elements(t, m_[CL.K_SAVED][0]):
        rm = {k: (vs, ve) for k, vs, ve in N.fl.members(t, ra)}
        if '$key' in rm and CL.K_KITS in rm and t[rm[CL.K_KITS][0]] == ord('['):
            spans[t[slice(*rm['$key'])].decode().strip('"')[2:]] = rm[CL.K_KITS]
    X = next(s for s in sorted(N.SAVED) if s in spans)
    left = tuple(C._fit(1, 'bush')[1][0])
    edits = [(spans[X][0], spans[X][1], CL._text(list(st['kits'][1]) + [left]))]
    edits += [(st['ptr'][k][0][0], st['ptr'][k][0][1], N.POINTER % X.encode()) for k in (CL.K_ACTIVE, CL.K_LAST)]
    ents, secs, gaps, head, tail = M._load(b)
    s2 = list(secs)
    s2[M._sec(ents, N.SEC_LOOKS)] = M._splice(t, edits)
    b2 = M._rebuild(head, [list(e) for e in ents], s2, gaps, tail)
    copy2 = C.own(b2, 1)
    o2, l2 = C.apply(b2, [{'inv': 1, 'look': 'bush', 'clothes': True, 'own': copy2}])
    check(copy2 and copy2['active'] == copy2['last'] == X and l2 and l2[0]['clothes'] is True and left in state(o2, 'jason')[2]
          and C.apply(o2, [{'inv': 1, 'look': 'bush', 'clothes': True, 'own': copy2}]) == (o2, [])
          and C.apply(o2, [{'inv': 1, 'look': 'own', 'own': copy2}])[0] == whole(b2),
          'G save %s: Jason wearing a saved outfit (%s) that holds a piece of Bush\'s that cannot show: Bush goes on, the same again changes '
          'nothing, back with the copy byte for byte' % (h, X), (l2[0].get('fit') if l2 else None))
except Exception as e:                                       # noqa: BLE001
    check(False, 'G: the saved outfit case could not be checked', repr(e)[:300])

# review of 69080f3 (nits): the body sliders alone on a look whose clothes are on as asked write only the sliders (the look's writer is
# not run over them); the item cap of a look's clothes is the Prepare's own (apply's items_max, money.patch's policy 'items_max_new');
# a refusal of one piece names it ('kit', 'piece'), for the page
try:
    copy = C.own(b, 1)
    on, ol = C.apply(b, [{'inv': 1, 'look': 'dook', 'clothes': True, 'own': copy}])
    SL = N.slim_kits()
    res, rl_ = C.apply(on, [{'inv': 1, 'look': 'dook', 'clothes': True, 'own': copy, 'shape': SL}])
    check(rl_ and rl_[0].get('look') is None and 'fit' not in rl_[0] and C._section(res) == C._shape(C._section(on), 1, C._pick(1, 'dook', SL))
          and inv_sec(res) == inv_sec(on) and state(res, 'jason')[3] == state(on, 'jason')[3]
          and C.apply(res, [{'inv': 1, 'look': 'dook', 'clothes': True, 'own': copy, 'shape': SL}]) == (res, []),
          'G save %s: Dook with his clothes on, then only body sliders: only the sliders change (as the sliders alone write them; the '
          'cache and the wardrobe as they were); the same again changes nothing' % h, rl_[0] if rl_ else None)
    have = NO._closet(M._invs(inv_sec(b))[1], 1)['items']
    if [k for k, _ in DOOK_ON if int(k, 16) not in {x['item'] for x in rows(b, 1)}]:
        capd, cl_ = C.apply(b, [{'inv': 1, 'look': 'dook', 'clothes': True, 'own': copy}], items_max=have)
        free_, fl_ = C.apply(b, [{'inv': 1, 'look': 'dook', 'clothes': True, 'own': copy}], items_max=None)
        ch = {'src': 'characters', 'inv': 1, 'idx': 0, 'value': 0, 'newValue': 1, 'now': 'own', 'look': 'dook', 'clothes': True, 'own': copy, 'here': True}
        mline = next((x for x in M.patch(b, [ch], {'characters': True, 'items_max_new': have})[1] if x.get('what') == 'characters'), {})
        check(cl_[0]['clothes'] is False and cl_[0]['fit'].get('why') == 'items_limit' and C.read(capd)[1]['now'] == 'dook'
              and fl_[0]['clothes'] is True and (ol[0]['clothes'] is not True or free_ == on) and mline.get('clothes') is False and (mline.get('fit') or {}).get('why') == 'items_limit',
              'G save %s: the item cap of a look\'s clothes is the one given (none: no cap, as NPC clothes while trials are open), also '
              'through the editor\'s Prepare (money.patch, the policy\'s items_max_new); at the cap the look goes on without them' % h)
    kit = DOOK_ON[0][0]                                     # the game's part of the cache holds another record of one of Dook's pieces
    ents, secs, gaps, head, tail = M._load(b)
    ia = M._sec(ents, N.SEC_LOOKS)
    stc = CL.worn_state(secs[ia], 'jason')
    sp = list(N.fl.elements(secs[ia], stc['cache'][0][0]))
    s3 = list(secs)
    s3[ia] = M._splice(secs[ia], [(sp[4][0], sp[4][1], N.BLANK.replace(b'0x00000000', b'0x' + kit.encode(), 1))])
    bc = M._rebuild(head, [list(e) for e in ents], s3, gaps, tail)
    oc, lc = C.apply(bc, [{'inv': 1, 'look': 'dook', 'clothes': True, 'own': C.own(bc, 1)}])
    fit = (lc[0].get('fit') or {}) if lc else {}
    import app  # noqa: E402
    app_said = app._fit_said(lc[0]) if lc else {}
    check(lc and lc[0]['clothes'] is False and fit.get('why') == 'cache_conflict' and fit.get('kit') == kit and fit.get('piece') == N.PIECES[kit]['name']
          and C.read(oc)[1]['now'] == 'dook' and app_said.get('piece') == N.PIECES[kit]['name'] and app_said.get('why') == 'cache_conflict',
          'G save %s: the game\'s part of the cache holds another record of %s: the look goes on without its clothes, the log and the '
          'Upload step name that piece and why' % (h, N.PIECES[kit]['name']), fit)
except Exception as e:                                       # noqa: BLE001
    check(False, 'G: the sliders, item cap and piece cases could not be checked', repr(e)[:300])

# ------------------------------------------------------------------------------------------------- E
RUN = r'''
import hashlib, json, random, sys
sys.path.insert(0, sys.argv[1])
import characters as C
import money as M
out = {}
for path in sys.argv[4:]:
    b = open(path, 'rb').read()
    for inv, look, clothes in json.loads(sys.argv[2]):
        key = '%s|%d|%s|%s' % (path, inv, look, clothes)
        try:
            M._RNG = random.Random(17)
            copy = C.own(b, inv)
            got, log = C.apply(b, [{'inv': inv, 'look': look, 'clothes': clothes, 'own': copy}])
            out[key] = hashlib.sha256(got).hexdigest()
            open(sys.argv[3] + '/' + out[key], 'wb').write(got)
        except Exception as e:
            out[key] = 'refused:%s:%s' % (type(e).__name__, e)
print(json.dumps(out))
'''
CASES = [(0, 'mandy', True), (0, 'mandy', False), (0, 'vicki', True), (0, 'vicki', False), (0, 'sexyy_red', True), (0, 'sexyy_red', False),
         (0, 'valentina', True), (0, 'valentina', False), (0, 'nicole', True), (0, 'nicole', False), (1, 'hitman', True), (1, 'tal_kb', True),
         (1, 'tal_kb', False), (1, 'dook', False), (1, 'bush', False), (1, 'billy', False), (0, 'andrea', False)]


def old_engine():
    """Editor 2.1.16's engine (commit OLD of this repository) in a folder of its own, its pictures left out; None without git or it."""
    try:
        tar = subprocess.run(['git', '-C', str(HERE.parent), 'archive', '--format=tar', OLD, '--', 'engine', ':(exclude)engine/rims',
                              ':(exclude)engine/standouts'], capture_output=True, timeout=300, check=True).stdout
    except (OSError, subprocess.SubprocessError):
        return None
    tmp = Path(tempfile.mkdtemp(prefix='lookfit-old-'))
    with tarfile.open(fileobj=io.BytesIO(tar)) as tf:
        for m in tf.getmembers():
            if m.name.startswith('engine/') and '..' not in m.name and (m.isfile() or m.isdir()):
                tf.extract(m, tmp)
    return tmp


def hashes(engine, paths, keep):
    tmp = Path(tempfile.mkdtemp(prefix='lookfit-run-'))
    try:
        (tmp / 'run.py').write_text(RUN, 'utf-8')
        got = subprocess.run([sys.executable, '-I', '-B', '-X', 'utf8', str(tmp / 'run.py'), str(engine), json.dumps(CASES), str(keep)] + paths,
                             capture_output=True, timeout=3000, text=True, encoding='utf-8')
        return json.loads(got.stdout.strip().splitlines()[-1]) if got.returncode == 0 and got.stdout.strip() else {'error': got.stderr[-600:]}
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


RUN2 = r'''
import hashlib, json, sys
sys.path.insert(0, sys.argv[1])
import characters as C
out = {}
for key, path, inv, look, clothes, cpath in json.loads(open(sys.argv[2], encoding='utf-8').read()):
    try:
        b = open(path, 'rb').read()
        copy = json.loads(open(cpath, encoding='utf-8').read())
        got, log = C.apply(b, [{'inv': inv, 'look': look, 'clothes': clothes, 'own': copy}])
        out[key] = hashlib.sha256(got).hexdigest()
        open(sys.argv[3] + '/' + out[key], 'wb').write(got)
    except Exception as e:
        out[key] = 'refused:%s:%s' % (type(e).__name__, e)
print(json.dumps(out))
'''


def hashes2(engine, cases, keep):
    """RUN2 with one engine: {case: the result's hash} for [[key, save file, inv, look, clothes, the copy's file]] (review of 69080f3)."""
    tmp = Path(tempfile.mkdtemp(prefix='lookfit-run2-'))
    try:
        (tmp / 'run.py').write_text(RUN2, 'utf-8')
        got = subprocess.run([sys.executable, '-I', '-B', '-X', 'utf8', str(tmp / 'run.py'), str(engine), str(cases), str(keep)],
                             capture_output=True, timeout=3000, text=True, encoding='utf-8')
        return json.loads(got.stdout.strip().splitlines()[-1]) if got.returncode == 0 and got.stdout.strip() else {'error': got.stderr[-600:]}
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def faced(keep, was, path, want):
    """2.2.0 THE NEW FACE SHOWS: the hash of what the old engine wrote (keep/was) with exactly the new last step of a choice on it
    (characters._face_shows, itself checked by test_game_face.py); a refusal as it is. path: the save before the choice, want: the choice."""
    if str(was).startswith('refused'):
        return was
    got = (Path(keep) / was).read_bytes()
    txt = {C.SEC: C._text_of(got, C.SEC)}
    b0 = {C.SEC: txt[C.SEC], C.INV: C._text_of(got, C.INV)}
    C._face_shows(got, txt, C._wants(Path(path).read_bytes(), [want])[0])
    return hashlib.sha256(C._file(got, txt)).hexdigest() if any(txt[k] != b0[k] for k in txt) else was


def lashes_out(keep, was, inv):
    """2.4.0 THE OWN LASHES GO WITH THE OWN FACE: the own pieces of a head place no list named before (headcodes.OWN_MORE, Jason's own lashes 5d08bce5 in a save
    of 2026-12-24) stayed on under another one's face; they are head parts now and go with the rest of it (the way back gives them back). The hash of what the
    old engine wrote without exactly those kits; a refusal as it is."""
    import headcodes as HC
    if str(was).startswith('refused'):
        return was
    got = (Path(keep) / was).read_bytes()
    t = C._text_of(got, C.SEC)
    raw = t.decode('latin-1') if isinstance(t, bytes) else t
    out = raw
    for (who, place), k in HC.OWN_MORE.items():
        if who == C.WHO[inv] and place in ('83a664e7', 'c9469a2b'):      # (lashes; the own body hair stays, as it did)
            out = re.sub(r'\{"\$0x65121749":\{"\$data":"0x%s"\},"\$0x3eaddcd7":\{"\$data":"0x[0-9a-f]{8}"\}\},?' % k, '', out)
    out = out.replace('},]', '}]')
    return hashlib.sha256(C._file(got, {C.SEC: out.encode('latin-1') if isinstance(t, bytes) else out})).hexdigest() if out != raw else was


def copy_2116(copy):
    """The copy of the own look as 2.1.16 makes it: without the keys that came later (the make-up's mark of 2.2.0, the own outfit). 2.1.16
    refuses a copy with a key it does not know and then goes back without one, which is not the way that is compared here."""
    c = json.loads(json.dumps(copy))
    for k in ('makeup', 'outfit'):
        c.get('more', {}).pop(k, None)
    c['sum'] = C._sum(c)
    return c


def inv_unread(path, inv):
    """2.1.17 CLEAN REFUSAL: sgx's inventory reader refuses that character's inventory in the save at path (guns._view raises)."""
    from sgx import featurelib as fl, guns
    try:
        ents, secs, *_ = M._load(Path(path).read_bytes())
        guns._view(guns._inventories(secs[M._sec(ents, M.SEC_INV)])[1][inv], C.WHO[inv])
    except fl.FeatureError:
        return True
    return False


old = old_engine()
keep = Path(tempfile.mkdtemp(prefix='lookfit-keep-'))            # what both engines wrote, by its hash
if old is None:
    print('E: git or commit %s is not here: not compared with editor 2.1.16' % OLD)
else:
    try:
        paths = [f for _, f, _ in S[:2]]
        a, z = hashes(old / 'engine', paths, keep), hashes(HERE, paths, keep)
        if 'error' not in a:
            for k in a:                                      # 2.2.0: 2.1.16's result with the new last step on it
                f, inv, look, cl = k.rsplit('|', 3)
                a[k] = faced(keep, a[k], f, {'inv': int(inv), 'look': look, 'clothes': cl == 'True', 'own': C.own(Path(f).read_bytes(), int(inv))})
        same = [k for k in a if a.get(k) == z.get(k) and not str(a[k]).startswith('refused')]
        # 2.1.17 CLEAN REFUSAL (engine/characters.py _INV_CODES, on purpose): a look on a save whose inventory of that character sgx's
        # reader refuses (the owner's SARC0001 downloads of 2026-12-20 are among these saves) is refused as by 2.1.16, now with the
        # code of its cause: 2.1.16 said 'layout' (the Barber's part), now 'inventory'. Exactly that may differ; every other case is
        # byte for byte (or the very same refusal) what 2.1.16 gives
        diff = {k: (a.get(k), z.get(k)) for k in set(a) | set(z) if a.get(k) != z.get(k)}
        diff = {k: v for k, v in diff.items() if None in v or lashes_out(keep, v[0], int(k.rsplit('|', 3)[1])) != v[1]}      # (2.4.0: exactly the own lashes less)
        moved = {k for k, (x, y) in diff.items() if (x, y) == ('refused:PlayAsError:layout', 'refused:PlayAsError:inventory')
                 and inv_unread(k.rsplit('|', 3)[0], int(k.rsplit('|', 3)[1]))}
        check('error' not in a and 'error' not in z and len(a) == len(CASES) * len(paths) and set(a) == set(z) and set(diff) == moved,
              'E: the working saves\' looks with and without clothes, Niko Bellic, Kodak, and the looks of C without clothes: byte for '
              'byte what editor 2.1.16 writes (%d of %d cases written, on %d saves; 2.1.17: %d refusals on a save whose inventory '
              'can\'t be read say so, inventory, where 2.1.16 said layout)' % (len(same), len(a), len(paths), len(moved)),
              {k: v for k, v in diff.items() if k not in moved})
        # review of 69080f3: and the way back and a look switch with this save's own copy, from a working save's look (G's saves: Lucia
        # as Mandy, and as Mandy with a cap from NPC clothes on top): byte for byte what 2.1.16 writes (that one kept that row too)
        tmp = Path(tempfile.mkdtemp(prefix='lookfit-back-'))
        try:
            cases = []
            for h, (m, tab0, copy0) in list(TAB.items())[:2]:
                (tmp / (h + '.copy.json')).write_text(json.dumps(copy0), 'utf-8')
                (tmp / (h + '.copy.2116.json')).write_text(json.dumps(copy_2116(copy0)), 'utf-8')
                for tag, sv in (('mandy', m), ('mandy+npc', tab0)):
                    (tmp / ('%s.%s.dat' % (h, tag))).write_bytes(sv)
                    for look in ('own', 'vicki'):
                        cases.append(['%s|%s|%s' % (h, tag, look), str(tmp / ('%s.%s.dat' % (h, tag))), 0, look, True, str(tmp / (h + '.copy.json'))])
            (tmp / 'cases.json').write_text(json.dumps(cases), 'utf-8')
            (tmp / 'cases.2116.json').write_text(json.dumps([[*x[:5], x[5].replace('.copy.json', '.copy.2116.json')] for x in cases]), 'utf-8')
            a2, z2 = hashes2(old / 'engine', tmp / 'cases.2116.json', keep), hashes2(HERE, tmp / 'cases.json', keep)
            if 'error' not in a2:
                for k, f, inv, look, cl, cp in cases:        # 2.2.0: as above
                    a2[k] = faced(keep, a2[k], f, {'inv': inv, 'look': look, 'clothes': cl, 'own': json.loads(Path(cp).read_text('utf-8'))})
            ok2 = [k for k in a2 if a2.get(k) == z2.get(k) and not str(a2[k]).startswith('refused')]
            check(cases and 'error' not in a2 and 'error' not in z2 and len(a2) == len(cases) and a2 == z2,
                  'E: back to Lucia and Lucia to Vicki with the copy, from Mandy and from Mandy with a piece of NPC clothes: byte for byte what '
                  'editor 2.1.16 writes (%d of %d cases written)' % (len(ok2), len(cases)),
                  {k: (a2.get(k), z2.get(k)) for k in set(a2) | set(z2) if a2.get(k) != z2.get(k)})
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
    finally:
        shutil.rmtree(old, ignore_errors=True)
shutil.rmtree(keep, ignore_errors=True)

# ------------------------------------------------------------------------------------------------- F
import app  # noqa: E402
said = app._fit_said({'what': 'characters', 'who': 'jason', 'name': 'Bush', 'clothes': True,
                      'fit': {'on': [['c12ba7d3', 'Crowex watch']], 'out': [['aaaaaaaa', 'Cap'], ['bbbbbbbb', 'BBBBBBBB']]}})
no = app._fit_said({'what': 'characters', 'who': 'lucia', 'name': 'Andrea', 'clothes': False,
                    'fit': {'on': [['4f04ec27', 'Chain necklace, style 5']], 'out': [], 'why': 'items_limit', 'kit': ''}})
# (review of 69080f3, on purpose: the Upload step also gets the piece a refusal named, 'piece', '' where it named none: the two dicts
# below are the ones before with it; a third names the piece)
named = app._fit_said({'what': 'characters', 'who': 'lucia', 'name': 'Andrea', 'clothes': False,
                       'fit': {'on': [['4f04ec27', 'Chain necklace, style 5']], 'out': [], 'why': 'cache_conflict', 'kit': '4f04ec27',
                               'piece': 'Chain necklace, style 5'}})
check(said == {'who': 'Jason', 'name': 'Bush', 'on': ['Crowex watch'], 'out': ['Cap', 'BBBBBBBB'], 'why': '', 'piece': ''}
      and no == {'who': 'Lucia', 'name': 'Andrea', 'on': ['Chain necklace, style 5'], 'out': [], 'why': 'items_limit', 'piece': ''}
      and named == {'who': 'Lucia', 'name': 'Andrea', 'on': ['Chain necklace, style 5'], 'out': [], 'why': 'cache_conflict',
                    'piece': 'Chain necklace, style 5'},
      "F: the app's words for the Upload step: who, the look, the pieces on and left out, npcwear's reason and the piece it named")
check(set(app.NPCWEAR_SAY) >= {'layout', 'not_worn', 'saved_differs', 'no_cache_room', 'items_limit', 'cache_conflict', 'row_conflict', 'too_many', 'verify_failed'},
      "F: the log has words for every refusal npcwear can give a look's clothes")
src = (HERE / 'app.py').read_text('utf-8')
check(src.count("pop('lookFit', None)") == 4 and "slot['lookFit'] = fits" in src and src.count("pop('madeRoom', None)") == 4,
      "F: the slot's 'lookFit' is set after a Prepare and cleared where 'madeRoom' is")

print('%d passed, %d failed (%.0f s)' % (len(OK), len(BAD), time.time() - T0))
sys.exit(1 if BAD else 0)
