# -*- coding: utf-8 -*-
# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
"""Tests of the look of a modkit car (engine/modkitlook.py, Trial): its code read back and refused in words, the closest car of every
finished showroom car of the modkit, every rim design, and one pick written into real saves in memory and read back. Nothing is written
to disk, no PS5 and no network is used.

  python -I -X utf8 engine\\test_modkitlook.py [SAVES FOLDER]      the saves: SARC* or save*.dat files in that folder (copies), else
                                                                    the newest ones the editor decrypted on this PC, read only"""
import glob, json, os, re, sys, zlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import car_editor as ce, modkitlook as L, money, neon_vehicles as nv, share_route
from sgx import featurelib as fl

OK = BAD = 0


def check(x, what, extra=None):
    global OK, BAD
    if x:
        OK += 1
    else:
        BAD += 1
        print('    FAIL', what, '' if extra is None else str(extra)[:600])
    return x


def encode(look, first=1):
    """The modkit's own writer (modkit/garage/lookcode.py encode), for made-up and damaged codes."""
    z = zlib.compress(json.dumps(look, separators=(',', ':'), ensure_ascii=False).encode('utf-8'), 9)
    return number_code(bytes([first]) + (zlib.crc32(z) & 0xFFFFFF).to_bytes(3, 'big') + z)


def number_code(raw):
    n, out = int.from_bytes(raw, 'big'), []
    while n:
        n, d = divmod(n, 62)
        out.append(L.DIGITS[d])
    return L.HEAD + ''.join(reversed(out))


def refused(code):
    try:
        L.read(code)
        return 'ok'
    except fl.FeatureError as e:
        return str(e)
    except Exception as e:  # noqa: BLE001 - a traceback is the fault this looks for
        return 'TRACEBACK %r' % e


# a code the modkit made (0.97.0, branch look-copy): American Muscle '71 with Mesh rims, chrome pink, 5 cm lower, wheels 115 %, poke 3, plate
MADE = ('XOMOD1-1auW2yilWTHc7OywuZVjQtJb66RIFezvxobRcLCwpZ8Z9SopCF4juMM6PK4aZCQOudzQro7TLu0m1qyMocZYlNXGNatElSUuG1gN7aY4ysJHFgZBGiCavh1iFNr'
        'KqLiHyqQrg0DYeW9WtdnCSrwsFKtjnTZdBqszVooRTjx6CI7EdwCS5xEKMIqvOo6XgOhXESTNFd0DJDi0ajj771TzYDGXzyKJAQKbVgcPEBqZ')
# the 28 finished showroom cars of the modkit as its "Copy look for PS5" gives them: id, class, year, size, colour, paint
SHOWROOM = [
    ('dune-king-v8', 'SUV', 2004, [506, 219, 187, 297, 164], '#eeeeea', 'gloss'), ('sand-hauler-shas', 'SUV', 2010, [550, 203, 196, 318, 152], '#b7a482', 'gloss'),
    ('big-box-03', 'SUV', 2003, [480, 260, 228, 313, 186], '#f0b400', 'gloss'), ('trail-boss-12', 'Offroad', 1992, [364, 187, 197, 242, 140], '#a5281e', 'gloss'),
    ('dune-king-98', 'SUV', 1998, [500, 212, 187, 297, 159], '#0d0e10', 'gloss'), ('sand-hauler-wagon', 'SUV', 2014, [503, 203, 199, 273, 152], '#eceae3', 'gloss'),
    ('american-muscle-71', 'Muscle', 1971, [490, 209, 133, 276, 174], '#ff5a2e', 'candy'), ('v12-goblin', 'Super', 0, [465, 223, 119, 266, 173], '#6fd11e', 'pearl'),
    ('sports-car-57', 'Sports classic', 1957, [454, 183, 133, 275, 155], '#43c3b8', 'gloss'), ('prototipo-speciale-95', 'Super', 1995, [451, 218, 131, 275, 161], '#ffc414', 'gloss'),
    ('car-concept', 'Super', 2024, [436, 272, 131, 280, 196], '#d50000', 'gloss'), ('hot-rod-33', 'Muscle', 1933, [423, 198, 166, 302, 158], '#c4122f', 'candy'),
    ('group-a-89', 'Sports', 1989, [390, 193, 137, 245, 143], '#123f9f', 'metallic'), ('kiri-86', 'Sports classic', 1986, [432, 176, 132, 246, 142], '#f2f1ec', 'gloss'),
    ('classic-suv-60s', 'SUV', 1966, [460, 222, 196, 261, 155], '#7cbcd2', 'gloss'), ('british-compact-67', 'Compact', 1967, [312, 149, 132, 202, 125], '#0d5232', 'gloss'),
    ('lightbody-pickup-85', 'SUV', 1985, [493, 214, 193, 290, 157], '#0b0b0e', 'pearl'), ('city-compact-95', 'Compact', 1995, [389, 194, 144, 242, 144], '#ff6fae', 'pearl'),
    ('midsize-sedan-80s', 'Sedan', 1984, [498, 183, 136, 265, 147], '#b08d57', 'metallic'), ('american-sedan-80', 'Sedan', 1980, [494, 198, 138, 265, 154], '#5e1020', 'metallic'),
    ('light-pickup-90s', 'SUV', 1993, [528, 211, 205, 301, 145], '#12939f', 'metallic'), ('turbo-75', 'Sports classic', 1975, [429, 189, 164, 227, 153], '#a3121b', 'gloss'),
    ('rally-evo-93', 'Sports', 1993, [390, 170, 171, 246, 137], '#f4f3ee', 'gloss'), ('rotary-93', 'Sports', 1993, [430, 204, 126, 242, 151], '#1f4e9c', 'metallic'),
    ('grand-tourer-17', 'Sports', 2017, [474, 215, 122, 279, 168], '#1f4f8f', 'metallic'), ('wind-99', 'Super', 1999, [439, 195, 119, 277, 161], '#aeb3ba', 'metallic'),
    ('sixteen-10', 'Super', 2010, [446, 204, 122, 270, 168], '#a3121b', 'metallic'), ('fastback-67', 'Muscle', 1967, [461, 200, 135, 273, 165], '#5d6873', 'pearl')]
# the 85 rim designs of the modkit (modkit/garage/rim_shapes.py DESIGNS) and their own number of spokes
DESIGNS = dict((k, int(n)) for k, n in (x.split(':') for x in (
    'five:5 steel:10 dial:9 leaf:5 petal:7 ralsteel:6 vent:12 split:5 ten:10 twin:5 y:5 fine:14 hollow:5 blade:7 twenty:10 fan:15 crown:7 silver:6 diamond:10 '
    'flow:6 coin:1 slot:5 mag:5 moon:1 trim:5 drag:5 deep:6 mesh:16 three:3 twelve:12 honey:1 saw:8 square:4 turbine:9 turbofan:18 cheese:10 rally:8 lock:10 '
    'track:6 mono:7 bead:8 work:8 trail:6 desert:5 rock:5 aero:16 eco:5 eturb:10 aerofive:5 flush:5 skull:5 claw:5 web:8 lightning:5 gear:6 propeller:3 '
    'twist:12 record:1 sun:14 float:5 double:5 hearts:5 flower:6 butterfly:4 lace:10 daisy:12 crystal:8 star:5 snow:6 comet:5 orbit:3 nova:8 halo:5 wire:48 '
    'lacewire:32 low:72 bat:5 core:6 kart:4 dbead:6 dsteel:6 dcut:6 dslot:8 dhub:5 dheavy:8').split()))


def look_of(sid, k, y, s, colour, paint, **more):
    d = {'v': 1, 'n': sid.replace('-', ' ').title(), 'id': sid, 'k': k, 'y': y, 's': s, 'p': [colour, paint], 'r': {'d': '', 'n': 0, 'm': 'own'},
         'h': 0, 'w': 100, 'o': 0, 'pl': ''}
    d.update(more)
    return d


def taken(pick):
    e = nv.pick_entry(pick) if pick else None
    return e is not None and not e.get('refused')


# ---------------------------------------------------------------------------------------------------------------- A
def codes():
    print('-- A the code: read back, and refused in words')
    d = L.read(MADE)
    check(d['n'] == 'American Muscle ’71' and d['id'] == 'american-muscle-71' and d['r'] == {'d': 'mesh', 'n': 12, 'm': 'design'}
          and (d['h'], d['w'], d['o'], d['pl']) == (-5, 115, 3, 'VIP 77') and d['p'] == ['#ff2a8a', 'chrome'], 'A the code the modkit made reads back', d)
    one = look_of(*SHOWROOM[0])
    check(L.read(encode(one)) == one and L.read('  ' + encode(one)[:30] + '\n' + encode(one)[30:]) == one, 'A a made code reads back, also split over two lines')
    code = encode(one)
    swap = code[:20] + ('A' if code[20] != 'A' else 'B') + code[21:]
    big = dict(one, n='x' * 40)
    big['s'] = [1] * 5
    raw = json.dumps(dict(one, n='é' * 3000), separators=(',', ':')).encode()          # over 4 KB of JSON inside a short code
    zz = zlib.compress(raw, 9)
    cases = {'one letter changed': (swap, 'look_damaged'), 'cut short': (code[:-6], 'look_damaged'), 'a letter not of the code': (code[:-1] + '!', 'look_damaged'),
             'head only': (L.HEAD, 'look_damaged'), 'over 4,000 letters': (L.HEAD + '1' * 4001, 'look_too_long'),
             'over 4 KB inside': (number_code(bytes([1]) + (zlib.crc32(zz) & 0xFFFFFF).to_bytes(3, 'big') + zz), 'look_too_long'),
             'a newer layout': (encode(one, first=2), 'look_newer'), 'a newer version': (encode(dict(one, v=2)), 'look_newer'),
             'a field more': (encode(dict(one, gun=1)), 'look_damaged'), 'a field less': (encode({k: v for k, v in one.items() if k != 'pl'}), 'look_damaged'),
             'a colour that is no colour': (encode(dict(one, p=['red', 'gloss'])), 'look_damaged'), 'a name of 41 letters': (encode(dict(one, n='x' * 41)), 'look_damaged'),
             'a height of text': (encode(dict(one, h='5')), 'look_damaged'), 'true as a number': (encode(dict(one, w=True)), 'look_damaged'),
             'no JSON': (number_code(bytes([1]) + (zlib.crc32(zlib.compress(b'{{')) & 0xFFFFFF).to_bytes(3, 'big') + zlib.compress(b'{{')), 'look_damaged'),
             'a list': (encode([1, 2]), 'look_damaged'), 'not text': (None, 'look_damaged')}
    got = {k: refused(c) for k, (c, _) in cases.items()}
    check(all(got[k] == want for k, (_, want) in cases.items()), 'A %d damaged, oversized and newer codes: each refused with its one short code' % len(cases),
          {k: v for k, v in got.items() if v != cases[k][1]})
    check(refused(encode(big)) == 'ok', 'A a long name and small sizes are a code all the same')
    # every refusal has words in all ten languages of Paste a code (ui/sharehub.locales.js e_<code>)
    text = (HERE.parent / 'ui' / 'sharehub.locales.js').read_text(encoding='utf-8')
    langs = re.findall(r"^  (?:'?)([a-zA-Z-]+)(?:'?):\{", text, re.M)
    blocks = re.split(r"^  (?:'?)[a-zA-Z-]+(?:'?):\{", text, flags=re.M)[1:]
    want = ('e_look_damaged', 'e_look_too_long', 'e_look_newer', 'e_look_refused')
    check(len(langs) == 10 and all(all(k + ':' in b for k in want) for b in blocks), 'A every refusal in words, in the 10 languages', langs)
    # the paste box: a look code is a car card; a damaged one a card that says why; words round it are no wrong code
    r = share_route.detect(None, 'my car: ' + MADE + ' :)')
    it = r['items']
    check(len(it) == 1 and it[0]['kind'] == 'car' and it[0]['read']['look']['choices'] and it[0]['read']['pick'] and it[0]['go'] == 'cars' and not it[0]['problem'],
          'A Paste a code: a look code in a message is one car card with its pick', [(x['kind'], x['problem']) for x in it])
    r = share_route.detect(None, MADE[:-4])
    check([(x['kind'], x['problem']) for x in r['items']] == [('bad', 'look_damaged')], 'A Paste a code: a cut look code says it is damaged', r['items'])
    r = share_route.detect(None, MADE + '\n' + encode(look_of(*SHOWROOM[5])))
    check([x['read']['id'] for x in r['items']] == ['phoenix', 'hellion'], 'A two look codes: two cards, in their order', [x['read']['id'] for x in r['items']])


# ---------------------------------------------------------------------------------------------------------------- B
EYE = {'dune-king-v8': 'hellion', 'dune-king-98': 'hellion', 'sand-hauler-wagon': 'hellion', 'sand-hauler-shas': 'rebel', 'lightbody-pickup-85': 'rebel',
       'light-pickup-90s': 'rebel', 'big-box-03': 'patriot3', 'trail-boss-12': 'crawler', 'american-muscle-71': 'phoenix', 'v12-goblin': 'furia',
       'sports-car-57': 'coquette2', 'prototipo-speciale-95': 'cheetah2', 'car-concept': 'italirsx', 'hot-rod-33': 'hustler', 'group-a-89': 'blista2',
       'rally-evo-93': 'blista2', 'city-compact-95': 'blista2', 'british-compact-67': 'blista2', 'kiri-86': 'futo', 'classic-suv-60s': 'riataclassic',
       'midsize-sedan-80s': 'grouse', 'american-sedan-80': 'emperor', 'turbo-75': 'cometretro', 'rotary-93': 'penumbraff', 'grand-tourer-17': 'carbonizzare',
       'wind-99': 'zorrusso', 'sixteen-10': 'thrax', 'fastback-67': 'gauntlet5'}


def showroom():
    print('-- B the closest car of every finished showroom car')
    check(len(L.cars()) >= 150 and len(SHOWROOM) == 28, 'B four-wheel road cars with a build: %d' % len(L.cars()))
    picks = bad = 0
    for row in SHOWROOM:
        c = L.card(encode(look_of(*row)))
        ch = c['look']['choices']
        check(len(ch) == 8 and len({x['id'] for x in ch}) == 8 and ch[0]['id'] == EYE[row[0]] == c['id'], 'B %s: 8 cars, the one chosen by eye first' % row[0], [x['id'] for x in ch])
        for x in ch:
            picks += 1
            if not (taken(x['pick']) and x['pick'].startswith(x['id'] + '|') and any(y['k'] == 'colour' for y in x['came'])):
                bad += 1
                print('    no pick', row[0], x['id'], x['pick'], x['left'])
        check(any(y['k'] == 'rimsOwn' for y in ch[0]['left']), 'B %s: its own wheels stay, and the card says so' % row[0])
    check(bad == 0, 'B every one of %d choices has a pick that pick_entry takes, with a colour' % picks, bad)
    # the colour: near where the game has a near one, never a grey for a strong colour
    hexes = [L.colour_for(h, nv.catalog_data()['offer']['blista2']['hash']) for h in ('#ff6fae', '#d50000', '#0d0e10', '#f0b400')]
    check(hexes[1][1] in ('Red', 'Formula Red', 'Candy Red') and [x[1] for x in hexes][2:] == ['Black', 'Taxi Yellow'] and L.distance('#ff6fae', hexes[0][2]) < L.distance('#ff6fae', '#808080')
          and hexes[0][1] not in ('Dark Silver', 'White', 'Black'), 'B colours: red, black, yellow as they are; pink never a grey', [x[1] for x in hexes])
    check(L.finish_for('candy')[1] == 'Premium Metallic' and L.finish_for('galaxy')[1] == 'Medium Flake Glitter' and L.finish_for('anything')[1] == 'Gloss'
          and all(L.finish_for(p)[0] for p in L.FINISH_OF), 'B paint types: every one a finish of the game, an unknown one Gloss')


# ---------------------------------------------------------------------------------------------------------------- C
def designs():
    print('-- C every rim design, the height and the wheels')
    check(len(DESIGNS) == 85 and set(DESIGNS) == set(L.RIM_OF), 'C 85 designs, each with a rim of the game', set(DESIGNS) ^ set(L.RIM_OF))
    base = look_of(*SHOWROOM[6])
    bad = []
    for d, n in DESIGNS.items():
        rim = L.rim_for(d, n)
        x = L.for_car(dict(base, r={'d': d, 'n': n, 'm': 'design'}), 'phoenix')
        if not (rim and taken(x['pick']) and '|r=%08x' % rim['hash'] in x['pick'] and any(y['k'] == 'rims' for y in x['came'])):
            bad.append((d, rim, x['pick'], x['left']))
    check(not bad, 'C all 85 designs give a pick with their rim that pick_entry takes', bad[:5])
    by = [L.rim_for('drawn', n)['m'] for n in (3, 4, 5, 6, 7, 8, 10, 12, 16, 40)] + [L.rim_for('ten', 6)['m'], L.rim_for('mesh', 12)['m']]
    check(by == ['rim_retro_005', 'rim_retro_002', 'rim_street_012', 'rim_race_013', 'rim_donk_019', 'rim_race_028', 'rim_street_035', 'rim_street_036',
                 'rim_street_037', 'rim_donk_036', 'rim_race_013', 'rim_street_045'], 'C a drawn rim and Ten with 6 spokes go by spokes; Mesh keeps its rim', by)
    st = L._steps()
    x = L.for_car(dict(base, h=-60, w=115, o=3), 'buccaneer')          # (its body is 4 cm over the ground)
    f = dict(p.split('=', 1) for p in x['pick'].split('|')[1:])['f'].split(',')
    gap = next(c for c in L.cars() if c['id'] == 'buccaneer')['gap']
    low = max(-40, 2 - gap)
    check(gap == 4 and L.for_car(dict(base, h=-60), 'phoenix')['came'][1] == {'k': 'height', 'cm': -40}, 'C 60 cm lower: 40 on a car with no known gap', gap)
    check(st['suspension'][low] == int(f[1], 16) and any(y['k'] == 'heightHeld' and y['got'] == low for y in x['left']), 'C 60 cm lower is held at %d cm (the car\'s ground gap less 2)' % low, x['left'])
    f = dict(p.split('=', 1) for p in L.for_car(dict(base, w=115, o=3), 'phoenix')['pick'].split('|')[1:])['f'].split(',')
    check(int(f[1], 16) == st['wheel_size'][6] and int(f[2], 16) == st['wheel_spacing'][3], 'C wheels 115 % on the Phoenix (wheels of 32 cm): the size word +6; poke 3 cm: spacing 3', f)
    x = L.for_car(dict(base, w=101, o=0, h=0), 'phoenix')
    check(x['pick'].count(',') == 0 and not any(y['k'] in ('size', 'poke', 'height') for y in x['came']), 'C wheels 101 % and no poke, no height: nothing of them goes on', x['pick'])


# ---------------------------------------------------------------------------------------------------------------- D
def save_files(folder):
    if folder:
        out = sorted(Path(folder).glob('SARC*')) + sorted(Path(folder).glob('save*'))
    else:
        out = sorted(glob.glob(os.path.expanduser('~/GTA6SaveEditor/consoles/*/sessions/*/dec/*/SARC*')), key=os.path.getmtime, reverse=True)
    return [Path(f) for f in out if os.path.getsize(f) > 100000][:24]      # (2026-12-28: six were not enough: a save whose phone list is full, or that has the car, does not count)


def saves(folder):
    print('-- D one look written into real saves (in memory) and read back')
    c = L.card(MADE)
    want = nv.pick_entry(c['pick'])['build']['parts']
    ch = c['look']['choices'][0]
    words = {y['k']: y for y in ch['came']}
    check(set(words) == {'rims', 'plate', 'colour', 'height', 'size', 'poke', 'finish'} and not ch['left'], 'D the made code: everything came along', ch)
    st = L._steps()
    look = L.read(MADE)
    rim = L.rim_for('mesh', 12)['hash']
    done = 0
    for f in save_files(folder):
        b = f.read_bytes()
        try:
            cars = nv.save_cars(b)
        except Exception:  # noqa: BLE001 - a save this editor can't read
            continue
        if any(x['id'] == c['id'] for x in cars):
            continue
        try:
            nb, log = nv.add_phone_cars(b, [c['pick']])           # the writer's own check (_verify_add) runs inside
        except money.SaveError as e:
            check(str(e) == 'phone_full', 'D %s: the pick goes in, or the phone list is full' % f.name, e)       # (a full list: the next save)
            continue
        after = nv.save_cars(nb)
        new = [x for x in after if x not in cars]
        got = nv.car_look(nb, new[0]['look']) if len(new) == 1 and new[0]['look'] else None
        parts = nv.look_parts(got['parts']) if got else []
        check(len(after) == len(cars) + 1 and log['added'] == [c['id']] and new[0]['id'] == c['id'], 'D %s: one car more, the %s' % (f.name, c['id']), log.get('added'))
        check(got and rim in parts and int(words['colour'] and ch['pick'].split('f=')[1].split(',')[0], 16) in parts
              and st['suspension'][look['h']] in parts and st['wheel_size'][6] in parts and st['wheel_spacing'][3] in parts,
              'D %s: read back with its rim, colour, height, wheel size and poke' % f.name)
        check(got and [p for p in parts] == [p & 0xffffffff for p in want if p & 0xffffffff not in nv.PLATE_TEXT_WORDS], 'D %s: exactly the parts of the pick (the finish in them)' % f.name)
        check(new[0]['plate'].split() == ['VIP', '77'], 'D %s: the plate' % f.name, new[0]['plate'])
        check(hash(f.read_bytes()) == hash(b), 'D %s: nothing written to disk' % f.name)
        done += 1
        if done >= 5:
            break
    check(done >= 5, 'D written into 5 saves', done)


if __name__ == '__main__':
    codes()
    showroom()
    designs()
    saves(sys.argv[1] if len(sys.argv) > 1 else None)
    print('modkitlook: %d passed, %d failed' % (OK, BAD))
    sys.exit(1 if BAD else 0)
