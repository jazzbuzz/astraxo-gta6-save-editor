# Contains material adapted from Save Garage: Copyright (C) 2026 NotHGM (Save Garage, GPL-3.0, with the
# additional terms in NOTICE-SaveGarage), https://github.com/NotHGM/save-garage
# Based on Save Garage by NotHGM (https://github.com/NotHGM/save-garage)
# Modified by Astra XO (JazzBuzz), 2026-12. This is a modified version, not the official Save Garage;
# NotHGM does not make, check or support it. See NOTICE.md.
# Reads Save Garage's engine/garagemods.py and garageplatedesigns.py (and the VERSION in engine/app.py) as text.
# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these lines and every other credit in this file.
r"""Add the part groups of Save Garage 1.57.0 to engine\neon\car_parts.json (2026-12-11): steering wheels, shifters, roll
cages, plaques, side steps, tyre lettering, the missing canards, inductions and hood catches, the plate designs no shop
sells, and the game's own name of parts and rims. A code made with that version can hold any of them.

  python -I tools\car_parts_add157.py <source folder of Save Garage 1.57.0> [base car_parts.json]

The base is the file of tools\car_parts_extract.py (1.56.0 and the study of the owner's saves; the study is not kept, so the
base is never made again). ADDS ONLY: what the base has stays as it is, word for word (test_car_parts.py X compares the
two). One empty field gets its value: the slot id of 'Canards', which was not known. Nothing of Save Garage is run
(ast.literal_eval only). A base that has the parts of 1.57.0 already is refused: nothing is added twice.

What goes in
  slots    the 6 groups of NEW, each with every part the model has there (one without a name gets a number on the page)
  models   in the groups we had: the parts that were missing and have a name (a nameless finish stays out, as before);
           and the shop's shared parts on the models of SEEN
  plates   the plate designs the shop does not sell (garageplatedesigns.py: 94 designs, 38 sold), each model only those of
           its own kind: every design is two words, one for a car's plate and one for a bike's. plates.bike: the bikes' words;
           plates.more: the words the base has not as a design (a police car's "County Government"); plates.design stays
  names    of the parts added, and of older ones that had none; game_names: the game's name where ours was made from the
           part's file name ("Roof scoop histr 09" is "Angled Roof Scoop"); rim_names: the game's name of a rim. The game has
           no name for a plate design no shop sells: "Gas Saver" and the like are Save Garage's own words
  items, members   the shop item of a part, and every word of a slot on any car (the turbo is one of 'induction')
No proof is added, also not for the models of SEEN (there the slot was seen, not each part): the page marks every one a Trial.
Save Garage calls them experimental too (garage.py "1.57.0 SLOTS": not tested on a PS5; in 30 game-made saves the word in
the record and the row under the car agreed every time). Car seats stay out, as there: a row without a word."""
import json, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from car_parts_extract import ROOT, SKIP, TRACKERS, consts, h8, hexes, sg_version, write  # noqa: E402

SG_VERSION = '1.57.0'
# suffix: (label, group) of the slots the base does not have
NEW = {'sidesteps': ('Side steps', 'body'), 'tyres_sidewall_sticker': ('Tyre lettering', 'wheels'),
       'steering': ('Steering wheel', 'interior'), 'interior_shifter_head': ('Shifter', 'interior'),
       'interior_rollcage': ('Roll cage', 'interior'), 'plaques': ('Plaque', 'interior')}
KNOWN_NOW = {'Canards': 'bumper_f_canards'}             # our 4 canards are 4 of his on the same cars: the same slot
# The shop sells its shared parts for more models than 1.57.0 lists: there a slot needs the model's own data or one of 30
# saves. These models have a bought one in the owner's saves (read only, 2026-12-11, 331 different ones; model ids and slots,
# nothing else kept): the word in the record and the row under the car in this model's own slot, 527 times, always the same
# part, and no editor wrote such a row for these slots before 1.57.0. 88093e1b is the Elegy's widebody: it is built with them
# (test_car_parts.py X 11 compares this table with the owner's saves)
SEEN = {'bonnet_catches': '88093e1b bison1800 dominatorbuggy ganado granger3600lx jugular pmp700 reblagts sandkingxt toros transgressor vigero3 windsor2',
        'steering': '88093e1b baller8 buffalo6 caracara4x4 carbonizzare comet7 cometretro contender dominator9 dominatorbuggy emerus furia growler '
                    'italirsx raiden reblagts schutzen stanier55 thrax toros tulip zorrusso',
        'interior_shifter_head': '88093e1b baller8 cheetah2 dominator9 rancher thrax windsor2',
        'plaques': 'cheetah2 dominator9 rancher tempesta windsor2',
        'tyres_sidewall_sticker': '88093e1b animus bison1800 carbonizzare cheetah2 grouse landstalker2 pmp700 sanchez schutzen tulip'}
PLATE, BIKE = 'plate_front_rear', ':bike'


def add(base, g, designs, rims):
    """(the new data, the numbers) from the base data, garagemods.py's tables g, garageplatedesigns.py's DESIGNS and the
    hashes of our rims."""
    def words(x):
        own, *refs = x.split('|')
        return list(dict.fromkeys(hexes(own) + [w for r in refs for w in words(g['LISTS'][r])]))
    data = json.loads(json.dumps(base))
    by_hash = {m['hash']: m['id'] for m in json.loads((ROOT / 'engine' / 'neon' / 'vehicles.json').read_text('utf-8'))['models']}
    name = {w: n for _, _, n, car, bike, _ in designs for w in (car, bike)}
    name.update({w: n for n, x in g['NAMES'].items() for w in words(x)})
    design = {w: k for d in designs for w, k in ((d[3], ''), (d[4], BIKE))}

    for k, suffix in KNOWN_NOW.items():
        if data['slots'][k]['suffix'] is not None:
            raise SystemExit('%s has a slot id: not the base file' % k)
        data['slots'][k]['suffix'] = suffix
    for suffix, (label, group) in NEW.items():
        if suffix in data['slots'] or any(v['suffix'] == suffix for v in data['slots'].values()):
            raise SystemExit('%s is there already: not the base file' % suffix)
        data['slots'][suffix] = {'suffix': suffix, 'label': label, 'group': group}
    key = {v['suffix']: k for k, v in data['slots'].items() if v['suffix']}
    old = {k: hexes(t) for k, t in base['lists'].items()}

    def have(mid, k):
        own, _, ref = base['models'].get(mid, {}).get(k, '').partition('|')
        return hexes(own) + (old[ref] if ref else [])

    # ---- the parts each model gets, its slots in our own names ----
    more = {}
    for mh, x in g['MODS'].items():
        mid = by_hash.get(mh)
        if mid is None:
            raise SystemExit('%08x is no model of vehicles.json' % mh)
        mine = {w: k for k in base['models'].get(mid, {}) for w in have(mid, k)}
        for suffix, (opts, stock, _) in x.items():
            if suffix in SKIP:
                continue
            k = key.get(suffix)
            if k is None:
                raise SystemExit('a slot nobody knows here: %s' % suffix)
            ws = [w for w in dict.fromkeys(words(opts) + words(stock)) if w not in TRACKERS]
            moved = [w for w in ws if mine.get(w, k) != k]
            if moved:
                raise SystemExit('%s: %s is in our slot %s, not %s' % (mid, h8(moved[0]), mine[moved[0]], k))
            ws = [w for w in ws if w not in mine and (suffix in NEW or w in name)]
            if suffix == PLATE:                          # only the designs of its own kind (the base has the 38 sold of both)
                kind = BIKE if BIKE in opts else ''
                ws = [w for w in ws if design.get(w, kind) == kind]
            if ws:
                more.setdefault(mid, {})[k] = ws
    for suffix, mids in SEEN.items():
        k = key[suffix]
        for mid in mids.split():
            if k in more.get(mid, {}) or mid not in base['models'] or have(mid, k):
                raise SystemExit('%s has a list of %s: out of SEEN' % (mid, k))
            more.setdefault(mid, {})[k] = words('|' + suffix)
    # the Elegy's widebody (no list of its own in 1.57.0): the plate designs every car has
    plain = [w for w in design if not design[w] and w not in old[PLATE]]
    for mid, x in base['models'].items():
        if PLATE in x and mid not in {by_hash[h] for h in g['MODS']}:
            more.setdefault(mid, {})[PLATE] = plain

    # ---- a list many models share is written once ----
    shared = {n: words(x) for n, x in g['LISTS'].items() if not n.startswith('rims')}
    shared = {n: ws for n, ws in shared.items() if n not in old}
    shared[PLATE + ':car'] = plain
    shared[PLATE + BIKE] = [w for w in design if design[w] and w not in old[PLATE]]
    used = {}
    for mid, x in more.items():
        row = data['models'].setdefault(mid, {})
        for k, ws in x.items():
            suffix = data['slots'][k]['suffix']
            ref = next((n for n in sorted(shared) if n.split(':')[0] == suffix and set(shared[n]) <= set(ws)), None)
            own = [w for w in ws if not ref or w not in shared[ref]]
            mine, bar, refs = row.get(k, '').partition('|')
            if ref:
                used[ref] = shared[ref]
            row[k] = mine + ''.join(map(h8, own)) + bar + refs + ('|' + ref if ref else '')
        data['models'][mid] = {k: row[k] for k in sorted(row)}
    data['models'] = {m: data['models'][m] for m in sorted(data['models'])}
    data['lists'].update({n: ''.join(map(h8, ws)) for n, ws in sorted(used.items())})

    # ---- names: of every part listed, and of the rims ----
    listed = {w for x in more.values() for ws in x.values() for w in ws} | {w for m in base['models'] for k in base['models'][m] for w in have(m, k)}
    new_names = {h8(w): name[w] for w in sorted(listed) if w in name and h8(w) not in base['names']}
    data['names'] = dict(base['names'], **new_names)
    data['game_names'] = {h: name[int(h, 16)] for h, n in base['names'].items() if int(h, 16) in listed and name.get(int(h, 16), n) != n}
    data['rim_names'] = {h8(w): name[w] for w in sorted(rims) if w in name}

    # ---- shop items, and every word of a slot whatever the car ----
    pairs = dict(zip(hexes(base['items'])[::2], hexes(base['items'])[1::2]))
    items = {int(g['ITEMS'][k:k + 8], 16): int(g['ITEMS'][k + 8:k + 16], 16) for k in range(0, len(g['ITEMS']), 16)}
    wrong = [w for w, i in items.items() if pairs.get(w, i) != i]
    if wrong:
        raise SystemExit('%s has another shop item here' % h8(wrong[0]))
    data['items'] = base['items'] + ''.join(h8(w) + h8(items[w]) for w in sorted(items) if w not in pairs)
    where = {}
    for s, x in [(s, x) for s, x in g['LOOSE'].items()] + [(s, t) for m in g['MODS'].values() for s, (o, st, _) in m.items() for t in (o, st)]:
        for w in words(x):
            where.setdefault(w, set()).add(s)
    for w in design:
        where.setdefault(w, set()).add(PLATE)
    for s in sorted(set().union(*where.values()) - SKIP):
        was = set(hexes(base['members'].get(s, '')))
        ws = [w for w in sorted(where) if where[w] == {s} and w not in was]
        if ws and s in key:
            data['members'][s] = base['members'].get(s, '') + ''.join(map(h8, ws))
    was = set(hexes(base['plates']['design']))
    data['plates']['more'] = ''.join(h8(w) for w in sorted(design) if w not in was)
    data['plates']['bike'] = ''.join(h8(w) for w in sorted(design) if design[w])

    per = {}
    for x in more.values():
        for k, ws in x.items():
            n = per.setdefault(k, [0, 0])
            n[0] += 1
            n[1] += len(ws)
    numbers = {'parts': {k: {'models': n, 'options': t, 'different': len({w for x in more.values() for w in x.get(k, ())})} for k, (n, t) in sorted(per.items())},
               'seen': {s: len(m.split()) for s, m in SEEN.items()}, 'names': len(new_names), 'game_names': len(data['game_names']), 'rim_names': len(data['rim_names']),
               'items': (len(data['items']) - len(base['items'])) // 16,
               'members': sum(len(t) - len(base['members'].get(s, '')) for s, t in data['members'].items()) // 8,
               'designs': len(data['plates']['more']) // 8}
    return data, numbers


def main(sg, base=None):
    sg = Path(sg)
    v = sg_version(sg)
    if v != SG_VERSION:
        raise SystemExit('Save Garage %s at %s, not %s: this adds the parts of %s only' % (v, sg, SG_VERSION, SG_VERSION))
    g = consts(sg / 'engine' / 'garagemods.py', ('SLOTS', 'MODS', 'LISTS', 'ITEMS', 'LOOSE', 'NAMES'))
    designs = consts(sg / 'engine' / 'garageplatedesigns.py', ('DESIGNS',))['DESIGNS']
    f = Path(base) if base else ROOT / 'engine' / 'neon' / 'car_parts.json'
    old = json.loads(f.read_text('utf-8'))
    if 'added' in old['_meta']:
        raise SystemExit('%s has the parts of %s already' % (f.name, old['_meta']['added']['source']['version']))
    rims = [r['hash'] for r in json.loads((ROOT / 'engine' / 'rims' / 'rims.json').read_text('utf-8'))['rims']]
    data, numbers = add(old, g, designs, rims)
    data['_meta']['added'] = {
        'generator': 'tools/car_parts_add157.py', 'made': '2026-12-11',
        'source': dict(old['_meta']['source'], version=SG_VERSION),
        'what': 'Added to the lists above, nothing taken out: the slots %s, the missing named parts of the other slots, the plate designs '
                'no shop sells (garageplatedesigns.py), names, game_names, rim_names, shop items and members, plates.more and plates.bike, and the '
                'slot id of Canards.' % ', '.join(sorted(NEW)),
        'seen': 'numbers.seen: models with a slot 1.57.0 does not list, from the owner\'s own saves (a bought part: word and row), read only',
        'proof': 'none: every part added here is a Trial; Save Garage marks these slots experimental, not tested on a PS5',
        'format': 'models.<id>.<slot key> may name more than one shared list: <own parts>|<list>|<list>',
        'numbers': numbers}
    write('car_parts.json', data)
    for k, n in numbers['parts'].items():
        print('  %-24s %3d models, %5d options, %3d different' % (k, n['models'], n['options'], n['different']))
    print('  ' + ', '.join('%s %d' % (k, n) for k, n in numbers.items() if type(n) is int), numbers['seen'])


if __name__ == '__main__':
    if len(sys.argv) not in (2, 3):
        raise SystemExit(__doc__)
    main(*sys.argv[1:])
