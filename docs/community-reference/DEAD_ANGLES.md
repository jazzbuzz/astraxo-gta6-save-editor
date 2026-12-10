# Dead angles — what breaks completion ticks

Ground-truth check: a maxed PS5 story save with checklist lines at 100%, including
WAiNK / underwater / stunts / standouts / animals / weapons / gangs / fishing.

Editors that only flip “found” or only bump a counter leave these holes.

| Dead angle | Symptom | Fix in this fork | Upstream also |
|------------|---------|------------------|---------------|
| Standout hashes = bare `preset_id` | Almost no unique-vehicle ticks | `standoutDiscovery` → `joaat("vehiclepreset_"+id)` | vehicles = base models only |
| Stunt `completionstate = 1` | Jumps found, **challenges** short | `stunts` defaults challenges/par **true** (state **3**) + POIs | `stunt_edits` options often omitted |
| Stunt records `0.0` | Menu looks hollow | `stunts.fillRecords` (default on) | not filled by default |
| WAiNK = UniqueCollectibles only | Checklist % up, **map** still open | `wainkScans` also completes Discovery `a452f0bf` + `55862f48` | collectibles SCAN146 alone |
| Scan gate / Wyman | Softlock if forced mid-story | refuses unless `force`; **never** marks Wyman cars/shells | same gate |
| Animals / vehicles flag `1` | Seen but not “examined” | `flag: 3` on compendium / vehicles | supported; default often 1 |
| Shop weapon kits unverified | Pocketblast / Nightmare missing | `unverified_ok: true` | same |
| Race challenges counter-only | 10/10 checklist, medals/times still 0 | `activitiesComplete` → `activities2` **full** + fill times | full exists; UI may pick counter |
| Shooting range gold without complete | Gold but not “done” | full sets `timescompleted >= 1` + unlocked | full does this |
| Range ContentPools missing | Only ~2 ranges in UI; compound/villa locked | full fills **existing** pools; logs missing — visit once then re-run | same skip of unknown pools |
| Drone / race times empty | Times blank | `activitiesComplete` fills zero `besttime` rows | drones full leaves times |
| Fishing largest caught empty | Species show no largest weight | `fishingLog` fills `biggestcaught` / `totalcaught` | no fishing feature |
| Gang tip on map, never discovered | Cleared counter can’t rise safely | **Not automated** | `clear_found` only for already-found |
| Unlock without POI Discovery | Pins empty — treat as not done | explore / stunts / waink always write map cats | easy to omit |

## Never touch (mission)

- Wyman Classic Car Collection vehicle keys + shell UniqueCollectibles
- Cal fishing challenge / story contact flow
- Final mission / heist prep / story %

## Recommended: one-shot

```json
{
  "completion": {
    "exploreUnlock": true
  }
}
```

Or piece-wise — see [`FORK_CHANGES.md`](../../FORK_CHANGES.md).

## Reference maxed-save snapshot (illustrative)

| Signal | Expectation when “really done” |
|--------|--------------------------------|
| SCAN146 found | 146 / 146 |
| Discovery `a452f0bf` | complete 122 / 122 |
| Discovery `55862f48` | complete 35 / 35 |
| Stunt jumps doneExtra | = done (130) |
| Standout table | all community `vehiclepreset_` hashes, flag 3 |
| Shooting ranges | 42 courses gold + unlocked + timescompleted; ContentPools present per range |
| Race challenges | `highestmedal = 4` and non-zero `besttime` where the row exists |
| Fishing | non-zero `biggestcaught` per landed species |
