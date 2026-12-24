# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
"""2026-12-23 fast_spans.py answers exactly what Save Garage's featurelib.value_end and jsonedit.skip answer, only sooner; and a Prepare
pressed twice.
  A  every value of the sections of real saves (each start that members()/elements() give, down to the leaves): the same end, both scanners;
  B  any position (inside words, in the middle of numbers), cut and damaged texts, bytearrays, words JSON does not have (NaN), wrong
     strings, a second document behind the first: the same answer or the same error;
  C  the notes belong to one text: an edited text is read anew, only the last KEEP texts are kept, four threads at once agree;
  D  whole Prepares (money; another person with their clothes) made with and without it: the same bytes, and how long each took;
  E  app.patch_again: the very same Prepare asked for again while it runs is answered with its task; another one, or a later one, is not.
Saves are read from engine/testdata only and changed in memory. No network, no PS5.
Run: python -B -X utf8 engine/test_fast_spans.py [letters: only those parts, e.g. ABC]"""
import hashlib
import os
import random
import sys
import tempfile
import threading
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.stdout.reconfigure(errors='replace')
os.environ.setdefault('GSE_OFFLINE', '1')
import app  # noqa: E402
import fast_spans as S  # noqa: E402
import money  # noqa: E402
from sgx import featurelib as F, jsonedit as J  # noqa: E402

PASS, FAIL = [], []
OLD, OLD_SKIP = S.READ, S.SKIP
PARTS = (sys.argv[1] if len(sys.argv) > 1 else 'ABCDE').upper()


def check(ok, what, detail=''):
    (PASS if ok else FAIL).append(what)
    print(('PASS ' if ok else 'FAIL ') + what + ('' if ok else ' -- ' + str(detail)[:500]), flush=True)
    return bool(ok)


def saves(n=8):
    for root in (HERE / 'testdata' / 'learn', HERE.parents[3] / 'engine' / 'testdata' / 'learn'):      # (a worktree: the main folder's)
        got = sorted(root.glob('*.dat'))[:n] if root.is_dir() else []
        if got:
            return got
    return []


def said(fn, t, i):
    try:
        return fn(t, i)
    except Exception as e:                # (each has its own errors; a damaged string ends in an AttributeError)
        return type(e).__name__ + ':' + str(e)


def starts(t, i, out, deep=0):
    """Every value start in the value at i, by Save Garage's own members() and elements()."""
    out.append(i)
    if deep < 40 and t[i] in b'{[':
        for x in (F.members(t, i) if t[i] == 0x7b else F.elements(t, i)):
            starts(t, x[-2], out, deep + 1)
    return out


def part_a(texts):
    rnd, n, bad, badskip = random.Random(7), 0, [], []
    for t in texts[:24]:
        all_ = starts(t, 0, [])
        some = all_ if len(all_) < 4000 else rnd.sample(all_, 4000)
        rnd.shuffle(some)
        n += len(some)
        bad += [i for i in some if S.value_end(t, i) != OLD(t, i)]
        for i in rnd.sample(some, min(len(some), 1500)) + [0]:              # (Save Garage's own skip takes long for the big ones)
            if S.skip(t, i) != OLD_SKIP(t, i):
                badskip.append(i)
    check(n > 20000 and not bad, 'A %d values of real saves: the same end as Save Garage\'s own' % n, bad[:5])
    check(not badskip and all(x[1] for x in S._whole), 'A the same for jsonedit.skip, and it took every section for sound', badskip[:5])


def part_b(texts):
    rnd, n, bad, badskip, taken = random.Random(8), 0, [], [], 0
    for t in texts[:12]:
        part = t[:60000]                     # (cut off in the middle: a value that never ends)
        hurt = bytearray(part)
        for _ in range(40):
            hurt[rnd.randrange(len(hurt))] = rnd.choice(b'{}[]",\\0a')
        one = bytearray(t)                   # the whole section with one byte changed: often still sound
        one[rnd.randrange(len(one))] = rnd.choice(b'0123456789aE.-+ {}[]",:\\\x01\xff')
        for x in (part, bytes(hurt), bytearray(part[:9000]), bytes(one)):
            for i in [rnd.randrange(len(x)) for _ in range(100)] + [0, len(x) - 1]:
                n += 1
                if said(S.value_end, x, i) != said(OLD, x, i):
                    bad.append((i, said(S.value_end, x, i), said(OLD, x, i)))
                if said(S.skip, x, i) != said(OLD_SKIP, x, i):
                    badskip.append((i, said(S.skip, x, i), said(OLD_SKIP, x, i)))
    pad = b'"' + b'x' * S.SMALL + b'"'       # made to be long enough to be noted
    odd = [b'{"a":NaN,"p":%s}', b'{"a":[Infinity],"p":%s}', b'{"a":-Infinity,"p":%s}', b'{"a":"\\q","p":%s}', b'{"a":"\x01","p":%s}', b'{"a":"\\u12","p":%s}',
           b'{"a":01,"p":%s}', b'{"a":1.,"p":%s}', b'{"a":+1,"p":%s}', b'{"a":[1,],"p":%s}', b'{"a":{"b":1,},"p":%s}', b'{"a":[1 2],"p":%s}', b'{"p":%s} {"a":[1]}',
           b'{"p":%s}\0\0\0', b'  {"p":%s, "a" : [ 1 , { } ] }', b'[%s,[],{},[[]]]', b'{"a":"\xff","p":%s}', b'\xef\xbb\xbf{"p":%s}', b'{"a":[1},"p":%s]', b'{"a":tru,"p":%s}',
           b'{"a":"]","b":["}",{"c":"\\"]"}],"p":%s}', b'{"a":1e5,"b":[-0.5E-3],"p":%s}', b'{"p":%s,"p":[2]}', b'x{"p":%s}', b'%s', b'{"a":\x0c[1],"p":%s}', b'{a:[1],"p":%s}']
    for form in odd:
        t = form % pad
        S._whole, S._notes = (), ()
        for i in list(range(0, min(40, len(t)))) + list(range(max(0, len(t) - 30), len(t))):
            n += 1
            if said(S.value_end, t, i) != said(OLD, t, i):
                bad.append((form, i, said(S.value_end, t, i), said(OLD, t, i)))
            if said(S.skip, t, i) != said(OLD_SKIP, t, i):
                badskip.append((form, i, said(S.skip, t, i), said(OLD_SKIP, t, i)))
        taken += bool(S._whole and S._whole[0][1])
    check(not bad, 'B %d places in cut, damaged and changeable texts: the same answer, the same error' % n, bad[:3])
    check(not badskip, 'B the same for jsonedit.skip', badskip[:3])
    check(6 <= taken <= len(odd) - 10, 'B (of the %d made texts it noted %d, the others went to Save Garage\'s own)' % (len(odd), taken))


def part_c(texts):
    pad = b' ' * S.SMALL
    a, b = b'{"a":{"b":[1,2]},"c":"}"}' + pad, b'{"a":{"b":[1,22]},"c":"}"}' + pad
    check([S.value_end(a, 5), S.value_end(b, 5), S.skip(a, 5), S.skip(b, 5)] == [16, 17, 16, 17] and S.value_end(a, 0) == S.skip(a, 0) == len(a) - len(pad), 'C an edited text is read anew')
    for k in range(20):
        S.value_end(b'{"k":[%d]}' % k + pad, 0)
        S.skip(b'{"k":[%d]}' % k + pad, 0)
    check(len(S._notes) == len(S._whole) == S.KEEP, 'C only the last %d texts are kept' % S.KEEP, (len(S._notes), len(S._whole)))
    got, big = [], texts[0]
    at = starts(big, 0, [])[:3000]
    want = [OLD(big, i) for i in at]
    ws = [threading.Thread(target=lambda: got.append([[S.value_end(big, i) for i in at], [S.skip(big, i) for i in at]])) for _ in range(4)]
    [w.start() for w in ws], [w.join() for w in ws]
    check(len(got) == 4 and all(g == [want, want] for g in got), 'C four threads on one text agree')


def part_d(files):
    tmp = Path(tempfile.mkdtemp(prefix='fast_spans_'))
    app.DATA = tmp / 'data'
    app.DATA.mkdir()
    times = {'before': 0.0, 'now': 0.0}
    same, made = [], 0
    for k, p in enumerate(files[:3]):
        raw = p.read_bytes()
        d = tmp / ('s%d' % k)
        d.mkdir()
        (d / 'SARC0001').write_bytes(raw)
        items = app.scan_save(raw, app.money_policy())['items']
        slot = {'file': 'sdimg_SAVEDATASARC0001', 'inner': 'SARC0001', 'dir': str(d), 'account': 'acc', 'items': items, 'changes': [], 'modified': False, 'locked': False}
        app.STATE.update(session=str(tmp / 'none'), slots=[slot])
        cash = next((i for i in items if i['kind'] in ('cash', 'bank')), None)     # (one of the saves has no money row)
        rows = [[{'src': cash.get('src', 'inv'), 'inv': cash['inv'], 'idx': cash['idx'], 'value': cash['value'], 'newValue': cash['value'] + 5000}]] if cash else []
        rows += [[{'src': 'characters', 'inv': inv, 'idx': 0, 'value': 0, 'newValue': 1, 'now': 'own', 'look': look, 'clothes': True}] for inv, look in ((0, 'mandy'), (1, 'viper'))]
        for changes in rows:
            out = []
            for name, fns in (('', (S.value_end, S.skip)), ('before', (OLD, OLD_SKIP)), ('now', (S.value_end, S.skip))):      # (the first one loads the lists)
                (F.value_end, J.skip), app.QUIET.on = fns, True
                t = time.perf_counter()
                try:
                    out.append(hashlib.sha256(app.job_patch(slot['file'], [dict(c) for c in changes], check='made')).hexdigest())
                except app.Fail as e:
                    out.append('Fail ' + e.code)
                finally:
                    F.value_end, J.skip, app.QUIET.on = S.value_end, S.skip, False
                if name:
                    times[name] += time.perf_counter() - t
            same.append(len(set(out)) == 1)
            made += not out[0].startswith('Fail')
    check(all(same) and made >= 5, 'D %d Prepares on %d saves: the same bytes with and without it' % (made, len(files[:3])), same)
    check(times['now'] < times['before'] * .7, 'D faster: %.1f s now, %.1f s before' % (times['now'], times['before']))


def part_e():
    gate, body = threading.Event(), {'slot': 'x', 'changes': [{'src': 'inv', 'newValue': 2}]}
    try:
        app.kill_proc = lambda: None
        job = app.patch_job(body, lambda: gate.wait(20))
        check(app.patch_again({'changes': [{'newValue': 2, 'src': 'inv'}], 'slot': 'x'}) == job, 'E the same Prepare again while it runs: its own task, no error')
        check(app.patch_again({'slot': 'x', 'changes': []}) is None, 'E another Prepare meanwhile: not taken for it')
        app.CANCEL.set()
        check(app.patch_again(body) is None, 'E one that is being cancelled is not handed out again')
        app.CANCEL.clear()
        try:
            app.patch_job({'slot': 'y'}, lambda: None)
            busy = ''
        except app.Fail as e:
            busy = e.code
        check(busy == 'busy' and app.JOB['id'] == job, 'E and it is still refused as busy', busy)
    finally:
        gate.set()
    for _ in range(100):
        if app.JOB['status'] != 'running':
            break
        time.sleep(.05)
    check(app.patch_again(body) is None, 'E once it is done, the same Prepare is a new one')


def main():
    t0, files = time.time(), saves()
    check(F.value_end is S.value_end and J.skip is S.skip, 'app puts both in the scanners\' places')
    check(len(files) >= 5, 'the test saves are here', files)
    texts = []
    for p in files:
        secs = money._load(p.read_bytes())
        secs = [bytes(x) for x in (secs.values() if isinstance(secs, dict) else secs[0].values() if isinstance(secs, tuple) and isinstance(secs[0], dict) else [])
                if isinstance(x, (bytes, bytearray))]
        texts += [x for x in secs if x[:1] == b'{']
    if not texts:                            # money._load's shape changed: the sections as the readers take them
        import characters
        texts = [bytes(characters._section(p.read_bytes())) for p in files]
    print('   ', len(files), 'saves,', len(texts), 'sections,', sum(map(len, texts)) // 1024, 'KB')
    if 'A' in PARTS:
        part_a(texts)
    if 'B' in PARTS:
        part_b(texts)
    if 'C' in PARTS:
        part_c(texts)
    if 'D' in PARTS:
        part_d(files)
    if 'E' in PARTS:
        part_e()
    print('%d ok, %d failed, %.0f s' % (len(PASS), len(FAIL), time.time() - t0))
    return 1 if FAIL else 0


if __name__ == '__main__':
    sys.exit(main())
