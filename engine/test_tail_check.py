# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
r"""Offline test of the JSAV tail check (0.3.2, item tail-check). A save's JSON document ends with ']\r\n}' right after its
last section; money._load now refuses a save whose 4 bytes there are anything else (money.SaveError('layout_changed')).
In 0.3.1 such a save (cut short, or damaged at its end) loaded, and an edit wrote it out as a file the game cannot read:
money._rebuild puts back the bytes it found there, then the game's zero bytes.

  python -I engine/test_tail_check.py [<more folders with saves> ...] [--keep]

  C  code: money.py is 0.3.1's (backups\before-0.3.2\engine\money.py) line for line but for _load's check and its TAIL;
     the app.py functions the A controls run with 0.3.1's money are 0.3.1's
  P  census: every JSAV save on this PC in the editor's folders (its data folder, Documents\GTA VI Saves, the project's
     data folder, the old AppData data folders; ZIP members too; only read) and in the folders given: its JSON ends with
     ']\r\n}', it loads with the new _load (the same parts as 0.3.1's _load) and money.scan reads it as 0.3.1's did
  T  truncation: game saves on this PC (one per value of E % 16) cut at every length near the end of the JSON and around
     every section, and at a sample of other lengths: from the end of the section table to the end of the JSON refused
     as layout_changed (before that, refused as 0.3.1 refused it); with only zero bytes missing, loaded and written as
     the game's own file; money.patch never writes a cut save out. Control: 0.3.1's money.patch wrote the saves cut
     inside ']\r\n}' (or right before it) out as files whose JSON document does not read
  D  the end damaged, nothing cut: every other value of each of the 4 bytes, the tail as zero or 0xff bytes, ']\n}',
     ']}', a space before the tail: all refused; other bytes after a good tail still become the game's zero bytes.
     Control: 0.3.1 loaded every one of them
  A  app.py (not changed by this item) with a cut save: read_slot shows it locked (nothing to edit); for a slot whose
     file is cut, job_patch and /api/patch end as save_layout_changed with nothing imported, /api/wardrobe_list answers
     409 save_layout_changed; a cut Save Swap source is listed, then refused, nothing imported (save_unreadable naming
     SaveError: layout_changed since the 0.3.2 review; save_layout_changed before, whose page text says "Download again");
     job_swap_folder skips a cut decrypted save; unlock_slots (a GarlicSaves stand-in) tries a cut save 3 times, as one
     that stays locked, then shows it locked, and takes a good copy from a later job. Controls: 0.3.1's money (and its
     job_swap) made the cut save editable, edited, swapped in and kept it, as a file whose JSON document does not read

No PS5, no LAN, no GarlicSaves: encrypt, the transfer-library import and GarlicSaves' unlock are stand-ins, and the data
folder, the swap library and Documents are temp folders; HTTP only on 127.0.0.1, on a port the system picks. The saves on
this PC are only read (their size and time are checked again at the end); a file named config.json (the editor's settings,
with its GarlicSaves key) is never opened, not even for its first bytes. Printed: counts, sizes and E % 16 only (E: just
past the JSON's closing '}'), never a user, a path or a save's name. Not part of the build (build_editor.ps1 leaves
engine/test_*.py out of its snapshot).
"""
import ast, collections, difflib, hashlib, importlib.util, json, os, random, shutil, struct, sys, tempfile, threading, time
import traceback, zipfile
from pathlib import Path

sys.dont_write_bytecode = True                      # nothing is written beside the sources or into backups
sys.stdout.reconfigure(errors='replace')
HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
BACKUP = ROOT / 'backups' / 'before-0.3.2' / 'engine'
OLD_MONEY_PY, OLD_APP = BACKUP / 'money.py', BACKUP / 'app.py'          # 0.3.1, as installed and published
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

ARGS = sys.argv[1:]
KEEP = '--keep' in ARGS
LOCAL = Path(os.environ.get('LOCALAPPDATA') or Path.home() / 'AppData' / 'Local')
FOLDERS = [('editor data folder', Path.home() / 'GTA6SaveEditor'), ('Documents', app.documents_dir() / 'GTA VI Saves'),
           ('project data folder', ROOT / 'data'), ('old AppData data folder', LOCAL / 'GTA6SaveEditor')]
FOLDERS += [('old AppData data folder', p) for p in sorted(LOCAL.glob('Packages/*/LocalCache/Local/GTA6SaveEditor'))]
FOLDERS += [('folder given', Path(a)) for a in ARGS if a != '--keep']
SKIP_DIRS = {'build_out', 'node_modules', '.git', '__pycache__'}
# 0.3.2 merge review: never opened, not even for its first 4 bytes: the editor's settings, whose workerKey is that PC's own
# GarlicSaves key (a JSAV save or a ZIP is never named so, so no save is left out)
UNOPENED = {'config.json'}

TMP = Path(tempfile.mkdtemp(prefix='gse-tail-check-'))
os.environ['GSE_DOCUMENTS'] = str(TMP / 'docs')                          # app.documents_dir(): a temp folder from here on
app.DATA = TMP / 'data'                                                  # never the editor's real data folder
app.DATA.mkdir(parents=True)
app.SWAP_LIB = app.DATA / 'swaplib'
app.UNLOCKED = app.DATA / 'cache' / 'unlocked'
app.HISTORY_FILE = app.DATA / 'history.jsonl'
app.OUTFIT_NAMES = app.DATA / 'outfit_names.json'
app.AXO_TOKEN = ''
app.G.server = 'http://127.0.0.1:9'                                      # nothing here may reach GarlicSaves
app.CLEANUP_SCOPE = lambda proc: False

TAIL = b']\r\n}'
HOST, OWNER, SLOT_FILE, INNER = 'A1B2C3D4E5F6', 'abcdef01', 'sdimg_SAVEDATASARC0001', 'SARC0001'
ACCOUNT = bytes.fromhex('0102030405060708')                              # made up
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


def load_old_money():
    """0.3.1's money.py (the backup) as a module of its own, with this tree's unlock catalog (the backup folder has none)."""
    spec = importlib.util.spec_from_file_location('money_031', OLD_MONEY_PY)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    m._UNLOCKS.update(money.unlocks())
    # 0.6.0 Trial: _import_slot stamps the save's own saved-at time (money.stamp_saved); 0.3.1 had no stamp, its saves kept
    # their time: the 0.3.1 controls run as 0.3.1 did
    m.stamp_saved = lambda b, when: (b, None)
    return m


OLD = load_old_money() if OLD_MONEY_PY.is_file() else None
import test_pins
REL_MONEY_PY = test_pins.BASE / 'money.py'


def load_rel_money():
    """0.6.4: the last published money.py (engine\\test_pins.py BASE) as a module of its own: P checks that money.scan
    reads every save on this PC as it did there."""
    m = importlib.util.module_from_spec(importlib.util.spec_from_loader('money_rel', loader=None))
    m.__file__ = str(HERE / 'money.py')         # its data (unlock catalog, neon) from this tree, as money.py finds it
    exec(compile(REL_MONEY_PY.read_text('utf-8'), str(REL_MONEY_PY), 'exec'), m.__dict__)
    return m


REL = load_rel_money() if REL_MONEY_PY.is_file() else None
# 0.6.5 changed two rows of money.scan on purpose, each with its own tests: 'tracker' (the Remove car trackers fix: its
# name, value and the cars it takes the tracker out of; test_tracker_*) and 'variants' (owned clothes hidden at state 0
# too: its name and 'clothes'; test_neon_variants). Only these fields of these rows may differ from BASE's scan; every
# other row and field, the order and the other keys stay BASE's. Empty this with test_pins.BASE's next move.
# 0.8.7 (2026-12-10) changed one more on purpose: 'wardrobe' ("All clothing"), its 'max' only. money.STORY_GARMENTS is now
# Save Garage 1.52.0's list (238 ids; engine/test_story_clothes.py): the Mud Club merch stall's clothes are story pieces,
# so a piece of them that a character does not own is no longer counted. 'max' may only go down, by no more than the
# catalog pieces of that character that are story pieces now and were not in BASE (wardrobe_max_ok).
# 0.8.7 (2026-12-10, the owner: "the wynants cars need also to be excluded") changed 'collect' ("All collectibles") too:
# Wyman's five cars are never added and the 146 scan keys only with the scan gate open (money._coll_guard). A row with
# some left to the game has 'held' (how many: 1..151), 'heldScans' (the scan keys among them: 0..146; the others, 0..5,
# are Wyman's cars) and 'waiting', and its 'max' is BASE's less exactly 'held' (collect_max_ok). A row with none held
# is BASE's row (no such keys). 0.8.9 leaves 15 wreck shells ('heldShells') and 8 hideout watches ('heldWatches') too.
# 1.2.4 leaves Kenton's 30 treasures and 4 Ocio pickups ('heldKenton', 1..34, only when some are held) until his missions are done.
# 1.2.5 (2026-12-15, a player: the Scooter Bros ride crashed the game with every parking spot full): Garage copies leave
# one spot free, so garageFree is BASE's less the story parking less exactly KEEP_FREE (never below 0). Pinned here, not read
# from money, so a change of money.KEEP_FREE fails this test.
KEEP_FREE = 1
# 1.2.5 (Save Garage 1.62.0): the Ocean Beach Garage (1d285cdb) is no garage of the game. Its free spots leave garageFree
# (ocean_free, pinned here), and the 'properties' row marks it (props_ok): notInGame, a 'get' that says so, 'wait' while it
# is not owned (so it is never offered), and 'max' less 1 when it is not owned. Every other garage is BASE's.
OCEAN = 0x1d285cdb
ROUND_SCAN = {'tracker': frozenset(('name', 'value', 'cars', 'fixable', 'carNames')), 'variants': frozenset(('name', 'clothes')),
              'wardrobe': frozenset(('max',)), 'properties': frozenset(('max', 'garages')), 'collect': frozenset(('max', 'held', 'heldScans', 'heldShells', 'heldWatches', 'heldKenton', 'waiting'))}


def collect_max_ok(x, y):
    """0.8.7: a 'collect' row that differs from BASE's (y): 'held' 1..174, max = BASE's max - held, and still at least
    its value; 'heldScans' 0..146, 'heldShells' 0..15, 'heldWatches' 0..8, with at most 5 others (Wyman's cars); 'waiting' a part of
    ['story', 'wyman'] in that order; BASE's row has none of these keys."""
    sh, wa, kn = x.get('heldShells'), x.get('heldWatches'), x.get('heldKenton', 0)
    held, hs, a, b, w = x.get('held'), x.get('heldScans'), x.get('max'), y.get('max'), x.get('waiting')
    if 'heldKenton' in x and not (type(kn) is int and 1 <= kn <= 34):         # 1.2.4: there only when some are held
        return False
    return type(held) is int and 1 <= held <= 174 + kn and type(a) is int and type(b) is int and b - a == held \
        and type(hs) is int and 0 <= hs <= 146 and type(sh) is int and 0 <= sh <= 15 and type(wa) is int \
        and 0 <= wa <= 8 and 0 <= held - hs - sh - wa - kn <= 5 \
        and a >= x.get('value', 0) and w in ([], ['story'], ['wyman'], ['story', 'wyman']) \
        and not {'held', 'heldScans', 'heldShells', 'heldWatches', 'heldKenton', 'waiting'} & set(y)


def wardrobe_new_story(nth):
    """How many of character nth's catalog wardrobe pieces are story pieces now and were not in BASE's list."""
    if REL is None:
        return 0
    return sum(1 for item, _ in money.unlocks()['wardrobe'].get(str(nth), [])
               if (item & 0xffffffff) in money.STORY_GARMENTS and (item & 0xffffffff) not in REL.STORY_GARMENTS)


WORN = {}       # 1.2.5: {nth: catalog pieces in the outfit character nth has on} of the save scan_same compares (worn_now)


def worn_now(b):
    """1.2.5 (Save Garage 1.58.0): All clothing leaves out the unowned clothing of the outfit a character has on. Read here
    on its own (sgx player._active_outfit_kits, not money.worn_kits): how many of the character's catalog pieces are in it,
    owned or not, the most the max may go down by for that."""
    from sgx import player as sgp
    out = {0: 0, 1: 0}
    try:
        e, secs = money._load(b)[:2]
        lt = secs[money._sec(e, money.LOOKS_SEC)]
    except Exception:
        return out
    for nth, who in ((0, 'lucia'), (1, 'jason')):
        try:
            kits = {h & 0xffffffff for h in (sgp._active_outfit_kits(lt, who) or (None, None, ()))[2] if h is not None}
        except Exception:
            kits = set()
        out[nth] = sum(1 for item, _ in money.unlocks()['wardrobe'].get(str(nth), []) if item & 0xffffffff in kits)
    return out


def wardrobe_max_ok(x, y):
    """0.8.7: a 'wardrobe' row's max is BASE's (y) less the newly story pieces the character does not own: never more
    than BASE's, never less than BASE's minus all of them. 1.2.5: less too, at most, the pieces of the worn outfit (WORN)."""
    a, b = x.get('max'), y.get('max')
    return type(a) is int and type(b) is int and 0 <= b - a <= wardrobe_new_story(x.get('inv')) + WORN.get(x.get('inv'), 0)


# 2026-12-11 (engine/bank.py, Trial: money that shops can spend; its own tests: engine/test_bank.py) changed the money rows
# on purpose. A 'bank' or 'savings' row is BASE's row with more fields; a bank that holds $0 has a row too ('empty'); BuckMe's
# pending money, which BASE listed with the unnamed money, and the cash under the safehouse bed, which BASE listed as more
# 'cash' rows (in some saves as unnamed money), have one row each. Every dollar BASE listed is still listed, in the same inventory, and nothing more is
# (money_same); every other row is compared as before.
MONEY_KINDS = ('bank', 'savings', 'cash', 'other', 'pending', 'stash')
MONEY_NEW = {'bank': frozenset(('safe', 'spend', 'stuck', 'tier', 'boxes', 'wrongBoxes', 'wrongLimit')), 'savings': frozenset(('safe', 'extraBoxes'))}
MONEY_ROW = frozenset(('inv', 'idx', 'type', 'kind', 'value', 'max', 'safe'))
MONEY_OWN = {'pending': MONEY_ROW | {'payment', 'waiting'}, 'stash': MONEY_ROW | {'count'}}


def money_row(x):
    return not x.get('src') and x.get('kind') in MONEY_KINDS


def money_same(new, old):
    """The money rows of money.scan (new) against BASE's (old): see MONEY_NEW."""
    ints = lambda x, *ks: all(type(x.get(k)) is int and x[k] >= 0 for k in ks)
    for n in {x['inv'] for x in new} | {y['inv'] for y in old}:
        a, b = ({k: [x for x in rows if x['inv'] == n and x['kind'] == k] for k in MONEY_KINDS} for rows in (new, old))
        for k, more in MONEY_NEW.items():
            if len(a[k]) > 1 or len(b[k]) > 1 or len(a[k]) < len(b[k]):
                return False
            for x in a[k]:
                if set(x) - {'empty'} != more | (MONEY_ROW - {'safe'}) or not ints(x, 'value', 'max', 'safe'):
                    return False
                if b[k] and ('empty' in x or {f: v for f, v in x.items() if f not in more} != b[k][0]):
                    return False
                if not b[k] and not (k == 'bank' and x.get('empty') is True and x['value'] == 0):
                    return False
        if a['bank'] and not (ints(a['bank'][0], 'spend', 'stuck', 'wrongBoxes', 'wrongLimit') and a['bank'][0]['spend'] + a['bank'][0]['stuck'] == a['bank'][0]['value']):
            return False
        left = {k: list(b[k]) for k in ('cash', 'other')}
        for k in left:
            for x in a[k]:                          # a row of the old kinds is BASE's, as it was
                if x not in left[k]:
                    return False
                left[k].remove(x)
        gone, got = left['cash'] + left['other'], 0
        for k, own in MONEY_OWN.items():
            if len(a[k]) > 1:
                return False
            for x in a[k]:
                if set(x) - {'empty'} != own or not ints(x, *(own - {'kind'})) or x['max'] < x['value'] or 'empty' in x and (x['empty'] is not True or x['value']):
                    return False
                if 'empty' not in x and not any((y['idx'], y['type']) == (x['idx'], x['type']) for y in gone if k == 'stash' or y['kind'] == 'other'):
                    return False                    # it stands where one of the rows gone stood
                got += x['value']
        if got != sum(y['value'] for y in gone) or (left['cash'] and not any('empty' not in x for x in a['stash'])) \
                or len(gone) > sum(x.get('count', 1) for k in MONEY_OWN for x in a[k] if 'empty' not in x):
            return False                            # the rows gone from there are the new rows' money, all of it
    return True


def tracker_row_new(x):
    """0.6.5: the 'tracker' row also comes for a save whose cars have a tracker while the unlock is not reachable yet
    (before Randy is met: BASE gave no row then); only such a row may be new."""
    return x.get('src') == x.get('kind') == 'tracker' and (x.get('cars') or 0) > 0 \
        and x.get('state') not in ('available', 'unlocked', 'done')


GARAGEMOVE_KEYS = frozenset(('src', 'kind', 'inv', 'idx', 'name', 'value', 'max', 'garages'))


def garagemove_row_new(x):
    """0.8.5: the 'garagemove' row (value 0) also comes for a save with cars on its list but none in a garage, so the
    Scooter Bros list's Remove can send the cars taken out (the game keeps only the first 40 rows,
    neon_vehicles.PS5_ROWS_PROOF; BASE gave no row then); only such a row may be new, exactly this shape."""
    return set(x) == GARAGEMOVE_KEYS and x.get('src') == x.get('kind') == 'garagemove' and x.get('value') == 0 \
        and x.get('max') == 1 and x.get('inv') == 0 and x.get('idx') == 0 and isinstance(x.get('garages'), int) \
        and x.get('name') == 'Cars moved between garages'


# 0.8.9 (C-review 3): Garage copies without a record of their own and without a build in the catalog are not offered any more:
# the game built such a car from nothing (no wheels). Exactly these two of unlocks.json; test_car_parts.py G has the rest
CAR_ROWS_GONE = frozenset(('infernus2', 'riot'))


def car_row_gone(x):
    return x.get('src') == x.get('kind') == 'car' and x.get('model') in CAR_ROWS_GONE


def ocean_free(b):
    """The free spots of the Ocean Beach Garage's own garage rows in save b (not the story parking): 1.2.5 leaves them out."""
    e, secs = money._load(b)[:2]
    inv = money._invs(secs[money._sec(e, money.SEC_INV)])[0]
    parents = money._data(inv.get(money.K_PARENTS))
    main = money._rows(inv, money.K_MAIN)
    amb = {r[money.K_GUID] for r in main if r[money.K_SLOT] == money.joaat('slotid_garage_container_ambient')}
    item_of = {r[money.K_GUID]: r[money.K_ITEM] for r in main}
    taken = {(parents[r[money.K_PARENT]], r[money.K_SLOT]) for r in money._rows(inv, money.K_CAR_LIST) if r[money.K_PARENT] < len(parents)}
    props = money._garage_properties(inv)
    return sum(1 for r in main if r[money.K_ITEM] in money.GARAGES and 0 <= r[money.K_PARENT] < len(parents)
               and parents[r[money.K_PARENT]] not in amb and item_of.get(parents[r[money.K_PARENT]]) not in money.IMPOUND
               and props.get(r[money.K_GUID]) is not None and props[r[money.K_GUID]] & 0xffffffff == OCEAN
               for k in range(money.GARAGES[r[money.K_ITEM]]) if (r[money.K_GUID], money.joaat('slotid_vehicle_%d' % k)) not in taken)


def props_ok(x, y):
    """1.2.5: a 'properties' row that differs from BASE's (y) only by the Ocean Beach Garage's marks."""
    gx, gy = x.get('garages'), y.get('garages')
    if not isinstance(gx, list) or not isinstance(gy, list) or len(gx) != len(gy):
        return False
    oid, owned = '%08x' % OCEAN, None
    for a, b in zip(gx, gy):
        if a.get('id') != b.get('id'):
            return False
        if a['id'] != oid:
            if a != b:
                return False
            continue
        owned = b.get('owned')
        extra = {'notInGame', 'get', 'wait'}       # BASE's row may have them too: BASE's money reads this tree's neon_properties
        if any(a.get(k) != b.get(k) for k in set(a) | set(b) if k not in extra) or a.get('notInGame') is not True \
                or 'Not a garage in the game' not in str(a.get('get')) or bool(a.get('wait')) == bool(owned):
            return False
    return owned is not None and type(x.get('max')) is int and x['max'] == y.get('max', -9) - (0 if owned else 1)


def story_free(b):
    """The free spots of a safehouse's own (story) parking in save b: the spots 0.8.8's garageFree counted and 0.8.9's does
    not (money._garage_spots without its story rule). Review 2: the story parking is found here, not by money._story_parking
    (the code under test): a garage row hanging under a row in slot slotid_garage_container_ambient."""
    e, secs = money._load(b)[:2]
    inv = money._invs(secs[money._sec(e, money.SEC_INV)])[0]
    parents = money._data(inv.get(money.K_PARENTS))
    main = money._rows(inv, money.K_MAIN)
    amb = {r[money.K_GUID] for r in main if r[money.K_SLOT] == money.joaat('slotid_garage_container_ambient')}
    story = {r[money.K_GUID] for r in main if r[money.K_ITEM] in money.GARAGES and 0 <= r[money.K_PARENT] < len(parents) and parents[r[money.K_PARENT]] in amb}
    item_of = {r[money.K_GUID]: r[money.K_ITEM] for r in main}
    taken = {(parents[r[money.K_PARENT]], r[money.K_SLOT]) for r in money._rows(inv, money.K_CAR_LIST) if r[money.K_PARENT] < len(parents)}
    props = money._garage_properties(inv)
    return sum(1 for r in main if r[money.K_GUID] in story and r[money.K_PARENT] < len(parents)
               and item_of.get(parents[r[money.K_PARENT]]) not in money.IMPOUND and props.get(r[money.K_GUID]) is not None
               for k in range(money.GARAGES[r[money.K_ITEM]]) if (r[money.K_GUID], money.joaat('slotid_vehicle_%d' % k)) not in taken)


def scan_same(xn, xo, story=0):
    """money.scan's answer is BASE's but for exactly ROUND_SCAN's fields of its rows, a tracker row BASE did not
    give (tracker_row_new), a garagemove row BASE did not give (garagemove_row_new), and since 0.8.9 the Garage copies no
    build exists for (CAR_ROWS_GONE: they must be gone) and garageFree without a safehouse's story parking: BASE's less
    exactly `story` (story_free) spots. The money rows: money_same."""
    if not isinstance(xn, dict) or not isinstance(xo, dict) or set(xn) != set(xo) \
            or any(xn[k] != xo[k] for k in xn if k not in ('items', 'garageFree')):
        return False
    a, b = xn.get('garageFree'), xo.get('garageFree')
    if not (type(a) is int and type(b) is int and a == max(0, b - story - KEEP_FREE)) \
            and not (a is None and b is None and not story):     # review 2: exactly (1.2.5: KEEP_FREE); none on either side: no garage count
        return False
    if any(car_row_gone(x) for x in xn['items']):
        return False
    if not money_same([x for x in xn['items'] if money_row(x)], [y for y in xo['items'] if money_row(y)]):
        return False
    items, xo = [x for x in xn['items'] if not money_row(x)], dict(xo, items=[y for y in xo['items'] if not car_row_gone(y) and not money_row(y)])
    if not any(y.get('src') == 'garagemove' for y in xo['items']):
        new = [x for x in items if x.get('src') == 'garagemove']
        if len(new) > 1 or (new and not garagemove_row_new(new[0])):
            return False
        items = [x for x in items if x.get('src') != 'garagemove']
    if not any(y.get('src') == 'tracker' for y in xo['items']):
        new = [x for x in items if x.get('src') == 'tracker']
        if len(new) > 1 or (new and not tracker_row_new(new[0])):
            return False
        items = [x for x in items if x.get('src') != 'tracker']
    if len(items) != len(xo['items']):
        return False
    for x, y in zip(items, xo['items']):
        if x == y:
            continue
        ok = ROUND_SCAN.get(x.get('src'))
        if not ok or (x.get('src'), x.get('kind'), x.get('inv'), x.get('idx')) != (y.get('src'), y.get('kind'), y.get('inv'), y.get('idx')) \
                or any(x.get(k) != y.get(k) for k in set(x) | set(y) if k not in ok):
            return False
        if x.get('src') == 'wardrobe' and not wardrobe_max_ok(x, y):
            return False
        if x.get('src') == 'collect' and not collect_max_ok(x, y):
            return False
        if x.get('src') == 'properties' and not props_ok(x, y):
            return False
    return True


# ---------------- the layout, on its own ----------------
def table(b):
    n = sum(struct.unpack_from('<II', b, 8))
    return [struct.unpack_from('<IIIII', b, 16 + 20 * i) for i in range(n)]


def json_end(b):
    """Just past the JSON document's closing '}': the last section's offset + length + the 4-byte tail."""
    e = table(b)[-1]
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


def doc_reads(b):
    """The whole JSON document, from its '{' after the section table to the last byte before the zero bytes, reads as
    JSON: what the game needs of a save. A file cut or damaged at the end of its JSON does not."""
    n = sum(struct.unpack_from('<II', b, 8))
    try:
        json.loads(b[b.index(b'{', 16 + 20 * n):].rstrip(b'\0'))
        return True
    except ValueError:
        return False


def outcome(fn, *a):
    """('ok', result), or (the exception as 'SaveError <code>', 'struct.error' or its type name, None)."""
    try:
        return 'ok', fn(*a)
    except struct.error:
        return 'struct.error', None
    except Exception as e:                          # money.SaveError of either module, IndexError, ValueError ...
        return ('SaveError ' + str(e) if type(e).__name__ == 'SaveError' else type(e).__name__), None


def rebuilt(parts, mod=money):
    """mod._rebuild of loaded parts with no change, as money.patch calls it."""
    ents, secs, gaps, head, tail = parts
    return mod._rebuild(head, [list(e) for e in ents], list(secs), gaps, tail)


def describe(b):
    e = json_end(b)
    return '%d B, E %% 16 = %d, %d bytes after the JSON' % (len(b), e % 16, len(b) - e)


def money_change(b):
    """A one-row amount the page can edit (wallet cash, else ammo, else another amount), as /api/patch sends it."""
    for kind in ('cash', 'ammo', 'other'):
        for i in money.scan(b)['items']:
            if 'src' not in i and i['kind'] == kind:
                nv = i['value'] + 1 if i['value'] < i.get('max', i['value'] + 1) else i['value'] - 1
                return {'inv': i['inv'], 'idx': i['idx'], 'value': i['value'], 'newValue': nv}
    return None


# ================= C: the code =================
def defs(src):
    tree = ast.parse(src)
    funcs = {n.name: ast.get_source_segment(src, n) for n in tree.body if isinstance(n, (ast.FunctionDef, ast.ClassDef))}
    rest = [ast.dump(n) for n in tree.body if not isinstance(n, (ast.FunctionDef, ast.ClassDef))]
    return funcs, rest


def t_code():
    if OLD is None:
        skip('C1-C4', 'no 0.3.1 backup at backups\\before-0.3.2\\engine\\money.py')
    else:
        old_src, new_src = OLD_MONEY_PY.read_text('utf-8'), (HERE / 'money.py').read_text('utf-8')
        (do, mo), (dn, mn) = defs(old_src), defs(new_src)
        changed = sorted(k for k in set(do) | set(dn) if do.get(k) != dn.get(k))
        # 0.6.4 (the owner: "the engine tests that fail now ... how to fix it?"): pinned to the last published editor, line for
        # line (engine\test_pins.py: 0.6.3, plus this update's own lines); every update since this round changed some of these
        # definitions on purpose, each with its own tests, so the old base could never pass again
        drifted = test_pins.drift('money.py')
        check('_load' in changed and not drifted, 'C1 money.py: _load changed since 0.3.1 (the tail check), and every definition '
              'is as in %s, line for line (but for this update\'s pinned lines)' % test_pins.BASE_NAME, drifted)
        extra = [m for m in mn if m not in mo]
        check(any("id='TAIL'" in x for x in extra) and money.TAIL == TAIL and test_pins.module_same('money.py'),
              'C2 money.py module code: TAIL = b\']\\r\\n}\' (new since 0.3.1), and as in %s' % test_pins.BASE_NAME)
        diff = [x for x in difflib.ndiff(do['_load'].splitlines(), dn['_load'].splitlines()) if x[:2] in ('- ', '+ ')]
        code = [x[2:].split('#')[0].strip() for x in diff]
        check(diff and all(x.startswith('+ ') for x in diff) and [x for x in code if x] ==
              ["if b[end:end + 4] != TAIL:", "raise SaveError('layout_changed')"],
              'C3 _load: 0.3.1\'s lines, plus the check of the 4 bytes after the last section', diff)
        users = sorted({f.name for f in ast.parse(new_src).body if isinstance(f, ast.FunctionDef) for x in ast.walk(f)
                        if isinstance(x, ast.Call) and getattr(x.func, 'id', None) == '_load'})
        check(users == ['patch', 'scan', 'stamp_saved', 'wardrobe_list'], 'C4 money.scan, money.patch, money.wardrobe_list and '
              'money.stamp_saved (0.6.0) read a save through _load', users)
    if not OLD_APP.is_file():
        skip('C5', 'no 0.3.1 backup at backups\\before-0.3.2\\engine\\app.py')
        return
    oa, na = defs(OLD_APP.read_text('utf-8'))[0], defs((HERE / 'app.py').read_text('utf-8'))[0]
    same = ['read_slot', 'unlock_slots', 'job_patch', '_patch_one', '_use_base', '_import_slot', 'job_swap_folder', 'swap_sources']
    diff = test_pins.drift('app.py', same) + [k for k in same if not oa.get(k)]
    check(not diff, 'C5 app.py: %s are as in %s, line for line (the A controls run them with 0.3.1\'s money)' % (', '.join(same), test_pins.BASE_NAME), diff)


# ================= P: every save on this PC =================
def census(folders=None, seen=None):
    """{sha256: {where, slot, src, copies}} of every JSAV save in FOLDERS (ZIP members too), the number of copies, and the
    (size, time) of every file read, to check afterwards that none was written. A file named as in UNOPENED is never
    opened; `seen`, when given ({'opened': [], 'unopened': []}), gets the name of every file opened and of every one not."""
    saves, stats, copies = {}, {}, 0

    def add(b, where, name, src):
        s = saves.setdefault(hashlib.sha256(b).hexdigest(), {'where': set(), 'names': set(), 'src': src})
        s['where'].add(where)
        s['names'].add('memory.dat' if name == 'memory.dat' else 'SARC' if name.startswith('SARC') else 'other name')

    for where, base in FOLDERS if folders is None else folders:
        for root, ds, fs in os.walk(base) if base.is_dir() else ():
            ds[:] = sorted(d for d in ds if d not in SKIP_DIRS)
            for f in sorted(fs):
                p = Path(root) / f
                if f.lower() in UNOPENED:
                    if seen is not None:
                        seen['unopened'].append(f)
                    continue
                if seen is not None:
                    seen['opened'].append(f)
                try:
                    with open(p, 'rb') as fh:
                        magic = fh.read(4)
                        b = magic + fh.read() if magic == b'JSAV' else None
                    st = p.stat()
                except OSError:
                    continue
                if b is not None:
                    stats[str(p)] = (st.st_size, st.st_mtime_ns)
                    add(b, where, p.name, (p, None)); copies += 1
                elif magic[:2] == b'PK' and p.suffix.lower() == '.zip':
                    try:
                        with zipfile.ZipFile(p) as z:
                            for m in z.infolist():
                                if m.is_dir() or not 16 <= m.file_size <= 64 << 20:
                                    continue
                                with z.open(m) as fh:
                                    if fh.read(4) != b'JSAV':
                                        continue
                                stats[str(p)] = (st.st_size, st.st_mtime_ns)
                                add(z.read(m), where, m.filename.rsplit('/', 1)[-1], (p, m.filename)); copies += 1
                    except (OSError, zipfile.BadZipFile, RuntimeError, NotImplementedError, ValueError):
                        pass
    return saves, stats, copies


def read(src):
    path, member = src
    if member is None:
        return path.read_bytes()
    with zipfile.ZipFile(path) as z:
        return z.read(member)


def tail_found(b):
    """The 4 bytes after the last section as the section table gives it (None when the table does not read)."""
    try:
        e = table(b)[-1]
        return b[e[3] + e[4]:e[3] + e[4] + 4]
    except (struct.error, IndexError):
        return None


def t_census(saves, copies):
    names = collections.Counter('+'.join(sorted(s['names'])) for s in saves.values())
    where = collections.Counter(w for s in saves.values() for w in s['where'])
    print('  %d JSAV copies (ZIP members too), %d distinct saves (%s); distinct saves by folder: %s' % (
        copies, len(saves), ', '.join('%s %d' % kv for kv in sorted(names.items())), '; '.join('%s %d' % kv for kv in sorted(where.items()))),
        flush=True)
    if not check(len(saves) > 0, 'P saves found on this PC'):
        return []
    tails, good = collections.Counter(), []
    newly_refused, refused_both, differ, scan_bad, scan_differ = [], [], [], [], []
    t = time.monotonic()
    for h, s in sorted(saves.items()):
        b = read(s['src'])
        tails[tail_found(b)] += 1
        kn, pn = outcome(money._load, b)
        ko, po = outcome(OLD._load, b) if OLD else ('ok', pn)
        if kn != 'ok':
            (refused_both if ko != 'ok' else newly_refused).append((h[:12], kn, ko))
            continue
        if po is None or [list(x) for x in pn] != [list(x) for x in po]:
            differ.append((h[:12], ko))
        sn, xn = outcome(money.scan, b)
        so, xo = outcome(REL.scan, b) if REL else (sn, xn)      # 0.6.4: the last published scan (it reads more kinds than 0.3.1's)
        if sn != 'ok':
            scan_bad.append((h[:12], sn))
        else:
            WORN.clear(); WORN.update(worn_now(b))
        if sn != 'ok':
            pass
        elif so != 'ok' or not scan_same(xn, xo, story_free(b) + ocean_free(b)):
            scan_differ.append((h[:12], so))
        if follows(b):
            good.append((h, s))
    print('  the 4 bytes after the last section: %s' % ', '.join('%r: %d' % kv for kv in tails.most_common()), flush=True)
    check(set(tails) == {TAIL}, 'P every save on this PC (%d) has ]\\r\\n} right after its last section' % len(saves), dict(tails))
    check(not newly_refused, 'P no save on this PC that 0.3.1\'s _load read is refused now', newly_refused[:8])
    check(not refused_both, 'P no save on this PC is refused (by either _load)', refused_both[:8])
    check(not differ, 'P the new _load gives every save on this PC the same parts as 0.3.1\'s _load', differ[:8])
    check(not scan_bad, 'P money.scan reads every save on this PC', scan_bad[:8])
    check(REL is not None and not scan_differ, 'P money.scan gives every save on this PC what %s\'s money.scan gave (but for ROUND_SCAN)' % test_pins.BASE_NAME, scan_differ[:8])
    _r = {'src': 'variants', 'kind': 'variants', 'inv': 0, 'idx': 0, 'name': 'a', 'value': 1}
    _m = dict(_r, src='money', kind='money')
    check(scan_same({'items': [_r], 'stats': 1}, {'items': [_r], 'stats': 1})
          and scan_same({'items': [dict(_r, name='b', clothes=3)], 'stats': 1}, {'items': [_r], 'stats': 1})
          and not scan_same({'items': [dict(_r, value=2)], 'stats': 1}, {'items': [_r], 'stats': 1})
          and not scan_same({'items': [dict(_m, name='b')], 'stats': 1}, {'items': [_m], 'stats': 1})
          and not scan_same({'items': [_r], 'stats': 2}, {'items': [_r], 'stats': 1})
          and not scan_same({'items': [_r, _m], 'stats': 1}, {'items': [_r], 'stats': 1}),
          'P ROUND_SCAN lets through only its own fields of its own rows (another field, row, key or count is a difference)')
    # 0.8.7: the 'wardrobe' row: only its max, only down, and by no more than the newly story pieces of that character
    _w = {'src': 'wardrobe', 'kind': 'wardrobe', 'inv': 0, 'idx': 0, 'name': 'c', 'value': 5, 'max': 2000}
    _n0, _n1 = wardrobe_new_story(0), wardrobe_new_story(1)
    WORN.clear()        # 1.2.5: the made-up rows below belong to no save: no worn outfit
    _ws = lambda new, old: scan_same({'items': [new], 'stats': 1}, {'items': [old], 'stats': 1})
    check((_n0, _n1) == (0, 0), 'P no wardrobe piece of the catalog became a story piece since 2.1.26 (22 and 20 did in 0.8.7)', (_n0, _n1))      # (2.2.0: the base moved)
    check(_ws(_w, _w) and _ws(dict(_w, max=2000 - 1), _w) is (_n0 > 0) and _ws(dict(_w, max=2000 - _n0), _w)
          and not _ws(dict(_w, max=2000 - _n0 - 1), _w) and not _ws(dict(_w, max=2001), _w)
          and not _ws(dict(_w, max=1999, value=4), _w) and not _ws(dict(_w, max=1999, name='d'), _w)
          and _ws(dict(_w, inv=1, max=2000 - _n1), dict(_w, inv=1)) and not _ws(dict(_w, inv=1, max=2000 - _n1 - 1), dict(_w, inv=1)),
          'P the wardrobe row: only its max, never up, down by no more than the pieces that became story pieces')
    # 0.8.7: the 'collect' row: max down by exactly 'held' (1..151), with 'waiting'; nothing else, never up
    _c = {'src': 'collect', 'kind': 'collect', 'inv': 0, 'idx': 0, 'name': 'Collectibles', 'value': 40, 'max': 1607}
    _cn = lambda held, **more: dict(dict(_c, max=1607 - held, held=held, heldScans=max(0, held - 5), heldShells=0, heldWatches=0,
                                 waiting=['story', 'wyman']), **more)
    check(_ws(_c, _c) and _ws(_cn(150), _c) and _ws(_cn(1), _c) and _ws(_cn(151), _c)
          and _ws(dict(_cn(139), waiting=['wyman']), _c) and _ws(dict(_cn(5), waiting=[]), _c)
          and _ws(_cn(146, heldScans=146, waiting=['story']), _c) and _ws(_cn(3, heldScans=0, waiting=['wyman']), _c)
          and not _ws(_cn(152), _c) and not _ws(dict(_cn(150), max=1458), _c) and not _ws(dict(_c, max=1457), _c)
          and not _ws(dict(_c, max=1608), _c) and not _ws(dict(_cn(150), held=0), _c) and not _ws(_cn(150, value=41), _c)
          and not _ws(_cn(150, name='x'), _c) and not _ws(dict(_cn(150), waiting=['other']), _c)
          and not _ws(dict(_cn(150), waiting=None), _c) and not _ws(_cn(150), dict(_c, held=150))
          and not _ws(_cn(150, heldScans=144), _c) and not _ws(_cn(150, heldScans=151), _c) and not _ws(_cn(151, heldScans=147), _c)
          and not _ws(_cn(150, heldScans=None), _c) and not _ws({k: v for k, v in _cn(150).items() if k != 'heldScans'}, _c)
          and not _ws(_cn(150), dict(_c, heldScans=145))
          and not _ws(dict(_c, value=1600, max=1500, held=107, heldScans=102, heldShells=0, heldWatches=0, waiting=['story']), dict(_c, value=1600))
          # 0.8.9: Wyman's 15 wreck shells and the 8 hideout watches are held back too, each counted in its own field
          and _ws(_cn(174, heldScans=146, heldShells=15, heldWatches=8), _c) and _ws(_cn(23, heldScans=0, heldShells=15, heldWatches=8, waiting=[]), _c)
          and _ws(_cn(9, heldScans=0, heldShells=6, heldWatches=3), _c) and not _ws(_cn(175, heldScans=146, heldShells=15, heldWatches=8), _c)
          and not _ws(_cn(30, heldScans=0, heldShells=16, heldWatches=8), _c) and not _ws(_cn(30, heldScans=0, heldShells=15, heldWatches=9), _c)
          and not _ws(_cn(30, heldScans=0, heldShells=15, heldWatches=8), _c) and not _ws(_cn(20, heldScans=0, heldShells=-1, heldWatches=8), _c)
          and not _ws({k: v for k, v in _cn(150).items() if k != 'heldShells'}, _c) and not _ws({k: v for k, v in _cn(150).items() if k != 'heldWatches'}, _c)
          and not _ws(_cn(150, heldShells=None), _c) and not _ws(_cn(150), dict(_c, heldShells=0)) and not _ws(_cn(150), dict(_c, heldWatches=0)),
          'P the collect row: max down by exactly what is held back (1..174: scans 0..146, shells 0..15, watches 0..8, cars 0..5), with waiting; nothing else, never up')
    # 1.2.4: Kenton's 34 keys are held on top, counted in heldKenton (1..34, absent when none)
    check(_ws(_cn(208, heldScans=146, heldShells=15, heldWatches=8, heldKenton=34), _c) and _ws(_cn(34, heldScans=0, heldKenton=34, waiting=[]), _c)
          and _ws(_cn(1, heldScans=0, heldKenton=1, waiting=[]), _c) and not _ws(_cn(209, heldScans=146, heldShells=15, heldWatches=8, heldKenton=34), _c)
          and not _ws(_cn(35, heldScans=0, heldKenton=35, waiting=[]), _c) and not _ws(_cn(10, heldScans=0, heldKenton=0, waiting=[]), _c)
          and not _ws(_cn(10, heldScans=0, heldKenton=None, waiting=[]), _c) and not _ws(_cn(40, heldScans=0, heldKenton=34, waiting=[]), _c)
          and not _ws(_cn(34, heldScans=0, heldKenton=34, waiting=[]), dict(_c, heldKenton=34)),
          "P the collect row: Kenton's keys held on top, exactly heldKenton (1..34), never a sixth car")
    _g = {'src': 'garagemove', 'kind': 'garagemove', 'inv': 0, 'idx': 0, 'name': 'Cars moved between garages', 'value': 0,
          'max': 1, 'garages': 0}
    check(scan_same({'items': [_r, _g], 'stats': 1}, {'items': [_r], 'stats': 1})
          and not scan_same({'items': [_r, dict(_g, value=1)], 'stats': 1}, {'items': [_r], 'stats': 1})
          and not scan_same({'items': [_r, dict(_g, extra=1)], 'stats': 1}, {'items': [_r], 'stats': 1})
          and not scan_same({'items': [_r, _g, _g], 'stats': 1}, {'items': [_r], 'stats': 1})
          and not scan_same({'items': [_r, dict(_g, src='money')], 'stats': 1}, {'items': [_r], 'stats': 1})
          and not scan_same({'items': [_r, dict(_g, garages=1)], 'stats': 1}, {'items': [_r, _g], 'stats': 1}),
          'P 0.8.5: a garagemove row BASE did not give may be new (one, value 0, exactly its shape); a changed one is a difference')
    _k = {'src': 'car', 'kind': 'car', 'inv': 0, 'idx': 10, 'name': 'Infernus 2', 'model': 'infernus2', 'value': 0}
    check(scan_same({'items': [_r], 'garageFree': 2}, {'items': [_r, _k], 'garageFree': 5}, 2)      # 1.2.5: less KEEP_FREE too
          and not scan_same({'items': [_r], 'garageFree': 3}, {'items': [_r, _k], 'garageFree': 5}, 2)   # 1.2.5: KEEP_FREE must go
          and scan_same({'items': [_r], 'garageFree': 0}, {'items': [_r, _k], 'garageFree': 1}, 1)       # never below 0
          and not scan_same({'items': [_r], 'garageFree': 2}, {'items': [_r, _k], 'garageFree': 5}, 1)
          and not scan_same({'items': [_r, _k], 'garageFree': 5}, {'items': [_r, _k], 'garageFree': 5})
          and not scan_same({'items': [_r], 'garageFree': 5}, {'items': [_r, dict(_k, model='comet7')], 'garageFree': 5})
          and not scan_same({'items': [_r], 'garageFree': 6}, {'items': [_r], 'garageFree': 5})
          and not scan_same({'items': [_r], 'garageFree': 5}, {'items': [_r], 'garageFree': 5}, 2),     # review 2: story spots must go
          'P 0.8.9: only the two copies nothing can build may be gone (and must be), and garageFree goes down by exactly the story spots (1.2.5: and KEEP_FREE)')
    # 2026-12-11 the money rows (money_same): each on-purpose difference passes, each other one does not
    _b = {'inv': 0, 'idx': 4, 'type': 9, 'kind': 'bank', 'value': 900, 'max': 999999999}
    _bn = dict(_b, safe=500, spend=500, stuck=400, tier='gold', boxes=[], wrongBoxes=1, wrongLimit=0)
    _be = dict(_bn, value=0, spend=0, stuck=0, wrongBoxes=0, empty=True)
    _s = {'inv': 0, 'idx': 5, 'type': 9, 'kind': 'savings', 'value': 70, 'max': 999999999}
    _sn = dict(_s, safe=2000000, extraBoxes=0)
    _h, _h2, _o = ({'inv': 0, 'idx': i, 'type': 9, 'kind': k, 'value': v} for i, k, v in ((6, 'cash', 30), (7, 'cash', 40), (8, 'other', 50)))
    _pn = {'inv': 0, 'idx': 8, 'type': 9, 'kind': 'pending', 'value': 50, 'max': 999999999, 'safe': 25000, 'payment': 250, 'waiting': 1}
    _st = {'inv': 0, 'idx': 7, 'type': 9, 'kind': 'stash', 'value': 40, 'max': 200000, 'safe': 200000, 'count': 10}
    _ms = lambda new, old: scan_same({'items': [_r] + new}, {'items': [_r] + old})
    check(_ms([_bn, _sn, _h, _h2, _o], [_b, _s, _h, _h2, _o]) and _ms([_bn, _sn, _h, _st, _pn], [_b, _s, _h, _h2, _o]) and _ms([_be], [])
          and _ms([_bn, dict(_st, value=0, empty=True), dict(_pn, value=0, empty=True)], [_b]) and _ms([_h, dict(_st, value=70)], [_h, _h2, _h])
          and _ms([_bn, dict(_st, idx=8, value=50), dict(_pn, value=0, empty=True)], [_b, _o])
          and not any(_ms(*p) for p in (
              ([dict(_bn, value=901, stuck=401)], [_b]), ([dict(_bn, max=5)], [_b]), ([dict(_bn, idx=3)], [_b]), ([dict(_bn, inv=1)], [_b]),
              ([dict(_bn, stuck=399)], [_b]), ([dict(_bn, more=1)], [_b]), ([_b], [_b]), ([], [_b]), ([_bn], []), ([_bn, _bn], [_b]),
              ([dict(_bn, empty=True)], [_b]), ([_be], [_b]), ([dict(_be, value=5, spend=5)], []),
              ([dict(_sn, value=71)], [_s]), ([_s], [_s]), ([], [_s]), ([_sn], []), ([dict(_sn, value=0, empty=True)], []),
              ([], [_h]), ([dict(_h, value=31)], [_h]), ([_h, _h], [_h]), ([_st], []), ([_st], [_h]), ([_st, _h2], [_h2]),
              ([dict(_st, count=1, value=70)], [_h, _h2]), ([dict(_st, empty=True)], [_h2]), ([dict(_st, more=1)], [_h2]),
              ([_st, _st], [_h2, _h2]), ([_pn], []), ([], [_o]), ([dict(_pn, value=51)], [_o]), ([_pn, _o], [_o]),
              ([dict(_pn, max=5)], [_o]), ([dict(_pn, waiting=None)], [_o]), ([_pn], [_h2, dict(_h, value=10)]),
              ([dict(_st, idx=9)], [_h2]), ([dict(_pn, idx=7, value=40)], [_h2]), ([dict(_st, type=8)], [_h2]), ([dict(_st, value=50, empty=True)], [_o]))),
          'P the money rows: the bank and Family Savings with their new fields only, an empty bank, pending and bed stash for exactly the money BASE listed; nothing else')
    _t = {'src': 'tracker', 'kind': 'tracker', 'inv': 0, 'idx': 0, 'name': 'Remove car trackers', 'value': 0, 'max': 1,
          'state': 'locked', 'cars': 2, 'fixable': 2, 'carNames': ['a', 'b']}
    check(scan_same({'items': [_t, _r], 'stats': 1}, {'items': [_r], 'stats': 1})
          and not scan_same({'items': [dict(_t, cars=0), _r], 'stats': 1}, {'items': [_r], 'stats': 1})
          and not scan_same({'items': [dict(_t, state='available'), _r], 'stats': 1}, {'items': [_r], 'stats': 1})
          and not scan_same({'items': [_t, _t, _r], 'stats': 1}, {'items': [_r], 'stats': 1})
          and not scan_same({'items': [_t, _m], 'stats': 1}, {'items': [_r], 'stats': 1}),
          'P a new tracker row only for cars with a tracker before the unlock is reachable (one, nothing else new)')
    print('  %d of %d load and read as before; %d of them end as the game writes a save (%.0f s)'
          % (len(saves) - len(newly_refused) - len(refused_both) - len(scan_bad), len(saves), len(good), time.monotonic() - t), flush=True)
    return good


# ================= T: truncation =================
def cut_lengths(b, rnd):
    ents, e, z = table(b), json_end(b), len(b)
    top, first = 16 + 20 * len(ents), ents[0][3]
    want = set(range(0, 40)) | set(range(16, top, 20)) | set(range(top - 3, top + 4)) | set(range(first - 3, first + 4))
    for x in ents:                                   # around every section: its first and its last bytes
        want |= {x[3] - 1, x[3], x[3] + 1, x[3] + x[4] - 1, x[3] + x[4], x[3] + x[4] + 1}
    want |= set(range(e - 64, z + 1))                # the end of the JSON, its ']\r\n}' and every zero byte after it
    want |= {rnd.randrange(first, e - 4) for _ in range(120)}
    return sorted(x for x in want if 0 <= x <= z)


def t_truncation(game):
    rnd = random.Random(20261201)
    by_end = {}
    for h, s in sorted(game, key=lambda hs: (hs[1]['src'][1] is not None, hs[0])):     # plain files first, then ZIP members
        b = read(s['src'])
        by_end.setdefault(json_end(b) % 16, b)
    picks = [by_end[k] for k in sorted(by_end)]
    print('  %d game saves, one per value of E %% 16 (%d values)' % (len(picks), len(by_end)), flush=True)
    total = fixed_old = 0
    for k, b in enumerate(picks):
        ents, e, z = table(b), json_end(b), len(b)
        top = 16 + 20 * len(ents)
        lab = 'save %d (%s)' % (k + 1, describe(b))
        bad, kinds = [], collections.Counter()
        for x in cut_lengths(b, rnd):
            v = b[:x]
            kn, pn = outcome(money._load, v)
            ko, po = outcome(OLD._load, v) if OLD else (kn, None)
            total += 1
            if x < 4:
                ok, kind = kn == 'SaveError not_jsav' and ko == kn, 'cut before the section table ends: refused as 0.3.1 refused it'
            elif x < top:
                ok, kind = kn == 'struct.error' and ko == kn, 'cut before the section table ends: refused as 0.3.1 refused it'
            elif x < e:
                ok, kind = kn == 'SaveError layout_changed', 'cut from the table to the end of the JSON: layout_changed'
            else:
                ok, kind = kn == 'ok' and rebuilt(pn) == game_file(b) and (x != z or game_file(b) == b), \
                    'only zero bytes cut: loads, written as the game\'s file'
            kinds[kind] += 1
            if not ok:
                bad.append((x - e, kn, ko))
        check(not bad, 'T %s: every cut length (%d) refused, or with only zero bytes cut written as the game\'s file'
              % (lab, sum(kinds.values())), bad[:6])
        if k == 0:
            print('  %s: %s' % (lab, '; '.join('%s: %d' % kv for kv in sorted(kinds.items()))), flush=True)
        # money.patch, as an edit from the page runs it: a cut save is never written out
        ch = money_change(b)
        if ch is None:
            skip('T money.patch %s' % lab, 'no amount to edit')
            continue
        pl = [e - 4, e - 3, e - 2, e - 1] + rnd.sample(range(top, e - 4), 4)
        res = {x - e: outcome(money.patch, b[:x], [ch])[0] for x in pl}
        check(all(r == 'SaveError layout_changed' for r in res.values()),
              'T %s: money.patch refuses it cut 1-4 bytes before E and at 4 other lengths' % lab, res)
        for x in (e, z):
            kn, r = outcome(money.patch, b[:x], [ch])
            check(kn == 'ok' and follows(r[0]) and doc_reads(r[0]), 'T %s: money.patch with %d of its zero bytes cut: the game\'s '
                  'padding, the document reads' % (lab, z - x), kn)
        if OLD is not None and k < 4:                # control: 0.3.1 wrote the saves cut inside ']\r\n}' out as unreadable files
            for x in (e - 4, e - 3, e - 2, e - 1):
                ko, r = outcome(OLD.patch, b[:x], [ch])
                fixed_old += ko == 'ok' and not doc_reads(r[0])
                check(ko == 'ok' and not doc_reads(r[0]), 'T control %s cut %d bytes before E: 0.3.1\'s money.patch wrote it out, '
                      'its JSON document does not read' % (lab, e - x), ko)
    print('  %d cut files; with 0.3.1\'s money.patch %d of them were written out as files whose JSON does not read (%.0f s)'
          % (total, fixed_old, time.monotonic() - T0), flush=True)


# ================= D: the end damaged, nothing cut =================
def t_damaged(game):
    b = read(game[0][1]['src'])
    e, z = json_end(b), len(b)
    n = refused = took = 0
    for k in range(4):
        for v in range(256):
            if v == TAIL[k]:
                continue
            d = bytearray(b)
            d[e - 4 + k] = v
            d = bytes(d)
            n += 1
            refused += outcome(money._load, d)[0] == 'SaveError layout_changed'
            took += OLD is not None and outcome(OLD._load, d)[0] == 'ok'
    check(n == 1020 and refused == n, 'D every other value of each of the 4 bytes after the last section (%d): refused' % n, refused)
    if OLD is not None:
        check(took == n, 'D control: 0.3.1\'s _load took all %d' % n, took)
    ch = money_change(b)
    # (what, the file, whether the JSON document 0.3.1 wrote still reads: it kept the 4 bytes after the last section, so the
    # forms without CR still read (the game never writes them); a space before the tail cost the closing '}')
    for lab, v, reads in (('the tail is 4 zero bytes', b[:e - 4] + bytes(4) + b[e:], False),
                          ('the tail is 4 0xff bytes', b[:e - 4] + b'\xff' * 4 + b[e:], False),
                          ("']\\n}' (no CR) in place of ']\\r\\n}'", b[:e - 4] + b']\n}' + bytes(z - e + 1), True),
                          ("']}' in place of ']\\r\\n}'", b[:e - 4] + b']}' + bytes(z - e + 2), True),
                          ('a space before the tail', b[:e - 4] + b' ' + TAIL + bytes(game_size(e + 1) - e - 1), False)):
        check(outcome(money._load, v)[0] == 'SaveError layout_changed' and outcome(money.patch, v, [ch])[0] == 'SaveError layout_changed',
              'D %s: refused by _load and by money.patch' % lab)
        if OLD is not None:
            ko, r = outcome(OLD.patch, v, [ch])
            check(ko == 'ok' and doc_reads(r[0]) == reads, 'D control %s: 0.3.1 edited it; its JSON document %s' % (
                lab, 'reads (a form the game never writes, refused all the same)' if reads else 'does not read'), ko)
    for lab, v in (('0xff after the tail', b[:e] + b'\xff' * (z - e)), ('the tail twice', b[:e] + TAIL + bytes(z - e)),
                   ('CR LF after the tail', b[:e] + b'\r\n'), ('nothing after the tail', b[:e])):
        kn, p = outcome(money._load, v)
        check(kn == 'ok' and rebuilt(p) == game_file(b), 'D %s: loads, written as the game\'s file (as in 0.3.1)' % lab, kn)


# ================= A: app.py with a cut save =================
CALLS = {'encrypt': [], 'import': [], 'unlock': []}


def fake_encrypt(workspace_zip, account_id_hex, out_path, on_status=None):
    """garlic.Garlic.encrypt's stand-in: keeps what the ZIP holds, writes a made-up image."""
    with zipfile.ZipFile(workspace_zip) as z:
        CALLS['encrypt'].append({'account': account_id_hex, 'files': {i.filename: z.read(i) for i in z.infolist() if not i.is_dir()}})
    Path(out_path).write_bytes(b'stand-in for the encrypted save image')
    return out_path


def fake_run_tool(args, timeout=120):
    CALLS['import'].append([str(a) for a in args])
    return ''


UNLOCK_GIVES = []                                    # the game file each GarlicSaves job of the stand-in gives back, in turn


def fake_decrypt_many(image_paths, out_dir, on_status=None, on_log=None):
    """garlic.Garlic.decrypt_many's stand-in: each image comes back as its folder, with a param.sfo and the next game file
    of UNLOCK_GIVES."""
    CALLS['unlock'].append([os.path.basename(p) for p in image_paths])
    data, out = UNLOCK_GIVES.pop(0), {}
    for p in image_paths:
        name = os.path.basename(p)
        top = Path(out_dir) / name
        top.mkdir(parents=True, exist_ok=True)
        (top / ('memory.dat' if name == 'sdimg_sce_sdmemory' else name.replace('sdimg_SAVEDATA', ''))).write_bytes(data)
        write_sfo(top / 'sce_sys' / 'param.sfo', 'Unlocked', b'\x01\x00\x00\x10')
        out[name] = str(top)
    return out


app.G.encrypt = fake_encrypt
app.G.decrypt_many = fake_decrypt_many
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


class with_money:
    """app.py's functions with another money module for a while (the controls): app.py looks money up when they run."""
    def __init__(self, mod):
        self.mod = mod

    def __enter__(self):
        self.was, app.money = app.money, self.mod

    def __exit__(self, *a):
        app.money = self.was


def old_function(name):
    """A function of 0.3.1's app.py (the backup), run with this app module's globals: the same stand-ins and folders."""
    src = OLD_APP.read_text('utf-8')
    node = next(n for n in ast.parse(src).body if isinstance(n, ast.FunctionDef) and n.name == name)
    ns = {}
    exec(compile(ast.Module(body=[node], type_ignores=[]), str(OLD_APP), 'exec'), app.__dict__, ns)
    return ns[name]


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


def reset(own, data=None):
    """The slot as downloaded from `own`, nothing prepared; then its game file becomes `data` (damaged after it was read)."""
    slot = app.STATE['slots'][0]
    for d in ('mod', 'enc', 'swap'):
        shutil.rmtree(SESS / d, ignore_errors=True)
    f = SESS / 'dec' / SLOT_FILE / INNER
    f.write_bytes(own)
    app._use_base(slot, None)
    slot.update(modified=False, changes=[], locked=False)
    if data is not None:
        f.write_bytes(data)
    app.STATE['readyToUpload'] = False
    for v in CALLS.values():
        v.clear()
    app.JOB.update(status='idle', stage=None, log=[], error=None, hint=None)


def after():
    """What a job left: the slot's game file in mod, encrypt and import calls, the swap base, the slot's flags."""
    mod = SESS / 'mod' / SLOT_FILE / INNER
    base = app._swap_file(SESS, OWNER, SLOT_FILE)
    return {'mod': mod.read_bytes() if mod.is_file() else None, 'encrypts': len(CALLS['encrypt']), 'imports': len(CALLS['import']),
            'base': base.read_bytes() if base.is_file() else None, 'ready': app.STATE['readyToUpload'],
            'modified': bool(app.STATE['slots'][0].get('modified')), 'stage': app.JOB['stage']}


def nothing_imported(r):
    return r['mod'] is None and r['base'] is None and not r['encrypts'] and not r['imports'] and not r['ready'] and not r['modified']


def run(fn, *a):
    try:
        fn(*a)
        return 'done', ''
    except app.Fail as e:
        return e.code, str(e.detail)
    except Exception as e:                          # a job would end as "internal"
        return 'raised ' + type(e).__name__, repr(e)[:200]


def t_app(game):
    games = sorted((read(s['src']) for h, s in game[:40]), key=len)
    if not check(len(games) > 1, 'A two game saves to work with'):
        return
    own, other = games[0], games[1]
    cut = own[:json_end(own) - 4]                    # cut right after its last section: no ']\r\n}'
    # A1 read_slot: a cut save is shown locked, nothing to edit
    top = TMP / 'a1' / SLOT_FILE
    (top / 'sce_sys').mkdir(parents=True)
    (top / INNER).write_bytes(cut)
    write_sfo(top / 'sce_sys' / 'param.sfo', 'Cut save', b'\x01\x00\x00\x10')
    s = app.read_slot(SLOT_FILE, top)
    check(s['locked'] is True and s['items'] == [] and s['ledger'] is None,
          'A1 read_slot: a save cut right after its last section is shown locked, nothing to edit', (s['locked'], len(s['items'])))
    if OLD is not None:
        with with_money(OLD):
            so = app.read_slot(SLOT_FILE, top)
        check(so['locked'] is False and len(so['items']) > 0, 'A1 control: with 0.3.1\'s money it was editable (%d items)' % len(so['items']))
    # A2 job_patch on a slot whose game file was cut after it was read
    setup_target(own)
    ch = money_change(own)
    reset(own, cut)
    code, detail = run(app.job_patch, SLOT_FILE, [ch])
    r = after()
    check(code == 'save_layout_changed' and detail == '' and nothing_imported(r) and r['stage'] == 'patching',
          'A2 job_patch, the slot\'s file cut: save_layout_changed, nothing written, encrypted or imported', (code, detail, r['stage']))
    if OLD is not None:
        reset(own, cut)
        with with_money(OLD):
            code, detail = run(app.job_patch, SLOT_FILE, [ch])
        r = after()
        check(code == 'done' and r['encrypts'] == 1 and r['imports'] == 1 and r['mod'] is not None and not doc_reads(r['mod']),
              'A2 control: 0.3.1 edited it, encrypted it and put it in the transfer library; its JSON document does not read', (code, detail))
    # A3 /api/patch and /api/wardrobe_list through app.H, as the page sends them
    from http.server import ThreadingHTTPServer
    import http.client
    srv = ThreadingHTTPServer(('127.0.0.1', 0), app.H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()

    def post(path, body, wait=True):
        h = http.client.HTTPConnection('127.0.0.1', srv.server_address[1], timeout=30)
        h.request('POST', path, body=json.dumps(body), headers={'Content-Type': 'application/json'})
        resp = h.getresponse()
        status, got = resp.status, json.loads(resp.read() or b'{}')
        h.close()
        end = time.time() + 60
        while wait and app.JOB['status'] == 'running' and time.time() < end:
            time.sleep(0.05)
        return status, got

    try:
        reset(own, cut)
        status, got = post('/api/patch', {'slot': SLOT_FILE, 'changes': [ch]})
        err, r = app.JOB['error'] or {}, after()
        check(status == 200 and app.JOB['kind'] == 'patch' and app.JOB['status'] == 'error' and err.get('code') == 'save_layout_changed'
              and any(x['m'].startswith('FAIL save_layout_changed') for x in app.JOB['log']) and nothing_imported(r),
              'A3 /api/patch, the slot\'s file cut: the job ends as save_layout_changed (a FAIL line in Show details), nothing imported',
              (status, got, app.JOB['status'], err))
        status, got = post('/api/wardrobe_list', {'slot': SLOT_FILE, 'inv': 0}, wait=False)
        check(status == 409 and got.get('error') == 'save_layout_changed', 'A3 /api/wardrobe_list, the slot\'s file cut: 409 save_layout_changed',
              (status, got))
        if OLD is not None:
            with with_money(OLD):
                # 0.3.1 had no garments catalog: its wardrobe list was money.wardrobe_list (app.wardrobe_items without
                # neon_outfits is exactly that), so the control runs that path with 0.3.1's money
                keep, app.neon_outfits = app.neon_outfits, None
                try:
                    status, got = post('/api/wardrobe_list', {'slot': SLOT_FILE, 'inv': 0}, wait=False)
                finally:
                    app.neon_outfits = keep
            check(status == 200 and isinstance(got.get('items'), list), 'A3 control: 0.3.1 listed the cut save\'s wardrobe', status)
        reset(own)
        status, got = post('/api/patch', {'slot': SLOT_FILE, 'changes': [ch]})
        r = after()
        check(status == 200 and app.JOB['status'] == 'done' and r['mod'] is not None and follows(r['mod']) and doc_reads(r['mod']),
              'A3 /api/patch on the same save, not cut: done, the game\'s padding, the document reads', (status, app.JOB['status'], app.JOB['error']))
    finally:
        srv.shutdown()
        srv.server_close()
    # A4 Save Swap of a cut source: still listed, then refused as money's own error, nothing imported
    src_dir = TMP / 'docs' / 'GTA VI Saves' / '2026-01-01 00-00 - source' / 'Source (SARC0003)'
    src_dir.mkdir(parents=True)
    f = src_dir / 'SARC0003'
    f.write_bytes(other[:json_end(other) - 2])       # cut inside its closing ']\r\n}'
    os.utime(f, (1700000000, 1700000000))
    write_sfo(src_dir / 'sce_sys' / 'param.sfo', 'Cut source', b'\x07\x00\x00\x30')
    entry = next((x for x in app.swap_sources() if x['path'] == str(f)), None)
    check(entry is not None and entry['progress'] is None and entry['gameSaved'] is None,
          'A4 swap_sources: the cut source is still listed (no completion or game time read from it)',
          entry and (entry['progress'], entry['gameSaved']))
    if entry is not None:
        reset(own)
        code, detail = run(app.job_swap, entry['id'], SLOT_FILE)
        r = after()
        check(code == 'save_unreadable' and detail.startswith('That save cannot be swapped in') and '(SaveError: layout_changed)' in detail
              and nothing_imported(r) and r['stage'] == 'patching',
              'A4 Save Swap of a source cut inside ]\\r\\n}: save_unreadable naming money\'s own error (SaveError: layout_changed; '
              'since the 0.3.2 review not save_layout_changed, which the page answers with "Download again"), nothing imported',
              (code, detail))
        if OLD is not None and OLD_APP.is_file():
            reset(own)
            with with_money(OLD):
                code, detail = run(old_function('job_swap'), entry['id'], SLOT_FILE)
            r = after()
            check(code == 'done' and r['mod'] == f.read_bytes() and r['base'] == r['mod'] and not doc_reads(r['mod']),
                  'A4 control: 0.3.1 swapped it in as it was (and kept it as the swap base); its JSON document does not read', (code, detail))
    shutil.rmtree(TMP / 'docs', ignore_errors=True)
    # A5 job_swap_folder: a cut decrypted save is skipped, a good one beside it goes in
    folder = TMP / 'a5' / 'Saves from a friend'
    folder.mkdir(parents=True)
    (folder / 'SARC0001').write_bytes(cut)
    app.JOB.update(log=[])
    code, detail = run(app.job_swap_folder, str(folder))
    check(code == 'no_story_slot' and any('is not a save this editor can read' in x['m'] and 'layout_changed' in x['m'] for x in app.JOB['log']),
          'A5 job_swap_folder with only a cut save: skipped (a Show details line), no_story_slot', (code, detail))
    (folder / 'SARC0002').write_bytes(other)
    app.JOB.update(log=[])
    code, detail = run(app.job_swap_folder, str(folder))
    kept = sorted(p.name for p in app.SWAP_LIB.glob('*/*/SARC*'))
    check(code == 'done' and kept == ['SARC0002'], 'A5 job_swap_folder with a cut and a good save: only the good one joins the list',
          (code, kept))
    if OLD is not None:
        shutil.rmtree(app.SWAP_LIB, ignore_errors=True)
        with with_money(OLD):
            code, detail = run(app.job_swap_folder, str(folder))
        kept = sorted(p.name for p in app.SWAP_LIB.glob('*/*/SARC*'))
        check(code == 'done' and kept == ['SARC0001', 'SARC0002'], 'A5 control: 0.3.1 put the cut save in the list too', (code, kept))
    shutil.rmtree(app.SWAP_LIB, ignore_errors=True)

    # A6 unlock_slots: a cut save that GarlicSaves gives back is tried 3 times, as one that stays locked, then shown locked
    def unlock(gives, tag):
        sess = TMP / ('a6-' + tag)
        img = sess / 'lib' / SLOT_FILE
        img.parent.mkdir(parents=True)
        img.write_bytes(tag.encode() * 4096)          # a made-up image; its fingerprint keys the unlock cache
        UNLOCK_GIVES[:] = list(gives)
        CALLS['unlock'].clear()
        app.JOB.update(log=[])
        out = app.unlock_slots(sess, [img])
        return out, len(CALLS['unlock']), [x['m'] for x in app.JOB['log']]

    out, jobs, lines = unlock([cut] * 3, 'cut')
    retries = sum('retrying on another worker' in m for m in lines)
    check(len(out) == 1 and out[0]['locked'] is True and jobs == 3 and retries == 2 and not list(app.UNLOCKED.glob('*')),
          'A6 unlock_slots, a cut save from every job: 3 GarlicSaves jobs in all (2 retries, as for a save that stays locked), '
          'then shown locked; nothing cached', (len(out), out and out[0]['locked'], jobs, retries))
    out, jobs, lines = unlock([cut, own], 'once')
    # 2026-12-10: a slot's rows are the editor's scan (app.scan_save: money.scan's rows and the exploration pack's, which
    # only that scan asks for); the other rows are still money.scan's own, row for row
    own_rows = app.scan_save(own, app.money_policy())['items']
    check(len(out) == 1 and out[0]['locked'] is False and jobs == 2 and out[0]['items'] == own_rows
          and [i for i in own_rows if i['kind'] not in money.EXPLORE_KINDS] == money.scan(own)['items'],
          'A6 unlock_slots, a cut save and then a good one: the good one from the 2nd job, editable', (len(out), jobs))
    if OLD is not None:
        with with_money(OLD):
            out, jobs, lines = unlock([cut], 'old')
        check(len(out) == 1 and out[0]['locked'] is False and jobs == 1 and len(out[0]['items']) > 0,
              'A6 control: 0.3.1 took the cut save from the 1st job and made it editable', (len(out), jobs))


# ================= main =================
def main():
    print('C code', flush=True)
    try:
        t_code()
    except Exception:
        check(False, 'C raised', traceback.format_exc()[-1500:])
    if OLD is None:
        skip('controls', 'no 0.3.1 backup at backups\\before-0.3.2\\engine\\money.py')
    print('P census of the saves on this PC (only read)', flush=True)
    # the editor's config.json (its GarlicSaves key) is never opened: first in a temp folder where an opened config.json
    # would count as a save, then on this PC
    canary = TMP / 'canary'
    (canary / 'sub').mkdir(parents=True)
    for name in ('config.json', 'sub/CONFIG.JSON', 'sub/SARC0001'):
        (canary / name).write_bytes(b'JSAV' + bytes(60))
    seen = {'opened': [], 'unopened': []}
    c_saves, c_stats, c_copies = census([('temp folder', canary)], seen)
    if not check(c_copies == 1 and seen['opened'] == ['SARC0001'] and sorted(seen['unopened']) == ['CONFIG.JSON', 'config.json'],
                 'P a file named config.json is never opened (temp folder: config.json and CONFIG.JSON start with JSAV and '
                 'are not read; SARC0001 is)', (c_copies, seen)):
        skip('P T D A', 'the folders on this PC are not walked while a config.json could be opened')
        return {}
    seen = {'opened': [], 'unopened': []}
    saves, stats, copies = census(seen=seen)
    print('  config.json files left unopened on this PC: %d' % len(seen['unopened']), flush=True)
    check(seen['opened'] and not [n for n in seen['opened'] if n.lower() in UNOPENED],
          'P no config.json opened on this PC (%d files opened)' % len(seen['opened']))
    game = []
    try:
        game = t_census(saves, copies)
    except Exception:
        check(False, 'P raised', traceback.format_exc()[-1500:])
    if not game:
        skip('T D A', 'no save on this PC that ends as the game writes a save')
        return stats
    for name, fn in (('T truncation', lambda: t_truncation(game)), ('D the end damaged, nothing cut', lambda: t_damaged(game)),
                     ('A app.py with a cut save', lambda: t_app(game))):
        print(name, flush=True)
        t1 = time.monotonic()
        try:
            fn()
        except Exception:
            check(False, '%s raised' % name, traceback.format_exc()[-1500:])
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
            check(not changed, 'the %d files read on this PC are as they were (size and time)' % len(stats), changed)
        if KEEP:
            print('kept: %s' % TMP)
        else:
            shutil.rmtree(TMP, ignore_errors=True)
    print('%d/%d passed, %d skipped (%.0f s)' % (len(PASSED), len(PASSED) + len(FAILED), len(SKIPPED), time.monotonic() - T0))
    sys.exit(1 if FAILED else 0)
