# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
# Astra XO. GPL-3.0.
"""Tattoos players sent with their item ids and names (Trial, 2.1.17; the owner, 2026-12-20: "Please, whatever I'm sending you,
put them with the names"). They are no tattoo the parlours sell (sgx/tattoodata.py has none of them), so the Tattoo editor did
not offer them. extend() adds them to the tattoo module's offer as 'experimental' (never seen in a game-written save), with the
name and body part the player gave; the tattoo module then writes one exactly as it writes a bought tattoo (the inventory row and
the kit together, its own checks and read-back) and takes it off the same way. Whether the game draws it on the character is
not known yet: the page shows them as not tested, and players test them.

TATTOOS: item id -> (character, name, body part as app.TATTOO_ZONES names it). First list (Discord, 2026-12-20): the San4San
gang's tattoos, for Jason."""
TATTOOS = {
    '5bbca766': ('jason', 'San4San Chest Tattoo', 'torso'),
    '8cbbd353': ('jason', 'San4San Back Tattoo', 'back'),
    '796b7de4': ('jason', 'San4San Stomach Tattoo', 'torso'),
    'fcf72980': ('jason', 'San4San Left Arm Sleeve', 'larm'),
    '58820963': ('jason', 'San4San Right Arm Tattoo', 'rarm'),
}
ZONE = {k: v[2] for k, v in TATTOOS.items()}


def by_group(offer, zone):
    """2026-12-23: the body part of tattoos without a picture, from the game itself. It sorts its tattoos into groups (the offer's 'group'),
    and all tattoos of one group whose part is known (zone: {id: part}) sit on the same part: 112 groups of both characters, no exception
    (test_tattoo_pics checks it). -> {id: part} of the others of those groups; a group nobody knows a tattoo of stays without a part."""
    seen = {}
    for o in offer:
        if o.get('group') and zone.get(o['id']):
            seen.setdefault(o['group'], set()).add(zone[o['id']])
    return {o['id']: next(iter(seen[o['group']])) for o in offer if not zone.get(o['id']) and len(seen.get(o.get('group'), ())) == 1}


def extend(TT):
    """Adds TATTOOS to the tattoo module TT's OFFER (once; a tattoo it offers already stays as it is). -> how many were added."""
    n = 0
    for i, (who, name, _zone) in TATTOOS.items():
        h = int(i, 16)
        if h in TT.OFFER:
            continue
        TT.OFFER[h] = {'id': i, 'who': who, 'name': name, 'style': None, 'group': i, 'shelf': False, 'retired': False,
                       'seen': False, 'way': 'experimental', 'player': True}
        n += 1
    return n
