# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
"""2026-12-24 worn_fix (engine/anywear.py better()): SWAP {item + state (16 hex): the better item + state of the same piece}, 61 codes whose
own version shows wrong in the game. The list is another maker's (engine/others/worn_fix.json; credit in NOTICE.md): it ships beside the
program and stays out of the public source (engine/others_data.py). Without the file: no swap."""
import others_data

SWAP = others_data.load('worn_fix', SWAP={})['SWAP']
