r"""Code pins for the engine tests (0.6.4, the owner: "the engine tests that fail now were already failing before this
update. so how to fix it?").

The older tests (test_lifecycle T13, test_no_key K8/W5, test_paid_by_content C1/C3, test_swap_repad C1, test_tail_check C,
test_garlic_wait code/A4) checked that their round changed nothing else: definitions "line for line" as in 0.3.1 or 0.3.2.
Every update since changed some of those definitions on purpose (each one with its own tests), so those pins could never
pass again. They now pin the same definitions, just as strictly, to the last published editor:

  BASE   backups\before-0.6.5\engine: 0.6.4 as published to the users and installed as the owner copy (2026-12-06)
  ROUND  what this update (0.6.5) changed there on purpose, line for line (the lines out and the lines in, stripped);
         anything else that differs from BASE is a change no test expects. 0.6.5 changed many definitions (the Save
         Garage port), so they are recorded by tools\pins_round.py in engine\test_pins_round.json after review:
         'round' (a changed definition, line for line, as here), 'new' (an added definition: the sha256 of its source)
         and 'module' (module-level code, line for line); ROUND below takes hand-written entries too

The 0.3.x behaviour controls (0.3.1's money.py and job_swap from backups\before-0.3.2) stay as they were.
Each next update: copy the published engine to backups\before-<next>\engine, point BASE there and empty ROUND.

  python -I engine/test_pins.py       prints what differs from BASE and checks that it is exactly ROUND
"""
import ast, difflib, hashlib, json, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
BASE = ROOT / 'backups' / 'before-0.8.3' / 'engine'
BASE_NAME = '0.8.2 (backups\\before-0.8.3)'   # 2026-12-08: moved from 0.7.0 to the published 0.8.2

ROUND = {}
ROUND_0_6_4 = {   # 0.6.4's round (BASE 0.6.3), kept for the record: those lines are BASE's now
    'app.py': {
        # the owner: "why am I getting double account like that on same user" (test_account_twins.py C, A)
        'ask_account': ([
            "JOB['choice'] = {'accounts': [{k: a.get(k) for k in ('owner', 'name', 'saved', 'new')} for a in accounts], 'default': default,",
        ], [
            '# 0.6.4, the owner: "why am I getting double account like that on same user". An account with saves of both GTA VI',
            '# versions (NA / EU and AU / NZ) has one entry per version, and the PS5 sends every save of the account chosen: the',
            '# choice lists the account once (its newest save first, build_accounts) with the versions it has.',
            'rows = {}',
            'for a in accounts:',
            "r = rows.setdefault(str(a['owner']).lower(), dict({k: a.get(k) for k in ('owner', 'name', 'saved', 'new')}, regions=[]))",
            "reg = REGIONS.get(a.get('title')) or a.get('title')",
            "if reg and reg not in r['regions']:",
            "r['regions'].append(reg)",
            "JOB['choice'] = {'accounts': list(rows.values()), 'default': default,",
        ]),
        # each account entry's GTA VI version for the page (test_account_twins.py P)
        'public_state': ([], [
            "for a in s.get('accounts') or []:   # 0.6.4: each entry's GTA VI version (one account can have saves of both)",
            'if isinstance(a, dict):',
            "a['region'] = REGIONS.get(a.get('title')) if a.get('title') else None",
        ]),
    },
    'money.py': {
        # a file too short for a section table is returned as it is (test_stamp_saved.py B; test_paid_by_content D, V)
        'stamp_saved': ([
            'except (SaveError, KeyError, IndexError, TypeError, ValueError):',
        ], [
            'except (SaveError, KeyError, IndexError, TypeError, ValueError, struct.error):   # 0.6.4: a file too short for a table',
        ]),
    },
}
# module-level names an update changes on purpose every time (test_api040 and test_whats_new pin their values)
RELEASE_NAMES = {'VERSION', 'WHATS_NEW'}
ROUND_FILE = HERE / 'test_pins_round.json'   # tools\pins_round.py: this update's changes against BASE, recorded after review


def _round_file():
    """test_pins_round.json when it was recorded against this BASE, else {} (a stale file pins nothing)."""
    try:
        d = json.loads(ROUND_FILE.read_text('utf-8'))
    except (OSError, ValueError):
        return {}
    return d if isinstance(d, dict) and d.get('base') == BASE_NAME else {}


_RF = _round_file()
for _f, _v in (_RF.get('round') or {}).items():
    for _k, (_o, _n) in _v.items():
        ROUND.setdefault(_f, {}).setdefault(_k, (list(_o), list(_n)))
NEW = {_f: dict(_v) for _f, _v in (_RF.get('new') or {}).items()}          # {module: {definition: sha256 of its source}}
MODULE = {_f: (list(_v[0]), list(_v[1])) for _f, _v in (_RF.get('module') or {}).items()}   # {module: (out, in)}


def defs(src):
    """{name: source} of the module's top-level functions and classes, and 'Class.method' of each class's functions."""
    out = {}
    for n in ast.parse(src).body:
        if isinstance(n, (ast.FunctionDef, ast.ClassDef)):
            out[n.name] = ast.get_source_segment(src, n)
            if isinstance(n, ast.ClassDef):
                for m in n.body:
                    if isinstance(m, ast.FunctionDef):
                        out[n.name + '.' + m.name] = ast.get_source_segment(src, m)
    return out


def module_code(src):
    """The module's other top-level statements (ast dumps), but for the assignments to RELEASE_NAMES."""
    def release(n):
        t = n.targets if isinstance(n, ast.Assign) else [n.target] if isinstance(n, (ast.AugAssign, ast.AnnAssign)) else []
        if any(isinstance(x, ast.Name) and x.id in RELEASE_NAMES for x in t):
            return True
        if isinstance(n, ast.Assign) and len(n.targets) == 1 and isinstance(n.targets[0], ast.Subscript):
            return getattr(n.targets[0].value, 'id', None) in RELEASE_NAMES       # WHATS_NEW['0.6.4'] = [...]
        return False
    return [ast.dump(n) for n in ast.parse(src).body if not isinstance(n, (ast.FunctionDef, ast.ClassDef)) and not release(n)]


def module_lines(src):
    """The source lines (stripped, blank ones left out) of the module's other top-level statements, but for the
    assignments to RELEASE_NAMES: the code module_code compares, as lines."""
    tree, out = ast.parse(src), []
    keep = set(map(ast.dump, (n for n in tree.body if not isinstance(n, (ast.FunctionDef, ast.ClassDef)))))
    want = set(module_code(src))
    for n in tree.body:
        if isinstance(n, (ast.FunctionDef, ast.ClassDef)) or ast.dump(n) not in want or ast.dump(n) not in keep:
            continue
        out += [x.strip() for x in (ast.get_source_segment(src, n) or '').splitlines() if x.strip()]
    return out


def _src(fname, base):
    return ((BASE if base else HERE) / fname).read_text('utf-8')


def _lines(diff, sign):
    return [x[1:].strip() for x in diff if x[:1] == sign and not x.startswith(('+++', '---'))]


def diff_of(fname, name):
    """(lines out, lines in) of one definition against BASE, stripped; None when it is not in both."""
    o, n = defs(_src(fname, True)).get(name), defs(_src(fname, False)).get(name)
    if o is None or n is None:
        return None
    d = list(difflib.unified_diff(o.splitlines(), n.splitlines(), lineterm='', n=0))
    return _lines(d, '-'), _lines(d, '+')


def drift(fname, names=None):
    """The definitions (of `names`, or all) that differ from BASE other than by exactly ROUND's lines, sorted; a name
    added or removed since BASE counts as differing."""
    o, n = defs(_src(fname, True)), defs(_src(fname, False))
    out = []
    for k in sorted(names if names is not None else set(o) | set(n)):
        if o.get(k) == n.get(k) and k in o:
            continue
        if k in ROUND.get(fname, {}) and k in o and k in n:
            want = ROUND[fname][k]
            if diff_of(fname, k) == (list(want[0]), list(want[1])):
                continue
        if k not in o and k in n and NEW.get(fname, {}).get(k) == hashlib.sha256(n[k].encode('utf-8')).hexdigest():
            continue                                  # added by this update, exactly as recorded
        out.append(k)
    return out


def changed(fname):
    """Every definition that differs from BASE at all (ROUND's included), sorted."""
    o, n = defs(_src(fname, True)), defs(_src(fname, False))
    return sorted(k for k in set(o) | set(n) if o.get(k) != n.get(k))


def module_same(fname):
    """The module-level code is BASE's (but for VERSION and WHATS_NEW), or differs from it by exactly this update's
    recorded lines (MODULE)."""
    o, n = _src(fname, True), _src(fname, False)
    if module_code(o) == module_code(n):
        return True
    if fname not in MODULE:
        return False
    d = list(difflib.unified_diff(module_lines(o), module_lines(n), lineterm='', n=0))
    return (_lines(d, '-'), _lines(d, '+')) == MODULE[fname]


def main():
    bad = []
    for f in sorted(p.name for p in HERE.glob('*.py') if not p.name.startswith('test_')):
        if not (BASE / f).is_file():
            bad.append('%s: not in %s' % (f, BASE_NAME))
            continue
        ch, dr = changed(f), drift(f)
        if ch or not module_same(f):
            print('%s: changed since %s: %s%s' % (f, BASE_NAME, ', '.join(ch) or '-', '' if module_same(f) else '; module code too'))
        if dr or not module_same(f):
            bad.append('%s: %s' % (f, ', '.join(dr) or 'module code'))
    for f, names in ROUND.items():
        for k in names:
            if k not in changed(f):
                bad.append('%s: ROUND pins %s, which is BASE\'s (take it out of ROUND)' % (f, k))
    if not _RF and ROUND_FILE.is_file():
        bad.append('%s was recorded against another BASE: run tools\\pins_round.py again' % ROUND_FILE.name)
    print('every difference from %s is ROUND\'s, line for line' % BASE_NAME if not bad else 'NOT IN ROUND: ' + '; '.join(bad))
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
