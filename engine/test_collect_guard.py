"""All collectibles leaves Wyman's cars and the locked scan keys to the game (2026-12-10, the owner with Whiteshark:
"the wynants cars need also to be excluded"; engine/money.py: _coll_guard, _coll_gate, _coll_open, collectible_items,
_apply_collectibles). Uses saves on this PC read only; nothing is written back, nothing is sent anywhere.
Run: python -I engine/test_collect_guard.py          (a sample of the saves, about a minute)
     python -I engine/test_collect_guard.py --all    (every save, slow)"""
import hashlib
import importlib.util
import os
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
import money  # noqa: E402
import app  # noqa: E402
import explore_trials as xt  # noqa: E402
import test_pins  # noqa: E402
from sgx import collectibles2 as c2, featurelib as fl  # noqa: E402

PASS, FAIL = [], []
ALL = '--all' in sys.argv[1:]
T0 = time.time()
M32 = 0xffffffff
REL_MONEY_PY = test_pins.BASE / 'money.py'             # 0.8.6, the last published engine: the control


def check(ok, name, detail=''):
    (PASS if ok else FAIL).append(name)
    if not ok:
        print('FAIL', name, str(detail)[:300])


def raised(fn, *args):
    try:
        fn(*args)
    except Exception as e:
        return type(e).__name__, str(e), e
    return 'none', None, None


def load_rel_money():
    """0.8.6's money.py as a module of its own, with this tree's data (as engine/test_tail_check.py loads it)."""
    m = importlib.util.module_from_spec(importlib.util.spec_from_loader('money_rel_collect', loader=None))
    m.__file__ = str(HERE / 'money.py')
    exec(compile(REL_MONEY_PY.read_text('utf-8'), str(REL_MONEY_PY), 'exec'), m.__dict__)
    return m


REL = load_rel_money() if REL_MONEY_PY.is_file() else None


def saves():
    """(sha1, path) of each distinct save on this PC, found the way test_explore_trials.py finds them."""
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


def tables(b):
    ents, secs, *_ = money._load(b)
    return ents, secs, money._collectibles(secs[money._sec(ents, money.SEC_COLL)])


def entries(tabs):
    """{(table, key): (time, flags, count, turned in)} of every entry, by its key (a key is in a table once)."""
    out = {}
    for name in ('U', 'I'):
        t = tabs[name]
        for n, k in enumerate(t[money.K_CKEYS]):
            out[(name, k & M32)] = (t[money.K_CTIME][n], t[money.K_CFLAGS][n],
                                    t[money.K_CCOUNT][n] if name == 'I' else None, t[money.K_CX][n] if name == 'I' else None)
    return out


# A. the two lists
SCANS, WYMAN = money._coll_guard()
check(len(SCANS) == 146 and len(WYMAN) == 5 and not SCANS & WYMAN, 'the lists: 146 scan keys, 5 Wyman cars, none in both',
      (len(SCANS), len(WYMAN)))
check(SCANS == {k & M32 for k in c2.SCAN146} and WYMAN == {k & M32 for k in c2.WYMAN.values()},
      "the lists are Save Garage's (SCAN146, WYMAN)")
check(WYMAN == {money.joaat('wyman%svehicle' % c) & M32 for c in ('kitcar', 'mamba', 'riata', 'transgressor', 'deviant')},
      "Wyman's five cars are wyman<car>vehicle: kitcar, mamba, riata, transgressor, deviant")
SHELLS, WATCHES = money.COLL_SHELLS, money.COLL_HIDEOUT_WATCHES
LEFT = WYMAN | SHELLS | WATCHES                         # never marked by the editor, gate open or not
check(len(SHELLS) == 15 and len(WATCHES) == 8 and len(SCANS | LEFT) == 146 + 5 + 15 + 8,
      'the lists: 15 wreck shells and 8 hideout watches, none of them in another list', (len(SHELLS), len(WATCHES)))
# Save Garage 1.56.0's WYMAN_SHELLS_ALL, copied from its collectibles2.py as literals (review, 2026-12-11: an older
# engine/sgx has no such list, and falling back to the list under test compared it with itself)
SG_SHELLS = (0x19bdda73, 0x572e80f9, 0x0860b7b9, 0x6c6cab75, 0xe821aa64, 0x459290fb, 0xf6181328, 0xd2637ee8,
             0xa0159a4d, 0x50c8c888, 0x33c441b0, 0xcefaf090, 0x53c7ad65, 0xb02ce62e, 0xabd9fea9)
check(len(set(SG_SHELLS)) == 15 and SHELLS == set(SG_SHELLS)
      and (not hasattr(c2, 'WYMAN_SHELLS_ALL') or SHELLS == {k & M32 for k in c2.WYMAN_SHELLS_ALL})
      and WATCHES == {c2.WATCHES[w] & M32 for w in (
    'crowex013', 'crowex009', 'crowex011', 'blancgiroux011', 'crowex005', 'novak006', 'blancgiroux010', 'blancgiroux012')},
      "the shells are Save Garage's WYMAN_SHELLS_ALL (1.55.0 on; pinned here, and its own list where engine/sgx has it), the watches its HIDEOUT_WATCHES")
check(not (SCANS | LEFT) & {k & M32 for k in money.COLL_SKIP}, 'none of them is in COLL_SKIP')
check(REL is not None, "0.8.6's money.py is there for the control", REL_MONEY_PY)

# B. saves on this PC
m = xt._mods()
found_saves = sorted(saves())
# gate shut with some held / gate open with something to add / gate open, all found / gate shut, none held
WANT = {'held': 4, 'open': 3, 'full': 1, 'none': 1}
got = {k: 0 for k in WANT}
looked = tested = controls = partial = 0
sim = None                                              # a tested save with scan keys and Wyman cars still open (for C)

for h, p in found_saves:
    if not ALL and all(got[k] >= WANT[k] for k in WANT):
        break
    b = p.read_bytes()
    try:
        ents, secs, tabs = tables(b)
    except Exception:
        continue
    looked += 1
    t = h[:8]
    found, findable = money._coll_count(tabs)
    gate_open, waiting = money._coll_gate(ents, secs)
    ent0 = entries(tabs)
    open_scans = sum(1 for (n, k), v in ent0.items() if k in SCANS and not v[1])
    open_wyman = sum(1 for (n, k), v in ent0.items() if k in WYMAN and not v[1])
    open_shells = sum(1 for (n, k), v in ent0.items() if k in SHELLS and not v[1])
    open_watches = sum(1 for (n, k), v in ent0.items() if k in WATCHES and not v[1])
    open_left = open_wyman + open_shells + open_watches
    held = open_left + (0 if gate_open else open_scans)
    group = ('open' if found < findable else 'full') if gate_open else 'held' if held else 'none'
    if not ALL and got[group] >= WANT[group]:
        continue
    try:
        scan0 = money.scan(b)
    except Exception:
        continue                                        # a save the editor does not read: not this test's
    got[group] += 1
    tested += 1

    # B1. the gate is Save Garage's, and the row
    g = xt._gate(m, b)
    check(gate_open == (g['open'] is True) and waiting == [w for w in g['waitingFor'] if w in ('story', 'wyman')],
          "%s: the gate is Save Garage's scan gate" % t, (gate_open, waiting, g['open'], g['waitingFor']))
    check(not (gate_open and open_wyman), "%s: an open gate means Wyman's five cars are collected" % t, open_wyman)
    rows = money.collectible_items(ents, secs)
    row = rows[0] if len(rows) == 1 else {}
    check(row.get('value') == found and row.get('max') == findable - held and row.get('max', -1) >= found,
          '%s: the row: value = found, max = every one less those left to the game' % t, (row, found, findable, held))
    if held:
        check(row.get('held') == held and row.get('heldScans') == (0 if gate_open else open_scans)
              and row.get('heldShells') == open_shells and row.get('heldWatches') == open_watches
              and row['held'] - row['heldScans'] - row['heldShells'] - row['heldWatches'] == open_wyman
              and row.get('waiting') == waiting and (waiting or gate_open),
              "%s: some are left to the game: the row says how many of each and what the scans wait for" % t, row)
        if sim is None and open_scans and open_wyman:
            sim = (t, b)
    else:
        check('held' not in row and 'heldScans' not in row and 'waiting' not in row,
              '%s: none left to the game: no held, no heldScans, no waiting' % t, row)
    in_scan = [x for x in scan0['items'] if x.get('kind') == 'collect']
    check(in_scan == rows, "%s: money.scan gives that row" % t, in_scan)
    # "What this save holds" (Swap, Friends) counts every collectible, also the ones left to the game: found of all, as 0.8.6
    summ = (app.save_summary(b).get('progress') or {}).get('collectibles')
    check(summ == {'v': found, 'max': findable}, '%s: "What this save holds" still says found of every collectible' % t, summ)
    if REL is not None:
        old = REL.collectible_items(ents, secs)
        check(len(old) == 1 and old[0]['value'] == found and old[0]['max'] == findable, '%s: 0.8.6 counted every one' % t, old)
        if not held:
            check(rows == old, "%s: none left to the game: the row is 0.8.6's" % t, (rows, old))

    if row.get('value') is None or row['value'] >= row['max']:
        continue
    ch = {'src': 'collect', 'inv': 0, 'idx': 0, 'value': row['value'], 'newValue': row['max']}

    # B2. all of them: every one the editor may mark, and not one of the others
    try:
        out, log = money.patch(b, [ch])
    except Exception as e:
        check(False, '%s: All collectibles works' % t, '%s %s' % (type(e).__name__, e))
        continue
    ents1, secs1, tabs1 = tables(out)
    ent1 = entries(tabs1)
    check(set(ent1) == set(ent0), '%s: the same entries after' % t)
    wy = [hex(k) for (n, k) in ent0 if k in LEFT and ent1[(n, k)] != ent0[(n, k)]]
    check(not wy, "%s: not one of Wyman's cars, their shells or the hideout watches is touched" % t, wy)
    sc = [hex(k) for (n, k) in ent0 if k in SCANS and ent1[(n, k)] != ent0[(n, k)]]
    if gate_open:
        left = [hex(k) for (n, k) in ent1 if k in SCANS and not ent1[(n, k)][1]]
        check(not left, '%s: gate open: every scan key is found after' % t, left[:5])
    else:
        check(not sc, '%s: gate shut: not one scan key is touched' % t, sc[:5])
    skip = {k & M32 for k in money.COLL_SKIP}
    rest = [hex(k) for (n, k) in ent1 if k not in SCANS and k not in LEFT and k not in skip and not ent1[(n, k)][1]]
    check(not rest, '%s: every other collectible is found after (not the ones left to the game)' % t, rest[:5])
    f1, n1 = money._coll_count(tabs1)
    row1 = (money.collectible_items(ents1, secs1) or [{}])[0]
    check(f1 == row['max'] and n1 == findable and row1.get('value') == row1.get('max') == row['max']
          and row1.get('held') == row.get('held') and row1.get('waiting') == row.get('waiting'),
          '%s: after: the row is at its max, with the same number left to the game' % t, row1)
    cl = [x for x in log if x.get('what') == 'collectibles']
    check(len(cl) == 1 and cl[0].get('added') == row['max'] - row['value'] and cl[0].get('held', 0) == held,
          '%s: the log: how many were added, how many left' % t, cl)
    check(xt._facts(m, out) == xt._facts(m, b), "%s: story percent and Wyman's cars are as before" % t)
    ids0, ids1 = [e[0] for e in ents], [e[0] for e in ents1]
    moved = [hex(ids0[n] & M32) for n in range(len(ids0)) if secs[n] != secs1[n]] if ids0 == ids1 else ['order']
    stat = money.SEC_STAT & M32
    ok_secs = {money.SEC_COLL & M32} | (set() if held else {stat})
    check(ids0 == ids1 and set(int(x, 16) for x in moved if x != 'order') <= ok_secs and 'order' not in moved,
          '%s: only the collectibles change%s' % (t, '' if held else ' (and the checklist lines, all being found)'), moved)
    try:
        money.scan(out)
        check(True, '%s: the editor reads the result' % t)
    except Exception as e:
        check(False, '%s: the editor reads the result' % t, e)
    # a page that still holds 0.8.6's max asks for more: the same result, never more
    try:
        out_over = money.patch(b, [dict(ch, newValue=findable)])[0]
        check(out_over == out, "%s: asked for 0.8.6's max: the same bytes, nothing more" % t)
    except Exception as e:
        check(False, "%s: asked for 0.8.6's max: works" % t, '%s %s' % (type(e).__name__, e))
    cls, code, e = raised(money.patch, b, [dict(ch, value=row['value'] + 1)])
    check(isinstance(e, money.SaveError) and code == 'stale_item', '%s: a stale value: stale_item' % t, (cls, code))

    # B3. the control: 0.8.6 on the same save marked them; for all the others both write the same
    if REL is not None:
        try:
            out0 = REL.patch(b, [dict(ch, newValue=findable)])[0]
        except Exception as e:
            out0 = None
            check(False, '%s: control: 0.8.6 All collectibles works' % t, '%s %s' % (type(e).__name__, e))
        if out0 is not None:
            controls += 1
            ent_old = entries(tables(out0)[2])
            marked = sum(1 for (n, k) in ent0 if (k in SCANS or k in LEFT) and not ent0[(n, k)][1] and ent_old[(n, k)][1])
            if held:
                check(marked == open_scans + open_left and marked >= held,
                      "%s: control: 0.8.6 marked the %d entries that are left alone now" % (t, held),
                      (marked, open_scans, open_left))
            else:
                check(out0 == out, '%s: none left to the game: byte for byte what 0.8.6 wrote' % t)
            diff = [hex(k) for (n, k) in ent1 if ent1[(n, k)] != ent_old[(n, k)] and not (k in LEFT or (k in SCANS and not gate_open))]
            check(not diff, '%s: every collectible that is added is written as 0.8.6 wrote it' % t, diff[:5])

    # B4. some of them: exactly that many, the first ones the editor may mark, none of the others
    if row['max'] - row['value'] >= 3:
        partial += 1
        try:
            out3, log3 = money.patch(b, [dict(ch, newValue=row['value'] + 3)])
            ent3 = entries(tables(out3)[2])
            new3 = [(n, k) for (n, k) in ent0 if ent3[(n, k)] != ent0[(n, k)]]
            first = [(n, tabs[n][money.K_CKEYS][i] & M32) for n, i in money._coll_open(tabs, gate_open)[:3]]
            check(len(new3) == 3 and sorted(new3) == sorted(first) and not [1 for n, k in new3 if k in LEFT or (k in SCANS and not gate_open)],
                  '%s: 3 more: exactly 3, the first three the editor may mark' % t, new3)
        except Exception as e:
            check(False, '%s: 3 more works' % t, '%s %s' % (type(e).__name__, e))

# C. the gate itself, made up on a real save that has scan keys and Wyman cars still open (in memory only): a gate that
#    cannot be read, or answers in another shape, counts as shut; a gate shut by the story alone; and even a gate that
#    says "open" never lets one of Wyman's cars be marked.
check(sim is not None, 'C. a tested save has scan keys and Wyman cars still open')
if sim is not None:
    t, b = sim
    ents, secs, tabs = tables(b)
    ent0 = entries(tabs)
    found, findable = money._coll_count(tabs)
    open_scans = sum(1 for (n, k), v in ent0.items() if k in SCANS and not v[1])
    open_wyman = sum(1 for (n, k), v in ent0.items() if k in WYMAN and not v[1])
    open_shells = sum(1 for (n, k), v in ent0.items() if k in SHELLS and not v[1])
    open_watches = sum(1 for (n, k), v in ent0.items() if k in WATCHES and not v[1])
    open_left = open_wyman + open_shells + open_watches
    real_gate = c2.scan_gate
    asked = []                                        # 2026-12-11: the gate each call asks for (Save Garage 1.57.0 has two)

    def boom(tabs, st, category='scantargets'):
        asked.append(category)
        raise KeyError('made up')

    def says(x):
        def fake(tabs, st, category='scantargets'):
            asked.append(category)
            return dict(x)
        return fake

    for label, fake, want_open, want_wait in (
            ('cannot be read', boom, False, []),
            ('answers open: 1 (not True)', says({'open': 1, 'waitingFor': []}), False, []),
            ('is shut by the story alone', says({'open': False, 'waitingFor': ['story']}), False, ['story']),
            ('says open', says({'open': True, 'waitingFor': []}), True, [])):
        c2.scan_gate = fake
        try:
            gate = money._coll_gate(ents, secs)
            row = money.collectible_items(ents, secs)[0]
            out = money.patch(b, [{'src': 'collect', 'inv': 0, 'idx': 0, 'value': row['value'], 'newValue': row['max']}])[0]
            ent1 = entries(tables(out)[2])
        except Exception as e:
            check(False, 'C. %s, a gate that %s: works' % (t, label), '%s %s' % (type(e).__name__, e))
            continue
        finally:
            c2.scan_gate = real_gate
        want_held = open_left + (0 if want_open else open_scans)
        check(gate == (want_open, want_wait), 'C. %s, a gate that %s: counts as %s' % (t, label, 'open' if want_open else 'shut'), gate)
        check(row.get('held') == want_held and row.get('heldScans') == (0 if want_open else open_scans)
              and row.get('waiting') == want_wait and row['max'] == findable - want_held,
              'C. %s, a gate that %s: the row holds back %d' % (t, label, want_held), row)
        wy = [hex(k) for (n, k) in ent0 if k in LEFT and ent1[(n, k)] != ent0[(n, k)]]
        check(not wy, "C. %s, a gate that %s: not one of Wyman's cars is touched" % (t, label), wy)
        if want_open:
            left = [hex(k) for (n, k) in ent1 if k in SCANS and not ent1[(n, k)][1]]
            check(not left and open_scans, 'C. %s, a gate that %s: every scan key is found after' % (t, label), left[:5])
        else:
            sc = [hex(k) for (n, k) in ent0 if k in SCANS and ent1[(n, k)] != ent0[(n, k)]]
            check(not sc, 'C. %s, a gate that %s: not one scan key is touched' % (t, label), sc[:5])
    check(c2.scan_gate is real_gate, "C. Save Garage's own gate is back in place")
    # 2026-12-11: Save Garage 1.57.0's default gate ('scantargets') opens on the story alone; ours waits for Wyman too
    check(asked and set(asked) == {'unidentified'} and c2.GATE_NEEDS['unidentified'] == ('story', 'wyman'),
          "C. every gate asked is Save Garage's 'unidentified' one: the story and Wyman's five cars", sorted(set(asked)))

if not ALL:
    check(got['held'] >= 1, 'the sample has a save with the gate shut and some left to the game', got)
    check(got['open'] >= 1, 'the sample has a save with the gate open and collectibles still to add', got)
check(controls >= 1 or REL is None, 'the 0.8.6 control ran on at least 1 save', controls)
check(partial >= 1, '"3 more" was tried on at least 1 save', partial)

print('  (%d distinct saves found, %d looked at, %d tested%s: %d gate shut with some left to the game, %d gate open with '
      'some to add, %d gate open and all found, %d gate shut with none left; %d with the 0.8.6 control; %.0f s)'
      % (len(found_saves), looked, tested, ' (--all)' if ALL else '', got['held'], got['open'], got['full'], got['none'],
         controls, time.time() - T0))
print('%d passed, %d failed' % (len(PASS), len(FAIL)))
sys.exit(1 if FAIL else 0)
