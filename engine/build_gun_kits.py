# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
"""Build gun_kits.json (the stock kits, parts and finishes as the GAME writes them) from the decrypted saves on this PC.
A build tool, not part of the editor: at the merge it moves to tools/build_gun_kits.py (synthesize.json G) and its
output to engine/gun_kits.json.

  python engine/build_gun_kits.py [OUT] [--copies]
      OUT default: testdata/weapons/gun_kits_pc.json in this work copy. --copies also writes
      testdata/weapons/editor_rows.json (who wrote each save copy there, and the guids of its editor rows) for the test.

Read-only on every save. It reads only files named SARCnnnn or memory.dat in
  GTA6SaveEditor/consoles/*/sessions/*/dec/*/   (what was downloaded)
  GTA6SaveEditor/consoles/*/sessions/*/mod/*/   (what the editor wrote: used only to tell our writes from the game's)
  Documents/GTA VI Saves/** (copies the owner keeps)
and never opens config.json, known_users.json, settings.json, pairing files, chives files or anything in a .secrets
folder. It prints session ids, slot names, counts and short hashes only (no account names).

Which rows count as the game's (weapons red-team finding 3; the draft plan's G: "skip saves an editor touched"):
  1. saves are deduplicated by sha256, and left out by sha256 wherever the same bytes sit (Documents keeps copies under
     date names):
       - the owner's super-save family SUPER_SESSIONS (the donor came from a save service, not the game; its re-saves
         keep those rows) and 20261201-181135 (its SARC0013 breaks the kit rules the same way);
       - every save byte-identical to an EDITED editor output: a sessions/*/mod/ file that differs from that session's
         own dec/ copy of the same slot. Our editor wrote those bytes, not the game (save10 and save12 of
         testdata/weapons are two of them);
  2. in the saves that remain, these rows are passed to derive_game_kits as exclude_guids (their kits count as 'editor',
     never as 'game'; the game keeps a row's guid when it re-saves, so a re-save of an editor output still shows them):
       - every row our editor added: its guid is new in a mod/ output against that session's dec/ original, and no
         CLEAN dec/ save of an earlier session holds it (a Save Swap of an older game save brings in game rows);
       - every row that first appears in the super-save family: in a super save, and in no clean dec/ save of an
         earlier session (a Save Swap of a super save into another slot, or a slot the game kept re-saving from it,
         carries the save service's rows on; 20261201 SARC0013 slots do).
"""
import glob, hashlib, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import money                                      # noqa: E402
import neon_weapons as nw                         # noqa: E402

NAME = re.compile(r'SARC\d{4}|memory\.dat')
SESSION = re.compile(r'\d{8}-\d{6}')
SUPER_SESSIONS = ('20261128-162559', '20261128-204521', '20261130-125036', '20261130-142036', '20261201-181135')
D = money._data


def _sess(path):
    return next((x for x in re.split(r'[\\/]', path) if SESSION.fullmatch(x)), '?')


def _read(path):
    with open(path, 'rb') as f:
        return f.read()


def _guids(b, gun_rows=False):
    """{nth: (weapon-list guids, main-list guids)} of a save, or None when it does not read. gun_rows: only the main
    rows that hang under a gun (its kits) or under a kit (the parts)."""
    try:
        ents, secs, *_ = money._load(b)
        invs = money._invs(secs[money._sec(ents, money.SEC_INV)])
        out = {}
        for n in (0, 1):
            if n >= len(invs):
                continue
            wg = set(D((invs[n].get(money.K_WEAP_LIST) or {}).get(money.K_GUID)))
            m = invs[n].get(money.K_MAIN) or {}
            mg = D(m.get(money.K_GUID))
            if gun_rows:
                par, pp = D(invs[n].get(money.K_PARENTS)), D(m.get(money.K_PARENT))
                up = [par[p] if 0 <= p < len(par) else None for p in pp]
                kits = {g for g, u in zip(mg, up) if u in wg}
                mg = [g for g, u in zip(mg, up) if u in wg or u in kits]
            out[n] = (wg, set(mg))
        return out
    except (money.SaveError, ValueError, KeyError, IndexError, TypeError):
        return None


def _files(pattern):
    return sorted(p for p in glob.glob(pattern, recursive=True)
                  if os.path.isfile(p) and NAME.fullmatch(os.path.basename(p)) and '.secrets' not in p)


def collect(data=None, docs=None):
    """Read-only. -> {'saves': {sha: bytes} every distinct decrypted save, 'where': {sha: [(session, name)]},
    'super': {sha} (the super-save family), 'edited': {sha: (session, name, original sha or None)} (editor outputs that
    were edited), 'editor_guids': {guid} (rows our editor added), 'super_guids': {guid} (rows that first appear in the
    super-save family: the save service's or our Tier 1 rows, wherever a Save Swap or a re-save carried them),
    'exclude': editor_guids | super_guids, 'clean': [sha] (the saves that count, in sha order)}."""
    data = data or os.path.join(os.path.expanduser('~'), 'GTA6SaveEditor', 'consoles')
    docs = docs or os.path.join(os.path.expanduser('~'), 'Documents', 'GTA VI Saves')
    saves, where, sup, dec_sha = {}, {}, set(), []
    dec_files = _files(os.path.join(data, '*', 'sessions', '*', 'dec', '*', '*'))
    doc_files = _files(os.path.join(docs, '**', '*')) if os.path.isdir(docs) else []
    dec_set = set(dec_files)
    for p in dec_files + doc_files:
        b = _read(p)
        if b[:4] != b'JSAV':
            continue
        h = hashlib.sha256(b).hexdigest()
        s = _sess(p)
        if s in SUPER_SESSIONS:
            sup.add(h)
        saves.setdefault(h, b)
        where.setdefault(h, []).append((s, os.path.basename(p)))
        if p in dec_set:
            dec_sha.append((s, h))
    pairs, edited = [], {}              # (session, mod bytes, dec bytes or None) of every EDITED editor output
    for sdir in sorted(glob.glob(os.path.join(data, '*', 'sessions', '*'))):
        s = _sess(sdir)
        decs = {os.path.basename(p): p for p in _files(os.path.join(sdir, 'dec', '*', '*'))}
        for p in _files(os.path.join(sdir, 'mod', '**', '*')):
            b = _read(p)
            if b[:4] != b'JSAV':
                continue
            o = decs.get(os.path.basename(p))
            ob = _read(o) if o else None
            if ob == b:
                continue                # passed through unchanged: the game's bytes
            h = hashlib.sha256(b).hexdigest()
            edited.setdefault(h, (s, os.path.basename(p), hashlib.sha256(ob).hexdigest() if ob else None))
            pairs.append((s, b, ob))
    clean = sorted(h for h in saves if h not in sup and h not in edited)
    clean_set, gcache = set(clean), {}

    def guids_of(h):
        if h not in gcache:
            gcache[h] = _guids(saves[h])
        return gcache[h] or {}
    first_seen, sup_first = {}, {}      # guid -> the earliest session whose CLEAN dec/ save holds it; super save -> session
    for s, h in dec_sha:
        if h in clean_set:
            for n, (wg, mg) in guids_of(h).items():
                for x in wg | mg:
                    if x not in first_seen or s < first_seen[x]:
                        first_seen[x] = s
        elif h in sup and (h not in sup_first or s < sup_first[h]):
            sup_first[h] = s
    super_guids = set()                 # in a super-family save, and in no clean save of an earlier session
    for h, s in sup_first.items():
        for n, (wg, mg) in guids_of(h).items():
            super_guids |= {x for x in wg | mg if not (x in first_seen and first_seen[x] < s)}
    editor = set()
    for s, b, ob in pairs:
        new, old = _guids(b), _guids(ob) if ob else None
        if not new or not old:
            continue
        for n in new:
            wg, mg = new[n]
            ow, om = old.get(n, (set(), set()))
            for x in (wg - ow) | (mg - om):
                if not (x in first_seen and first_seen[x] < s):   # an earlier clean game save holds it: a Save Swap
                    editor.add(x)
    return {'saves': saves, 'where': where, 'super': sup, 'edited': edited, 'editor_guids': editor,
            'super_guids': super_guids, 'exclude': editor | super_guids, 'clean': clean}


def build(col, label='every clean decrypted save on this PC'):
    """The gun_kits.json document from collect()'s result."""
    doc = nw.derive_game_kits([col['saves'][h] for h in col['clean']], label, exclude_guids=col['exclude'])
    doc['_meta'].update({
        'distinct_saves': len(col['saves']), 'super_family_saves': len(col['super'] & set(col['saves'])),
        'editor_output_saves': len(set(col['edited']) & set(col['saves']) - col['super']),
        'rules': 'saves deduplicated by sha256; the super-save family (sessions %s) and every save byte-identical to an '
                 'edited editor output left out by sha256; a row counts as editor, not game, when our editor added it '
                 '(new in a mod/ output against its dec/ original, and in no clean dec/ save of an earlier session) or '
                 'when it first appears in the super-save family (engine/build_gun_kits.py)' % ', '.join(SUPER_SESSIONS)})
    return doc


def copies_doc(col, folder):
    """testdata/weapons/editor_rows.json for engine/test_neon_weapons.py, which must not scan the PC: for every save copy
    save*.dat in `folder`, what wrote it ('game', 'super' = the super-save family, 'editor' = byte-identical to an
    edited editor output, with the session and slot it was written in), and the guids of the gun, kit and part rows
    that count as editor (collect()['exclude']) in the 'game' copies (the others are left out whole). Guids and session
    ids only."""
    copies, keep = {}, set()
    for name in sorted(os.listdir(folder)):
        if not re.fullmatch(r'save\d+\.dat', name):
            continue
        b = _read(os.path.join(folder, name))
        h = hashlib.sha256(b).hexdigest()
        e = col['edited'].get(h)
        kind = 'super' if h in col['super'] else 'editor' if e else 'game'
        copies[name] = {'sha256': h[:12], 'kind': kind, 'written_by_editor_in': '%s/%s' % e[:2] if e else None}
        if kind == 'game':              # the others are left out whole
            for n, (wg, mg) in (_guids(b, gun_rows=True) or {}).items():
                keep |= (wg | mg) & col['exclude']
    return {'_meta': {'what': 'the save copies of this folder: who wrote each, and the guids of rows that count as '
                              'editor, not game (engine/build_gun_kits.py copies_doc)', 'rules': SUPER_SESSIONS},
            'copies': copies, 'exclude_guids': sorted(str(g) for g in keep)}


def main(argv):
    args = [a for a in argv[1:] if not a.startswith('--')]
    out = args[0] if args else os.path.join(os.path.dirname(HERE), 'testdata', 'weapons', 'gun_kits_pc.json')
    col = collect()
    doc = build(col)
    td = os.path.join(os.path.dirname(HERE), 'testdata', 'weapons')
    if '--copies' in argv and os.path.isdir(td):
        cd = copies_doc(col, td)
        with open(os.path.join(td, 'editor_rows.json'), 'w', encoding='utf-8', newline='\n') as f:
            json.dump(cd, f, indent=1, sort_keys=True)
            f.write('\n')
        print('wrote %s: %s' % (os.path.join(td, 'editor_rows.json'), {k: v['kind'] for k, v in cd['copies'].items()}))
    m = doc['_meta']
    print('distinct saves %d; super family %d; editor outputs %d; clean %d; weapon rows counted as editor %d' % (
        m['distinct_saves'], m['super_family_saves'], m['editor_output_saves'], len(col['clean']), m['editor_rows']))
    for h, (s, name, orig) in sorted(col['edited'].items()):
        if h in col['saves'] and h not in col['super']:
            print('  left out (editor output): %s %s written by the editor in %s/%s' % (
                h[:12], sorted(col['where'][h])[:2], s, name))
    with open(out, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(doc, f, indent=1, sort_keys=True)
        f.write('\n')
    print('wrote', out)


if __name__ == '__main__':
    sys.stdout.reconfigure(errors='replace')
    main(sys.argv)
