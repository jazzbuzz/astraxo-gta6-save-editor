# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
"""IPv6 for the upload (0.9.1).

Some PS5s ask for IPv6 when they fetch the save they are sent: the ones whose power request asks for the newer reply
(vendor/poc/dt_source.py, power_reply_kind; people report PS5 Pro, PS5 Slim and some standard PS5s on system software
14.23). This PC then has to name the IPv6 address of its own network adapter, and many PCs have none: IPv6 is off for that
adapter, or in Windows itself (PC "tweak" tools do that, and then the checkbox of the adapter alone does not help). Without
one, such a PS5 is told this PC's IPv4 address (0.9.2, dt_source.pick_way), which only some of them reach.

  status(host)    is there an IPv6 address on the adapter this PC uses for the PS5? Reads only, sends nothing.
  turn_on(host)   turns IPv6 on for that one adapter. Windows asks the user first. The upload calls it by itself when IPv6
                  is off (0.9.2, app.py's ipv6_for_upload), and the button on the page does.

How Windows is asked and what it is told follows GarlicTransfer's network check (electron/windows_network.ps1, GPL-3.0).
Nothing here talks to the PS5. No address goes to the log.
"""
import ipaddress, os, socket, sys, time

WINDOWS = sys.platform == 'win32'
KEY = r'SYSTEM\CurrentControlSet\Services\Tcpip6\Parameters'
OFF_BIT = 0x10                  # DisabledComponents: IPv6 off on every network adapter (0xFF, the usual tweak, has it too)
PREFER_IPV4 = 0x20              # ... what it is set to instead: IPv6 on, and Windows still uses IPv4 first, as before
ADDRESS_WAIT = 12               # seconds an adapter gets to show its address after IPv6 came on


def addresses():
    """{adapter name: [its IP addresses]} of this PC."""
    import psutil
    out = {}
    for name, rows in psutil.net_if_addrs().items():
        out[name] = [ipaddress.ip_address(a.address.split('%')[0]) for a in rows
                     if a.family in (socket.AF_INET, socket.AF_INET6)]
    return out


def own_address(host):
    """This PC's own IPv4 address towards `host`. A UDP connect only picks the route: nothing is sent."""
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        s.connect((host, 1006))
        return ipaddress.IPv4Address(s.getsockname()[0])


def adapter_to(host):
    """(name, own IPv4 address, has an IPv6 link-local address) of the adapter this PC uses for `host`; None: not known.
    The same rule as dt_source.local_link_local, which the upload itself uses."""
    try:
        own = own_address(host)
        for name, ips in addresses().items():
            if own in ips:
                return name, own, any(a.version == 6 and a.is_link_local for a in ips)
    except Exception:
        pass
    return None


def off_in_windows():
    """True when IPv6 is off in Windows itself (registry), for every adapter."""
    if not WINDOWS:
        return False
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, KEY) as k:
            value, _ = winreg.QueryValueEx(k, 'DisabledComponents')
    except OSError:
        return False
    return isinstance(value, int) and bool(value & OFF_BIT)


def status(host):
    """{'ok': True | False | None (not known), 'adapter': its name or None, 'windows': off in Windows itself,
    'fix': turn_on can be offered}."""
    found = adapter_to(host)
    if not found:
        return {'ok': None, 'adapter': None, 'windows': False, 'fix': False}
    name, _, ok = found
    return {'ok': ok, 'adapter': name, 'windows': not ok and off_in_windows(), 'fix': not ok and WINDOWS}


def command(own):
    """What Windows PowerShell runs as administrator, in plain text (Windows shows it under "Show more details"). The only
    part that varies is this PC's own IPv4 address, so digits and dots. Exit code 0: on; 3: on after a restart of the PC
    (IPv6 was off in Windows itself); 1: Windows refused."""
    own = ipaddress.IPv4Address(str(own))
    return ("$ErrorActionPreference = 'Stop'; $env:PSModulePath = $PSHOME + '\\Modules'; try { "
            "$name = (Get-NetAdapter -InterfaceIndex (Get-NetIPAddress -IPAddress '%s').InterfaceIndex).Name; "
            "Get-NetAdapterBinding -ComponentID ms_tcpip6 | Where-Object { $name -contains $_.Name } | Enable-NetAdapterBinding; "
            "$key = 'HKLM:\\%s'; $off = (Get-ItemProperty -LiteralPath $key).DisabledComponents; "
            "if ($off -band %d) { Set-ItemProperty -LiteralPath $key -Name DisabledComponents -Value %d; exit 3 }; "
            "exit 0 } catch { exit 1 }" % (own, KEY, OFF_BIT, PREFER_IPV4))


def run_as_admin(text, wait=90):
    """Runs `text` in Windows PowerShell as administrator. Windows asks the user first. Returns the exit code, or None when
    the user did not say Yes. Raises OSError when it could not be started or did not end."""
    import ctypes
    from ctypes import wintypes as w

    class Info(ctypes.Structure):
        _fields_ = [('cbSize', w.DWORD), ('fMask', w.ULONG), ('hwnd', w.HWND), ('lpVerb', w.LPCWSTR), ('lpFile', w.LPCWSTR),
                    ('lpParameters', w.LPCWSTR), ('lpDirectory', w.LPCWSTR), ('nShow', ctypes.c_int), ('hInstApp', w.HINSTANCE),
                    ('lpIDList', ctypes.c_void_p), ('lpClass', w.LPCWSTR), ('hkeyClass', w.HKEY), ('dwHotKey', w.DWORD),
                    ('hIcon', w.HANDLE), ('hProcess', w.HANDLE)]
    shell = ctypes.WinDLL('shell32', use_last_error=True)
    kernel = ctypes.WinDLL('kernel32', use_last_error=True)
    user = ctypes.WinDLL('user32', use_last_error=True)
    shell.ShellExecuteExW.argtypes, shell.ShellExecuteExW.restype = [ctypes.POINTER(Info)], w.BOOL
    kernel.WaitForSingleObject.argtypes, kernel.WaitForSingleObject.restype = [w.HANDLE, w.DWORD], w.DWORD
    kernel.GetExitCodeProcess.argtypes = [w.HANDLE, ctypes.POINTER(w.DWORD)]
    kernel.CloseHandle.argtypes = [w.HANDLE]
    user.GetForegroundWindow.restype = w.HWND
    system = os.path.join(os.environ.get('SystemRoot') or r'C:\Windows', 'System32')
    info = Info(cbSize=ctypes.sizeof(Info), fMask=0x40 | 0x100 | 0x400, lpVerb='runas', lpDirectory=system, nShow=0,
                hwnd=user.GetForegroundWindow(),        # the window the user clicked in, so Windows asks in front of it
                lpFile=os.path.join(system, 'WindowsPowerShell', 'v1.0', 'powershell.exe'),
                lpParameters='-NoProfile -NonInteractive -Command "%s"' % text)
    if '"' in text:
        raise OSError('a double quote cannot go on this command line')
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
        raise OSError('Windows gave no process to wait for')
    try:
        if kernel.WaitForSingleObject(info.hProcess, int(wait * 1000)) != 0:
            raise OSError('PowerShell did not finish in time')
        code = w.DWORD()
        if not kernel.GetExitCodeProcess(info.hProcess, ctypes.byref(code)):
            raise OSError('PowerShell gave no exit code')
        return int(code.value)
    finally:
        kernel.CloseHandle(info.hProcess)


def turn_on(host, run=None, wait=ADDRESS_WAIT):
    """Turns IPv6 on for the adapter this PC uses for `host`. Returns
      'on'       the adapter has an IPv6 address now
      'restart'  it was off in Windows itself; it is on after a restart of this PC
      'refused'  the user did not say Yes to Windows: nothing changed
      'none'     Windows turned it on, but the adapter still has no IPv6 address (a VPN, or a restart is needed)
      'failed'   Windows could not do it."""
    found = adapter_to(host)
    if found and found[2]:
        return 'on'
    if not found or not WINDOWS:
        return 'failed'
    code = (run or run_as_admin)(command(found[1]))
    if code is None:
        return 'refused'
    if code not in (0, 3):
        return 'failed'
    end = time.monotonic() + (wait if code == 0 else min(wait, 3))
    while True:
        found = adapter_to(host)
        if found and found[2]:
            return 'on'
        if time.monotonic() >= end:
            return 'restart' if code == 3 else 'none'
        time.sleep(0.5)
