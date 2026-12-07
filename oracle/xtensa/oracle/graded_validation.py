#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Fixture validation of kind "graded-source" (coordinator ruling, 2026-12-06).

Where no C3 source and no coordinator smoke source can validate a fixture, the graded source itself
can, provided the fixture also rejects mechanical wrong-C mutants of it:
  base     the exact hash-bound graded source: the ledger entry's `source` whose bytes still hash to its
           `source_sha256`, or --source FILE (a body not yet recorded, or a new source replacing a revoked one; the
           record names that file and its hash).  It must be accepted.
  mutants  every single edit the operators below make inside the target function's body (comments, string
           literals and preprocessor lines left alone), each graded as a candidate.  Every one must be
           rejected: behavior_failure, or a compile or link failure.
  pass     base accepted and every mutant rejected.  An accepted mutant is a fixture hole: the validation is
           not recorded, and the mutant is listed for a killing case or for survivor review.
Operators (the wrong-C operators of smoke validation, made mechanical):
  return-0     `return E;` -> `return 0;` (E not already 0)
  constant     an integer literal N -> N + 1
  compare      == <-> !=,  < <-> <=,  > <-> >=
  arith        binary + <-> -,  binary & <-> |,  ^ -> |
  delete       an expression statement that calls or assigns (not a declaration) -> `;`
A mutant whose object compiles to exactly the base's (objdump -dr -s equal: same code, data and relocations; for
example a slot offset +1 that the source divides by 4) is not a mutant of the machine code: it is listed as
identical_object, neither graded nor counted.  An accepted mutant that a reviewer other than its author approved as
equivalent (graded-source-equivalents.json, bound to the function, the base's SHA-256, the mutated text's SHA-256
and the argument's SHA-256) is listed as reviewed_equivalent and not counted either; any other is a hole.  The record in fixture-validations.json is bound to the fixture
digest like any other, and says how many mutants were tried and rejected.

Usage: graded_validation.py NAME [NAME ...] [--source FILE] [--jobs N] [--json FILE] [--record]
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
import re
import tempfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from . import layout, ledger, mutants, validations, verify

KIND = "graded-source"
EQUIVALENTS = layout.HERE / "graded-source-equivalents.json"
AUTHOR = "claude lane worker s3-e0"          # who writes the C-level equivalence arguments; never their approver
REJECTED = ("behavior_failure", "compile_failure", "link_failure")
DECLARATION = re.compile(r"\s*(?:static\s+|const\s+|volatile\s+|register\s+)*(?:unsigned\s+|signed\s+)?"
                         r"(?:u?int(?:8|16|32|64)_t|int|char|short|long|bool|float|double|size_t|uintptr_t|struct\s+\w+|\w+_t)\b[\s*]*\w+\s*(?:\[|=|;|,)")


def _mask(text):
    """`text` with comments, string and character literals and preprocessor lines blanked (same length), so the
    operators never edit them."""
    out, i, n = list(text), 0, len(text)
    def blank(a, b):
        for k in range(a, b):
            if out[k] != "\n":
                out[k] = " "
    while i < n:
        if text.startswith("//", i):
            j = text.find("\n", i); j = n if j < 0 else j; blank(i, j); i = j
        elif text.startswith("/*", i):
            j = text.find("*/", i + 2); j = n if j < 0 else j + 2; blank(i, j); i = j
        elif text[i] in "\"'":
            j = i + 1
            while j < n and text[j] != text[i]:
                j += 2 if text[j] == "\\" else 1
            blank(i, j + 1); i = j + 1
        elif text[i] == "#" and (i == 0 or text[i - 1] == "\n" or text[:i].rsplit("\n", 1)[-1].strip() == ""):
            j = i
            while True:
                j = text.find("\n", j); j = n if j < 0 else j
                if j < n and text[j - 1] == "\\":
                    j += 1; continue
                break
            blank(i, j); i = j
        else:
            i += 1
    return "".join(out)


def body_range(text, name):
    """(start, end) of the braces of function `name`'s definition in `text` (start at '{', end after '}')."""
    masked = _mask(text)
    for found in re.finditer(rf"\b{re.escape(name)}\s*\(", masked):
        close, depth = found.end(), 1
        while close < len(masked) and depth:
            depth += {"(": 1, ")": -1}.get(masked[close], 0); close += 1
        after = re.match(r"\s*(?:__attribute__\s*\(\(.*?\)\)\s*)*\{", masked[close:], re.S)
        if not after:
            continue                                    # a declaration or a call, not the definition
        start = close + after.end() - 1
        depth, end = 0, start
        while end < len(masked):
            depth += {"{": 1, "}": -1}.get(masked[end], 0); end += 1
            if not depth:
                return start, end
    raise ValueError(f"no definition of {name} in the source")


def _binary(masked, at):
    """Is the operator at `at` binary (its left neighbour ends an operand)?"""
    left = masked[:at].rstrip()
    return bool(left) and (left[-1].isalnum() or left[-1] in "_)]")


def operators(text, name):
    """[(label, mutated text)]: every single edit the operators make inside the function body, in source order."""
    start, end = body_range(text, name)
    masked = _mask(text)
    out, seen = [], set()

    def add(label, a, b, new):
        mutated = text[:a] + new + text[b:]
        if mutated != text and mutated not in seen:
            seen.add(mutated)
            line = text.count("\n", 0, a) + 1
            column = a - (text.rfind("\n", 0, a) + 1) + 1
            out.append((f"{label} @L{line}:{column}: `{text[a:b]}` -> `{new}`", mutated))

    region = masked[start:end]
    for found in re.finditer(r"\breturn\b\s*([^;]+);", region):
        if found.group(1).strip() not in ("0", "0u", "0U"):
            add("return-0", start + found.start(1), start + found.end(1), "0")
    for found in re.finditer(r"(?<![\w.])(0[xX][0-9a-fA-F]+|\d+)([uUlL]*)(?![\w.])", region):
        token = found.group(1)
        value = int(token, 16) if token[:2].lower() == "0x" else int(token)
        new = (f"0x{value + 1:x}" if token[:2].lower() == "0x" else str(value + 1))
        add("constant", start + found.start(1), start + found.end(1), new)
    swaps = {"==": "!=", "!=": "==", "<=": "<", ">=": ">", "<": "<=", ">": ">="}
    for found in re.finditer(r"==|!=|<=|>=|(?<![<>\-])<(?![<=])|(?<![<>\-])>(?![>=])", region):
        op = found.group(0)
        if op in ("<", ">") and not _binary(masked, start + found.start()):
            continue
        add("compare", start + found.start(), start + found.end(), swaps[op])
    for found in re.finditer(r"(?<![+&|^=!<>])([+&^-])(?![+&|=>-])", region):
        op = found.group(1)
        if op != "^" and not _binary(masked, start + found.start()):
            continue                                  # unary +, -, & (address of)
        add("arith", start + found.start(), start + found.end(), {"+": "-", "-": "+", "&": "|", "^": "|"}[op])
    for found in re.finditer(r"(?:(?<=[;{}])|^)([ \t]*)([^;{}]*?);", region, re.M):
        statement = found.group(2)
        if not statement.strip() or re.match(r"\s*(return|break|continue|goto|case|default|else|if|for|while|do)\b", statement):
            continue
        if DECLARATION.match(statement):
            continue
        if "(" in statement or re.search(r"(?<![=!<>])=(?!=)|\+\+|--|[+\-*/&|^]=", statement):
            lead = len(statement) - len(statement.lstrip())
            add("delete", start + found.start(2) + lead, start + found.end(2) + 1, ";")
    return out


def object_listing(path, work):
    """The disassembly with relocations of `path` compiled exactly as a candidate is (layout.CFLAGS), without the
    file-name line: equal listings mean equal machine code, data and relocations.  None if it does not compile."""
    import subprocess
    out = Path(work) / "listing.o"
    done = subprocess.run([str(layout.tool("gcc")), *layout.CFLAGS, "-c", str(path), "-o", str(out)], capture_output=True, text=True)
    if done.returncode:
        return None
    listing = subprocess.run([str(layout.tool("objdump")), "-dr", "-s", str(out)], capture_output=True, text=True, check=True).stdout
    return "\n".join(line for line in listing.splitlines() if "file format" not in line)


def mutated_sha256(text):
    return hashlib.sha256(text.encode()).hexdigest()


def equivalents(path=None):
    """{(function, source_sha256, mutated_sha256): row} of the reviewed C-level equivalent mutants: an accepted mutant
    that a reviewer other than AUTHOR approved as computing exactly what the base computes in the documented domain."""
    path = Path(path or EQUIVALENTS)
    rows = json.loads(path.read_text())["equivalents"] if path.is_file() else []
    out = {}
    for row in rows:
        if not row.get("approved_by") or row["approved_by"] == AUTHOR or row.get("author") != AUTHOR:
            continue                                  # unapproved, self-approved or of unknown authorship: not counted
        if hashlib.sha256(row["argument"].encode()).hexdigest() != row["argument_sha256"]:
            continue                                  # an edited argument voids its approval
        out[(row["function"], row["source_sha256"], row["mutated_sha256"])] = row
    return out


def validate(name, source=None, engine_names=None):
    """Grade the base and its mutants.  {"function", "source", "source_sha256", "base", "mutants": {mutated_sha256: {label, outcome}},
    "holes": [labels accepted], "passed": bool, "receipt": the base receipt (accepted) or None}."""
    entry = ledger.load()["entries"].get(name)
    explicit = source is not None
    if source is None:
        if not entry:
            raise ValueError(f"{name}: no ledger entry; name the graded source with --source")
        source = layout.REPO / ledger.source_path(entry)
    source = Path(source).resolve()
    digest = hashlib.sha256(source.read_bytes()).hexdigest()
    if entry and not explicit and entry["source_sha256"] != digest:
        raise ValueError(f"{name}: {source} no longer has the graded bytes (ledger source_sha256 {entry['source_sha256'][:12]})")
    code, base = verify.run(name, source, engine_names)
    shown = str(source.relative_to(layout.REPO)) if layout.REPO in source.parents else str(source)
    result = dict(function=name, source=shown, source_sha256=digest,
                  base=base["outcome"], dual_engine=base.get("dual_engine"), engines=base.get("engines"),
                  mutants={}, holes=[], passed=False, receipt=None)
    if code:
        result["detail"] = mutants.describe(base)
        return result
    text = source.read_text()
    result["identical_object"], result["reviewed_equivalent"], result["hole_sha256"] = [], [], {}
    reviewed = equivalents()
    with tempfile.TemporaryDirectory() as work:
        path = Path(work) / source.name
        path.write_text(mutants.absolute_includes(text, source.parent))
        base_listing = object_listing(path, work)
        for label, mutated in operators(text, name):
            path.write_text(mutants.absolute_includes(mutated, source.parent))
            if base_listing is not None and object_listing(path, work) == base_listing:
                result["identical_object"].append(label)      # the same machine code: not a mutant at all
                continue
            _, receipt = verify.run(name, path, engine_names)
            # keyed by the mutated text's SHA-256: two edits can share a label's words (review 02: `0` -> `1` twice on L21)
            result["mutants"][mutated_sha256(mutated)] = dict(label=label, outcome=receipt["outcome"])
            if receipt["outcome"] not in REJECTED:
                if (name, digest, mutated_sha256(mutated)) in reviewed:
                    result["reviewed_equivalent"].append(label)
                else:
                    result["holes"].append(label)
                    result["hole_sha256"][mutated_sha256(mutated)] = label
    # the dual-engine rule: a base grade without both engines in agreement (Unicorn "pending") passes nothing
    result["passed"] = bool(result["mutants"]) and not result["holes"] and base.get("dual_engine") == "agree"
    result["receipt"] = base
    return result


def record(book, result):
    """Add the graded-source validation of a passed result to `book` (validations.record, plus the mutant counts)."""
    if not result["passed"]:
        raise ValueError(f"{result['function']}: not passed (base {result['base']}, holes {len(result['holes'])})")
    from .targets import TARGETS
    spec = TARGETS[result["function"]]
    validations.record(book, spec, list(spec.cases()), KIND, result["source"], result["receipt"],
                       wrong_c=dict(tried=len(result["mutants"]) - len(result.get("reviewed_equivalent", ())),
                                    rejected=len(result["mutants"]) - len(result["holes"]) - len(result.get("reviewed_equivalent", ())),
                                    identical_object=len(result.get("identical_object", ())),
                                    reviewed_equivalent=len(result.get("reviewed_equivalent", ()))))


def _job(args):
    name, source = args
    try:
        return validate(name, source)
    except (ValueError, KeyError, OSError) as exc:
        return dict(function=name, base="error", detail=f"{type(exc).__name__}: {exc}", mutants={}, holes=[], passed=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("names", nargs="+")
    parser.add_argument("--source", type=Path, help="the graded source of a body not yet in the ledger (one NAME only)")
    parser.add_argument("--jobs", type=int, default=4)
    parser.add_argument("--json", type=Path)
    parser.add_argument("--record", action="store_true", help="record each passed validation in fixture-validations.json")
    args = parser.parse_args()
    if args.source and len(args.names) != 1:
        parser.error("--source names the source of one body")
    jobs = [(name, args.source) for name in args.names]
    with ProcessPoolExecutor(max_workers=max(1, args.jobs)) as pool:
        results = list(pool.map(_job, jobs))
    book = validations.load()
    for result in results:
        rejected = len(result["mutants"]) - len(result["holes"])
        print(f"{result['function']:28s} base {result['base']:18s} wrong C {rejected}/{len(result['mutants'])} rejected"
              f" ({len(result.get('identical_object', ()))} identical object); engines {result.get('dual_engine')}"
              f"{'  PASSED' if result['passed'] else ''}")
        for label in result["holes"]:
            print(f"    hole: {label}")
        if result.get("detail") and result["base"] != "accepted":
            print(f"    {result['detail'][:300]}")
        if args.record and result["passed"]:
            record(book, result)
    if args.record:
        validations.save(book)
    if args.json:
        args.json.write_text(json.dumps([{k: v for k, v in r.items() if k != "receipt"} for r in results], indent=1) + "\n")
    raise SystemExit(0 if all(r["passed"] for r in results) else 1)


if __name__ == "__main__":
    main()
