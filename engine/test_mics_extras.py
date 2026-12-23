# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these lines and every other credit in this file.
"""The six.mics.dev extras (2026-12-10 Trial): the 2 rows of engine/neon/garments_extra.json with src six.mics.dev, ids
that site marks as in that character's wardrobe and that real saves on this PC own. On real saves (Documents/GTA VI
Saves, then testdata/outfits): each is in the 'garments' row (a trial, never part of "All clothing" or Max), can be
picked, is written into the wardrobe in its slot, reads back with the existing readers (garments, wardrobe_list, scan),
its record undoes it; a save that owns it already is left as it is (the pick is stale_item, the bytes do not change);
the locks still refuse what they refused (dropped pieces, Mud Club stall pieces before Thrillbillies).
Run: python -I engine/test_mics_extras.py"""
import hashlib, os, random, sys
from pathlib import Path
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import money as M
import neon_outfits as O
import save_doctor as SD
from sgx import equip

PASS, FAIL = [], []
def check(ok, name, detail=''):
    (PASS if ok else FAIL).append(name)
    if not ok:
        print('FAIL', name, detail)


def refused(code, f, *a, **k):
    try:
        f(*a, **k)
    except M.SaveError as e:
        return str(e) == code or getattr(e, 'code', None) == code or code in str(e)
    return False


def saves():
    """Real saves: Documents/GTA VI Saves (game-written saves users sent) and the copies in testdata/outfits."""
    seen = set()
    for root in (Path.home() / 'Documents' / 'GTA VI Saves', Path(HERE).parent / 'testdata' / 'outfits'):
        for dp, _, fn in os.walk(root):
            if '.secrets' in dp:
                continue
            for f in sorted(fn):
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
                    yield p.name, b


WANT = {0x4a19048d: (1, 0x2d09b655), 0x4de8a2c7: (1, 0x671df70d)}     # Jason's towel and safety shades
cat = O.catalog()
MG = [g for g in cat['garments'] if g.get('src') == 'six.mics.dev']
check({g['item']: (O.WHO.index(g['character']), g['slot']) for g in MG} == WANT, 'the 2 six.mics.dev extras, each with its character and slot')
# their pictures: by the site's id list (clothes_ids.json; not hash-checked, as the reviewer noted)
check(all(M.joaat('garment_s01_' + g['code']) == g['item'] for g in MG), 'each item = joaat(garment_s01_<code>)')
check(not set(WANT) & (cat['dropped'] | set(equip.HIDES['lucia']) | set(equip.HIDES['jason'])), 'none dropped by a PS5, none hiding an outfit')
IDX = {}
for n in (0, 1):
    gc = O.garment_catalog(n)
    for g in gc:
        if g['item'] in WANT:
            IDX[g['item']] = g['i']
            check(g['src'] == 'neon' and g['trial'] and not g['dropped'] and g['slot'] == WANT[g['item']][1] and WANT[g['item']][0] == n,
                  '%08x: in %s\'s list, a trial, its slot' % (g['item'], O.WHO[n]))
    unl = {i & 0xffffffff for i, _ in M.unlocks()['wardrobe'][str(n)]}
    check(not unl & set(WANT), '%s: none is in unlocks.json, so never in money\'s "All clothing" row (Max of the extras is the page\'s select-all, below)' % O.WHO[n])
check(set(IDX) == set(WANT), 'both are in the list')
# the 0.6.5 rule for extras (the lead, 2026-12-10): no story piece, no hideout watch, no Mud Club stall piece
check(not any(O.garment_catalog(1)[IDX[i]]['story'] or O.garment_catalog(1)[IDX[i]]['watch'] for i in WANT)
      and not set(WANT) & (M.STORY_GARMENTS | M.LUXURY_WATCHES | cat['story'] | cat['watch'] | M.STALL_GARMENTS[0] | M.STALL_GARMENTS[1]),
      'neither is a story piece, a watch or a stall piece')

random.seed(5)
done_new = {i: 0 for i in WANT}
done_own = {i: 0 for i in WANT}
stall_seen = dropped_seen = 0
for name, b in saves():
    if all(v >= 3 for v in done_new.values()) and all(v >= 2 for v in done_own.values()) and stall_seen and dropped_seen:
        break
    try:
        ents, secs, gaps, head, tail = M._load(b)
        rows = {(r['src'], r['inv']): r for r in O.unlock_rows(ents, secs)}
    except Exception:
        continue
    for item, (n, slot) in WANT.items():
        r = rows.get(('garment', n))
        if r is None:
            continue
        g0 = O.garments(b, n)
        own = {x['item'] for x in g0['rows'] if x['where'] == 'wardrobe'}
        ch = {'src': 'garment', 'inv': n, 'idx': 0, 'value': r['value'], 'newValue': r['value'] + 1, 'pick': [IDX[item]]}
        if item in own:
            if done_own[item] >= 2:
                continue
            e2, s2 = M._load(b)[:2]
            keep = list(s2)
            check(refused('stale_item', O.apply_changes, e2, s2, [ch], []) and s2 == keep,
                  '%s %s: owns %08x already: the pick is stale_item, nothing changes' % (name, O.WHO[n], item))
            nb, rec = O.apply(b, n, garments=[item])
            check(nb == b or rec['log'] == [] or all(x.get('added') in (0, None) for x in rec['log']),
                  '%s %s: adding %08x again adds nothing' % (name, O.WHO[n], item), rec['log'])
            done_own[item] += 1
            continue
        if done_new[item] >= 3:
            continue
        if item in M.STALL_GARMENTS[n] and M.stall_lock(ents, secs).get(n):
            continue
        s2 = list(secs)
        log = []
        dn = O.apply_changes(ents, s2, [ch], log)
        nb = M._rebuild(head, ents, s2, gaps, tail)
        g1 = O.garments(nb, n)
        new = [x for x in g1['rows'] if x['item'] == item]
        check(log == [{'what': 'garments', 'inv': n, 'added': 1}] and len(new) == 1 and new[0]['where'] == 'wardrobe' and new[0]['slot'] == slot
              and new[0]['code'] == O.garment_catalog(n)[IDX[item]]['code'],
              '%s %s: %08x written into the wardrobe in slot %08x' % (name, O.WHO[n], item, slot), new)
        others = lambda g: sorted((x['item'], x['slot'], x['where']) for x in g['rows'] if x['item'] != item)
        check(others(g1) == others(g0) and O.garments(nb, 1 - n)['rows'] == O.garments(b, 1 - n)['rows'],
              '%s %s: nothing else of either character changes' % (name, O.WHO[n]))
        # "Max everything" / Select all on the page (ui/app.js bulkOpen, built as test_max_clothes.select_all) adds it when open
        wl0 = O.wardrobe_list(b, n)
        sel = [x['i'] for x in wl0 if x['i'] >= r['first'] and not x['owned'] and not x['dropped'] and not x.get('locked') and not x['story'] and not x['watch']]
        check(IDX[item] in sel, '%s %s: %08x is in the page\'s select-all ("Max everything") pick' % (name, O.WHO[n], item))
        wl = O.wardrobe_list(nb, n)
        r1 = next(x for x in O.unlock_rows(*M._load(nb)[:2]) if x['kind'] == 'garments' and x['inv'] == n)
        check(wl[IDX[item]]['owned'] and r1['value'] == r['value'] + 1 and r1['max'] == r['max'],
              '%s %s: wardrobe_list and the garments row read it back as owned' % (name, O.WHO[n]))
        sc = M.scan(nb)
        wr0 = next((x for x in M.scan(b)['items'] if x.get('src') == 'wardrobe' and x['inv'] == n), None)
        wr1 = next((x for x in sc['items'] if x.get('src') == 'wardrobe' and x['inv'] == n), None)
        check(wr0 == wr1, '%s %s: the All clothing row (unlocks.json) is the same as before' % (name, O.WHO[n]))
        check(O.undo(nb, dn[n][0]) == b, '%s %s: its record undoes it byte for byte' % (name, O.WHO[n]))
        e3, s3 = M._load(nb)[:2]
        check(refused('stale_item', O.apply_changes, e3, list(s3), [dict(ch, value=r1['value'] - 1)], []),
              '%s %s: picking it again -> stale_item' % (name, O.WHO[n]))
        done_new[item] += 1
    # the locks refuse what they refused
    for n in (0, 1):
        r = rows.get(('garment', n))
        if r is None:
            continue
        gc = O.garment_catalog(n)
        own = {x['item'] for x in O.garments(b, n)['rows'] if x['where'] == 'wardrobe'}
        lock = M.stall_lock(ents, secs).get(n) or frozenset()
        st = next((g for g in gc if g['src'] == 'neon' and g['item'] in lock and g['item'] not in own and not g['dropped']), None)
        if st and stall_seen < 2:
            check(refused('stall_locked', O.apply_changes, ents, list(secs), [{'src': 'garment', 'inv': n, 'idx': 0, 'value': r['value'],
                  'newValue': r['value'] + 1, 'pick': [st['i']]}], []), '%s %s: a stall piece before Thrillbillies -> stall_locked' % (name, O.WHO[n]))
            stall_seen += 1
        dr = next((g for g in gc if g['dropped']), None)
        if dr and dropped_seen < 2:
            check(refused('garment_dropped', O.items_for, n, [dr['i']]), '%s %s: a dropped piece -> garment_dropped' % (name, O.WHO[n]))
            dropped_seen += 1
check(all(v >= 1 for v in done_new.values()), 'each piece written into at least one real save', done_new)
check(all(v >= 1 for v in done_own.values()), 'each piece found owned in at least one real save (left as it is)', done_own)
check(stall_seen >= 1 and dropped_seen >= 1, 'the locks were tried', (stall_seen, dropped_seen))
# 2026-12-11 review (test-honesty-4): the two guards of catalog(): no six.mics.dev row without wardrobe_ps5.json (its drop
# list: fail closed), and never one that list drops. A scratch copy of engine/neon in the temp folder; the repo is not written.
import json, shutil, tempfile
real_dir = O._neon_dir
def late_in(d):
    O._neon_dir = lambda: d
    O._CAT.clear()
    c = O.catalog()
    rows = {g['item'] for g in c['garments'] if g.get('src') == 'six.mics.dev'}
    lists = {g['item'] for n in (0, 1) for g in O.garment_catalog(n) if g['item'] in WANT}
    return c['ok'], rows, lists, len(c['garments'])
try:
    with tempfile.TemporaryDirectory(prefix='gse-mics-') as tmp:
        for f in os.listdir(real_dir()):
            if f.endswith('.json'):
                shutil.copy(os.path.join(real_dir(), f), tmp)
        ok, rows, lists, n_all = late_in(tmp)
        check(ok and rows == set(WANT) and lists == set(WANT), 'scratch copy of engine/neon: both extras load (the copy works)', (ok, rows, lists))
        with open(os.path.join(tmp, 'wardrobe_ps5.json'), encoding='utf-8') as f:
            w = json.load(f)
        drop_one = min(WANT)
        w['dropped'] = list(w['dropped']) + ['%08x' % drop_one]
        with open(os.path.join(tmp, 'wardrobe_ps5.json'), 'w', encoding='utf-8') as f:
            json.dump(w, f)
        ok, rows, lists, _ = late_in(tmp)
        check(ok and rows == set(WANT) - {drop_one} and lists == set(WANT) - {drop_one},
              'a six.mics.dev row the PS5 drop list names is never loaded, the other still is', (ok, rows, lists))
        os.remove(os.path.join(tmp, 'wardrobe_ps5.json'))
        ok, rows, lists, n_no = late_in(tmp)
        check(ok and 0 < n_no < n_all and not rows and not lists,
              'without wardrobe_ps5.json (no drop list): no six.mics.dev row at all (fail closed), the rest still loads', (ok, rows, lists, n_no, n_all))
finally:
    O._neon_dir = real_dir
    O._CAT.clear()
check(O.catalog()['ok'] and {g['item'] for g in O.catalog()['garments'] if g.get('src') == 'six.mics.dev'} == set(WANT),
      'after the scratch cases: the real catalog is back')
print('written:', {'%08x' % k: v for k, v in done_new.items()}, 'owned:', {'%08x' % k: v for k, v in done_own.items()})
print('%d passed, %d failed' % (len(PASS), len(FAIL)))
sys.exit(1 if FAIL else 0)
