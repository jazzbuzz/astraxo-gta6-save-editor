# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
"""engine/chains.py (2026-12-28, Trial): the Astra chains.

  list    the list is whole: 1,207 chains, each with a necklace our big list has a card and a shape of, a photo and its colour map; no code the game or our editor knows as
          something else; nobody's name in what the page gets
  exact   the 1,207 real records (engine/test_chains.json) come out again, letter for letter
  save    on the 18 test saves and about 12 real saves of this PC (read only, in memory; the app's own Prepare on a temp folder): a chain on each character: it is on, with
          exactly its record, everything else of the save as it was; another chain takes its place; once more: no change; taken off again: the outfit of before
  gone    without its files the editor works as before
Run: python -B engine/test_chains.py [part ...]        (6 processes, about half a minute)"""
import collections
import hashlib
import json
import random
import sys
import tempfile
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.stdout.reconfigure(errors='replace')
import allparts as AP             # noqa: E402
import allparts_data as AD        # noqa: E402
import chains as H                # noqa: E402
import customs as C               # noqa: E402
import drawings as DR             # noqa: E402
from test_customs import Tell     # noqa: E402

T0 = time.time()
BODY = (('l', 'L', 'b'), ('j', 'J', 'b'))


def mine(n):
    """the chains of a character"""
    d = H.doc()
    return [r[0] for r in d['rows'] if AD.CARDS[AP.card_of(d['models'][r[1]])][4] in BODY[n]]


def part_list(_=None):
    tell, d = Tell(), H.doc()
    rows = d['rows']
    tell(len(rows) == 1207 and len({r[0] for r in rows}) == 1207 and len(d['groups']) == 8 and len(d['colours']) == 12, 'list: all here')
    tell(sorted(collections.Counter(r[2] for r in rows)) == list(range(8)) and all(r[8] and all(0 <= c < 12 for c in r[8]) for r in rows), 'list: each has a group and a colour to choose by')
    tell(len(mine(0)) == 603 and len(mine(1)) == 604, 'list: for Lucia and for Jason', (len(mine(0)), len(mine(1))))
    with open(HERE / 'others/moreshapes.json', encoding='utf-8') as f:
        M = json.load(f)
    kinds = dict(zip(C.doc()['models'], C.doc()['of']))
    tell(all(m in M['shapes'] and AP.card_of(m) is not None and C.doc()['kinds'][kinds[m]][0] == H.PLACE for m in d['models']), 'list: each is a necklace the figure has a shape of')
    tell(all(M['tex'].get(d['maps'][r[6]], 0) & (2 if d['threes'][r[7]] else 1) for r in rows), 'list: each colour map is on the list of the figure')
    tell(all(not t or len(t.split(',')) == 3 for t in d['threes']), 'list: three colours or none')
    pics = AP._pics('p')
    tell(not pics or all(r[0] + H.STATE in pics for r in rows), 'list: each has its photo')
    known = set(DR.kits()) | {'%08x' % x for c in AD.CARDS for x in c[8][::6]} | {'%08x' % AD.NEAR[k] for k in range(0, len(AD.NEAR), 6)}
    import anypiece
    import inks
    import npcwear
    A = anypiece._data()
    words = known | {'%08x' % w for w in A['hash']} | set(A['states']) | set(A['layers']) | set(AD.STATES) | set(DR.PLACES) | {x[0] for x in inks.rows()['rows']} | set(npcwear.PIECES)
    hit = [k for k in words if H.has(k)]
    tell(len(words) > 50000 and not hit, 'list: no code of the game or of the editor is taken for a chain', (len(words), hit[:6]))
    tell(not [r[0] for r in rows if C.read(r[0])], 'list: no code is a chain and a custom at once')
    page = C.lists()['chains']
    tell(len(page['rows']) == 1207 and all(len(r) == 9 for r in page['rows']) and 'about' not in page and 'xeno' not in json.dumps(page).lower() and 'boost' not in json.dumps(page).lower(),
         "list: the page gets the list without anybody's name")
    k = rows[300][0]
    p = AP.piece(k)
    tell(p and p['custom'] and p['cat'] == H.PLACE and p['state'] == H.STATE and p['name'] == H.title(k) == 'Cotton Candy Plate' and p['place'] == 'x:necklaces' and DR.has(k) and DR.place(k) == H.PLACE and H.STATE in DR.states(k),
         'list: the big list knows a chain', p)
    tell(H.title(rows[0][0]) == 'Astra crew: rainbow rope and medallion' and not H.title('12345678') and not H.has('') and H.record(None) is None and not H.has('zz'), 'list: names')
    got = [[(x.get('id'), x.get('as'), x.get('way')) for x in anypiece.read(t)['items']] for t in ('0x' + k.upper(), k)]
    tell(got[0] and got[0][0][0] == k and got[0] == got[1], 'list: a pasted code of a chain is read', got)
    return tell


def part_exact(_=None):
    tell, want = Tell(), json.loads((HERE / 'test_chains.json').read_text(encoding='utf-8'))['records']
    wrong = [k for k, h in want.items() if hashlib.sha256(H.record(k) or b'').hexdigest()[:12] != h]
    tell(len(want) == 1207 and not wrong and set(want) == {r[0] for r in H.doc()['rows']}, 'exact: %d records letter for letter' % len(want), wrong[:6])
    for k in want:
        r = H.record(k)
        tell(r.startswith(b'{"$0x65121749":{"$data":"0x%s"}' % k.encode()) and b'%' not in r and b'\n' not in r and json.loads(r.replace(b'"$0x', b'"0x')) and DR.record(k) == r, 'exact: %s is a whole record' % k)
    return tell


def part_save(job):
    import test_any_wear as W
    where, seed = job
    rnd, tell, A = random.Random(seed), Tell(), W.T.App()
    b = W.save_of(*where) if isinstance(where, tuple) else Path(where).read_bytes()
    tag0 = '%s%02d' % where if isinstance(where, tuple) else 'real ' + '/'.join(Path(where).parts[-4:-2])
    was = W.rest(b)
    for n in (0, 1):
        tag, (k, other) = '%s %s' % (tag0, W.WHO[n]), rnd.sample(mine(n), 2)
        got, f = W.run(A, b, W.body(n, [(k, H.STATE)]))
        if not tell(f is None and got, tag + ' %s (%s): goes on' % (k, H.title(k)), f and (f.code, W.said(f))):
            continue
        tell(W.worn(got, n, k), tag + ' %s: on, read back' % k, W.W.read(got)[n]['all'])
        tell(H.record(k) in got, tag + ' %s: its record is in the save, letter for letter' % k)
        now = W.rest(got)
        tell(now == was, tag + ': everything else as it was', [x for x in was if was[x] != now[x]])
        tell(W.W.read(got)[1 - n]['all'] == W.W.read(b)[1 - n]['all'], tag + ': the other character as before')
        again, f = W.run(A, got, W.body(n, [(k, H.STATE)]))
        tell(again is None and f.code == 'no_change' or again == got, tag + ': once more changes nothing', f and (f.code, W.said(f)))
        two, f = W.run(A, got, W.body(n, [(other, H.STATE)], [k]))
        if tell(f is None and two, tag + ' %s: takes its place' % other, f and (f.code, W.said(f))):
            tell(W.worn(two, n, other) and not W.worn(two, n, k) and H.record(other) in two and W.rest(two) == was, tag + ' %s: on in its place' % other)
        less, f = W.run(A, got, W.body(n, [], [k]))
        if tell(f is None and less, tag + ' %s: off again' % k, f and (f.code, W.said(f))):
            tell(not W.worn(less, n, k) and W.rest(less) == was, tag + ' %s: off' % k)
    return tell


def part_gone(_=None):
    import others_data
    tell, was = Tell(), others_data.FOLDER
    with tempfile.TemporaryDirectory() as t:
        others_data.FOLDER = t
        C.reset()
        try:
            tell(H.doc() is None and H.lists() == {'format': 'none'} and not H.models() and not C.has('2b4381cb') and C.record('2b4381cb') is None and C.title('2b4381cb') == '' and C.lists()['chains'] == {'format': 'none'},
                 'gone: no files, no chains, no error')
        finally:
            others_data.FOLDER = was
            C.reset()
    tell(H.has('2b4381cb') and C.shape('2b4381cb') == 'necklacependant_mr1_010_regular_ws03_full', 'gone: here again')
    return tell


def main():
    parts = sys.argv[1:] or ['list', 'exact', 'gone', 'save']
    ok, bad = 0, []
    for p in parts:
        if p != 'save':
            t = globals()['part_' + p]()
            ok, bad = ok + t.ok, bad + t.bad
            print('%5.1f s  %s: %d ok, %d wrong' % (time.time() - T0, p, t.ok, len(t.bad)), flush=True)
            continue
        import test_any_wear as W
        jobs = [(x, 100 + i) for i, x in enumerate(W.SAVES)] + [(str(x), 200 + i) for i, x in enumerate(W.real_saves(12))]
        n = b = 0
        with ProcessPoolExecutor(6) as ex:
            for t in ex.map(part_save, jobs):
                n, b = n + t.ok, b + len(t.bad)
                bad += t.bad
        ok += n
        print('%5.1f s  save: %d saves, %d ok, %d wrong' % (time.time() - T0, len(jobs), n, b), flush=True)
    for x in bad[:25]:
        print('WRONG', x)
    print('chains: %d passed, %d failed, %.0f s' % (ok, len(bad), time.time() - T0))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
