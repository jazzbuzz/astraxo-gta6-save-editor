# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these lines and every other credit in this file.
"""engine/bank.py (Trial, 2026-12-11): money that can be spent. The owner, with a picture of Save Garage's Money page:
"check save garage source how it works and make it same exactly".

On the real saves of this PC (testdata, engine/testdata; numbers only, no names are printed):
  R  the rows read: the same amounts and limits as Save Garage's own reader (engine/sgx/money.py), and what shops can
     spend is the game's own figure (stat 262 = spendable + pending) in the saves that have it in step
  B  the bank: every amount is exact, up to the safe maximum all of it can be spent, above it the own boxes are full and
     the game shows the rest; "Make it spendable" moves stuck money; nothing else in the save changes
  F  Family Savings, 3. cash, BuckMe pending and the bed stash
  P  through money.patch, as the page sends it, with other changes in the same Prepare; what is refused

  python -I -X utf8 engine/test_bank.py        (EDITOR_SAVES=<editor folder>: where testdata is, for a worktree;
                                                TEST_BANK=RFP: without the long part B)
"""
import json, os, struct, sys, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import bank
import money as M
from sgx import money as sgm

PASS = FAIL = 0
T0 = time.time()


def check(ok, what, got=None):
    global PASS, FAIL
    if ok:
        PASS += 1
    else:
        FAIL += 1
        print('FAIL', what, '' if got is None else got)


# ---- the saves: one of each different bank (the same playthrough is often there twice) ----
ROOT = Path(os.environ.get('EDITOR_SAVES') or HERE.parent)
files = sorted((ROOT / 'engine' / 'testdata').glob('**/*.dat')) + sorted((ROOT / 'testdata').glob('**/*.dat'))
SAVES, seen = {}, set()
for f in files:
    try:
        b = f.read_bytes()
        got = bank._read(b)
    except Exception:                            # not a save (a test keeps a broken one), or not one the game wrote whole
        continue
    key = tuple((x['kind'], x['inv'], x['value'], x.get('safe'), x.get('spend')) for x in got)
    if key not in seen:
        seen.add(key)
        SAVES['%s/%s' % (f.parent.name, f.stem[:6] if f.stem.startswith('save') else 'owner%d' % len(SAVES))] = (b, got)
check(len(SAVES) >= 12, 'at least 12 different saves are on this PC', len(SAVES))
one = lambda rows, kind, inv=0: next((x for x in rows if x['kind'] == kind and x['inv'] == inv), None)


def shape(b):
    """What every save the game wrote has: each main row once in Items, each ParentGuids entry used, the columns as long
    as each other, and the file ends as the game ends it."""
    ents, secs, gaps, head, tail = M._load(b)
    bad = []
    for n, inv in enumerate(M._invs(secs[M._sec(ents, M.SEC_INV)])[:2]):
        main = inv.get(M.K_MAIN) or {}
        cols = {k: M._data(main.get(k)) for k in (M.K_GUID, M.K_PARENT, M.K_ITEM, M.K_SLOT, M.K_QTY, M.K_FLAG)}
        size = len(cols[M.K_GUID])
        if any(len(c) != size for c in cols.values()):
            bad.append('columns %d' % n)
        if sorted(x >> 4 for x in M._data(inv.get(M.K_ITEMS)) if x & 15 == 1) != list(range(size)):
            bad.append('Items %d' % n)
        used = set(cols[M.K_PARENT])
        for k in M.K_SUBLISTS:
            used |= set(M._data((inv.get(k) or {}).get(M.K_PARENT)))
        if used != set(range(len(M._data(inv.get(M.K_PARENTS))))):
            bad.append('ParentGuids %d' % n)
        if len(set(cols[M.K_GUID])) != size:
            bad.append('Guids %d' % n)
    end = ents[-1][3] + ents[-1][4] + len(tail)
    if b[end:] != bytes(2 + (-(end + 2)) % 16):
        bad.append('end of the file')
    return bad


def figures(b, inv=0):
    """(stat 262, newest bank ledger balance, pending money) of a save."""
    i = sgm.scan(b)
    at = [v for s, o, v in zip(i['statIds'], i['statChars'], i['stats']) if s == i['statBases']['checking'] and o == inv + 1]
    return at[0] if at else None, (i['ledger_last'] or {}).get('balance'), i['pending_qty'].get(inv, 0)


def put(b, rows, wants, what):
    """bank.write with the checks every edit must pass -> (new bytes, its rows). wants: {(kind, inv): amount}."""
    out, log = bank.write(b, rows, [(one(rows, k, n), v) for (k, n), v in wants.items()])
    new = bank._read(out)
    for (k, n), v in wants.items():
        check(one(new, k, n)['value'] == v, '%s: %s is exactly %s' % (what, k, format(v, ',')), one(new, k, n)['value'])
    rest = lambda rs: [(x['kind'], x['inv'], x['value']) for x in rs if (x['kind'], x['inv']) not in wants]
    check(rest(new) == rest(rows), what + ': no other money changes', (rest(rows), rest(new)))
    bad = shape(out)
    check(not bad or bad == shape(b), what + ': the save is laid out as the game lays it out', bad)
    ents0, secs0, *_ = M._load(b)
    ents1, secs1, *_ = M._load(out)
    same = [e[0] for e, x, y in zip(ents0, secs0, secs1) if x != y]
    check([e[0] for e in ents0] == [e[0] for e in ents1] and set(same) <= {M.SEC_INV, M.SEC_STAT, M.SEC_LEDGER},
          what + ': only the inventory, the stats and the bank ledger are written', same)
    return out, new


# ---- R. what is read ----
step = game = 0
for name, (b, rows) in SAVES.items():
    his = sgm.scan(b)
    for kind in ('bank', 'savings', 'pending', 'stash', 'cash'):
        a, c = [x for x in rows if x['kind'] == kind], [x for x in his['items'] if x['kind'] == kind]
        check([(x['inv'], x['idx'], x['value'], x.get('safe', 20000)) for x in a] == [(x['inv'], x['idx'], x['value'], x['max']) for x in c],
              '%s: %s reads as in Save Garage' % (name, kind), (a, c))
        for x, y in zip(a, c):
            check(bool(x.get('empty')) == bool(y.get('empty')), '%s: %s empty or not' % (name, kind))
            if kind == 'bank':
                check(x['wrongBoxes'] == y['foreignBoxes'] and x['wrongLimit'] == y['extraLimit'] and x['stuck'] >= y['stuck']
                      and {'black': 'premium'}.get(y['tier'], y['tier']) == x['tier'], '%s: tier and wrong boxes' % name, (x, y))
                check(sum(n or 0 for _, n in x['boxes']) == x['spend'] and sum(c for c, n in x['boxes'] if n is not None) == x['safe'],
                      '%s: the boxes add up' % name, x)
            if kind == 'pending':
                check(x['payment'] == y['chunkSize'] and x['waiting'] == y['entries'], '%s: payments' % name, (x, y))
    k = one(rows, 'bank')
    if k and not k.get('empty'):
        stat, balance, pend = figures(b)
        game += 1
        step += stat == k['spend'] + pend
    check(rows == [dict(x) for x in bank._read(b)], name + ': reading twice gives the same')
print('R. %d saves; the game\'s own figure (stat 262) is spendable + pending in %d of %d banks (%.0f s)' % (len(SAVES), step, game, time.time() - T0), flush=True)
check(step >= 8, 'R: the game counts what shops can spend the way this module does, in at least 8 saves', step)
check(all(x['idx'] in (i['idx'] for i in M.scan(b)['items'] if i['kind'] == x['kind'] and i['inv'] == x['inv'] and i['value'] == x['value'])
          for b, rows in list(SAVES.values())[:4] for x in rows), 'R: money.scan has these rows')

# ---- B. the bank ----
moved, parts = 0, os.environ.get('TEST_BANK') or 'RBFP'
for name, (b, rows) in (SAVES.items() if 'B' in parts else ()):
    k = one(rows, 'bank')
    if not k:
        continue
    stat0, _, pend = figures(b)
    in_step = stat0 in (k['spend'] + pend, k['value'] + pend)
    for amount in dict.fromkeys((min(k['value'], k['safe']), k['safe'], k['safe'] // 3 + 7, 0, k['safe'] + 1, 999999999)):
        if k.get('empty') and not amount:
            continue
        out, new = put(b, rows, {('bank', 0): amount}, '%s bank %s' % (name, format(amount, ',')))
        x = one(new, 'bank')
        good = min(amount, k['safe'])
        check(x['spend'] == good and x['stuck'] == amount - good and x['safe'] == k['safe'] and x['tier'] == k['tier'],
              '%s bank %s: shops can spend %s' % (name, format(amount, ','), format(good, ',')), x)
        check((x['wrongBoxes'] == 0) == (amount <= k['safe']), '%s: Family Savings boxes only above the safe maximum' % name, x['wrongBoxes'])
        stat, balance, _ = figures(out)
        check(balance in (amount, None), '%s: the newest ledger entry says %s' % (name, format(amount, ',')), balance)
        check(stat == good + pend if in_step else True, '%s: stat 262 is spendable + pending' % name, (stat, good, pend))
        if amount == min(k['value'], k['safe']) and k['stuck']:
            moved += 1                           # "Make it spendable"
            again, log = bank.write(out, new, [(x, amount)])
            check(again == out, name + ': making it spendable twice changes nothing more')
        if amount == 999999999:                  # and back from there: nothing of the boxes added for show stays
            back, rows2 = put(out, new, {('bank', 0): k['safe']}, name + ' bank back to the safe maximum')
            one_, two = one(rows2, 'bank'), put(b, rows, {('bank', 0): k['safe']}, name + ' the safe maximum at once')[0]
            check(one_['spend'] == k['safe'] and not one_['wrongBoxes'] and abs(len(back) - len(two)) < 400,
                  name + ': back from 999,999,999 the save is as small as before', (len(back), len(two)))
check(moved >= 6 or 'B' not in parts, 'B: stuck money was made spendable on at least 6 saves', moved)
print('B. ' + ('the bank done, %d saves had stuck money (%.0f s)' % (moved, time.time() - T0) if 'B' in parts else 'left out (TEST_BANK)'), flush=True)

# ---- F. Family Savings, cash, pending, bed stash ----
few = [n for n, (b, rows) in SAVES.items() if one(rows, 'bank')][::3] + [n for n, (b, rows) in SAVES.items() if (one(rows, 'savings') or {}).get('extraBoxes')]
full = 0
for name in dict.fromkeys(few):
    b, rows = SAVES[name]
    k = one(rows, 'savings')
    if k:
        for amount in (0, 123456, 2000000, 5000000, 999999999):
            out, new = put(b, rows, {('savings', 0): amount}, '%s savings %s' % (name, format(amount, ',')))
            check((one(new, 'savings')['extraBoxes'] == 0) == (amount <= 2000000), name + ': more 1,000,000 boxes only above 2,000,000', one(new, 'savings'))
            check(sgm.scan(out)['savings'] is None or sgm.scan(out)['savings']['balance'] == amount, name + ': the savings ledger says it too')
        back, rows2 = put(out, new, {('savings', 0): 2000000}, name + ' savings back to 2,000,000')
        check(one(rows2, 'savings')['extraBoxes'] == 0, name + ': the boxes added for more are out again')
    for n in (0, 1):
        if one(rows, 'cash', n):
            for amount in (1, 20000):
                put(b, rows, {('cash', n): amount}, '%s cash of %d %d' % (name, n, amount))
    k = one(rows, 'pending')
    v = sgm._inventory(M._load(b)[1][M._sec(M._load(b)[0], M.SEC_INV)], 0)
    full += sgm.item_over(v['items_n'], 1)       # past the most Items Save Garage's own writer adds a row to (the owner's save)
    if k:
        for amount in (1, k['payment'], k['payment'] * 7 + 3, k['safe'], 999999999, 0):
            out, new = put(b, rows, {('pending', 0): amount}, '%s pending %s' % (name, format(amount, ',')))
            queue = [x[sgm.K_DELTA] for x in (sgm.scan(out)['pending_ledger'] or {}).get('active') or []]
            check(sum(queue) == amount and len(queue) <= 100 and (amount > k['safe'] or max(queue or [0]) <= k['payment']),
                  '%s pending %s: the payments add up, at most 100, each at most half the limit' % (name, format(amount, ',')), (len(queue), sum(queue)))
            check(one(new, 'pending')['waiting'] == len(queue), name + ': the row says how many wait')
    k = one(rows, 'stash')
    if k:
        for amount in (1, 20001, k['safe'], 0):
            out, new = put(b, rows, {('stash', 0): amount}, '%s bed stash %s' % (name, format(amount, ',')))
    all_ = {(x['kind'], x['inv']): {'bank': 7_000_000, 'savings': 1_500_000, 'cash': 12_345, 'pending': 3_000_000, 'stash': 60_000}[x['kind']]
            for x in rows if not (x['kind'] == 'stash' and x['safe'] < 60000)}
    put(b, rows, all_, name + ': every place at once')
print('F. savings, cash, pending and the bed stash done on %d saves, %d of them with more than 5,792 Items (%.0f s)' % (len(dict.fromkeys(few)), full, time.time() - T0), flush=True)

# ---- P. as the page sends it ----
name = next(n for n, (b, rows) in SAVES.items() if one(rows, 'bank') and one(rows, 'bank')['wrongBoxes'] and one(rows, 'cash'))
b, rows = SAVES[name]
items = M.scan(b)['items']
row = lambda kind, inv=0: next(i for i in items if i['kind'] == kind and i['inv'] == inv and not i.get('src'))
ch = lambda i, new, **more: dict({'inv': i['inv'], 'idx': i['idx'], 'value': i['value'], 'newValue': new}, **more)


def refused(changes, code, what):
    try:
        M.patch(b, changes)
        check(False, 'refused: ' + what)
    except M.SaveError as e:
        check(str(e) == code, 'refused: ' + what, str(e))


k = row('bank')
check(k['stuck'] > 0, 'P: %s has stuck money' % name, k)
out, log = M.patch(b, [ch(k, min(k['value'], k['safe']), repair=True)])
x = one(bank._read(out), 'bank')
check(x['value'] == x['spend'] == min(k['value'], k['safe']) and not x['wrongBoxes'], 'P: "Make it spendable" as the page sends it', x)
fixed = M.scan(out)['items']
k2 = next(i for i in fixed if i['kind'] == 'bank')
check(M.patch(out, [ch(k2, k2['value'], repair=True)])[1] == [], 'P: nothing stuck: the same amount with repair is no change')
check(M.patch(b, [ch(k, k['value'])])[1] == [], 'P: the same amount without repair is no change')
low = next((n for n, (b2, r2) in SAVES.items() if one(r2, 'bank') and one(r2, 'bank')['stuck'] and one(r2, 'bank')['value'] <= one(r2, 'bank')['safe']), None)
if not low:                                      # none of the saves has it: put one together (the bank at 999,999,999, then spent)
    b3, r3 = put(b, rows, {('bank', 0): k['safe'] + 50_000}, name + ' a little above')
    ents, secs, gaps, head, tail = M._load(b3)
    i = M._sec(ents, M.SEC_INV)
    v = sgm._inventory(secs[i], 0)
    for a in sgm._account(v, 'bank'):
        if a['cap'] is not None and a['money_row'] is not None:
            secs[i] = M._set(secs[i], M._qty_span(secs[i], 0), a['money_row'], a['first'], 5)
    b3 = M._rebuild(head, ents, secs, gaps, tail)
else:
    b3 = SAVES[low][0]
i3 = M.scan(b3)['items']
k3 = next(i for i in i3 if i['kind'] == 'bank')
check(k3['stuck'] and k3['value'] <= k3['safe'], 'P: a bank whose money is below the safe maximum and stuck', k3)
x = one(bank._read(M.patch(b3, [ch(k3, k3['value'], repair=True)])[0]), 'bank')
check(x['value'] == x['spend'] == k3['value'] and not x['wrongBoxes'], 'P: the same amount, all of it spendable now', x)

ammo = next(i for i in items if i['kind'] == 'ammo' and i['value'] < i['max'])
ward = next((i for i in items if i['kind'] == 'wardrobe' and i['value'] < i['max']), None)
other = next((i for i in items if i['kind'] == 'other'), None)
most = 999999998 if k['value'] == 999999999 else 999999999      # an amount it does not have yet, so the bank is written
many = [ch(k, most), ch(ammo, ammo['max']), ch(row('cash'), 20000)]
many += [dict(ch(ward, ward['max']), src=ward['src'])] if ward else []
many += [ch(other, other['value'] + 5)] if other else []
out, log = M.patch(b, many)
now = M.scan(out)['items']
at = lambda i: next(x for x in now if M.same_item(x, i))['value']
check(one(bank._read(out), 'bank')['value'] == most and one(bank._read(out), 'cash')['value'] == 20000 and at(ammo) == ammo['max']
      and (not ward or at(ward) == ward['max']) and (not other or at(other) == other['value'] + 5),
      'P: money with ammo, clothes and an unnamed amount in one Prepare')
check(not shape(out) or shape(out) == shape(b), 'P: ... laid out as the game lays it out', shape(out))
check([x for x in log if x.get('kind') == 'bank'] == [{'what': 'inventory', 'kind': 'bank', 'from': k['value'], 'to': most, 'spend': k['safe']}],
      'P: the log names the bank once', [x for x in log if x.get('kind') == 'bank'])
refused([ch(k, 5, repair='yes')], 'stale_item', 'repair that is not true or false')
refused([ch(row('cash'), 5, repair=True)], 'stale_item', 'repair of cash')
refused([dict(ch(k, 5), value=k['value'] + 1)], 'stale_item', 'an amount the save does not have')
refused([ch(k, 5), ch(k, 6)], 'stale_item', 'the same account twice')
refused([ch(k, -1)], 'out_of_range', 'less than nothing')
stash = row('stash') if any(i['kind'] == 'stash' for i in items) else None
if stash:
    out, _ = M.patch(b, [ch(stash, 999999999)])
    check(one(bank._read(out), 'stash')['value'] == stash['safe'], 'P: the bed takes no more than its boxes')
try:
    import save_doctor
    found = lambda data: sorted(str(x.get('id') or x.get('kind')) for x in (save_doctor.scan(data).get('findings') or []))
    b4, _ = M.patch(b, [ch(k, k['safe'], repair=True), ch(row('cash'), 20000)])
    check(set(found(b4)) <= set(found(b)), 'P: Save Doctor finds nothing new after the edit', (found(b), found(b4)))
except (ImportError, AttributeError, TypeError) as e:
    check(False, 'P: Save Doctor runs', repr(e))
print('%d/%d passed (%.0f s)' % (PASS, PASS + FAIL, time.time() - T0))
sys.exit(1 if FAIL else 0)
