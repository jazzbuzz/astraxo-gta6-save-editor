# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
"""Test of AI Detection's search by name (engine/npc_find.py, 2026-12-22): every name of the wearers' index (the owner's list of 1,654 NPCs)
leads to a card, every look of our Characters page is found by its name, nothing left out by the page's rules comes back in.
Run: python -B -X utf8 engine/test_npc_find.py   (no save, no network)"""
import re
import sys
import time

sys.path.insert(0, __file__.replace('\\', '/').rsplit('/', 1)[0])
import characters as C          # noqa: E402
import npc_card as K            # noqa: E402
import npc_find as F            # noqa: E402
import npcwear as NW            # noqa: E402
import wear_now as W            # noqa: E402
import npcindexdata as ND       # noqa: E402

GOOD, BAD = [0], []


def check(ok, what):
    if ok:
        GOOD[0] += 1
    else:
        BAD.append(what)
        print('FAIL', what)


def refused(body, code='bad_request'):
    try:
        K.route(body)
    except K.CardError as e:
        return e.code == code
    return False


def main():
    rows, names = F.everyone(), F._ALL['names']
    ours = K._ours()
    # A. who is in the list
    want = [n for n in ND.PEOPLE if not C._NOT.search(n) and not F.CHILD.search(n)]
    check(len(ND.PEOPLE) == 1654, 'A1 the index has 1,654 names (%d)' % len(ND.PEOPLE))
    check(all(n in names for n in want), 'A2 every name of the index leads to a card: %s' % [n for n in want if n not in names][:5])
    faces = sum(1 for n in want if names[n].get('only') != 'clothes')
    check(faces >= 1600, 'A3 at least 1,600 of them to a person with a face (%d)' % faces)
    looks = {(K.WHO[l['inv']], l['id']) for l in C.looks()}
    check({(r['who'], r['look']) for r in rows if r['look']} == looks, 'A4 every look of the Characters page, and no other')
    check(len({(r['who'], r['id']) for r in rows}) == len(rows), 'A5 each once')
    check(not [r['name'] for r in rows if C._NOT.search(r['name']) or F.CHILD.search(r['name'])], 'A6 nobody the page leaves out, no child')
    check(all((who, sg) in ours for who, sg in F.SAME.values()), 'A7 the other names lead to looks we have')
    check(all(r['part'] in K.PARTS and r['who'] in K.WHO for r in rows), 'A8 part and side')
    # A9 (2026-12-22) a street look whose head a story look took (characters._TAKEN) leads to that story card, never to clothes alone
    taken = F._taken()
    check(len(taken) >= 7, 'A9a the taken street looks are known by their old names (%d)' % len(taken))
    for (who, sg), (mine, old) in taken.items():
        hit = [n for n in want if F.fold(n) == F.fold(old)]
        check(all(names[n]['id'] == mine and names[n]['who'] == who for n in hit), 'A9b %s leads to the story card %s (%s)' % (old, mine, [names[n]['id'] for n in hit]))
    for q, name in (('sprunk security', 'Chuck'), ('cemetery caretaker', 'Dirty Cop 2'), ('shooting range worker', 'Jasir')):
        got = F.find(q)['list']
        check(got and got[0]['name'] == name and not got[0].get('only'), 'A9c "%s" -> %s (%s)' % (q, name, got[0]['name'] if got else None))
    # B. the search
    slow = 0
    for r in rows:
        t = time.perf_counter()
        got = K.route({'find': r['name'], 'who': r['who'], 'n': 60})['found']
        slow = max(slow, time.perf_counter() - t)
        check(any(x['id'] == r['id'] for x in got['list']), 'B1 %s is found by the name' % r['name'])
        check(got['total'] >= len(got['list']) and not [k for x in got['list'] for k in x if k.startswith('_')], 'B2 plain rows %s' % r['name'])
    check(slow < 0.1, 'B3 fast (%.3f s at most)' % slow)
    for q, name in (('dook', 'Dook'), ('niko', 'Niko Bellic'), ('dre quan', 'Dre’Quan'), ('mandy', 'Mandy'), ('nate bozer', 'Nate'), ('the hitman', 'Niko Bellic')):
        got = F.find(q)['list']
        check(got and got[0]['name'] == name, 'B4 "%s" -> %s (%s)' % (q, name, got[0]['name'] if got else None))
    for q, least in (('gym', 11), ('bodybuilder', 5), ('muscles', 5), ('bartender', 6), ('police', 60), ('san4san', 3), ('demon', 5), ('', 1200)):
        check(F.find(q)['total'] >= least, 'B5 "%s" finds at least %d (%d)' % (q, least, F.find(q)['total']))
    a, b = F.find('', start=0, n=24), F.find('', start=24, n=24)
    check(len(a['list']) == 24 and not {(x['who'], x['id']) for x in a['list']} & {(x['who'], x['id']) for x in b['list']}, 'B6 page after page, nobody twice')
    check(sum(a['parts'].values()) == a['total'] == len(rows), 'B7 the parts add up')
    p = F.find('', part='monster')
    check(p['total'] == a['parts']['monster'] and all(x['part'] == 'monster' for x in p['list']), 'B8 one part only')
    check(F.find('zzzz no such name')['total'] == 0, 'B9 nothing found is an empty list')
    # C. the cards
    only = [r for r in rows if r.get('only') == 'clothes']
    for r in only:
        c = K.route({'who': r['who'], 'id': r['id']})['card']
        check(c['wears'] and c['name'] == r['name'] and c['look'] is None and not c['codes']['npc'] and c['face']['head'] is None, 'C1 clothes only: %s' % r['name'])
        check(not [w for w in c['wears'] if K._adult(w['id'], w['name'])], 'C2 no 18+ piece: %s' % r['name'])
    for r in rows[::40]:
        if r.get('only') != 'clothes':
            check(K.route({'who': r['who'], 'id': r['id']})['card']['look'] == r['look'], 'C3 the card of %s' % r['name'])
    # E. one click: what a person wears can go on in the very way that person wears it (Dook's sneakers sit under his jeans)
    ways = {n: {v['id']: set(v.get('ways') or [v['state']]) | {v['state']} for c in W.npc_cards(n) for v in c['v']} for n in (0, 1)}
    own = [(who, sg, k, st) for (who, sg), p in F.CL.PRESETS.items() for part in ('outfit', 'worn') for k, st in p.get(part) or () if k in ways[K.WHO.index(who)]]
    check(len(own) > 200 and any(st != NW.BASE for *_, st in own), 'E0 there are such pieces (%d)' % len(own))
    for who, sg, k, st in own:
        check(st in ways[K.WHO.index(who)][k], 'E1 %s wears %s as %s: the page can write it' % (sg, k, st))
    street = [r for r in rows if r['look'] and not r['clothes'] and r['part'] not in ('story', 'monster')]
    dressed = [r for r in street if K.route({'who': r['who'], 'id': r['id']})['card']['wears']]
    check(len(dressed) >= 900 and len(street) - len(dressed) < 20, 'E2 street people come with the clothes of their card (%d of %d)' % (len(dressed), len(street)))
    # D. refusals: never an error of ours
    for body in ({'find': 5}, {'find': 'x' * 64001}, {'find': '', 'part': 'nobody'}, {'find': '', 'who': 'niko'}, {'find': '', 'start': -1}, {'find': '', 'start': 'a'}, {'find': '', 'n': True}):
        check(refused(body), 'D1 refused: %r' % (str(body)[:60],))
    # (2.2.0: the box takes a pasted list up to 64,000 characters, npc_code.read; the search itself still takes 80, route() cuts)
    try:
        F.find('x' * 81)
        check(False, 'D1b the search takes 80 characters')
    except K.CardError as e:
        check(e.code == 'bad_request', 'D1b the search takes 80 characters')
    check(F.route({'find': 'x' * 81})['found']['total'] == 0, 'D1c a longer text: its first words, nobody here')
    check(refused({'who': 'jason', 'id': 'npcwear_9999'}, 'not_in_catalog') and refused({'who': 'lucia', 'id': 'npcwear_0'}, 'not_in_catalog'), 'D2 an unknown person')
    print('names with a face %d of %d, clothes only %d, looks %d' % (faces, len(want), len(only), len(looks)))
    print('PASS' if not BAD else 'FAIL', GOOD[0], 'checks,', len(BAD), 'failed')
    return 1 if BAD else 0


if __name__ == '__main__':
    sys.exit(main())
