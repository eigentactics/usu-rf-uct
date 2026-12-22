#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Build ../queue2.json: the second libnet80211 board queue (n80-queue2, 2026-12-22).

Scope: every libnet80211 ledger candidate (archive ce1d11b7) that dispositions.json does not dispose
of, after the board lane's pending rounds (claude/c3-reach at PENDING, read by SHA). Held bodies are
counted only; their names never appear in the output.

    python3 -B evidence/c3-snowball-08/libnet80211/queue2/build_queue2.py --held-names FILE

FILE is the coordinator's untracked held-name list (a JSON list of names). It is read to count and
exclude held bodies and to assert that no held name reaches queue2.json; it is never copied.

Classes (one per body):
  a   reachable with a public-API workload our rig can run; "scenario" names the queue scenario
  a-reached-pending  a committed board round on PENDING entered it from a real caller; only
      `reach_receipts.py promote` is left
  a-attribution  already entered on the board; the receipt needs a tool or ruling change, no new run
  b   needs a rig we do not have (rig-gap; written to dispositions.json when terminal)
  c   no-c3-caller / disabled-by-esp-idf / ROM-bound, with citation
  d   needs a crafted or injected frame (recorded as rig-gap "crafted frame")
  blocked  needs non-board work first (named), then a board route
  ruling   needs a coordinator ruling before any route is queued
Callers are the relocation census (tools/caller_census.py --archive libnet80211.a: every relocation
naming the body or its section, any section of any pinned C3 archive); call sites and gates were
read from the retail disassembly (objdump -dr, relocation- and anchor-aware), which is not committed.
"""
import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
EVID = HERE.parent

PENDING = {"claude/c3-reach": "b0ca6b13f8b56dd05b21ad4c5a0da56a8f0aeb11"}

ROUNDS_SINCE_TRIAGE = ["apiz5", "apiz6", "apiz7", "apiz7r", "apiz8", "m1", "m2", "m3", "apim4 (m4)",
                       "apiy2", "apip2"]

# Relocation census callers (caller_census.py, 2026-12-22 run at the base commit).
CENSUS = {
    "_cnx_start_connect_without_scan": ["cnx_sta_connect_cmd"],
    "cnx_owe_resync_data": ["cnx_choose_rc"],
    "cnx_sta_connect_led_timer_cb": ["cnx_sta_connect_cmd"],
    "esp_mesh_set_parent_candidate": ["libmesh.a:mesh_parent.o:esp_mesh_set_parent_candidate_config"],
    "esp_wifi_get_beacon_interval": ["libmesh.a:mesh_quick.o:esp_mesh_map_change_beacon_interval"],
    "esp_wifi_sta_get_negotiated_phymode_local": ["esp_wifi_sta_get_negotiated_phymode"],
    "esp_wifi_vnd_roots_set": ["libmesh.a:mesh_parent.o:mesh_nwk_add_conflict_roots",
                               "libmesh.a:mesh_parent.o:mesh_send_roots_fixed",
                               "libmesh.a:mesh_parent.o:mesh_send_roots_gone",
                               "libmesh.a:mesh_parent.o:mesh_send_roots_stop"],
    "get_wifi_internal_state": ["esp_wifi_mesh_tx"],
    "ieee80211_add_htcap_vendor": ["ieee80211_assoc_req_construct", "ieee80211_assoc_resp_construct"],
    "ieee80211_add_htinfo_vendor": ["ieee80211_assoc_resp_construct"],
    "ieee80211_add_ie_vendor_esp_manufacturer": ["ieee80211_alloc_proberesp", "ieee80211_assoc_req_construct",
                                                 "ieee80211_assoc_resp_construct", "ieee80211_beacon_construct",
                                                 "ieee80211_send_probereq"],
    "ieee80211_add_ie_vendor_esp_now": ["ieee80211_alloc_action_vendor_spec"],
    "ieee80211_add_supportedchannels": ["ieee80211_assoc_req_construct"],
    "ieee80211_amsdu_adjust_head": ["ieee80211_encap_amsdu"],
    "ieee80211_amsdu_encap_check": ["ieee80211_encap_amsdu"],
    "ieee80211_amsdu_length_check": ["ieee80211_encap_amsdu"],
    "ieee80211_decap1": ["ieee80211_decap_amsdu"],
    "ieee80211_decap_amsdu": ["hostap_input", "net80211_funcs_init", "sta_input"],
    "ieee80211_is_action_category_robust": ["add_mic_ie_bip", "hostap_recv_mgmt", "sta_bip_check", "sta_recv_mgmt"],
    "ieee80211_is_robust_mgmt_frm": ["wifi_send_mgmt_frame"],
    "ieee80211_output_pending_eb": ["ieee80211_output_process", "net80211_funcs_init"],
    "ieee80211_psq_drop_one_pkt": ["ieee80211_psq_is_buff_pkt"],
    "ieee80211_psq_find_max_bss": ["ieee80211_psq_is_buff_pkt"],
    "ieee80211_psq_send_one_pkt": ["ieee80211_psq_is_buff_pkt"],
    "ieee80211_psq_take_head": ["ieee80211_psq_drop_one_pkt", "ieee80211_psq_send_one_pkt"],
    "ieee80211_public_action_recv_mesh_awake": ["ieee80211_mesh_quick_init"],
    "ieee80211_scan_inter_chan": ["g_timer_info"],
    "ieee80211_search_node": ["ieee80211_amsdu_encap_check", "ieee80211_amsdu_send_check", "ieee80211_output_do",
                              "ieee80211_output_process", "net80211_funcs_init"],
    "scan_inter_channel_timeout": ["ieee80211_scan_attach"],
    "scan_owe_pref_chan": ["scan_prefer_chan"],
    "scan_set_max_offchan_duration": ["scan_set_default_params"],
    "wifi_mesh_parent_candidate_set_progress": ["esp_mesh_set_parent_candidate"],
    "wifi_mesh_roots_ie_set_progress": ["esp_wifi_vnd_roots_set"],
    "ieee80211_auth": ["g_timer_info"],
    "cnx_auth_timeout": ["cnx_auth_timeout_process", "sta_auth_sae"],
    "cnx_auth_timeout_process": ["ieee80211_auth"],
}

# Terminal dispositions this queue adds to ../dispositions.json (they stay listed here as class b).
NEW_DISPOSITIONS = {"ieee80211_add_supportedchannels": "rig-gap"}

# Promoted on PENDING by `promote` (README round apim4 there).
REACHED_PROMOTED_PENDING = {"apim4": ["ieee80211_auth", "cnx_auth_timeout", "cnx_auth_timeout_process"]}

# Entered from a real caller in a committed round on PENDING (coverage.json candidates_with_board_caller);
# promote has not run yet.
REACHED_UNPROMOTED = {
    "scan_set_max_offchan_duration": ("apiy2-20261222T002536", "scan_set_default_params"),
    "ieee80211_add_ie_vendor_esp_now": ("apiy2-20261222T002536", "ieee80211_alloc_action_vendor_spec"),
    "esp_wifi_sta_get_negotiated_phymode_local": ("apip2-20261222T003420", "wifi_ipc_process"),
}

sys.path.insert(0, str(HERE))
from queue2_data import BODIES, SCENARIOS, PREREQS  # noqa: E402  (the desk decisions, kept apart)


def git_json(ref, path):
    out = subprocess.run(["git", "show", f"{ref}:{path}"], capture_output=True, text=True, check=True, cwd=ROOT)
    return json.loads(out.stdout)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--held-names", type=Path, required=True)
    args = ap.parse_args()
    held = set(json.loads(args.held_names.read_text()))
    ledger = json.loads((ROOT / "ledger/esp32c3.json").read_text())["entries"]
    pend = git_json(PENDING["claude/c3-reach"], "ledger/esp32c3.json")["entries"]
    disp = json.loads((EVID / "dispositions.json").read_text())["bodies"]
    cand = sorted(k for k, v in ledger.items() if "archive" not in v and v.get("coverage") != "whole")
    open_ = [k for k in cand if k not in disp or k in NEW_DISPOSITIONS]
    assert all(disp[k]["disposition"] == v for k, v in NEW_DISPOSITIONS.items())
    held_open = [k for k in open_ if k in held]
    promoted = {k: r for r, ks in REACHED_PROMOTED_PENDING.items() for k in ks}
    assert all(pend[k]["coverage"] == "whole" for k in promoted), "pending ref no longer promotes them"
    rows, counts = {}, {}
    for key in open_:
        if key in held:
            continue
        row = {"member": ledger[key]["member"], "census_callers": CENSUS[key]}
        if key in promoted:
            row.update({"class": "reached-pending-merge", "round": promoted[key],
                        "cite": f"claude/c3-reach {PENDING['claude/c3-reach'][:8]} README round apim4"})
        elif key in REACHED_UNPROMOTED:
            rnd, caller = REACHED_UNPROMOTED[key]
            row.update({"class": "a-reached-pending", "round": rnd, "board_caller": caller,
                        "cite": f"claude/c3-reach {PENDING['claude/c3-reach'][:8]} "
                                f"evidence/c3-snowball-08/libnet80211/{rnd}/coverage.json",
                        "next": "reach_receipts.py promote (no board run)"})
        else:
            row.update(BODIES[key])
        rows[key] = row
        counts[row["class"]] = counts.get(row["class"], 0) + 1
    missing = set(BODIES) - set(rows)
    assert not missing, f"decided bodies no longer open: {sorted(missing)}"
    for s in SCENARIOS:
        for k in s["reaches"]:
            assert rows[k]["class"] in ("a",) and rows[k]["scenario"] == s["id"], (s["id"], k, rows[k])
    counts["held (count only)"] = len(held_open)
    out = {
        "schema": "c3-snowball-queue/1",
        "archive": "libnet80211.a (ce1d11b7...)",
        "date": "2026-12-22",
        "base": "origin/main at the commit that adds this file",
        "pending_refs": PENDING,
        "rounds_since_triage": ROUNDS_SINCE_TRIAGE,
        "ledger_candidates_on_base": len(cand),
        "open_after_dispositions": len(open_),
        "counts": dict(sorted(counts.items())),
        "scenarios": SCENARIOS,
        "prerequisites": PREREQS,
        "bodies": rows,
    }
    text = json.dumps(out, indent=1) + "\n"
    leaked = sorted(h for h in held if re.search(r"(?<![A-Za-z0-9_])" + re.escape(h) + r"(?![A-Za-z0-9_])", text))
    assert not leaked, f"{len(leaked)} held name(s) in output" + (f": {leaked}" if os.environ.get("Q2_SHOW_LEAKS") else "")
    (EVID / "queue2.json").write_text(text)
    print(json.dumps(out["counts"]), "of", len(open_), "open;", len(cand), "candidates")


if __name__ == "__main__":
    main()
