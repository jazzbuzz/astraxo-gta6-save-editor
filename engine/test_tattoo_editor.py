# Written by lm3dptfy (https://github.com/lm3dptfy), GPL-3.0; changed by Astra XO.
# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these lines and every other credit in this file.
"""2026-12-13 Tattoo editor (Trial): Save Garage's tattoos (engine/sgx/tattoos.py, by NotHGM) through the app:
/api/tattoos reads each character's tattoos by name, /api/patch's 'tattoos' adds and takes off by name, twice = once.
Needs real saves (the editor's own downloads in this home folder), so it is not in CI_TESTS."""
import glob, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import app

ok = bad = 0
def check(c, what):
    global ok, bad
    if c: ok += 1; print('PASS', what)
    else: bad += 1; print('FAIL', what)

TT, FE = app._tattoo_mod()
check(app._tattoos_apply(b'x', None) == (b'x', 0) and app._tattoos_apply(b'x', {}) == (b'x', 0), 'no tattoos asked: the save as it was, 0')
try:
    app._tattoos_apply(b'not a save', {'add': [{'owner': 'lucia', 'item': '00000000'}]})
    check(False, 'a broken save is refused')
except app.Fail as e:
    check(e.code == 'tattoo_refused' and e.detail.startswith('Tattoos: '), 'a broken save is refused as tattoo_refused: ' + e.detail[:80])

saves = sorted(glob.glob(os.path.join(os.path.expanduser('~'), 'GTA6SaveEditor', 'consoles', '*', 'sessions', '*', 'dec', 'sdimg_SAVEDATASARC*', 'SARC*')),
               key=os.path.getmtime, reverse=True)[:12]
tried = 0
for f in saves:
    b = open(f, 'rb').read()
    r = TT.read(b)
    if r['problem'] or any(c['problem'] for c in r['characters'].values()):
        continue
    name = os.path.basename(f)
    offer = {w: [o['id'] for o in r['offer'] if o['who'] == w and o['shelf'] and o['id'] not in r['characters'][w]['have']] for w in TT.WHO}
    add = [{'owner': 'jason', 'item': offer['jason'][0]}, {'owner': 'lucia', 'item': offer['lucia'][0]}]
    new, n = app._tattoos_apply(b, {'add': add})
    r2 = TT.read(new)
    check(n == 2 and all(r2['characters'][x['owner']]['have'].get(x['item'], {}).get('worn') for x in add)
          and all(set(r['characters'][w]['have']) <= set(r2['characters'][w]['have']) for w in TT.WHO),
          '%s: one tattoo added for each, both owned and worn after, none of the old ones lost' % name)
    again, n2 = app._tattoos_apply(new, {'add': add})
    check(again == new and n2 == 0, '%s: adding them again changes nothing' % name)
    back, n3 = app._tattoos_apply(new, {'remove': add})
    r3 = TT.read(back)
    check(n3 == 2 and all({w: set(c['have']) for w, c in r3['characters'].items()}[w] == set(r['characters'][w]['have']) for w in TT.WHO),
          '%s: taking them off again leaves each character with the tattoos it had' % name)
    import money
    money.scan(back)
    check(True, '%s: the save still reads (money.scan)' % name)
    tried += 1
    if tried >= 2:
        break
check(tried >= 1, 'tried on %d real saves' % tried)

real_find = app._find_slot
try:
    app._find_slot = lambda f: None
    try:
        app.tattoos_read('nope')
        check(False, 'an unknown slot is refused')
    except app.Fail as e:
        check(e.code == 'bad_slot', '/api/tattoos: an unknown slot is bad_slot')
finally:
    app._find_slot = real_find

print('%d passed, %d failed' % (ok, bad))
sys.exit(1 if bad else 0)
