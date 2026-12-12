# This fork — what we changed / added

> Since editor 0.9.0 (app v1.6.64) these features are part of the main editor. The modules named below now live in `engine/contrib/` (they were in `engine/sgx/`), each with Whiteshark's name and a note of what Astra XO changed; `engine/sgx/` holds Save Garage's own modules again (1.57.0 since editor 0.9.4). They are wired in `engine/explore_trials.py`.

Fork of [jazzbuzz/astraxo-gta6-save-editor](https://github.com/jazzbuzz/astraxo-gta6-save-editor),
based on **source tag `source-0.8.5`** (app release **v1.6.61**).

Branch: `community-reference`  
Upstream credit: Astra XO / jazzbuzz · Save Garage material under GPL-3.0 + NOTICE-SaveGarage.

Hard-won rules and failure modes: [`docs/community-reference/DEAD_ANGLES.md`](docs/community-reference/DEAD_ANGLES.md).

---

## Completion keys added (savedit)

| Key | Module | What it fixes |
|-----|--------|----------------|
| `standoutDiscovery` | `standout_discovery.py` | Unique cars need `joaat("vehiclepreset_"+id)`, not bare preset id |
| `stunts` | `stunt_completion.py` | Challenges/par = state **3** + map POIs; optional non-zero run records |
| `wainkScans` | `waink_scans.py` | SCAN146 + % + map cats `a452f0bf` / `55862f48`; **never** Wyman keys |
| `activitiesComplete` | `activities_complete.py` | Races / race challenges / ranges / drones **full** + times (not counters alone) |
| `fishingLog` | `fishing_log.py` | Fishing tab largest caught / totals (not Cal missions) |
| `exploreUnlock` | `explore_unlock.py` | One-shot bundle of the above + base cars / animals / weapons / place POIs |

Wired in `engine/sgx/savedit.py` (`COMPLETION_PARTS` + completion pipeline).

---

## Patches / improvements (detail)

### 1. Community reference docs (`docs/community-reference/`)

Editor-agnostic hash lists + how-tos (no commercial editor / player names):

| File | Topic |
|------|--------|
| `README.md` | Index + hard rules |
| `how-it-works.md` | DiscoverableMemory, UniqueCollectibles, stats |
| `unique-vehicles.md` + `.json` | Standout hashes + **`vehiclepreset_` joaat rule** |
| `base-vehicles.md` / `weapons.md` / `animals.md` | Compendium hashes |
| `poi-discovery.md` | Map Discovery cats (incl. WAiNK POI rule) |
| `stunt-jumps.md` / `base-jumps.md` / `under-the-bridge.md` / `knife-flights.md` | Stunt hashes + state 1 vs 3 |
| `collectibles.md` | UniqueCollectibles / WAiNK SCAN146 + map cats |
| `gangs.md` / `completion-lines.md` | Gang three-place rule / checklist weights |
| `DEAD_ANGLES.md` | Failure-mode table + recommended JSON |

### 2. Standout / unique vehicles

**Bug:** bare `joaat(preset_id)` → almost no unique ticks (only short-hash collisions).

**Fix:** `standout_discovery.py` writes `joaat("vehiclepreset_" + preset_id)` at flag **3**.

### 3. Stunts (jumps / base / bridge / knife)

**Bug:** `completionstate = 1` = found only; challenges / par need **3**. Unlocking without Discovery POIs is incomplete.

**Fix:** `stunt_completion.py` defaults `challenges` + `basePar` + map Discovery (`07b59c95`, `ec841e35`, `0f25b442`, `c8c1866f`) + `fillRecords` (no `0.0` / empty run stats when rows exist).

### 4. WAiNK (curiosities / landmarks / sculptures)

**Bug:** UniqueCollectibles alone leaves map pins empty.

**Fix:** `waink_scans.py` does SCAN146 + WAiNK/underwater % + Discovery **`a452f0bf`** (122) + **`55862f48`** (35 curiosities companion).

**Never touch:** Wyman Classic Car keys + `WYMAN_SHELLS_ALL`. Gate stays unless `force: true`.

### 5. Activities — races, race challenges, shooting ranges, drones

**Bugs we hit on a maxed-looking save:**

- Race challenges: checklist counter gold while `highestmedal` / `besttime` still **0**
- Shooting ranges: stats gold but UI shows ~2 ranges; compound / villa “not unlocked” when **ContentPools** for those ranges were never created
- Gold without `timescompleted >= 1` reads incomplete
- Times left empty on challenges / drones

**Fix:** `activities_complete.py` runs upstream `activities2` at **`level: full`** + `unverified_ok` + unlock list extras, then fills zero `besttime` rows.

**Limit:** ContentPools for ranges the game never opened are **skipped** (same as upstream). Module logs `range_pools_missing` — visit those ranges once in-game, then re-run.

### 6. Fishing log (not Cal)

**Bug:** Progress → Animals → Fishing shows empty **largest caught** (`biggestcaught = 0.0`) / zero totals for many species.

**Fix:** `fishing_log.py` fills existing species rows with plausible weights + `totalcaught >= 1`, recounts `fish` aggregates. **Does not** edit Cal’s fishing challenges / story contacts.

### 7. One-shot `exploreUnlock`

Bundles (defaults on): standouts, stunts+records, WAiNK+POIs, place POIs, animals/weapons/variants, base vehicles, **activitiesComplete**, **fishingLog**. Never Wyman / story.

```json
{ "completion": { "exploreUnlock": true } }
```

Piece-wise:

```json
{
  "completion": {
    "vehicles": { "count": "all", "held": true, "flag": 3 },
    "standoutDiscovery": { "flag": 3 },
    "stunts": { "fillRecords": true },
    "wainkScans": true,
    "activitiesComplete": true,
    "fishingLog": true,
    "compendium": { "groups": ["animals", "weapons"], "flag": 3, "unverified_ok": true },
    "discovery": { "categories": "all" }
  },
  "fixVariants": true
}
```

### 8. Comments / code notes

- `vehicles_compendium.py` — standout hash rule pointer
- Module docstrings — short-vs-long hashes, found-without-challenge, WAiNK gate, range pool gap, fishing vs Cal

---

## Not changed

- GarlicSaves / PS5 transfer / garage inventory swap from upstream 0.8.5
- UI branding (still Astra XO upstream UI)
- Official Save Garage attribution and LICENSE / NOTICE files
- Inventing brand-new ContentPools objects the game never created (by design — unsafe)

---

## Build note

Branch starts from `source-0.8.5`. Rebuild with upstream `tools/build_editor.ps1` for a binary; Python modules under `engine/sgx/` work against the engine tree for testing imports / apply.
