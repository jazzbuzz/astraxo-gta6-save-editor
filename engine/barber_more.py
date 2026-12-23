# Written by lm3dptfy (https://github.com/lm3dptfy), GPL-3.0; changed by Astra XO.
# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these lines and every other credit in this file.
"""More beards for Jason (2026-12-14, Trial; by lm3dptfy): beard kits Save Garage's Barber (sgx/barber.py) already knows as
beards (its EXPLORER_BEARDS, so it reads and swaps them like a story beard: the kit only, in each look with hair, read back
after writing) but doesn't offer, because nothing named them. Mic's GTA VI Explorer (six.mics.dev, used with Mic's OK,
2026-12-14) lists every street ped's wardrobe pieces with their item ids (data/street_parts.json): that names 63 of them,
and the 6 worn kits Save Garage learnt from game saves (BEARD_WORN) have exactly the ids it gives, so the names hold.
The 7 already offered (the story beards) are left out here; 56 remain. Model names are the game's file names; the page
groups them by type ('group') with a drop-down. No picture: none of these is sold anywhere. Not tried on a PS5."""
import re
import threading

CREDIT = 'Item ids: GTA VI Explorer by Mic (six.mics.dev)'

# kit id -> the beard's model file in the game (six.mics.dev street ped pieces)
# 2026-12-23 (2.2.0): the list is engine/others/barber_more.json, data beside the program, not in the public source (engine/others_data.py)
from others_data import load as _load  # noqa: E402
BEARDS = _load('barber_more', BEARDS={})['BEARDS']
TYPES = {'bandholz': 'Bandholz beard', 'box': 'Box beard', 'chops': 'Mutton chops', 'ducktail': 'Ducktail beard',
         'dutch': 'Dutch beard', 'full': 'Full beard', 'goatee': 'Goatee', 'pencil': 'Pencil moustache',
         'soulpatch': 'Soul patch', 'stache': 'Moustache', 'strip': 'Chin strip', 'stubble': 'Stubble', 'vandyke': 'Van Dyke'}
WHOSE = {'cs_billy': "Billy's", 'cs_cal': "Cal's", 'cs_danny': "Danny's", 'cs_morris': "Morris's", 'u_m_m_tower_able_00': "Tower guard's"}


def entries():
    """The offer entries, in the barber's shape for a story kit (no inventory row, the kit itself worn), each with
    'group' (its type: the page's drop-down) and 'file' (the model). Names: "Goatee 05 · straight", "Billy's goatee";
    the same name twice or more gets a, b, c in model then id order."""
    out = []
    for kit, model in sorted(BEARDS.items(), key=lambda x: (x[1], x[0])):
        who, kind, num, hair = re.fullmatch(r'(?:(.+)_)?beard([a-z]+)_mr1_(\d{3})_([a-z]+)_l\d\d_[mn]', model).groups()
        group = TYPES[kind]
        name = '%s %s' % (WHOSE[who], group[0].lower() + group[1:]) if who else '%s %02d · %s' % (group, int(num), hair)
        out.append({'id': kit, 'name': name, 'source': 'more', 'row': False, 'model': kit, 'wears': kit, 'tested': False,
                    'group': group, 'file': model})
    for o in out:
        twins = [x['id'] for x in out if x['name'] == o['name']]
        if len(twins) > 1:
            o['twin'] = 'abcdef'[twins.index(o['id'])]
    for o in out:
        o['name'] += (' ' + o.pop('twin')) if 'twin' in o else ''
    return out


def extend(BB):
    """Adds the beards to Save Garage's Barber, once: its offer (what /api/barber shows), BY_ID (what apply accepts) and
    NAMES (what read calls a worn one). Only kits it already reads as Jason's beards, never one it offers already."""
    with _ONCE:                          # two questions of the page at once: still added once
        if not getattr(BB, '_more_beards', False):
            _extend(BB)


_ONCE = threading.Lock()


def _extend(BB):
    have = {x['id'] for x in BB.OFFER['jason']['beard']}
    for o in entries():
        if o['id'] in have or int(o['id'], 16) not in BB.BEARD_KITS:
            continue
        BB.OFFER['jason']['beard'].append(o)
        BB.BY_ID['jason']['beard'][o['id']] = o
        BB.NAMES.setdefault(o['id'], o['name'])
    BB._more_beards = True
