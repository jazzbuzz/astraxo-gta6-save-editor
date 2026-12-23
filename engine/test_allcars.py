# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
"""allcars (2026-12-16): every car of the game in the editor, with the game's own names and all their parts. Offline: no
PS5, no network, no ports; the real saves are read only (copies in memory), their paths are never printed.

  python engine/test_allcars.py            everything below
  python engine/test_allcars.py --quick    A to D only (no add on saves)

  A names     every offered car has a name; no two offered cars show the same name; every model's name comes from the
              game (name_src 'game') or is one of the listed few no source names; game_name() of an entry is its model's
              vehicles.json name (one name on every page: the phone list, the Car Editor, share codes, Merge use it);
              the old name is still found by the search
  B builds    the 25 models tools/vehicles_allcars.py gave a build: spec, item and configuration as the game's, no
              tracker or marker word; each one is offered as a Trial (proof 'trial') or withheld with its reason
              (no_wheels); every model not offered has a reason the report gives
  C parts     engine/neon/car_own_more.json: known places only, no wear or dirt place, no tracker word, no word the
              model's car_editor.json list already has; engine/neon/car_places.json: models of vehicles.json only
  D part names engine/neon/car_names.json: a plain name (no internal code: no '_', no 8-digit hex), never for a word
              that has a game label, a model named in it holds the word, no two words of one place of one car with the
              same shown name
  E saves     EVERY offered car (all of them) added to a copy of a real save through add_phone_cars, in baskets as
              large as the save has room for: written, read back with our reader (vehicles(): its id, a record of its
              model, every word of its build in the record) and with Save Garage's reader (engine/sgx garage.read: a
              row with our key, a record, the model), then remove_phone_cars gives the save back byte for byte. Two
              saves: testdata\\vehicles\\save01.dat and the newest real save on this PC with room (skipped if none).
Prints PASS / FAIL counts; exit 0 only if nothing failed."""
import json, os, re, struct, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import money                       # noqa: E402
import neon_vehicles as nv         # noqa: E402
import car_editor as CE            # noqa: E402

P, F, S = [0], [0], []


def check(ok, what, detail=None):
    if ok:
        P[0] += 1
    else:
        F[0] += 1
        print('FAIL', what, '' if detail is None else str(detail)[:400])


def neon(name):
    with open(os.path.join(HERE, 'neon', name), encoding='utf-8') as f:
        return json.load(f)


cat = nv.catalog_data()
check(cat['ok'], 'the catalog loads')
offer, models, by_id = cat['offer'], cat['models'], cat['by_id']

# ---- A names
names = {}
for i, e in offer.items():
    n = nv._name(e)
    check(isinstance(n, str) and n.strip() and n == n.strip(), 'A name of ' + i, n)
    names.setdefault(n, []).append(i)
dups = {n: v for n, v in names.items() if len(v) > 1}
check(not dups, 'A no two offered cars with the same shown name', dups)
NOT_CONFIRMED = {'bus2_dmg'}             # no source names it (names.tsv): it keeps its name, never offered
for m in models:
    check(m.get('name_src') == 'game' or m['id'] in NOT_CONFIRMED, 'A name from the game: ' + m['id'], (m.get('name'), m.get('name_src')))
for i, e in offer.items():
    mm = cat['by_hash'].get(e['hash'])
    if mm and mm.get('name_src') == 'game':
        check(nv.game_name(e) == mm['name'], 'A game_name is the model name: ' + i, (nv.game_name(e), mm['name']))
for i in ('tempesta', 'buffalo6', 'banshee', 'dominator'):
    e = offer.get(i) or {}
    old = list((by_id.get(i) or {}).get('also') or [])
    sw = nv.search_words(e) if e else ''
    words = set(re.findall(r"[a-z0-9']+", (sw if isinstance(sw, str) else ' '.join(sw)).lower()))
    check(e and old and all(set(re.findall(r"[a-z0-9']+", o.lower())) <= words for o in old),
          'A old name still found by the search (each of its words): ' + i, (old, sorted(words)[:20]))
check(nv._name(offer['tempesta_police']) == 'Tempesta (police)', 'A police version: game name and a plain addition',
      nv._name(offer.get('tempesta_police') or {}))

# ---- B builds
NEW = ('airbus', 'airtug', 'benson', 'biff', 'bison4', 'bulldozer', 'bus2', 'coach', 'digger', 'forklift', 'furrowtc2350',
       'hauler', 'iota', 'jet', 'mb210', 'mule', 'packer', 'phantom3', 'rentalbus', 'ripley', 'rubble', 'telehandler',
       'tiptruck', 'towtruck', 'tractor2')
BAD = nv.TRACKER_PARTS | {nv.MARKER_PART}
for i in NEW:
    m = by_id[i]
    b = m.get('build') or {}
    check(b.get('spec') == money.joaat(i + '_base_spec') and b.get('item') == money.joaat('vehiclespec_%s_base_spec_item' % i)
          and b.get('new_build') and not b.get('sure') and b.get('parts') and not set(b['parts']) & BAD,
          'B build of ' + i, {k: b.get(k) for k in ('spec', 'item', 'new_build', 'sure')})
    if i in offer:
        check(nv.proof(offer[i]) == 'trial' and nv.trial(offer[i], set()) in ('untried', 'aircraft'), 'B offered as a Trial: ' + i,
              (nv.proof(offer[i]), nv.trial(offer[i], set())))
    else:
        check(cat['withheld'].get(i) == 'no_wheels', 'B withheld with its reason: ' + i, cat['withheld'].get(i))
offered_models = {e['hash'] for e in offer.values()}
for m in models:
    if m['hash'] not in offered_models:
        why = cat['withheld'].get(m['id']) or ('boat' if m.get('class') == 'Boat' else None) \
            or ('no build' if not m.get('build') and not m.get('look_build') else None) or ('look only' if m.get('look_build') else None)
        check(why, 'B a reason for every model not offered: ' + m['id'])

# ---- C parts
L = CE.load()
known = set(dict(neon('car_editor.json')['slots'])) | set(L['home'].values())
om = neon('car_own_more.json')
hashes = {'%08x' % (m['hash'] & 0xffffffff) for m in models}
bad = []
for h, o in om['cars'].items():
    own = L['cars'].get(int(h, 16), {})
    for pl, v in o.items():
        ws = [int(v[k:k + 8], 16) for k in range(0, len(v), 8)]
        if h not in hashes or pl not in known or re.search(r'wear|dirt', pl) or set(ws) & BAD or set(ws) & set(own.get(pl, ())):
            bad.append((h, pl))
check(not bad and om['counts']['words'] > 0, 'C car_own_more.json: own words, known places, none twice', bad[:5])
cp = neon('car_places.json')
check(set(cp['places']) <= hashes and cp['counts']['hash_mismatch_left_out'] == 0 and cp['counts']['models'] > 0,
      'C car_places.json: models of vehicles.json only, every hash checked', cp['counts'])

# ---- D part names
cn = neon('car_names.json')['names']
have = set(L['names'])
lists = {}
for src in ('car_editor.json', 'car_own_more.json'):
    for h, o in neon(src)['cars'].items():
        for pl, v in o.items():
            for k in range(0, len(v), 8):
                lists.setdefault(h, {}).setdefault(int(v[k:k + 8], 16), pl)
bad, code, mods = [], [], []
for w, e in cn.items():
    n = e.get('n') or ''
    if not n or '_' in n or re.search(r'\b[0-9a-f]{8}\b', n) or e.get('src') not in ('internal', 'game'):
        code.append((w, n))
    if int(w, 16) in have:
        bad.append(w)
    if e.get('m') and int(w, 16) not in lists.get('%08x' % (by_id[e['m']]['hash'] & 0xffffffff), {}):
        mods.append((w, e['m']))
check(not code, 'D plain names, no internal code', code[:5])
check(not bad, 'D no name over a game label', bad[:5])
check(not mods, 'D a model in a name holds the word', mods[:5])
same = []
for h, o in lists.items():
    seen = {}
    for w, pl in o.items():
        e = cn.get('%08x' % w)
        if e:
            k = (pl, e['n'])
            if k in seen:
                same.append((h, pl, e['n']))
            seen[k] = w
check(not same, 'D one shown name once per place of each car', same[:5])


# ---- E saves
def newest_save():
    p = os.path.join(os.path.expanduser('~'), 'Desktop', 'gta6-save-editor-main', 'build_out', 'saves_here.json')      # made by tools/saves_here.py
    try:
        with open(p, encoding='utf-8') as f:
            d = json.load(f)
    except OSError:
        return None, None
    best = []
    for paths in d.values():
        q = paths[0]
        if '.secrets' in q.lower() or q.lower().endswith('config.json') or not os.path.exists(q):
            continue
        best.append((os.path.getmtime(q), q))
    for _, q in sorted(best, reverse=True)[:40]:
        with open(q, 'rb') as f:
            b = f.read()
        try:
            st = nv.phone_state(b)
        except Exception:
            continue
        if st.get('why') is None and st.get('room', 0) >= 8:
            return b, 'newest real save with room'
    return None, None


DONE, OWNED = {}, {}


def basket(b, ids, label):
    nb, info = nv.add_phone_cars(b, ids)
    v = nv.vehicles(nb)
    rows = {r['key']: r for r in v['rows'] if r['added']}
    _, secs, _, _, _, i_inv, i_veh = nv._sections(nb)
    st = nv._state(secs[i_inv], secs[i_veh])
    from sgx import garage as g
    sg = g.read(nb)
    sgk = {x.get('key'): x for x in sg.get('vehicles') or []}
    keys = nv.added_keys(nb)
    got = {}
    for k in keys:
        r = rows.get(k)
        if r:
            got.setdefault(r['id'], []).append(k)
    for i in ids:
        e = offer[i]
        ks = got.get(i) or []
        check(len(ks) == 1, 'E %s: %s read back by our reader' % (label, i), (ks, sorted(got)[:5]))
        if len(ks) != 1:
            continue
        rec = st['by_key'].get(ks[0])
        parts = nv._parts_of(rec['blob']) if rec else None
        want = set(nv._no_plate_words(e['build']['parts'])) - {nv.OMITTED_PART} - BAD
        check(rec and rec['sound'] and rec['model'] == e['hash'] and parts and want <= set(parts),
              'E %s: %s record complete' % (label, i), (rec and rec['model'], len(want - set(parts or ()))))
        x = sgk.get('%08x' % ks[0])
        ok = sg.get('problem') is None and x and x.get('record') and x.get('model') == '%08x' % e['hash']
        check(ok, 'E %s: %s read by the Save Garage reader' % (label, i), (sg.get('problem'), x and x.get('model')))
        if ok and rec and parts and want <= set(parts):
            DONE.setdefault(i, []).append(label)
    back = nv.remove_phone_cars(nb, keys)
    check((back[0] if isinstance(back, tuple) else back) == b, 'E %s: removed again, the save as before (%d cars)' % (label, len(ids)))


if '--quick' not in sys.argv:
    t0 = time.time()
    with open(os.path.join(HERE, '..', 'testdata', 'vehicles', 'save01.dat'), 'rb') as f:
        s1 = f.read()
    s2, why2 = newest_save()
    if s2 is None:
        S.append('E the second save (no real save with room on this PC)')
    ids = sorted(offer)
    for b, label in ((s1, 'save01'), (s2, why2)):
        if b is None:
            continue
        room = min(nv.phone_state(b)['room'], 15)
        owned = set(nv.owned_ids(b))
        for k in range(0, len(ids), room):
            chunk = ids[k:k + room]
            try:
                basket(b, chunk, label)
            except Exception as ex:              # a refusal: each car alone, so the one at fault is named
                for i in chunk:
                    try:
                        basket(b, [i], label)
                    except money.SaveError as ex2:     # the save has this very car already: refused, as it must be
                        if str(ex2) == 'phone_duplicate' and i in owned:
                            OWNED.setdefault(i, []).append(label)
                        else:
                            check(False, 'E %s: %s added' % (label, i), repr(ex2)[:200])
                    except Exception as ex2:
                        check(False, 'E %s: %s added' % (label, i), repr(ex2)[:200])
        print('E', label, 'done', round(time.time() - t0), 's', flush=True)

    miss = sorted(set(offer) - set(DONE))
    check(not miss, 'E every offered car (%d) added, read back and removed on at least one save (%d on both; %d already in a save: '
          'refused as a duplicate there, as it must be)' % (len(offer), sum(1 for v in DONE.values() if len(v) == 2), len(OWNED)), miss)
    print('E cars done', len(DONE), 'on two saves', sum(1 for v in DONE.values() if len(v) == 2), 'owned (refused as duplicate)', len(OWNED))

print('PASS %d  FAIL %d  SKIPPED %d%s' % (P[0], F[0], len(S), ('  (' + '; '.join(S) + ')') if S else ''))
sys.exit(1 if F[0] else 0)
