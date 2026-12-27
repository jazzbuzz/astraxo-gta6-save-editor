# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
"""2026-12-27 Trial, the look of a modkit car (the owner: "Yes, build it"). The Astra XO Modkit makes new 3D cars for the PC game; such a
car can never travel in a save. Its "Copy look for PS5" gives a short code (XOMOD1-) of the few facts that can: the body colour and paint
type, the rims, the height, the wheel size and poke, the plate. Here that code is read and the closest real GTA car is offered with that
look, as a normal pick of neon_vehicles.pick_entry, so it goes into a save and to a PS5 like any pasted car. Nothing here writes a save.

  read(code)         the look in a code, or FeatureError look_damaged / look_too_long / look_newer (never a traceback)
  match(look, base)  {'choices': [8 closest cars, each with its own pick and what came along], ...}; base: a car id to put first
  card(code)         what Paste a code shows: the answer sharecodes.read gives for a car, plus 'look'
  find(text)         [(where, end, code)] of the look codes in a pasted text

The code: XOMOD1- and base62 (0-9A-Za-z) of the bytes 01, the low 3 bytes of the CRC-32 of what follows, and zlib of compact JSON."""
import functools
import json
import math
import os
import re
import zlib

import car_editor
import neon_vehicles as nv
import wraps
from sgx import featurelib as fl

HEAD = 'XOMOD1-'
DIGITS = '0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz'
MOST_LETTERS, MOST_JSON = 4000, 4096
FIND = re.compile(r'(?<![0-9A-Za-z])XOMOD1-[0-9A-Za-z]+')
HEX6 = re.compile(r'#[0-9a-f]{6}')
CHOICES = 8
TAXI_YELLOW = (0x79b22037, 'Taxi Yellow', '#f2b600')
# a factory colour of the base car comes in only when its name says the colour and the swatch agrees (the lead looked at all of them)
MAKER_WORDS = ('Chalk', 'Powder', 'Yacht', 'Canary', 'Amber', 'Mandarin', 'Lime', 'Red', 'Navy', 'Gunmetal', 'Poly', 'Vice', 'Blossom', 'Torero')


def _err(code, detail=None):
    return fl.FeatureError(code, detail)


# ---------------------------------------------------------------- reading the code
def find(text):
    return [(m.start(), m.end(), m.group(0)) for m in FIND.finditer(text or '')] if isinstance(text, str) else []


def _int(v, lo, hi):
    return type(v) is int and lo <= v <= hi


def _text(v, most, form=None):
    return isinstance(v, str) and len(v) <= most and (form is None or re.fullmatch(form, v) is not None)


def _checked(d):
    """True when every field of a look is there, of its kind and in its range, and nothing else is."""
    r = d.get('r')
    return (set(d) == {'v', 'n', 'id', 'k', 'y', 's', 'p', 'r', 'h', 'w', 'o', 'pl'} and _text(d['n'], 40) and _text(d['id'], 60, r'[a-z0-9._-]*')
            and _text(d['k'], 24) and (d['y'] == 0 or _int(d['y'], 1880, 2100)) and isinstance(d['s'], list) and len(d['s']) == 5
            and all(_int(x, 0, 3000) for x in d['s']) and isinstance(d['p'], list) and len(d['p']) == 2 and _text(d['p'][0], 7, HEX6.pattern)
            and _text(d['p'][1], 24, r'[a-z0-9_]*') and isinstance(r, dict) and set(r) == {'d', 'n', 'm'} and _text(r['d'], 24, r'[a-z0-9_]*')
            and _int(r['n'], 0, 100) and r['m'] in ('design', 'own', 'native') and _int(d['h'], -200, 300) and _int(d['w'], 20, 400)
            and _int(d['o'], -100, 100) and _text(d['pl'], 12))


def read(code):
    """The look in a code (a dict), or FeatureError: look_too_long, look_damaged (not ours, cut, a letter changed), look_newer."""
    text = re.sub(r'\s+', '', code) if isinstance(code, str) else ''
    if len(text) > MOST_LETTERS:
        raise _err('look_too_long')
    if not text.startswith(HEAD) or len(text) < len(HEAD) + 8 or any(c not in DIGITS for c in text[len(HEAD):]):
        raise _err('look_damaged')
    n = 0
    for c in text[len(HEAD):]:
        n = n * 62 + DIGITS.index(c)
    raw = n.to_bytes((n.bit_length() + 7) // 8, 'big')
    if len(raw) < 6 or int.from_bytes(raw[1:4], 'big') != zlib.crc32(raw[4:]) & 0xFFFFFF:
        raise _err('look_damaged')
    if raw[0] != 1:                      # a later layout of the code
        raise _err('look_newer')
    unzip = zlib.decompressobj()
    try:
        data = unzip.decompress(raw[4:], MOST_JSON)
        if unzip.unconsumed_tail or not unzip.eof:
            raise _err('look_too_long' if unzip.unconsumed_tail else 'look_damaged')
        d = json.loads(data.decode('utf-8'))
    except (zlib.error, UnicodeDecodeError, ValueError, RecursionError):
        raise _err('look_damaged') from None
    if not isinstance(d, dict) or type(d.get('v')) is not int:
        raise _err('look_damaged')
    if d['v'] != 1:
        raise _err('look_newer')
    if not _checked(d):
        raise _err('look_damaged')
    return d


# ---------------------------------------------------------------- the cars and their measures
def _json(name):
    with open(os.path.join(nv._base(), 'neon', name), 'rb') as f:
        return json.loads(f.read())


def _year(name):
    m = re.search(r"['\u2019](\d\d)\b", name or '')
    return ((1900 if int(m[1]) > 28 else 2000) + int(m[1])) if m else 2018


@functools.lru_cache(maxsize=1)
def cars():
    """The four-wheel road cars with a build of the game (one per model, no one-off or police car): [{id, name, class, hash, base, track,
    height, radius, gap, year}], in cm. The measures are the joints of engine/neon/car_geometry.json."""
    geo, gaps = _json('car_geometry.json')['cars'], _json('stance.json').get('gaps') or {}
    out = []
    for i, m in nv.catalog_data()['offer'].items():
        c = geo.get('%08x' % m['hash'])
        if i != m['id'] or m.get('base') or m.get('variant') or m.get('unique_of') or not m.get('road') or (m.get('build') or {}).get('air') or c is None:
            continue
        J = c['J']
        w = [J.get('wheel_' + k) for k in ('lf', 'rf', 'lr', 'rr')]
        if None in w or nv.body_kind(m) in ('motorcycle', 'bicycle', 'boat', 'plane', 'helicopter'):
            continue
        out.append({'id': i, 'name': nv._name(m), 'class': m.get('class') or '', 'hash': m['hash'], 'base': abs(w[2][2] - w[0][2]),
                    'track': abs(w[0][0] - w[1][0]), 'height': max(p[1] for p in J.values()) - c['g'], 'radius': max(10.0, w[0][1] - c['g']),
                    'gap': gaps.get('%08x' % m['hash']), 'year': _year(nv._name(m))})
    return out


# class of our car -> {class of the game: cost}; a class not named costs 3
NEAR = {'Muscle': {'Muscle': 0, 'Coupe': .8, 'Sports classic': .8, 'Sports': 1.2, 'Sedan': 1.4},
        'SUV': {'SUV': 0, 'Off-road': .3, 'Pickup': .8, 'Van': 1.6}, 'Offroad': {'Off-road': 0, 'SUV': .3, 'Pickup': .5},
        'Super': {'Super': 0, 'Sports': .7, 'Sports classic': 1}, 'Sports': {'Sports': 0, 'Coupe': .5, 'Super': .8, 'Sports classic': .8, 'Compact': .9, 'Sedan': 1},
        'Sports classic': {'Sports classic': 0, 'Sports': .6, 'Muscle': .8, 'Coupe': .8}, 'Compact': {'Compact': 0, 'Sedan': .9, 'Coupe': 1},
        'Sedan': {'Sedan': 0, 'Coupe': .8, 'Compact': 1}}
NEAR['Sport'] = NEAR['Sports']
# our own showroom cars, chosen by eye from the pictures of both (the lead, 2026-12-27): the first in the list, then the scored ones
BY_EYE = {'sand-hauler-wagon': 'hellion', 'oasis': 'hellion', 'palace-box': 'hellion', 'sand-hauler': 'rebel', 'sand-hauler-shas': 'rebel',
          'sand-hauler-double': 'rebel', 'lightbody-pickup-85': 'rebel', 'light-pickup-90s': 'rebel', 'big-box-03': 'patriot3', 'trail-boss-12': 'crawler',
          'american-muscle-71': 'phoenix', 'v12-goblin': 'furia', 'sports-car-57': 'coquette2', 'prototipo-speciale-95': ('infernus2', 'cheetah2'),
          'car-concept': 'italirsx', 'hot-rod-33': 'hustler', 'group-a-89': 'blista2', 'rally-evo-93': 'blista2', 'city-compact-95': 'blista2',
          'british-compact-67': 'blista2', 'kiri-86': 'futo', 'classic-suv-60s': 'riataclassic', 'midsize-sedan-80s': 'grouse', 'american-sedan-80': 'emperor',
          'turbo-75': 'cometretro', 'rotary-93': 'penumbraff', 'grand-tourer-17': 'carbonizzare', 'wind-99': 'zorrusso', 'mid-v8-20': 'zorrusso',
          'papaya-15': 'zorrusso', 'sixteen-10': 'thrax', 'fastback-67': 'gauntlet5'}


def _by_eye(sid):
    if sid.startswith('dune-king'):
        return ('hellion',)
    x = BY_EYE.get(sid) or ('rebel' if sid.endswith('-pickup') else None)
    return () if x is None else (x,) if isinstance(x, str) else x


def score(look, car):
    """How far a car of the game is from the look's car (0 is the same): class, wheelbase, track, height and year."""
    length, width, height, base, track = look['s']
    d = NEAR.get(look['k'], {}).get(car['class'], 0 if look['k'] == car['class'] else 3)
    d += abs(base - car['base']) / 22 if base else 0
    d += abs(track - car['track']) / 16 if track else 0
    d += abs(height - 22 - car['height']) / 30 if height else 0
    d += min(abs(look['y'] - car['year']), 45) / 18 if look['y'] else 0
    return d


def closest(look, base=None, n=CHOICES):
    """The ids of the n closest cars: a car named by base, a model id as the car's name, our own showroom car's pick by eye, then by score."""
    every = {c['id']: c for c in cars()}
    first = [base] if base in every else []
    name = (look['n'] or '').strip().lower()
    first += [name] if name in every else []
    first += [x for x in _by_eye(look['id']) if x in every][:1]
    rest = sorted(every.values(), key=lambda c: (score(look, c), c['id']))
    out = []
    for i in first + [c['id'] for c in rest]:
        if i not in out:
            out.append(i)
    return out[:n]


# ---------------------------------------------------------------- colour
def _lab(hexc):
    """CIE Lab (D65) of '#rrggbb'."""
    def lin(v):
        v /= 255
        return v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4
    r, g, b = (lin(int(hexc[k:k + 2], 16)) for k in (1, 3, 5))
    x, y, z = (r * .4124 + g * .3576 + b * .1805) / .95047, r * .2126 + g * .7152 + b * .0722, (r * .0193 + g * .1192 + b * .9505) / 1.08883
    f = lambda t: t ** (1 / 3) if t > .008856 else 7.787 * t + 16 / 116      # noqa: E731
    return 116 * f(y) - 16, 500 * (f(x) - f(y)), 200 * (f(y) - f(z))


def distance(a, b):
    """How far two colours are apart in Lab; for a colour of the look with chroma over 20 its hue and its strength count double, so a pink
    never becomes a grey or a white."""
    L1, a1, b1 = _lab(a)
    L2, a2, b2 = _lab(b)
    c1, c2 = math.hypot(a1, b1), math.hypot(a2, b2)
    dh2 = max(0.0, (a1 - a2) ** 2 + (b1 - b2) ** 2 - (c1 - c2) ** 2)
    k = 2 if c1 > 20 else 1
    return math.sqrt((L1 - L2) ** 2 + k * k * ((c1 - c2) ** 2 + dh2))


NEAR_COLOUR = 18          # a Lab distance under this is "close"; over it the card says the game has no nearer one


@functools.lru_cache(maxsize=1)
def _colours():
    """[(word, name, swatch, place)] of the main colours any car takes, and the factory colours of MAKER_WORDS (a car's own only)."""
    d = wraps.load() or {}
    home = car_editor.load()['home']
    out = []
    for w, x in (d.get('w') or {}).items():
        word, place = int(w, 16), home.get(int(w, 16))
        if not (len(x) > 3 and HEX6.fullmatch(x[3] or '')):
            continue
        if place == 'paint1_colour' and wraps.known_colour(0, word):
            out.append((word, x[0] or '', x[3], place))
        elif place == 'manufacturer_paint' and x[0] in MAKER_WORDS:
            out.append((word, x[0], x[3], place))
    if home.get(TAXI_YELLOW[0]) == 'paint1_colour' and all(c[0] != TAXI_YELLOW[0] for c in out):
        out.append(TAXI_YELLOW + ('paint1_colour',))
    return out


def colour_for(hexc, model):
    """(word, name, swatch, close) of the colour of the game nearest to hexc that a car of `model` takes."""
    ok = [c for c in _colours() if c[3] == 'paint1_colour' or car_editor.own(model, c[0])]
    word, name, sw, _ = min(ok, key=lambda c: (distance(hexc, c[2]), c[0]))
    return word, name, sw, distance(hexc, sw) < NEAR_COLOUR


# ---------------------------------------------------------------- paint type: our paint ids -> the 18 finishes of the game (wraps.json)
FINISH_OF = {}
for _names, _fin in (('gloss', 'Gloss'), ('metallic anodized titanium hammered', 'Solid Metallic'), ('candy lipstick', 'Premium Metallic'),
                     ('matte velvet camo digicamo desertcamo urbancamo brick tread', 'Solid Matte'),
                     ('satin carbon forged snake leopard zebra tiger cow dragon', 'Solid Satin'), ('pearl pinkpearl ice mermaid pearls', 'Pearlescent'),
                     ('chrome blackchrome colourchrome mirror pinkchrome gold rosegold', 'Chrome'), ('brushed brushedgold satinchrome copper bronze diamond', 'Brushed Metal'),
                     ('metalflake diamonddust', 'Fine Flake Glitter'), ('glitter pinkglitter galaxy', 'Medium Flake Glitter'), ('bigglitter', 'Large Flake Glitter'),
                     ('hologram chameleon unicorn flip sunset ocean oil', 'Flip')):
    for _n in _names.split():
        FINISH_OF[_n] = _fin


@functools.lru_cache(maxsize=1)
def _finishes():
    return {name: int(w, 16) for w, name, *_ in (wraps.load() or {}).get('finishes') or ()}


def finish_for(paint):
    """(word, name) of the finish of the game for one of our paint ids; anything we do not know is Gloss."""
    name = FINISH_OF.get(paint, 'Gloss')
    return _finishes().get(name), name


# ---------------------------------------------------------------- rims: our designs -> rims of the game, chosen by eye from the pictures of both
# S street, R race, M muscle, H high end, else the family as the model's name says it; a lowrider rim by its name in the game
RIM_OF = {'aero': 'R042', 'aerofive': 'H001', 'bat': 'donk_015', 'bead': 'S030', 'blade': 'donk_027', 'butterfly': 'donk_046', 'cheese': 'offroad_006',
          'claw': 'donk_009', 'coin': 'hotrod_001', 'comet': 'donk_012', 'core': 'retro_008', 'crown': 'offroad_031', 'crystal': 'offroad_032', 'daisy': 'donk_037',
          'dbead': 'offroad_022', 'dcut': 'S022', 'deep': 'S024', 'desert': 'M020', 'dheavy': 'offroad_005', 'dhub': 'offroad_013', 'dial': 'M037',
          'diamond': 'offroad_001', 'double': 'H007', 'drag': 'M012', 'dslot': 'donk_014', 'dsteel': 'M044', 'eco': 'H043', 'eturb': 'donk_025', 'fan': 'donk_035',
          'fine': 'S037', 'five': 'S012', 'float': 'S017', 'flow': 'donk_033', 'flower': 'H023', 'flush': 'hotrod_006', 'gear': 'offroad_036', 'halo': 'M012',
          'hearts': 'donk_046', 'hollow': 'H003', 'honey': 'S044', 'kart': 'retro_002', 'lace': 'offroad_035', 'lacewire': 'hotrod_017', 'leaf': 'retro_013',
          'lightning': 'H018', 'lock': 'R030', 'low': 'Davis Crossed Wires Tri-Wing', 'mag': 'M008', 'mesh': 'S045', 'mono': 'S039', 'moon': 'hotrod_011',
          'nova': 'donk_021', 'orbit': 'donk_006', 'petal': 'M027', 'propeller': 'donk_004', 'rally': 'retro_017', 'ralsteel': 'M045', 'record': 'hotrod_012',
          'rock': 'offroad_023', 'saw': 'donk_023', 'silver': 'H043', 'skull': 'donk_015', 'slot': 'M019', 'snow': 'H013', 'split': 'H009', 'square': 'retro_009',
          'star': 'H004', 'steel': 'S001', 'sun': 'donk_022', 'ten': 'S035', 'three': 'retro_005', 'track': 'R013', 'trail': 'offroad_021', 'trim': 'hotrod_009',
          'turbine': 'donk_034', 'turbofan': 'donk_042', 'twelve': 'S036', 'twenty': 'H027', 'twin': 'S019', 'twist': 'donk_029', 'vent': 'retro_027',
          'web': 'retro_026', 'wire': 'Davis Straight Wire Rims', 'work': 'hotrod_021', 'y': 'S038'}
# the designs that follow the number of spokes: with another number than their own, the rim goes by spokes
BY_SPOKES_TOO = {'five': 5, 'ten': 10, 'twelve': 12, 'twenty': 10, 'fine': 14, 'track': 6, 'deep': 6, 'lock': 10, 'rally': 8}
SPOKES = ((3, 'retro_005'), (4, 'retro_002'), (5, 'S012'), (6, 'R013'), (7, 'donk_019'), (8, 'R028'), (10, 'S035'), (13, 'S036'), (16, 'S037'), (999, 'donk_036'))
FAMILY = {'S': 'street', 'R': 'race', 'M': 'muscle', 'H': 'highend'}


def _rim_model(short):
    m = re.fullmatch(r'([SRMH])(\d{3})', short)
    return 'rim_%s_%s' % (FAMILY[m[1]], m[2]) if m else 'rim_' + short


def rim_for(design, spokes):
    """The rim of the game for one of our designs: {hash, m, name}, or None."""
    short = RIM_OF.get(design)
    if short is None or (design in BY_SPOKES_TOO and spokes and spokes != BY_SPOKES_TOO[design]):
        short = next(s for top, s in SPOKES if max(1, spokes or 5) <= top)
    rd = nv.rims_data()
    if short.startswith('Davis'):
        rim = next((r for r in rd['rims'].values() if r.get('name') == short), None)
    else:
        rim = rd['by_m'].get(_rim_model(short))
    return None if rim is None else {'hash': rim['hash'], 'm': rim['m'], 'name': rim.get('name') or rim.get('label') or rim['m']}


# ---------------------------------------------------------------- height and wheels (engine/neon/stance.json)
@functools.lru_cache(maxsize=1)
def _steps():
    out = {}
    for w, x in (_json('stance.json').get('steps') or {}).items():
        out.setdefault(x[0], {})[x[1]] = int(w, 16)
    return out


def _nearest(place, v):
    words = _steps().get(place) or {}
    return min(words.items(), key=lambda kv: (abs(kv[0] - v), kv[0]))[0] if words else None


# ---------------------------------------------------------------- the pick of one car
def _plate(text):
    t = re.sub(r'[^A-Z0-9 ]', '', (text or '').upper()).strip()
    t = re.sub(r' +', ' ', t)
    for x in (t[:8].strip(), t.replace(' ', '')[:8]):
        if x and nv.plate_bytes(x) is not None:
            return x
    return None


def _ok(pick):
    try:
        e = nv.pick_entry(pick)
    except (KeyError, IndexError, TypeError, ValueError):
        return False
    return e is not None and not e.get('refused')


def for_car(look, cid):
    """One choice: the pick of car cid with the look on it, what came along and what could not."""
    car = next(c for c in cars() if c['id'] == cid)
    m = nv.catalog_data()['offer'][cid]
    came, left, opts = [], [], []          # opts: (key, text, what it is): the order of the pick, left off from the end when it is refused
    mode = look['r']['m']
    if mode == 'design':
        rim = rim_for(look['r']['d'], look['r']['n'])
        if rim:
            opts.append(('r', 'r=%08x' % rim['hash'], {'k': 'rims', 'name': rim['name']}))
    else:
        left.append({'k': 'rimsOwn'})
    if look['pl']:
        plate = _plate(look['pl'])
        if plate:
            opts.append(('p', 'p=' + plate, {'k': 'plate', 'text': plate}))
        else:
            left.append({'k': 'plate', 'text': look['pl']})
    word, name, sw, near = colour_for(look['p'][0], m['hash'])
    f = [('colour', word, {'k': 'colour', 'name': name, 'hex': sw, 'mine': look['p'][0], 'near': near})]
    h = max(-40, min(40, look['h']))
    if car['gap'] is not None:
        h = max(h, 2 - int(car['gap']), -40)
    if h != look['h']:
        left.append({'k': 'heightHeld', 'cm': look['h'], 'got': h})
    if h:
        f.append(('height', _steps()['suspension'].get(h), {'k': 'height', 'cm': h}))
    grow = (look['w'] - 100) / 100 * car['radius']
    if abs(grow) >= 1:
        v = _nearest('wheel_size', grow)
        f.append(('size', _steps()['wheel_size'][v], {'k': 'size', 'cm': v}))
    if look['o'] >= 1:
        v = _nearest('wheel_spacing', min(10, look['o']))
        f.append(('poke', _steps()['wheel_spacing'][v], {'k': 'poke', 'cm': v}))
    opts += [(k, w, what) for k, w, what in f if w is not None]
    fw, fname = finish_for(look['p'][1])
    if fw is not None:
        opts.append(('t', 't=%08x' % fw, {'k': 'finish', 'name': fname}))

    def pick_of(keep):
        rp = [x[1] for x in keep if x[0] in ('r', 'p')]
        fs = ['%08x' % x[1] for x in keep if x[0] not in ('r', 'p', 't')]
        t = [x[1] for x in keep if x[0] == 't']
        return nv.CUSTOM_SEP.join([cid] + rp + (['f=' + ','.join(fs)] if fs else []) + t)

    keep = list(opts)
    if not _ok(pick_of(keep)):
        # refused: leave options off one by one from the end; first one alone, then all from the end on
        alone = next((k for k in range(len(opts) - 1, -1, -1) if _ok(pick_of(opts[:k] + opts[k + 1:]))), None)
        if alone is not None:
            keep = opts[:alone] + opts[alone + 1:]
        else:
            while keep and not _ok(pick_of(keep)):
                keep.pop()
        left += [dict(x[2], off=True) for x in opts if x not in keep]
    came += [x[2] for x in keep]
    pick = pick_of(keep)
    # the same choices as the page's Car Studio keeps them (ui/app.js studioPick makes this very pick of them)
    studio = {k: x[1][2:] for x in keep for k in ('r', 'p', 't') if x[0] == k}
    f = {car_editor.place_of(x[1]): '%08x' % x[1] for x in keep if x[0] not in ('r', 'p', 't')}
    if f:
        studio['f'] = f
    return {'id': cid, 'name': nv._name(m), 'game': nv.game_name(m), 'class': nv._cls(m), 'model': '%08x' % m['hash'], 'pick': pick if _ok(pick) else None,
            'studio': studio, 'came': came, 'left': left, 'score': round(score(look, car), 2)}


def match(look, base=None):
    """The closest cars for a look, each with its own pick. {'name', 'choices': [for_car], 'mine': {colour, paint}}"""
    ids = closest(look, base)
    if not ids:
        raise _err('look_no_car')
    return {'name': look['n'], 'choices': [for_car(look, i) for i in ids], 'mine': {'colour': look['p'][0], 'paint': look['p'][1]}}


def card(code, base=None):
    """The answer sharecodes.read gives for a car, of the first of the closest cars, plus 'look': all choices. Raises FeatureError."""
    look = read(code)
    got = match(look, base)
    first = next((c for c in got['choices'] if c['pick']), got['choices'][0])
    e = nv.pick_entry(first['pick']) if first['pick'] else None
    parts = (e or {}).get('build', {}).get('parts') or ()
    clean = HEAD + re.sub(r'\s+', '', code)[len(HEAD):]
    return {'kind': 'vehicle', 'trial': True, 'code': clean, 'model': first['model'], 'id': first['id'], 'name': first['name'], 'game': first['game'],
            'class': first['class'], 'n': len(parts), 'pick': first['pick'], 'pickWhy': None if first['pick'] else 'look_refused',
            'plate': None, 'placeholder': False, 'notCarried': {'rows': 0, 'plate': False, 'plateWords': 0, 'name': False, 'preset': False},
            'look': {'name': look['n'], 'from': look['id'], 'at': got['choices'].index(first), 'choices': got['choices'], 'mine': got['mine']}}
