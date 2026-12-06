#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Prove the final image uses exactly the selected ESP32-C3 libnet80211.

The body ledger supplies the complete 1,222-function namespace.  For every one
of those bodies present in the final ELF, this audit resolves its input section
through the linker map and requires the selected retail, reconstructed C, or
Rust/C-bridge archive.  Non-retail modes additionally reject any surviving
input section from ESP-IDF's retail libnet80211 archive.
"""

import argparse
import json
import os
from pathlib import Path
import runpy
import subprocess


ROOT = Path(__file__).resolve().parent.parent
SELECTOR = runpy.run_path(str(ROOT / "tools/c3_net80211.py"), run_name="c3_net80211_audit_plan")
OWNERS = runpy.run_path(str(ROOT / "tools/link_owners.py"), run_name="c3_net80211_audit_owners")
# ESP-IDF deliberately supplies strong platform implementations for these weak
# libnet80211 defaults in the retail image too.  Keep the five collisions named
# and owner-bound rather than treating arbitrary non-selected owners as valid.
PLATFORM_OVERRIDES = {
    "offchan_in_progress": "libpp.a(lmac.o)",
    "ftm_initiator_cleanup": "libesp_wifi.a(wifi_init.c.obj)",
    "ieee80211_ftm_attach": "libesp_wifi.a(wifi_init.c.obj)",
    "adc2_wifi_acquire": "libesp_hw_support.a(adc_share_hw_ctrl.c.obj)",
    "adc2_wifi_release": "libesp_hw_support.a(adc_share_hw_ctrl.c.obj)",
}
PANIC_MARKERS = ("panic", "unwrap_failed", "slice_index_fail", "bounds_check")


def tool(name):
    return os.environ.get("C3_TOOL_PREFIX", "riscv32-esp-elf-") + name


def defined_symbols(elf):
    text, data = {}, {}
    output = subprocess.check_output([tool("nm"), "--defined-only", str(elf)], text=True)
    for line in output.splitlines():
        fields = line.split()
        if len(fields) != 3:
            continue
        address, kind, name = fields
        if kind in "TtWw":
            text.setdefault(name, int(address, 16))
        elif kind in "BbDdRrSsGgVvCc":
            data.setdefault(name, int(address, 16))
    return text, data


def panic_symbols(archive):
    """Return any defined or undefined archive symbol naming Rust panic machinery."""
    output = subprocess.check_output([tool("nm"), "-a", str(archive)], text=True)
    names = {line.split()[-1] for line in output.splitlines() if len(line.split()) >= 2}
    return sorted(name for name in names if any(marker in name.lower() for marker in PANIC_MARKERS))


def audit(mode, map_text, text_symbols, data_symbols, plan, ledger, panic_references=()):
    ranges = OWNERS["map_ranges"](map_text)
    starts = [row[0] for row in ranges]
    owner = lambda address: OWNERS["owner"](ranges, starts, address)
    selected = f"c3-net80211/libnet80211_{mode}.a("
    retail_marker = "/lib/esp32c3/libnet80211.a("
    body_entries = {
        name: row for name, row in ledger["entries"].items()
        if Path(row.get("archive", "libnet80211.a")).name == "libnet80211.a"
    }
    linked = {}
    wrong = []
    platform_overrides = []
    rust_linked = bridge_linked = 0
    if mode != "retail":
        for name in plan.get("required_weak_fallbacks", []):
            if name not in text_symbols:
                wrong.append((name, "(required weak fallback is not linked)"))
    for name in body_entries:
        if name not in text_symbols:
            continue
        source = owner(text_symbols[name])
        linked[name] = source
        if mode == "retail":
            valid = source is not None and retail_marker in source
        else:
            valid = source is not None and selected in source
        if not valid:
            expected_override = PLATFORM_OVERRIDES.get(name)
            if source is not None and expected_override and expected_override in source:
                platform_overrides.append((name, source))
                continue
            wrong.append((name, source or "(unknown)"))
            continue
        if mode == "rust" and name in plan["rust"]:
            rust_linked += 1
            if not source.endswith(f"({name}.o)"):
                wrong.append((name, source + " (not the receipt-bound Rust object)"))
        elif mode != "retail":
            bridge_linked += 1

    data_linked = 0
    for key, row in ledger.get("data_entries", {}).items():
        if Path(row.get("archive", "")).name != "libnet80211.a":
            continue
        name = key.split("::")[-1]
        if name not in data_symbols:
            continue
        data_linked += 1
        source = owner(data_symbols[name])
        valid = (source is not None and
                 ((mode == "retail" and retail_marker in source) or
                  (mode != "retail" and selected in source)))
        if not valid:
            wrong.append((name, source or "(unknown)"))

    retail_sections = []
    if mode != "retail":
        retail_sections = sorted({line.strip() for line in map_text.splitlines()
                                  if retail_marker in line})
    return {
        "schema": "usu-c3-net80211-ownership/1",
        "selection": mode,
        "total_bodies": plan["total_bodies"],
        "planned_rust_bodies": plan["rust_bodies"],
        "planned_bridged_bodies": plan["bridged_bodies"],
        "linked_bodies": len(linked),
        "linked_rust_bodies": rust_linked,
        "linked_bridged_bodies": bridge_linked,
        "linked_data_rows": data_linked,
        "platform_overrides": platform_overrides,
        "wrong_owners": wrong,
        "retail_sections": retail_sections,
        "panic_symbols": list(panic_references),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("build", type=Path)
    parser.add_argument("--mode", required=True, choices=("retail", "c", "rust"))
    parser.add_argument("--json", type=Path)
    args = parser.parse_args()
    map_text = (args.build / "c3_diagnostic.map").read_text()
    text_symbols, data_symbols = defined_symbols(args.build / "c3_diagnostic.elf")
    plan = SELECTOR["make_plan"](args.mode)
    ledger = json.loads((ROOT / "ledger/esp32c3.json").read_text())
    report = audit(args.mode, map_text, text_symbols, data_symbols, plan, ledger)
    if args.mode == "rust":
        archive = args.build / "c3-net80211/libnet80211_rust.a"
        report["panic_symbols"] = panic_symbols(archive)
    if args.json:
        args.json.parent.mkdir(parents=True, exist_ok=True)
        args.json.write_text(json.dumps(report, indent=2) + "\n")
    print(
        f"C3_NET80211={args.mode}: {report['linked_bodies']}/{report['total_bodies']} bodies linked; "
        f"{report['linked_rust_bodies']} Rust, {report['linked_bridged_bodies']} C bridge; "
        f"{len(report['platform_overrides'])} platform overrides; "
        f"{len(report['wrong_owners'])} wrong owners, "
        f"{len(report['retail_sections'])} retail sections, "
        f"{len(report['panic_symbols'])} panic symbols"
    )
    for name, source in report["wrong_owners"][:20]:
        print(f"  OWNER {name}: {source}")
    for source in report["retail_sections"][:20]:
        print(f"  RETAIL {source}")
    for name in report["panic_symbols"][:20]:
        print(f"  PANIC {name}")
    return 1 if (report["wrong_owners"] or report["retail_sections"] or
                 report["panic_symbols"]) else 0


if __name__ == "__main__":
    raise SystemExit(main())
