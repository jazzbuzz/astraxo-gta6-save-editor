# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
"""2.4.1 THE OWN FACE IN THE OUTFIT WORN (characters._write_look, _charlooks). The owner's save of 2026-12-25, 4:26 AM: the game had taken the new face off
Jason and written his own face into the outfit he wore; after that nearly every person was refused on him ("The new look did not pass its own check").
On the 8 real saves of testdata/learn, read only, in memory: the own face, beard and hair are put into the outfit worn as the game did it, then
  persons   every person with a barber's beard, the ones Save Garage's writer refused, and some more, of both characters: each goes on, no piece of the own
            head is left in the outfit or in a look record, no head is there twice; the clothes and every other record are exactly those of the same person on the
            save as it was (but for her hoop earrings, which Save Garage's writer lets go with a face that stands in the outfit); the same person once more has nothing to do
  whole     some of them through the app's own Prepare (a temp folder: no PS5, no network), and back to the own look
Run: python -B engine/test_face_in_outfit.py        (about two minutes, 8 processes)"""
import random
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.stdout.reconfigure(errors='replace')
import characters as C                 # noqa: E402
import play_as as PA                   # noqa: E402
import test_stay_on as T               # noqa: E402
from sgx164 import charlooks as CL, lookrepair as LR     # noqa: E402

HARD = {1: ['giorgio_gallo', 'raul', 'elonzo', 'demon_exploder', 'dr_bill', 'tal_sk', 's_m_x_kl_bartenderdive_00', 'ped_e084e771', 's_m_x_aa_parkranger_00', 's_m_x_privatesecuritybodyguard_00'], 0: ['mandy', 'vicki']}


def with_face(b, n):
    """The save b with the own face, beard and hair of character n in the outfit worn, after the clothes (as the game wrote it)."""
    t = C._section(b)
    s, who = C._state(t, n), C.WHO[n]
    have = {k for k, _ in s['kits'][PA.MAIN]}
    own = [(k, st) for k, st in s['kits'][PA.BASE] if CL.group_of(who, k) in ('face', 'hair') and k not in have]
    return C._file(b, C._write(t, s['li'], [C._set(s, PA.MAIN, list(s['kits'][PA.MAIN]) + own)]))


def job(x):
    i, n, seed = x
    tell, rnd, who = T.Tell(), random.Random(seed), C.WHO[n]
    b0 = T.save(i)
    if C.read(b0)[n]['now'] != 'own':
        return tell.n, tell.bad
    b, tag0 = with_face(b0, n), 'save%02d %s' % (i, who)
    heads = lambda s, r: [k for k, _ in s['kits'].get(r) or [] if CL.is_head(who, k)]             # noqa: E731
    t = C._section(b)
    s0 = C._state(t, n)
    if not tell(heads(s0, PA.MAIN) and all(CL.C.OWN[who].get(k) for k in heads(s0, PA.MAIN)), tag0 + ': the own head stands in the outfit worn (made for the test)', heads(s0, PA.MAIN)):
        return tell.n, tell.bad
    t1 = C._section(b0)
    all_ = [x['id'] for x in C.looks() if x['inv'] == n and not x.get('whole')]
    beard = [x for x in all_ if (C._barber_of(n, x) or {}).get('beard')]
    looks = list(dict.fromkeys([x for x in HARD[n] if x in all_] + rnd.sample(beard, min(25, len(beard))) + rnd.sample(all_, 25)))
    for look in looks:
        tag = '%s %s' % (tag0, look)
        try:
            z = C._put_on(b, t, n, look, False)
        except Exception as e:                                       # noqa: BLE001
            tell(False, tag + ': goes on', (type(e).__name__, getattr(e, 'args', '')))
            continue
        s, face = C._state(z, n), [k for k, *_ in C._preset(n, look)['face'] if CL.is_head(who, k)]
        if face:
            left = {'%08x' % r: [k for k in heads(s, r) if k not in face] for r in [PA.MAIN] + list(s['faces'])}
            tell(not any(left.values()), tag + ': nothing of the own head is left', left)
            tell(len(heads(s, PA.MAIN)) == len(set(heads(s, PA.MAIN))), tag + ': no head twice in the outfit', heads(s, PA.MAIN))
        plain = C._state(C._put_on(b0, t1, n, look, False), n)       # the same person on the save as it was, without the own face in the outfit
        rest = lambda q: ([x for x in q['kits'][PA.MAIN] if CL.group_of(who, x[0]) is None and int(x[0], 16) not in LR.STORY_PIERCINGS[who]], {r: v for r, v in q['kits'].items() if r != PA.MAIN})   # noqa: E731
        tell(rest(s) == rest(plain), tag + ': the clothes and every other record are the ones of the save without it', [x for x in rest(plain)[0] if x not in rest(s)[0]][:4])
        try:
            tell(C._put_on(C._file(b, z), z, n, look, False) == z, tag + ': the same once more: nothing to do')
        except Exception as e:                                       # noqa: BLE001
            tell(False, tag + ': the same once more: nothing to do', (type(e).__name__, getattr(e, 'args', '')))
    A = T.App()
    for look in rnd.sample(looks, 2) + ([HARD[n][0]] if HARD[n][0] in all_ else []):
        z, _ = A.prepare(b, {'changes': [A.look(b, n, look)]})
        if tell(isinstance(z, bytes), '%s %s: a whole Prepare goes through' % (tag0, look), (getattr(z, 'code', z), str(getattr(z, 'detail', ''))[:200])):
            tell(C.read(z)[n]['now'] == look, '%s %s: it reads as that person' % (tag0, look), C.read(z)[n]['now'])
            back, _ = A.prepare(z, {'changes': [A.look(z, n, 'own')]})
            tell(isinstance(back, bytes) and C.read(back)[n]['now'] == 'own', '%s %s: and back to the own look' % (tag0, look), getattr(back, 'code', ''))
    return tell.n, tell.bad


def main():
    t0, jobs, n, bad = time.time(), [(i, k, 1000 * k + i) for i in range(1, 9) for k in (0, 1)], 0, []
    with ProcessPoolExecutor(8) as ex:
        for a, z in ex.map(job, jobs):
            n += a
            bad += z
    for x in bad[:400]:
        print('FAIL', *[str(y)[:300] for y in (x if isinstance(x, (list, tuple)) else [x])])
    print('test_face_in_outfit: %d checks, %d failed, %.0f s' % (n, len(bad), time.time() - t0))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
