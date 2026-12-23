# Started from gta6-save-editor by CoreyLyu76 (https://github.com/CoreyLyu76/gta6-save-editor), GPL-3.0; changed and extended by Astra XO since November 2026.
# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these lines and every other credit in this file.
"""程序入口。平时启动本地服务；带 --mod 时在同一个解释器/同一个 exe 里运行某个模块（打包后没有独立的 python.exe 可用）。"""
import os, sys, runpy, re, threading, time, traceback

FROZEN = getattr(sys, 'frozen', False)
BASE = getattr(sys, '_MEIPASS', None) or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIRS = (os.path.join(BASE, 'engine'), os.path.join(BASE, 'engine', 'workers'), os.path.join(BASE, 'vendor'))
if FROZEN and os.name == 'nt':
    # The exe's own modules come first (its archive, right after base_library.zip the interpreter starts from) and the
    # data folders last: a file dropped into a folder on the path (engine\app.py, vendor\app.pyw,
    # python3.13\lib-dynload\app.py ...) never stands in for a module built into the exe (2026-12-01 review). The
    # helpers (vendor\poc, engine\workers) are not in the exe, so they are still found in their folders.
    _key = lambda p: os.path.normcase(os.path.abspath(p))
    _first = [p for p in sys.path if p.lower().endswith('base_library.zip')] + [BASE]
    _rest = [p for p in sys.path if _key(p) not in {_key(q) for q in _first}]
    sys.path[:] = _first + _rest + [p for p in DATA_DIRS if _key(p) not in {_key(q) for q in _first + _rest}]
else:
    for p in DATA_DIRS:
        if p not in sys.path:
            sys.path.insert(0, p)
if FROZEN and sys.platform.startswith('linux'):
    # 2026-12-12, the built Linux app: PyInstaller's starter points LD_LIBRARY_PATH at the app's own libraries, and every
    # program the app starts would get that too: the system's curl (GarlicSaves), the browser, the folder dialog. They
    # need the system's libraries, so the value from before the start (LD_LIBRARY_PATH_ORIG) comes back. This app itself
    # keeps its libraries (they are found already), and a helper (this app again, --mod) sets its own when it starts.
    _orig = os.environ.get('LD_LIBRARY_PATH_ORIG')
    if _orig is not None:
        os.environ['LD_LIBRARY_PATH'] = _orig
    else:
        os.environ.pop('LD_LIBRARY_PATH', None)


def _fix_stdio():
    for name in ('stdout', 'stderr'):                     # 窗口程序没有控制台时这俩是 None
        if getattr(sys, name) is None:
            setattr(sys, name, open(os.devnull, 'w', encoding='utf-8'))
        else:
            try:
                getattr(sys, name).reconfigure(encoding='utf-8', errors='replace')
            except Exception:
                pass


# ---- A helper (--mod) ends with its engine and never shows a crash dialog (the exe is windowed) ----
# The engine passes GSE_ENGINE_PID and GSE_ENGINE_BORN (its process id and creation time) and GSE_LOG_DIR (its DATA\logs).
# helpers.log gets one line per event: pids, module names and exit codes, and tracebacks without folder names.
HELPER = {'mod': '-'}
LOG_MAX = 1 << 20                   # each log is kept under 1 MB, with one older copy (.1)


def _stamp():
    t = time.time()
    return time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(t)) + '.%03d' % (t % 1 * 1000)


_PATHLIKE = r'(?<![A-Za-z0-9])[A-Za-z]:[\\/]|(?<![\\\w])\\\\[\w.$-]+\\|<home>|/user/home/|/home/|/Users/'


def _short(text):
    """Text for helpers.log / engine-crash.log on disk: no folder names (they carry the Windows user name), PS5 paths or
    ids. Each traceback frame keeps its file name; any other path, also inside an error message (quoted or not), becomes
    <path>; the home folder and the user name never stay; long ids become <id>. The engine's pipe still gets it all."""
    t = re.sub(r'File "(?:[^"]*[\\/])?([^"\\/]*)"', r'File "\1"', text)
    for home in {os.path.expanduser('~'), os.environ.get('USERPROFILE') or ''}:
        if len(home) > 3:                   # as written, as repr() writes it, and with forward slashes
            for form in {home, home.replace('\\', '\\\\'), home.replace('\\', '/')}:
                t = re.sub(re.escape(form), '<home>', t, flags=re.I)
    t = re.sub(r"""(['"])(?:(?!\1).)*?(?:%s)(?:(?!\1).)*\1""" % _PATHLIKE, r'\1<path>\1', t)    # a quoted path
    t = re.sub(r'(?:%s)[^\r\n]*' % _PATHLIKE, '<path>', t)                                     # any other: to the end of its line
    user = os.environ.get('USERNAME') or ''
    if len(user) >= 3:
        t = re.sub(r'(?<![\w-])%s(?![\w-])' % re.escape(user), '<user>', t, flags=re.I)
    return re.sub(r'\b(?=[0-9a-fA-F]*[a-fA-F])[0-9a-fA-F]{8,}\b|\b\d{16,}\b', '<id>', t)     # account, console and job ids


def _append(folder, name, text):
    try:
        os.makedirs(folder, exist_ok=True)
        f = os.path.join(folder, name)
        try:
            if os.path.getsize(f) > LOG_MAX:
                os.replace(f, f + '.1')
        except OSError:
            pass
        with open(f, 'a', encoding='utf-8', errors='replace') as fh:
            fh.write(text)
        return True
    except Exception:
        return False


def _note(msg):
    """One line in GSE_LOG_DIR\\helpers.log (paths and ids taken out, _short); nothing when the engine did not say where."""
    if os.environ.get('GSE_LOG_DIR'):
        _append(os.environ['GSE_LOG_DIR'], 'helpers.log', '%s engine=%s helper=%d %s: %s\n' % (
            _stamp(), os.environ.get('GSE_ENGINE_PID') or '-', os.getpid(), HELPER['mod'], _short(msg)))


class _PipeGuard:
    """sys.stdout / sys.stderr of a helper: a pipe the engine reads. When the engine is gone a write fails (on Windows with
    EINVAL, not BrokenPipeError). The helper then stops at once (exit 4) instead of failing in whichever thread printed,
    which in the windowed exe ended in a crash dialog that kept the helper and its PS5 ports alive."""
    on_close = []                   # called first with the error: dt_source writes it into its own log

    def __init__(self, stream, name):
        self._stream, self._name = stream, name

    def _closed(self, exc):
        for fn in list(self.on_close):
            try:
                fn(exc)
            except Exception:
                pass
        _note('engine pipe closed (%s: %s); stopping' % (self._name, exc))
        os._exit(4)

    def write(self, data):
        try:
            return self._stream.write(data)
        except UnicodeError:
            raise
        except (OSError, ValueError) as exc:
            self._closed(exc)

    def flush(self):
        try:
            return self._stream.flush()
        except UnicodeError:
            raise
        except (OSError, ValueError) as exc:
            self._closed(exc)

    def __getattr__(self, name):    # reconfigure, encoding ... (dl_worker reconfigures stdout)
        return getattr(self._stream, name)


def _born(handle):
    """Creation time of a process (a FILETIME as an int), or None."""
    try:
        import ctypes
        from ctypes import wintypes
        k = ctypes.WinDLL('kernel32', use_last_error=True)
        k.GetProcessTimes.restype = wintypes.BOOL
        k.GetProcessTimes.argtypes = (wintypes.HANDLE,) + (ctypes.POINTER(wintypes.FILETIME),) * 4
        t = [wintypes.FILETIME() for _ in range(4)]
        if k.GetProcessTimes(handle, *[ctypes.byref(x) for x in t]):
            return t[0].dwHighDateTime << 32 | t[0].dwLowDateTime
    except Exception:
        pass
    return None


def _watch_engine():
    """Ends this helper (exit 3) when its engine is gone. An engine that died before it could add this helper to its job
    is caught here, before the module runs, so such a helper never takes a PS5 port. Any other problem (access denied
    ...) leaves the helper running: the engine's job and the end of stdin still end it."""
    pid = os.environ.get('GSE_ENGINE_PID')
    if os.name != 'nt' or not pid:
        return
    import _winapi
    try:
        h = _winapi.OpenProcess(_winapi.SYNCHRONIZE | 0x1000, False, int(pid))     # 0x1000: query limited information
    except OSError as e:
        if getattr(e, 'winerror', None) == 87:                  # no such process
            _note('engine %s is gone; stopping before the module runs' % pid)
            os._exit(3)
        return
    except ValueError:
        return
    try:
        want = int(os.environ.get('GSE_ENGINE_BORN') or 0) or None
    except ValueError:
        want = None
    born = _born(h)
    if want and born and born != want:                          # that process id belongs to a newer process now
        _note('engine %s is gone (its process id was reused); stopping before the module runs' % pid)
        os._exit(3)
    if _winapi.WaitForSingleObject(h, 0) == _winapi.WAIT_OBJECT_0:
        _note('engine %s has ended; stopping before the module runs' % pid)
        os._exit(3)

    def wait():
        try:
            if _winapi.WaitForSingleObject(h, _winapi.INFINITE) != _winapi.WAIT_OBJECT_0:
                return
        except OSError:
            return
        _note('engine %s ended; stopping' % pid)
        os._exit(3)
    threading.Thread(target=wait, name='engine-watch', daemon=True).start()


def _helper(mod, args):
    HELPER['mod'] = mod
    sys.argv = [mod] + args
    try:
        sys.stdout, sys.stderr = _PipeGuard(sys.stdout, 'stdout'), _PipeGuard(sys.stderr, 'stderr')
        _watch_engine()
        runpy.run_module(mod, run_name='__main__', alter_sys=True)
    except SystemExit:
        raise                                   # the module's own exit code, as before
    except BaseException:
        tb = traceback.format_exc()
        _note('stopped by an error:\n    ' + tb.rstrip().replace('\n', '\n    '))     # _note takes the paths out
        try:
            sys.stderr.write(tb)                # the engine reads it: "WinError 10048" there means port_in_use
            sys.stderr.flush()
        except Exception:
            pass
        os._exit(1)


def _engine():
    try:
        import app
        app.main()
    except SystemExit:
        raise
    except KeyboardInterrupt:
        # Ctrl+C in the terminal of a source run (start.sh, start.command, start.bat) is the normal way to stop it there:
        # no traceback and no engine-crash.log entry (2026-12-10). os._exit, as below: a thread of a running job must
        # not keep the process alive.
        try:
            sys.stderr.write('\nGTA6 Save Editor stopped.\n')
            sys.stderr.flush()
        except Exception:
            pass
        os._exit(0)
    except BaseException:
        tb = traceback.format_exc()
        # DATA\logs\engine-crash.log, or %TEMP% when DATA is not known or cannot be written. os._exit: the windowed exe
        # would show a dialog and keep the process, and with it the helpers' job, alive.
        text = '%s engine=%d stopped by an error:\n    %s\n' % (_stamp(), os.getpid(), _short(tb).rstrip().replace('\n', '\n    '))
        app = sys.modules.get('app')
        data = getattr(app, 'DATA', None) if app is not None else None
        if not (data and _append(os.path.join(str(data), 'logs'), 'engine-crash.log', text)):
            _append(os.environ.get('TEMP') or os.environ.get('TMP') or os.getcwd(), 'GTA6SaveEditor-engine-crash.log', text)
        try:
            sys.stderr.write(tb)
            sys.stderr.flush()
        except Exception:
            pass
        os._exit(1)


if __name__ == '__main__':
    _fix_stdio()
    if len(sys.argv) >= 3 and sys.argv[1] == '--mod':
        _helper(sys.argv[2], sys.argv[3:])
    else:
        _engine()
