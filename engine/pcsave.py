# Ported from Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3; see LICENSE.
# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these lines and every other credit in this file.
#
# The PC copies' save folders (container and version folders, the manifest, which version is the save, and a save
# written back as a new version with a copy first and a read-back after) are ported from Save Garage by NotHGM
# (https://github.com/NotHGM/save-garage, engine/vodka.py and engine/platforms.py at commit
# d0eb3fda972e5bd9cd8600da6db3a061d503a198), GPL-3.0 with the additional terms in NOTICE-SaveGarage. As Save Garage says
# there, its folders follow VODKA (skuza-oss/vodka), VIctory (Marvisak/VIctory) and VIctory-NVIDIA
# (trustno1-coder/VIctory-NVIDIA), all GPL-3.0, read as documentation only; no code of them is used or run. The slot
# files ("1" and "manifest") follow gta6-ps5-to-victory by Noamb15 (MIT, see engine/xboxsave.py). The version number,
# the "blobs" file and the copy of the whole save folder follow gta6-save-to-anything by Noamb15
# (https://github.com/Noamb15/gta6-save-to-anything, src/victory.rs and src/ps5_to_victory.rs at commit
# 86e2310ca2eed4af2d12954a3742ff5862d9d625), under the MIT License, whose notice follows. The rest is Astra XO's own.
#
#   Copyright (c) 2026 Noamb15
#
#   Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated
#   documentation files (the "Software"), to deal in the Software without restriction, including without limitation
#   the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, and
#   to permit persons to whom the Software is furnished to do so, subject to the following conditions:
#
#   The above copyright notice and this permission notice shall be included in all copies or substantial portions of
#   the Software.
#
#   THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO
#   THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
#   AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF
#   CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS
#   IN THE SOFTWARE.
"""The saves of the PC copies of GTA VI, as files. TRIAL: NOT TESTED IN THE GAME YET.

Every PC copy (VODKA, VIctory and the other fan runtimes) runs the Xbox Series build and keeps a title's saves as the
Xbox's XGameSave does, as plain files (the whole format: C:/.../Astra XO/pc-copy-mode/SPEC.md, PART 1):

  <data>/7952987A/saves/<user>/<config>/<container>~<hash>/v<N>/{0, 1, ..., blobs, manifest}

  <data>        the copy's data folder (pcplaces.py finds it; VODKA: %APPDATA%\\app.skuza.vodka\\data)
  <user>        0009000000000001, the one player; <config> the game's service configuration as a folder name
  <container>   SARC0000 ... SARC0014 the manual saves, SARC0015 the Autosave, Player, SettingsProfileSettings, as a
                folder name (file_name); <hash> the 64-bit FNV-1a of the exact name, 16 lower-case hex digits
  v<N>          a version: the highest complete one is the container; the copy removes older ones itself
  blob i        the file "i": a story save's "0" is the Save Game Data (the ASAV container, version 2, xboxsave.py), "1"
                the Save Game Header (296 bytes made from "0", xboxsave.save_game_header)
  blobs         the number of blobs, u32 little-endian: VODKA writes it, VIctory doesn't; a write does what the folder does
  manifest      u32-length-prefixed UTF-8 strings: the container's name, its display name, then the blob names

Checked on the owner's own VODKA saves of 2026-12-21 (engine/test_pccopy_real.py): the folder hashes, the manifest,
the blobs count and the Save Game Header are exactly what VODKA wrote.

Reading changes nothing. A save is written back the way the copy commits one (write_slot): a new version v<N>.new beside
the old one, every file flushed, the manifest last, then one rename to v<N>. The old version stays: the copy removes it
itself once the new one reads. Before that, the whole save folder is copied into our data folder and read back; the
game must be closed, checked twice; the save must still be the one that was opened; and the new version must read back
file for file as the save it should be, else it is taken out again. Nothing of the player's is deleted or changed in
place. A refusal is a PcError whose code the page says in words (ui/pccopy.locales.js)."""
import errno
import hashlib
import json
import os
import re
import shutil
import stat
import struct
import time
from pathlib import Path

import xboxsave as X

TITLE_ID = '7952987A'
USER = '0009000000000001'                          # the one player of XGameSave
SCID = '00000000-0000-0000-0000-00007952987a'      # GTA VI's service configuration
AUTOSAVE = X.AUTOSAVE_SLOT                         # SARC0015
STORY = tuple('SARC%04d' % i for i in range(16))   # SARC0000 ... SARC0014 manual, SARC0015 the Autosave
CONTAINER_RE = re.compile(r'(.+)~([0-9a-fA-F]{16})')
VERSION_RE = re.compile(r'v([1-9][0-9]{0,17})')    # a version as the copies read it
ANY_VERSION_RE = re.compile(r'v([0-9]+)(\.new)?', re.I)   # every name a version number could be taken from (V, .NEW too)
MANIFEST, COUNT = 'manifest', 'blobs'
MAX_MANIFEST = 64 * 1024
MAX_NAME = 4096                                    # one manifest string
MAX_BLOBS = 64
MAX_DIGITS = 18                                    # a version number the copies can read
BACKUPS_KEPT = 60                                  # our own copies; never anything of the player's
BACKUP_MARK = 'astraxo-pc-copy-backup'
GAME_OWN = ('Player', 'SettingsProfileSettings')    # the containers only the game itself writes


class PcError(X.XboxSaveError):
    """code: for the page to translate (ui/pccopy.locales.js); detail: more, in English; info: what the page shows with
    it (the folder, the version that doesn't read, the copy kept)."""

    def __init__(self, code, detail='', info=None):
        super().__init__(code, detail)
        self.info = dict(info or {})


# ---------------------------------------------------------------- names
def fnv1a64(name):
    h = 0xcbf29ce484222325
    for b in name.encode('utf-8'):
        h = ((h ^ b) * 0x100000001b3) & 0xffffffffffffffff
    return h


def file_name(name):
    """A container's name as a folder name, as XGameSave makes it: letters, digits, - and _ stay, every other byte
    becomes %XX, cut to 100 characters."""
    return ''.join(chr(b) if chr(b).isascii() and (chr(b).isalnum() or chr(b) in '-_') else '%%%02X' % b
                   for b in name.encode('utf-8'))[:100]


def container_folder(name):
    """SARC0003 -> SARC0003~<FNV-1a 64 of the name>."""
    return '%s~%016x' % (file_name(name), fnv1a64(name))


def unescape(s):
    """A container folder's name part back to the container's name: every %XX one byte, the bytes read as UTF-8 (the
    way file_name made them). None when they are not UTF-8."""
    out, i = bytearray(), 0
    while i < len(s):
        if s[i] == '%' and re.fullmatch(r'[0-9A-F]{2}', s[i + 1:i + 3]):
            out.append(int(s[i + 1:i + 3], 16))
            i += 3
        else:
            out += s[i].encode('utf-8', 'surrogatepass')
            i += 1
    try:
        return out.decode('utf-8')
    except UnicodeDecodeError:
        return None


def folder_container(folder):
    """The container a folder name stands for, when its hash is the one of that name; else None."""
    m = CONTAINER_RE.fullmatch(folder or '')
    if not m:
        return None
    name = unescape(m.group(1))
    return name if name and m.group(2).lower() == '%016x' % fnv1a64(name) else None


def is_story(slot):
    return slot in STORY


def manifest(name, display, blobs):
    return b''.join(struct.pack('<I', len(s.encode('utf-8'))) + s.encode('utf-8') for s in [name, display] + list(blobs))


def parse_manifest(b):
    """[name, display, blob names...], or None when it doesn't read."""
    out, at = [], 0
    try:
        while at < len(b):
            n = struct.unpack_from('<I', b, at)[0]
            at += 4
            if n > MAX_NAME or at + n > len(b):
                return None
            out.append(b[at:at + n].decode('utf-8'))
            at += n
    except (struct.error, UnicodeDecodeError):
        return None
    return out if len(out) >= 2 else None


# ---------------------------------------------------------------- one story save's files
def slot_files(asav):
    """'0' and '1' of a story save's version folder, from its Save Game Data: an Xbox container (version 2) that ends
    where its header says, with a good header."""
    h = X.parse_header(asav)
    X.check_story_header(h, len(asav))
    if h.version != X.XBOX or len(asav) != h.end:
        raise PcError('pc_unreadable', 'not an Xbox-format save that ends where its header says (version %d, %d of %d bytes)'
                      % (h.version, len(asav), h.end), {'why': 'not_xbox'})
    if not is_story(h.slot):
        raise PcError('pc_bad_slot', 'slot %r' % (h.slot,))
    return {'0': bytes(asav), '1': X.save_game_header(asav)}


def check_version(files, folder_name, names):
    """A story slot from the files of one version folder: (asav, header), strictly as the game wrote it: the manifest
    lists both story blobs, the Save Game Data is an Xbox container of exactly its length, made for this slot and this
    folder, and the Save Game Header is the one made from it. Anything else is pc_unreadable with why."""
    blobs = names[2:]
    if X.BLOB_DATA not in blobs or X.BLOB_HEADER not in blobs:
        raise PcError('pc_unreadable', 'the manifest does not list both story blobs', {'why': 'bad_manifest'})
    data = files.get(str(blobs.index(X.BLOB_DATA)))
    sgh = files.get(str(blobs.index(X.BLOB_HEADER)))
    if data is None or sgh is None:
        raise PcError('pc_unreadable', 'a story blob is missing', {'why': 'missing_blob'})
    h = X.parse_header(data)
    X.check_story_header(h, len(data))
    if h.version != X.XBOX:
        raise PcError('pc_unreadable', 'version %d, not the Xbox format' % h.version, {'why': 'not_xbox'})
    if len(data) != h.end:
        raise PcError('pc_unreadable', '%d bytes after the save\'s end' % (len(data) - h.end), {'why': 'trailing'})
    if h.slot != names[0]:
        raise PcError('pc_unreadable', 'the manifest names %r, the save %r' % (names[0], h.slot), {'why': 'slot_mismatch'})
    if folder_name is not None and folder_name.lower() != container_folder(h.slot).lower():
        raise PcError('pc_unreadable', 'the folder %r is not the one of %s' % (folder_name, h.slot), {'why': 'slot_mismatch'})
    if sgh != X.save_game_header(data):
        raise PcError('pc_unreadable', 'the Save Game Header does not go with the Save Game Data', {'why': 'header_mismatch'})
    return data, h


# ---------------------------------------------------------------- a save for a slot
def retarget(head, slot):
    """A copy of a 0x170-byte ASAV header for another story slot: its name, number and Autosave mark, and the checksum
    over them. The title, time, list value and percentage stay."""
    if not is_story(slot):
        raise PcError('pc_bad_slot', 'slot %r' % (slot,))
    h = bytearray(head[:X.HDR])
    h[X.OFF_SLOT:X.OFF_AUTOSAVE] = slot.encode('ascii').ljust(X.OFF_AUTOSAVE - X.OFF_SLOT, b'\0')
    struct.pack_into('<I', h, X.OFF_AUTOSAVE, 0x10000 if slot == AUTOSAVE else 0)
    struct.pack_into('<I', h, X.OFF_INDEX, int(slot[4:]))
    struct.pack_into('<I', h, X.OFF_CHECKSUM, X.header_checksum(h))
    return bytes(h)


def from_ps5(container, keys, expect=None, slot=None):
    """A PS5 story save's container (ASAV version 1, as chives.dat holds it) as a PC copy's Save Game Data: 1 to 1, the
    game's own encrypted bytes kept and only the version, the checksum and the trailer new (xboxsave.convert), for its
    own slot; for another slot the save is packed again under the header moved there. Decoded again: it must give expect
    (the decrypted copy beside it), when given."""
    h = X.parse_header(container)
    X.check_story_header(h, len(container))
    raw = bytes(container[:h.end])
    if slot is None or slot == h.slot:
        return X.convert(raw, keys, X.XBOX, expect=expect)
    jsav, _ = X.decode(raw, keys)
    if expect is not None and jsav != expect:
        raise X.XboxSaveError('xbox_container_mismatch', 'the container does not hold this save')
    return X.encode(jsav, retarget(raw, slot), keys, version=X.XBOX)


def newest(asav, jsav, keys, now=None):
    """An edited save for a PC copy, dated now, never earlier than its own time + 1, so it is the newest save the game
    lists: Continue loads the newest, and a save that kept the time of the save it was opened from would be older than
    any the game made after it (Save Garage, platforms.py newest()). Only the time, the header checksum and the integrity
    trailer change. Decoded again, it must give jsav back."""
    h = X.parse_header(asav)
    X.check_story_header(h, len(asav))
    if h.version != X.XBOX or len(asav) != h.end:
        raise PcError('pc_unreadable', 'version %d' % h.version, {'why': 'not_xbox'})
    when = max(int(time.time() if now is None else now), h.time + 1)
    head = bytearray(asav[:X.HDR])
    struct.pack_into('<Q', head, X.OFF_TIME, when)
    out = X._seal(head, asav[X.HDR:h.end - X.TAG], X._need(keys))
    back, bh = X.decode(out, keys)
    if back != bytes(jsav) or (bh.version, bh.slot, bh.time, bh.title) != (X.XBOX, h.slot, when, h.title):
        raise X.XboxSaveError('xbox_verify_failed', 'the dated save does not give the save back')
    return out


# ---------------------------------------------------------------- folders, read only
def plain_dir(p):
    """A folder that is not a link or a junction (the copies refuse linked records too)."""
    try:
        st = os.lstat(p)
    except (OSError, ValueError):
        return False
    return stat.S_ISDIR(st.st_mode) and not getattr(st, 'st_file_attributes', 0) & 0x400


def plain_file(p):
    try:
        st = os.lstat(p)
    except (OSError, ValueError):
        return False
    return stat.S_ISREG(st.st_mode) and not getattr(st, 'st_file_attributes', 0) & 0x400


def child(d, name):
    """d/name, matched without case (Windows folders, and a copy on Linux, may differ in case only)."""
    p = Path(d) / name
    try:
        if p.exists():
            return p
        with os.scandir(d) as it:
            for e in it:
                if e.name.lower() == name.lower():
                    return Path(e.path)
    except (OSError, ValueError):                     # ValueError: a NUL in a path from a launcher's file
        pass
    return p


def saves_dir(root):
    return child(child(root, TITLE_ID), 'saves')


def data_root(chosen):
    """The game's data folder (the one holding 7952987A\\saves) for a folder the player chose: the data folder itself,
    a folder with data in it, 7952987A, saves, or a folder up to five levels inside. None when there is none there.
    Only such a folder is written into."""
    try:
        chosen = Path(chosen).expanduser()
        if not chosen.is_absolute():
            return None
        chosen = Path(os.path.abspath(chosen))
    except (OSError, ValueError, RuntimeError, TypeError):
        return None
    tries = [chosen, child(chosen, 'data')]
    for p in [chosen] + list(chosen.parents)[:5]:
        if p.name.lower() == TITLE_ID.lower():
            tries.append(p.parent)
        if p.name.lower() == 'saves' and p.parent.name.lower() == TITLE_ID.lower():
            tries.append(p.parent.parent)
    for root in tries:
        if plain_dir(child(root, TITLE_ID)) and plain_dir(saves_dir(root)):
            return root
    return None


def copy_root(chosen):
    """A folder that holds container folders without the game's folders above them (a copy of saves: its saves\\,
    the <user>\\<config> folder, or that one itself): the folder with the containers, to read only. None otherwise."""
    try:
        chosen = Path(chosen).expanduser()
        if not chosen.is_absolute():
            return None
        chosen = Path(os.path.abspath(chosen))
    except (OSError, ValueError, RuntimeError, TypeError):
        return None
    for p in (chosen, chosen / USER / SCID, chosen / 'saves' / USER / SCID, chosen / TITLE_ID / 'saves' / USER / SCID,
              chosen / 'data' / TITLE_ID / 'saves' / USER / SCID):
        try:
            if plain_dir(p) and any(folder_container(e.name) and plain_dir(e.path) for e in os.scandir(p)):
                return p
        except OSError:
            continue
    return None


def providers(root):
    """The folders that hold containers: saves/<user>/<config>/, each plain."""
    out = []
    try:
        users = sorted(os.scandir(saves_dir(root)), key=lambda e: e.name)
    except OSError:
        return out
    for u in users:
        if not plain_dir(u.path):
            continue
        try:
            for c in sorted(os.scandir(u.path), key=lambda e: e.name):
                if plain_dir(c.path):
                    out.append(Path(c.path))
        except OSError:
            continue
    return out


def provider_rel(root, provider):
    return '/'.join(Path(provider).relative_to(saves_dir(root)).parts)


def provider_at(root, rel):
    """A provider folder of root from its relative name (user/config), checked: one of providers(root)."""
    for p in providers(root):
        if provider_rel(root, p) == rel:
            return p
    raise PcError('pc_no_save', 'no folder %r in the saves' % (rel,))


def container_dir(prov, name):
    """The one folder of a container in a provider folder, as it is on disk (its name matched without case), or None.
    pc_damaged when two folders stand for it or it is not a plain folder."""
    want = container_folder(name).lower()
    try:
        found = [e for e in os.scandir(prov) if e.name.lower() == want]
    except OSError:
        return None
    if len(found) > 1:
        raise PcError('pc_damaged', 'two folders for %s' % name, {'path': str(prov)})
    if not found:
        return None
    if not plain_dir(found[0].path):
        raise PcError('pc_damaged', 'the folder of %s is not a plain folder' % name, {'path': found[0].path})
    return Path(found[0].path)


def versions(cdir):
    """{number: name} of the versions the copies read (v<N>), and the largest number any name there takes (v<N>,
    v<N>.new, in any case, with leading zeros), so a new version never meets one of them: None when a name there has
    more digits than the copies read (then no new number is safe; reading is not affected)."""
    nums, top, long_name = {}, 0, False
    with os.scandir(cdir) as it:
        for e in it:
            m = VERSION_RE.fullmatch(e.name)
            if m:
                nums[int(m.group(1))] = e.name
            a = ANY_VERSION_RE.fullmatch(e.name)
            if a:
                digits = a.group(1).lstrip('0') or '0'
                if len(digits) > MAX_DIGITS:
                    long_name = True
                    continue
                top = max(top, int(digits))
    return nums, (None if long_name else top)


def read_small(p, limit):
    if not plain_file(p) or os.path.getsize(p) > limit:
        return None
    return Path(p).read_bytes()


def complete(vdir, folder_name):
    """A version folder as the copies take it: {'name', 'display', 'blobs', 'sizes', 'count'}, or None when it is torn
    (no manifest, a count that disagrees, another container's name, a missing blob)."""
    if not plain_dir(vdir):
        return None
    raw = read_small(Path(vdir) / MANIFEST, MAX_MANIFEST)
    names = parse_manifest(raw) if raw is not None else None
    if not names:
        return None
    name, display, blobs = names[0], names[1], names[2:]
    if len(blobs) > MAX_BLOBS:
        return None
    count = None
    cp = Path(vdir) / COUNT
    if os.path.lexists(cp):
        count = read_small(cp, 16)
        if count != len(blobs).to_bytes(4, 'little'):
            return None
    if container_folder(name).lower() != str(folder_name).lower():
        return None
    sizes = []
    for i in range(len(blobs)):
        f = Path(vdir) / str(i)
        if not plain_file(f):
            return None
        sizes.append(os.path.getsize(f))
    return {'name': name, 'display': display, 'blobs': blobs, 'sizes': sizes, 'count': count is not None,
            'names': names}


def current(cdir):
    """The container in cdir as the copy reads it: the highest complete version. {'dir', 'number', 'highest', 'top',
    'newerTorn', 'name', 'display', 'blobs', 'sizes', 'count'}; None for no version at all; pc_damaged when versions
    exist and none is complete."""
    nums, top = versions(cdir)
    if not nums:
        return None
    highest = max(nums)
    for n in sorted(nums, reverse=True):
        m = complete(Path(cdir) / nums[n], Path(cdir).name)
        if m:
            return dict(m, dir=Path(cdir) / nums[n], number=n, highest=highest, top=top, newerTorn=highest > n)
    raise PcError('pc_damaged', 'no complete version in %s' % Path(cdir).name, {'path': str(cdir)})


def blob(version, name):
    """A blob of a version by its name, or None."""
    if name not in version['blobs']:
        return None
    p = version['dir'] / str(version['blobs'].index(name))
    if not plain_file(p) or os.path.getsize(p) > X.MAX_FILE:
        raise PcError('pc_unreadable', '%s is too big or not a plain file' % name, {'why': 'too_big'})
    return p.read_bytes()


def read_current(cdir):
    """(asav, header, version) of the story save in a container folder, strictly (check_version)."""
    v = current(cdir)
    if v is None:
        raise PcError('pc_no_save', Path(cdir).name)
    files = {}
    for i, name in enumerate(v['blobs']):
        if name in (X.BLOB_DATA, X.BLOB_HEADER):
            files[str(i)] = blob(v, name)
    asav, h = check_version(files, Path(cdir).name, v['names'])
    return asav, h, v


def read_slot(root, rel, slot):
    """(asav, header, version) of a story slot of a game folder."""
    if not is_story(slot):
        raise PcError('pc_bad_slot', 'slot %r' % (slot,))
    cdir = container_dir(provider_at(root, rel), slot)
    if cdir is None:
        raise PcError('pc_no_save', slot)
    return read_current(cdir)


_READ = {}      # {a version folder's signature: what its strict read gave}; the page asks for the list every few seconds


def _signature(vdir):
    """A version folder as it is now: its path and each file's name, size and time. None when it can't be told."""
    try:
        return (os.path.normcase(str(vdir)),) + tuple(sorted((e.name, e.stat().st_size, e.stat().st_mtime_ns)
                                                              for e in os.scandir(vdir)))
    except (OSError, ValueError):
        return None


def list_folder(prov):
    """The story saves of one folder of containers, as the page lists them: {'saves': [...], 'other', 'legacy',
    'damaged'}. Read only: nothing is converted, pruned or removed. Each save is read strictly (read_current) once for
    the files it has: the next lists use that answer until a file of its version changes."""
    saves, other, legacy, damaged = [], 0, [], []
    try:
        entries = sorted(os.scandir(prov), key=lambda e: e.name)
    except OSError:
        return {'saves': saves, 'other': other, 'legacy': legacy, 'damaged': damaged}
    names = {}
    for e in entries:
        name = folder_container(e.name)
        if name is not None:
            names.setdefault(name.lower(), []).append(e)
    for e in entries:
        name = folder_container(e.name)
        if name is None:
            if is_story(e.name) and plain_dir(e.path):
                legacy.append(e.name)                 # VODKA's older layout, before it converts it at its next start
            continue
        if len(names[name.lower()]) > 1:              # two folders for one container: none of them is edited
            if e is names[name.lower()][0]:
                damaged.append(name)
            continue
        if not plain_dir(e.path):
            damaged.append(name)
            continue
        try:
            v = current(e.path)
        except PcError:
            damaged.append(name)
            continue
        except OSError:
            continue
        if v is None:
            continue
        if not is_story(v['name']):
            other += 1
            continue
        row = {'slot': v['name'], 'folder': e.name, 'version': v['number'], 'display': v['display'], 'editable': False,
               'why': None, 'title': None, 'time': None, 'percent': None, 'newerTorn': v['newerTorn'], 'count': v['count']}
        sig = _signature(v['dir'])
        known = _READ.get(sig) if sig else None
        if known is not None:                         # the same files as last time: the strict read is not done again
            row.update(known)
        else:
            try:
                data = blob(v, X.BLOB_DATA)
                if data is None:
                    raise PcError('pc_unreadable', 'no Save Game Data', {'why': 'missing_blob'})
                d = X.describe(X.parse_header(data), len(data))
                row.update(title=d['title'], time=d['time'], percent=d['percent'], size=len(data))
                read_current(e.path)
                row['editable'] = True
            except PcError as err:
                row['why'] = err.info.get('why') or err.code
            except (X.XboxSaveError, OSError) as err:
                row['why'] = getattr(err, 'code', 'pc_unreadable')
            if sig and _signature(v['dir']) == sig:   # files that changed while they were read are read again next time
                if len(_READ) > 512:
                    _READ.clear()
                _READ[sig] = {k: row.get(k) for k in ('title', 'time', 'percent', 'size', 'editable', 'why') if k in row}
        saves.append(row)
    saves.sort(key=lambda r: r['slot'])
    return {'saves': saves, 'other': other, 'legacy': sorted(set(legacy) - {s['slot'] for s in saves}), 'damaged': damaged}


def list_saves(root):
    """The story saves of a game folder, every provider folder: rows with 'provider' added."""
    out = {'saves': [], 'other': 0, 'legacy': [], 'damaged': []}
    for prov in providers(root):
        got = list_folder(prov)
        rel = provider_rel(root, prov)
        out['saves'] += [dict(r, provider=rel) for r in got['saves']]
        out['other'] += got['other']
        out['legacy'] += got['legacy']
        out['damaged'] += got['damaged']
    out['saves'].sort(key=lambda r: (r['slot'], r['provider']))
    return out


def default_provider(root, slot):
    """Where a save for slot goes: the folder that has that slot, else the one with the most story saves. None when there
    is no story save at all (the game's own folder names are taken from what the copy made, never guessed)."""
    best, most = None, 0
    for prov in providers(root):
        try:
            if container_dir(prov, slot) is not None:
                return provider_rel(root, prov)
            with os.scandir(prov) as it:
                n = sum(1 for e in it if is_story(folder_container(e.name) or ''))
        except (OSError, PcError):
            n = 0
        if n > most:
            best, most = provider_rel(root, prov), n
    return best


# ---------------------------------------------------------------- writing
def write_flushed(path, data):
    with open(path, 'xb') as fh:
        fh.write(data)
        fh.flush()
        os.fsync(fh.fileno())


def fsync_dir(d):
    if os.name != 'posix':
        return
    try:
        fd = os.open(d, os.O_RDONLY)
    except OSError:
        return
    try:
        os.fsync(fd)
    except OSError:
        pass
    finally:
        os.close(fd)


WIN_DENIED = 5                          # ERROR_ACCESS_DENIED: a folder only an administrator may write, Controlled Folder Access
WIN_IN_USE = {32, 33}                   # ERROR_SHARING_VIOLATION, ERROR_LOCK_VIOLATION: another program has the file open
WIN_FULL = {39, 112}                    # ERROR_HANDLE_DISK_FULL, ERROR_DISK_FULL
FULL_ERRNO = {errno.ENOSPC} | ({errno.EDQUOT} if hasattr(errno, 'EDQUOT') else set())
READ_ONLY_ATTR = 0x1                    # FILE_ATTRIBUTE_READONLY


def _read_only(p):
    """Whether p is a file Windows marks read-only, or (elsewhere) a file or folder of this user it may not write."""
    if not p:
        return False
    try:
        st = os.stat(p)
    except (OSError, ValueError, TypeError):
        return False
    attrs = getattr(st, 'st_file_attributes', None)
    if attrs is not None:               # a folder's own read-only mark is one Windows ignores for writing in it
        return bool(attrs & READ_ONLY_ATTR) and not stat.S_ISDIR(st.st_mode)
    if hasattr(os, 'getuid') and st.st_uid == os.getuid():
        return not st.st_mode & stat.S_IWUSR
    return False


def _program_files(path, env=None):
    """Whether path is under Program Files, where only an administrator may write."""
    env = os.environ if env is None else env
    p = os.path.normcase(os.path.abspath(str(path)))
    for k in ('ProgramFiles', 'ProgramFiles(x86)', 'ProgramW6432'):
        base = (env.get(k) or '').strip()
        if base and (p + os.sep).startswith(os.path.normcase(os.path.abspath(base)).rstrip(os.sep) + os.sep):
            return True
    return False


def write_error(e, folder, left=None):
    """The PcError an OSError of a write in the game's folder is, saying why in words the page can say: the folder
    (and, for a refused write, whether it is under Program Files) in info."""
    win = getattr(e, 'winerror', None)
    info = {'path': str(folder)}
    if left:
        info['left'] = str(left)        # a v<N>.new folder of ours that couldn't be taken out; the copy skips it
    if e.errno in FULL_ERRNO or win in WIN_FULL:
        code = 'pc_disk_full'
    elif win in WIN_IN_USE:
        code = 'pc_write_locked'
    elif e.errno == errno.EROFS:
        code = 'pc_write_readonly'
    elif isinstance(e, PermissionError) or e.errno in (errno.EACCES, errno.EPERM) or win == WIN_DENIED:
        near = [e.filename, getattr(e, 'filename2', None), folder]
        if not os.path.lexists(folder):
            near.append(Path(folder).parent)
        if any(_read_only(p) for p in near):
            code = 'pc_write_readonly'
        else:
            code = 'pc_write_denied'
            if os.name == 'nt' and _program_files(folder):
                info['programFiles'] = True
    else:
        code = 'pc_write_failed'
    return PcError(code, '%r in %s' % (e, folder), info)


def _undo(tmp, made_tmp, cdir, made_cdir):
    """Take out what a write that stopped made: its v<N>.new folder (only when this write made it: one already there may
    be the copy's own), and the slot's folder when it was made for it. Returns the v<N>.new when it is still there."""
    if made_tmp:
        shutil.rmtree(tmp, ignore_errors=True)
    if made_cdir:
        try:
            cdir.rmdir()                              # empty again: the slot's folder made for this save
        except OSError:
            pass
    return tmp if made_tmp and os.path.lexists(tmp) else None


def _take_out(final, tmp, cdir, made_cdir):
    """A version written here that doesn't read back: renamed back to v<N>.new and removed, else made incomplete (its
    manifest taken out: the copies and this module skip a version without one). False when neither could be done."""
    try:
        os.replace(final, tmp)
    except OSError:
        try:
            os.unlink(final / MANIFEST)
        except FileNotFoundError:
            pass
        except OSError:
            return False
        return True
    _undo(tmp, True, cdir, made_cdir)
    return True


def _copy_checked(src, dst, skip=()):
    """A copy of a folder tree of plain files and folders, every file read back and compared. Links, and the folders in
    skip (normcased absolute paths), are left out."""
    dst.mkdir(parents=True, exist_ok=False)
    n = 0
    for e in sorted(os.scandir(src), key=lambda e: e.name):
        if os.path.normcase(os.path.abspath(e.path)) in skip:
            continue
        if plain_dir(e.path):
            n += _copy_checked(Path(e.path), dst / e.name, skip)
        elif plain_file(e.path):
            shutil.copyfile(e.path, dst / e.name)
            if (dst / e.name).read_bytes() != Path(e.path).read_bytes():
                raise PcError('pc_backup_failed', e.path)
            n += 1
    return n


def backup(prov, root, rel, slot, number, dest_root, now=None, skip=()):
    """A copy of the whole folder of saves (every container, every version; not the folders in skip) in our data folder:
    dest_root/<time>-<slot>-v<N>/<user>/<config>/..., checked file for file, with info.json saying where it came from.
    Returns its folder. Only our own copies (info.json marks them) are ever pruned, the newest BACKUPS_KEPT kept, and
    never the one just made."""
    stamp = time.strftime('%Y%m%d-%H%M%S', time.gmtime(now or time.time()))
    dest_root = Path(dest_root)
    try:
        dest_root.mkdir(parents=True, exist_ok=True)
    except OSError as e:
        raise PcError('pc_backup_failed', '%r' % e, {'path': str(dest_root)}) from e
    d = dest_root / ('%s-%s-v%d' % (stamp, slot, number))
    n = 1
    while os.path.lexists(d):
        n += 1
        d = dest_root / ('%s-%s-v%d-%d' % (stamp, slot, number, n))
    try:
        count = _copy_checked(Path(prov), d / Path(rel), {os.path.normcase(os.path.abspath(str(p))) for p in skip})
        (d / 'info.json').write_text(json.dumps({'mark': BACKUP_MARK, 'root': str(root), 'provider': rel, 'slot': slot,
                                                 'version': number, 'files': count, 'made': int(now or time.time())}), 'utf-8')
    except PcError:
        shutil.rmtree(d, ignore_errors=True)
        raise
    except OSError as e:
        shutil.rmtree(d, ignore_errors=True)
        raise PcError('pc_backup_failed', '%r' % e, {'path': str(dest_root)}) from e
    ours = []
    try:
        listed = list(dest_root.iterdir())
    except OSError:                                   # the copy is made and checked; pruning waits for the next write
        listed = []
    for p in listed:
        if p == d:
            continue                                  # the copy just made is always kept
        try:
            info = json.loads((p / 'info.json').read_text('utf-8')) if plain_dir(p) else None
            if isinstance(info, dict) and info.get('mark') == BACKUP_MARK:
                made = info.get('made')
                ours.append((made if isinstance(made, int) else 0, p.name, p))
        except (OSError, ValueError):
            continue
    for _, _, old in sorted(ours, reverse=True)[BACKUPS_KEPT - 1:]:
        shutil.rmtree(old, ignore_errors=True)
    return d


def backup_of(backup_root, root, rel, slot, before_version):
    """The newest copy we made right before writing version before_version of this slot (its info.json says so): the
    slot's folder in it, or None."""
    try:
        kept = sorted((p for p in Path(backup_root).iterdir() if plain_dir(p)), key=lambda p: p.name, reverse=True)
    except OSError:
        return None
    for d in kept:
        try:
            info = json.loads((d / 'info.json').read_text('utf-8'))
        except (OSError, ValueError):
            continue
        if not isinstance(info, dict) or info.get('mark') != BACKUP_MARK or info.get('slot') != slot or \
                info.get('provider') != rel or info.get('version') != before_version or \
                os.path.normcase(str(info.get('root'))) != os.path.normcase(str(root)):
            continue
        try:
            cdir = container_dir(d / Path(rel), slot)
        except PcError:
            continue
        return cdir
    return None


def _blobs_file(prov, old):
    """Whether a new version gets the "blobs" file: as the version it replaces. For a new slot (2026-12-27; the owner's own
    VehicleForge folder has story saves with and without it, put there by other tools): as the newest complete version of
    the containers only the game itself writes (Player, SettingsProfileSettings); without those, as every complete story
    save of the folder does (SPEC 1.4). pc_blobs_unknown when that does not decide it."""
    if old is not None:
        return old['count']
    own, story = [], set()
    try:
        entries = list(os.scandir(prov))
    except OSError:
        entries = []
    for e in entries:
        name = folder_container(e.name)
        if name is None or not plain_dir(e.path):
            continue
        try:
            v = current(e.path)
            when = os.stat(v['dir']).st_mtime_ns if v is not None else None
        except (PcError, OSError):
            continue
        if v is None:
            continue
        if name in GAME_OWN:
            own.append((when, v['count']))
        elif is_story(name):
            story.add(v['count'])
    if own:
        top = max(w for w, _ in own)
        pick = {c for w, c in own if w == top}
        if len(pick) == 1:
            return pick.pop()
    if len(story) == 1:
        return story.pop()
    raise PcError('pc_blobs_unknown', 'the other saves here %s' % ('disagree' if story else 'are none'))


def blobs_for_new(prov):
    """_blobs_file for a slot that has no save yet (the plan asks it before the question)."""
    return _blobs_file(prov, None)


def _check_running(running):
    state = running() if callable(running) else running
    if state is True:
        raise PcError('pc_running', 'the game is open')
    if state is not False:
        raise PcError('pc_running_unknown', 'cannot tell whether the game is open')
    return state


def _written_ok(cdir, number, final, asav, written):
    """Whether the version just written is the slot as the game will read it: the newest complete version, every file as
    written, and the save itself, read strictly."""
    try:
        back = current(cdir)
        if back is None or back['number'] != number:
            return None
        for name, b in written:
            if not plain_file(final / name) or (final / name).read_bytes() != b:
                return None
        got, gh, _ = read_current(cdir)
        if got != bytes(asav):
            return None
        return got, gh
    except (X.XboxSaveError, OSError):
        return None


def write_slot(root, rel, slot, asav, backup_root, running, expect=None, now=None):
    """Put a story save (an Xbox ASAV container of this slot) into the game folder's slot as a new version, the way the
    copy commits one. running: a function (or a value) saying whether the game is open: True or None refuse. expect:
    (version number, sha256 of its "0") of the save that was opened, or None for a slot that had no save; the slot must
    still be just that. The slot's other blobs and its display name stay as they are. Returns what the page shows."""
    if not is_story(slot):
        raise PcError('pc_bad_slot', 'slot %r' % (slot,))
    files = slot_files(asav)
    if X.parse_header(asav).slot != slot:
        raise PcError('pc_unreadable', 'the save is for another slot', {'why': 'slot_mismatch'})
    game = data_root(root)
    if game is None or os.path.normcase(os.path.abspath(str(game))) != os.path.normcase(os.path.abspath(str(root))):
        raise PcError('pc_copy_only', str(root))
    state = _check_running(running)
    prov = provider_at(root, rel)
    cdir = container_dir(prov, slot)
    missing = cdir is None                            # the slot has no folder yet: this write makes it
    if cdir is None:
        cdir = prov / container_folder(slot)
        if os.path.lexists(prov / file_name(slot)):
            raise PcError('pc_legacy', slot)           # the older layout, which VODKA converts at its next start
        old = None
    else:
        old = current(cdir)                           # pc_damaged when it has versions and none is complete
        if old is None and os.path.lexists(prov / file_name(slot)):
            raise PcError('pc_legacy', slot)
    if old is not None:
        before, _, _ = read_current(cdir)             # strict: the save the slot holds now reads as the game wrote it
        if expect is not None and (old['number'], hashlib.sha256(before).hexdigest()) != tuple(expect):
            raise PcError('pc_changed', 'v%d now, v%s opened' % (old['number'], expect[0]))
        if expect is None:
            raise PcError('pc_changed', 'the slot has a save now (v%d)' % old['number'])
        names, display = list(old['blobs']), old['display']
        new = {X.BLOB_DATA: files['0'], X.BLOB_HEADER: files['1']}
        data = [new[n] if n in new else (old['dir'] / str(i)).read_bytes() for i, n in enumerate(names)]
    else:
        if expect is not None:
            raise PcError('pc_changed', 'the save that was opened is not there any more')
        names, display, data = [X.BLOB_DATA, X.BLOB_HEADER], slot, [files['0'], files['1']]
    count = _blobs_file(prov, old)
    top = 0 if missing else versions(cdir)[1]
    if top is None or len(str(top + 1)) > MAX_DIGITS:
        raise PcError('pc_version_full', 'a version name in %s has too many digits' % cdir.name)
    number = top + 1
    tmp, final = cdir / ('v%d.new' % number), cdir / ('v%d' % number)
    written = [(str(i), b) for i, b in enumerate(data)] + ([(COUNT, len(names).to_bytes(4, 'little'))] if count else []) \
        + [(MANIFEST, manifest(slot, display, names))]
    # 1. the folder for the new version, first: a folder this computer won't let us write in says so before anything.
    # Only what this write made is ever taken out again: a slot folder or a v<N>.new already there may be the game's.
    made_cdir = made_tmp = False
    try:
        if missing:
            cdir.mkdir()
            made_cdir = True
        tmp.mkdir()
        made_tmp = True
    except FileExistsError as e:
        _undo(tmp, made_tmp, cdir, made_cdir)
        raise PcError('pc_changed', 'the game made %s while we wrote' % e.filename) from e
    except OSError as e:
        raise write_error(e, cdir, _undo(tmp, made_tmp, cdir, made_cdir)) from e
    # 2. a copy of the whole folder of saves, in our data folder (not our own new folder)
    try:
        saved = backup(prov, root, rel, slot, old['number'] if old else 0, backup_root, now, skip=(tmp,))
    except BaseException:
        _undo(tmp, made_tmp, cdir, made_cdir)
        raise
    # 3. every file written and flushed, the manifest last; the game still closed and the slot still as opened; then
    # one rename makes it the newest version
    try:
        for name, b in written:
            write_flushed(tmp / name, b)
        fsync_dir(tmp)
        _check_running(running)
        if old is not None:
            again = current(cdir)
            if again is None or again['number'] != old['number'] or versions(cdir)[1] != number:
                raise PcError('pc_changed', 'the game saved this slot while we wrote')
        elif versions(cdir)[1] != number:
            raise PcError('pc_changed', 'the game saved this slot while we wrote')
        os.replace(tmp, final)                        # a name no version has: never one of the copy's folders replaced
        fsync_dir(cdir)
    except OSError as e:
        raise write_error(e, cdir, _undo(tmp, made_tmp, cdir, made_cdir)) from e
    except BaseException:
        _undo(tmp, made_tmp, cdir, made_cdir)
        raise
    # 4. read back as the game will read it: never reported written when it isn't
    ok = _written_ok(cdir, number, final, asav, written)
    if ok is None:
        if not _take_out(final, tmp, cdir, made_cdir):
            raise PcError('pc_not_removed', 'v%d does not read back as written and could not be taken out' % number,
                          {'path': str(cdir), 'folder': str(final)})
        raise PcError('pc_verify_failed', 'the new version does not read back as written', {'path': str(cdir)})
    got, gh = ok
    return {'slot': slot, 'version': number, 'previous': old['number'] if old else None, 'provider': rel,
            'folder': cdir.name, 'backup': str(saved), 'title': gh.title, 'time': gh.time, 'new': old is None,
            'running': state, 'sha256': hashlib.sha256(got).hexdigest(), 'blobsFile': bool(count), 'verified': True}


def write_folder(dest, name, items, number, note=''):
    """2026-12-28 (Trial; a player: "Make it so we can save it to any folder we choose, and then we can transfer it across ourselves ... so i can do back-ups"): story saves as the PC game
    keeps them, in a new folder in dest, any folder of this PC. In it lie the game's own folders (7952987A/saves/<user>/<config>/<container>~<hash>/v<number>/), so the folder 7952987A
    laid over the one of the game puts the save in its place, and data_root() and copy_root() take the folder again. items: [(slot, asav)]. number: the version, higher than any
    a game got to by counting: laid over older versions it is the newest. No "blobs" file: no copy needs it to read (SPEC 1.4). note: the text file beside it (name, words).
    Never over anything there; written under a name of our own, read back file by file, then renamed; on any failure nothing stays. -> {'folder', 'containers'}"""
    dest = Path(dest)
    if not dest.is_absolute() or not plain_dir(dest):
        raise PcError('pc_folder_failed', 'no such folder', {'path': str(dest)})
    final = next((d for d in (dest / (name if k == 1 else '%s (%d)' % (name, k)) for k in range(1, 100)) if not os.path.lexists(d)), None)
    if final is None or not items:
        raise PcError('pc_folder_failed', 'no free name in the folder' if items else 'no save', {'path': str(dest)})
    inside = Path(TITLE_ID) / 'saves' / USER / SCID
    if max(len(str(final / inside / container_folder(slot) / ('v%d.new' % number) / MANIFEST)) for slot, _ in items) > 250:
        raise PcError('pc_path_long', '%d characters' % len(str(final)), {'path': str(dest)})
    tmp = dest / ('.astraxo-pc-%s' % os.urandom(4).hex())
    names = [X.BLOB_DATA, X.BLOB_HEADER]
    try:
        tmp.mkdir()
        (tmp / inside).mkdir(parents=True)
        for slot, asav in items:
            files = slot_files(asav)
            if X.parse_header(asav).slot != slot:
                raise PcError('pc_unreadable', 'the save is for another slot', {'why': 'slot_mismatch'})
            cdir = tmp / inside / container_folder(slot)
            vdir = cdir / ('v%d' % number)
            cdir.mkdir()
            vdir.mkdir()
            written = [('0', files['0']), ('1', files['1']), (MANIFEST, manifest(slot, slot, names))]
            for n, b in written:
                write_flushed(vdir / n, b)
            if _written_ok(cdir, number, vdir, asav, written) is None:
                raise PcError('pc_verify_failed', '%s does not read back as written' % slot, {'path': str(dest)})
        if note:
            write_flushed(tmp / note[0], note[1].encode('utf-8'))
        os.rename(tmp, final)
    except BaseException as e:                       # any failure: our own hidden folder goes again, nothing stays
        shutil.rmtree(tmp, ignore_errors=True)
        if isinstance(e, OSError):
            w = write_error(e, dest)                 # (its other words are about the game's folder)
            raise (w if w.code == 'pc_disk_full' else PcError('pc_folder_failed', w.detail, w.info)) from e
        raise
    return {'folder': str(final), 'containers': str(final / inside)}


def empty_slot(root, rel, slot, number, sha, backup_root, running, now=None):
    """Put back for a slot that had no save before a PS5 save went in (2026-12-27): the slot is empty again. Only when it
    still holds exactly the one version written then (number, sha256 of its "0") and nothing else, the game closed (checked
    twice); a checked copy of the whole folder of saves is made first, so the slot's folder is in the backup; then the
    folder is renamed to a name no copy reads (one rename the game cannot see half done) and moved into that backup. Returns {'slot', 'previous', 'backup'}."""
    if not is_story(slot):
        raise PcError('pc_bad_slot', 'slot %r' % (slot,))
    game = data_root(root)
    if game is None or os.path.normcase(os.path.abspath(str(game))) != os.path.normcase(os.path.abspath(str(root))):
        raise PcError('pc_copy_only', str(root))
    _check_running(running)
    prov = provider_at(root, rel)
    cdir = container_dir(prov, slot)
    if cdir is None:
        raise PcError('pc_no_save', slot)
    names = sorted(os.listdir(cdir))
    asav, _, v = read_current(cdir)
    if names != ['v%d' % number] or v['number'] != number or hashlib.sha256(asav).hexdigest() != sha:
        raise PcError('pc_newer_there', '%s holds %s, not only the v%d put in' % (slot, ', '.join(names), number), {'path': str(cdir)})
    saved = backup(prov, root, rel, slot, number, backup_root, now)
    kept = saved / Path(rel) / cdir.name / ('v%d' % number)
    if not plain_dir(kept) or (kept / '0').read_bytes() != asav:
        raise PcError('pc_backup_failed', 'the copy does not hold the slot', {'path': str(saved)})
    _check_running(running)
    if sorted(os.listdir(cdir)) != names:
        raise PcError('pc_newer_there', 'the game saved this slot meanwhile', {'path': str(cdir)})
    out = prov / ('.astraxo-out-%s-%s' % (slot, os.urandom(4).hex()))
    try:
        os.replace(cdir, out)
    except OSError as e:
        raise write_error(e, cdir) from e
    try:                                              # moved into our backup (a checked copy is there already); never deleted
        shutil.move(str(out), str(saved / 'taken-out' / cdir.name))
    except (OSError, shutil.Error):
        pass                                          # it stays under a name no copy reads
    if container_dir(prov, slot) is not None:
        raise PcError('pc_not_removed', '%s is still there' % slot, {'path': str(prov), 'folder': str(cdir)})
    return {'slot': slot, 'previous': number, 'backup': str(saved), 'version': None}
