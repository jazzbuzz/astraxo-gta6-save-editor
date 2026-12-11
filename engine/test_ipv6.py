r"""Offline test of IPv6 for the upload (0.9.1): engine\ipv6.py, the address the next try gets in vendor\poc\dt_source.py,
and app.py's state.ipv6, hint ipv6_no_data and POST /api/ipv6_on.

  python -I engine/test_ipv6.py

  S  status and adapter_to with made-up network adapters: on, off, not known; off in Windows itself (a made-up registry)
  W  the text Windows gets: Windows PowerShell's own parser reads it without an error, then a plain PowerShell (not as
     administrator) runs it with stand-ins for every command that reads or changes the network or the registry: only the
     right adapter, what is written, and the exit codes 0 / 3 / 1
  T  turn_on: what each answer of Windows becomes (run= is a stand-in)
  N  dt_source.py: which address each IPv6 answer names (ipv6_for_try, other_ipv6, the line in data_server)
  A  app.py: what is remembered per PS5, the hint, state.ipv6, /api/ipv6_on over HTTP on 127.0.0.1, the health check
  H  a real dt_source helper (app.spawn) and the fake PS5 on loopback: it asks for IPv6 and does not come for the data,
     starts again, gets the other address and comes

Nothing here changes this PC's network settings, nothing asks Windows for administrator rights (run_as_admin is replaced
and counted), and nothing reaches a PS5, the LAN or GarlicSaves. Ports 44104-44106 stand in for 1004-1006. The fake PS5, the
fake key service and the made-up adapters are engine\test_ps5pro.py's. A PS5 that really asks for IPv6 was not tested: the
owner's does not. Not part of the build (build_editor.ps1 leaves engine/test_*.py out of its snapshot).
"""
import http.client, ipaddress, json, os, shutil, socket, subprocess, sys, threading, time, traceback, types
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / 'vendor')]
import test_ps5pro as P5                            # its fake PS5, key service and adapters; its main() is not run
from test_ps5pro import FLAG, P, PRIVATE, check, skip, synthetic, wait_for
import ipv6

IP = ipaddress.ip_address
PACKED = lambda a: ipaddress.IPv6Address(a).packed
ADAPTERS = {'Ethernet': ['192.0.2.5', 'fe80::9%7', 'fe80::5%7', 'fd00::5', '2001:db8::5', 'ff02::1'], 'Wi-Fi': ['198.51.100.4'],
            'Loopback Pseudo-Interface 1': ['127.0.0.1', '::1']}
ASKED = []                                          # every time something wanted administrator rights


def no_admin(text, wait=0):
    ASKED.append(text)
    raise OSError('this test never asks Windows')


ipv6.run_as_admin = no_admin
REAL = {k: getattr(ipv6, k) for k in ('own_address', 'adapter_to', 'status', 'turn_on', 'WINDOWS')}


def restore():
    for k, v in REAL.items():
        setattr(ipv6, k, v)


# ================= S: is it on? =================
def t_status():
    win = sys.platform == 'win32'
    real_off = ipv6.off_in_windows
    ipv6.off_in_windows = lambda: False

    def at(own):
        def own_address(host):
            if own is None:
                raise OSError('no route')
            return IP(own)
        ipv6.own_address = own_address
        return P5.with_adapters(ADAPTERS, lambda: ipv6.status('192.0.2.50'))
    try:
        check(at('192.0.2.5') == {'ok': True, 'adapter': 'Ethernet', 'windows': False, 'fix': False},
              'S1 an adapter with a link-local IPv6 address: on, nothing to turn on', at('192.0.2.5'))
        check(at('198.51.100.4') == {'ok': False, 'adapter': 'Wi-Fi', 'windows': False, 'fix': win},
              'S2 the adapter for this PS5 has only IPv4 (another adapter has IPv6): off, and the button can be offered', at('198.51.100.4'))
        none = {'ok': None, 'adapter': None, 'windows': False, 'fix': False}
        check(at('203.0.113.9') == none and at(None) == none, 'S3 no adapter with that address, or no route: not known', (at('203.0.113.9'), at(None)))
        ipv6.off_in_windows = lambda: True
        check(at('198.51.100.4')['windows'] is True and at('192.0.2.5')['windows'] is False,
              'S4 off in Windows itself is said only when the adapter has no address')
        # the same rule as the upload itself: status and dt_source.local_link_local never disagree
        new = P5.load(P5.NEW_SOURCE, 'dt_source_s')
        for own in ('192.0.2.5', '198.51.100.4', '127.0.0.1'):
            try:
                P5.with_adapters(ADAPTERS, lambda: new.local_link_local(P5.FakeSock((own, 1004))))
                upload = True
            except ValueError:
                upload = False
            check(at(own)['ok'] is upload, 'S5 %s: the same answer as the upload helper\'s own rule (%s)' % ({'127.0.0.1': 'loopback'}.get(own, ADAPTERS and
                  next(n for n, a in ADAPTERS.items() if own in a)), upload))
    finally:
        restore()
        ipv6.off_in_windows = real_off
    check(str(ipv6.own_address('127.0.0.1')) == '127.0.0.1', 'S6 own_address: the route\'s own address')
    if not win:
        skip('S7', 'Windows only (registry)')
        return
    reg, seen = types.ModuleType('winreg'), []

    class Key:
        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

    def query(value):
        def q(key, name):
            seen.append(name)
            if value is None:
                raise FileNotFoundError(2, 'no such value')
            return value, 4
        return q
    reg.HKEY_LOCAL_MACHINE = 1
    reg.OpenKey = lambda root, path: seen.append(path) or Key()
    real = sys.modules.get('winreg')
    sys.modules['winreg'] = reg
    got = {}
    try:
        for v in (None, 0, 0x01, 0x20, 0x10, 0x11, 0xFF, 0xFFFFFFFF, 'text'):
            reg.QueryValueEx = query(v)
            got[v] = ipv6.off_in_windows()
    finally:
        if real is None:
            sys.modules.pop('winreg', None)
        else:
            sys.modules['winreg'] = real
    check(got == {None: False, 0: False, 0x01: False, 0x20: False, 0x10: True, 0x11: True, 0xFF: True, 0xFFFFFFFF: True, 'text': False}
          and set(seen) == {ipv6.KEY, 'DisabledComponents'}, 'S7 off in Windows itself: only with the adapters\' bit (0x10) set', got)


# ================= W: the text Windows gets =================
ETH = "Ether[net] '2'"                              # a name with the characters PowerShell treats in its own way
COMMANDS = ('Get-NetIPAddress', 'Get-NetAdapter', 'Get-NetAdapterBinding', 'Enable-NetAdapterBinding', 'Get-ItemProperty', 'Set-ItemProperty')
STAND_INS = (
    "function Get-NetIPAddress { param($IPAddress) if ($IPAddress -ne '192.0.2.5') { throw 'no such address' }; foreach ($i in CARDS) { [pscustomobject]@{InterfaceIndex = $i} } }; "
    "function Get-NetAdapter { param($InterfaceIndex) foreach ($i in $InterfaceIndex) { [pscustomobject]@{Name = @{7 = ETH; 9 = 'Wi-Fi'}[[int]$i]} } }; "
    "function Get-NetAdapterBinding { param($ComponentID) foreach ($n in 'Wi-Fi', ETH, 'VPN') { [pscustomobject]@{Name = $n; ComponentID = $ComponentID} } }; "
    "function Enable-NetAdapterBinding { process { if (REFUSE) { throw 'access denied' }; [Console]::WriteLine('enable|' + $_.Name + '|' + $_.ComponentID) } }; "
    "function Get-ItemProperty { param($LiteralPath) [pscustomobject]@{DisabledComponents = VALUE} }; "
    "function Set-ItemProperty { param($LiteralPath, $Name, $Value) [Console]::WriteLine('set|' + $LiteralPath + '|' + $Name + '|' + $Value) }; "
    "foreach ($n in NAMES) { $c = Get-Command $n; if ($c.CommandType -ne 'Function' -or $c.Module) { exit 99 } }; ")


def powershell(text, stdin=None):
    exe = os.path.join(os.environ.get('SystemRoot') or r'C:\Windows', 'System32', 'WindowsPowerShell', 'v1.0', 'powershell.exe')
    r = subprocess.run([exe, '-NoProfile', '-NonInteractive', '-Command', text], input=stdin, capture_output=True, text=True, timeout=90,
                       creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
    return r.returncode, [x for x in r.stdout.splitlines() if x.strip()], r.stderr


def t_text():
    text = ipv6.command('192.0.2.5')
    for bad in ("192.0.2.5'; Remove-Item x; '", 'fe80::1', '', None, 'Ethernet'):
        try:
            ipv6.command(bad)
            check(False, 'W1 command(%r) must be refused' % (bad,))
        except ValueError:
            pass
    check('"' not in text and '%' not in text and '\n' not in text and text.count('192.0.2.5') == 1 and len(text) < 2000,
          'W1 the text: only an IPv4 address goes into it; no double quote, one line, %d characters' % len(text), text)
    if sys.platform != 'win32':
        skip('W2-W3', 'Windows PowerShell only')
        return
    parse = ("$t = $null; $e = $null; $a = [System.Management.Automation.Language.Parser]::ParseInput([Console]::In.ReadToEnd(), [ref]$t, [ref]$e); "
             "[Console]::WriteLine('errors=' + $e.Count); $a.FindAll({ param($x) $x -is [System.Management.Automation.Language.CommandAst] }, $true) | "
             "ForEach-Object { [Console]::WriteLine('cmd=' + $_.GetCommandName()) }")
    code, out, err = powershell(parse, stdin=text)
    names = {x[4:] for x in out if x.startswith('cmd=')}
    ok = check(code == 0 and out[:1] == ['errors=0'] and names == set(COMMANDS) | {'Where-Object'},
               'W2 PowerShell\'s own parser: no error, and no command but the six and Where-Object', (code, out, err[:300]))
    if not ok:
        return                                      # never run a text that holds a command this test does not stand in for
    q = "'" + ETH.replace("'", "''") + "'"

    def run(value, own='192.0.2.5', refuse='$false', cards='7'):
        stand = (STAND_INS.replace('ETH', q).replace('VALUE', value).replace('REFUSE', refuse).replace('CARDS', cards)
                 .replace('NAMES', ', '.join("'%s'" % n for n in COMMANDS)))
        return powershell(stand + ipv6.command(own))[:2]
    on, key = 'enable|%s|ms_tcpip6' % ETH, 'set|HKLM:\\SYSTEM\\CurrentControlSet\\Services\\Tcpip6\\Parameters|DisabledComponents|32'
    got = {v: run(v) for v in ('$null', '0', '1', '32', '16', '255', '-1')}
    check(all(got[v] == (0, [on]) for v in ('$null', '0', '1', '32')),
          'W3 IPv6 off for the adapter only: that adapter\'s binding alone is turned on, the registry stays, exit 0', got)
    check(all(got[v] == (3, [on, key]) for v in ('16', '255', '-1')),
          'W3 off in Windows itself (16, 255, or all bits as PowerShell reads them): the same, DisabledComponents becomes 32, exit 3', got)
    both = run('$null', cards='7, 9')
    check(both == (0, ['enable|Wi-Fi|ms_tcpip6', on]), 'W3 the same address on two adapters (one unplugged): both, and no third', both)
    check(run('255', own='192.0.2.77') == (1, []) and run('255', refuse='$true') == (1, []),
          'W3 an address this PC does not have, or Windows refusing: exit 1, the registry not touched')


# ================= T: what comes of a click =================
def t_turn_on():
    eth = lambda ok: ('Ethernet', IP('192.0.2.5'), ok)

    def turn(looks, code, wait=0.0, windows=True):
        looks, asked = list(looks), []
        ipv6.adapter_to = lambda host: looks.pop(0) if len(looks) > 1 else looks[0]
        ipv6.WINDOWS = windows

        def run(text):
            asked.append(text)
            return code
        try:
            return ipv6.turn_on('192.0.2.50', run=run, wait=wait), asked
        finally:
            restore()
    text = [ipv6.command('192.0.2.5')]
    cases = [('it is on already: Windows is not asked', ([eth(True)], 0), ('on', [])),
             ('the adapter is not known: Windows is not asked', ([None], 0), ('failed', [])),
             ('not Windows: nothing is run', ([eth(False)], 0, 0.0, False), ('failed', [])),
             ('done, and the address comes a moment later', ([eth(False), eth(False), eth(True)], 0, 3.0), ('on', text)),
             ('done, the connection is away for a moment', ([eth(False), None, eth(True)], 0, 3.0), ('on', text)),
             ('done, but no address comes', ([eth(False)], 0), ('none', text)),
             ('it was off in Windows itself', ([eth(False)], 3), ('restart', text)),
             ('... and the address is there at once', ([eth(False), eth(True)], 3), ('on', text)),
             ('the user did not say Yes', ([eth(False)], None), ('refused', text)),
             ('Windows refused', ([eth(False)], 1), ('failed', text)),
             ('an exit code nobody knows', ([eth(False)], 99), ('failed', text))]
    for name, args, want in cases:
        got = turn(*args)
        check(got == want, 'T1 %s: %s' % (name, want[0]), got)


# ================= N: which address the next answer names =================
def t_next_try(oracle):
    new = P5.load(P5.NEW_SOURCE, 'dt_source_091')
    LL = P5.LL
    sock = P5.FakeSock(('192.0.2.5', 1004))
    got = P5.with_adapters(ADAPTERS, lambda: [new.other_ipv6(P5.FakeSock(x)) for x in
                                              (('192.0.2.5', 1004), ('::ffff:192.0.2.5', 1004, 0, 0), ('198.51.100.4', 1004), ('127.0.0.1', 1004), ('203.0.113.9', 1004))])
    others = [PACKED('2001:db8::5'), PACKED('fd00::5')]
    check(got == [others, others, [], [], []], 'N1 other_ipv6: that adapter\'s other IPv6 addresses, a global one before a local one; none elsewhere', got)

    def play(steps, adapters=ADAPTERS):
        """steps: 0x91 / 0x93 power requests, 'data' a data connection. Returns the address each request got."""
        new.IPV6_TRY.update(index=0, waiting=False)
        del new.LINES[:]
        out = []
        for s in steps:
            if s == 'data':
                new.IPV6_TRY['waiting'] = False     # what data_server does (N4)
            else:
                out.append(P5.with_adapters(adapters, lambda: new.ipv6_for_try(sock, s, LL)))
        return out
    good = play([0x91, 'data', 0x93, 'data', 0x91, 'data', 0x93, 'data'])
    check(good == [LL] * 4 and new.LINES == [], 'N2 a PS5 that comes for its data: the link-local address every time, as in 0.9.0')
    bad = play([0x91, 0x91, 'data', 0x93, 'data', 0x91, 'data'])
    check(bad == [LL] + [others[0]] * 3, 'N2 a PS5 that never came: its next start gets the global address, and keeps it once it comes')
    check(new.LINES == ['[compat] this answer names another IPv6 address of this PC: the PS5 did not come for the data'] * 3
          and not PRIVATE.search(new.LINES[0]), 'N2 one line says so each time, with no address in it', new.LINES)
    turns = play([0x91] * 6)
    check(turns == [LL, others[0], LL, others[1], LL, others[0]], 'N2 it never comes: the link-local address and the others by turns')
    check(play([0x91, 0x93]) == [LL, LL], 'N2 only a new start (0x91) moves on')
    alone = {'Ethernet': ['192.0.2.5', 'fe80::5%7'], 'Wi-Fi': ['198.51.100.4', '2001:db8::77']}
    check(play([0x91] * 5, alone) == [LL] * 5 and new.LINES == [], 'N3 no other address on that adapter: always the link-local one, as in 0.9.0')
    new.IPV6_TRY.update(index=0, waiting=True)
    check(P5.without_psutil(lambda: new.ipv6_for_try(sock, 0x91, LL)) == LL, 'N3 the adapters cannot be read: the link-local one')
    # data_server itself: a data connection means the address was good
    new.IPV6_TRY.update(index=1, waiting=True)
    port = P5.data_listener(new, socket.AF_INET6, oracle)
    recs, _, err = P5.data_session('::1', port)
    check(err is None and recs and new.IPV6_TRY == {'index': 1, 'waiting': False}, 'N4 a data connection over IPv6: the address is kept for the next answers',
          (err, new.IPV6_TRY))
    # a PS5 that gets the original reply: nothing of this
    r = P5.command_session(new, [(0x91, 0, 0x140, synthetic(3, bytes(4), seed=21)), (0x93, 6, 0x140, synthetic(2, bytes(4), seed=22))], oracle)
    check(r['error'] is None and new.IPV6_TRY == {'index': 1, 'waiting': False} and not any('another IPv6' in x for x in r['lines']),
          'N5 a PS5 that uses IPv4: this is never asked', (r['error'], new.IPV6_TRY))


# ================= A: app.py =================
HOST_ID = 'A1B2C3D4E5F6'                            # test_ps5pro's made-up console


def t_app(app):
    asked = '[compat] power request 0x91: extended reply, data over IPv6'
    orig = '[compat] power request 0x91: original reply, data over IPv4'
    c, lib, up = P5.app_setup(app)
    kept = lambda: app.console_settings(HOST_ID).get('ipv6')
    app.power_reply_line(asked)
    check(kept() == {'firmware': '14230000', 'need': True}, 'A1 a PS5 that asks for IPv6 is remembered, with its system software', kept())
    app.save_console_settings(HOST_ID, ps5Pro=True)
    app.power_reply_line(orig)
    check(kept() == {'firmware': '14230000', 'need': False} and app.console_settings(HOST_ID).get('ps5Pro') is True,
          'A1 a PS5 that uses IPv4 too, and its other settings stay', app.console_settings(HOST_ID))
    app.power_reply_line('[compat] power request 0x93: extended reply, but no_ipv6: the network adapter this PC uses for the PS5 has no IPv6 address')
    check(kept()['need'] is True and app.JOB['hint'] == 'no_ipv6', 'A1 also when this PC had no address for it (hint no_ipv6)', (kept(), app.JOB['hint']))
    # what state.ipv6 says
    looks = []
    now = {'ok': False, 'adapter': 'Ethernet', 'windows': False, 'fix': True}
    ipv6.status = lambda host: looks.append(host) or dict(now)
    app.IPV6.update(host=None, t=0.0, v=None, busy=False, last=None)
    v = app.ipv6_view()
    check(v == dict(now, need=True, busy=False, last=None) and looks == [c['host']], 'A2 state.ipv6: the adapter, and that this PS5 needs it', v)
    app.ipv6_view()
    check(len(looks) == 1, 'A2 the page asks every second: the adapters are read at most every %.0f s' % app.IPV6_FRESH, len(looks))
    c['firmware'] = '15000000'
    check(app.ipv6_view()['need'] is None, 'A2 after a system update of the PS5 it is not known again')
    c['firmware'] = '14230000'
    app.IPV6.update(last='refused')
    app.STATE['console'] = dict(c, host='192.0.2.60', hostId='0A0B0C0D0E0F')
    v = app.ipv6_view()
    check(v['need'] is None and v['last'] is None and looks[-1] == '192.0.2.60', 'A2 another PS5: looked at anew, the last click forgotten', (v, looks))
    app.STATE['console'] = None
    check(app.ipv6_view() is None, 'A2 no PS5 chosen: nothing')
    app.STATE['console'] = c
    # the upload: the hint
    seen = []

    def lines(*rows):
        def gen():
            for r in rows:
                yield r
                seen.append((app.JOB['stage'], app.JOB['hint']))
        return gen
    connect, ended = "[tcp] connection from ('192.0.2.7', 50000)", '[cmd] session ended: connection closed after 0/24 bytes'
    data, other = "[data] connection from ('fe80::7', 50001, 0, 7)", '[compat] this answer names another IPv6 address of this PC: the PS5 did not come for the data'
    tail = ['[data] GFP5 id=1 type=2 path=x size=1', '[data] GFP5 file complete id=1 bytes=1', '[cmd] response complete cmd=0xb3', '[cmd] response complete cmd=0x94']

    def upload(*rows):
        del seen[:]
        c2, lib2, up2 = P5.app_setup(app)
        gen = lines(*rows, *tail)
        app.spawn = lambda args, env=None, stdin_text=None: P5.FakeProc(gen())
        try:
            app._send_upload(c2, lib2, up2)
            return 'returned'
        except app.Fail as e:
            return e.code
    end = upload(connect, asked, '[cmd] response complete cmd=0x91', ended, connect, other, '[dt] ' + asked, data, ended, connect)
    check(end == 'returned' and seen[3] == ('waiting_console', 'ipv6_no_data'), 'A3 it took the IPv6 answer and left without coming: hint ipv6_no_data, the upload waits on', (end, seen[:4]))
    check(seen[4] == ('console_connected', None) and all(h is None for _, h in seen[4:]), 'A3 the PS5 starts again: the hint goes; it comes for the data: no hint', seen[4:])
    logged = [x['m'] for x in app.JOB['log'] if x['m'].startswith('[compat]')]
    check(logged == [asked, other, asked], 'A3 Show details says when another address is tried', logged)
    end = upload(connect, asked, ended, data)
    check(end == 'returned' and seen[2][1] == 'ipv6_no_data' and all(h is None for _, h in seen[3:]), 'A3 its data connection is seen a moment later: the hint goes', seen)
    end = upload(connect, orig, '[cmd] response complete cmd=0x91', ended)
    check(end == 'returned' and all(h is None for _, h in seen), 'A3 a PS5 that uses IPv4 and leaves: no such hint, as before', seen)
    end = upload(connect, asked, data, *tail[:2], ended)
    check(end == 'returned' and all(h is None for _, h in seen), 'A3 a connection lost after files came: no such hint', seen)


def t_button(app):
    from http.server import ThreadingHTTPServer
    c, lib, up = P5.app_setup(app)
    srv = ThreadingHTTPServer(('127.0.0.1', 0), app.H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()

    def call(method, path, body=None):
        h = http.client.HTTPConnection('127.0.0.1', srv.server_address[1], timeout=20)
        h.request(method, path, body=None if body is None else json.dumps(body), headers={'Content-Type': 'application/json'})
        r = h.getresponse()
        out = json.loads(r.read() or b'{}')
        h.close()
        return r.status, out
    now = {'ok': False, 'adapter': 'Ethernet', 'windows': False, 'fix': True}
    ipv6.status = lambda host: dict(now)
    go, started, result = threading.Event(), [], ['on']

    def turn_on(host):
        started.append(host)
        go.wait(20)
        if isinstance(result[0], Exception):
            raise result[0]
        if result[0] == 'on':
            now.update(ok=True, fix=False)
        return result[0]
    ipv6.turn_on = turn_on
    app.IPV6.update(host=None, t=0.0, v=None, busy=False, last=None)
    try:
        code, st = call('GET', '/api/state')
        check(code == 200 and st['ipv6']['ok'] is False and st['ipv6']['fix'] is True and st['ipv6']['busy'] is False, 'A4 /api/state has it', st.get('ipv6'))
        check(app.JOB['status'] == 'running', 'A4 an upload is waiting for the PS5 meanwhile')
        check('/api/ipv6_on' in app.PHONE_ONLY_PC, 'A4 not from the phone page: Windows asks on the PC')
        t0 = time.monotonic()
        code, st = call('POST', '/api/ipv6_on', {})
        took = time.monotonic() - t0
        check(code == 200 and st['ipv6']['busy'] is True and st['ipv6']['last'] is None and took < 5, 'A4 a click answers at once (%.1f s), while Windows asks the user' % took, st.get('ipv6'))
        code, st = call('POST', '/api/ipv6_on', {})
        check(code == 200 and st['ipv6']['busy'] is True and len(started) == 1, 'A4 a second click asks Windows no second time', started)
        now.update(ok=None, adapter=None, fix=False)    # the connection is away while Windows changes it
        app.IPV6['t'] -= 60
        st = call('GET', '/api/state')[1]['ipv6']
        check(st['ok'] is False and st['fix'] is True and st['adapter'] == 'Ethernet', 'A4 meanwhile the page keeps what it showed', st)
        now.update(ok=False, adapter='Ethernet', fix=True)
        go.set()
        ok = wait_for(lambda: not app.IPV6['busy'], 10)
        st = call('GET', '/api/state')[1]['ipv6']
        check(ok and st['ok'] is True and st['last'] == 'on' and st['busy'] is False, 'A4 then it is on, and the page sees it', st)
        for r, want in (('restart', 'restart'), ('refused', 'refused'), ('none', 'none'), ('failed', 'failed'), (OSError('no PowerShell'), 'failed')):
            result[0] = r
            now.update(ok=False, fix=True)
            call('POST', '/api/ipv6_on', {})
            wait_for(lambda: not app.IPV6['busy'], 10)
            st = call('GET', '/api/state')[1]['ipv6']
            check(st['last'] == want and st['busy'] is False and st['ok'] is False, 'A4 %s: the page gets "%s"' % (r if isinstance(r, str) else 'it could not be started', want), st)
        check(started == [c['host']] * 6, 'A4 always for the PS5 in use', started)
        app.STATE['console'] = None
        code, out = call('POST', '/api/ipv6_on', {})
        check(code >= 400 and 'no_console' in json.dumps(out) and len(started) == 6, 'A4 no PS5 chosen: refused', (code, out))
        app.STATE['console'] = c
        # the health check (nothing leaves this PC: GarlicSaves and the PS5 are stand-ins)
        app.G.reachable, app.probe_host = (lambda: True), (lambda host: None)
        app.IPV6.update(host=None, v=None)

        def line(need, **kw):
            now.update(dict(ok=False, fix=True), **kw)
            app.IPV6.update(v=None)
            app.save_console_settings(HOST_ID, ipv6=None if need is None else {'firmware': c['firmware'], 'need': need})
            return next((x for x in app.diagnose() if x['id'] == 'ipv6'), None)
        a, b, d = line(None), line(True), line(True, ok=True)
        check(a and a['status'] == 'warn' and 'PS5 Pro' in a['detail'] and 'Turn on IPv6' in a['fix'], 'A5 health check, off, the PS5 not known yet: a warning that names the button', a)
        check(b and b['status'] == 'warn' and b['detail'].endswith('Your PS5 fetches the save only over IPv6'), 'A5 ... and for a PS5 that asked for it', b)
        check(d and d['status'] == 'ok' and not d['fix'], 'A5 on: ok', d)
        check(line(False) is None and line(None, ok=None) is None, 'A5 a PS5 that uses IPv4, or nothing known: no line')
        order = [x['id'] for x in app.diagnose()]
        line(True)
        order = [x['id'] for x in app.diagnose()]
        check(order.index('network') + 1 == order.index('ipv6'), 'A5 it stands after "Same network as the PS5"', order)
    finally:
        go.set()
        srv.shutdown()
        srv.server_close()
        restore()


# ================= H: the real helper, from the first try to the second =================
def t_helper(app, oracle, real_spawn):
    if os.name != 'nt':
        skip('H', 'Windows only (job objects)')
        return
    if not check(P5.ports_free(P), 'H1 the spare ports %d-%d are free' % (P, P + 2)):
        return
    first, second = 'fe80::1:2:3:4', '2001:db8::5'  # made-up addresses: only bytes in a reply
    fake = P5.TMP / 'ipv6-psutil'
    fake.mkdir(exist_ok=True)
    (fake / 'psutil.py').write_text(
        'import socket, types\n'
        'def net_if_addrs():\n'
        '    row = lambda f, a: types.SimpleNamespace(family=f, address=a)\n'
        '    return {"Test": [row(socket.AF_INET, "127.0.0.1"), row(socket.AF_INET6, "%s%%7"), row(socket.AF_INET6, "%s")]}\n' % (first, second), 'utf-8')
    app.PS5_TCP, app.PS5_UDP = (P, P + 1), (P + 2,)
    app.CLEANUP_SCOPE = lambda proc: False
    seen, res = {}, {}

    def spawn(args, env=None, stdin_text=None):
        env = dict(env or {}, DT_PORT=str(P), DT_DATA_PORT=str(P + 1), DT_DISCOVERY_PORT=str(P + 2), PYTHONPATH=str(fake), PYTHONDONTWRITEBYTECODE='1')
        if {env['DT_PORT'], env['DT_DATA_PORT'], env['DT_DISCOVERY_PORT']} & {'1004', '1005', '1006'}:
            raise RuntimeError('refusing a PS5 port')
        seen['p'] = real_spawn(args, env=env, stdin_text=stdin_text)
        return seen['p']
    app.spawn = spawn
    c, lib, up = P5.app_setup(app)
    app.save_console_settings(HOST_ID, ipv6=None)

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

    def start(cmd, data=False, seed=31, host_id=HOST_ID):
        """The fake PS5 starts a transfer: the address the PC's reply names, and what its data connection got."""
        with socket.create_connection(('127.0.0.1', P), timeout=20) as s:
            s.settimeout(20)
            ch = P5.command_hello(s)
            body = bytearray(synthetic(3, FLAG, seed=seed))
            body[32:38] = bytes.fromhex(host_id)    # the made-up console of app_setup: dt_source checks it
            reply = P5.ask(ch, cmd, 2, 0x140, bytes(body))[-1]
            got = P5.data_session('::1', P + 1) if data else None
        return str(ipaddress.IPv6Address(reply[56:72])), got
    try:
        if not check(wait_for(lambda: ('source listening on %d' % P) in text() and ('listening on UDP %d' % (P + 2)) in text(), 30),
                     'H1 the helper listens on %d (TCP) and %d (UDP)' % (P, P + 2), text()[-600:]):
            return
        a, _ = start(0x91)
        ok = wait_for(lambda: app.JOB.get('hint') == 'ipv6_no_data', 10)
        check(a == first and ok and app.JOB['stage'] == 'waiting_console', 'H2 the first answer names the link-local address; the PS5 does not come: hint ipv6_no_data',
              (a, app.JOB['stage'], app.JOB['hint']))
        a, got = start(0x91, data=True)
        ok = wait_for(lambda: text().count('[cmd] session ended') >= 2, 10)
        time.sleep(0.3)
        check(a == second and got and got[2] is None and len(got[0]) == 4, 'H3 it starts again: the other address, and the data connection over IPv6 works', (a, got and got[2]))
        check(ok and app.JOB['hint'] is None, 'H3 the hint is gone and stays away', app.JOB['hint'])
        a, _ = start(0x93, data=True)
        check(a == second, 'H3 the next step (0x93) keeps the address that worked', a)
        check((app.console_settings(HOST_ID).get('ipv6') or {}).get('need') is True, 'H3 this PS5 is remembered as one that needs IPv6')
        logged = [x['m'] for x in app.JOB['log'] if x['m'].startswith('[compat]')]
        check(len(logged) == 5 and sum('another IPv6 address' in x for x in logged) == 2 and not any(PRIVATE.search(x) for x in logged),
              'H3 Show details: one line per answer, and when another address is tried; no address or ID', logged)
        app.save_console_settings(HOST_ID, ipv6={'firmware': '14230000', 'need': False})
        n = text().count('does not match the selected console')
        try:
            start(0x91, host_id='0F0E0D0C0B0A')
            got = 'a reply'
        except Exception as e:
            got = type(e).__name__
        ok = wait_for(lambda: text().count('does not match the selected console') > n, 10)
        time.sleep(0.3)
        check(got != 'a reply' and ok and app.JOB['hint'] is None and app.console_settings(HOST_ID)['ipv6']['need'] is False
              and len([x for x in app.JOB['log'] if x['m'].startswith('[compat]')]) == len(logged),
              'H3 another PS5 than the chosen one: refused, and nothing is noted for the chosen one', (got, ok, app.JOB['hint']))
        check('Traceback' not in text(), 'H3 no traceback in the helper\'s log')
    finally:
        app.kill_proc()
        t.join(30)
        app.spawn = real_spawn
    check(res.get('end') == 'upload_failed' and seen.get('p') is not None and seen['p'].poll() is not None, 'H4 the helper is ended by kill_proc()', res)


def main():
    t0 = time.monotonic()
    oracle = P5.Oracle()
    import app
    app.DATA = P5.TMP / 'data'                      # never the editor's real data folder
    app.DATA.mkdir(parents=True)
    app.AXO_TOKEN = ''
    app.G.server = 'http://127.0.0.1:9'             # nothing here may reach GarlicSaves
    app.G.reachable = lambda: True
    app.probe_host = lambda host: None
    app.same_subnet = lambda host: True
    app.run_tool = lambda args, timeout=120: ''
    app.relay = lambda: types.SimpleNamespace(port=oracle.port)
    app.CLEANUP_SCOPE = lambda proc: False
    real_spawn = app.spawn
    try:
        check(app.ipv6 is ipv6, 'A0 app.py uses engine/ipv6.py')
        for name, fn in (('S is it on?', t_status), ('W the text Windows gets', t_text), ('T what comes of a click', t_turn_on),
                         ('N the next try\'s address', lambda: t_next_try(oracle)), ('A app.py', lambda: t_app(app)),
                         ('A the button', lambda: t_button(app)), ('H the real helper', lambda: t_helper(app, oracle, real_spawn))):
            print('---- ' + name, flush=True)
            t1 = time.monotonic()
            try:
                fn()
            except Exception:
                check(False, '%s raised' % name, traceback.format_exc()[-1500:])
            finally:
                app.spawn = real_spawn
                restore()
            print('     (%.1f s)' % (time.monotonic() - t1), flush=True)
        check(not ASKED, 'Windows was never asked for administrator rights', len(ASKED))
    finally:
        app.kill_proc()
        shutil.rmtree(P5.TMP, ignore_errors=True)
    print('%d/%d passed, %d skipped (%.0f s)' % (len(P5.PASSED), len(P5.PASSED) + len(P5.FAILED), len(P5.SKIPPED), time.monotonic() - t0))
    sys.exit(1 if P5.FAILED else 0)


if __name__ == '__main__':
    main()
