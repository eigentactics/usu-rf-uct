#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Reduce a smartconfig-station round (bench/app-ab/sc_round.py; C3 snowball 06,
evidence/c3-snowball-06) to the files tools/reach_receipts.py collects: outcome.json and run.json,
next to the coverage.json that tools/coverage_report.py makes from the instrumented image's serial log.

    sc_round_reduce.py ROUND_DIR --order retail ours cov --source cov --output DIR

Each image passes when sc_round.py says so: every phase of the plan finished, each credential
phase received the rig's SSID and passphrase, joined the AP, got its IP and sent the smartconfig ACK,
and the timeout phase received none. The pass list is each image's phase results in order
(kind, sender, creds, creds_ok, got_ip, ack, stop); the guard counters are listed separately and
any refusal fails the round (a refused channel switch would cut a path short). pass_markers_match is
true only when every image printed the same list. Nothing identifying the rig (SSID, BSSID, MACs,
IPs, host names) is copied.

The workload description in run.json names the radio guard and how the frames were made:
ToDS frames injected from a locally administered phone address, and FromDS frames injected as
synthetic copies of our own AP's relay (no real AP relayed them).
"""
import argparse
import json
from pathlib import Path

KEEP = ("creds", "creds_ok", "got_ip", "ack", "stop")
GUARD = ("country 01, channels 1-6, manual policy; esp_wifi_set_channel wrapped to refuse a primary "
         "channel above 6; esp_wifi_promiscuous_scan_start wrapped to a passive 120 ms scan on channel "
         "bitmap 0x7E (1-6); identical in every image")
FRAMES = {"inj": "ToDS QoS data frames injected from a locally administered phone address to the rig AP's BSSID",
          "rel": "FromDS QoS data frames injected as synthetic copies of the rig AP's relay (transmitter = the "
                 "rig AP's own BSSID, SA = the phone address); no real AP relayed them",
          "relb": "FromDS QoS data frames injected as a second locally administered BSSID of ours, plus injected "
                  "beacons for it (DS Parameter Set naming channel 5) from just before the board's scan; "
                  "all on the rig AP's channel; no real AP",
          "": "UDP broadcasts out the rig AP"}


def phase_list(record):
    out = []
    for p in record["phases"]:
        fields = dict(f.split("=", 1) for f in (p.get("done") or "").split() if "=" in f)
        out.append({"kind": p["kind"], "sender": p["sender"], **{k: fields.get(k) for k in KEEP}})
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("round_dir", type=Path)
    ap.add_argument("--order", nargs="+", required=True)
    ap.add_argument("--source", required=True)
    ap.add_argument("--output", type=Path, required=True)
    args = ap.parse_args(argv)
    rnd = json.loads((args.round_dir / "round.json").read_text())
    scenarios, images, lists, refusals = {}, {}, {}, {}
    for name in args.order:
        rec = rnd["images"][name]
        lists[name] = phase_list(rec)
        refusals[name] = rec["guard_refusals"]
        label = "source" if name == args.source else name
        images[label] = rec["sha256"]
        ok = rec["passed"] and rec["guard_refusals"] == 0
        scenarios[label] = {"outcome": "passed" if ok else "failed", "pass": lists[name],
                            "guard_refusals": rec["guard_refusals"]}
    match = len({json.dumps(v) for v in lists.values()}) == 1 and bool(next(iter(lists.values())))
    if not match:
        scenarios["source"]["outcome"] = "failed"
    order = ["source" if n == args.source else n for n in args.order]
    senders = rnd["senders"]
    plan = "".join(p["kind"] for p in next(iter(lists.values())))
    frames = sorted({FRAMES[s.partition("-")[2]] for s in senders if s != "none"})
    args.output.mkdir(parents=True, exist_ok=True)
    (args.output / "outcome.json").write_text(json.dumps(
        {"order": order, "pass_markers_match": match, "rig_error": None, "scenarios": scenarios}, indent=1,
        sort_keys=True) + "\n")
    (args.output / "run.json").write_text(json.dumps(
        {"schema": "c3-reach-run/1", "ble_peer": None, "channel": rnd["channel"], "images": images,
         "security": rnd["security"], "softap_client": False,
         "workload": {"app": "bench/app-ab/apps/smartconfig-station", "plan": "".join(p["kind"] for p in
                                                                                       next(iter(lists.values()))),
                      "senders": senders, "phase_s": rnd["phase_s"], "radio_guard": GUARD, "frames": frames,
                      "smartconfig_log": ("on in 'l' phases (enable_log); the serial log was redacted on the rig "
                                          "before it was written" if "l" in plan else "off"),
                      "ap_tx_power_dbm": rnd.get("ap_tx_power", {}).get("set_dbm"),
                      "board_tx_power": "CONFIG_ESP_PHY_MAX_WIFI_TX_POWER=10, esp_wifi_set_max_tx_power(40)"},
         "workload_flags": ["smartconfig", "radio-guard-ch1-6"] + sorted({f"sender-{s}" for s in senders})},
        indent=1, sort_keys=True) + "\n")
    print(f"{args.output}: " + ", ".join(f"{k} {v['outcome']}" for k, v in scenarios.items()) +
          f"; phase lists match: {match} ({len(next(iter(lists.values())))} phases); refusals {refusals}")
    return 0 if match and all(v["outcome"] == "passed" for v in scenarios.values()) else 1


if __name__ == "__main__":
    raise SystemExit(main())
