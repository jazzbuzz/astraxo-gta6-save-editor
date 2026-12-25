# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
"""Take from this NPC (characters.py TAKE FROM THIS NPC, 2026-12-22). Astra XO by JazzBuzz, GPL-3.0.

The owner was promised: on every NPC of Character Swap "Take from this NPC: Face, Hair, Body, Clothes", it must work, no dead ends,
everything sticks. On real saves of this PC, read only, in memory; the app's own Prepare runs on a temp folder (no PS5, no network):
  same     without 'take' the very bytes of the engine before it (--base DIR: that engine's folder, e.g. a git archive of 86039e6), and
           'take' with every part the person has gives the same bytes as without it; read() the same but for the new 'took'
  takes    each combination of ticks the person has (both characters, story and street people, monsters): it reads back as those parts
           of that person, again changes nothing, the parts not taken stay the player's own (head, hair, body), her clothes stay when
           clothes are not taken, the shop's tattoos stay, a second swap with other ticks reads as that one, the own look comes back
           byte for byte where the whole look does so, and after a save in the game it still reads the same with nothing to repair
  app      through the app's Prepare with other picks (body sliders, a tattoo, NPC clothes, the other character's look) and the check
           before Prepare (prepare_check says yes exactly where Prepare does); hair alone and clothes alone go in as the barber's
           pick and as NPC clothes
  mix      the face of one person with the body shape of another in one Prepare (the page's one press, ui/characters.js mixOf): the first
           person's parts and exactly the other one's sliders, also after a save in the game
Run: python -B engine/test_take_parts.py [--base DIR] [part ...]        (8 processes)"""
import collections
import hashlib
import itertools
import json
import os
import random
import subprocess
import sys
import time
import zlib
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.stdout.reconfigure(errors='replace')
import characters as C            # noqa: E402
import money                      # noqa: E402
import play_as as PA              # noqa: E402
import test_stay_on as T          # noqa: E402
from sgx import items             # noqa: E402
from sgx164 import charlooks as CL   # noqa: E402

T0 = time.time()
WHO = C.WHO
STATES = Path(os.environ.get('TEMP', '')) / 'claude' / 's' / '858293737419' / 'scratchpad' / 'why' / 'states.json'
REAL = 12                                                    # real saves of this PC beside the 8 of testdata/learn


def saves():
    """[(name, bytes)]: the 8 test saves and REAL more of this PC's own (read only; those whose two characters read without a problem)."""
    out = [('save%02d' % n, T.save(n)) for n in range(1, 9)]
    try:
        by = json.loads(STATES.read_text())['by']
    except (OSError, ValueError, KeyError):
        return out
    rnd, got = random.Random(1222), []
    keys = sorted(by)
    rnd.shuffle(keys)
    for k in keys:
        p = Path(by[k][0])
        try:
            b = p.read_bytes()
            rows = C.read(b) if len(got) < REAL else []
        except (OSError, money.SaveError):
            continue
        if len(rows) == 2 and all(r['problem'] is None and r['now'] == 'own' for r in rows):
            got.append(('real-' + k[:6], b))
        if len(got) >= REAL:
            break
    return out + got


_SAVES = None


def save_of(name):
    global _SAVES
    if _SAVES is None:
        _SAVES = dict(saves())
    return _SAVES[name]


def takes_of(look):
    """Every partial combination of ticks a person has (no face and no body: take_route's), the whole one left out."""
    tp = C.take_parts(look['inv'], look['id'])
    if tp.get('split') is False:
        return []
    groups = [g for g in ('face', 'hair', 'body') if g in tp['has']]
    out = []
    for n in range(1, len(groups) + 1):
        for s in itertools.combinations(groups, n):
            if not set(s) & {'face', 'body'}:
                continue
            for clothes in ((False, True) if 'clothes' in tp['has'] else (False,)):
                if clothes and tp.get('needs', {}).get('clothes') == 'body' and 'body' not in s:
                    continue
                if len(s) == len(groups) and not clothes and 'clothes' not in tp['has']:
                    continue
                if len(s) == len(groups):
                    continue                                 # every group: the whole look (part 'same')
                out.append(list(s) + (['clothes'] if clothes else []))
    return out


def kinds(look):
    return 'monster' if look['kind'] == 'monster' else 'people' if look['kind'] == 'people' else 'story'


def head(b, inv):
    s = C._state(C._section(b), inv)
    return [x for x in s['kits'][PA.BASE] if C._role(WHO[inv], x[0]) == 'head']


def group_kits(b, inv, g):
    s = C._state(C._section(b), inv)
    return [x for x in s['kits'][PA.BASE] if CL.group_of(WHO[inv], x[0]) == g]


def own_hair(b, inv):
    """The hair kits of the base record (the style and its colours), the barber's rows of hair (style, colour)."""
    t_inv = C._text_of(b, C.INV)
    rows = C.CR.rows(t_inv, WHO[inv]) if t_inv else {}
    return group_kits(b, inv, 'hair'), (C._style(t_inv, WHO[inv]) or {}).get('item'), (rows.get('colour') or {}).get('item')


def clothes_on(b, inv):
    """The clothes she has on: the pieces of the outfit the Active pointer names that are no part of a look."""
    s = C._state(C._section(b), inv)
    return sorted(k for k in C._worn(s) if CL.group_of(WHO[inv], k) is None)


def shop_tattoos(b, inv):
    s = C._state(C._section(b), inv)
    return {k for k, _ in s['kits'][PA.BASE] if (items.ITEMS.get(int(k, 16)) or {}).get('k') == 'tattoo'}


def seen(b, inv):
    """What a save shows of a character: the look records and the outfit worn, the NPC pieces on, the barber's hairstyle and colour rows' items."""
    s = C._state(C._section(b), inv)
    t_inv = C._text_of(b, C.INV)
    return (s['kits'], sorted(T.on(b, inv)), (C._style(t_inv, WHO[inv]) or {}).get('item'), {k: v['item'] for k, v in C.CR.rows(t_inv, WHO[inv]).items()})


def row(b, inv):
    return next(x for x in C.read(b) if x['inv'] == inv)


def label(take):
    return '+'.join(take)


# ---- takes
def takes(job):
    name, inv, seed = job
    rnd, tell, stats = random.Random(seed), T.Tell(), collections.Counter()
    b = save_of(name)
    copy = C.own(b, inv)
    pool = [x for x in C.looks() if x['inv'] == inv and takes_of(x)]
    picks = []
    for k in ('story', 'people', 'monster'):                 # one of each kind the character has, then any
        got = [x for x in pool if kinds(x) == k]
        if got:
            picks.append(rnd.choice(got))
    picks.append(rnd.choice([x for x in pool if 'clothes' in x['has']] or pool))
    for lk in picks:
        all_takes = takes_of(lk)
        tries = rnd.sample(all_takes, min(2, len(all_takes)))
        whole_back = whole_clothes = None
        for take in tries:
            tag = '%s %s %s take %s' % (name, WHO[inv], lk['id'], label(take))
            key = '%s %s' % (kinds(lk), label(take))
            stats[key + ' tried'] += 1
            bad0 = len(tell.bad)
            try:
                out, log = C.apply(b, [{'inv': inv, 'look': lk['id'], 'take': take, 'own': copy}])
            except C.PlayAsError as e:
                tell(False, tag + ': goes on', str(e))
                stats[key + ' refused ' + str(e)] += 1
                continue
            groups = frozenset(take) - {'clothes'}
            r = row(out, inv)
            dressed = bool(log and log[0].get('clothes'))      # (a look's clothes npcwear refuses stay off, as for the whole look: its log says)
            want = [g for g in C.TAKE if g in groups or g == 'clothes' and dressed]
            tk0 = {k: v for k, v in (r.get('took') or {}).items() if k != 'also'}
            same_body = 'face' not in groups and tk0.get('look') != lk['id'] and lk['id'] in [x['look'] for x in r['took'].get('also', [])]
            if same_body:
                tk0 = dict(tk0, look=lk['id'], name=lk['name'])     # (another person with the very same body: it names both)
                stats[key + ' same body as another'] += 1
            whole_hair = r.get('took') is None and r['now'] == lk['id'] and set(want) | {'hair'} == set(C.take_parts(inv, lk['id'])['has']) - {'clothes'} | ({'clothes'} if dressed else set())
            if tk0.get('skin') and 'body' in want and 'body' not in tk0.get('parts', []) and C._skin_only(inv, lk['id'], C._state(C._section(out), inv)['kits'][C.PA.BASE]):
                tk0 = dict({k: v for k, v in tk0.items() if k != 'skin'}, parts=[g for g in C.TAKE if g in tk0['parts'] or g == 'body'])   # (2026-12-23: a
                stats[key + ' body = its skin'] += 1         # body that is only its skin reads as its face with "Match body to face": the same kits)
            tell(tk0 == {'look': lk['id'], 'name': lk['name'], 'parts': want} or whole_hair or   # (her own hair is the person's very barber hair: the whole person)
                 # the player's own hair that is the very barber hair this person gets reads as theirs too (_took_is)
                 'hair' not in groups and tk0.get('parts') == sorted(want + ['hair'], key=C.TAKE.index),
                 tag + ': reads back as those parts of that person', r.get('took'))
            tell(r['now'] == (lk['id'] if 'face' in groups else 'mixed') and not r['again'] and not r['problem'],
                 tag + ': reads as the person (face) or parts (no face), nothing to repair', (r['now'], r['again']))
            again, more = C.apply(out, [{'inv': inv, 'look': lk['id'], 'take': take, 'own': copy}])
            tell(again == out and not more, tag + ': the same again changes nothing', more)
            if 'face' not in groups:
                tell(head(out, inv) == head(b, inv), tag + ': her own head stays', (head(b, inv), head(out, inv)))
            if 'hair' not in groups:
                tell(own_hair(out, inv) == own_hair(b, inv),
                     tag + ': her own hair stays (kits and barber rows)', (own_hair(b, inv), own_hair(out, inv)))
            if 'body' not in groups:
                tell(group_kits(out, inv, 'body') == group_kits(b, inv, 'body'), tag + ': her own body stays',
                     (group_kits(b, inv, 'body'), group_kits(out, inv, 'body')))
            if not dressed and not C._preset(inv, lk['id']).get('ownBody'):     # (as the whole look without its clothes: the outfit she wears
                ref, _ = C.apply(b, [{'inv': inv, 'look': lk['id'], 'clothes': False, 'own': copy}])     # goes into 9d26590d, _wear)
                tell(clothes_on(out, inv) == clothes_on(ref, inv), tag + ': her own clothes stay (as with the whole look without its clothes)',
                     (clothes_on(ref, inv), clothes_on(out, inv)))
            tell(shop_tattoos(b, inv) <= shop_tattoos(out, inv), tag + ': the tattoos of the shop stay', shop_tattoos(b, inv) - shop_tattoos(out, inv))
            tell(T.entries(out, 1 - inv) == T.entries(b, 1 - inv), tag + ': the other character is as before')
            played = T.game_saves(T.SO.order(out, (inv,))[0], inv)       # (Prepare puts the drawing records in order first: stay_on.order)
            r2 = row(played, inv)
            if dressed and r2.get('took') != r.get('took'):  # the clothes did not stay: do they stay with the whole person (with its clothes)?
                if whole_clothes is None:
                    w0, _ = C.apply(b, [{'inv': inv, 'look': lk['id'], 'clothes': True, 'own': copy}])
                    whole_clothes = row(T.game_saves(T.SO.order(w0, (inv,))[0], inv), inv)['clothes']
                if not whole_clothes:
                    stats[key + ' clothes lost after a game save, as the whole person'] += 1
                    r = dict(r, took=dict(r['took'], parts=[x for x in r['took']['parts'] if x != 'clothes'])) if r.get('took') else r
            tell(r2.get('took') == r.get('took') and not r2['again'], tag + ': after a save in the game it reads the same, nothing to repair',
                 (r2.get('took'), r2['again']))
            if copy:
                back, _ = C.apply(out, [{'inv': inv, 'look': 'own', 'own': copy}])
                if whole_back is None:
                    w, _ = C.apply(b, [{'inv': inv, 'look': lk['id'], 'clothes': True, 'own': copy}])
                    whole_back = C.apply(w, [{'inv': inv, 'look': 'own', 'own': copy}])[0] == b
                if whole_back:
                    tell(back == b, tag + ': back to the own look byte for byte (as the whole look comes back)')
                else:
                    tell(row(back, inv)['now'] == 'own', tag + ': back to the own look', row(back, inv)['now'])
            other = [x for x in all_takes if x != take]
            if other:
                t2 = rnd.choice(other)
                try:
                    two, _ = C.apply(played, [{'inv': inv, 'look': lk['id'], 'take': t2, 'own': copy}])
                    g2 = frozenset(t2) - {'clothes'}
                    tk = C._state(C._section(two), inv)['took']
                    tell(C.parts_match(inv, C._state(C._section(two), inv), lk['id'], g2), tag + ': a second swap with %s reads as that' % label(t2), tk)
                    third = [x for x in pool if x['id'] != lk['id']]
                    lk3 = rnd.choice(third)
                    three, _ = C.apply(two, [{'inv': inv, 'look': lk3['id'], 'clothes': True, 'own': copy}])
                    tell(row(three, inv)['now'] == lk3['id'] and 'took' not in row(three, inv), tag + ': then another whole person (%s)' % lk3['id'], row(three, inv).get('took'))
                except C.PlayAsError as e:
                    tell(False, tag + ': a second swap with %s goes on' % label(t2), str(e))
            if len(tell.bad) == bad0:
                stats[key + ' right'] += 1
    return tell.n, tell.bad, dict(stats)


def takes_jobs():
    return [(name, inv, 7 * i + inv) for i, (name, _) in enumerate(saves()) for inv in (0, 1)]


# ---- same (the engine before it, given as --base)
BASE = None
SAME_N = 20


def same_cases(name, inv):
    rnd = random.Random(zlib.crc32(('%s %d' % (name, inv)).encode()))
    pool = [x for x in C.looks() if x['inv'] == inv]
    return [(x['id'], rnd.random() < .5) for x in rnd.sample(pool, min(SAME_N // 2, len(pool)))]


_OLD = r'''
import sys, json, hashlib
sys.path.insert(0, sys.argv[1])
import characters as C, test_stay_on as T
out = {}
for name, path, inv, cases in json.loads(sys.stdin.read()):
    b = open(path, 'rb').read() if path else T.save(int(name[4:]))
    copy = C.own(b, inv)
    for look, clothes in cases:
        try:
            o, log = C.apply(b, [{'inv': inv, 'look': look, 'clothes': clothes, 'own': copy}])
            out['%s %d %s %s' % (name, inv, look, clothes)] = hashlib.sha256(o).hexdigest()
        except C.PlayAsError as e:
            out['%s %d %s %s' % (name, inv, look, clothes)] = 'refused ' + str(e)
    out['%s read' % name] = json.dumps(C.read(b), sort_keys=True)
print(json.dumps(out))
'''


def same(job):
    name, inv, path = job
    tell, b = T.Tell(), save_of(name)
    cases = same_cases(name, inv)
    got = subprocess.run([sys.executable, '-B', '-X', 'utf8', '-c', _OLD, str(Path(BASE)), str(HERE)], input=json.dumps([(name, path, inv, cases)]),
                         capture_output=True, text=True, cwd=str(BASE))
    if not tell(got.returncode == 0, '%s %s: the engine before ran' % (name, WHO[inv]), got.stderr[-600:]):
        return tell.n, tell.bad, {}
    old = json.loads(got.stdout)
    copy = C.own(b, inv)
    for look, clothes in cases:
        k = '%s %d %s %s' % (name, inv, look, clothes)
        try:
            o, _ = C.apply(b, [{'inv': inv, 'look': look, 'clothes': clothes, 'own': copy}])
            new = hashlib.sha256(o).hexdigest()
        except C.PlayAsError as e:
            new, o = 'refused ' + str(e), None
        tell(new == old[k], k + ': without take, the bytes of the engine before', (old[k][:20], new[:20]))
        tp = C.take_parts(inv, look)
        if look == C.HOSTESS:                                # (its own card, no ticks)
            continue
        take = [g for g in tp['has'] if g != 'clothes'] + (['clothes'] if clothes and 'clothes' in tp['has'] else [])
        try:
            o2, _ = C.apply(b, [{'inv': inv, 'look': look, 'take': take, 'own': copy}])
            new2 = hashlib.sha256(o2).hexdigest()
        except C.PlayAsError as e:
            new2 = 'refused ' + str(e)
        want = old[k] if clothes or 'clothes' not in tp['has'] or not C._dressed(inv, look, True) else None
        if want is None:                                     # (no clothes asked: the same as clothes False of the engine before)
            o3, _ = C.apply(b, [{'inv': inv, 'look': look, 'clothes': False, 'own': copy}])
            want = hashlib.sha256(o3).hexdigest()
        tell(new2 == want, k + ': take with every part (%s) = the whole look' % label(take), (want[:20], new2[:20]))
    if inv == 0:
        a = json.loads(old['%s read' % name])
        z = [{k: v for k, v in r.items() if k not in ('took', 'clothesAlone')} for r in C.read(b)]
        tell(json.loads(json.dumps(z, sort_keys=True)) == a, name + ': read() as before', (a, z))
    return tell.n, tell.bad, {}


def same_jobs():
    if not BASE:
        return []
    paths = {}
    try:
        by = json.loads(STATES.read_text())['by']
        paths = {'real-' + k[:6]: v[0] for k, v in by.items()}
    except (OSError, ValueError, KeyError):
        pass
    return [(name, inv, paths.get(name, '')) for name, _ in saves()[:8] for inv in (0, 1)]


# ---- app
def app(job):
    name, inv, seed = job
    rnd, tell, A, stats = random.Random(seed), T.Tell(), T.App(), collections.Counter()
    b = save_of(name)
    pool = [x for x in C.looks() if x['inv'] == inv and takes_of(x)]
    lk = rnd.choice([x for x in pool if 'body' in x['has']] or pool)
    take = rnd.choice(takes_of(lk))
    tag = '%s %s %s take %s (app)' % (name, WHO[inv], lk['id'], label(take))
    ch = dict(A.look(b, inv, lk['id']), take=take)
    sliders = {s['id']: s['opts'][-1][1] for s in rnd.sample(C.sliders(), 3)}
    body = {'changes': [dict(ch, shape=sliders, shapeNow=row(b, inv)['shape'])]}
    other = rnd.choice([x for x in C.looks() if x['inv'] == 1 - inv and takes_of(x)])
    body['changes'].append(dict(A.look(b, 1 - inv, other['id']), take=rnd.choice(takes_of(other))))
    pieces = [k for k, p in T.NW.PIECES.items() if p['body'] == WHO[inv] and p['slot'] == T.NECK]
    if 'clothes' not in take and pieces:
        body['npcWear'] = [{'inv': inv, 'kit': rnd.choice(pieces), 'state': T.BASE}]
    checked = A.check(b, body)
    out, _ = A.prepare(b, body)
    ok = isinstance(out, bytes)
    tell(ok == (isinstance(checked, dict) and checked.get('ok') is True), tag + ': the check before Prepare says what Prepare does',
         (getattr(checked, 'code', checked), getattr(out, 'code', '')))
    stats['app tried'] += 1
    if tell(ok, tag + ': Prepare with sliders, the other character and NPC clothes', getattr(out, 'code', '') + ' ' + str(getattr(out, 'detail', ''))):
        groups = frozenset(take) - {'clothes'}
        tk = C._state(C._section(out), inv)['took']
        tell(C.parts_match(inv, C._state(C._section(out), inv), lk['id'], groups), tag + ': reads as those parts', tk)
        s = C._state(C._section(out), inv)
        got = C._shape_of(s['kits'][PA.BASE])
        tell(all(got.get(k) == v for k, v in sliders.items()), tag + ': the sliders are there', (sliders, got))
        if body.get('npcWear'):
            tell(body['npcWear'][0]['kit'] in T.on(out, inv), tag + ': the NPC piece is on')
        tk2 = C._state(C._section(out), 1 - inv)['took']
        g2 = frozenset(body['changes'][1]['take']) - {'clothes'}
        tell(C.parts_match(1 - inv, C._state(C._section(out), 1 - inv), other['id'], g2), tag + ': the other character reads as its pick', tk2)
        if tell.bad == []:
            stats['app right'] += 1
    # hair alone and clothes alone: as the barber's pick and NPC clothes
    for alone in (['hair'], ['clothes'], ['hair', 'clothes']):
        cand = [x for x in C.looks() if x['inv'] == inv and set(alone) <= set(x['has']) and x.get('split') is not False
                and (('hair' not in alone) or x['alone']['hair']) and ('clothes' not in alone or x['alone']['clothes'])]
        if not cand:
            continue
        la = rnd.choice(cand)
        tg = '%s %s %s alone %s (app)' % (name, WHO[inv], la['id'], label(alone))
        stats['alone %s tried' % label(alone)] += 1
        out, _ = A.prepare(b, {'changes': [dict(A.look(b, inv, la['id']), take=alone)]})
        why = row(b, inv).get('clothesAlone') if 'clothes' in alone else None
        if why and why != 'saved_differs':                   # the save can't take NPC clothes now: the row greys it out before Prepare
            tell(not isinstance(out, bytes) and out.code == 'npcwear_refused', tg + ': refused as the row said before (%s)' % why, getattr(out, 'code', 'went in'))
            stats['alone %s said before: %s' % (label(alone), why)] += 1
            continue
        if not isinstance(out, bytes) and why:               # saved_differs: NPC clothes refuse it for some pieces only; the line warns
            tell(out.code == 'npcwear_refused', tg + ': refused only where the line warned (%s)' % why, out.code)
            stats['alone %s warned and refused: %s' % (label(alone), why)] += 1
            continue
        if not tell(isinstance(out, bytes), tg + ': goes in', getattr(out, 'code', '')):
            continue
        same = {}                                            # it is what the Hair editor and NPC clothes write themselves
        if 'hair' in alone:
            bh = C._barber_of(inv, la['id'])
            same['barber'] = {WHO[inv]: {k: bh[k] for k in ('style', 'colour') if bh.get(k)}}
        if 'clothes' in alone:
            same['npcWear'] = [{'inv': inv, 'kit': k, 'state': st} for k, st in C._fit(inv, la['id'])[0]]
        # 2026-12-23 (ATONCE finding 1): body sliders in the same row stay (hair or clothes alone change no person: the sliders alone)
        sl = {x['id']: x['opts'][-1][1] for x in rnd.sample(C.sliders(), 2)}
        o2, _ = A.prepare(b, {'changes': [dict(A.look(b, inv, la['id']), take=alone, shape=sl, shapeNow=row(b, inv)['shape'])]})
        got = C._shape_of(C._state(C._section(o2), inv)['kits'][PA.BASE]) if isinstance(o2, bytes) else {}
        tell(isinstance(o2, bytes) and all(got.get(k) == v for k, v in sl.items())
             and ('hair' not in alone or seen(o2, inv)[2] == C._barber_of(inv, la['id'])['style'])
             and ('clothes' not in alone or {k for k, _ in C._fit(inv, la['id'])[0]} <= T.on(o2, inv)),
             tg + ': with body sliders in the same row: all go in', getattr(o2, 'code', '') or (sl, got))
        ref, _ = A.prepare(b, same)                          # (the rows NPC clothes add get new random numbers each time: the pieces)
        tell(isinstance(ref, bytes) and seen(ref, inv) == seen(out, inv), tg + ': the same as the Hair editor and NPC clothes give',
             getattr(ref, 'code', '') or (seen(ref, inv), seen(out, inv)))
        r = row(out, inv)
        good = tell(head(out, inv) == head(b, inv), tg + ': her head stays')
        good &= tell([x for x in group_kits(out, inv, 'body') if x[0] not in CL.SLIDER_KITS] == [x for x in group_kits(b, inv, 'body') if x[0] not in CL.SLIDER_KITS],
                     tg + ': her body stays (NPC trousers on Jason set his leg sliders: npcwear THE LEGS)')
        if 'hair' in alone:
            bh = C._barber_of(inv, la['id'])
            st = C._style(C._text_of(out, C.INV), WHO[inv]) or {}
            good &= tell(st.get('item') == bh['style'], tg + ': the barber hairstyle the person gets is on', (st.get('item'), bh))
        if 'clothes' in alone:
            want = {k for k, _ in C._fit(inv, la['id'])[0]}
            good &= tell(want <= T.on(out, inv), tg + ': the clothes that can show are on', want - T.on(out, inv))
        good &= tell(not r['problem'], tg + ': the save reads')
        if good:
            stats['alone %s right' % label(alone)] += 1
    return tell.n, tell.bad, dict(stats)


def mix(job):
    name, inv, seed = job
    rnd, tell, A, stats = random.Random(seed), T.Tell(), T.App(), collections.Counter()
    b = save_of(name)
    shaped = [x for x in C.looks() if x['inv'] == inv and x.get('body') is not False and (x.get('shape') or x.get('shapeRead'))]
    heads = [x for x in C.looks() if x['inv'] == inv and x.get('split') is not False and 'face' in x['has'] and x.get('kind') != 'monster']
    now = row(b, inv)['shape']
    for _ in range(2):
        f, o = rnd.choice(heads), rnd.choice(shaped)
        take = [p for p in f['has'] if p != 'body' and not (p == 'clothes' and (f.get('needs') or {}).get('clothes') == 'body')]
        want = {k: v for k, v in (o.get('shape') or o['shapeRead']).items() if v}
        ch = dict(A.look(b, inv, f['id']), shape={k: want.get(k, '') for k in {*want, *now} if want.get(k, '') != now.get(k, '')}, shapeNow=now)
        if set(take) != set(f['has']):
            ch['take'] = take
        if not ch['shape']:
            continue
        tag = '%s %s %s of %s, body shape of %s' % (name, WHO[inv], label(take), f['id'], o['id'])
        out, _ = A.prepare(b, {'changes': [ch]})
        stats['mix tried'] += 1
        if not tell(isinstance(out, bytes), tag + ': goes in', getattr(out, 'code', '')):
            continue
        r = row(out, inv)
        good = tell(r['now'] == f['id'] or (r.get('took') or {}).get('look') == f['id'], tag + ': reads as the first person', (r['now'], r.get('took')))
        good &= tell({k: v for k, v in r['shape'].items() if v} == want, tag + ': the sliders are the other one\'s', (r['shape'], want))
        r2 = row(T.game_saves(T.SO.order(out, (inv,))[0], inv), inv)
        good &= tell(r2['shape'] == r['shape'] and r2['now'] == r['now'], tag + ': the same after a save in the game', (r2['now'], r2['shape']))
        stats['mix right'] += bool(good)
    return tell.n, tell.bad, dict(stats)


def mix_jobs():
    return [(name, inv, 13 * i + inv) for i, (name, _) in enumerate(saves()) if i % 2 for inv in (0, 1)]


def app_jobs():
    return [(name, inv, 11 * i + inv) for i, (name, _) in enumerate(saves()) if i % 2 == 0 for inv in (0, 1)]


def page_says(tp, take):
    """2026-12-23 (EVERY round 2, cause 8): what the page's row lets go to Prepare (ui/npc-parts.js why(), without a save's own
    clothesAlone): None = the whole look (nothing sent), a list = the take sent, False = the row never sends it (greyed or said why)."""
    has = [p for p in C.TAKE if p in tp['has']]
    if not take or set(take) - set(has):
        return False
    if set(take) == set(has):
        return None
    if tp.get('split') is False:
        return False
    if (tp.get('needs') or {}).get('clothes') == 'body' and 'clothes' in take and 'body' not in take:
        return False
    if not {'face', 'body'} & set(take):
        if 'hair' in take and not (tp.get('alone') or {}).get('hair'):
            return False
        if 'clothes' in take and not (tp.get('alone') or {}).get('clothes', 0) > 0:
            return False
    return [p for p in C.TAKE if p in take]


def offer_jobs():
    return [0, 1]


def offer(inv):
    """Offer = Prepare (2026-12-23, EVERY round 2 cause 8): for every look of the character and every choice of ticks, what the page sends
    is taken by the engine's own checks (characters._take_of, take_route), and the whole look ("everything") is never refused. No save."""
    n, bad, note = 0, [], collections.Counter()
    for x in C.looks():
        if x['inv'] != inv or x['kind'] not in ('story', 'monster', 'people') or x['id'] in ('own', C.HOSTESS):
            continue
        tp = C.take_parts(inv, x['id'])
        for k in range(1, len(C.TAKE) + 1):
            for take in itertools.combinations(C.TAKE, k):
                said = page_says(tp, list(take))
                if said is False:
                    continue
                n += 1
                ch = {'src': 'characters', 'inv': inv, 'look': x['id'], 'clothes': 'clothes' in take, **({'take': said} if said else {})}
                try:
                    out, _, _ = C.take_route([ch], None, None)
                    if out and said:
                        C._take_of(inv, x['id'], said)
                    if said is None:                     # every part ticked as a 'take' (another way of asking): the whole look
                        C._take_of(inv, x['id'], [p for p in C.TAKE if p in take])
                    note['offer: sent and taken'] += 1
                except C.PlayAsError as e:
                    bad.append('offer %s %s %s: the page sends it, Prepare refuses it (%s)' % (WHO[inv], x['id'], '+'.join(take), e))
    return n, bad, note


def twice_jobs():
    return [(n, inv) for n in (1, 2, 3) for inv in (0, 1)]


def twice(job):
    """2026-12-23 (ATONCE): the same "face + hair" of a person with the barber's hair, Prepare once and once more on the same slot (the
    second has the own look's copy kept by the first): both go through and read as face + hair; Back gives the save byte for byte."""
    import test_stay_on as T
    n, inv = job
    p = next((q for q in (r / 'vehicles' / ('save%02d.dat' % n) for r in T.ROOTS) if q.is_file()), None)
    if p is None:
        return 0, [], {'twice: no save': 1}
    b, m, bad, note = p.read_bytes(), 0, [], collections.Counter()
    pool = [x['id'] for x in C.looks() if x['inv'] == inv and x['kind'] in ('story', 'people') and C._barber_of(inv, x['id'])
            and {'face', 'hair', 'body'} <= set(C.take_parts(inv, x['id'])['has']) and C.take_parts(inv, x['id']).get('split') is not False]    # (more than face + hair)
    for look in (['isabella'] if inv == 0 and n == 1 else []) + random.Random(n * 2 + inv).sample(pool, 3):
        A = T.App()
        for k in range(2):
            ch = dict(A.look(b, inv, look), take=['face', 'hair'])
            r = A.prepare(b, {'changes': [ch]})[0]
            m += 1
            if not isinstance(r, bytes):
                bad.append('twice save%02d %s %s: Prepare %d refused: %s %s' % (n, WHO[inv], look, k + 1, r.code, getattr(r, 'detail', '')))
                break
            x = next(y for y in C.read(r) if y['inv'] == inv)
            m += 1
            if (x.get('took') or {}).get('parts') != ['face', 'hair'] or x['again']:
                bad.append('twice save%02d %s %s: Prepare %d reads %s again %s' % (n, WHO[inv], look, k + 1, x.get('took'), x['again']))
        else:
            back = A.prepare(r, {'changes': [A.look(r, inv, 'own')]})[0]
            m += 1
            from test_clean_on import undirty                   # (2.4.1: who wore somebody else stays clean, clean_on.py; all else byte for byte)
            if not isinstance(back, bytes) or undirty(back, b, r) != b:
                bad.append('twice save%02d %s %s: Back is not the save byte for byte (%s)' % (n, WHO[inv], look, getattr(back, 'code', 'other bytes')))
            note['twice: twice made, back'] += 1
        import shutil
        shutil.rmtree(A.tmp, ignore_errors=True)
    return m, bad, note


PARTS = {'same': (same, same_jobs), 'takes': (takes, takes_jobs), 'app': (app, app_jobs), 'mix': (mix, mix_jobs), 'offer': (offer, offer_jobs),
         'twice': (twice, twice_jobs)}


def run(x):
    global BASE
    name, job, base = x
    BASE = base
    try:
        return name, PARTS[name][0](job)
    except Exception:  # noqa: BLE001 (a case that breaks is one FAIL; the others run)
        import traceback
        return name, (1, ['%s %r broke: %s' % (name, job, traceback.format_exc()[-1500:])], {})


def main():
    global BASE
    args = sys.argv[1:]
    if '--base' in args:
        i = args.index('--base')
        BASE = args[i + 1]
        del args[i:i + 2]
    want = [x for x in args if x in PARTS] or list(PARTS)
    jobs = [(name, j, BASE) for name in want for j in PARTS[name][1]()]
    n, bad, notes = 0, [], collections.Counter()
    with ProcessPoolExecutor(min(int(os.environ.get('TAKE_PROCS', 8)), os.cpu_count() or 1)) as ex:
        for name, (m, b, note) in ex.map(run, jobs):
            n += m
            bad += b
            notes.update(note)
    for k in sorted(notes):
        print('  %-40s %d' % (k, notes[k]))
    for x in bad:
        print('    FAIL', x)
    print('test_take_parts: %d/%d passed   (%d jobs, %.0f s)' % (n - len(bad), n, len(jobs), time.time() - T0))
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
