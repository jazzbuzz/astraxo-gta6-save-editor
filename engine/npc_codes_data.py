# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
"""Names of the game's NPC models (2.2.0; engine/npc_code.py). Made by tools/gen_npc_codes.py; do not edit. MODELS: the names of models our
tables hold only as a number, each proven by that number. ALONE: models whose face no table of ours has. The names are the game's own;
read in XenoKing's NPC list (with permission; NOTICE.md)."""
# 2026-12-23 (2.2.0): the list itself is engine/others/npc_codes.json, data beside the program, not in the public source
# (engine/others_data.py). The names below are the same as before.
# They are read at their first use (others_data.lazy): MODELS, ALONE.
from others_data import lazy as _lazy
__getattr__ = _lazy(__name__, 'npc_codes', MODELS=[], ALONE=[])
