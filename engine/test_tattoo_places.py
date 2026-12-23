# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
"""2.2.0 (Trial) the tattoos and the make-up of other characters by the game's own place names (tattoo_places.py), and one by one
(look_parts.py ONE BY ONE).

The owner, 2026-12-23: "From tattoos to everything have to work."
  names   no save: every word's hash is made here a second time by another joaat; the 14 pieces players gave a body part for sit there;
          no set is of two sorts; the women's 'tattoos' hold no tattoo and their 'skin' no make-up; each piece of a set is an entry of its
          own with the id a set of that one piece has; a pasted code finds the one piece, not the whole set; every part has its word in
          the ten languages
  alone   on up to 20 different real saves, both characters: three pieces alone go on, are read back, come off one by one, and with
          their copies the save is byte for byte as before; a set goes on and one of its pieces comes off: only that one goes; the set
          comes off and one of its pieces goes on in ONE request (refused before 2026-12-23); 'on' says every piece once
  sticks  through the app's own Prepare on the saves of testdata/learn, over the own look and over other characters' looks: pieces alone
          are still on after a save in the game, and what the card says is what is worn; one taken off is out of every record
Run: python -B engine/test_tattoo_places.py [part ...]        (under a minute, 8 processes)"""
import collections
import glob
import hashlib
import os
import random
import re
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.stdout.reconfigure(errors='replace')
import characters as C             # noqa: E402
import look_parts as LP            # noqa: E402
import tattoo_places as TP         # noqa: E402
import test_stay_on as SO_T        # noqa: E402  (its app on a temp folder, its save in the game)
from sgx164 import charlooks as CL # noqa: E402

T0 = time.time()
WHO = LP.WHO
Tell = SO_T.Tell
# what players said of single codes (Save Garage's Discord, Bones, Raymond and Tyrone): the body part -> the codes (c2036540, "hand" to a
# player, is the left wrist to the game)
SAID = {'face': '7981f253 b9218346', 'head headback': '5a929246 e7a05f8b', 'upper chest front stomach': '2d3ce30b 89e235c7 50ec3c1a',
        'neck': 'cd07ec63', 'lhand rhand hands lwrist': 'f53f0f66 c2036540', 'lupperarm larm lshoulder': '5e802294', 'lforearm larm': 'ddf62a95',
        'rarm rupperarm rforearm rshoulder': '049183a7', 'back upper': '598b2a1e'}


def joaat2(text):
    """Jenkins' one-at-a-time hash, written from its description, not from tattoo_places."""
    h = 0
    for ch in text:
        h = (h + ord(ch)) % 2 ** 32
        h = (h * 1025) % 2 ** 32
        h ^= h >> 6
    h = (h * 9) % 2 ** 32
    h ^= h >> 11
    return (h * 32769) % 2 ** 32


# ---------------------------------------------------------------- names
def names(_):
    import part_code
    tell, offer = Tell(), LP.offer()
    tell(joaat2('hair') == 0x864b03ae and joaat2('eyes') == 0xea24b45e, "two places everybody knows: 'hair' and 'eyes'")
    tell(all(TP.BY_HASH.get('%08x' % joaat2(w)) == w for w in TP.NAMES) and len(TP.BY_HASH) == len(TP.NAMES), 'every word and its hash')
    in_records = {TP.hashed(k) for k in CL.ALL_CACHE}
    tell(all('%08x' % joaat2(w) in in_records for w in TP.NAMES), 'every word is the place of a real drawing record',
         [w for w in TP.NAMES if '%08x' % joaat2(w) not in in_records])
    for parts, kits in SAID.items():
        for k in kits.split():
            tell(TP.part(k) in parts.split() and TP.what(k) == 'tattoo', 'a player said %s: %s' % (parts, k), TP.place(k))
    n = collections.Counter()
    for w in WHO:
        rows = [e for e in offer[w] if e['kind'] in LP.SETS]
        ids = {e['id']: e for e in offer[w]}
        for e in rows:
            tell(len(e['parts']) == len(e['zones']) == len(e['kits']) and e['what'] in ('tattoo', 'makeup', ''),
                 'an entry says what its pieces are and where (never two sorts in one set)', (e['id'], e.get('what')))
            tell(e['parts'] == [TP.part(k) for k in e['kits']] and all(p == '' or p in TP.PARTS for p in e['parts']), 'its body parts, kit by kit', e['id'])
            if len(e['kits']) > 1:
                n['sets ' + w] += 1
                for k in e['kits']:
                    one = ids.get('%s-%s-%s' % (w[0], e['kind'], k))
                    tell(one is not None and one['kits'] == [k] and set(e['names']) <= set(one['names']) and one['trial'] is True,
                         'each piece of a set is an entry of its own, named after everybody who has it', (e['id'], k))
            else:
                n['alone ' + w] += 1
                got = [r for r in part_code.read(e['kits'][0]) if r['who'] == WHO.index(w)]        # (five pieces fit both of them)
                tell(got and got[0]['id'] == e['id'], 'a pasted code finds this one piece first, not a whole set', (e['id'], got[:1]))
        tell(len({e['id'] for e in offer[w]}) == len(offer[w]), w + ': ids unique')
    tell(not [e['id'] for e in offer['lucia'] if e['kind'] == 'tattoos' and e['what'] == 'tattoo'], "the women's 'tattoos' of the engine are no tattoos")
    tell(not [e['id'] for e in offer['lucia'] if e['kind'] == 'skin' and e['what'] == 'makeup'], "the women's 'skin' pieces are no make-up")
    tell(TP.what('9a99d035') == 'armour' and not [e['id'] for w in WHO for e in offer[w] if '9a99d035' in e['kits']], 'the body armour of a look is no tattoo')
    tell(sum(e.get('what') == 'tattoo' for e in offer['lucia']) >= 60 and sum(e.get('what') == 'makeup' for e in offer['lucia']) >= 75, 'Lucia has both', dict(n))
    text = (HERE.parent / 'ui' / 'look-parts.locales.js').read_text('utf-8')
    for p in TP.PARTS:
        tell(len(re.findall(r'\blpP_%s: ' % p, text)) == 10, 'the page has a word for "%s" in ten languages' % p)
    tell(set(re.findall(r'\blpP_([a-z]+): ', text)) == set(TP.PARTS), 'and no word for a part that does not exist')
    for s in LP.SEEN_ONE.values():
        tell(len(re.findall(r'\blpSeen_%s: ' % s, text)) == 10, 'what a player saw has its words: ' + s)
    return tell.n, tell.bad, n


# ---------------------------------------------------------------- alone
def real_saves(n):
    out, root = {}, Path.home() / 'GTA6SaveEditor' / 'consoles'
    for f in sorted(glob.glob(str(root / '*' / 'sessions' / '*' / 'dec' / 'sdimg_SAVEDATASARC*' / 'SARC*'))):
        try:
            b = open(f, 'rb').read()
        except OSError:
            continue
        if b[:4] == b'JSAV':
            out.setdefault(hashlib.sha1(b).hexdigest(), f)
    files = sorted(out.values())
    return files[::max(1, len(files) // n)][:n]


def alone_jobs():
    files = real_saves(20) or [p for r in SO_T.ROOTS for p in sorted(str(x) for x in (r / 'learn').glob('save*.dat'))][:8]
    return [(f, i) for i, f in enumerate(files)]


def nowhere(b, who, kits):
    """None of these kits in a look record, in the outfit worn or among its drawing records."""
    t = LP._texts(b)[1]
    st, take = CL.worn_state(t, who), set(kits)
    return not (any(k in take for _, _, ks in CL.records(t, who) for k, _ in ks) or any(k in take for k, _ in st['kits'][1])
                or any(CL._kitid(x) in take for x in st['cache'][1]))


def copies(new):
    out = {}
    for w, c in new:
        out.setdefault(w, []).append(dict(c, slot='s', game='g', at=1000, who=w))
    return out


def side(b, who, kept=None):
    return next(c for c in LP.read(b, kept)['characters'] if c['who'] == who)


def once(tell, c, who, what):
    """'on' says every piece once: no row's pieces are all in the rows before it; the others are in 'also'."""
    rows = [set(LP.entry(who, x['id'])['kits']) for x in c['on'] if x['kind'] in LP.SETS]
    tell(all(not (r <= set().union(*(rows[:i] + rows[i + 1:]))) if len(rows) > 1 else True for i, r in enumerate(rows)) or
         sum(map(len, rows)) == len(set().union(*rows)), what + ": 'on' says every piece once", [x['id'] for x in c['on']])
    tell(not {x['id'] for x in c['on']} & set(c['also']), what + ": nothing in 'on' and in 'also'")


def alone(job):
    f, seed = job
    b, rnd, tell, n = open(f, 'rb').read(), random.Random(seed), Tell(), collections.Counter()
    for c in LP.read(b)['characters']:
        who = c['who']
        if c['problem']:
            continue
        have = {x['id'] for x in c['on']} | set(c['also'])
        busy = {k for i in have for k in LP.entry(who, i)['kits']}
        singles = [e for e in LP.offer()[who] if e['kind'] in LP.SETS and len(e['kits']) == 1 and e['kits'][0] not in busy]
        sets = [e for e in LP.offer()[who] if e['kind'] in LP.SETS and len(e['kits']) > 1 and not set(e['kits']) & busy]
        tag = '%s %s' % (Path(f).parent.name[-4:], who)
        # three pieces alone, of three different body parts where there are
        ons = []
        for e in rnd.sample(singles, len(singles)):
            if len(ons) < 3 and e['parts'][0] not in {x['parts'][0] for x in ons}:
                ons.append(e)
        try:
            out, _, new = LP.apply(b, {who: {'on': [{'id': e['id']} for e in ons]}})
        except LP.PartsError as x:
            tell(x.code in ('no_cache', 'whole_look'), tag + ': refused only for a full list or a whole character', (x.code, x.detail))
            n['refused'] += 1
            continue
        kept, now = copies(new), side(out, who)
        on = {x['id'] for x in now['on']} | set(now['also'])
        tell({e['id'] for e in ons} <= on, tag + ': three pieces alone are read back as on', ([e['id'] for e in ons], on))
        once(tell, now, who, tag)
        n['alone'] += len(ons)
        tell(LP.apply(out, {who: {'off': [e['id'] for e in ons]}}, kept)[0] == b, tag + ': all three off with their copies: the save byte for byte')
        x = out
        for i, e in enumerate(ons):
            x = LP.apply(x, {who: {'off': [e['id']]}}, kept)[0]
            tell(nowhere(x, who, e['kits']) and all(not nowhere(x, who, y['kits']) for y in ons[i + 1:]), tag + ': one comes off, the others stay', e['id'])
        # a set, then one of its pieces off; the set off and one piece on in one request
        for e in rnd.sample(sets, 2):
            try:
                out, _, new = LP.apply(b, {who: {'on': [{'id': e['id']}]}})
            except LP.PartsError as x:
                tell(x.code in ('no_cache', 'whole_look'), tag + ': a set is refused only for a full list or a whole character', (x.code, x.detail))
                continue
            now, k = side(out, who), rnd.choice(e['kits'])
            one = '%s-%s-%s' % (who[0], e['kind'], k)
            tell(e['id'] in {x['id'] for x in now['on']} and one in now['also'], tag + ': a set is one row, its pieces are worn too', (e['id'], one, now['also']))
            once(tell, now, who, tag)
            less = LP.apply(out, {who: {'off': [one]}}, copies(new))[0]
            tell(nowhere(less, who, [k]) and all(not nowhere(less, who, [y]) for y in e['kits'] if y != k), tag + ': one piece of a set comes off alone', (e['id'], k))
            after = side(less, who)
            tell(e['id'] not in {x['id'] for x in after['on']} | set(after['also']), tag + ': the set does not count as on any more', e['id'])
            n['off alone'] += 1
            for kept in (copies(new), None):
                swap, _, _ = LP.apply(out, {who: {'off': [e['id']], 'on': [{'id': one}]}}, kept)
                tell(not nowhere(swap, who, [k]) and nowhere(swap, who, [y for y in e['kits'] if y != k]),
                     tag + ': the set off and one of its pieces on, in one request', (e['id'], k, bool(kept)))
                n['set to one'] += 1
    return tell.n, tell.bad, n


# ---------------------------------------------------------------- sticks
def sticks_jobs():
    rnd, out = random.Random(23), []
    for n in range(1, 9):
        for nth in (0, 1):
            looks = [None] + SO_T.some_looks(nth, rnd, 2)
            out += [(n, nth, look, rnd.randrange(10 ** 6)) for look in looks]
    return out


def sticks(job):
    n, nth, look, seed = job
    rnd, tell, A, who, c = random.Random(seed), Tell(), SO_T.App(), WHO[nth], collections.Counter()
    b = SO_T.save(n)
    if look:
        made, _ = A.prepare(b, {'changes': [A.look(b, nth, look)]})
        if not isinstance(made, bytes):
            return 0, [], {'no look': 1}
        b = made
    now = side(b, who)
    if now['problem'] or any(e['whole'] for e in C.looks() if e['id'] == look and e.get('whole')):
        return 0, [], {'no look': 1}
    tag = 'save%02d %s over %s' % (n, who, look or 'the save')
    busy = {k for i in [x['id'] for x in now['on']] + now['also'] for k in LP.entry(who, i)['kits']}
    ones = [e for e in LP.offer()[who] if e['kind'] in LP.SETS and len(e['kits']) == 1 and e['kits'][0] not in busy]
    ons = []
    for e in rnd.sample(ones, len(ones)):
        if len(ons) < 3 and e['parts'][0] not in {x['parts'][0] for x in ons}:
            ons.append(e)
    body = {'parts': {who: {'on': [{'id': e['id']} for e in ons]}}}
    said = A.check(b, body)
    out, _ = A.prepare(b, body)
    if not tell(isinstance(out, bytes), tag + ': Prepare puts them on', getattr(out, 'code', out)):
        return tell.n, tell.bad, c
    # the game keeps ten such places: with a full list the Review names, before Prepare, what will be gone after the next save in the game
    told = {k['kit'] for x in (said.get('late') or [] if isinstance(said, dict) else []) if x['who'] == who for k in x['kits']}
    tell(told == {k['kit'] for x in A.slot.get('late') or [] if x['who'] == who for k in x['kits']}, tag + ': the Review and the Upload step warn of the same pieces')
    for step, x in (('Prepare', out), ('a save in the game', SO_T.game_saves(out, nth))):
        for e in ons:
            c[step] += 1
            got = not nowhere(x, who, e['kits']) and e['kits'][0] in {k for k, _ in CL.worn_state(LP._texts(x)[1], who)['kits'][1]}
            warned = step != 'Prepare' and e['kits'][0] in told
            tell(got != warned, '%s: %s %s after %s' % (tag, e['id'], 'is worn, but the Review said it would go' if got else 'is not worn', step), e['parts'])
            c[step + (' on' if got else ' gone, and told before')] += 1
    off, _ = A.prepare(out, {'parts': {who: {'off': [ons[0]['id']]}}})
    tell(isinstance(off, bytes) and nowhere(off, who, ons[0]['kits']) and all(not nowhere(off, who, e['kits']) for e in ons[1:]),
         tag + ': one taken off is out of every record, the others stay', getattr(off, 'code', ''))
    return tell.n, tell.bad, c


PARTS = {'names': (names, lambda: [0]), 'alone': (alone, alone_jobs), 'sticks': (sticks, sticks_jobs)}


def run(x):
    name, job = x
    try:
        return name, PARTS[name][0](job)
    except Exception:  # noqa: BLE001 (a case that breaks is one FAIL; the others run)
        import traceback
        return name, (1, ['%s %r broke: %s' % (name, job, traceback.format_exc()[-900:])], {})


def main():
    want = [x for x in sys.argv[1:] if x in PARTS] or list(PARTS)
    jobs = [(name, j) for name in want for j in PARTS[name][1]()]
    n, bad, notes = 0, [], collections.Counter()
    with ProcessPoolExecutor(min(8, os.cpu_count() or 1)) as ex:
        for name, (m, b, note) in ex.map(run, jobs):
            n += m
            bad += b
            for k, v in dict(note).items():
                notes[name + ' ' + k] += v
    if 'alone' in want:
        n += 1
        if notes['alone alone'] < 30 or notes['alone set to one'] < 30:
            bad.append('alone: too few pieces were really tried -- %s' % dict(notes))
    if 'sticks' in want:
        n += 1
        if notes['sticks Prepare'] < 60:
            bad.append('sticks: too few pieces were really tried -- %s' % dict(notes))
    print('  ' + ', '.join('%s: %d' % x for x in sorted(notes.items())))
    for x in bad[:40]:
        print('    FAIL', x)
    print('test_tattoo_places: %d/%d passed   (%d jobs, %.0f s)' % (n - len(bad), n, len(jobs), time.time() - T0))
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
