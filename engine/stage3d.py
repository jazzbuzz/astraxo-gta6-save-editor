"""Outfit studio's 3D stage (Trial, 2026-12-10): a read-only pass-through to Save Garage's 3D models.

Save Garage by NotHGM (https://github.com/NotHGM/save-garage, GPL-3.0 with the additional terms in NOTICE-SaveGarage)
hosts 3D models exported from the game's files at https://savegarage.dev/assets3d/ (manifest format
"save-garage-web3d/1"). The models are never copied into this source, never put into a build and never hosted by us:
the page asks for them only after the user turned on the 3D switch (its text says they come from savegarage.dev), and
this module fetches them then, one file at a time, and keeps them in this process's memory only (no file is written).

Why a route and not the page itself: savegarage.dev sends "Access-Control-Allow-Origin: *" and our page has no
Content-Security-Policy, so a browser could read the files directly. The route is used anyway because (1) Save Garage
1.56.0 found that the Windows web view (msedgewebview2.exe) is blocked where a browser is not, while this process is
the one the user already lets through for the PS5 and GarlicSaves; (2) the page stays same-origin, so a future
Content-Security-Policy needs no outside origin; (3) every file is checked here before the page gets it; (4) the
manifest is about 25 MB of JSON: it is read once here and the page gets a small index of one character.

GET /api/stage3d/index/<who>     who: lucia or jason. {format, source, who, base, hair, layers, shapes, items}
GET /api/stage3d/shape/<who>/<name>   a body shape (SHAPES; Save Garage's "poses"): {bones: {name: {t, r, s}}}, numbers only
GET /api/stage3d/file/<path>     one .glb the manifest names for a character's body or hair or a garment (web or hd
                                 tier), checked: size, type, a self-contained glTF 2.0 binary (sgx.models3d.check_glb)

The guard (answer): only a caller on this computer (127.0.0.1 or ::1, Host 127.0.0.1 or localhost, no Origin but a
local one, no cross-site Sec-Fetch-Site) that sends the header X-Stage3D: 1 (a cross-site page can't send it without a
preflight this server never grants). Only https://savegarage.dev/assets3d/ is ever fetched; only paths of the
manifest's characters and garments; no redirect is followed (any 3xx is refused); a size limit while reading (and the
manifest's own byte count, for a model); nothing about the user or the save goes with a request (a generic client
name, no cookies, no referrer).
"""
import functools
import http.client
import io
import json
import math
import re
import threading
import time
import urllib.error
import urllib.request
import zlib

try:
    from sgx import models3d as _m3d            # Save Garage's own check of a model file (engine/sgx, unchanged)
except Exception:                                # pragma: no cover - engine/sgx always ships
    _m3d = None

ASSETS = 'https://savegarage.dev/assets3d/'
MANIFEST = ASSETS + 'manifest.json'
WHO = ('lucia', 'jason')
AGENT = 'stage3d/1.0'                            # a plain generic client name: nothing personal, no version of ours
TIMEOUT = 30                                     # one socket read
DEADLINE = 120                                   # one whole download, its head and chunk lines too: a slow host can't hold a request for long
MANIFEST_WIRE = 16 << 20                         # the manifest as sent (gzip): about 3.5 MB today
MANIFEST_MAX = 64 << 20                          # the manifest as JSON: about 25 MB today
FILE_MAX = 32 << 20                              # one model (the largest hd garment is about 19 MB today)
SHAPE_MAX = 1 << 20                              # one body shape (about 20 kB today)
# the body shapes the page offers (2026-12-11; Save Garage's W3_POSES in its ui/app.js): our word -> its file
SHAPES = {'thin': 'named_thin', 'regular': 'named_regular', 'toned': 'named_midmuscle', 'muscle': 'named_muscle', 'heavy': 'named_heavy'}
MANIFEST_TTL = 3600                              # the manifest is read again after an hour (savegarage.dev: max-age=3600)
CACHE_BYTES = 160 << 20                          # models kept in memory, newest last
RATE = 4.0                                       # at most this many requests a second to savegarage.dev (a free host)
FILE_RE = re.compile(r'(?!.*\.\.)(?!.*//)[A-Za-z0-9_][A-Za-z0-9_./-]{0,200}\.glb')
SHAPE_RE = re.compile(r'(?!.*\.\.)(?!.*//)[A-Za-z0-9_][A-Za-z0-9_+./-]{0,200}\.json')
BONE = re.compile(r'[A-Za-z0-9_.-]{1,64}')
HEX8 = re.compile(r'[0-9a-f]{8}')
HEX16 = re.compile(r'[0-9a-f]{16}')
MASK = re.compile(r'[0-9a-f]{1,64}')
GLB_TYPES = ('model/gltf-binary', 'application/octet-stream', 'binary/octet-stream')
JSON_TYPES = ('application/json', 'text/json', 'text/plain')
SOURCE = {'name': 'Save Garage by NotHGM', 'url': 'https://github.com/NotHGM/save-garage', 'assets': ASSETS,
          'licence': 'GPL-3.0 with the additional terms in NOTICE-SaveGarage'}


class Refused(Exception):
    """A request this module will not pass on, or a file it will not give the page. code: a short word for the page."""
    def __init__(self, code, status=502):
        super().__init__(code)
        self.code, self.status = code, status


# ---- the network: one https GET, no redirect, size-limited. OPEN is replaced by a stand-in in engine/test_stage3d.py
class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise Refused('redirect')


# 2026-12-11 repair (network-privacy-1): http.client reads the answer's head, chunk-size lines and trailers line by line,
# each socket read with its own TIMEOUT, so a host sending a byte now and then held one request there for days (the head
# even before _get's own deadline starts). Every socket read of an answer now starts before one deadline, counted from
# the connection: one download ends by about DEADLINE + TIMEOUT whatever the host sends.
class _Until(io.RawIOBase):
    def __init__(self, inner, end):
        self.inner, self.end = inner, end

    def readable(self):
        return True

    def readinto(self, b):
        if time.monotonic() > self.end:
            raise TimeoutError('past DEADLINE')
        return self.inner.readinto1(b)                    # at most one socket read

    def close(self):
        try:
            self.inner.close()
        finally:
            super().close()


class _Answer(http.client.HTTPResponse):
    def __init__(self, sock, *a, end=0.0, **k):
        super().__init__(sock, *a, **k)
        self.fp = io.BufferedReader(_Until(self.fp, end))


class _Https(urllib.request.HTTPSHandler):
    def https_open(self, req):
        def conn(host, **k):                              # one connection per request: the deadline counts from here
            c = http.client.HTTPSConnection(host, **k)
            c.response_class = functools.partial(_Answer, end=time.monotonic() + DEADLINE)
            return c
        return self.do_open(conn, req, context=self._context)


_OPENER = urllib.request.build_opener(_NoRedirect(), _Https())


def _open(url, headers, timeout):
    return _OPENER.open(urllib.request.Request(url, headers=headers, method='GET'), timeout=timeout)


OPEN = _open


_PACE = threading.Lock()
_LAST = [0.0]


def _pace():
    """Wait so that requests start at most RATE a second (all threads together)."""
    with _PACE:
        wait = _LAST[0] + 1.0 / max(RATE, 0.1) - time.monotonic()
        if wait > 0:
            time.sleep(wait)
        _LAST[0] = time.monotonic()


def _get(url, limit, types, wire=None):
    """The bytes at url (under ASSETS only), refused when anything is off. limit: the most bytes after gzip is undone;
    wire: the most bytes sent (default limit); types: the Content-Types accepted."""
    if not url.startswith(ASSETS) or '..' in url or '?' in url or '#' in url or '@' in url:
        raise Refused('address', 400)
    wire = wire or limit
    _pace()
    try:
        r = OPEN(url, {'User-Agent': AGENT, 'Accept': '*/*', 'Accept-Encoding': 'gzip'}, TIMEOUT)
    except Refused:
        raise
    except urllib.error.HTTPError as e:
        raise Refused('missing' if e.code in (404, 410) else 'redirect' if 300 <= e.code < 400 else 'upstream')
    except Exception:
        raise Refused('offline')
    try:
        status = getattr(r, 'status', None) or r.getcode()
        if status != 200:
            raise Refused('redirect' if 300 <= status < 400 else 'upstream')
        final = r.geturl() if hasattr(r, 'geturl') else url
        if final != url:                                   # a redirect some handler followed anyway
            raise Refused('redirect')
        h = r.headers
        ctype = (h.get('Content-Type') or '').split(';')[0].strip().lower()
        if ctype not in types:
            raise Refused('type')
        n = h.get('Content-Length')
        if n is not None and (not str(n).strip().isdigit() or int(n) > wire):
            raise Refused('too_large')
        enc = (h.get('Content-Encoding') or 'identity').strip().lower()
        if enc not in ('identity', 'gzip'):
            raise Refused('encoding')
        z = zlib.decompressobj(16 + zlib.MAX_WBITS) if enc == 'gzip' else None
        got, parts, size = 0, [], 0
        end = time.monotonic() + DEADLINE
        while True:
            if time.monotonic() > end:
                raise Refused('offline')
            # 2026-12-11 review: read1 returns after one socket read (each at most TIMEOUT), so the deadline above holds
            # within about one TIMEOUT; read(n) waits for all n bytes: a host sending a byte now and then held it for days
            chunk = r.read1(1 << 16) if hasattr(r, 'read1') else r.read(1 << 16)
            if not chunk:
                break
            got += len(chunk)
            if got > wire:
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
        return b''.join(parts)
    except Refused:
        raise
    except Exception:
        raise Refused('offline')
    finally:
        try:
            r.close()
        except Exception:
            pass


# ---- the manifest, read into what the stage needs
_LOCK = threading.Lock()
_STATE = {'t': 0.0, 'index': None, 'files': None, 'error': None, 'error_t': 0.0,
          'flight': None, 'gen': 0}                # 2026-12-11: the manifest read under way (Event); forget() counts up gen
_CACHE = {}                                       # path -> bytes, newest last
_CACHED = [0]
_SHAPED = {}                                      # 'shape/<who>/<name>' -> a checked body shape
_FLIGHT = {}                                      # path -> Event: a download under way (a second ask waits for it)


def _tiers(x):
    """{web: {file, bytes}, hd: {...} | None} of a manifest entry; None when it has no usable web or hd file."""
    def one(f):
        if not isinstance(f, dict) or not isinstance(f.get('file'), str) or not FILE_RE.fullmatch(f['file']):
            return None
        b = f.get('bytes', f.get('size'))
        b = b if type(b) is int and 0 < b <= FILE_MAX else 0
        return {'file': f['file'], 'bytes': b} if b else None
    if not isinstance(x, dict):
        return None
    web, hd = one(x), one(x.get('hd'))
    return {'web': web or hd, 'hd': hd} if (web or hd) else None


# 2026-12-11 review (real-data-1, -2): Save Garage links a few item ids to a model of another kind (Lucia's Ankle Strap
# Stilettos 40bf0c35 -> a hair file, Jason's Slinger Caps 61fb2e89 and ab90f689 -> a beard, the stand-in for his
# Rectangle Shades e2e45b33 -> a cravat): its names for them only share the item's joaat hash. A candidate is kept only
# when its Save Garage kind, slot and type fit the place our own wardrobe list (sgx/itemcatalog.py: the slot of each item)
# gives the item, so a wrong one gets no entry and the page lists the piece as missing. An item our list doesn't know is
# kept as before.
_OUR_SLOT = dict([(s, 'head') for s in ('a037e99f', '31ef8d0c', '54c8d2be', '1078a25f')] + [('671df70d', 'eyes')]
                 + [(s, 'jewel') for s in ('a94cdcc3', '5f8d7725', '01add2ee', '0c065c44', '259c49af')]
                 + [('f5da1b9e', 'hands')] + [(s, 'feet') for s in ('85fc2386', '74b680fb')]
                 + [(s, 'body') for s in ('1023711e', '025dd593', 'f3c4b861', '106d71ba', '022bd537', 'f3d6b88d',
                                          '9fd13851', '3edc3c10', '75eb6957', '2d09b655', '7b3af719', '69705384')])
_SG_KIND = {'hair': ('hair',), 'body': ()}        # a body part is never a wardrobe piece
_SG_SLOT = {'hat': ('head',), 'mask': ('head',), 'feet': ('feet',), 'top': ('body',), 'bottom': ('body',),
            'outer': ('body',), 'full': ('body',), 'bracelet': ('jewel',), 'watch': ('jewel',), 'neck': ('jewel', 'body'),
            'gloves': ('hands',), 'hair': ('hair',), 'beard': ('hair',), 'body hair': ('hair',), 'brows': ('hair',),
            'lashes': ('hair',), 'head': (), 'eyes': (), 'teeth': (), 'body upper': (), 'body lower': ()}  # accessory: any
_SG_TYPE = dict([(t, ('head',)) for t in ('hat', 'helmet', 'masks', 'wrap', 'bandana', 'headphones')]
                + [(t, ('eyes',)) for t in ('shades', 'specs', 'goggles')]
                + [(t, ('jewel',)) for t in ('necklace', 'bracelet', 'watch', 'rings', 'piercing')]
                + [('gloves', ('hands',)), ('neckwear', ('jewel', 'body'))]
                + [(t, ('feet',)) for t in ('shoes', 'boots', 'socks')] + [(t, ('hair',)) for t in ('hair', 'beard')]
                + [(t, ('body',)) for t in ('tshirt', 'tanktop', 'shirt', 'sweatshirt', 'hoodie', 'jacket', 'gilet',
                                            'bodice', 'dress', 'fullbody', 'swimsuit', 'bra', 'undies', 'pants', 'shorts',
                                            'skirt', 'base', 'towel', 'armor')])
_OURS = {}


def _our_place(item):
    """The place our wardrobe list gives an item (8 hex digits), or None when it doesn't know it (or has no list)."""
    if not _OURS:
        ours = {'': None}                            # '': loaded (even when empty); filled whole, then put in at once
        try:
            from sgx import itemcatalog
            for x in itemcatalog.ITEMS:
                p = 'hair' if x.get('cat') == 'hair' else _OUR_SLOT.get(x.get('s'))
                if p and isinstance(x.get('id'), str):
                    ours[x['id']] = p
        except Exception:                            # no list: every candidate is kept, as before
            ours = {'': None}
        _OURS.update(ours)
    return _OURS.get(item)


def _fits(item, g):
    """False when Save Garage's kind, slot or garment type of candidate g can't be the piece our list says item is."""
    mine = _our_place(item)
    if mine is None:
        return True
    h, src = g.get('hash_db'), g.get('source')
    n = h.get('name') if isinstance(h, dict) else None          # its item name, as Save Garage has it
    if not isinstance(n, str) or not n:
        m = re.search(r'internal name (garment_\w+)', src) if isinstance(src, str) else None
        n = m.group(1) if m else ''
    m = re.match(r'garment_(?:s\d+_)?([a-z]+)', n)
    t = m.group(1) if m else ''
    stem = max((s for s in _SG_TYPE if t.startswith(s)), key=len, default=None)    # 'bracelet' before 'bra'
    kind, slot = g.get('kind'), g.get('slot')
    rules = [_SG_KIND.get(kind) if isinstance(kind, str) else None, _SG_SLOT.get(slot) if isinstance(slot, str) else None,
             _SG_TYPE.get(stem)]
    return all(mine in r for r in rules if r is not None)


def build_index(j):
    """(index, files) from the manifest's JSON: index[who] the page's view of one character, files {path: bytes} every
    file the route may fetch (a body shape under 'shape/<who>/<name>': its path). ValueError for a manifest of another
    format."""
    if not isinstance(j, dict) or j.get('format') != 'save-garage-web3d/1':
        raise ValueError('format')
    files, index = {}, {}

    def keep(t):
        for k in ('web', 'hd'):
            if t and t.get(k):
                files[t[k]['file']] = t[k]['bytes']
        return t
    chars = j.get('characters') if isinstance(j.get('characters'), dict) else {}
    for w in WHO:
        c = chars.get(w) if isinstance(chars.get(w), dict) else {}
        base = keep(_tiers(c.get('base')))
        if not base:
            continue
        ml = (c.get('base') or {}).get('mesh_layers')
        layers = {g: l for g, l in list(ml.items())[:64] if isinstance(g, str) and HEX16.fullmatch(g)
                  and isinstance(l, str) and HEX8.fullmatch(l)} if isinstance(ml, dict) else {}
        poses, shapes = c.get('poses') if isinstance(c.get('poses'), dict) else {}, []
        for name, key in SHAPES.items():
            f = poses[key].get('file') if isinstance(poses.get(key), dict) else None
            if isinstance(f, str) and SHAPE_RE.fullmatch(f):
                files['shape/%s/%s' % (w, name)] = f
                shapes.append(name)
        index[w] = {'base': base, 'hair': keep(_tiers(c.get('hair'))), 'layers': layers, 'shapes': shapes, 'items': {}}
    G = j.get('garments') if isinstance(j.get('garments'), list) else []
    by = j.get('garments_by_item') if isinstance(j.get('garments_by_item'), dict) else {}
    for k, lst in by.items():
        w, _, item = str(k).partition(':')
        if w not in index or not HEX8.fullmatch(item) or not isinstance(lst, list):
            continue
        cands = [G[i] for i in lst[:16] if type(i) is int and 0 <= i < len(G) and isinstance(G[i], dict)]
        cands = [g for g in cands if g.get('character') == w and g.get('item_id') == item and _tiers(g) and _fits(item, g)]
        if not cands:
            continue
        # a hair kit the export has twice (a short stub and the whole style): the biggest file, as Save Garage does
        g = max(cands, key=lambda g: g['bytes'] if g.get('slot') == 'hair' and type(g.get('bytes')) is int else 0)
        t = keep(_tiers(g))
        hides = [[h[0], h[1].lstrip('0') or '0'] for h in (g.get('hides') if isinstance(g.get('hides'), list) else [])[:64]
                 if isinstance(h, list) and len(h) == 2 and isinstance(h[0], str) and HEX8.fullmatch(h[0])
                 and isinstance(h[1], str) and MASK.fullmatch(h[1])]
        rgb = g.get('preset_rgb')
        rgb = rgb if isinstance(rgb, list) and len(rgb) == 3 and all(type(v) is int and 0 <= v < 256 for v in rgb) else None
        slot = g.get('slot') if isinstance(g.get('slot'), str) else ''
        layer = g.get('layer') if isinstance(g.get('layer'), str) and HEX8.fullmatch(g['layer']) else ''
        index[w]['items'][item] = {'src': t, 'slot': slot[:40], 'layer': layer, 'hides': hides,
                                   'tint': rgb if g.get('colours_baked') is False else None,
                                   'hair': g.get('strand_hair') is True, 'similar': g.get('stand_in') is True}
    if not index:
        raise ValueError('no characters')
    return index, files


def _manifest():
    """(index, files), read from savegarage.dev at most once an hour (a failure is kept for a minute: no hammering).
    2026-12-11 review: the read and the parse run outside _LOCK (models kept in memory no longer wait for the network),
    one read at a time: meanwhile a caller with an older index gets that one at once, a caller with none waits for the
    read (at most DEADLINE + TIMEOUT) and then looks again."""
    while True:
        with _LOCK:
            now = time.time()
            if _STATE['index'] is not None and now - _STATE['t'] < MANIFEST_TTL:
                return _STATE['index'], _STATE['files']
            if _STATE['error'] and now - _STATE['error_t'] < 60:
                raise Refused(_STATE['error'])
            busy = _STATE['flight']
            if busy is None:
                _STATE['flight'] = mine = threading.Event()
                gen = _STATE['gen']
                break
            if _STATE['index'] is not None:              # the hourly re-read is under way: the last good one meanwhile
                return _STATE['index'], _STATE['files']
        if not busy.wait(DEADLINE + TIMEOUT):
            raise Refused('offline')
    try:
        try:
            raw = _get(MANIFEST, MANIFEST_MAX, JSON_TYPES, wire=MANIFEST_WIRE)
            try:
                idx, files = build_index(json.loads(raw.decode('utf-8')))
            except Exception:                            # any hostile JSON (deep nesting, odd types): not a manifest
                raise Refused('format')
        except Refused as e:
            with _LOCK:
                now = time.time()                        # the minute counts from the failure, not from the start
                if gen != _STATE['gen']:                 # forget() came during the read: nothing is kept
                    raise
                if _STATE['index'] is not None:          # the last good one, while the site doesn't answer;
                    _STATE['t'] = now - MANIFEST_TTL + 60    # asked again in a minute, not on every request
                    return _STATE['index'], _STATE['files']
                _STATE['error'], _STATE['error_t'] = e.code, now
            raise
        with _LOCK:
            if gen == _STATE['gen']:                     # not after a forget() that came during the read
                _STATE.update(t=time.time(), index=idx, files=files, error=None)
        return idx, files
    finally:
        with _LOCK:
            _STATE['flight'] = None
        mine.set()


def index(who):
    """GET /api/stage3d/index/<who>: one character's base, hair, mesh layers and garments by item id (8 hex digits)."""
    if who not in WHO:
        raise Refused('who', 404)
    idx, _ = _manifest()
    if who not in idx:
        raise Refused('missing', 404)
    return dict(idx[who], format='astra-stage3d/1', who=who, source=SOURCE)


def model(path):
    """GET /api/stage3d/file/<path>: the checked bytes of one model the manifest names (kept in memory)."""
    if not isinstance(path, str) or not FILE_RE.fullmatch(path):
        raise Refused('path', 400)
    _, files = _manifest()
    if path not in files:
        raise Refused('unknown', 404)
    while True:
        with _LOCK:
            hit = _CACHE.pop(path, None)
            if hit is not None:
                _CACHE[path] = hit
                return hit
            busy = _FLIGHT.get(path)
            if busy is None:
                _FLIGHT[path] = mine = threading.Event()
                break
        # the same file asked twice: one download, the second waits for it (then finds it kept, or tries itself)
        if not busy.wait(DEADLINE + TIMEOUT):
            raise Refused('offline')
    try:
        return _fetch_model(path, files[path])
    finally:
        with _LOCK:
            _FLIGHT.pop(path, None)
        mine.set()


def clean_shape(j):
    """A body shape's numbers and nothing else: {bones: {name: {t: 3, r: 4, s: 3 numbers}}}. ValueError when it has none."""
    bones = j.get('bones') if isinstance(j, dict) and isinstance(j.get('bones'), dict) else {}
    out = {}
    for name, x in list(bones.items())[:2000]:
        if not BONE.fullmatch(name) or not isinstance(x, dict):
            continue
        b = {k: x[k] for k, n in (('t', 3), ('r', 4), ('s', 3)) if isinstance(x.get(k), list) and len(x[k]) == n
             and all(type(v) in (int, float) and math.isfinite(v) and abs(v) <= 100 for v in x[k])}
        if b:
            out[name] = b
    if not out:
        raise ValueError('no bones')
    return {'bones': out}


def shape(path):
    """GET /api/stage3d/shape/<who>/<name>: one body shape of a character (kept in memory)."""
    who, _, name = path.partition('/')
    if who not in WHO or name not in SHAPES:
        raise Refused('unknown', 404)
    key = 'shape/%s/%s' % (who, name)
    _, files = _manifest()
    if key not in files:
        raise Refused('missing', 404)
    with _LOCK:
        if key in _SHAPED:
            return _SHAPED[key]
    raw = _get(ASSETS + files[key], SHAPE_MAX, JSON_TYPES)
    try:
        out = clean_shape(json.loads(raw.decode('utf-8')))
    except Exception:                                    # any hostile JSON: not a body shape
        raise Refused('bad')
    with _LOCK:
        _SHAPED[key] = out                               # at most len(WHO) * len(SHAPES)
    return out


def _fetch_model(path, declared):
    data = _get(ASSETS + path, min(FILE_MAX, declared + max(4096, declared // 20)), GLB_TYPES)
    try:
        if _m3d is None:
            raise ValueError('no check')
        _m3d.check_glb(data, meshopt=True)
    except Exception:
        raise Refused('bad')
    with _LOCK:
        if path not in _CACHE and len(data) <= CACHE_BYTES // 4:
            _CACHE[path] = data
            _CACHED[0] += len(data)
            while _CACHED[0] > CACHE_BYTES and _CACHE:
                _CACHED[0] -= len(_CACHE.pop(next(iter(_CACHE))))
    return data


def forget():
    """Drop the manifest and every kept model (tests; a new manifest next time). A manifest read under way keeps
    nothing (2026-12-11: it no longer holds _LOCK, so gen tells it that forget() came)."""
    with _LOCK:
        _STATE.update(t=0.0, index=None, files=None, error=None, error_t=0.0, gen=_STATE['gen'] + 1)
        _CACHE.clear()
        _SHAPED.clear()
        _CACHED[0] = 0


# ---- the guard and the answer app.py sends
LOCAL_IPS = ('127.0.0.1', '::1', '::ffff:127.0.0.1')


def local_caller(client_ip, headers):
    """Only this computer's page: a loopback caller, a local Host, no foreign Origin, not cross-site, and the
    X-Stage3D: 1 header (a custom header: a page of another site would need a preflight, which is never granted)."""
    get = headers.get if hasattr(headers, 'get') else (lambda k: None)
    if client_ip not in LOCAL_IPS:
        return False
    host = (get('Host') or '').strip().lower()
    host = host[1:].split(']')[0] if host.startswith('[') else host.rsplit(':', 1)[0] if host.count(':') == 1 else host
    if host not in ('127.0.0.1', 'localhost'):
        return False
    origin = get('Origin')
    if origin and not re.fullmatch(r'https?://(127\.0\.0\.1|localhost)(:\d{1,5})?', origin.strip()):
        return False
    if (get('Sec-Fetch-Site') or 'same-origin').strip().lower() not in ('same-origin', 'none'):
        return False
    return (get('X-Stage3D') or '').strip() == '1'


ROUTE = re.compile(r'/api/stage3d/(index|file|shape)/(.{1,240})')


def answer(path, client_ip, headers):
    """(status, body bytes, content type) for a GET under /api/stage3d/."""
    def js(code, obj):
        return code, json.dumps(obj, separators=(',', ':')).encode('utf-8'), 'application/json; charset=utf-8'
    if not local_caller(client_ip, headers):
        return js(403, {'error': 'forbidden'})
    m = ROUTE.fullmatch(path or '')
    if not m:
        return js(404, {'error': 'not_found'})
    try:
        if m.group(1) == 'index':
            return js(200, index(m.group(2)))
        if m.group(1) == 'shape':
            return js(200, shape(m.group(2)))
        return 200, model(m.group(2)), 'model/gltf-binary'
    except Refused as e:
        return js(e.status, {'error': 'stage3d_' + e.code})
