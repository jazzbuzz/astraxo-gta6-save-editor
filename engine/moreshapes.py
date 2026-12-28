# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these lines and every other credit in this file.
"""The figure's other shapes (Trial, 2026-12-24): the pieces Save Garage's index has no file of.

engine/others/moreshapes.json (tools/gen_moreshapes.py) names them: per piece name its model path (or its generated hair),
slot, layer and hide rows; and the colour pictures that may be asked for. Only what that list names is ever fetched.

GET /api/stage3d/more/index           the list as the page needs it (the same file)
GET /api/stage3d/more/rig             how clothes hang on the bones: a small map per body (engine/others/rig.bin, tools/gen_rig.py)
GET /api/stage3d/more/ink             where the game puts each tattoo on the skin (engine/others/inkplaces.json), as the page needs it
GET /api/stage3d/more/inkmap          where each point of the figure's bodies lies on that map (engine/others/inkmap.bin, tools/gen_inkmap.py)
GET /api/stage3d/more/prints          which pieces carry a print, and where on the cloth (engine/others/prints.json, tools/print_pictures.py; ui/stage3d-prints.js)
GET /api/stage3d/more/parts           the colour of every part of a piece: sole, belt, collar (engine/others/partcolours.json, tools/part_colours.py; ui/stage3d-parts.js)
GET /api/stage3d/more/again           the user's own "Try again": what could not be had a moment ago (BAD_WAIT) is asked for once more at once
GET /api/stage3d/more/shape/<name>     one shape: a self-contained glTF 2.0 binary, made smaller here (slim)
GET /api/stage3d/more/tex/<map>/<kind> one colour picture (WebP): kind p the plain picture, b the basis picture (three colours
                                       as red, green and blue at half strength: the page colours it for every colour of the piece)

Where the files come from: SOURCES, in order (the PC's own cache first, then our own folder, then our own place online: 2026-12-28, tools/figure_place.py). The folder is OWN beside the
cache under the program's data folder (ex/<name>.glb.gz, tex/, own/, relief/): what lies there is never asked from a host and never swept;
AXO_MORE_DIR names another one (tests). Each host has its fixed address and its own path patterns; a source can be changed or added here
without anything else changing (kind 'ours': the files of such a folder; kind 'https': a page that makes them when they are asked for).
Every file is kept on this PC once it came (FOLDER under the program's data folder, gzip, at most CACHE_MAX, the files used
longest ago go first), written under a temporary name and renamed, and checked again when it is read: a broken or half file is
fetched again. A file already here is answered in milliseconds, also without internet.

The guard is engine/stage3d.py's (local_caller): only this computer's page, with the header X-Stage3D: 1. No redirect is
followed, every answer is size-limited and checked (a glTF binary as stage3d's check_glb, a WebP), at most THREADS downloads at
a time, one download per file even when it is asked for twice at once. Nothing about the user or the save goes with a request:
a generic client name, no cookies, no referrer.

A slow or busy host (2026-12-27): a hair is made when it is asked for and may take over a minute (FIRST_GEN); a moment's trouble is asked again
by itself (WAITS); the piece asked for last goes first, and what the page no longer waits for stops (Flight). What a host said when a file could
not be had stands in logs/figure.log (LOG), in the answer only the short code: offline (no way there), busy, slow, cut (the line broke), denied,
missing, redirect, type, encoding, too_large, bad.
"""
import gzip
import http.client
import json
import os
import re
import select
import socket
import ssl
import struct
import threading
import time
import urllib.error
import urllib.request
import zlib
from pathlib import Path

import customs
import others_data

try:
    import stage3d as _s3d                      # the guard and the model check are the same as for the other models
except Exception:                               # pragma: no cover
    _s3d = None
try:
    from sgx import models3d as _m3d
except Exception:                               # pragma: no cover
    _m3d = None

LIST = None                                    # the list's file; None: engine/others/moreshapes.json, in a built program too (others_data.folder)
NONE = {'format': 'astra-more/1', 'dirs': [], 'hides': [], 'shapes': {}, 'tex': {}, 'anchors': {}, 'basic': [], 'rests': {}, 'bare': {}}
FOLDER = 'figure-cache'
OWN = 'figure-own'                             # our own files beside the cache: used before any host is asked, never swept
CACHE_MAX = 1536 << 20                          # 1.5 GB on this PC at most
SHAPE_MAX = 24 << 20                            # one shape as sent and unpacked (generated hair: up to about 8 MB)
TEX_MAX = 4 << 20                               # one picture (512 x 512 WebP: about 20 to 300 kB)
TIMEOUT = 30                                    # one socket read
FIRST, FIRST_GEN = 45, 110                      # until the first byte: his host makes a hair when it is asked for (measured 2026-12-24: a shape 0.3 to 30 s, a hair 83 s)
DEADLINE, DEADLINE_GEN = 150, 280               # one whole download; a hair goes on when the page's own 150 s are over, and is here when it asks again
PATIENCE = 140                                  # s: all tries of one ask together, less than the page waits (ui/stage3d.js NET.ms)
WAITS = (1.0, 4.0)                              # s: his server was busy, or the line broke: asked again by itself after these
HARD = 150.0                                    # s: a file that failed so lately gets one try an ask, not three: many users asking a busy server again and again keep it busy
HOLD = 60                                       # s at most: how long nothing is asked from a server that said "later" (Retry-After)
SLOW = 20.0                                     # s: a download that took longer gets a line in the log, too
THREADS = 6                                     # downloads somebody waits for (2026-12-28: 3 until then, for one slow host; our own place answers in 0.3 s)
MOST = 8                                        # downloads in all, with those nobody waits for any more
AGENT = 'Mozilla/5.0 (compatible; page-check)'  # generic: nothing about the user, this program or the save
NAME = re.compile(r'[a-z0-9_]{1,120}')
MAP = re.compile(r'[0-9a-f]{16}')
BASIS = '800000,008000,000080'                  # three colours at half strength: the picture's own share of each colour, read on the page
HAIR_V = re.compile(r'beard|m[ou]+stache|goatee|chops|stubble', re.I)
# the places the files come from, in order. dir: a folder (env: its variable; ex: shapes as <name>.glb.gz). https: one host,
# fixed; shape / gen / tex: its paths ({m} the model path, {g} the generated hair, {v} its version, {a} the map, {c} the colours).
# ours (2026-12-28): one host with the very files of such a folder, under the same names, made small already (tools/pack_shapes.py): plain files, no program behind them.
# Until 2.7.0 they came from XENO's own page one by one; since 2026-12-25 it wants a login. With his written permission (NOTICE.md) they lie at the owner's own place now
SOURCES = [
    {'kind': 'dir', 'env': 'AXO_MORE_DIR', 'data': OWN, 'shape': 'ex/{n}.glb.gz', 'tex': 'tex/{a}_{k}.webp', 'own': 'own/{p}.webp', 'relief': 'relief/{p}.webp'},
    {'kind': 'ours', 'host': 'https://astraxo-figure.ah-mhanna1987.workers.dev', 'shape': '/ex/{n}.glb.gz', 'tex': '/tex/{a}_{k}.webp', 'own': '/own/{p}.webp', 'relief': '/relief/{p}.webp'},
]
GZ = ('application/gzip', 'application/x-gzip', 'application/octet-stream')
ROUTE = re.compile(r'/api/stage3d/more/(?:(index|rig|again|ink|inkmap|prints|parts)|shape/([a-z0-9_]{1,120})|tex/([0-9a-f]{16})/([pb])|(own|relief)/([a-z0-9_]{1,120})/([0-9a-f]{16}))')
OWN_URI = re.compile(r'(?:\.\./)*textures/ttpf/([0-9a-f]{16})\.png')
OWN_MAX = 8 << 20                                # one picture of a file's own (PNG, up to 2048 x 2048)


class Refused(Exception):
    def __init__(self, code, status=502, said='', wait=0):
        super().__init__(code)
        self.code, self.status, self.said, self.wait = code, status, said, wait      # said: for the log; wait: the seconds its server asks for


# ---- the list
_LIST = {'doc': None, 'raw': None}
_LOCK = threading.Lock()


def the_list():
    """The list; without its file (the public source before tools/get_pictures.py) an empty one: the figure shows Save Garage's pieces."""
    with _LOCK:
        if _LIST['doc'] is None:
            try:
                doc = json.loads(Path(LIST or os.path.join(others_data.FOLDER or others_data.folder(), 'moreshapes.json')).read_bytes())
            except (OSError, ValueError) as e:
                others_data.missing('moreshapes', e)
                doc = dict(NONE)
            if doc.get('format') != 'astra-more/1':
                raise Refused('bad', 500)
            doc.pop('about', None)                    # (the credit lines stay in the file; the page gets the list)
            _LIST['doc'], _LIST['raw'] = doc, json.dumps(doc, ensure_ascii=False, separators=(',', ':')).encode('utf-8')
        return _LIST['doc']


def model_of(name):
    """(m, g) of a piece name of the list, or None."""
    doc = the_list()
    x = doc['shapes'].get(name) if NAME.fullmatch(name or '') else None
    if not x:
        return None
    d, tail, g = doc['dirs'][x[0]], x[1], x[2]
    m = d + '/' + (tail[1:] if tail.startswith('/') else name + '_' + tail)
    return m, g


# ---- the checks
def check_glb(data):
    if _m3d is not None:
        try:
            _m3d.check_glb(data, meshopt=False)
        except Exception:
            raise Refused('bad')
        return data
    if len(data) < 28 or data[:4] != b'glTF' or struct.unpack_from('<I', data, 8)[0] != len(data):
        raise Refused('bad')
    return data


def check_webp(data):
    if len(data) < 16 or data[:4] != b'RIFF' or data[8:12] != b'WEBP' or struct.unpack_from('<I', data, 4)[0] + 8 != len(data):
        raise Refused('bad')
    return data


# ---- slim: the same shape, smaller (on this PC, when it arrives; tools/pack_shapes.py does the same for a folder). Only the
# attributes the figure draws stay (position, normal, the first uv, joints and weights 0, the region colour); normals as bytes,
# uv, joints and weights as small integers where they fit, indices as 16 bits where they fit. Pictures in the file stay as they are.
KEEP = ('POSITION', 'NORMAL', 'TEXCOORD_0', 'JOINTS_0', 'WEIGHTS_0', 'COLOR_1')   # (his _COLOR0 is not the regions: left out)
SIZE = {5120: 1, 5121: 1, 5122: 2, 5123: 2, 5125: 4, 5126: 4}
COUNT = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT2': 4, 'MAT3': 9, 'MAT4': 16}
FMT = {5120: 'b', 5121: 'B', 5122: 'h', 5123: 'H', 5125: 'I', 5126: 'f'}


def _glb_parts(data):
    n, kind = struct.unpack_from('<II', data, 12)
    j = json.loads(data[20:20 + n].decode('utf-8'))
    at = 20 + n
    binc = b''
    if at + 8 <= len(data):
        bn, bk = struct.unpack_from('<II', data, at)
        if bk == 0x004E4942:
            binc = data[at + 8:at + 8 + bn]
    return j, binc


def _read(j, binc, i):
    """The values of accessor i as a flat list (and its element count per row)."""
    a = j['accessors'][i]
    w, c = SIZE[a['componentType']], COUNT[a['type']]
    if 'bufferView' not in a:
        return [0] * (a['count'] * c), c
    v = j['bufferViews'][a['bufferView']]
    st = v.get('byteStride') or w * c
    off = v.get('byteOffset', 0) + a.get('byteOffset', 0)
    f = '<%d%s' % (c, FMT[a['componentType']])
    out = []
    for r in range(a['count']):
        out.extend(struct.unpack_from(f, binc, off + r * st))
    return out, c


def palette_off(j, binc):
    """2026-12-24 round 3: also a list of 255 joints or fewer can number its joints by the game's own list per piece (a dust mask's cup hung on
    the pelvis and a thigh): true when the joint that moves a point most is, by its name, a part of the body far from that point (a leg or
    hip joint for a point above the chest, a head or neck joint for a point below the hips) for more than a third of the points."""
    try:
        names = [nd.get('name', '') for nd in j.get('nodes') or []]
        low = re.compile(r'(?:^|_)(?:Thigh|Calf|Foot|Toe|Pelvis|Knee|Butt|Hip)')
        high = re.compile(r'(?:^|_)(?:Head|Neck|Clavicle|Jaw|Brow|Lip|Eye|Ear|Mastoid|Trap)')
        for mi, m in enumerate(j.get('meshes') or []):
            skin = next((nd.get('skin') for nd in j.get('nodes') or [] if nd.get('mesh') == mi and 'skin' in nd), None)
            if skin is None:
                continue
            joints = j['skins'][skin].get('joints') or []
            for p in m.get('primitives') or []:
                at = p['attributes']
                if 'JOINTS_0' not in at or 'WEIGHTS_0' not in at:
                    continue
                P, _ = _read(j, binc, at['POSITION'])
                J, _ = _read(j, binc, at['JOINTS_0'])
                W, _ = _read(j, binc, at['WEIGHTS_0'])
                n = len(P) // 3
                step = max(1, n // 400)
                bad = total = 0
                for i in range(0, n, step):
                    ws = W[i * 4:i * 4 + 4]
                    k = max(range(4), key=lambda c: ws[c])
                    jj = J[i * 4 + k]
                    if jj >= len(joints):
                        bad += 1
                        total += 1
                        continue
                    nm, y = names[joints[jj]], P[i * 3 + 1]
                    total += 1
                    if (y > 0.3 and low.search(nm)) or (y < -0.3 and high.search(nm)):
                        bad += 1
                if total and bad > total / 3:
                    return True
        return False
    except Exception:
        return False


def _second():
    """2026-12-25 the shapes whose print lies on their second map (engine/others/prints.json 'second'): their file keeps that map (slim)"""
    global _SECOND
    if _SECOND is None:
        try:
            _SECOND = frozenset(json.loads(Path(others_data.FOLDER or others_data.folder(), 'prints.json').read_bytes()).get('second') or ())
        except (OSError, ValueError, AttributeError):
            _SECOND = frozenset()
    return _SECOND


_SECOND = _MARKS = None
MARK = b'"second_map":1'                             # (in the first part of a file that was made small with its second map in mind)
PARTS = b'"part_marks":1'                            # (... and with the marks of its parts)


def _marks():
    """2026-12-25 the shapes whose parts have colours of their own, a sole, a belt (engine/others/partcolours.json 'marks'): their file keeps the mark on each point (slim)"""
    global _MARKS
    if _MARKS is None:
        try:
            _MARKS = frozenset(json.loads(Path(others_data.FOLDER or others_data.folder(), 'partcolours.json').read_bytes()).get('marks') or ()) | customs.models()      # (2026-12-28: a cloth is drawn part by part)
        except (OSError, ValueError, AttributeError):
            _MARKS = frozenset()
    return _MARKS


def slim(data, second=False, marks=False):
    """A smaller glTF binary of the same shape (or the bytes as they are when anything is unusual). second: with its second map, for a print; marks: with
    the number of its part on each point (_COLOR0, the green)."""
    try:
        j, binc = _glb_parts(data)
        if HAIR_THIN and any(((m.get('extras') or {}).get('shader_name') == 'strand_hair') for m in j.get('materials') or []):
            return thin_hair(data)
        if j.get('extensionsRequired') or len(j.get('buffers') or []) != 1:
            return data
        new_b, views, accs, remap = bytearray(), [], [], {}

        def put(raw, stride=None, target=None):
            while len(new_b) % 4:
                new_b.append(0)
            v = {'buffer': 0, 'byteOffset': len(new_b), 'byteLength': len(raw)}
            if stride:
                v['byteStride'] = stride
            if target:
                v['target'] = target
            new_b.extend(raw)
            views.append(v)
            return len(views) - 1

        quant, outside = [False], [False]

        def acc(i, role=''):
            key = (i, role)
            if key in remap:
                return remap[key]
            a = dict(j['accessors'][i])
            vals, c = _read(j, binc, i)
            ct, norm, stride = a['componentType'], a.get('normalized', False), None
            if role == 'NORMAL' and ct == 5126 and c == 3:
                raw = bytearray()
                for r in range(0, len(vals), 3):
                    raw += struct.pack('<3bx', *[max(-127, min(127, round(x * 127))) for x in vals[r:r + 3]])
                ct, norm, stride = 5120, True, 4
                quant[0] = True
                a.pop('min', None), a.pop('max', None)
            elif role in ('TEXCOORD_0', 'TEXCOORD_1') and ct == 5126 and vals and min(vals) >= 0 and max(vals) <= 1:
                raw = struct.pack('<%dH' % len(vals), *[round(x * 65535) for x in vals])
                ct, norm = 5123, True
                a.pop('min', None), a.pop('max', None)
            elif role == 'WEIGHTS_0' and ct == 5126:
                raw = struct.pack('<%dB' % len(vals), *[max(0, min(255, round(x * 255))) for x in vals])
                ct, norm = 5121, True
                a.pop('min', None), a.pop('max', None)
            elif role == 'JOINTS_0' and ct in (5123, 5125) and vals and max(vals) < 256:
                raw = struct.pack('<%dB' % len(vals), *vals)
                ct = 5121
            elif role == 'INDEX' and ct == 5125 and vals and max(vals) < 65536:
                raw = struct.pack('<%dH' % len(vals), *vals)
                ct = 5123
            else:
                raw = struct.pack('<%d%s' % (len(vals), FMT[ct]), *vals)
            if ct in (5120, 5121) and c in (2, 3) and role != 'INDEX' and stride is None:
                stride = (SIZE[ct] * c + 3) // 4 * 4          # vertex rows are 4-byte aligned
                rows = [raw[r * c:(r + 1) * c] + b'\0' * (stride - c) for r in range(a['count'])]
                raw = b''.join(rows)
            elif ct in (5122, 5123) and c == 3 and role != 'INDEX':
                stride = 8
                raw = b''.join(raw[r * 6:(r + 1) * 6] + b'\0\0' for r in range(a['count']))
            a.pop('sparse', None)
            a.update({'componentType': ct, 'bufferView': put(raw, stride, 34963 if role == 'INDEX' else 34962 if role else None), 'byteOffset': 0})
            if norm:
                a['normalized'] = True
            else:
                a.pop('normalized', None)
            accs.append(a)
            remap[key] = len(accs) - 1
            return remap[key]

        def scaled(i):
            vals, c = _read(j, binc, i)
            a = j['accessors'][i]
            if a.get('normalized') and a['componentType'] in (5121, 5123):
                top = 255.0 if a['componentType'] == 5121 else 65535.0
                vals = [x / top for x in vals]
            return vals

        def merged(at):
            # 2026-12-24: his files carry up to 8 joints per point (JOINTS_1, WEIGHTS_1); the figure draws 4. Dropping the second four
            # left points whose main joint was among them on a wrong joint (collars and hems flew off): the 4 strongest of all 8, summed to one
            j0, j1 = _read(j, binc, at['JOINTS_0'])[0], _read(j, binc, at['JOINTS_1'])[0]
            w0, w1 = scaled(at['WEIGHTS_0']), scaled(at['WEIGHTS_1'])
            n = len(j0) // 4
            J, W = [], []
            for r in range(n):
                pairs = sorted(zip(w0[r * 4:r * 4 + 4] + w1[r * 4:r * 4 + 4], j0[r * 4:r * 4 + 4] + j1[r * 4:r * 4 + 4]), reverse=True)[:4]
                tot = sum(w for w, _ in pairs) or 1.0
                q = [max(0, min(255, round(w / tot * 255))) for w, _ in pairs]
                q[0] += 255 - sum(q)
                J.extend(jj if w > 0 else 0 for (w, jj) in pairs)
                W.extend(q)
            big = max(J) >= 256 if J else False
            jraw = struct.pack('<%d%s' % (len(J), 'H' if big else 'B'), *J)
            accs.append({'bufferView': put(jraw, None, 34962), 'byteOffset': 0, 'componentType': 5123 if big else 5121, 'count': n, 'type': 'VEC4'})
            ja = len(accs) - 1
            accs.append({'bufferView': put(struct.pack('<%dB' % len(W), *W), None, 34962), 'byteOffset': 0, 'componentType': 5121, 'normalized': True, 'count': n, 'type': 'VEC4'})
            return ja, len(accs) - 1

        # 2026-12-24: a file whose skeleton has more than 255 joints keeps joint numbers of the game's own bone list per piece, which the file
        # does not carry (a polo's hem hung on the toes: checked against Save Garage's file of the same shirt). Such a shape goes without
        # joints; the page gives it the body's (ui/stage3d-more.js skin), as for nails and jewellery that come without any
        loose = any(len(s.get('joints') or []) > 255 for s in j.get('skins') or []) or palette_off(j, binc)
        if loose:
            for nd in j.get('nodes') or []:
                nd.pop('skin', None)
            j.pop('skins', None)
        for m in j.get('meshes') or []:
            for p in m.get('primitives') or []:
                at = p['attributes']
                if loose:
                    at = {k: v for k, v in at.items() if not k.startswith(('JOINTS_', 'WEIGHTS_'))}
                both = all(k in at for k in ('JOINTS_0', 'JOINTS_1', 'WEIGHTS_0', 'WEIGHTS_1'))
                new = {k: acc(v, k) for k, v in at.items() if (k in KEEP or second and k == 'TEXCOORD_1' or marks and k == '_COLOR0') and not (both and k in ('JOINTS_0', 'WEIGHTS_0'))}
                if both:
                    new['JOINTS_0'], new['WEIGHTS_0'] = merged(at)
                p['attributes'] = new
                if 'indices' in p:
                    p['indices'] = acc(p['indices'], 'INDEX')
                p.pop('targets', None)
            m.pop('weights', None)
        for s in j.get('skins') or []:
            if 'inverseBindMatrices' in s:
                s['inverseBindMatrices'] = acc(s['inverseBindMatrices'])
        j.pop('animations', None)
        for word in (['second_map'] if second else []) + (['part_marks'] if marks else []):
            j.setdefault('asset', {'version': '2.0'}).setdefault('extras', {})[word] = 1
        # the file's own colour picture beside it (textures/ttpf/<16 hex>.png): its name kept in the material's extras ('own'), for a piece
        # whose list entry has no colour of its own (GET more/own/<name>/<picture>); the same for its relief, the folds and seams (extras
        # 'relief', GET more/relief/<name>/<picture>)
        for m in j.get('materials') or []:
            for word, tx in (('own', (m.get('pbrMetallicRoughness') or {}).get('baseColorTexture')), ('relief', m.get('normalTexture'))):
                ref = (tx or {}).get('index')
                try:
                    uri = j['images'][j['textures'][ref]['source']].get('uri', '') if ref is not None else ''
                except (IndexError, KeyError, TypeError):
                    uri = ''
                hit = OWN_URI.fullmatch(uri or '')
                if hit:
                    m.setdefault('extras', {})[word] = hit.group(1)
        # pictures outside the file are left out: the file stays self-contained
        ims, im_at = [], {}
        for i, im in enumerate(j.get('images') or []):
            if 'bufferView' in im and 'uri' not in im:
                v = j['bufferViews'][im['bufferView']]
                im['bufferView'] = put(binc[v.get('byteOffset', 0):v.get('byteOffset', 0) + v['byteLength']])
                im_at[i] = len(ims)
                ims.append(im)
        texs, tx_at = [], {}
        for i, t in enumerate(j.get('textures') or []):
            if t.get('source') in im_at:
                t['source'] = im_at[t['source']]
                tx_at[i] = len(texs)
                texs.append(t)
        outside[0] = len(ims) != len(j.get('images') or [])

        def tref(holder, k):
            r = holder.get(k)
            if isinstance(r, dict):
                if r.get('index') in tx_at:
                    r['index'] = tx_at[r['index']]
                else:
                    holder.pop(k)
        for m in j.get('materials') or []:
            for k in ('normalTexture', 'occlusionTexture', 'emissiveTexture'):
                tref(m, k)
            for k in ('baseColorTexture', 'metallicRoughnessTexture'):
                tref(m.get('pbrMetallicRoughness') or {}, k)
        for k, v in (('images', ims), ('textures', texs)):
            if v:
                j[k] = v
            else:
                j.pop(k, None)
        if not texs:
            j.pop('samplers', None)
        j['accessors'], j['bufferViews'] = accs, views
        while len(new_b) % 4:
            new_b.append(0)
        j['buffers'] = [{'byteLength': len(new_b)}]
        if quant[0]:
            j['extensionsUsed'] = sorted(set(j.get('extensionsUsed') or []) | {'KHR_mesh_quantization'})
            j['extensionsRequired'] = ['KHR_mesh_quantization']
        for m in j.get('materials') or []:                   # the long notes of the extractor are not drawn
            ex = m.get('extras')
            if isinstance(ex, dict):
                m['extras'] = {k: ex[k] for k in ('shader_name', 'own', 'relief') if k in ex}
        js = json.dumps(j, separators=(',', ':')).encode('utf-8')
        js += b' ' * (-len(js) % 4)
        body = struct.pack('<II', len(js), 0x4E4F534A) + js + struct.pack('<II', len(new_b), 0x004E4942) + bytes(new_b)
        out = b'glTF' + struct.pack('<II', 2, 12 + len(body)) + body
        return out if outside[0] or len(out) < len(data) else data
    except Exception:
        return data


# ---- generated hair, made small (2026-12-24). Its strands are ribbons: pairs of points along each strand, two triangles between two pairs
# (0 1 2, 1 3 2, 2 3 4 ...), positions as 16-bit numbers with a scale on the node, a normal and a direction (_FLOW) per point; 2 to 5 MB
# packed, 400,000 points for an afro. Made small: every strand that makes the outline stays (its farthest point near the outermost of its
# direction from the hair's middle) one in HAIR_OUTER, of those inside one in HAIR_INNER; along each strand every HAIR_STEP-th pair (and the last);
# the strands kept are made HAIR_WIDER times as wide, so the hair stays as full; the direction is left out (not drawn here). The scalp
# (the dark cap under the strands) stays as it is. AXO_HAIR_THIN=0: as it came (tests)
HAIR_THIN = os.environ.get('AXO_HAIR_THIN', '') != '0'
HAIR_INNER, HAIR_OUTER, HAIR_STEP, HAIR_WIDER, HAIR_EDGE = 4, 2, 2, 1.5, 0.95   # (round 3: fuller, about 0.7 MB packed)


def thin_hair(data, inner=None, step=None, wider=None, outer=None):
    import math
    inner, step, wider, outer = inner or HAIR_INNER, step or HAIR_STEP, wider or HAIR_WIDER, outer or HAIR_OUTER
    j, binc = _glb_parts(data)
    acc, bvs = j['accessors'], j['bufferViews']
    out_b, views, accs = bytearray(), [], []

    def put(raw, stride=None, target=None):
        while len(out_b) % 4:
            out_b.append(0)
        v = {'buffer': 0, 'byteOffset': len(out_b), 'byteLength': len(raw)}
        if stride:
            v['byteStride'] = stride
        if target:
            v['target'] = target
        out_b.extend(raw)
        views.append(v)
        return len(views) - 1

    def raw_of(i):
        a = acc[i]
        v = bvs[a['bufferView']]
        w, c = SIZE[a['componentType']], COUNT[a['type']]
        st = v.get('byteStride') or w * c
        return v.get('byteOffset', 0) + a.get('byteOffset', 0), st, w * c

    def copy_acc(i, rows=None, target=34962):
        a = dict(acc[i])
        off, st, size = raw_of(i)
        pad = (size + 3) // 4 * 4 if target == 34962 else size
        idx = range(a['count']) if rows is None else rows
        raw = b''.join(binc[off + r * st:off + r * st + size] + b'\0' * (pad - size) for r in idx)
        a.update({'bufferView': put(raw, pad if pad != size else None, target), 'byteOffset': 0, 'count': len(idx)})
        if rows is not None:
            a.pop('min', None), a.pop('max', None)
        accs.append(a)
        return len(accs) - 1

    strands_mat = {k for k, m in enumerate(j.get('materials') or []) if (m.get('extras') or {}).get('shader_name') == 'strand_hair'}
    for m in j['meshes']:
        for p in m['primitives']:
            at = p['attributes']
            if p.get('material') not in strands_mat or 'indices' not in p or 'POSITION' not in at:
                p['attributes'] = {k: copy_acc(v) for k, v in at.items() if k != '_FLOW'}
                if 'indices' in p:
                    p['indices'] = copy_acc(p['indices'], target=34963)
                continue
            I, _ = _read(j, binc, p['indices'])
            P, _ = _read(j, binc, at['POSITION'])
            n = len(P) // 3
            nxt = {}
            for t in range(0, len(I), 3):
                a0, a1, a2 = I[t], I[t + 1], I[t + 2]
                if a0 % 2 == 0 and a1 == a0 + 1 and a2 == a0 + 2:
                    nxt[a0 // 2] = a0 // 2 + 1
            has_prev = set(nxt.values())
            strands = []
            for k in range(n // 2):
                if k in has_prev or k not in nxt:
                    continue
                s_ = [k]
                while s_[-1] in nxt and len(s_) < 4096:
                    s_.append(nxt[s_[-1]])
                strands.append(s_)
            if not strands:
                p['attributes'] = {k: copy_acc(v) for k, v in at.items() if k != '_FLOW'}
                p['indices'] = copy_acc(p['indices'], target=34963)
                continue
            cx, cy, cz = sum(P[0::3]) / n, sum(P[1::3]) / n, sum(P[2::3]) / n

            def dir_r(i):
                x, y, z = P[i * 3] - cx, P[i * 3 + 1] - cy, P[i * 3 + 2] - cz
                r = math.sqrt(x * x + y * y + z * z) or 1.0
                return (int((math.atan2(z, x) + math.pi) / (2 * math.pi) * 24) % 24) * 12 + min(11, int((y / r + 1) / 2 * 12)), r
            far, tip = {}, []
            for s_ in strands:
                best = (0, 0.0)
                for k in s_:
                    for i in (2 * k, 2 * k + 1):
                        b_, r = dir_r(i)
                        if r > best[1]:
                            best = (b_, r)
                tip.append(best)
                far[best[0]] = max(far.get(best[0], 0.0), best[1])
            rows, tris, cnt, cnt_o = [], [], 0, 0
            for s_, (b_, r) in zip(strands, tip):
                if r < HAIR_EDGE * far[b_]:
                    cnt += 1
                    if cnt % inner:
                        continue
                else:
                    cnt_o += 1
                    if cnt_o % outer:
                        continue
                ks = s_[::step]
                if ks[-1] != s_[-1]:
                    ks.append(s_[-1])
                if len(ks) < 2:
                    continue
                # one triangle strip for all strands (no index list: a third less), two repeated points between two strands
                if rows:
                    rows.extend((rows[-1], 2 * ks[0]))
                for k in ks:
                    rows.extend((2 * k, 2 * k + 1))
            pa = acc[at['POSITION']]
            ct = pa['componentType']
            lo, hi = (-32768, 32767) if ct == 5122 else (0, 65535) if ct == 5123 else (None, None)
            pos = []
            for i in rows:                                    # each point away from the middle of its own pair
                o_ = i ^ 1
                v = [(P[i * 3 + c] + P[o_ * 3 + c]) / 2 + (P[i * 3 + c] - P[o_ * 3 + c]) / 2 * wider for c in range(3)]
                if lo is not None:
                    v = [max(lo, min(hi, int(round(x)))) for x in v]
                pos.append(v)
            w = SIZE[ct]
            pad = (3 * w + 3) // 4 * 4
            raw = b''.join(struct.pack('<3' + FMT[ct], *v) + b'\0' * (pad - 3 * w) for v in pos)
            pa2 = dict(pa)
            pa2.update({'bufferView': put(raw, pad if pad != 3 * w else None, 34962), 'byteOffset': 0, 'count': len(pos)})
            pa2['min'] = [min(v[c] for v in pos) for c in range(3)]
            pa2['max'] = [max(v[c] for v in pos) for c in range(3)]
            accs.append(pa2)
            newat = {'POSITION': len(accs) - 1}
            for k_, v in at.items():
                if k_ not in ('POSITION', '_FLOW'):
                    newat[k_] = copy_acc(v, rows)
            p['attributes'] = newat
            p.pop('indices', None)
            p['mode'] = 5                                     # TRIANGLE_STRIP
    for im in j.get('images') or []:
        if 'bufferView' in im:
            v = bvs[im['bufferView']]
            im['bufferView'] = put(binc[v.get('byteOffset', 0):v.get('byteOffset', 0) + v['byteLength']])
    j['accessors'], j['bufferViews'] = accs, views
    while len(out_b) % 4:
        out_b.append(0)
    j['buffers'] = [{'byteLength': len(out_b)}]
    js = json.dumps(j, separators=(',', ':')).encode('utf-8')
    js += b' ' * (-len(js) % 4)
    body = struct.pack('<II', len(js), 0x4E4F534A) + js + struct.pack('<II', len(out_b), 0x004E4942) + bytes(out_b)
    return b'glTF' + struct.pack('<II', 2, 12 + len(body)) + body


# ---- the cache on this PC
_ROOT = {'dir': None}


def set_folder(data_dir):
    """The program's data folder (app.DATA): the cache is FOLDER under it."""
    if data_dir and _ROOT['dir'] is None:
        _ROOT['dir'] = Path(data_dir) / FOLDER


def _path(kind, key):
    if _ROOT['dir'] is None:
        return None
    return _ROOT['dir'] / kind / (key + '.gz')


def _kept(kind, key, check):
    p = _path(kind, key)
    if not p or not p.is_file():
        return None
    try:
        data = check(gzip.decompress(p.read_bytes()))
        try:
            os.utime(p, None)                               # used now: it goes last
        except OSError:
            pass
        return data
    except Exception:
        try:
            p.unlink()                                      # broken or half: fetched again
        except OSError:
            pass
        return None


_SWEEP = {'t': 0.0}


def _keep(kind, key, data):
    p = _path(kind, key)
    if not p:
        return
    try:
        p.parent.mkdir(parents=True, exist_ok=True)
        tmp = p.with_name(p.name + '.%d.%d.tmp' % (os.getpid(), threading.get_ident()))
        tmp.write_bytes(gzip.compress(data, 6))
        os.replace(tmp, p)
    except OSError:
        try:
            tmp.unlink()
        except Exception:
            pass
        return
    if time.monotonic() - _SWEEP['t'] > 30:
        _SWEEP['t'] = time.monotonic()
        sweep()


def sweep(limit=None):
    """The cache back under its limit: the files used longest ago go first. Returns the bytes left."""
    root = _ROOT['dir']
    if root is None or not root.is_dir():
        return 0
    files = []
    for q in root.rglob('*'):
        try:
            if q.is_file():
                st = q.stat()
                if q.name.endswith('.tmp') and time.time() - st.st_mtime > 3600:
                    q.unlink()
                    continue
                files.append((st.st_mtime, st.st_size, q))
        except OSError:
            pass
    total, limit = sum(f[1] for f in files), CACHE_MAX if limit is None else limit
    for _, size, q in sorted(files):
        if total <= limit:
            break
        try:
            q.unlink()
            total -= size
        except OSError:
            pass
    return total


# ---- the network: one GET of a fixed host, no redirect, size-limited
class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise Refused('redirect')


def _open(url, headers, timeout):
    return urllib.request.build_opener(_NoRedirect()).open(urllib.request.Request(url, headers=headers, method='GET'), timeout=timeout)


OPEN = _open                                            # the tests put a stand-in here
LOG = None                                              # app.py: one line for logs/figure.log (a file's name and what its host said, nothing of the user or the save)


def _say(text):
    try:
        if LOG:
            LOG(text)
    except Exception:
        pass


def _status(n, wait=''):
    return Refused('missing' if n in (404, 410) else 'redirect' if 300 <= n < 400 else 'busy' if n in (408, 425, 429) or n >= 500 else 'denied' if n >= 400 else 'offline',
                   said='HTTP %d' % n, wait=int(wait) if str(wait).strip().isdigit() else 0)


def _why(e):
    """What went wrong with a request, as a Refused with our own code."""
    if isinstance(e, urllib.error.HTTPError):
        try:
            wait = e.headers.get('Retry-After') or ''
        except AttributeError:
            wait = ''
        try:
            e.close()
        except Exception:
            pass
        return _status(e.code, wait)
    x = e.reason if isinstance(getattr(e, 'reason', None), BaseException) else e
    code = 'slow' if isinstance(x, TimeoutError) else 'offline' if isinstance(x, ssl.SSLCertVerificationError) \
        else 'cut' if isinstance(x, (ConnectionResetError, ConnectionAbortedError, BrokenPipeError, http.client.HTTPException, ssl.SSLError, EOFError, zlib.error)) else 'offline'
    return Refused(code, said=(type(x).__name__ + ' ' + str(x))[:120])


# ---- whose turn it is. 2026-12-27 (the owner: "Can't load in 3D right now ... I'm getting on many"): a press on the next piece gave the one before up on the
# page only. Here its download went on and kept its place, so the piece looked at now stood behind hair nobody looked at any more, until the page's patience
# was over. Now the piece asked for last goes first; what nobody waits for leaves the line; a running download nobody waits for no longer counts among the
# THREADS, and stops for the next one when less than half of it is here
def _here():
    return False


def hung_up(sock):
    """True when the page has closed this connection: it went on to another piece, nobody waits for the answer."""
    try:
        return bool(select.select([sock], [], [], 0)[0]) and sock.recv(1, socket.MSG_PEEK) == b''
    except (OSError, ValueError):
        return True


class Flight:
    """One file on its way: who waits for it (each asker's own "gone?"), when it was asked for last, whether it is to stop, whether most of it is here."""
    def __init__(self, *asks):
        self.done, self.data, self.err = threading.Event(), None, None
        self.asks, self.t, self.began, self.stop, self.most, self.once = list(asks), time.monotonic(), 0.0, False, False, False      # once: one try only (HARD)

    def wanted(self):
        return any(not gone() for gone in list(self.asks))


_LINE, _RUN, _WAIT = threading.Condition(), [], []      # the flights that load, and those that wait for a place


class _Place:
    """with _Place(f): one of the places, as soon as it is f's turn. Refused('gone') when nobody waits for f any more."""
    def __init__(self, f):
        self.f = f

    def __enter__(self):
        f = self.f
        with _LINE:
            _WAIT.append(f)
            try:
                while True:
                    if not f.wanted():
                        raise Refused('gone')
                    if max((x for x in _WAIT if x.wanted()), key=lambda x: x.t, default=None) is f:
                        spare = [x for x in _RUN if not x.wanted()]
                        if len(_RUN) - len(spare) < THREADS:
                            for x in spare:
                                x.stop = not x.most
                            if len(_RUN) < MOST:
                                break
                    _LINE.wait(0.2)
            finally:
                _WAIT.remove(f)
            f.began, f.stop, f.most = time.monotonic(), False, False
            _RUN.append(f)
            _LINE.notify_all()

    def __exit__(self, *_):
        with _LINE:
            _RUN.remove(self.f)
            _LINE.notify_all()
        return False


def _get(src, url, limit, types, f=None, first=TIMEOUT, whole=DEADLINE):
    if _net_off():
        raise Refused('offline')
    if not url.startswith(src['host'] + '/') or '..' in url or '#' in url or '@' in url:
        raise Refused('address', 400)
    f = f or Flight(_here)
    with _Place(f):
        try:
            r = OPEN(url, {'User-Agent': AGENT, 'Accept': '*/*', 'Accept-Encoding': 'gzip'}, first)
        except Refused:
            raise
        except Exception as e:
            raise _why(e)
        try:
            try:
                r.fp.raw._sock.settimeout(TIMEOUT)              # (its first byte is here: from now on the usual wait of one read)
            except AttributeError:
                pass
            status = getattr(r, 'status', None) or r.getcode()
            if status != 200:
                raise _status(status)
            if (r.geturl() if hasattr(r, 'geturl') else url) != url:
                raise Refused('redirect')
            h = r.headers
            if (h.get('Content-Type') or '').split(';')[0].strip().lower() not in types:
                raise Refused('type')
            n = h.get('Content-Length')
            if n is not None and (not str(n).strip().isdigit() or int(n) > limit):
                raise Refused('too_large')
            enc = (h.get('Content-Encoding') or 'identity').strip().lower()
            if enc not in ('identity', 'gzip'):
                raise Refused('encoding')
            z = zlib.decompressobj(16 + zlib.MAX_WBITS) if enc == 'gzip' else None
            got, size, parts, end = 0, 0, [], time.monotonic() + whole
            while True:
                if time.monotonic() > end:
                    raise Refused('slow', said='%d KB in %d s' % (got >> 10, whole))
                if f.stop:
                    if not f.wanted():
                        raise Refused('gone')
                    f.stop = False                              # (somebody asked for it again)
                chunk = r.read1(1 << 16) if hasattr(r, 'read1') else r.read(1 << 16)
                if not chunk:
                    break
                got += len(chunk)
                f.most = n is not None and got * 2 >= int(n)
                if got > limit:
                    raise Refused('too_large')
                if z:
                    chunk = z.decompress(chunk, limit + 1 - size)
                    if z.unconsumed_tail:
                        raise Refused('too_large')
                size += len(chunk)
                if size > limit:
                    raise Refused('too_large')
                parts.append(chunk)
            if z:
                rest = z.flush()
                size += len(rest)
                if size > limit:
                    raise Refused('too_large')
                parts.append(rest)
            if n is not None and got < int(n):
                raise Refused('cut', said='%d of %s bytes' % (got, n))
            return b''.join(parts)
        except Refused:
            raise
        except Exception as e:
            raise _why(e)
        finally:
            try:
                r.close()
            except Exception:
                pass


_LATER = {}                                             # host -> until when it asked for quiet


def _fetch(src, url, limit, types, f, first=FIRST, whole=DEADLINE):
    """_get, and again by itself when it was only a moment's trouble (busy, cut, slow), within PATIENCE. A server that said "later" gets its quiet first."""
    what, end = url[len(src['host']):], time.monotonic() + PATIENCE
    for n, wait in enumerate((() if f.once else tuple(WAITS)) + (None,), 1):
        f.began = time.monotonic()
        if _LATER.get(src['host'], 0) > f.began:
            raise Refused('busy', said='its server asked for quiet')
        try:
            data = _get(src, url, limit, types, f, max(1.0, min(first, end - time.monotonic())), whole)
            if time.monotonic() - f.began > SLOW:
                _say('%s: here after %d s, %d KB' % (what, time.monotonic() - f.began, len(data) >> 10))
            return data
        except Refused as e:
            if e.code != 'gone':
                _say('%s: try %d: %s%s after %.1f s' % (what, n, e.code, ' (%s)' % e.said if e.said else '', time.monotonic() - f.began))
            if e.wait > 20:                                     # (longer than an ask may wait: nothing is asked from it until then, by nobody)
                _LATER[src['host']] = time.monotonic() + min(e.wait, HOLD)
            till = 0 if wait is None or e.wait > 20 or e.code not in ('busy', 'cut', 'slow') else time.monotonic() + max(wait, e.wait)
            if not till or till + 5 > end:
                raise
        while time.monotonic() < till:
            if not f.wanted():
                raise Refused('gone')
            time.sleep(max(0.0, min(0.2, till - time.monotonic())))


def _net_off():
    """AXO_MORE_NET=0 (tests): only the PC's own cache and the folder, never a host."""
    return os.environ.get('AXO_MORE_NET', '') == '0'


def _unpacked(data):
    """A .gz of our own place unpacked (at most SHAPE_MAX); what a proxy on the way unpacked already, as it is."""
    if data[:2] != b'\x1f\x8b':
        return data
    try:
        z = zlib.decompressobj(16 + zlib.MAX_WBITS)
        out = z.decompress(data, SHAPE_MAX + 1)
    except zlib.error:
        raise Refused('bad')
    if len(out) > SHAPE_MAX:
        raise Refused('too_large')
    if not z.eof:
        raise Refused('cut')
    return out


def _from_dir(src, rel, check, packed):
    base = os.environ.get(src.get('env') or '') or src.get('path') or (_ROOT['dir'].parent / src['data'] if src.get('data') and _ROOT['dir'] else '')
    if not base:
        return None
    p = Path(base) / rel
    try:
        if not p.is_file() or p.stat().st_size > SHAPE_MAX:
            return None
        raw = p.read_bytes()
        return check(gzip.decompress(raw) if packed or raw[:2] == b'\x1f\x8b' else raw)
    except Exception:
        return None


# one download per file: a second ask for the same file waits for the first one. gone: this asker's own "gone?" (hung_up), None: it waits to the end
_FLIGHT, _FLOCK = {}, threading.Lock()
_BAD = {}                                               # key -> (time, code): a file that could not be had, not asked again for a while
_FAILED = {}                                            # key -> when it failed last (HARD), also after "Try again"
BAD_WAIT = 20.0


def _once(key, make, gone=None):
    gone = gone or _here
    while True:
        with _FLOCK:
            bad = _BAD.get(key)
            if bad and time.monotonic() - bad[0] < BAD_WAIT:
                raise Refused(bad[1])
            f = _FLIGHT.get(key)
            mine = f is None
            if mine:
                f = _FLIGHT[key] = Flight()
                f.once = time.monotonic() - _FAILED.get(key, -HARD) < HARD
            f.asks.append(gone)
            f.t = time.monotonic()
        if mine:
            break
        end = time.monotonic() + PATIENCE + DEADLINE_GEN + TIMEOUT
        try:
            while not f.done.wait(0.5):
                if gone():
                    raise Refused('gone')
                if time.monotonic() > end:
                    raise Refused('slow')
        finally:
            with _FLOCK:
                f.asks.remove(gone)
        if f.data is not None:
            return f.data
        if f.err != 'gone':
            raise Refused(f.err or 'offline')
        # (the one who asked first went on to another piece just before this ask, and the download stopped: this one asks for itself)
    try:
        f.data = make(f)
        with _FLOCK:
            _BAD.pop(key, None)
            _FAILED.pop(key, None)
        return f.data
    except Refused as e:
        f.err = e.code
        if e.code != 'gone':
            with _FLOCK:
                _BAD[key], _FAILED[key] = (time.monotonic(), e.code), time.monotonic()
        raise
    except Exception as e:
        f.err = 'offline'
        _say('%s: %s' % (key, repr(e)[:200]))
        with _FLOCK:
            _BAD[key] = (time.monotonic(), 'offline')
        raise Refused('offline')
    finally:
        with _FLOCK:
            _FLIGHT.pop(key, None)
        f.done.set()


def shape(name, gone=None):
    got = model_of(name)
    if not got:
        raise Refused('unknown', 404)
    m, g = got
    hit, two, part = _kept('shape', name, check_glb), not g and name in _second(), not g and name in _marks()
    if hit is not None and (not two or MARK in hit[:1 << 20]) and (not part or PARTS in hit[:1 << 20]):
        return hit

    def make(f):
        last = 'offline'
        for src in SOURCES:
            if src['kind'] == 'dir':
                data = _from_dir(src, src['shape'].format(n=name), lambda b: check_glb(slim(b, two, part)), True)   # (generated hair too, 2026-12-24)
                if data is not None:
                    _keep('shape', name, data)
                    return data
                continue
            if src['kind'] == 'ours':
                try:
                    data = check_glb(slim(_unpacked(_fetch(src, src['host'] + src['shape'].format(n=name), SHAPE_MAX, GZ, f, TIMEOUT)), two, part))
                except Refused as e:
                    last = e.code
                    continue
                _keep('shape', name, data)
                return data
            path = src['gen'].format(g='/'.join(map(_quote, g.split('/'))) if g else '', v=7 if HAIR_V.search(g) else 6) if g \
                else src['shape'].format(m='/'.join(map(_quote, m.split('/'))))
            try:
                data = check_glb(slim(_fetch(src, src['host'] + path, SHAPE_MAX, ('model/gltf-binary', 'application/octet-stream'), f,
                                             FIRST_GEN if g else FIRST, DEADLINE_GEN if g else DEADLINE), two, part))
            except Refused as e:
                last = e.code
                continue
            _keep('shape', name, data)
            return data
        if hit is not None:                                     # (kept from before the prints and the parts, and no way to the page now: it shows without them)
            return hit
        raise Refused(last)
    return _once('shape/' + name, make, gone)


_RIG = None


def rig():
    """How the clothes hang on the bones (2026-12-24): the figure gives a garment whose own file has no usable joints those of the cloth nearest to
    each of its points (ui/stage3d-more.js skin). A list of others (engine/others): without it the figure uses the nearest bones."""
    global _RIG
    if _RIG is None:
        try:
            data = Path(others_data.FOLDER or others_data.folder(), 'rig.bin').read_bytes()
        except OSError as e:
            others_data.missing('rig', e, '.bin')
            _RIG = b''
        else:
            n = struct.unpack_from('<I', data, 6)[0] if data[:6] == b'XRIG1\n' and len(data) < 4 << 20 else 0
            if not n:
                raise Refused('bad')
            head = json.loads(data[10:10 + n])
            head.pop('about', None)             # (its credit lines stay in the file)
            h = json.dumps(head, separators=(',', ':')).encode('utf-8')
            h += b' ' * (-(len(h) + 10) % 4)
            _RIG = data[:6] + struct.pack('<I', len(h)) + h + data[10 + n:]
    if not _RIG:
        raise Refused('no_rig', 404)
    return _RIG


_INK = {}


def ink(kind):
    """Tattoos on the figure (2026-12-24, ui/stage3d-inkmap.js): 'ink' the places (JSON), 'inkmap' the bodies' map (XINK1), both without the credit lines of
    their files. Lists of others (engine/others); without them the figure draws a shop tattoo by its body part as before (ui/stage3d-ink.js).
    2026-12-25 'prints': the same for the prints of the clothes (ui/stage3d-prints.js); without it a printed shirt is plain, as before. 'parts': the colours of
    a piece's parts (ui/stage3d-parts.js); without it a piece has one colour, as before."""
    if kind not in _INK:
        name, ext = {'ink': ('inkplaces', '.json'), 'prints': ('prints', '.json'), 'parts': ('partcolours', '.json')}.get(kind, ('inkmap', '.bin'))
        try:
            data = Path(others_data.FOLDER or others_data.folder(), name + ext).read_bytes()
        except OSError as e:
            others_data.missing(name, e, ext)
            data = b''
        if data and ext == '.json':
            doc = json.loads(data)
            want = (('items', dict), ('shapes', dict), ('odd', dict)) if kind == 'parts' else (('pictures', list), ('inks', list), ('items', dict))
            if not all(isinstance(doc.get(k), t) for k, t in want):
                raise Refused('bad')
            data = json.dumps({k: doc[k] for k, _ in want}, separators=(',', ':')).encode('utf-8')
        elif data:
            n = struct.unpack_from('<I', data, 6)[0] if data[:6] == b'XINK1\n' and len(data) < 4 << 20 else 0
            if not n:
                raise Refused('bad')
            head = json.loads(data[10:10 + n])
            head.pop('about', None)
            h = json.dumps(head, separators=(',', ':')).encode('utf-8')
            h += b' ' * (-(len(h) + 10) % 4)
            data = data[:6] + struct.pack('<I', len(h)) + h + data[10 + n:]
        _INK[kind] = data
    if not _INK[kind]:
        raise Refused('no_ink', 404)
    return _INK[kind]


def _quote(s):
    return urllib.request.quote(s, safe='')


def tex(a, kind, gone=None):
    want = (the_list().get('tex') or {}).get(a) if MAP.fullmatch(a or '') else None
    if not want or not (want & (1 if kind == 'p' else 2)):
        raise Refused('unknown', 404)
    key = a + '_' + kind
    hit = _kept('tex', key, check_webp)
    if hit is not None:
        return hit

    def make(f):
        last = 'offline'
        for src in SOURCES:
            if src['kind'] == 'dir':
                data = _from_dir(src, src['tex'].format(a=a, k=kind), check_webp, False)
                if data is not None:
                    _keep('tex', key, data)
                    return data
                continue
            try:
                data = check_webp(_fetch(src, src['host'] + src['tex'].format(a=a, k=kind, c='' if kind == 'p' else '&c=' + BASIS), TEX_MAX, ('image/webp',), f))
            except Refused as e:
                last = e.code
                continue
            _keep('tex', key, data)
            return data
        raise Refused(last)
    return _once('tex/' + key, make, gone)


def check_png(data):
    """A PNG, or a WebP (the host sends these pictures as WebP under their .png names)."""
    if data[:4] == b'RIFF':
        return check_webp(data)
    if len(data) < 33 or data[:8] != b'\x89PNG\r\n\x1a\n' or data[12:16] != b'IHDR':
        raise Refused('bad')
    return data


def own(name, pic, word='own', gone=None):
    """The colour picture (or, word 'relief', the picture of its folds and seams) a shape's own file names beside it: only a name that very
    file carries, in the extras slim kept. A relief picture of the folder is the small form: the two directions side by side, in grey, as
    WebP; one of a host is the plain picture, answered as PNG, whatever it really is (answer): the page tells the two apart by that."""
    got = model_of(name)
    if not got or got[1]:
        raise Refused('unknown', 404)
    j, _ = _glb_parts(shape(name, gone))
    if pic not in {((m.get('extras') or {}).get(word)) for m in j.get('materials') or []}:
        raise Refused('unknown', 404)
    key, small = name + '_' + pic, 'small_' + pic                # small: as the folder has it, one file however many shapes name it (our own place)
    hit = _kept(word, small, check_webp)
    if hit is not None:
        return hit, True
    hit = _kept(word, key, check_png)
    if hit is not None:
        return hit, False

    def make(f):
        last = 'offline'
        for src in SOURCES:
            if word not in src:
                continue
            if src['kind'] == 'dir':
                data = _from_dir(src, src[word].format(p=pic), check_png, False)
                if data is not None:
                    return data, True
                continue
            if src['kind'] == 'ours':
                try:
                    data = check_webp(_fetch(src, src['host'] + src[word].format(p=pic), OWN_MAX, ('image/webp',), f, TIMEOUT))
                except Refused as e:
                    last = e.code
                    continue
                _keep(word, small, data)
                return data, True
            try:
                data = check_png(_fetch(src, src['host'] + src[word].format(top=_quote(got[0].split('/')[0]), p=pic), OWN_MAX, ('image/png', 'image/webp'), f))
            except Refused as e:
                last = e.code
                continue
            _keep(word, key, data)
            return data, False
        raise Refused(last)
    return _once(word + '/' + key, make, gone)


def answer(path, client_ip, headers, data_dir=None, gone=None):
    """(status, body bytes, content type) for a GET under /api/stage3d/more/. gone(): the page no longer waits for this answer (hung_up)."""
    def js(code, obj):
        return code, json.dumps(obj, separators=(',', ':')).encode('utf-8'), 'application/json; charset=utf-8'
    if _s3d is None or not _s3d.local_caller(client_ip, headers):
        return js(403, {'error': 'forbidden'})
    set_folder(data_dir)
    m = ROUTE.fullmatch(path or '')
    if not m:
        return js(404, {'error': 'not_found'})
    try:
        if m.group(1) == 'again':
            with _FLOCK:
                _BAD.clear()
            return js(200, {})
        if m.group(1) in ('ink', 'inkmap', 'prints', 'parts'):
            return 200, ink(m.group(1)), 'application/octet-stream' if m.group(1) == 'inkmap' else 'application/json; charset=utf-8'
        if m.group(1) == 'rig':
            return 200, rig(), 'application/octet-stream'
        if m.group(1):
            the_list()
            return 200, _LIST['raw'], 'application/json; charset=utf-8'
        if m.group(2):
            return 200, shape(m.group(2), gone), 'model/gltf-binary'
        if m.group(5):
            data, small = own(m.group(6), m.group(7), m.group(5), gone)
            return 200, data, 'image/webp' if (small if m.group(5) == 'relief' else data[:4] == b'RIFF') else 'image/png'
        return 200, tex(m.group(3), m.group(4), gone), 'image/webp'
    except Refused as e:
        return js(e.status, {'error': 'stage3d_' + e.code})
    except Exception:
        return js(502, {'error': 'stage3d_offline'})
