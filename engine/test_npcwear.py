# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
"""2026-12-16 Clothes of characters (Trial, engine/npcwear.py): an NPC piece that no shop sells goes on Jason together with
its drawing data (VIce Studio's way, by Loomirr). Saves are only read; nothing is written back or sent.

PART A, no save needed: the 17 records come back as the exact text of VIce's cast-layers.json (its sha256 per record, and
  the file itself where it is on this PC); every piece has a known wardrobe slot, is no shop piece and not on the PS5's
  drop list; offers(); every refusal code has words in app.NPCWEAR_SAY; the Prepare's 'npcWear' reaches the writer from both
  /api/patch routes and the library editor refuses it; a refusal becomes npcwear_refused with words.
  THE HIDE LISTS (2.1.10; a user's PS5: Jason's thighs showed through Dook's jeans when he ran), checked here on their own:
  as the game reads them (each row a layer and 8 words) VIce's jeans hide no part of the legs skin (layer e0622b84) in any
  of their 21 states, the Niko recipe's cargo pants in all 21; written() is records() with only those lists changed, each
  mended list in the game's form, the exact text of the same state's list of a record of another source, and that list
  read VIce's way (row j = words 10j..10j+8) gives VIce's words back; the 13 pieces mended (all their states), every other
  list as it came; the jeans written hide the legs in every state. Where the owner's save of 2026-12-19 10:01 is on this
  PC: the game wrote the jeans' record back with only VIce's rows sorted by their layer (so it reads them as they stand).
PART B, real saves (testdata/learn, testdata/vehicles and the editor's own downloads in this home folder, read only), one
  per layout (Jason's pointers, free cache entries, kits worn, the look he has on), at least 20 where Jason can take it:
  Dook's jeans alone and Dook's whole outfit. Only PlayerAppearance and the inventory change; exactly the asked kits are
  worn, the replaced one of the same slot is gone and every other kit stays in its order; each kit has exactly one cache
  entry, equal to the data byte for byte; no other cache entry changed but the empty ones taken (12..21, never 22); the
  jeans' wardrobe row is marked worn with its state and the old bottoms' row is not, every other row and Lucia's inventory
  stay; PlayerAppearance parsed is the old one with only Jason's worn kits, his drawing data and (a saved outfit worn) his
  two pointers changed (2.1.10: the piece's own older record in 12..21 is written again with ours, 'refreshed'; every
  list of two rows or more in these saves, of pieces not from VIce's data, is in the game's form); the same again changes
  nothing; undo gives the save back byte for byte; the Outfit editor, the Characters page and Save Doctor read the result
  as before. With another character's look on (Characters: Dook, Kodak), the look's pieces and their cache entries stay
  and the look still reads as on. Saves refused for the outfit Jason has on ('not_worn', 'saved_differs') are refused with
  that reason.
PART C, refused with no change: a full cache, a save without the cache, the data without the record, Lucia asked for
  Jason's piece, an unknown piece or state, two pieces in one slot, only one pointer on a saved outfit, another text of the
  record in a place the game uses (2.1.9: the exact text of ours there stays, 'kept'; 2.1.10: ours is written(), and
  VIce's text there is another text), the piece's row in another slot, kits not in the game's text form, a broken
  clothing table, the item cap. 2.1.10: VIce's text of the jeans in 12..21 (a save written before) and, where it is on
  this PC, the owner's save of 2026-12-19 10:01 (the game's re-sort of it in entry 19): written again with ours there;
  a cache of more than 23 entries with another text of the jeans in entry 23 or 24: written again with ours there too (the
  exact text of ours there stays, 'kept'). 2.1.11 ROOM, built on a real save, every empty place 12..21 filled: records
  of ours nothing uses (read() counts them free; the jeans take the first, 'reused', named, the way back exact); all
  named by a saved outfit (free 0, no_cache_room); one named by nothing (that one is taken); such a record in entry 5,
  another text of the piece than ours, a record that is the game's own bytes (no row, or a stored row), a piece of ours
  named on the item wheel by a signed id, a stored row of it in Lucia's table, a story outfit's piece (8f35d980, with a
  stored row): never taken; two pieces in one step take
  two places; a stored row of the piece whose place is taken goes out with it and comes back with the way back; the
  piece going out in the same edit frees its own place (read()'s 'frees') and its row goes too. The review's save
  004debe2ddcd000a where it is on this PC: neither cap on Jason's item wheel is taken. Part A: the pieces taken out
  reach the Upload step in 10 languages.
  2026-12-19, built on the same save: both pointers on a saved outfit that holds the worn kits (in any order) go on; one
  with other kits or none ('saved_differs') and clothes the game gives for the moment ('not_worn') are refused; the way back
  puts both pointers back, is stale once they moved or when that saved outfit no longer holds the kits it gives back, and
  refuses a copy not in apply's form (no saved outfit, two different ones, kits or drawing data not in the game's form);
  the jeans already on in a saved outfit worn change nothing (the pointers stay), and only their row's mark moves the
  pointers with it.
  2.1.17 PAST ENTRY 22 (npcwear's module text): with no empty place 12..21 and no place of ROOM left, a record goes in as a new
  entry after the last one, in the order the pieces go on, never more than CACHE_MAX (45) entries: so the cases that expected
  'no_cache_room' for a full zone now expect that, exactly (the entries after the last one, read back, the same again nothing,
  the way back takes exactly them out), and a cache at the cap gives 'no_cache_room' only when nothing may give way (2.2.0 SPARE: else
  the record stay_on ranks last gives its place, named: at_cap). ROOM's own cases are built at the
  cap (build(): no place after the last entry there), so ROOM alone decides them as before; one more case without the cap: the
  jeans after the last entry, no record of ROOM's touched. A record of ours past 22 in another of its texts (VIce's) is
  written again there ('refreshed'), since 2026-12-27 whatever its text.
PART D (2026-12-19, a saved outfit worn now): real saves where Jason wears a saved outfit, the owner's SARC0005 and SARC0000
  of session 20261219-014009 first: at least 10 take the jeans with every check of PART B (Save Doctor and the readers on
  four), Dook's whole outfit on one or more; real saves refused with 'saved_differs' and 'not_worn'. And the game's own
  wardrobe step on the owner's SARC0001 (the copy his PS5 loaded on 2026-12-19 and the save after he changed one piece):
  both pointers from the saved outfit to 9d26590d, one piece swapped there, the saved outfit and the cache as they were;
  ours on the same save moves the same pointers and leaves the saved outfit as it was.
PART E (2.1.11 THE LEGS; the owner's PS5: TEST 14C "perfect"): long pants are Jason's 20 bottoms, 12 by their drawing data
  (more than half of the 237 regions of his legs skin), 8 by their model; the sliders are TEST 14C's nine. On the owner's
  TEST 11 save: the jeans bring them (the Characters page and the Body editor read them), Save Doctor the same, the way back
  exact; with his own sliders his thinner and equal ones stay; shorts put on by another part of the editor take them off
  after the Prepare (legs_after), and the page's "Give Jason his own legs back" too, each with its way back; other forms
  refused; the app counts it. Every apply of PART B, C and D checks THE LEGS as well (a look on: they stay, 'kept').
PART F (review of e52a7d5), through app._patch_one on a temp slot and data folder: his own thicker sliders (the Body editor,
  one Prepare) give way to the jeans (the next) and are kept on this PC, named in the log, and "Give Jason his own legs
  back" (the next) puts them back exactly; the Body editor and the jeans in one Prepare: his layers stay as he asks;
  "Wear it now" a saved outfit without NPC pants: his own legs back after the Prepare, his kept sliders too; with the
  Body editor in the same Prepare: the legs stay; a Prepare that doesn't touch his bottoms: nothing changes; the legs
  write broken on purpose: the Prepare goes on, said; legs_after only after long pants of ours; the caches filled in
  one step; no slimmer-legs line with a look on (legsOk), and a look not read is not called a look in the log.
PART G (2.1.15 FREE A PLACE): on 40 real saves read() names what holds each of the 10 places (the free count is the empty ones
  and the ones nothing uses; the game's own, story outfits' and looks' places never freeable); Lucia's full saves offer
  nothing; Jason full (the jeans worn, nine records the game wrote itself): only the jeans' place frees, and with a tank
  top asked the jeans come off and the top takes their place, the way back exact; a piece only in a saved outfit comes
  out of it; the game's own, a story piece, a look's piece and a piece in no place are refused (not_free), other forms
  bad_request; freeing long pants gives Jason his own legs back; the app logs and counts it. 2.1.17 CACHE ROOM: the places
  are 12..21 and then every entry past 22 of a longer cache (Lucia's on some saves of this PC), so the real-save reading and
  Lucia's full saves expect those too (until then exactly 10).
PART H (2.1.17 CACHE ROOM, npcwear's PAST ENTRY 22; the owner's decision of 2026-12-20, "Just fix it": the same room for Lucia and
  Jason), on real saves, 3 for each character, 12..21 filled with another piece's records first (nothing ROOM may take): a piece
  goes on as a new entry after the last one, every entry before it as it was (0..11 and 22 never written), read back (worn, its
  record ours, its row worn, one place fewer after the last entry), only that character's entry and inventory change, the same
  again nothing, the way back the file byte for byte; with one place left the record is entry 45, then the cap refuses
  (no_cache_room, nothing written) and read()'s places (the page's list) name 12..21 and the 22 entries past 22, that piece's
  place freeable and another piece's records never; "Free this place" on it with a new piece asked: it comes off, the new one
  takes its place past 22 (ROOM, its rows go too), the way back exact; an entry past 22 that is not ours: not_free; at the cap
  a record of ours past 22 that nothing uses is counted free ('unused') and taken over by itself, the way back exact.

Run: python -I -B -X utf8 engine/test_npcwear.py"""
import glob
import hashlib
import json
import os
import re
import sys
import time
from pathlib import Path

T0 = time.time()

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import characters as C  # noqa: E402
import money as M  # noqa: E402
import neon_outfits as NO  # noqa: E402
import npcwear as N  # noqa: E402
import npcwear_data as D  # noqa: E402
import save_doctor  # noqa: E402
from sgx import outfiteditor as OE  # noqa: E402
from sgx164 import bodysliders as BS  # noqa: E402
from sgx164 import charlooks as CL  # noqa: E402

ok = bad = 0


def check(c, what, detail=''):
    global ok, bad
    if c:
        ok += 1
        print('PASS', what)
    else:
        bad += 1
        print('FAIL', what, detail)


def refused(fn):
    try:
        fn()
    except N.NpcWearError as e:
        return e.code
    return None


def at_cap(b, kit, keep=(), inv=1, never=(), items=N.ITEMS_MAX):
    """2.2.0 SPARE (stay_on.py; until then 'no_cache_room' at the cap): the piece takes the place of the record stay_on ranks last: 'gave',
    the piece that gave way named, at 12..21 or past 22 (never 0..11, 22 or a place in keep), the list as long as before, every other entry
    byte for byte; or no_cache_room, nothing written, when only the face, clothes worn or pieces of this step are left. items: the item cap (None: PART H's saves
    may hold more; 2026-12-28 a new download did, and the piece was refused for that)."""
    try:
        out, log = N.apply(b, [{'inv': inv, 'kit': kit}], items_max=items)
    except N.NpcWearError as e:                       # (refused only when stay_on.spare finds nothing that may give way)
        import stay_on as SO
        if e.code != 'no_cache_room':
            return False
        _, s_, ia_, ii_ = parts(b)
        st = N._state(s_[ia_], s_[ii_], inv)
        return SO.spare(s_[ia_], st, inv, st['cache'][1], {kit}) is None
    cache = lambda x: CL.worn_state(parts(x)[1][parts(x)[2]], N.WHO[inv])['cache'][1]      # noqa: E731
    old, new, p = cache(b), cache(out), log[0]['pieces'][0]
    return (p['record'] == 'gave' and p.get('gave') not in never and p['at'] >= 12 and p['at'] != 22 and p['at'] not in keep and bool(p.get('gaveName')) and p.get('gave') == N._kitid(old[p['at']])
            and len(new) == len(old) and new[p['at']] == W[kit] and all(x == y for i, (x, y) in enumerate(zip(old, new)) if i != p['at']))


JEANS, BASE, BOTTOMS = 'c3eec7e4', '44e21c90', '7b3af719'
VICE = Path.home() / 'Desktop' / 'Astra XO' / 'playable-npc-research' / 'vice-studio-2026-12-16' / 'assets' / 'cast-layers.json'

# ------------------------------------------------------------------------------------------------- A
recs = N.records()
# 2.1.9: records() holds the NPC clothes of engine/npcclothes_data.py too, after the 17 (engine/test_npcclothes.py checks those)
r17 = {k: recs[k] for k in D.ORDER}
check(list(recs)[:17] == list(D.ORDER) and len(r17) == 17, 'A: 17 records, one per piece, first')
check(all(hashlib.sha256(v).hexdigest() == D.RECORD_SHA[k] for k, v in r17.items()), 'A: each record has its sha256')
if VICE.exists():
    raw = VICE.read_bytes()
    lines = [ln[:-1] if ln.endswith(b',') else ln for ln in raw.split(b'\n') if ln.startswith(b'{')]
    check(hashlib.sha256(raw).hexdigest() == D.SOURCE_SHA and sorted(lines) == sorted(r17.values()),
          "A: the records are VIce's cast-layers.json lines byte for byte")
else:
    print('A: VIce Studio folder not on this PC, its file not compared')
check(all(json.loads(v)['$0x65121749']['$data'] == '0x' + k for k, v in recs.items()), 'A: each record is of its own piece')
check(all(json.dumps(json.loads(v), separators=(',', ':')).encode() != v for k, v in recs.items() if k == JEANS),
      'A: the jeans record repeats keys (a json round trip would change it: the writer never does one)')
slots = {s['slot'] for s in NO.custom_slots()}
shop = {g['item'] for n in (0, 1) for g in NO.garment_catalog(n)} | set(NO.catalog()['by_item'])
drop = set(NO.catalog().get('dropped', ()))
check(all(p['slot'] in slots and p['slot'] in N.SLOT_NAME for p in D.PIECES), 'A: every piece has a known wardrobe slot')
check(not any(int(p['kit'], 16) in shop or int(p['kit'], 16) in drop for p in D.PIECES), 'A: no piece is sold in a shop or on the drop list')
check(all(BASE in p['states'] and p['body'] == 'jason' and p['wearers'] for p in D.PIECES), 'A: every piece has the base state, a body, wearers')
check(all(s in recs[k].decode() for o in D.OUTFITS for k, s in o['pieces']), "A: Dook's outfits use states their records hold")
off = N.offers()
# 2.1.9 NPC clothes: engine/npcclothes_data.py adds pieces for both characters after the 17 (engine/test_npcclothes.py checks them)
import npcclothes_data as D2  # noqa: E402
check([p['kit'] for p in off['characters']['jason'][:17]] == list(D.ORDER) and off['characters']['jason'][0]['kit'] == JEANS
      and [p['kit'] for p in off['characters']['jason'][17:]] == [p['kit'] for p in D2.PIECES if p['body'] == 'jason']
      and [p['kit'] for p in off['characters']['lucia']] == [p['kit'] for p in D2.PIECES if p['body'] == 'lucia']
      and all(p['inv'] == 1 for p in off['characters']['jason']) and all(p['inv'] == 0 for p in off['characters']['lucia'])
      and 'Dook' in off['characters']['jason'][0]['wearers'] and off['characters']['jason'][0]['seen'],
      'A: offers(): Jason, the 17 first (the jeans first), then the NPC clothes of each character')
check({o['id'] for o in off['outfits']} == {'dook', 'dook_party', 'dook_boots'} and len(OUTFIT := N.OUTFITS['dook']['pieces']) == 9,
      "A: Dook's three outfits, the cross-patch one has 9 pieces")

# 2.1.10 THE HIDE LISTS (npcwear's module text): read here on their own, each row as the game reads it, a layer and 8 words
W = N.written()
LEGS = 0xe0622b84                                         # the legs skin layer (Save Garage's charlooks)
HIDE = b'"$0x35ff19d7":'


def hides(rec):
    """[(state, layer, (start, end) of its hide list in rec, [[layer, 8 words]])] of a record's states."""
    out, at = [], 0
    for s in json.loads(rec)['$0xebacf18c']:
        text = HIDE + json.dumps(s['$0x35ff19d7'], separators=(',', ':')).encode()
        a = rec.index(text, at) + len(HIDE)
        at = a
        out.append((s['$0x3eaddcd7']['$data'][2:], s['$0x1d52bc91']['$data'][2:], (a, a + len(text) - len(HIDE)),
                    [[int(r['$key'], 16)] + [int(x, 16) for x in r['$data']] for r in s['$0x35ff19d7']]))
    return out


def vice_way(rows):
    """A list's words read VIce's way: its row j holds words 10j..10j+8 (None past the list's end)."""
    words = [w for r in rows for w in r]
    return [[words[10 * j + i] if 10 * j + i < len(words) else None for i in range(9)] for j in range(len(rows))]


def rising(rows):
    return all(len(r) == 9 for r in rows) and all(a[0] < b[0] for a, b in zip(rows, rows[1:]))


src_of = {k: N.PIECES[k].get('src', 'vice') for k in recs}
others = {}                                                # (body, state, layer, rows) -> the list texts of other sources
for k in recs:
    if src_of[k] != 'vice':
        for st, ly, (a, z), rows in hides(recs[k]):
            others.setdefault((N.PIECES[k]['body'], st, ly, len(rows)), set()).add(recs[k][a:z])
mended, bad_m, same_else = {}, [], set(W) == set(recs)
for k in recs:
    hs, hw = hides(recs[k]), hides(W[k])
    if [x[:2] for x in hs] != [x[:2] for x in hw]:
        same_else = False
        continue
    back = W[k]
    for (st, ly, (a, z), rows), (_, _, (a2, z2), rows2) in sorted(zip(hs, hw), key=lambda x: -x[1][2][0]):
        back = back[:a2] + recs[k][a:z] + back[z2:]        # VIce's list put back: the source again
        if rows2 != rows:
            mended.setdefault(k, []).append(st)
            if not (src_of[k] == 'vice' and len(rows) > 1 and rising(rows2) and len(rows2) == len(rows)
                    and all(x is None or x == y for r1, r2 in zip(vice_way(rows2), rows) for x, y in zip(r1, r2))
                    and W[k][a2:z2] in others.get((N.PIECES[k]['body'], st, ly, len(rows)), ())):
                bad_m.append((k, st))
    same_else &= back == recs[k]
check(same_else, 'A: written(): every record is its source text but for the hide lists mended')
check(not bad_m and mended and {k: sorted(v) for k, v in mended.items()} == {k: sorted(v) for k, v in N.MENDED.items()},
      "A: each mended list is VIce's (two rows or more), now in the game's form (layers rising, 8 words), the exact text of the "
      "same state's list (same layer, body, rows) of a record of another source, and that list read VIce's way gives VIce's words", bad_m[:6])
PIN = {'c3eec7e4', '4928ba55', '5cab126b', '6d82a4a8', '2413b688', '50d2ad58', '6de3646c', '3c16e0e6', '5eb02163', '32d06f51', '8dd0177f',
       'fffc9516', '8f35d980'}
check(set(mended) == PIN and all(len(mended[k]) == len(hides(recs[k])) for k in PIN) and sum(map(len, mended.values())) == 257,
      "A: 257 lists of 13 pieces mended, every state of each (Dook's three jeans, 8 more long pants, both sneakers)", sorted(mended))
jv, jw, nk = hides(recs[JEANS]), hides(W[JEANS]), {st: rows for st, _, _, rows in hides(recs['0e88fd75'])}
legs = lambda rows: [r for r in rows if r[0] == LEGS]                                    # noqa: E731
check(len(jv) == 21 and not any(legs(rows) for *_, rows in jv) and len(nk) == 21 and all(len(legs(rows)) == 1 for rows in nk.values()),
      "A: the cause: as the game reads them, VIce's jeans hide no part of the legs skin (e0622b84) in any of their 21 states; "
      "the Niko recipe's cargo pants (the game's own text, PS5-confirmed) in all 21")
check(all(len(legs(rows)) == 1 and legs(rows) == legs(nk[st]) and sum(bin(w).count('1') for w in legs(rows)[0][1:]) >= 150
          for st, _, _, rows in jw), 'A: the jeans as written hide (most of) the legs skin in every state, as the cargo pants of that state do')
CONSOLE = next(iter((Path(os.path.expanduser('~')) / 'GTA6SaveEditor' / 'consoles').glob('*')), Path('none'))
RESAVE = CONSOLE / 'sessions' / '20261219-095953' / 'dec' / 'sdimg_SAVEDATASARC0001' / 'SARC0001'
if RESAVE.exists():
    e0, s0, *_ = M._load(RESAVE.read_bytes())
    gj = [e for e in CL.worn_state(s0[M._sec(e0, N.SEC_LOOKS)], 'jason')['cache'][1] if CL._kitid(e) == JEANS]
    exp = recs[JEANS]
    for st, ly, (a, z), rows in sorted(jv, key=lambda x: -x[2][0]):
        exp = exp[:a] + json.dumps(sorted(json.loads(exp[a:z]), key=lambda r: int(r['$key'], 16)), separators=(',', ':')).encode() + exp[z:]
    check(len(gj) == 1 and gj[0] == exp and exp != recs[JEANS] and not any(legs(rows) for *_, rows in hides(gj[0])),
          "A: the owner's PS5 wrote the jeans' record back (2026-12-19 10:01): VIce's rows sorted by their layer, nothing else "
          "changed, still no row of the legs skin (the game reads each row as it stands)")
else:
    print("A: the owner's save of 2026-12-19 10:01 is not on this PC: the game's re-sort not compared")

import app  # noqa: E402
codes = {'layout', 'not_worn', 'saved_differs', 'no_cache_room', 'slot_twice', 'cache_conflict', 'row_conflict', 'too_many', 'items_limit',
         'wrong_body', 'unknown_kit', 'bad_state', 'bad_request', 'verify_failed'}
check(codes <= set(app.NPCWEAR_SAY) and all("'%s'" % c in N.__doc__ or c in N.__doc__ for c in codes),
      'A: every refusal code is in the module text and has words', sorted(codes - set(app.NPCWEAR_SAY)))
check(app._npcwear_apply(b'x', None) == (b'x', 0, [], None) and app._npcwear_apply(b'x', []) == (b'x', 0, [], None),
      'A: nothing asked: the save as it was, 0, nothing taken out')
try:
    app._npcwear_apply(b'x', [{'inv': 0, 'kit': JEANS}])
    e = None
except app.Fail as x:
    e = x
check(e is not None and e.code == 'npcwear_refused' and 'made for the other character' in e.detail, 'A: Lucia and the jeans: npcwear_refused, with words', e and e.detail)
try:
    app.job_patch(app.LIBEDIT_FILE, [], npcwear=[{'inv': 1, 'kit': JEANS}])
    e = None
except app.Fail as x:
    e = x
check(e is not None and e.code == 'bad_request', 'A: the library editor refuses it, never drops it')
src = (HERE / 'app.py').read_text('utf-8')
check(src.count("body.get('npcWear')") == 2 and src.count("'/api/npcwear'") == 1 and 'npcwear=None' in src
      and "data, nw_n, nw_room, nw_legs = _aw_said(lambda: _npcwear_apply(data, npcwear, pol), aw_from, 'npcWear')" in src and src.count('_npcwear_apply(data, npcwear') == 1
      and src.index('_npcwear_apply(data, npcwear') > src.index('_list_and_editor(first, todo, oe, mp'),
      'A: both /api/patch routes hand npcWear on, after money.patch and the Outfit editor; the read route is there')
# 2.1.11 ROOM: the pieces taken out to make room reach the Upload step (slot.madeRoom) in the page's words, 10 languages
js, loc = (HERE.parent / 'ui' / 'app.js').read_text('utf-8'), (HERE.parent / 'ui' / 'npcwear.locales.js').read_text('utf-8')
check(src.count("slot['madeRoom'] = nw_room") == 1 and src.count("pop('madeRoom', None)") == 4 and "tv('nwMadeRoom'" in js
      and '${roomLine(s)}' in js and loc.count("nwMadeRoom: '") == 10 and all(x.count('{piece}') == 1 for x in re.findall(r"nwMadeRoom: '([^']*)'", loc)),
      'A ROOM: the pieces taken out to make room are kept on the slot and named on the Upload step, in 10 languages')

# ------------------------------------------------------------------------------------------------- B
H = os.path.expanduser('~')
files = sorted(glob.glob(str(HERE / 'testdata' / '*' / 'save*.dat')))
files += sorted(glob.glob(H + '/GTA6SaveEditor/consoles/*/sessions/*/dec/**/SARC*', recursive=True), key=os.path.getmtime, reverse=True)
seen, saves = set(), []
for f in files:
    try:
        b = open(f, 'rb').read()
    except OSError:
        continue
    h = hashlib.sha256(b).hexdigest()
    if b[:4] != b'JSAV' or h in seen:
        continue
    seen.add(h)
    saves.append((h[:10], b))
    if len(saves) >= 220:                              # the testdata and the newest downloads: enough layouts, a few minutes
        break
print('B: %d distinct saves read' % len(saves))
# 2.1.10 THE HIDE LISTS: the lists the game wrote (of pieces not from VIce's data) are in the game's form, layers rising
gl, bad_gl, vice_kits = 0, [], {k for k in recs if src_of[k] == 'vice'}
for h, b in saves:
    e_, s_, *_ = M._load(b)
    for who in ('lucia', 'jason'):
        try:
            c_ = CL.worn_state(s_[M._sec(e_, N.SEC_LOOKS)], who)['cache']
        except N.fl.FeatureError:
            continue
        for e in (c_[1] if c_ else []):
            if CL._kitid(e) not in vice_kits:
                for s in json.loads(e)['$0xebacf18c']:
                    rows = [[int(r['$key'], 16)] + [int(x, 16) for x in r['$data']] for r in s['$0x35ff19d7']]
                    if len(rows) > 1:
                        gl += 1
                        if not rising(rows):
                            bad_gl.append((h, CL._kitid(e)))
check(gl >= 30 and not bad_gl, "B: every hide list of two rows or more in these saves (%d, of pieces not from VIce's data) is in the game's form" % gl, bad_gl[:6])


def sig(b):
    """The layout of Jason's part of a save: pointers (9d26590d, a saved outfit taken over, or why not), empty cache
    entries, how many kits worn, the look on."""
    r = {x['inv']: x for x in N.read(b)}.get(1)
    if not r or r['problem']:
        return ('problem', r and r['problem'])
    t = C._section(b)
    try:
        look = C._state(t, 1)['now']                     # the look on (characters.read without its slow 'again')
    except C.PlayAsError:
        look = None
    return (r['worn'], 'saved' if r.get('saved') else r.get('why'), min(r['free'], 9), len(CL.worn_state(t, 'jason')['kits'][1]) // 5, look)


def parts(b):
    ents, secs, *_ = M._load(b)
    return ents, secs, M._sec(ents, N.SEC_LOOKS), M._sec(ents, N.SEC_INV)


def rows_of(b, nth):
    return NO._closet(M._invs(parts(b)[1][parts(b)[3]])[nth], nth)['rows']


_READ = {}


def readers(b):
    """What the Outfit editor, the Characters page and Save Doctor say of a save, the parts this must not move: the Outfit
    editor's Lucia whole and Jason's saved outfits and labels (his outfit worn, what he owns and shows do change), each
    character's look, Save Doctor's verdict."""
    h = hashlib.sha256(b).digest()
    if h not in _READ:
        oe = OE.read(b)
        cs = {c['key']: c for c in oe['characters']}
        slots = [dict(x, kits=[{k: v for k, v in kit.items() if k != 'worn'} for kit in x.get('kits') or []]) for x in cs['jason']['slots']]
        o = (oe['feature'], cs['lucia'], cs['jason']['problem'], slots, cs['jason']['labels'])     # 'worn' of a saved outfit's
        # kit says whether it is worn now: the replaced piece is not
        ch = [(x['inv'], x['now'], x['problem']) for x in C.read(b)]
        sd = save_doctor.scan(b)
        _READ[h] = (o, ch, (sd.get('ok'), sd.get('count'), sorted((p.get('kind'), str(p.get('id'))) for p in sd.get('problems', []))))
    return _READ[h]


def norm(b):
    """The save as this editor writes any save it changes (money._rebuild: the game's zero padding)."""
    ents, secs, gaps, head, tail = M._load(b)
    return M._rebuild(head, [list(e) for e in ents], secs, gaps, tail)


def jason(doc):
    """Jason's parsed entry of PlayerAppearance."""
    return next(e for e in doc[N.PA.CODE]['$0x%08x' % N.SEC_LOOKS][N.PA.K_ENTS] if N.PA._hash(e['$key']) == N.PA.PEDS[1])


def ptrs(doc):
    e = jason(doc)
    return e[N.PA.K_ACTIVE]['$data'][2:], e[N.PA.K_PREF]['$data'][2:]


SLOTS11 = frozenset(CL.D.OUTFIT_SLOTS)                  # the 11 saved-outfit slots, as Save Garage's outfit data lists them


def wears_saved(b):
    """Read here on its own (not by npcwear): None unless both of Jason's pointers name one of the 11 saved-outfit slots;
    else (that slot, whether 9d26590d holds the same kits in any order)."""
    doc = json.loads(parts(b)[1][parts(b)[2]])
    a, p = ptrs(doc)
    if a != p or a not in SLOTS11:
        return None
    recs = {'%08x' % N.PA._hash(r['$key']): sorted((k[N.PA.K_KIT]['$data'], k[N.PA.K_STATE]['$data']) for k in r[N.PA.K_KITS])
            for r in jason(doc)[N.PA.K_RECS]}
    return a, bool(recs[a]) and recs[a] == recs[N.WORN]


# 2.1.11 THE LEGS: TEST 14C's body sliders as the README of the owner's PS5 test names them, and the Body editor's table
SLIM14C = {'5cd3731a': 'e3a52d1f', 'b9cb66e9': '2d29021d', '767601ee': '0959eaa2', '6dd0c267': '8a20f7ef', '90dcc65a': '37bd1cac',
           '3d021a99': 'c411ae2b', '127bfc6a': '3c70ef3c', '19e080d1': 'b4914774', '1bf7abf8': 'fe029ee3'}
VAL = {k: (s['id'], round(v, 1)) for s in BS.DATA['sliders'] for v, k in s['opts']}
LONG12 = {'c3eec7e4', '4928ba55', '5cab126b', '50d2ad58', '0e88fd75', '6de3646c', '3c16e0e6', '5eb02163', '32d06f51', '8dd0177f',
          'fffc9516', '8f35d980'}                                   # long pants by their drawing data (PART E computes it)
LONG8 = {'005cc7ba', '420477ea', '55ee74d7', '43e49b6d', '4c186c65', '733057de', 'ff1bd7df', '3db36a5d'}   # by their model


def looks(b):
    """The Characters page's reading of Jason (characters.read): 'now', 'shape', 'shapeSame' ..."""
    return {x['inv']: x for x in C.read(b)}[1]


def legs_expect(b, wants, out):
    """THE LEGS as the module text says, read by this test on its own: None, ('kept', why) or (how, {layer: kit or ''})."""
    mine = [w['kit'] for w in wants if w.get('inv') == 1 and w.get('kit')]
    if any(k in LONG12 | LONG8 for k in mine):
        how = 'slim'
    elif any(w.get('legs') == 'own' for w in wants):
        how = 'own'
    elif any(N.PIECES[k]['slot'] == BOTTOMS for k in mine) and not any(o['kit'] in LONG12 | LONG8 for o in {x['inv']: x for x in N.read(out)}[1]['on']):
        how = 'own'
    else:
        return None
    r = looks(b)
    if r.get('problem') or r.get('now') != 'own' or (how == 'slim' and not r.get('shapeSame')):
        return ('kept', 'layout' if r.get('problem') or not r else 'body' if r.get('now') == 'own' else 'look') if how == 'slim' else None
    sh = r.get('shape') or {}
    w = ({x: k for x, k in SLIM14C.items() if x not in sh or VAL.get(sh[x], (x, -9))[1] > VAL[k][1]} if how == 'slim'
         else {x: '' for x, k in SLIM14C.items() if sh.get(x) == k})
    return (how, w) if w else None


def legs_check(tag, b, out, log, wants):
    """THE LEGS on one apply, checked; -> {record key: its kits as written} of Jason's records the sliders changed, after
    checking that only their kits of TEST 14C's layers differ (the other kits: the same, the plain ones in their order)."""
    lx, me = legs_expect(b, wants, out), next((x for x in log if x['inv'] == 1), {})
    r0, r1 = looks(b), looks(out)
    if lx is None or lx[0] == 'kept':
        check(me.get('legs') == (lx[0] if lx and me else None) and me.get('legsWhy') == (lx[1] if lx and me else None)
              and 'legs' not in me.get('back', {}) and r1.get('shape') == r0.get('shape'),
              "%s: THE LEGS: Jason's body sliders stay (%s)" % (tag, lx[1] if lx else 'nothing asks for them'), (me.get('legs'), lx))
        return {}
    how, w = lx
    after = {x: k for x, k in {**(r0.get('shape') or {}), **w}.items() if k}
    rows = [x for x in M.npc_look_items(out) if x['inv'] == 1]
    check(me.get('legs') == how and me.get('legsLayers') == sorted(w) and r1.get('shape') == after and r1.get('shapeSame')
          and r1.get('now') == 'own' and len(rows) == 1 and rows[0]['shape'] == after and len(me.get('back', {}).get('legs') or []) >= 1,
          "%s: THE LEGS (%s): exactly the layers due, the Characters page and the Body editor read Jason's sliders so" % (tag, how),
          (me.get('legs'), me.get('legsLayers'), sorted(w), r1.get('shape')))
    kl = lambda r: [(k[N.PA.K_KIT]['$data'][2:], k[N.PA.K_STATE]['$data'][2:]) for k in r[N.PA.K_KITS]]   # noqa: E731
    old = {'%08x' % N.PA._hash(r['$key']): r for r in jason(json.loads(parts(b)[1][parts(b)[2]]))[N.PA.K_RECS]}
    new = {'%08x' % N.PA._hash(r['$key']): r for r in jason(json.loads(parts(out)[1][parts(out)[2]]))[N.PA.K_RECS]}
    keys = [x[0] for x in (me.get('back', {}).get('legs') or [])]
    plain = lambda ks: [x for x in ks if x[0] not in VAL]                                                  # noqa: E731
    other = lambda ks: sorted(x for x in ks if x[0] in VAL and VAL[x[0]][0] not in SLIM14C)               # noqa: E731
    mine = lambda ks: {VAL[x[0]][0]: x[0] for x in ks if x[0] in VAL and VAL[x[0]][0] in SLIM14C}         # noqa: E731
    check(keys and all(k in old and k in new and plain(kl(old[k])) == plain(kl(new[k])) and other(kl(old[k])) == other(kl(new[k]))
                       and mine(kl(new[k])) == {x: k2 for x, k2 in after.items() if x in SLIM14C} for k in keys),
          "%s: THE LEGS: in Jason's records only the kits of TEST 14C's layers changed (%s)" % (tag, ', '.join(keys)))
    return {k: new[k][N.PA.K_KITS] for k in keys if k in new}


def full_check(tag, b, wants, look=None, deep=True):
    """apply + everything PART B promises (the three readers only when deep: they take seconds); True when it was written,
    else the refusal's code. A save where Jason wears a saved outfit (D) is checked the same way, plus the two pointers."""
    saved = wears_saved(b)
    saved = saved[0] if saved and saved[1] else None
    try:
        out, log = N.apply(b, wants)
    except N.NpcWearError as e:
        return e.code
    e1, s1, ia, ii = parts(b)
    e2, s2, _, _ = parts(out)
    check([e[0] for e in e1] == [e[0] for e in e2] and all(s1[k] == s2[k] for k in range(len(s1)) if k not in (ia, ii)),
          '%s: only PlayerAppearance and the inventory change' % tag)
    pa, pb = json.loads(s1[ia]), json.loads(s2[ia])
    exp = json.loads(s1[ia])
    ej, nj = jason(exp), jason(pb)
    for rec in ej[N.PA.K_RECS]:
        if N.PA._hash(rec['$key']) == int(N.WORN, 16):
            rec[N.PA.K_KITS] = next(r for r in nj[N.PA.K_RECS] if N.PA._hash(r['$key']) == int(N.WORN, 16))[N.PA.K_KITS]
    ej[N.PA.K_HEAD] = nj[N.PA.K_HEAD]
    if saved:
        ej[N.PA.K_ACTIVE] = ej[N.PA.K_PREF] = {'$data': '0x' + N.WORN}
    lk = legs_check(tag, b, out, log, wants)                   # 2.1.11 THE LEGS: Jason's records the sliders changed
    for rec in ej[N.PA.K_RECS]:
        if '%08x' % N.PA._hash(rec['$key']) in lk:
            rec[N.PA.K_KITS] = lk['%08x' % N.PA._hash(rec['$key'])]
    check(exp == pb and ptrs(pa) == ((saved, saved) if saved else (N.WORN, N.WORN)) and ptrs(pb) == (N.WORN, N.WORN)
          and [x.get('saved') for x in log] == [saved],
          '%s: PlayerAppearance parsed: only Jason\'s worn kits, his drawing data%s changed' % (tag, ' and both pointers (saved outfit %s to 9d26590d; the saved outfit itself as it was)' % saved if saved else ''))
    a1, a2 = CL.worn_state(s1[ia], 'jason'), CL.worn_state(s2[ia], 'jason')
    old, new = a1['kits'][1], a2['kits'][1]
    want = [(w['kit'], w.get('state', BASE)) for w in wants]
    wslots = {N.PIECES[k]['slot'] for k, _ in want}
    smap = N._state(s1[ia], s1[ii], 1)['slots']
    gone = [x for x in old if '%08x' % smap.get(int(x[0], 16), 0) in wslots and x not in want]
    kept = [x for x in old if x not in gone]
    check(new == kept + [x for x in want if x not in kept], '%s: exactly the asked kits are worn, the rest in their order' % tag, (old, new))
    check(len(gone) <= len(wslots) and all(x[0] not in [k for k, _ in want] or x in want for x in gone),
          '%s: what went out is one piece per slot asked' % tag, gone)
    c1, c2 = a1['cache'][1], a2['cache'][1]
    changed = [i for i in range(len(c1)) if c1[i] != c2[i]]
    asked = {k for k, _ in want}
    by_at = {p['at']: p for x in log for p in x['pieces']}          # each piece's entry, as the log says
    # 2.1.17 PAST ENTRY 22: with no empty place 12..21 and no place of ROOM left, new entries after the last one, in the order
    # the pieces go on (the asked order), each a piece's record as written, never more than CACHE_MAX entries. 2.1.17 CACHE ROOM
    # (both characters): the places of a longer cache's entries past 22 are places too (_spots): an empty one there is taken as an
    # empty place ('new'), a record of ours there that nothing uses as ROOM's ('reused'), by the same rules as in 12..21 (until then
    # only 'refreshed' was written past 22); 0..11 and 22 never. 'refreshed' is the very piece's own record, whatever its text (2026-12-27)
    spots = list(range(12, 22)) + list(range(23, len(c1)))
    past = list(range(len(c1), len(c2)))
    check(len(c1) <= len(c2) <= max(len(c1), N.CACHE_MAX) and c1[22] == c2[22] and c1[:12] == c2[:12] and all(
              (12 <= i < 22 or i > 22 and by_at.get(i, {}).get('record') in ('refreshed', 'new', 'reused'))
              and i in by_at and CL._kitid(c2[i]) == by_at[i]['kit']
              and ((c1[i] == N.BLANK and by_at[i]['record'] == 'new') or (CL._kitid(c1[i]) == by_at[i]['kit'] and by_at[i]['record'] == 'refreshed')
                   or (all(c1[j] != N.BLANK or j in changed for j in spots) and by_at[i]['record'] == 'reused'
                       and by_at[i].get('over') == CL._kitid(c1[i])
                       and CL._kitid(c1[i]) in N.PIECES and CL._kitid(c1[i]) not in asked))
              for i in changed)
          and all(i in by_at and by_at[i]['record'] == 'new' and c2[i] == W[by_at[i]['kit']] for i in past)
          and [by_at[i]['kit'] for i in past] == [k for k, _ in want if any(by_at[i]['kit'] == k for i in past)]
          and (not past or N.BLANK not in [c2[j] for j in spots])
          and all(p['at'] in changed or p['at'] in past for p in by_at.values() if p['record'] in ('new', 'refreshed', 'reused')),
          "%s: only empty entries 12..21 of the cache taken (2.1.10: or a piece's own older record there written again, "
          "'refreshed'; 2.1.11: or with no empty one left a record of another piece of ours, 'reused'; 2.1.17: or with neither left, "
          "new entries after the last one, in the asked order: at the entry the log names; CACHE ROOM: an entry past 22 by the same "
          "rules), entries 0..11 and 22 untouched" % tag, (changed, past))
    # 2026-12-25 THE GAME'S PART: a hat, glasses (0..11) or headphones (22) whose record the game keeps there itself: that very record, untouched, and no second one
    own_at = {p['kit']: p['at'] for x in log for p in x['pieces'] if p.get('theirs')}
    check(all([e for e in c2 if CL._kitid(e) == k] == ([c1[own_at[k]]] if k in own_at else [W[k]]) for k, _ in want)
          and all((at < 12 or at == 22) and __import__('drawings').place(k) in (N.THEIRS if at < 12 else N.THEIRS_LAST) for k, at in own_at.items()),
          "%s: each kit has exactly one drawing record, ours (written()) byte for byte (2.4.0: or the game's own in its part)" % tag, own_at)
    r1, r2 = rows_of(b, 1), rows_of(out, 1)
    by2 = {x['guid']: x for x in r2}
    wanted_items = {int(k, 16): int(s, 16) for k, s in want}
    ws = {int(s, 16) for s in wslots}
    # 2.1.11 ROOM: the rows of a piece whose place a new one took go (all of them, in the wardrobe, not worn after)
    took = {int(p['over'], 16) for x in log for p in x['pieces'] if p.get('over')}
    okrows = not any(y['item'] in took for y in r2)
    for x in r1:
        y = by2.get(x['guid'])
        if y is None:
            if x['item'] in took and x['where'] == 'wardrobe' and (not x['worn'] or x['slot'] in ws):
                continue
            okrows = False
            break
        if x['item'] in wanted_items:
            okrows &= y['worn'] and y['state'] == wanted_items[x['item']]
        elif x['slot'] in ws and x['worn']:
            okrows &= not y['worn'] and y['state'] == x['state'] and y['item'] == x['item']
        else:
            okrows &= x == dict(y, row=x['row'])
    new_rows = [y for y in r2 if y['guid'] not in {x['guid'] for x in r1}]
    okrows &= all(y['item'] in wanted_items and y['worn'] and y['state'] == wanted_items[y['item']] and y['where'] == 'wardrobe'
                  and '%08x' % y['slot'] == N.PIECES['%08x' % y['item']]['slot'] for y in new_rows)
    okrows &= all(sum(1 for y in r2 if y['item'] == it) == 1 for it in wanted_items)
    okrows &= all(sum(1 for y in r2 if y['slot'] == s and y['worn']) == 1 for s in ws)
    check(okrows, "%s: the pieces' rows marked worn with their state, the old ones of those slots not, the rows of a piece whose "
          "place was taken (ROOM) gone, nothing else" % tag)
    check(M._invs(s1[ii])[0] == M._invs(s2[ii])[0], "%s: Lucia's inventory stays" % tag)
    again, log2 = N.apply(out, wants)
    check(again == out and log2 == [], '%s: the same again changes nothing' % tag)
    check(N.undo(out, [x['back'] for x in log]) == norm(b), '%s: the way back gives the save back byte for byte' % tag)
    if deep:
        rb, ro = readers(b), readers(out)
        check(rb == ro and ro[0][2] is None,
              '%s: the Outfit editor, the Characters page and Save Doctor read it as before' % tag, (rb[1], ro[1], rb[2], ro[2]))
    if look:
        kits_look = [x for x in old if x not in gone]
        check(all(x in new for x in kits_look) and all(c1[i] == c2[i] for i in range(len(c1)) if c1[i] != N.BLANK and CL._kitid(c1[i]) not in asked),
              '%s: the look (%s) keeps its pieces and their cache entries' % (tag, look))
        check({x['inv']: x for x in C.read(out)}[1]['now'] == look, '%s: the look still reads as on' % tag)
    r = {x['inv']: x for x in N.read(out)}[1]
    check(all(any(o['kit'] == k and o['state'] == s and (o['record'] == 'same' or k in own_at and o['record'] == 'other') and o['row'] == 'worn' for o in r['on']) for k, s in want),
          '%s: read() finds every piece on, with its record and its row' % tag)
    return True


groups = {}
for h, b in saves:
    groups.setdefault(sig(b), []).append((h, b))
order = sorted(groups.items(), key=lambda x: str(x[0]))
chosen = [lst[0] for _, lst in order] + [lst[1] for _, lst in order if len(lst) > 1] + [lst[2] for _, lst in order if len(lst) > 2]
print('B: %d layouts' % len(groups))
jason_ok = outfit_ok = refused_room = refused_worn = 0
tried, whys = [], {}
for h, b in chosen:                                    # one save of each layout first, then a second, a third
    if jason_ok >= 22 and outfit_ok >= 6:
        break
    r = {x['inv']: x for x in N.read(b)}.get(1, {})
    if r.get('problem') or r.get('why') or not (r.get('worn') or r.get('saved')):
        why = r.get('why') if r and not r.get('problem') else 'layout'
        if whys.get(why, 0) < 3:                        # a few of each, for the refusal
            got = refused(lambda: N.apply(b, [{'inv': 1, 'kit': JEANS}]))
            check(got == why and why in ('not_worn', 'saved_differs', 'layout'), 'save %s: refused (%s): %s' % (h, why, got))
            whys[why] = whys.get(why, 0) + 1
            refused_worn += 1
        continue
    if any(o['kit'] == JEANS and o['state'] == BASE and o['record'] == 'same' and o['row'] == 'worn' for o in r.get('on', [])):
        same_b, log_b = N.apply(b, [{'inv': 1, 'kit': JEANS}])   # 2.1.10: a download of a save the jeans went on (TEST 11)
        lx = legs_expect(b, [{'inv': 1, 'kit': JEANS}], same_b)      # 2.1.11: THE LEGS go in then, if they are not yet
        if lx is None or lx[0] == 'kept':
            check(same_b == b and log_b == [], 'save %s: the jeans already on with our record: nothing changes' % h)
        else:
            legs_check('save %s, the jeans on already' % h, b, same_b, log_b, [{'inv': 1, 'kit': JEANS}])
            check(len(log_b) == 1 and log_b[0]['pieces'] == [] and N.undo(same_b, [log_b[0]['back']]) == norm(b)
                  and N.apply(same_b, [{'inv': 1, 'kit': JEANS}]) == (same_b, []),
                  'save %s: the jeans already on with our record: only THE LEGS go in; the way back exact, the same again nothing' % h)
        continue
    got = full_check('save %s jeans' % h, b, [{'inv': 1, 'kit': JEANS}], deep=jason_ok < 6)
    check(got is True, 'save %s: the jeans go on' % h, got)
    jason_ok += got is True
    if got is True:
        tried.append(sig(b))
    if outfit_ok < 6 or r['free'] >= 9:
        got = full_check('save %s outfit' % h, b, [{'inv': 1, 'kit': k, 'state': s} for k, s in OUTFIT], deep=outfit_ok < 3)
        if got is True:
            outfit_ok += 1
        else:                                          # 2.1.17 PAST ENTRY 22: for room only with no place left after the last entry either;
            # with room now, a save that holds a record of one of the outfit's pieces in another text where none is written over (the
            # game's own part 0..11 or 22, or past 22 not ours: e.g. the game's own record of Dook's sunglasses 8d05cdc0 in entry 4) is
            # refused for that piece, as every such save was for the jeans alone (until 2.1.16 'no_cache_room' came first there)
            cc = CL.worn_state(parts(b)[1][parts(b)[2]], 'jason')['cache'][1]
            other = [k for k, _ in OUTFIT if sum(CL._kitid(e) == k for e in cc) > 1 or any(
                CL._kitid(e) == k and i not in range(12, 22) and e != W[k] and not (i > 22 and N._ours(k, e)) for i, e in enumerate(cc))]
            check(got == 'no_cache_room' and r['free'] + r['past'] < 9 or got == 'cache_conflict' and other,
                  'save %s: the outfit refused only for room (%d empty places, %d after the last entry) or for that save\'s own record of a piece '
                  'in another text (%s)' % (h, r['free'], r['past'], ', '.join(other) or '-'), got)
            refused_room += 1
print('B: jeans on %d saves, the outfit on %d; refused: %d (%s), %d no room' % (jason_ok, outfit_ok, refused_worn, whys, refused_room))
print('B: %d layouts among the saves that took the jeans: %s' % (len(set(tried)), sorted(set(map(str, tried)))))
check(jason_ok >= 20 and len(set(tried)) >= 10 and outfit_ok >= 5, 'B: at least 20 real saves (10 or more layouts) took the jeans, and 5 the whole outfit', (jason_ok, len(set(tried)), outfit_ok))

# with another character's look on (Characters): a look puts its face, hair and body entries into the cache's empty places,
# so some looks leave none (until 2.1.16: no_cache_room, nothing changed; 2.1.17 PAST ENTRY 22: the jeans' record goes in as a new
# entry after the last one); the jeans go on over the others
looked = full = 0
base = next(b for h, b in chosen if {x['inv']: x for x in N.read(b)}[1]['worn'] and {x['inv']: x for x in N.read(b)}[1]['free'] >= 9)
for lk in [x['id'] for x in C.looks() if x.get('inv') == 1]:
    if looked >= 3 and full >= 1:
        break
    try:
        lb, _ = C.apply(base, [{'inv': 1, 'look': lk, 'clothes': True}])
    except Exception:  # noqa: BLE001 - a look this save cannot take: the next one
        continue
    r = {x['inv']: x for x in N.read(lb)}[1]
    if {x['inv']: x for x in C.read(lb)}[1]['now'] != lk or not r['worn']:
        continue
    if r['free'] == 0 and not full:                    # 2.1.17: every check of B, the jeans' record after the last entry
        got = full_check('look %s (no empty place left), jeans' % lk, lb, [{'inv': 1, 'kit': JEANS}], look=lk, deep=False)
        n0 = len(CL.worn_state(parts(lb)[1][parts(lb)[2]], 'jason')['cache'][1])
        pl = [(p['record'], p['at']) for x in N.apply(lb, [{'inv': 1, 'kit': JEANS}])[1] for p in x['pieces']] if got is True else got
        check(got is True and pl == [('new', n0)], "look %s: no empty place left: the jeans' record goes in as a new entry %d after the "
              "last one (2.1.17; until 2.1.16 no_cache_room)" % (lk, n0), pl)
        full += 1
    elif r['free'] > 0 and looked < 3:
        got = full_check('look %s, jeans' % lk, lb, [{'inv': 1, 'kit': JEANS}], look=lk, deep=looked < 2)
        check(got is True, 'look %s: the jeans go on over it' % lk, got)
        looked += 1
check(looked >= 3 and full >= 1, 'B: tried with three looks on, and one that leaves no room', (looked, full))

# ------------------------------------------------------------------------------------------------- C
def _ready(b):
    r = {x['inv']: x for x in N.read(b)}.get(1, {})
    return not r.get('problem') and r.get('worn') and r.get('free', 0) >= 9


good = next(b for h, b in chosen if _ready(b))
ents, secs, ia, ii = parts(good)
t = secs[ia]
st = N._state(t, secs[ii], 1)


def with_app(t2):
    s2 = list(secs)
    s2[ia] = t2
    return M._rebuild(M._load(good)[3], [list(e) for e in ents], s2, M._load(good)[2], M._load(good)[4])


def with_inv(i2):
    s2 = list(secs)
    s2[ii] = i2
    return M._rebuild(M._load(good)[3], [list(e) for e in ents], s2, M._load(good)[2], M._load(good)[4])


filler = N.BLANK.replace(b'0x00000000', b'0x12345678', 1)                # an entry of some other piece
full = M._splice(t, [(a, z, filler) for i, (a, z) in enumerate(st['spans']) if 12 <= i < 22 and st['cache'][1][i] == N.BLANK])
# 2.1.17 PAST ENTRY 22 (until 2.1.16 this was 'C: a full cache: no_cache_room'): 12..21 full of another piece's records and no place
# of ROOM: the jeans' record goes in as a new entry after the last one; two pieces in one step, in their order; at CACHE_MAX
# entries no_cache_room, as before
n_full = len(st['cache'][1])
got = full_check('C: built, 12..21 full of another piece\'s records', with_app(full), [{'inv': 1, 'kit': JEANS}], deep=False)
fo, flg = N.apply(with_app(full), [{'inv': 1, 'kit': JEANS}])
fc = CL.worn_state(parts(fo)[1][ia], 'jason')['cache'][1]
check(got is True and [(p['record'], p['at']) for p in flg[0]['pieces']] == [('new', n_full)] and len(fc) == n_full + 1 and fc[n_full] == W[JEANS]
      and flg[0]['back'].get('past') == [[n_full, W[JEANS].decode('latin-1')]] and flg[0]['back']['cache'] == []
      and [o['record'] for o in {x['inv']: x for x in N.read(fo)}[1]['on'] if o['kit'] == JEANS] == ['same'],
      "C: 12..21 full and no place of ROOM: the jeans' record as a new entry %d after the last one ('new'), read() finds it, the way back "
      "takes exactly that entry out (2.1.17; until 2.1.16 no_cache_room)" % n_full)
two_p = [{'inv': 1, 'kit': JEANS}, {'inv': 1, 'kit': 'c12ba7d3'}]                 # the jeans and Dook's watch
got = full_check('C: built, 12..21 full, two pieces', with_app(full), two_p, deep=False)
to_, tlg = N.apply(with_app(full), two_p)
check(got is True and [(p['kit'], p['record'], p['at']) for p in tlg[0]['pieces']] == [(JEANS, 'new', n_full), ('c12ba7d3', 'new', n_full + 1)]
      and N.undo(to_, [tlg[0]['back']]) == norm(with_app(full)),
      'C: 12..21 full, two pieces in one step: two new entries after the last one, in their order; the way back exact')
check(refused(lambda: N.undo(fo, [dict(flg[0]['back'], past=[[n_full + 1, W[JEANS].decode('latin-1')]])])) == 'stale'
      and refused(lambda: N.undo(fo, [dict(flg[0]['back'], past=[[5, W[JEANS].decode('latin-1')]])])) == 'bad_request'
      and refused(lambda: N.undo(N.apply(fo, [{'inv': 1, 'kit': 'c12ba7d3'}])[0], [flg[0]['back']])) == 'stale',
      'C: the way back of the entries after the last one: stale for another place, or once a later entry follows them; one not '
      'past entry 22: bad_request')
fcs, fce = CL.worn_state(full, 'jason')['cache'][0]
capped = with_app(full[:fce - 1] + b''.join(b',' + filler for _ in range(N.CACHE_MAX - n_full)) + full[fce - 1:])
check(N.CACHE_MAX == 45 and len(CL.worn_state(parts(capped)[1][ia], 'jason')['cache'][1]) == N.CACHE_MAX
      and {x['inv']: x for x in N.read(capped)}[1]['past'] == 0 and {x['inv']: x for x in N.read(with_app(full))}[1]['past'] == N.CACHE_MAX - n_full
      and refused(lambda: N.apply(capped, [{'inv': 1, 'kit': JEANS}])) != 'no_cache_room' and at_cap(capped, JEANS),
      "C: 12..21 full and the cache at 45 entries (the cap, Nicole's PS5-seen cache): 2.2.0 SPARE: the jeans take the place of the "
      "record ranked last, named, nothing else written (before: no_cache_room); read()'s 'past' says how many can still go after the last entry")
cspan = st['cache'][0]
short = M._splice(t, [(st['spans'][22][0] - 1, st['spans'][22][1], b'')])          # entry 22 and its comma gone: 22 entries
check(refused(lambda: N.apply(with_app(short), [{'inv': 1, 'kit': JEANS}])) == 'layout', 'C: a cache of 22 entries: layout')
# 2.1.10: a longer cache (more than 23 entries, as look tools write Lucia's): the piece's record past 22 is never written
# over: another text there (VIce's, not ours since 2.1.10) is refused, nothing written; the exact text of ours there stays
cs, ce = st['cache'][0]                                   # the cache list's span: t[ce - 1] is its ']'


def longer(*more):
    return with_app(t[:ce - 1] + b''.join(b',' + e for e in more) + t[ce - 1:])


for pos, more in ((23, (recs[JEANS],)), (24, (N.BLANK, recs[JEANS]))):
    # 2.1.17 PAST ENTRY 22: this editor puts records past 22 itself now, so VIce's text of the jeans there (one of ours, as 2.1.9
    # wrote it) is written again with ours in its place, 'refreshed', as in 12..21 (until 2.1.16: cache_conflict); 2026-12-27: and so is any
    # other text of the same piece there (below: another tool's; until then cache_conflict)
    lb = longer(*more)
    lc = CL.worn_state(parts(lb)[1][parts(lb)[2]], 'jason')['cache'][1]
    got = full_check('C: a cache of %d entries, VIce\'s text of the jeans in entry %d' % (len(lc), pos), lb, [{'inv': 1, 'kit': JEANS}], deep=False)
    ro_, rl_ = N.apply(lb, [{'inv': 1, 'kit': JEANS}])
    check(len(lc) == 23 + len(more) and CL._kitid(lc[pos]) == JEANS and got is True and [(p['record'], p['at']) for p in rl_[0]['pieces']] == [('refreshed', pos)]
          and CL.worn_state(parts(ro_)[1][parts(ro_)[2]], 'jason')['cache'][1][pos] == W[JEANS],
          "C: a cache of %d entries, VIce's text of the jeans in entry %d: written again there with ours ('refreshed', 2.1.17)" % (len(lc), pos))
    lf = longer(*(more[:-1] + (recs[JEANS][:-1] + b' }',)))
    got = full_check('C: a cache of %d entries, another tool\'s text of the jeans in entry %d' % (len(lc), pos), lf, [{'inv': 1, 'kit': JEANS}], deep=False)
    rf_, rg_ = N.apply(lf, [{'inv': 1, 'kit': JEANS}])
    fa, fb = (CL.worn_state(parts(x)[1][parts(x)[2]], 'jason')['cache'][1] for x in (lf, rf_))
    check(got is True and [(p['record'], p['at']) for p in rg_[0]['pieces']] == [('refreshed', pos)] and fb[pos] == W[JEANS]
          and [x for i, x in enumerate(fa) if i != pos] == [x for i, x in enumerate(fb) if i != pos],
          "C: a cache of %d entries, another tool's text of the jeans in entry %d: written again there with ours, every other record as it was" % (len(lc), pos))
lk = longer(N.BLANK, W[JEANS])
ok_, lg = N.apply(lk, [{'inv': 1, 'kit': JEANS}])
lc1, lc2 = (CL.worn_state(parts(x)[1][parts(x)[2]], 'jason')['cache'][1] for x in (lk, ok_))
check(len(lc1) == 25 and lc1 == lc2 and [(p['record'], p['at']) for p in lg[0]['pieces']] == [('kept', 24)]
      and N.undo(ok_, [lg[0]['back']]) == norm(lk), 'C: ... the exact text of ours in entry 24: kept there, no cache entry written, the way back exact')
keep = dict(N._RECS)
try:
    N._RECS.clear()
    N._RECS.update({k: v for k, v in keep.items() if k != JEANS})
    check(refused(lambda: N.apply(good, [{'inv': 1, 'kit': JEANS}])) == 'layout', 'C: the data without the jeans record: refused')
finally:
    N._RECS.clear()
    N._RECS.update(keep)
check(refused(lambda: N.apply(good, [{'inv': 0, 'kit': JEANS}])) == 'wrong_body', "C: Lucia asked for Jason's piece: wrong_body")
check(refused(lambda: N.apply(good, [{'inv': 1, 'kit': '12345678'}])) == 'unknown_kit', 'C: an unknown piece: unknown_kit')
check(refused(lambda: N.apply(good, [{'inv': 1, 'kit': JEANS, 'state': '1e2f0834'}])) == 'bad_state', 'C: a state the record lacks: bad_state')
check(refused(lambda: N.apply(good, [{'inv': 1, 'kit': JEANS}, {'inv': 1, 'kit': '4928ba55'}])) == 'slot_twice', 'C: two pieces for one slot: slot_twice')
check(refused(lambda: N.apply(good, [])) == 'bad_request' and refused(lambda: N.apply(good, [{'inv': True, 'kit': JEANS}])) == 'bad_request',
      'C: no wants, or not in the form: bad_request')
pa = N.CL.worn_state(t, 'jason')['ptr'][N.CL.K_ACTIVE][0]
moved = M._splice(t, [(pa[0], pa[1], b'{"$data":"0x563e915a"}')])
check(refused(lambda: N.apply(with_app(moved), [{'inv': 1, 'kit': JEANS}])) == 'not_worn', 'C: Active on a saved outfit: not_worn')
other_text = recs[JEANS][:-1] + b' }'                   # the jeans' record in another text (one space more)
early = M._splice(t, [(st['spans'][5][0], st['spans'][5][1], other_text)])
check(refused(lambda: N.apply(with_app(early), [{'inv': 1, 'kit': JEANS}])) == 'cache_conflict', 'C: another text of the record in entry 5: cache_conflict')
# 2.4.0: only a hat, glasses or headphones have their record in the game's own part (893 downloads); jeans there are another tool's: above. An empty shell is none
shell = M._splice(t, [(st['spans'][5][0], st['spans'][5][1], N.BLANK.replace(b'0x00000000', b'0x' + JEANS.encode(), 1))])
check(refused(lambda: N.apply(with_app(shell), [{'inv': 1, 'kit': JEANS}])) == 'cache_conflict' and all(p in N.__dict__['THEIRS'] + N.THEIRS_LAST for p in ('9925c067', 'd49a5421', 'aa762282', '7a4cdfc3', 'bcc9a791')),
      'C: an empty entry with the piece\'s number in the game\'s part: cache_conflict; what the game keeps there itself is a hat, glasses, goggles or headphones')
# 2.1.10: VIce's text (as 2.1.9 wrote it) is another text than ours now: in the game's own part it is not written over
vice5 = M._splice(t, [(st['spans'][5][0], st['spans'][5][1], recs[JEANS])])
check(recs[JEANS] != W[JEANS] and refused(lambda: N.apply(with_app(vice5), [{'inv': 1, 'kit': JEANS}])) == 'cache_conflict',
      "C: VIce's text of the record in entry 5 (not ours since 2.1.10): cache_conflict")
# ... and in 12..21 (a save "Put it on" wrote before 2.1.10) it is written again with ours, in its place
at15 = next(i for i in range(12, 22) if st['cache'][1][i] == N.BLANK)
old15 = with_app(M._splice(t, [(st['spans'][at15][0], st['spans'][at15][1], recs[JEANS])]))
check({x['inv']: x for x in N.read(old15)}[1]['free'] == {x['inv']: x for x in N.read(good)}[1]['free'],
      "C: VIce's text of the jeans in entry %d, worn by nothing: still a free place (ROOM: a record of ours nothing uses)" % at15)
check(full_check('C: built, VIce\'s text of the jeans in entry %d' % at15, old15, [{'inv': 1, 'kit': JEANS}], deep=False) is True,
      "C: VIce's text of the jeans in entry %d (written before 2.1.10): every check of B" % at15)
o15, l15 = N.apply(old15, [{'inv': 1, 'kit': JEANS}])
c15 = CL.worn_state(parts(o15)[1][parts(o15)[2]], 'jason')['cache'][1]
check([(p['record'], p['at']) for p in l15[0]['pieces']] == [('refreshed', at15)] and c15[at15] == W[JEANS]
      and l15[0]['back']['cache'] == [[at15, recs[JEANS].decode('latin-1'), W[JEANS].decode('latin-1')]],
      "C: ... 'refreshed' in that entry with ours (the hide lists mended); the way back holds VIce's text")
if RESAVE.exists():                                     # the owner's save: the game's re-sort of VIce's text in entry 19
    rs = RESAVE.read_bytes()
    got = full_check("C: the owner's save of 2026-12-19 10:01 (the game's re-sort in entry 19)", rs, [{'inv': 1, 'kit': JEANS}], deep=True)
    if got is True:
        ro, rl = N.apply(rs, [{'inv': 1, 'kit': JEANS}])
        got = [(p['record'], p['at']) for p in rl[0]['pieces']] == [('refreshed', 19)] and \
            CL.worn_state(parts(ro)[1][parts(ro)[2]], 'jason')['cache'][1][19] == W[JEANS]
    check(got is True, "C: the owner's save of 2026-12-19 10:01: the jeans go on, entry 19 written again with ours ('refreshed')", got)
# 2.1.9: the exact text of ours in the game's own part (the game drew that piece in that save before): it stays as it is
same5 = with_app(M._splice(t, [(st['spans'][5][0], st['spans'][5][1], W[JEANS])]))
o5, l5 = N.apply(same5, [{'inv': 1, 'kit': JEANS}])
c5a, c5b = (CL.worn_state(parts(x)[1][parts(x)[2]], 'jason')['cache'][1] for x in (same5, o5))
check(c5a == c5b and [(p['record'], p['at']) for p in l5[0]['pieces']] == [('kept', 5)] and l5[0]['back']['cache'] == []
      and N.undo(o5, [l5[0]['back']]) == norm(same5) and {x['inv']: x for x in N.read(o5)}[1]['on'][-1]['record'] == 'same',
      'C: the exact text of the record in entry 5: kept there, no cache entry written, the way back exact')
twice = M._splice(t, [(st['spans'][i][0], st['spans'][i][1], recs[JEANS]) for i in range(12, 22) if st['cache'][1][i] == N.BLANK][:2])
check(refused(lambda: N.apply(with_app(twice), [{'inv': 1, 'kit': JEANS}])) == 'cache_conflict', 'C: the record twice: cache_conflict')
w = st['worn'][0]
odd = t[:w[0]] + t[w[0]:w[1]].replace(b'},{', b'}, {', 1) + t[w[1]:]
check(refused(lambda: N.apply(with_app(odd), [{'inv': 1, 'kit': JEANS}])) == 'layout', 'C: worn kits not in the game text form: layout')
inv = secs[ii]
cols = N._cols(inv, 1)
a, q = cols[NO.K_ITEM]
vals = NO._tokens(inv, a, q)
r0 = next(x for x in st['closet']['rows'] if '%08x' % x['slot'] != BOTTOMS and x['where'] == 'wardrobe')
vals[r0['row']] = b'%d' % int(JEANS, 16)
other = inv[:a] + b','.join(vals) + inv[q:]
check(refused(lambda: N.apply(with_inv(other), [{'inv': 1, 'kit': JEANS}])) == 'row_conflict', 'C: the jeans already in another slot: row_conflict')
a, q = cols[NO.K_QTY]
broken = inv[:a] + inv[a:q] + b',1' + inv[q:]
check(refused(lambda: N.apply(with_inv(broken), [{'inv': 1, 'kit': JEANS}])) == 'layout', 'C: a clothing table with columns of other lengths: layout')
n_items = st['closet']['items']
check(refused(lambda: N.apply(good, [{'inv': 1, 'kit': JEANS}], items_max=n_items)) in ('items_limit', None),
      'C: at the item cap: items_limit (or nothing added)')
has_row = any(x['item'] == int(JEANS, 16) for x in st['closet']['rows'])
if not has_row:
    check(refused(lambda: N.apply(good, [{'inv': 1, 'kit': JEANS}], items_max=n_items)) == 'items_limit', 'C: a new row past the cap: items_limit')
out, log = N.apply(good, [{'inv': 1, 'kit': JEANS}])
check(refused(lambda: N.undo(good, [log[0]['back']])) == 'stale', 'C: the way back on a save without the change: stale')
later, _ = N.apply(out, [{'inv': 1, 'kit': '4928ba55'}])
check(refused(lambda: N.undo(later, [log[0]['back']])) == 'stale', 'C: the way back after another change: stale')


# the pointers (2026-12-19, A SAVED OUTFIT WORN NOW), built on the same save: both on a saved-outfit slot that holds exactly
# the worn record's kits (the game's own state) go on; both on one that holds other kits or none, both on a slot of clothes
# the game gives for the moment, and a way back that names no saved outfit are refused
PTR = b'{"$data":"0x%s"}'                                 # a pointer as the game writes it


def rec_span(t, slot):
    m = CL._entry(t, 'jason')
    for ra, _ in N.fl.elements(t, m[CL.K_SAVED][0]):
        rm = {k: (vs, ve) for k, vs, ve in N.fl.members(t, ra)}
        if t[slice(*rm['$key'])] == b'"0x%s"' % slot.encode():
            return rm[CL.K_KITS]


def pspans(t):
    p = CL.worn_state(t, 'jason')['ptr']
    return [p[k][0] for k in (CL.K_ACTIVE, CL.K_LAST)]


def pointer_checks():
    sv, ctx = sorted(SLOTS11)[0], 'ebb951c3'                # a saved-outfit slot; the context slot most saves put Jason in
    check(getattr(N, 'SAVED', None) == SLOTS11 and len(SLOTS11) == 11 and ctx not in SLOTS11 and N.WORN not in SLOTS11,
          'C: the 11 saved-outfit slots, a context slot and 9d26590d are told apart')
    ks, worn_kits = rec_span(t, sv), st['worn'][1]

    def wearing(slot, kits=None):
        """good, with both pointers on slot (and that slot's kits, when given)."""
        ed = [(a, z, PTR % slot.encode()) for a, z in pspans(t)]
        if kits is not None:
            ed.append((ks[0], ks[1], CL._text(kits)))
        return with_app(M._splice(t, ed))

    took = wearing(sv, worn_kits)
    check(full_check('C: built, saved outfit %s worn' % sv, took, [{'inv': 1, 'kit': JEANS}], deep=False) is True,
          'C: both pointers on a saved outfit that holds the worn kits: the jeans go on')
    check(full_check('C: built, saved outfit %s worn, same kits in another order' % sv, wearing(sv, worn_kits[::-1]), [{'inv': 1, 'kit': JEANS}], deep=False) is True,
          'C: the same kits in another order (3 game-written saves hold that): the jeans go on')
    check(refused(lambda: N.apply(wearing(sv, worn_kits[:-1]), [{'inv': 1, 'kit': JEANS}])) == 'saved_differs'
          and refused(lambda: N.apply(wearing(sv, []), [{'inv': 1, 'kit': JEANS}])) == 'saved_differs',
          'C: both pointers on a saved outfit with other kits, or with none: saved_differs')
    check(refused(lambda: N.apply(wearing(ctx), [{'inv': 1, 'kit': JEANS}])) == 'not_worn', 'C: both pointers on clothes the game gives for the moment: not_worn')
    check({x['inv']: x for x in N.read(took)}[1].get('saved') == sv and {x['inv']: x for x in N.read(wearing(ctx))}[1].get('why') == 'not_worn'
          and {x['inv']: x for x in N.read(wearing(sv, []))}[1].get('why') == 'saved_differs', "C: read() says which: 'saved' or 'why'")
    tout, tlog = N.apply(took, [{'inv': 1, 'kit': JEANS}])
    back = tlog[0]['back']
    check(back.get('ptr') == [sv, sv] and tlog[0].get('saved') == sv, 'C: the way back keeps both old pointers')
    e3, ts, g3, h3, t3 = M._load(tout)
    picked = M._rebuild(h3, [list(e) for e in e3], [M._splice(s, [(a, z, PTR % sv.encode()) for a, z in pspans(s)]) if k == ia else s for k, s in enumerate(ts)], g3, t3)
    check(refused(lambda: N.undo(picked, [back])) == 'stale', 'C: the way back after the saved outfit was picked again (pointers moved): stale')
    check(refused(lambda: N.undo(tout, [dict(back, ptr=['12345678', '12345678'])])) == 'bad_request'
          and refused(lambda: N.undo(tout, [dict(back, ptr=[N.WORN, N.WORN])])) == 'bad_request', 'C: a way back that names no saved outfit: bad_request')
    other = next(x for x in sorted(SLOTS11) if x != sv and sorted(N._record_kits(t, 'jason', x) or []) != sorted(worn_kits))
    check(refused(lambda: N.undo(tout, [dict(back, ptr=[sv, other])])) == 'bad_request' and refused(lambda: N.undo(tout, [dict(back, ptr={sv: 1, other: 2})])) == 'bad_request',
          'C: a way back with two different pointers, or not a list: bad_request')
    check(refused(lambda: N.undo(tout, [dict(back, ptr=[other, other])])) == 'stale', 'C: a way back to a saved outfit that does not hold the kits it gives back: stale')
    fake = next(x for x in sorted(SLOTS11) if sorted(N._record_kits(t, 'jason', x) or []) != sorted(worn_kits))
    check(refused(lambda: N.undo(out, [dict(log[0]['back'], ptr=[fake, fake])])) == 'stale',
          'C: a pointer copy added to the way back of a save that wore 9d26590d (that saved outfit holds other kits): stale')
    check(refused(lambda: N.undo(tout, [dict(back, kits=[['0e4ce3c3"}', BASE]] + back['kits'][1:])])) == 'bad_request'
          and refused(lambda: N.undo(tout, [dict(back, cache=[[i, 'x', n] for i, o, n in back['cache']])])) == 'bad_request',
          'C: a way back whose kits or drawing data are not in the game\'s form: bad_request')
    check(N.undo(tout, [back]) == norm(took), 'C: the way back puts both pointers back, byte for byte')
    # the jeans already on in a saved outfit worn: nothing changes, the pointers stay; only the row not marked worn: the
    # mark and the pointers change together, and the way back is exact
    on_kits = CL.worn_state(ts[ia], 'jason')['kits'][1]
    tk = M._splice(ts[ia], [(a, z, PTR % sv.encode()) for a, z in pspans(ts[ia])] + [(rec_span(ts[ia], sv)[0], rec_span(ts[ia], sv)[1], CL._text(on_kits))])
    on_saved = M._rebuild(h3, [list(e) for e in e3], [tk if k == ia else s for k, s in enumerate(ts)], g3, t3)
    same, nolog = N.apply(on_saved, [{'inv': 1, 'kit': JEANS}])
    check(same == on_saved and nolog == [] and ptrs(json.loads(parts(same)[1][ia])) == (sv, sv), 'C: the jeans already on in a saved outfit worn: nothing changes, the pointers stay')
    row = next(x for x in N._state(tk, ts[ii], 1)['closet']['rows'] if x['item'] == int(JEANS, 16))
    a, q = N._cols(ts[ii], 1)[NO.K_FLAG]
    vals = NO._tokens(ts[ii], a, q)
    vals[row['row']] = b'false'
    unflagged = M._rebuild(h3, [list(e) for e in e3], [tk if k == ia else ts[ii][:a] + b','.join(vals) + ts[ii][q:] if k == ii else s for k, s in enumerate(ts)], g3, t3)
    check(full_check('C: built, the jeans in a saved outfit worn, its row not marked worn', unflagged, [{'inv': 1, 'kit': JEANS}], deep=False) is True,
          'C: only the row not marked worn: the mark and both pointers change together, the way back exact')


try:
    pointer_checks()
except Exception as e:  # noqa: BLE001 - an engine without this part: one FAIL, the rest of the test goes on
    check(False, 'C: the pointers: the engine could not do them', repr(e)[:200])


# 2.1.11 ROOM (npcwear's module text): with no empty place 12..21 left, a record of one of our pieces that nothing in the
# save uses any more is taken over; built on a real save with 9 or more empty places and nothing to take over yet
def room_checks():
    def jas(b):
        r = {x['inv']: x for x in N.read(b)}[1]
        e_, s_, *_ = M._load(b)
        return r, CL.worn_state(s_[M._sec(e_, N.SEC_LOOKS)], 'jason')['cache'][1]

    def blank_n(b):
        return sum(e == N.BLANK for e in jas(b)[1][12:22])

    base = next(b for h, b in chosen if _ready(b) and blank_n(b) >= 9 and jas(b)[0]['free'] == blank_n(b))
    e0, s0, g0, h0, tl0 = M._load(base)
    ia0, ii0, iw0 = M._sec(e0, N.SEC_LOOKS), M._sec(e0, N.SEC_INV), M._sec(e0, 0xe20d2759)
    t0 = s0[ia0]
    sv = sorted(SLOTS11)[0]                            # a saved outfit Jason does not wear here (both pointers on 9d26590d)
    had = {x['item'] for x in rows_of(base, 0) + rows_of(base, 1)}
    jkits = [k for k, p in N.PIECES.items() if p['body'] == 'jason' and k not in N._look_kits() and k not in (JEANS, '5cab126b')
             and b'"0x%s"' % k.encode() not in t0 and int(k, 16) not in had]       # named nowhere in the base, no row
    # ours: pieces whose record only this editor or VIce writes and no story outfit has; game: pieces whose record is the
    # game's own bytes (never taken: the game writes it for one bought in a shop too); here each 'game' record is named by
    # saved outfit sv. story: in a story outfit (never taken: a mission may put it on)
    ours = [k for k in jkits if N.PIECES[k].get('src', 'vice') != 'game' and k not in N._story_kits()]
    game = [k for k in jkits if N.PIECES[k].get('src', 'vice') == 'game']
    n = blank_n(base)
    other = next((k for k, p in N.PIECES.items() if p['body'] == 'jason' and p['slot'] != N.PIECES[JEANS]['slot'] and k not in ours
                  and k not in game and b'"0x%s"' % k.encode() not in t0 and int(k, 16) not in had), None)   # a second piece to put on
    check(len(ours) >= 2 and '41e002f4' in ours and len(game) >= n and n >= 9 and other is not None
          and b'"0x%s"' % JEANS.encode() not in t0 and int(JEANS, 16) not in had and '8f35d980' in N._story_kits(),
          'C ROOM: a base with %d empty places and nothing to take over; %d pieces of ours, %d with the game\'s own record (no look kit)'
          % (n, len(ours), len(game)))
    used = M._used_guids(M._invs(s0[ii0]))

    def stored(inv, nth, kit):
        """inv with a wardrobe row of kit for character nth, not worn (as the wardrobe writes one)."""
        it = int(kit, 16)
        return NO._add_garments(inv, nth, [it], used, custom={it: int(N.PIECES[kit]['slot'], 16)})[0]

    def build(t, fills, saved_kits=None, at5=None, inv=None, wheel=None, cap=True):
        """t with its empty places 12..21 given `fills` (entry texts, in order), saved outfit sv holding saved_kits, entry 5 =
        at5; the inventory and the item wheel's section as given. cap (2.1.17 PAST ENTRY 22): the cache filled after its last
        entry with another piece's entries up to CACHE_MAX, so no record can go there and ROOM alone decides, as before 2.1.17."""
        st_ = CL.worn_state(t, 'jason')
        spans = list(N.fl.elements(t, st_['cache'][0][0]))
        blanks = [i for i in range(12, 22) if st_['cache'][1][i] == N.BLANK]
        ed = [(spans[i][0], spans[i][1], x) for i, x in zip(blanks, fills)]
        if at5 is not None:
            ed.append((spans[5][0], spans[5][1], at5))
        if cap and len(st_['cache'][1]) < N.CACHE_MAX:
            ed.append((spans[-1][1], spans[-1][1], b''.join(b',' + filler for _ in range(N.CACHE_MAX - len(st_['cache'][1])))))
        t = M._splice(t, ed)
        if saved_kits is not None:
            ks = rec_span(t, sv)
            t = M._splice(t, [(ks[0], ks[1], CL._text([(k, BASE) for k in saved_kits]))])
        s2 = list(s0)
        s2[ia0] = t
        if inv is not None:
            s2[ii0] = inv
        if wheel is not None:
            s2[iw0] = wheel
        return M._rebuild(h0, [list(e) for e in e0], s2, g0, tl0), blanks

    def rows_kit(b, kit):
        return [x for x in rows_of(b, 1) if x['item'] == int(kit, 16)]

    G = game[:n]
    R = ours[:2]

    def case(tag, fn):                                 # each case on its own: one that breaks is one FAIL, the others run
        try:
            fn()
        except Exception as e:  # noqa: BLE001
            check(False, 'C ROOM (%s): could not be built or broke' % tag, repr(e)[:300])

    def ca():  # four records of ours nothing uses, the rest named by the saved outfit: read() counts four, the jeans take the first
        fa, blanks = build(t0, [W[k] for k in R] + [W[k] for k in G[:n - len(R)]], saved_kits=G[:n - len(R)])
        ra = jas(fa)[0]
        check(blank_n(fa) == 0 and ra['free'] == len(R), 'C ROOM: no empty place, %d records of ours nothing uses: read() counts them free' % len(R), ra['free'])
        got = full_check('C ROOM: built, records of ours nothing uses', fa, [{'inv': 1, 'kit': JEANS}], deep=False)
        oa, la = N.apply(fa, [{'inv': 1, 'kit': JEANS}])
        pa_ = la[0]['pieces'][0]
        check(got is True and pa_['record'] == 'reused' and pa_['at'] == blanks[0] and pa_.get('over') == R[0] and jas(oa)[1][blanks[0]] == W[JEANS]
              and pa_.get('overName') == N.PIECES[R[0]]['name'] and la[0]['back'].get('taken') == []
              and la[0]['back']['cache'] == [[blanks[0], W[R[0]].decode('latin-1'), W[JEANS].decode('latin-1')]],
              "C ROOM: the jeans take the first such place ('reused', over that piece, named); every check of B; the way back holds its record")

    def cb():  # every record named by the saved outfit: nothing to take over, refused (at the cap)
        fb, _ = build(t0, [W[k] for k in R] + [W[k] for k in G[:n - len(R)]], saved_kits=R + G[:n - len(R)])
        check(jas(fb)[0]['free'] == 0 and at_cap(fb, JEANS),
              'C ROOM: every record named by a saved outfit: free 0 (ROOM takes none), at the cap SPARE or no_cache_room')

    def cb2():  # 2.1.17 PAST ENTRY 22: the same without the cap: ROOM takes nothing, the jeans' record goes after the last entry
        fb, _ = build(t0, [W[k] for k in R] + [W[k] for k in G[:n - len(R)]], saved_kits=R + G[:n - len(R)], cap=False)
        c0 = jas(fb)[1]
        got = full_check('C ROOM: built without the cap, every record named by a saved outfit', fb, [{'inv': 1, 'kit': JEANS}], deep=False)
        ob, lb_ = N.apply(fb, [{'inv': 1, 'kit': JEANS}])
        check(got is True and jas(fb)[0]['free'] == 0 and [(p['record'], p['at'], p.get('over')) for p in lb_[0]['pieces']] == [('new', len(c0), None)]
              and jas(ob)[1][:len(c0)] == c0 and N.undo(ob, [lb_[0]['back']]) == norm(fb),
              "C ROOM, 2.1.17: every record named by a saved outfit, no cap: none taken over, the jeans' record after the last entry; "
              "the way back exact")

    def cc():  # one of them named by nothing: that one is taken over
        fc, blanks = build(t0, [W[k] for k in R] + [W[k] for k in G[:n - len(R)]], saved_kits=R[:-1] + G[:n - len(R)])
        oc, lc = N.apply(fc, [{'inv': 1, 'kit': JEANS}])
        check(jas(fc)[0]['free'] == 1 and [(p['record'], p['at'], p.get('over')) for p in lc[0]['pieces']] == [('reused', blanks[len(R) - 1], R[-1])]
              and N.undo(oc, [lc[0]['back']]) == norm(fc), 'C ROOM: one record nothing uses: that place, the way back exact')

    def cd():  # a record of ours nothing uses in the game's own part (entry 5): never taken
        fd, _ = build(t0, [W[k] for k in G[:n]], saved_kits=G[:n], at5=W[R[0]])
        check(jas(fd)[0]['free'] == 0 and at_cap(fd, JEANS, keep=range(12)),
              'C ROOM: a record of ours nothing uses in entry 5 (the game\'s part): never taken (ROOM nor SPARE), at the cap SPARE or no_cache_room')

    def ce():  # a text that is not one of ours (the game's own, here one space more): never taken
        fe, _ = build(t0, [W[R[0]][:-1] + b' }'] + [W[k] for k in G[:n - 1]], saved_kits=G[:n - 1])
        check(jas(fe)[0]['free'] == 0 and at_cap(fe, JEANS),
              'C ROOM: a record of that piece in another text than ours: never taken by ROOM, at the cap SPARE or no_cache_room')

    def cg():  # review 2026-12-19: a record that is the game's own bytes, named by nothing, no row, then a stored row: never taken
        fg, _ = build(t0, [W[k] for k in G[:n]], saved_kits=G[1:n])
        fg2, _ = build(t0, [W[k] for k in G[:n]], saved_kits=G[1:n], inv=stored(s0[ii0], 1, G[0]))
        check(jas(fg)[0]['free'] == 0 and at_cap(fg, JEANS)
              and len(rows_kit(fg2, G[0])) == 1 and jas(fg2)[0]['free'] == 0
              and at_cap(fg2, JEANS),
              "C ROOM: a record that is the game's own bytes (%s; the game writes it for a cap bought in a shop too), named by "
              "nothing, with no row or a stored row: never taken by ROOM, at the cap SPARE or no_cache_room" % G[0])

    def ch():  # review: the item wheel (ScriptOutfits) names pieces by SIGNED ids; one of ours there blocks its place (here
        # the jeans' record, c3eec7e4 past 0x80000000, and a top asked)
        w0 = s0[iw0]
        m = re.search(rb'"\$0x063fa3f2":(-?[0-9]+)', w0)
        check(m is not None, 'C ROOM: the base save has an item wheel row to name a piece on')
        wh = w0[:m.start(1)] + b'%d' % (int(JEANS, 16) - 2 ** 32) + w0[m.end(1):]
        fh, _ = build(t0, [W[JEANS]] + [W[k] for k in G[:n - 1]], saved_kits=G[:n - 1], wheel=wh)
        fh0, blanks = build(t0, [W[JEANS]] + [W[k] for k in G[:n - 1]], saved_kits=G[:n - 1])
        o0, l0 = N.apply(fh0, [{'inv': 1, 'kit': '41e002f4'}])
        check(jas(fh0)[0]['free'] == 1 and [(p['record'], p['at'], p.get('over')) for p in l0[0]['pieces']] == [('reused', blanks[0], JEANS)]
              and jas(fh)[0]['free'] == 0 and at_cap(fh, '41e002f4'),
              'C ROOM: a piece of ours on the item wheel as a signed id (%d): its place is not free, at the cap SPARE or no_cache_room (free and taken '
              'without it)' % (int(JEANS, 16) - 2 ** 32))

    def ci():  # review: a row of the piece in the other character's (Lucia's) clothing table, not worn: its place is not free
        fi, _ = build(t0, [W[R[0]]] + [W[k] for k in G[:n - 1]], saved_kits=G[:n - 1], inv=stored(s0[ii0], 0, R[0]))
        check(any(x['item'] == int(R[0], 16) for x in rows_of(fi, 0)) and jas(fi)[0]['free'] == 0
              and at_cap(fi, JEANS),
              "C ROOM: Lucia's stored row of the piece blocks Jason's place: free 0, at the cap SPARE or no_cache_room")

    def cj():  # review: two pieces in one step take two places, in order; every check of B, the way back exact
        two = R[:2]
        fj, blanks = build(t0, [W[k] for k in two] + [W[k] for k in G[:n - 2]], saved_kits=G[:n - 2])
        wj = [{'inv': 1, 'kit': JEANS}, {'inv': 1, 'kit': other}]
        got = full_check('C ROOM: built, two records of ours nothing uses, two pieces asked', fj, wj, deep=False)
        oj, lj = N.apply(fj, wj)
        check(got is True and [(p['kit'], p['record'], p['at'], p.get('over')) for p in lj[0]['pieces']]
              == [(JEANS, 'reused', blanks[0], two[0]), (other, 'reused', blanks[1], two[1])] and N.undo(oj, [lj[0]['back']]) == norm(fj),
              'C ROOM: two pieces in one step take the two places, in order; the way back exact')

    def cl():  # review 2: a story outfit's piece (8f35d980, The Cartel Heist dress trousers) with a stored row: never taken
        fl_, _ = build(t0, [W['8f35d980']] + [W[k] for k in G[:n - 1]], saved_kits=G[:n - 1], inv=stored(s0[ii0], 1, '8f35d980'))
        check(len(rows_kit(fl_, '8f35d980')) == 1 and jas(fl_)[0]['free'] == 0
              and at_cap(fl_, JEANS),
              "C ROOM: a story outfit's piece (8f35d980, The Cartel Heist dress trousers), its record and a stored row, named by "
              "nothing else: never taken by ROOM, at the cap SPARE or no_cache_room")

    def ck():  # review: the piece whose place is taken has a stored row: the row goes out with it, named; the way back puts both
        fk, blanks = build(t0, [W[R[0]]] + [W[k] for k in G[:n - 1]], saved_kits=G[:n - 1], inv=stored(s0[ii0], 1, R[0]))
        got = full_check('C ROOM: built, a record of ours nothing uses, its stored row', fk, [{'inv': 1, 'kit': JEANS}], deep=False)
        ok_, lk = N.apply(fk, [{'inv': 1, 'kit': JEANS}])
        pk_ = lk[0]['pieces'][0]
        back = N.undo(ok_, [lk[0]['back']])
        check(got is True and len(rows_kit(fk, R[0])) == 1 and not rows_kit(fk, R[0])[0]['worn'] and jas(fk)[0]['free'] == 1
              and (pk_['record'], pk_['at'], pk_.get('over'), pk_.get('overName')) == ('reused', blanks[0], R[0], N.PIECES[R[0]]['name'])
              and rows_kit(ok_, R[0]) == [] and len(lk[0]['back'].get('taken') or []) == 1 and len(rows_of(ok_, 1)) == len(rows_of(fk, 1))
              and back == norm(fk) and rows_kit(back, R[0]) == rows_kit(fk, R[0]),
              "C ROOM: the stored row of the piece whose place is taken goes out with its record (one row in, one out), the log "
              "names it, the way back puts the record and the row back byte for byte")

    def cf():  # the piece going out in the same edit frees its own place: distressed jeans worn, every other place used
        b1, l1 = N.apply(base, [{'inv': 1, 'kit': '5cab126b'}])
        e1, s1_, g1, h1, tl1 = M._load(b1)
        t1 = s1_[M._sec(e1, N.SEC_LOOKS)]
        left = [i for i in range(12, 22) if CL.worn_state(t1, 'jason')['cache'][1][i] == N.BLANK]
        s2 = list(s1_)
        st1 = CL.worn_state(t1, 'jason')
        spans1 = list(N.fl.elements(t1, st1['cache'][0][0]))
        t1 = M._splice(t1, [(spans1[i][0], spans1[i][1], W[k]) for i, k in zip(left, G)])
        ks = rec_span(t1, sv)
        s2[M._sec(e1, N.SEC_LOOKS)] = M._splice(t1, [(ks[0], ks[1], CL._text([(k, BASE) for k in G[:len(left)]]))])
        ff = M._rebuild(h1, [list(e) for e in e1], s2, g1, tl1)
        at_d = l1[0]['pieces'][0]['at']
        rf = jas(ff)[0]
        check(rf['free'] == 0 and [o.get('frees') for o in rf['on'] if o['kit'] == '5cab126b'] == [True],
              "C ROOM: read(): the distressed jeans on, free 0, but its place is free once another piece of its slot goes on "
              "('frees', the page counts it)")
        got = full_check('C ROOM: built, the distressed jeans worn, every other place used', ff, [{'inv': 1, 'kit': JEANS}], deep=False)
        of, lf = N.apply(ff, [{'inv': 1, 'kit': JEANS}])
        check(got is True and [(p['record'], p['at'], p.get('over'), p['replaced']) for p in lf[0]['pieces']]
              == [('reused', at_d, '5cab126b', '5cab126b@' + BASE)] and len(rows_kit(ff, '5cab126b')) == 1 and rows_kit(of, '5cab126b') == []
              and N.undo(of, [lf[0]['back']]) == norm(ff),
              "C ROOM: the jeans in place of the distressed jeans take that piece's own place and its row goes out; the way back exact")

    for tag, fn in (('a', ca), ('b', cb), ('b2', cb2), ('c', cc), ('d', cd), ('e', ce), ('g', cg), ('h', ch), ('i', ci), ('j', cj), ('k', ck),
                    ('l', cl), ('f', cf)):
        case(tag, fn)

def room_real():
    """review 2026-12-19, save 004debe2ddcd000a: its empty places filled with look records, the jeans used to take the place
    of cap b29f5921 (on Jason's item wheel, a signed id) and a second piece that of cap bc91451d (selected on the wheel)."""
    got = None
    for f in sorted(glob.glob(H + '/GTA6SaveEditor/consoles/*/sessions/*/dec/**/SARC*', recursive=True)):
        x = Path(f).read_bytes()
        if hashlib.sha256(x).hexdigest()[:16] == '004debe2ddcd000a':
            got = x
            break
    if got is None:
        print('  (C ROOM: save 004debe2ddcd000a is not on this PC: the review case is not checked here)')
        return
    ents, secs, gaps, head, tail = M._load(got)
    ia = M._sec(ents, N.SEC_LOOKS)
    t = secs[ia]
    st = CL.worn_state(t, 'jason')
    spans = list(N.fl.elements(t, st['cache'][0][0]))
    fill = [k for k, p in N.PIECES.items() if p['body'] == 'jason' and k in N._look_kits() and b'"0x%s"' % k.encode() not in t]
    blanks = [i for i in range(12, 22) if st['cache'][1][i] == N.BLANK]
    caps = [i for i in range(12, 22) if CL._kitid(st['cache'][1][i]) in ('b29f5921', 'bc91451d')]
    # 2.1.17 PAST ENTRY 22: at the cap (the cache filled after its last entry up to CACHE_MAX) ROOM alone decides, as before; without
    # it the jeans' record goes after the last entry, and still neither cap is taken
    for cap in (True, False):
        more = [(spans[-1][1], spans[-1][1], b''.join(b',' + filler for _ in range(N.CACHE_MAX - len(spans))))] if cap and len(spans) < N.CACHE_MAX else []
        s2 = list(secs)
        s2[ia] = M._splice(t, [(spans[i][0], spans[i][1], W[k]) for i, k in zip(blanks, fill)] + more)
        fb = M._rebuild(head, [list(e) for e in ents], s2, gaps, tail)
        try:
            _, log = N.apply(fb, [{'inv': 1, 'kit': JEANS}])
            took = [(p['record'], p['at'], p.get('over')) for x in log for p in x['pieces']]
        except N.NpcWearError as e:
            took = e.code
        want = [('new', len(spans), None)]
        check(len(caps) == 2 and len(blanks) <= len(fill) and {x['inv']: x for x in N.read(fb)}[1]['free'] == 0 and (at_cap(fb, JEANS) if cap else took == want),
              'C ROOM: save 004debe2ddcd000a, every place used: neither cap on the item wheel (b29f5921, bc91451d) is taken, free 0, %s'
              % ('at the cap: SPARE (2.2.0; before no_cache_room)' if cap else "no cap: the jeans' record after the last entry (2.1.17)"), (caps, took))


try:
    room_checks()
except Exception as e:  # noqa: BLE001 - one FAIL, the rest of the test goes on
    check(False, 'C ROOM: could not be built', repr(e)[:300])
try:
    room_real()
except Exception as e:  # noqa: BLE001 - one FAIL, the rest of the test goes on
    check(False, 'C ROOM: the review case could not be built', repr(e)[:300])

# ------------------------------------------------------------------------------------------------- D
# real saves where Jason wears a saved outfit (2026-12-19, the owner: "just wear it and it will show"): the owner's two
# slots of 20261219-014009 first, then every other such save read in B; and the game's own wardrobe step they copy
SESS = CONSOLE / 'sessions'
OWNER = [SESS / '20261219-014009' / 'dec' / ('sdimg_SAVEDATA' + s) / s for s in ('SARC0005', 'SARC0000')]
dsaves = [('%s of 20261219-014009' % p.name, p.read_bytes()) for p in OWNER if p.exists()]
first = {hashlib.sha256(b).hexdigest()[:10] for _, b in dsaves}
dsaves += [(h, b) for h, b in saves if h not in first]
on_saved = fits = differs = context = 0
owner_ok = []
for h, b in dsaves:
    r = {x['inv']: x for x in N.read(b)}.get(1, {})
    if r.get('problem'):
        continue
    ws = wears_saved(b)                                # read here on its own, not by npcwear
    if ws and ws[1] and on_saved < 14:
        got = full_check('D: save %s, saved outfit %s' % (h, ws[0]), b, [{'inv': 1, 'kit': JEANS}], deep=on_saved < 4)
        check(got is True and r.get('saved') == ws[0], 'D: save %s: Jason wears saved outfit %s; read() says so, the jeans go on with no step in the game' % (h, ws[0]), got)
        on_saved += got is True
        if got is True and h.startswith('SARC'):
            owner_ok.append(h)
        if got is True and fits < 3 and r['free'] >= 9:
            got = full_check('D: save %s, saved outfit, Dook\'s outfit' % h, b, [{'inv': 1, 'kit': k, 'state': s} for k, s in OUTFIT], deep=False)
            check(got is True, "D: save %s: Dook's whole outfit goes on over a saved outfit" % h, got)
            fits += got is True
    elif ws and not ws[1] and differs < 3:
        check(refused(lambda: N.apply(b, [{'inv': 1, 'kit': JEANS}])) == 'saved_differs' and r.get('why') == 'saved_differs',
              'D: save %s: 9d26590d holds other kits than the saved outfit worn: saved_differs' % h)
        differs += 1
    elif not ws and ptrs(json.loads(parts(b)[1][parts(b)[2]])) != (N.WORN, N.WORN) and context < 3:
        check(refused(lambda: N.apply(b, [{'inv': 1, 'kit': JEANS}])) == 'not_worn' and r.get('why') == 'not_worn',
              'D: save %s: clothes the game gave for the moment: not_worn' % h)
        context += 1
print('D: %d saves with a saved outfit worn took the jeans (the owner\'s: %s), %d Dook\'s outfit; refused %d saved_differs, %d not_worn'
      % (on_saved, owner_ok, fits, differs, context))
check(on_saved >= 10 and fits >= 1 and differs >= 1 and context >= 1 and len(owner_ok) == len(OWNER if all(p.exists() for p in OWNER) else owner_ok),
      'D: at least 10 real saves in a saved outfit took the jeans (the owner\'s two of 2026-12-19 among them), and both refusals on real saves',
      (on_saved, owner_ok, fits, differs, context))
# the game's own step (module text): the owner's SARC0001 as his PS5 loaded it (2026-12-19 01:22, the copy uploaded) and as the
# game saved it after he changed one piece at a wardrobe (01:40)
PAIR = [SESS / '20261219-012208' / 'mod' / 'sdimg_SAVEDATASARC0001' / 'SARC0001', SESS / '20261219-014009' / 'dec' / 'sdimg_SAVEDATASARC0001' / 'SARC0001']
if all(p.exists() for p in PAIR):
    gb, ga = (p.read_bytes() for p in PAIR)
    (jb, cb), (ja, ca) = ((jason(json.loads(parts(x)[1][parts(x)[2]])), CL.worn_state(parts(x)[1][parts(x)[2]], 'jason')['cache'][1]) for x in (gb, ga))
    rb_, ra_ = ({N.PA._hash(r['$key']): r for r in e[N.PA.K_RECS]} for e in (jb, ja))
    S0, W0 = N.PA._hash(jb[N.PA.K_ACTIVE]), int(N.WORN, 16)
    kl = lambda r: [(k[N.PA.K_KIT]['$data'], k[N.PA.K_STATE]['$data']) for k in r[N.PA.K_KITS]]   # noqa: E731
    gone, came = [x for x in kl(rb_[W0]) if x not in kl(ra_[W0])], [x for x in kl(ra_[W0]) if x not in kl(rb_[W0])]
    check('%08x' % S0 in SLOTS11 and N.PA._hash(jb[N.PA.K_PREF]) == S0 and N.PA._hash(ja[N.PA.K_ACTIVE]) == N.PA._hash(ja[N.PA.K_PREF]) == W0
          and kl(rb_[W0]) == kl(rb_[S0]) and rb_[S0] == ra_[S0] and len(gone) == len(came) == 1 and kl(ra_[W0])[-1] == came[0]
          and [x for x in kl(rb_[W0]) if x not in gone] == kl(ra_[W0])[:-1] and cb == ca,
          "D: the game's own wardrobe step (the owner's SARC0001): both pointers from saved outfit %08x to 9d26590d, which held its kits; one piece "
          "out, the new one at the end; the saved outfit and the drawing data as they were" % S0, (gone, came))
    mo, ml = N.apply(gb, [{'inv': 1, 'kit': JEANS}])
    jo = jason(json.loads(parts(mo)[1][parts(mo)[2]]))
    ro = {N.PA._hash(r['$key']): r for r in jo[N.PA.K_RECS]}
    check(ptrs(json.loads(parts(mo)[1][parts(mo)[2]])) == (N.WORN, N.WORN) and ro[S0] == rb_[S0]
          and kl(ro[W0]) == [x for x in kl(rb_[W0]) if x[0] != '0x0e4ce3c3'] + [('0x' + JEANS, '0x' + BASE)],
          'D: ours on the save his PS5 loaded: the same pointers as the game wrote, the saved outfit as it was, the jeans in place of his bottoms at the end')
else:
    print("D: the owner's SARC0001 of 2026-12-19 01:22 / 01:40 is not on this PC: the game's own step not compared")

# ------------------------------------------------------------------------------------------------- E
# 2.1.11 THE LEGS (the owner's PS5, 2026-12-19: TEST 14C "perfect"): long pants for Jason bring TEST 14C's body sliders
from sgx import garmentfamilies as GF  # noqa: E402

legs_bits = lambda rows: sum(bin(w).count('1') for r in rows or () if r[0] == 0xe0622b84 for w in r[1:])   # noqa: E731
every = [0] * 8
for rec in W.values():
    for _, _, _, rows in N.hide_lists(rec):
        for r in rows or ():
            if r[0] == 0xe0622b84:
                every = [a | w for a, w in zip(every, r[1:])]
half = sum(bin(w).count('1') for w in every) / 2
by_data = {k for k, p in N.PIECES.items() if p['body'] == 'jason'
           and any(st == BASE and legs_bits(rows) > half for st, _, _, rows in N.hide_lists(W[k]))}
kind = lambda k: (N.PIECES[k]['model'] or (GF.VARIANTS.get(k) or ['x:'])[0].split(':')[1]).split('_')[0]   # noqa: E731
by_model = {k for k, p in N.PIECES.items() if p['body'] == 'jason' and N.GROUP_OF.get(p['slot']) == 'bottoms'
            and kind(k).startswith('pants') and kind(k) != 'pantscropped'}
lp = getattr(N, 'long_pants', lambda k: False)                    # (an engine without THE LEGS: none)
long_all = {k for k in N.PIECES if lp(k)}
check(half * 2 == 237 and by_data == LONG12 and by_model == LONG12 | LONG8 and long_all == LONG12 | LONG8
      and all(N.PIECES[k]['slot'] == BOTTOMS for k in long_all) and not lp('c13e6c56')
      and not any(lp(k) for k, p in N.PIECES.items() if p['body'] == 'lucia'),
      "E: long pants are Jason's 20 bottoms: 12 by their drawing data (their base style hides more than half of the 237 regions "
      "of his legs skin), 8 more by their model (long trousers, VIce's hide lists misread); no shoes, no piece of Lucia's",
      (half * 2, sorted(by_data ^ LONG12), sorted(long_all ^ (LONG12 | LONG8))))
check(getattr(N, 'slim_kits', dict)() == SLIM14C and {VAL[k] for k in SLIM14C.values()} == {
          ('5cd3731a', -0.3), ('b9cb66e9', -0.3), ('767601ee', -0.3), ('6dd0c267', -1.0), ('90dcc65a', 0.2), ('3d021a99', 0.2),
          ('127bfc6a', 0.2), ('19e080d1', 0.0), ('1bf7abf8', 0.0)},
      "E: the sliders are TEST 14C's: weight thigh/calf/butt -0.3, weight hip -1, muscle thigh/calf/butt 0.2, muscle hip 0, "
      "thigh upper width 0 (the README's kits)")
offs = N.offers()['characters']
check({p['kit'] for p in offs['jason'] if p.get('slims')} == LONG12 | LONG8 and not any(p.get('slims') for p in offs['lucia']),
      "E: offers() marks exactly those 20 ('slims'): the page's line")


def legs_case():
    t11 = SESS / '20261219-104142' / 'dec' / 'sdimg_SAVEDATASARC0001' / 'SARC0001'      # the owner's TEST 11: the jeans on
    b0 = t11.read_bytes() if t11.exists() else next(b for h, b in chosen if looks(b).get('now') == 'own' and _ready(b))
    tag = "E: the owner's TEST 11 save" if t11.exists() else 'E: a save'
    jw = [{'inv': 1, 'kit': JEANS}]
    sd0 = save_doctor.scan(b0)
    out, log = N.apply(b0, jw)
    lk = legs_check(tag, b0, out, log, jw)
    sd = save_doctor.scan(out)
    r = {x['inv']: x for x in N.read(out)}[1]
    check(looks(b0).get('shape') == {} and looks(out).get('shape') == SLIM14C and len(lk) >= 1 and r['legs'] == 'slim'
          and not r['legsBack'] and (sd.get('ok'), sd.get('count'), sorted(str(p) for p in sd.get('problems', [])))
          == (sd0.get('ok'), sd0.get('count'), sorted(str(p) for p in sd0.get('problems', [])))
          and N.undo(out, [x['back'] for x in log]) == norm(b0) and N.apply(out, jw) == (out, [])
          and {x['inv']: x for x in N.read(out)}[0] == {x['inv']: x for x in N.read(b0)}[0],
          "%s, no sliders of his: the jeans bring TEST 14C's nine; read() says slim; Save Doctor the same; the way back exact; "
          "the same again nothing; Lucia as she was" % tag)
    # his own sliders: one thinner (weight thigh -0.5) stays, a thicker one (muscle thigh 0.6) gives way, the same (hip -1) stays
    kit = {v: k for k, v in VAL.items()}
    mine = {'5cd3731a': kit[('5cd3731a', -0.5)], '90dcc65a': kit[('90dcc65a', 0.6)], '6dd0c267': kit[('6dd0c267', -1.0)]}
    bs, _ = C.apply(b0, [{'inv': 1, 'look': None, 'shape': dict(mine)}])
    o2, l2 = N.apply(bs, jw)
    legs_check(tag + ', his own sliders', bs, o2, l2, jw)
    sh = looks(o2).get('shape') or {}
    check(sh.get('5cd3731a') == mine['5cd3731a'] and sh.get('90dcc65a') == SLIM14C['90dcc65a'] and sh.get('6dd0c267') == mine['6dd0c267']
          and sorted(l2[0].get('legsLayers') or []) == sorted(set(SLIM14C) - {'5cd3731a', '6dd0c267'})
          and l2[0].get('legsReplaced') == {'90dcc65a': mine['90dcc65a']}
          and N.undo(o2, [x['back'] for x in l2]) == norm(bs) and looks(N.undo(o2, [x['back'] for x in l2])).get('shape') == mine,
          '%s, his own sliders: his thinner one and his equal one stay, the thicker one gives way and is named '
          "('legsReplaced', the app keeps it); the way back gives his own three back byte for byte" % tag, sh)
    # review of e52a7d5: a layer the Body editor sets in the same Prepare stays as he asks ({'legs': 'keep'}, the app's)
    o2k, l2k = N.apply(bs, jw + [{'inv': 1, 'legs': 'keep', 'layers': ['90dcc65a']}])
    check((looks(o2k).get('shape') or {}).get('90dcc65a') == mine['90dcc65a'] and '90dcc65a' not in (l2k[0].get('legsLayers') or ['90dcc65a'])
          and not l2k[0].get('legsReplaced'),
          "%s: a layer the Body editor sets in the same Prepare (muscle thigh 0.6) stays as he asks" % tag)
    # another part of the editor puts shorts on him (board shorts of his own rig, shortsboard_mr1 c04b24aa): THE LEGS come off
    e, s, g, h, t = M._load(out)
    ia = M._sec(e, N.SEC_LOOKS)
    st = CL.worn_state(s[ia], 'jason')
    s2 = list(s)
    s2[ia] = M._splice(s[ia], [(st['kits'][0][0], st['kits'][0][1], CL._text([(k, v) if k != JEANS else ('c04b24aa', BASE) for k, v in st['kits'][1]]))])
    sho = M._rebuild(h, [list(x) for x in e], s2, g, t)
    rs = {x['inv']: x for x in N.read(sho)}[1]
    a3, l3 = N.legs_after(out, sho)
    check(rs['legs'] == 'slim' and rs['legsBack'] and l3 and l3.get('legs') == 'own' and looks(a3).get('shape') == {}
          and not {x['inv']: x for x in N.read(a3)}[1]['legs'] and N.undo(a3, [l3['back']]) == norm(sho)
          and N.legs_after(out, out)[1] is None and N.legs_after(b0, out)[1] is None,
          '%s: shorts put on by another part of the editor: read() offers his own legs back, and after the Prepare (legs_after) '
          "TEST 14C's sliders come off; the way back exact; nothing when his bottoms did not change or are long pants of ours" % tag)
    # his own legs back, asked ({'inv': 1, 'legs': 'own'}: the page's one button), and refusals of other forms
    o4, l4 = N.apply(sho, [{'inv': 1, 'legs': 'own'}])
    check(l4 and l4[0]['legs'] == 'own' and l4[0]['pieces'] == [] and looks(o4).get('shape') == {} and N.undo(o4, [l4[0]['back']]) == norm(sho)
          and N.apply(o4, [{'inv': 1, 'legs': 'own'}]) == (o4, []),
          "%s: \"Give Jason his own legs back\": TEST 14C's sliders out, the way back exact, the same again nothing" % tag)
    o5, l5 = N.apply(o2, [{'inv': 1, 'legs': 'own', 'mine': l2[0].get('legsReplaced') or {}}])
    check(looks(o5).get('shape') == {'5cd3731a': mine['5cd3731a'], '90dcc65a': mine['90dcc65a']} and N.undo(o5, [l5[0]['back']]) == norm(o2),
          "%s: his own legs back after his own sliders: his kept thicker one comes back exactly, his thinner one stays (his "
          "equal one cannot be told from ours)" % tag, looks(o5).get('shape'))
    for bad_w in ([{'inv': 0, 'legs': 'own'}], [{'inv': True, 'legs': 'own'}], [{'inv': 1, 'legs': 'slim'}],
                  [{'inv': 1, 'legs': 'own'}, {'inv': 1, 'legs': 'own'}], [{'inv': 1, 'legs': 'own', 'kit': JEANS}],
                  [{'inv': 1, 'legs': 'own', 'mine': {'90dcc65a': 'e3a52d1f'}}], [{'inv': 1, 'legs': 'keep', 'layers': ['x']}],
                  [{'inv': 1, 'legs': 'keep', 'layers': ['90dcc65a']}]):
        check(refused(lambda: N.apply(sho, bad_w)) == 'bad_request', 'E: refused, nothing written: %r' % (bad_w,))
    # the app: the count, the log, the after-Prepare rule (not when the Body editor sets his sliders in the same Prepare)
    import app
    ao, an, _, al = app._npcwear_apply(sho, [{'inv': 1, 'legs': 'own'}])
    src = (HERE / 'app.py').read_text('utf-8')
    check(ao == o4 and an == 1 and (al or {}).get('legs') == 'own' and app._legs_after(out, sho) == (a3, 1, 'own')
          and app._legs_after(out, out) == (out, 0, None) and "else _legs_after(raw, data, legs['mine'])" in src
          and src.index('_legs_after(raw, data') > src.index('_trophies_apply(data, trophies)'),
          'E: the app counts the legs as a change and runs legs_after last in a Prepare')


try:
    legs_case()
except Exception as e:  # noqa: BLE001 - one FAIL, the rest of the test goes on
    check(False, 'E: THE LEGS could not be built or broke', repr(e)[:300])


def legs_prepare():
    """Review of e52a7d5: THE LEGS through app._patch_one on a temp slot (a temp data folder; nothing of the user's), one
    case per promise: a case that breaks is one FAIL and the others run."""
    import random
    import tempfile
    import app
    b0 = (SESS / '20261219-095953' / 'dec' / 'sdimg_SAVEDATASARC0001' / 'SARC0001')
    b0 = b0.read_bytes() if b0.exists() else next(b for h, b in chosen if looks(b).get('now') == 'own' and _ready(b) and not looks(b).get('shape'))
    tmp = Path(tempfile.mkdtemp(prefix='legs_prepare_'))
    keep_data, app.DATA = app.DATA, tmp / 'data'
    app.DATA.mkdir()
    (tmp / 'slot').mkdir()
    slot = {'file': 'sdimg_SAVEDATASARC0001', 'dir': str(tmp / 'slot'), 'inner': 'SARC0001', 'items': [], 'accountId': '0', 'account': 'TESTACCOUNT'}
    kept = app.DATA / 'legs_kept' / 'TESTACCOUNT.json'

    def prepare(b, changes, **parts):
        made, said = [], []
        (tmp / 'slot' / 'SARC0001').write_bytes(b)
        real = app._import_slot, app._find_slot, app._check_size, app.log
        app._import_slot = lambda s, data, ch, *a, **k: made.append(data)
        app._find_slot = lambda n: slot if n == slot['file'] else None
        app._check_size = lambda s, d: None
        app.log = lambda m: said.append(str(m))
        M._RNG = random.Random(7)
        try:
            app._patch_one(slot, changes, **parts)
        except app.Fail as e:
            return None, said + ['FAIL %s %s' % (e.code, e.detail)]
        finally:
            app._import_slot, app._find_slot, app._check_size, app.log = real
        return (made[0] if made else None), said

    kit = {v: k for k, v in VAL.items()}
    val = lambda b: {VAL[k][0]: VAL[k][1] for k in (looks(b).get('shape') or {}).values()} if b else None   # noqa: E731
    body = lambda b, pick: {'src': 'characters', 'inv': 1, 'idx': 0, 'value': 0, 'newValue': 1, 'now': 'own', 'look': None,   # noqa: E731
                            'clothes': False, 'shape': pick, 'shapeNow': looks(b).get('shape') or {}}
    copy = lambda: (json.loads(kept.read_text('utf-8')).get('copies') or [{}]) if kept.exists() else [{}]   # noqa: E731
    mine = {'5cd3731a': kit[('5cd3731a', 0.5)], '90dcc65a': kit[('90dcc65a', 0.6)]}
    mine_val = {'5cd3731a': 0.5, '90dcc65a': 0.6}
    slim = {x: VAL[k][1] for x, k in SLIM14C.items()}
    pol = app.money_policy(app.policy_now())

    def wears_long(b):
        e_, s_, *_ = M._load(b)
        t_ = s_[M._sec(e_, N.SEC_LOOKS)]
        return any(k in LONG12 | LONG8 for k, _ in N._worn_now(t_, N._state(t_, s_[M._sec(e_, N.SEC_INV)], 1)))
    got = {}

    def stage(name):                                   # the Prepares the cases share, each made once
        if name not in got:
            if name == 'b1':
                got[name] = prepare(b0, [body(b0, mine)])[0]
            elif name == 'b2':
                if kept.exists():
                    kept.unlink()
                got[name] = prepare(stage('b1'), [], npcwear=[{'inv': 1, 'kit': JEANS}])
            elif name == 'wear':
                b2 = stage('b2')[0]
                v = [x for x in M.scan(b2, pol)['items'] if x.get('kind') == 'presets' and x['inv'] == 1][0]['value']
                got[name] = None
                for i in range(60):
                    ch = {'src': 'preset', 'inv': 1, 'idx': 0, 'value': v, 'newValue': v + 1, 'pick': [i], 'wear': i}
                    try:
                        if not wears_long(M.patch(b2, [ch], pol)[0]):
                            got[name] = ch
                            break
                    except M.SaveError:
                        continue
        return got[name]

    def fresh_b2():                                    # the jeans after his own sliders, his two kept (again)
        got.pop('b2', None)
        return stage('b2')[0]

    def case(tag, fn):
        try:
            fn()
        except Exception as e:  # noqa: BLE001
            check(False, 'F (%s): could not be built or broke' % tag, repr(e)[:300])

    def f_kept():
        b2, s2 = stage('b2')
        check(val(stage('b1')) == mine_val and val(b2) == slim and copy()[0].get('mine') == mine
              and any('Weight: thigh +0.5, Muscle: thigh +0.6 are kept on this PC' in x for x in s2),
              'F: Prepare 2 (the jeans) after his own thicker sliders (Prepare 1, the Body editor): the slimmer legs, his two '
              'kept on this PC for this slot and game, the log names them', (val(b2), copy()))

    def f_back():
        b3, s3 = prepare(fresh_b2(), [], npcwear=[{'inv': 1, 'legs': 'own'}])
        check(val(b3) == mine_val and copy() == [{}] and any('his own legs back' in x for x in s3),
              'F: Prepare 3, "Give Jason his own legs back": his thicker sliders exactly as he had them; the kept copy goes', (val(b3), copy()))

    def f_together():
        if kept.exists():
            kept.unlink()
        b4, _ = prepare(b0, [body(b0, mine)], npcwear=[{'inv': 1, 'kit': JEANS}])
        check(val(b4) == dict(slim, **mine_val) and copy() == [{}],
              'F: the Body editor and the jeans in one Prepare: the layers he sets stay as he asks, the other seven slimmer, '
              'nothing to keep', val(b4))

    def f_wear():
        b2 = fresh_b2()
        check(stage('wear') is not None, 'F: a saved outfit of the game to put on with "Wear it now" (no NPC long pants in it)')
        b5, s5 = prepare(b2, [stage('wear')])
        check(b5 is not None and not wears_long(b5) and val(b5) == mine_val and copy() == [{}] and any('his own legs back' in x for x in s5),
              'F: another part of the editor ("Wear it now" a saved outfit) takes the jeans off: his own legs back after the '
              'Prepare, his kept thicker sliders exactly', val(b5) or s5[-2:])

    def f_wear_body():
        b2 = fresh_b2()
        b6, _ = prepare(b2, [stage('wear'), body(b2, {'5cd3731a': kit[('5cd3731a', 0.4)]})])
        check(b6 is not None and val(b6) == dict(slim, **{'5cd3731a': 0.4}) and copy()[0].get('mine') == mine,
              'F: "Wear it now" and the Body editor in one Prepare: the legs stay, his asked slider as asked, his kept ones kept', val(b6))

    def f_unrelated():
        b2 = fresh_b2()
        b7, _ = prepare(b2, [], npcwear=[{'inv': 1, 'kit': '41e002f4'}])
        check(b7 is not None and val(b7) == slim and copy()[0].get('mine') == mine,
              'F: a Prepare that does not touch his bottoms (an NPC tank top): the legs and the kept copy as they were', val(b7))

    def f_broken():                                    # fix 3
        b2 = fresh_b2()
        real_write = N._legs_write
        N._legs_write = lambda *a, **k: (_ for _ in ()).throw(RuntimeError('broken on purpose'))
        try:
            b8, s8 = prepare(b2, [stage('wear')])
        finally:
            N._legs_write = real_write
        check(b8 is not None and not wears_long(b8) and val(b8) == slim and any('could not be put back' in x for x in s8),
              'F: his own legs back fails after "Wear it now": the Prepare is not refused, the slimmer legs stay, said', s8[-3:])

    def f_before():                                    # fix 4
        o1, _ = N.apply(b0, [{'inv': 1, 'kit': JEANS}])
        def swap(b, old, new):
            e, s, g, h, t = M._load(b)
            ia = M._sec(e, N.SEC_LOOKS)
            st = CL.worn_state(s[ia], 'jason')
            s2 = list(s)
            s2[ia] = M._splice(s[ia], [(st['kits'][0][0], st['kits'][0][1], CL._text([(k, v) if k != old else (new, BASE) for k, v in st['kits'][1]]))])
            return M._rebuild(h, [list(x) for x in e], s2, g, t)
        sho = swap(o1, JEANS, 'c04b24aa')                 # board shorts of his own rig, put on outside our NPC clothes
        sho2 = swap(sho, 'c04b24aa', '0e4ce3c3')          # then other bottoms of his own
        check(N._jason_legs(M._load(sho2)[1][M._sec(M._load(sho2)[0], N.SEC_LOOKS)])[1] and N.legs_after(sho, sho2)[1] is None
              and N.legs_after(sho, sho2)[0] == sho2,
              "F: legs_after only after long pants of ours: his bottoms changed from shorts to other ones of his own: the legs "
              "stay (the page's button is for that)")

    def f_caches():                                    # fix 2
        class Count(dict):
            n = 0

            def __setitem__(self, k, v):
                Count.n += 1
                dict.__setitem__(self, k, v)

            def update(self, *a, **k):
                Count.n += 1
                dict.update(self, *a, **k)

        class CountSet(set):
            n = 0

            def add(self, x):
                CountSet.n += 1
                set.add(self, x)

            def update(self, *a):
                CountSet.n += 1
                set.update(self, *a)
        real_long, real_story = N._LONG, N._STORY
        N._LONG, N._STORY = Count(), CountSet()
        try:
            N.long_pants(JEANS)
            N._story_kits()
            check(Count.n == 1 and CountSet.n == 1 and len(N._LONG) == len(real_long) and set(N._STORY) == set(real_story),
                  'F: the long pants and the story kits are put in at once (one step each), the same as before', (Count.n, CountSet.n))
        finally:
            N._LONG, N._STORY = real_long, real_story

    def f_words():                                     # fix 5
        lk = next((x['id'] for x in C.looks() if x.get('inv') == 1), None)
        lb = C.apply(b0, [{'inv': 1, 'look': lk, 'clothes': False}])[0] if lk else None
        said, real_log = [], app.log
        app.log = lambda m: said.append(str(m))
        try:
            app._legs_say({'legs': 'kept', 'legsWhy': 'layout'})
            app._legs_say({'legs': 'kept', 'legsWhy': 'look'})
        finally:
            app.log = real_log
        js = (HERE.parent / 'ui' / 'npcwear.js').read_text('utf-8')
        check(lb is not None and {x['inv']: x for x in N.read(b0)}[1].get('legsOk') is True
              and {x['inv']: x for x in N.read(lb)}[1].get('legsOk') is False and len(said) == 2 and 'look of Character Swap' not in said[0]
              and 'look of Character Swap' in said[1] and js.count('slimOk()') == 3,
              "F: read() says the slimmer legs can't go in with a look on (legsOk), the page shows no line then (slimOk), and a "
              "look not read is not called a look of Character Swap in the log", said)
    try:
        for tag, fn in (('kept', f_kept), ('back', f_back), ('together', f_together), ('wear', f_wear), ('wear+body', f_wear_body),
                        ('unrelated', f_unrelated), ('broken', f_broken), ('before', f_before), ('caches', f_caches), ('words', f_words)):
            case(tag, fn)
    finally:
        app.DATA = keep_data


try:
    legs_prepare()
except Exception as e:  # noqa: BLE001 - one FAIL, the rest of the test goes on
    check(False, 'F: THE LEGS through a Prepare could not be built or broke', repr(e)[:300])
# the page: the line, the button and their words (ui/npcwear.js, ui/npcwear.locales.js, ui/npcwear.css)
js, loc, css = ((HERE.parent / 'ui' / f).read_text('utf-8') for f in ('npcwear.js', 'npcwear.locales.js', 'npcwear.css'))
check("data-action=\"nwLegs\"" in js and "{inv:1, legs:'own'}" in js and "x('nwLegsSlim', {who:WHO[1]})" in js and '.nw-legs{' in css
      and loc.count("nwLegsSlim: '") == 10 and loc.count("nwLegsBack: '") == 10
      and all(x.count('{who}') == 1 for x in re.findall(r"nwLegs(?:Slim|Back): '([^']*)'", loc))
      and "nwLegsSlim: '{who}’s legs get slightly slimmer so skin doesn’t show through.'" in loc,
      "E: the page: one bold line with the Trial label (\"Jason's legs get slightly slimmer so skin doesn't show through.\"), "
      "the button \"Give Jason his own legs back\", both in 10 languages")

# ------------------------------------------------------------------------------------------------- G
# 2.1.15 FREE A PLACE: read()'s 'places' says what holds each place 12..21; {'inv', 'free': kit} frees one where it is safe
def free_checks():
    def case(tag, fn):
        try:
            fn()
        except Exception as e:  # noqa: BLE001 - one FAIL, the other cases run
            check(False, 'G (%s): could not be built or broke' % tag, repr(e)[:300])
    looks_, story = N._look_kits(), N._story_kits()

    def own_reading(b, nth):
        """This test's own reading of a character's places: [(at, kit or None, the kind it must have, or None: ours worn/saved/other)].
        2.1.17 CACHE ROOM (npcwear's PAST ENTRY 22, both characters): the places are 12..21 and then every entry past 22 (until then
        12..21 only; this reading follows the new rule exactly: 0..11 and 22 are never places)."""
        e_, s_, *_ = M._load(b)
        st_ = CL.worn_state(s_[M._sec(e_, N.SEC_LOOKS)], N.WHO[nth])
        out = []
        for i in list(range(12, 22)) + list(range(23, len(st_['cache'][1]))):
            x = st_['cache'][1][i]
            k = None if x == N.BLANK else CL._kitid(x)
            p = N.PIECES.get(k) if k else None
            out.append((i, k, 'empty' if k is None else ('look' if k in looks_ else 'game') if p is None else 'story' if k in story
                        else 'game' if p.get('src') == 'game' else 'look' if k in looks_ else None))
        return out

    def g_real():
        n_saves = n_places = n_free = n_due = 0
        bad_ = []
        for h, b in chosen[:40]:
            rd = {x['inv']: x for x in N.read(b)}
            for nth in (0, 1):
                r = rd.get(nth) or {}
                if r.get('problem'):
                    continue
                pl, mine = r.get('places'), own_reading(b, nth)
                n_saves += 1
                n_due += len(mine)
                # 2.1.17 CACHE ROOM: the 10 places 12..21 and then every entry past 22 of a longer cache (Lucia's on some saves of
                # this PC: 27, 32, 35 or 45 entries), in that order (until then always exactly 12..21)
                if not isinstance(pl, list) or [p.get('at') for p in pl] != [i for i, _, _ in mine]:
                    bad_.append((h, nth, 'not the places 12..21 and past 22'))
                    continue
                n_places += len(pl)
                n_free += sum(1 for p in pl if p['free'])
                for p, (i, k, kind) in zip(pl, mine):
                    if p['kit'] != k or (kind and p['kind'] != kind and not (kind != 'empty' and p['kind'] == 'unused' and kind is None)):
                        bad_.append((h, nth, i, k, p['kind'], kind))
                    if p['free'] and p['kind'] not in ('worn', 'saved', 'worn_saved'):
                        bad_.append((h, nth, i, 'free on', p['kind']))
                if sum(1 for p in pl if p['kind'] in ('empty', 'unused')) != r['free']:
                    bad_.append((h, nth, 'free count', r['free']))
        check(n_saves >= 30 and n_places == n_due >= 10 * n_saves and not bad_,
              'G: %d real saves (both characters): read() names what holds each of the 10 places (2.1.17: and each entry past 22, %d in '
              'all); the empty ones and the ones nothing uses are the free count; the game’s own, story outfits’ and looks’ places are '
              'never freeable (%d are)' % (n_saves, n_places - 10 * n_saves, n_free), bad_[:5])

    def g_full_lucia():
        found = []
        for d, _, fs in os.walk(SESS, onerror=lambda e: None):
            for f in fs:
                if len(found) >= 3 or not f.startswith('SARC'):
                    continue
                try:
                    b = open(os.path.join(d, f), 'rb').read()
                except OSError:
                    continue
                r = ({x['inv']: x for x in N.read(b)} if b[:4] == b'JSAV' else {}).get(0) or {}
                if not r.get('problem') and r.get('free') == 0:
                    e_, s_, *_ = M._load(b)        # 2.1.17 CACHE ROOM: her places are 12..21 and every entry past 22 (a longer cache)
                    found.append((f, dict(r, n=len(CL.worn_state(s_[M._sec(e_, N.SEC_LOOKS)], 'lucia')['cache'][1]))))
        check(found and all(len(r.get('places') or []) == 10 + max(0, r['n'] - 23) and not any(p['free'] for p in r['places'])
                            and all(p['kind'] in ('look', 'game', 'story', 'other') for p in r['places']) for _, r in found),
              'G: Lucia’s saves on this PC with all 10 places taken (a Character Swap look and pieces the game wrote itself; 2.1.17: '
              'her entries past 22 listed too): nothing offered to free there, the page says so plainly',
              [[p['kind'] for p in r.get('places') or []] for _, r in found][:1])

    base = next(b for h, b in chosen if _ready(b) and looks(b).get('now') == 'own' and not looks(b).get('shape'))
    e0, s0, g0, h0, tl0 = M._load(base)
    ia0, ii0 = M._sec(e0, N.SEC_LOOKS), M._sec(e0, N.SEC_INV)
    game = [k for k, p in N.PIECES.items() if p['body'] == 'jason' and p.get('src') == 'game' and k not in looks_
            and b'"0x%s"' % k.encode() not in s0[ia0]]

    def fill_game(b, n_keep=0):
        """b with every empty place 12..21 of Jason's but n_keep given a record the game wrote itself (never freeable)."""
        e, s, g, h, t = M._load(b)
        ia = M._sec(e, N.SEC_LOOKS)
        st = CL.worn_state(s[ia], 'jason')
        spans = list(N.fl.elements(s[ia], st['cache'][0][0]))
        blanks = [i for i in range(12, 22) if st['cache'][1][i] == N.BLANK]
        s2 = list(s)
        s2[ia] = M._splice(s[ia], [(spans[i][0], spans[i][1], W[k]) for i, k in zip(blanks[n_keep:], game)])
        return M._rebuild(h, [list(x) for x in e], s2, g, t)

    def g_worn():
        on, _ = N.apply(base, [{'inv': 1, 'kit': JEANS}])
        full = fill_game(on)
        r = {x['inv']: x for x in N.read(full)}[1]
        pj = [p for p in r.get('places') or [] if p['kit'] == JEANS]
        check(r['free'] == 0 and len(pj) == 1 and pj[0]['kind'] == 'worn' and pj[0]['free']
              and [p['free'] for p in r['places'] if p['kit'] != JEANS] == [False] * 9,
              'G: Jason with all 10 places taken (the jeans worn, nine records the game wrote itself): only the jeans’ place '
              'can be freed', [(p['kind'], p['free']) for p in r.get('places') or []])
        out, log = N.apply(full, [{'inv': 1, 'free': JEANS}, {'inv': 1, 'kit': '41e002f4'}])
        me = [x for x in log if x['inv'] == 1][0]
        ro = {x['inv']: x for x in N.read(out)}[1]
        p_ = [p for p in me['pieces'] if p['kit'] == '41e002f4'][0]
        e1, s1, *_ = M._load(out)
        st1 = CL.worn_state(s1[M._sec(e1, N.SEC_LOOKS)], 'jason')
        check(me.get('freed') == [{'kit': JEANS, 'name': N.PIECES[JEANS]['name'], 'off': True, 'savedIn': []}]
              and p_['record'] == 'reused' and p_.get('over') == JEANS and p_['at'] == pj[0]['at']
              and all(k != JEANS for k, _ in st1['kits'][1]) and not rows_kit_(out, JEANS)
              and N.undo(out, [x['back'] for x in log]) == norm(full) and any(o['kit'] == '41e002f4' for o in ro['on']),
              'G: "Free this place" on the worn jeans with a tank top asked: the jeans come off, the tank top takes their '
              'place (their rows go with it), the log names it; the way back gives the save back byte for byte', me.get('freed'))

    def rows_kit_(b, kit):
        e, s, *_ = M._load(b)
        return [x for x in NO._closet(M._invs(s[M._sec(e, N.SEC_INV)])[1], 1)['rows'] if x['item'] == int(kit, 16)]

    def g_saved():
        e, s, g, h, t = M._load(base)
        ia = M._sec(e, N.SEC_LOOKS)
        st = CL.worn_state(s[ia], 'jason')
        spans = list(N.fl.elements(s[ia], st['cache'][0][0]))
        blanks = [i for i in range(12, 22) if st['cache'][1][i] == N.BLANK]
        sv = sorted(SLOTS11)[0]
        t2 = M._splice(s[ia], [(spans[blanks[0]][0], spans[blanks[0]][1], W['41e002f4'])]
                       + [(spans[i][0], spans[i][1], W[k]) for i, k in zip(blanks[1:], game)])
        ks = rec_span(t2, sv)
        t2 = M._splice(t2, [(ks[0], ks[1], CL._text([('41e002f4', BASE)]))])
        s2 = list(s)
        s2[ia] = t2
        b = M._rebuild(h, [list(x) for x in e], s2, g, t)
        r = {x['inv']: x for x in N.read(b)}[1]
        pt = [p for p in r.get('places') or [] if p['kit'] == '41e002f4']
        num = N.saved_number(sv) if hasattr(N, 'saved_number') else None
        out, log = N.apply(b, [{'inv': 1, 'free': '41e002f4'}])
        ro = {x['inv']: x for x in N.read(out)}[1]
        check(r['free'] == 0 and pt and pt[0]['kind'] == 'saved' and pt[0]['saved'] == [num] and pt[0]['free']
              and log[0].get('freed') == [{'kit': '41e002f4', 'name': N.PIECES['41e002f4']['name'], 'off': False, 'savedIn': [num]}]
              and ro['free'] == 1 and not rec_kits_(out, sv) and N.undo(out, [log[0]['back']]) == norm(b),
              'G: a piece of ours only in a saved outfit: "Free this place" takes it out of that saved outfit (its number '
              'said), the place is free then; the way back exact', (r.get('free'), pt, log and log[0].get('freed')))

    def rec_kits_(b, slot):
        e, s, *_ = M._load(b)
        return N._record_kits(s[M._sec(e, N.SEC_LOOKS)], 'jason', slot)

    def g_never():
        full = fill_game(base)
        r = {x['inv']: x for x in N.read(full)}[1]
        g_kit = next(p['kit'] for p in r['places'] if p['kind'] == 'game' and p['kit'])
        e, s, g, h, t = M._load(full)
        ia = M._sec(e, N.SEC_LOOKS)
        st = CL.worn_state(s[ia], 'jason')
        spans = list(N.fl.elements(s[ia], st['cache'][0][0]))
        s2 = list(s)
        s2[ia] = M._splice(s[ia], [(spans[12][0], spans[12][1], W['8f35d980'])])      # a story outfit's piece in a place
        st_b = M._rebuild(h, [list(x) for x in e], s2, g, t)
        lk = next(k for k in looks_ if k in N.PIECES and N.PIECES[k]['body'] == 'jason')
        s2[ia] = M._splice(s[ia], [(spans[12][0], spans[12][1], W[lk])])                # a Character Swap look's piece
        lk_b = M._rebuild(h, [list(x) for x in e], s2, g, t)
        got = [refused(lambda: N.apply(full, [{'inv': 1, 'free': g_kit}])), refused(lambda: N.apply(st_b, [{'inv': 1, 'free': '8f35d980'}])),
               refused(lambda: N.apply(lk_b, [{'inv': 1, 'free': lk}])), refused(lambda: N.apply(full, [{'inv': 1, 'free': '41e002f4'}]))]
        check(got == ['not_free'] * 4, 'G: never freed, nothing written: the game’s own record, a story outfit’s piece, a Character '
              'Swap look’s piece, a piece in no place (not_free)', got)
        bad_ = [refused(lambda w=w: N.apply(full, w)) for w in ([{'inv': 1, 'free': 'xyz'}], [{'inv': 2, 'free': JEANS}],
                [{'inv': True, 'free': JEANS}], [{'inv': 1, 'free': JEANS}, {'inv': 1, 'free': JEANS}], [{'inv': 1, 'free': JEANS, 'kit': JEANS}])]
        check(bad_ == ['bad_request'] * 5, 'G: other forms refused, nothing written (bad_request)', bad_)

    def g_legs():
        on, lo = N.apply(base, [{'inv': 1, 'kit': JEANS}])
        out, log = N.apply(on, [{'inv': 1, 'free': JEANS}])
        me = [x for x in log if x['inv'] == 1][0]
        check(lo[0].get('legs') == 'slim' and me.get('legs') == 'own' and looks(out).get('shape') == {} and N.undo(out, [me['back']]) == norm(on),
              'G: freeing the place of long pants takes them off and gives Jason his own legs back; the way back exact', me.get('legs'))

    def g_app():
        import app
        on, _ = N.apply(base, [{'inv': 1, 'kit': JEANS}])
        said, real = [], app.log
        app.log = lambda m: said.append(str(m))
        try:
            ao, an, _, _ = app._npcwear_apply(on, [{'inv': 1, 'free': JEANS}])
        finally:
            app.log = real
        check(an >= 1 and any('place freed on Jason: Chrome Hearts jeans (cross patches) taken off' in x for x in said)
              and 'not_free' in app.NPCWEAR_SAY, 'G: the app counts a freed place as a change and says it in the log', said)
    for tag, fn in (('real saves', g_real), ('Lucia full', g_full_lucia), ('worn', g_worn), ('saved', g_saved), ('never', g_never),
                    ('legs', g_legs), ('app', g_app)):
        case(tag, fn)


try:
    free_checks()
except Exception as e:  # noqa: BLE001 - one FAIL, the rest of the test goes on
    check(False, 'G: FREE A PLACE could not be built or broke', repr(e)[:300])


# ------------------------------------------------------------------------------------------------- H
def cache_room_both():
    """PART H, 2.1.17 CACHE ROOM (npcwear's PAST ENTRY 22; the owner's decision of 2026-12-20: the same room for Lucia and Jason)."""
    looks_, story = N._look_kits(), N._story_kits()

    def case(tag, fn):
        try:
            fn()
        except Exception as e:  # noqa: BLE001 - one FAIL, the other cases run
            check(False, 'H (%s): could not be built or broke' % tag, repr(e)[:300])

    def put(b, wants):
        """npcwear.apply with no item cap: this part checks the room for drawing records (the item cap is PART C's; many saves of
        this PC hold more Items than ITEMS_MAX, and the app's policy gives no cap when its item rule only warns)."""
        return N.apply(b, wants, items_max=None)

    def pa(b):
        e_, s_, *_ = M._load(b)
        return s_[M._sec(e_, N.SEC_LOOKS)]

    def cache_of(b, nth):
        return CL.worn_state(pa(b), N.WHO[nth])['cache'][1]

    def edit_cache(b, nth, fn):
        """b with character nth's cache entries as fn(the entries) gives them (each the same or another text; more at the end)."""
        ents, secs, gaps, head, tail = M._load(b)
        ia = M._sec(ents, N.SEC_LOOKS)
        t = secs[ia]
        st = CL.worn_state(t, N.WHO[nth])
        spans, old = list(N.fl.elements(t, st['cache'][0][0])), list(st['cache'][1])
        new = fn(list(old))
        ed = [(spans[i][0], spans[i][1], new[i]) for i in range(len(old)) if new[i] != old[i]]
        if len(new) > len(old):
            ed.append((spans[-1][1], spans[-1][1], b''.join(b',' + e for e in new[len(old):])))
        s2 = list(secs)
        s2[ia] = M._splice(t, ed)
        return M._rebuild(head, [list(e) for e in ents], s2, gaps, tail)

    def entry_span(t, nth):
        """(start, end) of character nth's entry in PlayerAppearance (charlooks' own way to find it)."""
        s, _ = N.fl.walk(t, N.fl.CODE, N.fl.key(CL.LOOKS), CL.K_OUTFITS)
        hit = [(a, z) for a, z in N.fl.elements(t, s) if t[a] == ord('{') and any(
            k == '$key' and t[vs:ve] == b'"0x%08x"' % CL.P.OUTFIT_KEY[N.WHO[nth]] for k, vs, ve in N.fl.members(t, a))]
        return hit[0]

    def only_mine(tag, b, out, nth):
        e1, s1, ia, ii = parts(b)
        e2, s2, _, _ = parts(out)
        (a1, z1), (a2, z2) = entry_span(s1[ia], nth), entry_span(s2[ia], nth)
        check([e[0] for e in e1] == [e[0] for e in e2] and all(s1[k] == s2[k] for k in range(len(s1)) if k not in (ia, ii))
              and s1[ia][:a1] + s1[ia][z1:] == s2[ia][:a2] + s2[ia][z2:] and M._invs(s1[ii])[1 - nth] == M._invs(s2[ii])[1 - nth],
              "%s: only PlayerAppearance and the inventory change, and in them only %s's entry and inventory" % (tag, N.WHO[nth].capitalize()))

    def rd(b, nth):
        return {x['inv']: x for x in N.read(b, legs=False)}[nth]

    def pieces_for(b, nth):
        """(a, b, c): pieces of character nth's body the save names nowhere (no record, no row of either character). a and c can be
        freed and taken over (not the game's own record, no look's or story outfit's kit; no long pants: THE LEGS is PART E's), b
        goes on in another slot than a; a and b in slots where no piece of ours is worn now (such a piece would leave its place
        to them: ROOM's 'frees', PART C)."""
        t, had = pa(b), {x['item'] for x in rows_of(b, 0) + rows_of(b, 1)}
        busy = {N.PIECES[o['kit']]['slot'] for o in rd(b, nth)['on']}
        free_ = [k for k, p in N.PIECES.items() if p['body'] == N.WHO[nth] and b'"0x%s"' % k.encode() not in t and int(k, 16) not in had
                 and not N.long_pants(k)]
        ours = [k for k in free_ if N.PIECES[k].get('src', 'vice') != 'game' and k not in looks_ and k not in story]
        a = next((k for k in ours if N.PIECES[k]['slot'] not in busy), None)
        b_ = a and next((k for k in free_ if N.PIECES[k]['slot'] not in busy | {N.PIECES[a]['slot']}), None)
        c = next((k for k in ours if k not in (a, b_)), None)
        return (a, b_, c) if a and b_ and c else None

    def zone_full(b, nth):
        """b with every empty place 12..21 of character nth given another piece's record (nothing ROOM may take)."""
        return edit_cache(b, nth, lambda c: [filler if 12 <= i < 22 and e == N.BLANK else e for i, e in enumerate(c)])

    def one(h, fb, nth, ks):
        A, B, C_ = ks
        tag = 'H %s, save %s' % (N.WHO[nth].capitalize(), h)
        c0, r0 = cache_of(fb, nth), rd(fb, nth)
        n0 = len(c0)
        # a full zone (another piece's records in every place 12..21, nothing ROOM may take): the record after the last entry
        out, log = put(fb, [{'inv': nth, 'kit': A}])
        me = [x for x in log if x['inv'] == nth]
        c1, r1 = cache_of(out, nth), rd(out, nth)
        check(r0['free'] == 0 and r0['past'] == N.CACHE_MAX - n0 > 0 and len(log) == len(me) == 1
              and [(p['kit'], p['record'], p['at']) for p in me[0]['pieces']] == [(A, 'new', n0)] and c1 == c0 + [W[A]]
              and me[0]['back'].get('past') == [[n0, W[A].decode('latin-1')]] and me[0]['back']['cache'] == []
              and any(o['kit'] == A and o['record'] == 'same' and o['row'] == 'worn' for o in r1['on']) and r1['past'] == r0['past'] - 1,
              "%s: 12..21 full: %s's record goes in as a new entry %d after the last one, every entry before it as it was (0..11 and 22 "
              "never written); read back: worn, its record ours, its row worn, one place fewer after the last entry" % (tag, A, n0),
              ([(p['kit'], p['record'], p['at']) for p in me[0]['pieces']] if me else log, r0['free'], r0['past']))
        only_mine(tag, fb, out, nth)
        check(put(out, [{'inv': nth, 'kit': A}]) == (out, []), '%s: the same again changes nothing' % tag)
        check(N.undo(out, [x['back'] for x in log]) == norm(fb), '%s: the way back gives the file back byte for byte' % tag)
        # up to the cap: with one place left after the last entry the record is entry 45; then no_cache_room, and read()'s places
        # (FREE A PLACE's list) name 12..21 and every entry past 22, that piece's place freeable, another piece's records never
        near = edit_cache(fb, nth, lambda c: c + [filler] * (N.CACHE_MAX - 1 - len(c)))
        o2, l2 = put(near, [{'inv': nth, 'kit': A}])
        c2, r2 = cache_of(o2, nth), rd(o2, nth)
        check(len(c2) == N.CACHE_MAX and c2 == cache_of(near, nth) + [W[A]] and r2['past'] == 0
              and N.undo(o2, [x['back'] for x in l2]) == norm(near),
              '%s: one place left after the last entry: the record is entry %d, the last there can be (CACHE_MAX); the way back exact'
              % (tag, N.CACHE_MAX))
        only_mine(tag + ', at the cap', near, o2, nth)
        got, pl = refused(lambda: put(o2, [{'inv': nth, 'kit': B}])), r2['places']
        fills = [p for p in pl if p['kit'] == '12345678']
        check(got != 'no_cache_room' and at_cap(o2, B, inv=nth, never={A}, items=None) and r2['free'] == 0 and [p['at'] for p in pl] == list(range(12, 22)) + list(range(23, N.CACHE_MAX))
              and [(p['kit'], p['kind'], p['free']) for p in pl if p['at'] == N.CACHE_MAX - 1] == [(A, 'worn', True)]
              and len(fills) == sum(1 for e in cache_of(near, nth) if e == filler) and all(p['kind'] == 'game' and not p['free'] for p in fills)
              and not any(p['at'] < 12 or p['at'] == 22 for p in pl),
              "%s: at the cap (2.2.0 SPARE; before no_cache_room) another piece's record gives way, never %s's, named; read()'s places: 12..21 and the 22 entries past 22 (never 0..11 or 22), "
              "%s's place freeable, another piece's records never" % (tag, A, A), (got, [(p['at'], p['kind'], p['free']) for p in pl][-3:]))
        # "Free this place" past 22: that piece comes off, the new one takes its place (ROOM: its rows go with it); the way back exact
        o3, l3 = put(o2, [{'inv': nth, 'free': A}, {'inv': nth, 'kit': B}])
        m3 = [x for x in l3 if x['inv'] == nth]
        check(len(m3) == 1 and m3[0].get('freed') == [{'kit': A, 'name': N.PIECES[A]['name'], 'off': True, 'savedIn': []}]
              and [(p['kit'], p['record'], p['at'], p.get('over')) for p in m3[0]['pieces']] == [(B, 'reused', N.CACHE_MAX - 1, A)]
              and cache_of(o3, nth) == c2[:-1] + [W[B]] and not [x for x in rows_of(o3, nth) if x['item'] == int(A, 16)]
              and any(o['kit'] == B and o['record'] == 'same' and o['row'] == 'worn' for o in rd(o3, nth)['on'])
              and N.undo(o3, [x['back'] for x in l3]) == norm(o2),
              '%s: "Free this place" on %s past entry 22: it comes off, %s takes its place (ROOM, its rows go too); the way back exact'
              % (tag, A, B), [(p['kit'], p['record'], p['at'], p.get('over')) for p in m3[0]['pieces']] if m3 else l3)
        only_mine(tag + ', freed', o2, o3, nth)
        check(refused(lambda: put(o2, [{'inv': nth, 'free': '12345678'}])) == 'not_free',
              '%s: an entry past 22 that is not ours can never be freed (not_free), nothing written' % tag)
        # ROOM past 22: at the cap, a record of ours there that nothing uses is taken over by itself, with no "Free this place"
        fr = edit_cache(fb, nth, lambda c: c + [W[C_]] + [filler] * (N.CACHE_MAX - 1 - len(c)))
        r4 = rd(fr, nth)
        o4, l4 = put(fr, [{'inv': nth, 'kit': B}])
        m4 = [x for x in l4 if x['inv'] == nth]
        check(r4['free'] == 1 and r4['past'] == 0 and [(p['kit'], p['kind']) for p in r4['places'] if p['at'] == n0] == [(C_, 'unused')]
              and len(m4) == 1 and [(p['kit'], p['record'], p['at'], p.get('over')) for p in m4[0]['pieces']] == [(B, 'reused', n0, C_)]
              and cache_of(o4, nth) == cache_of(fr, nth)[:n0] + [W[B]] + cache_of(fr, nth)[n0 + 1:]
              and N.undo(o4, [x['back'] for x in l4]) == norm(fr),
              "%s: at the cap, a record of ours past 22 that nothing uses (%s, entry %d): read() counts it free ('unused'), the new piece "
              "takes it over (ROOM); the way back exact" % (tag, C_, n0), (r4['free'], l4))

    done = {0: 0, 1: 0}
    for h, b in chosen:
        for nth in (0, 1):
            r = rd(b, nth)
            if done[nth] >= 3 or r.get('problem') or r.get('why') or not (r.get('worn') or r.get('saved')):
                continue
            ks, fb = pieces_for(b, nth), zone_full(b, nth)
            if not ks or rd(fb, nth)['free'] or len(cache_of(fb, nth)) > N.CACHE_MAX - 2:
                continue                               # (a place ROOM may take there, or no room for two more entries: another save)
            done[nth] += 1
            case('%s %s' % (N.WHO[nth], h), lambda h=h, fb=fb, nth=nth, ks=ks: one(h, fb, nth, ks))
        if done[0] >= 3 and done[1] >= 3:
            break
    check(done[0] >= 3 and done[1] >= 3, 'H: CACHE ROOM checked on 3 real saves for Lucia and 3 for Jason', done)


try:
    cache_room_both()
except Exception as e:  # noqa: BLE001 - one FAIL, the rest of the test goes on
    check(False, 'H: CACHE ROOM could not be built or broke', repr(e)[:300])

print('%.0f s' % (time.time() - T0))
print('%d passed, %d failed' % (ok, bad))
sys.exit(1 if bad else 0)
