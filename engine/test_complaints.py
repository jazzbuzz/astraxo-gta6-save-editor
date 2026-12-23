# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
"""Players' complaints (Discord, Dec 14-22), the parts this editor repairs. Astra XO by JazzBuzz, GPL-3.0.

  legs   "skin going through the pants" (Dook's jeans C3EEC7E4): the NPC cards of the Outfit studio's answer (wear_now.npc_cards, what the Look
         builder shows) mark Jason's long pants ('slims', npcwear THE LEGS) exactly as npcwear.offers does, so the page can say when his legs
         stay as they are (another look on: npcwear read()'s legsOk False); Lucia has none; nothing else on the cards changed
Run: python -B engine/test_complaints.py [part ...]        (a few seconds, no save is written)"""
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.stdout.reconfigure(errors='replace')
T0, N, BAD = time.time(), [0], []


def check(ok, what, more=''):
    N[0] += 1
    if not ok:
        BAD.append('%s -- %s' % (what, str(more)[:300]))
    return bool(ok)


def legs():
    import npcwear as NW
    import wear_now as W
    offers = NW.offers()['characters']
    for nth, who in enumerate(NW.WHO):
        want = {p['kit'] for p in offers[who] if p.get('slims')}
        got = {v['id'] for c in W.npc_cards(nth) for v in c['v'] if v.get('slims')}
        check(got == want, '%s: the cards mark exactly the long pants of npcwear.offers' % who, (sorted(got ^ want)))
        check(all(v.get('slims') is True for c in W.npc_cards(nth) for v in c['v'] if 'slims' in v), '%s: slims is True or not there' % who)
        if nth == 0:
            check(not got, 'lucia: no long pants step')
        else:
            check('c3eec7e4' in got and len(got) >= 12, 'jason: Dook\'s jeans C3EEC7E4 and the other long pants are marked', len(got))
        keys = {k for c in W.npc_cards(nth) for v in c['v'] for k in v}
        check(keys <= {'id', 'state', 'tone', 'rgb', 'npcw', 'ways', 'slims', 'pic'}, '%s: no other new field on the cards' % who, keys)


PARTS = {'legs': legs}

if __name__ == '__main__':
    for name in [x for x in sys.argv[1:] if x in PARTS] or list(PARTS):
        PARTS[name]()
    for x in BAD:
        print('    FAIL', x)
    print('test_complaints: %d/%d passed   (%.0f s)' % (N[0] - len(BAD), N[0], time.time() - T0))
    sys.exit(1 if BAD else 0)
