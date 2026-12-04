@echo off
rem Astra XO - GTA VI Save Editor: opens the app (sign in or create an account).
rem The first time, it gets the app from this project's GitHub Releases (about 120 MB) into the "app" folder.
rem To run the editor from this source code in your browser instead (developers): start-source.bat
cd /d "%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0tools\get_app.ps1"
if errorlevel 1 (
  echo.
  echo Could not get the app. Download it here: https://github.com/jazzbuzz/astraxo-gta6-save-editor/releases/latest
  pause
)
