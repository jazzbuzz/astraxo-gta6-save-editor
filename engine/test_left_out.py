# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
"""2026-12-25 LEFT OUT (engine/whereof.py): one style, piece, outfit or part of the wardrobe that can't be read for a reason nobody expected
never closes the wardrobe. A user on 2.5.0 saw only "The clothes of Lucia could not be read ... IndexError('list index out of range')", after
every new download too.

A  real saves: nothing is left out ('missed' is not there), and the answer is the one without the net (the modules' own functions)
B  one thing broken on purpose, in each place the answer is made of: the wardrobe opens, only that thing is missing, 'missed' names it and the
   place, errors.log has the line; the next answer (nothing broken) is whole again
C  a refusal with words of its own goes through as before; the words an unexpected error gets: the place, no path, at most 290 characters
Run: python -B -X utf8 engine/test_left_out.py"""
import glob
import json
import os
import random
import shutil
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.stdout.reconfigure(errors='replace')
import app                               # noqa: E402
import anywear                           # noqa: E402
import money                             # noqa: E402
import outfit_builder as B               # noqa: E402
import outfit_studio as ST               # noqa: E402
import wear_now                          # noqa: E402
import whereof                           # noqa: E402

N = [0, 0]


def check(ok, what, more=''):
    N[not ok] += 1
    if not ok:
        print('FAIL', what, str(more)[:300])


def saves(most):
    fs = [f for f in glob.glob(os.path.expanduser('~/GTA6SaveEditor/consoles/*/sessions/*/dec/*/SARC*')) if os.path.isfile(f) and '.v' not in f and 200000 < os.path.getsize(f) < 12 << 20]
    random.Random(2512).shuffle(fs)
    out = []
    for f in fs:
        b = Path(f).read_bytes()
        if b[:4] == b'JSAV' and b not in out:
            out.append(b)
        if len(out) >= most:
            break
    return out


def boom(*a, **k):
    return [][0]                         # IndexError('list index out of range'), as the user saw it


tmp = tempfile.mkdtemp(prefix='left-out-')
real = {'find': app._find_slot, 'data': app.DATA}
try:
    app.DATA = Path(tmp)
    log = Path(tmp) / 'logs' / 'errors.log'
    L = saves(12)
    check(len(L) >= 3, 'saves on this PC to test with', len(L))

    def read(i, n):
        p = Path(tmp) / ('s%d.dat' % i)
        if not p.exists():
            p.write_bytes(L[i])
        app._find_slot = lambda name, p=p: {'base': str(p), 'file': name}
        B._CACHE.clear(), ST._CACHE.clear()
        return app.outfit_studio_read('LO-test', n)
    plain = lambda d: json.loads(json.dumps(d))
    whole = {}
    # A
    for i in range(len(L)):
        for n in (0, 1):
            whole[i, n] = d = plain(read(i, n))
            check('missed' not in d and d['tiles'] and not log.exists(), 'A save %d, %s: nothing is left out' % (i, B.WHO[n]), d.get('missed'))
    # B: (where to break it, the name in 'missed', what is missing then)
    # (2026-12-28: only where there is something to break: a new download had no saved outfit, so nothing could be named)
    full = [k for k, d in whole.items() if len(d['tiles']) > 7 and any(o['kits'] for o in d['outfits']) and any(v['tone'] for x in d['models'] for v in x['v'])]
    jobs = [k for k in full if k[1] == 0][:2] + [k for k in full if k[1] == 1][:1]
    check(len(jobs) == 3, 'B two saves of Lucia and one of Jason with outfits', len(full))
    for i, n in jobs:
        d0 = whole[i, n]
        T = d0['tiles'][7]
        h = T['v'][0]['id']

        def broke(mod, name, when, what, tell):
            f = getattr(mod, name)
            setattr(mod, name, lambda *a, **k: boom() if when(*a, **k) else f(*a, **k))
            if log.exists():
                log.unlink()
            try:
                try:
                    d = plain(read(i, n))
                except Exception as e:  # noqa: BLE001
                    return check(False, 'B save %d %s, %s broken: the wardrobe opens' % (i, B.WHO[n], what), repr(e))
            finally:
                setattr(mod, name, f)
            m = d.get('missed') or []
            text = log.read_text('utf-8') if log.exists() else ''
            check(m and any(x[0].startswith(what) and "IndexError('list index out of range') [test_left_out.py" in x[1] for x in m) and all(x[1][:60] in text for x in m)
                  and ('wardrobe of %s, left out: ' % B.WHO[n].capitalize()) in text, 'B save %d %s, %s broken: named, with the place, in the answer and in the log' % (i, B.WHO[n], what), m[:2])
            check(tell(d), 'B save %d %s, %s broken: only that is missing' % (i, B.WHO[n], what), (len(d['tiles']), len(d0['tiles']), m[:2]))
        same = lambda d, *but: all(d.get(k) == v for k, v in d0.items() if k not in but)
        broke(B, '_by_slot', lambda t, *a: t['k'] == T['k'].split('@')[0], 'style ' + T['k'].split('@')[0],
              lambda d: T['k'] not in {x['k'] for x in d['tiles']} and [x for x in d0['tiles'] if x['k'].split('@')[0] != T['k'].split('@')[0]] == d['tiles'] and d['outfits'] == d0['outfits'])
        broke(B._Ctx, 'once', lambda *a: True, 'outfit ', lambda d: same(d, 'outfits') and [dict(o, once=0) for o in d['outfits']] == [dict(o, once=0) for o in d0['outfits']])
        broke(B._Ctx, 'loose', lambda *a: True, 'outfit ', lambda d: d['tiles'] == d0['tiles'] and [o['kits'] for o in d['outfits']] == [o['kits'] for o in d0['outfits']])
        broke(wear_now, 'read', lambda *a: True, 'worn', lambda d: same(d, 'wear') and d['wear']['problem'] == 'layout' and d['wear']['opens'] == d0['wear']['opens'])
        broke(wear_now, 'npc_cards', lambda *a: True, 'npc clothes', lambda d: d['npcw'] == [] and d['tiles'] == d0['tiles'])
        broke(wear_now, 'names', lambda *a: True, 'names', lambda d: same(d, 'wear') and d['wear']['names'] == {} and d['wear']['on'] == d0['wear']['on'])
        broke(anywear, 'opens', lambda *a: True, 'opens', lambda d: same(d, 'wear') and d['wear']['opens'] == [])
        broke(B.OC, 'vest', lambda *a: True, 'vests', lambda d: d['tips']['vest'] == [] and d['tiles'] == d0['tiles'])
        lab = next(v['name'] for x in d0['models'] for v in x['v'] if v['tone'])
        broke(ST, '_tone', lambda label, *a: label == lab, 'garment ', lambda d: 0 < len([v for x in d0['models'] for v in x['v']]) - len([v for x in d['models'] for v in x['v']]) < 60
              and len(d['tiles']) == len(d0['tiles']) and d['outfits'] == d0['outfits'])
        broke(ST.OE, '_whole', lambda ev, si, *a: si == -1, 'look ', lambda d: {x['kind'] for x in d['looks']} <= {'worn', 'saved'} and d['tiles'] == d0['tiles'] and d['outfits'] == d0['outfits'])
        check(plain(read(i, n)) == d0, 'B save %d %s: nothing broken any more, the answer is whole again' % (i, B.WHO[n]))
    # C
    m = []
    try:
        whereof.each(m, 'x', lambda: (_ for _ in ()).throw(money.SaveError('layout_changed')))
        check(False, 'C a refusal goes through')
    except money.SaveError as e:
        check(str(e) == 'layout_changed' and not m, 'C a refusal goes through as it is', m)
    home = os.path.expanduser('~')
    try:
        raise RuntimeError('cannot read %s' % os.path.join(home, 'no-such-folder', 'x.json'))
    except RuntimeError as e:
        s = whereof.say(e)
        check(os.path.basename(home) not in s and '~' in s and len(s) <= 290 and 'test_left_out.py:' in s, 'C no path of the Windows account in the words', s)
    try:
        json.loads('{' * 5 + 'x' * 900)
    except ValueError as e:
        check(len(whereof.say(e)) <= 290, 'C at most 290 characters', len(whereof.say(e)))
    check(whereof.say(ValueError('no way')) == "ValueError('no way')", 'C an error that never ran: its words', whereof.say(ValueError('no way')))
    check(whereof.each(m, 'fine', lambda: 5) == 5 and not m, 'C nothing wrong: the answer, and no note')
finally:
    app._find_slot, app.DATA = real['find'], real['data']
    shutil.rmtree(tmp, True)
print('test_left_out: %d passed, %d failed' % tuple(N))
sys.exit(1 if N[1] else 0)
