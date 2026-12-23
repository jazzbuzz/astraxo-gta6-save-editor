# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
"""2026-12-22 MONSTERS AND ANIMALS (engine/animals.py, read only). Astra XO by JazzBuzz, GPL-3.0.

Part A (no save): every row has the fields the page reads; ids are unique; a row that can go on names one of the four existing writers
  and a row that can't has a reason and no way to write; no code of XENO's animal parts is offered anywhere (none has a drawing record);
  the 269 head codes are there; the ten best are rows that can go on; the mascot heads' pieces point at their other ways.
Part B (the real test saves of testdata, learn and vehicles, about 18, read only, in memory; the app's own Prepare on a temp folder, as
  test_stay_on.App does): on each save, offer(b) reads; then through the app's Prepare with the row's own 'how', unchanged:
  wheel   a mascot head on Jason's wheel: read back on the list and as 'on'; taken out again: the save before, byte for byte
  look    a monster look (Lucia and Jason): reads as that look; the own look again: reads as 'own'
  outfit  the game's Mascot outfit: the Saved Outfits list holds it; cleared again: the list as before
  piece   Lucia's animal onesie (Wear it now): worn; taken off: not worn
  swap    a monster look and a mascot head in ONE Prepare: both read back
  game    after what a save in the game does (test_stay_on.game_saves): the head, the look and the onesie are still there
Run: python -B -X utf8 engine/test_animals.py        (4 processes)"""
import json
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.stdout.reconfigure(errors='replace')
ROOTS = [HERE / 'testdata', Path.home() / 'Desktop' / 'gta6-save-editor-main' / 'engine' / 'testdata']     # (a worktree has no testdata)
WRITERS = {'characters', 'maskWheel', 'named', 'wearNow'}
FIELDS = {'id', 'name', 'who', 'kind', 'place', 'state', 'why', 'seen', 'saves', 'pic', 'codes', 'how', 'also', 'drops'}


class Tell:
    def __init__(self):
        self.ok, self.bad = 0, []

    def __call__(self, c, what, more=''):
        if c:
            self.ok += 1
        else:
            self.bad.append('%s %s' % (what, str(more)[:200]))
        return c


def saves():
    out = []
    for sub in ('learn', 'vehicles'):
        for r in ROOTS:
            got = sorted((r / sub).glob('save*.dat'))
            if got:
                out += [str(p) for p in got]
                break
    return out


def part_a():
    import animals as A
    import animals_data as D
    t = Tell()
    o = A.offer(None, True)
    r = o['rows']
    t(all(FIELDS <= set(x) for x in r), 'every row has the fields')
    t(len({x['id'] for x in r}) == len(r), 'ids are unique')
    can = [x for x in r if x['state'] != 'no']
    t(all(x['how'] and x['how']['writer'] in WRITERS for x in can), 'a row that can go on names an existing writer')
    t(all(x['why'] and not x['how'] for x in r if x['state'] == 'no'), 'a row that cannot has a reason and no way to write')
    xeno = {k for _, _, _, cs in D.XENO_PARTS for k in cs}
    t(len(xeno) == 1240 and sum(len(cs) for _, p, _, cs in D.XENO_PARTS if p == 'head') == 269, '1,240 animal codes, 269 of heads')
    t(not any(set(x['codes']) & xeno for x in can), 'no animal part code is offered')
    from sgx164 import charlooks as CL
    t(not xeno & set(CL.ALL_CACHE), 'no animal part code has a drawing record here (else it should be offered)')
    t(D.SAVES >= 500 and not [k for k in xeno if D.ANY.get(k)], 'no real save scanned holds an animal part code', [k for k in xeno if D.ANY.get(k)][:5])
    ids = {x['id']: x for x in r}
    t(len(o['best']) == 10 and all(ids[i]['state'] != 'no' for i in o['best']), 'ten best, all can go on', o['best'])
    t(set(ids['piece-b6f2da7a']['also']) >= {'wheel-jason-b6f2da7a', 'outfit-1-4'}, 'the wolf head piece points at the wheel and the Mascot outfit')
    t(sum(x['kind'] == 'look' for x in r) == 16, '16 monster looks')
    outfits = [x for x in can if x['kind'] == 'outfit']; own = [x['pic'] for x in outfits]
    t(len(outfits) >= 13 and all(own) and ids['outfit-0-30011']['pic'] == 'masksmasquerade_fr1_011' and ids['outfit-0-30012']['pic'] == 'shadesnovelty_fr1_001' and ids['outfit-1-30001']['pic'] == 'masksnovelty_mr1_059',
      '2026-12-23: every costume outfit has a picture: its own, else of its mask, glasses or horns, else of its costume', [(x['id'], x['pic']) for x in outfits if not x['pic']])
    t(len(A.offer()['rows']) < len(r) and A.offer()['counts'] == o['counts'], 'the short list counts the same')
    return t.ok, t.bad


def _named_held(b, nth, n):
    import money as M
    import neon_outfits as N
    ents, secs, *_ = M._load(b)
    e = N._outfit_entries(secs[M._sec(ents, N.SEC_LOOKS)])[nth]
    o = next(x for x in N.named_offer(nth) if x['n'] == n)
    forms = set(N._forms(o))
    return [x for x in e['slots'] if not N._vacant(x) and N._rec(x) in forms]


def one(path):
    import animals as A
    import characters as C
    import maskwheel as MW
    import money as M
    import neon_outfits as N
    import test_stay_on as T
    import wear_now as W
    t, name = Tell(), Path(path).parent.name + '/' + Path(path).name
    b = Path(path).read_bytes()
    app = T.App()
    o = A.offer(b)
    ids = {x['id']: x for x in o['rows']}
    t(set(o['characters']) == {'lucia', 'jason'}, name + ' offer reads the save')
    looks = {x['inv']: x for x in M.npc_look_items(b)}

    def prep(body):
        r = app.prepare(b if 'from' not in body else body.pop('from'), body)
        return r[0] if isinstance(r[0], bytes) else (None, getattr(r[0], 'args', r[0]))

    done = []
    # wheel
    w = ids['wheel-jason-b6f2da7a']
    if w['state'] != 'no' and not w.get('on'):
        z = prep({'maskWheel': [w['how']['want']]})
        if t(isinstance(z, bytes), name + ' wheel: Prepare takes the head', z):
            on = [x['item'] for x in MW.read(z)['characters']['jason']['rows']]
            t('b6f2da7a' in on, name + ' wheel: on the list', on)
            t({x['id']: x for x in A.offer(z)['rows']}['wheel-jason-b6f2da7a'].get('on') is True, name + ' wheel: offer says on')
            back = prep({'from': z, 'maskWheel': [{'inv': 'jason', 'out': 'b6f2da7a'}]})
            t(back == b, name + ' wheel: out again = the save before, byte for byte')
            g = T.game_saves(z, 1)
            t('b6f2da7a' in [x['item'] for x in MW.read(g)['characters']['jason']['rows']], name + ' wheel: still on after a save in the game')
            done.append('wheel')
    # looks
    for lid, nth in (('lord_demon', 1), ('demon_save', 0)):
        x = ids['look-' + lid]
        if x['state'] == 'no':
            continue
        z = prep({'changes': [x['how']['change']]})
        if t(isinstance(z, bytes), name + ' look %s: Prepare takes it' % lid, z):
            now = {y['inv']: y['now'] for y in C.read(z)}
            t(now.get(nth) == lid, name + ' look %s: reads as it' % lid, now)
            g = T.game_saves(z, nth)
            t({y['inv']: y['now'] for y in C.read(g)}.get(nth) == lid, name + ' look %s: still after a save in the game' % lid)
            ch = dict(x['how']['change'], now=lid, look='own', clothes=False)
            back = prep({'from': z, 'changes': [ch]})
            if t(isinstance(back, bytes), name + ' look %s: own look again' % lid, back):
                t({y['inv']: y['now'] for y in C.read(back)}.get(nth) == 'own', name + ' look %s: reads as own again' % lid)
            done.append('look')
    # outfit
    x = ids['outfit-1-4']
    if x.get('on'):
        t(len(_named_held(b, 1, 4)) >= 1 and x['how'] is None, name + ' outfit Mascot: on already, as the list says, and nothing to send')
        done.append('outfit on already')
    elif x['state'] == 'trial':
        z = prep({'changes': [x['how']['change']]})
        if t(isinstance(z, bytes), name + ' outfit Mascot: Prepare takes it', z):
            held = _named_held(z, 1, 4)
            t(len(held) == 1, name + ' outfit Mascot: the list holds it', len(held))
            v = x['how']['change']['value']
            ch = {'src': 'named', 'inv': 1, 'idx': 0, 'value': v + 1, 'newValue': v, 'clear': ['%08x' % held[0]['key']]} if held else None
            back = prep({'from': z, 'changes': [ch]}) if ch else None
            if t(isinstance(back, bytes), name + ' outfit Mascot: cleared again', back):
                t(not _named_held(back, 1, 4), name + ' outfit Mascot: not on the list any more')
            done.append('outfit')
    # piece
    x = ids['piece-ad37e894']
    if x['state'] == 'trial':
        z = prep({'wearNow': [x['how']['want']]})
        if t(isinstance(z, bytes), name + ' onesie: Prepare takes it', z):
            worn = lambda bb: {k for d in W.read(bb) if d['inv'] == 0 for k, *_ in d['on']}
            t('ad37e894' in worn(z), name + ' onesie: worn')
            t('ad37e894' in worn(T.game_saves(z, 0)), name + ' onesie: still worn after a save in the game')
            back = prep({'from': z, 'wearNow': [{'inv': 0, 'off': ['ad37e894']}]})
            if t(isinstance(back, bytes), name + ' onesie: taken off', back):
                t('ad37e894' not in worn(back), name + ' onesie: not worn any more')
            done.append('piece')
    # swap: a monster look and a mascot head in one Prepare
    lk, w = ids['look-lord_demon'], ids['wheel-jason-f253ef95']
    if lk['state'] != 'no' and w['state'] != 'no' and not w.get('on'):
        z = prep({'changes': [lk['how']['change']], 'maskWheel': [w['how']['want']]})
        if t(isinstance(z, bytes), name + ' swap: look and head in one Prepare', z):
            t({y['inv']: y['now'] for y in C.read(z)}.get(1) == 'lord_demon'
              and 'f253ef95' in [r['item'] for r in MW.read(z)['characters']['jason']['rows']], name + ' swap: both read back')
            done.append('swap')
    return t.ok, t.bad, name, done


def main():
    t0 = time.time()
    ok, bad = part_a()
    print('A: %d ok, %d failed' % (ok, len(bad)))
    for x in bad:
        print('FAIL', x)
    paths = saves()
    with ProcessPoolExecutor(4) as P:
        res = list(P.map(one, paths))
    tried = {}
    for k, b2, name, done in res:
        ok += k
        bad += b2
        for d in done:
            tried[d] = tried.get(d, 0) + 1
        for x in b2:
            print('FAIL', x)
    print('B: %d saves; tried on: %s' % (len(paths), json.dumps(tried)))
    print('%d ok, %d failed, %.0f s' % (ok, len(bad), time.time() - t0))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
