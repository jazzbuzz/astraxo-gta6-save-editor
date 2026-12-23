# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
"""Adds the weapons and wardrobe items of a game-written donor save to engine/unlocks.json, keeping everything already there.
  weapons: per character, every weapon (list-3 row under the weapon container, with its kit and mods) the catalog lacks,
           labelled and classed with the same name list as tools/build_unlock_catalog.py (unknown ones: "Unnamed weapon");
  wardrobe: per character, every (item, slot) under the wardrobe root the catalog lacks (outfit loadouts left out).
Rows are copied as the game wrote them. Usage: python tools/add_donor_unlocks.py <decrypted SARC/memory.dat> [--dry-run]"""
import ast, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'engine'))
import money

# The weapon names and classes live in the catalog builder; read those two literals from it (the builder runs on import).
_tree = ast.parse(open(os.path.join(HERE, 'build_unlock_catalog.py'), encoding='utf-8').read())
_lit = {t.id: ast.literal_eval(n.value) for n in _tree.body if isinstance(n, ast.Assign)
        for t in n.targets if isinstance(t, ast.Name) and t.id in ('WEAPON_LABELS', 'CLASSES')}
WEAPON_LABELS, CLASSES = _lit['WEAPON_LABELS'], _lit['CLASSES']
WEAPON_BY_ID = {money.joaat('weaponspec_' + k): k for k in WEAPON_LABELS}
WARD, WEAP = '$0x9098d12e', '$0xc500ddf4'
WARDROBE, SLOT_WARDROBE = money.joaat('wardrobe'), money.joaat('slotid_wardrobe')
CONTAINER, CONTAINER_SLOT = money.joaat('weapon_container'), money.joaat('slotid_weapon_container')
LOADOUT = {money.joaat('slotid_loadout_%d_kit_looks' % i) for i in range(64)}
OUTFIT_SLOT = 0x1e13e02c        # the wardrobe slot that holds whole outfits (one item each), as the game lists under Saved outfits


def rows(inv, key):
    lst = inv.get(key) or {}
    cols = {k: money._data(v) for k, v in lst.items() if isinstance(v, (dict, list))}
    return [{k: c[i] for k, c in cols.items()} for i in range(len(cols.get(money.K_GUID, [])))]


def index(inv):
    parents = money._data(inv.get(money.K_PARENTS))
    every = [r for key in [money.K_MAIN] + list(money.K_SUBLISTS) for r in rows(inv, key)]
    kids = {}
    for r in every:
        if r[money.K_PARENT] < len(parents):
            kids.setdefault(parents[r[money.K_PARENT]], []).append(r)
    return {r[money.K_GUID]: r for r in every}, kids, parents


def subtree(guid, kids):
    return [[r[money.K_ITEM], r[money.K_SLOT], r[money.K_QTY], r[money.K_FLAG], subtree(r[money.K_GUID], kids)] for r in kids.get(guid, [])]


def parts(subs):
    return sum(1 + parts(s[4]) for s in subs)


def main():
    args = [a for a in sys.argv[1:] if a != '--dry-run']
    dry = '--dry-run' in sys.argv
    out_path = os.path.join(HERE, '..', 'engine', 'unlocks.json')
    catalog = json.load(open(out_path, encoding='utf-8'))
    ents, secs, *_ = money._load(open(args[0], 'rb').read())
    invs = json.loads(secs[money._sec(ents, money.SEC_INV)])['$0x7a47cb05']['$0xd3f59a5e']['$0x789bdd41']
    for nth, who in ((0, 'Lucia'), (1, 'Jason')):
        inv = invs[nth]
        byguid, kids, parents = index(inv)
        # weapons
        container = next((g for g, r in byguid.items() if r[money.K_ITEM] == CONTAINER and r[money.K_SLOT] == CONTAINER_SLOT), None)
        have = {w['item'] for w in catalog['weapons'].get(str(nth), [])}
        new_w = []
        for r in rows(inv, WEAP):
            if container is None or r[money.K_PARENT] >= len(parents) or parents[r[money.K_PARENT]] != container or r[money.K_ITEM] in have:
                continue
            key = WEAPON_BY_ID.get(r[money.K_ITEM] & 0xffffffff)
            w = {'item': r[money.K_ITEM], 'row': {k: v for k, v in r.items() if k not in (money.K_GUID, money.K_PARENT)},
                 'children': subtree(r[money.K_GUID], kids)}
            w['cls'] = CLASSES.get(key.split('_')[0], 'Other') if key else (
                'Throwables' if r[money.K_SLOT] == money.joaat('slotid_unowned_weapons_0') else 'Other')
            w['label'] = WEAPON_LABELS[key] if key else 'Unnamed weapon %08x' % (r[money.K_ITEM] & 0xffffffff)
            w['parts'] = parts(w['children'])
            new_w.append(w); have.add(r[money.K_ITEM])
        catalog['weapons'].setdefault(str(nth), []).extend(new_w)
        # wardrobe
        root = next((g for g, r in byguid.items() if r[money.K_ITEM] == WARDROBE and r[money.K_SLOT] == SLOT_WARDROBE), None)
        known = {tuple(p) for p in catalog['wardrobe'].get(str(nth), [])}
        known_items = {p[0] for p in known}
        new_c = []
        for r in rows(inv, WARD):
            if root is None or r[money.K_PARENT] >= len(parents) or parents[r[money.K_PARENT]] != root or r[money.K_SLOT] in LOADOUT:
                continue
            if r[money.K_ITEM] in known_items:
                continue
            new_c.append([r[money.K_ITEM], r[money.K_SLOT]]); known_items.add(r[money.K_ITEM])
        catalog['wardrobe'].setdefault(str(nth), []).extend(new_c)
        # whole outfits: main-list rows in the outfit slot under the wardrobe root (Diver, Lingerie ...), with their rows below
        outfits = catalog.setdefault('outfits', {}).setdefault(str(nth), [])
        have_o = {o['item'] for o in outfits}
        new_o = []
        for r in rows(inv, money.K_MAIN):
            if root is None or r[money.K_PARENT] >= len(parents) or parents[r[money.K_PARENT]] != root:
                continue
            if (r[money.K_SLOT] & 0xffffffff) != OUTFIT_SLOT or r[money.K_ITEM] in have_o:
                continue
            row = {k: v for k, v in r.items() if k not in (money.K_GUID, money.K_PARENT)}
            row[money.K_FLAG] = False                                       # added unworn
            new_o.append({'item': r[money.K_ITEM], 'row': row, 'children': subtree(r[money.K_GUID], kids)}); have_o.add(r[money.K_ITEM])
        outfits.extend(new_o)
        print('%s: +%d whole outfits (catalog now %d)' % (who, len(new_o), len(outfits)))
        named = sum(not w['label'].startswith('Unnamed') for w in new_w)
        print('%s: +%d weapons (%d named: %s) | +%d wardrobe items | catalog now %d weapons, %d wardrobe items' % (
            who, len(new_w), named, ', '.join(w['label'] for w in new_w if not w['label'].startswith('Unnamed')) or '-',
            len(new_c), len(catalog['weapons'][str(nth)]), len(catalog['wardrobe'][str(nth)])))
    if not dry:
        with open(out_path, 'w', encoding='utf-8') as f:
            json.dump(catalog, f, separators=(',', ':'))
        print('written', os.path.normpath(out_path))


if __name__ == '__main__':
    main()
