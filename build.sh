#!/bin/bash
# 打包成 build_out/dist/GTA6SaveEditor（架构跟随所用 Python）
set -euo pipefail
cd "$(dirname "$0")"
ROOT="$PWD"
PY="${PYTHON:-python3}"
[ -x .venv/bin/python ] || "$PY" -m venv .venv
.venv/bin/pip install -q -r requirements.txt pyinstaller

.venv/bin/python -m PyInstaller engine/main.py --name GTA6SaveEditor --onedir --noconfirm --clean \
  --distpath build_out/dist --workpath build_out/work --specpath build_out \
  --paths "$ROOT/engine" \
  --add-data "$ROOT/vendor:vendor" --add-data "$ROOT/ui:ui" --add-data "$ROOT/engine/workers:engine/workers" \
  --add-data "$ROOT/LICENSE:." --add-data "$ROOT/README.md:." \
  --hidden-import app --hidden-import money --hidden-import garlic \
  --hidden-import sqlite3 --hidden-import ipaddress --hidden-import select --hidden-import uuid --hidden-import dataclasses \
  --hidden-import tempfile --hidden-import argparse --hidden-import contextlib --hidden-import stat --hidden-import zipfile --hidden-import psutil \
  --collect-all cryptography

echo "Built build_out/dist/GTA6SaveEditor"
