# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these lines and every other credit in this file.
"""2026-12-11 Trial: share files (engine/sharefiles.py: Save Garage's .sgoutfit.json and .sgvehicle.json; its formats, NotHGM,
GPL-3.0). A plain script: PASS/FAIL counts, exit 0 only when every check passes. No network, no PS5: the real saves on this PC are
read into memory only.

  A files      outfits (1 to 50, the older file with one), cars (1 to 40): every item is what sharecodes.read gives for its code,
               with the file's own name and note
  B refusals   too big (before anything is read), too many, damaged, other formats and versions, a wrong field, nested too
               deep, random changes (fixed seed): only the known short codes; an item that is no code is told, the others stay
  C saves      every car and outfit of the 8 real saves, as files: each comes back as its code reads
  D route      /api/share_file on one OS-chosen 127.0.0.1 port
  E the demo   the demo page's refused item (ui/mock.js) has the fields of the engine's

python -B engine/test_share_files.py
SAVES_DIR=<folder with save01.dat ... save08.dat>  when engine/testdata/learn is not there (a git worktree)"""
import collections, json, os, random, re, sys, threading, time
import urllib.error, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.stdout.reconfigure(errors='replace')
import neon_vehicles as nv  # noqa: E402
import partscode as P  # noqa: E402
import sharecodes as S  # noqa: E402
import sharefiles as F  # noqa: E402
import vehiclecode as vc  # noqa: E402
from sgx import featurelib as fl  # noqa: E402
from sgx import outfiteditor as OE  # noqa: E402
from sgx import outfitshare as osh  # noqa: E402

passed = failed = 0
T0 = time.time()
SAVES = os.environ.get('SAVES_DIR') or os.path.join(HERE, 'testdata', 'learn')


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


def outfits(*x, **more):
    return json.dumps(dict({'format': 'save-garage-outfits', 'version': 1, 'outfits': list(x)}, **more))


def vehicles(*x, **more):
    return json.dumps(dict({'format': 'save-garage-vehicles', 'version': 1, 'vehicles': list(x)}, **more))


def as_code(item):
    """An item of a pack without what only a file has."""
    return {k: v for k, v in item.items() if k not in ('title', 'note')}


print('-- A files', flush=True)
ALL = [x['code'] for x in json.load(open(os.path.join(HERE, 'rims', 'shared_builds.json'), encoding='utf-8'))['builds']]
CODES = ALL[:2]   # 2026-12-12: the first two ready cars, as in 0.8.x (0.9.9 added five more: "two cars" compared 7, "40 cars" read 140)
CARS = [vc.decode(x) for x in CODES]
OCODE = next(x['code'] for x in json.load(open(os.path.join(HERE, 'rims', 'outfits.json'), encoding='utf-8'))['presets'] if x['id'] == 'jason_blue_fur_mascot')
SUIT = osh.decode(OCODE)
# the outfit of Save Garage's own format document (docs/outfit-share.md)
DOC = {'character': 'lucia', 'label': 'cbe62f7c', 'flag': 0, 'kits': [['5d61ba5b', '44e21c90'], ['eb28698f', '44e21c90']], 'name': 'Outfit',
       'pieces': {'5d61ba5b': 'Fishnet Tights (Black)'}}
r = F.read(outfits(DOC, dict(SUIT, name='Blue Fur')))
check((r['kind'], r['of'], r['n'], r['trial']) == ('pack', 'outfits', 2, True) and [x['kind'] for x in r['items']] == ['outfit'] * 2
      and [x['who'] for x in r['items']] == ['lucia', 'jason'] and [x['title'] for x in r['items']] == ['Outfit', 'Blue Fur'], 'A two outfits, both characters', r)
check(as_code(r['items'][1]) == S.read(OCODE) and r['items'][0]['kits'][0]['item'] == '5d61ba5b', 'A an outfit is what its code reads as')
r = F.read(vehicles(dict(CARS[0], label='My bike', note='for the beach'), CARS[1]))
check([as_code(x) for x in r['items']] == [S.read(x) for x in CODES] and (r['of'], r['n']) == ('vehicles', 2)
      and [(x['title'], x['note']) for x in r['items']] == [('My bike', 'for the beach'), (None, None)], 'A two cars: each is what its code reads as', r['items'][0])
got = [as_code(x) for k in range(0, len(ALL), 40) for x in F.read(vehicles(*[vc.decode(c) for c in ALL[k:k + 40]]))['items']]
check(len(ALL) > 2 and got == [S.read(x) for x in ALL], 'A every ready car (%d) in a file: each is what its code reads as' % len(ALL))
one = json.dumps({'format': 'save-garage-outfit', 'version': 1, 'character': 'jason', 'slot': '00000001', 'label': SUIT['label'], 'labelName': 'Old one',
                  'flag': SUIT['flag'], 'kits': SUIT['kits']})
r = F.read('\ufeff' + one)
check(r['n'] == 1 and as_code(r['items'][0]) == S.read(OCODE) and r['items'][0]['title'] == 'Old one', 'A the older file with one outfit, with a byte order mark', r)
t = time.perf_counter()
full = F.read(vehicles(*(CARS * 20)))
check(full['n'] == 40 and all(x['kind'] == 'vehicle' for x in full['items']) and F.read(outfits(*([SUIT] * 50)))['n'] == 50 and time.perf_counter() - t < 8,
      'A 40 cars and 50 outfits, the most a file may have: %.1f s' % (time.perf_counter() - t))
check(F.read(outfits(dict(SUIT, name='a\u202eb')))['items'][0]['title'] == 'ab', 'A a direction character in a name is left out')

print('-- B refusals', flush=True)
wide = vehicles(dict(CARS[0], note='x' * 101))
for what, text, want in (('empty', ' \n', 'share_empty'), ('no text', None, 'share_empty'), ('a number', 5, 'share_empty'), ('not JSON', 'hello', 'share_bad_file'),
                         ('a share code', CODES[0], 'share_bad_file'), ('cut off', outfits(SUIT)[:-9], 'share_bad_file'), ('a list', '[1, 2]', 'share_bad_file'),
                         ('another format', '{"format": "save-garage-all", "version": 1}', 'share_bad_file'), ('no format', '{"version": 1}', 'share_bad_file'),
                         ('a format that is no text', '{"format": ["save-garage-outfits"], "version": 1}', 'share_bad_file'),
                         ('a newer version', outfits(SUIT, version=2), 'share_version'), ('a newer car version', vehicles(CARS[0], version=2), 'share_version'),
                         ('51 outfits', outfits(*([SUIT] * 51)), 'share_too_big'), ('41 cars', vehicles(*(CARS * 21)[:41]), 'share_too_big'),
                         ('no outfits', outfits(), 'share_bad_file'), ('no cars', vehicles(), 'share_bad_file'), ('a field more', outfits(SUIT, x=1), 'share_bad_file'),
                         ('a field more in a car', vehicles(dict(CARS[0], owner='me')), 'share_bad_file'), ('a field missing', vehicles({k: v for k, v in CARS[0].items() if k != 'plate'}), 'share_bad_file'),
                         ('a note too long', wide, 'share_bad_file'), ('a word that is no word', vehicles(dict(CARS[0], words=['zz'])), 'share_bad_file'),
                         ('NaN', '{"format": "save-garage-outfits", "version": NaN, "outfits": []}', 'share_bad_file'),
                         ('brackets without end', '[' * 200000, 'share_bad_file'), ('deep objects', '{"format":' * 50000, 'share_bad_file'),
                         ('over 1 MB', ' ' * (1 << 20) + '{}', 'share_too_big'), ('over 1 MB in bytes', '"' + '\u00e9' * 600000 + '"', 'share_too_big'),
                         ('outfits over 256 KB', outfits(SUIT) + ' ' * (256 << 10), 'share_too_big')):
    t = time.perf_counter()
    c = code_of(F.read, text)
    check(c == want and time.perf_counter() - t < 2, 'B %s: %s' % (what, want), (c, time.perf_counter() - t))
many = dict(CARS[0], words=['%08x' % (0x10000000 + k) for k in range(1024)], rows=[['%08x' % (0x20000000 + k), '%08x' % (0x30000000 + k), False, 1] for k in range(256)])
got = code_of(F.read, vehicles(many, CARS[1]))
r = F.read(vehicles(many, CARS[1])) if got == 'ok' else None
check(r is not None and r['items'][0] == {'kind': None, 'problem': 'share_too_long', 'detail': r['items'][0]['detail'], 'title': None, 'note': None}
      and as_code(r['items'][1]) == S.read(CODES[1]), 'B a car too big for a code is told, the other one stays', (got, r and r['items'][0]))
R, seen = random.Random(20261211), collections.Counter()
BASE = [outfits(DOC, SUIT), vehicles(CARS[0]), one]
for n in range(1500):
    s = list(R.choice(BASE))
    for _ in range(R.randint(1, 4)):
        k = R.randrange(len(s))
        if R.random() < .5:
            s[k] = R.choice('{}[]",:0123456789abcdefxyz \\\u00e9')
        elif R.random() < .5:
            del s[k:k + R.randint(1, 40)]
        else:
            s[k:k] = s[max(0, k - 30):k]
    seen[code_of(F.read, ''.join(s))] += 1
check(set(seen) <= set(F.ERRORS) | {'ok'} and seen['share_bad_file'] > 500, 'B 1,500 random changes: only known answers', seen)

print('-- C saves', flush=True)
FILES = [p for p in (os.path.join(SAVES, 'save%02d.dat' % k) for k in range(1, 9)) if os.path.isfile(p)]
if not FILES:
    print('SKIPPED C: no save01.dat ... save08.dat in', SAVES)
else:
    cars, suits, wrong = [], [], []
    for f in FILES:
        b = open(f, 'rb').read()
        st = P._state(b)
        for c in nv.my_cars(st):
            try:
                x = S.car_code(b, c['k']) if c.get('k') else None
            except fl.FeatureError:
                x = None
            if x:
                cars.append((x['car'], x['code']))
        for ch in OE.read(b)['characters']:
            for s in (ch.get('slots') or ()) if not ch.get('problem') else ():
                if s.get('kits'):
                    x = S.outfit_code(b, ch['key'], s['slot'])
                    suits.append((osh.decode(x['code']), x['code']))
    for of, found, size in ((vehicles, cars, 40), (outfits, suits, 50)):
        for at in range(0, len(found), size):
            part = found[at:at + size]
            r = F.read(of(*[x for x, _ in part]))
            wrong += [c[:20] for (x, c), i in zip(part, r['items']) if as_code(i) != S.read(c)] + ([] if r['n'] == len(part) else ['n'])
    check(len(FILES) == 8 and len(cars) > 50 and len(suits) > 20 and not wrong, 'C %d cars and %d outfits of 8 real saves, as files: each is what its code reads as'
          % (len(cars), len(suits)), (len(cars), len(suits), wrong[:4]))

print('-- D route', flush=True)
from http.server import ThreadingHTTPServer  # noqa: E402
import app  # noqa: E402
app.STATE.update(console={'host': '127.0.0.1', 'name': 'PS5', 'hostId': 'TESTHOST', 'firmware': '0'}, user={'id': 'ABCD1234', 'name': 'user'}, slots=[])
srv = ThreadingHTTPServer(('127.0.0.1', 0), app.H)
try:
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    op = urllib.request.build_opener(urllib.request.ProxyHandler({}))

    def post(path, body):
        q = urllib.request.Request('http://127.0.0.1:%d%s' % (srv.server_address[1], path), data=json.dumps(body).encode(), headers={'Content-Type': 'application/json'})
        try:
            with op.open(q, timeout=60) as fh:
                return fh.status, json.loads(fh.read())
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read() or b'{}')
    text = vehicles(dict(CARS[0], label='My bike'), CARS[1])
    s_, j = post('/api/share_file', {'text': text})
    check(s_ == 200 and j == json.loads(json.dumps(F.read(text))), 'D POST /api/share_file', (s_, str(j)[:200]))
    check([post('/api/share_file', {'text': x}) for x in (None, '{}', ' ' * (2 << 20))] == [(409, {'error': 'share_empty', 'detail': ''}), (409, {'error': 'share_bad_file', 'detail': 'format'}),
                                                                                               (409, {'error': 'share_empty', 'detail': ''})]
          and post('/api/share_file', {'text': 'x' * (2 << 20)})[1].get('error') == 'share_too_big', 'D its refusals', post('/api/share_file', {'text': '{}'}))
finally:
    srv.shutdown()
    srv.server_close()

# ---------------------------------------------------------------- E the demo page (ui/mock.js): its refused item has the engine's fields
_m = re.search(r'items\.push\(\{(kind:null[^}]*)\}\)', open(os.path.join(HERE, '..', 'ui', 'mock.js'), encoding='utf-8').read())
check(_m is not None and sorted(re.findall(r'(\w+):', _m.group(1))) == sorted(F.read(vehicles(many))['items'][0]), 'E the demo\'s refused item', _m and _m.group(1))

print('%.1f s' % (time.time() - T0))
print('%d passed, %d failed%s' % (passed, failed, '' if FILES else ' (C skipped: no saves in this folder)'))
sys.exit(1 if failed else 0)
