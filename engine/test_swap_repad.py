# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
r"""Offline test of Save Swap's re-pad (0.3.2, item swap-repad): app.job_swap puts a source save into the slot with its JSON
byte for byte and the zero bytes after it as the game writes them (app._repad: money._load + money._rebuild, no edit), and
refuses a source that does not read the way it refused one before (Fail 'save_...'), with nothing imported.

  python -I engine/test_swap_repad.py [<editor data folder> ...] [--docs <Documents\GTA VI Saves>] [--keep]

  C  code: _import_slot, job_swap_folder, swap_sources, _patch_one, _use_base, _swap_file, job_patch and job_restore are
     0.3.1's (backups\before-0.3.2\engine\app.py; job_restore but for the 0.3.2 review's restore_by_content line);
     swap_info only also catches IndexError (a JSAV file with no sections
     made money._load raise it, and with it the whole Save Swap list); job_swap re-pads before _import_slot and keeps the
     re-padded bytes as the swap base; _repad uses only money._load, money._rebuild and money._padding
  R  real sources: every distinct Save Swap source on this PC (the sessions' dec folders and the swap library of each
     data folder, and Documents\GTA VI Saves; only read, each copied into a temp folder) goes through app.job_swap into
     a slot: the slot's game file, the ZIP handed to encrypt and the swap base are the source's JSON byte for byte, then
     the game's zero bytes (16 * ceil((E + 2) / 16) bytes in all, the rule test_padding checks); a source that already
     ends that way goes in byte for byte. Control: 0.3.1's job_swap put the others in as they were
  S  made-up padding: one game save per value of E % 16 (a money amount written longer, as test_padding does) with 0..40
     zero bytes after its JSON, padded back to an older length, or with other bytes there: _repad gives the game's file
     every time; a sample through job_swap, with 0.3.1's job_swap as the control
  U  sources that do not read: refused as save_unreadable, nothing imported, the slot as it was; since the 0.3.2 review
     money's own errors too, named in the detail (SaveError: layout_changed), e.g. a save cut short or damaged at the end
     of its JSON (item tail-check) or without an inventory section, which 0.3.1 refused as save_<code> and the page then
     answered with "Download again"; 0.3.1 imported the ones its money.scan read
  E  the slot's own save: no_change as before; its own JSON with other padding: no_change (0.3.1 imported it); a slot
     whose swap base 0.3.1 wrote with other padding takes that source again; an edit after a swap; /api/swap via app.H
  Controls: 0.3.1's job_swap run with 0.3.1's money.py (backups\before-0.3.2\engine\app.py and money.py; item
  tail-check changed money._load)

No PS5, no LAN, no GarlicSaves: encrypt and the transfer-library import are stand-ins, and the data folder, the swap
library and Documents are temp folders; HTTP only on 127.0.0.1, on a port the system picks. The saves on this PC are only
read (their size and time are checked again at the end). Printed: counts, sizes and E % 16 only, never a user, a path or
a save's name. Not part of the build (build_editor.ps1 leaves engine/test_*.py out of its snapshot).
"""
import ast, collections, hashlib, importlib.util, json, os, shutil, struct, sys, tempfile, threading, time, traceback, zipfile
from pathlib import Path

sys.dont_write_bytecode = True                      # nothing is written beside the sources or into backups
sys.stdout.reconfigure(errors='replace')
HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
OLD_APP = ROOT / 'backups' / 'before-0.3.2' / 'engine' / 'app.py'      # 0.3.1, as installed and published
OLD_MONEY_PY = ROOT / 'backups' / 'before-0.3.2' / 'engine' / 'money.py'
for _k in [k for k in os.environ if k.upper().startswith(('DT_', 'AXO_', 'GSE_'))]:
    del os.environ[_k]                              # this process only: no port, key, mode or folder from outside
sys.path.insert(0, str(HERE))
import money
import app
# 2.1.23: Velocity is on by default since 2.1.21; these checks stand in for GarlicSaves, so Velocity is off here, in a switch
# file of this test's own (as test_no_key; never the real api.vty.dev, never the project's data folder)
import tempfile as _tf
app.VELOCITY_FILE = __import__('pathlib').Path(_tf.mkdtemp(prefix='gse-vty-')) / 'velocity.json'
app.VELOCITY_FILE.write_text('{"on": false}', 'utf-8')
app.TRIALS_ALWAYS_OPEN = False   # 2026-12-03: these checks test the tested.json policy (the users' path); trials always open: test_api040 I


def _old_money():
    """0.3.1's money.py (the backup) as a module of its own, with this tree's unlock catalog: the 0.3.1 controls run with it."""
    if not OLD_MONEY_PY.is_file():
        return None
    spec = importlib.util.spec_from_file_location('money_031', OLD_MONEY_PY)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    m._UNLOCKS.update(money.unlocks())
    # 0.6.0 Trial: _import_slot stamps the save's own saved-at time (money.stamp_saved); 0.3.1 had no stamp, its saves kept
    # their time: the 0.3.1 controls run as 0.3.1 did
    m.stamp_saved = lambda b, when: (b, None)
    return m


OLD_MONEY = _old_money()

ARGS, DATAS_REAL, DOCS_REAL = sys.argv[1:], [], None
KEEP = '--keep' in ARGS
_i = 0
while _i < len(ARGS):
    if ARGS[_i] == '--docs' and _i + 1 < len(ARGS):
        DOCS_REAL = Path(ARGS[_i + 1]); _i += 2; continue
    if ARGS[_i] != '--keep':
        DATAS_REAL.append(Path(ARGS[_i]))
    _i += 1
DATAS_REAL = DATAS_REAL or [Path.home() / 'GTA6SaveEditor', ROOT / 'data']
DOCS_REAL = DOCS_REAL or app.documents_dir() / 'GTA VI Saves'            # read before Documents becomes a temp folder

TMP = Path(tempfile.mkdtemp(prefix='gse-swap-repad-'))
os.environ['GSE_DOCUMENTS'] = str(TMP / 'docs')                          # app.documents_dir(): a temp folder from here on
app.DATA = TMP / 'data'                                                  # never the editor's real data folder
app.DATA.mkdir(parents=True)
app.SWAP_LIB = app.DATA / 'swaplib'
app.UNLOCKED = app.DATA / 'cache' / 'unlocked'
app.AXO_TOKEN = ''
app.G.server = 'http://127.0.0.1:9'                                      # nothing here may reach GarlicSaves
app.CLEANUP_SCOPE = lambda proc: False

TAIL = b']\r\n}'
HOST, OWNER, SLOT_FILE, INNER = 'A1B2C3D4E5F6', 'abcdef01', 'sdimg_SAVEDATASARC0001', 'SARC0001'
ACCOUNT = bytes.fromhex('0102030405060708')                              # made up
UNREADABLE = 'That save cannot be swapped in'
PASSED, FAILED, SKIPPED = [], [], []
T0 = time.monotonic()


def check(ok, name, detail=''):
    (PASSED if ok else FAILED).append(name)
    if not ok:
        print('    FAIL ' + name + ('' if detail == '' else '  --  ' + str(detail)[:600]), flush=True)
    return ok


def skip(name, why):
    SKIPPED.append(name)
    print('    SKIP %s: %s' % (name, why), flush=True)


# ---------------- the game's rule, on its own (as test_padding writes it) ----------------
def json_end(b):
    """Just past the JSON document's closing '}': the last section's offset + length + the 4-byte tail."""
    n = sum(struct.unpack_from('<II', b, 8))
    e = struct.unpack_from('<IIIII', b, 16 + 20 * (n - 1))
    return e[3] + e[4] + len(TAIL)


def game_size(end):
    return (end + 2 + 15) // 16 * 16


def game_file(b):
    """What the game writes for b's JSON: b up to E, then zero bytes up to 16 * ceil((E + 2) / 16)."""
    e = json_end(b)
    return b[:e] + bytes(game_size(e) - e)


def follows(b):
    e = json_end(b)
    return b[e - len(TAIL):e] == TAIL and len(b) == game_size(e) and not b[e:].strip(b'\0')


def describe(b):
    e = json_end(b)
    return '%d B, E %% 16 = %d, %d bytes after the JSON' % (len(b), e % 16, len(b) - e)


# ---------------- stand-ins: encrypt and the transfer-library import ----------------
CALLS = {'encrypt': [], 'import': []}


def fake_encrypt(workspace_zip, account_id_hex, out_path, on_status=None):
    """garlic.Garlic.encrypt's stand-in: keeps what the ZIP holds, writes a made-up image."""
    with zipfile.ZipFile(workspace_zip) as z:
        CALLS['encrypt'].append({'account': account_id_hex, 'files': {i.filename: z.read(i) for i in z.infolist() if not i.is_dir()}})
    Path(out_path).write_bytes(b'stand-in for the encrypted save image')
    return out_path


def fake_run_tool(args, timeout=120):
    CALLS['import'].append([str(a) for a in args])
    return ''


app.G.encrypt = fake_encrypt
app.run_tool = fake_run_tool


def write_sfo(path, subtitle, list_param):
    """A param.sfo as app.sfo_fields reads it: SAVEDATA_LIST_PARAM (4 bytes), SUBTITLE (text, room for 128 bytes) and a
    made-up account id at 0x1b8."""
    keys = b'SAVEDATA_LIST_PARAM\0SUBTITLE\0'
    kt, dt = 20 + 16 * 2, 0x60
    t = subtitle.encode('utf-8')
    p = bytearray(0x1c0)
    struct.pack_into('<4sIIII', p, 0, b'\0PSF', 0x101, kt, dt, 2)
    struct.pack_into('<HHIII', p, 20, 0, 0x404, 4, 4, 0)
    struct.pack_into('<HHIII', p, 36, keys.index(b'SUBTITLE'), 0x204, len(t) + 1, 128, 4)
    p[kt:kt + len(keys)] = keys
    p[dt:dt + 4] = list_param
    p[dt + 4:dt + 4 + len(t)] = t
    p[0x1b8:0x1c0] = ACCOUNT
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(bytes(p))


# ---------------- the slot on the page, and sources where swap_sources finds them ----------------
SESS = None


def setup_target(own):
    """A downloaded session (temp) with one story slot whose game file is `own`; the page's user, as STATE has it."""
    global SESS
    app.STATE['console'] = {'host': '127.0.0.1', 'name': 'Test PS5', 'hostId': HOST, 'firmware': '14230000'}
    SESS = app.console_dir() / 'sessions' / '20260101-000000'
    top = SESS / 'dec' / SLOT_FILE
    (top / 'sce_sys').mkdir(parents=True)
    (top / INNER).write_bytes(own)
    write_sfo(top / 'sce_sys' / 'param.sfo', 'Target slot', b'\x01\x00\x00\x10')
    (SESS / 'lib').mkdir()
    slot = app.read_slot(SLOT_FILE, top)
    app.STATE.update(session=str(SESS), user={'id': OWNER, 'name': 'tester'}, entryId=1, title='PPSA01547', slots=[slot],
                     readyToUpload=False)
    return slot


def reset():
    """The slot as downloaded: no swap, nothing prepared."""
    slot = app.STATE['slots'][0]
    for d in ('mod', 'enc', 'swap'):
        shutil.rmtree(SESS / d, ignore_errors=True)
    app._use_base(slot, None)
    slot.update(modified=False, changes=[])
    app.STATE['readyToUpload'] = False
    CALLS['encrypt'].clear()
    CALLS['import'].clear()
    app.JOB.update(stage=None, log=[], error=None, hint=None)


PLACED = []


def place(b, i, name='SARC0003', subtitle=None, where='docs'):
    """Put a source where swap_sources finds it (Documents or the swap library, both temp folders); -> its swap entry."""
    if where == 'docs':
        top = TMP / 'docs' / 'GTA VI Saves' / ('2026-01-01 00-00 - source%d' % i)
    else:
        top = app.SWAP_LIB / ('source%d-%012x' % (i, i))
        top.mkdir(parents=True)
        (top / 'source.json').write_text(json.dumps({'label': 'source%d' % i}), 'utf-8')
    d = top / ('Source %d (%s)' % (i, name))
    d.mkdir(parents=True)
    f = d / name
    f.write_bytes(b)
    t = 1700000000 + 7 * i                          # a time of its own: swap_sources keeps one save per (size, time)
    os.utime(f, (t, t))
    if subtitle is not None:
        write_sfo(d / 'sce_sys' / 'param.sfo', subtitle, bytes([i & 0xff, 0, 0, 0x30]))
    PLACED.append(top)
    return next((s for s in app.swap_sources() if s['path'] == str(f)), None)


def unplace():
    while PLACED:
        shutil.rmtree(PLACED.pop(), ignore_errors=True)


def swap(entry, fn=None, fresh=True):
    """job_swap (or 0.3.1's, fn, with 0.3.1's money) of this source into the slot; -> what happened and what went where."""
    if fresh:
        reset()
    else:
        CALLS['encrypt'].clear()
        CALLS['import'].clear()
    was, app.money = app.money, (OLD_MONEY if fn else app.money)     # app.py looks money up when its functions run
    try:
        (fn or app.job_swap)(entry['id'], SLOT_FILE)
        outcome, detail = 'done', ''
    except app.Fail as e:
        outcome, detail = e.code, str(e.detail)
    except Exception as e:                          # 0.3.1 let some errors through: the job ended as "internal"
        outcome, detail = 'raised ' + type(e).__name__, repr(e)[:200]
    finally:
        app.money = was
    mod = SESS / 'mod' / SLOT_FILE / INNER
    sfo = SESS / 'mod' / SLOT_FILE / 'sce_sys' / 'param.sfo'
    base = app._swap_file(SESS, OWNER, SLOT_FILE)
    enc = CALLS['encrypt'][-1] if CALLS['encrypt'] else {'files': {}, 'account': None}
    return {'outcome': outcome, 'detail': detail, 'stage': app.JOB['stage'], 'mod': mod.read_bytes() if mod.is_file() else None,
            'zip': enc['files'].get(SLOT_FILE + '/' + INNER), 'account': enc['account'], 'encrypts': len(CALLS['encrypt']),
            'imports': [list(x) for x in CALLS['import']], 'base': base.read_bytes() if base.is_file() else None,
            'sfo': app.sfo_fields(sfo) if sfo.is_file() else {}, 'slot': dict(app.STATE['slots'][0]),
            'ready': app.STATE['readyToUpload'], 'log': [x['m'] for x in app.JOB['log']]}


def stamped(r, want):
    """0.6.0 Trial (engine money.stamp_saved): the slot's game file and the ZIP's are `want` with the save's own saved-at
    time set to the edit time (the slot's editedAt); the swap base stays `want`. Without editedAt (0.3.1): `want`."""
    t = r['slot'].get('editedAt')
    return money.stamp_saved(want, t)[0] if t else want


def imported(r, want):
    """The slot's game file and the ZIP's are `want` (with the 0.6.0 saved-at stamp), the swap base is `want`; encrypted
    for the slot's account, imported once."""
    w = stamped(r, want)
    return (r['outcome'] == 'done' and r['mod'] == w and r['zip'] == w and r['base'] == want and r['encrypts'] == 1
            and r['account'] == ACCOUNT.hex() and r['ready'] and r['slot'].get('modified') and r['slot'].get('base')
            and r['imports'] == [['poc.dt_local_saves', 'import', str(SESS / 'lib'), '1', SLOT_FILE, str(SESS / 'enc' / SLOT_FILE)]])


def nothing_imported(r):
    return (r['mod'] is None and r['zip'] is None and r['base'] is None and not r['encrypts'] and not r['imports']
            and not r['ready'] and not r['slot'].get('modified') and not r['slot'].get('base') and r['stage'] == 'patching')


def old_function(name):
    """A function of 0.3.1's app.py (the backup), run with this app module's globals: the same stand-ins and folders."""
    src = OLD_APP.read_text('utf-8')
    node = next(n for n in ast.parse(src).body if isinstance(n, ast.FunctionDef) and n.name == name)
    ns = {}
    exec(compile(ast.Module(body=[node], type_ignores=[]), str(OLD_APP), 'exec'), app.__dict__, ns)
    return ns[name]


def defs(src):
    return {n.name: ast.get_source_segment(src, n) for n in ast.parse(src).body if isinstance(n, (ast.FunctionDef, ast.ClassDef))}


# ---------------- the Save Swap sources on this PC (only read) ----------------
def real_sources():
    """{sha256: {kinds, name, path, size, follows}} of every distinct source swap_sources would list from these folders,
    and the (size, time) of every file read, to check afterwards that none was written."""
    found, stats = {}, {}

    def take(kind, f):
        try:
            st = f.stat()
            if not f.is_file() or st.st_size < 1024:
                return
            with open(f, 'rb') as fh:
                if fh.read(4) != b'JSAV':
                    return
            b = f.read_bytes()
        except OSError:
            return
        stats[str(f)] = (st.st_size, st.st_mtime_ns)
        h = hashlib.sha256(b).hexdigest()
        if h not in found:
            try:
                ok = follows(b)
            except Exception:                       # a table that does not fit the file: not as the game writes it
                ok = False
            found[h] = {'kinds': set(), 'name': f.name, 'path': f, 'size': len(b), 'follows': ok}
        found[h]['kinds'].add(kind)

    def folder(kind, d):
        for f in list(d.glob('memory.dat')) + sorted(d.glob('SARC*')):
            take(kind, f)

    for k, data in enumerate(DATAS_REAL):
        for sess in sorted(data.glob('consoles/*/sessions/*')):
            for d in sorted((sess / 'dec').glob('*')) if (sess / 'dec').is_dir() else []:
                folder('data%d sessions' % (k + 1), d)
        lib = data / 'swaplib'
        for top in sorted(lib.glob('*')) if lib.is_dir() else []:
            try:
                json.loads((top / 'source.json').read_text('utf-8')).get('label')
            except (OSError, ValueError, AttributeError):
                continue                            # swap_sources leaves such a folder out too
            for d in sorted(top.glob('*')):
                folder('data%d swap library' % (k + 1), d)
    for top in sorted(DOCS_REAL.glob('*')) if DOCS_REAL.is_dir() else []:
        for d in sorted(top.glob('*')):
            folder('Documents', d)
    return found, stats


# ================= C: the code =================
def t_code():
    new_src = (HERE / 'app.py').read_text('utf-8')
    if not OLD_APP.is_file():
        skip('C1', 'no 0.3.1 backup at backups\\before-0.3.2\\engine\\app.py')
    else:
        old, new = defs(OLD_APP.read_text('utf-8')), defs(new_src)
        same = ['_import_slot', 'job_swap_folder', 'swap_sources', '_patch_one', '_use_base', '_swap_file', 'job_patch',
                'job_restore', '_find_saves', '_unzip']
        # 0.3.2 review: job_restore gains one line, restore_by_content(sess) (engine\test_paid_by_content.py C1 and V)
        new = dict(new, job_restore='\n'.join(x for x in new.get('job_restore', '').splitlines()
                                              if not x.strip().startswith('restore_by_content(sess)')))
        # 0.6.4 (the owner: "the engine tests that fail now ... how to fix it?"): pinned to the last published editor, line for
        # line (engine\test_pins.py: 0.6.3, plus this update's own lines); every update since this round changed some of these
        # definitions on purpose, each with its own tests, so the old base could never pass again
        import test_pins
        diff = test_pins.drift('app.py', same) + [k for k in same if not old.get(k)]
        check(not diff, 'C1 %s: as in %s, line for line (but for this update\'s pinned lines)' % (', '.join(same), test_pins.BASE_NAME), diff)
        check('_repad' not in old and old.get('job_swap') != new.get('job_swap'), 'C1 0.3.1 had no _repad; job_swap changed')
        o, n = old['swap_info'].splitlines(), new['swap_info'].splitlines()
        moved = [(a, b) for a, b in zip(o, n) if a != b]
        check(len(o) == len(n) and len(moved) == 1 and moved[0][0].strip() == 'except (OSError, ValueError, struct.error, money.SaveError):'
              and moved[0][1].split('#')[0].strip() == 'except (OSError, ValueError, IndexError, struct.error, money.SaveError):',
              'C1 swap_info: only its outer except also catches IndexError', moved)
    tree = ast.parse(new_src)
    js = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == 'job_swap')
    rp = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == '_repad')
    calls = [x for x in ast.walk(js) if isinstance(x, ast.Call)]
    rep = [x for x in ast.walk(js) if isinstance(x, ast.Assign) and isinstance(x.value, ast.Call) and getattr(x.value.func, 'id', None) == '_repad']
    imp = [x for x in calls if getattr(x.func, 'id', None) == '_import_slot']
    name = rep[0].targets[0].elts[0].id if rep and isinstance(rep[0].targets[0], ast.Tuple) else None
    wb = [x for x in calls if getattr(x.func, 'attr', None) == 'write_bytes']
    check(len(rep) == 1 and len(imp) == 1 and rep[0].lineno < imp[0].lineno and getattr(imp[0].args[1], 'id', None) == name
          and len(wb) == 1 and getattr(wb[0].args[0], 'id', None) == name,
          'C2 job_swap re-pads before _import_slot, imports the re-padded bytes and keeps them as the swap base', name)
    used = {x.attr for x in ast.walk(rp) if isinstance(x, ast.Attribute) and getattr(x.value, 'id', None) == 'money'}
    check({'_load', '_rebuild'} <= used <= {'_load', '_rebuild', '_padding'}, 'C3 _repad uses money._load and money._rebuild only (and _padding)', used)


# ================= R: the Save Swap sources on this PC =================
def t_real(found, old_swap):
    print('  %d distinct Save Swap sources on this PC' % len(found), flush=True)
    if not found:
        skip('R', 'no Save Swap source on this PC')
        return
    kinds = collections.Counter('+'.join(sorted(s['kinds'])) for s in found.values())
    print('  where: %s' % '; '.join('%s: %d' % kv for kv in sorted(kinds.items())), flush=True)
    same = padded = refused = 0
    for n, (h, s) in enumerate(sorted(found.items(), key=lambda kv: (sorted(kv[1]['kinds']), kv[0]))):
        b = s['path'].read_bytes()
        lab = 'source %d (%s, %s)' % (n + 1, '+'.join(sorted(s['kinds'])), s['name'][:4] if s['name'].startswith('SARC') else s['name'])
        entry = place(b, n + 1, name=s['name'], subtitle='Source %d' % (n + 1), where='docs' if n % 2 else 'swaplib')
        if not check(entry is not None, 'R %s: listed by swap_sources' % lab):
            unplace()
            continue
        r = swap(entry)
        want = game_file(b)
        if r['outcome'] != 'done':
            refused += 1
        ok = check(imported(r, want) and follows(r['mod']), 'R %s: in as its JSON byte for byte, then the game\'s zero bytes: %s -> %s'
                   % (lab, describe(b), describe(r['mod']) if r['mod'] else r['outcome']), (r['outcome'], r['detail']))
        check(r['sfo'].get('SUBTITLE') == 'Source %d' % (n + 1) and r['sfo'].get('SAVEDATA_LIST_PARAM') == bytes([(n + 1) & 0xff, 0, 0, 0x30])
              and r['slot'].get('swappedFrom', {}).get('subtitle') == 'Source %d' % (n + 1),
              'R %s: the Load menu name and entry of the save swapped in, as before' % lab)
        if follows(b):
            same += 1
            check(r['mod'] == stamped(r, b) and r['base'] == b and not any('end of the save set' in x for x in r['log']),
                  'R %s: already as the game writes it: in byte for byte (but for the 0.6.0 saved-at stamp), no re-pad line' % lab)
        else:
            padded += 1
            line = [x for x in r['log'] if 'end of the save set as the game writes it' in x]
            print('  re-padded: %s: %s -> %s' % (lab, describe(b), describe(want)), flush=True)
            # 2026-12-10: a slot's rows are the editor's scan (app.scan_save: money.scan's rows and the exploration pack's,
            # which only that scan asks for); the other rows are still money.scan's own, row for row
            src_rows = app.scan_save(b, app.money_policy())['items']
            check(ok and r['slot']['items'] == src_rows
                  and [i for i in src_rows if i['kind'] not in money.EXPLORE_KINDS] == money.scan(b)['items'] and len(line) == 1
                  and line[0].endswith('%d zero bytes after its JSON (it had %d bytes there)' % (len(want) - json_end(b), len(b) - json_end(b))),
                  'R %s: the same items as the source; one Show details line for the re-pad' % lab, line)
            if old_swap:
                o = swap(entry, old_swap)
                check(o['outcome'] == 'done' and o['mod'] == b and not follows(o['mod']),
                      'R control %s: 0.3.1 put it in as it was (%s)' % (lab, describe(o['mod']) if o['mod'] else o['outcome']))
        unplace()
    print('  %d swapped: %d already as the game writes them, in byte for byte; %d re-padded; %d refused (%.0f s)'
          % (len(found), same, padded, refused, time.monotonic() - T0), flush=True)
    check(refused == 0, 'R no source on this PC is refused')


# ================= S: made-up padding =================
def amount_item(info):
    """A one-row money amount (wallet cash, else ammo, else another amount): money._set can write it longer."""
    for kind in ('cash', 'ammo', 'other'):
        for i in info['items']:
            if 'src' not in i and i['kind'] == kind:
                return i
    return None


def residues(b):
    """{E % 16: file}: b with one money amount written 0..15 digits longer (money._set, as money.patch writes amounts),
    each rebuilt by money._rebuild, so with the game's padding."""
    it = amount_item(money.scan(b))
    if not it:
        return {}
    ents, secs, gaps, head, tail = money._load(b)
    i, digits, out = money._sec(ents, money.SEC_INV), len(str(it['value'])), {}
    for g in range(16):
        v = next(x for x in (int(d * (digits + g)) for d in '8796') if x != it['value'])
        s = list(secs)
        s[i] = money._set(secs[i], money._qty_span(secs[i], it['inv']), it['idx'], it['value'], v)
        f = money._rebuild(head, [list(e) for e in ents], s, gaps, tail)
        out[json_end(f) % 16] = f
    return out


def variants(good):
    """(label, bytes): good's JSON with other bytes after it."""
    e = json_end(good)
    out = [('%d zero bytes' % k, good[:e] + bytes(k)) for k in range(41)]
    out += [('padded back to an older length (2967 zero bytes)', good[:e] + bytes(2967)),
            ('2 zero bytes, then 0xff up to 16', good[:e] + b'\0\0' + b'\xff' * 14),
            ('20 spaces', good[:e] + b' ' * 20),
            ('zero bytes with a 0x01 among them', good[:e] + bytes(7) + b'\x01' + bytes(8)),
            ('CR LF', good[:e] + b'\r\n')]
    return out


def t_synthetic(base, old_swap):
    files = residues(base)
    if not check(len(files) == 16 and all(follows(f) for f in files.values()), 'S 16 game files, one per value of E %% 16 (%d)' % len(files)):
        return
    runs = wrong = 0
    for a in range(16):
        good = files[a]
        e = json_end(good)
        bad = []
        for lab, v in variants(good):
            runs += 1
            try:
                out, had, now = app._repad(v)
            except Exception as x:
                bad.append('%s: %r' % (lab, x))
                continue
            if out != good or had != len(v) - e or now != len(good) - e:
                bad.append('%s: %s' % (lab, describe(out)))
        wrong += len(bad)
        check(not bad, 'S E %% 16 = %2d (%d zero bytes by the rule): every made-up end becomes the game\'s file' % (a, len(good) - e), bad[:4])
    print('  _repad: %d made-up ends on 16 game files, %d not the game\'s file (%.0f s)' % (runs, wrong, time.monotonic() - T0), flush=True)
    # a sample through job_swap, and 0.3.1's job_swap on the same files
    n = 0
    for a in (0, 1, 14, 15):
        good = files[a]
        e = json_end(good)
        for lab, v in (('0 zero bytes', good[:e]), ('1 zero byte', good[:e] + b'\0'), ('2967 zero bytes', good[:e] + bytes(2967)),
                       ('0xff after the JSON', good[:e] + b'\0\0' + b'\xff' * 14)):
            n += 1
            entry = place(v, 500 + n, subtitle='Made-up %d' % n, where='docs' if n % 2 else 'swaplib')
            r = swap(entry)
            check(imported(r, good) and follows(r['mod']), 'S job_swap, E %% 16 = %d, %s: the game\'s file goes in (%s)'
                  % (a, lab, describe(r['mod']) if r['mod'] else r['outcome']), (r['outcome'], r['detail']))
            if old_swap:
                o = swap(entry, old_swap)
                check(o['outcome'] == 'done' and o['mod'] == v, 'S control E %% 16 = %d, %s: 0.3.1 put it in as it was' % (a, lab))
            unplace()


# ================= U: sources that do not read =================
def table(b):
    n = sum(struct.unpack_from('<II', b, 8))
    return [list(struct.unpack_from('<IIIII', b, 16 + 20 * i)) for i in range(n)]


def broken(good):
    """(name, bytes, code 0.3.2 gives, what its detail names): made-up damaged copies of a game save."""
    ents = table(good)
    e = json_end(good)
    out = []
    v = bytearray(good); struct.pack_into('<II', v, 8, 0x0fffffff, 0)
    out.append(('a section table longer than the file', bytes(v), 'save_unreadable', '(error: unpack_from'))
    v = bytearray(good); struct.pack_into('<II', v, 8, 0, 0)
    out.append(('no sections at all', bytes(v), 'save_unreadable', '(IndexError:'))
    inv = next(i for i, x in enumerate(ents) if x[0] == money.SEC_INV)
    v = bytearray(good); v[ents[inv][3]] = ord('#')
    out.append(('the inventory section is not JSON', bytes(v), 'save_unreadable', '(JSONDecodeError:'))
    unread = None
    for i, x in enumerate(ents):                    # a section money.scan does not need: only the re-pad notices its damage
        v = bytearray(good); v[x[3]] = ord('#')
        try:
            money.scan(bytes(v))
            unread = i
            break
        except Exception:
            continue
    if unread is not None:
        v = bytearray(good); v[ents[unread][3]] = ord('#')
        out.append(('a section money.scan does not need is not JSON', bytes(v), 'save_unreadable', '(JSONDecodeError:'))
        v = bytearray(good); v[ents[unread][3]] = 0xff
        out.append(('a section money.scan does not need is not UTF-8', bytes(v), 'save_unreadable', '(UnicodeDecodeError:'))
    else:
        skip('U a section money.scan does not need', 'money.scan notices damage in every section of this save')
    # money's own error since item tail-check: money._load refuses a save without ']\r\n}' right after its last section;
    # since the 0.3.2 review job_swap reports money's own errors as save_unreadable too, naming them in the detail
    out.append(('cut after the last section (no ]\\r\\n})', good[:e - 4], 'save_unreadable', '(SaveError: layout_changed)'))
    out.append(('cut inside the closing ]\\r\\n}', good[:e - 2], 'save_unreadable', '(SaveError: layout_changed)'))
    j = len(ents) // 2
    v = bytearray(good)
    v[16 + 20 * j:16 + 20 * (j + 2)] = good[16 + 20 * (j + 1):16 + 20 * (j + 2)] + good[16 + 20 * j:16 + 20 * (j + 1)]
    out.append(('two sections listed out of file order', bytes(v), 'save_unreadable', '(ValueError: its sections are not one after another)'))
    v = bytearray(good); struct.pack_into('<I', v, 16 + 20 * inv, 0x12345678)
    out.append(('no inventory section (money\'s own error)', bytes(v), 'save_unreadable', '(SaveError: layout_changed)'))
    return out


def t_unreadable(base, old_swap):
    for k, (lab, v, want, why) in enumerate(broken(base)):
        try:
            money.scan(v)
            scans = True
        except Exception:
            scans = False
        try:
            entry, err = place(v, 700 + k, subtitle='Broken %d' % k, where='docs' if k % 2 else 'swaplib'), ''
        except Exception as x:                      # 0.3.1's swap_info let money._load's IndexError through
            entry, err = None, repr(x)[:200]
        if not check(entry is not None, 'U %s: listed by swap_sources (the Save Swap list still reads)' % lab, err):
            unplace()
            continue
        r = swap(entry)
        good_detail = r['detail'].startswith(UNREADABLE) and why in r['detail'] if want == 'save_unreadable' else r['detail'] == ''
        check(r['outcome'] == want and good_detail and nothing_imported(r), 'U %s: refused as %s %s, nothing imported, the slot as it was'
              % (lab, want, why or '(money\'s own error, no detail)'), (r['outcome'], r['detail'][:200]))
        if old_swap:
            o = swap(entry, old_swap)
            try:                                    # what 0.3.1's money.scan made of it decides what 0.3.1's job_swap did
                OLD_MONEY.scan(v)
                old_scan = 'reads'
            except OLD_MONEY.SaveError as x:
                old_scan = 'save_' + str(x)
            except Exception:
                old_scan = 'fails'
            if old_scan.startswith('save_'):
                check(o['outcome'] == old_scan, 'U control %s: 0.3.1 refused it as %s (money\'s own error; the page then said '
                      '"Download again")' % (lab, old_scan), o['outcome'])
            elif old_scan == 'reads':
                check(o['outcome'] == 'done' and o['mod'] == v, 'U control %s: 0.3.1 imported it as it was' % lab, o['outcome'])
            else:
                check(o['outcome'].startswith('raised') and not o['encrypts'],
                      'U control %s: 0.3.1 stopped with an internal error (%s)' % (lab, o['outcome']), o['outcome'])
        print('  %-55s 0.3.2: %s; money.scan %s%s' % (lab, r['outcome'], 'reads it' if scans else 'fails',
                                                     ('; 0.3.1: ' + o['outcome']) if old_swap else ''), flush=True)
        unplace()


# ================= E: edges =================
def t_edges(own, other, old_swap):
    e_own, e_other = json_end(own), json_end(other)
    # E1 the slot's own save, same name: nothing to do, as before
    entry = place(own, 900, subtitle='Target slot')
    r = swap(entry)
    check(r['outcome'] == 'no_change' and nothing_imported(r), 'E1 the slot\'s own save: no_change, as in 0.3.1', r['outcome'])
    unplace()
    # E2 the slot's own JSON with 1 zero byte: the same game once re-padded
    bad = own[:e_own] + b'\0'
    entry = place(bad, 901, subtitle='Target slot')
    r = swap(entry)
    check(r['outcome'] == 'no_change' and nothing_imported(r), 'E2 the slot\'s own JSON with 1 zero byte: no_change (the same game)', r['outcome'])
    if old_swap:
        o = swap(entry, old_swap)
        check(o['outcome'] == 'done' and o['mod'] == bad, 'E2 control: 0.3.1 imported it, with 1 zero byte', o['outcome'])
    unplace()
    # E3 a swap base 0.3.1 wrote with 0 zero bytes, the same source swapped again: now it goes in as the game writes it
    if old_swap:
        bad = other[:e_other]
        entry = place(bad, 902, subtitle='Source 902')
        o = swap(entry, old_swap)
        check(o['outcome'] == 'done' and o['base'] == bad, 'E3 0.3.1 swapped it in with 0 zero bytes (its swap base too)')
        o2 = swap(entry, old_swap, fresh=False)
        check(o2['outcome'] == 'no_change', 'E3 control: 0.3.1 again: no_change, so its padding stayed', o2['outcome'])
        r = swap(entry, fresh=False)
        check(imported(r, game_file(other)) and follows(r['base']), 'E3 0.3.2 on that slot: goes in again as the game writes it (%s)'
              % (describe(r['base']) if r['base'] else r['outcome']), (r['outcome'], r['detail']))
        # E4 an edit after the swap starts from the swap base and is written as the game writes it, as before
        slot = app.STATE['slots'][0]
        it = next((i for i in slot['items'] if 'src' not in i and i['kind'] in ('cash', 'ammo')), None)
        if it is None:
            skip('E4', 'no wallet cash or ammo in that save')
        else:
            nv = it['value'] + 1 if it['value'] < it.get('max', it['value'] + 1) else it['value'] - 1
            CALLS['encrypt'].clear()
            CALLS['import'].clear()
            try:
                app.job_patch(SLOT_FILE, [{'inv': it['inv'], 'idx': it['idx'], 'value': it['value'], 'newValue': nv}])
                end = 'done'
            except app.Fail as x:
                end = x.code
            mod = (SESS / 'mod' / SLOT_FILE / INNER).read_bytes()
            got = [i['value'] for i in money.scan(mod)['items'] if money.same_item(i, it)]
            check(end == 'done' and follows(mod) and got == [nv] and slot['changes'][0]['kind'] == 'swap',
                  'E4 an edit after the swap: from the swap base, written as the game writes it (%s)' % describe(mod), (end, got))
        unplace()
    else:
        skip('E3-E4', 'no 0.3.1 backup')
    # E5 /api/swap through app.H, as the page sends it
    from http.server import ThreadingHTTPServer
    import http.client
    srv = ThreadingHTTPServer(('127.0.0.1', 0), app.H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()

    def post(entry):
        reset()
        h = http.client.HTTPConnection('127.0.0.1', srv.server_address[1], timeout=30)
        h.request('POST', '/api/swap', body=json.dumps({'source': entry['id'], 'slot': SLOT_FILE}), headers={'Content-Type': 'application/json'})
        resp = h.getresponse()
        status, body = resp.status, json.loads(resp.read() or b'{}')
        h.close()
        end = time.time() + 60
        while app.JOB['status'] == 'running' and time.time() < end:
            time.sleep(0.05)
        return status, body

    try:
        bad = other[:e_other] + bytes(2967)
        entry = place(bad, 903, subtitle='Source 903')
        status, body = post(entry)
        mod = SESS / 'mod' / SLOT_FILE / INNER
        check(status == 200 and app.JOB['kind'] == 'patch' and app.JOB['status'] == 'done' and mod.is_file()
              and mod.read_bytes() == stamped({'slot': app.STATE['slots'][0]}, game_file(other))
              and any('end of the save set as the game writes it' in x['m'] for x in app.JOB['log']),
              'E5 /api/swap: the job (kind patch) puts in the game\'s file and says so in Show details', (status, body, app.JOB['status'], app.JOB['error']))
        unplace()
        v = bytearray(other)
        v[json_end(other) - 4:] = b'\0' * (len(other) - json_end(other) + 4)
        entry = place(bytes(v), 904, subtitle='Source 904')
        status, body = post(entry)
        err = app.JOB['error'] or {}
        check(status == 200 and app.JOB['status'] == 'error' and err.get('code') == 'save_unreadable'
              and err.get('detail', '').startswith(UNREADABLE) and '(SaveError: layout_changed)' in err.get('detail', '')
              and any(x['m'].startswith('FAIL save_unreadable') for x in app.JOB['log']) and not (SESS / 'mod').exists(),
              'E5 /api/swap with a save whose closing ]\\r\\n} is zero bytes: the job ends as save_unreadable naming SaveError: '
              'layout_changed (money\'s own error since item tail-check; save_unreadable since the 0.3.2 review), nothing imported',
              (status, app.JOB['status'], err))
        unplace()
        ents = table(other)                                  # save_unreadable through app.H: the inventory section is not JSON
        v = bytearray(other)
        v[ents[next(i for i, x in enumerate(ents) if x[0] == money.SEC_INV)][3]] = ord('#')
        entry = place(bytes(v), 905, subtitle='Source 905')
        status, body = post(entry)
        err = app.JOB['error'] or {}
        check(status == 200 and app.JOB['status'] == 'error' and err.get('code') == 'save_unreadable' and err.get('detail', '').startswith(UNREADABLE)
              and any(x['m'].startswith('FAIL save_unreadable') for x in app.JOB['log']) and not (SESS / 'mod').exists(),
              'E5 /api/swap with a save whose inventory section is not JSON: the job ends as save_unreadable with its detail, nothing imported',
              (status, app.JOB['status'], err))
        unplace()
    finally:
        srv.shutdown()
        srv.server_close()


# ================= main =================
def main():
    print('C code', flush=True)
    try:
        t_code()
    except Exception:
        check(False, 'C raised', traceback.format_exc()[-1500:])
    found, stats = real_sources()
    game = sorted((s for s in found.values() if s['follows']), key=lambda s: (s['size'], str(s['path'])))
    if len(game) < 2:
        skip('R S U E', 'fewer than two saves on this PC that end as the game writes them')
        return stats
    own = game[0]['path'].read_bytes()
    # the next smallest that has a one-row amount to write longer (2026-12-09: a new PS5 download with no wallet cash row
    # became the second smallest, so t_synthetic had nothing to write; every check stays, only the sample is picked)
    other = next((b for b in (g['path'].read_bytes() for g in game[1:]) if amount_item(money.scan(b))), game[1]['path'].read_bytes())
    setup_target(own)
    old_swap = old_function('job_swap') if OLD_APP.is_file() and OLD_MONEY is not None else None
    if old_swap is None:
        skip('controls', 'no 0.3.1 backup (app.py and money.py)')
    for name, fn in (('R the Save Swap sources on this PC', lambda: t_real(found, old_swap)),
                     ('S made-up padding', lambda: t_synthetic(other, old_swap)),
                     ('U sources that do not read', lambda: t_unreadable(other, old_swap)),
                     ('E edges', lambda: t_edges(own, other, old_swap))):
        print(name, flush=True)
        t1 = time.monotonic()
        try:
            fn()
        except Exception:
            check(False, '%s raised' % name, traceback.format_exc()[-1500:])
        finally:
            unplace()
        print('  (%.1f s)' % (time.monotonic() - t1), flush=True)
    return stats


if __name__ == '__main__':
    stats = {}
    try:
        stats = main()
    finally:
        changed = 0
        for p, st in (stats or {}).items():
            try:
                s = os.stat(p)
                changed += (s.st_size, s.st_mtime_ns) != st
            except OSError:
                changed += 1
        if stats:
            check(not changed, 'the %d save files read on this PC are as they were (size and time)' % len(stats), changed)
        if KEEP:
            print('kept: %s' % TMP)
        else:
            shutil.rmtree(TMP, ignore_errors=True)
    print('%d/%d passed, %d skipped (%.0f s)' % (len(PASSED), len(PASSED) + len(FAILED), len(SKIPPED), time.monotonic() - T0))
    sys.exit(1 if FAILED else 0)
