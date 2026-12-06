#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Put retail log text back into reconstructed sources where the mapping is unambiguous.

Reads a string_diff.py report. For each function whose C strings differ from
retail, pair retail and C strings by printf conversion signature; apply the
pairing only if every signature occurs exactly once on each side and each C
literal appears exactly once, verbatim, in the function's source file. Varargs
stay aligned because paired strings have identical conversions.

    python3 -B tools/restore_log_strings.py local/string-diff.json [--apply]

Re-run string_diff.py afterwards (the functions should drop out of its report)
and tools/regress.py --changed (behavior must still match retail).
"""
import argparse
import json
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HELPERS = ROOT / "targets/esp32c3/baseline/main/rate_helpers"
SPEC = re.compile(r"%[-+ #0]*\d*(?:\.\d+)?(?:hh|h|ll|l|z|j|t)?([diouxXcspfgeEG%])")


def signature(text):
    # %u/%i/%d all take an int-sized argument on RV32; keep %s, %p, %x distinct.
    return tuple({"i": "d", "u": "d"}.get(m.group(1), m.group(1)) for m in SPEC.finditer(text) if m.group(1) != "%")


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


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("report", type=Path)
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    rows = json.loads(args.report.read_text())["differing"]
    applied, skipped = [], Counter()
    for row in rows:
        retail, source = row["retail_only"], row["source_only"]
        by_sig_r, by_sig_s = {}, {}
        for text in retail:
            by_sig_r.setdefault(signature(text), []).append(text)
        for text in source:
            by_sig_s.setdefault(signature(text), []).append(text)
        # One-to-one only: a matching signature does not prove two strings belong
        # to the same call, so any repeated signature makes the pairing ambiguous.
        if len(retail) != len(source) or set(by_sig_r) != set(by_sig_s) or \
                any(len(v) != 1 for v in [*by_sig_r.values(), *by_sig_s.values()]):
            skipped["ambiguous pairing"] += 1
            continue
        pairs = {by_sig_s[sig][0]: by_sig_r[sig][0] for sig in by_sig_r}
        path = HELPERS / f"{row['function']}.c"
        if not path.exists():
            skipped["no single source file"] += 1
            continue
        text = path.read_text()
        edits = []
        for old, new in pairs.items():
            literal = c_literal(old)
            if text.count(literal) != 1:
                edits = None
                break
            edits.append((literal, c_literal(new)))
        if edits is None:
            skipped["literal not found verbatim (macro, __func__ or split)"] += 1
            continue
        for old, new in edits:
            text = text.replace(old, new)
        if args.apply:
            path.write_text(text)
        applied.append(dict(function=row["function"], edits=[[o, n] for o, n in edits]))
    print(f"{'applied' if args.apply else 'would apply'} {len(applied)} functions; skipped {dict(skipped)}")
    for row in applied[:8]:
        print(f"  {row['function']}: " + "; ".join(f"{o} -> {n}" for o, n in row["edits"]))


if __name__ == "__main__":
    main()
