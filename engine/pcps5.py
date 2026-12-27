# Adapted from gta6-save-to-anything by Noamb15 (MIT); see the notice below.
# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these lines and every other credit in this file.
#
# The decrypted PS5 save as a PS5 save tool exports and imports it (<title id>/sdimg_SAVEDATASARCnnnn/ and
# sdimg_sce_sdmemory/: the game file as the PS5 game writes it, its sce_sys; a decrypted copy beside the original game file
# in chives.dat), and a PC save put into such a folder (only the game file and the Load menu's SUBTITLE and
# SAVEDATA_LIST_PARAM in param.sfo change; the Autosave keeps the PS5 file's fixed size and the bytes after the save; the
# PS5's own Player, settings and backup copies are left out) follow gta6-save-to-anything by Noamb15
# (https://github.com/Noamb15/gta6-save-to-anything, src/victory_to_ps5.rs and src/ps5_to_victory.rs at commit
# 86e2310ca2eed4af2d12954a3742ff5862d9d625), under the MIT License, whose notice follows. No code of it is copied or run:
# this is Astra XO's own, written from what those files do. The save container code is xboxsave.py's.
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
"""PS5 saves and the PC game, both ways (Trial, 2026-12-27; the owner: "We can move the save file, like modify it and
generate it to PS5 ... And also vice versa"). Pure: no app import, no network, never a console.

A PS5 save as it is on this PC (read_source): a decrypted PS5 save, the way a PS5 save tool exports it (a folder or a zip
with <title id>/sdimg_SAVEDATASARCnnnn/SARCnnnn and sdimg_sce_sdmemory/memory.dat: the game file as the PS5 game wrote it,
an ASAV container of version 1, with its sce_sys), or the way this editor and the decrypt services keep one (the game file
decrypted, a JSAV, with the original game file in chives.dat beside it). Each slot gives its container, the JSAV beside it
(None when there is none), and the files of its folder (for a save going the other way). Only story saves; the PS5's
backup copies (sdimg_sce_bu_...) and its Player and settings saves are not read. Zips are read in memory, never unpacked.

PS5 -> PC (to_pc): the same save as a PC game's save (ASAV version 2): 1 to 1 when the JSAV is the one in the container
(the game's own encrypted bytes kept, only the version, checksum and trailer new: pcsave.from_ps5), else (a save edited in
this editor) packed again around the edited JSAV and dated now (pcsave.newest). pccopy.py writes it with pcsave.write_slot.

PC -> PS5 (to_ps5, write_files): the same save as the PS5's game file (version 1), 1 to 1 again; written into a new folder
in two forms: Decrypted\\sdimg_.../ (the JSAV, the original game file in chives.dat, and the sce_sys of the user's own PS5
save when one is given: what this editor opens again and what goes to a PS5 through Save Swap) and, for every slot the
user's own PS5 save has, <title id>\\sdimg_.../ (the game file as the PS5 game writes it, that slot's own files from the
user's PS5 save, the Load menu's name and progress from the PC save: what a PS5 save tool imports). Everything written is
read back."""
import hashlib
import io
import os
import re
import shutil
import struct
import time
import zipfile
from pathlib import Path

import pcsave as S
import xboxsave as X

SLOT_DIR = re.compile(r'sdimg_(SAVEDATA(SARC\d{4})|sce_sdmemory)')
BACKUP_DIR = re.compile(r'sdimg_sce_bu_', re.I)            # the PS5's backup copies of the same slots: never read
TITLE_RE = re.compile(r'PPSA\d{5}')
DEFAULT_TITLE = 'PPSA38500'                                 # the folder name when the user's PS5 save gives none
MAX_ZIP = 512 << 20
MAX_ENTRIES = 4096
MAX_MEMBER = 34 << 20
MAX_READ = 512 << 20
MAX_FILES = 4000
MAX_DEPTH = 8
DECRYPTED = 'Decrypted'
CHIVES = 'chives.dat'
SFO = 'sce_sys/param.sfo'


class Ps5Error(S.PcError):
    """A refusal of this module: a pcsave.PcError, so the page says it in the PC copy's words."""


def game_name(slot):
    """The PS5 game file of a story slot: SARCnnnn, memory.dat for the Autosave."""
    return 'memory.dat' if slot == S.AUTOSAVE else slot


def slot_dir(slot):
    return 'sdimg_sce_sdmemory' if slot == S.AUTOSAVE else 'sdimg_SAVEDATA' + slot


def slot_of_dir(name):
    m = SLOT_DIR.fullmatch(name or '')
    if not m:
        return None
    return S.AUTOSAVE if m.group(1) == 'sce_sdmemory' else m.group(2)


def slayer(name, data):
    """chives.dat: the original game file `name` (its bytes as the PS5 game wrote them) behind a small head, as the decrypt
    services and this editor keep it (xboxsave.unwrap_slayer reads it)."""
    n = name.encode('ascii')
    return b'SLAYER1\0' + struct.pack('<II', 1, len(n)) + n + struct.pack('<Q', len(data)) + bytes(data)


# ---------------------------------------------------------------- param.sfo, in bytes
def _sfo_entries(sfo):
    if len(sfo) < 20 or sfo[:4] != b'\0PSF':
        return None
    kt, dt, n = struct.unpack_from('<III', sfo, 8)
    out = []
    for i in range(n):
        at = 20 + 16 * i
        if at + 16 > len(sfo):
            return None
        ko, fmt, ln, mx, do = struct.unpack_from('<HHIII', sfo, at)
        try:
            k = sfo[kt + ko:sfo.index(b'\0', kt + ko)].decode('ascii')
        except (ValueError, UnicodeDecodeError):
            return None
        if dt + do + mx > len(sfo):
            return None
        out.append((k, fmt, ln, mx, dt + do, at))
    return out


def sfo_text(sfo, key):
    for k, fmt, ln, mx, start, _ in _sfo_entries(sfo) or []:
        if k == key and fmt == 0x204:
            return sfo[start:start + ln].rstrip(b'\0').decode('utf-8', 'replace')
    return None


def sfo_set(sfo, title, list_param):
    """param.sfo with the Load menu's SUBTITLE (the save's title, cut to the room the field has) and SAVEDATA_LIST_PARAM
    (the 4 bytes the save's header keeps at 0x154: its mission and progress) of a save; every other byte as it was. None
    when it is not a param.sfo."""
    entries = _sfo_entries(sfo)
    if entries is None:
        return None
    out = bytearray(sfo)
    for k, fmt, ln, mx, start, at in entries:
        if k == 'SUBTITLE' and fmt == 0x204 and mx:
            raw = str(title).encode('utf-8')
            if len(raw) + 1 > mx:                     # cut at a character, within the room the field has
                raw = raw[:mx - 1].decode('utf-8', 'ignore').encode('utf-8')
            out[start:start + mx] = raw + b'\0' * (mx - len(raw))
            struct.pack_into('<I', out, at + 4, len(raw) + 1)
        elif k == 'SAVEDATA_LIST_PARAM' and fmt == 0x404 and ln == 4:
            out[start:start + 4] = list_param
    return bytes(out)


# ---------------------------------------------------------------- what was chosen: its files
def _safe_name(n):
    """A zip member's path as parts, or None when it is not a plain relative path."""
    n = n.replace('\\', '/')
    if '\0' in n or n.startswith('/') or re.match(r'[A-Za-z]:', n):
        return None
    parts = [p for p in n.split('/') if p not in ('',)]
    if not parts or any(p in ('.', '..') or any(ord(c) < 32 for c in p) for p in parts):
        return None
    return parts


def _zip_files(data, depth=0):
    """{(parts...): bytes} of the files in a zip that may be a save's (the slot folders' files), read in memory."""
    try:
        zf = zipfile.ZipFile(io.BytesIO(data))
        infos = zf.infolist()
    except (zipfile.BadZipFile, OSError, ValueError, RuntimeError, NotImplementedError) as e:
        raise Ps5Error('pc_ps5_zip', 'the zip does not open (%s)' % type(e).__name__) from None
    if len(infos) > MAX_ENTRIES:
        raise Ps5Error('pc_ps5_zip', '%d entries' % len(infos))
    named = [(i, _safe_name(i.filename)) for i in infos if not i.is_dir()]
    named = [(i, p) for i, p in named if p and not p[0].startswith('__MACOSX')]
    wanted = [(i, p) for i, p in named if any(slot_of_dir(x) for x in p[:-1]) and not any(BACKUP_DIR.match(x) for x in p)]
    if not wanted and depth == 0:
        inner = [(i, p) for i, p in named if p[-1].lower().endswith('.zip')]
        if len(inner) == 1 and inner[0][0].file_size <= MAX_ZIP:     # a zip inside a zip, as some tools give it
            try:
                return _zip_files(zf.read(inner[0][0]), 1)
            except (zipfile.BadZipFile, OSError, ValueError, RuntimeError, NotImplementedError):
                raise Ps5Error('pc_ps5_zip', 'the zip inside does not open') from None
    out, total = {}, 0
    for i, p in wanted:
        if i.flag_bits & 0x1 or i.file_size > MAX_MEMBER:
            continue                                  # locked with a password, or too big for a save's file
        total += i.file_size
        if total > MAX_READ:
            raise Ps5Error('pc_ps5_zip', 'more than %d MB in its saves' % (MAX_READ >> 20))
        try:
            b = zf.read(i)
        except (zipfile.BadZipFile, OSError, ValueError, RuntimeError, NotImplementedError):
            continue
        if len(b) == i.file_size:
            out[tuple(p)] = b
    return out


def _folder_files(root):
    """{(parts...): bytes} of the slot folders' files under a folder (the folder itself may be one), at most 8 deep."""
    root = Path(root)
    out, n, total = {}, 0, 0
    base = root.parent if slot_of_dir(root.name) else root
    for d, dirs, files in os.walk(root):
        rel = Path(d).relative_to(base).parts
        depth = len(Path(d).relative_to(root).parts)
        dirs[:] = [] if depth >= MAX_DEPTH else sorted(x for x in dirs if not x.startswith(('.', '$')) and not BACKUP_DIR.match(x)
                                                         and S.plain_dir(os.path.join(d, x)))
        if not any(slot_of_dir(x) for x in rel):
            continue
        for f in sorted(files):
            n += 1
            if n > MAX_FILES:
                raise Ps5Error('pc_ps5_none', 'more than %d files there: choose the folder with the save in it' % MAX_FILES)
            p = os.path.join(d, f)
            if f.startswith('.') or not S.plain_file(p):
                continue
            size = os.path.getsize(p)
            if size > MAX_MEMBER:
                continue
            total += size
            if total > MAX_READ:
                raise Ps5Error('pc_ps5_none', 'more than %d MB there' % (MAX_READ >> 20))
            out[tuple(rel) + (f,)] = Path(p).read_bytes()
    return out


def _story(raw, slot):
    """(container, header) of a PS5 story save's game file as the PS5 game wrote it (version 1, for this slot), or None."""
    try:
        h = X.parse_header(raw)
        X.check_story_header(h, len(raw))
    except X.XboxSaveError:
        return None
    if h.version != X.PS5 or h.slot != slot:
        return None
    return bytes(raw[:h.end]), h


def read_source(path, label=None):
    """The PS5 story saves in a folder, a zip or one file the user chose: {'saves': [...], 'skipped': [{slot, why}],
    'title': the PS5 game's id or None}. Each save: {'slot', 'container' (ASAV v1, ending at its end), 'raw' (the game
    file as the PS5 game wrote it: the Autosave's full 2 MiB file), 'jsav' (the decrypted copy beside it, or None),
    'title', 'time', 'percent', 'files' ({path in its folder: bytes}, the folder's other files), 'at' (where)}. One save
    per slot: the newest when there are two. Pc_ps5_none when there is none."""
    p = Path(path)
    try:
        if p.is_dir():
            files = _folder_files(p)
        elif p.is_file():
            if p.stat().st_size > MAX_ZIP:
                raise Ps5Error('pc_ps5_zip', 'the file is too big')
            data = p.read_bytes()
            if data[:2] == b'PK':
                files = _zip_files(data)
            else:
                return _single(data, label or p.name)
        else:
            raise Ps5Error('pc_ps5_none', 'nothing is at that path')
    except OSError as e:
        raise Ps5Error('pc_ps5_none', '%s' % type(e).__name__) from None
    return _from_files(files, label or p.name)


def _single(data, label):
    """One game file chosen alone: the ASAV as the PS5 game wrote it, or a chives.dat holding it."""
    inner = X.unwrap_slayer(data) if data.startswith(b'SLAYER1\0') else data
    try:
        h = X.parse_header(inner or b'')
    except X.XboxSaveError:
        h = None
    got = _story(inner, h.slot) if h is not None else None
    if got is None:
        raise Ps5Error('pc_ps5_none', 'not a PS5 story save (an ASAV container of version 1)')
    c, h = got
    return {'saves': [_row(h.slot, c, h, bytes(inner), None, {}, label)], 'skipped': [], 'title': None}


def _row(slot, c, h, raw, jsav, files, at):
    return {'slot': slot, 'container': c, 'raw': raw, 'jsav': jsav, 'title': h.title, 'time': h.time,
            'percent': round(h.percent, 2) if h.percent == h.percent and abs(h.percent) < 1e6 else None, 'files': files, 'at': at,
            'listParam': struct.pack('<I', h.list_param)}


def _from_files(files, label):
    folders = {}
    for parts, b in files.items():
        i = max(k for k, x in enumerate(parts[:-1]) if slot_of_dir(x))
        folders.setdefault(parts[:i + 1], {})['/'.join(parts[i + 1:])] = b
    best, skipped, title = {}, [], None
    for key in sorted(folders):
        slot, fs = slot_of_dir(key[-1]), folders[key]
        game = fs.get(game_name(slot))
        sfo = fs.get(SFO)
        tid = sfo_text(sfo, 'TITLE_ID') if sfo else None
        if tid and TITLE_RE.fullmatch(tid) and title is None:
            title = tid
        where = '/'.join(key)
        if game is None:
            skipped.append({'slot': slot, 'why': 'no_game_file', 'at': where})
            continue
        jsav, raw = None, game
        if game[:4] == b'JSAV':
            jsav = game
            raw = X.unwrap_slayer(fs.get(CHIVES) or b'') or b''
        got = _story(raw, slot)
        if got is None:
            skipped.append({'slot': slot, 'why': 'no_container' if jsav is not None and not raw else 'not_ps5', 'at': where})
            continue
        c, h = got
        row = _row(slot, c, h, bytes(raw), jsav, {k: v for k, v in fs.items() if k not in (game_name(slot), CHIVES)}, where)
        old = best.get(slot)
        if old is None or (row['time'], row['jsav'] is not None) > (old['time'], old['jsav'] is not None):
            best[slot] = row
    saves = [best[s] for s in sorted(best)]
    if not saves:
        raise Ps5Error('pc_ps5_none', 'no PS5 story save there' + (' (%s)' % ', '.join(sorted({x['why'] for x in skipped})) if skipped else ''),
                       {'why': skipped[0]['why'] if skipped else 'none'})
    return {'saves': saves, 'skipped': skipped, 'title': title}


# ---------------------------------------------------------------- PS5 -> PC
def to_pc(save, keys, now=None):
    """(the PC game's save (ASAV version 2) of this PS5 save, its JSAV, edited). When the decrypted copy beside the
    container is the container's own (or there is none): 1 to 1 (pcsave.from_ps5: the game's own encrypted bytes, its
    title, time and progress; both sides decoded and compared). When it differs, it is an edit made in this editor: packed
    around the edited JSAV and dated now (pcsave.newest, decoded again). An Xbox save (its container is version 2, as the PC
    game's; 2026-12-27) goes over as it is, or packed around its edit the same way."""
    jsav = save.get('jsav')
    if X.parse_header(save['container']).version == X.XBOX:
        return _checked(save, *_xbox_to_pc(save, jsav, keys, now), keys)
    try:
        out = S.from_ps5(save['container'], keys, expect=jsav)
        edited = False
    except X.XboxSaveError as e:
        if e.code != 'xbox_container_mismatch':
            raise
        X.check_jsav(jsav)
        out = S.newest(X.encode(jsav, save['container'], keys, version=X.XBOX), jsav, keys, now)
        edited = True
    return _checked(save, out, jsav, edited, keys)


def _xbox_to_pc(save, jsav, keys, now):
    """(the PC game's save, its JSAV, edited) of an Xbox save: the very same bytes, or the edit packed around them, dated now."""
    raw = bytes(save['container'])
    was, _ = X.decode(raw, keys)                      # the whole container is checked: never a damaged one into the game
    if jsav is None or bytes(jsav) == was:
        return raw, was, False
    X.check_jsav(jsav)
    return S.newest(X.encode(jsav, raw, keys, version=X.XBOX), jsav, keys, now), jsav, True


def _checked(save, out, jsav, edited, keys):
    """What to_pc gives back: only a save of this very slot in the PC game's form, whole."""
    if jsav is None:
        jsav, _ = X.decode(out, keys, check_tag=False)
    h = X.parse_header(out)
    if h.version != X.XBOX or h.slot != save['slot'] or len(out) != h.end:
        raise X.XboxSaveError('xbox_verify_failed', 'the PC save is not the one of this slot')
    return out, bytes(jsav), edited


# ---------------------------------------------------------------- PC -> PS5
def to_ps5(asav, jsav, keys, edited, now=None):
    """(the PS5 game file's container (version 1) of a PC save, the PC save it was made from). asav: the PC save as it is
    in the game's folder; jsav: the save (an edit made in this editor, when edited). Unedited: 1 to 1. Edited: packed
    around the edit and dated now first (pcsave.newest), so the PS5 lists it as the newest save."""
    if edited:
        asav = S.newest(X.encode(jsav, asav, keys, version=X.XBOX), jsav, keys, now)
    out = X.convert(asav, keys, X.PS5, expect=jsav)
    return out, asav


def _template_slot(template, slot):
    for s in (template or {}).get('saves') or []:
        if s['slot'] == slot:
            return s
    return None


def _free(dest, name):
    for k in range(1, 100):
        d = Path(dest) / (name if k == 1 else '%s (%d)' % (name, k))
        if not os.path.lexists(d):
            return d
    raise Ps5Error('pc_files_failed', 'no free folder name in %s' % dest, {'path': str(dest)})


def write_files(items, dest, keys, template=None, now=None):
    """Write PS5 forms of PC saves into a new folder in dest (never over anything there). items: [{'slot', 'ps5' (the
    container, version 1), 'jsav', 'title'}]. template: read_source() of the user's own PS5 save, or None. Returns
    {'folder', 'decrypted', 'import' (the title id folder, or None), 'slots': [{'slot', 'title', 'import': bool}]}. Every
    file is read back; on any failure the new folder is taken out again and nothing stays."""
    dest = Path(dest)
    if not dest.is_absolute() or not S.plain_dir(dest):
        raise Ps5Error('pc_files_failed', 'no such folder', {'path': str(dest)})
    stamp = time.strftime('%Y-%m-%d %H-%M-%S', time.localtime(now or time.time()))
    final = _free(dest, 'GTA VI for PS5 %s' % stamp)
    tmp = dest / ('.astraxo-ps5-%s' % os.urandom(4).hex())
    tid = (template or {}).get('title') or DEFAULT_TITLE
    written, rows = [], []

    def put(rel, data):
        p = tmp.joinpath(*rel.split('/'))
        p.parent.mkdir(parents=True, exist_ok=True)
        S.write_flushed(p, data)
        written.append((rel, data))

    try:
        tmp.mkdir()
        for it in items:
            slot, c, jsav = it['slot'], it['ps5'], it['jsav']
            h = X.parse_header(c)
            if h.version != X.PS5 or h.slot != slot or X.decode(c, keys)[0] != jsav:
                raise Ps5Error('pc_files_failed', '%s does not read as the save it should be' % slot)
            t = _template_slot(template, slot)
            old = t['raw'] if t and len(t['raw']) >= X.PS5_AUTOSAVE_SIZE else None
            game = X.to_ps5_autosave_file(c, old=old) if slot == S.AUTOSAVE else c
            name, folder = game_name(slot), slot_dir(slot)
            own = dict(t['files']) if t else {}
            if SFO in own:
                sfo = sfo_set(own[SFO], h.title, struct.pack('<I', h.list_param))
                if sfo is not None:
                    own[SFO] = sfo
            base = '%s/%s/' % (DECRYPTED, folder)
            put(base + name, jsav)
            put(base + CHIVES, slayer(name, game))
            for rel, b in sorted(own.items()):
                put(base + rel, b)
            if t:
                imp = '%s/%s/' % (tid, folder)
                put(imp + name, game)
                for rel, b in sorted(own.items()):
                    put(imp + rel, b)
            rows.append({'slot': slot, 'title': h.title, 'import': bool(t)})
        for rel, b in written:                       # read back: the very bytes
            p = tmp.joinpath(*rel.split('/'))
            if not S.plain_file(p) or p.read_bytes() != b:
                raise Ps5Error('pc_files_failed', '%s does not read back' % rel)
        os.rename(tmp, final)
    except BaseException as e:                       # any failure: the hidden folder goes again, nothing stays
        shutil.rmtree(tmp, ignore_errors=True)
        if isinstance(e, OSError):
            raise S.write_error(e, dest) from e
        raise
    return {'folder': str(final), 'decrypted': str(final / DECRYPTED), 'import': str(final / tid) if any(r['import'] for r in rows) else None,
            'title': tid if any(r['import'] for r in rows) else None, 'slots': rows,
            'sha256': {r['slot']: hashlib.sha256(next(i['jsav'] for i in items if i['slot'] == r['slot'])).hexdigest() for r in rows}}
