# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
"""2026-12-23 ONEFIG: app.own_now (/api/own_now) says what "Back to <own>" gives, read from the very save Prepare makes. For each test save and
character: a look goes on by a real Prepare (its own copy is kept on this temporary PC), the made save is opened, own_now is asked, then the
real Prepare of "Back to" is made: worn kits, barber and tattoos must be the same; own_now writes nothing and keeps nothing new.
python -B -X utf8 test_own_now.py [--saves 1,2,5] [--looks bush,isabella,...]"""
import argparse, json, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import test_stay_on as T   # noqa: E402


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--saves', default='1,2,3,4,5,6'); ap.add_argument('--looks', default='')
    o = ap.parse_args()
    A = T.App(); app = A.app; f = A.slot['file']
    import wear_now as W, barber_shop
    BB, _ = app._barber_mod(); TT, _ = app._tattoo_mod()
    ok = bad = 0
    for n in [int(x) for x in o.saves.split(',')]:
        b0 = T.save(n)
        for nth in (0, 1):
            key = ('lucia', 'jason')[nth]
            looks = [x for x in (o.looks.split(',') if o.looks else []) if x] or T.some_looks(nth, __import__('random').Random(n * 7 + nth), 1)
            # (2026-12-23: 'x:face' = only the face of that person, Take from this NPC: the save reads 'mixed' then, with whose it is)
            for look in looks + ([('mandy', 'drequan')[nth] + ':face'] if n in (1, 2) and not o.looks else []):
                look, _, part = look.partition(':')
                made, _ = A.prepare(b0, {'changes': [dict(A.look(b0, nth, look, not part), **({'take': [part]} if part else {}))]})
                if isinstance(made, Exception):
                    print('skip', n, key, look, made.args[:1]); continue
                A.put(made)
                files0 = A.files()
                r = app.own_now(f, nth)
                if A.files() != files0:
                    bad += 1; print('FAIL own_now wrote or kept something', n, key, look); continue
                if part and (not r.get('other') or r.get('look') != look):
                    bad += 1; print('FAIL only the %s of %s is on and own_now does not know it' % (part, look), n, key, r.get('other'), r.get('look')); continue
                if not r.get('other'):
                    print('skip', n, key, look, 'no other look on after it'); continue
                row = next(x for x in app.own_looks.characters.read(made) if x['inv'] == nth)
                back, _ = A.prepare(made, {'changes': [{'src': 'characters', 'inv': nth, 'idx': 0, 'value': 0, 'newValue': 1, 'now': row['now'], 'look': 'own', 'clothes': False}]})
                worn = [[k, st, sl] for k, st, sl in next(x['on'] for x in W.read(back) if x['inv'] == nth)]
                cur = next((c.get('current') or {} for c in barber_shop.read(BB, back)['characters'] if c['key'] == key), {})
                tat = (TT.read(back).get('characters') or {}).get(key)
                same = (r['worn'] == worn, json.dumps(r['barber'], sort_keys=True) == json.dumps(cur, sort_keys=True), json.dumps(r['tattoos'], sort_keys=True) == json.dumps(tat, sort_keys=True))
                if all(same):
                    ok += 1; print('ok  ', n, key, look, 'worn', len(worn), 'hair', (cur.get('style') or {}).get('id'), 'beard', (cur.get('beard') or {}).get('id'))
                else:
                    bad += 1; print('FAIL', n, key, look, 'worn/barber/tattoos same:', same, r['worn'][:4], worn[:4])
    print('own_now = the made save of "Back to": %d same, %d failures' % (ok, bad))
    sys.exit(1 if bad or not ok else 0)


if __name__ == '__main__':
    main()
