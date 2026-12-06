#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Per-archive Bluetooth numbers for docs/bt-architecture.html, from the ledger.

    python3 -B tools/bt_explainer_stats.py [ledger/esp32c3.json]

Branch coverage is the sum of the ledger's `branch_coverage` ("both ways/total") over an
archive's entries; strength and strict-log counts are the ledger's own fields.
"""
import collections
import json
import pathlib
import re
import sys

BT = [
    ("libbtbb.a", "libbtbb.a"),
    ("libbtdm_app.a", "libbtdm_app.a"),
    ("libbtdm_app.a (components/bt/...)",
     "components/bt/controller/lib_esp32c3_family/esp32c3/libbtdm_app.a"),
    ("libbtdm_app_flash.a", "libbtdm_app_flash.a"),
    ("libble_mesh.a", "libble_mesh.a"),
    ("log_compressed/libble_mesh.a", "log_compressed/libble_mesh.a"),
    ("libbttestmode.a", "components/esp_phy/lib/esp32c3/libbttestmode.a"),
]


def main(path):
    entries = json.loads(pathlib.Path(path).read_text())["entries"]
    by = collections.defaultdict(list)
    for v in entries.values():
        by[v.get("archive")].append(v)
    total = 0
    for label, archive in BT:
        es = by[archive]
        total += len(es)
        both = sites = 0
        for v in es:
            m = re.fullmatch(r"(\d+)/(\d+)", str(v.get("branch_coverage", "")))
            if m:
                both += int(m[1])
                sites += int(m[2])
        strength = collections.Counter(v.get("evidence_strength") for v in es)
        strict_fail = sum(1 for v in es if v.get("strict_logs") is False)
        risk = sum(1 for v in es if "integration_risk" in v)
        pct = 100 * both / sites if sites else 0.0
        print(f"{label}: {len(es)} bodies; branches {both}/{sites} = {pct:.2f}%; "
              f"strong {strength['strong']}, partial {strength['partial']}, none {strength['none']}; "
              f"strict_logs false {strict_fail}; integration_risk {risk}")
    print(f"Bluetooth total: {total} of {len(entries)} ledger entries ({100 * total / len(entries):.1f}%)")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "ledger/esp32c3.json")
