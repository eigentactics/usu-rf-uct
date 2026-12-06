#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Run torture/torture_fp_<opt>.elf under xtemu and compare its twelve digests with the host build.

Usage: run_torture_fp.py [--scale N] [--seeds a,b,..] [--engine xtemu|unicorn|xtemu-qemu501|unicorn-qemu501]
  --scale N   repeat the random-operand loops N times (1..255); the default 1 is the light run
  --engine    unicorn: the Unicorn build (unicorn/ on PYTHONPATH).  Like xtemu it runs every section,
              division and square root included, and all twelve digests must equal the host's.
              With --scale above 1 it runs without a Python callback per instruction (the runs
              are long), so it prints no instruction count.
              xtemu-qemu501, unicorn-qemu501: either engine with the QEMU_5_0_1 answers to
              SILICON_QUESTIONS; only the sections without division and square root (mask bit 0).
              They print their digests for comparison with each other and with the host.
The host digests are the reference.  Slot 6 (flags, per operation, in every rounding mode) cannot
match under the QEMU_5_0_1 answers: that FPU model keeps no exception flags.
"""
import argparse, subprocess, sys, time
import xtemu, xtelf
from run_torture import call, STACK_LO, STACK_HI, OUT

SLOTS = ("arith", "fused", "conv", "compare", "kernels", "modes", "mode-flags",
         "div", "sqrt", "kernels-div", "modes-div", "mode-flags-div")
FP = {name for name, fmt in xtemu.FORMAT.items() if "f" in fmt or "b" in fmt or name == "const.s"} | {
    "rur.fcr", "wur.fcr", "rur.fsr", "wur.fsr"}


def machine(engine, scale=1):
    if engine.startswith("unicorn"):
        import ucxt
        xt = ucxt.UcXt(trace_all=scale == 1)
    else:
        xt = xtemu.Xt()
    if engine.endswith("-qemu501"):
        xt.use(xtemu.QEMU_5_0_1)
    return xt


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--scale", type=int, default=1)
    ap.add_argument("--seeds", default="1,0xC0FFEE,0x9E3779B9")
    ap.add_argument("--engine", default="xtemu", choices=("xtemu", "unicorn", "xtemu-qemu501", "unicorn-qemu501"))
    args = ap.parse_args()
    measured = not args.engine.endswith("-qemu501")     # the model measured on silicon: everything must match
    mask = (3 if measured else 1) | args.scale << 8
    ok, seen = True, set()
    label = "" if args.engine == "xtemu" else args.engine + " "
    for opt in ("O2", "Os", "O0"):
        elf = xtelf.Elf(f"torture/torture_fp_{opt}.elf")
        for seed in (int(text, 0) for text in args.seeds.split(",")):
            want = subprocess.check_output(["torture/torture_fp_host", str(seed), str(mask)], text=True).split()
            xt = machine(args.engine, args.scale)
            xt.mem_map(STACK_LO, STACK_HI - STACK_LO)
            xt.mem_map(OUT, 0x1000)
            elf.load(xt)
            start = time.perf_counter()
            try:
                call(xt, elf.symbols["torture_fp"][0], [seed, OUT, mask], count=2_000_000_000)
            except xtemu.XtFault as fault:
                print(f"{opt} seed={seed:#x}: FAULT {fault}")
                ok = False
                continue
            elapsed = time.perf_counter() - start
            got = [xt.mem_read(OUT + 4 * i, 4)[::-1].hex() for i in range(len(SLOTS))]
            bad = [SLOTS[i] for i in range(len(SLOTS)) if got[i] != want[i]]
            if not measured:
                expected = [name for name in bad if name == "mode-flags"]
                bad = [name for name in bad if name != "mode-flags"]
                note = " (mode-flags differs from the host, as expected: no exception flags in QEMU 5.0.1)" if expected else ""
            else:
                note = ""
            ok &= not bad
            print(f"{label}{opt} seed={seed:#x}: {'PASS' if not bad else 'FAIL ' + ' '.join(bad)}{note}  {xt.icount} insns in {elapsed:.2f}s  "
                  f"digests {' '.join(got)}")
            seen |= getattr(xt, "seen", set())
            if bad:
                print("   want", " ".join(want))
    if seen:
        print(f"FP, boolean and FCR/FSR mnemonics executed: {len(seen & FP)}: {' '.join(sorted(seen & FP))}")
        print(f"modelled but not reached by compiled C (covered by fp_vectors.py): {' '.join(sorted(n for n in FP - seen if hasattr(xtemu.Xt, 'x_' + n.replace('.', '_'))))}")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
