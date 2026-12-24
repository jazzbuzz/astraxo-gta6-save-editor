# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
"""WHO WINS: body sliders, clothes, hair, tattoos, make-up and another person, in every order (2.2.0).

The owner, 2026-12-23: "imagine I put a slider and outfits on something, and then I went to the switch characters. I put, let's say, Mandy
or Vicky ... How it will work? Which one will work? It's a conflict, no?" What this test holds, for Lucia and Jason:
  1  ONE edit: everything picked stays on, whatever was picked first; the person brings the rest (the rest of the body, the clothes at the
     places left free).
  2  A LATER edit: the person brings their face, hair and body, and their clothes when "with clothes" is on. A person without a body of
     their own (most people of the street, or "only the face") leaves the body, and what else they don't bring, as it was.
  3  Tattoos, teeth, nails and pieces of NPC clothes stay on over every person (NPC clothes not over the Demon, whose outfit is his body).
     The shop's MAKE-UP belongs to the face (since 2026-12-23, game_face.py: it covered every new face on the PS5): it goes when another
     person's face comes later, and comes back with "Back to".
  4  Things put on over a person who is on stay on them. With the next person the one before goes, with the sliders moved on them; what was
     put on over them stays where the next one brings nothing.
  5  "Back to" gives the own look back as it was before the person: sliders, clothes, hair. New picks of the same edit go on it.
  6  What the check refuses has a "Fix it for me", and with it the rest goes in.
OPEN names what is not so yet: counted and said at the end, never as passed.

On real saves (test_story_swaps.saves: testdata/learn and the copies the development machine read), read only, in memory, through the
app's own Prepare on a temp folder (test_stay_on.App), with the request the page sends (read from the page's own requests, 2026-12-23), and
what a save in the game does after each (test_stay_on.game_saves). One walk = a save, a character, a person B, the things, the order:
  together   the things and B in one Prepare
  later      the things, a save in the game, then B, a save in the game, then "Back to"
  over       B, a save in the game, then the things on B, a save in the game, then another person
  home       B, a save in the game, then "Back to" with the things in one Prepare
The things: 'worn' = sliders, a ready outfit, a tattoo, hair, teeth and make-up; 'pieces' = sliders, a top, shoes, glasses and one piece of
NPC clothes, a tattoo, hair (Jason: a beard too), teeth and nails, "Match body to face" where the page offers it; 'chains' = a chain, glasses, a
hat and a watch of the shops, nothing else.
Run: python -B -X utf8 test_mix.py [-j 8] [--saves 20 | 3-8] [--seed 1]                       the PLAN: one walk a save, about a minute
     ... --all [--b vicki+,mandy] [--who 0,1] [--kind worn] [--way later] [--out rows.json]    every walk asked for on every save asked for"""
import argparse
import json
import random
import shutil
import sys
import time
import zlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.stdout.reconfigure(errors='replace')
import characters as C             # noqa: E402
import cosmetics as CO             # noqa: E402
import npcwear as NW               # noqa: E402
import stay_on as SO               # noqa: E402
import test_stay_on as TS          # noqa: E402
import test_story_swaps as TW      # noqa: E402
import wear_now as W               # noqa: E402

WHO = NW.WHO
NECK, GLASSES, HAT, WRIST, SHOES, TOPS = 'a94cdcc3', '671df70d', 'a037e99f', '01add2ee', '85fc2386', '025dd593'
WAYS, KINDS = ('together', 'later', 'over', 'home'), ('worn', 'pieces', 'chains')
# '+': with their clothes; ':face': only the face of them; 'street': one of the street, face and hair only, another one each walk
PEOPLE = {0: ['vicki+', 'mandy+', 'vicki', 'mandy', 'viper', 'alicia', 'street', 'mandy:face', 'demon_save+', 'sexyy_red+'],
          1: ['hitman+', 'tal_kb+', 'andres', 'bush', 'cesar', 'street', 'bush:face', 'lord_demon+', 'donnie', 'dook']}
NEXT = {0: ('vicki+', 'mandy+', 'viper', 'street'), 1: ('tal_kb+', 'bush', 'andres', 'street')}
PLAN = [x.split() for x in """
0 vicki+ worn together | 0 mandy+ pieces later | 0 demon_save+ worn later | 0 vicki+ pieces over | 0 alicia pieces together | 0 mandy+ worn home
0 vicki pieces later | 1 street worn over | 0 mandy:face pieces later | 0 viper worn later | 1 tal_kb+ pieces later | 0 street pieces together
0 vicki+ chains later | 1 bush:face pieces later | 0 mandy+ worn over | 1 lord_demon+ pieces home | 1 hitman+ worn later | 1 andres worn later
1 bush pieces together | 1 cesar worn together""".replace('\n', ' | ').split(' | ') if x.strip()]
MONSTERS = ('demon_save', 'lord_demon')                          # (their outfit is their body: no clothes of before go over it)
# the ready outfits of the list that go on as a whole from their code
READY = {0: ('p58', 'p61', 'p65', 'p67', 'p71', 'p75', 'p77'), 1: ('p36', 'p40', 'p45', 'p47', 'p53')}
OPEN = {
    'CHAIN': 'a chain, glasses, a hat or a watch of the shops goes when a person comes later with clothes, while one of NPC clothes stays '
             '(stay_on.kept: "mine" knows only the copy kept before an earlier look or slider edit)',
    'NAILS': "long nails that come with a person and the shop's nail polish are both on after one edit, or the person later; the other way "
             'round Prepare asks to take one off (app._nails_clash sees only picks)',
}


def looks(nth):
    return {x['id']: x for x in C.looks() if x['inv'] == nth}


def person(nth, name, rnd):
    """(look id, with their clothes, 'take' or None) of a name of PEOPLE."""
    if name == 'street':
        return rnd.choice(sorted(i for i, x in looks(nth).items() if x['body'] is False and x['kind'] == 'people')), False, None
    look, _, part = name.partition(':')
    return look.rstrip('+'), look.endswith('+') or bool(part), [part] if part else None


def brings(nth, b_):
    """What the person brings: {'hair', 'body', 'clothes': bool, 'shape': their sliders, 'whole': hair can't change on them}."""
    look, clothes, take = b_
    x = looks(nth)[look]
    return {'hair': not take or 'hair' in take, 'face': not take or 'face' in take, 'body': bool(x['body']) and (not take or 'body' in take), 'clothes': clothes and not take,
            'shape': C.look_shape_read(nth, look)[0], 'whole': bool(x.get('whole')), 'monster': look in MONSTERS}


def makeup(nth):
    """The ids of the shop's make-up for this character."""
    return {x['id'] for x in CO.offer()[WHO[nth]] if x['kind'] == 'makeup'}


# ---------------------------------------------------------------- what the page asks for
def things(A, b, nth, kind, rnd):
    """The picks of one user on this save: {'shape', 'wear', 'tattoo', 'barber', 'cos'} (see the module text)."""
    app, who = A.app, WHO[nth]
    shop = by_place(nth)
    way = lambda L: [[k, st] for k, (st, _) in W.ask(b, nth, [(k, None) for k in L]).items()]      # noqa: E731  (as the pages wear it in this save)
    if kind == 'chains':
        return {'wear': {'on': way([rnd.choice(shop[p]) for p in (NECK, GLASSES, HAT, WRIST) if shop.get(p)]), 'only': False}}
    BB, _ = app._barber_mod()
    TT, _ = app._tattoo_mod()
    A.put(b)
    got = {'shape': {s['id']: rnd.choice(s['opts'])[1] for s in rnd.sample([s for s in C.sliders() if s['opts']], 9)}}
    got['tattoo'] = rnd.choice([x['id'] for x in TT.offer() if x['who'] == who and x.get('shelf') and not x.get('retired')])
    offer = {k: [x['id'] for x in v if x.get('row')] for k, v in BB.OFFER[who].items()}
    got['barber'] = {k: rnd.choice(offer[k]) for k in ('style', 'colour', *(('beard',) if nth and kind == 'pieces' else ()))}
    cos = {k: [x['id'] for x in CO.offer()[who] if x['ok'] and x['kind'] == k and x['seen']] for k in CO.KINDS}
    got['cos'] = [rnd.choice(cos[k]) for k in (('teeth', 'makeup') if kind == 'worn' else ('teeth', 'nails')) if cos[k]]
    if kind == 'worn':
        got['wear'] = {'on': ready(app, A, nth, rnd), 'only': True}
    else:
        theirs = TS.by_slot(nth)                              # one piece of NPC clothes: a necklace, else a hat or a watch
        k = rnd.choice(sorted(theirs[next(p for p in (NECK, HAT, WRIST) if theirs.get(p))]))
        got['wear'] = {'on': way([rnd.choice(shop[p]) for p in (TOPS, SHOES, GLASSES)]) + [[k, NW.PIECES[k]['states'][0]]], 'only': False}
    return got


_BY = {}


def by_place(nth):
    """{wardrobe place: [kit]} of the shops' pieces that go on in any save."""
    if nth not in _BY:
        out = _BY[nth] = {}
        for k, (_, why, _) in sorted(W.alone(nth).items()):
            p = W._shop(nth).get(int(k, 16))
            if why is None and p and k not in NW.PIECES:
                out.setdefault('%08x' % p, []).append(k)
    return _BY[nth]


def ready(app, A, nth, rnd):
    """[[kit, state]] of a ready outfit as the studio puts it on: the outfit's code read by the paste box for this save, every piece that goes
    on, one a place (ui/app.js ozFigGo)."""
    for look in rnd.sample(READY[nth], len(READY[nth])):
        try:
            got = app.any_piece(app.share_look_code(WHO[nth], look)['code'], who=nth, limit=60, save=A.slot['file'])['outfits'][0]['items']
        except (app.Fail, KeyError, IndexError, TypeError):
            continue
        on, at, never = [], set(), W._never(nth)
        for x in got:
            p = (x.get('place') or {}).get('slot')
            if x.get('way') in ('shop', 'npc') and p and p not in at and not any((p, q) in never for q in at):
                at.add(p)
                on.append([x['id'], (x.get('use') or {}).get('state') or x['state']])
        if at & W.LEGS and (nth or at & W.CHEST):
            return on
    raise RuntimeError('no ready outfit for ' + WHO[nth])


def body(b, nth, got=None, b_=None, skin=False):
    """The request of the page for these picks and this person (characters.js change(), look-wear.js body(), app.js patchBody()); with "Back
    to" the sliders go along too, as the engine takes them (the page of 2026-12-23 leaves them out until the own look is on again)."""
    row, out, ch = quick(b, nth), {}, None
    if b_:
        look, clothes, take = b_
        ch = {'src': 'characters', 'inv': nth, 'idx': 0, 'value': 0, 'newValue': 1, 'now': row['now'], 'look': look, 'clothes': clothes,
              **({'take': take} if take else {}), **({'skinMatch': True} if skin else {})}
    if got and got.get('shape'):
        ch = ch or {'src': 'characters', 'inv': nth, 'idx': 0, 'value': 0, 'newValue': 1, 'now': row['now'], 'look': None, 'clothes': row['clothes']}
        ch.update(shape=got['shape'], shapeNow=row['shape'])
    if ch:
        out['changes'] = [ch]
    if got:
        out['wearNow'] = [{'inv': nth, 'on': [list(x) for x in got['wear']['on']], 'off': [], 'only': got['wear']['only']}]
        if got.get('tattoo'):
            out['tattoos'] = {'add': [{'owner': WHO[nth], 'item': got['tattoo']}]}
            out['cosmetics'] = {WHO[nth]: {'on': list(got['cos']), 'off': []}}
            if not (b_ and b_[0] != 'own' and brings(nth, b_)['whole']):      # (app.js bbPicks: Niko Bellic keeps his hair, and the page says so)
                out['barber'] = {WHO[nth]: dict(got['barber'])}
    return out


# ---------------------------------------------------------------- what the save holds
def quick(b, nth):
    """characters.read's row of one character without what costs time and is not asked here (again, risk, clothesAlone): 'now' ('own', a look id,
    'npc', 'mixed'), 'took' (that look's id), 'shape', 'clothes', 'skin' (Match body to face is on), 'tone' (arms and hands have the colour of
    the face: what shows; the feet under shoes may lose it at the game's next save, stay_on.late says so), 'kits' of the base look."""
    s = C._state(C._section(b), nth)
    k = C._skin_row(nth, s)
    return {'now': s['now'], 'took': (s['took'] or (None,))[0], 'shape': C._shape_read(s)[0], 'clothes': s['clothes'] is True,
            'skin': k['on'], 'tone': bool(k['tone']) and k['worn'] == k['tone'], 'kits': s['kits'][C.PA.BASE]}


def same_as_read(b, nth):
    """quick() says what characters.read (the page's reading) says."""
    q, r = quick(b, nth), next(x for x in C.read(b) if x['inv'] == nth)
    return (q['now'], q['took'], q['shape'], q['clothes'], q['skin']) == (r['now'], (r.get('took') or {}).get('look'), r['shape'], r['clothes'] is True, r['skin']['on'])


def state(A, b, nth):
    """{'now', 'took', 'shape', 'on' {kit: place}, 'tattoos' (worn), 'hair' {kind: id}, 'cos' (worn), 'tone', 'head'} of a save."""
    import barber_shop
    app, who = A.app, WHO[nth]
    BB, _ = app._barber_mod()
    TT, _ = app._tattoo_mod()
    row = quick(b, nth)
    tat = TT.read(b)['characters'][who]
    cur = next((c.get('current') or {} for c in barber_shop.read(BB, b)['characters'] if c['key'] == who), {})
    return {'now': row['now'], 'took': row['took'], 'shape': row['shape'], 'on': {k: p for k, _, p in next(x['on'] for x in W.read(b) if x['inv'] == nth)},
            'tattoos': {i for k in ('have', 'otherHave') for i, v in tat[k].items() if v['worn']},
            # (a barber's beard is worn by other kits than its shop number: barber_shop.read names it in 'shop')
            'hair': {k: (cur.get(k) or {}).get('shop' if k == 'beard' and (cur.get(k) or {}).get('shop') else 'id') for k in ('style', 'colour', 'beard', 'beardColour')},
            'cos': {i for i, v in CO.read(b)['characters'][who]['have'].items() if v['worn']},
            'tone': row['tone'], 'head': sorted(k for k, _ in row['kits'] if C._role(who, k) in ('head', 'eyes'))}


def long_nails(A, b, nth):
    return nth == 0 and any(x['kind'] == 'nails' for c in A.app._parts_mod().read(b)['characters'] if c['who'] == WHO[nth] for x in c['on'])


def played(b):
    for n in (0, 1):
        b = TS.game_saves(b, n)
    return b


def has(got, s, whole=False):
    """{thing: True | False} of the picks in a state; 'sliders' True: every layer moved holds what was asked."""
    out, on = {}, [k for k, _ in got['wear']['on']]
    if got.get('shape'):
        out['sliders'] = all((s['shape'].get(k) or '') == v for k, v in got['shape'].items())
        out['tattoo'] = got['tattoo'] in s['tattoos']
        out['teeth, nails, make-up'] = set(got['cos']) <= s['cos']
        out.update({} if whole else {{'style': 'hair', 'colour': 'hair colour'}.get(k, k): s['hair'].get(k) == v for k, v in got['barber'].items()})
    if got['wear']['only']:
        out['outfit'] = set(on) <= set(s['on'])
    else:
        out.update({n: k in s['on'] for n, k in zip(('chain', 'glasses', 'hat', 'watch') if not got.get('shape') else ('top', 'shoes', 'glasses', 'NPC piece'), on)})
    return out


# ---------------------------------------------------------------- one walk
class Walk:
    def __init__(self, job):
        self.name, self.path, self.nth, self.b, self.kind, self.seed, self.way = job
        self.rnd = random.Random(zlib.crc32(('%s %d %s %s %d' % (self.name, self.nth, self.b, self.kind, self.seed)).encode()))
        self.A, self.rows, self.bad, self.opens, self.n, self.late = TS.App(), [], [], [], 0, set()
        self.tag = '%s %s %s %s %s' % (self.name, WHO[self.nth], self.b, self.kind, self.way)

    def check(self, ok, way, what, more=''):
        self.n += 1
        if not ok:
            self.bad.append('%s | %s: %s -- %s' % (self.tag, way, what, str(more)[:500]))
        return ok

    def open(self, key, ok, more=''):
        """A thing of OPEN: counted, never as passed or failed."""
        self.opens.append((key, bool(ok), self.tag, str(more)[:200]))

    def make(self, b, way, req):
        """The made save after a save in the game. A refusal must have its "Fix it for me" (a worn piece taken off); that is pressed once."""
        out, _ = self.A.prepare(b, req)
        if isinstance(out, Exception):
            fix = getattr(out, 'fix', None)                  # (app._fix_on: what the page's button does)
            self.rows.append((way, 'refused', '%s' % (out.args[:1],), getattr(out, 'why', None), (fix or {}).get('do')))
            if not self.check(bool(fix) and fix.get('do') == 'off', way, 'what is refused has a Fix it for me', (out.args[:2], getattr(out, 'why', None), fix)):
                return None
            req = json.loads(json.dumps(req))
            part = req.setdefault(fix['part'], {}).setdefault(fix['who'], {'on': []})
            part['off'] = [*(part.get('off') or []), fix['piece']]
            out, _ = self.A.prepare(b, req)
            if not self.check(not isinstance(out, Exception), way, 'made after Fix it for me', getattr(out, 'args', '')):
                return None
        self.late = {x['kit'] for x in SO.late(out, (self.nth,))[0]['late']}     # (more records than the game keeps: the page names these)
        return played(out)

    def note(self, way, got, s, whole=False):
        for k, v in has(got, s, whole).items():
            self.rows.append((way, self.b, self.kind, k, bool(v)))


def walk(job):
    """One walk; its temp folder (copies of the save) is gone after it."""
    w = Walk(job)
    try:
        return steps(w)
    finally:
        shutil.rmtree(w.A.tmp, ignore_errors=True)


def steps(w):
    A, nth, t0 = w.A, w.nth, time.time()
    b0 = Path(w.path).read_bytes()
    look, clothes, take = b_ = person(nth, w.b, w.rnd)
    got = things(A, b0, nth, w.kind, w.rnd)
    br = brings(nth, b_)
    own = state(A, b0, nth)
    is_b = lambda s: s['now'] == look or bool(take) and s['took'] == look             # noqa: E731
    skin = w.kind == 'pieces' and (bool(take) or not br['body']) and bool(looks(nth)[look].get('tone'))      # (where the page offers it)
    w.check(same_as_read(b0, nth), 'start', "the quick reading is the page's")

    def on(way, s, said, whole=False):
        w.note(way, got, s, whole)
        for k, v in has(got, s, whole).items():
            w.check(v, way, '%s %s' % (k, said), (got, s['shape'] if k == 'sliders' else s['on'], s['hair'], s['cos']))
        w.check(own['tattoos'] <= s['tattoos'], way, 'the tattoos worn before stay', own['tattoos'] - s['tattoos'])

    def rest(way, s, was, whose):                            # the body where nobody moved a slider
        moved = got.get('shape') or {}
        a, z = ({k: v for k, v in x.items() if k not in moved} for x in (s['shape'], was))
        w.check(a == z, way, 'the rest of the body is ' + whose, (a, z))

    if w.way == 'together':
        one = w.make(b0, 'together', body(b0, nth, got, b_, skin))
        if one:
            s = state(A, one, nth)
            w.check(is_b(s), 'together', 'the person is on', (s['now'], s['took']))
            on('together', s, 'picked in the same edit is on', br['whole'])
            w.check(same_as_read(one, nth), 'together', "the quick reading is the page's")
            w.check(s['tone'] or not skin, 'together', 'Match body to face: the body has the colour of the face')
            rest('together', s, br['shape'] if br['body'] else own['shape'], "the person's" if br['body'] else 'as it was')
            if br['clothes'] and w.kind == 'pieces' and long_nails(A, one, nth):
                w.open('NAILS', False, 'polish and long nails')

    if w.way == 'later':
        first = w.make(b0, 'things', body(b0, nth, got))
        two = first and w.make(first, 'later', body(first, nth, None, b_))
        if first:
            f = state(A, first, nth)
            on('things', f, 'alone is on')
        if two:
            s = state(A, two, nth)
            w.note('later', got, s)
            w.check(is_b(s), 'later', 'the person is on', (s['now'], s['took']))
            w.check(s['shape'] == (br['shape'] if br['body'] else f['shape']), 'later', 'the body is ' + ("the person's" if br['body'] else 'as it was'), (s['shape'], f['shape']))
            w.check(f['tattoos'] <= s['tattoos'], 'later', 'every tattoo stays', f['tattoos'] - s['tattoos'])
            paint = makeup(nth) & set(got.get('cos') or ())
            w.check(set(got.get('cos') or ()) - (paint if br['face'] else set()) <= s['cos'], 'later', 'teeth and nails stay (and make-up, without a new face)', (got.get('cos'), s['cos']))
            w.check(not br['face'] or not paint & s['cos'], 'later', "the shop's make-up goes with a new face", (paint, s['cos']))
            if not br['hair']:                               # (Jason's beard belongs to the face: characters TAKE FROM THIS NPC)
                w.check(all(s['hair'][k] == f['hair'][k] for k in ('style', 'colour')), 'later', 'the hair stays', (s['hair'], f['hair']))
            if br['clothes']:
                fit = {k for k, _ in C._fit(nth, look)[0]}
                w.check(fit - w.late <= set(s['on']), 'later', "the person's clothes are on", (fit - set(s['on']), w.late))
                if not fit and not br['monster']:            # (none of theirs can show in the game: Viper, Alicia, Cesar ...)
                    w.check(s['on'] == f['on'], 'later', "the clothes stay where none of the person's can show", (sorted(set(f['on']) - set(s['on'])), sorted(set(s['on']) - set(f['on']))))
                npc = [k for k in f['on'] if k in NW.PIECES and k in dict(got['wear']['on'])]
                w.check(br['monster'] or all(k in s['on'] or f['on'][k] in s['on'].values() for k in npc), 'later', 'the NPC piece stays', (npc, s['on']))
                if w.kind == 'chains' and fit:
                    free = [k for k, _ in got['wear']['on'] if f['on'].get(k) and (k in s['on'] or f['on'][k] not in s['on'].values())]
                    w.open('CHAIN', bool(free) and all(k in s['on'] for k in free), '%d of %d stay' % (sum(k in s['on'] for k in free), len(free)))
                if w.kind == 'pieces' and long_nails(A, two, nth):
                    w.open('NAILS', False, 'polish and long nails')
            else:
                w.check(s['on'] == f['on'], 'later', 'the clothes stay', (sorted(set(f['on']) - set(s['on'])), sorted(set(s['on']) - set(f['on']))))
            back = w.make(two, 'back', body(two, nth, None, ('own', False, None)))
            if back:
                z = state(A, back, nth)
                w.note('back', got, z)
                for k in ('shape', 'on', 'hair', 'head'):
                    w.check(z[k] == f[k], 'back', {'shape': 'body', 'on': 'clothes', 'head': 'face'}.get(k, k) + ' as before the person', (z[k], f[k]))
                w.check(f['tattoos'] <= z['tattoos'] and set(got.get('cos') or ()) <= z['cos'], 'back', 'tattoos, teeth, nails and make-up are there', (got.get('cos'), z['cos']))

    if w.way in ('over', 'home'):
        alone = w.make(b0, 'person', body(b0, nth, None, b_))
        p = alone and state(A, alone, nth)
        if p:
            w.check(is_b(p), 'person', 'the person is on', (p['now'], p['took']))
        if p and w.way == 'home':
            home = w.make(alone, 'home', body(alone, nth, got, ('own', False, None)))
            if home:
                s = state(A, home, nth)
                w.check(s['now'] == 'own' and not s['took'] and s['head'] == own['head'], 'home', 'the own face is back', (s['now'], s['took'], s['head'], own['head']))
                on('home', s, 'picked together with Back to is on')
                rest('home', s, own['shape'], 'as before the person')
        if p and w.way == 'over':
            over = w.make(alone, 'over', body(alone, nth, got, None) if not br['whole'] else {k: v for k, v in body(alone, nth, got, None).items() if k != 'barber'})
            if over:
                s = state(A, over, nth)
                w.check(is_b(s), 'over', 'the person is still on', (s['now'], s['took']))
                on('over', s, 'put on the person is on', br['whole'])
                rest('over', s, p['shape'], "the person's")
                w.check(s['head'] == p['head'], 'over', "the person's face stays", (s['head'], p['head']))
                c_ = person(nth, w.rnd.choice([x for x in NEXT[nth] if x != w.b]), w.rnd)
                bc = brings(nth, c_)
                last = w.make(over, 'next', body(over, nth, None, c_))
                if last:
                    z = state(A, last, nth)
                    w.note('next' + ('+' if bc['clothes'] else ''), got, z)
                    w.check(z['now'] == c_[0], 'next', 'the next person is on', (z['now'], c_))
                    w.check(z['shape'] == (bc['shape'] if bc['body'] else own['shape']), 'next', 'the body is ' + ("the next person's" if bc['body'] else 'the own one'), (c_, z['shape'], own['shape']))
                    paint = makeup(nth) & set(got.get('cos') or ()) if bc['face'] else set()
                    w.check(s['tattoos'] <= z['tattoos'] and set(got.get('cos') or ()) - paint <= z['cos'], 'next', 'tattoos, teeth and nails stay', (c_, got.get('cos'), z['cos']))
                    w.check(not paint & z['cos'], 'next', "the shop's make-up goes with the next face", (c_, paint, z['cos']))
                    if not bc['clothes']:
                        put = {k for k, _ in got['wear']['on']} - SO._clothes(nth, look)       # (a piece of the first one's own clothes goes with them)
                        w.check(put <= set(z['on']), 'next', 'what was put on over the one before stays', (c_, put, z['on']))
    return w.tag, w.n, w.bad, w.rows, w.opens, time.time() - t0


def jobs(o):
    a, _, z = o.saves.rpartition('-')
    who, out, plan = [int(x) for x in o.who.split(',')], [], [(int(n), b, k, y) for n, b, k, y in PLAN]
    for name, path in TW.saves()[int(a or 1) - 1:int(z)]:
        raw = Path(path).read_bytes()
        own = [n for n in who if C.game(raw, n) and quick(raw, n)['now'] == 'own']     # (each walk starts from the own look)
        if not o.all:
            one = next((x for x in plan if x[0] in own), None)
            if one:
                plan.remove(one)
                out.append((name, str(path), one[0], one[1], one[2], o.seed, one[3]))
            continue
        for n in own:
            for b_ in [x for x in o.b.split(',') if x] or PEOPLE[n]:
                if b_ == 'street' or b_.partition(':')[0].rstrip('+') in looks(n):
                    out += [(name, str(path), n, b_, k, o.seed, y) for k in [x for x in o.kind.split(',') if x] or KINDS[:2] for y in [x for x in o.way.split(',') if x] or WAYS]
    return out


def main():
    from concurrent.futures import ProcessPoolExecutor
    ap = argparse.ArgumentParser()
    ap.add_argument('-j', type=int, default=8); ap.add_argument('--saves', default='20'); ap.add_argument('--seed', type=int, default=1)
    ap.add_argument('--all', action='store_true'); ap.add_argument('--who', default='0,1'); ap.add_argument('--out', default='')
    for k in ('--b', '--kind', '--way'):
        ap.add_argument(k, default='')
    o = ap.parse_args()
    t0, n, bad, rows, opens = time.time(), 0, [], [], []
    todo = jobs(o)
    with ProcessPoolExecutor(o.j) as ex:
        for tag, k, b_, r, op, sec in ex.map(walk, todo):
            n += k
            bad += b_
            opens += op
            rows += [(tag, *x) for x in r]
            print('%s %-46s %3d checks %d failed %5.1f s' % ('FAIL' if b_ else 'ok  ', tag, k, len(b_), sec), flush=True)
    for x in bad:
        print('FAIL', x)
    for x in rows:
        if x[2] == 'refused':
            print('refused', *x[:2], *x[3:5], '-> Fix it for me:', x[5])
    for key in OPEN:
        got = [x for x in opens if x[0] == key]
        if got:
            print('OPEN %s: not right in %d of %d. %s' % (key, sum(not x[1] for x in got), len(got), OPEN[key] if any(not x[1] for x in got) else 'It is right now: make it a check.'))
    if o.out:
        Path(o.out).write_text(json.dumps(rows, indent=0), encoding='utf-8')
    print('who wins: %d walks, %d checks, %d failed, %.0f s' % (len(todo), n, len(bad), time.time() - t0))
    sys.exit(1 if bad or not n else 0)


if __name__ == '__main__':
    main()
