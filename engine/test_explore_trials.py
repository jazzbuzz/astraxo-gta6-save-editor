# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these lines and every other credit in this file.
"""Exploration pack (Trial, 2026-12-10, engine/explore_trials.py and the six modules by Whiteshark in engine/contrib).
Uses saves on this PC read only; nothing is written back, nothing is sent anywhere.
Run: python -I engine/test_explore_trials.py          (a sample of the saves, a few minutes)
     python -I engine/test_explore_trials.py --all    (the per-save checks on every save, slow)
     python -I engine/test_explore_trials.py --only=e450923e,0a1b    (the per-save checks on the saves whose sha1
                                                      starts so; the checks that need a mixed sample are left out)"""
import hashlib
import os
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
import money  # noqa: E402
import explore_trials as xt  # noqa: E402
from sgx import featurelib as fl, collectibles2 as coll, activities2 as act  # noqa: E402
from contrib import standout_discovery as sd, stunt_completion as sc, waink_scans as ws  # noqa: E402
from contrib import activities_complete as ac, fishing_log as fi, explore_unlock as ex, standout_table  # noqa: E402,F401

PASS, FAIL = [], []
ALL = '--all' in sys.argv[1:]
ONLY = [x.lower() for a in sys.argv[1:] if a.startswith('--only=') for x in a.split('=', 1)[1].split(',') if x]
T0 = time.time()
FIVE = xt.IDS[:-1]
CONTRIB = ('standout_discovery', 'standout_table', 'stunt_completion', 'waink_scans', 'activities_complete',
           'fishing_log', 'explore_unlock')
SGX_NAMES = {p.stem for p in (HERE / 'sgx').glob('*.py')}


def check(ok, name, detail=''):
    (PASS if ok else FAIL).append(name)
    if not ok:
        print('FAIL', name, str(detail)[:300])


def raised(fn, *args):
    """(class name, code, the error) of what fn(*args) raises, or ('none', None, None) when it raises nothing."""
    try:
        fn(*args)
    except Exception as e:
        return type(e).__name__, str(e), e
    return 'none', None, None


def saves():
    """(sha1, path) of each distinct save on this PC, found the way test_medals.py finds them."""
    roots = [Path.home() / 'GTA6SaveEditor', Path.home() / 'Documents' / 'GTA VI Saves', HERE / 'testdata']
    seen = set()
    for root in roots:
        for dp, _, fn in os.walk(root):
            if '.secrets' in dp:
                continue
            for f in sorted(fn):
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
                    yield h, p


def secmap(b):
    ents, secs, *_ = money._load(b)
    return [e[0] & 0xffffffff for e in ents], secs


def stats(b):
    return fl.Stats(fl.Save(b).text(fl.STATS))


def by_kind(rows):
    return {r['kind']: r for r in rows}


def why(e):
    return '%s %s %s' % (type(e).__name__, e, getattr(e, 'detail', ''))


# A1. ids, names, choices
check(xt.IDS == ('uniquecars', 'stunts', 'waink', 'activities', 'fishing', 'explore'), 'the six ids, in order', xt.IDS)
check(money.EXPLORE_KINDS == xt.IDS, 'money.EXPLORE_KINDS is explore_trials.IDS', money.EXPLORE_KINDS)
check(set(xt.NAMES) == set(xt.IDS) and set(xt.CHOICE) == set(xt.IDS), 'NAMES and CHOICE have exactly the six ids')
check(xt.CHOICE['stunts'].get('fillRecords') is False, 'stunts: no made-up records (fillRecords off)')
check(xt.CHOICE['activities'].get('fillTimes') is False, 'activities: no made-up times (fillTimes off)')
_e = xt.CHOICE['explore']
check(_e.get('fillStuntRecords') is False and _e.get('fillActivityTimes') is False and _e.get('unverifiedWeapons') is False,
      'explore: no made-up records or times, no unverified weapons', _e)
check(not any(isinstance(c, dict) and ('force' in c or 'wainkForce' in c) for c in xt.CHOICE.values()),
      'no choice has force or wainkForce')

# A2. the unique cars table
_ids = [r[0] for r in standout_table.ROWS]
check(len(standout_table.ROWS) == 280, 'standout_table: 280 rows', len(standout_table.ROWS))
check(len(set(_ids)) == len(_ids), 'standout_table: preset ids all different')
check(standout_table.EXTRA == (0x6ee4bce0,), 'standout_table: EXTRA is 0x6ee4bce0', standout_table.EXTRA)
_tab, _meta = sd._load_table()
check(len(_tab) == 281 and len({x['hash'] for x in _tab}) == 281, 'standout list: 281 entries, hashes all different',
      len(_tab))
_bad = [x['preset_id'] for x in _tab if x['preset_id']
        and x['hash'] != fl.joaat('vehiclepreset_' + x['preset_id']) & 0xffffffff]
check(not _bad, 'standout list: each hash is joaat("vehiclepreset_" + preset id)', _bad[:3])
check(sum(sd.PAGES.values()) == 281 and len(sd.PAGES) == 25, 'the 25 Standout pages add up to 281',
      (len(sd.PAGES), sum(sd.PAGES.values())))
_cv = [x for x in _tab if x['hash'] == 0x61b99994]
check(len(_cv) == 1 and 'Crushed Velvet' in _cv[0]['display'], 'the Crushed Velvet Double-T is 0x61b99994', _cv)

# A3. where the contributed modules live and how they import
for name in CONTRIB:
    f = HERE / 'contrib' / (name + '.py')
    check(f.is_file(), 'contrib/%s.py exists' % name)
    check(not (HERE / 'sgx' / (name + '.py')).exists(), '%s.py is not in engine/sgx' % name)
    _src = f.read_text(encoding='utf-8') if f.is_file() else ''
    _rel = [ln for ln in _src.splitlines() if ln.startswith('from . import')
            and any(n.strip() in SGX_NAMES for n in ln[len('from . import'):].split(','))]
    check(not _rel, '%s: Save Garage modules come "from sgx import", not "from . import"' % name, _rel)

# A4. bad calls
for args, what in (((b'', []), 'no ids'), ((b'x', ['nope']), 'an unknown id'), ((b'x', 'explore'), 'a string, not a list')):
    cls, code, e = raised(xt.apply, *args)
    check(isinstance(e, xt.ExploreError) and code == 'failed', 'apply with %s: ExploreError failed' % what, (cls, code))
check(xt.rows(b'not a save') == [], 'rows of something not a save: []')
check(xt.read(b'not a save') == {'rows': []}, 'read of something not a save: no rows')

# B. saves on this PC: the list, and the sample
m = xt._mods()
COLL = coll.SEC & 0xffffffff
found = sorted(saves())


def quick(b):
    """A quick guess at the WAiNK row ('locked' | 'open0' | 'one' | None), so that the slow rows() runs only on
    candidates; a save goes into a group by what rows() really says."""
    try:
        g = xt._gate(m, b)['open']
        w = xt._info(m, 'waink', b)
    except Exception:
        return None
    if w is None:
        return None
    left = w['have'] < w['all'] or w['map'] > 0
    return ('open0' if left else 'one') if g else ('locked' if left else 'one')


def real(rows):
    w = by_kind(rows).get('waink')
    if w is None:
        return None
    if w.get('locked'):
        return 'locked'
    return 'open0' if w['value'] == 0 else 'one'


def reads(b):
    try:
        money.scan(b)
        return True
    except Exception:
        return False


WANT = {'locked': 3, 'open0': 3, 'one': 2}
sample, got, more, looked, readable = [], {'locked': 0, 'open0': 0, 'one': 0}, 0, 0, 0
if ONLY:
    for h, p in found:
        if any(h.startswith(x) for x in ONLY):
            looked += 1
            if reads(p.read_bytes()):
                readable += 1
                sample.append((h, p))
    check(len(sample) >= 1, '--only: at least one such save is here and money.scan reads it', (ONLY, looked, readable))
elif ALL:
    for h, p in found:
        looked += 1
        if reads(p.read_bytes()):
            readable += 1
            sample.append((h, p))
else:
    # One pass in sha1 order, stopping when the sample is full: money.scan and rows() cost about a second a save,
    # too slow for all of them in the default run. A save is kept only when money.scan reads it.
    for h, p in found:
        if all(got[k] >= WANT[k] for k in WANT) and more >= 4:
            break
        looked += 1
        b = p.read_bytes()
        g = quick(b)
        ok = None
        if g in got and got[g] < WANT[g]:
            ok = reads(b)
            readable += ok
            r = real(xt.rows(b)) if ok else None
            if r in got and got[r] < WANT[r]:
                sample.append((h, p))
                got[r] += 1
                continue
        if more < 4:
            if ok is None:
                ok = reads(b)
                readable += ok
            if ok:
                sample.append((h, p))
                more += 1
    check(got['locked'] >= 1, 'the sample has a save with WAiNK locked', got)
    check(got['open0'] >= 1, 'the sample has a save with the scan gate open and WAiNK to do', got)

patched = filled = forced = nopages = lacked = 0
count = {'locked': 0, 'open0': 0, 'one': 0, None: 0}
for h, p in sample:
    b = p.read_bytes()
    t = h[:8]
    rows = xt.rows(b)
    rk = by_kind(rows)
    count[real(rows)] += 1
    gate = xt._gate(m, b)
    facts = xt._facts(m, b)
    ids0, secs0 = secmap(b)

    # B1. the rows
    plain = money.scan(b)['items']
    check(not [x for x in plain if x.get('kind') in money.EXPLORE_KINDS], '%s: a plain scan has no pack rows' % t)
    pack = [x for x in money.scan(b, {'explore': True})['items'] if x.get('kind') in money.EXPLORE_KINDS]
    check(sorted(pack, key=lambda x: x['kind']) == sorted(rows, key=lambda x: x['kind']),
          '%s: the editor scan with explore on has the pack rows' % t, [x['kind'] for x in pack])
    bad = [r.get('kind') for r in rows if not (r.get('src') == r.get('kind') and r.get('inv') == 0 and r.get('idx') == 0
           and r.get('max') == 1 and r.get('value') in (0, 1) and r.get('kind') in xt.NAMES
           and r.get('name') == xt.NAMES[r['kind']])]
    check(not bad, '%s: every row: src = kind, inv 0, idx 0, max 1, value 0 or 1, its name' % t, bad)
    check(len(rk) == len(rows), '%s: kinds all different' % t, [r['kind'] for r in rows])
    r1 = xt.rows(b)
    if r1:
        r1[0]['value'] = 99
        r1.append({'kind': 'junk'})
    check(xt.rows(b) == rows, '%s: rows hands out copies' % t)
    if 'uniquecars' in rk:
        u = rk['uniquecars']
        check(type(u.get('have')) is int and u.get('all') == 281 and 'pages' in u, '%s: uniquecars row fields' % t, u)
    # A save without all 25 Standout page counters (1 real save in 572) with cars still to list: listing them would
    # leave the page counts behind, so unique cars has no row and is refused, and so is the bundle that needs it.
    _r = sd.read(b)
    if _r['pages']['low'] is None and _r['missing']:
        nopages += 1
        check('uniquecars' not in rk and 'explore' not in rk,
              '%s: no page counters: no unique cars row, no explore row' % t, sorted(rk))
        cls, code, e = raised(sd.apply, b, {'flag': 3})
        check(isinstance(e, fl.FeatureError) and code == 'layout_changed',
              '%s: no page counters: his module refuses (layout_changed)' % t, (cls, code))
        for ids in (['uniquecars'], ['explore'], ['stunts', 'uniquecars']):
            cls, code, e = raised(xt.apply, b, ids)
            check(isinstance(e, xt.ExploreError) and code == 'layout',
                  '%s: no page counters: apply %s refuses (layout), nothing written' % (t, '+'.join(ids)), (cls, code))
    # a row that is missing: the part cannot run here, and then the bundle has a row only when it runs itself
    if [k for k in FIVE if k not in rk] and 'explore' in rk:
        cls, code, e = raised(ex.apply, b, dict(xt.CHOICE['explore']))
        check(e is None, '%s: a part has no row: the explore row is there only when the bundle runs' % t, (cls, code))
    if 'stunts' in rk:
        u = rk['stunts']
        check(all(k in u for k in ('have', 'all', 'map')), '%s: stunts row fields' % t, u)
    if 'waink' in rk:
        u = rk['waink']
        wt = u.get('waiting')
        check(all(k in u for k in ('have', 'map')) and u.get('all') == 146 and type(u.get('locked')) is bool
              and isinstance(wt, list) and set(wt) <= {'story', 'wyman'} and bool(wt) == u.get('locked'),
              '%s: waink row fields (waiting only when locked)' % t, u)
    if 'activities' in rk:
        u = rk['activities']
        ln = u.get('lines')
        check(isinstance(ln, list) and [x.get('key') for x in ln] == ['races', 'racechallenges', 'shootingranges', 'drones']
              and all(isinstance(x, dict) and set(x) == {'key', 'name', 'have', 'all'} for x in ln) and 'closed' in u,
              '%s: activities row: the four lines and closed' % t, u)
    if 'fishing' in rk:
        u = rk['fishing']
        check(isinstance(u.get('have'), int) and isinstance(u.get('all'), int) and u['have'] <= u['all'],
              '%s: fishing row: have <= all' % t, u)
    if 'explore' in rk:
        u = rk['explore']
        check(isinstance(u.get('parts'), list) and type(u.get('wainkLocked')) is bool
              and ('waink' not in rk or u['wainkLocked'] == rk['waink']['locked']),
              '%s: explore row: parts and wainkLocked (as the waink row)' % t, u)

    # B2 and B3. each single feature
    for kind in FIVE:
        if kind not in rk:
            continue
        row = rk[kind]
        if row['value'] == 1:
            try:
                out = xt.apply(b, [kind])[0]
                check(out is b or out == b, '%s %s: done already, apply changes nothing' % (t, kind))
            except Exception as e:
                check(False, '%s %s: done already, apply changes nothing' % (t, kind), why(e))
            continue
        if row.get('locked'):
            continue
        try:
            out, log = xt.apply(b, [kind])
        except Exception as e:
            check(False, '%s %s: apply works' % (t, kind), why(e))
            continue
        check(out != b, '%s %s: apply changes the save' % (t, kind))
        check(log.get('ids') == [kind], '%s %s: log names it' % (t, kind), log.get('ids'))
        after = by_kind(xt.rows(out)).get(kind)
        check(after is not None and after['value'] == 1, '%s %s: its row is done after' % (t, kind), after)
        check(xt.apply(out, [kind])[0] == out, '%s %s: a second run changes nothing' % (t, kind))
        ids1, secs1 = secmap(out)
        may = m.allowed(kind)
        moved = [hex(x) for n, x in enumerate(ids0) if x not in may and secs0[n] != secs1[n]] if ids1 == ids0 else ['order']
        check(ids1 == ids0 and not moved, '%s %s: only its own sections change' % (t, kind), moved)
        check(xt._facts(m, out) == facts, '%s %s: story percent and Wyman cars not moved' % (t, kind))
        check(reads(out), '%s %s: the editor reads the result' % (t, kind))
        s0, s1 = stats(b), stats(out)
        if kind == 'uniquecars':
            r0, r2 = sd.read(b), sd.read(out)
            check(r2['present'] == r2['of'] == 281 and r2['pages']['low'] == 0,
                  '%s uniquecars: all 281 listed, pages full' % t, (r2['present'], r2['of'], r2['pages']))
            v0, v1 = s0.value('studied', 'vehicles'), s1.value('studied', 'vehicles')
            check(isinstance(v0, (int, float)) and v1 == v0 + r0['missing'],
                  '%s uniquecars: studied.vehicles up by the cars added' % t, (v0, v1, r0['missing']))
            low = [hex(q) for q in sd.PAGES if (s1.value('studied', q) or 0) < (s0.value('studied', q) or 0)]
            check(not low, '%s uniquecars: no Standout page went down' % t, low)
            off = [hex(q) for q in sd.PAGES if s1.value('studied', q) != sd.PAGES[q]]
            check(not off, '%s uniquecars: every Standout page at its full value' % t, off)
        elif kind == 'stunts':
            z0, z1 = sc.read(b)['zeroRecords'], sc.read(out)['zeroRecords']
            check(z1 == z0, '%s stunts: no made-up records' % t, (z0, z1))
        elif kind == 'activities':
            ch = [c for c, _ in act.RACE_CHALLENGES if s1.value('besttime', c) != s0.value('besttime', c)]
            check(not ch, '%s activities: no made-up race times' % t, ch[:3])
        elif kind == 'waink':
            w = ws.read(out)
            check(w['scanFamily']['found'] == 146 and all(c['state'] == 'complete' for c in w['mapDiscovery'].values()),
                  '%s waink: all 146 scans and both map groups complete' % t, (w['scanFamily']['found'], w['mapDiscovery']))
        elif kind == 'fishing':
            check(fi.read(out)['emptyLargestCaught'] == 0, '%s fishing: no empty largest caught' % t)

    # B4. explore everything
    wl = rk.get('waink', {}).get('locked') is True
    if 'explore' in rk and rk['explore']['value'] == 0:
        try:
            out, log = xt.apply(b, ['explore'])
        except Exception as e:
            out = None
            check(False, '%s explore: apply works' % t, why(e))
        if out is not None:
            check(out != b, '%s explore: apply changes the save' % t)
            r2 = by_kind(xt.rows(out))
            left = [k for k, r in r2.items() if r['value'] != 1 and not (k == 'waink' and wl)]
            check(not left, '%s explore: every row done after' % t, left)
            if wl:
                w2 = r2.get('waink') or {}
                check(w2.get('locked') is True and w2.get('value') == 0 and w2.get('have') == rk['waink']['have'],
                      '%s explore: a locked WAiNK stays locked and untouched' % t, w2)
            check(xt.apply(out, ['explore'])[0] == out, '%s explore: a second run changes nothing' % t)
            ids1, secs1 = secmap(out)
            may = m.allowed('explore')
            moved = ([hex(x) for n, x in enumerate(ids0) if x not in may and secs0[n] != secs1[n]]
                     if ids1 == ids0 else ['order'])
            check(ids1 == ids0 and not moved, '%s explore: only its own sections change' % t, moved)
            check(xt._facts(m, out) == facts, '%s explore: story percent and Wyman cars not moved' % t)
            if not gate['open']:
                n = ids0.index(COLL) if COLL in ids0 else None
                check(n is not None and ids1 == ids0 and secs0[n] == secs1[n],
                      '%s explore, gate closed: collectibles not touched' % t)
                check(log['done'][0]['skipped'] == ['waink_skipped'], '%s explore, gate closed: WAiNK skipped' % t,
                      log['done'])

    # B5. locked WAiNK
    if not gate['open'] and wl:
        cls, code, e = raised(xt.apply, b, ['waink'])
        check(isinstance(e, xt.ExploreError) and code == 'locked', '%s: WAiNK locked: apply refuses (locked)' % t,
              (cls, code))
        cls, code, e = raised(xt.apply, b, ['uniquecars', 'waink'])
        check(isinstance(e, xt.ExploreError) and code == 'locked', '%s: WAiNK locked: all or nothing (locked)' % t,
              (cls, code))
        ch = {'src': 'waink', 'inv': 0, 'idx': 0, 'value': 0, 'newValue': 1}
        cls, code, e = raised(money.patch, b, [ch], {'explore': True})
        check(isinstance(e, money.SaveError) and code == 'explore_locked', '%s: WAiNK locked: money.patch refuses' % t,
              (cls, code))
        cls, code, e = raised(ws.apply, b, True)
        check(isinstance(e, fl.FeatureError) and code == 'mission_scans', '%s: WAiNK locked: his module refuses too' % t,
              (cls, code))

    # B6. through money.patch
    if patched < 2 and rk.get('uniquecars', {}).get('value') == 0:
        patched += 1
        ch = {'src': 'uniquecars', 'inv': 0, 'idx': 0, 'value': 0, 'newValue': 1}
        try:
            out, log = money.patch(b, [ch], {'explore': True})
            xl = [x for x in log if x.get('what') == 'explore']
            check(len(xl) == 1 and xl[0].get('trial') is True and xl[0].get('ids') == ['uniquecars'],
                  '%s: money.patch logs it once, as a trial' % t, xl)
            u2 = by_kind(xt.rows(out)).get('uniquecars')
            check(u2 is not None and u2['value'] == 1, '%s: money.patch: unique cars done after' % t, u2)
        except Exception as e:
            check(False, '%s: money.patch with explore on works' % t, why(e))
        for args, what in (((b, [ch]), 'without explore on'),
                           ((b, [dict(ch, value=1)], {'explore': True}), 'with a stale value'),
                           ((b, [dict(ch, newValue=2)], {'explore': True}), 'with newValue 2')):
            cls, code, e = raised(money.patch, *args)
            check(isinstance(e, money.SaveError) and code == 'stale_item', '%s: money.patch %s: stale_item' % (t, what),
                  (cls, code))

    # B7. never forced
    if forced < 1:
        forced += 1
        cls, code, e = raised(ws.apply, b, {'force': True})
        check(isinstance(e, fl.FeatureError) and code == 'not_offered', '%s: WAiNK force is not offered' % t, (cls, code))
        cls, code, e = raised(ex.apply, b, {'wainkForce': True})
        check(isinstance(e, fl.FeatureError) and code == 'not_offered', '%s: explore wainkForce is not offered' % t,
              (cls, code))

    # B8. one run of the record fill settles it (it took four)
    if filled < 2:
        filled += 1
        try:
            o1, _ = sc.apply(b, True)
            o2, _ = sc.apply(o1, True)
            check(o2 == o1, '%s: stunts with fillRecords: one run settles it' % t)
        except Exception as e:
            check(False, '%s: stunts with fillRecords works' % t, why(e))

    # B9. a save that lacks a Standout page counter, made here on a normal save by asking for one page more than any
    # save has: unique cars is refused whole (never the cars without the page counts), the bundle with it, the other
    # cards stay as they are; and a list that is complete already just counts as done.
    if lacked < 1 and rk.get('uniquecars', {}).get('value') == 0 and rk.get('explore', {}).get('value') == 0:
        lacked += 1
        try:
            full = xt.apply(b, ['uniquecars'])[0]          # with all 25 pages there: the complete list, for the end
        except Exception:
            full = None
        pages = dict(sd.PAGES)
        sd.PAGES[0x0BADC0DE] = 0
        xt._CACHE.clear()
        try:
            r = sd.read(b)
            check(r['pages']['low'] is None and r['missing'] > 0, '%s B9: the save now lacks a page counter' % t, r['pages'])
            cls, code, e = raised(sd.apply, b, {'flag': 3})
            check(isinstance(e, fl.FeatureError) and code == 'layout_changed', '%s B9: his module refuses (layout_changed)' % t,
                  (cls, code))
            cls, code, e = raised(ex.apply, b, dict(xt.CHOICE['explore']))
            check(isinstance(e, fl.FeatureError) and code == 'layout_changed', '%s B9: his bundle refuses too' % t, (cls, code))
            k9 = by_kind(xt.rows(b))
            check('uniquecars' not in k9 and 'explore' not in k9, '%s B9: no unique cars row, no explore row' % t, sorted(k9))
            check(all(k9.get(k) == rk.get(k) for k in ('stunts', 'waink', 'activities', 'fishing')),
                  '%s B9: the other four rows are as before' % t, sorted(k9))
            for ids in (['uniquecars'], ['explore'], ['stunts', 'uniquecars']):
                cls, code, e = raised(xt.apply, b, ids)
                check(isinstance(e, xt.ExploreError) and code == 'layout',
                      '%s B9: apply %s refuses (layout)' % (t, '+'.join(ids)), (cls, code))
            ch = {'src': 'uniquecars', 'inv': 0, 'idx': 0, 'value': 0, 'newValue': 1}
            cls, code, e = raised(money.patch, b, [ch], {'explore': True})
            check(isinstance(e, money.SaveError) and code == 'stale_item', '%s B9: money.patch: no such row (stale_item)' % t,
                  (cls, code))
            ch = {'src': 'explore', 'inv': 0, 'idx': 0, 'value': 0, 'newValue': 1}
            cls, code, e = raised(money.patch, b, [ch], {'explore': True})
            check(isinstance(e, money.SaveError) and code == 'stale_item', '%s B9: money.patch explore: no such row' % t,
                  (cls, code))
            if rk.get('stunts', {}).get('value') == 0:
                o9 = xt.apply(b, ['stunts'])[0]
                check(o9 != b and sd.read(o9)['present'] == sd.read(b)['present'],
                      '%s B9: another card still works and lists no car' % t)
            check(full is not None, '%s B9: unique cars worked with all 25 pages there' % t)
            if full is not None:                          # every car listed already: nothing to do, shown done
                check(sd.apply(full, {'flag': 3})[0] == full, '%s B9: a complete list: his module has nothing to do' % t)
                u9 = by_kind(xt.rows(full)).get('uniquecars')
                check(u9 is not None and u9['value'] == 1, '%s B9: a complete list: the row is there, done' % t, u9)
                check(xt.apply(full, ['uniquecars'])[0] == full, '%s B9: a complete list: apply changes nothing' % t)
                if rk.get('stunts', {}).get('value') == 0:
                    try:
                        o9 = xt.apply(full, ['uniquecars', 'stunts'])[0]
                        check(o9 != full and sd.read(o9)['present'] == 281,
                              '%s B9: a complete list: another card with it passes the check after writing' % t)
                    except Exception as e:
                        check(False, '%s B9: a complete list: another card with it works' % t, why(e))
        finally:
            sd.PAGES.clear()
            sd.PAGES.update(pages)
            xt._CACHE.clear()
        check(sd.PAGES == pages and len(sd.PAGES) == 25 and by_kind(xt.rows(b)) == rk, '%s B9: the 25 pages are back' % t)

if not ONLY:                                              # a picked save need not have the rows these two need
    check(patched >= 1, 'money.patch tried on at least 1 save', patched)
    check(lacked >= 1, 'a save without a page counter was tried (B9)', lacked)

# C. the end
print('  (%d distinct saves found, %d looked at, %d read by money.scan, %d tested%s: %d WAiNK locked, %d gate open with '
      'WAiNK to do, %d WAiNK done, %d no WAiNK row; %d without all Standout page counters; %.0f s)'
      % (len(found), looked, readable, len(sample), ' (--only)' if ONLY else ' (--all)' if ALL else '', count['locked'], count['open0'],
         count['one'], count[None], nopages, time.time() - T0))
print('%d passed, %d failed' % (len(PASS), len(FAIL)))
sys.exit(1 if FAIL else 0)
