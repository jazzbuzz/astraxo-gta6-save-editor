# Cases after the ideas of Save Garage's tests/test_vodka_161.py and test_vodkawrite_162.py (Copyright (C) 2026 NotHGM, GPL-3.0), written new.
# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these lines and every other credit in this file.
"""The PC copies' save folders (engine/pcsave.py, TRIAL): the names, the manifest, finding the game's data folder, which
version is the save, the list of saves, and a save written back as a new version (the game closed, the whole save folder
copied first, read back after).

Every folder here is synthetic, in a temporary folder that is removed at the end. The saves are made-up ones, sealed with
made-up key values (xboxsave seals and opens with any values of the right shape; only the real ones open the game's own
saves). Nothing reads or writes a real game folder, and nothing depends on what runs on this PC: write_slot gets the
running check as a value or a function. Only the last part reads the real key file and one real PS5 download of this PC
(read only), for from_ps5; it says SKIP when either is missing. Key values are never printed.

  A  names: FNV-1a 64, file_name, container_folder, folder_container, is_story
  B  the manifest: the 62 standard bytes, round trips, refusals
  C  a story save's files: slot_files, retarget
  D  finding the folder: data_root at every level and its refusals (junctions too), copy_root, providers
  E  which version is the save: the highest complete one, torn ones, v<N>.new, the blobs file, odd names
  F  the list: rows and why a row can't be edited, legacy and damaged folders, two folders for one slot
  G  write_slot: round trip, a new slot, the version number, refusals, saves that appear meanwhile, the .new race, the
     copy first (and its pruning), write errors, the read-back
  H  newest() and from_ps5(): synthetic, then from_ps5 on a real PS5 save when the keys and one are on this PC

Run:  python -I -X utf8 engine/test_pcsave.py     (exit code 1 when a check fails)
"""
import errno
import hashlib
import json
import os
import shutil
import stat
import struct
import sys
import tempfile
import time
import traceback
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))     # python -I leaves the script's folder out
import pcsave as S                                                  # noqa: E402
import xboxsave as X                                                # noqa: E402

USER, SCID = S.USER, S.SCID
REL = USER + '/' + SCID
DATA, HEAD = X.BLOB_DATA, X.BLOB_HEADER
KEYS_FILE = Path.home() / 'GTA6SaveEditor' / 'xbox' / 'keys.json'
PS5_SAVES = Path.home() / 'GTA6SaveEditor' / 'consoles'
# made-up values in the shape of the real ones: not the game's (xboxsave never asks for those to seal or open)
FAKE = X.Keys(bytes(range(32)), bytes(range(100, 116)), tuple((0x6a09e667 + 0x1111 * i) & X.M32 for i in range(8)),
              tuple((0xbb67ae85 + 0x2222 * i) & X.M32 for i in range(8)))
FNV = {'SARC0000': 'f3a9b4e1a0576c96', 'SARC0001': 'f3a9b5e1a0576e49', 'SARC0002': 'f3a9b2e1a0576930',
       'SARC0003': 'f3a9b3e1a0576ae3', 'SARC0004': 'f3a9b8e1a0577362', 'SARC0005': 'f3a9b9e1a0577515',
       'SARC0006': 'f3a9b6e1a0576ffc', 'SARC0007': 'f3a9b7e1a05771af', 'SARC0008': 'f3a9bce1a0577a2e',
       'SARC0009': 'f3a9bde1a0577be1', 'SARC0010': 'f3ad3ae1a05a861f', 'SARC0011': 'f3ad39e1a05a846c',
       'SARC0012': 'f3ad3ce1a05a8985', 'SARC0013': 'f3ad3be1a05a87d2', 'SARC0014': 'f3ad36e1a05a7f53',
       'SARC0015': 'f3ad35e1a05a7da0', 'Player': '333dc56ddffd8ea0', 'SettingsProfileSettings': '0b4e25fca06268d0'}
# SPEC 1.7: the standard story manifest of SARC0003
STD = bytes.fromhex('08000000' '5341524330303033' '08000000' '5341524330303033' '0e000000' '536176652047616d652044617461'
                    '10000000' '536176652047616d6520486561646572')

TMP = Path(tempfile.mkdtemp(prefix='astraxo-pcsave-'))
LINKS = []
COUNT = {'pass': 0, 'fail': 0, 'skip': 0}
FAILS = []
# what a printed detail says instead of this PC's folders (the temporary folder, the home folder)
HIDE = [(f(p), name) for p, name in ((TMP, '<tmp>'), (Path.home(), '~'))
        for f in (str, lambda p: str(p).replace('\\', '\\\\'), lambda p: p.as_posix())]


def check(ok, what, detail=''):
    if ok:
        COUNT['pass'] += 1
    else:
        COUNT['fail'] += 1
        FAILS.append(what)
    said = '' if ok or detail == '' else '  -> %r' % (detail,)
    for text, name in HIDE:
        said = said.replace(text, name)
    print(('PASS ' if ok else 'FAIL ') + what + said, flush=True)


def skip(what, why):
    COUNT['skip'] += 1
    print('SKIP %s (%s)' % (what, why), flush=True)


def error_of(fn, *a, **k):
    """The exception fn raises, or None."""
    try:
        fn(*a, **k)
    except Exception as e:                        # noqa: BLE001 - the checks look at whatever came
        return e
    return None


def code_of(e):
    return None if e is None else getattr(e, 'code', type(e).__name__)


def why_of(e):
    return (getattr(e, 'info', None) or {}).get('why')


def sha(b):
    return hashlib.sha256(b).hexdigest()


# ---------------------------------------------------------------- made-up saves
def jsav(cash=500, fill=1500):
    """A small JSAV that xboxsave.check_jsav takes: version 3, one code block whose index entry points at its own
    section, and the JSON body."""
    tag = 0x1234abcd
    section = json.dumps({'Block': {'$0x%08x' % tag: {'cash': cash}}}, separators=(',', ':')).encode()
    body = json.dumps({'CodeSaveBlocks': [{'cash': cash, 'fill': 'x' * fill}], 'ScriptSaveBlocks': []},
                      separators=(',', ':')).encode()
    return b'JSAV' + struct.pack('<III', 3, 1, 0) + struct.pack('<5I', tag, 0, 0, 36, len(section)) + section + body


def template(slot='SARC0003', version=X.XBOX, title='(Test) Slam Dunk', when=1795098284, percent=37.5, list_param=0x00250001):
    """A story save's 0x170-byte ASAV header with a good checksum (encode fills in the sizes)."""
    h = bytearray(X.HDR)
    h[0:4] = b'ASAV'
    struct.pack_into('<5I', h, 4, version, X.STORY_KIND, X.STORY_MODE, X.STORY_FLAGS, X.HDR)
    struct.pack_into('<Q', h, X.OFF_TIME, when)
    t = title.encode('utf-16-le')
    h[X.OFF_TITLE:X.OFF_TITLE + len(t)] = t
    s = slot.encode('ascii')
    h[X.OFF_SLOT:X.OFF_SLOT + len(s)] = s
    struct.pack_into('<II', h, X.OFF_AUTOSAVE, 0x10000 if slot == S.AUTOSAVE else 0, list_param)
    struct.pack_into('<f', h, X.OFF_PERCENT, percent)
    struct.pack_into('<I', h, X.OFF_INDEX, int(slot[4:]))
    struct.pack_into('<I', h, X.OFF_CHECKSUM, X.header_checksum(h))
    return bytes(h)


def seal(j, slot='SARC0003', version=X.XBOX, **kw):
    return X.encode(j, template(slot, version, **kw), FAKE, version=version)


def save(slot='SARC0003', cash=500, version=X.XBOX, **kw):
    return seal(jsav(cash), slot, version, **kw)


J3 = jsav(500)
A3 = seal(J3, 'SARC0003')
A15 = save('SARC0015', 9, title='(Autosave) Gear Up', when=1795099000)
A1, A2, A5, A8 = (save('SARC%04d' % i, 10 + i, title='(Test) Save %d' % i) for i in (1, 2, 5, 8))
P3 = save('SARC0003', 500, version=X.PS5)
EXP3 = (3, sha(A3))
T3 = X.parse_header(A3).time


# ---------------------------------------------------------------- made-up folders
def fresh(name):
    p = TMP / name
    p.mkdir()
    return p


def commit(cdir, number, name, display, blobs, count=True, suffix=''):
    """A version folder as the copy's commit leaves it: blob i as file "i", the "blobs" count (when count), the manifest."""
    v = Path(cdir) / ('v%d%s' % (number, suffix))
    v.mkdir(parents=True)
    for i, (_, data) in enumerate(blobs):
        (v / str(i)).write_bytes(data)
    if count:
        (v / 'blobs').write_bytes(struct.pack('<I', len(blobs)))
    (v / 'manifest').write_bytes(S.manifest(name, display, [n for n, _ in blobs]))
    return v


def story(asav):
    return [(DATA, asav), (HEAD, X.save_game_header(asav))]


def game(base, slots=None, count=True, provider=(USER, SCID), extra=True, version=3):
    """<base>/data/7952987A/saves/<user>/<config>/: the story slots given (SARC0003 and the Autosave by default), the
    Player and settings containers, and title storage. Returns (data, provider folder)."""
    data = Path(base) / 'data'
    prov = data / S.TITLE_ID / 'saves' / provider[0] / provider[1]
    prov.mkdir(parents=True)
    for slot, asav in ({'SARC0003': A3, 'SARC0015': A15} if slots is None else slots).items():
        commit(prov / S.container_folder(slot), version, slot, slot, story(asav), count)
    if extra:
        commit(prov / S.container_folder('Player'), 2, 'Player', 'Player', [('Player', b'player blob')], count)
        commit(prov / S.container_folder('SettingsProfileSettings'), 1, 'SettingsProfileSettings', '',
               [('Settings', b'settings blob')], count)
        (data / S.TITLE_ID / 'storage').mkdir()
        (data / S.TITLE_ID / 'storage' / 'kept.bin').write_bytes(b'title storage')
    return data, prov


def fixture(name, **kw):
    base = fresh(name)
    data, prov = game(base, **kw)
    return base, data, prov, base / 'astra' / 'pc-copy' / 'backups'


def snapshot(root):
    """Every folder (None) and file (its bytes) under root by relative path; a link or junction is 'link', not followed."""
    out = {}

    def walk(d, rel):
        for e in sorted(os.scandir(d), key=lambda e: e.name):
            r = rel + e.name
            if e.is_symlink() or e.is_junction():
                out[r] = 'link'
            elif e.is_dir():
                out[r + '/'] = None
                walk(e.path, r + '/')
            else:
                out[r] = Path(e.path).read_bytes()
    if os.path.isdir(root):
        walk(root, '')
    return out


def files_only(snap):
    return {k: v for k, v in snap.items() if v is not None}


def kept(before, after):
    """Everything of before is still in after, byte for byte."""
    return all(after.get(k, 'gone') == v for k, v in before.items())


def junction(target, link):
    """A junction link -> target (Windows, no administrator needed); None where none can be made."""
    try:
        import _winapi
        _winapi.CreateJunction(str(target), str(link))
    except (ImportError, AttributeError, OSError):
        return None
    LINKS.append(Path(link))
    return Path(link)


class Listing:
    """What os.scandir gives, from a list (iterable, and a context manager)."""

    def __init__(self, entries):
        self.entries = list(entries)

    def __iter__(self):
        return iter(self.entries)

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def close(self):
        pass


class Entry:
    def __init__(self, name, path):
        self.name, self.path = name, path


def with_twin(prov, twin_name):
    """os.scandir with one more entry in prov: twin_name, a second name for a folder that is there (Windows folders
    can't differ in case only; a copy on a Linux disk can)."""
    real = os.scandir
    key = os.path.normcase(os.path.abspath(str(prov)))

    def fake(p='.'):
        if os.path.normcase(os.path.abspath(str(p))) == key:
            with real(p) as it:
                got = list(it)
            return Listing(got + [Entry(twin_name, os.path.join(str(prov), twin_name))])
        return real(p)
    return patch.object(S.os, 'scandir', fake)


def failing_write(at, make_error, short=None):
    """write_flushed that raises make_error(path) at its call number `at` (or writes `short` files one byte short)."""
    real = S.write_flushed
    calls = []

    def fake(path, data):
        calls.append(Path(path).name)
        if at is not None and len(calls) == at:
            raise make_error(path)
        if short and Path(path).name in short:
            data = data[:-1]
        return real(path, data)
    return patch.object(S, 'write_flushed', fake), calls


ERRORS = [   # (what, the error as Windows or Python raises it, the code)
    ('[WinError 5] access denied', lambda p: OSError(errno.EACCES, 'Access is denied', str(p), 5), 'pc_write_denied'),
    ('[WinError 32] another program has the file', lambda p: OSError(errno.EACCES, 'The process cannot access the file '
                                                                     'because it is being used by another process', str(p), 32), 'pc_write_locked'),
    ('ENOSPC', lambda p: OSError(errno.ENOSPC, 'No space left on device', str(p)), 'pc_disk_full'),
    ('[WinError 112] disk full', lambda p: OSError(errno.ENOSPC, 'There is not enough space on the disk', str(p), 112), 'pc_disk_full'),
    ('EROFS', lambda p: OSError(errno.EROFS, 'Read-only file system', str(p)), 'pc_write_readonly'),
    ('EIO', lambda p: OSError(errno.EIO, 'Input/output error', str(p)), 'pc_write_failed'),
]


# ---------------------------------------------------------------- A names
def part_names():
    for name in ('SARC0000', 'SARC0001', 'SARC0003', 'SARC0015', 'Player', 'SettingsProfileSettings'):
        got = S.container_folder(name)
        check(got == '%s~%s' % (name, FNV[name]), 'A container_folder(%s) = %s~%s' % (name, name, FNV[name]), got)
    wrong = {n: '%016x' % S.fnv1a64(n) for n, h in FNV.items() if '%016x' % S.fnv1a64(n) != h}
    check(not wrong, 'A FNV-1a 64: all %d hashes of the table in SPEC 1.2' % len(FNV), wrong)
    check(S.fnv1a64('') == 0xcbf29ce484222325 and S.fnv1a64('S') == 0xaf640e4c86024182,
          "A FNV-1a 64: the offset basis for no byte, af640e4c86024182 after 'S' (the first step of SPEC 1.2's example)")
    check('%016x' % S.fnv1a64('sarc0003') == '92aa4d237019dee3', 'A lower case is another name: sarc0003 hashes to 92aa4d237019dee3')
    check([S.file_name(n) for n in ('SARC0003', 'SARC0015', 'Player', 'SettingsProfileSettings')] ==
          ['SARC0003', 'SARC0015', 'Player', 'SettingsProfileSettings'], "A file_name: the game's own names stay as they are")
    check(S.file_name('Save Game Data') == 'Save%20Game%20Data' and S.file_name('a-b_c.d~e') == 'a-b_c%2Ed%7Ee',
          'A file_name: letters, digits, - and _ stay, every other byte is %XX in upper-case hex', S.file_name('a-b_c.d~e'))
    check(S.file_name('Lucía') == 'Luc%C3%ADa', 'A file_name: a letter beyond ASCII is its UTF-8 bytes, each as %XX', S.file_name('Lucía'))
    check(S.file_name('x' * 150) == 'x' * 100 and len(S.file_name('é' * 40)) == 100, 'A file_name: cut to 100 characters')
    check(S.container_folder('Save Game') == 'Save%20Game~' + '%016x' % S.fnv1a64('Save Game'),
          'A container_folder: the hash is of the name itself, not of its folder form')
    back = {n: S.folder_container(S.container_folder(n)) for n in list(S.STORY) + ['Player', 'SettingsProfileSettings', 'Save Game']}
    check(all(k == v for k, v in back.items()), 'A folder_container: every container folder gives its name back', back)
    check(S.folder_container('SARC0003~' + FNV['SARC0003'].upper()) == 'SARC0003', 'A folder_container: upper-case hex is accepted')
    bad = {'a wrong digit': 'SARC0003~f3a9b3e1a0576ae4', "another slot's hash": 'SARC0003~' + FNV['SARC0000'],
           'no hash': 'SARC0003', '15 hex digits': 'SARC0003~f3a9b3e1a0576ae', '17 hex digits': 'SARC0003~f3a9b3e1a0576ae3a',
           'no name': '~' + FNV['SARC0003'], 'the name in another case': 'sarc0003~' + FNV['SARC0003'], 'empty': '', 'None': None}
    got = {k: S.folder_container(v) for k, v in bad.items()}
    check(all(v is None for v in got.values()), 'A folder_container: None unless the hash is the one of the name (%s)' % ', '.join(bad),
          {k: v for k, v in got.items() if v is not None})
    name = 'Lucía'
    check(S.folder_container(S.container_folder(name)) == name,
          'A folder_container: a name with a letter beyond ASCII comes back too (file_name made its %XX of UTF-8 bytes)',
          (S.container_folder(name), S.folder_container(S.container_folder(name)), S.unescape(S.file_name(name))))
    check(all(S.is_story(s) for s in S.STORY) and len(S.STORY) == 16 and
          not any(S.is_story(s) for s in ('SARC0016', 'Player', 'SettingsProfileSettings', 'sarc0003', 'SARC003', 'SARC00030', '')),
          'A is_story: SARC0000-SARC0015 only')


# ---------------------------------------------------------------- B manifest
def part_manifest():
    m = S.manifest('SARC0003', 'SARC0003', [DATA, HEAD])
    check(m == STD and len(m) == 62, 'B the story manifest of SARC0003 is exactly the 62 bytes of SPEC 1.7', m.hex())
    check(S.parse_manifest(STD) == ['SARC0003', 'SARC0003', DATA, HEAD], 'B ... and reads back as name, display name, both blob names')
    for names in (['SARC0015', 'Shown name', DATA, HEAD, 'Thumb'], ['Player', 'Player'], ['SettingsProfileSettings', ''],
                  ['SARC0001', 'Lucía (Autosave)', HEAD, DATA]):
        check(S.parse_manifest(S.manifest(names[0], names[1], names[2:])) == names, 'B round trip: %r' % (names,))
    check(S.parse_manifest(S.manifest('x' * 4096, 'd', [])) == ['x' * 4096, 'd'] and
          S.parse_manifest(S.manifest('é' * 2048, 'd', [])) == ['é' * 2048, 'd'], 'B a string of exactly 4096 bytes reads')
    refused = [('a string of 4097 bytes', S.manifest('x' * 4097, 'd', [])),
               ('a string of 4098 bytes in 2049 letters', S.manifest('é' * 2049, 'd', [])),
               ('cut short by one byte', STD[:-1]),
               ('cut inside a length', STD[:2]),
               ('a length past the end', struct.pack('<I', 100) + b'SARC0003'),
               ('two bytes left over', STD + b'\0\0'),
               ('bad UTF-8', struct.pack('<I', 2) + b'\xff\xfe' + struct.pack('<I', 1) + b'd'),
               ('one string only', struct.pack('<I', 8) + b'SARC0003'),
               ('nothing at all', b'')]
    for what, raw in refused:
        check(S.parse_manifest(raw) is None, 'B parse_manifest refuses %s (None)' % what, S.parse_manifest(raw))


# ---------------------------------------------------------------- C a story save's files
def part_files():
    f = S.slot_files(A3)
    check(f == {'0': A3, '1': X.save_game_header(A3)} and len(f['1']) == 296,
          'C slot_files: "0" is the save itself, "1" its 296-byte Save Game Header')
    cases = [('a PS5 container (ASAV version 1)', P3, 'pc_unreadable', 'not_xbox'),
             ('bytes after the end its header says', A3 + bytes(16), 'pc_unreadable', 'not_xbox'),
             ('a file that is no save', b'GARBAGE!' * 64, 'xbox_not_a_save', None),
             ('a story slot past the Autosave (SARC0016)', save('SARC0016'), 'pc_bad_slot', None)]
    for what, raw, code, why in cases:
        e = error_of(S.slot_files, raw)
        check(code_of(e) == code and why_of(e) == why, 'C slot_files refuses %s: %s%s' % (what, code, ' (%s)' % why if why else ''), e)
    h3 = X.parse_header(A3)
    r = S.retarget(A3, 'SARC0015')
    hr = X.parse_header(r)
    check(len(r) == X.HDR and (hr.slot, hr.autosave, hr.index, hr.checksum_ok) == ('SARC0015', 0x10000, 15, True) and
          (hr.title, hr.time, hr.list_param, hr.percent, hr.version, hr.clear, hr.decoded, hr.end) ==
          (h3.title, h3.time, h3.list_param, h3.percent, h3.version, h3.clear, h3.decoded, h3.end),
          "C retarget to the Autosave: its name, number, Autosave mark and a good checksum; title, time, list value, "
          "percentage and sizes stay", hr)
    moved = set(range(X.OFF_SLOT, X.OFF_AUTOSAVE + 4)) | set(range(X.OFF_INDEX, X.OFF_CHECKSUM + 4))
    diff = [i for i in range(X.HDR) if r[i] != A3[i]]
    check(set(diff) <= moved, 'C ... and no other byte of the header changes', [hex(i) for i in diff if i not in moved])
    h1 = X.parse_header(S.retarget(A15, 'SARC0001'))
    check((h1.slot, h1.autosave, h1.index, h1.checksum_ok, h1.title) == ('SARC0001', 0, 1, True, '(Autosave) Gear Up'),
          'C retarget from the Autosave to SARC0001: the Autosave mark goes, number 1', h1)
    for slot in ('Player', 'SARC0016', 'sarc0003'):
        check(code_of(error_of(S.retarget, A3, slot)) == 'pc_bad_slot', 'C retarget to %s: pc_bad_slot' % slot)


# ---------------------------------------------------------------- D finding the folder
def part_find():
    base = fresh('find')
    data, prov = game(base / 'vodka')
    c3 = prov / S.container_folder('SARC0003')
    levels = [('the data folder (a string)', str(data)), ('a folder with data in it', data.parent), ('7952987A', data / S.TITLE_ID),
              ('saves', data / S.TITLE_ID / 'saves'), ('the user folder', prov.parent), ('the config folder', prov),
              ('a container folder', c3), ('a version folder', c3 / 'v3'), ('a file in a version folder', c3 / 'v3' / 'manifest'),
              ('a folder one below a version folder', c3 / 'v3' / 'x')]
    for what, p in levels:
        got = S.data_root(p)
        check(got == data, 'D data_root from %s: the data folder' % what, got)
    lower = base / 'lower' / 'data'
    (lower / '7952987a' / 'saves').mkdir(parents=True)
    check(S.data_root(lower) == lower and S.data_root(lower / '7952987a') == lower, 'D data_root: 7952987A matched without case')
    (base / 'docs').mkdir()
    (base / 'only' / S.TITLE_ID).mkdir(parents=True)
    (base / 'file' / S.TITLE_ID).mkdir(parents=True)
    (base / 'file' / S.TITLE_ID / 'saves').write_bytes(b'x')
    (base / 'afile.txt').write_bytes(b'x')
    refused = [('a folder with nothing of the game', base / 'docs'), ('7952987A without saves', base / 'only'),
               ('a "saves" that is a file', base / 'file'), ('a folder that is not there', base / 'missing'),
               ('a file', base / 'afile.txt'), ('a relative path', 'vodka/data'), ('an empty path', ''), ('None', None),
               ('a folder too far inside (8 below 7952987A)', c3 / 'v3' / 'a' / 'b' / 'c')]
    for what, p in refused:
        got = S.data_root(p)
        check(got is None, 'D data_root refuses %s: None' % what, got)
    here = os.getcwd()
    try:
        os.chdir(base)
        got = S.data_root('vodka/data')
    finally:
        os.chdir(here)
    check(got is None, 'D data_root refuses a relative path even where it names a game folder from the working folder', got)
    # junctions: the copies refuse linked records; a linked 7952987A or saves is no game folder
    jt = base / 'jt' / 'data'
    jt.mkdir(parents=True)
    title = base / 'elsewhere' / S.TITLE_ID
    (title / 'saves' / USER / SCID).mkdir(parents=True)
    js = base / 'js' / 'data' / S.TITLE_ID
    js.mkdir(parents=True)
    (base / 'elsewhere2' / 'saves' / USER / SCID).mkdir(parents=True)
    if junction(title, jt / S.TITLE_ID) and junction(base / 'elsewhere2' / 'saves', js / 'saves'):
        check(S.data_root(jt) is None and S.data_root(jt / S.TITLE_ID / 'saves') is None,
              'D data_root refuses a 7952987A that is a junction (also chosen from inside it)')
        check(S.data_root(js.parent) is None and S.data_root(js / 'saves' / USER) is None, 'D data_root refuses a saves folder that is a junction')
        check(not S.plain_dir(jt / S.TITLE_ID) and S.plain_dir(title) and not S.plain_file(jt / S.TITLE_ID),
              'D plain_dir: a junction is not a plain folder, its target is')
    else:
        skip('D data_root and junctions', 'no junction can be made here')
    check(S.plain_file(c3 / 'v3' / '0') and not S.plain_file(c3 / 'v3') and not S.plain_dir(c3 / 'v3' / '0') and
          not S.plain_dir(base / 'missing') and not S.plain_file(base / 'missing'), 'D plain_dir / plain_file: folders, files, nothing')
    check(S.child(data.parent, 'DATA').exists() and S.child(base, 'no-such') == base / 'no-such',
          'D child: a name matched without case; a missing one as asked')

    # copy_root: the converter's forms of a copy of the saves (read only)
    forms = ['', USER + '/' + SCID, 'saves/' + USER + '/' + SCID, S.TITLE_ID + '/saves/' + USER + '/' + SCID,
             'data/' + S.TITLE_ID + '/saves/' + USER + '/' + SCID]
    for i, sub in enumerate(forms):
        top = base / ('copy%d' % i)
        where = top / sub if sub else top
        commit(where / S.container_folder('SARC0003'), 3, 'SARC0003', 'SARC0003', story(A3))
        got = S.copy_root(top)
        check(got == where, 'D copy_root: a copy that starts at %s' % ('its containers' if not sub else sub.split('/')[0] if i > 1 else '<user>'), got)
    check(S.copy_root(data) == prov, 'D copy_root of a game folder: its config folder (the page asks data_root first)', S.copy_root(data))
    got = S.list_folder(S.copy_root(base / 'copy2'))
    check([(r['slot'], r['version'], r['editable']) for r in got['saves']] == [('SARC0003', 3, True)] and 'provider' not in got['saves'][0],
          'D list_folder of a copy: its saves, read the same way (no config folder in a row)', got)
    (base / 'cr-empty').mkdir()
    (base / 'cr-legacy' / 'SARC0003').mkdir(parents=True)
    (base / 'cr-hash' / ('SARC0003~' + FNV['SARC0004'])).mkdir(parents=True)
    (base / 'cr-file').mkdir()
    (base / 'cr-file' / S.container_folder('SARC0003')).write_bytes(b'x')
    (base / 'cr-link').mkdir()
    linked = junction(c3, base / 'cr-link' / S.container_folder('SARC0003'))
    for what, p in [('an empty folder', base / 'cr-empty'), ('a legacy SARC0003 folder only', base / 'cr-legacy'),
                    ("a folder with another name's hash", base / 'cr-hash'), ('a file with a container\'s name', base / 'cr-file'),
                    ('a folder that is not there', base / 'missing'), ('None', None)] + \
            ([('a container folder that is a junction', base / 'cr-link')] if linked else []):
        got = S.copy_root(p)
        check(got is None, 'D copy_root refuses %s: None' % what, got)
    try:
        os.chdir(base)
        got = S.copy_root('copy1')
    finally:
        os.chdir(here)
    check(got is None, 'D copy_root refuses a relative path (SPEC 1.13: absolute paths only), as data_root does', got)

    # providers: every plain saves/<user>/<config>, any config name
    data2, prov2 = game(base / 'two')
    commit(prov2.parent / 'default' / S.container_folder('SARC0001'), 2, 'SARC0001', 'SARC0001', story(A1))
    commit(data2 / S.TITLE_ID / 'saves' / '0009000000000002' / 'cfg' / S.container_folder('SARC0002'), 1, 'SARC0002', 'SARC0002', story(A2))
    (prov2.parent / 'a-file').write_bytes(b'x')
    (data2 / S.TITLE_ID / 'saves' / 'notes.txt').write_bytes(b'x')
    link = junction(prov2, prov2.parent / 'zz-link')
    got = [S.provider_rel(data2, p) for p in S.providers(data2)]
    check(got == [REL, USER + '/default', '0009000000000002/cfg'], 'D providers: every plain <user>/<config> folder, any config name; '
          'files%s left out' % (' and a junction' if link else ''), got)
    rows = [(r['slot'], r['provider']) for r in S.list_saves(data2)['saves']]
    check(rows == [('SARC0001', USER + '/default'), ('SARC0002', '0009000000000002/cfg'), ('SARC0003', REL), ('SARC0015', REL)],
          'D list_saves: the saves of every config folder, each with its folder', rows)
    check(S.provider_at(data2, USER + '/default') == prov2.parent / 'default', 'D provider_at: a config folder by its name')
    for rel in ['nobody/else', USER] + ([USER + '/zz-link'] if link else []):
        check(code_of(error_of(S.provider_at, data2, rel)) == 'pc_no_save', 'D provider_at(%r): pc_no_save' % rel)
    check(S.default_provider(data2, 'SARC0001') == USER + '/default' and S.default_provider(data2, 'SARC0007') == REL,
          'D default_provider: the folder that has the slot, else the one with the most story saves')
    data3, _ = game(base / 'nostory', slots={})
    check(S.default_provider(data3, 'SARC0007') is None, 'D default_provider: None when no folder has a story save (never guessed)')


# ---------------------------------------------------------------- E which version is the save
def part_versions():
    base = fresh('versions')
    data, prov = game(base)
    c = prov / S.container_folder('SARC0003')
    commit(c, 1, 'SARC0003', 'SARC0003', story(save('SARC0003', 1, title='(Test) Older')))     # one the copy hasn't pruned
    (c / 'v4').mkdir()
    (c / 'v4' / 'manifest').write_bytes(b'torn')                                              # torn: the v3 stays the save
    commit(c, 5, 'SARC0003', 'SARC0003', story(save('SARC0003', 5, title='(Test) Staged')), suffix='.new')   # a write in progress
    before = snapshot(data)
    cur = S.current(c)
    check((cur['number'], cur['highest'], cur['top'], cur['newerTorn'], cur['dir']) == (3, 4, 5, True, c / 'v3'),
          'E current: the highest COMPLETE version (v3) over a torn v4; v5.new never read; newerTorn', cur)
    check((cur['name'], cur['display'], cur['blobs'], cur['count'], cur['sizes']) == ('SARC0003', 'SARC0003', [DATA, HEAD], True, [len(A3), 296]),
          'E current: name, display name, blobs, the blobs file and the sizes of v3')
    check(S.read_slot(data, REL, 'SARC0003')[0] == A3 and S.versions(c) == ({1: 'v1', 3: 'v3', 4: 'v4'}, 5),
          'E read_slot gives v3; versions: v1, v3, v4, and 5 the largest number in use', S.versions(c))
    check(S.blob(cur, HEAD) == X.save_game_header(A3) and S.blob(cur, 'Thumb') is None, 'E blob: a blob by its name; None for a name the manifest has not')
    S.list_saves(data)
    check(snapshot(data) == before, 'E reading and listing change nothing')

    def torn(label, make):
        d = base / 'torn' / label.replace(' ', '-').replace('"', '') / S.container_folder('SARC0003')
        commit(d, 3, 'SARC0003', 'SARC0003', story(A3))
        v4 = commit(d, 4, 'SARC0003', 'SARC0003', story(save('SARC0003', 4, title='(Test) Torn')))
        make(v4)
        cur = S.current(d)
        check(S.complete(v4, d.name) is None and cur['number'] == 3 and cur['newerTorn'] and cur['highest'] == 4,
              'E a torn v4 (%s): not complete, v3 is the save, newerTorn' % label, (S.complete(v4, d.name), cur['number']))

    def big_manifest(v):
        names = ['N%02d-' % i + 'y' * 4000 for i in range(20)]
        for i in range(len(names)):
            (v / str(i)).write_bytes(b'b')
        (v / 'blobs').unlink()
        raw = S.manifest('SARC0003', 'x' * 4096, names)
        (v / 'manifest').write_bytes(raw)
        assert len(raw) > S.MAX_MANIFEST and S.parse_manifest(raw) is not None

    def many_blobs(n):
        def make(v):
            for i in range(n):
                (v / str(i)).write_bytes(b'b')
            (v / 'blobs').write_bytes(struct.pack('<I', n))
            (v / 'manifest').write_bytes(S.manifest('SARC0003', 'SARC0003', [DATA, HEAD] + ['B%d' % i for i in range(n - 2)]))
        return make
    torn('no manifest', lambda v: (v / 'manifest').unlink())
    torn('a manifest that does not read', lambda v: (v / 'manifest').write_bytes(STD[:-3]))
    torn('the manifest is a folder', lambda v: ((v / 'manifest').unlink(), (v / 'manifest').mkdir()))
    torn('a blobs count of 3 for 2 blobs', lambda v: (v / 'blobs').write_bytes(struct.pack('<I', 3)))
    torn('a blobs file of 8 bytes', lambda v: (v / 'blobs').write_bytes(struct.pack('<II', 2, 0)))
    torn('the blobs file is a folder', lambda v: ((v / 'blobs').unlink(), (v / 'blobs').mkdir()))
    torn("another container's name", lambda v: (v / 'manifest').write_bytes(S.manifest('SARC0004', 'SARC0004', [DATA, HEAD])))
    torn('a missing blob', lambda v: (v / '1').unlink())
    torn('a blob that is a folder', lambda v: ((v / '1').unlink(), (v / '1').mkdir()))
    torn('a manifest over 64 KiB', big_manifest)
    torn('65 blobs', many_blobs(65))
    d = base / 'b64' / S.container_folder('SARC0003')
    v = commit(d, 4, 'SARC0003', 'SARC0003', story(A3))
    many_blobs(64)(v)
    check(S.complete(v, d.name) is not None and len(S.complete(v, d.name)['blobs']) == 64, 'E 64 blobs is still complete')
    d = base / 'jv' / S.container_folder('SARC0003')
    commit(d, 3, 'SARC0003', 'SARC0003', story(A3))
    if junction(d / 'v3', d / 'v4'):
        cur = S.current(d)
        check(cur['number'] == 3 and cur['newerTorn'], 'E a v4 that is a junction (to v3) is not read: v3 is the save', cur['number'])
    else:
        skip('E a version folder that is a junction', 'no junction can be made here')

    d = base / 'nocount' / S.container_folder('SARC0003')
    commit(d, 3, 'SARC0003', 'SARC0003', story(A3), count=False)
    v = S.complete(d / 'v3', d.name)
    check(v is not None and v['count'] is False and S.complete(c / 'v3', c.name)['count'] is True,
          'E the blobs file: absent is complete too (count False), present and right is count True')
    d = base / 'staged-only' / S.container_folder('SARC0003')
    commit(d, 1, 'SARC0003', 'SARC0003', story(A3), suffix='.new')
    (base / 'empty-slot').mkdir()
    check(S.current(d) is None and S.current(base / 'empty-slot') is None, 'E current: None for a slot with only v1.new, or no version at all')
    d = base / 'damaged' / S.container_folder('SARC0003')
    commit(d, 2, 'SARC0003', 'SARC0003', story(A3))
    (d / 'v2' / 'manifest').unlink()
    check(code_of(error_of(S.current, d)) == 'pc_damaged', 'E current: pc_damaged when versions exist and none is complete')

    d = base / 'odd' / S.container_folder('SARC0003')
    commit(d, 3, 'SARC0003', 'SARC0003', story(A3))
    for n in ('V9', 'v0007', 'v12.new', 'v0', 'vx', 'v3.old', 'v-1', 'v000000000000000000000000004'):
        (d / n).mkdir()
    (d / 'v20').write_bytes(b'a file, not a folder')
    nums, top = S.versions(d)
    check(nums == {3: 'v3', 20: 'v20'} and top == 20, 'E versions: only v<N> (no leading zero, small v) is a version; every v/V<digits>[.new] '
          'counts for the next number, leading zeros too, 27 digits with zeros are not too long', (nums, top))
    check(S.current(d)['number'] == 3, 'E ... a file named v20 is no version: v3 is the save')
    d = base / 'v19' / S.container_folder('SARC0003')
    commit(d, 3, 'SARC0003', 'SARC0003', story(A3))
    (d / 'v1000000000000000000').mkdir()
    # 2026-12-24 (the lead, after this file's first run): versions() no longer refuses, so the slot still reads; it gives no
    # number instead, and write_slot refuses pc_version_full (checked in G with the same 19-digit name)
    check(error_of(S.versions, d) is None and S.versions(d)[1] is None,
          'E versions: a name of 19 digits leaves no number to take (nothing can be numbered past it)')
    e = error_of(S.current, d)
    check(e is None and S.current(d)['number'] == 3, 'E ... but the slot still reads: the copies read only v<N> of up to 18 digits '
          '(VERSION_RE), so its save is still v3', e)


# ---------------------------------------------------------------- F the list
def part_list():
    base = fresh('list')
    data, prov = game(base)

    def slot_dir(slot):
        return prov / S.container_folder(slot)
    commit(slot_dir('SARC0001'), 3, 'SARC0001', 'SARC0001', [(DATA, A1 + bytes(16)), (HEAD, X.save_game_header(A1))])
    commit(slot_dir('SARC0002'), 3, 'SARC0002', 'SARC0002', [(DATA, A2), (HEAD, bytes(296))])
    commit(slot_dir('SARC0004'), 3, 'SARC0004', 'SARC0004', story(A5))                          # a SARC0005 save in SARC0004
    commit(slot_dir('SARC0005'), 3, 'SARC0005', 'SARC0005', [(DATA, A5)])                       # no Save Game Header listed
    commit(slot_dir('SARC0006'), 3, 'SARC0006', 'SARC0006', [(DATA, save('SARC0006', version=X.PS5)), (HEAD, bytes(296))])
    commit(slot_dir('SARC0007'), 3, 'SARC0007', 'SARC0007', [(DATA, b'GARBAGE!' * 64), (HEAD, bytes(296))])
    commit(slot_dir('SARC0008'), 3, 'SARC0008', 'SARC0008', story(A8))
    (slot_dir('SARC0008') / 'v4').mkdir()                                                       # torn newer
    commit(slot_dir('SARC0009'), 3, 'SARC0009', 'SARC0009', story(save('SARC0009')), count=False)
    commit(slot_dir('SARC0010'), 2, 'SARC0010', 'SARC0010', story(save('SARC0010')))
    (slot_dir('SARC0010') / 'v2' / 'manifest').unlink()                                         # nothing complete: damaged
    commit(prov / 'SARC0011~0000000000000000', 1, 'SARC0011', 'SARC0011', story(save('SARC0011')))   # a hash that isn't its name's
    (prov / 'SARC0012').mkdir()                                                                 # VODKA's older layout
    (prov / 'SARC0012' / 'Save%20Game%20Data').write_bytes(save('SARC0012'))
    (prov / 'SARC0014').write_bytes(b'a file, not a legacy folder')
    big = commit(slot_dir('SARC0013'), 3, 'SARC0013', 'SARC0013', [(DATA, b''), (HEAD, bytes(296))])
    with open(big / '0', 'wb') as fh:
        fh.truncate(X.MAX_FILE + 1)
    before = snapshot(data)
    got = S.list_saves(data)
    check(snapshot(data) == before, 'F list_saves changes nothing')
    rows = {r['slot']: r for r in got['saves']}
    check([r['slot'] for r in got['saves']] == ['SARC0001', 'SARC0002', 'SARC0003', 'SARC0004', 'SARC0005', 'SARC0006', 'SARC0007',
                                                'SARC0008', 'SARC0009', 'SARC0013', 'SARC0015'],
          'F the rows: every story container with a complete version, by slot', [r['slot'] for r in got['saves']])
    r = rows['SARC0003']
    want = {'slot': 'SARC0003', 'folder': S.container_folder('SARC0003'), 'version': 3, 'display': 'SARC0003', 'editable': True,
            'why': None, 'title': '(Test) Slam Dunk', 'time': T3, 'percent': 37.5, 'newerTorn': False, 'count': True, 'size': len(A3),
            'provider': REL}
    check(r == want, 'F a good save: editable, with its title, time, percentage, version, folder and provider', {k: (r.get(k), v) for k, v in want.items() if r.get(k) != v})
    check(rows['SARC0015']['editable'] and rows['SARC0015']['title'] == '(Autosave) Gear Up', 'F the Autosave: editable, its title')
    for slot, why, what in [('SARC0001', 'trailing', 'bytes after the save\'s end'), ('SARC0002', 'header_mismatch', 'a "1" that does not go with "0"'),
                            ('SARC0004', 'slot_mismatch', 'a save of another slot in the folder'), ('SARC0005', 'bad_manifest', 'a manifest without the header blob'),
                            ('SARC0006', 'not_xbox', 'a PS5 container'), ('SARC0007', 'xbox_not_a_save', 'a "0" that is no save'),
                            ('SARC0013', 'too_big', 'a "0" over 32 MiB')]:
        r = rows[slot]
        check(r['editable'] is False and r['why'] == why, 'F %s: not editable, why %s' % (what, why), (r['editable'], r['why']))
    check(rows['SARC0004']['title'] == '(Test) Save 5' and rows['SARC0007']['title'] is None,
          'F ... a row still says what it can (the title of a save that reads, none for a file that is no save)')
    check(rows['SARC0008']['editable'] and rows['SARC0008']['version'] == 3 and rows['SARC0008']['newerTorn'],
          'F a torn newer version: v3 is editable, newerTorn says the game may be saving')
    check(rows['SARC0009']['editable'] and rows['SARC0009']['count'] is False, 'F a version without the blobs file: editable, count False')
    check(got['other'] == 2 and got['damaged'] == ['SARC0010'] and got['legacy'] == ['SARC0012'],
          'F other = 2 (Player, settings); damaged = SARC0010; legacy = SARC0012 (a file named SARC0014 and a folder whose hash '
          'is not its name\'s are left out)', (got['other'], got['damaged'], got['legacy']))
    check(code_of(error_of(S.read_slot, data, REL, 'SARC0012')) == 'pc_no_save' and code_of(error_of(S.read_slot, data, REL, 'SARC0016')) == 'pc_bad_slot'
          and code_of(error_of(S.read_slot, data, REL, 'SARC0010')) == 'pc_damaged' and code_of(error_of(S.read_slot, data, 'x/y', 'SARC0003')) == 'pc_no_save',
          'F read_slot: a legacy slot pc_no_save, SARC0016 pc_bad_slot, a damaged slot pc_damaged, an unknown config folder pc_no_save')
    e = error_of(S.read_slot, data, REL, 'SARC0002')
    check(code_of(e) == 'pc_unreadable' and why_of(e) == 'header_mismatch', 'F read_slot of a save that is not exactly as the game writes it: '
          'pc_unreadable with why (never an older version instead)', e)
    asav, h, v = S.read_slot(data, REL, 'SARC0003')
    check(asav == A3 and h.slot == 'SARC0003' and v['number'] == 3, 'F read_slot of a good save: (asav, header, version)')

    # two folders for one slot (the hash in other case): neither is read or written
    twin = 'SARC0003~' + FNV['SARC0003'].upper()
    before = snapshot(data)
    with with_twin(prov, twin):
        e1 = error_of(S.container_dir, prov, 'SARC0003')
        listed = S.list_saves(data)
        e2 = error_of(S.read_slot, data, REL, 'SARC0003')
        e3 = error_of(S.write_slot, data, REL, 'SARC0003', save('SARC0003', 777), base / 'backups', False, EXP3)
    check(code_of(e1) == 'pc_damaged', 'F two folders for one slot: container_dir raises pc_damaged', e1)
    check('SARC0003' in listed['damaged'] and 'SARC0003' not in [r['slot'] for r in listed['saves']] and
          'SARC0015' in [r['slot'] for r in listed['saves']], 'F ... the list says damaged, no row for it; the other slots are as they were', listed['damaged'])
    check(code_of(e2) == 'pc_damaged' and code_of(e3) == 'pc_damaged' and snapshot(data) == before and not (base / 'backups').exists(),
          'F ... read_slot and write_slot refuse with pc_damaged, nothing changes', (e2, e3))
    (prov / 'not-a-folder').write_bytes(b'x')
    (prov / S.container_folder('SARC0014')).write_bytes(b'a file with the name of a container folder')
    check(code_of(error_of(S.container_dir, prov, 'SARC0014')) == 'pc_damaged' and 'SARC0014' in S.list_saves(data)['damaged'],
          'F a file with the name of a container folder: pc_damaged, listed as damaged')
    link = junction(slot_dir('SARC0003'), prov / S.container_folder('SARC0011'))
    if link:
        check(code_of(error_of(S.container_dir, prov, 'SARC0011')) == 'pc_damaged' and 'SARC0011' in S.list_saves(data)['damaged'],
              'F a container folder that is a junction: pc_damaged, listed as damaged')
    else:
        skip('F a container folder that is a junction', 'no junction can be made here')


# ---------------------------------------------------------------- G write_slot
def part_write_round_trip():
    base, data, prov, backups = fixture('round-trip')
    c3 = prov / S.container_folder('SARC0003')
    commit(c3, 1, 'SARC0003', 'SARC0003', story(save('SARC0003', 1, title='(Test) Older')))
    (c3 / 'v3' / '2').write_bytes(b'extra blob')
    (c3 / 'v3' / 'blobs').write_bytes(struct.pack('<I', 3))
    (c3 / 'v3' / 'manifest').write_bytes(S.manifest('SARC0003', 'Shown name', [DATA, HEAD, 'Thumb']))
    before, prov_before = snapshot(data), snapshot(prov)
    j = jsav(123456)
    new = seal(j, 'SARC0003', title='(Test) Slam Dunk', when=T3 + 60)
    calls = []

    def running():
        calls.append(1)
        return False
    rec, order = failing_write(None, None)
    with rec:
        out = S.write_slot(data, REL, 'SARC0003', new, backups, running, expect=list(EXP3))
    after = snapshot(data)
    base_v = '%s/saves/%s/%s/%s/v4' % (S.TITLE_ID, USER, SCID, c3.name)
    added = {k: v for k, v in after.items() if k not in before}
    check(kept(before, after), 'G round trip: every file and folder of before is still there, byte for byte (v1 and v3 too)')
    check(added == {base_v + '/': None, base_v + '/0': new, base_v + '/1': X.save_game_header(new), base_v + '/2': b'extra blob',
                    base_v + '/blobs': struct.pack('<I', 3), base_v + '/manifest': (c3 / 'v3' / 'manifest').read_bytes()},
          'G ... only v4 is new: the save, its header, the other blob as it was, the blobs file (v3 had one), the manifest of v3 '
          '(display name and blob list) byte for byte', sorted(added))
    check(order == ['0', '1', '2', 'blobs', 'manifest'], 'G ... the files written in order, the blobs file before the manifest, the manifest last', order)
    check(calls == [1, 1], 'G ... the game checked twice: at the start and right before the rename', len(calls))
    check((out['slot'], out['version'], out['previous'], out['new'], out['provider'], out['folder'], out['blobsFile'], out['verified'], out['running']) ==
          ('SARC0003', 4, 3, False, REL, c3.name, True, True, False) and out['sha256'] == sha(new) and
          (out['title'], out['time']) == ('(Test) Slam Dunk', T3 + 60), 'G ... the answer: slot, version 4, previous 3, folder, sha256, title and time', out)
    asav, h, v = S.read_slot(data, REL, 'SARC0003')
    check(asav == new and v['number'] == 4 and X.decode(asav, FAKE)[0] == j, 'G ... read back: v4 is the save and opens to the edited JSAV')
    row = next(r for r in S.list_saves(data)['saves'] if r['slot'] == 'SARC0003')
    check(row['version'] == 4 and row['editable'] and row['display'] == 'Shown name', 'G ... the list shows v4, editable, its display name kept')
    b = Path(out['backup'])
    info = json.loads((b / 'info.json').read_text('utf-8'))
    check(b.parent == backups and sorted(os.listdir(b)) == [USER, 'info.json'], 'G the copy: a folder of its own in the backup folder, with info.json', sorted(os.listdir(b)))
    check(info == dict(info, mark=S.BACKUP_MARK, root=str(data), provider=REL, slot='SARC0003', version=3, files=len(files_only(prov_before))),
          'G ... info.json: our mark, the folder, the config folder, the slot, the version replaced, how many files', info)
    copied = files_only(snapshot(b / USER / SCID))
    check(copied == files_only(prov_before), 'G ... every file of the config folder (every container, every version) copied byte for byte',
          sorted(set(copied) ^ set(files_only(prov_before))))
    check(S.backup_of(backups, data, REL, 'SARC0003', 3) == b / USER / SCID / c3.name and S.backup_of(backups, data, REL, 'SARC0003', 2) is None
          and S.backup_of(backups, base / 'elsewhere', REL, 'SARC0003', 3) is None and S.backup_of(backups, data, REL, 'SARC0015', 3) is None,
          'G backup_of: the slot\'s folder in the copy made before v4; None for another version, folder or slot')
    # the next write starts from the new version
    new2 = save('SARC0003', 2222, when=T3 + 120)
    e = error_of(S.write_slot, data, REL, 'SARC0003', new2, backups, False, EXP3)
    out2 = S.write_slot(data, REL, 'SARC0003', new2, backups, False, (4, sha(new)))
    check(code_of(e) == 'pc_changed' and (out2['version'], out2['previous']) == (5, 4) and S.read_slot(data, REL, 'SARC0003')[0] == new2,
          'G the next write: the old expect is pc_changed, the new one writes v5 over v4', (e, out2['version']))
    check(len([p for p in backups.iterdir() if p.is_dir()]) == 2, 'G ... a copy for each write')

    # a version without the blobs file gets none
    base, data, prov, backups = fixture('round-trip-plain', count=False)
    rec, order = failing_write(None, None)
    with rec:
        out = S.write_slot(data, REL, 'SARC0003', new, backups, False, EXP3)
    v4 = prov / S.container_folder('SARC0003') / 'v4'
    check(out['blobsFile'] is False and sorted(os.listdir(v4)) == ['0', '1', 'manifest'] and order == ['0', '1', 'manifest'] and
          (v4 / 'manifest').read_bytes() == STD, 'G a version without the blobs file: the new one has none either; the standard 62-byte manifest', sorted(os.listdir(v4)))


def part_write_new_slot():
    new6 = save('SARC0006', 66, title='(Test) Six')
    base, data, prov, backups = fixture('new-slot')
    before = snapshot(data)
    out = S.write_slot(data, REL, 'SARC0006', new6, backups, False, None)
    c6 = prov / S.container_folder('SARC0006')
    check((out['version'], out['previous'], out['new'], out['blobsFile']) == (1, None, True, True) and sorted(os.listdir(c6)) == ['v1'] and
          sorted(os.listdir(c6 / 'v1')) == ['0', '1', 'blobs', 'manifest'], 'G a new slot: its folder with v1, and the blobs file as the other containers have it', out)
    check((c6 / 'v1' / 'manifest').read_bytes() == S.manifest('SARC0006', 'SARC0006', [DATA, HEAD]) and (c6 / 'v1' / 'blobs').read_bytes() == struct.pack('<I', 2)
          and (c6 / 'v1' / '1').read_bytes() == X.save_game_header(new6) and S.read_slot(data, REL, 'SARC0006')[0] == new6,
          'G ... the standard manifest, a count of 2, the Save Game Header, and it reads back')
    check(kept(before, snapshot(data)), 'G ... nothing else changed')
    check(json.loads((Path(out['backup']) / 'info.json').read_text('utf-8'))['version'] == 0, 'G ... its copy says no version was there (0)')
    base, data, prov, backups = fixture('new-slot-plain', count=False)
    out = S.write_slot(data, REL, 'SARC0006', new6, backups, False, None)
    check(out['blobsFile'] is False and sorted(os.listdir(prov / S.container_folder('SARC0006') / 'v1')) == ['0', '1', 'manifest'],
          'G a new slot where no container has the blobs file: none either')
    # 2026-12-27 the rule changed (the owner's own VehicleForge folder has story saves with and without the blobs file, put
    # there by other tools, so "every container must agree" refused every new slot there): a new slot follows the newest
    # complete version of the containers only the game itself writes (Player, SettingsProfileSettings); without those, the
    # story saves, which must all agree. A folder where that does not decide it is still refused.
    base, data, prov, backups = fixture('new-slot-mixed')
    pv = prov / S.container_folder('Player') / 'v2'
    (pv / 'blobs').unlink()
    os.utime(prov / S.container_folder('SettingsProfileSettings') / 'v1', (1000, 1000))
    os.utime(pv, (2000, 2000))
    out = S.write_slot(data, REL, 'SARC0006', new6, backups, False, None)
    check(out['blobsFile'] is False and sorted(os.listdir(prov / S.container_folder('SARC0006') / 'v1')) == ['0', '1', 'manifest'],
          'G a new slot in a mixed folder: decided by the newest of Player and the settings (Player, without the blobs file): none either', out)
    base = fresh('new-slot-mixed-story')
    data, prov = game(base, slots={'SARC0003': A3}, extra=False)
    commit(prov / S.container_folder('SARC0015'), 3, 'SARC0015', 'SARC0015', story(A15), count=False)
    before = snapshot(data)
    e = error_of(S.write_slot, data, REL, 'SARC0006', new6, base / 'backups', False, None)
    check(code_of(e) == 'pc_blobs_unknown' and snapshot(data) == before and not (base / 'backups').exists(),
          'G a new slot with no Player or settings, where the story saves disagree about the blobs file: still pc_blobs_unknown, nothing changed, no copy', e)
    check(code_of(error_of(S.blobs_for_new, prov)) == 'pc_blobs_unknown', 'G ... and blobs_for_new (the plan\'s question) says so too')
    base = fresh('new-slot-none')
    data, prov = game(base, slots={}, extra=False)
    e = error_of(S.write_slot, data, REL, 'SARC0006', new6, base / 'backups', False, None)
    check(code_of(e) == 'pc_blobs_unknown' and sorted(os.listdir(prov)) == [], 'G a new slot in a config folder without any container: '
          'pc_blobs_unknown (the folder\'s own way is not known)', e)
    base, data, prov, backups = fixture('new-slot-staged')
    c6 = prov / S.container_folder('SARC0006')
    (c6 / 'v1.new').mkdir(parents=True)
    out = S.write_slot(data, REL, 'SARC0006', new6, backups, False, None)
    check(out['version'] == 2 and out['new'] and sorted(os.listdir(c6)) == ['v1.new', 'v2'], 'G a slot folder with only a crash\'s v1.new: '
          'the save goes in as v2, v1.new stays', sorted(os.listdir(c6)))


def part_write_numbers():
    new3 = save('SARC0003', 777)
    base, data, prov, backups = fixture('numbers')
    c3 = prov / S.container_folder('SARC0003')
    (c3 / 'v4.new').mkdir()
    (c3 / 'v4.new' / '0').write_bytes(b'left by a crash')
    (c3 / 'v0007').mkdir()
    before = snapshot(data)
    out = S.write_slot(data, REL, 'SARC0003', new3, backups, False, EXP3)
    check(out['version'] == 8 and out['previous'] == 3 and kept(before, snapshot(data)),
          'G the number skips past v4.new and v0007 (leading zeros): v8; neither is touched', out['version'])
    base, data, prov, backups = fixture('numbers-2')
    c3 = prov / S.container_folder('SARC0003')
    (c3 / 'V9').mkdir()
    (c3 / 'v12.new').mkdir()
    check(S.write_slot(data, REL, 'SARC0003', new3, backups, False, EXP3)['version'] == 13, 'G ... and past V9 (capital V) and v12.new: v13')
    base, data, prov, backups = fixture('numbers-torn')
    c3 = prov / S.container_folder('SARC0003')
    (c3 / 'v4').mkdir()
    (c3 / 'v4' / 'manifest').write_bytes(b'torn')
    before = snapshot(data)
    out = S.write_slot(data, REL, 'SARC0003', new3, backups, False, EXP3)
    check((out['version'], out['previous']) == (5, 3) and kept(before, snapshot(data)), 'G a torn v4 above v3: the save goes in as v5, v4 stays as it is')
    base, data, prov, backups = fixture('numbers-19')
    (prov / S.container_folder('SARC0003') / 'v1000000000000000000').mkdir()
    before = snapshot(data)
    e = error_of(S.write_slot, data, REL, 'SARC0003', new3, backups, False, EXP3)
    check(code_of(e) == 'pc_version_full' and snapshot(data) == before and not backups.exists(), 'G a version name of 19 digits: pc_version_full, nothing changed', e)
    base, data, prov, backups = fixture('numbers-18')
    commit(prov / S.container_folder('SARC0003'), 999999999999999999, 'SARC0003', 'SARC0003', story(A3))
    before = snapshot(data)
    e = error_of(S.write_slot, data, REL, 'SARC0003', new3, backups, False, (999999999999999999, sha(A3)))
    check(code_of(e) == 'pc_version_full' and snapshot(data) == before and not backups.exists(),
          'G the save at v999999999999999999 (18 digits): the next number would need 19, pc_version_full, nothing changed', e)


def part_write_refusals():
    base, data, prov, backups = fixture('refuse')
    (prov / 'SARC0008').mkdir()
    (prov / 'SARC0008' / 'Save%20Game%20Data').write_bytes(save('SARC0008'))                  # the older layout
    (prov / S.container_folder('SARC0009') / 'v1.new').mkdir(parents=True)                    # a slot folder with no version yet
    (prov / 'SARC0009').mkdir()                                                               # ... and the older layout beside it
    commit(prov / S.container_folder('SARC0010'), 2, 'SARC0010', 'SARC0010', story(save('SARC0010')))
    (prov / S.container_folder('SARC0010') / 'v2' / 'manifest').unlink()                      # versions, none complete
    commit(prov / S.container_folder('SARC0011'), 3, 'SARC0011', 'SARC0011', [(DATA, save('SARC0011')), (HEAD, bytes(296))])
    (base / 'nothing').mkdir()
    before = snapshot(data)
    new3, new6 = save('SARC0003', 777), save('SARC0006', 6)
    W = S.write_slot
    cases = [
        ('a slot past the Autosave (SARC0016)', lambda: W(data, REL, 'SARC0016', new3, backups, False, EXP3), 'pc_bad_slot'),
        ('the Player container', lambda: W(data, REL, 'Player', new3, backups, False, EXP3), 'pc_bad_slot'),
        ('a save made for another slot', lambda: W(data, REL, 'SARC0004', new3, backups, False, None), 'pc_unreadable'),
        ('a PS5 container', lambda: W(data, REL, 'SARC0003', P3, backups, False, EXP3), 'pc_unreadable'),
        ('a save with bytes after its end', lambda: W(data, REL, 'SARC0003', new3 + bytes(16), backups, False, EXP3), 'pc_unreadable'),
        ('a file that is no save', lambda: W(data, REL, 'SARC0003', b'GARBAGE!' * 64, backups, False, EXP3), 'xbox_not_a_save'),
        ('a copy (its config folder given as the root)', lambda: W(prov, REL, 'SARC0003', new3, backups, False, EXP3), 'pc_copy_only'),
        ('a copy (7952987A given as the root)', lambda: W(data / S.TITLE_ID, REL, 'SARC0003', new3, backups, False, EXP3), 'pc_copy_only'),
        ('a folder that is no game folder', lambda: W(base / 'nothing', REL, 'SARC0003', new3, backups, False, EXP3), 'pc_copy_only'),
        ('the game open (True)', lambda: W(data, REL, 'SARC0003', new3, backups, True, EXP3), 'pc_running'),
        ('the game open (a function that says True)', lambda: W(data, REL, 'SARC0003', new3, backups, lambda: True, EXP3), 'pc_running'),
        ("can't tell whether the game is open (None)", lambda: W(data, REL, 'SARC0003', new3, backups, None, EXP3), 'pc_running_unknown'),
        ("can't tell (a function that says None)", lambda: W(data, REL, 'SARC0003', new3, backups, lambda: None, EXP3), 'pc_running_unknown'),
        ('anything else than False (0)', lambda: W(data, REL, 'SARC0003', new3, backups, 0, EXP3), 'pc_running_unknown'),
        ('anything else than False ("no")', lambda: W(data, REL, 'SARC0003', new3, backups, 'no', EXP3), 'pc_running_unknown'),
        ('a config folder that is not there', lambda: W(data, 'nobody/else', 'SARC0003', new3, backups, False, EXP3), 'pc_no_save'),
        ('expect with another version number', lambda: W(data, REL, 'SARC0003', new3, backups, False, (2, sha(A3))), 'pc_changed'),
        ('expect with another sha256', lambda: W(data, REL, 'SARC0003', new3, backups, False, (3, '0' * 64)), 'pc_changed'),
        ('expect None while the slot has a save', lambda: W(data, REL, 'SARC0003', new3, backups, False, None), 'pc_changed'),
        ('expect given for a slot that has no save', lambda: W(data, REL, 'SARC0006', new6, backups, False, EXP3), 'pc_changed'),
        ('a slot in the older layout (SARC0008)', lambda: W(data, REL, 'SARC0008', save('SARC0008'), backups, False, None), 'pc_legacy'),
        ('a slot folder without a version and the older layout beside it', lambda: W(data, REL, 'SARC0009', save('SARC0009'), backups, False, None), 'pc_legacy'),
        ('a slot with versions and none complete', lambda: W(data, REL, 'SARC0010', save('SARC0010'), backups, False, None), 'pc_damaged'),
        ('a slot whose save is not as the game writes it', lambda: W(data, REL, 'SARC0011', save('SARC0011', 1), backups, False, (3, sha(save('SARC0011')))), 'pc_unreadable'),
    ]
    for what, fn, code in cases:
        e = error_of(fn)
        check(code_of(e) == code and snapshot(data) == before and not backups.exists(),
              'G write_slot refuses %s: %s, nothing changed, no copy made' % (what, code), e)
    e = error_of(W, data, REL, 'SARC0011', save('SARC0011', 1), backups, False, (3, sha(save('SARC0011'))))
    check(why_of(e) == 'header_mismatch', 'G ... the save that is not as the game writes it says why (header_mismatch)', e)

    # the game opens, or the slot changes, while the files are written: the second check
    def second(answer, make=None):
        calls = []

        def running():
            calls.append(1)
            if len(calls) == 2 and make:
                make()
            return False if len(calls) == 1 else answer
        return running
    for what, answer, code in [('the game opens while we write', True, 'pc_running'), ("can't tell any more at the second check", None, 'pc_running_unknown')]:
        base, data, prov, backups = fixture('second-' + code)
        before = snapshot(data)
        e = error_of(S.write_slot, data, REL, 'SARC0003', new3, backups, second(answer), EXP3)
        check(code_of(e) == code and snapshot(data) == before, 'G %s: %s, our v4.new taken out, nothing of the game\'s changed' % (what, code), e)
    base, data, prov, backups = fixture('between-commit')
    c3 = prov / S.container_folder('SARC0003')
    game_save = save('SARC0003', 5, title='(Test) The game saved')
    before = snapshot(data)
    e = error_of(S.write_slot, data, REL, 'SARC0003', new3, backups,
                 second(False, lambda: commit(c3, 5, 'SARC0003', 'SARC0003', story(game_save))), EXP3)
    check(code_of(e) == 'pc_changed' and sorted(os.listdir(c3)) == ['v3', 'v5'] and S.read_slot(data, REL, 'SARC0003')[0] == game_save and
          kept(before, snapshot(data)), 'G the game saves the slot (v5) between the checks: pc_changed, our v4.new taken out, the game\'s v5 is the save', (e, sorted(os.listdir(c3))))
    base, data, prov, backups = fixture('between-stage')
    c3 = prov / S.container_folder('SARC0003')
    e = error_of(S.write_slot, data, REL, 'SARC0003', new3, backups, second(False, lambda: (c3 / 'v5.new').mkdir()), EXP3)
    check(code_of(e) == 'pc_changed' and sorted(os.listdir(c3)) == ['v3', 'v5.new'], 'G the game starts saving (v5.new) between the checks: pc_changed, its v5.new stays', (e, sorted(os.listdir(c3))))
    base, data, prov, backups = fixture('between-new')
    c6 = prov / S.container_folder('SARC0006')
    e = error_of(S.write_slot, data, REL, 'SARC0006', new6, backups,
                 second(False, lambda: commit(c6, 2, 'SARC0006', 'SARC0006', story(save('SARC0006', 2)))), None)
    check(code_of(e) == 'pc_changed' and sorted(os.listdir(c6)) == ['v2'], 'G the game saves a new slot meanwhile: pc_changed, our v1.new out, '
          'its folder and v2 stay', (e, sorted(os.listdir(c6)) if c6.exists() else None))


def part_write_races():
    new3, new6 = save('SARC0003', 777), save('SARC0006', 6)
    # the game stages the very number we picked, between our look and our mkdir: its folder is never taken out
    base, data, prov, backups = fixture('race-new')
    c3 = prov / S.container_folder('SARC0003')
    real_mkdir = Path.mkdir

    def mkdir(p, *a, **k):
        if p.name == 'v4.new' and not os.path.lexists(p):
            real_mkdir(p)
            (p / '0').write_bytes(b'the game is writing')
        return real_mkdir(p, *a, **k)
    with patch.object(Path, 'mkdir', mkdir):
        e = error_of(S.write_slot, data, REL, 'SARC0003', new3, backups, False, EXP3)
    check(isinstance(e, S.PcError) and (c3 / 'v4.new' / '0').read_bytes() == b'the game is writing' and sorted(os.listdir(c3 / 'v4.new')) == ['0']
          and 'left' not in e.info and not backups.exists(), 'G a v4.new that appears between our look and our mkdir is the game\'s: '
          'the failed write never removes it (%s)' % code_of(e), e)
    # a crash's v4.new stays when our write (v5) fails
    base, data, prov, backups = fixture('race-old')
    c3 = prov / S.container_folder('SARC0003')
    (c3 / 'v4.new').mkdir()
    (c3 / 'v4.new' / '0').write_bytes(b'left by a crash')
    before = snapshot(data)
    ctx, _ = failing_write(2, ERRORS[2][1])
    with ctx:
        e = error_of(S.write_slot, data, REL, 'SARC0003', new3, backups, False, EXP3)
    check(code_of(e) == 'pc_disk_full' and snapshot(data) == before, 'G a crash\'s v4.new stays when the write of v5 fails (only v5.new is taken out)', e)
    # the game makes the new slot's folder between our look and our mkdir: that folder isn't ours to take out
    base, data, prov, backups = fixture('race-slot')
    real_cd = S.container_dir

    def late(p, name):
        got = real_cd(p, name)
        if got is None and name == 'SARC0006':
            (Path(p) / S.container_folder(name)).mkdir()
        return got
    with patch.object(S, 'container_dir', late):
        e = error_of(S.write_slot, data, REL, 'SARC0006', new6, backups, False, None)
    c6 = prov / S.container_folder('SARC0006')
    check(isinstance(e, S.PcError) and c6.is_dir(), 'G a slot folder that appears between our look and our mkdir is never removed by the failed write '
          '(_undo takes out only what this write made)', (code_of(e), c6.is_dir()))


def part_backups():
    new3 = save('SARC0003', 777)
    base, data, prov, backups = fixture('prune')
    backups.mkdir(parents=True)
    old = ['20000101-%06d-SARC0003-v1' % i for i in range(61)]
    for n in old:
        (backups / n).mkdir()
        (backups / n / 'info.json').write_text(json.dumps({'mark': S.BACKUP_MARK, 'slot': 'SARC0003'}), 'utf-8')
    (backups / 'zz-foreign').mkdir()
    (backups / 'zz-foreign' / 'keep.txt').write_bytes(b'not ours')
    (backups / '00-other').mkdir()
    (backups / '00-other' / 'info.json').write_text(json.dumps({'mark': 'somebody-else'}), 'utf-8')
    (backups / '00-list').mkdir()
    (backups / '00-list' / 'info.json').write_text('[1, 2]', 'utf-8')
    (backups / 'notes.txt').write_bytes(b'a file')
    out = S.write_slot(data, REL, 'SARC0003', new3, backups, False, EXP3, now=1797000000)
    ours = sorted(p.name for p in backups.iterdir() if p.is_dir() and (p / 'info.json').is_file() and
                  isinstance(json.loads((p / 'info.json').read_text('utf-8')), dict) and json.loads((p / 'info.json').read_text('utf-8')).get('mark') == S.BACKUP_MARK)
    check(Path(out['backup']).name == '20261211-144000-SARC0003-v3' and json.loads((Path(out['backup']) / 'info.json').read_text('utf-8'))['made'] == 1797000000,
          'G the copy is named <time>-<slot>-v<N> from now, and says when it was made', Path(out['backup']).name)
    check(len(ours) == 60 and old[0] not in ours and old[1] not in ours and old[2] in ours and Path(out['backup']).name in ours,
          'G pruning: of our own copies the newest 60 stay (the 2 oldest of 62 go)', len(ours))
    check((backups / 'zz-foreign' / 'keep.txt').read_bytes() == b'not ours' and (backups / '00-other' / 'info.json').is_file() and
          (backups / '00-list').is_dir() and (backups / 'notes.txt').is_file(), 'G ... nothing that is not ours is touched (a folder without our mark, a file)')
    ctx, _ = failing_write(1, ERRORS[2][1])                   # a write that fails after its copy, then the same write again
    with ctx:
        e = error_of(S.write_slot, data, REL, 'SARC0003', save('SARC0003', 778), backups, False, (4, sha(new3)), now=1797000000)
    out2 = S.write_slot(data, REL, 'SARC0003', save('SARC0003', 778), backups, False, (4, sha(new3)), now=1797000000)
    check(code_of(e) == 'pc_disk_full' and (backups / '20261211-144000-SARC0003-v4').is_dir() and
          Path(out2['backup']).name == '20261211-144000-SARC0003-v4-2' and Path(out['backup']).is_dir(),
          'G two copies of the same slot and version in the same second get names of their own (-2)', Path(out2['backup']).name)

    base, data, prov, backups = fixture('prune-ahead')
    backups.mkdir(parents=True)
    for i in range(60):                                       # 60 copies of ours from a clock that was ahead
        (backups / ('20991231-%06d-SARC0003-v1' % i)).mkdir()
        (backups / ('20991231-%06d-SARC0003-v1' % i) / 'info.json').write_text(json.dumps({'mark': S.BACKUP_MARK}), 'utf-8')
    out = S.write_slot(data, REL, 'SARC0003', new3, backups, False, EXP3)
    check(Path(out['backup']).is_dir() and S.backup_of(backups, data, REL, 'SARC0003', 3) is not None,
          'G the copy made for this write is never pruned, even when 60 copies of ours have later names (a clock that was ahead)',
          (out['backup'], Path(out['backup']).is_dir()))

    base, data, prov, backups = fixture('backup-fails')
    before = snapshot(data)
    with patch.object(S, '_copy_checked', side_effect=OSError(errno.ENOSPC, 'No space left on device')):
        e = error_of(S.write_slot, data, REL, 'SARC0003', new3, backups, False, EXP3)
    check(code_of(e) == 'pc_backup_failed' and snapshot(data) == before and list(backups.iterdir()) == [],
          'G the copy can\'t be made: pc_backup_failed, our v4.new taken out, no half copy left', e)
    real_copy = shutil.copyfile

    def bad_copy(src, dst, *a, **k):
        r = real_copy(src, dst, *a, **k)
        if Path(src).name == '0':
            Path(dst).write_bytes(b'not the same')
        return r
    with patch.object(S.shutil, 'copyfile', bad_copy):
        e = error_of(S.write_slot, data, REL, 'SARC0003', new3, backups, False, EXP3)
    check(code_of(e) == 'pc_backup_failed' and snapshot(data) == before and list(backups.iterdir()) == [],
          'G a copied file that doesn\'t read back the same: pc_backup_failed, nothing left', e)


def part_write_errors():
    new3 = save('SARC0003', 777)
    base, data, prov, backups = fixture('errors')
    c3 = prov / S.container_folder('SARC0003')
    before = snapshot(data)
    real_replace = os.replace
    for what, make, code in ERRORS:
        for at, where in ((1, 'the first file'), (3, 'the third file (blobs)')):
            ctx, _ = failing_write(at, make)
            with ctx:
                e = error_of(S.write_slot, data, REL, 'SARC0003', new3, backups, False, EXP3)
            check(code_of(e) == code and (getattr(e, 'info', {}) or {}).get('path') == str(c3) and 'left' not in e.info and snapshot(data) == before
                  and S.read_slot(data, REL, 'SARC0003')[0] == A3, 'G %s at %s: %s with the folder; the game\'s files as they were' % (what, where, code), e)

        def replace(a, b, *x, _make=make, **k):
            if str(a).endswith('.new'):
                raise _make(b)
            return real_replace(a, b, *x, **k)
        with patch.object(S.os, 'replace', replace):
            e = error_of(S.write_slot, data, REL, 'SARC0003', new3, backups, False, EXP3)
        check(code_of(e) == code and snapshot(data) == before, 'G %s at the rename to v4: %s; nothing left behind' % (what, code), e)
    ctx, _ = failing_write(1, ERRORS[0][1])
    with ctx, patch.dict(os.environ, {'ProgramFiles': str(base)}):
        e = error_of(S.write_slot, data, REL, 'SARC0003', new3, backups, False, EXP3)
    ctx, _ = failing_write(1, ERRORS[0][1])
    with ctx:
        e2 = error_of(S.write_slot, data, REL, 'SARC0003', new3, backups, False, EXP3)
    check(code_of(e) == 'pc_write_denied' and e.info.get('programFiles') is True and 'programFiles' not in e2.info,
          'G a refused write under Program Files says so (programFiles), elsewhere not', (e, e2))
    ro = base / 'read-only.bin'
    ro.write_bytes(b'x')
    os.chmod(ro, stat.S_IREAD)
    try:
        ctx, _ = failing_write(1, lambda p: OSError(errno.EACCES, 'Access is denied', str(ro), 5))
        with ctx:
            e = error_of(S.write_slot, data, REL, 'SARC0003', new3, backups, False, EXP3)
    finally:
        os.chmod(ro, stat.S_IREAD | stat.S_IWRITE)
    check(code_of(e) == 'pc_write_readonly' and snapshot(data) == before, 'G a refused write on a file marked read-only: pc_write_readonly', e)
    real_mkdir = Path.mkdir

    def mkdir(p, *a, **k):
        if p.name.endswith('.new'):
            raise OSError(errno.EACCES, 'Access is denied', str(p), 5)
        return real_mkdir(p, *a, **k)
    shutil.rmtree(backups)
    with patch.object(Path, 'mkdir', mkdir):
        e = error_of(S.write_slot, data, REL, 'SARC0003', new3, backups, False, EXP3)
        e6 = error_of(S.write_slot, data, REL, 'SARC0006', save('SARC0006'), backups, False, None)
    check(code_of(e) == 'pc_write_denied' and e.info.get('path') == str(c3) and code_of(e6) == 'pc_write_denied' and snapshot(data) == before
          and not backups.exists(), 'G the folder for the new version refused: pc_write_denied before any copy; a new slot\'s folder taken out again', (e, e6))

    def replace_denied(a, b, *x, **k):
        if str(a).endswith('.new'):
            raise OSError(errno.EACCES, 'Access is denied', str(b), 5)
        return real_replace(a, b, *x, **k)
    with patch.object(S.os, 'replace', replace_denied), patch.object(S.shutil, 'rmtree', lambda *a, **k: None):
        e = error_of(S.write_slot, data, REL, 'SARC0003', new3, backups, False, EXP3)
    left = c3 / 'v4.new'
    check(code_of(e) == 'pc_write_denied' and e.info.get('left') == str(left) and left.is_dir() and S.current(c3)['number'] == 3 and
          S.read_slot(data, REL, 'SARC0003')[0] == A3, 'G a v4.new of ours that can\'t be taken out is named (left); the copy skips it, v3 is the save', e)
    shutil.rmtree(left, ignore_errors=True)


def part_read_back():
    new3, new6 = save('SARC0003', 777), save('SARC0006', 6)
    base, data, prov, backups = fixture('verify')
    c3 = prov / S.container_folder('SARC0003')
    before = snapshot(data)
    with patch.object(S, '_written_ok', lambda *a: None):
        e = error_of(S.write_slot, data, REL, 'SARC0003', new3, backups, False, EXP3)
        e6 = error_of(S.write_slot, data, REL, 'SARC0006', new6, backups, False, None)
    check(code_of(e) == 'pc_verify_failed' and e.info.get('path') == str(c3) and code_of(e6) == 'pc_verify_failed' and snapshot(data) == before,
          'G a version that does not read back: pc_verify_failed, taken out again (a new slot\'s folder too), the tree as before', (e, e6))
    ctx, _ = failing_write(None, None, short={'1'})
    with ctx:
        e = error_of(S.write_slot, data, REL, 'SARC0003', new3, backups, False, EXP3)
    check(code_of(e) == 'pc_verify_failed' and snapshot(data) == before, 'G a file written one byte short is caught by the read-back: pc_verify_failed, taken out', e)
    real_replace, real_unlink = os.replace, os.unlink

    def replace(a, b, *x, **k):
        if Path(a).name == 'v4':                                  # the rename back to v4.new
            raise OSError(errno.EACCES, 'Access is denied', str(a), 5)
        return real_replace(a, b, *x, **k)
    with patch.object(S, '_written_ok', lambda *a: None), patch.object(S.os, 'replace', replace):
        e = error_of(S.write_slot, data, REL, 'SARC0003', new3, backups, False, EXP3)
    check(code_of(e) == 'pc_verify_failed' and (c3 / 'v4').is_dir() and not (c3 / 'v4' / 'manifest').exists() and S.current(c3)['number'] == 3
          and S.read_slot(data, REL, 'SARC0003')[0] == A3, 'G ... when it can\'t be renamed back, its manifest is taken out: the copies skip it, v3 is the save', e)
    shutil.rmtree(c3 / 'v4', ignore_errors=True)

    def unlink(p, *x, **k):
        if Path(p).name == 'manifest' and Path(p).parent.name == 'v4':
            raise OSError(errno.EACCES, 'Access is denied', str(p), 5)
        return real_unlink(p, *x, **k)
    with patch.object(S, '_written_ok', lambda *a: None), patch.object(S.os, 'replace', replace), patch.object(S.os, 'unlink', unlink):
        e = error_of(S.write_slot, data, REL, 'SARC0003', new3, backups, False, EXP3)
    check(code_of(e) == 'pc_not_removed' and e.info.get('folder') == str(c3 / 'v4') and e.info.get('path') == str(c3),
          'G ... and when not even that works: pc_not_removed, naming the folder to delete by hand', e)
    shutil.rmtree(c3 / 'v4', ignore_errors=True)


# ---------------------------------------------------------------- H newest, from_ps5
def part_newest():
    out = S.newest(A3, J3, FAKE, now=T3 + 100)
    h = X.parse_header(out)
    h3 = X.parse_header(A3)
    check((h.time, h.title, h.slot, h.version, h.checksum_ok) == (T3 + 100, h3.title, 'SARC0003', X.XBOX, True) and X.decode(out, FAKE)[0] == J3,
          'H newest: dated now, same title and slot, and it opens to the same JSAV')
    diff = [i for i in range(len(out)) if out[i] != A3[i]]
    allowed = set(range(X.OFF_TIME, X.OFF_TIME + 8)) | set(range(X.OFF_CHECKSUM, X.OFF_CHECKSUM + 4)) | set(range(len(A3) - X.TAG, len(A3)))
    check(len(out) == len(A3) and set(diff) <= allowed, 'H ... only the time, the header checksum and the trailer change (the game data stays)',
          [hex(i) for i in diff if i not in allowed][:8])
    check(X.parse_header(S.newest(A3, J3, FAKE, now=T3 - 50)).time == T3 + 1 and X.parse_header(S.newest(A3, J3, FAKE, now=T3)).time == T3 + 1,
          'H newest: never earlier than the save\'s own time + 1')
    t = X.parse_header(S.newest(A3, J3, FAKE)).time
    check(abs(t - time.time()) < 60, 'H newest without now: the time of this PC', t)
    for what, args, code in [('a PS5 container', (P3, J3, FAKE), 'pc_unreadable'), ('bytes after its end', (A3 + bytes(16), J3, FAKE), 'pc_unreadable'),
                             ('another JSAV than the one inside', (A3, jsav(1), FAKE), 'xbox_verify_failed'), ('no keys', (A3, J3, None), 'xbox_keys_missing')]:
        check(code_of(error_of(S.newest, *args)) == code, 'H newest refuses %s: %s' % (what, code), error_of(S.newest, *args))
    base, data, prov, backups = fixture('newest')
    edited = jsav(4242)
    dated = S.newest(X.encode(edited, A3, FAKE, version=X.XBOX), edited, FAKE)
    S.write_slot(data, REL, 'SARC0003', dated, backups, False, EXP3)
    back = S.read_slot(data, REL, 'SARC0003')[0]
    hb = X.parse_header(back)
    check(back == dated and X.decode(back, FAKE)[0] == edited and hb.time > T3 and hb.title == h3.title,
          'H an edited save, dated and written: read back it opens to the edit, newer than before, same title')


def part_from_ps5():
    j5 = jsav(5555)
    p5 = seal(j5, 'SARC0005', version=X.PS5, title='(Test) Five')
    h5 = X.parse_header(p5)
    out = S.from_ps5(p5, FAKE, expect=j5)
    ho = X.parse_header(out)
    check(ho.version == X.XBOX and out[X.HDR:h5.end - X.TAG] == p5[X.HDR:h5.end - X.TAG] and (ho.slot, ho.title, ho.time) == (h5.slot, h5.title, h5.time)
          and X.decode(out, FAKE)[0] == j5, 'H from_ps5 to its own slot: 1 to 1 (the same encrypted bytes), version 2, and it opens to the same JSAV')
    for slot, autosave in (('SARC0009', 0), ('SARC0015', 0x10000)):
        moved = S.from_ps5(p5, FAKE, expect=j5, slot=slot)
        hm = X.parse_header(moved)
        check((hm.version, hm.slot, hm.index, hm.autosave, hm.title, hm.time) == (X.XBOX, slot, int(slot[4:]), autosave, h5.title, h5.time) and
              X.decode(moved, FAKE)[0] == j5, 'H from_ps5 moved to %s: the header moved there, version 2, the same JSAV' % slot, hm)
    pa = seal(jsav(15), 'SARC0015', version=X.PS5, title='(Autosave) Pad')
    padded = X.to_ps5_autosave_file(pa)
    out_a = S.from_ps5(padded, FAKE, expect=jsav(15))
    check(len(padded) == X.PS5_AUTOSAVE_SIZE and len(out_a) == len(pa) and out_a[X.HDR:len(pa) - X.TAG] == pa[X.HDR:len(pa) - X.TAG],
          'H from_ps5 of a PS5 Autosave file (2 MiB): ends at the container\'s end, the same encrypted bytes')
    check(code_of(error_of(S.from_ps5, p5, FAKE, expect=jsav(1))) == 'xbox_container_mismatch' and
          code_of(error_of(S.from_ps5, p5, FAKE, expect=jsav(1), slot='SARC0009')) == 'xbox_container_mismatch',
          'H from_ps5: a container that does not hold the expected save is refused (own slot and moved)')
    check(code_of(error_of(S.from_ps5, p5, FAKE, slot='SARC0016')) == 'pc_bad_slot' and code_of(error_of(S.from_ps5, p5, None)) == 'xbox_keys_missing',
          'H from_ps5: SARC0016 pc_bad_slot; without keys xbox_keys_missing')
    base, data, prov, backups = fixture('from-ps5')
    moved = S.from_ps5(p5, FAKE, expect=j5, slot='SARC0009')
    out = S.write_slot(data, REL, 'SARC0009', moved, backups, False, None)
    back = S.read_slot(data, REL, 'SARC0009')[0]
    check(out['version'] == 1 and back == moved and X.decode(back, FAKE)[0] == j5, 'H a PS5 save moved to SARC0009 and written into the PC copy\'s folder: '
          'read back strictly, it opens to the PS5 save\'s JSAV')


def part_real_ps5():
    what = 'H from_ps5 on a real PS5 save'
    if not KEYS_FILE.is_file():
        skip(what, 'no key file on this PC')
        return
    try:
        keys = X.parse_keys(KEYS_FILE.read_bytes())
    except (OSError, X.XboxSaveError) as e:
        skip(what, 'the key file does not read: %s' % code_of(e))
        return
    picked, tries = None, 0
    for chives in sorted(PS5_SAVES.glob('*/sessions/*/dec/sdimg_SAVEDATASARC*/chives.dat'), reverse=True):
        sess = chives.parents[2]
        inner = chives.parent / chives.parent.name.replace('sdimg_SAVEDATA', '')
        if sess.name.count('-') != 1 or not inner.is_file():          # a plain download, with the decrypted JSAV beside it
            continue
        container = X.unwrap_slayer(chives.read_bytes())
        if container is None:
            continue
        tries += 1
        if tries > 4:
            break
        j = inner.read_bytes()
        try:
            back, h = X.decode(container, keys)
        except X.XboxSaveError:
            continue
        if back == j and h.version == X.PS5:
            picked = (container, j, h, sess.name)
            break
    if picked is None:
        skip(what, 'no PS5 download with its decrypted JSAV that opens with the keys on this PC')
        return
    container, j, h, when = picked
    print('     the real PS5 save: %s of the download of %s (%d bytes)' % (h.slot, when, h.end), flush=True)
    raw = bytes(container[:h.end])
    out = S.from_ps5(container, keys, expect=j)
    ho = X.parse_header(out)
    check(ho.version == X.XBOX and len(out) == h.end and out[X.HDR:h.end - X.TAG] == raw[X.HDR:h.end - X.TAG] and (ho.slot, ho.title, ho.time) == (h.slot, h.title, h.time),
          'H real: from_ps5 to its own slot is 1 to 1 (the game\'s encrypted bytes), version 2, same slot, title and time')
    diff = [i for i in range(X.HDR) if out[i] != raw[i]]
    check(set(diff) <= set(range(4, 8)) | set(range(X.OFF_CHECKSUM, X.OFF_CHECKSUM + 4)), 'H real: ... in the header only the version and the checksum differ', diff)
    check(X.decode(out, keys)[0] == j, 'H real: ... and it opens to the PS5 save\'s JSAV')
    other = 'SARC0009' if h.slot != 'SARC0009' else 'SARC0008'
    moved = S.from_ps5(container, keys, expect=j, slot=other)
    hm = X.parse_header(moved)
    check((hm.version, hm.slot, hm.index, hm.title, hm.time) == (X.XBOX, other, int(other[4:]), h.title, h.time) and X.decode(moved, keys)[0] == j,
          'H real: moved to %s it opens to the same JSAV' % other, (hm.slot, hm.index))
    base = fresh('real-ps5')
    data, prov = game(base, slots={})
    S.write_slot(data, REL, h.slot, out, base / 'backups', False, None)
    S.write_slot(data, REL, other, moved, base / 'backups', False, None)
    check(S.read_slot(data, REL, h.slot)[0] == out and S.read_slot(data, REL, other)[0] == moved,
          'H real: both written into a PC copy\'s folder and read back strictly, byte for byte')


def part_empty_slot():
    """2026-12-27: Put back for a slot that had no save (a PS5 save went into an empty slot): empty again, never deleted."""
    new6 = save('SARC0006', 66, title='(Test) Six')
    base, data, prov, backups = fixture('empty-again')
    before = snapshot(data)
    out = S.write_slot(data, REL, 'SARC0006', new6, backups, False, None)
    sha = out['sha256']
    e = error_of(S.empty_slot, data, REL, 'SARC0006', 1, sha, backups, True)
    check(code_of(e) == 'pc_running' and S.container_dir(prov, 'SARC0006') is not None, 'K empty again with the game open: pc_running, the slot as it is', e)
    e = error_of(S.empty_slot, data, REL, 'SARC0006', 1, 'ab' * 32, backups, False)
    check(code_of(e) == 'pc_newer_there' and S.container_dir(prov, 'SARC0006') is not None, 'K empty again when the slot holds another save: refused, nothing moved', e)
    got = S.empty_slot(data, REL, 'SARC0006', 1, sha, backups, False)
    kept = Path(got['backup']) / 'taken-out' / S.container_folder('SARC0006') / 'v1' / '0'
    inside = Path(got['backup']) / REL / S.container_folder('SARC0006') / 'v1' / '0'
    check(S.container_dir(prov, 'SARC0006') is None and snapshot(data) == before and kept.read_bytes() == new6 and inside.read_bytes() == new6
          and not [n for n in os.listdir(prov) if n.startswith('.astraxo-out')],
          'K empty again: the folder exactly as before the write; the slot\'s folder moved into the backup (and in its checked copy), nothing deleted', got)
    out = S.write_slot(data, REL, 'SARC0006', new6, backups, False, None)
    S.write_slot(data, REL, 'SARC0006', save('SARC0006', 77), backups, False, (out['version'], out['sha256']))
    e = error_of(S.empty_slot, data, REL, 'SARC0006', out['version'], out['sha256'], backups, False)
    check(code_of(e) == 'pc_newer_there' and S.read_slot(data, REL, 'SARC0006')[2]['number'] == out['version'] + 1,
          'K empty again when a newer version came after ours (the game saved there): pc_newer_there, both versions stay', e)


PARTS = [part_names, part_manifest, part_files, part_find, part_versions, part_list, part_write_round_trip, part_write_new_slot, part_empty_slot,
         part_write_numbers, part_write_refusals, part_write_races, part_backups, part_write_errors, part_read_back, part_newest,
         part_from_ps5, part_real_ps5]


def main():
    started = time.time()
    try:
        for part in PARTS:
            print('-- %s' % part.__name__[5:].replace('_', ' '), flush=True)
            try:
                part()
            except Exception:                      # noqa: BLE001 - a part that breaks is a failure, the others still run
                traceback.print_exc()
                check(False, '%s ran to its end without an unexpected error' % part.__name__)
    finally:
        for link in reversed(LINKS):
            try:
                os.rmdir(link)                     # the junction only, never what it points at
            except OSError:
                pass
        shutil.rmtree(TMP, ignore_errors=True)
    total = sum(COUNT.values())
    print('\ntest_pcsave: %d checks, %d passed, %d failed, %d skipped (%.0f s)' % (total, COUNT['pass'], COUNT['fail'], COUNT['skip'], time.time() - started))
    for f in FAILS:
        print('  FAILED: ' + f)
    sys.exit(1 if COUNT['fail'] else 0)


if __name__ == '__main__':
    main()
