# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
"""My Scooter Bros App Cars (2026-12-08, owner: "make it work in game ... when we swap, it swaps the cars inside").
On the test saves in testdata/vehicles, exactly what the page sends (one phone change: pick = new cars, swap = row guids
of the cars going out) is written with money.patch and the finished save is read again:
  - a list with room: 3 swaps + 2 adds -> +2 cars, the 3 gone, all 5 new in, every other car the same;
  - a full list (40/40): 3 swaps -> still 40, the 3 gone, the 3 new in; an add with no swap is refused (phone_full);
  - a list over 40 (41): 0.8.5e (the owner, 2026-12-09: "im switching cars also nothing is working!") a swap puts the
    new car into the row of the car it replaces (the end of the list is past the 40th row the game keeps): every other
    car keeps its row, the registry stays in row order; swapping the 41st, or 2 in for 1 out, is refused (phone_full);
    a Remove in the same Prepare brings the list to 40 and the new car simply goes at the end;
  - the finished save reads again, and a second Swap on it works too (the list the page shows next time).
0.8.5 (the owner's PS5, 2026-12-09: "Hauners Brigade is not there even tho it shows in app in tool"): the game keeps
only the first 40 rows of the list (neon_vehicles.PS5_ROWS_PROOF), so
  - my_cars gives each car its row and cut (row 40 and on: not in the game), and the game's own names;
  - Remove (the page's garagemove change with swap and no moves) takes cars out: on the 41-row save04 one car out
    brings the cut car into the first 40; a car without a build goes too; Remove and Add in one Prepare fill to 40;
  - every save with a car on its list has the garagemove row; taking out every car a character drives is refused.
Read only: everything stays in memory.
Run: python engine\\test_scooter.py"""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import money                      # noqa: E402
import neon_vehicles as nv        # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
SAVE = lambda n: os.path.join(HERE, 'testdata', 'vehicles', 'save0%d.dat' % n)
POL = {'phone': True, 'phone_rule': 'rows', 'phone_trials': True, 'items_max': None, 'replace': True}
passed = failed = 0


def check(ok, what):
    global passed, failed
    if ok:
        passed += 1
    else:
        failed += 1
        print('  FAIL', what, flush=True)


def mine_of(b):
    ents, secs, *_ = money._load(b)
    return nv.my_cars(nv._state(secs[money._sec(ents, money.SEC_INV)], secs[money._sec(ents, money.SEC_VEH)]),
                      secs[money._sec(ents, nv.SEC_TRACK)])


def tracked(b):
    ents, secs, *_ = money._load(b)
    return nv.drive_lists(secs[money._sec(ents, nv.SEC_TRACK)])


def drive_ok(cars):
    """0.8.3, the page's rule: never every car of a tracking list (the car a character drives) out at once."""
    out, n = [], {}
    for c in cars:
        if all(n.get(t, 0) + 1 < c['driveN'][t] for t in c['drive']):
            out.append(c)
            for t in c['drive']:
                n[t] = n.get(t, 0) + 1
    return out


def phone_row(b):
    return next((x for x in money.scan(b, POL)['items'] if x['kind'] == 'phonecars'), None)


def change(b, pick, swap):
    ph = phone_row(b)
    return {'src': 'phone', 'inv': 0, 'idx': 0, 'value': ph['value'], 'newValue': ph['value'] + len(pick) - len(swap),
            'pick': list(pick), **({'swap': list(swap)} if swap else {})}


def fresh_ids(b, n):
    off = sorted(i for i, m in nv.catalog_data()['offer'].items() if not m.get('base') and not nv.trial(m))
    owned = set(nv.owned_ids(b))
    return [i for i in off if i not in owned][:n]


def refused(b, ch, code, what):
    try:
        money.patch(b, [ch], POL)
        check(False, what + ' (written)')
    except money.SaveError as e:
        check(str(e) == code, '%s (%s)' % (what, e))


def keep_street(cars):
    """The page's rule on a full list: every car that can go out, the street cars last, one street car always kept."""
    st = [c for c in cars if c['swap'] and c['street']]
    return [c for c in cars if c['swap'] and not c['street']] + st[:-1]


def state_of(b):
    ents, secs, *_ = money._load(b)
    return nv._state(secs[money._sec(ents, money.SEC_INV)], secs[money._sec(ents, money.SEC_VEH)])


def swap_case(name, b, n_swap, n_add, pick=None):
    before = mine_of(b)
    outs = drive_ok((pick or (lambda cs: [c for c in cs if c['swap'] and not c['last']]))(before))[:n_swap]
    check(len(outs) == n_swap, '%s: %d cars can be swapped out' % (name, n_swap))
    new = fresh_ids(b, n_swap + n_add)
    out, log = money.patch(b, [change(b, new, [c['g'] for c in outs])], POL)
    after = mine_of(out)
    gone = {c['g'] for c in outs}
    check(len(after) == len(before) - n_swap + n_swap + n_add, '%s: %d -> %d cars' % (name, len(before), len(after)))
    check(not gone & {c['g'] for c in after}, '%s: the swapped cars are gone' % name)
    got = [c['id'] for c in after]
    check(all(i in got for i in new), '%s: every new car is on the list (%s)' % (name, ', '.join(new)))
    keep = [(c['g'], c['name'], c['plate'], c['where']) for c in before if c['g'] not in gone]
    check([(c['g'], c['name'], c['plate'], c['where']) for c in after][:len(keep)] == keep,
          '%s: every other car is the same, in the same order' % name)
    check(any(isinstance(x, dict) and x.get('what') == 'cars_replaced' and sorted(x.get('guids', [])) == sorted(gone) for x in log),
          '%s: the log names the swapped cars' % name)
    ph = phone_row(out)
    check(ph is not None and ph['value'] == len(after), '%s: the finished save reads again, the app count is %d' % (name, len(after)))
    # 0.8.3: a car taken out is no longer named by the game's vehicle tracking (no ghost car)
    ser = {c['g']: c for c in before}
    tr = tracked(out)
    gone_drive = [c for c in outs if c['drive']]
    check(all(len(tr.get(t, [])) == len(tracked(b).get(t, [])) - sum(t in c['drive'] for c in gone_drive) for t in ('p', 'w')),
          '%s: the tracking lists lost exactly the %d driven car(s) taken out' % (name, len(gone_drive)))
    # 0.8.3: every new car is written the game's way: bits 32, a serial of its own, a numbered record
    new_rows = [c for c in after if c['id'] in new and c['g'] not in ser]
    st2 = state_of(out)
    for c in new_rows:
        r = [i for i, g in enumerate(st2['cols']['guid']) if str(g) == c['g']][0]
        rec = st2['by_key'][st2['row_keys'][r]]
        check(st2['cols']['bits'][r] == 32 and rec['b24'] != 0
              and (st2['cols']['serial'][r] & 0xffffffff) not in nv.catalog_data()['configs']
              and not set(nv._parts_of(rec['blob'])) & nv.PLATE_TEXT_WORDS,
              '%s: %s has bits 32, a number, its own serial and no plate word' % (name, c['name']))
    # the next visit: the page lists the new save, a car on it is swapped again
    nxt = drive_ok(keep_street([c for c in after if c['g'] not in gone]))[:1]
    new2 = fresh_ids(out, 1)
    out2, _ = money.patch(out, [change(out, new2, [nxt[0]['g']])], POL)
    after2 = mine_of(out2)
    check(len(after2) == len(after) and nxt[0]['g'] not in {c['g'] for c in after2} and new2[0] in [c['id'] for c in after2],
          '%s: a second swap on the finished save works too' % name)
    return out


def over_swaps(b, m):
    """0.8.5e: Swap on save04 (41 rows, the 41st not in the game): the new car takes the old car's row."""
    rows = sorted(m, key=lambda c: c['row'])
    can = [c for c in drive_ok(keep_street(rows)) if not c['cut']]
    check(len(can) >= 2, 'save04 over 40: cars the game keeps can be swapped')
    old = can[0]
    new = fresh_ids(b, 1)
    out, log = money.patch(b, [change(b, new, [old['g']])], POL)
    after = sorted(mine_of(out), key=lambda c: c['row'])
    inn = [c for c in after if c['id'] == new[0] and c['g'] not in {x['g'] for x in m}]
    check(len(after) == len(m) and len(inn) == 1 and inn[0]['row'] == old['row'] and not inn[0]['cut'],
          'save04 over 40, Swap: still %d rows, the new car in row %d (the old car\'s), in the game' % (len(m), old['row']))
    keep = [(c['g'], c['row'], c['cut'], c['name'], c['plate']) for c in rows if c['g'] != old['g']]
    check(bool(inn) and [(c['g'], c['row'], c['cut'], c['name'], c['plate']) for c in after if c['g'] != inn[0]['g']] == keep,
          'save04 over 40, Swap: every other car keeps its row, name and plate; the 41st stays not in the game')
    check(any(isinstance(x, dict) and x.get('what') == 'swap_places' and x.get('rows') == [[len(m) - 1, old['row']]] for x in log),
          'save04 over 40, Swap: the log says the new car went from row %d to row %d' % (len(m) - 1, old['row']))
    st0, st1 = state_of(b), state_of(out)
    reg0, reg1 = money._data(st0['invs'][0][nv.K_ITEMS]), money._data(st1['invs'][0][nv.K_ITEMS])
    check([v >> 4 for v in reg1 if v & 15 == 2] == list(range(len(m))), 'save04 over 40, Swap: the registry keeps the rows in order')
    kids0, kids1 = nv._rows_under(st0, old['row'])[1], nv._rows_under(st1, old['row'])[1]
    if not kids0 and not kids1:
        check(reg1 == reg0, 'save04 over 40, Swap: the registry is the same as before (the new car\'s entry where the old car\'s was)')
    ph = phone_row(out)
    check(ph is not None and ph['value'] == len(m) and st1['why'] is None and st1['rows'] == len(m),
          'save04 over 40, Swap: the finished save reads again (%d rows)' % len(m))
    par0, par1 = money._data(st0['invs'][0][nv.K_PARENTS]), money._data(st1['invs'][0][nv.K_PARENTS])

    def cells(st, par, r):                # a row's cells, its parent as the guid it names (indices shift when one goes)
        p = st['cols']['parent'][r]
        return tuple((par[p] if 0 <= p < len(par) else ('?', p)) if name == 'parent' else st['cols'][name][r] for _, name, _ in nv.VEH_COLS)
    check(all(cells(st1, par1, r) == cells(st0, par0, r) for r in range(len(m)) if r != old['row']),
          'save04 over 40, Swap: every cell of every other row is as before')
    # a second swap on the finished save: in place again
    nxt = [c for c in drive_ok(keep_street(after)) if not c['cut'] and c['g'] != inn[0]['g']][:1] if inn else []
    new2 = fresh_ids(out, 1)
    out2, _ = money.patch(out, [change(out, new2, [nxt[0]['g']])], POL)
    after2 = mine_of(out2)
    check(len(after2) == len(m) and [c['row'] for c in after2 if c['id'] == new2[0] and c['g'] not in {x['g'] for x in after}] == [nxt[0]['row']],
          'save04 over 40: a second swap on the finished save goes in place too')
    # two swaps at once: each new car in its own old car's row
    two = fresh_ids(b, 2)
    out3, _ = money.patch(b, [change(b, two, [can[0]['g'], can[1]['g']])], POL)
    after3 = mine_of(out3)
    got = {c['id']: c['row'] for c in after3 if c['g'] not in {x['g'] for x in m}}
    check(len(after3) == len(m) and got == {two[0]: can[0]['row'], two[1]: can[1]['row']},
          'save04 over 40: 2 swaps at once, each new car in the row of the car it replaces')
    # a car with rows of its own under it (MOD_ROWS: the Tempesta, the owner's police Tempesta): its rows move with it
    mod = 'tempesta_police' if nv._mod_rows((nv.catalog_data()['offer'].get('tempesta_police') or {}).get('hash')) else None
    if mod:
        out6, log6 = money.patch(b, [change(b, [mod], [can[2]['g']])], POL)
        st6 = state_of(out6)
        r6 = can[2]['row']
        reg6 = money._data(st6['invs'][0][nv.K_ITEMS])
        _, kids = nv._rows_under(st6, r6)
        at = reg6.index((r6 << 4) | 2)
        check(st6['why'] is None and st6['rows'] == len(m) and nv._ours(st6, r6) and kids and len(kids) == len(nv._mod_rows(st6['by_key'][st6['row_keys'][r6]]['model']))
              and [v for v in reg6[at + 1:at + 1 + len(kids)]] == [(x[5] << 4) | 1 for x in kids]
              and [v >> 4 for v in reg6 if v & 15 == 2] == list(range(len(m))),
              'save04 over 40: %s (rows under it) swapped in place: in row %d, its %d rows under it, their registry entries right after its own'
              % (mod, r6, len(kids or ())))
    else:
        print('  SKIP save04: no car with rows under it left to add')
    # the car past the 40th: its new car would not show either (refused); 2 in for 1 out grows the list (refused)
    cut = [c for c in rows if c['cut']]
    refused(b, change(b, fresh_ids(b, 1), [cut[0]['g']]), 'phone_full',
            'save04 over 40: swapping the car past the 40th is refused (the page shows Remove only there)')
    refused(b, change(b, fresh_ids(b, 2), [old['g']]), 'phone_full', 'save04 over 40: 2 in for 1 out is refused')
    # Remove 1 + Swap 1 in one Prepare: 40 rows, nothing cut, the new car at the end (nothing to put in place)
    out4, log4 = money.patch(b, [change(b, new, [old['g']]), remove([can[1]['g']])], POL)
    after4 = sorted(mine_of(out4), key=lambda c: c['row'])
    check(len(after4) == nv.LIMIT and not any(c['cut'] for c in after4) and after4[-1]['id'] == new[0]
          and not any(isinstance(x, dict) and x.get('what') == 'swap_places' for x in log4),
          'save04 Remove 1 + Swap 1: 40 rows, nothing cut, the new car the 40th (no place to keep)')
    # place_rows itself: only the moving rows may change places
    ents, secs, *_ = money._load(b)
    inv, veh = secs[money._sec(ents, money.SEC_INV)], secs[money._sec(ents, money.SEC_VEH)]
    gs = list(st0['cols']['guid'])
    try:
        nv.place_rows(inv, veh, gs[1:] + gs[:1], [gs[5]])
        check(False, 'place_rows: a row not named as moving changing places is refused (written)')
    except nv.SaveError as e:
        check(str(e) == 'verify_failed', 'place_rows: a row not named as moving changing places is refused (%s)' % e)
    check(nv.place_rows(inv, veh, gs, [gs[3]]) == inv, 'place_rows: the same order changes nothing')
    moved = nv.place_rows(inv, veh, gs[:2] + gs[-1:] + gs[2:-1], [gs[-1]])
    st5 = nv._state(moved, veh)
    check(st5['cols']['guid'] == gs[:2] + gs[-1:] + gs[2:-1] and st5['cars'] == st0['cars']
          and [v >> 4 for v in money._data(st5['invs'][0][nv.K_ITEMS]) if v & 15 == 2] == list(range(len(gs))),
          'place_rows: the last row put third, every column with it, the registry in row order')
    check(nv.swap_order([1, 2, 3, 4], [1, 3, 4, 9], [(9, 2)]) == [1, 9, 3, 4] and nv.swap_order([1, 2, 3], [1, 3, 8, 9], [(9, 2)]) == [1, 9, 3, 8],
          'swap_order: a new car where its old car was, other new rows at the end')


def free_place_cases(b):
    """2.1.8 (a user's Replace refused phone_full: the car he replaced stood past the 40th row): on a list past the 40 rows
    the game keeps, a new car whose old car stood past the 40th takes a place within the first 40 that this Prepare freed
    (a car of the 40 removed with nothing in its place), before the cars from past the 40th that move up; those stay past
    it, as before. No car of the first 40 leaves them, nothing else moves; with no free place it is refused (phone_full).
    The list: save04 (41 rows) with 2 more cars put past the 40th in memory (as older editors did), so 3 cars are past it."""
    lim = nv.LIMIT
    nv.LIMIT = lim + 3                                  # only to build the list past the 40th; every case below runs at 40
    try:
        big, _ = money.patch(b, [change(b, fresh_ids(b, 2), [])], POL)
    finally:
        nv.LIMIT = lim
    m = sorted(mine_of(big), key=lambda c: c['row'])
    check(len(m) == lim + 3 and [c['cut'] for c in m] == [r >= lim for r in range(lim + 3)],
          'free place: the list has %d rows, the last 3 past the 40th (not in the game)' % len(m))
    shown = [c for c in drive_ok(keep_street(m)) if not c['cut']]
    late = [c for c in m if c['cut'] and c['swap']]
    check(len(shown) >= 3 and len(late) == 3, 'free place: cars of the 40 that can go out, and 3 past the 40th that can be swapped')
    st0 = state_of(big)
    par0 = money._data(st0['invs'][0][nv.K_PARENTS])

    def cells(st, par, r):
        p = st['cols']['parent'][r]
        return tuple((par[p] if 0 <= p < len(par) else ('?', p)) if name == 'parent' else st['cols'][name][r] for _, name, _ in nv.VEH_COLS)
    before = {st0['cols']['guid'][r]: cells(st0, par0, r) for r in range(st0['rows'])}

    def case(what, outs, ins, want_ok, free=0):
        """outs: cars removed (Remove); ins: cars swapped (each for a new car). want_ok: written or refused (phone_full)."""
        new = fresh_ids(big, len(ins))
        chs = [change(big, new, [c['g'] for c in ins])] + ([remove([c['g'] for c in outs])] if outs else [])
        try:
            out, log = money.patch(big, chs, POL)
        except money.SaveError as e:
            check(not want_ok and str(e) == 'phone_full', '%s: refused (%s)' % (what, e))
            return
        if not want_ok:
            check(False, '%s: refused (written)' % what)
            return
        after = sorted(mine_of(out), key=lambda c: c['row'])
        gone = {c['g'] for c in outs + ins}
        old_shown = [c['g'] for c in m if not c['cut'] and c['g'] not in gone]
        old_late = [c['g'] for c in m if c['cut'] and c['g'] not in gone]
        at = {c['g']: c for c in after}
        news = [c for c in after if c['g'] not in {x['g'] for x in m}]
        check(len(after) == len(m) - len(outs) and sorted(c['id'] for c in news) == sorted(new) and not any(c['cut'] for c in news),
              '%s: %d rows, every new car within the first 40' % (what, len(after)))
        check(all(not at[g]['cut'] for g in old_shown) and [g for g in [c['g'] for c in after] if g in set(old_shown)] == old_shown,
              '%s: every car the game showed stays in the first 40, in its order' % what)
        check([g for g in [c['g'] for c in after] if g in set(old_late)] == old_late
              and sum(at[g]['cut'] for g in old_late) == max(0, len(after) - lim),
              '%s: the cars from past the 40th keep their order; %d of them stay past it' % (what, max(0, len(after) - lim)))
        sw = next((x for x in log if isinstance(x, dict) and x.get('what') == 'swap_places'), None)
        check(free == 0 and sw is None or free > 0 and sw is not None and len(sw.get('free') or []) == free,
              '%s: the log names the free places taken (%d)' % (what, free), )
        st1 = state_of(out)
        par1 = money._data(st1['invs'][0][nv.K_PARENTS])
        check(all(cells(st1, par1, r) == before[st1['cols']['guid'][r]] for r in range(st1['rows']) if st1['cols']['guid'][r] in before),
              '%s: every cell of every other row is as before' % what)
        check([v >> 4 for v in money._data(st1['invs'][0][nv.K_ITEMS]) if v & 15 == 2] == list(range(st1['rows']))
              and phone_row(out)['value'] == st1['rows'] and st1['why'] is None,
              '%s: the registry keeps the rows in order; the finished save reads again' % what)
        return out
    case('free place: a car past the 40th swapped, nothing freed', [], late[2:3], False)
    out = case('free place: 1 car of the 40 removed + the last car swapped', shown[:1], late[2:3], True, 1)
    case('free place: 2 of the 40 removed + 2 past the 40th swapped', shown[:2], late[1:3], True, 2)
    case('free place: 1 of the 40 removed + 2 past the 40th swapped (one place)', shown[:1], late[1:3], False)
    case('free place: 1 of the 40 removed + 1 of the 40 and 1 past the 40th swapped', shown[:1], [shown[1], late[2]], True, 1)
    if out is not None:                                  # the finished save: a second Swap on it, of a car of the 40, goes in place
        a2 = sorted(mine_of(out), key=lambda c: c['row'])
        c2 = [c for c in drive_ok(keep_street(a2)) if not c['cut']][:1]
        n2 = fresh_ids(out, 1)
        out2, _ = money.patch(out, [change(out, n2, [c2[0]['g']])], POL)
        check([c['row'] for c in mine_of(out2) if c['id'] == n2[0] and c['g'] not in {x['g'] for x in a2}] == [c2[0]['row']],
              'free place: a second swap on the finished save goes in place')


def pair_cases(b):
    """2026-12-10 (car review): a new car that is left out (the save has it already) keeps ITS old car, not another one. 0.8.9:
    a second VERSION of a model is no longer left out (the game's own saves hold several), so the one left out here is a car
    the save has, and two versions of one model both go in."""
    fam = {}
    own = set(nv.owned_versions(b))
    st = state_of(b)
    for i, e in nv.catalog_data()['offer'].items():
        if i not in own and not e['build'].get('air') and not nv._owned(e, st):
            fam.setdefault(e['hash'], []).append(i)
    two = next(v for v in fam.values() if len(v) > 1)
    one = next(v[0] for v in fam.values() if len(v) == 1)
    outs = drive_ok(keep_street([c for c in mine_of(b) if c['swap'] and not c['last']]))[:3]
    have = next(c['id'] for c in mine_of(b) if c['id'] in nv.catalog_data()['offer'] and c['id'] in own and c['id'] not in {x['id'] for x in outs})
    out, log = money.patch(b, [change(b, [two[0], have, one], [c['g'] for c in outs])], POL)
    left = {c['g'] for c in mine_of(out)}
    check([c['g'] in left for c in outs] == [False, True, False], 'an owned car picked: the car of the one left out stays, the other two go')
    check(len(mine_of(out)) == len(mine_of(b)), 'an owned car picked: no car is lost')
    out, log = money.patch(b, [change(b, [two[0], two[1], one], [c['g'] for c in outs])], POL)
    ids = [c['id'] for c in mine_of(out)]
    check({two[0], two[1], one} <= set(ids) and not {c['g'] for c in outs} & {c['g'] for c in mine_of(out)} and len(ids) == len(mine_of(b)),
          'two versions picked: both go in, all three old cars go out')
    out, log = money.patch(b, [change(b, [two[1], two[0]], [outs[0]['g']])], POL)     # the page sends the swap first, adds after
    ids = [c['id'] for c in mine_of(out)]
    check({two[0], two[1]} <= set(ids) and outs[0]['g'] not in {c['g'] for c in mine_of(out)} and len(ids) == len(mine_of(b)) + 1,
          'a swap and a plain add of another version of the same model: both go in, the old car goes out')


def gm_row(b):
    return next((x for x in money.scan(b, POL)['items'] if x['kind'] == 'garagemove'), None)


def remove(gs):
    """The page's Remove: the garagemove change, value 0 -> 1, the cars out as its swap list, no moves."""
    return {'src': 'garagemove', 'inv': 0, 'idx': 0, 'value': 0, 'newValue': 1, 'swap': list(gs)}


def remove_cases():
    """0.8.5: rows, cut, names, and Remove (the game keeps only the first 40 rows)."""
    b4 = open(SAVE(4), 'rb').read()
    m4 = mine_of(b4)
    check([c['row'] for c in m4] == list(range(len(m4))) and [c['cut'] for c in m4] == [r >= nv.LIMIT for r in range(len(m4))]
          and sum(c['cut'] for c in m4) == 1, 'save04 (41 rows): each car has its row; only the 41st is cut (not in the game)')
    check(all(isinstance(c['game'], str) and c['game'] for c in m4 if c['id'])
          and all(c['app'] is None or isinstance(c['app'], str) for c in m4) and all('plateTrial' in c for c in m4),
          'save04: every car with a model has the name the game shows; app names where the game has one')
    for n in (1, 3, 4):
        b = open(SAVE(n), 'rb').read()
        g = gm_row(b)
        check(g is not None and g['value'] == 0 and g['max'] == 1, 'save0%d: the garagemove row is there (Remove can send cars out)' % n)
    cut = [c for c in m4 if c['cut']][0]
    pend = [c for c in m4 if c['pending'] and c['swap'] and not c['cut'] and not c['drive']]
    outs = drive_ok([c for c in m4 if c['swap'] and not c['cut'] and not c['street'] and not c['pending']])[:1]
    check(len(outs) == 1, 'save04: a car before the 41st can be taken out')
    out, log = money.patch(b4, [remove([outs[0]['g']])], POL)
    after = mine_of(out)
    keep = [(c['g'], c['name'], c['plate'], c['where']) for c in m4 if c['g'] != outs[0]['g']]
    check(len(after) == nv.LIMIT and [(c['g'], c['name'], c['plate'], c['where']) for c in after] == keep
          and not any(c['cut'] for c in after) and next(c for c in after if c['g'] == cut['g'])['row'] == nv.LIMIT - 1,
          'save04 Remove 1: 40 rows, the cut car is the 40th now (in the game), every other car the same, in order')
    check(any(isinstance(x, dict) and x.get('what') == 'cars_replaced' and x.get('guids') == [outs[0]['g']] for x in log),
          'save04 Remove 1: the log names the car taken out')
    ph = phone_row(out)
    check(ph is not None and ph['value'] == nv.LIMIT and ph['room'] == 0 and ph['why'] == 'full',
          'save04 Remove 1: the finished save reads again: 40/40, full')
    if pend:                                   # a car with no build (no record) is taken out the same way
        o2, _ = money.patch(b4, [remove([pend[0]['g']])], POL)
        a2 = mine_of(o2)
        check(len(a2) == nv.LIMIT and pend[0]['g'] not in {c['g'] for c in a2} and not any(c['cut'] for c in a2),
              'save04 Remove: a car with no build goes too, and frees its row')
    else:
        print('  SKIP save04: no car without a build to take out')
    # Remove 2 and Add 1 in one Prepare: the cars go out first, the new car takes the 40th row
    outs2 = drive_ok([c for c in m4 if c['swap'] and not c['cut'] and not c['street']])[:2]
    new = fresh_ids(b4, 1)
    o3, _ = money.patch(b4, [remove([c['g'] for c in outs2]), change(b4, new, [])], POL)
    a3 = mine_of(o3)
    check(len(a3) == nv.LIMIT and a3[-1]['id'] == new[0] and not any(c['cut'] for c in a3)
          and not {c['g'] for c in outs2} & {c['g'] for c in a3} and cut['g'] in {c['g'] for c in a3},
          'save04 Remove 2 + Add 1: 40 rows, the new car the 40th, nothing cut')
    refused(b4, change(b4, new, []), 'phone_full', 'save04 over 40: an Add with nothing taken out is refused')
    refused(b4, dict(remove([]), swap=[]), 'stale_item', 'Remove with no car is refused')
    refused(b4, remove([outs[0]['g'], outs[0]['g']]), 'stale_item', 'Remove of the same car twice is refused')
    refused(b4, remove(['12345']), 'vehicle_not_found', 'Remove of a car not in the save is refused')
    b1 = open(SAVE(1), 'rb').read()
    drv = [c for c in mine_of(b1) if 'p' in c['drive']]
    refused(b1, remove([c['g'] for c in drv]), 'vehicle_active', 'save01: Remove of every car a character drives is refused (the page keeps one)')
    o4, _ = money.patch(b1, [remove([drv[0]['g']])], POL)
    check(len(mine_of(o4)) == len(mine_of(b1)) - 1 and len(tracked(o4).get('p', [])) == len(tracked(b1).get('p', [])) - 1,
          'save01: Remove of one driven car works, and the tracking list loses it (no ghost car)')


def main():
    t0 = time.time()
    for n in (1, 3, 4):
        check(os.path.isfile(SAVE(n)), 'testdata/vehicles/save0%d.dat is here' % n)
    # a list with room (save01: 21/40)
    b = open(SAVE(1), 'rb').read()
    check(len(mine_of(b)) == 21, 'save01: 21 cars')
    swap_case('save01 room: 3 swaps + 2 adds', b, 3, 2)
    swap_case('save01 room: 1 swap', b, 1, 0)
    # a full list (save03: 40/40)
    b = open(SAVE(3), 'rb').read()
    check(len(mine_of(b)) == nv.LIMIT, 'save03: %d cars (full)' % nv.LIMIT)
    check(sum(c['street'] for c in mine_of(b)) == 2, 'save03: 2 cars out on the street')
    swap_case('save03 full: 3 swaps (not street)', b, 3, 0, keep_street)
    swap_case('save03 full: 1 street car + 2 more (one street car kept)', b, 3, 0,
              lambda cs: drive_ok([c for c in cs if c['street']])[:1] + [c for c in cs if c['swap'] and not c['street']][:2])
    swap_case('save03 full: 10 swaps', b, 10, 0, keep_street)
    # what the page prevents: on a full list every street car out at once leaves no place for the new cars
    outs = [c['g'] for c in mine_of(b) if c['street']]
    # 0.8.3: the street check comes before the tracking check (vehicle_active, which runs just before the save is built)
    refused(b, change(b, fresh_ids(b, len(outs)), outs), 'no_street_vehicle',
            'save03 full: every street car out at once is refused (the page keeps one)')
    # with room the new cars go in first: swapping every street car works there
    b1 = open(SAVE(1), 'rb').read()
    swap_case('save01 room: every street car swapped but one driven car', b1, sum(c['street'] for c in mine_of(b1)) - 1, 0,
              lambda cs: [c for c in cs if c['street']])
    # 0.8.3: both cars the characters drive out at once leaves no personal car: refused, nothing written (no ghost car)
    m1 = mine_of(b1)
    drv = [c for c in m1 if 'p' in c['drive']]
    check(len(drv) == 2 and all(c['driveN']['p'] == 2 for c in drv), 'save01: the page sees the 2 cars the characters drive')
    refused(b1, change(b1, fresh_ids(b1, 2), [c['g'] for c in drv]), 'vehicle_active',
            'save01 room: every driven car out at once is refused (the page keeps one)')
    one = drive_ok(drv)
    check(len(one) == 1, 'save01: the page lets one of the 2 driven cars go')
    swap_case('save01 room: one driven car swapped', b1, 1, 0, lambda cs: one)
    refused(b, change(b, fresh_ids(b, 1), []), 'phone_full', 'save03 full: an add with no swap is refused')
    outs = [c['g'] for c in keep_street(mine_of(b))][:1]
    refused(b, change(b, fresh_ids(b, 2), outs), 'phone_full', 'save03 full: 2 in for 1 out is refused')
    # over the limit (save04: 41)
    b = open(SAVE(4), 'rb').read()
    m = mine_of(b)
    check(len(m) == nv.LIMIT + 1, 'save04: %d cars (over)' % (nv.LIMIT + 1))
    over_swaps(b, m)
    free_place_cases(b)
    pair_cases(open(SAVE(1), 'rb').read())
    remove_cases()
    print('test_scooter.py: %d/%d passed (%.1f s)' % (passed, passed + failed, time.time() - t0))
    return failed == 0


if __name__ == '__main__':
    sys.exit(0 if main() else 1)
