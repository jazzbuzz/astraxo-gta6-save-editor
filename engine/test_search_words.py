# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
"""engine/search_words.py, the engine's twin of ui/search-words.js (AI Detection's list: npc_find.find). Astra XO by JazzBuzz, GPL-3.0.

2026-12-22: the words of a text, words for the same thing (read from the page's own tables), typing mistakes only when nothing fits,
the part search; then the real phrases (testdata/search/phrases.json) that are searched in AI Detection's list ('ai'), on the same
rows (testdata/search/corpus.json): every one the page's module finds in the first five, this one finds too. C: engine/same_names.py.
Run: python -B engine/test_search_words.py"""
import json
import re
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import search_words as SW  # noqa: E402

N, BAD = 0, []


def check(ok, what, more=''):
    global N
    N += 1
    if not ok:
        BAD.append(what)
        print('FAIL', what, more)


check(SW.norm("Dook's Cross-Patch JEANS 2x Style2 0xC3EEC7E4 Ñandú") == 'dook cross patch jeans 2 style 2 c3eec7e4 nandu', 'A1 norm', SW.norm("Dook's Cross-Patch JEANS 2x Style2 0xC3EEC7E4 Ñandú"))
T = SW._tables()
check(len(T['syn']) > 500 and 'earpods' in T['syn'] and 'the' in T['fill'] and T['names'].get('62660514'), 'A2 the page\'s tables are read (words for the same thing, filler words, players\' names)')
L = ['Clef Earbuds', 'Baseball Cap', 'Body Armor', 'Balaclava', 'Wetsuit', 'Crewneck T-Shirt', 'Copper Cuff', 'Police vest', 'Gloves']
top = lambda q: (SW.rank(L, q, name=lambda x: x) or [None])[0]
for q, want in (('earpods', 'Clef Earbuds'), ('hat', 'Baseball Cap'), ('plate carrier', 'Body Armor'), ('ski mask', 'Balaclava'), ('wet suit', 'Wetsuit'), ('tshirt', 'Crewneck T-Shirt'), ('cop', 'Police vest'), ('glvoes', 'Gloves')):
    check(top(q) == want, 'A3 "%s" finds %s first' % (q, want), top(q))
check('Copper Cuff' not in SW.rank(L, 'cop', name=lambda x: x), 'A4 "cop" is not "copper"')
check(SW.rank(L, 'zzzz no such name', name=lambda x: x) == [], 'A5 nothing fits: nothing')
check(SW.rank(['Kordell', 'Grant Street Guard'], 'kordell grant', name=lambda x: x) in (['Kordell', 'Grant Street Guard'], ['Grant Street Guard', 'Kordell']), 'A6 the part search: the items with the most words')

# B. the real phrases of the page's test that AI Detection searches, on the same rows
# (2026-12-23: test data, not in the public source; a copy without them says so and skips this part)
PHRASES = HERE.parent / 'testdata' / 'search' / 'phrases.json'
if PHRASES.exists():
    rows = [(r[0], r[1], r[3]) for r in json.loads(PHRASES.read_text(encoding='utf-8'))['PHRASES'] if r[2] == 'ai']
    check(len(rows) >= 30, 'B1 the AI Detection phrases are read from testdata/search/phrases.json (%d)' % len(rows))
else:
    rows = []
    print('part B: testdata/search/phrases.json is not here (a copy without test data): skipped')
C = json.loads((HERE.parent / 'testdata' / 'search' / 'corpus.json').read_text(encoding='utf-8')) if rows else None
miss, slow = [], 0
for q, who, want in rows:
    find = C['find']['lucia' if who == 'l' else 'jason']
    t0 = time.perf_counter()
    got = SW.rank(find, q, name=lambda r: r[1], text=lambda r: r[2], codes=lambda r: r[0])[:5]
    slow = max(slow, time.perf_counter() - t0)
    ok = any(r[0] in want[2:].split('|') for r in got) if want.startswith('p:') else any(re.search(want.strip('/'), r[1], re.I) for r in got)
    if not ok:
        miss.append(q)
check(not miss, 'B2 every AI Detection phrase finds the right person in the first five (%d)' % len(rows), miss)
check(slow < 0.1, 'B3 fast (%.0f ms at most, the first search reads the list once)' % (slow * 1000))
# C. engine/same_names.py: the same name and colour name, other code, told apart (no guess: the model's number, else the order)
import same_names as SN  # noqa: E402
T2 = [{'k': 'J:hatcapcasual_mr1_001', 'name': 'Baseball cap', 'ids': ['a1', 'a2', 'a3']}, {'k': 'J:hatcapcasual_mr1_006', 'name': 'Baseball cap', 'ids': ['b1']},
      {'k': 'J:i2a46224c', 'name': 'Police costume piece', 'ids': ['c1']}, {'k': 'J:i3223f0b7', 'name': 'Police costume piece', 'ids': ['c2']}]
L2 = {'a1': {'tone': 'Navy'}, 'a2': {'tone': 'Black'}, 'a3': {'tone': 'Black'}, 'b1': {'tone': 'Navy'}, 'c1': {'tone': None}, 'c2': {'tone': None}}
SN.tiles(T2, L2)
check([t['name'] for t in T2] == ['Baseball cap', 'Baseball cap', 'Police costume piece', 'Police costume piece'], 'C1 the names stay the pieces\' own', [t['name'] for t in T2])
check((L2['a1']['tone'], L2['b1']['tone'], L2['a2']['tone'], L2['a3']['tone'], L2['c1']['tone'], L2['c2']['tone']) == ('Navy, style 1', 'Navy, style 6', 'Black', 'Black 2', None, 'style 2'),
      'C2 the colour says which: the model\'s number, the second of one tile, a costume piece without a colour name', L2)
it = {'id': 'b2', 'colour': {'name': 'black'}, 'colours': [{'id': 'b1', 'name': 'black'}, {'id': 'b2', 'name': 'black'}, {'id': 'b3', 'name': 'brown'}]}
SN.colours(it)
check([c['name'] for c in it['colours']] == ['black 1', 'black 2', 'brown'] and it['colour']['name'] == 'black', 'C3 a pasted piece: its colours of one name numbered, its own colour word kept', it)
print(('FAIL' if BAD else 'PASS'), '%d checks, %d failed' % (N, len(BAD)))
sys.exit(1 if BAD else 0)
