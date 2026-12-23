# Written by lm3dptfy (https://github.com/lm3dptfy), GPL-3.0; changed by Astra XO.
# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these lines and every other credit in this file.
"""2026-12-14 Hair editor (Trial): Save Garage's Barber (engine/sgx/barber.py, by NotHGM, unchanged) through the app.
Part A needs no save, PS5 or network (it runs on GitHub, CI_TESTS): every refusal of the Barber has words, a broken or
wrong request is refused as barber_refused and never dropped, the library editor refuses hair, both /api/patch routes
hand it on, /api/barber is there. Part B runs only where the editor's own downloads are in this home folder (the
maintainer's PC; name parts, as in "test_barber_editor.py C E", to run only those, so that they can run side by side):
on each real save, a story hairstyle and a story beard go on, are read back worn, twice = once, and
nothing but the looks and the inventory changes; one of the 56 more beards (barber_more.py, six.mics.dev's ids) goes on,
is read back by name, and the story beard goes back on over it."""
import contextlib, glob, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
PARTS = ''.join(sys.argv[1:]).upper() or 'BCDEF'             # part A always runs
import app

ok = bad = 0
def check(c, what, detail=''):
    global ok, bad
    if c: ok += 1; print('PASS', what)
    else: bad += 1; print('FAIL', what, detail)

def refused(fn):
    try:
        fn()
    except app.Fail as e:
        return e
    return None

@contextlib.contextmanager
def prepares():
    """2.2.0 whole Prepares (test_stay_on's App: a slot and a folder of its own, no PS5): run(save, body, ...) -> the new save (or the
    Fail) of each. Each run starts with an empty folder, so no kept copy of another one plays in. The app's own names are put back."""
    import test_stay_on as TS
    was, slots = {k: getattr(app, k) for k in ('DATA', 'uploaded', '_import_slot')}, app.STATE.get('slots')

    def run(b, *bodies):                 # one Prepare after the other on one PC, each on the save the one before made
        A, out = TS.App(), []
        for x in bodies:
            b = b if isinstance(b, app.Fail) else A.prepare(b, dict(x, changes=[A.look(b, *c) for c in x.get('look') or []]))[0]
            out.append(b)
        return out
    try:
        yield run
    finally:
        for k, v in was.items():
            setattr(app, k, v)
        app.STATE['slots'] = slots


# A. no save needed
BB, FE = app._barber_mod()
codes = {'bad_request', 'not_offered', 'barber_layout', 'barber_no_hair', 'several_rows', 'items_layout', 'item_limit', 'guid_overflow', 'verify_failed'}
check(all(c in (BB.__doc__ or '') for c in codes) and codes | {'barber_no_kind'} <= set(app.BARBER_SAY), 'every refusal the Barber names has words in BARBER_SAY', sorted(codes - set(app.BARBER_SAY)))
check(app._barber_apply(b'x', None) == (b'x', 0) and app._barber_apply(b'x', {}) == (b'x', 0), 'no hair asked: the save as it was, 0')
e = refused(lambda: app._barber_apply(b'x', {'mandy': {'style': '04978c49'}}))
check(e is not None and e.code == 'barber_refused' and e.detail == 'Hair: the change was not understood.', 'a character the Barber does not know: refused as barber_refused', e and e.detail)
e = refused(lambda: app._barber_apply(b'x', {'lucia': {'beard': 'dd236196'}}))
check(e is not None and e.code == 'barber_refused' and 'not offered' in e.detail and 'Lucia' in e.detail, 'a beard for Lucia: refused, and the reason names her', e and e.detail)
e = refused(lambda: app._barber_apply(b'x', {'jason': {'style': '9b3c1601'}}))
check(e is not None and e.code == 'barber_refused' and 'not offered' in e.detail, 'Lucia’s other-character hair for Jason: refused (not his to wear)', e and e.detail)
check(BB.BY_ID['jason']['beard'].get('dd236196', {}).get('source') == 'story' and BB.BY_ID['lucia']['style'].get('9b3c1601', {}).get('source') == 'npc',
      'the offer has Jason’s story beards and Lucia’s other-character hair')
e = refused(lambda: app.job_patch(app.LIBEDIT_FILE, [], barber={'jason': {'beard': 'dd236196'}}))
check(e is not None and e.code == 'bad_request', 'hair for the library editor’s save: bad_request, not dropped', e and e.code)
e = refused(lambda: app.barber_read('no such slot'))
check(e is not None and e.code == 'bad_slot', '/api/barber for a slot that is not there: bad_slot', e and e.code)
src = open(os.path.join(HERE, 'app.py'), encoding='utf-8').read()
check("path == '/api/barber'" in src and src.count("bb = body.get('barber') or None") == 1 and 'job_patch(slot, changes, oe, pk, cp, tr, tt, bb, lp)' in src
      and 'job_patch(LIBEDIT_FILE, changes, oe, pk, cp, tr, tt, bb, lp)' in src, 'H: /api/barber is there and both /api/patch routes hand the hair on')

import barber_more
more = [o for o in BB.OFFER['jason']['beard'] if o['source'] == 'more']
app._barber_mod()
# 1.2.7 (barber): 51, not 56: five of these kits (54c2f03c, 29cc4614, ca49803a, bb2786a7, 9ce0fb76) are what the game wears for a
# barber's beard (Royale, Short Stubble, Chevron Mustache, Garibaldi, Pencil Mustache & Chin Apron), offered now as that
# beard with its row (barber_shop.py); 78, not 70: those 51, 19 barber beards (6 + 13) and the 8 story beards
check(len(more) == 51 and len(BB.OFFER['jason']['beard']) == 78 and len({o['name'] for o in more}) == 51, 'more beards: 51 offered once (asked twice), each with its own name', len(more))
check(all(int(o['id'], 16) in BB.BEARD_KITS and not o['row'] and o['wears'] == o['id'] and o['group'] for o in more),
      'more beards: only kits the Barber already reads as Jason\'s beards, worn as a story beard is (no inventory row), each with its group')
worn = {k for o in BB.OFFER['jason']['beard'] if o['source'] == 'barber' for k in o.get('pieces') or [o['wears']]}
check(not {o['id'] for o in more} & (worn | set(BB.BEARD_WORN.values())) and len(BB.BEARD_WORN) == 19 and BB.BY_ID['jason']['beard']['dd236196']['source'] == 'story'
      and not {o['id'] for o in more} & {o['id'] for o in BB.OFFER['jason']['beard'] if o['source'] == 'story'},
      'more beards: none of the kits the barber\'s 19 beards wear (1.2.7: 6 before) or the story beards twice')
check(BB._norm({'jason': {'beard': '9690ea0f'}})[0][2]['name'] == 'Goatee 04 · straight' and BB.name(0x0e44a60a) == "Billy's goatee",
      'more beards: the Barber takes one (Goatee 04) and names a worn one (Billy\'s goatee)')
e = refused(lambda: app._barber_apply(b'x', {'lucia': {'beard': '9690ea0f'}}))
check(e is not None and e.code == 'barber_refused', 'more beards: never for Lucia', e and e.detail)

shown = app._barber_visible({'offer': BB.OFFER})['offer']['jason']['beard']
check(len(shown) == 27 and all(o['source'] != 'more' for o in shown), 'only story and barber beards offered (1.2.7: 19 barber + 8 story, 14 before)')
for o in more:
    e = refused(lambda: app._barber_apply(b'x', {'jason': {'beard': o['id']}}))
    check(e is not None and e.code == 'barber_refused', 'stale beard request refused: ' + o['id'])

def legacy_apply(data, edit):
    # Preserve low-level round-trip coverage for saves made before the PS5 report.
    if any(o.get('source') == 'more' for _, _, o in BB._norm(edit)):
        out, log = BB.apply(data, edit)
        return out, len(log)
    return app._barber_apply(data, edit)

# B. real saves, where this PC has them (not on GitHub)
saves = sorted(glob.glob(os.path.join(os.path.expanduser('~'), 'GTA6SaveEditor', 'consoles', '*', 'sessions', '*', 'dec', 'sdimg_SAVEDATASARC*', 'SARC*')),
               key=os.path.getmtime, reverse=True)[:12]
tried = 0
for f in saves if 'B' in PARTS else ():
    b = open(f, 'rb').read()
    try:
        r = BB.read(b)
    except FE:
        continue
    ch = {c['key']: c for c in r['characters']}
    if any(c['problem'] for c in ch.values()):     # 2026-12-14: another character's look on takes hair too, see C and E
        continue
    name = os.path.basename(f)
    pick = {'lucia': {'style': 'a187dec1'}, 'jason': {'beard': 'dd236196', 'style': 'f9b3548c'}}
    new, n = app._barber_apply(b, pick)
    after = {c['key']: c['current'] for c in BB.read(new)['characters']}
    check(n == 3 and after['lucia'].get('style', {}).get('id') == 'a187dec1' and after['jason'].get('beard', {}).get('id') == 'dd236196'
          and after['jason'].get('style', {}).get('id') == 'f9b3548c', '%s: a story hairstyle for each and Jason’s full beard, read back worn' % name, after)
    again, n2 = app._barber_apply(new, pick)
    check(again == new and n2 == 0, '%s: the same picks again change nothing' % name)
    from sgx import featurelib as fl, money as sg_money
    s0, s1 = fl.Save(b), fl.Save(new)
    keep = {s0.index(BB.LOOKS), s0.index(sg_money.SEC_INV)}
    check(len(s0.secs) == len(s1.secs) and all(x == y for i, (x, y) in enumerate(zip(s0.secs, s1.secs)) if i not in keep), '%s: only the looks and the inventory change' % name)
    g, n3 = legacy_apply(new, {'jason': {'beard': '9690ea0f'}})
    cur = {c['key']: c['current'] for c in BB.read(g)['characters']}['jason'].get('beard', {})
    back, n4 = app._barber_apply(g, {'jason': {'beard': 'dd236196'}})
    check(n3 == 1 and cur.get('id') == '9690ea0f' and cur.get('name') == 'Goatee 04 · straight' and n4 == 1 and back == new,
          '%s: a more beard (Goatee 04) goes on and reads back by name; the full beard goes back on to the same bytes' % name, cur)
    tried += 1
    if tried >= 4:
        break
# C. (2026-12-14, our review) together with the Characters looks and the Tattoo editor, on the same saves
import characters as C
from sgx import featurelib as fl, money as sg_money
# `new` is `old`, byte for byte, up to the end of its JSON; the zero bytes after it by their rule (at least two, the length a multiple of
# 16; test_padding.py). Not their number: a save another tool wrote (1.2.7: the SARC0013 of 2026-12-15, 1,710,962 bytes) gets the game's
# own, and Save Garage's writer never makes a file shorter than the one its edit started from (sgx/money._rebuild), so a save that was
# longer in between ends in more of them (2.2.0: 69 after a look and then hair on the SARC0006 of 2026-12-21, as in 2.1.25)
whole = lambda new, old: new.rstrip(b'\0') == old.rstrip(b'\0') and len(new) % 16 == 0 and new.endswith(b'\0\0')
def bare(b, who):
    """The save's sections, the inventory's without the character's hairstyle row: (sections, that row's item)."""
    S = fl.Save(b); i = S.index(C.INV); row = C._style(S.secs[i], who)
    return [x if k != i else BB.cut_style(x, who)[0] for k, x in enumerate(S.secs)], row and row['item']
now = lambda b: [x['now'] for x in C.read(b)]
done = 0
for f in saves if 'C' in PARTS else ():
    b = open(f, 'rb').read()
    try:
        if now(b) != ['own', 'own'] or any(c['problem'] for c in BB.read(b)['characters']):
            continue
    except (FE, app.money.SaveError, sg_money.SaveError):      # Save Garage's module has a SaveError of its own
        continue
    name = os.path.basename(f)
    # a hairstyle of another character, or a story look, is not a look of the Characters page: it must not say so, as that page
    # would offer "own look back" and the outfits would be refused (playas_look_on)
    wrong = []
    for who, kinds in BB.OFFER.items():
        for kind, offered in kinds.items():
            for o in [o for o in offered if o['source'] != 'barber']:
                new, n = legacy_apply(b, {who: {kind: o['id']}})
                if now(new) != ['own', 'own']:
                    wrong.append((who, kind, o['id'], now(new)))
    check(not wrong, '%s: with each story look and other characters\u2019 hair on, the Characters page still reads the own look' % name, wrong[:4])
    on = C.apply(b, [{'inv': 0, 'look': 'vicki', 'clothes': True, 'own': C.own(b, 0)}])[0]
    h, n = app._barber_apply(on, {'lucia': {'style': 'a187dec1'}})
    check(n == 1 and now(h)[0] == 'vicki' and {c['key']: c['current'] for c in BB.read(h)['characters']}['lucia']['style']['id'] == 'a187dec1',
          '%s: hair while Lucia wears Vicki\u2019s look: it goes on that look, and the Characters page still reads Vicki' % name, now(h))
    # 2.2.0 (a player, 2026-12-22: "whenever I add hair ... it removes my character swap"): hair and a look in ONE Prepare. Until now
    # refused; now the same save, byte for byte, as the look first and the hair after it, and the own look and hair come back after it
    look, clothes, pick = (('vicki', True, {'style': 'a187dec1'}), ('briana', False, {'style': 'e5b081a3', 'colour': '09002d44'}))[done % 2]
    with prepares() as run:
        put, hair, back = {'look': [(0, look, clothes)]}, {'barber': {'lucia': pick}}, {'look': [(0, 'own', clothes)]}
        (one, home), (bald, two), (_, plain) = run(b, dict(put, **hair), back), run(b, put, hair), run(b, put, back)
        got = {c['key']: c['current'] for c in BB.read(one)['characters']}['lucia'] if isinstance(one, bytes) else {}
        check(bool(got) and now(one)[0] == look and got['style']['id'] == pick['style'] and whole(one, two) and whole(two, one) and not whole(one, bald),
              '%s: %s and %s\u2019s look in one Prepare: both are on, the same save as one after the other' % (name, sorted(pick), look),
              one.detail if isinstance(one, app.Fail) else (now(one), got.get('style'), whole(one, two)))
        # the own look back: her own face, hair and colour, as without the salon. Only the row of a hairstyle picked over the look stays (the
        # player's own choice, as one bought in the game: characters.py WHAT ELSE IN THE SAVE), where that style has one (a story one has none)
        # and it is not the one the look came with
        its = (C._barber_of(0, look) or {}).get('style') == pick['style'] or not BB.BY_ID['lucia']['style'][pick['style']]['row']
        h1, h2 = (bare(x, 'lucia') if isinstance(x, bytes) else (None, None) for x in (home, plain))
        check(isinstance(home, bytes) and now(home) == ['own', 'own'] and h1[0] == h2[0] and (h1[1] == h2[1] if its else h1[1] == pick['style'] != h2[1]),
              '%s: then the own look back: the save is as without the salon%s' % (name, '' if its else ', only the row of the hairstyle picked over the look stays'),
              home.detail if isinstance(home, app.Fail) else (now(home), its, h1[0] == h2[0], h1[1], h2[1]))
    j, n = app._barber_apply(on, {'jason': {'beard': 'dd236196'}})
    check(n == 1 and now(j) == ['vicki', 'own'], '%s: Jason\u2019s beard still goes on then, and Lucia keeps her look' % name)
    hair = app._barber_apply(b, {'lucia': {'style': '9b3c1601'}})[0]
    back = C.apply(C.apply(hair, [{'inv': 0, 'look': 'vicki', 'clothes': True, 'own': C.own(hair, 0)}])[0], [{'inv': 0, 'look': 'own', 'clothes': True, 'own': C.own(hair, 0)}])[0]
    cur = {c['key']: c['current'] for c in BB.read(back)['characters']}['lucia']
    check(now(back) == ['own', 'own'] and cur['style']['id'] == '9b3c1601', '%s: new hair, then Vicki\u2019s look, then the own look back: the new hair is back too' % name, cur.get('style'))
    # 1.2.3: the same for Jason with Niko Bellic, whose look replaces whole look records and takes the hairstyle row: every beard,
    # one hairstyle of each source and one colour from here, then Niko, then back with the own copy: the whole save as it was
    picks = [{'beard': o['id']} for o in BB.OFFER['jason'].get('beard', ())] + [{k: next(o['id'] for o in lst if o['source'] == src)}
             for k, lst in BB.OFFER['jason'].items() if k != 'beard' for src in sorted({o['source'] for o in lst})]
    wrong, all_picks = [], len(picks)
    if done:                                                 # every pick on the first save (its time), the mixed ones on each
        picks = picks[:2] + [p for p in picks if 'beard' not in p]
    for pick in picks:
        mine = legacy_apply(b, {'jason': pick})[0]
        him = C.apply(mine, [{'inv': 1, 'look': 'hitman', 'own': C.own(mine, 1)}])[0]
        if now(mine) != ['own', 'own'] or now(him) != ['own', 'hitman'] or not whole(C.apply(him, [{'inv': 1, 'look': 'own', 'own': C.own(mine, 1)}])[0], mine):
            wrong.append((pick, now(mine), now(him)))
    e = refused(lambda: app._barber_apply(him, {'jason': {'beard': 'dd236196'}}))
    check(all_picks > 60 and len(picks) > 4 and not wrong and e is not None and 'bring the own look back first' in e.detail,
          '%s: %d hair picks for Jason, each then Niko Bellic, then back: the whole save as before Niko; hair while he is on: refused' % (name, len(picks)), wrong[:4])
    # tattoos and hair in one Prepare: the hair goes on after the tattoos and leaves them worn
    TT = app._tattoo_mod()[0]
    r = TT.read(b)
    have = r['characters']['lucia'].get('have') or {}
    item = next((o['id'] for o in r['offer'] if o.get('who') in (None, 'lucia') and not (have.get(o['id']) or {}).get('owned')), None)
    if item:
        t1 = app._tattoos_apply(b, {'add': [{'owner': 'lucia', 'item': item}]})[0]
        h1 = app._barber_apply(t1, {'lucia': {'style': 'a187dec1', 'colour': '09002d44'}})[0]
        check((TT.read(h1)['characters']['lucia']['have'].get(item) or {}).get('worn') and {c['key']: c['current'] for c in BB.read(h1)['characters']}['lucia']['style']['id'] == 'a187dec1',
              '%s: a new tattoo and new hair together: both are worn' % name, item)
    done += 1
    # Hair can change on Briana too.
    on = C.apply(b, [{'inv': 0, 'look': 'briana', 'clothes': True, 'own': C.own(b, 0)}])[0]
    h, n = app._barber_apply(on, {'lucia': {'style': 'a187dec1'}})
    check(n == 1 and now(h)[0] == 'briana', '%s: hair while Lucia wears Briana\u2019s look: it goes on as well' % name, now(h))
    if done >= 2:
        break
print('C: %d real saves tried' % done if 'C' in PARTS else 'C: left out')

# E. (2026-12-14, the owner: "I should be able to edit no matter what she has on") a save with another character's look on
# already: her hair is read and changes on that look, the Characters page still reads it, and her own look still comes back
other = 0
for f in saves if 'E' in PARTS else ():
    b = open(f, 'rb').read()
    try:
        if 'lucia' not in app._barber_other_look(b) or any(c['problem'] for c in BB.read(b)['characters']):
            continue
    except (FE, app.money.SaveError, sg_money.SaveError):      # Save Garage's module has a SaveError of its own
        continue
    name, look = os.path.basename(f), now(b)[0]
    check(bool({c['key']: c['current'] for c in BB.read(b)['characters']}['lucia'].get('style')), '%s: with %s\u2019s look on, her hair now is read' % (name, look))
    for style in ('a187dec1', 'e5b081a3'):          # a story style (kits only) and a barber's (Straight Classic, its row too)
        h, n = app._barber_apply(b, {'lucia': {'style': style}})
        cur = {c['key']: c['current'] for c in BB.read(h)['characters']}['lucia']
        back = C.apply(h, [{'inv': 0, 'look': 'own', 'clothes': True, 'own': C.own(h, 0)}])[0]
        had = ({c['key']: c['current'] for c in BB.read(b)['characters']}['lucia'].get('style') or {}).get('id') == style      # (a save that came with this very hair on: nothing to write)
        check((n == 0 and h == b if had else n == 1) and cur['style']['id'] == style and now(h)[0] == look and now(back)[0] == 'own',
              '%s: %s on %s\u2019s look: read back worn, the look stays, and the own look still comes back' % (name, style, look), (now(h), cur.get('style')))
    with prepares() as run:                                  # 2.2.0: the own look back and new hair in one Prepare (refused until now)
        back, hair = {'look': [(0, 'own', True)]}, {'barber': {'lucia': {'style': 'a187dec1'}, 'jason': {'beard': 'dd236196'}}}
        (one,), (_, two) = run(b, dict(back, **hair)), run(b, back, hair)
        got = {c['key']: c['current'] for c in BB.read(one)['characters']} if isinstance(one, bytes) else {}
        check(bool(got) and now(one)[0] == 'own' and got['lucia']['style']['id'] == 'a187dec1' and got['jason']['beard']['id'] == 'dd236196' and whole(one, two) and whole(two, one),
              '%s: the own look back, her new hair and Jason\u2019s beard in one Prepare: all on, the same save as one after the other' % name,
              one.detail if isinstance(one, app.Fail) else (now(one), whole(one, two)))
    other += 1
    if other >= 2:
        break
# 2026-12-23: a look whose own hair takes no colour: a colour alone is refused with the reason; over a barber's hairstyle that was put on that look
# before, it goes on (refused until now: the page offered it, a player could not); on the first test save with both own looks on
for f in sorted(glob.glob(os.path.join(HERE, 'testdata', 'learn', 'save*.dat'))) + saves if 'E' in PARTS else ():
    b = open(f, 'rb').read()
    try:
        if now(b) != ['own', 'own'] or any(c['problem'] for c in BB.read(b)['characters']):
            continue
    except (FE, app.money.SaveError, sg_money.SaveError):
        continue
    for i, who, look, style in ((1, 'jason', 'lord_demon', '1a89f2ea'), (1, 'jason', 'donnie_2', '1a89f2ea'), (0, 'lucia', 'demon_save', '04978c49')):
        on = C.apply(b, [{'inv': i, 'look': look, 'clothes': False, 'own': C.own(b, i)}])[0]
        e = refused(lambda: app._barber_apply(on, {who: {'colour': '02851771'}}))
        h = app._barber_apply(on, {who: {'style': style}})[0]
        h2, n = app._barber_apply(h, {who: {'colour': '02851771'}})
        cur = {c['key']: c['current'] for c in BB.read(h2)['characters']}[who]
        check(e is not None and e.why == 'barber_look_hair' and n == 1 and (cur['style']['id'], cur['colour']['id'], now(h2)[i]) == (style, '02851771', look),
              '%s: %s: a hair colour alone is refused, over a barber\u2019s hairstyle on that look it goes on' % (os.path.basename(f), look), (e and e.why, cur.get('style'), cur.get('colour')))
    break
print('E: %d real saves with another look tried' % other if 'E' in PARTS else 'E: left out')

# D. a look without brows or lashes (2 real saves here): the Barber leaves it as it is, so the pick is refused and never said to be done
none = 0
for f in sorted(glob.glob(os.path.join(os.path.expanduser('~'), 'GTA6SaveEditor', 'consoles', '*', 'sessions', '*', 'dec', 'sdimg_SAVEDATASARC*', 'SARC*'))) if 'D' in PARTS else ():
    b = open(f, 'rb').read()
    try:
        c = BB.read(b)['characters'][0]
    except (FE, app.money.SaveError, sg_money.SaveError):      # Save Garage's module has a SaveError of its own
        continue
    if c['problem'] or 'brows' in c['current'] or app._barber_other_look(b):
        continue
    for pick in ({'lucia': {'brows': 'ed030e9a'}}, {'lucia': {'brows': 'ed030e9a'}, 'jason': {'style': 'f9b3548c'}}, {'lucia': {'brows': 'ed030e9a', 'style': 'a187dec1'}}):
        e = refused(lambda: app._barber_apply(b, pick))
        check(e is not None and e.code == 'barber_refused' and 'Lucia, brows' in e.detail, '%s: no brows in the look: %s is refused, and the words name them' % (os.path.basename(f), ' + '.join(k for v in pick.values() for k in v)), e and e.detail)
    new, n = app._barber_apply(b, {'lucia': {'style': 'a187dec1'}})
    check(n == 1 and new != b, '%s: her hairstyle can still be changed' % os.path.basename(f))
    none += 1
    if none >= 2:
        break
print('D: %d real saves without brows tried' % none if 'D' in PARTS else 'D: left out')

# F. 2.2.0 hair over a look picked in the same edit: the page asks barber_shop.groom which looks have brows and lashes the barber can
# change. What it says is what the barber says once that look is on; and hair + look in one Prepare: both on
import barber_shop as BS
groom = BS.groom(BB, C)
hers = [r[1] for r in C._TABLE if r[0] == 0]
check(set(groom) == {'brows', 'lashes', 'colour'} and all(groom[k] and set(groom[k]) < set(hers) and len(groom[k]) == len(set(groom[k])) for k in ('brows', 'lashes')),
      'the looks with brows and lashes the barber can change: some of Lucia\u2019s, each once', {k: len(v) for k, v in groom.items()})
# 2026-12-23 'colour' (barber_shop.recolour): for each character the looks a colour alone goes on: all but those whose own hair takes none
his = [r[1] for r in C._TABLE if r[0] == 1]
check(set(groom['colour']) == {'lucia', 'jason'} and set(groom['colour']['lucia']) < set(hers) and set(groom['colour']['jason']) < set(his)
      and 'demon_save' not in groom['colour']['lucia'] and 'hitman' not in groom['colour']['jason'] and 'cesar' in groom['colour']['jason'],
      'the looks a hair colour alone goes on: all but those whose own hair takes none (demon_save, hitman ...)', {k: len(v) for k, v in groom['colour'].items()})
mixed = 0
for f in saves if 'F' in PARTS else ():
    b = open(f, 'rb').read()
    try:
        if now(b) != ['own', 'own'] or any(c['problem'] for c in BB.read(b)['characters']):
            continue
    except (FE, app.money.SaveError, sg_money.SaveError):
        continue
    name, wrong = os.path.basename(f), []
    kinds = {}                                               # two looks of each sort: both, brows only, lashes only, none
    for i in hers:
        kinds.setdefault((i in groom['brows'], i in groom['lashes']), []).append(i)
    some = [i for v in kinds.values() for i in (v[0], v[len(v) // 2])]
    for i in some:
        n = C.apply(b, [{'inv': 0, 'look': i, 'clothes': False}])[0]
        cur = {c['key']: c['current'] for c in BS.read(BB, n)['characters']}['lucia']
        if any(bool(cur.get(k)) != (i in groom[k]) for k in ('brows', 'lashes')):
            wrong.append((i, sorted(cur)))
    check(len(some) >= 6 and not wrong, '%s: %d looks: brows and lashes can change on a look as the list says' % (name, len(some)), wrong)
    i = kinds[(True, True)][0]
    with prepares() as run:
        one, = run(b, {'look': [(0, i, False)], 'barber': {'lucia': {'style': 'a187dec1', 'colour': '09002d44', 'brows': '20eaffa6'}}})
        cur = {c['key']: c['current'] for c in BS.read(BB, one)['characters']}['lucia'] if isinstance(one, bytes) else {}
        check(bool(cur) and now(one)[0] == i and [cur[k]['id'] for k in ('style', 'colour', 'brows')] == ['a187dec1', '09002d44', '20eaffa6'],
              '%s: the look %s with new hair, colour and brows in one Prepare: the look and all three are on' % (name, i), one.detail if isinstance(one, app.Fail) else (now(one), cur))
    mixed += 1
    if mixed >= 2:
        break
print('F: %d real saves tried' % mixed if 'F' in PARTS else 'F: left out')
print('B: %d real saves tried%s' % (tried, '' if tried else ' (none in this home folder: part B is for the maintainer’s PC)') if 'B' in PARTS else 'B: left out')
print('%d passed, %d failed' % (ok, bad))
sys.exit(1 if bad else 0)
