# Contains material adapted from Save Garage: Copyright (C) 2026 NotHGM (Save Garage, GPL-3.0, with the
# additional terms in NOTICE-SaveGarage), https://github.com/NotHGM/save-garage; its Merge Cars is by expcodes
# (https://github.com/expcodes/save-garage). Modified by Astra XO (JazzBuzz), 2026-12; see NOTICE.md.
# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these lines and every other credit in this file.
"""Guns on any vehicle (Trial, 2.1.25, 2026-12-21; the owner: "I can add like weapons and stuff on the car studio on any car, like, and
then it will shoot ... They can put on a bicycle ... Build it next").

A gun of a vehicle is ONE part of it. The game's own armed builds show it: every configuration of the APC, the Buzzard and the
Valkyrie with a gun differs from those without by that one word (the '92 Patriot's gun also has an open roof, 35873526). So a gun
goes on another vehicle as any part of another car does (car_editor option f, marked in a), one word in its record, and comes off
again with option d. Nothing else is written: vehicle weapons have no item and no ammunition in a save (Save Garage, garage.py).

WHERE THE GAME PUTS IT. A part hangs on the joint it was made around (roof_attach, neckring_r, mount_l ...). No road vehicle has
one of the guns' joints (0 of the 217 measured in neon/car_geometry.json), and then the game draws the part round the middle of
the vehicle (Save Garage viewer3d.js fitForeign, by expcodes: "a helicopter's rocket pods on a car"). BOX is each gun's shape round
its own joint, so round the middle of such a vehicle, in cm: left, low, front, right, high, back (read 2026-12-21 from the 3D files
of savegarage.dev through engine/stage3d.py). A bicycle shows all of it; a closed car hides what is inside its body.

NOT TESTED ON A PS5: which of them fire from another vehicle, and from which seat, is what the owner's test saves are for. Seen on
the vehicles they belong to: the Buzzard's and the Valkyrie's fire, picked on the weapon wheel (bruhmometum, Xbox, Save Garage #195).
Never on an aircraft (one with a part of another model is not delivered: neon_vehicles.air_foreign) and never on a boat (Scooter
Bros brings none)."""

# key: (part word, the place it takes, the catalog id of its own vehicle, what it is: a word of the page, BOX)
GUNS = {
    'ridgway':     (0x341de5d4, 'turret',   'ridgway',    'roof',    (-48, -70, -137, 48, 58, 48)),
    'patriot3':    (0x2534d3db, 'turret',   'patriot3',   'roof',    (-59, -57, -140, 59, 55, 60)),
    'brigade':     (0x4dabe7f6, 'turret',   'brigade',    'roof',    (-52, -76, -145, 52, 42, 106)),
    'apc':         (0x07b616d2, 'turret',   'apc',        'turret',  (-52, -76, -144, 52, 42, 52)),
    'rhino':       (0xc94ce5e2, 'turret',   'rhino',      'machine', (-56, -54, -204, 56, 57, 130)),
    'buzzard':     (0xd0675fd2, '9a9019bc', 'buzzard',    'pods',    (-110, -45, -78, 110, 97, 76)),
    'valkyrie':    (0xf41b5611, 'ae14c0c5', 'valkyrie',   'pods',    (-125, -105, -8, 125, 20, 138)),
    'valkyrie_f':  (0x42def39b, '9a9019bc', 'valkyrie',   'nose',    (-22, -22, -103, 22, 12, 22)),
    'seasparrow':  (0x9cb0e25f, 'ae14c0c5', 'seasparrow', 'machine', (-5, -38, -87, 35, 9, 1)),
    'seasparrow_r': (0xc2b52987, 'c057654a', 'seasparrow', 'rockets', (-72, -37, -58, -42, 3, 57)),
}
WORDS = {g[0]: k for k, g in GUNS.items()}
NOT_ON = ('plane', 'helicopter', 'boat')            # the kinds that take no gun of another vehicle


def may(kind, word):
    """True when `word` is a gun a vehicle of this kind (catalog class) may carry though it is not its own."""
    return (word & 0xffffffff) in WORDS and kind not in NOT_ON


def held(parts):
    """The keys of the guns in a parts list, in its order."""
    return [WORDS[p & 0xffffffff] for p in parts or () if (p & 0xffffffff) in WORDS]


def page():
    """What the page needs: [[key, word, place, catalog id, what, box]], in the order of GUNS."""
    return [[k, '%08x' % w, place, own, what, list(box)] for k, (w, place, own, what, box) in GUNS.items()]
