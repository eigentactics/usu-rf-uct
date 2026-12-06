#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""The S3 replacement ledger (s3-replacements.json) and attempt log (s3-attempts.jsonl).

It is a separate namespace from the C3 ledger, ledger/esp32c3.json: its own file, its own
`target` string, and every entry is identified by an S3 body (archive SHA-256 from
../oracle-proto/inputs.sha256, member, section, offset).  load() and save() refuse a file whose
target is not the S3 one, save() refuses any path but its own, and check() refuses an entry whose
archive is not a pinned S3 archive, so an S3 entry can never land in or be mistaken for a C3 one.

Per-entry fields are the C3 ledger's (member, section, offset, archive, archive_sha256, source,
coverage, contract, evidence, branch_coverage, evidence_strength, notes) plus
  provisional_questions  names of the SILICON_QUESTIONS and entry-state caveats the grade depends on
  engines, dual_engine   which engines graded it, and whether the dual-engine rule is met
  mutation_survivors, survivor_approval   the class of every retail mutation the cases do not catch
                         (survivors.py) and whether a reviewer other than its author approved it
  strength_blockers      everything that keeps evidence_strength from 'strong'; check() refuses
                         'strong' while any stands
  unclassified_survivors (held grades only) the retail mutation survivors without a class under the held
                         fixture the grade was made on (verify.py --held); an entry that lists any is
                         'fixture-held' (or 'revoked'), with the fixture-not-ready blocker
  source_kind            "worker" (a GPT-6.2 Sol submission), "coordinator-smoke" (its `source` also carries the
                         prefix "coordinator-smoke:" and its notes say who wrote it), "claude-writer" (C written by a
                         Claude writer subagent from the retail disassembly and packet; the file's header says so), or
                         "coordinator-fix" (a worker submission the coordinator changed in named respects only, kept as
                         a separate file whose header names the original and the change; the original stays as it was),
                         or "c3-reconstruction" (the project's C3 source of the same function, graded unchanged: no
                         renames), or "c3-alias" (that C3 source with only the target's `c3_names` statics named by
                         their S3 section alias, kept as a separate file whose header names the original)
  source_sha256          the SHA-256 of the exact bytes graded; check() verifies it against the file in the tree
  source_closure_sha256  (round 12) the SHA-256 of the source with its quoted-include closure (bundle.closure_sha256);
                         check() verifies it too, wherever an entry carries it
`coverage` is "candidate" until a real caller has reached the C on hardware.

Usage: ledger.py check
       ledger.py record NAME --receipt FILE --source FILE.c --evidence REPO_PATH [--smoke] [--notes TEXT]
"""
if __package__ in (None, ""):
    import sys
    from pathlib import Path
    _here = Path(__file__).resolve().parent
    sys.path[:] = [p for p in sys.path if Path(p or ".").resolve() != _here]
    sys.path.insert(0, str(_here.parent))
    __package__ = "oracle"

import argparse
import datetime
import hashlib
import json
from pathlib import Path

from . import catalog, layout
from . import survivors as survivor_rules

LEDGER = layout.REPO / "ledger" / "esp32s3.json"
ATTEMPTS = layout.HERE / "s3-attempts.jsonl"
C3_LEDGER = layout.REPO / "tools" / "replacements.json"
SMOKE_PREFIX = "coordinator-smoke:"
# Kinds whose entry a failed regrade revokes (2026-12-06: a Claude writer's source rejected under the stricter result
# policy is revoked like a worker's; revoking for a proven wrong result tightens, it never loosens).
REVOCABLE = ("worker", "claude-writer")
SOURCE_KINDS = ("worker", "coordinator-smoke", "claude-writer", "coordinator-fix", "c3-reconstruction", "c3-alias")
REQUIRED = ("archive", "archive_sha256", "member", "section", "offset", "source", "source_kind", "coverage", "contract",
            "evidence", "branch_coverage", "evidence_strength", "notes", "provisional_questions", "engines", "dual_engine",
            "mutation_survivors", "survivor_approval", "strength_blockers")
STRENGTHS = ("strong", "survivors-pending", "provisional", "single-engine", "partial", "fixture-held", "revoked")
HELD = "fixture-not-ready"       # blocker: the entry's fixture no longer passes its own preflight (unclassified survivors)
REVOKED = "regrade-rejected"     # blocker: the bytes the entry cites were rejected when graded again under the current fixture


def is_revoked(entry):
    """A worker's entry whose cited bytes a regrade rejected (2a, round 10).  It stays in the ledger, with the id of
    the REGRADE row that rejected it, and is counted nowhere: not as a replacement, not as coverage, not as reviewed."""
    return "revoked" in entry


def counted(ledger):
    """{name: entry} of the entries that count: every figure about the ledger is taken over these."""
    return {name: row for name, row in ledger["entries"].items() if not is_revoked(row)}


def revoked(ledger):
    """{name: entry} of the revoked entries: listed, counted nowhere."""
    return {name: row for name, row in ledger["entries"].items() if is_revoked(row)}


def revoke(entry, regrade_id, outcome, diagnostic=""):
    """Mark a worker's entry revoked by the REGRADE row `regrade_id`, which graded the bytes the entry cites again
    under the current fixture and did not accept them.  The entry keeps everything it said; the strength it had is
    kept in `revoked.was`."""
    if entry["source_kind"] not in REVOCABLE:
        raise ValueError("only a worker's or a Claude writer's entry is revoked: a coordinator smoke source that fails stops its pilot")
    if outcome == "accepted" or not regrade_id:
        raise ValueError("an entry is revoked by a REGRADE row that did not accept its bytes")
    if not is_revoked(entry):
        entry["revoked"] = dict(regrade=regrade_id, outcome=outcome, was=entry["evidence_strength"], diagnostic=str(diagnostic or "")[:300])
        entry["notes"] = (entry["notes"] + f" REVOKED: the cited bytes were rejected on regrade ({regrade_id}: {outcome}); "
                          f"this entry is listed, and counted nowhere.").strip()
    entry["strength_blockers"] = sorted(set(entry["strength_blockers"]) - {HELD} | {REVOKED})
    entry["evidence_strength"] = "revoked"
    return entry


def replaceable(entry):
    """May an accepted worker submission take this entry's place?  No entry, a coordinator smoke entry, or a revoked one."""
    return entry is None or entry["source_kind"] == "coordinator-smoke" or is_revoked(entry)


def hold(entry, why):
    """Mark an entry whose fixture is not ready under the current gate: its grade was made under an earlier
    fixture and stands for that fixture only.  A revoked entry stays revoked."""
    if is_revoked(entry):
        return entry
    entry["strength_blockers"] = sorted(set(entry["strength_blockers"]) | {HELD})
    entry["evidence_strength"] = "fixture-held"
    note = f" Fixture not ready under the current mutation gate ({why}); this grade predates it."
    if note.strip() not in entry["notes"]:
        entry["notes"] = (entry["notes"].split(" Fixture not ready under the current mutation gate")[0] + note).strip()
    return entry
SMOKE_NOTE = "COORDINATOR-AUTHORED SMOKE SOURCE"


def empty():
    return dict(target=catalog.TARGET,
                archives={name: dict(path=path, sha256=digest) for name, (path, digest) in catalog.PINNED_ARCHIVES.items()},
                entries={})


def load(path=LEDGER):
    if not Path(path).is_file():
        return empty()
    ledger = json.loads(Path(path).read_text())
    if ledger.get("target") != catalog.TARGET:
        raise ValueError(f"{path} is not the {catalog.TARGET} ledger (target {ledger.get('target')!r})")
    return ledger


def check(ledger):
    """Raise ValueError on anything that breaks the namespace or the identity rules."""
    if ledger.get("target") != catalog.TARGET:
        raise ValueError("wrong target")
    pins = {digest: name for name, (_, digest) in catalog.PINNED_ARCHIVES.items()}
    seen = {}
    for name, row in ledger["entries"].items():
        missing = [field for field in REQUIRED if field not in row]
        if missing:
            raise ValueError(f"{name}: missing {missing}")
        if pins.get(row["archive_sha256"]) != row["archive"]:
            raise ValueError(f"{name}: {row['archive_sha256']} is not the pinned S3 {row['archive']}")
        body = catalog.body(row["archive"], row["member"], row["section"], row["offset"])
        if name not in body["names"]:
            raise ValueError(f"{name} is not a name of the body at {row['member']}:{row['section']}+{row['offset']:#x}")
        identity = tuple(catalog.identity(body))
        if identity in seen:
            raise ValueError(f"{name} and {seen[identity]} are the same body; aliases share one entry")
        seen[identity] = name
        if row["coverage"] not in ("candidate", "whole"):
            raise ValueError(f"{name}: coverage {row['coverage']!r}")
        if row["source_kind"] not in SOURCE_KINDS:
            raise ValueError(f"{name}: source_kind {row['source_kind']!r}")
        smoke = row["source_kind"] == "coordinator-smoke"
        if smoke != row["source"].startswith(SMOKE_PREFIX) or smoke != (SMOKE_NOTE in row["notes"]):
            raise ValueError(f"{name}: a coordinator smoke source must be labelled in both `source` and `notes`")
        if not isinstance(row["provisional_questions"], list):
            raise ValueError(f"{name}: provisional_questions must be a list")
        # the survivor-class gate: every survivor has one of the two allowed classes, and nothing
        # is 'strong' while a class awaits review (or any other blocker stands)
        for survivor in row["mutation_survivors"]:
            if survivor.get("class") not in survivor_rules.CLASSES:
                raise ValueError(f"{name}: survivor at {survivor.get('offset')} has class {survivor.get('class')!r}")
            if not survivor.get("approval"):
                raise ValueError(f"{name}: survivor at {survivor.get('offset')} has no approval field")
            if survivor["approval"] != "pending" and "fable" in survivor["approval"].casefold():
                raise ValueError(f"{name}: a survivor class cannot be approved by its author")
        pending = any(survivor["approval"] == "pending" for survivor in row["mutation_survivors"])
        if (row["survivor_approval"] == "pending") != pending or (not row["mutation_survivors"]) != (row["survivor_approval"] == "none"):
            raise ValueError(f"{name}: survivor_approval {row['survivor_approval']!r} does not match its survivors")
        if pending and "survivor-review-pending" not in row["strength_blockers"]:
            raise ValueError(f"{name}: survivor review is pending but not listed as a blocker")
        if row["evidence_strength"] not in STRENGTHS:
            raise ValueError(f"{name}: evidence_strength {row['evidence_strength']!r}")
        if "unclassified_survivors" in row and row["evidence_strength"] not in ("fixture-held", "revoked"):
            raise ValueError(f"{name}: a grade made under a held fixture (unclassified survivors) is 'fixture-held', "
                             f"not {row['evidence_strength']!r}")
        if row["evidence_strength"] == "strong" and (row["strength_blockers"] or pending or row["dual_engine"] != "agree"
                                                     or row["provisional_questions"]):
            raise ValueError(f"{name}: 'strong' with open blockers")
        if (row["evidence_strength"] == "fixture-held") != (HELD in row["strength_blockers"]):
            raise ValueError(f"{name}: 'fixture-held' and the {HELD} blocker go together")
        if not (is_revoked(row) == (row["evidence_strength"] == "revoked") == (REVOKED in row["strength_blockers"])):
            raise ValueError(f"{name}: `revoked`, the strength 'revoked' and the {REVOKED} blocker go together")
        if is_revoked(row) and (row["source_kind"] not in REVOCABLE or not row["revoked"].get("regrade")
                                or row["revoked"].get("outcome") in (None, "accepted")):
            raise ValueError(f"{name}: a revoked entry is a worker's or a Claude writer's, and names the REGRADE row that did not accept its bytes")
    return len(counted(ledger))                      # revoked entries are listed, not counted


def check_sources(ledger):
    """Every entry's source bytes are the ones it was graded on: `source_sha256` against the file in the tree, and
    `source_closure_sha256` (where present) against the file with its include closure.  Returns the number checked."""
    from . import bundle
    for name, row in ledger["entries"].items():
        path = layout.REPO / source_path(row)
        if not path.is_file():
            raise ValueError(f"{name}: its source {source_path(row)} is not in the tree")
        if hashlib.sha256(path.read_bytes()).hexdigest() != row.get("source_sha256"):
            raise ValueError(f"{name}: {source_path(row)} is not the bytes it was graded on (source_sha256)")
        if "source_closure_sha256" in row and bundle.closure_sha256(path) != row["source_closure_sha256"]:
            raise ValueError(f"{name}: {source_path(row)} or a file it includes changed since it was graded (source_closure_sha256)")
    return len(ledger["entries"])


def published_regrades(path=None):
    """The REGRADE rows this tree publishes for its revoked entries (ledger/esp32s3-revocations.json).  The attempt log
    of the development tree is not published, so a revocation made here records its rejecting regrade in reduced form:
    id, function, the source bytes rejected, the outcome and the first difference (retail vs ours)."""
    path = Path(path or layout.REPO / "ledger" / "esp32s3-revocations.json")
    return json.loads(path.read_text())["regrades"] if path.is_file() else []


def revoked_rows(ledger, rows):
    """Raise ValueError unless every revoked entry names a REGRADE row of the log for that function, with the entry's
    source bytes and an outcome other than accepted.  Returns {name: regrade id}."""
    by_id = {row["id"]: row for row in rows}
    out = {}
    for name, entry in revoked(ledger).items():
        row = by_id.get(entry["revoked"]["regrade"])
        if row is None or not is_regrade(row) or row["function"] != name or row["outcome"] == "accepted" or (
                row.get("source_sha256") != entry.get("source_sha256")):
            raise ValueError(f"{name}: revoked by {entry['revoked']['regrade']!r}, which is not a rejecting REGRADE row of its bytes in the attempt log")
        out[name] = row["id"]
    return out


def summary(ledger, rows=None):
    """The line `ledger.py check` prints: the entries that count, by source, and the revoked ones by name."""
    total = check(ledger)
    check_sources(ledger)
    kinds = {}
    for row in counted(ledger).values():
        kinds[row.get("source_kind", "?")] = kinds.get(row.get("source_kind", "?"), 0) + 1
    gone = revoked_rows(ledger, attempts() + published_regrades() if rows is None else rows)
    return (f"{LEDGER.name}: {total} entries, target {ledger['target']}; by source: "
            + ", ".join(f"{k} {v}" for k, v in sorted(kinds.items()))
            + f"; revoked {len(gone)} (listed, counted nowhere)" + ("".join(f"\n  revoked: {name} by {row}" for name, row in sorted(gone.items()))))


def save(ledger, path=LEDGER):
    path = Path(path).resolve()
    if path == C3_LEDGER.resolve() or path.name not in (LEDGER.name, "s3-replacements.json"):
        raise ValueError(f"refusing to write the S3 ledger to {path}")
    check(ledger)
    path.write_text(json.dumps(ledger, indent=1, sort_keys=True) + "\n")


def source_path(row):
    return row["source"][len(SMOKE_PREFIX):] if row["source"].startswith(SMOKE_PREFIX) else row["source"]


def is_held_receipt(receipt):
    """Was this grade made under a held fixture (verify.py --held)?  Any of its marks says so: fails closed."""
    return bool(receipt.get("fixture_held") or receipt.get("evidence_ceiling") == "fixture-held"
                or str(receipt.get("outcome", "")).endswith("_held") or receipt.get("unclassified_survivors")
                or (receipt.get("mutation_sweep") or {}).get("unreviewed_survivors"))


def entry_from_receipt(receipt, source, evidence, contract, smoke=False, notes="", kind=None):
    """A ledger entry for an accepted grade.  A grade made under a held fixture (verify.py --held, outcome
    "accepted_held") makes a 'fixture-held' entry with the fixture-not-ready blocker, never a strong one."""
    held = is_held_receipt(receipt)
    if receipt.get("outcome") != ("accepted_held" if held else "accepted") or (held and not receipt.get("fixture_held")):
        raise ValueError(f"only an accepted grade earns an entry (outcome {receipt.get('outcome')!r}"
                         + (", under a held fixture" if held else "") + ")")
    outcomes = receipt["branch_outcomes"]
    needed = sum(len(site["need"]) for site in outcomes.values())
    taken = sum(len(set(site["need"]) & set(site["seen"])) for site in outcomes.values())
    sweep = receipt["mutation_sweep"]
    unclassified = [{"offset": row["offset"], "replacement": row["replacement"], "kind": row.get("kind"), "was": row.get("was"),
                     "now": row.get("now")} for row in sweep["survivors"] if "class" not in row] if held else []
    survivors = [{"offset": row["offset"], "replacement": row["replacement"], "class": row.get("class"),
                  "approval": "pending" if row.get("approval", "pending") == "pending" else row["approval"]["by"]}
                 for row in sweep["survivors"] if not held or "class" in row]
    if any(row["class"] not in survivor_rules.CLASSES for row in survivors):
        raise ValueError("a mutation survivor without an approved kind of class cannot enter the ledger")
    # What stands between this grade and 'strong' (integrator rules): full branch coverage, both
    # engines in agreement, no open silicon or entry-state caveat, and every mutation survivor's
    # class approved by a reviewer other than its author.
    blockers = []
    if taken != needed:
        blockers.append("branch-coverage")
    if receipt["dual_engine"] != "agree":
        blockers.append("dual-engine")
    if receipt["provisional_questions"]:
        blockers.append("provisional-questions")
    if any(row["approval"] == "pending" for row in survivors):
        blockers.append("survivor-review-pending")
    strength = {"branch-coverage": "partial", "dual-engine": "single-engine", "provisional-questions": "provisional",
                "survivor-review-pending": "survivors-pending"}[blockers[0]] if blockers else "strong"
    if held:
        blockers.append(HELD)
        strength = "fixture-held"
    text = notes.strip()
    if smoke:
        text = (f"{SMOKE_NOTE} (written by the coordinator, Claude, from the retail disassembly to validate the "
                f"harness; not a worker submission). " + text).strip()
    text += (f" Graded on {', '.join(receipt['engines'])} only; dual-engine: {receipt['dual_engine']}."
             f" Retail mutation sweep {sweep['caught']}/{sweep['tried']} caught; {len(survivors)} survivor(s) classified"
             f" ({', '.join(f'{count} {name}' for name, count in sweep['survivor_classes'].items() if count) or 'none'}),"
             f" review {sweep['survivor_approval']}.")
    if held:
        text += (f" Graded with --held under a fixture held by {len(unclassified)} unclassified mutation survivor(s);"
                 f" fixture-held, never strong.")
    extra = {"unclassified_survivors": unclassified} if held else {}
    return dict(**extra,
        archive=receipt["archive"], archive_sha256=receipt["archive_sha256"], member=receipt["member"],
        section=receipt["section"], offset=receipt["offset"],
        source=(SMOKE_PREFIX if smoke else "") + str(source), source_kind="coordinator-smoke" if smoke else (kind or "worker"),
        source_sha256=receipt["source_sha256"],
        **({"source_closure_sha256": receipt["source_closure_sha256"]} if receipt.get("source_closure_sha256") else {}), coverage="candidate", contract=contract, evidence=str(evidence),
        branch_coverage=f"{taken}/{needed}", evidence_strength=strength,
        engines=receipt["engines"], dual_engine=receipt["dual_engine"], strength_blockers=blockers,
        mutation_survivors=survivors, survivor_approval=sweep["survivor_approval"],
        provisional_questions=receipt["provisional_questions"], notes=text.strip())


def attempt_row(receipt, identifier, model, evidence, cohort, cost_usd="0"):
    body = [receipt["archive_sha256"], receipt["member"], receipt["section"], receipt["offset"]]
    return dict(at=datetime.datetime.now(datetime.timezone.utc).isoformat(), body=body, cohort=cohort, cost_usd=cost_usd,
                evidence=str(evidence), function=receipt["function"], id=identifier, model=model, outcome=receipt["outcome"])


def attempts(path=ATTEMPTS):
    if not Path(path).is_file():
        return []
    return [json.loads(line) for line in Path(path).read_text().splitlines() if line.strip()]


def is_regrade(row):
    """A REGRADE row: the same frozen bytes graded again under a corrected fixture.  It is evidence about an
    earlier attempt (`regrade_of` is that row's id), not an attempt: nothing that counts attempts counts it."""
    return "regrade_of" in row


def regrade_row(receipt, original, evidence, reason, serial=1):
    """The row for a regrade of the attempt `original` (a row of the log): same cohort, model and source bytes."""
    if is_regrade(original):
        raise ValueError("a regrade points to the original attempt, not to another regrade")
    if receipt["function"] != original["function"] or [receipt["archive_sha256"], receipt["member"], receipt["section"],
                                                       receipt["offset"]] != original["body"]:
        raise ValueError("the regrade receipt is for another body than the original attempt")
    row = attempt_row(receipt, f"{original['id']}#regrade-{serial}", original["model"], evidence, original["cohort"])
    row.update(regrade_of=original["id"], source_sha256=receipt["source_sha256"], reason=reason)
    return row


def attempt_counts(rows=None):
    """{cohort: {outcome: attempts}} and the number of regrade rows, which are not attempts.  An attempt that was
    accepted and whose latest REGRADE row did not accept the same bytes is counted as `revoked`, not as accepted."""
    rows = attempts() if rows is None else rows
    latest = {row["regrade_of"]: row["outcome"] for row in rows if is_regrade(row)}       # the log is in order: the last one stands
    counts, regrades = {}, 0
    for row in rows:
        if is_regrade(row):
            regrades += 1
            continue
        outcome = "revoked" if row["outcome"] == "accepted" and latest.get(row["id"], "accepted") != "accepted" else row["outcome"]
        by_outcome = counts.setdefault(row.get("cohort", "?"), {})
        by_outcome[outcome] = by_outcome.get(outcome, 0) + 1
    return counts, regrades


def attempts_grow_only(ref="HEAD", path=ATTEMPTS):
    """The attempt log only ever grows: the copy at git ref `ref` must be a byte prefix of the working file.
    Returns (ok, message); no git or no committed copy counts as ok."""
    import subprocess
    try:
        relative = Path(path).resolve().relative_to(layout.REPO)
        old = subprocess.run(["git", "-C", str(layout.REPO), "show", f"{ref}:{relative}"], capture_output=True, check=True).stdout
    except (subprocess.CalledProcessError, FileNotFoundError, ValueError):
        return True, f"no committed {Path(path).name} at {ref}"
    new = Path(path).read_bytes()
    if not new.startswith(old):
        return False, (f"{Path(path).name} no longer starts with its {ref} contents ({old.count(b'\n')} lines, "
                       f"sha256 {hashlib.sha256(old).hexdigest()[:16]}): the attempt log is append-only")
    return True, f"{Path(path).name} grows only: {old.count(b'\n')} lines at {ref}, {new.count(b'\n')} now"


def append_attempt(row, path=ATTEMPTS):
    if Path(path).resolve().name != ATTEMPTS.name:
        raise ValueError(f"refusing to write S3 attempts to {path}")
    with open(path, "a") as handle:
        handle.write(json.dumps(row, sort_keys=True) + "\n")


def main():
    from .targets import HELD, TARGETS, lookup
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    check_parser = sub.add_parser("check")
    check_parser.add_argument("--since", default="HEAD", help="git ref whose attempt log must be a prefix (default HEAD)")
    record = sub.add_parser("record")
    record.add_argument("name", choices=sorted(TARGETS) + sorted(HELD), metavar="NAME")
    record.add_argument("--receipt", type=Path, required=True)
    record.add_argument("--source", required=True, help="repository path of the graded C file")
    record.add_argument("--evidence", required=True, help="repository path of the receipt kept as evidence")
    record.add_argument("--smoke", action="store_true", help="coordinator-authored smoke source")
    record.add_argument("--model", default="gpt-6.2-sol")
    record.add_argument("--id")
    record.add_argument("--notes", default="")
    record.add_argument("--kind", choices=[kind for kind in SOURCE_KINDS if kind != "coordinator-smoke"],
                        help="source_kind of a non-smoke source (default worker)")
    args = parser.parse_args()
    ledger = load()
    if args.command == "check":
        print(summary(ledger))
        ok, message = attempts_grow_only(args.since)
        print(message)
        if not ok:
            raise SystemExit(1)
        return
    receipt = json.loads(args.receipt.read_text())
    if receipt["function"] != args.name:
        raise SystemExit("the receipt is for another function")
    if hashlib.sha256((layout.REPO / args.source).read_bytes()).hexdigest() != receipt.get("source_sha256"):
        raise SystemExit("the receipt does not grade this source file")
    model = "coordinator smoke (claude-fable-5-2)" if args.smoke else args.model
    append_attempt(attempt_row(receipt, args.id or f"{Path(args.evidence).parent.name}/{args.name}", model, args.evidence,
                               "coordinator-smoke" if args.smoke else "prospective"))
    if receipt["outcome"] in ("accepted", "accepted_held"):
        if (receipt["outcome"] == "accepted_held") != (args.name in HELD) or is_held_receipt(receipt) != (args.name in HELD):
            raise SystemExit("the receipt's held label does not match the fixture's current status: grade it again")
        ledger["entries"][args.name] = entry_from_receipt(receipt, args.source, args.evidence, lookup(args.name, args.name in HELD).contract,
                                                          args.smoke, args.notes, args.kind)
        save(ledger)
    print(f"{args.name}: {receipt['outcome']} recorded")


if __name__ == "__main__":
    main()
