#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Every alternative answer to xtemu's SILICON_QUESTIONS, on both engines, over all fp_vectors families.

xtemu implements, besides the behaviour measured on silicon, the other candidate answers (what
QEMU does, what the ISA text would also allow).  The Unicorn engine has the same alternatives as
UC_XTENSA_MODEL_* deviations.  For each one this requires
  * Unicorn with the alternative == xtemu with the alternative, on every family, word for word:
    the two engines mean the same thing by it; and
  * Unicorn with the alternative != Unicorn's default on at least one family: the vectors can
    tell the measured behaviour from the alternative, so the default is load-bearing.
The two switches that have no xtemu counterpart (the instructions QEMU 5.0.1 lacks) must turn
exactly the families that use those instructions into IllegalInstruction faults.

This is the negative control for the engine's FP model: each row names what breaks when one
measured behaviour is replaced.
"""
import struct, sys
from uxt import *
from uxt_test import check, finish, xtemu
import fp_vectors
from run_torture import call


def rows(engine, elf, n, fam, answers=None, deviations=0):
    xt = fp_vectors.machine(engine)
    if answers:
        xt.use(answers)
    if deviations:
        xt.deviations = deviations
    elf.load(xt)
    xt.mem_write(fp_vectors.IN, b"".join(struct.pack("<4I", *vector) for vector in fam.vectors))
    try:
        call(xt, elf.symbols[f"fpv_{n}"][0], [fp_vectors.IN, fp_vectors.OUT, len(fam.vectors), fp_vectors.SCRATCH],
             count=200 * len(fam.vectors) + 1000)
    except xtemu.XtFault as fault:
        text = str(fault)
        return next((word for word in ("LoadStoreAlignment", "IllegalInstruction") if word in text), text)
    return xt.mem_read(fp_vectors.OUT, 16 * len(fam.vectors))


def main():
    fams = [(n, fam) for n, fam in enumerate(fp_vectors.families()) if fam.unicorn is not None]
    elf, _ = fp_vectors.build(fp_vectors.families())
    vectors = sum(len(fam.vectors) for _, fam in fams)
    default = {n: rows("unicorn", elf, n, fam) for n, fam in fams}
    alternatives = [("QEMU_5_0_1 (the five answers together)", dict(xtemu.QEMU_5_0_1))]
    for question in xtemu.SILICON_QUESTIONS:
        if question["name"] != "unaligned":      # the access policies have their own test (test_regions.py)
            alternatives += [(f"{question['name']} = {alt!r}", {question["name"]: alt}) for alt in question["alternatives"]]
    print(f"{len(alternatives)} alternatives x {len(fams)} families ({vectors} vectors) on both engines")
    for label, answers in alternatives:
        same, told = 0, []
        for n, fam in fams:
            u, x = rows("unicorn", elf, n, fam, answers), rows("xtemu", elf, n, fam, answers)
            same += u == x
            if u != x:
                print(f"      DIFFER under {label}: {fam.name}")
            if u != default[n]:
                told.append(fam.name)
        check(same == len(fams) and told,
              f"{label}: Unicorn == xtemu on {same} of {len(fams)} families; {len(told)} families tell it from the measured "
              f"behaviour ({', '.join(told[:4])}{', ...' if len(told) > 4 else ''})")
    for label, deviation, uses in (
            ("no const.s / div0.s family (QEMU 5.0.1)", UC_XTENSA_MODEL_NO_FP_DIV, ("divide sequence", "square-root sequence", "const.s")),
            ("no lsip / ssip / lsxp / ssxp (QEMU 5.0.1)", UC_XTENSA_MODEL_NO_FP_POSTINC, ("lsip", "ssip", "lsxp", "ssxp"))):
        illegal, changed_elsewhere = [], []
        for n, fam in fams:
            got = rows("unicorn", elf, n, fam, deviations=deviation)
            expected = fam.name.startswith(uses)
            if got == "IllegalInstruction" and expected:
                illegal.append(fam.name)
            elif got != default[n] or expected:
                changed_elsewhere.append(fam.name)
        check(illegal and not changed_elsewhere,
              f"{label}: {len(illegal)} families become IllegalInstruction ({', '.join(illegal)}); every other family unchanged"
              + (f"; UNEXPECTED: {changed_elsewhere}" if changed_elsewhere else ""))
    finish()


if __name__ == "__main__":
    main()
