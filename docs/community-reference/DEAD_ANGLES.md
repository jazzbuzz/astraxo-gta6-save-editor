# Dead angles — what breaks completion ticks

Ground-truth check: a maxed PS5 story save with checklist lines at 100%, including
WAiNK / underwater / stunts / standouts / animals / weapons / gangs.

Editors that only flip “found” or only bump a counter leave these holes.

| Dead angle | Symptom | Fix in this fork | Upstream also |
|------------|---------|------------------|---------------|
| Standout hashes = bare `preset_id` | Almost no unique-vehicle ticks | `standoutDiscovery` → `joaat("vehiclepreset_"+id)` | vehicles = base models only |
| Stunt `completionstate = 1` | Jumps found, **challenges** short | `stunts` defaults `challenges`/`basePar` **true** (state **3**) | `stunt_edits` options exist but UI often omits them |
| WAiNK = UniqueCollectibles only | Checklist % up, **map** still open | `wainkScans` also completes Discovery `a452f0bf` + `55862f48` | collectibles SCAN146 alone |
| Scan gate closed mid-story | Softlock Wyman if forced | `wainkScans` refuses unless `force: true` | same gate in collectibles |
| Animals / vehicles flag `1` | Seen but not “examined” | Use `compendium` / vehicles with **`flag: 3`** | supported; default is often 1 |
| Shop weapon kits unverified | Pocketblast / Nightmare missing from type 5 | `compendium.weapons` + **`unverified_ok: true`** | same |
| Gang tip on map, never “discovered” | Cleared counter can’t rise safely | **Not automated** — tip→discovered needs Enterprises+Discovery+stats together | `gangs.clear_found` only for already-found |
| Unidentified UniqueCollectibles | Styles/mags/extras short | `collectibles` categories + open scan gate | experimental; gated |
| Hideout luxury watches | Watch line stuck | `hideoutWatches` after gang clear | upstream experimental |
| Invented gang clears | Map/stats desync | Don’t invent ops; counters-only is experimental | documented |

## Reference maxed-save snapshot (illustrative)

| Signal | Expectation when “really done” |
|--------|--------------------------------|
| SCAN146 found | 146 / 146 |
| Discovery `a452f0bf` | complete 122 / 122 |
| Discovery `55862f48` | complete 35 / 35 |
| Stunt jumps doneExtra | = done (130) |
| Base jumps doneExtra | = done (25) |
| Standout table | all community `vehiclepreset_` hashes present, typically flag 3 |
| studied.animals / weapons / vehicles | match DiscoverableMemory growth (e.g. animals ~245+, weapons ~194, vehicles includes standouts) |

## Recommended completion blob (fork)

```json
{
  "completion": {
    "compendium": { "groups": ["animals", "weapons"], "flag": 3, "unverified_ok": true },
    "discovery": { "categories": "all" },
    "vehicles": { "count": "all", "held": true, "flag": 3 },
    "standoutDiscovery": { "flag": 3 },
    "stunts": true,
    "wainkScans": true,
    "collectibles": {
      "categories": ["cards", "magazines", "watches", "bookswaps", "magazinestyles", "flamingos", "extras"],
      "experimental": ["bookswaps", "magazinestyles", "flamingos", "extras"]
    },
    "stuntDiscovery": ["jumps", "base", "bridges"],
    "gangs": { "counter_only": true, "clear_found": "all", "experimental": true },
    "hideoutWatches": true
  }
}
```

Omit `scantargets` / `unidentified` unless scan gate is open (or you accept Wyman risk via `wainkScans.force`).
