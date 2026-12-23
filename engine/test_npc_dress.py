# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these lines and every other credit in this file.
"""2.1.8 Wear now over a look (Trial, engine/npc_dress.py with Save Garage 1.64.0's npcdress in engine/sgx164, by NotHGM). Real
saves of this PC are only read (testdata and the editor's own downloads under ~/GTA6SaveEditor/consoles; config.json and a
.secrets folder are never opened); every edit is made in memory, nothing is written back or sent, no PS5 is contacted.

PART A, no save needed: sgx164/npcdress.py is Save Garage's file but for its 12 import lines (where his checkout is on this PC);
  its tables were read after this editor's looks went into them; every refusal code has words (app.NPCDRESS_SAY); the
  Prepare's 'npcDress' reaches the writer (/api/patch), the library editor refuses it, a refusal is npcdress_refused with its
  code and words; the order in app._patch_one (after the looks of money.patch, before Take out; the guard around Clothes of
  characters).
PART B, real saves that have another character's look on already: the state the page gets (app._dress_state), each one that
  can be dressed dressed (owned clothes, a ready outfit, a new garment), each one that can't refused (no_look) with the way out.
PART C, at least 30 different looks of the Characters page on both characters (Save Garage's looks, the confirmed ones, Bella,
  the people of VIce Studio's and Mic's lists, monsters, the people of the streets, and three looks built from ids), each put
  on with the editor's own writer (characters.apply) in memory on one of about 20 real saves, then dressed.
  Every dress (B and C): only PlayerAppearance and the inventory change; the look records, the look's pieces in the outfit worn
  (in order), the render cache and both pointers byte for byte; every kit that is no clothes stays in its order; the clothes
  asked for are on with their state and the old ones off (the look's own pieces a look keeps on aside); the other character
  as it was; the worn marks follow; a garment not owned gets one new row; the look still reads as the same look and can be
  dressed again; the same again changes nothing; undo gives the save back byte for byte; Save Doctor finds nothing new.
  Sent with the look's own pieces (as the outfit worn holds them): kept, not doubled. One of the look's own clothes can stay on.
PART C2, a look picked in the same Prepare (money.patch's Characters row, then app._npcdress_apply, as app._patch_one runs them):
  the look is on and kept, and the outfit worn is the same as when the look is written first and dressed after.
PART D, refusals, nothing written: the own look, Kodak's chain on Lucia (npc_only), the other body's piece (not_compatible), a
  state the game never writes (bad_state), a piece that hid outfits (hides_outfit), two at one place (slot_clash), a story
  piece / hideout watch / body armour not owned, a piece no console showed, the item cap, a ready outfit not offered, a request
  not in the page's form; undo on a save that changed since (stale).
PART E, the guard (Save Garage's hold / rekeep): nothing held for an own look; a look whose pieces, drawing entries and a pointer
  were taken out gets them back, and the same again writes nothing; app._look_hold / _look_keep do the same.
PART F (the owner: "if you have Vicki, then we can dress Vicki"): Vicki put on Lucia with the editor's own writer on real saves,
  then dressed with at least 10 different new pieces (tops, jackets, pants, shoes, hats; one at a time, as the Clothes page's
  "Wear it now" sends them: 'add'), whole outfits of five pieces, and a ready outfit. Every check of B and C, and: each piece
  is on in place of the clothes at its place, the others stay; read again (npc_dress.state and the Clothes page's own list,
  neon_outfits.wardrobe_list, which tags it "worn"); a new garment is shown in the game as the Prepare writes it (npc_dress.shown:
  only its unlock state), and Save Doctor finds nothing new there. A ready outfit where the save lets one go on (many hold a
  piece only other characters wear, or a story piece not owned: refused for that reason).
PART G, the same for 20 other looks (Mandy, Bella, monsters, story people, Jason's looks): a piece of each kind, one at a time,
  and a whole outfit.
PART H, saved outfits with a look in the save (2.1.8, money.patch with npc_dress.guard): ready outfits added to the wardrobe
  (nothing worn now) for a character with a look go in and the look stays byte for byte; with "wear" they are still refused
  (playas_look_on: "Wear now" goes over the look instead); the same for the older "Play as Mandy" look; a look npcdress can't
  hold is refused; a look picked in the same edit and saved outfits are still refused (playas_with_outfits); the guard
  itself refuses a part that wrote over a look record and puts back look pieces a part took out of the outfit worn.

Run: python -I -B -X utf8 engine/test_npc_dress.py          (some minutes; --jobs N for N processes, default 8)"""
import glob
import hashlib
import os
import re
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

T0 = time.time()
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import characters as C  # noqa: E402
import money as M  # noqa: E402
import neon_outfits as NO  # noqa: E402
import npc_dress as D  # noqa: E402
import save_doctor  # noqa: E402
from sgx import equip, featurelib as fl, garmentdrops, items as SGI  # noqa: E402
from sgx164 import charlooks as CL  # noqa: E402

N = D.N
BASE = '44e21c90'
ok = bad = 0


def check(c, what, detail=''):
    global ok, bad
    if c:
        ok += 1
        print('PASS', what)
    else:
        bad += 1
        print('FAIL', what, str(detail)[:600])


def code_of(fn):
    try:
        fn()
    except D.DressError as e:
        return e.code
    except M.SaveError as e:                             # money.patch's refusals (PART H)
        return str(e)
    return None


# ------------------------------------------------------------------------------------------------- helpers (also in the workers)
def norm(b):
    """The save as this editor writes any save it changes (money._rebuild: the game's zero padding)."""
    ents, secs, gaps, head, tail = M._load(b)
    return M._rebuild(head, [list(e) for e in ents], secs, gaps, tail)


def look_bytes(b, who):
    """The look as the save holds it, byte for byte (Save Garage's own test, test_npcdress_160.look_bytes): every record with a
    head, the look's pieces in the outfit worn (in order), the render cache and both outfit pointers."""
    ents, secs, *_ = M._load(b)
    t = secs[M._sec(ents, M.SEC_LOOKS)]
    st = CL.worn_state(t, who)
    return {'records': {'%08x' % s: bytes(t[x:y]) for s, (x, y), _ in CL.records(t, who)},
            'pieces': N.pieces(who, st['kits'][1]) if st['kits'] else None,
            'cache': bytes(t[slice(*st['cache'][0])]) if st['cache'] else None,
            'ptr': {k: bytes(t[slice(*v[0])]) for k, v in st['ptr'].items()}}


def worn(b, who):
    ents, secs, *_ = M._load(b)
    return CL.worn_state(secs[M._sec(ents, M.SEC_LOOKS)], who)['kits'][1]


def closet(b, inv):
    ents, secs, *_ = M._load(b)
    return NO._closet(M._invs(secs[M._sec(ents, M.SEC_INV)])[inv], inv)


def plain(inv, h):
    """A garment of the catalogue nothing of this editor's rules or Save Garage's holds back."""
    who = D.WHO[inv]
    e = SGI.ITEMS.get(h)
    return bool(e and e.get('k') == 'clothing' and CL.slot_wearable(who, '%08x' % h) and h not in equip.HIDES.get(who, {})
                and h not in M.STORY_GARMENTS and h not in M.LUXURY_WATCHES and h not in NO.not_shown() and not NO.owner_only(h, inv)
                and h not in garmentdrops.DROPPED and int(e['s'], 16) not in SGI.VEST_SLOTS and int(e['s'], 16) != 0)


def picks(b, inv, n=3, new=0, avoid=()):
    """[[kit, base]]: n garments the character owns (one per wardrobe place, not worn now), and `new` it does not own (more when
    it owns fewer than n). avoid: wardrobe places (8 hex) to leave free."""
    cl = closet(b, inv)
    now = {k for k, _ in worn(b, D.WHO[inv])}
    slots, out = {int(x, 16) for x in avoid}, []
    slots = {'%08x' % x for x in slots}
    for x in sorted(cl['rows'], key=lambda r: r['item']):
        h = x['item']
        if x['where'] != 'wardrobe' or '%08x' % h in now or not plain(inv, h):
            continue
        sl = SGI.ITEMS[h]['s']
        if sl in slots:
            continue
        slots.add(sl)
        out.append(['%08x' % h, BASE])
        if len(out) >= n:
            break
    new += max(0, n - len(out)) if len(out) < 2 else 0
    if new:
        have = {x['item'] for x in cl['rows']}
        for g in sorted(NO.garment_catalog(inv), key=lambda g: g['item']):
            h = g['item']
            if h in have or not plain(inv, h) or SGI.ITEMS[h]['s'] in slots:
                continue
            slots.add(SGI.ITEMS[h]['s'])
            out.append(['%08x' % h, BASE])
            new -= 1
            if not new:
                break
    return out


def doctor(b):
    r = save_doctor.scan(b)
    return r.get('ok'), sorted((p.get('kind'), str(p.get('id'))) for p in r.get('problems') or [])


def dress_checks(tag, b, inv, wants, look=None, deep=True):
    """apply + everything PART C promises; [(ok, what, detail)]."""
    who, res = D.WHO[inv], []
    say = lambda c, what, detail='': res.append((bool(c), '%s: %s' % (tag, what), detail))   # noqa: E731
    try:
        out, log = D.apply(b, wants)
    except D.DressError as e:
        say(False, 'dressed', (e.code, e.detail, e.who))
        return res, None
    say(len(log) == 1 and log[0]['inv'] == inv and log[0]['trial'] is True, 'one log line for the character', log)
    e1, s1, *_ = M._load(b)
    e2, s2, *_ = M._load(out)
    ia, ii = M._sec(e1, M.SEC_LOOKS), M._sec(e1, M.SEC_INV)
    say([x[0] for x in e1] == [x[0] for x in e2] and all(s1[k] == s2[k] for k in range(len(s1)) if k not in (ia, ii)),
        'only PlayerAppearance and the inventory change')
    say(look_bytes(b, who) == look_bytes(out, who), 'the look records, its pieces, the cache and the pointers byte for byte')
    other = D.WHO[1 - inv]
    say(look_bytes(b, other) == look_bytes(out, other) and worn(b, other) == worn(out, other), 'the other character as it was')
    old, new = worn(b, who), worn(out, who)
    say([x for x in old if not N.is_clothes(who, x[0])] == [x for x in new if not N.is_clothes(who, x[0])],
        'every kit that is no clothes stays, in its order')
    asked = [tuple(k) for k in wants[0]['kits']] if 'kits' in wants[0] else None
    if asked is not None:
        put = [x for x in asked if not (x[0] in {k for k, _ in old} and not N.is_clothes(who, x[0]))]
        stay = {k for k, _ in old if k in N.L.PIECE_KITS or k in getattr(N.L, 'RECIPE_PIECES', {})}
        clothes_new = [x for x in new if N.is_clothes(who, x[0])]
        say(all(x in new for x in put) and all(x in put or x[0] in stay for x in clothes_new) and len({k for k, _ in new}) == len(new),
            'exactly the clothes asked for are on, with their state (a look piece of its outfit aside)', (put, clothes_new))
    added_ask = [tuple(k) for k in wants[0]['add']] if 'add' in wants[0] else None
    if added_ask is not None:                            # single pieces: each in place of the clothes at its wardrobe place
        rows = {x['item']: x['slot'] for x in closet(b, inv)['rows']}
        place = lambda k: rows.get(int(k, 16)) or (int(SGI.ITEMS[int(k, 16)]['s'], 16) if SGI.ITEMS.get(int(k, 16)) else None)   # noqa: E731
        at, ids = {place(k) for k, _ in added_ask} - {None}, {k for k, _ in added_ask}
        clothes_old = [x for x in old if N.is_clothes(who, x[0])]
        clothes_new = [x for x in new if N.is_clothes(who, x[0])]
        kept = [x for x in clothes_old if x[0] not in ids and place(x[0]) not in at]
        say(all(x in clothes_new for x in added_ask) and set(clothes_new) == set(kept) | set(added_ask) and len({k for k, _ in new}) == len(new),
            'each piece is on, in place of the clothes at its place; the other clothes stay', (added_ask, clothes_old, clothes_new))
    put_now = added_ask if added_ask is not None else asked if asked is not None else None
    if put_now:
        st_out = D.state(out)[inv]
        say(all(list(x) in st_out['clothes'] for x in put_now if N.is_clothes(who, x[0])), 'read again: the clothes are on', st_out['clothes'])
        if deep:
            tagged = {x.get('item') for x in NO.wardrobe_list(out, inv) if x.get('worn')}
            mine_ = {'%08x' % g['item'] for g in NO.garment_catalog(inv)}
            say(all(k in tagged for k, _ in put_now if k in mine_ and N.is_clothes(who, k)), 'read again: the Clothes page tags them "worn"')
    c1, c2 = closet(b, inv), closet(out, inv)
    by = {x['guid']: x for x in c2['rows']}
    added = [x for x in c2['rows'] if x['guid'] not in {y['guid'] for y in c1['rows']}]
    on_items = {int(k, 16) for k, _ in new if N.is_clothes(who, k)}
    off_items = {int(k, 16) for k, _ in old if N.is_clothes(who, k)} - on_items
    at_own = lambda x: SGI.ITEMS.get(x['item']) and int(SGI.ITEMS[x['item']]['s'], 16) == x['slot'] and CL.slot_wearable(who, '%08x' % x['item'])   # noqa: E731
    marks = all(by[x['guid']]['worn'] for x in c1['rows'] + added if x['item'] in on_items and at_own(x) and x['guid'] in by) \
        and all(not by[x['guid']]['worn'] for x in c1['rows'] if x['item'] in off_items and at_own(x) and x['guid'] in by) \
        and all(by[x['guid']]['worn'] == x['worn'] for x in c1['rows'] if x['guid'] in by and x['item'] not in on_items | off_items
                and not any(at_own(y) and y['slot'] == x['slot'] for y in c1['rows'] + added if y['item'] in on_items))
    say(marks and all(x['item'] in on_items and x['where'] == 'wardrobe' for x in added) and len(added) == len(log[0]['added'])
        and closet(b, 1 - inv)['rows'] == closet(out, 1 - inv)['rows'],
        'the worn marks follow, a garment not owned got one row, the other wardrobe as it was', (len(added), log[0]['added']))
    ents_b, secs_b, *_ = M._load(b)
    ents_o, secs_o, *_ = M._load(out)
    if look and look != 'npc':
        n_b, n_o = C._state(secs_b[ia], inv)['now'], C._state(secs_o[ia], inv)['now']
        say(n_b == n_o == look, 'the look still reads as %s' % look, (n_b, n_o))
    say(D.state(out)[inv]['on'], 'it can be dressed again')
    again = D.apply(out, wants)
    say(again[0] == out and again[1] == [], 'the same again changes nothing')
    say(D.undo(out, [x['back'] for x in log]) == norm(b), 'undo gives the save back byte for byte')
    shown_out, slog = D.shown(b, out)                    # as the Prepare writes it: new garments shown in the game
    e3, s3, *_ = M._load(shown_out)
    say(len(slog) == len({x['id'] for x in slog}) and {int(x['id'], 16) for x in slog} <= {x['item'] for x in added}
        and all(s3[k] == s2[k] for k in (ia, ii)) and (bool(slog) or shown_out == out),
        'the Prepare shows only the new garments in the game (their unlock state), nothing else', slog)
    if deep:
        db, do = doctor(b), doctor(shown_out)
        say(do[0] and set(do[1]) <= set(db[1]), 'Save Doctor finds nothing new', (db, do))
    return res, out


def saves(limit=400):
    """[(name, bytes)] of distinct real saves, testdata first, then the newest downloads. 2.1.13: a worktree has no testdata (it is
    not in git): then the main tree's, as test_characters.learn() does, so the same saves come first in every tree (the 2.1.13
    round began with the newest downloads instead, whose saved outfits for Lucia were full, 29 of 29, and part H had less to try)."""
    H = os.path.expanduser('~')
    files = sorted(glob.glob(str(HERE / 'testdata' / '*' / 'save*.dat')))
    if not files:
        files = sorted(glob.glob(str(Path(H) / 'Desktop' / 'gta6-save-editor-main' / 'engine' / 'testdata' / '*' / 'save*.dat')))
    files += sorted(glob.glob(H + '/GTA6SaveEditor/consoles/*/sessions/*/dec/**/SARC*', recursive=True)
                    + glob.glob(H + '/GTA6SaveEditor/consoles/*/sessions/*/dec/**/sce_sdmemory*', recursive=True),
                    key=os.path.getmtime, reverse=True)
    seen, out = set(), []
    for f in files:
        try:
            b = open(f, 'rb').read()
        except OSError:
            continue
        h = hashlib.sha256(b).hexdigest()
        if b[:4] != b'JSAV' or h in seen:
            continue
        seen.add(h)
        out.append(('%s %s' % (h[:10], Path(f).name), b))
        if len(out) >= limit:
            break
    return out


KINDS = {'top': {'025dd593'}, 'jacket': {'f3c4b861'}, 'pants': {'7b3af719', '69705384'}, 'shoes': {'85fc2386', '74b680fb'},
         'hat': {'a037e99f', '31ef8d0c', '54c8d2be'}}          # wardrobe places (money.WARD_SLOT_CAT): Tops, Outer layer, ...


def of_kind(b, inv, kind, n, start=0, skip=()):
    """n garments of one kind the character does not own (nothing holds them back), from `start` in the catalogue's order."""
    have = {x['item'] for x in closet(b, inv)['rows']}
    now = {int(k, 16) for k, _ in worn(b, D.WHO[inv])}
    cand = ['%08x' % g['item'] for g in sorted(NO.garment_catalog(inv), key=lambda g: g['item'])
            if g['item'] not in have and g['item'] not in now and plain(inv, g['item']) and SGI.ITEMS[g['item']]['s'] in KINDS[kind]]
    cand = [k for k in cand if k not in skip]
    if not cand:
        return []
    start %= len(cand)
    return (cand[start:] + cand[:start])[:n]


def dress_by_kind(job):
    """A worker: a look put on one real save, then a piece of each kind worn over it one at a time (or `per` of each), and
    `outfits` whole outfits of one piece per kind. -> ([(ok, what, detail)], {kind: [pieces dressed]})"""
    k, (inv, look, clothes, tag), (name, b), per, outfits, ready = job
    res, done = [], {x: [] for x in KINDS}
    try:
        a = put_look(b, inv, look, clothes)
    except Exception as e:                               # noqa: BLE001 - said as a failure
        return [(False, '%s on %s: put on' % (tag, name), repr(e))], done
    if not D.state(a)[inv]['on']:
        return [(False, '%s on %s: Save Garage\'s npcdress sees the look' % (tag, name), D.state(a)[inv])], done
    first = True
    for kind in KINDS:
        for p in of_kind(a, inv, kind, per, start=k * 7):
            r, out = dress_checks('%s on %s, %s %s' % (tag, name, kind, p), a, inv, [{'inv': inv, 'add': [[p, BASE]]}], look, deep=first)
            res += r
            first = False
            if out is not None and all(x[0] for x in r):
                done[kind].append(p)
    for j in range(outfits):
        kits = [[x[0], BASE] for x in (of_kind(a, inv, kind, 1, start=k * 7 + 3 + j * 5) for kind in KINDS) if x]
        r, _ = dress_checks('%s on %s, outfit %d (%s)' % (tag, name, j + 1, ', '.join(x[0] for x in kits)), a, inv, [{'inv': inv, 'kits': kits}], look, deep=j == 0)
        res += r
        res.append((len(kits) == len(KINDS), '%s on %s, outfit %d: one piece of each kind' % (tag, name, j + 1), kits))
    if ready:                                            # a ready outfit, where this save lets one go on: many hold a piece
        offer = [x['i'] for x in NO.preset_offer(inv, False)]   # only other characters wear (npc_only) or a story piece not owned
        hit, why = None, set()
        for i in offer[k % 7::7] + offer:
            e = D.check(a, [{'inv': inv, 'preset': i}])
            if e is None:
                hit = i
                break
            why.add(e.code)
        broken = {'looks_layout', 'equip_layout', 'verify_failed', 'no_look', 'bad_request'}   # never: a rule refuses, nothing broke
        res.append((hit is not None or (why and not why & broken),
                    '%s on %s: a ready outfit goes on over the look, or each one is refused by a rule (a piece only other characters wear, '
                    'a story piece not owned, a way of wearing the game never writes...), never for a broken save' % (tag, name), sorted(why)))
        if hit is not None:
            r, _ = dress_checks('%s on %s, ready outfit %d' % (tag, name, hit), a, inv, [{'inv': inv, 'preset': hit}], look, deep=False)
            res += r
            done['ready'] = [hit] if all(x[0] for x in r) else []
    return res, done


def put_look(b, inv, look, clothes):
    if look == 'npc':
        return C.apply(b, [{'inv': inv, 'look': 'npc', 'npc': clothes, 'clothes': bool(clothes.get('outfit'))}])[0]
    return C.apply(b, [{'inv': inv, 'look': look, 'clothes': clothes}])[0]


def one_look(job):
    """A worker: one look put on one real save, then dressed three ways. -> [(ok, what, detail)]."""
    k, (inv, look, clothes, tag), (name, b) = job
    res = []
    try:
        a = put_look(b, inv, look, clothes)
    except Exception as e:                               # noqa: BLE001 - said as a failure
        return [(False, '%s on %s: put on' % (tag, name), repr(e))]
    st = D.state(a)[inv]
    res.append((st['on'], '%s on %s: Save Garage\'s npcdress sees the look (%d pieces)' % (tag, name, st['pieces']), st))
    if not st['on']:
        return res
    who = D.WHO[inv]
    p = picks(a, inv, 3, 1 if k % 3 == 0 else 0)
    r, out = dress_checks('%s on %s' % (tag, name), a, inv, [{'inv': inv, 'kits': p}], look)
    res += r
    if k % 4 == 1:                                        # with the look's own pieces sent too (the outfit worn holds them)
        mine = [list(x) for x in N.pieces(who, worn(a, who))]
        try:
            x, _ = D.apply(a, [{'inv': inv, 'kits': mine + p[:2]}])
            res.append((look_bytes(x, who) == look_bytes(a, who) and [y for y in worn(x, who) if N.is_clothes(who, y[0])] == [tuple(y) for y in p[:2]],
                        '%s on %s: sent with its own pieces: kept, not doubled' % (tag, name), ''))
        except D.DressError as e:
            res.append((False, '%s on %s: sent with its own pieces' % (tag, name), (e.code, e.detail)))
    if k % 4 == 2:                                        # one of the look's own clothes stays on beside a new one
        mine = [list(x) for x in worn(a, who) if N.is_clothes(who, x[0])]
        if mine:
            e0 = SGI.ITEMS.get(int(mine[0][0], 16))
            q = picks(a, inv, 1, 0, avoid=[e0['s']] if e0 else [])[:1]
            try:
                x, _ = D.apply(a, [{'inv': inv, 'kits': [mine[0]] + q}])
                res.append(([list(y) for y in worn(x, who) if N.is_clothes(who, y[0])] == [mine[0]] + q,
                            '%s on %s: one of the look\'s clothes stays on beside a new one' % (tag, name), ''))
            except D.DressError as e:
                res.append((False, '%s on %s: one of the look\'s clothes stays on' % (tag, name), (e.code, e.detail)))
    return res


if __name__ == '__main__':
    import app
    jobs_n = int(sys.argv[sys.argv.index('--jobs') + 1]) if '--jobs' in sys.argv else 8
    # ------------------------------------------------------------------------------------------------- A
    sg = Path(os.environ.get('TEMP', '')) / 'claude' / 's' / '200687142190' / 'scratchpad' / 'sg164' / 'save-garage' / 'engine' / 'npcdress.py'
    mine = (HERE / 'sgx164' / 'npcdress.py').read_text('utf-8').splitlines()
    imports = {i for i, ln in enumerate(mine[3:]) if re.match(r'\s*from (sgx|\.) import ', ln)}
    check(len(imports) == 12 and mine[0].startswith('# Save Garage module (Copyright (C) 2026 NotHGM') and 'sgx164' in mine[1],
          'A: sgx164/npcdress.py has the header and 12 changed import lines')
    if sg.is_file():
        his = sg.read_text('utf-8').splitlines()
        check(len(his) == len(mine) - 3 and all(a == b for i, (a, b) in enumerate(zip(his, mine[3:])) if i not in imports)
              and all(re.sub(r'from (sgx|\.) import ', 'import ', mine[3 + i]) == his[i] for i in imports),
              "A: the rest of the file is Save Garage 1.64.0's byte for byte")
    else:
        print('A: the Save Garage checkout is not on this PC, the file was not compared')
    check('sgx164' in (HERE / 'sgx164' / 'SOURCE.txt').read_text('utf-8') or '81bd97797038f153862b645191b6e7fe57ac8841' in (HERE / 'sgx164' / 'SOURCE.txt').read_text('utf-8'),
          'A: SOURCE.txt names the commit')
    check(N.L is CL and N.LOOK_PIECES == frozenset((CL.WORN_KITS - N.LOOK_CLOTHES) | CL.CW_LOOK)
          and ('lucia', 'bella') in CL.PRESETS and {k for k, _ in CL.PRESETS[('lucia', 'bella')]['face']} & N.LOOK_PIECES,
          "A: npcdress reads sgx164's charlooks, with this editor's looks in its tables (Bella's face is a look piece)")
    # 2.1.8 (merge): the charlooks is Save Garage 1.64.0's now, whose RECIPE_PIECES has Niko's raid pieces for Jason's hitman look;
    # a worn record gets them only from a pick with 'addPieces', and no look of ours asks for it (characters.py never says it)
    check(set(CL.RECIPE_PIECES) == {('jason', 'hitman')} and 'addPieces' not in (HERE / 'characters.py').read_text('utf-8') and N.MAX_KITS == 60,
          'A: no recipe pieces from a look of ours (1.64.0 has only Niko\'s, for a pick that asks for them), at most 60 kits', sorted(CL.RECIPE_PIECES))
    codes = {'bad_request', 'not_offered', 'no_look', 'npc_only', 'not_compatible', 'hides_outfit', 'garment_dropped', 'not_shown',
             'bad_state', 'slot_clash', 'story_garment', 'hideout_watch', 'stall_locked', 'items_limit', 'looks_layout', 'equip_layout',
             'verify_failed', 'stale'}
    check(codes <= set(app.NPCDRESS_SAY) and all(c in D.__doc__ for c in codes if c != 'stale'), 'A: every refusal has words and is in the module text',
          sorted(codes - set(app.NPCDRESS_SAY)))
    check(app._npcdress_apply(b'x', None) == (b'x', 0) and app._npcdress_apply(b'x', []) == (b'x', 0), 'A: nothing asked: the save as it was')
    try:
        app._npcdress_apply(b'x', [{'inv': 0, 'kits': 'x'}])
        e = None
    except app.Fail as x:
        e = x
    check(e is not None and e.code == 'npcdress_refused' and e.why == 'bad_request' and 'not understood' in e.detail,
          'A: a refusal is npcdress_refused, its code first, with words', e and (e.code, e.detail))
    try:
        app.job_patch(app.LIBEDIT_FILE, [], npcdress=[{'inv': 0, 'preset': 1}])
        e = None
    except app.Fail as x:
        e = x
    check(e is not None and e.code == 'bad_request', 'A: the library editor refuses it, never drops it')
    src = (HERE / 'app.py').read_text('utf-8')
    body = src[src.index('def _patch_one('):src.index('# 2026-12-08 Pocket items')]
    check(src.count("body.get('npcDress')") == 2 and "more['npcdress'] = body['npcDress']" in src and "'/api/npc_dress_check'" in src
          and body.index('_list_and_editor(first, todo, oe, mp, two)') < body.index('_npcdress_apply(data, npcdress, pol)') < body.index('_takeout_apply(')
          and body.index('held = _look_hold(data)') < body.index('_npcwear_apply(data, npcwear, pol)') < body.index('data = _look_keep(data, held)')
          and "'kind': 'npcdress'" in body and "'dress': _dress_state(slot, b, nth, pol)" in src,
          'A: /api/patch hands npcDress on, after the looks and before Take out; the guard around Clothes of characters; the outfits list says the state')

    # ------------------------------------------------------------------------------------------------- B
    all_saves = saves()
    print('B: %d distinct saves read' % len(all_saves))
    with_look, own_both = [], []
    for name, b in all_saves:
        try:
            t = C._section(b)
            nows = [C._state(t, inv)['now'] for inv in (0, 1)]
        except Exception:                                # noqa: BLE001 - a save laid out another way: not used
            continue
        if any(n not in ('own', None) for n in nows):
            with_look.append((name, b, nows))
        elif nows == ['own', 'own']:
            own_both.append((name, b))
    print('B: %d saves with a look on, %d with both own looks' % (len(with_look), len(own_both)))
    dressed_b = 0
    for name, b, nows in with_look:
        st = D.state(b)
        for inv in (0, 1):
            look = nows[inv]
            if look in ('own', None):
                check(code_of(lambda: D.apply(b, [{'inv': inv, 'kits': picks(b, inv, 2) or [['00000000', BASE]]}])) in ('no_look', 'bad_request'),
                      'B %s: %s has the own look: no_look' % (name, D.WHO[inv]))
                continue
            row = {'kind': 'characters', 'inv': inv, 'now': look, 'again': False, 'fell': None}
            ds = app._dress_state({'items': [row]}, b, inv, app.policy_now())
            if st[inv]['on']:                            # 'mixed' (a look built from ids, parts of looks): on, the page names it "another character"
                check(ds == {'look': look, 'name': D.look_name(inv, look), 'on': True, 'why': None} and (ds['name'] or look == 'mixed'),
                      'B %s: %s with %s: the page gets on, with the name %s' % (name, D.WHO[inv], look, ds and ds['name']), ds)
                p = picks(b, inv, 3, 1)
                r, _ = dress_checks('B %s %s (%s)' % (name, D.WHO[inv], look), b, inv, [{'inv': inv, 'kits': p}], look)
                for x in r:
                    check(*x)
                dressed_b += 1
                answers = {p_['i']: D.check(b, [{'inv': inv, 'preset': p_['i']}]) for p_ in NO.preset_offer(inv)}
                fine = [i for i, e in answers.items() if e is None]
                worn_now = [i for i, e in answers.items() if e is not None and e.code == 'already']
                check(len(fine) + len(worn_now) >= 3 and fine, 'B %s %s: ready outfits that go on over the look: %d (and %d on already)' % (name, D.WHO[inv], len(fine), len(worn_now)))
                for i in worn_now:
                    check(D.apply(b, [{'inv': inv, 'preset': i}]) == (b, []), 'B %s %s: ready outfit %d is on already: check says so, apply changes nothing' % (name, D.WHO[inv], i))
                if fine:
                    out, log = D.apply(b, [{'inv': inv, 'preset': fine[0]}])
                    pk = next(p_ for p_ in NO.preset_offer(inv) if p_['i'] == fine[0])
                    want = {('%08x' % g, '%08x' % s) for g, s in pk['kits']}
                    check(log[0]['preset'] == fine[0] and want - {tuple(x) for x in worn(out, D.WHO[inv])} == set()
                          and look_bytes(out, D.WHO[inv]) == look_bytes(b, D.WHO[inv]) and D.undo(out, [x['back'] for x in log]) == norm(b),
                          'B %s %s: ready outfit %d is worn, the look kept, undo gives the save back' % (name, D.WHO[inv], fine[0]))
            else:
                check(not st[inv]['on'] and code_of(lambda: D.apply(b, [{'inv': inv, 'kits': picks(b, inv, 2) or [['00000000', BASE]]}])) in ('no_look', 'bad_request'),
                      'B %s: %s with %s (%s): refused, no_look' % (name, D.WHO[inv], look, st[inv]['why']))
                check(ds is not None and ds['on'] is False and ds['why'] in ('again', 'cannot'),
                      'B %s: %s with %s: the page gets off, with the way out (%s)' % (name, D.WHO[inv], look, ds and ds['why']), ds)
    print('B: %d real looks dressed' % dressed_b)
    pol_off = dict(app.policy_now(), trials=False)
    check(app._dress_state({'items': [{'kind': 'characters', 'inv': 0, 'now': 'vicki'}]}, own_both[0][1], 0, pol_off) is None
          and app._dress_state({'items': [{'kind': 'characters', 'inv': 0, 'now': 'own'}]}, own_both[0][1], 0, app.policy_now()) is None,
          'B: nothing for the page where the Characters category is off, or with the own look')

    # ------------------------------------------------------------------------------------------------- C
    from test_npc_build import BELLA_TEXT as BT, card_kits
    import npc_ids
    bella = dict(npc_ids.read('lucia', BT)['npc'], name='Bella from IDs')
    fg, _ = card_kits(0, 'bella')
    hg, _ = card_kits(0, 'vicki')
    mix_l = {'face': [list(x) for x in fg['face']], 'hair': [list(x) for x in hg['hair']], 'body': [list(x) for x in fg['body']], 'outfit': [], 'name': 'Mix'}
    fg, _ = card_kits(1, 'cal_2')
    hg, _ = card_kits(1, 'raul_2')
    mix_j = {'face': [list(x) for x in fg['face']], 'hair': [list(x) for x in hg['hair']], 'body': [list(x) for x in fg['body']], 'outfit': [], 'name': 'Mix'}
    with_clothes = {(x['inv'], x['id']): x['clothes'] for x in C.looks()}
    L0 = ['mandy', 'vicki', 'sexyy_red', 'valentina', 'andrea', 'nicole', 'nastydimez_roxyrashad', 'viper', 'bella', 'raina', 'shanese',
          'demon_save', 'farm_monster', 'firewitch', 'briana', 'brittney_billysgang', 'a_f_x_aa_activewear_casual_mixed_mid_00', 's_f_x_aa_airlineattendant_00']
    L1 = ['drequan', 'hitman', 'cal', 'bones', 'tal_kb', 'raul', 'andres', 'dook', 'alien', 'demon_boss', 'ghost', 'merman', 'mister_mangrove',
          'cal_2', 'kent_paul', 'francisco', 'kordell', 'nate', 'anchor_bartender', 'a_m_x_aa_activewear_casual_mixed_mid_00', 's_m_x_aa_airplanepilot_00']
    looks = [(0, 'mandy', False, 'Lucia as mandy, without her clothes')]
    looks += [(0, i, with_clothes[(0, i)], 'Lucia as %s' % i) for i in L0] + [(1, i, with_clothes[(1, i)], 'Jason as %s' % i) for i in L1]
    looks += [(0, 'npc', bella, 'Lucia as Bella from IDs'), (0, 'npc', mix_l, 'Lucia as Bella with Vicki’s hair (from IDs)'),
              (1, 'npc', mix_j, 'Jason as Cal 2 with Raul 2’s hair (from IDs)')]
    pool = own_both[:20]
    print('C: %d looks on %d real saves with both own looks, %d processes' % (len(looks), len(pool), jobs_n))
    jobs = [(k, lk, pool[k % len(pool)]) for k, lk in enumerate(looks)]
    done = 0
    with ProcessPoolExecutor(max_workers=jobs_n) as ex:
        for res in ex.map(one_look, jobs):
            for x in res:
                check(*x)
            done += all(x[0] for x in res)
    check(done >= 30 and len({(x[0], x[1]) for x in looks}) >= 30, 'C: at least 30 different looks dressed on both characters: %d of %d' % (done, len(looks)))

    # ------------------------------------------------------------------------------------------------- C2
    # a look picked in the same Prepare: money.patch writes it (the Characters row), then the Prepare's npcDress dresses it, as
    # app._patch_one runs them; the same as the look written first and dressed after
    for k, (name, b) in enumerate(own_both[:3]):
        for inv, look in ((0, 'vicki'), (1, 'tal_kb')):
            p = None
            try:
                mid, _ = M.patch(b, [{'src': 'characters', 'inv': inv, 'idx': 0, 'value': 0, 'newValue': 1, 'now': 'own', 'look': look, 'clothes': True}], {'characters': True})
                p = picks(mid, inv, 2, 1)
                out, n = app._npcdress_apply(mid, [{'inv': inv, 'kits': p}], app.policy_now())
                sep = D.apply(C.apply(b, [{'inv': inv, 'look': look, 'clothes': True}])[0], [{'inv': inv, 'kits': p}])[0]
                st = C._state(C._section(out), inv)['now']
                ok_ = n == 1 and st == look and look_bytes(out, D.WHO[inv]) == look_bytes(mid, D.WHO[inv]) \
                    and worn(out, D.WHO[inv]) == worn(sep, D.WHO[inv]) and closet(out, inv)['n'] == closet(sep, inv)['n']
            except (app.Fail, M.SaveError) as e:
                ok_, st = False, repr(e)
            check(ok_, 'C2 %s: %s picked for %s in the same Prepare, then dressed: the look is on and kept, the outfit worn as when dressed later' % (name, look, D.WHO[inv]), st)
            if k == 0:                                   # 2.1.8 single pieces ('add') through the Prepare's path too
                try:
                    q = [[x, BASE] for x in of_kind(mid, inv, 'hat', 1)]
                    out, n = app._npcdress_apply(mid, [{'inv': inv, 'add': q}], app.policy_now())
                    d1 = D.apply(mid, [{'inv': inv, 'add': q}])[0]
                    ok_ = n == 1 and look_bytes(out, D.WHO[inv]) == look_bytes(mid, D.WHO[inv]) and q[0] in [list(x) for x in worn(out, D.WHO[inv])] \
                        and worn(out, D.WHO[inv]) == worn(d1, D.WHO[inv]) and closet(out, inv)['n'] == closet(d1, inv)['n'] \
                        and not [p for p in save_doctor.scan(out).get('problems') or [] if p.get('kind') == 'hidden']
                except (app.Fail, M.SaveError) as e:
                    ok_ = repr(e)
                check(ok_ is True, 'C2 %s: a single piece over %s through the Prepare (npcDress add): on, the look kept' % (name, look), ok_)
        # a look built from ids in the save: what the page gets (the reader names it after a card or 'mixed'; the engine dresses it)
        a = put_look(b, 0, 'npc', mix_l)
        now = C._state(C._section(a), 0)['now']
        ds = app._dress_state({'items': [{'kind': 'characters', 'inv': 0, 'now': now}]}, a, 0, app.policy_now())
        check(ds is not None and ds['on'] is True and ds['look'] == now, 'C2 %s: a look built from ids in the save (%s): the page gets on' % (name, now), ds)

    # ------------------------------------------------------------------------------------------------- D
    name, b0 = own_both[0]
    v = put_look(b0, 0, 'vicki', True)
    k = put_look(b0, 1, 'tal_kb', True)
    p0 = picks(v, 0, 3, 0)
    check(code_of(lambda: D.apply(b0, [{'inv': 0, 'kits': p0}])) == 'no_look', 'D: Lucia with her own look: no_look')
    check(code_of(lambda: D.apply(v, [{'inv': 0, 'kits': [['958612ae', BASE]]}])) == 'npc_only', "D: Kodak's chain on Lucia: npc_only")
    jas = next('%08x' % i for i, e in SGI.ITEMS.items() if e.get('c') == 'J' and e.get('k') == 'clothing' and plain(1, i))
    check(code_of(lambda: D.apply(v, [{'inv': 0, 'kits': [[jas, BASE]]}])) == 'not_compatible', "D: one of Jason's garments on Lucia: not_compatible")
    check(code_of(lambda: D.apply(v, [{'inv': 0, 'kits': [[p0[0][0], '12345678']]}])) == 'bad_state', 'D: a state the game never writes: bad_state')
    check(code_of(lambda: D.apply(v, [{'inv': 0, 'kits': [['%08x' % next(iter(equip.HIDES['lucia'])), BASE]]}])) == 'hides_outfit',
          'D: a piece that hid outfits on a PS5: hides_outfit')
    two = next(['%08x' % g['item'], BASE] for g in NO.garment_catalog(0) if plain(0, g['item']) and SGI.ITEMS[g['item']]['s'] == SGI.ITEMS[int(p0[0][0], 16)]['s']
               and '%08x' % g['item'] != p0[0][0])
    check(code_of(lambda: D.apply(v, [{'inv': 0, 'kits': [p0[0], two]}])) == 'slot_clash', 'D: two garments at one wardrobe place: slot_clash')
    have = {x['item'] for x in closet(v, 0)['rows']}
    story = next((h for h in sorted(M.STORY_GARMENTS) if h not in have and SGI.ITEMS.get(h) and CL.slot_wearable('lucia', '%08x' % h)), None)
    if story:
        check(code_of(lambda: D.apply(v, [{'inv': 0, 'kits': [['%08x' % story, BASE]]}])) == 'story_garment', 'D: a story piece she does not own: story_garment')
    watch = next((h for h in sorted(M.LUXURY_WATCHES) if h not in have and SGI.ITEMS.get(h) and CL.slot_wearable('lucia', '%08x' % h)), None)
    if watch:
        check(code_of(lambda: D.apply(v, [{'inv': 0, 'kits': [['%08x' % watch, BASE]]}])) in ('hideout_watch', 'story_garment'), 'D: a hideout watch she does not own: hideout_watch')
    armour = next((h for h in sorted(NO.ARMOUR) if h not in have and CL.slot_wearable('lucia', '%08x' % h)), None)
    if armour:
        check(code_of(lambda: D.apply(v, [{'inv': 0, 'kits': [['%08x' % armour, BASE]]}])) in ('hides_outfit', 'not_compatible'), 'D: body armour she does not own: hides_outfit')
    shy = next((h for h in sorted(NO.not_shown())), None)
    check(code_of(lambda: D.apply(k, [{'inv': 1, 'kits': [['%08x' % shy, BASE]]}])) in ('not_shown', 'not_compatible', 'npc_only'),
          'D: a piece no console showed on him: refused', shy)
    newp = picks(v, 0, 1, 1)
    n_items = closet(v, 0)['items']
    check(code_of(lambda: D.apply(v, [{'inv': 0, 'kits': newp}], items_max=n_items)) == 'items_limit', 'D: a new garment past the item cap: items_limit')
    sgonly = next(('%08x' % h for h, e in SGI.ITEMS.items() if CL.slot_wearable('lucia', '%08x' % h) and h not in {g['item'] for g in NO.garment_catalog(0)}
                   and h not in have and plain(0, h)), None)
    if sgonly:
        check(code_of(lambda: D.apply(v, [{'inv': 0, 'kits': [[sgonly, BASE]]}])) == 'not_offered', 'D: a garment the wardrobe writer does not know: not_offered')
    check(code_of(lambda: D.apply(v, [{'inv': 0, 'preset': 99999}])) == 'not_offered'
          and code_of(lambda: D.apply(v, [{'inv': 0, 'preset': NO.preset_offer(1)[0]['i']}])) == 'not_offered', "D: a ready outfit not offered, or Jason's: not_offered")
    for what, w in (('not a list', {'inv': 0, 'kits': p0}), ('no request', []), ('a character 2', [{'inv': 2, 'kits': p0}]), ('inv True', [{'inv': True, 'kits': p0}]),
                    ('two for Lucia', [{'inv': 0, 'kits': p0}, {'inv': 0, 'kits': p0}]), ('kits and preset', [{'inv': 0, 'kits': p0, 'preset': 1}]),
                    ('an unknown key', [{'inv': 0, 'kits': p0, 'force': True}]), ('kits not a list', [{'inv': 0, 'kits': 'x'}]),
                    ('an empty outfit', [{'inv': 0, 'kits': []}]), ('a garment twice', [{'inv': 0, 'kits': [p0[0], p0[0]]}]),
                    ('upper case', [{'inv': 0, 'kits': [[p0[0][0].upper(), BASE]]}]), ('61 pieces', [{'inv': 0, 'kits': [['%08x' % i, BASE] for i in range(1, 62)]}]),
                    ('a preset not an int', [{'inv': 0, 'preset': '1'}]),
                    # 2.1.8 single pieces ('add', the Clothes page)
                    ('add and kits', [{'inv': 0, 'add': p0[:1], 'kits': p0}]), ('add and preset', [{'inv': 0, 'add': p0[:1], 'preset': 1}]),
                    ('add empty', [{'inv': 0, 'add': []}]), ('add not a list', [{'inv': 0, 'add': p0[0][0]}]), ('add a piece twice', [{'inv': 0, 'add': [p0[0], p0[0]]}]),
                    ('add upper case', [{'inv': 0, 'add': [[p0[0][0].upper(), BASE]]}]), ('add a piece without its way', [{'inv': 0, 'add': [[p0[0][0]]]}])):
        check(code_of(lambda: D.apply(v, w)) == 'bad_request', 'D: %s: bad_request' % what)
    # 2.1.8 single pieces refused the same way as an outfit: the other body's piece, Kodak's chain; one at the place of another
    # piece asked for in the same request
    check(code_of(lambda: D.apply(v, [{'inv': 0, 'add': [['958612ae', BASE]]}])) == 'npc_only', "D: add Kodak's chain on Lucia: npc_only")
    two = [x for x in (of_kind(v, 0, 'shoes', 2) or [])]
    if len(two) == 2:
        check(code_of(lambda: D.apply(v, [{'inv': 0, 'add': [[two[0], BASE], [two[1], BASE]]}])) == 'slot_clash', 'D: add two shoes at once: slot_clash')
    out, log = D.apply(v, [{'inv': 0, 'kits': p0}])
    check(code_of(lambda: D.undo(v, [log[0]['back']])) == 'stale', 'D: the way back on a save without the change: stale')
    later, _ = D.apply(out, [{'inv': 0, 'kits': p0[:1]}])
    check(code_of(lambda: D.undo(later, [log[0]['back']])) == 'stale', 'D: the way back after another change: stale')
    e = D.check(v, [{'inv': 0, 'kits': [['958612ae', BASE]]}])
    check(D.check(v, [{'inv': 0, 'kits': p0}]) is None and e is not None and e.code == 'npc_only' and e.detail == '958612ae',
          'D: check() says the same as apply, with the piece, and writes nothing')

    # ------------------------------------------------------------------------------------------------- E
    check(D.hold(b0) == {} and D.keep(b0, {}) == (b0, []), 'E: an own look: nothing held, nothing written')
    held = D.hold(k)
    check(set(held) == {'jason'} and held['jason']['pieces'], 'E: Kodak on Jason is held')

    def strip(b, who):
        ents, secs, gaps, head, tail = M._load(b)
        ia = M._sec(ents, M.SEC_LOOKS)
        t = secs[ia]
        st = CL.worn_state(t, who)
        gone = {x for x, _ in N.pieces(who, st['kits'][1])}
        keep_ = [e for e in st['cache'][1] if CL._kitid(e) not in gone]
        cuts = [(*st['kits'][0], CL._text([x for x in st['kits'][1] if x[0] not in gone])),
                (*st['cache'][0], b'[' + b','.join(keep_ + [CL.EMPTY_ENTRY] * (len(st['cache'][1]) - len(keep_))) + b']'),
                (*st['ptr'][CL.K_ACTIVE][0], b'{"$data":"0xe251a9c6"}')]
        secs[ia] = M._splice(t, cuts)
        return M._rebuild(head, [list(e) for e in ents], secs, gaps, tail)
    cut = strip(k, 'jason')
    check(look_bytes(cut, 'jason') != look_bytes(k, 'jason'), 'E: a part that took the look out (pieces, drawing entries, a pointer)')
    back, klog = D.keep(cut, held)
    lb, lk = look_bytes(back, 'jason'), look_bytes(k, 'jason')
    st = CL.worn_state(C._section(back), 'jason')
    check(lb['pieces'] == lk['pieces'] and lb['ptr'] == lk['ptr'] and {x for x, _ in held['jason']['pieces'] if x in CL.ALL_CACHE} <= {CL._kitid(e) for e in st['cache'][1]}
          and [x.get('step') for x in klog] == ['kept'], 'E: the guard puts the pieces, their drawing entries and the pointer back', klog)
    check(D.keep(back, held) == (back, []), 'E: the same again writes nothing')
    check(app._look_keep(cut, app._look_hold(k)) == back and app._look_keep(k, app._look_hold(k)) == k, "E: app's guard does the same, and nothing when nothing went missing")

    # ------------------------------------------------------------------------------------------------- F
    pool_f = own_both[:6]
    vicki = (0, 'vicki', with_clothes[(0, 'vicki')], 'Lucia as Vicki')
    jobs = [(k, vicki, sv, 2, 2, True) for k, sv in enumerate(pool_f)]
    every, ready_n = {x: set() for x in KINDS}, 0
    with ProcessPoolExecutor(max_workers=jobs_n) as ex:
        for res, done in ex.map(dress_by_kind, jobs):
            for x in res:
                check(*x)
            for kind in KINDS:
                every[kind] |= set(done[kind])
            ready_n += bool(done.get('ready'))
    n_f = sum(len(v) for v in every.values())
    check(n_f >= 10 and all(len(v) >= 2 for v in every.values()) and ready_n >= 1,
          'F: Vicki dressed with %d different new pieces on %d real saves (%s), each one on its own, plus whole outfits, and a ready outfit on %d saves'
          % (n_f, len(pool_f), ', '.join('%s %d' % (kind, len(v)) for kind, v in every.items()), ready_n))

    # ------------------------------------------------------------------------------------------------- G
    G0 = ['mandy', 'bella', 'sexyy_red', 'valentina', 'nicole', 'viper', 'raina', 'demon_save', 'farm_monster', 'firewitch']
    G1 = ['drequan', 'hitman', 'cal', 'bones', 'alien', 'demon_boss', 'ghost', 'merman', 'mister_mangrove', 'raul']
    looks_g = [(0, i, with_clothes[(0, i)], 'Lucia as %s' % i) for i in G0] + [(1, i, with_clothes[(1, i)], 'Jason as %s' % i) for i in G1]
    pool_g = own_both[6:26] or own_both
    jobs = [(k, lk, pool_g[k % len(pool_g)], 1, 1, False) for k, lk in enumerate(looks_g)]
    good = 0
    with ProcessPoolExecutor(max_workers=jobs_n) as ex:
        for res, done in ex.map(dress_by_kind, jobs):
            for x in res:
                check(*x)
            good += all(x[0] for x in res) and sum(len(done[kind]) for kind in KINDS) >= 4
    check(good == len(looks_g) == 20, 'G: 20 other looks (10 on Lucia, 10 on Jason) each dressed with a piece of each kind and a whole outfit: %d of %d' % (good, len(looks_g)))

    # ------------------------------------------------------------------------------------------------- H
    pol_o = {'characters': True, 'trials': True, 'presets': True, 'outfitwear': True, 'garments': True}

    def presets_row(b, inv):
        return next((i for i in M.scan(b, pol_o)['items'] if i['kind'] == 'presets' and i['inv'] == inv), None)

    def add_ready(b, inv, n=2, wear=False):
        pr = presets_row(b, inv)
        n = min(n, pr.get('free') or 0)                  # the free places of her saved outfits
        if not n:
            raise M.SaveError('no_room')
        offer = [x['i'] for x in NO.preset_offer(inv, False)]
        for i0 in range(0, min(len(offer), 24), n):
            pick = offer[i0:i0 + n]
            ch = {'src': 'preset', 'inv': inv, 'idx': pr['idx'], 'value': pr['value'], 'newValue': pr['value'] + len(pick), 'pick': pick,
                  'wear': pick[0] if wear else None}
            try:
                return M.patch(b, [ch], pol_o), pr, pick
            except M.SaveError as e:
                if str(e) in ('playas_look_on', 'playas_with_outfits'):
                    raise
        raise M.SaveError('no_room')
    n_h = 0
    for k, (name, b) in enumerate(own_both[:6]):
        for inv, look in ((0, 'vicki'), (1, 'hitman'), (0, 'mandy')):
            who = D.WHO[inv]
            a = put_look(b, inv, look, with_clothes[(inv, look)])
            try:
                (out, log), pr, pick = add_ready(a, inv)
            except M.SaveError as e:
                check(str(e) == 'no_room', 'H %s: %s as %s: ready outfits added' % (name, who, look), str(e))
                continue                                 # no free place in her saved outfits: nothing to try on this save
            after = presets_row(out, inv)
            db, do = doctor(a), doctor(out)
            check(look_bytes(out, who) == look_bytes(a, who) and worn(out, who) == worn(a, who) and after['value'] == pr['value'] + len(pick)
                  and any(x.get('what') == 'presets' for x in log) and do[0] and set(do[1]) <= set(db[1]) and C._state(C._section(out), inv)['now'] == look,
                  'H %s: %s as %s: %d ready outfits go into the wardrobe, the look and the outfit worn stay byte for byte, Save Doctor finds nothing new'
                  % (name, who, look, len(pick)), (pr['value'], after['value']))
            n_h += 1
            check(code_of(lambda: add_ready(a, inv, 1, wear=True)) == 'playas_look_on', 'H %s: %s as %s: worn now the old way: still refused (Wear now goes over the look)' % (name, who, look))
    check(n_h >= 15, 'H: saved outfits with a look in the save: %d saves and looks' % n_h)
    import play_as as PA                                 # the older "Play as Mandy" look (engine/play_as.py) the same way
    n_pa = 0
    for name, b in own_both[:4]:
        try:
            a = PA.apply(b, ['mandy'])[0]
            (out, log), pr, pick = add_ready(a, 0)
        except Exception as e:                           # noqa: BLE001 - a save Play as can't take, or no free place
            check(isinstance(e, (PA.PlayAsError, M.SaveError)) and str(e) != 'playas_look_on', 'H %s: Play as Mandy, ready outfits' % name, repr(e))
            continue
        db, do = doctor(a), doctor(out)
        check(PA.read(out)[0]['on'] and look_bytes(out, 'lucia') == look_bytes(a, 'lucia') and worn(out, 'lucia') == worn(a, 'lucia')
              and presets_row(out, 0)['value'] == pr['value'] + len(pick) and do[0] and set(do[1]) <= set(db[1]),
              'H %s: Play as Mandy on, %d ready outfits go into the wardrobe, the look byte for byte the same, Save Doctor finds nothing new' % (name, len(pick)))
        n_pa += 1
    check(n_pa >= 2, 'H: saved outfits with the older Play as Mandy look: %d saves' % n_pa)
    # the guard itself: a part that wrote over a look record (as a ready outfit set in 2750d0b2 / 13cbed55 / a714bf1a would) is
    # refused, never put back; one that took a look piece out of the outfit worn gets it back; nothing changed: the same bytes
    b = own_both[0][1]
    a = put_look(b, 0, 'vicki', with_clothes[(0, 'vicki')])
    ents, secs, gaps, head, tail = M._load(a)
    ia = M._sec(ents, M.SEC_LOOKS)
    recs = CL.records(secs[ia], 'lucia')
    s0, (x0, y0), kits0 = recs[0]
    over = list(secs)
    over[ia] = secs[ia][:x0] + CL._text([x for x in kits0 if not CL.is_head('lucia', x[0])] or [('ec487e52', BASE)]) + secs[ia][y0:]
    over_b = M._rebuild(head, [list(e) for e in ents], over, gaps, tail)
    check(code_of(lambda: D.guard(a, over_b, {0})) == 'verify_failed' and code_of(lambda: D.guard(a, a, {0})) is None and D.guard(a, a, {0}) == (a, []),
          'H: the guard refuses a part that wrote over a look record (%08x), and writes nothing when nothing changed' % s0)
    cut = strip(a, 'lucia')
    back, glog = D.guard(a, cut, {0})
    check(D.N.hold(back).get('lucia') == D.N.hold(a).get('lucia') is not None and look_bytes(back, 'lucia')['pieces'] == look_bytes(a, 'lucia')['pieces']
          and look_bytes(back, 'lucia')['records'] == look_bytes(a, 'lucia')['records'] and glog,
          'H: the guard puts the look pieces, drawing entries and pointer a part took out of the outfit worn back (as Save Garage holds them)', glog)
    check(code_of(lambda: D.guard(b, b, {0})) == 'no_look', 'H: a character without a look npcdress can hold: no_look')
    b = own_both[0][1]
    sf = put_look(b, 0, 'story_face_36', False)
    check(not D.state(sf)[0]['on'] and code_of(lambda: add_ready(sf, 0)) == 'playas_look_on', 'H: a look npcdress can\'t hold (story face 36): saved outfits refused, nothing written')
    pr = presets_row(b, 0)
    pick = [x['i'] for x in NO.preset_offer(0, False)][:1]
    both = [{'src': 'characters', 'inv': 0, 'idx': 0, 'value': 0, 'newValue': 1, 'now': 'own', 'look': 'vicki', 'clothes': True},
            {'src': 'preset', 'inv': 0, 'idx': pr['idx'], 'value': pr['value'], 'newValue': pr['value'] + 1, 'pick': pick, 'wear': None}]
    check(code_of(lambda: M.patch(b, both, pol_o)) == 'playas_with_outfits' and code_of(lambda: M.patch(b, both[::-1], pol_o)) == 'playas_with_outfits',
          'H: a look picked in the same edit and saved outfits: still refused, both orders')

    print('%.0f s' % (time.time() - T0))
    print('%d passed, %d failed' % (ok, bad))
    sys.exit(1 if bad else 0)
