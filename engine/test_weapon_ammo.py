# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
"""2026-12-08 (a user on Discord: "no ammo for coil shocker when I added it"): the Coil Shocker, the Arras Flasher (flare
gun) and the Molotov come with their ammo row when the editor adds them, as grenades and sticky bombs always did."""
import glob, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import money as M, neon_weapons as W
from money import joaat

ok = bad = 0
def check(c, what):
    global ok, bad
    if c: ok += 1; print('PASS', what)
    else: bad += 1; print('FAIL', what)

PAIRS = [('weaponspec_special_stungun_default', 'ammo_special_stun'), ('weaponspec_special_flaregun_default', 'ammo_special_flare'),
         ('weaponspec_thrown_molotov_default', 'ammo_molotov')]
for w, a in PAIRS:
    check(M.THROWN_AMMO.get(joaat(w)) == joaat(a) and joaat(a) in M.AMMO_CAP, '%s comes with %s (a known ammo type)' % (w, a))

saves = sorted(glob.glob(os.path.join(HERE, '..', 'testdata', '**', 'SARC000?'), recursive=True)
               + glob.glob(os.path.join(os.path.expanduser('~'), 'GTA6SaveEditor', 'consoles', '*', 'sessions', '*', 'dec', 'sdimg_SAVEDATASARC*', 'SARC*')))
done = set()
for f in saves:
    if len(done) == len(PAIRS):
        break
    b = open(f, 'rb').read()
    for nth in (0, 1):
        try:
            have = {g['id'] for g in W.guns(b, nth)['guns']}
            have_ammo = {int(x['hash'], 16) for x in W.guns(b, nth)['ammo']}
        except Exception:
            continue
        for w, a in PAIRS:
            if w in done or w in have or joaat(a) in have_ammo:
                continue
            try:
                new, rec = W.add(b, nth, [{'w': w}], allow_trial=True)
            except W.WeaponError as e:
                continue
            g = W.guns(new, nth)
            row = [x for x in g['ammo'] if int(x['hash'], 16) == joaat(a)]
            check(len(row) == 1 and row[0]['qty'] == M.AMMO_CAP[joaat(a)] and row[0]['underRoot'],
                  '%s picked on a save without its ammo: the ammo row is there too, full (%d), under the character' % (w, M.AMMO_CAP[joaat(a)]))
            back = W.undo(new, rec) if hasattr(W, 'undo') else None
            if back is not None:
                check(back == b, '%s: undo gives the save back byte for byte' % w)
            done.add(w)
check(len(done) == len(PAIRS), 'each of the %d was tried on a real save (%d)' % (len(PAIRS), len(done)))
print('%d passed, %d failed' % (ok, bad))
sys.exit(1 if bad else 0)
