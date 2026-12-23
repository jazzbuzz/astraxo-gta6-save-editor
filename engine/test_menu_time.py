# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
r"""Load-menu save times and the PS5's time zone (2026-12-12, the owner: "the game save and in tool should show the same
timing! and recent saves etc"). A plain script: PASS / FAIL / SKIP lines, a summary line, exit 1 when a check fails. No
network, no PS5: made-up files and copies of real saves in a temp folder. The editor's own data folder is only read (the
download below and the PS5's downloads, never a key, config or .secrets file) and never written.

  python -I -X utf8 engine/test_menu_time.py

  A real saves   app.menu_time on copies of the three saves of the owner's download of 2026-12-12 12:42: the times his
                 PS5's Load menu shows (12/09/26 01:47, 12/11/26 13:51 and the Autosave 12/12/26 15:42, at UTC+4) and
                 the names it lists them with (menuTitle: SARC0005's SUBTITLE is "Das Ende des Weges", his menu says
                 "The End of the Road"); the prepared copy keeps its old time while its JSAV time (gameSaved) is the
                 Prepare's; only the first 64 KiB of chives.dat are read; read_slot carries both (SKIP when that download
                 is not on this PC)
  B fallbacks    chives.dat wins over param.sfo; no chives.dat, a damaged one, a time outside 2020..2099: param.sfo's
                 time and no name; a header past the first 64 KiB is found (read on then), one past 8 MB is not (never
                 more read); a header too short for a name: the time only; nothing there: None; never raises; the cache
                 follows a changed file
  C the lists    read_slot (a locked save too: menuSaved and menuTitle), swap_sources (a bare file: None) and _safe_rows /
                 safe_backups (the time kept in info.json, also for an edited copy; an older backup: the param.sfo kept
                 with it; junk in info.json is not taken) carry menuSaved; gameSaved stays swap_info's
  D time zone    app.ps5_tz_guess on made-up downloads with tiny metadata.db files: the right answer in 7 zones; two
                 15-minute steps in the interval (review 2026-12-12: the step nearest the middle was 15 minutes off):
                 the zone in use, this PC's when it fits (UTC+0 and +1 both fit: this PC's +1, else None; +5:30 and
                 +5:45: None unless this PC is at one); None with no captures, no capture table, captures only in the
                 first download, when they disagree, when more than 2 hours stay open; odd folder and capture names are
                 passed over; only the newest TZ_SESSIONS count; the cache (a new download: only its metadata.db is
                 read, read only); nothing is written beside a metadata.db; the owner's PS5 folder: +240 for the newest
                 40 downloads up to 2026-12-12 12:42, 240 or None for the newest 40 now (SKIP when it is not on this PC)
  E state        public_state's console.tzGuess: None until the first check, then the cached answer; the state call
                 does not wait for a slow check; a new download is seen at the next check; choosing a PS5 (use_console)
                 starts the check, so the first state has the answer; a hostId that is no folder name: None, no error
"""
import builtins, calendar, json, os, shutil, sqlite3, struct, sys, tempfile, time, traceback
from pathlib import Path

HERE = Path(__file__).resolve().parent
W = HERE.parent
sys.path.insert(0, str(HERE))
sys.stdout.reconfigure(errors='replace')
import app  # noqa: E402

PASSED, FAILED, SKIPPED = [], [], []
T0 = time.monotonic()
CONSOLE = next(iter((Path.home() / 'GTA6SaveEditor' / 'consoles').glob('*')), Path('none'))          # the owner's PS5: read only
PIN = '20261212-124259'                         # the owner's download of 2026-12-12 12:42 (this PC's clock)
D = CONSOLE / 'sessions' / PIN
REAL = {'sdimg_SAVEDATASARC0000': ('SARC0000', 1796766460, '12/09/26 01:47', 'The End of the Road'),
        'sdimg_SAVEDATASARC0005': ('SARC0005', 1796982662, '12/11/26 13:51', 'The End of the Road'),
        'sdimg_sce_sdmemory': ('memory.dat', 1797075756, '12/12/26 15:42', '(Autosave) The End of the Road')}     # the Autosave
PAGE = W / 'testdata' / 'page'
T1, T2 = 1796500000, 1796400000                 # made-up save times: chives.dat's and param.sfo's
BASE = calendar.timegm((2026, 12, 1, 9, 0, 0))  # made-up downloads start here (UTC)


def check(ok, name, detail=''):
    (PASSED if ok else FAILED).append(name)
    print(('PASS ' if ok else 'FAIL ') + name + ('' if ok else ' :: %s' % (str(detail)[:300],)), flush=True)
    return ok


def skip(name, why):
    SKIPPED.append(name)
    print('SKIP %s (%s)' % (name, why), flush=True)


def wait(fn, secs=5.0):
    end = time.monotonic() + secs
    while True:
        if fn():
            return True
        if time.monotonic() > end:
            return False
        time.sleep(0.05)


def ps5_text(t, minutes):
    """A time as the PS5's Load menu shows it: MM/DD/YY HH:MM in the PS5's own time zone (UTC + minutes)."""
    return time.strftime('%m/%d/%y %H:%M', time.gmtime(t + minutes * 60))


def asav(t, title='The End of the Road', slot='SARC0001', auto=0, pct=100.0):
    """An ASAV header as the game writes it (0x170 bytes): the save time at +0x20."""
    h = bytearray(0x170)
    h[0:8] = b'ASAV\x01\x00\x00\x00'
    struct.pack_into('<Q', h, 0x20, t)
    tt = title.encode('utf-16-le')[:0xfe]
    h[0x28:0x28 + len(tt)] = tt
    s = slot.encode('ascii')[:0x27]
    h[0x128:0x128 + len(s)] = s
    struct.pack_into('<IIf', h, 0x150, auto, 0xfffc8600, pct)
    return bytes(h)


def chives(blocks, sizes=None):
    """A chives.dat: SLAYER1, then the (name, bytes) blocks; `sizes` {block number: size to write} makes a block lie."""
    out = b'SLAYER1\x00' + struct.pack('<I', 1)
    for i, (name, data) in enumerate(blocks):
        n = name.encode('ascii')
        out += struct.pack('<I', len(n)) + n + struct.pack('<Q', (sizes or {}).get(i, len(data))) + data
    return out


def sfo(params_time=None, subtitle='The End of the Road'):
    """A param.sfo with PARAMS (1024 bytes, the PS5's save time at 0x68), SUBTITLE and TITLE_ID."""
    params = bytearray(1024)
    if params_time is not None:
        struct.pack_into('<Q', params, 0x68, params_time)
    entries = [('PARAMS', 0x0004, bytes(params), 1024), ('SUBTITLE', 0x0204, subtitle.encode('utf-8') + b'\0', 128),
               ('TITLE_ID', 0x0204, b'PPSA01547\0', 12)]
    keys, offs = b'', []
    for k, *_ in entries:
        offs.append(len(keys))
        keys += k.encode('ascii') + b'\0'
    keys += b'\0' * (-len(keys) % 4)
    kt = 20 + 16 * len(entries)
    idx, data = b'', b''
    for (k, fmt, v, mx), ko in zip(entries, offs):
        idx += struct.pack('<HHIII', ko, fmt, len(v), mx, len(data))
        data += v + b'\0' * (mx - len(v))
    return struct.pack('<4sIIII', b'\0PSF', 0x101, kt, kt + len(keys), len(entries)) + idx + keys + data


def folder(root, game=None, ch=None, sf=None, inner='SARC0001'):
    """A save folder: its game file, chives.dat and sce_sys\\param.sfo (bytes; None: not there)."""
    root.mkdir(parents=True, exist_ok=True)
    if game is not None:
        (root / inner).write_bytes(game)
    if ch is not None:
        (root / 'chives.dat').write_bytes(ch)
    if sf is not None:
        (root / 'sce_sys').mkdir(exist_ok=True)
        (root / 'sce_sys' / 'param.sfo').write_bytes(sf)
    return root


class Counted:
    """A file whose reads are counted (app.open hands these out in reads_of)."""
    def __init__(self, f):
        self.f, self.n = f, 0

    def read(self, k=-1):
        b = self.f.read(k)
        self.n += len(b)
        return b

    def __enter__(self):
        return self

    def __exit__(self, *a):
        self.f.close()


def reads_of(fn):
    """(fn(), {file name: bytes read}) while app's open() counts what it reads."""
    got = {}

    def opener(p, mode='r', *a, **k):
        c = Counted(builtins.open(p, mode, *a, **k))
        got.setdefault(Path(p).name, []).append(c)
        return c
    app.open = opener
    try:
        r = fn()
    finally:
        del app.open
    return r, {k: sum(c.n for c in v) for k, v in got.items()}


def part_a(tmp):
    print("A. the owner's saves of 2026-12-12 12:42 (copies)", flush=True)
    if not (D / 'dec').is_dir():
        skip("A: the owner's download of 2026-12-12 12:42", 'not on this PC')
        return
    copies = {}
    for name, (inner, want, shown, title) in REAL.items():
        src, dst = D / 'dec' / name, tmp / 'real' / 'dec' / name
        (dst / 'sce_sys').mkdir(parents=True)
        for rel in (inner, 'chives.dat', 'sce_sys/param.sfo'):          # never the keystone
            shutil.copy2(src / rel, dst / rel)
        copies[name] = dst
        app._MENU_TIME.clear()
        got, rd = reads_of(lambda: app.menu_time(dst))
        check(got == want, 'A %s: the Load-menu time is %d' % (name, want), got)
        check(isinstance(got, int) and ps5_text(got, 240) == shown, 'A %s: at UTC+4 it reads %s, as his PS5 shows it' % (name, shown),
              isinstance(got, int) and ps5_text(got, 240))
        size = (dst / 'chives.dat').stat().st_size
        check(0 < rd.get('chives.dat', 0) <= app.MENU_HEAD < size, 'A %s: only the first 64 KiB of its chives.dat (%d bytes) read' % (name, size), rd)
        check(app.menu_info(dst) == (want, title), 'A %s: the name his Load menu lists it with: %s' % (name, title), app.menu_info(dst))
    mod = D / 'mod' / 'sdimg_SAVEDATASARC0005'
    if all((mod / rel).is_file() for rel in ('SARC0005', 'chives.dat', 'sce_sys/param.sfo')):
        dst = tmp / 'real' / 'mod' / 'sdimg_SAVEDATASARC0005'
        (dst / 'sce_sys').mkdir(parents=True)
        for rel in ('SARC0005', 'chives.dat', 'sce_sys/param.sfo'):
            shutil.copy2(mod / rel, dst / rel)
        got, js = app.menu_time(dst), app.swap_info(dst / 'SARC0005')[1]
        check(got == 1796982662, 'A the prepared copy keeps the old Load-menu time (12/11/26 13:51): the game lists it there', got)
        check(isinstance(js, int) and js > got, 'A ...while its JSAV time (gameSaved) is the Prepare\'s, later: not what the game lists', (js, got))
    else:
        skip('A: the prepared copy of SARC0005', 'not on this PC')
    for name in ('sdimg_SAVEDATASARC0005', 'sdimg_sce_sdmemory'):
        inner, want, _, title = REAL[name]
        s = app.read_slot(name, copies[name])
        pr, js = app.swap_info(copies[name] / inner)
        check(s['menuSaved'] == want and s['gameSaved'] == js and s['progress'] == pr and s['inner'] == inner,
              'A read_slot %s: menuSaved %d; gameSaved and progress as swap_info gives them' % (name, want), (s['menuSaved'], s['gameSaved'], js))
        check(s['menuTitle'] == title and (name != 'sdimg_SAVEDATASARC0005' or s['subtitle'] == 'Das Ende des Weges'),
              'A read_slot %s: menuTitle "%s"%s' % (name, title, ' (its SUBTITLE says "Das Ende des Weges")' if name == 'sdimg_SAVEDATASARC0005' else ''),
              (s['menuTitle'], s['subtitle']))


def part_b(tmp):
    print('B. made-up folders: what wins, fallbacks, never an error', flush=True)
    b = tmp / 'b'
    one = chives([('SARC0001', asav(T1))])
    both = folder(b / 'both', ch=one, sf=sfo(T2))
    check(app.menu_time(both) == T1, 'B chives.dat and param.sfo: the chives.dat time (what the Load menu shows)', app.menu_time(both))
    check(app.menu_time(str(both)) == T1, 'B the folder given as text: the same')
    only = folder(b / 'sfo-only', sf=sfo(T2))
    check(app.menu_time(only) == T2, "B no chives.dat: param.sfo's time (PARAMS +0x68)", app.menu_time(only))
    chv = folder(b / 'chives-only', ch=one)
    check(app.menu_time(chv) == T1, 'B no param.sfo: the chives.dat time', app.menu_time(chv))
    check(app.menu_info(both) == (T1, 'The End of the Road') and app.menu_info(chv) == (T1, 'The End of the Road'),
          'B the name the Load menu lists comes with the time (the header at +0x28)', (app.menu_info(both), app.menu_info(chv)))
    check(app.menu_info(only) == (T2, None), "B no chives.dat: param.sfo's time and no name (the page takes SUBTITLE then)", app.menu_info(only))
    short = folder(b / 'short-head', ch=chives([('SARC0001', asav(T1)[:0x60])]), sf=sfo(T2))
    check(app.menu_info(short) == (T1, None), 'B an ASAV block too short for a name (0x60 bytes): its time, no name', app.menu_info(short))
    long_name = '\U0001F697 Vice City  ' + 'x' * 200                     # 214 UTF-16 units: the header keeps 127 of them
    odd = folder(b / 'odd-name', ch=chives([('SARC0001', asav(T1, title=long_name))]), sf=sfo(T2))
    got = app.menu_info(odd)
    check(got == (T1, long_name[:80]), 'B a long name with a character outside the BMP: decoded, cut to 80 characters', got)
    bad = {'another file': b'NOTSLAYER' + bytes(200),
           'cut in its header': one[:60],
           'cut before its header': one[:20],
           'a block that runs past the end': chives([('pad', bytes(16)), ('SARC0001', asav(T1))], sizes={0: 1 << 40}),
           'an ASAV block too small': chives([('SARC0001', b'ASAV' + bytes(8))]),
           'no ASAV block': chives([('SARC0001', b'JUNK' + bytes(400)), ('x', bytes(10))]),
           'empty': b''}
    for label, data in bad.items():
        f = folder(b / ('bad-' + label.replace(' ', '-')), ch=data, sf=sfo(T2))
        check(app.menu_info(f) == (T2, None), "B a damaged chives.dat (%s): param.sfo's time, no name" % label, app.menu_info(f))
    for t in (0, app.MENU_EARLIEST - 1, app.MENU_LATEST, (1 << 64) - 1):
        f = folder(b / ('range-%d' % t), ch=chives([('SARC0001', asav(t))]), sf=sfo(T2))
        check(app.menu_info(f) == (T2, None), "B a chives.dat time outside 2020..2099 (%d): param.sfo's time, and not its name" % t, app.menu_info(f))
    f = folder(b / 'range-first', ch=chives([('SARC0001', asav(app.MENU_EARLIEST))]), sf=sfo(T2))
    check(app.menu_time(f) == app.MENU_EARLIEST, 'B 2020-01-01 00:00 UTC itself is a save time', app.menu_time(f))
    f = folder(b / 'range-both', ch=chives([('SARC0001', asav(0))]), sf=sfo(app.MENU_LATEST))
    check(app.menu_time(f) is None, 'B both times outside 2020..2099: None', app.menu_time(f))
    f = folder(b / 'sfo-no-time', sf=sfo(None))
    check(app.menu_time(f) is None, 'B a param.sfo without a time, no chives.dat: None', app.menu_time(f))
    # a header past the first 64 KiB: found, the whole file read then; one in the first 64 KiB: only those read
    far = chives([('pad', bytes(70000)), ('SARC0001', asav(T1))]) + bytes(300000)
    f = folder(b / 'far', ch=far, sf=sfo(T2))
    app._MENU_TIME.clear()
    got, rd = reads_of(lambda: app.menu_time(f))
    check(got == T1 and rd.get('chives.dat') == len(far), 'B a header past the first 64 KiB: found (the whole file read then)', (got, rd))
    f = folder(b / 'near', ch=one + bytes(500000), sf=sfo(T2))
    got, rd = reads_of(lambda: app.menu_time(f))
    check(got == T1 and rd.get('chives.dat') == app.MENU_HEAD, 'B a header in the first 64 KiB: only those 64 KiB read', (got, rd))
    huge = chives([('pad', bytes(app.MENU_MAX)), ('SARC0001', asav(T1))])         # review 2026-12-12: never the whole of a big file
    f = folder(b / 'huge', ch=huge, sf=sfo(T2))
    got, rd = reads_of(lambda: app.menu_time(f))
    check(got == T2 and rd.get('chives.dat') == app.MENU_MAX < len(huge),
          "B a header past the first 8 MB: not read on further (%d of %d bytes), param.sfo's time" % (rd.get('chives.dat', 0), len(huge)), (got, rd))
    # nothing there, odd input: None, never an error
    (b / 'empty-folder').mkdir()
    weird = b / 'weird'
    (weird / 'chives.dat').mkdir(parents=True)
    (weird / 'sce_sys' / 'param.sfo').mkdir(parents=True)
    junk = folder(b / 'junk-sfo', sf=b'\0PSF' + b'\xff' * 40)
    for label, x in (('an empty folder', b / 'empty-folder'), ('a folder that is not there', b / 'not-there'), ('no folder (None)', None),
                     ('a number', 12), ('chives.dat and param.sfo that are folders', weird), ('a damaged param.sfo', junk)):
        try:
            got = (app.menu_time(x), app.menu_info(x))
            check(got == (None, (None, None)), 'B %s: None (no time, no name)' % label, got)
        except Exception as e:  # noqa: BLE001 - the point of the check
            check(False, 'B %s: None, no error' % label, repr(e))
    # the cache follows a changed file (size and time)
    f = folder(b / 'cache', ch=one, sf=sfo(T2))
    first = app.menu_time(f)
    (f / 'chives.dat').write_bytes(chives([('SARC0001', asav(T1 + 3600))]))
    st = (f / 'chives.dat').stat()
    os.utime(f / 'chives.dat', ns=(st.st_atime_ns, st.st_mtime_ns + 5 * 10 ** 9))
    check(first == T1 and app.menu_time(f) == T1 + 3600, 'B the cache follows a new chives.dat of the same size', (first, app.menu_time(f)))
    (f / 'chives.dat').unlink()
    check(app.menu_time(f) == T2, "B ...and one taken away: param.sfo's time", app.menu_time(f))


def part_c(tmp):
    print('C. read_slot, swap_sources, My backups', flush=True)
    host = 'MENUTEST01'
    app.STATE.update(console={'host': '127.0.0.1', 'name': 'Test PS5', 'hostId': host, 'firmware': '0', 'ps5Pro': False},
                     session=None, slots=[], user={'id': 'u-menu', 'name': 'tester'}, entryId='1', title='PPSA01547')
    sess = app.DATA / 'consoles' / host / 'sessions' / '20261212-100000'
    save = (PAGE / 'save02.dat').read_bytes()
    sd = folder(sess / 'dec' / 'sdimg_SAVEDATASARC0001', game=save, ch=chives([('SARC0001', asav(T1))]), sf=sfo(T2, 'Main game'))
    s = app.read_slot('sdimg_SAVEDATASARC0001', sd)
    pr, js = app.swap_info(sd / 'SARC0001')
    check(s['menuSaved'] == T1 and s['gameSaved'] == js and s['progress'] == pr and js is not None,
          'C read_slot: menuSaved from chives.dat; gameSaved and progress as swap_info gives them', (s['menuSaved'], s['gameSaved'], js))
    check(s['menuTitle'] == 'The End of the Road' and s['subtitle'] == 'Main game', "C read_slot: menuTitle is the header's name, subtitle stays SUBTITLE",
          (s['menuTitle'], s['subtitle']))
    lk = folder(sess / 'dec' / 'sdimg_SAVEDATASARC0002', game=b'ASAV' + bytes(5000), ch=chives([('SARC0002', asav(T1 + 60, title='Locked one'))]), sf=sfo(T2), inner='SARC0002')
    s2 = app.read_slot('sdimg_SAVEDATASARC0002', lk)
    check(s2['locked'] and s2['gameSaved'] is None and s2['menuSaved'] == T1 + 60 and s2['menuTitle'] == 'Locked one',
          'C read_slot, a save in the locked form: still its Load-menu time and name', (s2['locked'], s2['gameSaved'], s2['menuSaved'], s2['menuTitle']))
    # swap_sources: a download's save, a dated copy in Documents, a save taken from a folder (param.sfo only), a bare file
    docs = Path(os.environ['GSE_DOCUMENTS'])
    folder(docs / 'GTA VI Saves' / '2026-12-10 10-00 - tester' / 'Copy (SARC0003)', game=(PAGE / 'save03.dat').read_bytes(),
           ch=chives([('SARC0003', asav(T1 + 120))]), sf=sfo(T2), inner='SARC0003')
    folder(app.SWAP_LIB / 'x-folder' / 'plain-0-SARC0004', game=(PAGE / 'save04.dat').read_bytes(), sf=sfo(T2 + 60), inner='SARC0004')
    (app.SWAP_LIB / 'x-folder' / 'source.json').write_text(json.dumps({'label': 'x', 'added': 1}), 'utf-8')
    folder(app.SWAP_LIB / 'y-community' / 'save', game=(PAGE / 'save05.dat').read_bytes())
    (app.SWAP_LIB / 'y-community' / 'source.json').write_text(json.dumps({'label': 'y', 'kind': 'community', 'subtitle': 'Shared'}), 'utf-8')
    rows = {Path(r['path']).parent.name: r for r in app.swap_sources()}
    want = {'sdimg_SAVEDATASARC0001': T1, 'Copy (SARC0003)': T1 + 120, 'plain-0-SARC0004': T2 + 60, 'save': None}
    check(set(rows) == set(want), 'C swap_sources lists the 4 made-up saves (the locked one is no source)', sorted(rows))
    for k, label in (('sdimg_SAVEDATASARC0001', "a download's save: its chives.dat time"), ('Copy (SARC0003)', 'a dated copy in Documents: its chives.dat time'),
                     ('plain-0-SARC0004', 'a save taken from a folder (no chives.dat): its param.sfo time'), ('save', 'a bare file (Community): None')):
        check(k in rows and rows[k].get('menuSaved', 'missing') == want[k], 'C swap_sources, %s' % label, rows.get(k, {}).get('menuSaved', 'missing'))
    check(all(r['gameSaved'] == app.swap_info(Path(r['path']))[1] for r in rows.values()),
          "C swap_sources: gameSaved stays swap_info's", [(k, r['gameSaved'], r['menuSaved']) for k, r in rows.items()])
    # My backups: the time is kept in info.json (chives.dat is not kept), an edited copy too; older backups: the param.sfo
    slot = {'file': 'sdimg_SAVEDATASARC0001', 'inner': 'SARC0001', 'dir': str(sd), 'subtitle': 'Main game', 'locked': False,
            'modified': False, 'changes': []}
    app.STATE.update(session=str(sess), slots=[slot])
    bid = app._safe_put(sd / 'SARC0001', sd / 'sce_sys', slot, 'Shared one', False)
    info_f = app._safe_dir() / bid / 'info.json'
    info = json.loads(info_f.read_text('utf-8'))
    check(info.get('menuSaved') == T1 and not (app._safe_dir() / bid / 'chives.dat').exists(),
          "C a kept save: its info.json has the slot's Load-menu time (chives.dat itself is not kept)", info.get('menuSaved'))
    row = next((r for r in app._safe_rows() if r['id'] == bid), {})
    check(row.get('menuSaved') == T1 and row.get('gameSaved') == js, 'C _safe_rows: menuSaved from info.json; gameSaved as before', row)
    page = app.safe_backups()['items']
    check(any(x['id'] == bid and x.get('menuSaved') == T1 for x in page), 'C safe_backups (what the page gets): menuSaved', page)
    mod = folder(sess / 'mod' / 'sdimg_SAVEDATASARC0001', game=(PAGE / 'save06.dat').read_bytes(), ch=chives([('SARC0001', asav(T1))]), sf=sfo(T2, 'Main game'))
    bid2 = app._safe_put(mod / 'SARC0001', mod / 'sce_sys', slot, 'Shared two', True)
    r2 = next((r for r in app._safe_rows() if r['id'] == bid2), {})
    check(bid2 != bid and r2.get('edited') is True and r2.get('menuSaved') == T1, "C an edited copy kept: the slot's Load-menu time too (the game lists it there)", r2)
    info.pop('menuSaved')
    info_f.write_text(json.dumps(info), 'utf-8')
    r1 = next((r for r in app._safe_rows() if r['id'] == bid), {})
    check(r1.get('menuSaved') == T2, 'C a backup from before this update (no menuSaved): the time in the param.sfo kept with it', r1.get('menuSaved'))
    for junk in ('1796500000', True, 12, 5e9, [T1]):
        info_f.write_text(json.dumps(dict(info, menuSaved=junk)), 'utf-8')
        r1 = next((r for r in app._safe_rows() if r['id'] == bid), {})
        check(r1.get('menuSaved') == T2, 'C junk in info.json (%r) is not taken: the param.sfo time' % (junk,), r1.get('menuSaved'))
    info_f.write_text(json.dumps(dict(info, menuSaved=T1)), 'utf-8')


def mkdb(path, paths, table=True):
    path.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(str(path))
    try:
        if table:
            con.execute('CREATE TABLE capture_info_tbl (path TEXT NOT NULL, user_id TEXT NOT NULL DEFAULT "", size INTEGER NOT NULL DEFAULT 0)')
            con.executemany('INSERT INTO capture_info_tbl (path) VALUES (?)', [(p,) for p in paths])
        else:
            con.execute('CREATE TABLE dir_entry_info_tbl (id INTEGER, path TEXT)')
        con.commit()
    finally:
        con.close()


def download(sessions, at, caps, table=True, extra=()):
    """A download that started at `at` (UTC): its session folder named in this PC's own time, as job_download names it, and
    its metadata.db listing the captures `caps` (names YYYYMMDD_HHMMSS in the PS5's clock) as photo, video and thumbnail paths."""
    name = time.strftime('%Y%m%d-%H%M%S', time.localtime(at))
    paths = list(extra)
    for i, c in enumerate(caps):
        paths += ['/photo/NPXS40087/PPSA01547/2eb/%s_%08x.jxr' % (c, i), '/video/NPXS40087/PPSA01547/3ab/%s_%08x.meta' % (c, i),
                  '/thumbnails/video/NPXS40087/PPSA01547/3ab/%s_%08x.mp4.jpeg' % (c, i)]
    mkdb(sessions / name / 'lib' / 'Transfer-Metadata' / 'metadata.db', paths, table)
    return name


def ps5(t, off):
    """The name the PS5 gives a capture made at `t` (UTC) when its clock is UTC + off minutes."""
    return time.strftime('%Y%m%d_%H%M%S', time.gmtime(t + off * 60))


def zone(sessions, off, start=BASE):
    """Three downloads (2 hours, then 1 hour apart) and three captures: one older than all of them, one made 3 minutes after
    the first download, one made 5 minutes after the third started (before it listed): the offset is then known to lie in
    [off - 10 min, off + 3 min). Returns the capture names and the downloads' times."""
    d0, d1, d2 = start, start + 7200, start + 10800
    caps = [ps5(start - 86400, off), ps5(d0 + 180, off), ps5(d2 + 300, off)]
    download(sessions, d0, caps[:1])
    download(sessions, d1, caps[:2])
    download(sessions, d2, caps)
    return caps, (d0, d1, d2)


def snap(root):
    return {str(p): (p.stat().st_size, p.stat().st_mtime_ns) for p in Path(root).rglob('*') if p.is_file()}


def two_steps(sessions, off, start=BASE):
    """Two downloads 90 minutes apart and two captures between them, 1 minute after the first and 100 s before the second:
    the offset lies in [off - 16 min 40 s, off + 1 min), where two 15-minute steps fit (off - 15 and off)."""
    d0, d1 = start, start + 5400
    old = ps5(start - 86400, off)
    download(sessions, d0, [old])
    download(sessions, d1, [old, ps5(d0 + 60, off), ps5(d1 - 100, off)])


def wide(sessions, off, start=BASE):
    """Two downloads 65 minutes apart, one capture 10 minutes after the first: the offset lies in [off - 70 min, off + 10 min)."""
    d0, d1 = start, start + 3900
    old = ps5(start - 86400, off)
    download(sessions, d0, [old])
    download(sessions, d1, [old, ps5(d0 + 600, off)])


def pc_at(minutes, fn):
    """fn() while this PC's offset from UTC (app._pc_tz) is `minutes`."""
    keep = app._pc_tz
    app._pc_tz = lambda: minutes * 60
    try:
        return fn()
    finally:
        app._pc_tz = keep


def part_d(tmp):
    print("D. the PS5's time zone from its captures", flush=True)
    tz = tmp / 'tz'
    roots, made = [], {}
    for off in (240, 330, 345, 0, -300, -570, 840):
        r = tz / ('z%+d' % off)
        made[off] = zone(r / 'sessions', off)
        roots.append(r)
        g = app.ps5_tz_guess(r)
        check(g == off, 'D made-up downloads, a PS5 at UTC%+.2f h: %s' % (off / 60, off), g)
    # the cache: asked again, nothing is read; a new download: worked out again, only its metadata.db read, read only
    r = tz / 'z+240'
    app._TZ.clear()
    app._TZ_CAPS.clear()
    first = app.ps5_tz_guess(r)
    calls, real_from = [], app._tz_from
    app._tz_from = lambda snaps: calls.append(len(snaps)) or real_from(snaps)
    try:
        again = app.ps5_tz_guess(r)
        check(first == again == 240 and not calls, 'D asked again with no new download: the cached answer, nothing read', (first, again, calls))
        caps, (d0, d1, d2) = made[240]
        download(r / 'sessions', d2 + 3600, caps + [ps5(d2 + 400, 240)])
        opened, real_connect = [], sqlite3.connect
        sqlite3.connect = lambda *a, **k: opened.append(a[0]) or real_connect(*a, **k)
        try:
            g = app.ps5_tz_guess(r)
        finally:
            sqlite3.connect = real_connect
    finally:
        app._tz_from = real_from
    check(g == 240 and calls == [4] and len(opened) == 1 and str(opened[0]).startswith('file:') and str(opened[0]).endswith('?mode=ro'),
          'D a new download: worked out again, only its metadata.db read, read only (mode=ro)', (g, calls, opened))
    r = tz / 'none-empty'
    for k in range(3):
        download(r / 'sessions', BASE + 3600 * k, [])
    roots.append(r)
    check(app.ps5_tz_guess(r) is None, 'D no captures at all: None', app.ps5_tz_guess(r))
    r = tz / 'none-table'
    for k in range(3):
        download(r / 'sessions', BASE + 3600 * k, [], table=False)
    roots.append(r)
    check(app.ps5_tz_guess(r) is None, 'D no capture table: None', app.ps5_tz_guess(r))
    r = tz / 'none-first'
    for k in range(3):
        download(r / 'sessions', BASE + 3600 * k, [ps5(BASE - 600, 240), ps5(BASE - 300, 240)])
    roots.append(r)
    check(app.ps5_tz_guess(r) is None, 'D captures only in the first download (none appeared between two): None', app.ps5_tz_guess(r))
    r = tz / 'none-disagree'
    d0, d1, d2 = BASE, BASE + 7200, BASE + 10800
    o, a, b = ps5(BASE - 86400, 240), ps5(d0 + 180, 240), ps5(d2 + 300, -60)     # one capture says UTC+4, the next UTC-1
    download(r / 'sessions', d0, [o])
    download(r / 'sessions', d1, [o, a])
    download(r / 'sessions', d2, [o, a, b])
    roots.append(r)
    check(app.ps5_tz_guess(r) is None, 'D two captures that disagree: None', app.ps5_tz_guess(r))
    r = tz / 'none-wide'
    download(r / 'sessions', BASE, [ps5(BASE - 600, 240)])
    download(r / 'sessions', BASE + 3 * 3600, [ps5(BASE - 600, 240), ps5(BASE + 60, 240)])
    roots.append(r)
    check(app.ps5_tz_guess(r) is None, 'D downloads 3 hours apart, one capture: more than 2 hours open, None', app.ps5_tz_guess(r))
    check(pc_at(60, lambda: app.ps5_tz_guess(r)) is None, "D ...also when this PC's zone (UTC+1) is in those 3 hours: None", pc_at(60, lambda: app.ps5_tz_guess(r)))
    # review 2026-12-12: two 15-minute steps in the interval. The step nearest its middle was 15 minutes too low (the middle sits
    # low: only the start has the download's 15 minutes), UTC+3:45 for the owner in 8 of his windows; on a wide interval up to
    # an hour off, also for a PS5 on this PC's own zone. Now: this PC's offset if it fits, else the one zone in use that fits
    r = tz / 'two-240'
    two_steps(r / 'sessions', 240)
    roots.append(r)
    got = pc_at(60, lambda: app.ps5_tz_guess(r))
    check(got == 240, 'D two steps fit ([+3:43, +4:01), the PS5 at UTC+4, this PC at UTC+1): 240, not 225 (no zone is at +3:45)', got)
    r = tz / 'two-60'
    two_steps(r / 'sessions', 60)
    roots.append(r)
    got = pc_at(60, lambda: app.ps5_tz_guess(r)), pc_at(-300, lambda: app.ps5_tz_guess(r))
    check(got == (60, 60), "D two steps fit, the PS5 and this PC at UTC+1: 60, not 45; with this PC elsewhere (UTC-5) 60 too (the one zone in use)", got)
    r = tz / 'wide-60'
    wide(r / 'sessions', 60)
    roots.append(r)
    got = pc_at(60, lambda: app.ps5_tz_guess(r)), pc_at(240, lambda: app.ps5_tz_guess(r))
    check(got == (60, None), "D a wide interval ([-0:10, +1:10): UTC+0 and UTC+1 fit): this PC's UTC+1 when it is there, not +0:30 (the middle); "
          "with this PC at UTC+4: None", got)
    r = tz / 'two-345'
    two_steps(r / 'sessions', 345)
    roots.append(r)
    got = pc_at(60, lambda: app.ps5_tz_guess(r)), pc_at(345, lambda: app.ps5_tz_guess(r)), pc_at(330, lambda: app.ps5_tz_guess(r))
    check(got == (None, 345, 330), "D UTC+5:30 and UTC+5:45 both fit (the PS5 at +5:45): None with this PC at UTC+1; this PC's when it is one of them", got)
    for off in (0, 330, -210, 570, 765):
        r = tz / ('two%+d' % off)
        two_steps(r / 'sessions', off)
        roots.append(r)
        got = pc_at(840, lambda: app.ps5_tz_guess(r))
        check(got == off, 'D two steps fit, the PS5 at UTC%+.2f h, this PC far away: %d (the one zone in use there)' % (off / 60, off), got)
    # odd folder names, a capture name that is no date, other paths: passed over
    r = tz / 'odd'
    zone(r / 'sessions', 240)
    for n in ('notadownload', '20261399-999999', '20261201-0900'):
        mkdb(r / 'sessions' / n / 'lib' / 'Transfer-Metadata' / 'metadata.db', ['/photo/x/y/z/%s_00000001.jxr' % ps5(BASE, -600)])
    download(r / 'sessions', BASE + 4 * 3600, [], extra=['/photo/a/b/c/20261399_256199_00000001.jxr', '/photo/a/b/c/IMG_0001.jpg', ''])
    (r / 'sessions' / '20261202-090000').mkdir()                                   # a download that got no files
    roots.append(r)
    check(app.ps5_tz_guess(r) == 240, 'D odd folder names, a capture name that is no date, a download with no metadata.db: passed over', app.ps5_tz_guess(r))
    check(app.ps5_tz_guess(tz / 'not-there') is None and app.ps5_tz_guess(None) is None, 'D no folder: None, no error')
    # only the newest TZ_SESSIONS downloads count (older ones, from when the PS5 clock said UTC-5, disagree)
    r = tz / 'newest'
    e0 = BASE - 20 * 86400
    download(r / 'sessions', e0, [ps5(e0 - 86400, -300)])
    download(r / 'sessions', e0 + 3600, [ps5(e0 - 86400, -300), ps5(e0 + 120, -300)])
    zone(r / 'sessions', 240)
    roots.append(r)
    keep = app.TZ_SESSIONS
    try:
        app.TZ_SESSIONS = 3
        g3 = app.ps5_tz_guess(r)
        app.TZ_SESSIONS = 5
        g5 = app.ps5_tz_guess(r)
    finally:
        app.TZ_SESSIONS = keep
    check(g3 == 240 and g5 is None, 'D only the newest TZ_SESSIONS downloads count (3: 240; with the 2 older ones that disagree: None)', (g3, g5))
    # nothing is ever written beside a metadata.db: no journal, no change (every list read again from the start)
    before = snap(tz)
    app._TZ.clear()
    app._TZ_CAPS.clear()
    for r in roots:
        app.ps5_tz_guess(r)
    after = snap(tz)
    check(before == after and all(Path(p).name == 'metadata.db' for p in after), 'D nothing written beside the %d metadata.db files' % len(after),
          sorted(set(after) ^ set(before))[:5])
    # the owner's PS5 (read only). Review 2026-12-12: the newest 40 move with every download he makes, so the check that wants
    # +240 reads the newest 40 up to his download of 2026-12-12 12:42 (a fixed set); the newest 40 of today may give no answer
    # for a while (a capture made between two downloads far apart), never another zone
    if not (CONSOLE / 'sessions').is_dir():
        skip("D: the owner's PS5 folder", 'not on this PC')
        return
    keep = app.TZ_SESSIONS
    try:
        app.TZ_SESSIONS = 10 ** 6
        every = app._tz_sessions(CONSOLE)
    finally:
        app.TZ_SESSIONS = keep
    pinned, newest = [s for s in every if s[0] <= PIN][-app.TZ_SESSIONS:], app._tz_sessions(CONSOLE)
    meta = lambda: {str(p): (p.stat().st_size, p.stat().st_mtime_ns) for _n, db, *_ in pinned + newest for p in db.parent.iterdir() if p.is_file()}
    m0 = meta()
    app._TZ.clear()
    app._TZ_CAPS.clear()
    if len(pinned) == app.TZ_SESSIONS and pinned[-1][0] == PIN:
        g = app._tz_from(pinned)
        check(g == 240, "D the owner's PS5, the newest %d downloads up to %s: +240 minutes (UTC+4), as his PS5 shows its times" % (len(pinned), PIN), g)
    else:
        skip("D: the owner's newest %d downloads up to %s" % (app.TZ_SESSIONS, PIN), 'not all on this PC')
    t = time.monotonic()
    g = app.ps5_tz_guess(CONSOLE)
    took = time.monotonic() - t
    t = time.monotonic()
    g2 = app.ps5_tz_guess(CONSOLE)
    took2 = time.monotonic() - t
    check(len(newest) == app.TZ_SESSIONS and g in (240, None), "D the owner's PS5, his newest %d downloads now (up to %s): %s (240 or none, never another zone)"
          % (len(newest), newest[-1][0] if newest else '-', g), g)
    check(g2 == g and took2 < 0.5, 'D asked again: from the cache in %.3f s (worked out in %.2f s)' % (took2, took), (g2, took2))
    check(meta() == m0, "D his downloads' metadata folders are as they were (nothing written)")


def part_e(tmp):
    print('E. state.console.tzGuess', flush=True)
    keep = (app.same_subnet, app.ipv6_view, app.TZ_RECHECK, app._tz_from)
    app.same_subnet = lambda host: None         # no socket and no network adapter read: not what this test is about
    app.ipv6_view = lambda: None
    try:
        app.STATE.update(console=None, session=None, slots=[], user=None, accounts=[])
        st = app.public_state()
        check(st['console'] is None, 'E no PS5 chosen: no console, no error')
        host = 'TZSTATE001'
        zone(app.DATA / 'consoles' / host / 'sessions', 330)
        app.STATE['console'] = {'host': '127.0.0.1', 'name': 'Test PS5', 'hostId': host, 'firmware': '0', 'ps5Pro': False}
        st = app.public_state()
        check('tzGuess' in st['console'] and st['console']['tzGuess'] in (None, 330) and st['console']['hostId'] == host and 'sameSubnet' in st['console'],
              'E the first state call: tzGuess is there (None until the first check is done), the other console fields stay', st['console'])
        check(wait(lambda: app.public_state()['console']['tzGuess'] == 330), 'E a moment later: tzGuess 330 (UTC+5:30), from the cache')
        check(json.loads(json.dumps(app.public_state()))['console']['tzGuess'] == 330, 'E it goes to the page as plain JSON')
        # a slow check (a slow disk): the state call does not wait for it
        host2 = 'TZSTATE002'
        caps, (d0, d1, d2) = zone(app.DATA / 'consoles' / host2 / 'sessions', -300)
        slow = app._tz_from
        app._tz_from = lambda snaps: (time.sleep(1.5), slow(snaps))[1]
        app.STATE['console'] = dict(app.STATE['console'], hostId=host2)
        t = time.monotonic()
        st = app.public_state()
        took = time.monotonic() - t
        check(st['console']['tzGuess'] is None and took < 1.0, 'E a check that takes 1.5 s: the state call does not wait (%.2f s), None meanwhile' % took,
              (st['console']['tzGuess'], took))
        check(wait(lambda: app.public_state()['console']['tzGuess'] == -300, 8), 'E ...and the state has the answer when it is done (-300, UTC-5)')
        app._tz_from = slow
        # a new download is seen at the next check (every TZ_RECHECK seconds): here one whose capture disagrees
        app.TZ_RECHECK = 0
        download(app.DATA / 'consoles' / host2 / 'sessions', d2 + 3600, caps + [ps5(d2 + 600, 600)])
        check(wait(lambda: app.public_state()['console']['tzGuess'] is None, 8), 'E a new download is seen at the next check (its capture disagrees: None)')
        app.TZ_RECHECK = keep[2]
        # review 2026-12-12: a hostId that is no folder name never breaks the state call
        try:
            got = (app.tz_guess_view(12345), app.tz_guess_view('bad\0id'), app.tz_guess_view(None), app.tz_guess_view(''))
            check(got == (None, None, None, None), 'E a hostId that is no folder name (a number, a NUL in it, none): None, no error', got)
            app.STATE['console'] = dict(app.STATE['console'], hostId=12345)
            st = app.public_state()
            check(st['console']['tzGuess'] is None and st['console']['hostId'] == 12345, 'E ...and the state call with such a hostId answers (tzGuess None)', st['console'])
        except Exception as e:  # noqa: BLE001 - the point of the check
            check(False, 'E a hostId that is no folder name: no error', repr(e))
        # review 2026-12-12: choosing a PS5 starts the check (it was None in the first state, the times moved a second later)
        host3 = 'TZSTATE003'
        zone(app.DATA / 'consoles' / host3 / 'sessions', 345)
        cdir = str(app.DATA / 'consoles' / host3)
        quiet = (app.refresh_paired, app.restore_session)
        app.refresh_paired = app.restore_session = lambda: None             # no pairing files, no save read: not what this is about
        try:
            app.use_console({'host': '127.0.0.1', 'name': 'Test PS5', 'hostId': host3, 'firmware': '0'})
            done = wait(lambda: cdir in app._TZ and cdir not in app._TZ_BUSY, 8)
        finally:
            app.refresh_paired, app.restore_session = quiet
        st = app.public_state()
        check(done and st['console']['hostId'] == host3 and st['console']['tzGuess'] == 345,
              'E choosing a PS5 (use_console) starts the check: the first state call has its zone (345, UTC+5:45)', (done, st['console']))
    finally:
        app.same_subnet, app.ipv6_view, app.TZ_RECHECK, app._tz_from = keep
        wait(lambda: not app._TZ_BUSY, 10)      # no check still reading the temp folder when it is removed


def main():
    tmp = Path(tempfile.mkdtemp(prefix='gse-test-menu-'))
    old = (app.DATA, app.SWAP_LIB, app.FRIENDS, app.FRIEND_SENT, app.FRIEND_BACKUPS, os.environ.get('GSE_DOCUMENTS'), dict(app.STATE))
    try:
        app.DATA = tmp / 'data'
        app.DATA.mkdir()
        app.SWAP_LIB = app.DATA / 'swaplib'
        app.FRIENDS = app.DATA / 'friends'
        app.FRIEND_SENT, app.FRIEND_BACKUPS = app.FRIENDS / 'sent.json', app.FRIENDS / 'backups'
        os.environ['GSE_DOCUMENTS'] = str(tmp / 'docs')
        for name, part in (('A', part_a), ('B', part_b), ('C', part_c), ('D', part_d), ('E', part_e)):
            try:
                part(tmp)
            except Exception:  # noqa: BLE001 - a crash is a failure of that part, the rest still runs
                traceback.print_exc()
                check(False, '%s: no crash' % name)
    finally:
        app.DATA, app.SWAP_LIB, app.FRIENDS, app.FRIEND_SENT, app.FRIEND_BACKUPS = old[:5]
        if old[5] is None:
            os.environ.pop('GSE_DOCUMENTS', None)
        else:
            os.environ['GSE_DOCUMENTS'] = old[5]
        app.STATE.clear()
        app.STATE.update(old[6])
        shutil.rmtree(tmp, ignore_errors=True)
    print('%d passed, %d failed, %d skipped (%.1f s)' % (len(PASSED), len(FAILED), len(SKIPPED), time.monotonic() - T0), flush=True)
    for f in FAILED:
        print('  FAILED:', f)
    return 1 if FAILED or not PASSED else 0


if __name__ == '__main__':
    sys.exit(main())
