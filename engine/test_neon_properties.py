# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these lines and every other credit in this file.
"""Garages & properties (neon_properties, 2026-12-04): on every distinct decrypted save on this PC (read only, edits in
memory): read() never fails; giving every garage the save lacks gives a save that loads and reads all 17 owned, with
exactly the game's shape for each new garage (property under property_storage, container +1, garage_0N +2, the same
items and slots as game-written saves), new GUIDs under the save's own prefix and unused before, the unlock state at
least the owned one, propertiesowned + the number given, nothing else changed, and a second apply changes nothing;
money.scan offers the row and money.patch writes it. Run: python engine/test_neon_properties.py"""
import hashlib, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import money
import neon_properties as P
import neon_variants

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

M32, M64 = 0xffffffff, 0xffffffffffffffff
counts, gave, patched, waited = {}, 0, 0, 0
for p, b in saves():
    try:
        ents, secs, *_ = money._load(b)
    except money.SaveError:
        continue
    r = P.read(b)
    counts[r['state']] = counts.get(r['state'], 0) + 1
    if r['state'] != 'ok':
        continue
    check(len(r['garages']) == len(P.GARAGES), 'every garage listed', p)
    wait = [g['id'] for g in r['garages'] if g.get('wait')]          # 2026-12-14: the 1010 garage waits for its mission
    ocean = [g for g in r['garages'] if g['id'] == '1d285cdb']        # 1.2.5: no garage in the game (Save Garage 1.62.0)
    check(len(ocean) == 1 and ocean[0].get('notInGame') is True and bool(ocean[0].get('wait')) == (not ocean[0]['owned'])
          and not any(g.get('notInGame') for g in r['garages'] if g['id'] != '1d285cdb'),
          'the Ocean Beach Garage is marked not in the game, and waits while not owned', p)
    w1010 = [x for x in wait if x != '1d285cdb']
    check(w1010 in ([], ['6a1e2fa5']) and not any(g['owned'] for g in r['garages'] if g.get('wait')), 'only the 1010 garage (and Ocean Beach) wait', p)
    if w1010:
        waited += 1
        try:
            P.apply(b, w1010)
            check(False, 'the 1010 garage without its mission is refused', p)
        except P.PropertyError as e:
            check(str(e) == 'mission_first', 'the 1010 garage without its mission is refused', p)
    if not ocean[0]['owned']:
        try:
            P.apply(b, ['1d285cdb'])
            check(False, 'the Ocean Beach Garage is refused', p)
        except P.PropertyError as e:
            check(str(e) == 'not_in_game', 'the Ocean Beach Garage is refused', p)
    else:
        check(P.apply(b, ['1d285cdb']) == (b, []), 'an owned Ocean Beach Garage is skipped, nothing written', p)
    give = [g['id'] for g in r['garages'] if not g.get('wait')]
    lack = [g['id'] for g in r['garages'] if not g['owned'] and not g.get('wait')]
    if not lack:
        check(P.apply(b, give) == (b, []), 'nothing written when all owned', p)
        continue
    i_inv, i_st = money._sec(ents, money.SEC_INV), money._sec(ents, money.SEC_STAT)
    invs0 = money._invs(secs[i_inv])
    used0 = money._used_guids(invs0)
    m0 = money._rows(invs0[0], money.K_MAIN)
    store = [x for x in m0 if x[money.K_ITEM] & M32 == P.PROPERTY_STORAGE][0][money.K_GUID]
    st0 = money._stat_table(secs[i_st]).get((money.G_INT32, P.PROPERTIES_OWNED, 0, money.STORY))
    un0 = neon_variants._lists(ents, secs)
    out, log = P.apply(b, give)
    r2 = P.read(out)
    check(r2['state'] == 'ok' and r2['owned'] == len(P.GARAGES) - len(wait), 'all owned after', p)
    ents2, secs2, *_ = money._load(out)
    inv1 = money._invs(secs2[i_inv])[0]
    m1 = money._rows(inv1, money.K_MAIN)
    par = money._data(inv1.get(money.K_PARENTS))
    byg = {x[money.K_GUID]: x for x in m1}
    new = m1[len(m0):]
    check(m1[:len(m0)] == m0, 'old rows unchanged', p)
    check(len(new) == sum(1 + 2 * len(P.GARAGES[int(k, 16)][1]) for k in lack), 'row count', p)
    check(all(x[money.K_GUID] not in used0 for x in new), 'new GUIDs unused before', p)
    check(all((x[money.K_GUID] & M64) >> 32 == (store & M64) >> 32 for x in new), 'new GUIDs under the save prefix', p)
    for k in lack:
        pid = int(k, 16)
        prop = [x for x in new if x[money.K_ITEM] & M32 == pid and x[money.K_SLOT] & M32 == P.S_PROPERTY]
        ok = len(prop) == 1 and par[prop[0][money.K_PARENT]] == store
        if ok:
            g = prop[0][money.K_GUID]
            for j, (citem, cslot, gitem) in enumerate(P.GARAGES[pid][1]):
                c, gg = byg.get(P._s64(g + 1 + 2 * j)), byg.get(P._s64(g + 2 + 2 * j))
                ok = ok and c is not None and gg is not None and c[money.K_ITEM] & M32 == citem and \
                    c[money.K_SLOT] & M32 == cslot and par[c[money.K_PARENT]] == g and gg[money.K_ITEM] & M32 == gitem \
                    and gg[money.K_SLOT] & M32 == P.S_GARAGE and par[gg[money.K_PARENT]] == c[money.K_GUID]
        check(ok, 'game shape for each new garage', (p, k))
    un1 = neon_variants._lists(ents2, secs2)
    check(set(un0) == set(un1), 'unlock ids unchanged', p)
    check(all(un1[k][2] == un0[k][2] for k in un0 if '%08x' % k not in lack), 'other unlock states unchanged', p)
    check(all(un1[int(k, 16)][2] >= P.GARAGES[int(k, 16)][2] for k in lack if int(k, 16) in un1), 'owned state', p)
    st1 = money._stat_table(secs2[i_st]).get((money.G_INT32, P.PROPERTIES_OWNED, 0, money.STORY))
    check(st0 is None or st1[1] == st0[1] + len(lack), 'propertiesowned + given', p)
    changed = {i for i, (x, y) in enumerate(zip(secs, secs2)) if x != y}
    check(changed <= {i_inv, i_st} | {v[0] for v in un0.values()}, 'only inventory, stats and unlock lists', p)
    check(money._invs(secs2[i_inv])[1:] == invs0[1:], "Jason's inventory unchanged", p)
    check(P.apply(out, give) == (out, []), 'second apply changes nothing', p)
    gave += 1
    if patched < 3:
        rows = [i for i in money.scan(b)['items'] if i['kind'] == 'properties']
        check(len(rows) == 1 and rows[0]['value'] == r['owned'] and rows[0]['max'] == len(P.GARAGES) - (0 if ocean[0]['owned'] else 1),
              'scan offers the row (its max: the garages of the game, and Ocean Beach only when owned)', p)
        o2, l2 = money.patch(b, [dict(rows[0], newValue=len(P.GARAGES) - len(wait), ids=lack)])
        check(o2 == out and l2[-1]['what'] == 'properties' and l2[-1]['trial'] is True, 'patch writes the same save', p)
        one = lack[:1]
        o3, _ = money.patch(b, [dict(rows[0], newValue=rows[0]['value'] + 1, ids=one)])
        check(P.read(o3)['owned'] == r['owned'] + 1, 'patch gives one by name', p)
        patched += 1

try:
    P.apply(next(iter(saves()))[1], ['12345678'])
    check(False, 'unknown id refused')
except P.PropertyError:
    check(True, 'unknown id refused')
check(gave > 0, 'at least one save was given garages', counts)
check(waited > 0, 'at least one save where the 1010 garage waits', counts)
print('saves by state:', counts, 'given:', gave)
print('%d passed, %d failed' % (len(PASS), len(FAIL)))
sys.exit(1 if FAIL else 0)
