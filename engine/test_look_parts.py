# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
"""1.2.7 Parts from other characters (Trial, engine/look_parts.py). Part A needs no save: the offer (body, drawing data, no
sold kit, no kit an own-look save holds, the names our Characters page leaves out), the refusals, app.py's hooks. Part B runs
where the editor's downloads are on this PC (read only, copies in memory): at least 60 different real saves, both
characters, many parts and combinations. Each write is checked on its own (independent of the writer): only the planned
bytes change, put on twice = once, "Take off" with the kept copy gives the file back byte for byte, without a copy no
piece of the part is left, after the game changed the outfit the take-off still leaves exactly the change; with a whole
look, body sliders and a barber pick. Part C breaks the writer in five ways: each must make a check fail. Part F (2.2.0): a part and
another character's look in ONE Prepare is the same save as in two, on real saves with the app's own Prepare. Part R (2026-12-23):
parts, a swap and the own look back on testdata/learn (the 'back' list used once, a take-off kept, the save byte for byte).
Run: python -I -B -X utf8 engine/test_look_parts.py [F | R: that part alone, about a minute]"""
import glob, hashlib, json, os, random, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import characters as CH
import game_face as GF
import look_parts as LP
import tattoo_places as TP
from sgx import barber as OB, charlooksdata as CD, featurelib as fl, guns
from sgx164 import charlooks as CL, barber as BB
import money

ok = bad = 0


def check(c, what, detail=''):
    global ok, bad
    if c:
        ok += 1
    else:
        bad += 1
        print('FAIL', what, str(detail)[:300])
    return c


def refused(fn, code=None):
    try:
        fn()
    except LP.PartsError as e:
        return e.code if code is None or e.code == code else 'other:' + e.code
    return None


W = '%08x' % CL.WORN
O = LP.offer()
E = {w: {e['id']: e for e in O[w]} for w in LP.WHO}

# ---------------------------------------------------------------- A. no save needed
for w in LP.WHO:
    inv = LP.WHO.index(w)
    sold = LP._sold()
    street = {x[3] for x in LP._street() if x[0] == inv}               # 2026-12-23 the people without a card (one name for many of them)
    names = {x[3] for x in CH._TABLE if x[0] == inv}
    for e in O[w]:
        good = (all(k in CL.ALL_CACHE and k not in CD.OWN[w] and k not in sold and k not in CH._OWN_TOO[inv] for k in e['kits'])
                and e['kind'] in LP.KINDS[w] and e['names'] and set(e['names']) <= (names if e['looks'] or e['kind'] == 'eyes' else street) and len(e['names']) == len(set(e['names']))
                and all(CL.PRESETS[(w, CH._SG[(inv, i)])].get('fit') in (None, LP.FIT[w]) for i in e['looks'])
                and not any(CH._NOT.search(n) for n in e['names']) and e['trial'] is True)
        if not check(good, 'offer entry is for the body, has drawing data, is not sold, not own, named after its wearers', e['id']):
            break
    check(len({tuple(e['kits']) + (e['kind'],) for e in O[w]}) == len(O[w]), '%s: a piece is one entry (doubles once)' % w)
    check(len({e['id'] for e in O[w]}) == len(O[w]), '%s: ids unique' % w)
check(all(sum(1 for e in O[w] if e['kind'] == k) > 0 for w in LP.WHO for k in LP.KINDS[w]), 'every kind has entries for its character')
raul = E['jason'].get('j-hair-f1eabab8')
check(raul and raul['names'][0] == 'Raul' and raul['colours'], "Raul's hair f1eabab8 is offered with his colours")
check(E['jason'].get('j-hair-f0ad9952') and 'Older Jason' in E['jason']['j-hair-f0ad9952']['names'], "Older Jason's hair f0ad9952 is offered")
billy = [e for e in O['jason'] if e['kind'] == 'tattoos' and set(e['kits']) == {'5159c02e', '45ab8e68', 'fff64253'}]
check(len(billy) == 1 and 'Billy' in billy[0]['names'], "Billy's three decals are one tattoo set")
older = CL.PRESETS[('jason', 'jason_old')]
# (his goatee came with VIce Studio's file of his face, new_looks_data 'jason/jason_old': the table he had before, 'was', has none)
check([k for k, _ in older['was']['face'] if LP._role('jason', k) == 'brows'] == ['025f155a'] and ['9690ea0f', '44e21c90'] in [list(x) for x in older['face']]
      and [e['id'] for e in O['jason'] if e['kind'] == 'beard' and 'Older Jason' in e['names']] == ['j-beard-9690ea0f'],
      'Older Jason: the one beard named after him is his goatee (9690ea0f), never his brows 025f155a',
      [e['id'] for e in O['jason'] if e['kind'] == 'beard' and 'Older Jason' in e['names']])
check(all(k not in {e['kits'][0] for e in O['jason'] if e['kind'] == 'beard'} for k in
          '6ce0ddaa 54c2f03c 7b5b5658 eac6dd23 6527af78 ca49803a d4d4a60c a2793f3a bd527351 29cc4614 9ce0fb76'.split()),
      'the beards the game keeps in own-look saves are not offered as parts')
check(E['jason']['j-beard-a9fd96f8']['seen'] == 'deleted17' and E['jason']['j-beard-7c1cedde']['seen'] == 'hidden17',
      'the two beards tried records-only on a PS5 say what happened')
bones = [e for e in O['jason'] if 'Bones' in e['names'] and e['kind'] == 'tattoos']
check(bones and bones[0]['seen'] == 'bones312', "Bones's set says: chest and arm seen, head not")
# 2026-12-23 the hairstyles, beards and tattoos only people without a card wear: single pieces, named, no look of ours, every one with what it takes
new = [e for w in LP.WHO for e in O[w] if not e['looks'] and e['kind'] != 'eyes']
check(len(new) == 23 and {len(e['kits']) for e in new} == {1} and [sum(e['kind'] == k for e in new) for k in ('hair', 'beard', 'tattoos')] == [19, 3, 1], 'the pieces of the people without a card: 19 hairstyles, 3 beards, 1 tattoo',
      [e['id'] for e in new])
check([E['jason'][i]['called'] for i in ('j-hair-75ed5138', 'j-hair-ba178a12', 'j-hair-72b5a434', 'j-beard-860f28c2')] == ['Thick Wicks', 'Twisted locs', 'Asap Rocky Braids', 'Goatee, wavy']
      and E['lucia']['l-hair-04be57a4']['called'] == 'Braided knot', "a style's own name, where a list says it", [e.get('called') for e in new])
check(all(isinstance(e.get('called'), str) == (e['kind'] in ('hair', 'beard')) and not re.search(r'\d\d|·|  ', e.get('called') or '') for w in LP.WHO for e in O[w]), 'hair and beards say how they are called (or an empty text), no model numbers')
check(sum(1 for w in LP.WHO for e in O[w] if e.get('called')) >= 100, 'about a hundred of them have a name', sum(1 for w in LP.WHO for e in O[w] if e.get('called')))
# 2026-12-23 by the game's own word, nothing is a guess any more
word = {e['kits'][0]: TP.word(e['kits'][0]) for e in O['jason'] if e['kind'] in ('beard', 'brows', 'hair')}
check(all(word[e['kits'][0]] in ({'beard': ('beard', 'chops')}.get(e['kind']) or (e['kind'],)) for e in O['jason'] if e['kits'][0] in word), "Jason: every beard, eyebrow and hairstyle is what the game's own record calls it",
      [(k, w) for k, w in word.items() if not w])
check(TP.word('eac6dd23') == 'beard' and not any('guess' in e for w in LP.WHO for e in O[w]), 'eac6dd23 (a beard the game keeps) is a beard by the game too; no entry is a guess')
brows_kits = {k for inv, i, sg, _, _ in CH._TABLE if inv == 1 for k, _ in CL.PRESETS[('jason', sg)]['face'] if LP._role('jason', k) == 'brows' and k in CL.ALL_CACHE}
check(all(TP.word(k) in ('beard', 'chops', 'brows') for k in brows_kits) and 'j-beard-4f4117b9' in E['jason'] and E['jason']['j-beard-180c250c']['what'] == 'chops',
      "every facial hair piece of the men's looks has the game's word; Wax's sideburns say so", sorted(k for k in brows_kits if not TP.word(k)))
check(not [e for e in O['lucia'] if e['kind'] == 'brows'], "Lucia: no brows (none of the other women's has drawing data)")
check(all(not k.startswith('beard') or 'beard' in m for e in O['jason'] for k, m in e['models'].items()), 'models: the beards\' model files')

# refusals of the request
lh = next(e['id'] for e in O['lucia'] if e['kind'] == 'hair')
jh = [e['id'] for e in O['jason'] if e['kind'] == 'hair'][:2]
for bad_choice, code, what in [
        ({}, 'bad_request', 'empty'), ({'mandy': {'on': []}}, 'bad_request', 'unknown character'),
        ({'jason': {'on': [{'id': 'nope'}]}}, 'not_offered', 'unknown part'),
        ({'jason': {'on': [{'id': lh}]}}, 'not_offered', "Lucia's hair on Jason"),
        ({'jason': {'on': [{'id': jh[0]}, {'id': jh[1]}]}}, 'bad_request', 'two hairs'),
        ({'jason': {'on': [{'id': jh[0], 'colour': 'pink'}]}}, 'bad_request', 'a colour that is not its or own'),
        ({'jason': {'on': [{'id': billy[0]['id'], 'colour': 'own'}]}}, 'bad_request', 'a colour for tattoos'),
        ({'jason': {'on': [{'id': jh[0]}], 'off': [jh[0]]}}, 'bad_request', 'on and off at once'),
        ({'jason': {'on': [{'id': jh[0], 'x': 1}]}}, 'bad_request', 'an unknown field'),
        ({'jason': {'on': []}}, 'bad_request', 'nothing asked')]:
    check(refused(lambda: LP._choice(bad_choice), code) == code, 'refused: ' + what)

# app.py's hooks
import app
src = open(os.path.join(HERE, 'app.py'), encoding='utf-8').read()
check("path == '/api/look_parts'" in src and src.count("lp = body.get('parts') or None") == 2
      and 'job_patch(slot, changes, oe, pk, cp, tr, tt, bb, lp)' in src and 'job_patch(LIBEDIT_FILE, changes, oe, pk, cp, tr, tt, bb, lp)' in src,
      'app: /api/look_parts and both /api/patch routes hand the parts on')
check(app._parts_apply(b'x', None, b'x', {}) == (b'x', 0, None), 'app: no parts asked, the save as it was')
try:
    app.job_patch(app.LIBEDIT_FILE, [], parts={'jason': {'on': [{'id': jh[0]}]}})
    e = None
except app.Fail as x:
    e = x.code
check(e == 'bad_request', 'app: parts for the library editor are refused, never dropped', e)
check(all(c in app.PARTS_SAY for c in ('bad_request', 'not_offered', 'layout', 'no_look', 'no_cache', 'not_on', 'verify_failed')),
      'app: every refusal has words')
BBm, _ = app._barber_mod()
check(0xf1eabab8 not in BBm.ALL_STYLES, 'app: the Hair editor is left as it is (a part hair is not taught to it: it would change looks it reads)')


# ---------------------------------------------------------------- B. real saves
def saves():
    seen, out = set(), []
    for f in sorted(glob.glob(os.path.join(os.path.expanduser('~'), 'GTA6SaveEditor', 'consoles', '*', 'sessions', '*', 'dec', 'sdimg_SAVEDATASARC*', 'SARC*'))):
        try:
            b = open(f, 'rb').read()
        except OSError:
            continue
        h = hashlib.sha1(b).digest()
        if h not in seen and b[:4] == b'JSAV':
            seen.add(h)
            out.append((f, b))
    return out


def ent(b, who):
    t = fl.Save(b).text(CL.LOOKS)
    d = json.loads(t)
    for e in d[fl.CODE][fl.key(CL.LOOKS)][CL.K_OUTFITS]:
        if e.get('$key') == '0x%08x' % CL.P.OUTFIT_KEY[who]:
            return d, e
    raise AssertionError('no entry')


def kits_of(r):
    return [(x[CL.K_KIT]['$data'][2:], x[CL.K_STATE]['$data'][2:]) for x in r[CL.K_KITS]]


def planned(b, out, who, ons):
    """Independent of the writer: what may differ between b and out after the parts ons [(entry, colour)] went on."""
    s0, s1 = fl.Save(b), fl.Save(out)
    li, ii = s0.index(CL.LOOKS), s0.index(money.SEC_INV)
    if len(s0.secs) != len(s1.secs) or any(x != y for i, (x, y) in enumerate(zip(s0.secs, s1.secs)) if i not in (li, ii)):
        return 'another section changed'
    hair = [e for e, _ in ons if e['kind'] == 'hair']
    if s0.secs[ii] != s1.secs[ii]:
        if not hair or BB.style_row(s0.secs[ii], who)[0] is None:
            return 'inventory changed without a row to take out'
        if BB.style_row(s1.secs[ii], who)[0] is not None:
            return 'the row is still there'
    elif hair and BB.style_row(s0.secs[ii], who)[0] is not None and BB.style_row(s0.secs[ii], who)[0]['item'] not in hair[0]['kits']:
        return 'the hairstyle row stayed'
    d0, e0 = ent(b, who)
    d1, e1 = ent(out, who)
    # everything outside the character's records, cache and pointers is the same
    strip = lambda d, e: json.dumps([x for x in d[fl.CODE][fl.key(CL.LOOKS)][CL.K_OUTFITS] if x is not e], sort_keys=True)  # noqa: E731
    if strip(d0, e0) != strip(d1, e1) or json.dumps({k: v for k, v in d0.items() if k != fl.CODE}) != json.dumps({k: v for k, v in d1.items() if k != fl.CODE}):
        return 'the other character or the file changed'
    may = {CL.K_SAVED, CL.K_CACHE, CL.K_ACTIVE, CL.K_LAST}
    if {k: v for k, v in e0.items() if k not in may} != {k: v for k, v in e1.items() if k not in may}:
        return 'another field of the entry changed'
    r0 = {r['$key']: r for r in e0[CL.K_SAVED] if isinstance(r, dict)}
    r1 = {r['$key']: r for r in e1[CL.K_SAVED] if isinstance(r, dict)}
    if list(r0) != list(r1):
        return 'records added or gone'
    heads = {k for k, r in r0.items() if CL.K_KITS in r and int(k, 16) not in CL.OUTFIT_SLOTS and k != '0x' + W and any(CL.is_head(who, x) for x, _ in kits_of(r))}
    part = {k for e, c in ons if e['kind'] not in LP.WORN_ONLY for k in e['kits']}
    worn_only = {k for e, c in ons if e['kind'] in LP.WORN_ONLY for k in e['kits']}   # (2026-12-23 long nails: the worn record only)
    cols = {k for e, c in ons if c == 'its' for k in e['colours']}
    kinds = {e['kind'] for e, _ in ons}
    for k, r in r0.items():
        a, z = r, r1[k]
        if {x: v for x, v in a.items() if x != CL.K_KITS} != {x: v for x, v in z.items() if x != CL.K_KITS}:
            return 'a record field changed'
        if k in heads:
            ka, kz = kits_of(a), kits_of(z)
            if any(x in worn_only for x, _ in kz if (x, _) not in ka):
                return 'a worn-only part went into a look record'
            if any(st != CL.BASE for x, st in kz if x in part | cols and (x, st) not in ka):
                return 'a part kit not at base state'
            new = [x for x, _ in kz if (x, _) not in ka]
            if set(new) - part - cols:
                return 'a kit that is no part went in: %s' % (set(new) - part - cols)
            if [x for x in part if [y for y, _ in kz].count(x) != 1 and any(LP._group(who, y) == LP._group(who, x) for y, _ in ka)]:
                return 'a part kit not once in a record with its group'
            styles = {x for x, _ in kz if CL.is_style_kit(who, x)}
            # (2.2.0 THE NEW FACE SHOWS) the further kits of a hairstyle this record no longer holds, as the Dutch Braids' headband: they go with it, and none may stay
            second = {x for m, more in GF.SECOND.items() if m not in styles for x in more} if 'hair' in kinds and styles else set()
            if any(x in second - part for x, _ in kz):
                return 'the second piece of the hairstyle that went out stayed'
            for x, _ in ka:                       # what went out: only what a part of its kind replaces
                if (x, _) in kz:
                    continue
                g = LP._group(who, x)
                if not (('hair' in kinds and g == 'hair') or ({'beard', 'brows', 'lashes', 'eyes'} & kinds and g == 'face')
                        or ('hair' in kinds and CL.is_style_kit(who, x)) or x in second):
                    return 'a kit went out that no part replaces: %s' % x
            if not any(CL.is_head(who, x) for x, _ in kz):
                return 'a record lost its head'
        elif k == '0x' + W:
            ka, kz = kits_of(a), kits_of(z)
            if any(x not in [y for y, _ in kz] for x in part | worn_only):
                return 'a part is not in the outfit worn'
            if set(x for x, _ in kz) - set(x for x, _ in ka) - part - worn_only and not (e1.get(CL.K_ACTIVE) == e1.get(CL.K_LAST) == {'$data': '0x' + W}):
                return 'kits went into the outfit worn that are no part'
        elif json.dumps(a) != json.dumps(z):
            return 'another record changed'
    if e1.get(CL.K_ACTIVE) != {'$data': '0x' + W} or e1.get(CL.K_LAST) != {'$data': '0x' + W}:
        return 'the pointers are not on the outfit worn'
    t1 = s1.secs[li]
    st = CL.worn_state(t1, who)
    have = {CL._kitid(x): x for x in st['cache'][1]}
    if any(have.get(k) != CL.ALL_CACHE[k] for k in part | worn_only):
        return 'a part has not its drawing data in the cache'
    return None


def pick(who, rnd, worn=()):
    """A random combination for one character: (choice, ons). worn: ids that are on in the save already (2026-12-23, single pieces: a look's own
    lipstick is one now); asking for those changes nothing, and taking them off takes them out, so they give no 'the same bytes'."""
    by = {}
    for e in O[who]:
        if e['id'] not in worn:
            by.setdefault(e['kind'], []).append(e)
    ons = []
    for kind in LP.KINDS[who]:
        if rnd.random() < (0.8 if kind == 'hair' else 0.6):
            if kind in LP.SETS:
                for e in rnd.sample(by[kind], rnd.choice([1, 1, 2])):
                    ons.append((e, None))
            else:
                e = rnd.choice(by[kind])
                ons.append((e, rnd.choice(['its', 'own']) if kind == 'hair' else None))
    if not ons:
        ons = [(rnd.choice(by['hair']), 'own')]
    return {who: {'on': [{'id': e['id'], **({'colour': c} if c else {})} for e, c in ons]}}, ons


def copies(new):
    out = {}
    for n, (w, c) in enumerate(new):
        out.setdefault(w, []).append(dict(c, slot='s', game='g', at=1000, who=w))
    return out


def gone_everywhere(b, who, e):
    t = fl.Save(b).text(CL.LOOKS)
    take = set(e['kits'])
    st = CL.worn_state(t, who)
    return (not any(k in take for _, _, ks in CL.records(t, who) for k, _ in ks) and not any(k in take for k, _ in st['kits'][1])
            and not any(CL._kitid(x) in take for x in st['cache'][1]))


def gone_or_as_before(b0, b, who, e):
    """gone_everywhere, but a drawing record of the part that the save had before anything was put on may stay where it was, byte for
    byte (2026-12-23 TATTOO: Lucia's own l-tattoos-39ea9a83 on 20261219-014009: its record at place 17 is the save's, not ours; a part
    taken off without a copy never takes out a record it did not write)."""
    if gone_everywhere(b, who, e):
        return True
    take = set(e['kits'])
    t, t0 = fl.Save(b).text(CL.LOOKS), fl.Save(b0).text(CL.LOOKS)
    st, st0 = CL.worn_state(t, who), CL.worn_state(t0, who)
    left = [(i, x) for i, x in enumerate(st['cache'][1]) if CL._kitid(x) in take]
    return (not any(k in take for _, _, ks in CL.records(t, who) for k, _ in ks) and not any(k in take for k, _ in st['kits'][1])
            and all(i < len(st0['cache'][1]) and st0['cache'][1][i] == x for i, x in left))


def one_save(args):
    """Every check of part B on one save: [(ok, what, detail)]."""
    f, b, seed = args
    rnd = random.Random(seed)
    res = []
    add = lambda c, w, d='': res.append((bool(c), w, d))      # noqa: E731
    r = LP.read(b)
    for c in r['characters']:
        who = c['who']
        if c['problem']:
            continue
        if c['look'] == 'own':
            add(not c['on'], 'own look: no part read as on', c['on'])
        worn = {x['id'] for x in c['on']} | set(c['also'])
        for x in sorted(c['on'], key=lambda x: x['id'])[:3]:              # (a hair as it is: in its own colour, or in the character's)
            how = {'id': x['id'], **({'colour': x['colour']} if x.get('colour') else {})}
            add(LP.apply(b, {who: {'on': [how]}})[0] == b, 'a part that is on already: nothing changes: %s %s' % (who, how))
        cases = [pick(who, rnd, worn) for _ in range(3)]
        e1 = E['jason']['j-hair-f1eabab8'] if who == 'jason' else next(x for x in O['lucia'] if x['kind'] == 'hair' and x['seen'])
        cases.append(({who: {'on': [{'id': e1['id'], 'colour': 'own'}]}}, [(e1, 'own')]))
        for choice, ons in cases:
            label = '%s %s' % (who, [e['id'] for e, _ in ons])
            try:
                out, log, new = LP.apply(b, choice)
            except LP.PartsError as x:
                add(x.code == 'no_cache', 'refused only when the cache cannot take it: ' + label, '%s %s %s' % (x.code, x.detail, choice))
                continue
            why = planned(b, out, who, ons)
            add(why is None, 'only the planned bytes: ' + label, why)
            row = next(x for x in LP.read(out)['characters'] if x['who'] == who)
            got = {x['id'] for x in row['on']} | set(row['also'])                       # (also: a piece of a set that is on as well)
            add({e['id'] for e, _ in ons} <= got, 'read back as on: ' + label, got)
            again = LP.apply(out, choice)
            add(again[0] == out and not again[1], 'twice = once: ' + label)
            kept = copies(new)
            ids = [e['id'] for e, _ in ons]
            back = LP.apply(out, {who: {'off': ids}}, kept)[0]
            add(back == b, 'take off with the copy: the same bytes: ' + label)
            rev = LP.apply(out, {who: {'off': list(reversed(ids))}}, kept)[0]
            add(rev == b, 'take off in any order: the same bytes: ' + label)
            if len(ids) > 1:                      # one by one, oldest first (the second one then not exactly)
                x = out
                gone_with = set()                 # (2026-12-23: a piece of a set picked beside the set comes off with it: nothing is left to take off)
                for i in ids:
                    if i in gone_with:
                        continue
                    x = LP.apply(x, {who: {'off': [i]}}, kept)[0]
                    gone_with |= {e['id'] for e, _ in ons if set(e['kits']) <= set(E[who][i]['kits'])}
                add(all(gone_or_as_before(b, x, who, e) for e, _ in ons) and planned(b, x, who, []) in (None, 'the pointers are not on the outfit worn'),
                    'take off one by one: nothing of them left: ' + label, planned(b, x, who, []))
            nocopy = LP.apply(out, {who: {'off': ids}})[0]
            t = fl.Save(nocopy).text(CL.LOOKS)
            add(all(gone_everywhere(nocopy, who, e) for e, _ in ons) and all(any(CL.is_head(who, k) for k, _ in ks) for _, _, ks in CL.records(t, who)),
                'take off without a copy: none of it left, every look keeps its head: ' + label)
            if any(e['kind'] == 'hair' for e, _ in ons):
                add(all(any(CL.is_style_kit(who, k) for k, _ in ks) for _, _, ks in CL.records(t, who)
                        if any(CL.group_of(who, k) == 'hair' for k, _ in ks)), 'without a copy the hair is the own again: ' + label)
            # the game changed the outfit worn since (a new piece of clothing at its end): take off leaves just that change
            have = {k for k, _ in CL.worn_state(fl.Save(out).text(CL.LOOKS), who)['kits'][1]}
            tee = (next(k for k in (['afec22c6', 'c8c73da0', 'b2024167'] if who == 'jason' else ['33355c07', 'bc6fec64', 'e6c064f9']) if k not in have), CL.BASE)

            def plus(x):
                tt = fl.Save(x).text(CL.LOOKS)
                st = CL.worn_state(tt, who)
                sp, ks = st['kits']
                s = fl.Save(x)
                s.set_text(CL.LOOKS, tt[:sp[0]] + CL._text(ks + [tee]) + tt[sp[1]:])
                return s.build()
            later = LP.apply(plus(out), {who: {'off': ids}}, kept)[0]
            want = plus(LP.apply(out, {who: {'off': ids}}, kept)[0])
            dl, dw = ent(later, who)[1], ent(want, who)[1]
            add([kits_of(r) for r in dl[CL.K_SAVED] if isinstance(r, dict) and CL.K_KITS in r] ==
                [kits_of(r) for r in dw[CL.K_SAVED] if isinstance(r, dict) and CL.K_KITS in r],
                'after the game changed the outfit: take off gives the records back with only that change: ' + label)
    return res


def mixed_cases(f, b):
    """With a whole look, body sliders and a barber pick (on one save)."""
    res = []
    add = lambda c, w, d='': res.append((bool(c), w, d))      # noqa: E731
    billy_id = billy[0]['id']
    # a whole look first (Raul on Jason), then Billy's tattoos: the look's pieces read as the look's
    try:
        look, _ = CH.apply(b, [{'inv': 1, 'look': 'raul', 'clothes': False}])
    except CH.PlayAsError as x:
        add(False, 'Raul look written', x)
        return res
    r = next(x for x in LP.read(look)['characters'] if x['who'] == 'jason')
    add(r['on'] and all(x['look'] for x in r['on']), 'with a whole look on, its pieces belong to the look', r['on'])
    out, log, new = LP.apply(look, {'jason': {'on': [{'id': billy_id}]}})
    add(planned(look, out, 'jason', [(E['jason'][billy_id], None)]) is None, 'a part on a whole look: only the planned bytes')
    add(LP.apply(out, {'jason': {'off': [billy_id]}}, copies(new))[0] == look, 'a part on a whole look comes off exactly')
    # body sliders before and after a part
    sl = CL.SLIDERS[0]
    slid, _ = CH.apply(b, [{'inv': 1, 'look': None, 'shape': {sl['id']: sl['opts'][-1][1]}}])
    out, log, new = LP.apply(slid, {'jason': {'on': [{'id': 'j-hair-f1eabab8', 'colour': 'its'}]}})
    add(planned(slid, out, 'jason', [(E['jason']['j-hair-f1eabab8'], 'its')]) is None, 'a part after body sliders: only the planned bytes')
    add(LP.apply(out, {'jason': {'off': ['j-hair-f1eabab8']}}, copies(new))[0] == slid, 'and comes off exactly')
    out2, _ = CH.apply(out, [{'inv': 1, 'look': None, 'shape': {sl['id']: sl['opts'][0][1]}}])
    t = fl.Save(out2).text(CL.LOOKS)
    add(all('f1eabab8' in [k for k, _ in ks] for _, _, ks in CL.records(t, 'jason') if any(CL.group_of('jason', k) == 'hair' for k, _ in ks)),
        'body sliders after a part keep the part')
    off = LP.apply(out2, {'jason': {'off': ['j-hair-f1eabab8']}}, copies(new))[0]
    add(gone_everywhere(off, 'jason', E['jason']['j-hair-f1eabab8']), 'after sliders the part still comes off')
    # a barber beard colour, then a beard part
    bc = OB.OFFER['jason']['beardColour'][0]['id']
    try:
        bar, _ = OB.apply(b, {'jason': {'beardColour': bc}})
    except Exception as x:
        add(True, 'barber pick not possible on this save', x)
        return res
    be = next(e for e in O['jason'] if e['kind'] == 'beard')
    out, log, new = LP.apply(bar, {'jason': {'on': [{'id': be['id']}]}})
    add(planned(bar, out, 'jason', [(be, None)]) is None, 'a beard part after a barber pick: only the planned bytes')
    add(LP.apply(out, {'jason': {'off': [be['id']]}}, copies(new))[0] == bar, 'and comes off exactly')
    try:
        OB.read(out)
        add(True, 'the Hair editor still reads the save')
    except Exception as x:
        add(False, 'the Hair editor still reads the save', x)
    return res


def app_round(f, b):
    """app.py's _parts_apply on a real save: the copy is kept on disk (a folder of its own), Take off with it gives the
    save back byte for byte; a Hair editor pick of the same kind in the same upload is refused."""
    import tempfile
    from pathlib import Path
    res = []
    add = lambda c, w, d='': res.append((bool(c), w, d))      # noqa: E731
    with tempfile.TemporaryDirectory() as d:
        old = app.DATA
        app.DATA = Path(d)
        try:
            slot = {'account': 'test', 'file': 'sdimg_SAVEDATASARC0001'}
            out, n, keep = app._parts_apply(b, {'jason': {'on': [{'id': 'j-hair-f1eabab8'}, {'id': billy[0]['id']}]}}, b, slot)
            add(n == 2 and keep is not None and out != b, 'app: two parts put on')
            keep()
            got = app._parts_kept(LP, slot, b)[0]['jason']
            add({c['id'] for c in got} == {'j-hair-f1eabab8', billy[0]['id']}, 'app: both copies kept on disk and read back', [c['id'] for c in got])
            back, n2, keep2 = app._parts_apply(out, {'jason': {'off': ['j-hair-f1eabab8', billy[0]['id']]}}, out, slot)
            add(back == b and n2 == 2, 'app: Take off with the kept copies gives the same bytes')
            keep2()
            add(not app._parts_kept(LP, slot, b)[0]['jason'], 'app: the copies of parts taken off are gone')
            try:
                app._parts_apply(b, {'jason': {'on': [{'id': 'j-hair-f1eabab8'}]}}, b, slot, {'jason': {'style': 'x'}})
                add(False, 'app: a hair part with a Hair editor hairstyle in one upload is refused')
            except app.Fail as e:
                add(e.code == 'parts_refused' and 'Hair editor' in e.detail, 'app: a hair part with a Hair editor hairstyle in one upload is refused', e.detail)
        finally:
            app.DATA = old
    return res


def run_b(pool_map):
    all_ = saves()
    good = [(f, b) for f, b in all_ if not any(c['problem'] for c in LP.read(b)['characters'])]
    if not good:
        print('B: no saves on this PC: skipped')
        return 0
    step = max(1, len(good) // 64)
    use = good[::step]
    early = sorted(good, key=lambda x: len(x[1]))[:6]               # the shortest files: the earliest in the story
    use = list({hashlib.sha1(b).digest(): (f, b) for f, b in use + early}.values())
    print('B: %d different saves on this PC, %d used (%d early)' % (len(good), len(use), len(early)))
    n = 0
    for res in pool_map(one_save, [(f, b, i) for i, (f, b) in enumerate(use)]):
        n += 1
        for c, w, d in res:
            check(c, w, d)
    for f, b in use[:3]:
        for c, w, d in mixed_cases(f, b) + app_round(f, b):
            check(c, w, d)
    check(n >= 60, 'at least 60 real saves', n)
    return use


# ---------------------------------------------------------------- C. the writer broken five ways: a check must fail
def broken(use):
    import contextlib
    from unittest import mock
    def fit(b):                            # a save with Jason's hairstyle row and his pointers on another outfit
        try:
            t = fl.Save(b).text(CL.LOOKS)
            st = CL.worn_state(t, 'jason')
            return BB.style_row(fl.Save(b).text(money.SEC_INV), 'jason')[0] and any(v != W for _, v in st['ptr'].values())
        except Exception:
            return False
    f, b = next(x for x in use if fit(x[1]))
    e = E['jason']['j-hair-f1eabab8']
    tat = billy[0]

    def fails(choice, ons, who='jason'):
        try:
            out, log, new = LP.apply(b, choice)
        except LP.PartsError:
            return True
        if planned(b, out, who, ons) is not None:
            return True
        return LP.apply(out, {who: {'off': [x['id'] for x, _ in ons]}}, copies(new))[0] != b
    ch1 = ({'jason': {'on': [{'id': e['id'], 'colour': 'own'}, {'id': tat['id']}]}}, [(e, 'own'), (tat, None)])
    real_put, real_drawn, real_snap, real_cut = LP._put, LP._drawn, LP._snap, BB.cut_style
    ways = {
        'a part written in another state': mock.patch.object(LP, '_put', lambda *a, **k: [(x, 'ffffffff' if x == e['kits'][0] else s) for x, s in real_put(*a, **k)]),
        'the outfit worn left out': mock.patch.object(LP, '_worn', lambda who, kits, ons: list(kits)),
        'no drawing data': mock.patch.object(LP, '_drawn', lambda who, kits: [x for x in real_drawn(who, kits) if x[0] not in e['kits']]),
        'the hairstyle row left in': mock.patch.object(BB, 'cut_style', lambda t, who, keep=(): (t, None, 'none')),
        'the copy without the pointers': mock.patch.object(LP, '_snap', lambda *a: dict(real_snap(*a), ptr={})),
    }
    for what, p in ways.items():
        with p:
            check(fails(*ch1), 'broken writer is caught: ' + what)
    band = next((x for x in use if any({'bd0ee48c', 'fe12bff8'} <= {k for k, _ in ks} for _, _, ks in CL.records(fl.Save(x[1]).text(CL.LOOKS), 'lucia'))), None)
    if check(band, 'a save with the Dutch Braids and their headband is among the ones used'):      # (2.2.0) the headband left on over another hair
        h = next(x for x in O['lucia'] if x['kind'] == 'hair' and x['seen'])
        ch2 = {'lucia': {'on': [{'id': h['id'], 'colour': 'own'}]}}
        check(planned(band[1], LP.apply(band[1], ch2)[0], 'lucia', [(h, 'own')]) is None, 'another hair takes the headband of the braids with it')
        with mock.patch.object(LP.GF, 'one_hair', lambda who, kits, keep=(): list(kits)):
            check(planned(band[1], LP.apply(band[1], ch2)[0], 'lucia', [(h, 'own')]) == 'the second piece of the hairstyle that went out stayed',
                  'broken writer is caught: the headband of the braids left on')


# ---------------------------------------------------------------- F. (2.2.0) a part and another character's look in one Prepare
# looks from a player's save (they draw more than they wear) and looks with a barber's brows: hair on them took drawing records out until 2.1.25
F_FIRST = {'lucia': ('vicki', 'nicole', 'valentina', 'mandy'), 'jason': ('kenny_brewster', 'noah', 'hotel_squatter', 'nolan_crockett')}
F_KINDS = {'lucia': ('hair', 'hair', 'hair', 'tattoos', 'brows', 'lashes'), 'jason': ('hair', 'hair', 'hair', 'beard', 'tattoos', 'brows')}


def alike(x, y, who):
    """The same save, but for the order of that character's drawing records inside the 10 places the game keeps, and past them: where a look
    has more records than places, the same ones are in the 10 places after one Prepare and after two, not always in the same order."""
    if not (isinstance(x, bytes) and isinstance(y, bytes)):
        return False
    (s1, t1), (s2, t2) = LP._texts(x), LP._texts(y)
    one, two = (CL.worn_state(t, who)['cache'] for t in (t1, t2))
    rest = lambda t, c: bytes(t[:c[0][0]]) + bytes(t[c[0][1]:])                             # noqa: E731
    others = lambda s, t: [bytes(q) for q in s.secs if bytes(q) != bytes(t)]                # noqa: E731
    places = lambda c: (c[1][:12], sorted(c[1][12:22]), c[1][22:23], sorted(c[1][23:]))     # noqa: E731
    return others(s1, t1) == others(s2, t2) and rest(t1, one) == rest(t2, two) and places(one) == places(two)


def one_prepare(job):
    """A player, 2026-12-22: "whenever I add hair from other npcs it removes my character swap". Whole Prepares (test_stay_on's App: a slot
    and a folder of its own, no PS5), each way in a folder of its own, as on a PC that has not seen the save."""
    f, b, inv, look, clothes, kind, seed = job
    import npc_ids
    import test_stay_on as TS
    who, rnd, res = LP.WHO[inv], random.Random(seed), []
    tag = 'F %s %s, %s%s and %s of another: ' % (os.path.basename(f), who, look, ' with clothes' if clothes else '', kind)
    add = lambda c, w, d='': res.append((bool(c), tag + w, d))      # noqa: E731
    was, slots = {k: getattr(app, k) for k in ('DATA', 'uploaded', '_import_slot')}, app.STATE.get('slots')

    def run(*bodies):                          # one Prepare after the other on one PC -> the save (or the Fail) after each
        A, x, out = TS.App(), b, []
        for look_, more in bodies:
            if isinstance(x, bytes):
                ch = [dict(A.look(x, inv, look_[0], look_[1]), **look_[2])] if look_ else []
                x = A.prepare(x, dict(more, changes=ch))[0]
            out.append(x)
        return out
    same = lambda x, y: isinstance(x, bytes) and isinstance(y, bytes) and x.rstrip(b'\0') == y.rstrip(b'\0')      # noqa: E731 (all but the count of zero bytes at the end)
    said = lambda x: 'saved' if isinstance(x, bytes) else (x.detail or x.code)      # noqa: E731
    # 7 real saves hold the empty places an old car change left (before 2.1.19): with hair or a tattoo for Lucia they come out
    # (app._homes_first; the game drops them itself when it saves), so there the save is byte for byte the other one with that done
    tidied = lambda x, y: same(x, y) or isinstance(y, bytes) and same(x, app._homes_first(y, True))      # noqa: E731
    try:
        p = CH._preset(inv, look if look != 'npc' else rnd.choice(TS.some_looks(inv, rnd, 5)))
        its = {k for g in CL.GROUPS for k, _ in p[g]}
        pool = lambda k: [x for x in O[who] if x['kind'] == k and not its & set(x['kits'])]      # noqa: E731
        kind = kind if pool(kind) else 'hair'      # (that person has the only brows or lashes there are)
        e = rnd.choice(pool(kind))
        put, own, npc = (look, clothes, {}), ('own', clothes, {}), None
        if look == 'npc':                      # a look built from ids: that person's face, body and hair pieces
            npc = npc_ids.read(who, '\n'.join('0x' + k for g in ('face', 'hair', 'body') for k, _ in p[g]))['npc']
            put = ('npc', False, {'npc': npc})
        on = {'parts': {who: {'on': [dict({'id': e['id']}, **({'colour': rnd.choice(('its', 'own'))} if kind == 'hair' else {}))]}}}
        off = {'parts': {who: {'off': [e['id']]}}}
        (one, bare), (alone, two) = run((put, on), (None, off)), run((put, {}), (None, on))
        if not isinstance(alone, bytes):
            add(not isinstance(one, bytes), 'the look alone is refused, so is the look with the part', (said(alone), said(one)))
            return res, 'look refused'
        if not isinstance(two, bytes):
            add(not isinstance(one, bytes) and said(one) == said(two), 'the part is refused on that look the same way in one Prepare and in two', (said(one), said(two)))
            add(look != 'hitman' or app.PARTS_SAY['whole_look'] in said(two), 'Niko Bellic stays whole: the reason is said', said(two))
            return res, 'part refused'
        add(look != 'hitman', 'no part goes on Niko Bellic', said(two))
        now = LP.looks(alone)[who]
        add(same(one, two) or alike(one, two, who), 'one Prepare gives the same save as two', (e['id'], said(one)))
        if not isinstance(one, bytes):
            return res, 'wrong'
        add(LP.looks(one)[who] == now and now not in (None, 'own'), 'the look stays on', (LP.looks(one), now))
        add(e['id'] in {q['id'] for q in LP.read_text(LP._texts(one)[1], who)} and not same(one, alone), 'the part is on it', e['id'])
        # every drawing record the look has stays, byte for byte, but those of what the part took off
        (cut, had), (wears, has) = [(lambda st: ({k for k, _ in st['kits'][1]}, st['cache'][1]))(CL.worn_state(LP._texts(x)[1], who)) for x in (alone, one)]
        lost = [CL._kitid(x) for x in had if x not in has and CL._kitid(x) not in cut - wears]
        add(not lost, 'the look keeps all its drawing data', (e['id'], lost))
        played = TS.game_saves(one, inv)
        add(LP.looks(played)[who] == now, 'the look is still on after a save in the game', LP.looks(played))
        if kind == 'hair':
            add(e['id'] in {q['id'] for q in LP.read_text(LP._texts(played)[1], who)}, 'and the hair too', e['id'])
        add(tidied(bare, alone), 'Take off gives the look with its own hair and face back, exactly', (e['id'], said(bare)))
        # the own look back and the part off in one Prepare: the part went with that look, so this is the own look back alone
        (_, back), (_, plain) = run((put, on), (own, off)), run((put, {}), (own, {}))
        add(tidied(back, plain), 'the own look back with that part to take off: as the own look back alone', (said(back), said(plain)))
        # the part on the own look first, then the look over it, then the own look back: the part is back with it and comes off exactly
        first, over, home, clean = run((None, on), (put, {}), (own, {}), (None, off))
        if isinstance(first, bytes) and isinstance(over, bytes):
            add(same(over, alone) or LP.looks(over)[who] == now, 'the look goes on over the part', said(over))
            add(same(home, first) and same(clean, run((None, on), (None, off))[-1]), 'the own look comes back with the part, and the part comes off exactly',
                (e['id'], said(home), said(clean), same(home, first)))
        return res, 'done'
    except Exception as x:                                   # noqa: BLE001 - a crash is a failure, with its place
        import traceback
        add(False, 'no crash', traceback.format_exc()[-280:])
        return res, 'crash'
    finally:
        for k, v in was.items():
            setattr(app, k, v)
        app.STATE['slots'] = slots


def run_f(pool_map, n=48):
    """Real saves with both own looks on; known looks and tried ones, with and without clothes, Niko Bellic, looks built from ids."""
    import collections
    import test_stay_on as TS
    all_ = [(f, b) for f, b in saves() if set(LP.looks(b).values()) == {'own'}]
    if not all_:
        print('F: no saves on this PC: skipped')
        return
    rnd = random.Random(20261222)
    rnd.shuffle(all_)
    jobs = []
    for i in range(n):
        inv = i % 2
        f, b = all_[i % min(20, len(all_))]
        look = F_FIRST[LP.WHO[inv]][i // 2] if i < 8 else 'npc' if i % 8 in (6, 7) else 'hitman' if i == 13 else TS.some_looks(inv, rnd, 1)[0]
        jobs.append((f, b, inv, look, rnd.random() < .5, 'hair' if i < 8 else rnd.choice(F_KINDS[LP.WHO[inv]]), 900 + i))
    how = collections.Counter()
    for res, end in pool_map(one_prepare, jobs):
        how[end] += 1
        for c, w, d in res:
            check(c, w, d)
    print('F: %d looks with a part on %d real saves: %s' % (len(jobs), len({j[0] for j in jobs}), dict(how)))
    check(how['done'] >= n // 2, 'F: most of them went on', dict(how))


def round_trip(job):
    """2026-12-23 (review REVIEW1, hair-parts), on testdata/learn with the app's own Prepare: parts, a swap and the own look back.
    f1: the 'back' list is used once (parts taken off never come back with the next 'own', and 'own' from own + parts is the plain own
    look, no no_change); taking them all off after the round trip gives the save back byte for byte (one copy for all, the outfit pointer
    where it was). f2: a part taken off in the same Prepare as the swap does not come back with the own look. f3: 'own' prepared twice from
    the same download brings the parts back both times."""
    case, n = job
    import test_stay_on as TS
    res, A = [], TS.App()
    add = lambda c, w, d='': res.append((bool(c), '%s save%02d: %s' % (case, n, w), d)) or bool(c)      # noqa: E731
    was, slots = {k: getattr(app, k) for k in ('DATA', 'uploaded', '_import_slot')}, app.STATE.get('slots')
    P = lambda b, ch=(), **body: A.prepare(b, dict(body, changes=list(ch)))[0]                # noqa: E731
    same = lambda x, y: isinstance(x, bytes) and isinstance(y, bytes) and x.rstrip(b'\0') == y.rstrip(b'\0')      # noqa: E731
    st = lambda b, who: (LP.looks(b)[who], sorted(q['id'] for q in LP._once(who, [dict(q, kind=E[who][q['id']]['kind'], copy=False) for q in LP.read_text(LP._texts(b)[1], who)])[0])) if isinstance(b, bytes) else ('FAIL', getattr(b, 'code', b))   # noqa: E731
    try:
        b0 = TS.save(n)
        if case == 'f1':
            who, inv, ons = 'jason', 1, ['j-hair-685addf8', 'j-beard-0ac765dd', 'j-tattoos-34da04b9b2']
            s1 = P(b0, parts={who: {'on': [{'id': i} for i in ons]}})
            if not add(st(s1, who) == ('mixed', sorted(ons)), 'three parts on', st(s1, who)):
                return res
            s2 = P(s1, [A.look(s1, inv, 'ped_cda3eeaa')])
            s3 = P(s2, [A.look(s2, inv, 'own')])
            add(same(s3, s1), 'swap and own back: the parts are back on, the save as before the swap', st(s3, who))
            add(st(P(s3, [A.look(s3, inv, 'own')]), who) == ('own', []), "then 'own' once more: the plain own look (no no_change)", st(P(s3, [A.look(s3, inv, 'own')]), who))
            s4 = P(s3, parts={who: {'off': ons}})
            from test_clean_on import undirty                   # (2.4.1: who wore somebody else stays clean, clean_on.py; all else byte for byte)
            add(all(isinstance(x, bytes) for x in (s1, s2, s3, s4)) and same(undirty(s4, b0, s1, s2, s3), b0), 'all three off together after the round trip: the save as it was, byte for byte (the outfit pointer too)', st(s4, who))
            s5 = st(P(s4, [A.look(s4, inv, 'own')]), who)
            add(s5 in (('own', []), ('FAIL', 'no_change')), "taken off, then 'own': they do not come back (the own look, or nothing to change)", s5)
        elif case == 'f3':                                   # (code review 2026-12-23) Prepare again from the same download (one pick more, a failed upload)
            who, inv, xs = 'lucia', 0, ['l-eyes-58be41ae', 'l-hair-4511408f']
            s1 = P(b0, parts={who: {'on': [{'id': i} for i in xs]}})
            if not add(st(s1, who) == ('mixed', sorted(xs)), 'two parts on', st(s1, who)):
                return res
            s2 = P(s1, [A.look(s1, inv, 'marta_ruiz')])
            one, two = (P(s2, [A.look(s2, inv, 'own')]) for _ in range(2))
            add(st(one, who) == ('mixed', sorted(xs)) and same(one, two), "'own' prepared twice from the same download: the parts are back both times, the same save", (st(one, who), st(two, who)))
            three = P(s2, [A.look(s2, inv, 'own')], tattoos={'add': [], 'remove': []})
            add(st(three, who) == ('mixed', sorted(xs)), 'and a third time', st(three, who))
        else:
            who, inv, x = 'lucia', 0, 'l-hair-4511408f'
            s1 = P(b0, parts={who: {'on': [{'id': x}]}})
            if not add(st(s1, who) == ('mixed', [x]), 'the hair on', st(s1, who)):
                return res
            s2 = P(s1, [A.look(s1, inv, 'marta_ruiz')], parts={who: {'off': [x]}})
            s3 = P(s2, [A.look(s2, inv, 'own')])
            add(st(s3, who) == ('own', []), 'taken off in the Prepare of the swap: not back with the own look', st(s3, who))
    except Exception:                                        # noqa: BLE001 - a crash is a failure, with its place
        import traceback
        add(False, 'no crash', traceback.format_exc()[-400:])
    finally:
        for k, v in was.items():
            setattr(app, k, v)
        app.STATE['slots'] = slots
    return res


def run_r(pool_map):
    for res in pool_map(round_trip, [('f1', 3), ('f1', 5), ('f2', 1), ('f2', 6), ('f3', 1), ('f3', 2)]):
        for c, w, d in res:
            check(c, 'R ' + w, d)


# ---------------------------------------------------------------- N. 2026-12-23 (COSFIG) Lucia's long nails of other characters
def nails_job(job):
    """One save: each of the long nails alone on Lucia, as the game holds them in 14 real states (the worn record only, its drawing record in
    the cache, both pointers on the worn record; never a look record): on, read back, twice = once, another one in its place, off with the
    copy byte for byte, off without a copy (nothing of it left, the look records as before), after a save in the game (test_stay_on's
    game_saves: the 23 places) still on; and never together with the shop's nail polish (app._nails_clash)."""
    f, b = job
    import test_stay_on as TS
    res = []
    add = lambda c, w, d='': res.append((bool(c), 'N %s: %s' % (os.path.basename(os.path.dirname(os.path.dirname(f))) if os.sep in f else f, w), d))   # noqa: E731
    who, ids = 'lucia', [e['id'] for e in O['lucia'] if e['kind'] == 'nails']
    try:
        r = LP.read(b)
        c = next(x for x in r['characters'] if x['who'] == who)
        if c['problem'] or LP._whole_look(who, c['look']):
            return res
        t0 = fl.Save(b).text(CL.LOOKS)
        recs0 = [(sl, ks) for sl, _, ks in CL.records(t0, who)]
        for i in ids:
            e = E[who][i]
            k = e['kits'][0]
            try:
                out, log, new = LP.apply(b, {who: {'on': [{'id': i}]}})
            except LP.PartsError as x:
                add(x.code == 'no_cache', 'refused only when the cache cannot take it: ' + i, x.code)
                continue
            t1 = fl.Save(out).text(CL.LOOKS)
            st = CL.worn_state(t1, who)
            add([(sl, ks) for sl, _, ks in CL.records(t1, who)] == recs0, 'the look records stay as they are: ' + i)
            add([x for x, _ in st['kits'][1]].count(k) == 1 and not any(x in E[who][j]['kits'] for j in ids if j != i for x, _ in st['kits'][1]),
                'in the worn record once, no other long nails: ' + i)
            add(any(CL._kitid(x) == k and bytes(x) == CL.ALL_CACHE[k] for x in st['cache'][1]), 'its drawing record in the cache: ' + i)
            add(all(v == W for _, (_, v) in st['ptr'].items()), 'both pointers on the worn record: ' + i)
            add(planned(b, out, who, [(e, None)]) is None, 'only the planned bytes: ' + i, planned(b, out, who, [(e, None)]))
            row = next(x for x in LP.read(out)['characters'] if x['who'] == who)
            add(any(x['id'] == i and x['where'] == 'worn' for x in row['on']), 'read back as on (worn): ' + i, row['on'])
            add(LP.apply(out, {who: {'on': [{'id': i}]}})[0] == out, 'twice = once: ' + i)
            add(LP.apply(out, {who: {'off': [i]}}, copies(new))[0] == b, 'off with the copy: the same bytes: ' + i)
            nc = LP.apply(out, {who: {'off': [i]}})[0]
            add(gone_everywhere(nc, who, e) and [(sl, ks) for sl, _, ks in CL.records(fl.Save(nc).text(CL.LOOKS), who)] == recs0,
                'off without a copy: nothing of it left, the look records as before: ' + i)
            other = next(j for j in ids if j != i)
            two = LP.apply(out, {who: {'on': [{'id': other}]}})[0]
            wk = [x for x, _ in CL.worn_state(fl.Save(two).text(CL.LOOKS), who)['kits'][1]]
            add(E[who][other]['kits'][0] in wk and k not in wk, 'another long nails takes its place: %s -> %s' % (i, other))
            # a save in the game (23 places) after the app's Prepare (its last step gives the 10 places the game keeps: app._stay_on):
            # still on, or named before the upload as one that may come off (stay_on.late)
            o2, _, late = app._stay_on(b, out, [], None, None)
            g = TS.game_saves(o2, 0)
            gk = [x for x, _ in CL.worn_state(fl.Save(g).text(CL.LOOKS), who)['kits'][1]]
            said = any(y.get('kit') == k for x in late for y in x['kits'])
            add((k in gk and any(x['id'] == i for x in next(y for y in LP.read(g)['characters'] if y['who'] == who)['on'])) or (k not in gk and said),
                'after a save in the game (23 places): still on, or said before: ' + i, 'said' if said else '')
        # never with the shop's polish by chance (app._nails_clash), the polish worn or put on in the same Prepare
        import cosmetics as CS
        pol = next(x['id'] for x in CS.offer()['lucia'] if x['kind'] == 'nails' and x['ok'])
        import autofix
        fixes = []
        def clash(raw, parts, cos):
            try:
                app._nails_clash(raw, parts, cos)
            except app.Fail as x:
                fixes.append(autofix.fix_for(x, raw, {'parts': parts, 'cosmetics': cos}, 'parts'))
                return getattr(x, 'why', x.code)
            return None
        on1 = {who: {'on': [{'id': ids[0]}]}}
        add(clash(b, on1, {who: {'on': [pol]}}) == 'parts_nails', 'long nails and a polish in one Prepare: refused')
        try:
            wp = CS.apply(b, {who: {'on': [pol]}})[0]
        except Exception:                                    # noqa: BLE001 - a save the cosmetics can't change: that part is not tried here
            wp = None
        if wp is not None:
            add(clash(wp, on1, None) == 'parts_nails', 'long nails while a polish is worn: refused')
            add(clash(wp, on1, {who: {'off': [pol]}}) is None, 'long nails with the polish taken off in the same Prepare: fine')
            wl = LP.apply(b, on1)[0]
            add(clash(wl, None, {who: {'on': [pol]}}) == 'parts_nails' and clash(wl, {who: {'off': [ids[0]]}}, {who: {'on': [pol]}}) is None,
                'a polish while long nails are worn: refused; with them taken off: fine')
            # Fix it for me: the newest pick wins, the older one comes off (a worn one: 'off'; both picked: the polish pick out)
            add(fixes[0] == {'do': 'drop', 'part': 'cosmetics', 'who': who, 'piece': pol}
                and fixes[1] == {'do': 'off', 'part': 'cosmetics', 'who': who, 'piece': pol}
                and fixes[2] == {'do': 'off', 'part': 'parts', 'who': who, 'piece': ids[0]}, 'Fix it for me takes the older one off', fixes)
    except Exception:                                        # noqa: BLE001 - a crash is a failure, with its place
        import traceback
        add(False, 'no crash', traceback.format_exc()[-500:])
    return res


def run_n(pool_map, n=20):
    pool = [(os.path.join(HERE, 'testdata', 'learn', 'save%02d.dat' % k), None) for k in range(1, 9)]
    pool = [(p, open(p, 'rb').read()) for p, _ in pool if os.path.isfile(p)]
    rnd = random.Random(23)
    real = saves()
    pool += rnd.sample(real, min(len(real), n - len(pool)))
    for res in pool_map(nails_job, pool):
        for c, w, d in res:
            check(c, w, d)


if __name__ == '__main__':
    import concurrent.futures as cf
    only_f, only_r, only_n = sys.argv[1:] == ['F'], sys.argv[1:] == ['R'], sys.argv[1:] == ['N']
    with cf.ProcessPoolExecutor(max_workers=int(os.environ.get('LP_PROCS') or max(2, min(8, (os.cpu_count() or 2) - 2)))) as ex:
        use = None if only_f or only_r or only_n else run_b(lambda fn, xs: ex.map(fn, xs, chunksize=1))
        if not only_f and not only_r:
            run_n(lambda fn, xs: ex.map(fn, xs, chunksize=1))
        if not only_n:
            run_r(lambda fn, xs: ex.map(fn, xs, chunksize=1))
        if not only_r and not only_n:
            run_f(lambda fn, xs: ex.map(fn, xs, chunksize=1))
    if use:
        broken(use)
    print('look_parts: %d passed, %d failed' % (ok, bad))
    sys.exit(1 if bad else 0)
