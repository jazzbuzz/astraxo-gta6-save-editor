# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these lines and every other credit in this file.
"""2026-12-18 Trial: "Add clothing by item ID" in Create your outfit (engine/item_id.py, POST /api/outfit_item_id).

Runs on about 20 decrypted saves of this PC (found as engine/test_outfit_studio.py finds them: ~/GTA6SaveEditor and
~/Documents/GTA VI Saves, '.secrets' skipped, no settings file opened). Every save is read into memory only; the app's slot
lookup gets a scratch copy in a temporary folder, deleted at the end, and its bytes are checked unchanged. Nothing is
written to any save file:
  A. typing: 8 hex digits with or without 0x, any case, spaces around them trimmed, give the same piece; nothing typed, 7
     or 9 digits, a letter that is no hex digit, a name and 0x00000000 are refused (id_empty, id_format, id_zero)
  B. a card's id is the card: the same colour, state, wardrobe place, why and allow as Create's own card
     (outfit_builder.studio), on every save and both characters
  C. that card added by its id lands in the outfit exactly as a pick of the card would: the same Outfit editor edit (one
     piece a wardrobe place), the Outfit editor's check passes (app.outfit_editor_check), Prepare's write (app._oe_write:
     Save Garage's Outfit editor, its read-back included) gives the same bytes as the card's pick, the save reads back
     (money, Save Garage's OE.read, neon_outfits) with the place holding exactly those pieces and the other places as they
     were, and Save Doctor finds nothing it did not find before
  D. refused, nothing written: a weapon, a gun kit, a car and its item, hair and a tattoo (not_clothing, from the editor's
     own lists), a piece of the other character's body (other_body), an id no list knows (unknown_id: a made-up one, the
     3D file hash of the military belt, the template and base ids six.mics.dev lists beside its one colour id); the route
     answers the same, the save's file is unchanged, and such an id sent anyway is refused by Prepare's write
  E. a piece of six.mics.dev's list that no card has (never seen for the character): only with the outfit's Allow (Save
     Garage's way, Trial) and with its wardrobe place; without Allow the check and the write refuse it; with it, mixed with
     the character's own clothes, the check passes, the write reads back and Save Doctor finds nothing new; one whose
     wardrobe place nothing tells is refused (no_slot)
  F. the route: a bad slot, a bad character; the link to six.mics.dev (credit_url 'g' 'mics'), the old one unchanged
  G. (2026-12-18) the old "Paste a code" box (POST /api/share_apply): one piece's number goes through the same check, a
     weapon, a car, hair, a made-up or template id refused in the same words, a card as that card, the other body's named
     for that character, a six.mics.dev piece with Allow, its place and seen false
  H. (2026-12-18) an outfit made only of pieces only six.mics.dev's list knows (none of them in the NPC index) is refused
     as one made only of other characters' pieces (npc_only_outfit), with Allow too, by the check and by Prepare
python -I engine/test_item_id.py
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


def saves(limit):
    """engine/test_outfit_studio.py's own finder, taken from its source (that file runs its tests when it is imported)."""
    src = Path(HERE, 'test_outfit_studio.py').read_text('utf-8')
    ns = {'os': os, 'hashlib': hashlib, 'Path': Path}
    exec(src[src.index('def saves(limit):'):src.index('t0 = time.time()')], ns)
    return ns['saves'](limit)


import app  # noqa: E402
import item_id as I  # noqa: E402
import money  # noqa: E402
import neon_outfits  # noqa: E402
import outfit_builder as B  # noqa: E402
import save_doctor  # noqa: E402
from sgx import hairdata  # noqa: E402
from sgx import items  # noqa: E402
from sgx import outfiteditor as OE  # noqa: E402
from sgx import tattoodata  # noqa: E402
import npcindex  # noqa: E402

WHO, GENERIC = ('lucia', 'jason'), 'cbe62f7c'
WEAPON = next(w for w in I._json('neon', 'weapons.json')['weapons'] if isinstance(w.get('hash'), int))
CAR = next(m for m in I._json('neon', 'vehicles.json')['models'] if m['id'] == 'akane')
HAIR = sorted(hairdata.STYLES)[0]
TATTOO = sorted(tattoodata.TATTOOS)[0]
GUN_KIT = next(g for g, e in items.ITEMS.items() if e['k'] == 'weapon_kit')
# six.mics.dev's military belt (Jason's: 54c397b0, its one colour id, checked by Mic on the owner's report), the 3D file hash
# of beltattachmentmilitary_mr1_002 (0x8533E9B8, what its page showed before; saves never hold it), and the template and base
# ids its "Item ids (save files)" list shows beside the colour (Mic, 2026-12-03: never to be written into a save)
BELT, FILE_HASH, TEMPLATES = '54c397b0', '8533e9b8', ('d7c598c2', 'e3edf7ce')
MADE_UP = 'deadbeef'


def kinds(r):
    return sorted(str(x.get('kind') or x.get('id')) for x in r['problems'])


def new_finds(before, after):
    """Save Doctor's findings after a write that it did not have before, by kind and id. Fewer is no new one: Save Garage's
    add of a piece the character does not own yet (OE.apply, items.apply) also shows owned clothes hidden at unlock state 0
    and makes weapon variants equippable, for both characters, so those findings go (the same bytes as a card's pick)."""
    was = [(x.get('kind'), x.get('id')) for x in before['problems']]
    return [k for k in ((x.get('kind'), x.get('id')) for x in after['problems']) if k not in was]


def mic_piece(nth, d, placed=True, start=0):
    """The colours of six.mics.dev's list made for character nth that no card of save data d has and Save Garage's item
    list does not hold: those whose kind six.mics.dev gives a wardrobe place (placed), or those whose kind neither it nor
    Create's cards give one (not placed). start: where in the list to begin (another piece for each save)."""
    cards = {v['id'] for t in d['tiles'] for v in t['v']}
    every = sorted(x for x in neon_outfits.known_ids().items() if x[0] != -1)
    at = (start * 7919) % len(every)
    for g, v in every[at:] + every[:at]:
        h = '%08x' % g
        if v[1] != I.RIG[nth] or h in cards or items.ITEMS.get(g) or I.not_clothing(g):
            continue
        if placed and v[3] is not None:
            yield h
        elif not placed and v[3] is None and I.place_guess(nth, v[0], *B.categorize(h, v[0])) is None:
            yield h


pool = saves(200)
sample = []
for b in pool:
    try:
        money._load(b)
        if any(c['problem'] for c in OE.read(b)['characters']):
            continue
    except Exception:                            # noqa: BLE001 - a save the readers can't read is not one to test with
        continue
    sample.append(b)
    if len(sample) >= 20:
        break
check(len(sample) >= 15, 'about 20 saves of this PC to test with', len(sample))

# ------------------------------------------------------------------------------------------------------------------ A
good = ['54C397B0', '54c397b0', '0x54c397b0', '0X54C397B0', '  0x54C397B0  ', '\t54c397b0\n', '0x54c397B0']
check(all(I.parse(x) == 0x54c397b0 for x in good), 'A. 8 hex digits, with or without 0x, any case, spaces around them trimmed: one id')
bad = {'': 'id_empty', '   ': 'id_empty', None: 'id_empty', '54c397b': 'id_format', '0x54c397b': 'id_format', '54c397b00': 'id_format',
       '0x54c397b00': 'id_format', '54c397bg': 'id_format', 'zzzzzzzz': 'id_format', '0x': 'id_format', '54c3 97b0': 'id_format',
       'x54c397b0': 'id_format', '00x54c397b0': 'id_format', 'garment_s01_hatcapcasual': 'id_format', '0x00000000': 'id_zero',
       '00000000': 'id_zero', 12345678: 'id_empty', '0x54c397b0;': 'id_format', '0x-4c397b0': 'id_format'}


def refused_as(x):
    try:
        I.parse(x)
        return 'ok'
    except I.Refused as e:
        return str(e)


wrong = {repr(x): (refused_as(x), want) for x, want in bad.items() if refused_as(x) != want}
check(not wrong, 'A. refused: nothing typed, 7 or 9 digits, a letter that is no hex digit, inner spaces, a name, 0x00000000', wrong)

tmp = tempfile.mkdtemp(prefix='iid-test-')
real_find, real_log = app._find_slot, app.log
cards_tested = wrote = same_bytes = mic_wrote = mic_refused = refusals = pieces_seen = shares = npc_only = 0
no_slot_seen = owned_cards = unowned_cards = 0
t_look = []
try:
    app.log = lambda m: None
    for si, b in enumerate(sample):
        p = os.path.join(tmp, 'save%d.dat' % si)
        open(p, 'wb').write(b)
        h0 = hashlib.sha1(b).hexdigest()
        app._find_slot = lambda n, p=p: {'base': p} if n == 'IID-test' else None
        r0, doc0 = OE.read(b), save_doctor.scan(b)
        for nth in (0, 1):
            who, other = WHO[nth], WHO[1 - nth]
            d = B.studio(b, nth)
            # ---------------------------------------------------------------------------------------------------- B
            cols = [(t, v) for t in d['tiles'] for v in t['v']]
            pick = [x for x in cols if not x[1].get('why') and x[0].get('slot')]
            # one owned and one not owned, at two different wardrobe places, when the save has them
            mine = next((x for x in pick if x[1].get('owned')), None)
            new = next((x for x in pick if not x[1].get('owned') and (mine is None or x[0]['slot'] != mine[0]['slot'])), None)
            spread = [x for x in (mine, new) if x] + cols[::max(1, len(cols) // 25)][:25]
            bad_card = []
            for t, v in spread:
                t1 = time.time()
                r = I.lookup(b, nth, '  0x%s ' % v['id'].upper())
                t_look.append(time.time() - t1)
                want = dict(id=v['id'], ok=True, kind='card', name=t['name'], slot=t.get('slot'), place=t.get('place'), state=v['state'],
                            why=v.get('why'), allow=bool(v.get('allow')))
                if {k: r[k] for k in want} != want:
                    bad_card.append((v['id'], {k: (r[k], want[k]) for k in want if r[k] != want[k]}))
            cards_tested += len(spread)
            check(not bad_card, 'B. save %d %s: %d cards by their id are the cards (colour, state, place, why, allow)' % (si, who, len(spread)), bad_card[:3])
            # ---------------------------------------------------------------------------------------------------- C
            # the place the page fills: a free one while the game's list has room for one more outfit (10, or what the save
            # holds when that is more: ui oneMore, the engine's list_full), else one that holds an outfit already
            listed = [o for o in d['outfits'] if o['listed'] and not o['lock']]
            busy = lambda o: bool(o['kits']) or o['label'] == GENERIC or (o['label'] == '00000000' and bool(o['flag']))
            room = sum(map(busy, d['outfits'])) < sum(o['listed'] for o in d['outfits'])
            free = next((o for o in listed if o['empty'] and not busy(o)), None) if room else None
            free = free or next((o for o in listed if busy(o)), None)
            if free is None or not (mine or new):
                print('  (save %d %s: no place or piece to add to)' % (si, who))
                continue
            for x in (mine, new):
                if x is None:
                    continue
                t, v = x
                r = I.lookup(b, nth, v['id'].upper())
                # the page: a card's pick and the box's Add both put [id, state] at the card's wardrobe place (ui put())
                by_id = {who: {'slots': {free['slot']: {'kits': [[r['id'], r['state']]], 'label': GENERIC}}}}
                by_card = {who: {'slots': {free['slot']: {'kits': [[v['id'], v['state']]], 'label': GENERIC}}}}
                check(by_id == by_card, 'C. save %d %s: the id\'s edit is the card pick\'s (%s, %s)' % (si, who, v['id'], 'owned' if v.get('owned') else 'not owned'))
                chk = app.outfit_editor_check('IID-test', copy.deepcopy(by_id), True)
                if not check(chk.get('refused') is None and chk['problems'][who][free['slot']] == [], 'C. save %d %s: the Outfit editor\'s check passes it' % (si, who), chk):
                    continue
                nb, _log = app._oe_write(b, copy.deepcopy(by_id), b)
                cb, _ = app._oe_write(b, copy.deepcopy(by_card), b)
                same_bytes += nb == cb
                r2 = OE.read(nb)
                s2 = next(s for s in r2['characters'][nth]['slots'] if s['slot'] == free['slot'])
                rest = lambda r: [(c['key'], s['slot'], s['kits'], s['label']) for c in r['characters'] for s in c['slots'] if not (c['key'] == who and s['slot'] == free['slot'])]
                money._load(nb)
                o = neon_outfits.read(nb)
                dr = save_doctor.scan(nb)
                ok = check(nb == cb and nb != b and [[k['id'], k['state']] for k in s2['kits']] == [[r['id'], r['state']]] and s2['label'] == GENERIC
                           and rest(r2) == rest(r0), 'C. save %d %s: written by Prepare\'s write as the card\'s pick (same bytes), read back exactly, the other places unchanged' % (si, who))
                ok &= check(len(o) == 2 and dr['ok'] and not new_finds(doc0, dr), 'C. save %d %s: the save reads again (money, neon_outfits) and Save Doctor finds nothing new' % (si, who), (new_finds(doc0, dr), kinds(doc0), kinds(dr)))
                wrote += ok
                owned_cards += bool(v.get('owned'))
                unowned_cards += not v.get('owned')
            # C2: the pieces of this save's outfits and looks that no card has (Create's 'pieces'): by its id the same piece,
            # with Create's state, why and Allow; one that needs Allow only with a wardrobe place (else no_slot); its own
            # refusal (or other_body, made for the other body) where Create gives it one
            bad2 = []
            for h, x in [(h, x) for h, x in sorted((d.get('pieces') or {}).items()) if not I.not_clothing(int(h, 16))][si % 3::3][:8]:
                r = I.lookup(b, nth, '0x' + h)
                if r['why'] in ('not_clothing', 'other_body', 'not_shown') and not r['ok']:
                    ok = True
                elif x.get('allow'):
                    ok = (r['ok'] and r['allow'] and r['kind'] == 'piece' and r['state'] == x['state'] and r['seen'] == (x['why'] != 'unverified_garment')) \
                        if r['slot'] else (not r['ok'] and r['why'] == 'no_slot')
                elif x.get('why'):
                    ok = not r['ok'] and r['why'] == x['why']
                else:
                    ok = r['ok'] and r['seen'] and not r['allow'] and r['state'] == x['state']
                pieces_seen += 1
                if not ok:
                    bad2.append((h, {k: r[k] for k in ('ok', 'why', 'allow', 'seen', 'slot', 'state')}, {k: x.get(k) for k in ('why', 'allow', 'state', 'slot')}))
            check(not bad2, 'C2. save %d %s: pieces of the save\'s outfits no card has are those pieces by their id' % (si, who), bad2[:3])
            # ---------------------------------------------------------------------------------------------------- D
            hard = {'%08x' % WEAPON['hash']: ('not_clothing', 'weapon'), '%08x' % GUN_KIT: ('not_clothing', 'weapon'), '%08x' % int(CAR['hash']): ('not_clothing', 'vehicle'),
                    '%08x' % int(CAR['build']['item']): ('not_clothing', 'vehicle'), '%08x' % HAIR: ('not_clothing', 'hair'), TATTOO: ('not_clothing', 'tattoo'),
                    MADE_UP: ('unknown_id', None), FILE_HASH: ('unknown_id', None), TEMPLATES[0]: ('unknown_id', None), TEMPLATES[1]: ('unknown_id', None)}
            if nth == 0:
                hard[BELT] = ('other_body', None)              # Jason's belt on Lucia
            got = {h: I.lookup(b, nth, '0x' + h) for h in hard}
            wrong = {h: (r['ok'], r['why'], r['kind']) for h, r in got.items() if r['ok'] or r['why'] != hard[h][0] or (hard[h][1] and r['kind'] != hard[h][1])
                     or (hard[h][0] == 'other_body' and r['made'] != other)}
            check(not wrong, 'D. save %d %s: a weapon, a gun kit, a car, a car\'s item, hair, a tattoo, a made-up id, a 3D file hash, two template ids%s are refused'
                  % (si, who, ', Jason\'s belt' if nth == 0 else ''), wrong)
            refusals += len(hard)
            # the other character's cards (not this one's): made for the other body, refused
            mine_ids = {v['id'] for t in d['tiles'] for v in t['v']}
            theirs = [v['id'] for t in B.studio(b, 1 - nth)['tiles'] for v in t['v'] if v['id'] not in mine_ids][si::41][:8]
            wrong = [(h, I.lookup(b, nth, h)) for h in theirs]
            wrong = [(h, r['why'], r['made']) for h, r in wrong if r['ok'] or r['why'] != 'other_body' or r['made'] != other]
            check(len(theirs) >= 4 and not wrong, 'D. save %d %s: %d of %s\'s cards are refused as made for %s\'s body' % (si, who, len(theirs), other, other), wrong)
            refusals += len(theirs)
            via = {}
            for text in ('', '54c397b', '54c397b00', 'zzzzzzzz', '0x00000000', '0x' + MADE_UP, '0x%08x' % WEAPON['hash'], '0x%08x' % int(CAR['hash'])):
                via[text] = app.outfit_item_id('IID-test', nth, text)
            check([via[x]['why'] for x in via] == ['id_empty', 'id_format', 'id_format', 'id_format', 'id_zero', 'unknown_id', 'not_clothing', 'not_clothing']
                  and not any(x['ok'] for x in via.values()), 'D. save %d %s: the route refuses the same (empty, 7 and 9 digits, not hex, 0, made-up, weapon, car)' % (si, who),
                  {x: via[x]['why'] for x in via})
            # 2.1.8: Dook's jeans (a Clothes of characters piece) are marked for that card (npcwear: Jason's), whoever asks;
            # a shop piece of this save's cards is not
            npc = app.outfit_item_id('IID-test', nth, 'C3EEC7E4')
            shop = app.outfit_item_id('IID-test', nth, '0x' + next(iter(mine_ids)))
            check(npc.get('npcwear') == 1 and npc.get('id') == 'c3eec7e4' and 'npcwear' not in shop,
                  'H2. save %d %s: Dook\'s jeans C3EEC7E4 are sent to Clothes of characters (Jason\'s), a shop piece is not' % (si, who),
                  (npc.get('npcwear'), npc.get('why'), shop.get('npcwear')))
            # an id no list knows cannot be saved either way: Prepare refuses it in an outfit (unverified_garment), nothing written
            e2 = {who: {'slots': {free['slot']: {'kits': [[MADE_UP, I.BASE]], 'label': GENERIC}}}}
            try:
                app._oe_write(b, e2, b)
                res = 'written'
            except app.Fail as e:
                res = getattr(e, 'why', e.code)
            check(res == 'unverified_garment', 'D. save %d %s: an unknown id sent without Allow is refused by Prepare\'s write' % (si, who), res)
            # ---------------------------------------------------------------------------------------------------- E
            if si % 5 == 1:                                  # a six.mics.dev piece whose place nothing tells: no_slot
                for h in mic_piece(nth, d, placed=False, start=si):
                    r = I.lookup(b, nth, h)
                    if r['why'] in ('other_body', 'not_shown', 'garment_dropped', 'hides_outfit', 'not_clothing'):
                        continue
                    no_slot_seen += check(not r['ok'] and r['why'] == 'no_slot' and r['slot'] is None and r['name'],
                                          'E. save %d %s: six.mics.dev\'s %s (%s), whose wardrobe place nothing tells, is refused (no_slot)' % (si, who, h, r['name']), r)
                    break
            if si % 4 == 0 and mine:
                for h in mic_piece(nth, d, start=si):
                    r = I.lookup(b, nth, h)
                    if r['why'] == 'no_slot':
                        no_slot_seen += 1
                    if not r['ok']:
                        continue
                    check(r['kind'] == 'piece' and r['allow'] is True and r['seen'] is False and r['slot'] and r['made'] == who and r['state'],
                          'E. save %d %s: six.mics.dev\'s %s (%s) is a piece never seen for %s, with Allow and a wardrobe place' % (si, who, h, r['name'], who), r)
                    t, v = mine
                    if r['slot'] == t['slot']:
                        continue
                    kits = [[v['id'], v['state']], [r['id'], r['state']]]
                    plain = {who: {'slots': {free['slot']: {'kits': kits, 'label': GENERIC}}}}
                    allow = {who: {'slots': {free['slot']: {'kits': kits, 'label': GENERIC, 'allowUnwritten': True}}}}
                    c1 = app.outfit_editor_check('IID-test', copy.deepcopy(plain), True)
                    c2 = app.outfit_editor_check('IID-test', copy.deepcopy(allow), True)
                    check(c1.get('refused') is not None and c1['refused']['code'] == 'unverified_garment' and c1['refused']['piece'] == r['id'],
                          'E. save %d %s: without Allow the check refuses it (unverified_garment, that piece)' % (si, who), c1)
                    if not check(c2.get('refused') is None and set(c2['problems'][who][free['slot']]) <= {'unwritten_garment'},
                                 'E. save %d %s: with Allow and %s\'s own %s the check passes' % (si, who, who, t['name']), c2):
                        break
                    try:
                        app._oe_write(b, copy.deepcopy(plain), b)
                        mic_refused -= 1
                    except app.Fail:
                        mic_refused += 1
                    nb, _log = app._oe_write(b, copy.deepcopy(allow), b)
                    s2 = next(s for s in OE.read(nb)['characters'][nth]['slots'] if s['slot'] == free['slot'])
                    dr = save_doctor.scan(nb)
                    money._load(nb)
                    ok = check([[k['id'], k['state']] for k in s2['kits']] == kits and dr['ok'] and not new_finds(doc0, dr) and len(neon_outfits.read(nb)) == 2,
                               'E. save %d %s: written with Allow, read back exactly, Save Doctor finds nothing new' % (si, who), (new_finds(doc0, dr), kinds(doc0), kinds(dr)))
                    mic_wrote += ok
                    break
            # ---------------------------------------------------------------------------------------------------- G
            # 2026-12-18 (the lead): the old "Paste a code" box. One piece's number goes through the same check (app.share_apply,
            # read only): refused as the ID box refuses it, a card as that card, the other body's named for that character
            if si % 3 == 0:
                sa = lambda text: app.share_apply('IID-test', who, free['slot'], text)
                cases = {'0x%08X' % WEAPON['hash']: ('not_clothing', 'weapon'), '%08x' % int(CAR['hash']): ('not_clothing', 'vehicle'), '0x' + MADE_UP: ('unknown_id', None),
                         TEMPLATES[1]: ('unknown_id', None), 'Mascot head: 0x%08X' % WEAPON['hash']: ('not_clothing', 'weapon'), '0x%08X' % HAIR: ('not_clothing', 'hair'),
                         '0x00000000': ('id_zero', None), TEMPLATES[0].upper(): ('unknown_id', None)}
                got = {x: sa(x) for x in cases}
                wrong = {x: (r.get('ok'), r.get('why'), r.get('what'), r.get('state')) for x, r in got.items() if r['kind'] != 'piece' or r.get('ok') is not False
                         or r['why'] != cases[x][0] or (cases[x][1] and r['what'] != cases[x][1]) or r['state'] is not None or r['who'] != [who]}
                check(not wrong, 'G. save %d %s: "Paste a code" refuses a weapon, a car, a made-up id, two template ids, a weapon in a chat line, hair and 0 as the ID box does' % (si, who), wrong)
                t, v = mine or new
                r = sa('  0x%s ' % v['id'].upper())
                lk = I.lookup(b, nth, v['id'])
                check(r.get('ok') is True and r['what'] == 'card' and r['state'] == v['state'] == lk['state'] and r['slot'] == t['slot'] and r['who'] == [who] and r['allow'] is False,
                      'G. save %d %s: a card\'s number is that card (its way of wearing and place)' % (si, who), r)
                if theirs:
                    r = sa(theirs[0])
                    check(r.get('ok') is False and r['why'] in ('not_compatible', 'other_body') and r['who'] == [other] and r['state'] is None,
                          'G. save %d %s: %s\'s card is refused (lookcodes\' not_compatible, as before) and named for %s: the page offers to switch' % (si, who, other, other), r)
                ep = next((x for x in mic_piece(nth, d, start=si) if I.lookup(b, nth, x)['ok']), None)
                if ep:
                    r, lk = sa('0x' + ep.upper()), I.lookup(b, nth, ep)
                    check(r.get('ok') is True and r['allow'] is True and r['seen'] is False and r['slot'] == lk['slot'] and r['state'] == lk['state'] and r['place'] == lk['place'],
                          'G. save %d %s: six.mics.dev\'s %s (never seen) comes with Allow, its place and seen false: the page warns before it goes in' % (si, who, ep), r)
                    shares += 1
            # ---------------------------------------------------------------------------------------------------- H
            # 2026-12-18 (the lead): an outfit made only of pieces only six.mics.dev's list knows counts as one made only of other
            # characters' pieces (npc_only_outfit), with Allow too: the check and Prepare refuse it, nothing written; pieces the NPC
            # index alone does not hold, so the old rule did not count them
            if si % 4 == 0:
                two, places = [], set()
                for x in mic_piece(nth, d, start=si + 11):
                    g = int(x, 16)
                    if not I.mics_only(g) or npcindex.outfit_npc(g):
                        continue
                    r = I.lookup(b, nth, x)
                    if r['ok'] and r['slot'] not in places:
                        two.append([x, r['state']])
                        places.add(r['slot'])
                    if len(two) == 2:
                        break
                for kits in (two, two[:1]):
                    e2 = {who: {'slots': {free['slot']: {'kits': kits, 'label': GENERIC, 'allowUnwritten': True}}}}
                    c = app.outfit_editor_check('IID-test', copy.deepcopy(e2), True)
                    try:
                        app._oe_write(b, copy.deepcopy(e2), b)
                        res = 'written'
                    except app.Fail as e:
                        res = getattr(e, 'why', e.code)
                    check(len(two) == 2 and (c.get('refused') or {}).get('code') == 'npc_only_outfit' and res == 'npc_only_outfit',
                          'H. save %d %s: an outfit of %d piece(s) only six.mics.dev\'s list knows (%s) is refused, by the check and by Prepare' % (si, who, len(kits), ', '.join(k[0] for k in kits)), (c, res))
                    npc_only += 1
        check(hashlib.sha1(open(p, 'rb').read()).hexdigest() == h0, 'save %d: the scratch copy the route read is unchanged' % si)
    # -------------------------------------------------------------------------------------------------------------- F
    for bad_who in ('x', 2, None, True, '0'):
        try:
            app.outfit_item_id('IID-test', bad_who, BELT)
            res = 'ok'
        except app.Fail as e:
            res = e.code
        if res != 'bad_request':
            check(False, 'F. a bad character is bad_request', (bad_who, res))
            break
    else:
        check(True, 'F. a bad character (x, 2, None, true, "0") is bad_request')
    try:
        app.outfit_item_id('no-such-slot', 0, BELT)
        res = 'ok'
    except app.Fail as e:
        res = e.code
    check(res == 'bad_slot', 'F. a missing slot is bad_slot', res)
finally:
    app._find_slot, app.log = real_find, real_log
    shutil.rmtree(tmp, ignore_errors=True)

check(app.credit_url('g', 'mics') == 'https://six.mics.dev/clothes' and app.credit_url('g', 'savegarage') == 'https://github.com/NotHGM/save-garage'
      and all(app.credit_url('g', x) is None for x in ('x', None, '', 'MICS', ['mics'])), 'F. the link to six.mics.dev\'s clothes pages (g mics); Save Garage\'s stays; nothing else opens')
check(cards_tested >= 300, 'B. at least 300 cards looked up by their id', cards_tested)
check(wrote >= 30 and same_bytes == wrote and owned_cards >= 5 and unowned_cards >= 5,
      'C. at least 30 pieces added by id written and read back, each the same bytes as the card\'s pick (%d owned, %d not owned)' % (owned_cards, unowned_cards), (wrote, same_bytes))
check(refusals >= 300, 'D. at least 300 refusals tested', refusals)
check(pieces_seen >= 100, 'C2. at least 100 pieces of the saves\' outfits that no card has looked up by their id', pieces_seen)
check(mic_wrote >= 4 and mic_refused == mic_wrote, 'E. six.mics.dev pieces never seen: written with Allow on at least 4 saves, refused without it each time', (mic_wrote, mic_refused))
check(no_slot_seen >= 4, 'E. six.mics.dev pieces whose place nothing tells were refused (no_slot) on at least 4 characters', no_slot_seen)
check(shares >= 8, 'G. "Paste a code" checked on at least 8 characters, a six.mics.dev piece among them', shares)
check(npc_only >= 16, 'H. outfits made only of six.mics.dev pieces refused on at least 8 characters', npc_only)
if t_look:
    print('  lookup of a card: %.3f s on average, %.2f s at most (the save\'s data built once)' % (sum(t_look) / len(t_look), max(t_look)))
print('\n%d passed, %d failed (%.1f s)' % (passed, failed, time.time() - T0))
sys.exit(1 if failed else 0)
