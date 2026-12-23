# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
# Astra XO by JazzBuzz, GPL-3.0
"""FIX IT FOR ME (engine/autofix.py, app._fix_on, 'autoFix'): each refusal of Prepare carries the change of the picks that makes it pass.

On about 20 saves (testdata learn and vehicles, copies of real saves of this PC named in scratchpad/why/states.json), read only, in
memory; the app's own Prepare and check on a temp folder (test_stay_on.App: no PS5, no network, nothing of the user's). For each kind of
fix: the refusal is provoked, its 'fix' is there and right, the fix is put into the picks the way the page does it (put), Prepare
runs again, passes, and the save reads back as asked; the check before Prepare (prepare_check) says the same as Prepare.
  npcwear   two pieces for one place (drop), the other character's piece (other), a way of wearing nobody offers (state), a piece
            nobody offers (drop), more items than the save may hold (fewer: the numbers)
  dress     clothes over the own look (wearnow), an NPC piece as clothes over a look (npc)
  unpin     FIX B: a saved outfit worn now taken out of the game's list (outfit_worn -> unpin -> 'autoFix' {'unpin'}): passes, both
            pointers on the worn record, only those two values changed; the Outfit editor on it (slot_worn); a worn record that is
            not the saved outfit's: autofix_refused unpin_differs, nothing written
  two       FIX C: a look and a saved outfit worn, one character, one Prepare (playas_with_outfits -> two 'outfits'): both read back;
            saved outfits worn while another look is on (playas_look_on -> two 'look', own)
  place     saved outfits when every place is taken (no_outfit_slot -> place, drop)
  own       Jason as Niko Bellic, and a hairstyle (barber_no_hair -> own): the own look back and the hair in one Prepare
  named     2026-12-23 (REVIEW-1, -2): refusals that named nobody and had no fix: a part of another character on Niko Bellic (parts
            whole_look -> own: the own look back, the part on), a part and the Hair editor for the same thing (parts_barber -> drop
            of that part: the hairstyle goes on), a tattoo and a hair row over the items rule (item_limit -> fewer: the newest pick out,
            then it passes); each with who and why as the page gets them
  lost      2026-12-23 (REVIEW-8): clothes worn over NPC A that can't go on again with NPC B are named in the check's answer and on the slot
            ('notAgain': who, piece, name, why), not only in Show details; none lost: no such list (a hair row over the rule: the same code, not provoked here)
  value     a number out of range (value), a look picked on another save (download)
  bugs      a refusal with a 'why' and no piece (npcdress off), a reader that can't read the save (never 'internal'), whose and which
            part a list refusal is
  ways      NOTES-NOW C5: a look's piece that goes on in another way of wearing than the look has it is named (prepare_check 'ways')
Run: python -B engine/test_autofix.py [part ...]        (about a minute, 4 processes)"""
import collections
import copy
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
import money as M                 # noqa: E402
import npcwear as NW              # noqa: E402
import test_stay_on as TS         # noqa: E402

T0 = time.time()
WHO, BASE, BOTTOMS = NW.WHO, NW.BASE, TS.BOTTOMS
STATES = Path(os.environ.get('TEMP', '')) / 'claude' / 's' / '858293737419' / 'scratchpad' / 'why' / 'states.json'
REAL = ('20261215-213359\\dec\\sdimg_SAVEDATASARC0001', '20261220-115408-my\\dec\\sdimg_SAVEDATASARC0005',
        '20261213-164539\\mod\\sdimg_SAVEDATASARC0001', '20261206-152208\\dec\\sdimg_SAVEDATASARC0001',
        '20261216-211551\\dec\\sdimg_SAVEDATASARC0004', '20261207-191307\\dec\\sdimg_SAVEDATASARC0006')


def real(i):
    """A copy of a real save of this PC (read only), or None."""
    for p in (STATES, Path.home() / 'AppData' / 'Local' / 'Temp' / 'claude' / 's' / '858293737419' / 'scratchpad' / 'why' / 'states.json'):
        if p.is_file():
            by = json.loads(p.read_text(encoding='utf-8'))['by']
            f = next((Path(x) for v in by.values() for x in v if REAL[i] in x and Path(x).is_file()), None)
            return f.read_bytes() if f else None
    return None


def veh(n):
    return next(p for p in (r / 'vehicles' / ('save%02d.dat' % n) for r in TS.ROOTS) if p.is_file()).read_bytes()


def said(app, e):
    return dict(app._fail_more(e), error=e.code)


def row(b, A, kind, nth):
    return next((x for x in M.scan(b, A.app.money_policy())['items'] if x.get('kind') == kind and x['inv'] == nth), None)


def own_change(b, nth):
    r = next(x for x in M.npc_look_items(b) if x['inv'] == nth)
    return {'src': 'characters', 'inv': nth, 'idx': 0, 'value': 0, 'newValue': 1, 'now': r['now'], 'look': 'own', 'clothes': True}


def put(body, fix, b):
    """The fix put into the picks, the way the page's "Fix it for me" does it (ui/fixit.js)."""
    body, f = copy.deepcopy(body), fix
    do, who = f['do'], f.get('who')
    n = WHO.index(who) if who in WHO else None
    if do in ('drop', 'state', 'other', 'npc'):
        o = 1 - n if do == 'other' else n
        part = f.get('part')
        if part == 'npcwear':
            for w in body.get('npcWear') or []:
                if w.get('kit') == f['piece'] and w.get('inv') == o:
                    if do == 'drop':
                        body['npcWear'].remove(w)
                    elif do == 'state':
                        w['state'] = f['state']
                    elif do == 'other':
                        w.update(inv=n, state=f['state'])
                    break
        for key in ('npcDress', 'wearNow'):
            for w in body.get(key) or []:
                for k in ('add', 'kits', 'on'):
                    for x in list(w.get(k) or []):
                        if x[0] == f['piece']:
                            if do == 'state':
                                x[1] = f['state']
                            else:
                                w[k].remove(x)
        if do == 'npc':
            body.setdefault('npcWear', []).append({'inv': n, 'kit': f['piece'], 'state': f['state']})
        if do == 'other' and part == 'wearnow':
            body.setdefault('wearNow', []).append({'inv': n, 'on': [[f['piece'], f['state']]]})
        body['npcDress'] = [w for w in body.get('npcDress') or [] if w.get('add') or w.get('kits') or w.get('preset') is not None]
        body['wearNow'] = [w for w in body.get('wearNow') or [] if w.get('on') or w.get('off')]
    elif do == 'wearnow':
        body['npcDress'] = [w for w in body.get('npcDress') or [] if w.get('inv') != n]
        body.setdefault('wearNow', []).append({'inv': n, 'on': f['on']})
    elif do == 'free':
        body.setdefault('npcWear', []).insert(0, {'inv': n, 'free': f['free'][0]['kit']})
    elif do == 'unpin':
        body.setdefault('autoFix', {}).setdefault('unpin', []).append(who)
    elif do == 'two':
        body.setdefault('autoFix', {}).setdefault('two', {})[who] = f['first']
        if f.get('own'):
            body['changes'].insert(0, own_change(b, n))
    elif do == 'own':
        body['changes'].insert(0, own_change(b, n))
    elif do == 'fewer' and f.get('part') == 'tattoos':     # (the page: the newest tattoo picks of that character out)
        mine = [x for x in body['tattoos'].get('add') or [] if x.get('owner') == who]
        body['tattoos']['add'] = [x for x in body['tattoos']['add'] if x is not mine[-1]]
    elif do == 'fewer' and f.get('part') == 'npcwear':     # (the page: the newest NPC piece of that character out)
        mine = [w for w in body['npcWear'] if w.get('inv') == n]
        body['npcWear'] = [w for w in body['npcWear'] if w is not mine[-1]]
    elif do == 'fewer' and f.get('part') == 'hair':        # (the page: the newest Hair editor pick of that character out)
        k = list(body['barber'][who])[-1]
        body['barber'][who].pop(k)
    elif do == 'place' and 'drop' in f:
        c = next(c for c in body['changes'] if c.get('src') == 'preset' and c.get('inv') == n)
        c['drop'] = [f['drop'][0]['slot']]
        c['newValue'] -= 1                           # (the page's rule: newValue = value + picks - drops)
    elif do == 'place' and 'replace' in f:
        x = body['outfitEditor'][who]['slots'].pop(f['from'])
        body['outfitEditor'][who]['slots'][f['replace'][0]['slot']] = x
    elif do == 'value':
        c = next(c for c in body['changes'] if c.get('src', 'inv') == f['row']['src'] and c.get('inv') == f['row']['inv'] and c.get('idx') == f['row']['idx'])
        c['newValue'] = f['to']
    if do == 'drop' and f.get('part') == 'parts':          # (the page: only that part out, LookParts.set(n, id, false))
        c = body['parts'][who]
        c['on'] = [x for x in c.get('on') or [] if x.get('id') != f['piece']]
        body['parts'] = {w: c for w, c in body['parts'].items() if c.get('on') or c.get('off')}
    if isinstance(body.get('barber'), dict):
        body['barber'] = {w: c for w, c in body['barber'].items() if c}
    if isinstance(body.get('tattoos'), dict) and not any(body['tattoos'].values()):
        body['tattoos'] = None
    return {k: v for k, v in body.items() if v not in ([], None, {})} | {'changes': body.get('changes') or []}


class Run:
    def __init__(self):
        self.A, self.tell = TS.App(), TS.Tell()

    def refused(self, b, body, tag, want_fix, **want):
        """The check and Prepare both refuse body with the same names and a fix with do == want_fix (and the fields of want)."""
        A, tell = self.A, self.tell
        x, (y, _) = A.check(b, body), A.prepare(b, body)
        if not tell(isinstance(x, Exception) and isinstance(y, Exception), '%s: refused' % tag,
                    (getattr(x, 'args', x), getattr(y, 'args', 'prepared'))):
            return None
        sx, sy = said(A.app, x), said(A.app, y)
        tell(sx == sy, '%s: the check and Prepare say the same' % tag, (sx, sy))
        fix = sx.get('fix')
        tell(isinstance(fix, dict) and fix.get('do') == want_fix and all(fix.get(k) == v for k, v in want.items()),
             '%s: the fix is %s %s' % (tag, want_fix, want or ''), sx)
        return fix if isinstance(fix, dict) and fix.get('do') == want_fix else None

    def passes(self, b, body, tag):
        """(the new bytes or None): the check and Prepare both pass."""
        A, tell = self.A, self.tell
        x, (y, _) = A.check(b, body), A.prepare(b, body)
        ok = isinstance(x, dict) and x.get('ok') is True and isinstance(y, bytes)
        tell(ok, '%s: with the fix, the check and Prepare pass' % tag,
             (said(A.app, x) if isinstance(x, Exception) else x, said(A.app, y) if isinstance(y, Exception) else 'prepared', body))
        return y if ok else None


# ------------------------------------------------------------------------------------------------- npcwear
def npcwear_job(job):
    src, nth, seed = job
    R, rnd = Run(), random.Random(seed)
    b, tell = load(src), R.tell
    slots = TS.by_slot(nth)
    a, z = rnd.sample(slots[BOTTOMS], 2)
    tops = rnd.choice(slots[TS.TOPS])
    plain = {'inv': nth, 'state': BASE}
    tag = 'npcwear %s %s' % (tag_of(src), WHO[nth])
    # two for one place: the later one goes
    body = {'changes': [], 'npcWear': [dict(plain, kit=a), dict(plain, kit=tops), dict(plain, kit=z)]}
    f = R.refused(b, body, tag + ' two at one place', 'drop', piece=z, who=WHO[nth], part='npcwear')
    out = R.passes(b, put(body, f, b), tag + ' two at one place') if f else None
    if out:
        tell({a, tops} <= TS.on(out, nth) and z not in TS.on(out, nth), tag + ' two at one place: the others on, that one not', TS.on(out, nth))
    # the other character's piece: on the other one
    strange = rnd.choice(TS.by_slot(1 - nth)[BOTTOMS])
    body = {'changes': [], 'npcWear': [dict(plain, kit=tops), dict(plain, kit=strange)]}
    can = next(x for x in NW.read(b, legs=False) if x['inv'] == 1 - nth)
    can = not can['problem'] and not can['why']      # the other character can take NPC clothes now: there, else left out
    f = R.refused(b, body, tag + " the other's piece", 'other' if can else 'drop', piece=strange, who=WHO[1 - nth] if can else WHO[nth])
    out = R.passes(b, put(body, f, b), tag + " the other's piece") if f else None
    if out:
        tell(tops in TS.on(out, nth) and (strange in TS.on(out, 1 - nth)) == can, tag + " the other's piece: on the other character (%s)" % can, (TS.on(out, 1 - nth)))
    # a way nobody offers
    body = {'changes': [], 'npcWear': [dict(plain, kit=a, state='12345678')]}
    f = R.refused(b, body, tag + ' a way nobody offers', 'state', piece=a)
    out = R.passes(b, put(body, f, b), tag + ' a way nobody offers') if f else None
    if out:
        got = {x['kit']: x['state'] for x in next(y for y in NW.read(out, legs=False) if y['inv'] == nth)['on']}
        tell(got.get(a) == f['state'] and f['state'] in NW.PIECES[a]['states'], tag + ' a way nobody offers: on in that way', got.get(a))
    # a piece nobody offers
    body = {'changes': [], 'npcWear': [dict(plain, kit=tops), dict(plain, kit='deadbeef')]}
    f = R.refused(b, body, tag + ' a piece nobody offers', 'drop', piece='deadbeef')
    out = R.passes(b, put(body, f, b), tag + ' a piece nobody offers') if f else None
    if out:
        tell(tops in TS.on(out, nth), tag + ' a piece nobody offers: the other piece on')
    # more items than the save may hold: the numbers
    A = R.A
    import autofix as AF
    now = AF._items_now(b, nth)
    keep = A.app.money_policy
    A.app.money_policy = lambda pol=None, _k=keep: dict(_k(pol), items_max_new=now)
    try:
        body = {'changes': [], 'npcWear': [dict(plain, kit=a)]}
        x = A.check(b, body)
        s = said(A.app, x) if isinstance(x, Exception) else {}
        if s.get('why') == 'items_limit':
            tell(s.get('fix') == {'do': 'fewer', 'part': 'npcwear', 'who': WHO[nth], 'now': now, 'most': now, 'add': 1},
                 tag + ' too many items: fewer, with the numbers', s)
        else:
            tell(isinstance(x, dict), tag + ' too many items: (the piece was in the wardrobe already: no new item)', s)
    finally:
        A.app.money_policy = keep
    return tell.n, tell.bad, {}


# ------------------------------------------------------------------------------------------------- dress
def dress_job(job):
    src, nth, seed = job
    R, rnd = Run(), random.Random(seed)
    b, tell, A = load(src), R.tell, R.A
    tag = 'dress %s %s' % (tag_of(src), WHO[nth])
    kit = rnd.choice(TS.by_slot(nth)[BOTTOMS])
    if next(x for x in M.npc_look_items(b) if x['inv'] == nth)['now'] == 'own':
        body = {'changes': [], 'npcDress': [{'inv': nth, 'add': [[kit, BASE]]}]}
        f = R.refused(b, body, tag + ' clothes over the own look', 'wearnow', who=WHO[nth], on=[[kit, BASE]])
        out = R.passes(b, put(body, f, b), tag + ' clothes over the own look') if f else None
        if out:
            tell(kit in TS.on(out, nth), tag + ' clothes over the own look: on, through Wear it now')
    look = TS.some_looks(nth, rnd, 1)[0]
    body = {'changes': [A.look(b, nth, look)], 'npcDress': [{'inv': nth, 'add': [[kit, BASE]]}]}
    x = A.check(b, body)
    s = said(A.app, x) if isinstance(x, Exception) else {}
    if s.get('why') == 'npc_only':
        f = R.refused(b, body, tag + ' an NPC piece as clothes over ' + look, 'npc', piece=kit, who=WHO[nth])
        out = R.passes(b, put(body, f, b), tag + ' an NPC piece as clothes over ' + look) if f else None
        if out:
            tell(kit in TS.on(out, nth), tag + ' an NPC piece over a look: on as NPC clothes')
    else:
        tell(bool(s.get('fix')) or isinstance(x, dict), tag + ' an NPC piece over %s: refused with a fix (%s), or passes' % (look, s.get('why')), s)
    return tell.n, tell.bad, {}


# ------------------------------------------------------------------------------------------------- unpin (FIX B)
def unpin_job(job):
    src, nth = job
    R = Run()
    b, tell, A = load(src), R.tell, R.A
    import autofix as AF
    tag = 'unpin %s %s' % (tag_of(src), WHO[nth])
    me = next(x for x in NW.read(b, legs=False) if x['inv'] == nth)
    if me['why'] == 'saved_differs':                 # the worn record is not the saved outfit: refused, nothing written
        try:
            AF.unpin(b, [WHO[nth]])
            tell(False, tag + ': a worn record unlike the saved outfit: refused')
        except AF.AutoFixError as e:
            tell(e.code == 'unpin_differs', tag + ': a worn record unlike the saved outfit: unpin_differs', e.code)
        y, _ = A.prepare(b, {'changes': [], 'autoFix': {'unpin': [WHO[nth]]}, 'npcWear': [{'inv': nth, 'kit': TS.by_slot(nth)[BOTTOMS][0], 'state': BASE}]})
        tell(isinstance(y, Exception) and y.code == 'autofix_refused' and said(A.app, y).get('why') == 'unpin_differs' and not A.made,
             tag + ': and through Prepare: autofix_refused, unpin_differs, nothing made', getattr(y, 'args', y))
        return tell.n, tell.bad, {}
    slot = me['saved']
    if not tell(bool(slot), tag + ': wears a saved outfit (the save chosen for it)', me):
        return tell.n, tell.bad, {}
    out, done = AF.unpin(b, [WHO[nth]])
    tell(done == [{'who': WHO[nth], 'slot': slot}], tag + ': unpin names it', done)
    me2 = next(x for x in NW.read(out, legs=False) if x['inv'] == nth)
    other = [next(x for x in NW.read(z, legs=False) if x['inv'] == 1 - nth) for z in (b, out)]
    tell(me2['worn'] and me2['saved'] is None and sorted(x['kit'] for x in me2['on']) == sorted(x['kit'] for x in me['on']) and other[0] == other[1],
         tag + ': both pointers on the worn record, the same clothes, the other character as it was')
    tell(len(out) == len(b) and sum(1 for p, q in zip(b, out) if p != q) <= 16, tag + ': only the two pointer values changed', sum(1 for p, q in zip(b, out) if p != q))
    tell(AF.unpin(out, [WHO[nth]]) == (out, []), tag + ': the same again changes nothing')
    # the game's list: the place of the outfit worn emptied -> outfit_worn -> unpin
    r = row(b, A, 'named', nth)
    body = {'changes': [{'src': 'named', 'inv': nth, 'idx': r['idx'], 'value': r['value'], 'newValue': r['value'] - 1, 'pick': [], 'clear': [slot], 'place': []}]}
    f = R.refused(b, body, tag + ' its place emptied', 'unpin', who=WHO[nth], slot=slot)
    new = R.passes(b, put(body, f, b), tag + ' its place emptied') if f else None
    if new:
        from sgx import outfiteditor as OE
        c = next(x for x in OE.read(new)['characters'] if x['key'] == WHO[nth])
        tell(c['current']['slot'] == NW.WORN and next(x for x in c['slots'] if x['slot'] == slot)['pieces'] == 0,
             tag + ' its place emptied: it is, and the clothes worn stay in the worn record', c['current'])
    # the Outfit editor on the outfit worn: slot_worn -> unpin
    from sgx import outfiteditor as OE
    c = next(x for x in OE.read(b)['characters'] if x['key'] == WHO[nth])
    s = next(x for x in c['slots'] if x['slot'] == slot)
    tgt = {'kits': [[k['id'], k['state']] for k in s['kits']][:-1], 'label': s['label'], 'flag': s['flag']}
    body = {'changes': [], 'outfitEditor': {WHO[nth]: {'slots': {slot: tgt}}}}
    x = A.check(b, body)
    sx = said(A.app, x) if isinstance(x, Exception) else {}
    if sx.get('why') == 'slot_worn':
        f = R.refused(b, body, tag + ' the Outfit editor on it', 'unpin', who=WHO[nth], slot=slot)
        R.passes(b, put(body, f, b), tag + ' the Outfit editor on it') if f else None
    else:
        tell(isinstance(x, dict) or sx.get('fix') is not None or sx.get('why') in ('look_garment', 'not_shown'),
             tag + ' the Outfit editor on it: passes, or another refusal (%s)' % sx.get('why'), sx)
    return tell.n, tell.bad, {}


# ------------------------------------------------------------------------------------------------- two (FIX C)
def first_preset(R, b, nth, rnd):
    A = R.A
    import neon_outfits as NO
    r = row(b, A, 'presets', nth)
    if not r or r['max'] <= r['value']:
        return None, None
    offer = [p['i'] for p in NO.preset_offer(nth) if p['i'] not in NO.BODY_SETS]
    rnd.shuffle(offer)
    mk = lambda ids, **kw: dict({'src': 'preset', 'inv': nth, 'idx': r['idx'], 'value': r['value'], 'newValue': r['value'] + len(ids), 'pick': ids}, **kw)   # noqa: E731
    for i in offer[:8]:
        if isinstance(A.check(b, {'changes': [mk([i], wear=i)]}), dict):
            return i, mk
    return None, None


def two_job(job):
    src, nth, seed = job
    R, rnd = Run(), random.Random(seed)
    b, tell, A = load(src), R.tell, R.A
    tag = 'two %s %s' % (tag_of(src), WHO[nth])
    import neon_outfits as NO
    now = next(x for x in M.npc_look_items(b) if x['inv'] == nth)['now']
    base = b
    if now != 'own':                                 # the control: the outfit goes on alone on the own look
        base, _ = A.prepare(b, {'changes': [own_change(b, nth)]})
        if not tell(isinstance(base, bytes), tag + ': the own look back alone (the control)', getattr(base, 'args', base)):
            return tell.n, tell.bad, {}
    i, mk = first_preset(R, base, nth, rnd)
    mk = mk and (lambda ids, _m=mk, **kw: dict(_m(ids, **kw), value=row(b, A, 'presets', nth)['value'], newValue=row(b, A, 'presets', nth)['value'] + len(ids)))
    if not tell(i is not None, tag + ': a saved outfit that goes on alone (the control)'):
        return tell.n, tell.bad, {}
    kits = next(p['kits'] for p in NO.catalog()['presets'] if p['i'] == i)
    if now == 'own':
        look = TS.some_looks(nth, rnd, 1)[0]
        body = {'changes': [A.look(b, nth, look, True), mk([i], wear=i)]}
        f = R.refused(b, body, tag + ' %s and a saved outfit worn' % look, 'two', who=WHO[nth], first='outfits')
        out = R.passes(b, put(body, f, b), tag + ' %s and a saved outfit worn' % look) if f else None
        if out:
            got = next(x for x in M.npc_look_items(out) if x['inv'] == nth)['now']
            ents, secs, *_ = M._load(out)
            e = NO._outfit_entries(secs[M._sec(ents, NO.SEC_LOOKS)])[nth]
            tell(got == look and any(x['kits'] == kits for x in e['slots'] if '%08x' % x['key'] != NW.WORN),
                 tag + ' %s and a saved outfit worn: the look on, the outfit in its place' % look, got)
            tell(row(out, A, 'presets', nth)['value'] == row(b, A, 'presets', nth)['value'] + 1, tag + ': one saved outfit more')
            # (code review 2026-12-23) the other character named too, with nothing of theirs in this Prepare (a pick taken out since): the same save
            both = put(body, f, b)
            both['autoFix'] = dict(both['autoFix'], two=dict(both['autoFix']['two'], **{WHO[1 - nth]: 'outfits'}))
            o2, _ = A.prepare(b, both)
            tell(isinstance(o2, bytes) and o2 == out, tag + ': the other character named too, without a change of theirs: the same save', getattr(o2, 'args', None) or 'another save')
    else:                                            # a look on in the save: the outfit worn needs the own look first
        body = {'changes': [mk([i], wear=i)]}
        f = R.refused(b, body, tag + ' a saved outfit worn over ' + now, 'two', who=WHO[nth], first='look', own=True)
        out = R.passes(b, put(body, f, b), tag + ' a saved outfit worn over ' + now) if f else None
        if out:
            got = next(x for x in M.npc_look_items(out) if x['inv'] == nth)['now']
            from sgx import outfiteditor as OE
            c = next(x for x in OE.read(out)['characters'] if x['key'] == WHO[nth])
            ents, secs, *_ = M._load(out)
            e = NO._outfit_entries(secs[M._sec(ents, NO.SEC_LOOKS)])[nth]
            at = [x['key'] for x in e['slots'] if x['kits'] == kits and '%08x' % x['key'] in NW.SAVED | set('%08x' % k for k in NO.PRESET_SLOTS)]
            tell(got == 'own' and at and c['current']['slot'] == c['current']['preferred'] == '%08x' % at[0],
                 tag + ' a saved outfit worn over %s: the own look, and the outfit worn' % now, (got, c['current']['slot'], ['%08x' % k for k in at]))
    return tell.n, tell.bad, {}


# ------------------------------------------------------------------------------------------------- place
def place_job(job):
    src, nth, seed = job
    R, rnd = Run(), random.Random(seed)
    b, tell, A = load(src), R.tell, R.A
    tag = 'place %s %s' % (tag_of(src), WHO[nth])
    import neon_outfits as NO
    r = row(b, A, 'presets', nth)
    offer = [p['i'] for p in NO.preset_offer(nth) if p['i'] not in NO.BODY_SETS]
    rnd.shuffle(offer)
    full, n = b, r['max'] - r['value']               # every safe place taken, in memory
    mk = lambda c, ids, **kw: dict({'src': 'preset', 'inv': nth, 'idx': r['idx'], 'value': row(c, A, 'presets', nth)['value'],   # noqa: E731
                                    'newValue': row(c, A, 'presets', nth)['value'] + len(ids), 'pick': ids}, **kw)
    used = []
    for i in offer:
        if n <= 0:
            break
        y, _ = A.prepare(full, {'changes': [mk(full, [i])]})
        if isinstance(y, bytes):
            full, n, used = y, n - 1, used + [i]
    if not tell(n == 0, tag + ': a save with every place taken (made in memory)', n):
        return tell.n, tell.bad, {}
    nxt = next(i for i in offer if i not in used)
    body = {'changes': [mk(full, [nxt])]}
    f = R.refused(full, body, tag + ' one more saved outfit', 'place', who=WHO[nth])
    if f:
        tell(f['drop'] and all(x['preset'] in used or x['preset'] is not None for x in f['drop']), tag + ': it names outfits that may go', f['drop'])
        out = R.passes(full, put(body, f, full), tag + ' one more saved outfit')
        if out:
            ents, secs, *_ = M._load(out)
            e = NO._outfit_entries(secs[M._sec(ents, NO.SEC_LOOKS)])[nth]
            kits = next(p['kits'] for p in NO.catalog()['presets'] if p['i'] == nxt)
            tell(next(x for x in e['slots'] if '%08x' % x['key'] == f['drop'][0]['slot'])['kits'] == kits, tag + ': the new one in the place let go')
    # the Outfit editor: the game lists 10 saved outfits, the 11th is refused (list_full) -> place: it takes the place of one of them
    from sgx import outfiteditor as OE
    app, who = A.app, WHO[nth]
    c = next(x for x in OE.read(b)['characters'] if x['key'] == who)
    src_ = next((x for x in c['slots'] if x['kits'] and x['listed'] and x['slot'] not in (c['current']['slot'], c['current']['preferred'])), None)
    label = src_['label'] if src_ else next((x['hash'] for x in c['labels'] if x['name']), None)      # (none saved: what is worn, named)
    if not tell(label is not None, tag + ': an outfit to copy'):
        return tell.n, tell.bad, {}
    tgt = {'kits': [[k['id'], k['state']] for k in (src_ or c['current'])['kits']], 'label': label, 'flag': src_['flag'] if src_ else 0}
    if not app._oe_places(b)[nth][app.neon_outfits.HIDDEN_SLOT]:
        return tell.n, tell.bad, {}                  # (the hidden place counts: with it empty, 10 listed places hold 10 at most)
    full = b
    for k in [x for x in app.neon_outfits.LABEL_ORDER if x != app.neon_outfits.HIDDEN_SLOT]:
        if sum(app._oe_places(full)[nth].values()) >= app.neon_outfits.LIST_LIMIT:
            break
        if not app._oe_places(full)[nth][k]:
            full = app._oe_write(full, {who: {'slots': {'%08x' % k: tgt}}})[0]
    empty = [k for k, v in app._oe_places(full)[nth].items() if not v and k != app.neon_outfits.HIDDEN_SLOT]
    if not tell(sum(app._oe_places(full)[nth].values()) == app.neon_outfits.LIST_LIMIT and empty, tag + ': 10 outfits listed, a place left (made in memory)'):
        return tell.n, tell.bad, {}
    body = {'changes': [], 'outfitEditor': {who: {'slots': {'%08x' % empty[0]: tgt}}}}
    f = R.refused(full, body, tag + ' an 11th outfit', 'place', who=who, **{'from': '%08x' % empty[0]})
    if f:
        cur = next(x for x in OE.read(full)['characters'] if x['key'] == who)['current']
        tell(f['replace'] and all(x['slot'] not in (cur['slot'], cur['preferred']) and x['kits'] for x in f['replace']), tag + ': it names outfits, never the one worn', f['replace'])
        f = dict(f, replace=[x for x in f['replace'] if sorted(k[0] for k in x['kits']) != sorted(k[0] for k in tgt['kits'])])   # (the user's pick:
        to = f['replace'][0]['slot']                                                     # one that is not the very same outfit)
        out = R.passes(full, put(body, f, full), tag + ' an 11th outfit')
        if out:
            got = next(x for x in OE.read(out)['characters'] if x['key'] == who)
            tell(sorted(k['id'] for k in next(x for x in got['slots'] if x['slot'] == to)['kits']) == sorted(k[0] for k in tgt['kits'])
                 and sum(app._oe_places(out)[nth].values()) == app.neon_outfits.LIST_LIMIT, tag + ': the new outfit in that place, still 10', to)
    return tell.n, tell.bad, {}


# ------------------------------------------------------------------------------------------------- own
def own_job(job):
    src, = job
    R = Run()
    b, tell, A = load(src), R.tell, R.A
    tag = 'own %s' % tag_of(src)
    y, _ = A.prepare(b, {'changes': [A.look(b, 1, 'hitman', True)]})
    if not tell(isinstance(y, bytes), tag + ': Jason as Niko Bellic (the start)', getattr(y, 'args', y)):
        return tell.n, tell.bad, {}
    body = {'changes': [], 'barber': {'jason': {'style': 'c3b55dbd'}}}
    f = R.refused(y, body, tag + ' a hairstyle over Niko', 'own', who='jason')
    out = R.passes(y, put(body, f, y), tag + ' a hairstyle over Niko') if f else None
    if out:
        tell(next(x for x in M.npc_look_items(out) if x['inv'] == 1)['now'] == 'own', tag + ': the own look is back, with the hairstyle')
    return tell.n, tell.bad, {}


def named_job(job):
    """2026-12-23 (REVIEW-1, -2): each of these refusals names whose it is and why, and its fix makes the next Prepare pass."""
    src, = job
    R = Run()
    b, tell, A = load(src), R.tell, R.A
    tag = 'named %s' % tag_of(src)
    import look_parts as LP
    hair = [e for e in LP.offer()['jason'] if e['kind'] == 'hair']
    # a part of another character on Niko Bellic, a whole character: the own look back first, in the same Prepare
    y, _ = A.prepare(b, {'changes': [A.look(b, 1, 'hitman', True)]})
    if tell(isinstance(y, bytes), tag + ': Jason as Niko Bellic (the start)', getattr(y, 'args', y)):
        body = {'changes': [], 'parts': {'jason': {'on': [{'id': hair[0]['id'], 'colour': 'its'}]}}}
        f = R.refused(y, body, tag + ' a part on Niko Bellic', 'own', who='jason')
        x = A.check(y, body)
        tell(isinstance(x, Exception) and said(A.app, x).get('why') == 'whole_look' and said(A.app, x).get('who') == 'jason', tag + ' a part on Niko: why and who', said(A.app, x) if isinstance(x, Exception) else x)
        out = R.passes(y, put(body, f, y), tag + ' a part on Niko') if f else None
        if out:
            tell(LP.looks(out)['jason'] in (None, 'own', 'mixed') and hair[0]['id'] in {q['id'] for q in LP.read_text(LP._texts(out)[1], 'jason')},   # (mixed: the own look with a part)
                 tag + ': the own look is back, with the part', LP.looks(out))
    # the Hair editor and a hair part for the same character: only the part leaves the picks
    import barber_shop
    BB, _ = A.app._barber_mod()
    styles = [o['id'] for o in barber_shop.read(BB, b)['offer']['jason'].get('style') or []]
    style = next((st for st in styles[:6] if isinstance(A.prepare(b, {'changes': [], 'barber': {'jason': {'style': st}}})[0], bytes)), None)   # one that changes the save
    tell(style is not None, tag + ': a hairstyle that goes on alone')
    body = {'changes': [], 'barber': {'jason': {'style': style}}, 'parts': {'jason': {'on': [{'id': hair[1]['id'], 'colour': 'its'}]}}}
    f = R.refused(b, body, tag + ' a hair part and a hairstyle', 'drop', who='jason', part='parts', piece=hair[1]['id'])
    out = R.passes(b, put(body, f, b), tag + ' a hair part and a hairstyle') if f else None
    if out:
        tell(hair[1]['id'] not in {q['id'] for q in LP.read_text(LP._texts(out)[1], 'jason')}, tag + ': the part is not on, the hairstyle went in')
    # over the items rule: a tattoo, a hair row (a policy with the most at what the character holds now)
    import autofix as AF
    TT, _ = A.app._tattoo_mod()
    r, keep = TT.read(b), A.app.policy_now
    for nth, who in enumerate(WHO):
        now = AF._items_now(b, nth)
        A.app.policy_now = lambda test=None, _k=keep, _n=now: dict(_k(test), items={'rule': 'refuse', 'max': _n + 1})
        try:
            have = r['characters'][who]['have']
            new = [o['id'] for o in r['offer'] if o.get('who') in (who, None, 'both') and o['id'] not in have][:2]
            if not tell(len(new) == 2, tag + ' %s: two tattoos to buy' % who, len(new)):
                continue
            body = {'changes': [], 'tattoos': {'add': [{'owner': who, 'item': i} for i in new]}}
            x = A.check(b, body)
            s_ = said(A.app, x) if isinstance(x, Exception) else {}
            if not tell(s_.get('error') == 'tattoo_refused' and s_.get('why') == 'item_limit' and s_.get('who') == who and (s_.get('fix') or {}).get('do') == 'fewer'
                        and s_['fix'].get('part') == 'tattoos', tag + ' %s: two tattoos over the items rule (one fits): why, who and fewer' % who, s_ or x):
                continue
            out = R.passes(b, put(body, s_['fix'], b), tag + ' %s: two tattoos over the items rule' % who)
            if out:
                w = TT.read(out)['characters'][who]['have']
                tell(w.get(new[0], {}).get('worn') and new[1] not in w, tag + ' %s: the first tattoo is on, the newest left the picks' % who)
        finally:
            A.app.policy_now = keep
    return tell.n, tell.bad, {}


def lost_job(job):
    """2026-12-23 (REVIEW-8): the pieces stay_on wants on again over the next swap; when _wear_again leaves them out, the check and
    Prepare say which, whose and why (here _wear_again is made to leave every one out; the real one leaves out what the game refuses)."""
    src, nth, seed = job
    R, rnd = Run(), random.Random(seed)
    tell, A = R.tell, R.A
    SO = TS.SO
    a, b_ = TS.some_looks(nth, rnd, 2)
    tag = 'lost %s %s %s -> %s' % (tag_of(src), WHO[nth], a, b_)
    slots, theirs = TS.by_slot(nth), SO._clothes(nth, a) | SO._clothes(nth, b_)
    kits = [next(k for k in rnd.sample(slots[s], len(slots[s])) if k not in theirs) for s in (BOTTOMS, TS.NECK, TS.HATS)]
    b0 = load(src)
    one, _ = A.prepare(b0, {'changes': [A.look(b0, nth, a)], 'npcWear': [{'inv': nth, 'kit': k, 'state': BASE} for k in kits]})
    if not tell(isinstance(one, bytes), tag + ': the start', getattr(one, 'args', one)):
        return tell.n, tell.bad, {}
    played = TS.game_saves(one, nth)
    body = {'changes': [A.look(played, nth, b_)]}
    x = A.check(played, body)
    tell(isinstance(x, dict) and x.get('ok') is True and 'notAgain' not in x, tag + ': nothing lost: no list', x)
    real = A.app._wear_again
    A.app._wear_again = lambda data, want, items_max: (data, {}, {}, [('piece %s' % k, 'slot_twice', w['inv'], k) for w in want for k, _ in w['on']])
    try:
        x, (y, _) = A.check(played, body), A.prepare(played, body)
        got = {(z['who'], z['piece'], z['why']) for z in (x.get('notAgain') or [])} if isinstance(x, dict) else set()
        tell(isinstance(x, dict) and x.get('ok') is True and {(WHO[nth], k, 'slot_twice') for k in kits} <= got and all(z.get('name') for z in x['notAgain']),
             tag + ': the check names each piece that does not go on again, whose and why', x)
        tell(isinstance(y, bytes) and {(z['who'], z['piece']) for z in A.slot.get('notAgain') or []} >= {(WHO[nth], k) for k in kits},
             tag + ': and Prepare puts them on the slot for the Upload step', A.slot.get('notAgain'))
    finally:
        A.app._wear_again = real
    y, _ = A.prepare(played, body)
    tell(isinstance(y, bytes) and 'notAgain' not in A.slot, tag + ': the next Prepare without such pieces has no list', A.slot.get('notAgain'))
    return tell.n, tell.bad, {}


def big_job(job):
    """2026-12-23 round 4 (REVIEW-9): a save too big for its PS5 slot (here a slot whose room is the size the save has with one piece
    less): refused file_too_big with the part that adds the most (fewer, big); the newest piece out, the check and Prepare pass."""
    src, nth, seed = job
    R, rnd = Run(), random.Random(seed)
    tell, A = R.tell, R.A
    b, tag = load(src), 'big %s %s' % (tag_of(src), WHO[nth])
    slots = TS.by_slot(nth)
    kits = [next(k for k in rnd.sample(slots[x], len(slots[x]))) for x in (BOTTOMS, TS.NECK, TS.HATS)]
    wear = [{'inv': nth, 'kit': k, 'state': BASE} for k in kits]
    two, _ = A.prepare(b, {'changes': [], 'npcWear': wear[:2]})
    if not tell(isinstance(two, bytes), tag + ': two pieces go on (the start)', getattr(two, 'args', two)):
        return tell.n, tell.bad, {}
    room, keep = len(two), A.app._slot_room
    A.app._slot_room = lambda slot, _r=room: _r
    try:
        body = {'changes': [], 'npcWear': wear}
        x = A.check(b, body)
        s_ = said(A.app, x) if isinstance(x, Exception) else {}
        f = s_.get('fix') or {}
        if tell(s_.get('error') == 'file_too_big' and f.get('do') == 'fewer' and f.get('big') and f.get('part') == 'npcwear' and f.get('who') == WHO[nth] and f.get('add') == 3,
                tag + ': three pieces: too big for the slot, the part named (NPC clothes, 3), fewer', s_ or x):
            out = R.passes(b, put(body, f, b), tag + ': the newest piece out')
            tell(out is not None and len(out) <= room, tag + ': and it fits the slot', len(out) if out else None)
    finally:
        A.app._slot_room = keep
    return tell.n, tell.bad, {}


# ------------------------------------------------------------------------------------------------- value, download
def value_job(job):
    src, = job
    R = Run()
    b, tell, A = load(src), R.tell, R.A
    tag = 'value %s' % tag_of(src)
    ammo = [x for x in M.scan(b, A.app.money_policy())['items'] if 'src' not in x and x.get('kind') in ('ammo', 'cash', 'stash') and x['value'] > 0][:3]
    if tell(bool(ammo), tag + ': ammo to change'):
        x = ammo[-1]
        body = {'changes': [{'inv': x['inv'], 'idx': x['idx'], 'value': x['value'], 'newValue': -5}]}
        f = R.refused(b, body, tag + ' below zero', 'value', to=0)
        R.passes(b, put(body, f, b), tag + ' below zero') if f else None
    body = {'changes': [dict(A.look(b, 0, TS.some_looks(0, random.Random(1), 1)[0]), now='mandy')]}
    R.refused(b, body, tag + ' a look picked on another save', 'download')
    return tell.n, tell.bad, {}


# ------------------------------------------------------------------------------------------------- bugs
def bugs_job(job):
    src, = job
    R = Run()
    b, tell, A = load(src), R.tell, R.A
    tag = 'bugs %s' % tag_of(src)
    app = A.app
    look = TS.some_looks(0, random.Random(2), 1)[0]
    keep = app._npcdress_on
    app._npcdress_on = lambda pol: False
    try:
        x = A.check(b, {'changes': [A.look(b, 0, look)], 'npcDress': [{'inv': 0, 'add': [[TS.by_slot(0)[BOTTOMS][0], BASE]]}]})
        s = said(app, x) if isinstance(x, Exception) else {}
        tell(s.get('error') == 'npcdress_refused' and s.get('why') == 'off' and 'piece' in s and s['piece'] is None,
             tag + ": a 'why' without a piece: said, not 'internal'", s or x)
    finally:
        app._npcdress_on = keep
    import npc_dress
    keep = npc_dress.apply

    def broken(*a, **k):
        raise M.SaveError('layout_changed')
    npc_dress.apply = broken
    try:
        body = {'changes': [A.look(b, 0, look)], 'npcDress': [{'inv': 0, 'add': [[TS.by_slot(0)[BOTTOMS][0], BASE]]}]}
        x, (y, _) = A.check(b, body), A.prepare(b, body)
        s = said(app, x) if isinstance(x, Exception) else {}
        tell(s.get('error') == 'npcdress_refused' and s.get('why') == 'looks_layout' and s.get('fix') == {'do': 'download'}
             and isinstance(y, Exception) and said(app, y) == s, tag + ": a reader that can't read the save: its part's refusal, never 'internal'", s or x)
    finally:
        npc_dress.apply = keep
    # (code review 2026-12-23) a save the tattoo reader can't read at all gives a problem and no characters: the step that keeps the worn tattoos
    # leaves the save as it is (it ended Prepare with a KeyError)
    bad = bytes(4096)
    try:
        got = app._tattoos_kept(bad, bad[:-1] + b'\1')
    except Exception as e:  # noqa: BLE001 - the fault itself
        got = e
    tell(got == bad[:-1] + b'\1', tag + ": a save the tattoo reader can't read: the worn-tattoos step leaves it as it is", repr(got)[:80])
    from sgx import featurelib
    import characters
    keep = characters.apply

    def broken2(*a, **k):
        raise featurelib.FeatureError('outfits_layout')
    characters.apply = broken2
    try:
        x = A.check(b, {'changes': [A.look(b, 1, TS.some_looks(1, random.Random(2), 1)[0])]})
        s = said(app, x) if isinstance(x, Exception) else {}
        tell(s.get('error') == 'save_layout_changed' and s.get('kind') == 'look' and s.get('who') == 'jason' and s.get('fix') == {'do': 'download'},
             tag + ": Save Garage's reader in the look: save_layout_changed, Jason's look, download again", s or x)
    finally:
        characters.apply = keep
    r = row(b, A, 'named', 0)
    x = A.check(b, {'changes': [{'src': 'named', 'inv': 0, 'idx': r['idx'], 'value': r['value'] + 3, 'newValue': r['value'] + 4, 'pick': [0], 'clear': [], 'place': []}]})
    s = said(app, x) if isinstance(x, Exception) else {}
    tell(s.get('who') == 'lucia' and s.get('kind') == 'outfit' and s.get('fix') == {'do': 'download'}, tag + ': a refusal of the list names whose and which part', s or x)
    return tell.n, tell.bad, {}


# ------------------------------------------------------------------------------------------------- ways (C5)
def ways_job(job):
    src, = job
    R = Run()
    b, tell, A = load(src), R.tell, R.A
    import characters as C
    tag = 'ways %s' % tag_of(src)
    dk, cal = C._preset(1, 'dook'), C._preset(1, 'cal')
    out = [list(x) for x in C._worn_too(1, 'dook')][:4]
    npc = lambda o: {'face': [list(x) for x in dk['face']], 'hair': [list(x) for x in cal['hair']], 'body': [list(x) for x in dk['body']],   # noqa: E731
                     'outfit': o, 'name': 'Dook from IDs'}
    x = A.check(b, {'changes': [dict(A.look(b, 1, 'npc', True), npc=npc(out))]})
    tell(isinstance(x, dict) and x.get('ok') and 'ways' not in x, tag + ': a look built from ids, each piece in a way it has: no ways key (the old answer)', x)
    k0 = out[0][0]
    asked = next(st for st in ('5f2d3e1a', 'fd2d6c9b', '12345678') if st not in NW.PIECES[k0]['states'])
    out[0][1] = asked
    body = {'changes': [dict(A.look(b, 1, 'npc', True), npc=npc(out))]}
    x = A.check(b, body)
    want = [{'who': 'jason', 'piece': k0, 'name': NW.PIECES[k0]['name'], 'asked': asked, 'got': BASE}]
    tell(isinstance(x, dict) and x.get('ways') == want, tag + ': one piece in a way its drawing data has not: named, and the way it goes on', x)
    y, _ = A.prepare(b, body)
    tell(isinstance(y, bytes) and A.slot.get('ways') == want, tag + ': and Prepare names the same for the Upload step', A.slot.get('ways'))
    return tell.n, tell.bad, {}


# ------------------------------------------------------------------------------------------------- shop clothes in a way never seen
def shop_job(job):
    src, nth = job
    R = Run()
    b, tell, A = load(src), R.tell, R.A
    from sgx import outfiteditor as OE
    tag = 'shop %s %s' % (tag_of(src), WHO[nth])
    import wear_now
    c = next(x for x in OE.read(b)['characters'] if x['key'] == WHO[nth])
    worn = {k['id'] for k in c['current']['kits']}
    rest = [g for g in c['owned'] or [] if g not in worn and g not in NW.PIECES][:40]
    ok = wear_now.ask(b, nth, [(g, None) for g in rest])
    kits = [{'id': g, 'state': ok[g][0]} for g in rest if g in ok and ok[g][1] is None]
    if not tell(bool(kits), tag + ': a shop piece in the wardrobe, not worn now, that goes on', len(rest)):
        return tell.n, tell.bad, {}
    k = kits[0]
    odd = next(st for st in ('12345678', '0badf00d') if st != k['state'])
    body = {'changes': [], 'wearNow': [{'inv': nth, 'on': [[k['id'], odd]]}]}
    x = A.check(b, body)
    sx = said(A.app, x) if isinstance(x, Exception) else {}
    if tell(sx.get('why') in ('bad_state', 'unknown_state'), tag + ' Wear it now, a way never seen: refused for it', sx or x):
        f = R.refused(b, body, tag + ' Wear it now, a way never seen', sx['fix']['do'] if sx.get('fix') else 'state', piece=k['id'], who=WHO[nth])
        out = R.passes(b, put(body, f, b), tag + ' Wear it now, a way never seen') if f else None
        if out and f['do'] == 'state':
            now = next(x for x in OE.read(out)['characters'] if x['key'] == WHO[nth])['current']['kits']
            tell(any(y['id'] == k['id'] and y['state'] == f['state'] for y in now), tag + ': worn in the way the fix names', f['state'])
    # the Outfit editor: a saved outfit with that piece in that way
    filled = [x for x in c['slots'] if x['kits'] and x['listed'] and x['slot'] not in (c['current']['slot'], c['current']['preferred'])]
    label = filled[0]['label'] if filled else next((x['hash'] for x in c['labels'] if x['name']), None)
    to = (filled or [x for x in c['slots'] if x['listed'] and not x['kits']] or [None])[0]
    if to is None or label is None:
        return tell.n, tell.bad, {}
    tgt = {'kits': [[y['id'], y['state']] for y in c['current']['kits'] if y['id'] != k['id']] + [[k['id'], odd]], 'label': label, 'flag': 0}
    body = {'changes': [], 'outfitEditor': {WHO[nth]: {'slots': {to['slot']: tgt}}}}
    x = A.check(b, body)
    sx = said(A.app, x) if isinstance(x, Exception) else {}
    if sx.get('why') in ('bad_state', 'unknown_state', 'untested_state'):
        f = R.refused(b, body, tag + ' an outfit with it, a way never seen', sx['fix']['do'] if sx.get('fix') else 'state', piece=k['id'])
        if f and f['do'] == 'state':
            body2 = copy.deepcopy(body)
            for y in body2['outfitEditor'][WHO[nth]]['slots'][to['slot']]['kits']:
                y[1] = f['state'] if y[0] == k['id'] else y[1]
            R.passes(b, body2, tag + ' an outfit with it, a way never seen')
        elif f:
            body2 = copy.deepcopy(body)
            ks = body2['outfitEditor'][WHO[nth]]['slots'][to['slot']]['kits']
            ks[:] = [y for y in ks if y[0] != k['id']]
            R.passes(b, body2, tag + ' an outfit with it, a way never seen (left out)')
    else:
        tell(isinstance(x, dict) or bool(sx.get('fix')) or sx.get('why') in ('look_garment', 'not_shown', 'story_garment', 'hideout_watch'),
             tag + ' an outfit with it: passes, or another refusal (%s)' % sx.get('why'), sx or x)
    return tell.n, tell.bad, {}


def load(src):
    kind, n = src
    return TS.save(n) if kind == 'learn' else veh(n) if kind == 'veh' else real(n)


def tag_of(src):
    return '%s%02d' % src


L, V = [('learn', n) for n in range(1, 9)], [('veh', n) for n in range(1, 7)]
PARTS = {'npcwear': (npcwear_job, lambda: [(L[4], 1, 1), (L[3], 0, 2), (V[0], 1, 3), (V[3], 0, 4), (L[6], 0, 5)]),
         'dress': (dress_job, lambda: [(L[4], 0, 1), (V[1], 1, 2), (L[7], 1, 3)]),
         'unpin': (unpin_job, lambda: [(L[1], 0), (L[1], 1), (L[0], 1), (('real', 3), 1), (('real', 4), 1)]),
         'two': (two_job, lambda: [(L[4], 0, 1), (V[2], 1, 2), (('real', 2), 0, 3)]),
         'place': (place_job, lambda: [(L[5], 0, 1), (V[4], 1, 2), (L[1], 0, 3), (L[1], 1, 4)]),
         'own': (own_job, lambda: [(L[2],), (V[5],)]),
         'named': (named_job, lambda: [(L[2],), (V[5],), (L[6],)]),
         'big': (big_job, lambda: [(L[4], 0, 1), (L[1], 1, 2), (V[2], 0, 3)]),
         'lost': (lost_job, lambda: [(L[4], 0, 1), (L[5], 1, 2)]),
         'value': (value_job, lambda: [(L[4],), (('real', 5),)]),
         'bugs': (bugs_job, lambda: [(L[7],)]),
         'ways': (ways_job, lambda: [(L[3],), (('real', 2),)]),
         'shop': (shop_job, lambda: [(V[1], 0), (L[5], 1), (V[0], 0), (('real', 5), 1)])}


def run(x):
    name, job = x
    try:
        if job[0][0] == 'real' and real(job[0][1]) is None:
            return name, (0, [], {'skipped': 1})
        return name, PARTS[name][0](job)
    except Exception:  # noqa: BLE001 (a case that breaks is one FAIL; the others run)
        import traceback
        return name, (1, ['%s %r broke: %s' % (name, job, traceback.format_exc()[-1200:])], {})


def main():
    want = [x for x in sys.argv[1:] if x in PARTS] or list(PARTS)
    jobs = [(name, j) for name in want for j in PARTS[name][1]()]
    n, bad, notes = 0, [], collections.Counter()
    with ProcessPoolExecutor(min(4, os.cpu_count() or 1)) as ex:
        for name, (m, b, note) in ex.map(run, jobs):
            n += m
            bad += b
            notes.update(note)
    for x in bad:
        print('    FAIL', x)
    print('test_autofix: %d/%d passed   (%d jobs%s, %.0f s)' % (n - len(bad), n, len(jobs),
          ', %d skipped: no such real save here' % notes['skipped'] if notes['skipped'] else '', time.time() - T0))
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
