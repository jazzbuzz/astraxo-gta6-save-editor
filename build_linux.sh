#!/bin/sh
# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
# Builds the Linux app: build_out/dist/GTA6SaveEditor/ and GTA6SaveEditor-linux-<cpu>.tar.gz, for this computer's CPU.
# The work is in tools/build_unix.sh, which the Mac build uses too.
cd "$(dirname "$0")" || exit 1
exec /bin/sh tools/build_unix.sh "$@"
