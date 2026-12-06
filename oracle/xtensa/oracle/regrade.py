#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Grade a frozen worker submission again under a corrected fixture, and record it as a REGRADE row.

A regrade is not a new attempt.  The bytes are the ones that were frozen and graded before: their SHA-256
must equal the frozen manifest's and the original receipt's.  The original row stays in the attempt log; the
new row points to it (regrade_of), carries the same source digest and says why the fixture changed.  Nothing
that counts attempts counts it (ledger.is_regrade: ready.py, ledger.attempt_counts).  If the regrade accepts,
the ledger entry may cite it, and its note says so.  If it rejects bytes that a worker's ledger entry cites, the
entry is REVOKED: kept, marked with the id of the REGRADE row, counted nowhere (ledger.is_revoked), and the flip
is printed on a line of its own.

Usage: regrade.py grade  --pilot sol-codex-pilot-02 [--arm a] [--label r8] NAME ...
           receipts -> evidence/<pilot>/regraded/[<label>/<arm>/]NAME.json; run it where both engines are
       regrade.py record --pilot sol-codex-pilot-02 [--arm a] [--label r8] --reason TEXT NAME ...
           one REGRADE row per receipt, in the checkout that owns the ledger
"""
if __package__ in (None, ""):
    import sys
    from pathlib import Path
    _here = Path(__file__).resolve().parent
    sys.path[:] = [p for p in sys.path if Path(p or ".").resolve() != _here]
    sys.path.insert(0, str(_here.parent))
    __package__ = "oracle"

import argparse
import hashlib
import json
from pathlib import Path

from . import layout, ledger, verify
from .targets import TARGETS


EVIDENCE = layout.HERE / "evidence"


def _relative(path):
    """A path as the log cites it: from the repository root (a path outside the repository, in a test, as it is)."""
    path = Path(path).resolve()
    return str(path.relative_to(layout.REPO)) if path.is_relative_to(layout.REPO) else str(path)


def frozen(pilot, arm, name, root=EVIDENCE):
    """(path of the frozen source, its SHA-256, the original receipt and where it is) after checking that the
    bytes on disk are the frozen ones and the ones the original receipt graded."""
    evidence = Path(root) / pilot
    row = json.loads((evidence / "frozen.json").read_text())["submissions"][f"{arm}/{name}"]
    path = layout.REPO / row["path"]
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    where = evidence / "graded" / arm / f"{name}.json"
    original = json.loads(where.read_text())
    if digest != row["sha256"] or digest != original["source_sha256"]:
        raise SystemExit(f"{path}: not the bytes that were frozen and graded ({digest[:16]})")
    return path, digest, original, where


def receipts(pilot, arm, label, root=EVIDENCE):
    """Where the receipts of one regrade run go: evidence/<pilot>/regraded/ for the first (round 7), and
    evidence/<pilot>/regraded/<label>/<arm>/ for a labelled one, so that no run overwrites another's receipts."""
    base = Path(root) / pilot / "regraded"
    return base / label / arm if label else base


def grade(pilot, arm, names, engine_names=None, label=None, root=EVIDENCE):
    out = receipts(pilot, arm, label, root)
    out.mkdir(parents=True, exist_ok=True)
    results = {}
    for name in names:
        path, digest, original, where = frozen(pilot, arm, name, root)
        try:
            code, receipt = verify.run(name, path, engine_names=engine_names)
        except KeyError as error:                     # no ready fixture for this body now: nothing to grade against
            results[name] = ("no ready fixture", None)
            print(f"{name}: NOT REGRADED, no ready fixture ({error})", flush=True)
            continue
        if receipt.get("source_sha256") != digest:
            raise SystemExit(f"{name}: the receipt is for other bytes")
        receipt["regrade"] = dict(of=_relative(where), original_outcome=original["outcome"],
                                  original_diagnostic=original.get("diagnostic"), source=_relative(path))
        (out / f"{name}.json").write_text(json.dumps(receipt, indent=1, default=list) + "\n")
        results[name] = (receipt["outcome"], receipt.get("dual_engine"))
        print(f"{name}: {original['outcome']} -> {receipt['outcome']} ({receipt.get('dual_engine')}) {str(receipt.get('diagnostic', ''))[:200]}", flush=True)
    return results


def record(pilot, arm, names, reason, label=None, root=EVIDENCE, book_path=ledger.LEDGER, log_path=ledger.ATTEMPTS):
    """One REGRADE row per receipt of the run, and what follows for the ledger: an accepted regrade of bytes that were
    rejected at first may earn the entry; a regrade that rejects the bytes a worker's entry cites REVOKES that entry
    (it stays listed, with the row's id, and is counted nowhere).  Each flip is printed on a line of its own, after
    the rows.  `root`, `book_path` and `log_path` are for tests: the evidence tree, the ledger and the attempt log."""
    book, flips = ledger.load(book_path), []
    for name in names:
        log = ledger.attempts(log_path)
        path, digest, _, _ = frozen(pilot, arm, name, root)
        where = receipts(pilot, arm, label, root) / f"{name}.json"
        receipt = json.loads(where.read_text())
        originals = [row for row in log if not ledger.is_regrade(row) and row["function"] == name and row["cohort"].startswith(pilot)
                     and row["evidence"].endswith(f"{pilot}/graded/{arm}/{name}.json")]
        if len(originals) != 1:
            raise SystemExit(f"{name}: {len(originals)} original rows of {pilot} arm {arm} in the attempt log")
        relative = _relative(where)
        if any(row.get("evidence") == relative for row in log):
            raise SystemExit(f"{name}: {where} is already recorded")
        serial = 1 + sum(row.get("regrade_of") == originals[0]["id"] for row in log)
        row = ledger.regrade_row(receipt, originals[0], relative, reason, serial)
        ledger.append_attempt(row, log_path)
        current = book["entries"].get(name)
        if receipt["outcome"] == "accepted" and originals[0]["outcome"] != "accepted" and ledger.replaceable(current):
            book["entries"][name] = ledger.entry_from_receipt(
                receipt, _relative(path), relative, TARGETS[name].contract,
                notes=f"{originals[0]['cohort']}: first-pass submission, rejected at first ({originals[0]['evidence']}); this entry cites the "
                      f"REGRADE of the same frozen bytes (sha256 {digest[:16]}): {reason}.")
        print(f"{row['id']}: {originals[0]['outcome']} -> {row['outcome']}")
        # A flip: bytes the ledger cites as an accepted replacement are rejected under the current fixture.  The entry
        # stood for the earlier fixture only.  It is kept and marked revoked with this row's id (2a, round 10), and
        # the line is printed apart so that nobody reads past it.
        if receipt["outcome"] != "accepted" and current is not None and current["source_kind"] == "worker" and (
                current.get("source_sha256") == receipt["source_sha256"]) and not ledger.is_revoked(current):
            ledger.revoke(current, row["id"], row["outcome"], receipt.get("diagnostic"))
            flips.append(f"FLIP {row['id']}: accepted -> {row['outcome']}; ledger entry {name} REVOKED, listed and counted nowhere "
                         f"({str(receipt.get('diagnostic'))[:200]})")
    ledger.save(book, book_path)
    for line in flips:
        print(line)
    return flips


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("step", choices=("grade", "record"))
    parser.add_argument("names", nargs="+")
    parser.add_argument("--pilot", required=True)
    parser.add_argument("--arm", default="a")
    parser.add_argument("--reason")
    parser.add_argument("--label", help="a directory under regraded/ for this run's receipts (with the arm below it)")
    args = parser.parse_args()
    if args.step == "grade":
        grade(args.pilot, args.arm, args.names, label=args.label)
    else:
        if not args.reason:
            parser.error("record needs --reason")
        record(args.pilot, args.arm, args.names, args.reason, args.label)


if __name__ == "__main__":
    main()
