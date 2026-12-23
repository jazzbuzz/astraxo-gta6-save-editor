# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these lines and every other credit in this file.
"""2.1.19 (the owner's SARC0001, 2026-12-20): a Replace or a Remove of a car that stood alone in its garage left that garage's
ParentGuids entry with nothing under it; guns._view (Save Garage) then refused Lucia's inventory (inventory_damaged), and the
Characters writer said 'layout' for her (also Wardrobe and gear, guns, consumables, ammo and garage parts were closed).
On the test saves in testdata/vehicles, read only, everything in memory:
  remove     a car alone in its garage out (Remove): no ParentGuids entry is left with nothing under it, the garage's entry
             is gone, every other entry stays in its order, guns._view takes Lucia's inventory, a Characters look goes on her
  replace    the same with a phone pick in its place (Replace): the same checks
  shared     a car that shares its garage with another car: the garage keeps its entry
  copy       a Garage copy into the freed spot: the copy hangs under that garage, whose guid is in ParentGuids once
  repair     the 2.1.18 result (the car out, the garage's entry kept) has one empty home, the Characters writer refuses Lucia
             there ('layout'); neon_vehicles.drop_empty_homes gives exactly the inventory the fixed Remove writes, byte for byte
  doctor     Save Doctor finds it there (broken:homes:0, not under "will not load"), its Fix and Fix all give that inventory
  clean      every test save: no empty home, drop_empty_homes changes nothing
The rule is checked with this file's own reader (the inventory JSON), not the module's.
Run: python engine\\test_lucia_layout.py"""
import glob
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import money                      # noqa: E402
import neon_vehicles as nv        # noqa: E402
import save_doctor as sd          # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
SAVES = sorted(glob.glob(os.path.join(HERE, 'testdata', 'vehicles', 'save*.dat')))
POL = {'phone': True, 'phone_rule': 'rows', 'phone_trials': True, 'items_max': None, 'replace': True}
passed = failed = 0


def check(ok, what):
    global passed, failed
    if ok:
        passed += 1
    else:
        failed += 1
        print('  FAIL', what, flush=True)
    return ok


def _vals(x):
    return x if isinstance(x, list) else (x or {}).get('$data', [])


def inv0(b):
    """Lucia's inventory as JSON (this file's own reader)."""
    e, s, *_ = money._load(b)
    return json.loads(s[money._sec(e, money.SEC_INV)])[money.CODE]['$0xd3f59a5e']['$0x789bdd41'][0]


def parents(b):
    return list(_vals(inv0(b).get(money.K_PARENTS)))


def unused(b):
    """ParentGuids indices that no row of any list hangs under."""
    inv = inv0(b)
    used = set()
    for lk in money.LISTS:
        used |= set(_vals((inv.get(lk) or {}).get(money.K_PARENT)))
    return [i for i in range(len(_vals(inv.get(money.K_PARENTS)))) if i not in used]


def inv_text(b):
    e, s, *_ = money._load(b)
    return s[money._sec(e, money.SEC_INV)]


def state(b):
    e, s, *_ = money._load(b)
    return nv._state(s[money._sec(e, money.SEC_INV)], s[money._sec(e, money.SEC_VEH)])


def lucia_ok(b):
    from sgx import featurelib as fl, guns
    try:
        _, invs = guns._inventories(fl.Save(b).text(money.SEC_INV))
        guns._view(invs[0], 'lucia')
        return 'ok'
    except fl.FeatureError as e:
        return str(e)


def look_on(b, look):
    import characters
    try:
        characters.apply(b, [{'inv': 0, 'look': look, 'clothes': True, 'own': characters.own(b, 0)}])
        return 'ok'
    except Exception as e:                                  # PlayAsError and the like: its code
        return str(e)


def cars(b):
    """[(row guid text, garage guid, how many rows hang under that garage)] of the cars a Replace can take out of a garage."""
    st = state(b)
    t = nv._tree(st)
    out = []
    for r, c in enumerate(nv.my_cars(st)):
        if c['swap'] and c['where'] == 'garage':
            p = st['cols']['parent'][r]
            out.append((c['g'], t['parents'][p], len(t['under'].get(p, []))))
    return out


def old_remove(b, g):
    """What 2.1.18's swap_out wrote: the car and everything under it out, its garage's entry kept."""
    ents, secs, gaps, head, tail, i_inv, i_veh = nv._sections(b)
    st = nv._state(secs[i_inv], secs[i_veh])
    r = st['cols']['guid'].index(int(g))
    kids, pars, keys = nv._swap_gather(st, r)
    secs[i_inv], secs[i_veh], _ = nv._drop_vehicles(secs[i_inv], secs[i_veh], st, [r], kids, pars, keys, 'cars_replaced')
    return money._rebuild(head, ents, secs, gaps, tail)


def main():
    check(len(SAVES) >= 4, 'testdata/vehicles holds the test saves (%d found)' % len(SAVES))
    off = sorted(i for i, m in nv.catalog_data()['offer'].items() if not m.get('base') and not nv.trial(m))
    look = None
    done = shared_done = copy_done = 0
    for p in SAVES:
        name = os.path.basename(p)
        b = open(p, 'rb').read()
        check(nv.empty_homes(b) == 0 and nv.drop_empty_homes(b)[0] is b and not unused(b),
              '%s: clean: no empty home, the repair changes nothing' % name)
        cs = cars(b)
        lone = [c for c in cs if c[2] == 1]
        if not lone:
            continue
        g, home, _ = lone[0]
        par0 = parents(b)
        own_entry = int(g) in par0
        rows = {x['kind']: x for x in money.scan(b, POL)['items']}
        # remove: the car out, nothing in its place
        out, log = money.patch(b, [{'src': 'garagemove', 'inv': 0, 'idx': 0, 'value': rows['garagemove']['value'],
                                    'newValue': 1, 'swap': [g]}], POL)
        rep = next((x for x in log if x.get('what') == 'cars_replaced'), {})
        par1 = parents(out)
        check(not unused(out), '%s remove: no ParentGuids entry with nothing under it' % name)
        check(home not in par1 and rep.get('homes') == 1, '%s remove: the emptied garage has no entry (homes %s)' % (name, rep.get('homes')))
        check(par1 == [x for x in par0 if x != home and x != int(g)] and len(par1) == len(par0) - 1 - own_entry,
              '%s remove: every other entry stays, in its order' % name)
        check(lucia_ok(out) == 'ok', '%s remove: guns._view takes Lucia\'s inventory (%s)' % (name, lucia_ok(out)))
        if look is None:                                    # a look the Characters writer puts on Lucia in the test save
            import characters
            look = next((x['id'] for x in characters.looks() if x.get('inv') == 0 and look_on(b, x['id']) == 'ok'), '')
        if look:
            check(look_on(out, look) == 'ok', '%s remove: the look %s goes on Lucia (%s)' % (name, look, look_on(out, look)))
        # repair: the 2.1.18 result, then drop_empty_homes
        old = old_remove(b, g)
        check(unused(old) and nv.empty_homes(old) == 1 and lucia_ok(old) == 'inventory_damaged',
              '%s repair: the 2.1.18 result keeps the empty garage\'s entry (unused %s, %s)' % (name, unused(old), lucia_ok(old)))
        if look:
            # 2.2.0 SWAP AGAIN: until 2.1.25 the Characters writer refused Lucia there ('layout'); now it takes the leftover out first
            import characters
            want = [{'inv': 0, 'look': look, 'clothes': True, 'own': characters.own(old, 0)}]
            try:
                characters._apply(old, want, None)
                raw = 'ok'
            except Exception as e:                              # noqa: BLE001 - its code
                raw = str(e)
            check(raw == 'layout', '%s repair: without the repair the Characters writer refuses Lucia there (%s)' % (name, raw))
            got, glog = characters.apply(old, want)
            check([x.get('homes') for x in glog] == [True] and not unused(got) and lucia_ok(got) == 'ok',
                  '%s repair: the look goes on, the leftover goes out with it (%s)' % (name, glog))
            check(got == characters.apply(out, want)[0], '%s repair: the same save as with the fixed Remove' % name)
        fixed, flog = nv.drop_empty_homes(old)
        check(flog and flog.get('homes') == 1 and inv_text(fixed) == inv_text(out) and not unused(fixed),
              '%s repair: gives the fixed Remove\'s inventory byte for byte' % name)
        check(lucia_ok(fixed) == 'ok' and nv.drop_empty_homes(fixed)[0] is fixed, '%s repair: Lucia readable, a second repair changes nothing' % name)
        e0, s0, *_ = money._load(old)
        e1, s1, *_ = money._load(fixed)
        i_inv = money._sec(e0, money.SEC_INV)
        check(len(s0) == len(s1) and all(x == y for n, (x, y) in enumerate(zip(s0, s1)) if n != i_inv),
              '%s repair: no other section changes' % name)
        # Save Doctor: the finding, its card's place, its fix (one and Fix all)
        r = sd.scan(old)
        q = next((x for x in r['problems'] if x['id'] == 'broken:homes:0'), None)
        check(q is not None and q['what'] == 'homes' and q['n'] == 1 and q['fix'] and q['auto'] and q['level'] == 'problem'
              and not any(x['id'] == 'broken:homes:0' for x in sd.scan(b)['problems']),
              '%s doctor: the empty garage is found (only after the 2.1.18 remove)' % name)
        check(all('broken:homes:0' not in s_['ids'] for s_ in r['stuck'] if s_['key'] == 'load'),
              '%s doctor: not listed under "will not load" (the game loads it)' % name)
        out1, dlog = sd.fix(old, ['broken:homes:0'])
        check(inv_text(out1) == inv_text(out) and dlog and dlog[0]['part'] == 'homes' and dlog[0]['trial'] is True
              and not any(x['id'] == 'broken:homes:0' for x in sd.scan(out1)['problems']),
              '%s doctor: Fix gives the fixed Remove\'s inventory, the finding is gone' % name)
        check(inv_text(sd.fix_all(old)[0]) == inv_text(sd.fix_all(out)[0]), '%s doctor: Fix all repairs it too' % name)
        # replace: a phone pick in its place
        owned = set(nv.owned_ids(b))
        pick = next(i for i in off if i not in owned)
        out, log = money.patch(b, [{'src': 'phone', 'inv': 0, 'idx': 0, 'value': rows['phonecars']['value'],
                                    'newValue': rows['phonecars']['value'], 'pick': [pick], 'swap': [g]}], POL)
        par1 = parents(out)
        check(not unused(out) and home not in par1 and lucia_ok(out) == 'ok',
              '%s replace (%s): no empty entry, the garage has none, Lucia readable (%s)' % (name, pick, lucia_ok(out)))
        check(par1[:len(par0) - 1 - own_entry] == [x for x in par0 if x != home and x != int(g)],
              '%s replace: every other entry stays, in its order' % name)
        if look:
            check(look_on(out, look) == 'ok', '%s replace: the look goes on Lucia' % name)
        done += 1
        # shared: a car whose garage keeps another car
        sh = [c for c in cs if c[2] > 1]
        if sh:
            g2, home2, _ = sh[0]
            out = money.patch(b, [{'src': 'garagemove', 'inv': 0, 'idx': 0, 'value': rows['garagemove']['value'],
                                   'newValue': 1, 'swap': [g2]}], POL)[0]
            check(home2 in parents(out) and not unused(out), '%s shared: the garage keeps its entry' % name)
            shared_done += 1
        # copy: a Garage copy into the freed spot of the car taken out
        copies = [x for x in money.scan(b, POL)['items'] if x.get('kind') == 'car' and x['value'] == 0]
        if copies and not copy_done:
            st = state(b)
            r = st['cols']['guid'].index(int(g))
            slot = st['cols']['slot'][r] & 0xffffffff
            k = next(k for k in range(16) if money.joaat('slotid_vehicle_%d' % k) == slot)
            it = copies[0]
            try:
                out = money.patch(b, [{'src': it['src'], 'inv': it['inv'], 'idx': it['idx'], 'value': 0, 'newValue': 1,
                                       'swap': [g], 'spot': {'to': str(home), 'k': k}}], POL)[0]
            except money.SaveError as e:
                out = None
                print('  (copy skipped on %s: %s)' % (name, e))
            if out is not None:
                st2 = state(out)
                par2 = parents(out)
                new = [i for i, x in enumerate(st2['cols']['guid']) if x not in st['cols']['guid']]
                check(len(new) == 1 and par2.count(home) == 1 and par2[st2['cols']['parent'][new[0]]] == home
                      and st2['cols']['slot'][new[0]] & 0xffffffff == slot and not unused(out) and lucia_ok(out) == 'ok',
                      '%s copy: the copy stands in the freed spot, its garage has one entry again' % name)
                copy_done += 1
    check(done >= 4 and shared_done >= 1 and copy_done == 1,
          'cases run: %d saves with a car alone in its garage, %d shared garages, %d Garage copy' % (done, shared_done, copy_done))
    check(bool(look), 'a Characters look went on Lucia in the test saves (%s)' % look)
    print('test_lucia_layout: %d passed, %d failed' % (passed, failed))
    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(main())
