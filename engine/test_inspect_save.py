# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
r"""Inspect save (engine\inspect_save.py, POST /api/inspect): a plain script, PASS/FAIL counts, exit 0 only when every
check passes. No network, no PS5: one OS-chosen 127.0.0.1 port for app.H, a data folder in the system's temp folder that
is removed at the end (2026-12-11: no longer inside the repository, so a run leaves the checkout as it was). The real
saves are read where the other tests read them (test_story_clothes.saves: the editor's
data folder and Documents\GTA VI Saves, never a .secrets folder), read only.

  A every save  report() answers for every distinct save on this PC, never raises, is plain JSON (no NaN, the same
                after a round trip), never changes the bytes it was given (a bytearray stays as it was); a save money.scan
                cannot read is ok False with an error code and nothing else
  B the numbers on every 4th save: each one equals what the reader it comes from gives (money.scan, save_doctor.scan,
                neon_outfits, neon_weapons, neon_vehicles, app.swap_info's completion % and save time)
  C cut saves   a save cut short, an empty file, bytes that are no save: ok False, no crash; a value whose reader fails is
                named in 'missing' (basics.story, clothes.<who>.owned, weapons.<who>.guns ...); no money row is $0; the
                guns are only the ones a character has (no 'tool' or 'unowned' row)
  P private     no report holds a path, a folder or file name, a PC or account name (A, D)
  D the API     /api/inspect {slot} (needs a session) and {source} (any save of the Save Swap list, also one taken from a
                ZIP by job_swap_folder, with no session and the page's save left as it was), refusals, and nothing written
"""
import hashlib, json, math, os, shutil, sys, tempfile, threading, time, urllib.error, urllib.request, zipfile
from http.server import ThreadingHTTPServer
from pathlib import Path

HERE = Path(__file__).resolve().parent
W = HERE.parent
sys.path.insert(0, str(HERE))
sys.stdout.reconfigure(errors='replace')
import inspect_save, money, save_doctor, neon_outfits, neon_vehicles, neon_weapons  # noqa: E402

PASSED, FAILED = [], []
T0 = time.monotonic()
TMP = Path(tempfile.gettempdir()) / 'gse-test-inspect' / ('tmp-%d' % os.getpid())   # 2026-12-11 review: was <repo>/testdata/inspect; nothing needs it there
SAVE = W / 'testdata' / 'page' / 'save02.dat'
STRIDE = 4


def check(ok, name, detail=''):
    (PASSED if ok else FAILED).append(name)
    if not ok:
        print('    FAIL', name, ('-- ' + str(detail)[:300]) if detail != '' else '', flush=True)
    return ok


def saves(roots=None):
    """(path, bytes) of every distinct save: the roots and rules of test_story_clothes.saves (that module runs its own
    checks when imported, so its walk is repeated here)."""
    roots = roots or [Path.home() / 'GTA6SaveEditor', Path.home() / 'Documents' / 'GTA VI Saves']
    seen = set()
    for root in roots:
        for dp, _, fn in os.walk(root):
            if '.secrets' in dp:
                continue
            for f in fn:
                p = Path(dp) / f
                try:
                    if p.stat().st_size < 100000 or p.open('rb').read(4) != b'JSAV':
                        continue
                    b = p.read_bytes()
                except OSError:
                    continue
                h = hashlib.sha1(b).hexdigest()
                if h not in seen:
                    seen.add(h)
                    yield p, b


def plain_json(r):
    try:
        t = json.dumps(r, allow_nan=False)
        return json.loads(t) == r
    except (TypeError, ValueError):
        return False


def scan_ok(b):
    try:
        return money.scan(b)
    except Exception:            # noqa: BLE001 - the report must say ok False for exactly these
        return None


HOME = str(Path.home())
PC = os.environ.get('COMPUTERNAME') or ''
NOKEYS = {'path', 'dir', 'file', 'user', 'account', 'owner', 'host', 'where_file', 'folder'}


def private(r, extra=()):
    """The names of the keys and the strings of report r that would tell a path, a PC or an account (empty: none)."""
    bad = []

    def walk(x, k=''):
        if isinstance(x, dict):
            for kk, v in x.items():
                if kk in NOKEYS:
                    bad.append('key ' + kk)
                walk(v, kk)
        elif isinstance(x, list):
            for v in x:
                walk(v, k)
        elif isinstance(x, str):
            low = x.lower()
            if (':\\' in x or '\\' in x or '/users/' in low or 'appdata' in low or HOME.lower() in low
                    or (PC and PC.lower() in low) or any(e and e.lower() in low for e in extra)):
                bad.append('%s=%s' % (k, x[:60]))
    walk(r)
    return bad


def gaps(r):
    """The values inside a part that are None, named as report() names them in 'missing'."""
    g = ['money.' + k for k in ('bank', 'savings') if r['money'] and r['money'][k] is None]
    if r['basics']:
        g += ['basics.' + k for k in ('story', 'completion', 'gameSaved', 'missions') if r['basics'][k] is None]
    for c in r['clothes'] or []:
        g += ['clothes.%s.%s' % (c['who'], k) for k in ('owned', 'outfits') if c[k] is None]
    for c in r['weapons'] or []:
        g += ['weapons.%s.%s' % (c['who'], k) for k in ('guns', 'ammo') if c[k] is None]
    return g


def vm(i):
    return {'v': i['value'], 'max': i.get('max')} if i else None


def numbers(p, b, r, info, label):
    """B: every number of report r equals its reader's."""
    items = info['items']
    rows = lambda k, n=None: [i for i in items if i['kind'] == k and (n is None or i.get('inv') == n)]
    one = lambda k, n=None: ([i for i in rows(k, n) if not (k == 'bank' and i.get('empty'))] or [None])[0]   # an empty bank's row is no row here
    # 'other': the unsorted rows, and BuckMe pending and the bed stash with their names when they hold money, in the save's order
    named = {'pending': 'BuckMe pending', 'stash': 'Bed stash'}
    others = [dict({'who': inspect_save.WHO[i['inv']] if i.get('inv') in (0, 1) else str(i.get('inv')), 'v': i['value']}, **({'name': named[i['kind']]} if i['kind'] in named else {}))
              for i in items if not i.get('src') and (i['kind'] == 'other' or (i['kind'] in named and i['value']))]
    # money
    m = r['money']
    bal = lambda x: x.get('balance') or 0 if isinstance(x, dict) else 0
    bank_left = any(bal(x) > 0 for x in (info.get('ledgers') or {}).values()) or bal(info.get('ledger')) > 0
    check(m['bank'] == ((one('bank') or {}).get('value') if one('bank') else None if bank_left else 0)
          and m['savings'] == ((one('savings') or {}).get('value') if one('savings') else None if bal(info.get('savings')) > 0 else 0)
          and all(m['cash'][n]['v'] == sum(i['value'] for i in rows('cash', n)) for n in (0, 1))
          and m['other'] == others,
          '%s: money equals money.scan' % label, (m, [(i['kind'], i.get('inv'), i['value']) for i in items if i['kind'] in ('bank', 'savings', 'cash')]))
    # basics: the doctor's missions, the overall % and save time as app.swap_info reads them, money.scan's rows
    d = save_doctor.scan(b)
    ba = r['basics']
    want = [{'key': k, 'name': nm, 'done': d['missions'][k]} for k, h, nm in save_doctor.MISSIONS if h is not None] \
        if d.get('ok') and d.get('missionsKnown') else None
    check(ba['missions'] == want and ba['missionsDone'] == (sum(1 for x in want if x['done'] is True) if want else None),
          '%s: missions equal save_doctor.scan' % label, (ba['missions'], d.get('missions')))
    pr, saved = app.swap_info(p)
    check(ba['completion'] == pr and ba['gameSaved'] == saved, '%s: completion %% and save time equal app.swap_info' % label,
          (ba['completion'], pr, ba['gameSaved'], saved))
    check(ba['story'] is None or 0 <= ba['story'] <= 100, '%s: story %% is a percentage' % label, ba['story'])
    rel = one('relationship')
    check(ba['relationship'] == (dict(vm(rel), level=rel.get('level')) if rel else None)
          and ba['record'] == ({'deaths': one('record')['deaths'], 'arrests': one('record')['arrests']} if one('record') else None),
          '%s: relationship and record equal money.scan' % label)
    check(all(ba['chars'][n]['skills'] == [{'name': i['name'], 'v': i['value'], 'max': i.get('max')} for i in rows('skill', n)]
              and ba['chars'][n]['armour'] == vm(one('armour', n)) and ba['chars'][n]['health'] == vm(one('health', n))
              and ba['chars'][n]['focus'] == vm(one('focus', n)) for n in (0, 1)), '%s: skills, health, armour, Focus equal money.scan' % label)
    # clothes
    for n in (0, 1):
        c, g, o = r['clothes'][n], neon_outfits.garments(b, n), neon_outfits.outfits(b, n)
        act = next((s for s in o['slots'] if s['active']), None) if o.get('ok') else None
        check(c['owned'] == (g['owned'] if g.get('ok') else None) and c['locker'] == (g['locker'] if g.get('ok') else None)
              and c['catalog'] == vm(one('wardrobe', n)) and c['extras'] == vm(one('garments', n)) and c['named'] == vm(one('named', n))
              and c['outfits'] == ({'v': o['filled'], 'free': o['room']} if o.get('ok') else None)
              and c['worn'] == ({'name': act['name'], 'pieces': act['pieces']} if act else None),
              '%s: %s clothes equal neon_outfits and money.scan' % (label, inspect_save.WHO[n]), c)
    # weapons
    for n in (0, 1):
        w, g = r['weapons'][n], neon_weapons.guns(b, n)
        has = [x for x in g['guns'] if x['slot'] in ('owned', 'storage')]
        check([x['where'] for x in w['guns']] == [x['slot'] for x in has] and [x['finish'] for x in w['guns']] == [x['worn'] for x in has]
              and [(a['v'], a['max']) for a in w['ammo']] == [(a['qty'], a['cap']) for a in g['ammo']]
              and w['ammoTypes'] == vm(one('ammotypes', n)) and w['kits'] == vm(one('gunkits', n)),
              '%s: %s weapons and ammo equal neon_weapons.guns' % (label, inspect_save.WHO[n]))
    # cars: the player's list, in its order
    _, secs, _, _, _, i_inv, i_veh = neon_vehicles._sections(b)
    st = neon_vehicles._state(secs[i_inv], secs[i_veh])
    mine = neon_vehicles.my_cars(st)
    cars = r['cars']
    if cars is not None:
        gm = neon_vehicles.garage_map(st)
        check(cars['count'] == len(mine) == len(cars['list']) and [c['where'] for c in cars['list']] == [c['where'] for c in mine]
              and [c['plate'] for c in cars['list']] == [c['plate'] for c in mine] and cars['garages'] == len(gm)
              and cars['spots'] == sum(g['spots'] for g in gm) and cars['properties'] == vm(one('properties')),
              '%s: cars equal neon_vehicles.my_cars and garage_map' % label, (cars['count'], len(mine)))
        # 2026-12-11 review: free, cut, limit and tuned, each against its reader (the page shows free and tuned)
        parked = sum(len(g['cars']) for g in gm)
        check(cars['free'] == sum(g['spots'] for g in gm) - parked and 0 <= cars['free'] <= cars['spots'],
              '%s: free spots = garage_map spots - the cars parked in them' % label, (cars['free'], cars['spots'], parked))
        check(cars['cut'] == sum(1 for c in mine if c['cut']) == sum(1 for c in mine if c['row'] >= neon_vehicles.LIMIT)
              and cars['limit'] == neon_vehicles.LIMIT, '%s: cut cars and the limit equal neon_vehicles' % label,
              (cars['cut'], cars['limit'], sum(1 for c in mine if c['cut'])))
        offer, cp = neon_vehicles.catalog_data()['offer'], {}
        for mid in {c['id'] for c in mine if c.get('id')}:
            m = offer.get(mid) or neon_vehicles.plain_of_id(mid)     # 2.1.13: '<id>_plain', a plain Caracara 4x4 (_plain_entries)
            if m:
                cp.update((x['k'], x) for x in neon_vehicles.own_copies(st, m))
        upk = {u['key']: list(u.get('installed') or []) for u in (one('upgrades') or {}).get('cars') or []}
        keys = ['%08x' % st['row_keys'][c['row']] if st['row_keys'][c['row']] else None for c in mine]
        parts = [sorted(cp[k]['mods']) if k in cp else [] for k in keys]
        paint = [bool(k in cp and cp[k]['paint']) for k in keys]
        ups = [upk.get(k, []) if k else [] for k in keys]
        check([c['parts'] for c in cars['list']] == parts and [c['paintJob'] for c in cars['list']] == paint
              and [c['upgrades'] for c in cars['list']] == ups
              and cars['tuned'] == sum(1 for i in range(len(mine)) if parts[i] or paint[i] or ups[i]),
              '%s: tuned cars (parts, paint job or upgrades) equal neon_vehicles.own_copies and money.scan' % label,
              (cars['tuned'], sum(1 for i in range(len(mine)) if parts[i] or paint[i] or ups[i])))
        by_m = neon_vehicles.rims_data()['by_m']          # 2026-12-11: a rim by the game's own name, ours behind it; ours alone for the 94 without one
        rim = [by_m.get(cp[k]['rim'] or '') if k in cp else None for k in keys]
        check([c['rim'] for c in cars['list']] == [None if x is None else x['label'] if not x['name'] else '%s (%s)' % (x['name'], x['label']) for x in rim],
              '%s: each car\'s rim has the game\'s name and ours' % label, [c['rim'] for c in cars['list']][:6])
        tr = [p for p in d.get('problems') or [] if p['kind'] == 'tracker']
        check(sum(1 for c in cars['list'] if c['tracker']) == len(tr), '%s: every tracker Save Doctor finds is on its car' % label,
              ([c['name'] for c in cars['list'] if c['tracker']], [p['id'] for p in tr]))
        up = one('upgrades')
        check(sum(len(c['upgrades']) for c in cars['list']) == (up['value'] if up else 0), '%s: car upgrades equal money.scan' % label)
    else:
        check(not mine, '%s: no car list only when the reader has none' % label)
    # cheats, progress
    ch = next((i for i in rows('trophyset') if i['name'] == inspect_save.CHEATS), None)
    check(r['cheats'] == ({'v': ch['done'], 'max': ch['total']} if ch else None), '%s: cheats equal the Cheat unlocks record set' % label)
    pg, col = r['progress'], one('collect')
    check(pg['map'] == vm(one('fog')) and pg['medals'] == vm(one('medals'))
          and pg['collectibles'] == ({'v': col['value'], 'max': col['max'] + col.get('held', 0)} if col else None)
          and len(pg['records']) == len(rows('trophyset')) - (1 if ch else 0), '%s: collectibles, map, medals, records equal money.scan' % label)
    # watch out: Save Doctor's findings, one for one
    wt = r['watch']
    check(wt['ok'] == bool(d.get('ok')) and [p['id'] for p in wt.get('problems') or []] == [p['id'] for p in d.get('problems') or []]
          and wt.get('count') == d.get('count') and wt.get('score') == d.get('score') and wt.get('stuck') == d.get('stuck')
          and not any('items' in p for p in wt.get('problems') or []),
          '%s: watch out equals save_doctor.scan (without the piece ids)' % label)


def part_a_b():
    print('A/B. every save on this PC', flush=True)
    n = bad = full = 0
    kinds = {}
    odd_bank = []
    t = time.monotonic()
    for p, b in saves():
        label = 'save %d (%s)' % (n, p.name)
        before = hashlib.sha1(b).hexdigest()
        ba = bytearray(b)
        try:
            r = inspect_save.report(ba)
        except Exception as e:  # noqa: BLE001
            check(False, '%s: report() does not raise' % label, repr(e))
            n += 1
            continue
        check(bytes(ba) == b and hashlib.sha1(b).hexdigest() == before, '%s: the bytes are unchanged after a report' % label)
        check(plain_json(r), '%s: the report is plain JSON' % label)
        info = scan_ok(b)
        if info is None:
            bad += 1
            check(r['ok'] is False and isinstance(r.get('error'), str) and set(r) == {'ok', 'v', 'size', 'error'},
                  '%s: a save money.scan cannot read is ok False with a code' % label, r)
        else:
            check(r['ok'] is True and r['size'] == len(b) and r['sha1'] == before
                  and all(k in r for k in ('basics', 'money', 'cars', 'clothes', 'weapons', 'cheats', 'progress', 'watch', 'missing')),
                  '%s: a readable save gets every part' % label, r.get('missing'))
            check(set(r['missing']) == {k for k in ('basics', 'money', 'cars', 'clothes', 'weapons', 'cheats', 'progress') if r[k] is None}
                  | ({'watch'} if not r['watch']['ok'] else set()) | set(gaps(r)), '%s: missing names exactly the parts and values that are None' % label,
                  r['missing'])
            m0 = info
            bal = lambda x: x.get('balance') or 0 if isinstance(x, dict) else 0
            sure = not any(bal(x) > 0 for x in (m0.get('ledgers') or {}).values())
            check(r['money'] is not None and (r['money']['bank'] is not None or not sure) and (r['money']['savings'] is not None or bal(m0.get('savings')) > 0)
                  and all(x['v'] is not None for x in r['money']['cash']),
                  '%s: every money value is a number (no row: $0), unless a last ledger record says there is money' % label, r['money'])
            if r['money']['bank'] is None:
                odd_bank.append(p)
            check(all(x['where'] in ('owned', 'storage') for w in r['weapons'] or [] for x in w['guns'] or []),
                  '%s: the guns are only owned or stored ones' % label)
            check(not private(r, (p.name, p.parent.name, str(p.parent))), '%s: the report holds no path, file, folder, PC or account name' % label,
                  private(r, (p.name, p.parent.name, str(p.parent))))
            for k in r['missing']:
                kinds[k] = kinds.get(k, 0) + 1
            if n % STRIDE == 0:
                full += 1
                numbers(p, b, r, info, label)
        n += 1
    check(n >= 50, 'at least 50 distinct saves were read', n)
    print('    bank not known (no bank row, a ledger above 0): %d save(s)' % len(odd_bank), flush=True)
    print('    %d saves (%d not readable by money.scan), %d checked number for number, parts missing: %s, %.0f s'
          % (n, bad, full, kinds or 'none', time.monotonic() - t), flush=True)


def part_c():
    print('C. damaged input', flush=True)
    b = SAVE.read_bytes()
    for name, x in (('empty', b''), ('not a save', b'hello world' * 100), ('cut in half', b[:len(b) // 2]), ('header only', b[:64])):
        try:
            r = inspect_save.report(x)
            check(r['ok'] is False and isinstance(r['error'], str) and plain_json(r), '%s: ok False with a code' % name, r)
        except Exception as e:  # noqa: BLE001
            check(False, '%s: no crash' % name, repr(e))
    r = inspect_save.report(b, room=1024)
    check(r['ok'] and any(p['kind'] == 'size' for p in r['watch']['problems']), 'a slot too small: Save Doctor\'s size finding is in watch out')
    r = inspect_save.report(b)
    check(r['ok'] and not any(p['kind'] == 'size' for p in r['watch']['problems']), 'no room given: no size check')
    # the guns a character has: neon_weapons.guns also lists the 'tool' rows (2 per character) and guns not owned
    for n in (0, 1):
        g = neon_weapons.guns(b, n)['guns']
        has = [x for x in g if x['slot'] in ('owned', 'storage')]
        check(any(x['slot'] == 'tool' for x in g) and len(r['weapons'][n]['guns']) == len(has) < len(g)
              and [x['where'] for x in r['weapons'][n]['guns']] == [x['slot'] for x in has],
              '%s: guns = the owned and stored rows only (%d of %d; tools and not-owned left out)' % (inspect_save.WHO[n], len(has), len(g)))
    # no money row: $0, as the money page says (the game keeps no zero balance)
    m = inspect_save._money([])
    check(m == {'bank': 0, 'savings': 0, 'cash': [{'who': 'Lucia', 'v': 0}, {'who': 'Jason', 'v': 0}], 'other': []}, 'no bank, savings or cash row: $0', m)
    m = inspect_save._money([], {'ledgers': {0: {'balance': 0}}, 'ledger': {'balance': 0}, 'savings': {'balance': 0}})
    check(m['bank'] == 0 and m['savings'] == 0, 'no row and the last ledger records say 0: $0', m)
    m = inspect_save._money([{'kind': 'other', 'inv': 0, 'value': 5}], {'ledgers': {1: {'balance': 0}}, 'savings': {'balance': 0}})
    check(m['bank'] == 0 and m['other'] == [{'who': 'Lucia', 'v': 5}], 'an unsorted money row, every ledger at 0: bank $0, the row listed apart', m)
    m = inspect_save._money([], {'ledgers': {1: {'balance': 7800}}, 'savings': {'balance': 7}})
    check(m['bank'] is None and m['savings'] is None, 'no row but a last ledger record above 0: not known (None)', m)
    # 2026-12-11 the rows of engine/bank.py: BuckMe pending and the bed stash are listed with their names when they hold money;
    # a bank with no money row (its row says 'empty') counts as no row: $0, or not known when its last ledger record has money
    m = inspect_save._money([{'kind': 'stash', 'inv': 0, 'value': 0}, {'kind': 'other', 'inv': 1, 'value': 9}, {'kind': 'pending', 'inv': 0, 'value': 1700},
                             {'kind': 'stash', 'inv': 0, 'value': 2700}, {'kind': 'pending', 'inv': 0, 'value': 5, 'src': 'x'}], {})
    check(m['other'] == [{'who': 'Jason', 'v': 9}, {'who': 'Lucia', 'v': 1700, 'name': 'BuckMe pending'}, {'who': 'Lucia', 'v': 2700, 'name': 'Bed stash'}],
          'BuckMe pending and the bed stash: listed by name when they hold money, in the save\'s order; an empty one is not', m['other'])
    empty = [{'kind': 'bank', 'inv': 0, 'value': 0, 'empty': True}]
    m1, m2 = inspect_save._money(empty, {'ledgers': {1: {'balance': 798470}}}), inspect_save._money(empty, {'ledgers': {1: {'balance': 0}}})
    m3 = inspect_save._money([{'kind': 'bank', 'inv': 0, 'value': 0}], {'ledgers': {1: {'balance': 798470}}})
    check(m1['bank'] is None and m2['bank'] == 0 and m3['bank'] == 0, 'an empty bank row is no row: not known when the ledger has money, else $0; a real $0 row is $0', (m1['bank'], m2['bank'], m3['bank']))
    # two real saves (Documents, 2026-12-06 18-45): no bank row, the bank's last record says $798,470 and money.scan finds an
    # unsorted money row of $1,950,465: the bank is not known (named in missing), the row is listed as the money page lists it
    odd = sorted((Path.home() / 'Documents' / 'GTA VI Saves').glob('2026-12-06 18-45*/*/SARC000[49]'))
    check(len(odd) == 2, 'the two saves with an unsorted money row are on this PC', [str(x.name) for x in odd])
    for f in odd:
        x = inspect_save.report(f.read_bytes())
        check(x['ok'] and x['money']['bank'] is None and 'money.bank' in x['missing'] and x['money']['savings'] == 2000000
              and x['money']['other'] == [{'who': 'Lucia', 'v': 1950465}] and x['money']['cash'][0]['v'] == 34,
              '%s: bank not shown as $0 (named in missing), the $1,950,465 row listed' % f.name, (x['money'], x['missing']))
    check(r['missing'] == [], 'a whole save: nothing missing', r['missing'])
    # a reader that fails inside a part: the value is None and named in 'missing', the rest of the part still shows
    import neon_outfits as no_, neon_weapons as nw_
    from sgx import featurelib as fl_
    keep = (no_.garments, no_.outfits, nw_.guns, fl_.Stats)

    def boom(*a, **k):
        raise ValueError('test: reader fails')
    try:
        no_.garments = no_.outfits = nw_.guns = fl_.Stats = boom
        x = inspect_save.report(b)
    finally:
        no_.garments, no_.outfits, nw_.guns, fl_.Stats = keep
    want = ['basics.story', 'basics.completion', 'basics.gameSaved', 'clothes.Lucia.owned', 'clothes.Lucia.outfits', 'clothes.Jason.owned',
            'clothes.Jason.outfits', 'weapons.Lucia.guns', 'weapons.Lucia.ammo', 'weapons.Jason.guns', 'weapons.Jason.ammo']
    check(x['ok'] and x['missing'] == want and x['basics']['story'] is None and x['clothes'][0]['owned'] is None and x['weapons'][1]['guns'] is None
          and x['clothes'][0]['catalog'] == r['clothes'][0]['catalog'] and x['weapons'][0]['kits'] == r['weapons'][0]['kits']
          and x['money'] == r['money'] and x['basics']['missions'] == r['basics']['missions'],
          'a reader that fails: its values are None and named in missing, the rest of the part stays', x.get('missing'))
    check(not private(r) and not private(x), 'the report holds no path, PC or account name', private(r))


def part_d():
    print('D. POST /api/inspect', flush=True)
    check(W.resolve() not in TMP.resolve().parents, 'D works in the temp folder, not inside the repository (a run leaves the checkout as it was)', TMP)
    shutil.rmtree(TMP, ignore_errors=True)
    TMP.mkdir(parents=True)
    old = (app.DATA, app.SWAP_LIB, os.environ.get('GSE_DOCUMENTS'), dict(app.STATE))
    app.DATA = TMP / 'data'
    app.DATA.mkdir()
    app.SWAP_LIB = app.DATA / 'swaplib'
    docs = TMP / 'docs'
    os.environ['GSE_DOCUMENTS'] = str(docs)
    b = SAVE.read_bytes()
    srv = ThreadingHTTPServer(('127.0.0.1', 0), app.H)
    port = srv.server_address[1]
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    op = urllib.request.build_opener(urllib.request.ProxyHandler({}))

    def post(path, body):
        r = urllib.request.Request('http://127.0.0.1:%d%s' % (port, path), data=json.dumps(body).encode(),
                                   headers={'Content-Type': 'application/json'})
        try:
            with op.open(r, timeout=60) as f:
                return f.status, json.loads(f.read())
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read() or b'{}')
    try:
        app.STATE.update(console=None, session=None, slots=[], user=None)
        # a save someone sent: a ZIP with a decrypted save, added to Save Swap the way the page adds it (no GarlicSaves job)
        sent = TMP / 'sent'
        (sent / 'save').mkdir(parents=True)
        zp = sent / '1.2B+Mandy+Cars.zip'
        with zipfile.ZipFile(zp, 'w') as zf:
            zf.writestr('save/memory.dat', b)
        zsha = hashlib.sha1(zp.read_bytes()).hexdigest()
        app.job_swap_folder(str(zp))
        src = next((s for s in app.swap_sources() if s['user'] == 'Folder: 1.2B+Mandy+Cars'), None)
        check(src is not None, 'a ZIP added in Save Swap is in the list (Folder: its name)', [s['user'] for s in app.swap_sources()])
        before = {str(f): f.stat().st_mtime_ns for f in TMP.rglob('*') if f.is_file()}
        code, r = post('/api/inspect', {'source': src['id'] if src else ''})
        want = inspect_save.report(b)
        check(code == 200 and r.get('ok') is True and r.get('source') == (src or {}).get('id') and r.get('user') == 'Folder: 1.2B+Mandy+Cars'
              and r['sha1'] == want['sha1'] and r['money'] == want['money'] and r['cars'] == want['cars'] and r['weapons'] == want['weapons']
              and r['progress'] == want['progress'] and r['basics'] == want['basics'],
              '{source}: the report of the ZIP\'s save, with no session and no PS5', (code, r.get('error'), r.get('detail')))
        after = {str(f): f.stat().st_mtime_ns for f in TMP.rglob('*') if f.is_file()}
        check(before == after and hashlib.sha1(zp.read_bytes()).hexdigest() == zsha, '{source}: nothing written, the ZIP and its copy unchanged')
        rep = {k: v for k, v in r.items() if k not in ('source', 'user', 'subtitle', 'file')}
        check(set(r) - set(want) == {'source', 'user', 'subtitle', 'file'} and 'path' not in r and str(TMP) not in json.dumps(r)
              and str(TMP).replace('\\', '/') not in json.dumps(r) and not private(rep, ('1.2B+Mandy+Cars', 'memory.dat', str(TMP))),
              '{source}: no path in the answer; the user and file names only in its page fields, none in the report',
              (sorted(set(r) - set(want)), private(rep, ('1.2B+Mandy+Cars', 'memory.dat', str(TMP)))))
        # a Community save and a Friend save, stored in Save Swap's folder as job_comm_get and the friend job store them
        for kind, name, label, extra in (('community', 'save03.dat', 'Big garage 1.2B', {'id': 'c0ffee', 'subtitle': 'Doggie Bag'}),
                                         ('friend', 'save04.dat', 'Mandy', {})):
            top = app.SWAP_LIB / ('%s-test' % kind)
            (top / 'save').mkdir(parents=True)
            raw = (SAVE.parent / name).read_bytes()
            (top / 'save' / 'SARC0001').write_bytes(raw)
            (top / 'source.json').write_text(json.dumps(dict({'label': label, 'kind': kind, 'added': 1}, **extra)), 'utf-8')
            who = ('Community: ' if kind == 'community' else 'Friend: ') + label
            s2 = next((x for x in app.swap_sources() if x['user'] == who), None)
            code, r = post('/api/inspect', {'source': s2['id'] if s2 else ''})
            w2 = inspect_save.report(raw)
            rep2 = {k: v for k, v in r.items() if k not in ('source', 'user', 'subtitle', 'file')}
            check(s2 is not None and code == 200 and r.get('ok') and r.get('user') == who and r['sha1'] == w2['sha1'] and r['money'] == w2['money']
                  and (kind != 'community' or r.get('subtitle') == 'Doggie Bag') and not private(rep2, (label, 'SARC0001', str(TMP))),
                  '{source}: a %s save is inspected; its name only in the page fields' % kind, (code, r.get('error'), private(rep2, (label,))))
        code, r = post('/api/inspect', {'source': 'ffffffffffffffff'})
        check(code == 409 and r.get('error') == 'save_stale_item', '{source} not on this PC: save_stale_item', (code, r))
        code, r = post('/api/inspect', {'slot': 'sdimg_SAVEDATASARC0001'})
        check(code == 409 and r.get('error') == 'no_session', '{slot} with nothing downloaded: no_session', (code, r))
        # the page's own save: what is prepared for it, else the downloaded save; the slot stays as it was
        slot = {'file': 'sdimg_SAVEDATASARC0001', 'inner': SAVE.name, 'dir': str(SAVE.parent), 'items': [], 'locked': False,
                'modified': False, 'changes': [], 'account': '7d3f0a9c21b84e65', 'subtitle': 'Test save', 'revision': ''}
        app.STATE.update(session=str(TMP), slots=[slot])
        keep = json.dumps(slot, sort_keys=True)
        code, r = post('/api/inspect', {'slot': 'sdimg_SAVEDATASARC0001'})
        check(code == 200 and r.get('ok') and r.get('slot') == slot['file'] and r.get('subtitle') == 'Test save' and r.get('prepared') is False
              and r['sha1'] == want['sha1'] and r['basics'] == want['basics'], '{slot}: the report of the page\'s save', (code, r.get('error')))
        check('7d3f0a9c21b84e65' not in json.dumps(r) and str(SAVE.parent) not in json.dumps(r) and str(TMP) not in json.dumps(r)
              and set(r) - set(want) == {'slot', 'subtitle', 'file', 'prepared'} and not private({k: v for k, v in r.items() if k != 'file'}),
              '{slot}: no account id and no path in the answer', private(r))
        check(json.dumps(slot, sort_keys=True) == keep and SAVE.read_bytes() == b, '{slot}: the slot and its file stay as they were')
        prep = TMP / 'mod' / Path(slot['dir']).name / slot['inner']
        prep.parent.mkdir(parents=True)
        cut = (SAVE.parent / 'save03.dat').read_bytes()     # another game stands in for an edit prepared for the slot
        prep.write_bytes(cut)
        slot['modified'] = True
        code, r = post('/api/inspect', {'slot': 'sdimg_SAVEDATASARC0001'})
        check(code == 200 and r.get('prepared') is True and r['sha1'] == hashlib.sha1(cut).hexdigest(), '{slot} with changes ready: the prepared save is read')
        code, r = post('/api/inspect', {'slot': 'nope'})
        check(code == 409 and r.get('error') == 'bad_slot', '{slot} that is not on the page: bad_slot', (code, r))
        slot['locked'] = True
        code, r = post('/api/inspect', {'slot': 'sdimg_SAVEDATASARC0001'})
        check(code == 409 and r.get('error') == 'bad_slot', 'a locked slot: bad_slot', (code, r))
    finally:
        srv.shutdown()
        srv.server_close()
        app.DATA, app.SWAP_LIB = old[0], old[1]
        if old[2] is None:
            os.environ.pop('GSE_DOCUMENTS', None)
        else:
            os.environ['GSE_DOCUMENTS'] = old[2]
        app.STATE.clear()
        app.STATE.update(old[3])
        shutil.rmtree(TMP, ignore_errors=True)
        try:
            TMP.parent.rmdir()
        except OSError:
            pass


import app  # noqa: E402  (after the helpers: numbers() uses app.swap_info)


def main():
    if not SAVE.is_file():
        check(False, 'the save copy testdata\\page\\save02.dat is there')
    else:
        part_c()
        part_d()
    part_a_b()
    print('%d passed, %d failed (%.0f s)' % (len(PASSED), len(FAILED), time.monotonic() - T0), flush=True)
    return 1 if FAILED else 0


if __name__ == '__main__':
    sys.exit(main())
