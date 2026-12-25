# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
"""engine/drawings.py: the packed drawing records. No save is needed. Every group is opened once; every record is one line that starts with its own kit, parses as
the game's text and names at least one state; the records the editor had before (engine/npcwear_data.py, npcclothes_data.py) that are here too draw the same shapes; a
missing file, a broken group and a broken index are said plainly and never give half a record; one record comes back in a few milliseconds."""
import json
import os
import random
import re
import sys
import tempfile
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import drawings as D
import others_data

ok = bad = 0


def check(name, cond, more=''):
    global ok, bad
    ok, bad = ok + bool(cond), bad + (not cond)
    if not cond:
        print('FAIL', name, more)


def pairs(kv):
    return kv


def main():
    ks = sorted(D.kits(), key=lambda k: D._open()['at'][k])
    check('all here', len(ks) == 44335, len(ks))
    wrong, none, form, places = [], [], [], set()
    for n, k in enumerate(ks):
        r = D.record(k)
        if not r.startswith(b'{"$0x65121749":{"$data":"0x%s"}' % k.encode()) or b'\n' in r or not r.isascii():
            wrong.append(k)
        st = D.states(k)
        if not st or len(set(st)) != len(st):
            none.append(k)
        if n % 37 == 0:                                      # every 37th read as the game's text, with its keys as they stand
            o = dict(json.loads(r, object_pairs_hook=pairs))
            got = [dict(dict(x)['$0x3eaddcd7'])['$data'][2:] for x in o['$0xebacf18c']]
            if got != st or dict(o['$0xb53667be'])['$data'][2:] != (D.place(k) or '00000000') and D.place(k):
                form.append(k)
        places.add(D.place(k))
    check('each is its own kit, one clean line', not wrong, wrong[:3])
    check('each names its states once', not none, none[:3])
    check('the states and the place are the ones of the record', not form, form[:3])
    # (the left ear bars and left brow piercings are sold in the game's shops only: no record names their place)
    check('the places the page needs are named', set(D.PLACES) - places == {'3f69bb8e', 'c003799b'}, sorted(set(D.PLACES) - places))
    check('upper case and 0x are the same kit', D.record('0X' + ks[5].upper()) == D.record(ks[5]) and D.has('0x' + ks[5]))
    check('no kit, no record', D.record('zz') is None and D.record(None) is None and D.states('00000001') == [] and not D.has(''))
    import npcwear
    shape = re.compile(rb'"\$0x41acf8eb":\{"\$data":"0x([0-9a-fA-F]{16})"\}')
    same = [k for k in npcwear.PIECES if D.has(k)]
    diff = [k for k in same if {x.lower() for x in shape.findall(npcwear.records()[k])} != {x.lower() for x in shape.findall(D.record(k))}]
    check('the pieces of before draw the same shapes (%d of %d are here too)' % (len(same), len(npcwear.PIECES)), len(same) > 90 and not diff, diff[:6])
    D.reset()
    rnd, t = random.Random(7), time.perf_counter()
    for k in rnd.sample(ks, 60):
        D.record(k)
    each = (time.perf_counter() - t) / 60 * 1000
    check('a record in a few milliseconds (%.1f ms each, the first with the index)' % each, each < 40)
    check('few groups stay open', len(D._S['made']) <= D.KEEP)
    data = open(D.path(), 'rb').read()
    with tempfile.TemporaryDirectory() as d:
        old, others_data.FOLDER = others_data.FOLDER, d
        try:
            D.reset()
            n = len(others_data.MISSING)
            check('no file: nothing is known, no error', not D.has(ks[0]) and D.record(ks[0]) is None and D.kits() == frozenset() and len(others_data.MISSING) == n + 1)
            broken = bytearray(data)
            broken[-200] ^= 0x55
            open(D.path(), 'wb').write(broken)
            D.reset()
            try:
                for k in ks[-64:]:
                    D.record(k)
                check('a broken group is refused', False)
            except D.DrawingsError:
                check('a broken group is refused', True)
            check('the other groups still open', D.record(ks[0]) is not None)
            broken = bytearray(data)
            broken[60] ^= 0x55
            open(D.path(), 'wb').write(broken)
            D.reset()
            check('a broken index: nothing is known', D.kits() == frozenset())
        finally:
            others_data.FOLDER = old
            D.reset()
    check('and the real file again', len(D.kits()) == 44335)
    print('test_drawings: %d ok, %d failed' % (ok, bad))
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
