# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these lines and every other credit in this file.
"""2026-12-14 The Tattoo editor (Trial) next to the rest of the editor, on the real saves in engine/testdata/vehicles (read
only; a save made here goes through a temporary folder; no network, no PS5):
  A  /api/tattoos says how many things each character carries, and the most the game was seen saving;
  B  a very full save (the owner's Lucia carries over 7,000 things): a tattoo can still be added, swapped and taken off,
     one Items entry each; the strict rule (a policy with a most) refuses and names the character;
  C  the old list ("Tattoo set", Max everything) goes through a whole Prepare: every tattoo is owned AND worn after it
     (it was owned only: the state that broke the tattoo parlours), written as the game writes a bought one (the same
     save Save Garage's own add gives), and only the inventory and the looks of the save are touched;
  D  a save left with tattoos owned but not worn: Put on (an add of the same ids) makes them worn and adds no thing;
  E  all the clothes and a tattoo in one Prepare: both are there after it;
  F  a character whose tattoos cannot be read gets none of the old list, the other character and other edits still do;
  H  the set stops at 17 tattoos worn at once (the most seen in a game save): what is past it is not written, the History
     counts what was, Show details says it, and a Prepare with nothing left to write is refused with the reason;
  I  a tattoo picked in the editor and in the set is written and counted once, and taking one off makes room;
  G  Save Garage's own files and the rest of its modules keep their item limit: only the tattoos' add does not ask it.
"""
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.stdout.reconfigure(errors='replace')
import app  # noqa: E402
import money  # noqa: E402

ok = bad = 0
T0 = time.time()
SAVES = {p.stem: p for p in sorted((HERE / 'testdata' / 'vehicles').glob('*.dat'))}
TT, FE = app._tattoo_mod()
LOG = []
TMP = tempfile.TemporaryDirectory(prefix='tattoo_whole_')
app.log = lambda *a, **k: LOG.append(' '.join(str(x) for x in a))


def check(c, what, detail=''):
    global ok, bad
    if c:
        ok += 1
        print('PASS', what, flush=True)
    else:
        bad += 1
        print('FAIL', what, '--', str(detail)[:400], flush=True)
    return bool(c)


def prepare(name, b, changes, **parts):
    """One Prepare through app._patch_one, the save and the upload step stubbed: (new bytes, History list) or the Fail."""
    made = []
    p = SAVES[name]
    slot = {'file': 'sdimg_SAVEDATASARC0001', 'dir': str(p.parent), 'inner': p.name, 'items': money.scan(b, app.money_policy())['items'], 'accountId': '0'}
    keep = app._import_slot, app._find_slot, app._check_size, app._slot_bytes
    app._import_slot = lambda s, data, ch, *a, **k: made.append((data, ch))
    app._find_slot = lambda n: slot if n == slot['file'] else None
    app._check_size = lambda s, d: None
    if p.read_bytes() != b:                      # a save made here: given through the Save Swap's door (slot['base'])
        tmp = Path(TMP.name) / (name + '.dat')
        tmp.write_bytes(b)
        slot['base'] = str(tmp)
    try:
        app._patch_one(slot, changes, **parts)
    except app.Fail as e:
        return e
    finally:
        app._import_slot, app._find_slot, app._check_size, app._slot_bytes = keep
        if slot.get('base'):
            Path(slot['base']).unlink()
    return made[0] if len(made) == 1 else None


def ask(x, to=None):
    return {'src': x.get('src', 'inv'), 'inv': x['inv'], 'idx': x['idx'], 'value': x['value'], 'newValue': x['max'] if to is None else to}


def rows(b, kind):
    return [x for x in money.scan(b, app.money_policy())['items'] if x['kind'] == kind]


def have(b):
    return {w: c['have'] for w, c in TT.read(b)['characters'].items()}


def free(b, w, n=1):
    h = have(b)[w]
    return [o['id'] for o in TT.offer() if o['who'] == w and o['shelf'] and o['id'] not in h][:n]


def others(b):
    """What a tattoo edit may not change: every row of the money scan but the tattoos'."""
    return [(x.get('src', 'inv'), x['inv'], x['kind'], x['value']) for x in money.scan(b)['items'] if x['kind'] != 'outfit']


def worn_of(b, w):
    return [i for i, v in have(b)[w].items() if v['worn']]


def sections(a, b):
    """The section ids that differ between two saves."""
    ea, sa, *_ = money._load(a)
    eb, sb, *_ = money._load(b)
    assert [e[0] for e in ea] == [e[0] for e in eb]
    return {e[0] & 0xffffffff for e, x, z in zip(ea, sa, sb) if x != z}


def as_bought(b, who):
    """True when this character's tattoo rows are as in every game save: one flagged, the last one (TT._flag_check)."""
    try:
        TT._flag_check(b, [who])
        return True
    except FE:
        return False


readable, fullest, list_ran, idle_ran, clothes_ran = [], ('', 0), 0, 0, 0
for name, p in SAVES.items():
    b = p.read_bytes()
    r = TT.read(b)
    if r['problem'] or any(c['problem'] for c in r['characters'].values()):
        print('     %s: tattoos not readable, as expected early in the game' % name)
        continue
    readable.append(name)
    n = app._items_of(b)
    if max(n) > fullest[1]:
        fullest = (name, max(n))
    # C the old list through a whole Prepare
    todo = [x for x in rows(b, 'outfit') if x['value'] < x['max']]
    if todo and list_ran < 4:
        got = prepare(name, b, [ask(x) for x in todo])
        if check(isinstance(got, tuple), 'C %s: the old list (%d tattoos) goes through a Prepare' % (name, len(todo)), getattr(got, 'args', got)):
            h, h0 = have(got[0]), have(b)
            mine = {w: [x['item'] for x in todo if TT.WHO[x['inv']] == w] for w in TT.WHO}
            fits = {w: mine[w][:max(0, TT.SEEN_MOST - len(worn_of(b, w)))] for w in TT.WHO}       # room by kits: part H
            check(all(h[w].get(i, {}).get('owned') and h[w][i]['worn'] for w in TT.WHO for i in fits[w]) and sum(map(len, fits.values())) >= 16,
                  'C %s: every one that fits (%s) is owned and worn after it' % (name, [len(fits[w]) for w in TT.WHO]))
            check(all(h[w].get(i) == h0[w].get(i) for w in TT.WHO for i in mine[w][len(fits[w]):]), 'C %s: one past the most is not written at all' % name)
            check(others(got[0]) == others(b) and sections(b, got[0]) == {money.SEC_INV & 0xffffffff, TT.LOOKS & 0xffffffff}, 'C %s: only the inventory and the looks changed' % name)
            direct = TT.apply(b, {'add': [{'owner': w, 'item': i} for w in TT.WHO for i in fits[w]]})[0]
            check(have(direct) == h and all(as_bought(got[0], w) for w in TT.WHO if fits[w]) and app._items_of(direct) == app._items_of(got[0]) and len(direct) == len(got[0]),
                  'C %s: written as a bought tattoo: the same owned, worn and flagged ones as Save Garage\'s own add, the last row flagged' % name)
            check(sum(x['kind'] == 'outfit' for x in got[1]) == sum(map(len, fits.values())), 'C %s: the History counts what was written' % name)
            list_ran += 1
    # D owned, not worn (made the way the old list made them) -> Put on
    half = next((money.patch(b, [ask(x) for x in todo]) for _ in [0] if todo), None)
    if half is not None and idle_ran < 4:
        half = half[0] if isinstance(half, tuple) else half
        h = have(half)
        idle = [(x, TT.WHO[x['inv']]) for x in todo if h[TT.WHO[x['inv']]].get(x['item']) and not h[TT.WHO[x['inv']]][x['item']]['worn']]
        if check(len(idle) == len(todo), 'D %s: the old list alone leaves %d tattoos owned, not worn' % (name, len(todo)), len(idle)):
            out, k = app._tattoos_apply(half, {'add': [{'owner': w, 'item': x['item']} for x, w in idle]}, app.policy_now())
            h2 = have(out)
            check(k == len(idle) and all(h2[w][x['item']]['worn'] and h2[w][x['item']]['owned'] for x, w in idle) and app._items_of(out) == app._items_of(half),
                  'D %s: Put on makes them worn and adds no thing' % name)
            check(all(as_bought(out, w) for w in TT.WHO if any(x == w for _, x in idle)), 'D %s: and the rows are as the game writes them, the last one flagged' % name)
            idle_ran += 1
check(len(readable) >= 3 and list_ran >= 1 and idle_ran >= 1, 'enough saves here to mean something', (readable, list_ran, idle_ran))

# A + B on the fullest save, and on it filled past what the owner's PS5 saved
name = fullest[0]
b = SAVES[name].read_bytes()
keep = app._find_slot, app._slot_bytes
try:
    app._find_slot, app._slot_bytes = (lambda f: {'file': f}), (lambda s: b)
    r = app.tattoos_read('x')
finally:
    app._find_slot, app._slot_bytes = keep
check([r['characters'][w]['items'] for w in TT.WHO] == app._items_of(b) and r['itemsMost'] == app.TATTOO_ITEMS_SEEN == 7217,
      'A %s: /api/tattoos counts what each character carries' % name, [r['characters'][w].get('items') for w in TT.WHO])

clothes = [x for x in rows(b, 'wardrobe') if x['value'] < x['max']]
got = prepare(name, b, [ask(x) for x in clothes]) if clothes else (b, [])
big = got[0] if isinstance(got, tuple) else b
n0 = app._items_of(big)
from sgx import items as SI, money as SM  # noqa: E402
check(max(n0) > SM.ITEM_MAX + SM.ITEM_HEADROOM, 'B: a save fuller than Save Garage lets a tattoo in (%s)' % n0, n0)
w, k = (TT.WHO[0], 0) if n0[0] >= n0[1] else (TT.WHO[1], 1)
one, two = free(big, w, 2)
out, c = app._tattoos_apply(big, {'add': [{'owner': w, 'item': one}]}, app.policy_now())
check(c == 1 and have(out)[w][one]['worn'] and app._items_of(out)[k] == n0[k] + 1, 'B: a tattoo goes onto it, one thing more')
swap, c = app._tattoos_apply(out, {'remove': [{'owner': w, 'item': one}], 'add': [{'owner': w, 'item': two}]}, app.policy_now())
check(c == 2 and one not in have(swap)[w] and have(swap)[w][two]['worn'] and app._items_of(swap) == app._items_of(out), 'B: one off and one on in the same edit')
back, _ = app._tattoos_apply(swap, {'remove': [{'owner': w, 'item': two}]}, app.policy_now())
check(have(back)[w].keys() == have(big)[w].keys() and app._items_of(back) == n0 and others(back) == others(big), 'B: and off again: the save as before')
del LOG[:]
seen = app.TATTOO_ITEMS_SEEN                     # no save here is as full as the owner's: the most seen is put at this one's
try:
    app.TATTOO_ITEMS_SEEN = n0[k] + 1
    app._tattoos_apply(big, {'add': [{'owner': w, 'item': one}]}, app.policy_now())
    quiet = not any('not refused' in x for x in LOG)
    app._tattoos_apply(big, {'add': [{'owner': w, 'item': i} for i in (one, two)]}, app.policy_now())
finally:
    app.TATTOO_ITEMS_SEEN = seen
check(quiet and any(str(n0[k] + 2) in x and 'not refused' in x for x in LOG), 'B: past the most seen, and only then, Show details says so', LOG[-3:])
try:
    app._tattoos_apply(big, {'add': [{'owner': w, 'item': one}]}, {'items': {'rule': 'new', 'max': app.ITEMS_MAX}})
    check(False, 'B: the strict rule refuses')
except app.Fail as e:
    check(e.code == 'tattoo_refused' and ('Lucia', 'Jason')[k] in e.detail and str(app.ITEMS_MAX) in e.detail, 'B: the strict rule refuses, with the name and the most', e.args)

# E all the clothes and a tattoo in one Prepare
for name in readable:
    b = SAVES[name].read_bytes()
    clothes = [x for x in rows(b, 'wardrobe') if x['value'] < x['max']]
    if len(clothes) < 2 or clothes_ran >= 2:
        continue
    pick = {'add': [{'owner': w, 'item': free(b, w)[0]} for w in TT.WHO]}
    got = prepare(name, b, [ask(x) for x in clothes], tattoos=pick)
    if check(isinstance(got, tuple), 'E %s: all clothes and a tattoo each in one Prepare' % name, getattr(got, 'args', got)):
        h = have(got[0])
        check(all(h[x['owner']][x['item']]['worn'] for x in pick['add']) and all(x['value'] == x['max'] for x in rows(got[0], 'wardrobe')),
              'E %s: the tattoos are worn and the clothes are all there (%s things)' % (name, app._items_of(got[0])))
        check(any(x.get('kind') == 'tattoos' and x.get('to') == 2 for x in got[1]), 'E %s: the History names the tattoos' % name, got[1][-3:])
        clothes_ran += 1
check(clothes_ran >= 1, 'E ran on %d saves' % clothes_ran)

# F a character whose tattoos cannot be read
name = next(n for n in readable if [x for x in rows(SAVES[n].read_bytes(), 'outfit') if x['value'] < x['max'] and x['inv'] == 0]
            and [x for x in rows(SAVES[n].read_bytes(), 'outfit') if x['value'] < x['max'] and x['inv'] == 1])
b = SAVES[name].read_bytes()
todo = [ask(x) for x in rows(b, 'outfit') if x['value'] < x['max']]
real = TT.read


def lucia_unreadable(x):
    r = real(x)
    r['characters']['lucia'].update(problem='tattoo_layout', detail='made here', have={})
    return r


del LOG[:]
try:
    TT.read = lucia_unreadable
    left, why = app._list_tattoos_fit(b, todo + [{'src': 'inv', 'inv': 0, 'idx': 1, 'value': 1, 'newValue': 2}])
    whole = prepare(name, b, todo)
    alone = prepare(name, b, [c for c in todo if c['inv'] == 0])
finally:
    TT.read = real
check([c['inv'] for c in left if c['src'] == 'outfit'] == [1] * sum(c['inv'] == 1 for c in todo) and left[-1]['src'] == 'inv',
      "F %s: Lucia's of the list are left out, Jason's and the other edit stay" % name)
check(any('Lucia has no look tattoos can go on yet' in x for x in LOG) and len(why) == 1, 'F: Show details says so', LOG)
check(isinstance(whole, tuple) and have(whole[0])['lucia'] == have(b)['lucia'] and len(worn_of(whole[0], 'jason')) > len(worn_of(b, 'jason'))
      and len(whole[1]) == len(have(whole[0])['jason']) - len(have(b)['jason']), 'F: a whole Prepare: Lucia as she was, Jason has his, the History counts his only', getattr(whole, 'args', whole and whole[1]))
check(isinstance(alone, app.Fail) and alone.code == 'tattoo_refused' and 'Lucia has no look' in str(alone.detail), 'F: only hers asked for: refused, with the reason', getattr(alone, 'args', alone))
check(app._list_tattoos_fit(b, []) == ([], []) and app._list_tattoos_wear(b, []) is b, 'F: no tattoo of the list: the changes and the save as they were')

# H the set stops at the most seen at once; I a tattoo picked twice
jas = [x for x in todo if x['inv'] == 1]
item = {(x['inv'], x['idx']): x['item'] for x in rows(b, 'outfit')}
own = [i for i in free(b, 'jason', 60) if i not in item.values()]
n15 = TT.SEEN_MOST - 2 - len(worn_of(b, 'jason'))
b15 = TT.apply(b, {'add': [{'owner': 'jason', 'item': i} for i in own[:n15]]})[0]
half = lambda x: {i for i, v in have(x)['jason'].items() if v['owned'] != v['worn']}     # this save has some of its own
del LOG[:]
got = prepare(name, b15, jas)
check(isinstance(got, tuple) and len(worn_of(got[0], 'jason')) == TT.SEEN_MOST and sum(x['kind'] == 'outfit' for x in got[1]) == 2 and half(got[0]) == half(b15),
      'H %s: Jason wears 15, the set gives him 2 more and stops at 17, nothing is left half written' % name, getattr(got, 'args', got and got[1]))
check(any('%d of Jason\'s are left out' % (len(jas) - 2) in x for x in LOG), 'H: Show details says how many are left out', LOG)
b17 = TT.apply(b15, {'add': [{'owner': 'jason', 'item': i} for i in own[n15:n15 + 2]]})[0]
got = prepare(name, b17, jas)
check(isinstance(got, app.Fail) and got.code == 'tattoo_refused' and 'stops at 17' in str(got.detail), 'H: Jason wears 17 already: refused, with the reason', getattr(got, 'args', got))
got = prepare(name, b17, jas, tattoos={'remove': [{'owner': 'jason', 'item': own[0]}]})
check(isinstance(got, tuple) and len(worn_of(got[0], 'jason')) == 17 and own[0] not in have(got[0])['jason'] and [x['kind'] for x in got[1] if x['kind'] != 'swap'] == ['outfit', 'tattoos'],
      'I: one taken off in the same Prepare makes room for one of the set', getattr(got, 'args', got and got[1]))
del LOG[:]
got = prepare(name, b17, [], tattoos={'add': [{'owner': 'jason', 'item': i} for i in own[n15 + 2:n15 + 5]]})
check(isinstance(got, tuple) and len(worn_of(got[0], 'jason')) == 20 and any('Jason wears 20 tattoos now' in x for x in LOG), 'H: picked one by one 20 go on (a Trial), and Show details says it is more than ever seen', LOG[-2:])
twice = item[(jas[0]['inv'], jas[0]['idx'])]
got = prepare(name, b, jas, tattoos={'add': [{'owner': 'jason', 'item': twice}]})
new = len(have(got[0])['jason']) - len(have(b)['jason']) if isinstance(got, tuple) else 0
check(new == len(jas) and have(got[0])['jason'][twice]['worn'] and sum(x['kind'] == 'outfit' for x in got[1]) == new - 1 and [x['to'] for x in got[1] if x['kind'] == 'tattoos'] == [1],
      'I: a tattoo of the set picked in the editor too is written once and counted once', getattr(got, 'args', got and got[1]))
b1 = TT.apply(b, {'add': [{'owner': 'jason', 'item': own[0]}]})[0]
out, k = app._tattoos_apply(b1, {'add': [{'owner': 'jason', 'item': i} for i in own[:2]]}, app.policy_now())
check(k == 1, 'I: one the character has already is not counted', k)
e = None
try:
    app._tattoos_apply(b, {'add': [{'owner': 'jason', 'item': own[0]}], 'remove': [{'owner': 'jason', 'item': own[0]}]}, app.policy_now())
except app.Fail as x:
    e = x
check(e is not None and e.code == 'tattoo_refused', 'I: the same tattoo added and taken off in one edit is refused')

# G only the tattoos' add is let through
check(SI.item_over(7000, 1) is True and TT.items.item_over(7000, 1) is False and TT.items._State is SI._State,
      'G: Save Garage\'s items module keeps its limit for everything else')
app._tattoo_mod()
check(TT.items._mod is SI, 'G: asked again, the module is wrapped once')

print('%d passed, %d failed  (%.0f s)' % (ok, bad, time.time() - T0))
sys.exit(1 if bad else 0)
