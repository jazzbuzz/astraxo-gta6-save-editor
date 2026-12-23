# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these lines and every other credit in this file.
"""2026-12-11 (Trial; the owner: "when I go in game, I have to see them"): every ready outfit of the list and every Outfit editor
edit is one the game shows, by Save Garage 1.57.0's rules (NotHGM, GPL-3.0) and two stricter ones of our own. On the 12
decrypted saves of testdata/outfits, read into memory only (nothing is written to a file).

  A  every ready outfit of the list, both characters, every save, each alone, as the page sends it (into the place the list
     fills first; on a full list a replace of the first place in use nobody wears): either written and read back in that
     place (the record the list writes: kits without the body armour the character does not own, label, flag), Save
     Garage's check passing on the save with its clothes given, no story / stall piece or watch it does not own, no piece
     no console showed, and exactly the clothes Save Garage's Wardrobe add path gives with it (its pieces, its wardrobe
     places; round 2: the 7 its catalogue has and ours lacks too); or marked blocked on the page (code, pieces, text) and
     refused (outfit_blocked) with nothing written, the reason shown true here (its own clothes given, the save rebuilt the
     game's way). What a character owns is Save Garage's reading (every row of its clothing table, the lockers too)
  B  G1 body armour: Create's ready looks leave out the vest the character does not own ('leftOut'), keep an owned one,
     and hold every outfit of the Outfits page (less that armour); the Outfit editor refuses an unowned one in a whole
     outfit of the game too (Save Garage 1.56.0's own check takes that), and keeps it in a place whose record holds it;
     round 2: Lucia's vest in a locker row counts as owned (The Cartel Heist keeps it, as in Save Garage)
  C  G4 the hidden place a1205245: a record refused (hidden_place, on every path), emptying it goes
  D  G5 the Prepare's result: more than 10 outfits in the 11 places refused (list_full), unless the save held more already
     and never more than it held (round 2: counted against the save as the Prepare got it, app._oe_write's explicit
     `before`, after the list's changes too, in both orders); a replace and a move go, a save with 11 keeps its edits in
     place and may refill a place the list empties, the check of one place does not count
  E  not_shown: Jason's orange Mascot suit refused, with allowUnwritten too; never a tile of the new Outfit editor
  F  the words: each new refusal has its sentence (app.OE_SAY) and, round 2, its code where the page finds it (ui/app.js
     errorText: the first of its codes named in the detail, within the 300 characters a job keeps)
  A also proves the lead's Q2 decision (2026-12-11): an outfit Save Garage's Wardrobe add path refuses for its item cap
  (save01, Lucia at 5,832 Items) is blocked too (sg_refused, the reason in its text), by Save Garage's own count

  python -I -B engine/test_outfits_must.py        exit 0 = every check passed
"""
import collections, glob, os, re, sys, time
from concurrent.futures import ProcessPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.stdout.reconfigure(errors='replace')
import app, money as M, neon_outfits as O   # noqa: E402
from sgx import items as SGI, outfiteditor as OE, outfits as SGO, savedit  # noqa: E402

DATA = os.path.join(os.path.dirname(HERE), 'testdata', 'outfits')
MP = {'presets': True, 'outfitwear': True, 'garments': True}
H = '%08x' % O.HIDDEN_SLOT
GEN = '%08x' % O.OUTFIT_LABEL
SHY = {0x408405aa, 0x7fe398da}                                   # worked out here: Save Garage 1.57.0 tryonpieces.NO_SHOW
STALL = frozenset().union(*M.STALL_GARMENTS.values())
NEVER = M.STORY_GARMENTS | M.LUXURY_WATCHES | STALL               # never given by an outfit
OZ_REFUSED = ['outfit_blocked', 'hidden_place', 'list_full', 'not_shown']   # ui/app.js errorText, in its order
PASSED, FAILED = [], []


def check(ok, name, info=''):
    (PASSED if ok else FAILED).append(name)
    print('%s %s%s' % ('PASS' if ok else 'FAIL', name, '' if ok else '  %s' % (info,)), flush=True)
    return ok


def fail_of(fn, *a):
    try:
        fn(*a)
    except app.Fail as e:
        return e
    return None


def sg_takes(b, who, slot, rec):
    """Save Garage's check alone (no acknowledgement, no allowUnwritten) of the record (kits [[id, state]], label, flag)."""
    try:
        return OE.check(b, {who: {'slots': {slot: {'kits': rec[0], 'label': rec[1], 'flag': rec[2]}}}})[who][slot] == []
    except savedit.SaveError:
        return False


def sg_gives(n, o, have):
    """{garment: wardrobe place} that Save Garage's Wardrobe add path gives character n with the ready outfit o (its
    outfits.apply step 1: outfits._catalog of our copy of its engine, the place its items.ITEMS entry names; never a piece
    only an owner wears, its 1.57.0 rule), less the garments the character owns (have) and the story / stall pieces and
    watches it never gets with an outfit (the owner's Q1)."""
    out = {}
    for g, _ in o['kits']:
        e = SGO._catalog('%08x' % g, OE.WHO[n])
        if e and g not in have and g not in NEVER and not O.owner_only(g, n):
            out[g] = int(e['s'], 16)
    return out


def sg_cap(b, n):
    """What Save Garage's item cap reads for character n on save b: (what it owns by outfits._have, the Items entries it holds)."""
    ents, secs, *_ = M._load(b)
    return SGO._have(b, OE.WHO[n]) or set(), len(SGI._column(M._invs(secs[M._sec(ents, M.SEC_INV)])[n][M.K_ITEMS]))


def sg_item_over(cap, n, o):
    """Whether Save Garage's Wardrobe add path refuses the ready outfit o for character n for its item cap (cap: sg_cap), by
    its own code (outfits.apply step 1: the outfits._catalog pieces the character lacks; items.apply: refused when
    items.item_over of the Items entries it holds and those it adds), and those pieces ('%08x', sorted)."""
    have, n_items = cap
    add = sorted({g for g, _ in o['kits'] if SGO._catalog('%08x' % g, OE.WHO[n]) and g not in have})
    return bool(add) and SGI.item_over(n_items, len(add)), ['%08x' % g for g in add]


def sg_bad(b, who, slot, rec):
    """2026-12-12: the pieces of the record (as sg_takes) that Save Garage's check has a problem with, by each piece's own
    answer (outfiteditor.check_pieces, as the Outfit editor's page reads it): {'%08x': [codes]}, or None when it can not run."""
    try:
        each = OE.check_pieces(b, {who: {'slots': {slot: {'kits': rec[0], 'label': rec[1], 'flag': rec[2]}}}})[who][slot]
    except savedit.SaveError:
        return None
    return {g: list(c) for g, c in each.items() if c}


def sg_code(b, who, slot, rec):
    """2026-12-12: the code Save Garage's check refuses the record for (as sg_takes): its error's, else its first problem."""
    try:
        probs = OE.check(b, {who: {'slots': {slot: {'kits': rec[0], 'label': rec[1], 'flag': rec[2]}}}})[who][slot]
    except savedit.SaveError as e:
        return str(e)
    return probs[0] if probs else None


def why_ok(bl, bad=None, code=None):
    """2026-12-12 (the owner: "why save garage is mention there and why it says refused"): a blocked outfit the check does
    not take lists its reasons for the page (why: [[code, ['%08x']]]): first the check's own code (given `code`, sg_code)
    with the pieces it named; each piece once; given `bad` (sg_bad), exactly the pieces the check has a problem with (and
    the ones it named), each under one of its own reasons; its sentence gives the first reason's words, names no checker
    and no refusal, and fits what a job keeps (O.TEXT_MAX)."""
    why = bl.get('why')
    if not (isinstance(why, list) and why and all(isinstance(w, list) and len(w) == 2 and isinstance(w[0], str) and isinstance(w[1], list) for w in why)):
        return False
    every, first, named = [p for _, ps in why for p in ps], why[0][0], set(bl['pieces'])
    return (named <= set(why[0][1]) and len(every) == len(set(every)) and all(re.fullmatch('[0-9a-f]{8}', p) for p in every)
            and (code is None or first == code)
            and (bad is None or (set(bad) <= set(every) <= set(bad) | named
                                 and all(c in bad.get(p, ()) or (c == first and p in named) for c, ps in why for p in ps)))
            and O.SG_SAY.get(first, first) in bl['text'] and len(bl['text']) <= O.TEXT_MAX and not re.search('Save Garage|refus', bl['text'], re.I))


def page_code(detail):
    """The code the page finds in an outfit_refused detail (ui/app.js errorText), on the part a job keeps."""
    d = (detail or '')[:300]
    return next((c for c in OZ_REFUSED if re.search(r'\b%s\b' % c, d)), None)


# ======================================================================= A. every ready outfit (one save a process)
def part_a(path):
    """(failures [(what, ...)], counts) for one save."""
    b = open(path, 'rb').read()
    ents, secs, gaps, head, tail = M._load(b)
    i_inv, i_look = M._sec(ents, O.SEC_INV), M._sec(ents, O.SEC_LOOKS)
    E = O._outfit_entries(secs[i_look])
    bad, count = [], collections.Counter()
    for n in (0, 1):
        e = E.get(n)
        if e is None:
            continue
        who, by_key = OE.WHO[n], {x['key']: x for x in e['slots']}
        owned = O._owned_by(secs, i_inv, n)
        have, cap = owned or frozenset(), sg_cap(b, n)
        if owned != sg_owns(b, n):                      # round 2: Save Garage's reading, a locker's rows too
            bad.append(('what the character owns is not Save Garage\'s reading', who, len(have), len(sg_owns(b, n))))
        mine = {g['item'] for g in O.garment_catalog(n)}
        bl = O.named_blocked(b, n)
        items = {x['n']: x for x in O.outfit_list(b, n)['named']['items']}
        if any(x.get('blocked') != bl.get(x['n']) for x in items.values() if x['have'] is None) \
                or any('blocked' in x for x in items.values() if x['have'] is not None):
            bad.append(('the page\'s marks are not named_blocked', who))
        v = next(r for r in O.unlock_rows(ents, secs) if r['kind'] == 'named' and r['inv'] == n)['value']
        full = sum(not O._vacant(by_key[k]) for k in O.LABEL_ORDER) >= O.LIST_LIMIT     # the list takes a replace only
        free = [] if full else [k for k in O.LISTED if O._vacant(by_key[k])]
        at = free[0] if free else next((k for k in O.LISTED if not O._vacant(by_key[k]) and k not in (e['active'], e['preferred'])), None)
        if at is None:
            continue
        clear = [] if free else ['%08x' % at]
        count['characters by a replace' if clear else 'characters by an add'] += 1
        base = O._put_named(secs[i_look], n, (), clear)[0] if clear else secs[i_look]      # the place as the check sees it
        first_blocked = None
        for o in O.named_offer(n):
            x = items[o['n']]
            if x['have'] is not None:
                continue
            ch = {'src': 'named', 'inv': n, 'idx': 0, 'value': v, 'newValue': v + 1 - len(clear), 'pick': [o['n']], 'clear': clear,
                  'place': [[o['n'], '%08x' % at]] if clear else []}
            work, log, err, done = list(secs), [], None, {}
            try:
                done = O.apply_changes(ents, work, [ch], log)
            except M.SaveError as ex:
                err = ex
            kits = [k for k in o['kits'] if k[0] not in O.ARMOUR or k[0] in have]      # the record the list writes
            rec = ([['%08x' % g, '%08x' % s] for g, s in kits], '%08x' % o['label'], o['flag'])
            want_story = sorted({k for k, _ in o['kits'] if k in NEVER and k not in have})
            want_shy = sorted({k for k, _ in kits if k in SHY})
            give = sg_gives(n, o, have) if owned is not None else {}
            if 'blocked' in x:
                count['blocked ' + x['blocked']['code']] += 1
                if first_blocked is None:
                    first_blocked = ch
                code, pieces = x['blocked']['code'], x['blocked']['pieces']
                if err is None or str(err) != 'outfit_blocked' or work != secs or log or getattr(err, 'blocked', {}).get('code') != code \
                        or not x['blocked']['text'] or not (getattr(err, 'detail', '') or '').startswith(O.WHO[n]):
                    bad.append(('blocked but not refused right', who, o['n'], str(err), code))
                    continue
                if len(x['blocked']['text']) > O.TEXT_MAX:      # 2026-12-12: the whole sentence reaches the page (a job keeps 300)
                    bad.append(('its sentence is longer than a job keeps', who, o['n'], len(x['blocked']['text'])))
                    continue
                if code == 'not_shown':
                    ok = want_shy and pieces == ['%08x' % k for k in want_shy]
                elif code == 'story_pieces':
                    ok = want_story and sorted(pieces) == ['%08x' % k for k in want_story] and not want_shy
                elif code == 'not_given':                   # a piece Save Garage gives that our writer can not give its way
                    ok = pieces and set(pieces) <= {'%08x' % g for g in give} and not want_story and not want_shy
                elif O.SG_SAY['item_limit'] in x['blocked']['text']:     # Q2: Save Garage's item cap, by its own count
                    over, add = sg_item_over(cap, n, o)
                    ok = code == 'sg_refused' and over and sorted(pieces) == add and not want_shy and x['blocked'].get('why') == [['item_limit', pieces]] and why_ok(x['blocked'])
                    count['blocked for the item cap'] += ok
                else:                                   # its own clothes only (as Save Garage gives them), the save rebuilt as the editor writes it
                    w2 = list(secs)
                    if give:
                        O._garments_into(w2, i_inv, i_look, n, list(give), None, O._record(n), give)
                    w2[i_look] = base
                    b2 = M._rebuild(head, [list(q) for q in ents], w2, gaps, tail)
                    ok = code == 'sg_refused' and not want_shy and not sg_takes(b2, who, '%08x' % at, rec)
                    bad_pieces = sg_bad(b2, who, '%08x' % at, rec)
                    ok = ok and why_ok(x['blocked'], bad_pieces, sg_code(b2, who, '%08x' % at, rec))     # 2026-12-12: every bad piece, by its reason
                    count['blocked with every bad piece'] += ok and bad_pieces is not None
                if not ok:
                    bad.append(('the reason is not true', who, o['n'], code, pieces))
                continue
            if err is not None:
                bad.append(('refused, not marked', who, o['n'], str(err), getattr(err, 'detail', '')))
                continue
            count['written'] += 1
            if sg_item_over(cap, n, o)[0]:
                bad.append(('written where Save Garage refuses it for its item cap', who, o['n']))
            got = {q['key']: q for q in O._outfit_entries(work[i_look])[n]['slots']}[at]
            state = {s['slot']: s['named'] for s in O.named_state(O._outfit_entries(work[i_look])[n], n)['slots']}
            w2 = list(work)
            w2[i_look] = base
            # round 2: the clothes it came with are exactly Save Garage's (each piece, its wardrobe place; the engine's
            # _check_garments read them back as wardrobe rows under the root, as Save Garage's items.apply writes them)
            rows = sorted((it & 0xffffffff, sl & 0xffffffff) for r in done.get(n, []) for _, it, sl in r['garments']['rows'])
            count['clothes given'] += len(rows)
            count['clothes given outside our list'] += sum(1 for it, _ in rows if it not in mine)
            if rows != sorted(give.items()):
                bad.append(('clothes not as Save Garage gives them', who, o['n'], ['%08x' % g for g in sorted(set(give) ^ {it for it, _ in rows})][:6]))
            if [[('%08x' % g), ('%08x' % s)] for g, s in got['kits']] != rec[0] or got['label'] != o['label'] or got['order'] != o['flag'] \
                    or state.get('%08x' % at) != o['n'] or want_story or want_shy \
                    or not sg_takes(M._rebuild(head, [list(q) for q in ents], w2, gaps, tail), who, '%08x' % at, rec):
                bad.append(('written wrong', who, o['n']))
                count['written'] -= 1
        if first_blocked is not None:                   # the whole Prepare path once: the page's code, nothing written
            f = fail_of(app._list_and_editor, b, [first_blocked], None, MP)
            if f is None or f.code != 'save_outfit_blocked' or not f.detail:
                bad.append(('Prepare does not refuse it', who, getattr(f, 'code', None)))
    return bad, count


# ======================================================================= the rest, on a few saves
def saves():
    return {os.path.basename(f): open(f, 'rb').read() for f in sorted(glob.glob(os.path.join(DATA, '*.dat')))}


def entries(b):
    ents, secs, *_ = M._load(b)
    return O._outfit_entries(secs[M._sec(ents, O.SEC_LOOKS)])


def code_of(b, oe):
    """The refusal of the Prepare's write (app._oe_write as the Prepare's last write: counted against the save as it came,
    its explicit `before`): its detail (OE_SAY's sentence), or None when written."""
    f = fail_of(app._oe_write, b, oe, b)
    return f.detail if f else None


def soft(path, oe):
    real = app._find_slot
    app._find_slot = lambda name: {'base': path} if name == 'MUST-test' else None
    try:
        return app.outfit_editor_check('MUST-test', oe, soft=True)
    finally:
        app._find_slot = real


def sg_owns(b, n):
    """The garments Save Garage's reading counts as owned (OE.read: every row of the clothing table, a locker's too), which
    Create and the Outfit editor use; empty when it can't be read."""
    return {int(h, 16) for h in OE.read(b)['characters'][n].get('owned') or ()}


def part_b(S):
    print('B. body armour (G1)', flush=True)
    import outfit_studio
    from sgx import outfitdata as D
    vest = 0xaa9decef                                   # Lucia's Body Armor
    seen = {False: 0, True: 0}
    for name, b in S.items():
        mine = sg_owns(b, 0)
        own = vest in mine
        if seen[own]:
            continue
        d = outfit_studio.build(b, 0)
        hold = [l for l in d['looks'] if l['kind'] != 'worn' and l['kind'] != 'saved' and ('n31' == l['id'] or 'n31' in l.get('also', ()))]
        ok = len(hold) == 1 and (('%08x' % vest in [k[0] for k in hold[0]['kits']]) == own) and (hold[0].get('leftOut') == (None if own else ['%08x' % vest]))
        ok = ok and all(not O.owner_only(int(k[0], 16), 0) or int(k[0], 16) in mine for l in d['looks'] if l['kind'] not in ('worn', 'saved') for k in l['kits'])
        seen[own] = check(ok, 'B1 %s Lucia %s the vest: Create\'s ready look of The Cartel Heist %s it, every ready look holds only owned armour'
                          % (name, 'owns' if own else 'does not own', 'keeps' if own else 'leaves out (leftOut)'), [l.get('leftOut') for l in hold])
    check(all(seen.values()), 'B1 both kinds of save were here', seen)
    # every outfit of the Outfits page is among Create's ready looks: as it is, less the armour the character does not own
    # (its own look names that in leftOut); test_outfit_studio A's check, with the left-out pieces
    fewer = 0
    for name in ('save10.dat', next(k for k in S if 'SARC0004' in k)):
        for n in (0, 1):
            d, mine, lost, less = outfit_studio.build(S[name], n), sg_owns(S[name], n), [], 0
            at = {l['id']: l for l in d['looks']}
            same = {k: l['id'] for l in d['looks'] for k in l.get('also', ())}
            for o in O.named_offer(n):
                lid = 'n%d' % o['n']
                look = at.get(lid) or at.get(same.get(lid))
                full = {'%08x' % k for k, _ in o['kits']}
                want = {h for h in full if not (O.owner_only(int(h, 16), n) and int(h, 16) not in mine)}
                less += want != full
                if look is None or {k[0] for k in look['kits']} != want or (look['id'] == lid and set(look.get('leftOut', ())) != full - want):
                    lost.append(o['n'])
            fewer += less
            check(not lost, 'B4 %s %s: each of the %d outfits of the Outfits page is in Create, %d of them less the armour not owned (leftOut)'
                  % (name, OE.WHO[n], len(O.named_offer(n)), less), lost[:8])
    check(fewer > 0, 'B4 outfits less their armour were among them (%d)' % fewer)
    # a whole outfit of the game holding armour the character does not own (no story piece, watch or not-shown piece)
    found = None
    for name, b in S.items():
        for n in (0, 1):
            who, have, e = OE.WHO[n], sg_owns(b, n), entries(b).get(n)
            by_key = {x['key']: x for x in e['slots']}
            free = [k for k in O.LISTED if O._vacant(by_key[k])]
            if len(free) < 2:
                continue
            for o in D.OUTFITS:
                ks = [(int(g, 16), int(s, 16)) for g, s in o['kits']]
                arm = [g for g, _ in ks if O.owner_only(g, n) and g not in have]
                if o['who'] == who and o.get('name') and arm and not any(g in NEVER and g not in have or g in SHY for g, _ in ks):
                    found = (name, b, n, who, free, o, arm)
                    break
            if found:
                break
        if found:
            break
    if not check(found is not None, 'B2 a whole outfit of the game with armour the character does not own is here'):
        return
    name, b, n, who, free, o, arm = found
    rec, at = (o['kits'], o['label'], o['flag']), '%08x' % free[0]
    edit = {who: {'slots': {at: {'kits': o['kits'], 'label': o['label'], 'flag': o['flag']}}}}
    print('   Save Garage\'s check alone %s %s (1.56.0 takes it: the gap this closes)' % ('takes' if sg_takes(b, who, at, rec) else 'refuses', o['name']))
    said = code_of(b, edit)
    check(said is not None and ('%08x' % arm[0]) in said and 'disappear' in said, 'B2 %s %s %s: the Outfit editor refuses it, naming the armour' % (name, who, o['name']), said)
    ev = soft(os.path.join(DATA, name), edit)['refused']
    check(ev and ev['code'] == 'hides_outfit' and ev['piece'] == '%08x' % arm[0], 'B2 the page\'s check says the same (hides_outfit, the piece)', ev)
    # a place whose record holds it already (written here as the game writes a record): it keeps it, a copy elsewhere does not
    ents, secs, gaps, head, tail = M._load(b)
    i = M._sec(ents, O.SEC_LOOKS)
    x = next(q for q in O._outfit_entries(secs[i])[n]['slots'] if q['key'] == free[0])
    secs[i] = M._splice(secs[i], [x['span'] + (O._kits_text([(int(g, 16), int(s, 16)) for g, s in o['kits']]),),
                                  x['label_span'] + (O._hash_text(int(o['label'], 16)),), x['order_span'] + (b'%d' % o['flag'],)])
    nb = M._rebuild(head, ents, secs, gaps, tail)
    rest = [k for k in o['kits'] if int(k[0], 16) not in arm][1:] + [k for k in o['kits'] if int(k[0], 16) in arm]
    guard = []
    for target in ({at: {'kits': rest, 'label': o['label']}}, {'%08x' % free[1]: {'kits': o['kits'], 'label': o['label'], 'flag': o['flag']}}):
        try:
            app._oe_guard(OE, nb, {who: {'slots': target}})
            guard.append(None)
        except savedit.SaveError as ex:
            guard.append((str(ex), (getattr(ex, 'detail', None) or '')[:8]))
    check(guard[0] is None, 'B3 the place that holds the armour already keeps it (one piece taken off)', guard[0])
    check(guard[1] == ('hides_outfit', '%08x' % arm[0]), 'B3 a copy of it into another place is refused (hides_outfit, the armour)', guard[1])
    # round 2 (review point 1): a vest kept in a locker row is owned, as Save Garage reads it (SARC0002 Lucia)
    name = next(k for k in S if 'SARC0002' in k)
    b = S[name]
    ents, secs, *_ = M._load(b)
    i_inv = M._sec(ents, O.SEC_INV)
    cl = O._closet(M._invs(secs[i_inv])[0], 0)
    locker = vest not in cl['owned'] and any(x['item'] == vest and x['where'] != 'wardrobe' for x in cl['rows'])
    have = O._owned_by(secs, i_inv, 0)
    o = next(o for o in O.named_offer(0) if o['n'] == 31)
    x = next(x for x in O.outfit_list(b, 0)['named']['items'] if x['n'] == 31)
    check(locker and vest in have and vest in sg_owns(b, 0) and any(k[0] == vest for k in o['kits']) and O._kits_for(o, have) == [tuple(k) for k in o['kits']]
          and 'out' not in x, 'B5 %s Lucia keeps her vest in a locker row only: she owns it (Save Garage\'s reading), The Cartel Heist keeps it' % name,
          (locker, vest in have, x.get('out'), x.get('blocked')))
    v = next(r for r in O.unlock_rows(ents, secs) if r['kind'] == 'named' and r['inv'] == 0)['value']
    e = entries(b)[0]
    at = next((k for k in O.LISTED if O._vacant({q['key']: q for q in e['slots']}[k])), None)
    if x['have'] is None and 'blocked' not in x and at is not None:
        work = list(secs)
        O.apply_changes(ents, work, [{'src': 'named', 'inv': 0, 'idx': 0, 'value': v, 'newValue': v + 1, 'pick': [31], 'clear': [], 'place': []}], [])
        got = {q['key']: q for q in O._outfit_entries(work[M._sec(ents, O.SEC_LOOKS)])[0]['slots']}[at]
        check(any(g == vest for g, _ in got['kits']), 'B5 the list writes The Cartel Heist with the vest there')
    else:
        check(False, 'B5 The Cartel Heist can be added on %s' % name, (x.get('have'), x.get('blocked'), at))


def part_c(S):
    print('C. the hidden place (G4)', flush=True)
    name = next(k for k in S if 'SARC0004' in k)
    b = S[name]
    for n in (0, 1):
        who = OE.WHO[n]
        x = next(q for q in entries(b)[n]['slots'] if q['key'] == O.HIDDEN_SLOT)
        rec = {'kits': [['%08x' % g, '%08x' % s] for g, s in x['kits']], 'label': '%08x' % x['label'], 'flag': x['order']}
        cur = OE.read(b)['characters'][n]['current']
        mine = {'kits': [[k['id'], k['state']] for k in cur['kits'] if k['owned']][:4], 'label': GEN}
        said = code_of(b, {who: {'slots': {H: mine}}})
        r = soft(os.path.join(DATA, name), {who: {'slots': {H: mine}}})['refused']
        f = fail_of(app._list_and_editor, b, [], {who: {'slots': {H: mine}}}, MP)
        check(x['kits'] and said and 'never lists' in said and r and r['code'] == 'hidden_place' and f and f.code == 'outfit_refused'
              and page_code(f.detail) == 'hidden_place',
              'C1 %s %s: a record into the hidden place is refused on the check, the write and Prepare (the page finds hidden_place)' % (name, who), (said, r))
        check(code_of(b, {who: {'slots': {H: rec}}}) is None, 'C2 %s: the hidden place left as it is goes through' % who)
        out, n2 = app._oe_apply(b, {who: {'slots': {H: None}}})
        check(n2 == 1 and not next(q for q in entries(out)[n]['slots'] if q['key'] == O.HIDDEN_SLOT)['kits'], 'C3 %s: emptying the hidden place goes' % who)


def part_d(S):
    print('D. ten outfits at most (G5)', flush=True)
    name = next(k for k in S if 'SARC0004' in k)
    b = S[name]
    for n in (0, 1):
        who, e = OE.WHO[n], entries(b)[n]
        st = O.named_state(e, n)
        by_key = {x['key']: x for x in e['slots']}
        free = ['%08x' % k for k in O.LISTED if O._vacant(by_key[k])]
        used = [s['slot'] for s in st['slots'] if s['clear'] and not s['hidden']]
        if not check(st['inUse'] == 10 and free and used, 'D0 %s %s: 10 outfits (the hidden one too) and a free place' % (name, who), st['inUse']):
            continue
        t = {'kits': [['%08x' % g, '%08x' % s] for g, s in by_key[int(used[0], 16)]['kits']], 'label': '%08x' % by_key[int(used[0], 16)]['label']}
        said = code_of(b, {who: {'slots': {free[0]: t}}})
        f = fail_of(app._list_and_editor, b, [], {who: {'slots': {free[0]: t}}}, MP)
        check(said and '10 saved outfits' in said and f and f.code == 'outfit_refused' and '10 saved outfits' in f.detail
              and page_code(f.detail) == 'list_full',
              'D1 %s: an 11th outfit (a copy into the free place) is refused on the write and Prepare (list_full, the page finds it)' % who, said)
        try:
            app._oe_guard(OE, b, {who: {'slots': {free[0]: t}}})
            one = True
        except savedit.SaveError as ex:
            one = str(ex)
        check(one is True and soft(os.path.join(DATA, name), {who: {'slots': {free[0]: t}}})['refused'] is None
              and fail_of(app._oe_write, b, {who: {'slots': {free[0]: t}}}) is None,
              'D2 %s: the check of that one place, and a write without `before`, do not count (the same Prepare may empty another)' % who, one)
        check(code_of(b, {who: {'slots': {free[0]: t, used[0]: None}}}) is None, 'D3 %s: a move (Copy to the free place, Empty the first) goes' % who)
        check(code_of(b, {who: {'slots': {free[0]: t, H: None}}}) is None, 'D4 %s: the hidden place emptied makes the room' % who)
        check(code_of(b, {who: {'slots': {used[1]: t}}}) is None, 'D5 %s: a replace (into a place in use) goes' % who)
        # round 2: the count is on the Prepare's result, the list's changes too, against the save as it came
        ents, secs, *_ = M._load(b)
        v = next(r for r in O.unlock_rows(ents, secs) if r['kind'] == 'named' and r['inv'] == n)['value']
        out = {who: {'slots': {free[0]: t}}}
        empty = {'src': 'named', 'inv': n, 'idx': 0, 'value': v, 'newValue': v - 1, 'pick': [], 'clear': [used[-1]]}
        try:
            d = app._list_and_editor(b, [empty], out, MP)[0]
            now = O.named_state(entries(d)[n], n)['inUse']
        except app.Fail as ex:
            now = (ex.code, ex.detail)
        check(now == 10, 'D7 %s: the list empties a place, the editor copies into the free one: 10 in the end, it goes' % who, now)
        k = next((x['n'] for x in O.outfit_list(b, n)['named']['items'] if x['have'] is None and not x.get('blocked')), None)
        swap = {'src': 'named', 'inv': n, 'idx': 0, 'value': v, 'newValue': v, 'pick': [k], 'clear': [used[1]], 'place': [[k, used[1]]]}
        f = fail_of(app._list_and_editor, b, [swap], out, MP)
        alt = app._editor_first(b, [swap], out, MP)
        check(k is not None and f is not None and f.code == 'outfit_refused' and page_code(f.detail) == 'list_full' and alt is None,
              'D9 %s: the list replaces a place and the editor copies into the free one: 11 in the end, refused in both orders (list_full)'
              % who, (k, getattr(f, 'detail', None), alt is None))
    full = next((k for k in S if O.named_state(entries(S[k])[0], 0)['inUse'] == 11), None)
    if check(full is not None, 'D6 a save with 11 outfits is here'):
        b, e = S[full], entries(S[full])[0]
        x = next(q for q in e['slots'] if q['key'] in O.LISTED and q['kits'] and q['key'] not in (e['active'], e['preferred']) and len(q['kits']) > 1)
        less = {'kits': [['%08x' % g, '%08x' % s] for g, s in x['kits'][:-1]], 'label': '%08x' % x['label']}
        check(code_of(b, {'lucia': {'slots': {'%08x' % x['key']: less}}}) is None,
              'D6 %s Lucia: a piece taken off an outfit in place goes (11 stay 11, not more than before)' % full)
        # round 2 (the lead's rule: never more than before): the list empties a place and the editor fills it again
        mine = sg_owns(b, 0)
        y = next((q for q in e['slots'] if q['key'] in O.LISTED and q['kits'] and q['key'] != x['key']
                  and all(g in mine for g, _ in q['kits'])), None)
        ents, secs, *_ = M._load(b)
        v = next(r for r in O.unlock_rows(ents, secs) if r['kind'] == 'named' and r['inv'] == 0)['value']
        copy = {'kits': [['%08x' % g, '%08x' % s] for g, s in y['kits']], 'label': '%08x' % y['label']} if y else None
        try:
            d = app._list_and_editor(b, [{'src': 'named', 'inv': 0, 'idx': 0, 'value': v, 'newValue': v - 1, 'pick': [], 'clear': ['%08x' % x['key']]}],
                                     {'lucia': {'slots': {'%08x' % x['key']: copy}}}, MP)[0]
            now = O.named_state(entries(d)[0], 0)['inUse']
        except app.Fail as ex:
            now = (ex.code, ex.detail)
        check(y is not None and now == 11, 'D8 %s Lucia: the list empties a place and the editor fills it again: 11 stay 11, it goes' % full, now)


def part_e(S):
    print('E. pieces no console showed', flush=True)
    import outfit_builder
    name = 'save05.dat'
    b = S[name]
    e = entries(b)[1]
    free = next('%08x' % k for k in O.LISTED if O._vacant({x['key']: x for x in e['slots']}[k]))
    for allow in (False, True):
        t = {'kits': [['408405aa', '44e21c90']], 'label': GEN}
        if allow:
            t['allowUnwritten'] = True
        said = code_of(b, {'jason': {'slots': {free: t}}})
        r = soft(os.path.join(DATA, name), {'jason': {'slots': {free: t}}})['refused']
        check(said and '408405aa' in said and 'never shown' in said and page_code(said) == 'not_shown' and r and r['code'] == 'not_shown'
              and r['piece'] == '408405aa' and page_code(r['text']) == 'not_shown',
              'E1 Jason\'s orange Mascot suit refused (not_shown, the page finds it)%s' % (' with allowUnwritten' if allow else ''), (said, r))
    d = outfit_builder.build(b, 1)
    check(not any(int(v['id'], 16) in SHY for t in d['tiles'] for v in t['v']) and d['tiles'], 'E2 the new Outfit editor offers no tile of them')


def part_f():
    print('F. the words', flush=True)
    check(all(app.OE_SAY.get(k) for k in ('hidden_place', 'list_full', 'not_shown')), 'F1 each new refusal has its sentence')
    from sgx import featurelib
    bad = []
    # round 2 (review point 4): the page reads the code from the detail (the first of OZ_REFUSED it names, on the 300
    # characters a job keeps) and says it in the user's language; the sentence stays for the English detail and the log
    long = 'f' * 8 + ' (%s)' % ('A very long piece name ' * 12).strip()
    for k in ('hidden_place', 'list_full', 'not_shown') + tuple(c for c in app.OE_SAY if c not in OZ_REFUSED):
        for detail, field in ((None, 'jason:563e915a'), ('408405aa', 'lucia:9dc7a0b3'), (long, 'jason:563e915a'), (None, '')):
            e = featurelib.FeatureError(k, detail)
            e.field = field
            d = app._oe_fail(e).detail
            if not d.endswith(' %s.' % app.OE_SAY[k]) or not re.search(r'\b%s\b' % k, d[:300]) \
                    or page_code(d) != (k if k in OZ_REFUSED else None) or (field and field not in d) or (detail and 'Piece ' + detail not in d):
                bad.append(d[:120])
    check(not bad, 'F2 each refusal names its code early, where the page finds it (the 3 it has words for, no other), and keeps its sentence', bad[:3])
    check(all(x['text'] and x['code'] in ('not_shown', 'sg_refused', 'story_pieces', 'not_given') for x in O.named_blocked(open(os.path.join(DATA, 'save05.dat'), 'rb').read(), 1).values()),
          'F3 each blocked outfit has its sentence for the log')
    check(all(O.BLOCK_SAY.get(k) for k in ('not_shown', 'sg_refused', 'story_pieces', 'not_given')), 'F4 each reason an outfit is blocked for has its sentence')
    # 2026-12-12 (the owner: "why save garage is mention there and why it says refused"): users read these under a refused Prepare
    check(not [v for d in (O.BLOCK_SAY, O.SG_SAY) for v in d.values() if re.search('Save Garage|refus', v, re.I)],
          'F5 the sentence of a blocked outfit names no checker and no refusal, for every reason')
    long = [[c, ['%08x' % (0x10000000 + 8 * i + j) for j in range(6)]] for i, c in enumerate(('unowned_garment', 'unverified_garment', 'garment_dropped', 'not_compatible', 'hides_outfit'))]
    x = O._block('sg_refused', [int(long[0][1][0], 16)], {'name': 'An outfit with a rather long name for the test'}, long[0][0], long)
    check(len(x['text']) <= O.TEXT_MAX and x['text'].endswith('; and more).') and O.SG_SAY['unowned_garment'] in x['text'] and x['why'] == long,
          'F6 a long sentence keeps whole reasons within what a job keeps, the first one always; the page gets every reason', (len(x['text']), x['text']))


if __name__ == '__main__':
    t0 = time.time()
    S = saves()
    check(len(S) == 12, 'the 12 test saves are here (%d)' % len(S))
    print('A. every ready outfit, every save, both characters (each save in a process of its own)', flush=True)
    total = collections.Counter()
    with ProcessPoolExecutor(max_workers=min(6, os.cpu_count() or 2)) as pool:
        for name, (bad, count) in zip(S, pool.map(part_a, [os.path.join(DATA, k) for k in S])):
            total.update(count)
            check(not bad and count['written'], 'A %s: %d written and read back, %d blocked and refused' % (name, count['written'], sum(v for k, v in count.items() if k.startswith('blocked'))),
                  (len(bad), bad[:4]))
    print('   in all:', dict(total), flush=True)
    check(total['written'] > 3000 and all(total['blocked ' + k] for k in ('sg_refused', 'story_pieces')) and total['characters by a replace'] >= 2,
          'A in all: both reasons seen, most outfits written, full lists by a replace')
    check(total['blocked with every bad piece'] > 0, 'A in all: a blocked outfit the check does not take lists every piece it has a problem with, by its reason (%d)'
          % total['blocked with every bad piece'])
    check(total['blocked for the item cap'] > 0, 'A in all: the outfits Save Garage refuses for its item cap are blocked too (%d)'
          % total['blocked for the item cap'])
    check(total['clothes given outside our list'] > 0, 'A in all: Save Garage\'s pieces our list lacks were given with their outfits (%d of %d clothes)'
          % (total['clothes given outside our list'], total['clothes given']))
    part_b(S)
    part_c(S)
    part_d(S)
    part_e(S)
    part_f()
    print('%d passed, %d failed (%.0f s)' % (len(PASSED), len(FAILED), time.time() - t0))
    sys.exit(1 if FAILED else 0)
