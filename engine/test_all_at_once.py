# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
"""2.2.0 EVERYTHING IN ONE PREPARE: nothing that was asked may get lost on the way.

2026-12-23: gold teeth, nail polish, a piercing and make-up were picked in the Character Studio, the check said yes, the page said "done",
and the made save had none of them. Each part has good tests of its own; a player changes 30-50 things and presses Prepare once. Here:
  mix      on the 8 saves of testdata/learn and the 10 of testdata/vehicles, read only, in memory (the app's own Prepare and check on a temp
           folder, as test_stay_on.App: no PS5, no network, nothing of the user's): random but repeatable picks (the seed is in the name
           of each line) out of what the page offers, for one character or both: a character (with or without clothes, whole or a part
           of it with 'take'), body sliders, hair/beard/brows/lashes (Hair editor), parts of other characters (hair, eyes, lashes,
           tattoos, skin...), tattoos on and off, the shop's grillz, nails, make-up and piercings, "Wear it now" (shop and NPC pieces,
           pieces taken off), NPC clothes, clothes over a look (npcDress), the Outfit editor (the clothes worn copied into a saved
           outfit), Take out, pocket items, the mask wheel, money, the radio and
           Player & World (the place the save loads in, the clock, the news) - all of them in one body of /api/patch
  judge    the made save is read with the readers (characters.read, the Hair editor's, look_parts', the tattoo editor's, cosmetics.read,
           wear_now.read, npcwear.read, take_out.status, the pocket's, the mask wheel's, radio, player_world, money.scan), never with what
           a writer said: every thing asked is there, or named by Prepare (late, stayed, madeRoom, lookFit, skipped), else LOST (a fail);
           what was not asked did not change (the other character, the money, the radio, the pockets, the wheel, the place)
  again    the same request on the same save once more (a fresh app folder) gives the same bytes; the picks in two Prepares (the
           character's look first, the rest after) read the same as in one; after what a save in the game does (test_stay_on.game_saves)
           the clothes, tattoos and shop pieces put on are still there
  refuse   a request that is refused: the check says the same; then each pick alone, and the smallest pair of picks the page lets the
           player make together that is still refused, is printed as a FINDING with its code (a pick refused alone is printed too)
  pairs    (big run) for one character of 6 saves every part the page offers, alone and every two together
Run: python -B -X utf8 engine/test_all_at_once.py              quick: one request on each of the 18 saves (2 processes; PROCS=n)
     python -B -X utf8 engine/test_all_at_once.py quick K/3    a third of it (PROCS=6: about a minute)
     python -B -X utf8 engine/test_all_at_once.py big K/N      part K of N of the big run (300 requests on the 18 saves, 6 pair scans;
                                                               2 processes each): N=30 is about 3 minutes a part
     python -B -X utf8 engine/test_all_at_once.py seed S     one request again (S as printed), with what it asked"""
import collections
import json
import os
import random
import sys
import time
import traceback
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.stdout.reconfigure(errors='replace')

T0 = time.time()
WHO = ('lucia', 'jason')
BASE = '44e21c90'
ROOTS = [HERE / 'testdata', Path.home() / 'Desktop' / 'gta6-save-editor-main' / 'engine' / 'testdata']   # (a worktree may have no testdata)
SAVES = [('learn', n) for n in range(1, 9)] + [('vehicles', n) for n in range(1, 11)]
LIST_KEYS = ('changes', 'npcWear', 'wearNow', 'npcDress', 'maskWheel', 'trophies')
GLOBAL = ('money', 'radio', 'player')


def save_of(kind, n):
    return next(p for p in (r / kind / ('save%02d.dat' % n) for r in ROOTS) if p.is_file()).read_bytes()


def App():
    """test_stay_on.App, made the one the app uses again before each of its steps (several live in one process)."""
    import test_stay_on as T

    class Own(T.App):
        def put(self, b):
            self.app.DATA, self.app.STATE['slots'] = self.tmp / 'data', [self.slot]
            self.app._import_slot = lambda s, data, ch, *a, **k: self.made.append((bytes(data), ch))
            super().put(b)

        def prepare(self, b, body):
            # new rows get random 64-bit numbers (money._RNG, SystemRandom, as the game's own are): the same ones here, so that two
            # Prepares of the same request can be compared byte for byte
            import money
            was, money._RNG = money._RNG, random.Random(20261223)
            try:
                return super().prepare(b, body)
            finally:
                money._RNG = was
    return Own()


# ---------------------------------------------------------------- the picks, in the page's own form
class Unit:
    """One pick of the page: its piece of the /api/patch body and what it asks (judged one by one)."""
    def __init__(self, name, who, key, frag, asks):
        self.name, self.who, self.key, self.frag, self.asks = name, who, key, frag, asks

    def __repr__(self):
        return '%s/%s' % (self.name, WHO[self.who] if self.who in (0, 1) else '-')


def compose(units):
    """The body of /api/patch made of these picks (as patchBody puts them together)."""
    body = {'changes': []}
    for u in units:
        if u.key in LIST_KEYS:
            body.setdefault(u.key, []).extend(json.loads(json.dumps(u.frag)))
        elif u.key == 'tattoos':
            t = body.setdefault('tattoos', {})
            for k, v in u.frag.items():
                t.setdefault(k, []).extend(v)
        else:                                   # {who: ...} or {part: ...}
            body.setdefault(u.key, {}).update(json.loads(json.dumps(u.frag)))
    return body


class Offers:
    """What the page reads for its cards, read from the slot as the app's routes read it."""
    def __init__(self, A, b, r):
        A.put(b)
        app, f = A.app, A.slot['file']
        self.b = b
        self.barber = app.barber_read(f)
        self.barber_now = {c['key']: c['current'] for c in self.barber['characters']}
        self.tattoos = app.tattoos_read(f)
        self.cosmetics = app.cosmetics_read(f)
        self.parts = app.look_parts_read(f)
        self.pocket = app.pocket_read(f)
        self.mask = app.maskwheel_read(f)
        self.radio, self.player, self.money = r.radio, r.player, r.items     # (the same readers as the judge's: read once)
        import trophies as TR
        self.trophies, self.lines = {x['id']: x for x in TR.read(b)['trophies']}, r.lines
        import take_out as TO
        self.takeout = TO.status(b)
        import money
        self.looks_row = {x['inv']: x for x in money.npc_look_items(b)}
        self.oe = {c['key']: c for c in app.outfit_editor_read(f)['characters']}
        nw = app.npcwear_read(f).get('save')
        self.npcwear = {c['inv']: c for c in nw} if isinstance(nw, list) else {}

    def npc_ok(self, nth):
        """The NPC clothes tab lets the player pick (ui/npcwear.js why(): no problem, the clothes worn are a saved outfit or taken over)."""
        c = self.npcwear.get(nth)
        return bool(c) and not c.get('problem') and not c.get('why') and bool(c.get('worn') or c.get('saved'))


def pick_units(A, b0, r0, rnd, chars, odds=1.0):
    """Random picks the page can make, per character and for the whole save; r0: Read of b0."""
    import characters as C
    import cosmetics as CO
    import test_stay_on as T
    import test_wear_now as TW
    import wear_now as W
    o, units = Offers(A, b0, r0), []
    p = lambda x: rnd.random() < x * odds          # noqa: E731
    for nth in chars:
        who, used, row = WHO[nth], set(), o.looks_row[nth]
        # the character (Character Swap) and the body sliders: one change of the row
        ch, asks, look = None, [], None
        if p(.5):
            looks = [x for x in C.looks() if x['inv'] == nth and not x.get('whole') and not x.get('crowd')]
            x = rnd.choice(looks)
            look = x['id']
            ch = {'src': 'characters', 'inv': nth, 'idx': 0, 'value': 0, 'newValue': 1, 'now': row['now'], 'look': look,
                  'clothes': bool(x.get('clothes')) and rnd.random() < .5}
            tp = C.take_parts(nth, look)
            if rnd.random() < .3 and tp.get('split') is not False and len(tp['has']) > 1:
                opts = [s for s in (['face', 'hair'], ['face'], ['face', 'body'], ['face', 'clothes']) if set(s) <= set(tp['has'])]
                if (tp.get('alone') or {}).get('hair'):
                    opts.append(['hair'])
                if opts:
                    ch['take'] = rnd.choice(opts)
            take = ch.get('take')
            if take == ['hair']:
                bh = C._barber_of(nth, look) or {}
                asks.append(('takehair', nth, look, {k: bh[k] for k in ('style', 'colour') if bh.get(k)}))
                look = None                       # no other person comes: the own face stays
                used.add('hair')
            else:
                asks.append(('look', nth, look, None))
                used.add('look')
                if not take or 'hair' in take:
                    used.add('hair')
        if p(.3):
            sl = rnd.sample(C.sliders(), rnd.randint(1, 3))
            shape = {s['id']: rnd.choice(s['opts'])[1] for s in sl}
            base = {'src': 'characters', 'inv': nth, 'idx': 0, 'value': 0, 'newValue': 1, 'now': row['now'], 'look': None,
                    'clothes': row.get('clothes') is True}
            ch = dict(ch or base, shape=shape, shapeNow={})
            asks.append(('shape', nth, shape, None))
        if ch:
            units.append(Unit('character', nth, 'changes', [ch], asks))
        # the Hair editor
        bo = o.barber['offer'][who]
        if p(.4):
            pick = {}
            if 'hair' not in used and rnd.random() < .7:
                pick['style'] = rnd.choice(bo['style'])['id']
                if rnd.random() < .5:
                    pick['colour'] = rnd.choice(bo['colour'])['id']
                used.add('hair')
            cur = {k: (v or {}).get('id') for k, v in (o.barber_now.get(who) or {}).items()}
            for k in ('beard', 'brows', 'lashes'):
                other = [x['id'] for x in bo.get(k) or [] if x['id'] != cur.get(k)]     # the one worn now is "nothing to change"
                if other and rnd.random() < .35:
                    pick[k] = rnd.choice(other)
                    used.add(k)
            if pick:
                units.append(Unit('barber', nth, 'barber', {who: pick}, [('barber', nth, k, v) for k, v in pick.items()]))
        # parts of other characters
        if p(.4):
            kinds = [k for k in o.parts['kinds'][who] if k not in used]
            on = []
            for k in rnd.sample(kinds, min(len(kinds), rnd.randint(1, 2))):
                es = [e for e in o.parts['offer'][who] if e['kind'] == k]
                if not es:
                    continue
                ones = [e for e in es if len(e.get('kits') or []) == 1]
                sets = [e for e in es if len(e.get('kits') or []) > 1]
                if k in ('tattoos', 'skin') and ones and rnd.random() < .6:
                    # 2026-12-23 ONE BY ONE (look_parts): two or three single pieces, or one with its whole set
                    if sets and rnd.random() < .3:
                        st = rnd.choice(sets)
                        one = next((e for e in ones if e['kits'][0] in st['kits']), None)
                        on += [{'id': st['id']}] + ([{'id': one['id']}] if one else [])
                    else:
                        on += [{'id': e['id']} for e in rnd.sample(ones, min(len(ones), rnd.randint(2, 3)))]
                else:
                    e = rnd.choice(es)
                    on.append(dict({'id': e['id']}, **({'colour': rnd.choice(('its', 'own'))} if k == 'hair' else {})))
                used.add(k)
            if on:
                units.append(Unit('parts', nth, 'parts', {who: {'on': on}}, [('parts', nth, x['id'], None) for x in on]))
        # tattoos by name
        if p(.4):
            have = o.tattoos['characters'][who].get('have') or {}
            offer = [e['id'] for e in o.tattoos['offer'] if e['who'] == who and not e['retired'] and not (have.get(e['id']) or {}).get('worn')]
            add = [{'owner': who, 'item': i} for i in rnd.sample(offer, min(len(offer), rnd.randint(1, 2)))]
            worn = sorted(k for k, v in have.items() if v.get('worn'))
            rem = [{'owner': who, 'item': rnd.choice(worn)}] if worn and rnd.random() < .3 else []
            frag = {k: v for k, v in (('add', add), ('remove', rem)) if v}
            if frag:
                units.append(Unit('tattoos', nth, 'tattoos', frag, [('tattoo', nth, x['item'], 'on') for x in add] + [('tattoo', nth, x['item'], 'off') for x in rem]))
        # the shop's grillz, nails, make-up, piercings (a piercing goes only on the own face: cosmetics 'look_face', known)
        if p(.4):
            have = o.cosmetics['characters'][who].get('have') or {}
            rows = [r for r in o.cosmetics['offer'][who] if r['ok']]
            kinds = sorted({r['kind'] for r in rows} - ({'piercings'} if look else set()))
            on, off, zones = [], [], set()
            for k in rnd.sample(kinds, min(len(kinds), rnd.randint(1, 4))):
                if k == 'piercings':
                    for r in rnd.sample([r for r in rows if r['kind'] == k], 2):
                        z = CO._by()[who][r['id']]['_zone']
                        if z not in zones and not (have.get(r['id']) or {}).get('worn'):
                            zones.add(z)
                            on.append(r['id'])
                    continue
                r = rnd.choice([r for r in rows if r['kind'] == k and not (have.get(r['id']) or {}).get('worn')] or [None])
                if r:
                    on.append(r['id'])
            worn = [i for i, v in have.items() if v.get('worn') and CO._by()[who].get(i) and CO._by()[who][i]['kind'] not in {CO._by()[who][x]['kind'] for x in on}]
            if worn and rnd.random() < .25 and not look:
                off.append(rnd.choice(sorted(worn)))
            if on or off:
                units.append(Unit('cosmetics', nth, 'cosmetics', {who: {'on': on, 'off': off}},
                                  [('cosmetic', nth, i, 'on') for i in on] + [('cosmetic', nth, i, 'off') for i in off]))
        # clothes: "Wear it now", NPC clothes, clothes over a look; each place once
        places = set()
        if p(.35):
            want, place = next(TW.drafts(b0, nth, rnd, 1))
            want['only'] = False
            if want['on'] or want['off']:
                places |= set(place.values())
                units.append(Unit('wearNow', nth, 'wearNow', [dict({'inv': nth}, **want)],
                                  [('wear', nth, k, 'on') for k, _ in want['on']] + [('wear', nth, k, 'off') for k in want['off']]))
        if p(.35) and o.npc_ok(nth):
            slots = {s: ks for s, ks in T.by_slot(nth).items() if s not in places}
            kits = [rnd.choice(slots[s]) for s in rnd.sample(sorted(slots), min(len(slots), rnd.randint(1, 4)))]
            if kits:
                units.append(Unit('npcWear', nth, 'npcWear', [{'inv': nth, 'kit': k, 'state': BASE} for k in kits], [('npcwear', nth, k, 'on') for k in kits]))
                places |= {NW_slot(k) for k in kits}
        if look and p(.15):
            free = [s for s in ('671df70d', '85fc2386', '259c49af') if s not in places]
            shop = TW.pick_shop(b0, nth, rnd, free[:1]) if free else []
            if shop:
                units.append(Unit('npcDress', nth, 'npcDress', [{'inv': nth, 'add': shop}], [('wear', nth, k, 'on') for k, _ in shop]))
        # the Outfit editor: the clothes worn now copied into an empty saved outfit, named (its "Copy to"); not with a look of this
        # Prepare (the page takes saved outfits out of an edit with a look: characters.js picksOut)
        c = o.oe.get(who) or {}
        free = [x['slot'] for x in c.get('slots') or [] if x['empty'] and x['listed']]
        full = sum(not x['empty'] for x in c.get('slots') or []) >= 10          # the game lists 10 saved outfits (app._oe_ten)
        if not look and p(.2) and not c.get('problem') and (c.get('current') or {}).get('kits') and free and c.get('labels') and not full:
            sl = rnd.choice(free)
            kits = [[k['id'], k['state']] for k in c['current']['kits']]
            units.append(Unit('outfitEditor', nth, 'outfitEditor', {who: {'slots': {sl: {'kits': kits, 'label': rnd.choice(c['labels'])['hash']}}}},
                              [('outfit', nth, sl, sorted(k for k, _ in kits))]))
        # Take out
        if p(.25):
            worn = {k for x in W.read(b0) if x['inv'] == nth for k, _, _ in x['on']}
            picked = {k for u in units if u.who == nth for a in u.asks for k in [a[2]] if isinstance(k, str)}
            ok = sorted('%08x' % i for i in (o.takeout.get(nth) or {}).get('ok') or ())
            ok = [i for i in ok if i not in worn and i not in picked]
            if ok:
                out = rnd.sample(ok, min(len(ok), rnd.randint(1, 2)))
                units.append(Unit('takeout', nth, 'takeout', {who: out}, [('takeout', nth, i, None) for i in out]))
        # pocket items
        if p(.3):
            c = next(x for x in o.pocket['characters'] if x['key'] == who)
            ids = [x['id'] for x in c.get('consumables') or [] if x['state'] == 'add']
            if ids and not c.get('problem'):
                got = rnd.sample(ids, min(len(ids), rnd.randint(1, 3)))
                units.append(Unit('pocket', nth, 'pocket', {who: got}, [('pocket', nth, i, None) for i in got]))
        # the mask wheel
        mc = o.mask['characters'].get(who) or {}
        if p(.3) and not mc.get('problem') and mc.get('free'):
            have = {r['item'] for r in mc['rows']}
            offer = [x['id'] for x in mc['offer'] if x.get('ours') and x['id'] not in have]
            if offer:
                i = rnd.choice(offer)
                units.append(Unit('maskWheel', nth, 'maskWheel', [{'inv': who, 'put': i}], [('mask', nth, i, None)]))
    # the whole save: money, the radio, Player & World
    if p(.4):
        rows = [x for x in o.money if 'src' not in x and x.get('kind') in ('cash', 'ammo') and x.get('value') is not None]
        ch = []
        for x in rnd.sample(rows, min(len(rows), rnd.randint(1, 3))):
            top = x.get('max') if isinstance(x.get('max'), int) else x['value'] + 1000
            if top > x['value']:
                ch.append({'inv': x['inv'], 'idx': x['idx'], 'value': x['value'], 'newValue': min(top, x['value'] + rnd.randint(1, 500))})
        if ch:
            units.append(Unit('money', None, 'changes', ch, [('money', None, mkey(next(x for x in rows if (x['inv'], x['idx']) == (c['inv'], c['idx']))), c['newValue']) for c in ch]))
    if p(.3):
        can = [k for k in ('vault', 'sniper', 'songs') if o.radio[k]['can']]
        if can:
            got = rnd.sample(can, rnd.randint(1, len(can)))
            units.append(Unit('radio', None, 'radio', {k: True for k in got}, [('radio', None, k, None) for k in got]))
    if p(.25):                          # the Completion tab: the stunts of a line that is not done (its own test: test_big_prepare)
        if not o.lines.get('stunts'):
            units.append(Unit('completion', None, 'completion', {'stunts': {'groups': ['jumps', 'base', 'bridges']}}, [('line', None, 'stunts', None)]))
    if p(.25):                          # trophies by name: those the page offers a button for
        ids = sorted(k for k, r in o.trophies.items() if r.get('settable') and not r.get('blocked') and r.get('state') not in ('done', 'unknown'))
        ids = [i for i in ids if i != 'the_goodtime_state']
        if ids:
            got = rnd.sample(ids, min(len(ids), rnd.randint(1, 3)))
            units.append(Unit('trophies', None, 'trophies', got, [('trophy', None, i, None) for i in got]))
    if p(.3):
        pl, asks = {}, []
        spots = (o.player.get('teleport') or {}).get('spots') or []
        if spots and not o.player['teleport'].get('problem') and rnd.random() < .7:
            s = rnd.choice(spots)
            pl['teleport'] = s['id']
            asks.append(('place', None, s['id'], (s['x'], s['y'], s['z'])))
        if not (o.player.get('clock') or {}).get('problem') and rnd.random() < .5:
            pl['time'] = {'hour': rnd.randint(0, 23), 'minute': rnd.randint(0, 59)}
            asks.append(('clock', None, None, pl['time']))
        if (o.player.get('news') or {}).get('canMarkRead') and rnd.random() < .4:
            pl['news'] = True
            asks.append(('news', None, None, None))
        if pl:
            units.append(Unit('player', None, 'player', pl, asks))
    return o, units


def mkey(x):
    return '%s %s %s %s' % (x['inv'], x.get('kind'), x.get('name'), x.get('type'))


def NW_slot(kit):
    import npcwear as NW
    return NW.PIECES.get(kit, {}).get('slot')


# ---------------------------------------------------------------- the judge: it reads the made save, never trusts a writer
class Read:
    """Everything the readers say of one save, once."""
    def __init__(self, A, b):
        import characters as C
        import cosmetics as CO
        import maskwheel as MW
        import money
        import npcwear as NW
        import player_world as PW
        import radio_unlock as RU
        import take_out as TO
        import wear_now as W
        import test_stay_on as T
        A.put(b)
        app, f = A.app, A.slot['file']
        self.ch = {x['inv']: x for x in C.read(b)}
        self.barber = {c['key']: c for c in app.barber_read(f)['characters']}
        self.parts = {c['inv']: dict(c, on=list(c['on']) + [{'id': i} for i in c.get('also') or []]) for c in app.look_parts_read(f)['characters']}
        import trophies as TR
        from sgx import checklist
        self.trophy = {r['id']: r['state'] for r in TR.read(b)['trophies']}
        self.lines = {x['key']: bool(x.get('done')) for x in checklist.read(b, items=False)['lines']}
        self.tattoos = app.tattoos_read(f)['characters']
        self.cosm = CO.read(b)['characters']
        self.wear = {x['inv']: {k for k, _, _ in x['on']} for x in W.read(b)}
        self.npc = {x['inv']: {y['kit'] for y in x['on']} for x in NW.read(b, legs=False)}
        st = TO.status(b)
        self.owned = {n: set(st[n].get('ok') or ()) | {int(k) for k in (st[n].get('stay') or {})} for n in (0, 1)}
        self.pocket = {c['key']: {x['id']: x for x in c.get('consumables') or []} for c in app.pocket_read(f)['characters']}
        self.mask = {w: {r['item'] for r in c['rows']} for w, c in MW.read(b)['characters'].items()}
        self.radio = RU.read(b)
        self.player = PW.read(b)
        self.items = money.scan(b, app.money_policy())['items']
        self.money = {mkey(x): x['value'] for x in self.items if 'src' not in x}     # (the row numbers move when rows are added)
        self.ents = {n: T.entries(b, n) for n in (0, 1)}
        self.oe = {c['key']: {x['slot']: sorted(k['id'] for k in x['kits']) for x in c.get('slots') or []} for c in app.outfit_editor_read(f)['characters']}

    def worn_tattoos(self, who):
        return {k for k, v in (self.tattoos[who].get('have') or {}).items() if v.get('worn')}

    def worn_cosm(self, who):
        return {k for k, v in (self.cosm[who].get('have') or {}).items() if v.get('worn')}

    def summary(self):
        """What a player sees, for comparing two ways to the same save."""
        return json.dumps({'ch': {n: (x['now'], x['shape']) for n, x in self.ch.items()},
                           'hair': {w: {k: v.get('id') for k, v in c['current'].items()} for w, c in self.barber.items()},
                           'parts': {n: sorted(x['id'] for x in c['on']) for n, c in self.parts.items()},
                           'ink': {w: sorted(self.worn_tattoos(w)) for w in WHO}, 'cosm': {w: sorted(self.worn_cosm(w)) for w in WHO},
                           'wear': {n: sorted(v) for n, v in self.wear.items()}, 'npc': {n: sorted(v) for n, v in self.npc.items()},
                           'owned': {n: sorted(v) for n, v in self.owned.items()},
                           'pocket': {w: {k: x['value'] for k, x in v.items()} for w, v in self.pocket.items()},
                           'mask': {w: sorted(v) for w, v in self.mask.items()}, 'money': sorted(self.money.items()), 'oe': self.oe,
                           'radio': {k: self.radio[k]['on'] for k in ('vault', 'sniper', 'songs')},
                           'place': (self.player.get('teleport') or {}).get('position'), 'clock': self.player.get('clock')}, sort_keys=True, default=str)


def named(A):
    """Every piece Prepare itself named: late (STAYS ON), stayed (Take out), madeRoom, lookFit, skipped."""
    out = set()
    for x in A.slot.get('late') or []:
        out |= {k['kit'] for k in x.get('kits') or []}
    for k in ('stayed', 'madeRoom', 'lookFit', 'skipped'):
        out |= set(_hexes(A.slot.get(k)))
    return out


def _hexes(x):
    if isinstance(x, str):
        return [x.lower()] if len(x) == 8 and all(c in '0123456789abcdefABCDEF' for c in x) else []
    if isinstance(x, dict):
        return [h for v in x.values() for h in _hexes(v)]
    if isinstance(x, (list, tuple)):
        return [h for v in x for h in _hexes(v)]
    if isinstance(x, int) and not isinstance(x, bool) and x > 0xffff:
        return ['%08x' % x]
    return []


def judge(ask, r0, r1, said):
    """'there' | 'named' | 'lost' (with what the reader says) for one ask; r0 / r1 the save before and after."""
    kind, nth, what, more = ask
    who = WHO[nth] if nth in (0, 1) else None
    if kind == 'look':
        ok = r1.ch[nth]['now'] == what
        return ('there' if ok else 'lost', r1.ch[nth]['now'])
    if kind == 'takehair':
        cur = {k: v.get('id') for k, v in r1.barber[who]['current'].items()}
        ok = all(cur.get(k) == v for k, v in more.items())
        return ('there' if ok else 'lost', cur)
    if kind == 'shape':
        sh = r1.ch[nth]['shape']
        ok = all(sh.get(k) == v for k, v in what.items())
        return ('there' if ok else 'lost', sh)
    if kind == 'barber':                 # a beard reads as the piece it wears, its shop item beside it
        cur = r1.barber[who]['current'].get(what) or {}
        return ('there' if more in (cur.get('id'), cur.get('shop')) else 'lost', cur)
    if kind == 'parts':
        on = {x['id'] for x in r1.parts[nth]['on']}
        return ('there' if what in on else 'lost', sorted(on))
    if kind == 'tattoo':
        w = what in r1.worn_tattoos(who)
        return ('there' if w == (more == 'on') else 'lost', w)
    if kind == 'cosmetic':
        w = what in r1.worn_cosm(who)
        return ('there' if w == (more == 'on') else 'lost', w)
    if kind == 'wear':
        w = what in r1.wear[nth] or what in r1.npc[nth]
        if w == (more == 'on'):
            return ('there', w)
        return ('named' if what in said else 'lost', w)
    if kind == 'npcwear':
        if what in r1.npc[nth]:
            return ('there', True)
        return ('named' if what in said else 'lost', False)
    if kind == 'takeout':
        gone = int(what, 16) not in r1.owned[nth]
        return ('there' if gone else 'named' if what in said else 'lost', gone)
    if kind == 'pocket':
        x = r1.pocket[who].get(what) or {}
        return ('there' if x.get('value') == x.get('max') else 'lost', (x.get('value'), x.get('max')))
    if kind == 'mask':
        return ('there' if what in r1.mask[who] else 'lost', sorted(r1.mask[who]))
    if kind == 'money':
        v = r1.money.get(what)
        return ('there' if v == more else 'lost', v)
    if kind == 'radio':
        return ('there' if r1.radio[what]['on'] else 'lost', r1.radio[what])
    if kind == 'place':
        pos = (r1.player.get('teleport') or {}).get('position') or {}
        ok = all(abs((pos.get(a) or 0) - v) < 1.0 for a, v in zip('xyz', more))
        return ('there' if ok else 'lost', pos)
    if kind == 'clock':
        c = r1.player.get('clock') or {}
        return ('there' if (c.get('hour'), c.get('minute')) == (more['hour'], more['minute']) else 'lost', c)
    if kind == 'trophy':
        st = r1.trophy.get(what)
        return ('there' if st in ('done', 'ready') else 'lost', st)
    if kind == 'line':
        return ('there' if r1.lines.get(what) else 'lost', r1.lines.get(what))
    if kind == 'outfit':
        got = (r1.oe.get(who) or {}).get(what)
        return ('there' if got == more else 'lost', got)
    if kind == 'news':
        return ('there' if (r1.player.get('news') or {}).get('unread') == 0 else 'lost', r1.player.get('news'))
    return ('lost', 'no judge for ' + kind)


def unasked(tell, tag, units, r0, r1):
    """What was not asked did not change."""
    touched = {u.who for u in units if u.who in (0, 1)}
    for nth in (0, 1):
        if nth in touched:
            continue
        who = WHO[nth]
        tell(r0.ents[nth] == r1.ents[nth] and r0.ch[nth]['now'] == r1.ch[nth]['now'] and r0.ch[nth]['shape'] == r1.ch[nth]['shape'],
             tag + ': %s was not asked for: the look and the drawing list as before' % who)
        tell(r0.worn_tattoos(who) == r1.worn_tattoos(who) and r0.worn_cosm(who) == r1.worn_cosm(who) and r0.wear[nth] == r1.wear[nth],
             tag + ': %s: the tattoos, shop pieces and clothes as before' % who,
             (r0.worn_tattoos(who) ^ r1.worn_tattoos(who), r0.worn_cosm(who) ^ r1.worn_cosm(who), r0.wear[nth] ^ r1.wear[nth]))
        tell({k: v['value'] for k, v in r0.pocket[who].items()} == {k: v['value'] for k, v in r1.pocket[who].items()} and r0.mask[who] == r1.mask[who],
             tag + ': %s: the pocket items and the mask wheel as before' % who)
    for nth in (0, 1):
        if not any(u.who == nth and u.name == 'outfitEditor' for u in units):
            tell(r0.oe[WHO[nth]] == r1.oe[WHO[nth]], tag + ': %s: the saved outfits as before (none asked)' % WHO[nth],
                 {k: (v, r1.oe[WHO[nth]].get(k)) for k, v in r0.oe[WHO[nth]].items() if v != r1.oe[WHO[nth]].get(k)})
    names = {u.name for u in units}
    for nth in touched:
        who, mine = WHO[nth], {u.name for u in units if u.who == nth}
        if 'character' not in mine and 'parts' not in mine:
            tell(r0.worn_tattoos(who) - r1.worn_tattoos(who) <= {a[2] for u in units if u.who == nth and u.name == 'tattoos' for a in u.asks if a[3] == 'off'},
                 tag + ': %s: no tattoo that was on came off without being asked' % who, r0.worn_tattoos(who) - r1.worn_tattoos(who))
        if 'character' not in mine and 'cosmetics' not in mine:
            tell(r0.worn_cosm(who) == r1.worn_cosm(who), tag + ': %s: the shop pieces as before (none asked)' % who, r0.worn_cosm(who) ^ r1.worn_cosm(who))
    if 'money' not in names:
        tell(r0.money == r1.money, tag + ': money and ammo as before (none asked)', [(k, r0.money.get(k), r1.money.get(k)) for k in r0.money if r0.money.get(k) != r1.money.get(k)][:6])
    if 'radio' not in names:
        tell(all(r0.radio[k]['on'] == r1.radio[k]['on'] for k in ('vault', 'sniper', 'songs')), tag + ': the radio as before (none asked)')
    if 'player' not in names:
        tell((r0.player.get('teleport') or {}).get('position') == (r1.player.get('teleport') or {}).get('position') and r0.player.get('clock') == r1.player.get('clock'),
             tag + ': the place and the clock as before (none asked)')


class Tell:
    def __init__(self):
        self.n, self.bad, self.find = 0, [], []

    def __call__(self, ok, what, more=''):
        self.n += 1
        if not ok:
            self.bad.append('%s -- %s' % (what, str(more)[:500]))
        return bool(ok)


def code_of(e):
    return getattr(e, 'code', None) or (e.args[0] if getattr(e, 'args', None) else repr(e))


def said_of(A, e):
    return dict(A.app._fail_more(e), error=e.code)


# ---------------------------------------------------------------- one request
def one(job):
    """job: (save kind, number, seed, which characters, odds)."""
    import test_stay_on as T
    kind, n, seed, chars, odds = job
    rnd, tell, A = random.Random(seed), Tell(), App()
    tag = 'mix %s%02d seed %d' % (kind[0], n, seed)
    b0 = save_of(kind, n)
    r0 = Read(A, b0)
    _, units = pick_units(A, b0, r0, rnd, chars, odds)
    body = compose(units)
    asked = sum(len(u.asks) for u in units)
    stats = collections.Counter(units=len(units), asked=asked)
    if not units:
        return tell.n, tell.bad, tell.find, stats
    got = A.check(b0, body)
    made, hist = A.prepare(b0, body)
    if not isinstance(made, bytes):
        x = said_of(A, made)
        tell(isinstance(got, Exception) and said_of(A, got) == x, tag + ': the check says the same no as Prepare', (getattr(got, 'args', got), x))
        stats['refused'] += 1
        finds, alone = refusal(A, b0, units, made, tag)
        tell.find += finds
        units = [u for u in units if u not in alone]     # what is refused alone is out (a FINDING); the rest is judged on its own
        if not alone or not units:
            return tell.n, tell.bad, tell.find, stats
        tag += ' (without %s)' % ', '.join(map(str, alone))
        body = compose(units)
        asked = sum(len(u.asks) for u in units)
        got = A.check(b0, body)
        made, hist = A.prepare(b0, body)
        if not isinstance(made, bytes):                  # 2026-12-23: refused again: a pair of picks that never goes together is the same
            finds, alone = refusal(A, b0, units, made, tag)          # FINDING as when nothing was refused alone; anything else is a FAIL
            tell(not alone and len(finds) == 1 and ': the pair ' in finds[0], tag + ': what is left, each pick of it fine alone, is refused, and by no pair', said_of(A, made))
            tell.find += finds
            return tell.n, tell.bad, tell.find, stats
    tell(isinstance(got, dict) and got.get('ok') is True, tag + ': the check says yes to what Prepare does', getattr(got, 'args', got))
    said = named(A)
    r1 = Read(A, made)
    lost = []
    for u in units:
        for a in u.asks:
            v, what = judge(a, r0, r1, said)
            stats[v] += 1
            if v == 'lost':
                lost.append((u.name, a[0], WHO[a[1]] if a[1] in (0, 1) else '-', a[2], a[3], what))
    tell(not lost, tag + ': every thing asked is in the made save or named (%d asked)' % asked, lost)
    unasked(tell, tag, units, r0, r1)
    # the same request once more: the same save
    B = App()
    again, _ = B.prepare(b0, body)
    tell(again == made, tag + ': the same request once more gives the same save', getattr(again, 'args', len(again) if isinstance(again, bytes) else again))
    # in two Prepares: the characters' rows first, the rest on the save the first one made
    # (money too: its rows are named by their place in the save, which a look moves; the page reads them again after a Prepare)
    first = [u for u in units if u.name in ('character', 'money')]
    rest = [u for u in units if u.name not in ('character', 'money')]
    if first and rest:
        C2 = App()
        one_, _ = C2.prepare(b0, compose(first))
        if isinstance(one_, bytes):
            two, _ = C2.prepare(one_, compose(rest))
            if isinstance(two, bytes):
                d = diff(Read(C2, two).summary(), r1.summary())
                # THE LEGS (npcwear.LEGS_SLIM, app._legs_wants): long NPC pants put Jason's leg layers to slim, unless the Body editor sets
                # them in the same Prepare; so in two steps the pants win, in one the sliders (2026-12-23: by design, learn/save06 seed 5095)
                import npcwear as NW
                d = {k: v for k, v in d.items() if not (k.startswith('/ch/1') and any(u.name == 'npcWear' and u.who == 1 for u in rest)
                                                        and set(diff(*map(lambda x: x[1] if isinstance(x, list) else {}, v)).keys()) <= {'/' + l for l in NW.LEGS_SLIM})}
                tell(not d, tag + ': the picks in two Prepares read as in one', d)
            else:
                tell(False, tag + ': the rest after the look, in a second Prepare, goes through', said_of(C2, two))
        else:
            tell(False, tag + ': the look alone goes through', said_of(C2, one_))
    # ONE BY ONE (look_parts, 2026-12-23): a set that is on now, 'off', and one of its pieces 'on', in the next Prepare
    import look_parts as LP
    for u in [u for u in units if u.name == 'parts']:
        who = WHO[u.who]
        for x in u.frag[who]['on']:
            e = LP.entry(who, x['id'])
            if not e or len(e.get('kits') or []) < 2 or x['id'] not in {y['id'] for y in r1.parts[u.who]['on']}:
                continue
            one = next((y for y in LP.offer()[who] if y['kind'] == e['kind'] and len(y.get('kits') or []) == 1 and y['kits'][0] in e['kits']), None)
            if not one:
                continue
            D = App()
            nxt, _ = D.prepare(made, {'changes': [], 'parts': {who: {'off': [x['id']], 'on': [{'id': one['id']}]}}})
            if tell(isinstance(nxt, bytes), tag + ': %s: a set off and one of its pieces on, in the next Prepare' % who, getattr(nxt, 'args', nxt) if not isinstance(nxt, bytes) else ''):
                r3 = Read(D, nxt)
                on3 = {y['id'] for y in r3.parts[u.who]['on']}
                tell(one['id'] in on3 and x['id'] not in on3, tag + ': %s: the piece is on, the set is not' % who, sorted(on3))
            break
    # a save in the game: what was put on stays on
    after = made
    for nth in {u.who for u in units if u.who in (0, 1)}:
        after = T.game_saves(after, nth)
    if after != made:
        r2 = Read(A, after)
        gone = []
        for u in units:
            for a in u.asks:
                if a[0] in ('tattoo', 'cosmetic', 'npcwear', 'wear') and a[3] == 'on' and judge(a, r0, r1, said)[0] == 'there' and judge(a, r0, r2, set())[0] != 'there':
                    gone.append((a[0], WHO[a[1]], a[2]))
        tell(not gone or all(g[2] in said for g in gone), tag + ': after a save in the game what was put on is still there (or was named late)', gone)
    return tell.n, tell.bad, tell.find, stats


def diff(a, b, at=''):
    """Only the leaves that differ: {path: (a, b)}."""
    if isinstance(a, str) and at == '':
        a, b = json.loads(a), json.loads(b)
    if isinstance(a, dict) and isinstance(b, dict):
        out = {}
        for k in set(a) | set(b):
            out.update(diff(a.get(k), b.get(k), '%s/%s' % (at, k)))
        return out
    return {} if a == b else {at: (a, b)}


def refusal(A, b0, units, e, tag):
    """FINDINGS for a refused request: a pick refused alone, or the smallest pair that is refused together."""
    out, alone = [], []
    mates = lambda us: [v for v in units if v.name == 'character' and v not in us and any(u.name == 'npcDress' and u.who == v.who for u in us)]     # noqa: E731 (clothes over a look: with it)
    for u in units:
        x, _ = A.prepare(b0, compose(mates([u]) + [u]))
        if not isinstance(x, bytes):
            alone.append(u)
            out.append('%s: refused alone: %s %s | %s' % (tag, u, json.dumps(said_of(A, x), default=str)[:300], json.dumps(u.frag, default=str)[:400]))
    if alone:
        return out, alone
    for i in range(len(units)):
        for j in range(i + 1, len(units)):
            x, _ = A.prepare(b0, compose(mates([units[i], units[j]]) + [units[i], units[j]]))
            if not isinstance(x, bytes):
                return ['%s: the pair %s + %s is refused: %s | %s' % (tag, units[i], units[j], json.dumps(said_of(A, x), default=str)[:300],
                                                                   json.dumps([units[i].frag, units[j].frag], default=str)[:600])], []
    return ['%s: refused only all together (%d picks): %s' % (tag, len(units), json.dumps(said_of(A, e), default=str)[:300])], []


def pairs(job):
    """Every part the page offers for one character (and the whole save), each alone and every two of them together: a pair refused
    while each of its picks goes through alone is a FINDING."""
    kind, n, seed, chars, _ = job
    rnd, tell, A = random.Random(seed), Tell(), App()
    tag = 'pairs %s%02d seed %d' % (kind[0], n, seed)
    b0 = save_of(kind, n)
    _, units = pick_units(A, b0, Read(A, b0), rnd, chars, 10.0)
    stats = collections.Counter(units=len(units))
    # clothes over a look (npcDress) go only with the look: that pick is the look's and its own together
    groups = [[u] for u in units if u.name != 'npcDress']
    for u in units:
        if u.name == 'npcDress':
            g = next((g for g in groups if g[0].name == 'character' and g[0].who == u.who), None)
            if g:
                g.append(u)
    fine = []
    for g in groups:
        x, _ = A.prepare(b0, compose(g))
        if isinstance(x, bytes):
            fine.append(g)
        else:
            tell.find.append('%s: refused alone: %s %s | %s' % (tag, g, json.dumps(said_of(A, x), default=str)[:300], json.dumps([u.frag for u in g], default=str)[:400]))
    for i in range(len(fine)):
        for j in range(i + 1, len(fine)):
            stats['pairs'] += 1
            x, _ = A.prepare(b0, compose(fine[i] + fine[j]))
            if not isinstance(x, bytes):
                stats['refused'] += 1
                tell.find.append('%s: the pair %s + %s is refused: %s | %s' % (tag, fine[i], fine[j], json.dumps(said_of(A, x), default=str)[:300],
                                                                            json.dumps([u.frag for u in fine[i] + fine[j]], default=str)[:600]))
    tell(len(units) >= 8, tag + ': the page offers most parts here', units)
    return tell.n, tell.bad, tell.find, stats


def run(job):
    try:
        if job[0] == 'pairs':
            return pairs(job[1:])
        return one(job)
    except Exception:  # noqa: BLE001 (a request that breaks is one FAIL; the others run)
        return 1, ['%r broke: %s' % (job, traceback.format_exc()[-1500:])], [], collections.Counter(broke=1)


def jobs(big=None):
    """quick: 6 requests on 6 of the saves, the characters and the seed by the save; big: 300 requests on all 18 saves and 6 pair
    scans, part k of 6."""
    if big is None:
        return [(k, n, 1000 + i, ((0,), (1,), (0, 1))[i % 3], 1.0) for i, (k, n) in enumerate(SAVES)]
    k, of = big
    out = [(SAVES[i % len(SAVES)][0], SAVES[i % len(SAVES)][1], 5000 + i, ((0,), (1,), (0, 1))[(i // len(SAVES)) % 3], 1.3) for i in range(300)]
    scans = [('pairs', SAVES[i * 3][0], SAVES[i * 3][1], 9000 + i, (i % 2,), 10.0) for i in range(6)]
    return scans[k - 1::of] + out[k - 1::of]


def main():
    args = sys.argv[1:]
    if args[:1] == ['seed']:
        s = int(args[1])
        js = [j for j in jobs() + [x for k in range(1, 7) for x in jobs((k, 6))] if j[2] == s or j[3] == s]
    elif args[:1] == ['big']:
        k, of = (int(x) for x in args[1].split('/'))
        js = jobs((k, of))
    elif args[:1] == ['quick']:
        k, of = (int(x) for x in args[1].split('/'))
        js = jobs()[k - 1::of]
    else:
        js = jobs()
    n, bad, finds, stats = 0, [], [], collections.Counter()
    with ProcessPoolExecutor(min(int(os.environ.get('PROCS') or 2), os.cpu_count() or 1, len(js))) as ex:      # 2 processes (PROCS=n for more)
        for m, b, f, st in ex.map(run, js):
            n, bad, finds = n + m, bad + b, finds + f
            stats.update(st)
    for x in finds:
        print('  FINDING', x)
    for x in bad:
        print('    FAIL', x)
    print('  %d requests, %d picks, %d things asked: %d there, %d named by Prepare, %d LOST; %d refused; %d pairs tried' % (
        len(js), stats['units'], stats['asked'], stats['there'], stats['named'], stats['lost'], stats['refused'], stats['pairs']))
    print('test_all_at_once: %d/%d passed   (%d jobs, %.0f s)' % (n - len(bad), n, len(js), time.time() - T0))
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
