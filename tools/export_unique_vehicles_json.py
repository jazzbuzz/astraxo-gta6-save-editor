#!/usr/bin/env python3
"""Export community unique-vehicle discovery hashes into engine/data/community/unique-vehicles.json."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
FORK = HERE.parent
# Prefer neon presets from the host GTA-VI tools tree when present.
HOST_PRESETS = Path(
    r"c:\Users\Whiteshark\Desktop\Cursor-Starfield\flux_portable_project\webgame\GTA-VI"
    r"\tools\_bruteforce_repos\neon-tide\neon-save-editor\src\presets.rs"
)


def joaat32(s: str) -> int:
    h = 0
    for c in s.lower().encode("ascii", "ignore"):
        h = (h + c) & 0xFFFFFFFF
        h = (h + ((h << 10) & 0xFFFFFFFF)) & 0xFFFFFFFF
        h ^= h >> 6
    h = (h + ((h << 3) & 0xFFFFFFFF)) & 0xFFFFFFFF
    h ^= h >> 11
    return (h + ((h << 15) & 0xFFFFFFFF)) & 0xFFFFFFFF


def main() -> int:
    src = HOST_PRESETS if HOST_PRESETS.exists() else None
    if src is None:
        raise SystemExit("presets.rs not found; pass path as argv[1]")
    if len(sys.argv) > 1:
        src = Path(sys.argv[1])
    text = src.read_text(encoding="utf-8")
    neon = re.findall(
        r'\(\s*"([^"]+)"\s*,\s*"([^"]+)"\s*,\s*"([^"]*)"\s*,\s*"([^"]*)"\s*\)',
        text,
    )
    rows = []
    seen: set[int] = set()
    for model, pid, disp, _desc in neon:
        key = f"vehiclepreset_{pid}"
        hh = joaat32(key)
        if hh in seen:
            continue
        seen.add(hh)
        rows.append(
            {
                "hash": f"0x{hh:08x}",
                "joaat_input": key,
                "preset_id": pid,
                "model": model,
                "display": disp or pid,
            }
        )
    # Verified Crushed Velvet discovery hash (same rule).
    cv_pid = "double_unique_laperle_sound4sound_preset1"
    cv_key = f"vehiclepreset_{cv_pid}"
    cv_h = joaat32(cv_key)
    if cv_h not in seen:
        rows.append(
            {
                "hash": f"0x{cv_h:08x}",
                "joaat_input": cv_key,
                "preset_id": cv_pid,
                "model": "double",
                "display": "Dinka Crushed Velvet Double-T",
            }
        )

    out = {
        "_meta": {
            "purpose": "DiscoverableMemory standout / unique vehicle hashes",
            "rule": 'hash = joaat("vehiclepreset_" + preset_id); bare preset_id is WRONG for discovery ticks',
            "flag_recommended": 3,
            "discoverable_type": 3,
            "count": len(rows),
            "source_presets": str(src.name),
        },
        "vehicles": sorted(rows, key=lambda x: x["display"].lower()),
    }
    dest = FORK / "docs" / "community-reference" / "unique-vehicles.json"
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
    print("wrote", dest, "count", len(rows))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
