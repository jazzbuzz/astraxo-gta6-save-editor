# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
# Data: six.mics.dev (GTA VI Explorer by Mic Scripts), used with permission (2026-12-02), credit "via six.mics.dev".
"""The clothes of six.mics.dev for Paste anything (engine/anypiece.py): 2757 models, 25267 item ids. Made by
tools/gen_site_pieces.py (read it for what is in here and what is left out); do not edit by hand."""
# 2026-12-23 (2.2.0): the list itself is engine/others/sitepieces.json, data beside the program, not in the public source
# (engine/others_data.py). The names below are the same as before.
# They are read at their first use (others_data.lazy): SHA, DATA_Z.
from others_data import lazy as _lazy
# Without the file: an empty index in the same shape ({layers, m, sn, subs, tags}, zlib + base64), so anypiece.py finds nothing
# instead of failing to unpack an empty text.
__getattr__ = _lazy(__name__, 'sitepieces', SHA='4a5c556c0efc5ecf5cb87169e1f5e9fe135fa93816858b82b31422a6102b6d68',
                    DATA_Z='eNqrVspJrEwtKlayio7VUcqFUMV5SlbVtUC6NAkqUZKYDmbVAgB19w9B')
