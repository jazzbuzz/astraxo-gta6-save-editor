# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these lines and every other credit in this file.
"""A made-up story for the Stats page (engine/stats_page.py): every number in it is invented here, no save was used. It
has the rows a real save has (names, owners and number types), so it stands in for one twice:

  save(full=True)    engine/test_stats_page.py: a small decrypted save with all rows, to edit and read back
  the demo           ui/stats-demo.js: what the page shows with ui/index.html?mock=1 (fewer cars, animals and stunts)

Write the demo again after a change to engine/stats_page.py (test_stats_page.py says when it is out of date):

    python -I -B -X utf8 tools/make_stats_demo.py
"""
import json
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ENGINE = os.path.join(HERE, '..', 'engine')
if ENGINE not in sys.path:
    sys.path.insert(0, ENGINE)
import money  # noqa: E402
import stats_page as S  # noqa: E402
from contrib import stats_data as sd  # noqa: E402
from sgx import activities2 as a2, savedit, statnames  # noqa: E402

OUT = os.path.join(HERE, '..', 'ui', 'stats-demo.js')
T, L, J = 'story000', 'charlucia', 'charjason'
# the number type the game keeps each stat in (KIND_AT: a few differ by place)
KIND = {n: k for k, names in {
    'int64': '''besttime bestcompletiontime activity_distance_in maxairtime totalplayingtimems time timedriving timepass timetraveling
        heldduration driveduration longest100mphstreak longesttime totaltime timeincombat timeaimingdownsights timeinwantedlevel
        longesttimeinwantedlevel lifetimeheatareaduration robbedcashvalue lifetimemoneyearned lifetimemoneylost lifetimemoneyspent
        lifetimemoneyrecovered bankmoneymax longestplayingtimems firstpersoncamtimems thirdpersoncamtimems timeused totalearnings
        timespentinslow huntingcashcollected spendvehicles moneyownednow moneyownednowbank moneyownednowpocket moneyownednowsavings
        moneyownednowstash lastdrivendate''',
    'float': '''highestjump accuracy farthestdist fastestspeed mostheightgained maxheightaboveground longestskydive longestsurvivedfreefall
        longestsurvivedfreefallfromejection dist distdriving distpass longestdist totaldist farthest100mphstreak furthestkill
        weaponaccuracy damagedealt damagereceived biggestcaught longestdrive averageaccuracy 0xed878848 averagespeed''',
    'u32': '''timescompleted timescancelled racesplayed racescompleted raceswon raceslost firstplacereached cashwon numtimescompleted
        stuntsattempted stuntscompleted stuntsfailed gympersonalbest timesscored totallost uniquecaught biggestcaughtid photographed
        huntinganimalssold uniquehuntinganimalssold uniquephotographed pat feed praised scold numbercrashes carjackings hotwired
        paynsprayed numworkoutscompleted totalmeditations numused numtimesused numpurchased holdups attemptedholdups robbed robbedtills
        robbedsafes robbedlockboxes robbedvaults lifetimeincidentsevaded timesreloaded extractions hitsreceived numrampages''',
    'u8': 'highestmedal completionstate mostflips mostrolls',
    'bool': 'completed partimecompleted'}.items() for n in names.split()}
KIND_AT = {('bestscore', T): 'u32', ('hitspeds', 0): 'u32', ('destroyed', 'cctv'): 'u32'}
GROUP = {'int32': '$0x085ee24c', 'float': '$0x0d49085d', 'bool': '$0x77096582', 'u8': '$0x456ae73c', 'int16': '$0xa17a2c2b', 'u32': '$0x40ee3695',
         'int64': '$0x97232209'}


class Dice:
    """Numbers that look like chance and are the same on every PC and Python."""

    def __init__(self, seed):
        self.x = seed

    def __call__(self, lo, hi):
        self.x = (self.x * 1103515245 + 12345) & 0x7fffffff
        v = lo + (self.x >> 8) / 0x7fffff * (hi - lo)
        return int(v) if isinstance(lo, int) and isinstance(hi, int) else round(v, 3)


def rows(full=True):
    """{(stat name, qualifier, owner): value} of the made-up story, in the order the save holds them."""
    r, d = {}, Dice(611)

    def put(base, value, qual=0, owner=T):
        r[(base, qual, owner)] = value

    def both(base, lucia, jason, qual=0, total=None):
        put(base, lucia + jason if total is None else total, qual)
        put(base, lucia, qual, L)
        put(base, jason, qual, J)

    # race challenges: seven golds without a time (that is what an editor leaves), three with one, a silver, two not tried
    for i, (k, _, kind, example, _) in enumerate(sd.TRIALS):
        medal = (4, 4, 4, 4, 0, 4, 4, 4, 3, 4, 4, 4, 0)[i]
        best = 0 if i not in (0, 1, 6, 8) else example + (1417, 9320, 733, 0, 0, 0, 212, 0, 8411)[i]
        put('besttime' if kind == 'time' else 'bestscore', best, k)
        if kind == 'score':
            put('highestjump', 0.0, k)
        put('highestmedal', medal, k)
    # shooting ranges: a third really shot, the rest gold and empty
    fired = {}
    for i, (v, rng, tier) in enumerate(a2._courses()):
        shot = i % 3 == 0
        shots = d(24, 60) if shot else 0
        hits = int(shots * d(.55, .95)) if shot else 0
        best = (d(31000, 88000) if rng in S.TIMED else d(1800, 5200)) if shot else 0
        for b, x in (('bestscore', best), ('recentscore', best + (d(900, 9000) if rng in S.TIMED else -d(50, 700)) if shot else 0), ('bullseyes', hits // 3),
                     ('shots', shots), ('hits', hits), ('accuracy', S.fl.pct32(hits, shots)), ('highestmedal', d(2, 5) if shot else 4),
                     ('timescompleted', d(1, 4) if shot else 1), ('timescancelled', d(0, 2))):
            put(b, x, tier, rng)
        fired[v] = fired.get(v, 0) + shots
    for v, _ in a2.VENUES:
        put('shots', fired[v], 0, v)
        put('totalplayingtimems', d(400000, 1900000), 0, v)
    # drones: two places flown, four given by an editor, the rest untouched
    for i, (o, _, par) in enumerate(sd.DRONES):
        times = [p + d(900, 21000) if i < 2 else 0 for p in par]
        for q, x, p in zip(('routea', 'routeb', 'routec'), times, par):
            put('besttime', x, q, o)
            put('attempts', d(1, 6) if x else 0, q, o)
            put('completionstate', (3 if x < p + 9000 else 1) if x else 3 if i < 6 else 0, q, o)
        put('besttime', min(times), 0, o)
    # races
    for sid, grp, _ in S.SERIES:
        many = {}
        for k, series, _ in sd.RACES:
            if series != sid:
                continue
            played = d(0, 7)
            won = min(played, d(0, 6))
            for b, x in (('racesplayed', played), ('racescompleted', played), ('raceswon', won), ('raceslost', played - won), ('cashwon', won * d(600, 2400))):
                put(b, x, k)
                many[b] = many.get(b, 0) + x
        for b, x in many.items():
            put(b, x, grp)
        put('firstplacereached', many['raceswon'], grp)
    # missions: every one the project has a name for, and one nobody has named
    names = [o for o in S.gamelabels.OWNER_LABELS if S.owner_name(o) and o not in S._RANGE_NAME and o not in S._DRONE_NAME and S.OWNERS.get(o) not in S.PLACES]
    for o in (names if full else names[:14]) + ([0x0badcafe] if full else []):
        put('bestcompletiontime', d(240000, 1900000), 0, o)
        put('highestmedal', d(0, 5), 0, o)
    # stunts
    few = lambda x, n: x if full else x[:n]
    for kind, items in (('jump', few(S.JUMPS, 24)), ('base', few([x[0] for x in sd.BASE_JUMPS], 25)), ('flight', few(S._BRIDGES, 12) + few(S._KNIVES, 6))):
        for i, k in enumerate(items):
            state = (1, 3, 3, 0, 1, 3)[i % 6]
            run = S._stunt_run(k + 7, kind) if state and i % 2 else {}       # half of the finished ones have no run
            put('completionstate', state, k)
            put('numtimescompleted', d(1, 4) if state else 0, k)
            for b in ('farthestdist', 'fastestspeed', 'maxairtime') + (('mostheightgained', 'maxheightaboveground', 'mostflips', 'mostrolls') if kind == 'jump' else ()):
                put(b, run.get(b, 0 if b in ('maxairtime', 'mostflips', 'mostrolls') else 0.0), k)
            if kind == 'base' or full:
                put('activity_distance_in', d(6200, 21000) if run and kind == 'base' else 0, k)
    best = lambda b: max(v for (x, q, o), v in r.items() if x == b and q in S.JUMPS)
    for b, q, x in (('farthestdist', 'stuntjumps', best('farthestdist')), ('mostheightgained', 'stuntjumps', best('mostheightgained')), ('mostflipsinonejump', 0, 2),
                    ('mostspinsinonejump', 0, 0), ('drawbridgejump', 0, 3), ('longestskydive', 0, 688.4), ('numsurvivedskydives', 0, 12),
                    ('longestsurvivedfreefall', 0, 41.7), ('longestsurvivedfreefallfromejection', 0, 7.9), ('survivedfreefalls', 0, 33)):
        put(b, x, q)
    for q, tried, landed in (('stuntjumps', 61, 44), ('basejumps', 14, 9), ('underthebridge', 38, 31), ('knifeflights', 9, 5), ('totalstunts', 127, 90)):
        put('stuntsattempted', tried, q); put('stuntscompleted', landed, q); put('stuntsfailed', tried - landed, q)
    # sports and games
    hours = {}
    for i, q in enumerate(S.GYM):
        a, b = (0, 0) if i % 5 == 4 else (d(90000, 700000), d(90000, 700000))
        both('totaltime', a, b, q)
        hours[q] = a + b
        both('gympersonalbest', d(40, 300) if a else 0, d(60, 420) if a else 0, q, 0)
    both('totaltime', 0, 0, 0x08c198c4)
    both('totaltime', 0, 0, 'exercising', sum(hours.values()))
    both('totaltime', 0, 0, 'atgym', sum(hours.values()) * 3)
    for o in S.MINIGOLF:
        cards = [d(2, 6) for _ in range(18)]
        for i, x in enumerate(cards):
            put('bestscore', x, 'locationshole%d' % i, o)
            put('holesinone', 0, 'locationshole%d' % i, o)
        for b, q, x in (('bestscore', 'holes18', sum(cards)), ('bestscore', 'holes09', sum(cards[:9])), ('holesinone', 0, d(0, 3)), ('gamescompleted', 'holes18', 2),
                        ('gamescompleted', 'holes09', 3), ('gameswon', 0, 2), ('gameswithinpar', 0, 1)):
            put(b, x, q, o)
    for o in S.GOLF:
        cards = [d(3, 6) for _ in range(18)]
        for i, x in enumerate(cards):
            put('bestscore', x, 'locationshole%d' % i, o)
            put('besttime', 0, 'locationshole%d' % i, o)
        put('bestscore', sum(cards), 0, o); put('longestdrive', d(210.0, 330.0), 0, o); put('holesinone', d(0, 2), 0, o)
    for q, _ in S.POOLS:
        put('gameswon', 1, q)
    for b, q, x in (('gamesstarted', 'pool', 9), ('gameswon', 'pool', 7), ('gameslost', 'pool', 2), ('0x4a9631c8', 'pool', 0), ('triplebankshots', 'pool', 1),
                    ('timesscored', 'basketball', 41), ('timesscored', 'basketballshot', 38), ('timesscored', 'basketballlayup', 3),
                    ('streakbest', 'basketballscore', 7), ('0xed878848', 'basketball', 6.2)):
        put(b, x, q)
    buck, surv, jack, tene = S.ARCADE
    for b, q, o, x in (('totalplayingtimems', 0, buck, 1804000), ('totalearnings', 0, buck, 845200), ('averageaccuracy', 0, buck, S.fl.pct32(402, 690)),
                       ('shots', 0, buck, 690), ('hits', 0, buck, 402), ('headshots', 0, buck, 31), ('cratesdiscovered', 0, buck, 0),
                       ('kills', 'biggestchain', buck, 11), ('kills', 'buck', buck, 288), ('kills', 'doe', buck, 14), ('kills', 'critter', buck, 19),
                       ('totalplayingtimems', 0, surv, 412000), ('kills', 0, surv, 57), ('kills', 'streak', surv, 12), ('extractions', 0, surv, 2),
                       ('deaths', 0, surv, 4), ('totalplayingtimems', 0, jack, 0), ('kills', 0, jack, 0), ('kills', 'enemy', jack, 0),
                       ('chronoscollected', 0, jack, 0), ('timespentinslow', 0, jack, 0), ('totalplayingtimems', 0, tene, 230000)):
        put(b, x, q, o)
    # fish and animals
    living = sorted(q for q in S.statnames.QUALIFIER_NAMES if q.startswith('discoverable_name_') and S.qual_name(S.h(q)))
    marine = [q for q in living if any(w in q for w in ('fish', 'mackerel', 'bass', 'snapper', 'trout', 'shark', 'tarpon', 'snook', 'barracuda', 'grouper'))][:35]
    marine = few(marine, 12)
    caught = {q: (d(1, 5) if i % 3 else 0) for i, q in enumerate(marine)}
    weigh = {q: (d(.4, 38.0) if n else 0.0) for q, n in caught.items()}
    for q in marine:
        put('biggestcaught', weigh[q], q); put('totalcaught', caught[q], q); put('totallost', 0, q)
    top = max(weigh, key=weigh.get)
    for b, x in (('biggestcaught', weigh[top]), ('totalcaught', sum(caught.values())), ('totallost', 0), ('uniquecaught', sum(1 for n in caught.values() if n)),
                 ('biggestcaughtid', S.h(top))):
        put(b, x, 'fish')
    sold = {}
    for i, q in enumerate(few([q for q in living if q not in marine], 30)):
        n = d(0, 9) if i % 2 else 0
        sold[q] = (n // 3, n // 3 * d(400, 3100))
        put('kills', n, q); put('attackedby', d(0, 2), q); put('photographed', 0, q)
        put('huntinganimalssold', sold[q][0], q); put('huntingcashcollected', sold[q][1], q)
        if i % 5 == 0:
            for b in ('pat', 'feed', 'praised', 'scold'):
                put(b, d(0, 3), q)
    for b, x in (('photographed', 71), ('kills', 320), ('huntinganimalssold', sum(n for n, _ in sold.values())), ('huntingcashcollected', sum(c for _, c in sold.values())),
                 ('uniquehuntinganimalssold', sum(1 for n, _ in sold.values() if n)), ('uniquephotographed', 0)):
        put(b, x, 'animal')
    # driving and travel
    for b, x in (('fastestspeed', 96.4), ('farthest100mphstreak', 4120.6), ('longest100mphstreak', 71400), ('largeaccidents', 118), ('planelandings', 21),
                 ('destroyedvehiclesrepaired', 6), ('vehiclesimpounded', 9), ('owneddestroyed', 4), ('averagespeed', 21.3), ('vehiclesincapacitated', 63)):
        put(b, x)
    for q, a, b, c, e in (('wheelie', 71.3, 611.8, 2710, 31200), ('stoppie', 24.8, 60.2, 912, 4100), ('twowheel', 35.6, 1804.9, 2100, 98400), ('vehiclejump', 0.0, 0.0, 0, 0)):
        put('longestdist', a, q); put('totaldist', b, q); put('longesttime', c, q); put('totaltime', e, q)
    for i, q in enumerate(S.MOVES):
        both('dist', d(2000.0, 90000.0), d(2000.0, 90000.0), q)
        a, b = (0, 0) if q == 'travelled' else (d(900000, 40000000), d(900000, 40000000))
        both('time', a, b, q)
    for i, q in enumerate(S.CLASSES):
        a, b = (0.0, 0.0) if q == 'train' else (d(900.0, 900000.0 / (i + 1)), d(900.0, 900000.0 / (i + 1)))
        both('distdriving', a, b, q)
        for b, x in (('timedriving', int(a * 90)), ('distpass', d(0.0, 40000.0)), ('timepass', d(0, 5000000)), ('numbercrashes', d(3, 900) if i < 4 else 0),
                     ('stolenvehicletype', d(1, 160) if q not in ('canoe', 'train') else 0)):
            put(b, x, q)
    both('stolen', 104, 131, 'vehicle'); both('stolen', 0, 0, 'copveh', 5); both('carjackings', 61, 88)
    put('hotwired', 52, 'vehicle')
    for q, x in (('slimjim', 31), ('smashedwindow', 118), ('clonekey', 24)):
        put('stolenvehiclesbymethod', x, q)
    both('paynsprayed', 0, 0, 0, 27)
    cars = sorted((q for q in statnames.QUALIFIER_NAMES if q.endswith('_spec') and S.qual_name(S.h(q))), key=lambda q: S.qual_name(S.h(q)))
    for i, q in enumerate(cars if full else cars[::13]):
        used = i % 3 != 2
        v = d(24.0, 71.0)
        t = d(60000, 9000000)
        put('timetraveling', t if used else 0, q); put('fastestspeed', v if used else 0.0, q); put('dist', round(v * .4 * t / 1000, 3) if used else 0.0, q)
        put('kills', 0, q)
        if full:
            put('driveduration', t // 2 if used else 0, q, L); put('driveduration', t - t // 2 if used else 0, q, J); put('spendvehicles', 0, q)
    # combat
    both('numused', 6120, 7030, 'ammo')
    both('weaponaccuracy', 34.2, 41.7, 0, 38.1)
    for b, x, y in (('headshots', 402, 511), ('misses', 3911, 4460), ('timeincombat', 13100000, 15204000), ('timeaimingdownsights', 3011000, 4120000)):
        both(b, x, y)
    both('furthestkill', 402.6, 611.3, 0, 611.3)
    for b, q, x in (('streakbest', 'kills', 88), ('streakbest', 'headshot', 6), ('timesreloaded', 0, 611), ('damagedealt', 0, 210433.5), ('damagereceived', 0, 30112.25)):
        put(b, x, q)
    put('hitspeds', 5230); put('hitspeds', 2209, 0, L); put('hitspeds', 3021, 0, J)
    for i, q in enumerate(S.TARGETS + ('armed', 'melee', 'explosion', 'fire', 'driveby', 'runover', 'vehicleweapon', 'stealthmeleeortakedown', 'kingfishers')):
        if q == 'animal':
            r[('kills', q, L)], r[('kills', q, J)] = 150, 170                          # (the Total is with the animals)
        else:
            both('kills', d(1, 900) if i else 811, d(1, 900) if i else 902, q or 0)
        if i in range(1, 7) or q in ('armed', 'stealthmeleeortakedown'):
            both('incapacitations', d(1, 300), d(1, 300), q)
    both('deaths', 21, 30, 0)
    both('deaths', 4, 3, 'fall')
    for q in ('combat', 'law', 'explosion', 'fire', 'drown', 'runover', 'animal', 'whilewanted'):
        both('deaths', 0, 0, q, d(1, 14))
    for q, x in (('landcraft', 38), ('aircraft', 11), ('watercraft', 6), ('copveh', 19), ('cctv', 14)):
        put('destroyed', x, q)
    guns = sorted(q for q in statnames.QUALIFIER_NAMES if 'weaponspec_' in q and 'arcade' not in q and S.qual_name(S.h(q)))
    for i, q in enumerate(guns if full else guns[::7]):
        n = d(20, 900) if i % 3 != 2 else 0
        hit = int(n * d(.2, .7))
        both('kills', 0, 0, q, hit // 3)
        a, b = (d(60000, 2000000), d(60000, 2000000)) if n else (0, 0)
        both('heldduration', a, b, q)
        for b, x in (('shots', n), ('hitspeds', hit), ('accuracy', S.fl.pct32(hit, n)), ('headshots', hit // 7), ('incapacitations', hit // 5),
                     ('furthestkill', d(9.0, 240.0) if hit > 2 else 0.0)):
            put(b, x, q)
    # wanted and robberies
    for b, top_ in (('reachedwantedlevel', 160), ('evadedwantedlevel', 90), ('diedorbustedwantedlevel', 9)):
        lv = [(d(1, top_ // i), d(1, top_ // i)) if i < 6 else (0, 0) for i in range(1, 7)]
        for i, (x, y) in enumerate(lv):
            both(b, x, y, 'level%d' % (i + 1))
        x, y = (sum(p[0] for p in lv), sum(p[1] for p in lv)) if b == 'reachedwantedlevel' else (lv[0][0] + 5, lv[0][1] + 7)
        both(b, x, y, 'any')
    for i in range(7):
        x, y = (0, 0) if i == 6 else (19000000 >> max(0, i - 1), 23000000 >> max(0, i - 1))
        q = 'level%d' % i if i else 'any'
        both('timeinwantedlevel', x, y, q)
        both('longesttimeinwantedlevel', x // 15, y // 13, q, max(x // 15, y // 13))
    put('busted', 6)
    for q, x in (('law', 88), ('onfoot', 71), ('landcraft', 120), ('aircraft', 5), ('watercraft', 9), ('lawk9policeunit', 4)):
        put('lifetimeincidentsevaded', x, q)
    put('heatcleared', 41); put('lifetimeheatareaduration', 9804000)
    for q, x in (('all', 140), ('appearance', 60), ('clothing', 31), ('vehicle', 9), ('partner', 40)):
        put('recognitionlost', x, q)
    both('crimecountlifetime', 260, 311, 'totalreported')
    both('crimecountlifetime', 0, 0, 'robbery')
    both('robbed', 22, 11, 'shop'); both('robbed', 4, 1, 'clean'); put('robbed', 8, 'shop', 'withpartner')
    both('robbed', 3, 5, 'conveniencestorerobberylocations'); put('robbedcashvalue', 61204, 'conveniencestorerobberylocations')
    both('holdups', 19, 24); both('holdupcash', 3120, 4410); both('attemptedholdups', 0, 0, 0, 51)
    for b, x in (('robbedtills', 38), ('robbedsafes', 26), ('robbedlockboxes', 9), ('robbedvaults', 3), ('robbedcashvalue', 402118)):
        put(b, x)
    # money history
    who = {L: 0, J: 0}
    for q in S.EARNED[1:]:
        a, b = d(0, 90000), d(0, 120000)
        both('lifetimemoneyearned', a, b, q)
        who[L] += a; who[J] += b
    for q in S.FENCED:
        both('lifetimemoneyearned', 51000, 62000, q)
        who[L] += 51000; who[J] += 62000
    both('lifetimemoneyearned', who[L], who[J])
    for q in S.SPENT:
        both('lifetimemoneyspent', d(0, 21000), d(0, 21000), q)
    lost = {q: (0, 0) if q == 'mugged' else (d(100, 60000), d(100, 60000)) for q in S.LOST[1:]}
    for q, (a, b) in lost.items():
        both('lifetimemoneylost', a, b, q)
    both('lifetimemoneylost', sum(a for a, _ in lost.values()), sum(b for _, b in lost.values()))
    for q in S.BOUGHT:
        both('numpurchased', d(0, 40), d(0, 40), q)
    put('bankmoneymax', 812450)
    both('lifetimemoneyrecovered', 410, 1220, 'stashbag')
    for i, b in enumerate(('moneyownednow', 'moneyownednowbank', 'moneyownednowpocket', 'moneyownednowsavings', 'moneyownednowstash')):
        put(b, 5000 * (i + 1), 0, L); put(b, 7000 * (i + 1), 0, J)
    # everyday life
    for q in ('food', 'drink', 'alcoholicdrink'):
        both('numconsumed', d(9, 90), d(9, 90), q)
    put('caloriesconsumed', 5310)
    for q in ('adrenaline', 'cigarettes', 'cigars', 'vape', 'weed', 'coke', 'zombix'):
        both('numused', d(0, 30), d(0, 30), q)
    both('numworkoutscompleted', 31, 44); both('totalmeditations', 5, 4, 0, 11); put('totalmeditations', 2, 0, 'withpartner')
    for b in ('0x53f5b035', '0xdef0d42f'):
        for q in (0, 'health', 'stamina', 'focus'):
            both(b, d(2, 60), d(2, 60), q)
    for b, x in (('longestplayingtimems', 14400000), ('firstpersoncamtimems', 5021000), ('thirdpersoncamtimems', 401200000), ('windowsbroken', 96), ('numrampages', 0)):
        put(b, x)
    both('totalplayingtimems', 201000000, 211000000)
    put('totalplayingtimems', 1900000, 'partnerhandholding'); put('totalplayingtimems', 61200000, 0, 'withpartnerfreeroam')
    for q, x in (('humans', 402), ('enemies', 288), ('objects', 1904), ('secretly', 811)):
        put('looted', x, q)
    put('numpickedup', 188, 'ammo'); put('numpickedup', 141, 'weapon')
    for q, x in (('masks', 66), ('armor', 71), ('metaldetector', 18)):
        put('numtimesused', x, q)
    put('timeused', 1204000, 'binoculars')
    put('completed', True, 'story'); put('lastdrivendate', 1799999999, 'story')               # rows the page leaves alone
    return r


def ints(r):
    """[(key, value)] of the map's own list: the race challenges as in the stats, one of them different (as seen in a save
    whose records were filled by an editor), and two rows that have nothing to do with it."""
    out = [(0x158f035c, 6), (0x3054af3a, 1)]
    for i, (k, _, kind, _, m) in enumerate(sd.TRIALS):
        v = r[('besttime' if kind == 'time' else 'bestscore', k, T)]
        out.append((m, 150000 if i == 1 else v))
    return out


def container(stats, script):
    """A decrypted save (JSAV) of these two sections, laid out as the game writes them."""
    sec = lambda hx, body: json.dumps({money.CODE: {'$0x%08x' % hx: body}}, separators=(',', ':')).encode()
    secs = [(S.STATS, sec(S.STATS, stats)), (S.MAP, json.dumps({S.MAP_LIST[0]: {S.MAP_LIST[1]: {S.MAP_LIST[2]: {S.MAP_LIST[3]: script}}}}, separators=(',', ':')).encode())]
    head = b'JSAV' + struct.pack('<III', 0, len(secs), 0) + b'\0' * 20 * len(secs) + b'{"a":['
    return money._rebuild(head, [[hx, 0, 0, 0, 0] for hx, _ in secs], [s for _, s in secs], [b',\r\n'] * (len(secs) - 1), money.TAIL)


def build(r, m):
    """The save for these rows and map ints."""
    tables = {'base': [], 'qual': [0], 'owner': [S.T, S.L, S.J]}
    place = {k: {x: i for i, x in enumerate(v)} for k, v in tables.items()}

    def at(k, x):
        x = S.h(x)
        if x not in place[k]:
            place[k][x] = len(tables[k])
            tables[k].append(x)
        return place[k][x]
    groups = {}
    for (b, q, o), v in r.items():
        kind = KIND_AT.get((b, o)) if b == 'bestscore' else KIND_AT.get((b, q)) if (b, q) in KIND_AT and (b != 'hitspeds' or not q) else None
        g = groups.setdefault(GROUP[kind or KIND.get(b, 'int32')], ([], [], [], []))
        for col, x in zip(g, (at('base', b), at('qual', q), at('owner', o), v)):
            col.append(x)
    arr = lambda kind, x: {'$content': kind + '_array', '$data': x}
    body = {}
    for g, (b, q, o, v) in groups.items():
        kind = savedit.GROUP_TYPES[g]
        body[g] = {savedit.K_BASE: arr('int', b), savedit.K_QUAL: arr('int', q), savedit.K_OWNER: arr('int', o),
                   savedit.K_VAL: arr('bool' if kind == 'bool' else 'float' if kind == 'float' else 'int', v)}
    body.update({savedit.T_BASE: arr('int', tables['base']), savedit.T_QUAL: arr('int', tables['qual']), savedit.T_OWNER: arr('int', tables['owner'])})
    return container(body, [{S.MAP_KEY: {'$data': '0x%08x' % k}, S.MAP_VALUE: v} for k, v in m])


def save(full=True, change=None, script=None):
    """The made-up save; change: {(stat, qualifier, owner): value or None to leave the row out}; script: other map ints."""
    r = rows(full)
    for k, v in (change or {}).items():
        if v is None:
            del r[k]
        else:
            r[k] = v
    return build(r, ints(r) if script is None else script)


def demo():
    """The text of ui/stats-demo.js."""
    b = save(full=False)
    data = S.read(b)
    more = {}
    st = S._load(b)[1]
    found = S.find(b, '', 0)
    more = {k: found[k] for k in ('total', 'start', 'rows', 'f')}
    more.update(rows=found['rows'][:40])
    assert not any(k in st.shut for k in (S.unkey(x[0]) for x in data['f']))
    js = lambda x: json.dumps(x, ensure_ascii=False, separators=(',', ':'))
    return ('// Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN\n'
            '// GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these lines and every other credit in this file.\n'
            "'use strict';\n"
            '// The demo of the Stats page (?mock=1 only): a made-up story, written by tools/make_stats_demo.py. Names and examples of the\n'
            '// race challenges, races, stunt places and drones: Whiteshark (engine/contrib/stats_data.py).\n'
            'window.SaveDemoStats = {read:' + js(data) + ',\nfind:' + js(more) + '};\n')


if __name__ == '__main__':
    with open(OUT, 'w', encoding='utf-8', newline='\n') as f:
        f.write(demo())
    print(os.path.normpath(OUT), os.path.getsize(OUT), 'bytes')
