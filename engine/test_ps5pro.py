# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these lines and every other credit in this file.
r"""Offline test of the PS5 Pro / IPv6 send-back (0.3.2, item ps5-pro): vendor\poc\dt_source.py decides the reply to each
power request (0x91/0x93) from the request alone (power_reply_kind), every data channel gets its keys from the key
service, the [compat] lines per power request, and app.py's hint no_ipv6. Since 0.9.2 a PS5 that asks for IPv6 always gets a
reply: over IPv4 when this PC has no IPv6 address for it (engine\test_ipv6.py checks which address comes first).

  python -I engine/test_ps5pro.py [--keep]

  C  code: outside this item dt_source.py is 0.3.1's line for line (backups\before-0.3.2; and the 0.3.2 paid-by-content
     parts, which engine\test_paid_by_content.py checks), nothing reads or passes DT_PS5_PRO, and the fixed local key is
     left only for the --ipv6 command line, which the editor never uses
  S  made-up requests: only 88 bytes with hardware 3 (u32 LE at 44) and 01 00 00 00 at 52..55 get the extended reply,
     whatever DT_PS5_PRO says; serve_command answers the others as 0.3.1 did
  R  replay: every power request logged on this PC by dt_source (dt-source.log in the editor's data folders, only read)
     goes through power_reply_kind and through serve_command of 0.3.1 and of this tree: the original reply for every
     one, byte for byte 0.3.1's reply, also with DT_PS5_PRO=1 in the environment
  X  the extended reply: 0.3.1's bytes with the adapter's link-local address in it, the IPv6 data listener opened once,
     and the no_ipv6 line (no reply) when the adapter has no link-local IPv6 address (local_link_local, fake adapters)
  K  keys: the IPv6 data channel (on ::1) gets the fake key service's keys and works (0.3.1's fixed key fails there: the
     control); the IPv4 data channel answers byte for byte as 0.3.1's
  A  app.py: no DT_PS5_PRO for a console saved with ps5Pro on, the [compat] line in Show details, hint no_ipv6 and back
     to waiting for the PS5, /api/ps5pro still answers; then a real dt_source helper (app.spawn) and the fake PS5
  V  0.3.2 review, this PC's network adapters cannot be read (psutil missing, as in a run from source without
     requirements.txt, or the system refused): local_link_local raises ValueError "no_adapters: ..." (0.3.1 let
     ModuleNotFoundError out, which ended the helper), serve_command answers nothing and its [compat] line says
     no_adapters; psutil is in requirements.txt and hidden-imported by every build script. A8: a real helper that cannot
     import psutil lives on, and the upload ends as upload_failed saying why

No PS5, no LAN, no GarlicSaves: a fake key service and a fake PS5 on 127.0.0.1 and ::1 only. Ports: chosen by the system,
and 44104-44106 for the real helper (stand-ins for 1004-1006, which are never used). The logs are only read; data and logs
of the test go to a temp folder. Printed: counts only, never a console ID, an address or an account name.
Not part of the build (build_editor.ps1 leaves engine/test_*.py out of its snapshot).
"""
import ast, collections, difflib, glob, hashlib, ipaddress, json, os, random, re, shutil, socket, struct, sys, tempfile
import threading, time, traceback, types
from pathlib import Path

sys.dont_write_bytecode = True                      # nothing is written beside the sources or into backups
sys.stdout.reconfigure(errors='replace')
HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
NEW_SOURCE = ROOT / 'vendor' / 'poc' / 'dt_source.py'
OLD_SOURCE = ROOT / 'backups' / 'before-0.3.2' / 'vendor' / 'poc' / 'dt_source.py'      # 0.3.1, as installed and published
OLD_APP = ROOT / 'backups' / 'before-0.3.2' / 'engine' / 'app.py'
for _k in [k for k in os.environ if k.upper().startswith(('DT_', 'AXO_', 'GSE_'))]:
    del os.environ[_k]                              # this process only: no port, key service or mode from outside
sys.path[:0] = [str(HERE), str(ROOT / 'vendor')]
from poc.dt_psk_client import derive_keys, recv_exact, recv_record, send_record

P = 44104                                           # the real helper: TCP 44104 / 44105 and UDP 44106 stand in for 1004-1006
LL = ipaddress.IPv6Address('fe80::1:2:3:4').packed  # a made-up link-local address: only bytes in a reply
DATA_V4 = ipaddress.IPv6Address('::ffff:192.0.2.10').packed     # TEST-NET-1 as the advertised data address: bytes only
V4_HERE = ipaddress.IPv6Address('::ffff:127.0.0.1').packed      # this PC's own address on the fake PS5's connection
FLAG = b'\x01\x00\x00\x00'
ITEM = {'power_reply_kind', 'derive_session', 'serve_command', 'local_link_local'}
# 0.9.1 / 0.9.2: the next try of a PS5 that never came for its data goes another way (engine\test_ipv6.py checks them)
NEXT_TRY = {'data_ways', 'pick_way', 'watch_data', 'data_server', 'refuse_other_console'}
# 0.3.2, item paid-by-content: own_files and CheckedFile (new) and one line in send_save_chunks check a free upload's files
# as they are sent; engine\test_paid_by_content.py checks them against 0.3.1 (C4-C5, G)
PAID = {'own_files', 'CheckedFile', 'send_save_chunks'}
# 1.2.5 (Console Settings, Save Garage 1.61.0 by NotHGM, #436): a 0xB4 on either connection gets no answer and ends the
# transfer (refuse_console_settings); serve_data's 0xB4 branch is that, serve_command's exactly one branch (C4)
CONSOLE = {'serve_data', 'refuse_console_settings'}
LINE = re.compile(r'^\[compat\] power request 0x9[13]: (original reply, data over IPv4( \(it asked for IPv6\))?|extended reply, data over IPv6)$')
WAY = re.compile(r'^\[compat\] way (ipv4|link-local|global) \(this PC has (ipv4|link-local|global)(, (ipv4|link-local|global)){0,2}\)$')
ASKED_V4 = '[compat] power request 0x%x: original reply, data over IPv4 (it asked for IPv6)'
ONLY_V4 = '[compat] way ipv4 (this PC has ipv4)'
PRIVATE = re.compile(r'\d+\.\d+\.\d+\.\d+|[0-9a-f]{0,4}::|fe80|[0-9a-f]{8,}', re.I)     # an address or an ID in a line
PASSED, FAILED, SKIPPED = [], [], []
TMP = Path(tempfile.mkdtemp(prefix='gse-ps5pro-'))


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


def set_switch(value):
    """DT_PS5_PRO in this process's environment (0.3.1 read it at every power request)."""
    if value is None:
        os.environ.pop('DT_PS5_PRO', None)
    else:
        os.environ['DT_PS5_PRO'] = value


# ================= dt_source of 0.3.1 and of this tree, side by side =================
class Pressed:
    """POWER_EVENT stand-in: the power button is pressed already, so a 0x91 is answered at once."""
    def set(self):
        pass

    def clear(self):
        pass

    def is_set(self):
        return True

    def wait(self, timeout=None):
        return True


def load(path, name):
    """A dt_source.py as a module of its own (executed from its text: nothing cached, nothing written)."""
    mod = types.ModuleType(name)
    mod.__file__ = str(path)
    exec(compile(Path(path).read_text('utf-8'), str(path), 'exec'), mod.__dict__)
    mod.COMMAND_PORT = mod.DATA_PORT = None         # set per test: never the module's 1004/1005 defaults
    mod.DATA_ADDRESS = DATA_V4
    mod.POWER_EVENT = Pressed()
    mod.LINES = []
    mod.print = lambda *a, sep=' ', end='\n', file=None, flush=False: mod.LINES.append(sep.join(map(str, a)))
    return mod


def defs(src):
    tree = ast.parse(src)
    return ({n.name: ast.get_source_segment(src, n) for n in tree.body if isinstance(n, (ast.FunctionDef, ast.ClassDef))},
            [ast.dump(n) for n in tree.body if not isinstance(n, (ast.FunctionDef, ast.ClassDef))])


def synthetic(hardware, flag, product=0x287, version=0x14230000, seed=0):
    """An 88-byte power request made up here (random bytes: no console's identity in it)."""
    b = bytearray(random.Random(seed).randbytes(88))
    struct.pack_into('<I', b, 44, hardware)
    struct.pack_into('<I', b, 48, product)
    b[52:56] = flag
    struct.pack_into('<I', b, 76, version)
    struct.pack_into('<I', b, 84, version)
    return bytes(b)


# ================= the fake key service and the fake PS5 =================
def oracle_key(asked):
    """The fake key service's 40 bytes for 32 asked bytes: PS5->PC key, PC->PS5 key, then their nonce prefixes."""
    return hashlib.sha256(b'gse-fake-oracle-a' + asked).digest() + hashlib.sha256(b'gse-fake-oracle-b' + asked).digest()[:8]


class Oracle:
    """Stands in for the editor's key relay: 32 bytes in (the client and server values), 40 bytes out."""

    def __init__(self):
        self.sock = socket.socket()
        self.sock.bind(('127.0.0.1', 0))
        self.sock.listen(64)
        self.port = self.sock.getsockname()[1]
        self.asked = []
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
                c.sendall(oracle_key(asked))
            except (OSError, EOFError):
                pass


class Channel:
    """The fake PS5's end of one encrypted connection, with the fake key service's keys."""

    def __init__(self, sock, client_value, server_value):
        k = oracle_key(client_value + server_value)
        self.sock, self.tx, self.rx, self.txn, self.rxn = sock, k[:16], k[16:32], k[32:36], k[36:40]
        self.out = self.inn = 0

    def send(self, data):
        send_record(self.sock, self.tx, self.txn, self.out, data)
        self.out += 1

    def recv(self):
        r = recv_record(self.sock, self.rx, self.rxn, self.inn)
        self.inn += 1
        return r


def command_hello(sock):
    """Command connection: the PC speaks first."""
    hello = recv_exact(sock, 64)
    cv = os.urandom(16)
    sock.sendall(cv + bytes(48))
    ch = Channel(sock, cv, hello[:16])
    ch.send(b'')                                    # completion
    return ch


def data_hello(sock):
    """Data connection: the PS5 speaks first. Returns the channel and the 32 bytes the PC must ask the key service."""
    cv = os.urandom(16)
    sock.sendall(cv + bytes(48))
    hello = recv_exact(sock, 64)
    ch = Channel(sock, cv, hello[:16])
    ch.send(b'')
    return ch, cv + hello[:16]


def ask(ch, cmd, sub, version, body):
    """One request; the PC's records for it (for 0x91 the 'waiting for the power button' record comes first)."""
    ch.send(struct.pack('<BBHIQ', cmd, sub, version, 0, len(body)))
    if body:
        ch.send(body)
    got = []
    while True:
        head = ch.recv()
        got.append(head)
        result, size = struct.unpack('<BBHIQ', head)[3:]
        if result == 33:
            continue
        n = 0
        while n < size:
            part = ch.recv()
            got.append(part)
            n += len(part)
        return got


def command_session(mod, requests, oracle, prepare=None, bye=True, timeout=15):
    """mod.serve_command on one loopback connection; the fake PS5 sends `requests` [(cmd, sub, version, body)] in turn,
    then DisconnectPS5 (0x94) when `bye`. Returns {'records' (the PC's, decrypted), 'error' (the PC's), 'client', 'lines'}."""
    del mod.LINES[:]
    srv = socket.socket()
    srv.bind(('127.0.0.1', 0))
    srv.listen(1)
    res = {'records': [], 'error': None, 'client': None}

    def serve():
        try:
            conn, _ = srv.accept()
        except OSError as e:
            res['error'] = e
            return
        with conn:
            conn.settimeout(timeout)
            try:
                mod.serve_command(conn, '127.0.0.1', oracle.port, prepare)
            except Exception as e:
                res['error'] = e
    t = threading.Thread(target=serve, daemon=True)
    t.start()
    try:
        with socket.create_connection(('127.0.0.1', srv.getsockname()[1]), timeout=timeout) as s:
            ch = command_hello(s)
            for req in requests:
                res['records'] += ask(ch, *req)
            if bye:
                res['records'] += ask(ch, 0x94, 2, 0x140, b'')
    except Exception as e:
        res['client'] = e
    t.join(timeout)
    srv.close()
    res['lines'] = list(mod.LINES)
    return res


# 1.2.5: the probe is 0xB5 (a user's registry value), as every upload asks it. It was 0xB4 (a console setting), which
# the editor no longer answers at all (Console Settings, engine/test_console_settings.py). Key 0x102, type 0: a value no
# database holds, so the answer is 4 zero bytes on every PC (dt_source.user_registry_value), in 0.3.1 as now.
GRPU = struct.pack('<IIIIQ', 0x10000000, 0x102, 0, 0, 4)


def data_session(host, port, timeout=15):
    """The fake PS5 on a data connection: 0xB5 (one user registry value), then 0xB3 (done).
    Returns (the PC's records decrypted, the 32 bytes the PC should have asked the key service, the error or None)."""
    recs, asked = [], None
    try:
        with socket.create_connection((host, port), timeout=timeout) as s:
            ch, asked = data_hello(s)
            ch.send(struct.pack('<BBHIQ', 0xB5, 3, 0x140, 0, len(GRPU)))
            ch.send(GRPU)
            for _ in range(3):
                recs.append(ch.recv())
            ch.send(struct.pack('<BBHIQ', 0xB3, 4, 0x140, 0, 0))
            recs.append(ch.recv())
        return recs, asked, None
    except Exception as e:
        return recs, asked, e


def free_port(family, host):
    with socket.socket(family, socket.SOCK_STREAM) as s:
        s.bind((host, 0))
        return s.getsockname()[1]


def data_listener(mod, family, oracle, port=None):
    """mod.open_data_listener on loopback (127.0.0.1 or ::1), on `port` or one the system picks. Returns the port."""
    host = '::1' if family == socket.AF_INET6 else '127.0.0.1'
    mod.DATA_PORT = port or free_port(family, host)
    mod.open_data_listener(family, host, types.SimpleNamespace(oracle_host='127.0.0.1', oracle_port=oracle.port))
    return mod.DATA_PORT


# ================= C: the code =================
def t_code():
    old_src, new_src = OLD_SOURCE.read_text('utf-8'), NEW_SOURCE.read_text('utf-8')
    (do, mo), (dn, mn) = defs(old_src), defs(new_src)
    changed = sorted(k for k in set(do) | set(dn) if do.get(k) != dn.get(k))
    check(set(do) <= set(dn) and set(changed) <= ITEM | {'main'} | PAID | NEXT_TRY | CONSOLE,
          'C1 dt_source.py: since 0.3.1 only %s changed or were added, and paid-by-content\'s %s, and 0.9.2\'s %s, and 1.2.5\'s %s (%s)'
          % (', '.join(sorted(ITEM | {'main'})), ', '.join(sorted(PAID)), ', '.join(sorted(NEXT_TRY)), ', '.join(sorted(CONSOLE)), ', '.join(changed)))
    # 1.2.5: serve_data differs from 0.3.1 only by the Console Settings change: 0.3.1's 0xB4 answer gone, the count of save
    # files sent and the data socket noted, and the refusal that ends the loop
    dd = [x for x in difflib.ndiff(do['serve_data'].splitlines(), dn['serve_data'].splitlines()) if x[:2] in ('- ', '+ ')]
    gone = [x[2:].strip() for x in dd if x[:2] == '- ']
    new_ = [x[2:].strip() for x in dd if x[:2] == '+ ']
    old_b4 = do['serve_data'].split('elif cmd == 0xB4:')[1].split('elif cmd == 0xB5:')[0]
    check(gone and all(g in old_b4 for g in gone) and 'refuse_console_settings("data", cmd, sub, body, files_sent)' in new_
          and all(x.startswith('#') or x in ('break', 'files_sent += 1', 'if file_type == 2:', 'refuse_console_settings("data", cmd, sub, body, files_sent)')
                  or x.startswith('COMMAND_STATE["data_sock"] = client') or x.startswith('files_sent = 0') for x in new_)
          and not any('send_record' in x for x in new_),
          'C5 serve_data: 0.3.1\'s but for the Console Settings change (no answer to 0xB4, nothing sent for it)', dd)
    sd = [x for x in difflib.ndiff(do['data_server'].splitlines(), dn['data_server'].splitlines()) if x[:2] in ('- ', '+ ')]
    check(len(sd) == 1 and sd[0].startswith('+ ') and sd[0][2:].strip().startswith('DATA_TRY["waiting"] = False'),
          'C1 data_server: 0.3.1\'s but for 0.9.2\'s one line', sd)
    extra = [m for m in mn if 'LOCAL_PSK' in m]
    tries = [m for m in mn if "id='DATA_TRY'" in m or "id='DATA_WAIT'" in m]
    check([m for m in mn if 'LOCAL_PSK' not in m and m not in tries] == mo and len(extra) == 1 and len(tries) == 2
          and 'value=Constant(value=False)' in extra[0],
          'C2 dt_source.py module code: 0.3.1\'s, plus LOCAL_PSK = False and 0.9.2\'s DATA_WAIT and DATA_TRY', extra + tries)
    diff = [x for x in difflib.ndiff(do['main'].splitlines(), dn['main'].splitlines()) if x[:2] in ('- ', '+ ')]
    check(diff and all(x.startswith('+ ') and 'LOCAL_PSK' in x for x in diff), 'C3 main(): only LOCAL_PSK added, from --ipv6', diff)
    o, n = do['serve_command'].splitlines(), dn['serve_command'].splitlines()

    def cut(lines):
        a = next(i for i, x in enumerate(lines) if 'version_b = struct.unpack_from' in x) + 1
        c = next(i for i, x in enumerate(lines) if 'response_body = console_info(' in x)
        b = next(i for i in range(c, len(lines)) if lines[i].strip() == 'result = 0')
        return lines[:a], lines[a:b], lines[b:]
    (oh, om, ot), (nh, nm, nt) = cut(o), cut(n)
    # 1.2.5: exactly one branch of its own for 0xB4 (refuse_console_settings, then the loop ends); put back as 0.3.1's line
    j = next((j for j in range(len(nt)) if nt[j].strip() == 'elif cmd == 0xB4:'), None)
    console_ok = (j is not None and nt[j + 1].strip().startswith('#') and nt[j + 2].strip().startswith('#')
                  and nt[j + 3].strip() == 'refuse_console_settings("control", cmd, sub, body)' and nt[j + 4].strip() == 'break'
                  and nt[j + 5].strip() == 'elif cmd in (0xB0, 0xB1, 0xB3):' and not any('0xB4' in x for x in nt[j + 5:]))
    check(console_ok, 'C4 serve_command: 0xB4 alone has a branch of its own that refuses and ends (1.2.5, Console Settings)')
    if console_ok:
        nt = nt[:j] + [nt[j + 5].replace('0xB3):', '0xB3, 0xB4):')] + nt[j + 6:]
    # 0.9.2: exactly two lines after the power-button wait: from there on this try waits for the PS5's data connection
    arm = ['            if asked:', '                watch_data(sock)']
    i = next((i for i in range(len(nt)) if nt[i:i + 2] == arm), None)
    rest = nt if i is None else nt[:i] + nt[i + 2:]
    check(oh == nh and ot == rest and i is not None and 'power-button simulation timed out' in nt[i - 1] and nt[i + 2].strip() == 'elif cmd == 0x92:',
          'C4 serve_command: 0.3.1\'s line for line outside the power-request branch (%d + %d lines), but for 0.9.2\'s two lines '
          'after the power-button wait' % (len(nh), len(rest)))
    check(any('power_reply_kind(body)' in x for x in nm) and not any('environ' in x for x in nm),
          'C4 the power-request branch asks power_reply_kind(body), no environment switch')

    def consts(src):
        return {x.value for x in ast.walk(ast.parse(src)) if isinstance(x, ast.Constant) and isinstance(x.value, str)}
    app_src = (HERE / 'app.py').read_text('utf-8')
    check('DT_PS5_PRO' in consts(old_src) and 'DT_PS5_PRO' in consts(OLD_APP.read_text('utf-8')) and
          'DT_PS5_PRO' not in consts(new_src) and 'DT_PS5_PRO' not in consts(app_src),
          'C5 nothing reads or passes DT_PS5_PRO any more (0.3.1 did, in dt_source.py and app.py)')
    send_upload = next(x for x in ast.parse(app_src).body if isinstance(x, ast.FunctionDef) and x.name == '_send_upload')
    check('ps5Pro' not in consts(ast.unparse(send_upload)), 'C5 _send_upload no longer looks at a saved ps5Pro')
    tree = ast.parse(new_src)
    users = [f.name for f in tree.body if isinstance(f, ast.FunctionDef) for x in ast.walk(f)
             if isinstance(x, ast.Call) and getattr(x.func, 'id', None) == 'derive_keys']
    check(users == ['derive_session'] and 'if LOCAL_PSK:' in dn['derive_session'],
          'C6 the fixed local key (derive_keys) only in derive_session, only under LOCAL_PSK', users)
    sets = []
    for f in tree.body:
        for x in ast.walk(f):
            if isinstance(x, ast.Assign) and any(getattr(t, 'id', None) == 'LOCAL_PSK' for t in x.targets):
                sets.append((getattr(f, 'name', None), ast.unparse(x.value)))
    check(sets == [(None, 'False'), ('main', 'args.ipv6')], 'C6 LOCAL_PSK is False unless main() got --ipv6 (the editor never passes it)', sets)


# ================= S: made-up requests =================
def t_synthetic(old, new, oracle):
    hws = [0, 1, 2, 3, 4, 5, 0x103, 0x300, 0x10003, 0xFFFFFFFF]
    flags = [bytes(4), FLAG] + [bytes.fromhex(x) for x in ('00000001', '00010000', '00000100', '02000000', '03000000', '01000001',
                                                          '01010000', '01000100', 'ff000000', 'ffffffff', '01ffffff')]
    bad, n = [], 0
    for switch in (None, '1', '0'):
        set_switch(switch)
        for hw in hws:
            for fl in flags:
                for size in (88, 87, 89, 0, 52, 56, 176):
                    body = (synthetic(hw, fl) + bytes(100))[:size]
                    want = 'extended' if size == 88 and hw == 3 and fl == FLAG else 'original'
                    n += 1
                    if new.power_reply_kind(body) != want:
                        bad.append((switch, hw, fl.hex(), size))
    set_switch(None)
    check(not bad, 'S1 power_reply_kind, %d made-up requests: "extended" only for 88 bytes, hardware 3 and 01000000; '
          'DT_PS5_PRO unset, 1 or 0 changes nothing' % n, bad[:12])
    rnd, wrong = random.Random(20261201), 0
    for _ in range(20000):
        b = bytearray(rnd.randbytes(88))
        if rnd.random() < 0.5:
            struct.pack_into('<I', b, 44, 3)
        if rnd.random() < 0.5:
            b[52:56] = FLAG
        want = 'extended' if struct.unpack_from('<I', b, 44)[0] == 3 and bytes(b[52:56]) == FLAG else 'original'
        wrong += new.power_reply_kind(bytes(b)) != want
    check(wrong == 0, 'S2 20000 random requests (half of them hardware 3, half with the flag): the same rule (%d wrong)' % wrong)
    cases = [(3, bytes(4)), (2, FLAG), (0, FLAG), (4, FLAG), (3, bytes.fromhex('02000000')), (3, bytes.fromhex('00000001')),
             (3, bytes.fromhex('01000001')), (0x103, FLAG)]
    same = []
    for i, (hw, fl) in enumerate(cases):
        for cmd in (0x91, 0x93):
            req = (cmd, 0, 0x140, synthetic(hw, fl, seed=i))
            a = command_session(old, [req], oracle)
            set_switch('1')
            b = command_session(new, [req], oracle)
            set_switch(None)
            same.append(a['records'] == b['records'] and a['records'] and a['error'] is None and b['error'] is None
                        and [x for x in b['lines'] if x.startswith('[compat]')] == ['[compat] power request %#x: original reply, data over IPv4' % cmd])
    check(all(same), 'S3 serve_command, %d made-up requests that are not the flag case (with DT_PS5_PRO=1): 0.3.1\'s reply byte for '
          'byte, one [compat] line each' % len(same), same)


# ================= R: every power request logged on this PC =================
def logged_requests():
    """[(cmd, sub, version, body)] of every power request in the dt_source logs on this PC (read only), with counts."""
    home = Path.home()
    local = Path(os.environ.get('LOCALAPPDATA') or home / 'AppData' / 'Local')
    roaming = Path(os.environ.get('APPDATA') or home / 'AppData' / 'Roaming')
    roots = [('editor data folder', home / 'GTA6SaveEditor'), ('source tree data folder', ROOT / 'data'),
             ('old AppData folder', local / 'GTA6SaveEditor'), ('GarlicTransfer', roaming / 'garlic-transfer')]
    roots += [('packaged-app copy of AppData', Path(p))
              for p in sorted(glob.glob(str(local / 'Packages' / '*' / 'LocalCache' / 'Local' / 'GTA6SaveEditor')))]
    head = re.compile(r'\[cmd\] (0x[0-9a-f]+) sub=(\d+) version=(0x[0-9a-f]+) body=(\d+)')
    body = re.compile(r'\[cmd\] body: ([0-9a-f]+)\s*$')
    found, heads, files, where = [], 0, 0, collections.Counter()
    for label, root in roots:
        if not root.is_dir():
            continue
        for f in sorted(root.rglob('*')):
            if not re.search(r'\.(log|txt)(\.\d+)?$', f.name, re.I) or not f.is_file() or f.stat().st_size > 64 << 20:
                continue
            try:
                lines = f.read_text('utf-8', 'replace').splitlines()
            except OSError:
                continue
            n = 0
            for i, line in enumerate(lines):
                m = head.search(line)
                if not m or int(m.group(1), 16) not in (0x91, 0x93):
                    continue
                heads += 1
                b = body.search(lines[i + 1]) if i + 1 < len(lines) else None
                if b:
                    found.append((int(m.group(1), 16), int(m.group(2)), int(m.group(3), 16), bytes.fromhex(b.group(1))))
                    n += 1
            if n:
                files += 1
                where[label] += n
    return found, heads, files, where


def t_replay(old, new, oracle):
    reqs, heads, files, where = logged_requests()
    print('     logged power requests on this PC: %d in %d logs (%s); %d distinct; 0x91 %d, 0x93 %d; hardware %s; bytes 52..55 %s'
          % (len(reqs), files, ', '.join('%s %d' % kv for kv in where.items()), len({r[3] for r in reqs}),
             sum(r[0] == 0x91 for r in reqs), sum(r[0] == 0x93 for r in reqs),
             dict(collections.Counter(struct.unpack_from('<I', r[3], 44)[0] for r in reqs if len(r[3]) == 88)),
             dict(collections.Counter(r[3][52:56].hex() for r in reqs))), flush=True)
    if not reqs:
        skip('R', 'no power request logged on this PC')
        return
    check(heads == len(reqs) and all(len(r[3]) == 88 for r in reqs),
          'R0 every logged power request line has its 88-byte body (%d of %d)' % (len(reqs), heads))
    kinds = collections.Counter(new.power_reply_kind(r[3]) for r in reqs)
    check(kinds == {'original': len(reqs)}, 'R1 power_reply_kind: "original" for all %d logged requests' % len(reqs), dict(kinds))
    bad, lines_bad, layout_bad = [], [], []
    for i, req in enumerate(reqs):
        set_switch(None)
        a = command_session(old, [req], oracle)
        b = command_session(new, [req], oracle)
        set_switch('1')
        c = command_session(new, [req], oracle)
        set_switch(None)
        if not (a['records'] and a['error'] is None and a['client'] is None and a['records'] == b['records'] == c['records']
                and b['error'] is None and c['error'] is None):
            bad.append(i)
        want = ['[compat] power request %#x: original reply, data over IPv4' % req[0]]
        if [x for x in b['lines'] if x.startswith('[compat]')] != want or [x for x in c['lines'] if x.startswith('[compat]')] != want:
            lines_bad.append(i)
        reply = b['records'][-2] if len(b['records']) >= 2 else b''      # the 72-byte console info, before the 0x94 answer
        if len(reply) != 72 or struct.unpack_from('<H', reply, 16)[0] != 1 or reply[48:64] != DATA_V4:
            layout_bad.append(i)
    check(not bad, 'R2 serve_command: all %d logged requests get 0.3.1\'s reply byte for byte (the waiting record, the answer, '
          'the 72-byte console info), with DT_PS5_PRO unset and with DT_PS5_PRO=1' % len(reqs), 'requests %s' % bad[:20])
    check(not lines_bad, 'R3 one [compat] line per power request: "original reply, data over IPv4"', 'requests %s' % lines_bad[:20])
    check(not layout_bad, 'R4 the replies are the original layout (u16 1 at 16, the IPv4 data address at 48..63)', 'requests %s' % layout_bad[:20])
    # control: 0.3.1 with its switch on would have moved every one of them to the extended reply (all are hardware 3)
    real = old.local_link_local
    old.local_link_local = lambda sock: LL
    set_switch('1')
    try:
        moved = 0
        for req in reqs:
            r = command_session(old, [req], oracle, prepare=lambda: None)
            reply = r['records'][-2] if len(r['records']) >= 2 else b''
            moved += len(reply) == 72 and struct.unpack_from('<H', reply, 16)[0] == 0 and reply[56:72] == LL
    finally:
        set_switch(None)
        old.local_link_local = real
    print('     control: 0.3.1 with "PS5 Pro mode" on would have sent the extended reply to %d of these %d requests' % (moved, len(reqs)))
    check(moved == sum(struct.unpack_from('<I', r[3], 44)[0] == 3 for r in reqs),
          'R5 control: the replay sees a changed reply (0.3.1 with its switch on: extended for every hardware-3 request)')


# ================= X: the extended reply and no_ipv6 =================
class FakeAddr:
    def __init__(self, address):
        self.family = socket.AF_INET6 if ':' in address else socket.AF_INET
        self.address = address


class FakeSock:
    def __init__(self, local):
        self.local = local

    def getsockname(self):
        return self.local


def with_adapters(adapters, fn):
    """Runs fn() with a psutil whose net_if_addrs() lists `adapters` {name: [address, ...]}."""
    fake = types.ModuleType('psutil')
    fake.net_if_addrs = lambda: {name: [FakeAddr(a) for a in addrs] for name, addrs in adapters.items()}
    real = sys.modules.get('psutil')
    sys.modules['psutil'] = fake
    try:
        return fn()
    finally:
        if real is None:
            sys.modules.pop('psutil', None)
        else:
            sys.modules['psutil'] = real


def t_extended(old, new, oracle):
    adapters = {'Ethernet': ['192.0.2.5', 'fe80::9%7', 'fe80::5%7', '2001:db8::5'], 'Wi-Fi': ['198.51.100.4', 'fe80::77%9'],
                'Loopback Pseudo-Interface 1': ['127.0.0.1', '::1'], 'Cable': ['203.0.113.8', '2001:db8::8']}
    got = with_adapters(adapters, lambda: [new.local_link_local(FakeSock(x)) for x in
                                           (('192.0.2.5', 1004), ('::ffff:192.0.2.5', 1004, 0, 0), ('198.51.100.4', 1004))])
    check(got == [ipaddress.IPv6Address(x).packed for x in ('fe80::5', 'fe80::5', 'fe80::77')],
          'X1 local_link_local: the lowest link-local address of the adapter the PS5 came in on (also for ::ffff:a.b.c.d)')
    errors = []
    for local in (('203.0.113.8', 1004), ('127.0.0.1', 1004), ('192.0.2.99', 1004)):
        try:
            with_adapters(adapters, lambda: new.local_link_local(FakeSock(local)))
            errors.append(None)
        except ValueError as e:
            errors.append(str(e))
    check(all(e and 'IPv6' in e and not PRIVATE.search(e) for e in errors),
          'X1 local_link_local: ValueError naming IPv6 (no address in it) for an adapter without link-local IPv6 or none found', errors)
    # the extended reply, with a link-local address: the same bytes 0.3.1's switch produced, the IPv6 listener opened once
    body = synthetic(3, FLAG, seed=7)
    opened = []

    def prepare():
        if not opened:
            opened.append(data_listener(new, socket.AF_INET6, oracle))
    real_new, real_old = new.local_link_local, old.local_link_local
    new.local_link_local = old.local_link_local = lambda sock: LL
    try:
        r = command_session(new, [(0x91, 0, 0x140, body), (0x93, 6, 0x140, body)], oracle, prepare)
        set_switch('1')
        r_old = command_session(old, [(0x91, 0, 0x140, body), (0x93, 6, 0x140, body)], oracle, lambda: None)
    finally:
        set_switch(None)
        new.local_link_local, old.local_link_local = real_new, real_old
    hw, product, va, vb = (struct.unpack_from('<I', body, o)[0] for o in (44, 48, 76, 84))
    want = new.console_info(hw, product, body[56:73], va, vb, data_address=LL, extended=True)
    replies = [x for x in r['records'] if len(x) == 72]
    check(r['error'] is None and r['client'] is None and replies == [want, want] and r['records'] == r_old['records'],
          'X2 hardware 3 + 01000000: the extended reply (the link-local address at 56..71), byte for byte 0.3.1\'s with its switch on',
          (r['error'], r['client'], len(replies)))
    compat = [x for x in r['lines'] if x.startswith('[compat]')]
    ways = [x for x in compat if WAY.match(x)]
    check([x for x in compat if x not in ways] == ['[compat] power request 0x91: extended reply, data over IPv6', '[compat] power request 0x93: extended reply, data over IPv6']
          and ways == ['[compat] way link-local (this PC has ipv4, link-local)'] * 2 and len(opened) == 1,
          'X3 per power request one [compat] line for the way and one for the reply ("extended reply, data over IPv6"); the IPv6 listener opened once',
          (compat, len(opened)))
    X_STATE['ipv6_port'] = opened[0] if opened else None
    # 0.9.2: no link-local address on the adapter: the original reply with this PC's IPv4 address, instead of no reply
    calls = []
    r = with_adapters({'Loopback Pseudo-Interface 1': ['127.0.0.1', '::1'], 'Ethernet': ['192.0.2.5', 'fe80::5%7']},
                      lambda: command_session(new, [(0x93, 6, 0x140, body)], oracle, lambda: calls.append(1)))
    compat = [x for x in r['lines'] if x.startswith('[compat]')]
    want = new.console_info(hw, product, body[56:73], va, vb, data_address=V4_HERE)
    check(r['error'] is None and [x for x in r['records'] if len(x) == 72] == [want] and not calls,
          'X4 no IPv6 on the adapter: the original reply, with this PC\'s own IPv4 address; no IPv6 listener', (r['error'], len(r['records'])))
    check(compat == [ONLY_V4, ASKED_V4 % 0x93] and WAY.match(compat[0]) and LINE.match(compat[1]) and not any(PRIVATE.search(x) for x in compat),
          'X4 its [compat] lines say so, with no address or ID', compat)


X_STATE = {}


# ================= V: this PC's network adapters cannot be read (0.3.2 review) =================


def without_psutil(fn, refuse=None):
    """Runs fn() with "import psutil" failing (ModuleNotFoundError, as in a run from source without requirements.txt), or,
    with `refuse` (an exception), with a psutil whose net_if_addrs() raises it."""
    gone = object()
    real = sys.modules.get('psutil', gone)
    if refuse is None:
        sys.modules['psutil'] = None                # import psutil -> ModuleNotFoundError
    else:
        fake = types.ModuleType('psutil')

        def net_if_addrs():
            raise refuse
        fake.net_if_addrs = net_if_addrs
        sys.modules['psutil'] = fake
    try:
        return fn()
    finally:
        if real is gone:
            sys.modules.pop('psutil', None)
        else:
            sys.modules['psutil'] = real


def t_no_adapters(old, new, oracle, app):
    # V1 local_link_local: this PC's adapters unreadable -> a ValueError naming no_adapters and the error's type only
    got = []
    refusals = (None, OSError(5, 'Input/output error'), PermissionError(13, 'Access is denied'), RuntimeError('odd'))
    for refuse in refusals:
        try:
            without_psutil(lambda: new.local_link_local(FakeSock(('192.0.2.5', 1004))), refuse)
            got.append(None)
        except Exception as e:
            got.append((type(e).__name__, str(e)))
    check(got == [('ValueError', "no_adapters: this PC's network adapters cannot be read (%s)" % t)
                  for t in ['ModuleNotFoundError'] + [type(x).__name__ for x in refusals[1:]]],
          'V1 local_link_local, this PC\'s adapters unreadable (psutil missing, OSError, anything else): ValueError '
          '"no_adapters: ..." with the error\'s type only', got)
    try:
        without_psutil(lambda: old.local_link_local(FakeSock(('192.0.2.5', 1004))))
        oc = None
    except Exception as e:
        oc = e
    check(isinstance(oc, ImportError) and not isinstance(oc, (EOFError, OSError, ValueError)),
          'V1 control: 0.3.1\'s local_link_local let %s out there, which dt_source\'s main() does not catch' % type(oc).__name__)
    # V2 serve_command: the original reply with this PC's own IPv4 address (0.9.2; no reply before);
    # control: 0.3.1 (switch on) let ModuleNotFoundError out, which ended the helper
    body = synthetic(3, FLAG, seed=21)
    calls = []
    r = without_psutil(lambda: command_session(new, [(0x93, 6, 0x140, body)], oracle, lambda: calls.append(1)))
    compat = [x for x in r['lines'] if x.startswith('[compat]')]
    got = [x for x in r['records'] if len(x) == 72]
    check(r['error'] is None and len(got) == 1 and got[0][48:64] == V4_HERE and struct.unpack_from('<H', got[0], 16)[0] == 1 and not calls,
          'V2 serve_command, adapters unreadable: the original reply, with this PC\'s own IPv4 address; no IPv6 listener',
          (repr(r['error']), len(r['records'])))
    check(compat == [ONLY_V4, ASKED_V4 % 0x93], 'V2 its [compat] lines say so, with no address or ID', compat)
    set_switch('1')
    try:
        r_old = without_psutil(lambda: command_session(old, [(0x93, 6, 0x140, body)], oracle, lambda: None))
    finally:
        set_switch(None)
    check(isinstance(r_old['error'], ImportError), 'V2 control: 0.3.1 (its switch on) let %s out of serve_command'
          % type(r_old['error']).__name__)
    main_src = defs(NEW_SOURCE.read_text('utf-8'))[0]['main']
    check('except (EOFError, OSError, ValueError) as exc:' in main_src and 'serve_command(client' in main_src,
          'V2 dt_source\'s main() catches ValueError around serve_command: the helper lives on')
    # V3 psutil where the helper runs: requirements.txt (a run from source) and every build script's hidden imports
    req = (ROOT / 'requirements.txt').read_text('utf-8')

    def build_text(name):
        # 2026-12-10 (Linux support): build_mac.sh and build_linux.sh run tools/build_unix.sh, which holds the one list
        # for both (HIDDEN='...') and gives every name in it to --hidden-import. For them: that list, written out.
        t = (ROOT / name).read_text('utf-8') if (ROOT / name).is_file() else ''
        if re.search(r'(?m)^exec /bin/sh tools/build_unix\.sh "\$@"$', t):
            u = (ROOT / 'tools' / 'build_unix.sh').read_text('utf-8')
            m = re.search(r"(?m)^HIDDEN='([^']*)'$", u)
            loop = re.search(r'for m in \$HIDDEN; do\s+set -- "\$@" --hidden-import "\$m"\s+done', u)
            t = ' '.join('--hidden-import ' + x for x in m.group(1).split()) if m and loop else ''
        return t
    scripts = {n: build_text(n) for n in ('build_mac.sh', 'build_linux.sh', 'build.bat', 'update_app.ps1')}
    missing = [n for n, t in scripts.items() if not re.search(r"--hidden-import['\"]?,?\s*['\"]?psutil\b", t)]
    check(re.search(r'(?m)^psutil\b', req) and not missing, 'V3 psutil: in requirements.txt and hidden-imported by build_mac.sh, '
          'build_linux.sh, build.bat and update_app.ps1', missing)
    # V4 app.py: such a PS5 that does not come over IPv4 either: the upload waits on, with hint no_ipv6 (IPv6 has to be on)
    seen = []

    def lines():
        for x in ("[tcp] connection from ('192.0.2.7', 50000)", '[dt] ' + ONLY_V4, ASKED_V4 % 0x91, '[cmd] session ended: ...'):
            yield x
            seen.append((app.JOB['stage'], app.JOB['hint']))
    app.spawn = lambda args, env=None, stdin_text=None: FakeProc(lines())
    c, lib, up = app_setup(app)
    try:
        app._send_upload(c, lib, up)
        end = 'returned'
    except app.Fail as e:
        end = e.code
    logged = [x['m'] for x in app.JOB['log'] if x['m'].startswith('[compat]')]
    check(seen == [('console_connected', None)] * 3 + [('waiting_console', 'no_ipv6')] and logged == [ONLY_V4, ASKED_V4 % 0x91] and end == 'upload_failed',
          'V4 _send_upload, such a PS5 does not come over IPv4 either: it waits on with hint no_ipv6; both lines in Show details', (seen, logged, end))


# ================= K: keys =================
def t_keys(old, new, oracle):
    s6 = socket.socket(socket.AF_INET6, socket.SOCK_STREAM)
    try:
        cv, sv = os.urandom(16), os.urandom(16)
        k = oracle_key(cv + sv)
        n = len(oracle.asked)
        got = new.derive_session(s6, '127.0.0.1', oracle.port, cv, sv)
        check(got == (k[:16], k[16:32], k[32:36], k[36:40]) and oracle.asked[n:] == [cv + sv],
              'K1 derive_session: an IPv6 socket gets the key service\'s keys (asked with the client and server values)')
        n = len(oracle.asked)
        check(old.derive_session(s6, '127.0.0.1', oracle.port, cv, sv) == derive_keys(cv, sv) and len(oracle.asked) == n,
              'K1 control: 0.3.1 gave an IPv6 socket the fixed local key without asking')
        new.LOCAL_PSK = True
        try:
            check(new.derive_session(s6, '127.0.0.1', oracle.port, cv, sv) == derive_keys(cv, sv) and len(oracle.asked) == n,
                  'K1 the fixed local key only with LOCAL_PSK (dt_source --ipv6, a research mode the editor never starts)')
        finally:
            new.LOCAL_PSK = False
    finally:
        s6.close()
    # the IPv6 data channel opened for the extended reply (X), and a new one if X did not get that far
    port6 = X_STATE.get('ipv6_port') or data_listener(new, socket.AF_INET6, oracle)
    n = len(oracle.asked)
    recs, asked, err = data_session('::1', port6)
    want = [struct.pack('<BBHIQ', 0xB5, 3, 0x140, 0, 0), struct.pack('<I', 0x35525547) + GRPU[:12] + GRPU[16:],
            bytes(4), struct.pack('<BBHIQ', 0xB3, 4, 0x140, 0, 0)]
    check(err is None and recs == want and oracle.asked[n:] == [asked],
          'K2 IPv6 data channel on ::1: the PC asks the key service, then answers 0xB5 and 0xB3 with its keys', (err, len(recs)))
    check(any(x.startswith('[data] completion:') for x in new.LINES) and not any('InvalidTag' in x for x in new.LINES),
          'K2 the PC read the PS5\'s first record with those keys (no InvalidTag)')
    # control: 0.3.1 on the same kind of channel
    del old.LINES[:]
    port_old6 = data_listener(old, socket.AF_INET6, oracle)
    n = len(oracle.asked)
    recs, asked, err = data_session('::1', port_old6)
    wait_for(lambda: any('connection ended' in x for x in old.LINES), 5)
    check(err is not None and recs == [] and len(oracle.asked) == n and any('InvalidTag' in x for x in old.LINES),
          'K3 control: 0.3.1\'s IPv6 data channel (fixed local key) cannot read the PS5\'s records (InvalidTag), no key asked')
    # IPv4: 0.3.1 and this tree answer the same session byte for byte, with the key service's keys; the IPv4 listener of this
    # tree shares its port number with an IPv6 one on ::1 (as 1005 and [::]:1005 do in a transfer)
    port4_old = data_listener(old, socket.AF_INET, oracle)
    port4_new = data_listener(new, socket.AF_INET, oracle)
    port_both = free_port(socket.AF_INET, '127.0.0.1')
    try:
        data_listener(new, socket.AF_INET, oracle, port_both)
        data_listener(new, socket.AF_INET6, oracle, port_both)
        both = True
    except OSError as e:
        both = repr(e)
    check(both is True, 'K4 an IPv4 (127.0.0.1) and an IPv6 (::1) data listener on the same port number', both)
    n = len(oracle.asked)
    a, a_asked, a_err = data_session('127.0.0.1', port4_old)
    b, b_asked, b_err = data_session('127.0.0.1', port4_new)
    check(a_err is None and b_err is None and a == b == want and oracle.asked[n:] == [a_asked, b_asked],
          'K4 IPv4 data channel: this tree answers byte for byte as 0.3.1, both with the key service\'s keys', (a_err, b_err))


# ================= A: app.py =================
class FakeProc:
    def __init__(self, lines):
        self.stdout, self.pid = lines, 0

    def poll(self):
        return 0


def app_setup(app):
    host_id = 'A1B2C3D4E5F6'
    app.STATE['console'] = {'host': '127.0.0.1', 'name': 'Test PS5', 'hostId': host_id, 'firmware': '14230000',
                            'ps5Pro': bool(app.console_settings(host_id).get('ps5Pro'))}
    sess = app.console_dir() / 'sessions' / 'test'
    (sess / 'lib' / 'Saves' / '1a2b3c4d' / 'PPSA01547').mkdir(parents=True, exist_ok=True)
    (sess / 'upload').mkdir(parents=True, exist_ok=True)
    app.STATE.update(session=str(sess), user={'id': '1a2b3c4d', 'name': 'tester'}, entryId=1, title='PPSA01547')
    app.JOB.update(id=app.JOB['id'] + 1, kind='upload', status='running', stage='preparing', hint=None, log=[], error=None)
    return app.STATE['console'], sess / 'lib', sess / 'upload'


def t_app(app, new, oracle):
    host_id = 'A1B2C3D4E5F6'
    app.save_console_settings(host_id, ps5Pro=True)       # a console saved with the old switch on (temp data folder)
    calls, seen = [], {}
    no6, ended = ASKED_V4 % 0x91, '[cmd] session ended: connection closed after 0/24 bytes'
    orig = '[compat] power request 0x91: original reply, data over IPv4'

    def lines():
        yield "[tcp] connection from ('192.0.2.7', 50000)"
        seen['connected'] = (app.JOB['stage'], app.JOB['hint'])
        yield ONLY_V4
        yield no6
        yield ended
        seen['no_ipv6'] = (app.JOB['stage'], app.JOB['hint'], [x['m'] for x in app.JOB['log']])
        yield "[tcp] connection from ('192.0.2.7', 50001)"
        seen['again'] = (app.JOB['stage'], app.JOB['hint'])
        yield '[dt] ' + orig                        # the helper's "[dt] " prompt can share a line: Show details drops it
        yield '[data] GFP5 id=1 type=2 path=x size=1'
        yield '[data] GFP5 file complete id=1 bytes=1'
        yield '[cmd] response complete cmd=0xb3'
        yield '[cmd] response complete cmd=0x94'

    def spawn(args, env=None, stdin_text=None):
        calls.append((list(args), dict(env or {})))
        return FakeProc(lines())
    app.spawn = spawn
    c, lib, up = app_setup(app)
    check(c['ps5Pro'] is True, 'A0 the console\'s saved ps5Pro (on) is still read for the old page\'s switch')
    try:
        app._send_upload(c, lib, up)
        end = 'returned'
    except app.Fail as e:
        end = e.code
    args, env = calls[0] if calls else (None, {})
    check(args == ['poc.dt_source'] and 'DT_PS5_PRO' not in env and env.get('DT_PORT') == '1004',
          'A1 _send_upload starts poc.dt_source with no arguments (no --ipv6) and no DT_PS5_PRO, although ps5Pro is saved on', (args, sorted(env)))
    check(seen.get('no_ipv6', (None,))[:2] == ('waiting_console', 'no_ipv6') and no6 in seen['no_ipv6'][2],
          'A2 no IPv6 here and the PS5 did not come over IPv4: in Show details, hint no_ipv6, back to waiting for the PS5', seen.get('no_ipv6', (None, None))[:2])
    check(seen.get('again') == ('console_connected', None), 'A2 the PS5 comes again: the hint goes', seen.get('again'))
    logged = [x['m'] for x in app.JOB['log'] if x['m'].startswith('[compat]')]
    check(end == 'returned' and logged == [ONLY_V4, no6, orig], 'A3 Show details: the way and the reply of each power request; the upload still finishes', (end, logged))
    # /api/ps5pro, as the old page sends it: still answers, still changes nothing for transfers
    from http.server import ThreadingHTTPServer
    import http.client
    srv = ThreadingHTTPServer(('127.0.0.1', 0), app.H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        answers = []
        for on in (True, False, True):
            h = http.client.HTTPConnection('127.0.0.1', srv.server_address[1], timeout=10)
            h.request('POST', '/api/ps5pro', body=json.dumps({'on': on}), headers={'Content-Type': 'application/json'})
            r = h.getresponse()
            data = json.loads(r.read() or b'{}')
            answers.append((r.status, (data.get('console') or {}).get('ps5Pro')))
            h.close()
    finally:
        srv.shutdown()
        srv.server_close()
    check(answers == [(200, True), (200, False), (200, True)] and len(calls) == 1,
          'A4 /api/ps5pro (the old page\'s switch) still answers 200 with the state, and starts nothing', answers)
    calls.clear()
    c, lib, up = app_setup(app)
    try:
        app._send_upload(c, lib, up)
    except app.Fail:
        pass
    check(calls and 'DT_PS5_PRO' not in calls[0][1], 'A4 after the switch was turned on: still no DT_PS5_PRO for the helper')


def ports_free(base):
    socks = []
    try:
        for port in (base, base + 1):
            s = socket.socket()
            socks.append(s)
            s.bind(('0.0.0.0', port))
            s.listen(1)
        u = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        socks.append(u)
        if os.name == 'nt':
            u.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        u.bind(('0.0.0.0', base + 2))
        return True
    except OSError:
        return False
    finally:
        for s in socks:
            s.close()


def t_real_helper(app, new, oracle, real_spawn):
    """A real dt_source helper, started by app.spawn through _send_upload (its ports moved to 44104-44106), and the fake PS5
    on 127.0.0.1. The loopback adapter has no link-local IPv6 address, so a PS5 asking for IPv6 gets the IPv4 one there."""
    if os.name != 'nt':
        skip('A5-A7', 'Windows only (job objects)')
        return
    import psutil
    lo = [a for addrs in psutil.net_if_addrs().values() if any(x.address.split('%')[0] == '127.0.0.1' for x in addrs) for a in addrs]
    if any(a.family == socket.AF_INET6 and ipaddress.ip_address(a.address.split('%')[0]).is_link_local for a in lo):
        skip('A5-A7', 'the loopback adapter has a link-local IPv6 address on this PC')
        return
    if not check(ports_free(P), 'A5 the spare ports %d-%d are free' % (P, P + 2)):
        return
    app.PS5_TCP, app.PS5_UDP = (P, P + 1), (P + 2,)
    app.CLEANUP_SCOPE = lambda proc: False              # the editor's cleanup may end nothing here
    seen = {}

    def spawn(args, env=None, stdin_text=None):
        seen['args'], seen['env'] = list(args), dict(env or {})
        env = dict(env or {}, DT_PORT=str(P), DT_DATA_PORT=str(P + 1), DT_DISCOVERY_PORT=str(P + 2))
        if {env['DT_PORT'], env['DT_DATA_PORT'], env['DT_DISCOVERY_PORT']} & {'1004', '1005', '1006'}:
            raise RuntimeError('refusing a PS5 port')
        seen['p'] = real_spawn(args, env=env, stdin_text=stdin_text)
        return seen['p']
    app.spawn = spawn
    c, lib, up = app_setup(app)
    res = {}

    def run():
        try:
            app._send_upload(c, lib, up)
            res['end'] = 'returned'
        except app.Fail as e:
            res['end'] = e.code
        except Exception as e:
            res['end'] = repr(e)
    t = threading.Thread(target=run, daemon=True)
    t.start()
    log = up / 'dt-source.log'
    text = lambda: log.read_text('utf-8', 'replace') if log.is_file() else ''
    try:
        up_ok = wait_for(lambda: ('source listening on %d' % P) in text() and ('listening on UDP %d' % (P + 2)) in text(), 30)
        if not check(up_ok, 'A5 the helper listens on %d (TCP) and %d (UDP)' % (P, P + 2), text()[-600:]):
            return
        check(seen['args'] == ['poc.dt_source'] and 'DT_PS5_PRO' not in seen['env'] and seen['env'].get('DT_ORACLE_PORT') == str(oracle.port),
              'A5 started without DT_PS5_PRO (ps5Pro saved on), keys from the (fake) key service')
        n = len(oracle.asked)
        try:
            with socket.create_connection(('127.0.0.1', P), timeout=15) as s:
                ch = command_hello(s)
                got = ask(ch, 0x93, 6, 0x140, synthetic(3, FLAG, seed=11))[-1]
        except Exception as e:
            got = repr(e).encode()
        ok = wait_for(lambda: app.JOB.get('hint') == 'no_ipv6', 10)
        check(ok and len(got) == 72 and got[48:64] == V4_HERE and app.JOB['stage'] == 'waiting_console' and len(oracle.asked) == n + 1,
              'A6 a PS5 asking for IPv6 over an adapter without it: the IPv4 address; it leaves without coming: the job waits again with hint no_ipv6',
              (got[:40], app.JOB['stage'], app.JOB['hint']))
        with socket.create_connection(('127.0.0.1', P), timeout=15) as s:
            ch = command_hello(s)
            recs = ask(ch, 0x93, 6, 0x140, synthetic(3, bytes(4), seed=12))
        reply = recs[-1] if recs else b''
        ok = wait_for(lambda: any('original reply' in x['m'] for x in app.JOB['log']), 10)
        logged = [x['m'] for x in app.JOB['log'] if x['m'].startswith('[compat]')]
        check(ok and len(reply) == 72 and struct.unpack_from('<H', reply, 16)[0] == 1 and reply[48:60] == bytes(10) + b'\xff\xff'
              and app.JOB['hint'] is None,
              'A7 then an owner-like PS5 (hardware 3, 00000000): the original reply, data over IPv4, the hint gone')
        check(logged == [ONLY_V4, ASKED_V4 % 0x93, '[compat] power request 0x93: original reply, data over IPv4']
              and all(LINE.match(x) or WAY.match(x) for x in logged) and not any(PRIVATE.search(x) for x in logged),
              'A7 Show details: the reply of each power request, no addresses or IDs', logged)
    finally:
        app.kill_proc()
        t.join(30)
        app.spawn = real_spawn
    check(res.get('end') == 'upload_failed' and seen.get('p') is not None and seen['p'].poll() is not None,
          'A7 the helper is ended by kill_proc(); the upload stops as "upload_failed"', res)


def t_no_adapters_helper(app, oracle, real_spawn):
    """A real dt_source helper (app.spawn through _send_upload, ports 44104-44106) that cannot import psutil (a stand-in
    module first on its PYTHONPATH raises ModuleNotFoundError), and a PS5 asking for IPv6: since 0.9.2 it gets this PC's own
    IPv4 address (no reply before, and the upload ended); the helper lives on and the upload waits on."""
    if os.name != 'nt':
        skip('A8', 'Windows only (job objects)')
        return
    if not check(ports_free(P), 'A8 the spare ports %d-%d are free' % (P, P + 2)):
        return
    fake = TMP / 'no-psutil'
    fake.mkdir(exist_ok=True)
    (fake / 'psutil.py').write_text('raise ModuleNotFoundError("No module named \'psutil\' (test stand-in)", name="psutil")\n', 'utf-8')
    app.PS5_TCP, app.PS5_UDP = (P, P + 1), (P + 2,)
    app.CLEANUP_SCOPE = lambda proc: False
    seen = {}

    def spawn(args, env=None, stdin_text=None):
        env = dict(env or {}, DT_PORT=str(P), DT_DATA_PORT=str(P + 1), DT_DISCOVERY_PORT=str(P + 2), PYTHONPATH=str(fake),
                   PYTHONDONTWRITEBYTECODE='1')
        if {env['DT_PORT'], env['DT_DATA_PORT'], env['DT_DISCOVERY_PORT']} & {'1004', '1005', '1006'}:
            raise RuntimeError('refusing a PS5 port')
        seen['p'] = real_spawn(args, env=env, stdin_text=stdin_text)
        return seen['p']
    app.spawn = spawn
    c, lib, up = app_setup(app)
    res = {}

    def run():
        try:
            app._send_upload(c, lib, up)
            res['end'] = ('returned', '')
        except app.Fail as e:
            res['end'] = (e.code, e.detail)
        except Exception as e:
            res['end'] = (repr(e), '')
        res['alive'] = seen.get('p') is not None and seen['p'].poll() is None      # the helper, when the upload ended
    t = threading.Thread(target=run, daemon=True)
    t.start()
    log = up / 'dt-source.log'
    text = lambda: log.read_text('utf-8', 'replace') if log.is_file() else ''
    try:
        up_ok = wait_for(lambda: ('source listening on %d' % P) in text() and ('listening on UDP %d' % (P + 2)) in text(), 30)
        if not check(up_ok, 'A8 the helper (no psutil) listens on %d (TCP) and %d (UDP)' % (P, P + 2), text()[-600:]):
            return
        n = len(oracle.asked)
        try:
            with socket.create_connection(('127.0.0.1', P), timeout=15) as s:
                ch = command_hello(s)
                got = ask(ch, 0x93, 6, 0x140, synthetic(3, FLAG, seed=13))[-1]
        except Exception as e:
            got = repr(e).encode()
        ok = wait_for(lambda: app.JOB.get('hint') == 'no_ipv6', 15)
        check(len(got) == 72 and got[48:64] == V4_HERE and ok and app.JOB['stage'] == 'waiting_console' and len(oracle.asked) == n + 1
              and 'end' not in res and seen['p'].poll() is None,
              'A8 a PS5 asking for IPv6, this PC\'s adapters unreadable: this PC\'s own IPv4 address; the helper still runs and the upload waits on',
              (got[:40], app.JOB['stage'], app.JOB['hint'], res.get('end')))
        logged = [x['m'] for x in app.JOB['log'] if x['m'].startswith('[compat]')]
        check(logged == [ONLY_V4, ASKED_V4 % 0x93], 'A8 Show details: its [compat] lines', logged)
        check('[cmd] session ended' in text() and 'Traceback' not in text(),
              'A8 the helper\'s log: the session ended, no traceback', text()[-400:])
    finally:
        app.kill_proc()
        t.join(30)
        app.spawn = real_spawn
    check(seen.get('p') is not None and seen['p'].poll() is not None, 'A8 the helper is ended by kill_proc()')


# ================= main =================
def main():
    t0 = time.monotonic()
    keep = '--keep' in sys.argv[1:]
    old, new = load(OLD_SOURCE, 'dt_source_031'), load(NEW_SOURCE, 'dt_source_032')
    oracle = Oracle()
    import app
    app.DATA = TMP / 'data'                             # never the editor's real data folder
    app.DATA.mkdir(parents=True)
    app.AXO_TOKEN = ''
    app.G.server = 'http://127.0.0.1:9'                 # nothing here may reach GarlicSaves
    app.same_subnet = lambda host: True
    app.run_tool = lambda args, timeout=120: ''         # no metadata build: the transfer library is not used here
    app.relay = lambda: types.SimpleNamespace(port=oracle.port)
    app.CLEANUP_SCOPE = lambda proc: False
    real_spawn = app.spawn
    try:
        for name, fn in (('C code', t_code), ('S made-up requests', lambda: t_synthetic(old, new, oracle)),
                         ('R logged requests', lambda: t_replay(old, new, oracle)), ('X extended reply', lambda: t_extended(old, new, oracle)),
                         ('K keys', lambda: t_keys(old, new, oracle)), ('A app.py', lambda: t_app(app, new, oracle)),
                         ('A real helper', lambda: t_real_helper(app, new, oracle, real_spawn)),
                         ('V adapters unreadable (0.3.2 review)', lambda: t_no_adapters(old, new, oracle, app)),
                         ('A real helper without psutil (0.3.2 review)', lambda: t_no_adapters_helper(app, oracle, real_spawn))):
            print('---- ' + name, flush=True)
            t1 = time.monotonic()
            try:
                fn()
            except Exception:
                check(False, '%s raised' % name, traceback.format_exc()[-1500:])
            finally:
                app.spawn = real_spawn
                set_switch(None)
            print('     (%.1f s)' % (time.monotonic() - t1), flush=True)
    finally:
        app.kill_proc()
        if keep:
            print('kept: %s' % TMP)
        else:
            shutil.rmtree(TMP, ignore_errors=True)
    print('%d/%d passed, %d skipped (%.0f s)' % (len(PASSED), len(PASSED) + len(FAILED), len(SKIPPED), time.monotonic() - t0))
    sys.exit(1 if FAILED else 0)


if __name__ == '__main__':
    main()
