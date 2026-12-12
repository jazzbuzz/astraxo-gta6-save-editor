# NOTICE

GTA VI Save Editor. This file names the work of others that the editor uses, the terms of each, and where the
credits show. It ships with every build, next to `LICENSE`, `NOTICE-SaveGarage` and `README.md`.

Grand Theft Auto, its names and pictures belong to Rockstar Games and Take-Two Interactive. This editor is not made or
endorsed by them, nor by Sony.

## This editor

- Free software under the GNU General Public License, version 3 (GPL-3.0). The licence text is in `LICENSE`.
- Source code: https://github.com/jazzbuzz/astraxo-gta6-save-editor
- The pictures in `engine/neon/pictures/` are not under the GPL and are not part of that source code. They are used
  with permission, in this editor only (see "Pictures" below). Nobody may reuse them elsewhere without asking their
  owners.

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
| Malygos and the SaveRift contributors | vehicle builds (the vehicle generator and native vehicle catalog) | no terms stated where we read them; Save Garage's `engine/garagestock.py` gives the native vehicle catalog as Copyright 2026 SaveRift contributors, Apache License 2.0 (text: `engine/neon/LICENSE-Apache-2.0.txt`); credited | `engine/neon/NOTICE.md`, README, About |
| HTOS-web (Joshhooger/HTOS-web) | shared-car builds from its community car library | no terms stated; credited | `engine/neon/NOTICE.md`, README, About |
| Save Garage by NotHGM (https://github.com/NotHGM/save-garage) | the list of 191 story clothes (238 ids with its 47 story weapon kits; Save Garage 1.52.0 since 2026-12-10, 1.50.0 before) and the 26 luxury watches that "All clothing" leaves out (`STORY_GARMENTS` and `LUXURY_WATCHES` in `engine/money.py`, from its `engine/itemcatalog.py`), the 15 wreck keys and the 8 gang hideout watch keys that "All collectibles" leaves to the game (`COLL_SHELLS` and `COLL_HIDEOUT_WATCHES` in `engine/money.py`, from its `engine/collectibles2.py`, 1.55.0), the game's own clothing names shown in the Clothing list (`engine/garment_names.json`, from its `engine/garmentnames.py`, display only), the rule that added cars carry no tracker (`TRACKER_PARTS` / `TRACKER_ROWS` in `engine/neon_vehicles.py`, from its `engine/garage.py`), the weapon-variant unlock state (`engine/neon_variants.py`), and the story clothing sets with the mission that gives each one, used by Save Doctor (`STORY_SETS` in `engine/save_doctor.py`, from its `tools/gen_storyitems.py`); in 0.6.5 (its 1.51.0, commit 040960b2): the clothes a PS5 keeps and the ones it drops (`engine/neon/wardrobe_ps5.json`, from its `engine/itemcatalog.py` and `engine/garmentdrops.py`), the police and emergency configurations (`engine/neon/police_variants.json`, from its `engine/garagepolicevariants.py` and `engine/garagedata.py`), the named saved outfits and the rules of the game's Saved Outfits list (`engine/neon/named_outfits.json`, from its `engine/outfitdata.py`; the 10 limit, the hidden 6th slot and leftovers from its `engine/outfits.py` notes) and the license plate layout (from its `engine/garage.py`). Facts only, read by our own tools (`tools/sg_*_extract.py`, its files never run); our code is our own | GPL-3.0 with the additional terms in `NOTICE-SaveGarage` | NOTICE.md, `NOTICE-SaveGarage`, README, About, the top of each file that uses it (no Save Garage line in the front page footer: the owner, 2026-12-10) |
| Save Garage 1.57.0 by NotHGM (https://github.com/NotHGM/save-garage), its saved outfits (2026-12-11) | the looks of the story with the mission and chapter of each, the modded looks, the costume looks, the names of their pieces and which pieces are masks (`engine/neon/story_looks.json`, from its `engine/outfitdata.py`, `engine/moddedlooks.py`, `engine/garmentnames.py`, `engine/gamewardrobeitems.py`, `engine/itemcatalog.py`, `engine/garmentdata.py`, `engine/garmentfamilies.py` and `engine/tryonpieces.py`; read by `tools/sg_looks_extract.py`, its files never run), and the rule that an outfit is saved without body armour its character does not own (`ARMOUR` in `engine/neon_outfits.py`, from its `engine/outfits.py`). Facts only; the names of the modded and costume looks and all page texts are our own | GPL-3.0 with the additional terms in `NOTICE-SaveGarage` | NOTICE.md, `engine/neon/NOTICE.md`, About & credits |
| Save Garage 1.57.0 by NotHGM (https://github.com/NotHGM/save-garage, commit 0962b68de5fd36df0a4a9c74e8023f5398702651), its save-editing modules (1.52.0 before 0.8.9, 1.56.0 before 2026-12-11) | the Completion tab (Trial, 0.8.9; `engine/completion.py` calls his modules, the page follows his Completion tab in our own style) and the Outfit editor (Trial, 0.7.6): `engine/sgx`, 128 Save Garage modules copied unchanged (only their imports of each other made relative, by `tools/vendor_savegarage.py`; commit in `engine/sgx/SOURCE.txt`) | GPL-3.0 with the additional terms in `NOTICE-SaveGarage` | each file's first lines, `engine/sgx/SOURCE.txt`, the GitHub README, About & credits (no Save Garage line in the front page footer: the owner, 2026-12-10) |
| Save Garage 1.55.0 by NotHGM (https://github.com/NotHGM/save-garage), its standout vehicles (0.8.4) | the standout cars on the phone list (Trial): their model, spec, item and preset hashes, part lists and names (`engine/neon/standouts.json`, from its `engine/standoutdata.py`, recipes put together and tested on his PS5 by DKSus17, pull request #92; that file names the source of each recipe: the XenoKing car library v1.11.0 (27), SaveRift's native vehicle catalog (14), Save Garage's standout research collection (11) and a story-mode donor contributed by drip.zk (1); read by `tools/sg_standout_extract.py`, its files never run), and DKSus17's own photos of them on his PS5 (`engine/standouts/*.webp`, from its `ui/art/standouts`, unchanged; credit in `engine/standouts/CREDITS.txt`) | data: GPL-3.0 with the additional terms in `NOTICE-SaveGarage` (the 14 part lists from SaveRift's catalog: Apache License 2.0, as Save Garage's `engine/garagestock.py` gives that catalog; text: `engine/neon/LICENSE-Apache-2.0.txt`); photos: not GPL, (c) Rockstar Games game content, shown only with the label "DKSus17 via Save Garage" | NOTICE.md, `engine/standouts/CREDITS.txt`, About |
| Save Garage 1.56.0 by NotHGM (https://github.com/NotHGM/save-garage), its "Clothing & style" and "Saved outfits" pages (2026-12-10) | the page layout and styles, ported and changed (`ui/app.js` and `ui/catalog.css`, at the comments "from Save Garage by NotHGM, GPL-3.0, modified"); the garment families, colour names, colour values and outfit piece names (`engine/neon/garment_families.json`, made by `tools/sg_families_extract.py`, its files never run) | GPL-3.0 with the additional terms in `NOTICE-SaveGarage` | README, About & credits (no line on the pages: the owner, 2026-12-10) |
| Save Garage 1.57.0 by NotHGM (https://github.com/NotHGM/save-garage), its Garage tab (2026-12-11) | the way through our Garage page (pick a garage, pick a car or a free spot, change it, prepare) follows it; the code, the looks and the words are our own (`ui/garage-page.js`, `ui/garage-page.css`, `ui/garage-page.locales.js`) | GPL-3.0 | NOTICE |
| Save Garage pictures on savegarage.dev, by NotHGM | not shipped and not under the GPL: small clothes pictures that `engine/sgpics.py` asks for one at a time, only for clothes on the screen, and keeps on the user's own PC. Off in the users' builds (`SWITCH` in that file) | no terms for use by others stated; (c) NotHGM, the clothes (c) Rockstar Games | About & credits, README |
| Onest and Archivo (the fonts of the Weapons, Clothing and Outfits pages, `ui/fonts`) | `onest-text.woff2`, `archivo-display.woff2`, `archivo-display-italic.woff2`, the small versions Save Garage ships, unchanged | SIL Open Font License 1.1 (`ui/fonts/Onest-OFL.txt`, `ui/fonts/Archivo-OFL.txt`) | this file |
| Save Garage 1.56.0 by NotHGM (https://github.com/NotHGM/save-garage, tag v1.56.0, commit 1ce831edcaaba47e45a57733a44b97c83ffeb064), its 3D viewer (2026-12-10) | the Outfit studio's 3D stage (Trial): its viewer `ui/sg3d/viewer3d.js` (from its `ui/viewer3d.js`, copied unchanged; sha256 in `ui/sg3d/SOURCE.txt` too), on which our own `ui/stage3d.js` puts a look together the way its `ui/app.js` does (body, garments bound to the body's bones by name, the game's layer masks). Files: `ui/sg3d/viewer3d.js` sha256 f654a864c4e0d84e9a56f378efb90f2800a31beff6fd4be6762dcaaa0f760c28. The 3D models it shows are Save Garage's, exported from the game files and hosted by it at https://savegarage.dev/assets3d/; they are not in this source or in any build, and are downloaded (through `engine/stage3d.py`, read only) only after the user turns on the 3D switch, which says so | GPL-3.0 with the additional terms in `NOTICE-SaveGarage` | NOTICE.md, `ui/sg3d/SOURCE.txt`, the 3D switch's text, About & credits (no label on the stage itself since the owner's rule of 2026-12-03; `credit: true` can show one) |
| Save Garage 1.56.0 by NotHGM (https://github.com/NotHGM/save-garage, tag v1.56.0, commit 1ce831edcaaba47e45a57733a44b97c83ffeb064), its share codes (0.8.9) | share codes (Trial): its SG1 outfit codes (`engine/sgx/outfitshare.py`; since 2026-12-11 its 1.57.0 module, commit 0962b68de5fd36df0a4a9c74e8023f5398702651, only its import made relative, whose `encode_sg1` writes the SG1 codes we hand out) and SGV1 vehicle codes: `engine/sgx/vehicleshare_data.py` (its frozen code tables, copied unchanged; 1.57.0's since 2026-12-11, the same tables) and `engine/vehiclecode.py`, a MODIFIED version of its 1.56.0 `engine/vehicleshare.py` (the code part only; what was changed is listed at the top of the file). Since 2026-12-11 also the short SG2 and SGV2 codes of its version 1.57.0 (commit 0962b68de5fd36df0a4a9c74e8023f5398702651): `engine/sgx/sharecode2.py` and `engine/sgx/sharecode2_data.py` (its modules, only their imports made relative), the SGV2 part at the end of `engine/vehiclecode.py` (MODIFIED, from its 1.57.0 `engine/vehicleshare.py`) and there the part words of the one build 1.57.0 added (its "2-Stroke Sanchez", "Save & hash provided by undercoverboss/135" as its `engine/standoutdata.py` says). `engine/sharecodes.py` and the routes are our own. The two ready cars and the outfit "Blue Fur Mascot" are not ours: they are shared codes that were sent to the owner, each with a picture (2026-12-10), and who made the codes and took the pictures is not known (the cars: `engine/rims/shared_builds.json` with `engine/rims/shared/*.webp`; the outfit: `engine/rims/outfits.json` with `engine/rims/outfits/jason_blue_fur_mascot.webp`) | our code, and Save Garage's code and tables: GPL-3.0 with the additional terms in `NOTICE-SaveGarage`; the three shared codes and their pictures: made by others (maker not known), not ours to license, not GPL; the pictures show game content (c) Rockstar Games | each file's first lines, `engine/sgx/SOURCE.txt`, NOTICE.md, About |
| three.js 0.170.0 (three.js authors, https://threejs.org) and meshoptimizer's reference decoder (Arseny Kapoulkine, Jasper St. Pierre, https://github.com/zeux/meshoptimizer), as Save Garage 1.56.0 bundles them (its `ui/vendor`, tag v1.56.0) | drawing the 3D stage, reading the models' meshopt compression (plain JavaScript, no WebAssembly). Copied unchanged into `ui/vendor`: `ui/vendor/three/build/three.module.min.js` sha256 08fd7545d13d2c7fb65ab691530a802dafefd638596501854f267d0fb13c39e7; `ui/vendor/three/LICENSE` sha256 4c40a1ef62450b857c3b2aaf294936304cd552d965fbcd9d32d4c5bcf4ba4454; `ui/vendor/three/examples/jsm/controls/OrbitControls.js` sha256 80efaadea4f8a636a65fb0bd08bfef62f3d93a0bb94e2e7500f23176c5c07f4e; `ui/vendor/three/examples/jsm/environments/RoomEnvironment.js` sha256 85869bdd22f7cf0b22e68dcefe6cb710480af0f5c901a76f7a7764fd07fc8014; `ui/vendor/three/examples/jsm/loaders/GLTFLoader.js` sha256 45139faddd5aaf48ed2d62203d976e5cbd703db1a592de40527f9f6cf58abd44; `ui/vendor/three/examples/jsm/utils/BufferGeometryUtils.js` sha256 c25b7930e570e9ec56173cd3b866ec8d2e10016630db3937efb439daf1cedbf6; `ui/vendor/three/examples/jsm/lines/LineMaterial.js` sha256 4a58808a6e3a48f2a98eb2a410022ae648f801eaae89d457fcd662b077a7cf27; `ui/vendor/three/examples/jsm/lines/LineSegments2.js` sha256 9dcce823f86d7f00c4faa8c80ea3833fa86bf4957f394a1f64f3b126f6eea661; `ui/vendor/three/examples/jsm/lines/LineSegmentsGeometry.js` sha256 213a12e0e1ea878495d4998817cb83b1945441f19194267dba108c3a9e8f31ac; `ui/vendor/meshoptimizer/meshopt_decoder_reference.js` sha256 207f64595be3d5d0c0d728a981673c3fee8b4d9e671341831d556485d96de8dc; `ui/vendor/meshoptimizer/LICENSE.md` sha256 f03037ca7bad1e3eb7f4a63fa6084a8baabd5ba30d3c239a9a7f35705d873e26 | MIT (`ui/vendor/three/LICENSE`, `ui/vendor/meshoptimizer/LICENSE.md`) | NOTICE.md, `ui/sg3d/SOURCE.txt` |
| Save Garage 1.56.0 by NotHGM (https://github.com/NotHGM/save-garage), its car data (0.8.9) | the Car Studio's mod slots, the parts each model takes and their names, which models get no plate (`engine/neon/car_parts.json`, from its `engine/garagemods.py`), the real part lists of the game's one-off cars and the stock parts of models we had none of (`engine/neon/car_looks.json`, from its `engine/garagevariants.py`, `engine/garagestock.py` and `engine/standoutdata.py`; 54 of the one-off part lists are the recipes of `standoutdata.py`, put together and tested on his PS5 by DKSus17, pull request #92; that file names the source of each recipe: the XenoKing car library v1.11.0 (28), SaveRift's native vehicle catalog (14), Save Garage's standout research collection (11) and a story-mode donor contributed by drip.zk (1); the stock lists of 3 models (caddy, caddy2, volatus) are rows that `garagestock.py` gives as taken from the same SaveRift catalog. Those 17 rows of SaveRift origin (3 stock lists, 14 one-off part lists): Copyright 2026 SaveRift contributors, Apache License 2.0, as `garagestock.py` gives the catalog: `engine/neon/LICENSE-Apache-2.0.txt`), and how the game writes a bought part's row (its `engine/garage.py` notes). Facts only, read as text by our own tool (`tools/car_parts_extract.py`, its files never run); which part is proven on which model was counted in the owner's own saves (no private data in the file). The plate types come from DurtyFree's data dump | GPL-3.0 with the additional terms in `NOTICE-SaveGarage`; the 17 rows of SaveRift origin Apache License 2.0 | NOTICE.md, `engine/neon/NOTICE.md`, About |
| Save Garage 1.57.0 by NotHGM (https://github.com/NotHGM/save-garage), its car parts (2026-12-11) | added to `engine/neon/car_parts.json`: the Car Studio's steering wheels, shifters, roll cages, plaques, side steps and tyre lettering, the canards, inductions and hood catches that were missing, the plate designs no shop sells, the game's names of parts and rims (from its `engine/garagemods.py` and `engine/garageplatedesigns.py`). The plate designs no shop sells have no name in the game: their names ("Gas Saver", "U.S. Air Force") are Save Garage's own words. The rest is facts only. All of it read as text by our own tool (`tools/car_parts_add157.py`, its files never run); on which more models the shop sells its shared parts was read from the owner's own saves (model ids only) | GPL-3.0 with the additional terms in `NOTICE-SaveGarage` | NOTICE.md, `engine/neon/NOTICE.md`, About |
| Save Garage by NotHGM (https://github.com/NotHGM/save-garage), its Money page (2026-12-11) | money that shops can spend (Trial): where the game keeps BuckMe's money, which boxes it spends from and how pending payments and the cash under the bed are stored (`engine/sgx/money.py`, its 1.56.0 module, unchanged; 1.57.0's since 2026-12-11, commit 0962b68de5fd36df0a4a9c74e8023f5398702651, the same code; `engine/bank.py` calls it), and what its Money page shows (`ui/money-page.js`, in our own style) | GPL-3.0 with the additional terms in `NOTICE-SaveGarage` | `engine/bank.py`, `ui/money-page.js`, About |
| Save Garage 1.56.0 by NotHGM (https://github.com/NotHGM/save-garage), its Trophies tab (its modules: 1.57.0's since 2026-12-11, commit 0962b68de5fd36df0a4a9c74e8023f5398702651) | the trophy list by name (Trial, 2026-12-10): the 55 trophies with their grades, what to do and which save progress is behind them (`engine/sgx/trophydata.py`, copied unchanged), the Save Garage modules that write that progress (`engine/sgx`, unchanged), its page's choices for each trophy and the idea and layout of its tab (adapted in `ui/app.js`, `ui/catalog.css` and the demo list in `ui/mock.js`, marked there). `engine/trophies.py` (Astra XO) reads and checks; Stick Fiddler's writer and the names of the save's 54 trophy marks are ours | GPL-3.0 with the additional terms in `NOTICE-SaveGarage` | `engine/trophies.py`, `ui/catalog.css`, About |
| Save Garage 1.57.0 by NotHGM (https://github.com/NotHGM/save-garage, commit 0962b68de5fd36df0a4a9c74e8023f5398702651), its car parts codes and share files (2026-12-11) | car parts codes (Trial): the SGP1, SGP2 and SGP3 codes of its Car Editor Studio. `engine/sgx/sharecode2.py` and `engine/sgx/sharecode2_data.py` (its 1.57.0 modules with the code tables, only their imports made relative); `engine/partscode.py`, the code format and the rules for which part goes on which car, written in Python after its `ui/sharecode2.js` and `ui/app.js`. The Car Editor Studio, and with it the idea of car presets to share, is by expcodes (https://github.com/expcodes/save-garage). Files with several outfits or cars (Trial; `.sgoutfit.json`, `.sgvehicle.json`): `engine/sharefiles.py` reads them with its own readers in `engine/sgx`. The cards (`ui/share-parts.js`) and the routes are our own, and parts go into a save only through our own Car Studio | GPL-3.0 with the additional terms in `NOTICE-SaveGarage` | each file's first lines, `engine/sgx/SOURCE.txt`, NOTICE.md, About |
| Whiteshark (https://github.com/whiteshark-1975), community contributor | the Exploration pack (Trial, 2026-12-10): `engine/contrib`, six modules he wrote on Save Garage's helpers (`standout_discovery`, `stunt_completion`, `waink_scans`, `activities_complete`, `fishing_log`, `explore_unlock`) and his table of 280 unique vehicles (`standout_table.py`); Astra XO's changes are listed in each file's first lines and marked "Astra XO" in the code. Also his report, with the 44 ids, that the Mud Club merch stall clothes stop the mission Thrillbillies (now left out of "All clothing") | GPL-3.0 | each file's first lines, `engine/contrib/__init__.py`, About |
| Sidesave / GTA 6 Unlocks by JTA2K (https://github.com/Gabaniasty/sidesave) | showed us which Save Garage parts to use (no code of its own is copied) | GPL-3.0 | About |
| GTA Wiki | 219 vehicle pictures | permission given 2026-12-01; label "via GTA Wiki" | on every picture, `engine/neon/pictures/CREDITS.txt`, README, About |
| XenoKing | 69 vehicle pictures | permission given 2026-12-01, this editor only; label "via XenoKing" | on every picture, `engine/neon/pictures/CREDITS.txt`, README, About |
| GTABase.com | 73 weapon pictures (33 via Neon Tide, 37 from GTABase.com's own pages, 2026-12-05; the 3 arcade guns reuse their normal gun's); GTA Wiki: 3 more (flare gun, metal detector, Coil Shocker), label "via GTA Wiki"; six.mics.dev (Mic Scripts): 33 more (tools, knives, sports items, Homing Launcher...), label "via six.mics.dev" | permission given 2026-12-01; label "(c) GTABase.com" | on every picture, `engine/neon/pictures/weapons/CREDITS.txt`, README, About |

## Save Garage

Based on Save Garage by NotHGM (https://github.com/NotHGM/save-garage)

Save Garage, Copyright (C) 2026 NotHGM, https://github.com/NotHGM/save-garage, is under the GNU General Public License
version 3 with additional terms (section 7). Its NOTICE file is kept unchanged in `NOTICE-SaveGarage` and ships with
every build. The material this editor took from it is listed in the table above; each source file that holds it starts
with a "Copyright (C) 2026 NotHGM (Save Garage, GPL-3.0)" line and a note of what was taken and that Astra XO modified it
(2026-11 to 2026-12). The data files `engine/garment_names.json`, `engine/neon/wardrobe_ps5.json`,
`engine/neon/police_variants.json`, `engine/neon/named_outfits.json`, `engine/neon/story_looks.json`,
`engine/neon/garment_families.json` and
`engine/neon/garments_extra.json` hold Save
Garage material too, under the same copyright and terms.

**This editor is a modified version that uses Save Garage material. It is not the official Save Garage, and NotHGM does
not make, check or support it.** It has its own name and logo, and it never uses the names "Save Garage" or "NotHGM" to
ask for money. Official Save Garage releases: https://github.com/NotHGM/save-garage/releases. If you like the original,
you can support it at https://savegarage.dev/support.

## Exploration pack (community contribution)

The six features of the Exploration pack (Unique cars discovered, All stunts completed, WAiNK scans + map, Races, ranges
& drones completed, Fishing log filled, Explore everything) were written by Whiteshark
(https://github.com/whiteshark-1975) in his fork of this editor, under the GPL-3.0, and are kept in `engine/contrib`.
They call Save Garage's modules in `engine/sgx` (by NotHGM, see above), so Save Garage's terms apply to what they use.
Astra XO moved them out of `engine/sgx` (that folder is Save Garage, copied unchanged), put the vehicle table inside
the app, and changed these things, each marked "Astra XO" in the code: the Standout page counters follow the vehicle
list; the stunt record fill settles in one run; the WAiNK scan gate is never bypassed; "Explore everything" skips WAiNK
while the gate is closed and writes the 100% figure. `engine/explore_trials.py` (Astra XO) offers them in the editor and
checks every result before it is written. Whiteshark does not make, check or support this editor's builds.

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

Shooting-range gold medals (`engine/neon_medals.py`, `engine/range_medals.json`, Trial, 2026-12-05): the idea comes from Neon Tide 0.6.25's "Set all medals" (released as a program only). No Neon Tide code or data is used: the list of stats is what that feature changed in the owner's own save, and the values come from a game-written 100% save (`tools/build_range_medals.py`).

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
  native vehicle catalog, via Neon Tide and via Save Garage (the rows its files mark as SaveRift's: 14 standout part
  lists in `standouts.json` since 0.8.4; the stock part lists of 3 models and 14 one-off part lists in
  `car_looks.json`, 2026-12). No terms are
  stated where we read them; Save Garage's `engine/garagestock.py` gives the native vehicle catalog as Apache License 2.0
  (text: `engine/neon/LICENSE-Apache-2.0.txt`). Credited here.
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
  the condition that XenoKing is credited. A click on the label opens the site's front page. Apart from the pictures:
  Save Garage's `engine/standoutdata.py` names the XenoKing car library v1.11.0 as the source of 28 of its one-off car
  part lists (27 of them in `standouts.json`, 28 in `car_looks.json`). They reach this editor through Save Garage, under
  Save Garage's licence, not from the site; the permission above is about the pictures only.
- **GTABase.com** (https://www.gtabase.com/gta-6/weapons/): 73 weapon pictures, label "(c) GTABase.com", All Rights
  Reserved. Permission given to the owner of this editor on 2026-12-01, on the condition that the pictures are
  credited. A click on the label opens the weapon's page on GTABase.com; `engine/neon/pictures/weapons/CREDITS.txt`
  lists every page. 33 came with Neon Tide; 37 (2026-12-05) this editor took itself from GTABase.com's weapon pages
  (`tools/neon_extra/weapons/_credits.txt`, `tools/neon_weapon_pictures.py`), under the same permission. The 3 arcade
  guns (Pistol, Shotgun, Assault Rifle) show their normal gun's picture, page and credit. Every weapon
  picture is given one look (cut out and centred on a dark backdrop, or cropped around the item). 3 more weapon pictures
  (Arras Flasher, Metal Detector, Coil Shocker) come from the GTA Wiki, label "via GTA Wiki": the owner says the GTA Wiki
  allowed its GTA VI weapon pictures too (2026-12-05); each row gives the wiki's File: page. 33 more weapon pictures
  (2026-12-05: tools, knives, bats, sports items, Flashlight, Gas Can, high-tech Binoculars, Homing Launcher) are renders
  of the game's own 3D models from GTA VI Explorer by Mic Scripts (https://six.mics.dev), label "via six.mics.dev",
  under the permission Mic Scripts gave the owner on 2026-12-02; each row gives the model's page there. They also
  replace GTABase's one shared hammer picture for the 3 Claw Hammers and its pipe-wrench picture for the Wrench.
- The pictures show Grand Theft Auto VI, (c) Rockstar Games. They were resized to at most 360 pixels wide and stored as
  WebP; nothing else was changed, but for the one look every weapon picture gets (above).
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
- About & credits: "Based on Save Garage by NotHGM (https://github.com/NotHGM/save-garage)", always in English, unchanged, with the note that this is a modified version and not the official Save Garage. The GitHub README says the same. There is no such line in the front page footer and none on the Clothing, Outfits, Completion or Trophies pages (the owner's decision, 2026-12-10).
- `README.md` (Credits), this file, `engine/neon/NOTICE.md` and the two `CREDITS.txt` files next to the pictures.

## Privacy

Nothing is fetched at run time: the data and pictures ship inside the editor. Two exceptions, both from savegarage.dev:
the Outfit studio's 3D models, only after the user turns on "Show in 3D" (`engine/stage3d.py`), and, off in the users'
builds, the clothes pictures (`engine/sgpics.py`). Such a request holds the character and the clothing or model id and
nothing about the user or the save. A credit page opens only when the user
clicks a label, in the user's own browser.

Unique cars (the game's one-off preset versions: names, preset ids, paint jobs): via six.mics.dev (GTA VI Explorer by Mic Scripts, https://six.mics.dev/vehicle-mods), used with their permission (2026-12-02). Their data is read from the GTA VI files; GTA VI and its names belong to Rockstar Games.

Clothes pictures and clothing codes (`engine/rims/clothes/`, `engine/rims/clothes_items.json`, `engine/neon/clothes_ids.json`): via six.mics.dev (GTA VI Explorer by Mic Scripts, https://six.mics.dev), used with their permission. Pictures resized to small webp; GTA VI and its clothes belong to Rockstar Games.
