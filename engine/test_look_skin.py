# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
# Astra XO by JazzBuzz, GPL-3.0
"""2.2.0 (Trial) Match body to head (engine/look_skin.py). Part A without a save: which looks have a skin to match, the street people and
the faceOnly looks none. Part B with the app's whole Prepare (test_stay_on.App, a folder of its own, no PS5) on about 10 real saves, both
characters, story looks: a face change (today's face from IDs: face and hair of the look), then look_skin.apply: in every look record
the look's hands and feet and no other, in the worn record with their drawing records, the body form (build, sliders), face and hair stay,
nothing else of the save changes, twice = once; after a save in the game it stays; back to the own look gives the own skin and form.
Run: python -I -B -X utf8 engine/test_look_skin.py [A | P]  (P, 2026-12-23: the page's switch with Character Swap's face alone, Prepare; take_face)"""
import os, random, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import characters as CH
import look_parts as LP
import look_skin as LS
import npc_ids
from sgx import charlooksdata as CD, featurelib as fl
from sgx164 import charlooks as CL

ok = bad = 0


def check(c, what, detail=''):
    global ok, bad
    if c:
        ok += 1
    else:
        bad += 1
        print('FAIL', what, str(detail)[:300])
    return c


def part_a():
    n = {0: 0, 1: 0}
    for inv, cid, sg, name, seen in CH._TABLE:
        p = CH._preset(inv, cid)
        got = LS.pieces(inv, cid)
        if p.get('kind') == 'people' or p.get('faceOnly'):         # (2026-12-23 MATCH BODY TO FACE: not their own: one of the colour of the face)
            check(got['from'] != 'own' and (not got['ok'] or got['from'] == 'like' and got['tone']), 'street people and faceOnly looks: no own skin, else the colour of the face', (cid, got['why'], got['from']))
        if p.get('kind') == 'people':
            check(got['ok'] and CH.take_parts(inv, cid).get('skin') and CH.take_parts(inv, cid).get('skinLike') and CH.take_parts(inv, cid).get('skinTone') == got['tone'],
                  'every street person: a skin of the colour of its face, said in its row', cid)
        if p.get('kind') == 'monster' or p.get('ownBody'):
            check(got['from'] != 'like', 'a monster or a body of its own: never a skin by colour', cid)
        if got['ok']:
            check(LS.by_face(inv, [k for k, _ in p['face']]) is not None, 'by_face knows the face of every look with a skin', cid)
        if got['ok']:
            n[inv] += 1
            check(got['hands'] and got['feet'] and all(k in CL.ALL_CACHE for k in got['hands'] + got['feet']), 'a match has hands and feet with drawing records', cid)
            check(not any(LS._role(LP.WHO[inv], k) in LS.SHAPE for k, _ in got['kits']), 'never the body form', cid)
    check(n[0] > 60 and n[1] > 200, 'looks with a skin to match: Lucia %d, Jason %d' % (n[0], n[1]))
    check(LS.pieces(0, 'nope')['why'] == 'not_offered' and LS.pieces(1, 'hitman')['why'] == 'whole', 'refusals', (LS.pieces(0, 'nope'), LS.pieces(1, 'hitman')))
    print('A: Lucia %d, Jason %d looks have a skin to match' % (n[0], n[1]))


def recs(b, who):
    s = LP._state(LP._texts(b)[1], who)
    return s


def skin_of(b, who):
    s = recs(b, who)
    role = lambda k: LS._role(who, k)                       # noqa: E731
    return ([sorted(k for k, _ in ks if role(k) in LS.ROLES) for _, _, ks in s['recs']], sorted(k for k, _ in s['st']['kits'][1] if role(k) in LS.ROLES),
            {CL._kitid(e) for e in s['st']['cache'][1]})


def form_of(b, who):
    return [[k for k, _ in ks if LS._role(who, k) in LS.SHAPE] for _, _, ks in recs(b, who)['recs']]


def heads(b, who):
    return [[k for k, _ in ks if LS._role(who, k) not in LS.ROLES + LS.SHAPE] for _, _, ks in recs(b, who)['recs']]


def one(job):
    import test_stay_on as TS
    import app
    import stay_on
    f, b, inv, seed = job
    who, rnd, res = LP.WHO[inv], random.Random(seed), []
    tag = 'B %s %s ' % (os.path.basename(os.path.dirname(f))[:12], who)
    add = lambda c, w, d='': res.append((bool(c), tag + w, d))      # noqa: E731
    was, slots = {k: getattr(app, k) for k in ('DATA', 'uploaded', '_import_slot')}, app.STATE.get('slots')
    try:
        pool = [x[1] for x in CH._TABLE if x[0] == inv and LS.can(inv, x[1])]
        for look in rnd.sample(pool, 3):
            p = CH._preset(inv, look)
            t = tag + look + ': '
            npc = npc_ids.read(who, '\n'.join('0x' + k for g in ('face', 'hair') for k, _ in p[g]))['npc']
            A = TS.App()
            face = A.prepare(b, {'changes': [dict(A.look(b, inv, 'npc', False), npc=npc)]})[0]
            if not isinstance(face, bytes):
                add(True, t + 'face change refused (not ours)', getattr(face, 'code', face))
                continue
            try:
                # in a Prepare the face change and this are followed by stay_on.order (app._stay_on, the last step for a changed look)
                raw = LS.apply(face, inv, look)
                both = stay_on.order(raw, (inv,))[0]
            except LS.SkinError as x:
                add(x.code == 'no_cache', t + 'refused only when the drawing data cannot go in', (x.code, x.detail))
                continue
            got = LS.pieces(inv, look)
            pair = set(got['hands'] + got['feet'])
            sb = skin_of(both, who)
            add(all(set(r) & {k for k in r if LS.fits(who, k)} == pair for r in sb[0]), t + 'every look record: the look\'s hands and feet, no other', sb[0][:1])
            add(pair <= set(sb[1]) and pair <= sb[2], t + 'hands and feet worn, with their drawing records', (sb[1], got))
            add(form_of(both, who) == form_of(face, who) == form_of(b, who), t + 'the body form (build, sliders) stays', (form_of(both, who)[:1], form_of(b, who)[:1]))
            add(heads(both, who) == heads(face, who), t + 'the face, hair and the rest stay those of the face change', (heads(both, who)[:1], heads(face, who)[:1]))
            s0, s1 = fl.Save(face), fl.Save(both)
            li = s0.index(CL.LOOKS)
            add(all(x == y for i, (x, y) in enumerate(zip(s0.secs, s1.secs)) if i != li), t + 'nothing else of the save changes')
            add(LS.apply(raw, inv, look) == raw and LS.apply(both, inv, look) == both, t + 'twice = once (also after the drawing records were ordered)')
            late = {x['kit'] for x in stay_on.late(both, (inv,))[0]['late']}
            add(not set(got['hands']) & late, t + 'the upper body skin has one of the places the game keeps', late)
            played = TS.game_saves(both, inv)
            add(skin_of(played, who)[0] == sb[0] and pair - late <= skin_of(played, who)[2], t + 'after a save in the game the skin stays (but what stay_on says is late)', (skin_of(played, who)[1], late))
            home = A.prepare(both, {'changes': [A.look(both, inv, 'own', False)]})[0]
            add(isinstance(home, bytes) and skin_of(home, who)[0] == skin_of(b, who)[0] and form_of(home, who) == form_of(b, who), t + 'back to the own look: the own skin and form',
                getattr(home, 'code', None) or (skin_of(home, who)[0][:1], skin_of(b, who)[0][:1]))
    except Exception:                                        # noqa: BLE001
        import traceback
        add(False, 'no crash', traceback.format_exc()[-400:])
    finally:
        for k, v in was.items():
            setattr(app, k, v)
        app.STATE['slots'] = slots
    return res


def take_face(job):
    """Part P (2026-12-23): the switch of the page's "Take from this NPC" row: Character Swap's face alone ('take': ['face']) with
    'skinMatch' through the app's own Prepare: the face is that person's (read: took face, nothing to put on again), the body skin is the
    person's, the body form stays the own, after a save in the game the same, and Back gives the same bytes as Back after the face alone."""
    import test_stay_on as TS
    import app
    f, b, inv, seed = job
    who, rnd, res = LP.WHO[inv], random.Random(seed), []
    tag = 'P %s %s ' % (os.path.basename(os.path.dirname(f))[:12], who)
    add = lambda c, w, d='': res.append((bool(c), tag + w, d)) or bool(c)      # noqa: E731
    was, slots = {k: getattr(app, k) for k in ('DATA', 'uploaded', '_import_slot')}, app.STATE.get('slots')
    try:
        pool = [x[1] for x in CH._TABLE if x[0] == inv and CH.take_parts(inv, x[1]).get('skin') and 'body' in CH.take_parts(inv, x[1])['has']]    # (part S: the street people)
        add(all(LS.can(inv, k) and 'body' in CH.take_parts(inv, k)['has'] and CH.take_parts(inv, k).get('split', True) for k in pool) and len(pool) > 60,
            'the rows that offer it: a skin, a body of its own, not only whole', len(pool))
        for look in rnd.sample(pool, 2):
            t = tag + look + ': '
            add(CH.take_parts(inv, look).get('skin') is True, t + 'the row says the skin can be matched')
            row = lambda x: next(r for r in CH.read(x) if r['inv'] == inv)         # noqa: E731
            A = TS.App()
            ch = dict(A.look(b, inv, look, False), take=['face'])
            face = A.prepare(b, {'changes': [ch]})[0]
            if not isinstance(face, bytes):
                add(True, t + 'face alone refused (not ours)', getattr(face, 'code', face))
                continue
            home0 = A.prepare(face, {'changes': [A.look(face, inv, 'own', False)]})[0]
            A2 = TS.App()
            both = A2.prepare(b, {'changes': [dict(A2.look(b, inv, look, False), take=['face'], skinMatch=True)]})[0]
            if not add(isinstance(both, bytes), t + 'face alone with "Match body to head" goes through', getattr(both, 'code', None) and (both.code, both.detail)):
                continue
            got = LS.pieces(inv, look)
            pair = set(got['hands'] + got['feet'])
            sb = skin_of(both, who)
            add(all(set(r) & {k for k in r if LS.fits(who, k)} == pair for r in sb[0]) and pair <= set(sb[1]), t + 'the person\'s hands and feet in every look record and worn', sb[0][:1])
            add(form_of(both, who) == form_of(b, who), t + 'the body form stays the own')
            r = row(both)
            add((r.get('took') or {}).get('look') == look and 'face' in r['took']['parts'] and not r['again'], t + 'reads as that person\'s face, nothing to put on again', (r['now'], r.get('took'), r['again']))
            g = TS.game_saves(both, inv)
            add(skin_of(g, who)[0] == sb[0] and not row(g)['again'] and (row(g).get('took') or {}).get('look') == look, t + 'after a save in the game the same', (row(g).get('took'), row(g)['again']))
            home = A2.prepare(both, {'changes': [A2.look(both, inv, 'own', False)]})[0]
            add(isinstance(home, bytes) and home == home0, t + 'Back gives the same bytes as Back after the face alone', getattr(home, 'code', None))
            add(isinstance(home, bytes) and skin_of(home, who)[0] == skin_of(b, who)[0], t + 'Back: the own skin')
            for A_ in (A, A2):
                import shutil
                shutil.rmtree(A_.tmp, ignore_errors=True)
    except Exception:                                        # noqa: BLE001
        import traceback
        add(False, 'no crash', traceback.format_exc()[-400:])
    finally:
        for k, v in was.items():
            setattr(app, k, v)
        app.STATE['slots'] = slots
    return res


def street(job):
    """Part S (2026-12-23 MATCH BODY TO FACE): on a real save, for a dark, a tan and a pale street face and one story face (face alone):
    the face with "Match body to face" through the app's Prepare, together with a shop hat and a barber hairstyle: the skin of the colour of
    the face (or the person's own) in every look record and worn, its drawing records, read() 'skin' {can, on, tone, worn}, the look still
    reads as itself with nothing to put on again, also after a simulated save in the game; then the next face WITHOUT the match: no skin
    of the last one is left; the switch off (look None, skinMatch false) gives the own skin back; Back to the own look: the save byte for
    byte as Back without the match does."""
    import shutil
    import test_stay_on as TS
    import test_swap_faults as SF
    import app
    from sgx164 import barber as BB
    f, b, inv, seed = job
    who, rnd, res = LP.WHO[inv], random.Random(seed), []
    tag = 'S %s %s ' % (os.path.basename(os.path.dirname(f))[:12], who)
    add = lambda c, w, d='': res.append((bool(c), tag + w, d)) or bool(c)      # noqa: E731
    was, slots = {k: getattr(app, k) for k in ('DATA', 'uploaded', '_import_slot')}, app.STATE.get('slots')
    row = lambda x: next(r for r in CH.read(x) if r['inv'] == inv)             # noqa: E731
    worn = lambda x: sorted(k for k, _ in CH._state(CH._section(x), inv)['kits'][CH.PA.MAIN] if LS.fits(who, k))     # noqa: E731
    lum = lambda t: sum(int(t[i:i + 2], 16) for i in (1, 3, 5))                # noqa: E731
    try:
        rows = sorted((x for x in CH.looks() if x['inv'] == inv and x['kind'] == 'people' and x.get('skinTone')), key=lambda x: lum(x['skinTone']))
        story = [x['id'] for x in CH.looks() if x['inv'] == inv and x['kind'] in ('story', 'cast') and x.get('skin') and 'body' in x['has'] and x.get('split', True) is not False]
        picks = [(rows[rnd.randrange(len(rows) // 5)]['id'], None, 'dark'), (rows[len(rows) // 2 + rnd.randrange(len(rows) // 5)]['id'], None, 'tan'),
                 (rows[-1 - rnd.randrange(len(rows) // 5)]['id'], None, 'pale'), (rnd.choice(story), ['face'], 'story')]
        own0 = worn(b)
        A0 = TS.App()                                        # the face with the match alone, and Back: the save byte for byte
        alone = A0.prepare(b, {'changes': [dict(A0.look(b, inv, picks[0][0]), skinMatch=True)]})[0]
        if add(isinstance(alone, bytes), 'the dark face with the match alone goes through', getattr(alone, 'code', None)):
            add(A0.prepare(alone, {'changes': [A0.look(alone, inv, 'own')]})[0] == b, 'and Back gives the save byte for byte')
        shutil.rmtree(A0.tmp, ignore_errors=True)
        for look, take, kind in picks:
            t = '%s %s (%s): ' % (kind, look, '+'.join(take or ['whole']))
            A = TS.App()
            ch = dict(A.look(b, inv, look), skinMatch=True, **({'take': take} if take else {}))
            hat, style = SF.shop(inv, SF.HAT), next(iter(BB.OFFER[who]['style']))['id']
            got = A.prepare(b, {'changes': [ch], 'wearNow': [{'inv': inv, 'on': [list(hat)], 'off': []}], 'barber': {who: {'style': style}}})[0]
            if not add(isinstance(got, bytes), t + 'goes through with a hat and a hairstyle', getattr(got, 'code', None) and (got.code, getattr(got, 'detail', ''))):
                continue
            sk = LS.pieces(inv, look)
            pair = sorted(set(sk['hands'] + sk['feet']))
            add(worn(got) == pair, t + 'the skin is worn', (worn(got), pair))
            add(set(pair) <= {CL._kitid(e) for e in CL.worn_state(fl.Save(got).text(CL.LOOKS), who)['cache'][1]}, t + 'with its drawing records')
            r = row(got)
            add(r['now'] == look and not r['again'], t + 'reads as that look, nothing to put on again', (r['now'], r.get('took'), r['again']))
            add(r['skin']['on'] and r['skin']['can'] and r['skin']['tone'] == sk['tone'], t + "read()'s skin: on, can, its tone", r['skin'])
            import wear_now as W
            add(hat[0] in {k for k, _, st in W.read(got)[inv]['on'] if st}, t + 'the hat is on too')
            g = TS.game_saves(got, inv)
            add(row(g)['now'] == look and not row(g)['again'] and worn(g) == pair, t + 'after a save in the game the same', (row(g)['now'], row(g)['again'], worn(g)))
            nxt = next(x['id'] for x in rows if x['id'] not in {p[0] for p in picks})
            n2 = A.prepare(g, {'changes': [A.look(g, inv, nxt)]})[0]
            if add(isinstance(n2, bytes), t + 'the next face without the match goes through', getattr(n2, 'code', None)):
                add(worn(n2) == own0 and not row(n2)['skin']['on'], t + 'the next face without the match: no skin of the last one left', (worn(n2), own0))
            n3 = A.prepare(got, {'changes': [{'src': 'characters', 'inv': inv, 'idx': 0, 'value': 0, 'newValue': 1, 'look': None, 'skinMatch': False}]})[0]
            if add(isinstance(n3, bytes), t + 'the switch off goes through', getattr(n3, 'code', None) and (n3.code, getattr(n3, 'detail', ''))):
                start = sorted(k for k in CL.OWN_LOOK[who]['body'] if LS.fits(who, k))
                add(worn(n3) in (own0, [k for k in start if k in worn(n3)]) and not set(pair) & set(worn(n3)) and row(n3)['now'] == look and not row(n3)['skin']['on'],
                    t + 'the switch off: no matched skin left (the own one, else the start one), the look stays', (worn(n3), own0, row(n3)['now']))
                n4 = A.prepare(n3, {'changes': [{'src': 'characters', 'inv': inv, 'idx': 0, 'value': 0, 'newValue': 1, 'look': None, 'skinMatch': True}]})[0]
                add(isinstance(n4, bytes) and worn(n4) == pair, t + 'and on again for the face that is on', getattr(n4, 'code', None) or worn(n4))
            home = A.prepare(got, {'changes': [A.look(got, inv, 'own')]})[0]
            A2 = TS.App()                                    # (an App takes the app's folder over: A's Prepares come first)
            plain = A2.prepare(b, {'changes': [dict(A2.look(b, inv, look), **({'take': take} if take else {}))], 'wearNow': [{'inv': inv, 'on': [list(hat)], 'off': []}], 'barber': {who: {'style': style}}})[0]
            home0 = A2.prepare(plain, {'changes': [A2.look(plain, inv, 'own')]})[0] if isinstance(plain, bytes) else None
            add(isinstance(home, bytes) and isinstance(home0, bytes) and CH._section(home) == CH._section(home0), t + 'Back: the looks the same bytes as Back without the match (the hat and hairstyle rows are new rows each time)',
                getattr(home, 'code', None))
            for A_ in (A, A2):
                shutil.rmtree(A_.tmp, ignore_errors=True)
    except Exception:                                        # noqa: BLE001
        import traceback
        add(False, 'no crash', traceback.format_exc()[-1500:])
    finally:
        for k, v in was.items():
            setattr(app, k, v)
        app.STATE['slots'] = slots
    return res


def monsters():
    """Part M (2026-12-23, SHARE: "the match with a monster's face is lost after a game save"): a monster's face alone with the match, on
    test saves 5 and 6: the skin reads as on, and still after a simulated save in the game; where the row offers it, it holds."""
    import shutil
    import test_stay_on as TS
    for n in (5, 6):
        b = TS.save(n)
        for inv, look in ((1, 'lord_demon'), (0, 'demon_save'), (1, 'alien'), (1, 'kyle_monster'), (0, 'farm_monster')):
            tp = CH.take_parts(inv, look)
            if not tp.get('skin') or 'face' not in tp['has']:
                continue
            t = 'M save%02d %s: ' % (n, look)
            A = TS.App()
            r = A.prepare(b, {'changes': [dict(A.look(b, inv, look), take=['face'], skinMatch=True)]})[0]
            if check(isinstance(r, bytes), t + 'the face with the match goes through', getattr(r, 'code', None)):
                x = next(y for y in CH.read(r) if y['inv'] == inv)
                g = TS.game_saves(r, inv)
                y = next(z for z in CH.read(g) if z['inv'] == inv)
                check(x['skin']['on'] and x['skin']['can'] and not x['again'], t + 'the match is on, nothing to put on again', (x['skin'], x['again']))
                check(y['skin']['on'] and not y['again'] and y['now'] == x['now'], t + 'and after a save in the game', (y['skin'], y['again'], y['now']))
            shutil.rmtree(A.tmp, ignore_errors=True)


if __name__ == '__main__':
    import concurrent.futures as cf
    part_a()
    if sys.argv[1:] == ['M']:
        monsters()
    elif sys.argv[1:] == ['S']:                                # 2026-12-23: Match body to face, street people and the switch
        import test_eyes as TE
        use = TE.real(12)
        with cf.ProcessPoolExecutor(max_workers=6) as ex:
            for res in ex.map(street, [(f, b, inv, 900 + i * 2 + inv) for i, (f, b) in enumerate(use) for inv in (0, 1)], chunksize=1):
                for c, w, d in res:
                    check(c, w, d)
    elif sys.argv[1:] == ['P']:                                # 2026-12-23: the switch through the app's Prepare alone
        import test_eyes as TE
        use = TE.real(6)
        with cf.ProcessPoolExecutor(max_workers=4) as ex:
            done = 0
            for res in ex.map(take_face, [(f, b, inv, 700 + i * 2 + inv) for i, (f, b) in enumerate(use) for inv in (0, 1)], chunksize=1):
                for c, w, d in res:
                    check(c, w, d)
                    done += bool(c) and w.endswith('Back gives the same bytes as Back after the face alone')
        check(done >= len(use) * 2, 'P: most faces were really matched and taken back, not only refused', done)
        print('P: %d real saves x 2 characters, %d looks matched and back' % (len(use), done))
    elif sys.argv[1:] != ['A']:
        import test_eyes as TE
        use = TE.real(10)
        jobs = [(f, b, inv, 300 + i * 2 + inv) for i, (f, b) in enumerate(use) for inv in (0, 1)]
        with cf.ProcessPoolExecutor(max_workers=4) as ex:
            done = 0
            for res in ex.map(one, jobs, chunksize=1):
                for c, w, d in res:
                    check(c, w, d)
                    done += 'twice = once' in w
        check(done >= len(jobs) * 2, 'B: most looks were really matched, not only refused', done)
        print('B: %d real saves x 2 characters, %d looks matched' % (len(use), done))
    print('look_skin: %d passed, %d failed' % (ok, bad))
    sys.exit(1 if bad else 0)
