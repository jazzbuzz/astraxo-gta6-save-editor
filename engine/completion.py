# Contains material adapted from Save Garage: Copyright (C) 2026 NotHGM (Save Garage, GPL-3.0, with the
# additional terms in NOTICE-SaveGarage), https://github.com/NotHGM/save-garage
# Based on Save Garage by NotHGM (https://github.com/NotHGM/save-garage)
# Modified by Astra XO (JazzBuzz), 2026-12. This is a modified version, not the official Save Garage;
# NotHGM does not make, check or support it. See NOTICE.md.
"""Completion tab (Trial, 2026-12-10; the owner: "i want all of these from his source ... in completion tab ... exactly
the work exactly from his source but in our font and style and credit him").

Everything that reads or writes a save here is Save Garage's own code (by NotHGM, GPL-3.0, engine/sgx, copied unchanged,
https://github.com/NotHGM/save-garage). This module only calls it the way his app does and checks the result again:

  read(b)            every part of the tab, as his /api/completion gives it (engine/app.py completion_readers): the 100%
                     checklist, stunts, compendium, map discoveries, challenges, gyms, meditation, robberies, fencing,
                     activities, hoops, vehicles, collectibles, cheats, missed events, story fixes, hideout watches,
                     Kenton's heist prep, optional tasks and gang operations. A part a save cannot show is None, and
                     'errors' says why; the others go on working.
  reapply(b)         the finished lines the same pick would still change (sgx/reapply.py); slower, asked on its own.
  preview(b, pick)   the checklist as it would be after the picks. Nothing is written.
  apply(b, pick)     (new bytes, log). All or nothing.

A pick is his page's draft, {part: choice}, for the parts in PICKS, plus 'stunts' {'groups': [...], 'options': {...}}:
his page asks for the stunt edits first and sends them as stats with 'stuntDiscovery'; here both are made from that one
entry, so no stat row ever comes from the page. Left out, read only or not offered here: the optional tasks and the gang
operations (his page says why: they cannot be completed by editing), the story fixes, the heist prep, the awards, the
hideout watches, and the collectibles outside COLLECT (the WAiNK scan family can stop Wyman's missions for good:
explore_trials.py offers that one, behind its gate).
Two of his undo repairs are offered in the collectibles part, as experiments ('repair', REPAIRS): 'wyman_shells' and
'hideout_watches' (sgx/collectibles2.py WYMAN'S SHELLS and HIDEOUT WATCHES); his 'card_items' and 'cards_back' are not.

After writing (_verify): the save loads, has the same sections in the same order, the story percentage is as before,
no weapon is gone (and every character our own reader sees weapons for is checked), the save's money is as before, and
the collectibles the editor leaves to the game were not marked (_coll_verify; the repairs: exactly his keys back).
"""
import money

PART_NAMES = {
    'stunts': 'Stunts', 'compendium': 'Compendium', 'discovery': 'Map discoveries', 'challenges': 'Challenges',
    'cheats': 'Cheats', 'awards': 'Awards', 'gyms': 'Gym memberships', 'activities': 'Meditation spots',
    'robberies': 'Robberies', 'fencing': 'Fencing', 'activities2': 'Activities', 'hoops': 'Basketball hoops',
    'vehicles': 'Vehicle compendium', 'collectibles': 'Collectibles', 'tasks': 'Optional tasks (the count)',
    'gangs': 'Gang operations', 'sidemissions': 'Optional tasks', 'missedEvents': 'Missed events',
    'storyFixes': 'Story fixes', 'hideoutWatches': 'Hideout watches', 'heistPrep': 'Heist prep'}
STUNT_TYPES = ('jumps', 'base', 'bridges')
PICKS = ('compendium', 'discovery', 'challenges', 'cheats', 'gyms', 'activities', 'robberies', 'fencing', 'activities2',
         'hoops', 'vehicles', 'collectibles', 'missedEvents')
COLLECT = ('magazines', 'bookswaps', 'cards', 'watches', 'magazinestyles', 'flamingos')
# what a part's choice may hold: the fields the page sends, nothing else. His code knows more (unnamed map groups,
# vehicles never seen in a save, card sets left one short, unlock extras ...): those are not offered here.
FIELDS = {
    'compendium': {'groups'}, 'discovery': {'categories'}, 'challenges': {'categories'}, 'cheats': {'cheats', 'story_flag'},
    'gyms': {'gyms'}, 'activities': {'spots', 'character'}, 'robberies': {'lines', 'vaults'}, 'fencing': {'lines', 'character'},
    'activities2': {'lines', 'level', 'unverified_ok', 'courses'}, 'hoops': {'hoops', 'scored', 'county_counters'},
    'vehicles': {'count'}, 'stunts': {'groups'},
    'collectibles': {'categories', 'card_items', 'watch_items', 'card_character', 'experimental', 'repair'}}
# his undo repairs offered here (2026-12-11, experimental), with the experiment name his apply wants for each
REPAIRS = {'wyman_shells': 'wymanshells', 'hideout_watches': 'hideoutwatches'}


class CompletionError(money.SaveError):
    """code = his error code (or 'bad_request', 'verify_failed', 'layout_changed'); part = the part it was about."""

    def __init__(self, code, part=None, detail=''):
        super().__init__(code)
        self.part, self.detail = part, detail


def _sg():
    from sgx import savedit
    return savedit


def readers(b, parts=None):
    """(key, reader) of every part, in his order: the checklist last, since it looks at what the others found."""
    from sgx import (activities, activities2, challenges, checklist, collectibles2, compendium, discovery, fencing,
                     gangs, gyms, heistprep, hideoutwatches, hoops, money as sgmoney, robberies, savedit,
                     sidemissions, socialposts, storyfixes, tasks, vehicles_compendium)
    return [('stunts', lambda: savedit.stunts(savedit.section(b, sgmoney.SEC_STAT))),
            ('compendium', lambda: compendium.read(b)), ('discovery', lambda: discovery.read(b)),
            ('challenges', lambda: challenges.read(b)), ('gyms', lambda: gyms.read(b)),
            ('activities', lambda: activities.read(b)), ('tasks', lambda: tasks.read(b)),
            ('gangs', lambda: gangs.read(b)), ('robberies', lambda: robberies.read(b)),
            ('fencing', lambda: fencing.read(b)), ('activities2', lambda: activities2.read(b)),
            ('hoops', lambda: hoops.read(b)), ('vehicles', lambda: vehicles_compendium.read(b)),
            ('collectibles', lambda: collectibles2.read(b)), ('missedEvents', lambda: socialposts.read(b)),
            ('storyFixes', lambda: storyfixes.read(b)), ('hideoutWatches', lambda: hideoutwatches.read(b)),
            ('heistPrep', lambda: heistprep.read(b)), ('cheats', lambda: challenges.read_cheats(b)),
            ('sidemissions', lambda: sidemissions.read(b)), ('checklist', lambda: checklist.read(b, parts=parts))]


def read(b):
    out, errors = {}, {}
    for key, fn in readers(b, out):
        try:
            out[key] = fn()
        except Exception as e:               # one part a save cannot show (an early save) leaves the rest working
            out[key], errors[key] = None, repr(e)[:200]
    out['errors'] = errors
    return out


# 2026-12-11: Save Garage 1.57.0's Apply again (sgx/reapply.py) also names three things this Completion offers no "Apply
# again" for. Two it does not apply (yet): the stunt challenge ticks ('stuntTicks', its /api/stunt-edits pick) and the
# shooting range rewards ('rangeRewards', an experiment); an "Apply again" there would write nothing here. Bret's target
# decks ('bret') it does apply, as an experiment: his counter, with unverified_ok (1.57.0's write raises the Total too),
# picked on its own row with the Experimental label. Only its "Apply again" is left out: that would be the experiment
# without its label
NOT_AGAIN = frozenset(('stuntTicks', 'rangeRewards', 'bret'))


def reapply(b):
    from sgx import reapply as again
    return {k: v for k, v in again.check(b).items() if k not in NOT_AGAIN}


def _edits(b, pick):
    """The edit savedit.apply takes for a pick; CompletionError('bad_request') for anything that is not one."""
    sv = _sg()
    from sgx import money as sgmoney
    if not isinstance(pick, dict) or not pick:
        raise CompletionError('bad_request')
    bad = sorted(str(k) for k in pick if k != 'stunts' and k not in PICKS)
    if bad:
        raise CompletionError('bad_request', bad[0])
    for k, fields in FIELDS.items():
        v = pick.get(k)
        if v and (not isinstance(v, dict) or any(not isinstance(f, str) or f not in fields for f in v)):
            raise CompletionError('bad_request', k)
    groups = (pick.get('compendium') or {}).get('groups', [])
    if not isinstance(groups, list) or any(g not in ('animals', 'weapons') for g in groups) or (pick.get('compendium') and not groups):
        raise CompletionError('bad_request', 'compendium')       # its vehicles go with 'vehicles', which keeps the counters right
    coll = pick.get('collectibles')
    if coll:
        rep = coll.get('repair', [])
        if not isinstance(rep, list) or len(set(map(str, rep))) != len(rep) or any(not isinstance(r, str) or r not in REPAIRS for r in rep):
            raise CompletionError('bad_request', 'collectibles')
        exp_ok = set(COLLECT) | {REPAIRS[r] for r in rep}
        if (not isinstance(coll.get('categories'), list) or any(c not in COLLECT for c in coll['categories'])
                or not isinstance(coll.get('experimental') or [], list) or any(c not in exp_ok for c in coll.get('experimental') or [])
                or not (coll['categories'] or rep)):
            raise CompletionError('bad_request', 'collectibles')
    edits, comp = {}, {k: v for k, v in pick.items() if k != 'stunts' and v}
    st = pick.get('stunts')
    if st:
        groups = st.get('groups')
        if not isinstance(groups, list) or not groups or len(set(map(str, groups))) != len(groups) \
                or any(g not in STUNT_TYPES for g in groups):
            raise CompletionError('bad_request', 'stunts')
        try:
            rows = sv.stunt_edits(sv.section(b, sgmoney.SEC_STAT), groups, {})
        except sgmoney.SaveError as e:
            raise CompletionError(str(e), 'stunts') from e
        if rows:
            edits['stats'] = rows
        comp['stuntDiscovery'] = list(groups)
    if comp:
        edits['completion'] = comp
    if not edits:
        raise CompletionError('bad_request')
    return edits


def _run(b, pick):
    """savedit.apply for a pick; his refusals as a CompletionError that names the part."""
    sv = _sg()
    edits = _edits(b, pick)
    try:
        return sv.apply(b, edits)
    except money.SaveError:
        raise
    except Exception as e:
        raise CompletionError(_code(e), _failed(b, pick), str(getattr(e, 'detail', '') or '')[:200]) from e


def _code(e):
    c = str(e)
    return c if c and len(c) < 60 and c.replace('_', '').isalnum() and c == c.lower() else 'layout_changed'


def _failed(b, pick):
    """The first part that is refused on its own (his completion_preview asks the same way), or None."""
    sv = _sg()
    for k, v in pick.items():
        if v:
            try:
                sv.apply(b, _edits(b, {k: v}))
            except Exception:
                return k
    return None


def _story(b):
    """The story part of the 100% figure, to see that no pick moved it."""
    from sgx import checklist
    r = checklist.read(b, items=False)
    return next(((x.get('value'), x.get('percent')) for x in r['lines'] if x.get('key') == 'story'), None)


def _armed(b):
    """The characters our own reader (money.py) sees weapon rows for. 2026-12-11, on the 584 saves on this PC: his
    held_weapons never came back empty, and lacked a character with weapons once, a save whose inventory his reader calls
    damaged (inventory_damaged); the weapon check would then have checked nothing for that character."""
    from sgx import featurelib as fl, guns
    try:
        invs = money._invs(fl.Save(b).text(guns.SEC))
        return {who for who, _, n in guns.CHARACTERS if n < len(invs) and money._weapons_owned(invs[n])}
    except Exception:                            # no inventory we read: his reader decides alone
        return set()


def _coll_state(b):
    """(tables, stats) of his collectibles section, or None when the save has none he reads."""
    from sgx import collectibles2 as c2, featurelib as fl
    try:
        s = fl.Save(b)
        return c2._tables(s.text(c2.SEC)), fl.Stats(s.text(fl.STATS))
    except Exception:
        return None


def _flags(tabs, name):
    from sgx import collectibles2 as c2
    return [int(x) for x in tabs[name]['cols'][c2.K_FLAGS][1]]


def _coll_fail(why):
    """verify_failed with detail 'collectibles'; why (which entry or counter) is kept for the tests and the log."""
    e = CompletionError('verify_failed', detail='collectibles')
    e.why = why
    return e


def _coll_verify(old, new, pick):
    """Our own guard (2026-12-11) for the collectibles the editor leaves to the game, so that an update of engine/sgx
    cannot change it unnoticed. None of these goes from not found to found:
      * a key of the 146 scan family while his scan gate is shut (money._coll_guard; the gate of the save before),
      * Wyman's five cars and the 15 shells of his collection (WYMAN_SHELLS_ALL),
      * a hideout watch key (HIDEOUT_WATCHES) whose hideout's watch slot is not taken.
    And no entry goes from found to not found but the keys his picked repairs reset (worked out here from the save
    before, with his own rules), each back to all zero; numcollected.collectibles and the styles line are never lower
    than before minus the hideout watches reset, and exactly that when a repair is picked and nothing is marked found."""
    from sgx import collectibles2 as c2
    was = _coll_state(old)
    if was is None:
        return
    now = _coll_state(new)
    if now is None:
        raise _coll_fail('table')
    (to, so), (tn, sn) = was, now
    U = 'U'
    fo, fn = {k: _flags(to, k) for k in ('U', 'I')}, {k: _flags(tn, k) for k in ('U', 'I')}
    if any(len(fo[k]) != len(fn[k]) for k in fo) or to[U]['pos'] != tn[U]['pos']:
        raise _coll_fail('layout')
    found = lambda f: f in (c2.DONE, c2.RETURNED)
    scans, wyman = money._coll_guard()
    try:
        gate = c2.scan_gate(to, so, money.SCAN_GATE)['open'] is True   # story and Wyman (money._coll_gate), not 1.57.0's story alone
    except Exception:
        gate = False
    guarded = set(wyman) | {k & 0xffffffff for k in c2.WYMAN_SHELLS_ALL} | (set() if gate else set(scans))
    guarded |= {c2.WATCHES[w] & 0xffffffff for owner, w in c2.HIDEOUT_WATCHES if not c2._hideout_watch_taken(sn, owner)}
    for k in guarded:
        for i in to[U]['pos'].get(k, ()):
            if not found(fo[U][i]) and found(fn[U][i]):
                raise _coll_fail('marked %08x' % k)
    # what his repairs may reset, from the save before
    rep = ((pick or {}).get('collectibles') or {}).get('repair') or []
    stamps = c2._stamps(to)
    reset = set()
    if 'wyman_shells' in rep:
        reset |= {k & 0xffffffff for k in c2.WYMAN_SHELLS_ALL if c2._swept(to, U, k, stamps)}
    hw = [h for h in c2._hideout_watches(to, so, stamps) if h['swept'] and not h['taken']] if 'hideout_watches' in rep else []
    reset |= {c2.WATCHES[h['watch']] & 0xffffffff for h in hw}
    reset_at = {to[U]['pos'][k][0] for k in reset}
    for name in ('U', 'I'):
        for i, (a, b) in enumerate(zip(fo[name], fn[name])):
            if found(a) and not found(b) and not (name == U and i in reset_at):
                raise _coll_fail('lowered %s%d' % (name, i))
    for i in reset_at:
        if c2._entry(tn, U, i) != (0, 0):
            raise _coll_fail('not reset %d' % i)
    marked = sum(1 for name in ('U', 'I') for a, b in zip(fo[name], fn[name]) if not found(a) and found(b))
    for what, before, after in (('collectibles', so.value(c2.NC, 'collectibles'), sn.value(c2.NC, 'collectibles')),
                                ('styles', c2._line(so, 'styles')['value'], c2._line(sn, 'styles')['value'])):
        if before is None or after is None:
            if before != after:
                raise _coll_fail(what)
            continue
        low = max(0, before - len(hw))
        if after < low or (rep and not marked and after != low):
            raise _coll_fail('%s %s -> %s' % (what, before, after))


def _verify(old, new, pick=None):
    from sgx import guns, money as sgmoney
    o, n = sgmoney._load(old), sgmoney._load(new)
    if [e[0] for e in o[0]] != [e[0] for e in n[0]]:
        raise CompletionError('verify_failed', detail='sections')
    if _story(old) != _story(new):
        raise CompletionError('verify_failed', detail='story')
    held = guns.held_weapons(old)
    if _armed(old) - set(held):                  # a character with weapons his reader can't read: nothing would be checked
        raise CompletionError('verify_failed', detail='weapons')
    try:
        guns.check_kept(held, guns.held_weapons(new), strict=False)
    except money.SaveError:
        raise
    except Exception as e:                       # his own error type: a named refusal, never an unknown failure
        raise CompletionError('verify_failed', detail='weapons') from e
    a, c = ([(x['kind'], x['value']) for x in money.scan(x_)['items'] if x['kind'] in ('cash', 'bank', 'savings', 'clean')]
            for x_ in (old, new))
    if a != c:
        raise CompletionError('verify_failed', detail='money')
    _coll_verify(old, new, pick)


def apply(b, pick):
    nb, log = _run(b, pick)
    if nb == b:
        return b, []
    _verify(b, nb, pick)
    return nb, log


def preview(b, pick):
    from sgx import checklist
    try:
        nb, log = _run(b, pick)
    except CompletionError as e:
        return {'ok': False, 'code': str(e), 'part': e.part, 'name': PART_NAMES.get(e.part), 'detail': e.detail}
    r = checklist.read(nb, items=False)
    return {'ok': True, 'changes': len(log) if nb != b else 0, 'overall': r['overall'],
            'lines': [{k: x.get(k) for k in ('key', 'value', 'of', 'percent', 'done')} for x in r['lines']]}
