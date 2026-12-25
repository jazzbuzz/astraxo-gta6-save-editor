# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
"""Every tattoo of the game (engine/inks.py, headcodes.INK; the owner, 2026-12-24): the list, and tattoos of the game's people in real saves through the app's own
Prepare (never uploaded): six at six places on, read back in the look records, the outfit worn and the drawing records; another one at the same place takes the
first one's; Take off leaves the looks as they were; the character's own tattoos of the parlours stay; after a simulated save in the game they are still there
when nothing else of others is on.

  python -X utf8 engine/test_inks.py [number of saves, default 20]"""
import collections
import concurrent.futures as cf
import glob
import json
import os
import random
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import headcodes as HC
import inks
import others_data

PASS, FAIL, BASE = [], [], '44e21c90'


def check(ok, what, detail=''):
    (PASS if ok else FAIL).append(what)
    if not ok:
        print('FAIL', what, str(detail)[:500], flush=True)
    return bool(ok)


def saves(n):
    root = os.path.join(os.path.expanduser('~'), 'GTA6SaveEditor', 'consoles')
    got = []
    for p in glob.glob(os.path.join(root, '*', 'sessions', '*', 'dec', '*', 'SARC*')):
        if os.path.getsize(p) > 200000:
            with open(p, 'rb') as f:
                if f.read(4) == b'JSAV':
                    got.append(p)
    random.Random(20261224).shuffle(got)
    return got[:n]


def lists():
    import allparts as AP
    import anywear as AW
    R = inks.rows()
    rows, places, shop = R['rows'], R['places'], [r for r in inks._list()['rows'] if r[4] in (1, 2)]
    check(len(rows) == 4493 and len(shop) == 772 and len({r[0] for r in rows}) == 4493, 'the list: 4,493 tattoos beside the parlours\' 772', (len(rows), len(shop)))      # (2026-12-25: 3,538 before)
    check(collections.Counter(r[4] for r in shop) == {1: 380, 2: 392}, 'the parlours\': 380 of Lucia, 392 of Jason')
    can = [r for r in rows if r[5]]
    check(len(can) == 4240 and all(HC.record(r[0]) for r in can) and not any(HC.record(r[0]) for r in rows if not r[5]), 'can go on: exactly those with a drawing record', len(can))
    bad = [r[0] for r in can for n in (0, 1) if AW.way(n, r[0], (HC.states(r[0]) or [BASE])[0]) != 'parts']
    check(not bad, 'each of them goes on Lucia and on Jason as a piece of its place', bad[:4])
    check(all(HC.place_of('lucia', r[0]) == places[r[3]] and places[r[3]] in HC.INK for r in can), 'its place is the list\'s, and one of the writer\'s')
    check(not [r for r in shop if inks.place(r[0])], 'the parlours\' tattoos have no such place: they are the character\'s own and stay')
    pics = AP._pics('j')
    check(all(bool(r[6]) == (r[0] in pics) for r in rows) and sum(r[6] for r in can) >= 4170, 'pictures: the list says which one has one', sum(r[6] for r in can))
    # 2026-12-25 (the owner: "It should show any tattoo I put with code"): Bones, his five codes from Save Garage: each has its place on the skin, and its picture
    put = json.load(open(os.path.join(others_data.FOLDER or others_data.folder(), 'inkplaces.json'), encoding='utf-8'))
    B = ['2d3ce30b', 'cd07ec63', '7981f253', 'e7a05f8b', 'f53f0f66']
    drawn = {k: [put['pictures'][r[1]] for r in put['items'].get(k, [])] for k in B}
    ink = AP._pics('i')
    check(all(drawn[k] and all(h in ink for h in drawn[k]) for k in B) and len(drawn['2d3ce30b']) > 30 and all(k in pics and inks.known(k) for k in B), 'the five tattoos of Bones have their places, their drawings and their cards', {k: len(v) for k, v in drawn.items()})
    lost = [k for k, v in put['items'].items() for r in v if put['pictures'][r[1]] not in ink]
    check(len(put['items']) >= 5258 and len(lost) <= 60, 'the drawings the figure asks for are here', (len(put['items']), len(lost), lost[:5]))
    check(not {'515bc092', '17ac4f72', '5ac72b90', '89976e69', 'd78b3d56'} & {r[0] for r in rows}, 'a beard colour is no tattoo ("Tattoo with no name (515bc092)")')
    P = AP.parts(False)
    check(P['inks'] is R and not {r[0] for r in rows} & {'%08x' % v for c in P['cards'] for v in c[9][::6]}, 'the page gets them, none stands on a card of the list too')
    whole = few = 0
    for p, name, who, ks in inks._list()['sets']:
        t, got = inks.worn_by(p), [x for x in AP.exact('npc', p)['put'] if x[2] in HC.INK]
        whole += len(got) == len(t)
        few += len(got) < len(t)
        if len({x[2] for x in got}) != len(got) or {x[0] for x in got} - set(t):
            check(False, 'a person brings one tattoo a place, only the own ones', (p, name))
    check(whole >= 977 and few <= 6, 'the game\'s people bring their tattoos (983 have some; a second one at the same place stays out)', (whole, few))


def one(path):
    import characters as C
    import test_stay_on as TS
    from sgx import featurelib as fl
    from sgx164 import charlooks as CL
    out, name = [], '%s/%s' % (path.replace(os.sep, '/').split('/sessions/')[1].split('/')[0], os.path.basename(path))
    add = lambda ok, what, detail='': out.append((bool(ok), '%s %s: %s' % (name, who, what), str(detail)[:400])) or bool(ok)      # noqa: E731
    b = open(path, 'rb').read()
    places, can = inks.rows()['places'], [r for r in inks.rows()['rows'] if r[5]]

    def look(x, n):
        st = CL.worn_state(fl.Save(x).text(CL.LOOKS), HC.WHO[n])
        return C._state(C._section(x), n)['kits'], {CL._kitid(e) for e in st['cache'][1]}

    for n, who in enumerate(HC.WHO):
        rnd = random.Random(name + who)
        A = TS.App()
        try:
            pick = {}
            for r in rnd.sample(can, 60):
                pick.setdefault(r[3], r)
            pick = list(pick.values())[:6]
            ids = [r[0] for r in pick]
            on = A.prepare(b, {'wearNow': [{'inv': n, 'on': [[i, (HC.states(i) or [BASE])[0]] for i in ids], 'off': []}]})[0]
            if not add(isinstance(on, bytes), 'six tattoos of the game\'s people go in', (getattr(on, 'code', on), getattr(on, 'detail', ''), ids)):
                continue
            K0, _ = look(b, n)
            K, cache = look(on, n)
            worn, base = ({k for k, _ in K[r]} for r in (C.PA.MAIN, C.PA.BASE))
            add(set(ids) <= worn and set(ids) <= base and set(ids) <= cache, 'they are in the look, in the outfit worn and have their drawing records', [i for i in ids if i not in worn & base & cache])
            faces = [r for r in K0 if any(HC.same(who, k, HC.HEAD) for k, _ in K0[r])]
            add(all(set(ids) <= {k for k, _ in K[r]} for r in faces), 'in every look record with a face')
            old = {k for r in faces for k, _ in K0[r]}
            add(all({k for k, _ in K0[r]} - {k for k, _ in K[r]} <= {k for k in old if HC.place_of(who, k) in {places[r[3]] for r in pick}} for r in faces), 'nothing else went out but what was at these places')
            row = next(r for r in C.read(on) if r['inv'] == n)
            add(row['now'] == next(r for r in C.read(b) if r['inv'] == n)['now'] and row['problem'] is None, 'the save reads as before', (row['now'], row['problem']))
            g = TS.game_saves(on, n)
            G, _ = look(g, n)
            if not any(HC.record(k) is not None and not HC.own(who, k) for k, _ in K0[C.PA.MAIN]):       # (nothing of others is on: there is room for the six)
                add(set(ids) <= {k for k, _ in G[C.PA.MAIN]}, 'after a save in the game they are still there', [i for i in ids if i not in {k for k, _ in G[C.PA.MAIN]}])
            same = [r for r in can if r[3] == pick[0][3] and r[0] != ids[0]]
            if same:
                two = A.prepare(on, {'wearNow': [{'inv': n, 'on': [[same[0][0], (HC.states(same[0][0]) or [BASE])[0]]], 'off': []}]})[0]
                if add(isinstance(two, bytes), 'another one at the same place goes in', getattr(two, 'code', '')):
                    T, _ = look(two, n)
                    m = {k for k, _ in T[C.PA.MAIN]} & {k for k, _ in T[C.PA.BASE]}
                    add(ids[0] not in m and same[0][0] in m and set(ids[1:]) <= m, 'it takes the place of the first one, the others stay', (ids[0], same[0][0]))
            off = A.prepare(on, {'wearNow': [{'inv': n, 'on': [], 'off': ids}]})[0]
            if add(isinstance(off, bytes), 'they come off again', (getattr(off, 'code', off), getattr(off, 'detail', ''))):
                F, _ = look(off, n)
                add(not set(ids) & {k for v in F.values() for k, _ in v}, 'none is left anywhere')
                gone = {places[r[3]] for r in pick}
                keep = lambda v: [x for x in v if HC.place_of(who, x[0]) not in gone]       # noqa: E731
                try:                                             # (Mandy's own tattoo at such a place comes back when the picked one goes: it is hers)
                    P0 = C._preset(n, row['now'])
                    its = {x[0] for g in (*C.CL.GROUPS, 'outfit', 'worn') for x in P0.get(g) or ()} if row['now'] != 'own' else set()
                except Exception:                                # noqa: BLE001 - no person of the table is on
                    its = set()
                its = its or {k for g in CL.GROUPS for k in CL.OWN_LOOK[who][g] if HC.place_of(who, k) in HC.INK}      # (and Jason's own two come back to him)
                hers = lambda v: sorted(x for x in v if HC.place_of(who, x[0]) not in gone or x[0] in its)       # noqa: E731
                add(all(F[r] == keep(K0[r]) or sorted(F[r]) == hers(K0[r]) for r in K0 if r != C.PA.MAIN) and sorted(F[C.PA.MAIN]) in (sorted(keep(K0[C.PA.MAIN])), hers(K0[C.PA.MAIN])), 'and the looks are as before (but for a tattoo that was at one of these places)',
                    [('%08x' % r, [x for x in F[r] if x not in K0[r]], [x for x in K0[r] if x not in F[r]]) for r in K0 if F[r] != K0[r]][:3])
        except Exception:                                    # noqa: BLE001
            import traceback
            add(False, 'no crash', traceback.format_exc()[-380:])
        finally:
            shutil.rmtree(A.tmp, ignore_errors=True)
    return out


def own_two(path):
    """2026-12-25 Jason's own two tattoos (32fe9e34, b543c553) stand at places a tattoo by code can take: covered they go, uncovered they are back, also on another PC (no kept
    copy); taken off on purpose they stay off and can go on again. The other tattoos and the make-up keep the place in the list they had in 2.5.0 (headcodes.put)."""
    import test_stay_on as TS
    from sgx import featurelib as fl
    from sgx164 import charlooks as CL
    out, name = [], '%s/%s' % (path.replace(os.sep, '/').split('/sessions/')[1].split('/')[0], os.path.basename(path))
    b = open(path, 'rb').read()
    look = lambda x: [[k for k, _ in r[2]] for r in CL.records(fl.Save(x).text(CL.LOOKS), 'jason')]      # noqa: E731
    r0 = look(b)

    def step(x, on, off):
        A = TS.App()                                                    # (every step on a PC that has seen nothing of the ones before)
        try:
            got = A.prepare(x, {'wearNow': [{'inv': 1, 'on': [[i, (HC.states(i) or [BASE])[0]] for i in on], 'off': off}]})[0]
            return got if isinstance(got, bytes) else None
        finally:
            shutil.rmtree(A.tmp, ignore_errors=True)
    for own in ('32fe9e34', 'b543c553'):
        if not all(own in r for r in r0):
            continue
        p = HC.place_of('jason', own)
        x = next(r[0] for r in inks.rows()['rows'] if r[5] and r[0] != own and HC.place_of('jason', r[0]) == p and HC.body(r[0]) in ('', 'jason'))
        on = step(b, [x], [])
        out.append((on is not None and all(x in r and own not in r for r in look(on)), '%s: %s goes over his own %s' % (name, x, own), ''))
        back = on and step(on, [], [x])
        out.append((bool(back) and look(back) == r0, '%s: and his own %s is back in its place, without a kept copy' % (name, own), back and [(a, c) for a, c in zip(look(back), r0) if a != c][:1]))
        off = step(b, [], [own])
        out.append((bool(off) and not any(own in r for r in look(off)), '%s: his own %s comes off and stays off' % (name, own), ''))
        again = off and step(off, [own], [])
        out.append((bool(again) and [sorted(r) for r in look(again)] == [sorted(r) for r in r0], '%s: and goes on again' % name, ''))
    return out


def main(n):
    lists()
    S = saves(n)
    check(len(S) == n, '%d real saves are here' % n, len(S))
    with cf.ProcessPoolExecutor(max_workers=int(os.environ.get('INK_JOBS', '6'))) as ex:
        for rows in ex.map(one, S):
            for ok, what, detail in rows:
                check(ok, what, detail)
    ex2, own_rows = cf.ProcessPoolExecutor(max_workers=int(os.environ.get('INK_JOBS', '6'))), 0
    with ex2 as ex:
        for rows in ex.map(own_two, S[:6]):
            own_rows += len(rows)
            for ok, what, detail in rows:
                check(ok, what, detail)
    check(own_rows >= 16, 'his own two tattoos were tried on several saves', own_rows)
    from sgx164 import charlooks as CL
    ink = [r[0] for r in inks.rows()['rows'] if r[5]][::97]
    base = [(k, BASE) for g in CL.GROUPS for k in CL.OWN_LOOK['jason'][g]]
    bad = [k for k in ink if (lambda L: [HC.place_of('jason', q) in HC.INK and not HC.own('jason', q) or CL.group_of('jason', q) == 'body' for q, _ in L][-1])(HC.put('jason', base, HC.make('jason', k, None, True))) is not True]
    check(not bad, 'a tattoo by code stands behind the body, as in 2.5.0', bad[:4])
    print('test_inks: %d passed, %d failed' % (len(PASS), len(FAIL)))
    return 1 if FAIL else 0


if __name__ == '__main__':
    sys.exit(main(int(sys.argv[1]) if len(sys.argv) > 1 else 20))
