# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these lines and every other credit in this file.
"""2026-12-28 ASTRA CHAINS (Trial: not seen in the game yet): 1,207 ready necklaces in colours and patterns no shop of the game has.

The owner: "we can push with it the necklaces, all like same as him", "name them Astra chains". The chains, their names, colours and codes are of XENO Custom Build by XENO
(https://build.xenoking.com), used with his written permission of 2026-12-27; the credit stands in NOTICE.md and README.md. His program is not used or copied. Those he keeps
for the people who boost his Discord are not here.

WHAT A CHAIN IS. The drawing record (engine/drawings.py) of a necklace of the game under a code of its own, with a pattern in three colours of the game's palette, or with one
picture on all its parts. engine/others/chains.bin holds the texts those records are made of, with marks for the code (%C), the palette (%P) and the three colours (%0 %1 %2);
engine/others/chains.json holds the list. tools/gen_chains.py makes both; engine/test_chains.py makes the 1,207 real records again, letter for letter.
A chain is worn like any other piece: engine/customs.py asks here for every code that is none of its own.

    has(code), record(code) (bytes or None), title(code), model(code)      models(), lists() (for the page), reset()
Without its files the editor works as before: there are no chains then."""
import hashlib
import json
import os
import re
import struct
import threading
import zlib

import others_data

MAGIC = b'AXOCHAI1'
HEX8 = re.compile(r'[0-9a-f]{8}')
PLACE, STATE = '284f1925', '44e21c90'                        # the place of a necklace, and the state it is worn in
_LOCK, _S = threading.RLock(), {}


def _file(name):
    return os.path.join(others_data.FOLDER or others_data.folder(), name)


def _open():
    """the list, read once; {'doc': None} when the files are not here"""
    with _LOCK:
        if 'doc' in _S:
            return _S
        s = {'doc': None, 'at': {}}
        try:
            b = d = None
            for end in ('.json', '.bin'):
                try:
                    with open(_file('chains' + end), 'rb') as f:
                        raw = f.read()
                    b, d = (raw, d) if end == '.bin' else (b, json.loads(raw))
                except (OSError, ValueError) as e:
                    others_data.missing('chains', e, end)       # (each missing file is said once, by its name)
            if b is None or d is None:
                _S.update(s)
                return _S
            if d.get('format') != 'astra-chains/1' or b[:8] != MAGIC:
                raise ValueError('format')
            n = struct.unpack_from('<I', b, 8)[0]
            head, raw = json.loads(b[12:12 + n]), zlib.decompress(b[12 + n:])
            if hashlib.sha256(raw).hexdigest()[:16] != head['sha']:
                raise ValueError('not whole')
            base = raw.split(b'\n')
            if len(base) != head['n'] or any(not 0 <= r[9] < len(base) or len(d['paints'][r[10]].split(' ')) != 4 for r in d['rows']):
                raise ValueError('rows')
            s = {'doc': d, 'base': base, 'at': {r[0]: r for r in d['rows']}}
        except (OSError, ValueError, KeyError, IndexError, TypeError, zlib.error, struct.error) as e:
            others_data.missing('chains', e)
        _S.clear()
        _S.update(s)
        return _S


def doc():
    return _open()['doc']


def _row(code):
    k = str(code or '').lower().removeprefix('0x')
    return _open()['at'].get(k) if HEX8.fullmatch(k) else None


def has(code):
    return _row(code) is not None


def record(code):
    r = _row(code)
    if r is None:
        return None
    s = _open()
    palette, *three = s['doc']['paints'][r[10]].encode().split(b' ')
    t = s['base'][r[9]].replace(b'%C', r[0].encode()).replace(b'%P', palette)
    for i, v in enumerate(three):
        t = t.replace(b'%%%d' % i, v)
    return t


def model(code):
    r = _row(code)
    return doc()['models'][r[1]] if r else ''


def title(code):
    """'Cyber Cross Stack', 'Miami Rainbow Drip Oval Cuban', 'Astra crew: rainbow cuban'"""
    r = _row(code)
    if not r:
        return ''
    d = doc()
    name, look = d['names'][r[3]], d['looks'][r[4]]
    return '%s %s' % (look, name) if look else '%s: %s' % (d['groups'][r[2]], name)


def models():
    d = doc()
    return frozenset(d['models']) if d else frozenset()


def lists():
    """what the page gets: [code, necklace, group, name, look, more words to search, picture, its three colours, colours to choose by] a chain; without the credit lines
    (they stand in the file and in NOTICE.md) and without what only the records need"""
    d = doc()
    if not d:
        return {'format': 'none'}
    return {**{k: d[k] for k in ('format', 'groups', 'colours', 'models', 'names', 'looks', 'maps', 'threes')}, 'rows': [r[:9] for r in d['rows']]}


def reset():
    """tests only: forget what was read"""
    with _LOCK:
        _S.clear()
