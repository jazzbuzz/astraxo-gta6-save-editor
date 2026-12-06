@echo off
rem Astra XO - GTA VI Save Editor: opens the app (no account needed).
rem The first time, it gets the app from this project's GitHub Releases (about 210 MB) into the "app" folder.
cd /d "%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0tools\get_app.ps1"
if errorlevel 1 (
  echo.
  echo Could not get the app. Download it here: https://github.com/jazzbuzz/astraxo-gta6-save-editor/releases/latest
  pause
)
