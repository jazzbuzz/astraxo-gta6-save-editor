# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these lines and every other credit in this file.
"""2026-12-10 Outfit studio (Trial): engine/outfit_studio.py and POST /api/outfit_studio (app.outfit_studio_read).

Runs on the decrypted saves on this PC (the roots test_story_clothes.saves() uses; read into memory only, nothing is written
to any save file; a scratch copy for the app's slot lookup lives in a temporary folder and is deleted):
  A. shape: both characters, the body places, the 11 outfit places minus the hidden one and the worn one, the labels
     ("Outfit" first), models with colour versions, ready-made looks; every outfit of the Outfits page is among them
     (2026-12-11: the story looks, the modded ones and the costumes too), by its number or as the same look, less the body
     armour the character does not own (named in leftOut; round 2 of the Outfits work);
  B. never offered: the hidden outfit place a1205245, pieces that hide the outfit (Lucia 39fc8baa, e54125f5; Jason
     d63d6549), pieces the PS5 drops (garmentdrops.DROPPED), the other character's pieces; marked: every story piece
     not owned (stall_locked when money.stall_lock still locks it, else story_garment), every hideout watch (watch, and hideout_watch when not owned);
  C. a look built the studio's way (one offered piece per wardrobe slot, the state the studio gives) passes the Outfit
     editor's check through the app (app.outfit_editor_check), is written by the existing path (app._oe_apply), and
     reads back the same with the existing readers (Save Garage's OE.read, our neon_outfits.read, Save Doctor);
  D. refused, nothing written: a story / stall piece or a hideout watch the character does not own, a piece the game has not shown worn
     (unknown_state), a dropped piece;
  E. the app route: same data as the module, a bad character is bad_request, a missing slot is bad_slot.
python -I engine/test_outfit_studio.py
"""
import copy
import hashlib
import os
import shutil
import sys
import tempfile
import time
from pathlib import Path

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

passed = failed = 0


def check(ok, name, info=''):
    global passed, failed
    if ok:
        passed += 1
        print('PASS', name)
    else:
        failed += 1
        print('FAIL', name, info)


def saves(limit):
    """Distinct JSAV saves of 100 kB or more under the roots test_story_clothes.saves() walks ('.secrets' skipped; no
    settings file is opened)."""
    roots = [Path.home() / 'GTA6SaveEditor', Path.home() / 'Documents' / 'GTA VI Saves']
    seen, out = set(), []
    for root in roots:
        for dp, dirs, fn in os.walk(root):
            dirs[:] = [d for d in dirs if d != '.secrets']
            if '.secrets' in dp:
                continue
            for f in fn:
                if f.lower().endswith(('.json', '.txt', '.log', '.png', '.webp', '.zip')):
                    continue
                p = Path(dp) / f
                try:
                    if p.stat().st_size < 100000:
                        continue
                    with p.open('rb') as fh:
                        if fh.read(4) != b'JSAV':
                            continue
                    b = p.read_bytes()
                except OSError:
                    continue
                h = hashlib.sha1(b).hexdigest()
                if h not in seen:
                    seen.add(h)
                    out.append(b)
                    if len(out) >= limit:
                        return out
    return out


t0 = time.time()
import app
import money
import neon_outfits
import outfit_studio
import save_doctor
from sgx import garmentdrops
from sgx import outfiteditor as OE
from sgx import savedit

HIDDEN, OUTFIT = 'a1205245', 'cbe62f7c'
HIDES = {0: {'39fc8baa', 'e54125f5'}, 1: {'d63d6549'}}
WHO = ('lucia', 'jason')
DROPPED = {'%08x' % g for g in garmentdrops.DROPPED}

pool = saves(160)
check(len(pool) >= 3, 'saves on this PC to test with', len(pool))
# a spread: the newest few, and the earliest ones (story / stall pieces not owned yet), at most 8
picked, early = [], []
for b in pool:
    try:
        ents, secs, *_ = money._load(b)
        locks = money.stall_lock(ents, secs)
    except Exception:                             # noqa: BLE001 - a save money cannot read is not one to test with
        continue
    (early if any(locks.values()) else picked).append(b)
sample = picked[:5] + early[:3]
check(len(sample) >= 3, 'saves the studio can test with', '%d (%d with stall locks)' % (len(sample), len(early)))
check(bool(early), 'at least one save before Thrillbillies (stall pieces locked) to test refusals with')

tmp = tempfile.mkdtemp(prefix='ost-test-')
real_find, real_log = app._find_slot, app.log
shown = {'build': 0.0, 'n': 0, 'size': 0}
wrote = refused_story = refused_state = refused_drop = filled = 0
story_unowned = watch_unowned = watch_owned = refused_watch = story_stall = 0
try:
    app.log = lambda m: None
    for si, b in enumerate(sample):
        p = os.path.join(tmp, 'save%d.dat' % si)
        open(p, 'wb').write(b)
        app._find_slot = lambda n, p=p: {'base': p} if n == 'OST-test' else None
        r0 = OE.read(b)
        for nth in (0, 1):
            who = WHO[nth]
            c = r0['characters'][nth]
            if c['problem']:
                print('  (save %d %s: %s)' % (si, who, c['problem']))
                continue
            t1 = time.time()
            d = outfit_studio.studio(b, nth)
            shown['build'] += time.time() - t1
            shown['n'] += 1
            # A. shape
            ok = isinstance(d.get('places'), list) and d.get('models') and isinstance(d.get('looks'), list) \
                and isinstance(d.get('slots'), list) and isinstance(d.get('labels'), list)
            check(ok, 'A. save %d %s: places, models, looks, outfit places, labels' % (si, who), sorted(d)[:12])
            if not ok:
                continue
            vers = [(m, v) for m in d['models'] for v in m['v']]
            check(all(m.get('slot') and m.get('place') and m.get('name') and m['v'] for m in d['models'])
                  and all(len(v['id']) == 8 and len(v['state']) == 8 for _, v in vers),
                  'A. save %d %s: every model has a slot, a place, a name and versions with id and state' % (si, who))
            check(len({v['id'] for _, v in vers}) == len(vers), 'A. save %d %s: each piece is in one model only' % (si, who))
            slots = [s['slot'] for s in d['slots']]
            worn = c['current']['slot']
            check(slots and HIDDEN not in slots and worn not in slots and len(slots) <= 10 and set(slots) <= {s['slot'] for s in c['slots']},
                  'A/B. save %d %s: outfit places offered are the game\'s, never the hidden one or the one worn now' % (si, who), slots)
            check(d['labels'] and d['labels'][0]['hash'] == OUTFIT, 'A. save %d %s: the name list starts with "Outfit"' % (si, who))
            check(all(len(l['kits']) <= OE.MAX_KITS and len({k[0] for k in l['kits']}) == len(l['kits']) for l in d['looks'])
                  and any(l['kind'] == 'worn' for l in d['looks']) == bool(c['current']['kits']),
                  'A. save %d %s: ready-made looks have at most %d pieces, none twice; "Wearing now" when something is worn' % (si, who, OE.MAX_KITS))
            # 2026-12-11: an outfit of the Outfits page is found by its number ('n' + n, "See it in 3D"), as it is or as the look
            # with the same pieces that is shown already; the story ones in story order, each with its group
            at = {l['id']: l for l in d['looks']}
            same = {k: l['id'] for l in d['looks'] for k in l.get('also', ())}
            mine = neon_outfits.named_offer(nth)
            # 2026-12-11 (round 2 of the Outfits work; G1, Save Garage 1.57.0's owned_only): a ready look leaves out the body
            # armour and other pieces only an owner can wear that the character does not own (Save Garage's reading of what it
            # owns: c['owned'], the lockers too), and its own look names them in leftOut; the rest is the outfit as it is
            own, lost = set(c['owned'] or []), []
            for o in mine:
                lid = 'n%d' % o['n']
                l = at.get(lid, at.get(same.get(lid)))
                full = {'%08x' % k for k, _ in o['kits']}
                want = {h for h in full if not (neon_outfits.owner_only(int(h, 16), nth) and h not in own)}
                if l is None or l['kits'] is None or {k[0] for k in l['kits']} != want or (l['id'] == lid and set(l.get('leftOut', ())) != full - want):
                    lost.append(o['n'])
            check(not lost and all(v in at and k not in at for k, v in same.items()), 'A. save %d %s: each of the %d outfits of the Outfits page is in the studio (less the armour not owned, named in leftOut)' % (si, who, len(mine)), lost[:8])
            by_n = {'n%d' % o['n']: o for o in mine}
            for kind in ('story', 'modded', 'costume'):
                want = sorted((o for o in mine if o['set'] == kind and 'n%d' % o['n'] in at), key=lambda o: o['ord'] if kind == 'story' else o['n'])
                got = [l for l in d['looks'] if l['kind'] == kind]
                check(got and [l['id'] for l in got] == ['n%d' % o['n'] for o in want] and all(l.get('group') == by_n[l['id']]['group'] and l['name'] == by_n[l['id']]['name'] for l in got),
                      'A. save %d %s: %d looks of the kind %s, in their order' % (si, who, len(got), kind))
            ids = {v['id'] for _, v in vers}
            # B. never offered
            check(not (ids & HIDES[nth]) and not (ids & HIDES[1 - nth]), 'B. save %d %s: no piece that hides the outfit' % (si, who))
            check(not (ids & DROPPED), 'B. save %d %s: no piece the PS5 drops' % (si, who), sorted(ids & DROPPED)[:4])
            theirs = {g for g in r0['characters'][1 - nth]['owned']} - {g for g in c['owned']}
            check(not (ids & theirs), 'B. save %d %s: none of the other character\'s own pieces' % (si, who), sorted(ids & theirs)[:4])
            # 2026-12-11 review (save-safety-1/2): an offered story piece the character does not own is never a plain piece
            # (story_garment or stall_locked); every offered hideout watch (money.LUXURY_WATCHES) has watch True, and one the
            # character does not own carries hideout_watch (app._oe_guard refuses it); an owned watch never does
            own = set(c['owned'] or [])
            st_off = [v for _, v in vers if int(v['id'], 16) in money.STORY_GARMENTS and v['id'] not in own]
            bad = [(v['id'], v['why']) for v in st_off if v['why'] not in ('story_garment', 'stall_locked')]
            check(not bad, 'B. save %d %s: all %d offered story pieces not owned carry story_garment or stall_locked' % (si, who, len(st_off)), bad[:4])
            story_unowned += len(st_off)
            # 2026-12-11 repair round (reviewer: a stall piece labelled story_garment passed): the exact code, stall_locked
            # for a piece money.stall_lock still locks for this character, story_garment for every other one
            ents, secs, *_ = money._load(b)
            stall = {x & 0xffffffff for x in (money.stall_lock(ents, secs).get(nth) or ())}
            bad = [(v['id'], v['why']) for v in st_off if v['why'] != ('stall_locked' if int(v['id'], 16) in stall else 'story_garment')]
            check(not bad, 'B. save %d %s: each offered story piece not owned is stall_locked exactly when the stall still locks it, else story_garment' % (si, who), bad[:4])
            story_stall += sum(int(v['id'], 16) in stall for v in st_off)
            wv = [v for _, v in vers if int(v['id'], 16) in money.LUXURY_WATCHES]
            w_no, w_yes = [v for v in wv if v['id'] not in own], [v for v in wv if v['id'] in own]
            bad = [(v['id'], v.get('watch'), v['why']) for v in w_no if v.get('watch') is not True or v['why'] != 'hideout_watch']
            check(not bad, 'B. save %d %s: all %d offered hideout watches not owned carry watch True and why hideout_watch' % (si, who, len(w_no)), bad[:4])
            bad = [(v['id'], v.get('watch'), v['why']) for v in w_yes if v.get('watch') is not True or v['why'] == 'hideout_watch']
            check(not bad, 'B. save %d %s: all %d owned hideout watches carry watch True and not hideout_watch' % (si, who, len(w_yes)), bad[:4])
            bad = [v['id'] for _, v in vers if v.get('watch') is not (int(v['id'], 16) in money.LUXURY_WATCHES)]
            check(not bad, 'B. save %d %s: watch is True exactly for the hideout watches' % (si, who), bad[:4])
            watch_unowned, watch_owned = watch_unowned + len(w_no), watch_owned + len(w_yes)

            # C. a look the studio's way: one offered (no 'why') piece per wardrobe slot, owned pieces, up to 6
            look, used = [], set()
            for m, v in vers:
                if v['why'] or not v['owned'] or m['slot'] in used:
                    continue
                used.add(m['slot'])
                look.append([v['id'], v['state']])
                if len(look) >= 6:
                    break
            free = [s['slot'] for s in d['slots'] if s['empty']] or slots
            if look and free:
                slot = free[0]
                edit = {who: {'slots': {slot: {'kits': look, 'label': OUTFIT}}}}
                try:
                    probs = app.outfit_editor_check('OST-test', edit)['problems'][who][slot]
                except app.Fail as e:
                    probs = ['Fail ' + e.code + ': ' + e.detail]
                check(probs == [], 'C. save %d %s: a %d-piece look passes the Outfit editor check (app)' % (si, who, len(look)), probs)
                if probs == []:
                    nb, n = app._oe_apply(b, copy.deepcopy(edit))
                    r2 = OE.read(nb)
                    s2 = next(s for s in r2['characters'][nth]['slots'] if s['slot'] == slot)
                    same = sorted([k['id'], k['state']] for k in s2['kits']) == sorted(look) and s2['labelName'] == 'Outfit'
                    rest = lambda r: [(x['key'], s['slot'], s['kits']) for x in r['characters'] for s in x['slots'] if not (x['key'] == who and s['slot'] == slot)]
                    o = neon_outfits.read(nb)
                    kinds = lambda r: sorted(str(x.get('kind') or x.get('id')) for x in r['problems'])
                    dr, d0 = save_doctor.scan(nb), save_doctor.scan(b)
                    check(n == 1 and nb != b and same and rest(r2) == rest(r0), 'C. save %d %s: written by _oe_apply, read back the same, other outfits unchanged' % (si, who))
                    check(len(o) == 2 and all(len(x['outfits']['slots']) == 31 for x in o) and dr['ok'] and kinds(dr) == kinds(d0),
                          'C. save %d %s: neon_outfits and Save Doctor still read it, nothing new' % (si, who), (kinds(d0), kinds(dr)))
                    wrote += 1
            # F. 2026-12-23 (EVERY's full round: "Sunrise Tac" was refused whole for one piece; 56 of 106 ready outfits of the game and the
            # presets were): every ready look as the page puts it into a place (ui/outfit-studio.js useLook: without its story, watch and
            # unsure pieces, allow as the engine says) passes the check Prepare makes; no piece in a way of wearing nobody saw
            place = (free or slots)[0]
            no, held, most = [], 0, None
            for l in d['looks']:
                if l['kind'] not in ('game', 'preset', 'costume', 'story', 'modded'):
                    continue
                out = set(l.get('story') or []) | set(l.get('watch') or []) | set(l['unsure'])
                kits = [k for k in l['kits'] if k[0] not in out]
                if not kits:
                    continue
                allow = bool(l.get('allow'))
                edit = {who: {'slots': {place: dict({'kits': kits, 'label': OUTFIT}, **({'allowUnwritten': True} if allow else {}))}}}
                try:
                    app._oe_guard(OE, b, edit)
                    app._oe_room(OE, b, edit)
                    probs = [x for x in OE.check(b, edit)[who][place] if not (allow and x in OE.ALLOWED_CODES)]
                except app._oe()[1] as e:
                    probs = [str(e)]
                held += 1
                if probs:
                    no.append((l['id'], l['name'], probs))
                elif allow and (most is None or len(kits) > len(most[1]['slots'][place]['kits'])):
                    most = (l, edit[who])
            check(held > 50 and not no, 'F. save %d %s: all %d ready outfits pass the check as the page puts them in' % (si, who, held), (len(no), no[:3]))
            if most:
                nb, n = app._oe_apply(b, copy.deepcopy({who: most[1]}))
                s2 = next(s for s in OE.read(nb)['characters'][nth]['slots'] if s['slot'] == place)
                check(n == 1 and sorted([k['id'], k['state']] for k in s2['kits']) == sorted(most[1]['slots'][place]['kits']),
                      'F. save %d %s: the biggest one with costume pieces (%s, %d pieces) is written and read back the same' % (si, who, most[0]['name'], len(s2['kits'])))
                filled += 1
            # D. refusals, nothing written
            base = look[:1] if look else []
            slot = (free or slots or [None])[0]

            def refused(extra):
                e2 = {who: {'slots': {slot: {'kits': base + [extra], 'label': OUTFIT}}}}
                h0 = hashlib.sha1(open(p, 'rb').read()).hexdigest()
                why = []
                try:
                    pr = app.outfit_editor_check('OST-test', e2)['problems'][who][slot]
                    why.append(','.join(pr) or 'check-ok')
                except app.Fail as e:
                    why.append(e.code)
                try:
                    app._oe_apply(b, e2)
                    why.append('applied')
                except app.Fail as e:
                    why.append(e.code)
                return why, hashlib.sha1(open(p, 'rb').read()).hexdigest() == h0
            if slot:
                st = next(((m, v) for m, v in vers if v['why'] in ('story_garment', 'stall_locked') and m['slot'] not in {m2['slot'] for m2, v2 in vers if [v2['id'], v2['state']] in base}), None)
                if st:
                    why, same = refused([st[1]['id'], st[1]['state']])
                    check(why[0] == 'outfit_refused' and why[1] == 'outfit_refused' and same,
                          'D. save %d %s: a %s piece (%s) is refused by the check and by Prepare, nothing written' % (si, who, st[1]['why'], st[1]['id']), why)
                    refused_story += 1
                # 2026-12-11 review (save-safety-2): the studio's unowned hideout watch, sent as Save as preset sends it
                wt = next(((m, v) for m, v in vers if v['why'] == 'hideout_watch' and m['slot'] not in {m2['slot'] for m2, v2 in vers if [v2['id'], v2['state']] in base}), None)
                if wt:
                    why, same = refused([wt[1]['id'], wt[1]['state']])
                    check(why[0] == 'outfit_refused' and why[1] == 'outfit_refused' and same,
                          'D. save %d %s: a hideout watch not owned (%s) is refused by the check and by Prepare, nothing written' % (si, who, wt[1]['id']), why)
                    refused_watch += 1
                us = next(((m, v) for m, v in vers if v['why'] == 'unknown_state'), None)
                if us:
                    why, same = refused([us[1]['id'], us[1]['state']])
                    check(why[0] not in ('check-ok',) and why[1] == 'outfit_refused' and same,
                          'D. save %d %s: a piece never seen worn (%s) is not clean in the check and refused by Prepare' % (si, who, us[1]['id']), why)
                    refused_state += 1
                dg = sorted(DROPPED)[0] if DROPPED else None
                if dg:
                    why, same = refused([dg, '44e21c90'])
                    check(why[1] == 'outfit_refused' and same, 'D. save %d %s: a dropped piece (%s) is refused by Prepare' % (si, who, dg), why)
                    refused_drop += 1
            # E. the app route
            ra = app.outfit_studio_read('OST-test', nth)
            shown['size'] = max(shown['size'], len(str(ra)))
            # 2026-12-11: the route adds the new Outfit editor's keys (engine/outfit_builder.py, test_outfit_builder.py)
            check({k: ra.get(k) for k in d} == d, 'E. save %d %s: /api/outfit_studio gives the module\'s data' % (si, who))
        for bad in ('x', 2, None, True):
            try:
                app.outfit_studio_read('OST-test', bad)
                check(False, 'E. a bad character is refused', bad)
            except app.Fail as e:
                if e.code != 'bad_request':
                    check(False, 'E. a bad character is bad_request', (bad, e.code))
                    break
        else:
            check(True, 'E. save %d: a bad character (x, 2, None, true) is bad_request' % si)
    try:
        app.outfit_studio_read('no-such-slot', 0)
        check(False, 'E. a missing slot is bad_slot')
    except app.Fail as e:
        check(e.code == 'bad_slot', 'E. a missing slot is bad_slot', e.code)
finally:
    app._find_slot, app.log = real_find, real_log
    shutil.rmtree(tmp, ignore_errors=True)

check(wrote >= 3, 'C. looks written and read back on at least 3 characters', wrote)
check(filled >= 3, 'F. ready outfits with costume pieces written and read back on at least 3 characters', filled)
check(refused_story >= 1, 'D. at least one story / stall piece refusal tested', refused_story)
check(refused_watch >= 1, 'D. at least one hideout watch refusal tested', refused_watch)
check(refused_state >= 1 and refused_drop >= 1, 'D. never-seen-worn and dropped refusals tested', (refused_state, refused_drop))
check(story_unowned >= 1 and watch_unowned >= 1 and watch_owned >= 1, 'B. story pieces not owned, hideout watches not owned and owned ones were all checked',
      (story_unowned, watch_unowned, watch_owned))
check(1 <= story_stall < story_unowned, 'B. both kinds checked: %d story pieces the stall locks, %d it does not' % (story_stall, story_unowned - story_stall),
      (story_stall, story_unowned))
if shown['n']:
    print('  studio data: %.2f s per character (built fresh), largest answer about %d kB' % (shown['build'] / shown['n'], shown['size'] // 1000))
print('\n%d passed, %d failed (%.1f s)' % (passed, failed, time.time() - t0))
sys.exit(1 if failed else 0)
