# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these lines and every other credit in this file.
"""Weapon variants shown in game (neon_variants, 2026-12-04): on every distinct decrypted save on this PC (read only,
edits in memory): read() never fails; apply() on a 'hidden' save gives a save that loads, reads 'shown', keeps every
other section byte for byte, changes only states of owned variants (each to old | 15), and a second apply() changes
nothing; 'shown' and 'none' saves are never written; money.scan offers the row and money.patch writes it; a damaged
list is refused. 0.6.5 clothes (Save Garage #100): every owned garment of the wardrobe catalog listed at exactly 0 is
named ('clothesIds') and becomes 15; owned garments at another state, unowned ones, piercings and phone items never
change. Run: python engine/test_neon_variants.py"""
import hashlib, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import money
import neon_goldcamo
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

GARMENTS = nv._garments()
check(len(GARMENTS) > 4000 and not any(g['item'] in GARMENTS for n in (0, 1) for g in __import__('neon_outfits').garment_catalog(n)
                                       if g['slot'] in (0x5f8d7725, 0x6e6ba5fe, 0x20f5cbcb))
      and 0x28b9713f not in GARMENTS and 0xf31883a7 not in GARMENTS, 'garment set: the wardrobe catalog, no piercing, phone item or default piece')


def hidden_clothes(b, found):
    """the test's own count: owned wardrobe-catalog garments listed at exactly 0 (not a weapon variant)"""
    own = set().union(*neon_goldcamo.owned_clothes(b).values()) if neon_goldcamo.owned_clothes(b) else set()
    return {k for k in own & GARMENTS if k in found and found[k][2] == 0}


counts, hidden_done, patched, clothes_saves, clothes_total = {}, 0, 0, 0, 0
for p, b in saves():
    try:
        money._load(b)
    except money.SaveError:
        continue
    r = nv.read(b)
    counts[r['state']] = counts.get(r['state'], 0) + 1
    check(r['state'] in ('hidden', 'shown', 'none', 'layout'), 'read state', p)
    try:
        want_cl = hidden_clothes(b, states(b))
    except money.SaveError:
        want_cl = None
    if want_cl is not None and r['state'] != 'layout':
        check({int(x, 16) for x in r['clothesIds']} == want_cl and r['clothes'] == len(want_cl), 'clothes hidden at 0: exactly the owned ones', p)
    if r['state'] in ('shown', 'none'):
        check(r['clothes'] == 0 and r['hidden'] == 0, 'shown / none: nothing hidden', p)
        out, log = nv.apply(b)
        check(out == b and log == [], 'nothing written when nothing is hidden', p)
        continue
    if r['state'] != 'hidden':
        continue
    out, log = nv.apply(b)
    r2 = nv.read(out)
    check(r2['state'] in ('shown', 'none') and r2['hidden'] == 0 and r2['clothes'] == 0, 'reads shown after apply', p)
    check(r2['owned'] == r['owned'] and r2['unlisted'] == r['unlisted'], 'owned and unlisted unchanged', p)
    check(len(log) == r['hidden'] + r['clothes'] and sorted(x['id'] for x in log) == sorted(r['ids'] + r['clothesIds'])
          and all(x['kind'] == ('garment' if x['id'] in r['clothesIds'] else 'variant') for x in log), 'log names the hidden ones', p)
    a, c = states(b), states(out)
    changed = {k for k in a if a[k][2] != c[k][2]}
    var, cl = {int(x, 16) for x in r['ids']}, {int(x, 16) for x in r['clothesIds']}
    new = set(c) - set(a)                       # 0.7.4: owned variants in no list are added (state 15), nothing else
    check(not set(a) - set(c) and len(new) == r['missing'] and new <= var and all(c[k][2] == 15 for k in new)
          and all(c[k][0] == nv._list_secs(*money._load(out)[:2])[nv.list_for(k)] for k in new), 'no id removed; only missing variants added, at 15, in their list', p)
    var -= new
    check(changed == var | cl and not var & cl, 'only the hidden ones change', p)
    check(all(c[k][2] == a[k][2] | 15 for k in var), 'each variant becomes old | 15', p)
    check(all(a[k][2] == 0 and c[k][2] == 15 for k in cl), 'each hidden garment goes 0 -> 15', p)
    if cl:
        clothes_saves += 1
        clothes_total += len(cl)
    check(neon_goldcamo.owned_clothes(out) == neon_goldcamo.owned_clothes(b), 'the wardrobe rows are untouched', p)
    check(all(a[k][:2] == c[k][:2] for k in a), 'no id moved', p)
    e1, s1, *_ = money._load(b)
    e2, s2, *_ = money._load(out)
    secs_changed = {i for i, (x, y) in enumerate(zip(s1, s2)) if x != y}
    check(secs_changed <= {a[k][0] for k in changed} | {c[k][0] for k in new}, 'other sections byte for byte', p)
    check(nv.apply(out) == (out, []), 'second apply changes nothing', p)
    hidden_done += 1
    if patched < 3:                                         # through the editor's own scan and patch
        rows = [i for i in money.scan(b)['items'] if i['kind'] == 'variants']
        check(len(rows) == 1 and rows[0]['value'] == 0 and rows[0]['hidden'] == r['hidden'] and rows[0]['clothes'] == r['clothes']
              and rows[0]['name'] == 'Weapon variants + clothes shown in game', 'scan offers the row', p)
        o2, l2 = money.patch(b, [dict(rows[0], newValue=1)])
        check(o2 == out and l2[-1]['what'] == 'variants' and l2[-1]['trial'] is True, 'patch writes the same save', p)
        rows2 = [i for i in money.scan(o2)['items'] if i['kind'] == 'variants']
        check(len(rows2) == 1 and rows2[0]['value'] == 1, 'scan after: shown', p)
        patched += 1
    if hidden_done == 1:                                    # a damaged list is refused, nothing written
        ents, secs, gaps, head, tail = money._load(b)
        n = a[next(k for k in (int(x, 16) for x in r['ids'] + r['clothesIds']) if k in a)][0]   # 0.7.4: a listed one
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
check(clothes_saves > 0, 'at least one save with hidden clothes was tested', clothes_saves)
print('saves by state:', counts, '| saves with hidden clothes:', clothes_saves, 'clothes raised:', clothes_total)
print('%d passed, %d failed' % (len(PASS), len(FAIL)))
sys.exit(1 if FAIL else 0)
