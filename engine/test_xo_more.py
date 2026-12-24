# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
"""ONLY XO CODES ARE GIVEN OUT (engine/xo_more.py, 2026-12-24): every car, car part and outfit of real saves as our code and back, the same car word
for word; codes in chat texts (wrapped, in markup, between others), broken ones, newer ones; nothing of another tool in a copied text; and the
app's own routes, the made ones (only ours) and the reading ones (both).

  python -u -B -X utf8 test_xo_more.py [n saves, 6]"""
import json
import os
import random
import re
import sys
import time
from pathlib import Path

os.environ.setdefault('GSE_OFFLINE', '1')
sys.stdout.reconfigure(errors='replace')
import app                               # noqa: E402
import neon_vehicles as nv               # noqa: E402
import partscode                         # noqa: E402
import sharecodes as S                   # noqa: E402
import vehiclecode as vc                 # noqa: E402
import xo_codes as XO                    # noqa: E402
import xo_more as M                      # noqa: E402
from sgx import featurelib as fl         # noqa: E402
from sgx import outfiteditor as OE       # noqa: E402

HERE, T0, rnd = Path(__file__).resolve().parent, time.time(), random.Random(24)
n_ok = n_bad = 0
THEIRS = re.compile(r'(?<![A-Za-z0-9])SG(?:BODY|[VP])?\d', re.I)


def check(ok, what, more=None):
    global n_ok, n_bad
    n_ok, n_bad = n_ok + bool(ok), n_bad + (not ok)
    if not ok:
        print('  FAIL', what, '' if more is None else str(more)[:300])
    return ok


def saves(n):
    base = Path(os.environ.get('AXO_TESTDATA') or HERE / 'testdata') / 'learn'
    return [p.read_bytes() for p in sorted(base.glob('*.dat'))[:n]]


def keys(b):
    _, secs, _, _, _, i_inv, i_veh = nv._sections(b)
    st = nv._state(secs[i_inv], secs[i_veh])
    return [k if isinstance(k, str) else '%08x' % (k & 0xffffffff) for k in dict.fromkeys(st['row_keys']) if k]


# ---- cars, parts and outfits of real saves
FILES = saves(int(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1].isdigit() else 6)
cars, parts, fits = [], [], []
for b in FILES:
    for k in keys(b):
        try:
            cars.append(S.car_code(b, k))
        except fl.FeatureError:
            continue
        try:
            parts.append(partscode.car_code(b, k))
        except fl.FeatureError:
            pass
    for c in OE.read(b)['characters']:
        fits += [S.outfit_code(b, c['key'], x['slot']) for x in c['slots'] if x.get('kits')]
print('%d cars, %d parts, %d outfits of %d saves' % (len(cars), len(parts), len(fits), len(FILES)))
check(not FILES or (len(cars) > 20 and len(parts) > 10 and len(fits) > 10), 'enough of each to say something', (len(cars), len(parts), len(fits)))
for r in cars:
    for code in (r['code'], S.short_car(r['car'])):
        x = M.give(code)
        if check(x and re.fullmatch(r'XOCAR1-[0-9A-Za-z]+', x), 'a car as XOCAR1', code[:40]):
            text, bad = M.back(x)
            check(bad is None and vc.decode_any(text) == r['car'], 'the same car word for word', text[:40])
            check(S.read(text)['parts'] == S.read(r['code'])['parts'] and S.read(text)['pick'] == S.read(r['code'])['pick'], 'the reader says the same of it')
    check(M.car(r['car'], r['code']) == M.give(S.short_car(r['car']) or r['code']), 'car(): the shorter form')
for r in parts:
    x = M.give(r['code'])
    if check(x and re.fullmatch(r'XOPARTS1-[0-9A-Za-z]+', x), 'car parts as XOPARTS1', r['code'][:40]):
        text, bad = M.back(x)
        check(bad is None and partscode.decode(text) == partscode.decode(r['code']), 'the same parts', text[:60])
for r in fits:
    a, b_ = M.give(r['code']), M.outfit(r['who'], r['kits'], r['label'], r['flag'])
    got = XO.find(a or '')
    check(a == b_ and got and got[0]['who'] == r['who'] and got[0]['kits'] == [[str(k[0]).lower()[-8:], str(k[1]).lower()[-8:]] for k in r['kits']], 'an outfit as XO1, the same pieces', (a, b_))
    if r['short']:
        check(M.give(r['short']) == a, 'and the same of its short code')

# an SGV1 code the short tables cannot hold, and an outfit of more than 24 pieces
if cars:
    long = vc.encode({k: v for k, v in cars[0]['car'].items() if k != 'spec'})
    x = M._wrap(1, long[5:])
    check(M.back(x)[0] == long, 'FORM 1: an SGV1 code comes back letter for letter')
kits = [['%08x' % (0x10000000 + i * 7919), XO.BASE] for i in range(31)]
for w in XO.WHO:
    x = M.outfit(w, kits, 'cbe62f7c', 0)
    if check(x and x.startswith('XOFIT1-'), 'an outfit of 31 pieces as XOFIT1', x):
        r = S.read(M.back(x)[0])
        check(r['who'] == w and [[k['item'], k['state']] for k in r['kits']] == kits, 'the same 31 pieces, the same character')

# ---- in a chat
some = [(M.give(r['code']), S.short_car(r['car']) or r['code']) for r in cars[:6]] + [(M.give(r['code']), r['code']) for r in parts[:4]]
same = lambda a, b: re.sub('-', '', a) == re.sub('-', '', b)      # noqa: E731
for x, theirs in some:
    head, data = x.split('-', 1)
    forms = ['look: `%s` nice' % x, '**%s**' % x, '__%s__' % x, '_%s_ and more' % x, 'My car (%s)' % x, x.replace('-', '\u2013', 1), x.replace('XO', 'xo', 1), x.replace('XO', 'X0', 1),
             head + ' - ' + data, '%s-%s\n%s' % (head, data[:40], data[40:]), '%s-%s %s\r\n%s tail words' % (head, data[:20], data[20:50], data[50:]), data[:0] + x + ', thanks', '> ' + x]
    for f in forms:
        got = M.find(f)
        check(len(got) == 1 and got[0]['theirs'] and same(got[0]['theirs'], theirs), 'read in a chat text', (f[:60], got[:1]))
    for i in rnd.sample(range(len(data)), 6):
        c = rnd.choice([z for z in M.B62 if z != data[i]])
        bad = M.find('%s-%s%s%s' % (head, data[:i], c, data[i + 1:]))
        check(len(bad) == 1 and bad[0]['problem'] == 'share_checksum' and not bad[0]['theirs'], 'one wrong letter: refused', bad)
    check(M.find(x[:-3])[0]['problem'] == 'share_checksum' and M.find(x.replace('1-', '2-', 1))[0]['problem'] == 'share_version', 'cut off, and of a newer version: said so')
    check(M.find('https://a.example/' + x) == [] and M.find('no' + x) == [], 'not inside a link or a word')
if len(some) > 3:
    text = 'one: %s\ntwo: %s and SG2-J-abc\n%s' % (some[0][0], some[1][0], some[2][0])
    t, bad = M.back(text)
    check(bad is None and t.startswith('one: SG') and '\ntwo: SG' in t and 'SG2-J-abc' in t and not M.HEAD.search(t), 'three in one text, each at its place', t[:80])
check(M.back('hello')[0] == 'hello' and M.find(None) == [] and M.back('XOCAR1-abc')[1] == 'share_checksum', 'no code, no text, a broken one')

# ---- what is copied never holds a code of another tool
sg = [r['code'] for r in cars[:3]] + [r['short'] or r['code'] for r in fits[:3]] + [r['code'] for r in parts[:2]]
text = 'My stuff\n' + '\n'.join('%d: %s' % (i, c) for i, c in enumerate(sg)) + '\nSGBODY1-11fe2ca2.c3eec7e4 end'
t = M.out(text)
check(not THEIRS.search(t) and t.startswith('My stuff\n0: XO') and t.endswith(' end') and t.count('XO') >= len(sg), 'a whole text copied: only ours in it', t[:200])
check(M.out('plain 0x1234ABCD text') == 'plain 0x1234ABCD text' and M.out(None) is None, 'a text with none stays as it is')
for junk in ('', ' ', None, 5, 'SG1-L-', 'SGV2-', 'SGV2-abc', 'SGV9-abcdefghijkl', 'SGP3-AAAAA', 'SG7-L-abcdefghijk', 'x' * 70000, 'SGV1-' + 'A' * 9000):
    check(M.give(junk) is None, 'not a code: None', str(junk)[:30])
check(M.give('XO1-L-7K3M') == 'XO1-L-7K3M', 'one of ours stays')
t1 = time.time()
for junk in ('XOCAR1-' * 4000, 'XOCAR1-' + 'a ' * 16000, '_' * 32000, 'XO' * 16000, 'XOPARTS1-' + 'z' * 31000, 'SGV2-' + 'a' * 31000, 'SG1-L-' * 5000):
    M.back(junk), M.out(junk)
check(time.time() - t1 < 6, 'long junk texts are quick', round(time.time() - t1, 1))
t1 = time.time()
for junk in (('XOCAR1-' + ('aZ9' * 20 + ' ') * 200) * 5, ('XOPARTS1-' + ('b' * 59 + '\n') * 200) * 5, ('XOFIT1-' + 'Zz ' * 4000) * 5):
    check(M.back(junk)[1] == 'share_checksum', 'a long text in many pieces: no code', junk[:20])
check(time.time() - t1 < 4, 'and it is quick (each piece is added to the number, not read again from the start)', round(time.time() - t1, 1))
long = sg[0] + '\n' + 'words and words ' * 5000 + '\n' + sg[-1] + ' the end'
t = M.out(long)
check(len(long) > 70000 and not THEIRS.search(t) and t.startswith('XO') and t.endswith(' the end') and t.count('words') == 10000 and t.count('XO') == 2, 'a text of 80,000 letters copied: whole, both codes ours', (len(long), len(t)))

print('%d checks, %d failed, %.0f s' % (n_ok + n_bad, n_bad, time.time() - T0))
sys.exit(1 if n_bad else 0)
