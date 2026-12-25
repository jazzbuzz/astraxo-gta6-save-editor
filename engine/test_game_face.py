# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
"""2.2.0 THE NEW FACE SHOWS (engine/game_face.py): nothing of the player's own face lies over another person's. Astra XO by JazzBuzz, GPL-3.0.

The owner's PS5, 2026-12-23: every person they put on Lucia had the same dark face and the same bandana. Her shop make-up (four kits without a
name) and the second piece of her Dutch Braids stayed in the look records. Real saves of this PC, read only, in memory (testdata and the
newest downloads); the app's own Prepare runs on a temp folder (no PS5, no network, nothing of the user's).
  swap     own look with Sultry Grunge, with the braids' headband, with the four gold pins, and one with none of them: a story person, a street
           person, only the face of one, a second person over the first: none of it is left in any look record, no make-up is marked worn, one
           hairstyle; read again it is that person and needs no "put it on again"; "Back to Lucia" gives the first save back byte for byte
  repair   a save an earlier version made (the same person with those kits still in it): read as "put it on again"; picking the person once
           more takes them out, and once more after that changes nothing. The newest real downloads that have it too
  paint    make-up picked for the person goes on and stays over the next Prepare; it goes with the next person; Sultry Grunge is refused
  barber   another hairstyle on the own look: the headband goes with the braids, the make-up stays; "Your hair before" brings both back
  jason    his looks: not one byte of it is his
Run: python -B -X utf8 engine/test_game_face.py [part ...]        (PROCS=n processes, 6 by default)"""
import collections
import glob
import hashlib
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.stdout.reconfigure(errors='replace')
import characters as C      # noqa: E402
import clean_on as CO       # noqa: E402
import game_face as GF      # noqa: E402
import play_as as PA        # noqa: E402
from sgx164 import charlooks as CL  # noqa: E402

T0 = time.time()
STORY = ('viper', 'alicia', 'vicki', 'mandy', 'demon_save', 'nicole')
STREET = ('a_f_x_aa_activewear_casual_mixed_low_00', 's_f_x_aa_airlineattendant_00')
FACES = ('mandy', 'vicki')                                   # persons whose face alone can go on (Take from this NPC)


class Tell:
    def __init__(self):
        self.n, self.bad = 0, []

    def __call__(self, ok, what, more=''):
        self.n += 1
        if not ok:
            self.bad.append('%s -- %s' % (what, str(more)[:500]))
        return bool(ok)


def same_looks(new, start):
    """The look section of the save new is that of start byte for byte, but for a character who is clean in new (2026-12-25, clean_on.py: who wore somebody
    else stays clean: exactly those three values, at exactly 0)."""
    a, z = C._section(new), C._section(start)
    return a == z or CO._put(a, (0, 1))[0] == CO._put(z, (0, 1))[0] and all(CO.dirt(a, n) in (CO.dirt(z, n), {k: CO.FIELDS[k] for k in CO.dirt(z, n)}) for n in (0, 1))


def files():
    roots = [HERE / 'testdata', Path.home() / 'Desktop' / 'gta6-save-editor-main' / 'engine' / 'testdata']
    out = next((x for x in (sorted(glob.glob(str(r / '*' / 'save*.dat'))) for r in roots) if x), [])
    more = glob.glob(str(Path.home() / 'GTA6SaveEditor' / 'consoles' / '*' / 'sessions' / '*' / 'dec' / '**' / 'SARC*'), recursive=True)
    return out + sorted(more, key=os.path.getmtime, reverse=True)[:60]


def marks(b):
    """(who is on Lucia, what of the three her base look holds) or None for a file that is no save with her."""
    try:
        s = C._state(C._section(b), 0)
        r = next(x for x in C.read(b) if x['inv'] == 0)
    except Exception:  # noqa: BLE001 (an older or empty file)
        return None
    base = {k for k, _ in s['kits'][PA.BASE]}
    got = [n for n, ks in (('paint', GF.STORY_KITS), ('band', {'fe12bff8'}), ('pins', {'b6c810bf'}), ('other', GF.KITS - GF.STORY_KITS)) if base & ks]
    return r['now'], got, bool(r.get('again'))


def cases():
    """{'own': [(path, marks)], 'faulty': [path]}: up to 3 different own looks of each kind and 2 plain ones; up to 4 saves with the fault."""
    own, faulty, seen, n = [], [], set(), collections.Counter()
    for p in files():
        h = hashlib.sha256(Path(p).read_bytes()).hexdigest()
        if h in seen:
            continue
        seen.add(h)
        m = marks(Path(p).read_bytes())
        if m is None:
            continue
        now, got, again = m
        if now == 'own':
            key = '+'.join(got) or 'plain'
            if n[key] < (3 if got else 2):
                n[key] += 1
                own.append((p, got))
        elif now != 'mixed' and got and len(faulty) < 4:
            faulty.append(p)
    return {'own': own, 'faulty': faulty}


def left(b, brought=()):
    """{look record: the kits of the player's own face still in it}, and more than one hairstyle's pieces."""
    s = C._state(C._section(b), 0)
    out = {}
    for k in dict.fromkeys(C.FIVE + tuple(s['faces'])):
        kits = [x for x, _ in s['kits'].get(k) or []]
        bad = [x for x in kits if x in GF.KITS and x not in brought] if not C._own_head(0, s) else []
        bad += [x for main, more in GF.SECOND.items() for x in more if x in kits and main not in kits and any(CL.is_style_kit('lucia', y) for y in kits)]
        if bad:
            out['%08x' % k] = bad
    return out


def flagged(b):
    return GF.kept(C._text_of(b, C.INV) or b'', 'lucia')


def row(b, inv=0):
    return next(x for x in C.read(b) if x['inv'] == inv)


def shown(tell, z, look, tag, part=None):
    r = row(z)
    tell(not left(z, C._brought(0, look)), tag + ': nothing of her own face or hair is left over it', left(z, C._brought(0, look)))
    if part != 'hair':
        tell(not flagged(z), tag + ': no make-up of the shop is marked worn', flagged(z))
    if part is None:
        tell(r['now'] == look and not r.get('again'), tag + ': reads as that person, nothing to put on again', (r['now'], r.get('again')))
        base = [k for k, _ in C._state(C._section(z), 0)['kits'][PA.BASE]]
        tell(sum(CL.is_style_kit('lucia', k) for k in base) <= 1, tag + ': not two hairstyles', [k for k in base if CL.is_style_kit('lucia', k)])


def App():
    import test_stay_on as T
    return T.App()


def why(A, e):
    return (getattr(e, 'code', ''), A.app._fail_more(e) if isinstance(e, Exception) else '')


# ---- swap
def swap(job):
    path, got, look = job
    tell, b0, A = Tell(), Path(path).read_bytes(), App()
    tag = 'swap %s (%s) %s' % (Path(path).parent.name[-15:] + '/' + Path(path).name, '+'.join(got) or 'plain', look)
    look, _, part = look.partition(':')
    z, _ = A.prepare(b0, {'changes': [dict(A.look(b0, 0, look, not part), **({'take': [part]} if part else {}))]})
    if not tell(isinstance(z, bytes), tag + ': it goes on', why(A, z)):
        return tell.n, tell.bad
    shown(tell, z, look, tag, part or None)
    two = 'mandy' if look != 'mandy' else 'viper'
    z2, _ = A.prepare(z, {'changes': [A.look(z, 0, two, True)]})
    if tell(isinstance(z2, bytes), tag + ' then %s: it goes on' % two, why(A, z2)):
        shown(tell, z2, two, tag + ' then ' + two)
        back, _ = A.prepare(z2, {'changes': [A.look(z2, 0, 'own')]})
        if tell(isinstance(back, bytes), tag + ': back to Lucia', why(A, back)):
            was = z if part == 'hair' else b0            # (only the hair of somebody: she is still Lucia, with that hair, before the next person)
            tell(same_looks(back, was), tag + ': back to Lucia: her look records byte for byte')
            tell(flagged(back) == flagged(was), tag + ': back to Lucia: her make-up is marked as before', (flagged(back), flagged(was)))
    return tell.n, tell.bad


# ---- repair
def spoil(b0, z):
    """What an earlier version left: z with the kits of b0's base look that this module takes out, and her make-up marked worn."""
    s0, s = C._state(C._section(b0), 0), C._state(C._section(z), 0)
    mine = [x for x in s0['kits'][PA.BASE] if x[0] in GF.KITS | GF.SECOND_KITS]
    t = C._write(C._section(z), s['li'], [C._set(s, PA.BASE, s['kits'][PA.BASE] + [x for x in mine if x not in s['kits'][PA.BASE]])])
    inv = C._text_of(z, C.INV)
    on = {r['pos'] for r in GF.rows(C._text_of(b0, C.INV), 'lucia') if r['on']}
    return mine, C._file(z, {C.SEC: t, C.INV: GF.put(inv, 'lucia', {r['pos']: r['pos'] in on for r in GF.rows(inv, 'lucia')})})


def repair(job):
    path, look = job
    tell, b0, A = Tell(), Path(path).read_bytes(), App()
    tag = 'repair %s %s' % (Path(path).parent.name[-15:] + '/' + Path(path).name, look or '')
    if look:
        z, _ = A.prepare(b0, {'changes': [A.look(b0, 0, look, True)]})
        if not isinstance(z, bytes):
            tell(False, tag + ': it goes on', why(A, z))
            return tell.n, tell.bad
        mine, z = spoil(b0, z)
        tell(mine, tag + ': the save has something to spoil it with')
    else:                                                    # a real download an earlier version made
        z, look = b0, row(b0)['now']
        tag += look
    r = row(z)
    tell(r['now'] == look and r.get('again') is True, tag + ': the fault is seen: put it on again', (r['now'], r.get('again')))
    y, _ = A.prepare(z, {'changes': [A.look(z, 0, look, True)]})
    if tell(isinstance(y, bytes), tag + ': the same person again', why(A, y)):
        shown(tell, y, look, tag + ' again')
        x, _ = A.prepare(y, {'changes': [A.look(y, 0, look, True)]})
        tell(x == y or getattr(x, 'code', '') == 'no_change', tag + ': once more changes nothing', why(A, x) if isinstance(x, Exception) else 'other bytes')
    return tell.n, tell.bad


# ---- paint
def paint(job):
    import cosmetics as K
    path, look = job
    tell, b0, A = Tell(), Path(path).read_bytes(), App()
    tag = 'paint %s %s' % (Path(path).parent.name[-15:] + '/' + Path(path).name, look)
    for item in ('ee5091b3', '6f7e211c', '9361e8e3', '747a2e80'):
        on = {'lucia': {'on': [item]}}
        z, _ = A.prepare(b0, {'changes': [A.look(b0, 0, look, True)], 'cosmetics': on})
        if not tell(isinstance(z, bytes), '%s %s: picked with the person' % (tag, item), why(A, z)):
            continue
        base = {k for k, _ in C._state(C._section(z), 0)['kits'][PA.BASE]}
        r = row(z)
        tell(set(GF.MAKEUP[item]) <= base and not base & (GF.KITS - set(GF.MAKEUP[item])), '%s %s: it is on, and only it' % (tag, item), sorted(base & GF.KITS))
        tell([x[0] for x in flagged(z)] == [item], '%s %s: it is marked worn' % (tag, item), flagged(z))
        tell(r['now'] == look and not r.get('again'), '%s %s: no fault' % (tag, item), (r['now'], r.get('again')))
        have = K.read(z)['characters']['lucia']['have']
        tell((have.get(item) or {}).get('worn'), '%s %s: read as worn' % (tag, item), have.get(item))
        y, _ = A.prepare(z, {'changes': [], 'barber': {'lucia': {'style': 'a187dec1'}}})
        if tell(isinstance(y, bytes), '%s %s: another hairstyle for the person' % (tag, item), why(A, y)):
            tell(set(GF.MAKEUP[item]) <= {k for k, _ in C._state(C._section(y), 0)['kits'][PA.BASE]}, '%s %s: still on after the next Prepare' % (tag, item))
        two = 'vicki' if look != 'vicki' else 'mandy'
        x, _ = A.prepare(z, {'changes': [A.look(z, 0, two, True)]})
        if tell(isinstance(x, bytes), '%s %s: then %s' % (tag, item, two), why(A, x)):
            shown(tell, x, two, '%s %s then %s' % (tag, item, two))
        break
    for body in ({'changes': [A.look(b0, 0, look, True)], 'cosmetics': {'lucia': {'on': [GF.STORY]}}},):
        e = A.check(b0, body)
        tell(isinstance(e, Exception) and e.code == 'cosmetics_look_face' and getattr(e, 'piece', None) == GF.STORY, tag + ': Sultry Grunge is refused on a person', why(A, e))
    return tell.n, tell.bad


# ---- barber
def barber(job):
    path, got = job
    tell, b0, A = Tell(), Path(path).read_bytes(), App()
    tag = 'barber %s (%s)' % (Path(path).parent.name[-15:] + '/' + Path(path).name, '+'.join(got))
    z, _ = A.prepare(b0, {'changes': [], 'barber': {'lucia': {'style': 'a187dec1'}}})
    if not tell(isinstance(z, bytes), tag + ': another hairstyle', why(A, z)):
        return tell.n, tell.bad
    kits = {k for v in C._state(C._section(z), 0)['kits'].values() for k, _ in v or []}
    tell(not left(z), tag + ': the second piece of the old hairstyle went with it', left(z))
    if 'paint' in got:
        tell(GF.STORY_KITS <= kits and flagged(z) == flagged(b0), tag + ': on her own face her make-up stays', (sorted(GF.STORY_KITS & kits), flagged(z)))
    import hair_before as HB
    try:
        HB.snapshot(A.app._barber_mod()[0], b0, 'lucia')
    except HB.HairBeforeError:                               # (a save whose hair rows are laid out another way: nothing is kept, as before 2.2.0)
        return tell.n, tell.bad
    back, _ = A.prepare(z, {'changes': [], 'barber': {'lucia': {'before': True}}})
    if tell(isinstance(back, bytes), tag + ': the hair before', why(A, back)):
        tell(C._section(back) == C._section(b0), tag + ': the hair before: her look records byte for byte')
    return tell.n, tell.bad


# ---- rare: a make-up nobody knows the kits of is marked worn (review 2026-12-23: Lucia's briefs and costume pieces were taken for it)
FAKE = 'a5b6c7d8'


def rare(job):
    path, look = job
    tell, b0, A = Tell(), Path(path).read_bytes(), App()
    tag = 'rare %s %s' % (Path(path).parent.name[-15:] + '/' + Path(path).name, look)
    inv = C._text_of(b0, C.INV)
    r = next(x for x in GF.rows(inv, 'lucia') if x['item'] not in GF.MAKEUP)
    mark = C._file(b0, {C.INV: GF.put(inv, 'lucia', {x['pos']: x is r or x['pos'] == r['pos'] for x in GF.rows(inv, 'lucia')})})
    tell([x[0] for x in flagged(mark)] == [r['item']], tag + ': the rare make-up is marked worn')
    s = C._state(C._section(mark), 0)
    painted = C._file(mark, {C.SEC: C._write(C._section(mark), s['li'], [C._set(s, PA.BASE, s['kits'][PA.BASE] + [(FAKE, s['kits'][PA.BASE][-1][1])])])})
    who, _, part = look.partition(':')
    step = lambda b, x, dressed, take: A.prepare(b, {'changes': [dict(A.look(b, 0, x, dressed), **({'take': [take]} if take else {}))]})[0]
    two = 'viper' if who != 'viper' else 'mandy'
    kits = lambda b: {k: [x for x in v or [] if x[0] != FAKE] for k, v in C._state(C._section(b), 0)['kits'].items()}
    for dressed in ((False,) if part else (False, True)):
        plain = step(GF_off(b0), who, dressed, part)
        for name, b in (('marked', mark), ('with its unknown kit', painted)):
            t = '%s %s, %s' % (tag, 'dressed' if dressed else 'without clothes', name)
            z = step(b, who, dressed, part)
            if not tell(isinstance(z, bytes) and isinstance(plain, bytes), t + ': it goes on', (why(A, z), why(A, plain))):
                continue
            tell(kits(z) == kits(plain), t + ': every look record is the one without the mark, none of her clothes went', [
                ('%08x' % k, sorted({x for x, _ in kits(plain)[k]} ^ {x for x, _ in kits(z).get(k, [])})) for k in kits(plain) if kits(plain)[k] != kits(z).get(k)][:4])
            tell(not any(k == FAKE for v in C._state(C._section(z), 0)['kits'].values() for k, _ in v or []) and not flagged(z), t + ': the make-up is off')
            z2 = step(z, two, dressed, None)
            if tell(isinstance(z2, bytes), t + ', then %s' % two, why(A, z2)):
                back, _ = A.prepare(z2, {'changes': [A.look(z2, 0, 'own')]})
                if tell(isinstance(back, bytes), t + ': back to Lucia', why(A, back)):
                    tell(same_looks(back, b) and flagged(back) == flagged(b), t + ': back to Lucia: all as it was', flagged(back))
    return tell.n, tell.bad


def GF_off(b):
    return C._file(b, {C.INV: GF.off(C._text_of(b, C.INV), 'lucia')}) if flagged(b) else b


# ---- marks: what the check of a choice lets through
def marks_rule(_):
    tell, w = Tell(), dict(look='mandy', here=None, own=None, rest={})
    a, x = ['ee5091b3', '-5'], ['9361e8e3', '7']
    rows = [{'item': i, 'guid': g, 'on': False} for i, g in (a, x)]
    for look, rest, old, new, ok in (('mandy', {}, [a], [], True), ('mandy', {}, [a], [a], True), ('mandy', {}, [a], [x], False), ('mandy', {}, [], [x], False),
                                     ('mandy', {}, [a], [a, x], False), (None, {}, [a], [], False), (None, {}, [a], [a], True), ('own', {'makeup': [a]}, [], [a], True),
                                     ('own', {'makeup': [a]}, [], [x], False), ('own', {'makeup': [a]}, [], [], False), ('own', {}, [], [a], True), ('own', {}, [], [a, x], False)):
        tell(C._marks_ok(dict(w, look=look, rest=rest), old, new, rows) is ok, 'marks: %s %s: %s -> %s is %s' % (look, rest, old, new, ok))
    return tell.n, tell.bad


# ---- jason
def jason(job):
    path, look = job
    tell, b0, A = Tell(), Path(path).read_bytes(), App()
    tag = 'jason %s %s' % (Path(path).parent.name[-15:] + '/' + Path(path).name, look)
    s = C._state(C._section(b0), 1)
    tell(C._left_over(1, s) == {} and GF.rows(C._text_of(b0, C.INV), 'jason') == [], tag + ': nothing to take out')
    z, _ = A.prepare(b0, {'changes': [A.look(b0, 1, look, True)]})
    if tell(isinstance(z, bytes), tag + ': it goes on', why(A, z)):
        r = row(z, 1)
        tell(r['now'] == look and not r.get('again'), tag + ': reads as that person', (r['now'], r.get('again')))
        a, y = C._state(C._section(b0), 0), C._state(C._section(z), 0)
        tell({k: v for k, v in a['kits'].items() if k in C.FIVE} == {k: v for k, v in y['kits'].items() if k in C.FIVE} and flagged(z) == flagged(b0), tag + ': Lucia keeps her face and make-up')
    return tell.n, tell.bad


def jobs(want):
    c = cases()
    own = c['own']
    marked = [x for x in own if set(x[1]) & {'paint', 'band', 'pins'}]
    out = []
    if 'swap' in want:
        for i, (p, got) in enumerate(own):
            looks = STORY + STREET + tuple(f + ':face' for f in FACES) + ('vicki:hair',) if got else STORY[i % 2::3] + STREET[:1]
            out += [('swap', (p, got, x)) for x in looks]
    if 'repair' in want:
        out += [('repair', (p, x)) for p, got in marked for x in ('viper', 'vicki')] + [('repair', (p, None)) for p in c['faulty']]
    if 'paint' in want:
        out += [('paint', (p, x)) for p, _ in own[:4] for x in ('viper', 'mandy')]
    if 'barber' in want:
        out += [('barber', x) for x in marked]
    if 'rare' in want:
        some = [p for p in [str(HERE / 'testdata' / 'learn' / 'save01.dat')] + [p for p, _ in own] if any(x['item'] not in GF.MAKEUP for x in GF.rows(C._text_of(Path(p).read_bytes(), C.INV) or b'', 'lucia'))]
        out += [('rare', (p, x)) for p in dict.fromkeys(some[:3]) for x in ('mandy', 'mandy:face', 'vicki')] + [('marks', None)]
    if 'jason' in want:
        out += [('jason', (p, x)) for p, _ in own[:3] for x in ('raul', 'lord_demon')]
    print('own looks: %s; saves of an earlier version with the fault: %d' % (dict(collections.Counter('+'.join(g) or 'plain' for _, g in own)), len(c['faulty'])))
    return out, bool(marked)


PARTS = {'swap': swap, 'repair': repair, 'paint': paint, 'barber': barber, 'rare': rare, 'marks': marks_rule, 'jason': jason}


def run(x):
    name, job = x
    try:
        return name, PARTS[name](job)
    except Exception:  # noqa: BLE001 (a case that breaks is one FAIL; the others run)
        import traceback
        return name, (1, ['%s %r broke: %s' % (name, job, traceback.format_exc()[-900:])])


def main():
    want = [x for x in sys.argv[1:] if x in PARTS] or list(PARTS)
    todo, marked = jobs(want)
    n, bad, by = 0, [], collections.Counter()
    if not marked:
        print('  no save here holds her make-up or headband: only the plain cases ran')
    with ProcessPoolExecutor(int(os.environ.get('PROCS') or 6)) as ex:
        for name, (m, b) in ex.map(run, todo):
            n += m
            bad += b
            by[name] += m
    for x in bad:
        print('    FAIL', x)
    print('test_game_face: %d/%d passed   (%d jobs, %s, %.0f s)' % (n - len(bad), n, len(todo), dict(by), time.time() - T0))
    sys.exit(1 if bad or not n else 0)


if __name__ == '__main__':
    main()
