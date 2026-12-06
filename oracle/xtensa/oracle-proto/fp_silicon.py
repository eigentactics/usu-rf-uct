#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Phase 2 FP silicon: make the vector inputs for silicon_fp, and compare a capture with xtemu.

  fp_silicon.py inputs OUT.bin          write every fp_vectors family's inputs (same seed as fp_vectors.py)
  fp_silicon.py compare CAPTURE_DIR [ENGINE]
                                        compare silicon_fp/fp_serial.py output with xtemu, or with
                                        ENGINE = unicorn (the Unicorn build, unicorn/ on PYTHONPATH)

compare reports, per family: silicon == xtemu's default model?  If not, it tries every single
alternative answer in xtemu.SILICON_QUESTIONS (and the QEMU_5_0_1 preset) and names the answers
that make xtemu reproduce silicon exactly, which is how a question gets settled.  It also checks
the torture_fp digests in boot.txt against the host build.
"""
import json, struct, subprocess, sys
from pathlib import Path
import xtemu, fp_vectors
from run_torture import call

HERE = Path(__file__).resolve().parent


def make_inputs(path):
    fams = fp_vectors.families()
    with open(path, "wb") as f:
        for n, fam in enumerate(fams):
            f.write(struct.pack("<II", n, len(fam.vectors)))
            f.write(b"".join(struct.pack("<4I", *v) for v in fam.vectors))
    print(f"{len(fams)} families, {sum(len(x.vectors) for x in fams)} vectors -> {path}")


def run_model(elf, n, fam, answers=None, unaligned="silicon", engine="xtemu"):
    xt = fp_vectors.machine(engine)          # "unicorn": the Unicorn build (unicorn/ on PYTHONPATH)
    if answers:
        xt.use(answers)
    xt.unaligned = unaligned
    elf.load(xt)
    xt.mem_write(fp_vectors.IN, b"".join(struct.pack("<4I", *v) for v in fam.vectors))
    try:
        call(xt, elf.symbols[f"fpv_{n}"][0], [fp_vectors.IN, fp_vectors.OUT, len(fam.vectors), fp_vectors.SCRATCH],
             count=200 * len(fam.vectors) + 1000)
    except xtemu.XtFault as fault:
        return str(fault)
    return list(struct.iter_unpack("<4I", xt.mem_read(fp_vectors.OUT, 16 * len(fam.vectors))))


def alternatives():
    out = [("QEMU_5_0_1", dict(xtemu.QEMU_5_0_1))]
    for q in xtemu.SILICON_QUESTIONS:
        if q["name"] == "unaligned":
            continue
        for alt in q["alternatives"]:
            out.append((f"{q['name']}={alt}", {q["name"]: alt}))
    return out


def compare(capture, engine="xtemu"):
    capture = Path(capture)
    run_model = lambda *args, **kw: globals()["run_model"](*args, engine=engine, **kw)
    fams = fp_vectors.families()
    elf, _ = fp_vectors.build(fams)
    results = json.loads((capture / "results.json").read_text())
    blob = (capture / "out.bin").read_bytes()
    alts = alternatives()
    summary = {"same": 0, "differ": 0, "fault": 0}
    settled = {}
    for r in results:
        n, fam = r["family"], fams[r["family"]]
        if r["status"] != "ok":
            model = run_model(elf, n, fam)
            summary["fault"] += 1
            print(f"#{n} {fam.name}: SILICON {r['status']}: {r['note'][:160]}; {engine}: "
                  f"{model[:100] if isinstance(model, str) else 'completes'}")
            continue
        si = list(struct.iter_unpack("<4I", blob[r["offset"]:r["offset"] + 16 * r["count"]]))
        model = run_model(elf, n, fam)
        if model == si:
            summary["same"] += 1
            continue
        summary["differ"] += 1
        if isinstance(model, str):
            print(f"#{n} {fam.name}: silicon completes, {engine} faults: {model[:120]}")
            first = 0
        else:
            cols, first = fp_vectors.differences(model, si)
            print(f"#{n} {fam.name}: {sum(1 for a, b in zip(model, si) if a != b)} of {len(si)} vectors differ "
                  f"(result {cols[0]}, fsr {cols[1]}, br {cols[2]}, second {cols[3]})")
            print(f"     e.g. in={fp_vectors.hexrow(fam.vectors[first])} {engine} {fp_vectors.hexrow(model[first])} "
                  f"silicon {fp_vectors.hexrow(si[first])}")
        fits = [name for name, answers in alts if run_model(elf, n, fam, answers) == si]
        # the emulator's scratch buffer is outside xtemu's DRAM window; on the board it is in DRAM, so
        # also try the measured DRAM behaviour (bytes at the address) for the scratch region
        lo, hi = xtemu.DRAM_LO, xtemu.DRAM_HI
        xtemu.DRAM_LO, xtemu.DRAM_HI = fp_vectors.SCRATCH, fp_vectors.SCRATCH + 0x1000
        try:
            if run_model(elf, n, fam) == si:
                fits.append("unaligned=silicon (scratch treated as DRAM)")
        finally:
            xtemu.DRAM_LO, xtemu.DRAM_HI = lo, hi
        print(f"     single alternatives that reproduce silicon exactly: {', '.join(fits) or 'none'}")
        for name in fits:
            settled.setdefault(name, []).append(n)
    print(f"\nfamilies: {summary['same']} identical to {engine}'s default model, {summary['differ']} differ, "
          f"{summary['fault']} did not complete on silicon")
    for name, ns in settled.items():
        print(f"  {name} reproduces silicon on families {ns}")
    boot = (capture / "boot.txt").read_text(errors="replace")
    ok = 0
    lines = [l.split() for l in boot.splitlines() if l.startswith("FPV-TORTURE")]
    for parts in lines:
        seed = int(parts[2].split("=")[1], 16)
        host = subprocess.check_output([str(HERE / "torture/torture_fp_host"), str(seed), "3"], text=True).split()
        same = host == parts[3:]
        ok += same
        if not same:
            diff = [fp_vectors_slot for fp_vectors_slot, (a, b) in enumerate(zip(host, parts[3:])) if a != b]
            print(f"torture_fp {parts[1]} seed={seed:#x}: slots differing from host {diff}")
    print(f"torture_fp: {ok}/{len(lines)} silicon digest sets equal the host build")


if __name__ == "__main__":
    {"inputs": make_inputs, "compare": compare}[sys.argv[1]](*sys.argv[2:4])
