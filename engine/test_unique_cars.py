r"""Unique cars (owner's ask 2026-12-02, step 1 of the car customizer): the game's one-off preset versions on the phone
list, from six.mics.dev (Mic Scripts; permission given to the owner). A plain script, PASS/FAIL counts, exit 0 only when
every check passes. No network, no PS5; real decrypted saves from Documents\GTA VI Saves are only read (edits stay in
memory).

  A data      vehicles.json: 152 unique versions on buildable models; every preset id = joaat(its key), the source and
              the permission recorded, the credit in both NOTICE.md files
  B catalog   each one offered as '<model>_u_<key>': its name, class Unique (the Unique cars chip, first), the model's
              picture and label, a trial; its build = the model's but OriginalPresets = the preset and its own livery in
              place of the model's liveries
  C add       on a save copy: the record is the model's (spec, model) with that part list, the row holds the preset;
              the save reads back; a second car of a model the save has is refused (one per model)
"""
import json, os, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.stdout.reconfigure(errors='replace')
import money, neon_vehicles as nv, neon_learn as nl  # noqa: E402

PASSED, FAILED = [], []
J = lambda n: money.joaat(n) & 0xffffffff


def _plate_words():
    # 0.8.3 (car audit, Save Garage PLATE WORD): the game's plate_text words, read from the vendored data file itself
    import importlib.util
    sp = importlib.util.spec_from_file_location('gp_data', str(HERE / 'sgx' / 'garageplates.py'))
    mod = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(mod)
    return frozenset(mod.PLATE_TEXT_WORDS)


PLATE_WORDS = _plate_words()


def check(ok, name, detail=''):
    (PASSED if ok else FAILED).append(name)
    if not ok:
        print('    FAIL', name, ('-- ' + str(detail)[:300]) if detail != '' else '', flush=True)


def main():
    raw = json.load(open(HERE / 'neon' / 'vehicles.json', encoding='utf-8'))
    M = {m['id']: m for m in raw['models']}
    U = [(m, u) for m in raw['models'] for u in m.get('unique') or []]
    print('-- A data', flush=True)
    check(len(U) == 152, 'A 152 unique versions', len(U))
    check(all((m.get('build') or m.get('learned_build')) and m.get('class') != 'Boat' for m, u in U),
          'A all on buildable models (no boats; a build learned from the owner\'s saves counts)')
    check(all(u['preset'] == J(u['preset_name']) and u['preset_name'].startswith('vehiclepreset_%s_' % m['id']) for m, u in U),
          'A every preset id = joaat(its key), and the key names its model')
    check(all(isinstance(u['name'], str) and u['name'].strip() for m, u in U), 'A every unique car has a name')
    check(len({u['preset'] for m, u in U}) == 152 and len({(m['id'], u['key']) for m, u in U}) == 152, 'A presets and ids all different')
    src = raw['_meta'].get('unique_source') or {}
    check(src.get('label') == 'via six.mics.dev (Mic Scripts)' and 'permission' in src and src.get('url', '').startswith('https://six.mics.dev/'),
          'A the source, its label and the permission are recorded')
    for p in (HERE.parent / 'NOTICE.md', HERE / 'neon' / 'NOTICE.md'):
        check('six.mics.dev' in p.read_text('utf-8') and 'Mic Scripts' in p.read_text('utf-8'), 'A credit in %s' % p.relative_to(HERE.parent))

    print('-- B catalog', flush=True)
    off = nv.catalog_data()['offer']
    c = {x['id']: x for x in nv.catalog()['items']}
    ok_ids = ok_build = 0
    for m, u in U:
        i = '%s_u_%s' % (m['id'], u['key'])
        v, row = off.get(i), c.get(i)
        if not v or not row:
            check(False, 'B %s offered' % i)
            continue
        ok_ids += row['name'] == u['name'] and row['cls'] == 'unique' and row['pic'] and row['credit'] and row['trial'] \
            and row['pic'] == os.path.splitext(os.path.basename(m['picture']))[0]
        b = m.get('build') or m['learned_build']
        bp = nv._no_tracker_parts(b['parts'])         # 2026-12-05: builds are read without tracker words
        want = [p for p in bp if p not in set(u['model_liveries']) | {u['livery']}] + [u['livery']] if u['livery'] else bp
        ok_build += (v['build']['preset'] == u['preset'] and v['build']['spec'] == b['spec'] and v['build']['item'] == b['item']
                     and v['build']['parts'] == want and v['hash'] == m['hash'] and v['base'] == m['id'])
    check(ok_ids == 152, 'B each listed with its name, class Unique, its model\'s picture and label, a trial badge', ok_ids)
    check(ok_build == 152, 'B each build: the model\'s spec and item, OriginalPresets its preset, its own livery in place of the model\'s', ok_build)
    cls = nv.catalog()['classes']
    so = sum(1 for x in nv.catalog()['items'] if nv.SO_SEP in x['id'] and x['cls'] == 'unique')
    check(cls[0] == ['unique', 152 + 20] and so == 20, 'B the Unique cars chip comes first with 172: the 152 + the 20 Save Garage standouts (0.8.4)', cls[:2])
    loc = (HERE.parent / 'ui' / 'locales.js').read_text('utf-8')
    check(loc.count("unique:'") >= 10 and "unique:'Unique cars'" in loc, 'B the chip is named in all 10 languages')

    print('-- C add', flush=True)
    src = None
    for f in sorted((Path.home() / 'Documents' / 'GTA VI Saves').rglob('SARC*')):
        try:
            b = f.read_bytes()
            cat = nv.catalog(b)
            free = [x['id'] for x in cat['items'] if '_u_' in x['id'] and not x['owned'] and off[x['id']]['build']['preset']]
            if len(free) >= 2 and cat.get('phone', {}).get('room', 1):
                src = (f, b, free)
                break
        except Exception:
            continue
    if not src:
        print('    SKIP: no save with phone room on this PC')
        return
    f, b, free = src
    picks, bases = [], set()
    for i in free:
        if off[i]['base'] not in bases:
            picks.append(i); bases.add(off[i]['base'])
        if len(picks) == 2:
            break
    try:
        new, log = nv.add_phone_cars(b, picks)
    except money.SaveError as e:
        check(False, 'C two unique cars added', e)
        return
    old_keys = {r['key'] for r in nl.records(b)}
    added = [r for r in nl.records(new) if r['key'] not in old_keys]
    check(len(added) == 2, 'C two records added', len(added))
    for r in added:
        v = next(off[i] for i in picks if off[i]['hash'] == r['model_hash'])
        check(r['spec_hash'] == v['build']['spec'] and r['parts'] == [p for p in v['build']['parts'] if p != nv.OMITTED_PART and p not in PLATE_WORDS]
              and not set(r['parts']) & PLATE_WORDS,
              'C %s: the model\'s spec, the unique part list less the plate words (0.8.3)' % v['id'])
    txt = b''.join(money._load(new)[1])
    check(all(str(money._s32(off[i]['build']['preset'])).encode() in txt for i in picks), 'C the rows hold the presets (OriginalPresets)')
    money._load(new)
    check(True, 'C the save reads back')
    try:
        nv.add_phone_cars(new, [picks[0]])
        check(False, 'C the same model again is refused')
    except money.SaveError as e:
        check(str(e) in ('phone_duplicate', 'phone_owned'), 'C the same model again is refused (one per model)', e)


if __name__ == '__main__':
    main()
    print('unique cars: %d passed, %d failed' % (len(PASSED), len(FAILED)))
    sys.exit(1 if FAILED else 0)
