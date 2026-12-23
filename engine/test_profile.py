# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
"""Criminal profile: Professional (neon_profile, 2026-12-05), on every distinct decrypted save on this PC (read only,
edits in memory): read() works; apply() raises the chosen characters to TARGET, changes only PlayerCharacter and only
those values (checked parsed and byte for byte elsewhere), 0.6.9: frees a character held at Irredeemable (level 0, score
TARGET = +4) and leaves a free one at TARGET or above alone, and a second
apply changes nothing; money.patch writes it through the 'profile' rows. Run: python engine/test_profile.py"""
import hashlib, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import money
import neon_profile as npf

PASS, FAIL = [], []
def check(ok, name, detail=''):
    (PASS if ok else FAIL).append(name)
    if not ok:
        print('FAIL', name, detail)

seen, n_saves, n_locked, n_raised, n_freed = set(), 0, 0, 0, 0
for dp, _, fn in os.walk(os.path.join(os.path.expanduser('~'), 'GTA6SaveEditor')):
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
        rows = npf.read(b)
        check(len(rows) == 2, 'both characters read', p)
        n_locked += sum(r['locked'] for r in rows)
        out, log = npf.apply(b, [0, 1])
        after = {r['who']: r for r in npf.read(out)}
        for r in rows:
            a = after[r['who']]
            if r['done']:
                check(a['value'] == r['value'] and not a['locked'], 'done left alone', (p, r))
            elif r['locked']:                    # 0.6.9: the hold is cleared and the score raised (never lowered)
                check(not a['locked'] and a['value'] == max(r['value'], npf.TARGET) and a['done'], 'held: freed', (p, r, a))
                n_freed += 1
            else:
                check(a['value'] == npf.TARGET, 'raised to TARGET', (p, r)); n_raised += 1
        if log:
            e1, s1, *_ = money._load(b); e2, s2, *_ = money._load(out)
            ch = [hex(e1[i][0]) for i in range(len(s1)) if s1[i] != s2[i]]
            check(ch == ['0x22a87829'], 'only PlayerCharacter changed', (p, ch))
            check(len(out) % 16 == 0, 'size multiple of 16', p)
            check(npf.apply(out, [0, 1]) == (out, []), 'second apply changes nothing', p)
            # through money.patch, Lucia only
            items = [i for i in money.scan(b)['items'] if i['kind'] == 'profile']
            luc = [i for i in items if i['inv'] == 0 and i['value'] == 0]
            if luc:
                o2, l2 = money.patch(b, [dict(luc[0], newValue=1)])
                r2 = {r['who']: r for r in npf.read(o2)}
                check(r2['lucia']['value'] == max(rows[0]['value'], npf.TARGET) and not r2['lucia']['locked'] and r2['jason']['value'] == rows[1]['value'], 'patch: Lucia only', p)
check(npf.TARGET == 4.0, 'TARGET is the PS5-seen Professional score (+4)', npf.TARGET)
print('saves %d, locked characters %d, raised %d, freed %d' % (n_saves, n_locked, n_raised, n_freed))
check(n_saves > 100 and n_locked > 0 and n_raised > 0 and n_freed > 0, 'all kinds seen')
print('%d/%d passed' % (len(PASS), len(PASS) + len(FAIL)))
sys.exit(1 if FAIL else 0)
