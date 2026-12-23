# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
"""An NPC by its hash code (engine/npc_code.py, engine/npc_codes_data.py, 2026-12-22), and the same in the paste box (engine/anypiece.py).
  A the two numbers of a name, against a real pair players shared   B every look of our lists by each of its codes, in every way people write them
  C the names in npc_codes_data.py: proven by the number, no child, nothing the page leaves out   D what is left out is never named
  E names stay names (the search by name)   F faces and pieces lead to who has them   G a whole list of pieces, a mod menu's line
  H the paste box   I the page's question (npc_find.route), the card, speed
Run: python -B -X utf8 engine/test_npc_code.py   (no save, no network)"""
import random
import re
import sys
import time

sys.path.insert(0, __file__.replace('\\', '/').rsplit('/', 1)[0])
import anypiece as A            # noqa: E402
import characters as C          # noqa: E402
import npc_card as K            # noqa: E402
import npc_code as N            # noqa: E402
import npc_codes_data as D      # noqa: E402
import npc_find as F            # noqa: E402

CL = C.CL
GOOD, BAD = [0], []


def check(ok, what):
    if ok:
        GOOD[0] += 1
    else:
        BAD.append(what)
        if len(BAD) < 40:
            print('FAIL', what)


def ids(r):
    return {(x['who'], x['id']) for x in r['rows']}


def signed(v, bits):
    return v - (1 << bits) if v >> (bits - 1) else v


def main():
    rnd = random.Random(7)
    rows = [r for r in F.everyone() if r.get('look')]
    # A. the numbers
    pair = 's_f_x_pg_tattooparlour_casual_mixed_low_00'
    check('%08x' % N.joaat(pair) == '0036febb' and '%016x' % N.murmur(pair) == 'f3a25086ebb63a46', 'A1 the pair players shared')
    check('%08x' % N.joaat('CS_Dook') == 'fdadebbb' and N.joaat('cs_dook') == N.joaat('CS_DOOK'), 'A2 capitals do not matter')
    # B. every look by its codes
    long_, none8 = 0, []
    for r in rows:
        who, sg = r['who'], r['id']
        c = N.codes(who, sg)
        if not c['h8']:
            none8.append(sg)
        ways = []
        check(c['h8'] or c['h16'] or CL.PRESETS[(who, sg)]['model'] in N.PLAYER, 'B0 %s has a code' % sg)
        if c['h8']:
            v = int(c['h8'], 16)
            ways += ['0x%08X' % v, '0x%x' % v, ' 0x%s, ' % c['h8'], str(v), str(signed(v, 32)) if v >> 31 else '0x%08X' % v, 'Hash: 0x%08X (NPC)' % v, c['h8'].upper()]
        if c['h16']:
            v = int(c['h16'], 16)
            long_ += 1
            ways += ['0x%016X' % v, c['h16'], '0x%x' % v, str(v), str(signed(v, 64))]
        if c['model']:
            ways += [c['model'], c['model'].upper(), 'npc.5=%s|look:3,' % c['model']]
            check('%08x' % N.joaat(c['model']) == c['h8'] and '%016x' % N.murmur(c['model']) == c['h16'], 'B1 %s: the codes are its name\'s' % sg)
        for w in ways:
            got = N.read(w, None, 60)
            check(got and got['kind'] == 'npc' and (who, sg) in ids(got) and got['h8'] == c['h8'] and got['h16'] == c['h16'], 'B2 %s by %r: %s' % (sg, w, got and (got['kind'], sorted(ids(got))[:4])))
    check(len(none8) <= 4, 'B3 the short code of every look but two that have the long one only and two faces without a model of their own: %s' % none8)
    check(len(rows) - long_ <= 10, 'B4 the long code of all but the few whose name nobody knows (%d of %d)' % (long_, len(rows)))
    # C. the names
    numbers = {N.number(p['model']) for p in CL.PRESETS.values()} - {None}
    models = {p['model'] for p in CL.PRESETS.values()}
    check(all(N.joaat(n) in numbers for n in D.MODELS), 'C1 every name of MODELS is proven by the number in the table')
    check(not set(D.ALONE) & (set(D.MODELS) | set(N.PLAYER)), 'C2 the models without a face are no others')
    check(not [n for n in (*D.MODELS, *D.ALONE) if C._NOT.search(n.replace('_', ' ')) or F.CHILD.search(n.replace('_', ' ')) or n != n.lower() or not re.fullmatch(r'[a-z0-9_]+', n)], 'C3 no child and nothing the page leaves out among them')
    for n in D.ALONE:
        got = N.read(n)
        if n in models or N.joaat(n) in numbers:         # (a look came for it since)
            continue
        check(got and got['kind'] in ('known', 'npc') and all(r.get('only') == 'clothes' or got['kind'] == 'known' or r['look'] for r in got['rows']), 'C4 %s: %s' % (n, got and got['kind']))
    # D. what is left out: no name, nobody to put on
    ours, left = {(r['who'], r['id']) for r in rows}, 0
    for (who, sg), p in CL.PRESETS.items():
        if (who, sg) in ours or not C._NOT.search(p.get('name') or ''):
            continue
        num = N.number(p['model'])
        got = N.read(p['model'] if num is None else '0x%08X' % num if num < 1 << 32 else '0x%016X' % num, None, 60)
        left += got['kind'] == 'left'
        check(got and got['kind'] in ('left', 'npc') and (who, sg) not in ids(got) and not C._NOT.search(got['name'] or ''), 'D1 %s is left out: %s' % (sg, got))
        check(got['kind'] != 'left' or not (got['rows'] or got['name'] or got['model'] or got['h8']), 'D2 %s: nothing told of it' % sg)
    check(left > 20, 'D3 %d left out' % left)
    # E. names are names
    for r in F.everyone():
        check(N.read(r['name']) is None, 'E1 the name %r is no code: %s' % (r['name'], N.read(r['name'])))
    for t in ('dook', 'gym', 'deadbeef', 'nate bozer', 'facade', '911', 'the 2 men', '', '   ', 'Lucia', 'bartender 3', '2026-12-22', 'a_b', 'c_s'):
        check(N.read(t) is None, 'E2 %r is a word' % t)
    for t in ('0xdeadbeef', 's_m_y_foo_00', '0x1', '12ab34cd'):
        got = N.read(t)
        check(got and got['kind'] == 'none' and not got['rows'], 'E3 %r: a code nobody has: %s' % (t, got))
    for n, who in N.PLAYER.items():
        check(N.read(n)['kind'] == 'player' and N.read(n)['name'] == who and N.read('0x%08X' % N.joaat(n))['kind'] == 'player', 'E4 %s is %s' % (n, who))
    # F. faces and pieces
    for r in rows:
        p = CL.PRESETS[(r['who'], r['id'])]
        for h in C._heads_of(r['who'], p):
            got = N.read('0x' + h.upper(), None, 60)
            check(got['kind'] in ('face', 'npc') and (got['kind'] == 'npc' or (r['who'], r['id']) in ids(got)), 'F1 %s: the face %s: %s' % (r['id'], h, got['kind']))
    for k in rnd.sample(sorted(k for k in F.ND.PIECES if K._adult(k, None) is not True), 400):
        got = N.read(k if re.search(r'\d', k) else '0x' + k, None, 60)
        check(got is None or got['kind'] in ('piece', 'none', 'npc', 'face'), 'F2 %s: %s' % (k, got and got['kind']))
        if got and got['kind'] == 'piece':
            check(got['total'] >= len(got['rows']) > 0, 'F3 %s: somebody has it' % k)
    # G. lists
    for r in rnd.sample(rows, 250):
        p = CL.PRESETS[(r['who'], r['id'])]
        mine = [(k, s) for g in ('face', 'hair', 'body', 'outfit') for k, s in p.get(g) or ()]
        if len(mine) < 4 or CL.PRESETS[(r['who'], r['id'])]['model'] in N.PLAYER:
            continue
        got = N.read('\n'.join('0x%s.0x%s' % (k.upper(), s.upper()) for k, s in mine))
        same = got['rows'] and (got['rows'][0]['id'] == r['id'] or C._heads_of(r['who'], CL.PRESETS[(got['rows'][0]['who'], got['rows'][0]['id'])]) == C._heads_of(r['who'], p))
        check(got['kind'] == 'list' and same and got['share'] >= .5, 'G1 %s from its %d pieces: %s' % (r['id'], len(mine), (got['kind'], [x['id'] for x in got['rows']], got.get('share'))))
    X, crowd = N._index(), 0
    for name, e in X['name'].items():
        for r in e['rows'] if len(e['rows']) > 1 else ():
            if r.get('look'):
                p = CL.PRESETS[(r['who'], r['id'])]
                got = N.read('npc.5=%s|look:3,' % name + ','.join('=%s:%s' % (k.upper(), s.upper()) for g in ('face', 'hair', 'body', 'outfit') for k, s in p.get(g) or ()))
                crowd += 1
                check(got['rows'][0]['id'] == r['id'], 'G2 the line of %s leads to its own face, not %s' % (r['id'], got['rows'][0]['id']))
    check(crowd >= 20, 'G3 %d faces of crowd models' % crowd)
    # H. the paste box
    clash = [r['id'] for r in rows if (N.codes(r['who'], r['id'])['h8'] or '') in A._data()['id']]
    check(not clash, 'H1 no NPC code is also a piece of clothing: %s' % clash)
    for r in rnd.sample(rows, 200):
        c = N.codes(r['who'], r['id'])
        got = A.read('look: 0x%s !' % (c['h8'] or c['h16']).upper())
        check(got['person'] and got['person']['kind'] == 'npc' and (r['who'], r['id']) in ids(got['person']) and not got['items'] and not got['unknown'], 'H2 %s pasted: %s' % (r['id'], got['person'] and got['person']['kind']))
    for t in ('0xC3EEC7E4', '0x11FE2CA2 0x9D37F3EF', 'black cargo pants', '0xDEADBEEF', '', 'XO1-L-107C-YV7J-P79', '4928ba55 5f02af5b ac629c44 2413b688 c3eec7e4'):
        check(A.read(t)['person'] is None, 'H3 %r is clothes or nothing: no person' % t)
    check(A.read('0xDEADBEEF')['unknown'] == ['0xDEADBEEF'], 'H4 a code nobody knows is still said')
    got = A.read('0x0036FEBB 0xC3EEC7E4')
    check(got['person'] and len(got['items']) == 1, 'H5 an NPC and a piece: both')
    # I. the page's question, the card, speed
    f = F.route({'find': '0xC3EEC7E4', 'n': 1})['found']
    g = F.route({'find': '0xC3EEC7E4', 'n': 1, 'start': 1})['found']
    check(f['code']['kind'] == 'piece' and f['total'] == g['total'] == 2 and len(f['list']) == len(g['list']) == 1 and f['list'] != g['list'] and g['start'] == 1, 'I1 more of them, page by page')
    check('rows' not in f['code'] and f['q'] == '0xC3EEC7E4', 'I2 the people stand in the list')
    # (2026-12-23: the search forgives one wrong letter now, 'word' finds Lord Demon; so a text of letters no name is near to must find nobody)
    check(F.route({'find': 'qzxv ' * 900})['found']['total'] == 0 and isinstance(F.route({'find': 'word ' * 900})['found']['total'], int)
          and 'code' not in F.route({'find': 'dook'})['found'], 'I3 a long text is no error, a name is a name')
    for bad in ('x', -1, True):
        try:
            F.route({'find': 'dook', 'start': bad})
            check(False, 'I4 start %r refused' % (bad,))
        except K.CardError as e:
            check(e.code == 'bad_request', 'I4 start %r refused' % (bad,))
    for r in rnd.sample(rows, 60):
        check(K.route({'who': r['who'], 'id': r['id']})['card']['hashes'] == N.codes(r['who'], r['id']), 'I5 the card of %s tells the codes' % r['id'])
    only = [r for r in F.everyone() if r.get('only') == 'clothes']
    check(only and all(set(F.card(r['who'], r['id'])['hashes']) == {'h8', 'h16', 'model'} for r in only[:20]), 'I6 also the card of people whose clothes alone are known')
    t = time.perf_counter()
    for r in rows[:300]:
        N.read('0x' + (N.codes(r['who'], r['id'])['h8'] or 'fdadebbb'))
    check((time.perf_counter() - t) / 300 < .02, 'I7 fast (%.4f s each)' % ((time.perf_counter() - t) / 300))
    print('%s: NPC hash codes, %d checks%s' % ('FAIL' if BAD else 'PASS', GOOD[0] + len(BAD), ', %d failed' % len(BAD) if BAD else ''))
    return 1 if BAD else 0


if __name__ == '__main__':
    sys.exit(main())
