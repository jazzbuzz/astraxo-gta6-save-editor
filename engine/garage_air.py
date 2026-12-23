# Contains material adapted from Save Garage: Copyright (C) 2026 NotHGM (Save Garage, GPL-3.0, with the
# additional terms in NOTICE-SaveGarage), https://github.com/NotHGM/save-garage
# Based on Save Garage by NotHGM (https://github.com/NotHGM/save-garage)
# Modified by Astra XO (JazzBuzz), 2026-12. This is a modified version, not the official Save Garage; NotHGM does not
# make, check or support it. See NOTICE.md.
# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these lines and every other credit in this file.
"""2.1.5 Aircraft & military (Trial). The owner, 2026-12-18, after the lead read Save Garage's Discord #vehicle-support
(1,320 messages; aircraft and military vehicles were the most asked and the most broken): "do them all, make our tool
perfect, easy for beginners". What this editor knows about putting a plane, a helicopter, a tank or the APC on the Scooter
Bros list, in one place, for the page's guide card (ui/garage-page.js airGuide) and its Armed versions. Nothing here writes
a save: an Armed version goes in as the car's whole part list (pick '<id>|x=<parts>', neon_vehicles.pick_entry, the way the
car of a share code goes in) through the phone list's own writer, checks and read-back (neon_vehicles._add_phone_cars).

 armed    Save Garage 1.54.0 ARMED BUILDS (engine/sgx/garagearmed.py, NotHGM; EXPERIMENTAL there, not tested on a PS5; on an
          Xbox the Armed Valkyrie's and Buzzard's weapons fired, picked on the weapon wheel, GitHub #195 there): for five
          vehicles the game's own configuration with the most weapon mounts (Buzzard 8, Valkyrie 8, Sea Sparrow 1, APC 2, '92
          Patriot 6), less the marker and the advanced and integrated tracker words. Offered only when it checks against our
          catalog: an offered entry of that model, the same spec as our build, every weapon mount in the list, a list
          pick_entry takes as it is (no tracker word of a car, no marker, no place twice, a wheel where a road car needs one;
          an aircraft's words are the game's own: neon_vehicles.air_foreign knows these lists since 2.1.5). 2.1.24: the
          Brigade too, by the same rule (MORE below).
 stock    2.1.24: a vehicle whose normal build on our list already is the game's armed one (STOCK below: the Ridgway). It has no
          second card, which would send the very same car: its own card says Armed (ui/app.js scStockArmed).
 tracker  The military_tracker / aircraft_tracker word in a build (vehicle_doctor.MIL_WORDS): the page names it, and the
          Remove car trackers switch takes it out of such a vehicle in the save (save_doctor.tracker_cars, 2.1.5).
 fuel     Every vehicle the phone list adds has a full tank: its record's section 5, 1.0 (neon_vehicles.build_record).
          fuel_of(blob) reads it back; a parked car's garage-form record has no fuel section at all.
 seen     Delivered in the owner's PS5 tests through this editor's phone list: the Rhino Tank (2026-12-09: row 40 spawned,
          the PS5_ROWS_PROOF session) and the Police Maverick (AXOWLN63, added 2026-12-05; in his later game-written saves the
          game has its record out in the world, all nine sections, with the game's own placeholder plate). Read from the
          saves on the owner's PC; every other aircraft stays a Trial."""
import struct

from sgx import garagearmed

M32 = 0xffffffff
MIL_WORDS = {0x499debec: 'aircraft', 0x6cfddd3e: 'military'}      # vehicle_doctor.MIL_WORDS (Save Garage CALLED_TRACKER_WORDS)
SEEN = ('polmav', 'rhino')                                        # see 'seen' above
FUEL_FULL = 1.0
_ARMED = {}

# 2.1.24 (Trial; a user asked how to arm vehicles, the owner, 2026-12-20: "just keep it on the list. We'll do it"): the Armed
# versions garagearmed.ARMED has not got, in its shape and by its rule (that file is Save Garage's and stays as it is): the
# game's configuration of the model with the most weapon mounts, less the marker 41c9fac3 and the advanced and integrated
# tracker words. The parts are the game's own, as Save Garage's 3D data lists them (savegarage.dev/assets3d, by NotHGM; read
# 2026-12-21 through engine/stage3d.py): the same rule on the same data gives all five lists of garagearmed.ARMED word for word.
#   Brigade   of its 6 configurations only number 2 has a turret: 4dabe7f6 (brigade_turret_1mod), the turret the Car Editor lists
#             for this model, on the mount the APC's sits on (neckring_r). 119 words, less the marker and bcd8a25f: 117.
#   Ridgway   its normal build is the armed one already: STOCK.
#   Garda     left out: a boat (coastguard f0e46aee, turret f412faf2). Our catalog has no build of it, and Scooter Bros does not
#             deliver boats (the page's guide says so: garage-page.locales.js airNo).
# NOT tested on a PS5: a Trial until the owner has seen it fire.
MORE = {
    0x5a9ec131: {   # brigade
        'model': 0x5a9ec131,
        'spec': 0x96948428,
        'words': 117,
        'note': "the game's configuration 2 of the model, with its weapon mounts (vehicle data)",
        'configNumber': 2,
        'weapons': (0x4dabe7f6,),
        'parts_hex': (
            '8a044cd1d5f1998b7c25e7faa182aae7596d2cfe44366ef3e6f30a6327a8e2ad6c708d7d3b1a790ce0fb99fee0bd9e34'
            '8538778c9dcc05f8f012435fb2232b50710ff5058d3db5e45612ad0969fc524b05a4df137a5671173f4ccf5eb38af889'
            'a81a4d67cd51f1bc8e04992a0241e519d45fb0b5bb86a678f97a5d78cf06a3807707bf9d8ae62b2333afa8eaf223071a'
            'f6e7ab4d840e095367a179aeffccafab4d8f24b71f3d588d5d6cf1991648031c008425672c33cbbbb5f7642e72aeeabe'
            '107f1faf165abe1d8d6a1b8e490f77a8049341d7b883ee82c1d9f5def00ced82d5a21a15d40401a7fb6aaa2cb705f277'
            '7ad1f4697522c939fdfbf942ef47ddf396d2061c6065a8d200e7a0cbd2de62707f1cf6d82a1adc86f0996c8f3c88ceb0'
            '84e6e8c0ab039ac5956f4b0d765707a4de23e04b926dda4c1da27e7f5fe362fa17a61e8b07707ca48f3bbc68e53bac0e'
            '19835e41e32b2c9f7237254b668b22f335dc2f6f4708077388f6a09af5472c2bf381dd94f2b94de0157e4701186d6f87'
            '7b9bf4196174f183b66d6cde2b5b6b3d0c9c1d95caa2604240acf2eddc22935a0883caeb8fed0fd1b32e5bf903c32c17'
            '143e0df20b54f9b61f5b841db89bb03c620867746144d558566e7568ead010f8c393a33f'
        ),
    },
}
# {catalog id: its turret}: the vehicles whose normal build is the game's armed one. The game has two Ridgways: configuration 1
# is our build word for word, with the gun turret (341de5d4, ridgway_turret_mod); 0 has a flat cover over the hatch (df4d406f)
# and no gun (Save Garage's own Ridgway is that one).
STOCK = {'ridgway': 0x341de5d4}


def _raw():
    """{model hash: (words, weapon mounts, configuration number)} of garagearmed.ARMED and MORE (parts_hex is the record's own
    bytes, little-endian words); a damaged entry is left out. A model both have is Save Garage's."""
    out = {}
    for mh, d in {**MORE, **garagearmed.ARMED}.items():
        try:
            b = bytes.fromhex(d['parts_hex'])
            if not b or len(b) % 4:
                continue
            words = list(struct.unpack('<%dI' % (len(b) // 4), b))
            if len(words) != d['words'] or d['model'] != mh:
                continue
            out[mh & M32] = (words, tuple(w & M32 for w in d['weapons']), int(d['configNumber']), d['spec'] & M32)
        except (KeyError, TypeError, ValueError, struct.error):
            continue
    return out


def armed_words(model):
    """The words of the game's own armed configuration of `model` (hash), frozenset() for a model that has none. For
    neon_vehicles.air_foreign: an aircraft's part list may hold them (they are the game's own words for that model)."""
    if 'raw' not in _ARMED:
        _ARMED['raw'] = _raw()
    x = _ARMED['raw'].get(model & M32)
    return frozenset(x[0]) if x else frozenset()


def armed():
    """{catalog id: {'parts': [...], 'hex', 'weapons': n, 'config': n, 'tracker': 'military' | 'aircraft' | None}} for the
    armed versions that check (see 'armed' above); {} without a catalog."""
    if 'ok' not in _ARMED:
        import neon_vehicles as nv
        if 'raw' not in _ARMED:
            _ARMED['raw'] = _raw()
        cat, out = nv.catalog_data(), {}
        for mh, (words, weapons, config, spec) in sorted(_ARMED['raw'].items()):
            m = (cat.get('by_hash') or {}).get(mh)
            e = (cat.get('offer') or {}).get(m['id']) if m else None
            if not e or (e['build'].get('spec') or 0) & M32 != spec or not set(weapons) <= set(words) \
                    or len(words) > nv.LOOK_MAX:
                continue
            hexs = nv.look_hex(words)
            x = nv.pick_entry(e['id'] + nv.CUSTOM_SEP + 'x=' + hexs)
            if x is None or x.get('refused') or x['build']['parts'] != words or x['hash'] != mh:
                continue
            kind = next((MIL_WORDS[w] for w in words if w in MIL_WORDS), None)
            out[e['id']] = {'parts': list(words), 'hex': hexs, 'weapons': len(weapons), 'config': config, 'tracker': kind}
        _ARMED['ok'] = out
    return _ARMED['ok']


def stock():
    """The ids of STOCK that check: an offered vehicle whose own build holds that turret. [] without a catalog."""
    import neon_vehicles as nv
    offer = nv.catalog_data().get('offer') or {}
    return [i for i, w in STOCK.items() if i in offer and w in {p & M32 for p in offer[i]['build']['parts']}]


def weapon_mounts():
    """Every weapon mount word of the Armed versions (07b616d2 the APC's turret, the Buzzard's guns and rockets ...): a look
    that holds one is an armed look (neon_vehicles: a version of its own, 2.1.10)."""
    if 'raw' not in _ARMED:
        _ARMED['raw'] = _raw()
    return frozenset(w for x in _ARMED['raw'].values() for w in x[1])


# 2.1.10 (Trial): builds of another car that carry the weapon mount of an Armed version, each a card of its own beside the
# Armed versions. Whiteshark (contributor) on Discord, 2026-12-19: "I found the actual hashes in our library ... APC turret
# mod 07b616d2 ... Caracara 4x4 f3a5f200 ... I'd test these two configurations independently: 1. Caracara with the APC turret
# injected. 2. Armed APC converted to a Caracara while retaining its weapon configuration." The owner: "just add both of
# them ... I will test them later on my tool". NOT tested on a PS5 (the PS5 test saves: TEST 12A and 12B in Save Swap).
# (key, car id, name, how): 'turret' = the car's own build plus the APC's turret mount; 'apc' = the Armed APC's whole list.
APC, APC_TURRET = 0x2189d250, 0x07b616d2
EXTRA = (('caracara4x4_apcturret', 'caracara4x4', 'Caracara 4x4 (APC turret)', 'turret'),
         ('caracara4x4_apcparts', 'caracara4x4', 'Caracara 4x4 (armed APC parts)', 'apc'))


def extra_words(cid):
    """2.1.13: the part lists of EXTRA built on car id `cid`, as their cards send them, without pick_entry (which asks this:
    neon_vehicles.pick_entry keeps the card's own preset for them, the bytes the owner's PS5 tests 12A and 12B had)."""
    import neon_vehicles as nv
    m = (nv.catalog_data().get('offer') or {}).get(cid)
    if not m:
        return []
    if 'raw' not in _ARMED:
        _ARMED['raw'] = _raw()
    apc, out = _ARMED['raw'].get(APC), []
    for key, c, name, how in EXTRA:
        if c != cid:
            continue
        if how == 'turret':
            out.append([w for w in m['build']['parts'] if w != APC_TURRET] + [APC_TURRET])
        elif how == 'apc' and apc and APC_TURRET in apc[1]:
            out.append(list(apc[0]))
    return out


def extra():
    """{key: {'id', 'name', 'parts', 'hex', 'weapons'}} of EXTRA that check: an offered car, a list pick_entry takes as it
    is with the weapon mount still in it. {} without a catalog."""
    if 'extra' not in _ARMED:
        import neon_vehicles as nv
        if 'raw' not in _ARMED:
            _ARMED['raw'] = _raw()
        cat, out = nv.catalog_data(), {}
        apc = _ARMED['raw'].get(APC)
        for key, cid, name, how in EXTRA:
            m = (cat.get('offer') or {}).get(cid)
            if not m:
                continue
            if how == 'turret':
                words = [w for w in m['build']['parts'] if w != APC_TURRET] + [APC_TURRET]
            elif how == 'apc' and apc and APC_TURRET in apc[1]:
                words = list(apc[0])
            else:
                continue
            if len(words) > nv.LOOK_MAX:
                continue
            hexs = nv.look_hex(words)
            x = nv.pick_entry(cid + nv.CUSTOM_SEP + 'x=' + hexs)
            if x is None or x.get('refused') or APC_TURRET not in x['build']['parts']:
                continue
            out[key] = {'id': cid, 'name': name, 'parts': list(words), 'hex': hexs, 'weapons': 1}
        _ARMED['extra'] = out
    return _ARMED['extra']


def tracker_kind(m):
    """'military' or 'aircraft' when catalog entry m's build holds that tracker word, else None."""
    for p in (m.get('build') or {}).get('parts') or ():
        k = MIL_WORDS.get(p & M32)
        if k:
            return k
    return None


def page_info():
    """What the page's guide and its Armed buttons need (app.py _vehicles_answer 'airInfo'): {'armed': {id: {'x': part
    list hex, 'weapons': n}}, 'extra': {key: {'id', 'name', 'x', 'weapons'}} (2.1.10, EXTRA), 'stock': [ids that come armed
    as they are] (2.1.24, STOCK), 'tracker': {id: kind} for every offered entry whose build holds a military or aircraft
    tracker, 'seen': SEEN (ids delivered in a PS5 test), 'fuel': FUEL_FULL}. Fails closed: {} when the catalog or the data
    does not read."""
    try:
        import neon_vehicles as nv
        cat = nv.catalog_data()
        if not cat.get('ok'):
            return {}
        return {'armed': {i: {'x': a['hex'], 'weapons': a['weapons']} for i, a in armed().items()},
                'extra': {k: {'id': e['id'], 'name': e['name'], 'x': e['hex'], 'weapons': e['weapons']} for k, e in extra().items()},
                'stock': stock(),
                'tracker': {i: k for i, k in ((i, tracker_kind(m)) for i, m in sorted(cat['offer'].items())) if k},
                'seen': [i for i in SEEN if i in cat['offer']], 'fuel': FUEL_FULL}
    except (KeyError, TypeError, ValueError, AttributeError, struct.error):
        return {}


def fuel_of(blob):
    """The fuel of a record (the float of its section 5, 1.0 = a full tank), or None when the record has no fuel section
    (the garage form a parked car has) or is not laid out as the game lays records out."""
    n, at = len(blob), 26
    while at + 12 <= n:
        sid, ln, _ = struct.unpack_from('<III', blob, at)
        if sid == M32:
            return None
        if at + 12 + ln > n:
            return None
        if sid == 5 and ln >= 4:
            return struct.unpack_from('<f', blob, at + 12)[0]
        at += 12 + ln
    return None
