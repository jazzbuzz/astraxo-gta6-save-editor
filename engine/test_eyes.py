# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
# Astra XO by JazzBuzz, GPL-3.0
"""2.2.0 (Trial) eyes of other characters (look_parts kind 'eyes'). Part A needs no save: the offer is exactly npc_ids.eye_choices (14 each,
drawing data, not own), the one seen on a PS5 says so, the refusals, part_code's cards. Part B on about 20 real saves of this PC (read only,
copies in memory), both characters, each write checked on its own (test_look_parts.planned): on, another pair in its place, off with the
kept copy byte for byte (in any order), off without a copy gives the own eyes (or a swap look's), twice = once; over a story look and a
street look; after a save in the game. Part C with the app's whole Prepare (test_stay_on.App, a folder of its own, no PS5): a look and
eyes in one Prepare = in two (test_look_parts.one_prepare), eyes with hair, tattoos and clothes in one Prepare, a second swap over the
eyes, back to the own look, a look from IDs with its own eye pick and an eye part (the part goes on top; Take off gives the pick back).
Run: python -I -B -X utf8 engine/test_eyes.py [A | B | C] (default B and C; EYES_PROCS workers, 4)"""
import os, random, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import characters as CH
import look_parts as LP
import npc_ids
from sgx import charlooksdata as CD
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


EYES = {w: [e for e in LP.offer()[w] if e['kind'] == 'eyes'] for w in LP.WHO}


def eyes_of(b, who):
    """(eye kits of each record with a head, of the worn record, of the drawing list)."""
    t = LP._texts(b)[1]
    s = LP._state(t, who)
    role = lambda k: LP._role(who, k) == 'eyes'                    # noqa: E731
    return ([tuple(k for k, _ in ks if role(k)) for _, _, ks in s['recs']], [k for k, _ in s['st']['kits'][1] if role(k)],
            [CL._kitid(x) for x in s['st']['cache'][1] if role(CL._kitid(x))])


def copies(new, at=1000):
    out = {}
    for n, (w, c) in enumerate(new):
        out.setdefault(w, []).append(dict(c, slot='s', game='g', at=at + n, who=w))
    return out


def more(a, b):
    return {w: a.get(w, []) + b.get(w, []) for w in set(a) | set(b)}


# ---------------------------------------------------------------- A. no save needed
def part_a():
    import part_code as PC
    for inv, w in enumerate(LP.WHO):
        ch = npc_ids.eye_choices(w)['choices']
        es = EYES[w]
        check(len(es) == 14 and [e['kits'] for e in es] == [[c['kit']] for c in ch], '%s: the 14 eyes are exactly npc_ids.eye_choices, in its order' % w,
              [e['id'] for e in es])
        for e, c in zip(es, ch):
            k = e['kits'][0]
            good = (e['id'] == '%s-eyes-%s' % (w[0], k) and e['eyeOf'] == c['name'] == e['names'][0] and k in CL.ALL_CACHE
                    and k not in CD.OWN[w] and k not in CH._OWN_TOO[inv] and LP._role(w, k) == 'eyes' and e['trial'] is True and e['looks']
                    and (e['colour'] is None or isinstance(e['colour'], str) and len(e['colour']) == 7 and e['colour'][0] == '#')
                    and (e['colour'] is None) == (e['eye3d'] is None)
                    and all(any(kk == k for kk, _ in CL.PRESETS[(w, CH._SG[(inv, i)])]['face']) for i in e['looks']))
            check(good, 'eye entry: id, name, drawing data, not own, the looks that wear it', e)
        check(all(LP.entry(w, e['id']) is e for e in es), '%s: entry() finds them' % w)
    check([e['id'] for w in LP.WHO for e in EYES[w] if e['seen']] == ['l-eyes-56fa904d'] and LP.entry('lucia', 'l-eyes-56fa904d')['seen'] == 'eyes_ps5',
          'only the eyes players saw on a PS5 say so; all others are not tried')
    check(all(LP.entry(w, i) for w, i in (('lucia', 'l-eyes-5ef19adc'), ('jason', 'j-eyes-4489cea8'), ('jason', 'j-eyes-8441b308'))), 'the demon eyes are offered')
    import look_parts_eyes as LE
    alb = {npc_ids._albedo(e['kits'][0]): e for e in EYES['lucia'] if e['colour']}
    check(all(e['colour'] == alb[npc_ids._albedo(e['kits'][0])]['colour'] and e['eye3d'] == alb[npc_ids._albedo(e['kits'][0])]['eye3d']
              for w in LP.WHO for e in EYES[w] if e['colour']) and len(LE.EYE_COLOUR) == 28,
          'every colour is the one of the Lucia look with the same eye picture (Albedo); 28 in the table')
    check('eyes' in LP.ONE and all('eyes' in LP.KINDS[w] for w in LP.WHO), 'KINDS and ONE have eyes')
    le, je = EYES['lucia'], EYES['jason']
    for choice, code, what in [
            ({'lucia': {'on': [{'id': le[0]['id']}, {'id': le[1]['id']}]}}, 'bad_request', 'two pairs of eyes at once'),
            ({'jason': {'on': [{'id': le[0]['id']}]}}, 'not_offered', "Lucia's eyes on Jason"),
            ({'lucia': {'on': [{'id': le[0]['id'], 'colour': 'its'}]}}, 'bad_request', 'a colour for eyes'),
            ({'lucia': {'on': [{'id': 'l-eyes-9b098d4e'}]}}, 'not_offered', "Lucia's own eyes as a part")]:
        try:
            LP._choice(choice)
            got = None
        except LP.PartsError as e:
            got = e.code
        check(got == code, 'refused: ' + what, got)
    check(not LP.fits('lucia', 'adb206b7', 'eyes', LP._mine('lucia')) and LP.fits('lucia', '9b098d4e', 'eyes', LP._mine('lucia')),
          'an eye part takes the place of the eyes, never of the eye covers')
    # the paste box: the 28 become a card that puts them on, every other eye code says whose eyes it is
    for inv, w in enumerate(LP.WHO):
        for e in EYES[w]:
            r = PC.read(e['kits'][0])
            check(r and r[0]['kind'] == 'eyes' and r[0]['how'] == 'lp' and r[0]['id'] == e['id'] and r[0]['who'] == inv and r[0]['from'][0] == e['eyeOf'],
                  'paste box: an eye of the offer is a card that puts it on', (e['id'], r))
    offered = {k for w in LP.WHO for e in EYES[w] for k in e['kits']}
    others = sorted({k for (w, sg), p in CL.PRESETS.items() if sg != 'own' for k, _ in p.get('face') or () if CL.ROLES.get(k) == 'eyes'} - offered)
    rnd = random.Random(7)
    for k in rnd.sample(others, 12):
        r = PC.read(k)
        check(r and all(x['kind'] == 'body' and x['id'] == 'eyes' and x['how'] is None for x in r), 'paste box: other eyes say whose they are, never a card that puts them on', (k, r))
    own = PC.read('9b098d4e')
    check(own and own[0]['how'] is None, "paste box: Lucia's own eyes are no card that puts them on", own)


# ---------------------------------------------------------------- B. real saves, the writer alone
def one_save(job):
    import test_look_parts as TL
    import test_stay_on as TS
    f, b, inv, seed = job
    who, rnd, res = LP.WHO[inv], random.Random(seed), []
    add = lambda c, w, d='': res.append((bool(c), 'B %s %s: %s' % (os.path.basename(os.path.dirname(f))[:12], who, w), d))      # noqa: E731
    try:
        own = eyes_of(b, who)
        e1, e2 = rnd.sample(EYES[who], 2)
        if inv == 0 and rnd.random() < .5:
            e1 = LP.entry(who, 'l-eyes-56fa904d')
            e2 = e2 if e2 is not e1 else EYES[who][1]
        c1 = {who: {'on': [{'id': e1['id']}]}}
        out, log, new = LP.apply(b, c1)
        add(TL.planned(b, out, who, [(e1, None)]) is None, 'on: only the planned bytes', TL.planned(b, out, who, [(e1, None)]))
        got = eyes_of(out, who)
        k1 = e1['kits'][0]
        add(all(r == (k1,) for r in got[0]) and got[1] == [k1] and got[2] == [k1], 'on: in every look record, the worn record and the drawing list once', got)
        add(LP.apply(out, c1)[0] == out, 'twice = once')
        r = next(c for c in LP.read(out)['characters'] if c['who'] == who)
        add([x['id'] for x in r['on'] if x['kind'] == 'eyes'] == [e1['id']] and not r['on'][0]['look'], 'read back as on, not the look\'s', r['on'])
        played = TS.game_saves(out, inv)
        add(eyes_of(played, who)[0] == got[0] and k1 in eyes_of(played, who)[2], 'still on after a save in the game', eyes_of(played, who))
        kept = copies(new)
        c2 = {who: {'on': [{'id': e2['id']}]}}
        out2, _, new2 = LP.apply(out, c2)
        g2 = eyes_of(out2, who)
        add(TL.planned(b, out2, who, [(e2, None)]) is None and all(r == (e2['kits'][0],) for r in g2[0]) and g2[1] == [e2['kits'][0]] and k1 not in g2[2],
            'another pair takes the place of the first, nothing of the first is left', g2)
        kept2 = more(kept, copies(new2, 2000))
        back1 = LP.apply(out2, {who: {'off': [e2['id']]}}, kept2)[0]
        add(back1 == out, 'Take off the second: the first pair back, byte for byte')
        add(LP.apply(back1, {who: {'off': [e1['id']]}}, kept2)[0] == b, 'then the first: the save as it was, byte for byte')
        add(LP.apply(out, {who: {'off': [e1['id']]}}, kept)[0] == b, 'Take off with the copy: byte for byte')
        nocopy = LP.apply(out, {who: {'off': [e1['id']]}})[0]
        add(eyes_of(nocopy, who)[0] == own[0] and k1 not in eyes_of(nocopy, who)[1] + eyes_of(nocopy, who)[2] and TL.planned(b, nocopy, who, []) in (None, 'the pointers are not on the outfit worn'),
            'Take off without a copy: the own eyes, nothing of the part', (own, eyes_of(nocopy, who)))
        # over a story look and a street look of Character Swap (characters.apply, as the swap writes it)
        for kind in ('story', 'people'):
            pool = [x['id'] for x in CH.looks() if x['inv'] == inv and x.get('kind') == kind and not x.get('whole')]
            for lk in rnd.sample(pool, len(pool))[:6]:
                try:
                    look, _ = CH.apply(b, [{'inv': inv, 'look': lk, 'clothes': rnd.random() < .5}])
                except CH.PlayAsError:
                    continue
                theirs = [k for k, _ in CH._preset(inv, lk)['face'] if LP._role(who, k) == 'eyes']
                e = next(x for x in rnd.sample(EYES[who], 14) if x['kits'][0] not in theirs)
                try:
                    o, _, nw = LP.apply(look, {who: {'on': [{'id': e['id']}]}})
                except LP.PartsError as x:
                    add(x.code in ('no_cache', 'whole_look'), 'over a %s look: refused only for a reason' % kind, (lk, x.code, x.detail))
                    break
                tag = 'over the %s look %s: ' % (kind, lk)
                add(TL.planned(look, o, who, [(e, None)]) is None, tag + 'only the planned bytes', TL.planned(look, o, who, [(e, None)]))
                add(LP.looks(o)[who] == LP.looks(look)[who], tag + 'the look stays on', (LP.looks(o), LP.looks(look)))
                add(LP.apply(o, {who: {'off': [e['id']]}}, copies(nw))[0] == look, tag + 'Take off with the copy: the look back, byte for byte')
                nc = LP.apply(o, {who: {'off': [e['id']]}})[0]
                ge = eyes_of(nc, who)
                add(theirs and all(r == tuple(theirs) for r in ge[0]) and ge[1] == eyes_of(look, who)[1] and LP.looks(nc)[who] == LP.looks(look)[who],
                    tag + "Take off without a copy: the look's own eyes, in the records and worn", (theirs, ge, eyes_of(look, who)))
                if theirs and theirs[0] in {k for x in EYES[who] for k in x['kits']}:
                    r = next(c for c in LP.read(look)['characters'] if c['who'] == who)
                    add(any(x['kind'] == 'eyes' and x['look'] for x in r['on']), tag + "its own eyes read as the look's", r['on'])
                break
    except Exception:                                    # noqa: BLE001
        import traceback
        add(False, 'no crash', traceback.format_exc()[-400:])
    return res


# ---------------------------------------------------------------- C. the app's whole Prepare
def prepares(job):
    import app
    import test_look_parts as TL
    import test_stay_on as TS
    f, b, inv, seed = job
    who, rnd, res = LP.WHO[inv], random.Random(seed), []
    tag = 'C %s %s: ' % (os.path.basename(os.path.dirname(f))[:12], who)
    add = lambda c, w, d='': res.append((bool(c), tag + w, d))      # noqa: E731
    was, slots = {k: getattr(app, k) for k in ('DATA', 'uploaded', '_import_slot')}, app.STATE.get('slots')
    said = lambda x: 'saved' if isinstance(x, bytes) else (getattr(x, 'detail', None) or getattr(x, 'code', x))      # noqa: E731

    def run(*bodies):
        A, x, out = TS.App(), b, []
        for look_, extra in bodies:
            if isinstance(x, bytes):
                ch = [dict(A.look(x, inv, look_[0], look_[1]), **look_[2])] if look_ else []
                x = A.prepare(x, dict(extra, changes=ch))[0]
            out.append(x)
        return out
    try:
        a, z = TS.some_looks(inv, rnd, 2)
        e = rnd.choice([x for x in EYES[who] if not {k for k, _ in CH._preset(inv, a)['face'] + CH._preset(inv, z)['face']} & set(x['kits'])])
        k = e['kits'][0]
        on = {'parts': {who: {'on': [{'id': e['id']}]}}}
        off = {'parts': {who: {'off': [e['id']]}}}
        # with hair and tattoos of others and the look's clothes, in one Prepare
        hair = rnd.choice([x for x in LP.offer()[who] if x['kind'] == 'hair' and not {kk for kk, _ in CH._preset(inv, a)['hair']} & set(x['kits'])])
        tat = rnd.choice([x for x in LP.offer()[who] if x['kind'] == 'tattoos'])
        all3 = {'parts': {who: {'on': [{'id': e['id']}, {'id': hair['id'], 'colour': 'its'}, {'id': tat['id']}]}}}
        one, = run(((a, True, {}), all3))
        if not isinstance(one, bytes):
            add(said(one) and 'no_cache' in str(said(one)) or 'whole' in str(said(one)), 'look, eyes, hair and tattoos: refused only for a reason', said(one))
        else:
            t = LP._texts(one)[1]
            have = {x['id'] for x in LP.read_text(t, who)}
            add({e['id'], hair['id'], tat['id']} <= have and LP.looks(one)[who] not in (None, 'own'), 'a look with clothes, eyes, hair and tattoos in one Prepare: all on', (a, have))
            ge = eyes_of(one, who)
            add(all(r == (k,) for r in ge[0]) and ge[1] == [k] and k in ge[2], 'the eyes in every record, worn, with their drawing record', ge)
            played = TS.game_saves(one, inv)
            add(k in eyes_of(played, who)[2] and LP.looks(played)[who] == LP.looks(one)[who], 'after a save in the game: the look and the eyes stay', eyes_of(played, who))
        # a look and the eyes in one Prepare = in two; second swap; back to the own look
        first, second, home = run(((a, False, {}), on), ((z, False, {}), {}), (('own', False, {}), {}))
        alone, second_alone, home_alone = run(((a, False, {}), {}), ((z, False, {}), {}), (('own', False, {}), {}))
        if isinstance(first, bytes) and isinstance(alone, bytes):
            add(k in {kk for r in eyes_of(first, who)[0] for kk in r}, 'look and eyes in one Prepare: the eyes are on', eyes_of(first, who))
            if isinstance(second_alone, bytes):
                add(isinstance(second, bytes) and LP.looks(second)[who] == LP.looks(second_alone)[who] and k not in eyes_of(second, who)[1] + [kk for r in eyes_of(second, who)[0] for kk in r],
                    'a second swap over look and eyes: the second look with its own eyes', (said(second), eyes_of(second, who) if isinstance(second, bytes) else None))
                add(isinstance(home, bytes) and LP.looks(home)[who] == 'own' and eyes_of(home, who)[0] == eyes_of(b, who)[0],
                    'and back to the own look: the own eyes', (said(home), eyes_of(home, who) if isinstance(home, bytes) else None))
        # the own look with the eyes, a swap over it, the own look back: the eyes are back; then off: as the save was
        mine, over, back, clean = run((None, on), ((a, False, {}), {}), (('own', False, {}), {}), (None, off))
        if isinstance(mine, bytes) and isinstance(over, bytes):
            add(LP.looks(over)[who] == LP.looks(alone)[who] if isinstance(alone, bytes) else True, 'a swap over the eyes: the look goes on', LP.looks(over))
            add(isinstance(back, bytes) and eyes_of(back, who)[0] == eyes_of(mine, who)[0], 'the own look back: with the eyes again (UNDER A SWAP)',
                (said(back), eyes_of(back, who) if isinstance(back, bytes) else None, eyes_of(mine, who)))
            add(isinstance(clean, bytes) and eyes_of(clean, who)[0] == eyes_of(b, who)[0], 'and Take off then gives the own eyes', said(clean))
        # a look from IDs with its own eye pick, and an eye part in the same Prepare: the part goes on top, Take off gives the pick
        p = CH._preset(inv, a)
        pick = rnd.choice([c['kit'] for c in npc_ids.eye_choices(who)['choices'] if c['kit'] != k])
        try:
            npc = npc_ids.read(who, '\n'.join('0x' + kk for g in ('face', 'hair', 'body') for kk, _ in p[g]), eyes=pick)['npc']
        except npc_ids.NpcError:
            npc = None
        if npc:
            put = ('npc', False, {'npc': npc})
            both, bare = run((put, on), (None, off))
            if isinstance(both, bytes):
                ge = eyes_of(both, who)
                add(all(r == (k,) for r in ge[0]) and ge[1] == [k], 'a list from IDs with its eye pick and an eye part: the part is on', ge)
                gb = eyes_of(bare, who) if isinstance(bare, bytes) else None
                add(gb and all(r == (pick,) for r in gb[0]), "and Take off gives the list's own pick back", (said(bare), gb))
            else:
                add('no_cache' in str(said(both)), 'list from IDs and an eye part: refused only for a reason', said(both))
        # the general rule of test_look_parts F, with eyes
        r, end = TL.one_prepare((f, b, inv, a, rnd.random() < .5, 'eyes', seed))
        res += [(c, tag + w, d) for c, w, d in r]
        add(end in ('done', 'part refused', 'look refused'), 'F with eyes ran to its end', end)
    except Exception:                                        # noqa: BLE001
        import traceback
        add(False, 'no crash', traceback.format_exc()[-400:])
    finally:
        for kk, v in was.items():
            setattr(app, kk, v)
        app.STATE['slots'] = slots
    return res


def real(n=20):
    import test_look_parts as TL
    got = [(f, b) for f, b in TL.saves() if set(LP.looks(b).values()) == {'own'}]
    rnd = random.Random(20261222)
    rnd.shuffle(got)
    return got[:n]


if __name__ == '__main__':
    import concurrent.futures as cf
    part_a()
    want = sys.argv[1] if sys.argv[1:] else 'BC'
    if want != 'A':
        use = real()
        print('B/C: %d real saves' % len(use))
        jobs = [(f, b, inv, 100 + i * 2 + inv) for i, (f, b) in enumerate(use) for inv in (0, 1)]
        with cf.ProcessPoolExecutor(max_workers=int(os.environ.get('EYES_PROCS', '4'))) as ex:
            for fn in [x for k, x in (('B', one_save), ('C', prepares)) if k in want]:
                for res in ex.map(fn, jobs, chunksize=1):
                    for c, w, d in res:
                        check(c, w, d)
    print('eyes: %d passed, %d failed' % (ok, bad))
    sys.exit(1 if bad else 0)
