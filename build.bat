@echo off
rem Started from gta6-save-editor by CoreyLyu76 (https://github.com/CoreyLyu76/gta6-save-editor), GPL-3.0; changed and extended by Astra XO since November 2026.
rem Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
rem GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these lines and every other credit in this file.
rem 打包成 dist\GTA6SaveEditor\GTA6SaveEditor.exe（免安装目录版）
cd /d "%~dp0"
rem The Astra XO editor installed on this PC lives in build_out\dist: never build the standalone kind over it.
if exist "build_out\dist\GTA6SaveEditor\_internal\astraxo_only.flag" (
  echo build_out\dist\GTA6SaveEditor is the Astra XO editor installed on this PC: not building over it.
  echo The owner's copy: tools\build_editor.ps1 -Kind owner, then tools\install_when_stopped.ps1.
  exit /b 1
)
python -m PyInstaller engine\main.py --name GTA6SaveEditor --noconsole --onedir --noconfirm --clean ^
  --distpath build_out\dist --workpath build_out\work --specpath build_out ^
  --paths engine ^
  --add-data "%~dp0vendor;vendor" --add-data "%~dp0ui;ui" --add-data "%~dp0engine\workers;engine\workers" --add-data "%~dp0engine\unlocks.json;engine" ^
  --add-data "%~dp0LICENSE;." --add-data "%~dp0README.md;." ^
  --hidden-import app --hidden-import money --hidden-import garlic ^
  --hidden-import sqlite3 --hidden-import ipaddress --hidden-import select --hidden-import uuid --hidden-import dataclasses ^
  --hidden-import tempfile --hidden-import argparse --hidden-import contextlib --hidden-import stat --hidden-import zipfile --hidden-import psutil ^
  --collect-all cryptography --icon "%~dp0assets\astraxo.ico"
