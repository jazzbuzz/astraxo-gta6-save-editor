# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these lines and every other credit in this file.
"""0.6.5: the game's Saved Outfits list (neon_outfits._put_named, named_state, the 'named' row and change), on the decrypted
saves of testdata/outfits (test_neon_outfits.py says where each came from). Facts from Save Garage 1.51.0 (GPL-3.0,
NotHGM): engine/neon/named_outfits.json, made by tools/sg_outfit_extract.py. The looks of story_looks.json (2026-12-11) come
after these and have their own test, engine/test_story_looks.py; so has the rule which clothes come with an outfit.

  python -I engine/test_named_outfits.py      exit 0 = every check passed
"""
import json, os, random, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import money as M
import neon_goldcamo
import neon_outfits as O

sys.stdout.reconfigure(errors='replace')
DATA = os.path.join(os.path.dirname(HERE), 'testdata', 'outfits')
PASSED, FAILED = [], []


def check(ok, name):
    (PASSED if ok else FAILED).append(name)
    if not ok:
        print('    FAIL', name, flush=True)
    return ok


def refused(code, fn, *a, **k):
    try:
        fn(*a, **k)
    except M.SaveError as e:
        return str(e) == code or print('      got', e) is not None and False
    return False


def looks(b):
    ents, secs, *_ = M._load(b)
    return secs[M._sec(ents, O.SEC_LOOKS)]


def entry(b, n):
    return O._outfit_entries(looks(b))[n]


def put(b, n, picks=(), clear=(), place=()):
    """_put_named on a whole save, rebuilt as the editor writes it: (bytes, part)."""
    ents, secs, gaps, head, tail = M._load(b)
    i = M._sec(ents, O.SEC_LOOKS)
    secs[i], part = O._put_named(secs[i], n, list(picks), list(clear), list(place))
    return M._rebuild(head, ents, secs, gaps, tail), part


def record(n, part):
    r = O._record(n)
    r['outfits']['named'] = part
    return json.loads(json.dumps(r))          # as a page keeps it


def only_looks(old, new):
    """Every section but the appearance one the same bytes."""
    eo, so, *_ = M._load(old)
    en, sn, *_ = M._load(new)
    return [e[0] for e in eo] == [e[0] for e in en] and all(a == c for k, (a, c) in enumerate(zip(so, sn)) if k != M._sec(eo, O.SEC_LOOKS))


def slot_text(b, n, key):
    """The whole record text of slot `key` of character n."""
    s = looks(b).decode('latin-1')
    e = entry(b, n)
    x = next(x for x in e['slots'] if x['key'] == key)
    a = s.rindex('{"$key":"0x%08x"' % key, 0, x['span'][0])
    return s[a:s.index('}', x['order_span'][1]) + 1]


saves = {f: open(os.path.join(DATA, f), 'rb').read() for f in sorted(os.listdir(DATA)) if f.endswith('.dat')}
check(len(saves) >= 10, 'the test saves are there (%d)' % len(saves))
cat = O.catalog()
NAMED = [o for o in cat['named'] if o['set'] is None]           # the outfits of named_outfits.json and our presets
check(cat['named'][:len(NAMED)] == NAMED and len(NAMED) == 84 and all(o['set'] and o['n'] >= 10000 for o in cat['named'][len(NAMED):]),
      'the 84 of them come first in the list, as before; the looks of story_looks.json after them (n 10000 on)')

# ======================================================================= A. the data and the constants
print('A. data and constants', flush=True)
with open(os.path.join(HERE, 'neon', 'named_outfits.json'), encoding='utf-8') as f:
    raw = json.load(f)
check(raw['_meta']['source']['name'] == 'Save Garage' and raw['_meta']['source']['licence'] == 'GPL-3.0'
      and raw['_meta']['source']['commit'] == '040960b2e54c359cccb9f72c8c4e0c36907e8ce0', 'named_outfits.json says its source (Save Garage 1.51.0, the commit)')
FILE = [o for o in NAMED if o['src'] != 'preset']
PRE = [o for o in NAMED if o['src'] == 'preset']
check(len(FILE) == len(raw['outfits']) == 50 and sum(o['nth'] == 0 for o in FILE) == 30 and sum(o['ps5'] for o in FILE) == 35
      and [o['n'] for o in FILE] == list(range(50)),
      '0.6.5: all 50 of Save Garage\'s outfits (30 Lucia, 20 Jason), 35 listed on a PS5 upstream; every one loads')
check(all(0 < len(o['kits']) <= O.KITS_MAX and len({i for i, _ in o['kits']}) == len(o['kits']) and o['label'] and 0 <= o['flag'] < 100
          for o in NAMED), 'each: 1..60 kits, no garment twice, a label, a small flag')
have = {(p['nth'], tuple(p['kits'])): p['i'] for p in cat['presets']}
check(sorted(o['preset'] for o in FILE if o['preset'] is not None) == sorted(have[(o['nth'], tuple(o['kits']))] for o in FILE if (o['nth'], tuple(o['kits'])) in have)
      and sum(1 for o in FILE if o['preset'] is not None) == 20
      and all((o['nth'], tuple(o['kits'])) in have for o in FILE if o['preset'] is not None),
      '20 of them are also one of our presets, and \'preset\' names exactly that one (same character, garments and states)')
check({o['name'] for o in FILE if o['preset'] is not None} >= {'Dirt Bike', 'Football', 'Nudist', 'Lingerie', 'Stripper', 'Diver', 'Jumpsuit', 'Coming Home', 'Colossus', 'SWAT', 'Costume Party'},
      'those 20 now carry their game names (Dirt Bike, Nudist, Lingerie ...): before, they were only presets the wardrobe never listed')
want_pre = [p for p in cat['presets'] if not p['bodySet'] and not p.get('ownTrial') and p['i'] not in O.BODY_SETS and (p['nth'], tuple(p['kits'])) not in {(o['nth'], tuple(o['kits'])) for o in FILE}]
# 2026-12-11: more of our own come after number 60 (tools/add_community.py). One whose trial mark is gone is offered here too
more = [sum(1 for p in want_pre if p['i'] > 60 and p['nth'] == n) for n in (0, 1)]
check(len(PRE) == len(want_pre) == 34 + sum(more) and [o['n'] for o in PRE] == [O.PRESET_N0 + p['i'] for p in want_pre]
      and all(o['label'] == O.OUTFIT_LABEL == 0xcbe62f7c and o['flag'] == 0 and not o['ps5'] and o['variant'] is None
              and o['nth'] == p['nth'] and o['kits'] == [tuple(k) for k in p['kits']] and o['preset'] == p['i'] for o, p in zip(PRE, want_pre)),
      '0.6.5: our other 34 looks (3 new for Lucia, 2026-12-10) are in the list too, under the game\'s name "Outfit" (cbe62f7c), flag 0, their own kits, n = 1000 + preset')
# 2026-12-11 (review): an own outfit marked "trial" (Blue Fur Mascot: from a share code, three pieces in no garment list, not
# tried on a PS5) is offered on its own tile with its note only, not for the game's list (part C refuses its number too).
# So is every other one with that mark
OWN_TRIAL = [p for p in cat['presets'] if p.get('ownTrial')]
check([(p['i'], p['nth'], p['name']) for p in OWN_TRIAL[:1]] == [(60, 1, 'Blue Fur Mascot')]
      and not any(o['n'] == O.PRESET_N0 + p['i'] or o.get('preset') == p['i'] for o in NAMED for p in OWN_TRIAL)
      and not any((o['nth'], [tuple(k) for k in o['kits']]) == (p['nth'], [tuple(k) for k in p['kits']]) for o in NAMED for p in OWN_TRIAL)
      and not any(O.PRESET_N0 + p['i'] in {o['n'] for o in O.named_offer(n)} for n in (0, 1) for p in OWN_TRIAL),
      'an own outfit marked trial (Blue Fur Mascot, preset 60, and any after it) is not offered for the game\'s list, by number or by its kits')
check(not any(o['preset'] in O.BODY_SETS for o in PRE) and all(p['i'] not in {o['preset'] for o in PRE} for p in cat['presets'] if p['bodySet']),
      'no whole-body set (another player\'s body, tattoos and hair) goes into the list')
check(len({(o['nth'], tuple(o['kits'])) for o in NAMED}) == len(NAMED), 'no look offered twice for a character')
check(0xbae85d3d not in {o['label'] for o in NAMED if o['nth'] == 0} and [o['nth'] for o in NAMED if o['label'] == 0xbae85d3d] == [1],
      'Lucia\'s Officer XXX (retired upstream in 1.48.0) is not offered; Jason\'s (kept upstream) is')
bodies = [(o['nth'], tuple(o['kits']), o['label'], o['flag']) for o in NAMED]
check(len(set(bodies)) == len(bodies), 'no outfit twice')
check(O.LABEL_ORDER == tuple(k for k in O.SLOT_KEYS if k in O.LABEL_SLOTS) and len(O.LABEL_ORDER) == 11
      and O.LABEL_ORDER[5] == O.HIDDEN_SLOT == 0xa1205245 and len(O.LISTED) == 10 and O.HIDDEN_SLOT not in O.LISTED
      and O.LIST_LIMIT == 10, '11 label slots in the save\'s order; the 6th (a1205245) hidden; 10 listed, limit 10')
check(cat['labels'].get(0xcbe62f7c) is None and cat['labels'].get(0x6d7920f8) == 'Police' and len(O.named_labels()) == 29
      and all(cat['labels'][k] == v for k, v in O.named_labels().items()) and cat['labels'] == {**O.story_looks()['labels'], **O.named_labels()},
      'the game\'s text of 29 outfit names (display only), and those of story_looks.json')
check(all({'n', 'nth', 'name', 'variant', 'label', 'flag', 'src', 'ps5', 'kits', 'pic', 'preset'} | set(O.NO_GROUP) == set(o) for o in NAMED)
      and set(O.NO_GROUP) == {'set', 'group', 'chapter', 'mission', 'no', 'main', 'untested', 'ord'}, 'an outfit\'s fields')

# ======================================================================= B. rows and state on every save
print('B. rows and state', flush=True)
for name, b in saves.items():
    ents, secs, *_ = M._load(b)
    rows = {r['inv']: r for r in O.unlock_rows(ents, secs) if r['kind'] == 'named'}
    for n in (0, 1):
        st = O.named_state(entry(b, n), n)
        r = rows.get(n)
        check(r is not None and r['src'] == 'named' and r['value'] == st['inUse'] and r['free'] == st['room']
              and r['max'] == max(st['inUse'], 10) and len(st['slots']) == 11 and st['slots'][5]['hidden']
              and st['room'] == max(0, min(sum(1 for s in st['slots'] if s['state'] != 'outfit' and not s['hidden']), 10 - st['inUse'])),
              '%s %s: the row = the state (in use %d, room %d)' % (name, O.WHO[n], st['inUse'], st['room']))
        L = O.outfit_list(b, n)['named']
        mine = [x for x in L['items'] if not x.get('set')]
        check(len(mine) == (48, 36)[n] + more[n] and L['items'][:len(mine)] == mine and all(x['trial'] == 'outfit' for x in L['items'])
              and sum(1 for x in mine if x['src'] == 'preset') == (18, 16)[n] + more[n] and [x['n'] for x in L['items']] == [o['n'] for o in O.named_offer(n)],
              '%s %s: outfit_list offers the named ones and our looks (Lucia 30 + 18, Jason 20 + 16), then those of story_looks.json' % (name, O.WHO[n]))

# ======================================================================= C. add, exactly, and undo
print('C. add and undo', flush=True)
b = saves['save02.dat']
L0 = [o['n'] for o in O.named_offer(0) if not o['set']]
nb, part = put(b, 0, L0[:3])
e0, e1 = entry(b, 0), entry(nb, 0)
by = {x['key']: x for x in e1['slots']}
check([p['slot'] for p in part] == ['%08x' % k for k in O.LISTED[:3]], 'C1: three outfits go into the first three listed slots, in the save\'s order')
check(all(by[k]['kits'] == list(NAMED[i]['kits']) and by[k]['label'] == NAMED[i]['label'] and by[k]['order'] == NAMED[i]['flag']
          for k, i in zip(O.LISTED, L0[:3])), 'C2: each holds the outfit\'s kits, label and flag')
check([(x['kits'], x['label'], x['order']) for x in e0['slots'] if x['key'] not in O.LISTED[:3]]
      == [(x['kits'], x['label'], x['order']) for x in e1['slots'] if x['key'] not in O.LISTED[:3]]
      and (e0['active'], e0['preferred']) == (e1['active'], e1['preferred']) and entry(nb, 1)['slots'] == entry(b, 1)['slots'],
      'C3: nothing else changes (the other slots, Active / Preferred, the other character)')
check(only_looks(b, nb), 'C4: only the appearance section changes')
o = NAMED[L0[0]]
want = '{"$key":"0x%08x","$0xfb5bb20d":%s,"$0x890aca98":[],"$0xce95106e":{"$data":"0x%08x"},"$0xd690d968":%d}' % (
    O.LISTED[0], O._kits_text(o['kits']).decode(), o['label'], o['flag'])
check(slot_text(nb, 0, O.LISTED[0]) == want, 'C5: the record text is the game\'s compact shape')
check(O.undo(nb, record(0, part)) == b, 'C6: undo gives the save back byte for byte')
st = O.named_state(entry(nb, 0), 0)
check(st['inUse'] == 3 and [s['named'] for s in st['slots'][:3]] == L0[:3] and O.outfit_list(nb, 0)['named']['items'][0]['have'] == '%08x' % O.LISTED[0],
      'C7: the state reads them back as ours (have = the slot)')
check(refused('stale_item', put, nb, 0, [L0[0]]), 'C8: an outfit already in the list -> stale_item (never twice)')
check(refused('stale_item', put, b, 0, [L0[0], L0[0]]), 'C9: a pick twice -> stale_item')
check(refused('not_in_catalog', put, b, 0, [O.named_offer(1)[0]['n']]), 'C10: one of Jason\'s for Lucia -> not_in_catalog')
check(refused('not_in_catalog', put, b, 1, [O.PRESET_N0 + 60]) and refused('not_in_catalog', put, b, 0, [O.PRESET_N0 + 60]),
      'C10b: the own trial outfit\'s number (1060, Blue Fur Mascot) asked for by hand -> not_in_catalog, for either character')
check(refused('not_in_catalog', put, b, 0, [True]) and refused('not_in_catalog', put, b, 0, [999]) and refused('not_in_catalog', put, b, 0, ['1']),
      'C11: a bool, an unknown n or a string -> not_in_catalog')

# ======================================================================= D. the 10 limit and the hidden slot
print('D. the limit and the hidden slot', flush=True)
nb, part = put(b, 0, L0[:10])
e = entry(nb, 0)
by = {x['key']: x for x in e['slots']}
check(len(part) == 10 and all(by[k]['kits'] for k in O.LISTED) and not by[O.HIDDEN_SLOT]['kits'] and by[O.HIDDEN_SLOT]['label'] == 0,
      'D1: ten fill the ten listed slots; a1205245 stays empty')
check(refused('no_outfit_slot', put, nb, 0, [L0[10]]) and refused('no_outfit_slot', put, b, 0, L0[:11]), 'D2: an 11th -> no_outfit_slot')
check(O.named_state(e, 0)['room'] == 0 and O.undo(nb, record(0, part)) == b, 'D3: room 0; undo gives the save back')
check(refused('stale_item', put, b, 0, [L0[0]], (), [[L0[0], '%08x' % O.HIDDEN_SLOT]]), 'D4: a place into the hidden slot -> stale_item')

# ======================================================================= E. place, clear, replace
print('E. place, clear, replace', flush=True)
k5 = '%08x' % O.LISTED[4]
nb, part = put(b, 0, [L0[0]], (), [[L0[0], k5]])
check([p['slot'] for p in part] == [k5] and O.undo(nb, record(0, part)) == b, 'E1: a place puts it into that listed slot')
full = saves['save03.dat']                                  # both characters: 11 slots in use
stf = O.named_state(entry(full, 0), 0)
check(stf['inUse'] == 11 and stf['room'] == 0 and refused('no_outfit_slot', put, full, 0, [L0[0]]), 'E2: a full list (11 in use) takes no new one')
cl = next(s for s in stf['slots'] if s['clear'] and not s['hidden'])
nb, part = put(full, 0, [L0[0]], [cl['slot']], [[L0[0], cl['slot']]])
e = entry(nb, 0)
check(len(part) == 1 and part[0]['slot'] == cl['slot'] and part[0]['named'] == L0[0]
      and next(x for x in e['slots'] if x['key'] == int(cl['slot'], 16))['label'] == NAMED[L0[0]]['label']
      and O.named_state(e, 0)['inUse'] == 11, 'E3: a replace (clear + place on that slot) works on a full list; the count stays')
check(O.undo(nb, record(0, part)) == full, 'E4: undo gives the replaced outfit back')
nb, part = put(full, 0, (), [cl['slot']])
x = next(x for x in entry(nb, 0)['slots'] if x['key'] == int(cl['slot'], 16))
check((x['kits'], x['label'], x['order']) == ([], 0, 0) and O.named_state(entry(nb, 0), 0)['inUse'] == 10
      and slot_text(nb, 0, int(cl['slot'], 16)) == '{"$key":"0x%s","$0xfb5bb20d":[],"$0x890aca98":[],"$0xce95106e":{"$data":"0x00000000"},"$0xd690d968":0}' % cl['slot'],
      'E5: a clear writes the game\'s empty record')
check(O.undo(nb, record(0, part)) == full, 'E6: undo of a clear gives the outfit back')
fresh = next(k for k in L0 if k not in {s['named'] for s in O.named_state(entry(nb, 0), 0)['slots']})   # not in the list already
check(refused('no_outfit_slot', put, nb, 0, [fresh]), 'E7a: 11 in use, one cleared: 10 still in use (the hidden one counts), no new one')
check(refused('stale_item', put, nb, 0, [12]), 'E7c: an outfit the list already holds (save03: Lingerie, written by the game) is refused as stale')
s9 = O.named_state(entry(full, 0), 0)['slots'][8]
check(s9['state'] == 'outfit' and s9['named'] == O.PRESET_N0 + 17 and s9['name'] == 'Crop top and cargo pants',
      'E8: save03 (game-written): Lucia\'s 9th list slot holds our look 17 exactly as we write it (kits, "Outfit" label, flag 0)')
tb, _ = put(b, 0, L0[:2])
tb, _ = put(tb, 0, (), ['%08x' % O.LISTED[0]])
_, part2 = put(tb, 0, [L0[2]])
check([p['slot'] for p in part2] == ['%08x' % O.LISTED[0]], 'E7b: after a clear, a new one fills that freed slot (first free listed)')
hid = next(s for s in stf['slots'] if s['hidden'])
check(refused('no_outfit_slot', put, full, 0, [L0[0]], [hid['slot']]), 'E8: clearing the hidden slot frees no listed one')
check(refused('stale_item', put, b, 0, (), ['%08x' % O.LISTED[0]]), 'E9: a clear of an empty slot -> stale_item')
check(refused('stale_item', put, full, 0, (), ['%08x' % O.MAIN_SLOT]) and refused('stale_item', put, full, 0, (), ['nothex!!']),
      'E10: a clear of a slot that is not a label slot, or not a key -> stale_item')
check(refused('stale_item', put, full, 0, [L0[0]], (), [[L0[0], cl['slot']]]), 'E11: a place into a slot in use, not cleared -> stale_item')
w9 = saves['save09.dat']                                     # Preferred / Active on a label slot
worn = next(s for s in O.named_state(entry(w9, 0), 0)['slots'] if s['worn'])
check(not worn['clear'] and refused('outfit_worn', put, w9, 0, (), [worn['slot']]), 'E12: the slot worn now is never cleared (outfit_worn)')

# ======================================================================= F. leftovers
print('F. leftovers', flush=True)
ents, secs, gaps, head, tail = M._load(b)
i = M._sec(ents, O.SEC_LOOKS)
x = next(x for x in O._outfit_entries(secs[i])[0]['slots'] if x['key'] == O.LISTED[0])
secs[i] = M._splice(secs[i], [x['label_span'] + (b'{"$data":"0x6d7920f8"}',)])    # the game's own leftover: a name, no kits
lb = M._rebuild(head, ents, secs, gaps, tail)
st = O.named_state(entry(lb, 0), 0)
check(st['slots'][0]['state'] == 'leftover' and st['slots'][0]['name'] == 'Police' and st['inUse'] == 0 and st['room'] == 10,
      'F1: a name with no kits is a leftover: free, not counted')
nb, part = put(lb, 0, [L0[3]])
check(part[0]['slot'] == '%08x' % O.LISTED[0] and part[0]['old']['label'] == 0x6d7920f8 and O.undo(nb, record(0, part)) == lb,
      'F2: an outfit goes over it; undo brings the leftover back')
secs[i] = M._splice(secs[i], [x['label_span'] + (b'{"$data":"0x%08x"}' % O.OUTFIT_LABEL,)])
ob = M._rebuild(head, ents, secs, gaps, tail)
check(O.named_state(entry(ob, 0), 0)['slots'][0]['state'] == 'outfit', 'F3: a naked "Outfit" the player saved counts as in use')

# ======================================================================= G. the change, the record, money.patch, trials
print('G. the change, money.patch, trials', flush=True)
ents, secs, gaps, head, tail = M._load(b)
r = next(r for r in O.unlock_rows(ents, secs) if r['kind'] == 'named' and r['inv'] == 0)
# 2026-12-11: the clothes of the outfits she does not own come with them, so the change is two writes: _put_named's in the
# appearance section, and the rows _add_garments makes for exactly those clothes (the same random numbers: the same bytes)
rng, i_inv, i_look = M._RNG, M._sec(ents, O.SEC_INV), M._sec(ents, O.SEC_LOOKS)
own, kits_of = O._closet(M._invs(secs[i_inv])[0], 0)['owned'], {o['n']: o['kits'] for o in NAMED}
TWO = [i for i in L0 if O.look_clothes(0, kits_of[i], own)['give'] and not O.look_clothes(0, kits_of[i], own)['out']][:2]
give = O.look_clothes(0, [k for i in TWO for k in kits_of[i]], own)['give']
ch = {'src': 'named', 'inv': 0, 'idx': 0, 'value': r['value'], 'newValue': r['value'] + 2, 'pick': TWO}
log = []
secs2 = list(secs)
try:
    M._RNG = random.Random(11)
    done = O.apply_changes(ents, secs2, [ch], log)
    M._RNG = random.Random(11)
    clothed, rows = O._add_garments(secs[i_inv], 0, give, M._used_guids(M._invs(secs[i_inv])))
finally:
    M._RNG = rng
cb = M._rebuild(head, ents, secs2, gaps, tail)
pb = put(b, 0, TWO)[0]
check(len(TWO) == 2 and len(give) >= 2 and secs2[i_look] == looks(pb) and secs2[i_inv] == clothed and all(secs2[k] == secs[k] for k in range(len(secs)) if k not in (i_inv, i_look))
      and log[-1]['what'] == 'named' and log[-1]['trial'] is True and len(log[-1]['added']) == 2 and log[-1]['clothes'] == len(rows['rows']) == len(give),
      'G1: the change writes what _put_named writes, and the %d clothes of these outfits she lacks; the log says it' % len(give))
check(O.undo(cb, json.loads(json.dumps(done[0][0]))) == b, 'G2: its record undoes it')
check(refused('stale_item', O.apply_changes, ents, list(secs), [dict(ch, newValue=r['value'] + 1)], []), 'G3: newValue not value + picks - clears -> stale_item')
check(refused('stale_item', O.apply_changes, ents, list(secs), [dict(ch, value=r['value'] + 1)], []), 'G4: a stale value -> stale_item')
check(refused('stale_item', O.apply_changes, ents, list(secs), [dict(ch, pick=[], newValue=r['value'])], []), 'G5: nothing to do -> stale_item')
check(refused('not_in_catalog', O.apply_changes, ents, list(secs), [dict(ch, clear=['x'])], []), 'G6: a bad clear -> not_in_catalog')
pol = {'presets': True, 'outfitwear': True, 'garments': True}
try:
    M._RNG = random.Random(11)
    mb, mlog = M.patch(b, [ch], policy=pol)
finally:
    M._RNG = rng
shown, slog = neon_goldcamo.set_owned(cb, give)               # what money.patch does for every garment it adds: shown in the unlock list
# 2026-12-11 (the lead's decision): and as Save Garage 1.57.0 writes it when its Wardrobe adds an outfit's clothes (engine/sgx
# weaponunlocks: every owned catalogue garment at state 0 becomes 15), the pieces of these outfits she already owned (Save
# Garage's own reading, outfits._have) that are at state 0 get 15; no other state changes
from sgx import outfits as SGO, weaponunlocks as WU   # noqa: E402
_st, _sgh = neon_goldcamo.nv._lists(*M._load(shown)[:2]), SGO._have(cb, 'lucia')
zero = sorted({g for i in TWO for g, _ in kits_of[i] if g in _sgh and g in WU.GARMENTS and g in _st and _st[g][2] == 0})
shown, zlog = neon_goldcamo.set_owned(shown, zero)
check(mb == shown and any(x.get('what') == 'named' for x in mlog) and not set(zero) & set(give) and all((x['from'], x['to']) == (0, 15) for x in zlog)
      and [x['changes'] for x in mlog if x['what'] == 'clothesshown'] == ([slog + zlog] if slog or zlog else []),
      'G7: through money.patch (what the page sends): the same bytes, the new clothes shown in the unlock list, and the %d pieces '
      'of these outfits she owned at state 0 now at 15' % len(zero))
check(refused('not_released', M.patch, b, [ch], policy={}) and refused('not_released', M.patch, b, [ch]),
      'G8: a build that has not released saved outfits refuses it (not_released)')
check(O.trial_picks([dict(ch, clear=['563e915a'])]) == [('named', 0, TWO[0], 'outfit'), ('named', 0, TWO[1], 'outfit'), ('named', 0, 'clear:563e915a', 'outfit')],
      'G9: every add and every clear is a trial')
check(next(r for r in O.unlock_rows(*M._load(mb)[:2]) if r['kind'] == 'named' and r['inv'] == 0)['value'] == r['value'] + 2,
      'G10: the written save reads again, its row 2 up')

# every save, both characters: add one where there is room, undo, byte for byte
k = 0
for name, sb in saves.items():
    for n in (0, 1):
        st = O.named_state(entry(sb, n), n)
        offer = [o['n'] for o in O.named_offer(n) if not o['set'] and o['n'] not in {s['named'] for s in st['slots']}]
        if st['room'] and offer:
            nb, part = put(sb, n, offer[:1])
            k += check(len(part) == 1 and O.undo(nb, record(n, part)) == sb and only_looks(sb, nb), '%s %s: add one, undo' % (name, O.WHO[n]))
check(k >= 10, 'H: add + undo on %d save/character pairs' % k)

# ======================================================================= I. the pictures of an outfit card's pieces
# 2026-12-11 (review): a card shows a piece with the same picture the Clothing list shows for it: by the garment's code, else
# by its wardrobe item id. Before, a piece without a code had no picture on the card though the Clothing list had one.
print('I. piece pictures', flush=True)


def card_looks(x):
    if isinstance(x, dict):
        for kk, v in x.items():
            if kk == 'look':
                yield v
            else:
                yield from card_looks(v)
    elif isinstance(x, list):
        for y in x:
            yield from card_looks(y)


PICS = O.pics()
for n in (0, 1):
    shop = {'%08x' % g['item']: g['pic'] for g in O.garment_catalog(n)}          # the Clothing list: item -> its picture
    pieces = [x for sb in saves.values() for look in card_looks(O.outfit_list(sb, n)) for x in look]
    both = [x for x in pieces if x[0] in shop]
    check(len(both) > 1000 and all(x[2] == shop[x[0]] for x in both),
          'I1 %s: every outfit piece the Clothing list has (%d of %d) shows the same picture there and on the card'
          % (O.WHO[n], len(both), len(pieces)))
    check(all(x[2] is None or PICS.get(x[2]) for x in pieces), 'I2 %s: every picture named is one of our picture files' % O.WHO[n])
    by_id = {x[0] for x in pieces if x[2] and not ((O.catalog().get('by_item') or {}).get(int(x[0], 16)) or {}).get('code')}
    check(len(by_id) >= 30, 'I3 %s: pieces without a code get their picture by the wardrobe item id (%d different pieces)'
          % (O.WHO[n], len(by_id)))

print('%d passed, %d failed' % (len(PASSED), len(FAILED)))
sys.exit(1 if FAILED else 0)
