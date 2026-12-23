# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these lines and every other credit in this file.
"""2026-12-11 (Trial): the story looks, modded looks and costumes of the Outfits page (engine/neon/story_looks.json, Save Garage
1.57.0 facts by NotHGM, made by tools/sg_looks_extract.py), and the clothes that go into the wardrobe with a saved outfit
(neon_outfits.look_clothes, the 'named' change). On real decrypted saves: testdata/outfits, and engine/testdata/learn when
it is there (another folder of saves: the environment variable LEARN_SAVES). The saves are only read.

  python -B engine/test_story_looks.py                     every outfit on three saves or more, a few in one edit
  python -B engine/test_story_looks.py --all               every outfit alone, on every save (some minutes)
  python -B engine/test_story_looks.py --all save03.dat    the same on that save only

2026-12-11, round 2 of the Outfits work (the owner's rules, decided by the lead): what a character owns is Save Garage's
reading (every row of its clothing table, a locker's too); the clothes that come with an outfit are the ones Save Garage's
Wardrobe add path gives (SGIVE: its outfits._catalog, never a piece only an owner wears, never a story / stall piece or a
watch), in its wardrobe places; an outfit the page marks blocked (neon_outfits.named_blocked) is refused whole
(outfit_blocked) and counts as tried; on a clothing table that can not be read, an outfit with clothes to give is blocked
(not_given), one without is written as before.
"""
import collections, json, os, shutil, sys, tempfile, time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import money as M
import neon_goldcamo
import neon_outfits as O
from sgx import outfiteditor as SGOE, outfits as SGO, weaponunlocks as SGWU

sys.stdout.reconfigure(errors='replace')
ALL = '--all' in sys.argv[1:]
ONLY = [a for a in sys.argv[1:] if a.endswith('.dat')]
DATA = os.path.join(os.path.dirname(HERE), 'testdata', 'outfits')
LEARN = os.environ.get('LEARN_SAVES') or os.path.join(HERE, 'testdata', 'learn')
PASSED, FAILED = [], []


def check(ok, name, *got):
    (PASSED if ok else FAILED).append(name)
    if not ok:
        print('    FAIL', name, *got, flush=True)
    return ok


def code_of(fn, *a, **k):
    """The refusal code of a call, or None when it went through."""
    try:
        fn(*a, **k)
    except M.SaveError as e:
        return str(e)
    return None


saves = {'outfits/' + f: os.path.join(DATA, f) for f in sorted(os.listdir(DATA)) if f.endswith('.dat')}
real = {'learn/' + f: os.path.join(LEARN, f) for f in sorted(os.listdir(LEARN)) if f.endswith('.dat')} if os.path.isdir(LEARN) else {}
saves.update(real)
if ONLY:
    saves = {k: v for k, v in saves.items() if os.path.basename(k) in ONLY and (k.startswith('learn/') or not real)}
saves = {k: open(v, 'rb').read() for k, v in saves.items()}
odd = [k for k, b in saves.items() if M._rebuild(*(lambda e, s, g, h, t: (h, e, s, g, t))(*M._load(b))) != b]
check(all(k.endswith('/save08.dat') for k in odd), 'every save but the two save08.dat (their end is not the game\'s) is rewritten byte for byte', odd)
print('%d saves, %s' % (len(saves), '%d of them from the learn folder' % sum(k.startswith('learn/') for k in saves) if real
                        else 'the learn folder is not here: testdata/outfits only'), flush=True)
cat = O.catalog()
NAMED = cat['named']
with open(os.path.join(HERE, 'neon', 'story_looks.json'), encoding='utf-8') as f:
    TEXT = f.read()
RAW = json.loads(TEXT)
STALL = frozenset().union(*M.STALL_GARMENTS.values())
NEVER = O.ARMOUR | M.STORY_GARMENTS | M.LUXURY_WATCHES | STALL | cat['story'] | cat['watch'] | cat['dropped']
GIVE = [frozenset(g['item'] for g in O.garment_catalog(n)) - NEVER - cat['noItem'] for n in (0, 1)]      # worked out here, not by _given
WHO = O.WHO
# round 2: what Save Garage's Wardrobe add path gives with an outfit (its outfits.apply step 1, our copy of its engine), of
# the pieces our outfits hold: {garment: its wardrobe place}; never a piece only an owner wears, a story / stall piece or a watch
NEVER_GIVEN = M.STORY_GARMENTS | M.LUXURY_WATCHES | STALL | cat['story'] | cat['watch']
SG_AT = [{g: int(SGO._catalog('%08x' % g, SGOE.WHO[n])['s'], 16) for g in {k for o in NAMED if o['nth'] == n for k, _ in o['kits']}
          if SGO._catalog('%08x' % g, SGOE.WHO[n]) and not O.owner_only(g, n) and g not in NEVER_GIVEN} for n in (0, 1)]
SGIVE = [frozenset(x) for x in SG_AT]


def have(s, n):
    """What character n owns on a save read by state(): Save Garage's reading, every row of its clothing table (a locker's too)."""
    return {x['item'] for x in s[3][n]['rows']}


# ---------------------------------------------------------------- reading a save
def state(b):
    """(ents, secs, the saved outfits of both, the clothing tables of both or None)."""
    ents, secs, *_ = M._load(b)
    e = O._outfit_entries(secs[M._sec(ents, O.SEC_LOOKS)])
    inv = M._invs(secs[M._sec(ents, O.SEC_INV)])
    return ents, secs, e, [O._closet(inv[n], n) for n in (0, 1)]


def plain(b):
    """The save as the editor writes it when nothing changes: the same bytes, but for a file another tool wrote, which gets
    the game's end ("]", a line break, "}", zeros up to a full step) with the first change (every section stays)."""
    ents, secs, gaps, head, tail = M._load(b)
    return M._rebuild(head, ents, secs, gaps, tail)


def change(b, n, pick, clear=(), place=()):
    """The 'named' change the page sends."""
    ents, secs, *_ = M._load(b)
    v = next(r for r in O.unlock_rows(ents, secs) if r['kind'] == 'named' and r['inv'] == n)['value']
    return {'src': 'named', 'inv': n, 'idx': 0, 'value': v, 'newValue': v + len(pick) - len(clear), 'pick': list(pick), 'clear': list(clear),
            'place': [list(x) for x in place]}


def write(b, changes, **kw):
    """The changes on a whole save, as the editor writes them: (bytes, {character: records as a page keeps them}, log)."""
    ents, secs, gaps, head, tail = M._load(b)
    log = []
    done = O.apply_changes(ents, secs, changes, log, **kw)
    return M._rebuild(head, ents, secs, gaps, tail), {n: json.loads(json.dumps(r)) for n, r in done.items()}, log


def record_of(x):
    return (x['kits'], x['label'], x['order'])


def offered(e, n):
    """The outfits of character n that its list does not hold."""
    held = {s['named'] for s in O.named_state(e[n], n)['slots']}
    return [o['n'] for o in O.named_offer(n) if o['n'] not in held]


# ======================================================================= A. the data
def part_a():
    print('A. the data file', flush=True)
    src = RAW['_meta']['source']
    # 2.1.4: made again from Save Garage 1.64.0 (tools/sg_looks_extract.py): the version and the commit are that release's
    check(cat['ok'] and (src['name'], src['version'], src['commit'], src['by'], src['licence'])
          == ('Save Garage', '1.64.0', '81bd97797038f153862b645191b6e7fe57ac8841', 'NotHGM', 'GPL-3.0')
          and 'Modified by Astra XO' in RAW['_meta']['what'], 'A1: the file says whose facts these are, the version, the commit and that we changed the form', src)
    rows = RAW['looks']
    count = collections.Counter((x['nth'], x['set']) for x in rows)
    # 2.1.4: 432 -> 434, modded 23 -> 25: Save Garage 1.64.0's "SWAT tactical" look for each (THE TACTICAL LOOK); his three
    # Vicki outfits stay out (only pieces other characters wear: tools/sg_looks_extract.py LEFT_OUT)
    check(len(rows) == 434 and dict(count) == {(0, 'story'): 217, (1, 'story'): 171, (0, 'modded'): 13, (1, 'modded'): 12, (0, 'costume'): 9, (1, 'costume'): 12},
          'A2: 388 story looks, the 25 modded ones and the 21 costumes', dict(count))
    check({x['id'] for x in rows if x['set'] == 'modded'} >= {'j-md-swat-tactical', 'l-md-swat-tactical'}
          and not {x['id'] for x in rows} & {'l-md-vicki', 'l-md-vicki-street', 'l-md-vicki-beach'},
          'A2b: the two SWAT looks of 1.64.0 are in; his Vicki outfits (only other characters\' pieces) are not')
    new = [o for o in NAMED if o['set']]
    check([(o['n'], o['nth'], o['set'], o['name'], '%08x' % o['label'], o['flag'], [['%08x' % a, '%08x' % b] for a, b in o['kits']]) for o in new]
          == [(x['n'], x['nth'], x['set'], x['name'], x['label'], x['flag'], x['kits']) for x in rows], 'A3: every one loads, as the file has it')
    check(all(O.LOOK_SETS[o['set']][0] <= o['n'] < O.LOOK_SETS[o['set']][1] for o in new) and len({o['n'] for o in NAMED}) == len(NAMED)
          and not any(o['set'] for o in NAMED if o['n'] < 10000) and len({x['id'] for x in rows}) == len(rows),
          'A4: n is in its set\'s own range (10000, 20000, 30000 on), never one of the numbers used before, never twice')
    check(all(0 < len(o['kits']) <= O.KITS_MAX and len({i for i, _ in o['kits']}) == len(o['kits']) and o['label'] and o['flag'] == 0 and o['name'] for o in new),
          'A5: each: 1 to 60 pieces, none twice, a name, a label, flag 0')
    forms = [(o['nth'], r) for o in NAMED for r in O._forms(o)]
    check(len({(o['nth'], frozenset(o['kits'])) for o in NAMED}) == len(NAMED) and len(set(forms)) == len(forms),
          'A6: no outfit is offered twice for a character, and no two can be the same record in a save (with or without body armour)')
    old = [o for o in NAMED if not o['set']]
    check(len(old) == 84 and [o['n'] for o in NAMED][:84] == [o['n'] for o in old] and sum(1 for o in old if o['group']) == len(RAW['also']) == 27,
          'A7: the 84 outfits of before come first, as they were; 27 of them now also say which part of the story they are from')
    for n in (0, 1):
        st = sorted((o for o in NAMED if o['nth'] == n and o['group']), key=lambda o: o['ord'])
        ch = [{None: 9, 'side': 8}.get(o['chapter'], o['chapter']) for o in st]
        runs = [o['group'] for k, o in enumerate(st) if k == 0 or st[k - 1]['group'] != o['group']]
        check([o['ord'] for o in st] == list(range(len(st))) and ch == sorted(ch) and len(runs) == len(set(runs)) and runs[-1] == O.PLAIN_GROUP
              and all(o['ord'] is None for o in NAMED if o['nth'] == n and not o['group']) and all(o['group'] for o in NAMED if o['set'] == 'story'),
              'A8 %s: %d story outfits in %d groups, in story order: chapters 1 to 5, the side missions, the unknown ones, the plain story looks last' % (WHO[n], len(st), len(runs)))
    check('http' not in TEXT.replace(src['url'], '') and 'savegarage.dev' not in TEXT and '.webp' not in TEXT and '"notes"' not in TEXT,
          'A9: no link, no picture and none of his notes in the file')
    check(all(O.piece_name(int(g, 16)) for x in rows for g, _ in x['kits']), 'A10: every piece has a name')
    check({int(h, 16) for h in RAW['masks']} == cat['masks'] and all(O.piece_name(m) for m in cat['masks']), 'A11: the %d masks load' % len(cat['masks']))


def part_b():
    print('B. a missing or damaged file', flush=True)
    real_dir = O._neon_dir
    old = [o for o in NAMED if not o['set']]
    plain = lambda rows: json.dumps([{k: v for k, v in o.items() if k not in O.NO_GROUP} for o in rows])
    for name, text in (('missing', None), ('not JSON', '{"looks": ['), ('no names', json.dumps({k: v for k, v in RAW.items() if k != 'names'})),
                       ('a list', '[]'), ('other looks', json.dumps(dict(RAW, looks={'a': 1}, also=5)))):
        with tempfile.TemporaryDirectory() as d:
            for x in os.listdir(real_dir()):
                if x.endswith('.json') and x != 'story_looks.json':
                    shutil.copy(os.path.join(real_dir(), x), d)
            if text is not None:
                with open(os.path.join(d, 'story_looks.json'), 'w', encoding='utf-8') as f:
                    f.write(text)
            O._neon_dir, keep = (lambda d=d: d), dict(O._CAT)
            O._CAT.clear()
            try:
                c = O.catalog()
                check(c['ok'] and plain(c['named']) == plain(old) and not any(o['set'] for o in c['named'])
                      and O.named_offer(0) and O.look_clothes(0, O.named_offer(0)[0]['kits'], ()) is not None,
                      'B1 %s: the 84 outfits of before stay as they were, nothing new is offered' % name)
            finally:
                O._neon_dir = real_dir
                O._CAT.clear()
                O._CAT.update(keep)
    bad, first = [], RAW['looks'][0]
    for x in ({'n': 5}, {'n': 10001.0}, {'nth': 2}, {'nth': True}, {'kits': []}, {'kits': [['zz', '44e21c90']]}, {'label': '00000000'}, {'flag': 100}, {'flag': True},
              {'name': ''}, {'set': 'other'}, {'kits': first['kits'][:1] * 2}, {'chapter': 6}, {'group': None}, {'kits': [['%08x' % k, '44e21c90'] for k in range(61)]}):
        with tempfile.TemporaryDirectory() as d:
            with open(os.path.join(d, 'story_looks.json'), 'w', encoding='utf-8') as f:
                json.dump(dict(RAW, looks=[dict(first, **x), RAW['looks'][1]]), f)
            O._neon_dir = lambda d=d: d
            try:
                got = [o['n'] for o in O.story_looks()['looks']]
            finally:
                O._neon_dir = real_dir
        if got != [RAW['looks'][1]['n']]:
            bad.append((x, got))
    check(not bad, 'B2: a look that is not the known shape is left out, the others stay', bad)


# ======================================================================= C. which clothes an outfit gives
def part_c():
    print('C. the clothes that come with an outfit', flush=True)
    check(STALL <= M.STORY_GARMENTS and M.VEST[0] & O.MASK in O.ARMOUR and M.VEST[1] & O.MASK in O.ARMOUR
          and all(O._given(n) == GIVE[n] and not O._given(n) & NEVER for n in (0, 1)),
          'C1: never a story piece, a stall piece, a hideout watch, body armour, a piece the game deletes or one it has no item for')
    worn = [{k for o in NAMED if o['nth'] == n for k, _ in o['kits']} for n in (0, 1)]
    print('    the outfits can give Lucia %d and Jason %d different pieces (%d and %d of them outside our garment list)'
          % (len(SGIVE[0]), len(SGIVE[1]), len(SGIVE[0] - GIVE[0]), len(SGIVE[1] - GIVE[1])), flush=True)
    check(all(worn[n] & GIVE[n] <= SGIVE[n] for n in (0, 1)), 'C1b: every piece our list gives, Save Garage gives too')
    story, watch = M.STORY_GARMENTS | cat['story'], M.LUXURY_WATCHES | cat['watch']
    for n in (0, 1):
        seen, ok = collections.Counter(), True
        for o in O.named_offer(n):
            mine = {k for k, _ in o['kits']}
            for owned in (frozenset(), frozenset(worn[n]), frozenset(k for k, _ in o['kits'][::2])):
                w = O.look_clothes(n, o['kits'], owned)
                give, need, out = set(w['give']), {k for k, _ in w['need']}, set(w['out'])
                # round 2: given exactly as Save Garage gives them; the pieces outside our list carry its wardrobe place
                ok = ok and len(give) + len(need) + len(out) == len(w['give']) + len(w['need']) + len(w['out']) == len(give | need | out) \
                    and not (give | need | out) & owned and (give | need | out) <= mine and give == mine & SGIVE[n] - owned and out == mine & O.ARMOUR - owned \
                    and need >= mine & (story | watch) - owned and w['cannot'] == [] \
                    and w['slots'] == {k: SG_AT[n][k] for k in give - GIVE[n]} \
                    and all(why == ('watch' if k in watch else 'story' if k in story else 'item') for k, why in w['need'])
                seen.update(give=len(give), need=len(need), out=len(out), places=len(w['slots']))
        check(ok and all(seen[k] for k in ('give', 'need', 'out', 'places')),
              'C2 %s: a missing piece is given (as Save Garage gives it), or named as needed, or left out; never two of these' % WHO[n], dict(seen))


# ======================================================================= D. on real saves
def prove(b, n, picks, clear=(), place=(), was=None):
    """Add `picks` for character n to the save b, look at everything that may have changed, add them again, take them back:
    what is wrong, in words. What must be there is worked out here from the data and the save as it was."""
    wrong = []
    ents, secs, e0, c0 = was or state(b)
    own = have((ents, secs, e0, c0), n)                          # round 2: Save Garage's reading, a locker's rows too
    by = {o['n']: o for o in O.named_offer(n)}
    ch = change(b, n, picks, clear, place)
    nb, done, log = write(b, [ch])
    ents1, secs1, e1, c1 = state(nb)
    part, rows = done[n][0]['outfits']['named'], done[n][0]['garments']['rows']
    want = {i: ([k for k in by[i]['kits'] if k[0] not in O.ARMOUR or k[0] in own], by[i]['label'], by[i]['flag']) for i in picks}
    put = {p['named']: int(p['slot'], 16) for p in part if p['named'] is not None}
    now, then = {x['key']: x for x in e1[n]['slots']}, {x['key']: x for x in e0[n]['slots']}
    if set(put) != set(picks) or any(record_of(now[put[i]]) != want[i] or put[i] not in O.LISTED for i in picks):
        wrong.append('the slots do not read back')
    touched = set(put.values()) | {int(x, 16) for x in clear}
    if any(record_of(now[k]) != record_of(then[k]) for k in then if k not in touched) or (e1[n]['active'], e1[n]['preferred']) != (e0[n]['active'], e0[n]['preferred']) \
            or (1 - n in e0 and [record_of(x) for x in e1[1 - n]['slots']] != [record_of(x) for x in e0[1 - n]['slots']]):
        wrong.append('another slot changed')
    give = {k for i in picks for k, _ in by[i]['kits']} & SGIVE[n] - own
    came = c1[n]['owned'] - own
    if came != give or len(rows) != len(give) or not own <= have((ents1, secs1, e1, c1), n) or (c0[1 - n] and c1[1 - n]['rows'] != c0[1 - n]['rows']):
        wrong.append('the clothes: got %d, wanted %d' % (len(came), len(give)))
    if came & NEVER:
        wrong.append('a piece that is never given: %s' % ['%08x' % k for k in came & NEVER])
    if c1[n]['rows'][:c0[n]['n']] != c0[n]['rows'] or c1[n]['n'] != c0[n]['n'] + len(give) or c1[n]['items'] != c0[n]['items'] + len(give) \
            or any((x['qty'], x['worn'], x['state'], x['where']) != (1, False, 0, 'wardrobe') for x in c1[n]['rows'][c0[n]['n']:]) \
            or {(x['item'], x['slot']) for x in c1[n]['rows'][c0[n]['n']:]} != {(k, SG_AT[n][k]) for k in give}:
        wrong.append('the clothing rows')
    allowed = {M._sec(ents, O.SEC_LOOKS)} | ({M._sec(ents, O.SEC_INV)} if give else set())
    if [x[0] for x in ents] != [x[0] for x in ents1] or any(a != c for k, (a, c) in enumerate(zip(secs, secs1)) if k not in allowed):
        wrong.append('another section changed')
    if log[0]['clothes'] != len(give) or set(log[0]['leftOut']) != {'%08x' % k for i in picks for k, _ in by[i]['kits'] if k in O.ARMOUR and k not in own} \
            or not O.named_say(log[0]).startswith(WHO[n]):
        wrong.append('the log')
    if {s['slot']: s['named'] for s in O.named_state(e1[n], n)['slots'] if s['slot'] in {'%08x' % k for k in put.values()}} != {'%08x' % k: i for i, k in put.items()}:
        wrong.append('the list does not know them again')
    if code_of(write, nb, [change(nb, n, picks)]) != 'stale_item':
        wrong.append('the same outfits a second time were not refused')
    if O.undo(nb, done[n][0]) != plain(b):
        wrong.append('undo does not give the save back')
    return wrong


def free_slots(e, n, k):
    """Listed slots to empty so that k outfits fit: [] when there is room."""
    st = O.named_state(e[n], n)
    return [] if st['room'] >= k else [s['slot'] for s in st['slots'] if s['clear'] and not s['hidden']][:k]


def refused_whole(b, n, i, was):
    """Round 2: an outfit the page marks blocked on save b, sent alone as the page would (into the place it fills first, or a
    replace on a full list): what is wrong when it is not refused whole (outfit_blocked, with the reason the page shows)."""
    free = free_slots(was[2], n, 1)
    try:
        write(b, [change(b, n, [i], free, list(zip([i], free)))])
    except M.SaveError as e:
        mark = O.named_blocked(b, n)[i]
        return [] if str(e) == 'outfit_blocked' and getattr(e, 'blocked', {}).get('code') == mark['code'] else ['refused %s' % e]
    return ['written, though marked blocked']


def part_d():
    print('D. every outfit added to real saves and taken back%s' % (' (each alone, on every save)' if ALL else ''), flush=True)
    t0, rounds, tried, seen, refused = time.time(), 0, collections.Counter(), set(), collections.Counter()
    for k, (name, b) in enumerate(saves.items()):
        was = state(b)
        for n in (0, 1):
            if n not in was[2] or was[3][n] is None:
                print('    %s %s: not the known shape, skipped' % (name, WHO[n]), flush=True)
                continue
            ids, step, some = offered(was[2], n), 1 if ALL else 3, 1 if ALL else 4 if len(saves) < 18 else 6
            ids = [o for j, o in enumerate(ids) if ALL or O.named_offer(n).index(next(x for x in O.named_offer(n) if x['n'] == o)) % some == k % some]
            bad, blocked = [], O.named_blocked(b, n)           # round 2: an outfit marked blocked is refused whole
            for i in [i for i in ids if i in blocked]:
                w = refused_whole(b, n, i, was)
                tried[(n, i)] += 1
                seen.add((name, n, i))
                refused[blocked[i]['code']] += 1
                if w:
                    bad.append(([i], w))
            ids = [i for i in ids if i not in blocked]
            for j in range(0, len(ids), step):
                picks = ids[j:j + step]
                free = free_slots(was[2], n, len(picks))
                w = prove(b, n, picks, free, list(zip(picks, free)), was)
                rounds += 1
                tried.update((n, i) for i in picks)
                seen.update((name, n, i) for i in picks)
                if w:
                    bad.append((picks, w))
            check(not bad, 'D1 %s %s: %d outfits' % (name, WHO[n], len(ids)), bad[:5])
            if ALL:
                print('    %s %s: %d outfits, each added alone and taken back' % (name, WHO[n], len(ids)), flush=True)
    if not ONLY:                                                # few saves here, some of them hold an outfit already: it gets the next ones
        for o in NAMED:
            for name, b in saves.items():
                n, i = o['nth'], o['n']
                if tried[(n, i)] >= 2:
                    break
                was = state(b) if (name, n, i) not in seen else None
                if was is None or n not in was[2] or was[3][n] is None or i not in offered(was[2], n):
                    continue
                if i in O.named_blocked(b, n):
                    w = refused_whole(b, n, i, was)
                    refused[O.named_blocked(b, n)[i]['code']] += 1
                else:
                    free = free_slots(was[2], n, 1)
                    w = prove(b, n, [i], free, list(zip([i], free)), was)
                    rounds += 1
                tried[(n, i)] += 1
                seen.add((name, n, i))
                check(not w, 'D1b %s %s: outfit %d' % (name, WHO[n], i), w)
    least = min(tried.get((o['nth'], o['n']), 0) for o in NAMED)
    print('    %d edits, %.0f s; each of the %d outfits was tried on %d saves or more; refused whole, as the page marks them: %s'
          % (rounds, time.time() - t0, len(NAMED), least, dict(refused) or 'none'), flush=True)
    if not ONLY:
        check(least >= 2, 'D2: no outfit was skipped', [o['n'] for o in NAMED if tried.get((o['nth'], o['n']), 0) < 2][:10])


# ======================================================================= E. the limits and the refusals
def part_e():
    print('E. limits and refusals', flush=True)
    b = saves['outfits/save02.dat']
    was = state(b)
    bl = O.named_blocked(b, 0)                                  # round 2: the ones the page marks blocked are not picked
    ids = [o['n'] for o in NAMED if o['nth'] == 0 and o['set'] == 'story' and o['n'] not in bl]
    w = prove(b, 0, ids[:10], (), (), was)
    check(not w, 'E1: ten story outfits at once fill the list; undo gives the save back', w)
    full, _, _ = write(b, [change(b, 0, ids[:10])])
    check(code_of(write, full, [change(full, 0, ids[10:11])]) == 'no_outfit_slot' and code_of(write, b, [change(b, 0, ids[:11])]) == 'no_outfit_slot', 'E2: an 11th is refused')
    for name, sb, ch, kw, code in (
            ('a full list', full, change(full, 0, [o['n'] for o in NAMED if o['nth'] == 0 and O.look_clothes(0, o['kits'], have(state(full), 0))['give'] and o['n'] not in ids[:10]][:1]), {}, 'no_outfit_slot'),
            ('too many items', b, change(b, 0, [next(o['n'] for o in NAMED if o['nth'] == 0 and O.look_clothes(0, o['kits'], have(was, 0))['give'])]), {'items_max': was[3][0]['items']}, 'items_limit')):
        ents, secs, *_ = M._load(sb)
        keep, log = list(secs), []
        got = code_of(O.apply_changes, ents, secs, [ch], log, **kw)
        check(got == code and secs == keep and log == [], 'E3 %s: refused whole, neither the outfit nor its clothes are written' % name, got)
    check(code_of(write, b, [change(b, 0, [next(o['n'] for o in NAMED if o['nth'] == 1 and o['set'] == 'story')])]) == 'not_in_catalog'
          and code_of(write, b, [change(b, 0, [39999])]) == 'not_in_catalog', 'E4: one of Jason\'s, or an unknown number, is refused')


# ======================================================================= F. body armour: two forms of one outfit
def part_f():
    print('F. body armour', flush=True)
    heist = next(o for o in NAMED if o['n'] == 31)             # The Cartel Heist, with Lucia's vest
    vest = M.VEST[0] & O.MASK
    check(any(k == vest for k, _ in heist['kits']) and len(O._forms(heist)) == 2 and len(O._forms(NAMED[0])) == 1, 'F1: an outfit with body armour has two forms, one without has one')
    states = {name: state(b) for name, b in saves.items()}
    # round 2: owning the vest is Save Garage's reading (a locker's row too). The test saves where Lucia kept it in a locker
    # only were the saves "without the vest" before; she owns it there. Where she does not own it (save10), The Cartel Heist
    # without its vest is not the game's whole outfit and Save Garage's check refuses its costume pieces (outfiteditor._whole):
    # the owner's Q2, the page marks it blocked (sg_refused) and the list refuses it whole. A save where that check takes it
    # is preferred: there it is written without the vest, as before
    fits = [name for name, s in states.items() if 0 in s[2] and s[3][0] and O.named_state(s[2][0], 0)['room'] and 31 in offered(s[2], 0)]
    for label, has in (('without the vest', False), ('with the vest', True)):
        them = [x for x in fits if (vest in have(states[x], 0)) == has]
        name = next((x for x in them if 31 not in O.named_blocked(saves[x], 0)), None) or (None if has else next(iter(them), None))
        if not check(name is not None, 'F2: there is a test save %s' % label):
            continue
        sb = saves[name]
        x = next(x for x in O.outfit_list(sb, 0)['named']['items'] if x['n'] == 31)
        if x.get('blocked'):
            check(not has and x.get('out') == [O.piece_name(vest)] and x['blocked']['code'] == 'sg_refused'
                  and code_of(write, sb, [change(sb, 0, [31])]) == 'outfit_blocked',
                  'F3: Lucia %s (%s): the page names the vest left out and marks the outfit blocked (Save Garage\'s check), '
                  'the list refuses it, nothing written' % (label, name), x.get('out'), x.get('blocked'))
        else:
            nb, done, log = write(sb, [change(sb, 0, [31])])
            p = done[0][0]['outfits']['named'][0]
            check((vest in [k for k, _ in p['new']['kits']]) == has and len(p['new']['kits']) == len(heist['kits']) - (not has)
                  and log[0]['leftOut'] == ([] if has else ['%08x' % vest]) and ('Body Armor' in O.named_say(log[0])) == (not has)
                  and not (state(nb)[3][0]['owned'] - states[name][3][0]['owned']) & O.ARMOUR,
                  'F3: Lucia %s: the outfit is written %s it, and no vest is given' % (label, 'with' if has else 'without'), p['new'], log)
            x = next(x for x in O.outfit_list(nb, 0)['named']['items'] if x['n'] == 31)
            check(x['have'] == p['slot'] and (x.get('out') == [O.piece_name(vest)]) == (not has), 'F4 %s: the page sees that the outfit is in the list' % label, x.get('have'), x.get('out'))
        ents, secs, *_ = M._load(sb)                            # the form 0.9.3 wrote: the vest in it, owned or not
        i = M._sec(ents, O.SEC_LOOKS)
        secs[i], part = O._put_named(secs[i], 0, [31])
        check(next(s for s in O.named_state(O._outfit_entries(secs[i])[0], 0)['slots'] if s['slot'] == part[0]['slot'])['named'] == 31
              and code_of(O._put_named, secs[i], 0, [31], (), (), frozenset()) == 'stale_item',
              'F5 %s: the form with the vest in it is known as the same outfit, and it is not added a second time' % label)


# ======================================================================= G. an outfit that is in the list already
def part_g():
    print('G. an outfit put in again', flush=True)
    states = [(b, state(b)) for b in saves.values()]
    # round 2: an outfit with clothes to give on a save where the page does not mark it blocked
    need, sb = next((o, b) for o in NAMED if o['nth'] == 0 and len(O.look_clothes(0, o['kits'], ())['give']) >= 2
                    for b, s in states if 0 in s[2] and s[3][0] and O.named_state(s[2][0], 0)['room'] and o['n'] in offered(s[2], 0)
                    and O.look_clothes(0, o['kits'], have(s, 0))['give'] and o['n'] not in O.named_blocked(b, 0))
    ents, secs, gaps, head, tail = M._load(sb)
    i = M._sec(ents, O.SEC_LOOKS)
    secs[i], part = O._put_named(secs[i], 0, [need['n']])
    ob = M._rebuild(head, ents, secs, gaps, tail)               # as 0.9.3 left it: the outfit without its clothes
    k = part[0]['slot']
    miss = O.look_clothes(0, need['kits'], have(state(ob), 0))['give']
    again = lambda b: change(b, 0, [need['n']], [k], [[need['n'], k]])
    nb, done, log = write(ob, [again(ob)])
    check(miss and set(miss) <= state(nb)[3][0]['owned'] and log[0]['clothes'] == len(miss) and O.undo(nb, done[0][0]) == plain(ob)
          and [record_of(x) for x in state(nb)[2][0]['slots']] == [record_of(x) for x in state(ob)[2][0]['slots']],
          'G1: put again into its own slot, an outfit of before gets its missing clothes; nothing else changes; undo gives the save back', log)
    check(code_of(write, nb, [again(nb)]) == 'stale_item', 'G2: a second time there is nothing to do: refused, nothing written')


# ======================================================================= H. with the other changes of a Prepare
def part_h():
    print('H. through money.patch', flush=True)
    pol, pairs, lifted = {'presets': True, 'outfitwear': True, 'garments': True}, 0, 0
    for name, sb in saves.items():
        s = state(sb)
        for n in (0, 1):
            if n not in s[2] or s[3][n] is None or not O.named_state(s[2][n], n)['room']:
                continue
            own = have(s, n)                                    # round 2: Save Garage's reading; not an outfit marked blocked
            o = next((o for o in O.named_offer(n) if o['set'] and len(O.look_clothes(n, o['kits'], own)['give']) >= 2 and o['n'] in offered(s[2], n)
                      and o['n'] not in O.named_blocked(sb, n)), None)
            if o is None:
                continue
            ch, give = change(sb, n, [o['n']]), set(O.look_clothes(n, o['kits'], own)['give'])
            mb, mlog = M.patch(sb, [ch], policy=pol)
            cb, _, _ = write(sb, [ch])                          # the guids of the new rows are fresh random numbers: compared without them
            shown = next((x['changes'] for x in mlog if x['what'] == 'clothesshown'), [])
            wb, wlog = neon_goldcamo.set_owned(cb, sorted(give))
            # 2026-12-11 (the lead's decision): as Save Garage 1.57.0 writes it when its Wardrobe adds an outfit's clothes
            # (engine/sgx weaponunlocks), the outfit's pieces the character already owned (its reading, outfits._have) that
            # are catalogue clothing at state 0 get 15 too; no other state changes
            _st, _sgh = neon_goldcamo.nv._lists(*M._load(wb)[:2]), SGO._have(cb, ('lucia', 'jason')[n]) or set()
            zero = sorted({g for g, _ in o['kits'] if g in _sgh and g in SGWU.GARMENTS and g in _st and _st[g][2] == 0})
            _, zlog = neon_goldcamo.set_owned(wb, zero)
            lifted += len(zlog)
            strip = lambda c: [{k: v for k, v in x.items() if k != 'guid' or j < s[3][n]['n']} for j, x in enumerate(c['rows'])]
            sm, sc = state(mb), state(cb)
            un = {neon_goldcamo.nv._lists(sm[0], sm[1])[int(x['id'], 16)][0] for x in shown}
            pairs += check(strip(sm[3][n]) == strip(sc[3][n]) and [record_of(x) for x in sm[2][n]['slots']] == [record_of(x) for x in sc[2][n]['slots']]
                           and all(a == c for j, (a, c) in enumerate(zip(sm[1], sc[1])) if j not in un | {M._sec(sm[0], O.SEC_INV)})
                           and shown == wlog + zlog and {int(x['id'], 16) for x in wlog} <= give and not set(zero) & give
                           and all((x['from'], x['to']) == (0, 15) for x in zlog) and all(x['to'] & 15 == 15 for x in shown)
                           and next(x for x in mlog if x['what'] == 'named')['clothes'] == len(give),
                           'H1 %s %s: money.patch writes the same, shows the new clothes in the unlock list, and lifts the '
                           'outfit\'s own pieces at state 0 to 15 (%d)' % (name, WHO[n], len(zlog)))
    check(pairs >= 12, 'H2: on %d save and character pairs (%d owned pieces lifted from state 0)' % (pairs, lifted))

    def by_hand():                                              # a save, a character, a piece of the 'garments' kind it lacks, an outfit with it
        for sb in saves.values():
            s = state(sb)
            for n in (0, 1):
                if n in s[2] and s[3][n] and O.named_state(s[2][n], n)['room']:
                    for g in O.garment_catalog(n):
                        if g['src'] == 'neon' and g['item'] in GIVE[n] - have(s, n):
                            for o in O.named_offer(n):
                                if g['item'] in {k for k, _ in o['kits']} and o['n'] in offered(s[2], n) and o['n'] not in O.named_blocked(sb, n):
                                    return sb, s, n, g, o
    sb, s, n, g, o = by_hand()
    r = next(r for r in O.unlock_rows(s[0], s[1]) if r['kind'] == 'garments' and r['inv'] == n)
    hand, res = {'src': 'garment', 'inv': n, 'idx': 0, 'value': r['value'], 'newValue': r['value'] + 1, 'pick': [g['i']]}, []
    for order in ([change(sb, n, [o['n']]), hand], [hand, change(sb, n, [o['n']])]):
        nb, done, log = write(sb, order)
        res.append([x['what'] for x in log] == ['garments', 'named'] and log[1]['clothes'] == len(O.look_clothes(n, o['kits'], have(s, n) | {g['item']})['give'])
                   and g['item'] in state(nb)[3][n]['owned'] and O.undo(O.undo(nb, done[n][1]), done[n][0]) == plain(sb))
    check(all(res), 'H3: a piece of the outfit picked by hand in the same edit counts as that pick, whatever the order; undo of both gives the save back', res)
    ids = [o['n'] for o in NAMED if o['set']]
    check(O.trial_picks([{'src': 'named', 'inv': 0, 'pick': ids}]) == [('named', 0, i, 'outfit') for i in ids], 'H4: each new outfit is a trial')


# ======================================================================= I. a wardrobe that cannot be read
def part_i():
    print('I. a clothing list of another shape', flush=True)
    b = next(b for b in saves.values() for s in [state(b)] if 0 in s[2] and s[3][0] and O.named_state(s[2][0], 0)['room'] and 31 in offered(s[2], 0))
    ents, secs, gaps, head, tail = M._load(b)
    i = M._sec(ents, O.SEC_INV)
    a, z = M._list_bounds(secs[i], 0, O.K_WARD_LIST)
    at = secs[i].index(b'"%s"' % O.K_WEAR.encode(), a, z)
    secs[i] = secs[i][:at] + b'"$0x00000001"' + secs[i][at + len(O.K_WEAR) + 2:]
    odd = M._rebuild(head, ents, secs, gaps, tail)
    got = {x['n']: x for x in O.outfit_list(odd, 0)['named']['items']}
    # round 2 (the owner's rule: the clothes Save Garage gives with an outfit are given its way, else the outfit is blocked):
    # nothing can be given here, so each outfit that comes with clothes is marked blocked (not_given, or a reason checked
    # before it: Save Garage's check, story pieces) and refused whole, nothing written
    gives = [o for o in O.named_offer(0) if got[o['n']]['have'] is None and O.look_clothes(0, o['kits'], frozenset())['give']]
    codes = collections.Counter((got[o['n']].get('blocked') or {}).get('code') for o in gives)
    ng = next((o for o in gives if (got[o['n']].get('blocked') or {}).get('code') == 'not_given'), None)
    check(state(odd)[3][0] is None and not any(k in x for x in got.values() for k in ('add', 'need', 'out'))
          and gives and None not in codes and ng is not None and code_of(write, odd, [change(odd, 0, [ng['n']])]) == 'outfit_blocked',
          'I1: each outfit that comes with clothes is blocked (%d not_given) and refused whole (%s), nothing written; the list does not guess'
          % (codes['not_given'], ng and (ng['name'] or ng['n'])), dict(codes))
    # The Cartel Heist gives no clothes. Merge with the Save Garage 1.57.0 copy (2026-12-12): without the vest, 1.57.0's check
    # takes it (1.56.0's refused it: sg_refused), and Save Garage writes it without the vest when the wardrobe can not be read
    # (its outfits.left_out). So it is not blocked here and is written as before round 1: no clothes, no body armour, logged
    try:
        nb, done, log = write(odd, [change(odd, 0, [31])])
    except M.SaveError as e:
        nb, done, log = None, None, [str(e), got[31].get('blocked')]
    check(nb is not None and not got[31].get('blocked') and log[0].get('noWardrobe') is True and log[0]['clothes'] == 0
          and 'could not be read' in O.named_say(log[0]) and not any(k in O.ARMOUR for k, _ in done[0][0]['outfits']['named'][0]['new']['kits'])
          and O.undo(nb, done[0][0]) == plain(odd), 'I3: The Cartel Heist (no clothes to give) is not blocked: added without clothes and without body armour, the log says so', log)
    # one that comes with no clothes is added as before: without body armour, and the log says the wardrobe could not be read
    o = next((o for o in O.named_offer(0) if got[o['n']]['have'] is None and 'blocked' not in got[o['n']]), None)
    if check(o is not None, 'I2: an outfit with no clothes to give is not blocked here'):
        nb, done, log = write(odd, [change(odd, 0, [o['n']])])
        check(log[0].get('noWardrobe') is True and log[0]['clothes'] == 0 and 'could not be read' in O.named_say(log[0])
              and not any(k in O.ARMOUR for k, _ in done[0][0]['outfits']['named'][0]['new']['kits'])
              and O.undo(nb, done[0][0]) == plain(odd), 'I2: %s is added without clothes and without body armour, the log says so' % (o['name'] or o['n']), log)


# ======================================================================= J. the list for the page
def part_j():
    print('J. the list for the page', flush=True)
    for name, sb in saves.items():
        s = state(sb)
        for n in (0, 1):
            t = time.perf_counter()
            L = O.outfit_list(sb, n)
            ms = (time.perf_counter() - t) * 1000
            if not L['ok']:
                continue
            own, ok = have(s, n) if s[3][n] else None, True     # round 2: Save Garage's reading, as outfit_list
            for x, o in zip(L['named']['items'], O.named_offer(n)):
                w = O.look_clothes(n, o['kits'], own) if own is not None else {'give': [], 'need': [], 'out': []}
                ok = ok and x['n'] == o['n'] and x.get('add', 0) == len(w['give']) and x.get('need', []) == [[O.piece_name(k), why] for k, why in w['need']] \
                    and x.get('out', []) == [O.piece_name(k) for k in w['out']] and all(x.get(k) == o[k] for k in ('set', 'group', 'chapter', 'mission', 'no', 'ord')) \
                    and x.get('mask', False) == any(k in cat['masks'] for k, _ in o['kits']) and x.get('untested', False) == o['untested'] \
                    and x['story'] == bool(o['set'] == 'story' or (o['group'] and o['src'] != 'preset')) \
                    and sorted(p[0] for p in x['look']) == sorted('%08x' % k for k, _ in o['kits']) and [p[0] for p in x['look']][:len(o['main'])] == ['%08x' % o['kits'][i][0] for i in o['main']] \
                    and not any(x.get(k, 0) is None for k in ('set', 'group', 'chapter', 'mission', 'no', 'ord', 'add', 'need', 'out', 'mask', 'untested'))
            size = len(json.dumps(L, ensure_ascii=False).encode('utf-8'))
            check(ok and len(L['named']['items']) == len(O.named_offer(n)) and size < 260000,
                  'J1 %s %s: %d outfits with their story place, clothes, needs and marks (%d KB, %d ms)' % (name, WHO[n], len(L['named']['items']), size // 1000, ms))


if not ONLY:
    part_a()
    part_b()
    part_c()
part_d()
if not ONLY:
    part_e()
    part_f()
    part_g()
    part_h()
    part_i()
    part_j()
print('%d passed, %d failed' % (len(PASSED), len(FAILED)))
sys.exit(1 if FAILED else 0)
