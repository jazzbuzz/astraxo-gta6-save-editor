# NOTICE

**The editor's full source code (0.6.6) is in this repository, under the GPL-3.0 (see `LICENSE`).** GarlicTransfer, which the editor uses, is GPL-3.0 too; its source is in `vendor/`.

GTA VI Save Editor 0.6.6. This file names the work of others that the editor uses, the terms of each, and where the
credits show. It ships with every build, next to `LICENSE` and `README.md`.

Grand Theft Auto, its names and pictures belong to Rockstar Games and Take-Two Interactive. This editor is not made or
endorsed by them, nor by Sony.

## This editor

- Free software under the GNU General Public License, version 3 (GPL-3.0). The licence text is in `LICENSE`.
- Source code: https://github.com/jazzbuzz/astraxo-gta6-save-editor
- The pictures in `engine/neon/pictures/` and `engine/rims/`, the paintings `ui/dyln-lucia.webp` and
  `ui/dyln-jason.webp`, and the Astra XO logo and icon (`ui/astraxo-mark.png`, `assets/astraxo.ico`) are not under the
  GPL and are not part of that source code. They are in the repository so the editor looks like the app, and are
  used with permission, in this editor only (see "Pictures" below). Nobody may reuse them elsewhere without asking
  their owners.

## Additional terms (GPL-3.0 section 7)

For the parts of this editor written by Astra XO (JazzBuzz):

- 7(b): anyone who conveys this work or a work based on it must keep the author attribution "Astra XO by JazzBuzz",
  with a link to https://github.com/jazzbuzz/astraxo-gta6-save-editor, in its notices and in its About or credits screen.
- 7(e): no right is granted to use the Astra XO name, logo or branding. A modified version must not be called Astra XO
  or be presented as the official app.

## Credits at a glance

| Who | What the editor uses | Terms | Where the credit shows |
|---|---|---|---|
| GarlicTransfer by earthonion | PS5 transfer code (`vendor/poc`, v0.3.7) | GPL-3.0 | README, footer, About |
| Neon Tide 0.5.18 by the Neon Tide contributors | vehicle, weapon and clothing data (`engine/neon`), and the ideas listed below | GPL-3.0-or-later | `engine/neon/NOTICE.md`, README, footer, About |
| OnlyMoisties (gta6-native-db) | in-game names of vehicles and their makers, weapons, finishes, part of the clothing names | used with credit (see below) | `engine/neon/NOTICE.md`, README, About |
| DurtyFree (gta-vi-data-dumps) | vehicle classes and clothing cuts | no licence stated; the repository invites use for mods; used with credit | `engine/neon/NOTICE.md`, README, About |
| Malygos and the SaveRift contributors | vehicle builds (the vehicle generator and native vehicle catalog) | no terms stated; credited | `engine/neon/NOTICE.md`, README, About |
| HTOS-web (Joshhooger/HTOS-web) | shared-car builds from its community car library | no terms stated; credited | `engine/neon/NOTICE.md`, README, About |
| Save Garage by NotHGM (https://github.com/NotHGM/save-garage) | the list of 184 story clothes that "All clothing" leaves out (`STORY_GARMENTS` in `engine/money.py`, from its `engine/itemcatalog.py`), and the weapon-variant unlock state (`engine/neon_variants.py`) | GPL-3.0; credited | NOTICE.md |
| GTA Wiki | 219 vehicle pictures | permission given 2026-12-01; label "via GTA Wiki" | on every picture, `engine/neon/pictures/CREDITS.txt`, README, About |
| XenoKing | 69 vehicle pictures | permission given 2026-12-01, this editor only; label "via XenoKing" | on every picture, `engine/neon/pictures/CREDITS.txt`, README, About |
| GTABase.com | 34 weapon pictures | permission given 2026-12-01; label "(c) GTABase.com" | on every picture, `engine/neon/pictures/weapons/CREDITS.txt`, README, About |

## GarlicTransfer

The PS5 Data Transfer code in `vendor/poc` comes from GarlicTransfer v0.3.7 by earthonion
(https://github.com/earthonion/GarlicTransfer), GPL-3.0. `vendor/README.md` lists every change made to it. The save is
decrypted and encrypted again by the GarlicSaves service (https://garlicsaves.com); none of its code is in the editor.

## Neon Tide 0.5.18

Neon Tide (https://github.com/NeonTideVI/neon-tide) is a GTA VI save editor by the Neon Tide contributors, under the
GNU General Public License v3.0 or later, which fits this editor's GPL-3.0.

### Data

`engine/neon/` (`vehicles.json`, `weapons.json`, `garments.json`, `outfit_presets.json`) is generated from Neon Tide's
source by `tools/neon_extract.py` and stays under the GPL-3.0-or-later. `engine/neon/NOTICE.md` goes with it and names
every source and its terms. Every value there carries a source tag; a build may carry only values of the sources listed
under "Names, classes and builds" (and Neon Tide's own words, the game's own ids, and facts read from game-written
saves). `tools/compare_build.py` fails a build that holds any other, so no SixStarMods text ever ships.

### Ideas, written again in our own code

No code was copied. The Python of `engine/neon_*.py` and the page code are written new, from what Neon Tide's source
(`neon-save-editor/src`) shows about the save format. Each idea below is also named, with its Neon Tide function, in a
comment where our code uses it.

Vehicles for the phone list (`engine/neon_vehicles.py`):

| Neon Tide file | Function or constant | Idea taken |
|---|---|---|
| `save.rs` | `Save::with_edits` ("New vehicles") | a record plus a row per vehicle; the one-of-each checks; unique plates; the footer copied from the last parked record (2 when none); the borrowed item and "Flying" names of aircraft; for a model with `MOD_ROWS` (the Tempesta) the record number from its key (the two halves xor'ed, never 0; ours is also unused by the save's other records) and a serial of its own; OriginalPresets 0 for a police version |
| `save.rs` | `added_rows`, `add_main_row` | the Tempesta's 27 tuning rows under its new row: one main-list row each, quantity 1, the new row's guid added to ParentGuids, each row registered right after the vehicle |
| `save.rs` | `Look::Police`, `Look::PoliceParts`, `Save::looks`, `police_spec`, `police_row_item`, `POLICE_ITEM_SEEN`, `POLICE_LOOK_ONLY` | the two police versions offered: the game's own police build (the police spec in the record; the row names the civilian car's item unless the police item is known to work) for the '19 Buffalo, and the police look (the patrol parts on the normal spec, item and configuration) for the Tempesta, its only police form |
| `builds.rs` | `POLICE`, `POLICE_MARKINGS`, `police_marked`, `ROOF_BAR` | the parts of the patrol cars the game built, their markings (paint job, roof light bar), and the markings each was read with |
| `save.rs` | `build_record` | the record layout: header, sections 1, 5 and 7, end mark |
| `save.rs` | `VEHICLE_COLUMNS` | the 19 columns and the new row's values (Neon Tide credits them to Malygos and SaveRift) |
| `save.rs` | `parse_pool` | the table guards; the parent of the car out of a garage (narrowed here); the default radio |
| `save.rs` | `inventory_meta` | the list-1 registry count equals the main rows |
| `save.rs` | `parse_vehicles` | the record walk, the plate, "parked" |
| `save.rs` | `OMITTED_PART` | part 0xbcd8a25f is left out |
| `save.rs` | `VEHICLE_LIMIT` | at most 40 cars |
| `save.rs` | `Save::owns_model`, `Save::pending` | the owned test, with pending rows and item spellings |
| `save.rs` | `vehicle_name` | service-spec and variant names |
| `save.rs` | `clean_plate`, `plate_bytes` | the plate format |
| `save.rs` | `phone_names` | the "Flying" words (our counting rule: the first word not in use) |
| `builds.rs` | `NICK_FLYING`, `NICK_WORDS`, `BUILDS`, `MOD_ROWS`, `Build.sure/air/donor` | aircraft names and spares; the trial data; the Tempesta's 27 tuning rows |
| `ui.rs` | `catalog` | the trial badges (aircraft, shared, not tried; the police versions and the Tempesta are trials too) |

Weapons, parts and finishes (`engine/neon_weapons.py`):

| Neon Tide file | Function or constant | Idea taken |
|---|---|---|
| `save.rs` | `Save::with_edits` ("Weapons copied ...", "Named finishes", "Ammunition"), `add_main_row` | the new weapon row, its kit under the gun row and the parts under the kit; a finish as one more kit row with no parts, and the wear switch; the sorted OwnedWeaponsHistory insert; ammo never written as 0 |
| `save.rs` | `catalog_kit` | a picked part takes the place of the stock part of its slot (we refuse a part the catalog does not list) |
| `save.rs` | `parse_arsenal`, `inventory_meta`, `Save::can_finish`, `Save::can_add_weapon` | the layout guards |
| `weapons.rs` | `kind`, `MODS`, `SLOTS`, `kit_name`, `finishes` | weapon kinds and ammo, part slots and names, finish names and owners (corrected by game-written saves) |

Saved outfits and clothes (`engine/neon_outfits.py`):

| Neon Tide file | Function or constant | Idea taken |
|---|---|---|
| `closet.rs` | `parse_closet`, `parse_outfits`, `kits_text` | the closet layout test; outfits read by `$key`; the IncludedKits text |
| `closet.rs` | `Save::wardrobe_edits`, `OUTFIT_MAX`, `STATE_DEFAULT` | the garment row values; an outfit's kits replaced; ActiveOutfitSlot and PreferredActiveOutfitSlot written; at most 60 pieces |
| `wardrobe_ui.rs` | `empty_outfit`, "Wear this outfit" | a saved outfit goes into an empty slot and can be worn (which slots, and in which order, is our own rule, taken from game-written saves) |
| `wardrobe_ui.rs` | `preset_named`, `outfit_summary` | outfit names and summaries |

The catalog and the page (`engine/neon_catalog.py`, `ui/`):

| Neon Tide file | Function or constant | Idea taken |
|---|---|---|
| `ui.rs` | `CATALOG_GROUPS`, `catalog` | vehicle groups made of classes as chips; search over name, id and class; sorted by name without leading non-letters; owned and trial badges; the room text |
| `ui.rs` | `weapon_catalog` | a weapon whose stock kit was never seen in a game-written save is a trial |
| `ui.rs` | `weapon_picture`, `WeaponPicture` | a picture carries its source as a label (we show it on every picture, thumbnails too) |
| `wardrobe_ui.rs` | `group_of`, `group_rank`, `grouped`, `outfit_presets` | clothing groups in slot order; outfit search |
| `assets.rs` | `find` | a picture is looked up by name in one fixed folder, never by a path the caller builds |

### Not taken from Neon Tide

- Its code (all of ours is written new), its logo, portraits and artwork, and its ammunition and healing icons.
- Its derived record keys, Tempesta serials and "NT" plates: our keys and the Tempesta's serial are random (the serial
  is also unused in the save and by any build), and an added car's plate is "AXO" plus 5 characters, unique in the save.
- Its per-column sign test (we use a fixed encoding table) and its 4,095 item cap (this editor limits what new things
  add at 5,832 items).
- Its plain first-empty-slot rule for outfits: this editor never fills a label slot, the main outfit, or a slot the
  game itself puts the character's outfit in.
- Of its data, this editor does not offer the 6 body-set outfits (they copy another player's tattoos and hair), the 2
  paid-edition finishes, the special vehicle versions, or its other police looks (conversions, other markings): only
  the two police versions above, in the markings their patrol car was read with.
- Its "Share game data" upload. This editor fetches nothing at run time.

## Names, classes and builds

- **OnlyMoisties/gta6-native-db** (https://github.com/OnlyMoisties/gta6-native-db): the in-game names of vehicles and
  their makers, weapons and weapon finishes, and part of the clothing names and types, via Neon Tide. Neon Tide states
  that it uses them with OnlyMoisties' permission. The owner of this editor decided on 2026-12-01 to ship these names in
  this editor with this credit.
- **DurtyFree/gta-vi-data-dumps** (https://github.com/DurtyFree/gta-vi-data-dumps): the vehicle classes behind the
  group chips, and the clothing cuts, via Neon Tide. The repository states no licence; it invites the use of its data
  for mods. Used with this credit.
- **Malygos and the SaveRift contributors**: the vehicle builds (part lists and settings) of their vehicle generator and
  native vehicle catalog, via Neon Tide. No terms are stated; credited here.
- **HTOS-web** (https://github.com/Joshhooger/HTOS-web): cars players shared in its community car library, via Neon
  Tide. Such a car may arrive with that player's paint and parts, so it carries a Trial badge. No terms are stated;
  credited here.
- Facts read from saves the game wrote: Neon Tide's outfit presets and "seen" flags, and this editor's
  `engine/gun_kits.json`, read from game-written saves on the owner's PC. It holds game data only, no account data.
- **SixStarMods**: nothing of theirs ships, neither their vehicle texts nor their pictures (no licence, no permission).

## Pictures

Not under the GPL, nor under a Creative Commons licence. Each picture is used with its owner's permission, in this
editor only, and every one of them is shown with its label: thumbnails, large views and the Garage copies alike.

- **GTA Wiki** (https://gta.wiki): 219 GTA VI vehicle pictures, label "via GTA Wiki". Permission given to the owner of
  this editor on 2026-12-01, on the condition that the GTA Wiki is credited. A click on the label opens the picture's
  file page on the wiki (the link back its file pages ask for); `engine/neon/pictures/CREDITS.txt` lists every page.
- **XenoKing** (https://www.xenoverse2saveeditor.fun): 69 vehicle pictures from the vehicle list of the XenoKing save
  editor site, label "via XenoKing". Permission given to the owner of this editor on 2026-12-01, for this editor only, on
  the condition that XenoKing is credited. A click on the label opens the site's front page.
- **GTABase.com** (https://www.gtabase.com/gta-6/weapons/): 34 weapon pictures, label "(c) GTABase.com", All Rights
  Reserved. Permission given to the owner of this editor on 2026-12-01, on the condition that the pictures are
  credited. A click on the label opens the weapon's page on GTABase.com; `engine/neon/pictures/weapons/CREDITS.txt`
  lists every page.
- **six.mics.dev** (GTA VI Explorer by Mic Scripts, https://six.mics.dev): the Car Studio pictures in `engine/rims/`
  (cars, rims, and each car with a tuning part), label "via six.mics.dev (Mic Scripts)". Used with their permission.
- **six.mics.dev** also: the clothes pictures in `engine/rims/clothes/` and the clothing codes in
  `engine/neon/clothes_ids.json`. Used with their permission.
- **dyln** (@houseofdyln, houseofdyln.com): the Lucia and Jason paintings in the Character bar (`ui/dyln-lucia.webp`,
  `ui/dyln-jason.webp`), used and animated with the artist's permission. Credit in About & credits.
- The GTA Wiki, XenoKing and GTABase.com pictures show Grand Theft Auto VI, (c) Rockstar Games. They were resized to
  at most 360 pixels wide and stored as WebP; nothing else was changed.
- Not shipped: the SixStarMods thumbnails of bison4 and bombora (no permission), and XenoKing's picture of polmav (it
  mostly shows a boat; polmav shows a GTA Wiki picture instead). pulsebike has no picture.
- How the credit is kept: the engine serves no picture without its credit entry; the page has one function that draws a
  picture, and it always draws the label; a label click opens the source page through the engine, so the page itself
  holds no web address; the build fails when a picture lacks its label, its credit row or its review pin
  (`tools/compare_build.py`, "neon data").

## Where the credits show

- On every picture: its label, as a button that opens the source page in the user's own browser.
- Tools > About & credits in the editor, in all 10 languages.
- The footer: "Based on GarlicTransfer and Neon Tide (GPL-3.0)".
- `README.md` (Credits), this file, `engine/neon/NOTICE.md` and the two `CREDITS.txt` files next to the pictures.

## Privacy

Nothing is fetched at run time: the data and pictures ship inside the editor. A credit page opens only when the user
clicks a label, in the user's own browser.

Unique cars (the game's one-off preset versions: names, preset ids, paint jobs): via six.mics.dev (GTA VI Explorer by Mic Scripts, https://six.mics.dev/vehicle-mods), used with their permission (2026-12-02). Their data is read from the GTA VI files; GTA VI and its names belong to Rockstar Games.
