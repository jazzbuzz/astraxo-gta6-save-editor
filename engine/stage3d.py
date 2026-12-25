# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these lines and every other credit in this file.
"""Outfit studio's 3D stage (Trial, 2026-12-10): a read-only pass-through to Save Garage's 3D models.

Save Garage by NotHGM (https://github.com/NotHGM/save-garage, GPL-3.0 with the additional terms in NOTICE-SaveGarage)
hosts 3D models exported from the game's files at https://savegarage.dev/assets3d/ (manifest format
"save-garage-web3d/1"). The models are never copied into this source, never put into a build and never hosted by us:
the page asks for them only while the 3D switch is on (a user turns it on under a text that says they come from
savegarage.dev; in the owner's build it is on from the start), and this module fetches them then, one file at a time, and keeps them in this process's memory only (no file is written).

Why a route and not the page itself: savegarage.dev sends "Access-Control-Allow-Origin: *" and our page has no
Content-Security-Policy, so a browser could read the files directly. The route is used anyway because (1) Save Garage
1.56.0 found that the Windows web view (msedgewebview2.exe) is blocked where a browser is not, while this process is
the one the user already lets through for the PS5 and GarlicSaves; (2) the page stays same-origin, so a future
Content-Security-Policy needs no outside origin; (3) every file is checked here before the page gets it; (4) the
manifest is about 25 MB of JSON: it is read once here and the page gets a small index of one character.

GET /api/stage3d/index/<who>     who: lucia or jason. {format, source, who, base, hair, layers, shapes, items}
GET /api/stage3d/shape/<who>/<name>   a body shape (SHAPES; Save Garage's "poses"): {bones: {name: {t, r, s}}}, numbers only
GET /api/stage3d/file/<path>     one .glb the manifest names for a character's body or hair or a garment (web or hd
                                 tier), checked: size, type, a self-contained glTF 2.0 binary (sgx.models3d.check_glb);
                                 since 2026-12-13 also a file of a car (below) and the mod shop room ("backdrops")
GET /api/stage3d/car/<id>        2026-12-13, Car Studio 3D (Trial): one car of our list (neon_vehicles.catalog_data()) or a
                                 model hash (8 hex digits): {format, id, hash, words, room, source, manifest}. words: the parts of our
                                 build of it (8 hex digits each, [] for a hash); manifest: Save Garage's own format with this
                                 one car, only the checked fields that ui/sg3d/garage3d.js reads
GET /api/stage3d/part/<part>     a part (8 hex digits) the car itself has no model of: the same manifest with another car that
                                 has one, cut down to its body and that part (a rim, a steering wheel, a plate frame)
GET /api/stage3d/npc/<who>       2026-12-17, the Look builder (Trial): the looks of the game's other people Save Garage has
                                 whole models of (npc/index.json, "save-garage-npc3d/1"; NPC_*): {format, who, source, looks:
                                 {id: {hash, kind, base: {web, hd}, hair: {web} | null, layers, skin, own}}}. In the game such a
                                 look replaces the face, the hair and the body together: the page draws that base and hair in
                                 place of the player's. Their files come through file/, only those this index names, at its sizes
GET /api/stage3d/face/<hash>     a face picture of one of those looks (thumbs/npc/<model hash>.webp), only when the assets'
                                 list of faces names it (FACES): a checked WebP (RIFF....WEBP), at most FACE_MAX, image/webp.
                                 Behind the same guard as the rest (no exception for an <img>): the page asks with the header
                                 and shows the picture as a blob: URL (ui/stage3d.js faceUrl)

The guard (answer): only a caller on this computer (127.0.0.1 or ::1, Host 127.0.0.1 or localhost, no Origin but a
local one, no cross-site Sec-Fetch-Site) that sends the header X-Stage3D: 1 (a cross-site page can't send it without a
preflight this server never grants). Only https://savegarage.dev/assets3d/ is ever fetched; only paths of the
manifest's characters and garments (and of npc/index.json's looks, and listed faces); no redirect is followed (any 3xx
is refused); a size limit while reading (and the manifest's own byte count, for a model); nothing about the user or the
save goes with a request (a generic client name, no cookies, no referrer).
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

import tlsretry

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
MANIFEST_WIRE = 64 << 20                         # the manifest as sent: about 3.5 MB with gzip; 2.1.15: about 25 MB when an
                                                 # antivirus web shield or a proxy unpacks it (3D 'unavailable' for those users)
MANIFEST_MAX = 64 << 20                          # the manifest as JSON: about 25 MB today
FILE_MAX = 32 << 20                              # one model (the largest hd garment is about 19 MB today)
SHAPE_MAX = 1 << 20                              # one body shape (about 20 kB today)
# the body shapes the page offers (2026-12-11; Save Garage's W3_POSES in its ui/app.js): our word -> its file
SHAPES = {'thin': 'named_thin', 'regular': 'named_regular', 'toned': 'named_midmuscle', 'muscle': 'named_muscle', 'heavy': 'named_heavy'}
MANIFEST_TTL = 3600                              # the manifest is read again after an hour (savegarage.dev: max-age=3600)
CACHE_BYTES = 160 << 20                          # models kept in memory, newest last
RATE = 8.0                                       # at most this many requests a second to savegarage.dev (a free host); a car has 2 to 32 files
FILE_RE = re.compile(r'(?!.*\.\.)(?!.*//)[A-Za-z0-9_][A-Za-z0-9_./-]{0,200}\.glb')
SHAPE_RE = re.compile(r'(?!.*\.\.)(?!.*//)[A-Za-z0-9_][A-Za-z0-9_+./-]{0,200}\.json')
# 2026-12-13 the cars: every file lies in the folder of its own car; a wheel's file names its corners after an @
CAR_FILE = re.compile(r'(?:hd/)?garage/([0-9a-f]{8})/[a-z0-9_]{1,60}(?:@[a-z0-9_]{1,80})?\.glb')
CAR_ID = re.compile(r'[a-z0-9_]{1,80}')
PIECE = re.compile(r'[0-9a-z_@-]{1,80}')
SLOT_NAME = re.compile(r'[a-z0-9_]{1,40}')
RGB = re.compile(r'#[0-9a-f]{6}')
BONE = re.compile(r'[A-Za-z0-9_.-]{1,64}')
HEX8 = re.compile(r'[0-9a-f]{8}')
HEX16 = re.compile(r'[0-9a-f]{16}')
MASK = re.compile(r'[0-9a-f]{1,64}')
# 2026-12-13 factory pieces no file has (all 217 models looked at, 2026-12-13): {model: {place: part}}. The set has the
# factory part only with dents, three times: the one with the fewest (measured, then looked at) stands in for it on the stage;
# '' where no file fits (only a bash bar, or nothing): the car stands without. Either way the page says so under the car.
# A place: our slot of the Car Studio and the manifest's slot.
PLACES = {'bonnet': ('Hood', '659da09b'), 'bumper_f': ('bumper_f', 'e7a4b1f5'), 'bumper_r': ('bumper_r', '8d48fd33'),
          'wing_l': ('wings', '15c4ca9b'), 'wing_r': ('wings', '32418394'), 'grill': ('grill', 'f7df3bd4')}
STAND = {
    '3adb9758': {'bonnet': '2d3e77e9'},                                                  # Sugoi
    '45d56ada': {'bonnet': '92e88e7f'},                                                  # Ambulance
    'cb84df29': {'bonnet': 'c388b171'},                                                  # '70 Ganado
    '59e0fbf3': {'bumper_f': 'e808fbc7', 'bumper_r': '207009b4'},                        # '72 Picador
    'd756460c': {'bonnet': 'b3905fa1', 'bumper_f': '5c7fe58e', 'bumper_r': '1f60aef4', 'grill': ''},  # '65 Buccaneer
    '615872f5': {'bonnet': '5ad49b73', 'bumper_f': '696afbcf', 'bumper_r': '1dc89937'},  # '71 Parkland
    'a6a7128a': {'bonnet': '2e27f8ee', 'bumper_f': '8f220cc9', 'bumper_r': 'a35bbc7e'},  # '68 Stallion
    '1004eda4': {'bonnet': '3e6d6903', 'bumper_f': 'b17f7833', 'bumper_r': 'b33bdb2c'},  # '78 Tulip M-100
    '831a21d5': {'bonnet': '06f06c84', 'bumper_f': '97e94d55', 'bumper_r': '92640e84'},  # '77 Phoenix
    '56d42971': {'bonnet': '45869bc3', 'bumper_f': 'c640191f', 'wing_l': 'd35cc748', 'wing_r': 'da22c12c'},      # '72 Tulip
    'bb6b404f': {'bumper_f': '', 'bumper_r': ''},                                        # Primo
    '32f45821': {'bumper_f': '', 'bumper_r': ''},                                        # '93 Arcturus
    '7eaac5f4': {'bumper_f': '', 'bumper_r': ''},                                        # '92 Grouse
}
GLB_TYPES = ('model/gltf-binary', 'application/octet-stream', 'binary/octet-stream')
JSON_TYPES = ('application/json', 'text/json', 'text/plain')
SOURCE = {'name': 'Save Garage by NotHGM', 'url': 'https://github.com/NotHGM/save-garage', 'assets': ASSETS,
          'licence': 'GPL-3.0 with the additional terms in NOTICE-SaveGarage'}
# 2026-12-17 the looks of the game's other people (the Look builder, Trial). Save Garage 1.61.0's own reader of the same file
# is its ui/wardrobe/viewer-npc.js readIndex (GPL-3.0, NotHGM); build_npc keeps its rules and adds ours: every file lies in
# the folder of its own character (as a car's file does), sizes as numbers, counts capped
NPC_INDEX = ASSETS + 'npc/index.json'
NPC_WIRE = 8 << 20                               # npc/index.json as sent (gzip): about 95 kB today
NPC_MAX = 16 << 20                               # as JSON: about 1 MB today (1,304 looks)
NPC_LOOKS = 4000                                 # looks of one character at most (Jason has 792 today)
NPC_ID = re.compile(r'[a-z0-9_]{1,64}')          # a look id: the same ids as our Characters looks (engine/characters.py)
NPC_FILE = re.compile(r'(?!.*\.\.)npc/(?:hd/)?(lucia|jason)/[A-Za-z0-9_][A-Za-z0-9_.-]{0,160}\.glb')
WORD = re.compile(r'[a-z_]{1,24}')               # a look's kind ('people', 'cast') and the roles it lists
HAIR_ROLES = ('hair', 'beard', 'brows', 'lashes')   # 2.2.0 the parts of a look's hair file, by the names of its nodes (hair_0, beard_1 ...)
# 2.2.0 hair the site's export has next to nothing of: a tuft or a bun on a bare head (all of its hair looked through, 2026-12-22).
# The nearest whole hairstyle of the barber's is drawn in its place, by the game's own model names; '' = a shaved head, whose
# stubble is in the skin's picture. Only while the file's own count of strands is under THIN, so a repaired export wins
THIN = 900
HAIR_AS = {'lucia': {'979f39ea': '1b4a8b04', '96aa2f0d': '1b4a8b04',        # the top knot without the hair under it
                     '655ef880': 'acbf2958',                                 # the pixie cut
                     '44cb5cfa': '09ceab10'},                                # the second bob wig: the first
           'jason': {'ae893a57': '5b6e6ff1'}}                                # the slick back
HAIR_BAD = {('lucia', '44cb5cfa'): 9548,         # all of its strands are there, but pressed together in the middle of the head: while it has this count
            ('lucia', 'ped_3ef8cce7'): 1922}     # a look: only the hair at the edges of a bare head and a small knot
LOOK_AS = {'lucia': {'ped_3ef8cce7': '1b4a8b04'}, 'jason': dict(
    [(k, '4bccdd45') for k in ('a_m_x_aa_junkie_mixed_mixed_low_00', 'homeowner', 'lc_racer_06', 'ped_06376b54', 'ped_224a9b68')]
    + [(k, '5b6e6ff1') for k in ('porn_actor', 's_m_x_aa_kitchenstaffcasual_00', 's_m_x_aa_restaurantstaffcasual_00')]
    + [('ped_7c42cd4f', '98834a42'), ('ped_cef235b2', 'a16f66bc'), ('the_president', '2800ef5a')]
    + [(k, '') for k in ('a_m_x_aa_trailerpark_mixed_mixed_low_00', 'chart_bachelor', 'dealergoon_milton', 'dj_sj_manager',
                         'g_m_m_m7mara_00', 'gustavo_herrera', 'ped_a0159619', 's_m_x_aa_landscaperlow_00',
                         's_m_x_aa_pawnshopstaffmid_00', 's_m_x_aa_shootingrangeworker_00', 's_m_x_aa_shopkeeperbodega_00',
                         's_m_x_aa_shopkeeperconveniencestoremarket_00', 'terro')])}
# 2026-12-23 (a first-time user: "Vicki is bald"): 11 women and 24 men have brows or a beard in their file, but no hair at all. They get the
# barber's hairstyle nearest to their own (look_hair_data LOOKS, the one their card names), see build_npc
PLAIN_HAIR = ['#3a2a20', None]                   # a person without a name whose colour nothing says: their files are white, brows too
SKIN = ('upper', 'lower')                        # the whole body skins a look's base may carry (viewer-npc.js SKIN_SLOTS)
# the faces of those people (Save Garage 1.61.0's ui/npcfaces.js): thumbs/manifest.json lists them ("npc", or items.npc),
# else the faces' own thumbs/npc/manifest.json ("items"); a picture is thumbs/npc/<model hash>.webp
FACES = (ASSETS + 'thumbs/manifest.json', ASSETS + 'thumbs/npc/manifest.json')
FACES_MAX = 8 << 20                              # one list as JSON (thumbs/manifest.json lists the garments' pictures too)
FACES_MOST = 20000                               # hashes in a list at most (npcfaces.js MAX)
# 2026-12-22 (helper PROOF, look_proof_data.NO_FACE_PIC): face pictures that show no face (Arnica's): her look gets no hash, so no page
# shows a face picture for her (the card stays plain), and the faces list never names it
NO_FACE = {('lucia', 'arnica'): '62a2299a'}
FACE_MAX = 256 << 10                             # one face picture (256 x 256 pixels: about 4 kB today)
FACE_KEEP = 16 << 20                             # face pictures kept in memory, newest last
WEBP_TYPES = ('image/webp', 'application/octet-stream', 'binary/octet-stream')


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


def _make_openers():
    """The system's certificate list; and (2.1.15) when it can't check savegarage.dev (Linux other than Ubuntu, Macs), the
    same request once more with certifi's list (engine/tlsretry.py). Both check certificates."""
    ctx = tlsretry.certifi_context()
    return tuple([urllib.request.build_opener(_NoRedirect(), _Https()).open]
                 + ([urllib.request.build_opener(_NoRedirect(), _Https(context=ctx)).open] if ctx else []))


# 2.1.17: made at the first request, not at import: their two SSL contexts cost every start about 0.25 s (tlsretry.Lazy)
_OPENERS = tlsretry.Lazy(_make_openers)


def __getattr__(name):
    """stage3d._OPENER: the first way (the system's list), made as at a first request. engine/test_stage3d.py looks at its
    HTTPS handler."""
    if name == '_OPENER':
        return _OPENERS()[0].__self__
    raise AttributeError('module %r has no attribute %r' % (__name__, name))


def _open(url, headers, timeout):
    return tlsretry.open_with('stage3d', _OPENERS(), urllib.request.Request(url, headers=headers, method='GET'), timeout=timeout)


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
    if not url.startswith(ASSETS) or '..' in url or '?' in url or '#' in url \
            or ('@' in url and not CAR_FILE.fullmatch(url[len(ASSETS):])):      # 2026-12-13: a wheel's file name has an @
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
_STATE = {'t': 0.0, 'index': None, 'files': None, 'cars': None, 'error': None, 'error_t': 0.0,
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
    by, thin = j.get('garments_by_item') if isinstance(j.get('garments_by_item'), dict) else {}, set()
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
        if type(g.get('strands')) is int and (g['strands'] < THIN or g['strands'] == HAIR_BAD.get((w, item))):
            thin.add((w, item))
    for w, like in HAIR_AS.items():
        items = index[w]['items'] if w in index else {}
        for a, b in like.items():
            if (w, a) in thin and a in items and b in items and (w, b) not in thin:
                items[a] = dict(items[b], similar=True)
    # 2026-12-25 (the owner's own save: a brown leather hat stood there white): 20 files of the list hold neither a picture nor a colour; the colour of the
    # piece's photo for the 73 items that use them (tools/photo_colours.py, 'bare' in engine/others/moreshapes.json)
    try:
        import moreshapes
        bare = moreshapes.the_list().get('bare') or {}
    except Exception:                                       # without that list: as the file is
        bare = {}
    for w in index:
        for item, g in index[w]['items'].items():
            if g['tint'] is None and not g['hair'] and re.fullmatch('[0-9a-f]{6}', str(bare.get(item) or '')):
                g['tint'] = [int(bare[item][i:i + 2], 16) for i in (0, 2, 4)]
    if not index:
        raise ValueError('no characters')
    return index, files


# ---- 2026-12-13 the cars (Car Studio 3D, Trial): Save Garage's "vehicles". A car is a body, its pieces (wheels, brakes,
# parts), the game's configurations (which pieces, which body nodes are left out, the paint, the part words), the mod parts
# with their slot, and the stickers of its paint jobs. The page puts a car together with Save Garage's own
# ui/sg3d/garage3d.js (unchanged), so a car keeps the manifest's field names here; only the fields that file reads are
# kept, each one checked. All cars are kept packed (about 3 MB), one is unpacked when it is asked for.
NODE = re.compile(r'[A-Za-z0-9_./~ -]{1,120}')
ROLES = ('part', 'switch', 'wheel', 'brake')
CORNER = re.compile(r'[lr](?:f|r|m\d*)')


def _src(x, h):
    """{file, bytes} of one file of car h, or None when it is not a file of that car's own folder."""
    f = x.get('file') if isinstance(x, dict) else None
    m = CAR_FILE.fullmatch(f) if isinstance(f, str) else None
    b = x.get('bytes') if m else None
    return {'file': f, 'bytes': b} if m and m.group(1) == h and type(b) is int and 0 < b <= FILE_MAX else None


def _items(x, most):
    return [(k, v) for k, v in list(x.items())[:most] if isinstance(k, str)] if isinstance(x, dict) else []


def _list(x, ok, most):
    return [v for v in (x if isinstance(x, list) else [])[:most] if isinstance(v, str) and ok.fullmatch(v)]


def _text(x, most):
    return re.sub(r'[\x00-\x1f<>"&]', '', x)[:most] if isinstance(x, str) else ''


def _hdcar(x, h):
    """The high-detail body: its files and which bones each node hangs on (numbers into joints), or None."""
    if not isinstance(x, dict) or x.get('format') != 1:
        return None
    body = [s for s in (_src(b, h) for b in (x['body'] if isinstance(x.get('body'), list) else [])[:8]) if s]
    joints = x['joints'][:4000] if isinstance(x.get('joints'), list) else []
    if not body or not all(isinstance(j, str) and HEX8.fullmatch(j) for j in joints):
        return None

    def bones(o, ok):
        return {k: [i for i in a[:64] if type(i) is int and 0 <= i < len(joints)] for k, a in _items(o, 4000)
                if ok.fullmatch(k) and isinstance(a, list)}
    return {'format': 1, 'body': body, 'joints': joints, 'geoms': bones(x.get('geoms'), NODE), 'nodes': bones(x.get('nodes'), NODE),
            'hides': bones(x.get('hides'), HEX8)}


def _car(h, x):
    """Car h of the manifest with only the checked fields garage3d.js readGarage() reads, or None without a body."""
    if not isinstance(x, dict):
        return None
    body = [s for s in (_src(b, h) for b in (x['body'] if isinstance(x.get('body'), list) else [])[:8]) if s]
    if not body:
        return None
    pieces = {}
    for k, p in _items(x.get('pieces'), 2000):
        s = _src(p, h) if PIECE.fullmatch(k) else None
        if not s:
            continue
        s['role'] = p['role'] if p.get('role') in ROLES else 'part'
        hd = _src(p.get('hd'), h)
        if hd:
            s['hd'] = hd
        if isinstance(p.get('part'), str) and HEX8.fullmatch(p['part']):
            s['part'] = p['part']
        if isinstance(p.get('origin'), str):
            s['origin'] = 'later'                        # added to the export later: not in a whole-car high-detail file
        pieces[k] = s
    rows = [(k, m) for k, m in _items(x.get('mods'), 600) if HEX8.fullmatch(k) and isinstance(m, dict)
            and isinstance(m.get('slot'), str) and HEX8.fullmatch(m['slot'])]
    brackets = any(_list(m.get('brackets'), PIECE, 60) for _, m in rows)      # 8 cars: the switches that pick them are kept then
    mods = {}
    for k, m in rows:
        mods[k] = e = {'slot': m['slot'], 'pieces': _list(m.get('pieces'), PIECE, 60), 'hides': _list(m.get('hides'), NODE, 60)}
        # 2026-12-16 (fit check): the body nodes the part takes only some triangles of (the factory bumper or hood inside the
        # body); the page hides those on the joints hdcar.hides names, so a new part is not drawn over the old one
        partly = _list(m.get('hides_partly'), NODE, 60)
        if partly:
            e['hides_partly'] = partly
        # 1.2.0: a piece that every option of one of the part's switches shows is always there, and garage3d.js does not know it:
        # the big half of a police light bar, the lamps of 1,700 parts (98 of 100 factory builds with such a part list it too)
        for w in (m['switches'] if isinstance(m.get('switches'), list) else [])[:40]:
            always = _list(w.get('default'), PIECE, 20) if isinstance(w, dict) else []
            if always and all(isinstance(b, list) and sorted(map(str, b)) == sorted(always) for _, b in _items(w.get('options'), 40)):
                for q in always:
                    if q not in pieces:
                        e['short'] = True                # this car's set has only a half of the part
                    elif q not in e['pieces'] and q not in _list(m.get('brackets'), PIECE, 60) and len(e['pieces']) < 60:
                        e['pieces'].append(q)
        if brackets:
            e['brackets'] = _list(m.get('brackets'), PIECE, 60)
            e['switches'] = [{'options': {a: _list(b, PIECE, 20) for a, b in _items(w.get('options'), 40) if HEX8.fullmatch(a)}}
                             for w in (m['switches'] if isinstance(m.get('switches'), list) else [])[:40] if isinstance(w, dict)]
            e['pieces_with'] = {a: _list(b, PIECE, 60) for a, b in _items(m.get('pieces_with'), 200) if HEX8.fullmatch(a)}
    decals = {}
    for k, d in _items(x.get('decals'), 600):
        s = _src(d, h) if HEX8.fullmatch(k) else None
        if not s:
            continue
        hd = _src(d.get('hd'), h)
        if hd:
            s['hd'] = hd
        if isinstance(d.get('slot'), str) and HEX8.fullmatch(d['slot']):
            s['slot'] = d['slot']
        decals[k] = s
    configs = {}
    for k, c in _items(x.get('configurations'), 200):
        if not re.fullmatch(r'[0-9]{1,3}', k) or not isinstance(c, dict):
            continue
        configs[k] = e = {'pieces': _list(c.get('pieces'), PIECE, 2000), 'body_hidden': _list(c.get('body_hidden'), NODE, 400),
                          'parts': _list(c.get('parts'), HEX8, 600), 'implied': _list(c.get('implied'), HEX8, 60),
                          'slots': {a: b for a, b in _items(c.get('slots'), 400) if HEX8.fullmatch(a) and isinstance(b, str) and HEX8.fullmatch(b)},
                          'emergency': c.get('emergency') is True, 'exact': c.get('exact') is not False}
        lin = c.get('paint_linear')
        if isinstance(lin, list) and len(lin) == 3 and all(type(v) in (int, float) and 0 <= v <= 1 for v in lin):
            e['paint_linear'] = lin
        if isinstance(c.get('colour_rgb'), str) and RGB.fullmatch(c['colour_rgb']):
            e['colour_rgb'] = c['colour_rgb']
        hd = _src(c.get('hd'), h)
        if hd:
            e['hd'] = hd
    out = {'display_name': _text(x.get('display_name'), 60), 'make': _text(x.get('make'), 40), 'body': body, 'pieces': pieces,
           'palettes': [_list(a, RGB, 160) for a in (x['palettes'] if isinstance(x.get('palettes'), list) else [])[:8]],
           'configurations': configs, 'mods': mods, 'decals': decals}
    hd = _hdcar(x.get('hdcar'), h)
    if hd:
        out['hdcar'] = hd
    return out


def _pieces_of(x, part):
    """The pieces of a part on car x (as garage3d.js piecesOf): the mod's own, else every piece marked with the part."""
    own = [k for k in (x['mods'].get(part) or {}).get('pieces') or [] if k in x['pieces']]
    return own or [k for k, p in x['pieces'].items() if p.get('part') == part]


def build_cars(j):
    """{cars {hash: packed entry}, names {another hash of a car: hash}, slots {slot hash: name}, where {part: the car that
    shows it best}, room} from the manifest's JSON. ValueError when it holds no car."""
    V = _items(j.get('vehicles') if isinstance(j, dict) else None, 2000)
    cars, best = {}, {}
    for h, x in V:
        e = _car(h, x) if HEX8.fullmatch(h) else None
        if not e:
            continue
        cars[h] = zlib.compress(json.dumps(e, separators=(',', ':')).encode('utf-8'), 6)
        have = {}
        for k, p in e['pieces'].items():
            if p.get('part'):
                have.setdefault(p['part'], [])
        for part in {*have, *e['mods'], *e['decals']}:
            ks = _pieces_of(e, part)
            if not ks and part not in e['decals']:
                continue
            # for a wheel the car with the plain four corners, else the one with the smallest files
            corners = {c for k in ks for c in CORNER.findall(k.partition('@')[2].replace('_inr', ''))}
            size = sum(e['pieces'][k]['bytes'] for k in ks) + (e['decals'].get(part) or {}).get('bytes', 0)
            rank = (corners != {'lf', 'lr', 'rf', 'rr'}, bool((e['mods'].get(part) or {}).get('short')), size, h)
            if part not in best or rank < best[part]:
                best[part] = rank
    if not cars:
        raise ValueError('no cars')
    names = {a: b for a, b in _items(j.get('vehicle_aliases'), 2000) if HEX8.fullmatch(a) and isinstance(b, str) and b in cars and a not in cars}
    slots = {a: b for a, b in _items(j.get('mod_slots'), 400) if HEX8.fullmatch(a) and isinstance(b, str) and SLOT_NAME.fullmatch(b)}
    return {'cars': cars, 'names': names, 'slots': slots, 'where': {p: r[-1] for p, r in best.items()}, 'room': _room(j.get('backdrops'))}


def _room(x):
    """The mod shop around a car (the manifest's backdrops.garage): {file, bytes, lights}, or None."""
    g = x.get('garage') if isinstance(x, dict) else None
    f, b = (g.get('file'), g.get('bytes')) if isinstance(g, dict) else (None, None)
    if not isinstance(f, str) or not f.startswith('backdrops/') or not FILE_RE.fullmatch(f) or type(b) is not int or not 0 < b <= FILE_MAX:
        return None
    num = lambda v: type(v) in (int, float) and math.isfinite(v) and abs(v) <= 1000
    lights = [{'p': q['p'], 'colour': q['colour']} for q in (g['lights'] if isinstance(g.get('lights'), list) else [])[:8]
              if isinstance(q, dict) and isinstance(q.get('p'), list) and len(q['p']) == 3 and all(num(v) for v in q['p'])
              and isinstance(q.get('colour'), str) and RGB.fullmatch(q['colour'])]
    return {'file': f, 'bytes': b, 'lights': lights}


def _cars():
    _manifest()
    with _LOCK:
        cars = _STATE['cars']
    if cars is None:
        raise Refused('format')
    return cars


def _entry(cars, h):
    raw = cars['cars'].get(cars['names'].get(h, h))
    return json.loads(zlib.decompress(raw)) if raw else None


def _car_files(x):
    """{path: bytes} of every file a car's entry names."""
    out = {}

    def add(s):
        if s:
            out[s['file']] = s['bytes']
    for s in x['body'] + (x.get('hdcar') or {}).get('body', []):
        add(s)
    for s in [*x['pieces'].values(), *x['decals'].values()]:
        add(s)
        add(s.get('hd'))
    for c in x['configurations'].values():
        add(c.get('hd'))
    return out


def _one(cars, h, x):
    return {'format': 'save-garage-web3d/1', 'mod_slots': cars['slots'], 'vehicles': {h: x}}


def car(cid):
    """GET /api/stage3d/car/<id>: one car of our list, or a model by its hash. words: the parts of our list's build. stand:
    [[our place, the manifest's slot, a part or '']] of the factory pieces that no file has (STAND)."""
    words = []
    if HEX8.fullmatch(cid):
        h = cid
    elif CAR_ID.fullmatch(cid):
        try:
            import neon_vehicles                         # only when a car is asked for: this module runs without it
            m = neon_vehicles.catalog_data()['offer'].get(cid)
            h, words = '%08x' % m['hash'], ['%08x' % w for w in m['build']['parts']]
        except Exception:
            raise Refused('unknown', 404)
    else:
        raise Refused('path', 400)
    cars = _cars()
    h = cars['names'].get(h, h)
    x = _entry(cars, h)
    if not x:
        raise Refused('missing', 404)
    stand = [list(PLACES[s]) + [p] for s, p in STAND.get(h, {}).items() if not p or p in x['mods']]
    return {'format': 'astra-car3d/1', 'id': cid, 'hash': h, 'words': words, 'stand': stand, 'room': cars['room'], 'source': SOURCE, 'manifest': _one(cars, h, x)}


def part(p):
    """GET /api/stage3d/part/<part>: a car that has a model of the part, cut down to its body and that part."""
    if not HEX8.fullmatch(p):
        raise Refused('path', 400)
    cars = _cars()
    h = cars['where'].get(p)
    if not h:
        raise Refused('missing', 404)
    x = _entry(cars, h)
    keep = {'display_name': x['display_name'], 'make': x['make'], 'body': x['body'],
            'pieces': {k: x['pieces'][k] for k in _pieces_of(x, p)}, 'palettes': [], 'configurations': {},
            'mods': {p: dict(x['mods'][p], brackets=[], switches=[], pieces_with={})} if p in x['mods'] else {},
            'decals': {p: x['decals'][p]} if p in x['decals'] else {}}
    return {'format': 'astra-car3d/1', 'part': p, 'hash': h, 'source': SOURCE, 'manifest': _one(cars, h, keep)}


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
                whole = json.loads(raw.decode('utf-8'))
                idx, files = build_index(whole)
            except Exception:                            # any hostile JSON (deep nesting, odd types): not a manifest
                raise Refused('format')
            try:
                cars = build_cars(whole)                 # 2026-12-13; trouble with the cars leaves the clothes stage as it is
                if cars['room']:
                    files[cars['room']['file']] = cars['room']['bytes']
            except Exception:
                cars = None
            del whole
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
                _STATE.update(t=time.time(), index=idx, files=files, cars=cars, error=None)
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
    mine = CAR_FILE.fullmatch(path) if isinstance(path, str) else None      # 2026-12-13: a file of a car
    if not mine and (not isinstance(path, str) or not FILE_RE.fullmatch(path)):
        raise Refused('path', 400)
    if mine:
        x = _entry(_cars(), mine.group(1))
        files = _car_files(x) if x else {}
    elif path.startswith('npc/'):                       # 2026-12-17: a file of another person's look: only npc/index.json
        _, files = _NPC.get()                           # names one (build_npc: NPC_FILE, in its own character's folder)
    else:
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


# ---- 2026-12-17 the Look builder (Trial): the looks of the game's other people, whole (npc/index.json), and their faces.
# Based on Save Garage by NotHGM (https://github.com/NotHGM/save-garage), GPL-3.0 with the additional terms in
# NOTICE-SaveGarage: the index as its ui/wardrobe/viewer-npc.js readIndex reads it, the faces list as its ui/npcfaces.js
# faces() does.
class _Doc:
    """One more JSON file of the assets, read as the manifest is (_manifest): at most once an hour, one read at a time and
    outside _LOCK, the last good one meanwhile and while the site doesn't answer, a failure kept for a minute (no
    hammering), nothing kept from a read that forget() came during. read(): the checked value, or Refused."""
    def __init__(self, read):
        self.read, self.flight, self.gen = read, None, 0
        self.t, self.value, self.error, self.error_t = 0.0, None, None, 0.0

    def drop(self):                                      # under _LOCK (forget)
        self.t, self.value, self.error, self.error_t, self.gen = 0.0, None, None, 0.0, self.gen + 1

    def get(self):
        while True:
            with _LOCK:
                now = time.time()
                if self.value is not None and now - self.t < MANIFEST_TTL:
                    return self.value
                if self.error and now - self.error_t < 60:
                    raise Refused(self.error)
                busy = self.flight
                if busy is None:
                    self.flight = mine = threading.Event()
                    gen = self.gen
                    break
                if self.value is not None:               # the hourly re-read is under way: the last good one meanwhile
                    return self.value
            if not busy.wait(DEADLINE + TIMEOUT):
                raise Refused('offline')
        try:
            try:
                value = self.read()
            except Refused as e:
                with _LOCK:
                    now = time.time()
                    if gen != self.gen:                  # forget() came during the read: nothing is kept
                        raise
                    if self.value is not None:           # the last good one, asked again in a minute
                        self.t = now - MANIFEST_TTL + 60
                        return self.value
                    self.error, self.error_t = e.code, now
                raise
            with _LOCK:
                if gen == self.gen:
                    self.t, self.value, self.error = time.time(), value, None
            return value
        finally:
            with _LOCK:
                self.flight = None
            mine.set()


_TONES = {}


def style(who, look):
    """The barber's hairstyle nearest to a look's own hair (look_hair_data LOOKS: the one written with it, and named on its card), or ''."""
    tones(who, look)
    return _TONES['style'].get('%s/%s' % (who, look)) or ''


def tones(who, look):
    """2.2.0 {'hair': [root '#rrggbb', tip or None], 'beard': the same}: the real colours of another person's hair, as far as they are
    known, else {}. Their hair files have a default colour only (looked at 2026-12-22: 'Bleach Blonde' Bailey is dark brown in hers, and
    47 of 47 people without a name are white, brows too). Known are the barber's colours that come nearest to the game's own of each
    person (new_looks_data SHADE and BEARD_SHADE, look_hair_data LOOKS), as the page's colour dots show them (barber.swatch)."""
    if not _TONES:
        got = {}
        styles = _TONES['style'] = {}
        try:
            import characters
            import look_hair_data
            import new_looks_data
            from sgx164 import barber
            same = {}                            # some looks have another id in our list
            for inv, ours, theirs in (r[:3] for r in characters._TABLE + characters._HEAD_ROWS):
                same['%s/%s' % (WHO[inv], ours)] = '%s/%s' % (WHO[inv], theirs)

            def dot(kit):
                t = barber.swatch(kit) if kit else None
                return list(t) if t else None
            for k, (cut, hair, _, beard) in look_hair_data.LOOKS.items():
                styles[k] = styles[same.get(k, k)] = cut
                x = {'hair': dot(hair), 'beard': dot(beard)}
                got[k] = got[same.get(k, k)] = {r: t for r, t in x.items() if t}
            for part, table, pre in (('hair', new_looks_data.SHADE, ''), ('beard', new_looks_data.BEARD_SHADE, WHO[1] + '/')):
                for kit, names in table.items():
                    t = dot(kit)
                    for k in names.split() if t else ():
                        got.setdefault(pre + k, {})[part] = t
        except Exception:                        # (a picture's colour is never a reason to fail)
            pass
        _TONES['all'] = got
    return _TONES['all'].get('%s/%s' % (who, look)) or ({'hair': PLAIN_HAIR} if look.startswith('ped_') else {})


def build_npc(j):
    """({who: {id: look}}, files {path: bytes}) from npc/index.json's JSON: a look {hash, kind, base: {web, hd}, hair: {web,
    roles: which of hair, beard, brows, lashes its file has (2.2.0), as: LOOK_AS's hairstyle or '', or style() when its file has no hair, tones: tones() when known} | None, layers, skin, own}, only with a base file in its
    own character's folder (web; hd when it has one). ValueError for a file of another format or one without a look."""
    if not isinstance(j, dict) or j.get('format') != 'save-garage-npc3d/1':
        raise ValueError('format')
    looks = j.get('looks') if isinstance(j.get('looks'), dict) else {}
    out, files = {}, {}

    def one(f, w):
        p = f.get('file') if isinstance(f, dict) else None
        m = NPC_FILE.fullmatch(p) if isinstance(p, str) else None
        b = f.get('bytes') if m else None
        return {'file': p, 'bytes': b} if m and m.group(1) == w and type(b) is int and 0 < b <= FILE_MAX else None

    def words(x, ok, most):
        seen = []
        for r in (x if isinstance(x, list) else [])[:most]:
            if isinstance(r, str) and ok(r) and r not in seen:
                seen.append(r)
        return seen
    for w in WHO:
        mine = {}
        for k, x in _items(looks.get(w), NPC_LOOKS):
            b = x.get('base') if NPC_ID.fullmatch(k) and isinstance(x, dict) else None
            web = one(b, w)
            if not web:
                continue
            hd, hair = one(b.get('hd'), w), one(x.get('hair'), w)
            ml = b.get('mesh_layers')
            h, kind = x.get('hash'), x.get('kind')
            pc = x['hair'].get('pieces') if hair else None
            pc = [p for p in (pc if isinstance(pc, list) else [])[:64] if isinstance(p, dict)]
            roles = words([p.get('slot') for p in pc], lambda r: r in HAIR_ROLES, 64)
            mine_ = [p.get('strands') for p in pc if p.get('slot') == 'hair']
            few = {'as': LOOK_AS[w][k]} if k in LOOK_AS.get(w, ()) and all(type(n) is int for n in mine_) and (sum(mine_) < THIN or sum(mine_) == HAIR_BAD.get((w, k))) else {}
            if roles and 'hair' not in roles and k not in LOOK_AS.get(w, ()) and style(w, k):
                few = {'as': style(w, k)}
            real = tones(w, k) if hair else None
            if real:
                few['tones'] = real
            mine[k] = {'hash': h if isinstance(h, str) and HEX8.fullmatch(h) and (w, k) not in NO_FACE else '',
                       'kind': kind if isinstance(kind, str) and WORD.fullmatch(kind) else '',
                       'base': {'web': web, 'hd': hd}, 'hair': dict({'web': hair, 'roles': roles}, **few) if hair else None,
                       'layers': {g: l for g, l in _items(ml, 64) if HEX16.fullmatch(g) and isinstance(l, str) and HEX8.fullmatch(l)},
                       'skin': words(x.get('skin'), lambda r: r in SKIN, 8),
                       'own': words(x.get('own'), lambda r: WORD.fullmatch(r) is not None, 16)}
            for t in (web, hd, hair):
                if t:
                    files[t['file']] = max(files.get(t['file'], 0), t['bytes'])
        if mine:
            out[w] = mine
    if not out:
        raise ValueError('no looks')
    return out, files


def _read_npc():
    raw = _get(NPC_INDEX, NPC_MAX, JSON_TYPES, wire=NPC_WIRE)
    try:
        return build_npc(json.loads(raw.decode('utf-8')))
    except Exception:                                    # any hostile JSON (deep nesting, odd types): not the index
        raise Refused('format')


def face_list(j):
    """The model hashes (8 hex digits) a faces list names, as npcfaces.js faces() reads it: "save-garage-thumbs/..." with
    items.npc (or npc), or "save-garage-npc-thumbs/..." with items. An empty set for anything else."""
    f = j.get('format') if isinstance(j, dict) else None
    if not isinstance(f, str):
        return frozenset()
    if f.startswith('save-garage-npc-thumbs/'):
        lst = j.get('items')
    elif f.startswith('save-garage-thumbs/'):
        it = j.get('items')
        lst = it['npc'] if isinstance(it, dict) and isinstance(it.get('npc'), list) else j.get('npc')
    else:
        lst = None
    out = set()
    for x in (lst if isinstance(lst, list) else [])[:FACES_MOST]:
        h = x.strip().lower() if isinstance(x, str) else ''
        h = h[2:] if h.startswith('0x') else h
        if HEX8.fullmatch(h) and h not in NO_FACE.values():
            out.add(h)
    return frozenset(out)


def _read_faces():
    """The faces list: thumbs/manifest.json's, else thumbs/npc/manifest.json's; an empty set when neither has one (kept an
    hour, as a list would be). Any other trouble (offline) is Refused and kept a minute."""
    for url in FACES:
        try:
            raw = _get(url, FACES_MAX, JSON_TYPES)
        except Refused as e:
            if e.code == 'missing':
                continue
            raise
        try:
            got = face_list(json.loads(raw.decode('utf-8')))
        except Exception:                                # not JSON, or hostile: no faces from this one
            got = frozenset()
        if got:
            return got
    return frozenset()


_NPC = _Doc(_read_npc)
_FACE_LIST = _Doc(_read_faces)
_FACED = {}                                       # hash -> a checked face picture, newest last
_FACED_N = [0]


def npc(who):
    """GET /api/stage3d/npc/<who>: the looks of other people npc/index.json has for one character, by look id."""
    if who not in WHO:
        raise Refused('who', 404)
    looks, _ = _NPC.get()
    if who not in looks:
        raise Refused('missing', 404)
    return {'format': 'astra-npc3d/1', 'who': who, 'source': SOURCE, 'looks': looks[who]}


def is_webp(b):
    """A whole WebP file: RIFF, its size field the file's own, WEBP, then a VP8, VP8L or VP8X chunk; at most FACE_MAX."""
    return (isinstance(b, bytes) and 20 <= len(b) <= FACE_MAX and b[:4] == b'RIFF' and b[8:12] == b'WEBP'
            and int.from_bytes(b[4:8], 'little') == len(b) - 8 and b[12:16] in (b'VP8 ', b'VP8L', b'VP8X'))


def face(h):
    """GET /api/stage3d/face/<hash>: the checked face picture of a model the faces list names (kept in memory)."""
    if not isinstance(h, str) or not HEX8.fullmatch(h):
        raise Refused('path', 400)
    if h not in _FACE_LIST.get():
        raise Refused('missing', 404)
    key = 'face/' + h                                    # never a model's path (those end in .glb)
    while True:
        with _LOCK:
            hit = _FACED.pop(h, None)
            if hit is not None:
                _FACED[h] = hit
                return hit
            busy = _FLIGHT.get(key)
            if busy is None:
                _FLIGHT[key] = mine = threading.Event()
                break
        if not busy.wait(DEADLINE + TIMEOUT):             # the same picture asked twice: one download
            raise Refused('offline')
    try:
        data = _get(ASSETS + 'thumbs/npc/%s.webp' % h, FACE_MAX, WEBP_TYPES)
        if not is_webp(data):
            raise Refused('bad')
        with _LOCK:
            if h not in _FACED:
                _FACED[h] = data
                _FACED_N[0] += len(data)
                while _FACED_N[0] > FACE_KEEP and _FACED:
                    _FACED_N[0] -= len(_FACED.pop(next(iter(_FACED))))
        return data
    finally:
        with _LOCK:
            _FLIGHT.pop(key, None)
        mine.set()


def forget():
    """Drop the manifest and every kept model (tests; a new manifest next time). A manifest read under way keeps
    nothing (2026-12-11: it no longer holds _LOCK, so gen tells it that forget() came). 2026-12-17: the looks of other
    people and the faces too."""
    with _LOCK:
        _STATE.update(t=0.0, index=None, files=None, cars=None, error=None, error_t=0.0, gen=_STATE['gen'] + 1)
        _CACHE.clear()
        _SHAPED.clear()
        _CACHED[0] = 0
        _NPC.drop()
        _FACE_LIST.drop()
        _FACED.clear()
        _FACED_N[0] = 0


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


ROUTE = re.compile(r'/api/stage3d/(index|file|shape|car|part|npc|face)/(.{1,240})')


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
        if m.group(1) == 'car':                          # 2026-12-13 Car Studio 3D (Trial)
            return js(200, car(m.group(2)))
        if m.group(1) == 'part':
            return js(200, part(m.group(2)))
        if m.group(1) == 'npc':                          # 2026-12-17 the Look builder (Trial)
            return js(200, npc(m.group(2)))
        if m.group(1) == 'face':
            return 200, face(m.group(2)), 'image/webp'
        return 200, model(m.group(2)), 'model/gltf-binary'
    except Refused as e:
        return js(e.status, {'error': 'stage3d_' + e.code})
