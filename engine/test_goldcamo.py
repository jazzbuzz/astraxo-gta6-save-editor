# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
"""engine/neon_goldcamo.py (0.5.0 trials): "Gold plating + camo unlocked", and clothes the editor adds shown in game.
Run: python test_goldcamo.py

  A read      the test saves list the 6 ids (3 gold, 3 camo); read() says locked / open as their states are
  B apply     every listed id lacking a bit of 15 gets state | 15 (higher bits kept); every other section byte for byte the
              same; the changed sections parse to the old ones with only those states changed; a second apply: no change
  C set_owned ids in no list are left alone; nothing to do -> the same bytes; a damaged list -> GoldCamoError, no bytes
  D money     scan has the goldcamo row (0 before, 1 after); patch with newValue 1 writes it (log 'goldcamo', trial);
              newValue 0 writes nothing for it; a bad newValue is stale_item
  E clothes   clothes_shown: no garment added -> no change; garments owned only in the new bytes get | 15, nothing else
Safety: read only. The test saves in testdata/outfits are read into memory; nothing is written anywhere."""
import json, os, sys, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True
sys.stdout.reconfigure(errors='replace')
import money as M  # noqa: E402
import neon_goldcamo as G  # noqa: E402
import neon_variants as NV  # noqa: E402

PASSED, FAILED = [], []
DATA = HERE.parent / 'testdata' / 'outfits'


def check(ok, name, detail=''):
    (PASSED if ok else FAILED).append(name)
    if not ok:
        print('    FAIL', name, ('-- ' + str(detail)[:300]) if detail != '' else '', flush=True)


def lists(b):
    ents, secs, *_ = M._load(b)
    return NV._lists(ents, secs)


def same_but(old, new, raised):
    """Every section byte for byte the same except the unlock-list sections holding `raised` ({id: new state}); those
    parse to the old JSON with exactly these states changed. The head (16 bytes) and the gaps stay."""
    eo, so, go, ho, _ = M._load(old)
    en, sn, gn, hn, _ = M._load(new)
    if [e[0] for e in eo] != [e[0] for e in en] or go != gn or old[:16] != new[:16]:
        return False
    lo = NV._lists(eo, so)
    per = {}
    for k, v in raised.items():
        n, pos, _ = lo[k]
        per.setdefault(n, []).append((pos, v))
    for n, (a, c) in enumerate(zip(so, sn)):
        if n not in per:
            if a != c:
                return False
            continue
        exp = json.loads(a)
        data = exp[NV.CODE]['$0x%08x' % eo[n][0]][NV.K_STATES]['$data']
        for pos, v in per[n]:
            data[pos] = v
        if json.loads(c) != exp:
            return False
    return True


def main():
    t0 = time.time()
    saves = {p.name: p.read_bytes() for p in sorted(DATA.glob('save*.dat'))}
    check(len(saves) >= 3, 'the outfit test saves are there (%d)' % len(saves))
    for name, b in saves.items():
        # ---------------- A. read
        L = lists(b)
        listed = [k for k in G.IDS if k in L]
        r = G.read(b)
        low = [k for k in listed if L[k][2] | 15 != L[k][2]]
        check(len(listed) == 6 and r['listed'] == 6, 'A %s: all 6 ids (3 gold, 3 camo) are in the unlock lists' % name, r)
        check(r['state'] == ('locked' if low else 'open') and r['gold'] == ['%08x' % k for k in G.GOLD if k in low]
              and r['camo'] == ['%08x' % k for k in G.CAMO if k in low], 'A %s: read() %s, %d below 15' % (name, r['state'], len(low)), r)
        # ---------------- B. apply
        out, log = G.apply(b)
        L2 = lists(out)
        want = {k: L[k][2] | 15 for k in low}
        check(set(L2) == set(L) and all(L2[k][:2] == L[k][:2] for k in L) and all(L2[k][2] == want.get(k, L[k][2]) for k in L),
              'B %s: the %d low ids are now state | 15; every other id, position and state as it was' % (name, len(low)))
        check(same_but(b, out, want), 'B %s: only those states changed; every other section byte for byte the same' % name)
        check(sorted(log, key=lambda x: x['id']) == sorted(({'id': '%08x' % k, 'from': L[k][2], 'to': want[k]} for k in low), key=lambda x: x['id']),
              'B %s: the log names each change (id, from, to)' % name, log)
        out2, log2 = G.apply(out)
        check(out2 == out and log2 == [] and G.read(out)['state'] == 'open', 'B %s: a second apply changes nothing; read() says open' % name)
        # ---------------- D. through money.scan / money.patch
        row = [x for x in M.scan(b)['items'] if x.get('kind') == 'goldcamo']
        row2 = [x for x in M.scan(out)['items'] if x.get('kind') == 'goldcamo']
        check(len(row) == 1 and row[0]['value'] == (0 if low else 1) and row[0]['max'] == 1 and row[0]['gold'] == len(r['gold'])
              and row[0]['camo'] == len(r['camo']) and len(row2) == 1 and row2[0]['value'] == 1,
              'D %s: scan has one goldcamo row (value %d), 1 after apply' % (name, 0 if low else 1), (row, row2))
        if low:
            pb, plog = M.patch(b, [{'src': 'goldcamo', 'inv': 0, 'idx': 0, 'value': 0, 'newValue': 1}])
            gl = [x for x in plog if x['what'] == 'goldcamo']
            check(lists(pb) == L2 and len(gl) == 1 and gl[0]['trial'] is True and gl[0]['changes'] == log,
                  'D %s: money.patch newValue 1 -> the same unlock states as apply; logged once as a trial' % name)
            try:
                M.patch(b, [{'src': 'goldcamo', 'inv': 0, 'idx': 0, 'value': 0, 'newValue': 2}])
                ok = False
            except M.SaveError as e:
                ok = str(e) == 'stale_item'
            check(ok, 'D %s: newValue 2 is refused (stale_item)' % name)
        # ---------------- E. clothes_shown
        same, slog = G.clothes_shown(b, b)
        check(same == b and slog == [], 'E %s: no garment added -> clothes_shown changes nothing' % name)
    # ---------------- C. set_owned edges (on the first save)
    name, b = next(iter(saves.items()))
    L = lists(b)
    free = next(k for k in range(1, 1 << 20) if k not in L)
    out, log = G.set_owned(b, [free])
    check(out == b and log == [], 'C an id in no list is left alone: the same bytes, no log')
    done, _ = G.apply(b)
    out, log = G.set_owned(done, G.IDS)
    check(out == done and log == [], 'C nothing left to raise: the same bytes')
    hi = next((k for k in L if L[k][2] not in (0, 15) and L[k][2] | 15 != L[k][2]), None)
    if hi is not None:
        out, log = G.set_owned(b, [hi])
        check(lists(out)[hi][2] == L[hi][2] | 15 and log == [{'id': '%08x' % hi, 'from': L[hi][2], 'to': L[hi][2] | 15}],
              'C higher bits are kept: %d -> %d' % (L[hi][2], L[hi][2] | 15))
    ents, secs, gaps, head, tail = M._load(b)
    n = L[G.GOLD[0]][0]
    a, z = NV._span(secs[n], NV.P_STATES)
    broken = list(secs)
    broken[n] = secs[n][:a] + b','.join(secs[n][a:z].split(b',')[1:]) + secs[n][z:]     # valid JSON, one state short of the ids
    bad = M._rebuild(head, [list(e) for e in ents], broken, gaps, tail)
    try:
        G.apply(bad)
        ok = False
    except G.GoldCamoError:
        ok = True
    except M.SaveError:
        ok = True
    check(ok and G.read(bad)['state'] == 'layout', 'C a damaged unlock list: apply refused (no bytes returned); read() says layout')
    # garments owned only in the new bytes get | 15 (a synthetic "add": the owned set of one character grows)
    gave = None
    for name, b in saves.items():
        oc = G.owned_clothes(b)
        L = lists(b)
        for nth, items in oc.items():
            cand = next((k for k in sorted(items) if k in L and L[k][2] | 15 != L[k][2]), None)
            if cand is not None:
                gave = (name, b, nth, cand)
                break
        if gave:
            break
    if gave:
        name, b, nth, cand = gave
        real = G.owned_clothes
        try:          # "before" without that garment: clothes_shown sees it as added by the patch
            G.owned_clothes = lambda x, _r=real, _b=b: {k: (v - {cand} if (x is _b and k == nth) else v) for k, v in _r(x).items()}
            out, slog = G.clothes_shown(b, bytes(bytearray(b)))      # a copy of its own (b[:] would be b itself)
        finally:
            G.owned_clothes = real
        L = lists(b)
        check(slog == [{'id': '%08x' % cand, 'from': L[cand][2], 'to': L[cand][2] | 15}] and same_but(b, out, {cand: L[cand][2] | 15}),
              'E %s: a garment owned only after the patch gets | 15 (%d -> %d), nothing else' % (name, L[cand][2], L[cand][2] | 15), slog)
    else:
        check(False, 'E a test save owns a garment whose unlock state is below 15')
    print('PASS %d, FAIL %d (%d s)' % (len(PASSED), len(FAILED), time.time() - t0))
    return 1 if FAILED else 0


if __name__ == '__main__':
    sys.exit(main())
