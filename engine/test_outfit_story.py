# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
"""2026-12-23 ONEFIG (EVERY round 2, cause 7): the Fitting room's ready outfits (outfit_studio look(), kinds game / preset / story ...) with story
pieces the character does not own name them in 'story'. Over every such outfit of the test saves, without a write (app.prepare_check):
the outfit whole into a free place is refused for one of exactly those pieces (story_garment / stall_locked), and without them (what the page
puts in, ui/outfit-studio.js useLook) no story piece is refused. python -B -X utf8 test_outfit_story.py [--saves l1,l5,v6] [--max N]"""
import argparse, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import test_stay_on as T   # noqa: E402

STORY = ('story_garment', 'stall_locked', 'hideout_watch')


def save_bytes(tag):
    sub, n = ('learn', int(tag[1:])) if tag[0] == 'l' else ('vehicles', int(tag[1:]))
    for r in T.ROOTS:
        p = r / sub / ('save%02d.dat' % n)
        if p.is_file():
            return p.read_bytes()
    return None


def fail_of(x):
    if isinstance(x, Exception):
        a = getattr(x, 'args', ())
        return ' '.join(str(y) for y in a) + ' ' + ' '.join('%s=%s' % kv for kv in (getattr(x, '__dict__', {}) or {}).items())
    return ''


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--saves', default='l1,l2,l3,l4,l5,l6,l7,l8,v6'); ap.add_argument('--max', type=int, default=0)
    o = ap.parse_args()
    A = T.App(); app = A.app; f = A.slot['file']
    looks = refused = clean = bad = 0
    for tag in o.saves.split(','):
        b = save_bytes(tag)
        if b is None:
            print('SKIP', tag, 'no file'); continue
        for nth, who in ((0, 'lucia'), (1, 'jason')):
            A.put(b)
            d = app.outfit_studio_read(f, nth)
            busy = [x for x in d.get('outfits') or [] if x.get('kits')]
            free = next((x for x in d.get('outfits') or [] if not x.get('lock') and x.get('listed') is not False and not x.get('kits')), None)
            vof = {v['id']: v for t in d['tiles'] for v in t['v']}
            for lk in d.get('looks') or []:
                if not (lk.get('story') or lk.get('watch')) or not free:
                    continue
                if o.max and looks >= o.max:
                    break
                looks += 1
                body = lambda kits: {'slot': f, 'outfitEditor': {who: {'slots': {free['slot']: dict({'kits': kits, 'label': d.get('generic') or 'cbe62f7c'},
                                     **({'allowUnwritten': True} if any(k[0] not in vof or vof[k[0]].get('allow') for k in kits) else {}))}}}}
                whole = A.check(b, body([list(k) for k in lk['kits']]))
                w = fail_of(whole)
                if any(s in w for s in STORY) and any(p in w for p in lk.get('story', []) + lk.get('watch', [])):
                    refused += 1
                else:
                    bad += 1; print('FAIL whole outfit not refused for its story piece', tag, who, lk['id'], lk.get('story'), lk.get('watch'), w[:200] or whole)
                rest = [list(k) for k in lk['kits'] if k[0] not in lk.get('story', []) + lk.get('watch', [])]
                if not rest:
                    clean += 1; continue
                x = A.check(b, body(rest)); w = fail_of(x)
                if any(s in w for s in STORY):
                    bad += 1; print('FAIL without its story pieces still a story refusal', tag, who, lk['id'], w[:200])
                else:
                    clean += 1
    print('ready outfits with story pieces: %d; whole: refused for exactly those %d; without them: no story refusal %d; failures %d' % (looks, refused, clean, bad))
    sys.exit(1 if bad or not looks else 0)


if __name__ == '__main__':
    main()
