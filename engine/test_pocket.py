# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these lines and every other credit in this file.
"""2026-12-08 Pocket items (Trial): Save Garage's consumables (engine/sgx/consumables.py, by NotHGM) through the app:
/api/pocket reads, /api/patch's 'pocket' fills to the game's most (Adrenaline 3, Zombix 5 ...), never lowers, twice = once."""
import glob, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import app

ok = bad = 0
def check(c, what):
    global ok, bad
    if c: ok += 1; print('PASS', what)
    else: bad += 1; print('FAIL', what)

CN, FE = app._pocket_mod()
check(dict((k, m) for k, _, m in CN.CONSUMABLES)['adrenaline'] == 3 and dict((k, m) for k, _, m in CN.CONSUMABLES)['zombix'] == 5,
      'the most: Adrenaline 3, Zombix 5 (the game-written maxima Save Garage found)')
saves = sorted(glob.glob(os.path.join(os.path.expanduser('~'), 'GTA6SaveEditor', 'consoles', '*', 'sessions', '*', 'dec', 'sdimg_SAVEDATASARC*', 'SARC*')),
               key=os.path.getmtime, reverse=True)[:12]
tried = 0
for f in saves:
    b = open(f, 'rb').read()
    try:
        r = CN.read(b)
    except FE:
        continue
    if any(c['problem'] for c in r['characters']):
        continue
    # 2026-12-11: Save Garage 1.57.0 lists 5 experimental items too (consumables.EXPERIMENTAL): never filled here
    low = [(c['key'], x) for c in r['characters'] for x in c['consumables'] if x['state'] in ('add', 'raise') and not x['experimental']]
    if not low:
        continue
    try:
        new, n = app._pocket_apply(b, {'lucia': 'all', 'jason': 'all'})
    except app.Fail as e:          # 2026-12-08: a save already at the Items limit is refused, and says so (no write)
        check(e.code == 'pocket_refused' and 'too many items' in e.detail, 'a full save is refused with the Items limit: ' + os.path.basename(os.path.dirname(f)) + ' (' + e.detail + ')')
        continue
    tried += 1
    r2 = CN.read(new)
    after = {(c['key'], x['key']): x for c in r2['characters'] for x in c['consumables']}
    before = {(c['key'], x['key']): x for c in r['characters'] for x in c['consumables']}
    check(n == len(low) and all(after[k]['value'] == (v['value'] if v['experimental'] else max(v['value'], v['max'])) for k, v in before.items()),
          '%s: %d pocket items filled to the most, none lowered, none of the %d experimental ones written'
          % (os.path.basename(f), n, sum(v['experimental'] for v in before.values())))
    import money
    money.scan(new)
    check(True, '%s: the filled save still reads (money.scan)' % os.path.basename(f))
    again, n2 = app._pocket_apply(new, {'lucia': 'all', 'jason': 'all'})
    check(again == new and n2 == 0, 'filling again changes nothing')
    one, n1 = app._pocket_apply(b, {'jason': [x['id'] for x in r['characters'][1]['consumables'] if x['key'] == 'adrenaline']})
    a1 = {c['key']: {x['key']: x['value'] for x in c['consumables']} for c in CN.read(one)['characters']}
    check(a1['jason']['adrenaline'] == 3 and a1['lucia'] == {x['key']: x['value'] for x in r['characters'][0]['consumables']},
          'only Jason\'s Adrenaline picked: his goes to 3, Lucia\'s stay as they were')
    if tried >= 2:
        break
check(tried >= 1, 'tried on %d real saves' % tried)
# 2026-12-11: the five items Save Garage 1.57.0 marks experimental (it shows them only behind its Experimental switch)
exp = sorted(CN.EXP)
check(len(exp) == 5 and not set(exp) & set(CN.ORDER) and {CN.LABEL[h] for h in exp} >= {'Trauma Kit', 'First Aid Kit', 'Energy Bar', 'Pet Snacks x10'},
      'the 5 experimental items (Trauma Kit, First Aid Kit, Energy Bar, Veterinary Pills, Pet Snacks) are not in Save Garage\'s "all"')
real_find = app._find_slot
try:
    app._find_slot = lambda n: {'base': saves[0]} if n == 'POCKET-test' else None
    got = app.pocket_read('POCKET-test')
finally:
    app._find_slot = real_find
whole = CN.read(open(saves[0], 'rb').read())
check(all(len(c['consumables']) == len(CN.CONSUMABLES) and not any(x['experimental'] for x in c['consumables']) for c in got['characters'] if not c['problem'])
      and [[x for x in c['consumables'] if not x['experimental']] for c in whole['characters']] == [c['consumables'] for c in got['characters']]
      and any(x['experimental'] for c in whole['characters'] for x in c['consumables']),
      '/api/pocket lists the %d items Save Garage fills, not its experimental ones' % len(CN.CONSUMABLES))
b0 = open(saves[0], 'rb').read()
for h in exp:
    try:
        app._pocket_apply(b0, {'lucia': ['%08x' % h], 'jason': 'all'})
        check(False, 'an experimental item (%s) is refused' % CN.LABEL[h])
    except app.Fail as e:
        check(e.code == 'pocket_refused' and 'not offered' in e.detail, 'an experimental item (%s) is refused, not written (pocket_refused, not offered)' % CN.LABEL[h])
try:
    app._pocket_apply(b0, {'jason': ['0x%08X' % exp[0]]})
    check(False, 'an experimental item written as 0x and capitals is refused too')
except app.Fail as e:
    check(e.code == 'pocket_refused' and 'not offered' in e.detail, 'an experimental item written as 0x and capitals is refused too')
same, n0 = app._pocket_apply(b'xyz', None)
check(same == b'xyz' and n0 == 0, 'no pocket pick: nothing done')
try:
    app._pocket_apply(open(saves[0], 'rb').read(), {'lucia': ['deadbeef']})
    check(False, 'an item not offered is refused')
except app.Fail as e:
    check(e.code == 'pocket_refused' and 'not offered' in e.detail, 'an item not offered is refused (pocket_refused, a plain sentence)')
print('%d passed, %d failed' % (ok, bad))
sys.exit(1 if bad else 0)
