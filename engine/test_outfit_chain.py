# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
"""2026-12-23 ONEFIG: a ready outfit worn the old way (the Outfits page's Wear now: a 'preset' change with 'wear') and one piece picked on top
(Wear it now, not 'only') in ONE Prepare. Inside Prepare the preset goes on first (money.patch), Wear it now after it. For each test save and
character: the made save, after a simulated game save (test_stay_on.game_saves), wears every piece of the outfit that Prepare wrote and the
piece on top. python -B -X utf8 test_outfit_chain.py [--saves 1,2,3,4,5,6] [--tries 6]"""
import argparse, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import test_stay_on as T   # noqa: E402

NECK, WRIST, GLASSES, HATS = 'a94cdcc3', '01add2ee', '671df70d', 'a037e99f'


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--saves', default='1,2,3,4,5,6'); ap.add_argument('--tries', type=int, default=8)
    o = ap.parse_args()
    A = T.App(); app = A.app; f = A.slot['file']
    import money, wear_now as W
    ok = bad = skip = 0
    for n in [int(x) for x in o.saves.split(',')]:
        b0 = T.save(n)
        A.put(b0)
        items = money.scan(b0, app.money_policy())['items']
        for nth in (0, 1):
            row = next((x for x in items if x.get('kind') == 'presets' and x['inv'] == nth), None)
            if not row:
                skip += 1; print('skip', n, nth, 'no presets row'); continue
            d = app.outfit_studio_read(f, nth)
            had = {k for k, _, _ in next(x for x in W.read(b0) if x['inv'] == nth)['on']}
            done = False
            for i in range(o.tries * 6):
                if done:
                    break
                ch = {'src': 'preset', 'inv': nth, 'idx': 0, 'value': row['value'], 'newValue': row['value'] + 1, 'pick': [i], 'wear': i}
                base, _ = A.prepare(b0, {'changes': [ch]})
                if isinstance(base, Exception):
                    continue
                worn0 = {k for k, _, _ in next(x for x in W.read(base) if x['inv'] == nth)['on']}
                if worn0 == had:
                    continue                                   # (not worn by it after all)
                # a piece on top at a place the outfit leaves free: a necklace, a watch, glasses or a hat the character owns
                used = {sl for _, _, sl in next(x for x in W.read(base) if x['inv'] == nth)['on']}
                top = next(([v['id'], v['state']] for t in d['tiles'] for v in t['v'] if t.get('slot') in (NECK, WRIST, GLASSES, HATS) and t.get('slot') not in used
                            and v.get('owned') and not v.get('why') and v['id'] not in worn0), None)
                if not top:
                    continue
                made, _ = A.prepare(b0, {'changes': [ch], 'wearNow': [{'inv': nth, 'on': [top], 'off': [], 'only': False}]})
                if isinstance(made, Exception):
                    bad += 1; print('FAIL', n, nth, 'preset', i, '+', top[0], 'refused:', getattr(made, 'args', made)[:2]); done = True; continue
                g = T.game_saves(made, nth)
                worn = {k for k, _, _ in next(x for x in W.read(g) if x['inv'] == nth)['on']}
                lost = sorted(worn0 - worn)
                if top[0] in worn and not lost:
                    ok += 1; print('ok  ', n, ('lucia', 'jason')[nth], 'preset', i, 'pieces', len(worn0), '+ on top', top[0])
                else:
                    bad += 1; print('FAIL', n, nth, 'preset', i, 'top on:', top[0] in worn, 'outfit pieces lost:', lost)
                done = True
            if not done:
                skip += 1; print('skip', n, nth, 'no preset worn with a free place')
    print('outfit worn the old way + a piece on top, after a game save: %d whole, %d failures, %d skipped' % (ok, bad, skip))
    sys.exit(1 if bad or not ok else 0)


if __name__ == '__main__':
    main()
