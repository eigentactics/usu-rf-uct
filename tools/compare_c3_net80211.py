#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Prove the three libnet80211 selections leave the rest of the image unchanged."""

import argparse
import hashlib
import json
from pathlib import Path
import runpy


ROOT = Path(__file__).resolve().parent.parent
OWNERS = runpy.run_path(str(ROOT / "tools/link_owners.py"), run_name="c3_net80211_compare")


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def other_owners(build):
    build = Path(build).resolve()
    ranges = OWNERS["map_ranges"]((build / "c3_diagnostic.map").read_text())
    result = set()
    for _, _, source in ranges:
        if "libnet80211" in source:
            continue
        normalized = source.replace(str(build) + "/", "")
        result.add(normalized)
    return result


def compare(builds):
    config_hashes = {
        mode: sha256(path / "config/sdkconfig.json") for mode, path in builds.items()
    }
    owners = {mode: other_owners(path) for mode, path in builds.items()}
    baseline_mode = next(iter(builds))
    baseline = owners[baseline_mode]
    differences = {}
    for mode, values in owners.items():
        if values != baseline:
            differences[mode] = {
                "only_in_baseline": sorted(baseline - values),
                "only_in_mode": sorted(values - baseline),
            }
    return {
        "schema": "usu-c3-net80211-image-comparison/1",
        "sdkconfig_sha256": config_hashes,
        "non_net80211_owner_count": {mode: len(values) for mode, values in owners.items()},
        "config_identical": len(set(config_hashes.values())) == 1,
        "non_net80211_owners_identical": not differences,
        "differences": differences,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--build", action="append", required=True, metavar="MODE=DIR")
    parser.add_argument("--json", type=Path)
    args = parser.parse_args()
    builds = {}
    for row in args.build:
        mode, separator, path = row.partition("=")
        if not separator or mode in builds:
            parser.error(f"invalid or duplicate --build {row!r}")
        builds[mode] = Path(path)
    report = compare(builds)
    if args.json:
        args.json.parent.mkdir(parents=True, exist_ok=True)
        args.json.write_text(json.dumps(report, indent=2) + "\n")
    print(
        f"C3_NET80211 image comparison: sdkconfig identical={report['config_identical']}; "
        f"non-net80211 owners identical={report['non_net80211_owners_identical']}"
    )
    for mode, difference in report["differences"].items():
        print(f"  {mode}: -{len(difference['only_in_baseline'])} +{len(difference['only_in_mode'])}")
    return 0 if report["config_identical"] and report["non_net80211_owners_identical"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
