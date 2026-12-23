# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
"""Local network access (2.1.11, Windows): one click lets the PS5 reach this editor, until the editor closes.

WHY
  A user (PS5 Pro, Ethernet, a Private network) had pairing time out ("pairing timed out before the PS5 request arrived"; the
  PS5 said it could not find the other console). It worked at once after he pressed "Allow local network access" in
  GarlicSaves' own GarlicTransfer. Pairing and the upload wait for the PS5: their helpers (poc.dt_pair, poc.dt_source; app.py
  PORT_HELPERS) listen on UDP 1006 (the PS5's search), TCP 1004 (its commands) and TCP 1005 (the upload's data), and Windows
  Defender Firewall drops what the PS5 sends when no rule lets this program in on that network: Windows' own question, the
  first time a program listens, was never shown, or answered for another network type or another copy of the editor.

WHAT GARLICTRANSFER'S BUTTON DOES (its source, GPL-3.0, electron/windows_firewall.ps1 and .cjs of 0.4.25: read, not run)
  An elevated Windows PowerShell (one UAC question) adds two inbound Allow rules in a group of its own: TCP 1004-1005 and
  UDP 1006, remote address LocalSubnet, every network profile, edge traversal blocked, for any program. It watches
  GarlicTransfer and removes the two rules when it exits; rules a worker could not remove go the next time. Windows 11 has no
  app permission for the local network (the privacy consent store has none, build 26300): the firewall is what it opens.

WHAT THIS DOES: the same way, in our own code, and narrower
  Only this editor's own program (the image of this engine's process: the packaged GTA6SaveEditor.exe, or the python.exe
  that runs the source; the helpers run as that same program, app.py py_cmd), only inbound, only on Private networks, only
  from the local subnet, only TCP 1004-1005 and UDP 1006, edge traversal blocked. Two rules, in a group of the program's path:
      AstraXO-LAN-<editor pid>-<editor start, ms since 1970>-<8 hex>-TCP and ...-UDP
      group AstraXO.LocalNetwork.<the first 16 hex of SHA-256 of the program's path, upper case>
  Windows asks once (UAC). The elevated Windows PowerShell (Microsoft's own; the script is on its command line in plain text,
  no file, so Windows shows it under "Show more details" of its question, as engine/ipv6.py does) removes the rules of this
  group whose editor is gone, adds the two, says so (a named event this editor made), waits until
  the editor's process ends and removes its two rules. Nothing else: no other rule, no firewall setting, no outbound rule. A
  Block rule for this program (Windows makes one when its own firewall question gets Cancel) still wins over any Allow rule;
  that rule stays the user's.
  A PC that shuts down with the editor open can end the worker before it removes the rules. So this editor notes the group
  in its data folder (lan_access.json) before it asks, and the next start reads (no question, no change) whether rules of
  that group were left by an editor that is gone: then the state is 'stale' and the page offers to remove them (one UAC
  question, the same cleanup); pressing Allow removes them too. Without that note the start reads no firewall rule (it reads
  only the network's category, review L7).

Every call that asks Windows, starts a process or reads the rules is a small function here (_admin, _ended, _event, _is_set,
_close, _read_names, _read_profiles, _started, owner, program), so engine/test_lan_access.py replaces them all: the tests
never change the firewall and never talk to a PS5. Windows only: elsewhere status() says 'unsupported' and the page shows
nothing.

REVIEW (2.1.11)
  M1 a worker that is killed (Task Manager, an antivirus) never runs its cleanup: its two rules stay. status() then says
     'stale' (left from before), not 'off'; the next worker and the cleanup also remove this editor's own rules that are
     not the new worker's (_MINE).
  L2 status() says source: True when the program is a python*.exe (a source run: the rule lets in that Python).
  L3 the start's check never deletes a note that allow() (or another copy) wrote meanwhile (NOTE_LOCK, _GEN, compare).
  L4 the note keeps who noted each group ('by': pid and start); Remove keeps the groups of copies that still run.
  L7 the category of the network this PC uses (Get-NetConnectionProfile, no admin): status() says network: 'public' when it
     is Public, where a rule for Private networks cannot help.
"""
import hashlib
import json
import os
import re
import sys
import threading
import time
import uuid
from pathlib import Path

WINDOWS = sys.platform == 'win32'
PORTS = (('TCP', '1004,1005'), ('UDP', '1006'))                # app.py PS5_PORTS: the helpers listen there for the PS5
NAME_RE = re.compile(r'AstraXO-LAN-([0-9]+)-([0-9]+)-[0-9a-f]{8}-(TCP|UDP)')     # fullmatch only (review L5)
GROUP_RE = re.compile(r'AstraXO\.LocalNetwork\.[0-9a-f]{16}')
READY_WAIT = 90                 # seconds the elevated worker gets to add the rules once Windows said Yes (GarlicTransfer: 90)
CLEANUP_WAIT = 60               # seconds the cleanup gets
SAME_START = 2000               # ms: a process with the noted id that started within this of the noted start is that editor
DIR = None                      # app.py: its data folder. lan_access.json there: the groups this editor asked Windows for
DESCRIPTION = ('Lets the PS5 reach Astra XO for pairing and uploads (TCP 1004-1005, UDP 1006): this program only, local '
               'network only. Astra XO removes it when the editor closes.')
LOCK = threading.Lock()
NOTE_LOCK = threading.RLock()   # every read-change-write of the note (review L3)
_GEN = [0]                      # how often this editor wrote the note: the start's check deletes it only if nobody wrote meanwhile
S = {'state': 'off', 'said': '', 'detail': '', 'worker': None, 'event': None, 'network': ''}
# state: off | asking (Windows asks, or the worker works) | on | stale (rules left from before: an editor that is gone, or a
#        worker of this editor that was killed)
# said: '' | refused (the user did not say Yes to Windows) | failed (Windows could not do it): the last press, when it did not work
# network: '' (not known) | public | private | domain: the category of the network this PC uses (review L7)
GONE = (0, 2, 3)                # the worker's exit codes after its cleanup ran: its rules went with it (4 or a kill: they stay)
STOPPED = 'The helper that let the PS5 in has stopped.'
STOPPED_LEFT = 'The helper that let the PS5 in has stopped; its rules are still in Windows Firewall.'


def program():
    """The program the PS5 connects to: the image of this engine's process. The helpers that listen run as the same image
    (app.py py_cmd): the packaged exe itself, or the python.exe that runs the source (a venv's python.exe only starts it)."""
    try:
        import psutil
        return os.path.abspath(psutil.Process().exe())
    except Exception:
        return os.path.abspath(sys.executable)


def group(prog=None):
    """The rule group of this program's path: the rules of another copy of the editor are not this copy's."""
    return 'AstraXO.LocalNetwork.' + hashlib.sha256((prog or program()).upper().encode('utf-8')).hexdigest()[:16]


def owner():
    """(this engine's process id, its start in ms since 1970): the rules name the editor they are for."""
    import psutil
    pid = os.getpid()
    return pid, int(round(psutil.Process(pid).create_time() * 1000))


def rule_names(pid, start, token):
    return ['AstraXO-LAN-%d-%d-%s-%s' % (pid, start, token, proto) for proto, _ in PORTS]


_QUOTES = "'\u2018\u2019\u201a\u201b"   # PowerShell takes each of these as a single quote: doubled, each stays a letter


def _q(s):
    """A PowerShell single-quoted (verbatim) string: nothing in it is run or expanded."""
    s = str(s)
    for c in _QUOTES:
        s = s.replace(c, c + c)
    return "'" + s + "'"


def _list(items):
    return '@(' + ', '.join(_q(x) for x in items) + ')'


_HEAD = "$ErrorActionPreference = 'Stop'; $env:PSModulePath = $PSHOME + '\\Modules'; "
_ALIVE = ("function Alive([int]$id, [long]$ms) { try { $p = [Diagnostics.Process]::GetProcessById($id); "
          "return [Math]::Abs([DateTimeOffset]::new($p.StartTime.ToUniversalTime()).ToUnixTimeMilliseconds() - $ms) -lt %d } "
          "catch { return $false } }; " % SAME_START)
# the rules of $group that an editor which is gone left: names of ours only, in our group only, never another rule
_LEFT = ("$left = @(Get-NetFirewallRule -PolicyStore PersistentStore -Group $group -ErrorAction SilentlyContinue | Where-Object { "
         "$_.Name -cmatch '^AstraXO-LAN-(\\d+)-(\\d+)-[0-9a-f]{8}-(TCP|UDP)$' -and -not (Alive ([int]$Matches[1]) ([long]$Matches[2])) }); ")
# review M1: and this editor's own rules ($me, $at) that are not $names: those of a worker of this editor that was killed.
# Only while this editor runs (then none of them is in $left already: one rule is never removed twice)
_MINE = ("$left += @(Get-NetFirewallRule -PolicyStore PersistentStore -Group $group -ErrorAction SilentlyContinue | Where-Object { "
         "$_.Name -cmatch '^AstraXO-LAN-(\\d+)-(\\d+)-[0-9a-f]{8}-(TCP|UDP)$' -and $Matches[1] -ceq $me -and $Matches[2] -ceq $at "
         "-and $names -cnotcontains $_.Name -and (Alive ([int]$me) ([long]$at)) }); ")


def _me(pid, start):
    return '$me = %s; $at = %s; ' % (_q(int(pid)), _q(int(start)))


def rule_command(name, proto, ports):
    """One of the two rules, exactly as the worker adds it."""
    return ("New-NetFirewallRule -PolicyStore PersistentStore -Name %s -Group $group -DisplayName %s -Description %s "
            "-Direction Inbound -Action Allow -Enabled True -Profile Private -Program $program -Protocol %s -LocalPort %s "
            "-RemoteAddress LocalSubnet -EdgeTraversalPolicy Block | Out-Null; "
            % (_q(name), _q('Astra XO local network access (%s)' % proto), _q(DESCRIPTION), proto, ports))


def worker_script(prog, grp, pid, start, token, event):
    """The elevated worker (Windows PowerShell 5.1). Holds the editor's process (pid, start) first; then our left rules of the
    group out, the two rules in, the event set; waits until the editor ends; then (finally, also after an error) removes its
    two rules. Exit code 0: done; 2: an error; 3: the editor was not running; 4: a rule could not be removed."""
    names = rule_names(pid, start, token)
    return (_HEAD + "$group = %s; $program = %s; $names = %s; $code = 2; " % (_q(grp), _q(prog), _list(names)) + _me(pid, start) + _ALIVE
            + "try { Import-Module NetSecurity; $e = [Diagnostics.Process]::GetProcessById(%d); $null = $e.Handle; "
              "if ([Math]::Abs([DateTimeOffset]::new($e.StartTime.ToUniversalTime()).ToUnixTimeMilliseconds() - %d) -ge %d) "
              "{ $code = 3; throw 'The editor is not running.' }; " % (pid, start, SAME_START)
            + "try { " + _LEFT + _MINE + "$left | Remove-NetFirewallRule } catch { }; "
            + ''.join(rule_command(n, proto, ports) for n, (proto, ports) in zip(names, PORTS))
            + "$ready = [Threading.EventWaitHandle]::OpenExisting(%s); $null = $ready.Set(); $ready.Dispose(); " % _q(event)
            + "$e.WaitForExit(); $code = 0 } catch { } finally { foreach ($n in $names) { try { "
              "Get-NetFirewallRule -PolicyStore PersistentStore -Name $n -ErrorAction SilentlyContinue | Remove-NetFirewallRule "
              "} catch { $code = 4 } } }; exit $code")


def cleanup_script(groups, mine=None):
    """The elevated cleanup: the rules of these groups that an editor which is gone left, and this editor's own (mine: its
    (pid, start); remove() lets go of its worker first, so none of them is held). Exit code 0: done; 1: not done."""
    pid, start = mine or owner()
    return (_HEAD + "$names = @(); " + _me(pid, start) + _ALIVE + "try { Import-Module NetSecurity; foreach ($group in %s) { " % _list(groups)
            + _LEFT + _MINE + "$left | Remove-NetFirewallRule }; exit 0 } catch { exit 1 }")


def profile_script():
    """Reads (no admin, no change) each network this PC is on: its category and its IPv4 and IPv6 connectivity, one a line
    ('Public Internet NoTraffic'). Exit code 0: read (no network is no error); 1: Windows could not tell."""
    return (_HEAD + "try { Import-Module NetConnection; Get-NetConnectionProfile -ErrorAction SilentlyContinue | ForEach-Object { "
            "'{0} {1} {2}' -f $_.NetworkCategory, $_.IPv4Connectivity, $_.IPv6Connectivity }; exit 0 } catch { exit 1 }")


def network_of(lines):
    """The category of the network this PC uses, from profile_script's lines: those with internet first, else those of the
    local network, else all. 'private' when one of them is Private (a rule for Private networks helps), 'public' only when
    every one is Public, 'domain' for a domain network, '' when not known."""
    rows = []
    for x in lines:
        p = str(x).split()
        if len(p) >= 2:
            rows.append((p[0], p[1:]))
    act = []
    for want in (('Internet',), ('LocalNetwork', 'Subnet')):
        act = [c for c, conn in rows if any(k in want for k in conn)]
        if act:
            break
    act = act or [c for c, _ in rows]
    if not act:
        return ''
    if 'Private' in act:
        return 'private'
    if all(c == 'Public' for c in act):
        return 'public'
    return 'domain' if 'DomainAuthenticated' in act else ''


def read_script(groups):
    """Reads (no admin, no change) the names of the rules in these groups, one a line. Exit code 0: read (a group with no rule
    is no error); 1: Windows could not tell."""
    return (_HEAD + "try { Import-Module NetSecurity; $bad = 0; foreach ($group in %s) { Get-NetFirewallRule -PolicyStore "
            "PersistentStore -Group $group -ErrorAction SilentlyContinue -ErrorVariable miss | ForEach-Object { $_.Name }; "
            "$bad += @($miss | Where-Object { $_.CategoryInfo.Category -ne 'ObjectNotFound' }).Count }; if ($bad) { exit 1 }; exit 0 } "
            "catch { exit 1 }" % _list(groups))


def command_line(script):
    """Windows PowerShell's arguments for a script, in plain text. The scripts have no double quote (a Windows path cannot
    have one either), so the script is one argument as it is."""
    if '"' in script:
        raise ValueError('a double quote cannot go on this command line')
    return '-NoLogo -NoProfile -NonInteractive -WindowStyle Hidden -Command "%s"' % script


def _powershell():
    system = os.path.join(os.environ.get('SystemRoot') or r'C:\Windows', 'System32')
    return system, os.path.join(system, 'WindowsPowerShell', 'v1.0', 'powershell.exe')


# ---- the calls to Windows (engine/test_lan_access.py replaces each) ----
def _admin(script):
    """Starts Windows PowerShell as administrator with the script, hidden; Windows asks the user first. -> the process handle;
    None when the user did not say Yes (ERROR_CANCELLED). OSError when Windows could not start it."""
    import ctypes
    from ctypes import wintypes as w

    class Info(ctypes.Structure):
        _fields_ = [('cbSize', w.DWORD), ('fMask', w.ULONG), ('hwnd', w.HWND), ('lpVerb', w.LPCWSTR), ('lpFile', w.LPCWSTR),
                    ('lpParameters', w.LPCWSTR), ('lpDirectory', w.LPCWSTR), ('nShow', ctypes.c_int), ('hInstApp', w.HINSTANCE),
                    ('lpIDList', ctypes.c_void_p), ('lpClass', w.LPCWSTR), ('hkeyClass', w.HKEY), ('dwHotKey', w.DWORD),
                    ('hIcon', w.HANDLE), ('hProcess', w.HANDLE)]
    shell = ctypes.WinDLL('shell32', use_last_error=True)
    user = ctypes.WinDLL('user32', use_last_error=True)
    shell.ShellExecuteExW.argtypes, shell.ShellExecuteExW.restype = [ctypes.POINTER(Info)], w.BOOL
    user.GetForegroundWindow.restype = w.HWND
    system, exe = _powershell()
    info = Info(cbSize=ctypes.sizeof(Info), fMask=0x40 | 0x100 | 0x400, lpVerb='runas', lpDirectory=system, nShow=0,
                hwnd=user.GetForegroundWindow(),        # the window the user clicked in, so Windows asks in front of it
                lpFile=exe, lpParameters=command_line(script))
    try:
        ctypes.WinDLL('ole32').CoInitializeEx(None, 0x2 | 0x4)
    except OSError:
        pass
    if not shell.ShellExecuteExW(ctypes.byref(info)):
        code = ctypes.get_last_error()
        if code == 1223:                        # ERROR_CANCELLED: No, or the question was left until it went away
            return None
        raise OSError('Windows could not start PowerShell as administrator (%d)' % code)
    if not info.hProcess:
        raise OSError('Windows gave no process to watch')
    return info.hProcess


_K = {}


def _kernel():
    if 'k' not in _K:
        import ctypes
        from ctypes import wintypes as w
        k = ctypes.WinDLL('kernel32', use_last_error=True)
        k.WaitForSingleObject.argtypes, k.WaitForSingleObject.restype = [w.HANDLE, w.DWORD], w.DWORD
        k.GetExitCodeProcess.argtypes, k.GetExitCodeProcess.restype = [w.HANDLE, ctypes.POINTER(w.DWORD)], w.BOOL
        k.CreateEventW.argtypes, k.CreateEventW.restype = [ctypes.c_void_p, w.BOOL, w.BOOL, w.LPCWSTR], w.HANDLE
        k.CloseHandle.argtypes, k.CloseHandle.restype = [w.HANDLE], w.BOOL
        _K['k'] = k
    return _K['k']


def _ended(handle, wait):
    """The process's exit code once it ended (waits up to `wait` seconds); None while it runs."""
    import ctypes
    from ctypes import wintypes as w
    k = _kernel()
    if k.WaitForSingleObject(handle, int(wait * 1000)) != 0:
        return None
    code = w.DWORD()
    return int(code.value) if k.GetExitCodeProcess(handle, ctypes.byref(code)) else 1


def _event(name):
    """A new named event (manual reset, not set) of this editor; the worker sets it when the rules are in."""
    import ctypes
    ctypes.set_last_error(0)
    h = _kernel().CreateEventW(None, True, False, name)
    if not h or ctypes.get_last_error() == 183:     # ERROR_ALREADY_EXISTS: not ours
        _close(h)
        raise OSError('the event for the worker could not be made')
    return h


def _is_set(event, wait):
    return _kernel().WaitForSingleObject(event, int(wait * 1000)) == 0


def _close(handle):
    if handle:
        _kernel().CloseHandle(handle)


def _read_names(groups):
    """The names of the rules in these groups (no admin; nothing changes). OSError when they could not be read."""
    import subprocess
    _, exe = _powershell()
    script = read_script(groups)
    if '"' in script:
        raise ValueError('a double quote cannot go on this command line')
    r = subprocess.run([exe, '-NoLogo', '-NoProfile', '-NonInteractive', '-Command', script],
                       capture_output=True, text=True, timeout=60, creationflags=0x08000000)     # CREATE_NO_WINDOW
    if r.returncode != 0:
        raise OSError((r.stderr or '').strip()[:200] or 'the rules could not be read')
    return [x.strip() for x in r.stdout.splitlines() if x.strip()]


def _read_profiles():
    """profile_script's lines (no admin; nothing changes). OSError when Windows could not tell."""
    import subprocess
    _, exe = _powershell()
    r = subprocess.run([exe, '-NoLogo', '-NoProfile', '-NonInteractive', '-Command', profile_script()],
                       capture_output=True, text=True, timeout=30, creationflags=0x08000000)     # CREATE_NO_WINDOW
    if r.returncode != 0:
        raise OSError('the network could not be read')
    return [x.strip() for x in r.stdout.splitlines() if x.strip()]


def _started(pid):
    """When the process with this id started, in ms since 1970; None when there is none."""
    import psutil
    try:
        return int(round(psutil.Process(pid).create_time() * 1000))
    except (psutil.Error, OSError, ValueError):
        return None


# ---- the note in the data folder ----
def _note():
    return Path(DIR) / 'lan_access.json' if DIR else None


def _read_note():
    """(the groups this editor asked Windows for, that may still have rules; {group: [pid, start] of the editor that noted it})."""
    try:
        d = json.loads(_note().read_text('utf-8'))
        groups = [g for g in d.get('groups') if isinstance(g, str) and GROUP_RE.fullmatch(g)]
        by = d.get('by') if isinstance(d.get('by'), dict) else {}
        return groups, {g: [int(by[g][0]), int(by[g][1])] for g in groups if isinstance(by.get(g), list) and len(by[g]) == 2
                        and all(isinstance(x, int) and not isinstance(x, bool) for x in by[g])}
    except (OSError, ValueError, AttributeError, TypeError):
        return [], {}


def _marked():
    """The groups this editor asked Windows for, that may still have rules."""
    return _read_note()[0]


def _write_note(groups, by):
    f = _note()
    if not f:
        return
    with NOTE_LOCK:
        _GEN[0] += 1
        try:
            groups = sorted(set(groups))
            if groups:
                f.parent.mkdir(parents=True, exist_ok=True)
                f.write_text(json.dumps({'groups': groups, 'by': {g: by[g] for g in groups if g in by}}), 'utf-8')
            elif f.exists():
                f.unlink()
        except OSError:
            pass


def _mark(groups):
    """The note says these groups (who noted each stays, for the groups that stay)."""
    with NOTE_LOCK:
        _write_note(groups, _read_note()[1])


def _note_add(g, who):
    """Notes group g, by this editor (who: pid, start). -> whether g was noted before."""
    with NOTE_LOCK:
        groups, by = _read_note()
        had = g in groups
        by[g] = [int(who[0]), int(who[1])]
        _write_note(groups + [g], by)
        return had


def _note_keep(keep):
    """The note keeps only the groups for which keep(group, by) is true."""
    with NOTE_LOCK:
        groups, by = _read_note()
        _write_note([g for g in groups if keep(g, by)], by)


def _alive(pid, start):
    """Runs the process with this id that started at this time (ms since 1970)?"""
    s = _started(int(pid))
    return s is not None and abs(s - int(start)) < SAME_START


def left_by_gone(names):
    """Of these rule names, ours whose editor is gone (no process with its id, or one that started at another time)."""
    out = []
    for n in names:
        m = NAME_RE.fullmatch(n)
        if m and not _alive(m.group(1), m.group(2)):
            out.append(n)
    return out


# ---- what the engine calls ----
def from_source(prog=None):
    """Runs this editor from source (a python*.exe)? Then the rule lets in that Python, whatever it runs (review L2)."""
    try:
        name = os.path.basename(prog or program()).lower()
    except Exception:
        return False
    return name.startswith('python') and name.endswith('.exe')


def _now():
    """state, said, detail; and only when they apply: network 'public' (review L7) and source True (review L2)."""
    out = {'state': S['state'], 'said': S['said'], 'detail': S['detail']}
    if S.get('network') == 'public':
        out['network'] = 'public'
    if from_source():
        out['source'] = True
    return out


def status():
    """What the page shows: {'state': 'unsupported' | 'off' | 'asking' | 'on' | 'stale', 'said': '' | 'refused' | 'failed',
    'detail'} (and network, source: _now). A worker that ended after its cleanup took its rules with it: 'on' turns 'off',
    said 'failed'. One that ended without it (killed, or a rule it could not remove) left them: 'stale' (review M1)."""
    if not WINDOWS:
        return {'state': 'unsupported', 'said': '', 'detail': ''}
    with LOCK:
        if S['worker'] is not None and S['state'] != 'asking':
            code = _ended(S['worker'], 0)
            if code is not None:
                if code not in GONE and S['state'] != 'stale':
                    S.update(state='stale', said='', detail=STOPPED_LEFT)
                elif S['state'] == 'on':
                    S.update(state='off', said='failed', detail=STOPPED)
                _drop()
            elif S['state'] != 'on' and S['said'] == 'failed' and _is_set(S['event'], 0):
                S.update(state='on', said='', detail='')        # Windows was slow, and the rules came after all
        return _now()


def _drop():
    """Lets go of a worker (with LOCK). A worker that still runs keeps its own rules until the editor ends; one that did not
    set the event yet cannot any more, so it removes them at once."""
    _close(S['event'])
    _close(S['worker'])
    S.update(worker=None, event=None)


def _set(state, said='', detail=''):
    with LOCK:
        S.update(state=state, said=said, detail=detail)
    return status()


def refresh_network():
    """Reads the category of the network this PC uses (no admin, nothing changes) for status() (review L7). -> it."""
    if not WINDOWS:
        return ''
    try:
        net = network_of(_read_profiles())
    except Exception:
        net = ''
    with LOCK:
        S['network'] = net
    return net


def check_stale():
    """At the start of the editor (a thread): are rules left by an editor that is gone? Reads only, and only when the data
    folder says this editor asked Windows before."""
    if not WINDOWS:
        return status()
    with NOTE_LOCK:
        gen, (groups, by) = _GEN[0], _read_note()
    if not groups:
        return status()
    try:
        names = _read_names(groups)
    except (OSError, ValueError) as e:
        with LOCK:
            S['detail'] = 'Could not read the firewall rules: %s' % e
        return status()
    left = left_by_gone(names)
    with LOCK:
        if left and S['state'] == 'off':
            S.update(state='stale', said='', detail='%d rule(s) of an earlier session' % len(left))
    if not names:                       # nothing left: nothing to read at the next start. Not when the note changed while
        with NOTE_LOCK:                 # Windows was read (review L3: an Allow, or another copy that uses this data folder)
            if _GEN[0] == gen and _read_note() == (groups, by):
                _note_keep(lambda g, b: g in b and _alive(*b[g]))      # a copy that runs keeps the group it noted
    return status()


def allow(wait=READY_WAIT):
    """The button: Windows asks once; the worker adds the two rules and keeps them until this editor closes. -> status()."""
    if not WINDOWS:
        return status()
    with LOCK:
        if S['state'] in ('asking', 'on'):
            return _now()
        if S['worker'] is not None:     # an earlier worker that was slow: let go of it (it cleans up after itself)
            _drop()
        was = 'stale' if S['state'] == 'stale' else 'off'
        S.update(state='asking', said='', detail='')
    event = handle = None
    held = False                                # review L6: S holds the event and the worker (status() lets go of them)
    try:
        pid, start = owner()
        g = group()
        name = 'Local\\AstraXO-LAN-' + uuid.uuid4().hex
        event = _event(name)
        had = _note_add(g, (pid, start))        # before Windows is asked: a start after a crash still looks
        try:
            handle = _admin(worker_script(program(), g, pid, start, uuid.uuid4().hex[:8], name))
        except OSError as e:
            return _set(was, 'failed', str(e)[:300])
        if handle is None:
            if not had:
                _note_keep(lambda x, by: x != g)    # nothing was asked of the firewall
            return _set(was, 'refused')
        with LOCK:
            S.update(worker=handle, event=event)
            held = True
        refresh_network()                       # review L7, while the worker works: no admin, nothing changes
        end = time.monotonic() + wait
        while True:
            if _is_set(event, 0.25):
                return _set('on')
            code = _ended(handle, 0)
            if code is not None:
                if code not in GONE:            # review M1: ended without its cleanup (killed): its rules may be in
                    return _set('stale', 'failed', STOPPED_LEFT)
                if _is_set(event, 0):           # the rules were in, and the worker ended already (the editor is closing)
                    return _set('off', 'failed', STOPPED)
                return _set(was, 'failed', 'Windows could not add the rules (%d).' % code)
            if time.monotonic() >= end:         # the worker may still finish: status() looks again
                return _set(was, 'failed', 'Windows did not add the rules in time.')
    except Exception as e:                      # never leave the page asking
        return _set(was, 'failed', ('%s: %s' % (type(e).__name__, e))[:300])
    finally:                                    # review L6: the event (and a worker) S does not hold is let go of here
        if not held:
            for h in (event, handle):
                if h is not None:
                    _close(h)


def remove(wait=CLEANUP_WAIT):
    """The rules left from before (state 'stale': an editor that is gone, or a worker of this editor that was killed): Windows
    asks once; the same cleanup the worker does, this editor's own rules too. -> status()."""
    if not WINDOWS:
        return status()
    with LOCK:
        if S['state'] != 'stale':
            return _now()
        if S['worker'] is not None:     # a slow worker of this editor: let go of it (the cleanup takes this editor's rules)
            _drop()
        S.update(state='asking', said='', detail='')
    try:
        groups = _marked()
        handle = _admin(cleanup_script(groups + [x for x in [group()] if x not in groups]))
    except OSError as e:
        return _set('stale', 'failed', str(e)[:300])
    except Exception as e:
        return _set('stale', 'failed', ('%s: %s' % (type(e).__name__, e))[:300])
    if handle is None:
        return _set('stale', 'refused')
    try:
        code = _ended(handle, wait)
    finally:
        _close(handle)
    if code != 0:
        return _set('stale', 'failed', 'Windows did not answer in time.' if code is None else 'Windows could not remove the rules.')
    g = group()
    _note_keep(lambda x, by: x != g and x in by and _alive(*by[x]))     # review L4: another copy that runs keeps its group
    return _set('off')
