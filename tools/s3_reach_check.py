#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Tier 1: the ESP32-S3 reach invariant.  A `whole` S3 ledger entry rests on published board evidence:

  * it names a reach receipt that exists (tools/reach-receipts/esp32s3/), for its own key and body;
  * the receipt's source_sha256 is the ledger entry's (the graded bytes are the bytes that ran);
  * every evidence path an observation cites exists in this tree, under evidence/;
  * each observation's image_sha256 is an image of that phase's run.json, and that image ran in a round whose
    outcome was "passed" and in which the retail image also passed (the pairing);
  * the observation's caller and call site are in that phase's coverage.json for the key;
and no receipt is left without a whole entry, and no `whole` entry lacks one.  Exit status 1 on any problem.

    python3 -B tools/s3_reach_check.py
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCHEMA = "esp32s3-reach-receipt/1"
BODY = ("archive", "archive_sha256", "member", "section", "offset")


def problems(root=ROOT, ledger=None):
    root = Path(root)
    ledger = ledger if ledger is not None else json.loads((root / "ledger/esp32s3.json").read_text())
    out, referenced = [], set()
    directory = root / "tools/reach-receipts/esp32s3"
    for key, entry in sorted(ledger["entries"].items()):
        if entry.get("coverage") != "whole":
            if entry.get("reach_receipt"):
                out.append(f"{key}: not whole but names a reach receipt")
            continue
        path = entry.get("reach_receipt")
        if not path or not (root / path).is_file() or Path(path).parent != Path("tools/reach-receipts/esp32s3"):
            out.append(f"{key}: whole without a receipt in tools/reach-receipts/esp32s3/")
            continue
        referenced.add(Path(path).name)
        receipt = json.loads((root / path).read_text())
        if receipt.get("schema") != SCHEMA or receipt.get("ledger_key") != key:
            out.append(f"{key}: receipt schema or key")
        if receipt.get("body") != {k: entry[k] for k in BODY}:
            out.append(f"{key}: receipt body differs from the ledger entry")
        if receipt.get("source_sha256") != entry.get("source_sha256"):
            out.append(f"{key}: receipt source_sha256 is not the ledger's (the graded bytes are not the bytes that ran)")
        observations = receipt.get("observations") or []
        if not observations:
            out.append(f"{key}: no observation")
        for i, obs in enumerate(observations):
            evidence = obs.get("evidence") or ""
            if not evidence.startswith("evidence/") or not (root / evidence).is_file():
                out.append(f"{key}: observation {i}: evidence {evidence!r} is not in the tree")
                continue
            phase = (root / evidence).parent
            run = json.loads((phase / "run.json").read_text()) if (phase / "run.json").is_file() else {}
            image = next((name for name, sha in run.get("images", {}).items() if sha == obs.get("image_sha256")), None)
            if image is None:
                out.append(f"{key}: observation {i}: image {str(obs.get('image_sha256'))[:16]} is not in {phase.name}/run.json")
                continue
            rounds = {}
            for row in run.get("rounds", []):
                rounds.setdefault(row["round"], {})[row["image"]] = row["outcome"]
            if not any(r.get(image) == "passed" and r.get("retail") == "passed" for r in rounds.values()):
                out.append(f"{key}: observation {i}: no round where {image} and retail both passed")
            coverage = json.loads((phase / "coverage.json").read_text()) if (phase / "coverage.json").is_file() else {}
            seen = {(c["caller"], c["site"]) for c in coverage.get("reached", {}).get(key, [])}
            caller = obs.get("caller")
            if (caller, obs.get("site")) not in seen and not (caller == obs.get("site") and any(s == caller for _, s in seen)):
                out.append(f"{key}: observation {i}: caller/site not in {phase.name}/coverage.json")
    if directory.is_dir():
        for file in sorted(directory.glob("*.json")):
            if file.name not in referenced:
                out.append(f"{file.name}: receipt without a whole entry")
    return out


def main():
    found = problems()
    for line in found[:60]:
        print("  " + line)
    ledger = json.loads((ROOT / "ledger/esp32s3.json").read_text())
    whole = sum(e.get("coverage") == "whole" for e in ledger["entries"].values())
    print(f"S3 reach invariant: {len(found)} problem(s); {whole} whole entries")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
