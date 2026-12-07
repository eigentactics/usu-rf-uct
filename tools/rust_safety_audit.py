#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Safety posture of the ESP32-C3 Rust libnet80211, per source module, as a ratchet.

The owner's direction (2026-12-06) is a robust, secure Rust libnet80211: `unsafe` confined to a
documented ABI boundary per member, input paths free of panicking indexing and unchecked
arithmetic, and no panic machinery in the shipped archive (tools/audit_c3_net80211.py checks the
last one on every tier-2 archive build). This audit makes the source-level part reviewable:

  unsafe_blocks         `unsafe {` blocks in the module
  undocumented_unsafe   those without a `// SAFETY:` comment on one of the four preceding lines
  unsafe_fns            `unsafe fn` definitions (including `unsafe extern "C" fn`)
  denies                module-level `#![deny(...)]` lints (clippy::indexing_slicing,
                        clippy::arithmetic_side_effects, clippy::unwrap_used are the input-path set)

`check` compares the tree with targets/esp32c3/rust/safety-baseline.json and fails if any module
gains undocumented unsafe blocks or loses a deny, or if a module absent from the baseline is not
fully documented with all three input-path denies. Improvements pass; run `baseline` to record
them, so the numbers only go down.

    python3 -B tools/rust_safety_audit.py report
    python3 -B tools/rust_safety_audit.py check
    python3 -B tools/rust_safety_audit.py baseline
"""
import argparse
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "targets/esp32c3/rust/src"
BASELINE = ROOT / "targets/esp32c3/rust/safety-baseline.json"
INPUT_PATH_DENIES = ("clippy::arithmetic_side_effects", "clippy::indexing_slicing", "clippy::unwrap_used")
UNSAFE_BLOCK = re.compile(r"\bunsafe\s*\{")
UNSAFE_FN = re.compile(r"\bunsafe\s+(?:extern\s+\"C\"\s+)?fn\b")
DENY = re.compile(r"^#!\[deny\(([^)]*)\)\]", re.M)
SAFETY = "// SAFETY:"


def strip_comment(line):
    return line.split("//", 1)[0]


def module_posture(text):
    lines = text.splitlines()
    blocks = undocumented = 0
    for index, line in enumerate(lines):
        code = strip_comment(line)
        count = len(UNSAFE_BLOCK.findall(code))
        if not count:
            continue
        blocks += count
        context = lines[max(0, index - 4):index + 1]
        if not any(SAFETY in previous for previous in context):
            undocumented += count
    denies = sorted({lint.strip() for group in DENY.findall(text) for lint in group.split(",") if lint.strip()})
    return {
        "lines": len(lines),
        "unsafe_blocks": blocks,
        "undocumented_unsafe": undocumented,
        "unsafe_fns": sum(len(UNSAFE_FN.findall(strip_comment(line))) for line in lines),
        "denies": denies,
    }


def report(source=SOURCE):
    return {path.name: module_posture(path.read_text()) for path in sorted(Path(source).glob("*.rs"))}


def check(current, baseline):
    problems = []
    for module, row in sorted(current.items()):
        old = baseline.get(module)
        if old is None:
            if row["undocumented_unsafe"]:
                problems.append(f"{module}: new module has {row['undocumented_unsafe']} unsafe blocks without // SAFETY:")
            missing = sorted(set(INPUT_PATH_DENIES) - set(row["denies"]))
            if missing:
                problems.append(f"{module}: new module lacks #![deny({', '.join(missing)})]")
            continue
        if row["undocumented_unsafe"] > old["undocumented_unsafe"]:
            problems.append(f"{module}: undocumented unsafe blocks rose from {old['undocumented_unsafe']} "
                            f"to {row['undocumented_unsafe']}")
        lost = sorted(set(old["denies"]) - set(row["denies"]))
        if lost:
            problems.append(f"{module}: lost #![deny({', '.join(lost)})]")
    return problems


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", choices=("report", "check", "baseline"))
    args = parser.parse_args()
    current = report()
    if args.command == "baseline":
        BASELINE.write_text(json.dumps(current, indent=2) + "\n")
    if args.command in ("report", "baseline"):
        total = {key: sum(row[key] for row in current.values())
                 for key in ("lines", "unsafe_blocks", "undocumented_unsafe", "unsafe_fns")}
        for module, row in current.items():
            print(f"{module:32} {row['unsafe_blocks']:5} unsafe, {row['undocumented_unsafe']:5} undocumented, "
                  f"denies: {', '.join(row['denies']) or '-'}")
        print(f"total: {total}")
        return 0
    problems = check(current, json.loads(BASELINE.read_text()))
    for problem in problems:
        print(problem)
    print(f"rust safety ratchet: {len(current)} modules, {len(problems)} problem(s)")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
