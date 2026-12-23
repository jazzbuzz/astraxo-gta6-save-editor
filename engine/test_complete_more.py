# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
"""2.1.8, engine/complete_more.py and what the Completion tab sends now (a user on Discord: "it doesn't remove/complete
the meditation and the deck, and all races"). Every check runs on REAL saves of this PC, read only, copies in memory;
nothing is written back, nothing is sent anywhere. The page's "Complete everything" is built here the way
ui/completion.js builds it (pickEverything: open lines, the lines Apply again offers, Bret's decks while hunting is
open, the race challenges whole), then applied with completion.apply and read back.
Run: python -I -B -X utf8 engine/test_complete_more.py [--saves=N] [--only=2b50f692,...]   (about 4 minutes)"""
import copy
import hashlib
import json
import os
import random
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import money  # noqa: E402
import completion as C  # noqa: E402
import complete_more as M  # noqa: E402
import explore_trials  # noqa: E402
import save_doctor  # noqa: E402
from sgx import activities, activities2 as a2, checklist, featurelib as fl, guns  # noqa: E402

PASS, FAIL = [], []
T0 = time.time()
ARG = dict(a[2:].split('=', 1) for a in sys.argv[1:] if a.startswith('--') and '=' in a)
# saves picked for what they show (sha1 prefixes, this PC): early, mid, late, post-story; game-written race progress
# (2b50f692: 24 races, 6 of Bret's decks), the 100% save the game wrote (12220776), a save another tool filled with
# counters alone (1f8594d7), a save with Gellhorn's stages open (284c09ba), race challenge medals at silver on the map
# (d6aefb77: the BMX one, 5b2ff79d: the Boone Speedway trial)
WANT = ['0111df92', 'd6aefb77', '29083169', '5b2ff79d', 'b2726da2', '17f93c79', '1badfb9c', '0eebb9f9', 'e2213795', '284c09ba',
        '02df838f', '8201c851', '33b28ee4', 'b91cb440', '767327d0', 'a4fe0a99', '8719b3b7', '2b50f692', '1f8594d7', '1b87864a',
        '12220776']
LINES = ('meditation', 'races', 'racechallenges', 'drones', 'cardsets')


def check(ok, name, detail=''):
    (PASS if ok else FAIL).append(name)
    if not ok:
        print('FAIL', name, str(detail)[:400], flush=True)


def saves():
    """The saves on this PC (test_completion's rule: only the folders of GTA6SaveEditor that hold saves; config.json is
    skipped by name, .secrets is not looked into)."""
    seen = {}
    app = Path.home() / 'GTA6SaveEditor'
    for root in (app / 'consoles', app / 'swaplib', app / 'community', Path.home() / 'Documents' / 'GTA VI Saves', HERE / 'testdata'):
        for dp, dirs, fn in os.walk(root):
            dirs[:] = sorted(d for d in dirs if d != '.secrets')
            for f in sorted(fn):
                if f == 'config.json':
                    continue
                p = Path(dp) / f
                try:
                    if p.stat().st_size >= 100000 and p.open('rb').read(4) == b'JSAV':
                        seen.setdefault(hashlib.sha1(p.read_bytes()).hexdigest(), p)
                except OSError:
                    pass
    return seen


# ---- the page (ui/completion.js), in Python: what "Complete everything" sends
LINE_PICK = {'bankjobs': ('rob', 'robberies'), 'paydayloans': ('rob', 'robberies'), 'smashngrabs': ('rob', 'robberies'),
             'stickups': ('rob', 'robberies'), 'vaults': ('rob', 'robberies'), 'narcotics': ('rob', 'fencing'),
             'jewelry': ('rob', 'fencing'), 'markedbills': ('rob', 'fencing'), 'vehiclesfenced': ('rob', 'fencing'),
             'cardsets': ('coll', 'cards'), 'magazines': ('coll', 'magazines'), 'styles': ('coll', 'watches'),
             'meditation': ('feat', 'activities'), 'hoops': ('feat', 'hoops'), 'vehicles': ('feat', 'vehicles'),
             'challenges': ('feat', 'challenges'), 'animals': ('comp', 'animals'), 'weapons': ('comp', 'weapons'),
             'stunts': ('stunts', None)}
FEAT = {'activities': {'spots': 'all', 'character': 'lucia'}, 'hoops': {'hoops': 'all', 'scored': True, 'county_counters': 'update'},
        'vehicles': {'count': 'min'}, 'challenges': {'categories': 'all'}}
ROB = {'bankjobs': 'bankjobs', 'paydayloans': 'paydayloans', 'smashngrabs': 'smashngrabs', 'stickups': 'stickups', 'vaults': 'vaults',
       'narcotics': 'narcotics', 'jewelry': 'jewelry', 'markedbills': 'markedbills', 'vehiclesfenced': 'vehicles'}
FULL_LINES = ('racechallenges',)                     # 2.1.8: the page sends these whole whatever their confidence


def everything(r, again):
    """The pick of "Complete everything" (experiments off) for the parts read r and Apply again's lines."""
    P = {}
    act = {x['key']: x for x in (r.get('activities2') or {}).get('lines') or []}
    acts = []
    full = lambda l: bool(l.get('done') or (l.get('percent') or 0) >= 100)
    for l in r['checklist']['lines']:
        k = l['key']
        if full(l) and k not in again:
            continue
        if k in act:
            if k == 'bret' and (r.get('more') or {}).get('bret') is not True:
                continue
            acts.append(k)
            continue
        if k not in LINE_PICK:
            continue
        kind, part = LINE_PICK[k]
        if kind == 'rob':
            if r.get(part):
                P.setdefault(part, {'lines': [], **({'vaults': 'large'} if part == 'robberies' else {'character': 'lucia'})})['lines'].append(ROB[k])
        elif kind == 'coll':
            c = next((x for x in (r.get('collectibles') or {}).get('categories') or [] if x['key'] == part), {})
            if r.get('collectibles') and not c.get('blocked'):
                P.setdefault('collectibles', {'categories': [], 'card_items': 'skip', 'watch_items': 'skip'})['categories'].append(part)
        elif kind == 'feat':
            if r.get(part):
                P[part] = copy.deepcopy(FEAT[part])
        elif kind == 'comp':
            if r.get('compendium'):
                P.setdefault('compendium', {'groups': []})['groups'].append(part)
        elif r.get('stunts'):
            ids = [g['id'] for g in r['stunts']['groups'] if g['done'] < g['count']] or ((again.get('stunts') or {}).get('choice') or {}).get('groups') or []
            if ids:
                P['stunts'] = {'groups': ids}
    if any(c.get('state') != 'complete' for c in (r.get('discovery') or {}).get('categories') or [] if c.get('kind') == 'place'):
        P['discovery'] = {'categories': 'all'}
    if any(not g.get('owned') for g in (r.get('gyms') or {}).get('gyms') or []):
        P['gyms'] = {'gyms': 'all'}
    if any(l['key'] == 'convenience' and not l.get('done') for l in (r.get('robberies') or {}).get('lines') or []):
        P.setdefault('robberies', {'lines': [], 'vaults': 'large'})['lines'].append('convenience')
    if acts:
        level = {}
        for k in acts:
            ag = ((again.get(k) or {}).get('choice') or {}).get('level', {}).get(k)
            level[k] = 'full' if (act[k].get('confidence') in ('verified', 'tested', 'experimental') or ag == 'full'
                                  or k in FULL_LINES) else 'counter'
        P['activities2'] = {'lines': acts, 'level': level, 'unverified_ok': 'bret' in acts or any(
            level[k] == 'full' and act[k].get('confidence') not in ('verified', 'tested') for k in acts)}
    return P


# ---- what a save holds
def lines(b):
    return {x['key']: x for x in checklist.read(b, items=False)['lines']}


def done(x):
    return bool(x.get('done')) or (x.get('percent') or 0) >= 99.99


def pools(b):
    """{pool: set of (ContentId, unlock)} of the race pools in b."""
    s = fl.Save(b)
    t = s.text(a2.POOLS)
    have = a2._pool_states(t)
    return {p: set(a2._pool_pairs(t, have[p])[0]) for p, _, _, _ in M.RACE_POOLS if p in have}


def pool_text(b, pool):
    t = fl.Save(b).text(a2.POOLS)
    have = a2._pool_states(t)
    if pool not in have:
        return None
    a = have[pool]
    return t[a:fl.value_end(t, a)]


def facts(b):
    """What no pick of this job may move: Save Doctor's problems, the money, the weapons each character holds, the story."""
    d = save_doctor.scan(b, None)
    return {'doctor': sorted(str(x.get('id') or x.get('key')) for x in d['problems']),
            'money': [(x['kind'], x.get('name'), x['value']) for x in money.scan(b)['items'] if x['kind'] in ('cash', 'bank', 'savings', 'clean')],
            'weapons': sorted((w, sorted(map(str, v))) for w, v in guns.held_weapons(b).items()), 'story': C._story(b)}


STATS = {'saves': 0, 'locked': 0, 'records': 0, 'ints': 0, 'medals': 0, 'bret_open': 0, 'bret_shut': 0, 'counter_only': 0,
         'ambrosia_shut': 0}


def one(b, tag):
    r = C.read(b)
    check(not r['errors'] and r.get('more'), tag + ': every part is read, 2.1.8 part included', r['errors'])
    more = r['more']
    g = M.gates(b)
    check(more['records'] is not None and len(more['records']) == 8 and all(x['open'] == g[p] for x, (p, *_) in zip(more['records'], M.RACE_POOLS)),
          tag + ': the 8 race pools are read with their gates')
    before, f0 = lines(b), facts(b)
    again = C.reapply(b)
    pick = everything(r, again)
    keep = copy.deepcopy(pick)
    try:
        nb, log = C.apply(b, pick)
    except money.SaveError as e:
        check(False, tag + ': Complete everything applies', (str(e), getattr(e, 'part', None), getattr(e, 'detail', None)))
        return
    check(pick == keep, tag + ': the pick is left as it was')
    after = lines(nb)
    opened = {p for p, ok in g.items() if ok}
    # each part complete on reread
    check(all(done(after[k]) for k in LINES), tag + ': meditation, races, race challenges, drones and card sets read done',
          {k: (after[k]['value'], after[k]['of']) for k in LINES if not done(after[k])})
    med = activities.read(nb)['meditation']
    check(med['done'] == med['total'] == 18, tag + ': all 18 meditation spots are marked', (med['done'], med['total']))
    st = fl.Stats(fl.Save(nb).text(fl.STATS))
    check(all(st.value('raceswon', x) for x in a2.RACES), tag + ': every race row reads won')
    check(all((st.value('highestmedal', c) or 0) >= a2.GOLD for c, _ in a2.RACE_CHALLENGES), tag + ': every race challenge reads gold')
    P = pools(nb)
    gaps = [(M.label(p), c) for p, _, _, cs in M.RACE_POOLS if p in opened for c in cs if any((c, u) not in P[p] for u in a2.PLACES)]
    check(not gaps, tag + ': every race of every open series has the game\'s four results', gaps[:3])
    for p, _, _, _ in M.RACE_POOLS:
        if p not in opened and p in P:
            check(pool_text(nb, p) == pool_text(b, p), '%s: %s, not open, is left as it was' % (tag, M.label(p)))
    ints = M._ints(fl.Save(nb).text(a2.SCRIPT_PERSISTENT))
    want = M._want_ints(opened)
    check(all(k in ints and (ints[k][2] & fl.M32) == a2.FIRST for k in want), tag + ': each best finish of the open series reads 1st',
          [hex(k) for k in want if not (k in ints and (ints[k][2] & fl.M32) == a2.FIRST)][:5])
    old_ints = M._ints(fl.Save(b).text(a2.SCRIPT_PERSISTENT))
    check(set(ints) - set(old_ints) <= set(want), tag + ': no int is added outside the open series')
    medals = [k for k in list(a2.RACE_MEDAL_INT.values()) + list(M.MEDAL_INTS.values()) if k in old_ints]
    check(all(ints[k][2] >= a2.MEDAL_INT_GOLD for k in medals) and not ({k for k in M.MEDAL_INTS.values()} & (set(ints) - set(old_ints))),
          tag + ': the map medals the game made read gold; none is added')
    bret = M.bret_open(b)
    if bret is True:
        check(done(after['bret']) and st.value(a2.B_DECKS) >= 15 and st.value(a2.B_DECKS, a2.BRET) >= 15, tag + ": Bret's decks read 15 of 15")
        STATS['bret_open'] += 1
    else:
        check(after['bret']['value'] == before['bret']['value'] and st.value(a2.B_DECKS) == fl.Stats(fl.Save(b).text(fl.STATS)).value(a2.B_DECKS),
              tag + ": Bret's decks are left while hunting is not open")
        try:
            C.apply(b, {'activities2': {'lines': ['bret'], 'level': {'bret': 'counter'}, 'unverified_ok': True}})
            check(False, tag + ": Bret's decks are refused while hunting is not open")
        except C.CompletionError as e:
            check(str(e) == 'bret_locked' and e.part == 'activities2', tag + ": Bret's decks are refused while hunting is not open", str(e))
        STATS['bret_shut'] += 1
    # the 100% figure goes up (or stays), no line goes down, the preview shows what is written
    o0 = checklist.read(b, items=False)['overall']['computed']
    o1 = checklist.read(nb, items=False)['overall']['computed']
    check(o1 >= o0 - 1e-4 and all((after[k].get('percent') or 0) >= (before[k].get('percent') or 0) - 0.01 for k in before),
          tag + ': the 100% figure goes up and no line goes down', (o0, o1))
    pv = C.preview(b, pick)
    check(pv['ok'] and abs(pv['overall']['computed'] - o1) < 1e-4, tag + ': the preview shows the figure written')
    # nothing else moves
    f1 = facts(nb)
    for k in ('doctor', 'money', 'weapons', 'story'):
        check(f1[k] == f0[k], '%s: %s as before' % (tag, k), (f0[k], f1[k]) if k != 'money' else '')
    check(C.apply(nb, copy.deepcopy(pick))[0] == nb, tag + ': the same apply twice changes nothing')
    left = C.reapply(nb)
    check(not ({'meditation', 'races', 'racechallenges', 'bret', 'drones', 'cardsets'} & set(left)), tag + ': nothing of these is left to apply again', sorted(left))
    # what the job's own step did, for the totals
    STATS['saves'] += 1
    STATS['locked'] += any(x.get('what') == 'race_records_locked' for x in log)
    STATS['records'] += any(x.get('what') == 'race_records_more' for x in log)
    STATS['ints'] += any(x.get('what') == 'race_ints_more' and x.get('added') for x in log)
    STATS['medals'] += any(k in old_ints and old_ints[k][2] < a2.MEDAL_INT_GOLD for k in M.MEDAL_INTS.values())
    STATS['counter_only'] += done(before['races']) and not all(fl.Stats(fl.Save(b).text(fl.STATS)).value('raceswon', x) for x in a2.RACES)
    STATS['ambrosia_shut'] += (M.AMB in P and not g[M.AMB])
    print('%s %5.1fs  %6.2f%% -> %6.2f%%  open: %s' % (tag, time.time() - T0, o0, o1, ', '.join(sorted({M.label(p) for p in opened})) or '-'), flush=True)


def units():
    """The tables and the refusals, on no save: 41 race ids, 8 pools, the ints, the medal ints."""
    ids = [c for _, _, _, cs in M.RACE_POOLS for c in cs]
    check(len(ids) == len(set(ids)) == 41 == len(a2.RACES), 'the 41 race ids, each once, as many as the race rows')
    check(set(c for _, _, _, cs in a2.RACE_CONTENT for c in cs) <= set(ids), "Save Garage's 25 ids are all in the table")
    keys = [k for _, ks in M.RACE_INTS for k in ks]
    check(len(keys) == len(set(keys)) == 37 and set(a2.VC_BEST) <= set(keys), 'the 37 best-finish ints, each once, his VC ones included')
    check(not set(M.MEDAL_INTS.values()) & set(a2.RACE_MEDAL_INT.values()) and len(M.MEDAL_INTS) == 4, 'four medal ints his table has not got')
    check(M.wants({'activities2': {'lines': ['races'], 'level': {'races': 'counter'}}}) == (False, False)
          and M.wants({'activities2': {'lines': ['races', 'racechallenges'], 'level': 'full'}}) == (True, True)
          and M.wants({'activities2': {'lines': 'all'}}) == (True, True) and M.wants({}) == (False, False), 'what a pick asks for')


def explore(b, tag):
    """Whiteshark's races card (Exploration pack) writes the same records and settles (its own check runs a second time)."""
    try:
        out, log = explore_trials.apply(b, ['activities'])
    except explore_trials.ExploreError as e:
        check(False, tag + ': the Exploration races card applies', str(e))
        return
    g = M.gates(b)
    P = pools(out)
    check(all((c, u) in P[p] for p, _, _, cs in M.RACE_POOLS if g[p] for c in cs for u in a2.PLACES), tag + ': the Exploration races card writes every open race')
    check(explore_trials.apply(out, ['activities'])[0] == out, tag + ': the Exploration races card a second time changes nothing')


found = saves()
keys = sorted(found)
only = [x for x in ARG.get('only', '').split(',') if x]
pick = [next((k for k in keys if k.startswith(w)), None) for w in (only or WANT)]
pick = [k for k in pick if k]
if not only and len(pick) < int(ARG.get('saves', 20)):         # another PC: a sample of its saves
    rest = [k for k in keys if k not in pick]
    random.Random(int(ARG.get('seed', 7))).shuffle(rest)
    pick += rest[:int(ARG.get('saves', 20)) - len(pick)]
check(bool(pick), 'there are saves to test on')
units()
for i, h in enumerate(pick):
    data = found[h].read_bytes()
    try:
        one(data, h[:8])
        if i < 3 or h.startswith('2b50f692'):
            explore(data, h[:8])
    except Exception as e:
        import traceback
        traceback.print_exc()
        check(False, h[:8] + ': ran', repr(e))
print('saves %(saves)d: series left for the game %(locked)d, new race records %(records)d, best finishes added %(ints)d, '
      'map medals raised %(medals)d, Bret open %(bret_open)d / refused %(bret_shut)d, races filled by a counter alone before '
      '%(counter_only)d, Ambrosia not open %(ambrosia_shut)d' % STATS)
if not only:
    check(STATS['locked'] and STATS['records'] and STATS['ints'] and STATS['bret_open'] and STATS['bret_shut'] and STATS['counter_only']
          and STATS['ambrosia_shut'], 'every case was seen on a real save', STATS)
print('%d saves of %d, %d checks passed, %d failed, %.0f s' % (len(pick), len(found), len(PASS), len(FAIL), time.time() - T0))
sys.exit(1 if FAIL else 0)
