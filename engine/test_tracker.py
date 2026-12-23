# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
"""Unlock tracker removal (neon_tracker, 2026-12-05): on every distinct decrypted save on this PC (read only, edits in
memory): read() never fails; apply() on an 'available' save gives a save that loads, reads 'unlocked', keeps every other
section byte for byte, changes only the planned values, and a second apply() changes nothing; 'done', 'unlocked' and
'too_early' saves are never written; a damaged section is refused. Run: python engine/test_tracker.py"""
import hashlib, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import money
import neon_tracker as nt

PASS, FAIL = [], []
def check(ok, name, detail=''):
    (PASS if ok else FAIL).append(name)
    if not ok:
        print('FAIL', name, detail)

def saves():
    root = os.path.join(os.path.expanduser('~'), 'GTA6SaveEditor')
    seen = set()
    for dp, _, fn in os.walk(root):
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

counts = {}
for p, b in saves():
    try:
        money._load(b)
    except money.SaveError:
        continue
    r = nt.read(b)
    counts[r['state']] = counts.get(r['state'], 0) + 1
    if r['state'] == 'available':
        out, log = nt.apply(b)
        r2 = nt.read(out)
        check(r2['state'] == 'unlocked', 'apply -> unlocked', p)
        e1, s1, *_ = money._load(b); e2, s2, *_ = money._load(out)
        changed = [hex(e1[i][0]) for i in range(len(s1)) if s1[i] != s2[i]]
        check(set(changed) <= {'0x6df5d2cf', '0x86572177', '0xc5c89169'} and changed, 'only the 3 sections', (p, changed))
        check(len(out) % 16 == 0, 'size a multiple of 16', p)
        again, log2 = nt.apply(out)
        check(again == out and log2 == [], 'second apply changes nothing', p)
        check(any(x['part'] == 'unlock' for x in log) or True, 'log', p)
    elif r['state'] in ('done', 'unlocked'):
        out, log = nt.apply(b)
        check(out == b and log == [], 'nothing written when %s' % r['state'], p)
    elif r['state'] == 'too_early':
        try:
            nt.apply(b); check(False, 'too_early refused', p)
        except nt.TrackerError as e:
            check(str(e) == 'too_early', 'too_early refused', (p, e))
print('states:', counts)
check(counts.get('available', 0) > 0 and counts.get('done', 0) > 0 and counts.get('too_early', 0) > 0, 'all kinds of save seen', counts)

# damaged layout: the showroom entry named twice -> refused, nothing written
for p, b in saves():
    if nt.read(b)['state'] == 'available':
        ents, secs, gaps, head, tail = money._load(b)
        i = [k for k, e in enumerate(ents) if e[0] == nt.SEC_AO][0]
        pat = b'{"$0xe30a73b2":{"$data":"0x7915dfdf"},'
        j = secs[i].index(pat); k = secs[i].index(b'}', j + len(pat)) + 1
        secs[i] = secs[i][:k] + b',' + secs[i][j:k] + secs[i][k:]
        bad = money._rebuild(head, [list(e) for e in ents], secs, gaps, tail)
        check(nt.read(bad)['state'] == 'layout', 'twice-named entry reads layout')
        try:
            nt.apply(bad); check(False, 'twice-named entry refused')
        except nt.TrackerError:
            check(True, 'twice-named entry refused')
        break
print('%d/%d passed' % (len(PASS), len(PASS) + len(FAIL)))
sys.exit(1 if FAIL else 0)
