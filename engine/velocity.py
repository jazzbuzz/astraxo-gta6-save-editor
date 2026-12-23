# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
"""Velocity (Trial, 2026-12-17; the owner: "put an option also for this velocity ... like a tick ... we can test it, me and
you"): a free save service with no account, https://vty.dev by InertiaUX (open source, MIT; not GarlicSaves, not Sony).
Its API hands each job to a "worker" (a PS5 that Velocity enrolled) and gives the result back. This module is our own
client of that public API, written from the calls of its open-source Desktop app (github.com/InertiaUX/velocity-desktop,
src-tauri/src/core/pairing_api.rs and save_jobs.rs, read 2026-12-17); none of its code is copied here.

The three jobs the editor needs, with the same calls and results as GarlicSaves' (engine/garlic.py), so app.py can use
either one:
  derive(client_hex, server_hex)   the PS5 transfer key (operation pairing-keys): 40 bytes, key 16, key 16, nonce 4, nonce 4
  decrypt_many(images, out_dir)    unlock (operation decrypt), one job per save image, a few at once: its save-tree.zip,
                                   unpacked to out_dir/<image name>. The files Velocity needs to lock that save again
                                   (SIDECARS: the original image, its geometry chives.json, ...) go to <folder>/.velocity,
                                   never beside the save's own files: app.py copies a save folder without it (NO_SIDE).
  encrypt(workspace_zip, account, out_path, sidecars=<folder>/.velocity)
                                   lock (operation encrypt): the edited files with the sidecars, as a stored zip (no
                                   compression, the files at its root, as Velocity's Desktop packs one) -> one save image.
                                   2.1.23: also a save GarlicSaves unlocked (lock_kit), and GarlicSaves locks one Velocity
                                   unlocked (twin): the two services' files are the same.
A job: POST /v1/jobs (JSON) -> job_id and read_token; POST /v1/artifacts (the file's bytes; Bearer read_token,
X-Velocity-Job, X-Velocity-Name); GET /v1/jobs/<id>/result about once a second until completed | failed | cancelled;
GET /v1/jobs/<id>/outputs/<name>; POST /v1/jobs/<id>/cancel when nobody waits for it any more.
Every failure is a VelocityError, a garlic.GarlicError, so app.py's handling of a failed save job stays as it is.
What is sent: the save image (or the edited files), the account id it is locked for, and for a transfer key the two
values of the PS5's handshake with the PS5's address and host id; nothing else of this PC.
NOT PROVEN: Velocity itself is a few days old and says its console runs are not recorded yet; the owner tests it on his PS5."""
import hashlib
import json
import os
import re
import shutil
import ssl
import threading
import time
import urllib.error
import urllib.request
import zipfile
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

from garlic import GarlicError

BASE = 'https://api.vty.dev'
AGENT = 'GTA6SaveEditor-AstraXO'
OFFLINE = os.environ.get('GSE_OFFLINE') == '1'              # tests: nothing but this PC itself (127.0.0.1) is ever asked
SIDE_DIR = '.velocity'                                     # in an unlocked save folder: what Velocity needs to lock it again
SIDECARS = ('PS5IMAGE', 'PS5KEY', 'PS5PARAM_SIZE', 'chives.json', 'vty.json')
NEEDED = ('PS5IMAGE', 'chives.json')                       # without these two Velocity's worker refuses to lock (its encrypt plan)
GEOMETRY = ('vty.json', 'chives.json')                     # 2.1.21: the worker's image geometry, vty.json since about 2026-12-19
TEMPLATE = 'ASAV.template'                                 # 2.1.21: the save's own ASAV container, in .velocity only, never sent
_INNER = re.compile(r'SARC[0-9]{4}|memory\.dat')
# 2.1.23, one kind of unlocked folder for both services (checked on 2026-12-21 on a real save both had unlocked): beside the
# save GarlicSaves keeps chives.dat (the save file as the game wrote it, its ASAV container, behind a 32-byte head) and
# chives.json (the image's geometry). Velocity's unlock gives the same two, so twin() writes them exactly as GarlicSaves
# does, byte for byte, and either service locks a save the other one unlocked: GarlicSaves needs the two, Velocity the
# original image (the download's own copy on this PC), the geometry and the container. No file here is part of the save.
CHIVES_DAT, CHIVES_JSON = 'chives.dat', 'chives.json'
NOT_SAVE = SIDECARS + (CHIVES_DAT, 'PARAM.SFO', 'transform-report.json')
# A worker up to 0.4.4 reads the geometry only as chives.json and copies any file it does not know, vty.json too, into the
# save; a newer one writes vty.json. So the first try sends chives.json alone (a clean save on every worker that takes it),
# and only a worker that asks for the geometry (GEO_ASKED) gets it under both names, as Velocity's own Desktop sends it
GEO_ASKED = re.compile(r'saved image geometry', re.I)


def can_lock(side):
    """True when the .velocity folder `side` holds what Velocity needs to lock the save again: the original image and its
    geometry (vty.json, or chives.json as before 2026-12-19)."""
    return os.path.isfile(os.path.join(str(side), 'PS5IMAGE')) and any(os.path.isfile(os.path.join(str(side), g)) for g in GEOMETRY)


NOT_WRITTEN = 'this PC could not write the unlocked files'


def move_dir(src, dst):
    """Put a folder in its place (dst is replaced). Windows can hold a new file for a moment (antivirus): tried again, then copied."""
    shutil.rmtree(dst, ignore_errors=True)
    for wait in (0.05, 0.2, 0.5, 1.0):
        try:
            os.replace(src, dst)
            return
        except FileNotFoundError:
            raise
        except OSError:
            time.sleep(wait)
    shutil.copytree(src, dst, dirs_exist_ok=True)
    shutil.rmtree(src, ignore_errors=True)


def slayer(name, asav):
    """GarlicSaves' chives.dat for the save file `name` whose container is `asav`."""
    n = name.encode('ascii')
    return b'SLAYER1\0' + (1).to_bytes(4, 'little') + len(n).to_bytes(4, 'little') + n + len(asav).to_bytes(8, 'little') + bytes(asav)


def geometry_text(raw, image_name):
    """GarlicSaves' chives.json (its very text) from a worker's geometry file; None when it is not one."""
    try:
        v = json.loads(raw)
        p, q, keys = v['pfs'], json.dumps, ('version', 'block_size_bytes', 'block_count', 'mode_raw', 'backup_header_count', 'fs_ext')
        own = [o for o in v.get('ownership') or [] if o['path'] not in NOT_SAVE]
        out = ['{', '  "schema_version": %d,' % v.get('schema_version', 1), '  "platform": %s,' % q(v.get('platform') or 'PS5'),
               '  "title_id": %s,' % q(v['title_id']), '  "save_directory": %s,' % q(v['save_directory']),
               '  "save_format": %s,' % q(v.get('save_format') or 'ppr'), '  "encrypted_name": %s,' % q(image_name),
               '  "original_image_size_bytes": %d,' % v['original_image_size_bytes'], '  "pfs": {']
        out += ['    "%s": %d%s' % (k, p[k], ',' if k != keys[-1] else '') for k in keys] + ['  },', '  "ownership": [']
        out += ['    {"path": %s, "uid": %d, "gid": %d, "mode": %d}%s' % (q(o['path']), o['uid'], o['gid'], o['mode'], ',' if o is not own[-1] else '')
                for o in own] + ['  ]', '}']
        return ('\n'.join(out) + '\n').encode('utf-8')
    except (KeyError, TypeError, ValueError, AttributeError, IndexError):
        return None


def _bytes(path):
    try:
        with open(path, 'rb') as f:
            return f.read()
    except OSError:
        return None


def twin(folder, image_name, asav=None):
    """Make an unlocked folder of Velocity's complete for GarlicSaves too: chives.dat and chives.json, when they are missing
    and Velocity's own files are there. asav: the container just opened (else .velocity's TEMPLATE, kept by 2.1.21 and
    2.1.22). True when both are there now. Never raises."""
    folder = Path(folder)
    side = folder / SIDE_DIR
    try:
        inner = next((f.name for f in sorted(folder.iterdir()) if f.is_file() and _INNER.fullmatch(f.name)), None)
        if inner and not (folder / CHIVES_DAT).is_file():
            asav = asav or _bytes(side / TEMPLATE)
            if asav and asav[:4] == b'ASAV':
                (folder / CHIVES_DAT).write_bytes(slayer(inner, asav))
        if not (folder / CHIVES_JSON).is_file():
            for g in GEOMETRY:
                text = geometry_text(_bytes(side / g) or b'', image_name)
                if text:
                    (folder / CHIVES_JSON).write_bytes(text)
                    break
        return (folder / CHIVES_DAT).is_file() and (folder / CHIVES_JSON).is_file()
    except OSError:
        return False


def lock_kit(folder, image=None):
    """What Velocity needs to lock the save of the unlocked `folder`, whoever unlocked it: {'image', 'key', 'geometry',
    'template'}, or None when it cannot. image: the download's own copy of the locked save (sessions\\<..>\\orig), used
    without a key file (the worker takes the key out of the image itself); else .velocity's PS5IMAGE with its PS5KEY.
    The geometry must be this image's (its size)."""
    import xboxsave
    folder = Path(folder)
    side = folder / SIDE_DIR
    geo = None
    for f in (folder / CHIVES_JSON, side / 'vty.json', side / CHIVES_JSON):
        raw = _bytes(f)
        try:
            size = int(json.loads(raw)['original_image_size_bytes']) if raw else 0
        except (KeyError, TypeError, ValueError):
            size = 0
        if size > 0:
            geo = (raw, size)
            break
    if geo is None:
        return None
    pick = None
    for f, key in ((image, None), (side / 'PS5IMAGE', side / 'PS5KEY')):
        try:
            if f and os.path.getsize(f) == geo[1]:
                pick = (str(f), str(key) if key and os.path.isfile(key) else None)
                break
        except OSError:
            continue
    if pick is None:
        return None
    dat = _bytes(folder / CHIVES_DAT)
    return {'image': pick[0], 'key': pick[1], 'geometry': geo[0], 'template': (xboxsave.unwrap_slayer(dat) if dat else None) or _bytes(side / TEMPLATE)}
DERIVE_TIMEOUT = 170                                       # the transfer side waits 180 s for its key
JOB_TIMEOUT = 20 * 60                                      # one save job, its wait for a free worker included
POLL = 1.0                                                 # a save job's result, asked about once a second (as Velocity's app)
POLL_KEY = 0.4                                             # a transfer key: sooner, the PS5 waits
MAX_BYTES = 512 << 20                                      # Velocity's own limit for one file (its Desktop: MAX_BYTES)
MAX_FILES = 256                                            # its limit for the files of one save it locks
TREE_MAX_BYTES = 2 << 30                                   # an unlocked save, unpacked
TREE_MAX_FILES = 4096
AT_ONCE = 8                                                # save images unlocked at the same time (2.1.23: was 3; its limits
                                                           # are 600 jobs and 4000 requests a minute per address: docs/contract.md)
SEND_AT_ONCE = 2                                           # 2.1.23: files on their way to it at the same time: on a slow line the newest save is there first
CLOSED_FOR = 900                                           # 2.1.23: after a real job was refused (VelocityClosed), no save job for this many seconds
CLAIM_MAX = 240                                            # a worker has a job this long (its own limit is 120 s) and says nothing: another one gets it
SAVE_TRIES = 3                                             # workers asked for one save at most (many PS5s, some fail: 4 of 10 jobs on 2026-12-21)
RELOCK = ('Velocity cannot lock this save: the original save file from the PS5 is not on this PC any more. Download your saves '
          'again, make the changes, and prepare it again. Nothing was sent.')
# no room at Velocity right now (VelocityBusy), and the pauses before the same file is sent again (s; the last one from then on)
NO_ROOM = re.compile(r'(?:store|queue|storage) (?:is )?full|no space|too many|rate.?limit|slow down|\bbusy\b', re.I)
FULL_PAUSE = (20, 30, 45, 60)
# a worker's words for a file or a request no other worker would take either: never sent again
FOR_GOOD = re.compile(r'not a save (tree|image)|account_id must be|unsafe|too big|PARAM\.SFO (not found|parse failed)', re.I)


class VelocityError(GarlicError):
    pass


class VelocityFailed(VelocityError):
    """2.1.23: a worker took the job and could not do it, or never finished it: another worker may."""


class VelocityCancelled(VelocityError):
    """2.1.23: the user pressed Cancel: the jobs still waiting are cancelled at Velocity, none is started."""


class VelocityBusy(VelocityError):
    """2.1.23: Velocity has no room right now (its store for files is full, its queue is full, too many requests; seen live on
    2026-12-21: HTTP 400 "artifact store full" with 450 jobs waiting). The same file can be sent again in a moment."""


class VelocityClosed(VelocityError):
    """Velocity did not take a save file: on 2026-12-17 its API attached save files only for its own operators ("submit token
    required" when a file came first, "save file could not be attached" to a job made by an app). Transfer keys (no file)
    it makes for every app. app.py then lets GarlicSaves unlock and lock the saves, as before (saves_closed)."""


class _Body:
    """A file on its way to Velocity (2.1.23): sent in pieces, so Cancel ends it at once and the page can say how far it is."""
    def __init__(self, data, abort=None, tell=None):
        self.data, self.at, self.abort, self.tell = memoryview(data), 0, abort, tell

    def __len__(self):
        return len(self.data)

    def read(self, n=-1):
        if self.abort is not None and self.abort():
            raise VelocityCancelled('nobody waits for this Velocity job any more')
        b = bytes(self.data[self.at:self.at + (1 << 16)])
        self.at += len(b)
        if self.tell:
            self.tell(self.at, len(self.data))
        return b


def image_ok(image, original):
    """2.1.23: is `image` (bytes) a locked save made from the `original` one? The same size, and the same head and key block
    when the original has them. A result that fails this never reaches the PS5."""
    if len(image) < 0x1000 or image[:2] == b'PK' or len(image) != len(original):
        return False
    return original[0x800:0x808] != b'pfsSKKey' or image[0x800:0x808] == b'pfsSKKey' and image[:0x20] == original[:0x20]


def _artifact_name(name):
    n = re.sub(r'[^A-Za-z0-9._-]', '_', os.path.basename(str(name)))[:60].strip('.')      # 2.1.23: its limit is 60 (docs/contract.md; it was 120 here)
    return n or 'save.bin'


def account_hex(account):
    """The account id as Velocity takes it, or None. app.py has it as GarlicSaves takes it: the 8 bytes of param.sfo's
    ACCOUNT_ID in the file's order (app.sfo_fields '_account'). Velocity reads its 16 hex characters as a number and writes
    that little-endian (its worker's sfo.c decode_account_le), so it gets the same 8 bytes the other way round: the save
    then holds exactly the bytes it had (test_velocity F, and the round trip on a real save)."""
    a = str(account or '').strip().lower()
    if a.startswith('0x'):
        a = a[2:]
    return bytes.fromhex(a)[::-1].hex() if re.fullmatch(r'[0-9a-f]{16}', a) else None


def _safe_member(n):
    n = n.replace('\\', '/')
    parts = [p for p in n.split('/') if p not in ('', '.')]
    if n.startswith('/') or not parts or '..' in parts or any(':' in p for p in parts):
        return None
    return parts


class Velocity:
    def __init__(self, base=BASE, proxy=None):
        self.base = base.rstrip('/')
        self.proxy = proxy or None
        self.key = 'velocity'                    # no account, no key: need_key() never refuses
        self.server_down = False
        self.address = None                      # app.py: a function giving (PS5 address, host id) for a transfer key
        self._slots = threading.BoundedSemaphore(SEND_AT_ONCE)
        self.asav_keys = None                    # 2.1.21 app.py: a function giving the ASAV keys (xboxsave), fetched when needed
        self.key_log = None                      # app.py: keys.log, one line per transfer key
        self.unlock_log = None                   # app.py: unlocks.log, one line per save job
        self.note = None
        self.saves_closed = False                # True after Velocity refused a save file (VelocityClosed): app.py lets GarlicSaves do it
        self.saves_ok = False                    # True after Velocity unlocked a save: app.need_key lets a download go without GarlicSaves
        self._probe = None                       # (when, False) after Velocity refused a real save job (VelocityClosed)
        self._health = None                      # (when, answer) of the last health()
        self._handlers = [urllib.request.ProxyHandler({'http': self.proxy, 'https': self.proxy})] if self.proxy else []
        # 2.1.4: users' PCs said "certificate verify failed: certificate has expired" for api.vty.dev (2026-12-18) while its
        # chain is valid (Let's Encrypt YE2 -> Root YE -> ISRG Root X2 -> X1): an old Windows certificate list picks an expired
        # path. So the first way in checks with the list shipped in the program (certifi), the second with Windows' own;
        # the one that worked is kept. Both check certificates; none is ever turned off.
        # 2.1.17: the two ways are made at the first request (_opens), not here: app.py makes its Velocity when it is
        # imported, and certifi's list cost every start of the editor about 0.15 s (engine/test_start_light.py)
        self._ways = None
        self._ways_lock = threading.Lock()
        self._open = None                        # the way that worked last; None: the first of _opens

    @property
    def _opens(self):
        """The ways in: certifi's list first, then Windows' own (see __init__). Made once, at the first request."""
        ways = self._ways
        if ways is None:
            with self._ways_lock:
                if self._ways is None:
                    self._ways = self._make_ways()
                ways = self._ways
        return ways

    @_opens.setter
    def _opens(self, ways):                      # engine/test_vty_fallback.py D: stand-ins for the two ways
        self._ways = ways

    def _make_ways(self):
        ways = []
        try:
            import certifi
            ways.append(urllib.request.build_opener(*self._handlers, urllib.request.HTTPSHandler(
                context=ssl.create_default_context(cafile=certifi.where()))).open)
        except (ImportError, OSError, ssl.SSLError):
            pass
        ways.append(urllib.request.build_opener(*self._handlers).open)
        return ways

    # ---- HTTP ----------------------------------------------------------------------------------------------------------
    def _call(self, method, path, body=None, token=None, headers=None, timeout=30, binary=False, abort=None, tell=None, heads=None):
        """(HTTP status, bytes). A network error or a reply that never came: VelocityError. 2.1.23: abort() ends a file on its
        way (VelocityCancelled); tell(sent, all) while it goes out; heads: a dict that gets the answer's headers."""
        if OFFLINE and not self.base.startswith('http://127.0.0.1:'):
            raise VelocityError('Velocity could not be reached (offline). Check the internet connection and try again.')
        h = {'User-Agent': AGENT, 'Accept': 'application/json'}
        if token:
            h['Authorization'] = 'Bearer ' + token
        data = None
        if body is not None:
            if binary:
                data = body
                h['Content-Type'] = 'application/octet-stream'
                h['Content-Length'] = str(len(body))
            else:
                data = json.dumps(body, separators=(',', ':')).encode('utf-8')   # 2.1.21: compact; api.vty.dev refuses a save job with spaces ("save job request is invalid")
                h['Content-Type'] = 'application/json'
        h.update(headers or {})
        try:
            ways = self._opens
        except Exception as e:                  # noqa: BLE001 - no way in could be made (an SSL error): as no answer
            raise VelocityError('Velocity could not be reached (%s). Check the internet connection and try again.' % type(e).__name__)
        first = self._open if self._open is not None else ways[0]
        order, last = [first] + [o for o in ways if o is not first], None
        for i, opener in enumerate(order):
            req = urllib.request.Request(self.base + path, data=_Body(data, abort, tell) if binary else data, headers=h, method=method)
            try:
                with opener(req, timeout=timeout) as r:
                    self._open = opener
                    if heads is not None:
                        heads.update({k.lower(): v for k, v in r.headers.items()})
                    if abort is None:
                        return r.status, r.read()
                    parts = []
                    while True:
                        if abort():
                            raise VelocityCancelled('nobody waits for this Velocity job any more')
                        b = r.read(1 << 18)
                        if not b:
                            return r.status, b''.join(parts)
                        parts.append(b)
            except urllib.error.HTTPError as e:
                self._open = opener
                try:
                    return e.code, e.read()
                except OSError:
                    return e.code, b''
            except (urllib.error.URLError, OSError, ValueError) as e:
                last = e
                if isinstance(getattr(e, 'reason', None) or e, ssl.SSLCertVerificationError) and i + 1 < len(order):
                    continue                    # the other certificate list (see __init__)
                break
        raise VelocityError('Velocity could not be reached (%s). Check the internet connection and try again.'
                            % (getattr(last, 'reason', None) or type(last).__name__))

    @staticmethod
    def _json(raw):
        try:
            v = json.loads(raw.decode('utf-8'))
        except (UnicodeDecodeError, ValueError):
            return None
        return v if isinstance(v, dict) else None

    @staticmethod
    def _said(v, fallback):
        """Velocity's own words for a refusal or a failed job (its error.message, error.detail), short."""
        e = (v or {}).get('error') if isinstance(v, dict) else None
        e = e if isinstance(e, dict) else (v if isinstance(v, dict) else {})
        msg = ' '.join(str(e.get(k) or '') for k in ('message', 'detail')).strip()
        return (msg or fallback)[:300]

    def reachable(self):
        """True when Velocity's API answers at all (any HTTP status; its /v1/status says 404 in JSON)."""
        try:
            self._call('GET', '/v1/status', timeout=15)
            self.server_down = False
            return True
        except VelocityError:
            return False

    def need_key(self):
        """Velocity has no accounts: nothing to refuse."""
        return None

    def health(self, max_age=15):
        """2.1.23: how busy Velocity is, from its public health page (GET /v1/health: no job, no file): {'queued', 'claimed'},
        or None when it did not answer. Kept max_age s. Never raises."""
        now = time.monotonic()
        if self._health is not None and now - self._health[0] < max_age:
            return self._health[1]
        got = None
        try:
            code, raw = self._call('GET', '/v1/health', timeout=10)
            v = self._json(raw) or {}
            q = v.get('queue')
            if 200 <= code < 300 and v.get('ok') is True and isinstance(q, dict):
                got = {k: int(q.get(k) or 0) for k in ('queued', 'claimed')}
        except (VelocityError, TypeError, ValueError):
            got = None
        self._health = (now, got)
        return got

    def saves_open(self):
        """Whether Velocity takes save files from apps, as far as this PC knows. Asked with no request: True, until Velocity
        refuses a real save job for good (VelocityClosed: "submit token required", as on 2026-12-17; the job is refused before
        any file goes out), then False for CLOSED_FOR s.
        2.1.23: up to 2.1.22 this made an empty job and cancelled it, at every start and every hour, on every PC: most of the
        5,000 jobs Velocity lists were such cancelled ones (2026-12-21), and one network hiccup meant "closed" for an hour, so
        users without a GarlicSaves key were asked for one."""
        return self._probe is None or self._probe[1] or time.monotonic() - self._probe[0] >= CLOSED_FOR

    def _refused(self, code, said):
        """Velocity refused a save job or a save file for good: no save job for CLOSED_FOR s. The error to raise."""
        self.saves_closed, self.saves_ok = True, False
        self._probe = (time.monotonic(), False)
        return VelocityClosed('Velocity does not take save files from apps (%s: %s)' % (code, said))

    # ---- one job -------------------------------------------------------------------------------------------------------
    def _submit(self, body):
        """POST /v1/jobs -> (job id, read token). Tried 3 times (a refusal of the moment, a network blip)."""
        why = 'Velocity did not take the job.'
        for attempt in range(3):
            if attempt:
                time.sleep(1.5 * attempt * min(1.0, POLL))
            try:
                code, raw = self._call('POST', '/v1/jobs', body, timeout=30)
            except VelocityError as e:
                why = str(e)
                continue
            v = self._json(raw)
            if 200 <= code < 300 and v and v.get('job_id') and v.get('read_token'):
                return str(v['job_id']), str(v['read_token'])
            why = 'Velocity did not take the job (%s): %s' % (code, self._said(v, 'no reason given'))
            if code == 429:
                why = 'Velocity is busy (too many requests just now). Wait a few minutes, then try again.'
            if code in (401, 403) and body.get('operation') != 'pairing-keys' \
                    and re.search(r'submit token|token required|not allowed', why, re.I):
                raise self._refused(code, self._said(v, 'no reason given'))      # 2.1.21: said at the job, no file sent
            if code not in (429, 500, 502, 503, 504):
                break
        if NO_ROOM.search(why):
            raise VelocityBusy(why)
        raise VelocityError(why)

    def _cancel(self, jid, token):
        try:
            self._call('POST', '/v1/jobs/%s/cancel' % jid, {}, token=token, timeout=10)
        except VelocityError:
            pass

    def _upload(self, jid, token, name, data, abort=None, tell=None):
        try:
            code, raw = self._call('POST', '/v1/artifacts', data, token=token, binary=True, timeout=max(60, 60 + len(data) // (100 << 10)),
                                   headers={'X-Velocity-Job': jid, 'X-Velocity-Name': _artifact_name(name),
                                            'X-Velocity-Sha256': hashlib.sha256(data).hexdigest()}, abort=abort, tell=tell)
        except VelocityError:
            self._cancel(jid, token)                 # 2.1.23: cut on the way (or Cancel): nobody will send the rest of this job
            raise
        if not 200 <= code < 300:
            self._cancel(jid, token)
            said = self._said(self._json(raw), 'no reason given')
            if code in (401, 403) and re.search(r'submit token|token required|not allowed', said, re.I):
                raise self._refused(code, said)
            if code in (429, 503, 507) or NO_ROOM.search(said):
                raise VelocityBusy('Velocity has no room right now (%s: %s)' % (code, said))
            raise VelocityError('Velocity did not take the file (%s): %s' % (code, said))     # 2.1.23: a 400 is this file or this moment, never "closed for an hour"

    def _result(self, jid, token, end, step=None, abort=None, on_phase=None):
        """The job's result object once it is completed; VelocityError when it failed, was cancelled, or `end` came
        (then it is cancelled: nobody waits for it any more). Requests that go wrong on the way are asked again."""
        misses, phase, since = 0, None, time.monotonic()
        while True:
            if abort is not None and abort():
                self._cancel(jid, token)
                raise VelocityCancelled('nobody waits for this Velocity job any more')
            if time.monotonic() >= (end() if callable(end) else end):
                self._cancel(jid, token)
                raise VelocityError('Velocity did not finish the job in time (no free worker, or it is slow). Try again later.')
            try:
                code, raw = self._call('GET', '/v1/jobs/%s/result' % jid, token=token, timeout=20)
            except VelocityError:
                code, raw = 0, b''
            v = self._json(raw) if 200 <= code < 300 else None
            if v is None:
                misses += 1
                if misses >= (6 if code in (401, 404, 410) else 30):     # it does not know the job any more, or about half a minute of no good answer
                    self._cancel(jid, token)
                    raise VelocityFailed('Velocity stopped answering about the job (%s).' % (code or 'no reply'))
            else:
                misses = 0
                state = str(v.get('state') or '')
                res = v.get('result') if isinstance(v.get('result'), dict) else v
                if state == 'completed':
                    return res
                if state in ('failed', 'cancelled'):
                    raise VelocityFailed('Velocity could not do it: %s' % self._said(res, 'the worker gave no reason'))
                now = {'queued': 'queued', 'holding': 'queued', 'claimed': 'work', 'running': 'work',
                       'validating': 'work'}.get(state, state)
                if now != phase:
                    since = time.monotonic()
                    if on_phase:
                        on_phase(now)
                elif now == 'work' and time.monotonic() - since > CLAIM_MAX:      # 2.1.23: that worker is gone or stuck
                    self._cancel(jid, token)
                    raise VelocityFailed('a Velocity worker took the job and did not finish it')
                phase = now
            time.sleep(POLL if step is None else step)

    def _output(self, jid, token, res, name, abort=None):
        """One output of a finished job. 2.1.23: checked when Velocity says its size or its sha256 (a file cut on the way is
        fetched again, never used)."""
        outs = [o for o in (res.get('outputs') or []) if isinstance(o, dict)]
        ids = [o.get('id') for o in outs]
        said = next((o for o in outs if o.get('id') == name), {})
        plain = 'directory' not in str(said.get('media_type') or '')     # a folder comes as a zip: its own size and sum are not the zip's
        if ids and name not in ids:
            raise VelocityError('Velocity sent back no %s (it sent: %s)' % (name, ', '.join(map(str, ids))[:120] or 'nothing'))
        last = None
        for attempt in range(3):
            if attempt:
                time.sleep(POLL)
            heads = {}
            try:
                code, raw = self._call('GET', '/v1/jobs/%s/outputs/%s' % (jid, name), token=token, timeout=300, heads=heads, abort=abort)
            except VelocityCancelled:
                raise
            except VelocityError as e:
                last = str(e)
                continue
            if 200 <= code < 300 and raw:
                sums = [s for s in (heads.get('x-velocity-sha256'), said.get('sha256') if plain and said.get('media_type') else None) if s]
                size = said.get('size_bytes') if plain and said.get('media_type') else None
                if (size is not None and size != len(raw)) or any(str(s).lower() != hashlib.sha256(raw).hexdigest() for s in sums):
                    last = 'it came broken'
                    continue
                return raw
            last = 'HTTP %s' % code
        raise VelocityFailed('Velocity\'s %s did not download (%s)' % (name, last))

    def _send(self, jid, token, name, data, abort, step):
        """The file of a job goes out when it is its turn (SEND_AT_ONCE)."""
        while not self._slots.acquire(timeout=0.2):
            if abort is not None and abort():
                self._cancel(jid, token)
                raise VelocityCancelled('nobody waits for this Velocity job any more')
        try:
            self._upload(jid, token, name, data, abort=abort, tell=lambda a, b: step('send', sent=a, all=b))
        finally:
            self._slots.release()

    def _job(self, op, name, data, options=None, on_status=None, timeout=JOB_TIMEOUT, abort=None, on_step=None, end=None):
        """One save job: made, its file sent, waited for -> (job id, read token, result). on_step(step, ...), for the page
        (2.1.23): 'send' (sent, all), 'full' (wait: no room, sent again after so many seconds), 'queue', 'work', 'get'.
        end: until when (time.monotonic(), or a function giving it), instead of `timeout` s after the file is there."""
        if len(data) > MAX_BYTES:
            raise VelocityError('the file is bigger than Velocity takes (%d MB)' % (MAX_BYTES >> 20))
        body = {'platform': 'ps5', 'operation': op, 'inputs': [{'id': 'save', 'artifact_id': 'pending'}]}
        if options:
            body['options'] = options
        say, step = on_status or (lambda m: None), on_step or (lambda s, **k: None)
        if abort is not None and abort():
            raise VelocityCancelled('nobody waits for this Velocity job any more')
        say('sending to Velocity')
        step('send', sent=0, all=len(data))
        until = end if callable(end) else (lambda: end) if end is not None else None
        limit, n = until or (lambda t=time.monotonic() + timeout: t), 0
        while True:
            try:
                jid, token = self._submit(body)
                self._send(jid, token, name, data, abort, step)
                break
            except VelocityBusy as e:                        # no room: the same save again after a pause, while there is time
                wait = FULL_PAUSE[min(n, len(FULL_PAUSE) - 1)]
                n += 1
                if time.monotonic() + wait + 5 > limit():
                    raise
                say('%s: sent again in %d s' % (str(e)[:120], wait))
                step('full', wait=wait)
                over = time.monotonic() + wait
                while time.monotonic() < over:
                    if abort is not None and abort():
                        raise VelocityCancelled('nobody waits for this Velocity job any more')
                    time.sleep(min(0.2, max(0.0, over - time.monotonic())))
        words = {'queued': 'waiting for a free Velocity worker', 'work': 'a Velocity worker is on it'}

        def phase(p):
            say(words.get(p, 'Velocity: ' + p))
            step({'queued': 'queue'}.get(p, 'work'))
        res = self._result(jid, token, until or time.monotonic() + timeout, abort=abort, on_phase=phase)
        say('getting the result from Velocity')
        step('get')
        return jid, token, res

    def _line(self, text):
        if self.unlock_log:
            try:
                self.unlock_log('velocity: ' + text)
            except Exception:
                pass

    # ---- the PS5 transfer key ------------------------------------------------------------------------------------------
    def derive(self, client_hex, server_hex, timeout=None, abort=None):
        """The PS5 transfer key for one connection (as garlic.Garlic.derive): 40 bytes, or a VelocityError within
        `timeout` s. abort(): True when the transfer side hung up; then the job is cancelled at once."""
        if not (re.fullmatch(r'[0-9a-fA-F]{32}', client_hex or '') and re.fullmatch(r'[0-9a-fA-F]{32}', server_hex or '')):
            raise VelocityError('a handshake value is not 16 bytes')
        t0 = time.monotonic()
        end = t0 + (DERIVE_TIMEOUT if timeout is None else timeout)
        body = {'platform': 'ps5', 'operation': 'pairing-keys', 'client_value': client_hex.lower(), 'server_value': server_hex.lower()}
        try:
            addr, host = (self.address() if callable(self.address) else None) or (None, None)
        except Exception:
            addr, host = None, None
        if addr:
            body['address'] = str(addr)
        if host:
            body['host_id'] = str(host)
        how = 'failed'
        try:
            jid, token = self._submit(body)
            res = self._result(jid, token, end, step=POLL_KEY, abort=abort)
            keys = str(res.get('keys') or '')
            try:
                key = bytes.fromhex(keys)
            except ValueError:
                key = b''
            if len(key) != 40:
                raise VelocityError('Velocity\'s transfer key is not 40 bytes')
            how = 'ok'
            return key
        except VelocityError as e:
            how = 'failed: %s' % str(e)[:160]
            raise
        finally:
            if self.key_log:
                try:
                    self.key_log('velocity: key %s in %.1fs' % (how, time.monotonic() - t0))
                except Exception:
                    pass

    # ---- unlock ----------------------------------------------------------------------------------------------------------
    def _unpack(self, raw, folder):
        """The save-tree zip into `folder`: the save's files there, the sidecars in folder/.velocity. VelocityError for an
        archive that is not a zip, too big, or with a path that would leave the folder."""
        tmp = folder.parent / (folder.name + '.vpart')
        shutil.rmtree(tmp, ignore_errors=True)
        zpath = folder.parent / (folder.name + '.vzip')
        try:
            if raw[:4] != b'PK\x03\x04':
                raise VelocityError('Velocity sent back no unlocked files')
            folder.parent.mkdir(parents=True, exist_ok=True)
            zpath.write_bytes(raw)
            with zipfile.ZipFile(zpath) as zf:
                infos = [i for i in zf.infolist() if not i.is_dir()]
                if not infos or len(infos) > TREE_MAX_FILES or sum(i.file_size for i in infos) > TREE_MAX_BYTES:
                    raise VelocityError('Velocity sent back an unlocked save that is empty or too big')
                for i in infos:
                    parts = _safe_member(i.filename)
                    if not parts:
                        raise VelocityError('Velocity sent back an unsafe archive')
                    dst = tmp.joinpath(*parts)
                    dst.parent.mkdir(parents=True, exist_ok=True)
                    with zf.open(i) as src, open(dst, 'wb') as out:
                        shutil.copyfileobj(src, out)
            root = tmp
            if not (root / 'sce_sys').is_dir():                         # one folder around the save: its own folder is the save
                subs = [p for p in root.iterdir() if p.is_dir()]
                if len(subs) == 1 and (subs[0] / 'sce_sys').is_dir():
                    root = subs[0]
            if not (root / 'sce_sys' / 'param.sfo').is_file():
                raise VelocityError('Velocity sent back no unlocked save (no sce_sys/param.sfo)')
            side = root / SIDE_DIR
            for n in SIDECARS:
                if (root / n).is_file():
                    side.mkdir(exist_ok=True)
                    os.replace(root / n, side / n)
            try:
                (root / 'PARAM.SFO').unlink()                       # 2.1.23: the worker's second copy of sce_sys/param.sfo: no file of the
            except OSError:                                         # save, and a later lock put it (with the old name) into the save
                pass
            move_dir(root, folder)
        except (zipfile.BadZipFile, RuntimeError) as e:
            raise VelocityError('Velocity\'s unlocked files could not be unpacked (%s)' % type(e).__name__)
        except OSError as e:                                        # not Velocity's fault: this PC (a full disk, an antivirus)
            raise VelocityError('%s (%s)' % (NOT_WRITTEN, type(e).__name__))
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
            try:
                zpath.unlink()
            except OSError:
                pass

    def _decrypt_one(self, path, out_dir, on_status, abort=None, end=None, on_step=None):
        """Unlock one save image. 2.1.23: a worker that fails (some of Velocity's PS5s do) is followed by another one,
        SAVE_TRIES in all, while there is time (end, a time.monotonic() value) and nobody cancelled."""
        name = os.path.basename(str(path))
        t0 = time.monotonic()
        until = end if callable(end) else (lambda t=t0 + JOB_TIMEOUT if end is None else end: t)
        with open(path, 'rb') as f:
            data = f.read()
        try:
            for n in range(1, SAVE_TRIES + 1):
                try:
                    jid, token, res = self._job('decrypt', name, data, on_status=on_status, abort=abort, on_step=on_step, end=until)
                    raw = self._output(jid, token, res, 'save-tree', abort=abort)
                    folder = Path(out_dir) / name
                    self._unpack(raw, folder)
                    self._open_inner(folder)
                    break
                except VelocityFailed as e:
                    if n == SAVE_TRIES or FOR_GOOD.search(str(e)) or time.monotonic() > until() - 20:
                        raise
                    if on_status:
                        on_status('%s: asking another Velocity worker (%d of %d)' % (str(e)[:120], n + 1, SAVE_TRIES))
            self.saves_ok, self.saves_closed, self._probe = True, False, None
            self._line('unlock ok, %.1f MB, %.0fs' % (len(data) / 1e6, time.monotonic() - t0))
            return str(folder)
        except VelocityError as e:
            self._line('unlock %s after %.0fs: %s' % ('stopped' if isinstance(e, VelocityCancelled) else 'failed', time.monotonic() - t0, str(e)[:160]))
            raise

    def decrypt_many(self, image_paths, out_dir, on_status=None, on_log=None, abort=None):
        """Unlock save images (as garlic.Garlic.decrypt_many): {file name: unlocked folder} for those that came back.
        One Velocity job per image, AT_ONCE at a time. With one image its failure is raised; with several, the ones that
        failed are left out (app.py tries those again on their own), and when none came back the first failure is raised."""
        os.makedirs(out_dir, exist_ok=True)
        paths = [str(p) for p in image_paths]
        say = on_status or (lambda m: None)
        lock = threading.Lock()

        def one(p):
            n = os.path.basename(p)
            def status(m):
                with lock:
                    say('%s: %s' % (n, m) if len(paths) > 1 else m)
            if abort is not None and abort():        # 2.1.23: Cancel pressed: no new job starts
                raise VelocityCancelled('cancelled')
            return n, self._decrypt_one(p, out_dir, status, abort=abort)

        if len(paths) == 1:
            n, folder = one(paths[0])
            return {n: folder}
        out, errors = {}, []
        tell = on_log or (lambda m: None)
        with ThreadPoolExecutor(max_workers=min(AT_ONCE, len(paths))) as pool:
            for fut in as_completed([pool.submit(one, p) for p in paths]):    # 2.1.23: each one as it comes back
                try:
                    n, folder = fut.result()
                    out[n] = folder
                except VelocityError as e:
                    errors.append(e)
                    say('one save did not come back: %s' % str(e)[:160])
                tell('Unlocked %d of %d (%d/%d)' % (len(out) + len(errors), len(paths), len(out) + len(errors), len(paths)))   # app.py: the % bar
        if abort is not None and abort():            # 2.1.23: Cancel pressed: said as a cancel, never as a failure
            raise VelocityCancelled('cancelled')
        if not out and errors:
            closed = [e for e in errors if isinstance(e, VelocityClosed)]
            raise (closed or errors)[0]
        return out

    # ---- lock ------------------------------------------------------------------------------------------------------------
    def _keys(self):
        try:
            keys = self.asav_keys() if callable(self.asav_keys) else None
        except Exception as e:                    # app.Fail (no network for the key list), OSError, ...
            raise VelocityError('the ASAV key list could not be had (%s)' % (getattr(e, 'detail', None) or e))
        if keys is None:
            raise VelocityError('no ASAV key list on this PC')
        return keys

    def _open_inner(self, folder):
        """2.1.21: Velocity's worker gives the save file as the game keeps it, in its ASAV container; GarlicSaves gives the
        JSAV inside it, which the editor reads. So the ASAV is opened here (xboxsave.decode, every check of the format) and the
        JSAV takes its place. 2.1.23: the container stays beside it as GarlicSaves keeps it (twin: chives.dat, chives.json),
        so from here on the folder is the same whoever unlocked the save. A file that is no ASAV is left as it is. Checked on
        real saves: the JSAV, chives.dat and chives.json are GarlicSaves' byte for byte (2026-12-20 and 12-21)."""
        import xboxsave
        for f in list(folder.iterdir()):
            if not (f.is_file() and _INNER.fullmatch(f.name)):
                continue
            raw = f.read_bytes()
            if raw[:4] != b'ASAV':
                continue
            try:
                jsav, _ = xboxsave.decode(raw, self._keys())
            except xboxsave.XboxSaveError as e:
                raise VelocityError('the save inside could not be opened (%s)' % getattr(e, 'code', e))
            (folder / CHIVES_DAT).write_bytes(slayer(f.name, raw))
            twin(folder, folder.name, raw)
            f.write_bytes(jsav)

    def _seal_inner(self, name, data, template):
        """The save file as Velocity locks it: a JSAV sealed in its own ASAV container again (xboxsave.encode with the
        container it came in; encode reads its result back), else the bytes as they are. 2.1.23: the Autosave's file is
        always 2 MiB (the game's own rule: the container, then the old bytes), and a JSAV with no container is refused: the
        game reads no bare one."""
        if not (_INNER.fullmatch(name) and data[:4] == b'JSAV'):
            return data
        import xboxsave
        if not template:
            raise VelocityError(RELOCK)
        try:
            out = xboxsave.encode(data, template, self._keys())
            if name == 'memory.dat':
                out = xboxsave.to_ps5_autosave_file(out, old=template)
            return out
        except xboxsave.XboxSaveError as e:
            raise VelocityError('the edited save could not be sealed again (%s)' % getattr(e, 'code', e))

    def _pack(self, workspace_zip, kit, dest, names=(CHIVES_JSON,)):
        """The stored zip Velocity locks: the save's own files without their top folder (never a .velocity folder or a file of
        the services, NOT_SAVE), and at its root what the worker needs (kit: lock_kit), the geometry under `names`."""
        got = set()
        with zipfile.ZipFile(workspace_zip) as src, zipfile.ZipFile(dest, 'w', zipfile.ZIP_STORED) as out:
            def put(n, body):
                out.writestr(zipfile.ZipInfo(n, date_time=(2026, 1, 1, 0, 0, 0)), body)
                got.add(n)
            infos = [i for i in src.infolist() if not i.is_dir()]
            tops = {(_safe_member(i.filename) or [''])[0] for i in infos}
            strip = len(tops) == 1 and all(len(_safe_member(i.filename) or []) > 1 for i in infos)
            for i in infos:
                parts = _safe_member(i.filename)
                if not parts:
                    raise VelocityError('the prepared save has an unsafe path')
                if strip:
                    parts = parts[1:]
                if parts[0] == SIDE_DIR or (len(parts) == 1 and parts[0] in NOT_SAVE):
                    continue
                n = '/'.join(parts)
                body = src.read(i)
                put(n, self._seal_inner(n, body, kit['template']) if len(parts) == 1 else body)
            put('PS5IMAGE', _bytes(kit['image']) or b'')
            if kit['key']:
                put('PS5KEY', _bytes(kit['key']) or b'')
            for n in names:
                put(n, kit['geometry'])
        if len(got) > MAX_FILES:
            raise VelocityError('the save has more files than Velocity locks (%d)' % MAX_FILES)
        return got

    def encrypt(self, workspace_zip, account_id_hex, out_path, on_status=None, sidecars=None, folder=None, image=None, abort=None,
                end=None, on_step=None):
        """Lock the edited save for one account into the save image out_path (as garlic.Garlic.encrypt). folder: the save's
        unlocked folder (sidecars: its .velocity folder, the old way to name it); image: the download's own copy of the locked
        save. Whoever unlocked it, Velocity can lock it when lock_kit finds what it needs; else nothing is sent (RELOCK).
        2.1.23: a worker that asks for the geometry gets it under both names (GEO_ASKED: a user's Prepare failed on
        2026-12-20, "PS5 encrypt needs saved image geometry", because an older worker got a newer worker's file); a worker that
        fails is followed by another one, SAVE_TRIES in all; the result is checked against the original (image_ok) and only
        then takes its place."""
        acc = account_hex(account_id_hex)
        if not acc:
            raise VelocityError('the account id is not 16 hex characters')
        folder = folder if folder is not None else Path(sidecars).parent if sidecars else None
        kit = lock_kit(folder, image) if folder is not None else None
        if not kit:
            raise VelocityError(RELOCK)
        t0 = time.monotonic()
        until = end if callable(end) else (lambda t=t0 + JOB_TIMEOUT if end is None else end: t)
        pack, tmp, names, n = str(out_path) + '.vstore.zip', str(out_path) + '.vnew', (CHIVES_JSON,), 0
        try:
            while True:
                n += 1
                self._pack(workspace_zip, kit, pack, names)
                with open(pack, 'rb') as f:
                    data = f.read()
                try:
                    jid, token, res = self._job('encrypt', 'save.zip', data, options={'account_id': acc}, on_status=on_status, abort=abort,
                                                on_step=on_step, end=until)
                    locked = self._output(jid, token, res, 'save-image', abort=abort)
                    if not image_ok(locked, _bytes(kit['image']) or b''):
                        raise VelocityFailed('Velocity\'s locked save is not a save image')
                    break
                except VelocityFailed as e:
                    asked = GEO_ASKED.search(str(e)) and len(names) == 1
                    if asked:
                        names, n = (CHIVES_JSON, 'vty.json'), n - 1      # no try of its own: the same save, said in both ways
                    elif n >= SAVE_TRIES or FOR_GOOD.search(str(e)):
                        raise
                    if time.monotonic() > until() - 20:
                        raise
                    if on_status:
                        on_status('that worker reads the save\'s details under another name: sending both' if asked else
                                  '%s: asking another Velocity worker (%d of %d)' % (str(e)[:120], n + 1, SAVE_TRIES))
            with open(tmp, 'wb') as f:
                f.write(locked)
            os.replace(tmp, out_path)
            self.saves_ok, self.saves_closed, self._probe = True, False, None
            self._line('lock ok, %.1f MB, %.0fs' % (len(locked) / 1e6, time.monotonic() - t0))
            return out_path
        except VelocityError as e:
            self._line('lock %s after %.0fs: %s' % ('stopped' if isinstance(e, VelocityCancelled) else 'failed', time.monotonic() - t0, str(e)[:160]))
            raise
        except (zipfile.BadZipFile, OSError) as e:
            raise VelocityError('the prepared save could not be packed for Velocity (%s)' % type(e).__name__)
        finally:
            for f in (pack, tmp):
                try:
                    os.remove(f)
                except OSError:
                    pass
