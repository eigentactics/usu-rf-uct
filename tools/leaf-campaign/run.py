#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Process blind leaf packets, grading each before the next dispatch."""
import argparse
import fcntl
import hashlib
import json
from pathlib import Path
import subprocess
import sys

from packet import CATEGORY, DIGEST, TARGETS

HERE = Path(__file__).resolve().parent
ANALYSIS = HERE.parent
sys.path.insert(0, str(ANALYSIS))
from live_activity import activity
from record_sol_attempt import record
from sol_campaign import Campaign


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("campaign", type=Path, help="folder initialized by tools/sol_campaign.py")
    parser.add_argument("--verifier-python", type=Path, default=Path(sys.executable), help="Python with the verifier dependencies")
    args = parser.parse_args()
    folder = args.campaign.resolve()
    campaign = Campaign(folder)
    subprocess.run([args.verifier_python, "-B", "-c", "import elftools, unicorn"], check=True)
    # A second scheduler must observe the latest grade before sending more in this family.
    with (folder / "leaf-queue.lock").open("a") as lock, activity(
            "worker", folder.name + "-leaf", CATEGORY, "Checking queue") as update:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        for name, (member, *_) in TARGETS.items():
            update("Preparing packet", name)
            run = folder / name
            published = ANALYSIS / "fixtures" / folder.name / (name + ".json")
            body = [DIGEST, member, ".text." + name, 0]
            if published.exists():
                saved = json.loads(published.read_bytes())
                if saved["body"] != body:
                    raise ValueError(f"published identity differs for {name}")
                if not (run / "generation.json").is_file():
                    raise ValueError(f"campaign name already used by archived results for {name}")
                record(run, name, body, saved["outcome"], saved["verification"])
                continue
            packet = folder / "packets" / (name + ".txt")
            packet.parent.mkdir(exist_ok=True)
            prompt = subprocess.check_output([sys.executable, "-B", HERE / "packet.py", name])
            if packet.exists() and packet.read_bytes() != prompt:
                raise ValueError(f"packet changed for {name}")
            packet.write_bytes(prompt)
            command = [sys.executable, "-B", ANALYSIS / "request-sol-candidate.py", packet, run,
                       "--campaign", folder, "--max-usd", str(campaign.limit), "--category", CATEGORY]
            if run.exists():
                if not (run / "response.json").exists():
                    raise SystemExit(f"inspect incomplete or blocked run {run}")
                command.append("--resume")
            update("Recovering response" if run.exists() else "Generating candidate", name)
            dispatch = subprocess.run(command)
            if not (run / "generation.json").is_file():
                raise SystemExit(dispatch.returncode or 1)
            generation = json.loads((run / "generation.json").read_bytes())
            if generation["packet_sha256"] != hashlib.sha256(prompt).hexdigest():
                raise ValueError(f"generation packet differs for {name}")
            outcome = "generation_failure"
            details = {"status": generation["status"]}
            if generation["status"] in ("dispatching", "dispatch_error"):
                record(run, name, body, "infrastructure_failure", details)
                raise SystemExit(f"unsettled dispatch {run}, inspect budget before continuing")
            if generation["status"] == "undispatched":
                raise SystemExit(generation["reason"])
            if dispatch.returncode == 0:
                update("Verifying candidate", name)
                verdict = run / "differential.json"
                check = subprocess.run([args.verifier_python, "-B", HERE / "verify.py", name,
                                        run / "candidate.c", "--receipt", verdict])
                outcomes = {0: "accepted", 20: "compile_failure", 21: "link_failure", 22: "behavior_failure"}
                if check.returncode not in outcomes or not verdict.exists():
                    raise SystemExit(f"verifier infrastructure failed for {name}; resume from the saved submission")
                outcome, details = outcomes[check.returncode], json.loads(verdict.read_bytes())
            elif not (run / "response.json").is_file():
                raise SystemExit(f"no saved response in {run}")
            print(record(run, name, body, outcome, details), flush=True)
    print(json.dumps(campaign.status(), indent=2))


if __name__ == "__main__":
    main()
