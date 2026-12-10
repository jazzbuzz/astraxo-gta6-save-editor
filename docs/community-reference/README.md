# GTA VI save-editing reference (community)

Editor-agnostic lists and how-tos for completion / discovery data in decrypted saves.
Share freely. Not tied to any tool, save, or player.

## Start here

| Doc | Topic |
|-----|-------|
| [how-it-works.md](how-it-works.md) | Sections, flags, joaat rules, 100% weights |
| [weapons.md](weapons.md) | Weapon DiscoverableMemory hashes |
| [animals.md](animals.md) | Animal DiscoverableMemory hashes |
| [base-vehicles.md](base-vehicles.md) | Base-model vehicle discovery hashes |
| [unique-vehicles.md](unique-vehicles.md) | Standout / unique vehicle hashes (`vehiclepreset_`) |
| [poi-discovery.md](poi-discovery.md) | Map Discovery category ids |
| [stunt-jumps.md](stunt-jumps.md) | Stunt jumps (130) |
| [base-jumps.md](base-jumps.md) | Base jumps (25) |
| [under-the-bridge.md](under-the-bridge.md) | Under-bridge + knife list (242) |
| [knife-flights.md](knife-flights.md) | Knife flights category (40) |
| [collectibles.md](collectibles.md) | UniqueCollectibles / InfiniteCollectibles overview |
| [gangs.md](gangs.md) | Gang operations |
| [completion-lines.md](completion-lines.md) | In-game 100% checklist lines |
| [DEAD_ANGLES.md](DEAD_ANGLES.md) | Failure modes editors miss (challenges, WAiNK map, hashes, …) |

## Hard-won rules

1. **Standout vehicles** use `joaat("vehiclepreset_" + preset_id)` — never the bare preset id alone.
2. DiscoverableMemory flags: **`1` = seen**, **`3` = driven / examined up close** (animals & vehicles commonly use 3).
3. Weapons in real saves usually store flag **`1`**.
4. UniqueCollectibles found state is typically **`stateFlags = 5`** (sometimes `7` = returned).
5. **Stunt jumps:** `completionstate = 1` is only “found”; **challenges need `3`** (and challenge counters).
6. **WAiNK / underwater:** mark all **146** scan keys, set both percent rows to 100, **and** complete Discovery `a452f0bf` + `55862f48`. Early sweeps can softlock Wyman — high risk mid-story.
7. Gang clears need Enterprises + Discovery flags + stats in sync; inventing records for ops the game never registered is unsafe.
8. Full failure-mode table: [DEAD_ANGLES.md](DEAD_ANGLES.md).
