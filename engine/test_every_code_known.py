# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these lines and every other credit in this file.
"""2026-12-24 "Replace with a code" (the owner: "all the codes we have to have them, I mean, registered"): every code any list of the program shows,
pasted alone, is known: it comes back as a piece, a part (hair, a tattoo, an eye ...), a person or a card of the big list, never as "a code we do
not know"; a code that exists nowhere does. Reads the program's own lists only (no save, no network).
python test_every_code_known.py [part of]   e.g. 0 4: the first of four runs side by side"""
import json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import allparts, anypiece

PART, OF = (int(sys.argv[1]), int(sys.argv[2])) if len(sys.argv) > 2 else (0, 1)
done = [0, 0]


def check(ok, what, got=None):
    done[0 if ok else 1] += 1
    if not ok:
        print('FAIL', what, '' if got is None else str(got)[:600], flush=True)


def lists():
    """name -> the 8-digit codes of one list of the program"""
    at = lambda f: json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), *f.split('/')), encoding='utf-8'))
    people = at('others/allpeople.json')['names']['CODES']
    yield 'the big list of parts', ['%08x' % c[8][k] for c in allparts.D.CARDS for k in range(0, len(c[8]), allparts.SIX)]   # (2026-12-24: the list's new form)
    yield 'the pieces of every NPC and outfit', [x[:8] for x in people]
    yield 'the photos of the shops\' clothes', list(at('rims/gtator.json')['pics']) if os.path.exists(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'rims', 'gtator.json')) else []
    # 2026-12-27: GTA 6 Fits' photos; ten of them show a whole outfit of the Outfits page (its own code, no piece)
    looks = {x['id'][-8:] for x in at('neon/story_looks.json')['looks']}
    yield 'the photos of GTA 6 Fits', [x for x in at('rims/gtafits.json')['pics'] if x not in looks] if os.path.exists(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'rims', 'gtafits.json')) else []
    yield 'the clothes with a model picture', list(at('rims/clothes_items.json'))
    hair = at('rims/hair.json')
    yield 'hairstyles and beards', [x for x in hair['pics'] if x not in hair['extra']]      # ('extra': pictures without a code of the game)
    yield 'tattoos', list(at('rims/tattoos.json')['pics'])


def answers(code):
    """how the paste field knows a code pasted alone: '' = it does not"""
    r = anypiece.read(code, None, None, 5)
    if r['items'] and any(x['id'] == code for x in r['items']):
        return 'piece'
    if r['listed']:                                  # (2026-12-24 ANY PIECE: the 'listed' group is gone; a code there is not one that goes on)
        return ''
    if r['parts']:
        return 'part'
    if r['person'] and r['person']['rows']:
        return 'person'
    return 'template' if r['items'] else 'heard' if r['heard'] else ''


t0, seen, total = time.time(), set(), {}
for name, codes in lists():
    codes = sorted(set(codes))
    fresh = [c for c in codes if c not in seen]
    seen.update(fresh)
    kinds, bad = {}, []
    for c in fresh[PART::OF]:
        k = answers(c)
        kinds[k or 'NOT KNOWN'] = kinds.get(k or 'NOT KNOWN', 0) + 1
        if not k:
            bad.append(c)
    total[name] = kinds
    check(codes and len(codes) > 100 or 'photos' in name, name + ': the list is there', len(codes))
    check(not bad, name + ': every code is known', '%d of %d are not: %s' % (len(bad), len(fresh[PART::OF]), bad[:12]))
    print('  %-42s %6d codes (%d new) %s' % (name, len(codes), len(fresh), kinds), flush=True)

# 2026-12-24 ANY PIECE: every version of every card of the big list, pasted as its 16 digits, is a card that goes on: 'use' names what goes on
# (the piece itself when the game has its record or the shops sell it; for a code without data the piece that stands in for it), never 'none'
vers = [('%08x' % c[8][k], allparts.D.STATES[c[8][k + 1]]) for c in allparts.D.CARDS for k in range(0, len(c[8]), allparts.SIX)]
import anywear       # (the versions that go nowhere in a save with nothing, each with its reason: anywear.check_list; the box says 'none' for those)
named = {i + s: h for i, s, _, h in anywear.check_list()[1] if h.startswith('shop:')}
bad, ways = [], {}
for it, st in vers[PART::OF]:
    r = anypiece.read(it + st, None, None, 5)
    x = next((y for y in r['items'] if y['id'] == it), None) or next((y for y in r['items'] if y['as'] == 'template'), None)   # (a template id: a colour
    #                                    of its model goes on, never the template itself: anypiece's rule)
    ok = x is not None and x['way'] in ('npc', 'shop', 'near', 'same', 'owned') and isinstance(x['use'], dict) and x['use']['id'] and x['use']['state'] and x['use']['name'] is not None \
        and (x['way'] != 'npc' or x['use']['id'] == x['id']) \
        or x is not None and x['way'] == 'none' and it + st in named \
        or x is not None and x['way'] == 'owned' and x['why'] in ('hides_outfit', 'hideout_watch', 'story_garment', 'garment_dropped')   # (it goes on in a save
    #                                    that owns it: body armour, a hideout watch, a story piece; anywear.check_list names them too)
    ways[x['way'] if x else 'NOT KNOWN'] = ways.get(x['way'] if x else 'NOT KNOWN', 0) + 1
    if not ok:
        bad.append(it + st)
check(len(vers) == 55287, 'the big list has its 55,287 versions', len(vers))
check(not bad, 'every version of every card goes on (or names its stand-in)', '%d of %d: %s' % (len(bad), len(vers[PART::OF]), bad[:12]))
print('  every version: %s' % ways, flush=True)
# codes that are nowhere: refused, with the code named
for c in ('12345678', 'deadbeef', '0000000f', 'ffffffff'):
    if c in seen:
        continue
    r = anypiece.read('0x' + c.upper(), None, None, 5)
    check(not r['items'] and not r['listed'] and not r['parts'] and r['unknown'] == ['0x' + c.upper()], 'a code that is nowhere is not known: ' + c, r)
# a piece that is shown only with the 18+ switch on says so (the page gives no name then)
adult = [c for c in allparts.D.CARDS if c[5] & 1 and all(allparts.D.CARDS[i][5] & 1 for _, i, _ in allparts._rows()['%08x' % c[8][0]])][:6]   # (2026-12-24: an
#                                       id the new list has in an 18+ card and in another, like 03306bcc, hot pants and a g-string, is not one)
for c in adult:
    r = anypiece.read('%08x' % c[8][0], None, None, 5)
    row = (r['items'] or [{}])[0]
    check(row.get('adult') is True, 'a code of an 18+ piece says that it is one', [c[1] or c[2], row])
plain = next(c for c in allparts.D.CARDS if c[2].startswith('bikini 2') and not c[5] & 1)
row = (lambda r: (r['items'] or [{}])[0])(anypiece.read('%08x' % plain[-1][0], None, None, 5))
check(not row.get('adult') and row, 'a bikini is a piece like any other', row)
print('%d seconds, part %d of %d' % (time.time() - t0, PART, OF))
print('EVERY CODE KNOWN: %d passed, %d failed' % tuple(done))
sys.exit(1 if done[1] else 0)
