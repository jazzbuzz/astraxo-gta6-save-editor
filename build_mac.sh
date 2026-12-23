#!/bin/bash
# Started from gta6-save-editor by CoreyLyu76 (https://github.com/CoreyLyu76/gta6-save-editor), GPL-3.0; changed and extended by Astra XO since November 2026.
# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these lines and every other credit in this file.
# 打包成 build_out/dist/GTA6SaveEditor.app 和 GTA6SaveEditor-mac.zip（架构跟随所用 Python）
# Builds the Mac app: build_out/dist/GTA6SaveEditor.app and GTA6SaveEditor-mac.zip, for the CPU of this Mac.
# The work is in tools/build_unix.sh, which the Linux build uses too.
cd "$(dirname "$0")" || exit 1
exec /bin/sh tools/build_unix.sh "$@"
