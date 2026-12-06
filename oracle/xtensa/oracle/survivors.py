#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Retail-mutation survivors: every automatic mutation the cases do not catch must be classified,
and the classification must be approved by a reviewer other than its author.

Integrator rule (2026-12-04).  A survivor is exactly one of
  equivalent      (a) no input in any domain distinguishes the mutant from retail; the argument
                      shows the dataflow (both encodings give the same value for every register
                      input, or the mutated result is dead on every path).
  outside-domain  (b) only inputs outside the target's documented domain distinguish it; the limit
                      is an entry of the target's `domain_limits`, which the packet and the receipt
                      show.
A survivor that a case could kill is a fixture gap (c): the case is added, it never stays here.

A target lists its survivors as  survivors={offset: dict(mutant="<replacement hex>", cls=..., argument=...,
limit=<domain_limits key, for outside-domain>)}  (a list of such dicts if two mutants of one
instruction survive).  verify.py fails the preflight for a survivor without a class and for a
class whose mutant is now caught.  Approval lives in survivor-approvals.json, bound to the body,
the offset, the replacement bytes, the class and the SHA-256 of the argument, so editing an
argument voids its approval.  Until every survivor of a body is approved, the receipt says
survivor_approval "pending" and ledger.py cannot call the entry 'strong'.

Usage: survivors.py review --evidence DIR            write DIR/survivors-review.md from DIR/preflight/*.json
       survivors.py approve --evidence DIR --by NAME [--function F ...]     (the reviewer, never the author)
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

CLASSES = ("equivalent", "outside-domain")
APPROVALS = layout.HERE / "survivor-approvals.json"
AUTHOR = "coordinator claude-fable-5-2 (agent/s3-harness)"       # who wrote the classifications
MIN_ARGUMENT = 40
# Evidence directories whose sheet is not the current one for its archive: {directory: the directory that replaced it}.
# Its rows are no open questions.  The sheet says SUPERSEDED in its first line, `review` leaves it as it is and `approve`
# refuses its receipts: their arguments are old wordings, so an approval would be bound to text no fixture uses.
SUPERSEDED = {"pilot-libphy-01": "pilot-libphy-03"}
SUPERSEDED_MARK = "SUPERSEDED"


def superseded(evidence):
    """Why the sheet of this evidence directory is superseded (a sentence), or None for a current one.  Either the
    directory is listed in SUPERSEDED or the first line of its sheet says so (a copy of the sheet stays refused)."""
    evidence = Path(evidence)
    if evidence.name in SUPERSEDED:
        return f"evidence/{evidence.name} is superseded by evidence/{SUPERSEDED[evidence.name]}"
    sheet = evidence / "survivors-review.md"
    if sheet.is_file():
        with sheet.open() as lines:
            first = lines.readline()
        if SUPERSEDED_MARK in first:
            return f"the sheet {sheet} is marked {SUPERSEDED_MARK}: {first.strip().lstrip('# ')}"
    return None


def entries_for(spec, offset):
    found = spec.survivors.get(offset, ())
    return [found] if isinstance(found, dict) else list(found)


def check_spec(spec):
    """Shape of a target's survivor classifications; ValueError if malformed."""
    for offset in spec.survivors:
        for entry in entries_for(spec, offset):
            where = f"{spec.name}: survivors[{offset:#x}]"
            if set(entry) - {"mutant", "cls", "argument", "limit"} or not {"mutant", "cls", "argument"} <= set(entry):
                raise ValueError(f"{where} needs mutant, cls, argument (and limit for outside-domain)")
            if entry["cls"] not in CLASSES:
                raise ValueError(f"{where}: class {entry['cls']!r} is not one of {CLASSES}; a fixture gap gets a case, not a class")
            if len(entry["argument"].strip()) < MIN_ARGUMENT:
                raise ValueError(f"{where}: the argument must show the dataflow")
            if (entry["cls"] == "outside-domain") != ("limit" in entry):
                raise ValueError(f"{where}: an outside-domain survivor names its domain limit, an equivalent one has none")
            if "limit" in entry and entry["limit"] not in spec.domain_limits:
                raise ValueError(f"{where}: limit {entry['limit']!r} is not in the target's domain_limits")


def classify(spec, offset, row):
    """The receipt row of one survivor, with its class, argument and approval; None if unclassified."""
    for entry in entries_for(spec, offset):
        if entry["mutant"] == row["replacement"]:
            out = dict(row, **{"class": entry["cls"]}, argument=" ".join(entry["argument"].split()))
            if "limit" in entry:
                out["limit"] = entry["limit"]
                out["limit_text"] = spec.domain_limits[entry["limit"]]
            out["approval"] = approval(catalog.identity(spec.body), out)
            return out
    return None


def stale(spec, survivors):
    """Classified mutants that did not survive (caught now, or no longer generated)."""
    alive = {(int(row["offset"], 16), row["replacement"]) for row in survivors}
    return sorted(f"{offset:#x}:{entry['mutant']}" for offset in spec.survivors for entry in entries_for(spec, offset)
                  if (offset, entry["mutant"]) not in alive)


def argument_digest(text):
    return hashlib.sha256(" ".join(text.split()).encode()).hexdigest()


def load_approvals(path=APPROVALS):
    if not Path(path).is_file():
        return dict(target=catalog.TARGET, classified_by=AUTHOR, approvals=[])
    book = json.loads(Path(path).read_text())
    if book.get("target") != catalog.TARGET:
        raise ValueError(f"{path} is not the {catalog.TARGET} approvals file")
    return book


def _key(identity, row):
    return (tuple(identity), row["offset"], row["replacement"], row["class"], argument_digest(row["argument"]))


def approval(identity, row, path=APPROVALS):
    """"pending", or {"by", "at"} when a reviewer approved exactly this class and argument."""
    for item in load_approvals(path)["approvals"]:
        if (tuple(item["body"]), item["offset"], item["replacement"], item["class"], item["argument_sha256"]) == _key(identity, row):
            return dict(by=item["approved_by"], at=item["at"])
    return "pending"


def status(survivors):
    """"none", "pending" or "approved" for the survivors of one receipt."""
    if not survivors:
        return "none"
    return "approved" if all(row.get("approval") not in (None, "pending") for row in survivors) else "pending"


def approve(receipts, by, path=APPROVALS, evidence=None):
    """Record `by`'s approval of every classified survivor in the given preflight receipts; the number
    added.  Survivors without a class are skipped and counted in `approve.skipped`.  `evidence` is the
    directory the receipts come from: the rows of a superseded sheet are refused, and nothing is written."""
    if not by.strip() or by.strip().casefold() == AUTHOR.casefold() or "fable" in by.casefold():
        raise ValueError("a survivor class is approved by a reviewer other than its author")
    if evidence is not None and superseded(evidence):
        raise ValueError(f"{superseded(evidence)}: its rows are not open and cannot be approved; approve from the current sheet")
    book = load_approvals(path)
    have = {(tuple(i["body"]), i["offset"], i["replacement"], i["class"], i["argument_sha256"]) for i in book["approvals"]}
    added = 0
    approve.skipped = 0                 # survivors without a class: nothing to approve (the fixture is not ready)
    for receipt in receipts:
        identity = [receipt["archive_sha256"], receipt["member"], receipt["section"], receipt["offset"]]
        for row in receipt.get("mutation_sweep", {}).get("survivors", ()):
            if "class" not in row:
                approve.skipped += 1
                continue
            if _key(identity, row) not in have:
                book["approvals"].append(dict(function=receipt["function"], body=identity, offset=row["offset"],
                                              replacement=row["replacement"], **{"class": row["class"]},
                                              argument_sha256=argument_digest(row["argument"]), approved_by=by.strip(),
                                              at=datetime.datetime.now(datetime.timezone.utc).isoformat()))
                added += 1
    Path(path).write_text(json.dumps(book, indent=1) + "\n")
    return added


def held_by_search(families):
    """libphy bodies the case search could not make ready, which therefore have no receipt:
    ([(function, [unclassified mutants])] for those held only by mutants of the new classes,
    the number of bodies with unclassified instruction mutants, the number of their unclassified mutants)."""
    rows, others, mutants = [], 0, 0
    if "phy_auto" in families:
        for path in sorted((layout.HERE / "families" / "searched" / "libphy").glob("*.json")):
            row = json.loads(path.read_text())
            if row.get("status") != "unclassified-survivors":
                continue
            if any("[instruction]" in text or "[" not in text for text in row["unclassified"]):
                others += 1
                mutants += len(row["unclassified"])
            else:
                rows.append((row["function"], row["unclassified"]))
    return rows, others, mutants


def rule_counts(receipts):
    """{rule label: (classified survivors, of those awaiting review)} over the receipts' classified survivors;
    the labels are equiv.rule_of's ("R4-loop" apart from "R4") and "hand-written"."""
    from . import equiv
    out = {}
    for receipt in receipts:
        for row in receipt.get("mutation_sweep", {}).get("survivors", ()):
            if "class" in row:
                rule = equiv.rule_of(row["argument"]) or "hand-written"
                have = out.get(rule, (0, 0))
                out[rule] = (have[0] + 1, have[1] + (row.get("approval", "pending") == "pending"))
    return dict(sorted(out.items()))


def review(receipts, closed=(), held=None):
    """The markdown review sheet for the survivors in the given preflight receipts; `closed` lists
    fixture gaps (class (c)) that were survivors once and now have a case that kills them; `held`
    is held_by_search() for an archive whose fixtures come from the case search."""
    everything = [(r["function"], row) for r in receipts for row in r.get("mutation_sweep", {}).get("survivors", ())]
    rows = [(function, row) for function, row in everything if "class" in row]
    open_rows = [(function, row) for function, row in everything if "class" not in row]
    counts = {name: sum(row["class"] == name for _, row in rows) for name in CLASSES}
    pending = sum(row["approval"] == "pending" for _, row in rows)
    tried = sum(r.get("mutation_sweep", {}).get("tried", 0) for r in receipts)
    caught = sum(r.get("mutation_sweep", {}).get("caught", 0) for r in receipts)
    kinds = ("instruction", "immediate", "literal", "data")
    by_kind = {kind: [0, 0, 0, 0] for kind in kinds}          # tried, caught, classified survivors, unclassified
    for r in receipts:
        for kind, row in (r.get("mutation_sweep", {}).get("by_kind") or {}).items():
            by_kind[kind][0] += row["tried"]
            by_kind[kind][1] += row["caught"]
    for _, row in everything:
        by_kind[row.get("kind", "instruction")][2 if "class" in row else 3] += 1
    open_bodies = sorted({function for function, _ in open_rows})
    lines = ["# Retail-mutation survivors for review", "",
             f"Classified by: {AUTHOR}. A reviewer other than the author signs off; nothing here is approved by its author.", "",
             f"{len(receipts)} preflighted bodies, {tried} retail mutations of the gate (sweep.py), {caught} caught, "
             f"{len(rows)} classified survivors: {counts['equivalent']} class (a) equivalent, {counts['outside-domain']} class (b) "
             f"outside the documented domain. Approval pending for {pending}. "
             f"{len(open_rows)} survivors in {len(open_bodies)} bodies have no class: those fixtures are not ready (listed at the end).", "",
             "| Mutation class | Tried | Caught | Classified survivors | Unclassified |", "| --- | --- | --- | --- | --- |"]
    lines += [f"| {kind} | {by_kind[kind][0]} | {by_kind[kind][1]} | {by_kind[kind][2]} | {by_kind[kind][3]} |" for kind in kinds]
    lines += ["",
              "instruction: at most two single-bit replacements per instruction. immediate: the nearest smaller and larger value an "
              "immediate operand encodes. literal: every single-bit flip of a word an l32r loads (a constant also +1 and -1; code "
              "addresses are left alone). data: every single-bit flip of each read-only byte the body reads through such an "
              "address (address words are left alone).", "",
             "Class (a): no input in any domain distinguishes the mutant; the argument gives the dataflow. "
             "Class (b): only inputs outside the documented domain distinguish it; the limit is in the target's "
             "`domain_limits`, which the packet and the receipt show.", "",
             "To approve after review: `python3 -B oracle/xtensa/oracle/survivors.py approve --evidence <this directory> --by <reviewer>`"
             " (an edited argument voids its approval).", ""]
    # Mechanical arguments (equiv.py) cite a rule: the reviewer can approve the rule set once.
    from . import equiv
    by_rule = rule_counts(receipts)
    if any(rule != "hand-written" for rule in by_rule):
        statements = {**equiv.RULES, **equiv.LABELS}
        lines += ["## Rule set of the mechanical arguments (equiv.py)", "",
                  "Each mechanical argument below starts with its rule and lists the dataflow facts it used. The Rule column "
                  "of the tables gives the label counted here; R4-loop is the loop/loopnez clause of R4, counted apart from "
                  "the rest of R4 (its arguments start `Rule R4`).", "",
                  "| Rule | Survivors | Awaiting review | Statement and why it is sound |", "| --- | --- | --- | --- |"]
        lines += [f"| {rule} {statements[rule][0]} | {by_rule.get(rule, (0, 0))[0]} | {by_rule.get(rule, (0, 0))[1]} | {statements[rule][1]} |"
                  for rule in sorted(statements)]
        lines += [f"| hand-written | {by_rule.get('hand-written', (0, 0))[0]} | {by_rule.get('hand-written', (0, 0))[1]} | "
                  f"arguments written by the classifier, each to be read on its own |", ""]
    current = None
    for function, row in sorted(rows, key=lambda item: (item[0], int(item[1]["offset"], 16), item[1]["replacement"])):
        if function != current:
            current = function
            lines += ["", f"## {function}", "", "| Offset | Mutation class | Retail | Mutant | Class | Rule | Argument | Approval |",
                      "| --- | --- | --- | --- | --- | --- | --- | --- |"]
        label = "(a) equivalent" if row["class"] == "equivalent" else f"(b) outside-domain: {row['limit']}"
        argument = row["argument"] + (f" Domain limit: {row['limit_text']}" if "limit" in row else "")
        state = "pending" if row["approval"] == "pending" else f"{row['approval']['by']}, {row['approval']['at'][:10]}"
        lines.append(f"| {row['offset']} | {row.get('kind', 'instruction')} | `{row['was']}` ({row['original']}) | `{row['now']}` "
                     f"({row['replacement']}) | {label} | {equiv.rule_of(row['argument']) or 'hand-written'} | "
                     f"{argument.replace('|', '/')} | {state} |")
    if open_rows:
        lines += ["", "## Survivors without a class (fixture gaps: these fixtures are not ready)", "",
                  "No case kills these mutants and no argument classifies them. Each needs a case, or a class (a) or (b) argument, "
                  "before its fixture is ready again; nothing here can be approved as it stands.", "",
                  "| Function | Offset | Mutation class | Retail | Mutant |", "| --- | --- | --- | --- | --- |"]
        lines += [f"| {function} | {row['offset']} | {row.get('kind', 'instruction')} | `{row['was']}` ({row['original']}) | "
                  f"`{row['now']}` ({row['replacement']}) |"
                  for function, row in sorted(open_rows, key=lambda item: (item[0], int(item[1]["offset"], 16), item[1]["replacement"]))]
    if held and (held[0] or held[1]):
        rows_held, others, mutants = held
        lines += ["", "## Fixtures the case search holds back (not ready: no receipt, not counted above)", "",
                  f"{len(rows_held)} bodies whose instruction mutants are all caught or classified have mutants of the other classes "
                  f"that no searched case kills and no rule classifies.", "",
                  "| Function | Unclassified mutants (offset [class] retail -> mutant (identity)) |", "| --- | --- |"]
        lines += [f"| {function} | {'<br>'.join(text.replace('|', '/') for text in texts)} |" for function, texts in rows_held]
        lines += ["", f"{others} more bodies have unclassified instruction mutants ({mutants} mutants in all): they were not ready "
                      f"before this gate either, and the search does not go on to the other classes for them."]
    if closed:
        lines += ["", "## Fixture gaps closed (class (c): not survivors any more)", "",
                  "| Function | Offset | Retail -> mutant | Why it survived | What kills it now |", "| --- | --- | --- | --- | --- |"]
        lines += [f"| {gap['function']} | {gap['offset']} | `{gap['mutant']}` | {gap['survived']} | {gap['killed_by']} |" for gap in closed]
    return "\n".join(lines) + "\n"


def closed_gaps(families):
    """CLOSED_GAPS of the given family modules."""
    import importlib
    out = []
    for family in families:
        out += getattr(importlib.import_module(f".families.{family}", __package__), "CLOSED_GAPS", [])
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("review", "approve"):
        command = sub.add_parser(name)
        command.add_argument("--evidence", type=Path, required=True)
        if name == "approve":
            command.add_argument("--by", required=True)
            command.add_argument("--function", action="append")
    args = parser.parse_args()
    receipts = [json.loads(path.read_text()) for path in sorted((args.evidence / "preflight").glob("*.json"))]
    if superseded(args.evidence):
        parser.exit(2, f"survivors.py: {superseded(args.evidence)}; the sheet is kept as a record and nothing in it is open\n")
    if args.command == "review":
        families = sorted({r["family"] for r in receipts})
        (args.evidence / "survivors-review.md").write_text(review(receipts, closed_gaps(families), held_by_search(families)))
        print(f"{args.evidence / 'survivors-review.md'}: {sum(len(r.get('mutation_sweep', {}).get('survivors', ())) for r in receipts)} survivors")
    else:
        chosen = [r for r in receipts if not args.function or r["function"] in args.function]
        print(f"{approve(chosen, args.by, evidence=args.evidence)} approval(s) recorded; {approve.skipped} survivor(s) without a class skipped "
              f"(nothing to approve: their fixtures are not ready); rerun the pilot so receipts and the ledger pick them up")


if __name__ == "__main__":
    main()
