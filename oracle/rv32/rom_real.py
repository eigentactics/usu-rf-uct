# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Opt-in ROM-real callees for verify.py (design: evidence/rom-real-01/README.md).

A target listed here (directly, or through its family) is graded twice:

  1. the normal pass, exactly as before: every callee stubbed, every existing
     comparison, the negative control and the branch-coverage check;
  2. a ROM-real pass over the same cases, on a second retail and a second
     candidate Machine, in which the listed callees run the real rev3 mask-ROM
     code (rom_image.py) instead of their stub's synthetic result. The two runs
     are compared like the normal pass (return, memory, call trace), plus the
     ROM's own DRAM window. Its branch edges are added to the coverage check.

Pass 2 only adds: a candidate must pass both. Every callee must be classified
executable in tools/rom-survey/rom_exec.json (pure compute: no MMIO, CSR,
indirect call or hardware subsystem in its reachable ROM code). C3_ROM_REAL=0
in the environment skips pass 2 (for measuring what it adds).

BINDS writes, before each case, the linked address of a fixture symbol into a
ROM pointer slot, the way the app's init code fills it on the chip.
"""
import json
import os
from pathlib import Path

ROM_EXEC = Path(__file__).resolve().parents[2] / "tools" / "rom-survey" / "rom_exec.json"

# family -> ROM callees run for real in every target of the family that links them.
ROM_REAL_FAMILIES = {
}

# target -> ROM callees run for real (in addition to its family's).
ROM_REAL = {
    # libgcc 64-bit division (wave42/wave24 model it in Python)
    "pm_get_tbtt_count": {"__udivdi3", "__umoddi3"},
    "pm_update_params": {"__umoddi3"},
    "pm_beacon_timestamp_statistic": {"__umoddi3"},
    "ftm_resp_get_burst_inst_delay": {"__umoddi3"},
    # libgcc soft-float (wave31/wave43 model it with Python floats)
    "pm_beacon_offset_check": {"__ltsf2", "__mulsf3"},
    "pm_beacon_offset_get_average": {"__divsf3", "__extendsfdf2", "__floatunsisf", "__muldf3", "__truncdfsf2"},
    "pm_beacon_offset_get_expect": {"__adddf3", "__divsf3", "__extendsfdf2", "__floatsisf", "__floatunsisf",
                                    "__gtsf2", "__ltsf2", "__muldf3", "__mulsf3", "__subsf3", "__truncdfsf2"},
    "phy_get_sig_phase": {"__divsf3", "__extendsfdf2", "__floatsisf"},
    # ROM Wi-Fi helpers that compute from their arguments and ROM .rodata/.data only
    "TRC_PER_IS_GOOD": {"rssi_margin"},
    "ppCalTxopDur": {"RC_GetCtsTime"},
    "rcUpdateRate": {"trc_calc_duration"},
    "rcUpdateTxDone": {"rcUpdateAckSnr"},
    "rcUpdateTxDoneAmpdu2": {"rcUpdateAckSnr"},
    "wDev_IndicateAmpdu": {"wdev_csi_len_align"},
    "wDev_ProcessRxSucData": {"wdev_csi_len_align"},
    "wDev_SnifferRxData": {"wdev_csi_len_align"},
    "sms4_decap": {"ieee80211_gettid"},
    "net80211_funcs_init": {"esp_net80211_rom_version_get"},
    "wdev_funcs_init": {"esp_pp_rom_version_get"},
    "coex_rom_osi_funcs_init": {"esp_coex_rom_version_get"},
    # ROM helpers that read the app's state through a ROM pointer slot (BINDS below)
    "hostap_input": {"wifi_get_macaddr"},
    "sta_recv_mgmt": {"wifi_get_macaddr"},
    "ieee80211_construct_action_vendor_spec": {"wifi_get_macaddr"},
    "public_send_action_ftm_resp": {"wifi_get_macaddr"},
    "scan_send_probe": {"wifi_get_macaddr"},
    "cnx_probe_rc": {"wifi_get_macaddr"},
    "send_ap_probe": {"wifi_get_macaddr"},
}

# target -> {ROM pointer slot: fixture symbol whose linked address it holds}
G_IC = {"g_ic_ptr": "g_ic"}
BINDS = {
    "hostap_input": G_IC, "sta_recv_mgmt": G_IC, "ieee80211_construct_action_vendor_spec": G_IC,
    "public_send_action_ftm_resp": G_IC, "scan_send_probe": G_IC,
    "cnx_probe_rc": G_IC, "send_ap_probe": G_IC,
}


def executable():
    table = json.loads(ROM_EXEC.read_text())["functions"]
    names = set()
    for name, entry in table.items():
        if entry["executable"]:
            names.add(name)
            names.update(entry.get("aliases", []))
    return names


def callees(name, family):
    return set(ROM_REAL_FAMILIES.get(family, ())) | set(ROM_REAL.get(name, ()))


def spec(name, family):
    """The rom_image.Spec for one target, or None when it does not opt in (or C3_ROM_REAL=0)."""
    chosen = callees(name, family)
    if not chosen or os.environ.get("C3_ROM_REAL", "1") == "0":
        return None
    bad = sorted(chosen - executable())
    if bad:
        raise ValueError(f"rom_real callees not classified executable in rom_exec.json: {bad}")
    import rom_image
    return rom_image.Spec(chosen, BINDS.get(name, {}))
