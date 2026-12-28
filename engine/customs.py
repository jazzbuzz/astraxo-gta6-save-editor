# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these lines and every other credit in this file.
"""2026-12-28 CUSTOMS (Trial: not seen in the game yet): any plain piece of the game with any of its pictures, cloths or paints, and any print that fits.

The owner: "Just put all his data, all his items in one save and get all the codes", "take them all at once and just put them inside, and that's all."
The lists (which piece takes what, the names, the codes) and one real record of every plain piece are of XENO Custom Build by XENO (https://build.xenoking.com),
used with his written permission of 2026-12-27; the credit stands in NOTICE.md and README.md. His program is not used or copied: this file is our own.

WHAT A CUSTOM IS. The game draws a piece of clothing from its drawing record (engine/drawings.py). A custom is the record of a plain piece under a code of its own, with
  - a picture: the number of a picture of the game as the piece's colour map (or a pattern with three colours of the game's palette, a "paint");
  - or a cloth: the number of one of the game's cloths (the piece keeps its own colour map and colours);
  - and a print, or two: the word(s) of the game's print under PRINT.
Everything else stays as in the real record of that plain piece (engine/others/customs.bin). engine/test_customs.py makes 3,940 records of his page again, letter for letter.

THE CODES are his page's own, so a code made there is the same piece here, and the other way round. 32 bits: 3 + 2 * (picture // 512) - (seat // 512) | the piece (11) |
picture % 512 (9) | seat % 512 (9). The seat says which print of the piece's kind (0: none). A cloth has its codes in the ROOMS: the pieces of the kinds no print is made
for never need a seat, so their numbers with a seat stand for "cloth n on piece p with print q", counted through WEAVES. A number the game itself uses is never a custom (TAKEN).

    read(code)                      -> {'cut', 'picture' or 'cloth', 'print' (its number or None)} or None
    make(cut, picture=, cloth=, print_=)  -> the code ('8 hex digits') or None: that does not go together, or the game uses the number itself
    has(code), record(code) (bytes or None), place(code), state(code)     what engine/drawings.py asks for a code it has no record of
    title(code), shape(code), model(cut), lists() (for the page), reset()
has, record, place, state, title and shape know the ready chains (engine/chains.py) too.
Without its files the editor works as before: there are no customs then."""
import base64
import functools
import hashlib
import json
import os
import re
import struct
import threading
import zlib

import chains
import others_data

MAGIC = b'AXOCUST1'
HEX8 = re.compile(r'[0-9a-f]{8}')
PLAIN = ('fcef23e3', 0, 0, 0)                                # the palette and the three colours of a piece with a picture of its own
LOW, SEATS, CLOTH, RUN = 511, 1024, 3 * 512, 1023
PRINT = b'd9f1087b'                                          # the key a print stands under, among the last words of a record
_KEY = b'{"$key":"0x'
_WORDS = b'"$0x12f85293":['
_LOCK, _S = threading.RLock(), {}


def _file(name):
    return os.path.join(others_data.FOLDER or others_data.folder(), name)


def _open():
    """the lists, read once; {} when the files are not here"""
    with _LOCK:
        if 'doc' in _S:
            return _S
        s = {'doc': None}
        try:
            b = d = None
            for name, end in (('customs.json', '.json'), ('customs.bin', '.bin')):
                try:
                    with open(_file(name), 'rb') as f:
                        raw = f.read()
                    b, d = (raw, d) if end == '.bin' else (b, json.loads(raw))
                except (OSError, ValueError) as e:
                    others_data.missing('customs', e, end)      # (each missing file is said once, by its name)
            if b is None or d is None:
                _S.update(s)
                return _S
            if d.get('format') != 'astra-customs/1':
                raise ValueError('format')
            count, place = [0] * len(d['kinds']), []
            for p in d['prints']:
                place.append(count[p[2]])
                count[p[2]] += 1
            start = [0]
            for k in d['of']:
                start.append(start[-1] + ((count[k] + 7) >> 3))
            fits = base64.b64decode(d['fits'])
            if len(fits) != start[-1]:
                raise ValueError('fits')
            weave, at, row = {}, 0, []
            for cut, width, *shares in d['weaves']:
                weave[cut] = (at, width, tuple(shares))
                row.append((at, cut))
                at += width
            taken, n = set(), 0
            for step in d['taken']:
                n += step
                taken.add(n)
            mine = [[] for _ in d['kinds']]
            for i, p in enumerate(d['prints']):
                mine[p[2]].append(i)
            rooms = [i for i, k in enumerate(d['of']) if not count[k] and not d['kinds'][k][2]]
            if b[:8] != MAGIC:
                raise ValueError('bin')
            n = struct.unpack_from('<I', b, 8)[0]
            head = json.loads(zlib.decompress(b[12:12 + n]))
            s = {'doc': d, 'count': count, 'place': place, 'start': start, 'fits': fits, 'weave': weave, 'rows': row, 'taken': taken, 'mine': mine, 'rooms': rooms,
                 'room': {c: i for i, c in enumerate(rooms)}, 'seat': {p[2] * SEATS + p[3]: i for i, p in enumerate(d['prints'])}, 'off': set(d['off']), 'no': set(d['no']),
                 'body': b, 'base': 12 + n, 'groups': head['groups'], 'where': {k: (g, i) for g, ks in enumerate(head['keys']) for i, k in enumerate(ks.split(' '))}, 'made': {}}
        except (OSError, ValueError, KeyError, IndexError, TypeError, zlib.error, struct.error) as e:
            others_data.missing('customs', e)
        _S.clear()
        _S.update(s)
        return _S


def doc():
    return _open()['doc']


def _base(key):
    """one real record: 'p' + a piece's own code (with a picture), 'c' + the number of a piece (with a cloth)"""
    s = _open()
    at = s['where'].get(key)
    if at is None:
        return None
    with _LOCK:
        got = s['made'].pop(at[0], None)
        if got is None:
            a, size, sha = s['groups'][at[0]]
            got = zlib.decompress(s['body'][s['base'] + a:s['base'] + a + size])
            if hashlib.sha256(got).hexdigest()[:16] != sha:
                raise ValueError('customs.bin: group %d is not whole' % at[0])
            got = got.split(b'\n')
            while len(s['made']) >= 24:
                s['made'].pop(next(iter(s['made'])))
        s['made'][at[0]] = got
        return got[at[1]]


# ---- what goes together
def _sits(s, cut, n):
    d = s['doc']
    return d['prints'][n][2] == d['of'][cut] and bool(s['fits'][s['start'][cut] + (s['place'][n] >> 3)] >> (s['place'][n] & 7) & 1)


def _shows(s, cut, cloth):
    """a cloth shows on a piece when the parts of the piece it colours are at least half of it"""
    w = s['weave'].get(cut)
    f = s['doc']['cloths'][cloth] if 0 <= cloth < len(s['doc']['cloths']) else None
    return bool(w and f and sum(share for zone, share in enumerate(w[2]) if f[3] >> zone & 1) >= 50)


def _number(cut, picture, seat):
    return ((3 + 2 * (picture >> 9) - (seat >> 9)) << 29 | cut << 18 | (picture & LOW) << 9 | seat & LOW) & 0xffffffff


def make(cut, picture=None, cloth=None, print_=None):
    s = _open()
    d = s['doc']
    if d is None or not (isinstance(cut, int) and 0 <= cut < len(d['cuts'])) or cut in s['no'] or (picture is None) == (cloth is None):
        return None
    if print_ is not None and (not 0 <= print_ < len(d['prints']) or not d['prints'][print_][4] or not _sits(s, cut, print_)):
        return None
    if picture is not None:
        if not 0 <= picture < len(d['pictures']):
            return None
        n = _number(cut, picture, d['prints'][print_][3] if print_ is not None else 0)
    else:
        if not _shows(s, cut, cloth):
            return None
        at = s['weave'][cut][0] + (s['place'][print_] + 1 if print_ is not None else 0)
        if print_ is not None and s['place'][print_] + 1 >= s['weave'][cut][1] or at // RUN >= len(s['rooms']):
            return None
        n = _number(s['rooms'][at // RUN], cloth, 1 + at % RUN)
    return None if n in s['taken'] else '%08x' % n


@functools.lru_cache(maxsize=20000)
def read(code):
    k = str(code or '').lower().removeprefix('0x')
    s = _open()
    d = s['doc']
    if d is None or not HEX8.fullmatch(k):
        return None
    n = int(k, 16)
    head = n >> 29
    if head < 2 or n in s['taken']:
        return None
    cut, picture, seat = n >> 18 & 2047, ((head >> 1) - 1) << 9 | n >> 9 & LOW, (1 - (head & 1)) << 9 | n & LOW
    if seat and cut in s['room']:                            # a cloth
        at = s['room'][cut] * RUN + seat - 1
        low, high = 0, len(s['rows'])
        while low < high:
            mid = (low + high) // 2
            if s['rows'][mid][0] <= at:
                low = mid + 1
            else:
                high = mid
        if not low:
            return None
        first, piece = s['rows'][low - 1]
        q = at - first
        mine = s['mine'][d['of'][piece]]
        if piece in s['no'] or q >= s['weave'][piece][1] or q > len(mine) or not _shows(s, piece, picture):
            return None
        p = mine[q - 1] if q else None
        if p is not None and (not d['prints'][p][4] or not _sits(s, piece, p)):
            return None
        return {'cut': piece, 'cloth': picture, 'print': p}
    if cut >= len(d['cuts']) or cut in s['no'] or picture >= len(d['pictures']):
        return None
    p = s['seat'].get(d['of'][cut] * SEATS + seat) if seat else None
    if seat and (p is None or not d['prints'][p][4] or not _sits(s, cut, p)):
        return None
    return {'cut': cut, 'picture': picture, 'print': p}


# ---- the record
def _swap(r, key, value, count=0):
    a, out, i = b'"$0x' + key + b'":{"$data":"0x', [], 0
    n = len(value)
    while True:
        j = r.find(a, i)
        if j < 0 or count and len(out) >= 2 * count:
            break
        out += [r[i:j + len(a)], value]
        i = j + len(a) + n
    return b''.join(out) + r[i:]


def _count(r, key, value):
    a = b'"$0x' + key + b'":'
    j = r.index(a) + len(a)
    e = j
    while r[e:e + 1].isdigit():
        e += 1
    return r[:j] + str(value).encode() + r[e:]


def _printed(r, words):
    """the print of a record: its entry stands among the last words, in the order of their keys"""
    a = r.rindex(_WORDS) + len(_WORDS)
    e = r.index(b']', a)
    parts = r[a:e].replace(b'},' + _KEY, b'}\n' + _KEY).split(b'\n') if e > a else []
    parts = [p for p in parts if p[len(_KEY):len(_KEY) + 8] != PRINT]
    if words:
        new = _KEY + PRINT + b'"' + b''.join(b',"$0x063fa3f2":{"$data":"0x' + w.encode() + b'"}' for w in words) + b'}'
        parts.insert(next((i for i, p in enumerate(parts) if p[len(_KEY):len(_KEY) + 8] > PRINT), len(parts)), new)
    return r[:a] + b','.join(parts) + r[e:]


def build(kit, what):
    """the drawing record (bytes) of what under the code kit"""
    d = doc()
    cut = d['cuts'][what['cut']]
    words = d['prints'][what['print']][4].split(' ') if what['print'] is not None else ()
    if 'cloth' in what:
        r = _base('c%d' % what['cut'])
        f = d['cloths'][what['cloth']]
        r = _swap(r, b'e13ebaf8', f[4].encode(), 1)
    else:
        r = _base('p' + cut[:8])
        p = d['pictures'][what['picture']]
        if len(p) == 2:                                      # a pattern in one of the paints
            m, (palette, *three) = d['patterns'][p[0]][0], d['paints'][p[1]][3:7]
        else:
            m, (palette, *three) = p[0], PLAIN
        r = _swap(r, b'ead733fc', m.encode())
        r = _swap(r, b'5ecf9331', palette.encode(), 1)
        for key, v in zip((b'c4d75d79', b'f4fb3dec', b'ab5d2a85'), three):
            r = _count(r, key, v)
    return _printed(_swap(r, b'65121749', kit.encode(), 1), words)


def has(kit):
    return read(kit) is not None or chains.has(kit)              # (2026-12-28: the ready chains, engine/chains.py, are asked for here too)


@functools.lru_cache(maxsize=512)
def record(kit):
    k = str(kit or '').lower().removeprefix('0x')
    x = read(k)
    return build(k, x) if x else chains.record(k)


def place(kit):
    x = read(kit)
    return doc()['kinds'][doc()['of'][x['cut']]][0] if x else chains.PLACE if chains.has(kit) else ''


def state(kit):
    """the state a custom is worn in: that of its plain piece"""
    x = read(kit)
    return doc()['cuts'][x['cut']][8:] if x else chains.STATE if chains.has(kit) else ''


# ---- its words
def model(cut):
    return doc()['models'][cut]


def shape(kit):
    """the shape of a custom or a chain, or ''"""
    x = read(kit)
    return model(x['cut']) if x else chains.model(kit)


def models():
    """the shapes a custom can have (engine/moreshapes.py: their files keep the marks of their parts and the second map)"""
    d = doc()
    return (frozenset(m for i, m in enumerate(d['models']) if i not in _S['no']) if d else frozenset()) | chains.models()


def look_name(what):
    """'Army green', 'Miami tiger', 'Beige and black leopard'"""
    d = doc()
    if 'cloth' in what:
        return d['cloths'][what['cloth']][1]
    p = d['pictures'][what['picture']]
    return '%s %s' % (d['paints'][p[1]][0], d['patterns'][p[0]][2]) if len(p) == 2 else p[2]


def title(kit):
    """'Army green T-shirt, Adorn cross' of a custom, or ''"""
    x = read(kit)
    if not x:
        return chains.title(kit)
    d = doc()
    name = '%s %s' % (look_name(x), d['kinds'][d['of'][x['cut']]][1])
    return name + (', ' + d['prints'][x['print']][0] if x['print'] is not None else '')


def lists():
    """what the page gets: the lists as they are in the file, without the credit lines (they stand in the file and in NOTICE.md); {'format': 'none'}: no customs here;
    'chains': the ready chains (engine/chains.py)"""
    return {**{k: v for k, v in (doc() or {'format': 'none'}).items() if k != 'about'}, 'chains': chains.lists()}


def reset():
    """tests only: forget what was read"""
    with _LOCK:
        _S.clear()
        chains.reset()
        read.cache_clear()
        record.cache_clear()
