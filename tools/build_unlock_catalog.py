# Contains material adapted from Save Garage: Copyright (C) 2026 NotHGM (Save Garage, GPL-3.0, with the
# additional terms in NOTICE-SaveGarage), https://github.com/NotHGM/save-garage
# Based on Save Garage by NotHGM (https://github.com/NotHGM/save-garage)
# Modified by Astra XO (JazzBuzz), 2026-11 to 2026-12. This is a modified version, not the official Save Garage;
# NotHGM does not make, check or support it. See NOTICE.md.
# Uses Save Garage's itemnames list as a word source.
# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these lines and every other credit in this file.
"""Builds engine/unlocks.json, the catalog behind unlock features, from a game-written save
that has them (the user's "super cars" save, 2026-11-28). Every row is copied as the game wrote it:
  map: every revealed region {id, type} of the FogOfWar section (version 9);
  wardrobe: per character, every (item, slot) under the character's wardrobe root (list 4), outfit loadouts left out;
  cars: per model, one garage car (list 2 row of a vehiclespec_<model>_base_spec_item parked in a garage_0N), its
        record in section 0x7e56d644 and the rows under it (trunk, mods), with their own children;
  weapons: per character, every weapon (list 3 row under the weapon container) with its kit and mods (main-list children),
           then any weapon only an --extra save holds for that character; each with a class, a plain label and a parts count;
  ammo: per character, every ammo row (main list, slotid_ammo, under the character root) with the amount a finished game holds.
Usage: python tools/build_unlock_catalog.py <decrypted inner save file> [engine/unlocks.json] [--extra <save> ...]"""
import json, os, re, struct, sys, zlib
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'engine'))
import money

args = sys.argv[1:]
extra = args[args.index('--extra') + 1:] if '--extra' in args else []
args = args[:args.index('--extra')] if '--extra' in args else args
src = args[0]
out_path = args[1] if len(args) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'engine', 'unlocks.json')
# Internal weapon names, each checked by joaat against the item ids in the saves (Save Garage's itemnames list, GPL-3.0 by
# NotHGM, served as the word source for the search); the labels are our own plain descriptions, not the game's brand names.
WEAPON_LABELS = {
    'pistol_civilian_default': 'Civilian pistol', 'pistol_fiftycal_default': '.50 pistol', 'pistol_military_default': 'Military pistol',
    'pistol_polymer_default': 'Polymer pistol', 'pistol_polymer_auto': 'Auto polymer pistol', 'pistol_service_default': 'Service pistol',
    'pistol_tactical_default': 'Tactical pistol', 'revolver_civilian_default': 'Civilian revolver', 'revolver_compact_default': 'Compact revolver',
    'revolver_long_default': 'Long revolver', 'revolver_magnum_default': 'Magnum revolver', 'revolver_heavy_default': 'Heavy revolver',
    'smg_combatpdw_default': 'Combat PDW', 'smg_compact_default': 'Compact SMG', 'smg_compact_short': 'Compact SMG (short)',
    'smg_heavy_default': 'Heavy SMG', 'smg_machine_default': 'Machine pistol', 'smg_micro_default': 'Micro SMG',
    'smg_tactical_default': 'Tactical SMG', 'smg_assault_default': 'Assault SMG', 'shotgun_combat_default': 'Combat shotgun',
    'shotgun_double_default': 'Double-barrel shotgun', 'shotgun_double_short': 'Double-barrel shotgun (short)',
    'shotgun_pumpaction_default': 'Pump shotgun', 'shotgun_pumpaction_short': 'Pump shotgun (short)', 'shotgun_sbs_default': 'SBS shotgun',
    'shotgun_sbs_short': 'SBS shotgun (short)', 'shotgun_semiauto_default': 'Semi-auto shotgun',
    'shotgun_semiauto_short': 'Semi-auto shotgun (short)', 'shotgun_assault_default': 'Assault shotgun', 'shotgun_auto_default': 'Auto shotgun',
    'autorifle_assault_default': 'Assault rifle', 'autorifle_assault_short': 'Assault rifle (short)', 'autorifle_battle_default': 'Battle rifle',
    'autorifle_carbine_default': 'Carbine rifle', 'autorifle_special_default': 'Special rifle', 'tacrifle_carbine_default': 'Tactical carbine',
    'tacrifle_hunting_default': 'Hunting rifle', 'tacrifle_sporting_default': 'Sporting rifle', 'tacrifle_marksman_default': 'Marksman rifle',
    'tacrifle_marksman_adv': 'Advanced marksman rifle', 'sniper_country_default': 'Country sniper rifle',
    'sniper_hunter_default': 'Hunter sniper rifle', 'sniper_hunter_adv': 'Advanced hunter sniper rifle',
    'sniper_service_default': 'Service sniper rifle', 'sniper_heavy_default': 'Heavy sniper rifle', 'heavy_combatmg_default': 'Combat MG',
    'heavy_gpmg_default': 'General-purpose MG', 'launched_rpg_default': 'RPG', 'launched_grenade_default': 'Grenade launcher',
    'special_stungun_default': 'Stun gun', 'tool_flashlight_default': 'Flashlight',
    'launched_speargun_default': 'Speargun', 'special_flaregun_default': 'Flare gun', 'thrown_grenade_default': 'Frag grenade',
    'thrown_bomb_default': 'Sticky bomb', 'thrown_molotov_default': 'Molotov', 'thrown_flashbang_default': 'Flashbang',
    'melee_bat_default': 'Baseball bat', 'melee_bat_metal': 'Metal bat', 'melee_baton_default': 'Baton', 'melee_knife_default': 'Knife',
    'melee_knife_combat': 'Combat knife', 'melee_knife_diver': 'Diving knife', 'melee_knife_edc': 'EDC knife',
    'melee_knife_fixed': 'Fixed-blade knife', 'melee_knife_survival': 'Survival knife', 'melee_knife_switchblade': 'Switchblade',
    'melee_knuckle_default': 'Knuckle duster', 'melee_machete_default': 'Machete', 'melee_poolcue_default': 'Pool cue',
    'tool_fuelcan_default': 'Fuel can', 'sports_fishingrod_default': 'Fishing rod', 'unarmed_default': 'Fists'}
CLASSES = {'pistol': 'Pistols', 'revolver': 'Revolvers', 'smg': 'SMGs', 'shotgun': 'Shotguns', 'autorifle': 'Assault rifles',
           'tacrifle': 'Tactical rifles', 'sniper': 'Sniper rifles', 'heavy': 'Heavy', 'launched': 'Launchers', 'thrown': 'Throwables',
           'melee': 'Melee', 'unarmed': 'Melee', 'tool': 'Tools', 'sports': 'Tools', 'special': 'Other'}
WEAPON_BY_ID = {money.joaat('weaponspec_' + k): k for k in WEAPON_LABELS}
WARDROBE, SLOT_WARDROBE = money.joaat('wardrobe'), money.joaat('slotid_wardrobe')
LOADOUT = {money.joaat('slotid_loadout_%d_kit_looks' % i) for i in range(64)}
CARS, WARD, WEAP = '$0x6ebbccb1', '$0x9098d12e', '$0xc500ddf4'
LINK, SEED = '$0xd65b1f97', '$0x851442d9'
CONTAINER, CONTAINER_SLOT = money.joaat('weapon_container'), money.joaat('slotid_weapon_container')
CHARACTER, AMMO_SLOT = money.joaat('character'), money.joaat('slotid_ammo')
NAMES = {'emerus': 'Emerus', 'tempesta': 'Tempesta', 'toros': 'Toros', 'cheetah2': 'Cheetah 2', 'thrax': 'Thrax', 'elegy': 'Elegy',
         'ganado': 'Ganado', 'montagnexl': 'Montagne XL', 'dominatorbuggy': 'Dominator Buggy', 'baller8': 'Baller 8',
         'stanier55': 'Stanier 55', 'schutzen': 'Schutzen', 'windsor2': 'Windsor 2', 'dubsta': 'Dubsta', 'growler': 'Growler',
         'chavosxs': 'Chavos XS'}

b = open(src, 'rb').read()
ents, secs, *_ = money._load(b)
invs = json.loads(secs[money._sec(ents, money.SEC_INV)])['$0x7a47cb05']['$0xd3f59a5e']['$0x789bdd41']
records = {r['$0x1b60404d'] & 0xffffffff: r for r in json.loads(secs[money._sec(ents, 0x7e56d644)])['$0x7a47cb05']['$0x7e56d644']['$0x74b31be3']}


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
    return {r[money.K_GUID]: r for r in every}, kids


def subtree(guid, kids):
    """[item, slot, qty, flag, children] for every row under guid (main-list rows: the only kind found under a car)."""
    return [[r[money.K_ITEM], r[money.K_SLOT], r[money.K_QTY], r[money.K_FLAG], subtree(r[money.K_GUID], kids)] for r in kids.get(guid, [])]


def weapons_of(inv):
    """[{item, row, children}] for every list-3 row under the weapon container, rows without Guid and Parent."""
    byguid, kids = index(inv)
    parents = money._data(inv.get(money.K_PARENTS))
    container = next((g for g, r in byguid.items() if r[money.K_ITEM] == CONTAINER and r[money.K_SLOT] == CONTAINER_SLOT), None)
    return [{'item': r[money.K_ITEM], 'row': {k: v for k, v in r.items() if k not in (money.K_GUID, money.K_PARENT)},
             'children': subtree(r[money.K_GUID], kids)}
            for r in rows(inv, WEAP) if container is not None and r[money.K_PARENT] < len(parents) and parents[r[money.K_PARENT]] == container]


def parts(subs):
    return sum(1 + parts(s[4]) for s in subs)


catalog = {'version': 4, 'source': os.path.basename(src), 'wardrobe': {}, 'weapons': {}, 'ammo': {}, 'cars': []}
for nth in (0, 1):
    inv = invs[nth]
    byguid, kids = index(inv)
    root = next(g for g, r in byguid.items() if r[money.K_ITEM] == WARDROBE and r[money.K_SLOT] == SLOT_WARDROBE)
    parents = money._data(inv.get(money.K_PARENTS))
    catalog['wardrobe'][str(nth)] = [[r[money.K_ITEM], r[money.K_SLOT]] for r in rows(inv, WARD)
                                     if parents[r[money.K_PARENT]] == root and r[money.K_SLOT] not in LOADOUT]
    catalog['weapons'][str(nth)] = weapons_of(inv)
    char = next(g for g, r in byguid.items() if r[money.K_ITEM] == CHARACTER and r[money.K_SLOT] == money.joaat('slotid_character_%d' % nth))
    catalog['ammo'][str(nth)] = [[r[money.K_ITEM], r[money.K_SLOT], r[money.K_QTY], r[money.K_FLAG]] for r in rows(inv, money.K_MAIN)
                                 if r[money.K_SLOT] == AMMO_SLOT and parents[r[money.K_PARENT]] == char]

for path in extra:                                  # weapons the donor lacks, from other game-written saves, per character
    e_ents, e_secs, *_ = money._load(open(path, 'rb').read())
    e_invs = json.loads(e_secs[money._sec(e_ents, money.SEC_INV)])['$0x7a47cb05']['$0xd3f59a5e']['$0x789bdd41']
    for nth in (0, 1):
        have = {w['item'] for w in catalog['weapons'][str(nth)]}
        for w in weapons_of(e_invs[nth]):
            if w['item'] not in have:
                catalog['weapons'][str(nth)].append(w); have.add(w['item'])
for nth in (0, 1):
    for w in catalog['weapons'][str(nth)]:
        key = WEAPON_BY_ID.get(w['item'] & 0xffffffff)
        group = key.split('_')[0] if key else None
        w['cls'] = CLASSES.get(group, 'Throwables' if w['row'][money.K_SLOT] == money.joaat('slotid_unowned_weapons_0') else 'Other')
        w['label'] = WEAPON_LABELS[key] if key else 'Unnamed weapon %08x' % (w['item'] & 0xffffffff)
        w['parts'] = parts(w['children'])

inv = invs[0]
byguid, kids = index(inv)
parents = money._data(inv.get(money.K_PARENTS))
seen = set()
for r in rows(inv, CARS):
    rec = records.get(r[LINK] & 0xffffffff)
    garage = byguid.get(parents[r[money.K_PARENT]])
    if rec is None or garage is None:
        continue
    blob = bytes(rec['$0x08ccb621']['$data'])
    model_hash = struct.unpack_from('<I', blob, 20)[0]
    model = next((m for m in NAMES if money.joaat(m) == model_hash), None)
    if model is None or model in seen or r[money.K_ITEM] != money.joaat('vehiclespec_%s_base_spec_item' % model):
        continue
    if not re.fullmatch(r'garage_0\d', next((n for n in ('garage_0%d' % k for k in range(1, 10)) if money.joaat(n) == garage[money.K_ITEM]), '')):
        continue                                   # special storage (personal, exclusive): not copied
    assert zlib.crc32(blob) & 0xffffffff == rec['$0x5405a4f4'] & 0xffffffff, model
    seen.add(model)
    row = {k: v for k, v in r.items() if k not in (money.K_GUID, money.K_PARENT, money.K_SLOT, LINK, SEED)}
    catalog['cars'].append({'model': model, 'name': NAMES[model], 'record': blob.hex(), 'row': row, 'children': subtree(r[money.K_GUID], kids)})

catalog['cars'].sort(key=lambda c: c['name'])
fog = json.loads(secs[money._sec(ents, 0x6ac593ca)])['$0x7a47cb05']['$0x6ac593ca']        # FogOfWar: revealed regions
assert fog['$0x3521b964'] == 9, 'unknown FogOfWar version'
catalog['fog'] = [[e['$0xbf2c8a79'], e['$0x9e96c714']] for e in fog['$0x31bfd061']]
with open(out_path, 'w', encoding='utf-8') as f:
    json.dump(catalog, f, separators=(',', ':'))
print('wardrobe: Lucia %d, Jason %d | weapons: Lucia %d (%d named), Jason %d (%d named) | ammo: Lucia %d, Jason %d | map: %d | cars: %d (%s) | %s, %d KB' % (
    len(catalog['wardrobe']['0']), len(catalog['wardrobe']['1']),
    len(catalog['weapons']['0']), sum(not w['label'].startswith('Unnamed') for w in catalog['weapons']['0']),
    len(catalog['weapons']['1']), sum(not w['label'].startswith('Unnamed') for w in catalog['weapons']['1']),
    len(catalog['ammo'].get('0', [])), len(catalog['ammo'].get('1', [])),
    len(catalog['fog']), len(catalog['cars']),
    ', '.join('%s+%d' % (c['name'], len(c['children'])) for c in catalog['cars']), out_path, os.path.getsize(out_path) // 1024))
