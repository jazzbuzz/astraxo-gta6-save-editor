# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
"""0.5.6 (2026-12-05), the owner: "my save have 1 billion something, but on the app it's showing 998 million ... It have to
be exact the same amount in the game." A money box can hold more than one money row (the game's box 0xdb44180c does); the
game counts every row. Read and write must both count them all.

Uses testdata/page/save02.dat (game-written; its box 0xdb44180c holds $999,000,000 past its first row; last checking
ledger balance $1,000,999,789) and, when it is on this PC, the owner's save of 2026-12-05 18:17 (the one in his photo)."""
import os, sys, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import money as M

PASS = FAIL = 0


def check(ok, what, got=None):
    global PASS, FAIL
    if ok:
        PASS += 1
    else:
        FAIL += 1
        print('FAIL', what, '' if got is None else got)


def bank(b):
    info = M.scan(b)
    it = next(i for i in info['items'] if i['kind'] == 'bank' and i['inv'] == 0)
    return it, info


def rows_total(b):
    ents, secs, *_ = M._load(b)
    v = M._inventory(secs[M._sec(ents, M.SEC_INV)], 0)
    boxes = M._account(v, 'bank')
    return sum(v['qty'][c] for x in boxes for c in M._children(v, x['box_row']) if v['item'][c] == M.MONEY_CAT), boxes


def run(name, b, game_total):
    it, info = bank(b)
    total, boxes = rows_total(b)
    check(any(len(x['rows']) > 1 for x in boxes), f'{name}: a box with more than one money row')
    check(it['value'] == total == game_total, f'{name}: the bank reads every row = what the game shows', (it['value'], total, game_total))
    check(it['max'] == max(M.ACCOUNT_MAX, it['value']), f'{name}: max keeps the amount the game shows', it['max'])
    check(info['ledgers'].get(0, {}).get('balance') == game_total or info['ledgers'].get(1, {}).get('balance') == game_total,
          f'{name}: its last checking ledger balance says the same', info['ledgers'])
    rows = {c for x in boxes for c, _ in x['rows']}
    check(not any(i['kind'] == 'other' and i['inv'] == 0 and i['idx'] in rows for i in info['items']),
          f'{name}: no row of an account box shows up as other money')
    fixed = sum(q for x in boxes for _, q in (x['rows'] if x['cap'] is None else x['rows'][1:]))
    for target in (999_000_000, 500_000_000, fixed + 12_345, max(fixed - 1, 0), 3_000_000, 0, it['value']):
        out, log = M.patch(b, [{'inv': 0, 'idx': it['idx'], 'value': it['value'], 'newValue': target}])
        got, info2 = bank(out)
        check(got['value'] == target and rows_total(out)[0] == target, f'{name}: typed {target:,} is exactly {target:,}', got['value'])
        if target != it['value']:
            led = [l['balance'] for l in info2['ledgers'].values()]
            check(target in led, f'{name}: the ledger says {target:,} too', led)
        check(M.scan(out) is not None, f'{name}: the written save reads')


t0 = time.time()
save02 = HERE.parent / 'testdata' / 'page' / 'save02.dat'
run('save02', save02.read_bytes(), 1_000_999_789)
# the path (below the user's folder) holds the number of a console, so it stands in testdata, which is never published
ref = HERE.parent / 'testdata' / 'own_save.txt'
own = Path(os.environ.get('USERPROFILE', '')) / ref.read_text('utf-8').strip() if ref.exists() else None
if own and own.is_file():
    run('owner 2026-12-05', own.read_bytes(), 1_001_499_764)
else:
    print('skipped: the owner\'s save of 2026-12-05 is not on this PC')
print(f'{PASS}/{PASS + FAIL} passed ({time.time() - t0:.1f} s)')
sys.exit(1 if FAIL else 0)
