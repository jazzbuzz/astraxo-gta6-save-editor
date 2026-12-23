# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
r"""Offline test of money.stamp_saved (0.6.0 Trial, the owner: "which one is the one I just updated? make it easy"; 0.6.4: a
file too short for a section table is returned as it is, it no longer raises struct.error).

  python -I engine/test_stamp_saved.py [<editor data folder> ...]

  B  bytes that are not a save (empty, "JSAV" alone, "JSAV edited", a table that points past the end, another magic):
     returned as they are, with None, never an error
  R  up to 40 distinct saves on this PC (the sessions' dec folders; only read): the same length, only the 10 digits of
     the save's own saved-at time differ, reading it back gives the time written, every other section byte for byte;
     stamping again with the same time gives the same bytes; a time that is not 10 digits long leaves the save as it is

No PS5, no LAN, no GarlicSaves; nothing is written. Printed: counts only, never a user, a path or a save's name.
Not part of the build (build_editor.ps1 leaves engine/test_*.py out of its snapshot).
"""
import hashlib, json, struct, sys, time
from pathlib import Path

sys.dont_write_bytecode = True
sys.stdout.reconfigure(errors='replace')
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import money

PASSED, FAILED, SKIPPED = [], [], []
T0 = time.monotonic()
WHEN = 1767225600            # 2026-01-01 00:00 UTC, 10 digits


def check(ok, name, detail=''):
    (PASSED if ok else FAILED).append(name)
    if not ok:
        print('    FAIL ' + name + ('' if detail == '' else '  --  ' + str(detail)[:400]), flush=True)
    return ok


def skip(name, why):
    SKIPPED.append(name)
    print('    SKIP %s: %s' % (name, why), flush=True)


def outcome(fn, *a):
    try:
        return 'ok', fn(*a)
    except Exception as e:                          # the check names what was raised
        return 'raised ' + type(e).__name__, None


def saved_at(b):
    ents, secs, *_ = money._load(b)
    j = json.loads(secs[money._sec(ents, money.SEC_SPAWN)])
    for k in money.SPAWN_TIME:
        j = j[k]
    return j


def t_not_saves():
    table = bytearray(b'JSAV' + bytes(12))
    struct.pack_into('<II', table, 8, 1, 0)         # one section, but no room for its 20-byte entry
    for lab, b in (('empty', b''), ('"JSAV" alone', b'JSAV'), ('"JSAV edited"', b'JSAV edited'),
                   ('a table past the end', bytes(table)), ('another magic', b'XXXX' + bytes(60))):
        k, r = outcome(money.stamp_saved, b, WHEN)
        check(k == 'ok' and r == (b, None), 'B %s: returned as it is, with None (no error)' % lab, (k, r and r[1]))


def real_saves(folders):
    seen, out = set(), []
    for data in folders:
        for f in sorted(data.glob('consoles/*/sessions/*/dec/*/*')):
            if not f.is_file() or not (f.name.startswith('SARC') or f.name == 'memory.dat'):
                continue
            try:
                b = f.read_bytes()
            except OSError:
                continue
            h = hashlib.sha256(b).hexdigest()
            if b[:4] == b'JSAV' and h not in seen:
                seen.add(h)
                out.append(b)
            if len(out) >= 40:
                return out
    return out


def t_real(saves):
    print('  %d distinct saves on this PC' % len(saves), flush=True)
    if not saves:
        skip('R', 'no save on this PC')
        return
    stamped = same = 0
    for n, b in enumerate(saves):
        lab = 'save %d' % (n + 1)
        k, old = outcome(saved_at, b)
        out, when = money.stamp_saved(b, WHEN)
        if k != 'ok' or not (isinstance(old, int) and len(str(old)) == 10):
            same += 1
            check(out == b and when is None, 'R %s: no 10-digit saved-at time: returned as it is' % lab)
            continue
        stamped += 1
        diff = [i for i, (x, y) in enumerate(zip(b, out)) if x != y]
        check(when == WHEN and len(out) == len(b) and 0 < len(diff) <= 10 and diff[-1] - diff[0] < 10,
              'R %s: the same length, only the 10 digits of the saved-at time differ' % lab, (when, len(out) - len(b), len(diff)))
        check(saved_at(out) == WHEN, 'R %s: read back, the saved-at time is the one written' % lab)
        e1, s1, *_ = money._load(b)
        e2, s2, *_ = money._load(out)
        i = money._sec(e1, money.SEC_SPAWN)
        check([x[0] for x in e1] == [x[0] for x in e2] and all(x == y for j, (x, y) in enumerate(zip(s1, s2)) if j != i),
              'R %s: every other section byte for byte' % lab)
        check(money.stamp_saved(out, WHEN) == (out, WHEN), 'R %s: stamping again with the same time: the same bytes' % lab)
        check(money.stamp_saved(b, 123456789) == (b, None) and money.stamp_saved(b, 12345678901) == (b, None),
              'R %s: a time of 9 or 11 digits leaves the save as it is' % lab)
    print('  %d stamped, %d without a 10-digit saved-at time' % (stamped, same), flush=True)


def main():
    folders = [Path(a) for a in sys.argv[1:]] or [Path.home() / 'GTA6SaveEditor', HERE.parent / 'data']
    for name, fn in (('B not saves', t_not_saves), ('R real saves', lambda: t_real(real_saves(folders)))):
        print('---- ' + name, flush=True)
        fn()
    print('%d/%d passed, %d skipped (%.0f s)' % (len(PASSED), len(PASSED) + len(FAILED), len(SKIPPED), time.monotonic() - T0))
    sys.exit(1 if FAILED else 0)


if __name__ == '__main__':
    main()
