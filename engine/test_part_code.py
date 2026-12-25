# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
"""A code that is no clothes (engine/part_code.py, 2026-12-22) and the same in the paste box (engine/anypiece.py, 'parts').
  A one of each kind   B every code of our lists: who it is for, which editor can put it on, a name or the people who have it
  C the ways people write them   D bodies: a whole body code, single positions, a slider's or a place's own number
  E next to clothes, people and codes nobody knows; many at once; rubbish; speed
  F from a pasted text into a real save and read back: hair, colour, beard, tattoo and body for both characters
Run: python -B -X utf8 engine/test_part_code.py [abcde|f] [how many saves for F]   (no network; F writes only in memory and a temp folder)"""
import random
import re
import sys
import time

sys.path.insert(0, __file__.replace('\\', '/').rsplit('/', 1)[0])
import anypiece as A            # noqa: E402
import barber_shop              # noqa: E402,F401
import characters as C          # noqa: E402
import look_parts as LP         # noqa: E402
import part_code as P           # noqa: E402
from sgx164 import barber as BB, bodysliders as BS      # noqa: E402

WHO = ('lucia', 'jason')
KEYS = {'kind', 'who', 'how', 'id', 'name', 'from', 'more', 'at', 'look'}
MORE = {'eyes': {'colour'}, 'tattoos': {'what', 'part'}, 'skin': {'what', 'part'}}       # (2026-12-23 what the game says the piece is)
KINDS = {'bb': {'hair', 'colour', 'beard', 'beardColour', 'brows', 'lashes'}, 'lp': {'hair', 'beard', 'brows', 'lashes', 'tattoos', 'skin', 'eyes', 'nails'}, 'ink': {'tattoo'},
         'body': {'slider'}, None: {'body', 'layer', 'slider'}}
GOOD, BAD = [0], []


def check(ok, what, info=''):
    if ok:
        GOOD[0] += 1
    else:
        BAD.append(what)
        if len(BAD) < 40:
            print('FAIL', what, str(info)[:500])


def parts(text, **k):
    return A.read(text, **k)['parts']


def one(text, **k):
    """The first row of the only part a text gives, or {}."""
    got = parts(text, **k)
    return got[0]['rows'][0] if len(got) == 1 else {}


def tats():
    from sgx import tattoos
    return tattoos.offer()


def lists():
    """[(kit, who, how, id)]: every code of ours that goes on by itself."""
    out = [(r['id'], n, 'bb', r['id']) for n, w in enumerate(WHO) for k, rows in BB.OFFER[w].items() if k in P.BB_KIND for r in rows if r['source'] != 'more']
    out += [(r['kits'][0], n, 'lp', r['id']) for n, w in enumerate(WHO) for r in LP.offer()[w] if len(r['kits']) == 1]
    out += [(r['id'], WHO.index(r['who']), 'ink', r['id']) for r in tats()]
    out += [(kit, None, 'body', s['id']) for s in BS.DATA['sliders'] for _, kit in s['opts']]
    return out


def abcde():
    rnd = random.Random(20261222)
    # A. one of each kind (codes players posted, and our own lists')
    for kit, kind, who, how, id_ in (
            ('a187dec1', 'hair', 0, 'bb', 'a187dec1'), ('332bb5d4', 'hair', 1, 'lp', 'j-hair-332bb5d4'), ('b9691420', 'colour', 0, 'bb', 'b9691420'),
            ('43987b75', 'beard', 1, 'bb', '43987b75'), ('0796bbb2', 'beard', 1, 'lp', 'j-beard-0796bbb2'), ('0a583c2e', 'beardColour', 1, 'bb', '0a583c2e'),
            ('2e50b2e8', 'brows', 0, 'bb', '2e50b2e8'), ('5305781b', 'lashes', 0, 'bb', '5305781b'), ('5f0f2930', 'tattoo', 1, 'ink', '5f0f2930'),
            ('e3a5b95a', 'slider', None, 'body', 'c3f0ff7d'), ('c3f0ff7d', 'slider', None, None, 'c3f0ff7d'), ('02396304', 'body', 0, None, 'eyes'),
            ('1b4cda3d', 'body', 1, None, 'head'), ('ea24b45e', 'layer', None, None, 'ea24b45e'),
            # 2026-12-23 pieces no list gave a role, by the game's own word; hair and beards of people without a card of their own
            ('c03ab001', 'body', 1, None, 'lashes'), ('88a9469c', 'body', 1, None, 'beard'), ('aea95cf0', 'body', 1, None, 'beard'),
            ('75ed5138', 'hair', 1, 'lp', 'j-hair-75ed5138'), ('04be57a4', 'hair', 0, 'lp', 'l-hair-04be57a4'),
            ('180c250c', 'beard', 1, 'lp', 'j-beard-180c250c'), ('37198550', 'beard', 1, 'lp', 'j-beard-37198550')):
        r = (P.read(kit) or [{}])[0]
        check((r.get('kind'), r.get('who'), r.get('how'), r.get('id')) == (kind, who, how, id_), 'A %s is %s' % (kit, kind), r)
        check(P.read(kit.upper()) == P.read(kit), 'A %s in capitals' % kit)
    check(P.read('02396304')[0]['look'] in {r['id'] for r in C.looks()}, 'A eyes lead to a character of Character Swap')
    two = P.read('02851771')
    check([x['who'] for x in two] == [0, 1] and {x['kind'] for x in two} == {'colour'}, 'A a colour both can have: both', two)
    for no in ('', None, 'zzzzzzzz', '1234567', '123456789', 'deadbeef', '00000000', '44e21c90', 7, '<script>'):
        check(P.read(no) == [], 'A %r is nobody\'s code' % (no,), P.read(no))
    # B. every code of our lists
    import app
    page = app._barber_visible({'offer': BB.OFFER})['offer']              # (what /api/barber sends the page, so what the page can pick)
    hidden = {r['id'] for r in BB.OFFER['jason']['beard']} - {r['id'] for r in page['jason']['beard']}
    check(len(hidden) == 51 and sum((P.read(k) or [{}])[0].get('how') == 'lp' for k in hidden) == 49 and not any(r['how'] == 'bb' for k in hidden for r in P.read(k)),
          'B a beard that did not show the barber\'s way goes on as another character\'s', [k for k in hidden if (P.read(k) or [{}])[0].get('how') != 'lp'])
    offer = {'bb': {(n, r['id']) for n, w in enumerate(WHO) for rows in page[w].values() for r in rows}, 'lp': {(n, r['id']) for n, w in enumerate(WHO) for r in LP.offer()[w]},
             'ink': {(WHO.index(r['who']), r['id']) for r in tats()}, 'body': {(None, s['id']) for s in BS.DATA['sliders']}}
    every = lists()
    kinds = {}
    for kit, who, how, id_ in every:
        rows = P.read(kit)
        check(rows and any((r['who'], r['how'], r['id']) == (who, how, id_) for r in rows) or any(r['who'] == who and r['how'] for r in rows), 'B %s (%s %s)' % (kit, how, id_), rows)
        kinds.setdefault(rows[0]['kind'] if rows else '-', []).append(kit)
    seen = set()
    for kit in sorted({x[0] for x in every} | set(P._index())):
        rows = P.read(kit)
        seen.update(r['kind'] for r in rows)
        check(1 <= len(rows) <= 4 and all(set(r) == KEYS | MORE.get(r['kind'], set()) and r['kind'] in KINDS[r['how']] for r in rows), 'B %s: every row has one shape' % kit, rows)
        check(all(r['how'] is None or (r['who'], r['id']) in offer[r['how']] for r in rows), 'B %s: what can go on is in its editor\'s list' % kit, rows)
        check(all(r['name'] or r['from'] or r['how'] == 'ink' for r in rows if r['how']), 'B %s: a name, or who has it' % kit, rows)
        check(len({(r['who'], r['kind']) for r in rows}) == len(rows), 'B %s: each character and kind once' % kit, rows)
        check(rows[0]['how'] is not None or all(r['how'] is None for r in rows), 'B %s: what can go on comes first' % kit, rows)
    check(seen == {'hair', 'colour', 'beard', 'beardColour', 'brows', 'lashes', 'tattoo', 'tattoos', 'skin', 'slider', 'eyes', 'nails'}, 'B every kind is there', seen)
    clothes = sorted(A._data()['id'])
    check(len(clothes) > 5000 and all(A._clothing(k) for k in clothes[:50]), 'B the clothes to compare with', len(clothes))
    for kit in rnd.sample(clothes, 1500):
        check(not A._is_part(kit), 'B %s is clothes and stays clothes' % kit)
    # C. the ways people write them
    for kit, who, how, id_ in rnd.sample([x for x in every if x[2] != 'body'], 120):
        want = P.read(kit)[0]
        for text in ('0x' + kit.upper(), kit, 'Hair afro 1 (2) 0x%s' % kit, kit.upper() + ':EA24B45E', '%s44e21c90' % kit, '0x%s 0x44E21C90' % kit.upper(),
                     '<Item hash="0x%s" variant="0x44E21C90"/>' % kit.upper(), '`%s`' % kit, 'code:%s,' % kit):
            if A._list_known(kit):                                   # (2026-12-24, 2.4.0: a head part with a card in the big list is that card, put on by wearNow -> look_parts)
                r = A.read(text)
                check([(x['id'], x['way'], x['who'] in (who, None)) for x in r['items']] == [(kit, 'npc', True)] and not r['parts'], 'C %r: its card' % text, r['items'])
                continue
            check(one(text) == want, 'C %r' % text, parts(text))
    a, b, c = 'a187dec1', '43987b75', '67a18b64'
    for text in ('%s %s %s' % (a, b, c), '0x%s\n0x%s\n0x%s' % (a, b, c), '%s,%s;%s' % (a, b, c), '- hair %s\n- beard %s\n- ink %s' % (a, b, c)):
        check([p['rows'][0]['id'] for p in parts(text)] == [a, b, c], 'C three in one text %r' % text, parts(text))
    # D. bodies
    body = {s['id']: rnd.choice(s['opts'])[1] for s in BS.DATA['sliders'][:12]}
    got = parts(' '.join('0x' + k.upper() for k in body.values()))
    check(len(got) == 1 and got[0]['rows'][0]['kind'] == 'sliders' and got[0]['rows'][0]['shape'] == body and got[0]['rows'][0]['n'] == 12, 'D twelve positions are one body', got)
    r = one('SGBODY1-' + '.'.join(body.values()))
    check(not r or r.get('shape') == body, 'D a whole body code is no other body', r)
    r = one('e3a5b95a')
    check(r['kind'] == 'sliders' and r['name'] == 'Butt: shape' and r['at'] == 0.1 and r['shape'] == {'c3f0ff7d': 'e3a5b95a'}, 'D one position says its slider', r)
    check(one('c3f0ff7d')['how'] is None and one('c3f0ff7d')['name'] == 'Butt: shape', 'D a slider\'s own number alone')
    check(one('ea24b45e')['kind'] == 'layer', 'D a place\'s number alone')
    check([p['rows'][0]['kind'] for p in parts('a187dec1:ea24b45e c3f0ff7d')] == ['hair'], 'D next to a real piece neither of them is shown', parts('a187dec1:ea24b45e c3f0ff7d'))
    # E. together
    shirt = '7ba5a300'
    r = A.read('0x%s 0xA187DEC1 0x5F0F2930 0x12345678 e3a5b95a' % shirt)
    check([i['id'] for i in r['items']] == ['0x' + shirt.upper()] or [i['id'] for i in r['items']] == [shirt], 'E the shirt is clothes', r['items'][:1])
    check([p['rows'][0]['kind'] for p in r['parts']] == ['hair', 'tattoo', 'sliders'] and r['unknown'] == ['0x12345678'], 'E hair, a tattoo and a body next to it; only the last code is unknown', (r['parts'], r['unknown']))
    r = A.read('02396304 a187dec1')
    check([p['rows'][0]['kind'] for p in r['parts']] == ['hair', 'body'], 'E what can go on comes first', r['parts'])
    many = [x[0] for x in rnd.sample([x for x in every if x[2] == 'ink'], 60)]
    r = A.read('\n'.join(many))
    check(len(r['parts']) == A.PARTS_MAX and r['more'] == len(set(many)) - A.PARTS_MAX and not r['unknown'], 'E sixty tattoos: 24 shown, the rest counted, none called unknown', (len(r['parts']), r['more'], r['unknown']))
    t = time.time()
    noise = ['%08x' % rnd.getrandbits(32) for _ in range(3000)]
    known = [x for x in noise if P.read(x)]
    check(len(known) <= 2, 'E numbers out of nowhere are nobody\'s', known)
    A.read(' '.join(noise[:1200]))
    for bad in ('0x', '0x' * 400, 'a187dec1' * 40, ':' * 300, '\x00a187dec1\x00', '<b>a187dec1</b>', 'ａ187dec1'):
        try:
            A.read(bad)
            check(True, 'E')
        except Exception as e:                       # noqa: BLE001
            check(False, 'E %r never breaks it' % bad[:20], e)
    check(time.time() - t < 20, 'E fast enough', time.time() - t)
    print('  codes by kind:', {k: len(v) for k, v in sorted(kinds.items())})


def wants(rows, n, b):
    """What the page sends for these rows on character n (ui/look-builder.js partInto and bodyInto): the body of /api/patch."""
    out, who = {}, WHO[n]
    back = {v: k for k, v in P.BB_KIND.items()}
    for r in rows:
        if r['how'] == 'bb':
            out.setdefault('barber', {}).setdefault(who, {})[back[r['kind']]] = r['id']
        elif r['how'] == 'lp':
            out.setdefault('parts', {}).setdefault(who, {'on': []})['on'].append({'id': r['id']})
        elif r['how'] == 'ink':
            out.setdefault('tattoos', {'add': []})['add'].append({'owner': who, 'item': r['id']})
        elif r['how'] == 'body':
            now = next(x for x in C.read(b) if x['inv'] == n)          # (ui/characters.js change(n))
            out.setdefault('changes', []).append({'src': 'characters', 'inv': n, 'idx': 0, 'value': 0, 'newValue': 1, 'now': now['now'], 'look': None, 'clothes': bool(now['clothes']),
                                                  'shape': dict(r['shape']), 'shapeNow': dict(now['shape'])})
    return out


def worn(b, n):
    """What the save has now: the barber's picks, other people's parts, tattoos worn, the body."""
    import app
    tt, _ = app._tattoo_mod()
    who = WHO[n]
    bb = next(x for x in barber_shop.read(BB, b)['characters'] if x['key'] == who)
    lp = next(x for x in LP.read(b)['characters'] if x['who'] == who)
    row = next(x for x in C.read(b) if x['inv'] == n)
    return {'bb': {k: v['id'] for k, v in bb['current'].items()}, 'lp': {x['id'] for x in lp['on']}, 'ink': {k for k, v in tt.read(b)['characters'][who]['have'].items() if v['worn']},
            'shape': dict(row['shape']), 'same': row['shapeSame'], 'now': row['now']}


def f(saves):
    import test_stay_on as T
    app, rnd = T.App(), random.Random(11)
    kits = {(n, r['id']): {r['id'], r['model'], r['wears'], *(r.get('pieces') or ())} for n, w in enumerate(WHO) for rows in BB.OFFER[w].values() for r in rows}
    every = lists()
    for save_no in range(1, saves + 1):
        b0 = T.save(save_no)
        for n, who in enumerate(WHO):
            # (2.4.0: without the head parts that have a card in the big list: those are cards, C above, put on by test_any_wear.py)
            pick = lambda how, kind: rnd.choice([k for k, w, h, _ in every if w == n and h == how and not A._list_known(k) and P.read(k)[0]['kind'] == kind and P.read(k)[0]['who'] == n])   # noqa: E731,B023
            body = {s['id']: rnd.choice(s['opts'])[1] for s in rnd.sample(BS.DATA['sliders'], 5)}
            texts = {'barber': [pick('bb', 'hair'), pick('bb', 'colour'), pick('ink', 'tattoo')], 'others': [pick('lp', 'hair'), pick('ink', 'tattoo'), *body.values()]}
            if n:
                texts['barber'].append(pick('bb', 'beard'))
                texts['others'].append(pick('lp', 'beard'))
            for name, codes in texts.items():
                tag = 'F save%02d %s, %s' % (save_no, who, name)
                text = 'look at this\n' + '\n'.join('0x%s:44E21C90' % k.upper() for k in codes)
                rows = [next((x for x in p['rows'] if x['who'] in (n, None)), p['rows'][0]) for p in parts(text, who=n)]
                check(len(rows) == len(codes) - (4 if name == 'others' else 0) and all(r['how'] for r in rows), tag + ': every code of the text is read', (codes, rows))
                got, _ = app.prepare(b0, wants(rows, n, b0))
                if not isinstance(got, bytes):
                    check(False, tag + ': one Prepare', getattr(got, 'args', got))
                    continue
                w, was = worn(got, n), worn(b0, n)
                for r in rows:
                    if r['how'] == 'bb':
                        check(w['bb'].get({v: k for k, v in P.BB_KIND.items()}[r['kind']]) in kits[(n, r['id'])], tag + ': %s %s is on' % (r['kind'], r['id']), w['bb'])
                    elif r['how'] in ('lp', 'ink'):
                        check(r['id'] in w[r['how']], tag + ': %s %s is on' % (r['kind'], r['id']), sorted(w[r['how']])[:9])
                    else:
                        check(all(w['shape'].get(k) == v for k, v in r['shape'].items()) and w['same'], tag + ': the body is on, in every outfit', (r['shape'], w['shape']))
                # (another character's hair on the own look reads as 'mixed', "parts of another look", since 1.2.7: look_parts.py)
                check(w['now'] == ('mixed' if w['lp'] and was['now'] == 'own' else was['now']) and was['ink'] <= w['ink'], tag + ': nothing else went: same face, the old tattoos', (was['now'], w['now']))
                check(worn(got, 1 - n) == worn(b0, 1 - n), tag + ': the other character is as before')


if __name__ == '__main__':
    t0, what = time.time(), sys.argv[1] if len(sys.argv) > 1 else 'abcdef'
    if set('abcde') & set(what):
        abcde()
    if 'f' in what:
        f(int(sys.argv[2]) if len(sys.argv) > 2 else 4)
    print('%s: codes that are no clothes, %d checks passed, %d failed (%.0f s)' % ('FAIL' if BAD else 'PASS', GOOD[0], len(BAD), time.time() - t0))
    sys.exit(1 if BAD else 0)
