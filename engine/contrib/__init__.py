"""Community contributions to the Astra XO GTA VI Save Editor (GPL-3.0), as a package.

Modules other people wrote for this editor live here, each with its author in its first lines. They use Save Garage's
helpers through "from sgx import ..." and are called by engine/explore_trials.py, which adds the editor's own checks.

Why not in engine/sgx: that folder is Save Garage by NotHGM, copied unchanged by tools/vendor_savegarage.py, which
replaces the whole folder on every Save Garage update. A module put there is lost on the next update, and a change to
one of its files would make its "copied unchanged" header untrue. So: new modules here, and no edits in engine/sgx.

2026-12-10: the exploration pack by Whiteshark (github.com/whiteshark-1975): standout_discovery, stunt_completion,
waink_scans, activities_complete, fishing_log, explore_unlock, and the list standout_table. What Astra XO changed in
each is listed at the top of the file and marked "Astra XO" in the code.

2026-12-23: stats_data, tables only: the names of the races, drone routes, base jumps, stunt jumps and knife flights, example
times, and the keys of the map's copy of the race times, from Whiteshark's GTA-VI-Editor-for-DEVS. engine/stats_page.py
(the Stats tab, Trial) reads it.
"""
