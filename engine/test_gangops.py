# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
r"""Gang operations 39/39 (owner's ask 2026-12-02, Test-mode trial): the stats menu's GANG OPERATIONS CLEARED counter
(money.GANG_KEY) raised to 39, nothing else. A plain script, PASS/FAIL counts, exit 0 only when every check passes.
No network, no PS5: real decrypted saves from Documents\GTA VI Saves are only read; every edit stays in memory.

  A policy      the row exists only when the policy releases 'gangops' (Test mode); tested.json ships it off;
                policy_now(test=False) (users, library editor) has it off, Test mode on
  B patch       the edit writes 39 in the counter row and changes nothing else (other stats, other sections)
  C refused     without the release the edit is refused; a value other than 39 or a stale value is refused
  D 100% saves  a save already at 39 shows the row full (nothing to do)
"""
import json, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.stdout.reconfigure(errors='replace')
import app, money  # noqa: E402

PASSED, FAILED = [], []


def check(ok, name, detail=''):
    (PASSED if ok else FAILED).append(name)
    if not ok:
        print('    FAIL', name, ('-- ' + str(detail)[:300]) if detail != '' else '', flush=True)


def stats(b):
    ents, secs, *_ = money._load(b)
    return ents, secs, money._stat_table(secs[money._sec(ents, money.SEC_STAT)])


def saves():
    """(below 39, at 39): one readable save of each, or None."""
    low = full = None
    docs = Path.home() / 'Documents' / 'GTA VI Saves'
    for f in sorted(docs.rglob('*')) if docs.is_dir() else []:
        if not (f.is_file() and (f.name == 'memory.dat' or f.name.startswith('SARC'))):
            continue
        try:
            b = f.read_bytes(); st = stats(b)[2]
        except Exception:
            continue
        v = st.get(money.GANG_KEY, (0, None))[1]
        if v is not None and v < 39 and low is None:
            low = b
        if v == 39 and full is None:
            full = b
        if low and full:
            break
    return low, full


def main():
    low, full = saves()
    check(low is not None, 'a save below 39 on this PC')
    on, off = {'gangops': True}, {'gangops': False}

    # A policy
    t = json.loads((HERE / 'tested.json').read_text('utf-8'))
    check(t['release'].get('gangops') is False, 'A1 tested.json ships gangops off')
    check('gangops' in app.RELEASE_KINDS and app.SRC_KIND.get('gangops') == 'gangops', 'A2 gangops is a release kind')
    check(app.policy_now(test=False)['release']['gangops'] is False, 'A3 without Test mode gangops is off')
    check(app.policy_now(test=True)['release']['gangops'] is True, 'A4 Test mode turns gangops on')
    check(app.money_policy(app.policy_now(test=True))['gangops'] is True, 'A5 money_policy passes it on')
    if low is None:
        return
    rows = lambda b, p: [i for i in money.scan(b, p)['items'] if i['kind'] == 'gangops']
    check(rows(low, None) == [] and rows(low, off) == [], 'A6 no row without the release')
    r = rows(low, on)
    check(len(r) == 1 and r[0]['max'] == 39 and r[0]['src'] == 'gangops', 'A7 one row with the release', r)
    # 2026-12-10: the editor's scan always carries the exploration pack's rows (money_policy()['explore'] is True: trials
    # are always visible); everything else is still the old scan, row for row, and the new rows are exactly the pack's
    # (money.scan sorts its rows by src)
    got = app.scan_save(low, app.money_policy(app.policy_now(test=False)))['items']
    check(rows(low, None) == [] and [i for i in got if i['kind'] not in money.EXPLORE_KINDS] == money.scan(low)['items']
          and [i for i in got if i['kind'] in money.EXPLORE_KINDS] == sorted(money.explore_items(low), key=lambda i: i['src'])
          and not [i for i in money.scan(low)['items'] if i['kind'] in money.EXPLORE_KINDS],
          'A8 scan_save without Test mode equals the old scan (plus the exploration pack rows, nothing else)')
    it = r[0]

    # B patch
    out, log = money.patch(low, [dict(it, newValue=39)], on)
    e0, s0, st0 = stats(low); e1, s1, st1 = stats(out)
    check(st1[money.GANG_KEY][1] == 39, 'B1 the counter is 39')
    check(all(st1[k] == st0[k] for k in st0 if k != money.GANG_KEY) and set(st0) == set(st1), 'B2 no other stat changed')
    changed = [hex(e[0]) for e, a, c in zip(e1, s0, s1) if a != c]
    check(changed == [hex(money.SEC_STAT)], 'B3 only the stats section changed', changed)
    check(log == [{'what': 'gangops', 'from': it['value'], 'to': 39}], 'B4 log', log)
    check(rows(out, on)[0]['value'] == 39, 'B5 reads back as 39')

    # C refused
    for name, ch, pol in (('C1 without the release', dict(it, newValue=39), None),
                          ('C2 released off', dict(it, newValue=39), off),
                          ('C3 stale value', dict(it, value=it['value'] + 1, newValue=39), on)):
        try:
            money.patch(low, [ch], pol); check(False, name, 'written')
        except money.SaveError:
            check(True, name)
    if it['value'] < 38:
        try:
            money.patch(low, [dict(it, newValue=it['value'] + 1)], on); check(False, 'C4 a value other than 39', 'written')
        except money.SaveError:
            check(True, 'C4 a value other than 39')

    # D a 100% save
    if full is not None:
        f = rows(full, on)
        check(len(f) == 1 and f[0]['value'] == 39, 'D1 a 100% save shows 39/39', f)


if __name__ == '__main__':
    main()
    print('gangops: %d passed, %d failed' % (len(PASSED), len(FAILED)))
    sys.exit(1 if FAILED else 0)
