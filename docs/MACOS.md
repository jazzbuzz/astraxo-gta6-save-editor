# Running the Astra XO GTA VI Save Editor on macOS

The official Astra XO download is a Windows app. On a Mac, use the open-source editor from
[this repository](https://github.com/jazzbuzz/astraxo-gta6-save-editor) instead. It runs natively, with no Wine needed,
and opens in your browser.

There are two ways: the **ready-made app** (quick, see below), or **run it from source** (steps 1-8; it updates itself
at each start).

---

## The quick way: the ready-made app (Trial)

**Download.** Open the newest release: [https://github.com/jazzbuzz/astraxo-gta6-save-editor/releases/latest](https://github.com/jazzbuzz/astraxo-gta6-save-editor/releases/latest).
Download the file for your Mac. **Apple menu → About This Mac** shows which one you need:

| Your Mac | The file to download |
|---|---|
| **Chip:** Apple M1 or newer | `GTA6SaveEditor-<version>-mac-apple-chip.zip` |
| **Processor:** Intel | `GTA6SaveEditor-<version>-mac-intel.zip` |

No Mac file on that page? Then run it from source (steps 1-8).

**Install.** Double-click the ZIP file. Drag **GTA6SaveEditor** into **Applications**.

**The first start.** Double-click **GTA6SaveEditor** in Applications. Apple did not sign this app, so the first time
macOS says that it cannot check it. Click **Done**. Then open **System Settings → Privacy & Security**, scroll down and
click **Open Anyway**. Enter your Mac password, then click **Open Anyway** once more. (macOS 14 or older: Control-click
the app, then click **Open**.)

**Set it up.** The editor opens in your browser. When macOS asks about **Local Network**, click **Allow**, or the PS5
is not found. If the macOS firewall is on, allow incoming connections for GTA6SaveEditor when asked: the PS5 connects
to the Mac. When macOS asks whether the app may use your **Documents** folder, click **Allow**. Then do step 4
(GarlicSaves key) and step 5 (pair the PS5) below.

Good to know:

- The app has no Dock icon, because its page is in the browser. To open the page again, go to
  **http://127.0.0.1:46606** in your browser. The app stops by itself 10 minutes after you close the page.
- Your key, the pairing and your saves are in `~/Library/Application Support/GTA6SaveEditor`.
- The ready-made app does not update itself. For a new version: close the editor's page and wait 10 minutes, until the
  old app has stopped (or restart the Mac). Then download the new ZIP file and replace the app in Applications. Your
  data stays. The first start of a new version may need **Open Anyway** and **Local Network** again.

---

## 1. What you need

- macOS with [Homebrew](https://brew.sh) installed
- **Git** and **Python 3.11 or newer**:

```
python3 --version           # 3.11 or newer? Then skip the next line
brew install python@3.12    # only if your Python is older or missing
git --version               # macOS offers to install it if it is missing
```

After `brew install`, `python3 --version` may still show the old Python. That is fine: **start.command** finds the new
one by itself.

- The PS5 with GTA VI (PPSA01547 or PPSA38500) on **the same router** as the Mac
- A free **GarlicSaves** account (you sign in from the editor)

---

## 2. Download the editor

```
mkdir -p ~/Projects
git clone https://github.com/jazzbuzz/astraxo-gta6-save-editor ~/Projects/astraxo-mac
cd ~/Projects/astraxo-mac
```

Use `git clone` as shown, not GitHub's **Download ZIP**: only a clone can update itself (step 7).

---

## 3. Start it

```
cd ~/Projects/astraxo-mac
./start.command
```

You can also double-click **start.command** in Finder.

The first start makes a Python environment (`.venv`) and installs what the editor needs. That takes a minute.
After that the editor opens in your browser at **http://127.0.0.1:46606**.

Keep the Terminal window open while you use the editor. To stop it, press **Ctrl + C** in that window.
If the editor is already running, starting it again only opens its page.

---

## 4. Get your GarlicSaves key (once per computer)

1. In the GarlicSaves card, click **Log in to GarlicSaves**.
2. A GarlicSaves page opens in your browser. Sign in, or create a free account.
3. Approve the code shown in the editor (for example `ABCD-1234`). The card turns green by itself.

Each computer needs its own key, so a key from a Windows PC does not work here. The key, the pairing and your downloaded
saves are kept in the `data` folder inside `~/Projects/astraxo-mac`. Each download also puts a dated copy of the unlocked
saves in your Documents folder, under `GTA VI Saves`. Updates do not change them.
macOS may ask if Terminal can use your Documents folder. Allow it. If you do not, these copies are not made.
(To change it later: **System Settings → Privacy & Security → Files and Folders**.)

---

## 5. Connect and pair the PS5

1. Press **Find console**. When your PS5 shows up, press **Connect**.
   macOS 15 or newer may ask to allow **Local Network** access. **Allow it**, or the PS5 is not found.
   If you missed the question, switch it on in **System Settings → Privacy & Security → Local Network**.
   If the macOS firewall is on, allow incoming connections for Python when asked.
2. **Pair once:** press **Start pairing**. Then on the PS5, open
   **Settings → System → System Software → Data Transfer** and select **GarlicTransfer Pairing**.
   The PS5 says it can't transfer data. That is expected, and the editor shows that pairing is done.

---

## 6. Edit a save

1. **Download:** save in game first, go back to the PS5 home screen, then download the save in the editor.
2. **Edit:** pick a package or switch on features, then press **Send to PS5**.
3. **Upload:** delete the GTA VI save on the PS5 first, because the PS5 won't overwrite it. Your original is
   already backed up on the Mac. Then upload the edited save and load it in game.

**Restore original** on the Upload page puts your original save back.

Don't close the editor while a PS5 transfer is running. A transfer that is cut off can leave the PS5 stuck on
"Preparing to transfer".

---

## 7. Updates

The Windows app updates itself. On a Mac, **start.command** does it: every time it starts it gets the newest version,
then starts the editor. Your key and your saves stay. With no internet it starts the version you already have.
It never updates while the editor is running.

```
./start.command --no-update      # start without looking for an update
```

Only a copy made with `git clone` (step 2) updates itself. A copy from **Download ZIP** does not, and start.command
says so at each start.

Do not close the window while an update is coming in. If one is cut off anyway, the next start finishes it, or tells
you what to do.

**"git does not work here"?** After a macOS update, git can need Apple's developer tools again. macOS may show a window
that offers to install them. Install them there, or with the command below. Then start again.

```
xcode-select --install
```

**Your start.command never says "Checking for updates..."?** Then your copy is an older one that did not update
itself yet. Update it once by hand:

```
cd ~/Projects/astraxo-mac
git pull
```

If git answers that your local changes would be overwritten, run `git checkout -- .` and then `git pull` again.
`git checkout -- .` throws away changes you made to the editor's files and puts them back as they were. Your key and
your saves stay.

"Update skipped" at every start usually means the same thing: files of the editor were changed on your Mac.
On slow internet, give the update more time: `GSE_UPDATE_WAIT=300 ./start.command`.

**Still no update? Or does `git pull` say "not a git repository"?** Then make a fresh copy and keep your data. (A copy
from a ZIP download cannot update itself.) Stop the editor first.

Is there a folder `~/Projects/astraxo-mac-old` already? Give it another name first (for example `astraxo-mac-old-2`).

```
mv ~/Projects/astraxo-mac ~/Projects/astraxo-mac-old
git clone https://github.com/jazzbuzz/astraxo-gta6-save-editor ~/Projects/astraxo-mac
mv ~/Projects/astraxo-mac-old/data ~/Projects/astraxo-mac/data
cd ~/Projects/astraxo-mac
./start.command
```

If `git clone` fails, stop there. Put the folder back and try again later:

```
mv ~/Projects/astraxo-mac-old ~/Projects/astraxo-mac
```

Is your copy in another folder? A ZIP often unpacks to `astraxo-gta6-save-editor-main`. Then leave out the first line.
In the third line, take the `data` folder from your folder, for example:

```
mv ~/Downloads/astraxo-gta6-save-editor-main/data ~/Projects/astraxo-mac/data
```

Delete the old folder only when the editor in the new copy shows your GarlicSaves key and your PS5.

Tip: drag **start.command** to the Dock to open the editor with one click.

---

## 8. Optional: build a Mac app

```
cd ~/Projects/astraxo-mac
./build_mac.sh
```

This makes `build_out/dist/GTA6SaveEditor.app` and `GTA6SaveEditor-mac.zip`, for the CPU of your Mac. The app has no
Dock icon because its page is in the browser. Double-clicking it opens the page again. It stops by itself 10 minutes
after you close the page.

The built app keeps its own data in `~/Library/Application Support/GTA6SaveEditor`, not in the project folder. Sign in
to GarlicSaves again in it (step 4).

If macOS does not open the app, go to **System Settings → Privacy & Security** and click **Open Anyway**.

An app you build yourself does not update itself: build it again after each update. Starting with **start.command**
(step 3) is simpler.

---

## Troubleshooting

| Problem | Fix |
|---|---|
| "permission denied" when you start it | Start it with `sh start.sh` |
| The ready-made app: macOS says GTA6SaveEditor "is damaged and can't be opened" | macOS says this about some apps that Apple did not sign. In Terminal: `xattr -dr com.apple.quarantine /Applications/GTA6SaveEditor.app`, then open the app again |
| A double-click says start.command "Not Opened", or names an unidentified developer | macOS 15 or newer: **System Settings → Privacy & Security**, scroll down, click **Open Anyway**. macOS 14 or older: Control-click start.command, then click **Open**. Or, in Terminal: `cd ~/Projects/astraxo-mac`, then `sh start.sh` |
| "Python 3.11 or newer was not found" | Install it (step 1), then start again |
| "The install did not finish" | Check your internet connection and start again. If it keeps happening, run the `rm -rf` command that the message shows, then start again |
| "Do not start the editor with sudo" | Start it without `sudo`. If it ran with `sudo` before, run the `chown` command it shows first |
| "Update skipped" at every start | Usually files of the editor were changed on your Mac: see step 7 |
| "The last update was cut off" or "The update stopped halfway", then "The update could not be finished here" | The message says what to do. Was the disk full, or a file of the editor open in another program? Fix that and start again. If it names files: `git checkout -- .` puts the editor's files back (changes you made to them are lost; your key and your saves stay). Then start again. Or make a fresh copy and keep your data: see step 7 |
| "git is at work in this folder" | An update was stopped a moment ago, or git is still running there. Wait a minute, then start again |
| "git does not work here" | After a macOS update, git can need Apple's developer tools again. Run `xcode-select --install`, wait until it is done, then start again |
| "This copy of the editor does not update itself" | It came from a ZIP download. Make a copy with `git clone`: see step 7 |
| Page doesn't open | Open http://127.0.0.1:46606 in your browser yourself |
| PS5 not found | Same router, Local Network allowed (step 5), PS5 on and not in rest mode |
| Pairing runs out of time | The PS5 could not reach the Mac. Allow Local Network and incoming connections for Python (step 5), then press **Start pairing** again |
| Upload stuck on "Waiting for Data Transfer" | Restart the PS5, open Data Transfer again and select the editor |
| GarlicSaves code expired | Click **Log in to GarlicSaves** again for a new code (codes last about 10 minutes) |

**"Address already in use":** another program uses port 46606. The first command shows which one. The second starts
the editor on another port.

```
lsof -nP -iTCP:46606 -sTCP:LISTEN
GSE_PORT=46700 ./start.command
```

From then on, start it this way every time.

**"Offline" banner, but your internet works:** run the command below. `000` means no connection. Any other number
means GarlicSaves answers; if login, downloads and uploads work, ignore the banner.

```
curl -sS -m 10 -o /dev/null -w '%{http_code}\n' https://garlicsaves.com/
```

Help and news: the project's [Discord](https://discord.gg/vmpcVMerAN).

Use this only on your own story-mode saves, never online.
