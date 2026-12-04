# About this source

This is the complete source code of the GTA VI Save Editor (the editor used by the Astra XO app), published under
the GNU General Public License v3.0 (see `LICENSE` and `NOTICE.md`).

## Not included (on purpose)

- **Pictures.** The vehicle, weapon and car-mod pictures (GTA Wiki, XenoKing, GTABase.com, six.mics.dev), the PS5
  photo and the Lucia and Jason paintings by dyln are used with permission **in this editor only**. They are not
  under the GPL and may not be republished, so they are not here. The editor runs without them (no pictures shown).
- **Saves and test saves.** Players' saves are private. A few engine tests need decrypted saves of your own
  (they say which file is missing).
- **The Astra XO name and logo.** They are not covered by the GPL. Copies and modified versions must use their own
  name and logo and must not say they are Astra XO.

## Build

- Run from source: see "Run from source" in `README.md` (Python 3, `pip install -r requirements.txt`, then `start.bat`).
- Windows build: `tools\build_editor.ps1 -Kind user` (PyInstaller).
