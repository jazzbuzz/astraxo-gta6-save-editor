# Community fork addition — stunt completion with CHALLENGE ticks (not just "found").
"""Mark stunt jumps / base jumps / under-the-bridge completed the way the game expects.

THE BUG WE HIT
--------------
Jumps can show as **discovered / found** while the **challenge** is still open
(``completionstate`` stays at ``1`` instead of ``3``). The Progress → Stunts menu
then shows challenges short of 130 even though every ramp is "done".

Same idea for base jumps and **par time** (``completionstate`` 3 + ``partimecompleted``).

This module defaults to writing those extra ticks.

TWO PLACES (both required)
--------------------------
1. **Stats** — per-location ``found`` / ``completionstate`` / counters / county rows
2. **Discovery (map)** — category pins (``0x07b59c95`` jumps, ``0xec841e35`` base,
   ``0x0f25b442`` bridges, ``0xc8c1866f`` knife)

USAGE (savedit completion)
--------------------------
    {"stunts": true}
    # or:
    {"stunts": {"groups": ["jumps", "base", "bridges"], "challenges": true, "basePar": true}}

Defaults: all groups, **challenges=True**, **basePar=True**.
Pass ``challenges: false`` only if you deliberately want found-without-challenge.
"""
from __future__ import annotations

from . import discovery, featurelib as fl, money, savedit

FEATURE = "stunt_completion"

DISC = dict(savedit.STUNT_DISCOVERY)
DISC_IDS = dict(savedit.STUNT_DISCOVERY_IDS)
ALL_GROUPS = ("jumps", "base", "bridges")


def read(b):
    """Stats summary + how many jump challenges / base pars are still missing."""
    s = fl.Save(b)
    summary = savedit.stunts(s.text(money.SEC_STAT))
    # Highlight the failure mode: done vs doneExtra (challenge / par).
    gaps = []
    for g in summary.get("groups") or []:
        if g["id"] in ("jumps", "base") and g.get("doneExtra", 0) < g.get("done", 0):
            gaps.append(
                {
                    "id": g["id"],
                    "done": g["done"],
                    "withChallengeOrPar": g["doneExtra"],
                    "missingExtra": g["done"] - g["doneExtra"],
                    "hint": "completionstate is 1 (found) but not 3 (challenge/par)",
                }
            )
    return {
        "feature": FEATURE,
        "stats": summary,
        "challengeGaps": gaps,
        "notes": [
            "If challengeGaps is non-empty, re-run apply with challenges/basePar true.",
            "See docs/community-reference/stunt-jumps.md",
        ],
    }


def apply(b, choice=None):
    """Complete stunt groups in stats + map Discovery.

    choice:
      true / {}           — all groups, challenges + basePar on
      groups              — 'all' | ['jumps','base','bridges']
      challenges          — default True (jump challenge ticks → state 3)
      basePar             — default True (base under-par ticks)
    """
    if choice is True:
        choice = {}
    choice = choice or {}

    groups = choice.get("groups", "all")
    if groups == "all":
        ids = list(ALL_GROUPS)
    elif isinstance(groups, (list, tuple)) and groups:
        ids = list(groups)
        bad = [g for g in ids if g not in ALL_GROUPS]
        if bad:
            raise fl.FeatureError("unknown_stunt_group", ",".join(bad))
    else:
        raise fl.FeatureError("bad_request")

    # Defaults fix the "discovered but challenges missing" bug.
    challenges = choice["challenges"] if "challenges" in choice else True
    base_par = choice["basePar"] if "basePar" in choice else True
    if type(challenges) is not bool or type(base_par) is not bool:
        raise fl.FeatureError("bad_request")
    allowed = {"groups", "challenges", "basePar"}
    if set(choice) - allowed:
        raise fl.FeatureError("bad_request")

    opts = {}
    if challenges:
        opts["challenges"] = True
    if base_par:
        opts["basePar"] = True

    log = []

    # 1) Stats rows (found + completionstate, optionally |3 for challenges/par)
    edits = savedit.stunt_edits(fl.Save(b).text(money.SEC_STAT), ids, opts or None)
    if edits:
        b, slog = savedit.apply(b, {"stats": edits})
        log.append(
            {
                "what": "stunt_stats",
                "groups": ids,
                "challenges": challenges,
                "basePar": base_par,
                "rows": len(edits),
                "note": "includes challenge/par ticks when options are true (state 3)",
            }
        )
        log += slog

    # 2) Map Discovery categories (pins)
    cat_hashes = []
    for g in ids:
        for name in DISC_IDS.get(g, ()):
            cat_hashes.append(DISC[name])
    cats = list(dict.fromkeys(cat_hashes))
    if cats:
        b, dlog = discovery.apply(b, {"categories": cats, "allow_stunt": True})
        log.append(
            {
                "what": "stunt_discovery",
                "categories": [fl.hexid(h) for h in cats],
                "note": "map pins for stunt categories",
            }
        )
        log += dlog

    return b, log
