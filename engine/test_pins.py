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
BASE = ROOT / 'backups' / 'before-0.8.7' / 'engine'
BASE_NAME = '0.8.6 (backups\\before-0.8.7)'   # 2026-12-09: moved to the published 0.8.6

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
# Modules this update added (not in BASE), written by hand after review: {file: sha256 of its bytes}. Just as strict as
# ROUND: a module that is not in BASE and not here, or whose bytes differ from the hash here, is a difference no test
# expects. tools\pins_round.py leaves a module named here alone. Each next update (BASE moved): empty it.
NEW_MODULES = {
    # 2026-12-11 Trial: money that shops can spend: what the game keeps where, and the one writer of every money change. Calls
    # Save Garage's money module (engine/sgx). Its own tests: engine/test_bank.py
    'bank.py': '4bc83400cfd5bce37cf3270bc7ed5efe7a62369d5811237f9aafc955a3123fa4',
    # 2026-12-11, 0.9.1: is IPv6 on for the PS5's network adapter, and the button that turns it on (Windows asks the user).
    # Its own tests: engine/test_ipv6.py
    'ipv6.py': '26b2bbd77bc0b1cff76bf68eb4f0822afe8a545f9979083c3e54d00a00810b4e',
    # 2026-12-10 Trial: the editor's side of the exploration pack (engine/contrib, by Whiteshark): rows for money.scan and
    # the checked apply for money.patch. Its own tests: engine/test_explore_trials.py
    # 2026-12-11 (engine/sgx is all of Save Garage 1.57.0): the scan gate it asks for stays ours, story plus Wyman
    # (money.SCAN_GATE); 1.57.0's default opens on the story alone
    'explore_trials.py':'f77dbc4fe3147051b5eacea7e57e120490ce3a5cc5d12a5f964d863d5fd89441',
    # 2026-12-10 Trial: the owner build's clothes pictures from savegarage.dev. Its own tests: engine/test_sgpics.py
    'sgpics.py': '6f8a45b18485d79c60f30a20de1ceb70ff40e0361fc6f2638358cb0ffedcbaed',
    # 2026-12-10 Trial: Save Garage's Completion tab (engine/sgx does the writing). Its own tests: engine/test_completion.py
    # 2026-12-11 (1.57.0): no Apply again for the stunt ticks, the range rewards and Bret (NOT_AGAIN); the scan gate of its
    # collectibles check stays story plus Wyman (money.SCAN_GATE)
    'completion.py':'fe1b8bef610c7ffd846e49b7a17165f4c6c8e610bbb139b70f2a9fcffd51d717',
    # 2026-12-10 Inspect save (the owner's idea; read only): what a save holds, for its page and "Copy as text".
    # Reviewed twice (second check: safe to add). Its own tests: engine/test_inspect_save.py
    # 2026-12-11: a rim is shown by the game's own name, ours behind it; BuckMe's pending money and the bed stash by name
    # (engine/bank.py), an empty one is not listed; a bank without a money row (bank.py's 'empty' row) is still no row
    # here: not known while its last ledger record has money
    'inspect_save.py': '095162463f5c8e3ec0cf3b0296bc92d79be68b415945f0f97b233543a9da69c5',
    # 2026-12-10 Trial: Outfit studio (the owner's wish). outfit_studio.py only reads (the page's lists and rules);
    # stage3d.py is the guarded pass-through to savegarage.dev for the 3D models (security review, then a review of
    # the whole feature, fixes made). Their own tests: engine/test_outfit_studio.py, engine/test_stage3d.py
    # 2026-12-11: both as they are after the review of 0.8.9 (hideout watches in the studio data; one deadline for a
    # download, the manifest read outside the lock, models of another kind dropped), each fix reviewed twice
    # 2026-12-11 Trial: the new Outfit editor's data (read only: styles with colours, categories, all 11 outfits). Its own
    # tests: engine/test_outfit_builder.py
    # 2026-12-11 (Trial, 1.57.0): no colour no console has shown on the character (neon_outfits.not_shown) or that 1.57.0
    # no longer offers (tryonpieces.NOT_SHOWN); a piece gets only the ways 1.57.0's check takes for it
    # 2026-12-12: a colour a save keeps at another wardrobe slot (the armour vest in a locker) is a tile of its own at that
    # slot (_by_slot; test_outfit_builder B and H); faster first answer: the ways check only where there is a choice, and
    # the save's outfits read once for outfit_studio's part and ours (test_outfit_builder F)
    'outfit_builder.py':'468a492afaec5e5783f572f09df228aabed287aed6e82eb36122fdb0443ca454',
    # 2026-12-11 (Trial): outfit_studio.py also lists the story looks, the modded ones and the costumes of the Outfits page
    # (kinds 'story', 'modded', 'costume', the group of a story look); 'also' on a look: the numbers with the same clothes
    # 2026-12-11 (Trial, 1.57.0): a ready look leaves out the owner-only pieces the character does not own ('leftOut')
    # 2026-12-12: studio() and build() take the caller's OE.read of the save (r), so outfit_builder reads it once
    'outfit_studio.py':'c46ab63354dd94992a50e17476639130630bebb1a667eeb4f1b137b76bd4ca34',
    'stage3d.py': '4e9c81ac9c921e279c9c771b5a85b35ec2a0e7890a5dfc7e8828cf48921493f7',
    # 0.8.9 cars: which part fits which slot, its name and its shop item (data: neon/car_parts.json). Its own tests:
    # engine/test_car_parts.py
    # 2026-12-11: a car may name more than one shared list of parts, the game's names (parts, rims), one name once in a list
    'car_parts.py': 'ef09cfcde0008bf9a1efe9828f9325987bcccbe913fc51a4ccdae3660bbb0edc',
    # 2026-12-10 Trial: trophies by name (the list and the writers for 11 of them). Its own tests: engine/test_trophies.py
    # 2026-12-12: _finished: a trophy the editor can set is done only when its progress is (the save's mark alone is not);
    # the Platinum only when the 54 are marked and those 11 are done
    'trophies.py': '67f8ec6dc2dd557378d07a270ec0d3f5ddc435e9fd4b4bfe14149ad77d1f0ca6',
    # 2026-12-11 Trial: car parts codes (the owner, 2026-12-11). partscode.py reads and makes Save Garage's SGP1, SGP2 and SGP3
    # codes and says which parts go on which car of the open save; sharefiles.py reads its files with several outfits or
    # cars. Both write nothing: parts go into a save through the Car Studio's own writer. Their own tests:
    # engine/test_parts_codes.py, engine/test_share_files.py
    # 2026-12-11 (engine/sgx is 1.57.0, whose outfitshare.encode writes SG2): sharefiles.py, sharecodes.py and lookcodes.py
    # make the long outfit code with its encode_sg1, as before; vehiclecode.py: 1.57.0's standoutdata holds its new build
    # (the SGV1 writer still leaves it out), and the upgrades' words are no model's own body part, as in 1.57.0
    'partscode.py':'16fa61336b3912c61027b880833ede720f4802306592ebfc2f5d2a0844a99ac8',
    'sharefiles.py': 'b61629258a06d52041605cc87109a2185148c850cc580f0da0c8e0475b532b17',
    # 0.8.9 Trial: share codes (the owner, 2026-12-10). sharecodes.py reads pasted SG1/SGV1 codes and makes the code of an
    # outfit or car of the open save (writes nothing); vehiclecode.py is a modified part of Save Garage 1.56.0's
    # vehicleshare.py (NotHGM, GPL-3.0). Their own tests: engine/test_share_codes.py
    # 2026-12-11: sharecodes.read hands a text with a parts code (and no car or outfit code) to partscode.py
    # 2026-12-11: both read (and make) the short SG2 and SGV2 codes of Save Garage 1.57.0 too; the checks a code goes
    # through and every answer for a long code stay as they were. Their tests: engine/test_share_short.py
    # 2026-12-11, the review of the Share codes tab: a text with several codes gives the first that can be read and says how
    # many others there are ('others'); a made code says who can't add it: 'mayRefuse' (outfit), 'pickWhy' and 'saveGarage'
    # (car). The checks a code goes through stay as they were. Same test file
    # 2026-12-12 Trial, in the owner's build only (merged_on): MERGED CARS. A car of its model with a few body parts of
    # other cars (made by merging in the game) keeps its pick; partsCheck.merged counts them. Same test files
    'sharecodes.py': 'e646ec5bbed6a48d64840180244610ea9ea192b0f98b0eb46617829b61a6e357',
    'vehiclecode.py': '0e5cc98b357fce8476891a56c7f4a971dfe7840b943ba9c39f16c78fdf39bd1c',
    # 2026-12-10 Trial, in the owner's build only: Play as Mandy. play_as.py writes the look into Lucia's entry of
    # PlayerAppearance and checks the result before it returns it; play_as_looks.py is its data (tools/gen_play_as.py
    # makes it from the two community saves). Reviewed four times, fixes made. Their own tests: engine/test_play_as.py
    'play_as.py': '3ff3dd9edfb791a08eae180a3eb53bf3ccf9f9a334b93e6afc5a15dc070e5f6c',
    'play_as_looks.py': '04c964469bf210259c7f055986f7b33160164ae0ed3a4928b7909d140154e781',
    # 2026-12-11 Trial: an outfit's or a piece's share code for one place of the wardrobe (reads codes through
    # sharecodes.py, writes nothing). Its own tests: engine/test_lookcodes.py
    # 2026-12-11 (1.57.0): the pieces only an owner can wear by Save Garage's own rule (outfits.owned_only)
    'lookcodes.py':'0cae60e11562654de634cd99155f3bb67280ef244a02ca5ebe1abc9bcc5c4850',
    # 2026-12-11 Trial, in the owner's build only: the Characters category. characters.py puts the look of another
    # character on Lucia or Jason (Save Garage 1.57.0's character looks in engine/sgx; Mandy through play_as.py) and takes
    # it off again, with its own checks; own_looks.py keeps the own look in the app's data folder first. Their own tests:
    # engine/test_characters.py
    'characters.py': 'bd1df089a1424b8bf42060e5e4d20cfea3d685bf8848449e9189ab181cd0117c',
    'own_looks.py': 'd7fb8643e7162176d78932d6446fc7ec43711c3d5ba5996d9d46d2719d52c903',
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
            if NEW_MODULES.get(f) == hashlib.sha256((HERE / f).read_bytes()).hexdigest():
                print('%s: new since %s (its source is the one NEW_MODULES pins)' % (f, BASE_NAME))
            else:
                bad.append('%s: not in %s%s' % (f, BASE_NAME, ' (and not the source NEW_MODULES pins)' if f in NEW_MODULES else ''))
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
    for f in NEW_MODULES:
        if (BASE / f).is_file() or not (HERE / f).is_file():
            bad.append('%s: NEW_MODULES pins it, but it is %s (take it out of NEW_MODULES)'
                       % (f, "BASE's" if (BASE / f).is_file() else 'not in the engine'))
    if not _RF and ROUND_FILE.is_file():
        bad.append('%s was recorded against another BASE: run tools\\pins_round.py again' % ROUND_FILE.name)
    print('every difference from %s is ROUND\'s, line for line' % BASE_NAME if not bad else 'NOT IN ROUND: ' + '; '.join(bad))
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
