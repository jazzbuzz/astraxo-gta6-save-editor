# Community fork addition — standout / unique vehicle DiscoverableMemory ticks.
"""Mark standout (unique-variant) vehicles discovered in DiscoverableMemory.

WHY THIS MODULE EXISTS
----------------------
Garage "unique / standout" cars store a preset hash on the vehicle row. That garage
preset is already ``joaat("vehiclepreset_" + …)``.

DiscoverableMemory (compendium / "driven this unique") uses the **same** hash form:

    discovery_hash = joaat("vehiclepreset_" + preset_id)

Hashing the bare ``preset_id`` alone produces a *different* 32-bit value. Editors that
wrote only the short form showed almost no standout ticks in-game. Confirmed while
unlocking PS5 story saves: only the ``vehiclepreset_`` form appeared on the map /
discovery UI (e.g. Dinka Crushed Velvet Double-T → ``0x61b99994``).

Base models stay on ``joaat(model_name)`` — see ``vehicles_compendium.py``. This module
only appends **standout** hashes (type 3) with flag 3 (driven).

DATA
----
``docs/community-reference/unique-vehicles.json`` — community hash table.
Docs: ``docs/community-reference/unique-vehicles.md`` and ``how-it-works.md``.

USAGE (savedit completion)
--------------------------
    {"standoutDiscovery": {"flag": 3}}          # all listed standouts
    {"standoutDiscovery": {"ids": ["0x61b99994"], "flag": 3}}
"""
from __future__ import annotations

import json
from pathlib import Path

from . import checklist, compendium, featurelib as fl

FEATURE = "standout_discovery"
SEC = compendium.SEC
T_VEHICLES = compendium.T_VEHICLES
FLAG_DRIVEN = 3
# JSON lives under docs/ (engine/data/ is gitignored upstream).
DATA = Path(__file__).resolve().parents[2] / "docs" / "community-reference" / "unique-vehicles.json"


def _load_table():
    """Return list of {'hash': int, 'display': str, ...} from the community JSON."""
    raw = json.loads(DATA.read_text(encoding="utf-8"))
    out = []
    for row in raw.get("vehicles") or []:
        out.append(
            {
                "hash": int(row["hash"], 16) & fl.M32,
                "display": row.get("display") or row.get("preset_id") or row["hash"],
                "joaat_input": row.get("joaat_input") or "",
                "preset_id": row.get("preset_id") or "",
                "model": row.get("model") or "",
            }
        )
    return out, raw.get("_meta") or {}


def read(b):
    """Report which community standout hashes are already in DiscoverableMemory type 3."""
    table, meta = _load_table()
    listed = {h for h, _ in compendium._lists(fl.Save(b).text(SEC)).get(T_VEHICLES, [])}
    present = [x for x in table if x["hash"] in listed]
    missing = [x for x in table if x["hash"] not in listed]
    return {
        "feature": FEATURE,
        "meta": meta,
        "of": len(table),
        "present": len(present),
        "missing": len(missing),
        "missingIds": [fl.hexid(x["hash"]) for x in missing],
        # Reminder for UI / logs — do not use bare preset_id joaat for these.
        "hashRule": 'joaat("vehiclepreset_" + preset_id)',
        "risk": "medium",
        "notes": [
            "Standout discovery hashes must use the vehiclepreset_ joaat form.",
            "This does not add garage cars — only DiscoverableMemory ticks.",
        ],
    }


def apply(b, choice=None):
    """Append missing standout hashes to DiscoverableMemory type 3.

    choice:
      flag: 1 | 3 (default 3 = driven)
      ids: optional list of hex hashes to limit the set; default = all in the community table
    """
    choice = choice or {}
    flag = int(choice.get("flag", FLAG_DRIVEN))
    if flag not in (1, 3):
        raise fl.FeatureError("bad_request")

    table, _meta = _load_table()
    by_hex = {fl.hexid(x["hash"]): x for x in table}
    want = choice.get("ids")
    if want is None:
        selected = table
    else:
        if not isinstance(want, (list, tuple)):
            raise fl.FeatureError("bad_request")
        selected = []
        for x in want:
            key = str(x).lower().removeprefix("0x")
            row = by_hex.get(key)
            if row is None:
                raise fl.FeatureError("unknown_standout", key)
            selected.append(row)

    s = fl.Save(b)
    t = s.text(SEC)
    listed = {h for h, _ in compendium._lists(t).get(T_VEHICLES, [])}
    add = [x["hash"] for x in selected if x["hash"] not in listed]
    if not add:
        return b, []

    # Re-use the same append helper base/weapon discovery uses.
    t = compendium._append(t, T_VEHICLES, add, flag)
    s.set_text(SEC, t)

    # Bump studied.vehicles for the new ticks (standouts are not base-model counted).
    st = fl.Stats(s.text(fl.STATS))
    cur = st.value("studied", "vehicles")
    if cur is not None:
        st.set("studied", "vehicles", cur + len(add), "Standout vehicles discovered")
    if checklist.refresh_overall(st) is None:
        raise fl.FeatureError("layout_changed")
    txt, slog = st.apply()
    s.set_text(fl.STATS, txt)

    log = [
        {
            "what": "standout_discovery",
            "added": len(add),
            "flag": flag,
            "ids": [fl.hexid(h) for h in add],
            "hashRule": 'joaat("vehiclepreset_" + preset_id)',
            "note": "DiscoverableMemory only; garage inventory unchanged",
        }
    ]
    return s.build(), log + slog
