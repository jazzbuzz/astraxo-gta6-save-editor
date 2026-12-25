# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these lines and every other credit in this file.
"""Data of engine/headcodes.py (2026-12-24): engine/others/headcodes.json, read at the first use (its credit is in the file and in NOTICE.md).
  PLACE: {kit: place} for the heads whose drawing record names no place ($0xb53667be 00000000).
  EYES: {head: (its eyes, their state)}: the eyes the game's list gives each head (every one with its drawing record).
Without the file: no such head has a place, and a head comes without eyes of its own."""
import others_data

__getattr__ = others_data.lazy(__name__, 'headcodes', PLACE={}, EYES={})
