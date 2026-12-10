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

### 3. Wiring

- `engine/sgx/savedit.py` — completion key `standoutDiscovery` runs after base `vehicles`.
- `COMPLETION_PARTS` includes `standoutDiscovery`.

Example completion edit:

```json
{
  "completion": {
    "vehicles": { "count": "all", "held": true, "flag": 3 },
    "standoutDiscovery": { "flag": 3 }
  }
}
```

### 4. Comments

- Extra notes in `vehicles_compendium.py` pointing editors at the standout hash rule.
- Module docstring in `standout_discovery.py` explains the PS5-confirmed short-vs-long hash failure mode.

---

## Not changed

- GarlicSaves / PS5 transfer / garage inventory swap logic from upstream 0.8.5.
- UI branding (still Astra XO upstream UI).
- Official Save Garage attribution and LICENSE / NOTICE files.

---

## Build note

This branch starts from `source-0.8.5`. Rebuild the free editor with upstream `tools/build_editor.ps1` if you need a binary; docs and the Python module work against the `engine/` tree without a full rebuild for testing imports.
