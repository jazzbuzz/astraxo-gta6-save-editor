# MODIFIED part of Save Garage 1.56.0 engine/vehicleshare.py (Copyright (C) 2026 NotHGM, GPL-3.0 with the additional
# terms in NOTICE-SaveGarage, https://github.com/NotHGM/save-garage, commit 1ce831edcaab). This is a modified version.
# Ported into Astra XO in 0.8.9 (Trial): the SGV1 vehicle share code, read and written exactly as Save Garage does, so a
# code made here reads in Save Garage and the other way round. What was changed:
#   - only the code part is here (vehicleshare.py lines 75-505: the bits, the builds a code is written against, the car
#     dict, encode, clean, decode) and _code_base (as code_base). Not ported: the .sgvehicle.json file, export (Astra XO's
#     own engine/sharecodes.py car_code reads the car and cleans it the same way), catalogue_check and preview (they need
#     Save Garage 1.56.0's garagemods and garage, which engine/sgx (1.52.0) does not have).
#   - 2026-12-11: ONE rule of catalogue_check is ported after all, share_wrong_part for a car's words (SHARED_SLOTS,
#     _body_owners and _own_words as body_owners and own_words, the loop as wrong_parts): a word that garagemods knows
#     as a body part of other models only. It runs on the garagemods this engine/sgx has (1.55.0's shop slots,
#     garagemods.SHARED, count where that list exists). With 1.52.0's lists it refuses a PART of what Save Garage
#     1.56.0 refuses and never a word 1.56.0 accepts (measured 2026-12-11: no such word on any catalog model; about
#     10,000 (model, word) pairs of 1.56.0's lists are not known here); with 1.56.0's garagemods it gives its answer
#     word for word (engine/test_share_codes.py checks both). Its rules for the rows under a car are not ported: no
#     row of a code is written here.
#   - imports: Save Garage's modules come from engine/sgx: featurelib, garage (1.52.0: J, MODELS, record_words and the
#     slot constants are the same as 1.56.0's), garagedata, garagelooks, garagestock, standoutdata (the same data as
#     1.56.0's), vehiclenames (1.55.0) and vehicleshare_data (1.56.0, unchanged).
#   - garagemods.words (1.56.0) is a plain hex split here (_words): garagestock's parts_hex has no '|' list references.
#   - _Reader reads from a string of bits (the same bits, the same errors; linear time on a long code).
#   - decode turns any other error into share_bad_code (input from strangers: never a traceback); _decode is the
#     original logic.
#   - the docstrings and comments are shortened; the logic is kept line for line, so it can be compared with the original.
# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""Vehicle share codes, SGV1 (Save Garage's format, docs/vehicle-share.md there): one car as a text code to paste in a
chat. Nothing here writes a save.

THE CAR DICT
  model   8 hex   the record's model;  preset  8 hex   OriginalPresets, 00000000 for none
  name    [8 hex, 8 hex]  the phone app's name words (vehiclenames.NAMES), 00000000 for none
  plate   8 characters (A-Z, 0-9, spaces) or the game's placeholder 'BOB  RU' + NUL or space
  words   [8 hex]  the record's part words in their order;  rows  [[item, slot, equipped, quantity]]  rows under the car

THE CODE: SGV1-<base64url>  (a big-endian bit string, then the CRC-32 of b'SGV1' + those bytes)

REFUSED (featurelib.FeatureError, .detail says more where it helps)
  share_empty, share_too_long, share_outfit_code, share_not_code, share_version, share_checksum, share_bad_code,
  share_base_changed, share_unknown_model.
"""
import base64
import difflib
import re
import struct
import zlib

from sgx import featurelib as fl
from sgx import garage as g
from sgx import garagedata as gd
from sgx import garagelooks as gl
from sgx import garagemods as gm
from sgx import garagestock as gs
from sgx import standoutdata as sd
from sgx import vehiclenames as vn
from sgx import vehicleshare_data as vd

VERSION = 1
PREFIX = 'SGV%d' % VERSION
MAX_CODE = 8000                       # characters, after taking out spaces and line breaks (the longest real car: ~1,300)
MAX_WORDS = 1024
MAX_ROWS = 256
MAX_QTY = 0xffff
M32 = 0xffffffff
J = g.J
HEX8 = re.compile(r'[0-9a-fA-F]{8}')
B64 = re.compile(r'[A-Za-z0-9_-]*')
PLATE_ALPHABET = ' 0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ'
PLACEHOLDERS = ('BOB  RU\x00', 'BOB  RU ')            # the game's "no plate", NUL or space last, as records hold it
CAR_KEYS = {'model', 'preset', 'name', 'plate', 'words', 'rows'}
MARKER = 0x41c9fac3                                    # the non-spawnable marker (garage.OMITTED_PARTS)
# slots a car's own row is never at: the property, garage and parking spot slots (as garage._standout_build refuses)
NEVER_SLOTS = frozenset({g.S_PROPERTY, g.S_AMBIENT, g.S_GARAGE, *g.SPOT})
ERRORS = ('share_empty', 'share_too_long', 'share_outfit_code', 'share_not_code', 'share_version', 'share_checksum',
          'share_bad_code', 'share_base_changed', 'share_unknown_model')

WORD_INDEX = {w: i for i, w in enumerate(vd.WORDS)}
ITEM_INDEX = {w: i for i, w in enumerate(vd.ITEMS)}
SUFFIX_INDEX = {s: i for i, s in enumerate(vd.SUFFIXES)}
# word code: a prefix, then the index in vd.WORDS (tiers of 256, 4,096 and 32,768 words), or 111 and the raw word
WORD_TIERS = ((0b0, 1, 8, 0), (0b10, 2, 12, 256), (0b110, 3, 15, 256 + 4096))
ITEM_BITS = 13                                         # 0 and 13 bits for an item of vd.ITEMS (6,844 < 8,192), 1 + raw
SUFFIX_BITS = 7                                        # 0 and 7 bits for a suffix of vd.SUFFIXES (72 < 128)
BASE_NONE, BASE_STOCK, BASE_DONOR, BASE_BUILD = 0, 1, 2, 3
assert len(vd.ITEMS) <= 1 << ITEM_BITS and len(vd.SUFFIXES) <= 1 << SUFFIX_BITS
assert len(vd.WORDS) <= 256 + 4096 + (1 << 15) and len(vn.NAMES) < 128


def _err(code, detail=None):
    e = fl.FeatureError(code)
    if detail:
        e.detail = detail
    return e


def _h(v):
    return '%08x' % (v & M32)


def _words(x):
    """The words of a hex string (garagemods.words for a string without '|' references)."""
    return tuple(int(x[k:k + 8], 16) for k in range(0, len(x), 8))


# ---------------------------------------------------------------- bits
class _Writer:
    def __init__(self):
        self.v, self.n = 0, 0

    def put(self, x, k):
        self.v = (self.v << k) | (x & ((1 << k) - 1))
        self.n += k

    def gamma(self, n):
        """Elias gamma code of n + 1 (n >= 0): as many 0 bits as it has bits less one, then its bits."""
        x = n + 1
        L = x.bit_length()
        self.put(0, L - 1)
        self.put(x, L)

    def data(self):
        pad = -self.n % 8
        return (self.v << pad).to_bytes((self.n + pad) // 8, 'big')


class _Reader:
    # Astra XO: the bits as a '0'/'1' string (Save Garage keeps one big int and shifts it for every read)
    def __init__(self, data):
        self.bits, self.n, self.at = ''.join('{:08b}'.format(c) for c in data), 8 * len(data), 0

    def get(self, k):
        if self.at + k > self.n:
            raise ValueError('bytes missing')
        x = int(self.bits[self.at:self.at + k], 2) if k else 0
        self.at += k
        return x

    def gamma(self):
        z = 0
        while self.get(1) == 0:
            z += 1
            if z > 24:
                raise ValueError('number too large')
        return ((1 << z) | self.get(z)) - 1

    def end(self):
        rest = self.n - self.at
        if rest >= 8 or self.get(rest) != 0:
            raise ValueError('bytes left over')


def _put_word(w, x):
    i = WORD_INDEX.get(x)
    if i is not None:
        for prefix, plen, bits, base in WORD_TIERS:
            if i - base < 1 << bits:
                w.put(prefix, plen)
                w.put(i - base, bits)
                return
    w.put(0b111, 3)
    w.put(x, 32)


def _get_word(r):
    for prefix, plen, bits, base in WORD_TIERS:
        if r.get(1) == 0:
            i = base + r.get(bits)
            if i >= len(vd.WORDS):
                raise ValueError('word index')
            return vd.WORDS[i]
    return r.get(32)


def _word_bits(x):
    i = WORD_INDEX.get(x)
    if i is not None:
        for _, plen, bits, base in WORD_TIERS:
            if i - base < 1 << bits:
                return plen + bits
    return 35


def _gamma_bits(n):
    return 2 * (n + 1).bit_length() - 1


# ---------------------------------------------------------------- the builds a code's words can be written against
def bases(mh):
    """[(kind, key, words)] of the builds Save Garage has for a model, in a fixed order: its garagestock build, its
    garagedata donor, its standout recipes and game configuration looks (key: the preset or look id)."""
    out = []
    d = gs.STOCK.get(mh)
    if d is not None:
        out.append((BASE_STOCK, 0, _words(d['parts_hex'])))
    d = gd.DONORS.get(mh)
    if d is not None:
        ws = g.record_words(bytes.fromhex(d['hex']))
        if ws:
            out.append((BASE_DONOR, 0, tuple(ws)))
    for table in (sd.RECIPES, gl.LOOKS):
        for (m, key), r in sorted(table.items()):
            if m == mh:
                out.append((BASE_BUILD, key, tuple(r['parts'])))
    return out


def _base(mh, kind, key):
    for k, kk, ws in bases(mh):
        if k == kind and (kind != BASE_BUILD or kk == key):
            return ws
    return None


# ------------------------------------------- a part of another car (vehicleshare.catalogue_check: share_wrong_part)
# mod slots whose parts the game shares between models (rims, liveries, aerials, tow hitches): a part of one of these
# from another model's list is no sign of a wrong code (the owner's cars carry such rims and tow hitches)
SHARED_SLOTS = frozenset({'rims', 'livery', 'aerials', 'aerial_mounts', 'towing'}) | frozenset(getattr(gm, 'SHARED', ()))
_BODY_OWNERS = []
_OWN_WORDS = {}


def body_owners():
    """{word: {model}} of the parts of every model's own body slots (garagemods.MODS, not SHARED_SLOTS)."""
    if not _BODY_OWNERS:
        own = {}
        for mh, slots in gm.MODS.items():
            for slot, (opts, stock, _) in slots.items():
                if slot in SHARED_SLOTS:
                    continue
                for w in gm.words(opts) + gm.words(stock):
                    own.setdefault(w, set()).add(mh)
        _BODY_OWNERS.append(own)
    return _BODY_OWNERS[0]


def own_words(mh):
    """Every word Save Garage's lists hold for a model: the options and stock parts of its mod slots, and its builds."""
    if mh not in _OWN_WORDS:
        ws = set()
        for slot in gm.slots(mh).values():
            ws.update(slot['options'])
            ws.update(slot['stock'])
        for _, _, b in bases(mh):
            ws.update(b)
        _OWN_WORDS[mh] = frozenset(ws)
    return _OWN_WORDS[mh]


def wrong_parts(mh, words):
    """The words (ints, in their order) that are a body part of other models only: what Save Garage's import refuses
    as share_wrong_part (it names the first one)."""
    owners, own, out = body_owners(), None, []
    for w in words:
        if w in owners and mh not in owners[w]:
            own = own if own is not None else own_words(mh)
            if w not in own:
                out.append(w)
    return out


def _fingerprint(ws):
    return zlib.crc32(b''.join(struct.pack('<I', w) for w in ws)) & 0xffff


def _diff(base, words):
    """[(copy, delete, [inserted words])] turning base into words, consuming base exactly."""
    out = []
    copy = dele = 0
    ins = []
    for op, a0, a1, b0, b1 in difflib.SequenceMatcher(a=base, b=words, autojunk=False).get_opcodes():
        if op == 'equal':
            if dele or ins:
                out.append((copy, dele, ins))
                copy, dele, ins = 0, 0, []
            copy += a1 - a0
        else:
            dele += a1 - a0
            ins = ins + list(words[b0:b1])
    out.append((copy, dele, ins))
    return out


def _diff_bits(ops):
    return sum(_gamma_bits(c) + _gamma_bits(d) + _gamma_bits(len(i)) + sum(_word_bits(x) for x in i) for c, d, i in ops)


# ---------------------------------------------------------------- the car dict
def _hex8(v, what, code):
    if not isinstance(v, str) or not HEX8.fullmatch(v):
        raise _err(code, what)
    return int(v, 16)


def _plate_ok(p):
    return isinstance(p, str) and len(p) == 8 and (p in PLACEHOLDERS or all(c in PLATE_ALPHABET for c in p))


def check_car(car, code='share_bad_code'):
    """The car dict read strictly -> the same dict, normalised (lower-case hex)."""
    if not isinstance(car, dict) or set(car) - CAR_KEYS or not CAR_KEYS <= set(car):
        raise _err(code, 'fields')
    model = _hex8(car['model'], 'model', code)
    preset = _hex8(car['preset'], 'preset', code)
    name = car['name']
    if not isinstance(name, list) or len(name) != 2:
        raise _err(code, 'name')
    n = [_hex8(x, 'name', code) for x in name]
    if any(x and x not in vn.BY_HASH for x in n):
        raise _err(code, 'name')
    if not _plate_ok(car['plate']):
        raise _err(code, 'plate')
    words, rows = car['words'], car['rows']
    if not isinstance(words, list) or not 1 <= len(words) <= MAX_WORDS:
        raise _err(code, 'words')
    ws = [_hex8(x, 'words', code) for x in words]
    if any(w in (0, M32) for w in ws) or len(set(ws)) != len(ws):
        raise _err(code, 'words')
    if not model:
        raise _err(code, 'model')
    if not isinstance(rows, list) or len(rows) > MAX_ROWS:
        raise _err(code, 'rows')
    rs = []
    for r in rows:
        if not isinstance(r, list) or len(r) != 4 or not isinstance(r[2], bool) or type(r[3]) is not int:
            raise _err(code, 'rows')
        item, slot = _hex8(r[0], 'rows', code), _hex8(r[1], 'rows', code)
        if not item or not slot or slot in NEVER_SLOTS or not 1 <= r[3] <= MAX_QTY:
            raise _err(code, 'rows')
        rs.append([_h(item), _h(slot), r[2], r[3]])
    if len({r[1] for r in rs}) != len(rs):
        raise _err(code, 'rows')
    return {'model': _h(model), 'preset': _h(preset), 'name': [_h(x) for x in n], 'plate': car['plate'],
            'words': [_h(w) for w in ws], 'rows': rs}


# ---------------------------------------------------------------- the code
def encode(car, use_base=True):
    """A car dict -> its code. use_base False writes the words without a build to start from (for measuring)."""
    car = check_car(car)
    mh = int(car['model'], 16)
    m = g.MODELS.get(mh)
    if m is None:
        raise _err('share_unknown_model')
    w = _Writer()
    w.put(mh, 32)
    preset = int(car['preset'], 16)
    w.put(1 if preset else 0, 1)
    if preset:
        w.put(preset, 32)
    n1, n2 = (int(x, 16) for x in car['name'])
    w.put(1 if (n1 or n2) else 0, 1)
    if n1 or n2:
        w.put(vn.INDEX[n1] if n1 else 0, 7)
        w.put(vn.INDEX[n2] if n2 else 0, 7)
    plate = car['plate']
    if plate in PLACEHOLDERS:
        w.put(PLACEHOLDERS.index(plate), 2)
    else:
        w.put(2, 2)
        for c in plate:
            w.put(PLATE_ALPHABET.index(c), 6)
    words = [int(x, 16) for x in car['words']]
    best = (_gamma_bits(len(words) - 1) + sum(_word_bits(x) for x in words), None)
    if use_base:
        for kind, key, base in bases(mh):
            ops = _diff(base, words)
            bits = 2 + (32 if kind == BASE_BUILD else 0) + 16 + _diff_bits(ops)
            if bits < best[0]:
                best = (bits, (kind, key, base, ops))
    if best[1] is None:
        w.put(BASE_NONE, 2)
        w.gamma(len(words) - 1)
        for x in words:
            _put_word(w, x)
    else:
        kind, key, base, ops = best[1]
        w.put(kind, 2)
        if kind == BASE_BUILD:
            w.put(key, 32)
        w.put(_fingerprint(base), 16)
        for c, d, ins in ops:
            w.gamma(c)
            w.gamma(d)
            w.gamma(len(ins))
            for x in ins:
                _put_word(w, x)
    sfx = {J('slotid_vmod_%s_base_%s' % (m['name'], s)) & M32: i for s, i in SUFFIX_INDEX.items()} if m['name'] else {}
    w.gamma(len(car['rows']))
    for item, slot, eq, qty in car['rows']:
        item, slot = int(item, 16), int(slot, 16)
        if item in ITEM_INDEX:
            w.put(0, 1)
            w.put(ITEM_INDEX[item], ITEM_BITS)
        else:
            w.put(1, 1)
            w.put(item, 32)
        if slot in sfx:
            w.put(0, 1)
            w.put(sfx[slot], SUFFIX_BITS)
        elif slot == g.S_TRUNK:
            w.put(0b10, 2)
        elif slot == g.S_REGISTRATION:
            w.put(0b110, 3)
        else:
            w.put(0b111, 3)
            w.put(slot, 32)
        w.put(1 if eq else 0, 1)
        w.put(1 if qty != 1 else 0, 1)
        if qty != 1:
            w.gamma(qty - 2)
    body = w.data()
    crc = zlib.crc32(PREFIX.encode('ascii') + body) & M32
    return '%s-%s' % (PREFIX, base64.urlsafe_b64encode(body + struct.pack('>I', crc)).decode('ascii').rstrip('='))


def clean(text):
    """A pasted code without the chat's wrapping: spaces and line breaks out, backticks or quotes around it."""
    if not isinstance(text, str):
        raise _err('share_empty')
    if len(text) > MAX_CODE * 4:
        raise _err('share_too_long')
    t = re.sub(r'\s+', '', text).strip('`\'"<>')
    if not t:
        raise _err('share_empty')
    if len(t) > MAX_CODE:
        raise _err('share_too_long')
    return t


def decode(text):
    """A code -> the car dict. Raises featurelib.FeatureError with one of ERRORS, nothing else (Astra XO)."""
    try:
        return _decode(text)
    except fl.FeatureError as e:
        if str(e) in ERRORS:
            raise
        raise _err('share_bad_code', str(e)) from e
    except Exception as e:                          # noqa: BLE001 - untrusted input: never a traceback
        raise _err('share_bad_code', type(e).__name__) from e


def _decode(text):
    """Save Garage's decode, line for line."""
    t = clean(text)
    if re.fullmatch(r'(?i)SG\d{1,3}-[LJ]-.*', t):
        raise _err('share_outfit_code')
    m = re.fullmatch(r'(?i)SGV(\d{1,3})-(.*)', t)
    if not m:
        raise _err('share_not_code')
    if int(m.group(1)) != VERSION:
        raise _err('share_version', m.group(1))
    data = m.group(2)
    if not B64.fullmatch(data) or len(data) % 4 == 1:
        raise _err('share_checksum')
    raw = base64.urlsafe_b64decode(data + '=' * (-len(data) % 4))
    if base64.urlsafe_b64encode(raw).decode('ascii').rstrip('=') != data or len(raw) < 5:
        raise _err('share_checksum')
    body, (crc,) = raw[:-4], struct.unpack('>I', raw[-4:])
    if zlib.crc32(PREFIX.encode('ascii') + body) & M32 != crc:
        raise _err('share_checksum')
    try:
        r = _Reader(body)
        mh = r.get(32)
        preset = r.get(32) if r.get(1) else 0
        n1 = n2 = 0
        if r.get(1):
            i1, i2 = r.get(7), r.get(7)
            if i1 > len(vn.NAMES) or i2 > len(vn.NAMES) or not (i1 or i2):
                raise ValueError('name')
            n1 = vn.NAMES[i1 - 1][1] if i1 else 0
            n2 = vn.NAMES[i2 - 1][1] if i2 else 0
        pk = r.get(2)
        if pk == 3:
            raise ValueError('plate')
        plate = PLACEHOLDERS[pk] if pk < 2 else ''.join(PLATE_ALPHABET[_index(r.get(6), len(PLATE_ALPHABET))] for _ in range(8))
        kind = r.get(2)
        if kind == BASE_NONE:
            n = r.gamma() + 1
            if n > MAX_WORDS:
                raise ValueError('words')
            words = [_get_word(r) for _ in range(n)]
        else:
            key = r.get(32) if kind == BASE_BUILD else 0
            fp = r.get(16)
            m = g.MODELS.get(mh)
            if m is None:
                raise _err('share_unknown_model')
            base = _base(mh, kind, key)
            if base is None or _fingerprint(base) != fp:
                raise _err('share_base_changed')
            words, at = [], 0
            while True:
                c, d, k = r.gamma(), r.gamma(), r.gamma()
                if at + c + d > len(base) or len(words) + c + k > MAX_WORDS:
                    raise ValueError('words')
                words += base[at:at + c]
                at += c + d
                words += [_get_word(r) for _ in range(k)]
                if at == len(base):
                    break
        m = g.MODELS.get(mh)
        if m is None:
            raise _err('share_unknown_model')
        sfx = vd.SUFFIXES
        nrows = r.gamma()
        if nrows > MAX_ROWS:
            raise ValueError('rows')
        rows = []
        for _ in range(nrows):
            item = vd.ITEMS[_index(r.get(ITEM_BITS), len(vd.ITEMS))] if r.get(1) == 0 else r.get(32)
            if r.get(1) == 0:
                if not m['name']:
                    raise ValueError('slot')
                slot = J('slotid_vmod_%s_base_%s' % (m['name'], sfx[_index(r.get(SUFFIX_BITS), len(sfx))])) & M32
            elif r.get(1) == 0:
                slot = g.S_TRUNK
            elif r.get(1) == 0:
                slot = g.S_REGISTRATION
            else:
                slot = r.get(32)
            eq = bool(r.get(1))
            qty = r.gamma() + 2 if r.get(1) else 1
            rows.append([_h(item), _h(slot), eq, qty])
        r.end()
    except ValueError as e:
        raise _err('share_bad_code', str(e)) from e
    car = {'model': _h(mh), 'preset': _h(preset), 'name': [_h(n1), _h(n2)], 'plate': plate,
           'words': [_h(w) for w in words], 'rows': rows}
    return check_car(car)


def _index(i, n):
    if i >= n:
        raise ValueError('index')
    return i


def code_base(code):
    """'stock', 'donor', 'build' or None: what the words of a (valid) code are written against (Save Garage's _code_base)."""
    raw = base64.urlsafe_b64decode(code.split('-', 1)[1] + '=' * (-len(code.split('-', 1)[1]) % 4))
    r = _Reader(raw[:-4])
    r.get(32)
    if r.get(1):
        r.get(32)
    if r.get(1):
        r.get(14)
    if r.get(2) == 2:
        r.get(48)
    return {BASE_NONE: None, BASE_STOCK: 'stock', BASE_DONOR: 'donor', BASE_BUILD: 'build'}[r.get(2)]


def base_key(code):
    """(kind, key, fingerprint) of a valid code's words (key and fingerprint None for BASE_NONE): for the page and tests."""
    raw = base64.urlsafe_b64decode(code.split('-', 1)[1] + '=' * (-len(code.split('-', 1)[1]) % 4))
    r = _Reader(raw[:-4])
    r.get(32)
    if r.get(1):
        r.get(32)
    if r.get(1):
        r.get(14)
    if r.get(2) == 2:
        r.get(48)
    kind = r.get(2)
    if kind == BASE_NONE:
        return kind, None, None
    key = r.get(32) if kind == BASE_BUILD else 0
    return kind, key, r.get(16)
