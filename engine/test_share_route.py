# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
"""2.1.8 Trial, Paste a code and Share (engine/share_route.py; /api/share_detect, /api/share_card_code, /api/share_car_parts).

Runs on about 20 decrypted saves of this PC, read into memory only; the app's slot lookup gets a scratch copy in a temporary
folder, deleted at the end. Nothing is written to any save file, nothing is sent, no PS5 is contacted, no server is started.
  A. Every kind, made from the real saves: outfit codes (long and short), car codes, parts codes (the whole car and each part
     alone), looks (a Characters card as our XONPC1 code, and a look from ids), body codes, a clothing id, a list of clothing ids.
     Each is told right (kind, character, how many, where it goes) and goes in through the writer that takes it today: an
     outfit into a free outfit place (/api/share_apply, then Prepare's Outfit editor write), "Wear it now" (neon_outfits.apply),
     a car onto the Scooter Bros list (neon_vehicles.add_phone_cars), a look through Characters (money.patch); each is read back,
     and Undo gives back what was there (the place as it was, the worn outfit as it was, the save byte for byte for a look).
  B. Ids as players paste them: six.mics.dev's item ids, Mic's lists with names and states, a weapon, a car, hair, a tattoo, an
     id nobody knows, the other character's piece.
  C. XONPC1 (AXNPC1 until 2.2.1), our look code: the engine's reader and writer are the Look builder's (node runs ui/look-builder.js), every
     Characters card goes round as its very card.
  D. Refusals: empty, too long, a cut code, a typo, a later version, hostile text, random changes (fixed seed): a clear reason,
     never a traceback; with the Characters category off a look is told, never offered.
  E. Nothing written, the time of a long text, and the three routes of engine/app.py.
python -I engine/test_share_route.py
"""
import copy
import glob
import hashlib
import json
import os
import random
import shutil
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.stdout.reconfigure(errors='replace')

passed = failed = 0
T0 = time.time()
RND = random.Random(20261218)


def check(ok, name, info=''):
    global passed, failed
    if ok:
        passed += 1
        print('PASS', name, flush=True)
    else:
        failed += 1
        print('FAIL', name, str(info)[:600], flush=True)
    return bool(ok)


import app  # noqa: E402
import characters as C  # noqa: E402
import item_id as I  # noqa: E402
import money  # noqa: E402
import neon_outfits as NO  # noqa: E402
import neon_vehicles as nv  # noqa: E402
import npc_ids as N  # noqa: E402
import outfit_builder as B  # noqa: E402
import partscode as P  # noqa: E402
import share_route as R  # noqa: E402
import sharecodes as S  # noqa: E402
from sgx import featurelib as fl  # noqa: E402
from sgx import hairdata, tattoodata  # noqa: E402
from sgx import outfiteditor as OE  # noqa: E402
from sgx164 import charlooks as CL  # noqa: E402

WHO, BASE, GENERIC = R.WHO, R.BASE, 'cbe62f7c'
ROWS = {'characters': True}
WEAPON = next(w for w in I._json('neon', 'weapons.json')['weapons'] if isinstance(w.get('hash'), int))
CAR = next(m for m in I._json('neon', 'vehicles.json')['models'] if m['id'] == 'akane')
HAIR = sorted(hairdata.STYLES)[0]
TATTOO = sorted(tattoodata.TATTOOS)[0]
SPOT = {'outfit': 0, 'car': 0, 'parts': 0, 'look': 0, 'wear': 0, 'piece': 0, 'pieces': 0}


def raised(fn, *a, **k):
    try:
        fn(*a, **k)
        return 'none'
    except (fl.FeatureError, N.NpcError) as e:
        return str(getattr(e, 'code', None) or e)
    except money.SaveError as e:
        return str(e)
    except app.Fail as e:
        return e.code
    except Exception as e:  # noqa: BLE001 - that is what is tested
        return 'EXC %s %s' % (type(e).__name__, e)


def same_file(x, b):
    """x is the save b byte for byte, or as the editor writes it back unchanged (engine/test_npc_build.py's rule)."""
    if x == b:
        return True
    ents, secs, gaps, head, tail = money._load(b)
    return x == money._rebuild(head, [list(e) for e in ents], secs, gaps, tail)


def one(b, text, who=None, looks=True):
    r = R.detect(b, text, who, looks)
    return r['items'][0] if r['items'] else None


# ---------------------------------------------------------------- the saves
files, seen = [], set()
for f in sorted(glob.glob(os.path.expanduser('~/GTA6SaveEditor/consoles/*/sessions/*/dec/*/SARC*')), key=os.path.getmtime, reverse=True):
    st_ = os.stat(f)
    if st_.st_size < 100000 or (st_.st_size, int(st_.st_mtime)) in seen:
        continue
    seen.add((st_.st_size, int(st_.st_mtime)))
    files.append(f)
SAVES = []
for f in files:
    b = open(f, 'rb').read()
    try:
        money._load(b)
        oe = OE.read(b)
        if any(c['problem'] for c in oe['characters']):
            continue
        _, secs, _, _, _, i_inv, i_veh = nv._sections(b)
        st = nv._state(secs[i_inv], secs[i_veh])
        if st.get('why') == 'layout' or not st.get('cols'):
            st = None
    except Exception:                                    # noqa: BLE001 - a save the readers can't read is not one to test with
        continue
    SAVES.append((f, b, st, hashlib.sha256(b).hexdigest()))
    if len(SAVES) >= 20:
        break
print('saves on this PC: %d' % len(SAVES), flush=True)
check(len(SAVES) >= 15, 'about 20 saves of this PC to test with', len(SAVES))

tmp = tempfile.mkdtemp(prefix='share-route-test-')
real_find, real_log = app._find_slot, app.log
app.log = lambda m: None
LOOKS = [l for l in C.looks()]
try:
    # ============================================================================================================ A
    print('A. every kind, made from the saves', flush=True)
    for si, (f, b, st, sha) in enumerate(SAVES):
        p = os.path.join(tmp, 'save%d.dat' % si)
        open(p, 'wb').write(b)
        app._find_slot = lambda n, p=p: {'base': p} if n == 'ANY-test' else None
        oe = OE.read(b)
        for nth in (0, 1):
            who, ch = WHO[nth], oe['characters'][nth]
            worn = (ch.get('current') or {}).get('slot')
            full = [s for s in ch['slots'] if s['kits'] and s.get('listed') is not False][:2]
            # the place the page picks (engine/test_use_anyway.py's rule): an empty one while the list has room, else a filled one,
            # whose outfit it takes the place of (the game shows 10 saved outfits at most); never the one worn now
            d = B.studio(b, nth)
            listed = [o for o in d['outfits'] if o['listed'] and not o['lock'] and o['slot'] != worn]
            busy = lambda o: bool(o['kits']) or o['label'] == GENERIC or (o['label'] == '00000000' and bool(o['flag']))   # noqa: E731
            room = sum(map(busy, d['outfits'])) < sum(o['listed'] for o in d['outfits'])
            free = next((o for o in listed if o['empty'] and not busy(o)), None) if room else None
            free = free or next((o for o in listed if busy(o)), None)
            before = next((s for s in ch['slots'] if free and s['slot'] == free['slot']), None)
            for k, s in enumerate(full):
                made = S.outfit_code(b, nth, s['slot'])
                for text in [made['code']] + ([made['short']] if made.get('short') else []):
                    it = one(b, 'Fit %d: %s' % (k, text))
                    check(it and it['kind'] == 'outfit' and it['who'] == nth and it['n'] == len(s['kits']) and it['go'] == 'outfits'
                          and it['also'] == 'wear' and it['code'] == made['code'] and it['name'] == 'Fit %d' % k and not it['problem'],
                          'A. save %d %s: an outfit code (%s) is an outfit for %s, %d pieces, its name, to Outfits or Wear now'
                          % (si, who, text[:4], who, len(s['kits'])), it)
                # the writer: a free outfit place, as Share codes' Add does it (share_apply, then Prepare's Outfit editor write)
                if k or free is None:
                    continue
                via = app.share_apply('ANY-test', who, free['slot'], made['code'])
                T = via.get('target')
                if not (T and not via.get('problems')):
                    print('  (save %d %s: the outfit does not go into place %s: %s)' % (si, who, free['slot'], via.get('problems') or via.get('left')))
                    continue
                oe_in = {who: {'slots': {free['slot']: dict({'kits': T['kits'], 'label': T['label']}, **({'flag': T['flag']} if T.get('flag') else {}),
                                                            **({'allowUnwritten': True} if T.get('allow') else {}))}}}
                try:
                    nb, _ = app._oe_write(b, copy.deepcopy(oe_in), b)
                except app.Fail as e:
                    check(False, 'A. save %d %s: Prepare\'s write takes the pasted outfit' % (si, who), (e.code, getattr(e, 'detail', '')))
                    continue
                r2 = OE.read(nb)['characters'][nth]['slots']
                s2 = next(x for x in r2 if x['slot'] == free['slot'])
                others = [x for x in r2 if x['slot'] != free['slot']] == [x for x in ch['slots'] if x['slot'] != free['slot']]
                SPOT['outfit'] += check([[x['id'], x['state']] for x in s2['kits']] == T['kits'] and others,
                                        'A. save %d %s: the outfit is written into the free place %s and reads back exactly; the other places as they were'
                                        % (si, who, free['slot']), s2['kits'][:3])
                # Undo: the place written back as it was (an emptied place: emptied again), engine/test_use_anyway.py's way
                back = {who: {'slots': {free['slot']: ({'kits': [[x['id'], x['state']] for x in before['kits']], 'flag': before['flag'],
                                                         'label': before['label'] if before['label'] != '00000000' else GENERIC, 'allowUnwritten': True}
                                                        if before and before['kits'] else None)}}}
                try:
                    ub, _ = app._oe_write(nb, copy.deepcopy(back), nb)
                    s3 = next(x for x in OE.read(ub)['characters'][nth]['slots'] if x['slot'] == free['slot'])
                    check([[x['id'], x['state']] for x in s3['kits']] == [[x['id'], x['state']] for x in (before['kits'] if before else [])],
                          'A. save %d %s: Undo: the place holds what it held before' % (si, who), s3['kits'][:3])
                except app.Fail as e:
                    check(False, 'A. save %d %s: Undo: the place is written back as it was' % (si, who), (e.code, getattr(e, 'detail', '')))
            # one clothing id and a list of them (as six.mics.dev and Mic's lists give them)
            rows = NO.wardrobe_list(b, nth)
            mine = [x for x in rows if x.get('owned') and x.get('name') and x.get('slot') and not (x.get('story') or x.get('watch') or x.get('dropped'))]
            if mine:
                x = mine[si % len(mine)]
                it = one(b, '0x' + x['item'].upper(), 1 - nth)
                both = I.lookup(b, 1 - nth, x['item'])['ok']          # a piece that fits both (another tool gave it): the page's character first
                SPOT['piece'] += check(it and it['kind'] == 'piece' and it['who'] == (1 - nth if both else nth) and it['go'] == 'wardrobe' and it['also'] == 'wear'
                                       and it['code'] == '0x' + x['item'].upper() and not it['problem'],
                                       'A. save %d %s: one owned clothing id (%s) is a piece for %s even when the page shows %s, to the wardrobe or Wear now'
                                       % (si, who, x['item'], who, WHO[1 - nth]), it)
                # Wear now: the worn outfit holds it, Undo gives the worn outfit back
                try:
                    wb, rec = NO.apply(b, nth, pieces=[int(x['item'], 16)])
                    cur = OE.read(wb)['characters'][nth]['current']
                    ok = x['item'] in {k['id'] for k in cur['kits']}
                    ub = NO.undo(wb, rec)
                    SPOT['wear'] += check(ok and same_file(ub, b), 'A. save %d %s: Wear now (the Clothes page\'s writer): worn, and Undo gives the save back'
                                          % (si, who), (ok, cur['kits'][:3]))
                except money.SaveError as e:
                    print('  (save %d %s: %s cannot be worn now: %s)' % (si, who, x['item'], e))
                picked, slots = [], set()
                for y in mine:
                    if y['slot'] not in slots and len(picked) < 5:
                        picked.append(y)
                        slots.add(y['slot'])
                text = 'My street fit\n' + '\n'.join('0x%s · %s' % (y['item'].upper(), y['name']) for y in picked)
                it = one(b, text)
                ids = sorted(y['item'] for y in picked)
                got = sorted(k['item'] for k in (it.get('read') or {}).get('kits') or ()) if it else []
                SPOT['pieces'] += check(it and it['kind'] == 'pieces' and it['who'] == nth and it['n'] == len(picked) and it['go'] == 'outfits'
                                        and it['also'] == 'wear' and got == ids and it['name'] == 'My street fit' and it['code'].startswith('SG1-'),
                                        'A. save %d %s: a list of %d clothing ids is an outfit for %s, its name from the first line, as a code the outfit path takes'
                                        % (si, who, len(picked), who), it and (it['kind'], it['who'], it['n'], it['problem'], got))
        # cars: the car code, each part's code and the code of all parts
        if st:
            cars = [c for c in nv.my_cars(st) if c.get('k')][:2]
            for c in cars:
                try:
                    made = S.car_code(b, c['k'])
                except fl.FeatureError as e:
                    print('  (save %d: car %s has no code: %s)' % (si, c['k'], e))
                    continue
                for text in [made['code']] + ([made['short']] if made.get('short') else []):
                    it = one(b, text)
                    want = 'cars' if made.get('pickWhy') in (None, '') and S.read(made['code']).get('pick') else ''
                    check(it and it['kind'] == 'car' and it['go'] == want and it['code'] == S.read(made['code'])['code'] and (bool(it['problem']) == (not want)),
                          'A. save %d: a car code (%s, %s) is a car%s' % (si, c['k'], text[:4], ', to the Scooter Bros list' if want else ', with why it cannot go in'), it)
                try:
                    cp = R.car_parts(b, c['k'])
                except fl.FeatureError as e:
                    check(str(e) in ('share_no_parts', 'share_unsupported', 'share_unknown_model', 'share_no_record'),
                          'A. save %d: a car without parts of its own says why (%s)' % (si, e))
                    continue
                okp = all((one(b, x['code']) or {}).get('kind') == 'parts' and one(b, x['code'])['n'] == 1 for x in cp['parts'])
                whole = one(b, cp['code'])
                fit = P.fits(b, cp['code'])
                mine = next((x for x in fit['cars'] if x['k'] == c['k']), None)
                SPOT['parts'] += check(okp and cp['parts'] and whole['kind'] == 'parts' and whole['n'] == cp['n'] == len(cp['parts']) and whole['go'] == 'parts'
                                       and mine is not None and mine['same'] and not mine['left'],
                                       'A. save %d: car %s: each of its %d parts has a code of its own (one part each), the code of all of them puts every part back on it'
                                       % (si, c['k'], len(cp['parts'])), (okp, whole and whole['n'], mine and mine.get('left')))
            # the writer: a shared car onto the Scooter Bros list (one per save)
            for c in [c for c in nv.my_cars(st) if c.get('k')][2:12]:
                try:
                    r = S.read(S.car_code(b, c['k'])['code'])
                except fl.FeatureError:
                    continue
                if not r.get('pick'):
                    continue
                try:
                    nb, log = nv.add_phone_cars(b, [r['pick']])
                except money.SaveError:
                    continue
                was, now = nv.save_cars(b), nv.save_cars(nb)
                SPOT['car'] += check(len(now) == len(was) + 1 and log.get('added') == [r['id']],
                                     'A. save %d: a pasted car goes onto the Scooter Bros list (its writer and read-back), one car more' % si, log.get('added'))
                break
        # looks: a Characters card as our code, and a look from ids; Characters writes it; back gives the save byte for byte
        r0 = C.read(b)
        own = C.own(b, 0) if r0[0]['now'] == 'own' else None
        for k in range(2):
            l = LOOKS[(si * 2 + k) * 7 % len(LOOKS)]
            made = R.card_code(WHO[l['inv']], l['id'])
            it = one(b, '%s look: %s' % (l['name'], made['code']), 1 - l['inv'])
            check(it and it['kind'] == 'look' and it['who'] == l['inv'] and it['go'] == 'characters' and (it['read'] or {}).get('card') == l['id']
                  and not it['problem'], 'A. save %d: the card %s (%s) as a code is that very card, for %s' % (si, l['name'], l['id'], WHO[l['inv']]), it)
        if own is not None:
            l = next(x for x in LOOKS[(si * 5) % len(LOOKS):] + LOOKS if x['inv'] == 0 and x['seen'])
            it = one(b, R.card_code('lucia', l['id'])['code'])
            # 2.1.8: the copy the app keeps for this card (own_looks.with_copies): the JOH Hostess card takes the tattoo rows out,
            # so its copy keeps them too (characters.own tattoos=True), as the page's Prepare does for a pasted code
            mine = C.own(b, 0, tattoos=True) if l['id'] == C.HOSTESS else own
            try:
                out, log = money.patch(b, [{'src': 'characters', 'inv': 0, 'idx': 0, 'value': 0, 'newValue': 1, 'now': 'own', 'look': it['read']['card'],
                                            'clothes': bool(it['read']['dressed']), 'own': mine, 'here': True}], ROWS)
                now = C.read(out)[0]['now']
                back, blog = C.apply(out, [{'inv': 0, 'look': 'own', 'own': mine}])
                SPOT['look'] += check(now == l['id'] and same_file(back, b), 'A. save %d: the pasted card %s goes in through Characters (read back), and back gives the save byte for byte'
                                      % (si, l['name']), (now, blog[:1]))
            except money.SaveError as e:
                check(False, 'A. save %d: the pasted card %s goes in through Characters' % (si, l['name']), e)
        # a body code (the Body Editor reads it) in a Discord message with other codes, each in the text's order with its name
        o0 = next((s for s in oe['characters'][0]['slots'] if s['kits']), None)
        if o0 and si < 6:
            oc = S.outfit_code(b, 0, o0['slot'])['code']
            ax = R.card_code('lucia', LOOKS[0]['id'])['code']
            msg = 'Neo — Today at 6:26 PM\nBeach day: %s\nBODY: SGBODY1-9d40f390.0493f95d\nMy Mandy %s\nthanks!' % (oc, ax)
            got = R.detect(b, msg)['items']
            check([x['kind'] for x in got] == ['outfit', 'body', 'look'] and got[0]['name'] == 'Beach day' and got[2]['name'] == 'My Mandy',
                  'A. save %d: a Discord message with an outfit, a body and a look code: three cards, in its order, with their names' % si,
                  [(x['kind'], x['name']) for x in got])
    print('  written and read back: %s' % SPOT, flush=True)
    check(SPOT['outfit'] >= 5 and SPOT['car'] >= 3 and SPOT['look'] >= 3 and SPOT['wear'] >= 5 and SPOT['parts'] >= 5 and SPOT['pieces'] >= 10,
          'A. every writer took pasted things on several saves (outfits %(outfit)d, cars %(car)d, looks %(look)d, Wear now %(wear)d, parts %(parts)d, lists %(pieces)d)' % SPOT)

    # ============================================================================================================ B
    print('B. ids as players paste them', flush=True)
    f, b, st, sha = SAVES[0]
    it = one(b, 'gun: 0x%08X' % WEAPON['hash'])
    check(it['kind'] == 'item' and it['go'] == 'weapons' and it['problem'] == 'not_clothing' and it['detail'] == 'weapon', 'B. a weapon id is a weapon: the Weapons page', it)
    it = one(b, '0x%08X' % int(CAR['hash']))
    check(it['kind'] == 'item' and it['go'] == 'vehicles' and it['detail'] == 'vehicle', 'B. a car\'s id is a car: the Vehicles page', it)
    it = one(b, '0x%08X' % HAIR)
    check(it['kind'] == 'item' and it['go'] == 'styles' and it['detail'] == 'hair', 'B. a hairstyle id: the hair editor (Styles)', it)
    it = one(b, '0x' + TATTOO.upper())
    check(it['kind'] == 'item' and it['go'] == 'tattoos', 'B. a tattoo id: Tattoos', it)
    it = one(b, '0xDEAD1234')
    check(it['kind'] == 'unknown' and it['go'] == 'create' and it['problem'] == 'unknown_id', 'B. an id nobody knows: Create\'s ID box, which has Use anyway', it)
    it = one(b, '0xDEAD1234 0xDEAD5678 0xDEAD9ABC')
    check(it['kind'] == 'unknown' and it['problem'] == 'ids_none' and it['go'] == 'lookbuilder' and it['n'] == 3, 'B. a list nobody knows: Build from IDs (Use anyway there)', it)
    # 2.2.0: an NPC's own hash code or name in the game (engine/npc_code.py) is that person's card
    for text, who_, look in (('0xFDADEBBB', 1, 'dook'), ('cs_dook', 1, 'dook'), ('0xC2BDC94330BA6E27', 1, 'dook'), ('0x0036FEBB', 0, 'ped_0036febb'), ('npc.22=cs_vicki|look:1', 0, 'vicki')):
        it = one(b, text)
        check(it['kind'] == 'look' and it['who'] == who_ and it['go'] == 'characters' and (it['read'] or {}).get('card') == look and not it['problem'], 'B. the NPC code %s is the card of %s' % (text, look), it)
    # 2026-12-23 (review REVIEW1, codes-in): one piece id beside a model name keeps its piece card; the NPC's own number alone gives the card alone
    kinds = lambda t: [x['kind'] for x in R.detect(b, t)['items']]
    got = {t: kinds(t) for t in ('0x12510f45 from cs_mandy', 'is 0x12510f45 the shirt cs_mandy wears?', 'cs_mandy', '0xD7C0CDFF', '0x95460BFDB3907738', '0xFDADEBBB', '0x0036FEBB')}
    check([got[t] for t in got][:2] == [['look', 'piece']] * 2 and all(got[t] and set(got[t]) == {'look'} for t in list(got)[2:]), 'B. a piece id beside an NPC\'s name: the piece and the look; the NPC\'s own code: the look alone', got)
    whole = R.detect(b, 's_f_y_aa_dancernine1nine_00')
    got = whole['items']
    cards = [x for x in got if (x['read'] or {}).get('card') and not x['read'].get('crowd')]
    import crowd                                         # 2026-12-22: and every person players exported for it (engine/crowd.py)
    posted = [p['id'] for p in crowd.by_model('s_f_y_aa_dancernine1nine_00') if p['offer']]
    check(len(cards) == 8 and len({x['read']['card'] for x in cards}) == 8 and whole['n'] + whole['more'] == 8 + len(posted)
          and [x['read']['crowd'] for x in got if x['read'].get('crowd')] == posted[:len(got) - 8],
          'B. a crowd\'s code: all eight cards of it, then the people players exported for it', (len(got), whole['more'], len(posted)))
    check(one(b, '0xFDADEBBB', looks=False)['problem'] == 'looks_off', 'B. an NPC code with Characters off: told, never offered')
    check(one(b, 'cs_rafanavarro')['kind'] == 'bad', 'B. an NPC nobody has the face of: nothing to put in')
    for nth in (0, 1):
        x = next((y for y in NO.wardrobe_list(b, 1 - nth) if y.get('owned') and y.get('name') and y.get('slot')), None)
        if x:
            it = one(b, '0x' + x['item'], nth)
            check(it['who'] == 1 - nth, 'B. a piece of %s pasted while the page shows %s: it is told as %s\'s' % (WHO[1 - nth], WHO[nth], WHO[1 - nth]), it)
    for text, what in (('0x54C397B0', 'military belt'), ('0x960AC1F8', 'over-ear headphones'), ('0x975DF912', 'crewneck T-shirt')):
        it = one(b, text)
        check(it['kind'] == 'piece' and it['who'] in (0, 1), 'B. six.mics.dev\'s item id of the %s is a piece of clothing' % what, it)
    it = one(b, 'military belt: 0xE3EDF7CE')                # its base id: never a wardrobe row (Mic, 2026-12-03); the game has a record of this one, so it goes on by that (2026-12-26)
    check(it['kind'] == 'piece' and it['go'] == '' and it['also'] == 'wear' and it['read'].get('npc'), 'B. the base id six.mics.dev lists beside the colours: no wardrobe row, only "Wear now" by the game\'s record', it)
    src = open(os.path.join(HERE, 'test_npc_build.py'), encoding='utf-8').read()
    at = src.index("BELLA_TEXT = '''") + len("BELLA_TEXT = '''")
    bella = src[at:src.index("'''", at)]                # Mic's posted list (engine/test_npc_build.py)
    it = one(b, bella, 1)
    check(it['kind'] == 'look' and it['who'] == 0 and it['read']['card'] == 'bella' and it['go'] == 'characters',
          'B. Mic\'s posted list of Bella\'s ids is Bella\'s card, for Lucia', it)

    # ============================================================================================================ C
    print('C. XONPC1, our look code (AXNPC1 until 2.2.1)', flush=True)
    rt, bad, twins = list(LOOKS), [], []
    for l in rt:
        made = R.card_code(WHO[l['inv']], l['id'])
        d = R.npc_decode(made['code'])
        m = N.match(d['who'], {g: [tuple(x) for x in d['npc'][g]] for g in R.NPC_GROUPS})
        twin = m and m['id'] != l['id'] and N._plain(C._preset(l['inv'], m['id']), WHO[l['inv']]) == N._plain(C._preset(l['inv'], l['id']), WHO[l['inv']])
        if not (m and m['same'] and (m['id'] == l['id'] or twin) and d['who'] == WHO[l['inv']] and R.npc_decode(R.npc_encode(d['who'], d['npc'], d['dressed'])) == d):
            bad.append(l['id'])
        elif twin:
            twins.append((l['id'], m['id']))
    check(not bad, 'C. every Characters card (%d) goes round as its code and is that very card again (%d twins with the very same pieces: either one)'
          % (len(rt), len(twins)), bad[:8] or twins[:4])
    sample = [R.npc_decode(R.card_code(WHO[l['inv']], l['id'])['code']) for l in rt[::max(1, len(rt) // 40)]]
    sample.append({'who': 'jason', 'dressed': False, 'npc': {'name': 'Ünïcødé 名前 ' * 3, 'face': [['11223344', BASE], ['55667788', '12345678']], 'hair': [], 'body': [], 'outfit': []}})
    node = shutil.which('node')
    if node:
        job = {'make': [{'n': WHO.index(x['who']), 'npc': x['npc'], 'dressed': x['dressed']} for x in sample],
               'read': [R.npc_encode(x['who'], x['npc'], x['dressed']) for x in sample] + ['AX' + R.npc_encode(x['who'], x['npc'], x['dressed'])[2:] for x in sample] + ['XONPC1-0000', 'XONPC2-AAAA-BBBB']}
        js = os.path.join(tempfile.gettempdir(), 'axjs-%d.cjs' % os.getpid())
        open(js, 'w', encoding='utf-8').write(
            "const fs=require('fs'),vm=require('vm'),path=require('path');const ui=process.argv[2],I=JSON.parse(fs.readFileSync(0,'utf8'));"
            "const sb={console,setTimeout,clearTimeout,localStorage:{getItem:()=>null,setItem:()=>{}}};sb.window=sb;"
            "for(const f of ['look-builder-data.js','look-builder.js'])vm.runInNewContext(fs.readFileSync(path.join(ui,f),'utf8'),sb,{filename:f});"
            "const C=sb.LookBuilder.npcCode;process.stdout.write(JSON.stringify({made:I.make.map(x=>C.make(x.n,x.npc,x.dressed)),read:I.read.map(t=>C.read(t))}));")
        try:
            out = json.loads(subprocess.run([node, js, os.path.join(HERE, '..', 'ui')], input=json.dumps(job), capture_output=True, text=True,
                                            encoding='utf-8', timeout=120).stdout)
        finally:
            os.remove(js)
        check(out['made'] == job['read'][:len(sample)], 'C. the Look builder writes the same XONPC1 code as the engine for %d looks (one with a long name)' % len(sample),
              [(a, b_) for a, b_ in zip(out['made'], job['read']) if a != b_][:2])
        jsread = out['read'][:len(sample)]
        check(all(r.get('who') == WHO.index(x['who']) and r['npc']['face'] == x['npc']['face'] and r['npc']['outfit'] == x['npc']['outfit']
                  and r['npc']['name'] == R.npc_decode(R.npc_encode(x['who'], x['npc'], x['dressed']))['npc']['name'] for r, x in zip(jsread, sample)),
              'C. the Look builder reads the engine\'s codes into the same look', jsread[:1])
        check(out['read'][len(sample):2 * len(sample)] == jsread and all(c.startswith('XONPC1-') for c in out['made']), 'C. a code with the old head (AXNPC1) reads as before, a new one never has it')
        check(out['read'][-2].get('error') and out['read'][-1].get('error') and raised(R.npc_decode, 'XONPC1-0000') != 'none'
              and raised(R.npc_decode, 'XONPC2-AAAA-BBBB') == raised(R.npc_decode, 'AXNPC2-AAAA-BBBB') == 'share_version', 'C. both refuse a broken code and a later version')
    else:
        check(False, 'C. node is here to run the Look builder\'s own code')
    c1 = R.card_code('lucia', LOOKS[0]['id'] if LOOKS[0]['inv'] == 0 else next(x['id'] for x in LOOKS if x['inv'] == 0))['code']
    check(R.npc_decode(c1.lower())['npc'] == R.npc_decode(c1)['npc'] and R.npc_decode('My look: ' + c1 + ' <- try it')['npc'] == R.npc_decode(c1)['npc'],
          'C. small letters read the same, and so does the code inside a chat line')
    check(c1.startswith('XONPC1-') and R.npc_decode('AX' + c1[2:]) == R.npc_decode(c1) == R.npc_decode('X0' + c1[2:]), 'C. the engine reads the old head (AXNPC1) and a zero for the O too')
    check(raised(R.card_code, 'lucia', 'nobody') == 'not_in_catalog' and raised(R.card_code, 'mandy', 'mandy') == 'bad_request'
          and raised(R.card_code, 'jason', 'mandy') == 'not_in_catalog', 'C. no code for a card that is not there, or not for that character')

    # ============================================================================================================ D
    print('D. refusals', flush=True)
    f, b, st, sha = SAVES[0]
    oe = OE.read(b)
    s0 = next(s for c in oe['characters'] for s in c['slots'] if s['kits'])
    nth0 = next(n for n in (0, 1) if s0 in oe['characters'][n]['slots'])
    oc = S.outfit_code(b, nth0, s0['slot'])['code']
    car = next((S.car_code(b, c['k'])['code'] for c in nv.my_cars(SAVES[0][2]) if c.get('k')), None) if SAVES[0][2] else None
    ax = R.card_code('lucia', next(x['id'] for x in LOOKS if x['inv'] == 0))['code']
    check(raised(R.detect, b, '') == 'share_empty' and raised(R.detect, b, None) == 'share_empty' and raised(R.detect, b, '   \n') == 'share_empty',
          'D. nothing pasted: share_empty')
    check(raised(R.detect, b, 'x' * 32001) == 'share_too_long', 'D. more than 32,000 characters: share_too_long')
    for text, why, name in ((oc[:len(oc) // 2], ('share_checksum', 'share_bad_code'), 'half an outfit code'),
                            (oc[:-3] + ('A' if oc[-3] != 'A' else 'B') + oc[-2:], ('share_checksum', 'share_bad_code'), 'an outfit code with a typo'),
                            (ax[:-2] + ('Z' if ax[-2] != 'Z' else 'Y') + ax[-1], ('share_checksum',), 'our look code with a typo'),
                            ('AXNPC9-ABCD-EFGH', ('share_version',), 'a look code of a later version'), ('XONPC9-ABCD-EFGH', ('share_version',), 'the same with its new head'),
                            ('<img src=x onerror=alert(1)> hello', ('share_not_code',), 'hostile text'),
                            ('hey, what is up?', ('share_not_code',), 'a chat line')):
        it = one(b, text)
        check(it['kind'] == 'bad' and it['problem'] in why and not it['go'], 'D. %s: refused with a clear reason (%s)' % (name, it['problem']), it)
    if car:
        it = one(b, car[:-4] + ('A' if car[-4] != 'A' else 'B') + car[-3:])
        check(it['kind'] == 'bad' and it['problem'] in ('share_checksum', 'share_bad_code'), 'D. a car code with a typo: refused (%s)' % it['problem'], it)
    off = one(b, ax, None, False)
    check(off['kind'] == 'look' and off['problem'] == 'looks_off' and not off['go'], 'D. with Characters off a look is told, never offered', off)
    errs = {}
    for k in range(300):
        base = RND.choice([x for x in (oc, car, ax, '0x54C397B0 0x6B6E1203', 'SGBODY1-9d40f390') if x])
        t = list(base)
        for _ in range(RND.randint(1, 4)):
            i = RND.randrange(len(t))
            t[i] = RND.choice('0123456789ABCDEFabcdef-_ \n<>&"\'xXSGVPN')
        try:
            r = R.detect(b, ''.join(t))
            ok = all(isinstance(x['kind'], str) and isinstance(x['problem'], str) for x in r['items'])
            errs['ok' if ok else 'shape'] = errs.get('ok' if ok else 'shape', 0) + 1
        except fl.FeatureError as e:
            errs[str(e)] = errs.get(str(e), 0) + 1
        except Exception as e:                           # noqa: BLE001 - what is tested
            errs['EXC ' + type(e).__name__] = errs.get('EXC ' + type(e).__name__, 0) + 1
    check(not any(k.startswith('EXC') or k == 'shape' for k in errs), 'D. 300 random changes of real codes: an answer or a clear refusal, never a traceback', errs)

    # ============================================================================================================ E
    print('E. nothing written, time, the routes', flush=True)
    check(all(hashlib.sha256(open(f, 'rb').read()).hexdigest() == sha for f, b, st, sha in SAVES), 'E. no save file on this PC changed')
    long = ('lol ' * 3000 + '\n' + oc + '\n') * 2
    t = time.time()
    R.detect(b, long[:32000])
    check(time.time() - t < 5, 'E. a 32,000 character message is read in under 5 seconds (%.2f s)' % (time.time() - t))
    p = os.path.join(tmp, 'route.dat')
    open(p, 'wb').write(b)
    app._find_slot = lambda n: {'base': p} if n == 'ANY-test' else None
    via = app.share_detect('ANY-test', oc, 1)
    check(via['items'][0]['kind'] == 'outfit' and via['items'][0]['code'] == S.read(oc)['code'], 'E. /api/share_detect answers as detect()', via['items'][:1])
    check(raised(app.share_detect, 'NO-SUCH', oc) == 'bad_slot', 'E. a save that is not there: bad_slot')
    via = app.share_detect('', '0x54C397B0')
    check(via['items'][0]['kind'] == 'unknown' and via['items'][0]['go'] == 'create', 'E. no save given: an id is not looked up, Create checks it')
    try:
        cc = app.share_card_code('lucia', next(x['id'] for x in LOOKS if x['inv'] == 0))
        check(cc['code'].startswith('XONPC1-'), 'E. /api/share_card_code gives our look code')
        dr = [app.share_card_code('lucia', x['id']) for x in LOOKS if x['inv'] == 0][:40]      # 2026-12-24 each piece comes with its state (its colour)
        want = [[[k, s] for g in ('face', 'hair', 'body', 'outfit') for k, s in __import__('share_route').npc_decode(d['code'])['npc'][g]] for d in dr]
        check(any(x['dressed'] for x in dr) and all([[p['id'], p['state']] for p in d['pieces']] == w for d, w in zip(dr, want)), 'E. /api/share_card_code: each piece with the state the code holds')
    except app.Fail as e:
        check(e.code == 'bad_request', 'E. /api/share_card_code: off where Characters is off', e.code)
    k0 = next((c['k'] for c in nv.my_cars(SAVES[0][2]) if c.get('k')), None) if SAVES[0][2] else None
    if k0:
        try:
            cp = app.share_car_parts('ANY-test', k0)
            check(cp['parts'] and cp['code'].startswith('XOPARTS1-') and all(x['code'].startswith('XOPARTS1-') for x in cp['parts']), 'E. /api/share_car_parts: our code of the whole and one for each part')
        except app.Fail as e:
            check(e.code in ('share_no_parts', 'share_unsupported'), 'E. /api/share_car_parts: a car without parts of its own says why', e.code)
    check(raised(app.share_car_parts, 'ANY-test', None, 5) != 'none', 'E. /api/share_car_parts: a pick that is no text is refused')
    # 2026-12-23: one id of NPC clothes: read 'npc' (the page offers "Wear it now", not "Add to wardrobe", whose row would draw nothing);
    # one id of an animal's piece of the game: named, and the reason it can't go on (never 'unknown' with Use anyway)
    import npcwear as NW
    import animals_data as AD
    for nth in (0, 1):
        npk = [k for k, x in sorted(NW.PIECES.items()) if x.get('body') == R.WHO[nth]][:6]
        got = [R._one_id(b, k, nth) for k in npk]
        check(all(x['kind'] != 'piece' or x['who'] != nth or (x.get('read') or {}).get('npc') is True for x in got) and any((x.get('read') or {}).get('npc') for x in got),
              'E. an id of NPC clothes is read as an NPC piece (read.npc)', [(x['kind'], (x.get('read') or {}).get('npc')) for x in got])
    shop = one(b, '0x' + next(k for k in ('00da247c', '002530c0') if k not in NW.PIECES).upper(), 0)
    check(shop and not (shop.get('read') or {}).get('npc'), 'E. a shop piece is no NPC piece', shop and shop.get('read'))
    import npc_ids
    every = [npc_ids.piece(w, k) for _, _, _, cs in AD.XENO_PARTS for k in cs for w in R.WHO]
    import allparts as AP
    known = lambda k: (AP.known(k) or {}).get('how') == 'g'                                   # noqa: E731  (517 of them have the game's record since 2.4: Custom Build's own cards)
    check(len(every) == 2480 and all((x['why'] == 'animal' and x['name'] and 'anyway' not in x or known(x['id'])) and not x['ok'] for x in every),
          'E. all 1,240 animal codes: named as an animal piece, or a card of Custom Build', [x for x in every if x['why'] != 'animal' and not known(x['id'])][:2])
    # 2026-12-26 (one of five codes, most of them from our own cards, was "Unknown ID, we have never seen this ID" in this window): what the readers of a save do not know, Custom Build's
    # reader is asked for: one card with "Wear now". An animal's piece that Custom Build has on its shelf goes on there; any other says why it can't
    import allparts_data as APD
    import random as _random
    has = lambda k: (AP.known(k) or {}).get('how') in ('g', 'c')                              # noqa: E731
    wears = lambda x, k: bool(x) and (x['kind'], x['go'], x['also'], x['problem'], (x.get('read') or {}).get('npc'), x['code']) == ('piece', '', 'wear', '', True, '0x' + k.upper())   # noqa: E731
    ani = [(cs[0], one(b, '0x' + cs[0].upper(), 0)) for _, _, _, cs in AD.XENO_PARTS[::60]]
    check(all(x and x['name'] and (wears(x, k) if has(k) else x['kind'] == 'item' and x['problem'] == 'animal' and x['go'] == '') for k, x in ani),
          'E. an animal piece: one Custom Build has goes on there, any other is named and says why it can\'t go on', [(k, has(k), (x or {}).get('kind')) for k, x in ani][:5])
    x = one(b, '0x6EDEF450', 0)
    check(wears(x, '6edef450') and x['who'] == 1 and x['name'] == 'Iced cartoon chain', 'E. a chain only the big list has: a piece card with "Wear now", for Jason', x)
    x, y = one(b, '1860105296', 0), one(b, '0xDCCCC1B4 \u00b7 0xCF0F312F', 0)
    check(wears(x, '6edef450') and wears(y, 'dcccc1b4') and y['read']['state'] == 'cf0f312f', 'E. the same as a plain number; a code with its state keeps it', (x, y))
    x = one(b, '0x65AF7810 0x6EDEF450', 1)
    check(x and (x['kind'], x['n'], x['go'], x['problem']) == ('whole', 2, 'lookbuilder', '') and x['code'] == '0x65AF7810\n0x6EDEF450' and x['read']['kinds']['wear'] == 2 and not x['read']['left'],
          'E. two pieces, one of them only Custom Build knows: both in one card (one was left out without a word)', x)
    x = one(b, '0x12345678 0x6EDEF450', 1)
    check(x and x['kind'] == 'whole' and x['n'] == 1 and x['read']['left'] == ['0x12345678'], 'E. what nobody knows is named', x)
    x = one(b, '0x12345678', 0)
    check(x and x['kind'] == 'unknown' and x['go'] == 'create' and x['problem'] == 'unknown_id', 'E. an id nobody knows stays unknown (Create your outfit)', x)
    pick = _random.Random(2612).sample(sorted({'%08x' % c[8][i] for c in APD.CARDS if not c[5] & 1 for i in range(0, len(c[8]), 6)}), 80)
    got = [(k, one(b, '0x' + k.upper(), 0)) for k in pick]
    check(all(x and x['kind'] == 'piece' and x['also'] == 'wear' and not x['problem'] for k, x in got), 'E. 80 random pieces of the big list: every one a card with "Wear now"',
          [(k, (x or {}).get('kind'), (x or {}).get('problem')) for k, x in got if not x or x['kind'] != 'piece' or x['problem']][:5])
finally:
    app._find_slot, app.log = real_find, real_log
    shutil.rmtree(tmp, ignore_errors=True)

print('\n%d passed, %d failed (%.0f s)' % (passed, failed, time.time() - T0))
sys.exit(1 if failed else 0)
