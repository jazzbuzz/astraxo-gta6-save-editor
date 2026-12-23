# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
"""Locked relationship: Hot Together (Trial, 2026-12-04), on every distinct decrypted save on this PC (read only, edits
in memory). The row shows only for a locked, not disabled relationship below 100; money.patch writes the game's own
locked state (value 100, level 3, the two counters 0) and nothing else: only the skill section changes, it reads back as
the old one with just those members changed, the lock / cap / disabled flags stay, the size stays a multiple of 16, and
a second scan offers nothing. Unlocked saves never get the row; the normal Hot Together row is unchanged for them.
Run: python engine/test_rellock.py"""
import hashlib, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import money

PASS, FAIL = [], []
def check(ok, name, detail=''):
    (PASS if ok else FAIL).append(name)
    if not ok:
        print('FAIL', name, detail)

def skill(b):
    ents, secs, *_ = money._load(b)
    i = money._sec(ents, money.SEC_SKILL)
    return ents, secs, i, json.loads(secs[i])[money.CODE][money._sk(money.SEC_SKILL)]

seen, n_saves, n_locked, n_written, n_open = set(), 0, 0, 0, 0
for dp, ds, fn in os.walk(os.path.join(os.path.expanduser('~'), 'GTA6SaveEditor')):
    ds[:] = [d for d in ds if d.lower() != '.secrets']
    for f in fn:
        p = os.path.join(dp, f)
        try:
            if os.path.getsize(p) < 100000:
                continue
            b = open(p, 'rb').read()
            if b[:4] != b'JSAV':
                continue
            money._load(b)
        except (OSError, money.SaveError):
            continue
        h = hashlib.sha1(b).hexdigest()
        if h in seen:
            continue
        seen.add(h); n_saves += 1
        try:
            r = money._relationship(skill(b)[1][skill(b)[2]])
        except (money.SaveError, KeyError, ValueError, IndexError):
            r = None
        items = money.scan(b)['items']
        rl = [i for i in items if i['kind'] == 'rellock']
        rn = [i for i in items if i['kind'] == 'relationship']
        if not r:
            check(not rl, 'no row without a relationship', p); continue
        want = r['locked'] and not r['disabled'] and r['value'] < 100
        check(len(rl) == (1 if want else 0), 'row only when locked below 100', (p, r['locked'], r['value']))
        check(not (rl and rn), 'never both rows', p)
        if not r['locked']:
            n_open += 1
        if r['locked']:
            n_locked += 1
        if not rl:
            continue
        it = rl[0]
        check(it['value'] == 0 and it['max'] == 1 and it['rel'] == r['value'], 'row shape', (p, it))
        out, log = money.patch(b, [dict(it, newValue=1)])
        e1, s1, i1, j1 = skill(b); e2, s2, i2, j2 = skill(out)
        ch = [hex(e1[k][0]) for k in range(len(s1)) if s1[k] != s2[k]]
        check(ch == [hex(money.SEC_SKILL)], 'only the skill section changed', (p, ch))
        exp = dict(j1); exp[money.K_REL] = 100; exp[money.K_REL_LEVEL] = 3
        for k in money.K_REL_COUNTERS:
            exp[k] = 0
        check(j2 == exp, 'skill section = old with value 100, level 3, counters 0', p)
        r2 = money._relationship(s2[i2])
        check(r2['locked'] and not r2['disabled'] and r2['cap'] == r['cap'], 'lock, cap, disabled kept', p)
        check(len(out) % 16 == 0, 'size multiple of 16', p)
        check(not [i for i in money.scan(out)['items'] if i['kind'] in ('rellock', 'relationship')], 'nothing left to offer', p)
        check(any(x.get('what') == 'rellock' and x.get('trial') for x in log), 'log says rellock trial', log)
        # a stale row (the page's value differs from a fresh scan) is refused
        try:
            money.patch(b, [dict(it, value=1, newValue=1)]); check(False, 'stale row refused', p)
        except money.SaveError as e:
            check(str(e) == 'stale_item', 'stale row refused', str(e))
        n_written += 1
print('saves %d, locked %d, open %d, written %d' % (n_saves, n_locked, n_open, n_written))
check(n_saves > 100 and n_locked > 0 and n_written > 0 and n_open > 0, 'all kinds seen')
print('%d/%d passed' % (len(PASS), len(PASS) + len(FAIL)))
sys.exit(1 if FAIL else 0)
