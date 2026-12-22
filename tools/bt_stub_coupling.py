#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""BT domain screen (i), input: which (body, stub callee) pairs may take an in-domain twin (bt-audit).

A twin replays a labelled case with its out-of-set stub results replaced by real ones. That is a real
callee outcome only when the callee has no side effect coupled to its result and reads no state the
case otherwise determines. Coordinator ruling 2026-12-22 ("BT domain screen", item 2) sets the
standard: a ROM-table callee may be treated as uncoupled only when a ROM read-set census shows it
reads no state the case otherwise determines (other stub results, globals the case sets, argument
memory) and stores through no argument pointer; without that census the call stays coupled.

The census is bt-slots' evidence/c3-snowball-08/libbtdm_app/slots/coupling.json (rev3 and rev101
decide; the printf ruling of 2026-12-22 applied). This tool copies its `uncoupled_pairs`, and the
commit and SHA-256 of the census, into oracle/rv32/btdm_stub_coupling.json. Every other pair stays
coupled. targets.py also refuses a twin for a callee called more than once in any run (the libmesh
in-loop rule, from btdm_stub_callers.json).

    python3 -B tools/bt_stub_coupling.py CENSUS.json --commit SHA --out oracle/rv32/btdm_stub_coupling.json
"""
import argparse
import hashlib
import json
from pathlib import Path


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("census", type=Path)
    ap.add_argument("--commit", required=True, help="the bt-slots commit the census comes from")
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    raw = a.census.read_bytes()
    census = json.loads(raw)
    if census.get("schema") != "bt-stub-coupling-census/1":
        raise SystemExit(f"{a.census}: not a bt-stub-coupling-census/1 file")
    pairs = sorted(p.split(" ", 1) for p in census["uncoupled_pairs"])
    for body, cb in pairs:
        verdict = census["pairs"].get(f"{body} {cb}", {}).get("verdict")
        if verdict != "uncoupled":
            raise SystemExit(f"{body} {cb}: listed uncoupled, but its pair verdict is {verdict!r}")
    out = {"about": __doc__.strip().splitlines()[0],
           "census": {"path": "evidence/c3-snowball-08/libbtdm_app/slots/coupling.json", "commit": a.commit,
                      "sha256": hashlib.sha256(raw).hexdigest(), "ruling": census.get("ruling")},
           "uncoupled_pairs": [[b, c] for b, c in pairs]}
    a.out.write_text(json.dumps(out, indent=1) + "\n")
    print(f"{len(pairs)} uncoupled pairs of {len(census['pairs'])}")


if __name__ == "__main__":
    main()
