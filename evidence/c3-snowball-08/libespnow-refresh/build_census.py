#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Build libespnow-refresh/census.json (espnow-refresh, 2026-12-21), the libespnow counterpart of
libnet80211/refresh/census.json.

Part 1, one-way sites: every one-way branch site of every libespnow ledger body, from receipts graded
on this branch, with its class (approved in tools/infeasible_sites.json, or a proof here for review).
Part 2, pool-only counted arms (the 2026-12-18 audit standard): every arm of a two-way site that only
the searched pools (oracle/rv32/espnow_cases/) reach, found by grading once with and once without the
pools, with the one-line domain basis the 2026-12-18 ruling asks for, or the label that removed it.

    python3 -B tools/regress.py --archive libespnow.a --receipts RC --case-edges CE --report R.json
    (move oracle/rv32/espnow_cases aside) python3 -B tools/regress.py --archive libespnow.a \\
        --receipts RC0 --case-edges CE0 --report R0.json      # 23 bodies fail: that is expected
    python3 -B build_census.py RC CE CE0 > census.json

CE and CE0 must be graded at the base commit's oracle files (no override for mt_get_lmk), so part 2
lists the arm this branch labels; RC is graded on this branch. Held bodies and sites are read from
the untracked local/embargo/espnow-refresh-held.json and appear only as counts. A site or arm the
tables below do not classify fails the build."""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
HELD = ROOT / "local/embargo/espnow-refresh-held.json"

LOCK = ("lazy creation of the global ESP-NOW lock (g_espnow_lock, .bss, 0 at boot): the arm needs the "
        "lock NULL at entry, i.e. the first ESP-NOW API call since boot (no writer needed), and then "
        "_recursive_mutex_create (g_wifi_osi_funcs+76) returning {}; in domain")
ARMS = {
    ("esp_now_switch_channel_tx", "0x74", "0x76"): LOCK.split(", and then")[0] + "; in domain",
    ("esp_now_switch_channel_tx", "0x7c", "0x7e"): LOCK.format("NULL (allocation failure, 2026-12-18 "
                                                               "resource-exhaustion ruling)"),
    ("esp_now_switch_channel_tx", "0x7c", "0xb6"): LOCK.format("a handle"),
    ("mt_get_peer", "0x10", "0x12"): ("peer == NULL with peer_addr set: esp_now_get_peer passes its "
                                      "public arguments through unchanged (+0xd0/+0xd2), so "
                                      "esp_now_get_peer(addr, NULL) reaches it; in domain"),
    ("mt_set_wake_window", "0x34", "0x40"): ("window == 0 with a different stored window: "
                                             "esp_now_set_wake_window passes its public uint16_t "
                                             "argument through (+0xca); the stored window is "
                                             "mt_set_wake_window's own earlier store (+0x2c); in domain"),
    ("mt_get_lmk", "0xa", "0xc"): ("a0 == NULL: not in domain (PROOF-mt_get_lmk-a0.md, for review); "
                                   "the searched case is labelled beyond domain in "
                                   "oracle/rv32/domain_overrides.json; 0xa is now one-way"),
}
LOCK_SITES = {"esp_now_add_peer": "0x30", "esp_now_deinit": "0x28", "esp_now_del_peer": "0x30",
              "esp_now_fetch_peer": "0x34", "esp_now_get_peer": "0x34", "esp_now_get_user_oui": "0x30",
              "esp_now_get_version": "0x30", "esp_now_init": "0x2a", "esp_now_is_peer_exist": "0x2c",
              "esp_now_mod_peer": "0x30", "esp_now_register_recv_cb": "0x30",
              "esp_now_register_send_cb": "0x30", "esp_now_send": "0x3a",
              "esp_now_set_peer_rate_config": "0x34", "esp_now_set_pmk": "0x30",
              "esp_now_set_user_oui": "0x30", "esp_now_set_wake_window": "0x30",
              "esp_now_unregister_recv_cb": "0x2c", "esp_now_unregister_send_cb": "0x2c"}
PROOFS = {("mt_get_lmk", "0xa"): "PROOF-mt_get_lmk-a0.md"}


def arms(path):
    out = {}
    for case in json.loads(Path(path).read_text())["cases"]:
        if case["beyond_domain"]:
            continue
        for site, targets in case["edges"].items():
            for t in targets:
                out.setdefault((site, t), []).append(case["case"])
    return out


def main():
    rc, ce, ce0 = map(Path, sys.argv[1:4])
    held = json.loads(HELD.read_text())
    withheld_bodies = {n.split(" ")[0] for n in held["libespnow_bodies_named_in_held_lists"]}
    approved = json.loads((ROOT / "tools/infeasible_sites.json").read_text())["sites"]
    ledger = json.loads((ROOT / "ledger/esp32c3.json").read_text())["entries"]
    keys = sorted(k for k, e in ledger.items() if e.get("archive") == "libespnow.a")
    bodies, counts, pool = {}, {}, {}
    hidden = {"bodies": 0, "sites": 0}
    for key in keys:
        receipt = json.loads((rc / f"{key}.json").read_text())
        edges = receipt["conditional_branch_edges"]
        if key in withheld_bodies:
            hidden["bodies"] += 1
            hidden["sites"] += sum(len(t) < 2 for t in edges.values())
            continue
        ok = {s["site"] for s in approved.get(key, []) if s.get("archive") == "libespnow.a"}
        sites = {}
        for site, targets in sorted(edges.items(), key=lambda kv: int(kv[0], 16)):
            if len(targets) > 1:
                continue
            if site in ok:
                cls = "approved"
            elif (key, site) in PROOFS:
                cls = "proof for review"
            else:
                raise SystemExit(f"{key} {site}: unclassified one-way site")
            sites[site] = {"outcome_reached": targets[0] if targets else None, "class": cls,
                           **({"proof": PROOFS[(key, site)]} if (key, site) in PROOFS else {})}
            counts[cls] = counts.get(cls, 0) + 1
        if sites:
            bodies[key] = {"branch_coverage": f"{sum(len(t) > 1 for t in edges.values())}/{len(edges)}",
                           "sites": sites}
        with_pool, without = arms(ce / f"{key}.json"), arms(ce0 / f"{key}.json")
        two = {s for (s, _t) in with_pool if len({t for (x, t) in with_pool if x == s}) > 1}
        for (site, target), cases in sorted(with_pool.items()):
            if site not in two or (site, target) in without:
                continue
            if LOCK_SITES.get(key) == site:
                basis = LOCK.format("a handle")
            elif (key, site, target) in ARMS:
                basis = ARMS[(key, site, target)]
            else:
                raise SystemExit(f"{key} {site}->{target}: unclassified pool-only arm")
            pool.setdefault(key, []).append({"site": site, "arm": target, "pool_cases": cases,
                                             "basis": basis})
    print(json.dumps({
        "schema": "c3-strength-census/1",
        "archive": "libespnow.a",
        "archive_sha256": "5e12275896a7d56ca2cef900ad8a0a8a6dc8a0279c58bf4a7bf55f996620c226",
        "lane": "claude/espnow-refresh",
        "date": "2026-12-21",
        "scope": ("every one-way site of every libespnow ledger body (none was partial at the base), "
                  "and every counted arm only the searched pools reach"),
        "classes": {"approved": "in tools/infeasible_sites.json (reviewed)",
                    "proof for review": "a PROOF-*.md in this directory, submitted for independent review"},
        "one_way_counts": counts,
        "one_way_total": sum(counts.values()),
        "bodies": bodies,
        "pool_only_arms": pool,
        "pool_only_arm_total": sum(len(v) for v in pool.values()),
        "withheld": {"note": "held (private); see coordinator. Counts only.", **hidden,
                     "held_sites_in_other_bodies": sum(len(v) for v in held["held_sites"].values()),
                     "other_bodies_with_held_sites": len(held["held_sites"])},
    }, indent=1))


if __name__ == "__main__":
    main()
