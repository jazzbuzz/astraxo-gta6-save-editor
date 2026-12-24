# Running the Astra XO GTA VI Save Editor on Linux

The official Astra XO download is a Windows app. On Linux, run the open-source editor from
[this repository](https://github.com/jazzbuzz/astraxo-gta6-save-editor) instead. It runs natively, with no Wine needed,
and opens in your browser.

> **Linux support is new (Trial).** If a step does not work for you, tell us on
> [Discord](https://discord.gg/vmpcVMerAN) and name your Linux system.

There are two ways: the **ready-made app** (quick, see below), or **run it from source** (steps 1-9; it updates itself
at each start and also works on older systems).

---

## The quick way: the ready-made app (Trial)

It needs a PC with an Intel or AMD processor (x86-64) and a newer system: Ubuntu 24.04, Linux Mint 22, Debian 13,
Fedora 40 or newer. On older systems, run it from source (steps 1-9). It also needs **curl**: on Debian, Ubuntu and
Linux Mint, `sudo apt install curl`.

**Download.** Open the newest release: [https://github.com/jazzbuzz/astraxo-gta6-save-editor/releases/latest](https://github.com/jazzbuzz/astraxo-gta6-save-editor/releases/latest).
Download `GTA6SaveEditor-<version>-linux-x86_64.tar.gz`. No Linux file on that page? Then run it from source.

**Unpack it and start it:**

```
mkdir -p ~/Apps
tar -xzf ~/Downloads/GTA6SaveEditor-*-linux-x86_64.tar.gz -C ~/Apps
~/Apps/GTA6SaveEditor/GTA6SaveEditor
```

If there is more than one of these files in Downloads, write the full name of the new one in the `tar` line.

**Set it up.** The editor opens in your browser. Then do step 4 (allow the PS5 ports, once: the two commands under "To
do it by hand"), step 5 (GarlicSaves key) and step 6 (pair the PS5) below.

Good to know:

- It has no window: its page is in the browser. Start it again to open the page. It stops by itself 10 minutes after
  you close the page. Do not start it with `sudo`.
- Your key, the pairing and your saves are in `~/GTA6SaveEditor`.
- The ready-made app does not update itself. For a new version: close the editor's page and wait 10 minutes, until the
  old app has stopped (or restart the PC). Then remove the old app with `rm -rf ~/Apps/GTA6SaveEditor`, and unpack and
  start the new file as above. Your data stays.

---

## 1. What you need

- A Linux PC with a desktop and a web browser
- **Python 3.11 or newer**, **curl** and **git**. Install them with the line for your system:

```
sudo apt install python3 python3-venv curl git      # Debian, Ubuntu, Linux Mint
sudo dnf install python3 curl git                   # Fedora
sudo pacman -S python curl git                      # Arch, Manjaro
sudo zypper install python3 curl git                # openSUSE
```

```
python3 --version      # needs 3.11 or newer
```

Ubuntu 22.04 comes with Python 3.10, which is too old. Install 3.11 beside it; the editor finds it by itself:

```
sudo apt install python3.11 python3.11-venv curl git
```

Debian 11 has no Python that is new enough: use Debian 12 or newer. On openSUSE Leap the package is `python311`.

Do not use WSL (Linux inside Windows). There the PS5 usually cannot reach the editor. On Windows, use the Windows app.

- The PS5 with GTA VI (PPSA01547 or PPSA38500) on **the same router** as the PC
- A free **GarlicSaves** account (you sign in from the editor)

---

## 2. Download the editor

```
mkdir -p ~/Projects
git clone https://github.com/jazzbuzz/astraxo-gta6-save-editor ~/Projects/astraxo
cd ~/Projects/astraxo
```

Use `git clone` as shown, not GitHub's **Download ZIP**: only a clone can update itself (step 8).

---

## 3. Start it

```
cd ~/Projects/astraxo
./start.sh
```

The first start makes a Python environment (`.venv`) and installs what the editor needs. That takes a minute.
After that the editor opens in your browser at **http://127.0.0.1:46606**.

Start it in a terminal as shown, not with a double-click in the file manager: without a terminal window you see no
messages and cannot stop the editor.

Keep the terminal window open while you use the editor. To stop it, press **Ctrl + C** in that window.
If the editor is already running, starting it again only opens its page.

---

## 4. Allow the PS5 ports (once)

For pairing and for Upload the PS5 connects to ports 1004-1006 on your PC. Linux keeps the ports below 1024 for the
root user, so a normal program may not use them.

`./start.sh` sees this and offers to change it. Answer **Y** and type your password. To do it by hand:

```
echo 'net.ipv4.ip_unprivileged_port_start=1004' | sudo tee /etc/sysctl.d/90-astraxo.conf
sudo sysctl -w net.ipv4.ip_unprivileged_port_start=1004
```

The first line keeps the setting after a restart. The second one switches it on now.
It lets normal programs use ports 1004-1023 too. Do not start the editor with `sudo` instead.

No `sudo` on your system? Become root with `su -` and run the two commands without the word `sudo`.

To undo it: `sudo rm /etc/sysctl.d/90-astraxo.conf` (as root: the same without the word `sudo`), then restart the PC.

**Firewall.** If a firewall is switched on, let the PS5 in:

```
# Fedora and other systems with firewalld
sudo firewall-cmd --permanent --add-port=1004-1005/tcp --add-port=1006/udp
sudo firewall-cmd --reload

# Ubuntu, only if you switched ufw on (check: sudo ufw status)
sudo ufw allow 1004:1005/tcp
sudo ufw allow 1006/udp
```

---

## 5. Get your GarlicSaves key (once per computer)

1. In the GarlicSaves card, click **Log in to GarlicSaves**.
2. A GarlicSaves page opens in your browser. Sign in, or create a free account.
3. Approve the code shown in the editor (for example `ABCD-1234`). The card turns green by itself.

Each computer needs its own key, so a key from a Windows PC does not work here. The key, the pairing and your downloaded
saves are kept in the `data` folder inside `~/Projects/astraxo`. Each download also puts a dated copy of the unlocked
saves in your Documents folder, under `GTA VI Saves`. Updates do not change them.

---

## 6. Connect and pair the PS5

1. Press **Find console**. When your PS5 shows up, press **Connect**.
2. **Pair once:** press **Start pairing**. Then on the PS5, open
   **Settings → System → System Software → Data Transfer** and select **GarlicTransfer Pairing**.
   The PS5 says it can't transfer data. That is expected, and the editor shows that pairing is done.

---

## 7. Edit a save

1. **Download:** save in game first, go back to the PS5 home screen, then download the save in the editor.
2. **Edit:** pick a package or switch on features, then press **Send to PS5**.
3. **Upload:** delete the GTA VI save on the PS5 first, because the PS5 won't overwrite it. Your original is
   already backed up on the PC. Then upload the edited save and load it in game.

**Restore original** on the Upload page puts your original save back.

Don't close the editor while a PS5 transfer is running. A transfer that is cut off can leave the PS5 stuck on
"Preparing to transfer".

---

## 8. Updates

`./start.sh` gets the newest version every time it starts, then starts the editor. Your key and your saves stay.
With no internet it starts the version you already have. It never updates while the editor is running.

```
./start.sh --no-update      # start without looking for an update
```

Only a copy made with `git clone` (step 2) updates itself. A copy from **Download ZIP** does not, and `./start.sh` says
so at each start.

Do not close the window while an update is coming in. If one is cut off anyway, the next start finishes it, or tells
you what to do.

"Update skipped" at every start usually means that files of the editor were changed on your PC. `git status` shows
which. `git checkout -- .` throws those changes away and puts the editor's files back as they were (your key and your
saves stay). The next start updates. On slow internet, give the update more time: `GSE_UPDATE_WAIT=300 ./start.sh`.

**Still no update, or your copy came from a ZIP?** Make a fresh copy and keep your data. Stop the editor first.

Is there a folder `~/Projects/astraxo-old` already? Give it another name first (for example `astraxo-old-2`).

```
mv ~/Projects/astraxo ~/Projects/astraxo-old
git clone https://github.com/jazzbuzz/astraxo-gta6-save-editor ~/Projects/astraxo
mv ~/Projects/astraxo-old/data ~/Projects/astraxo/data
cd ~/Projects/astraxo
./start.sh
```

If `git clone` fails, stop there. Put the folder back and try again later:

```
mv ~/Projects/astraxo-old ~/Projects/astraxo
```

Is your copy in another folder? A ZIP often unpacks to `astraxo-gta6-save-editor-main`. Then leave out the first line.
In the third line, take the `data` folder from your folder, for example:

```
mv ~/Downloads/astraxo-gta6-save-editor-main/data ~/Projects/astraxo/data
```

Delete the old folder only when the editor in the new copy shows your GarlicSaves key and your PS5.

---

## 9. Optional: build an app

```
cd ~/Projects/astraxo
./build_linux.sh
```

This makes the folder `build_out/dist/GTA6SaveEditor` and `GTA6SaveEditor-linux-<cpu>.tar.gz`, for the system and CPU
of your PC. Start it with `build_out/dist/GTA6SaveEditor/GTA6SaveEditor`. It has no window: its page is in the browser,
and it stops by itself 10 minutes after you close the page.

The built app keeps its own data in `~/GTA6SaveEditor`, not in the project folder. Sign in to GarlicSaves again in it
(step 5). It needs the port setting of step 4 too.

The build needs the program `objdump`. If it is missing: `sudo apt install binutils`.

An app you build yourself does not update itself: build it again after each update. Starting with `./start.sh`
(step 3) is simpler.

---

## Troubleshooting

| Problem | Fix |
|---|---|
| "permission denied" when you start it | Start it with `sh start.sh` |
| "Python ... is too old" or "Python 3.11 or newer was not found" | Install Python 3.11 or newer (step 1) |
| "Python could not make the environment" | Install `python3-venv` (step 1), then start again. With `python3.11` the package is `python3.11-venv` |
| "The install did not finish" | Check your internet connection and start again. If it keeps happening, run the `rm -rf` command that the message shows, then start again |
| "Do not start the editor with sudo" | Start it without `sudo`. If it ran with `sudo` before, run the `chown` command it shows first |
| "Update skipped" at every start | Usually files of the editor were changed on your PC: see step 8 |
| "The last update was cut off" or "The update stopped halfway", then "The update could not be finished here" | The message says what to do. Was the disk full, or a file of the editor open in another program? Fix that and start again. If it names files: `git checkout -- .` puts the editor's files back (changes you made to them are lost; your key and your saves stay). Then start again. Or make a fresh copy and keep your data: see step 8 |
| "git is at work in this folder" | An update was stopped a moment ago, or git is still running there. Wait a minute, then start again |
| "This copy of the editor does not update itself" | It came from a ZIP download. Make a copy with `git clone`: see step 8 |
| Page doesn't open | Open http://127.0.0.1:46606 in your browser yourself |
| "Linux is blocking the ports the PS5 needs" | Do step 4, then try again |
| PS5 not found | Same router, PS5 on and not in rest mode, firewall open (step 4), VPN off |
| Pairing runs out of time | The PS5 could not reach the PC. Open the firewall (step 4), then press **Start pairing** again |
| "No folder dialog could be opened" | Install `zenity`, or type the folder path into the box |
| GarlicSaves code expired | Click **Log in to GarlicSaves** again for a new code (codes last about 10 minutes) |

**"Address already in use":** another program uses port 46606. The first command shows which one. The second starts
the editor on another port.

```
ss -ltnp 'sport = :46606'
GSE_PORT=46700 ./start.sh
```

From then on, start it this way every time.

**Upload stuck on "Waiting for Data Transfer":** open the firewall (step 4). Restart the PS5, open Data Transfer again
and select the editor. Still stuck on Wi-Fi? Stop the editor (**Ctrl + C** in its terminal window), then start it this
way and try again:

```
GSE_ADVERTISE=1 ./start.sh
```

**"Offline" banner, but your internet works:** run the command below. `000` means no connection. Any other number
means GarlicSaves answers; if login, downloads and uploads work, ignore the banner.

```
curl -sS -m 10 -o /dev/null -w '%{http_code}\n' https://garlicsaves.com/
```

Help and news: the project's [Discord](https://discord.gg/vmpcVMerAN).

Use this only on your own story-mode saves, never online.
