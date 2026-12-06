#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Per-instruction vectors for the FP coprocessor, the boolean registers and the special registers
that xtemu models, each checked against a reference that does not use xtemu's arithmetic.

One assembly routine per instruction form runs a table of vectors:
    void fpv_N(const uint32_t in[][4], uint32_t out[][4], uint32_t count, uint32_t *scratch)
    in  = w0, w1, w2, ctl      ctl bits 1:0 -> FCR.RoundMode, bits 31:16 -> BR before the instruction
    out = result (a13), FSR afterwards (cleared before), BR afterwards, second result (a14)

References, per family:
  host    torture/fp_ref_host: the host FPU's result and IEEE flags (add, sub, mul, fused multiply-add,
          divide, square root, integer to float, the seven comparisons) in each rounding mode.  A NaN
          result is then required to have the bit pattern SILICON_QUESTIONS names (the host's own NaN
          payload rules are not the S3's), and 0 * inf + NaN to raise invalid.
  exact   this file's own arithmetic on fractions.Fraction (float to integer with the saturation the
          model names) or plain logic (booleans, moves, loads and stores, register read-back).
Fault vectors are run one by one and must raise the named fault.  If the pinned S3 ROM ELF is present
(build.sh's path), the ROM's own __divsf3 body is also run on the divide operands against the host.

--unicorn (on a host with the Unicorn Xtensa build; unicorn/ on PYTHONPATH) also runs every family on
the Unicorn engine and requires, word for word:
  * Unicorn == xtemu's default model (the one measured on silicon) on every family, and a fault of the
    same class where xtemu's default model faults;
  * Unicorn with the QEMU_5_0_1 answers == xtemu with the QEMU_5_0_1 answers, so the alternatives the
    two engines implement are the same alternatives;
  * every fault vector faults on Unicorn too, with the same wording.
The families marked unicorn=None are conventions of xtemu's own (CCOUNT) and are listed, not compared.
"""
import argparse, math, os, random, re, struct, subprocess, sys, time
from fractions import Fraction
from pathlib import Path
import xtemu, xtelf
from run_torture import call, STACK_LO, STACK_HI

HERE = Path(__file__).resolve().parent
IN, OUT, SCRATCH = 0x3F800000, 0x3F900000, 0x3FA00000
M, QUIET, DNAN = 0xFFFFFFFF, 0x00400000, 0x7FC00000
I, U, O, Z, V = 1, 2, 4, 8, 16
EDGE = [
    0x00000000, 0x80000000, 0x3f800000, 0xbf800000, 0x7f800000, 0xff800000,
    0x7fc00000, 0xffc00000, 0x7fc12345, 0x7fa00001, 0xff800001,
    0x00000001, 0x80000001, 0x007fffff, 0x807fffff, 0x00400000,
    0x00800000, 0x80800000, 0x00800001, 0x00ffffff, 0x01000000,
    0x7f7fffff, 0xff7fffff, 0x7f000000, 0x7e800000,
    0x3f000000, 0x40000000, 0xc0000000, 0x3f800001, 0x3f7fffff, 0x3f7ffffe, 0x3f800800,
    0x3fc00000, 0x40200000, 0xc0200000, 0x3fe00000, 0x3ea00000, 0xbea00000,
    0x4b800000, 0x4b7fffff, 0x4b000000, 0x4b000001,
    0x4f000000, 0xcf000000, 0x4effffff, 0x4f800000, 0x4f7fffff, 0x5f000000,
    0x3eaaaaab, 0x40490fdb, 0x41200000, 0x3dcccccd, 0x42c80000, 0xc2c80000,
    0x33800000, 0x34000000, 0x1e3ce508, 0x60ad78ec,
]
IEDGE = [0, 1, M, 2, 3, 255, 0xFFFFFF00, 32767, 0xFFFF8000, 65535, 16777215, 16777216, 16777217, 0xFEFFFFFF, 33554431,
         33554433, 0x7FFFFF80, 0x7FFFFFBF, 0x7FFFFFC0, 0x7FFFFFFF, 0x80000000, 0x80000001, 0x12345678, 0xEDCBA988, 0xFFFFFF9D]
OPS = {name: i for i, name in enumerate("add sub mul madd msub div sqrt float ufloat oeq olt ole un ueq ult ule".split())}


def is_nan(x):
    return x & 0x7FFFFFFF > 0x7F800000


def is_inf(x):
    return x & 0x7FFFFFFF == 0x7F800000


def fraction(x):
    """The exact value of a finite binary32."""
    biased, frac = x >> 23 & 0xFF, x & 0x7FFFFF
    value = Fraction(frac | 0x800000, 1) * Fraction(2) ** (biased - 150) if biased else Fraction(frac, 1) * Fraction(2) ** -149
    return -value if x >> 31 else value


class Values:
    def __init__(self, seed):
        self.rng = random.Random(seed)
        self.last = 0x3F800000

    def f32(self):
        r, f = self.rng.getrandbits(32), self.rng.getrandbits(32)
        k = r >> 28
        if k <= 2: v = f
        elif k <= 6: v = f & 0x807FFFFF | (120 + (r & 15)) << 23
        elif k <= 8: v = EDGE[(r & 0xFFFF) % len(EDGE)]
        elif k == 9: v = f & 0x807FFFFF
        elif k == 10: v = f & 0x807FFFFF | (1 + (r & 3)) << 23
        elif k == 11: v = f & 0x807FFFFF | (251 + (r & 3)) << 23
        elif k == 12: v = f & 0x80000000 | (127 + (r & 31)) << 23 | (f & 0xFF) << 15
        elif k == 13: v = f & 0x807FF000 | (100 + (r & 63)) << 23
        else: v = self.last ^ (r & 3) ^ (r & 4) << 29
        self.last = v
        return v

    def ctl(self, rm=None):
        return (self.rng.getrandbits(2) if rm is None else rm) | self.rng.getrandbits(16) << 16

    def pairs(self, extra, modes=(0, 1, 2, 3)):
        out = [(a, b, 0, self.ctl(rm)) for a in EDGE for b in EDGE for rm in modes]
        for _ in range(extra):
            a, b = self.f32(), self.f32()
            out += [(a, b, 0, self.ctl(rm)) for rm in modes]
        return out

    def triples(self, extra):
        out = [(EDGE[i], EDGE[j], EDGE[k], self.ctl((i + j + k) & 3))
               for i in range(len(EDGE)) for j in range(i % 4, len(EDGE), 4) for k in range((i + j) % 7, len(EDGE), 7)]
        random_triples = [(self.f32(), self.f32(), self.f32()) for _ in range(extra)]
        products = host([(OPS["mul"], a, b, 0, 0) for a, b, c in random_triples])
        for n, ((a, b, c), (product, _)) in enumerate(zip(random_triples, products)):
            if n & 1:                       # cancellation: the addend is minus the rounded product
                c = product ^ 0x80000000
            out += [(a, b, c, self.ctl(rm)) for rm in range(4)]
        return out

    def singles(self, extra):
        values = EDGE + [self.f32() for _ in range(extra)]
        values += [e << 23 | f for e in range(255) for f in (0, 0x7FFFFF)]
        return [(a, 0, 0, self.ctl(rm)) for a in values for rm in range(4)]

    def to_int_operands(self):
        values = list(EDGE)
        for k in list(range(-6, 7)) + [100, 1000, 65535, 8388607, 16777215]:           # integers and the halves between them
            for delta in (Fraction(0), Fraction(1, 2), Fraction(-1, 2), Fraction(1, 4), Fraction(-1, 4), Fraction(1, 65536)):
                values.append(self.exact(Fraction(k) + delta))
        values = [x for x in values if x is not None]
        for e in (30, 31, 32, 33, 62, 63, 64, 100, 127):                                   # the int32 / uint32 limits and beyond
            for frac in (0, 1, 0x7FFFFF, 0x400000):
                for sign in (0, 1):
                    values.append(sign << 31 | (127 + e) << 23 | frac)
                    values.append(sign << 31 | (127 + e - 15) << 23 | frac)                # the same limits once scaled by 2**15
        for _ in range(500):
            r, f = self.rng.getrandbits(32), self.rng.getrandbits(32)
            values.append(f & 0x807FFFFF | (105 + r % 60) << 23)
        return [(a, 0, 0, self.ctl()) for a in values]

    @staticmethod
    def exact(value):
        """binary32 bits of a Fraction, or None if it is not exactly representable as a normal number."""
        if value == 0:
            return 0
        sign, value = int(value < 0), abs(value)
        exp = 0
        while value >= 2: value /= 2; exp += 1
        while value < 1: value *= 2; exp -= 1
        frac = (value - 1) * (1 << 23)
        if frac.denominator != 1 or not -126 <= exp <= 127:
            return None
        return sign << 31 | (exp + 127) << 23 | int(frac)


def host(records):
    data = b"".join(struct.pack("<5I", *r) for r in records)
    out = subprocess.run([str(HERE / "torture/fp_ref_host")], input=data, capture_output=True, check=True).stdout
    assert len(out) == 8 * len(records)
    return list(struct.iter_unpack("<2I", out))


# ---- references ---------------------------------------------------------------------------------
def model_nan(operands):
    """SILICON_QUESTIONS nan_propagation = 'last', nan_signaling = True: the last NaN operand in
    (FR[s], FR[t][, FR[r]]), quieted; 0x7fc00000 when no operand is NaN."""
    nans = [x for x in operands if is_nan(x)]
    return nans[-1] | QUIET if nans else DNAN


def divsqrt_nan(op, operands):
    """SILICON_QUESTIONS divsqrt_nan = 'silicon' (measured on board S2): a NaN dividend wins, quieted, its
    sign kept; else a NaN divisor, quieted, sign flipped; a NaN square-root operand quieted, sign flipped;
    0x7fc00000 for an invalid operation."""
    if is_nan(operands[0]):
        return (operands[0] | QUIET) ^ (0x80000000 if op == "sqrt" else 0)
    if op == "div" and is_nan(operands[1]):
        return (operands[1] | QUIET) ^ 0x80000000
    return DNAN


def ref_host(op, operands, fused=False):
    """operands(w0, w1, w2) -> the instruction's operands in (FR[s], FR[t][, FR[r]]) order."""
    def expect(vectors):
        results = host([(OPS[op], w0, w1, w2, ctl & 3) for w0, w1, w2, ctl in vectors])
        out = []
        for (w0, w1, w2, ctl), (bits, flags) in zip(vectors, results):
            ops = operands(w0, w1, w2)
            if is_nan(bits):
                bits = divsqrt_nan(op, ops) if op in ("div", "sqrt") else model_nan(ops)
            if fused and is_nan(ops[2]) and ((is_inf(ops[0]) and not ops[1] & 0x7FFFFFFF) or (is_inf(ops[1]) and not ops[0] & 0x7FFFFFFF)):
                flags |= V
            out.append((bits, flags << 7, ctl >> 16, 0))
        return out
    return expect


def ref_compare(op, bit):
    def expect(vectors):
        results = host([(OPS[op], w0, w1, 0, 0) for w0, w1, w2, ctl in vectors])
        return [(0, flags << 7, (ctl >> 16) & ~(1 << bit) | truth << bit, 0) for (w0, w1, w2, ctl), (truth, flags) in zip(vectors, results)]
    return expect


def ref_to_int(rounding, scale, unsigned=False):
    """SILICON_QUESTIONS ftoi_saturation, computed on fractions."""
    def one(x):
        top = 0xFFFFFFFF if unsigned else 0x7FFFFFFF
        if is_nan(x):
            return top, V
        if is_inf(x):
            return (0x80000000 if x >> 31 else top), V
        value = fraction(x) * 2 ** scale
        whole = rounding(value)
        flags = I if whole != value else 0
        if whole > top:
            return top, V
        if whole < -0x80000000:
            return 0x80000000, V
        if unsigned and whole < 0:
            return whole & M, V
        return whole & M, flags
    def expect(vectors):
        out = []
        for w0, w1, w2, ctl in vectors:
            value, flags = one(w0)
            out.append((value, flags << 7, ctl >> 16, 0))
        return out
    return expect


def ref_plain(fn):
    """fn(w0, w1, w2, br) -> (result, br afterwards, second result); no flags."""
    def expect(vectors):
        out = []
        for w0, w1, w2, ctl in vectors:
            result, br, second = fn(w0, w1, w2, ctl >> 16)
            out.append((result & M, 0, br & 0xFFFF, second & M))
        return out
    return expect


def bit(value, n):
    return value >> n & 1


def with_bit(value, n, on):
    return value | 1 << n if on else value & ~(1 << n)


# ---- families -------------------------------------------------------------------------------------
class Family:
    """unicorn: True = QEMU 5.0.1 has the instruction; False = it does not (stock QEMU 5.0.1 faults there;
    the Unicorn engine has had these instructions since its production hardening);
    None = not comparable (a convention of xtemu's own), listed and not compared."""

    def __init__(self, name, body, vectors, expect, unicorn=True, reference="exact", default_fault=None):
        self.name, self.body, self.vectors, self.expect = name, body, vectors, expect
        self.unicorn, self.reference, self.default_fault = unicorn, reference, default_fault


DIV_LIBGCC = """div0.s f3,f2; nexp01.s f4,f2; const.s f5,1; maddn.s f5,f4,f3; mov.s f6,f3; mov.s f7,f2; nexp01.s f2,f1;
 maddn.s f6,f5,f6; const.s f5,1; const.s f0,0; neg.s f8,f2; maddn.s f5,f4,f6; maddn.s f0,f8,f3; mkdadj.s f7,f1;
 maddn.s f6,f5,f6; maddn.s f8,f4,f0; const.s f3,1; maddn.s f3,f4,f6; maddn.s f0,f8,f6; neg.s f2,f2; maddn.s f6,f3,f6;
 maddn.s f2,f4,f0; addexpm.s f0,f7; addexp.s f6,f7; divn.s f0,f2,f6"""                       # f1 / f2 -> f0
DIV_IDF = """div0.s f3,f1; nexp01.s f4,f1; const.s f5,1; maddn.s f5,f4,f3; mov.s f6,f3; mov.s f7,f1; nexp01.s f8,f0;
 maddn.s f6,f5,f3; const.s f5,1; const.s f2,0; neg.s f9,f8; maddn.s f5,f4,f6; maddn.s f2,f9,f3; mkdadj.s f7,f0;
 maddn.s f6,f5,f6; maddn.s f9,f4,f2; const.s f5,1; maddn.s f5,f4,f6; maddn.s f2,f9,f6; neg.s f9,f8; maddn.s f6,f5,f6;
 maddn.s f9,f4,f2; addexpm.s f2,f7; addexp.s f6,f7; divn.s f2,f9,f6"""                       # f0 / f1 -> f2 (ESP-IDF test_fp.c)
SQRT_LIBGCC = """sqrt0.s f2,f1; const.s f3,0; maddn.s f3,f2,f2; nexp01.s f4,f1; const.s f0,3; addexp.s f4,f0;
 maddn.s f0,f3,f4; nexp01.s f3,f1; neg.s f5,f3; maddn.s f2,f0,f2; const.s f0,0; const.s f6,0; const.s f7,0;
 maddn.s f0,f5,f2; maddn.s f6,f2,f4; const.s f4,3; maddn.s f7,f4,f2; maddn.s f3,f0,f0; maddn.s f4,f6,f2; neg.s f2,f7;
 maddn.s f0,f3,f2; maddn.s f7,f4,f7; mksadj.s f2,f1; nexp01.s f1,f1; maddn.s f1,f0,f0; neg.s f3,f7; addexpm.s f0,f2;
 addexp.s f3,f2; divn.s f0,f1,f3"""                                                          # sqrt(f1) -> f0
SQRT_IDF = """sqrt0.s f2,f0; const.s f5,0; maddn.s f5,f2,f2; nexp01.s f3,f0; const.s f4,3; addexp.s f3,f4;
 maddn.s f4,f5,f3; nexp01.s f5,f0; neg.s f6,f5; maddn.s f2,f4,f2; const.s f1,0; const.s f4,0; const.s f7,0;
 maddn.s f1,f6,f2; maddn.s f4,f2,f3; const.s f6,3; maddn.s f7,f6,f2; maddn.s f5,f1,f1; maddn.s f6,f4,f2; neg.s f3,f7;
 maddn.s f1,f5,f3; maddn.s f7,f6,f7; mksadj.s f2,f0; nexp01.s f5,f0; maddn.s f5,f1,f1; neg.s f3,f7; addexpm.s f1,f2;
 addexp.s f3,f2; divn.s f1,f5,f3"""                                                          # sqrt(f0) -> f1 (ESP-IDF test_fp.c)


def lines(program):
    return [step.strip().replace(",", ", ") for step in program.replace("\n", " ").split(";")]


def changed(program, old, new):
    assert program.count(old) == 1
    return program.replace(old, new)


def families(seed=0x5EED):
    v = Values(seed)
    fams = []
    add = lambda *args, **kw: fams.append(Family(*args, **kw))
    two = lambda w0, w1, w2: (w0, w1)
    three = lambda w0, w1, w2: (w0, w1, w2)

    # arithmetic against the host FPU
    add("add.s", ["wfr f1, a8", "wfr f2, a9", "add.s f0, f1, f2", "rfr a13, f0"], v.pairs(1500), ref_host("add", two), reference="host")
    add("sub.s", ["wfr f4, a8", "wfr f5, a9", "sub.s f6, f4, f5", "rfr a13, f6"], v.pairs(1500), ref_host("sub", two), reference="host")
    add("mul.s", ["wfr f14, a8", "wfr f15, a9", "mul.s f14, f14, f15", "rfr a13, f14"], v.pairs(1500), ref_host("mul", two), reference="host")
    add("madd.s", ["wfr f1, a8", "wfr f2, a9", "wfr f3, a10", "madd.s f3, f1, f2", "rfr a13, f3"], v.triples(2500),
        ref_host("madd", three, fused=True), reference="host")
    add("msub.s", ["wfr f9, a8", "wfr f10, a9", "wfr f11, a10", "msub.s f11, f9, f10", "rfr a13, f11"], v.triples(2500),
        ref_host("msub", three, fused=True), reference="host")
    for scale in (0, 1, 8, 15):
        ints = [(i, scale, 0, v.ctl(rm)) for i in IEDGE + [v.rng.getrandbits(32) >> v.rng.randrange(32) for _ in range(150)] for rm in range(4)]
        add(f"float.s scale {scale}", [f"float.s f2, a8, {scale}", "rfr a13, f2"], ints, ref_host("float", lambda w0, w1, w2: ()), reference="host")
        add(f"ufloat.s scale {scale}", [f"ufloat.s f12, a8, {scale}", "rfr a13, f12"], ints, ref_host("ufloat", lambda w0, w1, w2: ()), reference="host")
    for n, (name, reg) in enumerate(zip("oeq olt ole un ueq ult ule".split(), (0, 3, 5, 7, 9, 12, 15))):
        add(f"{name}.s", ["wfr f1, a8", "wfr f2, a9", f"{name}.s b{reg}, f1, f2"], v.pairs(1500, modes=(None,)), ref_compare(name, reg), reference="host")

    # the divide and square-root helper sequences, in libgcc's and in ESP-IDF test_fp.c's register allocation
    add("divide sequence (libgcc __divsf3)", ["wfr f1, a8", "wfr f2, a9"] + lines(DIV_LIBGCC) + ["rfr a13, f0"], v.pairs(1500),
        ref_host("div", two), unicorn=False, reference="host")
    add("divide sequence (ESP-IDF test_fp.c registers)", ["wfr f0, a8", "wfr f1, a9"] + lines(DIV_IDF) + ["rfr a13, f2"], v.pairs(300),
        ref_host("div", two), unicorn=False, reference="host")
    add("square-root sequence (libgcc __ieee754_sqrtf)", ["wfr f1, a8"] + lines(SQRT_LIBGCC) + ["rfr a13, f0"], v.singles(2500),
        ref_host("sqrt", lambda w0, w1, w2: (w0,)), unicorn=False, reference="host")
    add("square-root sequence (ESP-IDF test_fp.c registers)", ["wfr f0, a8"] + lines(SQRT_IDF) + ["rfr a13, f1"], v.singles(500),
        ref_host("sqrt", lambda w0, w1, w2: (w0,)), unicorn=False, reference="host")
    for imm in range(4):
        add(f"const.s {imm}", [f"const.s f4, {imm}", "rfr a13, f4"], [(0, 0, 0, v.ctl())],
            ref_plain(lambda w0, w1, w2, br, imm=imm: ((0, 0x3F800000, 0x40000000, 0x3F000000)[imm], br, 0)), unicorn=False)

    # float to integer, with saturation
    to_int = v.to_int_operands()
    for name, rounding, unsigned in (("trunc.s", math.trunc, False), ("utrunc.s", math.trunc, True), ("round.s", round, False),
                                     ("floor.s", math.floor, False), ("ceil.s", math.ceil, False)):
        for scale in (0, 1, 7, 15):
            add(f"{name} scale {scale}", ["wfr f6, a8", f"{name} a13, f6, {scale}"], to_int, ref_to_int(rounding, scale, unsigned))

    # moves, loads and stores
    words = [(v.f32(), v.rng.getrandbits(32), v.rng.getrandbits(32), v.ctl()) for _ in range(120)] + [(e, ~e & M, 0, v.ctl()) for e in EDGE]
    add("wfr rfr mov.s", ["wfr f9, a8", "mov.s f10, f9", "rfr a13, f10"], words, ref_plain(lambda w0, w1, w2, br: (w0, br, 0)))
    add("abs.s", ["wfr f9, a8", "abs.s f10, f9", "rfr a13, f10"], words, ref_plain(lambda w0, w1, w2, br: (w0 & 0x7FFFFFFF, br, 0)))
    add("neg.s", ["wfr f9, a8", "neg.s f9, f9", "rfr a13, f9"], words, ref_plain(lambda w0, w1, w2, br: (w0 ^ 0x80000000, br, 0)))
    add("lsi", ["s32i a8, a5, 40", "lsi f3, a5, 40", "rfr a13, f3"], words, ref_plain(lambda w0, w1, w2, br: (w0, br, 0)))
    add("ssi", ["wfr f3, a8", "ssi f3, a5, 1020", "l32i a13, a5, 1020"], words, ref_plain(lambda w0, w1, w2, br: (w0, br, 0)))
    index = ["extui a12, a9, 0, 8", "slli a12, a12, 2", "add a6, a5, a12"]              # a12 = (w1 & 255) * 4, a6 = scratch + a12
    add("lsx", index + ["s32i a8, a6, 0", "lsx f3, a5, a12", "rfr a13, f3"], words, ref_plain(lambda w0, w1, w2, br: (w0, br, 0)))
    add("ssx", index + ["wfr f3, a8", "ssx f3, a5, a12", "l32i a13, a6, 0"], words, ref_plain(lambda w0, w1, w2, br: (w0, br, 0)))
    add("lsip", ["s32i a9, a5, 52", "s32i a8, a5, 0", "mov a12, a5", "lsip f3, a12, 52", "rfr a13, f3", "sub a14, a12, a5"], words,
        ref_plain(lambda w0, w1, w2, br: (w0, br, 52)), unicorn=False)
    add("ssip", ["s32i a9, a5, 0", "s32i a9, a5, 12", "wfr f3, a8", "mov a12, a5", "ssip f3, a12, 12", "l32i a13, a5, 0",
                 "l32i a15, a5, 12", "sub a14, a12, a5", "add a14, a14, a15"], words,
        ref_plain(lambda w0, w1, w2, br: (w0, br, 12 + w1)), unicorn=False)
    add("lsxp", index + ["s32i a9, a6, 0", "s32i a8, a5, 0", "mov a15, a5", "lsxp f3, a15, a12", "rfr a13, f3", "sub a14, a15, a5"], words,
        ref_plain(lambda w0, w1, w2, br: (w0, br, (w1 & 255) * 4)), unicorn=False)
    add("ssxp", index + ["s32i a9, a6, 0", "s32i a9, a5, 0", "wfr f3, a8", "mov a15, a5", "ssxp f3, a15, a12", "l32i a13, a5, 0",
                         "sub a14, a15, a5"], words, ref_plain(lambda w0, w1, w2, br: (w0, br, (w1 & 255) * 4)), unicorn=False)

    # conditional moves and branches
    conds = [(v.rng.getrandbits(32), v.rng.getrandbits(32), c, v.ctl()) for c in (0, 1, 0x7FFFFFFF, 0x80000000, M, 0x12345678) for _ in range(8)]
    for name, test in (("moveqz.s", lambda c: c == 0), ("movnez.s", lambda c: c != 0), ("movltz.s", lambda c: c >> 31 == 1), ("movgez.s", lambda c: c >> 31 == 0)):
        add(name, ["wfr f2, a8", "wfr f7, a9", f"{name} f2, f7, a10", "rfr a13, f2"], conds,
            ref_plain(lambda w0, w1, w2, br, test=test: (w1 if test(w2) else w0, br, 0)))
    for name, sense, reg in (("movt.s", 1, 10), ("movf.s", 0, 5)):
        add(name, ["wfr f2, a8", "wfr f7, a9", f"{name} f2, f7, b{reg}", "rfr a13, f2"], conds,
            ref_plain(lambda w0, w1, w2, br, sense=sense, reg=reg: (w1 if bit(br, reg) == sense else w0, br, 0)))
    for name, sense, reg in (("movt", 1, 4), ("movf", 0, 13)):
        add(name, ["mov a13, a8", f"{name} a13, a9, b{reg}"], conds,
            ref_plain(lambda w0, w1, w2, br, sense=sense, reg=reg: (w1 if bit(br, reg) == sense else w0, br, 0)))
    for name, sense, reg in (("bt", 1, 6), ("bf", 0, 14), ("bt", 1, 0), ("bf", 0, 15)):
        add(f"{name} b{reg}", ["movi a13, 1", f"{name} b{reg}, .Lt{{L}}", "movi a13, 0", ".Lt{L}:"], conds,
            ref_plain(lambda w0, w1, w2, br, sense=sense, reg=reg: (int(bit(br, reg) == sense), br, 0)))

    # boolean logic
    brs = [(0, 0, 0, b << 16) for b in [0, 0xFFFF] + [1 << n for n in range(16)] + [0xFFFF ^ 1 << n for n in range(16)]
           + [v.rng.getrandbits(16) for _ in range(60)]]
    logic = {"andb": lambda s, t: s & t, "andbc": lambda s, t: s & (1 - t), "orb": lambda s, t: s | t, "orbc": lambda s, t: s | (1 - t),
             "xorb": lambda s, t: s ^ t}
    for name, fn in logic.items():
        for r, s, t in ((1, 6, 11), (0, 0, 15), (15, 3, 3), (7, 7, 7), (4, 12, 4), (9, 2, 9)):
            add(f"{name} b{r}, b{s}, b{t}", [f"{name} b{r}, b{s}, b{t}"], brs,
                ref_plain(lambda w0, w1, w2, br, fn=fn, r=r, s=s, t=t: (0, with_bit(br, r, fn(bit(br, s), bit(br, t))), 0)))
    for name, width, every in (("any4", 4, False), ("all4", 4, True), ("any8", 8, False), ("all8", 8, True)):
        for t, s in ((3, 4), (0, 0), (15, 12), (9, 8)) if width == 4 else ((2, 8), (9, 0), (8, 8), (0, 0)):
            mask = (1 << width) - 1
            add(f"{name} b{t}, b{s}", [f"{name} b{t}, b{s}"], brs,
                ref_plain(lambda w0, w1, w2, br, t=t, s=s, mask=mask, every=every:
                          (0, with_bit(br, t, (br >> s & mask) == mask if every else (br >> s & mask) != 0), 0)))

    # special registers
    regs = [(a, b, 0, v.ctl(0)) for a in (0, 1, 2, 3, 0x7C, 0x7F, 0xF80, 0xFFF, 0xFFFFF000, M, 0x12345678) for b in (0, 0xF80, 0x7F, M, 0xABCDE123)]
    add("rur/wur fcr, fsr", ["wur.fcr a8", "rur.fcr a13", "wur.fsr a9", "rur.fsr a14"], regs,
        lambda vectors: [(w0, w1, ctl >> 16, w1) for w0, w1, w2, ctl in vectors])
    sticky = [(a, b, preset, v.ctl(rm)) for a, b in ((0x7F7FFFFF, 0x7F7FFFFF), (0x3F800001, 0x3F800001), (0x00800000, 0x3F000001),
                                                      (0x7F800000, 0xFF800000), (0x3F800000, 0x40000000), (0x7FA00001, 0x3F800000))
              for preset in (0, 0x80, 0x800, 0xF80, 0x12345000, M) for rm in range(4)]
    def expect_sticky(vectors):
        sums = host([(OPS["add"], w0, w1, 0, ctl & 3) for w0, w1, w2, ctl in vectors])
        products = host([(OPS["mul"], w0, w1, 0, ctl & 3) for w0, w1, w2, ctl in vectors])
        return [(model_nan((w0, w1)) if is_nan(p) else p, w2 | (fs | fp) << 7, ctl >> 16, 0)
                for (w0, w1, w2, ctl), (s, fs), (p, fp) in zip(vectors, sums, products)]
    add("FSR accumulates over add.s then mul.s", ["wur.fsr a10", "wfr f1, a8", "wfr f2, a9", "add.s f0, f1, f2", "mul.s f3, f1, f2", "rfr a13, f3"],
        sticky, expect_sticky, reference="host")
    srs = [(v.rng.getrandbits(32), v.rng.getrandbits(32), 0, v.ctl()) for _ in range(40)] + [(M, 0, 0, 0), (0, M, 0, M)]
    add("rsr/wsr/xsr br", ["wsr.br a8", "rsr.br a13", "mov a14, a9", "xsr.br a14"], srs,
        lambda vectors: [(w0 & 0xFFFF, 0, w1 & 0xFFFF, w0 & 0xFFFF) for w0, w1, w2, ctl in vectors])
    add("rsr/wsr/xsr scompare1", ["wsr.scompare1 a8", "rsr.scompare1 a13", "mov a14, a9", "xsr.scompare1 a14", "rsr.scompare1 a12", "xor a13, a13, a12"], srs,
        ref_plain(lambda w0, w1, w2, br: (w0 ^ w1, br, w0)))
    add("rsil, rsr/wsr/xsr ps", ["rsr.ps a13", "rsil a14, 5", "rsr.ps a12", "slli a12, a12, 8", "xor a13, a13, a12", "wsr.ps a14", "rsync",
                                 "extui a12, a8, 0, 4", "or a12, a14, a12", "xsr.ps a12", "rsync", "rsr.ps a15", "wsr.ps a12", "rsync",
                                 "xor a14, a12, a15"], [(level, 0, 0, v.ctl()) for level in range(16)],
        ref_plain(lambda w0, w1, w2, br: (0x60020 ^ 0x60025 << 8, br, w0)))
    add("rsr/wsr/xsr windowbase, windowstart",
        ["rsr.windowbase a13", "rsr.windowstart a14", "slli a14, a14, 8", "or a14, a14, a13", "addi a12, a13, 1", "wsr.windowbase a12", "rsync",
         "movi a9, 0x155", "add a9, a9, a4",              # rotated by one quadrant: a9 is the old a13, a4 the old a8
         "rsr.windowbase a8", "addi a8, a8, -1", "xsr.windowbase a8", "rsync",     # back; the old base lands in the rotated a8 = a12
         "slli a12, a12, 16", "or a14, a14, a12",
         "rsr.windowstart a12", "mov a15, a12", "xsr.windowstart a15", "xor a15, a15, a12", "or a14, a14, a15", "wsr.windowstart a12", "rsync"], srs,
        ref_plain(lambda w0, w1, w2, br: (w0 + 0x155, br, 0x030502)))
    add("PS.EXCM stops the loop-back", ["rsr.ps a12", "movi a15, 0x10", "or a15, a12, a15", "wsr.ps a15", "rsync", "movi a13, 0", "movi a15, 5",
                                        ".end no-transform", "loop a15, .Le{L}", ".begin no-transform",     # the assembler aligns the loop
                                        "addi a13, a13, 1", ".Le{L}:", "wsr.ps a12", "rsync", "movi a14, 0", "movi a15, 5",
                                        ".end no-transform", "loop a15, .Lf{L}", ".begin no-transform", "addi a14, a14, 1", ".Lf{L}:"], srs[:4],
        ref_plain(lambda w0, w1, w2, br: (1, br, 5)))
    add("rsr/wsr/xsr ccount (xtemu's one count per instruction)",
        ["rsr.ccount a13", "nop", "nop", "rsr.ccount a12", "sub a13, a12, a13", "wsr.ccount a8", "rsr.ccount a14", "sub a14, a14, a8",
         "mov a12, a9", "xsr.ccount a12", "rsr.ccount a15", "sub a15, a15, a9", "sub a12, a12, a8", "slli a15, a15, 8", "slli a12, a12, 16",
         "or a14, a14, a15", "or a14, a14, a12"], srs, ref_plain(lambda w0, w1, w2, br: (3, br, 0x040101)), unicorn=None)
    add("lsi at an unaligned address", ["s32i a8, a5, 64", "s32i a9, a5, 68", "addi a12, a5, 1", "lsi f3, a12, 64", "rfr a13, f3"], words[:8],
        ref_plain(lambda w0, w1, w2, br: (w0, br, 0)), default_fault="LoadStoreAlignment")
    return fams


FAULTS = [   # (what, body of a function called with a2 = 0x40000000 (2.0), a3 = scratch = 0x3fa00000 (1.25); expected fault text)
    ("rfr of a div0.s result", ["wfr f0, a2", "div0.s f1, f0", "rfr a2, f1"], "helper"),
    ("ssi of a nexp01.s result", ["wfr f0, a2", "nexp01.s f1, f0", "ssi f1, a3, 0"], "helper"),
    ("add.s on a sqrt0.s result", ["wfr f0, a2", "sqrt0.s f1, f0", "add.s f2, f1, f0"], "helper"),
    ("abs.s of a helper result", ["wfr f0, a2", "div0.s f1, f0", "abs.s f2, f1"], "helper"),
    ("oeq.s on a helper result", ["wfr f0, a2", "div0.s f1, f0", "oeq.s b0, f1, f0"], "helper"),
    ("trunc.s of a helper result", ["wfr f0, a2", "div0.s f1, f0", "trunc.s a2, f1, 0"], "helper"),
    ("mkdadj.s on a helper result", ["wfr f0, a2", "div0.s f1, f0", "mkdadj.s f1, f0"], "helper"),
    ("maddn.s outside a sequence, then rfr", ["wfr f0, a2", "wfr f1, a2", "wfr f2, a2", "maddn.s f0, f1, f2", "rfr a2, f0"], "helper"),
    ("addexp.s outside a sequence, then rfr", ["wfr f0, a2", "wfr f1, a2", "addexp.s f0, f1", "rfr a2, f0"], "helper"),
    ("divn.s on plain values", ["wfr f0, a2", "wfr f1, a2", "wfr f2, a2", "divn.s f0, f1, f2"], "not built by"),
    ("divide sequence with one maddn.s's factors exchanged",
     ["wfr f1, a2", "wfr f2, a3"] + lines(changed(DIV_LIBGCC, "maddn.s f0,f8,f3", "maddn.s f0,f3,f8")), "not built by"),
    ("divide sequence with mkdadj.s's operands exchanged",
     ["wfr f1, a2", "wfr f2, a3"] + lines(changed(DIV_LIBGCC, "mkdadj.s f7,f1", "mov.s f9,f1; mkdadj.s f9,f7; mov.s f7,f9")), "not built by"),
    ("square-root sequence one Newton step short",
     ["wfr f1, a2"] + lines(changed(SQRT_LIBGCC, "maddn.s f7,f4,f7; ", "")), "not built by"),
    ("const.s with a reserved immediate", ["const.s f0, 4"], "reserved immediate"),
    ("recip0.s", ["wfr f0, a2", "recip0.s f1, f0"], "unmodelled instruction 8010fa"),
    ("rsqrt0.s", ["wfr f0, a2", "rsqrt0.s f1, f0"], "unmodelled instruction a010fa"),
    ("unaligned lsi", ["addi a3, a3, 2", "lsi f0, a3, 0"], "LoadStoreAlignment"),
    ("unaligned ssi", ["wfr f0, a2", "addi a3, a3, 1", "ssi f0, a3, 4"], "LoadStoreAlignment"),
    ("unaligned ssip", ["wfr f0, a2", "addi a3, a3, 3", "ssip f0, a3, 4"], "LoadStoreAlignment"),
    ("unaligned lsx", ["movi a4, 2", "lsx f0, a3, a4"], "LoadStoreAlignment"),
    ("retw with PS.WOE clear", ["rsr.ps a2", "movi a3, 1", "slli a3, a3, 18", "xor a2, a2, a3", "wsr.ps a2", "rsync"], "PS.WOE"),
]


def assembly(fams):
    out = ["    .text", "    .begin no-transform"]
    for n, fam in enumerate(fams):
        out += ["    .align 4", f"    .global fpv_{n}", f"fpv_{n}:    # {fam.name}", "    entry a1, 32", f".Lv{n}:",
                "    l32i a8, a2, 0", "    l32i a9, a2, 4", "    l32i a10, a2, 8", "    l32i a11, a2, 12",
                "    extui a12, a11, 0, 2", "    wur.fcr a12", "    extui a12, a11, 16, 16", "    wsr.br a12",
                "    movi a12, 0", "    wur.fsr a12", "    movi a13, 0", "    movi a14, 0"]
        out += [("" if line.endswith(":") else "    ") + line.replace("{L}", str(n)) for line in fam.body]
        out += ["    s32i a13, a3, 0", "    rur.fsr a12", "    s32i a12, a3, 4", "    rsr.br a12", "    s32i a12, a3, 8", "    s32i a14, a3, 12",
                "    addi a2, a2, 16", "    addi a3, a3, 16", "    addi a4, a4, -1", f"    beqz a4, .Lx{n}", f"    j .Lv{n}", f".Lx{n}:", "    retw"]
    for n, (what, body, text) in enumerate(FAULTS):
        out += ["    .align 4", f"    .global fpx_{n}", f"fpx_{n}:    # {what}", "    entry a1, 32"] + ["    " + line for line in body] + ["    retw"]
    return "\n".join(out + ["    .end no-transform", ""])


def build(fams):
    path = HERE / "torture/fpv.elf"
    subprocess.run(["xtensa-esp32s3-elf-gcc", "-nostdlib", "-x", "assembler", "-", "-T", str(HERE / "torture/link.ld"), "-Wl,-e,fpv_0",
                    "-o", str(path)], input=assembly(fams), text=True, check=True)
    return xtelf.Elf(path), path


NOT_MODELLED = {"recip0.s", "rsqrt0.s"}      # in the image only as fault vectors


def decode_gate(path):
    """Every instruction of the image must decode in xtemu exactly as objdump prints it."""
    listing = subprocess.run(["xtensa-esp32s3-elf-objdump", "-d", str(path)], capture_output=True, text=True, check=True).stdout
    count, names = 0, set()
    for line in listing.splitlines():
        m = re.match(r"^\s*([0-9a-f]+):\s+([0-9a-f]+)\s+(\S+)(?:\s+(.*))?$", line)
        if not m or m.group(3) == ".byte":
            continue
        pc, raw, name, rest = int(m.group(1), 16), m.group(2), m.group(3), (m.group(4) or "").strip()
        b = int(raw, 16).to_bytes(len(raw) // 2, "little") + b"\0"
        got = xtemu.decode(b[0], b[1], b[2], pc)
        if got is None and name in NOT_MODELLED:
            continue
        texts = [x.strip() for x in rest.split(",")] if rest else []
        fmt = xtemu.FORMAT.get(name, "r")
        ok = got is not None and got[0] == len(raw) // 2 and got[1] == name and len(texts) == len(fmt) == len(got[2]) and all(
            (xtemu.operand_value(kind, text.split()[0]) - op) & M == 0 for kind, text, op in zip(fmt, texts, got[2]))
        if not ok:
            raise SystemExit(f"decode gate: {line.strip()} -> {got}")
        count += 1
        names.add(name)
    return count, names


def machine(engine):
    if engine.startswith("unicorn"):
        import ucxt
        xt = ucxt.UcXt(trace_all=False)      # no per-instruction Python hook: the tables are long
    else:
        xt = xtemu.Xt()
    if engine.endswith("-qemu501"):
        xt.use(xtemu.QEMU_5_0_1)
    xt.mem_map(STACK_LO, STACK_HI - STACK_LO)
    xt.mem_map(IN, 0x100000)
    xt.mem_map(OUT, 0x100000)
    xt.mem_map(SCRATCH, 0x1000)
    return xt


def run(engine, elf, n, fam, seen=None):
    """Output rows of one family on one engine, or the fault text."""
    xt = machine(engine)
    elf.load(xt)
    xt.mem_write(IN, b"".join(struct.pack("<4I", *vector) for vector in fam.vectors))
    try:
        call(xt, elf.symbols[f"fpv_{n}"][0], [IN, OUT, len(fam.vectors), SCRATCH], count=200 * len(fam.vectors) + 1000)
    except xtemu.XtFault as fault:
        return str(fault)
    finally:
        if seen is not None:
            seen |= getattr(xt, "seen", set())
    return list(struct.iter_unpack("<4I", xt.mem_read(OUT, 16 * len(fam.vectors))))


COLUMNS = ("result", "fsr", "br", "second")


def differences(a, b):
    """Rows that differ between two engines' outputs, counted by column."""
    counts = [0, 0, 0, 0]
    first = None
    for i, (x, y) in enumerate(zip(a, b)):
        for c in range(4):
            if x[c] != y[c]:
                counts[c] += 1
                first = first if first is not None else i
    return counts, first


def hexrow(row):
    return " ".join(f"{w:08x}" for w in row)


def check_family(elf, n, fam, seen=None):
    """Run one family on xtemu's default model against its reference: (ok, report text, output rows or fault text)."""
    got = run("xtemu", elf, n, fam, seen)
    if fam.default_fault:
        ok = isinstance(got, str) and fam.default_fault in got
        return ok, (f"faults as the default model requires ({fam.default_fault})" if ok else
                    f"WRONG: expected {fam.default_fault}, got {str(got)[:80]}"), got
    if isinstance(got, str):
        return False, f"FAULT {got}", got
    want = fam.expect(fam.vectors)
    bad = [i for i, (g, w) in enumerate(zip(got, want)) if tuple(g) != tuple(w)]
    status = f"{len(fam.vectors) - len(bad)} of {len(fam.vectors)} match the {fam.reference} reference"
    for i in bad[:4]:
        status += f"\n      DIFF vector {i} in={hexrow(fam.vectors[i])}: xtemu {hexrow(got[i])} reference {hexrow(want[i])}"
    return not bad, status, got


def check_fault(elf, n, seen=None, engine="xtemu"):
    """A fault vector on one engine: (it faulted with the expected text, what happened).  The Unicorn
    adapter words a fault as xtemu does, so the same text is required of both."""
    what, body, text = FAULTS[n]
    xt = machine(engine)
    elf.load(xt)
    try:
        call(xt, elf.symbols[f"fpx_{n}"][0], [0x40000000, SCRATCH], count=1000)
        outcome = "no fault"
    except xtemu.XtFault as fault:
        outcome = str(fault)
    if seen is not None:
        seen |= getattr(xt, "seen", set())
    return text in outcome, outcome


def same_outcome(a, b, fault_class=None):
    """Two engines' outputs for one family: identical rows, or (where a fault is the expected outcome)
    faults of the same class."""
    if isinstance(a, str) or isinstance(b, str):
        return isinstance(a, str) and isinstance(b, str) and fault_class is not None and fault_class in a and fault_class in b
    return len(a) == len(b) and all(tuple(x) == tuple(y) for x, y in zip(a, b))


def check_rom_divide(vectors):
    """The retail ROM __divsf3 (the pinned esp32s3_rev0_rom.elf) on the divide vectors: mismatches, or None if no ROM ELF."""
    path = Path(os.environ.get("ESP_ROM_ELF_DIR", Path.home() / ".espressif/tools/esp-rom-elfs/20260528")) / "esp32s3_rev0_rom.elf"
    if not path.exists():
        return None
    rom = xtelf.Elf(path)
    entry, size = rom.symbols["__divsf3"][0], 0x59       # the symbol has no size; entry .. retw.n is 0x59 bytes, as in libgcc
    xt = xtemu.Xt()
    xt.mem_map(STACK_LO, STACK_HI - STACK_LO)
    xt.mem_map(entry & ~0xFFF, 0x2000)
    for vaddr, blob, memsz, flags in rom.segments:
        if vaddr <= entry < vaddr + len(blob):
            xt.mem_write(entry, blob[entry - vaddr:entry - vaddr + size])
    want = ref_host("div", lambda w0, w1, w2: (w0, w1))(vectors)
    bad = 0
    for (w0, w1, w2, ctl), (bits, fsr, br, second) in zip(vectors, want):
        xt.fcr, xt.fsr = ctl & 3, 0
        bad += call(xt, entry, [w0, w1], count=200) != bits or xt.fsr != fsr
    return entry, size, bad


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--unicorn", action="store_true", help="also run on Unicorn and on xtemu with the QEMU_5_0_1 answers")
    ap.add_argument("--only", help="run only the families whose name contains this text")
    args = ap.parse_args()
    start = time.perf_counter()
    fams = families()
    elf, path = build(fams)
    count, names = decode_gate(path)
    print(f"decode gate: {count} instructions of torture/fpv.elf decode as objdump prints them ({len(names)} mnemonics)")
    seen, failed, total, checked = set(), 0, 0, {"host": 0, "exact": 0}
    uc_total = uc_same = uc_families = q_same = uc_faults = 0
    uc_skipped, uc_diff, q_diff, uc_fault_bad = [], {}, [], []
    for n, fam in enumerate(fams):
        if args.only and args.only not in fam.name:
            continue
        ok, status, got = check_family(elf, n, fam, seen)
        total += len(fam.vectors)
        if not fam.default_fault and not isinstance(got, str):
            checked[fam.reference] += len(fam.vectors)
        failed += not ok
        line = f"{'ok  ' if ok else 'FAIL'} {fam.name}: {status}"
        if args.unicorn and fam.unicorn is None:
            uc = run("unicorn", elf, n, fam)
            differing = "faults" if isinstance(uc, str) or isinstance(got, str) else sum(tuple(x) != tuple(y) for x, y in zip(uc, got))
            uc_skipped.append(f"{fam.name}: unicorn differs on {differing} of {len(fam.vectors)} vectors")
            line += f"\n      unicorn: not compared (a convention of xtemu's own); it differs on {differing} of {len(fam.vectors)} vectors"
        elif args.unicorn:
            uc = run("unicorn", elf, n, fam)
            uc_families += 1
            uc_total += len(fam.vectors)
            if same_outcome(uc, got, fam.default_fault):
                uc_same += len(fam.vectors)
                line += (f"\n      unicorn == xtemu default model: " +
                         (f"both fault ({fam.default_fault})" if isinstance(uc, str) else f"identical ({len(uc)} vectors)"))
            else:
                failed += 1
                if isinstance(uc, str) or isinstance(got, str):
                    uc_diff[fam.name] = ("fault", len(fam.vectors))
                    line += (f"\n      unicorn vs xtemu default model: DIFFER: unicorn "
                             f"{uc[:90] if isinstance(uc, str) else 'completes'}; xtemu {got[:90] if isinstance(got, str) else 'completes'}")
                else:
                    counts, first = differences(uc, got)
                    uc_diff[fam.name] = (dict((c, k) for c, k in zip(COLUMNS, counts) if k), len(uc))
                    line += (f"\n      unicorn vs xtemu default model: DIFFER {uc_diff[fam.name][0]}; first: "
                             f"in={hexrow(fam.vectors[first])} unicorn {hexrow(uc[first])} xtemu {hexrow(got[first])}")
            ucq, q = run("unicorn-qemu501", elf, n, fam), run("xtemu-qemu501", elf, n, fam)
            # under the QEMU answers an unaligned access is masked, so no family faults there
            if same_outcome(ucq, q):
                q_same += len(fam.vectors)
                line += f"\n      unicorn[QEMU_5_0_1] == xtemu[QEMU_5_0_1]: identical ({len(q)} vectors)"
            else:
                failed += 1
                q_diff.append(fam.name)
                detail = ""
                if not isinstance(ucq, str) and not isinstance(q, str):
                    counts, first = differences(ucq, q)
                    detail = (f" {dict((c, k) for c, k in zip(COLUMNS, counts) if k)}; first: in={hexrow(fam.vectors[first])} "
                              f"unicorn {hexrow(ucq[first])} xtemu {hexrow(q[first])}")
                else:
                    detail = f" unicorn {str(ucq)[:80] if isinstance(ucq, str) else 'completes'}; xtemu {str(q)[:80] if isinstance(q, str) else 'completes'}"
                line += f"\n      unicorn[QEMU_5_0_1] vs xtemu[QEMU_5_0_1]: DIFFER{detail}"
        print(line)
    faults_ok = 0
    if not args.only:
        for n, (what, body, text) in enumerate(FAULTS):
            ok, outcome = check_fault(elf, n, seen)
            faults_ok += ok
            failed += not ok
            print(f"{'ok  ' if ok else 'FAIL'} fault vector: {what}: {outcome[:110]}")
            if args.unicorn:
                uc_ok, uc_outcome = check_fault(elf, n, engine="unicorn")
                uc_faults += uc_ok
                failed += not uc_ok
                if not uc_ok:
                    uc_fault_bad.append(what)
                print(f"      unicorn: {'the same fault' if uc_ok else 'WRONG'}: {uc_outcome[:110]}")
        rom = check_rom_divide(next(fam for fam in fams if fam.name.startswith("divide sequence (libgcc")).vectors)
        if rom is None:
            print("--   ROM __divsf3: esp32s3_rev0_rom.elf not found, skipped")
        else:
            failed += bool(rom[2])
            print(f"{'ok  ' if not rom[2] else 'FAIL'} ROM __divsf3 ({rom[1]} bytes at {rom[0]:#x} of the pinned esp32s3_rev0_rom.elf) on the "
                  f"libgcc divide vectors: {rom[2]} results or flag sets differ from the host reference")
    has_model = lambda name: hasattr(xtemu.Xt, "x_" + name.replace(".", "_"))
    modelled = {name for name in xtemu.FORMAT if any(k in xtemu.FORMAT[name] for k in "fb48")} | {
        "rsil", "rur.fcr", "wur.fcr", "rur.fsr", "wur.fsr"} | {f"{op}.{reg}" for op in ("rsr", "wsr", "xsr")
                                                                 for reg in ("br", "ps", "ccount", "scompare1", "windowbase", "windowstart")}
    executed = {name for name in modelled & seen if has_model(name)}
    never = sorted(name for name in modelled - executed if has_model(name))
    print(f"\nxtemu: {total} vectors in {len(fams) if not args.only else '-'} families; {checked['host']} checked against the host FPU, "
          f"{checked['exact']} against this file's exact reference; fault vectors {faults_ok} of {len(FAULTS) if not args.only else 0}; "
          f"{failed} failures")
    print(f"mnemonics with a model executed here: {len(executed)} of {len(executed) + len(never)}; not executed: {' '.join(never) or 'none'}; "
          f"decoded without a model: {' '.join(sorted(n for n in modelled if not has_model(n))) or 'none'}")
    if args.unicorn:
        print(f"unicorn vs xtemu default model: {uc_families} families, {uc_total} vectors; identical on {uc_same} vectors, "
              f"{uc_families - len(uc_diff)} families; differing families: {len(uc_diff)}")
        for name, (what, size) in uc_diff.items():
            print(f"   DIFFER {name}: {what} of {size}")
        print(f"unicorn[QEMU_5_0_1] vs xtemu[QEMU_5_0_1]: identical on {q_same} of {uc_total} vectors; differing families: "
              f"{len(q_diff)}{' (' + '; '.join(q_diff) + ')' if q_diff else ''}")
        if not args.only:
            print(f"fault vectors on unicorn: {uc_faults} of {len(FAULTS)} raise the fault xtemu raises"
                  f"{' (WRONG: ' + '; '.join(uc_fault_bad) + ')' if uc_fault_bad else ''}")
        print(f"not compared (named exceptions): {'; '.join(uc_skipped) or 'none'}")
    print(f"elapsed {time.perf_counter() - start:.1f}s")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
