# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
"""2026-12-12 (Trial): a saved outfit copied from another character's look must not pass as a normal outfit (engine/app.py
_oe_look, LOOK RECORDS). A plain script: PASS/FAIL counts, exit 0 only when every check passes. No network, no PS5; the
saves are read into memory only and nothing on disk changes.

  A no look    every save of testdata/outfits (no look on): the Outfit editor's write (app._oe_write, Prepare's) gives
               exactly what it gave before the rule (app._oe_look doing nothing) for a copy of what each character wears
               (with "Allow" and without, one piece less) and for a copy of each of the character's saved outfits
  B a look on  the same saves with a look put on by the engine's own look writer, in memory (with the look's clothes and
               without): a whole copy of what she wears now is refused (look_garment, with the piece; the page's soft
               answer and Prepare's sentence) and goes in with "Allow", as before; one piece less is look_garment too; an
               outfit of her own clothes, and the other character, are exactly as before. Without the look modules (a
               users' build) the rule finds no look and everything is as before
  B2           save01.dat with each look and its clothes: with "Allow" a whole copy of what is worn goes in as before,
               unless a piece the look put on is worn in a way only the look wrote (the game never wore it so in this
               save): then it gets the refusal it gets without the look (unknown_state), which "Allow" does not lift;
               before the rule it was written (on Jason: the Layered necklace 63bdda43, the Earpiece 3023c5cd). The same
               copy without that piece (or the two of them) goes in with "Allow", the same bytes as before. 2.1.17 (characters.py
               LOOK CLOTHES THAT SHOW): a look brings only its clothes with a drawing record; no such piece has one, so no look
               puts one on any more, and none is refused for one
  C his saves  saves given on the command line (copies of real saves with a look on): the same, for each character

python engine/test_look_copy.py [--all] [save ...]   (--all: B2 with the clothes of every look)"""
import glob, hashlib, os, re, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.stdout.reconfigure(errors='replace')
import app  # noqa: E402
import money  # noqa: E402
from sgx import featurelib as fl  # noqa: E402
from sgx import money as sgmoney  # noqa: E402
from sgx import outfiteditor as OE  # noqa: E402
try:
    import characters                    # the look writer: only in the owner's tree
except ImportError:
    characters = None

passed = failed = 0
T0 = time.time()
GEN = 'cbe62f7c'
ALL = '--all' in sys.argv[1:]
sys.argv[1:] = [a for a in sys.argv[1:] if a != '--all']
SAVES = sorted(glob.glob(os.path.join(HERE, '..', 'testdata', 'outfits', '*.dat')))


def check(ok, name, info=''):
    global passed, failed
    passed, failed = passed + bool(ok), failed + (not ok)
    print('PASS' if ok else 'FAIL', name, '' if ok else str(info)[:400], flush=True)
    return ok


def write(b, edit, rule=True):
    """'ok <sha1 of the new save>' or 'refused <code> <detail>' of app._oe_write (Prepare's write of the Outfit editor);
    rule=False: as before the rule (app._oe_look does nothing)."""
    real = app._oe_look
    if not rule:
        app._oe_look = lambda *a: None
    try:
        out, _log = app._oe_write(b, edit)
        return 'ok ' + hashlib.sha1(out).hexdigest()
    except app.Fail as e:
        m = re.match(r'Outfit editor \(outfit \w+:[0-9a-f]{8}, (\w+)\)', e.detail or '')
        return 'refused %s %s' % (m.group(1) if m else e.code, e.detail)
    finally:
        app._oe_look = real


def code(res):
    return res.split()[1] if res.startswith('refused') else 'ok'


def edits(b, inv):
    """([(name, edit)], place, worn kits) for character inv of save b: copies into a place the game lists (a free one, else
    the first one not worn) of what the character wears now (whole, whole with Allow, one piece less), of each saved
    outfit, and that place emptied."""
    who = OE.WHO[inv]
    c = OE.read(b)['characters'][inv]
    places = [s for s in c['slots'] if s['listed'] and s['slot'] != c['current']['slot']]
    free = [s['slot'] for s in places if s['empty']] or [s['slot'] for s in places]
    now = [[k['id'], k['state']] for k in c['current']['kits']]
    if not free:
        return [], None, now
    one = lambda x: {who: {'slots': {free[0]: x}}}  # noqa: E731
    out = [('whole copy', one({'kits': now, 'label': GEN})), ('whole copy, Allow', one({'kits': now, 'label': GEN, 'allowUnwritten': True})),
           ('one piece less', one({'kits': now[:-1], 'label': GEN})), ('emptied', one(None))]
    for s in c['slots']:
        if s['listed'] and s['kits'] and s['slot'] != c['current']['slot']:
            out.append(('saved outfit %s' % s['slot'], one({'kits': [[k['id'], k['state']] for k in s['kits']], 'label': s['label'], 'flag': s['flag']})))
    return out, free[0], now


def same(b, inv, tag, skip=()):
    """Every edit of edits() but those named in skip: the rule gives what was given before it."""
    ed, _free, _now = edits(b, inv)
    diff, n = [], 0
    for name, e in ed:
        if name not in skip:
            new, old = write(b, e), write(b, e, False)
            n += 1
            if new != old:
                diff.append((name, new[:90], old[:90]))
    check(n and not diff, '%s: %s, %d edits: exactly as before the rule' % (tag, OE.WHO[inv], n), diff or 'no place the game lists')


# ---- A. no look on: exactly as before ----
print('A. saves without a look', flush=True)
check(len(SAVES) >= 10, 'the outfit saves of testdata are here', len(SAVES))
for p in SAVES:
    b = open(p, 'rb').read()
    check(app._oe_looks_on(b) == set(), '%s: no character has another look on' % os.path.basename(p))
    for inv in (0, 1):
        same(b, inv, os.path.basename(p))

# ---- B. a look on, put on in memory by the engine's own writer ----
print('B. the same saves with a look on', flush=True)
if characters is None:
    print('SKIP B: this tree has no look writer (a users\' build)', flush=True)
else:
    looks = characters.looks()
    for p in SAVES[:2]:
        b0 = open(p, 'rb').read()
        for inv in (0, 1):
            who, L = OE.WHO[inv], next(x for x in looks if x['inv'] == inv and x['clothes'])
            was = {k['id'] for k in OE.read(b0)['characters'][inv]['current']['kits']}      # worn before the look
            for clothes in (True, False):
                tag = '%s, %s, a look on%s' % (os.path.basename(p), who, '' if clothes else ' without its clothes')
                b1, _log = characters.apply(b0, [{'inv': inv, 'look': L['id'], 'clothes': clothes}])
                check(app._oe_looks_on(b1) == {inv}, '%s: the rule finds the look (money.patch\'s own rule)' % tag, app._oe_looks_on(b1))
                ed, free, now = edits(b1, inv)
                ed = dict(ed)
                came = {k[0] for k in now if k[0] not in was}                            # what the look put on
                mine = [k for k in now if k[0] in was]                                   # worn before the look too
                check(free and (came or not clothes), '%s: what is worn: %d pieces the look put on, %d worn before it' % (tag, len(came), len(mine)), (free, len(now)))
                if not free:
                    continue
                if not came:
                    same(b1, inv, tag + ', no piece of the look worn')
                    continue
                new, old = write(b1, ed['whole copy']), write(b1, ed['whole copy'], False)
                piece = re.search(r'Piece ([0-9a-f]{8})', new)
                check(old.startswith('ok') and code(new) == 'look_garment' and piece and piece.group(1) in came,
                      '%s: a whole copy of what is worn passed before; now it is refused, look_garment, with a piece the look put on' % tag, (new[:200], old[:60]))
                check(app.OE_SAY['look_garment'] in new and "another character's look" in new and 'Trial' in new
                      and not any(x['name'].lower() in new.lower() for x in looks),
                      '%s: Prepare\'s sentence says it is another character\'s look, Trial, and names no look' % tag, new)
                try:
                    app._oe_guard(OE, b1, ed['whole copy'])
                    soft = None
                except fl.FeatureError as e:
                    soft = app._oe_refused(OE, b1, ed['whole copy'], e)
                check(soft and soft['code'] == 'look_garment' and soft['piece'] in came and soft['who'] == who and soft['slot'] == free
                      and "another character's look" in soft['text'],
                      '%s: the page\'s soft answer: code look_garment, the piece to take off, the place, the sentence' % tag, soft)
                new, old = write(b1, ed['whole copy, Allow']), write(b1, ed['whole copy, Allow'], False)
                check(new.startswith('ok') and new == old, '%s: with "Allow" (Trial) the whole copy goes in, the same bytes as before' % tag, (new[:90], old[:90]))
                if new.startswith('ok'):
                    out, _ = app._oe_write(b1, ed['whole copy, Allow'])
                    got = next(s for s in OE.read(out)['characters'][inv]['slots'] if s['slot'] == free)
                    check([[k['id'], k['state']] for k in got['kits']] == now, '%s: the place then holds what is worn, piece for piece' % tag)
                less = ed['one piece less'][who]['slots'][free]
                new, old = write(b1, ed['one piece less']), write(b1, ed['one piece less'], False)
                if any(k[0] in came for k in less['kits']):
                    check(code(new) == 'look_garment', '%s: one piece less: look_garment (before: %s)' % (tag, code(old)), new[:200])
                else:
                    check(new == old, '%s: one piece less, no piece of the look left: as before' % tag, (new[:90], old[:90]))
                allow1 = {who: {'slots': {free: dict(less, allowUnwritten=True)}}}
                new, old = write(b1, allow1), write(b1, allow1, False)
                check(new.startswith('ok') and new == old, '%s: one piece less with "Allow": in, as before' % tag, (new[:90], old[:90]))
                if mine:
                    e = {who: {'slots': {free: {'kits': mine, 'label': GEN}}}}
                    new, old = write(b1, e), write(b1, e, False)
                    check(new == old, '%s: what is worn without the pieces the look put on (%d, the own ones): as before (%s)' % (tag, len(mine), code(new)), (new[:90], old[:90]))
                same(b1, inv, tag, skip=('whole copy', 'one piece less'))
                same(b1, 1 - inv, tag + ', the other character')
                try:                              # Prepare's path: the same refusal
                    app._oe_apply(b1, ed['whole copy'])
                    check(False, '%s: Prepare (_oe_apply) refuses the whole copy' % tag)
                except app.Fail as e:
                    check(e.code == 'outfit_refused' and ', look_garment)' in e.detail, '%s: Prepare (_oe_apply) refuses the whole copy: outfit_refused, look_garment' % tag, e.detail)
                if clothes and p == SAVES[0]:     # a build without the look modules (no rows): as before
                    rows = money.playas_items, money.npc_look_items
                    money.playas_items = money.npc_look_items = lambda b: []
                    app._OE_LOOKS_ON.clear()      # its memo of the answers with the modules
                    try:
                        check(app._oe_looks_on(b1) == set() and write(b1, ed['whole copy']) == write(b1, ed['whole copy'], False),
                              '%s: without the look modules the rule finds no look, and the write is as before' % tag)
                    finally:
                        money.playas_items, money.npc_look_items = rows
                        app._OE_LOOKS_ON.clear()

    # ---- B2. "Allow" and a way of wearing only the look wrote (review of 2026-12-12) ----
    # _oe_look's refusal that "Allow" does not lift: a piece the look put on, worn in a way of wearing that only the look's
    # writer wrote (no record of the game in this save wears it so, only the look's records do). "Allow" lets in a costume
    # piece, never a way of wearing the game did not write, so the piece gets the refusal it gets without the look
    # (unknown_state). Before the rule the look's records proved it, and a whole copy with "Allow" was written. On
    # save01.dat two of Jason's looks do this, both in BASE: the Layered necklace 63bdda43 (the save has no state for it,
    # only the game's story looks wear it) and the Earpiece 3023c5cd (the game wears it in c8619955).
    print('B2. save01.dat, each look with its clothes: "Allow" and a way of wearing only the look wrote', flush=True)
    LIFTED = set(OE.ALLOWED_CODES) | {'look_garment', 'unowned_garment', 'unverified_garment'}   # what "Allow" lets in
    KNOWN = {('jason', '63bdda43'), ('jason', '3023c5cd')}
    # 2026-12-14, all 301 looks with clothes: the pieces "Allow" cannot lift, one after the other ("as before" for every other look)
    EXPECT = {
        'benicio_banda': [('unknown_state', '63bdda43')], 'billy': [('unknown_state', '63bdda43')], 'darianna': [('unknown_state', 'd083c7b8')],
        'dealergoon_joe': [('unknown_state', '63bdda43')], 'debora': [('garment_dropped', '8da57a1c')],
        'deputy_giordano': [('unknown_state', '03b49e0f')], 'donatello_lambrini': [('unknown_state', '4f96eaf5')],
        'dylan_mac': [('unknown_state', '63bdda43')], 'ej_billysgang': [('unknown_state', '53a416ea')], 'gustavo': [('unknown_state', '3023c5cd')],
        'joe_lannuzzi': [('unknown_state', '4f96eaf5')], 'luis': [('unknown_state', '63bdda43')],
        'mendez': [('unknown_state', '03b49e0f'), ('unknown_state', '3023c5cd')], 'moses_watkins': [('not_compatible', '2a7b538b')],
        'nolan_crockett': [('unknown_state', '63bdda43')], 'parole_officer': [('unknown_state', '03b49e0f')],
        'pete_galecki': [('unknown_state', '3023c5cd')], 'tal_dj_sj': [('unknown_state', 'bec96d09')],
        'wyman': [('unknown_state', '63bdda43'), ('not_compatible', '2a7b538b')], 'zach': [('not_compatible', 'a2a8f72c')],
    }
    b0 = open(os.path.join(HERE, '..', 'testdata', 'outfits', 'save01.dat'), 'rb').read()
    worn0 = [{k['id'] for k in c['current']['kits']} for c in OE.read(b0)['characters']]   # worn before a look
    tried, kept, hard, bad, cases, every = 0, 0, 0, [], {}, set()
    # 2026-12-14: 301 looks have clothes. Every one of the first 33, every one whose clothes are known to show, and every
    # eighth of the others (--all: every one)
    dressed = [x for x in looks if x['clothes']]
    first = {x[:2] for x in characters._TABLE[:33]}
    sure = [x for x in dressed if (x['inv'], x['id']) in first or not x.get('try')]
    for L in dressed if ALL else sure + [x for x in dressed if x not in sure][::8]:
        inv, tried = L['inv'], tried + 1
        who = OE.WHO[inv]
        b1, _log = characters.apply(b0, [{'inv': inv, 'look': L['id'], 'clothes': True}])
        ed, free, now = edits(b1, inv)
        if not free:
            bad.append((L['id'], 'no place the game lists'))
            continue
        came = {k[0] for k in now if k[0] not in worn0[inv]}                    # what the look put on
        e = dict(ed)['whole copy, Allow']
        new, old = write(b1, e), write(b1, e, False)
        m = re.search(r'Piece ([0-9a-f]{8})', new)
        if new == old or (old.startswith('refused') and new.startswith('refused')):
            kept += 1                                    # as before (or nothing written, before and now)
        elif old.startswith('ok') and code(new) not in LIFTED and m and m.group(1) in came:
            hard += 1
            cases[L['id']] = (who, b1, e, free, now, new, old, came)
        else:
            bad.append((L['id'], new[:150], old[:60]))
        if came & {p for w, p in KNOWN if w == who}:                          # the two known pieces: always checked
            cases.setdefault(L['id'], (who, b1, e, free, now, new, old, came))
        every |= {(who, p) for p in came}
    check(not bad and kept + hard == tried,
          'save01.dat, %d looks with their clothes: with "Allow" a whole copy of what is worn goes in as before the rule (%d), or is '
          'refused for a piece the look put on in a way only the look wrote (%d)' % (tried, kept, hard), bad)
    tried_ids = {x['id'] for x in (dressed if ALL else sure + [x for x in dressed if x not in sure][::8])}
    # 2.1.17 LOOK CLOTHES THAT SHOW (characters.py): a look whose clothes nobody saw work brings only its clothes with a drawing record
    # (engine/npcwear.py has one for none of the pieces of EXPECT), so no look puts such a piece on any more and none is refused for one
    # (until 2.1.16: exactly the looks of EXPECT, the two KNOWN pieces among them)
    import npcwear
    want = {lid for lid, v in EXPECT.items() if any(p in npcwear.PIECES for _, p in v)}      # (the looks whose such piece could still go on)
    check(not want and set(cases) == want & tried_ids, 'save01.dat: exactly the looks known to have such a piece (%d; since 2.1.17 none: no such piece has '
          'a drawing record, so none goes on)' % len(cases), (sorted(set(cases) - want), sorted(want & tried_ids - set(cases))))
    check(not (every & KNOWN) and not {(c[0], p) for c in cases.values() for p in c[7]} & KNOWN,
          'save01.dat, jason: no look puts on the Layered necklace 63bdda43 or the Earpiece 3023c5cd any more (2.1.17: no drawing data, left out)',
          sorted(cases))
    for lid, (who, b1, e, free, now, new, old, came) in sorted(cases.items()):
        tag = 'save01.dat, %s, the look %s with its clothes' % (who, lid)
        # 2026-12-14: a look can have more than one such piece (Mendez: the earpiece and a duty belt). The editor names one at a
        # time: each named one is taken off until the rest goes in. Exactly the pieces of EXPECT, in this order, with their codes
        named, rest = [], list(now)
        while len(named) < 8:
            said = write(b1, {who: {'slots': {free: {'kits': rest, 'label': GEN, 'allowUnwritten': True}}}})
            m = re.search(r'Piece ([0-9a-f]{8})', said)
            if said.startswith('ok') or not m:
                break
            named.append((code(said), m.group(1)))
            rest = [k for k in rest if k[0] != m.group(1)]
        want, p = named[0] if named else ('', '')
        check(old.startswith('ok') and new.startswith('refused') and named == EXPECT.get(lid) and {x for _, x in named} <= came
              and {x for w, x in KNOWN if w == who and x in came} <= {x for c, x in named if c == 'unknown_state'},
              '%s: with "Allow" a whole copy is refused for exactly %s ("Allow" does not lift it); before the rule it was written'
              % (tag, ', '.join('%s %s' % x for x in named)), (lid, named, new[:200], old[:60]))
        check(new.startswith('refused') and app.OE_SAY.get(want, '\0') in new, "%s: Prepare's sentence says why" % tag, new)
        try:
            app._oe_guard(OE, b1, e)
            soft = None
        except fl.FeatureError as x:
            soft = app._oe_refused(OE, b1, e, x)
        check(soft and soft['code'] == want and soft['piece'] == p and soft['who'] == who and soft['slot'] == free,
              "%s: the page's answer: the code, the piece to take off, the place" % tag, soft)
        less = {who: {'slots': {free: {'kits': rest, 'label': GEN, 'allowUnwritten': True}}}}
        new, old = write(b1, less), write(b1, less, False)
        check(new.startswith('ok') and new == old,
              '%s: the same copy without %s goes in with "Allow", the same bytes as before' % (tag, ' and '.join(x for _, x in named)), (new[:150], old[:90]))

# ---- C. saves given on the command line ----
if sys.argv[1:]:
    print('C. the saves given', flush=True)
for p in sys.argv[1:]:
    b = open(p, 'rb').read()
    on = app._oe_looks_on(b)
    for inv in (0, 1):
        tag, who = '%s, %s' % (os.path.basename(p), OE.WHO[inv]), OE.WHO[inv]
        ed, free, now = edits(b, inv)
        if not ed:
            print('     %s: no place the game lists, left out' % tag, flush=True)
            continue
        only = app._oe_look_kits(who, app._oe_looks_now(b).get(inv)) or ()
        hold = inv in on and any(int(k[0], 16) in only for k in now)
        if not hold:
            same(b, inv, tag + (', a look on, no piece of it worn' if inv in on else ''))
            continue
        d = dict(ed)
        new = write(b, d['whole copy'])
        check(code(new) == 'look_garment', '%s, a look on: a whole copy of what is worn: look_garment' % tag, new[:200])
        new, old = write(b, d['whole copy, Allow']), write(b, d['whole copy, Allow'], False)
        check(new.startswith('ok') and new == old, '%s, a look on: with "Allow" it goes in, as before' % tag, (new[:90], old[:90]))
        same(b, inv, tag + ', a look on', skip=('whole copy', 'one piece less'))

print('\n%d passed, %d failed (%d s)' % (passed, failed, time.time() - T0))
sys.exit(1 if failed else 0)
