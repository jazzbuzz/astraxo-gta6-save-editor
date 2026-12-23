# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these lines and every other credit in this file.
"""2.1.4 Trial: "Use anyway" for IDs nobody knows, in Add clothing by item ID (engine/item_id.py) and in Build from IDs
(engine/npc_ids.py, the look 'npc' of characters.py). The owner (through the lead, 2026-12-18): "say like never seen, but use anyways
... you can confirm". Also the 2.1.4 lists of both (Save Garage 1.64.0's data, the game's item database, NotHGM's hash database).

Runs on about 20 decrypted saves of this PC (Clothes: as engine/test_item_id.py finds them; Looks: as engine/test_npc_build.py finds
them: Lucia and Jason with their own look). Every save is read into memory only; the app's slot lookup gets a scratch copy in a
temporary folder, deleted at the end. Nothing is written to any save file, nothing is sent, no PS5 is contacted.
  A. Clothes. An id no list knows: unknown_id, 'never', 'anyway' and the character's wardrobe places (Create's cards' places). At a
     place picked from those (item_id.anyway, and the route with 'place'): a piece answer (ok, Allow, never seen, that place). In an
     outfit with the character's own clothes and the outfit's Allow (the page's way: one piece a place): the Outfit editor's check
     passes, Prepare's write (app._oe_write) reads back with exactly those pieces in that place and the other places as they were,
     Save Doctor finds nothing new; Undo: the place written back as it was gives its pieces back, and the save given was not changed.
     Refused: a place that is none of the character's, a weapon, a car, hair, a tattoo (not_clothing), 0 and a wrong length, the other
     character's card (other_body), the template ids of other characters' outfits (no Use anyway), and the route with a bad place.
  B. Looks. An id no table places: 'unknown', 'never' and the parts it may be; with a part picked (read(..., anyway)): it goes in as
     that part, in that part's group. Written the editor's way (Prepare's money.patch with the Characters row and the kept copy): every
     record with a face holds it (a face part); as clothes it is left out (2.1.17: no drawing record, it cannot show); the same again changes nothing; the readers read the
     save and Save Doctor finds the same; Undo ("back" with the kept copy) gives the save back byte for byte. Refused: a part not
     offered for it, a state, a pick for a piece that is known, nine picks, a weapon id (item), a piece of the other character (other),
     the parts of a piece whose role our tables know as another part, and Use anyway while another look is on and no copy is kept.
  C. The lists of 2.1.4: every garment of the game's item database and of Save Garage 1.64.0's other characters' pieces is known
     to Add clothing by item ID, the cosmetics are no clothing, no template id is known, and the hash database names what it names.
python -I engine/test_use_anyway.py
"""
import copy
import glob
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
T0 = time.time()


def check(ok, name, info=''):
    global passed, failed
    if ok:
        passed += 1
        print('PASS', name)
    else:
        failed += 1
        print('FAIL', name, str(info)[:600])
    return bool(ok)


def outfit_saves(limit):
    """engine/test_outfit_studio.py's own finder, taken from its source (that file runs its tests when it is imported)."""
    src = Path(HERE, 'test_outfit_studio.py').read_text('utf-8')
    ns = {'os': os, 'hashlib': hashlib, 'Path': Path}
    exec(src[src.index('def saves(limit):'):src.index('t0 = time.time()')], ns)
    return ns['saves'](limit)


import app  # noqa: E402
import characters as C  # noqa: E402
import item_id as I  # noqa: E402
import money  # noqa: E402
import npc_ids as N  # noqa: E402
import outfit_builder as B  # noqa: E402
import play_as as PA  # noqa: E402
import save_doctor  # noqa: E402
import hashdb_save as HDB  # noqa: E402
from sgx import gamewardrobeitems as GW  # noqa: E402
from sgx import hairdata, items, tattoodata  # noqa: E402
from sgx import outfiteditor as OE  # noqa: E402
from sgx164 import charlooks as CL  # noqa: E402
from sgx163 import npcpiecedata as NPD  # noqa: E402

WHO, GENERIC, BASE = ('lucia', 'jason'), 'cbe62f7c', I.BASE
WEAPON = next(w for w in I._json('neon', 'weapons.json')['weapons'] if isinstance(w.get('hash'), int))
CAR = next(m for m in I._json('neon', 'vehicles.json')['models'] if m['id'] == 'akane')
HAIR = sorted(hairdata.STYLES)[0]
TATTOO = sorted(tattoodata.TATTOOS)[0]
TEMPLATES = ('d7c598c2', 'e3edf7ce')                    # the military belt's base and template ids (Mic, 2026-12-03: never written)
ROWS = {'characters': True}                              # the policy with the Characters rows (as test_npc_build.py)


def made_up(k):
    """An id no list here knows (unknown_id for both characters), the k-th one from a fixed start."""
    g = 0xdead0000 + k * 7919
    while I.known(g) or I.not_clothing(g) or (I.npcindex is not None and I.npcindex.is_npc(g)) or N.piece('lucia', '%08x' % g).get('why') != 'unknown':
        g += 1
    return '%08x' % g


def new_finds(before, after):
    """Save Doctor's findings after a write that it did not have before (engine/test_item_id.py's rule: fewer is no new one)."""
    was = [(x.get('kind'), x.get('id')) for x in before['problems']]
    return [k for k in ((x.get('kind'), x.get('id')) for x in after['problems']) if k not in was]


# ======================================================================================================================== C
gw = {int(x, 16) for x in GW.GAME_ITEMS}
garments = {g for g in gw if (GW.NOT_OFFERED.get('%08x' % g) or (None, 'garment'))[1] == 'garment'}
cosmetics = gw - garments
check(len(gw) == 6311 and all(I.known(g) for g in garments), 'C. every garment of the game\'s item database (%d) is known to the item ID box' % len(garments))
check(all(I.not_clothing(g) for g in cosmetics if not I.known(g)), 'C. its cosmetics (%d) are no clothing (make-up, hair, tattoos ...)' % len(cosmetics))
check(len(NPD.PIECES) == 5700 and all(I.known(int(h, 16)) for h in NPD.PIECES), 'C. every piece of Save Garage 1.64.0\'s list of other characters\' pieces (5,700) is known')
check(not any(I.known(int(t, 16)) for t in TEMPLATES), 'C. the template and base ids are known to no list')
named = {h: v for h, v in HDB.ITEMS.items() if v[1] in I.OK_GRADES}
check(len(HDB.ITEMS) == 5815 and all(I.hashdb(int(h, 16)) == (v[0], v[2]) for h, v in named.items()), 'C. the hash database\'s 5,815 named ids give their name and the game\'s text')
check(I.hashdb_kind('weaponmod_x') == 'weapon' and I.hashdb_kind('vehiclemod_x') == 'vehicle' and I.hashdb_kind('groom_s01_hairbob') == 'hair'
      and I.hashdb_kind('cosmetic_s01_tattoo_arm') == 'tattoo' and I.hashdb_kind('garment_s01_x') is None and I.hashdb_kind('tool_crowbar') == 'item',
      'C. what the hash database\'s names say an item is')
wrong = [h for h, (name, g, _l) in HDB.ITEMS.items() if g in I.OK_GRADES and I.hashdb_kind(name) in ('weapon', 'vehicle', 'phone') and not I.not_clothing(int(h, 16))]
check(not wrong, 'C. every weapon, car and phone item the hash database names is no clothing for the item ID box', wrong[:5])
for who in WHO:
    bad = [h for h, (name, g, _l) in HDB.ITEMS.items() if g in I.OK_GRADES and I.hashdb_kind(name) in ('weapon', 'vehicle', 'phone')
           and N.piece(who, h).get('ok')]
    check(not bad, 'C. %s: no weapon, car or phone item of the hash database goes into a look' % who, bad[:5])

# ======================================================================================================================== A
pool = outfit_saves(200)
sample = []
for b in pool:
    try:
        money._load(b)
        if any(c['problem'] for c in OE.read(b)['characters']):
            continue
    except Exception:                                    # noqa: BLE001 - a save the readers can't read is not one to test with
        continue
    sample.append(b)
    if len(sample) >= 20:
        break
check(len(sample) >= 15, 'A. about 20 saves of this PC to test with', len(sample))
tmp = tempfile.mkdtemp(prefix='anyway-test-')
real_find, real_log = app._find_slot, app.log
wrote = refusals = 0
try:
    app.log = lambda m: None
    for si, b in enumerate(sample):
        p = os.path.join(tmp, 'save%d.dat' % si)
        open(p, 'wb').write(b)
        h0 = hashlib.sha1(b).hexdigest()
        app._find_slot = lambda n, p=p: {'base': p} if n == 'ANY-test' else None
        doc0 = save_doctor.scan(b)
        for nth in (0, 1):
            who, other = WHO[nth], WHO[1 - nth]
            d = B.studio(b, nth)
            places = I.places(nth)
            mine = next(((t, v) for t in d['tiles'] for v in t['v'] if v.get('owned') and not v.get('why') and t.get('slot')), None)
            listed = [o for o in d['outfits'] if o['listed'] and not o['lock']]
            busy = lambda o: bool(o['kits']) or o['label'] == GENERIC or (o['label'] == '00000000' and bool(o['flag']))
            room = sum(map(busy, d['outfits'])) < sum(o['listed'] for o in d['outfits'])
            free = next((o for o in listed if o['empty'] and not busy(o)), None) if room else None
            free = free or next((o for o in listed if busy(o)), None)
            u = made_up(si * 2 + nth)
            r = I.lookup(b, nth, '0x' + u.upper())
            check(not r['ok'] and r['why'] == 'unknown_id' and r.get('never') is True and r.get('anyway') is True and r.get('places') == places
                  and len(places) >= 20 and all(len(x['slot']) == 8 and x['place'] for x in places),
                  'A. save %d %s: an id nobody knows (%s): never seen, Use anyway with %s\'s %d wardrobe places' % (si, who, u, who, len(places)), r)
            if mine is None or free is None:
                print('  (save %d %s: no own piece or no outfit place to try)' % (si, who))
                continue
            t, v = mine
            at = next(x for x in places if x['slot'] != t['slot'])     # another place than the own piece's (one piece a place)
            a = I.anyway(b, nth, u, at['slot'])
            ok = check(a['ok'] and a['allow'] is True and a['seen'] is False and a['never'] is True and a['chosen'] is True and a['slot'] == at['slot']
                       and a['place'] == at['place'] and a['state'] == BASE and a['made'] == who and a['why'] == 'unverified_garment',
                       'A. save %d %s: at a place picked (%s) it is a piece: Allow, never seen, that place' % (si, who, at['place']), a)
            via = app.outfit_item_id('ANY-test', nth, '0x' + u, at['slot'].upper())
            check({k: via[k] for k in ('ok', 'slot', 'allow', 'never')} == {k: a[k] for k in ('ok', 'slot', 'allow', 'never')},
                  'A. save %d %s: the route with the place answers the same' % (si, who), via)
            if not ok:
                continue
            kits = [[v['id'], v['state']], [a['id'], a['state']]]
            before = next(s for s in OE.read(b)['characters'][nth]['slots'] if s['slot'] == free['slot'])
            allow = {who: {'slots': {free['slot']: {'kits': kits, 'label': GENERIC, 'allowUnwritten': True}}}}
            c2 = app.outfit_editor_check('ANY-test', copy.deepcopy(allow), True)
            if not check(c2.get('refused') is None, 'A. save %d %s: with Allow and %s\'s own %s the Outfit editor\'s check passes' % (si, who, who, t['name']), c2):
                continue
            try:
                nb, _log = app._oe_write(b, copy.deepcopy(allow), b)
            except app.Fail as e:
                check(False, 'A. save %d %s: Prepare\'s write takes it' % (si, who), (e.code, getattr(e, 'detail', '')))
                continue
            r2 = OE.read(nb)['characters'][nth]['slots']
            s2 = next(s for s in r2 if s['slot'] == free['slot'])
            others = [s for s in r2 if s['slot'] != free['slot']] == [s for s in OE.read(b)['characters'][nth]['slots'] if s['slot'] != free['slot']]
            dr = save_doctor.scan(nb)
            money._load(nb)
            wrote += check([[k['id'], k['state']] for k in s2['kits']] == kits and others and dr['ok'] and not new_finds(doc0, dr),
                           'A. save %d %s: written with Allow, read back exactly in that place, the other places as they were, Save Doctor finds nothing new'
                           % (si, who), (new_finds(doc0, dr), s2['kits']))
            # Undo: the place written back as it was (an emptied place: emptied again)
            back = {who: {'slots': {free['slot']: ({'kits': [[k['id'], k['state']] for k in before['kits']], 'flag': before['flag'],
                                                      'label': before['label'] if before['label'] != '00000000' else GENERIC, 'allowUnwritten': True}
                                                     if before['kits'] else None)}}}
            try:
                ub, _ = app._oe_write(nb, copy.deepcopy(back), nb)
                s3 = next(s for s in OE.read(ub)['characters'][nth]['slots'] if s['slot'] == free['slot'])
                check([[k['id'], k['state']] for k in s3['kits']] == [[k['id'], k['state']] for k in before['kits']] and hashlib.sha1(b).hexdigest() == h0,
                      'A. save %d %s: Undo: the place written back holds what it held, and the save given is unchanged' % (si, who))
            except app.Fail as e:
                check(hashlib.sha1(b).hexdigest() == h0, 'A. save %d %s: Undo: the save given is unchanged (the place was not written back: %s)' % (si, who, e.code))
            # refusals
            if si % 4 == 0:
                hard = {'%08x' % WEAPON['hash']: 'not_clothing', '%08x' % int(CAR['hash']): 'not_clothing', '%08x' % HAIR: 'not_clothing', TATTOO: 'not_clothing',
                        TEMPLATES[0]: 'unknown_id', TEMPLATES[1]: 'unknown_id'}
                got = {h: I.anyway(b, nth, h, at['slot']) for h in hard}
                bad = {h: (x['ok'], x['why']) for h, x in got.items() if x['ok'] or x['why'] != hard[h]}
                check(not bad and not any(I.lookup(b, nth, h).get('anyway') for h in hard),
                      'A. save %d %s: Use anyway refused for a weapon, a car, hair, a tattoo and the two template ids' % (si, who), bad)
                bad_place = I.anyway(b, nth, u, 'a1205245')
                check(not bad_place['ok'] and bad_place['why'] == 'bad_place', 'A. save %d %s: a place that is none of %s\'s is refused' % (si, who, who), bad_place)
                theirs = next(x['id'] for tt in B.studio(b, 1 - nth)['tiles'] for x in tt['v'] if x['id'] not in {y['id'] for t2 in d['tiles'] for y in t2['v']})
                o = I.anyway(b, nth, theirs, at['slot'])
                check(not o['ok'] and o['why'] == 'other_body', 'A. save %d %s: %s\'s card stays refused (other_body)' % (si, who, other), o)
                for text, why in (('0x00000000', 'id_zero'), ('dead', 'id_format'), ('deadbeef00', 'id_format'), ('', 'id_empty')):
                    x = I.anyway(b, nth, text, at['slot'])
                    check(not x['ok'] and x['why'] == why, 'A. save %d %s: %r refused (%s)' % (si, who, text, why), x)
                try:
                    app.outfit_item_id('ANY-test', nth, '0x' + u, 'nothex!!')
                    check(False, 'A. the route refuses a place that is no hex id')
                except app.Fail as e:
                    check(e.code == 'bad_request', 'A. save %d %s: the route refuses a place that is no hex id' % (si, who), e.code)
                refusals += 1
        check(hashlib.sha1(open(p, 'rb').read()).hexdigest() == h0, 'A. save %d: its scratch file is unchanged' % si)
finally:
    app._find_slot, app.log = real_find, real_log
    shutil.rmtree(tmp, ignore_errors=True)
check(wrote >= 20 and refusals >= 4, 'A. written and read back %d times, refusals on %d saves' % (wrote, refusals))


# ======================================================================================================================== B
def look_saves(most=20):
    """The newest real saves of this PC whose Lucia and Jason have their own look (engine/test_npc_build.py's rule)."""
    home = Path.home()
    found = glob.glob(str(home / 'GTA6SaveEditor' / 'consoles' / '*' / 'sessions' / '*' / 'dec' / 'sdimg_SAVEDATASARC*' / 'SARC*'))
    found += glob.glob(str(home / 'Documents' / 'GTA VI Saves' / '*' / '*' / 'SARC*'))
    found = [f for f in found if '.secrets' not in f and os.path.basename(f).lower() != 'config.json' and os.path.isfile(f)]
    seen, out = set(), []
    for f in sorted(found, key=os.path.getmtime, reverse=True):
        b = Path(f).read_bytes()
        h = hashlib.sha256(b).digest()
        if h in seen:
            continue
        seen.add(h)
        try:
            r = C.read(b)
        except Exception:                                # noqa: BLE001 - not a save the editor reads
            continue
        if len(r) == 2 and not any(x['problem'] for x in r) and r[0]['now'] == 'own' and r[1]['now'] == 'own':
            out.append(f)
        if len(out) >= most:
            break
    return out


def same_file(x, b):
    if x == b:
        return True
    ents, secs, gaps, head, tail = money._load(b)
    return x == money._rebuild(head, [list(e) for e in ents], secs, gaps, tail)


def doctor(b):
    d = save_doctor.scan(b)
    return d['ok'], d['score'], [f.get('id') for f in d['problems']]


def card(inv, look):
    p = C._preset(inv, look)
    return {g: [list(x) for x in p[g]] for g in CL.GROUPS}


u1, u2 = made_up(101), made_up(102)
x = N.piece('lucia', u1)
check(x['why'] == 'unknown' and x['never'] is True and set(x['anyway']) == set(N.ANYWAY) and not x['ok'], 'B. an id nobody knows: never seen, every part offered', x)
text = ' '.join(k for g in CL.GROUPS for k, _ in card(0, 'bella')[g]) + ' ' + u1 + ' ' + u2
rd = N.read('lucia', text, {u1: 'brows', u2: 'garment'})
p1 = next(y for y in rd['pieces'] if y['id'] == u1)
p2 = next(y for y in rd['pieces'] if y['id'] == u2)
check(p1['ok'] and p1['used'] == 'brows' and p1['cat'] == 'face' and p2['ok'] and p2['used'] == 'garment' and p2['cat'] == 'clothes'
      and [u1, BASE] in rd['npc']['face'] and [u2, BASE] in rd['npc']['outfit'] and rd['npc'].get('anyway') == {u1: 'brows', u2: 'garment'} and not rd['problems'],
      'B. with a part picked each goes in as that part, in its group (brows: face, clothes: the outfit)', (p1, p2, rd['problems']))
check(N.read('lucia', text)['npc'].get('anyway') is None and not next(y for y in N.read('lucia', text)['pieces'] if y['id'] == u1)['ok'],
      'B. without a pick it stays out')
# refusals of the reading and of custom()
known_kit = next(k for k, _ in card(0, 'bella')['face'])
eyes_kit = next((k for k in CL.ROLES if CL.ROLES[k] == 'eyes' and N.piece('lucia', k).get('why') == 'unknown' and N.piece('lucia', k).get('anyway') == ['eyes']), None)
npc0 = dict(rd['npc'], name='Anyway')
for bad_npc, name in ((dict(npc0, anyway={u1: 'brows', u2: 'brows'}), 'a part that does not go where the piece is'),
                      (dict(npc0, anyway={u1: 'wings', u2: 'garment'}), 'a part that is none'),
                      (dict(npc0, anyway={u1: 'brows', u2: 'garment', known_kit: 'head'}), 'a pick for a piece that is known'),
                      (dict(npc0, anyway={**{made_up(200 + k): 'brows' for k in range(9)}}), 'nine picks'),
                      (dict(npc0, face=[x if x[0] != u1 else [u1, 'ed8cf9c6'] for x in npc0['face']]), 'a state')):
    try:
        N.custom('lucia', bad_npc)
        check(False, 'B. refused: %s' % name)
    except N.NpcError as e:
        check(True, 'B. refused: %s (%s)' % (name, e.code))
if eyes_kit:
    q = N.piece('lucia', eyes_kit)
    check(q['anyway'] == ['eyes'] and not N.read('lucia', text + ' ' + eyes_kit, {eyes_kit: 'brows'})['npc'].get('anyway', {}).get(eyes_kit),
          'B. a piece whose role our tables know (eyes) can only be used as that part, never as another', q)
w = '%08x' % WEAPON['hash']
check(N.piece('lucia', w)['why'] == 'item' and not N.piece('lucia', w).get('anyway'), 'B. a weapon id is no piece of a look: no Use anyway')
jas = next(k for k, _ in card(1, 'cal')['face'] if C._role('jason', k) == 'head')
check(N.piece('lucia', jas)['why'] == 'other' and not N.piece('lucia', jas).get('anyway'), 'B. a piece of Jason\'s is not offered to Lucia')
written = backs = 0
for k, path in enumerate(look_saves(20)):
    b = Path(path).read_bytes()
    name = '%s/%s' % (Path(path).parent.name[-14:], Path(path).name)
    own = C.own(b, 0)
    if own is None:
        continue
    npc = dict(rd['npc'], name='Anyway %d' % k)
    try:
        out, log = money.patch(b, [{'src': 'characters', 'inv': 0, 'idx': 0, 'value': 0, 'newValue': 1, 'now': 'own', 'look': 'npc', 'clothes': True,
                                    'npc': npc, 'own': own, 'here': True}], ROWS)
    except money.SaveError as e:
        check(False, 'B. %s: the look with two never-seen pieces goes in' % name, e)
        continue
    s = C._state(C._section(out), 0)
    # 2026-12-22: since 2.1.17 (characters.py LOOK CLOTHES THAT SHOW) a look built from ids puts on only the clothes that have a
    # drawing record; a never-seen garment has none, so it is left out (in no record: her own piece stays) and the log says no
    # clothes went on. Before, this check wanted u2 in the outfit worn, which 2.1.17 stopped on purpose (it showed as something else)
    holds = s['faces'] and all(u1 in {x for x, _ in s['kits'][r]} for r in s['faces']) and not any(u2 in {x for x, _ in v} for v in s['kits'].values())
    again = C.apply(out, [{'inv': 0, 'look': 'npc', 'npc': npc, 'clothes': True, 'own': own}]) == (out, [])
    written += check(holds and again and log and log[0].get('npc') and log[0].get('clothes') is False,
                     'B. %s: every record with a face holds the brows; the never-seen garment, which cannot show, is left out (2.1.17); again changes nothing' % name, (holds, again, log and log[0].get('clothes')))
    if k < 8:
        check(doctor(out) == doctor(b) and C.read(out)[1] == C.read(b)[1], 'B. %s: Save Doctor finds the same, Jason reads as before' % name, (doctor(b), doctor(out)))
    back, blog = C.apply(out, [{'inv': 0, 'look': 'own', 'own': own}])
    backs += check(same_file(back, b) and blog and blog[0].get('back') == 'copy', 'B. %s: Undo (back with the kept copy) gives the save back byte for byte' % name)
    if k < 3:                                            # a look is on and no copy is kept: no Use anyway (back could not be exact)
        try:
            C.apply(out, [{'inv': 0, 'look': 'npc', 'npc': dict(npc, name='Again'), 'own': None}])
            ok = False
        except PA.PlayAsError as e:
            ok = str(e) == 'unknown'
        check(ok, 'B. %s: refused while another look is on and no copy of this save is kept' % name)
        if k == 0:                                       # Jason: a never-seen piece as his eyes, on his own card's face
            u3 = made_up(300)
            jn = N.read('jason', ' '.join(k2 for g in CL.GROUPS for k2, _ in card(1, 'cal')[g]) + ' ' + u3, {u3: 'brows'})['npc']
            own1 = C.own(b, 1)
            try:
                out1, _ = C.apply(b, [{'inv': 1, 'look': 'npc', 'npc': dict(jn, name='J'), 'clothes': False, 'own': own1}])
                s1 = C._state(C._section(out1), 1)
                check(all(u3 in {x for x, _ in s1['kits'][r]} for r in s1['faces']) and same_file(C.apply(out1, [{'inv': 1, 'look': 'own', 'own': own1}])[0], b),
                      'B. %s: Jason too: in every record with a face, and back byte for byte' % name)
            except PA.PlayAsError as e:
                check(False, 'B. %s: Jason\'s look with a never-seen piece goes in' % name, e)
check(written >= 10 and backs == written, 'B. written on %d saves, back byte for byte on %d' % (written, backs))

print('%d passed, %d failed (%.0f s)' % (passed, failed, time.time() - T0))
sys.exit(1 if failed else 0)
