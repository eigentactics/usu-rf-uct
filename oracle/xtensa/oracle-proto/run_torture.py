#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Run torture/torture_<opt>.elf under xtemu and compare its seven digests with the host build.

Usage: run_torture.py [--engine xtemu|unicorn]
  --engine unicorn  the Unicorn build (unicorn/ on PYTHONPATH); the digests must equal the host's there too.
"""
import argparse, subprocess, sys, time
import xtemu, xtelf

STACK_LO, STACK_HI, STOP, OUT = 0x3FCE0000, 0x3FD00000, 0x403FFFF0, 0x3FCD0000


def call(xt, entry, args, sp=STACK_HI - 0x100, count=20_000_000):
    """Synthetic caller frame at window 0 doing `call8 entry`; returns the callee's a2."""
    xt.wb, xt.ws, xt.callinc = 0, 1, 2
    xt.lcount = 0
    for i in range(64):
        xt.ar[i] = (0xA5000000 + 0x01010101 * i) & 0xFFFFFFFF
    xt.reg(1, sp)
    xt.mem_write(sp - 16, bytes(16))
    xt.mem_write(sp - 12, (sp + 32).to_bytes(4, "little"))   # the caller's caller's sp, for OF8/UF8
    xt.reg(8, 2 << 30 | STOP & 0x3FFFFFFF)
    for i, value in enumerate(args):
        xt.reg(10 + i, value)
    keep = [xt.reg(i) for i in range(8)]
    xt.emu_start(entry, STOP, count)
    if xt.wb != 0 or [xt.reg(i) for i in range(8)] != keep:
        raise xtemu.XtFault("caller frame not restored")
    return xt.reg(10)


SEEN = set()


def machine(engine):
    if engine == "unicorn":
        import ucxt                                   # the Unicorn adapter, on hosts that have the build
        return ucxt.UcXt()
    return xtemu.Xt()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--engine", default="xtemu", choices=("xtemu", "unicorn"))
    args = ap.parse_args()
    ok = True
    label = "" if args.engine == "xtemu" else args.engine + " "
    for opt in ("O2", "Os", "O0"):
        elf = xtelf.Elf(f"torture/torture_{opt}.elf")
        for seed in (1, 0xC0FFEE, 0x9E3779B9):
            want = subprocess.check_output(["torture/torture_host", str(seed)], text=True).split()
            xt = machine(args.engine)
            xt.mem_map(STACK_LO, STACK_HI - STACK_LO)
            xt.mem_map(OUT, 0x1000)
            elf.load(xt)
            start = time.perf_counter()
            call(xt, elf.symbols["torture"][0], [seed, OUT])
            elapsed = time.perf_counter() - start
            got = [xt.mem_read(OUT + 4 * i, 4)[::-1].hex() for i in range(7)]
            same = got == want
            ok &= same
            print(f"{label}{opt} seed={seed:#x}: {'PASS' if same else 'FAIL'}  {xt.icount} insns in {elapsed:.2f}s "
                  f"({xt.icount / elapsed / 1e6:.2f} M insn/s), window spills={xt.spills} fills={xt.fills}")
            SEEN.update(xt.seen)
            if not same:
                print("   want", want, "\n   got ", got)
    if args.engine == "xtemu":                        # the Unicorn adapter does not record mnemonics
        target = set(open("dis/target.set").read().split()) - {".byte"}
        print(f"mnemonics executed: {len(SEEN)}; of the {len(target)} used by S3 libphy+libcoexist: {len(SEEN & target)} executed, "
              f"not exercised here: {' '.join(sorted(target - SEEN))}")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
