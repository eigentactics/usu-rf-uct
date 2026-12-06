#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Plan the selectable ESP32-C3 libnet80211 implementation.

The plan is the explicit boundary between the complete reconstructed C library and
the incrementally reconstructed Rust library.  Every graded libnet80211 body is
listed exactly once: as a Rust object whose receipt hash must be reproduced, or as
a C bridge body.  Data members are always supplied by the reconstructed C data
sources and are not included in the 1,222-body progress count.
"""

import argparse
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
ARCHIVE = "libnet80211.a"
RECONSTRUCTED_DATA_SOURCES = (
    "ieee80211_action_tables.c",
    "ieee80211_action_vendor_data.c",
    "ieee80211_api_data.c",
    "ieee80211_crypto_cipher_data.c",
    "ieee80211_debug_data.c",
    "ieee80211_ftm_data.c",
    "ieee80211_hostap_data.c",
    "ieee80211_ht_data.c",
    "ieee80211_ioctl_data.c",
    "ieee80211_nvs_data.c",
    "ieee80211_output_data.c",
    "ieee80211_scan_data.c",
    "ieee80211_sta_data.c",
    "ieee80211_supplicant_igtk_data.c",
    "ieee80211_timer_data.c",
    "wl_offchan_data.c",
)

# Retail defines these as weak fallbacks.  Its coarse .o members are pulled for
# other symbols, so the fallbacks are present even though weak references alone
# do not extract an archive member.  The reconstructed archive has one source
# (or Rust object) per body and must force the same fallbacks explicitly.  The
# other four retail weak bodies (adc2_wifi_{acquire,release},
# ftm_initiator_cleanup and ieee80211_ftm_attach) intentionally resolve to the
# strong ESP-IDF platform implementations audited by audit_c3_net80211.py.
REQUIRED_WEAK_FALLBACKS = (
    "add_mic_ie_bip",
    "cnx_node_leave",
    "cnx_node_remove",
    "create_new_bss_for_sa_query_failed_sta",
    "hostap_add_in_mac_list",
    "hostap_del_mac_info_from_list",
    "hostap_query_mac_in_list",
    "ieee80211_alloc_proberesp",
    "ieee80211_ap_sa_query_timeout",
    "ieee80211_ap_try_sa_query",
    "ieee80211_assoc_resp_construct",
    "ieee80211_beacon_construct",
    "ieee80211_free_beacon_eb",
    "ieee80211_is_bufferable_mmpdu",
    "ieee80211_pwrsave",
    "ieee80211_set_tim",
    "map_wifi_config_sae_pwe_to_supp",
    "net80211_softap_funcs_init",
    "wifi_assert",
)


def archive_name(entry):
    return Path(entry.get("archive", ARCHIVE)).name


def data_sources(root):
    sources = []
    for line in (root / "tools/data-members.txt").read_text().splitlines():
        if not line.startswith(ARCHIVE + " "):
            continue
        fields = line.split()
        if len(fields) != 4:
            raise ValueError(f"malformed data-members row: {line}")
        sources.append(fields[2])
    rate_helpers = "targets/esp32c3/baseline/main/rate_helpers/"
    sources.extend(rate_helpers + name for name in RECONSTRUCTED_DATA_SOURCES)
    return sorted(set(sources))


def make_plan(mode, root=ROOT, c_ledger=None, rust_ledger=None):
    if mode not in ("retail", "c", "rust"):
        raise ValueError(f"unknown C3_NET80211 mode: {mode}")
    root = Path(root)
    c_ledger = c_ledger or root / "ledger/esp32c3.json"
    rust_ledger = rust_ledger or root / "ledger/esp32c3-rust.json"
    c_entries = json.loads(Path(c_ledger).read_text())["entries"]
    rust_entries = json.loads(Path(rust_ledger).read_text())["entries"]
    bodies = {name: row for name, row in c_entries.items()
              if archive_name(row) == ARCHIVE}
    foreign_rust = sorted(set(rust_entries) - set(bodies))
    if foreign_rust:
        raise ValueError("Rust ledger contains non-libnet80211 bodies: " + ", ".join(foreign_rust))

    selected_rust = rust_entries if mode == "rust" else {}
    bridge = {} if mode == "retail" else {
        name: row for name, row in bodies.items() if name not in selected_rust
    }
    rust = {
        name: {
            "member": bodies[name]["member"],
            "object_sha256": row["object_sha256"],
        }
        for name, row in sorted(selected_rust.items())
    }
    bridge_rows = {
        name: {"member": row["member"], "source": row["source"]}
        for name, row in sorted(bridge.items())
    }
    sources = sorted({row["source"] for row in bridge.values()})
    missing = [source for source in sources + data_sources(root) if not (root / source).is_file()]
    if missing:
        raise ValueError("missing reconstructed source(s): " + ", ".join(missing))
    if mode != "retail" and len(bridge_rows) + len(rust) != len(bodies):
        raise ValueError("plan does not partition the C ledger")
    missing_weak = sorted(set(REQUIRED_WEAK_FALLBACKS) - set(bodies))
    if missing_weak:
        raise ValueError("weak fallback is absent from the C ledger: " + ", ".join(missing_weak))

    return {
        "schema": "usu-c3-net80211-plan/1",
        "selection": mode,
        "archive": ARCHIVE,
        "total_bodies": len(bodies),
        "rust_bodies": len(rust),
        "bridged_bodies": len(bridge_rows),
        "body_members": len({row["member"] for row in bodies.values()}),
        "rust": rust,
        "bridge": bridge_rows,
        "c_sources": sources,
        "data_sources": data_sources(root) if mode != "retail" else [],
        "required_weak_fallbacks": list(REQUIRED_WEAK_FALLBACKS) if mode != "retail" else [],
    }


def cmake_quote(value):
    return '"' + str(value).replace("\\", "/").replace('"', '\\"') + '"'


def render_cmake(plan, root=ROOT):
    root = Path(root)
    lines = [
        "# Generated by tools/c3_net80211.py; do not edit.",
        f"set(C3_NET80211_TOTAL_BODIES {plan['total_bodies']})",
        f"set(C3_NET80211_RUST_BODIES {plan['rust_bodies']})",
        f"set(C3_NET80211_BRIDGED_BODIES {plan['bridged_bodies']})",
        "set(C3_NET80211_C_SOURCES",
        *[f"    {cmake_quote(root / source)}" for source in plan["c_sources"]],
        ")",
        "set(C3_NET80211_DATA_SOURCES",
        *[f"    {cmake_quote(root / source)}" for source in plan["data_sources"]],
        ")",
        "set(C3_NET80211_RUST_OBJECTS",
        *[f"    {cmake_quote(name + '|' + row['object_sha256'])}"
          for name, row in plan["rust"].items()],
        ")",
        "set(C3_NET80211_REQUIRED_WEAK_FALLBACKS",
        *[f"    {cmake_quote(name)}" for name in plan["required_weak_fallbacks"]],
        ")",
        "",
    ]
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", required=True, choices=("retail", "c", "rust"))
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--json", type=Path)
    parser.add_argument("--cmake", type=Path)
    args = parser.parse_args()
    plan = make_plan(args.mode, args.root)
    if args.json:
        args.json.parent.mkdir(parents=True, exist_ok=True)
        args.json.write_text(json.dumps(plan, indent=2) + "\n")
    if args.cmake:
        args.cmake.parent.mkdir(parents=True, exist_ok=True)
        args.cmake.write_text(render_cmake(plan, args.root))
    if not args.json and not args.cmake:
        print(json.dumps(plan, indent=2))
    print(f"C3_NET80211={args.mode}: {plan['rust_bodies']} of {plan['total_bodies']} bodies in Rust; "
          f"{plan['bridged_bodies']} bridged from C")


if __name__ == "__main__":
    main()
