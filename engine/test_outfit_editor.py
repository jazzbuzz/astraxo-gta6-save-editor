"""0.7.6 Outfit editor (Trial): Save Garage's Custom Outfit Editor (engine/sgx, by NotHGM, GPL-3.0) inside our engine.

Runs on the decrypted saves on this PC (read only: every change is made in memory and never written to a file):
  A. the package: every engine/sgx module imports, and none of them replaces one of ours (money stays ours);
  B. read: both characters, 11 outfit slots each, on every save;
  C. a real write: what the character wears now goes into a free outfit slot; Save Garage reads it back the same,
     our own modules (neon_outfits, money, Save Doctor) still read the save, and the same edit again changes nothing;
  D. refusals, nothing written: the other character's piece, a piece the PS5 drops, two pieces at one place, an outfit
     with clothes and no name, a game slot;
  E. the app: _oe_apply logs and counts, a refusal is outfit_refused with a plain sentence, no edit = no change.
python engine/test_outfit_editor.py
"""
import glob
import os
import sys
import time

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


t0 = time.time()
import importlib
import pkgutil
import sgx
bad = []
for m in pkgutil.iter_modules(sgx.__path__):
    try:
        importlib.import_module('sgx.' + m.name)
    except Exception as e:                      # noqa: BLE001 - the test reports any failure
        bad.append((m.name, repr(e)[:120]))
check(not bad and len(list(pkgutil.iter_modules(sgx.__path__))) >= 80, 'A. every Save Garage module imports from engine/sgx', bad[:3])
import money
import neon_outfits
import save_doctor
check('sgx' not in money.__file__ and 'sgx' not in neon_outfits.__file__, 'A. our money and neon_outfits stay ours')
check(os.path.isfile(os.path.join(HERE, 'sgx', 'SOURCE.txt')) and 'NotHGM' in open(os.path.join(HERE, 'sgx', 'SOURCE.txt'), encoding='utf-8').read(),
      'A. engine/sgx/SOURCE.txt names Save Garage by NotHGM and its commit')
heads = [open(f, encoding='utf-8').readline() for f in glob.glob(os.path.join(HERE, 'sgx', '*.py')) if not f.endswith('__init__.py')]
check(heads and all('Save Garage module' in h and 'NotHGM' in h for h in heads), 'A. every copied module starts with the Save Garage line')

from sgx import outfiteditor as OE
from sgx import savedit
from sgx import garmentdrops

root = os.path.join(os.path.expanduser('~'), 'GTA6SaveEditor', 'consoles')
files, seen = [], set()
for f in sorted(glob.glob(os.path.join(root, '*', 'sessions', '*', 'dec', '*', '*')), reverse=True):
    if os.path.basename(f) != 'memory.dat' and not os.path.basename(f).startswith('SARC'):
        continue
    try:
        st = os.stat(f)
    except OSError:
        continue
    if (st.st_size, int(st.st_mtime)) in seen or st.st_size < 100000:
        continue
    seen.add((st.st_size, int(st.st_mtime)))
    files.append(f)
    if len(files) >= 12:
        break
check(len(files) >= 3, 'saves on this PC to test with', len(files))

reads, wrote = 0, None
for f in files:
    b = open(f, 'rb').read()
    try:
        r = OE.read(b)
    except savedit.SaveError as e:
        print('  (skipped %s: %s)' % (os.path.basename(f), e))
        continue
    cs = r['characters']
    if [c['key'] for c in cs] == ['lucia', 'jason'] and all(len(c['slots']) == 11 for c in cs if not c['problem']):
        reads += 1
    if wrote is None:
        for n, c in enumerate(cs):
            if c['problem']:
                continue
            free = [s['slot'] for s in c['slots'] if s['empty'] and s['slot'] != c['current']['slot']]
            kits = [[k['id'], k['state']] for k in c['current']['kits'] if k['owned']]
            if free and kits:
                wrote = (f, b, c['key'], free[0], kits)
                break
check(reads >= len(files) - 1 and reads >= 3, 'B. read: Lucia and Jason, 11 outfit slots each', '%d of %d' % (reads, len(files)))

check(wrote is not None, 'C. a save with a free outfit slot and owned clothes worn')
if wrote:
    f, b, who, slot, kits = wrote
    edit = {who: {'slots': {slot: {'kits': kits, 'label': 'cbe62f7c'}}}}
    check(OE.check(b, edit) == {who: {slot: []}}, 'C. check: no problem with what she/he wears now, in a free slot')
    nb, olog = OE.apply(b, edit)
    check(nb != b and len(olog) >= 1 and olog[-1]['what'] == 'outfits', 'C. apply writes the slot and logs it')
    r2 = OE.read(nb)
    s2 = next(s for c in r2['characters'] if c['key'] == who for s in c['slots'] if s['slot'] == slot)
    check(not s2['empty'] and sorted([k['id'], k['state']] for k in s2['kits']) == sorted(kits) and s2['labelName'] == 'Outfit',
          'C. read back: the same pieces, named "Outfit"')
    others = lambda r: [(c['key'], s['slot'], s['kits']) for c in r['characters'] for s in c['slots'] if not (c['key'] == who and s['slot'] == slot)]
    check(others(r2) == others(OE.read(b)), 'C. every other outfit slot is unchanged')
    nb2, log2 = OE.apply(nb, edit)
    check(nb2 == nb and not log2, 'C. the same edit again changes nothing')
    o = neon_outfits.read(nb)
    check(len(o) == 2 and all(len(x['outfits']['slots']) == 31 for x in o), 'C. our neon_outfits still reads the save (31 slots each)')
    d, d0 = save_doctor.scan(nb), save_doctor.scan(b)
    kinds = lambda r: sorted(str(x.get('kind') or x.get('id')) for x in r['problems'])
    check(d['ok'] and kinds(d) == kinds(d0), 'C. Save Doctor finds nothing new after the edit', (kinds(d0), kinds(d)))

    # D. refusals (nothing written)
    def refused(e2):
        try:
            OE.apply(b, e2)
        except savedit.SaveError as e:
            return str(e)
        return ''
    other = 'jason' if who == 'lucia' else 'lucia'
    r0 = OE.read(b)
    theirs = next((g for c in r0['characters'] if c['key'] == other for g in c['owned']), None)
    if theirs:
        check(refused({who: {'slots': {slot: {'kits': kits + [[theirs, '44e21c90']], 'label': 'cbe62f7c'}}}}) in ('not_compatible', 'unverified_garment', 'unowned_garment', 'slot_clash'),
              'D. the other character\'s piece is refused')
    drop = '%08x' % sorted(garmentdrops.DROPPED)[0]
    check(refused({who: {'slots': {slot: {'kits': kits + [[drop, '44e21c90']], 'label': 'cbe62f7c'}}}}) in ('garment_dropped', 'unverified_garment', 'slot_clash'),
          'D. a garment the PS5 drops is refused')
    check(refused({who: {'slots': {slot: {'kits': kits}}}}) == 'unnamed_outfit', 'D. clothes with no name are refused')
    check(refused({who: {'slots': {'9d26590d': {'kits': kits, 'label': 'cbe62f7c'}}}}) == 'not_offered', 'D. a game slot (the main outfit) is refused')

    # E. the app
    import app
    logs = []
    real_log = app.log
    app.log = lambda m: logs.append(m)
    try:
        nb3, n3 = app._oe_apply(b, edit)
        check(nb3 == nb and n3 == 1 and any('Outfit editor (Trial, Save Garage by NotHGM)' in m for m in logs), 'E. _oe_apply: same bytes, 1 slot, a log line crediting Save Garage')
        check(app._oe_apply(b, None) == (b, 0), 'E. no outfit edit: nothing changes')
        try:
            app._oe_apply(b, {who: {'slots': {slot: {'kits': kits}}}})
            check(False, 'E. a refusal becomes outfit_refused')
        except app.Fail as e:
            check(e.code == 'outfit_refused' and 'needs a name' in e.detail, 'E. a refusal becomes outfit_refused with a plain sentence', e.detail)
    finally:
        app.log = real_log

print('%d passed, %d failed (%.0f s)' % (passed, failed, time.time() - t0))
sys.exit(1 if failed else 0)
