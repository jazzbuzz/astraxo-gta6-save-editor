# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
"""engine/customs.py (2026-12-28, Trial): the customs.

  list    the lists are whole; every number made is read back as what it was made of; a wrong mix gives no number
  exact   3,931 records of XENO Custom Build's own page (engine/test_customs.json) come out of our maker again, letter for letter
  own     no code of the game we know (56,000) is taken for a custom
  save    on the 18 test saves and about 12 real saves of this PC (read only, in memory; the app's own Prepare on a temp folder): two or three customs on each character: they
          are on, each with exactly the record of the maker, everything else of the save as it was; once more: no change; taken off again: the outfit of before
  places  one set after the other in one save: a custom taken off gives its place to the next one (npcwear.ROOM), so the list of the save never grows and nothing worn waits
Run: python -B engine/test_customs.py [part ...]        (8 processes, about a minute)"""
import collections
import hashlib
import json
import random
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.stdout.reconfigure(errors='replace')
import allparts as AP             # noqa: E402
import allparts_data as AD        # noqa: E402
import customs as C               # noqa: E402
import drawings as DR             # noqa: E402

T0 = time.time()


class Tell:
    def __init__(self):
        self.ok, self.bad = 0, []

    def __call__(self, cond, name, more=''):
        self.ok += bool(cond)
        if not cond:
            self.bad.append('%s %s' % (name, str(more)[:400]))
        return bool(cond)


def part_list(_=None):
    tell, d, rnd = Tell(), C.doc(), random.Random(5)
    tell(len(d['cuts']) == 2003 and len(d['pictures']) == 1476 and len(d['cloths']) == 1397 and len(d['prints']) == 2100 and len(d['sets']['rows']) == 50, 'list: all here')
    tell(sum(1 for p in d['prints'] if p[4]) == 2035, 'list: 2,035 prints have their word')
    s, made = C._open(), collections.Counter()
    for _ in range(40000):
        cut = rnd.randrange(len(d['cuts']))
        fit = [i for i in s['mine'][d['of'][cut]] if d['prints'][i][4] and C._sits(s, cut, i)]
        p = rnd.choice(fit) if fit and rnd.random() < .6 else None
        x = {'cut': cut, 'cloth': rnd.randrange(len(d['cloths'])), 'print': p} if rnd.random() < .5 else {'cut': cut, 'picture': rnd.randrange(len(d['pictures'])), 'print': p}
        k = C.make(cut, x.get('picture'), x.get('cloth'), p)
        if k is None:
            made['none'] += 1
            continue
        made['cloth' if 'cloth' in x else 'picture'] += 1
        if C.read(k) != x:
            tell(False, 'list: a number is read as what it was made of', (k, x, C.read(k)))
            break
    tell(min(made['cloth'], made['picture']) > 5000, 'list: many numbers made', dict(made))
    tell(C.make(0) is None and C.make(0, 1, 1) is None and C.make(-1, 1) is None and C.make(9999, 1) is None and C.make(0, 99999) is None and C.make(0, cloth=99999) is None, 'list: a wrong mix gives no number')
    tell(C.read('') is None and C.read(None) is None and C.read('zz') is None and C.read('00000000') is None and C.record('12345678') is None, 'list: no code, no custom')
    for k, want in (('5b2c0479', 'Beige and dark brown leopard pants, Pastel tie-dye and crosses'), ('6baa0b7b', 'Army green pants, Pastel tie-dye and crosses'), ('7b7e50a6', 'Beige two-tone fade leggings')):
        tell(C.title(k) == want and DR.has(k) and AP.piece(k)['custom'], 'list: %s is %s' % (k, want), C.title(k))
    tell(AP.known('5b2c0479')['how'] == 'g' and AP.piece('7236858c')['state'] == '799c8483' == C.state('7236858c'), 'list: the big list knows it, in its own way of wearing')
    tell(len(DR.kits()) == 45657, "list: the game's own records are as many as before")
    return tell


def part_exact(_=None):
    tell, want = Tell(), json.loads((HERE / 'test_customs.json').read_text(encoding='utf-8'))['records']
    wrong = [k for k, h in want.items() if hashlib.sha256(C.record(k) or b'').hexdigest()[:12] != h]
    tell(len(want) == 3931 and not wrong, 'exact: %d records letter for letter' % len(want), wrong[:6])
    for k in list(want)[::97]:
        r = C.record(k)
        tell(DR.record(k) == r and r.startswith(b'{"$0x65121749":{"$data":"0x%s"}' % k.encode()) and b'\n' not in r and C.state(k) in DR.states(k) and DR.place(k).encode() in r, 'exact: %s as the drawings give it' % k)
    return tell


def part_own(_=None):
    tell, r = Tell(), AD.NEAR
    known = set(DR.kits()) | {'%08x' % x for c in AD.CARDS for x in c[8][::6]} | {'%08x' % r[k] for k in range(0, len(r), 6)}
    hit = [k for k in known if C.has(k)]
    tell(len(known) > 50000 and not hit, 'own: no code of the game is taken for a custom', (len(known), hit[:6]))
    import anypiece
    A = anypiece._data()
    import inks
    import npcwear
    tattoos = {x[0] for x in inks.rows()['rows']} | set(inks.rows().get('parlour') or {}) | set(inks.rows().get('shop') or ())
    words = {'%08x' % w for w in A['hash']} | set(A['states']) | set(A['layers']) | set(AD.STATES) | set(DR.PLACES) | tattoos | set(npcwear.PIECES)
    tell(len(tattoos) > 4000, 'own: the tattoos are looked at, too', len(tattoos))
    hit = [k for k in words if C.has(k)]
    tell(len(words) > 3500 and not hit, 'own: nor a tattoo, a way of wearing, a place or the file of a shape', (len(words), hit[:6]))
    got = [[(x.get('id'), x.get('as'), x.get('way')) for x in anypiece.read(t)['items']] for t in ('0x5B2C0479', '5b2c0479', '26c9c732')] if hasattr(anypiece, 'read') else []
    tell(not got or got[0] and got[0][0][0] == '5b2c0479' and got[0] == got[1], 'own: a pasted code of a custom is read', got)
    return tell


def mixes(n, rnd):
    """a top, trousers and something for the head or the feet for this character, each a random custom that its body takes"""
    d, s, out = C.doc(), C._open(), []
    kinds = {k[1]: i for i, k in enumerate(d['kinds'])}
    body = ('l', 'L') if n == 0 else ('j', 'J')
    for group in (('T-shirt', 'hoodie', 'jacket', 'shirt', 'tank top', 'sweatshirt'), ('pants', 'shorts', 'leggings'), ('hat', 'shoes', 'boots', 'bandana', 'shades')):
        w = kinds[rnd.choice(group)]
        cuts = [i for i, k in enumerate(d['of']) if k == w and i not in s['no'] and AD.CARDS[AP.card_of(d['models'][i])][4] in body + ('b',)]
        for _ in range(60):
            cut = rnd.choice(cuts)
            fit = [i for i in s['mine'][w] if d['prints'][i][4] and C._sits(s, cut, i)]
            p = rnd.choice(fit) if fit and rnd.random() < .6 else None
            k = C.make(cut, cloth=rnd.randrange(len(d['cloths'])), print_=p) if rnd.random() < .5 else C.make(cut, rnd.randrange(len(d['pictures'])), print_=p)
            if k:
                out.append((k, C.state(k)))
                break
    return out


def part_save(job):
    import test_any_wear as W
    where, seed = job
    rnd, tell, A = random.Random(seed), Tell(), W.T.App()
    b = W.save_of(*where) if isinstance(where, tuple) else Path(where).read_bytes()
    tag0 = '%s%02d' % where if isinstance(where, tuple) else 'real ' + '/'.join(Path(where).parts[-4:-2])
    was = W.rest(b)
    for n in (0, 1):
        tag, on = '%s %s' % (tag0, W.WHO[n]), mixes(n, rnd)
        got, f = W.run(A, b, W.body(n, on))
        if not tell(f is None and got, tag + ': %d customs go on' % len(on), (on, f and (f.code, W.said(f)))):
            continue
        for k, _ in on:
            tell(W.worn(got, n, k), tag + ' %s (%s): on, read back' % (k, C.title(k)), W.W.read(got)[n]['all'])
            tell(C.record(k) in got, tag + ' %s: its record is in the save, letter for letter' % k)
        now = W.rest(got)
        tell(now == was, tag + ': everything else as it was', [k for k in was if was[k] != now[k]])
        tell(W.W.read(got)[1 - n]['all'] == W.W.read(b)[1 - n]['all'], tag + ': the other character as before')
        again, f = W.run(A, got, W.body(n, on))
        tell(again is None and f.code == 'no_change' or again == got, tag + ': once more changes nothing', f and (f.code, W.said(f)))
        # one of them off again
        k = on[0][0]
        less, f = W.run(A, got, W.body(n, [], [k]))
        if f is not None and W.said(f)[0] in ('nothing_left', 'legs_bare', 'chest_bare', 'bare'):
            continue
        if tell(f is None and less, tag + ' %s: off again' % k, f and (f.code, W.said(f))):
            tell(not W.worn(less, n, k) and all(W.worn(less, n, x) for x, _ in on[1:]), tag + ' %s: off, the others stay' % k)
    return tell


def part_places(_=None):
    """2026-12-28: a custom taken off never gave its place back: 16 sets one after the other made a list of 36 entries out of 23 (3 pieces worn), and it ends at 45."""
    import characters as CH
    import npcwear
    import stay_on as SO
    import test_any_wear as W
    entries = lambda x, n: [bytes(e) for e in SO.CL.worn_state(CH._section(x), W.WHO[n])['cache'][1]]                            # noqa: E731
    rnd, tell, A = random.Random(9), Tell(), W.T.App()
    for where in (('learn', 5), ('learn', 8)):
        b = W.save_of(*where)
        for n in (0, 1):
            tag, got, ever, went, was = '%s%02d %s' % (where + (W.WHO[n],)), b, {}, 0, SO.room(b)[n]['used']
            for _ in range(16):
                on = mixes(n, rnd)
                new, f = W.run(A, got, W.body(n, on, [k for k in ever if ever[k] and k not in dict(on)]))
                if f is not None:                                            # (two that never go together, a place taken: another mix then)
                    continue
                got, went = new, went + 1
                ever.update(dict.fromkeys(ever, False), **{k: True for k, _ in on})
                now = entries(got, n)
                tell(len(now) == len(entries(b, n)) == npcwear.CACHE_N, tag + ': the list of the save is as long as before, whatever number of sets', (went, len(now)))
                tell(all(C.record(k) in now[:npcwear.CACHE_N] for k, _ in on), tag + ': each custom worn has a place that stays', on)
                r = SO.room(got)[n]
                tell(r['used'] <= was + len(on) and not r['late'] and {x['kit'] for x in r['list'] if x['what'] == 'worn'} >= set(dict(on)), tag + ': the box counts them, not the old ones', r)
            tell(went >= 10 and len(ever) >= 25, tag + ': many sets went on', (went, len(ever)))
            tell(SO.room(got)[1 - n] == SO.room(b)[1 - n], tag + ': the other character as before')
    tell(not any(npcwear._mixed(k) for k in npcwear.PIECES) and not npcwear._mixed('') and not npcwear._mixed('44e21c90'), 'places: only customs count as such, never a piece of our list')
    return tell


def main():
    parts = sys.argv[1:] or ['list', 'exact', 'own', 'places', 'save']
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
    print('customs: %d passed, %d failed, %.0f s' % (ok, len(bad), time.time() - T0))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
