# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these lines and every other credit in this file.
"""The game's own drawing records of 45,657 pieces (2026-12-24, 1,322 more 2026-12-25): clothes, jewellery, piercings, nails, hair, brows, teeth, make-up, damage, animal
and demon parts. A piece no shop sells shows in the game only together with its drawing record (engine/npcwear.py), and until 2.3.1 the editor had
142 of them: most cards of Custom Build could not go on.

THE DATA is Save Garage's (NotHGM, https://github.com/NotHGM/save-garage, v1.68.0, GPL-3.0 with the additional terms in NOTICE-SaveGarage): its
charlookscachex.py, made by Boyley1996 from the game's files (40,981), and its charlookscache.py (3,354); 1,322 are from XENO Custom Build (Xeno, with his permission; NOTICE.md),
read out of 25 empty test saves its page made: 499 styles nobody could wear before, and his own mixes of the game's cloths and prints, whose codes the game itself has not. Every record is kept letter for letter; nothing here makes or changes one. engine/others/drawings.bin (tools/gen_drawings.py) holds them packed in small groups: only the group a piece is in is opened (a few
milliseconds), never all 150 MB. The file ships beside the program and stays out of the public source (engine/others_data.py). Without it has()
is False for everything and the editor knows its 142 pieces, as before. Its makers say: whether the game draws such a piece on a console was seen
for some of them only. So what goes on with these records carries our "Trial" mark.

SOFT CLOTH (2,950 pieces: 760 shirts, 504 shorts, 422 T-shirts, 244 jackets ...): their state in the game's files carries a field ($0x3b7601de) the
game fills with its own memory, so nobody could build their record from the files; no save on this PC holds one the game wrote either (644 saves looked at).
Since 2026-12-25 1,292 of them are here as XENO Custom Build writes them: with that field empty. NOT PROVEN: nobody here has seen the game draw one (his page
says "Not tried on a console yet" of many). The others are not offered: with the code alone the game does not draw a piece it does not sell.

  has(kit) -> bool; kits() -> frozenset; record(kit) -> bytes | None (the exact text)
  place(kit) -> the 8 hex digits of the place the record names (the game's own category: 1d4c528a = pants), '' when not known
  states(kit) -> ['44e21c90', ...] the ways of wearing it that its record has, in its order
  slot_of(place) -> the wardrobe slot of the game's clothes of that place, '' = the wardrobe has none for it (a belt, a badge, a tail)
  part_of(place) -> 'piece' (worn like clothes) | head | hair | haircolour | brows | beard | lashes | teeth | eyes | eyecaps | overlay (make-up, tattoos,
                    marks) | skin | body (hands, feet) | bodyhair | shape (the body sliders' own) | '' (not known)"""
import hashlib
import json
import os
import re
import struct
import threading
import zlib

import customs
import others_data

MAGIC = b'AXODRAW1'
BASE = '44e21c90'
HEX8 = re.compile(r'[0-9a-f]{8}')
STATE = re.compile(rb'\{"\$0x3eaddcd7":\{"\$data":"0x([0-9a-f]{8})"\}')
KEEP = 24                                                    # opened groups kept (about 250 KB each)

# the game's place of a piece -> (the wardrobe slot of its shop clothes there, what it is). The slots are those of the game's own items in each place
# (engine/sgx/items.py, counted over the whole list on 2026-12-24); '' where no shop piece and no save has shown one
_P = 'piece'
PLACES = {
    '9925c067': ('a037e99f', _P), 'b8f8d0ae': ('a037e99f', _P), '119f1244': ('54c8d2be', _P), '206f73e8': ('54c8d2be', _P), '7505ef42': ('31ef8d0c', _P),
    'bf718b3a': ('31ef8d0c', _P), 'd49a5421': ('671df70d', _P), 'aa762282': ('671df70d', _P), '7a4cdfc3': ('671df70d', _P), 'bcc9a791': ('1078a25f', _P),
    '723df010': ('', _P), '5438003c': ('', _P), '25584db6': ('', _P), 'b0be5649': ('', _P), 'f87ba513': ('', 'eyecaps'),
    '596dbab8': ('', _P), '800aab53': ('', _P), '5ae6b7f8': ('', _P), '565051d5': ('', _P), '8821ab7c': ('', 'whole'), '37ffddaf': ('', 'whole'), '411d7783': ('', _P),
    '1b3e549c': ('f3c4b861', _P), 'b7174333': ('025dd593', _P), '3f50f104': ('025dd593', _P), '70d4be6a': ('106d71ba', _P), '690ffee0': ('106d71ba', _P),
    'b82d0dba': ('022bd537', _P), 'e06d30ce': ('022bd537', _P), '485ee834': ('022bd537', _P), 'ac641c9a': ('f3d6b88d', _P), '34596ce1': ('3edc3c10', _P),
    'ac82ad6b': ('1023711e', _P), 'e067789f': ('7b3af719', _P), '96b79275': ('025dd593', _P), 'a997270c': ('3edc3c10', _P), '1fa32872': ('2d09b655', _P),
    'b26e035d': ('75eb6957', _P), '908852af': ('', _P), '76f0e272': ('', _P),
    '1d4c528a': ('7b3af719', _P), '917311a8': ('7b3af719', _P), 'a0e3ab7f': ('7b3af719', _P), '768bc00a': ('75eb6957', _P), '4e347dc1': ('7b3af719', _P),
    '777ec6ef': ('85fc2386', _P), 'd7c6badd': ('85fc2386', _P), '7b420f92': ('74b680fb', _P), 'c612ee21': ('', _P),
    'f8bb65be': ('9fd13851', _P), '8e88bcde': ('', _P), '23858dce': ('', _P), '62835de4': ('', _P), 'cb9390d3': ('', _P), '2bba24d3': ('', _P), 'e193801e': ('', _P),
    '9bd332fb': ('', _P), '0befaaf4': ('', _P), 'a0d27180': ('', _P), '36f78b53': ('', _P), '877a2cf7': ('', _P), '3f7f3587': ('', _P), 'f964bfb7': ('', _P),
    '5374a87e': ('', _P), 'f833735a': ('', _P), 'd3b80d0f': ('', _P), 'a478703e': ('', _P), '93d8d754': ('', _P), 'a618c5c9': ('', _P), 'bc87a0f7': ('', _P),
    'eabe0032': ('f5da1b9e', _P), '7fe84e9e': ('01add2ee', _P), 'e42fa6f7': ('0c065c44', _P), '192e2c0b': ('01add2ee', _P), '7939aa29': ('259c49af', _P),
    '284f1925': ('a94cdcc3', _P), '5fc29285': ('', _P), '30a19102': ('', _P), '1b2ae76c': ('5f8d7725', _P), 'cc2298f7': ('5f8d7725', _P), '0f327cc6': ('5f8d7725', _P),
    '93d0787e': ('5f8d7725', _P), '5c2426fa': ('5f8d7725', _P), 'df1e409b': ('5f8d7725', _P), '3f69bb8e': ('5f8d7725', _P), 'c003799b': ('5f8d7725', _P), '800930d2': ('', _P),
    'b7f3eca1': ('908ce235', 'nails'), 'c9469a2b': ('', 'nails'), 'b1b19590': ('6c67c3c3', _P),
    '3d1d8833': ('', _P), '06d110d0': ('', _P), '75682f2a': ('', _P), '9961882f': ('', _P), 'df36f560': ('', _P), '85bea57a': ('', _P), 'e841a2e9': ('', _P), '9162191c': ('', _P),
    'cc22b759': ('', _P), 'd471d47d': ('', _P),
    '378ad10c': ('', 'head'), 'ea24b45e': ('', 'eyes'), '864b03ae': ('', 'hair'), '50fa3613': ('', 'hair'), '44d2709f': ('', 'beard'), '1a19ee85': ('', 'beard'),
    'f693cf81': ('', 'beard'), '129c4311': ('', 'beard'), '7c50ad43': ('', 'brows'), '0242a48f': ('', 'brows'), '83a664e7': ('', 'lashes'), '637bc818': ('', 'lashes'),
    '96edae5c': ('', 'teeth'), '83bc550a': ('', 'haircolour'), 'bc5d1108': ('', 'browscolour'), '2b7f9bc8': ('', 'skin'), '3817131d': ('', 'body'), '44925bfd': ('', 'body'),
    '9f7ce58f': ('', 'overlay'), 'd45cc3ce': ('', 'overlay'), '424f80a0': ('', 'overlay'), '8cbffd53': ('', 'overlay'),
    '775184b7': ('', 'bodyhair'), 'a228cc57': ('', 'bodyhair'), '904bb7ce': ('', 'bodyhair'), '13cf4b00': ('', 'bodyhair')}
ANIMAL = ('343822c2', '6eb0499e', '80c8c1af', '7cbe434c', '72e9572f', 'bf483c65', '1d257212', '09b9b68b', '478a748c', 'b1579928', 'b7921b46', '0683bde9', 'b2e7c4a5', '9c4de49f',
          'e80110b6', '32df4135', '44bfe4f6', '97fca985', 'e971437f', 'e89cacb1', '3c9d5445', 'eeeab8e1', 'd3fe8309', '2619a6da')
PLACES.update({p: ('', 'animal') for p in ANIMAL})
_LOCK, _S = threading.RLock(), {}


class DrawingsError(Exception):
    """drawings.bin is not whole (never a half record: the caller says that the program's file is damaged)."""


def path():
    return os.path.join(others_data.FOLDER or others_data.folder(), 'drawings.bin')


def _open():
    """{'at': {kit: (group, line)}, 'groups': [(start, length, sha)], 'places': {kit: place}} or an empty one when the file is not here"""
    with _LOCK:
        if 'at' in _S:
            return _S
        s = {'at': {}, 'groups': [], 'place': {}, 'made': {}, 'about': ''}
        try:
            with open(path(), 'rb') as f:
                if f.read(8) == MAGIC:
                    n, m = struct.unpack('<II', f.read(8))
                    head = json.loads(zlib.decompress(f.read(n)))
                    index = zlib.decompress(f.read(m))
                    if hashlib.sha256(index).hexdigest() != head['index']:
                        raise ValueError('index')
                    base, places = 16 + n + m, head['places']
                    for a, size, sha in head['groups']:
                        s['groups'].append((base + a, size, sha))
                    for i in range(0, len(index), 8):
                        kit, g, k, p = struct.unpack_from('<IHBB', index, i)
                        s['at']['%08x' % kit] = (g, k)
                        s['place']['%08x' % kit] = places[p]
                    s['about'] = head['about']
        except (OSError, ValueError, KeyError, IndexError, zlib.error, struct.error) as e:
            others_data.missing('drawings', e, '.bin')
            s = {'at': {}, 'groups': [], 'place': {}, 'made': {}, 'about': type(e).__name__}
        _S.update(s)
        return _S


def _group(g):
    with _LOCK:
        s = _open()
        got = s['made'].pop(g, None)
        if got is None:
            a, size, sha = s['groups'][g]
            try:
                with open(path(), 'rb') as f:
                    f.seek(a)
                    got = zlib.decompress(f.read(size))
            except (OSError, zlib.error) as e:
                raise DrawingsError('group %d: %s' % (g, type(e).__name__)) from None
            if hashlib.sha256(got).hexdigest()[:16] != sha:
                raise DrawingsError('group %d: not whole' % g)
            got = got.split(b'\n')
            while len(s['made']) >= KEEP:
                s['made'].pop(next(iter(s['made'])))
        s['made'][g] = got
        return got


def _hex(kit):
    k = str(kit or '').lower().removeprefix('0x')
    return k if HEX8.fullmatch(k) else ''


def has(kit):
    k = _hex(kit)
    return k in _open()['at'] or bool(k) and customs.has(k)      # (2026-12-28: a piece made of others, engine/customs.py: its record is put together when it is asked for)


def kits():
    s = _open()
    if 'kits' not in s:
        s['kits'] = frozenset(s['at'])
    return s['kits']


def record(kit):
    k = _hex(kit)
    at = _open()['at'].get(k)
    return _group(at[0])[at[1]] if at else customs.record(k) if k else None


def place(kit):
    k = _hex(kit)
    p = _open()['place'].get(k)
    if p is None:
        return customs.place(k) if k else ''
    return '' if p == '00000000' else p


def states(kit):
    r = record(kit)
    return [m.decode() for m in STATE.findall(r)] if r else []


def slot_of(p):
    return PLACES.get(p, ('', ''))[0]


def part_of(p):
    return PLACES.get(p, ('', ''))[1]


def reset():
    """tests only: forget what was read"""
    with _LOCK:
        _S.clear()
