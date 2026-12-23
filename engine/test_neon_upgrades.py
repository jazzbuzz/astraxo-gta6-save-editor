# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
"""Car upgrades (neon_upgrades, 2026-12-04): on every distinct decrypted save on this PC (read only, edits in memory):
read() never fails; giving every parked garage car every upgrade it can take gives a save that loads, reads every one
installed, with exactly the game's shape (a child row under the car's vehicle row in the model's slot, the word in the
record's section 1, length / section length / count / CRC right), new GUIDs under the save's prefix and unused before,
every other record and section byte for byte, and a second apply changes nothing; blocked slots and unknown keys are
refused; money.scan offers the row and money.patch writes it. A slot holds one part (2026-12-11): an upgrade beside another
part of its slot, with or without a row, is never offered, and no car ends up with two. Run: python engine/test_neon_upgrades.py"""
import hashlib, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import money
import struct, zlib
import neon_properties as P
import neon_upgrades as U
import neon_vehicles as nv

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
cp = nv.car_parts.load(nv._base())
SLOT_WORDS = {u: next(cp['members'][k] for k, v in cp['slots'].items() if v['suffix'] == U.UPGRADES[u][3]) for u in U.ORDER}   # every part of its slot
check(all(U.UPGRADES[u][2] in SLOT_WORDS[u] and len(SLOT_WORDS[u]) > 1 for u in U.ORDER), 'the parts of the three slots are known')
def in_slot(rec, u):
    return [w for w in U._words(rec['blob']) if w in SLOT_WORDS[u]]

counts, gave, patched, blocked_seen, emerus, no_row = {}, 0, 0, 0, 0, 0
for p, b in saves():
    try:
        ents, secs, *_ = money._load(b)
    except money.SaveError:
        continue
    r = U.read(b)
    counts[r['state']] = counts.get(r['state'], 0) + 1
    if r['state'] != 'ok':
        continue
    check(all(set(c['installed']) | set(c['canAdd']) | set(c['blocked']) == set(U.ORDER) and
              len(c['installed']) + len(c['canAdd']) + len(c['blocked']) == 3 for c in r['cars']), 'each upgrade in one group', p)
    blocked_seen += sum(len(c['blocked']) for c in r['cars'])
    _, st0 = U._ctx(b)
    alone = [(c, u) for c in U._cars(st0)[0] for u in U.ORDER if not c['slots'][u][1] and set(in_slot(c['rec'], u)) - {U.UPGRADES[u][2]}]
    check(all(u in c['blocked'] for c, u in alone), 'another part of the slot blocks the upgrade, also without a row', (p, [(hex(c['key']), u) for c, u in alone]))
    no_row += sum(not [x for x in nv._rows_under(st0, c['row'])[1] or [] if x[1] == c['slots'][u][0]] for c, u in alone)
    if not r['canAdd']:
        check(U.apply(b, 'all') == (b, []), 'nothing written when nothing to add', p)
        continue
    (e0, s0, _, _, _, i_inv, i_veh), st0 = U._ctx(b)
    cars0, _ = U._cars(st0)
    used0 = money._used_guids(st0['invs'])
    store = [x for x in money._rows(st0['invs'][0], money.K_MAIN) if x[money.K_ITEM] & M32 == P.PROPERTY_STORAGE][0][money.K_GUID]
    out, log = U.apply(b, 'all')
    r2 = U.read(out)
    check(r2['state'] == 'ok' and r2['canAdd'] == 0, 'nothing left to add', p)
    check([c['key'] for c in r2['cars']] == [c['key'] for c in r['cars']], 'same cars offered', p)
    check(all(set(c2['installed']) == set(c['installed']) | set(c['canAdd']) and c2['blocked'] == c['blocked']
              for c, c2 in zip(r['cars'], r2['cars'])), 'installed = before + added', p)
    (e1, s1, *_), st1 = U._ctx(out)
    changed = {i for i, (x, y) in enumerate(zip(s0, s1)) if x != y}
    check(changed <= {i_inv, i_veh}, 'only inventory and vehicles', p)
    check(st1['invs'][1:] == st0['invs'][1:], "Jason's inventory unchanged", p)
    check(st1['cols'] == st0['cols'], 'vehicle table unchanged', p)
    m0, m1 = money._rows(st0['invs'][0], money.K_MAIN), money._rows(st1['invs'][0], money.K_MAIN)
    check(m1[:len(m0)] == m0, 'old rows unchanged', p)
    new = m1[len(m0):]
    want_rows = sum(1 for c in cars0 for u in c['canAdd'] if not c['slots'][u][1])
    check(len(new) == want_rows, 'one row per missing row', p)
    check(all(x[money.K_GUID] not in used0 for x in new), 'new GUIDs unused before', p)
    check(all((x[money.K_GUID] & M64) >> 32 == (store & M64) >> 32 for x in new), 'new GUIDs under the save prefix', p)
    check(len({x[money.K_GUID] for x in m1}) == len(m1), 'GUIDs unique', p)
    par = money._data(st1['invs'][0].get(money.K_PARENTS))
    byg = {c['guid']: c for c in cars0}
    ok = True
    for x in new:
        c = byg.get(par[x[money.K_PARENT]])
        hit = [u for u in U.ORDER if c and U.UPGRADES[u][1] == x[money.K_ITEM] & M32 and U.slot_of(c['name'], u) == x[money.K_SLOT] & M32]
        ok = ok and c is not None and len(hit) == 1 and hit[0] in c['canAdd'] and x[money.K_QTY] == 1 and x.get(money.K_FLAG) is False
    check(ok, 'each new row: under its car, the model slot, the mod item', p)
    recs0, recs1 = {x['key']: x for x in st0['recs']}, {x['key']: x for x in st1['recs']}
    check(not [(k, u) for k, z in recs1.items() for u in U.ORDER if len(in_slot(z, u)) > 1], 'no car has two parts in one slot', p)
    todo = {c['key']: c for c in cars0 if c['canAdd']}
    for k, a in recs0.items():
        z = recs1[k]
        if k not in todo:
            check(z['blob'] == a['blob'] and z['crc'] == a['crc'], 'other records byte for byte', (p, k))
            continue
        w0, w1 = U._words(a['blob']), U._words(z['blob'])
        add = [U.UPGRADES[u][2] for u in U.ORDER if u in todo[k]['canAdd']]
        bl = z['blob']
        check(w1 == w0 + add, 'words appended in order', (p, k))
        check(struct.unpack_from('<I', bl, 0)[0] == len(bl) == len(a['blob']) + 4 * len(add) and
              struct.unpack_from('<I', bl, 30)[0] == 4 * len(w1) + 4 and struct.unpack_from('<I', bl, 38)[0] == len(w1) and
              z['crc'] & M32 == zlib.crc32(bl) and z['sound'] and z['parked'] and z['layout'] == U.GARAGE_FORM and
              bl[42 + 4 * len(w1):] == a['blob'][42 + 4 * len(w0):] and
              bl[4:30] == a['blob'][4:30] and bl[34:38] == a['blob'][34:38] and bl[40:42] == a['blob'][40:42] and bl[4:26] == a['blob'][4:26] and z['plate'] == a['plate'], 'record lengths, count, CRC, rest unchanged', (p, k))
    check(U.apply(out, 'all') == (out, []), 'second apply changes nothing', p)
    emerus += sum(1 for c in cars0 if c['name'] == 'emerus' and 'nitrous' in c['canAdd'])
    gave += 1
    if patched < 3:
        rows = [i for i in money.scan(b)['items'] if i['kind'] == 'upgrades']
        have = sum(len(c['installed']) for c in r['cars'])
        check(len(rows) == 1 and rows[0]['value'] == have and rows[0]['max'] == have + r['canAdd'], 'scan offers the row', p)
        picks = {c['key']: list(c['canAdd']) for c in r['cars'] if c['canAdd']}
        o2, l2 = money.patch(b, [dict(rows[0], newValue=rows[0]['max'], picks=picks)])
        check(o2 == out and l2[-1]['what'] == 'upgrades' and l2[-1]['trial'] is True, 'patch writes the same save', p)
        c1 = next(c for c in r['cars'] if c['canAdd'])
        o3, _ = money.patch(b, [dict(rows[0], newValue=rows[0]['value'] + 1, picks={c1['key']: c1['canAdd'][:1]})])
        r3 = U.read(o3)
        check(r3['canAdd'] == r['canAdd'] - 1 and c1['canAdd'][0] in [c for c in r3['cars'] if c['key'] == c1['key']][0]['installed'],
              'patch adds one by pick', p)
        try:
            money.patch(b, [dict(rows[0], newValue=rows[0]['value'] + 5, picks={c1['key']: c1['canAdd'][:1]})])
            check(False, 'wrong newValue refused', p)
        except money.SaveError:
            check(True, 'wrong newValue refused')
        patched += 1
    if gave == 1:
        c1 = next(c for c in r['cars'] if c['canAdd'])
        for bad, why in (({'12345678': ['turbo']}, 'unknown key refused'), ({c1['key']: ['wings']}, 'unknown upgrade refused')):
            try:
                U.apply(b, bad)
                check(False, why)
            except U.UpgradeError:
                check(True, why)
    for c in r['cars']:
        if c['blocked']:
            try:
                U.apply(b, {c['key']: c['blocked'][:1]})
                check(False, 'blocked slot refused', p)
            except U.UpgradeError as e:
                got = str(e), getattr(e, 'detail', None)
                check(got == ('slot_in_use', 'Car: ' + c['name'] + (' (%s)' % c['plate'] if c['plate'] else '')), 'blocked slot refused, and the car is named', (p, got))
            break

check(gave > 0, 'at least one save was given upgrades', counts)
check(no_row > 0, 'a car with another part of one of the slots and no row was among them')
print('saves by state:', counts, 'given:', gave, 'blocked seen:', blocked_seen, 'another part, no row:', no_row, 'emerus nitrous added:', emerus)
print('%d passed, %d failed' % (len(PASS), len(FAIL)))
sys.exit(1 if FAIL else 0)
