<div align="center">

# Astra XO · GTA VI Save Editor

**Edit your GTA VI story-mode save on PS5. No jailbreak. Free and open source.**

[![Version](https://img.shields.io/badge/version-0.4.5-ff4f9a?style=flat-square)](#features)
[![Platform](https://img.shields.io/badge/platform-Windows%20%7C%20macOS-7b5cff?style=flat-square)](#requirements)
[![PS5](https://img.shields.io/badge/PS5-no%20jailbreak-2dd4bf?style=flat-square)](#how-it-works)
[![License](https://img.shields.io/badge/license-GPL--3.0-ffb347?style=flat-square)](LICENSE)
[![Discord](https://img.shields.io/badge/Discord-join-5865F2?style=flat-square&logo=discord&logoColor=white)](https://discord.gg/vmpcVMerAN)

[**Download**](https://astraxo-site.ah-mhanna1987.workers.dev) · [How to use](#how-to-use) · [Features](#features) · [FAQ](#faq) · [Discord](https://discord.gg/vmpcVMerAN)

<img src="docs/images/editor.png" alt="The Astra XO editor: Connect, Download, Edit save, Upload" width="900">

</div>

---

Pull your save off the PS5, change what you want, and send it back. Money, weapons, cars, clothing,
stats, map, collectibles, trophies, or pick a package and get all of it in one click. Your original
save is backed up every time, and one button puts it back.

Everything runs on your own computer. The editor talks to your PS5 over your home network through the
console's own **Data Transfer** feature, so nothing is installed on the PS5.

## Features

<img src="docs/images/packages.png" alt="Packages: four tiers and every feature as a switch" width="100%">

**Packages:** four ready-made tiers ($25M, $100M, $500M, $1B), or pick your own and save them as a preload.

| | |
|---|---|
| 💵 **Money** | Checking, Family Savings and cash. Lifts the BuckMe limits so the game keeps the new amount. |
| 🔫 **Weapons** | Every weapon with attachments and finishes, and max ammo for all types. |
| 🚗 **Cars** | Hyper and luxury cars straight into your garages, unique versions included. A Garage planner to sort and remove cars. |
| 👕 **Clothing** | Every clothing item for Lucia and Jason, and saved outfits. |
| 📈 **Stats** | Max skills, 240 health and full body armor, full Focus meter. |
| 🗺️ **World** | Full map revealed, all collectibles, all trophies and challenges. |
| ❤️ **Story** | Hot Together relationship, clean record (no deaths or arrests), scars and grime removed. |
| 🔁 **Save Swap** | Copy another save's whole game into your own slot. The region is converted for you. |

### New features (Trial)

New save edits get their own **New features** group and a **Trial** label until they are confirmed on a real PS5:

- **Advanced trackers removable:** mod shops and Pay 'n' Spray take cars with a red tracker, before Randy's mission.
- **Criminal profile: Professional:** set Lucia's and Jason's Criminal Profile in one click.

### Save Swap

<img src="docs/images/save-swap.png" alt="Save Swap: pick a save, see what it holds, copy it into your slot" width="100%">

See what a save holds (money, cars, weapons, clothing, progress) before you copy it.

## How to use

<img src="docs/images/connect.png" alt="Step 1: Connect your PS5" width="100%">

1. **Download** Astra XO from the [website](https://astraxo-site.ah-mhanna1987.workers.dev), unzip it and run it.
   Allow it through the firewall when Windows asks: the PS5 needs to reach your computer.
2. **Connect.** PC and PS5 on the same router. Press **Search** and pick your console.
3. **Pair once.** Press **Start pairing**, then on the PS5 open
   **Settings → System → System Software → Data Transfer** and select **GarlicTransfer Pairing**.
   The PS5 says it cannot transfer data. That is expected: the editor shows that pairing is done.
4. **Download** your save. Save in game first, then go back to the PS5 home screen.
5. **Edit.** Pick a package or switch features on one by one, then press **Prepare changes**.
6. **Upload.** Delete the GTA VI save on the PS5 first (the PS5 won't overwrite it; your original is
   already backed up on the PC), then send the edited save back and load it in game.

> [!TIP]
> Changed your mind? **Restore** on the Upload page puts your original save back.

## Requirements

- Windows 10 or 11, or macOS
- PS5 with GTA VI (PPSA01547 or PPSA38500), current firmware, no jailbreak
- PC and PS5 on the same router, and an internet connection
- A free GarlicSaves key (once per PC; the editor shows you how)

## How it works

PS5 saves are encrypted and the key stays on the console. The editor uses the PS5's built-in Data
Transfer to move the encrypted save to your PC, and the [GarlicSaves](https://garlicsaves.com) service
decrypts and re-encrypts it. A copy of the save is uploaded to that service for this step. The edits
themselves run on your PC, and the edited save is checked before it is written.

The transfer code in `vendor/poc` comes from [GarlicTransfer](https://github.com/earthonion/GarlicTransfer) by earthonion.

## FAQ

**Is it for online?** No. Single-player story mode only. Use it on your own saves.

**The game lowered my money.** The game caps money by the money boxes you own. The Money feature adds
the larger boxes, so the amount stays.

**Upload is stuck on "Waiting for Data Transfer".** Restart the PS5, open Data Transfer again and
select the editor in the list.

**Which languages?** English, 简体中文, 繁體中文, 日本語, 한국어, Español, Português (Brasil), Deutsch, Français, Русский.

More help on [Discord](https://discord.gg/vmpcVMerAN).

## Run from source

```
pip install -r requirements.txt
python engine/main.py --open
```

Windows package: `build.bat` (needs `pip install pyinstaller`). Mac: `start.command` to run, `./build_mac.sh` to build.

| Path | What |
|---|---|
| `engine/` | Local service, save editing, GarlicSaves client |
| `vendor/poc/` | GarlicTransfer v0.3.7 transfer code |
| `ui/` | The editor's page |
| `docs/API.md` | Local API reference |

The vehicle and weapon pictures in the released editor are used with permission, in the editor only.
They are not under the GPL and are not in this repository.

## Credits

Full list, terms and what is used where: [NOTICE.md](NOTICE.md).

- [GarlicTransfer](https://github.com/earthonion/GarlicTransfer) by earthonion (GPL-3.0): PS5 transfer code.
- [Neon Tide](https://github.com/NeonTideVI/neon-tide) by the Neon Tide contributors (GPL-3.0-or-later): vehicle, weapon and clothing data.
- [Save Garage](https://github.com/NotHGM/save-garage) by NotHGM (GPL-3.0): the tracker and criminal profile save fields.
- [OnlyMoisties/gta6-native-db](https://github.com/OnlyMoisties/gta6-native-db), [DurtyFree/gta-vi-data-dumps](https://github.com/DurtyFree/gta-vi-data-dumps), Malygos and the SaveRift contributors, [HTOS-web](https://github.com/Joshhooger/HTOS-web), and six.mics.dev.

## Community

News, updates and new features are posted first on **[Discord](https://discord.gg/vmpcVMerAN)**. Join to get
help, suggest features and hear when a new version is out.

## License, credit and rights

The source code here is under [GPL-3.0](LICENSE), because the editor is built on GPL-3.0 projects
(see Credits). That means:

- **Credit is required.** If you use, change or share any part of this code, keep the copyright and
  credit notices, and credit **Astra XO by JazzBuzz** with a link to this repository. This is an
  additional term under section 7(b) of the GPL-3.0.
- **Your changes stay open.** A program made from this code must also be shared under GPL-3.0, with
  its full source.
- **The Astra XO name and logo are not licensed.** Under section 7(e) of the GPL-3.0, this license
  gives no right to use the Astra XO name, logo or branding. A changed copy must not be called
  Astra XO or look like the official app.
- **Not in this repository, all rights reserved:** the Astra XO app and loader, its logo and artwork,
  the website and server, and the vehicle and weapon pictures (used with permission, in the official
  app only).

**Rockstar Games.** Grand Theft Auto, GTA VI, and all related names, characters and content are
trademarks and copyright of Rockstar Games and Take-Two Interactive. All rights reserved. This is an
unofficial fan tool. It is not made, approved or endorsed by Rockstar Games, Take-Two Interactive or
Sony Interactive Entertainment.

Editing saves carries risk. Keep your backup.
