#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""High-word mutants: does each verifier catch C whose a0 is right but whose a1 is wrong?

For every pair-returning ledger body, build a mutant of its accepted C: the original
definition is renamed NAME__ret64_inner and a wrapper NAME calls it and flips bit 0 of a1
(`xori a1, a1, 1`), leaving a0, memory, calls and callee-saved registers as they were.
Each mutant is graded with the verifier regress.py picks for the body; a verifier that
compares a1 rejects it.

    python3 -B evidence/ret64/a1_mutants.py [--root TREE] [--out local/ret64/mutants.json] KEY...

--root grades with another checkout's verifiers (for example main before this change),
using that tree's ledger and sources.
"""
import argparse, json, os, re, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent

WRAP = r'''
#undef {name}
__asm__(
    ".pushsection .text.{name},\"ax\",@progbits\n"
    ".globl {name}\n.type {name}, @function\n.balign 2\n"
    "{name}:\n"
    "  addi sp, sp, -16\n  sw ra, 12(sp)\n"
    "  call {name}__ret64_inner\n"
    "  xori a1, a1, 1\n"
    "  lw ra, 12(sp)\n  addi sp, sp, 16\n  ret\n"
    ".size {name}, .-{name}\n.popsection\n");
'''


def mutant(src_text, name):
    # Rename the definition (and any section string naming it stays as written).
    text = re.sub(rf"\b{re.escape(name)}\b(?=\s*\()", f"{name}__ret64_inner", src_text)
    return text + WRAP.format(name=name)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("keys", nargs="+")
    ap.add_argument("--root", type=Path, default=HERE.parents[2])
    ap.add_argument("--out", type=Path)
    a = ap.parse_args()
    root = a.root.resolve()
    sys.path.insert(0, str(root / "tools"))
    import regress
    entries = json.loads((root / "ledger/esp32c3.json").read_text())["entries"]
    jobs, _ = regress.plan({k: entries[k] for k in a.keys})
    work = root / "local/ret64/mutants"
    work.mkdir(parents=True, exist_ok=True)
    rows = []
    for job in jobs:
        src = root / job["source"]
        name = job["target"]
        # Beside the original so its relative includes resolve; removed after grading.
        mpath = src.parent / (re.sub(r"[^A-Za-z0-9_]", "_", job["key"]) + "__ret64_a1_mutant.c")
        mpath.write_text(mutant(src.read_text(), name))
        receipt = work / (mpath.stem + ".json")
        argv = ["uv", "run", "-q", "--script", *job["argv"](name, str(mpath.relative_to(root)), str(receipt))]
        try:
            p = subprocess.run(argv, cwd=root, capture_output=True, text=True,
                               env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})
        finally:
            (work / mpath.name).write_text(mpath.read_text())
            mpath.unlink()
        outcome = None
        if receipt.is_file():
            try:
                d = json.loads(receipt.read_text())
                outcome = d.get("outcome") or (d.get("verification") or {}).get("outcome")
            except ValueError:
                pass
        outcome = outcome or {0: "accepted", 22: "behavior_failure", 20: "compile_failure", 21: "link_failure"}.get(p.returncode, f"exit {p.returncode}")
        tail = (p.stdout + p.stderr).strip().splitlines()[-1:] or [""]
        rows.append(dict(key=job["key"], verifier=job["verifier"], outcome=outcome, detail=tail[0][:240]))
        print(f"{job['key']:<36} {job['verifier']:<14} {outcome:<18} {tail[0][:140]}", flush=True)
    if a.out:
        a.out.parent.mkdir(parents=True, exist_ok=True)
        a.out.write_text(json.dumps(rows, indent=1) + "\n")
    caught = sum(r["outcome"] != "accepted" for r in rows)
    print(f"{caught}/{len(rows)} high-word mutants rejected")


if __name__ == "__main__":
    main()
