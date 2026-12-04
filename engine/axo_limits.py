"""PS5 save limits for Astra XO accounts (Astra XO 1.6.36+).

The owner gives each Astra XO account Off, a number of saves, or Unlimited. One save = one successful upload that carries an
edited save. Before such an upload the editor asks Astra XO's bridge (a loopback server of the loader, port in
AXO_PS5_BRIDGE_PORT, same key as AXO_PS5_TOKEN) to hold one save on the Astra XO server. The server signs its yes with
Ed25519 over the editor's own random nonce, so a fake bridge cannot say yes and an old answer cannot be replayed. A finished
upload spends the save; a failed one gives it back (refund). The count lives on the server only.
"""
import base64, binascii, json, os, re, secrets, time, urllib.error, urllib.request

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

PUBLIC_KEY_B64 = 'guT73k4rtxTX6bEU55zTMGnu3bz4cOobTDsSOkhLBxM='   # private half: Astra XO server secret PS5_SIGNING_KEY
SKEW = 300            # seconds a signed yes stays good past its exp (clock differences between this PC and the server)
TIMEOUT = 25          # the bridge waits on the Astra XO server
TICKET_RE = re.compile(r'[0-9a-f]{32}')

CFG = {'port': None, 'token': os.environ.get('AXO_PS5_TOKEN') or ''}
try:
    CFG['port'] = int(os.environ.get('AXO_PS5_BRIDGE_PORT') or 0) or None
except ValueError:
    CFG['port'] = None

# Server / bridge codes -> the editor's error codes (the page explains each one).
CODES = {'PS5_OFF': 'saves_off', 'PS5_NO_SAVES': 'saves_none', 'OFFLINE': 'saves_offline', 'NOT_READY': 'saves_not_ready',
         'signin': 'saves_signin', 'NO_TOKEN': 'saves_signin', 'BAD_TOKEN': 'saves_signin', 'KICKED': 'saves_signin',
         'EXPIRED': 'saves_signin'}


class LimitError(Exception):
    def __init__(self, code, detail=''):
        super().__init__(code)
        self.code, self.detail = code, detail


def configure(port=None, token=None):
    """Tests point the module at their own bridge."""
    CFG['port'] = port
    if token is not None:
        CFG['token'] = token


def bridge_port():
    return CFG['port']


def _call(method, path, body=None, timeout=TIMEOUT):
    """(status, json) from the loader bridge. Raises LimitError('saves_offline') when nothing answers."""
    if not CFG['port']:
        raise LimitError('saves_old_loader', 'This Astra XO does not support save limits yet. Update Astra XO.')
    data = json.dumps(body).encode('utf-8') if body is not None else None
    req = urllib.request.Request('http://127.0.0.1:%d%s' % (CFG['port'], path), data=data, method=method,
                                 headers={'X-Astra-Token': CFG['token'], 'Accept': 'application/json',
                                          **({'Content-Type': 'application/json'} if data is not None else {})})
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))     # loopback: never through a proxy
    try:
        with opener.open(req, timeout=timeout) as r:
            raw, status = r.read(), r.status
    except urllib.error.HTTPError as e:
        raw, status = e.read(), e.code
    except (urllib.error.URLError, OSError, ValueError) as e:
        raise LimitError('saves_offline', 'Astra XO did not answer: %s' % e)
    try:
        j = json.loads(raw.decode('utf-8') or '{}')
    except (ValueError, UnicodeDecodeError):
        j = None
    return status, j if isinstance(j, dict) else {}


def _refusal(status, j):
    code = str(j.get('code') or '')
    mapped = CODES.get(code) or ('saves_signin' if status == 401 else 'saves_bad_answer')
    return LimitError(mapped, str(j.get('error') or code or 'HTTP %s' % status)[:200])


def signed_text(nonce, ticket, user_id, exp):
    return 'axo-ps5-hold|v1|%s|%s|%s|%s' % (nonce, ticket, user_id, exp)


def check_hold(nonce, j, now=None):
    """The server's yes to a hold, checked: the right shape, our nonce, a good Ed25519 signature, not expired."""
    now = time.time() if now is None else now
    ticket, user_id, exp, proof = j.get('ticket'), j.get('user_id'), j.get('exp'), j.get('proof')
    if j.get('ok') is not True or not isinstance(ticket, str) or not TICKET_RE.fullmatch(ticket):
        raise LimitError('saves_bad_answer', 'the answer has no ticket')
    if type(user_id) is not int or type(exp) is not int or not isinstance(proof, str):
        raise LimitError('saves_bad_answer', 'the answer is incomplete')
    try:
        sig = base64.b64decode(proof, validate=True)
    except (binascii.Error, ValueError):
        raise LimitError('saves_bad_answer', 'the signature is not base64')
    try:
        Ed25519PublicKey.from_public_bytes(base64.b64decode(PUBLIC_KEY_B64)).verify(sig, signed_text(nonce, ticket, user_id, exp).encode('utf-8'))
    except (InvalidSignature, ValueError):
        raise LimitError('saves_bad_answer', 'the answer is not signed by the Astra XO server')
    if now >= exp + SKEW:
        raise LimitError('saves_bad_answer', 'the answer has expired (check this PC’s clock)')
    return ticket


def _left(j):
    left = j.get('left')
    return left if type(left) is int else None


def hold(psn, detail=''):
    """Holds one save for an upload. Returns {ticket, mode, left}; raises LimitError with a saves_* code."""
    nonce = secrets.token_hex(16)
    status, j = _call('POST', '/ps5/hold', {'nonce': nonce, 'psn': str(psn or '')[:64], 'detail': str(detail or '')[:200]})
    if status != 200 or j.get('ok') is not True:
        raise _refusal(status, j)
    ticket = check_hold(nonce, j)
    return {'ticket': ticket, 'mode': str(j.get('mode') or ''), 'left': _left(j)}


def _settle(path, ticket):
    """Spend or refund: best effort, never raises. Returns the answer, or None when Astra XO did not take it."""
    if not isinstance(ticket, str) or not TICKET_RE.fullmatch(ticket):
        return None
    try:
        status, j = _call('POST', path, {'ticket': ticket})
    except LimitError:
        return None
    return j if status == 200 and j.get('ok') is True else None


def spend(ticket):
    return _settle('/ps5/spend', ticket)


def refund(ticket):
    return _settle('/ps5/refund', ticket)


def access():
    """{mode, limit, used, left} for the signed-in account, or None when Astra XO / the server does not answer."""
    try:
        status, j = _call('GET', '/ps5/access', timeout=15)
    except LimitError:
        return None
    if status != 200 or j.get('ok') is not True or j.get('mode') not in ('off', 'limited', 'unlimited'):
        return None
    num = lambda v: v if type(v) is int else None
    return {'mode': j['mode'], 'limit': num(j.get('limit')), 'used': num(j.get('used')), 'left': num(j.get('left'))}
