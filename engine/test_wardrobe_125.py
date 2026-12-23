# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these lines and every other credit in this file.
"""1.2.5 (2026-12-15): "All clothing" and two Save Garage fixes by NotHGM (GPL-3.0, https://github.com/NotHGM/save-garage).

  A  Save Garage 1.57.0 ("Lucia's piercings kept coming back", vitherenegade): its Add everything leaves out the shop's face
     piercings, the catalogue's piercings in the MAIN list (kind 'piercing', list 1: !(e.k === 'piercing' && e.l === 1) in
     its ui/app.js wdBulkOK). Our "All clothing" writes wardrobe-list rows only, from unlocks.json: pinned here that the
     list holds none of those, so that rule leaves out nothing of ours (its 18 + 5 piercings are the game's own
     wardrobe-list ones, list 4, which Save Garage's Add everything keeps adding).
  W  Save Garage 1.58.0 (items.py WORN NOW, olireed): a garment (catalogue kind 'clothing') the outfit the character has
     on holds and the character doesn't own is left out of "All clothing" (money._ward_want, worn_kits). On the saves on
     this PC, read only:
       W1 the list is 1.2.4's (money.py of release 1.2.4, the control) with exactly those pieces taken out, in its order;
       W2 every piece left out is SG clothing, among the outfit's kits, not owned; nothing else is left out;
       W3 the Unlocks row: value as 1.2.4's, max less the pieces left out;
       W4 the rows added are 1.2.4's rows byte for byte (same seeded guids): with nothing left out the same call, with
          pieces left out 1.2.4 adding exactly the other pieces (its picked path);
       W5 money.patch of "All clothing" for every character: the file is 1.2.4's money.patch of the same pieces picked,
          byte for byte (same seeded guids); it loads (money.scan), the row reads full, no left-out piece is owned.
Nothing is written to disk, nothing is sent anywhere. config.json and .secrets folders are never opened.
Run: python -I -B -X utf8 engine/test_wardrobe_125.py          (W on a sample of the saves, W5 on up to 8)
     python -I -B -X utf8 engine/test_wardrobe_125.py --all    (every save; W5 on every save with pieces left out)"""
import hashlib
import importlib.util
import json
import os
import random
import sys
import time
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
import money  # noqa: E402
from sgx import itemcatalog  # noqa: E402

PASS, FAIL, SKIP = [], [], []
ALL = '--all' in sys.argv[1:]
T0 = time.time()
M32 = 0xffffffff
# the control: money.py as released in 1.2.4 (its wardrobe code; the backup kept before the 1.2.5 edits)
REL_CANDIDATES = [ROOT / 'backups' / 'before-1.2.5' / 'f125-wardrobe' / 'engine' / 'money.py',
                  Path.home() / 'Desktop' / 'gta6-save-editor-main' / 'backups' / 'before-1.2.5' / 'f125-wardrobe' / 'engine' / 'money.py']


def check(ok, name, detail=''):
    (PASS if ok else FAIL).append(name)
    if not ok:
        print('FAIL', name, str(detail)[:300])


def load_rel_money():
    for p in REL_CANDIDATES:
        if p.is_file():
            m = importlib.util.module_from_spec(importlib.util.spec_from_loader('money_rel_124', loader=None))
            m.__file__ = str(HERE / 'money.py')            # this tree's data (unlocks.json ...)
            exec(compile(p.read_text('utf-8'), str(p), 'exec'), m.__dict__)
            return m
    return None


REL = load_rel_money()


def saves():
    """(sha1, path) of each distinct save on this PC, found the way test_collect_guard.py finds them."""
    roots = [Path.home() / 'GTA6SaveEditor', Path.home() / 'Documents' / 'GTA VI Saves', HERE / 'testdata']
    seen = set()
    for root in roots:
        for dp, _, fn in os.walk(root):
            if '.secrets' in dp:
                continue
            for f in sorted(fn):
                p = Path(dp) / f
                try:
                    if f == 'config.json' or p.stat().st_size < 100000 or p.open('rb').read(4) != b'JSAV':
                        continue
                    b = p.read_bytes()
                except OSError:
                    continue
                h = hashlib.sha1(b).hexdigest()
                if h not in seen:
                    seen.add(h)
                    yield h, p


def seeded(n):
    money._RNG = random.Random(n)
    REL._RNG = random.Random(n)


# ---------------------------------------------------------------- A
print('A  Save Garage 1.57.0: the shop face piercings (main list)', flush=True)
CAT = {int(e['id'], 16): e for e in itemcatalog.ITEMS}
MAIN_PIERCINGS = {h for h, e in CAT.items() if e['k'] == 'piercing' and e['l'] == 1}
check(len(MAIN_PIERCINGS) == 28 and all(CAT[h]['c'] == 'L' for h in MAIN_PIERCINGS),
      'A1 Save Garage\'s catalogue has the 28 main-list face piercings, all Lucia\'s', len(MAIN_PIERCINGS))
WARD = money.unlocks()['wardrobe']
for n, who, np_ in (('0', 'Lucia', 18), ('1', 'Jason', 5)):
    ids = [i & M32 for i, _ in WARD[n]]
    pier = [i for i in ids if (CAT.get(i) or {}).get('k') == 'piercing']
    check(not set(ids) & MAIN_PIERCINGS, 'A2 %s: "All clothing" holds none of the main-list face piercings' % who)
    check(len(pier) == np_ and all(CAT[i]['l'] == 4 for i in pier),
          'A3 %s: its %d piercings are wardrobe-list ones (list 4), which Save Garage 1.57.0 keeps adding' % (who, np_), len(pier))
    check(all(s & M32 == money.joaat('slotid_wardrobe_piercing') for i, s in WARD[n] if (i & M32) in pier),
          'A4 %s: they sit at slotid_wardrobe_piercing, as wardrobe rows' % who)

# ---------------------------------------------------------------- W
print('W  Save Garage 1.58.0: pieces of the outfit worn now', flush=True)
CLOTHING = money._sg_clothing()
check(CLOTHING == frozenset(h for h, e in CAT.items() if e['k'] == 'clothing') and len(CLOTHING) > 4000,
      'W0 money._sg_clothing is the catalogue\'s clothing', len(CLOTHING))
check(money._ward_want(0, set()) == money._ward_want(0, set(), frozenset()) and
      (REL is None or money._ward_want(1, set()) == [x for x in REL._ward_want(1, set()) if not money._is_vest(*x)]),
      'W0 no outfit worn (or not read): the list is 1.2.4\'s, less the vests not owned (2026-12-18, ONE VEST ROW)')
if REL is None:
    SKIP.append('W1-W5: no 1.2.4 control money.py (%s)' % REL_CANDIDATES[0])
    print('SKIP', SKIP[-1])

n_saves = n_looked = n_aff = 0
aff_char = {0: 0, 1: 0}
left_total = {0: 0, 1: 0}
patch_todo = []
for k, (h, p) in enumerate(saves()):
    n_saves += 1
    if REL is None or (not ALL and k % 6):
        continue
    b = p.read_bytes()
    try:
        ents, secs, *_ = money._load(b)
        invs = money._invs(secs[money._sec(ents, money.SEC_INV)])
    except Exception:                                   # a save this editor does not read: not part of this test
        continue
    n_looked += 1
    worn = money.worn_kits(ents, secs)
    any_left = False
    for nth in (0, 1):
        root = money._wardrobe_root(invs[nth]) if nth < len(invs) else None
        if root is None:
            continue
        have = money._wardrobe_owned(invs[nth], root)
        old, new = REL._ward_want(nth, have), money._ward_want(nth, have, worn[nth])
        # 2026-12-18 (Save Garage 1.64.0 ONE VEST ROW): and every body armour vest the character does not own
        left = [(i, s) for i, s in old if i not in have and ((i & M32) in worn[nth] and (i & M32) in CLOTHING or money._is_vest(i, s))]
        if new != [x for x in old if x not in left]:
            check(False, 'W1 the list is 1.2.4\'s less the worn pieces and the vests not owned', (h[:8], nth))
        if any(not ((i & M32) in CLOTHING and (i & M32) in worn[nth] or money._is_vest(i, s)) or i in have for i, s in set(old) - set(new)):
            check(False, 'W2 only unowned SG clothing of the worn outfit and unowned vests are left out', (h[:8], nth))
        if left:
            any_left = True
            aff_char[nth] += 1
            left_total[nth] += len(left)
    # W3: the Unlocks rows, as scan() makes them
    r_new = [x for x in money.unlock_items(invs, {}, worn) if x['kind'] == 'wardrobe']
    r_old = [x for x in REL.unlock_items(invs, {}) if x['kind'] == 'wardrobe']
    ok3 = len(r_new) == len(r_old)
    for a, o in zip(r_new, r_old):
        root = money._wardrobe_root(invs[a['inv']])
        have = money._wardrobe_owned(invs[a['inv']], root)
        nl = len(REL._ward_want(a['inv'], have)) - len(money._ward_want(a['inv'], have, worn[a['inv']]))
        ok3 = ok3 and a['value'] == o['value'] and a['max'] == o['max'] - nl and {**a, 'max': 0} == {**o, 'max': 0}
    if not ok3:
        check(False, 'W3 the Unlocks row: value as 1.2.4, max less the pieces left out', h[:8])
    # W4: the rows written, byte for byte
    txt = secs[money._sec(ents, money.SEC_INV)]
    for nth in (0, 1):
        root = money._wardrobe_root(invs[nth]) if nth < len(invs) else None
        if root is None:
            continue
        have = money._wardrobe_owned(invs[nth], root)
        new_items = {i for i, _ in money._ward_want(nth, have, worn[nth])}
        used = money._used_guids(invs)
        seeded(k)
        t_new, c_new = money._add_wardrobe(txt, nth, None, set(used), worn[nth])
        if new_items == {i for i, _ in REL._ward_want(nth, have)}:
            seeded(k)
            t_old, c_old = REL._add_wardrobe(txt, nth, None, set(used))
        else:
            picks = frozenset(j for j, (i, _) in enumerate(WARD[str(nth)]) if i in new_items)
            seeded(k)
            t_old, c_old = REL._add_wardrobe(txt, nth, picks, set(used))
        if (t_new, c_new) != (t_old, c_old):
            check(False, 'W4 the rows added are 1.2.4\'s byte for byte', (h[:8], nth))
    if any_left:
        n_aff += 1
        patch_todo.append((h, p))
    PASS.append('W1-W4 save %s' % h[:8])

print('  %d saves found, %d looked at; %d with pieces left out (Lucia %d, Jason %d; pieces: Lucia %d, Jason %d)'
      % (n_saves, n_looked, n_aff, aff_char[0], aff_char[1], left_total[0], left_total[1]), flush=True)

# W5: the whole edit, money.patch
for k, (h, p) in enumerate(patch_todo if ALL else patch_todo[:8]):
    b = p.read_bytes()
    info = money.scan(b)
    rows = [x for x in info['items'] if x['kind'] == 'wardrobe']
    ents, secs, *_ = money._load(b)
    invs = money._invs(secs[money._sec(ents, money.SEC_INV)])
    worn = money.worn_kits(ents, secs)
    ch_new = [{'src': 'wardrobe', 'inv': x['inv'], 'idx': 0, 'value': x['value'], 'newValue': x['max']} for x in rows if x['value'] < x['max']]
    ch_old, left = [], {}
    for x in rows:
        nth = x['inv']
        have = money._wardrobe_owned(invs[nth], money._wardrobe_root(invs[nth]))
        want = {i for i, _ in money._ward_want(nth, have, worn[nth]) if i not in have}
        left[nth] = {i for i, _ in REL._ward_want(nth, have) if i not in have} - want
        picks = [j for j, (i, _) in enumerate(WARD[str(nth)]) if i in want]
        if picks:
            ch_old.append({'src': 'wardrobe', 'inv': nth, 'idx': 0, 'value': x['value'], 'newValue': x['value'] + len(picks), 'pick': picks})
    seeded(1000 + k)
    out_new, _ = money.patch(b, ch_new)
    seeded(1000 + k)
    out_old, _ = REL.patch(b, ch_old)
    check(out_new == out_old, 'W5 save %s: money.patch "All clothing" = 1.2.4\'s patch of the same pieces, byte for byte' % h[:8])
    try:
        again = money.scan(out_new)
        e2, s2, *_ = money._load(out_new)
        i2 = money._invs(s2[money._sec(e2, money.SEC_INV)])
        ok = True
        for x in (y for y in again['items'] if y['kind'] == 'wardrobe'):
            own = money._wardrobe_owned(i2[x['inv']], money._wardrobe_root(i2[x['inv']]))
            ok = ok and x['value'] == x['max'] and not (left[x['inv']] & own)
        check(ok and len(out_new) > len(b), 'W5 save %s: the edited save loads, its rows read full, no left-out piece is owned' % h[:8])
    except Exception as e:
        check(False, 'W5 save %s: the edited save loads' % h[:8], repr(e))

print('%d passed, %d failed, %d skipped (%.0f s)' % (len(PASS), len(FAIL), len(SKIP), time.time() - T0))
sys.exit(1 if FAIL else 0)
