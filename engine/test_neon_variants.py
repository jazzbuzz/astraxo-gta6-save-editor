"""Weapon variants shown in game (neon_variants, 2026-12-04): on every distinct decrypted save on this PC (read only,
edits in memory): read() never fails; apply() on a 'hidden' save gives a save that loads, reads 'shown', keeps every
other section byte for byte, changes only states of owned variants (each to old | 15), and a second apply() changes
nothing; 'shown' and 'none' saves are never written; money.scan offers the row and money.patch writes it; a damaged
list is refused. Run: python engine/test_neon_variants.py"""
import hashlib, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import money
import neon_variants as nv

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
            for f in fn:
                p = os.path.join(dp, f)
                try:
                    if os.path.getsize(p) < 100000:
                        continue
                    with open(p, 'rb') as fh:
                        if fh.read(4) != b'JSAV':
                            continue
                    b = open(p, 'rb').read()
                except OSError:
                    continue
                h = hashlib.sha1(b).hexdigest()
                if h not in seen:
                    seen.add(h)
                    yield p, b

def states(b):
    ents, secs, *_ = money._load(b)
    return nv._lists(ents, secs)

counts, hidden_done, patched = {}, 0, 0
for p, b in saves():
    try:
        money._load(b)
    except money.SaveError:
        continue
    r = nv.read(b)
    counts[r['state']] = counts.get(r['state'], 0) + 1
    check(r['state'] in ('hidden', 'shown', 'none', 'layout'), 'read state', p)
    if r['state'] in ('shown', 'none'):
        out, log = nv.apply(b)
        check(out == b and log == [], 'nothing written when nothing is hidden', p)
        continue
    if r['state'] != 'hidden':
        continue
    out, log = nv.apply(b)
    r2 = nv.read(out)
    check(r2['state'] == 'shown' and r2['hidden'] == 0, 'reads shown after apply', p)
    check(r2['owned'] == r['owned'] and r2['unlisted'] == r['unlisted'], 'owned and unlisted unchanged', p)
    check(len(log) == r['hidden'] and sorted(x['id'] for x in log) == sorted(r['ids']), 'log names the hidden ones', p)
    a, c = states(b), states(out)
    changed = {k for k in a if a[k][2] != c[k][2]}
    check(set(a) == set(c), 'no id added or removed', p)
    check(changed == {int(x, 16) for x in r['ids']}, 'only the hidden ones change', p)
    check(all(c[k][2] == a[k][2] | 15 for k in changed), 'each becomes old | 15', p)
    check(all(a[k][:2] == c[k][:2] for k in a), 'no id moved', p)
    e1, s1, *_ = money._load(b)
    e2, s2, *_ = money._load(out)
    secs_changed = {i for i, (x, y) in enumerate(zip(s1, s2)) if x != y}
    check(secs_changed <= {a[k][0] for k in changed}, 'other sections byte for byte', p)
    check(nv.apply(out) == (out, []), 'second apply changes nothing', p)
    hidden_done += 1
    if patched < 3:                                         # through the editor's own scan and patch
        rows = [i for i in money.scan(b)['items'] if i['kind'] == 'variants']
        check(len(rows) == 1 and rows[0]['value'] == 0 and rows[0]['hidden'] == r['hidden'], 'scan offers the row', p)
        o2, l2 = money.patch(b, [dict(rows[0], newValue=1)])
        check(o2 == out and l2[-1]['what'] == 'variants' and l2[-1]['trial'] is True, 'patch writes the same save', p)
        rows2 = [i for i in money.scan(o2)['items'] if i['kind'] == 'variants']
        check(len(rows2) == 1 and rows2[0]['value'] == 1, 'scan after: shown', p)
        patched += 1
    if hidden_done == 1:                                    # a damaged list is refused, nothing written
        ents, secs, gaps, head, tail = money._load(b)
        n = a[int(r['ids'][0], 16)][0]
        bad = secs[n].replace(b'"$0xd681b464":{"$content":"char_array","$data":[',
                              b'"$0xd681b464":{"$content":"char_array","$data":[999,', 1)
        secs2 = list(secs); secs2[n] = bad
        try:
            bb = money._rebuild(head, [list(e) for e in ents], secs2, gaps, tail)
            nv.apply(bb)
            check(False, 'damaged list refused')
        except money.SaveError:
            check(True, 'damaged list refused')

check(hidden_done > 0, 'at least one save with hidden variants was tested', counts)
print('saves by state:', counts)
print('%d passed, %d failed' % (len(PASS), len(FAIL)))
sys.exit(1 if FAIL else 0)
