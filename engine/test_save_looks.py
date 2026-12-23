# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
"""Demon and Lord Demon (Characters, Trial, editor 2.1.21; save_looks.py), on real saves, read only: nothing is written back or sent.

  D  the data: tools/gen_save_looks.py --check gives save_looks_data.py again from the friend's save (when it is on this PC), and
     the data is only game data (kit ids, states, cache entries), the source's sha256 kept
  F  the friend's save reads as wearing them; written again on it, every look record with a face holds the same pieces as his
     (as sets: the writer puts them in its own order) but for pieces his base look record does not have (his own extras)
  L  the list: both are there, on the right character, kind monster, with clothes, not 'try'
  R  on about 20 real saves, each look: apply works, the save loads, read() names it with clothes, the same choice again changes
     nothing, the other character stays byte for byte, every look record with a face holds the look's pieces; "Back" with the
     kept copy gives the whole save back byte for byte
Run: python -I -B -X utf8 engine/test_save_looks.py [--friend <the save>]
"""
import hashlib
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import characters as C  # noqa: E402
import money  # noqa: E402
import save_looks  # noqa: E402
import save_looks_data as D  # noqa: E402
from sgx import charlooksdata as CD  # noqa: E402

PASS, FAIL = [], []
LOOKS = ((0, 'demon_save', 'Demon'), (1, 'lord_demon', 'Lord Demon'))


def check(ok, name, detail=''):
    (PASS if ok else FAIL).append(name)
    if not ok:
        print('FAIL', name, str(detail)[:300])


def kits(b, inv):
    s = C._state(C._section(b), inv)
    own = CD.OWN[C.WHO[inv]]
    return {k: {x for x in s['kits'][k] if x[0] not in own} for k in s['kits']}, s


def rebuilt(b):
    """The save as the editor writes it (as in test_characters.py: the zero padding at the end is the editor's own)."""
    ents, secs, gaps, head, tail = money._load(b)
    return money._rebuild(head, [list(e) for e in ents], secs, gaps, tail)


def saves(n=20):
    out, seen = [], set()
    places = sorted((HERE / 'testdata' / 'learn').glob('*.dat')) + sorted((Path.home() / 'Documents' / 'GTA VI Saves').rglob('SARC*'))
    for f in places:
        try:
            b = f.read_bytes()
            h = hashlib.sha256(b).hexdigest()
            if h in seen or b[:4] != b'JSAV' or not (C.game(b, 0) and C.game(b, 1)):
                continue
            if any(r['now'] != 'own' for r in C.read(b)):
                continue
        except Exception:
            continue
        seen.add(h)
        out.append((f.name, b))
        if len(out) >= n:
            break
    return out


def main():
    t0 = time.time()
    friend = None
    if '--friend' in sys.argv:
        friend = Path(sys.argv[sys.argv.index('--friend') + 1])
    else:
        x = Path.home() / 'Downloads' / 'SARC0013 (3)(1)'
        friend = x if x.is_file() else None
    print('D the data')
    for key, d in D.LOOKS.items():
        check(set(d) == {'who', 'name', 'aka', 'source', 'face', 'hair', 'body', 'worn', 'outfit', 'zone', 'after', 'looked', 'cache'},
              'D %s: only the look\'s game data' % key, sorted(d))
        check(set(d['cache']) == set(d['zone'] + d['after'] + d['looked']) and all(v.startswith('{') for v in d['cache'].values()),
              'D %s: a cache entry for each worn piece with one, nothing else' % key)
    if friend:
        src = friend.read_bytes()
        check(all(d['source'] == hashlib.sha256(src).hexdigest() for d in D.LOOKS.values()), 'D the data is of the friend\'s save (sha256)')
        r = subprocess.run([sys.executable, '-I', '-B', '-X', 'utf8', str(HERE.parent / 'tools' / 'gen_save_looks.py'), '--check',
                            '--look', 'lucia/demon_save=%s' % friend, '--look', 'jason/lord_demon=%s' % friend],
                           capture_output=True, text=True, timeout=300)
        check(r.returncode == 0 and 'same' in r.stdout, 'D tools/gen_save_looks.py --check: the same data again', r.stdout + r.stderr)
        print('F the friend\'s save')
        rows = C.read(src)
        check([(x['now'], x['clothes']) for x in rows] == [('demon_save', True), ('lord_demon', True)], 'F it reads as Demon and Lord Demon, with clothes', rows)
        for inv, look, _ in LOOKS:
            out, log = C.apply(src, [{'inv': inv, 'look': look, 'clothes': True}])
            (a, sa), (z, _) = kits(src, inv), kits(out, inv)
            base = a[int('3db5f65a', 16)] if int('3db5f65a', 16) in a else None
            extra = {k: a[k] - z.get(k, set()) for k in a}
            check(z.get(int('3db5f65a', 16)) == base and all(not (z.get(k, set()) - a[k]) for k in a)
                  and all(not ({x[0] for x in e} & {x[0] for x in base}) for e in extra.values()),
                  'F %s written on it: every record holds his pieces, but his own extras that are no part of his base look' % look,
                  {('%08x' % k): sorted(x[0] for x in e) for k, e in extra.items() if e})
    else:
        print('  SKIP F: the friend\'s save is not on this PC')
    print('L the list')
    lk = {(x['inv'], x['id']): x for x in C.looks()}
    for inv, look, name in LOOKS:
        x = lk.get((inv, look))
        check(x and x['name'] == name and x['kind'] == 'monster' and x['clothes'] and not x.get('try'), 'L %s on the list' % name, x)
    print('R real saves')
    ss = saves()
    check(len(ss) >= 10, 'R at least 10 saves with the own look on both', len(ss))
    for n, b in ss:
        for inv, look, name in LOOKS:
            copy = C.own(b, inv)
            try:
                out, log = C.apply(b, [{'inv': inv, 'look': look, 'clothes': True}])
            except Exception as e:
                check(False, 'R %s %s: put on' % (n, name), e)
                continue
            money._load(out)
            r = C.read(out)
            check(r[inv]['now'] == look and r[inv]['clothes'] and r[1 - inv] == C.read(b)[1 - inv], 'R %s %s: it reads as on, the other one as it was' % (n, name), r[inv]['now'])
            check(C.apply(out, [{'inv': inv, 'look': look, 'clothes': True}]) == (out, []), 'R %s %s: the same again changes nothing' % (n, name))
            z, _ = kits(out, inv)
            want = {tuple(x) for g in ('face', 'hair', 'body') for x in save_looks.preset('%s/%s' % (C.WHO[inv], look), D.LOOKS['%s/%s' % (C.WHO[inv], look)])[g]}
            check(want <= z[int('3db5f65a', 16)], 'R %s %s: the base look record holds all its pieces' % (n, name))
            if copy:
                back, _ = C.apply(out, [{'inv': inv, 'look': 'own', 'own': copy}])
                check(back == b or rebuilt(back) == rebuilt(b), 'R %s %s: Back with the kept copy gives the save back' % (n, name))
    print('test_save_looks: %d/%d passed   (%.0f s)' % (len(PASS), len(PASS) + len(FAIL), time.time() - t0))
    return 1 if FAIL else 0


if __name__ == '__main__':
    sys.exit(main())
