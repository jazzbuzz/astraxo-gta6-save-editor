"""2026-12-14 Hair editor (Trial): Save Garage's Barber (engine/sgx/barber.py, by NotHGM, unchanged) through the app.
Part A needs no save, PS5 or network (it runs on GitHub, CI_TESTS): every refusal of the Barber has words, a broken or
wrong request is refused as barber_refused and never dropped, the library editor refuses hair, both /api/patch routes
hand it on, /api/barber is there. Part B runs only where the editor's own downloads are in this home folder (the
maintainer's PC): on each real save, a story hairstyle and a story beard go on, are read back worn, twice = once, and
nothing but the looks and the inventory changes. The 56 more beards (barber_more.py) are not offered (2026-12-14, PS5)."""
import glob, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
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
check("path == '/api/barber'" in src and src.count("bb = body.get('barber') or None") == 1 and 'job_patch(slot, changes, oe, pk, cp, tr, tt, bb)' in src
      and 'job_patch(LIBEDIT_FILE, changes, oe, pk, cp, tr, tt, bb)' in src, 'H: /api/barber is there and both /api/patch routes hand the hair on')

# 2026-12-14: the 56 more beards (barber_more.py) are not offered: on a PS5 they did not show on Jason's face
app._barber_mod()
check(not [o for o in BB.OFFER['jason']['beard'] if o['source'] == 'more'] and not {'a9fd96f8', '7c1cedde', '9690ea0f'} & set(BB.BY_ID['jason']['beard'])
      and BB.BY_ID['jason']['beard']['dd236196']['source'] == 'story', 'more beards: none offered (not shown on a PS5); the story beards still are')

# B. real saves, where this PC has them (not on GitHub)
saves = sorted(glob.glob(os.path.join(os.path.expanduser('~'), 'GTA6SaveEditor', 'consoles', '*', 'sessions', '*', 'dec', 'sdimg_SAVEDATASARC*', 'SARC*')),
               key=os.path.getmtime, reverse=True)[:12]
tried = 0
for f in saves:
    b = open(f, 'rb').read()
    try:
        r = BB.read(b)
    except FE:
        continue
    ch = {c['key']: c for c in r['characters']}
    if any(c['problem'] for c in ch.values()) or app._barber_other_look(b):     # 2026-12-14: another character's look is on: refused, see C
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
    tried += 1
    if tried >= 4:
        break
# C. (2026-12-14, our review) together with the Characters looks and the Tattoo editor, on the same saves
import characters as C
from sgx import money as sg_money
now = lambda b: [x['now'] for x in C.read(b)]
done = 0
for f in saves:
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
                new, n = app._barber_apply(b, {who: {kind: o['id']}})
                if now(new) != ['own', 'own']:
                    wrong.append((who, kind, o['id'], now(new)))
    check(not wrong, '%s: with each story look and other characters\u2019 hair on, the Characters page still reads the own look' % name, wrong[:4])
    on = C.apply(b, [{'inv': 0, 'look': 'vicki', 'clothes': True, 'own': C.own(b, 0)}])[0]
    e = refused(lambda: app._barber_apply(on, {'lucia': {'style': 'a187dec1'}}))
    check(now(on)[0] == 'vicki' and e is not None and e.code == 'barber_refused' and 'bring the own look back first' in e.detail, '%s: hair while Lucia wears Vicki\u2019s look: refused, and the words say what to do' % name, e and e.detail)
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
        mine = app._barber_apply(b, {'jason': pick})[0]
        him = C.apply(mine, [{'inv': 1, 'look': 'hitman', 'own': C.own(mine, 1)}])[0]
        if now(mine) != ['own', 'own'] or now(him) != ['own', 'hitman'] or C.apply(him, [{'inv': 1, 'look': 'own', 'own': C.own(mine, 1)}])[0] != mine:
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
    # a look whose hair the Barber could change (Briana): left alone too, as the way back to the own look would undo the hair
    on = C.apply(b, [{'inv': 0, 'look': 'briana', 'clothes': True, 'own': C.own(b, 0)}])[0]
    e = refused(lambda: app._barber_apply(on, {'lucia': {'style': 'a187dec1'}}))
    check(now(on)[0] == 'briana' and e is not None and e.code == 'barber_refused' and 'bring the own look back first' in e.detail, '%s: hair while Lucia wears Briana\u2019s look: refused as well' % name, e and e.detail)
    if done >= 2:
        break
print('C: %d real saves tried' % done)

# D. a look without brows or lashes (2 real saves here): the Barber leaves it as it is, so the pick is refused and never said to be done
none = 0
for f in sorted(glob.glob(os.path.join(os.path.expanduser('~'), 'GTA6SaveEditor', 'consoles', '*', 'sessions', '*', 'dec', 'sdimg_SAVEDATASARC*', 'SARC*'))):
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
print('D: %d real saves without brows tried' % none)
print('B: %d real saves tried%s' % (tried, '' if tried else ' (none in this home folder: part B is for the maintainer’s PC)'))
print('%d passed, %d failed' % (ok, bad))
sys.exit(1 if bad else 0)
