#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Rewrite reconstructed assert reports to retail's "%s %d\\n" (file, line) form.

Retail net80211 reports failed assertions with wifi_log(..., "%s %d\\n",
"<source>.c", <line>) and then hangs, so no fixture or workload reaches them and
the strict-log oracle cannot check them. Reconstructions invented their own
formats ("%s:%d: invalid node", "Assertion failed at line %d", ...) and passed
the function name. Using a string_diff.py report, this finds functions whose
retail strings include "%s %d\\n" and a source file name, and rewrites calls
whose format takes (%s, %d) or a lone %d: the format becomes "%s %d\\n" and the
%s argument becomes the retail file name. The line-number argument is kept.
Anything else is listed for manual review.

    python3 -B tools/restore_assert_logs.py local/string-diff.json [--apply]
"""
import argparse
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HELPERS = ROOT / "targets/esp32c3/baseline/main/rate_helpers"
SPEC = re.compile(r"%[-+ #0]*\d*(?:\.\d+)?(?:hh|h|ll|l|z|j|t)?([diouxXcspfgeEG%])")
CALL = re.compile(r'\b(wifi_log\s*\(|LOG\s*\()')


def call_span(text, start):
    """Index just past the closing parenthesis of the call starting at start."""
    depth, i, quote = 0, start, None
    while i < len(text):
        ch = text[i]
        if quote:
            if ch == "\\":
                i += 2
                continue
            if ch == quote:
                quote = None
        elif ch in "\"'":
            quote = ch
        elif ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
            if depth == 0:
                return i + 1
        i += 1
    return None


def split_args(inner):
    args, depth, quote, cur = [], 0, None, ""
    i = 0
    while i < len(inner):
        ch = inner[i]
        if quote:
            cur += ch
            if ch == "\\":
                cur += inner[i + 1]
                i += 2
                continue
            if ch == quote:
                quote = None
        elif ch in "\"'":
            quote = ch
            cur += ch
        elif ch in "([{":
            depth += 1
            cur += ch
        elif ch in ")]}":
            depth -= 1
            cur += ch
        elif ch == "," and depth == 0:
            args.append(cur)
            cur = ""
        else:
            cur += ch
        i += 1
    args.append(cur)
    return args


def literal_value(arg):
    pieces = re.findall(r'"((?:[^"\\]|\\.)*)"', arg)
    if not pieces or re.sub(r'"((?:[^"\\]|\\.)*)"', "", arg).strip():
        return None
    return bytes("".join(pieces), "utf-8").decode("unicode_escape")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("report", type=Path)
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    rows = json.loads(args.report.read_text())["differing"]
    changed, review = [], []
    for row in rows:
        retail = row["retail_only"] + row.get("retail_common", [])
        if "%s %d\n" not in row["retail_only"]:
            continue
        files = [s for s in row["retail_only"] if s.endswith(".c")]
        path = HELPERS / f"{row['function']}.c"
        if len(files) > 1 or not path.exists():
            review.append((row["function"], "no single source file or retail file name"))
            continue
        source_only = set(row["source_only"])
        text = path.read_text()
        out, pos, edits = [], 0, 0
        for match in CALL.finditer(text):
            end = call_span(text, match.end() - 1)
            if end is None or match.start() < pos:
                continue
            inner = text[match.end():end - 1]
            parts = split_args(inner)
            fmt_index = next((i for i, a in enumerate(parts) if literal_value(a) is not None), None)
            if fmt_index is None:
                continue
            fmt = literal_value(parts[fmt_index])
            if fmt not in source_only or fmt == "%s %d\n":
                continue
            convs = [m.group(1) for m in SPEC.finditer(fmt) if m.group(1) != "%"]
            rest = parts[fmt_index + 1:]
            existing = literal_value(rest[0]) if rest else None
            if files:
                file_arg = f' "{files[0]}"'
            elif existing and existing.endswith(".c"):
                file_arg = rest[0]  # the C already passes retail's file name
            else:
                review.append((row["function"], f"retail file name unknown for {fmt!r}"))
                continue
            if convs in (["s", "d"], ["s", "u"]) and len(rest) == 2:
                new = parts[:fmt_index] + [' "%s %d\\n"', file_arg, rest[1]]
            elif convs in (["d"], ["u"]) and len(rest) == 1:
                new = parts[:fmt_index] + [' "%s %d\\n"', file_arg, rest[0]]
            else:
                review.append((row["function"], f"unhandled assert format {fmt!r} with {len(rest)} args"))
                continue
            out.append(text[pos:match.end()] + ",".join(new) + ")")
            pos = end
            edits += 1
        if edits:
            out.append(text[pos:])
            if args.apply:
                path.write_text("".join(out))
            changed.append((row["function"], edits))
    print(f"{'rewrote' if args.apply else 'would rewrite'} {sum(n for _, n in changed)} calls in {len(changed)} functions")
    for name, why in review:
        print(f"  review {name}: {why}")


if __name__ == "__main__":
    main()
