# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these lines and every other credit in this file.
"""Save as a file, and a save dropped on the page (2026-12-24, Trial). route(app, path, body): app is engine/app.py itself (its STATE,
documents_dir, open_folder, Fail ...); path '/api/save_as_file' or '/api/open_dropped'. (The part of package F.)

/api/save_as_file {slot, open?}: the owner, December 23: "ours can do also a file if we want". The page presses Prepare changes first (the
  one way of writing a save, untouched); this only COPIES what that Prepare made, the session's prepared folder of that save (mod\\<folder>:
  the game file and its sce_sys; the newer mod\\<file>.dat when the folders could not change places; on Xbox edited\\<game file>), into a NEW
  dated folder in Documents \\ GTA VI Saves \\ Saved as a file, and shows it in Explorer. Never over a folder that is there: a name that is
  taken gets " (2)", " (3)" ..., and the folder is made with exist_ok=False. Nothing in the session, the library or the PS5 changes.
  -> {folder, files, slot}; 'nothing_prepared' when that save has no finished Prepare, 'busy' while a task runs.
/api/open_dropped {files: [{name, data}]}: a save dropped on the page (a folder, a zip or one file; name: its path inside what was dropped,
  data: base64). The page has no paths of this PC, so the files are written into a new folder of the editor's own data folder (dropped\\<time>)
  and opened exactly like My saves' "Open a save file" (mysaves.job_file: Save Swap's Add a folder). The last four drops are kept, older ones
  go. At most 64 files and 200 MB. -> {job, path}."""
import base64, binascii, re, shutil, time
from pathlib import Path

MOST_FILES, MOST_BYTES, KEEP_DROPS = 64, 200 << 20, 4
FOLDER = 'Saved as a file'
_STAMP = re.compile(r'^\d{8}-\d{6}-\d+$')


def route(app, path, body):
    body = body if isinstance(body, dict) else {}
    if path == '/api/save_as_file':
        return save_as_file(app, body)
    if path == '/api/open_dropped':
        return open_dropped(app, body)
    raise app.Fail('bad_request', 'unknown route')


# ---- Save as a file -----------------------------------------------------------------------------------------------------------------
def _prepared(app, name):
    """(slot, the session folder) of the save `name` when a finished Prepare waits for it, else Fail('nothing_prepared')."""
    with app.LOCK:
        if app.JOB.get('status') == 'running':
            raise app.Fail('busy')
        sess = app.STATE.get('session')
        slot = next((dict(s) for s in app.STATE.get('slots') or [] if s.get('file') == name), None)
    if not sess or not slot or not slot.get('modified'):
        raise app.Fail('nothing_prepared', 'Nothing is prepared for this save yet.')
    return slot, Path(sess)


def _free_folder(root, name):
    """A folder under root that is not there yet, made now (exist_ok=False: never an existing one)."""
    root.mkdir(parents=True, exist_ok=True)
    for k in range(1, 100):
        d = root / (name if k == 1 else '%s (%d)' % (name, k))
        try:
            d.mkdir(exist_ok=False)
            return d
        except FileExistsError:
            continue
    raise RuntimeError('no free folder name')


def _state_of(live, side, edited):
    """The files a copy is made of as they stand now, each with its size and time: a Prepare that starts meanwhile changes them."""
    out = []
    for p in (sorted(x for x in live.rglob('*') if x.is_file()) if live and live.is_dir() else []) + [side, edited]:
        try:
            st = p.stat() if p else None
        except OSError:
            st = None
        out.append((str(p), (st.st_size, st.st_mtime_ns) if st else None))
    return out


def save_as_file(app, body):
    name = str(body.get('slot') or '')
    slot, sess = _prepared(app, name)
    inner = str(slot.get('inner') or '')
    live = sess / 'mod' / Path(str(slot.get('dir') or '')).name if slot.get('dir') else None
    side = sess / 'mod' / (name + '.dat')
    edited = sess / 'edited' / inner if inner else None
    has_live = bool(live and inner and live.is_dir() and (live / inner).is_file())
    if not (has_live or side.is_file() or (edited and edited.is_file())):
        raise app.Fail('nothing_prepared', 'The changed save is not on this PC any more. Press Send to PS5 or Save as a file again.')
    when = time.strftime('%Y-%m-%d %H-%M-%S')
    label = app._file_name(slot.get('subtitle') or slot.get('label') or name, 'save')
    try:
        dest = _free_folder(Path(app.documents_dir()) / 'GTA VI Saves' / FOLDER, '%s - %s' % (when, label))
    except (OSError, RuntimeError) as e:
        raise app.Fail('save_file_failed', str(e)[:200])
    try:
        was = _state_of(live, side, edited)
        if has_live:
            for p in sorted(live.iterdir()):
                if p.is_dir():
                    shutil.copytree(p, dest / p.name, ignore=app.NO_SIDE)
                elif p.is_file():
                    shutil.copy2(p, dest / p.name)
        if side.is_file() and inner:       # the newer prepared game file, when the prepared folder could not take it
            shutil.copyfile(side, dest / inner)
        elif not has_live and edited and edited.is_file():
            shutil.copy2(edited, dest / inner)
        files = sorted(str(f.relative_to(dest)).replace('\\', '/') for f in dest.rglob('*') if f.is_file())
        if not files:
            raise OSError('nothing was copied')
        if _state_of(live, side, edited) != was:         # another window prepared this save while it was copied: never a mix of the two
            shutil.rmtree(dest, ignore_errors=True)
            raise app.Fail('busy')
    except OSError as e:
        shutil.rmtree(dest, ignore_errors=True)          # only the folder made just now
        raise app.Fail('save_file_failed', str(e)[:200])
    app.log('Save as a file: %s -> %s (%d files)' % (name, dest, len(files)))
    if body.get('open', True) is not False:
        try:
            app.open_folder(dest)
        except Exception as e:                           # the copy stands; only the window did not open
            app.log('Save as a file: the folder could not be shown (%s)' % type(e).__name__)
    return {'folder': str(dest), 'files': files, 'slot': name}


# ---- a save dropped on the page -----------------------------------------------------------------------------------------------------
def _parts(app, name):
    """The safe parts of a dropped file's path ('' parts, '.', '..', drive letters and bad characters out), at most 6 deep."""
    raw = [p for p in re.split(r'[\\/]+', str(name or '')) if p not in ('', '.')]
    if not raw or len(raw) > 6 or any(p == '..' or ':' in p for p in raw):
        raise app.Fail('bad_request', 'file name')
    return [app._file_name(p, 'file') for p in raw]


def _clean_old(base):
    try:                                                 # (by their time, not their name: "-10" stands before "-2")
        old = sorted((d for d in base.iterdir() if d.is_dir() and _STAMP.match(d.name)), key=lambda d: (d.stat().st_mtime_ns, d.name))
    except OSError:
        return
    for d in old[:-KEEP_DROPS] if len(old) > KEEP_DROPS else []:
        shutil.rmtree(d, ignore_errors=True)


def open_dropped(app, body):
    files = body.get('files')
    if not isinstance(files, list) or not files:
        raise app.Fail('bad_request', 'files')
    if len(files) > MOST_FILES:
        raise app.Fail('drop_too_big', 'At most %d files.' % MOST_FILES)
    if app.xbox_open():
        raise app.Fail('xbox_ps5_only')
    with app.LOCK:
        if app.JOB.get('status') == 'running':
            raise app.Fail('busy')
    got, total = [], 0
    for f in files:
        if not isinstance(f, dict) or not isinstance(f.get('data'), str):
            raise app.Fail('bad_request', 'file')
        parts = _parts(app, f.get('name'))
        try:
            data = base64.b64decode(f['data'], validate=True)
        except (binascii.Error, ValueError):
            raise app.Fail('bad_request', 'file data')
        total += len(data)
        if total > MOST_BYTES:
            raise app.Fail('drop_too_big', 'At most 200 MB.')
        got.append((parts, data))
    tops = {p[0] for p, _ in got}
    base = Path(app.DATA) / 'dropped'
    base.mkdir(parents=True, exist_ok=True)
    _clean_old(base)
    stamp = None
    for k in range(1, 50):
        d = base / ('%s-%d' % (time.strftime('%Y%m%d-%H%M%S'), k))
        try:
            d.mkdir(exist_ok=False)
            stamp = d
            break
        except FileExistsError:
            continue
    if stamp is None:
        raise app.Fail('busy')
    root = stamp if len(tops) == 1 else stamp / 'Dropped save'
    try:
        for parts, data in got:
            out = root.joinpath(*parts)
            if stamp not in out.parents:
                raise OSError('outside')
            out.parent.mkdir(parents=True, exist_ok=True)
            if out.exists():
                raise OSError('twice: ' + '/'.join(parts))
            out.write_bytes(data)
    except OSError as e:
        shutil.rmtree(stamp, ignore_errors=True)
        raise app.Fail('bad_request', str(e)[:200])
    target = root / next(iter(tops)) if len(tops) == 1 else root
    import mysaves
    text = str(target)
    mysaves.LAST['file'] = text                          # the error card's Retry opens the same again (as /api/mysaves_file)
    app.log('a save dropped on the page: %d file(s), %d bytes' % (len(got), total))
    return {'job': app.start_job('mysaves_file', lambda: mysaves.job_file(app, text)), 'path': text}
