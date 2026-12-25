# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these lines and every other credit in this file.
"""Every NPC and outfit of the Custom Build page (2026-12-23): the lists of engine/others/allpeople.json (tools/gen_allparts.py makes them and says
what they hold; the credit is in the file and in NOTICE.md), read at the first use."""
import others_data

__getattr__ = others_data.lazy(__name__, 'allpeople', CODES=[], GROUPS={}, PEOPLE=[], FACES=[], OUTFITS=[], IDEAS=[], LOOKS=[], BODIES=[])
