# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these lines and every other credit in this file.
"""The Stats page (Trial): engine/stats_page.py, its hooks in app.py, and the page itself in node. No real save is needed:
tools/make_stats_demo.py makes a small one with invented numbers and the rows a real save has.

A  the list of what may be changed: real stat names, known units, nothing that belongs to another page.
B  what the page is given: every table, every row named, every number once, nothing locked.
C  Whiteshark's own cases: a score or time goes into the stats and onto the map, the medal stays; two numbers
   that disagree stay as they are until the user edits one; no map copy, or two of them: the map is left alone.
D  what goes along: totals, records, accuracy, series, fishing; never over a number the user set.
E  empty times filled with the examples, also for what the same Prepare completed.
F  refusals: nothing is ever half written.
G  exact writing: many edits at once read back one by one, every other row and section as it was, a damaged result is caught.
H  the hooks in app.py, and the words of every refusal.
I  the demo is up to date, and the page (ui/stats-page.js) works with it in ten languages (engine/test_stats_page.cjs).
J  on this PC's real saves, if there are any (copies in memory, nothing is written to disk).

    python -I -B -X utf8 engine/test_stats_page.py
"""
import collections
import glob
import json
import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'tools'))
sys.stdout.reconfigure(errors='replace')
import make_stats_demo as D  # noqa: E402
import money  # noqa: E402
import stats_page as S  # noqa: E402
from sgx import completiondata, gamelabels, savedit, statnames  # noqa: E402

ok = bad = 0
T, L, J = 'story000', 'charlucia', 'charjason'


def check(c, what, detail=''):
    global ok, bad
    if c:
        ok += 1
        print('PASS', what)
    else:
        bad += 1
        print('FAIL', what, detail)


def refused(fn):
    try:
        fn()
    except S.StatsError as e:
        return str(e)
    except Exception as e:
        return 'WRONG ' + repr(e)
    return None


rows = lambda b: S._load(b)[1]
val = lambda b, base, qual=0, owner=T: rows(b).value(S.one(base, qual, owner))
key = lambda base, qual=0, owner=T: S.key(S.one(base, qual, owner))


def edit(b, *items, raw=None, fill=None):
    """items: (stat, qualifier, owner, new value); 'from' as the page has it (raw)."""
    ch = {'set': [{'k': key(*x[:3]), 'from': val(raw or b, *x[:3]), 'to': x[3]} for x in items]}
    if fill is not None:
        ch['fill'] = fill
    return S.apply(b, ch, raw)


def table(b):
    st = rows(b)
    return {k: st.value(k) for k in st.at}


def moved(a, b):
    """{(stat, qualifier, owner) names or hashes: new value} of every row that differs."""
    x, y = table(a), table(b)
    assert set(x) == set(y)
    return {k: y[k] for k in x if x[k] != y[k]}


def mapped(b, k):
    s, _ = S._load(b)
    return [v for _, _, v in (S._map_ints(s) or {}).get(k, [])]


full = D.save()
page = S.read(full)

# ---------------------------------------------------------------- A
known = {S.fl.joaat(n) for n in statnames.BASE_NAMES} | {              # and the ones read in a save whose names statnames.py lacks
    0x583ca5b2, 0x87217f52, 0xecd8759c, 0x0b275ac6, 0x8c2fc9fc, 0x02076db6, 0xbaf4b822, 0xcc1794f6, 0xd5a6fb7a, 0x1558568c, 0x5e3a0c18, 0xab0e57f4,
    0x29dd3497, 0x2f267fd9, 0x846c4e99, 0x487f1411, 0x61dddef7, 0xf9493ff6, 0xfc9aa40d, 0x6d8621f6, 0xb081d810, 0xd7314e14, 0xa53d61fe, 0x4a9631c8,
    0xed878848, 0x39bd984e, 0x53f5b035, 0xdef0d42f}
named = [x[0] for x in S.BASE.values()]
check(all(S.h(n) in known for n in named) and len(named) == len(set(named)), 'A: every stat name is one the game uses, once', [n for n in named if S.h(n) not in known])
check(all(x[2].rstrip('?') in S.MOST and x[3] in ('', '+', '^') and x[1] for x in S.BASE.values()), 'A: every stat has a name, a unit with a limit and a known rule')
others = '''moneyownednow moneyownednowbank moneyownednowpocket moneyownednowsavings moneyownednowstash highestmedal completionstate points rank
    currentlevel numlevelups totalplayinggametimesec totalprogressmade propertiesowned studied kitscollected uniqueraceswon uniquestuntscompleted
    uniquecaught golfcoursescompleted timescheated autosaved manualsaved minorityreport lastdrivendate favoriteid numgoldmedals'''.split()
check(not [n for n in others if S.rule(S.h(n), 0, S.T)], "A: money, levels, play time, medals, completion counters, ids and the game's own notes are not offered")
check(all(S.rule(S.h('totalplayingtimems'), 0, o) is None for o in S.PEOPLE) and S.rule(*S.one('totalplayingtimems', 0, 'rodgers')), 'A: the time played is Playtime\'s; the time at a range is offered')
check(all(S.rule(*S.one('lifetimemoneyearned', q, L)) is None for q in S.FENCED) and S.rule(*S.one('lifetimemoneyearned', 'tasks', L)), "A: the fencing totals stay Completion's")
check('timescheated' not in S.BASES, 'A: nothing for the number of times cheated')
check([S.qual_name(S.h(n + '_spec')) for n in ('yakuruna_base', 'lasso_base', 'bombora_base', 'pmp700_base', 'riot_police', 'buffalo_base')] == ['Calder Yakuruna', "'90 Lasso", 'Bombora S23 CCS', 'PMP 700', 'Police Riot (police)', "'07 Buffalo"],
      'A: vehicles have their proper names', [S.qual_name(S.h(n + '_spec')) for n in ('yakuruna_base', 'lasso_base', 'bombora_base', 'pmp700_base')])
check(all(S.h(n) in S.QUALS for n in [x + '_spec' for x in S.CARS] + list(S.SECOND)), 'A: ... each for a vehicle or an animal the game has')
odd = [x for x in map(S.qual_name, S.QUALS) if x and re.search(r"one of these| or (venue|unique)|_|\?|  |^ | $|^(?!eCola)[a-z]", x)]
check(not odd, 'A: no name holds a note, a file name or a loose space', odd[:9])
robbed = {n: S.qual_name(S.h(n)) for n in S.QUALS.values() if n.endswith('robberylocations')}
check(len(robbed) == 17 and len(set(robbed.values())) == 17 and all(re.fullmatch(r'ATMs|Ammu-Nation|[A-Z][A-Za-z ]+s', x) for x in robbed.values())
      and robbed['shorefrontbankrobberylocations'] == 'ShoreFront banks', 'A: the places you rob have names of their own', robbed)
check(S.label(S.one('gympersonalbest', 'bike', L)).endswith(': Exercise bike') and S.label(S.one('distdriving', 'bike')).endswith(': Motorcycle'), "A: the gym's bike is no motorcycle")
check(S.rule(*S.one('destroyed', 'destructiblepinkflamingos')) is None and S.rule(*S.one('destroyed', 'cctv')), "A: the flamingos count for Completion and are not offered")
check([S.qual_name(S.h(n)) for n in ('ammo_launched_rpg', 'ammo_smg', 'ammo_mg', 'cctv', 'level1', 'level6', 'locationshole0', 'locationshole17', 'region_belville', 'cardio')]
      == ['Launched RPG ammo', 'SMG ammo', 'MG ammo', 'CCTV', '1 star', '6 stars', 'Hole 1', 'Hole 18', 'Belville', 'Cardio'], 'A: ammo, stars, holes, areas and plain words')
check(S.rule(*S.one('bestscore', 'beginner', 'griffinhookrange'))[0] == 'ms' and S.rule(*S.one('bestscore', 'beginner', 'rodgersalienrange'))[0] == 'pts',
      'A: seven ranges are timed, the others count points')

# ---------------------------------------------------------------- B
want = {'times': {'trials': 13, 'drones': 14, 'tries': 14, 'missions': 134}, 'ranges': {'ranges': 42, 'venues': 2}, 'races': {'races': 47},
        'stunts': {'records': 10, 'stuntjumps': 130, 'basejumps': 25, 'underthebridge': 202, 'knifeflights': 40, 'stunttotals': 5},
        'sports': {'gymbest': 18, 'gymtime': 20, 'minigolf': 25, 'golf': 21, 'pool': 5, 'poolwins': 7, 'basketball': 5, 'buck': 11, 'survivor': 5, 'jackers': 5, 'tenebrae': 1}}
got = {g['id']: {t['id']: len(t['rows']) for t in g['tables']} for g in page['groups']}
check([g['id'] for g in page['groups']] == ['times', 'ranges', 'races', 'stunts', 'sports', 'nature', 'driving', 'combat', 'wanted', 'money', 'life'],
      'B: eleven groups, in order', list(got))
check(all(got[g] == want[g] for g in want), 'B: every race, range, drone place, mission and stunt has its row', {g: got.get(g) for g in want if got.get(g) != want[g]})
cells = [c for g in page['groups'] for t in g['tables'] for r in t['rows'] for c in r['c']]
used = [c for c in cells if c is not None]
double = {page['f'][c][0] for c in used if used.count(c) > 1} if len(used) != len(set(used)) else set()
check(set(used) == set(range(len(page['f']))) and len({x[0] for x in page['f']}) == len(page['f']) and double == {key('kills', 'animal')},
      'B: every number of the page is on it once (only the animals killed stand in Combat and with the animals)', (len(used), len(page['f']), double))
check(all(len(r['c']) == len(t['cols']) and any(c is not None for c in r['c']) and ('n' in r or 'id' in r) for g in page['groups'] for t in g['tables'] for r in t['rows']),
      'B: every row has a name and as many cells as its table has columns')
st = rows(full)
check(all(st.number(S.unkey(x[0])) and st.rule(S.unkey(x[0])) and x[1] == st.value(S.unkey(x[0])) for x in page['f']), 'B: each number is the one in the save, and may be changed')
names = [S.label(S.unkey(x[0])) for x in page['f']]
check(all((x[2].rstrip('?') in ('n', 'pts', 'ms', 's', 'money')) == (st.type(S.unkey(x[0])) != 'float') for x in page['f']), 'B: the unit says which numbers are whole ones')
check(all(names), 'B: every number has an English name for the log', [x[0] for x, n in zip(page['f'], names) if not n][:5])
row = {(t['id'], r.get('n') or r['id'], r.get('no'), r.get('d')): dict(zip([c if isinstance(c, str) else c['n'] for c in t['cols']], r['c']))
       for g in page['groups'] for t in g['tables'] for r in t['rows']}
cell = lambda t, n, c, no=None, d=None: page['f'][row[t, n, no, d][c]]
check(cell('ranges', 'Hook Range', 'best', d='beginner')[2] == 'ms' and cell('ranges', 'Zombie Range', 'best', d='master')[2] == 'pts', 'B: a timed range shows a time, a scored one points')
check(len({(r.get('s'), r.get('n') or r['id'], r.get('no'), r.get('d')) for g in page['groups'] for t in g['tables'] if t['id'] == 'missions' for r in t['rows']}) == 134,
      'B: missions with the same name get a number')
crew = [k[2] for k in st.at if k[:2] == S.one('bestcompletiontime')[:2] and S.owner_name(k[2])]
busy_ = S.read(D.save(change={(n, 0, o): 1 for o in crew[:3] for n in ('timescompleted', 'attempts')}))
check(len(crew) == 134 and [len(t['rows']) for g in busy_['groups'] for t in g['tables'] if t['id'] == 'missions'] == [134], 'B: a mission stands there once, however many other stats it has')
alike = [(t['id'], x) for g in page['groups'] for t in g['tables'] for x, n in collections.Counter((r.get('n') or r['id'], r.get('s'), r.get('no'), r.get('d')) for r in t['rows']).items() if n > 1]
check(not alike, 'B: no list has the same name twice', alike)
mt = S.key(S.one('bestcompletiontime', 0, 0x0badcafe))
check(mt not in {x[0] for x in page['f']} and refused(lambda: S.apply(full, {'set': [{'k': mt, 'from': st.value(S.unkey(mt)), 'to': 5}]})) == 'not_offered', 'B: a mission nobody has named is neither shown nor written')
drawn = [i for i, x in enumerate(page['f']) if S.unkey(x[0])[0] == S.h('photographed')]
check(len(drawn) == 1, 'B: rows the game never counts are left out (photos of one animal)', len(drawn))
check(('steal', 'copveh', None, None) in row and row['steal', 'copveh', None, None]['l'] is None, "B: Lucia's and Jason's cells the game leaves at 0 are left out")
labels = {k for k in gamelabels.GAME_LABELS if S.rule(*k)}
away = {k for k in labels if k in st.at} - {S.unkey(x[0]) for x in page['f']}
check(not [k for k in away if S.QUALS.get(k[1]) != 'conveniencestorerobberylocations'], "B: every number of the game's own stats screens that may be changed is on the page",
      [S.label(k) for k in away][:8])
all_found, i, astray = [], 0, []
while True:
    f = S.find(full, '', i)
    all_found += f['rows']
    for r in f['rows']:                                               # each cell of a row: this very stat, of the one its column is for
        of = [None if c is None else S.unkey(f['f'][c][0]) for c in r['c']]
        if not all(k is None or S.label(k) == r['n'] and k[2] == (S.COLUMNS[n] if k[2] in S.PEOPLE else k[2]) and (k[2] in S.PEOPLE or n == 2) for n, k in enumerate(of)) or len({k[:2] for k in of if k}) != 1:
            astray.append((r, of))
    i += S.PAGE
    if i >= f['total']:
        break
ks = [x[0] for j in range(0, f['total'], S.PAGE) for x in S.find(full, '', j)['f']]
check(not astray and any(sum(c is not None for c in r['c']) > 1 for r in all_found), 'B: ... and each of its numbers is the right one of Lucia, Jason and the Total', astray[:3])
check(all(refused(lambda: S.find(full, *x)) == 'bad_request' for x in ((5,), (None,), ('x' * 81,), ('', -1), ('', '0'), ('', True))) and S.find(full, 'x' * 80)['total'] == 0, 'B: a search that is none is refused')
check(len({r['n'] for r in all_found}) == len(all_found), 'B: nor do the names of the other stats have doubles')
check(len(all_found) == f['total'] == page['others'] and len(ks) == len(set(ks)) and not set(ks) & {x[0] for x in page['f']}, 'B: the search has every other stat, once, and none that the page shows')
f = S.find(full, 'convenience CASH')
check([r['n'] for r in f['rows']] == ['Cash stolen: Convenience stores'] and f['rows'][0]['c'][:2] == [None, None] and f['f'][f['rows'][0]['c'][2]][1] == 61204, 'B: the search finds by any words, in any order', f['rows'])
check(S.read(full) == page, 'B: a second read gives the same')

# ---------------------------------------------------------------- C
WANING, GELL, DIRT = (next(x for x in D.sd.TRIALS if x[1] == n) for n in ('Waning Sands MX', 'Gellhorn Raceway', 'Mud Club Dirt Track'))
b = D.save(change={('bestscore', WANING[0], T): 900, ('besttime', GELL[0], T): 40000, ('highestmedal', WANING[0], T): 4})
out, log = edit(b, ('bestscore', WANING[0], T, 3935))
check(val(out, 'bestscore', WANING[0]) == 3935 and mapped(out, WANING[4]) == [3935] and val(out, 'highestmedal', WANING[0]) == 4 and len(moved(b, out)) == 1,
      'C: Waning Sands 900 -> 3935 in the stats and on the map, the medal as it was', log)
check([x['how'] for x in log] == ['set', 'map'] and log[0]['from'] == '900' and log[0]['to'] == '3,935', 'C: the log says both', log)
out, log = edit(b, ('besttime', GELL[0], T, 38001))
check(val(out, 'besttime', GELL[0]) == 38001 and mapped(out, GELL[4]) == [38001] and log[0]['to'] == '0:38.001', 'C: Gellhorn Raceway 40000 -> 38001 ms in both places', log)
check([(x['from'], x['to']) for x in log] == [('0:40.000', '0:38.001')] * 2 and log[1]['label'] == log[0]['label'] + ' (on the map)', 'C: ... and the log says so for both', log)
i = next(n for n, x in enumerate(page['f']) if x[0] == key('besttime', DIRT[0]))
check(page['f'][i][1] != 150000 and page['f'][i][3]['map'] == 150000, 'C: the page shows both numbers of a race whose map says something else')
check(S.apply(full, {'set': []}) == (full, []), 'C: opening the page and changing nothing writes nothing (the two numbers stay as they are)')
v = val(full, 'besttime', DIRT[0])
out, log = S.apply(full, {'set': [{'k': key('besttime', DIRT[0]), 'from': v, 'to': v}]})
check(mapped(out, DIRT[4]) == [v] and not moved(full, out) and [x['how'] for x in log] == ['map'], 'C: "put this on the map too": the map gets the number, the stats stay')
for what, script, shown in (('no map copy', [(1, 2)], None), ('two map copies', [(WANING[4], 900), (WANING[4], 900)], None), ('one map copy', [(WANING[4], 7)], 7)):
    b2 = D.save(change={('bestscore', WANING[0], T): 900}, script=script)
    r = S.read(b2)
    f = next(x for x in r['f'] if x[0] == key('bestscore', WANING[0]))
    out, log = edit(b2, ('bestscore', WANING[0], T, 1000))
    check(f[3]['map'] == shown and mapped(out, WANING[4]) == ([1000] if shown else [x[1] for x in script if x[0] == WANING[4]]) and val(out, 'bestscore', WANING[0]) == 1000,
          'C: %s: %s' % (what, 'both change' if shown else 'only the stats change'), (f, log))

# ---------------------------------------------------------------- D
def along(what, b, items, expect):
    out, log = edit(b, *items)
    got = moved(b, out)
    want = {S.one(*x[:3]): x[3] for x in items if x[3] != val(b, *x[:3])}              # (the number it already has: not a change)
    want.update({S.one(*k): v for k, v in expect.items()})
    check(set(got) == set(want) and all(savedit._same(rows(b).type(k), got[k], want[k]) for k in want), 'D: ' + what,
          ({S.label(k) or S.key(k): v for k, v in got.items()}, {S.label(k) or S.key(k): v for k, v in want.items()}))
    check({x['how'] for x in log} <= {'set', 'along', 'map'} and sum(x['how'] == 'along' for x in log) == len(expect), 'D: ... and the log says what went along', log)


a = lambda *k: val(full, *k)
along("Lucia's explosion kills: the Total goes along", full, [('kills', 'explosion', L, a('kills', 'explosion', L) + 100)], {('kills', 'explosion', T): a('kills', 'explosion') + 100})
along('a longer kill of Jason: the Total is the farther of the two', full, [('furthestkill', 0, J, 900.5)], {('furthestkill', 0, T): 900.5})
along('Total set by hand together with Lucia: nobody overrules it', full, [('kills', 'fire', L, 1), ('kills', 'fire', T, 5)], {})
along('Total set to the number it has: it stays there, whatever Lucia does', full, [('kills', 'fire', L, 1), ('kills', 'fire', T, a('kills', 'fire'))], {})
along('hits of a range: its accuracy', full, [('hits', 'beginner', 'griffin3pointrange', 5)],
      {('accuracy', 'beginner', 'griffin3pointrange'): S.fl.pct32(5, a('shots', 'beginner', 'griffin3pointrange'))})
n = a('shots', 'master', 'rodgersmarketrange')
along("shots of a range: its accuracy and the venue's shots", full, [('shots', 'master', 'rodgersmarketrange', n + 40), ('hits', 'master', 'rodgersmarketrange', 30)],
      {('accuracy', 'master', 'rodgersmarketrange'): S.fl.pct32(30, n + 40), ('shots', 0, 'rodgers'): a('shots', 0, 'rodgers') + 40})
o = D.sd.DRONES[0][0]
along("the best drone route is the place's best", full, [('besttime', 'routeb', o, 30000)], {('besttime', 0, o): 30000})
jump = S.JUMPS[4]
along('a longer jump is the new record, a higher one too', full, [('farthestdist', jump, T, 512.25), ('mostheightgained', jump, T, 77.5)],
      {('farthestdist', 'stuntjumps', T): 512.25, ('mostheightgained', 'stuntjumps', T): 77.5})
race = D.sd.RACES[0]
grp = next(g for s, g, _ in S.SERIES if s == race[1])
along('a race won: its series', full, [('raceswon', race[0], T, a('raceswon', race[0]) + 3)], {('raceswon', grp, T): a('raceswon', grp) + 3})
along('stunts tried: all stunts together, by the difference', full, [('stuntsattempted', 'knifeflights', T, a('stuntsattempted', 'knifeflights') + 6)],
      {('stuntsattempted', 'totalstunts', T): a('stuntsattempted', 'totalstunts') + 6})
along("wanted: a star level is part of all of them, Lucia's and the Total", full, [('reachedwantedlevel', 'level2', L, a('reachedwantedlevel', 'level2', L) + 9)],
      {('reachedwantedlevel', 'level2', T): a('reachedwantedlevel', 'level2') + 9, ('reachedwantedlevel', 'any', L): a('reachedwantedlevel', 'any', L) + 9,
       ('reachedwantedlevel', 'any', T): a('reachedwantedlevel', 'any') + 9})
along("money from tasks: her total and the game's", full, [('lifetimemoneyearned', 'tasks', L, a('lifetimemoneyearned', 'tasks', L) + 1000)],
      {('lifetimemoneyearned', 'tasks', T): a('lifetimemoneyearned', 'tasks') + 1000, ('lifetimemoneyearned', 0, L): a('lifetimemoneyearned', 0, L) + 1000,
       ('lifetimemoneyearned', 0, T): a('lifetimemoneyearned') + 1000})
along('meditations: hers count in the Total, which has those done together too', full, [('totalmeditations', 0, L, 8)], {('totalmeditations', 0, T): a('totalmeditations') + 3})
along('time on one machine: all exercise', full, [('totaltime', 'squat', J, a('totaltime', 'squat', J) + 60000)],
      {('totaltime', 'squat', T): a('totaltime', 'squat') + 60000, ('totaltime', 'exercising', T): a('totaltime', 'exercising') + 60000})
gun = next(q for q in statnames.QUALIFIER_NAMES if q.startswith('weaponspec_') and a('hitspeds', q))
along("a weapon's hits: its accuracy", full, [('hitspeds', gun, T, 3)], {('accuracy', gun, T): S.fl.pct32(3, a('shots', gun))})
fish = [q for q in statnames.QUALIFIER_NAMES if a('biggestcaught', q) == 0 and a('totalcaught', q) == 0]
along('a heavier fish of a new kind: the record, which fish it is, the count and the species', full, [('biggestcaught', fish[0], T, 410.5), ('totalcaught', fish[0], T, 2)],
      {('biggestcaught', 'fish', T): 410.5, ('biggestcaughtid', 'fish', T): S.h(fish[0]), ('totalcaught', 'fish', T): a('totalcaught', 'fish') + 2,
       ('uniquecaught', 'fish', T): a('uniquecaught', 'fish') + 1})
names = {x['label'] for x in edit(full, ('biggestcaught', fish[0], T, 410.5), ('totalcaught', fish[0], T, 2))[1]}
check({'Heaviest fish: which one', 'Species caught'} <= {x.split(' (')[0] for x in names}, 'D: ... the log has words for the two the page has no row for', names)
heavy = max((q for q in statnames.QUALIFIER_NAMES if a('biggestcaught', q) and q != 'fish'), key=lambda q: a('biggestcaught', q))
next_ = max((q for q in statnames.QUALIFIER_NAMES if a('biggestcaught', q) and q not in ('fish', heavy)), key=lambda q: a('biggestcaught', q))
along('the heaviest fish made lighter: the next one has the record', full, [('biggestcaught', heavy, T, .5)],
      {('biggestcaught', 'fish', T): a('biggestcaught', next_), ('biggestcaughtid', 'fish', T): S.h(next_)})
bare = D.save(change={('biggestcaughtid', 'fish', T): 0})
along('... no fish noted yet: the new one is', bare, [('biggestcaught', fish[0], T, 410.5)], {('biggestcaught', 'fish', T): 410.5, ('biggestcaughtid', 'fish', T): S.h(fish[0])})
other = D.save(change={('biggestcaughtid', 'fish', T): 77})
along('... another one than the heaviest is noted: that stays', other, [('biggestcaught', fish[0], T, 410.5)], {('biggestcaught', 'fish', T): 410.5})
along('... a save that does not note it', D.save(change={('biggestcaughtid', 'fish', T): None}), [('biggestcaught', fish[0], T, 410.5)], {('biggestcaught', 'fish', T): 410.5})
low_ = D.save(change={('stuntsattempted', 'totalstunts', T): 2, ('stuntsattempted', 'knifeflights', T): 10})
along('a sum never goes below 0', low_, [('stuntsattempted', 'knifeflights', T, 0)], {('stuntsattempted', 'totalstunts', T): 0})
nameless = D.save(change={('totaltime', 0x08c198c4, T): 5000, ('totaltime', 'exercising', T): a('totaltime', 'exercising') + 5000 - a('totaltime', 0x08c198c4)})
along('all exercise holds one machine more than the page has names for', nameless, [('totaltime', 'squat', J, a('totaltime', 'squat', J) + 60000)],
      {('totaltime', 'squat', T): a('totaltime', 'squat') + 60000, ('totaltime', 'exercising', T): val(nameless, 'totaltime', 'exercising') + 60000})
odd = D.save(change={('kills', 'explosion', T): 12345})
along('a Total that is not the sum now is left alone', odd, [('kills', 'explosion', L, 7)], {})
along('weapon accuracy of the two has no known rule: nothing goes along', full, [('weaponaccuracy', 0, L, 60.0)], {})

# ---------------------------------------------------------------- E
gaps = [x for x in page['f'] if len(x) > 3 and x[3].get('g')]
check(gaps and all(x[1] == 0 and x[3]['e'] for x in gaps), 'E: an empty time or score has an example', len(gaps))
check(all(x[3]['e'] <= x[3].get('x', S.MOST[x[2].rstrip('?')]) for x in page['f'] if len(x) > 3 and 'e' in x[3]), 'E: every example is within what may be set')
none = {S.unkey(x[0]) for x in gaps}
check(S.one('besttime', D.sd.TRIALS[2][0]) in none and S.one('besttime', D.sd.TRIALS[4][0]) not in none, 'E: a gold without a time is empty; a race not tried is not')
RUN = ('accuracy', 'bestscore', 'bullseyes', 'hits', 'recentscore', 'shots')
_, range_, tier_ = next(iter(D.a2._courses()))


def empties(**x):
    """Which numbers of one range count as empty when all of them are 0 but these."""
    c = rows(D.save(change={**{(n, tier_, range_): 0 for n in RUN + ('highestmedal', 'timescompleted')}, **{(n, tier_, range_): v for n, v in x.items()}})).cat['gap']
    return tuple(n for n in RUN if S.one(n, tier_, range_) in c)


check(empties(highestmedal=3) == empties(timescompleted=2) == RUN and empties(highestmedal=3, accuracy=50.0) == RUN[1:], 'E: a range with a medal, or finished once, and no numbers is empty: all six')
check(empties() == empties(highestmedal=3, hits=5) == empties(highestmedal=3, shots=9) == empties(timescompleted=1, bestscore=1) == (), 'E: ... one never tried is not, nor one that has a score, a hit or a shot')
leap = D.sd.BASE_JUMPS[0][0]
timed = lambda **x: S.one('activity_distance_in', leap) in rows(D.save(change={(n, leap, T): v for n, v in x.items()})).cat['gap']
check(timed(completionstate=1, numtimescompleted=3, activity_distance_in=0) and timed(completionstate=1, numtimescompleted=3, farthestdist=20.0, activity_distance_in=0) and not timed(completionstate=0, activity_distance_in=0) and not timed(completionstate=1, activity_distance_in=9000),
      'E: a base jump done without a time is empty, however often it was done')
out, log = S.apply(full, {'fill': True})
after = S.read(out)
check(not [x for x in after['f'] if len(x) > 3 and x[3].get('g')] and {x['how'] for x in log} == {'example', 'along', 'map'}, 'E: fill: every empty run gets its example, nothing is left empty')
st2 = rows(out)
check(all(savedit._same(st2.type(k), st2.value(k), st.cat['ex'][k]) for k in none), 'E: exactly the examples, the same in every save')
check(not {k for k in moved(full, out) if S.h('highestmedal') == k[0] or S.h('completionstate') == k[0]}, 'E: no medal and no finished stunt is touched')
check(S.apply(out, {'fill': True}) == (out, []), 'E: a second time changes nothing')
for k, _, kind, ex, m in D.sd.TRIALS:
    if S.one('besttime' if kind == 'time' else 'bestscore', k) in none and mapped(out, m) != [ex]:
        check(False, 'E: the map gets the example too', k)
runs = {(q, o) for v, o, q in D.a2._courses()}
check(all(savedit._same('float', val(out, 'accuracy', q, o), S.fl.pct32(val(out, 'hits', q, o), val(out, 'shots', q, o))) for q, o in runs), 'E: the filled ranges: accuracy = hits / shots')
# what the same Prepare completed: raw is the save the page read, b has the gold already
TRY = D.sd.TRIALS[4]
gold = D.save(change={('highestmedal', TRY[0], T): 4})
out, log = edit(gold, ('kills', 'fire', L, 3), raw=full, fill=True)
check(val(out, 'besttime', TRY[0]) == TRY[3] and mapped(out, TRY[4]) == [TRY[3]] and val(out, 'kills', 'fire', L) == 3, 'E: fill with a gold given in the same go: that race gets its time')
check({x['k'] for x in log if x['how'] == 'example'} == {S.key(S.one('besttime', TRY[0]))}, 'E: ... and only that one: what was empty before stays empty', len(log))
check(S.apply(full, {'fill': True}, full) == (full, []), 'E: nothing completed in this go: fill makes nothing up')
out, _ = edit(gold, ('kills', 'fire', L, 3), raw=full)
check(val(out, 'besttime', TRY[0]) == 0, 'E: without fill nothing is made up')
hand, _ = S.apply(gold, {'fill': True}, full, [key('besttime', TRY[0])])
check(hand == gold, 'E: a time you set to 0 by hand earlier in the same Prepare stays 0')
hand, _ = S.apply(gold, {'fill': True}, full, [key('kills', 'fire', L), '00000001.00000002.00000003'])
check(val(hand, 'besttime', TRY[0]) == TRY[3], 'E: ... and others set by hand, or a row the save lacks, do not stop it')
hand, _ = S.apply(full, {'set': [{'k': key('kills', 'fire', L), 'from': a('kills', 'fire', L), 'to': 1}]}, full, [key('kills', 'fire')])
check(val(hand, 'kills', 'fire') == a('kills', 'fire') and val(hand, 'kills', 'fire', L) == 1, 'E: a Total set by hand earlier in the same Prepare does not go along')
hows = [x['how'] for x in edit(full, ('kills', 'fire', L, 7), ('bestscore', WANING[0], T, 1234), fill=True)[1]]
check(list(dict.fromkeys(hows)) == ['set', 'example', 'map', 'along'] and hows == sorted(hows, key=['set', 'example', 'map', 'along'].index), 'E: the log: yours first, then the examples, the map and what went along', hows[:9])
own, _ = edit(full, ('besttime', D.sd.TRIALS[2][0], T, 31234), fill=True)
check(val(own, 'besttime', D.sd.TRIALS[2][0]) == 31234, "E: a time you typed is kept, fill does not overwrite it")

# ---------------------------------------------------------------- F
k = key('kills', 'fire', L)
v = val(full, 'kills', 'fire', L)
one = lambda **x: {'set': [dict({'k': k, 'from': v, 'to': v + 1}, **x)]}
dist = key('farthestdist', jump)
for what, choice, code in (
        ('no choice', None, 'bad_request'), ('an empty choice', {}, 'bad_request'), ('a part it does not know', {'sets': []}, 'bad_request'), ('fill that is not yes or no', {'fill': 1}, 'bad_request'),
        ('a key that is not one', one(k='kills'), 'bad_request'), ('something extra in an edit', one(note=1), 'bad_request'),
        ('the same stat twice', {'set': one()['set'] * 2}, 'bad_request'),
        ('an old number that is not right', one(**{'from': v + 5}), 'stale_item'), ('a stat this save does not have', one(k=key('kills', 'fire', 'griffin')), 'stale_item'),
        ('a word', one(to='12'), 'bad_value'), ('yes', one(to=True), 'bad_value'), ('half a kill', one(to=2.5), 'bad_value'), ('nothing', one(to=None), 'bad_value'),
        ('less than nothing', one(to=-1), 'out_of_range'), ('too much', one(to=10 ** 9), 'out_of_range'), ('not a number', one(to=float('nan')), 'bad_value'),
        ('no end', {'set': [{'k': dist, 'from': val(full, 'farthestdist', jump), 'to': float('inf')}]}, 'out_of_range'),
        ('the cash in the pocket', one(k=key('moneyownednowpocket', 0, L), **{'from': 15000, 'to': 1}), 'not_offered'),
        ('a medal', one(k=key('highestmedal', TRY[0]), **{'from': 0, 'to': 4}), 'not_offered'), ('a yes/no row', one(k=key('completed', 'story'), **{'from': 1, 'to': 0}), 'not_offered'),
        ('the time played', one(k=key('totalplayingtimems', 0, L), **{'from': 201000000, 'to': 1}), 'not_offered'),
        ('money from fencing', one(k=key('lifetimemoneyearned', 'soldcash', L), **{'from': 51000, 'to': 1}), 'not_offered'),
        ('more than 100 %', {'set': [{'k': key('accuracy', 'beginner', 'griffin3pointrange'), 'from': val(full, 'accuracy', 'beginner', 'griffin3pointrange'), 'to': 101.0}]}, 'out_of_range'),
        ('300 flips', {'set': [{'k': key('mostflips', jump), 'from': val(full, 'mostflips', jump), 'to': 300}]}, 'out_of_range')):
    e = refused(lambda: S.apply(full, choice))
    check(e == code, 'F: %s: refused (%s)' % (what, code), e)
e = refused(lambda: S.apply(full, {'set': one()['set'] + [{'k': dist, 'from': 1e9, 'to': 1.0}]}))
check(e == 'stale_item', 'F: one wrong edit among good ones: nothing is written', e)
top = S.MOST['n']
check(val(edit(full, ('kills', 'fire', L, top))[0], 'kills', 'fire', L) == top and refused(lambda: S.apply(full, one(to=top + 1))) == 'out_of_range', 'F: the most a stat may have is allowed, one more is not')
above = D.save(change={('kills', 'fire', L): top + 5})
check(val(edit(above, ('kills', 'fire', L, top))[0], 'kills', 'fire', L) == top and edit(above, ('kills', 'fire', L, top + 5), ('kills', 'explosion', L, 3))[1]
      and refused(lambda: edit(above, ('kills', 'fire', L, top + 4))) == 'out_of_range', 'F: a stat that is above the limit already may stay or come down to it')
two_ = {'set': one()['set'] + [{'k': dist, 'from': val(full, 'farthestdist', jump), 'to': 1.0}]}
most = S.SET_MAX
try:
    S.SET_MAX = 2
    check(len(S.apply(full, two_)[1]) >= 2, 'F: as many edits as allowed')
    S.SET_MAX = 1
    check(refused(lambda: S.apply(full, two_)) == 'bad_request', 'F: more edits than allowed: refused')
finally:
    S.SET_MAX = most
check(most >= len(page['f']) + len(S._others(st)), 'F: every number of a full save can be changed at once', most)
check(refused(lambda: S.apply(full, {'set': {'k': k}})) == 'bad_request', 'F: edits that are not a list: refused')
for what, base_, q_, bad_ in (('below 0', 'kills', 'fire', -1), ('larger than the page can hold exactly', 'lifetimemoneyearned', 'tasks', 2 ** 53 + 1)):
    odd_ = D.save(change={(base_, q_, L): bad_})
    check(key(base_, q_, L) not in {x[0] for x in S.read(odd_)['f']} and refused(lambda: edit(odd_, (base_, q_, L, 5))) == 'not_offered', 'F: a number %s: neither shown nor written' % what)
cut = lambda change: money._rebuild(*[(lambda e, s, g, h_, t: (h_, e, change(e, s), g, t))(*money._load(full))][0])
for what, change in (('without the stats', lambda e, s: (e[0].__setitem__(0, 0x1234abcd), s)[1]), ('whose stats are laid out in another way', lambda e, s: [b'{"a":{}}', s[1]]),
                     ('whose stats have no columns', lambda e, s: [s[0].replace(savedit.K_VAL.encode(), b'$0x00000001'), s[1]])):
    odd_ = cut(change)
    check(refused(lambda: S.read(odd_)) == refused(lambda: S.apply(odd_, one())) == 'layout_changed', 'F: a save %s: refused' % what, (refused(lambda: S.read(odd_)), refused(lambda: S.apply(odd_, one()))))
gone = D.save(change={('kills', 'fire', L): None})
check(refused(lambda: S.apply(gone, one(), full)) == refused(lambda: S.apply(full, one(), gone)) == 'stale_item', 'F: a stat that is not in both the save and the one the page read: refused')
for what, junk in (('not a save', b'hello'), ('a save cut short', full[:-4000]), ('nothing', b''), ('the start of a save', full[:20]), ('a save without sections', b'JSAV' + bytes(60)),
                   ('a save whose table is noise', b'JSAV' + b'\x01' * 90)):
    check(refused(lambda: S.read(junk)) == 'layout_changed' and refused(lambda: S.apply(junk, one())) == 'layout_changed', 'F: %s: refused' % what)
txt = S.fl.Save(full).text(S.STATS)
twice = json.loads(txt)
G = twice[savedit.STAT_PATH[0]][savedit.STAT_PATH[1]]['$0x085ee24c']
at = rows(full).at[S.one('kills', 'fire', L)][1]
for c in (savedit.K_BASE, savedit.K_QUAL, savedit.K_OWNER, savedit.K_VAL):
    G[c]['$data'].append(G[c]['$data'][at])
s2 = S.fl.Save(full)
s2.set_text(S.STATS, json.dumps(twice, separators=(',', ':')).encode())
two = s2.build()
check(k not in {x[0] for x in S.read(two)['f']} and refused(lambda: S.apply(two, one())) == 'not_offered', 'F: a row the save holds twice is neither shown nor written')

# ---------------------------------------------------------------- G
dice, pick = D.Dice(77), []
for x in page['f'][::7]:
    k3 = S.unkey(x[0])
    top = min(x[3].get('x', S.MOST[x[2].rstrip('?')]) if len(x) > 3 else S.MOST[x[2].rstrip('?')], 2e9)
    new = dice(0, int(top)) if st.type(k3) != 'float' else S.fl.f32(dice(0.0, float(top)))
    if not savedit._same(st.type(k3), new, x[1]):
        pick.append((k3, x[1], new))
out, log = S.apply(full, {'set': [{'k': S.key(k3), 'from': a_, 'to': b_} for k3, a_, b_ in pick]})
st2 = rows(out)
check(len(pick) > 900 and all(savedit._same(st2.type(k3), st2.value(k3), b_) for k3, _, b_ in pick), 'G: %d edits at once, each read back as set' % len(pick))
extra = set(moved(full, out)) - {k3 for k3, _, _ in pick}
check(extra == {S.unkey(x['k']) for x in log if x['how'] == 'along'}, 'G: nothing else moved but what the log names', len(extra))
s0, s1 = S.fl.Save(full), S.fl.Save(out)
check([e[:3] for e in s0.ents] == [e[:3] for e in s1.ents] and len(out) % 16 == 0 and money._load(out)[4] == money.TAIL, 'G: the same sections in the same order, the file ended as the game ends it')
out, _ = edit(full, ('kills', 'fire', L, v + 1))
a0, a1 = S.fl.Save(full), S.fl.Save(out)
check(a0.text(S.MAP) == a1.text(S.MAP) and sum(1 for p, q in zip(a0.text(S.STATS).split(b','), a1.text(S.STATS).split(b',')) if p != q) == 2, 'G: one edit changes its own number and its Total, not a byte more')
check(edit(full, ('farthestdist', jump, T, 123.456789))[1][0]['to'] == '123.46 m' and savedit._same('float', val(edit(full, ('farthestdist', jump, T, 123.456789))[0], 'farthestdist', jump), 123.456789),
      'G: a number with decimals is kept')
real = savedit._fmt
try:
    savedit._fmt = lambda t, x: real(t, x + 1 if t == 'int32' else x)
    e = refused(lambda: edit(full, ('kills', 'fire', L, v + 1)))
finally:
    savedit._fmt = real
check(e == 'verify_failed', 'G: a number written wrong is caught when the save is read back', e)
span = savedit._val_span
try:
    def off(txt, group, count):                                       # (one row to the side)
        s, e = span(txt, group, count)
        return txt.index(b',', s) + 1, e
    savedit._val_span = off
    e = refused(lambda: edit(full, ('kills', 'fire', L, v + 1)))
finally:
    savedit._val_span = span
check(e == 'verify_failed', 'G: a wrong place is caught before anything is written', e)
build = money._rebuild
try:
    money._rebuild = lambda *x: 1 // 0
    e = refused(lambda: edit(full, ('kills', 'fire', L, v + 1)))
finally:
    money._rebuild = build
check(e == 'verify_failed', 'G: anything unforeseen while writing: refused, nothing is written', e)
look = money.scan
try:
    money.scan = lambda x: {'items': [{'kind': 'cash', 'value': 5}, {'kind': 'ammo', 'value': 1}, {'kind': 'bank', 'value': 7}, {'kind': 'other', 'value': 9}]}
    check(S._money_of(full) == [('cash', 5), ('bank', 7)], 'G: the money that is compared: cash and accounts')
finally:
    money.scan = look
low = S._follow
try:
    S._follow = lambda st_, want_: {**low(st_, want_), S.one('kills', 'stealthmeleeortakedown', J): 4}
    out, log = edit(full, ('kills', 'fire', L, v + 1))
finally:
    S._follow = low
check([x for x in log if x['how'] == 'along' and x['to'] == '4'], 'G: whatever goes along is in the log')


# the check after writing (_check) with saves spoiled on purpose, one thing wrong each time
def spoil(b, change):
    """b with its pieces changed by change(entries, sections as JSON, what stands between them)."""
    e, s, g, head, tail = money._load(b)
    s = [json.loads(x) for x in s]
    change(e, s, g)
    head = b'JSAV' + struct.pack('<III', 0, len(e), 0) + b'\0' * 20 * len(e) + head[head.index(b'{"a":['):]
    return money._rebuild(head, e, [json.dumps(x, separators=(',', ':')).encode() for x in s], g, tail)


def handed(b, *items):
    """What _check is given for these edits: (the finished save, {group: {row: value}}, {key on the map: value})."""
    got, check_ = [], S._check
    try:
        S._check = lambda *x: (got.append(x), check_(*x))
        edit(b, *items)
    finally:
        S._check = check_
    return got[0][1:]


column = lambda s, g: s[0][savedit.STAT_PATH[0]][savedit.STAT_PATH[1]][g][savedit.K_VAL]['$data']
places = lambda s: s[1][S.MAP_LIST[0]][S.MAP_LIST[1]][S.MAP_LIST[2]][S.MAP_LIST[3]]
b3 = spoil(b, lambda e, s, g: (e.append([0x1234abcd, 0, 0, 0, 0]), s.append({'other': [1, 2]}), g.append(b',\r\n')))
out, rows3, ints3 = handed(b3, ('bestscore', WANING[0], T, 3935), ('kills', 'fire', L, 1))
g3, r3 = rows(b3).at[S.one('kills', 'fire', L)]
m3 = next(i for i, x in enumerate(places([json.loads(x) for x in money._load(b3)[1]])) if int(x[S.MAP_KEY]['$data'], 16) == WANING[4])
free = next(i for i in range(99) if i not in rows3[g3])
far_ = handed(b3, ('farthestdist', jump, T, 1.5))
gf, rf = rows(b3).at[S.one('farthestdist', jump)]
check(refused(lambda: S._check(b3, out, rows3, ints3)) is None and refused(lambda: S._check(b3, spoil(out, lambda e, s, g: None), rows3, ints3)) is None and ints3 == {WANING[4]: 3935},
      'G: the check after writing lets a right save through')


def swap(e, s, g):
    e[1], e[2], s[1], s[2] = e[2], e[1], s[2], s[1]


def put(where, i, x):
    where[i] = x


for what, change, why in (
        ('a section nobody asked for is different', lambda e, s, g: put(s[2]['other'], 0, 9), 'sections'),
        ('a section has another flag', lambda e, s, g: put(e[2], 1, 7), 'sections'), ('a section has another size flag', lambda e, s, g: put(e[2], 2, 7), 'sections'),
        ('two sections change places', swap, 'sections'), ('something else stands between two sections', lambda e, s, g: put(g, 0, b', \r\n'), 'sections'),
        ('the map was not written', lambda e, s, g: put(places(s)[m3], S.MAP_VALUE, 900), 'sections'),
        ('a number is one off', lambda e, s, g: put(column(s, g3), r3, 2), 'values'), ('a number became yes', lambda e, s, g: put(column(s, g3), r3, True), 'values'),
        ('another stat changed too', lambda e, s, g: put(column(s, g3), free, column(s, g3)[free] + 1), 'other stats'),
        ('a stat too many', lambda e, s, g: column(s, g3).append(5), 'rows'), ('a stat too few', lambda e, s, g: column(s, g3).pop(), 'rows'),
        ('the number on the map is one off', lambda e, s, g: put(places(s)[m3], S.MAP_VALUE, 3936), 'map'),
        ('another number on the map changed too', lambda e, s, g: put(places(s)[0], S.MAP_VALUE, 77), 'map'),
        ('one more on the map', lambda e, s, g: places(s).append(dict(places(s)[0])), 'map'), ('one less on the map', lambda e, s, g: places(s).pop(0), 'map'),
        ('the race is gone from the map', lambda e, s, g: put(places(s)[m3], S.MAP_KEY, {'$data': '0x00000001'}), 'map')):
    said = []
    try:
        S._check(b3, spoil(out, change), rows3, ints3)
    except S.StatsError as e:
        said = [str(e), e.detail]
    check(said == ['verify_failed', why], 'G: ... and stops one where %s' % what, said)
for what, made, rows_, ints_ in (('nothing was written', b3, rows3, ints3), ('the stats were not written', b3, rows3, {}), ('the stats changed and nobody asked', out, {}, ints3),
                                 ('the map changed and nobody asked', out, rows3, {})):
    check(refused(lambda: S._check(b3, made, rows_, ints_)) == 'verify_failed', 'G: ... and one where %s' % what)
check(refused(lambda: S._check(b3, *far_)) is None and refused(lambda: S._check(b3, spoil(far_[0], lambda e, s, g: put(column(s, gf), rf, 1.501)), *far_[1:])) == 'verify_failed',
      'G: ... and one where a number with decimals is a little off')
cash = S._money_of
try:
    S._money_of = lambda x: [('cash', 5 if x == b3 else 6)]
    check(refused(lambda: S._check(b3, out, rows3, ints3)) == 'verify_failed', 'G: ... and one where the money changed')
finally:
    S._money_of = cash
check([S._show(*x) for x in ((None, 'n'), (38001, 'ms'), (59999, 'ms'), (3725004, 'ms?'), (125, 's'), (45296, 's'), (1234567, 'money'), (1234567, 'n'), (12.5, 'mps'), (99.5, 'pct'), (0.0, 'dist'), (1.25, 'kg'), (7.0, 'num'))]
      == ['-', '0:38.001', '0:59.999', '1:02:05.004', '2:05', '12:34:56', '$1,234,567', '1,234,567', '12.5 m/s', '99.5%', '0 m', '1.25 kg', '7'], 'G: how the log writes a number')
check([S._show(m * 60000 + x, 'ms') for m, x in ((0, 0), (1, 0), (59, 0), (59, 59999), (60, 0), (119, 0), (1439, 0))]
      == ['0:00.000', '1:00.000', '59:00.000', '59:59.999', '1:00:00.000', '1:59:00.000', '23:59:00.000'], 'G: ... and whole minutes and hours')

# ---------------------------------------------------------------- H
src = open(os.path.join(HERE, 'app.py'), encoding='utf-8').read()
check("path == '/api/stats'" in src and "'/api/stats'" in src and "more['stats'] = body['stats']" in src and "data, st_n = _stats_apply(data, stats, raw)" in src
      and "data, sf_n = _stats_fill(data, stats, raw)" in src and "{'kind': 'stats', 'from': 0, 'to': st_n + sf_n}" in src, 'H: /api/stats is there, /api/patch hands the stats on, the history says how many')
import app  # noqa: E402


def fails(fn):
    try:
        fn()
    except app.Fail as e:
        return e
    return None


e = fails(lambda: app.job_patch(app.LIBEDIT_FILE, [], stats={'fill': True}))
check(e is not None and e.code == 'bad_request', 'H: stats for the library editor: bad_request, never dropped', e and e.code)
e = fails(lambda: app.stats_read(app.LIBEDIT_FILE))
check(e is not None and e.code == 'bad_slot', 'H: the page does not read the library editor', e and e.code)
check(app._stats_apply(full, None, full) == (full, 0) and app._stats_apply(full, {}, full) == (full, 0), 'H: nothing asked: the save as it was, 0')
out, n = app._stats_apply(full, one(), full)
check(n == 2 and val(out, 'kills', 'fire', L) == v + 1, 'H: an edit counts with what went along', n)
e = fails(lambda: app._stats_apply(full, one(to=-3), full))
check(e is not None and e.code == 'stats_refused' and 'Kills: Fire' in e.detail and '(Lucia)' in e.detail, 'H: a refusal names the stat', e and (e.code, e.detail))
codes = {'bad_request', 'not_offered', 'stale_item', 'bad_value', 'out_of_range', 'layout_changed', 'verify_failed'}
check(codes <= set(app.STATS_SAY), 'H: every refusal has words', codes - set(app.STATS_SAY))
# a whole Prepare on a save in a temporary folder, up to where it would go to the console
box, sent = tempfile.mkdtemp(prefix='stats_'), {}
kept = app._import_slot, app._slot_room, app._trophies_apply, app.log
try:
    with open(os.path.join(box, 'SARC0001'), 'wb') as f:
        f.write(full)
    slot = {'dir': box, 'inner': 'SARC0001', 'file': 'SDIMG_X', 'items': [], 'account': 'a'}
    app._import_slot = lambda s, data, changes, *a_, **k_: sent.update(data=data, changes=changes)
    app._slot_room, lines = (lambda s: None), []
    app.log = lambda *x: lines.append(' '.join(map(str, x)))
    app._patch_one(slot, [], stats=one())
    check(val(sent['data'], 'kills', 'fire', L) == v + 1 and sent['changes'] == [{'kind': 'stats', 'from': 0, 'to': 2}] and any('Kills: Fire (Lucia)' in x for x in lines),
          'H: a Prepare with stats alone: the save, one line in the history, the log', (sent['changes'], lines[:3]))
    e = fails(lambda: app._patch_one(slot, []))
    check(e is not None and e.code == 'no_change', 'H: nothing picked: no Prepare', e and e.code)

    def cup(data, ids):                                               # a trophy that gives a race its gold (as the real ones do)
        r = {**D.rows(), ('highestmedal', TRY[0], T): 4}
        r.update({(b_, q, o): val(data, b_, q, o) for b_, q, o in (('kills', 'fire', L), ('kills', 'fire', T))})
        return D.build(r, D.ints(D.rows())), 1
    app._trophies_apply = cup
    sent.clear()
    app._patch_one(slot, [], trophies=[1], stats=dict(one(), fill=True))
    check(val(sent['data'], 'besttime', TRY[0]) == TRY[3] and val(sent['data'], 'kills', 'fire', L) == v + 1,
          'H: numbers typed, a trophy and "also fill what I complete" in one Prepare: the race the trophy gave gets its time, the typed number stays')
    check([x for x in sent['changes'] if x['kind'] == 'stats'] == [{'kind': 'stats', 'from': 0, 'to': 4}], 'H: ... one line in the history: two typed (hers and the Total), the time and the map', sent['changes'])
finally:
    app._import_slot, app._slot_room, app._trophies_apply, app.log = kept
    shutil.rmtree(box, ignore_errors=True)

# ---------------------------------------------------------------- I
demo = D.demo()
check(open(D.OUT, encoding='utf-8').read() == demo, 'I: ui/stats-demo.js is what tools/make_stats_demo.py makes now (run it after a change)')
node = shutil.which('node')
check(bool(node), 'I: node is there to drive the page')
if node:
    # the page works out what goes along while the user types; the same edits here and there have to give the same
    cases = [[[key('kills', 'fire', L), 5]], [[key('reachedwantedlevel', 'level2', L), 77], [key('reachedwantedlevel', 'level3', J), 40]], [[key('hits', 'beginner', 'griffin3pointrange'), 9]],
             [[key('besttime', 'routec', D.sd.DRONES[1][0]), 12345]], [[key('lifetimemoneyearned', 'tasks', J), 4000]], [[key('farthestdist', jump), 700.5]],
             [[key('totalcaught', q), 4] for q in fish[:3]] + [[key('biggestcaught', fish[1]), 88.25]], [[key('longesttimeinwantedlevel', 'level3', J), 90000000]],
             [[key('raceswon', race[0]), 44], [key('raceswon', grp), 9]], [[key('totaltime', 'squat', J), 60000]], [[key('shots', 'master', 'rodgersmarketrange'), 500]]]
    cases.append([[S.key(k3), b_] for k3, _, b_ in pick[::9]])
    cases.append([[key('besttime', x, D.sd.DRONES[0][0]), 0] for x in ('routea', 'routeb', 'routec')])                    # no time left on any route: no best
    answers = []
    for c in cases:
        want_ = {S.unkey(x): S._number(st.type(S.unkey(x)), y) for x, y in c}
        answers.append({S.key(k3): v_ for k3, v_ in S._follow(st, want_).items() if S.key(k3) in {x[0] for x in page['f']}})
    r = subprocess.run([node, os.path.join(HERE, 'test_stats_page.cjs')], input=json.dumps({'page': page, 'cases': cases, 'answers': answers}).encode('utf-8'), capture_output=True, timeout=600)
    said = r.stdout.decode('utf-8', 'replace').strip().splitlines()
    check(r.returncode == 0, 'I: the page in ten languages (%s)' % (said[-1] if said else ''), '\n'.join(x for x in said if x.startswith('FAIL'))[:3000] + r.stderr.decode('utf-8', 'replace')[-1500:])

# ---------------------------------------------------------------- J
paths = sorted(glob.glob(os.path.expanduser('~/GTA6SaveEditor/consoles/*/sessions/*/dec/sdimg_SAVEDATASARC*/SARC*')))
real_saves = {}
for p in paths:
    with open(p, 'rb') as f:
        b = f.read()
    if b[:4] == b'JSAV':
        real_saves.setdefault(hash(b), b)
if not real_saves:
    print('SKIP J: no downloaded saves on this PC')
for n, b in enumerate(list(real_saves.values())[::max(1, len(real_saves) // 8)][:8]):
    r = S.read(b)
    check(sum(len(t['rows']) for g in r['groups'] for t in g['tables']) > 1000 and [g['id'] for g in r['groups']] == [g['id'] for g in page['groups']], 'J: save %d: every group is there' % n)
    out, log = S.apply(b, {'fill': True})
    check(S.apply(out, {'fill': True}) == (out, []) and S._money_of(b) == S._money_of(out), 'J: save %d: %d examples and totals, a second time nothing, the money as it was' % (n, len(log)))
    x = next(x for x in r['f'] if x[2] == 'n' and x[1] < 1000)
    out, log = S.apply(b, {'set': [{'k': x[0], 'from': x[1], 'to': x[1] + 7}]})
    check(rows(out).value(S.unkey(x[0])) == x[1] + 7, 'J: save %d: an edit reads back' % n)

print('\n%d passed, %d failed' % (ok, bad))
sys.exit(1 if bad else 0)
