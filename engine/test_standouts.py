# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these lines and every other credit in this file.
"""0.8.4: Save Garage's standout vehicles on the phone list (engine/neon/standouts.json, tools/sg_standout_extract.py).
Offline, on copies in memory of testdata/vehicles (nothing is written to a save file).

A  the data: facts that check, the photos and their credit
B  the catalog: 20 new standouts (0.8.9: + 72 looks without a photo of their own), the others already offered once, each a trial with its own photo
C  an add: each standout goes in with its own parts (less plate words), preset, bits 32, a serial and number of its own
D  the picture route: only the photos standouts.json names, their bytes as pinned
E2 review of 0aa3f4d: a look of such a model is plain unless it is the one-off's very list (share codes, Time Machine,
   the APC turret build); only the Truth & Justice Caracara comes beside a plain car; owned and own agree
E  2.1.13, one card per one-off: no card under another name writes a one-off's preset or parts (the '73 Injection wrote the
   Sludge Wraith's), each one-off on one card under its own name or withheld for a reason; the Truth & Justice Caracara
   named, shown and added beside a plain Caracara 4x4

    python engine/test_standouts.py
"""
import hashlib, json, re, struct, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.stdout.reconfigure(errors='replace')
import money, neon_vehicles as nv, neon_learn as nl  # noqa: E402

PASSED, FAILED = [], []
M32 = 0xffffffff


def _plate_words():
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
    raw = json.loads((HERE / 'neon' / 'standouts.json').read_text('utf-8'))
    S, meta = raw['standouts'], raw['_meta']
    print('-- A data', flush=True)
    check(len(S) == 53 and [x['name'] for x in meta['skipped']] == ['Bourbon Windsor'],
          'A 53 of Save Garage 1.55.0\'s 54 standouts (the Bourbon Windsor: no build of its model here)', len(S))
    check(meta['source']['version'] == '1.55.0' and re.fullmatch(r'[0-9a-f]{40}', meta['source']['commit'] or '')
          and meta['source']['licence'] == 'GPL-3.0' and meta['credit'] == nv.SO_CREDIT == 'DKSus17',
          'A source, commit, licence and the photo label recorded')
    check(all(x['spec'] == money.joaat(x['model_id'] + '_base_spec') & M32
              and x['item'] == money.joaat('vehiclespec_%s_base_spec_item' % x['model_id']) & M32
              and x['model'] == money.joaat(x['model_id']) & M32 for x in S),
          'A every model, spec and item = joaat of the model\'s own names')
    bad = nv.TRACKER_PARTS | nv.TRACKER_ROWS | {nv.OMITTED_PART, nv.MARKER_PART}
    check(all(x['parts'] and len(set(x['parts'])) == len(x['parts']) and not set(x['parts']) & bad for x in S),
          'A no tracker, omitted part or marker in any part list, no part twice')
    pics = [x['picture'] for x in S if x['picture']]
    files = {p.name for p in (HERE / 'standouts').glob('*.webp')}
    check(len(pics) == 52 and files == {p['stem'] + '.webp' for p in pics},
          'A 52 photos, exactly the files in engine/standouts', (len(pics), len(files)))
    ok = True
    for p in pics:
        b = (HERE / 'standouts' / (p['stem'] + '.webp')).read_bytes()
        ok &= hashlib.sha256(b).hexdigest() == p['sha256'] and len(b) == p['bytes'] and b[:4] == b'RIFF' and b[8:12] == b'WEBP'
    check(ok, 'A every photo: WebP, its pinned sha256 and size')
    cred = (HERE / 'standouts' / 'CREDITS.txt').read_text('utf-8')
    check('DKSus17' in cred and '"DKSus17 via Save Garage"' in cred and 'not under the GPL' in cred
          and all(p['stem'] + '.webp\t' in cred for p in pics), 'A CREDITS.txt: the label, the terms and a row per photo')
    notice = (HERE.parent / 'NOTICE.md').read_text('utf-8')
    check('engine/neon/standouts.json' in notice and 'DKSus17 via Save Garage' in notice, 'A NOTICE.md credits the data and the photos')

    print('-- B catalog', flush=True)
    cat = nv.catalog_data()
    so = {k: m for k, m in cat['offer'].items() if nv.SO_SEP in k}
    held = {k: v for k, v in cat['withheld'].items() if nv.SO_SEP in k}
    # 0.8.9: + 72 looks from Save Garage 1.56.0's garagevariants.py (car_looks.json, test_car_parts.py); they have no photo of
    # their own. 'own' = the 20 of standouts.json, which keep every check of 0.8.4
    own = {k: m for k, m in so.items() if m.get('so_pic')}
    # 2.1.13: 4 of them (3 with a photo) were the very part list of their model's plain card, which wrote them without their
    # preset under the model's name: that card is the one-off now (section E), their own ids lead to it (alias). The Cherry
    # Popper Boxville's withheld reason is its card's: no_wheels
    MERGED = {'avarus_so_b0a71748': 'avarus', 'erode_so_1868974c': 'erode', 'parkland_so_69ac6a85': 'parkland', 'bfinjection4_so_48c566ad': 'bfinjection4'}
    check(len(own) == 20 - 3 and len(so) == 92 - 4 and len(held) == 161 and set(held.values()) == {'offered_already', 'standout', 'no_wheels'}
          and [k for k, w in held.items() if w == 'no_wheels'] == ['boxville_so_03149f19'] and all(cat['alias'].get(k) == v for k, v in MERGED.items()),
          'B 17 standouts and 71 other looks offered on a card of their own, 4 on their model\'s card; the rest the list offers already (our unique cars)', (len(own), len(so), len(held)))
    others = [m for k, m in cat['offer'].items() if nv.SO_SEP not in k]
    have = {(m['hash'] & M32, (m.get('build') or {}).get('preset')) for m in others}
    check(not any((m['hash'] & M32, m['build']['preset']) in have for m in so.values()),
          'B no standout is the same model and preset as another car on the list')
    # 0.9.3: 12 plain cars of the list ARE a one-off (same model, preset and parts): they have its name, the old one still finds
    # them, and an owned car without the one-off's preset keeps the plain name. No name stands twice
    # 2.1.13: + 3 by the one-off's preset (the Dragon Gate Furia, the Bourbon Windsor, the Snapmatic Penumbra FF: the part list the
    # game writes for them) and the 4 above; the plain names as vehicles.json has them now ('Vapid Dominator', 'Pegassi Toros':
    # this check said 'Dominator' and 'Toros' and failed on release-2.1.13 before this change)
    named = {k: (m['name'], m['plain_name']) for k, m in cat['offer'].items() if m.get('plain_name') and m.get('name_src') == 'savegarage'}
    check(len(named) == 12 + 3 + 4 and named.get('dominator') == ('Firebug Dominator', 'Vapid Dominator') and named.get('toros') == ('Charred Toros', 'Pegassi Toros')
          and named.get('caracara4x4') == ('Truth & Justice Caracara', 'Vapid Caracara 4x4') and named.get('bfinjection4') == ('Sludge Wraith Injection', "'73 Injection")
          and named.get('furia') == ('Dragon Gate Furia', 'Piccia Furia')
          and all(p in cat['offer'][k]['also'] for k, (n, p) in named.items()), 'B 19 plain cars that are a one-off have its name (Firebug Dominator)', named)
    dom = cat['offer']['dominator']
    check(nv._row_name(dom, dom['build']['preset']) == 'Firebug Dominator' and nv._row_name(dom, 5) == 'Vapid Dominator' == nv._row_name(dom, 0),
          "B an owned Dominator is the Firebug only with the Firebug's preset")
    low = [m['name'].lower() for m in cat['offer'].values()]
    check(not [n for n in {v[0].lower() for v in named.values()} if low.count(n) != 1], 'B no other car of the list has one of these names')
    check(all(m['class'] == m['group'] == 'Unique' and m['unique_of'] == m['base'] and nv.trial(m) == ('aircraft' if m['build'].get('air') else 'untried')
              and m['build']['sure'] is False for m in so.values()), 'B each one: class Unique, a trial (untried)')
    items = {x['id']: x for x in nv.catalog()['items']}
    check(all(items[k]['pk'] == 's' and items[k]['pic'] == m['so_pic'] and items[k]['credit'] == nv.SO_CREDIT
              and items[k]['standout'] for k, m in own.items()), 'B the page gets each one\'s own photo (pic kind s) and its label')
    # 2.1.13: a plain card that is a standout (plain_name, the standout's preset) shows that standout's photo (the Truth & Justice
    # Caracara's); no other car changes its picture
    photo = {(x['model'], x['preset']): x['picture']['stem'] for x in S if x['picture']}
    is_so = {k: photo[(m['hash'] & M32, m['build']['preset'] & M32)] for k, m in cat['offer'].items()
             if m.get('plain_name') and (m['hash'] & M32, (m['build'].get('preset') or 0) & M32) in photo}
    check(len(is_so) == 28 and is_so.get('caracara4x4') == 'so_f3a5f200_1220ebb7'
          and all(items[k]['pk'] == 's' and items[k]['pic'] == st and items[k]['credit'] == nv.SO_CREDIT and not items[k]['standout'] for k, st in is_so.items()),
          'B a plain card that is a standout shows its photo and label (28, the Truth & Justice Caracara\'s)', sorted(is_so))
    check(not any(x['pk'] for k, x in items.items() if k not in own and k not in is_so), 'B no other car changes its picture')

    print('-- C adds', flush=True)
    saves = sorted((HERE.parent / 'testdata' / 'vehicles').glob('save*.dat'))
    done = 0
    for k, m in sorted(so.items()):
        b = None
        for f in saves:
            data = f.read_bytes()
            try:
                if not any(x['id'] == m['base'] for x in nv.save_cars(data)):
                    new, log = nv.add_phone_cars(data, [k])
                    b = data
                    break
            except money.SaveError:
                continue
        if b is None:
            check(False, 'C %s: a test save takes it' % k)
            continue
        old = {r['key'] for r in nl.records(b)}
        rec = [r for r in nl.records(new) if r['key'] not in old]
        a = log['vehicles'][0] if isinstance(log, dict) else next(x for x in log if isinstance(x, dict) and x.get('vehicles'))['vehicles'][0]
        want = [p for p in m['build']['parts'] if p != nv.OMITTED_PART and p not in PLATE_WORDS]
        check(len(rec) == 1 and rec[0]['parts'] == want and rec[0]['model_hash'] == m['hash'] & M32
              and rec[0]['spec_hash'] == m['build']['spec'], 'C %s: its own parts (less plate words), spec and model' % k)
        st = nv._state(*[money._load(new)[1][money._sec(money._load(new)[0], s)] for s in (money.SEC_INV, nv.SEC_VEH)])
        r = st['row_keys'].index(a['key'])
        cols = st['cols']
        check((cols['preset'][r] & M32) == m['build']['preset'] and cols['bits'][r] == 32,
              'C %s: the row keeps the standout\'s preset, bits 32' % k, (cols['preset'][r], cols['bits'][r]))
        check(a['serial'] and a['serial'] != m['build']['config'] and a['number'] == (((a['key'] >> 16) ^ a['key']) & 0xffff or 1),
              'C %s: a serial and a record number of its own' % k)
        check(nv._own_version(m, st), 'C %s: reads back as owned (this very standout)' % k)
        done += 1
    check(done == 92 - 4, 'C all 88 added and read back (2.1.13: 4 are their model\'s card, section E)', done)

    print('-- D pictures', flush=True)
    p = nv.standout_pics()
    check(len(p) == 52 and all(re.fullmatch(r'so_[0-9a-f]{8}_[0-9a-f]{8}', s) for s in p), 'D standout_pics: the 52 stems')
    import app
    check(app.SO_ROUTE.fullmatch('/pic/s/%s.webp' % next(iter(p))) is not None and app.SO_ROUTE.fullmatch('/pic/s/../x.webp') is None
          and app.SO_ROUTE.fullmatch('/pic/s/so_1_2.webp') is None, 'D the route takes only a standout stem')
    case_one_card(S)
    case_looks_plain(S)
    print('test_standouts.py: %d/%d passed' % (len(PASSED), len(PASSED) + len(FAILED)))
    return not FAILED


def case_one_card(S):
    """E (2.1.13): two users' reports. "Seems like the Truth & Justice Caracara is still not on the vehicle list": its card is
    the Caracara 4x4's (the list's only Caracara build is the game's Truth & Justice Caracara, preset 1220ebb7, 168 parts), and
    a save with a plain Caracara 4x4 (testdata vehicles save09, save10: preset 0) made that card "Vapid Caracara 4x4", owned,
    so it could be neither found by its name nor added. "When I add a normal Injection it spawns like the Sludge Wraith
    Injection with red bars": the '73 Injection's build is the Sludge Wraith's very part list (config 48c566ad, its preset),
    written with preset 0 under the model's name; 16 more plain cards the same, 3 wrote a one-off's preset. Every one-off of
    the data here (standouts.json, car_looks.json) against the whole list."""
    print('-- E one card per one-off', flush=True)
    cat = nv.catalog_data()
    norm = lambda t: re.sub(r'[^a-z0-9]', '', str(t).lower())
    clean = lambda ps: frozenset(nv._no_plate_words(list(ps))) - {nv.OMITTED_PART}
    one = {(x['model'], x['preset']): (x['name'].strip(), x['parts'], x['model_id']) for x in S}
    for (h, pr), v in nv.looks_data()['looks'].items():
        one.setdefault((h, pr), (v['name'].strip(), v['parts'], v['id']))
    wrong, twice, lost, mine_of = [], [], [], {}
    for (h, pr), (name, parts, mid) in sorted(one.items(), key=lambda t: t[1][0].lower()):
        q = clean(parts)
        cards = [m for m in cat['offer'].values() if m['hash'] & M32 == h and not m.get('variant')
                 and (((m['build'].get('preset') or 0) & M32 == pr) or clean(m['build']['parts']) == q)]
        mine = [m for m in cards if norm(m['name']) == norm(name)]
        wrong += ['%s: %s (%s)' % (name, m['name'], m['id']) for m in cards if norm(m['name']) != norm(name)]
        if len(mine) > 1:
            twice.append((name, [m['id'] for m in mine]))
        why = cat['withheld'].get('%s%s%08x' % (mid, nv.SO_SEP, pr))
        if mine:
            mine_of[name] = mine[0]['id']
        elif not why or why == 'offered_already' and not any(m['hash'] & M32 == h and norm(m['name']) == norm(name) for m in cat['offer'].values()):
            lost.append((name, why))
    check(len(one) == 253 and not wrong, 'E no card under another name writes a one-off\'s preset or its parts (253 one-offs)', wrong[:8])
    check(not twice, 'E no one-off on two cards', twice[:5])
    check(not lost and len(mine_of) == 252, 'E each one-off on a card of its own name (252), or withheld for a reason that holds (the Cherry Popper Boxville: no_wheels)', lost[:5])
    check(mine_of.get('Truth & Justice Caracara') == 'caracara4x4' and mine_of.get('Sludge Wraith Injection') == 'bfinjection4'
          and mine_of.get('Seashell Boomazoom') == 'mobilityscooter' and mine_of.get('Crushed Velvet Double-T') == 'double_u_double_t',
          'E the Truth & Justice Caracara and the Sludge Wraith Injection are their model\'s card', {k: mine_of.get(k) for k in ('Truth & Justice Caracara', 'Sludge Wraith Injection')})
    inj, so_inj = cat['offer']['bfinjection4'], 0x48c566ad
    check(inj['name'] == 'Sludge Wraith Injection' and inj['plain_name'] == "'73 Injection" and inj['build']['preset'] == so_inj
          and inj['build']['config'] == so_inj and inj['build']['sure'] is False and nv.trial(inj) == 'untried'
          and nv.pick_entry('bfinjection4_so_48c566ad') is inj and nv.pick_entry('bfinjection4') is inj,
          "E the Injection's card: the Sludge Wraith's name and preset, a Trial; its old id leads to it")
    # review of 0aa3f4d: its old id still leads to the card with its list, and a Speedy Boomazoom in a save keeps its name
    mob, sp = cat['offer']['mobilityscooter'], money.joaat('mobilityscooter_ie_mobilityscooter_race_preset1') & M32
    check(cat['alias'].get('mobilityscooter_u_speedy_boomazoom') == 'mobilityscooter' and 'mobilityscooter_u_speedy_boomazoom' not in cat['withheld']
          and nv.pick_entry('mobilityscooter_u_speedy_boomazoom') is mob and nv._row_name(mob, sp) == 'Speedy Boomazoom'
          and nv._row_name(mob, mob['build']['preset']) == 'Seashell Boomazoom' and nv._row_name(mob, 0) == 'Boomazoom',
          "E the Speedy Boomazoom (its list here is the Seashell's): its id leads to that card, a car of its preset keeps its name")
    items = {x['id']: x for x in nv.catalog()['items']}
    words = lambda i: set(items[i]['search'].split())
    check({'truth', 'justice', 'caracara', 'vapid'} <= words('caracara4x4') and {'sludge', 'wraith', 'injection', "'73"} <= words('bfinjection4')
          and items['caracara4x4']['name'] == 'Truth & Justice Caracara' and items['caracara4x4']['trial'] and items['caracara4x4']['pk'] == 's'
          and not [x for x in items.values() if norm(x['name']) in (norm("'73 Injection"), norm('Vapid Caracara 4x4'))],
          'E search finds them by "truth", "justice", "caracara", "injection"; no card is named the plain car')
    # a save with plain Caracara 4x4s only: the card stays the Truth & Justice Caracara, "You own the normal one", a Trial
    # second car; added, it reads back with its preset beside the plain one, is owned, and is refused a second time
    done = 0
    for n in ('save09', 'save10'):
        b = (HERE.parent / 'testdata' / 'vehicles' / ('%s.dat' % n)).read_bytes()
        cf = nv.catalog(b)
        it = next(x for x in cf['items'] if x['id'] == 'caracara4x4')
        # (review of 0aa3f4d: the plain car's copy is on its own card, '<id>_plain', so a card not owned has none: E2)
        plain = [x for x in cf['mine'] if x['name'] == 'Vapid Caracara 4x4']
        pl = next((x for x in cf['items'] if x['id'] == 'caracara4x4' + nv.PLAIN_SUFFIX), None)
        check(plain and all(x['id'] == 'caracara4x4' + nv.PLAIN_SUFFIX for x in plain) and it['name'] == 'Truth & Justice Caracara' and not it['owned']
              and it['ownedBase'] and it['pk'] == 's' and not it['own'] and pl and len(pl['own']) >= len(plain),
              'E %s (a plain Caracara 4x4): the card is the Truth & Justice Caracara, not owned, "You own the normal one", its photo; the plain car keeps its copy for My cars' % n,
              (it['name'], it['owned'], it['ownedBase'], len(it['own'])))
        try:
            nb, log = nv.add_phone_cars(b, ['caracara4x4'])
        except money.SaveError as e:
            check(False, 'E %s: the Truth & Justice Caracara comes beside the plain one' % n, e)
            continue
        st = nv._state(*[money._load(nb)[1][money._sec(money._load(nb)[0], s)] for s in (money.SEC_INV, nv.SEC_VEH)])
        pres = sorted((nv._row_preset(st, r) or 0) for r, k in enumerate(st['row_keys']) if k and st['by_key'].get(k) and st['by_key'][k]['model'] == 0xf3a5f200)
        cf2 = nv.catalog(nb)
        it2 = next(x for x in cf2['items'] if x['id'] == 'caracara4x4')
        check(pres == [0] * len(plain) + [0x1220ebb7] and it2['owned'] and not it2['ownedBase'] and it2['name'] == 'Truth & Justice Caracara'
              and sorted(x['name'] for x in cf2['mine'] if x['id'] == 'caracara4x4') == sorted(['Truth & Justice Caracara'] + [x['name'] for x in plain])
              and code_of(nv.add_phone_cars, nb, ['caracara4x4']) == 'phone_duplicate',
              'E %s: added beside the plain one with its preset 1220ebb7, owned now, refused a second time' % n, (pres, it2['owned']))
        done += 1
    check(done == 2, 'E the Truth & Justice Caracara added on 2 saves with a plain Caracara 4x4', done)
    # the page's answer (app.py): every standout photo with its label (up to 2.1.12 none came through: "No picture yet"), the
    # Truth & Justice Caracara's too, with its model's picture for its other cars (a plain one in My cars, the turret cards)
    import app
    va = {x['id']: x for x in app._vehicles_answer(None, (HERE.parent / 'testdata' / 'vehicles' / 'save09.dat').read_bytes(), app.policy_now(test=True))['items']}
    tj = va['caracara4x4']
    so = [x for x in va.values() if x['pk'] == 's']
    # (a model card a car of the save names as the plain car shows its model picture: save09's Toros, review of 0aa3f4d)
    check((tj['name'], tj['pic'], tj['credit'], tj['plainPic'], tj['owned'], tj['ownedBase']) == ('Truth & Justice Caracara', 'so_f3a5f200_1220ebb7', nv.SO_CREDIT, ['caracara4x4', 'via GTA Wiki'], False, True)
          and len([x for x in so if x['standout']]) == 17 and len(so) >= 17 + 27 and all(x['pic'] in nv.standout_pics() and x['credit'] == nv.SO_CREDIT for x in so)
          and all(x['plainPic'] is None for x in so if x['standout']),
          'E the page gets each standout photo and its label, the Truth & Justice Caracara\'s too, and that card keeps its model\'s picture', (tj['pic'], tj['credit'], len(so)))


def case_looks_plain(S):
    """E (review of 0aa3f4d, HIGH-1): a look pick '<model>|x=<parts>' copied its card's preset. A model's card that is a
    one-off gave every look of the model (a share code, a Time Machine copy, a saved look, a XenoKing car file, an Armed
    version, the APC turret build) the one-off's preset: a plain Caracara came back as the Truth & Justice Caracara and then
    blocked the real one, a plain Injection as the Sludge Wraith. Now a look takes the plain preset (0); the one-off's only
    with its very part list, or with o=<its preset> (the Time Machine: the source row's own preset). MEDIUM-1: only the
    Truth & Justice Caracara comes beside a plain car of its model; every other one-off card keeps the duplicate rule."""
    print('-- E2 looks of a model whose card is a one-off', flush=True)
    import sharecodes, timemachine
    cat = nv.catalog_data()
    T = HERE.parent / 'testdata' / 'vehicles'
    merged = {k: m for k, m in cat['offer'].items() if m.get('plain_name')}
    bad, n = [], 0
    for k, m in sorted(merged.items()):
        ps = m['build']['parts']
        drop = next((p for p in reversed(ps) if nv._wheel([p]) is None and p not in nv.PLATE_TEXT_WORDS), None)
        other = nv.look_hex([p for p in ps if p != drop])
        a = nv.pick_entry('%s|x=%s' % (k, other))
        e = nv.pick_entry('%s|x=%s' % (k, nv.look_hex(ps)))
        o = nv.pick_entry('%s|x=%s|o=%08x' % (k, other, m['build']['preset']))
        z = nv.pick_entry('%s|x=%s|o=00000000' % (k, nv.look_hex(ps)))
        if not (a and e and o and z and (a['build'].get('preset') or 0) == 0 and a['build'].get('preset_old') is None
                and e['build']['preset'] == o['build']['preset'] == m['build']['preset'] and (z['build'].get('preset') or 0) == 0
                and a['id'] == e['id'] == o['id'] == k):
            bad.append(k)
        n += 1
    check(n == 35 and not bad, 'E2 every model card that is a one-off (35): a look of other parts takes the plain preset 0, its very parts or o=<its preset> its own, o=00000000 plain', bad[:6])
    j = nv.pick_entry('caracara4x4|x=%s|o=%08x' % (nv.look_hex(cat['offer']['caracara4x4']['build']['parts']), 0x9330c9c3))
    check(j is not None and j['id'] == 'caracara4x4_u_jackals_caracara' and j['build']['preset'] == 0x9330c9c3
          and nv.pick_entry('caracara4x4|x=%s|o=12345678' % nv.look_hex(cat['offer']['caracara4x4']['build']['parts'])) is None,
          'E2 o= names a card of the model (the Jackals Caracara\'s preset: that card), any other preset is no pick')
    # a share code of a plain car of each of these models, made from a car written by its look: preset 0 back
    b1 = (T / 'save01.dat').read_bytes()
    saves = [(T / ('save%02d.dat' % x)).read_bytes() for x in (1, 2, 5, 7, 8)]
    shared, sbad = 0, []
    for k, m in sorted(merged.items()):
        ps = m['build']['parts']
        drop = next((p for p in reversed(ps) if nv._wheel([p]) is None and p not in nv.PLATE_TEXT_WORDS), None)
        nb = why = None
        for sb in saves:                  # a save without a car of the model (the duplicate rule of the other cards)
            try:
                nb, log = nv.add_phone_cars(sb, ['%s|x=%s' % (k, nv.look_hex([p for p in ps if p != drop]))])
                break
            except money.SaveError as e:
                why = str(e)
        if nb is None:
            sbad.append((k, why))
            continue
        a = log['vehicles'][0] if isinstance(log, dict) else next(x for x in log if isinstance(x, dict) and x.get('vehicles'))['vehicles'][0]
        st = nv._state(*[money._load(nb)[1][money._sec(money._load(nb)[0], s)] for s in (money.SEC_INV, nv.SEC_VEH)])
        r = st['row_keys'].index(a['key'])
        try:
            rd = sharecodes.read(sharecodes.car_code(nb, '%08x' % a['key'])['code'])
        except Exception as e:      # noqa: BLE001
            sbad.append((k, 'code: %s' % e))
            continue
        pe = nv.pick_entry(rd['pick']) if rd.get('pick') else None
        if (st['cols']['preset'][r] & M32) != 0 or pe is None or (pe['build'].get('preset') or 0) != 0 or rd['notCarried']['preset']:
            sbad.append((k, st['cols']['preset'][r] & M32, pe and pe['build'].get('preset'), rd.get('pickWhy')))
            continue
        shared += 1
    # (every test save has a Dominator Buggy, so the duplicate rule keeps that one out: its look is checked above)
    check(shared == 34 and sbad == [('dominatorbuggy', 'phone_duplicate')], 'E2 a plain car of each such model (%d) goes in with preset 0, and its share code comes back plain' % shared, sbad[:6])
    # the Truth & Justice Caracara shared: its own preset back; save09's plain Caracara shared: plain
    b9 = (T / 'save09.dat').read_bytes()
    st9 = nv._state(*[money._load(b9)[1][money._sec(money._load(b9)[0], s)] for s in (money.SEC_INV, nv.SEC_VEH)])
    pk = next('%08x' % k for k in st9['row_keys'] if k and (st9['by_key'].get(k) or {}).get('model') == 0xf3a5f200)
    plain = sharecodes.read(sharecodes.car_code(b9, pk)['code'])
    nb, log = nv.add_phone_cars(b1, ['caracara4x4'])
    tk = '%08x' % (log['vehicles'][0] if isinstance(log, dict) else next(x for x in log if isinstance(x, dict) and x.get('vehicles'))['vehicles'][0])['key']
    tj = sharecodes.read(sharecodes.car_code(nb, tk)['code'])
    check((nv.pick_entry(plain['pick'])['build'].get('preset') or 0) == 0 and nv.pick_entry(tj['pick'])['build']['preset'] == 0x1220ebb7
          and not plain['notCarried']['preset'] and not tj['notCarried']['preset'],
          "E2 share codes: save09's plain Caracara 4x4 comes back plain, the Truth & Justice Caracara as itself")
    # the Time Machine: save09 with the Truth & Justice Caracara beside its plain one, into save01: each keeps its own preset
    src, _ = nv.add_phone_cars(b9, ['caracara4x4'])
    book = timemachine._Book()
    out = timemachine._cars((T / 'save08.dat').read_bytes(), src, 2, book)       # room for all 26 of its cars
    so = timemachine._veh_state(out)
    pres = sorted((nv._row_preset(so, r) or 0) for r, k in enumerate(so['row_keys']) if k and (so['by_key'].get(k) or {}).get('model') == 0xf3a5f200)
    check(pres == [0, 0x1220ebb7], 'E2 Time Machine: the plain Caracara 4x4 stays plain, the Truth & Justice Caracara stays itself', pres)
    # save01 with a look of the Caracara 4x4 that no PS5 test stands behind (the Big Gun Caracara, a community car "not tested on
    # a PS5 yet"): a plain car now, so the Truth & Justice Caracara still comes beside it. The two APC turret builds of 2.1.10, tested on
    # the owner's PS5, keep the bytes they had, the card's preset, and refuse it as in 2.1.10 (test_garage_air E)
    big = next(x for x in json.loads((HERE / 'rims' / 'shared_builds.json').read_text('utf-8'))['builds'] if x['id'] == 'big_gun_caracara')
    bp = sharecodes.read(big['code'])['pick']
    nt, _ = nv.add_phone_cars(b1, [bp])
    st = nv._state(*[money._load(nt)[1][money._sec(money._load(nt)[0], s)] for s in (money.SEC_INV, nv.SEC_VEH)])
    tp = sorted((nv._row_preset(st, r) or 0) for r, k in enumerate(st['row_keys']) if k and (st['by_key'].get(k) or {}).get('model') == 0xf3a5f200)
    ok = code_of(nv.add_phone_cars, nt, ['caracara4x4']) is None
    ga = __import__('garage_air')
    tur = [nv.pick_entry('caracara4x4|x=' + e['hex']) for e in ga.extra().values()]
    check('not tested on a ps5' in big['note'].lower() and tp == [0] and ok and len(tur) == 2 and all(x['build']['preset'] == 0x1220ebb7 for x in tur),
          'E2 save01 with the Big Gun Caracara (never PS5-tested: a plain car now): the Truth & Justice Caracara still comes; the PS5-tested turret builds keep their preset', (tp, ok))
    # MEDIUM-1: every other one-off card keeps the duplicate rule (save09's Toros is plain: the Toros card is that car, owned)
    c9 = nv.catalog(b9)
    tor = next(x for x in c9['items'] if x['id'] == 'toros')
    check(tor['owned'] and tor['name'] == 'Pegassi Toros' and not tor['ownedBase'] and code_of(nv.add_phone_cars, b9, ['toros']) == 'phone_duplicate'
          and nv.PLAIN_BESIDE == frozenset({'caracara4x4'}),
          'E2 only the Truth & Justice Caracara comes beside a plain car: save09\'s plain Toros keeps the Toros card owned (plain name), refused', (tor['name'], tor['owned']))
    # LOW: owned and own agree (test_api040's rule); the plain Caracara 4x4 has its own card for the Car Studio and My cars
    inv = []
    for nm in ('save09', 'save10'):
        cf = nv.catalog((T / ('%s.dat' % nm)).read_bytes())
        inv += [(nm, x['id']) for x in cf['items'] if x['own'] and not x['owned']]
        pl = next((x for x in cf['items'] if x['id'] == 'caracara4x4' + nv.PLAIN_SUFFIX), None)
        mine = [x for x in cf['mine'] if x['name'] == 'Vapid Caracara 4x4']
        tjc = next(x for x in cf['items'] if x['id'] == 'caracara4x4')
        check(pl and pl['owned'] and pl['own'] and pl['unique'] is None and pl['name'] == 'Vapid Caracara 4x4' and pl['pk'] is None and pl['fam'] == 'caracara4x4'
              and mine and all(x['id'] == pl['id'] for x in mine) and {o['k'] for o in pl['own']} >= {x['k'] for x in mine if x['k']}
              and not tjc['own'] and not tjc['owned'] and nv.pick_entry(pl['id']) is None,
              'E2 %s: the plain Caracara 4x4 is on a card of its own (owned, its copy, no one-of-a-kind facts), the Truth & Justice Caracara card has none' % nm)
    import car_editor
    check(not inv and json.loads(car_editor.page())['ids'].get('caracara4x4' + nv.PLAIN_SUFFIX) == ['f3a5f200', nv.body_kind(cat['offer']['caracara4x4'])],
          'E2 no card has copies it is not owned with; the Car Editor knows the plain Caracara 4x4\'s card', inv[:5])


def code_of(fn, *a, **k):
    try:
        fn(*a, **k)
    except money.SaveError as e:
        return str(e)
    return None


if __name__ == '__main__':
    sys.exit(0 if main() else 1)
