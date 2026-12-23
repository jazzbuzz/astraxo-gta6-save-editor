@echo off
rem Started from gta6-save-editor by CoreyLyu76 (https://github.com/CoreyLyu76/gta6-save-editor), GPL-3.0; changed and extended by Astra XO since November 2026.
rem Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
rem GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these lines and every other credit in this file.
rem Astra XO - GTA VI Save Editor: opens the app (no account needed).
rem The first time, it gets the app from this project's GitHub Releases (about 210 MB) into the "app" folder.
cd /d "%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0tools\get_app.ps1"
if errorlevel 1 (
  echo.
  echo Could not get the app. Download it here: https://github.com/jazzbuzz/astraxo-gta6-save-editor/releases/latest
  pause
)
