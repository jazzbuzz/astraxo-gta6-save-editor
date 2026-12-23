# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these lines and every other credit in this file.
"""Looks copied from a player's save, kit for kit (Characters, Trial, editor 2.1.21): "Demon" on Lucia and "Lord Demon" on Jason.

The owner, 2026-12-20, of a save a friend of his sent: "demon and lord demon ... it have them in this save! we need them exactly!".
That save holds two demon looks with far more pieces than this editor's demon looks (new_looks.py: demon_fast, demon_slow, from
VIce Studio's data). tools/gen_save_looks.py takes them out of it the way Save Garage (by NotHGM) takes a look from a community
save (his tools/gen_charlooksworn.py --community): only the look's kits, their states and the game's render-cache entries for
them, nothing of the player. The data is save_looks_data.py.

HOW THEY ARE WRITTEN
  As Save Garage writes a community save's look (his charlooks.py _presets(): 'cw', 'community'): the look's kits by group into
  every look record with a face, the outfit worn (9d26590d) as that save holds it, in its order, and the render cache in the
  save's own order (zone, after) with the save's own entries. Nothing of the look is changed by a rule of ours (new_looks.py
  leaves 'cw' looks alone: "a look of a working save stays as he writes it").

  register() runs after characters.py has taken the looks whose head another look has out of his table (same_head), so these two
  stay: they share their heads with demon_fast and demon_slow, and his reader (charlooks.now) tells them apart by the share of
  their pieces (all of them are in a save this writes).
  A cache entry goes into his table of entries (ALL_CACHE) only where no look has one for that kit yet: a look's own entries never
  replace another look's. Each look carries its own entries ('cache'), which his writer uses for it.

TESTED: the owner, 2026-12-20, on his PS5: both on a save of his own written by this module, as the friend's save shows them (his photos).
"""
import save_looks_data as D
from sgx import charlooksdata as CD
from sgx164 import charlooks as CL

BASE = {'lucia': ('demon_fast', 'fr1'), 'jason': ('demon_slow', 'mr1')}     # the look whose model it is (the same head)
REPLACES = (('lucia', 'demon_fast'), ('jason', 'demon_slow'))     # the cards they take the place of (characters.py)
AKA = {(0, 'demon_save'): 'Fast Demon monster', (1, 'lord_demon'): 'Slow Demon monster'}   # the old names, to find them by
LOOKS = tuple((('lucia', 'jason').index(d['who']), k.partition('/')[2], d['name']) for k, d in sorted(D.LOOKS.items()))   # (inv, id, name)


def preset(key, d):
    who, _, i = key.partition('/')
    base, fit = BASE[who]
    model = CL.PRESETS[(who, base)]['model'] if (who, base) in CL.PRESETS else ''
    p = {'id': i, 'model': model, 'who': who, 'fit': fit, 'name': d['name'], 'about': "From a player's save", 'src': 'community',
         'gen': False, 'cw': True, 'community': True, 'faceOnly': False, 'kind': 'monster', 'outfits': 1,
         'aka': ' '.join(x for x in (d['aka'], (CL.PRESETS.get((who, base)) or {}).get('aka')) if x),    # the old look's words too
         'zone': list(d['zone']), 'after': list(d['after']), 'looked': list(d['looked'])}
    for g in CL.GROUPS + ('worn', 'outfit'):
        p[g] = [list(x) for x in d[g]]
    p['cache'] = {k: v.encode() for k, v in d['cache'].items()}
    return p


def register():
    """Puts the two looks into charlooks' tables. Once: a second call changes nothing."""
    for key, d in sorted(D.LOOKS.items()):
        who, _, i = key.partition('/')
        if (who, i) in CL.PRESETS:
            continue
        p = preset(key, d)
        own = CD.OWN[who]
        for k, v in p['cache'].items():
            if k not in own:
                CL.ALL_CACHE.setdefault(k, v)                # a look's own entries never replace another look's
        CL.PRESETS[(who, i)] = p
        CL.WORN_KITS.update(k for k, _ in p['worn'])
        for g in CL.GROUPS:
            for k, _ in p[g]:
                CL._PRESET_KITS.setdefault(k, g)
    CL._BRINGS.clear()
