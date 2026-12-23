# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
# Astra XO by JazzBuzz, GPL-3.0
# Data of engine/animals.py (2026-12-22), made by the ANIMALS helper's gen.py; facts only, no code of others.
# XENO_PARTS: the animal pieces of XENO's local parts list (via XenoKing, credit in NOTICE.md only): (game model name, part, place, codes).
# Its 16-digit codes end in the base state 44e21c90; only the first 8 digits (the piece) are kept. None of them has a drawing record
# on this PC (charlooks ALL_CACHE), none is in our NPC tables or npcwear, and none was in any of the real saves scanned (SAVES).
# 2026-12-23 (2.2.0): the list itself is engine/others/animals.json, data beside the program, not in the public source
# (engine/others_data.py). The names below are the same as before.
# They are read at their first use (others_data.lazy): XENO_PARTS, XENO_NPC, SAVES, ANY, WORN, WHEEL, OUTFIT, LOOK.
from others_data import lazy as _lazy
__getattr__ = _lazy(__name__, 'animals', XENO_PARTS=(), XENO_NPC=(), SAVES=0, ANY={}, WORN={}, WHEEL={}, OUTFIT={}, LOOK={})
