# This fork — what we changed / added

Fork of [jazzbuzz/astraxo-gta6-save-editor](https://github.com/jazzbuzz/astraxo-gta6-save-editor),
based on **source tag `source-0.8.5`** (app release **v1.6.61**).

Branch: `community-reference`  
Upstream credit: Astra XO / jazzbuzz · Save Garage material under GPL-3.0 + NOTICE-SaveGarage.

---

## Added

### 1. Community reference docs (`docs/community-reference/`)

Editor-agnostic hash lists + how-tos for tool authors and players:

| File | Topic |
|------|--------|
| `README.md` | Index + hard rules |
| `how-it-works.md` | DiscoverableMemory, UniqueCollectibles, stats |
| `unique-vehicles.md` | Standout hashes + **`vehiclepreset_` joaat rule** |
| `base-vehicles.md` | Base model discovery hashes |
| `weapons.md` / `animals.md` | Compendium hashes |
| `poi-discovery.md` | Map Discovery category ids |
| `stunt-jumps.md` / `base-jumps.md` / `under-the-bridge.md` / `knife-flights.md` | Stunt location hashes |
| `collectibles.md` | UniqueCollectibles / cards / scans / flamingos / … |
| `gangs.md` | Gang ops + three-place clear rule |
| `completion-lines.md` | 100% checklist weights |

These docs do **not** name a specific commercial editor; they are community knowledge.

### 2. Standout discovery engine module

- **`engine/sgx/standout_discovery.py`** — marks standout / unique-variant vehicles in DiscoverableMemory (type 3) with flag `3`.
- **`docs/community-reference/unique-vehicles.json`** — hash table used by that module.
- **`tools/export_unique_vehicles_json.py`** — rebuilds the JSON from a presets table when needed.

**Critical fix documented in code:** discovery hashes must be

```text
joaat("vehiclepreset_" + preset_id)
```

Bare `joaat(preset_id)` is wrong for DiscoverableMemory ticks (garage rows already use the long form; discovery must match).

### 3. Stunt challenges (not just “found”)

**Bug:** jumps can be discovered (`completionstate = 1`) while **challenges** stay open (need `3`).

- **`engine/sgx/stunt_completion.py`** — marks stats **and** map Discovery together.
- Defaults: **`challenges=true`**, **`basePar=true`** so challenge/par ticks are written.
- Completion key: `stunts`

### 4. WAiNK / underwater scan ticks

**Bug:** WAiNK / underwater stay incomplete until **three** places match a maxed save:

1. UniqueCollectibles **SCAN146** (`stateFlags = 5`)
2. Percent rows WAiNK + underwater → 100
3. Map Discovery **`0xa452f0bf`** (122) + **`0x55862f48`** (35)

- **`engine/sgx/waink_scans.py`** — does all three (map cats on by default).
- Gate: refuses while story/Wyman unfinished unless `force: true` (documented risk).
- Completion key: `wainkScans`

### 4b. Dead-angle map

- **`docs/community-reference/DEAD_ANGLES.md`** — table of failure modes vs a maxed save (standouts, challenges, WAiNK map, weapons `unverified_ok`, gang tips, etc.).

### 5. One-shot explore unlock (POI required, Wyman never)

- **`engine/sgx/explore_unlock.py`** — base + unique cars, animals, weapons/variants,
  stunts (jumps/base/bridge/knife) with non-zero records, WAiNK curiosities/landmarks/sculptures,
  place POIs. **Never** marks Wyman cars/shells or story.

### 6. Wiring

- `engine/sgx/savedit.py` — `exploreUnlock`, `standoutDiscovery`, `stunts`, `wainkScans`.

```json
{ "completion": { "exploreUnlock": true } }
```

Or piece-wise: `standoutDiscovery` + `stunts` + `wainkScans` (+ vehicles/compendium).
Mid-story WAiNK only with `"wainkScans": { "force": true }` (still skips Wyman keys).

### 6. Comments

- Extra notes in `vehicles_compendium.py` pointing editors at the standout hash rule.
- Module docstrings explain: short-vs-long vehicle hashes, found-without-challenge stunts, WAiNK scan gate.

---

## Not changed

- GarlicSaves / PS5 transfer / garage inventory swap logic from upstream 0.8.5.
- UI branding (still Astra XO upstream UI).
- Official Save Garage attribution and LICENSE / NOTICE files.

---

## Build note

This branch starts from `source-0.8.5`. Rebuild the free editor with upstream `tools/build_editor.ps1` if you need a binary; docs and the Python module work against the `engine/` tree without a full rebuild for testing imports.
