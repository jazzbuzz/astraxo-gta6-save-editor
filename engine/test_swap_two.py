# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
"""Two Save Swaps in one upload (owner's question 2026-12-04): swap one save into slot A and another into slot B of the
same PS5 user, then edit A; both stay prepared, each with its own swapped game, and both are in the transfer library
that Upload sends. No PS5, no network: GarlicSaves' encrypt and the transfer-library import are stood in, the session
is a scratch copy of a real download, and the sources are read only. Also job_swap_many ("Pick several"). Run: python engine/test_swap_two.py"""
import glob, json, os, shutil, sys, tempfile
from pathlib import Path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import app, money
# 2.1.23: Velocity is on by default since 2.1.21; these checks stand in for GarlicSaves, so Velocity is off here, in a switch
# file of this test's own (as test_no_key; never the real api.vty.dev, never the project's data folder)
import tempfile as _tf
app.VELOCITY_FILE = __import__('pathlib').Path(_tf.mkdtemp(prefix='gse-vty-')) / 'velocity.json'
app.VELOCITY_FILE.write_text('{"on": false}', 'utf-8')

PASS, FAIL = [], []
def check(ok, name, detail=''):
    (PASS if ok else FAIL).append(name)
    print(('PASS ' if ok else 'FAIL ') + name + ('' if ok else '  %r' % (detail,)))

home = Path.home() / 'GTA6SaveEditor' / 'consoles'
sess_src = next((Path(p) for p in sorted(glob.glob(str(home / '*' / 'sessions' / '*')), reverse=True)
                 if len(list((Path(p) / 'dec').glob('sdimg_SAVEDATASARC000[0-4]'))) >= 3), None)
if not sess_src:
    print('SKIP: no download with 3 manual saves on this PC'); sys.exit(0)
tmp = Path(tempfile.mkdtemp(prefix='swap2-'))
try:
    sess = tmp / 'sess'
    targets = sorted((sess_src / 'dec').glob('sdimg_SAVEDATASARC000[0-4]'))[:2]
    for d in targets:
        shutil.copytree(d, sess / 'dec' / d.name)
    slots = [app.read_slot(d.name, sess / 'dec' / d.name) for d in targets]
    check(all(not s['locked'] and s['items'] for s in slots), 'two readable target saves', [s['file'] for s in slots])
    # two different sources from other downloads (read only)
    srcs, seen = [], {(sess / 'dec' / d.name / s['inner']).read_bytes() for d, s in zip(targets, slots)}
    for p in sorted(glob.glob(str(home / '*' / 'sessions' / '*' / 'dec' / 'sdimg_SAVEDATASARC*' / 'SARC*')), reverse=True):
        b = Path(p).read_bytes()
        if b in seen or len(b) < 100000:
            continue
        try:
            items = money.scan(b)['items']
        except money.SaveError:
            continue
        # 0.8.5e: a source with a money row that takes +1000 (the edit below needs one; a new game's first saves, as the
        # owner downloaded on 2026-12-09, have none yet)
        if not any(i['kind'] in ('cash', 'bank', 'savings') and (i.get('max') is None or i['value'] + 1000 <= i['max']) for i in items):
            continue
        seen.add(b)
        srcs.append({'id': 'src%d' % len(srcs), 'user': 'Friend', 'subtitle': 'Source %d' % len(srcs), 'file': Path(p).parent.name,
                     'path': p, 'progress': None, 'title': None, 'region': None})
        if len(srcs) == 2:
            break
    check(len(srcs) == 2, 'two different source saves')
    imported, encrypted = [], []
    def fake_encrypt(z, account, out, on_status=None):
        encrypted.append(Path(out).name); Path(out).parent.mkdir(parents=True, exist_ok=True); shutil.copy(z, out); return out
    app.G.encrypt = fake_encrypt
    app.run_tool = lambda args, *a, **k: imported.append(args[4]) or ''
    app.swap_sources = lambda limit=None: srcs
    app.DATA = tmp / 'data'          # 0.8.8: the own save kept before a swap goes here, never to the editor's data folder
    app.STATE.update(session=str(sess), slots=slots, user={'id': 'u1', 'name': 'Player'}, entryId=1, readyToUpload=False)
    a, b = slots
    app.job_swap('src0', a['file'])
    app.job_swap('src1', b['file'])
    check(a['modified'] and b['modified'] and app.STATE['readyToUpload'], 'both saves prepared after two swaps')
    check(a['swappedFrom']['subtitle'] == 'Source 0' and b['swappedFrom']['subtitle'] == 'Source 1', 'each save has its own swap')
    ra, _, _ = app._repad(Path(srcs[0]['path']).read_bytes()); rb, _, _ = app._repad(Path(srcs[1]['path']).read_bytes())
    check(Path(a['base']).read_bytes() == ra and Path(b['base']).read_bytes() == rb, 'each swapped game waits for upload, byte for byte')
    check(imported == [a['file'], b['file']] and encrypted == [a['file'], b['file']], 'both went into the transfer library', imported)
    # editing save A afterwards keeps B's swap, and A's edit starts from A's swapped game
    # 0.6.4: a money row with room for +1000 (the owner's newest saves already hold the most cash, and +1000 there is no
    # change at all: the test stopped at no_change); the check below is the same
    cash = next((i for i in a['items'] if i['kind'] in ('cash', 'bank', 'savings') and (i.get('max') is None or i['value'] + 1000 <= i['max'])), None)
    check(cash is not None, 'save A has a money row with room for +1000', [(i['kind'], i['value'], i.get('max')) for i in a['items'] if i['kind'] in ('cash', 'bank', 'savings')])
    app.job_patch(a['file'], [dict(cash, newValue=cash['value'] + 1000)])
    check(a['modified'] and b['modified'] and b['swappedFrom']['subtitle'] == 'Source 1', 'editing save A keeps save B swapped')
    check([c['kind'] for c in a['changes']][:1] == ['swap'] and len(a['changes']) >= 2, 'save A: swap + the edit', a['changes'])
    check(imported == [a['file'], b['file'], a['file']], 'save A re-imported, save B left as it was', imported)
    sfo_b = app.sfo_fields(sess / 'mod' / b['file'] / 'sce_sys' / 'param.sfo')
    check(sfo_b.get('SUBTITLE') == 'Source 1', 'save B shows the swapped name in the Load menu', sfo_b.get('SUBTITLE'))
    # ---- job_swap_many: "Pick several" (2026-12-04): both swaps in one job, checks before the first swap starts
    sess2 = tmp / 'sess2'
    for d in targets:
        shutil.copytree(d, sess2 / 'dec' / d.name)
    slots2 = [app.read_slot(d.name, sess2 / 'dec' / d.name) for d in targets]
    app.STATE.update(session=str(sess2), slots=slots2, readyToUpload=False)
    imported.clear()
    for bad, code in (([{'source': 'src0', 'slot': slots2[0]['file']}, {'source': 'src1', 'slot': slots2[0]['file']}], 'bad_slot'),
                      ([{'source': 'src0', 'slot': slots2[0]['file']}, {'source': 'src1', 'slot': 'sdimg_NOPE'}], 'bad_slot'),
                      ([{'source': 'src0', 'slot': s['file']} for s in slots2] * 2, 'bad_request'), ([], 'bad_request')):
        try:
            app.job_swap_many(bad); check(False, 'refused: %s' % code)
        except app.Fail as e:
            check(e.code == code and not imported and not any(x['modified'] for x in slots2), 'refused before any swap: %s' % code, (e.code, imported))
    app.job_swap_many([{'source': 'src0', 'slot': slots2[0]['file']}, {'source': 'src1', 'slot': slots2[1]['file']}])
    check(all(x['modified'] for x in slots2) and imported == [x['file'] for x in slots2], 'swap_many: both saves swapped in one job', imported)
    check(Path(slots2[0]['base']).read_bytes() == ra and Path(slots2[1]['base']).read_bytes() == rb, 'swap_many: each save got its own game')
    imported.clear()
    app.job_swap_many([{'source': 'src0', 'slot': slots2[0]['file']}, {'source': 'src0', 'slot': slots2[1]['file']}])
    check(imported == [slots2[1]['file']] and Path(slots2[1]['base']).read_bytes() == ra, 'swap_many: a save that holds that game already is skipped, the other goes on', imported)
finally:
    shutil.rmtree(tmp, ignore_errors=True)
print('%d/%d passed' % (len(PASS), len(PASS) + len(FAIL)))
sys.exit(1 if FAIL else 0)
