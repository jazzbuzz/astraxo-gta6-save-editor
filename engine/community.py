# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
"""Community saves (Trial, 2026-12-05). The owner: "every user can share and every user can pick up saves", no review,
"they can easily take a save and transfer it to their PS5 with a couple of clicks".

How it talks to the Astra XO server: the editor never holds the Astra XO sign-in. Astra XO's bridge (axo_limits' loopback
bridge, loader 1.6.42+) answers POST /community/pass with a 30-minute pass that works for /api/community/* only, and the
server address (`api`). With that pass the editor lists, gets and shares saves itself, so big files never go through the
bridge. A pass is asked again a minute before it ends, or when the server says it is no longer good.

What is shared: ONLY the game file (SARCnnnn / memory.dat, a JSAV document). Never sce_sys (param.sfo holds the PS5
account id, keystone the console's key) and never a name: checked on the owner's saves (2026-12-05), the game file has
no PSN name, no account id and no readable text at all, only number codes. Photos are made small in the page (canvas ->
WebP, which drops EXIF / GPS); here they are only checked (WebP, 512 KB at most, 4 at most).

Getting a save: download -> sha256 and size as the list said -> a GTA VI story save (money.scan) -> written to Save Swap's
folder library (app.SWAP_LIB / community-<id>) -> the usual Save Swap into the user's own slot, so their sce_sys and
account stay, and Restore original works as for every swap. Upload then goes as after any edit (save limits apply).

2026-12-06 (the owner: "Yes, add it", "Instant"): the free GTA app from GitHub has no Astra XO loader and no bridge. There
the user signs in when they open Community saves: signin() sends the username and password to the server's
/api/community/signin (an Astra XO account, or create=True for a new Community-only account) and gets the same 30-minute
pass. The username and password stay in this program's memory only, to ask a new pass when one ends; nothing is written
to disk and Sign out (or closing the editor) forgets them. No computer id or any other data is sent.

0.7.7b (the owner: "this should save! why i have to put it every time i open the tool"): on Windows the sign-in is
remembered in REMEMBER_FILE (app.py sets it), locked with Windows' own DPAPI for this Windows user only (the password is
never on disk as text). The next start shows the name at once and asks a new pass with it only when Community is used.
Sign out, or a password the server no longer takes, deletes the file. Elsewhere (Mac, tests) nothing is remembered.
"""
import hashlib, json, re, secrets, threading, time, urllib.error, urllib.parse, urllib.request
from pathlib import Path

try:
    import axo_limits                    # the Astra XO builds: their loopback bridge gives the pass
except ImportError:
    axo_limits = None                    # the free edition (no Astra XO loader): signin() instead

CID_RE = re.compile(r'[0-9a-f]{12}')
PASS_RE = re.compile(r'cp1\.\d{1,12}\.\d{10,12}\.[0-9a-f]{64}')
API_RE = re.compile(r'https?://[^\s/?#]+', re.I)
SAVE_MIN, SAVE_MAX = 64 * 1024, 12 * 1024 * 1024
PHOTO_MAX, PHOTOS = 512 * 1024, 4
TIMEOUT = 60
UA = 'AstraXO-GTA6-Editor'
SERVER = 'https://astraxo-api.ah-mhanna1987.workers.dev'     # the Astra XO server (the free edition's sign-in)
NAME_RE = re.compile(r'[a-z0-9][a-z0-9_.-]{2,19}', re.I)    # as the server's USERNAME_RE
SORTS = ('new', 'top', 'best', 'mine')
VOTES = ('up', 'down', 'none')
COMMENT_MAX = 500

# server / bridge answers -> the editor's error codes (the page explains each one)
CODES = {'PS5_OFF': 'saves_off', 'NOT_READY': 'comm_not_ready', 'BANNED': 'comm_banned', 'EXPIRED': 'comm_expired',
         'TOO_MANY_SHARES': 'comm_too_many_shares', 'TOO_MANY_GETS': 'comm_too_many_gets', 'ALREADY_SHARED': 'comm_already',
         'NO_SAVE': 'comm_gone', 'BAD_TITLE': 'comm_bad_title', 'BAD_PHOTO': 'comm_bad_photo', 'BAD_FILE': 'comm_bad_file',
         'TOO_BIG': 'comm_bad_file', 'NOT_YOURS': 'comm_not_yours', 'OWN_SAVE': 'comm_own', 'FORBIDDEN': 'comm_not_yours',
         'signin': 'saves_signin', 'NO_TOKEN': 'saves_signin', 'BAD_TOKEN': 'saves_signin', 'KICKED': 'saves_signin',
         'OFFLINE': 'comm_offline', 'LOADER_ONLY': 'comm_old_loader', 'BAD_COMMENT': 'comm_bad_comment',
         'TOO_MANY_COMMENTS': 'comm_too_many_comments', 'NO_COMMENT': 'comm_comment_gone',
         # the free edition's sign-in (/api/community/signin)
         'MISSING': 'comm_login_missing', 'BAD_LOGIN': 'comm_login_bad', 'TOO_MANY_LOGINS': 'comm_login_wait',
         'BAD_NAME': 'comm_login_name', 'BAD_PASSWORD': 'comm_login_password', 'TAKEN': 'comm_login_taken',
         'TOO_MANY_ACCOUNTS': 'comm_login_many',
         # Share with Friends (/api/community/friend/*)
         'NO_CODE': 'friend_no_code', 'TOO_MANY_TRIES': 'friend_too_many_tries'}
PASS_AGAIN = ('NO_PASS', 'BAD_PASS', 'PASS_EXPIRED')


class CommError(Exception):
    def __init__(self, code, detail='', extra=None):
        super().__init__(code)
        self.code, self.detail, self.extra = code, str(detail)[:300], extra or {}


_PASS = {'pass': None, 'exp': 0, 'api': None, 'me': None}
_LOGIN = {'username': None, 'password': None}     # the free edition only: in memory, never on disk
_LOCK = threading.Lock()
REMEMBER_FILE = None                              # 0.7.7b: app.py sets it on Windows; None = remember nothing
_ENTROPY = b'AstraXO-GTA6-community-login-v1'
_LOADED = {'done': False}


def _dpapi(data, protect):
    """Windows DPAPI for this Windows user (CryptProtectData / CryptUnprotectData), or None if it fails."""
    import ctypes
    from ctypes import wintypes

    class BLOB(ctypes.Structure):
        _fields_ = [('cbData', wintypes.DWORD), ('pbData', ctypes.POINTER(ctypes.c_char))]
    crypt, kernel = ctypes.windll.crypt32, ctypes.windll.kernel32
    src = ctypes.create_string_buffer(data, len(data))
    ent = ctypes.create_string_buffer(_ENTROPY, len(_ENTROPY))
    bin_, bent, bout = BLOB(len(data), src), BLOB(len(_ENTROPY), ent), BLOB()
    fn = crypt.CryptProtectData if protect else crypt.CryptUnprotectData
    ok = fn(ctypes.byref(bin_), None, ctypes.byref(bent), None, None, 0x1, ctypes.byref(bout))   # 0x1: never show a prompt
    if not ok:
        return None
    try:
        return ctypes.string_at(bout.pbData, bout.cbData)
    finally:
        kernel.LocalFree(bout.pbData)


def _remember(username, password, name):
    f = REMEMBER_FILE
    if not f:
        return
    try:
        blob = _dpapi(json.dumps({'u': username, 'p': password, 'n': name}).encode('utf-8'), True)
        if blob:
            Path(f).parent.mkdir(parents=True, exist_ok=True)
            tmp = Path(str(f) + '.tmp')
            tmp.write_bytes(blob)
            tmp.replace(f)
    except (OSError, AttributeError, ValueError):
        pass


def _forget_saved():
    f = REMEMBER_FILE
    if f:
        try:
            Path(f).unlink()
        except OSError:
            pass


def _load_saved():
    """Once per run: the remembered sign-in (if any) into _LOGIN; the name is shown until a pass is asked. Holds _LOCK."""
    if _LOADED['done'] or _LOGIN['username'] or not REMEMBER_FILE:
        return
    _LOADED['done'] = True
    try:
        raw = _dpapi(Path(REMEMBER_FILE).read_bytes(), False)
        j = json.loads(raw.decode('utf-8')) if raw else None
    except (OSError, AttributeError, ValueError, UnicodeDecodeError):
        j = None
    if isinstance(j, dict) and isinstance(j.get('u'), str) and j['u'] and isinstance(j.get('p'), str) and j['p']:
        _LOGIN.update(username=j['u'], password=j['p'], name=str(j.get('n') or j['u'])[:40])


def reset():
    """Forget the pass and the free edition's sign-in (tests; Sign out)."""
    with _LOCK:
        _PASS.update(**{'pass': None, 'exp': 0, 'api': None, 'me': None})
        _LOGIN.update(username=None, password=None)
        _LOGIN.pop('name', None)
        _LOADED['done'] = False


def uses_bridge():
    """True when Astra XO's loader gives the pass; False in the free edition, where the user signs in here."""
    return axo_limits is not None


def signed_in():
    """The free edition: the name signed in now, or None."""
    with _LOCK:
        _load_saved()
        if _LOGIN['username'] and _PASS['me']:
            return _PASS['me']['name']
        return _LOGIN.get('name') if _LOGIN['username'] else None      # 0.7.7b: remembered from the last run


def _server_signin(username, password, create=False):
    body = json.dumps({'username': username, 'password': password, 'create': bool(create)}).encode('utf-8')
    req = urllib.request.Request(SERVER + '/api/community/signin', data=body, method='POST',
                                 headers={'Content-Type': 'application/json', 'Accept': 'application/json', 'User-Agent': UA})
    status, out, _ = _open(req, 30)
    try:
        j = json.loads(out.decode('utf-8') or '{}')
    except (ValueError, UnicodeDecodeError):
        j = {}
    j = j if isinstance(j, dict) else {}
    if status != 200 or j.get('ok') is not True:
        raise _refused(status, j, 'comm_login_bad' if status == 401 else 'comm_bad_answer')
    return j


def signin(username, password, create=False):
    """The free edition: sign in (or make a Community-only account, create=True) and keep the pass. -> {'name', 'made'}"""
    username, password = str(username or '').strip(), str(password or '')
    if not username or not password:
        raise CommError('comm_login_missing', 'Enter your username and password.')
    if create and not NAME_RE.fullmatch(username):
        raise CommError('comm_login_name', 'Use 3-20 letters, numbers, dots, dashes or underscores.')
    if create and len(password) < 8:
        raise CommError('comm_login_password', 'The password needs at least 8 characters.')
    j = _server_signin(username, password, create)
    _keep(j, SERVER)
    with _LOCK:
        _LOGIN.update(username=username, password=password, name=_PASS['me']['name'])
        _LOADED['done'] = True
        out = {'name': _PASS['me']['name'], 'made': j.get('made') is True}
    _remember(username, password, out['name'])       # 0.7.7b: Windows only, DPAPI-locked
    return out


def signout():
    """The free edition: forget the sign-in (the pass ends by itself on the server within 30 minutes)."""
    reset()
    _forget_saved()


def _keep(j, api):
    """Keep a pass answer ({pass, exp, user_id, name, admin}) from the bridge or the server."""
    p, exp = j.get('pass'), j.get('exp')
    if not isinstance(p, str) or not PASS_RE.fullmatch(p) or not isinstance(api, str) or not API_RE.fullmatch(api) or type(exp) is not int:
        raise CommError('comm_bad_answer', 'the pass answer is incomplete')
    me = {'id': j.get('user_id') if type(j.get('user_id')) is int else None, 'name': str(j.get('name') or '')[:40], 'admin': j.get('admin') is True}
    with _LOCK:
        # a pass lives 30 minutes by the server's clock; this PC's clock may differ, so here it is used for 25 minutes
        # from now (a pass the server finds ended is asked again anyway: PASS_AGAIN)
        _PASS.update(**{'pass': p, 'exp': time.time() + 1500, 'api': api.rstrip('/'), 'me': me})
        return dict(_PASS)


def _refused(status, j, fallback='comm_bad_answer'):
    code = str(j.get('code') or '')
    return CommError(CODES.get(code) or ('saves_signin' if status == 401 else fallback), j.get('error') or code or 'HTTP %s' % status,
                     {k: j[k] for k in ('id',) if isinstance(j.get(k), str) and CID_RE.fullmatch(j[k])})


def get_pass(force=False):
    """{'pass', 'api', 'me'}: a pass from Astra XO's bridge (or, in the free edition, from the sign-in), kept until a
    minute before it ends."""
    with _LOCK:
        if not force and _PASS['pass'] and _PASS['exp'] - time.time() > 60:
            return dict(_PASS)
        _load_saved()
        login = dict(_LOGIN)
    if axo_limits is None:
        if not login['username']:
            raise CommError('comm_login', 'Sign in to use Community saves.')
        try:
            return _keep(_server_signin(login['username'], login['password']), SERVER)
        except CommError as e:
            if e.code in ('comm_login_bad', 'comm_banned', 'comm_expired'):
                reset()                  # the password changed or the account ended: ask again
                _forget_saved()
            raise
    if not axo_limits.bridge_port():
        raise CommError('comm_old_loader', 'Open the editor from Astra XO.')
    try:
        status, j = axo_limits._call('POST', '/community/pass', {})
    except axo_limits.LimitError as e:
        raise CommError('comm_offline' if e.code == 'saves_offline' else 'comm_old_loader', e.detail)
    if status == 404 and j.get('code') == 'not_found':
        raise CommError('comm_old_loader', 'This Astra XO cannot do Community saves yet. Update Astra XO.')
    if status != 200 or j.get('ok') is not True:
        raise _refused(status, j)
    return _keep(j, j.get('api'))


def _open(req, timeout):
    opener = urllib.request.build_opener()           # the system's proxy settings, as a browser would use
    try:
        with opener.open(req, timeout=timeout) as r:
            return r.status, r.read(), dict(r.headers)
    except urllib.error.HTTPError as e:
        return e.code, e.read(), dict(e.headers or {})
    except (urllib.error.URLError, OSError, ValueError) as e:
        raise CommError('comm_offline', 'The Astra XO server did not answer: %s' % e)


def _api(method, path, body=None, data=None, ctype=None, raw=False, timeout=TIMEOUT, again=True, extra=None):
    """One call to /api/community/* with the pass. JSON in, JSON out (raw=True: (bytes, headers) of a 200)."""
    p = get_pass()
    headers = {'X-Community-Pass': p['pass'], 'User-Agent': UA, 'Accept': '*/*' if raw else 'application/json'}
    headers.update(extra or {})
    if body is not None:
        data, ctype = json.dumps(body).encode('utf-8'), 'application/json'
    if ctype:
        headers['Content-Type'] = ctype
    status, out, hdrs = _open(urllib.request.Request(p['api'] + path, data=data, method=method, headers=headers), timeout)
    j = None
    if not (raw and status == 200):
        try:
            j = json.loads(out.decode('utf-8') or '{}')
        except (ValueError, UnicodeDecodeError):
            j = None
        j = j if isinstance(j, dict) else {}
        if status == 401 and j.get('code') in PASS_AGAIN and again:
            get_pass(force=True)
            return _api(method, path, None, data, ctype, raw, timeout, again=False, extra=extra)
        if status != 200 or j.get('ok') is not True:
            raise _refused(status, j)
    return (out, {k.lower(): v for k, v in hdrs.items()}) if raw else j


def _cid(cid):
    cid = str(cid or '')
    if not CID_RE.fullmatch(cid):
        raise CommError('comm_gone', 'no such save')
    return cid


def listing(sort='new', q='', offset=0):
    """{items, more, me} from the server, newest first (or top / liked / mine), with a search."""
    sort = sort if sort in SORTS else 'new'
    try:
        offset = max(0, min(5000, int(offset or 0)))
    except (TypeError, ValueError):
        offset = 0
    qs = urllib.parse.urlencode({'sort': sort, 'q': str(q or '')[:60], 'offset': offset})
    j = _api('GET', '/api/community/list?' + qs)
    items = [x for x in j.get('items') or [] if isinstance(x, dict) and CID_RE.fullmatch(str(x.get('id') or ''))]
    return {'items': items, 'more': j.get('more') is True, 'me': j.get('me') if isinstance(j.get('me'), dict) else get_pass()['me']}


def photo(cid, n, cache_dir):
    """Photo n of a shared save (WebP bytes), kept in cache_dir (a shared save never changes its photos)."""
    cid = _cid(cid)
    if n not in range(PHOTOS):
        raise CommError('comm_gone', 'no such photo')
    f = Path(cache_dir) / ('%s_%d.webp' % (cid, n))
    try:
        b = f.read_bytes()
        if is_webp(b):
            return b
    except OSError:
        pass
    b, _ = _api('GET', '/api/community/photo/%s/%d' % (cid, n), raw=True, timeout=30)
    if not is_webp(b) or len(b) > PHOTO_MAX:
        raise CommError('comm_bad_answer', 'that photo is not a WebP picture')
    try:
        f.parent.mkdir(parents=True, exist_ok=True)
        tmp = f.with_suffix('.part')
        tmp.write_bytes(b)
        tmp.replace(f)
    except OSError:
        pass
    return b


def fetch(cid, sha256=None, size=None):
    """The game file of a shared save, checked: its size and sha256 as the server says (and as the list said), JSAV."""
    cid = _cid(cid)
    b, h = _api('POST', '/api/community/get/' + cid, body={}, raw=True, timeout=120)
    want_sha, want_size = h.get('x-sha256') or '', h.get('x-size') or ''
    got = hashlib.sha256(b).hexdigest()
    if got != want_sha or str(len(b)) != want_size or (sha256 and got != sha256) or (size is not None and len(b) != size):
        raise CommError('comm_bad_file', 'the download does not match the shared save (it changed on the way). Try again.')
    if not SAVE_MIN <= len(b) <= SAVE_MAX or b[:4] != b'JSAV':
        raise CommError('comm_bad_file', 'that is not a GTA VI save')
    return b


# ---- Share with Friends (2026-12-06): a private code for one game file, good for 24 hours (never in the Community list)
CODE_ABC = 'ABCDEFGHJKMNPQRSTUVWXYZ23456789'
CODE_RE = re.compile(r'[ABCDEFGHJKMNPQRSTUVWXYZ23456789]{8}')


def friend_code(v):
    """'abcd-efgh' / ' ABCD EFGH ' -> 'ABCDEFGH', or None when it cannot be a code."""
    c = re.sub(r'[\s-]', '', str(v or '')).upper()
    return c if CODE_RE.fullmatch(c) else None


def friend_share(data):
    """Send one game file privately. -> {'code', 'exp'} (exp: unix time the code ends)."""
    if not SAVE_MIN <= len(data) <= SAVE_MAX or data[:4] != b'JSAV':
        raise CommError('comm_bad_file', 'that is not a GTA VI save')
    sha = hashlib.sha256(data).hexdigest()
    try:
        j = _api('POST', '/api/community/friend/share', data=bytes(data), ctype='application/octet-stream', extra={'X-Sha256': sha}, timeout=120)
    except CommError as e:
        if e.code == 'comm_too_many_shares':
            raise CommError('friend_too_many_shares', e.detail)
        raise
    code, exp = j.get('code'), j.get('exp')
    if not isinstance(code, str) or not CODE_RE.fullmatch(code) or type(exp) is not int or j.get('sha256') not in (None, sha):
        raise CommError('comm_bad_answer', 'the share answer is incomplete')
    return {'code': code, 'exp': exp}


def friend_fetch(code):
    """The game file sent with `code`, checked (sha256 and size as the server says, JSAV). -> (bytes, sender name)"""
    c = friend_code(code)
    if not c:
        raise CommError('friend_no_code', 'A code has 8 letters and numbers, like ABCD-EFGH.')
    b, h = _api('POST', '/api/community/friend/get', body={'code': c}, raw=True, timeout=120)
    if hashlib.sha256(b).hexdigest() != (h.get('x-sha256') or '') or str(len(b)) != (h.get('x-size') or ''):
        raise CommError('comm_bad_file', 'the download does not match what your friend sent (it changed on the way). Try again.')
    if not SAVE_MIN <= len(b) <= SAVE_MAX or b[:4] != b'JSAV':
        raise CommError('comm_bad_file', 'that is not a GTA VI save')
    sender = clean_text(urllib.parse.unquote(h.get('x-from') or ''), 40)
    return b, sender


def friend_delete(code):
    c = friend_code(code)
    if not c:
        raise CommError('friend_no_code', 'that code is not right')
    _api('POST', '/api/community/friend/delete', body={'code': c})
    return True


def is_webp(b):
    return isinstance(b, (bytes, bytearray)) and len(b) >= 16 and b[:4] == b'RIFF' and b[8:12] == b'WEBP'


def _multipart(fields, files):
    """(body, content type) of a multipart/form-data request: fields {name: text}, files [(name, filename, bytes, type)]."""
    boundary = 'axo' + secrets.token_hex(16)
    out = []
    for k, v in fields.items():
        out += [b'--' + boundary.encode(), ('Content-Disposition: form-data; name="%s"' % k).encode(), b'', v.encode('utf-8')]
    for k, name, data, ctype in files:
        out += [b'--' + boundary.encode(), ('Content-Disposition: form-data; name="%s"; filename="%s"' % (k, name)).encode(),
                ('Content-Type: %s' % ctype).encode(), b'', data]
    out += [b'--' + boundary.encode() + b'--', b'']
    return b'\r\n'.join(out), 'multipart/form-data; boundary=' + boundary


def clean_text(v, n, lines=False):
    s = str(v or '')
    s = re.sub(r'[\x00-\x09\x0b-\x1f\x7f]' if lines else r'[\x00-\x1f\x7f]', ' ', s)
    s = re.sub(r'\n{3,}', '\n\n', s)
    return re.sub(r'[ \t]{2,}', ' ', s).strip()[:n]


def share(save, title, body='', tags=(), info=None, checked=False, photos=()):
    """Share one game file. -> its id. Only the game file goes (never sce_sys); photos must be WebP the page made."""
    if not isinstance(save, (bytes, bytearray)) or not SAVE_MIN <= len(save) <= SAVE_MAX or save[:4] != b'JSAV':
        raise CommError('comm_bad_file', 'that is not a GTA VI save')
    title = clean_text(title, 60)
    if len(title) < 3:
        raise CommError('comm_bad_title', 'give it a title (3 to 60 letters)')
    photos = list(photos or ())
    if len(photos) > PHOTOS or any(not is_webp(p) or len(p) > PHOTO_MAX for p in photos):
        raise CommError('comm_bad_photo', 'photos: WebP, 512 KB and 4 at most')
    tags = [clean_text(t, 24).lower() for t in (tags or ()) if clean_text(t, 24)][:6]
    meta = {'title': title, 'body': clean_text(body, 600, True), 'tags': tags, 'info': info if isinstance(info, dict) else {},
            'checked': checked is True, 'sha256': hashlib.sha256(save).hexdigest()}
    data, ctype = _multipart({'meta': json.dumps(meta)}, [('save', 'save.dat', bytes(save), 'application/octet-stream')] +
                             [('photo%d' % n, 'p%d.webp' % n, bytes(p), 'image/webp') for n, p in enumerate(photos)])
    j = _api('POST', '/api/community/share', data=data, ctype=ctype, timeout=180)
    cid = j.get('id')
    if not isinstance(cid, str) or not CID_RE.fullmatch(cid):
        raise CommError('comm_bad_answer', 'the server gave no id')
    return cid


def vote(cid, v):
    """Thumbs up, thumbs down, or take it back ('none'). -> {ok, ups, downs, vote}"""
    if v not in VOTES:
        raise CommError('bad_request', 'up, down or none')
    return _api('POST', '/api/community/vote', body={'id': _cid(cid), 'vote': v})


def set_votes(cid, ups, downs):
    """The admin: the thumbs everyone sees. -> {ok, ups, downs}"""
    if any(type(x) is not int or not 0 <= x <= 1000000 for x in (ups, downs)):
        raise CommError('bad_request', 'whole numbers from 0 to 1000000')
    return _api('POST', '/api/community/votes', body={'id': _cid(cid), 'ups': ups, 'downs': downs})


def comments(cid, offset=0):
    """The thread of a save, oldest first. -> {items: [{n, author, body, created_at, op, mine, admin}], more, count}"""
    try:
        offset = max(0, min(100000, int(offset or 0)))
    except (TypeError, ValueError):
        offset = 0
    j = _api('GET', '/api/community/comments?' + urllib.parse.urlencode({'id': _cid(cid), 'offset': offset}))
    items = [x for x in j.get('items') or [] if isinstance(x, dict) and type(x.get('n')) is int]
    return {'items': items, 'more': j.get('more') is True, 'count': j.get('count') if type(j.get('count')) is int else len(items)}


def comment(cid, text):
    """Write in the thread of a save. -> {ok, comment, count}"""
    text = clean_text(text, COMMENT_MAX, True)
    if not text:
        raise CommError('comm_bad_comment', 'write something first')
    return _api('POST', '/api/community/comment', body={'id': _cid(cid), 'body': text})


def comment_delete(cid, n):
    """Delete a comment (its writer, or the admin any). -> {ok, count}"""
    if type(n) is not int or n < 1:
        raise CommError('comm_comment_gone', 'no such comment')
    return _api('POST', '/api/community/comment_delete', body={'id': _cid(cid), 'n': n})


def report(cid, why=''):
    return _api('POST', '/api/community/report', body={'id': _cid(cid), 'why': clean_text(why, 200)})


def delete(cid):
    return _api('POST', '/api/community/delete', body={'id': _cid(cid)})


def moderate(cid, action):
    if action not in ('hide', 'show'):
        raise CommError('bad_request', 'hide or show')
    return _api('POST', '/api/community/moderate', body={'id': _cid(cid), 'action': action})
