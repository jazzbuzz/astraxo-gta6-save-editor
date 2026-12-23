# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
r"""Offline test of item dl-port-retry (GTA6 Save Editor 0.3.2): right after the power-button press the PS5 can open its
data port a moment later than the PC connects to it; the connect was refused and the download failed. vendor\poc\
dt_backend.py now tries the connect again (open_data_channel, after GarlicTransfer commit 05f1483) for up to 15 s, one
try every 0.3 s. Only a refused TCP connect is tried again; nothing else in the download changes.

  python -I engine/test_dl_port_retry.py [--keep] [--only=CLA] [--mutate=<name>]

  C  code: dt_backend.py is 0.3.1's (backups\before-0.3.2) but for import time, its two constants, open_data_channel
     (new) and the one line of download() that opens the data channel; dt_download.py is 0.3.1's but for DtChannel's
     optional sock (a connection made already); open_data_channel's only try holds the TCP connect alone (DtChannel's
     own: (host, port), 10 s) and catches ConnectionRefusedError alone; the hello and the key request come after it
  L  open_data_channel against a fake PS5 data port (127.0.0.1 and ::1) that starts listening late, at once, or never
     (the real 15 s wait): one connection and one key per channel however long it waited (0.3.1's DtChannel as the
     control); a connection accepted and then dropped, the key service refusing, a timeout: one try, as before; the
     schedule of the tries on a made-up clock: 0.3 s apart, the last at 15 s, the last refusal raised unchanged
  A  the editor's download job (app.job_download, and job_refresh_users) with the real engine\workers\dl_worker.py in its
     own process (engine\main.py --mod; the PS5's ports moved to spare ones, its discovery answer made up), a fake PS5
     and a fake key service on 127.0.0.1: on time, 0.3.1's download files and this tree's give the same files, the same
     Show details and the same requests to the PS5; 5 s late, this tree downloads (two more lines in Show details) where
     0.3.1 failed; never, both end as download_failed with the same detail; Cancel during the wait ends the helper;
     the key service closing without a key (GarlicSaves gave none, 2026-12-12): the download and the user-list refresh
     end as garlic_unreachable with app.KEY_NONE_MSG, not as download_failed ("Return to the PS5 home screen")

--mutate=<name> runs C and L against a changed open_data_channel (in memory, no file is changed): every mutant in
MUTANTS must fail. No PS5, no LAN, no GarlicSaves: the fake PS5 and the fake key service listen on 127.0.0.1 and ::1 on
ports the system picks (never 1004-1006). Data and logs of the test go to a temp folder. Printed: counts and times only.
Not part of the build (build_editor.ps1 leaves engine/test_*.py out of its snapshot).
"""
import ast, difflib, errno, hashlib, json, os, random, re, shutil, socket, sqlite3, struct, subprocess, sys, tempfile
import threading, time, traceback, types
from pathlib import Path

sys.dont_write_bytecode = True                      # nothing is written beside the sources or into backups
os.environ['PYTHONDONTWRITEBYTECODE'] = '1'         # nor by the helpers started from here (they inherit it)
sys.stdout.reconfigure(errors='replace')
HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
BACKUP = ROOT / 'backups' / 'before-0.3.2'
NEW_BACKEND, NEW_DOWNLOAD = ROOT / 'vendor' / 'poc' / 'dt_backend.py', ROOT / 'vendor' / 'poc' / 'dt_download.py'
OLD_BACKEND = BACKUP / 'vendor' / 'poc' / 'dt_backend.py'           # 0.3.1, as installed and published
OLD_DOWNLOAD = BACKUP / 'vendor' / 'poc' / 'dt_download.py'
TEMPLATE = ROOT / 'vendor' / 'poc' / 'templates' / 'single-save.db'
for _k in [k for k in os.environ if k.upper().startswith(('DT_', 'AXO_', 'GSE_'))]:
    del os.environ[_k]                              # this process only: no port, key service or mode from outside
sys.path[:0] = [str(HERE), str(ROOT / 'vendor')]
from poc.dt_psk_client import recv_exact, recv_record, send_record

PASSED, FAILED, SKIPPED = [], [], []
TMP = Path(tempfile.mkdtemp(prefix='gse-dlretry-'))
OWNER, TITLE, ENTRY, HOST_ID, FIRMWARE = '1a2b3c4d', 'PPSA01547', 82, 'A1B2C3D4E5F6', '14230000'     # made up
PS5_PORTS = {1004, 1005, 1006}
CHUNK = 1 << 20
FILES = {name: random.Random(name).randbytes(size) for name, size in (                                  # made up
    ('sdimg_SAVEDATAPlayer', 300001), ('sdimg_SAVEDATASARC0001', 1200007), ('sdimg_sce_sdmemory', 700003))}
ANSWER = ('HTTP/1.1 200 Ok\nhost-id:%s\nhost-type:PS5\nhost-name:Test PS5\nhost-request-port:997\n'
          'device-discovery-protocol-version:00030000\nsystem-version:%s\n' % (HOST_ID, FIRMWARE)).encode()
WAITING = re.compile(r'^PS5 data port not open yet; trying again for up to (\d+(?:\.\d+)?) s$')
OPENED = re.compile(r'^PS5 data port open after (\d+\.\d) s \((\d+) tries\)$')
GAVE_UP = re.compile(r'^PS5 data port still closed after (\d+\.\d) s \((\d+) tr(?:y|ies)\); giving up$')
RETRY_LINE = re.compile('|'.join(x.pattern for x in (WAITING, OPENED, GAVE_UP)))
# versions of open_data_channel this test must fail (--mutate=<name>; in memory only)
MUTANTS = {
    'no-retry': [('except ConnectionRefusedError:', 'except ZeroDivisionError:')],
    'catch-oserror': [('except ConnectionRefusedError:', 'except OSError:')],
    'wrap-all': [('sock = socket.create_connection((host, port), timeout=10)',
                  'sock = DtChannel(host, port, oracle_host, oracle_port, version=protocol_version)'),
                 ('return DtChannel(host, port, oracle_host, oracle_port, version=protocol_version, sock=sock)', 'return sock')],
    'no-deadline': [('deadline = start + wait_seconds', 'deadline = start + wait_seconds * 1000')],
    'slow-retry': [('DATA_PORT_RETRY_SECONDS = 0.3', 'DATA_PORT_RETRY_SECONDS = 2')],
    'long-wait': [('DATA_PORT_WAIT_SECONDS = 15', 'DATA_PORT_WAIT_SECONDS = 120')],
    'no-lines': [('            if tries == 1:\n', '            if False:\n')],
}


def check(ok, name, detail=''):
    (PASSED if ok else FAILED).append(name)
    print(('ok   ' if ok else 'FAIL ') + name + ('' if ok or detail == '' else '  --  ' + str(detail)[:1500]), flush=True)
    return ok


def skip(name, why):
    SKIPPED.append(name)
    print('skip %s: %s' % (name, why), flush=True)


def wait_for(pred, timeout):
    end = time.time() + timeout
    while time.time() < end:
        if pred():
            return True
        time.sleep(0.05)
    return pred()


def load(path, name, edits=()):
    """A .py file as a module of its own, executed from its text (nothing cached, nothing written). `edits`: (old, new)
    replacements made first (the mutants; in memory only)."""
    src = Path(path).read_text('utf-8')
    for old, new in edits:
        if old not in src:
            raise ValueError('the mutant does not apply: %r' % old)
        src = src.replace(old, new)
    mod = types.ModuleType(name)
    mod.__file__ = str(path)
    exec(compile(src, str(path), 'exec'), mod.__dict__)
    return mod


def backend(edits=()):
    """This tree's dt_backend.py (or a mutant of it), its emit recorded in mod.EVENTS instead of printed."""
    mod = load(NEW_BACKEND, 'gse_dt_backend_032', edits)
    mod.EVENTS = []
    mod.emit = lambda kind, **v: mod.EVENTS.append((kind, v))
    return mod


def log_lines(mod):
    return [v.get('message') for k, v in mod.EVENTS if k == 'log']


# ================= the fake key service and the fake PS5 =================
def oracle_key(asked):
    """The fake key service's 40 bytes for the 32 asked: PC->PS5 key, PS5->PC key, then their nonce prefixes."""
    return hashlib.sha256(b'gse-fake-oracle-a' + asked).digest() + hashlib.sha256(b'gse-fake-oracle-b' + asked).digest()[:8]


class Oracle:
    """Stands in for the editor's key relay on 127.0.0.1: 32 bytes in, 40 bytes out; `asked` counts the keys. With
    `give` False it closes without a byte, as the relay does when GarlicSaves gave no key."""

    def __init__(self):
        self.sock = socket.socket()
        self.sock.bind(('127.0.0.1', 0))
        self.sock.listen(64)
        self.port = self.sock.getsockname()[1]
        self.asked = []
        self.give = True
        threading.Thread(target=self._loop, daemon=True).start()

    def _loop(self):
        while True:
            try:
                c, _ = self.sock.accept()
            except OSError:
                return
            threading.Thread(target=self._one, args=(c,), daemon=True).start()

    def _one(self, c):
        with c:
            try:
                c.settimeout(10)
                asked = recv_exact(c, 32)
                self.asked.append(asked)
                if self.give:
                    c.sendall(oracle_key(asked))
            except (OSError, EOFError):
                pass


def refused_port(family=socket.AF_INET, host='127.0.0.1'):
    """A port that is taken (bound) but where nothing listens: a connect to it is refused. Returns the socket."""
    s = socket.socket(family, socket.SOCK_STREAM)
    s.bind((host, 0))
    return s


class PS5End:
    """The PS5's end of one encrypted connection the PC opened: the PC speaks first (dt_download.DtChannel), the keys are
    the fake key service's for the two hello values, and the PC's first record is its empty completion record."""

    def __init__(self, sock):
        self.sock = sock
        hello = recv_exact(sock, 64)
        server_value = os.urandom(16)
        sock.sendall(server_value + bytes(48))
        k = oracle_key(hello[:16] + server_value)
        self.rx, self.tx, self.rxn, self.txn = k[:16], k[16:32], k[32:36], k[36:40]
        self.inn = self.out = 0
        if self.recv() != b'':
            raise ValueError('no completion record from the PC')

    def recv(self):
        r = recv_record(self.sock, self.rx, self.rxn, self.inn)
        self.inn += 1
        return r

    def send(self, data):
        send_record(self.sock, self.tx, self.txn, self.out, data)
        self.out += 1

    def request(self):
        """The PC's next request (cmd, sub, version, body), or None when the PC closed the connection."""
        try:
            head = self.recv()
        except (EOFError, ConnectionError):
            return None
        cmd, sub, version, _, size = struct.unpack('<BBHIQ', head)
        body = b''
        while len(body) < size:
            body += self.recv()
        return cmd, sub, version, body

    def reply(self, cmd, sub, version, result, body=b''):
        self.send(struct.pack('<BBHIQ', cmd, sub, version, result, len(body)))
        for i in range(0, len(body), CHUNK):
            self.send(body[i:i + CHUNK])


def answer_a0(end, req):
    cmd, sub, version, _ = req
    end.reply(cmd, sub, version, 0 if cmd == 0xA0 else 0x16)


class DataPort:
    """The PS5's data port on `host`. Its number is taken at once (bound) but nothing listens until open(): until then a
    connect is refused, as by a PS5 that has not opened the port yet. mode 'serve' answers each request with
    serve(end, request); 'eof' takes the PC's hello and closes; 'reset' takes it and resets the connection."""

    def __init__(self, family=socket.AF_INET, host='127.0.0.1', mode='serve', serve=None):
        self.sock = socket.socket(family, socket.SOCK_STREAM)
        self.sock.bind((host, 0))
        self.host, self.port = host, self.sock.getsockname()[1]
        self.mode, self.serve = mode, serve or answer_a0
        self.accepts, self.accepted_at, self.requests, self.errors = 0, [], [], []
        self.opened_at = None

    def open(self, delay=0.0):
        def run():
            if delay:
                time.sleep(delay)
            try:
                self.sock.listen(8)
            except OSError:
                return                              # closed meanwhile
            self.opened_at = time.monotonic()
            while True:
                try:
                    conn, _ = self.sock.accept()
                except OSError:
                    return
                self.accepts += 1
                self.accepted_at.append(time.monotonic())
                threading.Thread(target=self._one, args=(conn,), daemon=True).start()
        threading.Thread(target=run, daemon=True).start()

    def _one(self, conn):
        with conn:
            conn.settimeout(30)
            try:
                if self.mode in ('eof', 'reset'):
                    recv_exact(conn, 64)            # the PC's hello, then no answer
                    if self.mode == 'reset':
                        conn.setsockopt(socket.SOL_SOCKET, socket.SO_LINGER, struct.pack('HH' if os.name == 'nt' else 'ii', 1, 0))
                    return
                end = PS5End(conn)
                while True:
                    req = end.request()
                    if req is None:
                        return
                    self.requests.append(req)
                    self.serve(end, req)
            except Exception as e:
                self.errors.append(type(e).__name__)

    def close(self):
        try:
            self.sock.close()
        except OSError:
            pass


def ps5_path(name):
    return '/user/home/%s/savedata_prospero/%s/%s' % (OWNER, TITLE, name)


def gfp5(entry_id, path='', size=0, final=False):
    """A GFP5 record as the PS5 sends it before each file of a save, and after the last one (final)."""
    h = bytearray(1304)
    struct.pack_into('<I', h, 0, 0x35504647)
    struct.pack_into('<I', h, 4, entry_id)
    struct.pack_into('<Q', h, 0x20, size)
    struct.pack_into('<Q', h, 0xF0, size)
    struct.pack_into('<H', h, 0x110, 0x8180)
    h[274] = 1 if final else 0
    p = path.encode()
    h[276:276 + len(p)] = p
    return bytes(h)


def metadata_bytes():
    """The PS5's catalogue (metadata.db) for the fake download: the template's table layout, one made-up user and save."""
    tpl = sqlite3.connect(TEMPLATE.resolve().as_uri() + '?mode=ro', uri=True)
    try:
        tables = [sql for (sql,) in tpl.execute("SELECT sql FROM sqlite_master WHERE type = 'table' AND name IN "
                                                "('dir_entry_info_tbl', 'user_info_tbl', 'users_savedata_tbl')")]
    finally:
        tpl.close()
    path = TMP / 'catalogue.db'
    db = sqlite3.connect(str(path))
    try:
        for sql in tables:
            db.execute(sql)
        total = sum(len(v) for v in FILES.values())
        db.execute("INSERT INTO user_info_tbl VALUES (?, 'tester', 0, 0, 'tester', 'tester', '', 'np', 1, 1, 0, 'u', 1, 1)", (int(OWNER, 16),))
        db.execute('INSERT INTO users_savedata_tbl VALUES (?, ?, ?, ?, 0, 1, 1, 0, 1764547200)', (int(OWNER, 16), TITLE, TITLE, total))
        db.execute("INSERT INTO dir_entry_info_tbl VALUES (?, ?, 1, 3, 0, '', '', ?, ?, ?, 0)",
                   (ENTRY, '/user/home/%s/savedata_prospero/%s/' % (OWNER, TITLE), total, total, total))
        db.commit()
    finally:
        db.close()
    return path.read_bytes()


class FakePS5:
    """A PS5 for one download on 127.0.0.1. Its command port answers the power request (first "press the power button",
    then approved) and DisconnectPS5; its data port listens before the approval (data_delay 0), `data_delay` s after it,
    or never (None), and serves the catalogue and the save. Every request on both ports is recorded."""

    def __init__(self, data_delay, metadata):
        self.cmd = socket.socket()
        self.cmd.bind(('127.0.0.1', 0))
        self.cmd.listen(4)
        self.cmd_port = self.cmd.getsockname()[1]
        self.data = DataPort(serve=self.serve)
        self.delay, self.metadata = data_delay, metadata
        self.cmd_requests, self.cmd_end, self.approved_at = [], None, None
        threading.Thread(target=self._accept, daemon=True).start()

    def _accept(self):
        while True:
            try:
                conn, _ = self.cmd.accept()
            except OSError:
                return
            threading.Thread(target=self._commands, args=(conn,), daemon=True).start()

    def _commands(self, conn):
        with conn:
            conn.settimeout(60)
            try:
                end = PS5End(conn)
                while True:
                    req = end.request()
                    if req is None:
                        self.cmd_end = 'closed by the PC'
                        return
                    self.cmd_requests.append(req)
                    cmd, sub, version, _ = req
                    if cmd == 0x91:
                        if self.delay == 0:
                            self.data.open()
                            wait_for(lambda: self.data.opened_at is not None, 5)
                        end.reply(cmd, sub, version, 33)        # press the power button
                        time.sleep(0.2)
                        end.reply(cmd, sub, version, 0)         # pressed: Data Transfer approved
                        self.approved_at = time.monotonic()
                        if self.delay:
                            self.data.open(self.delay)
                    elif cmd == 0x94:
                        end.reply(cmd, sub, version, 0)
                        self.cmd_end = 'DisconnectPS5'
                        return
                    else:
                        end.reply(cmd, sub, version, 0x16)
            except Exception as e:
                self.cmd_end = type(e).__name__

    def serve(self, end, req):
        cmd, sub, version, body = req
        if cmd == 0xA0:
            end.reply(cmd, sub, version, 0)
        elif cmd == 0xB2 and body == struct.pack('<II', 1, 1):
            end.reply(cmd, sub, version, 0, self.metadata)
        elif cmd == 0xB2 and body == struct.pack('<II', 2, ENTRY):
            end.reply(cmd, sub, version, 0)
            for name, data in FILES.items():
                end.send(gfp5(ENTRY, ps5_path(name), len(data)))
                for i in range(0, len(data), CHUNK):
                    end.send(data[i:i + CHUNK])
            end.send(gfp5(ENTRY, final=True))
        else:
            end.reply(cmd, sub, version, 0x16)

    def close(self):
        try:
            self.cmd.close()
        except OSError:
            pass
        self.data.close()


# ================= C: the code =================
def defs(src):
    tree = ast.parse(src)
    return ({n.name: ast.get_source_segment(src, n) for n in tree.body if isinstance(n, (ast.FunctionDef, ast.ClassDef))},
            [ast.dump(n) for n in tree.body if not isinstance(n, (ast.FunctionDef, ast.ClassDef))])


def methods(class_src):
    cls = ast.parse(class_src).body[0]
    return {n.name: ast.get_source_segment(class_src, n) for n in cls.body if isinstance(n, ast.FunctionDef)}


def changed_lines(a, b):
    """(removed, added) lines of b against a, stripped, each sorted."""
    d = [x for x in difflib.ndiff(a.splitlines(), b.splitlines()) if x[:2] in ('- ', '+ ')]
    return sorted(x[2:].strip() for x in d if x[0] == '-'), sorted(x[2:].strip() for x in d if x[0] == '+')


def t_code():
    ob, nb = OLD_BACKEND.read_text('utf-8'), NEW_BACKEND.read_text('utf-8')
    (do, mo), (dn, mn) = defs(ob), defs(nb)
    changed, added = sorted(k for k in do if do[k] != dn.get(k)), sorted(set(dn) - set(do))
    check(changed == ['download'] and added == ['open_data_channel'],
          'C1 dt_backend.py: download() changed and open_data_channel is new; every other function is 0.3.1\'s line for line',
          (changed, added))
    extra = [ast.dump(ast.parse(s).body[0]) for s in ('import time', 'DATA_PORT_WAIT_SECONDS = 15', 'DATA_PORT_RETRY_SECONDS = 0.3')]
    check([m for m in mn if m not in mo] == extra and [m for m in mn if m in mo] == mo and len(mn) == len(mo) + 3,
          'C1 dt_backend.py module code: 0.3.1\'s, plus import time, DATA_PORT_WAIT_SECONDS = 15 and DATA_PORT_RETRY_SECONDS = 0.3')
    removed, put = changed_lines(do['download'], dn['download'])
    check(removed == ['data = DtChannel(host, 1005, oracle_host, oracle_port, version=protocol_version)']
          and put == ['data = open_data_channel(host, 1005, oracle_host, oracle_port, protocol_version)'],
          'C2 download(): only the line that opens the data channel changed (port 1005, the same host, key service and version)',
          (removed, put))
    (od, oo), (nd, no) = defs(OLD_DOWNLOAD.read_text('utf-8')), defs(NEW_DOWNLOAD.read_text('utf-8'))
    changed = sorted(k for k in od if od[k] != nd.get(k))
    check(changed == ['DtChannel'] and set(nd) == set(od) and oo == no,
          'C3 dt_download.py: only DtChannel changed; every other function and all module code is 0.3.1\'s', changed)
    om, nm = methods(od['DtChannel']), methods(nd['DtChannel'])
    check(set(om) == set(nm) and all(om[k] == nm[k] for k in om if k != '__init__'),
          'C3 DtChannel: close, request, recv_body and response are 0.3.1\'s line for line', sorted(k for k in om if om[k] != nm.get(k)))
    removed, put = changed_lines(om['__init__'], nm['__init__'])
    check(removed == sorted(['def __init__(self, host, port, oracle_host, oracle_port, local_psk=False, version=0x130):',
                             'self.sock = socket.create_connection((host, port), timeout=10)'])
          and [x for x in put if not x.startswith('#')] == sorted([
              'def __init__(self, host, port, oracle_host, oracle_port, local_psk=False, version=0x130, sock=None):',
              'self.sock = socket.create_connection((host, port), timeout=10) if sock is None else sock']),
          'C3 DtChannel.__init__: only sock=None and "connect here unless given a connection" (and a comment); hello, keys and '
          'completion record as in 0.3.1', (removed, put))
    fn = next(n for n in ast.parse(nb).body if isinstance(n, ast.FunctionDef) and n.name == 'open_data_channel')
    tries = [n for n in ast.walk(fn) if isinstance(n, ast.Try)]
    t = tries[0] if len(tries) == 1 else None
    check(t is not None and [ast.unparse(s) for s in t.body] == ['sock = socket.create_connection((host, port), timeout=10)']
          and [ast.unparse(h.type) for h in t.handlers] == ['ConnectionRefusedError'] and not t.orelse and not t.finalbody,
          'C4 open_data_channel: one try, around the TCP connect alone (as DtChannel connects: (host, port), timeout 10), '
          'catching ConnectionRefusedError alone', ast.unparse(fn)[:600])
    raises = [n for n in ast.walk(t)] if t else []
    raises = [n for n in raises if isinstance(n, ast.Raise)]
    check(len(raises) == 1 and raises[0].exc is None,
          'C4 once the wait is over the last refusal is raised unchanged (a bare raise, the only raise)')
    calls = [n for n in ast.walk(fn) if isinstance(n, ast.Call) and ast.unparse(n.func) == 'DtChannel']
    inside = {id(n) for n in ast.walk(t)} if t else set()
    check(len(calls) == 1 and id(calls[0]) not in inside
          and ast.unparse(calls[0]) == 'DtChannel(host, port, oracle_host, oracle_port, version=protocol_version, sock=sock)',
          'C4 the hello and the key request (DtChannel) come once, after the connect and outside the try: nothing is tried '
          'again once the PS5 accepted')
    check('self.sock = socket.create_connection((host, port), timeout=10)' in OLD_DOWNLOAD.read_text('utf-8'),
          'C4 0.3.1 connected the same way, once, in DtChannel.__init__')
    mod = backend()
    check(mod.DATA_PORT_WAIT_SECONDS == 15 and mod.DATA_PORT_RETRY_SECONDS == 0.3
          and mod.open_data_channel.__defaults__ == (15, 0.3),
          'C5 the wait: at most 15 s, one try every 0.3 s (the defaults of open_data_channel)')
    uses, socks, positional = {}, [], []
    files = sorted(list((ROOT / 'vendor' / 'poc').glob('*.py')) + list((ROOT / 'engine').glob('*.py'))
                   + list((ROOT / 'engine' / 'workers').glob('*.py')))
    for f in files:
        if f.name.startswith('test_'):
            continue
        tree = ast.parse(f.read_text('utf-8', 'replace'))
        for n in ast.walk(tree):
            if isinstance(n, ast.Call):
                name = ast.unparse(n.func).split('.')[-1]
                if name == 'open_data_channel':
                    uses[f.name] = uses.get(f.name, 0) + 1
                if name == 'DtChannel':
                    if any(k.arg == 'sock' for k in n.keywords):
                        socks.append(f.name)
                    if len(n.args) > 6:
                        positional.append(f.name)
    check(uses == {'dt_backend.py': 1} and socks == ['dt_backend.py'] and not positional,
          'C6 open_data_channel is called once (download() in dt_backend.py) and is the only caller giving DtChannel a '
          'connection; no caller fills sock by position (%d files)' % len(files), (uses, socks, positional))
    head = nb[:nb.index('def emit(')]
    check('GarlicTransfer' in head and '05f1483' in head and 'GPL-3.0' in head,
          'C7 the comment at the constants credits GarlicTransfer\'s open_data_channel (commit 05f1483, GPL-3.0)')


# ================= L: open_data_channel and a late data port =================
def l_open(mod, oracle, port, oracle_port=None, **kw):
    """mod.open_data_channel to the fake data port, then one request (0xA0) on the channel it returns."""
    del mod.EVENTS[:]
    asked = len(oracle.asked)
    res = {'error': None, 'answer': None, 'errno': None}
    t0 = time.monotonic()
    try:
        ch = mod.open_data_channel(port.host, port.port, '127.0.0.1', oracle_port or oracle.port, 0x140, **kw)
        res['elapsed'] = time.monotonic() - t0
        try:
            sub = ch.request(0xA0, struct.pack('<Q', 11))
            res['answer'] = ch.response(0xA0, sub)
        finally:
            ch.close()
    except Exception as e:
        res['elapsed'] = time.monotonic() - t0
        res['error'], res['errno'] = e, getattr(e, 'errno', None)
        e.__traceback__ = None                      # the half-made channel's socket is not kept alive by it
    wait_for(lambda: len(port.requests) >= (1 if res['answer'] else 0), 3)
    time.sleep(0.1)
    port.close()
    res.update(lines=log_lines(mod), other=[k for k, v in mod.EVENTS if k != 'log'], accepts=port.accepts,
               asked=len(oracle.asked) - asked, requests=[r[0] for r in port.requests])
    return res


def show(r):
    return {k: (type(v).__name__ + ': ' + str(v) if isinstance(v, BaseException) else v) for k, v in r.items()
            if k in ('error', 'answer', 'elapsed', 'lines', 'accepts', 'asked')}


class Clock:
    """time for open_data_channel: monotonic() and sleep() on a made-up clock (no real waiting)."""

    def __init__(self):
        self.t, self.sleeps = 1000.0, []

    def monotonic(self):
        return self.t

    def sleep(self, seconds):
        self.sleeps.append(seconds)
        self.t += seconds


class Connects:
    """socket for open_data_channel: create_connection follows a script ('refused', an exception to raise, or what to
    return), then `then` for ever; each try's made-up time, address and timeout are noted."""

    def __init__(self, clock, script, then):
        self.clock, self.script, self.then, self.calls, self.refusals = clock, list(script), then, [], []

    def create_connection(self, address, timeout=None):
        self.calls.append((self.clock.t, address, timeout))
        step = self.script.pop(0) if self.script else self.then
        if step == 'refused':
            err = ConnectionRefusedError(errno.ECONNREFUSED, 'refused (made up)')
            self.refusals.append(err)
            raise err
        if isinstance(step, BaseException):
            raise step
        return step


def scripted(edits, script, then='refused'):
    """open_data_channel of a fresh dt_backend whose socket, time and DtChannel are stand-ins (no network, no waiting)."""
    mod = backend(edits)
    clock = Clock()
    conn = Connects(clock, script, then)
    made = []
    mod.socket, mod.time = conn, clock
    mod.DtChannel = lambda *a, **k: made.append((a, k)) or 'channel'
    res = {'error': None, 'value': None}
    try:
        res['value'] = mod.open_data_channel('127.0.0.1', 50005, '127.0.0.1', 50009, 0x140)
    except Exception as e:
        res['error'] = e
    res.update(clock=clock, conn=conn, made=made, lines=log_lines(mod))
    return res


def t_late(edits, oracle):
    new = backend(edits)
    old_dl = load(OLD_DOWNLOAD, 'gse_dt_download_031')

    port = DataPort()
    port.open()
    wait_for(lambda: port.opened_at is not None, 5)
    r = l_open(new, oracle, port)
    check(r['error'] is None and r['answer'] == (0, b'') and r['lines'] == [] and not r['other'] and r['accepts'] == 1
          and r['asked'] == 1 and r['elapsed'] < 1.5,
          'L1 data port open at once: connected in %.2f s, one connection, one key, a working channel, no line' % r['elapsed'],
          show(r))

    v6 = True
    try:
        refused_port(socket.AF_INET6, '::1').close()
    except OSError:
        v6 = False
    for family, host, delay in ((socket.AF_INET, '127.0.0.1', 3), (socket.AF_INET, '127.0.0.1', 7), (socket.AF_INET6, '::1', 4)):
        if not v6 and family == socket.AF_INET6:
            skip('L2 on ::1', 'no IPv6 loopback here')
            continue
        port = DataPort(family, host)
        port.open(delay)
        r = l_open(new, oracle, port)
        m = OPENED.match(r['lines'][1]) if len(r['lines']) == 2 else None
        w = WAITING.match(r['lines'][0]) if r['lines'] else None
        check(r['error'] is None and r['answer'] == (0, b'') and delay - 0.1 <= r['elapsed'] <= delay + 2.5,
              'L2 data port %d s late on %s: connected %.1f s after the first try, a working channel' % (delay, host, r['elapsed']),
              show(r))
        check(w is not None and w.group(1) == '15' and m is not None and int(m.group(2)) >= 2
              and abs(float(m.group(1)) - r['elapsed']) < 0.3,
              'L2 %s: one "not open yet ... 15 s" line, then "open after %s s (%s tries)"' % (host, m and m.group(1), m and m.group(2)),
              r['lines'])
        check(r['accepts'] == 1 and r['asked'] == 1 and r['requests'] == [0xA0],
              'L2 %s: the PS5 saw one connection and one key was asked for: the refused tries never reached it' % host, show(r))

    port = DataPort()
    port.open(1)
    r = l_open(new, oracle, port)
    windows_own = r['lines'] == []
    check(r['error'] is None and r['answer'] == (0, b'') and 0.9 <= r['elapsed'] <= 3.5
          and (windows_own or (len(r['lines']) == 2 and OPENED.match(r['lines'][1]))),
          'L2 data port 1 s late: connected in %.1f s (%s)' % (r['elapsed'], 'Windows\' own SYN retries caught it, no line: one '
          'Windows connect lasts about 2 s, so 0.3.1 too survived a port that opened within about 2 s' if windows_own else
          'after a refused try'), show(r))

    port = DataPort()
    port.open(7)
    t0 = time.monotonic()
    try:
        old_dl.DtChannel('127.0.0.1', port.port, '127.0.0.1', oracle.port, version=0x140).close()
        old_err = None
    except Exception as e:
        old_err = e
    took = time.monotonic() - t0
    port.close()
    check(isinstance(old_err, ConnectionRefusedError) and took < 4 and port.accepts == 0,
          'L2 control: 0.3.1\'s DtChannel (one connect) fails on the same 7 s late port with ConnectionRefusedError after %.1f s' % took,
          repr(old_err))

    port = DataPort()                               # never listens
    box = {}
    th = threading.Thread(target=lambda: box.update(r=l_open(new, oracle, port)), daemon=True)
    th.start()
    th.join(30)
    r = box.get('r')
    if check(r is not None, 'L3 data port never opens: open_data_channel gives up (within 30 s)'):
        g = GAVE_UP.match(r['lines'][1]) if len(r['lines']) == 2 else None
        check(isinstance(r['error'], ConnectionRefusedError) and r['errno'] in (errno.ECONNREFUSED, getattr(errno, 'WSAECONNREFUSED', -1), 10061)
              and 15 <= r['elapsed'] <= 15 + 3,
              'L3 it gives up after %.1f s (the 15 s wait and the try under way) with ConnectionRefusedError' % r['elapsed'], show(r))
        check(WAITING.match(r['lines'][0] if r['lines'] else '') is not None and g is not None and int(g.group(2)) >= 2
              and abs(float(g.group(1)) - r['elapsed']) < 0.3,
              'L3 Show details: "not open yet", then "still closed after %s s (%s tries); giving up"' % (g and g.group(1), g and g.group(2)),
              r['lines'])
        check(r['accepts'] == 0 and r['asked'] == 0, 'L3 no key was asked for and nothing reached the PS5', show(r))
        ref = refused_port()
        try:
            old_dl.DtChannel('127.0.0.1', ref.getsockname()[1], '127.0.0.1', oracle.port, version=0x140)
            plain = None
        except Exception as e:
            plain = e
        ref.close()
        check(plain is not None and type(r['error']) is type(plain) and str(r['error']) == str(plain),
              'L3 the error is the one 0.3.1 raised at its first refusal (same type and text: the editor shows the same '
              'download_failed detail)', (repr(r['error']), repr(plain)))

    for mode, kinds, what in (('eof', (EOFError,), 'accepts the connection and closes it before its hello'),
                              ('reset', (ConnectionResetError, ConnectionAbortedError), 'accepts the connection and resets it')):
        port = DataPort(mode=mode)
        port.open()
        wait_for(lambda: port.opened_at is not None, 5)
        r = l_open(new, oracle, port)
        check(isinstance(r['error'], kinds) and r['lines'] == [] and r['accepts'] == 1 and r['elapsed'] < 1.5,
              'L4 the PS5 %s: %s at once, one try (not tried again, as before)' % (what, type(r['error']).__name__), show(r))

    port = DataPort()
    port.open()
    wait_for(lambda: port.opened_at is not None, 5)
    dead = refused_port()
    r = l_open(new, oracle, port, oracle_port=dead.getsockname()[1])
    dead.close()
    check(isinstance(r['error'], ConnectionRefusedError) and r['lines'] == [] and r['accepts'] == 1 and r['asked'] == 0
          and r['elapsed'] < 5,
          'L5 the key service refuses (after the PS5 accepted): ConnectionRefusedError after %.1f s, one connection to the PS5, '
          'not tried again (only the connect to the data port is)' % r['elapsed'], show(r))

    for exc in (TimeoutError('timed out'), OSError(errno.ENETUNREACH, 'network unreachable (made up)'),
                ConnectionResetError(errno.ECONNRESET, 'reset (made up)')):
        r = scripted(edits, [exc])
        check(r['error'] is exc and len(r['conn'].calls) == 1 and r['clock'].sleeps == [] and r['lines'] == [] and not r['made'],
              'L6 connect fails with %s: raised at once, one try, no wait (only a refusal is tried again)' % type(exc).__name__,
              (repr(r['error']), len(r['conn'].calls), r['clock'].sleeps, r['lines']))
    timeout = TimeoutError('timed out')
    r = scripted(edits, ['refused', 'refused', timeout])
    check(r['error'] is timeout and len(r['conn'].calls) == 3 and [round(s, 6) for s in r['clock'].sleeps] == [0.3, 0.3]
          and len(r['lines']) == 1 and WAITING.match(r['lines'][0]),
          'L6 refused twice, then a timeout: the timeout is raised at once (third try), after "not open yet" only',
          (repr(r['error']), len(r['conn'].calls), r['clock'].sleeps, r['lines']))

    r = scripted(edits, [])
    calls, sleeps = r['conn'].calls, r['clock'].sleeps
    times = [c[0] for c in calls]
    g = GAVE_UP.match(r['lines'][-1]) if r['lines'] else None
    check(r['error'] is not None and r['conn'].refusals and r['error'] is r['conn'].refusals[-1],
          'L7 refused every time: the last refusal itself is raised (the same exception object)', repr(r['error']))
    check(len(calls) in (51, 52) and all(0 < s <= 0.3 + 1e-9 for s in sleeps) and sum(sleeps) <= 15 + 1e-6
          and abs(times[-1] - times[0] - 15) < 1e-6 and all(b - a <= 0.3 + 1e-9 for a, b in zip(times, times[1:])),
          'L7 %d tries over 15 s (made-up clock), at most 0.3 s apart, the last at the 15 s mark, never a wait past it' % len(calls),
          (len(calls), times[-1] - times[0] if times else None, max(sleeps) if sleeps else None))
    check(all(c[1] == ('127.0.0.1', 50005) and c[2] == 10 for c in calls) and not r['made'],
          'L7 every try: the same address and port and a 10 s connect timeout (as DtChannel), no channel made')
    check(len(r['lines']) == 2 and WAITING.match(r['lines'][0]) and g is not None and g.group(1) == '15.0'
          and int(g.group(2)) == len(calls),
          'L7 Show details: "not open yet ... 15 s", then "still closed after 15.0 s (%d tries); giving up"' % len(calls), r['lines'])
    sentinel = object()
    r = scripted(edits, ['refused'] * 3 + [sentinel])
    m = OPENED.match(r['lines'][-1]) if r['lines'] else None
    check(r['error'] is None and r['value'] == 'channel'
          and r['made'] == [(('127.0.0.1', 50005, '127.0.0.1', 50009), {'version': 0x140, 'sock': sentinel})],
          'L8 refused 3 times, then accepted: one channel, on the connection that was accepted (sock), same host, port, key '
          'service and version', (repr(r['error']), r['made']))
    check([round(s, 6) for s in r['clock'].sleeps] == [0.3] * 3 and len(r['lines']) == 2 and WAITING.match(r['lines'][0])
          and m is not None and m.groups() == ('0.9', '4'),
          'L8 0.3 s between tries; Show details: "not open yet", then "open after 0.9 s (4 tries)"', (r['clock'].sleeps, r['lines']))


# ================= A: the editor's download job, the real dl_worker in its own process =================
WRAPPER_TEXT = r'''"""test_dl_port_retry A: engine/main.py --mod dl_worker as the editor starts it, with the PS5's TCP ports moved to the
test's stand-ins (any other PS5 port fails) and its discovery answer made up (no UDP is sent).
Arguments: <tree root> <vendor folder> <stand-in ports, JSON> <discovery answer, hex> <dl_worker arguments...>"""
import importlib.util, json, os, socket, sys
root, vendor, ports, answer = sys.argv[1], sys.argv[2], json.loads(sys.argv[3]), bytes.fromhex(sys.argv[4])
spec = importlib.util.spec_from_file_location('gse_test_main', os.path.join(root, 'engine', 'main.py'))
main = importlib.util.module_from_spec(spec)
spec.loader.exec_module(main)               # its path set-up and helper code (not its __main__ part)
sys.path.insert(0, vendor)                  # poc: this tree's, or a copy with 0.3.1's download files
real = socket.create_connection


def create_connection(address, *args, **kwargs):
    host, port = address[0], int(address[1])
    if port in (1004, 1005, 1006):
        port = int(ports[str(port)])        # a PS5 port: only ever the test's stand-in (KeyError for any other)
    return real((host, port) + tuple(address[2:]), *args, **kwargs)


socket.create_connection = create_connection
import poc.dt_backend                       # the module dl_worker gets
poc.dt_backend.launch_console = lambda host, skip_launch=False: answer
main._fix_stdio()
main._helper('dl_worker', sys.argv[5:])
'''


def old_vendor():
    """vendor\\poc with 0.3.1's dt_backend.py and dt_download.py (backups\\before-0.3.2), in the temp folder."""
    d = TMP / 'old-vendor'
    if not d.exists():
        shutil.copytree(ROOT / 'vendor' / 'poc', d / 'poc', ignore=shutil.ignore_patterns('__pycache__'))
        for f in ('dt_backend.py', 'dt_download.py'):
            shutil.copyfile(BACKUP / 'vendor' / 'poc' / f, d / 'poc' / f)
    return d


def later_second(app):
    """job_download names its session folder after the second it starts in (and refuses one that exists): wait until
    the clock is past the newest session folder's second."""
    sessions = app.console_dir() / 'sessions'
    last = max((p.name for p in sessions.glob('*')), default='') if sessions.is_dir() else ''
    while time.strftime('%Y%m%d-%H%M%S') <= last:
        time.sleep(0.05)


def a_case(app, oracle, metadata, delay, old=False, job='download', cancel=False):
    """One download job (or user-list refresh) through app.start_job, with the real dl_worker in its own process and a
    fake PS5 whose data port opens `delay` s after the approval (0: before it; None: never)."""
    fake = FakePS5(delay, metadata)
    ports = {'1004': fake.cmd_port, '1005': fake.data.port}
    if {fake.cmd_port, fake.data.port} & PS5_PORTS:
        raise RuntimeError('a stand-in port is a PS5 port')
    vendor = old_vendor() if old else ROOT / 'vendor'
    wrapper = TMP / 'gse_dl_worker_test.py'
    if not wrapper.exists():
        wrapper.write_text(WRAPPER_TEXT, 'utf-8')
    seen, loaded, res = {}, [], {'cancel_took': None}

    def spawn(args, env=None, stdin_text=None):
        if args[0] != 'dl_worker':
            raise RuntimeError('unexpected helper %s' % args[0])
        cmd = [sys.executable, '-u', '-B', str(wrapper), str(ROOT), str(vendor), json.dumps(ports), ANSWER.hex()] + [str(a) for a in args[1:]]
        p = subprocess.Popen(cmd, cwd=str(app.DATA), env=app.vendor_env(env), stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                             stdin=subprocess.PIPE, text=True, encoding='utf-8', errors='replace', creationflags=app.NOWIN)
        app.tie_to_engine(p)
        with app.LOCK:
            app.PROC['p'] = p
        seen['p'] = p
        if stdin_text is not None:
            p.stdin.write(stdin_text)
            p.stdin.flush()
        return p

    real_spawn, real_load = app.spawn, app.load_account
    app.spawn, app.load_account = spawn, lambda sess, acc: loaded.append(acc)
    (app.console_dir() / 'known_users.json').unlink(missing_ok=True)
    sessions = app.console_dir() / 'sessions'
    before = set(sessions.glob('*')) if sessions.is_dir() else set()
    asked = len(oracle.asked)
    later_second(app)
    try:
        app.JOB['status'] = 'idle'
        if job == 'download':
            app.start_job('download', app.job_download)
        else:
            app.start_job('refresh_users', app.job_refresh_users)
        if cancel and wait_for(lambda: any(WAITING.match(x['m']) for x in list(app.JOB['log'])), 40):
            t1 = time.monotonic()
            app.kill_proc()                         # what POST /api/cancel does
            res['cancel_took'] = time.monotonic() - t1
        wait_for(lambda: app.JOB['status'] != 'running', 120)
        res['done_at'] = time.monotonic()
    finally:
        if app.JOB['status'] == 'running':
            app.kill_proc()
            wait_for(lambda: app.JOB['status'] != 'running', 30)
        app.spawn, app.load_account = real_spawn, real_load
        time.sleep(0.3)                             # the fake PS5 notes how its connections ended
        fake.close()
    new_sessions = sorted(set(sessions.glob('*')) - before) if sessions.is_dir() else []
    sess = new_sessions[-1] if new_sessions else None
    raw = [x['m'] for x in list(app.JOB['log'])]
    norm = []
    for m in raw:
        if m.startswith('helper '):                 # helper start/end lines: process ids
            continue
        if sess is not None:
            m = m.replace(str(sess), '<session>')
        norm.append(m.replace(str(app.DATA), '<data>'))
    folder = sess / 'lib' / 'Saves' / OWNER / TITLE if sess else None
    res.update(status=app.JOB['status'], error=app.JOB.get('error'), stage=app.JOB.get('stage'), log=norm,
               files={f.name: f.read_bytes() for f in sorted(folder.iterdir())} if folder and folder.is_dir() else {},
               cmd=list(fake.cmd_requests), data=list(fake.data.requests), cmd_end=fake.cmd_end, accepts=fake.data.accepts,
               asked=len(oracle.asked) - asked, loaded=loaded, sess=sess,
               data_after=(fake.data.accepted_at[0] - fake.approved_at) if fake.data.accepted_at and fake.approved_at else None,
               ended_after=(res['done_at'] - fake.approved_at) if fake.approved_at and 'done_at' in res else None,
               ended=seen.get('p') is not None and seen['p'].poll() is not None, helper=seen.get('p'))
    return res


def retry_lines(log):
    return [x for x in log if RETRY_LINE.match(x)]


def without_retry(log):
    return [x for x in log if not RETRY_LINE.match(x)]


def brief(r):
    return {k: r.get(k) for k in ('status', 'error', 'stage', 'cmd_end', 'accepts', 'asked', 'data_after', 'ended_after')} | {
        'files': sorted(r.get('files') or {}), 'log': (r.get('log') or [])[-8:]}


def t_app(app, oracle, helpers):
    if os.name != 'nt':
        skip('A1-A5', 'Windows only (the helper joins the engine\'s job object, as in the editor)')
        return
    metadata = metadata_bytes()
    run = lambda *a, **k: helpers.append(a_case(app, oracle, metadata, *a, **k)) or helpers[-1]
    a1o, a1n = run(0, old=True), run(0)
    check(a1o['status'] == 'done' and a1n['status'] == 'done' and a1o['files'] == FILES and a1n['files'] == FILES
          and len(a1o['loaded']) == 1 and len(a1n['loaded']) == 1,
          'A1 data port open at once: with 0.3.1\'s download files and with this tree\'s the job downloads the save, byte for byte',
          (brief(a1o), brief(a1n)))
    check(a1n['log'] == a1o['log'] and not retry_lines(a1n['log']) and 'stage: reading_list' in a1n['log']
          and not any(re.search(r'Warning|Traceback|Error', x) for x in a1n['log']),
          'A1 Show details: the same %d lines with 0.3.1\'s files and with this tree\'s, no data-port line, no warning or error'
          % len(a1n['log']), list(difflib.unified_diff(a1o['log'], a1n['log'], lineterm='', n=1)) or a1n['log'])
    check(a1n['cmd'] == a1o['cmd'] and a1n['data'] == a1o['data'] and a1n['cmd_end'] == a1o['cmd_end'] == 'DisconnectPS5'
          and [r[0] for r in a1n['cmd']] == [0x91, 0x94] and [r[0] for r in a1n['data']] == [0xA0, 0xB2, 0xB2],
          'A1 the PS5 got the same requests, byte for byte (power request, DisconnectPS5; catalogue and save on the data port)',
          ([r[0] for r in a1o['cmd']], [r[0] for r in a1n['cmd']], [r[0] for r in a1o['data']], [r[0] for r in a1n['data']]))
    check(a1n['asked'] == a1o['asked'] == 2 and a1n['accepts'] == a1o['accepts'] == 1,
          'A1 two keys (command and data connection) and one data connection each', (a1o['asked'], a1n['asked']))

    a2n, a2o = run(5), run(5, old=True)
    lines = retry_lines(a2n['log'])
    at = a2n['log'].index('stage: reading_list') if 'stage: reading_list' in a2n['log'] else -9
    check(a2n['status'] == 'done' and a2n['files'] == FILES and len(a2n['loaded']) == 1 and a2n['data_after'] is not None
          and 4.9 <= a2n['data_after'] <= 5 + 2.5,
          'A2 data port 5 s late: this tree downloads the save byte for byte (data connection %.1f s after the approval)'
          % (a2n['data_after'] or -1), brief(a2n))
    check(without_retry(a2n['log']) == a1n['log'] and len(lines) == 2 and WAITING.match(lines[0]) and OPENED.match(lines[1])
          and a2n['log'][at + 1:at + 3] == lines,
          'A2 Show details: A1\'s lines plus "not open yet" and "%s" right after stage reading_list (the page stays on it)'
          % (lines[1] if len(lines) == 2 else '?'), list(difflib.unified_diff(a1n['log'], a2n['log'], lineterm='', n=1)))
    check(a2n['cmd'] == a1n['cmd'] and a2n['data'] == a1n['data'] and a2n['cmd_end'] == 'DisconnectPS5' and a2n['asked'] == 2
          and a2n['accepts'] == 1,
          'A2 the same requests to the PS5 as on time, two keys, one data connection: the refused tries never reached it',
          brief(a2n))
    err = a2o['error'] or {}
    check(a2o['status'] == 'error' and err.get('code') == 'download_failed'
          and str(err.get('detail', '')).startswith('ConnectionRefusedError: ') and a2o['accepts'] == 0 and not a2o['files'],
          'A2 control: with 0.3.1\'s files the same late port ends the job at once as download_failed (ConnectionRefusedError)',
          brief(a2o))

    a3 = run(None)
    lines = retry_lines(a3['log'])
    check(a3['status'] == 'error' and a3['error'] == a2o['error'] and not a3['files'] and not a3['loaded'],
          'A3 data port never opens: download_failed with the very detail 0.3.1 gave (code and text)', (a3['error'], a2o['error']))
    check(without_retry(a3['log']) == a2o['log'] and len(lines) == 2 and WAITING.match(lines[0]) and GAVE_UP.match(lines[1]),
          'A3 Show details: 0.3.1\'s lines plus "not open yet" and "%s"' % (lines[1] if len(lines) == 2 else '?'),
          list(difflib.unified_diff(a2o['log'], a3['log'], lineterm='', n=1)))
    check(a3['ended_after'] is not None and 15 <= a3['ended_after'] <= 15 + 6,
          'A3 the job ended %.1f s after the approval (the 15 s wait)' % (a3['ended_after'] or -1), brief(a3))
    check(a3['cmd'] == a2o['cmd'] and a3['cmd_end'] == a2o['cmd_end'] == 'closed by the PC' and a3['asked'] == a2o['asked'] == 1
          and a3['accepts'] == 0,
          'A3 as with 0.3.1: one key (the command connection), no data connection, the command connection closed without '
          'DisconnectPS5', (brief(a3), brief(a2o)))

    a4 = run(None, cancel=True)
    check(a4['cancel_took'] is not None and a4['cancel_took'] < 10 and a4['ended'] and a4['status'] != 'running'
          and a4['accepts'] == 0,
          'A4 Cancel while the helper waits for the data port: the helper is gone %.1f s later, the job stopped'
          % (a4['cancel_took'] if a4['cancel_took'] is not None else -1), brief(a4))

    a5n, a5o = run(5, job='refresh'), run(5, job='refresh', old=True)
    lines = retry_lines(a5n['log'])
    at = a5n['log'].index('stage: reading_list') if 'stage: reading_list' in a5n['log'] else -9
    check(a5n['status'] == 'done' and a5n['stage'] == 'ready' and len(lines) == 2 and WAITING.match(lines[0])
          and OPENED.match(lines[1]) and a5n['log'][at + 1:at + 3] == lines and a5n['cmd_end'] == 'DisconnectPS5'
          and [r[0] for r in a5n['data']] == [0xA0, 0xB2],
          'A5 the user-list refresh (metadata only) with the data port 5 s late: the list is read (stage ready), the two lines '
          'after reading_list, DisconnectPS5 sent', brief(a5n))
    err = a5o['error'] or {}
    check(a5o['status'] == 'error' and err.get('code') == 'download_failed'
          and str(err.get('detail', '')).startswith('ConnectionRefusedError: '),
          'A5 control: with 0.3.1\'s files that refresh ends as download_failed (ConnectionRefusedError)', brief(a5o))

    # 2026-12-12: GarlicSaves gave no key, so the relay closed without a byte ("connection closed after 0/40 bytes")
    oracle.give = False
    try:
        a6, a7 = run(0), run(0, job='refresh')
    finally:
        oracle.give = True
    want = {'code': 'garlic_unreachable', 'detail': app.KEY_NONE_MSG}
    check(a6['status'] == 'error' and a6['error'] == want and not a6['files'] and not a6['loaded'] and a6['asked'] == 1
          and a6['accepts'] == 0 and not a6['cmd'] and 'stage: need_power' not in a6['log'],
          'A6 the key service closes without a key: the download ends as garlic_unreachable with KEY_NONE_MSG (not '
          'download_failed); one key asked, nothing sent to the PS5, no power step, nothing downloaded', brief(a6))
    check(a7['status'] == 'error' and a7['error'] == want and a7['asked'] == 1 and not a7['cmd'],
          'A7 the same for the user-list refresh: garlic_unreachable with KEY_NONE_MSG', brief(a7))
    check('home screen' not in app.KEY_NONE_MSG and app.KEY_NONE_MSG.startswith('GarlicSaves '),
          'A6 KEY_NONE_MSG names GarlicSaves and never sends the user to the PS5 home screen', app.KEY_NONE_MSG)


# ================= main =================
def snapshot(*folders):
    """{path: (size, mtime)} of every file in these folders (to see that the test wrote nothing there)."""
    out = {}
    for folder in folders:
        if folder.is_dir():
            for f in folder.rglob('*'):
                if f.is_file():
                    st = f.stat()
                    out[str(f)] = (st.st_size, st.st_mtime_ns)
    return out


def main():
    t0 = time.monotonic()
    args = sys.argv[1:]
    keep = '--keep' in args
    only = next((a.split('=', 1)[1] for a in args if a.startswith('--only=')), 'CLA').upper()
    mutant = next((a.split('=', 1)[1] for a in args if a.startswith('--mutate=')), None)
    edits = MUTANTS[mutant] if mutant else ()
    if mutant:
        print('MUTANT %s (in memory; sections C and L only): this run must fail' % mutant, flush=True)
        only = ''.join(c for c in only if c in 'CL')
    watched = (ROOT / 'vendor', ROOT / 'backups' / 'before-0.3.2', ROOT / 'data', ROOT / 'engine' / 'workers')
    before = snapshot(*watched)
    oracle = Oracle()
    helpers = []
    app = None
    try:
        if 'A' in only:
            import app
            app.DATA = TMP / 'data'                             # never the editor's real data folder
            app.DATA.mkdir(parents=True)
            app.HISTORY_FILE = app.DATA / 'history.jsonl'
            app.UNLOCKED, app.SWAP_LIB = app.DATA / 'cache' / 'unlocked', app.DATA / 'swaplib'
            app.AXO_TOKEN = ''
            app.G.server = 'http://127.0.0.1:9'                 # nothing here may reach GarlicSaves
            app.G.key = 'test-key'                              # 0.3.2: a download needs this PC's GarlicSaves key (no_key)
            app.G.reachable = lambda: True
            app.CLEANUP_SCOPE = lambda proc: False              # the editor's cleanup may end nothing here
            app.relay = lambda: types.SimpleNamespace(port=oracle.port)
            app.STATE.update(console={'host': '127.0.0.1', 'name': 'Test PS5', 'hostId': HOST_ID, 'firmware': FIRMWARE,
                                      'ps5Pro': False}, paired=True, session=None, user=None, accounts=[], slots=[])
            app.prefix_path().parent.mkdir(parents=True, exist_ok=True)
            app.prefix_path().write_bytes(random.Random('pairing').randbytes(32))     # a made-up pairing
        for key, name, fn in (('C', 'C code', t_code), ('L', 'L open_data_channel and a late data port', lambda: t_late(edits, oracle)),
                              ('A', 'A the download job with the real dl_worker', lambda: t_app(app, oracle, helpers))):
            if key not in only:
                continue
            print('---- ' + name, flush=True)
            t1 = time.monotonic()
            try:
                fn()
            except Exception:
                check(False, '%s raised' % name, traceback.format_exc()[-2000:])
            print('     (%.1f s)' % (time.monotonic() - t1), flush=True)
    finally:
        if app is not None:
            app.kill_proc()
        if helpers:
            left = [r['helper'].pid for r in helpers if r.get('helper') is not None and r['helper'].poll() is None]
            check(not left, 'Z helpers started by this test: all %d have ended' % len(helpers), left)
        after = snapshot(*watched)
        changed = sorted(set(before) ^ set(after) | {k for k in before if k in after and before[k] != after[k]})
        check(not changed, 'Z nothing written in vendor, backups\\before-0.3.2, data or engine\\workers (%d files watched)'
              % len(after), [os.path.relpath(p, ROOT) for p in changed][:20])
        if keep:
            print('kept: %s' % TMP)
        else:
            shutil.rmtree(TMP, ignore_errors=True)
    print('%d/%d passed, %d skipped (%.0f s)' % (len(PASSED), len(PASSED) + len(FAILED), len(SKIPPED), time.monotonic() - t0))
    sys.exit(1 if FAILED else 0)


if __name__ == '__main__':
    main()
