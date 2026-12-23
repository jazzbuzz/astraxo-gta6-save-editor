# Notes for AI coding tools

These notes are for AI coding tools (Claude, Codex, GitHub Copilot, Cursor and others) that help someone contribute
to Astra XO · GTA VI Save Editor. People: please read [CONTRIBUTING.md](CONTRIBUTING.md); it says the same in more words.
The maintainer's own release work (exports, tags, releases) follows the maintainer's notes, not this file.

## What this project is

A Windows desktop tool that edits **single-player story-mode saves** of GTA VI on PS5, without a jailbreak. The PS5's
own Data Transfer moves the encrypted save to the PC (the GarlicTransfer code in `vendor/poc`), the GarlicSaves service
decrypts and re-encrypts it, and the editor changes it on the PC. The user interface is a local web page (`ui/`) served
by a Python engine (`engine/`) on `http://127.0.0.1:46606`.

## Commands (Windows, PowerShell, in the project folder)

```powershell
py -3.13 -m venv .venv                                         # once
.venv\Scripts\python -m pip install -r requirements-dev.txt    # once
.venv\Scripts\python -I tools\get_pictures.py                  # once: the pictures are not in the source
.venv\Scripts\python tools\run_checks.py                       # the checks GitHub runs on every pull request
.venv\Scripts\python tools\run_checks.py --only test_whats_new # one test
.venv\Scripts\python tools\run_checks.py --smoke               # also start the editor once from source
.venv\Scripts\python engine\main.py --open                     # run the editor from source
$env:Path = "$PWD\.venv\Scripts;$env:Path"                    # the build calls `python`: use .venv's
powershell -ExecutionPolicy Bypass -File tools\build_editor.ps1 -Kind free   # build the .exe (optional)
```

If `engine\main.py` only opens a page and stops, the GTA app's editor already uses port 46606: close it, or set
`$env:GSE_PORT` to another port.

The page alone, with fake data and no engine: open `ui/index.html?mock=1` in a browser (demo mode).

## Map

- `engine/main.py` starts the editor; `engine/app.py` is the local server and every job (download, edit, upload).
  Its API is described in `docs/API.md`.
- `engine/*.py`: save reading and writing (`money.py`, `neon_vehicles.py`, `neon_weapons.py`, `neon_outfits.py`,
  `save_doctor.py`, `inspect_save.py`, ...). Each file explains itself at the top.
- `engine/contrib/`: community features (Whiteshark's Exploration pack). `engine/sgx/`: Save Garage's own modules,
  copied unchanged (`engine/sgx/SOURCE.txt`): do not edit them; change how they are used instead.
- `engine/neon/`, `engine/rims/`, `engine/standouts/`: data with its credit files (the pictures are not in the source:
  `tools/get_pictures.py` puts them there).
- `ui/`: `index.html`, `app.js` and the page modules, styles, texts in 10 languages (`i18n.js`, `locales.js`,
  `*.locales.js`), demo data (`mock.js`), the page self-test (`selftest.cjs`).
- `vendor/poc/`: GarlicTransfer (PS5 transfer). Change it only when needed, and list each change in `vendor/README.md`.
- `tools/`: `run_checks.py` (the checks), `build_editor.ps1` (the build), `compare_build.py` (build vs. source).

## Rules

1. **No private data.** Never add save files (`*.dat`), GarlicSaves keys, passwords, tokens, PSN names, account IDs,
   console IDs, IP addresses or local paths to code, tests, docs, commits or pull requests.
2. **Story mode only.** Nothing for GTA Online or against other players.
3. **Save safety.** Code that writes a save must read the result back and check it. New save-changing features get a
   **Trial** label in the page. Never remove the backup the editor makes before an upload.
4. **Tests.** Never delete, skip or loosen a test to make it pass. A new test is a plain script, `engine/test_<name>.py`,
   that prints `PASS ...` / `FAIL ...` lines and exits with 1 when a check failed (see `engine/test_whats_new.py`).
   A test that runs on GitHub (listed in `CI_TESTS` in `tools/run_checks.py`) must not need a PS5, a real save, the
   internet or the LAN: loopback and fakes only, never the ports 1004-1006 or 46606.
5. **Run `tools\run_checks.py`** before you say a change is done, and report its real result.
6. **Texts.** Every new text in the page needs all 10 languages (`en` is the reference). Keep the editor's plain,
   short style.
7. **Don't touch** `VERSION` in `engine/app.py`, `engine/build_kind.py`, `LICENSE`, the credit and copyright notices
   (`NOTICE.md`, `NOTICE-SaveGarage`, the notes at the top of files) or the Save Garage files in `engine/sgx/`.
8. **Licenses and credit.** The project is GPL-3.0 with extra terms (credit required, no use of the Astra XO name or
   logo). Code or data from elsewhere needs a compatible license and a credit. No pictures: they are
   not part of the source. No new Python package without a clear reason (say it in the pull request).
9. **Keep changes small and focused**, in the style of the code around them. No mass reformatting or renaming.
10. **Pull requests** fill in the template: *What did you change? · Why? · How did you test it?*, and tick the box that
    says an AI tool helped. The human contributor must understand and stand behind every line.
