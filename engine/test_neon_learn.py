# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these lines and every other credit in this file.
"""Offline test of engine/neon_learn.py (0.4.0 "Learn a car by plate") on COPIES of real decrypted saves: the files in
engine\\testdata\\learn (save01.dat ... save08.dat, listed in MANIFEST.json with their sha256). No PS5, no GarlicSaves, no
network, no ports, and nothing is written anywhere: every check reads (the changed and broken saves live in memory).

  python engine\\test_neon_learn.py          the copies
  python engine\\test_neon_learn.py --all    also every distinct decrypted save on this PC, read only: the editor's session
                                             dec folders and Documents\\GTA VI Saves (config.json, the account files and
                                             .secrets folders are never opened; folder names are never printed)

Prints the PASS and FAIL counts and a table of what was measured; exits 0 only when every check passed.
Each check holds the module against the bytes as this test's own reader reads them (not the module's reader):
  copies      each copy's sha256 is the manifest's, before and after the run
  watch       an audit hook (sys.addaudithook) is on for the whole run and notes every open() with a writing mode or
              with O_WRONLY, O_RDWR, O_CREAT, O_APPEND or O_TRUNC (builtins.open, io, os.open and pathlib alike), every
              os.remove / rename / replace / mkdir / rmdir / truncate, shutil.*, tempfile.*, and anything that runs a
              program or connects; the CLI runs in a child process under the same hook. The watch is first shown to
              note each of these (aimed at a folder that does not exist, so nothing is written) and not a plain read
  records     records() = this test's reader: key, CRC, length word, model (byte 20), spec (byte 16), layout, part list
              (section 1), plate (section 7), the rows that name the record by SaveKeys (phone list) or none (in the
              world), and the main-list rows fitted under each row
  plates      every plate of every copy: find_by_plate gives exactly the records with that plate, in save order, whatever
              the case, spaces and NULs of the plate typed (lower case, no spaces, spaced out, NULs, padded)
  keys        learn(key=) with each record's key as an int and as the CLI prints it (%08X); a key whose %08X form is all
              digits (save02 VICMOD, the Schafter S: 06667435) is read as hex, by learn() and by the CLI's --key copied
              from its own output; a key that does not read raises ValueError
  duplicates  a plate on several records gives them all; learn() without key= refuses plate_ambiguous and lists every
              one, with what tells two cars of one model apart; learn(key=) gives each one's own build; one plate on two
              cars of one model and spec with different parts is ambiguous; two records of one build give the first
  unreadable  a plate on a record whose part list does not read and on another car: plate_ambiguous (marked), never the
              other car alone; key= the broken one: no_part_list
  missing     plates no record has (also part of a plate, or one character more), blank plates: [] and None; a save
              with no vehicle record at all
  broken      a save cut short or damaged (JSAV alone, JSAV and zero bytes, cut to 100 bytes, cut in half, tail cut, a
              vehicle-section byte FF, its JSON invalid): SaveError only, from every function; the CLI exits 2 without a
              traceback (the broken bytes are read from memory, no file is made), also when the reader raises anything
              else; valid JSON with a list or an object where the main list keeps a GUID still reads
  read only   the bytes and bytearray passed in are unchanged after every call; results are copies (changing a returned
              record or learned build changes nothing the next call gives); the copies' sha256 after the run
  Neon Tide   every record of a model Neon Tide has a build of: the learned spec and model are the build's (builds.rs read
              here as text, and vehicles.json); the part lists compared, and how often they match exactly is reported
  item        every car on the phone list: the learned item is the item its own row names (written by the game); an
              aircraft row borrows a car's item (air); Neon Tide's exceptions on records changed in memory: items without
              _item (apc, duster2), police-built (montagne_police, riot, ambulance2), police specs (buffalo: the police
              item; buffalo6, dominator: the civilian item; montagne: the montagne_police build of the same spec;
              coquette4 police and minivan taxi: a guessed item that the needs block), body variants (on a base with and
              without a build), the save's own spelling, a tool record
  config      the learned config and preset: the row's SerialNumbers and OriginalPresets for a car on the list (any
              inventory: a row made in Jason's), else Neon Tide's build (its preset only under its own spec), else
              another listed car of the model (a world car given a listed car's model), else none
  fitted      every listed car: the rows fitted under its row (this test's own walk of the main list) and the learned
              build's kits, liveries, trunks, registrations, wear and other rows, with a warning that a learned build
              arrives without them; real kits and liveries are the ones Neon Tide's LOOKS names
  walker      records made here: the plate is the last section 7 of 8 bytes and flag 0 (decoys before and after it),
              section 1 must be 4 * (count + 1) bytes, a wrong length word, a section into the trailer, a walk that does
              not end exactly at the end mark or a wrong CRC reads nothing; NULs inside a plate are ignored when matching
  names       model_id and name for a model vehicles.json knows; an unknown model: no id, no item, the needs name a name
              list such as the DurtyFree dumps; known_names names a model or a spec only when joaat(name) is the hash; a
              vehicles.json that fails to load once is read again on the next call, and its needs say it did not load
  CLI         python engine\\neon_learn.py <copy> <plate>: the records and the learned build; --key, --json, --list,
              --names; exit 0 / 1 (no such plate) / 2 (not a save, a bad --key); every run, found or not, prints only
              the file's own name (never the copies' folder, its parent, the engine folder or the home folder, as typed,
              with / or JSON-escaped), no traceback, and writes nothing
  neon_vehicles  (when it imports) its vehicles() rows of Lucia's table name the same records as on_list here
Mutation check, 2026-12-02: 81 broken copies of the module (each in a scratch folder, run by a scratch copy of this test
that reads these copies read only): the review's survivors, each fix undone one at a time, and the first build's set.
79 caught. The 2 that survive cannot be told apart from the module by any input: with the bound on a section's length
loosened or removed, a section that runs into the 12-byte trailer or past the end is still refused, because the end mark
must sit exactly 12 bytes before the end and such a section leaves no room for it.
"""
import builtins, collections, contextlib, copy, hashlib, io, json, os, pathlib, re, shutil, struct, subprocess, sys, time
import traceback, zlib

sys.dont_write_bytecode = True          # writes nothing: not even engine\__pycache__
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import money                    # noqa: E402
import neon_learn as nl         # noqa: E402

try:
    sys.stdout.reconfigure(errors='replace')
except (AttributeError, ValueError):
    pass
CLI = os.path.join(HERE, 'neon_learn.py')
DATA = os.path.join(HERE, 'testdata', 'learn')
NEON_SRC = os.path.join(os.path.dirname(os.path.dirname(HERE)), 'neon-tide-0.5.18', 'neon-save-editor', 'src')
CODE, VEH, RECS = '$0x7a47cb05', '$0x7e56d644', '$0x74b31be3'
K_KEY, K_CRC, K_DATA = '$0x1b60404d', '$0x5405a4f4', '$0x08ccb621'
TABLE, INVS, INV_BLOCK = '$0x6ebbccb1', '$0x789bdd41', '$0xd3f59a5e'
MAIN, GUID, PARENT, ITEM, SLOT, QTY, PARENTS = ('$0xfc8f2620', '$0xb4bfeab1', '$0xc5730137', '$0xbe8e255c', '$0x12ae4287',
                                                '$0xe3fead7a', '$0xd558e4da')
SAVE_ROOT = os.path.join(os.path.expanduser('~'), 'GTA6SaveEditor', 'consoles')
DOCS = os.path.join(os.path.expanduser('~'), 'Documents', 'GTA VI Saves')
NEUTRAL = os.path.abspath(os.sep)       # the CLI runs from here: not the engine folder
PASSED, FAILED, SKIPPED = [], [], []
T0 = time.monotonic()
STATS = collections.Counter()
PARTS = collections.Counter()           # (build kind, layout form, match) of records with a Neon Tide build


def check(ok, name):
    (PASSED if ok else FAILED).append(name)
    if not ok:
        print('    FAIL', name, flush=True)
    return ok


def skip(name):
    SKIPPED.append(name)
    print('    SKIPPED', name, flush=True)


def raises(code, fn, *a, **k):
    """True when fn raises money.SaveError(code); any other error, or none, is False."""
    try:
        fn(*a, **k)
    except money.SaveError as e:
        return str(e) == code
    except Exception:
        return False
    return False


def raises_value_error(fn, *a, **k):
    try:
        fn(*a, **k)
    except ValueError:
        return True
    except Exception:
        return False
    return False


def H(x):
    return joaat(x)


joaat = money.joaat
TRUNK, REGISTRATION = joaat('slotid_trunk'), joaat('slotid_registration')
WEAR = ('bodywork', 'engine', 'interior', 'wheels', 'tires')


# ---------------- read only: an audit hook watches everything the module does ----------------
# The same source runs here and in the CLI's child process (BOOT below).
WATCH_SRC = r'''
import os
WRITE_EVENTS = frozenset((
    'os.remove', 'os.rename', 'os.rmdir', 'os.mkdir', 'os.truncate', 'os.link', 'os.symlink', 'os.chmod', 'os.lchmod',
    'os.chown', 'os.lchown', 'os.chflags', 'os.lchflags', 'os.utime', 'os.setxattr', 'os.removexattr', 'os.startfile',
    'os.system', 'os.kill', 'os.killpg', 'os.fork', 'os.forkpty', 'mmap.__new__'))
WRITE_PREFIXES = ('shutil.', 'tempfile.', 'subprocess.', '_winapi.', 'socket.', 'urllib.', 'http.client.', 'ftplib.',
                  'smtplib.', 'poplib.', 'imaplib.', 'nntplib.', 'telnetlib.', 'webbrowser.', 'winreg.', 'sqlite3.',
                  'ctypes.', 'os.exec', 'os.spawn', 'os.posix_spawn')
WRITE_FLAGS = os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_APPEND | os.O_TRUNC


def writes(event, args):
    """None, or a note (a file's own name, never its folder) when an audit event writes, creates, removes or renames a
    file, runs a program or connects."""
    if event == 'open':
        a = tuple(args) + (None, None, None)
        mode, flags = a[1], a[2]
        if (isinstance(mode, str) and any(c in mode for c in 'wax+')) or (isinstance(flags, int) and flags & WRITE_FLAGS):
            return 'open %s (%s)' % (os.path.basename(str(a[0])), mode if isinstance(mode, str) else 'flags 0x%x' % flags)
        return None
    if event in WRITE_EVENTS or event.startswith(WRITE_PREFIXES):
        return event
    return None
'''
_NS = {}
exec(WATCH_SRC, _NS)
writes = _NS['writes']
_WATCHES = []                           # the .seen lists of the watches now open
_PAUSED = [0]


def _audit(event, args):
    if _WATCHES and not _PAUSED[0]:
        note = writes(event, args)
        if note:
            for seen in _WATCHES:
                seen.append(note)


sys.addaudithook(_audit)


class Watch:
    """While open, every audit event that writes, creates, removes or renames a file, runs a program or connects is
    noted in .seen (see WATCH_SRC)."""

    def __enter__(self):
        self.seen = []
        _WATCHES.append(self.seen)
        return self

    def __exit__(self, *exc):
        for i, s in enumerate(_WATCHES):
            if s is self.seen:
                del _WATCHES[i]
                break
        return False


@contextlib.contextmanager
def test_only():
    """The test's own child processes (the CLI runs, watched in the child): not the module's doing."""
    _PAUSED[0] += 1
    try:
        yield
    finally:
        _PAUSED[0] -= 1


@contextlib.contextmanager
def fake_files(files):
    """open(path) of each path in files reads those bytes from memory (nothing is written to make them)."""
    real = builtins.open

    def fake(file, mode='r', *a, **k):
        if isinstance(file, str) and file in files and 'r' in str(mode) and not any(c in str(mode) for c in 'wax+'):
            return io.BytesIO(files[file])
        return real(file, mode, *a, **k)
    builtins.open = fake
    try:
        yield
    finally:
        builtins.open = real


# The CLI in a child process: the same audit hook, a note on stderr for each write; -I (no user site, no PYTHON*
# variables, no current folder on the path), -B (no .pyc), UTF-8 output.
BOOT = WATCH_SRC + r'''
import runpy, sys
cli, engine = sys.argv[1], sys.argv[2]
sys.argv = [cli] + sys.argv[3:]
sys.path[:0] = [os.path.dirname(cli), engine]


def _hook(event, args):
    note = writes(event, args)
    if note:
        sys.__stderr__.write('AUDIT-WRITE %s\n' % note)
        sys.__stderr__.flush()


sys.addaudithook(_hook)
runpy.run_path(cli, run_name='__main__')
'''


def run_cli(*args):
    """python engine\\neon_learn.py <args> in a child process, from a neutral folder: (exit code, output)."""
    with test_only():
        p = subprocess.run([sys.executable, '-I', '-B', '-X', 'utf8', '-c', BOOT, CLI, HERE] + [str(a) for a in args],
                           capture_output=True, text=True, encoding='utf-8', errors='replace', cwd=NEUTRAL, timeout=120)
    return p.returncode, p.stdout + p.stderr


def run_main(args, files=None):
    """neon_learn.main(args) in this process, under the watch: (exit code, output). files: paths read from memory."""
    buf = io.StringIO()
    with fake_files(files or {}), contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
        try:
            code = nl.main([str(a) for a in args])
        except SystemExit as e:
            code = e.code
        except Exception:
            traceback.print_exc()           # a traceback is a failure: its paths show the engine folder
            code = 1
    return code, buf.getvalue()


def shows(out):
    """'' when the output shows no folder, traceback or write; else what it shows (labels only, never the folder)."""
    low, bad = out.lower(), []
    for label, p in (('the copies\' folder', DATA), ('its parent', os.path.dirname(DATA)), ('the engine folder', HERE),
                     ('the home folder', os.path.expanduser('~'))):
        if any(f.lower() in low for f in (p, p.replace('\\', '/'), json.dumps(p)[1:-1])):
            bad.append(label)
    bad += [label for word, label in (('testdata', 'testdata'), ('traceback', 'a traceback'), ('audit-write', 'a write'))
            if word in low]
    return ', '.join(bad)


def cli_check(what, code, out, want, ok=True):
    leak = shows(out)
    return check(code == want and ok and not leak, 'CLI: %s: exit %s (want %s), writes nothing, prints no folder%s' % (
        what, code, want, (' - shows %s' % leak) if leak else ''))


# ---------------- this test's own reader ----------------
def tnorm(s):
    if isinstance(s, (bytes, bytearray)):
        s = bytes(s).decode('latin-1')
    return ''.join(c for c in s if c not in ' \x00\t\r\n').upper()


def col_of(t, k):
    v = t.get(k)
    return v.get('$data', []) if isinstance(v, dict) else (v or [])


def own_fitted(inv, guid):
    """[(item, slot)] of the main-list rows under the vehicle row with this GUID, in save order: children, their children
    and so on, but nothing inside a trunk."""
    main = inv.get(MAIN) or {}
    guids, pidx, items, slots = (col_of(main, k) for k in (GUID, PARENT, ITEM, SLOT))
    parents = col_of(inv, PARENTS)
    kids = collections.defaultdict(list)
    for j, q in enumerate(pidx):
        if 0 <= q < len(parents):
            kids[parents[q]].append(j)
    got_, seen = [], {guid}

    def visit(g):
        for j in kids.get(g, []):
            if guids[j] not in seen:
                seen.add(guids[j])
                got_.append(j)
                if slots[j] & 0xffffffff != TRUNK:
                    visit(guids[j])
    visit(guid)
    return [(items[j] & 0xffffffff, slots[j] & 0xffffffff) for j in sorted(got_)]


def own_read(b):
    """([{index, key, sound, model, spec, layout, parts, plate8}], {key: [(inv, row, item, nick1, serial, preset,
    fitted)]}, items): the records and rows as this test reads them."""
    ents, secs, _, _, _ = money._load(b)
    sec = {e[0]: s for e, s in zip(ents, secs)}
    recs = json.loads(sec[0x7e56d644])[CODE][VEH][RECS]
    invs = json.loads(sec[0xd3f59a5e])[CODE][INV_BLOCK][INVS]
    rows, items = {}, set()
    for i, inv in enumerate(invs):
        t = inv.get(TABLE)
        if not isinstance(t, dict):
            continue
        keys, its, n1 = col_of(t, '$0xd65b1f97'), col_of(t, '$0xbe8e255c'), col_of(t, '$0xb3d46c50')
        ser, pre, gid = col_of(t, '$0x851442d9'), col_of(t, '$0xcba9e511'), col_of(t, GUID)
        for r, k in enumerate(keys):
            items.add(its[r] & 0xffffffff)
            if k & 0xffffffff:
                rows.setdefault(k & 0xffffffff, []).append((i, r, its[r] & 0xffffffff, n1[r] & 0xffffffff,
                                                            ser[r] & 0xffffffff, pre[r] & 0xffffffff,
                                                            own_fitted(inv, gid[r])))
    out = []
    for j, rec in enumerate(recs):
        blob = bytes(rec[K_DATA]['$data'])
        u = lambda at: int.from_bytes(blob[at:at + 4], 'little')
        e = {'index': j, 'key': rec[K_KEY] & 0xffffffff, 'sound': False, 'model': None, 'spec': None, 'layout': None,
             'parts': None, 'plate8': None}
        out.append(e)
        if len(blob) < 64 or u(0) != len(blob) or zlib.crc32(blob) != rec[K_CRC] & 0xffffffff:
            continue
        e.update(sound=True, model=u(20), spec=u(16))
        pos, lay = 26, []
        while pos + 12 <= len(blob) and u(pos) != 0xffffffff:
            sid, ln, fl = u(pos), u(pos + 4), u(pos + 8)
            body = blob[pos + 12:pos + 12 + ln]
            lay.append(sid)
            if sid == 1:
                e['parts'] = [int.from_bytes(body[4 + 4 * q:8 + 4 * q], 'little') for q in range(u(pos + 12))]
            if sid == 7 and ln == 8 and fl == 0:
                e['plate8'] = body
            pos += 12 + ln
        e['layout'] = lay
    return out, rows, items


def own_sections(blob):
    """[(id, flag, body)] of a record, and its footer word, as this test reads them."""
    pos, out = 26, []
    while True:
        sid, ln, fl = struct.unpack_from('<III', blob, pos)
        if sid == 0xffffffff:
            return out, struct.unpack_from('<I', blob, pos + 4)[0]
        out.append((sid, fl, blob[pos + 12:pos + 12 + ln]))
        pos += 12 + ln


def fitted_summary(fitted, spec_name, model_id):
    """The learned build's fitted, as this test classifies the rows (save.rs look_slot, basic_rows, TRUNK_SLOT): a kit
    or livery slot of the car's own spec or model, or of any model of vehicles.json (the game names some shared slots
    after another model)."""
    pre = (['slotid_vmod_%s_' % spec_name[:-5]] if (spec_name or '').endswith('_spec') else []) + \
        (['slotid_vmod_%s_base_' % model_id] if model_id else [])
    kit, liv = {joaat(p + 'kits') for p in pre} | ALL_KITS, {joaat(p + 'livery') for p in pre} | ALL_LIVERIES
    wear = {joaat(p + 'wear_' + w) for p in pre for w in WEAR}
    kinds = ['kit' if s in kit else 'livery' if s in liv else 'trunk' if s == TRUNK else 'reg' if s == REGISTRATION
             else 'wear' if s in wear else 'other' for _, s in fitted]
    return {'rows': len(fitted), 'kits': [i for (i, _), k in zip(fitted, kinds) if k == 'kit'],
            'liveries': [i for (i, _), k in zip(fitted, kinds) if k == 'livery'], 'trunks': kinds.count('trunk'),
            'registrations': kinds.count('reg'), 'wear': kinds.count('wear'), 'other': kinds.count('other'), 'read': True}


def expected(own, plate):
    w = tnorm(plate)
    return [(e['index'], e['key']) for e in own if e['sound'] and e['plate8'] is not None and w and tnorm(e['plate8']) == w]


def got(hits):
    return [(h['index'], h['key']) for h in hits]


def variants(raw):
    """The ways a user may type the plate stored as raw: as stored, lower case, without spaces, spaced out, with NULs."""
    text = raw.decode('latin-1')
    core = text.replace('\0', '')
    return [text, core.strip(), core.lower(), core.replace(' ', ''), ' '.join(core.replace(' ', '')),
            '  %s  ' % core.lower(), core.replace(' ', '') + '\0\0', raw, bytearray(raw)]


# ---------------- Neon Tide's builds.rs, read here as text (vehicle-dump.cjs reads it the same way) ----------------
def neon_builds():
    """{model: {spec, config, item, air, sure, preset, donor, parts}} and {model: police parts} from builds.rs; None
    without Neon Tide's folder."""
    p = os.path.join(NEON_SRC, 'builds.rs')
    if not os.path.isfile(p):
        return None, None
    with open(p, encoding='latin-1') as f:
        text = f.read()
    out = {}
    for m in re.finditer(r'Build \{ model: (0x[0-9a-f]+), spec: (0x[0-9a-f]+), config: (0x[0-9a-f]+), item: (0x[0-9a-f]+), '
                         r'air: (\w+), sure: (\w+), preset: (0x[0-9a-f]+|0), donor: (\w+), parts: &\[([^\]]*)\]', text):
        out[int(m[1], 16)] = {'spec': int(m[2], 16), 'config': int(m[3], 16), 'item': int(m[4], 16), 'air': m[5] == 'true',
                              'sure': m[6] == 'true', 'preset': int(m[7], 16), 'donor': m[8] == 'true',
                              'parts': [int(x, 16) for x in m[9].replace(' ', '').split(',') if x]}
    police = {}
    at = text.find('pub const POLICE:')
    if at >= 0:
        for m in re.finditer(r'\((0x[0-9a-f]+), &\[([^\]]*)\]\)', text[at:text.find('\n];', at)]):
            police[int(m[1], 16)] = [int(x, 16) for x in m[2].replace(' ', '').split(',') if x]
    return out, police


BUILDS, POLICE = neon_builds()
with open(os.path.join(HERE, 'neon', 'vehicles.json'), 'rb') as _f:
    CAT = json.load(_f)
MODELS = {m['hash']: m for m in CAT['models']}
BY_ID = {m['id']: m for m in CAT['models']}
SPEC_BUILD = {}
for _m in CAT['models']:
    if _m.get('build'):
        SPEC_BUILD.setdefault(_m['build']['spec'], _m['build'])
ALL_PREFIXES = ['slotid_vmod_%s_%s_' % (i, k) for i in list(BY_ID) + [v['model_id'] for v in CAT['builder']['variants']]
                for k in ('base', 'police', 'taxi', 'lifeguard')]
ALL_KITS = frozenset(joaat(p + 'kits') for p in ALL_PREFIXES)
ALL_LIVERIES = frozenset(joaat(p + 'livery') for p in ALL_PREFIXES)


# ---------------- per save ----------------
def check_save(label, b, deep=True):
    """Every check that needs only one save's bytes. deep: also every way of typing each plate and the read-only watch
    with a cold cache."""
    before = hashlib.sha256(b).hexdigest()
    own, rows, items = own_read(b)
    recs = nl.records(b)
    STATS['saves'] += 1
    STATS['records'] += len(own)
    check(len(recs) == len(own), '%s: records() lists every record (%d)' % (label, len(own)))
    same, fit_ok = True, True
    for e, r in zip(own, recs):
        same &= r['index'] == e['index'] and r['key'] == e['key'] and r['sound'] == e['sound']
        if e['sound']:
            same &= (r['model_hash'], r['spec_hash'], r['layout'], r['parts']) == (e['model'], e['spec'], e['layout'], e['parts'])
            same &= r['plate_raw'] == (e['plate8'].hex() if e['plate8'] is not None else None)
            mine = rows.get(e['key'], [])
            same &= r['on_list'] == bool(mine) and r['where'] == ('phone list' if mine else 'in the world')
            same &= [(x['inv'], x['row'], x['item'], x['nick1'], x['serial'], x['preset']) for x in r['rows']] == \
                [m[:6] for m in mine]
            same &= all(x['who'] == 'Lucia' for x in r['rows'] if x['inv'] == 0)
            fit_ok &= [[(f['item'], f['slot']) for f in (x['fitted'] or [])] for x in r['rows']] == [m[6] for m in mine]
            STATS['sound'] += 1
            STATS['on the phone list' if mine else 'only in the world'] += 1
            STATS['layout %s' % ','.join(map(str, e['layout']))] += 1
            if ('%08X' % e['key']).isdigit():
                STATS['records whose key prints as 8 digits (%08X)'] += 1
    check(same, '%s: records() = this test\'s reader (key, model, spec, layout, parts, plate, rows by SaveKeys)' % label)
    check(fit_ok, '%s: every row\'s fitted = the main-list rows under it, as this test walks them (trunk contents '
                  'left out)' % label)
    by_plate = collections.Counter(tnorm(e['plate8']) for e in own if e['sound'] and e['plate8'] is not None)
    STATS['plates'] += len(by_plate)
    STATS['plates on several records'] += sum(1 for c in by_plate.values() if c > 1)
    STATS['records whose plate is on another record too'] += sum(c for c in by_plate.values() if c > 1)
    # every plate: exactly its records, however it is typed; every key, as an int and as the CLI prints it
    ok_find, ok_learn, ok_dupe, ok_hex = True, True, True, True
    for e in own:
        if not e['sound'] or e['plate8'] is None:
            continue
        want = expected(own, e['plate8'])
        for q in (variants(e['plate8']) if deep else [e['plate8'].decode('latin-1')]):
            if got(nl.find_by_plate(b, q)) != want:
                ok_find = False
                print('      plate %r of record %d: %s, expected %s' % (e['plate8'], e['index'], got(nl.find_by_plate(b, q)), want))
        x = nl.learn(b, e['plate8'], key=e['key'])
        ok_learn &= x is not None and (x['key'], x['model_hash'], x['spec_hash'], x['parts'], x['layout']) == \
            (e['key'], e['model'], e['spec'], e['parts'], e['layout']) and x['source'] == 'learned from save' \
            and x['plate'] == e['plate8'].split(b'\0')[0].decode('latin-1').rstrip() and x['keys'] == [e['key']]
        y = nl.learn(b, e['plate8'], key='%08X' % e['key'])
        ok_hex &= y is not None and y['key'] == e['key'] and y['parts'] == e['parts']
        builds = {(MODELS.get(o['model'], {}).get('id'), o['model'], o['spec'], tuple(o['parts']))
                  for o in own if (o['index'], o['key']) in want}
        if len(want) > 1 and len(builds) > 1:
            STATS['ambiguous plate lookups'] += 1
            try:
                nl.learn(b, e['plate8'])
                ok_dupe = False
            except nl.LearnError as err:
                ok_dupe &= str(err) == 'plate_ambiguous' and [c['key'] for c in err.candidates] == [k for _, k in want]
        elif want:
            x = nl.learn(b, e['plate8'])
            ok_dupe &= x is not None and x['matches'] == len(want) and x['key'] == want[0][1]
    check(ok_find, '%s: find_by_plate gives exactly the records of each plate, in save order, however it is typed' % label)
    check(ok_learn, '%s: learn(plate, key=) gives each record\'s own spec, model, parts, layout and plate' % label)
    check(ok_hex, '%s: learn(plate, key=\'%%08X\') (the key as the CLI prints it) gives each record\'s own build' % label)
    check(ok_dupe, '%s: a plate on several different cars: plate_ambiguous listing every one; one car: its build' % label)
    # missing plates
    have = set(by_plate)
    probes = ['ZZZZ ZZZ9', 'QX9 9XQ', 'NOPLATE', 'A', '0']
    probes += [p[:-1] for p in have if len(p) > 1] + [p + 'Q' for p in have]
    probes = [p for p in probes if tnorm(p) not in have]
    ok = all(nl.find_by_plate(b, p) == [] and nl.learn(b, p) is None for p in probes)
    ok &= all(nl.find_by_plate(b, p) == [] and nl.learn(b, p) is None for p in ('', '   ', '\0\0', None, b'', b'  \0'))
    check(ok, '%s: a plate no record has (also part of a plate, one character more) or a blank one: [] and None' % label)
    ok = all(nl.learn(b, e['plate8'], key=e['key'] ^ 1) is None for e in own[:3] if e['sound'] and e['plate8'])
    check(ok, '%s: learn with a key that is not the plate\'s: None' % label)
    # read only
    if deep:
        ba = bytearray(b)
        nl._CACHE.clear()                       # the module reads the save afresh inside the watch
        with Watch() as w:
            for e in own[:6]:
                if e['plate8'] is not None:
                    nl.find_by_plate(ba, e['plate8'])
                    nl.find_by_plate(b, e['plate8'])
                    try:
                        nl.learn(ba, e['plate8'])
                    except nl.LearnError:
                        pass
            nl.records(ba)
        check(bytes(ba) == b and hashlib.sha256(b).hexdigest() == before,
              '%s: the bytes and the bytearray passed in are unchanged' % label)
        check(w.seen == [], '%s: nothing opened for writing, renamed or removed while the module ran (%s)' % (label, w.seen[:3]))
    return own, rows


def neon_compare(label, b, own, rows):
    """Records of models Neon Tide has a build of: learned spec and model = the build's; parts compared; and for every
    car on the phone list the learned item = its row's item (aircraft rows borrow one) and fitted = its rows."""
    spec_ok, model_ok, item_ok, n = True, True, True, 0
    row_ok, row_n, air_n = True, 0, 0
    cfg_ok, fit_ok = True, True
    for e in own:
        if not e['sound'] or e['plate8'] is None or e['parts'] is None:
            continue
        x = nl.learn(b, e['plate8'], key=e['key'])
        m = MODELS.get(e['model'])
        nb = BUILDS.get(e['model']) if BUILDS is not None else None
        jb = (m or {}).get('build')
        if jb:
            n += 1
            ref = nb or jb
            police = (m.get('police_build') or {}).get('spec') == e['spec']
            if not police:
                spec_ok &= x['spec_hash'] == ref['spec'] == jb['spec']
                model_ok &= x['model_hash'] == e['model'] == joaat(x['model_id']) and x['model_id'] == m['id']
                item_ok &= x['item_hash'] == ref['item'] == jb['item']
                if nb is not None:
                    spec_ok &= nb['spec'] == jb['spec'] and nb['parts'] == jb['parts']
            bp = ref['parts']
            match = ('exact' if e['parts'] == bp else 'same parts, other order'
                     if collections.Counter(e['parts']) == collections.Counter(bp) else 'build parts all present'
                     if set(bp) <= set(e['parts']) else 'differs')
            spec_ok &= x['neon'] is not None and x['neon']['match'] == match
            kind = 'shared car' if jb.get('donor') else 'stock build'
            PARTS[(kind, nl.FORMS.get(tuple(e['layout']), 'other'), match)] += 1
            STATS['records with a Neon Tide build'] += 1
            STATS['  learned spec and model = the build\'s'] += int(x['spec_hash'] == ref['spec'] and x['model_hash'] == e['model'])
            STATS['  part list = the build\'s exactly'] += int(match == 'exact')
        mine = rows.get(e['key'], [])
        # the row's SerialNumbers and OriginalPresets: the game's own when the car is on the list, else Neon Tide's build
        # (its preset only under its own spec), else another listed car of the same model and spec, else none
        ref_b = jb or ((BY_ID.get(x['spec_id']) or {}).get('build') if x['spec_id'] else None) or SPEC_BUILD.get(e['spec'])
        if mine:
            cfg_ok &= (x['config'], x['preset'], x['config_from']) == (mine[0][4], mine[0][5], 'row')
        elif ref_b:
            cfg_ok &= (x['config'], x['preset'], x['config_from']) == (
                ref_b['config'], (ref_b.get('preset') or 0) if ref_b['spec'] == e['spec'] else 0, 'neon tide build')
        else:
            other = [rows[o['key']][0][4] for o in own if o is not e and o['sound'] and rows.get(o['key'])
                     and (o['model'], o['spec']) == (e['model'], e['spec'])]
            cfg_ok &= x['config'] == (other[0] if other else None) and x['preset'] == 0 \
                and (x['config'] is None) == any('SerialNumbers' in s for s in x['needs'])
            STATS['cars only in the world, config from another listed car of the model'] += int(bool(other))
        if mine:
            want_fit = fitted_summary(mine[0][6], x['spec_name'], x['model_id'])
            fit_ok &= x['fitted'] == want_fit and len(x['warnings']) == int(bool(mine[0][6]))
            STATS['listed cars with rows fitted under them'] += int(bool(mine[0][6]))
            for k_ in ('rows', 'trunks', 'registrations', 'wear', 'other'):
                STATS['  fitted %s' % k_] += want_fit[k_]
            STATS['  fitted kits'] += len(want_fit['kits'])
            STATS['  fitted liveries'] += len(want_fit['liveries'])
        else:
            fit_ok &= x['fitted']['rows'] == 0 and x['warnings'] == []
        if mine:
            row_n += 1
            item = mine[0][2]
            if mine[0][3] == nl.NICK_FLYING or (x['air'] and item != x['item_hash']):
                air_n += 1
                row_ok &= x['air'] and x['item_seen'] == item != x['item_hash'] \
                    and any(item == (mm.get('build') or {}).get('item') for mm in MODELS.values())
                STATS['cars on the list: aircraft rows (a borrowed item)'] += 1
            else:
                row_ok &= x['item_hash'] == item == x['item_seen']
                STATS['cars on the list: learned item = the row\'s own item'] += int(x['item_hash'] == item)
                STATS['  of which by rule %s' % x['item_rule']] += 1
        else:
            STATS['cars only in the world'] += 1
        if x['model_id'] is None:
            STATS['unknown model (no id, no item)'] += 1
        if x['needs']:
            STATS['learned builds with needs'] += 1
        if x['config'] is None:
            STATS['  no config (SerialNumbers) found'] += 1
    if n:
        check(spec_ok, '%s: %d records of models with a Neon Tide build: learned spec = the build\'s%s' % (
            label, n, ' (builds.rs and vehicles.json)' if BUILDS is not None else ' (vehicles.json)'))
        check(model_ok, '%s: ... learned model = the build\'s model (joaat of its id)' % label)
        check(item_ok, '%s: ... learned item = the build\'s item' % label)
    if row_n:
        check(row_ok, '%s: %d cars on the phone list: learned item = the item of the car\'s own row (%d aircraft rows '
                      'borrow a car\'s item: air)' % (label, row_n, air_n))
    if own:
        check(cfg_ok, '%s: config and preset: the row\'s SerialNumbers and OriginalPresets for a car on the list, else '
                      'Neon Tide\'s build, else another listed car of the model, else none (and the needs say so)' % label)
        check(fit_ok, '%s: fitted: a listed car\'s rows under its row (kits, liveries, trunks, registrations, wear, other) '
                      'and a warning when there are any; a car only in the world has none' % label)


# ---------------- records changed in memory ----------------
def blob_of(sections, spec=0x5678, model=0x1234, footer=2):
    """A record's bytes made here: the 26-byte header, the sections [(id, flag, body)], FF FF FF FF, footer, 0."""
    b = bytearray(struct.pack('<IIIIIIH', 0, 0, 10, 1, spec, model, 0))
    for sid, fl, body in sections:
        b += struct.pack('<III', sid, len(body), fl) + body
    b += struct.pack('<III', 0xffffffff, footer, 0)
    struct.pack_into('<I', b, 0, len(b))
    return bytes(b)


def record_blob(b, index):
    ents, secs, _, _, _ = money._load(b)
    return bytes(json.loads(secs[money._sec(ents, money.SEC_VEH)])[CODE][VEH][RECS][index][K_DATA]['$data'])


def remake(blob, plate=None, parts=None, number=None):
    """A real record's bytes with another plate, part list or number (bytes 24-25); length word fixed."""
    secs, footer = own_sections(blob)
    out = bytearray(blob[:26])
    if number is not None:
        struct.pack_into('<H', out, 24, number)
    for sid, fl, body in secs:
        if sid == 7 and plate is not None and len(body) == 8 and fl == 0:
            body = plate
        if sid == 1 and parts is not None:
            body = struct.pack('<I%dI' % len(parts), len(parts), *parts)
        out += struct.pack('<III', sid, len(body), fl) + body
    out += struct.pack('<II', 0xffffffff, footer) + blob[-4:]
    struct.pack_into('<I', out, 0, len(out))
    return bytes(out)


def changed(b, index, spec=None, model=None, row_item=None, blob=None, crc=None):
    """b with record `index` given another spec and/or model (CRC right), or other bytes (blob), or another CRC, and
    optionally row 0 of Lucia's vehicle table another item; rebuilt in memory (money._rebuild), never written."""
    ents, secs, gaps, head, tail = money._load(b)
    iv = money._sec(ents, money.SEC_VEH)
    v = json.loads(secs[iv])
    rec = v[CODE][VEH][RECS][index]
    blob = bytearray(rec[K_DATA]['$data'] if blob is None else blob)
    if spec is not None:
        struct.pack_into('<I', blob, 16, spec)
    if model is not None:
        struct.pack_into('<I', blob, 20, model)
    rec[K_DATA]['$data'] = list(blob)
    rec[K_CRC] = zlib.crc32(bytes(blob)) if crc is None else crc
    secs[iv] = json.dumps(v, separators=(',', ':')).encode()
    if row_item is not None:
        ii = money._sec(ents, money.SEC_INV)
        inv = json.loads(secs[ii])
        col = inv[CODE][INV_BLOCK][INVS][0][TABLE]['$0xbe8e255c']
        (col['$data'] if isinstance(col, dict) else col)[0] = row_item
        secs[ii] = json.dumps(inv, separators=(',', ':')).encode()
    return money._rebuild(head, ents, secs, gaps, tail)


def with_row(b, inv_n, key, item, serial, preset=0, fitted=()):
    """b with a row added to inventory inv_n's vehicle table naming record `key`, and main-list rows [(item, slot) or
    (item, slot, n)] fitted under it (n: under the n-th of these rows, 1-based; 0 or none: under the vehicle's row);
    rebuilt in memory, never written. Returns (bytes, the row's GUID)."""
    ents, secs, gaps, head, tail = money._load(b)
    ii = money._sec(ents, money.SEC_INV)
    doc = json.loads(secs[ii])
    inv = doc[CODE][INV_BLOCK][INVS][inv_n]
    used = set(col_of(inv[MAIN], GUID)) | set(col_of(inv, PARENTS))
    guid = 0x0123456789ab0000
    while any(guid + n in used for n in range(len(fitted) + 1)):
        guid += 0x10000
    vals = {'$0xd65b1f97': key - (1 << 32) if key >= 1 << 31 else key, '$0xbe8e255c': item, '$0x851442d9': serial,
            '$0xcba9e511': preset, GUID: guid}
    for k, c in inv[TABLE].items():
        if isinstance(c, list):
            c.append(False)
        else:
            c.setdefault('$data', []).append(vals.get(k, 0))
    if fitted:
        pdata = inv[PARENTS].setdefault('$data', [])
        for n, f in enumerate(fitted, 1):
            up = guid + (f[2] if len(f) > 2 else 0)
            if up not in pdata:
                pdata.append(up)
            rv = {GUID: guid + n, PARENT: pdata.index(up), ITEM: f[0], SLOT: f[1], QTY: 1}
            for k, c in inv[MAIN].items():
                if isinstance(c, list):
                    c.append(False)
                else:
                    c.setdefault('$data', []).append(rv.get(k, 0))
    secs[ii] = json.dumps(doc, separators=(',', ':')).encode()
    return money._rebuild(head, ents, secs, gaps, tail), guid


def case_walker(b, index):
    """The record walk on records made here: the plate is the last section 7 of 8 bytes and flag 0, the parts are
    section 1 when it is 4 * (count + 1) bytes, and a record whose length word, CRC or walk is wrong reads nothing."""
    parts = struct.pack('<III', 2, 0xaaaa, 0xbbbb)
    good = blob_of([(1, 0, parts), (7, 1, b'DECOY123'), (7, 0, b'SHORT77'), (7, 0, b'REAL 99\0'), (5, 1, b'\0' * 12)])
    secs, footer = nl._walk(good)
    check(secs is not None and footer == 2 and [s[0] for s in secs] == [1, 7, 7, 7, 5]
          and nl._plate(good, secs) == b'REAL 99\0' and nl._parts(good, secs) == [0xaaaa, 0xbbbb]
          and nl._plate_text(b'REAL 99\0') == 'REAL 99' and nl.norm_plate(b'REAL 99\0') == 'REAL99',
          'walker: the plate is the last section 7 of 8 bytes and flag 0; section 1 gives the parts')
    bad1 = blob_of([(1, 0, struct.pack('<II', 2, 0xaaaa))])
    s1, _ = nl._walk(bad1)
    check(nl._parts(bad1, s1) is None, 'walker: a section 1 that is not 4 * (count + 1) bytes gives no part list')
    check(nl._walk(good + b'\0\0\0\0') == (None, None) and nl._walk(good[:-1]) == (None, None)
          and nl._walk(blob_of([(1, 0, parts + b'\0' * 400)])[:200]) == (None, None),
          'walker: an end mark not exactly at the end, or a section past the end: nothing read')
    bb = changed(b, index, blob=good)
    hits = nl.find_by_plate(bb, 'real99')
    check(len(hits) == 1 and hits[0]['index'] == index and hits[0]['parts'] == [0xaaaa, 0xbbbb] and hits[0]['form'] == 'other'
          and nl.find_by_plate(bb, 'DECOY123') == [] and nl.find_by_plate(bb, 'SHORT77') == [],
          'walker: in a save, only the last 8-byte flag-0 section 7 is the plate (decoys before it are not found)')
    after = blob_of([(1, 0, parts), (7, 0, b'REAL 99\0'), (7, 1, b'DECOY123'), (7, 0, b'SHORT77'), (5, 1, b'\0' * 12)])
    bb = changed(b, index, blob=after)
    hits = nl.find_by_plate(bb, 'real99')
    check(nl._plate(after, nl._walk(after)[0]) == b'REAL 99\0' and len(hits) == 1 and hits[0]['index'] == index
          and nl.find_by_plate(bb, 'DECOY123') == [] and nl.find_by_plate(bb, 'SHORT77') == [],
          'walker: a flag-1 section 7 and a 7-byte section 7 after the plate are not the plate either')
    two = blob_of([(1, 0, parts), (7, 0, b'FIRST 11'), (7, 0, b'REAL 99\0')])
    bb = changed(b, index, blob=two)
    check(nl._plate(two, nl._walk(two)[0]) == b'REAL 99\0' and len(nl.find_by_plate(bb, 'REAL 99')) == 1
          and nl.find_by_plate(bb, 'FIRST 11') == [], 'walker: of two plate sections, the last one is the plate')
    lw = bytearray(good)
    struct.pack_into('<I', lw, 0, len(lw) + 4)
    bb = changed(b, index, blob=bytes(lw))            # the CRC is right (changed() computes it over these bytes)
    check(nl.records(bb)[index]['sound'] is False and nl.find_by_plate(bb, 'real99') == [] and nl.learn(bb, 'REAL99') is None,
          'walker: a record whose length word (byte 0) is not its length, CRC right, is not read')
    trail = bytearray(blob_of([(1, 0, parts), (7, 0, b'TRAIL 77')]))
    at = 26 + 12 + len(parts)                         # section 7's header
    struct.pack_into('<I', trail, at + 4, 8 + 4)      # its length now runs 4 bytes into the 12-byte trailer
    bb = changed(b, index, blob=bytes(trail))
    r = nl.records(bb)[index]
    check(nl._walk(bytes(trail)) == (None, None) and r['sound'] and r['layout'] is None and r['plate'] is None
          and nl.find_by_plate(bb, 'TRAIL77') == [], 'walker: a section that ends inside the trailer: nothing read')
    nul = blob_of([(1, 0, parts), (7, 0, b'AB\0CD 12')])
    bb = changed(b, index, blob=nul)
    typed = [nl.find_by_plate(bb, q) for q in ('ABCD12', 'ab cd 12', 'AB\0CD 12', b'AB\0CD 12')]
    x = nl.learn(bb, 'abcd12')
    check(all(len(h) == 1 and h[0]['index'] == index for h in typed) and typed[0][0]['plate'] == 'AB'
          and typed[0][0]['plate_raw'] == b'AB\0CD 12'.hex() and nl.find_by_plate(bb, 'AB') == []
          and nl.norm_plate(b'AB\0CD 12') == 'ABCD12' and x is not None and x['plate'] == 'AB',
          'walker: a NUL inside the plate is ignored when matching (ABCD12 finds it); it is shown up to the first NUL, '
          'as Neon Tide shows it')
    bb = changed(b, index, blob=good, crc=0)
    check(nl.find_by_plate(bb, 'real99') == [] and nl.records(bb)[index]['sound'] is False and nl.learn(bb, 'REAL99') is None,
          'walker: a record whose CRC is wrong is not read (not found by its plate)')


def case_items(b, index, plate):
    """Neon Tide's item rules on one world record of save04 given other models and specs in memory."""
    learn = lambda bb, **k: nl.learn(bb, plate, key=None, **k)
    guess = lambda x: any('is a guess' in n for n in x['needs'])
    cases = [
        # (what, model id, spec name, item expected, rule, extra check)
        ('apc: its build names vehiclespec_apc_base_spec (no _item)', 'apc', 'apc_base_spec',
         H('vehiclespec_apc_base_spec'), 'build', lambda x: 'aircraft' not in x['flags']),
        ('duster2: an aircraft whose item has no _item', 'duster2', 'duster2_base_spec',
         H('vehiclespec_duster2_base_spec'), 'build', lambda x: x['air'] and 'aircraft' in x['flags']),
        ('montagne_police: police-built, its own spec and item', 'montagne_police', 'montagne_police_spec',
         H('vehiclespec_montagne_police_spec_item'), 'build', lambda x: 'police' in x['flags']),
        ('riot: police-built, item vehiclespec_riot_police_spec (no _item)', 'riot', 'riot_police_spec',
         H('vehiclespec_riot_police_spec'), 'build', lambda x: 'police' in x['flags']),
        ('ambulance2: its build is the police spec, item without _item', 'ambulance2', 'ambulance2_police_spec',
         H('vehiclespec_ambulance2_police_spec'), 'build', lambda x: True),
        ('buffalo police spec: POLICE_ITEM_SEEN, the police item', 'buffalo', 'buffalo_police_spec',
         H('vehiclespec_buffalo_police_spec_item'), 'police item seen',
         lambda x: x['name'].endswith('(police)') and 'police' in x['flags'] and x['config'] == BY_ID['buffalo']['build']['config'] and x['preset'] == 0),
        ('buffalo6 police spec: not seen, the civilian car\'s item (police_row_item); its police build compared',
         'buffalo6', 'buffalo6_police_spec', BY_ID['buffalo6']['build']['item'], 'civilian item',
         lambda x: not guess(x) and x['neon'] is not None and x['neon']['build'] == 'police build'
         and x['neon']['parts'] == len(BY_ID['buffalo6']['police_build']['parts'])
         and (POLICE is None or POLICE.get(BY_ID['buffalo6']['hash']) == BY_ID['buffalo6']['police_build']['parts'])),
        ('montagne (no stock build) with the police spec: the montagne_police build of that very spec gives the item '
         'and config', 'montagne', 'montagne_police_spec', H('vehiclespec_montagne_police_spec_item'), 'build of this spec',
         lambda x: x['name'].endswith('(police)') and not guess(x) and x['needs'] == []
         and x['config'] == BY_ID['montagne_police']['build']['config'] and x['config_from'] == 'neon tide build'),
        ('coquette4 (no stock build, no build of the spec) with the police spec: the civilian item, guessed, and the needs '
         'block it', 'coquette4', 'coquette4_police_spec', H('vehiclespec_coquette4_base_spec_item'),
         'civilian item, guessed', lambda x: guess(x) and 'police' in x['flags']),
        ('minivan (no stock build) with the taxi spec: the civilian item, guessed', 'minivan', 'minivan_taxi_spec',
         H('vehiclespec_minivan_base_spec_item'), 'civilian item, guessed', lambda x: guess(x) and x['name'].endswith('(taxi)')),
        ('blazer4 (no build), base spec: vehiclespec_blazer4_base_spec_item', 'blazer4', 'blazer4_base_spec',
         H('vehiclespec_blazer4_base_spec_item'), 'derived', lambda x: x['model_id'] == 'blazer4' and not guess(x)),
        ('dominator under a police spec: the shared car\'s config, preset 0 (its build\'s special version only under its '
         'own spec, as Neon Tide with_edits)', 'dominator', 'dominator_police_spec', BY_ID['dominator']['build']['item'],
         'civilian item', lambda x: BY_ID['dominator']['build']['preset'] and x['preset'] == 0 and not guess(x)
         and x['config'] == BY_ID['dominator']['build']['config'] and x['config_from'] == 'neon tide build'),
        ('dominator under its own spec, in the world: the build\'s config and special version (preset)', 'dominator',
         'dominator_base_spec', BY_ID['dominator']['build']['item'], 'build',
         lambda x: x['preset'] == BY_ID['dominator']['build']['preset'] and x['config'] == BY_ID['dominator']['build']['config']),
    ]
    for what, mid, spec, item, rule, extra in cases:
        bb = changed(b, index, spec=H(spec), model=H(mid))
        x = learn(bb)
        check(x is not None and x['model_id'] == mid and x['spec_hash'] == H(spec) and x['item_hash'] == item
              and x['item_rule'] == rule and extra(x), 'item: %s' % what)
    # the save's own spelling: a row names vehiclespec_blazer4_base_spec and never the usual one
    bb = changed(b, index, spec=H('blazer4_base_spec'), model=H('blazer4'), row_item=H('vehiclespec_blazer4_base_spec'))
    x = learn(bb)
    check(x['item_hash'] == H('vehiclespec_blazer4_base_spec') and x['item_rule'] == 'seen in this save',
          'item: a row of the save names vehiclespec_<id>_base_spec (Save::pending\'s 14 models): the save decides')
    bb = changed(b, index, spec=H('blazer4_base_spec'), model=H('blazer4'), row_item=H('vehiclespec_blazer4_base_spec_item'))
    check(learn(bb)['item_rule'] == 'derived', 'item: ... and the usual spelling when a row names that one')
    # a body variant whose base model has no build: the row names the base model's item (from the spec), as the game
    # names the Elegy widebody's
    bb = changed(b, index, spec=H('blazer4_base_spec'), model=H('learntest_variant'))
    x = learn(bb)
    check(x['model_id'] is None and x['item_hash'] is None and x['spec_id'] == 'blazer4',
          'item: a variant no list names, on a base without a build: no id, no item')
    x = learn(bb, known_names=['learntest_variant'])
    check(x['model_id'] == 'learntest_variant' and x['spec_id'] == 'blazer4' and x['item_rule'] == 'derived'
          and x['item_hash'] == H('vehiclespec_blazer4_base_spec_item') and x['name'].endswith('(learntest_variant)'),
          'item: ... named by known_names: the item of the model its spec names (vehiclespec_blazer4_base_spec_item)')
    # a model and spec nobody names, then known_names
    bb = changed(b, index, spec=H('learntest_car_base_spec'), model=H('learntest_car'))
    x = learn(bb)
    check(x['model_id'] is None and x['item_hash'] is None and x['item_rule'] is None and x['name'].startswith('Unknown vehicle')
          and any('DurtyFree' in n and 'known_names' in n for n in x['needs']),
          'names: a model and spec no list names: model_id None, item_hash None, the needs ask for a name list (DurtyFree)')
    for how, names in (('a list of names', ['learntest_car']), ('hash -> name, hex text', {'0x%08x' % H('learntest_car'): 'learntest_car'}),
                       ('hash -> name, int', {H('learntest_car'): 'LearnTest_Car'})):
        x = learn(bb, known_names=names)
        check(x['model_id'] == 'learntest_car' and x['named_by'] == 'known_names' and x['spec_kind'] == 'base'
              and x['item_hash'] == H('vehiclespec_learntest_car_base_spec_item') and x['item_rule'] == 'derived'
              and not any('not in vehicles.json' in n for n in x['needs']),
              'names: known_names as %s names the model; the item follows' % how)
    x = learn(bb, known_names={H('learntest_car'): 'Learn Test Car'})
    check(x['model_id'] is None and x['item_hash'] is None and x['name'] == 'Learn Test Car',
          'names: a name that does not hash to the model is a label only: no id, no item')
    bb = changed(b, index, spec=H('buffalo_learntest_spec'), model=H('buffalo'))
    x = learn(bb)
    check(x['model_id'] == 'buffalo' and x['spec_id'] is None and x['item_hash'] is None
          and any('spec' in n for n in x['needs']), 'names: a known model under a spec no list names: no item, needs the spec')
    x = learn(bb, known_names=['buffalo_learntest_spec'])
    check(x['item_hash'] == H('vehiclespec_buffalo_learntest_spec_item') and x['spec_name'] == 'buffalo_learntest_spec',
          'names: known_names names the spec: the item follows the game\'s pattern vehiclespec_<spec>_item')
    check(nl.known(['Buffalo']) == {H('buffalo'): 'Buffalo'} and nl.hash_of('0x01AE51FC') == 0x01ae51fc
          and nl.hash_of('-1') == 0xffffffff and nl.hash_of('zz') is None and nl.hash_of(True) is None
          and nl.hash_of('4294967296') is None and nl.hash_of('3166953903') == 3166953903,
          'names: known() and hash_of() read the forms a name list comes in')


def case_keys(saves):
    """A key whose %08X form is all digits: the Schafter S of save02's VICMOD (06667435) is picked by that text."""
    b2, s2 = saves['save02.dat'], os.path.join(DATA, 'save02.dat')
    schafter = next(h for h in nl.find_by_plate(b2, 'VICMOD') if h['model_id'] == 'schafters')
    check(schafter['key'] == 0x06667435 and nl.hash_of('06667435') == 0x06667435 and nl.key_of('06667435') == 0x06667435
          and nl.key_of('0x06667435') == nl.key_of(' 0X06667435 ') == nl.key_of('6667435') == nl.key_of(0x06667435) == 0x06667435
          and nl.key_of(-1) == 0xffffffff, 'keys: 06667435 reads as hex, as printed (hash_of and key_of)')
    check(all(raises_value_error(nl.key_of, k) for k in ('zz', '', '0x', '123456789', '0x123456789', '-1', '1.5', 1.5,
                                                         True, b'06667435', 0x100000000, -0x80000001)),
          'keys: key_of() refuses what is not a key (ValueError)')
    ok = all((nl.learn(b2, 'VICMOD', key=k) or {}).get('model_id') == 'schafters'
             for k in ('06667435', '0x06667435', 0x06667435, '6667435'))
    check(ok, 'keys: learn(VICMOD, key=\'06667435\') picks the Schafter S (also 0x06667435, the int, 6667435)')
    check(all(raises_value_error(nl.learn, b2, 'VICMOD', key=k) for k in ('zz', True, 1.5, '', 'Schafter')),
          'keys: learn() with a key that does not read raises ValueError (not None, which means no such plate)')
    names = nl.known({'06667435': 'learntest_name'})
    check(names.get(0x06667435) == 'learntest_name' and names.get(6667435) == 'learntest_name',
          'keys: a name list keyed by 8 digits is read both ways (hex first, decimal too)')
    path = os.path.join(DATA, 'learntest-names.json')
    with fake_files({path: json.dumps({'06667435': 'learntest_a', '0x0000BEEF': 'learntest_b', 'x': ['learntest_c']}).encode()}):
        ln = nl.load_names(path)
    check(ln.get(0x06667435) == 'learntest_a' and ln.get(6667435) == 'learntest_a' and ln.get(0xbeef) == 'learntest_b'
          and ln.get(H('learntest_c')) == 'learntest_c', 'keys: load_names() reads 8-digit keys both ways too')
    # the CLI: the key copied from its own output picks the car
    code, out = run_cli(s2, 'VICMOD')
    m = re.search(r'^\[\d+\] key ([0-9A-F]{8})  .*\(schafters\)$', out, re.M)
    cli_check('VICMOD lists 15 cars with their keys', code, out, 0, bool(m) and out.count('learned build: ') == 15)
    if m:
        code, out = run_cli(s2, 'VICMOD', '--key', m.group(1))
        x = nl.learn(b2, 'VICMOD', key=0x06667435)
        line = next((l for l in out.splitlines() if 'learned build: ' in l), '')
        lb = json.loads(line.split('learned build: ', 1)[1]) if line else None
        cli_check('--key %s copied from its own output picks the Schafter S' % m.group(1), code, out, 0,
                  m.group(1) == '06667435' and out.count('learned build: ') == 1 and '(schafters)' in out and lb == {
                      k: x[k] for k in ('model_id', 'model_hash', 'spec_hash', 'parts', 'item_hash', 'source', 'plate', 'layout')})
    code, out = run_cli(s2, 'VICMOD', '--key', 'zz')
    cli_check('a --key that does not read', code, out, 2, 'not a record key' in out)
    ok = True
    for h in nl.find_by_plate(b2, 'VICMOD'):            # every car of the plate, by the key as printed
        code, out = run_main([s2, 'VICMOD', '--key', '%08X' % h['key']])
        ok &= code == 0 and out.count('learned build: ') == 1 and ('key %08X ' % h['key']) in out and not shows(out)
    check(ok, 'keys: main() with --key as printed picks each of the 15 VICMOD cars')


def case_broken(saves):
    """A save cut short or damaged raises SaveError only, from every function; the CLI exits 2 without a traceback."""
    b1 = saves['save01.dat']
    ents, _, _, _, _ = money._load(b1)
    e = ents[money._sec(ents, money.SEC_VEH)]
    ff, js = bytearray(b1), bytearray(b1)
    ff[e[3] + e[4] // 2] = 0xff                           # not UTF-8
    js[e[3]] = ord('#')                                   # not JSON
    inputs = [('JSAV alone', b'JSAV', 'layout_changed'), ('JSAV and 12 zero bytes', b'JSAV' + bytes(12), 'layout_changed'),
              ('JSAV and 60 zero bytes', b'JSAV' + bytes(60), 'layout_changed'),
              ('a real save cut to 100 bytes', b1[:100], 'layout_changed'),
              ('a real save cut in half', b1[:len(b1) // 2], 'layout_changed'),
              ('a real save with its tail cut', b1[:-40], 'layout_changed'),
              ('a vehicle-section byte set to FF', bytes(ff), 'layout_changed'),
              ('the vehicle JSON made invalid', bytes(js), 'layout_changed'),
              ('not a save', b'not a save', 'not_jsav'), ('empty', b'', 'not_jsav')]
    fake = os.path.join(DATA, 'learntest-broken.dat')
    for what, data, code in inputs:
        ok = raises(code, nl.records, data) and raises(code, nl.find_by_plate, data, 'BOB RU') \
            and raises(code, nl.learn, data, 'BOB RU') and raises(code, nl.learn, bytearray(data), 'BYEBYE', key=1)
        check(ok, 'broken: %s: SaveError(%s) from records, find_by_plate and learn, no other error' % (what, code))
        c, out = run_main([fake, 'BOB RU'], files={fake: data})
        cli_check('%s' % what, c, out, 2, 'not a decrypted save' in out and 'learntest-broken.dat' in out)
    # whatever the reader raises (here a struct.error it would let through), the CLI exits 2 without a traceback
    real_records = nl.records

    def failing(*a, **k):
        raise struct.error('unpack_from requires a buffer of at least 4 bytes')
    nl.records = failing
    try:
        c, out = run_main([os.path.join(DATA, 'save01.dat'), 'BOB RU'])
    finally:
        nl.records = real_records
    cli_check('a reader error that is not a SaveError (struct.error)', c, out, 2,
              'save01.dat is not a decrypted save' in out)
    # valid JSON with a list or an object where Lucia's main list keeps a GUID: the save still reads, nothing raises
    row = nl.find_by_plate(b1, 'BYEBYE')[0]['rows'][0]
    car, n = row['guid'], len(row['fitted'])

    def odd_save(edit):
        ents_, secs_, gaps_, head_, tail_ = money._load(b1)
        ii = money._sec(ents_, money.SEC_INV)
        doc = json.loads(secs_[ii])
        edit(doc[CODE][INV_BLOCK][INVS][0])
        secs_[ii] = json.dumps(doc, separators=(',', ':')).encode()
        return money._rebuild(head_, ents_, secs_, gaps_, tail_)

    def parent_list(inv):
        ps = inv[PARENTS]['$data']
        ps[ps.index(car)] = [car]

    def child_object(inv):
        at = inv[PARENTS]['$data'].index(car)
        inv[MAIN][GUID]['$data'][col_of(inv[MAIN], PARENT).index(at)] = {'x': 1}
    for what, edit, rows in (('a list where the car\'s parent GUID is', parent_list, 0),
                             ('an object where a fitted row\'s GUID is', child_object, n - 1)):
        odd = odd_save(edit)
        try:
            x = nl.learn(odd, 'BYEBYE')
            ok = n == 3 and len(nl.records(odd)) == len(nl.records(b1)) and x is not None and x['fitted']['rows'] == rows
        except Exception as e:
            ok = False
            print('      %s' % type(e).__name__)
        check(ok, 'broken: %s in the main list: the save still reads (%d of the Elegy\'s %d fitted rows found), no error'
              % (what, rows, n))


def case_partial(saves):
    """J26 4B7 in save06 is on a parked Ganado and a Dominator out in the world. With the Ganado's section 1 broken (its
    count one more, CRC right), learn() must not hand out the Dominator alone."""
    b6 = saves['save06.dat']
    hits = nl.find_by_plate(b6, 'J26 4B7')
    gan = next(h for h in hits if h['model_id'] == 'ganado')
    dom = next(h for h in hits if h['model_id'] == 'dominator')
    blob = bytearray(record_blob(b6, gan['index']))
    at = 26                                               # section 1 comes first in the game's layouts
    check(struct.unpack_from('<I', blob, at)[0] == 1, 'unreadable: the Ganado\'s first section is section 1')
    struct.pack_into('<I', blob, at + 12, struct.unpack_from('<I', blob, at + 12)[0] + 1)
    bb = changed(b6, gan['index'], blob=bytes(blob))
    hits2 = nl.find_by_plate(bb, 'J26 4B7')
    check([(h['key'], h['parts'] is None) for h in hits2] == [(gan['key'], True), (dom['key'], False)],
          'unreadable: find_by_plate still lists both, the Ganado without a part list')
    try:
        nl.learn(bb, 'J26 4B7')
        ok, cands = False, []
    except nl.LearnError as e:
        ok, cands = str(e) == 'plate_ambiguous', e.candidates
    by = {c['key']: c for c in cands}
    check(ok and sorted(by) == sorted([gan['key'], dom['key']]) and by[gan['key']]['readable'] is False
          and by[gan['key']]['part_count'] is None and by[dom['key']]['readable'] is True
          and by[dom['key']]['part_count'] == len(dom['parts']),
          'unreadable: learn(J26 4B7) raises plate_ambiguous listing both, the Ganado marked unreadable (never the '
          'Dominator alone)')
    try:
        nl.learn(bb, 'J26 4B7', key=gan['key'])
        ok = False
    except nl.LearnError as e:
        ok = str(e) == 'no_part_list' and [c['key'] for c in e.candidates] == [gan['key']]
    x = nl.learn(bb, 'J26 4B7', key=dom['key'])
    check(ok and x is not None and x['model_id'] == 'dominator' and x['matches'] == 1,
          'unreadable: key= the Ganado: no_part_list; key= the Dominator: its build')


def case_same_model(saves, index):
    """One plate only on two cars of one model and spec with different parts (and numbers): plate_ambiguous, and the
    candidates tell them apart; the same plate on two records of one build: the first in save order."""
    b4 = saves['save04.dat']
    recs = nl.records(b4)
    other = next(r for r in recs if r['on_list'] and r['index'] != index)
    blob = record_blob(b4, index)
    parts = nl.records(b4)[index]['parts']
    a = remake(blob, plate=b'LRN 0001', parts=parts)
    b_ = remake(blob, plate=b'LRN 0001', parts=parts[:-3], number=(recs[index]['number'] + 1) % 65536)
    bb = changed(changed(b4, index, blob=a), other['index'], blob=b_)
    hits = nl.find_by_plate(bb, 'LRN 0001')
    try:
        nl.learn(bb, 'LRN 0001')
        ok, cands = False, []
    except nl.LearnError as e:
        ok, cands = str(e) == 'plate_ambiguous', e.candidates
    check(ok and len(hits) == 2 and len({(h['model_hash'], h['spec_hash']) for h in hits}) == 1,
          'same model: one plate on two cars of one model and spec, parts different: plate_ambiguous')
    fields = ('key', 'index', 'model_id', 'name', 'model_hash', 'spec_hash', 'where', 'form', 'layout', 'plate', 'readable',
              'part_count', 'number', 'row', 'serial', 'who')
    want = [{'key': h['key'], 'index': h['index'], 'model_id': h['model_id'], 'name': h['name'],
             'model_hash': h['model_hash'], 'spec_hash': h['spec_hash'], 'where': h['where'], 'form': h['form'],
             'layout': h['layout'], 'plate': h['plate'], 'readable': True, 'part_count': len(h['parts']),
             'number': h['number'], 'row': h['rows'][0]['row'] if h['rows'] else None,
             'serial': h['rows'][0]['serial'] if h['rows'] else None, 'who': h['rows'][0]['who'] if h['rows'] else None}
            for h in hits]
    check(cands == want and all(set(c) == set(fields) for c in cands)
          and cands[0]['part_count'] != cands[1]['part_count'] and cands[0]['number'] != cands[1]['number']
          and (cands[0]['row'], cands[0]['serial']) != (cands[1]['row'], cands[1]['serial']),
          'candidates: part count, number, row, serial, who, form and where tell two cars of one model apart')
    x = nl.learn(bb, 'LRN 0001', key=other['key'])
    check(x is not None and x['parts'] == parts[:-3] and x['key'] == other['key'], 'same model: key= picks one of them')
    # the same build twice: one build, the first record in save order
    c = remake(blob, plate=b'LRN 0002')
    bb = changed(changed(b4, index, blob=c), other['index'], blob=c)
    first, second = sorted([(index, recs[index]['key']), (other['index'], other['key'])])
    x = nl.learn(bb, 'LRN 0002')
    check(x is not None and x['key'] == first[1] and x['matches'] == 2 and x['keys'] == [first[1], second[1]],
          'same build: two records of one build and plate give that build, from the first record in save order')


def case_fresh(saves):
    """Results are copies: changing what find_by_plate, records and learn returned changes nothing the next call gives."""
    b1 = saves['save01.dat']
    hits, x, recs = nl.find_by_plate(b1, 'BYEBYE'), nl.learn(b1, 'BYEBYE'), nl.records(b1)
    snap = copy.deepcopy((hits, x, recs))
    hits[0]['parts'].append(0xdead)
    hits[0]['layout'].append(99)
    hits[0]['rows'][0]['item'] = 0
    hits[0]['rows'][0]['fitted'].clear()
    hits[0]['sections'][0]['length'] = -1
    x['parts'].append(0xdead)
    x['layout'].append(99)
    x['fitted']['kits'].append(0xdead)
    x['keys'].append(0)
    for r in recs:
        if r['parts']:
            r['parts'].clear()
        r['rows'].clear()
    check((nl.find_by_plate(b1, 'BYEBYE'), nl.learn(b1, 'BYEBYE'), nl.records(b1)) == snap,
          'read only: changing a returned record, learned build or record list changes nothing the next call gives')


def case_jason(saves, index):
    """A row in Jason's inventory names a world car: the car is on the phone list there, its config is that row's, and
    what is fitted under that row is read from Jason's main list."""
    b4 = saves['save04.dat']
    r = nl.records(b4)[index]
    kit, shared = joaat('slotid_vmod_%s_kits' % r['spec_name'][:-5]), joaat('slotid_vmod_carbonizzare_base_livery')
    other_kit, part = joaat('slotid_vmod_carbonizzare_base_kits'), joaat('slotid_learntest_part')
    bb, guid = with_row(b4, 1, r['key'], H('vehiclespec_%s_base_spec_item' % r['spec_id']), 0x1234abcd, 0,
                        fitted=[(0xb4afce1f, kit), (0x13572468, TRUNK), (0x2468ace0, shared),
                                (0x11112222, part, 1),       # under the kit: fitted too
                                (0x33334444, part, 2),       # inside the trunk: never travels
                                (0x55556666, other_kit)])    # a kit in another model's kit slot
    hits = nl.find_by_plate(bb, r['plate'])
    h = hits[0] if len(hits) == 1 else {'rows': [], 'on_list': False, 'where': None}
    row = h['rows'][0] if h['rows'] else {}
    x = nl.learn(bb, r['plate'])
    check(h['on_list'] and h['where'] == 'phone list' and len(h['rows']) == 1 and row.get('inv') == 1
          and row.get('who') == 'Jason' and row.get('row') == 0 and row.get('serial') == 0x1234abcd and row.get('guid') == guid
          and row.get('fitted') == [{'item': 0xb4afce1f, 'slot': kit}, {'item': 0x13572468, 'slot': TRUNK},
                                    {'item': 0x2468ace0, 'slot': shared}, {'item': 0x11112222, 'slot': part},
                                    {'item': 0x55556666, 'slot': other_kit}],
          'Jason: a row in Jason\'s vehicle table puts the car on the phone list (inventory 1, who Jason); fitted: the rows '
          'under it and under them, not what is inside the trunk')
    check(x is not None and x['where'] == 'phone list' and (x['config'], x['preset'], x['config_from']) == (0x1234abcd, 0, 'row')
          and x['fitted']['kits'] == [0xb4afce1f, 0x55556666] and x['fitted']['liveries'] == [0x2468ace0]
          and x['fitted']['trunks'] == 1 and x['fitted']['other'] == 1 and x['fitted']['rows'] == 5
          and any('kit B4AFCE1F, 55556666' in w and 'livery 2468ACE0' in w for w in x['warnings']),
          'Jason: learn() takes the config from Jason\'s row and reports what is fitted under it (kits in its own and in '
          'another model\'s kit slot, a livery in another model\'s slot, as the Emerus\'s sits in the Carbonizzare\'s)')


def case_config_other(saves, index):
    """A car only in the world, of a model Neon Tide has no build of, takes its config from another listed car of the
    same model and spec in the save; without one, it has none and the needs say so."""
    b4 = saves['save04.dat']
    recs = nl.records(b4)
    other = next(r for r in recs if r['on_list'] and r['index'] != index and r['rows'][0]['serial'] is not None)
    spec, model = H('blazer4_base_spec'), H('blazer4')
    plate = recs[index]['plate']
    alone = changed(b4, index, spec=spec, model=model)
    x = nl.learn(alone, plate)
    check(x is not None and x['config'] is None and x['config_from'] is None and x['preset'] == 0
          and any('SerialNumbers' in n for n in x['needs']),
          'config: a world blazer4 with no other blazer4 listed: no config, the needs ask for SerialNumbers')
    both = changed(alone, other['index'], spec=spec, model=model)
    x = nl.learn(both, plate)
    check(x is not None and x['config'] == other['rows'][0]['serial'] and x['preset'] == 0
          and x['config_from'] == 'another car of this model in this save' and not any('SerialNumbers' in n for n in x['needs']),
          'config: ... with another blazer4 on the phone list: its SerialNumbers, preset 0')
    third = changed(alone, other['index'], spec=H('blazer4_police_spec'), model=model)
    x = nl.learn(third, plate)
    check(x is not None and x['config'] is None, 'config: ... but not from a blazer4 under another spec')


def case_catalog(saves):
    """vehicles.json failing once (PermissionError) is read again on the next call; while it does not load, the needs say
    so instead of asking for a name list."""
    b1 = saves['save01.dat']
    vj = os.path.join(nl._base(), 'neon', 'vehicles.json')
    real, opened = builtins.open, []

    def refuse(file, mode='r', *a, **k):
        if isinstance(file, str) and os.path.normcase(os.path.abspath(file)) == os.path.normcase(vj):
            opened.append(mode)
            raise PermissionError(13, 'Permission denied')
        return real(file, mode, *a, **k)

    def count(file, mode='r', *a, **k):
        if isinstance(file, str) and os.path.normcase(os.path.abspath(file)) == os.path.normcase(vj):
            opened.append(mode)
        return real(file, mode, *a, **k)
    saved = nl._CAT
    nl._CAT = None
    try:
        builtins.open = refuse
        try:
            x = nl.learn(b1, 'BYEBYE')
            recs = nl.records(b1)
        finally:
            builtins.open = real
        check(len(opened) >= 1 and x is not None and x['model_id'] is None and x['item_hash'] is None
              and any('vehicles.json did not load' in n for n in x['needs']) and not any('DurtyFree' in n for n in x['needs'])
              and all(r['model_id'] is None for r in recs),
              'catalog: vehicles.json refused: no id, no item, and the needs say vehicles.json did not load (not a name list)')
        del opened[:]
        builtins.open = count
        try:
            x = nl.learn(b1, 'BYEBYE')
            tries = len(opened)
            nl.learn(b1, 'BYEBYE')
            nl.records(b1)
        finally:
            builtins.open = real
        check(tries == 1 and len(opened) == 1 and x['model_id'] == 'elegywidebody'
              and x['item_hash'] == H('vehiclespec_elegy_base_spec_item') and not any('vehicles.json' in n for n in x['needs']),
              'catalog: the next call reads vehicles.json again and learns the Elegy widebody; once loaded it is kept')
    finally:
        builtins.open = real
        nl._CAT = saved if saved is not None else nl._CAT


def case_watch():
    """The watch itself: each way of writing the mutants used is noted (aimed into a folder that does not exist, so
    nothing is written), and a plain read is not."""
    missing = os.path.join(DATA, 'learntest-no-such-folder-%d' % os.getpid())
    if os.path.exists(missing):
        skip('watch self-check: %s exists' % os.path.basename(missing))
        return
    target = os.path.join(missing, 'x.txt')
    tries = [('open(w)', lambda: open(target, 'w')), ('open(ab)', lambda: open(target, 'ab')),
             ('open(r+)', lambda: open(target, 'r+')), ('open(x)', lambda: open(target, 'x')),
             ('os.open O_CREAT|O_WRONLY', lambda: os.open(target, os.O_CREAT | os.O_WRONLY)),
             ('os.open O_RDWR', lambda: os.open(target, os.O_RDWR)),
             ('pathlib write_text', lambda: pathlib.Path(target).write_text('x')),
             ('pathlib write_bytes', lambda: pathlib.Path(target).write_bytes(b'x')),
             ('pathlib touch', lambda: pathlib.Path(target).touch()),
             ('os.remove', lambda: os.remove(target)), ('os.unlink', lambda: os.unlink(target)),
             ('os.rename', lambda: os.rename(target, target + '2')), ('os.replace', lambda: os.replace(target, target + '2')),
             ('os.mkdir', lambda: os.mkdir(os.path.join(missing, 'a', 'b'))),
             ('shutil.copyfile', lambda: shutil.copyfile(target, target + '2')),
             ('shutil.rmtree', lambda: shutil.rmtree(os.path.join(missing, 'a')))]
    ok = True
    for what, fn in tries:
        with Watch() as w:
            try:
                fn()
            except OSError:
                pass
        if not w.seen:
            ok = False
            print('      not noted: %s' % what)
    check(ok, 'watch: open() for writing (w, a, r+, x), os.open with O_CREAT or O_RDWR, pathlib write_text / '
              'write_bytes / touch, os.remove / unlink / rename / replace / mkdir, shutil.copyfile / rmtree: each noted')
    with Watch() as w:
        with open(os.path.join(DATA, 'MANIFEST.json'), 'rb') as f:
            f.read(16)
        fd = os.open(os.path.join(DATA, 'MANIFEST.json'), os.O_RDONLY)
        os.close(fd)
        pathlib.Path(DATA, 'MANIFEST.json').read_bytes()
    check(w.seen == [] and not os.path.exists(missing), 'watch: a plain read is not noted, and nothing was created')


def case_real(saves):
    """Cases on real records of the copies: the variant, the unknown model, the tool record, the aircraft rows, fitted."""
    b1, b4, b8 = saves['save01.dat'], saves['save04.dat'], saves['save08.dat']
    x = nl.learn(b1, 'BYEBYE')
    v = next(v for v in CAT['builder']['variants'] if v['model_id'] == 'elegywidebody')
    check(x is not None and x['model_id'] == 'elegywidebody' and x['model_hash'] == H('elegywidebody') == v['hash']
          and x['spec_hash'] == H('elegy_base_spec') and x['spec_id'] == 'elegy' and x['name'].endswith('(widebody)')
          and x['item_hash'] == H('vehiclespec_elegy_base_spec_item') == x['item_seen'] and x['where'] == 'phone list',
          'real: the Elegy widebody (a body variant, under elegy_base_spec): its row names the Elegy\'s item, as derived')
    check(x['fitted']['kits'] == [0xfdc63d86] and x['fitted']['trunks'] == 1 and x['fitted']['registrations'] == 1
          and any('kit FDC63D86' in w for w in x['warnings']),
          'fitted: the Elegy widebody\'s kit is FDC63D86, the Venturas BLVD kit of Neon Tide\'s LOOKS, and the warning says so')
    gan = next(h for h in nl.find_by_plate(b1, 'J26 4B7') if h['model_id'] == 'ganado')
    x = nl.learn(b1, 'J26 4B7', key=gan['key'])
    check(x['fitted']['kits'] == [0xb4afce1f] and x['fitted']['liveries'] == [0x36167500]
          and any('kit B4AFCE1F' in w and 'livery 36167500' in w for w in x['warnings']),
          'fitted: the Ganado\'s kit B4AFCE1F and livery 36167500 are the ones Neon Tide\'s LOOKS names for the ganado')
    world = next(r for r in nl.records(b4) if r['sound'] and not r['on_list'] and r['plate'] and r['parts'])
    x = nl.learn(b4, world['plate'], key=world['key'])
    check(x['fitted'] == {'rows': 0, 'kits': [], 'liveries': [], 'trunks': 0, 'registrations': 0, 'wear': 0, 'other': 0,
                          'read': True} and x['warnings'] == [], 'fitted: a car only in the world has nothing fitted')
    x = nl.learn(b1, 'NVWY103L')
    check(x is not None and x['form'] == 'tool' and x['layout'] == [1, 5, 7] and x['model_id'] == 'schutzen'
          and x['item_hash'] == x['item_seen'], 'real: a record another tool wrote (1,5,7) reads as form "tool"')
    for plate in ('NVJFVA2X', 'NVFO3SJJ', 'NVOMMBGZ'):
        x = nl.learn(b1, plate)
        r = nl.find_by_plate(b1, plate)[0]['rows'][0]
        check(x['air'] and r['flying'] and x['item_seen'] != x['item_hash'] and 'aircraft' in x['flags'],
              'real: aircraft row %s ("Flying ...", a borrowed item): air, its own item learned' % plate)
    for r in nl.records(b8):
        if r['model_id'] in ('buzzard', 'lazer') and r['on_list']:
            x = nl.learn(b8, r['plate'], key=r['key'])
            check(x['air'] and not r['rows'][0]['flying'] and x['item_seen'] != x['item_hash'],
                  'real: %s row another tool wrote with a borrowed item and no "Flying" name: air' % r['model_id'])
    hits = nl.find_by_plate(b4, 'bob ru')
    check(len(hits) == 1 and hits[0]['model_hash'] == 0x01ae51fc and hits[0]['model_id'] is None
          and hits[0]['spec_id'] == 'blazer4' and hits[0]['where'] == 'in the world', 'real: model 01AE51FC (not in '
          'vehicles.json, under blazer4_base_spec, only in the world) is found by its plate')
    x = nl.learn(b4, 'BOB RU')
    check(x['model_id'] is None and x['item_hash'] is None and x['name'].endswith('(variant)')
          and any('DurtyFree' in n and '%08X' % H('vehiclespec_blazer4_base_spec_item') in n for n in x['needs']),
          'real: ... learned with no id and no item; the needs ask for a name list and say what its spec would give')
    x = nl.learn(b4, 'BOB RU', known_names={0x01ae51fc: 'Blazer Custom'})
    check(x['model_id'] is None and x['item_hash'] is None, 'real: ... a label that does not hash to it changes nothing')
    hits = nl.find_by_plate(saves['save06.dat'], 'j264b7')
    check([h['form'] for h in hits] == ['parked', 'world'] and all(h['on_list'] for h in hits)
          and [h['model_id'] for h in hits] == ['ganado', 'dominator'], 'real: J26 4B7 on a parked Ganado and a Dominator '
          'out in the world, both on the phone list')
    x = nl.learn(saves['save05.dat'], 'BOB RU', key=nl.find_by_plate(saves['save05.dat'], 'BOB RU')[1]['key'])
    check(x['model_id'] == 'kayak' and x['where'] == 'in the world' and 'boat' in x['flags'],
          'real: BOB RU on a bombora and a kayak, both only in the world: key= picks the kayak (flagged boat)')
    try:
        nl.learn(saves['save02.dat'], 'vicmod')
        ok = False
    except nl.LearnError as e:
        ok = str(e) == 'plate_ambiguous' and len(e.candidates) == 15 and len({c['model_id'] for c in e.candidates}) == 15 \
            and all(c['readable'] and c['part_count'] and c['row'] is not None for c in e.candidates)
    check(ok, 'real: VICMOD on 15 records of 15 models: plate_ambiguous with all 15 candidates (part count, row)')
    b7 = saves['save07.dat']
    check(nl.records(b7) == [] and all(nl.find_by_plate(b7, p) == [] and nl.learn(b7, p) is None
                                       for p in ('BOB RU', 'VICMOD', 'J26 4B7', 'BYEBYE')),
          'real: a save with no vehicle record: every plate is missing')
    check(raises('not_jsav', nl.find_by_plate, b'not a save', 'BOB RU') and raises('not_jsav', nl.learn, b'', 'X'),
          'not a save: SaveError not_jsav')
    try:
        nl.find_by_plate('text', 'BOB RU')
        ok = False
    except TypeError:
        ok = True
    check(ok, 'save_bytes must be bytes: TypeError')


def case_cli(saves):
    """python engine\\neon_learn.py <copy> <plate>: run in a child process from a neutral folder, under the watch; every
    run, found or not, prints no folder and writes nothing."""
    s1, s4 = os.path.join(DATA, 'save01.dat'), os.path.join(DATA, 'save04.dat')
    code, out = run_cli(s1, 'byebye')
    x = nl.learn(saves['save01.dat'], 'BYEBYE')
    cli_check('a plate: the record and the learned build', code, out, 0,
              '%08X' % x['key'] in out and 'learned build: ' in out and '"source": "learned from save"' in out
              and 'Elegy (widebody)' in out and 'on the phone list' in out and 'warning: ' in out and 'save01.dat' in out)
    line = next((l for l in out.splitlines() if 'learned build: ' in l), '')
    lb = json.loads(line.split('learned build: ', 1)[1]) if line else None
    check(lb == {k: x[k] for k in ('model_id', 'model_hash', 'spec_hash', 'parts', 'item_hash', 'source', 'plate', 'layout')},
          'CLI: the printed learned build is learn()\'s')
    code, out = run_cli(s1, 'BOB RU')
    cli_check('a plate on 3 cars: all three', code, out, 0, 'several cars' in out and out.count('learned build: ') == 3)
    k = nl.find_by_plate(saves['save01.dat'], 'BOB RU')[1]['key']
    code, out = run_cli(s1, 'BOB RU', '--key', '0x%08x' % k)
    cli_check('--key picks one of them', code, out, 0, out.count('learned build: ') == 1 and '%08X' % k in out)
    code, out = run_cli(s1, 'BOB RU', '--key', '0x00000001')
    cli_check('a --key that is none of the plate\'s records: its keys listed', code, out, 1,
              'none with the key 00000001' in out and '%08X' % k in out)
    code, out = run_cli(s1, 'NO SUCH')
    cli_check('a missing plate', code, out, 1, 'No vehicle record' in out and 'save01.dat' in out)
    code, out = run_cli(s1, 'BYEBYE', '--json')
    try:
        doc = json.loads(out)
        ok = doc['file'] == 'save01.dat' and len(doc['matches']) == 1 and doc['learned'][0]['model_id'] == 'elegywidebody' \
            and doc['learned'][0]['fitted']['kits'] == [0xfdc63d86]
    except ValueError:
        ok = False
    cli_check('--json', code, out, 0, ok)
    code, out = run_cli(s1, 'NO SUCH', '--json')
    cli_check('--json, a missing plate', code, out, 1, '"matches": []' in out)
    code, out = run_cli(s1, '--list')
    cli_check('--list lists every record with its plate', code, out, 0, out.count('\n') >= 29 and 'RHINO 01' in out)
    code, out = run_cli(s1, '--list', '--json')
    cli_check('--list --json', code, out, 0, '"records"' in out and 'RHINO 01' in out)
    code, out = run_cli(os.path.join(DATA, 'MANIFEST.json'), 'BOB RU')
    cli_check('not a save', code, out, 2, 'not a decrypted save' in out and 'MANIFEST.json' in out)
    code, out = run_cli(os.path.join(DATA, 'no-such-file.dat'), 'BOB RU')
    cli_check('a file that does not read', code, out, 2, 'Cannot read no-such-file.dat' in out)
    code, out = run_cli(s1, 'BOB RU', '--names', os.path.join(DATA, 'no-such-names.json'))
    cli_check('a name list that does not read', code, out, 2, 'Cannot read the name list no-such-names.json' in out)
    code, out = run_cli(s4, 'BOB RU', '--names', os.path.join(HERE, 'neon', 'vehicles.json'))
    cli_check('--names with a name list (vehicles.json itself) that does not name the model: still unknown, the needs '
              'say so', code, out, 0, 'needs: the model 01AE51FC is not in vehicles.json' in out)


def case_neon_vehicles(saves):
    """neon_vehicles.vehicles(): the rows of Lucia's table that have a record name the same records as on_list here."""
    try:
        import neon_vehicles as nv
    except Exception as e:                  # another workflow may be changing it: this cross-check is then skipped
        skip('neon_vehicles cross-check (%s)' % type(e).__name__)
        return
    for name, b in sorted(saves.items()):
        try:
            v = nv.vehicles(b)
        except Exception as e:
            skip('neon_vehicles cross-check on %s (%s)' % (name, type(e).__name__))
            continue
        theirs = sorted((r['key'] & 0xffffffff, r['plate']) for r in v['rows'] if r.get('record'))
        mine = sorted((r['key'], r['plate']) for r in nl.records(b) if any(x['inv'] == 0 for x in r['rows']))
        check(theirs == mine, '%s: neon_vehicles.vehicles() rows with a record = on_list here (keys and plates)' % name)


# ---------------- every save on this PC (--all), read only ----------------
def pc_saves():
    """{sha256: (label, path)} of every distinct decrypted save (JSAV) in the editor's session dec folders and Documents\\GTA
    VI Saves. Labels are session id (a date and time) + slot file; config.json, *.json files and .secrets folders are
    never opened."""
    found = {}

    def scan(top, label_of):
        for root, dirs, files in os.walk(top):
            dirs[:] = [d for d in dirs if d != '.secrets']
            for f in files:
                if f.lower().endswith(('.json', '.png', '.sfo')) or f in ('keystone', 'config.json'):
                    continue
                p = os.path.join(root, f)
                try:
                    with open(p, 'rb') as fh:
                        if fh.read(4) != b'JSAV':
                            continue
                    with open(p, 'rb') as fh:
                        b = fh.read()
                except OSError:
                    continue
                found.setdefault(hashlib.sha256(b).hexdigest(), (label_of(p, f), p))
    if os.path.isdir(SAVE_ROOT):
        for c in os.listdir(SAVE_ROOT):
            sroot = os.path.join(SAVE_ROOT, c, 'sessions')
            if c == '.secrets' or not os.path.isdir(sroot):
                continue
            for s in os.listdir(sroot):
                dec = os.path.join(sroot, s, 'dec')
                if os.path.isdir(dec):
                    scan(dec, lambda p, f, s=s: '%s %s' % (s, f))
    if os.path.isdir(DOCS):
        scan(DOCS, lambda p, f: 'Documents %s' % f)
    return found


def read(p):
    with open(p, 'rb') as f:
        return f.read()


def run(every):
    with open(os.path.join(DATA, 'MANIFEST.json'), encoding='utf-8') as f:
        man = json.load(f)
    saves = {}
    for e in man['saves']:
        b = read(os.path.join(DATA, e['file']))
        check(hashlib.sha256(b).hexdigest() == e['sha256'] and len(b) == e['size'], 'copy %s is the manifest\'s (sha256)' % e['file'])
        saves[e['file']] = b
    if BUILDS is None:
        skip('Neon Tide builds.rs not found: the builds are vehicles.json\'s only')
    else:
        check(len(BUILDS) == sum(1 for m in CAT['models'] if m.get('build')) and all(
            BUILDS.get(m['hash'], {}).get('item') == m['build']['item'] for m in CAT['models'] if m.get('build')),
            'Neon Tide builds.rs and vehicles.json have the same %d builds and items' % len(BUILDS))
    print('-- the copies')
    for name, b in sorted(saves.items()):
        own, rows = check_save(name, b)
        neon_compare(name, b, own, rows)
    print('-- real records')
    nl._CACHE.clear()
    with Watch() as w:
        case_real(saves)
        case_keys(saves)
        case_partial(saves)
        case_fresh(saves)
    check(w.seen == [], 'real records: nothing opened for writing, renamed or removed (%s)' % w.seen[:3])
    print('-- Neon Tide\'s item rules, the record walk, config, Jason, vehicles.json (records changed in memory)')
    b4 = saves['save04.dat']
    rec = next(r for r in nl.records(b4) if r['plate'] == 'CN2  94T')
    with Watch() as w:
        case_items(b4, rec['index'], rec['plate'])
        case_walker(b4, rec['index'])
        case_same_model(saves, rec['index'])
        case_jason(saves, rec['index'])
        case_config_other(saves, rec['index'])
        case_catalog(saves)
    check(w.seen == [], 'changed records: nothing opened for writing, renamed or removed (%s)' % w.seen[:3])
    print('-- broken saves')
    with Watch() as w:
        case_broken(saves)
    check(w.seen == [], 'broken saves: nothing opened for writing, renamed or removed (%s)' % w.seen[:3])
    print('-- the command line')
    case_cli(saves)
    print('-- neon_vehicles')
    case_neon_vehicles(saves)
    if every:
        print('-- every distinct decrypted save on this PC (read only)')
        found = pc_saves()
        check(len(found) > 0, 'saves found on this PC: %d' % len(found))
        known = {e['sha256'] for e in man['saves']}
        for h, (label, p) in sorted(found.items(), key=lambda kv: kv[1][0]):
            if h in known:
                continue
            b = read(p)
            try:
                own, rows = check_save('%s [%s]' % (label, h[:8]), b, deep=False)
            except money.SaveError as e:
                skip('%s [%s]: %s' % (label, h[:8], e))
                continue
            neon_compare('%s [%s]' % (label, h[:8]), b, own, rows)
            check(hashlib.sha256(read(p)).hexdigest() == h, '%s [%s]: unchanged on disk' % (label, h[:8]))
    for e in man['saves']:
        check(hashlib.sha256(read(os.path.join(DATA, e['file']))).hexdigest() == e['sha256'],
              'copy %s unchanged after the run' % e['file'])


def main():
    every = '--all' in sys.argv[1:]
    print('-- the watch (before the whole-run watch opens: its write attempts are its own)')
    case_watch()
    with Watch() as whole:
        run(every)
    check(whole.seen == [], 'the whole run: the module opened nothing for writing, removed, renamed, ran or connected '
                            '(%s)' % whole.seen[:3])
    print()
    print('| measured (%s) | count |' % ('the 8 copies and every save on this PC' if every else 'the 8 copies'))
    print('|---|---|')
    for k, v in STATS.items():
        print('| %s | %d |' % (k, v))
    print()
    print('| Neon Tide build | layout | part list against the build | records |')
    print('|---|---|---|---|')
    for (kind, form, match), v in sorted(PARTS.items()):
        print('| %s | %s | %s | %d |' % (kind, form, match, v))
    tot = sum(PARTS.values())
    if tot:
        ex = sum(v for (k, f, m), v in PARTS.items() if m == 'exact')
        print('\nPart lists equal to the Neon Tide build exactly: %d of %d (%.1f%%); with every build part present (extra '
              'mods allowed): %d' % (ex, tot, 100.0 * ex / tot, sum(v for (k, f, m), v in PARTS.items()
                                                                   if m in ('exact', 'same parts, other order', 'build parts all present'))))
    print('\nPASS %d, FAIL %d, SKIPPED %d (%.1f s)' % (len(PASSED), len(FAILED), len(SKIPPED), time.monotonic() - T0))
    return 0 if not FAILED else 1


if __name__ == '__main__':
    sys.exit(main())
