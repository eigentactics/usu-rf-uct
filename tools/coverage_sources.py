#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Print the reconstructed source stems to instrument for board coverage.

    coverage_sources.py [ARCHIVE ...]     (default libnet80211.a; "all" for every archive)

Ledger entries without an "archive" field belong to libnet80211.a. Instrumenting
every archive hangs the cumulative image during startup (some libphy/libpp/
libcoexist code runs where the coverage hook cannot), so the default stays with
net80211, which is what coverage_report.py maps onto the ledger. "rom-override" adds the
sources of the ROM-bound bodies (tools/rom-override/bodies.json) except naked shims, for a
C3_ROM_OVERRIDE build; "rom-override-bt" those of bodies-bt.json, for C3_ROM_OVERRIDE_BT.
"rom-override-bt@K/N" takes only shard K (1..N) of those, every Nth of the sorted stems: the
instrumentation costs IRAM, and all 573 BT sources at once leave the BLE romov image too little
heap for NimBLE to start (fixtures/romov-cov-02), so the BT reach is collected over N images.

Any archive name also takes a shard suffix, "libpp.a@K/N" (shard K of N of that archive's sorted
stems), and "!STEM" leaves one source uninstrumented. "held=PATH" leaves out every BT controller body
(libbtdm_app.a, libbtdm_app_flash.a) that the coordinator's held list at PATH names (JSON with
"members", "bodies" and name "substrings"; it is kept outside the repository), so a coverage round
cannot record reach for a held body. The C3 reach lane uses both to find which
libpp/libphy/libcoexist sources the startup hang above comes from and leave out only those.
"""
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent


def naked(path):
    return path.is_file() and "naked" in path.read_text(errors="replace")


def main():
    wanted = set(sys.argv[1:]) or {"libnet80211.a"}
    shard = None
    for option in list(wanted):
        if option.startswith("rom-override-bt@"):
            k, n = map(int, option.split("@", 1)[1].split("/"))
            if not 1 <= k <= n:
                sys.exit(f"bad shard {option}")
            shard = (k, n)
            wanted.discard(option)
            wanted.add("rom-override-bt")
    excluded = {option[1:] for option in wanted if option.startswith("!")}
    wanted -= {"!" + stem for stem in excluded}
    held = None
    for option in [o for o in wanted if o.startswith("held=")]:
        wanted.discard(option)
        held = json.loads(Path(option[5:]).read_text())
        if not all(isinstance(held.get(key), list) for key in ("members", "bodies", "substrings")):
            sys.exit(f"{option}: expected members, bodies and substrings lists")
    archive_shards = {}
    for option in list(wanted):
        if "@" in option and not option.startswith("rom-override"):
            archive, spec = option.split("@", 1)
            k, n = map(int, spec.split("/"))
            if not 1 <= k <= n:
                sys.exit(f"bad shard {option}")
            archive_shards.setdefault(archive, []).append((k, n))
            wanted.discard(option)
            wanted.add(archive)
    entries = json.loads((ROOT / "ledger/esp32c3.json").read_text())["entries"]
    if held is not None:
        for name, entry in entries.items():
            if Path(entry.get("archive", "")).name not in ("libbtdm_app.a", "libbtdm_app_flash.a"):
                continue
            base = name.split("@", 1)[0]
            if (entry.get("member") in held["members"] or base in held["bodies"]
                    or any(fragment in base for fragment in held["substrings"])):
                excluded.add(name)
                if entry.get("source"):
                    excluded.add(Path(entry["source"]).stem)
    stems = set()
    by_archive = {}
    for name, entry in entries.items():
        archive = Path(entry.get("archive", "libnet80211.a")).name
        if "all" in wanted or archive in wanted:
            # A naked body has no prologue for the hook call -finstrument-functions inserts: the
            # call clobbers ra and the body never returns (pm_disconnected_wake hung the wifi task
            # in the C3 reach lane's first libpp/libphy coverage build). Such bodies stay
            # uninstrumented, like the ROM-override shims below; their reach needs the trace method.
            if entry.get("source") and naked(ROOT / entry["source"]):
                continue
            group = by_archive.setdefault(archive, set())
            group.add(name)
            if entry.get("source"):
                group.add(Path(entry["source"]).stem)
    for archive, group in by_archive.items():
        if archive in archive_shards:
            ordered = sorted(group)
            group = {stem for k, n in archive_shards[archive] for stem in ordered[k - 1::n]}
        stems |= group
    for option, listing in (("rom-override", "bodies.json"), ("rom-override-bt", "bodies-bt.json")):
        if option not in wanted:
            continue
        bodies = json.loads((ROOT / "tools/rom-override" / listing).read_text())["bodies"]
        # Naked register-preserving shims (rom_open_i2c_xpd, lmacRxDone, ...) tail-call an
        # instrumented impl, so the hook clobbers registers their callers keep live: the wifi
        # task then spins in rom_open_i2c_xpd (fixtures/rom-override-01, coverage-1). Leave them out.
        picked = sorted({Path(b["source"]).stem for b in bodies
                         if "naked" not in (ROOT / b["source"]).read_text()})
        if option == "rom-override-bt" and shard:
            picked = picked[shard[0] - 1::shard[1]]
        stems.update(picked)
    print(";".join(sorted(stems - excluded)))


if __name__ == "__main__":
    main()
