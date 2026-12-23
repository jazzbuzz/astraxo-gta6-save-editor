# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
"""Weapon variants on every save of the account (2026-12-05 Trial): after the variants fix on the picked save,
app._variants_other_saves fixes every other unlocked save of the same PS5 account that still hides variants (autosave
too), starting from what is already prepared for it, and leaves the rest alone. Uses saves on this PC read only; the
lock-and-import step (_import_slot, a GarlicSaves job) is replaced by a recorder, so nothing is sent anywhere.
Run: python engine/test_variants_all.py"""
import hashlib
import os
import shutil
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import app  # noqa: E402
import neon_variants as nv  # noqa: E402

PASS, FAIL = [], []


def check(ok, name, detail=''):
    (PASS if ok else FAIL).append(name)
    if not ok:
        print('FAIL', name, detail)


def saves():
    roots = [Path.home() / 'GTA6SaveEditor', Path.home() / 'Documents' / 'GTA VI Saves']
    seen = set()
    for root in roots:
        for dp, _, fn in os.walk(root):
            if '.secrets' in dp:
                continue
            for f in fn:
                p = Path(dp) / f
                try:
                    if p.stat().st_size < 100000 or p.open('rb').read(4) != b'JSAV':
                        continue
                    b = p.read_bytes()
                except OSError:
                    continue
                h = hashlib.sha1(b).hexdigest()
                if h not in seen:
                    seen.add(h)
                    yield p, b


hidden, shown = [], []
for p, b in saves():
    st = nv.read(b)['state']
    if st == 'hidden' and len(hidden) < 3:
        hidden.append(b)
    elif st in ('shown', 'none') and len(shown) < 1:
        shown.append(b)
    if len(hidden) == 3 and shown:
        break
check(len(hidden) == 3 and len(shown) == 1, 'saves on this PC: 3 that hide variants and 1 that does not', (len(hidden), len(shown)))

tmp = Path(tempfile.mkdtemp(prefix='varall-'))
try:
    def slot(name, data, account='aa11', locked=False):
        d = tmp / 'dec' / name
        (d / 'sce_sys').mkdir(parents=True)
        inner = 'memory.dat' if name == 'sdimg_sce_sdmemory' else name.replace('sdimg_SAVEDATA', '')
        (d / inner).write_bytes(data)
        return {'file': name, 'inner': inner, 'dir': str(d), 'account': account, 'items': [], 'modified': False,
                'changes': [], 'locked': locked}

    picked = slot('sdimg_SAVEDATASARC0004', hidden[0])
    auto = slot('sdimg_sce_sdmemory', hidden[1])
    other = slot('sdimg_SAVEDATASARC0000', hidden[2])
    fine = slot('sdimg_SAVEDATASARC0001', shown[0])
    locked = slot('sdimg_SAVEDATASARC0002', hidden[1], locked=True)
    stranger = slot('sdimg_SAVEDATASARC0003', hidden[2], account='bb22')
    # SARC0000 already has an earlier edit prepared: the fix must start from that prepared file
    prepared = nv.apply(hidden[2])[0]                    # stand-in for "an earlier edit" (any bytes the editor wrote)
    mod = tmp / 'sess' / 'mod' / Path(other['dir']).name
    mod.mkdir(parents=True)
    (mod / other['inner']).write_bytes(hidden[2])         # the earlier edit left the variants hidden
    other.update(modified=True, changes=[{'kind': 'bank', 'from': 1, 'to': 2}])

    app.STATE['slots'] = [picked, auto, other, fine, locked, stranger]
    app.STATE['session'] = str(tmp / 'sess')
    got = []
    app._import_slot = lambda s, data, changes, *a, **k: got.append((s['file'], data, changes))
    app._variants_other_saves(picked)

    names = [g[0] for g in got]
    check(sorted(names) == ['sdimg_SAVEDATASARC0000', 'sdimg_sce_sdmemory'], 'the autosave and the other hiding save of the account are fixed', names)
    check('sdimg_SAVEDATASARC0004' not in names, 'the picked save is not done twice')
    check('sdimg_SAVEDATASARC0001' not in names, 'a save with nothing hidden is left alone')
    check('sdimg_SAVEDATASARC0002' not in names, 'a locked save is left alone')
    check('sdimg_SAVEDATASARC0003' not in names, 'a save of another account is left alone')
    for name, data, changes in got:
        check(nv.read(data)['state'] == 'shown', '%s: nothing hidden after' % name)
        check(changes[-1] == {'kind': 'variants', 'from': 0, 'to': 1}, '%s: the change list names the variants fix' % name)
    o = next(g for g in got if g[0] == 'sdimg_SAVEDATASARC0000')
    check(o[1] == prepared and o[2][0] == {'kind': 'bank', 'from': 1, 'to': 2}, 'a save with an earlier edit keeps it (fixed from the prepared file)')

    # a save that fails is skipped, the others still go
    got.clear()
    bad = slot('sdimg_SAVEDATASARC0006', b'JSAV' + b'\0' * 200000)
    app.STATE['slots'] = [picked, bad, auto]
    app._variants_other_saves(picked)
    check([g[0] for g in got] == ['sdimg_sce_sdmemory'], 'a broken save is skipped, the autosave is still fixed', [g[0] for g in got])

    # a save that would be too big for its PS5 slot is skipped (the same size check as any edit), the others still go
    got.clear()
    sized, real_size = [], app._check_size
    def too_big(s, data):
        sized.append(s['file'])
        if s['file'] == 'sdimg_sce_sdmemory':
            raise app.Fail('file_too_big', 'test')
    app._check_size = too_big
    app.STATE['slots'] = [picked, auto, other]
    app._variants_other_saves(picked)
    app._check_size = real_size
    check(sorted(sized) == ['sdimg_SAVEDATASARC0000', 'sdimg_sce_sdmemory'] and [g[0] for g in got] == ['sdimg_SAVEDATASARC0000'],
          'size check: every fixed save is checked; one too big is skipped, the other still fixed', (sized, [g[0] for g in got]))

    # job_patch calls it only for a variants change that raises the value
    calls = []
    app._variants_other_saves = lambda s: calls.append(s['file'])
    app._patch_one = lambda s, ch, pol=None, oe=None: None
    app.check_changes = lambda s, ch, pol: None
    app.STATE['slots'] = [picked, auto]
    app.job_patch('sdimg_SAVEDATASARC0004', [{'src': 'variants', 'inv': 0, 'idx': 0, 'value': 0, 'newValue': 1}])
    app.job_patch('sdimg_SAVEDATASARC0004', [{'src': 'bank', 'inv': 0, 'idx': 0, 'value': 1, 'newValue': 2}])
    check(calls == ['sdimg_SAVEDATASARC0004'], 'job_patch: only a variants change fixes the other saves', calls)
finally:
    shutil.rmtree(tmp, ignore_errors=True)

print('%d passed, %d failed' % (len(PASS), len(FAIL)))
sys.exit(1 if FAIL else 0)
