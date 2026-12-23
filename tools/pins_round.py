# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
r"""Record this update's engine changes for engine\test_pins.py (0.6.5): engine\test_pins_round.json.

  python -I tools\pins_round.py           writes it, and prints every changed definition (review that list first:
                                          each one must be a change this update made on purpose)

For each engine module (not the tests) against test_pins.BASE (the published engine):
  round   {module: {definition: [lines out, lines in]}}   a definition in both, changed (stripped lines, as test_pins)
  new     {module: {definition: sha256 of its source}}     a definition this update added
  module  {module: [lines out, lines in]}                  its module-level code (VERSION and WHATS_NEW left out)
A definition removed since BASE is refused (say so in test_pins.py by hand). Strict as an entry written by hand:
test_pins.drift flags any later line that is not exactly this.
"""
import difflib, hashlib, json, sys
from pathlib import Path

ENGINE = Path(__file__).resolve().parents[1] / 'engine'
sys.path.insert(0, str(ENGINE))
import test_pins as P  # noqa: E402


def main():
    out = {'base': P.BASE_NAME, 'round': {}, 'new': {}, 'module': {}}
    for f in sorted(p.name for p in ENGINE.glob('*.py') if not p.name.startswith('test_')):
        if not (P.BASE / f).is_file():
            if f in P.NEW_MODULES:               # recorded by hand in test_pins.py (its sha256): nothing to record here
                continue
            raise SystemExit('%s: a new module (not in %s): record it by hand (test_pins.NEW_MODULES)' % (f, P.BASE_NAME))
        o, n = P.defs(P._src(f, True)), P.defs(P._src(f, False))
        gone = sorted(set(o) - set(n) - set(P.GONE.get(f, ())))
        if gone:
            raise SystemExit('%s: removed since %s: %s (on purpose? name them in test_pins.GONE)' % (f, P.BASE_NAME, ', '.join(gone)))
        for k in sorted(set(n)):
            if k not in o:
                out['new'].setdefault(f, {})[k] = hashlib.sha256(n[k].encode('utf-8')).hexdigest()
            elif o[k] != n[k]:
                out['round'].setdefault(f, {})[k] = list(P.diff_of(f, k))
        mo, mn = P.module_lines(P._src(f, True)), P.module_lines(P._src(f, False))
        if mo != mn:
            d = list(difflib.unified_diff(mo, mn, lineterm='', n=0))
            out['module'][f] = [P._lines(d, '-'), P._lines(d, '+')]
    dst = ENGINE / 'test_pins_round.json'
    dst.write_text(json.dumps(out, indent=1, ensure_ascii=False) + '\n', encoding='utf-8')
    for part in ('round', 'new', 'module'):
        for f, v in out[part].items():
            print('%-7s %-18s %s' % (part, f, ', '.join(v) if isinstance(v, dict) else '%d out, %d in' % (len(v[0]), len(v[1]))))
    print('wrote', dst)


if __name__ == '__main__':
    main()
