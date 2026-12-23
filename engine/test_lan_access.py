# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
r"""Offline test of Allow local network access (2.1.11, Windows): engine\lan_access.py and its place in app.py.

  python -I engine/test_lan_access.py

  R  the rules, exactly as the worker adds them (inbound, allow, this program, Private, LocalSubnet, TCP 1004-1005 and
     UDP 1006, edge traversal blocked, the group of this program's path); the names; a program path with quotes, $ and `
     stays one string (Windows PowerShell's own parser reads every script without an error); the scripts use only
     Get-/New-/Remove-NetFirewallRule on our own names and group, never another firewall command or setting
  W  the worker in a plain Windows PowerShell (not as administrator) with stand-ins for every firewall command: it removes
     only our rules of an editor that is gone, adds the two rules, sets the event, waits for the editor (a sleeping process
     of this test), and when that ends removes exactly its two rules (exit 0); the editor not running: no rule (exit 3);
     a rule Windows refuses: no event, its rules removed (exit 2)
  C  the cleanup (Remove, at the next start) the same way: only our rules of editors that are gone, in the noted groups
  A  allow / remove / status / check_stale with every call to Windows replaced: on; No in the Windows window (refused,
     nothing noted); Windows could not start it; the worker ended before the rules; slow, then the rules came; the worker
     ends later (rules gone with it); one question at a time; the note in the data folder; a start with rules of an editor
     that is gone (stale) and one without the note (nothing read); Remove: done, No, failed; not Windows: nothing at all
  E  app.py over HTTP on 127.0.0.1: state.lan, POST /api/lan_allow and /api/lan_remove answer at once (Windows asks in a
     thread), a second press asks no second time, the phone page may not press them, Mac/Linux: refused; the start reads
     rules left behind; the log lines name no path
  F  the review's fixes (2.1.11): M1 a killed worker's rules (status, the next worker, the cleanup), L1 JSON only, L2 a
     source run, L3 the start's check and an Allow meanwhile, L4 Remove keeps a running copy's group, L5 whole names only,
     L6 the event let go of on any error and "removed" only when something was, L7 a Public network (read without admin)

Nothing here changes the firewall or asks Windows for administrator rights: every call that would is replaced and counted,
and the PowerShell runs of W and C have a stand-in for each firewall command (and are skipped if this test runs as
administrator). Nothing reaches a PS5, the LAN or GarlicSaves. Not part of the build (build_editor.ps1 leaves
engine/test_*.py out of its snapshot).
"""
import base64, ctypes, http.client, json, os, shutil, subprocess, sys, tempfile, threading, time, traceback, uuid
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
for _k in [k for k in os.environ if k.upper().startswith(('DT_', 'AXO_', 'GSE_'))]:
    del os.environ[_k]                              # this process only: no port, key service or mode from outside
sys.path[:0] = [str(HERE), str(HERE.parent / 'vendor')]
import lan_access as L

PASSED, FAILED, SKIPPED = [], [], []
TMP = Path(tempfile.mkdtemp(prefix='gse-lan-'))
ASKED = []                                          # every time something wanted administrator rights or read the firewall
PROG = r'C:\Program Files\Astra XO\GTA6SaveEditor.exe'
REAL = {k: getattr(L, k) for k in ('_admin', '_ended', '_event', '_is_set', '_close', '_read_names', '_read_profiles', '_started', 'owner', 'program')}


def check(ok, name, detail=''):
    (PASSED if ok else FAILED).append(name)
    print(('PASS ' if ok else 'FAIL ') + name + ('' if ok or detail == '' else '\n     ' + str(detail)[:1500]), flush=True)


def skip(name, why):
    SKIPPED.append(name)
    print('SKIP %s: %s' % (name, why), flush=True)


def wait_for(pred, timeout):
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        if pred():
            return True
        time.sleep(0.05)
    return pred()


def never(*a, **k):
    ASKED.append(a[:1])
    raise AssertionError('a real call to Windows in a test')


def guard():
    """Every call that would ask Windows or read its firewall: a stand-in that fails the test."""
    for k in ('_admin', '_read_names', '_read_profiles'):
        setattr(L, k, never)


def restore():
    for k, v in REAL.items():
        setattr(L, k, v)
    guard()
    L.S.update(state='off', said='', detail='', worker=None, event=None, network='')
    L.WINDOWS = sys.platform == 'win32'
    L.DIR = None


def ps_path():
    return L._powershell()[1]


def encoded(script):
    """The tests' own PowerShell runs (stand-ins first): -EncodedCommand, base64 of UTF-16LE."""
    return base64.b64encode(script.encode('utf-16-le')).decode('ascii')


def ps(script, timeout=60, env=None):
    r = subprocess.run([ps_path(), '-NoLogo', '-NoProfile', '-NonInteractive', '-EncodedCommand', encoded(script)],
                       capture_output=True, text=True, timeout=timeout, env=env, creationflags=0x08000000)
    return r.returncode, r.stdout, r.stderr


def parse(script):
    """(parse errors, sorted command names) of a script, by Windows PowerShell's own parser (nothing of it runs)."""
    probe = ("$t = $null; $e = $null; $a = [System.Management.Automation.Language.Parser]::ParseInput(%s, [ref]$t, [ref]$e); "
             "'E' + $e.Count; $a.FindAll({ param($n) $n -is [System.Management.Automation.Language.CommandAst] }, $true) | "
             "ForEach-Object { 'C' + $_.GetCommandName() } | Sort-Object -Unique" % L._q(script))
    code, out, err = ps(probe)
    lines = out.split()
    return int(lines[0][1:]), sorted(x[1:] for x in lines[1:] if x.startswith('C'))


def program_back(script):
    """The value PowerShell's parser reads for $program in a script, as code points (no console code page in the way)."""
    probe = ("$t = $null; $e = $null; $a = [System.Management.Automation.Language.Parser]::ParseInput(%s, [ref]$t, [ref]$e); "
             "$v = ($a.FindAll({ param($n) $n -is [System.Management.Automation.Language.AssignmentStatementAst] -and "
             "$n.Left.Extent.Text -eq '$program' }, $true) | Select-Object -First 1).Right.Expression; "
             "$v.GetType().Name; ([int[]][char[]]$v.Value) -join ','" % L._q(script))
    out = ps(probe)[1].split()
    return out[0], ''.join(chr(int(c)) for c in out[1].split(','))


def elevated():
    import ctypes
    try:
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception:
        return True                                 # not known: as if it were, so W and C do not run


# ---------------------------------------------------------------------------------------------------------------------
def t_rules():
    pid, start, token = 1234, 1795400000000, 'ab12cd34'
    names = L.rule_names(pid, start, token)
    check(names == ['AstraXO-LAN-1234-1795400000000-ab12cd34-TCP', 'AstraXO-LAN-1234-1795400000000-ab12cd34-UDP']
          and all(L.NAME_RE.match(n) for n in names), 'R1 the two rule names: the editor (pid, start) and the try', names)
    g = L.group(PROG)
    check(g == L.group(PROG.lower()) and g != L.group(r'C:\Other copy\GTA6SaveEditor.exe') and L.GROUP_RE.match(g),
          'R2 one group per program path (any case), another copy has its own', g)
    desc = L._q(L.DESCRIPTION)
    want = ("New-NetFirewallRule -PolicyStore PersistentStore -Name 'AstraXO-LAN-1234-1795400000000-ab12cd34-TCP' -Group $group "
            "-DisplayName 'Astra XO local network access (TCP)' -Description %s -Direction Inbound -Action Allow -Enabled True "
            "-Profile Private -Program $program -Protocol TCP -LocalPort 1004,1005 -RemoteAddress LocalSubnet "
            "-EdgeTraversalPolicy Block | Out-Null; "
            "New-NetFirewallRule -PolicyStore PersistentStore -Name 'AstraXO-LAN-1234-1795400000000-ab12cd34-UDP' -Group $group "
            "-DisplayName 'Astra XO local network access (UDP)' -Description %s -Direction Inbound -Action Allow -Enabled True "
            "-Profile Private -Program $program -Protocol UDP -LocalPort 1006 -RemoteAddress LocalSubnet "
            "-EdgeTraversalPolicy Block | Out-Null; ") % (desc, desc)
    w = L.worker_script(PROG, g, pid, start, token, 'Local\\AstraXO-LAN-' + 'f' * 32)
    check(want in w and w.count('New-NetFirewallRule') == 2, 'R3 the rules exactly: inbound, allow, Private, this program, TCP 1004-1005 / UDP 1006, '
          'LocalSubnet, edge traversal blocked', w)
    check("$group = %s; $program = %s; $names = @('%s', '%s');" % (L._q(g), L._q(PROG), names[0], names[1]) in w,
          'R4 the group, the program and the names the worker removes at the end')
    flat = ' '.join((w + L.cleanup_script([g]) + L.read_script([g])).split())
    bad = [x for x in ('netsh', 'Set-NetFirewall', 'Disable-NetFirewall', 'Enable-NetFirewall', 'Copy-NetFirewall', 'Rename-NetFirewall',
                       '-Action Block', 'Outbound', 'Profile Any', 'Profile Public', 'Profile Domain', 'RemoteAddress Any', 'Remove-NetFirewallRule -All',
                       'Invoke-Expression', 'iex ', 'Start-Process', 'DownloadString', 'http') if x.lower() in flat.lower()]
    check(not bad, 'R5 no other firewall command or setting, no other direction, profile or address; nothing downloaded or started', bad)
    # every removal: our two names, or $left (our group, our name pattern, an editor that is gone)
    removes = [flat[max(0, i - 260):i] for i in range(len(flat)) if flat.startswith('Remove-NetFirewallRule', i)]
    ok = all(r.rstrip().endswith('$left |') or r.rstrip().endswith('-Name $n -ErrorAction SilentlyContinue |') for r in removes)
    left = "$left = @(Get-NetFirewallRule -PolicyStore PersistentStore -Group $group -ErrorAction SilentlyContinue | Where-Object { $_.Name -cmatch '^AstraXO-LAN-(\\d+)-(\\d+)-[0-9a-f]{8}-(TCP|UDP)$' -and -not (Alive ([int]$Matches[1]) ([long]$Matches[2])) });"
    check(ok and len(removes) == 3 and flat.count(left) == 2 and 'foreach ($n in $names)' in flat,
          'R6 Remove-NetFirewallRule only on its own two names, or on our rules (our group, our names) of editors that are gone', removes)
    if sys.platform != 'win32':
        skip('R7-R8', 'Windows PowerShell is on Windows only')
        return
    allowed = {'Alive', 'ForEach-Object', 'Get-NetFirewallRule', 'Import-Module', 'New-NetFirewallRule', 'Out-Null', 'Remove-NetFirewallRule', 'Where-Object'}
    got = {k: parse(s) for k, s in (('worker', w), ('cleanup', L.cleanup_script([g, 'AstraXO.LocalNetwork.0123456789abcdef'])), ('read', L.read_script([g])))}
    check(all(e == 0 and set(c) <= allowed for e, c in got.values()) and 'New-NetFirewallRule' not in got['cleanup'][1] + got['read'][1]
          and 'Remove-NetFirewallRule' not in got['read'][1], 'R7 Windows PowerShell\'s parser reads the three scripts without an error; '
          'the read and the cleanup add nothing, the read removes nothing', got)
    bad = []
    for p in ("C:\\Users\\O'Brien\u2019s PC\\A\u2018B\u201aC\u201bD''x\\GTA6SaveEditor.exe", 'C:\\a$b`c\\$(Start-Process calc).exe',
              "C:\\x\\'; Remove-NetFirewallRule -All; '\\GTA6SaveEditor.exe", 'C:\\Users\\Jos\u00e9 \u4e2d\\GTA6SaveEditor.exe'):
        s = L.worker_script(p, L.group(p), pid, start, token, 'Local\\AstraXO-LAN-' + 'f' * 32)
        kind, back = program_back(s)
        if kind != 'StringConstantExpressionAst' or back != p or parse(s)[0]:
            bad.append((p, kind, back))
    check(not bad, 'R8 a program path with quotes of every kind, $, ` or ; stays one plain string (nothing in it runs)', bad)
    argv = ctypes.windll.shell32.CommandLineToArgvW
    argv.argtypes, argv.restype = [ctypes.c_wchar_p, ctypes.POINTER(ctypes.c_int)], ctypes.POINTER(ctypes.c_wchar_p)
    bad = []
    for s in (w, L.cleanup_script([g]), L.read_script([g]), L.worker_script("C:\\x y\\O'B\u2019\\", g, pid, start, token, 'Local\\e')):
        n = ctypes.c_int()
        a = argv('powershell.exe ' + L.command_line(s), ctypes.byref(n))
        got = [a[i] for i in range(n.value)]
        ctypes.windll.kernel32.LocalFree(ctypes.cast(a, ctypes.c_void_p))
        if got[1:] != ['-NoLogo', '-NoProfile', '-NonInteractive', '-WindowStyle', 'Hidden', '-Command', s] or 'EncodedCommand' in L.command_line(s):
            bad.append(got[-2:])
    try:
        L.command_line('Write-Host "x"')
        bad.append('a double quote went on the command line')
    except ValueError:
        pass
    check(not bad, 'R9 Windows gets the script in plain text (shown under "Show more details"), one argument exactly as built; never a double quote', bad)


# ---------------------------------------------------------------------------------------------------------------------
STANDINS = r"""
$global:FW = @(%(rules)s)
$global:LOG = %(log)s
function Import-Module { param([Parameter(ValueFromRemainingArguments = $true)]$rest) Add-Content -LiteralPath $global:LOG -Value 'import' }
function Get-NetFirewallRule { [CmdletBinding()] param([string]$PolicyStore, [string]$Group, [string]$Name)
  Add-Content -LiteralPath $global:LOG -Value ('get ' + $PolicyStore + ' group=' + $Group + ' name=' + $Name)
  if ($env:LAN_TEST_READ_ERR) { Write-Error -Category $env:LAN_TEST_READ_ERR -Message 'stand-in'; return }
  @($global:FW | Where-Object { (-not $Group -or $_.Group -eq $Group) -and (-not $Name -or $_.Name -eq $Name) }) }
function New-NetFirewallRule { [CmdletBinding()] param($PolicyStore, $Name, $Group, $DisplayName, $Description, $Direction, $Action, $Enabled, $Profile, $Program, $Protocol, $LocalPort, $RemoteAddress, $EdgeTraversalPolicy)
  if ($env:LAN_TEST_REFUSE -eq $Protocol) { throw 'refused' }
  $r = [ordered]@{PolicyStore = "$PolicyStore"; Name = "$Name"; Group = "$Group"; DisplayName = "$DisplayName"; Direction = "$Direction"; Action = "$Action"; Enabled = "$Enabled"; Profile = "$Profile"; Program = "$Program"; Protocol = "$Protocol"; LocalPort = (@($LocalPort) | ForEach-Object { "$_" }) -join ','; RemoteAddress = "$RemoteAddress"; EdgeTraversalPolicy = "$EdgeTraversalPolicy"; Description = "$Description"}
  Add-Content -LiteralPath $global:LOG -Value ('new ' + (ConvertTo-Json -Compress $r))
  $global:FW += [pscustomobject]@{Name = $Name; Group = $Group}
  [pscustomobject]@{Name = $Name} }
function Remove-NetFirewallRule { [CmdletBinding()] param([Parameter(ValueFromPipeline = $true)]$InputObject)
  process { if ($env:LAN_TEST_NO_REMOVE) { throw 'cannot' }; Add-Content -LiteralPath $global:LOG -Value ('remove ' + $InputObject.Name); $global:FW = @($global:FW | Where-Object { $_.Name -ne $InputObject.Name }) } }
"""


def standins(rules, log):
    items = ', '.join('[pscustomobject]@{Name = %s; Group = %s}' % (L._q(n), L._q(g)) for n, g in rules)
    return STANDINS % {'rules': items, 'log': L._q(str(log))}


def start_ps(script, env=None):
    return subprocess.Popen([ps_path(), '-NoLogo', '-NoProfile', '-NonInteractive', '-EncodedCommand', encoded(script)],
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env=env, creationflags=0x08000000)


def sleeper():
    """A stand-in for the editor: a process of this test that sleeps; ended by the test (its own handle), never by name."""
    import psutil
    p = subprocess.Popen([sys.executable, '-I', '-c', 'import time; time.sleep(120)'], creationflags=0x08000000)
    return p, int(round(psutil.Process(p.pid).create_time() * 1000))


def log_of(path):
    try:
        return [x for x in path.read_text('utf-8-sig').splitlines() if x]
    except OSError:
        return []


def t_worker():
    if sys.platform != 'win32':
        return skip('W', 'Windows only')
    if elevated():
        return skip('W', 'this test runs as administrator: the stand-ins would be the only thing between it and the firewall')
    g, other = L.group(PROG), L.group(r'C:\Other copy\GTA6SaveEditor.exe')
    ed, ed_start = sleeper()
    alive, alive_start = sleeper()                  # another editor of this copy that still runs: its rules stay
    gone = 'AstraXO-LAN-999999-1795400000000-0123abcd-TCP'
    rules = [(gone, g), ('AstraXO-LAN-%d-%d-0123abcd-UDP' % (alive.pid, alive_start), g), ('AstraXO-LAN-%d-1000-0123abcd-TCP' % ed.pid, g),
             ('AstraXO-LAN-999998-1795400000000-0123abcd-TCP', other), ('GTA6SaveEditor inbound', g), ('astraxo-lan-999997-1-0123abcd-tcp', g)]
    try:
        log = TMP / 'w1.log'
        name = 'Local\\AstraXO-LAN-' + uuid.uuid4().hex
        ev = L._event(name)
        names = L.rule_names(ed.pid, ed_start, 'feedf00d')
        w = start_ps(standins(rules, log) + L.worker_script(PROG, g, ed.pid, ed_start, 'feedf00d', name))
        set_ = wait_for(lambda: L._is_set(ev, 0) or w.poll() is not None, 60) and L._is_set(ev, 0)
        lines = log_of(log)
        news = [json.loads(x[4:]) for x in lines if x.startswith('new ')]
        removed = [x[7:] for x in lines if x.startswith('remove ')]
        want = [{'PolicyStore': 'PersistentStore', 'Name': names[i], 'Group': g, 'DisplayName': 'Astra XO local network access (%s)' % proto,
                 'Direction': 'Inbound', 'Action': 'Allow', 'Enabled': 'True', 'Profile': 'Private', 'Program': PROG, 'Protocol': proto,
                 'LocalPort': ports, 'RemoteAddress': 'LocalSubnet', 'EdgeTraversalPolicy': 'Block', 'Description': L.DESCRIPTION}
                for i, (proto, ports) in enumerate((('TCP', '1004,1005'), ('UDP', '1006')))]
        check(set_ and news == want, 'W1 Windows PowerShell adds exactly the two rules, then sets the event', (set_, news, lines[-6:]))
        check(sorted(removed) == sorted([gone, rules[2][0]]) and lines.index('remove ' + gone) < lines.index(next(x for x in lines if x.startswith('new '))),
              'W2 before that it removes only our rules of editors that are gone in this group (not a running editor\'s, not '
              'another copy\'s, not a rule of another name)', removed)
        time.sleep(2.5)
        check(w.poll() is None and len(log_of(log)) == len(lines), 'W3 then it waits while the editor runs, and changes nothing more')
        ed.kill(); ed.wait(10)
        code = w.wait(30)
        after = log_of(log)[len(lines):]
        check(code == 0 and sorted(x for x in after if x.startswith('remove ')) == sorted('remove ' + n for n in names)
              and not any(x.startswith('new ') for x in after), 'W4 the editor ends: it removes exactly its two rules and ends (exit 0)', (code, after))
        L._close(ev)
        # the editor is not running (an id that ended): no rule at all
        log = TMP / 'w2.log'
        name = 'Local\\AstraXO-LAN-' + uuid.uuid4().hex
        ev = L._event(name)
        w = start_ps(standins([], log) + L.worker_script(PROG, g, ed.pid, ed_start, 'feedf00e', name))
        code = w.wait(60)
        lines = log_of(log)
        check(code in (2, 3) and not any(x.startswith('new ') for x in lines) and not L._is_set(ev, 0),
              'W5 the editor is not running any more: no rule, no event (exit %s)' % code, lines)
        L._close(ev)
        # Windows refuses the second rule: no event, and the first goes again
        ed2, ed2_start = sleeper()
        log = TMP / 'w3.log'
        name = 'Local\\AstraXO-LAN-' + uuid.uuid4().hex
        ev = L._event(name)
        w = start_ps(standins([], log) + L.worker_script(PROG, g, ed2.pid, ed2_start, 'feedf00f', name), env=dict(os.environ, LAN_TEST_REFUSE='UDP'))
        code = w.wait(60)
        lines = log_of(log)
        names = L.rule_names(ed2.pid, ed2_start, 'feedf00f')
        check(code == 2 and not L._is_set(ev, 0) and [x for x in lines if x.startswith('new ')] and ('remove ' + names[0]) in lines,
              'W6 a rule Windows refuses: no event, the rule it made is removed again, it ends (exit 2)', (code, lines))
        L._close(ev)
        ed2.kill(); ed2.wait(10)
        # the event is gone (the editor let go of a slow worker): the rules go at once
        ed3, ed3_start = sleeper()
        log = TMP / 'w4.log'
        w = start_ps(standins([], log) + L.worker_script(PROG, g, ed3.pid, ed3_start, 'feedf010', 'Local\\AstraXO-LAN-' + uuid.uuid4().hex))
        code = w.wait(60)
        lines = log_of(log)
        names = L.rule_names(ed3.pid, ed3_start, 'feedf010')
        check(code == 2 and sorted(x for x in lines if x.startswith('remove ')) == sorted('remove ' + n for n in names),
              'W7 nobody waits for the event any more: both rules are removed at once (exit 2)', (code, lines))
        ed3.kill(); ed3.wait(10)
    finally:
        for p in (ed, alive):
            if p.poll() is None:
                p.kill()
                p.wait(10)


def t_cleanup():
    if sys.platform != 'win32':
        return skip('C', 'Windows only')
    if elevated():
        return skip('C', 'this test runs as administrator')
    g, other, third = L.group(PROG), L.group(r'C:\Other copy\GTA6SaveEditor.exe'), L.group(r'C:\Third\GTA6SaveEditor.exe')
    alive, alive_start = sleeper()
    try:
        rules = [('AstraXO-LAN-999999-1795400000000-0123abcd-TCP', g), ('AstraXO-LAN-999999-1795400000000-0123abcd-UDP', g),
                 ('AstraXO-LAN-%d-%d-0123abcd-TCP' % (alive.pid, alive_start), g), ('AstraXO-LAN-999998-1795400000000-0123abcd-TCP', other),
                 ('AstraXO-LAN-999997-1795400000000-0123abcd-TCP', third), ('Something else', g)]
        log = TMP / 'c1.log'
        code, out, err = ps(standins(rules, log) + L.cleanup_script([g, other]))
        removed = sorted(x[7:] for x in log_of(log) if x.startswith('remove '))
        check(code == 0 and removed == sorted([rules[0][0], rules[1][0], rules[3][0]]),
              'C1 Remove: only our rules of editors that are gone, in the noted groups (exit 0)', (code, removed, err[-300:]))
        log = TMP / 'c2.log'
        code = ps(standins(rules, log) + L.cleanup_script([g]), env=dict(os.environ, LAN_TEST_NO_REMOVE='1'))[0]
        check(code == 1, 'C2 Windows cannot remove them: exit 1', code)
        log = TMP / 'c3.log'
        code, out, err = ps(standins(rules, log) + L.read_script([g, other]))
        check(code == 0 and sorted(out.split()) == sorted([rules[0][0], rules[1][0], rules[2][0], rules[3][0], 'Something', 'else'])
              and not any(x.startswith(('remove', 'new')) for x in log_of(log)), 'C3 the read at the start lists the names of the noted groups and changes nothing', out)
        code, out, err = ps(standins(rules, TMP / 'c4.log') + L.read_script([g]), env=dict(os.environ, LAN_TEST_READ_ERR='ObjectNotFound'))
        check(code == 0 and not out.split(), 'C4 a group with no rule (Windows says ObjectNotFound) reads as empty, no error', (code, out, err[-200:]))
        code, out, err = ps(standins(rules, TMP / 'c5.log') + L.read_script([g]), env=dict(os.environ, LAN_TEST_READ_ERR='PermissionDenied'))
        check(code == 1, 'C5 Windows cannot tell (any other error): exit 1, so the start keeps the note and looks again', (code, out, err[-200:]))
    finally:
        alive.kill()
        alive.wait(10)


# ---------------------------------------------------------------------------------------------------------------------
class Fake:
    """Windows, made up: the UAC answer, the worker's process, the event, the rules."""
    def __init__(self, answer='yes', sets=True, ends=None, read=(), profiles=()):
        self.answer, self.sets, self.ends, self.read = answer, sets, ends, read if isinstance(read, Exception) else list(read)
        self.profiles = profiles if isinstance(profiles, Exception) else list(profiles)      # review L7: Get-NetConnectionProfile's lines
        self.scripts, self.events, self.closed, self.reads, self.ev = [], [], [], [], {}
        self.workers = {}
        self.starts = {}
        L.WINDOWS = True
        L._admin, L._ended, L._event, L._is_set, L._close = self.admin, self.ended, self.event, self.is_set, self.close
        L._read_names, L._started = self.read_names, self.started
        L._read_profiles = self.read_profiles
        L.owner = lambda: (4321, 1795400000000)
        L.program = lambda: PROG

    def admin(self, script):
        self.scripts.append(script)
        if self.answer == 'no':
            return None
        if self.answer == 'broken':
            raise OSError('Windows could not start PowerShell as administrator (2)')
        h = 'W%d' % len(self.scripts)
        self.workers[h] = self.ends
        if 'New-NetFirewallRule' in script and self.sets:
            self.ev[script.split('OpenExisting(')[1].split(')')[0].strip("'")] = True
        return h

    def ended(self, h, wait):
        return self.workers.get(h)

    def event(self, name):
        self.events.append(name)
        self.ev.setdefault(name, False)
        return name

    def is_set(self, e, wait):
        return self.ev.get(e, False)

    def close(self, h):
        self.closed.append(h)

    def read_names(self, groups):
        self.reads.append(list(groups))
        if isinstance(self.read, Exception):
            raise self.read
        return list(self.read)

    def started(self, pid):
        return self.starts.get(pid)

    def read_profiles(self):
        if isinstance(self.profiles, Exception):
            raise self.profiles
        return list(self.profiles)


def note():
    try:
        return json.loads((TMP / 'data' / 'lan_access.json').read_text('utf-8'))['groups']
    except (OSError, ValueError, KeyError):
        return None


def fresh(**k):
    restore()
    L.DIR = TMP / 'data'
    shutil.rmtree(L.DIR, ignore_errors=True)
    return Fake(**k)


def t_allow():
    g = L.group(PROG)
    f = fresh()
    r = L.allow(wait=2)
    check(r == {'state': 'on', 'said': '', 'detail': ''} and len(f.scripts) == 1 and len(f.events) == 1 and f.events[0].startswith('Local\\AstraXO-LAN-'),
          'A1 Yes in the Windows window: one question, the worker\'s rules are in: on', (r, f.scripts[:1]))
    s = f.scripts[0]
    check(s.startswith(L._HEAD) and "$program = %s" % L._q(PROG) in s and "$group = %s" % L._q(g) in s and 'GetProcessById(4321)' in s
          and '- 1795400000000) -ge 2000' in s and 'AstraXO-LAN-4321-1795400000000-' in s and "OpenExisting(%s)" % L._q(f.events[0]) in s,
          'A2 the worker gets this editor\'s program, group, process and start, and its event')
    check(note() == [g], 'A3 the data folder notes the group before Windows is asked', note())
    r2 = L.allow(wait=2)
    check(r2['state'] == 'on' and len(f.scripts) == 1, 'A4 pressed again while on: no second question')
    f.workers['W1'] = 0                             # the editor closes: the worker removes its rules and ends
    check(L.status() == {'state': 'off', 'said': 'failed', 'detail': 'The helper that let the PS5 in has stopped.'} and 'W1' in f.closed and f.events[0] in f.closed,
          'A5 the worker ended (its rules went with it): off, said so; its handles let go', L.status())
    f = fresh(answer='no')
    r = L.allow(wait=2)
    check(r == {'state': 'off', 'said': 'refused', 'detail': ''} and f.events[0] in f.closed and note() is None,
          'A6 No in the Windows window: off, said refused (the page says so plainly), nothing noted', (r, note()))
    f = fresh(answer='broken')
    r = L.allow(wait=2)
    check(r['state'] == 'off' and r['said'] == 'failed' and '(2)' in r['detail'], 'A7 Windows could not start PowerShell: failed, with why', r)
    f = fresh(sets=False, ends=2)
    r = L.allow(wait=2)
    check(r == {'state': 'off', 'said': 'failed', 'detail': 'Windows could not add the rules (2).'}, 'A8 the worker ended before the rules were in: failed', r)
    f = fresh(sets=False)
    t0 = time.monotonic()
    r = L.allow(wait=0.6)
    check(r['said'] == 'failed' and r['detail'] == 'Windows did not add the rules in time.' and time.monotonic() - t0 < 5, 'A9 slow: after the wait it says failed', r)
    f.ev[f.events[0]] = True
    check(L.status() == {'state': 'on', 'said': '', 'detail': ''}, 'A10 ... and when the rules come after all, on', L.status())
    f = fresh(sets=False)
    L.allow(wait=0.3)
    r = L.allow(wait=0.3)
    check(len(f.scripts) == 2 and 'W1' in f.closed and f.events[0] in f.closed, 'A11 pressed again after a slow one: a new question; the old worker is let go '
          '(it removes its own rules: W7)', (f.scripts and len(f.scripts), f.closed))
    # one question at a time: a press while Windows asks returns at once
    f = fresh()
    go = threading.Event()
    real_admin = f.admin
    f_admin_calls = []

    def slow_admin(script):
        f_admin_calls.append(1)
        go.wait(10)
        return real_admin(script)
    L._admin = slow_admin
    th = threading.Thread(target=L.allow, kwargs={'wait': 2})
    th.start()
    asking = wait_for(lambda: L.status()['state'] == 'asking', 5)
    r = L.allow(wait=2)
    go.set()
    th.join(10)
    check(asking and r['state'] == 'asking' and len(f_admin_calls) == 1 and L.status()['state'] == 'on', 'A12 while Windows asks: a second press asks no second time', (asking, r))
    # an error inside never leaves the page asking
    f = fresh()
    L.owner = lambda: (_ for _ in ()).throw(RuntimeError('no psutil'))
    r = L.allow(wait=2)
    check(r['state'] == 'off' and r['said'] == 'failed' and 'RuntimeError' in r['detail'] and not f.scripts, 'A13 anything unexpected: failed, never stuck asking', r)
    # the start: rules of an editor that is gone
    f = fresh(read=['AstraXO-LAN-777-1795400000000-0123abcd-TCP', 'AstraXO-LAN-778-1795400000000-0123abcd-TCP', 'Not ours'])
    f.starts[778] = 1795400000500                   # still running: its rules are not left
    r = L.check_stale()
    check(r['state'] == 'off' and not f.reads, 'A14 a start without the note in the data folder reads nothing', f.reads)
    (TMP / 'data').mkdir(parents=True, exist_ok=True)
    (TMP / 'data' / 'lan_access.json').write_text(json.dumps({'groups': [g, 'not a group', 'AstraXO.LocalNetwork.0123456789abcdef']}), 'utf-8')
    r = L.check_stale()
    check(r['state'] == 'stale' and f.reads == [[g, 'AstraXO.LocalNetwork.0123456789abcdef']] and not f.scripts and r['detail'].startswith('1 rule'),
          'A15 with the note: one read (no question, no change) finds a rule left by an editor that is gone: stale', (r, f.reads))
    # Remove: Windows asks once, the same cleanup on the noted groups
    f.workers = {}
    f.ends = 0
    r = L.remove(wait=1)
    check(r == {'state': 'off', 'said': '', 'detail': ''} and len(f.scripts) == 1 and f.scripts[0] == L.cleanup_script([g, 'AstraXO.LocalNetwork.0123456789abcdef'])
          and note() is None and 'W1' in f.closed, 'A16 Remove: one question, the cleanup of the noted groups, then off and the note goes', (r, note()))
    r = L.remove(wait=1)
    check(r['state'] == 'off' and len(f.scripts) == 1, 'A17 Remove when nothing is left: no question')
    for answer, ends, want in (('no', None, ('stale', 'refused')), ('broken', None, ('stale', 'failed')), ('yes', 1, ('stale', 'failed')), ('yes', None, ('stale', 'failed'))):
        f = fresh(answer=answer, ends=ends, read=['AstraXO-LAN-777-1795400000000-0123abcd-TCP'])
        L._mark([g])
        L.check_stale()
        r = L.remove(wait=0.2)
        check((r['state'], r['said']) == want and note() == [g], 'A18 Remove, %s: still stale, said %s, the note stays' % (
            {'no': 'No in the Windows window', 'broken': 'Windows could not start it'}.get(answer, 'Windows could not remove them' if ends else 'no answer in time'), want[1]), r)
    f = fresh(read=['AstraXO-LAN-4321-1795400000000-0123abcd-TCP'])
    f.starts[4321] = 1795400000000
    L._mark([g])
    r = L.check_stale()
    check(r['state'] == 'off' and note() == [g], 'A19 rules of an editor that still runs: not stale, the note stays', (r, note()))
    f = fresh(read=[])
    L._mark([g])
    r = L.check_stale()
    check(r['state'] == 'off' and note() is None, 'A20 nothing left: the note goes, the next start reads nothing', note())
    f = fresh(read=OSError('access denied'))
    L._mark([g])
    r = L.check_stale()
    check(r['state'] == 'off' and note() == [g] and 'Could not read' in r['detail'], 'A21 the rules could not be read: nothing changes, the next start looks again', r)
    # stale, then Allow: the worker removes those rules too (W2), and it is on
    f = fresh(read=['AstraXO-LAN-777-1795400000000-0123abcd-TCP'])
    L._mark([g])
    L.check_stale()
    r = L.allow(wait=2)
    check(r['state'] == 'on' and len(f.scripts) == 1 and L._LEFT in f.scripts[0], 'A22 stale, then Allow: one question; the worker removes the left rules first', r)
    f = fresh(answer='no', read=['AstraXO-LAN-777-1795400000000-0123abcd-TCP'])
    L._mark([g])
    L.check_stale()
    r = L.allow(wait=2)
    check(r == {'state': 'stale', 'said': 'refused', 'detail': ''} and note() == [g], 'A23 stale, then No to Allow: still stale (and noted)', r)
    # not Windows: nothing at all
    restore()
    L.WINDOWS = False
    for k in ('_admin', '_read_names', '_event', '_ended', '_is_set', 'owner'):
        setattr(L, k, never)
    n = len(ASKED)
    out = [L.status(), L.allow(), L.remove(), L.check_stale()]
    check(all(o == {'state': 'unsupported', 'said': '', 'detail': ''} for o in out) and len(ASKED) == n,
          'A24 Mac and Linux: unsupported, and nothing is called', out)
    restore()


# ---------------------------------------------------------------------------------------------------------------------
def t_app():
    import app
    from http.server import ThreadingHTTPServer
    check(app.lan_access is L, 'E1 app.py uses engine/lan_access.py')
    app.DATA = TMP / 'appdata'                      # never the editor's real data folder
    app.DATA.mkdir(parents=True, exist_ok=True)
    app.AXO_TOKEN = ''
    app.G.server = 'http://127.0.0.1:9'             # nothing here may reach GarlicSaves, the PS5 or the LAN
    app.G.reachable = lambda: True
    app.probe_host = lambda host: None
    app.same_subnet = lambda host: True
    app.run_tool = lambda args, timeout=120: ''
    srv = ThreadingHTTPServer(('127.0.0.1', 0), app.H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()

    def call(method, path, body=None):
        h = http.client.HTTPConnection('127.0.0.1', srv.server_address[1], timeout=20)
        h.request(method, path, body=None if body is None else json.dumps(body), headers={'Content-Type': 'application/json'})
        r = h.getresponse()
        out = json.loads(r.read() or b'{}')
        h.close()
        return r.status, out
    try:
        restore()
        f = Fake()
        go = threading.Event()
        asked = []
        real_admin = f.admin

        def slow_admin(script):
            asked.append(script)
            go.wait(10)
            return real_admin(script)
        L._admin = slow_admin
        code, st = call('GET', '/api/state')
        check(code == 200 and st.get('lan') == {'state': 'off', 'said': '', 'detail': ''}, 'E2 /api/state has state.lan', st.get('lan'))
        t0 = time.monotonic()
        code, st = call('POST', '/api/lan_allow', {})
        check(code == 200 and st['lan']['state'] == 'asking' and time.monotonic() - t0 < 5, 'E3 a press answers at once while Windows asks', st.get('lan'))
        code, st = call('POST', '/api/lan_allow', {})
        check(code == 200 and wait_for(lambda: len(asked) == 1, 2) and len(asked) == 1, 'E4 a second press asks no second time', len(asked))
        go.set()
        ok = wait_for(lambda: call('GET', '/api/state')[1]['lan']['state'] == 'on', 10)
        check(ok and L.DIR == app.DATA and (app.DATA / 'lan_access.json').exists(), 'E5 then on, and the note is in the editor\'s data folder')
        lines = [x['m'] for x in app.JOB['log'] if 'Local network access' in x['m']]
        check(lines and 'on until the editor closes' in lines[-1] and PROG not in ' '.join(lines) and 'Program Files' not in ' '.join(lines),
              'E6 the log says it, naming no path', lines)
        check({'/api/lan_allow', '/api/lan_remove'} <= app.PHONE_ONLY_PC, 'E7 not from the phone page: Windows asks on the PC')
        # No in the Windows window, then the log says so
        restore()
        f = Fake(answer='no')
        call('POST', '/api/lan_allow', {})
        ok = wait_for(lambda: call('GET', '/api/state')[1]['lan']['said'] == 'refused', 10)
        lines = [x['m'] for x in app.JOB['log'] if 'Local network access' in x['m']]
        check(ok and 'got no Yes' in lines[-1], 'E8 No in the Windows window: state.lan says refused, and the log', lines[-1:])
        # the start: rules left by an editor that is gone; then Remove
        restore()
        f = Fake(read=['AstraXO-LAN-777-1795400000000-0123abcd-TCP'], ends=0)
        L.DIR = app.DATA
        L._mark([L.group(PROG)])
        app.lan_start()
        code, st = call('GET', '/api/state')
        lines = [x['m'] for x in app.JOB['log'] if 'Local network access' in x['m']]
        check(st['lan']['state'] == 'stale' and 'still in Windows Firewall' in lines[-1], 'E9 the start finds rules left behind: state stale, and the log', (st['lan'], lines[-1:]))
        code, st = call('POST', '/api/lan_remove', {})
        ok = wait_for(lambda: call('GET', '/api/state')[1]['lan']['state'] == 'off', 10)
        lines = [x['m'] for x in app.JOB['log'] if 'Local network access' in x['m']]
        check(code == 200 and ok and len(f.scripts) == 1 and 'New-NetFirewallRule' not in f.scripts[0] and lines[-1].endswith('earlier session: removed'),
              'E10 /api/lan_remove: one question, the cleanup, then off, and the log', lines[-1:])
        src = (HERE / 'app.py').read_text('utf-8')
        main = src[src.index('\ndef main():'):]
        later = src[src.find('\ndef lan_start_later():'):]
        later = later[:later.find('\ndef ', 1)]
        # 2.1.17 (the start stays light): no longer at the start itself, but once the page is up; engine/test_start_light.py L
        # runs lan_start_later both ways (not before the page's first /api/state; once, LAN_START_DELAY s after it)
        check('threading.Thread(target=lan_start_later, daemon=True).start()' in main and 'lan_access.WINDOWS' in main[:main.index('lan_start')]
              and 'target=lan_start,' not in main and 'lan_start()' not in main
              and 0 <= later.find('STATE_ASKED.wait()') < later.find('time.sleep(LAN_START_DELAY)') < later.find('lan_start()'),
              'E11 main() looks for rules left behind in a thread, on Windows only: once the page is up (its first /api/state, '
              'then LAN_START_DELAY s), never at the start itself')
        # Mac / Linux: refused, nothing called
        restore()
        L.WINDOWS = False
        n = len(ASKED)
        code, out = call('POST', '/api/lan_allow', {})
        code2, st = call('GET', '/api/state')
        check(code == 409 and out.get('error') == 'bad_request' and st['lan']['state'] == 'unsupported' and len(ASKED) == n,
              'E12 not Windows: the press is refused, state.lan says unsupported, nothing is called', (code, out, st.get('lan')))
    finally:
        go.set()
        srv.shutdown()
        restore()


# ---------------------------------------------------------------------------------------------------------------------
# F: the review's fixes (2.1.11). Every one of these failed on 4fb9687.
PY = r'C:\Users\Jo\AppData\Local\Programs\Python\Python312\python.exe'
ME = "$me = '4321'; $at = '1795400000000';"          # the Fake editor (4321, 1795400000000) in a script


def t_review():
    g = L.group(PROG)
    mine = getattr(L, '_MINE', '\0')
    # M1: a worker that is killed while on never runs its cleanup: its two rules stay
    for code in (1, 4):
        f = fresh()
        L.allow(wait=2)
        f.workers['W1'] = code
        r = L.status()
        check(r['state'] == 'stale' and 'still in Windows Firewall' in r['detail'] and 'W1' in f.closed,
              'F1 M1 the worker ended without its cleanup (exit %d: killed, or a rule it could not remove): its rules are left '
              'from before (stale), never off' % code, r)
    for code in (2, 3):
        f = fresh()
        L.allow(wait=2)
        f.workers['W1'] = code
        r = L.status()
        check(r['state'] == 'off' and r['said'] == 'failed', 'F2 M1 it ended after its cleanup (exit %d): off, as before' % code, r)
    f = fresh()
    L.allow(wait=2)
    f.workers['W1'] = 1
    L.status()
    r = L.allow(wait=2)
    s = f.scripts[-1] if f.scripts else ''
    check(r['state'] == 'on' and len(f.scripts) == 2 and mine in s and ME in s and s.index(mine) < s.index('New-NetFirewallRule'),
          'F3 M1 Allow again after that: one question; the new worker first removes this editor\'s own rules that are not its own '
          'two (the killed worker\'s), then adds its two', (r, s[:300]))
    f = fresh()
    L.allow(wait=2)
    f.workers['W1'] = 1
    L.status()
    f.ends = 0
    r = L.remove(wait=1)
    s = f.scripts[-1] if len(f.scripts) == 2 else ''
    check(r['state'] == 'off' and 'New-NetFirewallRule' not in s and mine in s and ME in s,
          'F4 M1 or Remove it: one question; the cleanup takes this editor\'s own rules too; then off', (r, s[:200]))
    f = fresh(sets=False, ends=1)
    r = L.allow(wait=2)
    check(r['state'] == 'stale' and r['said'] == 'failed', 'F5 M1 the worker is killed before it said the rules are in: they may be '
          'in, so left from before (stale), never off', r)
    # L2: a source run lets in its python.exe
    f = fresh()
    L.program = lambda: PY
    a = L.status()
    L.program = lambda: PY.replace('python.exe', 'pythonw.exe')
    b = L.status()
    L.program = lambda: r'C:\python\GTA6SaveEditor.exe'
    c = L.status()
    check(a.get('source') is True and b.get('source') is True and 'source' not in c,
          'F6 L2 run from source (a python*.exe): state.lan says source; the packaged program does not', (a, b, c))
    # L3: an Allow while the start reads Windows' rules: its note stays
    f = fresh(read=[])
    L._mark([g])

    def read_and_press(groups):
        f.reads.append(list(groups))
        L.allow(wait=2)                             # the user presses Allow while the start reads
        return []                                   # read before the worker added its rules
    L._read_names = read_and_press
    r = L.check_stale()
    check(r['state'] == 'on' and note() == [g], 'F7 L3 Allow while the start reads the rules: the start does not delete the note '
          'Allow wrote (a crash after it is still found)', (r, note()))
    # L4: Remove keeps the group of another copy that still runs
    other, third = L.group(r'C:\Other copy\GTA6SaveEditor.exe'), L.group(r'C:\Third\GTA6SaveEditor.exe')
    f = fresh(read=['AstraXO-LAN-777-1795400000000-0123abcd-TCP'], ends=0)
    f.starts[555] = 1795400009000                   # the other copy runs; the third is gone
    (TMP / 'data').mkdir(parents=True, exist_ok=True)
    (TMP / 'data' / 'lan_access.json').write_text(json.dumps({'groups': [g, other, third], 'by': {other: [555, 1795400009000],
                                                                                                  third: [556, 1795400009000]}}), 'utf-8')
    L.check_stale()
    r = L.remove(wait=1)
    check(r['state'] == 'off' and note() == [other], 'F8 L4 Remove keeps in the note the group of another copy that still runs, '
          'and only that', (r, note()))
    f = fresh()
    L.allow(wait=2)
    try:
        by = json.loads((TMP / 'data' / 'lan_access.json').read_text('utf-8')).get('by')
    except (OSError, ValueError):
        by = None
    check(by == {g: [4321, 1795400000000]}, 'F9 L4 the note says which editor noted the group (its id and start)', by)
    # L5: whole names and groups only
    f = fresh()
    ok = 'AstraXO-LAN-777-1795400000000-0123abcd-TCP'
    got = L.left_by_gone([ok + '\n', 'AstraXO-LAN-\u0667\u0667\u0667-1795400000000-0123abcd-TCP', 'x' + ok, ok])
    (TMP / 'data').mkdir(parents=True, exist_ok=True)
    (TMP / 'data' / 'lan_access.json').write_text(json.dumps({'groups': [g + '\n', g, g + 'x']}), 'utf-8')
    check(got == [ok] and L._marked() == [g], 'F10 L5 a rule name or group with a line end, other digits or more letters is not ours',
          ascii((got, L._marked())))
    # L6: an error after the event was made: it is let go of
    f = fresh()

    def bad_admin(script):
        raise ValueError('not an OSError')
    L._admin = bad_admin
    r = L.allow(wait=2)
    check(r['state'] == 'off' and r['said'] == 'failed' and 'ValueError' in r['detail'] and f.events and f.events[0] in f.closed
          and L.S['event'] is None, 'F11 L6 any error after the event was made: failed, and the event is let go of', (r, f.closed))
    # L7: the network's category (read without admin)
    net = getattr(L, 'network_of', lambda lines: None)
    cases = [(['Public Internet NoTraffic'], 'public'), (['Private Internet Internet', 'Public NoTraffic NoTraffic'], 'private'),
             (['Public Internet NoTraffic', 'Private LocalNetwork NoTraffic'], 'public'),     # the one with internet counts
             (['Private Internet NoTraffic', 'Public Internet NoTraffic'], 'private'),        # one Private: the rule helps there
             (['Public LocalNetwork NoTraffic', 'Private NoTraffic NoTraffic'], 'public'), (['DomainAuthenticated Internet Internet'], 'domain'),
             ([], ''), (['garbage'], '')]
    bad = [(x, want, net(x)) for x, want in cases if net(x) != want]
    check(not bad, 'F12 L7 the category of the network this PC uses: the one with internet first; Public only when every one is', bad)
    f = fresh(profiles=['Public Internet NoTraffic'])
    r = L.allow(wait=2)
    check(r['state'] == 'on' and r.get('network') == 'public' and L.status().get('network') == 'public',
          'F13 L7 Allow on a Public network: the rules go in (for Private), and state.lan says the network is Public', r)
    f = fresh(profiles=['Private Internet NoTraffic'])
    r = L.allow(wait=2)
    f2 = fresh(profiles=OSError('no'))
    r2 = L.allow(wait=2)
    check(r == {'state': 'on', 'said': '', 'detail': ''} and r2 == {'state': 'on', 'said': '', 'detail': ''},
          'F14 L7 on a Private network, or when Windows cannot tell: nothing more is said', (r, r2))


def t_review_ps():
    """F: the review's worker, cleanup and network read in a plain Windows PowerShell with stand-ins (as W and C)."""
    if sys.platform != 'win32':
        return skip('F-ps', 'Windows only')
    if elevated():
        return skip('F-ps', 'this test runs as administrator')
    g, other = L.group(PROG), L.group(r'C:\Other copy\GTA6SaveEditor.exe')
    ed, ed_start = sleeper()
    alive, alive_start = sleeper()
    try:
        old = L.rule_names(ed.pid, ed_start, '0badf00d')          # a worker of this editor that was killed
        live = 'AstraXO-LAN-%d-%d-0123abcd-TCP' % (alive.pid, alive_start)
        gone = 'AstraXO-LAN-999999-1795400000000-0123abcd-UDP'
        elsewhere = 'AstraXO-LAN-%d-%d-0badf00e-TCP' % (ed.pid, ed_start)
        rules = [(old[0], g), (old[1], g), (live, g), (gone, g), (elsewhere, other), ('Something else', g)]
        log = TMP / 'f1.log'
        name = 'Local\\AstraXO-LAN-' + uuid.uuid4().hex
        ev = L._event(name)
        names = L.rule_names(ed.pid, ed_start, 'feedf011')
        w = start_ps(standins(rules, log) + L.worker_script(PROG, g, ed.pid, ed_start, 'feedf011', name))
        set_ = wait_for(lambda: L._is_set(ev, 0) or w.poll() is not None, 60) and L._is_set(ev, 0)
        lines = log_of(log)
        removed = [x[7:] for x in lines if x.startswith('remove ')]
        first_new = next((i for i, x in enumerate(lines) if x.startswith('new ')), len(lines))
        check(set_ and sorted(removed) == sorted(old + [gone]) and all(lines.index('remove ' + n) < first_new for n in old),
              'F20 M1 the worker removes this editor\'s rules of a killed worker (and of editors that are gone) before it adds its '
              'two; not a running editor\'s, not another copy\'s group, not another name', (set_, removed, lines[-8:]))
        ed.kill(); ed.wait(10)
        code = w.wait(30)
        after = log_of(log)[len(lines):]
        check(code == 0 and sorted(x for x in after if x.startswith('remove ')) == sorted('remove ' + n for n in names),
              'F21 M1 ... and when the editor ends it removes exactly its own two (exit 0)', (code, after))
        L._close(ev)
        # the cleanup (Remove it) with this editor's rules: it runs (a sleeper of this test stands for it)
        ed2, ed2_start = sleeper()
        try:
            old2 = L.rule_names(ed2.pid, ed2_start, '0badf00d')
            rules = [(old2[0], g), (old2[1], g), (live, g), (gone, g), ('AstraXO-LAN-%d-%d-0badf00e-TCP' % (ed2.pid, ed2_start), other)]
            log = TMP / 'f2.log'
            try:
                code, out, err = ps(standins(rules, log) + L.cleanup_script([g], (ed2.pid, ed2_start)))
            except TypeError as e:                  # 4fb9687: a cleanup of the groups only
                code, out, err = None, '', repr(e)
            removed = sorted(x[7:] for x in log_of(log) if x.startswith('remove '))
            check(code == 0 and removed == sorted(old2 + [gone]), 'F22 M1 Remove it takes this editor\'s own rules too, and those of '
                  'editors that are gone; not a running editor\'s, not another group\'s (exit 0)', (code, removed, err[-300:]))
        finally:
            ed2.kill(); ed2.wait(10)
    finally:
        for p in (ed, alive):
            if p.poll() is None:
                p.kill()
                p.wait(10)


def t_review_net():
    """F: L7's network read in a plain Windows PowerShell, with a stand-in for Get-NetConnectionProfile."""
    if sys.platform != 'win32':
        return skip('F-net', 'Windows only')
    script = L.profile_script()
    stand = ("function Import-Module { param([Parameter(ValueFromRemainingArguments = $true)]$rest) }\n"
             "function Get-NetConnectionProfile { [CmdletBinding()] param() "
             "[pscustomobject]@{NetworkCategory = 'Public'; IPv4Connectivity = 'Internet'; IPv6Connectivity = 'NoTraffic'}; "
             "[pscustomobject]@{NetworkCategory = 'Private'; IPv4Connectivity = 'NoTraffic'; IPv6Connectivity = 'NoTraffic'} }\n")
    code, out, err = ps(stand + script)
    lines = [x.strip() for x in out.splitlines() if x.strip()]
    e, cmds = parse(script)
    check(code == 0 and lines == ['Public Internet NoTraffic', 'Private NoTraffic NoTraffic'] and L.network_of(lines) == 'public'
          and e == 0 and set(cmds) <= {'ForEach-Object', 'Get-NetConnectionProfile', 'Import-Module'} and '"' not in script,
          'F23 L7 the network read: Get-NetConnectionProfile only (no admin, no firewall command), one line a network', (code, lines, cmds, err[-200:]))


def t_review_app():
    import app
    from http.server import ThreadingHTTPServer
    app.DATA = TMP / 'appdata2'
    app.DATA.mkdir(parents=True, exist_ok=True)
    app.AXO_TOKEN = ''
    app.G.server = 'http://127.0.0.1:9'
    app.G.reachable = lambda: True
    app.probe_host = lambda host: None
    app.same_subnet = lambda host: True
    app.run_tool = lambda args, timeout=120: ''
    srv = ThreadingHTTPServer(('127.0.0.1', 0), app.H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()

    def call(method, path, body=None, ctype='application/json'):
        h = http.client.HTTPConnection('127.0.0.1', srv.server_address[1], timeout=20)
        h.request(method, path, body=None if body is None else json.dumps(body), headers={'Content-Type': ctype} if ctype else {})
        r = h.getresponse()
        out = json.loads(r.read() or b'{}')
        h.close()
        return r.status, out

    def lines():
        return [x['m'] for x in app.JOB['log'] if 'Local network access' in x['m']]
    try:
        # L1: JSON only (another site's page cannot send it without a CORS preflight)
        restore()
        f = Fake()
        res = [call('POST', '/api/lan_allow', {}, ctype=c) for c in (None, 'text/plain', 'application/x-www-form-urlencoded', 'multipart/form-data')]
        time.sleep(0.3)
        st = call('GET', '/api/state')[1]
        check(all(c == 409 and o.get('error') == 'bad_request' for c, o in res) and not f.scripts and st['lan']['state'] == 'off',
              'F30 L1 /api/lan_allow without Content-Type: application/json (a form or a plain text post) is refused; nothing asked', res)
        res = [call('POST', '/api/lan_remove', {}, ctype=c)[0] for c in (None, 'text/plain')]
        check(res == [409, 409] and not f.scripts, 'F31 L1 /api/lan_remove the same', res)
        code, st = call('POST', '/api/lan_allow', {}, ctype='application/json; charset=utf-8')
        ok = wait_for(lambda: call('GET', '/api/state')[1]['lan']['state'] == 'on', 10)
        check(code == 200 and ok and len(f.scripts) == 1, 'F32 L1 the editor\'s own page (application/json) still presses it', code)
        # L6: "removed" only when something was removed
        restore()
        f = Fake()
        n = len(lines())
        code, st = call('POST', '/api/lan_remove', {})
        ok = wait_for(lambda: len(lines()) > n, 5)
        check(code == 200 and ok and not lines()[-1].endswith('removed') and 'nothing to remove' in lines()[-1] and not f.scripts,
              'F33 L6 Remove with nothing left from before: no question, and the log does not say removed', lines()[-1:])
        # L7: the start reads the network's category; a Public one is said in state.lan and the log
        restore()
        f = Fake(profiles=['Public Internet NoTraffic'])
        app.lan_start()
        st = call('GET', '/api/state')[1]
        check(st['lan'].get('network') == 'public' and 'Public' in lines()[-1] and 'Program Files' not in lines()[-1],
              'F34 L7 the start reads the network (no admin): Public is in state.lan and the log', (st['lan'], lines()[-1:]))
        f.profiles = ['Private Internet NoTraffic']
        getattr(app, 'lan_net', lambda: None)()
        ok = wait_for(lambda: 'network' not in call('GET', '/api/state')[1]['lan'], 5)
        src = (HERE / 'app.py').read_text('utf-8')
        diag = src[src.index("if path == '/api/diagnose':"):][:300]
        check(ok and 'lan_net()' in diag.split('return')[0], 'F35 L7 Health check reads it again (a thread); Private: nothing more said', diag[:160])
        restore()
        f = Fake(profiles=['Public Internet NoTraffic'])
        call('POST', '/api/lan_allow', {})
        ok = wait_for(lambda: call('GET', '/api/state')[1]['lan']['state'] == 'on', 10)
        check(ok and 'on until the editor closes' in lines()[-1] and 'Public' in lines()[-1], 'F36 L7 on, on a Public network: the log says '
              'it helps only on a Private network', lines()[-1:])
        # L2: a source run: state.lan says so
        restore()
        f = Fake()
        L.program = lambda: PY
        st = call('GET', '/api/state')[1]
        check(st['lan'].get('source') is True, 'F37 L2 a source run: state.lan.source', st['lan'])
    finally:
        srv.shutdown()
        restore()

def main():
    t0 = time.monotonic()
    guard()
    try:
        for name, fn in (('R the rules', t_rules), ('W the worker', t_worker), ('C the cleanup and the read', t_cleanup),
                         ('A allow, remove, the start', t_allow), ('E app.py', t_app), ('F the review: fakes', t_review),
                         ('F the review: PowerShell', t_review_ps), ('F the review: the network read', t_review_net),
                         ('F the review: app.py', t_review_app)):
            print('---- ' + name, flush=True)
            t1 = time.monotonic()
            try:
                fn()
            except Exception:
                check(False, '%s raised' % name, traceback.format_exc()[-1500:])
            finally:
                restore()
            print('     (%.1f s)' % (time.monotonic() - t1), flush=True)
        check(not ASKED, 'Windows was never asked for administrator rights, and its firewall never read', ASKED)
    finally:
        shutil.rmtree(TMP, ignore_errors=True)
    print('%d/%d passed, %d skipped (%.0f s)' % (len(PASSED), len(PASSED) + len(FAILED), len(SKIPPED), time.monotonic() - t0))
    sys.exit(1 if FAILED else 0)


if __name__ == '__main__':
    main()
