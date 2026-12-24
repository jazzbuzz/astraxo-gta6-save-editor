# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
"""2.2.0 Shop cosmetics (cosmetics.py, Trial): grillz, nail polish, make-up and face piercings as the game writes them. Astra XO by JazzBuzz, GPL-3.0.

On about 20 real saves of this PC (read only, in memory; the 8 of testdata/learn and the downloaded saves with the most cosmetics), each
for both characters; the app's own Prepare and check run on a temp folder (no PS5, no network, nothing of the user's):
  read     what read() says is worn is what the game wrote: the flagged grill, polish or make-up is the one worn, every piercing in the base
           look is worn; nothing worn that the base look does not hold
  write    one piece of each kind on (not worn before), another one in its place, off, the same choice again changes nothing, all kinds
           together; every other section byte for byte, the other character untouched, the looks section changed only in this
           character's base look and its copies; the piece worn by the game itself picked again: the save stays byte for byte
  prepare  through the app: cosmetics with hair, a tattoo and a Character Swap in one Prepare; then a save in the game, a second swap,
           back to the own look: the grill and polish put on stay on and come back with the own look
  away     (2026-12-23) taken off over another character's look, or in the Prepare of the swap: not back with the own look
  blocked  (2026-12-23) read()'s 'blocked' (a make-up worn that no list knows) is exactly what apply refuses, said before Prepare
  theirs   (2026-12-23) the other character's piece written in by another tool: read and view name it, only 'off' takes it, the save as before
  refuse   not offered, unknown, two of one kind, a piercing on another character's face: Prepare and the check refuse with the same code,
           naming who, which kind and which piece; the check writes nothing
Run: python -B engine/test_cosmetics.py [part ...]        (about two minutes with 4 processes; PROCS=8 for 8)"""
import hashlib
import json
import os
import random
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.stdout.reconfigure(errors='replace')
import cosmetics as K               # noqa: E402
from sgx import featurelib as fl    # noqa: E402
from sgx import guns                # noqa: E402
from sgx import money as SM         # noqa: E402
from sgx164 import charlooks as CL  # noqa: E402

T0 = time.time()
WHO = K.WHO
CONSOLES = Path.home() / 'GTA6SaveEditor' / 'consoles'


def saves():
    """[(name, path)]: the 8 learn saves and up to 12 downloaded saves (newest sessions first) that hold grillz, polish or piercings."""
    import test_stay_on as T
    out = []
    for n in range(1, 9):
        try:
            T.save(n)
            out.append(('save%02d' % n, next(str(p) for p in (r / 'learn' / ('save%02d.dat' % n) for r in T.ROOTS) if p.is_file())))
        except StopIteration:
            pass
    if CONSOLES.is_dir():
        seen, more = set(), []
        for p in sorted(CONSOLES.glob('*/sessions/*/dec/sdimg_SAVEDATASARC*/SARC*'), reverse=True):
            try:
                b = p.read_bytes()
            except OSError:
                continue
            h = hashlib.sha1(b).hexdigest()
            if h in seen:
                continue
            seen.add(h)
            if any(x in b for x in (b'3fc7a60f', b'2d949f89', b'492b56b6', b'b29f0bb8', b'e232732e', b'01c26b79', b'f7eb8cb6')):
                more.append(('dl-' + h[:8], str(p)))
            if len(more) >= 12 or len(seen) > 400:
                break
        out += more
    v2 = next((p for p in (r / 'vehicles' / 'save02.dat' for r in T.ROOTS) if p.is_file()), None)
    if v2:                                       # 2026-12-23: Lucia wears a make-up no list knows (Subtle Natural): part 'blocked'
        out.append(('veh02', str(v2)))
    return out


def looks_of(b, who):
    """{record: kits} and the other parts of the character's entry (to tell what changed)."""
    t = fl.Save(b).text(CL.LOOKS)
    doc = json.loads(t)
    e = next(x for x in doc[fl.CODE][fl.key(CL.LOOKS)][CL.K_OUTFITS] if x.get('$key') == '0x%08x' % CL.P.OUTFIT_KEY[who])
    return e


class Tell:
    def __init__(self):
        self.n, self.bad = 0, []

    def __call__(self, ok, what):
        self.n += 1
        if not ok:
            self.bad.append(what)


def _same_outside(tell, b, out, who, tag):
    """Every section but the looks and the inventory byte for byte; the other character's look entry the same; in this character's
    entry only look records changed."""
    s0, s1 = fl.Save(b), fl.Save(out)
    keep = {s0.index(CL.LOOKS), s0.index(SM.SEC_INV)}
    tell(len(s0.secs) == len(s1.secs) and all(x == y for i, (x, y) in enumerate(zip(s0.secs, s1.secs)) if i not in keep), tag + ': other sections')
    other = WHO[1 - WHO.index(who)]
    tell(looks_of(b, other) == looks_of(out, other), tag + ': the other character untouched')
    a, z = looks_of(b, who), looks_of(out, who)
    ra = {r.get('$key'): r for r in a[CL.K_SAVED]}
    rz = {r.get('$key'): r for r in z[CL.K_SAVED]}
    moved = [k for k in ra if ra[k] != rz.get(k)]
    tell(set(ra) == set(rz) and all(int(k, 16) in K.LOOK_RECS for k in moved), tag + ': only look records changed (%s)' % moved)
    tell({k: v for k, v in a.items() if k != CL.K_SAVED} == {k: v for k, v in z.items() if k != CL.K_SAVED}, tag + ': cache and pointers untouched')


def worn(b):
    return {w: {i for i, v in c['have'].items() if v['worn']} for w, c in K.read(b)['characters'].items()}


def offered(who, kind):
    return [r for r in K.offer()[who] if r['kind'] == kind and r['ok']]


# ---- read
def part_read(job):
    name, path = job
    tell, b = Tell(), Path(path).read_bytes()
    s, t, it = K._texts(b)
    _, invs = guns._inventories(it)
    for who in WHO:
        try:
            c = K._char(t, invs, who)
        except K.CosmeticsError:
            continue
        base = {k for k, _ in c['recs'][K.BASE_REC][1]}
        for kind in K.KINDS:
            w = K._worn(c, who, kind)
            tell(all(all(k in base for k, _ in K._by()[who][i]['_kits']) for i in w), '%s %s %s: worn means in the base look' % (name, who, kind))
            fl_ = ['%08x' % x['item'] for x in c['rows'].get(kind, []) if x['eq']]
            for i in fl_:
                r = K._by()[who].get(i)
                if r and r['ok'] and kind in ('teeth', 'nails') and i in base:
                    tell(i in w, '%s %s %s: the flagged %s is read as worn' % (name, who, kind, i))
            if kind == 'piercings':
                ins = [k for k in base if k in K._kind_kits(who, kind)]
                tell(sorted(ins) == sorted(w), '%s %s: every piercing in the base look is worn' % (name, who))
            if kind in K.ONE:
                tell(len(w) <= 1 or kind == 'nails', '%s %s %s: one worn' % (name, who, kind))
    return tell.n, tell.bad


# ---- write
def part_write(job):
    name, path = job
    tell, b = Tell(), Path(path).read_bytes()
    rnd = random.Random(name)
    try:
        now = worn(b)
    except K.CosmeticsError:
        return 0, []
    for who in WHO:
        st = K.read(b)['characters'][who]
        if st['problem']:
            continue
        face = st.get('face')
        allon = []
        for kind in ('teeth', 'nails', 'makeup', 'piercings'):
            if kind == 'piercings' and face or kind in (st.get('blocked') or {}):   # (2026-12-23: a kind read() says is blocked: part 'blocked')
                continue
            free = [r for r in offered(who, kind) if r['id'] not in now[who]]
            tag = '%s %s %s' % (name, who, kind)
            if face:                                       # 2.2.0: a make-up that draws Lucia's own brows never goes on another person's face: refused, nothing written
                for r in (r for r in free if r['id'] in K.D.OWN_FACE):
                    try:
                        K.apply(b, {who: {'on': [r['id']]}})
                        tell(False, '%s on %s: went on over another face' % (tag, r['id']))
                    except K.CosmeticsError as e:
                        tell(e.code == 'look_face' and e.who == who and e.piece == r['id'], '%s on %s: %s %s' % (tag, r['id'], e.code, e.detail))
                free = [r for r in free if r['id'] not in K.D.OWN_FACE]
            if len(free) < 2:
                continue
            a, z = rnd.sample(free, 2)
            try:
                o1, log = K.apply(b, {who: {'on': [a['id']]}})
            except K.CosmeticsError as e:
                # a make-up worn that no list knows (read()'s 'blocked' said so before): refused with the piece and the worn one, nothing written
                bl = (st.get('blocked') or {}).get(kind)
                if bl:
                    tell(e.code == 'worn_unknown' and e.who == who and e.piece == a['id'] and e.detail == bl['id'], '%s on %s: blocked by %s, but %s %s' % (tag, a['id'], bl['id'], e.code, e.detail))
                    continue
                # a full inventory takes no new row (the game's limit): refused with who and the piece; an owned one still goes on
                tell(e.code == 'items_limit' and e.who == who and e.piece == a['id'], '%s on %s: %s %s' % (tag, a['id'], e.code, e.detail))
                have = K.read(b)['characters'][who]['have']
                mine = [r for r in free if have.get(r['id'], {}).get('owned')]
                if e.code != 'items_limit' or len(mine) < 2:
                    continue
                a, z = rnd.sample(mine, 2)
                o1, log = K.apply(b, {who: {'on': [a['id']]}})
            tell(a['id'] in worn(o1)[who] and log and log[0]['did'] == 'on', tag + ': on')
            _same_outside(tell, b, o1, who, tag + ' on')
            tell(K.apply(o1, {who: {'on': [a['id']]}})[0] == o1, tag + ': the same again changes nothing')
            if kind != 'piercings' or a['_zone'] == z['_zone']:
                try:
                    o2, _ = K.apply(o1, {who: {'on': [z['id']]}})
                except K.CosmeticsError as e:           # the row of the first one filled the inventory: the game's limit, named
                    tell(e.code == 'items_limit' and e.who == who and e.piece == z['id'], tag + ': replace: %s' % e.code)
                    o2 = None
                if o2 is not None:
                    w2 = worn(o2)[who]
                    tell(z['id'] in w2 and a['id'] not in w2, tag + ': another one in its place')
                    _same_outside(tell, o1, o2, who, tag + ' replace')
            o3, _ = K.apply(o1, {who: {'off': [a['id']]}})
            h3 = K.read(o3)['characters'][who]['have']
            tell(a['id'] not in worn(o3)[who] and h3.get(a['id'], {}).get('owned'), tag + ': off, the row stays')
            tell(K.apply(o3, {who: {'off': [a['id']]}})[0] == o3, tag + ': off again changes nothing')
            if kind != 'piercings':
                allon.append(a['id'])
        if allon:
            o, _ = K.apply(b, {who: {'on': allon}})
            tell(set(allon) <= worn(o)[who], '%s %s: all kinds together' % (name, who))
            _same_outside(tell, b, o, who, '%s %s all' % (name, who))
        # (code review 2026-12-23) two piercings, one of them owned but not worn, in one go and in both orders: both on, one flagged row at most
        zones = {}
        for r in offered(who, 'piercings'):
            if r['id'] not in now[who]:
                zones.setdefault(r['_zone'], r['id'])
        two, own = list(zones.values())[:2], None
        if len(two) == 2 and not face:
            try:
                own = K.apply(K.apply(b, {who: {'on': two}})[0], {who: {'off': two}})[0] and K.apply(K.apply(b, {who: {'on': two[:1]}})[0], {who: {'off': two[:1]}})[0]
            except K.CosmeticsError as e:                # the game's limit of the inventory (said above for one piece)
                tell(e.code == 'items_limit', '%s %s: two piercings: %s' % (name, who, e.code))
        if own:
            for order in (two, two[::-1]):
                try:
                    o, _ = K.apply(own, {who: {'on': order}})
                    tell(set(two) <= worn(o)[who], '%s %s: an owned piercing and a new one %s: both on' % (name, who, order))
                except K.CosmeticsError as e:
                    tell(False, '%s %s: an owned piercing and a new one %s: %s' % (name, who, order, e.code))
        # what the game itself wears, picked again: the save stays as it is
        _, t, it = K._texts(b)
        c = K._char(t, guns._inventories(it)[1], who)
        for i in [i for i in now[who] if K._by()[who][i]['kind'] in ('teeth', 'nails', 'piercings')]:
            if K._done(c, who, K._by()[who][i]):
                tell(K.apply(b, {who: {'on': [i]}})[0] == b, '%s %s: the game\'s own %s picked again is byte for byte' % (name, who, i))
    return tell.n, tell.bad


# ---- prepare
def part_prepare(job):
    name, path = job
    import test_stay_on as T
    from sgx import tattoos as TT
    tell, b, A = Tell(), Path(path).read_bytes(), T.App()
    rnd = random.Random(name + 'p')
    st = K.read(b)['characters']
    for nth, who in enumerate(WHO):
        if st[who]['problem']:
            continue
        teeth = [r['id'] for r in offered(who, 'teeth') if r['id'] not in worn(b)[who]]
        if not teeth:
            continue
        pick = {who: {'on': [rnd.choice(teeth)] + ([rnd.choice([r['id'] for r in offered(who, 'nails')])] if who == 'lucia' else [])}}
        tag = '%s %s' % (name, who)
        hair = {'lucia': {'style': 'a187dec1'}} if who == 'lucia' else {'jason': {'beard': 'dd236196'}}
        tat = next((v['id'] for _, v in sorted(TT.OFFER.items()) if v.get('who') == who and not v.get('retired')), None)
        body = {'cosmetics': pick, 'barber': hair}
        if tat is not None:
            body['tattoos'] = {'add': [{'owner': who, 'item': tat}]}
        out, _ = A.prepare(b, body)
        if not isinstance(out, bytes):
            out, _ = A.prepare(b, {'cosmetics': pick, 'barber': hair})          # a tattoo this save cannot take: hair and cosmetics only
        tell(isinstance(out, bytes) and set(pick[who]['on']) <= worn(out)[who], tag + ': with hair (and a tattoo) in one Prepare: %s' % (getattr(out, 'code', '') or ''))
        ck = A.check(b, {'cosmetics': pick, 'barber': hair})
        tell(isinstance(ck, dict) and ck.get('ok'), tag + ': the check says yes')
        looks = T.some_looks(nth, rnd, 2)
        o1, _ = A.prepare(b, {'changes': [A.look(b, nth, looks[0])], 'cosmetics': pick})
        if not isinstance(o1, bytes):
            tell(False, tag + ': swap + cosmetics: %s' % o1.code)
            continue
        tell(set(pick[who]['on']) <= worn(o1)[who], tag + ': on over a swap in the same Prepare (%s)' % looks[0])
        # 2026-12-24: the same person put on once more (Niko Bellic's recipe writes whole records: his second time took the own grill off)
        for look in [looks[0]] + ['hitman'] * (who == 'jason'):
            n1 = o1 if look == looks[0] else A.prepare(b, {'changes': [A.look(b, nth, look)], 'cosmetics': pick})[0]
            n2 = A.prepare(n1, {'changes': [A.look(n1, nth, look)]})[0] if isinstance(n1, bytes) else n1
            tell(isinstance(n1, bytes) and set(pick[who]['on']) <= worn(n2 if isinstance(n2, bytes) else n1)[who] and (isinstance(n2, bytes) or n2.code == 'no_change'),
                 tag + ': still on when %s is put on once more (%s)' % (look, 'written' if isinstance(n2, bytes) else getattr(n2, 'code', n2)))
        g = T.game_saves(o1, nth)
        tell(set(pick[who]['on']) <= worn(g)[who], tag + ': still on after a save in the game')
        o2, _ = A.prepare(g, {'changes': [A.look(g, nth, looks[1])]})
        tell(isinstance(o2, bytes) and set(pick[who]['on']) <= worn(o2)[who], tag + ': still on after a second swap (%s)' % looks[1])
        if isinstance(o2, bytes):
            o3, _ = A.prepare(o2, {'changes': [A.look(o2, nth, 'own')]})
            tell(isinstance(o3, bytes) and set(pick[who]['on']) <= worn(o3)[who], tag + ': back with the own look')
            if isinstance(o3, bytes) and who == 'lucia':
                tell(worn(o3)[who] & {r['id'] for r in offered(who, 'piercings')} == worn(b)[who] & {r['id'] for r in offered(who, 'piercings')},
                     tag + ': the own piercings back with the own look')
    return tell.n, tell.bad


# ---- away (2026-12-23, review REVIEW1: what the player took off must not come back with the own look)
def part_away(job):
    """Cosmetics on the own look; taken off over another character's look and then the own look back, and taken off in the same Prepare
    as the swap and then the own look back: none of them comes back."""
    name, path = job
    import test_stay_on as T
    tell, b, rnd = Tell(), Path(path).read_bytes(), random.Random(name + 'a')
    st = K.read(b)['characters']
    for nth, who in enumerate(WHO):
        if st[who]['problem']:
            continue
        kinds = ('teeth', 'nails', 'toenails', 'makeup', 'piercings') if who == 'lucia' else ('teeth', 'nails', 'toenails', 'makeup')
        put = [rnd.choice(xs) for xs in ([r['id'] for r in offered(who, k) if r['id'] not in worn(b)[who]] for k in kinds) if xs]
        A = T.App()
        s1, _ = A.prepare(b, {'cosmetics': {who: {'on': put}}})
        if not isinstance(s1, bytes):
            tell(False, '%s %s: on (%s)' % (name, who, getattr(s1, 'code', '')))
            continue
        put = sorted(set(put) & worn(s1)[who])
        tag, look = '%s %s %s' % (name, who, put), T.some_looks(nth, rnd, 1)[0]
        tell(len(put) >= 1, tag + ': on')
        # taken off over the other look, then the own look back
        s2, _ = A.prepare(s1, {'changes': [A.look(s1, nth, look)]})
        over = sorted(set(put) & worn(s2)[who]) if isinstance(s2, bytes) else []
        s3, _ = A.prepare(s2, {'cosmetics': {who: {'off': over}}}) if over else (s2, None)
        s4, _ = A.prepare(s3, {'changes': [A.look(s3, nth, 'own')]}) if isinstance(s3, bytes) else (s3, None)
        tell(isinstance(s4, bytes) and not set(over) & worn(s4)[who], tag + ': taken off over %s, then the own look: they stay off (%s)' % (look, sorted(set(over) & worn(s4)[who]) if isinstance(s4, bytes) else getattr(s4, 'code', s4)))
        # taken off in the Prepare of the swap, then the own look back
        A = T.App()
        s1, _ = A.prepare(b, {'cosmetics': {who: {'on': put}}})
        s2, _ = A.prepare(s1, {'changes': [A.look(s1, nth, look)], 'cosmetics': {who: {'off': put}}})
        s3, _ = A.prepare(s2, {'changes': [A.look(s2, nth, 'own')]}) if isinstance(s2, bytes) else (s2, None)
        tell(isinstance(s3, bytes) and not set(put) & worn(s3)[who], tag + ': taken off with the swap to %s, then the own look: they stay off (%s)' % (look, sorted(set(put) & worn(s3)[who]) if isinstance(s3, bytes) else getattr(s3, 'code', s3)))
    return tell.n, tell.bad


# ---- refuse
def part_refuse(job):
    name, path = job
    import test_stay_on as T
    tell, b, A = Tell(), Path(path).read_bytes(), T.App()
    cases = [({'lucia': {'on': ['14a3ed98']}}, 'cosmetics_not_offered', 'lucia', '14a3ed98'),
             ({'jason': {'on': ['deadbeef']}}, 'cosmetics_not_offered', 'jason', 'deadbeef'),
             ({'jason': {'on': ['3fc7a60f', 'b29f0bb8']}}, 'cosmetics_two_of_kind', 'jason', 'b29f0bb8'),
             ({'lucia': {'on': ['e232732e']}, 'jason': {'on': ['e232732e']}}, 'cosmetics_not_offered', 'jason', 'e232732e'),
             ({'lucia': 'x'}, 'cosmetics_bad_request', 'lucia', None)]
    look = T.some_looks(0, random.Random(3), 1)[0]
    sw, _ = A.prepare(b, {'changes': [A.look(b, 0, look)]})
    for choice, code, who, piece in cases:
        before = A.files()
        e = A.check(b, {'cosmetics': choice})
        tell(not isinstance(e, dict) and e.code == code and getattr(e, 'who', None) == who and getattr(e, 'piece', None) == piece,
             '%s check %s -> %s' % (name, choice, getattr(e, 'code', e)))
        tell(A.files() == before, '%s check %s wrote nothing' % (name, choice))
        f, _ = A.prepare(b, {'cosmetics': choice})
        tell(not isinstance(f, bytes) and f.code == code and A.app._fail_more(f).get('who') == who, '%s prepare %s -> %s' % (name, choice, getattr(f, 'code', '')))
    if isinstance(sw, bytes) and K.read(sw)['characters']['lucia'].get('face'):
        p = offered('lucia', 'piercings')[0]['id']
        f, _ = A.prepare(sw, {'cosmetics': {'lucia': {'on': [p]}}})
        tell(not isinstance(f, bytes) and f.code == 'cosmetics_look_face' and getattr(f, 'piece', None) == p and getattr(f, 'kind', None) == 'piercings',
             '%s piercing on another face -> %s' % (name, getattr(f, 'code', '')))
    return tell.n, tell.bad


# ---- theirs (2026-12-23: a player had Lucia's piercing on Jason, from another tool)
def part_theirs(job):
    """A piece of the other character written into the base look as another tool writes it: read() names it worn and 'theirs', view()
    gives its row in 'theirs', 'on' is still refused, 'off' takes it out (also through the app's Prepare) and every section is byte for byte
    the one before it was written in."""
    name, path = job
    import money
    import test_stay_on as T
    tell, b0 = Tell(), Path(path).read_bytes()
    for who in WHO:
        other = WHO[1 - WHO.index(who)]
        if K.read(b0)['characters'][who]['problem']:
            continue
        s, t, it = K._texts(b0)
        c = K._char(t, K.guns._inventories(it)[1], who)
        base = list(c['recs'][K.BASE_REC][1])
        have = {k[0] for k in base}
        r = next((r for r in K.offer()[other] if r['kind'] in ('piercings', 'nails', 'makeup') and r['ok'] and r['_kits'] and not {k for k, _ in r['_kits']} & have), None)
        if not r:
            continue
        tag = '%s: %s\'s %s %s on %s' % (name, other, r['kind'], r['id'], who)
        s.set_text(K.LOOKS, K._write_looks(t, who, {K.BASE_REC: base + [tuple(k) for k in r['_kits']]}))
        b1 = s.build()
        h = K.read(b1)['characters'][who]['have'].get(r['id']) or {}
        tell(h.get('worn') and h.get('theirs') and r['id'] not in K.read(b0)['characters'][who]['have'], tag + ': read() names it worn, theirs %s' % h)
        tell([x['id'] for x in K.view(b1)['theirs'][who]] == [r['id']] and not K.view(b0)['theirs'][who], tag + ": view() gives its row in 'theirs'")
        try:
            K.apply(b1, {who: {'on': [r['id']]}})
            tell(False, tag + ': on is refused')
        except K.CosmeticsError as e:
            tell(e.code == 'not_offered', tag + ': on is refused (not_offered): %s' % e.code)
        # (code review 2026-12-23) the same with its row in this character's list, as another tool leaves it: named worn and 'theirs' as well
        pl = K._plan(c, who, [r], [])
        s.set_text(K.LOOKS, K._write_looks(t, who, {K.BASE_REC: base + [tuple(k) for k in r['_kits']]}))
        s.set_text(K.SM.SEC_INV, K._write_adds(K._write_flags(it, K.guns._inventories(it)[1], {who: pl[1]}), {who: pl[2]}))
        b3 = s.build()
        h3 = K.read(b3)['characters'][who]['have'].get(r['id']) or {}
        tell(pl[2] and h3.get('worn') and h3.get('theirs') and h3.get('owned') and [x['id'] for x in K.view(b3)['theirs'][who]] == [r['id']], tag + ', with its row: worn, theirs: %s' % h3)
        if r['kind'] == 'makeup':
            tell((K.read(b3)['characters'][who]['blocked'].get('makeup') or {}).get('why') == 'theirs', tag + ", with its row: what stops a new one is 'theirs'")
        tell(not (K.read(K.apply(b3, {who: {'off': [r['id']]}})[0])['characters'][who]['have'].get(r['id']) or {}).get('worn'), tag + ', with its row: off takes it off')
        A = T.App()
        for way, out in (('cosmetics.apply', K.apply(b1, {who: {'off': [r['id']]}})[0]), ('Prepare', A.prepare(b1, {'cosmetics': {who: {'off': [r['id']]}}})[0])):
            tell(isinstance(out, bytes), tag + ': off by %s %s' % (way, '' if isinstance(out, bytes) else getattr(out, 'code', out)))
            if not isinstance(out, bytes):
                continue
            e0, s0, *_ = money._load(b0)
            e2, s2, *_ = money._load(out)
            tell([e[0] for e in e0] == [e[0] for e in e2] and s0 == s2, tag + ': off by %s: every section byte for byte as before it was written in' % way)
    return tell.n, tell.bad


# ---- blocked (2026-12-23, CODES-2: say BEFORE Prepare which kind can't take a new piece)
def part_blocked(job):
    """read()'s 'blocked' is exactly what apply refuses: a make-up put on where 'blocked' names make-up is refused worn_unknown (the piece
    asked and the worn one named), and where it does not, worn_unknown never comes; no other kind is ever blocked."""
    name, path = job
    tell, b = Tell(), Path(path).read_bytes()
    st = K.read(b)['characters']
    for who in WHO:
        if st[who]['problem']:
            continue
        bl = st[who].get('blocked') or {}
        tell(set(bl) <= {'makeup'}, '%s %s: only make-up can be blocked %s' % (name, who, sorted(bl)))
        free = [r['id'] for r in offered(who, 'makeup') if not (st[who]['have'].get(r['id']) or {}).get('worn')]
        if not free:
            continue
        try:
            K.apply(b, {who: {'on': [free[0]]}})
            got = None
        except K.CosmeticsError as e:
            got = e
        if bl.get('makeup'):
            tell(got is not None and got.code == 'worn_unknown' and got.piece == free[0] and getattr(got, 'detail', None) == bl['makeup']['id'],
                 '%s %s: blocked make-up %s (%s): a new one is refused, both named' % (name, who, bl['makeup']['id'], bl['makeup']['name']))
        else:
            tell(got is None or got.code != 'worn_unknown', '%s %s: no make-up blocked: no worn_unknown (%s)' % (name, who, getattr(got, 'code', 'made')))
    return tell.n, tell.bad


PARTS = {'blocked': part_blocked, 'read': part_read, 'write': part_write, 'prepare': part_prepare, 'refuse': part_refuse, 'away': part_away, 'theirs': part_theirs}


def run(x):
    part, job = x
    try:
        return part, PARTS[part](job)
    except Exception:                           # a crash is a failure with its place
        import traceback
        return part, (1, ['%s %s crashed: %s' % (part, job[0], traceback.format_exc(limit=-3))])


def main():
    want = [x for x in sys.argv[1:] if x in PARTS] or list(PARTS)
    ss = saves()
    if not ss:
        print('test_cosmetics: SKIP (no saves)')
        return
    jobs = [(p, s) for p in want for s in (ss if p in ('read', 'write', 'blocked') else ss[:4] if p in ('prepare', 'away') else ss[:3] if p == 'theirs' else ss[:2])]
    n, bad = 0, []
    with ProcessPoolExecutor(min(int(os.environ.get('PROCS') or 4), 8, os.cpu_count() or 1)) as ex:
        for part, (m, b) in ex.map(run, jobs):
            n += m
            bad += b
    for x in bad[:60]:
        print('    FAIL', x)
    print('test_cosmetics: %d/%d passed   (%d saves, %d jobs, %.0f s)' % (n - len(bad), n, len(ss), len(jobs), time.time() - T0))
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
