# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
r"""Offline test of IPv6 for the upload (0.9.1; automatic since 0.9.2): engine\ipv6.py, the way each try takes in
vendor\poc\dt_source.py, and app.py's ipv6_for_upload, state.ipv6, its hints and POST /api/ipv6_on.

  python -I engine/test_ipv6.py

  S  status and adapter_to with made-up network adapters: on, off, not known; off in Windows itself (a made-up registry)
  W  the text Windows gets: Windows PowerShell's own parser reads it without an error, then a plain PowerShell (not as
     administrator) runs it with stand-ins for every command that reads or changes the network or the registry: only the
     right adapter, what is written, and the exit codes 0 / 3 / 1
  T  turn_on: what each answer of Windows becomes (run= is a stand-in)
  N  dt_source.py: which way each answer to a PS5 that asks for IPv6 takes (data_ways, pick_way), and that a try without a
     data connection ends by itself (watch_data, the line in data_server)
  A  app.py: what is remembered per PS5, the hints, state.ipv6, /api/ipv6_on over HTTP on 127.0.0.1, the health check
  U  app.py: the upload turns IPv6 on by itself (ipv6_for_upload), and when it does not ask Windows
  H  a real dt_source helper (app.spawn) and the fake PS5 on loopback: it asks for IPv6 and does not come over the first two
     ways (it leaves; it waits until the helper ends the try), starts again, and comes over IPv4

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


# ================= N: which way the next answer takes =================
def t_next_try(oracle):
    new = P5.load(P5.NEW_SOURCE, 'dt_source_092')
    LL, WORLD, V4 = PACKED('fe80::5'), PACKED('2001:db8::5'), PACKED('::ffff:192.0.2.5')
    L, G, I = 'link-local', 'global', 'ipv4'
    sock = P5.FakeSock(('192.0.2.5', 1004))
    ways = lambda: [new.data_ways(P5.FakeSock(x)) for x in (('192.0.2.5', 1004), ('::ffff:192.0.2.5', 1004, 0, 0), ('198.51.100.4', 1004), ('127.0.0.1', 1004))]
    got, all3 = P5.with_adapters(ADAPTERS, ways), {I: V4, L: LL, G: WORLD}
    check(got == [all3, all3, {I: PACKED('::ffff:198.51.100.4')}, {I: PACKED('::ffff:127.0.0.1')}],
          'N1 data_ways: of the adapter the PS5 came in on: its lowest link-local, its global IPv6 address (fd00:: is none), and its own IPv4 address', got)
    check(P5.without_psutil(ways)[0] == {I: V4}, 'N1 the adapters cannot be read: IPv4')
    new.ADDRESS_PINNED = True
    check(P5.with_adapters(ADAPTERS, ways)[0][I] == new.DATA_ADDRESS, 'N1 an address given on the command line (--advertise-address) stays')
    new.ADDRESS_PINNED = False

    def play(steps, adapters=ADAPTERS, first=None):
        """steps: 0x91 / 0x93 power requests, 'data' a data connection, 'stall' a try that the helper ended, or other adapters
        from now on. Returns the way each request got."""
        new.DATA_TRY.update(way=None, failed=[], waiting=False, stalled=False)
        del new.LINES[:]
        out = []
        os.environ.pop('DT_DATA_WAY', None)
        if first:
            os.environ['DT_DATA_WAY'] = first
        try:
            for s in steps:
                if s == 'data':
                    new.DATA_TRY['waiting'] = False         # what data_server does (N4)
                elif s == 'stall':
                    new.DATA_TRY['stalled'] = True          # what watch_data does (N3)
                elif isinstance(s, dict):
                    adapters = s
                else:
                    way, address = P5.with_adapters(adapters, lambda: new.pick_way(sock, s))
                    out.append(way if address == all3[way] else address)
                    new.DATA_TRY['waiting'] = True          # what watch_data does (N3)
        finally:
            os.environ.pop('DT_DATA_WAY', None)
        return out
    check(play([0x91, 'data', 0x93, 'data', 0x91, 'data']) == [L] * 3, 'N2 a PS5 that comes for its data: the link-local address every time, as before')
    check(new.LINES == ['[compat] way link-local (this PC has global, ipv4, link-local)'] * 3 and not PRIVATE.search(new.LINES[0]) and P5.WAY.match(new.LINES[0]),
          'N2 one line says so each time, with no address in it', new.LINES)
    check(play([0x91, 0x91, 'data', 0x93, 'data', 0x91]) == [L, G, G, G], 'N2 it never came: its next start gets the global address, and keeps it once it came')
    check(play([0x91] * 7) == [L, G, I, L, G, I, L], 'N2 it never comes: link-local, global, IPv4, and from the start again')
    check(play([0x91, 'stall', 0x91, 0x91, 0x91]) == [L, I, G, L], 'N2 a try that the helper had to end: IPv4 before the global address')
    check(play([0x91, 0x93, 0x93]) == [L] * 3, 'N2 only a new start (0x91) moves on')
    check(play([0x91] * 5, first=G) == [G, L, I, G, L] and play([0x91] * 4, first=I) == [I, L, G, I], 'N2 the way that worked the last time (DT_DATA_WAY) comes first, then the others')
    alone = {'Ethernet': ['192.0.2.5'], 'Wi-Fi': ['198.51.100.4', 'fe80::77%9', '2001:db8::77']}
    check(play([0x91] * 3, alone) == [I] * 3 and play([0x91, 0x91], alone, first=G) == [I, I], 'N2 no IPv6 on that adapter: IPv4')
    check(play([0x91, ADAPTERS, 0x91], alone) == [I, L], 'N2 IPv6 turned on between two tries: the next one uses it')
    # watch_data: a try without a data connection ends by itself
    new.DATA_WAIT = 0.4

    def watch(way, then=None, wait=1.6):
        """A reply over `way`, then(pc); how long the PS5's connection stayed open (None: still open), and the lines."""
        new.DATA_TRY.update(way=way, failed=[], waiting=False, stalled=False)
        del new.LINES[:]
        pc, ps5 = socket.socketpair()
        ps5.settimeout(wait)
        t0 = time.monotonic()
        try:
            new.watch_data(pc)
            if then:
                then(pc)
            try:
                ps5.recv(1)
                took = time.monotonic() - t0
            except socket.timeout:
                took = None
        finally:
            pc.close()
            ps5.close()
        return took, list(new.LINES), new.DATA_TRY['stalled']
    took, lines, stalled = watch(L)
    check(took and 0.3 < took < 0.75 and lines == ['[compat] no data connection 0.4 s after the reply: this try ends'] and stalled, 'N3 no data connection: the try ends by itself', (took, lines))
    took, lines, stalled = watch(I)
    check(took and 0.7 < took < 1.3 and stalled, 'N3 over IPv4: twice the time', (took, lines))
    os.environ['DT_DATA_WAY'] = G
    took = watch(G)[0]
    del os.environ['DT_DATA_WAY']
    check(took and 0.7 < took < 1.3, 'N3 the way that worked the last time: twice the time', took)
    check(watch(L, lambda pc: new.DATA_TRY.update(waiting=False)) == (None, [], False), 'N3 the PS5 came for the data: nothing ends')
    took, lines, stalled = watch(L, lambda pc: time.sleep(0.25) or new.watch_data(pc))
    check(took and 0.55 < took < 1.0 and len(lines) == 1, 'N3 a second reply on the same connection starts the time anew', (took, lines))
    took, lines, stalled = watch(L, lambda pc: pc.close() or time.sleep(0.8))
    check(lines == [] and not stalled, 'N3 the PS5 left by itself: nothing to end, nothing said', (took, lines, stalled))
    check(P5.load(P5.NEW_SOURCE, 'dt_source_wait').DATA_WAIT == 20, 'N3 in the editor: 20 seconds')
    # data_server itself: a data connection means the way was good
    new.DATA_TRY.update(way=G, failed=[L], waiting=True, stalled=False)
    port = P5.data_listener(new, socket.AF_INET6, oracle)
    recs, _, err = P5.data_session('::1', port)
    check(err is None and recs and new.DATA_TRY['way'] == G and new.DATA_TRY['waiting'] is False, 'N4 a data connection: the way is kept for the next answers', (err, new.DATA_TRY))
    # a PS5 that gets the original reply without asking for IPv6: nothing of this
    before = dict(new.DATA_TRY)
    r = P5.command_session(new, [(0x91, 0, 0x140, synthetic(3, bytes(4), seed=21)), (0x93, 6, 0x140, synthetic(2, bytes(4), seed=22))], oracle)
    check(r['error'] is None and new.DATA_TRY == before and not any('[compat] way' in x or 'this try ends' in x for x in r['lines']),
          'N5 a PS5 that uses IPv4: this is never asked', (r['error'], new.DATA_TRY))


# ================= A: app.py =================
HOST_ID = 'A1B2C3D4E5F6'                            # test_ps5pro's made-up console


def t_app(app):
    asked = '[compat] power request 0x91: extended reply, data over IPv6'
    orig = '[compat] power request 0x91: original reply, data over IPv4'
    asked4 = orig + ' (it asked for IPv6)'
    c, lib, up = P5.app_setup(app)
    kept = lambda: app.console_settings(HOST_ID).get('ipv6')
    app.power_reply_line(asked)
    check(kept() == {'firmware': '14230000', 'need': True}, 'A1 a PS5 that asks for IPv6 is remembered, with its system software', kept())
    app.save_console_settings(HOST_ID, ps5Pro=True)
    app.power_reply_line(orig)
    check(kept() == {'firmware': '14230000', 'need': False} and app.console_settings(HOST_ID).get('ps5Pro') is True,
          'A1 a PS5 that uses IPv4 too, and its other settings stay', app.console_settings(HOST_ID))
    app.power_reply_line(asked4)
    check(kept()['need'] is True, 'A1 also when this PC had no IPv6 address for it and told it the IPv4 one', kept())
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
    app.save_console_settings(HOST_ID, dataWay='ipv4')
    check(app.ipv6_view()['need'] is False, 'A2 it asked for IPv6 and came over IPv4 all the same: it does not need it')
    app.save_console_settings(HOST_ID, dataWay='global')
    check(app.ipv6_view()['need'] is True, 'A2 it came over IPv6: it needs it')
    app.save_console_settings(HOST_ID, dataWay=None)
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
    data = "[data] connection from ('fe80::7', 50001, 0, 7)"
    way = lambda w, has='global, ipv4, link-local': '[compat] way %s (this PC has %s)' % (w, has)
    stall = '[compat] no data connection 20 s after the reply: this try ends'
    tail = ['[data] GFP5 id=1 type=2 path=x size=1', '[data] GFP5 file complete id=1 bytes=1', '[cmd] response complete cmd=0xb3', '[cmd] response complete cmd=0x94']
    envs = []
    first_way = lambda: app.console_settings(HOST_ID).get('dataWay')

    def upload(*rows):
        del seen[:]
        c2, lib2, up2 = P5.app_setup(app)
        gen = lines(*rows, *tail)
        app.spawn = lambda args, env=None, stdin_text=None: envs.append(dict(env)) or P5.FakeProc(gen())
        try:
            app._send_upload(c2, lib2, up2)
            return 'returned'
        except app.Fail as e:
            return e.code
    app.save_console_settings(HOST_ID, dataWay=None)
    end = upload(connect, way('link-local'), asked, '[cmd] response complete cmd=0x91', ended, connect, way('global'), '[dt] ' + asked, data, ended, connect)
    check(end == 'returned' and seen[4] == ('waiting_console', 'ipv6_no_data'), 'A3 it took the IPv6 answer and left without coming: hint ipv6_no_data, the upload waits on', (end, seen[:5]))
    check(seen[5] == ('console_connected', None) and all(h is None for _, h in seen[5:]), 'A3 the PS5 starts again: the hint goes; it comes for the data: no hint', seen[5:])
    logged = [x['m'] for x in app.JOB['log'] if x['m'].startswith('[compat]')]
    check(logged == [way('link-local'), asked, way('global'), asked], 'A3 Show details says which way is tried', logged)
    check('DT_DATA_WAY' not in envs[-1] and first_way() == 'global', 'A3 the way that worked is remembered for this PS5', first_way())
    end = upload(connect, way('global'), asked, data)
    check(end == 'returned' and envs[-1].get('DT_DATA_WAY') == 'global' and first_way() == 'global', 'A3 its next upload starts with it', envs[-1].get('DT_DATA_WAY'))
    end = upload(connect, way('link-local'), asked, ended, data)
    check(end == 'returned' and seen[3][1] == 'ipv6_no_data' and all(h is None for _, h in seen[4:]), 'A3 its data connection is seen a moment later: the hint goes', seen)
    end = upload(connect, way('link-local'), asked, stall, ended, connect, way('ipv4'), asked4, ended, connect, way('global'), asked, ended, connect, way('link-local'), asked, ended)
    hints = [h for s, h in seen if s == 'waiting_console']
    check(end == 'returned' and hints[:4] == ['ipv6_no_data', 'ipv6_no_data', 'ipv6_router', 'ipv6_router'], 'A3 every way failed once: hint ipv6_router (the VPN, the router or a hotspot)', hints)
    check(stall in [x['m'] for x in app.JOB['log']], 'A3 Show details says that a try ended by itself')
    app.save_console_settings(HOST_ID, dataWay=None)
    end = upload(connect, way('ipv4', 'ipv4'), asked4, ended, connect, way('link-local'), asked, data)
    check(end == 'returned' and seen[3] == ('waiting_console', 'no_ipv6') and all(h is None for _, h in seen[4:]) and first_way() == 'link-local',
          'A3 no IPv6 here and it did not come over IPv4: hint no_ipv6 (turn it on), then it comes over IPv6', (seen, first_way()))
    end = upload(connect, way('link-local'), asked, ended, connect, way('global'), asked, ended, connect, way('ipv4'), asked4, "[data] connection from ('192.0.2.7', 50001)")
    check(end == 'returned' and first_way() == 'ipv4' and seen[11][1] is None, 'A3 it came over IPv4 in the end: remembered', (first_way(), seen))
    app.save_console_settings(HOST_ID, dataWay=None)
    end = upload(connect, orig, '[cmd] response complete cmd=0x91', ended, connect, orig, data)
    check(end == 'returned' and all(h is None for _, h in seen) and first_way() is None, 'A3 a PS5 that uses IPv4 and leaves: no such hint and nothing remembered, as before', (seen, first_way()))
    end = upload(connect, way('link-local'), asked, data, *tail[:2], ended)
    check(end == 'returned' and all(h is None for _, h in seen), 'A3 a connection lost after files came: no such hint', seen)


# ================= U: the upload turns IPv6 on by itself =================
def t_upload_asks(app):
    """ipv6_for_upload with a stand-in for turn_on: Windows is never asked."""
    c, lib, up = P5.app_setup(app)
    c['host'] = '192.0.2.50'
    now, asked, answer, go = {}, [], ['on'], threading.Event()
    ipv6.status = lambda host: dict(now)
    real_subnet = app.same_subnet

    def turn_on(host):
        asked.append(host)
        go.wait(20)
        if answer[0] == 'on':
            now.update(ok=True, fix=False)
        return answer[0]
    ipv6.turn_on = turn_on

    def start(need=None, way=None, last=None, subnet=True, host='192.0.2.50', said='on', **kw):
        """One upload start. Returns (Windows was asked, what is kept as the last answer)."""
        del asked[:]
        now.clear()
        now.update(dict(ok=False, adapter='Ethernet', windows=False, fix=True), **kw)
        answer[0] = said
        c['host'] = host
        app.save_console_settings(HOST_ID, dataWay=way, ipv6=None if need is None else {'firmware': c['firmware'], 'need': need})
        app.IPV6.update(host=host, t=0.0, v=None, busy=False, last=last, stop=False)
        app.same_subnet = lambda h: subnet
        app.ipv6_for_upload(c)
        return bool(asked), app.IPV6['last']
    go.set()
    try:
        check(start() == (True, 'on') and asked == ['192.0.2.50'], 'U1 IPv6 off, this PS5 not known yet: Start upload asks Windows once and goes on', asked)
        check(start(need=True) == (True, 'on') and start(subnet=None) == (True, 'on'), 'U1 also for a PS5 that asked for IPv6 before, and when the network is not known')
        got = [start(said=x) for x in ('refused', 'failed', 'none', 'restart')]
        check(got == [(True, 'refused'), (True, 'failed'), (True, 'none'), (True, 'restart')], 'U1 whatever the answer: the upload goes on', got)
        never = {'it is on': dict(ok=True, fix=False), 'not known': dict(ok=None, fix=False), 'not Windows': dict(fix=False), 'a PS5 that uses IPv4': dict(need=False),
                 'a PS5 that asked for IPv6 and came over IPv4': dict(need=True, way='ipv4'), 'another subnet': dict(subnet=False), 'no address the last time': dict(last='none'),
                 'a restart is needed': dict(last='restart'), 'a test on this PC': dict(host='127.0.0.1')}
        got = [k for k, kw in never.items() if start(**kw)[0]]
        check(got == [], 'U2 Windows is not asked: %s' % ', '.join(never), got)
        check(start(last='refused') == (True, 'on'), 'U2 after a No, the next upload asks again')
        app.STATE['console'] = None
        del asked[:]
        app.ipv6_for_upload(c)
        check(asked == [], 'U2 no PS5 in use: nothing')
        app.STATE['console'] = c
        # Cancel while Windows waits for the user's answer
        go.clear()
        out = []

        def run():
            try:
                start()
                out.append('went on')
            except app.Fail as e:
                out.append((e.code, e.detail))
        t = threading.Thread(target=run, daemon=True)
        t.start()
        waits = wait_for(lambda: app.IPV6['busy'], 10)
        time.sleep(0.5)
        check(waits and t.is_alive() and app.ipv6_view()['busy'] is True, 'U3 the upload waits while Windows asks, and the page sees it')
        app.IPV6['stop'] = True                     # POST /api/cancel (below)
        t.join(5)
        check(out == [('upload_failed', 'process ended')], 'U3 Cancel ends the upload, as it does later on', out)
        go.set()
        check(wait_for(lambda: not app.IPV6['busy'], 10), 'U3 the answer that comes later changes nothing more')
        src = (HERE / 'app.py').read_text('utf-8')
        job = src[src.index('def job_upload('):]
        job = job[:job.index('\ndef ')]
        check(job.index("stage('preparing')") < job.index('ipv6_for_upload(c)') < job.index('hold_save()') < job.index('_send_upload('),
              'U4 job_upload: before a save is held and before anything reaches the PS5')
        cancel = src[src.index("if path == '/api/cancel':"):][:300]
        check("IPV6['stop'] = True" in cancel and 'kill_proc()' in cancel, 'U4 /api/cancel stops this wait too')
    finally:
        go.set()
        app.same_subnet = real_subnet
        app.save_console_settings(HOST_ID, dataWay=None, ipv6=None)
        app.IPV6.update(host=None, t=0.0, v=None, busy=False, last=None, stop=False)
        restore()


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
        check(a and a['status'] == 'info' and 'PS5 Pro' in a['detail'] and 'by itself' in a['fix'] and 'Yes' in a['fix'], 'A5 health check, off, the PS5 not known yet: the upload turns it on', a)
        check(b and b['status'] == 'info' and b['detail'].endswith('Your PS5 fetches the save over IPv6'), 'A5 ... and for a PS5 that asked for it', b)
        x = line(True, fix=False)
        check(x and x['status'] == 'warn' and 'automatic' in x['fix'] and 'by itself' not in x['fix'], 'A5 where the editor cannot turn it on (not Windows): a warning, by hand', x)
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
    first, second, third = 'fe80::1:2:3:4', '2001:db8::5', '::ffff:127.0.0.1'       # two made-up addresses: only bytes in a reply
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
        env = dict(env or {}, DT_PORT=str(P), DT_DATA_PORT=str(P + 1), DT_DISCOVERY_PORT=str(P + 2), PYTHONPATH=str(fake), PYTHONDONTWRITEBYTECODE='1',
                   DT_DATA_WAIT='3')
        if {env['DT_PORT'], env['DT_DATA_PORT'], env['DT_DISCOVERY_PORT']} & {'1004', '1005', '1006'}:
            raise RuntimeError('refusing a PS5 port')
        seen['p'] = real_spawn(args, env=env, stdin_text=stdin_text)
        return seen['p']
    app.spawn = spawn
    c, lib, up = P5.app_setup(app)
    app.save_console_settings(HOST_ID, ipv6=None, dataWay=None)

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

    def start(cmd, data=None, seed=31, host_id=HOST_ID, stay=False):
        """The fake PS5 starts a transfer: the address the PC's reply names, and what its data connection (to the host `data`)
        got; stay: it does nothing more and says after how many seconds the PC ended the connection."""
        with socket.create_connection(('127.0.0.1', P), timeout=20) as s:
            s.settimeout(20)
            ch = P5.command_hello(s)
            body = bytearray(synthetic(3, FLAG, seed=seed))
            body[32:38] = bytes.fromhex(host_id)    # the made-up console of app_setup: dt_source checks it
            reply = P5.ask(ch, cmd, 2, 0x140, bytes(body))[-1]
            got = P5.data_session(data, P + 1) if data else None
            if stay:
                t0 = time.monotonic()
                try:
                    gone = s.recv(1) == b''
                except ConnectionError:
                    gone = True
                got = round(time.monotonic() - t0, 1) if gone else None
        at = 48 if reply[16] == 1 else 56           # the original reply names its address at 48, the extended one at 56
        return str(ipaddress.IPv6Address(reply[at:at + 16])), got
    try:
        if not check(wait_for(lambda: ('source listening on %d' % P) in text() and ('listening on UDP %d' % (P + 2)) in text(), 30),
                     'H1 the helper listens on %d (TCP) and %d (UDP)' % (P, P + 2), text()[-600:]):
            return
        a, _ = start(0x91)
        ok = wait_for(lambda: app.JOB.get('hint') == 'ipv6_no_data', 10)
        check(a == first and ok and app.JOB['stage'] == 'waiting_console', 'H2 the first answer names the link-local address; the PS5 does not come: hint ipv6_no_data',
              (a, app.JOB['stage'], app.JOB['hint']))
        a, got = start(0x91, stay=True)
        ok = wait_for(lambda: text().count('[cmd] session ended') >= 2, 10)
        check(a == second and got and 2 < got < 6 and ok, 'H2 it starts again: the global address; it waits and does not come: the PC ends this try by itself', (a, got))
        check(wait_for(lambda: app.JOB.get('hint') == 'ipv6_no_data', 5), 'H2 the hint is there again', app.JOB['hint'])
        a, got = start(0x91, data='127.0.0.1')
        ok = wait_for(lambda: text().count('[cmd] session ended') >= 3, 10)
        time.sleep(0.3)
        check(ipaddress.IPv6Address(a) == ipaddress.IPv6Address(third) and got and got[2] is None and len(got[0]) == 4,
              'H3 the third start: this PC\'s own IPv4 address in the original reply, and the data connection works', (a, got and got[2]))
        check(ok and app.JOB['hint'] is None, 'H3 the hint is gone and stays away', app.JOB['hint'])
        a, _ = start(0x93, data='127.0.0.1')
        check(ipaddress.IPv6Address(a) == ipaddress.IPv6Address(third), 'H3 the next step (0x93) keeps the way that worked', a)
        kept = app.console_settings(HOST_ID)
        check((kept.get('ipv6') or {}).get('need') is True and kept.get('dataWay') == 'ipv4', 'H3 remembered: this PS5 asks for IPv6, and comes over IPv4', kept)
        logged = [x['m'] for x in app.JOB['log'] if x['m'].startswith('[compat]')]
        has = ' (this PC has global, ipv4, link-local)'
        check([x for x in logged if x.startswith('[compat] way')] == ['[compat] way %s%s' % (w, has) for w in ('link-local', 'global', 'ipv4', 'ipv4')]
              and sum('this try ends' in x for x in logged) == 1 and len(logged) == 9 and not any(PRIVATE.search(x) for x in logged),
              'H3 Show details: the way and the reply of each start, and the try that ended by itself; no address or ID', logged)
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
                         ('N the next try\'s way', lambda: t_next_try(oracle)), ('A app.py', lambda: t_app(app)),
                         ('A the button', lambda: t_button(app)), ('U the upload asks by itself', lambda: t_upload_asks(app)), ('H the real helper', lambda: t_helper(app, oracle, real_spawn))):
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
