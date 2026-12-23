# Contributing to Astra XO · GTA VI Save Editor

Thank you for wanting to help! Astra XO is **free and open source** (GPL-3.0), and **everyone is welcome**:

- people who write their **first line of code**,
- **experienced developers**,
- people who code with **AI tools** like Claude, Codex, Copilot or Cursor (see [Using AI coding tools](#using-ai-coding-tools)).

You don't need a PS5 for most changes. You never need to share a save file.

**Contents:** [Ways to help](#ways-to-help) · [The rules](#the-rules-please-read) · [What you need](#what-you-need) ·
[1. Fork and download](#1-fork-and-download) · [2. Install](#2-install) · [3. Run it](#3-run-it) ·
[4. Make your change](#4-make-your-change) · [5. Test](#5-test) · [6. Send a pull request](#6-send-a-pull-request) ·
[Fixing a bug, step by step](#fixing-a-bug-step-by-step) · [Using AI coding tools](#using-ai-coding-tools) ·
[How your change gets into the app](#how-your-change-gets-into-the-app) · [Who can merge](#who-can-merge) · [Help](#getting-help)

---

## Ways to help

You can help without writing code:

- **Report a bug:** [open a bug report](https://github.com/jazzbuzz/astraxo-gta6-save-editor/issues/new/choose).
- **Suggest a feature or an improvement:** use the same page.
- **Test Trial features** on your own PS5 and tell us what happened. Trial features are new save edits that the
  maintainer has not confirmed on a real PS5 yet.
- **Improve the texts or translations.** The page speaks 10 languages (`ui/i18n.js`, `ui/locales.js`, and the
  `*.locales.js` files of some pages).
- **Improve the docs**, like this file or the [README](README.md).

Looking for a first task? See the [good first issue](https://github.com/jazzbuzz/astraxo-gta6-save-editor/labels/good%20first%20issue)
and [help wanted](https://github.com/jazzbuzz/astraxo-gta6-save-editor/labels/help%20wanted) labels.

## The rules (please read)

1. **No private data, ever.** Never put save files, GarlicSaves keys, passwords, tokens, PSN names, account IDs,
   console IDs or IP addresses in code, tests, issues, pull requests or screenshots.
2. **Story mode only.** Astra XO edits single-player story saves. Nothing for GTA Online or against other players.
3. **Protect players' saves.** A change that writes saves must check what it wrote (read the save back). A new
   save-changing feature carries a **Trial** label in the page until it is tested on a real PS5.
4. **Only share what you may share.** Your code and data must be your own, or under a license that allows it, with
   credit. Pictures are not part of this source (Git skips them): send us one that you made or may share on Discord or in
   your issue, with its source, and it comes with the next release.
5. **Keep the credits.** Never remove copyright or credit notices (`LICENSE`, `NOTICE.md`, `NOTICE-SaveGarage`,
   the notes at the top of files).
6. **Don't weaken tests.** Never delete or loosen a test to make it pass. Fix the code, or explain in your pull request.
7. **Be kind.** Everyone here is learning. Be patient and friendly in issues, pull requests and reviews.

## What you need

- **Windows 10 or 11.** The checks and the build run on Windows. macOS and Linux may work for running from source,
  but they are not supported right now.
- **Python 3.13** from [python.org](https://www.python.org/downloads/). In the installer, tick
  **"Add python.exe to PATH"**.
- **Node.js** (the LTS version) from [nodejs.org](https://nodejs.org/). The page's self-test uses it.
- **Git** from [git-scm.com](https://git-scm.com/), or [GitHub Desktop](https://desktop.github.com/) if you prefer
  buttons to commands.
- A free **GitHub account**.
- *Optional:* a PS5 with GTA VI, to try save changes on your own saves.

> [!TIP]
> New to Git? GitHub's [Hello World guide](https://docs.github.com/en/get-started/start-your-journey/hello-world)
> takes 10 minutes and explains branches, commits and pull requests.

## 1. Fork and download

1. Press **Fork** at the top right of the [project page](https://github.com/jazzbuzz/astraxo-gta6-save-editor).
   This makes your own copy on GitHub.
2. Download your copy. With **GitHub Desktop**: *File → Clone repository* and pick your fork.
   With the command line (PowerShell), write your GitHub name instead of `YOUR-NAME`:

   ```powershell
   git clone https://github.com/YOUR-NAME/astraxo-gta6-save-editor.git
   cd astraxo-gta6-save-editor
   ```

3. Link the official project, so you can get its newest changes later:

   ```powershell
   git remote add upstream https://github.com/jazzbuzz/astraxo-gta6-save-editor.git
   ```

## 2. Install

Run these in the project folder (PowerShell). They make a private Python folder `.venv` for this project, so
nothing else on your PC changes:

```powershell
py -3.13 -m venv .venv
.venv\Scripts\python -m pip install -r requirements-dev.txt
```

`requirements-dev.txt` installs the editor's packages (`requirements.txt`) and PyInstaller, which makes the `.exe`.

> [!NOTE]
> No `py` command? Use `python -m venv .venv` instead. Each command here calls `.venv\Scripts\python` directly, so you
> never need to "activate" anything.

## 3. Run it

**The page only (no PS5, no setup):** open `ui\index.html` in your browser and add `?mock=1` at the end of the
address. This is **demo mode**: fake data, no PS5 and no internet. A menu at the top switches between more than 170
scenes. This is the easiest way to work on the page: buttons, texts, colours, translations.

**The whole editor from source:**

```powershell
.venv\Scripts\python engine\main.py --open
```

It starts the editor's local server and opens `http://127.0.0.1:46606` in your browser. Stop it with the **Quit**
button at the top right of the page, or press **Ctrl+C** in the window where it runs. Running from source keeps its
files in the `data` folder of the project, which Git ignores.

> [!TIP]
> Close the GTA app's editor first: both use port 46606, and if that one is open, you get its page instead of yours.
> Or give yours another port for this window: `$env:GSE_PORT = '46700'`, then open `http://127.0.0.1:46700`.

> [!WARNING]
> Real PS5 transfers use your own GarlicSaves login and your own saves. Your original is always backed up first, but
> test new save changes on a save you can lose, and keep the backup.

## 4. Make your change

Make a branch for each change, with a short name:

```powershell
git checkout -b fix-money-input
```

**Where things are:**

| Folder or file | What it does |
|---|---|
| `engine/main.py` | Starts the editor. |
| `engine/app.py` | The local server and every job (download, edit, upload) that the page asks for. The API is in [docs/API.md](docs/API.md). |
| `engine/*.py` | Save reading and writing: `money.py`, `neon_vehicles.py` (cars), `neon_weapons.py`, `neon_outfits.py`, `save_doctor.py`, `inspect_save.py`, and more. Each file says at the top what it does. |
| `engine/contrib/` | Community features (the Exploration pack by Whiteshark). |
| `engine/sgx/` | Save Garage's own modules, copied unchanged (see `engine/sgx/SOURCE.txt`). |
| `engine/neon/`, `engine/rims/` | Data: cars, weapons and clothes. The pictures, the lists of others (`engine/others/`) and the models are not in the source: get them once with `python tools/get_pictures.py`. |
| `engine/test_*.py` | The tests. Each one is a small Python script. |
| `ui/` | The page: `index.html`, `app.js`, styles, and the texts in 10 languages (`i18n.js`, `locales.js`, `*.locales.js`). `mock.js` holds the demo data and `selftest.cjs` the page's self-test. |
| `vendor/poc/` | The PS5 transfer code (GarlicTransfer by earthonion). Change it only when you must, and list the change in `vendor/README.md`. |
| `tools/` | Build and check tools: `run_checks.py`, `build_editor.ps1`, `compare_build.py`. |

**Good habits:**

- Keep each pull request to **one** fix or feature. Small changes get reviewed and merged faster.
- Follow the style of the code around your change.
- Every new text in the page needs all 10 languages. If you can't translate, copy the English and say so in your
  pull request.
- Please don't change the version number (`VERSION` in `engine/app.py`) or `engine/build_kind.py`. The maintainer sets
  them for each release.

## 5. Test

Run the same checks that GitHub runs on every pull request:

```powershell
.venv\Scripts\python tools\get_pictures.py
.venv\Scripts\python tools\run_checks.py
```

It compiles every Python file, runs the page's self-test (`node ui/selftest.cjs`), and runs the engine tests that
work without private files. At the end it says **ALL CHECKS PASSED**, or names each check that failed with its output.

Useful extras:

- `.venv\Scripts\python tools\run_checks.py --list` shows the tests it runs.
- `.venv\Scripts\python tools\run_checks.py --only test_whats_new` runs one test.
- `.venv\Scripts\python tools\run_checks.py --smoke` also starts the editor from source once and checks that it
  answers (GitHub does this too).

**Add a test for your fix** when you can: copy the style of a small test like `engine/test_whats_new.py`. A test prints
`PASS ...` or `FAIL ...` for each check and ends with exit code 1 when something failed. It must not need a PS5, the
internet or a real save, so it can run on GitHub. Then add its name to `CI_TESTS` in `tools/run_checks.py`.

> [!NOTE]
> Some tests in `engine/` need real save files, which can't be shared. The maintainer runs those before each release.
> They are not in the list, so they don't run on GitHub.

**Build the app (optional).** To check that the `.exe` still builds. The build calls `python`, so the first line
makes it use the project's `.venv` (in this window only):

```powershell
$env:Path = "$PWD\.venv\Scripts;$env:Path"
python -I tools\get_pictures.py          # once: the pictures, the lists of others and the models are not in the source
powershell -ExecutionPolicy Bypass -File tools\build_editor.ps1 -Kind free
```

The build lands in `build_out\free-<version>\GTA6SaveEditor`. It is the same kind as the editor inside the GTA app, so
it only starts from that app. To try your change, run it from source (step 3). GitHub builds every pull request too.

## 6. Send a pull request

1. Save your work in Git and upload it to your fork:

   ```powershell
   git add -A
   git status
   git commit -m "Money: accept $999,999,999 in the input"
   git push origin fix-money-input
   ```

   Look at `git status` before you commit: it must not list save files, logs, `.venv` or anything private.
2. On GitHub, open your fork and press **Compare & pull request**.
3. **Fill in the three parts** of the form: *What did you change? · Why? · How did you test it?*
   A check named **Description** stays red until each part has real text.
4. Wait for the checks (about 10 to 20 minutes): **Tests**, **Build** and **Description**. If one turns red, open it to
   see why, fix it, and push again to the same branch: the pull request updates by itself.
   On your first pull request, the checks wait until the maintainer allows them to run (GitHub does this for new
   contributors).
5. The maintainer reviews your pull request and may ask questions or for changes. Please answer in the pull request.

**Keeping your fork up to date:** `main` here always has the newest code: every update of the editor brings its full
source. Before you start a new change:

```powershell
git fetch upstream
git checkout main
git merge upstream/main
git push origin main
```

> [!NOTE]
> If the page self-test fails at once in a copy you downloaded before December 2026, download a fresh copy: older
> copies may have Windows line endings, which the checks don't expect.

## Fixing a bug, step by step

1. **Find or open the issue.** Say in it that you are working on it, so nobody else does the same work.
2. **Make it happen yourself.** For the page, demo mode (`ui\index.html?mock=1`) often shows it. For saves and jobs,
   run from source.
3. **Find the code.** Search the project for a word you see on screen, for example with `git grep "Prepare changes"`
   or the search in your editor (VS Code: Ctrl+Shift+F). The page texts lead you to the code that uses them.
4. **Write a small test** that fails because of the bug (see [5. Test](#5-test)).
5. **Fix it**, then run `tools\run_checks.py` until everything passes.
6. **Send the pull request** and write `Fixes #123` (your issue's number) under *Why?*. GitHub then closes the issue
   when the fix is merged.

## Using AI coding tools

**AI-assisted contributions are welcome.** Claude, Codex, GitHub Copilot, Cursor and other tools are fine to use.

- **Give your tool the project's rules.** [AGENTS.md](AGENTS.md) has them, written for AI tools. Codex, Copilot and
  Cursor read it by themselves; Claude Code reads [CLAUDE.md](CLAUDE.md), which points to it. With other tools, start
  with: *"Read AGENTS.md and CONTRIBUTING.md first."*
- **You are the author.** Read every line your tool wrote, understand it, run `tools\run_checks.py`, and test the
  change yourself. You must be able to answer review questions about it.
- **Say so in your pull request.** Tick the AI box in the form. It is not a minus point: it helps the review.
- **Never give an AI tool private data.** No save files, keys, tokens or logs with names or IDs.
- **Keep it small.** Ask your tool for one focused change, not a rewrite of many files.

## How your change gets into the app

- After the maintainer merges your pull request, it goes into the **next release** of the editor and the GTA app.
- Every release names the exact source it is built from: [SOURCE.md](SOURCE.md) lists the tag of each one
  (`source-<editor version>`). So the public source always matches the official releases.
- A check named **Release matches source** runs when a release is published. It compares the editor inside the
  release with the source of the release's tag, and anyone can see its result under *Actions*. You can run the same
  check yourself: download the release's zip from its page, then run (with that release's tag):

  ```powershell
  git fetch upstream --tags
  .venv\Scripts\python tools\check_release.py AstraXoGta6Editor-1.6.72.zip --tag v1.6.72
  ```
- New save-changing features ship with the **Trial** label first. The maintainer takes it away after testing on a real
  PS5.

## Who can merge

- The `main` branch is **protected**. Contributors' changes come only as pull requests. Each one needs the checks
  to pass and the **maintainer's approval** ([@jazzbuzz](https://github.com/jazzbuzz)). Only the maintainer changes
  `main` (merges and releases).
- **Only the maintainer merges.** Contributors work in their own forks and never get write or admin access to this
  project. That keeps the official editor safe for every player.

## License

Astra XO is licensed under [GPL-3.0](LICENSE), with the additional terms in the [README](README.md#license-credit-and-rights)
(credit required; the Astra XO name and logo are not licensed). **By sending a pull request, you agree that your
contribution is shared under the same license.** Code or data from other projects keeps its notice and credit.

## Getting help

- Questions? Ask on [Discord](https://discord.gg/vmpcVMerAN), or in your issue or pull request.
- Found a **security problem**? Please don't post it in public. Tell the maintainer privately on
  [Discord](https://discord.gg/vmpcVMerAN) first.

Thank you for making Astra XO better! 💜
