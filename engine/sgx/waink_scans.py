# Community fork addition — WAiNK / underwater scan-family ticks.
"""Mark the 146-key scan family (WAiNK + underwater + other scans) found.

THE BUG WE HIT
--------------
Checklist / map can show WAiNK and underwater incomplete even when other
explore lines are done. The scan targets live in **UniqueCollectibles** as one
numbered family of **146** keys (prefix ``73eb3813``). Marking them sets:

  - UniqueCollectibles timestamps + ``stateFlags = 5``
  - ``totalprogressmade.wainklocations`` → 100
  - ``totalprogressmade`` underwater qual → 100

RISK (read before force=True)
-----------------------------
The same 146 keys also include **mission-gated** scans (Wyman shell chain).
Bulk-marking while story < 100% or Wyman cars unfinished can softlock that
chain. Upstream collectibles code therefore refuses the sweep until
``scan_gate`` is open (story ~100% AND all five Wyman keys found).

This module:

  - uses the safe path when the gate is open
  - with ``force=True``, writes anyway (explicit opt-in; keep a backup)

USAGE (savedit completion)
--------------------------
    {"wainkScans": true}                 # safe path; raises if gate closed
    {"wainkScans": {"force": true}}      # bypass gate (risky — see above)
"""
from __future__ import annotations

import time

from . import checklist, collectibles2 as coll, featurelib as fl

FEATURE = "waink_scans"
TP = coll.TP
DONE = coll.DONE


def read(b):
    """How many of the 146 scan keys are found + gate status + percent lines."""
    s = fl.Save(b)
    tabs = coll._tables(s.text(coll.SEC))
    st = fl.Stats(s.text(fl.STATS))
    gate = coll.scan_gate(tabs, st)
    found, _other, missing = coll._found(tabs, "U", coll.SCAN146)
    return {
        "feature": FEATURE,
        "scanFamily": {"found": found, "of": len(coll.SCAN146), "missing": missing},
        "scanGate": gate,
        "lines": {
            "waink": coll._line(st, "waink"),
            "underwater": coll._line(st, "underwater"),
        },
        "notes": [
            "WAiNK checklist needs the 146-key UniqueCollectibles family marked + percent rows at 100.",
            "If scanGate.open is false, apply needs force=True (Wyman/story risk).",
        ],
    }


def apply(b, choice=None):
    """Mark all SCAN146 keys found and set WAiNK + underwater percent to 100.

    choice:
      true / {}     — require open scan_gate
      force: True   — bypass gate (dangerous for mid-story Wyman)
    """
    if choice is True:
        choice = {}
    choice = choice or {}
    force = choice.get("force") is True
    if set(choice) - {"force"}:
        raise fl.FeatureError("bad_request")

    s = fl.Save(b)
    t = s.text(coll.SEC)
    tabs = coll._tables(t)
    st = fl.Stats(s.text(fl.STATS))
    gate = coll.scan_gate(tabs, st)
    if not gate["open"] and not force:
        raise fl.FeatureError(
            "mission_scans",
            "scan gate closed (need story 100% + Wyman cars, or pass force=true)",
        )

    now = coll._save_time(s) or int(time.time())
    keys = [(fl.hexid(k), k) for k in coll.SCAN146]
    edits, log = {}, []
    marked = coll._mark(
        tabs, "U", keys, {coll.K_TIME: now, coll.K_FLAGS: DONE}, edits, log, "scantargets"
    )
    if edits:
        t = coll._write(t, tabs, edits)
        s.set_text(coll.SEC, t)

    # Percent rows — checklist WAiNK + underwater
    for line in ("waink", "underwater"):
        st.set(TP, checklist.BY_KEY[line]["qual"], 100.0, "WAiNK / underwater completion")
    if checklist.refresh_overall(st) is None:
        raise fl.FeatureError("layout_changed")
    txt, slog = st.apply()
    s.set_text(fl.STATS, txt)

    out_log = [
        {
            "what": "waink_scans",
            "marked": marked,
            "of": len(coll.SCAN146),
            "force": force,
            "gateWasOpen": gate["open"],
            "waitingFor": gate.get("waitingFor"),
            "note": "UniqueCollectibles SCAN146 + waink/underwater percent 100",
            "risk": "high" if force and not gate["open"] else "medium",
        }
    ]
    return s.build(), out_log + slog
