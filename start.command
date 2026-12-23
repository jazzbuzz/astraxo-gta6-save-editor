#!/bin/bash
# Started from gta6-save-editor by CoreyLyu76 (https://github.com/CoreyLyu76/gta6-save-editor), GPL-3.0; changed and extended by Astra XO since November 2026.
# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these lines and every other credit in this file.
# macOS：双击从源码运行
# macOS: double-click to run from source. The work is in start.sh, which Linux uses too (updates, Python check, .venv).
cd "$(dirname "$0")" || exit 1
exec /bin/sh ./start.sh "$@"
