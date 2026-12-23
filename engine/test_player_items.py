# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
# Astra XO. GPL-3.0.
"""2.1.17: the names players sent with item ids (the owner: "Please, whatever I'm sending you, put them with the names").
Jason's three medical dressings are "Bandage" with how bloody it is, 0x9BEF5C4C is "Very Bloody Bandage", and the five San4San
tattoos are in the Tattoo editor for Jason with their names and body parts, written and taken off the way a shop tattoo is.
On the 8 saves of testdata/learn. Run: python test_player_items.py"""
import glob, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pathlib import Path
import app, item_id, player_tattoos as PT

T0, P, F = time.time(), [0], [0]


def ok(c, what):
    if c:
        P[0] += 1
    else:
        F[0] += 1
        print('FAIL', what)


here = os.path.dirname(os.path.abspath(__file__))
saves = sorted(glob.glob(os.path.join(here, 'testdata', 'learn', 'save*.dat')))[:8]
ok(len(saves) == 8, 'the 8 learn saves are here')
TT, FE = app._tattoo_mod()
shop = next(o['id'] for o in TT.offer() if o['who'] == 'jason' and not o.get('player'))
WANT = {'0de1725f': ('Bandage', 'Clean'), '9dad11f8': ('Bandage', 'Slightly Bloody'), 'da428b22': ('Bandage', 'Bloody')}
for f in saves:
    b, s = Path(f).read_bytes(), Path(f).name
    for i, (name, tone) in WANT.items():
        r = item_id.lookup(b, 1, '0x' + i)
        ok((r.get('name'), r.get('tone'), r.get('ok')) == (name, tone, True), '%s %s: %r' % (s, i, (r.get('name'), r.get('tone'), r.get('ok'))))
    r = item_id.lookup(b, 1, '0x9BEF5C4C')
    ok(r.get('name') == 'Very Bloody Bandage', '%s 9bef5c4c: %r' % (s, r.get('name')))
    offer = {o['id']: o for o in TT.read(b)['offer']}
    for i, (who, name, zone) in PT.TATTOOS.items():
        o = offer.get(i)
        ok(o and (o['who'], o['name'], o['way']) == (who, name, 'experimental'), '%s %s offered: %r' % (s, i, o))
        ok(PT.ZONE[i] in app.TATTOO_ZONES, '%s zone %s' % (i, PT.ZONE[i]))
        mine, theirs = [], []
        for h, out in ((i, mine), (shop, theirs)):
            a, on = TT.apply(b, {'add': [{'owner': 'jason', 'item': '0x' + h}]})
            a2, on2 = TT.apply(a, {'add': [{'owner': 'jason', 'item': '0x' + h}]})
            back, off = TT.apply(a, {'remove': [{'owner': 'jason', 'item': '0x' + h}]})
            out += [len(a) - len(b), h in str(TT.read(a)['characters']['jason']), a2 == a, h in str(TT.read(back)['characters']['jason']), len(back) - len(b)]
        ok(mine[1] and mine[2], '%s %s added and read back once: %r' % (s, i, mine))
        ok(mine[0] == theirs[0] and mine[2:] == theirs[2:], '%s %s written and taken off as a shop tattoo: %r vs %r' % (s, i, mine, theirs))
        try:
            TT.apply(b, {'add': [{'owner': 'lucia', 'item': '0x' + i}]})
            ok(False, '%s %s refused for Lucia' % (s, i))
        except FE:
            ok(True, '')
print('\n%d passed, %d failed  (%.0f s)' % (P[0], F[0], time.time() - T0))
sys.exit(1 if F[0] else 0)
