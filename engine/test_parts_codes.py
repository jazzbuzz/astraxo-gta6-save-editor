# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these lines and every other credit in this file.
"""2026-12-11 Trial: car parts codes (engine/partscode.py: Save Garage's SGP1, SGP2 and SGP3 Studio presets; the format and the
idea are Save Garage's, NotHGM, GPL-3.0). A plain script: PASS/FAIL counts, exit 0 only when every check passes. No network, no PS5:
the real saves on this PC are read into memory only.

  A real codes   six codes Save Garage 1.57.0's own page made (its public demo, 2026-12-11): name, car and parts as its own reader
                 gives them (crc), and the same text when written again here
  B tables       the code tables are the published set 1 (their checksums; a changed or moved entry would misread old codes)
  C two readers  a second reader and writer of the three versions, written here from the format's description and sharing no code
                 with partscode.py: 300 made-up presets in each version, both ways
  D refusals     damaged, cut, long, mixed and forged codes, other versions, random changes (fixed seed): only the known short
                 codes, fast, never anything else; a code in chat text, over lines, in markdown, typed by hand: read
  E fitting      every model of the phone list: one other part in every slot goes on its plain car, through the Car Studio's own
                 writer; "no part in this list" never puts a part on, in any list of any model; the why of everything left out;
                 a slot our lists get later is used by itself
  F saves        the 8 real saves: the code of every owned car tells every list that differs from its plain build, the empty ones
                 too; it changes nothing on its own car, gives the plain car those parts, goes on other owned cars through the real
                 writer (tune_cars, in memory) and reads back, rows included
  I the build    a car as it stands in the Car Studio: one other part in every place of every real car goes through the real writer
                 (in memory) and reads back, and /api/share_build_code of the unsaved build is the code of the saved car
  G routes       sharecodes.read takes a parts code and leaves every other text as it was; /api/share_parts_fit and
                 /api/share_parts_code on one OS-chosen 127.0.0.1 port, nothing written
  H the demo     the demo page's answers (ui/mock.js) have the fields of the engine's, and its codes read as they say

python -B engine/test_parts_codes.py
SAVES_DIR=<folder with save01.dat ... save08.dat>  when engine/testdata/learn is not there (a git worktree)"""
import base64, collections, json, os, random, re, shutil, struct, sys, tempfile, threading, time, zlib
import urllib.error, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.stdout.reconfigure(errors='replace')
import car_parts  # noqa: E402
import money  # noqa: E402
import neon_vehicles as nv  # noqa: E402
import partscode as P  # noqa: E402
from sgx import featurelib as fl  # noqa: E402
from sgx import garagemods as gm  # noqa: E402
from sgx import sharecode2_data as D  # noqa: E402

passed = failed = 0
T0 = time.time()
SAVES = os.environ.get('SAVES_DIR') or os.path.join(HERE, 'testdata', 'learn')
J = lambda s: money.joaat(s) & 0xffffffff
H = lambda v: '%08x' % v


def check(ok, name, info=''):
    global passed, failed
    passed, failed = passed + bool(ok), failed + (not ok)
    print('PASS' if ok else 'FAIL', name, '' if ok else str(info)[:400], flush=True)
    return ok


def code_of(fn, *a):
    """The FeatureError code fn raises, 'ok' when it returns, or 'EXC <type>' for any other exception."""
    try:
        fn(*a)
        return 'ok'
    except fl.FeatureError as e:
        return str(e)
    except Exception as e:  # noqa: BLE001 - that is what is tested
        return 'EXC %s' % type(e).__name__


# made by Save Garage 1.57.0's public demo page (Car Editor Studio > Presets > Code), 2026-12-11; crc: CRC-32 of the items its
# own reader gets, as JSON without spaces
REAL = [('SGP3-X4BR9-1R13A-0J9S8-00KGG-0Q418-MRK38-68G0Z-59R2W-W66G3-XG6N0-CE3A0-5Z8CT-GVW8C-4QE', 'Paint and wheels', '16186345', 13, 'ca077a0c'),
        ('SGP3-PAK8Q-8312H-P3QHS-20K3N-CF1TT-R90Y2-FSN5T-041G', 'Für Lucía \U0001f697', '56d42971', 1, 'dce980f7'),
        ('SGP3-XVH3V-M314M-3CC5T-6A81B-41JPW-SV9DS-JJ0E9-S64MA-0DR5Z-G0R1T-BR', 'Plate + engine 99', 'f55d2f7a', 5, '7eb0c8a8'),
        ('SGP3-GE8HH-3Y2DR-AKA01-WW5RP-710R4-M944G-S8', 'Test one', '2bd3b846', 10, '90b8e7c0'),
        ('SGP3-4Y9PD-MP0KQ-TRAJC-N10JE-3G1WW-0A215-601GA-80M40-AG080-MR020-62AD9-Q33G', 'Everything on this car that has a list', 'fe6d9e0b', 2, '1f2b0107'),
        ('SGP3-ENNVX-142J8-JD9G1-WWCCW-83GR4-J891G', 'rims only', '0bba2261', 7, '1fff20d4')]
VEHICLE = next(x['code'] for x in json.load(open(os.path.join(HERE, 'rims', 'shared_builds.json'), encoding='utf-8'))['builds']
               if x['id'] == 'noose_comet')
print('-- A real codes', flush=True)
for code, name, model, n, crc in REAL:
    p = P.decode(code)
    got = H(zlib.crc32(json.dumps(p['items'], separators=(',', ':')).encode()) & 0xffffffff)
    check((p['name'], p['model'], len(p['items']), got, p['version']) == (name, model, n, crc, 3), 'A ' + ascii(name) + ': read as Save Garage reads it',
          (p, got))
    check(P.encode(p['name'], p['model'], p['items']) == code, 'A ' + ascii(name) + ': written again, the same text')
x = P.read(REAL[0][0])
check((x['kind'], x['trial'], x['id'], x['car'], x['n'], x['code']) == ('parts', True, 'chavosxs', 'Chavos XS', 13, REAL[0][0]), 'A the answer for the page', x)
got = [(i['label'], i['name']) for i in x['items'][:3]]           # the rim: our name, behind the game's own once the rims data has it
check(got[0] in (('Rims', 'Muscle 003'), ('Rims', 'Domed Muscle Rims (Muscle 003)')) and got[1:] == [('Wheel size', 'Sizing: 9'), ('Paint job', 'Mystery Paint Job')],
      'A its parts by name', x['items'][:3])
check(P.read(REAL[3][0])['items'][0] == {'slot': 'rims', 'label': 'Rims', 'name': None, 'hex': '', 'known': True}, 'A "no part in this list"')

print('-- B tables', flush=True)
TAB = {t: list(D.TABLES[t]) for t in ('models', 'pslots', 'parts')}
check([len(TAB[t]) for t in ('models', 'pslots', 'parts')] == [334, 58, 9931] and len(D.VERSIONS) == 1, 'B 334 models, 58 lists, 9,931 parts, one set')
check(all(zlib.crc32(b''.join(struct.pack('<I', v) for v in TAB[t][:D.VERSIONS[0][t]])) == D.SET1_CRC[t] for t in TAB), 'B the published set 1 (checksums)')
SUFFIXES = {x['suffix'] for x in P._cp()['slots'].values() if x['suffix']} | {'rims', 'livery'} | set(P.MORE_LISTS)
check(all(any(J(s) == v for s in SUFFIXES) for v in TAB['pslots']), 'B every list of the table has a name here',
      [H(v) for v in TAB['pslots'] if not any(J(s) == v for s in SUFFIXES)])

# ---------------------------------------------------------------- C the format once more
# Written from the description only (partscode.py's docstring): strings of '0' and '1', no function of partscode or sharecode2
A32 = '0123456789ABCDEFGHJKMNPQRSTVWXYZ'
LETTERS = ' abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-'
AT = {t: {v: i for i, v in enumerate(x)} for t, x in TAB.items()}


def b_num(v, n):
    return format(v, '0%db' % n)


def b_count(n):
    s = format(n + 1, 'b')
    return '0' * (len(s) - 1) + s


def b_entry(t, v):
    n = len(format(len(TAB[t]), 'b'))
    return b_num(AT[t][v], n) if v in AT[t] else b_num(len(TAB[t]), n) + b_num(v, 32)


def b_name(name):
    if set(name) <= set(LETTERS):
        return '0' + b_count(len(name)) + ''.join(b_num(LETTERS.index(c), 6) for c in name)
    raw = name.encode('utf-8')
    return '1' + b_count(len(raw)) + ''.join(b_num(c, 8) for c in raw)


def sum3(bits):
    raw = bytes(int(bits[k:k + 8].ljust(8, '0'), 2) for k in range(0, len(bits), 8))
    return b_num(zlib.crc32(b'SGP3' + raw + struct.pack('>H', len(bits))) & 0xffffff, 24)


def seal3(bits):
    """Any bits as an SGP3 text with the right checksum (forged codes are made with it too)."""
    bits += '0' * (-(24 + len(bits)) % 5)
    bits = sum3(bits) + bits
    s = ''.join(A32[int(bits[k:k + 5], 2)] for k in range(0, len(bits), 5))
    return 'SGP3-' + '-'.join(s[k:k + 5] for k in range(0, len(s), 5))


def write3(name, model, alone, pairs, stock):
    return seal3(b_count(0) + b_entry('models', model) + b_name(name) + b_count(len(alone)) + ''.join(b_entry('parts', w) for w in alone)
                 + b_count(len(pairs)) + ''.join(b_entry('pslots', h) + b_entry('parts', w) for h, w in pairs)
                 + b_count(len(stock)) + ''.join(b_entry('pslots', h) for h in stock))


def read3(code):
    """(name, model, items) or None."""
    b = ''.join(b_num(A32.index(c), 5) for c in code[5:].replace('-', ''))
    if sum3(b[24:]) != b[:24]:
        return None
    b = b[24:]
    at = 0

    def num(n):
        nonlocal at
        at += n
        return int(b[at - n:at], 2)

    def count():
        z = 0
        while num(1) == 0:
            z += 1
        return (1 << z | (num(z) if z else 0)) - 1

    def entry(t):
        i = num(len(format(len(TAB[t]), 'b')))
        return num(32) if i == len(TAB[t]) else TAB[t][i]
    if count() != 0:
        return None
    model = entry('models')
    name = ''.join(LETTERS[num(6)] for _ in range(count())) if num(1) == 0 else bytes(num(8) for _ in range(count())).decode('utf-8')
    items = [['', H(entry('parts'))] for _ in range(count())]
    items += [[H(entry('pslots')), H(entry('parts'))] for _ in range(count())]
    items += [[H(entry('pslots')), ''] for _ in range(count())]
    return (name, H(model), items) if len(b) - at < 5 and '1' not in b[at:] else None


def seal12(ver, body):
    return 'SGP%d-' % ver + base64.urlsafe_b64encode(body + struct.pack('>I', zlib.crc32(b'SGP%d' % ver + body))).decode().rstrip('=')


def write12(ver, name, model, alone, pairs, stock, items):
    raw, u = name.encode('utf-8'), lambda v: struct.pack('>I', v)
    body = bytes([ver, len(raw)]) + raw + u(model)
    if ver == 1:
        body += bytes([len(items)]) + b''.join(u(h) + u(w) for h, w in items)
    else:
        body += bytes([len(alone)]) + b''.join(u(w) for w in alone) + bytes([len(pairs)]) + b''.join(u(h) + u(w) for h, w in pairs) \
            + bytes([len(stock)]) + b''.join(u(h) for h in stock)
    return seal12(ver, body)


def read12(code):
    ver, raw = int(code[3]), base64.urlsafe_b64decode(code[5:] + '=' * (-len(code[5:]) % 4))
    body = raw[:-4]
    if struct.unpack('>I', raw[-4:])[0] != zlib.crc32(b'SGP%d' % ver + body) or body[0] != ver:
        return None
    n = 2 + body[1]
    name, rest = body[2:n].decode('utf-8'), body[n + 4:]
    words = [rest[k:k + 4].hex() for k in range(1, len(rest) - 3, 4)] if ver == 1 else None
    if ver == 1:
        items = [[words[k], '' if words[k + 1] == '00000000' else words[k + 1]] for k in range(0, 2 * rest[0], 2)]
    else:
        items, at = [], 0
        for kind in range(3):
            m, at = rest[at], at + 1
            for _ in range(m):
                a = rest[at:at + 4].hex()
                at += 4
                if kind == 1:
                    items.append([a, rest[at:at + 4].hex()])
                    at += 4
                else:
                    items.append(['', a] if kind == 0 else [a, ''])
    return name, body[n:n + 4].hex(), items


print('-- C two readers', flush=True)
R = random.Random(20261211)
NAMES = ['', 'My preset', '  two  spaces ', 'x' * 40, 'Für Lucía \U0001f697', '車の部品 1', "don't_stop*now*", 'é' * 40, '\U0001f697' * 30, '-']
good = collections.Counter()
KEEP = []
for n in range(300):
    name = R.choice(NAMES) if n % 2 else ''.join(R.choice(LETTERS) for _ in range(R.randint(0, 40)))
    while len(name.encode('utf-8')) > 120:
        name = name[:-1]
    model = R.choice(TAB['models']) if R.random() < .85 else R.randrange(1, 1 << 32)
    count = R.choice([1, 1, 2, 5, 14, 24, 60, 255]) if n % 5 == 0 else R.randint(1, 24)
    words = R.sample(TAB['parts'], count)
    for k in range(count):
        if R.random() < .1:
            words[k] = R.randrange(1, 1 << 32)
    words = list(dict.fromkeys(words))
    heads = R.sample(TAB['pslots'], min(58, len(words))) + [R.randrange(1, 1 << 32) for _ in range(len(words) - 58)]
    alone, pairs, stock, items1 = [], [], [], []
    lists = []                                               # what the writer is told of the car's lists: a word in one of them only goes alone
    for h, w in zip(heads, words):
        kind = R.choice('aaapps')
        if kind == 's':
            stock.append(h)
        elif kind == 'a':
            alone.append(w)
            lists.append([H(w)])
        else:
            pairs.append((h, w))
            if R.random() < .3:
                lists += [[H(w)], [H(w)]]                    # in two lists: never alone
        items1.append((h, 0 if kind == 's' else w))
    of = {w: h for h, w in zip(heads, words)}
    want = [['', H(w)] for w in alone] + [[H(h), H(w)] for h, w in pairs] + [[H(h), ''] for h in stock]
    text = write3(name, model, alone, pairs, stock)
    full = [[H(of[int(w, 16)]) if not h else h, w] for h, w in want]      # with every list told, as a car's own parts are
    d = P.decode(text)
    good['SGP3 ours'] += (d['name'], d['model'], d['items'], d['version']) == (name, H(model), want, 3)
    good['SGP3 theirs'] += read3(P.encode(name, H(model), full, lists)) == (name, H(model), want)
    good['SGP3 same text'] += P.encode(name, H(model), full, lists) == text == P.encode(name, H(model), want)
    t2, t1 = write12(2, name, model, alone, pairs, stock, None), write12(1, name, model, None, None, None, items1)
    d2, d1 = P.decode(t2), P.decode(t1)
    good['SGP2'] += (d2['name'], d2['model'], d2['items'], d2['version']) == (name, H(model), want, 2) == read12(t2) + (2,)
    good['SGP1'] += (d1['name'], d1['model'], d1['items'], d1['version']) == (name, H(model), [[H(h), H(w) if w else ''] for h, w in items1], 1) == read12(t1) + (1,)
    if len(KEEP) < 12 and 4 <= len(want) <= 20:
        KEEP += [text, t2, t1]
for k in ('SGP3 ours', 'SGP3 theirs', 'SGP3 same text', 'SGP2', 'SGP1'):
    check(good[k] == 300, 'C %s: 300 made-up presets agree' % k, good)
x = [len(write12(1, 'My parts', 1, None, None, None, [(k + 1, k + 9) for k in range(14)])), len(write12(2, 'My parts', 1, list(range(1, 15)), [], [], None)),
     len(write3('My parts', TAB['models'][0], TAB['parts'][:14], [], []))]
check(x == [180, 108, 75], 'C a code of 14 parts: 180, 108 and 75 characters', x)

# ---------------------------------------------------------------- D refusals and forms
print('-- D refusals and chat forms', flush=True)
OK = {'share_empty', 'share_too_long', 'share_not_code', 'share_version', 'share_checksum', 'share_bad_code'}
C3 = REAL[0][0]
for what, text, want in (('empty', '  \n', 'share_empty'), ('no text', None, 'share_empty'), ('plain words', 'hello car', 'share_not_code'),
                         ('a car code', VEHICLE, 'share_not_code'), ('a link', 'https://x.test/SGP3-ABCDE', 'share_not_code'),
                         ('a newer version', 'SGP4-ABCDE-ABCDE', 'share_version'), ('version 0', 'SGP0-ABCDE', 'share_version'),
                         ('the head alone', 'SGP3-', 'share_checksum'), ('a text over the cap', C3 + ' ' * 40000, 'share_too_long'),
                         ('one over-long run', 'SGP3-' + 'A' * 7000, 'share_too_long'), ('an over-long SGP2', 'SGP2-' + 'A' * 5000, 'share_too_long'),
                         ('a forbidden letter', C3.replace('X4BR9', 'X4UR9'), 'share_checksum'), ('SGP3 data after an SGP2 head', C3.replace('SGP3', 'SGP2'), 'share_checksum'),
                         ('SGP2 data after an SGP3 head', KEEP[1].replace('SGP2', 'SGP3'), 'share_checksum')):
    check(code_of(P.read, text) == want, 'D %s: %s' % (what, want), code_of(P.read, text))
# every character changed to another one; every shorter piece
bad = collections.Counter()
for text in [C3] + KEEP[:6]:
    body = text[5:]
    for k, c in enumerate(body):
        if c == '-' and text.startswith('SGP3'):
            continue
        o = A32[(A32.index(c) + 1 + k % 30) % 32] if text.startswith('SGP3') else 'B' if c == 'A' else 'A'
        bad[code_of(P.decode, text[:5] + body[:k] + o + body[k + 1:])] += 1
check(set(bad) == {'share_checksum'} and sum(bad.values()) > 500, 'D every single wrong character is found (%d)' % sum(bad.values()), bad)
bad = collections.Counter(code_of(P.decode, text[:k]) for text in [C3] + KEEP[:6] for k in range(5, len(text)) if text[k - 1] != '-')
check(set(bad) <= {'share_checksum'}, 'D every cut-off code is refused (%d)' % sum(bad.values()), bad)
# forged: the checksum is right, the content is not
m0, w0, h0 = b_entry('models', TAB['models'][0]), b_entry('parts', TAB['parts'][0]), b_entry('pslots', TAB['pslots'][0])
name0, none = b_name('x'), b_count(0)
forged = {'no items': none + m0 + name0 + none * 3, 'the same part twice': none + m0 + name0 + b_count(2) + w0 * 2 + none * 2,
          'one list twice': none + m0 + name0 + none + b_count(1) + h0 + w0 + b_count(1) + h0, 'bits left over': none + m0 + name0 + b_count(1) + w0 + none * 2 + '0' * 9,
          'a one after the end': none + m0 + name0 + b_count(1) + w0 + none * 2 + '1', 'it ends too early': none + m0 + name0 + b_count(3) + w0,
          'a name over 40': none + m0 + '0' + b_count(41) + '000001' * 41 + b_count(1) + w0 + none * 2,
          'a name over 120 bytes': none + m0 + '1' + b_count(121) + '01000001' * 121 + b_count(1) + w0 + none * 2,
          'a plain name in bytes': none + m0 + '1' + b_count(1) + '01000001' + b_count(1) + w0 + none * 2,
          'a name that is no text': none + m0 + '1' + b_count(1) + '11111111' + b_count(1) + w0 + none * 2,
          'a place past the table': none + b_num(335, 9) + name0 + b_count(1) + w0 + none * 2, 'a count without end': none + m0 + name0 + '0' * 40,
          '256 items': none + m0 + name0 + b_count(256) + ''.join(b_entry('parts', w) for w in TAB['parts'][:256]) + none * 2,
          'nothing at all': none, 'a huge count': none + m0 + name0 + b_count(1 << 22) + w0}
got = {k: code_of(P.decode, seal3(v)) for k, v in forged.items()}
check(all(v == 'share_bad_code' for v in got.values()), 'D %d forged codes with a right checksum: share_bad_code' % len(forged), {k: v for k, v in got.items() if v != 'share_bad_code'})
check(code_of(P.decode, seal3(b_count(1) + m0 + name0 + b_count(1) + w0 + none * 2)) == 'share_version', 'D a newer state of the tables: share_version, never read wrongly')
u = lambda *v: b''.join(struct.pack('>I', x) for x in v)
forged = {'another version inside': (2, bytes([3, 1]) + b'x' + u(1) + b'\x01' + u(5) + b'\0\0'), 'bytes left over': (2, bytes([2, 1]) + b'x' + u(1) + b'\x01' + u(5) + b'\0\0\0'),
          'it ends too early': (2, bytes([2, 1]) + b'x' + u(1) + b'\x05' + u(5)), 'a name that is no text': (2, bytes([2, 1]) + b'\xff' + u(1) + b'\x01' + u(5) + b'\0\0'),
          'one list twice': (1, bytes([1, 1]) + b'x' + u(1) + b'\x02' + u(7, 8, 7, 9)), 'no items': (1, bytes([1, 1]) + b'x' + u(1) + b'\0'),
          '300 items': (2, bytes([2, 1]) + b'x' + u(1) + b'\xff' + u(*range(1, 256)) + b'\x01' + u(5, 6) + b'\0')}
got = {k: code_of(P.decode, seal12(*v)) for k, v in forged.items()}
check(got.pop('another version inside') == 'share_version' and all(v == 'share_bad_code' for v in got.values()), 'D %d forged SGP1 and SGP2 codes' % len(forged), got)
loose = KEEP[1][:-1] + A32[0]                                 # a last character with loose bits: not the one way it is written
check(code_of(P.decode, loose) in ('share_checksum', 'ok') and (code_of(P.decode, loose) != 'ok' or loose == KEEP[1]), 'D the last character of an SGP2 code has one form only')
# how people send them
want = P.decode(C3)
data = C3[5:]
for what, text in (('in a sentence', 'look: %s nice parts' % C3), ('small letters', C3.lower()), ('without dashes', 'SGP3-' + data.replace('-', '')), ('over lines', '%s\n   %s' % (C3[:30], C3[30:])),
                   ('a space in every group', C3.replace('-', ' - ')), ('phone dashes', C3.replace('-', '–')), ('bold', '**%s**' % C3), ('underlined', '__%s__' % C3),
                   ('slanted', '_%s_' % C3), ('in backticks', '`%s`' % C3), ('typed with O, I and L', C3.replace('0', 'O').replace('1', 'l')), ('no-width spaces', '\u200b'.join(C3)),
                   ('two codes: the first', C3 + '\n' + REAL[1][0]), ('a car code after it', C3 + ' ' + VEHICLE)):
    check(code_of(P.decode, text) == 'ok' and P.decode(text) == want, 'D read: ' + what, code_of(P.decode, text))
check(all(P.find(t, (re.compile('SGV\\d'),)) is None for t in (VEHICLE + ' ' + C3, C3 + ' ' + VEHICLE, '_%s_ and %s' % (VEHICLE, C3)))
      and P.find(C3, (re.compile('SGV\\d'),)) is not None, 'D a text with a car code as well is not read as parts')
for t in KEEP[:6]:
    a, b = P.decode(t), P.decode(P.read(t)['code'])
    if (a['name'], a['model'], sorted(a['items'])) != (b['name'], b['model'], sorted(b['items'])) or b['version'] != 3:
        check(False, 'D the clean code of a read one holds the same', t)
check(P.read(write3('a\u202eb\u0007c', TAB['models'][0], TAB['parts'][:1], [], []))['name'] == 'abc', 'D control characters in a name are left out')
# random changes: only known codes, and fast
seen, worst, N = collections.Counter(), 0, 4000
POOL = A32 + 'abcxyzUIL_- \n–*`' + 'é\U0001f697'
for n in range(N):
    s = list(R.choice(KEEP + [x[0] for x in REAL]))
    for _ in range(R.randint(1, 6)):
        k = R.randrange(len(s) + 1)
        what = R.random()
        if what < .4 and k < len(s):
            s[k] = R.choice(POOL)
        elif what < .6:
            s.insert(k, R.choice(POOL))
        elif what < .8 and k < len(s):
            del s[k]
        else:
            s[k:k] = s[max(0, k - R.randint(1, 30)):k]
    t = time.perf_counter()
    c = code_of(P.read, ''.join(s))
    worst = max(worst, time.perf_counter() - t)
    seen[c] += 1
for n in range(600):                                          # bits by chance behind a right checksum
    bits = ''.join(R.choice('01') for _ in range(R.randint(1, 900)))
    seen[code_of(P.read, seal3(bits if n % 2 else none + m0 + name0 + bits))] += 1
    body = bytes([n % 2 + 1]) + R.randbytes(R.randint(0, 200))
    seen[code_of(P.read, seal12(n % 2 + 1, body))] += 1
check(set(seen) <= OK | {'ok'} and seen['share_checksum'] > 1000 and seen['share_bad_code'] > 500, 'D %d random changes: only known answers' % (N + 1200), seen)
t = time.perf_counter()
for s in ('SGP3-' + ('A' * 12 + '\n') * 460, 'SGP2-' + ('A' * 9 + ' ') * 400, 'SGP3-' * 6000, 'SGP3-' + '-' * 31000, '_' * 15000 + C3, 'SGP' + ' ' * 31000, 'SGP3-' + '0 ' * 15000):
    c = code_of(P.read, s)
    check(c in OK | {'ok'}, 'D a hostile text of %d characters: %s' % (len(s), c), c)
check(worst < .25 and time.perf_counter() - t < 3, 'D the slowest of them: %.3f s' % worst, (worst, time.perf_counter() - t))

# ---------------------------------------------------------------- E fitting
print('-- E fitting', flush=True)
rd, cp, cat = nv.rims_data(), P._cp(), nv.catalog_data()
stats, wrong = collections.Counter(), []
RIMLIST = [h for h, r in sorted(rd['rims'].items()) if not nv._is_cover(r)]
for mid, m in cat['offer'].items():
    car = P.new_car(mid)
    if car is None or m.get('base'):
        continue
    mine = rd['mods'].get(mid, {})
    items = []
    for s in nv._studio_slots(mid):
        opts = [w for w in mine[s] if w not in car['parts']]
        if opts:
            suffix = cp['slots'][s]['suffix']
            items.append([H(J(suffix)) if suffix else '', H(R.choice(opts))])
    paints = sorted(rd['liveries'].get(mid, set()) - set(car['parts']))
    if paints:
        items.append([H(J('livery')), H(R.choice(paints))])
    wheel = P._wheel_of(car['parts'])
    rims = [w for w in RIMLIST if wheel is not None and w != wheel and P._rim_fits(car['hash'], wheel, w)]
    if rims:
        items.append([H(J('rims')), H(R.choice(rims))])
    if not items:
        stats['nothing to choose'] += 1
        continue
    code = P.encode(m['name'] if 'name' in m else mid, H(car['hash']), items, [[H(w) for w in x['options']] for x in P._his_lists(car['hash']).values()])
    d = P.decode(code)
    f = P.fit(car, d['items'], int(d['model'], 16))
    e = nv.pick_entry(P.choice(mid, f['set']))
    want, got = {int(w, 16) for _, w in items}, [p & 0xffffffff for p in e['build']['parts']] if e else []
    places = [set(RIMLIST) if x['slot'] == 'rims' else rd['liveries'][mid] if x['slot'] == 'livery' else car_parts.members(cp, mine, x['slot'])
              for x in f['used']]
    # 1.2.0: a part no list of ours names in the very same place goes too (neon_vehicles._same_place): until then both stayed
    same = [{p & 0xffffffff for p in car['parts'] if nv.car_editor.place_of(p) and nv.car_editor.place_of(p) == nv.car_editor.place_of(int(x['hex'], 16))} for x in f['used']]
    stats['same place'] += sum(bool(x - set(ws)) for x, ws in zip(same, places))
    places = [set(ws) | x for x, ws in zip(same, places)]
    stats['models'] += 1
    stats['parts'] += len(items)
    if f['left'] or {int(x['hex'], 16) for x in f['used']} != want or e is None or e.get('refused') \
            or any([p for p in got if p in ws] != [int(x['hex'], 16)] for x, ws in zip(f['used'], places)) \
            or [p for p in got if not any(p in ws for ws in places)] != [p for p in car['parts'] if not any(p in ws for ws in places)]:
        wrong.append((mid, f['left'], want - set(got)))
check(stats['models'] > 150 and not wrong, 'E %d cars of the phone list take %d parts of their own lists, each in its place' % (stats['models'], stats['parts']), (stats, wrong[:3]))

elegy = P.new_car('elegy')
E = elegy['hash']
fit1 = lambda items, car=elegy, made=None: P.fit(car, items, made)
why = lambda f: [(x['why'], x['label']) for x in f['left']]
bump = next(h for h, slots in gm.MODS.items() if h != E and 'bumper_f' in slots)
bword = next(w for w in gm.slots(bump)['bumper_f']['options'] if w not in gm.slots(E).get('bumper_f', {'options': ()})['options'] and any(w in o.get('bumper_f', {}) for o in rd['mods'].values()))
f = fit1([['', H(bword)]])
check(why(f) == [('not_on_car', 'Front bumper')] and not f['set'] and f['left'][0]['name'], 'E another car\'s front bumper: left out, named', f)
cage = 0x0c0c0c0c                                             # a word no list has; the code says which list it is for
check(cage not in P._known() and cage not in TAB['parts'], 'E (the made-up roll cage is in no list)')
f = fit1([[H(J('interior_rollcage')), H(cage)], ['', '12345678'], ['11223344', '87654321']])
check([x[0] for x in why(f)] == ['no_list'] * 3 and why(f)[0][1] == 'Roll cage' and why(f)[1][1] is None, 'E a list and words our lists do not have yet', f)
mods = rd['mods']['elegy']
slot = next(s for s in mods if len(mods[s]) > 3 and cp['slots'][s]['suffix'])
a, b, c = [w for w in mods[slot] if w not in elegy['parts']][:3]
f = fit1([['', H(a)], ['', H(b)]])
check(f['set'] == {'m': {slot: H(b)}} and why(f) == [('same_slot', cp['slots'][slot]['label'])] and len(f['used']) == 1, 'E two parts for one place: the later one, the other is told', f)
now = next(p for p in elegy['parts'] if any(p in o for o in mods.values()))
f = fit1([['', H(now)]])
check(not f['set'] and [u['now'] for u in f['used']] == [True], 'E a part that is on already needs no choice', f)
bike = next(m for m in cat['offer'].values() if (m.get('build') or {}).get('parts') and P._wheel_of(m['build']['parts']) and P.WHEEL_KIND.get(rd['rims'][P._wheel_of(m['build']['parts'])].get('family')) == 'bike')
rim = next(w for w in RIMLIST if rd['rims'][w].get('family') not in P.WHEEL_KIND)
f = fit1([['', H(rim)]], P.new_car(bike['id']))
check(not f['set'] and why(f) == [('not_on_car', 'Rims')] and f['left'][0]['name'], 'E a car\'s rim does not go on a motorbike', f)
boat = next((m for m in cat['offer'].values() if (m.get('build') or {}).get('parts') and P._wheel_of(m['build']['parts']) is None), None)
check(boat is not None and why(fit1([['', H(rim)]], P.new_car(boat['id']))) == [('not_on_car', 'Rims')], 'E nor on one without wheels')
# "no part in this list" never puts a part on. Save Garage takes the car's part off there, or skips it where no build of the model
# is without one; our writer takes none off but a paint job. What is on a car is asked of the writer here (_slot_of)
LIST = dict({s: H(J(x['suffix'])) for s, x in cp['slots'].items() if x['suffix']}, rims=H(J('rims')), livery=H(J('livery')))


def on_car(mid, parts):
    """{slot: word} of what is on a car of model mid."""
    return {s: p for p in reversed(parts) for s in [nv._slot_of(mid, p)[0]] if s}


def lists_of(car):
    """The slots a car has: its mod slots, its paint jobs, its rims when there is a wheel on it or on its plain build."""
    return set(rd['mods'].get(car['id'], {})) | {s for s, x in (('livery', rd['liveries'].get(car['id'])), ('rims', P._wheel_of(car['parts'] + car['plain']))) if x}


def can_go(car):
    """True when Save Garage's data has a build of this model without a paint job."""
    return bool(gm.slots(car['hash']).get('livery', {}).get('nullable'))


def none_wrong(car):
    """A code with "no part" for every list there is, on this car: what is wrong with the answer, '' when nothing is."""
    f, now, mine_ = P.fit(car, [[h, ''] for h in LIST.values()]), on_car(car['id'], car['parts']), lists_of(car)
    off = 'livery' in now and can_go(car)
    want = {s: 'not_on_car' if s not in mine_ else 'so already' if s not in now else 'off' if s == 'livery' and off else 'stock_empty' for s in LIST}
    got = dict({x['slot']: x['why'] for x in f['left']}, **{x['slot']: 'so already' if x['now'] else 'off' for x in f['used']})
    stats.update('"no part": ' + v for v in want.values())
    if f['set'] != ({'l': '00000000'} if off else {}):
        return 'it changes %s' % f['set']
    if got != want or len(f['used']) + len(f['left']) != len(LIST):
        return 'it tells %s' % [(s, got.get(s), want[s]) for s in LIST if got.get(s) != want[s]][:4]
    return 'it names a part' if any(x['name'] or int(x['hex'] or '0', 16) for x in f['used'] + f['left']) else ''


stats, wrong = collections.Counter(), []
for mid in cat['offer']:
    car = P.new_car(mid)
    if car is not None:
        bare = dict(car, parts=[p for p in car['parts'] if nv._slot_of(car['id'], p)[0] is None])      # the same car with nothing in any list
        stats['cars'] += 2
        wrong += [(mid, w) for w in (none_wrong(car), none_wrong(bare)) if w]
check(stats['cars'] > 300 and stats['"no part": stock_empty'] > 2000 and stats['"no part": off'] > 100 and not wrong,
      'E "no part" for every list on %d cars as they come and bare: no part goes on, only a paint job comes off, every list is told' % stats['cars'], (stats, len(wrong), wrong[:3]))
sl = next(s for s in mods if s in LIST and any(p in mods[s] for p in elegy['plain']))
stock = next(p for p in elegy['plain'] if p in mods[sl])
other = next(w for w in mods[sl] if w != stock)
none, name1 = [[LIST[sl], '']], cp['slots'][sl]['label']
changed, gone = (dict(elegy, parts=[p for q in elegy['parts'] for p in (x if q == stock else [q])]) for x in ([other], []))
f = P.fit(changed, none)
check(not f['set'] and not f['used'] and f['left'] == [{'slot': sl, 'label': name1, 'name': None, 'hex': '', 'why': 'stock_empty'}],
      'E "no part" where the car has another part than its plain build: it stays, the plain build\'s does not go on', f)
f = P.fit(gone, none)
check(not f['set'] and not f['left'] and f['used'] == [{'slot': sl, 'label': name1, 'name': None, 'hex': '', 'now': True}], 'E "no part" where the car has none: so already', f)
f = P.fit(gone, [['', H(other)]] + none)
check(not f['set'] and why(f) == [('same_slot', name1)] and f['used'][0]['hex'] == '' and why(P.fit(changed, [['', H(stock)]] + none)) == [('same_slot', name1), ('stock_empty', name1)],
      'E a part and then "no part" for the same place: the later one counts, and both are told', f)
f = P.fit(changed, none + [['', H(stock)]])
check(f['set'] == {'m': {sl: H(stock)}} and why(f) == [('same_slot', name1)] and f['left'][0]['hex'] == '' and why(P.fit(changed, none + none)) == [('stock_empty', name1)],
      'E "no part" and then a part for the same place: the part goes on, and nothing says that the car keeps its own', f)
# a list the plain build has no part in, with one put on later: Save Garage's data names factory parts for it all the same
free = next((mid, s, w) for mid, m in cat['offer'].items() if not m.get('base') and P.new_car(mid) for s, o in rd['mods'].get(mid, {}).items() if s in LIST
            and s not in on_car(mid, P.plain_parts(mid)) for first in gm.slots(m['hash'] & 0xffffffff).get(cp['slots'][s]['suffix'], {}).get('stock', ())[:1] if first in o
            for w in o if w != first)
car = P.new_car(free[0])
f = P.fit(dict(car, parts=car['parts'] + [free[2]]), [[LIST[free[1]], '']])
check(not f['set'] and why(f) == [('stock_empty', cp['slots'][free[1]]['label'])], 'E "no part" for a part the plain build has not: it stays, no factory part goes on', (free, f))
lv = sorted(rd['liveries']['elegy'])[0]
f = P.fit(dict(elegy, parts=[p for p in elegy['parts'] if p not in rd['liveries']['elegy']] + [lv]), [[LIST['livery'], '']])
check(f['set'] == {'l': '00000000'} and f['used'] == [{'slot': 'livery', 'label': 'Paint job', 'name': None, 'hex': '00000000', 'now': False}] and not f['left'],
      'E "no part" for the paint job: the Car Studio takes it off', f)
f = fit1([['', '00000000'], ['11223344', '']])
check(why(f) == [('no_list', None)] * 2 and not f['set'] and not f['used'], 'E the word 0 and an unknown list: left out, no crash', f)
# a list cars share holds more than our list for one car has: that a car has no such part is said of other lists only
SHARED_ = set(gm.SHARED) | {'aerials', 'aerial_mounts', 'towing'}          # Save Garage's own words for them (sgx/garagemods.py, sgx/vehicleshare.py)
stats, wrong = collections.Counter(), []
for mid, m in cat['offer'].items():
    car, mine = P.new_car(mid), rd['mods'].get(mid, {})
    if car is None or m.get('base'):
        continue
    listed = {w for o in mine.values() for w in o} | set(car['parts'])
    for s in mine:
        more = sorted(cp['members'].get(s, set()) - listed)[:250]
        c = collections.Counter(x['why'] for x in P.fit(car, [['', H(w)] for w in more])['left']) if more else {}
        shared = cp['slots'][s]['suffix'] in SHARED_
        stats.update({('shared ' if shared else 'own ') + k: v for k, v in c.items()})
        if shared and set(c) - {'no_list'}:
            wrong.append((mid, s, c))
check(not wrong and stats['shared no_list'] > 10000 and stats['own not_on_car'] > 10000, 'E a part from a list cars share is "not in our list yet", a bumper of another model "not on this car"', (stats, wrong[:3]))
f = fit1([['', '1116d187']], P.new_car('italirsx'))             # a plate design: Save Garage 1.57.0 lists it for the Itali RSX, a Grouse of the test saves has it
check(not [x for x in f['left'] if x['why'] == 'not_on_car'] and len(f['used']) + len(f['left']) == 1, 'E a plate design our list for the Itali RSX lacks is not called a part it cannot have', f)
# data first: a slot our lists get later is used by itself, with its own name
P._DATA.clear()
cp['slots']['Roll cage'] = {'suffix': 'interior_rollcage', 'label': 'Roll cage (new)', 'group': 'body'}
rd['mods']['elegy']['Roll cage'] = {cage: ['cage', 'Cage 1']}
cp['members']['Roll cage'] = {cage}
try:
    f = P.fit(elegy, [['', H(cage)]])
    check(f['set'] == {'m': {'Roll cage': H(cage)}} and f['used'][0]['label'] == 'Roll cage (new)' and not f['left'], 'E a list added later is used without a change here', f)
finally:
    del cp['slots']['Roll cage'], rd['mods']['elegy']['Roll cage'], cp['members']['Roll cage']
    P._DATA.clear()
# the same for the game's own name of a rim: both names are shown, once the rims data has it
r, was = rd['rims'][rim], rd['rims'][rim].get('name')
P._DATA.clear()
try:
    r['name'] = None
    ours = fit1([['', H(rim)]])['used'][0]['name']
    P._DATA.clear()
    r['name'] = 'Made Up Rims'
    both = '%s (%s)' % (r['name'], ours)
    check(ours == r['label'] and fit1([['', H(rim)]])['used'][0]['name'] == both and P.read(P.encode('x', H(E), [['', H(rim)]]))['items'][0]['name'] == both,
          'E a rim: the game\'s name with ours behind it, ours alone when that is all there is', (ours, both))
finally:
    if was is None:
        r.pop('name')
    else:
        r['name'] = was
    P._DATA.clear()

# ---------------------------------------------------------------- F the real saves
print('-- F saves', flush=True)
FILES = [p for p in (os.path.join(SAVES, 'save%02d.dat' % k) for k in range(1, 9)) if os.path.isfile(p)]


def main_rows(st):
    """Every row of the main list: (guid, item, slot, quantity, flag)."""
    return [(r[money.K_GUID], r[money.K_ITEM], r[money.K_SLOT], r[money.K_QTY], r[money.K_FLAG]) for r in money._rows(st['invs'][0], money.K_MAIN)]


def tuned(b, st, sets):
    """The cars of save b with the choices `sets` {record key: fit()'s set} written by the real writer, read back: '' when all is
    as it should be, else what is wrong."""
    new, log = nv.tune_cars(b, [P.choice(k, v) for k, v in sets.items()])
    st2 = P._state(new)
    if [r['key'] for r in st2['recs']] != [r['key'] for r in st['recs']] or log['tuned'] != len(sets):
        return 'records'
    mine = set()
    for k, v in sets.items():
        key = int(k, 16)
        mid = nv._model_id(st['by_key'][key]['model'])
        old, got = (nv._parts_of(x['by_key'][key]['blob']) for x in (st, st2))
        words = {'rims': set(RIMLIST), 'livery': rd['liveries'].get(mid, set())}      # (aero covers stay on a motorbike)
        chosen = dict(v.get('m') or {}, **({'rims': v['r']} if 'r' in v else {}), **({'livery': v['l']} if 'l' in v else {}))
        swap = set()
        for s, w in chosen.items():
            members = set(words.get(s) or car_parts.members(cp, rd['mods'][mid], s))
            place = nv.car_editor.place_of(int(w, 16))       # 1.2.0: and an unnamed part of the same place (neon_vehicles._same_place)
            members |= {p for p in old if place and nv.car_editor.place_of(p) == place}
            swap |= members
            if [p for p in got if p in members] != ([int(w, 16)] if int(w, 16) else []):
                return 'the part in %s of %s' % (s, k)
        if [p for p in old if p not in swap] != [p for p in got if p not in swap]:
            return 'another part of ' + k
        r = st['row_keys'].index(key)
        before, after = (nv._rows_under(x, r)[1] for x in (st, st2))
        mine |= {x[4] for x in (before or []) + (after or [])}
        if len(after or []) > len(before or []):
            return 'more rows under ' + k
        names = nv._part_names(mid)
        for s, w in chosen.items():                          # a row of a changed list names the part that is on now
            suffix = s if s in words else cp['slots'][s]['suffix']
            extra = next((x for x in cp['extra'].values() if x['id'] == mid), None)
            sh = car_parts.slot_hash(extra['base'] if extra else mid, suffix)
            item = car_parts.item_of(cp, int(w, 16), names.get(int(w, 16))) if int(w, 16) else None
            hit = [x for x in after or [] if x[1] == sh]
            stats['rows of changed lists'] += len(hit)
            if sh is not None and hit and [x[0] for x in hit] != [item]:
                return 'the row of %s under %s' % (s, k)
    for a, z in zip(st['recs'], st2['recs']):
        if H(a['key']) not in sets and a['blob'] != z['blob']:
            return 'another car'
    if [x for x in main_rows(st) if x[0] not in mine] != [x for x in main_rows(st2) if x[0] not in mine]:
        return 'rows of something else'
    return ''


if not FILES:
    print('SKIPPED F: no save01.dat ... save08.dat in', SAVES)
else:
    stats, bad, codes, his = collections.Counter(), [], [], collections.Counter()
    for f_ in FILES:
        b = open(f_, 'rb').read()
        st = P._state(b)
        stats['saves'] += 1
        made = []
        for c in nv.my_cars(st):
            if not c['k']:
                stats['not for the Car Studio'] += 1
                continue
            stats['owned'] += 1
            car = P.owned_car(st['by_key'][int(c['k'], 16)])
            mid, lists, now, plain = car['id'], lists_of(car), on_car(car['id'], car['parts']), on_car(car['id'], car['plain'])
            ours = lambda s: now[s] in (rd['liveries'][mid] if s == 'livery' else rd['rims'] if s == 'rims' else rd['mods'][mid][s])       # noqa: E731
            for s in lists & set(now):                       # parts a car holds and its own list has not
                if not ours(s):
                    stats['parts its own list lacks'] += 1
                    if (cp['slots'].get(s) or {}).get('suffix') not in P.SHARED:
                        bad.append((c['name'], 'a list cars share, too', s))
            if none_wrong(car):
                bad.append((c['name'], '"no part" for every list', none_wrong(car)))
            differ = {s for s in lists if now.get(s) != plain.get(s)}
            want = sorted((LIST.get(s, ''), H(now[s]) if s in now else '') for s in differ if s in now or s in LIST)
            try:
                x = P.car_code(b, c['k'])
            except fl.FeatureError as e:
                stats[str(e)] += 1
                if str(e) != 'share_no_parts' or want:
                    bad.append((c['name'], str(e), want))
                continue
            stats['codes'] += 1
            stats['codes with "no part"'] += bool(x['off'])
            d = P.decode(x['code'])
            if sorted(map(tuple, x['items'])) != want or sorted(x['off']) != sorted(P._label(s) for s in differ - set(now)):
                bad.append((c['name'], 'a list that differs is not told', x['items'], x['off'], want))
            if sorted(w for _, w in d['items']) != [w for w in sorted(w for _, w in want)] or {h for h, w in d['items'] if not w} != {h for h, w in want if not w} \
                    or d['model'] != H(car['hash']) or d['name'] != x['name']:
                bad.append((c['name'], 'reads back', d, want))
            if c['plate'] and c['plate'].strip() and c['plate'].strip() in d['name']:
                bad.append((c['name'], 'the plate is in the name'))
            f = P.fit_owned(st, int(c['k'], 16), d['items'], car['hash'])
            if f['set'] or f['left'] or len(f['used']) != len(want) or not all(u['now'] for u in f['used']):
                bad.append((c['name'], 'its own code changes it', f))
            made.append((c['k'], x, d))
            codes.append(x['code'])
            new = P.new_car(mid)
            if new is None:
                stats['no plain car in the phone list'] += 1
                continue
            ft = P.fit(new, d['items'], int(d['model'], 16))
            e = nv.pick_entry(P.choice(mid, ft['set']))
            got = on_car(mid, [p & 0xffffffff for p in e['build']['parts']]) if e else {}
            stats['plain cars'] += 1
            # on the plain car: the code's part where our list has it, no paint job where the code has none, else its own
            stay = {s for s in differ if (not ours(s) if s in now else s != 'livery' or not can_go(new))}
            then = {s: plain.get(s) if s in stay else now.get(s) for s in lists}
            if {s: got.get(s) for s in lists} != then or {(u['slot'], u['why']) for u in ft['left']} != {(s, 'no_list' if s in now else 'stock_empty') for s in stay}:
                bad.append((c['name'], 'the plain car', ft['left'], {s: (got.get(s), w) for s, w in then.items() if got.get(s) != w}))
        # every code of this save and the six real ones on every car of it
        for code in [x['code'] for _, x, _ in made] + [x[0] for x in REAL]:
            res = P.fits(b, code)
            sets, none = {}, {P._lists().get(int(h, 16), (h,))[0] for h, w in P.decode(code)['items'] if not w}
            rank = [(not c['same'], -len(c['used'])) for c in res['cars'] if c['k']]
            if rank != sorted(rank) or any(c['k'] is None for c in res['cars'][:-1]):
                bad.append(('order', code[:20]))
            for c in res['cars']:
                stats['fits'] += 1
                if len(c['used']) + len(c['left']) < res['n']:
                    bad.append((c['name'], 'a part is not told', code[:20]))
                mh = cat['offer'][c['id']]['hash'] if c['k'] is None else st['by_key'][int(c['k'], 16)]['model']
                mine, lists = rd['mods'].get(nv._model_id(mh), {}), gm.slots(mh & 0xffffffff)
                on_it = P.new_car(c['id'])['parts'] if c['k'] is None else nv._parts_of(st['by_key'][int(c['k'], 16)]['blob'])
                for u_ in c['used']:
                    w = int(u_['hex'] or '0', 16)
                    if not w:
                        continue
                    s = u_['slot']
                    ours = w in rd['rims'] if s == 'rims' else w in rd['liveries'][nv._model_id(mh)] if s == 'livery' else w in mine.get(s, ())
                    if u_['now'] != (w in on_it) or not u_['now'] and not ours:
                        bad.append((c['name'], 'not a part of this car', u_))
                    x = lists.get(s if s in ('rims', 'livery') else cp['slots'][s]['suffix']) if ours else None
                    if x:                                    # Save Garage's own list of this very car has it too
                        his['in its list' if w in x['options'] or w in x['stock'] else 'not in its list: ' + s] += 1
                stats['left for their rows'] += sum(x['why'] == 'rows' for x in c['left'])
                stats['paint jobs off'] += c['set'].get('l') == '00000000'
                if none & (set(c['set'].get('m') or {}) | {k for k, o in (('rims', 'r'), ('livery', 'l')) if int(c['set'].get(o) or '0', 16)}):
                    bad.append((c['name'], '"no part" puts a part on', code[:20], c['set']))
                if c['k'] and c['set']:
                    sets[c['k']] = c['set']
            if sets:
                why_ = tuned(b, st, sets)
                stats['cars changed'] += len(sets)
                if why_:
                    bad.append((code[:20], why_))
    print('    ', dict(stats), dict(his))
    check(len(FILES) == 8 and stats['owned'] == 81 and stats['codes'] == 45 and stats['codes with "no part"'] > 20, 'F 8 saves, 81 cars the Car Studio can change, 45 with changed parts, %d of them with a list that is empty'
          % stats['codes with "no part"'], stats)
    check(not bad and stats['codes'] + stats['share_no_parts'] == stats['owned'], 'F every code reads back, goes on the plain car and on %d owned cars, rows included'
          % stats['cars changed'], bad[:4])
    check(his['in its list'] > 5000 and sum(his.values()) - his['in its list'] <= his['in its list'] * .02, 'F Save Garage\'s lists of the same car have these parts too', his)
    b = open(FILES[0], 'rb').read()
    for args, want in (((b, 'zz'), 'bad_request'), ((b, None), 'bad_request'), ((b, '00000001'), 'stale_item'), ((b'not a save', '00000001'), 'garage_layout')):
        check(code_of(P.car_code, *args) == want, 'F car_code refuses: ' + want, code_of(P.car_code, *args))
    check(code_of(P.fits, b, 'SGP3-ABC') == 'share_checksum' and code_of(P.fits, b'x' * 50, C3) == 'garage_layout', 'F fits refuses a bad code and a bad save')

# ---------------------------------------------------------------- I the build in the Car Studio (2026-12-13)
print('-- I the build in the Car Studio', flush=True)


def others(car):
    """One other part for every place of a car: {'r', 'l', 'm': {slot: word}}, the writer's own lists."""
    mid, on_it, o = car['id'], set(car['parts']), {'m': {}}
    for s, opts in sorted(rd['mods'].get(mid, {}).items()):
        w = next((x for x in opts if x not in on_it), None)
        if w is not None:
            o['m'][s] = H(w)
    l = next((x for x in sorted(rd['liveries'].get(mid, ())) if x and x not in on_it), None)
    if l:
        o['l'] = H(l)
    wheel = P._wheel_of(car['parts'])
    if wheel is not None:                                    # a wheel of its own kind (a car's on a motorbike: fit leaves it out)
        o['r'] = next((H(x) for x in RIMLIST if x != wheel and P._rim_fits(car['hash'], wheel, x)), None)
    return o


if FILES:
    n, cars_, drawn, places, held, bad = 0, 0, 0, 0, collections.Counter(), []
    for f_ in FILES:
        b = open(f_, 'rb').read()
        st = P._state(b)
        for c in nv.my_cars(st):
            if not c['k']:
                continue
            car = P.owned_car(st['by_key'][int(c['k'], 16)])
            words = next((x['w'] for x in nv.own_copies(st, {'id': car['id'], 'hash': st['by_key'][int(c['k'], 16)]['model']}) if x['k'] == c['k']), None)
            cars_ += 1
            drawn += words is not None and words == ''.join(H(p & 0xffffffff) for p in nv._parts_of(st['by_key'][int(c['k'], 16)]['blob']))
            o = others(car)
            one = [{'r': o['r']}] if o.get('r') else []
            one += [{'l': o['l']}] if o.get('l') else []
            one += [{'m': {s: w}} for s, w in o['m'].items()]
            fine = {'m': {}}                                     # what the writer takes one by one, then all of it at once
            for x in one:
                try:
                    nb, log = nv.tune_cars(b, [P.choice(c['k'], x)])
                except Exception as e:                           # noqa: BLE001 - told below by name
                    held[str(e)[:60]] += 1
                    continue
                rec = P._state(nb)['by_key'][int(c['k'], 16)]
                w = [int(v, 16) for v in [x.get('r'), x.get('l'), *x.get('m', {}).values()] if v]
                if not set(w) <= {p & 0xffffffff for p in nv._parts_of(rec['blob'])}:
                    held['left out: ' + next((str(y.get('why') or y.get('skip') or 'logged') for y in log if isinstance(y, dict)), 'no log')] += 1
                    continue
                places += 1
                fine.update({k: v for k, v in x.items() if k != 'm'})
                fine['m'].update(x.get('m') or {})
            if not (fine['m'] or len(fine) > 1):
                continue
            pick = P.choice(c['k'], fine)
            try:
                before = P.build_code(b, pick)
                nb, _ = nv.tune_cars(b, [pick])
                after = P.car_code(nb, c['k'])
            except Exception as e:                               # noqa: BLE001
                bad.append((os.path.basename(f_), c['name'], type(e).__name__, str(e)))
                continue
            n += 1
            if before != after:
                bad.append((os.path.basename(f_), c['name'], [k for k in before if before[k] != after[k]]))
    print('     ', n, 'cars,', places, 'places, held back by the writer:', dict(held))
    check(n > 70 and places > 1500 and not bad, 'I every place of %d real cars: another part is written and read back (%d), all at once too, and the code of the unsaved build is the code of the saved car' % (n, places), (n, places, bad[:4]))
    check(drawn == cars_ > 70, 'I own_copies gives all part words of a car, as the 3D view needs them (%d cars)' % drawn, (drawn, cars_))
    b = open(FILES[0], 'rb').read()
    k = next(c['k'] for c in nv.my_cars(P._state(b)) if c['k'] and code_of(P.car_code, b, c['k']) == 'ok')
    check(P.build_code(b, k) == P.car_code(b, k) == P.build_code(b, k + '|p=MY CAR'), 'I no pick, or only a plate: the code of the car as it is')
    check([code_of(P.build_code, b, x) for x in (None, '', 5, 'nothex', k + '|r=zzzzzzzz', k + '|m=00000001', k + '|q=1', 'ffffffff|r=' + H(next(iter(rd['rims']))), 'emerus|r=zz', 'x' * 99999)]
          == ['bad_request'] * 7 + ['stale_item'] + ['bad_request'] * 2, 'I what it refuses', [code_of(P.build_code, b, x) for x in (None, '', 5, 'nothex', k + '|r=zzzzzzzz', k + '|m=00000001', k + '|q=1', 'ffffffff|r=' + H(next(iter(rd['rims']))), 'emerus|r=zz', 'x' * 99999)])
    bad, n = [], 0
    for mid in ('emerus', 'tempesta_police', 'akane', 'nightblade2', 'buccaneer'):      # a new car: its code puts the same parts on again
        new = P.new_car(mid)
        o = others(new)
        x = P.build_code(b, P.choice(mid, o))
        f = next(c for c in P.fits(b, x['code'], mid)['cars'] if c['k'] is None and c['id'] == mid)
        e1, e2 = nv.pick_entry(P.choice(mid, o)), nv.pick_entry(P.choice(mid, f['set']))
        n += len(x['items'])
        if x['key'] is not None or f['left'] or sorted(e1['build']['parts']) != sorted(e2['build']['parts']):
            bad.append((mid, f['left']))
    check(not bad and n > 60, 'I a new car: the code of its build gives the same build again (%d parts on 5 cars)' % n, (n, bad))
    check(code_of(P.build_code, b, 'emerus') == 'share_no_parts', 'I a new car with no pick has no code')
    cars = P.fits(b, x['code'], 'emerus')['cars']
    check([c['id'] for c in cars if c['k'] is None] == ['buccaneer', 'emerus'] and not cars[-1]['same'] and cars[:-1] == P.fits(b, x['code'])['cars']
          and all(P.fits(b, x['code'], y)['cars'] == cars[:-1] for y in (None, 'buccaneer', 'no_such_car', 7, ['emerus'])), 'I fits with the car open in the Car Studio: it stands last, a wrong id adds nothing')

# ---------------------------------------------------------------- G routes
print('-- G routes', flush=True)
import sharecodes as S  # noqa: E402
OUTFIT = next(x['code'] for x in json.load(open(os.path.join(HERE, 'rims', 'outfits.json'), encoding='utf-8'))['presets'] if x['id'] == 'jason_blue_fur_mascot')
check(all(S.read(t) == P.read(t) for t in [x[0] for x in REAL] + KEEP[:6] + ['my parts: _%s_ !' % C3]), 'G sharecodes.read gives the parts of every SGP code')
check([S.read(t)['kind'] for t in (VEHICLE, OUTFIT, C3 + ' ' + VEHICLE, VEHICLE + ' ' + C3, C3 + ' ' + OUTFIT, 'SGP3-0AB12 and ' + VEHICLE)]
      == ['vehicle', 'outfit', 'vehicle', 'vehicle', 'outfit', 'vehicle'], 'G a text with a car or an outfit code reads as it did')
check([code_of(S.read, t) for t in ('hello', 'SGP-AAAA', 'a SGP3 preset', 'SGP3-0AB12-CDE34', 'SGP9-Z', '', 'x' * 40000)]
      == ['share_not_code', 'share_not_code', 'share_not_code', 'share_checksum', 'share_version', 'share_empty', 'share_too_long'], 'G the refusals')
from http.server import ThreadingHTTPServer  # noqa: E402
import app  # noqa: E402
TMP, srv, SLOT = tempfile.mkdtemp(prefix='parts-codes-'), None, 'sdimg_SAVEDATASARC0000'
try:
    b = open(FILES[0], 'rb').read() if FILES else b'no save'
    open(os.path.join(TMP, 'SARC0000'), 'wb').write(b)
    app.STATE.update(console={'host': '127.0.0.1', 'name': 'PS5', 'hostId': 'TESTHOST', 'firmware': '0'}, session=TMP, user={'id': 'ABCD1234', 'name': 'user'},
                     slots=[{'file': SLOT, 'inner': 'SARC0000', 'dir': TMP, 'items': [], 'locked': False, 'modified': False, 'changes': []}])
    srv = ThreadingHTTPServer(('127.0.0.1', 0), app.H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    op = urllib.request.build_opener(urllib.request.ProxyHandler({}))

    def post(path, body):
        r = urllib.request.Request('http://127.0.0.1:%d%s' % (srv.server_address[1], path), data=json.dumps(body).encode(), headers={'Content-Type': 'application/json'})
        try:
            with op.open(r, timeout=60) as fh:
                return fh.status, json.loads(fh.read())
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read() or b'{}')
    def ours(got, want):
        # 2026-12-24 (the owner: only XO codes can be copied) the route's answer is the reader's with OUR code of the very same parts in it, and no code of another tool anywhere
        import xo_more
        w, code = json.loads(json.dumps(want)), got.get('code') or ''
        rest = lambda d: {x: y for x, y in d.items() if x not in ('code', 'length', 'short')}
        return (code.startswith('XOPARTS1-') and xo_more.back(code) == (w['code'], None) and rest(got) == rest(w) and got.get('length', len(code)) == len(code)
                and not got.get('short') and 'SGP' not in json.dumps(got))
    s_, j = post('/api/share_read', {'text': C3})
    check(s_ == 200 and j == json.loads(json.dumps(P.read(C3))), 'G POST /api/share_read: a parts code', (s_, j))
    if FILES:
        s_, j = post('/api/share_parts_fit', {'slot': SLOT, 'code': C3})
        check(s_ == 200 and j == json.loads(json.dumps(P.fits(b, C3))) and len(j['cars']) == 28 and j['cars'][-1]['k'] is None, 'G POST /api/share_parts_fit', (s_, str(j)[:200]))
        k = next(c['k'] for c in j['cars'] if c['k'] and code_of(P.car_code, b, c['k']) == 'ok')
        s_, j = post('/api/share_parts_code', {'slot': SLOT, 'key': k})
        check(s_ == 200 and ours(j, P.car_code(b, k)) and P.decode(P.car_code(b, k)['code'])['items'], 'G POST /api/share_parts_code gives our own code of the same parts', (s_, j))
        same = next(c['k'] for c in nv.my_cars(P._state(b)) if c['k'] and code_of(P.car_code, b, c['k']) == 'share_no_parts')
        check([post('/api/share_parts_code', {'slot': SLOT, 'key': x})[1].get('error') for x in ('nothex', None, 'ffffffff', same)]
              == ['bad_request', 'bad_request', 'stale_item', 'share_no_parts'], 'G its refusals: a bad key, no such car, a car as it comes')
        s_, j = post('/api/share_build_code', {'slot': SLOT, 'pick': k + '|r=' + H(RIMLIST[0])})
        check(s_ == 200 and ours(j, P.build_code(b, k + '|r=' + H(RIMLIST[0]))), 'G POST /api/share_build_code gives our own code of the same parts', (s_, j))
        check(post('/api/share_parts_fit', {'slot': SLOT, 'code': C3, 'id': 'akane'})[1] == json.loads(json.dumps(P.fits(b, C3, 'akane'))), 'G POST /api/share_parts_fit with the car open in the Car Studio')
        check(post('/api/share_build_code', {'slot': SLOT})[1].get('error') == 'bad_request', 'G a build without a pick is refused')
        check([post('/api/share_parts_fit', {'slot': SLOT, 'code': x})[1].get('error') for x in (None, 'hello', C3[:-2] + 'ZZ', 'SGP7-AAA')]
              == ['share_empty', 'share_not_code', 'share_checksum', 'share_version'], 'G the refusals of the fit')
    check([post(p, {'slot': 'nope', 'code': C3, 'key': '00000001'})[1].get('error') for p in ('/api/share_parts_fit', '/api/share_parts_code', '/api/share_build_code')]
          == ['bad_slot'] * 3, 'G a slot that is not open')
    check(open(os.path.join(TMP, 'SARC0000'), 'rb').read() == b and os.listdir(TMP) == ['SARC0000'], 'G the routes wrote nothing', os.listdir(TMP))
finally:
    if srv:
        srv.shutdown()
        srv.server_close()
    shutil.rmtree(TMP, ignore_errors=True)
_PRIV = re.compile('scratch' + 'pad|claude[\\\\/\', ]+s[\\\\/\', ]+\\d', re.I)
check(not [f for f in ('partscode.py', 'test_parts_codes.py') if _PRIV.search(open(os.path.join(HERE, f), encoding='utf-8').read())], 'G no file here names a work folder of a session')

# ---------------------------------------------------------------- H the demo page
print('-- H the demo page', flush=True)
_mock = open(os.path.join(HERE, '..', 'ui', 'mock.js'), encoding='utf-8').read()


def demo(const):
    m = re.search(r'^  const %s = (\{.*\});\r?$' % const, _mock, re.M)
    return json.loads(m.group(1)) if m else {}


def fields(x, *rows):
    """The field names of an answer and of the rows in its lists."""
    return sorted(x), {k: sorted({tuple(sorted(y)) for y in x.get(k) or ()}) for k in rows}


TOLD = ('code', 'name', 'model', 'id', 'car', 'n')
for const in ('PARTS', 'OWN'):
    d, f = demo(const), demo(const + '_FIT')
    e = P.read(d.get('code'))
    check(fields(d, 'items') == fields(e, 'items') and all(d[k] == e[k] for k in TOLD + ('kind', 'trial', 'version'))
          and [x['hex'] for x in d['items']] == [x['hex'] for x in e['items']],
          'H %s in ui/mock.js: the fields of share_read\'s answer, and its code reads as it says' % const, (fields(d, 'items'), fields(e, 'items')))
    words = sorted(x['hex'] for x in d['items'])
    check(all(f.get(k) == d[k] for k in TOLD) and len(f['cars']) > 0
          and all(sorted(x['hex'] for x in c['used'] + c['left']) == words and c['set'] == P._pick_of({x['slot']: x for x in c['used']}) for c in f['cars']),
          'H %s_FIT: every part of the code goes on or is left out, and the choices are those that change the car' % const, f)
if FILES:
    e, d = P.fits(b, REAL[0][0]), demo('PARTS_FIT')
    rows = lambda a, k: sorted({tuple(sorted(x)) for c in a['cars'] for x in c[k]})                 # noqa: E731
    check(fields(d, 'cars') == fields(e, 'cars') and rows(d, 'used') == rows(e, 'used') and rows(d, 'left') == rows(e, 'left')
          and {x['why'] for c in d['cars'] for x in c['left']} <= {'not_on_car', 'no_list', 'stock_empty', 'same_slot', 'rows'},
          'H PARTS_FIT has the fields of /api/share_parts_fit', (fields(d, 'cars'), fields(e, 'cars')))
    d, e = demo('OWN_CODE'), P.car_code(b, k)
    check(fields(d) == fields(e) and d['length'] == len(d['code']) and d['code'] == demo('OWN')['code'] and d['items'] == [[H(J('rims')), demo('OWN')['items'][0]['hex']]]
          and P.encode(d['name'], d['model'], [['', w] for _, w in d['items']]) == d['code'], 'H OWN_CODE has the fields of /api/share_parts_code, and its code is the one of its part', (d, sorted(e)))

print('%.1f s' % (time.time() - T0))
print('%d passed, %d failed%s' % (passed, failed, '' if FILES else ' (the saves in F, G and H skipped: none in this folder)'))
sys.exit(1 if failed else 0)
