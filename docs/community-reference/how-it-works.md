# How save discovery / completion works

Community notes for anyone writing or improving a save editor.

## Big pieces

| Area | What it holds |
|------|---------------|
| **DiscoverableMemory** | Typed lists: people, animals, vehicles, weapons, equipment — each entry is a name hash + flag |
| **UniqueCollectibles** | Fixed table (~722 keys): magazines, watches, flamingos, scan targets, playlists, street art, … |
| **InfiniteCollectibles** | Counted pickups (cards, doubloons, …) |
| **Discovery (map)** | Category bitfields / completed category list — drives many map pins |
| **Stats** | Counters + `totalprogressmade.*` percentages that feed the 100% screen |
| **Enterprises** | Gang operation records (status bits, tasks) |

## DiscoverableMemory

Types commonly edited:

| Type id | Group | 100% bar (checklist) | Counter notes |
|--------:|-------|---------------------:|---------------|
| 1 | Animals | 100 | `studied.animals`; tabs show ~232; named pool is larger (~245) |
| 3 | Vehicles | 200 (base models) | `studied` base-model qualifier; standouts are extra hashes on the same type |
| 5 | Weapons | 50 (standard issue) | `studied.weapons` / standard-issue qualifier |

To mark discovered: ensure the hash is present in `NameHashes` and set the matching `Flags` entry.

### Vehicle standouts (critical)

```text
hash = joaat( "vehiclepreset_" + preset_id )
```

Hashing only `preset_id` produces a different value that **does not** tick the standout in DiscoverableMemory.
See [unique-vehicles.md](unique-vehicles.md).

## UniqueCollectibles

Each key has `timestampsSec` + `stateFlags`. Untouched entries are `(0, 0)`.
Marking found: set a timestamp and **`stateFlags = 5`** (done). Returned treasures often use **`7`**.

The 146-key scan family holds underwater discoveries **and** other mission/WAiNK scans together;
nothing in the save cleanly splits which index is which. Bulk-marking that family early can softlock Wyman shell scans.

## Stats percentages

Many checklist lines read `totalprogressmade.<qualifier>` (float percent).
Overall completion is a **weighted sum** of those line percentages (story alone is 50%).
See [completion-lines.md](completion-lines.md).

## Map Discovery categories

Completing a category (or setting its bits) reveals related pins.
Stunt groups also have per-location stats rows; map categories should stay consistent with those counters.
See [poi-discovery.md](poi-discovery.md).
