#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Check that edited reconstruction sources still compile to identical code.

A cosmetic refactor (named struct fields instead of byte offsets, helper
renames, comments, formatting) must not change the generated machine code.
For each changed C file under baseline/, this compiles the working-tree and
the base-revision version with the file's exact firmware compile command and
compares instructions, relocations and section contents. Debug info and
compiler-local label numbering are ignored.

    python3 -B tools/codegen_diff.py                  # files changed vs HEAD
    python3 -B tools/codegen_diff.py --base main~3 targets/esp32c3/baseline/main/rate_helpers/sta_input.c

Identical code needs no further testing. Anything reported as changed goes
through tools/regress.py (RV32 differential re-grade) and, for workload
callers, the board check.

Needs a configured firmware build (default local/cumulative-check/removed from
tools/check-wifi-workloads.sh) for compile_commands.json.
"""
import argparse
import difflib
import json
import re
import shlex
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
IGNORED_SECTIONS = (".debug", ".comment", ".riscv.attributes", ".note")
LOCAL_LABEL = re.compile(r"\.L(?:ANCHOR|C|M|VL|BB|BE|FB|FE|VU|ASF|text|etext|frame|line|debug|framebase)?\d*\w*")


def git(*args, check=True):
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, check=check).stdout


def commands(build):
    table = {}
    for entry in json.loads((build / "compile_commands.json").read_text()):
        table[Path(entry["file"]).resolve()] = (entry["directory"], entry["command"])
    return table


def compile_one(command, directory, source, output, root_from=None, root_to=None):
    argv = shlex.split(command)
    out, skip = [], 0
    for i, arg in enumerate(argv):
        if skip:
            skip -= 1
            continue
        if arg in ("-o", "-MF", "-MT", "-MQ"):
            skip = 1
            continue
        if arg in ("-MD", "-MMD") or arg.endswith((".c", ".S")) and Path(arg).name == source.name:
            continue
        if arg == "-c":
            continue
        if root_from and arg.startswith(("-I" + root_from, root_from)):
            arg = arg.replace(root_from, root_to, 1)
        out.append(arg)
    proc = subprocess.run([*out, "-c", str(source), "-o", str(output)], cwd=directory, capture_output=True, text=True)
    if proc.returncode:
        raise RuntimeError(f"compile failed for {source}:\n{proc.stderr[-2000:]}")


def normalized(obj, objdump):
    """Instruction + relocation listing with compiler-local labels made position-relative."""
    text = subprocess.run([objdump, "-dr", "--no-show-raw-insn", str(obj)], capture_output=True, text=True,
                          check=True).stdout
    data = subprocess.run([objdump, "-s", str(obj)], capture_output=True, text=True, check=True).stdout
    lines = []
    for line in text.splitlines()[2:]:
        if re.match(r"^[0-9a-f]+ <\.L", line):           # compiler-local labels
            continue
        line = re.sub(r"\s+#.*$", "", line)               # objdump comments
        line = re.sub(r"<\.L[^>]*>", "<.L>", line)        # branch target names (address kept)
        line = LOCAL_LABEL.sub(".L", line)
        if line.strip():
            lines.append(line)
    keep = False
    for line in data.splitlines()[2:]:
        if (header := re.match(r"^Contents of section (\S+):$", line)):
            keep = not header.group(1).startswith(IGNORED_SECTIONS)
        if keep and line.strip():
            lines.append(line)
    return lines


def changed_files(base):
    names = set(git("diff", "--name-only", base, "--", "targets/esp32c3/baseline").split())
    names |= set(git("ls-files", "--others", "--exclude-standard", "--", "targets/esp32c3/baseline").split())
    return sorted(ROOT / n for n in names if n.endswith(".c"))


def main():
    run_started = time.perf_counter()
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("files", nargs="*", type=Path)
    parser.add_argument("--base", default="HEAD", help="revision to compare against (default HEAD)")
    parser.add_argument("--build", type=Path, default=ROOT / "local/cumulative-check/removed")
    parser.add_argument("--show", type=int, default=12, help="diff lines to print per changed file")
    parser.add_argument("--report", type=Path, default=ROOT / "local/codegen-diff/report.json",
                        help="JSON report path (default local/codegen-diff/report.json)")
    args = parser.parse_args()
    table = commands(args.build)
    gcc = shlex.split(next(iter(table.values()))[1])[0]
    objdump = gcc[:-3] + "objdump"
    files = [f.resolve() for f in args.files] if args.files else changed_files(args.base)
    if not files:
        report = {"base": args.base, "build": str(args.build), "files": [],
                  "identical": [], "changed": [], "new": [], "errors": [],
                  "elapsed_seconds": round(time.perf_counter() - run_started, 6)}
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(json.dumps(report, indent=1) + "\n")
        print("no changed C files under baseline/")
        return
    same, changed, new, errors = [], [], [], []
    with tempfile.TemporaryDirectory() as work:
        work = Path(work)
        tree = work / "base"
        git("worktree", "add", "--detach", "-q", str(tree), args.base)
        try:
            for path in files:
                rel = path.relative_to(ROOT)
                entry = table.get(path)
                if entry is None:
                    errors.append((rel, "not in this build's compile_commands.json (not selected?)"))
                    continue
                if not (tree / rel).exists():
                    new.append(rel)
                    continue
                directory, command = entry
                after, before = work / "after.o", work / "before.o"
                try:
                    compile_one(command, directory, path, after)
                    compile_one(command, directory, tree / rel, before, str(ROOT / "targets/esp32c3/baseline"), str(tree / "targets/esp32c3/baseline"))
                except RuntimeError as exc:
                    errors.append((rel, str(exc)))
                    continue
                a, b = normalized(before, objdump), normalized(after, objdump)
                if a == b:
                    same.append(rel)
                else:
                    diff = list(difflib.unified_diff(a, b, "base", "working", lineterm="", n=1))
                    changed.append((rel, diff))
        finally:
            git("worktree", "remove", "--force", str(tree), check=False)
    report = {
        "base": args.base,
        "build": str(args.build),
        "files": [str(path.relative_to(ROOT)) for path in files],
        "identical": [str(rel) for rel in same],
        "changed": [{"file": str(rel), "diff": diff} for rel, diff in changed],
        "new": [str(rel) for rel in new],
        "errors": [{"file": str(rel), "message": msg} for rel, msg in errors],
        "elapsed_seconds": round(time.perf_counter() - run_started, 6),
    }
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, indent=1) + "\n")
    print(f"{len(same)} identical, {len(changed)} changed, {len(new)} new, {len(errors)} errors (base {args.base})")
    for rel, diff in changed:
        print(f"CHANGED {rel}")
        for line in diff[2:2 + args.show]:
            print("   " + line)
    for rel in new:
        print(f"NEW {rel}")
    for rel, msg in errors:
        print(f"ERROR {rel}: {msg[:600]}")
    if changed or new or errors:
        print("Re-grade changed functions: python3 -B tools/regress.py --changed")
    raise SystemExit(1 if (changed or errors) else 0)


if __name__ == "__main__":
    main()
