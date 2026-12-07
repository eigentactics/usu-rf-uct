#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Reduce a bench/app-ab/espnow_ab.py run to publishable evidence: counts, no addresses or logs.

    espnow_reduce.py RUN_DIR OUT_DIR --image NAME=PATH.bin ... [--label PAIR=DESCRIPTION ...]

Writes OUT_DIR/outcome.json: per run its round, pair, the .bin SHA-256 of both images (named by --image), the
phase set, whether it completed (with the error class if not), the `reinit` return codes, panics and boots, and
per phase: frames sent, send callbacks ok/failed/timed out, frames the other board received (unique), echoes
back, loss and median RTT. The boards' MAC addresses, serial paths and logs stay out.
"""
import argparse
import hashlib
import json
import statistics
from pathlib import Path


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run_dir", type=Path)
    ap.add_argument("out_dir", type=Path)
    ap.add_argument("--image", action="append", default=[], metavar="NAME=PATH")
    ap.add_argument("--label", action="append", default=[], metavar="PAIR=DESCRIPTION")
    args = ap.parse_args()
    names = {}
    for spec in args.image:
        name, path = spec.split("=", 1)
        names[str(Path(path).resolve())] = (name, sha(path))
    runs = []
    for path in sorted(args.run_dir.glob("r*-*/run.json")):
        r = json.loads(path.read_text())
        image = lambda p: names.get(str(Path(p).resolve()), (Path(p).name, sha(p) if Path(p).exists() else None))
        rec = {"round": int(path.parent.name.split("-")[0][1:]), "pair": r["pair"],
               "image_a": dict(zip(("name", "sha256"), image(r["image_a"]))),
               "image_b": dict(zip(("name", "sha256"), image(r["image_b"]))),
               "phase_set": r.get("phase_set", "default"), "ok": r.get("ok", False),
               "error_class": r["error"].split(":")[0] if r.get("error") else None,
               "reinit_a": r.get("reinit_a"), "panics": r.get("panics"), "boots": r.get("boots"), "phases": []}
        for p in r.get("phases", []):
            tx, rx, pong = p["tx"], p.get("rx", {}), p["pong"]
            rtts = p.get("rtt_us") or []
            rec["phases"].append({
                "phase": p["phase"], "kind": p["kind"], "enc": p["enc"], "count": p["count"], "len": p["len"],
                "interval_ms": p["interval_ms"], "sent": int(tx["sent"]), "cb_ok": int(tx["cb_ok"]),
                "cb_fail": int(tx["cb_fail"]), "cb_timeout": int(tx["cb_timeout"]),
                "received_unique": int(rx.get("uniq", 0)), "echoed": int(pong["got"]),
                "loss_pct": round(100 * (1 - int(rx.get("uniq", 0)) / p["count"]), 2),
                "rtt_p50_ms": round(statistics.median(rtts) / 1000, 2) if rtts else None})
        runs.append(rec)
    runs.sort(key=lambda x: (x["round"], x["pair"]))
    out = {"labels": dict(l.split("=", 1) for l in args.label), "runs": runs}
    args.out_dir.mkdir(parents=True, exist_ok=True)
    (args.out_dir / "outcome.json").write_text(json.dumps(out, indent=1) + "\n")
    for r in runs:
        print(r["round"], r["pair"], r["ok"], r["error_class"],
              [(p["phase"], p["cb_ok"], p["received_unique"], p["loss_pct"]) for p in r["phases"]])


if __name__ == "__main__":
    main()
