# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these lines and every other credit in this file.
"""2.2.0 (Trial): XO1, our own share code for clothes (engine/xo_codes.py, ui/xo-codes.js), and every box that takes one. Astra XO by
JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor), Discord https://discord.gg/vmpcVMerAN, GPL-3.0.

  A format    fixed codes stay the same for good; thousands of random outfits come out of a code exactly as they went in; the page's
              maker (node) gives the very same codes; what is no outfit is refused
  B mistakes  a letter typed wrong, two swapped, one lost or doubled, half a code: never read as another outfit
  C messages  a code in a Discord message: bold, in a code box, quoted, small letters, a phone's dashes, cut by a line break, with words
              behind it; two in one message; a newer version; an address or a word that only looks like one
  D boxes     Paste anything, Paste a code, Share codes, Create's code line and Build from IDs read it; our code and Save Garage's code of one
              outfit say the same; a text without our code is read exactly as before
  E saves     what a character wears in one real save, as a code, put on in another real save: the pieces are on (the ones that save can't
              have: the closest), marked as worn, in their way of wearing, also after a save in the game; the code of that is the same again
  F whole     (XO2, 2026-12-23) the whole look: fixed and 3,000 random XO2 codes come out as they went in, the page makes the same, XO1 codes
              stay XO1; then on real saves (testdata/learn and vehicles): a look is made in save A by the app's own Prepare (hair and its colour or
              another character's hair, beard, eyes, 2 tattoos, shop items, body sliders, clothes, sometimes a character of Character Swap), read
              back, made into one code, read by Paste anything for the other character open, put on save B through the app's own Prepare as the
              Studio sends it, and read back: every part is there (or named, never lost), also after a save in the game
Run: python -B engine/test_xo_codes.py [letters]      (about a minute; the saves of testdata/learn, no PS5, nothing of the user's)"""
import json
import os
import random
import re
import shutil
import subprocess
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = Path(os.environ.get('AXO_TESTDATA') or HERE / 'testdata')   # (a git worktree has no testdata of its own)
sys.path.insert(0, str(HERE))
sys.stdout.reconfigure(errors='replace')
import xo_codes as X              # noqa: E402

T0, BASE = time.time(), X.BASE
ok, bad = 0, []


def check(c, what, detail=''):
    global ok
    if c:
        ok += 1
    else:
        bad.append(what)
        print('FAIL', what, str(detail)[:400])
    return bool(c)


NAMES = ('', '', '', 'Night rider', 'mein Outfit für Jason', 'Ночной гонщик', '東京ドリフト', 'مجنون', '🔥 drip 🔥', 'a' * 60, '<b>x</b>`', '  two   spaces ', '\u200bhidden\u2028name')


def outfit(rnd, most=X.MOST):
    kits = {}
    for _ in range(rnd.randint(1, most)):
        state = rnd.choice((BASE, BASE, rnd.choice(X.WAYS), '%08x' % rnd.randint(1, 0xffffffff)))
        kits['%08x' % rnd.randint(1, 0xffffffff)] = state
    return [[k, s] for k, s in kits.items()]


# ---------------------------------------------------------------- A
FIXED = (   # (who, kits, name, look, code): what one version made every later one reads the same
    (0, [['4f04ec27', BASE]], '', None, 'XO1-L-12F0-KP2E-BAC'),
    (1, [['c3eec7e4', BASE], ['a66d06e4', '1e2f0834'], ['975df912', '12345678']], 'Night rider', 'dook',
     'XO1-J-3Y3X-V3Y8-MSPG-DS44-QBQW-H5Y4-HMAS-W8ZM-SPB5-976J-SV8E-GG74-TB4C-NS0B-1K'),
    (0, [], '', 'vicki', 'XO1-L-0CR2-AZ86-W3T'),
)


def a():
    for who, kits, name, look, code in FIXED:
        check(X.make(who, kits, name, look) == code, 'A the fixed code of %s %s' % (X.WHO[who], look or name or kits), X.make(who, kits, name, look))
        x = X.find(code)
        check(len(x) == 1 and (x[0].get('nth'), x[0].get('kits'), x[0].get('name'), x[0].get('look'), x[0].get('code')) == (who, kits, name, look, code), 'A and reads back', x)
    check(len(X.WAYS) == 15 and len(set(X.WAYS)) == 15 and BASE not in X.WAYS and X.WAYS[:3] == ('1e2f0834', 'cf0f312f', 'd0e9dcbf') and X.WAYS[-1] == 'fb4bee45',
          'A the table of ways never changes')
    rnd, looks, rows, miss = random.Random(220), sorted((v[0], v[1]) for v in X._looks().values()), [], []
    ch = __import__('characters')                            # (the heads of "Faces & heads" have numbers too since 2.2.0)
    check(len(X._looks()) == len(ch.looks()) + len(ch.heads()), 'A every look and every head has a number of its own', len(X._looks()))
    for i in range(3000):
        n, kits, name = rnd.randint(0, 1), outfit(rnd, 24 if i % 5 == 0 else 9), rnd.choice(NAMES)
        look = rnd.choice([y for x, y in looks if x == n]) if i % 4 == 0 else None
        code = X.make(X.WHO[n] if i % 2 else n, kits, name, look)
        rows.append([n, kits, name, look, code])
        x = X.find(code)
        good = len(x) == 1 and (x[0].get('nth'), x[0].get('kits'), x[0].get('name'), x[0].get('look'), x[0].get('code')) == (n, kits, X.clean_name(name), look, code)
        if not (good and re.fullmatch(r'XO1-[LJ](?:-[%s]{4})*-[%s]{1,4}' % (X.ABC, X.ABC), code) and len(X.clean_name(name).encode()) <= X.NAME_BYTES):
            miss.append((code, x, name))
    check(not miss, 'A 3,000 random outfits come out of their code exactly as they went in (%d not)' % len(miss), miss[:2])
    size = [len(X.make(0, [['%08x' % (i + 1), BASE] for i in range(k)])) for k in (1, 7, 12, 24)]
    check(size == [19, 69, 110, 209], 'A how long a code is: 1, 7, 12, 24 pieces', size)
    for what, args in (('no list', (0, None)), ('nothing', (0, [])), ('25 pieces', (0, [['%08x' % (i + 1), BASE] for i in range(25)])), ('a piece twice', (0, [['4f04ec27', BASE], ['4F04EC27', BASE]])),
                       ('a bad id', (0, [['4f04ec2', BASE]])), ('no way', (0, [['4f04ec27']])), ('the empty id', (0, [['00000000', BASE]])), ('nobody', (2, [['4f04ec27', BASE]])),
                       ('True', (True, [['4f04ec27', BASE]])), ('a look that is no text', (0, [['4f04ec27', BASE]], '', 5))):
        try:
            X.make(*args)
            check(False, 'A %s is refused' % what)
        except X.XoError:
            check(True, 'A %s is refused' % what)
    node = shutil.which('node')
    if not node:
        print('  A: no node here: the page\'s maker is not compared')
        return
    js = "global.window={};require(%s);let s='';process.stdin.on('data',d=>s+=d).on('end',()=>{const X=window.XOCodes;process.stdout.write(JSON.stringify({ways:X.WAYS,codes:JSON.parse(s).map(r=>X.make(r[0],r[1],{name:r[2],look:r[3]||''})),looks:JSON.parse(s).slice(0,50).every(r=>X.LOOKS.test('hey '+r[4]+' ok'))}));})"
    out = subprocess.run([node, '-e', js % json.dumps(str(HERE.parent / 'ui' / 'xo-codes.js'))], input=json.dumps(rows), capture_output=True, text=True, encoding='utf-8', timeout=100)
    if check(out.returncode == 0, 'A the page\'s maker runs', out.stderr[-300:]):
        r = json.loads(out.stdout)
        diff = [(x[4], y) for x, y in zip(rows, r['codes']) if x[4] != y]
        check(not diff, 'A the page makes the very same 3,000 codes (%d not)' % len(diff), diff[:2])
        check(tuple(r['ways']) == X.WAYS and r['looks'], 'A the same table of ways; the page knows a text with one')


# ---------------------------------------------------------------- B
def b():
    rnd, wrong, tried = random.Random(221), [], 0
    same = lambda x, r: len(x) == 1 and not x[0].get('problem') and (x[0]['nth'], x[0]['kits'], x[0]['name'], x[0]['look']) == r      # noqa: E731
    # (the checks are for the code's own letters: a changed one that is read must never give another outfit)
    for i in range(40):
        kits, name = outfit(rnd, 1 if i % 2 else 8), rnd.choice(NAMES)
        n = i % 2
        code = X.make(n, kits, name)
        real, at = (n, kits, X.clean_name(name), None), [k for k in range(6, len(code)) if code[k] != '-']
        tests = [code[:k] + c + code[k + 1:] for k in (at if i % 2 else rnd.sample(at, min(25, len(at)))) for c in X.ABC if c != code[k]]
        for k, m in zip(at, at[1:]):
            if code[k] != code[m]:
                t = list(code)
                t[k], t[m] = t[m], t[k]
                tests.append(''.join(t))                                 # two letters swapped
            tests.append(code[:k] + code[k + 1:])                        # one lost
            tests.append(code[:k] + code[k] + code[k:])                  # one typed twice
        tests += [code[:k] for k in range(8, len(code) - 1)]             # half a code
        tests.append(code.replace('XO1-L', 'XO1-J') if n == 0 else code.replace('XO1-J', 'XO1-L'))      # for the other character
        for t in tests:
            tried += 1
            x = X.find(t)
            if any(not y.get('problem') for y in x) and not same(x, real):
                wrong.append((code, t, x))
    # a check sum of 15 bits: one wrong letter or two swapped ones are always seen; a lost letter in 1 of 32,768 is not
    hard = [w for w in wrong if len(w[0]) == len(w[1])]
    check(not hard, 'B no wrong or swapped letter gives another outfit (%d tries)' % tried, hard[:2])
    check(len(wrong) <= 3, 'B nor do lost or doubled ones (%d of %d)' % (len(wrong), tried), wrong[:3])
    x = X.find('XO1-L-12F0-KP2E-BAD')
    check(len(x) == 1 and x[0]['problem'] == 'share_checksum', 'B and it says so: a letter is wrong', x)
    x = X.find('XO1-L-12F0-KP2')
    check(len(x) == 1 and x[0]['problem'] == 'share_bad_code', 'B a part of a code says so', x)
    x = X.find('XO3-L-12F0-KP2E-BAC')          # (2026-12-23: XO2 is ours now, the whole look; the next one is newer)
    check(len(x) == 1 and x[0]['problem'] == 'share_version', 'B a code of a newer version says so', x)
    x = X.find('XO2-L-12F0-KP2E-BAC')          # an XO1 code with its 1 made a 2: never read as a look
    check(len(x) == 1 and x[0].get('problem') in ('share_bad_code', 'share_checksum'), 'B an XO1 code with another number is no look', x)
    junk = ''.join(rnd.choice('XO1-LJ0123456789ABCDEFGHJK \n*`') for _ in range(60000))
    t = time.time()
    got = X.find(junk) + X.find('XO1-L-' * 9000) + X.find('XO1-L-' + 'Z' * 60000) + X.find('XO1-L-Z ' + 'Z ' * 30000) + X.find('-' * 64000) + X.find('\u200b' * 64000)
    check(time.time() - t < 5 and all(y.get('problem') for y in got), 'B rubbish is read fast and gives nothing', (time.time() - t, [y for y in got if not y.get('problem')][:2]))
    check(X.find(None) == [] and X.find('') == [] and len(X.find(('XO1-L-12F0-KP2E-BAC\n') * 100)) == X.MAX_CODES, 'B no text; 100 codes: the first %d' % X.MAX_CODES)


# ---------------------------------------------------------------- C
def c():
    kits, name = [['c3eec7e4', BASE], ['a66d06e4', '1e2f0834'], ['975df912', '12345678']], 'Night rider'
    code = X.make(1, kits, name, 'dook')
    real = (1, kits, name, 'dook')
    good = {
        'alone': code, 'in a sentence': 'yo take my fit %s its fire' % code, 'bold': '**%s**' % code, 'in a code box': '`%s`' % code, 'in a block': '```\n%s\n```' % code, 'struck': '~~%s~~' % code,
        'underlined': '__%s__' % code, 'slanted': '_%s_' % code, 'hidden': '||%s||' % code, 'quoted': '> %s' % code, 'in brackets': '(%s)' % code, 'with a full stop': code + '.', 'with a comma': code + ',thanks',
        'small letters': code.lower(), 'a phone\'s dashes': code.replace('-', '\u2013'), 'other dashes': code.replace('-', '\u2011'), 'spaces around the dashes': code.replace('-', ' - ', 3), 'cut by a line break': code[:41] + '\n' + code[41:],
        'cut by a space': code[:41] + ' ' + code[41:], 'a word behind a dash': code + '-nice', 'words behind': code + ' and my car', 'an invisible sign': code[:20] + '\u200b' + code[20:], 'O and I typed for 0 and 1': code.replace('0', 'O').replace('XO1', 'XO1')[:4] + code[4:].replace('0', 'O').replace('1', 'I'),
        'an old name before it': 'Night rider: ' + code, 'an emoji before it': '\U0001f525' + code, 'after an address': 'https://discord.gg/vmpcVMerAN ' + code, 'a tab': '\t' + code + '\t', 'Windows lines': 'my fit\r\n%s\r\nok' % code,
        # 2.2.0, our tester: slips of a hand that types it
        'a zero for the O': 'X0' + code[2:], 'an I for the 1': 'XOI' + code[3:], 'an l for the 1': 'xol' + code[3:], 'the first dash left out': 'XO1' + code[4:],
        'a dash before it, as in a list': '-' + code, 'in a list with dashes': 'my fits\n- %s\n- soon' % code, 'dots for the dashes': code.replace('-', '.'),
        'underscores for the dashes': code.replace('-', '_'), 'two dashes for one': code.replace('-', '--'), 'an invisible sign behind each dash': code.replace('-', '-\u200b'),
        'letters as wide as Japanese ones': ''.join(chr(ord(y) + 0xfee0) for y in code)}
    for what, t in good.items():
        x = X.find(t)
        check(len(x) == 1 and not x[0].get('problem') and (x[0]['nth'], x[0]['kits'], x[0]['name'], x[0]['look']) == real and x[0]['code'] == code, 'C %s' % what, x)
        if x:
            rest = t[:x[0]['at']] + t[x[0]['end']:]
            check(not X.find(rest) and '3Y3X' not in rest.upper(), 'C %s: the code is cut out whole' % what, rest)
    one = X.make(0, [['4f04ec27', BASE]])
    for sep in ('\n', ' ', ', ', ' / ', ' + ', ' | ', '', '-', ';', '_'):      # (2.2.0, our tester: '' glued together, the second one was lost)
        x = X.find(one + sep + code)
        check([y.get('code') for y in x] == [one, code], 'C two codes with %r between' % sep, x)
        x = X.find(code + sep + one + sep + code)
        check([y.get('code') for y in x] == [code, one, code], 'C three codes with %r between' % sep, x)
    x = X.find(one[:-2] + one[-1] + code)
    check([y.get('code') for y in x if not y.get('problem')] == [code] and len(x) == 2, 'C a good code glued behind one with a letter lost', x)
    x = X.find(one + '\n' + code[:40] + '\n' + one)
    check([y.get('problem') for y in x] == [None, 'share_bad_code', None], 'C a broken one between two good ones', [y.get('problem') or y['code'] for y in x])
    for t in ('foo' + code, 'https://x.example/' + code, 'AXO1-L-12F0-KP2E-BAC', 'XO-L-12F0', 'XO1-M-12F0-KP2E-BAC', 'XO1', 'XO1-L-', 'XOXO-1-L', 'xo xo -L- hi'):
        check(not [y for y in X.find(t) if not y.get('problem')], 'C no code: %s' % t[:40], X.find(t))


# ---------------------------------------------------------------- D
def d():
    import anypiece as AP
    import app
    import lookcodes
    import npc_ids
    import share_route
    import sharecodes
    import sharescan
    kits = [['c3eec7e4', BASE], ['b0bab3f2', BASE], ['975df912', 'cf0f312f'], ['a66d06e4', '1e2f0834']]
    code, one = X.make(1, kits, 'Night rider'), X.make(0, [['4f04ec27', BASE]])
    sg = lookcodes.kits_code('jason', kits)
    norm = lambda r: json.loads(json.dumps(r, sort_keys=True))      # noqa: E731
    # Paste anything: an outfit with every piece, a single piece as a card like the id
    r = app.any_piece('look at this %s nice' % code, 1)
    o = (r['outfits'] or [{}])[0]
    check(len(r['outfits']) == 1 and not r['items'] and o['who'] == 1 and o['name'] == 'Night rider' and [[i['id'], i['state']] for i in o['items']] == kits and not o['problem'] and o['code'] == code,
          'D Paste anything: the whole outfit', norm(r))
    r1 = app.any_piece(one, 0)
    r2 = app.any_piece('0x4F04EC27', 0)
    check(norm(r1) == norm(r2) and len(r1['items']) == 1, 'D Paste anything: one piece is the card its id gives', (norm(r1)['items'][:1]))
    for t in (sg['code'], sg['short'] or sg['code']):
        s = (app.any_piece('Night rider: ' + t, 1)['outfits'] or [{}])[0]
        check(s.get('name') == 'Night rider' and norm(s.get('items')) == norm(o['items']), 'D Save Garage\'s code of the same outfit gives the same cards: %s' % t[:4], s)
    x = app.any_piece(code[:-1] + ('A' if code[-1] != 'A' else 'B') + ' and ' + one, 1)
    check([y['problem'] for y in x['outfits']] == ['share_checksum'] and [y['id'] for y in x['items']] == ['4f04ec27'], 'D a wrong letter is said, the other piece is read', norm(x))
    v = X.make(0, [], '', 'vicki')
    x = app.any_piece(v, 0)['outfits']
    check(len(x) == 1 and x[0]['look'] == {'id': 'vicki', 'name': 'Vicki'} and not x[0]['items'], 'D a code with a look alone', x)
    x = app.any_piece(X.make(0, [['4f04ec27', BASE]], '', 'no_such_look'), 0)['outfits']
    check(len(x) == 1 and x[0]['look'] is None and x[0]['lookGone'] and len(x[0]['items']) == 1, 'D a look this version does not have is said', x)
    rnd, no = random.Random(8), []                                    # 2.2.0, our tester: their order, ours and Save Garage's mixed; more than fit
    for _ in range(30):
        parts = []
        for _ in range(rnd.randrange(2, 8)):
            w, ks = rnd.randrange(2), rnd.sample(kits, rnd.randrange(2, 5))
            parts.append(X.make(w, ks) if rnd.random() < .5 else lookcodes.kits_code(('lucia', 'jason')[w], ks)['code'])
        parts = list(dict.fromkeys(parts))
        said = [y['code'] for y in AP.read(rnd.choice(('\n', ' ', ', ')).join(('my fit ' if rnd.random() < .3 else '') + y for y in parts))['outfits']]
        if said != parts:
            no.append((parts, said))
    check(not no, 'D several outfits in one text stay in their order', no[:1])
    x = AP.read('\n'.join(X.make(0, kits[:2], 'Fit %d' % k) for k in range(11)))
    check(len(x['outfits']) == AP.SETS_MAX and x['more'] == 11 - AP.SETS_MAX, 'D more outfits than fit are said', (len(x['outfits']), x['more']))
    x = AP.read('\n'.join([code, sg['code'], code, sg['code']]))
    check([y['code'][:3] for y in x['outfits']] == ['XO1', 'SG1'] and x['more'] == 0, 'D the same code twice is one card', [y['code'] for y in x['outfits']])
    names = app.any_piece('My beach fit: %s\nMichael\'s night look:\n%s' % (X.make(0, kits[:2]), X.make(0, kits[2:])), 0)['outfits']
    check([y['name'] for y in names][:1] == ['My beach fit'], 'D the words before a code are its name', [y['name'] for y in names])
    # Paste a code
    got = lambda t, who=1: app.share_detect('', t, who)['items']      # noqa: E731
    p, q = got(code), got('Night rider: ' + sg['code'])
    check(len(p) == 1 and p[0]['kind'] == 'outfit' and p[0]['name'] == 'Night rider' and norm(p[0]['read']['kits']) == norm(q[0]['read']['kits']), 'D Paste a code: the outfit', norm(p))
    p, q = got(one, 0), got('0x4F04EC27', 0)
    check(norm(p) == norm(q) and len(p) == 1, 'D Paste a code: one piece', norm(p))
    b0 = (DATA / 'learn' / 'save02.dat').read_bytes()
    p, q = (share_route.detect(b0, t, 0, True)['items'] for t in (X.expand(one, 'sg', True), '0x4F04EC27'))
    check(norm(p) == norm(q) and p[0]['kind'] == 'piece', 'D Paste a code: one piece, with a save open', norm(p))
    p = got(X.make(0, kits[:2], '', 'vicki'), 0)
    check(sorted(y['kind'] for y in p) == ['look', 'outfit'], 'D Paste a code: the clothes and the look', [y['kind'] for y in p])
    # Share codes: one code, a whole message
    p, q = app.share_read(code), app.share_read(sg['code'])
    check(norm(p) == norm(q), 'D Share codes: read as Save Garage\'s', norm(p))
    check(app.share_read(one)['kits'][0]['item'] == '4f04ec27', 'D Share codes: one piece')
    p = app.share_scan('fits of today\n1. Night rider %s\n2. chain %s' % (code, one))
    check([y['kind'] for y in p['items']] == ['outfit', 'outfit'], 'D Share codes: a whole message', norm(p))
    # Build from IDs
    p = app.npc_ids_read('jason', code)
    q = app.npc_ids_read('jason', '\n'.join('0x' + k for k, _ in kits))
    check([y['id'] for y in p['pieces']] == [y['id'] for y in q['pieces']], 'D Build from IDs: its pieces', [y['id'] for y in p['pieces']])
    # a code with a wrong letter is refused with its reason everywhere
    broken = code[:-1] + ('A' if code[-1] != 'A' else 'B')
    for what, fn in (('Paste a code', lambda: app.share_detect('', broken, 1)), ('Share codes', lambda: app.share_read(broken)), ('a message', lambda: app.share_scan(broken)), ('Build from IDs', lambda: app.npc_ids_read('jason', broken))):
        try:
            fn()
            check(False, 'D %s refuses a wrong letter' % what)
        except app.Fail as e:
            check(e.code == 'share_checksum' or 'share_checksum' in str(e.detail), 'D %s says that a letter is wrong' % what, (e.code, e.detail))
    # without one of ours nothing changed: the same answer as the readers give themselves
    texts = ['Night rider: ' + sg['code'], (sg['short'] or sg['code']), '0x4F04EC27', 'fits\n1. a ' + sg['code'] + '\n2. b ' + (sg['short'] or sg['code']), 'hello', 'XO XO love', '4F04EC27 C3EEC7E4']
    for t in texts:
        check(X.expand(t, 'sg', True) == t, 'D a text without our code stays as it is: %r' % t[:20])
    look = bool(app.money_policy(app.policy_now()).get('characters'))
    for t in texts:
        check(norm(app.share_detect('', t, 0)) == norm(share_route.detect(None, t, 0, look)), 'D Paste a code reads it as before: %r' % t[:20])
    check(norm(app.share_scan(texts[3])) == norm(sharescan.scan(texts[3])) and norm(app.share_read(sg['code'])) == norm(sharecodes.read(sg['code'])), 'D Share codes too')
    check(norm(app.npc_ids_read('lucia', texts[6])) == norm(npc_ids.read('lucia', texts[6], None, None, None)), 'D Build from IDs too')
    r = AP.read(sg['code'] + ' SGBODY1-4f49ac80 XO1-J-ZZZZ')
    check(r['said'] == ['SGBODY1-4f49ac80'] and len(r['outfits']) == 2, 'D the codes of other things are still passed on', (r['said'], len(r['outfits'])))


# ---------------------------------------------------------------- E
def e_job(job):
    """What a character wears in save i, as a code, into save j (their own Prepare, test_stay_on.App)."""
    i, j, nth, kind = job
    import anypiece as AP
    import test_stay_on as TS
    import wear_now as W
    out, tag = [], 'E save%02d %s -> save%02d%s' % (i, X.WHO[nth], j, ' (one piece)' if kind else '')
    tell = lambda c, w, x='': out.append((bool(c), tag + ': ' + w, str(x)[:300])) or bool(c)      # noqa: E731
    a_, b_ = TS.save(i), TS.save(j)
    wears = lambda b: next(x for x in W.read(b) if x['inv'] == nth)      # noqa: E731
    there = wears(a_)
    if there['problem'] or wears(b_)['problem']:
        return out, 'no layout'
    kits = [[k, s] for k, s, place in there['on'] if place][:24]
    if not kits:
        return out, 'wears nothing'
    if kind:
        kits = kits[kind % len(kits):][:1]
    code = X.make(nth, kits)
    r = AP.read('here you go %s :)' % code, 1 - nth)          # (the other side is open: the code says whose it is)
    r = AP.here(r, lambda n, k: W.ask(b_, n, k))
    items = r['outfits'][0]['items'] if r['outfits'] else r['items']
    if not tell(len(items) == len(kits) and all(x['who'] == nth for x in items) and not (r['outfits'] and r['outfits'][0]['problem']), 'every piece is read, for the right character', (len(items), len(kits))):
        return out, 'read'
    want, close, none = [], 0, []
    for x, (kit, state) in zip(items, kits):
        if x['way'] in ('shop', 'npc') and x['use'] and x['use']['id'] == kit:
            want.append([kit, x['use']['state']])
        elif x['way'] in ('shop', 'npc'):
            want.append([kit, state])
        elif x['use']:
            close += 1
            want.append([x['use']['id'], x['use']['state']])
        else:
            none.append(kit)
    seen, one = set(), []
    for k, s in want:
        if k not in seen:
            seen.add(k)
            one.append([k, s])
    if not one:
        return out, 'nothing of it goes on'
    A = TS.App()
    new, hist = A.prepare(b_, {'changes': [], 'wearNow': [{'inv': nth, 'on': one, 'off': [], 'only': not kind}]})
    if not isinstance(new, bytes):
        tell(getattr(new, 'code', '') in ('no_changes', 'nothing_to_do') or 'nothing' in str(new.detail).lower() or new.code == 'no_change', 'it goes on', (new.code, new.detail, getattr(new, 'why', None), getattr(new, 'piece', None)))
        return out, 'nothing to change'
    now = {k: s for k, s, _ in wears(new)['on']}
    tell(all(now.get(k) == s for k, s in one), 'everything of it is on, in its way of wearing', [(k, s, now.get(k)) for k, s in one if now.get(k) != s])
    played = TS.game_saves(new, nth)
    tell(all(k in {q for q, _, _ in wears(played)['on']} for k, _ in one), 'and still on after a save in the game')
    if not kind:                                             # everything he wears: nothing of the old clothes stays (but underwear)
        old = [k for k, _, place in wears(b_)['on'] if place and place not in W.UNDER and k not in {q for q, _ in one}]
        tell(not [k for k in old if k in now], 'the clothes worn before are off', [k for k in old if k in now])
        again = X.make(nth, [[k, now[k]] for k, _ in one])
        tell(X.find(again)[0]['kits'] == one, 'the code of what is worn now gives the same again', again)
    return out, '%d on, %d close, %d none' % (len(one) - close, close, len(none))


def e():
    jobs = [(i, j, n, 0) for i in range(1, 9) for j in (i % 8 + 1, (i + 3) % 8 + 1) for n in (0, 1)] + [(i, i % 8 + 1, n, k) for i in range(1, 9) for n in (0, 1) for k in (1, 4)]
    with ProcessPoolExecutor(min(8, os.cpu_count() or 1)) as ex:
        for job, (rows, note) in zip(jobs, ex.map(e_job, jobs)):
            for good, what, more in rows:
                check(good, what, more)
            print('  E', job, note)


# ---------------------------------------------------------------- F
FIXED2 = (   # (who, kits, name, look, parts, npc, code): never changes
    (1, [['c3eec7e4', BASE]], 'Test', None,
     [{'how': 'bb', 'kind': 'style', 'id': '1a89f2ea'}, {'how': 'lp', 'id': 'j-eyes-0badf00d'}, {'how': 'lp', 'id': 'j-tattoos-0123456789'}, {'how': 'ink', 'id': 'b18cfc9a'},
      {'how': 'cos', 'id': '3fc7a60f'}, {'how': 'body', 'kits': ['76dc7729', 'e5e43420'], 'whole': True}],
     None, 'XO2-J-1P3X-V3Y8-C000-TH7S-EM81-GBNQ-R0TG-1014-D2PF-2B05-HHKY-9N00-FY7M-R7T0-VPVH-VJKS-F46G-G1N8-SBKE-GYMG'),
    (0, [], '', None, [], {'face': [['abcdef01', BASE]], 'hair': [['abcdef04', BASE]], 'body': [['abcdef02', 'abcdef03']], 'outfit': [], 'dressed': True, 'crowd': 'x_1234567890abcdef_7'},
     'XO2-L-00W0-83AY-DXW0-G3AY-DXW2-03AY-DXW1-DBSQ-QG60-C938-NKRJ-2NWV-VRE5-67'),
)


def whole_rnd(rnd, n):
    """A random whole look: (kits, parts, npc) as make() takes them."""
    kits = outfit(rnd, rnd.choice((1, 3, 12, 24))) if rnd.random() < .8 else []
    h8 = lambda: '%08x' % rnd.randint(1, 0xffffffff)      # noqa: E731
    parts, seen = [], set()
    for _ in range(rnd.randint(0, 30)):
        t = rnd.choice(('bb', 'lp', 'lps', 'ink', 'cos'))
        x = ({'how': 'bb', 'kind': rnd.choice(X.BB_KINDS), 'id': h8()} if t == 'bb' else {'how': 'lp', 'id': '%s-%s-%s' % ('lj'[n], rnd.choice(X.LP_KINDS), h8())} if t == 'lp'
             else {'how': 'lp', 'id': '%s-%s-%010x' % ('lj'[n], rnd.choice(X.LP_KINDS), rnd.randint(1, 2 ** 40 - 1))} if t == 'lps' else {'how': t, 'id': h8()})
        if repr(sorted(x.items())) not in seen:
            seen.add(repr(sorted(x.items())))
            parts.append(x)
    if rnd.random() < .4:
        parts.append({'how': 'body', 'kits': sorted({h8() for _ in range(rnd.randint(1, 35))}), 'whole': rnd.random() < .5})
    npc = None
    if rnd.random() < .25:
        npc = {g: [[h8(), rnd.choice((BASE, h8()))] for _ in range(rnd.randint(1 if g == 'face' else 0, 6))] for g in ('face', 'hair', 'body', 'outfit')}
        npc.update(dressed=rnd.random() < .5, crowd=rnd.choice((None, 'x_%08x_%d' % (rnd.randint(1, 2 ** 32 - 1), rnd.randint(0, 127)), 'x_%016x_%d' % (rnd.randint(1, 2 ** 64 - 1), rnd.randint(0, 127)))))
    if not kits and not parts and not npc:
        parts = [{'how': 'ink', 'id': h8()}]
    return kits, parts, npc


def same_parts(a, b):
    key = lambda x: (x['how'], x.get('kind', ''), x.get('id', ''), tuple(sorted(x.get('kits') or ())), bool(x.get('whole')))      # noqa: E731
    want = [dict(y, kind=y.get('kind') or ('' if y['how'] != 'lp' else y['id'].split('-')[1])) for y in a]
    return sorted(map(key, want)) == sorted(map(key, b))


def f_format():
    for who, kits, name, look, parts, npc, fixed in FIXED2:
        code = X.make(who, kits, name, look, parts, npc)
        x = X.find('a ' + code + ' b')
        check(code == fixed and len(x) == 1 and x[0]['kits'] == kits and same_parts(parts, x[0]['parts']) and x[0]['npc'] == (dict(npc) if npc else None) and x[0]['code'] == code,
              'F a fixed whole look is the same code for good and reads back', (code, x))
    for who, kits, name, look, code in FIXED:
        check(X.make(who, kits, name, look, [], None) == code, 'F a code of clothes alone stays the XO1 code it was', code)
    rnd, rows, miss = random.Random(223), [], []
    looks = sorted((v[0], v[1]) for v in X._looks().values())
    for i in range(3000):
        n = rnd.randint(0, 1)
        kits, parts, npc = whole_rnd(rnd, n)
        name, look = rnd.choice(NAMES), rnd.choice([y for x, y in looks if x == n]) if i % 3 == 0 else None
        try:
            code = X.make(n, kits, name, look, parts, npc)
        except X.XoError as e:
            miss.append(('refused', str(e), len(parts)))
            continue
        rows.append([n, kits, name, look, parts, npc, code])
        x = X.find('so %s ok' % code)
        want_npc = None if npc is None else dict(npc, crowd=npc.get('crowd'))
        good = len(x) == 1 and not x[0].get('problem') and x[0]['kits'] == kits and same_parts(parts, x[0]['parts']) and x[0]['npc'] == want_npc and x[0]['look'] == look and x[0]['code'] == code
        if not good or not code.startswith('XO2-' if parts or npc else 'XO1-') or len(code) > 2000:
            miss.append((code, x))
    check(not miss, 'F 3,000 random whole looks come out of their code exactly as they went in (%d not)' % len(miss), miss[:2])
    big = max(len(r[6]) for r in rows)
    check(big <= 2000, 'F the longest of them fits in one Discord message (%d letters)' % big)
    # what one character can wear at most, with 40 tattoos: still one message
    full = [{'how': 'bb', 'kind': k, 'id': '%08x' % (i + 1)} for i, k in enumerate(X.BB_KINDS)] + [{'how': 'ink', 'id': '%08x' % (100 + i)} for i in range(40)] + \
        [{'how': 'cos', 'id': '%08x' % (200 + i)} for i in range(6)] + [{'how': 'lp', 'id': 'j-eyes-%08x' % 300}, {'how': 'body', 'kits': ['%08x' % (400 + i) for i in range(35)], 'whole': True}]
    code = X.make(1, [['%08x' % (500 + i), rnd.choice(X.WAYS)] for i in range(24)], 'x' * 32, None, full)
    check(len(code) <= 2000, 'F 24 clothes, hair, 40 tattoos, 6 shop items, eyes, 35 body sliders and a name: %d letters' % len(code))
    for what, args in (('a part of the other character', (0, [], '', None, [{'how': 'lp', 'id': 'j-hair-12345678'}])), ('a part twice', (0, [], '', None, [{'how': 'ink', 'id': '12345678'}] * 2)),
                       ('two bodies', (0, [], '', None, [{'how': 'body', 'kits': ['12345678']}, {'how': 'body', 'kits': ['12345679']}])), ('a kind nobody has', (0, [], '', None, [{'how': 'bb', 'kind': 'nose', 'id': '12345678'}])),
                       ('an empty id', (0, [], '', None, [{'how': 'cos', 'id': '00000000'}])), ('an NPC without a face', (0, [], '', None, [], {'face': [], 'hair': [['12345678', BASE]]}))):
        try:
            X.make(*args)
            check(False, 'F %s is refused' % what)
        except X.XoError:
            check(True, 'F %s is refused' % what)
    bad = 0
    for r in rows[:400]:                                   # one letter changed: never another look
        code = r[6]
        i = rnd.randrange(6, len(code))
        if code[i] == '-':
            continue
        y = code[:i] + rnd.choice([c for c in X.ABC if c != code[i].upper()]) + code[i + 1:]
        x = X.find(y)
        if x and not x[0].get('problem') and (x[0]['kits'], x[0]['parts'], x[0]['npc']) != (r[1], X.find(code)[0]['parts'], X.find(code)[0]['npc']):
            bad += 1
    check(bad <= 1, 'F a letter typed wrong is not read as another look (%d of 400)' % bad)
    # 2026-12-23 every part of another character look_parts offers (a set, and since e2f1d7cd each tattoo / make-up piece alone) goes into a
    # code and back, and Paste anything gives it; a set and one of its own pieces together give each kit once
    import anypiece as AP
    import look_parts as LP
    miss, single, twice = [], 0, []
    for nth, who in enumerate(X.WHO):
        offer = LP.offer()[who]
        for r in offer:
            code = X.make(nth, [], '', None, [{'how': 'lp', 'id': r['id']}])
            got = AP.read(code, nth)['outfits'][0]['parts']
            single += len(r['kits']) == 1 and r['kind'] in ('tattoos', 'skin')
            if X.find(code)[0]['parts'] != [{'how': 'lp', 'kind': r['kind'], 'id': r['id']}] or [p['rows'][0]['id'] for p in got] != [r['id']]:
                miss.append(r['id'])
        one = {r['kits'][0]: r['id'] for r in offer if len(r['kits']) == 1}
        for r in [r for r in offer if len(r['kits']) > 1 and any(k in one for k in r['kits'])][:20]:
            ids = [r['id']] + [one[k] for k in r['kits'] if k in one]
            got = AP.read(X.make(nth, [], '', None, [{'how': 'lp', 'id': i} for i in ids]), nth)['outfits'][0]['parts']
            if [p['rows'][0]['id'] for p in got] != [r['id']]:
                twice.append((r['id'], [p['rows'][0]['id'] for p in got]))
    check(not miss and single >= 262, 'F every part of other characters (%d single tattoo and make-up pieces) goes into a code and back, and is read' % single, miss[:4])
    check(not twice, 'F a set and its own pieces in one code: each piece once (the set)', twice[:2])
    # 2026-12-23 a look's name: the sender's name for it comes out on the other side, cut at 32 bytes, as plain text: no markup, no address
    bad = []
    for name, want in (('Beach night', 'Beach night'), ('see https://evil.com/x now', 'see now'), ('discord.gg/abc join', 'join'), ('<img src=x onerror=1>', 'img src=x onerror=1'),
                       ('javascript:alert(1) hi', 'hi'), ('Mr. Smith 3.5', 'Mr. Smith 3.5'), ('東京ドリフト東京ドリフト東京ドリフト', '東京ドリフト東京ドリ'), ('a' * 60, 'a' * 32)):
        code = X.make(1, [['4f04ec27', BASE]], name, None, [{'how': 'ink', 'id': '12345678'}])
        got = AP.read('look: ' + code, 0)['outfits'][0]['name']
        if got != want or re.search(r'[<>`]|https?:|www\.|\.gg\b|javascript:', got):
            bad.append((name, got))
    check(not bad, 'F a name in a code comes out as the sender gave it, cut at 32 bytes, plain text only (no markup, no address)', bad)
    # 2026-12-23 Match body to face: type 7 (MORE), entry 0: with a look or an NPC, both ways, once; twice or without a face no code
    def raw(n, look_hash, groups):
        """A code made bit by bit (no maker of ours makes these: the reader must refuse them)."""
        bits = []
        put = lambda x, k: bits.extend((x >> i) & 1 for i in range(k - 1, -1, -1))      # noqa: E731
        put(0, 5), put(0, 1), put(1 if look_hash is not None else 0, 1)
        if look_hash is not None:
            put(look_hash, 32)
        put(len(groups), 4)
        for t, sub in groups:
            put(t, 3), put(0, 7), put(sub, 4)
        while len(bits) % 5:
            bits.append(0)
        put(X._crc15([n] + bits), 15)
        t = ''.join(X.ABC[int(''.join(map(str, bits[i:i + 5])), 2)] for i in range(0, len(bits), 5))
        return 'XO2-%s-%s' % ('LJ'[n], '-'.join(t[i:i + 4] for i in range(0, len(t), 4)))
    npc1 = {'face': [['abcdef01', BASE]], 'hair': [], 'body': [], 'outfit': []}
    skin_ok, look = [], next(y for x, y in sorted((v[0], v[1]) for v in X._looks().values()) if x == 1)
    for args in ((1, [['c3eec7e4', BASE]], '', look, [{'how': 'skin'}]), (0, [], 'A', None, [{'how': 'skin'}, {'how': 'ink', 'id': '12345678'}], npc1)):
        code = X.make(*args)
        x = X.find('a ' + code + ' b')
        js = subprocess.run([shutil.which('node'), '-e', "global.window={};require(%s);const a=JSON.parse(process.argv[1]);process.stdout.write(window.XOCodes.make(a[0],a[1],{name:a[2],look:a[3]||'',parts:a[4],npc:a[5]||null}))" % json.dumps(str(HERE.parent / 'ui' / 'xo-codes.js')), json.dumps(list(args))],
                            capture_output=True, text=True, encoding='utf-8', timeout=60).stdout if shutil.which('node') else code
        got = AP.read(code, args[0])['outfits'][0]
        skin_ok.append(len(x) == 1 and {'how': 'skin'} in x[0]['parts'] and js == code and got['skin'] is True)
    check(all(skin_ok) and len(skin_ok) == 2, 'F Match body to face goes into a code with a look and with an NPC and back, the page makes the same, Paste anything says skin', skin_ok)
    refused = []
    for what, args in (('alone', (1, [['c3eec7e4', BASE]], '', None, [{'how': 'skin'}])), ('twice', (1, [], '', look, [{'how': 'skin'}, {'how': 'skin'}]))):
        try:
            X.make(*args)
            refused.append(what)
        except X.XoError:
            pass
    for what, code in (('alone', raw(1, None, [(7, 0)])), ('twice', raw(1, X.look_hash(1, look), [(7, 0), (7, 0)])), ('a newer kind', raw(1, X.look_hash(1, look), [(7, 4)]))):
        x = X.find(code)
        if len(x) != 1 or not x[0].get('problem'):
            refused.append(what + ' read')
    ok_raw = X.find(raw(1, X.look_hash(1, look), [(7, 0)]))
    check(not refused and ok_raw and not ok_raw[0].get('problem') and ok_raw[0]['parts'] == [{'how': 'skin'}], 'F Match body to face alone, twice or of a newer kind is no code (maker and reader); with a face it is', (refused, ok_raw))
    # 2026-12-23 Take from this NPC: MORE 1/2/3 = the look WITHOUT its face/hair/body; only with a look of the list, each once, never all three
    W2 = [{'how': 'without', 'id': 'hair'}, {'how': 'skin'}, {'how': 'without', 'id': 'body'}]
    code = X.make(1, [['c3eec7e4', BASE]], '', look, W2)
    jsw = subprocess.run([shutil.which('node'), '-e', "global.window={};require(%s);const a=JSON.parse(process.argv[1]);process.stdout.write(window.XOCodes.make(a[0],a[1],{look:a[2],parts:a[3]}))" % json.dumps(str(HERE.parent / 'ui' / 'xo-codes.js')),
                          json.dumps([1, [['c3eec7e4', BASE]], look, list(reversed(W2))])], capture_output=True, text=True, encoding='utf-8', timeout=60).stdout if shutil.which('node') else code
    got = AP.read(code, 1)['outfits'][0]
    check(jsw == code and sorted(map(str, X.find(code)[0]['parts'])) == sorted(map(str, W2)) and got['without'] == ['hair', 'body'] and got['skin'] is True
          and X.make(1, [], '', look, None) == X.make(1, [], '', look, []), 'F a look without its hair and body (+ Match body to face) goes into a code and back, in any order the same code; the whole person writes nothing new', (code, jsw, got.get('without')))
    bad = []
    for what, args in (('without a look', (1, [['c3eec7e4', BASE]], '', None, [{'how': 'without', 'id': 'face'}])), ('with an NPC only', (0, [], '', None, [{'how': 'without', 'id': 'face'}], npc1)),
                       ('all three', (1, [], '', look, [{'how': 'without', 'id': p} for p in X.WITHOUT])), ('twice', (1, [], '', look, [{'how': 'without', 'id': 'face'}] * 2)),
                       ('clothes', (1, [], '', look, [{'how': 'without', 'id': 'clothes'}]))):
        try:
            X.make(*args)
            bad.append(what)
        except X.XoError:
            pass
    for what, code in (('read without a look', raw(1, None, [(7, 1)])), ('read all three', raw(1, X.look_hash(1, look), [(7, 1), (7, 2), (7, 3)])), ('read twice', raw(1, X.look_hash(1, look), [(7, 2), (7, 2)])),
                       ('read a newer one', raw(1, X.look_hash(1, look), [(7, 4)]))):
        x = X.find(code)
        if len(x) != 1 or not x[0].get('problem'):
            bad.append(what)
    check(not bad, 'F Take from this NPC: without a look, with an NPC only, all three, twice or a part that is no face/hair/body is no code (maker and reader)', bad)
    # 2026-12-23 (review) "Paste a code" never cuts our whole look down to its clothes: one 'whole' card with all it holds
    import app as APP
    npc1 = {'face': [['abcdef01', BASE]], 'hair': [], 'body': [], 'outfit': []}
    cases = (('parts only', X.make(1, [], '', None, [{'how': 'ink', 'id': 'b18cfc9a'}, {'how': 'bb', 'kind': 'style', 'id': '1a89f2ea'}]), {'wear': 0, 'hair': 1, 'ink': 1, 'npc': False}),
             ('clothes + parts', X.make(1, [['c3eec7e4', BASE]], 'Night', None, [{'how': 'bb', 'kind': 'style', 'id': '1a89f2ea'}]), {'wear': 1, 'hair': 1, 'npc': False}),
             ('NPC only', X.make(0, [], '', None, None, npc1), {'wear': 0, 'npc': True}),
             ('clothes + parts + NPC', X.make(1, [['c3eec7e4', BASE]], '', None, [{'how': 'ink', 'id': 'b18cfc9a'}], npc1), {'wear': 1, 'ink': 1, 'npc': True}))
    bad = []
    for what, code, want in cases:
        items = APP.share_detect('', 'look: %s :)' % code, 1)['items']
        k = (items[0].get('read') or {}).get('kinds') or {} if items else {}
        if len(items) != 1 or items[0]['kind'] != 'whole' or items[0]['code'] != code or any(k.get(a) != b for a, b in want.items()) or 'SG' in X.expand(code, 'sg', True):
            bad.append((what, [(i['kind'], i['problem']) for i in items], k))
    check(not bad, 'F Paste a code: a whole look (parts only, clothes + parts, an NPC only, all of them) is ONE whole card, never cut to its clothes', bad)
    r = APP.npc_ids_read('jason', 'look ' + cases[3][1])
    check(r.get('xoMore') and r['xoMore'][0]['code'] == cases[3][1] and r['xoMore'][0]['kinds']['ink'] == 1 and r['xoMore'][0]['kinds']['npc'] and 'c3eec7e4' in json.dumps(r),
          'F Build from IDs: the clothes of a whole-look code go in as before, and what else it holds is named (xoMore) for the Studio', r.get('xoMore'))
    # 2026-12-23: the Fitting room's code box: a code of hair alone holds no clothes, but it is no "no code": what it holds is named, with the clothes and without
    old = APP._find_slot, APP._slot_bytes
    try:
        APP._find_slot, APP._slot_bytes = (lambda f: {'file': f}), (lambda s: TS_SAVE)
        import test_stay_on as TS
        TS_SAVE = TS.save(1)
        c1, c2 = APP.share_apply('x', 1, '9dc7a0b3', cases[0][1]), APP.share_apply('x', 1, '9dc7a0b3', cases[3][1])
        import outfit_studio as OST
        L = next(l for l in OST.studio(TS_SAVE, 1)['looks'] if l['kind'] == 'game' and not l.get('allow') and not l.get('unsure') and not l.get('watch') and len(l['kits']) >= 3)
        c3 = APP.share_apply('x', 1, '9dc7a0b3', X.make(1, L['kits'], '', None, [{'how': 'ink', 'id': 'b18cfc9a'}]))
        try:
            APP.share_apply('x', 1, '9dc7a0b3', 'hello there'); plain = ''
        except APP.Fail as e:
            plain = e.code
        check(c1.get('kind') == 'outfit' and not (c1.get('target') or {}).get('kits') and c1['xoMore'][0]['code'] == cases[0][1] and c2.get('xoMore') and c2.get('kind') == 'piece' and c2.get('id') == 'c3eec7e4' and c3.get('kind') == 'outfit' and c3['xoMore'][0]['kinds']['ink'] == 1 and plain == 'share_not_code',
              'F the code box of the Fitting room: a code without clothes is named as one, not refused as no code; one with clothes puts them in and names the rest; a text without a code is refused as before', (c1, c2, c3, plain))
        # 2026-12-23 (lead, seen live: "Copy all" of the share window in the same box: "Nothing in this code fits here"): several codes, or
        # several items' numbers, in one text are one outfit
        some = [k for k in L['kits'] if k[0] not in ('00000000',)][:6]
        want = {k[0] for k in APP.share_apply('x', 1, '9dc7a0b3', X.make(1, some, '', None))['target']['kits']} if len(some) > 1 else set()
        lines = '\n'.join('%s \u00b7 piece %d' % (X.make(1, [k], '', None), n) for n, k in enumerate(some))
        ids = 'my fit:\n' + '\n'.join('0x%s some name' % k[0].upper() for k in some)
        m1, m2 = APP.share_apply('x', 1, '9dc7a0b3', lines), APP.share_apply('x', 1, '9dc7a0b3', ids)
        m3 = APP.share_apply('x', 1, '9dc7a0b3', cases[0][1] + '\n' + lines)
        try:
            m4 = APP.share_apply('x', 1, '9dc7a0b3', '0x12345678 and 0x23456789')
        except APP.Fail as e:
            m4 = str(e.code)
        check(len(want) > 1 and all(m.get('kind') == 'outfit' and {k[0] for k in m['target']['kits']} == want for m in (m1, m2, m3)) and m3.get('xoMore') and not m1.get('xoMore') and m4 == 'share_not_code',
              'F the code box: "Copy all" (one code a line) and a list of item IDs go in as one outfit, with a hair code the rest is named; IDs nobody knows are refused as before', (len(want), m1.get('left'), m2.get('left'), m4))
    finally:
        APP._find_slot, APP._slot_bytes = old
    # 2026-12-23 CODES-6: "Paste a code" (share_route) says the players' words of the same one list as the paste box
    import share_route as SR
    import test_all_at_once as TA
    b0, miss, on = TA.save_of('learn', 1), [], 0
    for kit, (said, why, like) in AP.PLAYERS_SAID.items():
        it = SR.detect(b0, '0x' + kit.upper(), 0)['items'][0]
        box = AP.read('0x' + kit.upper())['items']
        if box:                                              # (2026-12-26: two of them, hairs, have the game's record by now: the paste box puts them on, and so does the window)
            on += 1
            if it['kind'] != 'piece' or it['also'] != 'wear' or it['name'] != box[0]['name']:
                miss.append((kit, it['kind'], it['name']))
            continue
        if it['kind'] != 'unknown' or (it['read'] or {}).get('heard') != {'said': said, 'why': why, 'like': '0x' + like.upper() if like else ''}:
            miss.append((kit, it['kind'], (it['read'] or {}).get('heard')))
    plain = SR.detect(b0, '0x12345678', 0)['items'][0]
    check(not miss and on == 2 and 'heard' not in (plain['read'] or {}), 'F Paste a code names every code players named (%d) as the paste box does, and puts on what it puts on; a code nobody named stays as before' % len(AP.PLAYERS_SAID), (on, miss[:3]))
    node = shutil.which('node')
    if node:
        js = "global.window={};require(%s);let s='';process.stdin.on('data',d=>s+=d).on('end',()=>{const X=window.XOCodes;process.stdout.write(JSON.stringify(JSON.parse(s).map(r=>X.make(r[0],r[1],{name:r[2],look:r[3]||'',parts:r[4],npc:r[5]}))));})"
        out = subprocess.run([node, '-e', js % json.dumps(str(HERE.parent / 'ui' / 'xo-codes.js'))], input=json.dumps(rows), capture_output=True, text=True, encoding='utf-8', timeout=100)
        if check(out.returncode == 0, 'F the page\'s maker runs', out.stderr[-300:]):
            got = json.loads(out.stdout)
            diff = [(x[6], y) for x, y in zip(rows, got) if x[6] != y]
            check(not diff and len(got) == len(rows), 'F the page makes the very same %d whole-look codes (%d not)' % (len(rows), len(diff)), diff[:2])


def f_job(job):
    """A whole look made in save A (its own Prepare), as one code, put on save B as the Studio sends it."""
    ka, ia, kb, ib, nth, seed = job
    import anypiece as AP
    import characters as C
    import look_parts as LP
    import test_all_at_once as TA
    import test_stay_on as TS
    import test_wear_now as TW
    import wear_now as W
    from sgx import tattoos as TT
    who, rnd, out = X.WHO[nth], random.Random(seed), []
    tag = 'F %s%02d %s -> %s%02d (%d)' % (ka[0], ia, who, kb[0], ib, seed)
    tell = lambda c, w, x='': out.append((bool(c), tag + ': ' + w, str(x)[:400])) or bool(c)      # noqa: E731
    A = TA.App()
    a0, b0 = TA.save_of(ka, ia), TA.save_of(kb, ib)
    o = TA.Offers(A, a0, TA.Read(A, a0))
    if o.barber['characters'] and next((c for c in o.barber['characters'] if c['key'] == who), {}).get('problem'):
        return out, 'no hair editor in save A'
    # 1. the look in save A
    body, with_look = {'changes': []}, seed % 3 == 0
    row = o.looks_row[nth]
    ch = {'src': 'characters', 'inv': nth, 'idx': 0, 'value': 0, 'newValue': 1, 'now': row['now'], 'look': None, 'clothes': row.get('clothes') is True}
    if with_look:
        ch['look'] = rnd.choice([x['id'] for x in C.looks() if x['inv'] == nth and not x.get('whole') and not x.get('crowd') and x.get('body', True) is not False])
        ch['clothes'] = False
    sl = rnd.sample(C.sliders(), 3)
    ch.update(shape={s['id']: rnd.choice(s['opts'])[1] for s in sl}, shapeNow={})
    body['changes'].append(ch)
    lp_hair = not with_look and seed % 2 == 1
    if not with_look:
        bo, pick = o.barber['offer'][who], {}
        if not lp_hair:
            pick['style'] = rnd.choice(bo['style'])['id']
            pick['colour'] = rnd.choice(bo['colour'])['id']
        if nth == 1 and bo.get('beard'):
            pick['beard'] = rnd.choice(bo['beard'])['id']
        if pick:
            body['barber'] = {who: pick}
    on = []
    eyes = [e for e in o.parts['offer'][who] if e['kind'] == 'eyes']
    if eyes:
        on.append({'id': rnd.choice(eyes)['id']})
    if lp_hair:
        on.append({'id': rnd.choice([e for e in o.parts['offer'][who] if e['kind'] == 'hair'])['id'], 'colour': 'its'})
    if on:
        body['parts'] = {who: {'on': on}}
    have = o.tattoos['characters'][who].get('have') or {}
    sold = [e['id'] for e in o.tattoos['offer'] if e['who'] == who and not e['retired'] and not (have.get(e['id']) or {}).get('worn')]
    body['tattoos'] = {'add': [{'owner': who, 'item': i} for i in rnd.sample(sold, 2)]}
    hv = o.cosmetics['characters'][who].get('have') or {}
    crows = [r for r in o.cosmetics['offer'][who] if r['ok'] and r['kind'] != 'piercings' and not (hv.get(r['id']) or {}).get('worn')]
    kinds = sorted({r['kind'] for r in crows})
    if kinds and not o.cosmetics['characters'][who].get('problem'):
        body['cosmetics'] = {who: {'on': [rnd.choice([r for r in crows if r['kind'] == k])['id'] for k in rnd.sample(kinds, min(2, len(kinds)))], 'off': []}}
    want, place = next(TW.drafts(a0, nth, rnd, 1))
    want['only'] = False
    if want['on']:
        body['wearNow'] = [dict({'inv': nth}, **want)]
    a1, _ = A.prepare(a0, body)
    if not isinstance(a1, bytes):
        return out, 'save A refused the look: %s %s' % (getattr(a1, 'code', ''), str(getattr(a1, 'detail', ''))[:120])
    ra = TA.Read(A, a1)
    # 2. what the Studio shares of it (look-builder.js shareSpec / shareParts): what save A' really wears
    kits = [[k, s] for x in W.read(a1) if x['inv'] == nth for k, s, place in x['on'] if place][:24]
    lpo = {e['id']: e for e in LP.offer()[who]}
    lp_on = [x['id'] for x in ra.parts[nth]['on'] if x['id'] in lpo]
    in_sets = {k for i in lp_on if len(lpo[i]['kits']) > 1 for k in lpo[i]['kits']}            # (as shareParts: a set holds its own pieces)
    lp_on = [i for i in lp_on if not (len(lpo[i]['kits']) == 1 and lpo[i]['kits'][0] in in_sets)]
    parts, lp_kinds = [{'how': 'lp', 'id': i} for i in lp_on], {lpo[i]['kind'] for i in lp_on}
    if not with_look:
        cur = ra.barber[who]['current']
        for k in X.BB_KINDS:
            slot = {'style': 'hair', 'colour': 'hair', 'beardColour': 'beard'}.get(k, k)
            x = cur.get(k) or {}
            if x.get('id') and slot not in lp_kinds and any(r['id'] == x['id'] for r in o.barber['offer'][who].get(k) or ()):
                parts.append({'how': 'bb', 'kind': k, 'id': x['id']})
    sold_all = {e['id'] for e in TT.offer() if e['who'] == who}
    parts += [{'how': 'ink', 'id': i} for i in sorted(ra.worn_tattoos(who)) if i in sold_all]
    parts += [{'how': 'cos', 'id': i} for i in sorted(ra.worn_cosm(who))]
    shape = {k: v for k, v in ra.ch[nth]['shape'].items() if v}
    if shape:
        parts.append({'how': 'body', 'kits': sorted(shape.values()), 'whole': True})
    look = ra.ch[nth]['now'] if with_look else None
    if with_look and not tell(look == ch['look'], 'save A has the character on', (look, ch['look'])):
        return out, 'no look in A'
    code = X.make(nth, kits, 'whole look', look, parts)
    tell(len(code) <= 2000, 'the code fits in one Discord message', len(code))
    # 3. pasted while the other character is open
    r = AP.read('my look: %s have fun' % code, 1 - nth)
    sets = r['outfits']
    if not tell(len(sets) == 1 and not sets[0]['problem'] and sets[0]['who'] == nth, 'Paste anything reads it as one look for the right character', sets):
        return out, 'read'
    S = sets[0]
    got_parts = [p['rows'][0] for p in S['parts']]
    named = [x['id'] for x in S['leftNames']]
    tell(len(got_parts) + len(named) == len(parts), 'every part of it is read or named (none dropped)', (len(got_parts), named, len(parts)))
    tell(not S['left'] and len(S['items']) == len(kits), 'every piece of clothing is read', (S['left'], len(S['items']), len(kits)))
    # 4. into save B as the Studio sends it (takeSet -> the draft -> Prepare's fields)
    B = TA.App()
    ob = TA.Offers(B, b0, TA.Read(B, b0))
    bb = {'changes': []}
    rowb = ob.looks_row[nth]
    chb = {'src': 'characters', 'inv': nth, 'idx': 0, 'value': 0, 'newValue': 1, 'now': rowb['now'], 'look': S['look']['id'] if S['look'] else None, 'clothes': False}
    asks = [('look', nth, S['look']['id'], None)] if S['look'] else []
    bars = [x for x in got_parts if x['how'] == 'body']
    if bars:
        chb.update(shape=dict(bars[0]['shape']), shapeNow={})
        asks.append(('shape', nth, dict(bars[0]['shape']), None))
    if chb['look'] or bars:
        bb['changes'].append(chb)
    pick = {x['id'] and k: x['id'] for x in got_parts if x['how'] == 'bb' for k in [next(k for k, v in __import__('part_code').BB_KIND.items() if v == x['kind'])]}
    if pick:
        bb['barber'] = {who: pick}
        asks += [('barber', nth, k, v) for k, v in pick.items()]
    lps = [x for x in got_parts if x['how'] == 'lp']
    if lps:
        bb['parts'] = {who: {'on': [dict({'id': x['id']}, **({'colour': 'its'} if x['kind'] == 'hair' else {})) for x in lps]}}
        asks += [('parts', nth, x['id'], None) for x in lps]
    hb = ob.tattoos['characters'][who].get('have') or {}
    ink = [x['id'] for x in got_parts if x['how'] == 'ink']
    if ink:
        add = [i for i in ink if not (hb.get(i) or {}).get('worn')]
        if add:
            bb['tattoos'] = {'add': [{'owner': who, 'item': i} for i in add]}
        asks += [('tattoo', nth, i, 'on') for i in ink]
    hc = ob.cosmetics['characters'][who].get('have') or {}
    cos = [x['id'] for x in got_parts if x['how'] == 'cos']
    if cos:
        put = [i for i in cos if not (hc.get(i) or {}).get('worn')]
        if put:
            bb['cosmetics'] = {who: {'on': put, 'off': []}}
        asks += [('cosmetic', nth, i, 'on') for i in cos]
    rb = AP.here(r, lambda n, k: W.ask(b0, n, k))
    on, slots = [], set()
    for x in rb['outfits'][0]['items']:
        if x['way'] in ('shop', 'npc') and x['use'] and [x['use']['id'], x['use']['state']] not in on:
            on.append([x['use']['id'], x['use']['state']])
            slots.add((x.get('place') or {}).get('slot'))
    if on:                                       # (the Studio: only these when they cover the character, look-builder.js covers(), else over what is worn)
        cover = bool(slots & set(W.LEGS)) and (nth == 1 or bool(slots & set(W.CHEST)))
        bb['wearNow'] = [{'inv': nth, 'on': on, 'off': [], 'only': cover}]
        asks += [('wear', nth, k, 'on') for k, _ in on]
    b1, _ = B.prepare(b0, bb)
    note = ''
    if not isinstance(b1, bytes) and getattr(b1, 'code', '') == 'cosmetics_worn_unknown' and bb.get('cosmetics'):
        # (FINDING for cosmetics.py: save B wears a make-up no list knows; cosmetics.read does not say so, Prepare names it and refuses any
        # make-up there. The page shows that refusal by name; the rest of the look must still go on without it)
        kind, piece = getattr(b1, 'kind', ''), getattr(b1, 'piece', '')
        import cosmetics as CO
        drop = {i for i in bb['cosmetics'][who]['on'] if (CO._by()[who].get(i) or {}).get('kind') == (kind or 'makeup')}
        bb['cosmetics'][who]['on'] = [i for i in bb['cosmetics'][who]['on'] if i not in drop]
        if not bb['cosmetics'][who]['on']:
            del bb['cosmetics']
        asks = [a for a in asks if not (a[0] == 'cosmetic' and a[2] in drop)]
        cos = [i for i in cos if i not in drop]
        note = '; named by Prepare: %s %s (cosmetics_worn_unknown), the rest without it' % (kind, piece)
        b1, _ = B.prepare(b0, bb)
    if not tell(isinstance(b1, bytes), 'save B takes the whole look in one Prepare', (getattr(b1, 'code', ''), getattr(b1, 'detail', ''), getattr(b1, 'piece', ''), sorted(bb))):
        return out, 'refused'
    rb1, said = TA.Read(B, b1), TA.named(B)
    lost = []
    for a in asks:
        v, what = TA.judge(a, None, rb1, said)
        if v == 'lost':
            lost.append((a, what))
    tell(not lost, 'every part is on in save B (%d asked)' % len(asks), lost[:3])
    # the same parts as in save A
    if not with_look:
        ca, cb = ra.barber[who]['current'], rb1.barber[who]['current']
        diff = [k for k in pick if (ca.get(k) or {}).get('id') != (cb.get(k) or {}).get('id')]
        tell(not diff, 'the hair reads the same as in save A', diff)
    tell(sorted(i for i in ra.worn_tattoos(who) if i in sold_all) == sorted(i for i in rb1.worn_tattoos(who) if i in set(ink)), 'the tattoos of save A are on in save B')
    tell(set(ra.worn_cosm(who)) & set(cos) <= set(rb1.worn_cosm(who)) and (note or set(ra.worn_cosm(who)) <= set(cos)), 'the shop items of save A are on in save B', (sorted(ra.worn_cosm(who)), sorted(rb1.worn_cosm(who))))
    tell(set(lp_on) <= {x['id'] for x in rb1.parts[nth]['on']}, 'the parts of others of save A are on in save B', (lp_on, [x['id'] for x in rb1.parts[nth]['on']]))
    if bars:
        tell(all(rb1.ch[nth]['shape'].get(k) == v for k, v in shape.items()), 'the body is the body of save A', (shape, rb1.ch[nth]['shape']))
    other = TA.Read(B, b0)
    tell(json.loads(other.summary())['ink'][X.WHO[1 - nth]] == json.loads(rb1.summary())['ink'][X.WHO[1 - nth]] and
         json.loads(other.summary())['wear'][str(1 - nth)] == json.loads(rb1.summary())['wear'][str(1 - nth)], 'the other character did not change')
    # 5. after a save in the game
    played = TS.game_saves(b1, nth)
    rp = TA.Read(B, played)
    gone = [a for a in asks if a[0] in ('wear', 'tattoo', 'cosmetic', 'parts') and TA.judge(a, None, rp, said)[0] == 'lost']
    tell(not gone, 'and still on after a save in the game', gone[:3])
    kinds = sorted({x['how'] for x in got_parts})
    return out, '%d letters; %d clothes, %s%s%s' % (len(code), len(kits), ', '.join('%s %d' % (k, sum(x['how'] == k for x in got_parts)) for k in kinds), ', with a character' if S['look'] else '', note)


def g():
    """2026-12-23 Take from this NPC in a code, into a real save: a look without its body (or hair) and with Match body to face, as Paste anything hands
    it over, made by the app's own Prepare on one test save for each character and read back (characters.read: took, skin), also after a save in the game."""
    import anypiece as AP
    import characters as C
    import test_stay_on as TS
    for nth, sv in ((0, 5), (1, 6)):
        b0 = TS.save(sv)
        look = next((x['id'] for x in C.looks() if x['inv'] == nth and not x.get('whole') and not x.get('crowd') and x.get('kind') != 'monster'
                     and {'hair', 'body'} <= set(C.take_parts(nth, x['id'])['has']) and C.take_parts(nth, x['id']).get('split') is not False and C.take_parts(nth, x['id']).get('skin')), None)
        if not check(look, 'G a look with face, hair and body that can come in parts, with its skin (%s)' % X.WHO[nth]):
            continue
        code = X.make(nth, [], '', look, [{'how': 'without', 'id': 'body'}, {'how': 'skin'}])
        got = AP.read('look: ' + code, nth)['outfits'][0]
        keep = [p for p in C.take_parts(nth, look)['has'] if p not in got['without']]
        A = TS.App()
        ch = dict(A.look(b0, nth, look), take=keep, skinMatch=bool(got['skin']))
        b1, _ = A.prepare(b0, {'changes': [ch]})
        if not check(isinstance(b1, bytes), 'G %s: the save takes it' % X.WHO[nth], (getattr(b1, 'code', ''), getattr(b1, 'detail', ''))):
            continue
        for tag, b in (('', b1), (' after a save in the game', TS.game_saves(b1, nth))):
            r = {x['inv']: x for x in C.read(b)}[nth]
            t, sk = r.get('took') or {}, r.get('skin') or {}
            check(t.get('look') == look and sorted(t.get('parts') or []) == sorted(keep) and sk.get('on') is True,
                  'G %s: %s without its body and with Match body to face is read back exactly%s' % (X.WHO[nth], look, tag), (t, sk, keep))


def f_jobs():
    saves = [('learn', n) for n in range(1, 9)] + [('vehicles', n) for n in range(1, 4)]
    jobs, k = [], 0
    for i, (ka, ia) in enumerate(saves):
        kb, ib = saves[(i + 3) % len(saves)]
        for nth in (0, 1):
            k += 1
            jobs.append((ka, ia, kb, ib, nth, 1000 + k))
    return jobs


def f(part=''):
    f_format()
    jobs = f_jobs()
    if part:
        a, b = map(int, part.split('/'))
        jobs = jobs[a::b]
    done = 0
    with ProcessPoolExecutor(int(os.environ.get('PROCS', 4))) as ex:
        for job, (rows, note) in zip(jobs, ex.map(f_job, jobs)):
            for good, what, more in rows:
                check(good, what, more)
            done += bool(rows)
            print('  F', job, note)
    check(done >= 20 or part, 'F at least 20 whole looks went from one save into another (%d)' % done)


if __name__ == '__main__':
    want = ''.join(x for x in sys.argv[1:] if '/' not in x).lower() or 'abcdefg'
    part = next((x for x in sys.argv[1:] if '/' in x), '')
    for k, fn in (('a', a), ('b', b), ('c', c), ('d', d), ('e', e), ('f', f), ('g', g)):
        if k in want:
            t = time.time()
            fn(part) if k == 'f' else fn()
            print(' ', k.upper(), '%.0f s' % (time.time() - t))
    print('test_xo_codes: %d passed, %d failed   (%.0f s)' % (ok, len(bad), time.time() - T0))
    sys.exit(1 if bad else 0)
