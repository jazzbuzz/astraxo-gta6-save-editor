# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
"""Adds the garage cars of a game-written donor save to engine/unlocks.json, keeping every car already in the catalog.
Each car is copied as the game wrote it: its car-list row, its vehicle record when it has one (a car with tuning/paint),
or none for a stock car (the game keeps those with link 0), and the rows under it. Names come from matching the car's
item id vehiclespec_<model>_base_spec_item (joaat) against known model names; a car no name matches is still offered,
as "Unnamed car N", grouped under Unnamed. Cars in special storage (not garage_01..09) are left out, as before.
Usage: python tools/add_cars_to_catalog.py <decrypted SARC/memory.dat> [engine/unlocks.json] [--dry-run]"""
import json, os, re, struct, sys, zlib
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'engine'))
import money

CARS, LINK, SEED = '$0x6ebbccb1', '$0xd65b1f97', '$0x851442d9'
VEH_LIST = '$0x74b31be3'

# Internal model ids (each one confirmed by joaat against the donor save's item ids) with plain labels and a group.
MODELS = {
    'comet7': 'Comet 7', 'firetruk2': 'Fire Truck 2', 'furia': 'Furia', 'italirsx': 'Itali RSX', 'rhino': 'Rhino (tank)',
    'zorrusso': 'Zorrusso', 'buzzard': 'Buzzard', 'cargobob': 'Cargobob', 'coquette2': 'Coquette 2', 'infernus2': 'Infernus 2',
    'jubilee': 'Jubilee', 'jugular': 'Jugular', 'marshall': 'Marshall', 'paragon': 'Paragon', 'polmav': 'Police Maverick',
    'riot': 'Riot Van', 'vigero3': 'Vigero 3', 'cheetah2': 'Cheetah 2', 'emerus': 'Emerus', 'growler': 'Growler',
    'tempesta': 'Tempesta', 'thrax': 'Thrax', 'toros': 'Toros', 'windsor2': 'Windsor 2', 'elegy': 'Elegy',
    'baller8': 'Baller 8', 'chavosxs': 'Chavos XS', 'dubsta': 'Dubsta', 'montagnexl': 'Montagne XL', 'schutzen': 'Schutzen',
}
GROUPS = {'Helicopters': {'buzzard', 'cargobob', 'polmav'}, 'Emergency & military': {'firetruk2', 'riot', 'rhino'}}


def group_of(model):
    return next((g for g, ms in GROUPS.items() if model in ms), 'Cars')


def rows(inv, key):
    lst = inv.get(key) or {}
    cols = {k: money._data(v) for k, v in lst.items() if isinstance(v, (dict, list))}
    return [{k: c[i] for k, c in cols.items()} for i in range(len(cols.get(money.K_GUID, [])))]


def main():
    args = [a for a in sys.argv[1:] if a != '--dry-run']
    dry = '--dry-run' in sys.argv
    src = args[0]
    out_path = args[1] if len(args) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'engine', 'unlocks.json')
    catalog = json.load(open(out_path, encoding='utf-8'))
    have_item = {c.get('item') or money.joaat('vehiclespec_%s_base_spec_item' % c['model']) for c in catalog['cars']}
    for c in catalog['cars']:                                   # the cars already there get their group, nothing else changes
        c.setdefault('cls', group_of(c['model']))

    ents, secs, *_ = money._load(open(src, 'rb').read())
    inv = json.loads(secs[money._sec(ents, money.SEC_INV)])['$0x7a47cb05']['$0xd3f59a5e']['$0x789bdd41'][0]
    records = {r['$0x1b60404d'] & 0xffffffff: r for r in json.loads(secs[money._sec(ents, money.SEC_VEH)])['$0x7a47cb05']['$0x7e56d644'][VEH_LIST]}
    every = [r for key in [money.K_MAIN] + list(money.K_SUBLISTS) for r in rows(inv, key)]
    parents = money._data(inv.get(money.K_PARENTS))
    byguid = {r[money.K_GUID]: r for r in every}
    kids = {}
    for r in every:
        if r[money.K_PARENT] < len(parents):
            kids.setdefault(parents[r[money.K_PARENT]], []).append(r)

    def subtree(guid):
        return [[r[money.K_ITEM], r[money.K_SLOT], r[money.K_QTY], r[money.K_FLAG], subtree(r[money.K_GUID])] for r in kids.get(guid, [])]

    garages = {money.joaat('garage_0%d' % k) for k in range(1, 10)}
    by_item = {money.joaat('vehiclespec_%s_base_spec_item' % m): m for m in MODELS}
    unnamed = sum(1 for c in catalog['cars'] if c.get('cls') == 'Unnamed')
    added, skipped = [], []
    for r in rows(inv, CARS):
        item = r[money.K_ITEM] & 0xffffffff
        par = byguid.get(parents[r[money.K_PARENT]]) if r[money.K_PARENT] < len(parents) else None
        if par is None or (par[money.K_ITEM] & 0xffffffff) not in {g & 0xffffffff for g in garages}:
            skipped.append(by_item.get(item, '%08x' % item)); continue           # special storage: left out
        if item in {h & 0xffffffff for h in have_item}:
            continue                                                            # already in the catalog
        rec = records.get(r[LINK] & 0xffffffff) if r[LINK] else None
        if r[LINK] and rec is None:
            skipped.append(by_item.get(item, '%08x' % item)); continue           # a link to a record that is not there
        model = by_item.get(item)
        if rec is not None:
            blob = bytes(rec['$0x08ccb621']['$data'])
            assert zlib.crc32(blob) & 0xffffffff == rec['$0x5405a4f4'] & 0xffffffff
            if model and struct.unpack_from('<I', blob, 20)[0] != money.joaat(model):
                model = None                                                    # name and record disagree: offer it unnamed
        entry = {'row': {k: v for k, v in r.items() if k not in (money.K_GUID, money.K_PARENT, money.K_SLOT, LINK, SEED)},
                 'children': subtree(r[money.K_GUID]), 'record': blob.hex() if rec is not None else ''}
        if model:
            entry.update(model=model, name=MODELS[model], cls=group_of(model))
        else:
            unnamed += 1
            entry.update(model='car_%08x' % item, name='Unnamed car %d' % unnamed, cls='Unnamed', item=item)
        catalog['cars'].append(entry)
        have_item.add(item)
        added.append('%s%s' % (entry['name'], '' if rec is not None else ' (stock)'))

    order = {'Cars': 0, 'Emergency & military': 1, 'Helicopters': 2, 'Unnamed': 3}
    catalog['cars'].sort(key=lambda c: (order.get(c.get('cls'), 9), c['name']))
    print('added %d cars: %s' % (len(added), ', '.join(added)))
    print('left out (special storage or missing record): %s' % (', '.join(skipped) or 'none'))
    print('catalog now: %d cars' % len(catalog['cars']))
    if not dry:
        with open(out_path, 'w', encoding='utf-8') as f:
            json.dump(catalog, f, separators=(',', ':'))
        print('written', out_path)


if __name__ == '__main__':
    main()
