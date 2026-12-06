#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Preflight the prepared S3 targets and write ready.json, the S3 form of
oracle/rv32/queue.py.

Skips bodies that are in the S3 ledger (reviewed) or the S3 attempt log (attempted), preflights the
rest on the pinned retail body, and writes for each a receipt, a blind packet with its digest, and a
ready.json row
  {function, member, body=[archive_sha256, member, section, offset], family, cases, packet,
   packet_sha256, linked_references, preflight}
Bodies whose only attempt is coordinator smoke source are listed under "smoke" (they are still
unattempted by a worker); --include-smoke keeps them in "ready" as well.

linked_references: no S3 application ELF is pinned yet, so the callers are the bodies of the pinned
S3 archives that refer to the target: kind "direct" for a call (call8, or l32r + callx8 under
-mlongcalls), "address" for a literal that only takes its address.

Usage: ready.py --output DIR [--family NAME] [--jobs N] [--include-smoke]
"""
if __package__ in (None, ""):
    import sys
    from pathlib import Path
    _here = Path(__file__).resolve().parent
    sys.path[:] = [p for p in sys.path if Path(p or ".").resolve() != _here]
    sys.path.insert(0, str(_here.parent))
    __package__ = "oracle"

import argparse
import functools
import json
import os
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
from pathlib import Path
from time import monotonic

from . import catalog, ledger, objfile, packet, verify
from .targets import TARGETS


@functools.lru_cache(maxsize=None)
def references():
    """{(archive of the callee's definition or None, callee name): {(caller, archive, member, kind)}}
    over every body of the pinned archives."""
    found = {}
    by_place = {(b["archive"], b["member"], b["section"], b["offset"]): b["names"][0] for b in catalog.load()["bodies"]}
    for archive in catalog.PINNED_ARCHIVES:
        table = catalog.members(archive)
        for body in catalog.load()["bodies"]:
            if body["archive"] != archive:
                continue
            obj = table[body["member"]]
            section = obj.section(body["section"])
            relocs = obj.relocs(section)
            pool = {r.offset: r for r in relocs if r.type == objfile.R_XTENSA_32}
            expanded = {r.offset for r in relocs if r.type == objfile.R_XTENSA_ASM_EXPAND}
            direct = {r.offset: r for r in relocs if r.type == objfile.R_XTENSA_SLOT0_OP and r.symbol.type == objfile.STT_FUNC}

            def add(symbol, addend, kind):
                if symbol.type == objfile.STT_SECTION:
                    name = by_place.get((archive, body["member"], symbol.name, addend))
                else:
                    name = symbol.name
                if name and name not in body["names"]:
                    found.setdefault(name, set()).add((body["names"][0], archive, body["member"], kind))
            for instruction in catalog.instructions(body):
                if instruction.name == "l32r" and instruction.ops[1] in pool:
                    reloc = pool[instruction.ops[1]]
                    word = int.from_bytes(section.data[instruction.ops[1]:instruction.ops[1] + 4], "little")
                    add(reloc.symbol, word + reloc.addend, "direct" if instruction.pc in expanded else "address")
                elif instruction.name in ("call8", "call0", "call4", "call12") and instruction.pc in direct:
                    add(direct[instruction.pc].symbol, 0, "direct")
    return found


def references_for(spec):
    rows = set()
    for name in spec.body["names"]:
        rows |= references().get(name, set())
    return [dict(caller=caller, archive=archive, member=member, kind=kind) for caller, archive, member, kind in sorted(rows)]


def _preflight(name):
    code, receipt = verify.run(name)
    return name, code, receipt


def reviewed_bodies(book):
    """({body identity: (name, entry)} of the entries that count, the same of the revoked ones).  A revoked entry
    does not make its body reviewed (ledger.is_revoked)."""
    def bodies(entries):
        return {tuple(catalog.identity(catalog.body(r["archive"], r["member"], r["section"], r["offset"]))): (name, r)
                for name, r in entries.items()}
    return bodies(ledger.counted(book)), bodies(ledger.revoked(book))


def attempted_bodies(rows):
    """{body identity: [attempt rows]}.  A REGRADE row is evidence about an attempt, not another attempt."""
    attempted = {}
    for row in rows:
        if not ledger.is_regrade(row):
            attempted.setdefault(tuple(row["body"]), []).append(row)
    return attempted


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--output", type=Path, required=True, help="write preflight receipts, packets and ready.json here")
    parser.add_argument("--family", action="append", help="only these families")
    parser.add_argument("--jobs", type=int, default=min(8, os.cpu_count() or 1))
    parser.add_argument("--include-smoke", action="store_true")
    args = parser.parse_args()
    from .families import phy_auto
    if phy_auto.STALE and not os.environ.get("S3_ORACLE_RECHECKED"):    # the catalog changed since these fixtures were prepared
        os.environ["S3_ORACLE_RECHECKED"] = "1"
        from . import phy_prepare
        kept, reopened = phy_prepare.recheck()
        print(f"catalog changed: {len(kept)} libphy fixtures rechecked and kept, {len(reopened)} REOPENED", flush=True)
        for name, reason in sorted(reopened.items()):
            print(f"  {name}: {reason[:300]}", flush=True)
        os.execv(sys.executable, [sys.executable, "-B"] + sys.argv)
    args.output.mkdir(parents=True, exist_ok=True)
    packets = args.output / "packets"
    packets.mkdir(exist_ok=True)
    start = monotonic()
    book = ledger.load()
    ledger.check(book)
    reviewed, revoked = reviewed_bodies(book)
    attempted = attempted_bodies(ledger.attempts())
    todo, skipped, smoke, gone = [], [], [], []
    for name, spec in TARGETS.items():
        if args.family and spec.family not in args.family:
            continue
        identity = tuple(catalog.identity(spec.body))
        rows = attempted.get(identity, [])
        if identity in revoked:            # its only entry was rejected on regrade: not reviewed, not ready, listed apart
            gone.append(dict(function=name, body=list(identity), regrade=revoked[identity][1]["revoked"]["regrade"]))
            continue
        # neither a coordinator smoke source nor a C3 reconstruction graded for the record is a worker's attempt
        only_smoke = bool(rows) and all(row.get("cohort") in ("coordinator-smoke", "c3-source") for row in rows) and (
            identity not in reviewed or reviewed[identity][1]["source_kind"] == "coordinator-smoke")
        if only_smoke:
            smoke.append(dict(function=name, body=list(identity), outcomes=sorted({row["outcome"] for row in rows}),
                              evidence=sorted({row["evidence"] for row in rows})))
            if not args.include_smoke:
                continue
        elif identity in reviewed or rows:
            skipped.append(name)
            continue
        todo.append(name)
    ready, errors, unvalidated, awaiting = [], [], [], []
    with ProcessPoolExecutor(max_workers=max(1, args.jobs)) as pool:
        for name, code, receipt in pool.map(_preflight, todo):
            path = args.output / f"{name}.json"
            path.write_text(json.dumps(receipt, indent=2) + "\n")
            if code:
                errors.append(name)
                continue
            spec = TARGETS[name]
            validated, detail = receipt["fixture_validated"], receipt["fixture_validation"]
            line = ("validated by " + ", ".join(sorted({row["kind"] for row in detail}))) if validated else "NOT VALIDATED: " + detail
            content = packet.render(spec, None if validated else line).encode()      # blind: a dispatchable packet names no validation source
            target = packets / (name + ".txt")
            target.write_bytes(content)
            if not validated:          # a fixture that never accepted correct C is not ready for dispatch
                unvalidated.append(dict(function=name, family=spec.family, reason=detail, packet=str(target.relative_to(args.output)),
                                        preflight=path.name))
                continue
            if receipt["mutation_sweep"]["survivor_approval"] == "pending":       # nor is one whose survivor classes await review
                awaiting.append(dict(function=name, family=spec.family, preflight=path.name,
                                    survivors=sum(row["approval"] == "pending" for row in receipt["mutation_sweep"]["survivors"])))
                continue
            ready.append(dict(function=name, member=spec.member, body=catalog.identity(spec.body), family=spec.family,
                              cases=receipt["cases"], packet=str(target.relative_to(args.output)),
                              packet_sha256=sha256(content).hexdigest(), linked_references=references_for(spec),
                              preflight=path.name))
    ready.sort(key=lambda row: (not any(ref["kind"] == "direct" for ref in row["linked_references"]),
                                not row["linked_references"], row["family"], row["function"]))
    with tempfile.NamedTemporaryFile(mode="w", dir=args.output, delete=False) as pending:
        json.dump(dict(target=catalog.TARGET, elf=None, reference_scope="pinned S3 archives", ready=ready, smoke=smoke,
                       unvalidated=unvalidated, survivor_approval_pending=awaiting,
                       skipped_reviewed_or_attempted=skipped, revoked_on_regrade=gone, preflight_failures=errors,
                       wall_seconds=round(monotonic() - start, 3)), pending, indent=2)
        pending.write("\n")
    Path(pending.name).replace(args.output / "ready.json")
    print(f"{len(unvalidated)} preflighted but NOT VALIDATED (kept out of ready): no correct C has been accepted under them")
    print(f"{len(awaiting)} validated but with survivor classes awaiting review (kept out of ready)")
    print(f"{len(gone)} with a worker entry REVOKED on regrade (listed, counted nowhere)"
          + "".join(f"\n  revoked: {row['function']} by {row['regrade']}" for row in gone))
    print(f"{len(ready)} preflighted packets, {sum(row['cases'] for row in ready)} retail cases, {len(errors)} failures, "
          f"{len(skipped)} skipped as reviewed or attempted, {len(smoke)} with coordinator smoke source only")
    raise SystemExit(bool(errors))


if __name__ == "__main__":
    main()
