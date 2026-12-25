# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
"""CLEAN WITH SOMEBODY ELSE ON (clean_on.py, 2026-12-25, Trial). On the 8 real saves of testdata/learn and about 12 more of this PC, read only, in memory, through
the app's own Prepare (a temp folder: no PS5, no network, nothing of the user's). Both characters are made sweaty and dirty first, so no line is empty:
  person   somebody else goes on, or only a face: that character is clean, to the very text the game writes (0.000000, 0, 0); the other one stays as dirty as before,
           unless somebody else is on there too;
           against the same Prepare without this step nothing else in the whole save differs; it still reads as that person; the same once more: nothing to do
  after    with somebody else on and dirty again (played): another piece put on cleans, money alone too, and it changes nothing else of the looks
  own      back to the own look, and clothes on the own look: nothing is cleaned
  edges    an entry without the values, a save this module can't read, the switch off: the save as it was, never an error
Run: python -B engine/test_clean_on.py [first n saves]        (about two minutes, 8 processes)"""
import json
import random
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.stdout.reconfigure(errors='replace')
import characters as C                 # noqa: E402
import clean_on as CO                  # noqa: E402
import money                           # noqa: E402
import play_as as PA                   # noqa: E402
import test_any_wear as AWT            # noqa: E402
import test_stay_on as T               # noqa: E402
from sgx164 import charlooks as CL     # noqa: E402

SOIL = {'$0x0a320cad': b'0.250000', '$0x7f35453e': b'1200', '$0x00621e80': b'900'}
NAMES = ('lucia', 'jason')


def soil(b, who=(0, 1)):
    """b with the characters sweaty and dirty."""
    t = C._section(b)
    spans = [(sp[0], sp[1], SOIL[k]) for n in who for k, (sp, _) in CL.field_spans(t, C.WHO[n]).items() if k in SOIL]
    for x, y, tok in sorted(spans, reverse=True):
        t = t[:x] + tok + t[y:]
    return C._file(b, t)


def undirty(new, start, *between):
    """The save new with the sweat and dirt of start put back where this step took them off: only for a character who wears somebody else in new (or
    wore somebody else in one of the saves between), and only where new holds exactly the three clean values. For the tests that say "nothing else
    changed": they compare with this, so everything but those three values is still compared byte for byte."""
    t, was, todo = C._section(new), C._section(start), []
    for n in (0, 1):
        if not any(CO.somebody(C._state(C._section(x), n), n) for x in (new, *between)):
            continue
        old = CO.dirt(was, n)
        mine = [(sp[0], sp[1], tok, k) for k, (sp, tok) in CL.field_spans(t, C.WHO[n]).items() if k in CO.FIELDS]
        if any(tok != CO.FIELDS[k].encode() or k not in old for _, _, tok, k in mine):
            continue
        todo += [(x, y, old[k].encode()) for x, y, _, k in mine]
    for x, y, tok in sorted(todo, reverse=True):
        t = t[:x] + tok + t[y:]
    return C._file(new, bytes(t))


def dirt(b, n):
    return {k: v.encode() for k, v in CO.dirt(C._section(b), n).items()}


def rest(b):
    """every section but the looks as bytes, and the looks parsed without the three values."""
    ents, secs, *_ = money._load(b)
    i = money._sec(ents, C.SEC)
    t = json.loads(secs[i])
    for e in t[PA.CODE]['$0x%08x' % C.SEC][PA.K_ENTS]:
        for k in CO.FIELDS:
            (e.get(CL.K_RPG) or {}).pop(k, None)
    return [x for j, x in enumerate(secs) if j != i], t


def job(x):
    name, path, nth, seed = x
    rnd, tell, A, w = random.Random(seed), T.Tell(), T.App(), NAMES[nth]
    zero = {k: v.encode() for k, v in CO.FIELDS.items()}
    b0 = soil(Path(path).read_bytes())
    dirty = {n: dirt(b0, n) for n in (0, 1)}
    if not tell(set(dirty[nth]) == set(CO.FIELDS) and dirty[nth] == SOIL, '%s %s: made dirty for the test' % (name, w), dirty[nth]):
        return tell.n, tell.bad
    here = [CO.somebody(C._state(C._section(b0), n), n) for n in (0, 1)]
    looks = T.some_looks(nth, rnd, 2)
    for k, (look, take) in enumerate(((looks[0], None), (looks[1], ['face']))):
        ch = A.look(b0, nth, look)
        if take:
            ch['take'] = take
        tag = '%s %s %s%s' % (name, w, look, ' (only the face)' if take else '')
        CO.ON = True
        one, _ = A.prepare(b0, {'changes': [ch]})
        if not isinstance(one, bytes):
            tell(getattr(one, 'code', '') not in ('', None), tag + ': refused with a reason', getattr(one, 'args', one))
            continue
        CO.ON = False
        off, _ = A.prepare(b0, {'changes': [ch]})
        CO.ON = True
        some = CO.somebody(C._state(C._section(one), nth), nth)
        tell(some or take, tag + ': somebody else is in the outfit worn')
        tell(dirt(one, nth) == (zero if some else SOIL), tag + ': that character is clean, to the text the game writes', dirt(one, nth))
        tell(dirt(one, 1 - nth) == (zero if here[1 - nth] else dirty[1 - nth]), tag + ': the other character stays as they are, unless somebody else is on there too', dirt(one, 1 - nth))
        tell(isinstance(off, bytes) and dirt(off, nth) == SOIL and rest(one) == rest(off), tag + ': against the same Prepare without this step nothing else differs')
        tell(undirty(one, b0) == off and (undirty(off, b0) == off), tag + ': with the old sweat and dirt put back it is that Prepare, byte for byte')
        r1, r0 = ([(r['now'], r['fell'], r['again']) for r in C.read(z) if r['inv'] == nth] for z in (one, off))
        tell(r1 == r0, tag + ': it reads as before', (r1, r0))
        two, _ = A.prepare(one, {'changes': [A.look(one, nth, look) if not take else dict(ch, now=A.look(one, nth, look)['now'])]})
        tell(not isinstance(two, bytes) or dirt(two, nth) == dirt(one, nth), tag + ': the same once more leaves it clean')
        if k or not some:
            continue
        # after: played, dirty again
        played = soil(one, (nth,))
        kits = [q for q in T.by_slot(nth)[T.NECK] if q not in T.on(played, nth)]
        more, _ = A.prepare(played, {'npcWear': [{'inv': nth, 'kit': rnd.choice(kits), 'state': T.BASE}]})
        tell(not isinstance(more, bytes) or dirt(more, nth) == zero, tag + ': played and dirty, a chain put on: clean again', getattr(more, 'args', None))
        cash = next((i for i in money.scan(played)['items'] if i['kind'] == 'cash' and i['value'] + 1 <= (i.get('max') or 0)), None)
        if cash:
            m, _ = A.prepare(played, {'changes': [{**({'src': cash['src']} if 'src' in cash else {}), 'inv': cash['inv'], 'idx': cash['idx'], 'value': cash['value'], 'newValue': cash['value'] + 1}]})
            tell(isinstance(m, bytes) and dirt(m, nth) == zero and dirt(m, 1 - nth) == dirt(played, 1 - nth) and rest(m)[1] == rest(played)[1], tag + ': money alone: clean too, and nothing else of the looks differs', getattr(m, 'args', None))
        own, _ = A.prepare(played, {'changes': [A.look(played, nth, 'own')]})
        tell(not isinstance(own, bytes) or CO.same_but_clean(own, own) and not CO.same_but_clean(own, played), tag + ': the comparison of the tests knows a real difference')
        tell(not isinstance(own, bytes) or dirt(own, nth) == SOIL and not CO.somebody(C._state(C._section(own), nth), nth), tag + ': back to the own look: nothing is cleaned', (getattr(own, 'args', None), isinstance(own, bytes) and dirt(own, nth)))
    if not here[nth]:
        kits = [q for q in T.by_slot(nth)[T.NECK] if q not in T.on(b0, nth)]
        wear, _ = A.prepare(b0, {'npcWear': [{'inv': nth, 'kit': rnd.choice(kits), 'state': T.BASE}]})
        tell(not isinstance(wear, bytes) or dirt(wear, nth) == SOIL, '%s %s: a chain on the own look: nothing is cleaned' % (name, w))
    return tell.n, tell.bad


def edges():
    tell, b = T.Tell(), T.save(1)
    A = T.App()
    one, _ = A.prepare(soil(b), {'changes': [A.look(soil(b), 0, T.some_looks(0, random.Random(3), 1)[0])]})
    t = C._section(one)
    m = {k: v for k, v in CL.field_spans(t, 'lucia').items() if k in CO.FIELDS}
    gone = t
    for (x, y), _ in sorted(m.values(), reverse=True):
        k0 = gone.rfind(b'"$0x', 0, x)
        cut = gone[:k0].rstrip(b' ')
        gone = (cut[:-1] if cut.endswith(b',') else cut) + (gone[y:] if cut.endswith(b',') else gone[y + 1:])
    json.loads(gone)
    bare = C._file(one, gone)
    tell(CO.dirt(C._section(bare), 0) == {}, 'edges: the three values taken out of the entry')
    tell(CO.apply(soil(b), bare) == (bare, []), 'edges: an entry without the values: the save as it is')
    tell(CO.apply(one, one) == (one, []) and CO.apply(b, b) == (b, []), 'edges: nothing changed: nothing done')
    CO.ON = False
    tell(CO.apply(soil(b), soil(one)) == (soil(one), []), 'edges: the switch off')
    CO.ON = True
    import app
    tell(app._clean_on(b, b'JSAV no save') == b'JSAV no save', 'edges: a file that is no save: given back as it is, no error')
    return tell.n, tell.bad


def main():
    t0 = time.time()
    saves = [('learn%02d' % n, str(next(p for p in (r / 'learn' / ('save%02d.dat' % n) for r in T.ROOTS) if p.is_file()))) for n in range(1, 9)]
    saves += [('real ' + '/'.join(p.parts[-4:-2]), str(p)) for p in AWT.real_saves(12)]
    if len(sys.argv) > 1:
        saves = saves[:int(sys.argv[1])]
    jobs = [(name, path, n, 100 * i + n) for i, (name, path) in enumerate(saves) for n in (0, 1)]
    n, bad = edges()
    with ProcessPoolExecutor(8) as ex:
        for a, z in ex.map(job, jobs):
            n, bad = n + a, bad + z
    for x in bad:
        print('FAIL', x)
    print('%d saves, %d checks, %d failed, %d s' % (len(saves), n, len(bad), time.time() - t0))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
