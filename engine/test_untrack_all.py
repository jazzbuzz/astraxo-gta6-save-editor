# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
"""0.6.5 "Remove car trackers" (money.tracker_items / money.patch 'tracker', save_doctor.untrack_all), the owner on
2026-12-06: "tracker removal is confirmed not working by our users". Before, the switch only unlocked the mod shop's
removal of an advanced tracker (neon_tracker) and took no tracker out of any car. On every distinct decrypted save on this
PC (read only, edits in memory):
  * the row is there whenever a car has a tracker (also before Randy is met, where the unlock can't be written), with
    'cars' = Save Doctor's tracker findings and 'fixable' = those it can fix;
  * switching it on gives a save that loads, where no fixable car has a tracker any more (Save Doctor finds none of
    them), the cars it can't fix are still listed as before, the unlock is in where it was 'available', every section
    but the inventory, the vehicles and the three unlock sections keeps its bytes, and the row then reads done (value 1)
    unless a car it can't fix is left; switching it on again changes nothing;
  * a car's tracker words and rows are gone and every other part of its record stays (parts less the tracker words);
  * a save with nothing to do has no row or a done row, and patching it with value 1 is refused as stale or changes
    nothing.
2.1.5 (Trial): the switch also takes the aircraft or military tracker word out of the aircraft and military vehicles
Save Doctor lists ('miltrack'); for them exactly those words go, and none of them keeps one after.
Run: python engine/test_untrack_all.py   (2.1.5: --limit N stops after N saves were switched on, for a quick run)"""
import hashlib, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import money
import neon_tracker as nt
import neon_vehicles as nv
import save_doctor as sd
import vehicle_doctor as vdoc

PASS, FAIL = [], []


def check(ok, name, detail=''):
    (PASS if ok else FAIL).append(name)
    if not ok:
        print('FAIL', name, detail)


def saves():
    roots = [os.path.join(os.path.expanduser('~'), 'GTA6SaveEditor'),
             os.path.join(os.path.expanduser('~'), 'Documents', 'GTA VI Saves')]
    seen = set()
    for root in roots:
        for dp, _, fn in os.walk(root):
            if '.secrets' in dp:
                continue
            for f in sorted(fn):
                if f == 'config.json':                 # 2.1.5: never opened (the key file), whatever its size
                    continue
                p = os.path.join(dp, f)
                try:
                    if os.path.getsize(p) < 100000:
                        continue
                    with open(p, 'rb') as fh:
                        if fh.read(4) != b'JSAV':
                            continue
                        fh.seek(0)
                        b = fh.read()
                except OSError:
                    continue
                h = hashlib.sha1(b).hexdigest()
                if h not in seen:
                    seen.add(h)
                    yield p, b


def records(b):
    """{record key: parts} of every sound record, and {row guid: [tracker row items under it]}."""
    ents, secs, _, _, _ = money._load(b)
    st = nv._state(secs[money._sec(ents, money.SEC_INV)], secs[money._sec(ents, money.SEC_VEH)])
    recs = {r['key']: nv._parts_of(r['blob']) for r in st['recs'] if r['sound']}
    trows = {}
    for r in range(st['rows']):
        _, under = nv._rows_under(st, r)
        trows[st['cols']['guid'][r]] = sorted(x[0] for x in under or () if x[0] in nv.TRACKER_ROWS)
    return recs, trows


def tracker_secs(ents):
    return {money._sec(ents, money.SEC_INV), money._sec(ents, money.SEC_VEH)} | \
        {n for n, e in enumerate(ents) if e[0] in (nt.SEC_UNLOCK, nt.SEC_AO, nt.SEC_SCP)}


counts = {'saves': 0, 'rows': 0, 'with_cars': 0, 'too_early_cars': 0, 'patched': 0, 'cars_out': 0, 'left': 0, 'mil_out': 0}


def mil_left(b):
    """2.1.5: the ids of the aircraft and military vehicles Save Doctor can still take a military or aircraft tracker out of."""
    ents, secs, _, _, _ = money._load(b)
    st = nv._state(secs[money._sec(ents, money.SEC_INV)], secs[money._sec(ents, money.SEC_VEH)])
    return [p['id'] for p in vdoc.mil_trackers(st)[0] if p['fix']]
LIMIT = int(sys.argv[sys.argv.index('--limit') + 1]) if '--limit' in sys.argv else None
for p, b in saves():
    if LIMIT is not None and counts['patched'] >= LIMIT:
        break
    try:
        money._load(b)
    except money.SaveError:
        continue
    counts['saves'] += 1
    cars = sd.tracker_cars(b)
    fixable = [c for c in cars if c['fix']]
    try:
        st = nt.read(b)['state']
    except Exception:
        st = 'layout'
    rows = money.tracker_items(b)
    check(len(rows) <= 1, 'at most one tracker row', p)
    if cars:
        counts['with_cars'] += 1
        check(len(rows) == 1, 'a car with a tracker always gives the row (any story point)', p)
        if st == 'too_early':
            counts['too_early_cars'] += 1
    if not rows:
        check(not cars and st not in ('available', 'unlocked', 'done'), 'no row only when there is nothing to do', p)
        continue
    counts['rows'] += 1
    it = rows[0]
    check(it['kind'] == 'tracker' and it['name'] == 'Remove car trackers' and it['max'] == 1, 'row shape', p)
    check(it['cars'] == len(cars) and it['fixable'] == len(fixable) and it['carNames'] == [c['car'] for c in fixable],
          'row counts are Save Doctor\'s findings', p)
    check(it['value'] == (0 if (st == 'available' or fixable) else 1), 'value 0 exactly when something is to do', p)
    ch = [{'src': 'tracker', 'inv': 0, 'idx': 0, 'value': it['value'], 'newValue': 1}]
    if it['value'] == 1:
        try:
            out, log = money.patch(b, ch, {})
            check(out == b or not [x for x in log if x.get('what') in ('tracker', 'untrack')], 'done row changes nothing', p)
        except money.SaveError:
            check(True, 'done row: no change')
        continue
    recs0, trows0 = records(b)
    try:
        out, log = money.patch(b, ch, {})
    except money.SaveError as e:
        check(False, 'switching it on works', '%s %s' % (p, e))
        continue
    counts['patched'] += 1
    e0, s0, *_ = money._load(b)
    e1, s1, *_ = money._load(out)
    keep = tracker_secs(e0)
    check(len(e0) == len(e1) and all(a[0] == c[0] for a, c in zip(e0, e1)), 'same sections', p)
    check(all(s0[n] == s1[n] for n in range(len(s0)) if n not in keep), 'every other section byte for byte', p)
    after = sd.tracker_cars(out)
    check(not [c for c in after if c['fix']], 'no fixable car keeps a tracker', p)
    check(sorted(c['id'] for c in after) == sorted(c['id'] for c in cars if not c['fix']),
          'the cars it cannot fix are listed as before, nothing new', p)
    counts['cars_out'] += len(fixable)
    counts['left'] += len(after)
    if st == 'available':
        check(nt.read(out)['state'] == 'unlocked', 'unlock written where available', p)
    else:
        check(nt.read(out)['state'] == st, 'unlock state left as it was', p)
    ul = [x for x in log if x.get('what') == 'untrack']
    check((len(ul) == 1 and len(ul[0]['cars']) == len(fixable)) if fixable else not ul, 'log names each car', p)
    recs1, trows1 = records(out)
    check(set(recs0) == set(recs1), 'same records', p)
    for k, parts in recs0.items():
        if parts is None:
            continue
        want = [x for x in parts if x not in nv.TRACKER_PARTS] if any(
            c['id'] == 'tracker:%08x' % k and c['fix'] for c in cars) else parts
        # 2.1.5: an aircraft or military vehicle the switch untracks loses exactly its aircraft / military tracker words
        mil = any(c['id'] == 'miltrack:%08x' % k and c['fix'] for c in cars)
        if mil:
            want = [x for x in want if x & 0xffffffff not in vdoc.MIL_WORDS]
            counts['mil_out'] += 1
        check(recs1[k] == want, 'record parts: only the tracker words out', '%s %08x' % (p, k))
        check(not mil or len(want) < len(parts), '2.1.5: a military tracker found is one taken out', '%s %08x' % (p, k))
    check(not mil_left(out), '2.1.5: no aircraft or military vehicle the switch can untrack keeps its tracker word', p)
    check(set(trows1) == set(trows0), 'the same car rows', p)
    check(all(set(trows1[g]) <= set(trows0[g]) for g in trows1), 'no tracker row added', p)
    check(sum(map(len, trows0.values())) - sum(map(len, trows1.values())) == sum(c['rows'] for c in fixable),
          'exactly the fixed cars\' tracker rows taken out', p)
    again = money.tracker_items(out)
    check(again == [] or again[0]['value'] == (0 if after and [c for c in after if c['fix']] else 1),
          'row reads done after', p)
    if again and again[0]['value'] == 1:
        try:
            out2, log2 = money.patch(out, [{'src': 'tracker', 'inv': 0, 'idx': 0, 'value': 1, 'newValue': 1}], {})
            check(out2 == out or not [x for x in log2 if x.get('what') in ('tracker', 'untrack')], 'second time changes nothing', p)
        except money.SaveError:
            check(True, 'second time: no change')

check(counts['with_cars'] > 0 and counts['patched'] > 0 and counts['cars_out'] > 0, 'saves with tracker cars were tested', counts)
check(counts['mil_out'] > 0, '2.1.5: saves with a military or aircraft tracker were tested', counts)
print(counts)
print('%d passed, %d failed' % (len(PASS), len(FAIL)))
sys.exit(1 if FAIL else 0)
