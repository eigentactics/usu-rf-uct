#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""C3 evidence-strength audit against the RV32 verifier's exemption table (2026-12-06 audit).

The verifier (oracle/rv32/verify.py, `assert_hangs`) excuses retail branch sites that no case reached
both ways; each line's comment classifies them (case_exemptions.py): "(a) assert/hang exit",
"N never executed", "N one-way, not reached by ... search", or "(x) N in another function of the same
section" (sites outside the body, which the body's branch count does not include). Only a reviewed
proof in tools/infeasible_sites.json makes such a site count toward `strong` (ledger README).

  check     tier 1, hermetic. (1) No `strong` C3 entry, libnet80211 included (enforced since the
            Rust lane's 2026-12-06 re-grade cleared it), may have an exemption-table site without a
            reviewed proof, unless its line is "(x)"-only. (2) The total of "never executed" sites
            and the count of `unreproduced` entries may only go down: neither may exceed
            tools/strength_audit_baseline.json (a ratchet; lower the baseline when one drops).
            The count of raw-derived C3 grading receipts may only go up (a floor in the same file).
            (3) A `revoked` body is not linked as C unsaid: a ROM-bound one must not be selected by
            the ROM-override build (the mask ROM copy runs), and README.md's "Known-divergent C in
            the removal images:" line must name exactly the others.
            (4) The Rust ledger (ledger/esp32c3-rust.json; its coverage is counted from raw branch
            edges and never uses the exemption table): a `strong` entry has every branch both ways;
            every entry's reduced receipt is accepted, with the empty-body mutant caught and no
            survivor, and states the ledger's branch coverage and strength; its `unreproduced` count
            may only go down (rust_unreproduced_entries).
  apply     the 2026-12-06 audit's downgrade-only rules, from a regress.py report of the affected
            entries: R1 an entry with never-executed sites whose empty-body negative control
            survives -> `none`; R2 a `strong` entry with unproven sites -> `partial`; R3 a `strong`
            entry without measured branches stays `strong` only if --branchless lists it (retail
            disassembly has no conditional branch) and its negative control is caught, else
            `unmeasured`. An affected entry that today's oracle does not accept becomes `unreproduced`,
            whatever else applies (coordinator ruling 2026-12-07). Coverage never changes; notes get a dated qualification. Writes the
            audit file (every entry, rule, before/after, the re-grade queue, whole first).

    python3 -B tools/strength_audit.py check
    python3 -B tools/strength_audit.py apply REPORT --branchless KEY... --out evidence/c3-strength-audit-01/audit.json [--write]
"""
import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
VERIFY = ROOT / "oracle/rv32/verify.py"
LEDGER = ROOT / "ledger/esp32c3.json"
RUST_LEDGER = ROOT / "ledger/esp32c3-rust.json"
RUST_RECEIPTS = ROOT / "ledger/receipts/esp32c3-rust"
BASELINE = ROOT / "tools/strength_audit_baseline.json"
LINE = re.compile(r'^\s+"([^"]+)":\s*\{([^}]*)\},?\s*(?:#\s*(.*))?$')
NEVER = re.compile(r"(\d+) never executed")
DATE = "2026-12-06"
STRENGTH_ORDER = ("strong", "partial", "unmeasured", "none", "unreproduced", "revoked")  # downgrade-only: later is weaker
MANIFEST = ROOT / "oracle/case-manifest.json"


def exemption_table(text=None):
    """{name: (sites, comment)} of verify.py's assert_hangs table."""
    lines = (VERIFY.read_text() if text is None else text).split("\n")
    start = next(i for i, line in enumerate(lines) if line.strip() == "assert_hangs = {")
    table = {}
    for line in lines[start + 1:]:
        if line.strip() == "}":
            break
        m = LINE.match(line)
        if m:
            table[m[1]] = ({int(s, 16) for s in re.findall(r"0x[0-9a-fA-F]+", m[2])}, m[3] or "")
    return table


def archive(entry):
    return entry.get("archive", "libnet80211.a").split("/")[-1]


def matches(entry, comment):
    """The comment's archive prefix ("libbtdm_app: ...") names the entry's archive, when it has one."""
    prefix = comment.split(":", 1)[0] if ":" in comment else ""
    return not prefix.startswith("lib") or prefix + ".a" == archive(entry)


def outside_only(comment):
    body = comment.split(":", 1)[-1]
    return "(x)" in body and not any(k in body for k in ("assert/hang", "never executed", "one-way"))


def never_executed(table):
    return sum(int(m[1]) for _, comment in table.values() for m in NEVER.finditer(comment))


def unproven(name, entry, table, proven):
    """Exemption-table sites of NAME without a reviewed proof ([] if none, or the line is "(x)"-only)."""
    if name not in table:
        return []
    sites, comment = table[name]
    if not matches(entry, comment) or outside_only(comment):
        return []
    have = proven.get(name, {})
    return sorted(s for s in sites if hex(s) not in have)


def violations(ledger, table, proven, fenced=False):
    """Strong entries with unproven sites: outside libnet80211 (the Rust lane's fence), or only inside it."""
    return {name: sites for name, entry in ledger["entries"].items()
            if (archive(entry) == "libnet80211.a") == fenced
            and entry.get("evidence_strength") == "strong" and (sites := unproven(name, entry, table, proven))}


def rust_problems(rust, receipts):
    """Rust ledger strength: strong means every branch both ways; each receipt was accepted with the
    empty-body mutant caught and no survivor, and agrees with the ledger's coverage and strength."""
    problems = []
    for name, entry in sorted(rust["entries"].items()):
        strength, coverage = entry.get("evidence_strength"), entry.get("branch_coverage")
        if strength == "strong":
            both, _, total = (coverage or "").partition("/")
            if not (both.isdigit() and both == total):
                problems.append(f"Rust {name}: strong with branch coverage {coverage!r}")
        if strength in ("unreproduced", "revoked"):
            continue
        path = receipts / f"{name}.json"
        if not path.is_file():
            problems.append(f"Rust {name}: no reduced receipt")
            continue
        receipt = json.loads(path.read_text())
        sweep = receipt.get("mutation_sweep") or {}
        if receipt.get("outcome") != "accepted" or sweep.get("caught", 0) < 1 or sweep.get("survivors") != 0:
            problems.append(f"Rust {name}: receipt not accepted with the empty-body mutant caught "
                            f"(outcome {receipt.get('outcome')!r}, mutation_sweep {sweep})")
        if (receipt.get("branch_coverage"), receipt.get("evidence_strength")) != (coverage, strength):
            problems.append(f"Rust {name}: ledger says {strength} {coverage}, receipt says "
                            f"{receipt.get('evidence_strength')} {receipt.get('branch_coverage')}")
    return problems


def reviewed():
    sys.path.insert(0, str(ROOT / "tools"))
    import ledger_sync
    return ledger_sync.reviewed_infeasible()


README = ROOT / "README.md"
DIVERGENT = re.compile(r"(?m)^Known-divergent C in the removal images: (.*)$")


def revoked_problems(ledger, readme_text, rom_selected):
    """A revoked body (today's oracle shows its C diverging from retail) may not be linked as C
    without saying so. ROM-bound ones fall back to the mask ROM: the ROM-override build must not select
    them. The others have no fallback that keeps their archive out of the link, so README.md's
    "Known-divergent C in the removal images:" line must name exactly them."""
    problems = []
    revoked = {k: e for k, e in ledger["entries"].items() if e.get("evidence_strength") == "revoked"}
    for name in sorted(k for k, e in revoked.items() if e.get("runs_from") == "rom" and k in rom_selected):
        problems.append(f"{name}: revoked but selected for the ROM override (it must stay on mask ROM)")
    linked = {k for k, e in revoked.items() if e.get("runs_from") != "rom"}
    m = DIVERGENT.search(readme_text)
    named = set(re.findall(r"`([^`]+)`", m[1])) if m else set()
    if named != linked:
        problems.append(f"README 'Known-divergent C in the removal images' names {sorted(named)}; "
                        f"the revoked bodies linked as C are {sorted(linked)}")
    return problems


def rom_override_selection():
    sys.path.insert(0, str(ROOT / "tools/rom-override"))
    import rom_override
    return set(rom_override.select(rom_override.load_bodies(bt=True))) | set(rom_override.select(rom_override.load_bodies()))


def check():
    ledger = json.loads(LEDGER.read_text())
    table = exemption_table()
    proven = reviewed()
    unproven_strong = {**violations(ledger, table, proven), **violations(ledger, table, proven, fenced=True)}
    problems = [f"{name}: strong with unproven exemption sites {[hex(s) for s in sites]}"
                for name, sites in sorted(unproven_strong.items())]
    problems += revoked_problems(ledger, README.read_text(), rom_override_selection())
    base = json.loads(BASELINE.read_text())
    rust = json.loads(RUST_LEDGER.read_text())
    problems += rust_problems(rust, RUST_RECEIPTS)
    rust_unrep = sum(e.get("evidence_strength") == "unreproduced" for e in rust["entries"].values())
    rust_ceiling = base.get("rust_unreproduced_entries", 0)
    if rust_unrep > rust_ceiling:
        problems.append(f"Rust unreproduced entries rose to {rust_unrep} (ratchet {rust_ceiling}); re-grade, don't add")
    total, ceiling = never_executed(table), base["never_executed_sites"]
    if total > ceiling:
        problems.append(f"never-executed exemption sites rose to {total} (ratchet {ceiling}); add cases, don't add exemptions")
    raw = sum(not json.loads(p.read_text()).get("historical") for p in (ROOT / "ledger/receipts/esp32c3").glob("*.json"))
    if raw < base.get("raw_receipts", 0):
        problems.append(f"C3 raw-derived grading receipts fell to {raw} (ratchet {base['raw_receipts']}); don't revert receipts to historical")
    unrep = sum(e.get("evidence_strength") == "unreproduced" for e in ledger["entries"].values())
    if unrep > base["unreproduced_entries"]:
        problems.append(f"unreproduced entries rose to {unrep} (ratchet {base['unreproduced_entries']}); re-grade, don't add")
    for p in problems:
        print(p)
    print(f"strength audit: {len(problems)} problem(s); never-executed exemption sites {total} (ratchet {ceiling}); "
          f"unreproduced {unrep} (ratchet {base['unreproduced_entries']}); raw receipts {raw} (floor {base.get('raw_receipts', 0)}); "
          f"Rust: {len(rust['entries'])} entries, unreproduced {rust_unrep} (ratchet {rust_ceiling})")
    return 1 if problems else 0


def weaker(before, after):
    return STRENGTH_ORDER.index(after) > STRENGTH_ORDER.index(before or "strong")


def failure_class(row, pools):
    """Why today's oracle does not reproduce the recorded grade, with the case pool involved."""
    detail = str(row.get("diagnostic") or "")
    if row["outcome"] == "behavior_failure":
        return f"behaviour: today's oracle sees a difference from retail ({detail[:80]})"
    if not pools:
        return f"no pool in manifest: the fixture has no searched case pool ({row['outcome']}: {detail[:60]})"
    return (f"pool regenerates but lacks cases/outcomes: {', '.join(sorted(pools))} regenerated from the manifest "
            f"does not reproduce the recorded grade ({row['outcome']}: {detail[:60]})")


def apply(report, branchless, out, write):
    ledger = json.loads(LEDGER.read_text())
    entries = ledger["entries"]
    table = exemption_table()
    proven = reviewed()
    graded = {row["key"]: row for row in json.loads(Path(report).read_text())["results"]}
    pools = {}
    for row in json.loads(MANIFEST.read_text())["rv32"]:
        pools.setdefault(row["function"], []).append(row["file"])
    rows = []
    for name, entry in sorted(entries.items()):
        if archive(entry) == "libnet80211.a":
            continue  # the Rust lane's fence
        before = entry.get("evidence_strength")
        sites, comment = table.get(name, (set(), ""))
        if comment and not matches(entry, comment):
            sites, comment = set(), ""
        never = sum(int(m[1]) for m in NEVER.finditer(comment))
        total = entry.get("branch_coverage", "").split("/")[-1] or None
        rule, after, why = None, before, None
        if never:
            row = graded.get(name)
            if row is None:
                rule, why = "R1", "not graded in this audit's report"
            elif row["outcome"] != "accepted":
                rule, after, why = "R1", "unreproduced", failure_class(row, pools.get(name))
            elif row.get("negative_control") is False:
                rule, after, why = "R1", "none", "the empty-body negative control survives"
            else:
                rule, why = "R1", "negative control caught"
        if before == "strong" and after != "unreproduced":
            if unproven(name, entry, table, proven):
                rule, after, why = "R2", "partial", "exemption-table sites without a reviewed proof"
            elif not entry.get("branch_coverage") and name in graded:
                row = graded[name]
                caught = row.get("negative_control") is not False and row["outcome"] == "accepted"
                if name in branchless and caught:
                    rule, why = "R3", "retail disassembly has no conditional branch; negative control caught"
                else:
                    rule, after, why = "R3", "unmeasured", "no measured branch edges"
        if rule is None:
            continue
        if after != before and not weaker(before, after):
            after = before  # downgrade-only
        rows.append({"key": name, "archive": archive(entry), "member": entry.get("member"),
                     "coverage": entry["coverage"], "rule": rule, "before": before, "after": after, "why": why,
                     "never_executed": never, "branch_sites": int(total) if total else None})
        if write and after != before:
            entry["evidence_strength"] = after
        if write and (after != before or never):
            notes = []
            if never:
                notes.append(f"{DATE} audit: oracle cases never executed {never} of {total or '?'} branch sites")
            if after != before:
                notes.append(f"{DATE} audit: evidence_strength {before} -> {after} ({why})")
            for note in notes:
                if note not in (entry.get("notes") or ""):
                    entry["notes"] = ((entry.get("notes") or "") + " " + note).strip()
    queue = sorted((r for r in rows if r["after"] != r["before"] or r["never_executed"]),
                   key=lambda r: (r["after"] != "unreproduced", r["coverage"] != "whole", r["archive"], r["key"]))
    result = {"schema": "c3-strength-audit/1", "date": DATE,
              "rules": {"R1": "never-executed exemption sites: empty-body negative control survives -> none",
                        "R2": "strong with exemption-table sites lacking a reviewed proof -> partial",
                        "R3": "strong without measured branches: strong only if branchless in retail and the "
                              "negative control is caught, else unmeasured",
                        "R4": "coverage unchanged", "R5": "notes date-qualified"},
              "counts": {rule: {"entries": sum(r["rule"] == rule for r in rows),
                                "changed": sum(r["rule"] == rule and r["after"] != r["before"] for r in rows)}
                         for rule in ("R1", "R2", "R3")},
              "never_executed_sites": never_executed(table),
              "unreproduced": {cls: sorted(r["key"] for r in rows if r["after"] == "unreproduced" and r["why"].startswith(cls))
                               for cls in ("behaviour", "pool regenerates", "no pool")},
              "entries": rows,
              "regrade_queue": [r["key"] for r in queue]}
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    Path(out).write_text(json.dumps(result, indent=1) + "\n")
    if write:
        LEDGER.write_text(json.dumps(ledger, indent=2) + "\n")
    print(json.dumps(result["counts"]), f"queue {len(queue)}", "written" if write else "(dry run)")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="command", required=True)
    sub.add_parser("check")
    a = sub.add_parser("apply")
    a.add_argument("report")
    a.add_argument("--branchless", nargs="*", default=[])
    a.add_argument("--out", required=True)
    a.add_argument("--write", action="store_true")
    args = ap.parse_args(argv)
    if args.command == "check":
        return check()
    return apply(args.report, set(args.branchless), args.out, args.write)


if __name__ == "__main__":
    sys.exit(main())
