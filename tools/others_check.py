# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
"""Same data before and after (2026-12-23, 2.2.0): the lists of others moved from Python modules into engine/others/*.json
(engine/others_data.py). This compares, object by object and type by type, every name of each module as a commit of git had it
(the module still held the list there) with what the module gives now from its JSON file.

  python -I -X utf8 tools/others_check.py <commit>      e.g. b942b310 (the last commit before the move)

Exit code 0 when every name is exactly the same (a tuple stays a tuple, a frozenset a frozenset, 1 never becomes 1.0 or True)."""
import os, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'engine'))
import others_data as O  # noqa: E402


def same(a, b, where, bad):
    if type(a) is not type(b):
        bad.append('%s: %s became %s' % (where, type(a).__name__, type(b).__name__)); return
    if isinstance(a, dict):
        if list(a) != list(b):
            bad.append('%s: other keys or another order' % where); return
        for k in a:
            same(a[k], b[k], '%s[%r]' % (where, k), bad)
            if len(bad) > 20: return
    elif isinstance(a, (list, tuple)):
        if len(a) != len(b):
            bad.append('%s: %d items became %d' % (where, len(a), len(b))); return
        for i, (x, y) in enumerate(zip(a, b)):
            same(x, y, '%s[%d]' % (where, i), bad)
            if len(bad) > 20: return
    elif isinstance(a, (set, frozenset)):
        if a != b or sorted(map(repr, a)) != sorted(map(repr, b)):
            bad.append('%s: other members' % where)
    elif a != b or repr(a) != repr(b):
        bad.append('%s: %r became %r' % (where, a, b))


def main(rev):
    fails = 0
    for mod, (name, names) in O.LISTS.items():
        old = subprocess.run(['git', '-C', ROOT, 'show', '%s:engine/%s.py' % (rev, mod)], capture_output=True, check=True).stdout.decode('utf-8')
        ns = {}
        exec(compile(old, mod, 'exec'), ns)
        new = __import__(mod)
        bad = []
        for k in names:
            same(ns[k], getattr(new, k), '%s.%s' % (mod, k), bad)
        extra = sorted(k for k in ns if k.isupper() and k not in names and not hasattr(new, k))
        if extra:
            bad.append('%s: names lost: %s' % (mod, extra))
        print('%-16s %-5s %d names, %s' % (mod, 'same' if not bad else 'DIFF', len(names), name + '.json'))
        for b in bad[:20]:
            print('    ' + b)
        fails += bool(bad)
    if O.MISSING:
        print('missing files:', O.MISSING); fails += 1
    return 1 if fails else 0


if __name__ == '__main__':
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    sys.exit(main(sys.argv[1]))
