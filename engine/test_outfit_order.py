# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
"""2026-12-11 (fourth review of the Outfits work): the order of the game's list ('named') and the Outfit editor in one Prepare
(app._list_and_editor, app._editor_first), on the decrypted saves of testdata/outfits. Nothing is written to disk.

  A  "Empty" on the hidden place in Create, then an outfit of the list: the emptied place makes the room (the old order
     refused it on a full list: no_outfit_slot)
  B  Copy to a free place, "Empty", then an outfit of the list into the emptied place (the old order refused it when the
     copy's proof was the outfit the list replaced: unowned_garment); the copy is the record the game wrote, byte for byte;
     on a list of 10 that makes an 11th outfit: refused in both orders (list_full, round 2 of the Outfits work)
  C  a request both orders refuse keeps the first refusal
  D  a request the new order cannot read (a bad place key, a place for an outfit not picked): the old refusal, no crash

  python -I engine/test_outfit_order.py      exit 0 = every check passed
"""
import glob, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.stdout.reconfigure(errors='replace')
import app, money as M, neon_outfits as O   # noqa: E402
from sgx import outfiteditor as OE           # noqa: E402

DATA = os.path.join(os.path.dirname(HERE), 'testdata', 'outfits')
MP = {'presets': True, 'outfitwear': True, 'garments': True}
PER = 10                                     # outfits of the list tried per save and character in A
PASSED, FAILED = [], []


def check(ok, name):
    (PASSED if ok else FAILED).append(name)
    if not ok:
        print('    FAIL', name, flush=True)
    return ok


def entries(b):
    ents, secs, *_ = M._load(b)
    return O._outfit_entries(secs[M._sec(ents, O.SEC_LOOKS)])


def named_value(b, n):
    ents, secs, *_ = M._load(b)
    return next(r for r in O.unlock_rows(ents, secs) if r['src'] == 'named' and r['inv'] == n)['value']


def rec(x):
    """A record of the save as the Outfit editor's target (the page's Copy to)."""
    return {'kits': [['%08x' % g, '%08x' % w] for g, w in x['kits']], 'label': '%08x' % x['label']}


def run(order, b, todo, oe):
    try:
        return order(b, todo, oe, MP)
    except app.Fail as e:
        return e


def code(r):
    return '%s %s' % (getattr(r, 'code', r), getattr(r, 'detail', '') or '')


saves = {}
for f in sorted(glob.glob(os.path.join(DATA, '*.dat'))):
    b = open(f, 'rb').read()
    try:
        saves[os.path.basename(f)] = (b, entries(b))
    except (M.SaveError, KeyError, IndexError, ValueError):
        pass
check(len(saves) >= 8, 'test saves read (%d)' % len(saves))
H = '%08x' % O.HIDDEN_SLOT

# A: the hidden place emptied in Create makes the room
tried = old_ok = new_ok = full = 0
for nm, (b, E) in saves.items():
    for n in (0, 1):
        if n not in E or not O.named_offer(n):
            continue
        st = O.named_state(E[n], n)
        h = next(s for s in st['slots'] if s['hidden'])
        if not h['clear'] or not any(s['state'] != 'outfit' and not s['hidden'] for s in st['slots']):
            continue
        v, full = named_value(b, n), full + (st['room'] == 0)
        held = {O._rec(x) for x in E[n]['slots'] if x['kits']}
        for k in [o['n'] for o in O.named_offer(n) if not (set(O._forms(o)) & held)][:PER]:
            todo = [{'src': 'named', 'inv': n, 'idx': 0, 'value': v, 'newValue': v + 1, 'pick': [k], 'clear': [], 'place': []}]
            oe = {OE.WHO[n]: {'slots': {H: None}}}
            old, new = run(app._list_then_editor, b, todo, oe), run(app._list_and_editor, b, todo, oe)
            tried += 1
            old_ok += not isinstance(old, Exception)
            if isinstance(new, Exception):
                print('      A refused:', nm, OE.WHO[n], k, code(new))
                continue
            st2 = O.named_state(entries(new[0])[n], n)
            if next(s for s in st2['slots'] if s['hidden'])['state'] != 'outfit' and st2['inUse'] == v \
                    and any(s['named'] == k for s in st2['slots']):
                new_ok += 1
            else:
                print('      A wrong result:', nm, OE.WHO[n], k)
check(full >= 1, 'A a full list with the hidden outfit is among the saves (%d)' % full)
print('  A: %d of %d written right, the old order %d' % (new_ok, tried, old_ok))
check(tried >= 2 * PER and new_ok == tried, 'A hidden place emptied + an outfit of the list: %d of %d written right '
      '(the old order: %d)' % (new_ok, tried, old_ok))
check(old_ok < tried, 'A the old order refused some of them, so the new order is what wrote them')

# B: Copy to, Empty, then an outfit of the list into the emptied place
# 2026-12-11 (round 2 of the Outfits work, the lead's rule: never more than 10 outfits after a Prepare unless the save held
# more, never more than before): such a move adds one outfit (the copy stays, the list's outfit comes), so on a list of 10
# it would make an 11th: Prepare refuses it (list_full) in both orders. Those are checked as refused; the others as before
tried = old_ok = new_ok = over = over_ok = over_own = 0
for nm, (b, E) in saves.items():
    for n in (0, 1):
        if n not in E or not O.named_offer(n):
            continue
        who, st = OE.WHO[n], O.named_state(E[n], n)
        F = next((s for s in st['slots'] if s['state'] != 'outfit' and not s['hidden']), None)
        held = {O._rec(x) for x in E[n]['slots'] if x['kits']}
        ks = [o['n'] for o in O.named_offer(n) if not (set(O._forms(o)) & held)]
        if not F or not ks:
            continue
        v, k, by_key = named_value(b, n), ks[0], {x['key']: x for x in E[n]['slots']}
        for s in st['slots']:
            if not s['clear'] or s['hidden']:
                continue
            t = rec(by_key[int(s['slot'], 16)])
            try:
                app._oe_write(b, {who: {'slots': {F['slot']: t}}})
            except app.Fail:
                continue                     # the page says "Not ready" for this copy at once: not a move
            todo = [{'src': 'named', 'inv': n, 'idx': 0, 'value': v, 'newValue': v, 'pick': [k], 'clear': [s['slot']],
                     'place': [[k, s['slot']]]}]
            oe = {who: {'slots': {F['slot']: t}}}
            old, new = run(app._list_then_editor, b, todo, oe), run(app._list_and_editor, b, todo, oe)
            if st['inUse'] >= O.LIST_LIMIT:              # an 11th outfit in the end: refused, nothing written
                # the code: list_full, or Save Garage's own refusal of the copy in the old order when it has one (OE's own
                # refusal comes first, as in round 1; _list_and_editor gives the old order's refusal when the new is refused)
                over += 1
                if isinstance(old, app.Fail) and isinstance(new, app.Fail) and new.code == 'outfit_refused' \
                        and ('list_full' in (new.detail or '') or new.detail == old.detail) and app._editor_first(b, todo, oe, MP) is None:
                    over_ok += 1
                    over_own += 'list_full' not in (new.detail or '')
                else:
                    print('      B not refused (11 outfits):', nm, who, s['pos'], code(new))
                continue
            tried += 1
            old_ok += not isinstance(old, Exception)
            if isinstance(new, Exception):
                print('      B refused:', nm, who, s['pos'], code(new))
                continue
            e2 = entries(new[0])[n]
            got = {x['key']: x for x in e2['slots']}
            at = {q['slot']: q for q in O.named_state(e2, n)['slots']}
            if rec(got[int(F['slot'], 16)]) == t and at[s['slot']]['named'] == k and named_value(new[0], n) == v + 1:
                new_ok += 1
            else:
                print('      B wrong result:', nm, who, s['pos'])
print('  B: %d of %d written right, the old order %d; %d of %d that make an 11th outfit refused (%d by Save Garage\'s own refusal first)'
      % (new_ok, tried, old_ok, over_ok, over, over_own))
# round 2: 17 of the 25 moves on these saves are on a list of 10 and now refused (checked below), so 20 moves in all
check(tried >= 5 and tried + over >= 20 and new_ok == tried, 'B move + an outfit of the list into the emptied place: %d of %d written right '
      '(the old order: %d)' % (new_ok, tried, old_ok))
check(old_ok < tried, 'B the old order refused some of them, so the new order is what wrote them')
check(over >= 1 and over_ok == over, 'B on a list of 10 the same move makes an 11th outfit: refused in both orders, nothing written '
      '(list_full, or Save Garage\'s own refusal first), %d of %d' % (over_ok, over))

# C: refused by both orders: the first refusal
b, E = next(iter(saves.values()))
n = 0 if 0 in E else 1
v = named_value(b, n)
todo = [{'src': 'named', 'inv': n, 'idx': 0, 'value': v + 5, 'newValue': v + 6, 'pick': [O.named_offer(n)[0]['n']],
         'clear': [], 'place': []}]
oe = {OE.WHO[n]: {'slots': {H: None}}}
old, new = run(app._list_then_editor, b, todo, oe), run(app._list_and_editor, b, todo, oe)
check(isinstance(old, Exception) and isinstance(new, Exception) and code(old) == code(new),
      'C a count the save does not have: both refuse, with the same reason (%s)' % code(new))

# D: requests the new order cannot read get the old order's refusal
for nm, (b, E) in saves.items():
    n = next((n for n in (0, 1) if n in E and O.named_offer(n) and O.named_state(E[n], n)['room'] == 0
              and next(s for s in O.named_state(E[n], n)['slots'] if s['hidden'])['clear']), None)
    if n is not None:
        break
v, ks = named_value(b, n), [o['n'] for o in O.named_offer(n)
                            if not (set(O._forms(o)) & {O._rec(x) for x in E[n]['slots'] if x['kits']})][:2]
base = {'src': 'named', 'inv': n, 'idx': 0, 'value': v, 'newValue': v + 1, 'pick': [ks[0]], 'clear': [], 'place': []}
free = next(s['slot'] for s in O.named_state(E[n], n)['slots'] if s['state'] != 'outfit' and not s['hidden'])
for what, todo, oe in (('a bad place key', [base], {OE.WHO[n]: {'slots': {H: None, 'zz': None}}}),
                       ('a place for an outfit not picked', [dict(base, place=[[ks[1], free]])], {OE.WHO[n]: {'slots': {H: None}}})):
    try:
        old, new = run(app._list_then_editor, b, todo, oe), run(app._list_and_editor, b, todo, oe)
        same = isinstance(old, app.Fail) and isinstance(new, app.Fail) and code(old) == code(new)
    except Exception as e:               # noqa: BLE001
        same, new = False, e
    check(same, 'D %s (%s): the old refusal, no crash (%s)' % (what, nm, code(new)))

print('%d passed, %d failed' % (len(PASSED), len(FAILED)))
sys.exit(1 if FAILED else 0)
