#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Compare the candidate-reach workload (C3_CANDIDATE_WORKLOADS) between retail and source.

The probe prints one deterministic "CAND ..." line per step (API return codes, booleans,
values both stacks must agree on) and "CANDINFO ..." lines for RF-dependent counts. Both
images must print the same CAND lines in the same order and finish the STA block (and the
SoftAP block when the SoftAP client ran).

    python3 -B tools/verify-candidate-workloads.py RETAIL.log SOURCE.log [--json OUT]
"""
import argparse
import json
import sys
from pathlib import Path


def cand_lines(path):
    lines = Path(path).read_bytes().decode(errors="replace").splitlines()
    cand = [line for line in lines if line.startswith("CAND ")]
    info = [line for line in lines if line.startswith("CANDINFO ")]
    softap = any(line.startswith("RATE softap client passed") for line in lines)
    return cand, info, softap


def compare(retail, source):
    (r_cand, r_info, r_softap), (s_cand, s_info, s_softap) = cand_lines(retail), cand_lines(source)
    problems = []
    for name, cand, softap in (("retail", r_cand, r_softap), ("source", s_cand, s_softap)):
        if "CAND sta workloads passed" not in cand:
            problems.append(f"{name}: STA candidate block did not finish")
        if softap and "CAND ap workloads passed" not in cand:
            problems.append(f"{name}: SoftAP candidate block did not finish")
    # The candidate-02 block (C3_CANDIDATE2_WORKLOADS) must finish in both images once either ran it.
    if any(line.startswith("CAND cand2 ") for line in r_cand + s_cand):
        for name, cand in (("retail", r_cand), ("source", s_cand)):
            if "CAND cand2 sta workloads passed" not in cand:
                problems.append(f"{name}: candidate-02 STA block did not finish")
    # Likewise the candidate-03 block (C3_CANDIDATE3_WORKLOADS).
    if any(line.startswith("CAND cand3 ") for line in r_cand + s_cand):
        for name, cand in (("retail", r_cand), ("source", s_cand)):
            if "CAND cand3 sta workloads passed" not in cand:
                problems.append(f"{name}: candidate-03 STA block did not finish")
    # Likewise the C3 reach block (C3_REACH_WORKLOADS).
    if any(line.startswith("CAND reach ") for line in r_cand + s_cand):
        for name, cand in (("retail", r_cand), ("source", s_cand)):
            if "CAND reach sta workloads passed" not in cand:
                problems.append(f"{name}: reach STA block did not finish")
    if r_cand != s_cand:
        for i, (a, b) in enumerate(zip(r_cand, s_cand)):
            if a != b:
                problems.append(f"first difference at CAND line {i}: retail {a!r} source {b!r}")
                break
        else:
            problems.append(f"CAND line counts differ: retail {len(r_cand)} source {len(s_cand)}")
    return dict(retail=str(retail), source=str(source), cand_lines=len(r_cand), matching=r_cand == s_cand,
                retail_info=r_info, source_info=s_info, problems=problems)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("retail", type=Path)
    parser.add_argument("source", type=Path)
    parser.add_argument("--json", type=Path)
    args = parser.parse_args()
    report = compare(args.retail, args.source)
    if args.json:
        args.json.write_text(json.dumps(report, indent=1) + "\n")
    if report["problems"]:
        print("candidate workloads differ: " + "; ".join(report["problems"]), file=sys.stderr)
        return 1
    print(f"candidate workloads match: {report['cand_lines']} CAND lines")
    return 0


if __name__ == "__main__":
    sys.exit(main())
