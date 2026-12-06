#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Restore retail log text using the emulator's call-by-call log traces.

Run regress.py with C3_STRICT_LOGS=1 first. For each function that failed only
because its wifi_log calls differ, pair retail and C calls by position (same
count required). A differing format maps the C literal to the retail format;
a differing %s argument maps a C string literal to the retail string. A
mapping is applied only if it is consistent across all calls and the C
literal occurs verbatim in the function's source file. Numeric arguments that
differ are reported, never edited.

    C3_STRICT_LOGS=1 python3 -B tools/regress.py --report local/regress/strict.json
    python3 -B tools/fix_logs_from_traces.py local/regress/strict.json [--apply]
"""
import argparse
import json
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def c_literal(text):
    """A C string literal for text, escaping every non-printable byte."""
    out = []
    for ch in text:
        if ch in '\\"':
            out.append("\\" + ch)
        elif ch in "\n\t\r":
            out.append({"\n": "\\n", "\t": "\\t", "\r": "\\r"}[ch])
        elif ord(ch) < 32 or ord(ch) >= 127:
            out.append(f"\\{ord(ch):03o}")
        else:
            out.append(ch)
    return '"' + "".join(out) + '"'


def apply_by_site(path, retail, source, sites, apply):
    """Edit literals at the reported source line of each differing call."""
    per_line = {}
    for (rfmt, rvals), (cfmt, cvals), site in zip(retail, source, sites):
        name, _, line = site.rpartition(":")
        if name != path.name or not line.isdigit() or len(rvals) != len(cvals):
            return False
        pairs = [(cfmt, rfmt)] + [(c, r) for r, c in zip(rvals, cvals) if isinstance(r, str) and isinstance(c, str)]
        for old, new in pairs:
            if old == new:
                continue
            key = (int(line), old)
            if per_line.get(key, new) != new:
                return False  # one C call would need two retail texts: calls were merged
            per_line[key] = new
    lines = path.read_text().split("\n")
    for (number, old), new in sorted(per_line.items()):
        literal, replacement = c_literal(old), c_literal(new)
        # Confine the edit to the one statement that contains the reported line:
        # back to the previous statement end, forward to this statement's ';'.
        start = number - 1
        while start > 0 and not lines[start - 1].rstrip().endswith((";", "{", "}", ":")):
            start -= 1
        end = number - 1
        while end < len(lines) - 1 and not lines[end].rstrip().endswith(";"):
            end += 1
        window = "\n".join(lines[start:end + 1])
        if window.count(literal) != 1:
            window = re.sub(r'"[ \t]*\n\s*"', "", window)  # pieces split across lines
        if window.count(literal) == 1:
            lines[start:end + 1] = window.replace(literal, replacement).split("\n")
            continue
        # The message may be stored in a variable and logged elsewhere; a literal
        # that occurs exactly once in the file can only be this one.
        whole = "\n".join(lines)
        if whole.count(literal) != 1:
            return False
        lines = whole.replace(literal, replacement).split("\n")
    if apply:
        path.write_text("\n".join(lines))
    return True


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("report", type=Path)
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    failed = json.loads(args.report.read_text())["failed"]
    applied, skipped, numeric = [], Counter(), []
    for row in failed:
        detail = row.get("diagnostic_detail") or {}
        retail, source = detail.get("retail_logs"), detail.get("candidate_logs")
        if retail is None or detail.get("different_arena_bytes") or detail.get("return_expected") != detail.get("return_observed"):
            skipped["not a log-only difference"] += 1
            continue
        if len(retail) != len(source):
            skipped["different number of log calls"] += 1
            continue
        mapping, conflict, numbers = {}, False, False
        for (rfmt, rvals), (cfmt, cvals) in zip(retail, source):
            pairs = [(cfmt, rfmt)]
            if len(rvals) != len(cvals):
                conflict = True
                break
            for rv, cv in zip(rvals, cvals):
                if isinstance(rv, str) and isinstance(cv, str):
                    pairs.append((cv, rv))
                elif rv != cv:
                    numbers = True
            for old, new in pairs:
                if old != new:
                    if mapping.get(old, new) != new:
                        conflict = True
                    mapping[old] = new
        sites = detail.get("candidate_log_sites") or []
        if conflict and len(sites) == len(source):
            # Per-call-site edits: the same C literal may map to different
            # retail strings at different calls.
            if apply_by_site(ROOT / row["source"], retail, source, sites, args.apply):
                applied.append(dict(key=row["key"], edits=["(per call site)"]))
            else:
                skipped["inconsistent at one call site"] += 1
            continue
        if conflict:
            skipped["inconsistent mapping"] += 1
            continue
        if numbers:
            numeric.append(row["key"])
        if not mapping:
            skipped["formats equal (numeric differences only)"] += 1
            continue
        path = ROOT / row["source"]
        text = path.read_text()
        edits = [(c_literal(o), c_literal(n)) for o, n in mapping.items()]
        if any(text.count(o) == 0 for o, _ in edits):
            skipped["literal not verbatim in source"] += 1
            continue
        for o, n in edits:
            text = text.replace(o, n)
        if args.apply:
            path.write_text(text)
        applied.append(dict(key=row["key"], edits=edits))
    print(f"{'applied' if args.apply else 'would apply'} {len(applied)} functions; skipped {dict(skipped)}")
    if numeric:
        print(f"{len(numeric)} functions also log different numeric values (needs review): {' '.join(numeric[:20])}")
    for row in applied[:10]:
        print(f"  {row['key']}: " + "; ".join(f"{o} -> {n}" for o, n in row["edits"]))


if __name__ == "__main__":
    main()
