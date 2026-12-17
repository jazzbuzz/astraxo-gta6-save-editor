"""Velocity save service: decrypt, encrypt, and PS5 pairing keys.

Talks to a Velocity manager on the LAN (http://<host>:8888, no token) when one
is set and answering, and to the Velocity API (https://api.vty.dev) otherwise.
Save jobs submit with no bearer. The reply's read_token reads that job only.
Pairing jobs return 80 hex characters, the same 40-byte blob the transfer
relay already expects. urllib is enough: no new package.

This module does not claim a console run. Loopback fakes cover the calls.
"""
import hashlib, io, ipaddress, json, os, re, socket, ssl, tempfile, time, urllib.error, urllib.request, zipfile
from pathlib import Path
from urllib.parse import urlparse, quote

import garlic

DEFAULT_API = 'https://api.vty.dev'
API_WAIT = 600
PAIR_WAIT = 170
MAX_BYTES = 256 * 1024 * 1024
RESULT_MAX_ENTRIES = garlic.RESULT_MAX_ENTRIES
RESULT_MAX_UNPACKED = garlic.RESULT_MAX_UNPACKED
SAFE_NAME = re.compile(r'^[A-Za-z0-9._-]{1,60}$')
SAFE_ID = re.compile(r'^[A-Za-z0-9_-]{1,80}$')
HEX32 = re.compile(r'^[0-9a-fA-F]{32}$')
ACCOUNT = re.compile(r'^[0-9a-fA-F]{16}$')


class VelocityError(garlic.GarlicError):
    pass


class VelocityTooLarge(garlic.GarlicTooLarge):
    pass


def _loopback(host):
    name = (host or '').strip('[]').lower()
    if name in ('localhost',):
        return True
    try:
        return ipaddress.ip_address(name).is_loopback
    except ValueError:
        return False


def _private(host):
    name = (host or '').strip('[]').lower()
    if _loopback(name):
        return True
    try:
        ip = ipaddress.ip_address(name)
    except ValueError:
        return False
    return ip.is_private or ip.is_link_local


def clean_api_url(url):
    """HTTPS anywhere, or HTTP on loopback. Empty uses the public API."""
    text = str(url or '').strip() or DEFAULT_API
    parsed = urlparse(text)
    if parsed.username or parsed.password or parsed.query or parsed.fragment:
        raise VelocityError('The Velocity API address is not usable.')
    host = parsed.hostname or ''
    if parsed.scheme == 'https' and host:
        return text.rstrip('/')
    if parsed.scheme == 'http' and _loopback(host):
        return text.rstrip('/')
    raise VelocityError('The Velocity API address must be HTTPS, or HTTP on this computer.')


def clean_manager_url(url):
    """A manager URL, or '' when none is set. HTTP is allowed on a private address."""
    text = str(url or '').strip()
    if not text:
        return ''
    parsed = urlparse(text)
    if parsed.username or parsed.password or parsed.query or parsed.fragment:
        raise VelocityError('The Velocity manager address is not usable.')
    host = parsed.hostname or ''
    if parsed.scheme == 'https' and host:
        return text.rstrip('/')
    if parsed.scheme == 'http' and (_loopback(host) or _private(host)):
        return text.rstrip('/')
    raise VelocityError('The Velocity manager address must be HTTP on this network, or HTTPS.')


def artifact_name(name):
    base = os.path.basename(str(name or ''))
    out = ''.join(ch for ch in base if ch.isalnum() or ch in '.-_')
    if not out or len(out) > 60:
        return 'save.bin'
    return out


def stored_zip(src, dest=None):
    """Repack a workspace zip as a stored zip (method 0). Paths stay as they were."""
    src = Path(src)
    close = dest is None
    if dest is None:
        fd, dest = tempfile.mkstemp(prefix='velocity-store-', suffix='.zip')
        os.close(fd)
    dest = Path(dest)
    with zipfile.ZipFile(src) as inn, zipfile.ZipFile(dest, 'w', compression=zipfile.ZIP_STORED) as out:
        for info in inn.infolist():
            name = info.filename.replace('\\', '/')
            if name.endswith('/') or info.is_dir():
                continue
            if name.startswith('/') or '..' in name.split('/') or ':' in name.split('/')[0]:
                raise VelocityError('unsafe archive')
            data = inn.read(info)
            zi = zipfile.ZipInfo(filename=name)
            zi.compress_type = zipfile.ZIP_STORED
            out.writestr(zi, data)
    return str(dest) if close or dest else str(dest)


def _zip_cap(infos):
    if len(infos) > RESULT_MAX_ENTRIES or sum(i.file_size for i in infos) > RESULT_MAX_UNPACKED:
        raise VelocityError('unsafe archive (too big to unpack)')


def extract_tree(zpath, out_dir, image_name):
    """Unpack a save-tree zip into out_dir. Returns the unlocked folder."""
    os.makedirs(out_dir, exist_ok=True)
    try:
        zf = zipfile.ZipFile(zpath)
    except zipfile.BadZipFile:
        raise VelocityError('Velocity sent back no unlocked files')
    with zf:
        infos = zf.infolist()
        _zip_cap(infos)
        tops = []
        for i in infos:
            n = i.filename.replace('\\', '/')
            if n.startswith('/') or '..' in n.split('/') or ':' in n:
                raise VelocityError('unsafe archive')
            top = n.split('/')[0]
            if top and top not in tops:
                tops.append(top)
        zf.extractall(out_dir)
    named = os.path.join(out_dir, image_name)
    if os.path.isdir(named):
        return named
    if len(tops) == 1 and os.path.isdir(os.path.join(out_dir, tops[0])):
        return os.path.join(out_dir, tops[0])
    if tops:
        return out_dir
    raise VelocityError('Velocity sent back no unlocked files')


def keys_from_hex(text):
    hexed = re.sub(r'\s+', '', str(text or ''))
    if not re.fullmatch(r'[0-9a-fA-F]{80}', hexed):
        raise VelocityError('Velocity sent back something other than a key')
    blob = bytes.fromhex(hexed)
    if len(blob) != 40:
        raise VelocityError('the key is %d bytes, not 40' % len(blob))
    return blob


class Velocity:
    def __init__(self, api_url=None, manager_url=None):
        self.api_url = clean_api_url(api_url)
        self.manager_url = clean_manager_url(manager_url)
        self.pair_address = ''
        self.pair_host_id = ''
        self.server_down = False
        self.note = None

    def need_key(self):
        return

    def set_urls(self, api_url=None, manager_url=None):
        if api_url is not None:
            self.api_url = clean_api_url(api_url)
        if manager_url is not None:
            self.manager_url = clean_manager_url(manager_url)

    def set_console(self, host=None, host_id=None):
        self.pair_address = str(host or '').strip()
        self.pair_host_id = str(host_id or '').strip()

    def reachable(self):
        self.server_down = False
        if self.manager_url and self._manager_up():
            return True
        try:
            code, body = self._request('GET', self.api_url + '/v1/health', timeout=8)
        except VelocityError:
            return False
        if code >= 500:
            self.server_down = True
            return False
        try:
            data = json.loads(body.decode('utf-8'))
        except (ValueError, UnicodeError):
            return False
        return code == 200 and isinstance(data, dict) and data.get('ok') is True

    def decrypt_many(self, image_paths, out_dir, on_status=None, on_log=None):
        os.makedirs(out_dir, exist_ok=True)
        out = {}
        for path in image_paths:
            name = os.path.basename(path)
            if on_status:
                on_status('unlocking ' + name)
            folder = self._decrypt_one(path, out_dir, on_status, on_log)
            out[name] = folder
        return out

    def encrypt(self, workspace_zip, account_id_hex, out_path, on_status=None):
        stored = None
        try:
            stored = stored_zip(workspace_zip)
            if self._use_manager():
                try:
                    return self._manager_encrypt(stored, account_id_hex, out_path, on_status)
                except VelocityError as e:
                    if self.note:
                        self.note('Velocity manager encrypt failed (%s); using the API' % str(e)[:80])
            return self._api_save_job('encrypt', stored, out_path, account_id_hex, on_status)
        finally:
            if stored and os.path.exists(stored):
                os.remove(stored)

    def derive(self, client_hex, server_hex, timeout=None, abort=None):
        if not HEX32.fullmatch(client_hex or '') or not HEX32.fullmatch(server_hex or ''):
            raise VelocityError('the handshake is not 32 hex characters')
        address = self.pair_address
        try:
            ipaddress.IPv4Address(address)
        except ValueError:
            raise VelocityError('pairing needs the PlayStation IPv4 address')
        body = {
            'platform': 'ps5',
            'operation': 'pairing-keys',
            'client_value': client_hex.lower(),
            'server_value': server_hex.lower(),
            'address': address,
        }
        if self.pair_host_id and SAFE_ID.fullmatch(self.pair_host_id):
            body['host_id'] = self.pair_host_id
        job = self._submit(body)
        end = time.monotonic() + (PAIR_WAIT if timeout is None else timeout)
        while time.monotonic() < end:
            if abort and abort():
                self._cancel(job)
                raise VelocityError('derive stopped: the transfer side no longer waits for the key')
            result = self._result(job)
            state = str(result.get('state') or '')
            if state == 'completed':
                payload = result.get('result') if isinstance(result.get('result'), dict) else result
                return keys_from_hex((payload or {}).get('keys'))
            if state in ('failed', 'cancelled'):
                raise VelocityError(_job_error(result) or 'Velocity could not make the pairing keys')
            time.sleep(0.25)
        self._cancel(job)
        raise VelocityError('derive failed: no key from Velocity in time')

    def _use_manager(self):
        return bool(self.manager_url) and self._manager_up()

    def _manager_up(self):
        try:
            code, body = self._request('GET', self.manager_url + '/v1/status', timeout=4)
        except VelocityError:
            return False
        if code != 200:
            return False
        try:
            data = json.loads(body.decode('utf-8'))
        except (ValueError, UnicodeError):
            return False
        return isinstance(data, dict) and data.get('contract') == 'v1'

    def _decrypt_one(self, path, out_dir, on_status, on_log):
        if self._use_manager():
            try:
                return self._manager_decrypt(path, out_dir, on_status)
            except VelocityError as e:
                if self.note:
                    self.note('Velocity manager decrypt failed (%s); using the API' % str(e)[:80])
        return self._api_decrypt(path, out_dir, on_status, on_log)

    def _api_decrypt(self, path, out_dir, on_status, on_log):
        zpath = os.path.join(out_dir, '_unlock-%s.zip' % artifact_name(os.path.basename(path)))
        try:
            self._api_save_job('decrypt', path, zpath, None, on_status)
            return extract_tree(zpath, out_dir, os.path.basename(path))
        finally:
            if os.path.exists(zpath):
                os.remove(zpath)

    def _api_save_job(self, operation, src, dest, account_id, on_status):
        body = {
            'platform': 'ps5',
            'operation': operation,
            'inputs': [{'id': 'save', 'artifact_id': 'pending'}],
        }
        options = {}
        if account_id and ACCOUNT.fullmatch(str(account_id)):
            options['account_id'] = str(account_id).lower()
        if options:
            body['options'] = options
        job = self._submit(body)
        data = Path(src).read_bytes()
        if len(data) > MAX_BYTES:
            self._cancel(job)
            raise VelocityTooLarge('the save is too large to send')
        self._attach(job, artifact_name(Path(src).name if operation != 'encrypt' else 'workspace.zip'), data)
        result = self._wait(job, on_status)
        name = 'save-tree' if operation == 'decrypt' else 'save-image'
        blob = self._download(job, name, result)
        if operation == 'encrypt':
            if len(blob) < 0x1000 or blob[:2] == b'PK':
                raise VelocityError('encrypt result is not a save image')
            Path(dest).write_bytes(blob)
            return dest
        Path(dest).write_bytes(blob)
        return dest

    def _manager_decrypt(self, path, out_dir, on_status):
        data = Path(path).read_bytes()
        if len(data) > MAX_BYTES:
            raise VelocityTooLarge('the save is too large to send')
        if on_status:
            on_status('sending the save to the Velocity manager')
        code, body = self._request(
            'POST', self.manager_url + '/v1/uploads', data=data, timeout=120,
            headers={'X-Filename': artifact_name(os.path.basename(path)), 'Content-Type': 'application/octet-stream'})
        ident = _json(body, code, 'Velocity manager upload')
        save_id = str(ident.get('id') or ident.get('save_id') or '')
        if not SAFE_ID.fullmatch(save_id):
            raise VelocityError('The Velocity manager reply was not valid.')
        files = self._manager_files(save_id)
        if files.get('needs_decrypt') is True:
            if on_status:
                on_status('decrypting on the Velocity manager')
            self._manager_job('decrypt', save_id, None)
        if on_status:
            on_status('downloading the unlocked save')
        zpath = os.path.join(out_dir, '_unlock-%s.zip' % save_id)
        try:
            code, blob = self._request('GET', self.manager_url + '/v1/saves/%s/archive' % save_id, timeout=120)
            if code == 200 and blob[:2] == b'PK':
                Path(zpath).write_bytes(blob)
                return extract_tree(zpath, out_dir, os.path.basename(path))
            return self._manager_copy_files(save_id, out_dir, os.path.basename(path))
        finally:
            if os.path.exists(zpath):
                os.remove(zpath)

    def _manager_encrypt(self, stored, account_id, out_path, on_status):
        data = Path(stored).read_bytes()
        if on_status:
            on_status('sending the save to the Velocity manager')
        code, body = self._request(
            'POST', self.manager_url + '/v1/uploads', data=data, timeout=120,
            headers={'X-Filename': 'workspace.zip', 'Content-Type': 'application/octet-stream'})
        ident = _json(body, code, 'Velocity manager upload')
        save_id = str(ident.get('id') or ident.get('save_id') or '')
        if not SAFE_ID.fullmatch(save_id):
            raise VelocityError('The Velocity manager reply was not valid.')
        caps = self._manager_caps()
        if caps.get('encrypt') is False:
            raise VelocityError('This Velocity manager cannot encrypt.')
        if on_status:
            on_status('encrypting on the Velocity manager')
        result = self._manager_job('encrypt', save_id, account_id)
        blob = self._manager_output(result, 'save-image')
        if len(blob) < 0x1000 or blob[:2] == b'PK':
            raise VelocityError('encrypt result is not a save image')
        Path(out_path).write_bytes(blob)
        return out_path

    def _manager_caps(self):
        try:
            code, body = self._request('GET', self.manager_url + '/v1/capabilities', timeout=6)
            data = json.loads(body.decode('utf-8')) if code == 200 else {}
        except (VelocityError, ValueError, UnicodeError):
            return {}
        return data if isinstance(data, dict) else {}

    def _manager_files(self, save_id):
        code, body = self._request('GET', self.manager_url + '/v1/saves/%s/files' % save_id, timeout=30)
        try:
            data = json.loads(body.decode('utf-8'))
        except (ValueError, UnicodeError):
            return {}
        return data if isinstance(data, dict) else {}

    def _manager_copy_files(self, save_id, out_dir, image_name):
        listing = self._manager_files(save_id)
        names = listing.get('files') or listing.get('paths') or []
        if isinstance(names, dict):
            names = list(names)
        folder = os.path.join(out_dir, image_name)
        os.makedirs(folder, exist_ok=True)
        wrote = 0
        for item in names:
            rel = item.get('path') if isinstance(item, dict) else item
            rel = str(rel or '').replace('\\', '/')
            if not rel or rel.startswith('/') or '..' in rel.split('/') or ':' in rel:
                raise VelocityError('unsafe archive')
            code, blob = self._request(
                'GET', self.manager_url + '/v1/saves/%s/files/%s' % (save_id, quote(rel, safe='/')), timeout=60)
            if code != 200:
                raise VelocityError('The Velocity manager did not return a save file.')
            dest = os.path.join(folder, *rel.split('/'))
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            Path(dest).write_bytes(blob)
            wrote += 1
        if not wrote:
            raise VelocityError('Velocity sent back no unlocked files')
        return folder

    def _manager_job(self, operation, save_id, account_id):
        body = {'operation': operation, 'save_id': save_id}
        if account_id and ACCOUNT.fullmatch(str(account_id)):
            body['account_id'] = str(account_id).lower()
        code, raw = self._request('POST', self.manager_url + '/v1/jobs', json_body=body, timeout=API_WAIT)
        data = _json(raw, code, 'Velocity manager job')
        state = str(data.get('state') or '')
        if state and state != 'completed':
            raise VelocityError(_job_error(data) or 'The Velocity manager did not finish the job.')
        return data

    def _manager_output(self, result, name):
        job_id = str(result.get('job_id') or '')
        if not SAFE_ID.fullmatch(job_id):
            raise VelocityError('The Velocity manager reply was not valid.')
        code, blob = self._request('GET', self.manager_url + '/v1/jobs/%s/outputs/%s' % (job_id, name), timeout=120)
        if code != 200 or not blob:
            raise VelocityError('%s did not download' % name)
        return blob

    def _submit(self, body):
        last = None
        for attempt in range(3):
            if attempt:
                time.sleep(0.4 * attempt)
            try:
                code, raw = self._request('POST', self.api_url + '/v1/jobs', json_body=body, timeout=30)
            except VelocityError as e:
                last = e
                continue
            if code == 413:
                raise VelocityTooLarge('the save is too large to send')
            if code == 429 or code >= 500:
                last = VelocityError('Velocity did not accept the job (HTTP %d)' % code)
                continue
            data = _json(raw, code, 'Velocity job')
            job_id = str(data.get('job_id') or '')
            token = str(data.get('read_token') or '')
            if not SAFE_ID.fullmatch(job_id) or not token:
                raise VelocityError('The Velocity reply was not valid.')
            return {'id': job_id, 'token': token}
        raise last or VelocityError('Velocity did not accept the job.')

    def _attach(self, job, name, data):
        headers = {
            'Authorization': 'Bearer ' + job['token'],
            'X-Velocity-Job': job['id'],
            'X-Velocity-Name': name,
            'X-Velocity-Sha256': hashlib.sha256(data).hexdigest(),
            'Content-Type': 'application/octet-stream',
        }
        code, raw = self._request('POST', self.api_url + '/v1/artifacts', data=data, headers=headers, timeout=120)
        if code == 413:
            self._cancel(job)
            raise VelocityTooLarge('the save is too large to send')
        if code < 200 or code >= 300:
            self._cancel(job)
            raise VelocityError('Velocity could not take the save.')
        try:
            json.loads(raw.decode('utf-8'))
        except (ValueError, UnicodeError):
            pass

    def _result(self, job):
        code, raw = self._request(
            'GET', self.api_url + '/v1/jobs/%s/result' % job['id'], timeout=30,
            headers={'Authorization': 'Bearer ' + job['token']})
        return _json(raw, code, 'Velocity job')

    def _wait(self, job, on_status):
        end = time.monotonic() + API_WAIT
        last = None
        while time.monotonic() < end:
            data = self._result(job)
            state = str(data.get('state') or '')
            if on_status and state and state != last:
                on_status(state)
            last = state
            if state == 'completed':
                return data
            if state in ('failed', 'cancelled'):
                raise VelocityError(_job_error(data) or 'Velocity did not finish the job.')
            time.sleep(1)
        self._cancel(job)
        raise VelocityError('Velocity did not finish the job yet. Try again in a little while.')

    def _download(self, job, name, result):
        payload = result.get('result') if isinstance(result.get('result'), dict) else result
        outputs = (payload or {}).get('outputs') if isinstance(payload, dict) else None
        listed = True
        if isinstance(outputs, list):
            listed = any(isinstance(item, dict) and item.get('id') == name for item in outputs)
        if not listed:
            raise VelocityError('%s did not come back' % name)
        code, blob = self._request(
            'GET', self.api_url + '/v1/jobs/%s/outputs/%s' % (job['id'], name), timeout=120,
            headers={'Authorization': 'Bearer ' + job['token']})
        if code != 200 or not blob:
            raise VelocityError('%s did not download' % name)
        return blob

    def _cancel(self, job):
        try:
            self._request(
                'POST', self.api_url + '/v1/jobs/%s/cancel' % job['id'], timeout=8,
                headers={'Authorization': 'Bearer ' + job['token']})
        except VelocityError:
            pass

    def _request(self, method, url, data=None, json_body=None, headers=None, timeout=30):
        hdrs = dict(headers or {})
        payload = data
        if json_body is not None:
            payload = json.dumps(json_body).encode('utf-8')
            hdrs.setdefault('Content-Type', 'application/json')
        req = urllib.request.Request(url, data=payload, headers=hdrs, method=method)
        ctx = ssl.create_default_context()
        try:
            with urllib.request.urlopen(req, timeout=timeout, context=ctx) as resp:
                body = resp.read(MAX_BYTES + 1)
                if len(body) > MAX_BYTES:
                    raise VelocityTooLarge('the reply is too large')
                return resp.status, body
        except VelocityError:
            raise
        except urllib.error.HTTPError as e:
            body = e.read(4096) if e.fp else b''
            return e.code, body
        except (urllib.error.URLError, TimeoutError, socket.timeout, ssl.SSLError, OSError) as e:
            raise VelocityError('Velocity could not be reached. %s' % _short(e))


def _json(raw, code, what):
    if code < 200 or code >= 300:
        raise VelocityError('%s failed (HTTP %d)' % (what, code))
    try:
        data = json.loads(raw.decode('utf-8'))
    except (ValueError, UnicodeError):
        raise VelocityError('The Velocity reply was not valid.')
    if not isinstance(data, dict):
        raise VelocityError('The Velocity reply was not valid.')
    return data


def _job_error(data):
    err = data.get('error') if isinstance(data, dict) else None
    if not isinstance(err, dict):
        result = data.get('result') if isinstance(data, dict) else None
        err = result.get('error') if isinstance(result, dict) else None
    if isinstance(err, dict):
        msg = err.get('message') or err.get('detail') or err.get('code')
        return str(msg)[:200] if msg else ''
    if isinstance(err, str):
        return err[:200]
    return ''


def _short(e):
    text = str(e) or type(e).__name__
    return text[:120]
