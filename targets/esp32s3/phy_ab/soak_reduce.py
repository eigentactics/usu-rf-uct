#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Reduce a phy_ab/run.sh soak to publishable evidence: outcomes and counts, no addresses or logs.

    soak_reduce.py RUN_DIR OUT_DIR [--label NAME=DESCRIPTION ...]

Writes OUT_DIR/outcome.json: per run its round, image name and .bin SHA-256, outcome, the HTTP load counts
(requests, ok, failures by error class), the idle probes (seconds, ok), disconnects, resets and panics, and an
ARP summary of the host capture (host.pcap, `--pcap arp`) from the start of the idle phase on:
  host_requests        the host's ARP requests for the board, as unicast (a neighbour-cache probe of a known
                       address) and broadcast (resolution after the probes went unanswered)
  first_reply_s        seconds from the host's first request to the board's first reply (None: no reply)
  missed_unicast       unicast probes the board did not answer (the host sends the next after 1 s; a run whose
                       probes all go unanswered falls back to broadcast, which this AP does not deliver to a
                       dozing station, retail included)
Plus per image: runs, failed runs, probes, the summed load failures. Board and host addresses, SSIDs, serial
paths and logs stay out. Needs tcpdump for the ARP summary.
"""
import argparse
import collections
import hashlib
import json
import re
import subprocess
from pathlib import Path

ARP = re.compile(r"^(\d+\.\d+) \S+ > ([0-9a-f:]+), ethertype ARP .*?length \d+: "
                 r"(Request who-has (\S+) tell ([^,\s]+)|Reply (\S+) is-at)")


def arp_summary(pcap, board_ip, since):
    if not pcap.exists():
        return None
    out = subprocess.run(["tcpdump", "-e", "-nn", "-tt", "-r", str(pcap)], capture_output=True, text=True).stdout
    unicast = broadcast = unanswered = 0
    first_request = first_reply = None
    for line in out.splitlines():
        m = ARP.match(line)
        if not m or float(m[1]) < since:
            continue
        t, dst = float(m[1]), m[2]
        if m[3].startswith("Request") and m[4] == board_ip and m[5] not in (board_ip, "0.0.0.0"):
            if first_reply is None:
                if dst == "ff:ff:ff:ff:ff:ff":
                    broadcast += 1
                else:
                    unicast += 1
                    unanswered += 1
                first_request = first_request if first_request is not None else t
        elif m[3].startswith("Reply") and m[6] == board_ip and first_request is not None and first_reply is None:
            first_reply = t
    return {"host_requests": {"unicast": unicast, "broadcast": broadcast},
            "first_reply_s": None if first_reply is None or first_request is None else round(first_reply - first_request, 2),
            "missed_unicast": max(0, unanswered - (1 if first_reply is not None and broadcast == 0 else 0))}


def error_class(text):
    m = re.search(r"\[Errno (\d+)\] ([^']+)", text)
    return f"errno {m[1]} {m[2].strip()}" if m else text.split(":")[0]


def reduce_run(path):
    r = json.loads((path / "run.json").read_text())
    load = {}
    for name, part in (r.get("load") or {}).items():
        if isinstance(part, dict) and "requests" in part:
            load[name] = {"requests": part["requests"], "ok": part.get("ok"),
                          "failures": dict(collections.Counter(error_class(f.get("error", "")) for f in part.get("failures", [])))}
    phases = {p["name"]: p for p in r.get("phases", [])}
    since = phases.get("idle", {}).get("wall_start", 0)
    serial = r.get("serial", {})
    return {"round": r["round"], "image": r["image"], "image_sha256": r["sha256"], "outcome": r["outcome"],
            "load": load,
            "idle_probes": [{"seconds": p["seconds"], "ok": p["ok"]} for p in r.get("idle_probes") or []],
            "disconnects": len(serial.get("disconnect_lines", [])), "resets": serial.get("resets"),
            "panics": len(serial.get("panics", [])),
            "arp_from_idle": arp_summary(path / "host.pcap", r.get("board_ip"), since)}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run_dir", type=Path)
    ap.add_argument("out_dir", type=Path)
    ap.add_argument("--label", action="append", default=[], metavar="NAME=DESCRIPTION")
    args = ap.parse_args()
    runs = [reduce_run(p) for p in sorted(args.run_dir.glob("*-r*-*")) if (p / "run.json").exists()]
    runs.sort(key=lambda x: (x["round"], x["image"]))
    images = {}
    for name in sorted({x["image"] for x in runs}):
        rs = [x for x in runs if x["image"] == name]
        images[name] = {"runs": len(rs), "failed": sum(x["outcome"] != "passed" for x in rs),
                        "image_sha256": sorted({x["image_sha256"] for x in rs}),
                        "probes": sum(len(x["idle_probes"]) for x in rs),
                        "probe_failures": sum(not p["ok"] for x in rs for p in x["idle_probes"]),
                        "load_failures": sum(sum(part["failures"].values()) for x in rs for part in x["load"].values()),
                        "runs_with_missed_unicast_arp": sum(bool(x["arp_from_idle"] and
                                                                 x["arp_from_idle"]["missed_unicast"])
                                                            for x in rs)}
    out = {"labels": dict(l.split("=", 1) for l in args.label), "images": images, "runs": runs}
    args.out_dir.mkdir(parents=True, exist_ok=True)
    (args.out_dir / "outcome.json").write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps(images, indent=1))


if __name__ == "__main__":
    main()
