#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Hidden-check evidence: grade deliberate wrong-C mutants of a body's smoke source.

A family lists mutants as MUTANTS[function] = {label: (old, new) or ((old, new), ...)}, edits to the
function's smoke source (its `smoke` field).  Every mutant must be rejected: behavior_failure, or a
compile or link failure for an edit that breaks the build.  One the harness accepts is a hole.

Usage: mutants.py [NAME ...] [--json FILE]      (default: every body with mutants)
Exit status 1 if the unmodified source is not accepted or any mutant is.
"""
if __package__ in (None, ""):
    import sys
    from pathlib import Path
    _here = Path(__file__).resolve().parent
    sys.path[:] = [p for p in sys.path if Path(p or ".").resolve() != _here]
    sys.path.insert(0, str(_here.parent))
    __package__ = "oracle"

import argparse
import importlib
import json
import re
import tempfile
from pathlib import Path

from . import verify
from .targets import TARGETS


def mutants_of(name):
    module = importlib.import_module(f".families.{TARGETS[name].family}", __package__)
    return getattr(module, "MUTANTS", {}).get(name, {})


def absolute_includes(source, directory):
    """A copy of the source that compiles from another directory: its relative includes made absolute."""
    return re.sub(r'#include "(\.\./[^"]+)"', lambda m: f'#include "{(Path(directory) / m[1]).resolve()}"', source)


def mutate(source, edits, label):
    for old, new in (edits if isinstance(edits[0], tuple) else (edits,)):
        if old not in source:
            raise ValueError(f"mutant {label!r}: its anchor text is not in the smoke source")
        source = source.replace(old, new)
    return source


def describe(receipt, limit=2000):
    """The first difference of a rejected grade, and (issue 4) the differing field: argument, bytes, offset."""
    diagnostic = receipt.get("diagnostic")
    if isinstance(diagnostic, dict):
        where = "" if diagnostic["pass"] == "clean" else f" [{diagnostic['pass']} pass]"
        if "preempted_before_instruction" in diagnostic:
            where = f" [preempted before instruction {diagnostic['preempted_before_instruction']}]"
        text = f"case {receipt['case']}{where} {diagnostic['key']}: retail {diagnostic['retail']} candidate {diagnostic['candidate']}"
        if len(text) > limit:
            text = text[:limit] + " ..."
        return "\n".join([text] + [f"  {line}"[:limit] for line in diagnostic.get("detail") or ()])
    return str(diagnostic)[:limit]


def run(name, engine_names=None):
    """{"accepted": bool, "mutants": {label: {"outcome", "detail"}}} for one body."""
    spec = TARGETS[name]
    source = Path(spec.smoke).read_text()
    code, receipt = verify.run(name, spec.smoke, engine_names)
    result = dict(function=name, source=str(spec.smoke), outcome=receipt["outcome"], mutants={})
    if code:
        result["detail"] = describe(receipt)
    with tempfile.TemporaryDirectory() as work:
        for label, edits in mutants_of(name).items():
            path = Path(work) / f"{name}.c"
            path.write_text(absolute_includes(mutate(source, edits, label), Path(spec.smoke).parent))
            code, receipt = verify.run(name, path, engine_names)
            result["mutants"][label] = dict(outcome=receipt["outcome"], detail=describe(receipt) if code else None)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("names", nargs="*")
    parser.add_argument("--json", type=Path)
    args = parser.parse_args()
    names = args.names or [name for name in TARGETS if TARGETS[name].smoke and mutants_of(name)]
    failures, results = 0, []
    for name in names:
        result = run(name)
        results.append(result)
        print(f"{name}: smoke source {result['outcome'].upper()}" + (f" {result.get('detail')}" if result["outcome"] != "accepted" else ""))
        failures += result["outcome"] != "accepted"
        for label, row in result["mutants"].items():
            rejected = row["outcome"] in ("behavior_failure", "compile_failure", "link_failure")
            failures += not rejected
            print(f"   wrong C [{label}]: {'REJECTED' if rejected else row['outcome'].upper() + ' (hole!)'} {row['detail'] or ''}")
    if args.json:
        args.json.write_text(json.dumps(results, indent=2) + "\n")
    caught = sum(row["outcome"] == "behavior_failure" for result in results for row in result["mutants"].values())
    total = sum(len(result["mutants"]) for result in results)
    print(f"{len(names)} bodies, {caught} of {total} mutants rejected as behavior_failure, {failures} failure(s)")
    raise SystemExit(1 if failures else 0)


if __name__ == "__main__":
    main()
