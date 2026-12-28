# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
"""2.2.0 STAYS ON (stay_on.py) and the check before Prepare (app.prepare_check). Astra XO by JazzBuzz, GPL-3.0.

The owner, 2026-12-21: "everything have to stick to the NPC", and of the Review: "it doesn't tell you which item is broken". On the 8 real
saves of testdata/learn, read only, in memory; the app's own functions run on a temp folder (no PS5, no network, nothing of the user's):
  keeps    a look, then one piece of NPC clothes in up to five places, then order(): the same drawing records byte for byte, the game's
           own records and every other section untouched, the other character's data too; a second time nothing moves; after what a save
           in the game does (23 places: past them the record goes and its piece comes off) every piece put on is still worn, which
           npcwear alone does not reach; the look still reads as the look that is on, with nothing to repair
  full     more clothes than places: bottoms, tops, shoes and the necklace stay, the piece missed least waits past them, and late()
           names it
  swap     through the app: NPC A with a chain and other clothes, a save in the game, NPC B: the player's pieces stay on; not those that
           belong to NPC A, not where this Prepare picks another piece for that place, dresses the character whole or takes the piece
           out, and not when the own look comes back
  skin     a whole look (Vicki: 30 records with her clothes): its skin tone, tattoos, marks and hair colour wait only behind its face, the
           clothes and the ones of them that rank before; after a save in the game (which takes a kit whose only record sat past the
           places out of every look record) the look records still hold the others, and the Review named exactly the ones that went
  gloves   Jason's black tactical gloves (no wardrobe row: wear_now.SEEN_AT) put on over NPC A stay on with NPC B (players' complaint)
  saved    an NPC chain kept only in a saved outfit ranks after all that is worn and before what is worn nowhere
  lean     a look's body-slider records (as the look writer writes them) leave 12..21 and past 22, the kits stay in every look record
  spare    PS5TEST S1: Vicki with clothes + tattoo + skin + necklace: a full list never says no, the piece that gave its place is named
  demon    (2026-12-23) a chain and cap of NPC A never go on over the Demon, whose body is its outfit
  costume  (2026-12-23) the two demons: all ten main pieces of the costume have a place; with a top, a chain and a tattoo on (in one Prepare
           or in two) the helmet, the horns and those clothes are still on after a save in the game, and what goes is named before
  risk     (2026-12-23) a demon as 2.1.26 put it on (the look writer alone): the row names the pieces the next save in the game takes off;
           the look picked once more, or a pick for the other character, gives them a place; money alone moves nothing
  moreroom MORE ROOM: a look with clothes + chain + tattoos, False vs True; a True save read with False
  found    (2026-12-27, THE FOUND HATS) the player picks up hats and glasses, as 482 real saves and a PS5 test show the game do it: the piece
           missed most goes last, a hat he found keeps its place on the wheel, one an older version moved gets it back
  makeup   a woman's look with real tattoos and make-up, more records than places: the tattoos before the make-up, which is named
  check    prepare_check says yes to what Prepare does and names the same late pieces; it writes nothing: the slot, the folder of the
           app and the log stay as they were; what Prepare refuses it refuses with the same code, and both name the character, the
           part, the place and the piece
Run: python -B engine/test_stay_on.py [part ...]        (about a minute, 8 processes)"""
import atexit
import collections
import hashlib
import json
import os
import random
import shutil
import sys
import tempfile
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.stdout.reconfigure(errors='replace')
import characters as C            # noqa: E402
import money                      # noqa: E402
import npcwear as NW              # noqa: E402
import play_as as PA              # noqa: E402
import stay_on as SO              # noqa: E402
from sgx164 import charlooks as CL   # noqa: E402

T0 = time.time()
ROOTS = [HERE / 'testdata', Path.home() / 'Desktop' / 'gta6-save-editor-main' / 'engine' / 'testdata']     # (a worktree has no testdata)
BASE, WHO = '44e21c90', NW.WHO
BOTTOMS, TOPS, NECK, HATS, GLASSES, RINGS = '7b3af719', '025dd593', 'a94cdcc3', 'a037e99f', '671df70d', '259c49af'


def save(n):
    return next(p for p in (r / 'learn' / ('save%02d.dat' % n) for r in ROOTS) if p.is_file()).read_bytes()


def by_slot(nth):
    out = collections.defaultdict(list)
    for k, p in NW.PIECES.items():
        if p.get('body') == WHO[nth]:
            out[p['slot']].append(k)
    return out


def game_saves(b, nth, looks=False):
    """What a save in the game does to the drawing list of character nth (stay_on.py, What the game does): 23 places are left, and the
    pieces that only a record past them drew are no longer in the outfit worn. looks (2026-12-22, stay_on.py WHY SKIN TONE AND TATTOOS):
    nor in any look record, as the one pair of real saves shows it (Mandy's tattoo 58ed26d1 and the mark d7ecebfc went out of all five
    records; one pair only, and characters.read's 'again' (_dropped) still counts on the look records keeping them: so not the default)."""
    t = C._section(b)
    s, ents = C._state(t, nth), [bytes(x) for x in CL.worn_state(t, WHO[nth])['cache'][1]]
    if len(ents) <= CL.CACHE_N:
        return b
    keep, gone = ents[:CL.CACHE_N], ents[CL.CACHE_N:]
    off = {NW._kitid(e) for e in gone} - {NW._kitid(e) for e in keep}
    todo = [([PA.K_HEAD], b'[' + b','.join(keep) + b']')]
    for r in (PA.MAIN,) + (SO.LOOKS if looks else ()):
        left = [x for x in s['kits'].get(r, []) if x[0] not in off]
        if left != s['kits'].get(r, []):
            todo.append(C._set(s, r, left))
    return C._file(b, C._write(t, s['li'], todo))


def on(b, nth):
    return {x['kit'] for x in next(y for y in NW.read(b, legs=False) if y['inv'] == nth)['on']}


def worn(b, nth):
    return set(C._worn(C._state(C._section(b), nth)))


def body(b, nth):
    """The kits of the look records (stay_on.LOOKS)."""
    s = C._state(C._section(b), nth)
    return {k for r in SO.LOOKS for k, _ in s['kits'].get(r, [])}


class Tell:
    """The checks of one job: how many passed, and the ones that did not."""
    def __init__(self):
        self.n, self.bad, self.note = 0, [], {}

    def __call__(self, ok, what, more=''):
        self.n += 1
        if not ok:
            self.bad.append('%s -- %s' % (what, str(more)[:400]))
        return bool(ok)


def entries(b, nth):
    return [bytes(x) for x in CL.worn_state(C._section(b), WHO[nth])['cache'][1]]


def wheel(b, nth):
    """{place 2..21: the kit of the hat or glasses found there, '' for an empty row}."""
    ents, secs, *_ = money._load(b)
    return SO.found(ents, secs)[nth]


def rank_of(b, nth):
    """{kit: its rank} of every record of ours, whatever place it stands in (stay_on.ranks)."""
    return SO.ranks(nth, next(s for _, s in SO._states(b, (nth,))[1]), wheel(b, nth))


def finds(b, nth, hats, glasses):
    """What the game does when the player picks up so many hats and glasses (stay_on.py THE FOUND HATS: 33 of 33 times in real saves, and a PS5
    test): each takes the first empty row, its data goes over whatever stands at that place; with 10 of 10 the game takes no more. -> (the
    kits that still have a place 0..22, how many he could take). A model only: the save is not written."""
    ids, row, took = [NW._kitid(e) if e != NW.BLANK else '' for e in entries(b, nth)][:NW.CACHE_N], dict(wheel(b, nth)), 0
    for places, n in ((SO.HATS, hats), (SO.GLASSES, glasses)):
        for i in range(n):
            p = next((p for p in places if not row[p]), None)
            if p is None:
                break
            row[p] = ids[p] = 'found%d.%d' % (places[0], i)
            took += 1
    return set(ids) - {''}, took


def same_but_order(tell, a, z, nth, tag):
    """z is a with only the drawing list of character nth in another order."""
    e1, s1, *_ = money._load(a)
    e2, s2, *_ = money._load(z)
    tell([e[0] for e in e1] == [e[0] for e in e2] and all(x == y for e, x, y in zip(e1, s1, s2) if e[0] != C.SEC),
         tag + ': every other section byte for byte')
    old, new, row = entries(a, nth), entries(z, nth), wheel(a, nth)
    full = lambda es: sorted(e for e in es if e != NW.BLANK)                                    # noqa: E731
    theirs = [i for i in (*range(12), 22) if i in (0, 1, 22) or old[i] != NW.BLANK and not SO._guest(i, old[i], row)]
    tell(full(old) == full(new) and [new[i] for i in theirs] == [old[i] for i in theirs] and len(new) <= len(old),
         tag + ": the same drawing records, the game's own untouched", (len(old), len(new)))
    tell(wheel(z, nth) == row, tag + ': the item wheel as it was')
    tell(entries(a, 1 - nth) == entries(z, 1 - nth), tag + ': the other character keeps their list')
    x, y = json.loads(C._section(a)), json.loads(C._section(z))
    for t, b in ((x, a), (y, z)):
        for e in t[PA.CODE]['$0x%08x' % NW.SEC_LOOKS][PA.K_ENTS]:
            if PA._hash(e['$key']) == PA.PEDS[nth]:
                e[PA.K_HEAD] = None
    tell(x == y, tag + ': nothing else in the look records changed')


# ---- keeps
def keeps(job):
    n, nth, look, clothes, kits = job
    tell, tag = Tell(), 'keeps save%02d %s %s' % (n, WHO[nth], look)
    b = C.apply(save(n), [{'inv': nth, 'look': look, 'clothes': clothes}])[0]
    dressed = NW.apply(b, [{'inv': nth, 'kit': k, 'state': BASE} for k in kits])[0]
    out, log = SO.order(dressed, (nth,))
    same_but_order(tell, dressed, out, nth, tag)
    tell(SO.order(out, (nth,)) == (out, []) and (out == dressed) == (not log), tag + ': a second time nothing moves')
    tell(set(kits) <= on(out, nth), tag + ': every piece is on')
    after = game_saves(out, nth)
    gone = set(kits) - on(after, nth)
    tell(not gone, tag + ': every piece stays on after a save in the game', gone)
    before = game_saves(dressed, nth)
    tell.note = {'pieces': len(kits), 'before': len(set(kits) & on(before, nth)), 'now': len(kits) - len(gone)}
    late = next(x for x in SO.late(out, (nth,)))
    past = {NW._kitid(e) for e in entries(out, nth)[NW.CACHE_N:]} & (worn(out, nth) | body(out, nth)) - {NW._kitid(e) for e in entries(out, nth)[:NW.CACHE_N]}
    tell({x['kit'] for x in late['late']} == past, tag + ': late() names exactly what sits past the 23 places', (late, past))
    tell(not {x['kit'] for x in late['late']} & set(kits), tag + ': none of them is a piece put on', late)
    row = next(x for x in C.read(out) if x['inv'] == nth)
    tell(row['now'] == look and not row['again'], tag + ': the look reads as the look that is on, nothing to repair', (row['now'], row['again']))
    return tell.n, tell.bad, tell.note


def keeps_jobs():
    rnd, jobs = random.Random(22), []
    for nth in (0, 1):
        looks, slots = [x for x in C.looks() if x['inv'] == nth and not x.get('whole')], by_slot(nth)
        for i in range(16):
            x = rnd.choice(looks)
            jobs.append((1 + i % 8, nth, x['id'], i % 2 == 1 and bool(x['clothes']), [rnd.choice(slots[s]) for s in rnd.sample(sorted(slots), min(5, len(slots)))]))
    return jobs


# ---- full
def full(job):
    n, nth, look = job
    tell, tag, slots = Tell(), 'full save%02d %s' % (n, WHO[nth]), by_slot(nth)
    kits = [sorted(ks)[0] for s, ks in sorted(slots.items(), key=lambda x: SO.KINDS.index(x[0]) if x[0] in SO.KINDS else 99)]
    b = C.apply(save(n), [{'inv': nth, 'look': look, 'clothes': False}])[0]
    # one place after the other: an outfit takes 19 pieces, a whole look and a piece in every place may be more
    out, put = b, []
    for k in reversed(kits):
        try:
            out = NW.apply(out, [{'inv': nth, 'kit': k, 'state': BASE}])[0]
            put.append(k)
        except NW.NpcWearError as e:
            tell(e.code == 'too_many', tag + ': only a full outfit stops a piece', e.code)
    end, _ = SO.order(out, (nth,))
    same_but_order(tell, out, end, nth, tag)
    late = SO.late(end, (nth,))[0]
    stay = [k for k in kits if k in put and k in on(game_saves(end, nth), nth)]
    lost = [k for k in kits if k in put and k not in stay]
    tell(len(put) >= 8 and stay == [k for k in kits if k in put][:len(stay)], tag + ': the pieces missed most stay, in the order of the list', (len(put), stay, lost))
    tell({x['kit'] for x in late['late']} >= set(lost) and all(x['name'] == NW.PIECES[x['kit']]['name'] for x in late['late'] if x['kit'] in lost),
         tag + ': late() names what may come off', (late, lost))
    tell(late['free'] == 0 or not lost, tag + ': nothing waits while a place is free', late['free'])
    tell.note = {'full': (len(put), len(lost))}
    return tell.n, tell.bad, tell.note


# ---- the app, on a temp folder
class App:
    """app's own Prepare and check on a temp slot; nothing of the user's is read or written."""
    def __init__(self):
        import app
        self.app, self.tmp = app, Path(tempfile.mkdtemp(prefix='stay_on_'))
        atexit.register(shutil.rmtree, self.tmp, True)            # (2026-12-26: 19,936 of them, 32 GB, had stayed in Temp; 25 tests use this App)
        app.DATA = self.tmp / 'data'
        app.DATA.mkdir()
        (self.tmp / 'slot').mkdir()
        self.slot = {'file': 'sdimg_SAVEDATASARC0001', 'dir': str(self.tmp / 'slot'), 'inner': 'SARC0001', 'items': [], 'accountId': '0',
                     'account': 'TESTACCOUNT', 'modified': False, 'changes': []}
        app.STATE['slots'] = [self.slot]
        app.uploaded = lambda: False
        self.made = []
        app._import_slot = lambda s, data, ch, *a, **k: self.made.append((bytes(data), ch))

    def put(self, b):
        (self.tmp / 'slot' / 'SARC0001').write_bytes(b)

    def files(self):
        return {str(p.relative_to(self.tmp)): hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(self.tmp.rglob('*')) if p.is_file()}

    def prepare(self, b, body):
        """(new bytes or the Fail, the History)"""
        self.put(b)
        self.made.clear()
        parts = {v: body[k] for k, v in self.app.PATCH_PARTS.items() if body.get(k)}
        try:
            self.app.job_patch(self.slot['file'], json.loads(json.dumps(body.get('changes') or [])), **parts)
        except self.app.Fail as e:
            return e, None
        return self.made[-1]

    def check(self, b, body):
        self.put(b)
        self.made.clear()
        try:
            return self.app.prepare_check(dict(json.loads(json.dumps(body)), slot=self.slot['file']))
        except self.app.Fail as e:
            return e

    def look(self, b, nth, look, clothes=False):
        row = next(x for x in money.npc_look_items(b) if x['inv'] == nth)
        return {'src': 'characters', 'inv': nth, 'idx': 0, 'value': 0, 'newValue': 1, 'now': row['now'], 'look': look, 'clothes': clothes}


def some_looks(nth, rnd, n):
    """n looks of the page for one character."""
    out = [x['id'] for x in C.looks() if x['inv'] == nth and not x.get('whole')]
    rnd.shuffle(out)
    return out[:n]


# ---- swap
def swap(job):
    n, nth, seed = job
    rnd, tell, A = random.Random(seed), Tell(), App()
    a, b_ = some_looks(nth, rnd, 2)
    tag = 'swap save%02d %s %s -> %s' % (n, WHO[nth], a, b_)
    slots, theirs = by_slot(nth), SO._clothes(nth, a) | SO._clothes(nth, b_)
    pick = lambda s: next(k for k in rnd.sample(slots[s], len(slots[s])) if k not in theirs)    # noqa: E731
    kits = [pick(s) for s in (BOTTOMS, NECK, HATS)]
    wear = [{'inv': nth, 'kit': k, 'state': BASE} for k in kits]
    b0 = save(n)
    one, hist = A.prepare(b0, {'changes': [A.look(b0, nth, a)], 'npcWear': wear})
    if not tell(isinstance(one, bytes), tag + ': the look and its clothes go on in one Prepare', getattr(one, 'args', one)):
        return tell.n, tell.bad, {}
    # 2026-12-22: a look with the pieces can be more records than the 10 places (wax on Jason: 10 of his own and 3 put on): then what
    # waits must be what ranks after every record in the places (a feet record under shoes, lashes), never a piece put on
    waits = [k for x in A.slot.get('late') or [] for k in x['kits']]
    st = next(s for _, s in SO._states(one, (nth,))[1])
    rank, inside = SO._groups(nth, st)[0], [NW._kitid(e) for e in entries(one, nth)[12:22] if e != NW.BLANK]
    tell(set(kits) <= on(one, nth) and not {k['kit'] for k in waits} & set(kits)
         and (not waits or len(inside) == 10 and max(rank[k] for k in inside) <= min(rank[k['kit']] for k in waits)),
         tag + ': all on; nothing waits past the places, or only what ranks after all ten in them', (A.slot.get('late'), [(k, rank[k]) for k in inside]))
    played = game_saves(one, nth)
    tell(set(kits) <= on(played, nth), tag + ': all on after a save in the game')
    two, _ = A.prepare(played, {'changes': [A.look(played, nth, b_)]})
    if tell(isinstance(two, bytes), tag + ': the second NPC goes on', getattr(two, 'args', two)):
        row = next(x for x in C.read(two) if x['inv'] == nth)
        tell(row['now'] == b_ and not row['again'], tag + ': it reads as the second NPC', (row['now'], row['again']))
        tell(set(kits) <= on(two, nth), tag + ': the pieces the player put on stay on', set(kits) - on(two, nth))
        tell(set(kits) <= on(game_saves(two, nth), nth), tag + ': and after the next save in the game')
        rows = {x['kit']: x['row'] for x in next(y for y in NW.read(two, legs=False) if y['inv'] == nth)['on']}
        tell(all(rows[k] == 'worn' for k in kits if k in rows), tag + ': their wardrobe rows are marked worn', rows)
        tell(entries(two, 1 - nth) == entries(b0, 1 - nth), tag + ': the other character is as before')
        three, _ = A.prepare(two, {'changes': [A.look(two, nth, a)]})
        tell(isinstance(three, bytes) and set(kits) <= on(three, nth), tag + ': and over a third swap', getattr(three, 'args', ''))
    # what this Prepare says itself comes first
    other = next(k for k in slots[NECK] if k != kits[1] and k not in theirs)
    got, _ = A.prepare(played, {'changes': [A.look(played, nth, b_)], 'npcWear': [{'inv': nth, 'kit': other, 'state': BASE}]})
    tell(isinstance(got, bytes) and other in on(got, nth) and kits[1] not in on(got, nth) and {kits[0], kits[2]} <= on(got, nth),
         tag + ': another chain picked now takes the place of the old one', getattr(got, 'args', ''))
    got, _ = A.prepare(played, {'changes': [A.look(played, nth, b_)], 'takeout': {WHO[nth]: [kits[1]]}})
    tell(isinstance(got, bytes) and kits[1] not in on(got, nth) and {kits[0], kits[2]} <= on(got, nth),
         tag + ': a chain taken out now does not come back', (getattr(got, 'args', ''), on(got, nth) if isinstance(got, bytes) else ''))
    got, _ = A.prepare(played, {'changes': [A.look(played, nth, 'own')]})
    row = next(x for x in C.read(got) if x['inv'] == nth) if isinstance(got, bytes) else {}
    tell(row.get('now') == 'own' and not set(kits) & on(got, nth), tag + ': the own look comes back without them', (getattr(got, 'args', ''), row.get('now')))
    tell.note = {'swap': len(kits)}
    return tell.n, tell.bad, tell.note


def theirs(job):
    """A piece that belongs to NPC A goes with NPC A."""
    n, nth = job
    tell, A = Tell(), App()
    looks = [x['id'] for x in C.looks() if x['inv'] == nth and not x.get('whole') and x['clothes']
             and any(k in NW.PIECES and NW.PIECES[k]['body'] == WHO[nth] for k in SO._clothes(nth, x['id']))]
    a = sorted(looks)[n % len(looks)]
    b_ = next(x['id'] for x in C.looks() if x['inv'] == nth and not x.get('whole') and x['id'] != a and not SO._clothes(nth, x['id']) & SO._clothes(nth, a))
    b0, tag = save(n), 'theirs save%02d %s %s -> %s' % (n, WHO[nth], a, b_)
    mine = [k for k in sorted(SO._clothes(nth, a)) if k in NW.PIECES and NW.PIECES[k]['body'] == WHO[nth]][:1]
    one, _ = A.prepare(b0, {'changes': [A.look(b0, nth, a)], 'npcWear': [{'inv': nth, 'kit': mine[0], 'state': BASE}]})
    if tell(isinstance(one, bytes), tag + ': on', getattr(one, 'args', one)):
        two, _ = A.prepare(one, {'changes': [A.look(one, nth, b_)]})
        tell(isinstance(two, bytes) and mine[0] not in on(two, nth), tag + ": the first NPC's own clothes go with that NPC", getattr(two, 'args', ''))
    return tell.n, tell.bad, {}


def demon(job):
    """2026-12-23 (review REVIEW1, stay-on): a chain and a cap put on NPC A went on over the Demon (demon_save: its body is its outfit,
    though two of its pieces have wardrobe places). Nothing goes on over it, and the log names nothing as staying on."""
    n = job
    tell, A = Tell(), App()
    logs, real = [], A.app.log
    A.app.log = lambda *a, **k: logs.append(' '.join(map(str, a)))
    try:
        b0, tag, kits = save(n), 'demon save%02d' % n, {'feaf853e', 'c4b0b226'}
        one, _ = A.prepare(b0, {'changes': [A.look(b0, 0, 'valentina')], 'npcWear': [{'inv': 0, 'kit': k, 'state': BASE} for k in sorted(kits)]})
        if not tell(isinstance(one, bytes), tag + ': Valentina with a chain and a cap', getattr(one, 'args', one)):
            return tell.n, tell.bad, {}
        played = game_saves(one, 0)
        tell(kits <= on(played, 0), tag + ': both on after a save in the game')
        logs.clear()
        two, _ = A.prepare(played, {'changes': [A.look(played, 0, 'demon_save', True)]})
        if tell(isinstance(two, bytes), tag + ': the Demon goes on with its body', getattr(two, 'args', two)):
            row = next(x for x in C.read(two) if x['inv'] == 0)
            tell(row['now'] == 'demon_save' and not kits & on(two, 0), tag + ': nothing of NPC A goes on over the Demon', (row['now'], kits & on(two, 0)))
            keeps = [x for x in logs if 'Stays on' in x and 'on with the new look' in x]
            tell(not keeps, tag + ': and the log names nothing of NPC A as kept on', keeps[:2])
    finally:
        A.app.log = real
    return tell.n, tell.bad, {}


def costume(job):
    """stay_on.py THE TWO DEMONS. Plain: head, eyes, hands (and his feet) and every main piece of the costume are on after a save in the game,
    the pieces that need no record are still in the look, nothing to repair, picked once more it changes nothing. Then a top and a chain
    over it: the head, the horns, the helmet, what is worn below and both picks stay on; late() names every piece that goes."""
    n, nth = job
    tell, A, b0, rnd = Tell(), App(), save(n), random.Random(n * 2 + nth)
    look, head = (('demon_save', 'd1f89b0b'), ('lord_demon', '7ad74ac5'))[nth]
    tag = 'costume save%02d %s' % (n, look)
    p = C._preset(nth, look)
    outfit = [k for k, _ in p['outfit']]
    main = {k for k in outfit if SO.COSTUME[k][0] != SO.UNDERWEAR}
    top_ = {k for k in main if SO.COSTUME[k][0] in (-1, 0)}                              # horns, helmet, trousers
    face = {k for g in ('face', 'body') for k, _ in p[g] if C._role(WHO[nth], k) in SO.FACE or nth and C._role(WHO[nth], k) == 'feet'}
    tell(len(main | face) == 10, tag + ': ten main pieces', (sorted(main), sorted(face)))
    one, _ = A.prepare(b0, {'changes': [A.look(b0, nth, look, True)]})
    if not tell(isinstance(one, bytes), tag + ': goes on', getattr(one, 'args', one)):
        return tell.n, tell.bad, {}
    zone = {NW._kitid(e) for e in entries(one, nth)[2:22] if e != NW.BLANK}
    row, all_ = wheel(b0, nth), {k for g in CL.GROUPS for k, _ in p[g]} | set(outfit)
    tell(main | face <= zone and zone <= all_ | {NW._kitid(e) for e in entries(b0, nth)}, tag + ': the places hold all of those, else only pieces of the look and what was there',
         sorted((main | face) - zone | zone - all_ - {NW._kitid(e) for e in entries(b0, nth)}))
    tell(all(row[p] != k or NW._kitid(entries(one, nth)[p]) == k for p, k in ((i, NW._kitid(e)) for i, e in enumerate(entries(b0, nth)) if 2 <= i < 22)),
         tag + ': a hat or glasses the player found keep their place')
    free = {k for g in CL.GROUPS for k, _ in p[g] if k in CL.ALL_CACHE and k not in p['cache']}
    tell(free == SO.recordless(worn(one, nth)) and not free & set(map(NW._kitid, entries(one, nth))),
         tag + ': no record for a piece that has none in the save it comes from', sorted(free & set(map(NW._kitid, entries(one, nth)))))
    g = game_saves(one, nth, looks=True)
    tell(main | face | free <= worn(g, nth) | body(g, nth) and main | face <= worn(g, nth), tag + ': all on after a save in the game',
         sorted((main | face | free) - worn(g, nth)))
    for b, what in ((one, 'after Prepare'), (g, 'after a save in the game')):
        row = next(x for x in C.read(b) if x['inv'] == nth)
        tell(row['now'] == look and not row['again'], tag + ' %s: it is on, nothing to repair' % what, (row['now'], row['again']))
        again, _ = A.prepare(b, {'changes': [A.look(b, nth, look, True)]})
        tell(isinstance(again, bytes) and (SO.same(b, again) or what[6] == 'a') or getattr(again, 'code', '') == 'no_change',
             tag + ' %s: picked once more it changes nothing' % what, getattr(again, 'code', 'saved'))
    # a top, a chain and a tattoo over it: with the look in one Prepare, and in a second one
    slots = by_slot(nth)
    kits = [rnd.choice(sorted(slots[sl])) for sl in (TOPS, NECK)]
    M = A.app._tattoo_mod()[0]
    have = M.read(b0)['characters'][WHO[nth]]['have']
    tat = rnd.choice(sorted(x['id'] for x in M.OFFER.values() if x['who'] == WHO[nth] and x['shelf'] and x['id'] not in have))
    more = {'npcWear': [{'inv': nth, 'kit': k, 'state': BASE} for k in kits], 'tattoos': {'add': [{'owner': WHO[nth], 'item': tat}], 'remove': []}}
    for how, b, ask in (('at once', b0, dict(more, changes=[A.look(b0, nth, look, True)])), ('in two', one, more)):
        t = '%s, a top and a chain %s' % (tag, how)
        said = A.check(b, ask)
        z, _ = A.prepare(b, ask)
        if not tell(isinstance(z, bytes), t + ': go on', (getattr(z, 'code', ''), str(getattr(z, 'detail', ''))[:200])):
            continue
        g = game_saves(z, nth, looks=True)
        want = set(kits) | top_ | face
        tell(want <= worn(g, nth), t + ': they, the head, the horns and what is worn below stay on', sorted(want - worn(g, nth)))
        gone = worn(z, nth) - worn(g, nth)
        late = {k['kit']: k for x in (said.get('late') or [] if isinstance(said, dict) else []) if x['who'] == WHO[nth] for k in x['kits']}
        tell(gone <= set(late), t + ': what goes was said before Prepare', sorted(gone - set(late)))
        tell(all(late[k]['name'] for k in gone & main), t + ': the pieces of the costume by their names', [late[k] for k in gone & main])
        row = next(x for x in C.read(g) if x['inv'] == nth)
        tell(row['now'] == look and not row['again'], t + ': after a save in the game it is on, nothing to repair', (row['now'], row['again'], sorted(gone)))
    return tell.n, tell.bad, {}


# ---- risk (2026-12-23, stay_on.at_risk: the owner's own newest save has both demons as 2.1.26 put them on)
def risk(job):
    n, nth = job
    tell, A, b0, rnd = Tell(), App(), save(n), random.Random(n * 2 + nth)
    look, oth = ('demon_save', 'lord_demon')[nth], 1 - nth
    tag = 'risk save%02d %s' % (n, look)
    main = {k for k, _ in C._preset(nth, look)['outfit'] if SO.COSTUME[k][0] != SO.UNDERWEAR}
    row = lambda b, m=nth: next(x for x in C.read(b) if x['inv'] == m)                       # noqa: E731
    old = C.apply(b0, [{'inv': nth, 'look': look, 'clothes': True}])[0]
    lost = main - worn(game_saves(old, nth), nth)
    tell(bool(lost) and {SO.COSTUME[k][1] for k in lost} <= set(row(old)['risk']) and row(old, oth)['risk'] == row(b0)['risk'] == [],
         tag + ': the row names what the next save in the game takes off, and nothing for the own look', (sorted(lost), row(old)['risk']))
    tell(row(game_saves(old, nth))['again'], tag + ': gone in the game: it can be put on again')
    slots = by_slot(oth)
    kit = rnd.choice(sorted(slots[NECK]))
    moment = next(x for x in NW.read(b0, legs=False) if x['inv'] == oth)                      # (clothes the game gave for the moment: no chain goes on
    person = ('vicki', 'dook')[oth] if moment.get('problem') or moment.get('why') else ''     # there, but another person does)
    other = lambda b: {'changes': [A.look(b, oth, person)]} if person else {'npcWear': [{'inv': oth, 'kit': kit, 'state': BASE}]}      # noqa: E731
    for what, ask in (('picked once more', {'changes': [A.look(old, nth, look, True)]}), ('a pick for the other one', other(old))):
        z, _ = A.prepare(old, ask)
        if not tell(isinstance(z, bytes), '%s, %s: goes through' % (tag, what), (getattr(z, 'code', ''), str(getattr(z, 'detail', ''))[:200])):
            continue
        g = game_saves(game_saves(z, 0), 1)
        tell(row(z)['risk'] == [] and not row(z)['again'] and row(z)['now'] == look, '%s, %s: nothing at risk any more' % (tag, what), (row(z)['risk'], row(z)['again']))
        tell(main <= worn(g, nth) and not row(g)['again'], '%s, %s: all main pieces on after a save in the game' % (tag, what), sorted(main - worn(g, nth)))
        if what[0] == 'a':
            tell(row(g, oth)['now'] == person if person else kit in worn(g, oth), '%s, %s: and that is on' % (tag, what), person or kit)
            tell(worn(z, nth) == worn(old, nth) and body(z, nth) == body(old, nth), '%s, %s: not one piece of the look changed' % (tag, what), sorted(worn(z, nth) ^ worn(old, nth)))
            cut = {NW._kitid(e) for e in entries(old, nth)} - {NW._kitid(e) for e in entries(z, nth)}
            tell(cut <= SO.recordless(worn(old, nth)) | set(NW.sliders()), '%s, %s: only records it needs none for left' % (tag, what), sorted(cut))
    cash = next(x for x in money.scan(old, A.app.money_policy())['items'] if 'src' not in x and x.get('kind') in ('stash', 'cash') and x['value'] < x['max'])
    z, _ = A.prepare(old, {'changes': [dict({k: cash[k] for k in ('inv', 'idx', 'value')}, newValue=cash['value'] + 1)]})
    tell(isinstance(z, bytes) and all(entries(z, m) == entries(old, m) for m in (0, 1)), tag + ', money alone: no drawing record moves', getattr(z, 'args', ''))
    fine, _ = A.prepare(b0, {'changes': [A.look(b0, nth, look, True)]})
    z, _ = A.prepare(fine, other(fine))
    tell(isinstance(z, bytes) and entries(z, nth) == entries(fine, nth), tag + ', nothing at risk: a pick for the other one leaves its records alone', getattr(z, 'args', ''))
    return tell.n, tell.bad, {}


# ---- skin (2026-12-22, stay_on.py WHY SKIN TONE AND TATTOOS: a look's own skin tone and tattoos must stay through a save in the game)
def skin(job):
    n, nth, look, clothes, whole = job
    tell, A, b0 = Tell(), App(), save(n)
    tag = 'skin save%02d %s %s%s' % (n, WHO[nth], look, ' with its clothes' if clothes else '')
    one, _ = A.prepare(b0, {'changes': [A.look(b0, nth, look, clothes)]})
    if not tell(isinstance(one, bytes), tag + ': the look goes on', getattr(one, 'args', one)):
        return tell.n, tell.bad, {}
    rank, ids = rank_of(one, nth), [NW._kitid(e) for e in entries(one, nth)]
    have = [k for k in ids[2:22] + ids[23:] if k in rank]
    mine = {k for k in have if SO._role(nth, k) in SO.SKIN}             # its skin tone, tattoos, marks and hair colour that have a record
    late = [k for x in A.slot.get('late') or [] for k in x['kits']]
    gone = mine & {k['kit'] for k in late}
    inside = [k for k in ids[2:22] if k in rank]
    tell(all(NW.BLANK not in entries(one, nth)[2:22] and max(rank[k] for k in inside) <= rank[w] for w in gone),
         tag + ': its skin tone and tattoos wait only behind the face, the clothes and the ones of them before', ([(k, rank[k]) for k in inside], gone))
    tell(not whole or not gone, tag + ': all of its skin tone and tattoos get a place', gone)
    after = game_saves(one, nth, looks=True)
    tell(mine - gone <= body(after, nth), tag + ': after a save in the game the look records still hold them', mine - gone - body(after, nth))
    tell(gone == mine - body(after, nth), tag + ': the Review named exactly the ones that went', (gone, mine - body(after, nth)))
    tell(all(k['name'] or SO.SAY.get(k['role']) for k in late), tag + ': each one named in plain words', [k for k in late if not k['name'] and not SO.SAY.get(k['role'])])
    return tell.n, tell.bad, {'skin': len(mine), 'skinKept': len(mine - gone)}


# ---- gloves, saved (players' complaints, helper COMPLAINTS 2026-12-22)
def gloves(job):
    """Jason's black tactical gloves 7b3dc03d (Wear it now puts them on without a wardrobe row: wear_now.SEEN_AT) over NPC A, a save in the
    game, NPC B: still on (before: gone in 12 of 12 runs, kept() wanted a wardrobe row)."""
    import wear_now as W
    n, a, z = job
    tell, A, b0, G = Tell(), App(), save(n), '7b3dc03d'
    tag = 'gloves save%02d jason %s -> %s' % (n, a, z)
    have = lambda b: {k for k, _, _ in next(y for y in W.read(b) if y['inv'] == 1)['on']}         # noqa: E731
    one, _ = A.prepare(b0, {'changes': [A.look(b0, 1, a)], 'wearNow': [{'inv': 1, 'on': [[G, BASE]]}]})
    if not tell(isinstance(one, bytes) and G in have(one), tag + ': on over NPC A', getattr(one, 'args', '')):
        return tell.n, tell.bad, {}
    played = game_saves(one, 1)
    two, _ = A.prepare(played, {'changes': [A.look(played, 1, z)]})
    tell(isinstance(two, bytes) and G in have(two), tag + ': still on with NPC B', getattr(two, 'args', ''))
    tell(isinstance(two, bytes) and G in have(game_saves(two, 1)), tag + ': and after the next save in the game')
    return tell.n, tell.bad, {}


def saved(job):
    """An NPC chain kept only in a saved outfit (the trunk / wardrobe: "the trunk saves the outfit glitched"), then a look with its clothes:
    its drawing record ranks after everything worn (face, clothes, skin tone, tattoos, shape) and before what is not worn anywhere; it
    never takes a place from a worn record, and when a place is left it keeps one."""
    n, nth, look = job
    tell, A, b0 = Tell(), App(), save(n)
    tag = 'saved save%02d %s %s' % (n, WHO[nth], look)
    rnd, theirs = random.Random(n * 7 + nth), SO._clothes(nth, look)
    kit = next(k for k in rnd.sample(by_slot(nth)[NECK], len(by_slot(nth)[NECK])) if k not in theirs)
    p1, _ = A.prepare(b0, {'changes': [], 'npcWear': [{'inv': nth, 'kit': kit, 'state': BASE}]})
    if not isinstance(p1, bytes):
        return tell.n, tell.bad, {}                                   # (a save whose worn outfit npcwear does not take)
    t = C._section(p1)
    s = C._state(t, nth)
    rec = sorted(r for r in s['recs'] if r in CL.OUTFIT_SLOTS)[0]
    p2 = C._file(p1, C._write(t, s['li'], [C._set(s, rec, list(s['kits'][PA.MAIN]))]))        # the trunk's Save outfit
    p3, _ = A.prepare(p2, {'changes': [], 'wearNow': [{'inv': nth, 'off': [kit]}]})
    tell(isinstance(p3, bytes), tag + ': the chain comes off, kept in the saved outfit', getattr(p3, 'args', ''))
    if not isinstance(p3, bytes):
        return tell.n, tell.bad, {}
    g3 = game_saves(p3, nth)
    p4, _ = A.prepare(g3, {'changes': [A.look(g3, nth, look, True)]})
    if not tell(isinstance(p4, bytes), tag + ': the look goes on', getattr(p4, 'args', '')):
        return tell.n, tell.bad, {}
    ids = [NW._kitid(e) for e in entries(p4, nth)]
    rank = rank_of(p4, nth)
    at = [i for i, k in enumerate(ids) if k == kit]
    if not at:
        return tell.n, tell.bad, {}
    tell(rank[kit] == (6, 1), tag + ': it ranks after all that is worn, before what is worn nowhere', rank[kit])
    worn_late = [k for k in ids[CL.CACHE_N:] if k in rank and rank[k] < rank[kit] and k not in ids[:CL.CACHE_N]]
    tell(at[0] >= CL.CACHE_N or not worn_late, tag + ': it never keeps a place while a worn record waits', worn_late)
    tell(at[0] < CL.CACHE_N or all(rank[k] <= rank[kit] for k in ids[2:22] if k in rank), tag + ': it waits only behind what ranks before it',
         [(k, rank[k]) for k in ids[2:22] if k in rank])
    return tell.n, tell.bad, {}


# ---- lean, spare (2026-12-23, stay_on.py LEAN and SPARE)
LEAN_JOBS = [(n, nth, look, cl) for n, nth, look, cl in ((5, 0, 'vicki', True), (2, 0, 'vicki', False), (3, 1, 'dook', True), (6, 0, 'nicole', True),
                                                         (1, 1, 'raymond', True), (4, 0, 'zaria_luckett', True))]


def lean(job):
    """A look goes on: no body-slider record written as the look writer writes it is left in 12..21 or past 22, the kits stay in every look
    record, the look reads as on with nothing to repair, picked once more it changes nothing, and after a save in the game (the strict
    way) the body shape is still in the look records."""
    n, nth, look, clothes = job
    tell, A, b0 = Tell(), App(), save(n)
    tag = 'lean save%02d %s %s%s' % (n, WHO[nth], look, ' with clothes' if clothes else '')
    plain = C.apply(b0, [{'inv': nth, 'look': look, 'clothes': clothes}])[0]
    z, _ = A.prepare(b0, {'changes': [A.look(b0, nth, look, clothes)]})
    if not tell(isinstance(z, bytes), tag + ': Prepare', getattr(z, 'args', z)):
        return tell.n, tell.bad, {}
    sl = NW.sliders()
    had = [i for i, e in enumerate(entries(plain, nth)) if NW._kitid(e) in sl and SO.leanable(NW._kitid(e), e) and (12 <= i < 22 or i > 22)]
    left = [i for i, e in enumerate(entries(z, nth)) if (12 <= i < 22 or i > 22) and SO.leanable(NW._kitid(e), e)]
    tell(not left, tag + ': no body-shape record left in the places or past them', left)
    recs = lambda b: {r: {k for k, _ in v} for r, v in C._state(C._section(b), nth)['kits'].items() if r in SO.LOOKS}     # noqa: E731
    shape = {NW._kitid(entries(plain, nth)[i]) for i in had}
    tell(all(shape & recs(plain)[r] <= recs(z)[r] for r in recs(plain)), tag + ': the body-shape kits stay in every look record')
    row = next(x for x in C.read(z) if x['inv'] == nth)
    tell(row['now'] == look and not row['again'], tag + ': the look is on, nothing to repair', (row['now'], row['again']))
    again, _ = A.prepare(z, {'changes': [A.look(z, nth, look, clothes)]})
    tell(not isinstance(again, bytes) and getattr(again, 'code', '') == 'no_change' or isinstance(again, bytes) and SO.same(z, again),
         tag + ': picked once more it changes nothing', getattr(again, 'code', 'saved'))
    g = game_saves(z, nth, looks=True)
    tell(all(shape & recs(z)[r] <= recs(g)[r] for r in recs(z)), tag + ': after a save in the game (the strict way) the shape is still there')
    back, _ = A.prepare(z, {'changes': [A.look(z, nth, 'own')]})
    tell(isinstance(back, bytes) and next(x for x in C.read(back) if x['inv'] == nth)['now'] == 'own', tag + ': the own look comes back', getattr(back, 'args', ''))
    return tell.n, tell.bad, {'lean_records': len(had), 'lean_entries': len(entries(plain, nth)) - len(entries(z, nth))}


def spare(job):
    """PS5TEST's S1: Vicki with her clothes + a tattoo on the left arm + the skin of another NPC + an NPC necklace (refused 'no_cache_room' on
    6 of 6 saves before): it goes on, the necklace and the tattoo stay over a save in the game, and a record that gave its place is named."""
    import app
    import look_parts as LP
    n = job
    tell, A, b0 = Tell(), App(), save(n)
    tag = 'spare save%02d lucia vicki S1' % n
    M = app._tattoo_mod()[0]
    zone = app.tattoo_pics()['zone']
    c = M.read(b0)['characters']['lucia']
    tat = sorted(x['id'] for x in M.OFFER.values() if x['who'] == 'lucia' and x['shelf'] and zone.get(x['id']) == 'larm' and x['id'] not in c['have'])[n % 5]
    skin = sorted(e['id'] for e in LP.offer()['lucia'] if e['kind'] == 'skin')[n % 5]
    necks = sorted(k for k in by_slot(0)[NECK] if k not in SO._clothes(0, 'vicki'))
    neck = necks[n * 3 % len(necks)]
    A.app.JOB['log'] = []
    z, _ = A.prepare(b0, {'changes': [A.look(b0, 0, 'vicki', True)], 'tattoos': {'add': [{'owner': 'lucia', 'item': tat}], 'remove': []},
                          'parts': {'lucia': {'on': [{'id': skin}]}}, 'npcWear': [{'inv': 0, 'kit': neck, 'state': BASE}]})
    said = [x['m'] for x in A.app.JOB['log']]
    if not tell(isinstance(z, bytes), tag + ': all four go on in one Prepare', (getattr(z, 'code', ''), str(getattr(z, 'detail', ''))[:300])):
        return tell.n, tell.bad, {}
    g = game_saves(z, 0)
    tell(neck in on(z, 0) and neck in on(g, 0), tag + ': the necklace is on, and after a save in the game')
    worn = lambda b: {i for i, v in M.read(b)['characters']['lucia']['have'].items() if v['worn']}      # noqa: E731
    tell(tat in worn(z) and tat in worn(game_saves(z, 0, looks=True)), tag + ': the tattoo is on, and after a save in the game')
    gave = [m for m in said if 'gave its place' in m]
    tell(len(entries(z, 0)) <= NW.CACHE_MAX, tag + ': the list stays within the most entries', len(entries(z, 0)))
    st = next(x for _, x in SO._states(z, (0,))[1])
    rank = SO._groups(0, st)[0]
    tell(not [k for k in map(NW._kitid, entries(z, 0)[NW.CACHE_N:]) if k in rank and rank[k][0] <= 2 and k not in map(NW._kitid, entries(z, 0)[:NW.CACHE_N])],
         tag + ': no face or clothes worn waits past the places')
    # spare() itself on the full list: never the face, the clothes worn or a piece of this Prepare
    full = list(entries(z, 0)) + [entries(z, 0)[12]] * max(0, NW.CACHE_MAX - len(entries(z, 0)))
    i = SO.spare(C._section(z), st, 0, full, {neck})
    k = i is not None and NW._kitid(full[i])
    tell(i is None or i >= 12 and i != 22 and k != neck and (i in SO._twice(dict(st, cache=(st['cache'][0], full))) or rank.get(k, (7, 0))[0] >= 3),
         tag + ': spare() gives only a place the order puts last', (i, k, rank.get(k)))
    return tell.n, tell.bad, {'spare_gave': len(gave)}


# ---- makeup (2026-12-23, tattoo_places: what a skin piece is, from the place its record names)
def makeup(job):
    """A woman's look with real tattoos and make-up, with her clothes and NPC pieces, more records than places: a real tattoo never waits
    while make-up has a place, and the make-up that waits is named as make-up."""
    import tattoo_places as TP
    n, look = job
    tell, A, b0, rnd = Tell(), App(), save(n), random.Random(n)
    tag = 'makeup save%02d lucia %s' % (n, look)
    theirs, slots = SO._clothes(0, look), by_slot(0)
    kits = [next(k for k in rnd.sample(slots[sl], len(slots[sl])) if k not in theirs) for sl in (NECK, HATS, GLASSES, RINGS) if slots.get(sl)]
    z, _ = A.prepare(b0, {'changes': [A.look(b0, 0, look, True)], 'npcWear': [{'inv': 0, 'kit': k, 'state': BASE} for k in kits]})
    if not tell(isinstance(z, bytes), tag + ': the look with clothes and %d pieces' % len(kits), (getattr(z, 'code', ''), str(getattr(z, 'detail', ''))[:200])):
        return tell.n, tell.bad, {}
    ids = [NW._kitid(e) for e in entries(z, 0)]
    zone, past = set(ids[12:22]), [k for k in ids[NW.CACHE_N:] if k not in ids[:NW.CACHE_N]]
    ink = [k for k in past if TP.what(k) == 'tattoo']
    paint = [k for k in zone if TP.what(k) == 'makeup']
    tell(not (ink and paint), tag + ': no real tattoo waits while make-up has a place', (ink, paint))
    late = {x['kit']: x for y in SO.late(z, (0,)) for x in y['late']}
    tell(all(late[k]['role'] == 'makeup' for k in past if k in late and TP.what(k) == 'makeup'), tag + ': the make-up that waits is named make-up',
         [late[k] for k in past if k in late and TP.what(k) == 'makeup'])
    return tell.n, tell.bad, {'makeup_waits': sum(1 for k in past if TP.what(k) == 'makeup'), 'tattoo_waits': len(ink)}


# ---- moreroom (2026-12-23, stay_on.py MORE ROOM: on since 2026-12-27)


def _moreroom_jobs():
    rnd, out = random.Random(23), [(5, 0, 'vicki'), (5, 1, 'raymond'), (3, 0, 'nicole'), (6, 1, 'bush')]
    for nth in (0, 1):
        ids = sorted(x['id'] for x in C.looks() if x['inv'] == nth and x['clothes'] and not x.get('whole') and x['kind'] == 'story')
        out += [(1 + i % 8, nth, lk) for i, lk in enumerate(rnd.sample(ids, 20))]
    return out


def moreroom(job):
    """A look with its clothes + an NPC chain + two shop tattoos, with MORE_ROOM False and True: what a save in the game would lose (kits
    worn or in a look record whose only record waits past 22). With False nothing of ours ever stands in 2..11; with True nothing more is
    lost, every record is the same one, ours go only into empty places of 2..11, and the save reads right: the look is on, npcwear, wear_now,
    late and the same look picked once more; gather and scatter give the file back byte for byte."""
    import anywear
    import app
    import wear_now as W
    n, nth, look = job
    tell, b0 = Tell(), save(n)
    tag = 'moreroom save%02d %s %s' % (n, WHO[nth], look)
    M = app._tattoo_mod()[0]
    have = M.read(b0)['characters'][WHO[nth]]['have']
    tats = [x['id'] for x in sorted(M.OFFER.values(), key=lambda x: x['id']) if x['who'] == WHO[nth] and x['shelf'] and x['id'] not in have][n:n + 2]
    necks = sorted(k for k in by_slot(nth)[NECK] if k not in SO._clothes(nth, look))
    body_ = {'tattoos': {'add': [{'owner': WHO[nth], 'item': i} for i in tats], 'remove': []},
             'npcWear': [{'inv': nth, 'kit': necks[n % len(necks)], 'state': BASE}]}
    got, was = {}, SO.MORE_ROOM
    ten = lambda b: entries(b, nth)[2:12]                                                       # noqa: E731
    try:
        for flag in (False, True):
            SO.MORE_ROOM = flag
            A = App()
            z, _ = A.prepare(b0, dict(body_, changes=[A.look(b0, nth, look, True)]))
            if not tell(isinstance(z, bytes), '%s (%s): Prepare' % (tag, flag), (getattr(z, 'code', ''), str(getattr(z, 'detail', ''))[:200])):
                return tell.n, tell.bad, {}
            ids = [NW._kitid(e) for e in entries(z, nth)]
            want = (worn(z, nth) | body(z, nth)) & set(ids)
            lost = sorted(k for k in want if k not in ids[:NW.CACHE_N])
            g = game_saves(z, nth, looks=True)
            got[flag] = (z, lost, sum(e != NW.BLANK for e in ten(z)) - sum(e != NW.BLANK for e in ten(b0)), worn(g, nth) | body(g, nth))
        (zf, lf, _, gf), (zt, lt, at, gt) = got[False], got[True]
        tell(ten(zf) == ten(b0), tag + ': switched off, 2..11 stay as the game wrote them')
        tell(set(lt) <= set(lf), tag + ': with MORE ROOM nothing more waits past the places', (lf, lt))
        tell(sorted(e for e in entries(zt, nth) if e != NW.BLANK) == sorted(e for e in entries(zf, nth) if e != NW.BLANK), tag + ': the same drawing records either way')
        tell(all(e == o or o == NW.BLANK and SO.ours(NW._kitid(e), e) for e, o in zip(ten(zt), ten(b0))), tag + ': only our records, only in empty places of 2..11')
        tell(not lt or NW.BLANK not in entries(zt, nth)[2:22], tag + ': nothing waits while one of the 20 places is empty', (lt, at))
        tell(gf <= gt, tag + ': after a save in the game everything kept with it off is kept', sorted(gf - gt))
        m, log = SO.gather(zt, (nth,))
        tell(SO.scatter(m, log) == zt and (at == 0) == (not log), tag + ': gather and scatter give the file back byte for byte', at)
        row, rowf = (next(x for x in C.read(z) if x['inv'] == nth) for z in (zt, zf))
        tell(row['now'] == look and not row['again'] and not row['risk'], tag + ': the look is on, nothing to repair', (row['now'], row['again'], row['risk'], rowf['again']))
        tell(set(on(zt, nth)) == set(on(zf, nth)), tag + ': npcwear finds the same pieces on')
        tell({k for k, _, _ in next(x for x in W.read(zt) if x['inv'] == nth)['on']} == {k for k, _, _ in next(x for x in W.read(zf) if x['inv'] == nth)['on']},
             tag + ': Wear it now finds the same pieces on')
        tell({x['kit'] for x in SO.late(zt, (nth,))[0]['late']} == set(lt) and SO.same(zt, zt), tag + ': late() names what waits, same() reads it', (SO.late(zt, (nth,)), lt))
        again, _ = App().prepare(zt, {'changes': [A.look(zt, nth, look, True)]})
        chain = necks[n % len(necks)]                 # (the look's own clothes bring a chain: then that one goes on again, as ever)
        own = any(anywear.slot(k) == NECK for k in SO._clothes(nth, look))
        tell(isinstance(again, bytes) and (SO.same(zt, again) or own and chain not in worn(again, nth)) or getattr(again, 'code', '') == 'no_change',
             tag + ': the same look picked once more changes nothing', getattr(again, 'code', 'saved'))
        cash = next(x for x in money.scan(zt, A.app.money_policy())['items'] if 'src' not in x and x.get('kind') in ('stash', 'cash') and x['value'] < x['max'])
        z, _ = App().prepare(zt, {'changes': [dict({k: cash[k] for k in ('inv', 'idx', 'value')}, newValue=cash['value'] + 1)]})
        tell(isinstance(z, bytes) and C._section(z) == C._section(zt), tag + ': money alone: not one byte of the looks moves', getattr(z, 'args', ''))
        return tell.n, tell.bad, {'mr_jobs': 1, 'mr_whole_off': int(not lf), 'mr_whole_on': int(not lt), 'mr_wait_off': len(lf), 'mr_wait_on': len(lt),
                                  'row': '%-28s %-6s %2d -> %2d waiting, %d in 2..11' % (look, WHO[nth], len(lf), len(lt), at)}
    finally:
        SO.MORE_ROOM = was


# ---- found (2026-12-27, stay_on.py THE FOUND HATS)
def found_(job):
    """A look with clothes over it; then the player picks up hats and glasses one after the other (finds()): with every one more the pieces
    that go are those that rank last among the ones in the list of hats; a found hat keeps its place on the wheel; one an older version
    had moved gets it back; more pieces than places: the hat found last gives its own, never one that is worn."""
    n, nth, look, clothes = job
    tell, A, b0 = Tell(), App(), save(n)
    tag = 'found save%02d %s %s' % (n, WHO[nth], look)
    slots = by_slot(nth)
    kits = [sorted(slots[s])[n % len(slots[s])] for s in (NECK, RINGS) if slots.get(s)]
    z, _ = A.prepare(b0, {'changes': [A.look(b0, nth, look, clothes)], 'npcWear': [{'inv': nth, 'kit': k, 'state': BASE} for k in kits]})
    if not tell(isinstance(z, bytes), tag + ': goes on', getattr(z, 'args', z)):
        return tell.n, tell.bad, {}
    ids, row, rank = [NW._kitid(e) if e != NW.BLANK else '' for e in entries(z, nth)], wheel(z, nth), rank_of(z, nth)
    used = {k for k, r in rank.items() if r[0] < 7}
    was = [NW._kitid(e) if e != NW.BLANK else '' for e in entries(b0, nth)]
    kept = [p for p in range(2, 22) if row[p] and was[p] == row[p]]
    full = not any(not x for x in ids[2:22])
    tell(full or all(ids[p] == row[p] for p in kept), tag + ': the hats and glasses he found keep their places', [(p, row[p], ids[p]) for p in kept])
    hats = [ids[p] for p in sorted(SO.HATS, key=lambda p: (not row[p], -p)) if ids[p] in used and row[p] != ids[p]]
    tell(hats == sorted(hats, key=lambda k: (rank[k], k)), tag + ': the piece missed most stands where the next hats come last', [(k, rank[k]) for k in hats])
    gone = []
    for h in range(11):
        left, took = finds(z, nth, h, 0)
        now = used & set(ids) - left
        tell(set(gone) <= now and took <= sum(not row[p] for p in SO.HATS), tag + ': hat %d' % h, (gone, now))
        tell(all(rank[a] >= rank[b] for a in now for b in set(hats) - now), tag + ': hat %d: what goes ranks last' % h, now)
        gone = now
    # a found hat's record moved away by an older version: back in its row
    p = next((p for p in SO.HATS if row[p] and ids[p] == row[p]), None)
    if p is not None and len(used) < 18:
        t = C._section(z)
        es = entries(z, nth)
        bad = list(es)
        bad[p], bad = NW.BLANK, bad + [es[p]]
        moved = C._file(z, C._write(t, C._state(t, nth)['li'], [([PA.K_HEAD], b'[' + b','.join(bad) + b']')]))
        back, _ = SO.order(moved, (nth,))
        tell(entries(back, nth) == es, tag + ': a found hat an older version moved gets its place back')
    return tell.n, tell.bad, {'found_used': len(used), 'found_left': len(used & finds(z, nth, 3, 3)[0])}


# ---- room (2026-12-28, stay_on.room: the box "Modded pieces" of Custom Build)
def room(job):
    """Pieces put on one after the other, until more are on than there are places: each time the count says exactly what a save in the game takes off."""
    n, nth, look = job
    tell, tag, slots = Tell(), 'room save%02d %s %s' % (n, WHO[nth], look or 'own'), by_slot(nth)
    b = C.apply(save(n), [{'inv': nth, 'look': look, 'clothes': False}])[0] if look else save(n)
    over = put = 0
    for k in [sorted(ks)[-1] for s, ks in sorted(slots.items(), key=lambda x: SO.KINDS.index(x[0]) if x[0] in SO.KINDS else 99)]:
        try:
            b = SO.order(NW.apply(b, [{'inv': nth, 'kit': k, 'state': BASE}])[0], (nth,))[0]
        except NW.NpcWearError as e:
            tell(e.code == 'too_many', tag + ': only a full outfit stops a piece', e.code)
            continue
        put += 1
        r, left = SO.room(b, (nth,))[0], on(game_saves(b, nth), nth)
        kits, goes = [x['kit'] for x in r['list']], {x['kit'] for x in r['list'] if not x['stays']}
        tell(len(set(kits)) == len(kits) == r['used'] and r['free'] == max(0, r['max'] - r['used']) and 10 <= r['max'] <= 20, tag + ': the numbers fit together', r)
        tell(len(goes) == r['late'] == max(0, r['used'] - r['max']), tag + ': too many is what is more than the places, no piece waits while one is free', (r['used'], r['max'], r['late'], goes))
        tell(goes == set(kits[len(kits) - len(goes):]), tag + ': the last ones of the list go', (goes, kits[-4:]))
        mine = on(b, nth)
        tell(mine <= {x['kit'] for x in r['list'] if x['what'] == 'worn'}, tag + ': every piece put on stands in the list as worn', mine - set(kits))
        tell(left == mine - goes, tag + ': exactly the marked ones come off at a save in the game', (sorted(mine - left), sorted(goes)))
        over += r['late'] > 0
    tell(put >= 8, tag + ': the case is there: many pieces', put)
    two = SO.room(b)
    tell([x['inv'] for x in two] == [0, 1] and two[nth] == SO.room(b, (nth,))[0] and SO.room(b'no save') == [], tag + ': both characters in one call; a file that is no save: nothing')
    return tell.n, tell.bad, {'over': int(over > 0)}


# ---- check
NAMES = ('error', 'who', 'kind', 'slot', 'piece', 'why')


def said(app, e):
    """What the page gets of a refusal (_job_error and the 409 answer use the same)."""
    return dict(app._fail_more(e), error=e.code)


def check(job):
    n, nth, seed = job
    rnd, tell, A = random.Random(seed), Tell(), App()
    a = some_looks(nth, rnd, 1)[0]
    b0, slots, tag = save(n), by_slot(nth), 'check save%02d %s %s' % (n, WHO[nth], a)
    kits = [rnd.choice(slots[s]) for s in rnd.sample(sorted(slots), min(6, len(slots)))]
    body = {'changes': [A.look(b0, nth, a, True)], 'npcWear': [{'inv': nth, 'kit': k, 'state': BASE} for k in kits]}
    A.put(b0)
    was = A.files(), json.dumps(A.slot, sort_keys=True), json.dumps(A.app.JOB, sort_keys=True, default=str)
    got = A.check(b0, body)
    tell(isinstance(got, dict) and got.get('ok') is True and set(got) == {'ok', 'late', 'fit', 'room', 'stayed', 'tuneLeft', 'skipped', 'places'},
         tag + ': the check says yes', getattr(got, 'args', got))
    tell((A.files(), json.dumps(A.slot, sort_keys=True), json.dumps(A.app.JOB, sort_keys=True, default=str)) == was and not A.made,
         tag + ': it wrote nothing: no file, no slot field, no log line, no save')
    tell(not getattr(A.app.QUIET, 'on', False), tag + ': and the log speaks again')
    real, hist = A.prepare(b0, body)
    tell(isinstance(real, bytes) and isinstance(got, dict) and (A.slot.get('late') or []) == got.get('late') and (A.slot.get('lookFit') or []) == got.get('fit'),
         tag + ': Prepare does it and names the same', (getattr(real, 'args', ''), got, A.slot.get('late')))
    tell(isinstance(real, bytes) and [h['kind'] for h in hist or []] == ['characters', 'npcwear'], tag + ': its History', hist)
    tell(isinstance(real, bytes) and isinstance(got, dict) and got.get('places') == SO.room(real), tag + ': the room left, as in the save Prepare makes (2026-12-28)', got)
    # refusals: the same code and the same names from the check and from Prepare
    two = rnd.sample(slots[BOTTOMS], 2)
    strange = rnd.choice(by_slot(1 - nth)[BOTTOMS])
    plain = {'inv': nth, 'state': BASE}
    cases = [
        ('two pieces for one place', {'changes': [], 'npcWear': [dict(plain, kit=two[0]), dict(plain, kit=two[1])]},
         {'error': 'npcwear_refused', 'who': WHO[nth], 'kind': 'npcwear', 'why': 'slot_twice', 'piece': two[1], 'slot': BOTTOMS}),
        ("the other character's piece", {'changes': [], 'npcWear': [dict(plain, kit=strange)]},
         {'error': 'npcwear_refused', 'who': WHO[nth], 'kind': 'npcwear', 'why': 'wrong_body', 'piece': strange, 'slot': BOTTOMS}),
        ('a piece nobody offers', {'changes': [], 'npcWear': [dict(plain, kit='deadbeef')]},
         {'error': 'npcwear_refused', 'who': WHO[nth], 'kind': 'npcwear', 'why': 'unknown_kit'}),
        ('a look that is not the one the page saw', {'changes': [dict(A.look(b0, nth, a), now='mandy')]},
         {'error': 'save_stale_item', 'who': WHO[nth], 'kind': 'look', 'why': 'stale_item', 'row': {'src': 'characters', 'inv': nth, 'idx': 0}}),
        ('a look nobody has', {'changes': [dict(A.look(b0, nth, a), look='nobody_here')]},
         {'who': WHO[nth], 'kind': 'look', 'row': {'src': 'characters', 'inv': nth, 'idx': 0}}),
        ('an NPC piece as clothes over a look', {'changes': [A.look(b0, nth, a)], 'npcDress': [{'inv': nth, 'add': [[two[0], BASE]]}]},
         {'error': 'npcdress_refused', 'kind': 'dress', 'who': WHO[nth]}),
        ('a hairstyle nobody has', {'changes': [], 'barber': {WHO[nth]: {'style': 'deadbeef'}}}, {'error': 'barber_refused', 'kind': 'hair', 'who': WHO[nth]}),
        ('nothing to change', {'changes': []}, {'error': 'no_change'}),
    ]
    # one wrong change among many: the one it is about is named, whatever its place in the list
    many = [{'inv': x['inv'], 'idx': x['idx'], 'value': x['value'], 'newValue': x['value'] + 1} for x in money.scan(b0, A.app.money_policy())['items']
            if 'src' not in x and x.get('kind') in ('ammo', 'cash', 'stash')][:24]
    if tell(len(many) > 3, tag + ': this save has ammo to change', len(many)):
        for at in sorted({0, len(many) // 2, len(many) - 1}):
            bad = [dict(c, value=c['value'] + 7) if i == at else c for i, c in enumerate(many)]
            cases.append(('change %d of %d out of date' % (at + 1, len(many)), {'changes': bad},
                          {'error': 'save_stale_item', 'row': {'src': 'inv', 'inv': many[at]['inv'], 'idx': many[at]['idx']}}))
    for what, bad, want in cases:
        x, (y, _) = A.check(b0, bad), A.prepare(b0, bad)
        ok = isinstance(x, Exception) and isinstance(y, Exception)
        if not tell(ok, '%s: %s: both say no' % (tag, what), (x if isinstance(x, dict) else getattr(x, 'args', x), 'prepared' if isinstance(y, bytes) else getattr(y, 'args', y))):
            continue
        x, y = said(A.app, x), said(A.app, y)
        tell(x == y, '%s: %s: the same words' % (tag, what), (x, y))
        tell(all(x.get(k) == v for k, v in want.items()), '%s: %s: it names who, what and why' % (tag, what), (x, want))
    return tell.n, tell.bad, {}


# (save, character, look, with its clothes, all of its skin tone and tattoos must get a place): Vicki 30 records with her clothes, 19 of
# them waited before; the "all" ones lost a tattoo, mark or skin tone with the order before (2026-12-22: 44 of the 1,284 looks without
# their clothes, 49 of 344 with them; now 5 and 11, looks with more of those than places: Raymond, Zaria Luckett, Nicole, Dook)
SKIN_JOBS = [(5, 0, 'vicki', False, True), (5, 0, 'vicki', True, False), (5, 1, 'doug', False, True), (5, 0, 'monalisa', True, True),
             (5, 1, 'felipe', True, True), (5, 1, 'raymond', False, False), (5, 0, 'zaria_luckett', False, False), (5, 1, 'dook', True, False),
             (5, 0, 'nicole', True, False)]
PARTS = {'keeps': (keeps, keeps_jobs),
         'full': (full, lambda: [(1, 1, 'dook'), (5, 1, 'dook'), (3, 0, 'mandy')]),
         'swap': (swap, lambda: [(1 + i % 8, i % 2, 100 + i) for i in range(8)]),
         'theirs': (theirs, lambda: [(2, 1), (7, 1), (4, 0)]),
         'skin': (skin, lambda: SKIN_JOBS),
         'gloves': (gloves, lambda: [(n, a, z) for n in (2, 4, 6) for a, z in (('raul', 'bush'), ('cal', 'drequan'))]),
         'saved': (saved, lambda: [(n, nth, lk) for n in (5, 6, 7) for nth, lk in ((0, 'vicki'), (1, 'dook'), (0, 'valentina'), (1, 'raul'))]),
         'lean': (lean, lambda: LEAN_JOBS),
         'spare': (spare, lambda: list(range(1, 7))),
         'moreroom': (moreroom, _moreroom_jobs),
         'found': (found_, lambda: [(1 + i % 8, i % 2, lk, bool(i % 3)) for i, lk in enumerate(('vicki', 'dook', 'mandy', 'raul', 'valentina', 'bush', 'nicole', 'felipe'))]),
         'makeup': (makeup, lambda: [(n, lk) for n in (1, 3, 5) for lk in ('vicki', 'zaria_luckett')]),
         'room': (room, lambda: [(5, 1, ''), (5, 1, 'dook'), (3, 0, 'mandy'), (8, 0, ''), (2, 1, 'raul'), (6, 0, 'vicki')]),
         'check': (check, lambda: [(1, 0, 1), (2, 1, 2), (5, 1, 3), (8, 0, 4)]),
         'demon': (demon, lambda: list(range(1, 9))),
         'costume': (costume, lambda: [(n, nth) for n in range(1, 9) for nth in (0, 1)]),
         'risk': (risk, lambda: [(n, nth) for n in range(1, 9) for nth in (0, 1)])}


def run(x):
    name, job = x
    try:
        return name, PARTS[name][0](job)
    except Exception as e:  # noqa: BLE001 (a case that breaks is one FAIL; the others run)
        import traceback
        return name, (1, ['%s %r broke: %s' % (name, job, traceback.format_exc()[-900:])], {})


def main():
    want = [x for x in sys.argv[1:] if x in PARTS] or list(PARTS)
    jobs = [(name, j) for name in want for j in PARTS[name][1]()]
    n, bad, notes, rows = 0, [], collections.Counter(), []
    with ProcessPoolExecutor(min(8, os.cpu_count() or 1)) as ex:
        for name, (m, b, note) in ex.map(run, jobs):
            n += m
            bad += b
            for k, v in note.items():
                notes[k] += v if isinstance(v, int) else 0
                if k == 'row':
                    rows.append(v)
    if 'keeps' in want:
        # the reason for this module: without it some of these very pieces come off
        n += 1
        if not (notes['now'] == notes['pieces'] and notes['before'] < notes['pieces']):
            bad.append('keeps: all pieces stay on now and not before -- %s' % dict(notes))
        print('  on after a save in the game: %d of %d before, %d now' % (notes['before'], notes['pieces'], notes['now']))
    if 'room' in want:
        n += 1
        if notes['over'] < 2:
            bad.append('room: more pieces than places on some of them -- %s' % notes['over'])
    if 'moreroom' in want:
        for r in sorted(rows):
            print('   ' + r)
        print('  MORE ROOM: %d looks, whole after a save in the game: %d off, %d on; records waiting past the places: %d off, %d on' % (
            notes['mr_jobs'], notes['mr_whole_off'], notes['mr_whole_on'], notes['mr_wait_off'], notes['mr_wait_on']))
    if 'found' in want:
        print('  after 3 hats and 3 glasses found: %d of %d pieces in use still have their place' % (notes['found_left'], notes['found_used']))
    if 'skin' in want:
        print('  skin tone and tattoos of the looks with a record: %d, with a place: %d' % (notes['skin'], notes['skinKept']))
    for x in bad:
        print('    FAIL', x)
    print('test_stay_on: %d/%d passed   (%d jobs, %.0f s)' % (n - len(bad), n, len(jobs), time.time() - T0))
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
