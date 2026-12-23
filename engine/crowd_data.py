# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
"""Exact people of the crowd (engine/crowd.py). Made by tools/gen_crowd.py from the lists players posted; do not edit."""
# 2026-12-23 (2.2.0): the list itself is engine/others/crowd.json, data beside the program, not in the public source
# (engine/others_data.py). The names below are the same as before.
# They are read at their first use (others_data.lazy): PEOPLE.
from others_data import lazy as _lazy
__getattr__ = _lazy(__name__, 'crowd', PEOPLE=[])
