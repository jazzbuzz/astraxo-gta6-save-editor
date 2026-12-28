# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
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
import ast, difflib, functools, hashlib, json, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
BASE = ROOT / 'backups' / 'before-2.2.0' / 'engine'
BASE_NAME = '2.1.26 (backups\\before-2.2.0)'   # 2026-12-23: moved to the published 2.1.26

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
NEW_MODULES = {   # 2.2.0 (Character Studio): each with its own tests; one review round on the save-writing ones (2026-12-23)
    'animals.py': 'da5cf4c2cf4a4e578ecb3366be9b4c62b38700d7c2edd53aabbed35491bd67b4',
    'animals_data.py': 'e21a3b03cdb90cd0ec2de700cbdba195b4b34c5ad1cf68b38324f87554575746',
    'anypiece.py': '706e9d9b6e7adcf360e4b12b0ec88553d90067feb7f8d09841f3d7d52d8d68f7',
    'autofix.py': 'c8025f4576e7ae255987bba33a78fbdcada26d7963714f95332cb98b396800e6',
    'clean_on.py': '2d3dbbaae492d632f7d586c6e1e0978e91f3c4a85a899b571c9217b88cc1327c',   # 2.4.1 (sweat and dirt 0 with somebody else on; test_clean_on.py, 20 saves)
    'cosmetics.py': '96cb2c07b7e4cd7e5db16089109cda331299efe80cc0ffa593d31fdbe7ed6230',   # 2.2.2 (Niko Bellic put on a second time; test_cosmetics.py, test_stay_on.py)
    'cosmetics_data.py': '2cee4714301a66ea7ffd74504d5f557fed05db16814e372d5f0cda707a69b4c4',
    'crowd.py': '52eab70791a75f0705b1db5e795e9f4d876d0c050136f7368cf86169bb3e4ee7',
    'crowd_data.py': '4d004ddb46b11f5a66e517f4c7d11f86c640d672d1106ecf83997bf87205b266',
    'fig_left.py': '0d0e591f8bef7a4c08f5f7e58e33bed060f26de01a62da61e71baf4af677cdd0',
    'hair_before.py': 'f6f6e47191e5e843e1f368633b4fe0e19aa9df1f05bb148d2f9dd633c4e67d49',
    'look_parts_eyes.py': 'e675aa1a3715c19ab441f7e65916886bf92ad42d4733f41d0f0813b674ff3616',
    'look_proof.py': 'cc0a49abf4f81d15fa271a6f1ebc3c7d27b121f2e79daadf28c1c0c9dfef59c4',
    'look_proof_data.py': 'f58fcf01603cc3d05692d9f32cccd2337e463c7eef135b941e256bb5af3f3e5a',
    'look_skin.py': '8d8eb05d0f322cc5de2b3e2e16d165dd96edde65835d7c519dedcaf15d881e75',
    'look_skindata.py': '63d79c1bf603b2b597590520747e84220bd1764cd30324f96eed25675a9a87b1',
    'npc_card.py': 'c4027f8fbd428212c912fcaf692830418b0cf4e66cd32abfe3f649d50a5224c9',
    'npc_card_data.py': 'd93d27539bef118413b4498abe1b1f6dbfb5cd034131644e09e80158d4a6ac47',
    'npc_code.py': '652e570c3cbd78d6ee37bb5ab612840d3ad1144bdbe20145768f03e9da13818b',
    'npc_codes_data.py': '673ac70031e703a60d8785c9b7f5377cee35ce7e822f3c0e115a1b36266fe7f2',
    'npc_find.py': 'f69c8fa508f359d25892d2bdc655e8dfcb6ef28d0caa39ce664fb5ef9b7b5b18',
    'others_data.py': '0d644b164136c53032dfad2cfc0325ff41b1200ab7deba9b7dbbdc5aed2df4fb',
    'part_code.py': 'aa2206378d975557bdcff1dcf996e5a3c1b0e1f0f9f3225823c4536dee02d2f0',
    'same_names.py': '317f08004240bb4d52d08b3b28663df79998092938897bf547d84637aefa7f5a',
    'search_words.py': '3228a0ecc7c834670304fc753ac35c3de8d415d6050b6152e3a56918517156ad',
    'sitepieces_data.py': '33868ad833bbc235af829a3827d377684c5c14bd72b313fa632f0c6fc76171a5',
    'keep_on.py': 'a7c182c458db50dc0ab6e12f2682cdfe71ce176e7592278a519ca6de5d4e02da',   # 2026-12-27 Keep it on (Trial): the empty rows of the item wheel beside our pieces (test_keep_on.py); one second look at the save-writing code, its findings in
    'stay_on.py': 'f3358d460eba4bb1290245e3fcf2f53451847ed9d5a219b176460c80cd8fe449',   # 2.2.2 (Niko Bellic put on a second time; test_cosmetics.py, test_stay_on.py); 2026-12-27 the found hats: 20 places, the piece missed most goes last (test_stay_on.py found, moreroom); 2026-12-28 room(): the box "Modded pieces" (test_stay_on.py room)
    'tattoo_places.py': '0a33ca2b74e696b4c56370e4a892775aba71790b2f706b38dc63f0a0ffe5f71d',
    'wear_now.py': '25f1a4da29d0425d635909d97b6145119845fa721caa9dc886d0437e2149a27c',
    'wear_places_data.py': '2cc8b8d8a70d6a628242c2bfb536999c63bbd40bcd4dc1834d5cc0c07c1f1f84',
    'xo_codes.py': 'd214d8bb7814d54ddfb65565fc6cf562f6493b51f39f28a6b482e9cad2d0f548',
    'game_face.py': '38535e48e3d39f13a2b159873d9523cf3643f8593cd7c4159b60b140c201ce0f',
    'allparts.py': 'b1981f34548fa1291b7a515684c4bb31f28b5800b47a7e9364d17cb008ed8a41',   # 2.3.0 (the lists of the Custom Build page, read only; test_allparts.py); 2.8.0: the customs; 2.9.0: the chains
    'allparts_data.py': 'be1a771430e3b6cfe2e58c68d95ef296065e941785ac139cd0626b1b849283a1',   # 2.3.0 (test_allparts.py)
    'allpeople_data.py': 'daaa15f0f42475dc3fac8a3779f7b378d1a2294fca8b061a50fcc5032c191984',   # 2.3.0 (test_allparts.py)
    'fast_spans.py': '8039a63551995227ca1cb895698435dffcb789410edcc1bcd92a442cb02a610e',   # 2.3.0 (where a value of the save ends, remembered; test_fast_spans.py: the same bytes as before); 2026-12-27 equal texts share their notes
    'save_file.py': '45e00be4f87230efde7190d86fdb2ed4a5999d8dfa51e87bfbb0c42e01b1c270',   # 2.3.0 (Save as a file, and a save dropped on the page; test_save_file.py)
    'anywear.py': '8c384ee2a80475abb957d1b52b30d11e213d493e4e161267192c4e517b1a0459',   # 2.4.0 (any piece of the big list by the writer that knows it; test_any_wear.py)
    'customs.py': '8693ffcf0eaea675215881021fe19b7b4df2eb15de660a5998a44e651744576e',   # 2.8.0 (the customs of XENO: which piece takes what, its code and its record; test_customs.py); 2.9.0: it asks the ready chains, too (engine/chains.py)
    'chains.py': '149ddc32b5f431f09cd564f3b4286a2e3da972487a2c95a08b25490a8496ba67',   # 2.9.0 (the Astra chains: ready necklaces, their records; test_chains.py)
    'drawings.py': 'c0784b24d29922b8e0f5b93b24a59d691611ab4a0b169388d48b7b811a5df1e3',   # 2.4.0 (the game's own drawing records; test_drawings.py); 2.8.0: a custom's record
    'game_outfits.py': 'c5379efb47e15255e3494c3bc3122023ff8d4cddd5b11e9266ded408997e1803',   # 2.4.0 (the game's outfit places: gym, sleep, home, beach; test_game_outfits.py)
    'headcodes.py': 'fed7f4f09c85ef384d8e590c93a26d1554dea31f0857036085cb4a1899ba80f6',   # 2.4.0 (the places of head, body and tattoos by code; test_head_codes.py)
    'headcodes_data.py': 'eb1bb0ebf3cc5821a00d28ba96cc79ec2a6c37daa6590e5f025965c36c1cf82c',   # 2.4.0 (its list; test_head_codes.py)
    'inks.py': 'e1d7130ce16676fbf0eb9099356d1841070eee77a59b843dace1f4601ca2e34a',   # 2.4.0 (every tattoo of the game; test_inks.py)
    'moreshapes.py': '8856f71a0194bd309567472d802b3217018ed5a174c589a63396026fa9d69df6',   # 2.4.0 (the figure's other shapes; test_moreshapes.py); 2.7.1: a slow or busy site is asked again, whose turn it is, why not; 2.8.0: the customs keep the marks of their parts; 2.8.0: our own place online (test_moreshapes.py PART ours)
    'story_near.py': 'f0a488bb41399c8905c76aad6801b0e3c9213ef25963c12215b3830f6a9e091a',   # 2.4.0 (test_allparts.py)
    'wornfix_data.py': 'cc855f621d96f9d4bb4f99be4d391e074892222b31ed92e5fc632f35cde4f571',   # 2.4.0 (the better code of a piece; test_any_wear.py)
    'page_files.py': '60cdd6cbbe0f95c3f39aef3c68447b89d76ed6e26c95a5ad9f5c806e3f698048',   # 2026-12-25 (the page's scripts and styles kept by the browser; test_page_files.py; it touches no save)
    'xo_more.py': 'db46063640a3bb709c8c1fd1547a1f637d8b2fc4cc8b6f6765d77c0382bf6ce9',   # 2.3.0 (our codes for cars, car parts and big outfits; test_xo_more.py)
    'pccopy.py': '2cd7b8fe568298add0c351d6bb3066422d8cfe1e1def590b969be896b17125e3',   # 2.3.x PC copy (Trial, 2026-12-24): the route and the editor glue (test_pccopy_flow.py); one review round on the save-writing code (its 8 findings in); 2026-12-27 PS5 <-> PC (test_pcps5_flow.py); 2026-12-28 Save to PC into any folder (test_pcps5_flow.py part I)
    'pcplaces.py': '83ca59aa1ede905b47bf8b178e14dc67df4e309f044333692357b2af4fbc7dbb',   # 2.3.x PC copy (Trial, 2026-12-24): VODKA's folder and the running check (test_pcplaces.py); one review round on the save-writing code (its 8 findings in); 2026-12-27 the other PC copies' folders and VehicleForge
    'modkitlook.py': 'e6be96a201e12c40dacc9cbb59ea24a36d3b728744e1346ce266e778d82b1405',   # 2026-12-27 the look of a modkit car (Trial): reads its code and names the closest real cars, writes no save (test_modkitlook.py)
    'pcsave.py': '89699ee2b288b212667edf458c40e11a9bac5433ec04c3313a54ad59231e7492',   # 2.3.x PC copy (Trial, 2026-12-24): the PC copies' save folders and the write (test_pcsave.py, test_pccopy_real.py); one review round on the save-writing code (its 8 findings in); 2026-12-28 write_folder: the save as the PC game keeps it, in any folder (test_pcps5_flow.py part I)
    'pcps5.py': '897799935beaaa5d0d43586ec4e653088612c64a60d4d2b40c8cea23f75cd4d8',   # 2026-12-27 PS5 <-> PC (Trial): a decrypted PS5 save read, a PS5 save into the PC game and PC saves as files for a PS5 (test_pcps5_flow.py, test_pcps5_real.py)
    'whereof.py': 'c748381746473fcdb81962370a413b56a781388a8cc9f07ed6e084dd9c236773',   # 2026-12-25: an unexpected error says where, one broken piece never closes the wardrobe (test_left_out)
}
# Definitions this update took out on purpose, by name (2026-12-23): {file: {name}}. Any other one missing is a difference no test
# expects, and so is one named here that is still there. Each next update (BASE moved): empty it.
GONE = {'app.py': {'_barber_look_moves'}, 'look_parts.py': {'_facial'}}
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


@functools.lru_cache(maxsize=None)          # (2026-12-23: app.py has 1,500 of them; read again for every changed one it took minutes)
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


@functools.lru_cache(maxsize=None)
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


@functools.lru_cache(maxsize=None)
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
        if k in o and k not in n and k in GONE.get(fname, ()):
            continue                                  # taken out by this update, by name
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
    for f, names in GONE.items():
        o, n = defs(_src(f, True)), defs(_src(f, False))
        for k in names:
            if k not in o or k in n:
                bad.append('%s: GONE names %s, which is %s (take it out of GONE)' % (f, k, 'still there' if k in n else 'not in %s' % BASE_NAME))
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
