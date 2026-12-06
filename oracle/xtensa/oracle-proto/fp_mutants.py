#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Negative controls for the FP, boolean and special-register checks: each mutant is one plausible
wrong reading of an instruction, made by editing xtemu.py's source text in memory.  A mutant must be
caught by fp_vectors.py (some family or fault vector fails); the torture column shows whether
torture_fp at -O2, seed 1, catches it too (compiled C reaches only part of the instruction set).

Usage: fp_mutants.py [--jobs N]     (after build.sh; run it on a build host, it is about a minute of CPU per mutant)
"""
import argparse, multiprocessing, subprocess, sys, types
from pathlib import Path

HERE = Path(__file__).resolve().parent
MUTANTS = [   # (what the mutant gets wrong, text in xtemu.py, replacement)
    ("round to nearest sends ties away from zero",
     "                half = 1 << (shift - 1)\n                kept += rest > half or (rest == half and kept & 1)",
     "                half = 1 << (shift - 1)\n                kept += rest >= half"),
    ("directed rounding ignores the sign",
     "            elif rm != RM_ZERO:\n                kept += (rm == RM_UP) != bool(sign)", "            elif rm != RM_ZERO:\n                kept += rm == RM_UP"),
    ("overflow gives infinity in every rounding mode",
     "to_infinity = rm == RM_NEAREST or (rm == RM_UP and not sign) or (rm == RM_DOWN and sign)", "to_infinity = True"),
    ("denormal results are flushed to zero", "        bits = sign << 31 | kept           # denormal or zero (quantum is -149)", "        bits = sign << 31"),
    ("underflow is detected before rounding", 'dict(name="tininess", choice="after"', 'dict(name="tininess", choice="before"'),
    ("an exact zero sum is always +0", "        return (a if sa == sb else F32_SIGN if rm == RM_DOWN else 0), 0", "        return 0, 0"),
    ("the first NaN operand is propagated", 'dict(name="nan_propagation", choice="last"', 'dict(name="nan_propagation", choice="first"'),
    ("signaling NaNs are not quieted and raise nothing", 'dict(name="nan_signaling", choice=True', 'dict(name="nan_signaling", choice=False'),
    ("madd.s rounds the product before adding", 'dict(name="madd_rounding", choice="fused"', 'dict(name="madd_rounding", choice="separate"'),
    ("msub.s computes FR[s]*FR[t] - FR[r]", "bits, flags = f32_fma(a ^ negate, b, c, rm, tiny_before)", "bits, flags = f32_fma(a, b, c ^ negate, rm, tiny_before)"),
    ("madd.s takes the addend from FR[s]", "a, b, c = self._f(s), self._f(t), self._f(r)", "a, b, c = self._f(r), self._f(t), self._f(s)"),
    ("inf * 0 + NaN does not raise invalid", "                flags |= FP_V              # inf * 0 + NaN", "                flags |= 0                 # inf * 0 + NaN"),
    ("sub.s subtracts the other way", "self._fp_set(r, self._fp2(f32_sub, self._f(s), self._f(t)))", "self._fp_set(r, self._fp2(f32_sub, self._f(t), self._f(s)))"),
    ("float.s ignores the rounding mode", "f32_from_int(s32(self.reg(s)), scale, self._fcr & 3)", "f32_from_int(s32(self.reg(s)), scale, 0)"),
    ("ufloat.s converts a signed integer", "f32_from_int(self.reg(s), scale, self._fcr & 3)", "f32_from_int(s32(self.reg(s)), scale, self._fcr & 3)"),
    ("float to integer of NaN gives 0x80000000", "            value, flags = top, FP_V\n        elif x & 0x7FFFFFFF == F32_INF:", "            value, flags = 0x80000000, FP_V\n        elif x & 0x7FFFFFFF == F32_INF:"),
    ("utrunc.s of a negative value saturates to 0", "            elif unsigned and value < 0:   # a negative operand converts as a signed integer, and is invalid\n                flags = FP_V",
     "            elif unsigned and value < 0:\n                value, flags = 0, FP_V"),
    ("round.s sends halves away from zero", "            half = 1 << (-exp - 1)\n            kept += rest > half or (rest == half and kept & 1)", "            half = 1 << (-exp - 1)\n            kept += rest >= half"),
    ("floor.s truncates", "def x_floor_s(self, r, s, scale): self._to_int(r, s, scale, RM_DOWN)", "def x_floor_s(self, r, s, scale): self._to_int(r, s, scale, RM_ZERO)"),
    ("the conversion scale is ignored", "value, inexact = f32_to_int(x, scale, rm)", "value, inexact = f32_to_int(x, 0, rm)"),
    ("olt.s is a quiet comparison", "def x_olt_s(self, r, s, t): self._compare(r, s, t, False, True, False, True)", "def x_olt_s(self, r, s, t): self._compare(r, s, t, False, True, False)"),
    ("ole.s is false for equal operands", "def x_ole_s(self, r, s, t): self._compare(r, s, t, False, True, True, True)", "def x_ole_s(self, r, s, t): self._compare(r, s, t, False, True, False, True)"),
    ("ueq.s is false for unordered operands", "def x_ueq_s(self, r, s, t): self._compare(r, s, t, True, False, True)", "def x_ueq_s(self, r, s, t): self._compare(r, s, t, False, False, True)"),
    ("-0 compares below +0", "    return -(x & 0x7FFFFFFF) if x >> 31 else x", "    return -(x & 0x7FFFFFFF) - 1 if x >> 31 else x"),
    ("andbc complements the other operand", "self._bset(r, self.br >> s & ~(self.br >> t) & 1)", "self._bset(r, ~(self.br >> s) & self.br >> t & 1)"),
    ("orbc is orb", "self._bset(r, (self.br >> s | ~(self.br >> t)) & 1)", "self._bset(r, (self.br >> s | self.br >> t) & 1)"),
    ("all4 tests three booleans", "def x_all4(self, t, s): self._bset(t, self.br >> s & 15 == 15)", "def x_all4(self, t, s): self._bset(t, self.br >> s & 7 == 7)"),
    ("any8 tests four booleans", "def x_any8(self, t, s): self._bset(t, self.br >> s & 255)", "def x_any8(self, t, s): self._bset(t, self.br >> s & 15)"),
    ("bt branches when the boolean is clear", "def x_bt(self, s, target): return target if self.br >> s & 1 else None", "def x_bt(self, s, target): return None if self.br >> s & 1 else target"),
    ("movt.s moves when the boolean is clear", "def x_movt_s(self, r, s, t):\n        if self.br >> t & 1: self.fr[r] = self.fr[s]", "def x_movt_s(self, r, s, t):\n        if not self.br >> t & 1: self.fr[r] = self.fr[s]"),
    ("movgez.s tests for zero", "def x_movgez_s(self, r, s, t):\n        if not self.reg(t) & 0x80000000: self.fr[r] = self.fr[s]", "def x_movgez_s(self, r, s, t):\n        if self.reg(t) == 0: self.fr[r] = self.fr[s]"),
    ("lsip pre-increments", "        self.fr[t] = self.load(self.reg(s), 4)\n        self.reg(s, self.reg(s) + imm)", "        self.fr[t] = self.load((self.reg(s) + imm) & M32, 4)\n        self.reg(s, self.reg(s) + imm)"),
    ("ssxp leaves the base register alone", "        self.store(self.reg(s), 4, self._f(r))\n        self.reg(s, self.reg(s) + self.reg(t))", "        self.store(self.reg(s), 4, self._f(r))"),
    ("flags land at FSR bit 2, the FCR enable position", "            self._fsr |= flags << 7", "            self._fsr |= flags << 2"),
    ("a new flag replaces the accumulated ones", "            self._fsr |= flags << 7", "            self._fsr = flags << 7"),
    ("division drops the sticky bit", "quotient << 1 | (remainder != 0)", "quotient << 1"),
    ("square root drops the sticky bit", "root << 1 | (root * root != radicand)", "root << 1"),
    ("the square root of -0 is NaN", "    if not a & 0x7FFFFFFF or a == F32_INF:\n        return a, 0\n    if a >> 31:", "    if a == 0 or a == F32_INF:\n        return a, 0\n    if a >> 31:"),
    ("the divide sequence returns divisor / dividend", 'self._fp2(f32_div, binding["N"], binding["D"])', 'self._fp2(f32_div, binding["D"], binding["N"])'),
    ("mkdadj.s raises no flags", "self._raise(self._fp2(f32_div, dividend, divisor)[1] & (FP_V | FP_Z))", "self._raise(0)"),
    ("divn.s does not raise underflow", "self._fp_set(r, (bits, flags & (FP_O | FP_U | FP_I)))", "self._fp_set(r, (bits, flags & (FP_O | FP_I)))"),
    ("a helper result can be read as if it were 0", "            raise XtFault(f\"f{n} holds the result of {value[0]}, a divide/square-root helper whose value is not \"\n                          f\"modelled outside the libgcc sequences; read at pc={self.pc:#x}\")", "            return 0"),
    ("divn.s trusts mkdadj.s and does not check how the quotient estimate was built", "        if _helper_match(_DIV_TEMPLATE, value, binding, set()):",
     "        if (type(value[1]) is _Helper and value[1][0] == 'addexpm.s' and type(value[1][2]) is _Helper and value[1][2][0] == 'mkdadj.s'\n"
     "                and not binding.update(D=value[1][2][1], N=value[1][2][2])):"),
    ("xsr.windowbase writes AR[t] in the new window", "            self.reg(t, old)\n            setattr(self, name, new & mask)", "            setattr(self, name, new & mask)\n            self.reg(t, old)"),
    ("rsr.ccount counts the reading instruction", "def x_rsr_ccount(self, t): self.reg(t, self.ccount - 1)", "def x_rsr_ccount(self, t): self.reg(t, self.ccount)"),
    ("rsil leaves PS.INTLEVEL alone", "        self._ps = self._ps & ~15 | level", "        pass"),
    ("wsr.br keeps 32 bits", '_sr("br", 0xFFFF)', '_sr("br")'),
    ("PS.EXCM does not stop the loop-back", "if target == self.lend and self.lcount and not self._ps & 0x10:", "if target == self.lend and self.lcount:"),
    ("FCR keeps only the rounding mode and enables", 'dict(name="fcr_fsr_fields", choice="all"', 'dict(name="fcr_fsr_fields", choice="qemu-9.2.2"'),
    ("an unaligned lsi ignores the low address bits", '        self.unaligned = "fault"\n', '        self.unaligned = "mask"\n'),
    ("abs.s has no handler (the run must fault as unmodelled, not crash)", "    def x_abs_s(self, r, s): self.fr[r] = self._f(s) & 0x7FFFFFFF\n", ""),
]


def mutated(index):
    what, old, new = MUTANTS[index]
    source = (HERE / "xtemu.py").read_text()
    assert source.count(old) == 1, f"mutant text must occur exactly once in xtemu.py: {what}"
    module = types.ModuleType("xtemu")
    exec(compile(source.replace(old, new), "xtemu.py (mutant)", "exec"), module.__dict__)
    return module


def judge(index):
    module = mutated(index)
    sys.modules["xtemu"] = module
    import fp_vectors, run_torture, run_torture_fp, xtelf
    fp_vectors.xtemu = run_torture.xtemu = run_torture_fp.xtemu = module
    fams = fp_vectors.families()
    elf = xtelf.Elf(HERE / "torture/fpv.elf")
    caught = [fam.name for n, fam in enumerate(fams) if not fp_vectors.check_family(elf, n, fam)[0]]
    caught += ["fault vector: " + fp_vectors.FAULTS[n][0] for n in range(len(fp_vectors.FAULTS)) if not fp_vectors.check_fault(elf, n)[0]]
    want = subprocess.check_output([str(HERE / "torture/torture_fp_host"), "1", "3"], text=True).split()
    xt = module.Xt()
    xt.mem_map(run_torture.STACK_LO, run_torture.STACK_HI - run_torture.STACK_LO)
    xt.mem_map(run_torture.OUT, 0x1000)
    image = xtelf.Elf(HERE / "torture/torture_fp_O2.elf")
    image.load(xt)
    try:
        run_torture.call(xt, image.symbols["torture_fp"][0], [1, run_torture.OUT, 3], count=2_000_000_000)
        got = [xt.mem_read(run_torture.OUT + 4 * i, 4)[::-1].hex() for i in range(len(want))]
        torture = [run_torture_fp.SLOTS[i] for i in range(len(want)) if got[i] != want[i]]
    except module.XtFault as fault:
        torture = [f"fault: {str(fault)[:60]}"]
    return index, caught, torture


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--jobs", type=int, default=multiprocessing.cpu_count())
    args = ap.parse_args()
    import fp_vectors
    fams = fp_vectors.families()
    fp_vectors.build(fams)
    total = len(fams) + len(fp_vectors.FAULTS)
    with multiprocessing.Pool(args.jobs, maxtasksperchild=1) as pool:
        results = sorted(pool.imap_unordered(judge, range(len(MUTANTS))))
    missed = 0
    for index, caught, torture in results:
        missed += not caught
        print(f"{'caught' if caught else 'MISSED'}  {MUTANTS[index][0]}: vectors: {len(caught)} of {total} families fail"
              f"{' (' + '; '.join(caught[:3]) + (', ...' if len(caught) > 3 else '') + ')' if caught else ''}; "
              f"torture_fp -O2: {'digests differ: ' + ' '.join(torture) if torture else 'not caught'}")
    by_torture = sum(1 for _, _, torture in results if torture)
    print(f"{len(results) - missed} of {len(results)} mutants caught by fp_vectors.py; {by_torture} also change a torture_fp digest")
    sys.exit(1 if missed else 0)


if __name__ == "__main__":
    main()
