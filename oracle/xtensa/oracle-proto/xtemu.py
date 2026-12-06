#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""xtemu: a small Xtensa LX7 interpreter for function-level differential runs (PROTOTYPE).

Scope: what the ESP32-S3 radio archives and GCC 15.2 use (core, density, windowed registers
with real WindowBase/WindowStart, zero-overhead loops, MUL16/MUL32/MUL32_HIGH, DIV32, MINMAX,
SEXT, CLAMPS, NSA, SALT, SAR shifts, the boolean registers, the single-precision FP
coprocessor, and the special registers BR, PS, CCOUNT, SCOMPARE1, WINDOWBASE, WINDOWSTART,
FCR, FSR).  No MAC16 or S3 "PIE" (EE.*) instructions: decode() returns None for them and the
run faults.  A mnemonic that decodes but has no x_<name> handler would fault too ("unmodelled").

FP arithmetic is exact binary32 in integers, one rounding per operation, in the FCR rounding
mode.  What only silicon can settle is a named choice in SILICON_QUESTIONS / MODEL below.

Window overflow/underflow are not vectored to firmware handlers: the interpreter performs
what _WindowOverflow4/8/12 and _WindowUnderflow4/8/12 do (same stack slots, same order),
so nested real callees, recursion deeper than the 64-entry register file and ROM bodies
run without any vector code in the image.

The API is the subset of Unicorn's that tools/leaf-campaign/verify.py uses:
mem_map / mem_read / mem_write / reg(...) / hook_code / hook_mem / emu_start(count=).
"""
import math

M32 = 0xFFFFFFFF
DRAM_LO, DRAM_HI = 0x3FC88000, 0x3FD00000   # ESP32-S3 internal SRAM on the data bus
IRAM_LO, IRAM_HI = 0x40370000, 0x403E0000   # internal SRAM on the instruction bus: 32-bit aligned only
B4CONST = (-1, 1, 2, 3, 4, 5, 6, 7, 8, 10, 12, 16, 32, 64, 128, 256)
B4CONSTU = (32768, 65536, 2, 3, 4, 5, 6, 7, 8, 10, 12, 16, 32, 64, 128, 256)
SREG = {0: "lbeg", 1: "lend", 2: "lcount", 3: "sar", 4: "br", 12: "scompare1", 72: "windowbase",
        73: "windowstart", 230: "ps", 234: "ccount"}
UREG = {231: "threadptr", 232: "fcr", 233: "fsr"}
FP1OP = {0: "mov.s", 1: "abs.s", 4: "rfr", 5: "wfr", 6: "neg.s", 7: "div0.s", 9: "sqrt0.s", 11: "nexp01.s",
         12: "mksadj.s", 13: "mkdadj.s", 14: "addexp.s", 15: "addexpm.s"}      # 8 recip0.s, 10 rsqrt0.s: not modelled
FP0 = ("add.s", "sub.s", "mul.s", None, "madd.s", "msub.s", "maddn.s", "divn.s", "round.s", "trunc.s",
       "floor.s", "ceil.s", "float.s", "ufloat.s", "utrunc.s")
FP1 = (None, "un.s", "oeq.s", "ueq.s", "olt.s", "ult.s", "ole.s", "ule.s", "moveqz.s", "movnez.s",
       "movltz.s", "movgez.s", "movf.s", "movt.s", None, None)


def sx(value, bits):
    sign = 1 << (bits - 1)
    return ((value & ((1 << bits) - 1)) ^ sign) - sign


def s32(value):
    value &= M32
    return value - 0x100000000 if value & 0x80000000 else value


# operand kinds per mnemonic, in objdump order: r = address register (aN), f = FP register (fN),
# b = boolean register (bN), 4 / 8 = an aligned group of four / eight booleans (objdump prints
# bN:bN+1:...; the operand is N), i = immediate, t = code/literal address
FORMAT = {}
for _names, _fmt in (
    ("add addx2 addx4 addx8 sub subx2 subx4 subx8 and or xor mull muluh mulsh quou quos remu rems "
     "mul16u mul16s min max minu maxu moveqz movnez movltz movgez src salt saltu add.n", "rrr"),
    ("addi addmi l8ui l16ui l16si l32i s8i s16i s32i slli srai srli sext clamps addi.n l32i.n s32i.n", "rri"),
    ("neg abs sll srl sra nsa nsau mov.n movsp", "rr"),
    ("movi movi.n entry", "ri"), ("extui", "rrii"), ("l32r beqz bnez bltz bgez beqz.n bnez.n loop loopnez loopgtz", "rt"),
    ("beq bne blt bge bltu bgeu bany bnone ball bnall bbc bbs", "rrt"),
    ("beqi bnei blti bgei bltui bgeui bbci bbsi", "rit"),
    ("call0 call4 call8 call12 j", "t"), ("callx0 callx4 callx8 callx12 jx ssl ssr ssa8l ssa8b", "r"),
    ("ssai rotw", "i"), ("break", "ii"), ("break.n", "i"),
    ("ret retw ret.n retw.n nop nop.n memw extw isync rsync esync dsync ill ill.n", ""),
    ("lsi ssi lsip ssip float.s ufloat.s", "fri"), ("lsx ssx lsxp ssxp", "frr"), ("wfr", "fr"), ("rfr", "rf"),
    ("mov.s abs.s neg.s div0.s sqrt0.s nexp01.s mksadj.s mkdadj.s addexp.s addexpm.s", "ff"),
    ("const.s", "fi"), ("add.s sub.s mul.s madd.s msub.s maddn.s divn.s", "fff"),
    ("trunc.s utrunc.s round.s floor.s ceil.s", "rfi"), ("un.s oeq.s ueq.s olt.s ult.s ole.s ule.s", "bff"),
    ("moveqz.s movnez.s movltz.s movgez.s", "ffr"), ("movt.s movf.s", "ffb"), ("movt movf", "rrb"),
    ("bt bf", "bt"), ("any4 all4", "b4"), ("any8 all8", "b8"), ("andb andbc orb orbc xorb", "bbb"), ("rsil", "ri"),
):
    for _n in _names.split():
        FORMAT[_n] = _fmt


def operand_value(kind, token):
    """The number an objdump operand token stands for under a FORMAT kind; ValueError if the token is
    not an operand of that kind (so `f3` where an address register is expected is a mismatch)."""
    if kind in "rfb":
        if token[0] != "afb"["rfb".index(kind)]:
            raise ValueError(token)
        return int(token[1:])
    if kind in "48":
        first = int(token.split(":")[0][1:])
        if token != ":".join(f"b{first + i}" for i in range(int(kind))):
            raise ValueError(token)
        return first
    return int(token, 16) if kind == "t" else int(token, 0)


def decode(b0, b1, b2, pc):
    """(size, mnemonic, operands) in objdump operand order, or None if not modelled."""
    op0 = b0 & 0xF
    if op0 >= 8:
        t, s, r = b0 >> 4, b1 & 0xF, b1 >> 4
        if op0 == 8:
            return 2, "l32i.n", (t, s, r * 4)
        if op0 == 9:
            return 2, "s32i.n", (t, s, r * 4)
        if op0 == 10:
            return 2, "add.n", (r, s, t)
        if op0 == 11:
            return 2, "addi.n", (r, s, t if t else -1)
        if op0 == 12:
            if not t & 8:
                imm = ((t & 7) << 4) | r
                return 2, "movi.n", (s, imm - 128 if imm >= 96 else imm)
            return 2, ("bnez.n" if t & 4 else "beqz.n"), (s, pc + 4 + (((t & 3) << 4) | r))
        if op0 == 13:
            if r == 0:
                return 2, "mov.n", (t, s)
            if r == 15:
                name = {0: "ret.n", 1: "retw.n", 3: "nop.n", 6: "ill.n"}.get(t)
                if t == 2:
                    return 2, "break.n", (s,)
                if name and s == 0:
                    return 2, name, ()
        return None
    ins = b0 | b1 << 8 | b2 << 16
    t, s, r, op1, op2 = (ins >> 4) & 15, (ins >> 8) & 15, (ins >> 12) & 15, (ins >> 16) & 15, ins >> 20
    imm8 = ins >> 16
    if op0 == 0:
        if op1 == 0:
            if op2 == 0:
                if r == 0:
                    m, n = t >> 2, t & 3
                    if ins == 0:
                        return 3, "ill", ()
                    if m == 2 and s == 0 and n < 2:
                        return 3, ("ret", "retw")[n], ()
                    if m == 2 and n == 2:
                        return 3, "jx", (s,)
                    if m == 3:
                        return 3, f"callx{n * 4}", (s,)
                    return None
                if r == 1:
                    return 3, "movsp", (t, s)
                if r == 2 and s == 0:
                    name = {0: "isync", 1: "rsync", 2: "esync", 3: "dsync", 12: "memw", 13: "extw", 15: "nop"}.get(t)
                    return (3, name, ()) if name else None
                if r == 4:
                    return 3, "break", (s, t)
                if r == 6:
                    return 3, "rsil", (t, s)
                if 8 <= r <= 11:      # the group starts at a multiple of 4 / 8; binutils ignores the low bits of s
                    return 3, ("any4", "all4", "any8", "all8")[r - 8], (t, s & (12 if r < 10 else 8))
                return None
            if op2 in (1, 2, 3):
                return 3, ("and", "or", "xor")[op2 - 1], (r, s, t)
            if op2 == 4:
                if r in (0, 1, 2, 3) and t == 0:
                    return 3, ("ssr", "ssl", "ssa8l", "ssa8b")[r], (s,)
                if r == 4 and not t & 14:
                    return 3, "ssai", (s | (t & 1) << 4,)
                if r == 8 and s == 0:
                    return 3, "rotw", (sx(t, 4),)
                if r in (14, 15):
                    return 3, ("nsa", "nsau")[r - 14], (t, s)
                return None
            if op2 == 6:
                if s in (0, 1):
                    return 3, ("neg", "abs")[s], (r, t)
                return None
            if op2 >= 8:
                return 3, ("add", "addx2", "addx4", "addx8", "sub", "subx2", "subx4", "subx8")[op2 - 8], (r, s, t)
            return None
        if op1 == 1:
            if op2 in (0, 1):
                return 3, "slli", (r, s, 32 - ((op2 & 1) << 4 | t))
            if op2 in (2, 3):
                return 3, "srai", (r, t, (op2 & 1) << 4 | s)
            if op2 == 4:
                return 3, "srli", (r, t, s)
            if op2 == 8:
                return 3, "src", (r, s, t)
            if op2 == 9 and s == 0:
                return 3, "srl", (r, t)
            if op2 == 10 and t == 0:
                return 3, "sll", (r, s)
            if op2 == 11 and s == 0:
                return 3, "sra", (r, t)
            if op2 in (12, 13):
                return 3, ("mul16u", "mul16s")[op2 - 12], (r, s, t)
            if op2 == 6:
                name = SREG.get(r << 4 | s)
                return (3, "xsr." + name, (t,)) if name else None
            return None
        if op1 == 2:
            name = {0: "andb", 1: "andbc", 2: "orb", 3: "orbc", 4: "xorb", 6: "saltu", 7: "salt", 8: "mull",
                    10: "muluh", 11: "mulsh", 12: "quou", 13: "quos", 14: "remu", 15: "rems"}.get(op2)
            return (3, name, (r, s, t)) if name else None
        if op1 == 3:
            if op2 in (0, 1):
                name = SREG.get(r << 4 | s)
                return (3, ("rsr.", "wsr.")[op2] + name, (t,)) if name else None
            if op2 in (2, 3):
                return 3, ("sext", "clamps")[op2 - 2], (r, s, t + 7)
            if op2 <= 11:
                return 3, ("min", "max", "minu", "maxu", "moveqz", "movnez", "movltz", "movgez")[op2 - 4], (r, s, t)
            if op2 in (12, 13):
                return 3, ("movf", "movt")[op2 - 12], (r, s, t)
            if op2 == 14:
                name = UREG.get(s << 4 | t)
                return (3, "rur." + name, (r,)) if name else None
            if op2 == 15:
                name = UREG.get(r << 4 | s)
                return (3, "wur." + name, (t,)) if name else None
            return None
        if op1 in (4, 5):
            return 3, "extui", (r, t, (op1 & 1) << 4 | s, op2 + 1)
        if op1 == 8:
            name = {0: "lsx", 1: "lsxp", 4: "ssx", 5: "ssxp"}.get(op2)
            return (3, name, (r, s, t)) if name else None
        if op1 == 10:
            if op2 == 15:
                if t == 3:
                    return 3, "const.s", (r, s)
                name = FP1OP.get(t)
                return (3, name, (r, s)) if name else None
            return (3, FP0[op2], (r, s, t)) if FP0[op2] else None
        if op1 == 11:
            return (3, FP1[op2], (r, s, t)) if FP1[op2] else None
        return None
    if op0 == 1:
        return 3, "l32r", (t, (((pc + 3) & ~3) + (((ins >> 8) | 0xFFFF0000) << 2)) & M32)
    if op0 == 2:
        if r in (0, 1, 2, 4, 5, 6, 9):
            name = {0: "l8ui", 1: "l16ui", 2: "l32i", 4: "s8i", 5: "s16i", 6: "s32i", 9: "l16si"}[r]
            return 3, name, (t, s, imm8 << {0: 0, 4: 0, 1: 1, 5: 1, 9: 1, 2: 2, 6: 2}[r])
        if r == 10:
            return 3, "movi", (t, sx(s << 8 | imm8, 12))
        if r == 12:
            return 3, "addi", (t, s, sx(imm8, 8))
        if r == 13:
            return 3, "addmi", (t, s, sx(imm8, 8) << 8)
        return None
    if op0 == 3:
        if r in (0, 4, 8, 12):
            return 3, ("lsi", "ssi", "lsip", "ssip")[r >> 2], (t, s, imm8 << 2)
        return None
    if op0 == 5:
        return 3, f"call{(t & 3) * 4}", (((pc & ~3) + (sx(ins >> 6, 18) << 2) + 4) & M32,)
    if op0 == 6:
        n, m = t & 3, t >> 2
        if n == 0:
            return 3, "j", ((pc + 4 + sx(ins >> 6, 18)) & M32,)
        if n == 1:
            return 3, ("beqz", "bnez", "bltz", "bgez")[m], (s, (pc + 4 + sx(ins >> 12, 12)) & M32)
        if n == 2:
            return 3, ("beqi", "bnei", "blti", "bgei")[m], (s, B4CONST[r], (pc + 4 + sx(imm8, 8)) & M32)
        if m == 0:
            return 3, "entry", (s, (ins >> 12) << 3)
        if m == 1:
            if r in (0, 1):
                return 3, ("bf", "bt")[r], (s, (pc + 4 + sx(imm8, 8)) & M32)
            if r in (8, 9, 10):
                return 3, ("loop", "loopnez", "loopgtz")[r - 8], (s, pc + 4 + imm8)
            return None
        return 3, ("bltui", "bgeui")[m - 2], (s, B4CONSTU[r], (pc + 4 + sx(imm8, 8)) & M32)
    if op0 == 7:
        target = (pc + 4 + sx(imm8, 8)) & M32
        if r in (6, 7, 14, 15):
            return 3, ("bbci", "bbsi")[r >> 3], (s, (r & 1) << 4 | t, target)
        name = ("bnone", "beq", "blt", "bltu", "ball", "bbc", None, None,
                "bany", "bne", "bge", "bgeu", "bnall", "bbs")[r]
        return 3, name, (s, t, target)
    return None


# ---- what only silicon can settle ------------------------------------------------------------
# Each entry is one behaviour the references available here do not settle.  `choice` is what
# xtemu implements and `alternatives` what else it can do; MODEL (below) collects the choices and
# every Xt copies it into xt.model, the one place the interpreter reads them from, so a single
# run can try an alternative (xt.use).  The exception is `unaligned`, which predates this list
# and stays the attribute xt.unaligned that harnesses already set.  `qemu501` is
# what the Unicorn build (QEMU 5.0.1 translators, FPU2000-era helpers) does, `qemu922` what the
# Espressif QEMU 9.2.2 source does for the S3's FPU; `probe` is what the phase 2 board run
# should execute.  Flag names: V invalid, Z divide by zero, O overflow, U underflow, I inexact.
SILICON_QUESTIONS = [
    dict(name="nan_propagation", choice="last", alternatives=("first", "default"),
         question="Which NaN an arithmetic instruction returns when an operand is NaN, and the NaN it makes "
                  "for an invalid operation.  Model: the NaN operand that comes last in (FR[s], FR[t]) for "
                  "add.s/sub.s/mul.s, in (FR[s], FR[t], FR[r]) for madd.s/msub.s and in (dividend, divisor) for "
                  "the divide sequence, with its payload kept; "
                  "an invalid operation (inf-inf, 0*inf, 0/0, inf/inf, sqrt of a negative) gives 0x7fc00000.  "
                  "'first' takes the first NaN in that order; 'default' always gives 0x7fc00000.",
         qemu501="first", qemu922="last (use_first_nan = !XCHAL_HAVE_DFPU = false); 0x7fc00000",
         probe="add.s, mul.s, madd.s on (qNaN payload 1, qNaN payload 2) in both orders and in each operand "
               "position; inf-inf; 0*inf; 0*inf+qNaN.  Record the result bits."),
    dict(name="nan_signaling", choice=True, alternatives=(False,),
         question="Whether a signaling NaN operand (fraction msb clear) is quieted (msb set) in the result and "
                  "raises V.  False: every NaN is quiet, results carry the operand unchanged, no V.",
         qemu501="False (NO_SIGNALING_NANS)", qemu922="True for the S3 (no_signaling_nans = !dfpu)",
         probe="add.s of 0x7fa00001 and 1.0 in both orders: result bits and FSR."),
    dict(name="denormals", choice="ieee", alternatives=(),
         question="Denormal operands and results.  Model: IEEE gradual underflow, nothing flushed to zero; "
                  "a denormal operand is used at its value and a tiny result is rounded at 2**-149.",
         qemu501="ieee", qemu922="ieee",
         probe="mul.s 0x00800000 * 0.5 (expect 0x00400000), add.s of two denormals, mul.s denormal * 2.0, "
               "float.s/trunc.s of denormals, olt.s on denormals."),
    dict(name="ftoi_saturation", choice="max-on-nan", alternatives=(),
         question="trunc.s/round.s/floor.s/ceil.s/utrunc.s when the scaled value is NaN, infinite or out of range.  "
                  "Model: signed conversions give 0x7fffffff for NaN, +inf and positive overflow, 0x80000000 for "
                  "-inf and negative overflow.  utrunc.s gives 0xffffffff for NaN, +inf and positive overflow; a "
                  "negative operand converts as a signed integer (-1.0 -> 0xffffffff, <= -2**31 -> 0x80000000).  "
                  "All of these raise V and not I, except that a negative utrunc.s operand that truncates to 0 "
                  "raises only I.  round.s rounds halfway cases to even.  The scale is applied exactly, so "
                  "trunc.s of a float times 2**scale never overflows to infinity first.",
         qemu501="same values (no flags)",
         qemu922="same values; additionally O|I from its intermediate scalbn when value*2**scale overflows "
                 "binary32, and utrunc.s of a negative overwrites FSR with V alone",
         probe="each conversion on NaN, +-inf, +-2**31, +-2**32, -1.0, -0.5, 0.5, 1.5, 2.5, -2.5, 3e38 with scale 0 and 15."),
    dict(name="fsr_flags", choice="accumulate", alternatives=("none",),
         question="FSR flags.  Model: bits 7..11 = I, U, O, Z, V, sticky until wur.fsr; each instruction raises "
                  "only the flags its iclass in the core description lists (add/sub/mul/madd/msub: V O U I; "
                  "float/ufloat: I; conversions to integer: V I; compares: V; mkdadj: V Z; mksadj: V; divn: O U I).  "
                  "Compares raise V for a signaling NaN, and olt.s/ole.s for any NaN; 0*inf + NaN in madd.s/msub.s "
                  "raises V and returns the NaN.  'none': FSR is plain storage.",
         qemu501="none", qemu922="accumulate; olt.s/ole.s signaling, the other compares quiet",
         probe="wur.fsr 0, then one instruction per flag: 1/3 via the divide sequence, 3e38*3e38, 1e-30*1e-30, "
               "inf-inf, 1.0/0.0, olt.s with a quiet NaN, oeq.s with a quiet NaN; rur.fsr after each."),
    dict(name="tininess", choice="after", alternatives=("before",),
         question="When U is raised for an inexact result: 'after' rounding (the result rounded with unbounded "
                  "exponent is below 2**-126) or 'before' (the exact result is below 2**-126).  They differ only "
                  "for results that round up to exactly 2**-126.",
         qemu501="not observable (no flags)", qemu922="after (softfloat default)",
         probe="mul.s 0x00800001 * 0x3f7ffffe (exact product 2**-126 * (1 - 2**-46), rounds to 0x00800000): U set or not."),
    dict(name="madd_rounding", choice="fused", alternatives=("separate",),
         question="madd.s/msub.s: FR[r] +- FR[s]*FR[t] with the product exact and one rounding ('fused'), or the "
                  "product rounded to binary32 first ('separate').  GCC maps fmaf() to madd.s, so it assumes fused.",
         qemu501="fused", qemu922="fused",
         probe="madd.s with FR[r] = -1.0, FR[s] = FR[t] = 0x3f800800: fused gives 0x3a000400, separate 0x3a000000."),
    dict(name="unaligned", choice="fault", alternatives=("mask", "silicon"),
         question="A 16- or 32-bit load or store at an unaligned address; the answer is xt.unaligned.  'fault' "
                  "raises LoadStoreAlignment; 'mask' ignores the low address bits.  The integer loads and stores "
                  "have been measured on a board (agent/s3-oracle, results/silicon: internal DRAM accesses the "
                  "bytes at the address, IRAM raises LoadStoreAlignment, and aligned sub-word IRAM loads raise "
                  "LoadStoreError), which adds the region-aware 'silicon' policy that oracle_demo grades with; "
                  "every store to IRAM faults because it is unmeasured.  lsi, ssi, lsip, ssip, lsx, ssx, lsxp and ssxp were not in that run; xtemu puts "
                  "them through the same load and store path, so they follow whatever policy is set.",
         qemu501="mask", qemu922="mask",
         probe="lsi and ssi at base+1, +2, +3 in internal DRAM over bytes 10 11 12 .. (as the l32i stages), and in IRAM."),
    dict(name="fcr_fsr_fields", choice="all", alternatives=("qemu-5.0.1", "qemu-9.2.2"),
         question="Which bits of FCR and FSR read back as written.  Model: all 32, because the core description "
                  "has state for every field (RoundMode 1:0, enables 6:2, FPreserved5 11:7, FPreserved20 31:12; "
                  "FSR FPreserved7 6:0, flags 11:7, FPreserved20a 31:12).  The FCR enable bits are stored and "
                  "never trap.",
         qemu501="FCR & 0xfffff07f, FSR & 0xffffff80", qemu922="FCR & 0x7f, FSR & 0xf80",
         probe="wur.fcr / wur.fsr 0xffffffff then rur; wur.fcr with an enable bit set, then raise that flag."),
    dict(name="divsqrt_sequence", choice="ieee-sequence", alternatives=(),
         question="div0.s, sqrt0.s, nexp01.s, mkdadj.s, mksadj.s, maddn.s, addexp.s, addexpm.s and divn.s have no "
                  "public bit-level definition, so their results are not modelled one by one.  xtemu executes them "
                  "symbolically and accepts divn.s only when its operands were built by exactly the libgcc "
                  "__divsf3 or __ieee754_sqrtf dataflow (any register allocation); the result is then the "
                  "correctly rounded IEEE quotient or square root in the FCR rounding mode, V/Z raised at "
                  "mkdadj.s/mksadj.s and O/U/I at divn.s.  Any other use of a helper result faults.  const.s is "
                  "0.0, 1.0, 2.0, 0.5 for immediates 0..3 and faults for 4..15.  recip0.s and rsqrt0.s (libgcc "
                  "__recipsf2, __rsqrtsf2) are not called by anything GCC 15.2 emits; decode() does not know them.",
         qemu501="illegal instruction (older FPU only)",
         qemu922="mkdadj.s computes the quotient and mksadj.s the square root; the other helpers are no-ops "
                 "(maddn.s included) and addexpm.s is a move; const.s takes the immediate modulo 4",
         probe="__divsf3 and __ieee754_sqrtf over the torture_fp operands in all four rounding modes, FSR after "
               "each; then each helper alone on a sweep of operands (div0.s and sqrt0.s depend on few bits)."),
    dict(name="divsqrt_nan", choice="silicon", alternatives=("nan_propagation",),
         question="The NaN that the __divsf3 / __ieee754_sqrtf helper sequences return for a NaN operand.  "
                  "MEASURED (board S2, 2026-12-04, results/silicon/fp): a NaN dividend wins and is returned "
                  "quieted with its own sign; otherwise a NaN divisor is returned quieted with its sign flipped; "
                  "a NaN square-root operand is returned quieted with its sign flipped (the sequences pass the "
                  "NaN through neg.s).  Invalid operations (0/0, inf/inf, sqrt of a negative) give 0x7fc00000.  "
                  "The alternative applies the arithmetic rule of 'nan_propagation' instead.",
         qemu501="no divide/square-root helpers", qemu922="softfloat's rule in mkdadj.s/mksadj.s (no sign flip)",
         probe="done: fp_vectors families 20-23 on board S2, 34,112 divide and 16,544 square-root vectors."),
    dict(name="fp_postincrement", choice="post", alternatives=(),
         question="lsip/ssip/lsxp/ssxp (the S3 has these, not lsiu/ssiu/lsxu/ssxu): access at AR[s], then "
                  "AR[s] += immediate or AR[t].  Named by the ISA; listed because no engine here can confirm it.",
         qemu501="illegal instruction (it knows the pre-increment lsiu family, which the S3 core lacks)",
         qemu922="post-increment",
         probe="lsip f0, a2, 8 with a2 = table: value loaded and a2 afterwards."),
]
MODEL = {q["name"]: q["choice"] for q in SILICON_QUESTIONS}
# Which answers silicon has settled (board S2, ESP32-S3 rev v0.2).  Phase 2 FP run 2026-12-04: all 126
# fp_vectors families (205,883 vectors) captured twice, identical apart from one ccount read, plus
# torture_fp 9/9 equal to the host.  With the choices above, 122 families equal xtemu exactly; the four
# others are entry-state dependent (PS, WindowBase/WindowStart), the ccount convention, and unaligned
# lsi in DRAM (bytes at the address, as xt.unaligned='silicon').  Every implemented alternative is
# contradicted by at least one family (results/silicon/fp-phase2.txt).
MEASURED = {
    "nan_propagation": "last: settled (first and default contradicted)",
    "nan_signaling": "True: settled",
    "denormals": "ieee: matches every denormal vector",
    "ftoi_saturation": "max-on-nan: matches every conversion vector",
    "fsr_flags": "accumulate: settled",
    "tininess": "after: settled",
    "madd_rounding": "fused: settled",
    "unaligned": "DRAM: bytes at the address (integer and lsi; held-out lsi/ssi/lsx/lsip at base+1..3 and new "
                 "immediates all as predicted); IRAM: LoadStoreAlignment / LoadStoreError",
    "fcr_fsr_fields": "all: settled (both QEMU masks contradicted)",
    "divsqrt_sequence": "correctly rounded in all four modes (every numeric divide and square-root vector)",
    "divsqrt_nan": "silicon: fitted on families 20-23, then confirmed held-out (heldout.py seed 0x20261204: "
                   "6,000 NaN-weighted divide and 2,400 sqrt vectors, all as predicted before the run)",
    "fp_postincrement": "post: matches the lsip/ssip/lsxp/ssxp families",
}
# The choices that make xtemu reproduce the Unicorn build bit for bit (the cross-check uses this).
QEMU_5_0_1 = dict(MODEL, nan_propagation="first", nan_signaling=False, fsr_flags="none",
                  fcr_fsr_fields="qemu-5.0.1", unaligned="mask")

# Model conventions that are not silicon questions (timing and reset state are outside the oracle):
#   CCOUNT    advances by one per executed instruction: rsr.ccount reads the number of instructions
#             executed before it since CCOUNT was 0, and the instruction after `wsr.ccount v` reads
#             v + 1.  xt.ccount is what the next instruction would read.
#   PS        starts as WOE | UM (0x40020) with CALLINC from the harness; INTLEVEL only reads back
#             (no interrupts are taken).  With WOE clear or EXCM set, window overflow checks and
#             loop-backs are off, as on hardware, and entry/retw fault.
#   BR, FR, FCR, FSR, SCOMPARE1  start as 0; BR and FR are not windowed.  CPENABLE is not modelled:
#             the FP coprocessor is always enabled.


# ---- IEEE-754 binary32 in integers: exact, one rounding per operation ---------------------------
FP_I, FP_U, FP_O, FP_Z, FP_V = 1, 2, 4, 8, 16          # FSR bits 7..11
RM_NEAREST, RM_ZERO, RM_UP, RM_DOWN = 0, 1, 2, 3        # FCR.RoundMode
F32_SIGN, F32_INF, F32_QUIET, F32_DNAN = 0x80000000, 0x7F800000, 0x00400000, 0x7FC00000
CONST_S = (0x00000000, 0x3F800000, 0x40000000, 0x3F000000)


def f32_is_nan(x):
    return x & 0x7FFFFFFF > F32_INF


def f32_is_snan(x):
    return x & 0x7FFFFFFF > F32_INF and not x & F32_QUIET


def f32_parts(x):
    """(sign, significand, exponent) of a finite binary32: value = (-1)**sign * significand * 2**exponent."""
    biased, fraction = x >> 23 & 0xFF, x & 0x7FFFFF
    return (x >> 31, fraction | 0x800000, biased - 150) if biased else (x >> 31, fraction, -149)


def f32_round(sign, mant, exp, rm, tiny_before=False):
    """Round (-1)**sign * mant * 2**exp to binary32 in rounding mode rm: (bits, flags).  mant > 0 is
    exact, or carries a sticky bit in bit 0 below at least two more bits than the result keeps."""
    def cut(quantum):                      # mant * 2**exp as a multiple of 2**quantum, rounded
        shift = quantum - exp
        if shift <= 0:
            return mant << -shift, False
        kept, rest = mant >> shift, mant & ((1 << shift) - 1)
        if rest:
            if rm == RM_NEAREST:
                half = 1 << (shift - 1)
                kept += rest > half or (rest == half and kept & 1)
            elif rm != RM_ZERO:
                kept += (rm == RM_UP) != bool(sign)
        return kept, rest != 0

    top = mant.bit_length() - 1 + exp      # 2**top <= value < 2**(top + 1)
    quantum = max(top, -126) - 23
    kept, inexact = cut(quantum)
    if kept >> 24:                         # rounded up to the next power of two
        kept >>= 1
        quantum += 1
    flags = FP_I if inexact else 0
    if kept >> 23:
        if quantum + 150 >= 255:
            to_infinity = rm == RM_NEAREST or (rm == RM_UP and not sign) or (rm == RM_DOWN and sign)
            return sign << 31 | (F32_INF if to_infinity else F32_INF - 1), FP_O | FP_I
        bits = sign << 31 | (quantum + 150) << 23 | kept & 0x7FFFFF
    else:
        bits = sign << 31 | kept           # denormal or zero (quantum is -149)
    if inexact and top < -126 and (tiny_before or top < -127 or not cut(-150)[0] >> 24):
        flags |= FP_U
    return bits, flags


def f32_add(a, b, rm, tiny_before=False):
    """a + b for operands that are not NaN: (bits, flags)."""
    a_inf, b_inf = a & 0x7FFFFFFF == F32_INF, b & 0x7FFFFFFF == F32_INF
    if a_inf or b_inf:
        if a_inf and b_inf and a != b:
            return F32_DNAN, FP_V
        return (a if a_inf else b), 0
    sa, ma, ea = f32_parts(a)
    sb, mb, eb = f32_parts(b)
    exp = min(ea, eb)
    total = ((-ma if sa else ma) << (ea - exp)) + ((-mb if sb else mb) << (eb - exp))
    if total == 0:                         # an exact zero: the operands' sign if they agree, else by mode
        return (a if sa == sb else F32_SIGN if rm == RM_DOWN else 0), 0
    return f32_round(int(total < 0), abs(total), exp, rm, tiny_before)


def f32_sub(a, b, rm, tiny_before=False):
    return f32_add(a, b ^ F32_SIGN, rm, tiny_before)


def f32_mul(a, b, rm, tiny_before=False):
    sign = (a ^ b) >> 31
    a_mag, b_mag = a & 0x7FFFFFFF, b & 0x7FFFFFFF
    if a_mag == F32_INF or b_mag == F32_INF:
        return (F32_DNAN, FP_V) if not (a_mag and b_mag) else (sign << 31 | F32_INF, 0)
    if not (a_mag and b_mag):
        return sign << 31, 0
    _, ma, ea = f32_parts(a)
    _, mb, eb = f32_parts(b)
    return f32_round(sign, ma * mb, ea + eb, rm, tiny_before)


def f32_fma(a, b, c, rm, tiny_before=False):
    """a * b + c with the product exact and one rounding, for operands that are not NaN."""
    sign = (a ^ b) >> 31
    a_mag, b_mag, c_inf = a & 0x7FFFFFFF, b & 0x7FFFFFFF, c & 0x7FFFFFFF == F32_INF
    if a_mag == F32_INF or b_mag == F32_INF:
        if not (a_mag and b_mag) or (c_inf and c >> 31 != sign):
            return F32_DNAN, FP_V
        return sign << 31 | F32_INF, 0
    if c_inf:
        return c, 0
    sc, mc, ec = f32_parts(c)
    if not (a_mag and b_mag):              # the product is an exact zero
        return (c if mc or sc == sign else F32_SIGN if rm == RM_DOWN else 0), 0
    _, ma, ea = f32_parts(a)
    _, mb, eb = f32_parts(b)
    exp = min(ea + eb, ec)
    total = ((-ma * mb if sign else ma * mb) << (ea + eb - exp)) + ((-mc if sc else mc) << (ec - exp))
    if total == 0:
        return (F32_SIGN if rm == RM_DOWN else 0), 0
    return f32_round(int(total < 0), abs(total), exp, rm, tiny_before)


def f32_div(a, b, rm, tiny_before=False):
    sign = (a ^ b) >> 31
    a_mag, b_mag = a & 0x7FFFFFFF, b & 0x7FFFFFFF
    if a_mag == F32_INF:
        return (F32_DNAN, FP_V) if b_mag == F32_INF else (sign << 31 | F32_INF, 0)
    if b_mag == F32_INF:
        return sign << 31, 0
    if not b_mag:
        return (sign << 31 | F32_INF, FP_Z) if a_mag else (F32_DNAN, FP_V)
    if not a_mag:
        return sign << 31, 0
    _, ma, ea = f32_parts(a)
    _, mb, eb = f32_parts(b)
    shift = max(0, 30 + mb.bit_length() - ma.bit_length())
    quotient, remainder = divmod(ma << shift, mb)
    return f32_round(sign, quotient << 1 | (remainder != 0), ea - eb - shift - 1, rm, tiny_before)


def f32_sqrt(a, rm, tiny_before=False):
    if not a & 0x7FFFFFFF or a == F32_INF:
        return a, 0
    if a >> 31:
        return F32_DNAN, FP_V
    _, mant, exp = f32_parts(a)
    shift = 60 - mant.bit_length()
    shift += (exp - shift) & 1             # an even exponent under the root
    radicand = mant << shift
    root = math.isqrt(radicand)
    return f32_round(0, root << 1 | (root * root != radicand), (exp - shift) // 2 - 1, rm, tiny_before)


def f32_from_int(value, scale, rm):
    """value * 2**-scale (value a Python integer) rounded once: (bits, flags)."""
    return f32_round(int(value < 0), abs(value), -scale, rm) if value else (0, 0)


def f32_to_int(x, scale, rm):
    """x * 2**scale (x finite) rounded to an integer in mode rm: (integer, inexact)."""
    sign, mant, exp = f32_parts(x)
    exp += scale
    if exp >= 0:
        return (-mant if sign else mant) << exp, False
    kept, rest = mant >> -exp, mant & ((1 << -exp) - 1)
    if rest:
        if rm == RM_NEAREST:
            half = 1 << (-exp - 1)
            kept += rest > half or (rest == half and kept & 1)
        elif rm != RM_ZERO:
            kept += (rm == RM_UP) != bool(sign)
    return (-kept if sign else kept), rest != 0


def f32_order(x):
    """An integer that orders like the finite or infinite binary32 x (+0 and -0 both 0)."""
    return -(x & 0x7FFFFFFF) if x >> 31 else x


class _Helper(tuple):
    """An FP register value produced by a divide/square-root helper instruction: the expression that
    made it, (mnemonic, operand, ...), not a bit pattern.  See SILICON_QUESTIONS 'divsqrt_sequence'."""
    __slots__ = ()


def _helper_template(program, **registers):
    """The expression divn.s sees at the end of a helper sequence written as assembly text."""
    for step in program.split(";"):
        name, operands = step.split()
        ops = operands.split(",")
        if name == "const.s":
            registers[ops[0]] = CONST_S[int(ops[1])]
        elif name == "mov.s":
            registers[ops[0]] = registers[ops[1]]
        elif name in ("maddn.s", "divn.s"):
            registers[ops[0]] = _Helper((name, registers[ops[0]], registers[ops[1]], registers[ops[2]]))
        elif name in ("addexp.s", "addexpm.s", "mkdadj.s"):
            registers[ops[0]] = _Helper((name, registers[ops[0]], registers[ops[1]]))
        else:                              # div0.s sqrt0.s nexp01.s mksadj.s neg.s
            registers[ops[0]] = _Helper((name, registers[ops[1]]))
    return registers[ops[0]]


def _helper_match(template, value, binding, done):
    """True if `value` (an FP register's content) is the template expression; names in the template
    (N, D, X) bind to operand bit patterns, integers in it must be equal."""
    if type(template) is str:
        return type(value) is int and binding.setdefault(template, value) == value
    if type(template) is int:
        return type(value) is int and value == template
    if type(value) is not _Helper or len(value) != len(template) or value[0] != template[0]:
        return False
    if (id(template), id(value)) in done:
        return True
    if all(_helper_match(t, v, binding, done) for t, v in zip(template[1:], value[1:])):
        done.add((id(template), id(value)))
        return True
    return False


# libgcc 15.2 (esp32s3 multilib, libgcc.a) __divsf3 and __ieee754_sqrtf, from the instruction after
# the wfr's to divn.s.  The S3 ROM's __divsf3 is the same code.  N / D = dividend / divisor, X = operand.
_DIV_TEMPLATE = _helper_template(
    "div0.s f3,f2; nexp01.s f4,f2; const.s f5,1; maddn.s f5,f4,f3; mov.s f6,f3; mov.s f7,f2; nexp01.s f2,f1; "
    "maddn.s f6,f5,f6; const.s f5,1; const.s f0,0; neg.s f8,f2; maddn.s f5,f4,f6; maddn.s f0,f8,f3; "
    "mkdadj.s f7,f1; maddn.s f6,f5,f6; maddn.s f8,f4,f0; const.s f3,1; maddn.s f3,f4,f6; maddn.s f0,f8,f6; "
    "neg.s f2,f2; maddn.s f6,f3,f6; maddn.s f2,f4,f0; addexpm.s f0,f7; addexp.s f6,f7; divn.s f0,f2,f6",
    f1="N", f2="D")
_SQRT_TEMPLATE = _helper_template(
    "sqrt0.s f2,f1; const.s f3,0; maddn.s f3,f2,f2; nexp01.s f4,f1; const.s f0,3; addexp.s f4,f0; "
    "maddn.s f0,f3,f4; nexp01.s f3,f1; neg.s f5,f3; maddn.s f2,f0,f2; const.s f0,0; const.s f6,0; "
    "const.s f7,0; maddn.s f0,f5,f2; maddn.s f6,f2,f4; const.s f4,3; maddn.s f7,f4,f2; maddn.s f3,f0,f0; "
    "maddn.s f4,f6,f2; neg.s f2,f7; maddn.s f0,f3,f2; maddn.s f7,f4,f7; mksadj.s f2,f1; nexp01.s f1,f1; "
    "maddn.s f1,f0,f0; neg.s f3,f7; addexpm.s f0,f2; addexp.s f3,f2; divn.s f0,f1,f3",
    f1="X")


class XtFault(Exception):
    pass


class Xt:
    """One Xtensa hart with a flat set of mapped regions and Unicorn-style hooks."""

    def __init__(self):
        self.pages = {}          # page number -> (bytearray, region base)
        self.ar = [0] * 64       # physical address registers
        self.wb = 0              # WindowBase (0..15)
        self.ws = 1              # WindowStart
        self.callinc = 0         # PS.CALLINC
        self.sar = 0
        self.lbeg = self.lend = self.lcount = 0
        self.threadptr = 0
        self.br = 0              # boolean registers b0..b15 (bit n = bn); not windowed
        self.fr = [0] * 16       # FP registers: binary32 bit patterns (or _Helper, see divsqrt_sequence)
        self.scompare1 = 0
        self._ps = 0x40020       # PS without CALLINC: WOE | UM
        self._fcr = self._fsr = 0
        self._ccount = 0
        self.model = {name: answer for name, answer in MODEL.items() if name != "unaligned"}   # this machine's
        #                          answers to SILICON_QUESTIONS; the unaligned one is xt.unaligned, below
        self.pc = 0
        self.icount = 0
        self.spills = self.fills = 0
        self.code_hooks = {}     # address -> [callback(xt, address)]
        self.range_hooks = []    # (lo, hi, callback(xt, address))
        self.rd_hooks = []       # (lo, hi, callback(xt, address, size) -> value or None)
        self.wr_hooks = []       # (lo, hi, callback(xt, address, size, value))
        self.hooked_pages = set()
        self.cache = {}
        self.seen = set()        # mnemonics executed at least once
        # Unaligned 16/32-bit access: "fault" (LoadStoreAlignment), "mask" (ignore the low address
        # bits, as QEMU does) or "silicon" (the grading policy: in internal DRAM access the bytes at
        # the address, as measured on board S2, results/silicon/; fault everywhere else).
        self.unaligned = "fault"
        self.unaligned_log = []  # (pc, address, size) of every unaligned access, for the harness to compare

    # ---- memory -------------------------------------------------------------------------
    def mem_map(self, base, size):
        assert base & 0xFFF == 0 and size & 0xFFF == 0
        buf = bytearray(size)
        for page in range(base >> 12, (base + size) >> 12):
            assert page not in self.pages
            self.pages[page] = (buf, base)

    def mem_write(self, address, data):
        buf, base = self.pages[address >> 12]
        buf[address - base:address - base + len(data)] = data
        self.cache.clear()

    def mem_read(self, address, size):
        buf, base = self.pages[address >> 12]
        return bytes(buf[address - base:address - base + size])

    def _align(self, address, size):
        if size < 4 and IRAM_LO <= address < IRAM_HI and not address & (size - 1):
            # board S2, 2026-12-04: aligned l8ui/l16ui/l16si on the instruction bus raise
            # LoadStoreError (unaligned ones raise LoadStoreAlignment, below)
            raise XtFault(f"LoadStoreError (sub-word access to IRAM) at pc={self.pc:#x} address={address:#x}")
        if size > 1 and address & (size - 1):
            self.unaligned_log.append((self.pc, address, size))
            if self.unaligned == "mask":     # what QEMU does with XCHAL_UNALIGNED_LOAD_HW 1
                return address & ~(size - 1)
            if self.unaligned == "silicon" and DRAM_LO <= address and address + size <= DRAM_HI:
                # what an ESP32-S3 does in internal DRAM: the bytes at the address (board S2,
                # 2026-12-03: l32i/l16ui/l16si/s32i/s16i).  Every other region (IRAM, ROM, MMIO,
                # PSRAM) is unmeasured, so it still faults (IRAM is a LoadStoreError on ESP32-class
                # Xtensa).
                return address
            raise XtFault(f"LoadStoreAlignment at pc={self.pc:#x} address={address:#x}")
        return address

    def load(self, address, size, hooked=True):
        address = self._align(address, size)
        page = address >> 12
        if hooked and page in self.hooked_pages:
            for lo, hi, callback in self.rd_hooks:
                if lo <= address <= hi:
                    value = callback(self, address, size)
                    if value is not None:
                        return value
        try:
            buf, base = self.pages[page]
        except KeyError:
            raise XtFault(f"load from unmapped {address:#x} at pc={self.pc:#x}") from None
        offset = address - base
        return int.from_bytes(buf[offset:offset + size], "little")

    def store(self, address, size, value, hooked=True):
        if IRAM_LO <= address < IRAM_HI:
            # unmeasured on silicon, and IDF's default memory protection denies IRAM writes: any
            # store there faults, so a candidate that writes IRAM can never pass silently
            raise XtFault(f"StoreProhibited (store to IRAM, unmeasured) at pc={self.pc:#x} address={address:#x}")
        address = self._align(address, size)
        page = address >> 12
        try:
            buf, base = self.pages[page]
        except KeyError:
            raise XtFault(f"store to unmapped {address:#x} at pc={self.pc:#x}") from None
        value &= (1 << (8 * size)) - 1
        if hooked and page in self.hooked_pages:
            for lo, hi, callback in self.wr_hooks:
                if lo <= address <= hi:
                    callback(self, address, size, value)
        offset = address - base
        buf[offset:offset + size] = value.to_bytes(size, "little")

    def hook_mem(self, lo, hi, read=None, write=None):
        if read:
            self.rd_hooks.append((lo, hi, read))
        if write:
            self.wr_hooks.append((lo, hi, write))
        self.hooked_pages.update(range(lo >> 12, (hi >> 12) + 1))

    def hook_code(self, address, callback, end=None):
        if end is None:
            self.code_hooks.setdefault(address, []).append(callback)
        else:
            self.range_hooks.append((address, end, callback))

    # ---- registers ----------------------------------------------------------------------
    def reg(self, n, value=None):
        index = (self.wb * 4 + n) & 63
        if value is None:
            return self.ar[index]
        self.ar[index] = value & M32

    def _frame(self, window, n, value=None):
        index = (window * 4 + n) & 63
        if value is None:
            return self.ar[index]
        self.ar[index] = value & M32

    def _spill(self, window):
        """What _WindowOverflow4/8/12 store for the live frame that starts at `window`."""
        size = next(k for k in (1, 2, 3) if self.ws >> ((window + k) & 15) & 1)
        callee_sp = self._frame(window, 4 * size + 1)
        for i in range(4):
            self.store(callee_sp - 16 + 4 * i, 4, self._frame(window, i), hooked=False)
        if size > 1:
            outer_sp = self.load(self._frame(window, 1) - 12, 4, hooked=False)
            for i in range(4, 4 * size):
                self.store(outer_sp - 16 * size + 4 * (i - 4), 4, self._frame(window, i), hooked=False)
            # _WindowOverflow8/12 use the frame's a0 as scratch (l32e a0, a1, -12) and leave the
            # outer stack pointer in it; a later spill of an overlapping call12 frame stores it.
            self._frame(window, 0, outer_sp)
        self.ws &= ~(1 << window)
        self.spills += 1

    def _fill(self, window, size, callee_sp):
        """What _WindowUnderflow4/8/12 load for the frame that starts at `window`."""
        for i in range(4):
            self._frame(window, i, self.load(callee_sp - 16 + 4 * i, 4, hooked=False))
        if size > 1:
            outer_sp = self.load(self._frame(window, 1) - 12, 4, hooked=False)
            for i in range(4, 4 * size):
                self._frame(window, i, self.load(outer_sp - 16 * size + 4 * (i - 4), 4, hooked=False))
        self.ws |= 1 << window
        self.fills += 1

    def _window_check(self, quadrants):
        if self._ps & 0x40010 != 0x40000:    # PS.WOE clear or PS.EXCM set: no window overflow exceptions
            return
        while True:
            rotated = ((self.ws | self.ws << 16) >> self.wb) & 0xFFFF
            busy = rotated & ((2 << quadrants) - 2)
            if not busy:
                return
            self._set_owb()                  # a window overflow exception: PS.OWB <- WindowBase (rfwo keeps it)
            self._spill((self.wb + (busy & -busy).bit_length() - 1) & 15)

    def _set_owb(self):
        """PS.OWB <- WindowBase, as every window overflow/underflow exception does on the chip (and the
        IDF alloca handler, which rewrites PS.OWB to the current WindowBase before its rfwu)."""
        self._ps = (self._ps & ~0xF00) | self.wb << 8

    # ---- execution ----------------------------------------------------------------------
    def _compile(self, pc):
        try:
            buf, base = self.pages[pc >> 12]
        except KeyError:
            raise XtFault(f"InstrFetchProhibited at {pc:#x}") from None
        o = pc - base
        raw = bytes(buf[o:o + 3])
        if len(raw) < 3:      # instruction runs into the next mapped region
            more = self.pages.get((pc + 3) >> 12)
            raw += bytes(more[0][:3 - len(raw)]) if more and more[1] == base + len(buf) else b""
        raw += b"\0\0"
        decoded = decode(raw[0], raw[1], raw[2], pc)
        if decoded is None:
            raise XtFault(f"unmodelled instruction {raw[:3].hex()} at {pc:#x}")
        size, name, ops = decoded
        self.seen.add(name)
        fmt = FORMAT.get(name, "r")
        regs = [op for kind, op in zip(fmt, ops) if kind == "r"]
        quad = max(regs, default=0) >> 2
        if name.startswith("call"):
            quad = max(quad, int(name.lstrip("calx")) >> 2)
        handler = getattr(self, "x_" + name.replace(".", "_"), None)
        if handler is None:
            raise XtFault(f"unmodelled instruction {name} ({raw[:size].hex()}) at {pc:#x}: it decodes, but has no execution model")
        return size, quad, handler, ops, pc + size

    def emu_start(self, begin, until, count=500000):
        for question in SILICON_QUESTIONS:      # an answer this file does not implement must not pass silently
            name = question["name"]
            if name in self.model and self.model[name] not in (question["choice"], *question["alternatives"]):
                raise ValueError(f"xt.model[{name!r}] = {self.model[name]!r} is not implemented")
        self.pc = begin
        cache, code_hooks, range_hooks = self.cache, self.code_hooks, self.range_hooks
        for _ in range(count):
            pc = self.pc
            if pc == until:
                return
            if pc in code_hooks:
                for callback in code_hooks[pc]:
                    callback(self, pc)
                if self.pc != pc:
                    continue
            for lo, hi, callback in range_hooks:
                if lo <= pc <= hi:
                    callback(self, pc)
            entry = cache.get(pc)
            if entry is None:
                entry = cache[pc] = self._compile(pc)
            size, quad, handler, ops, fall = entry
            if quad:
                self._window_check(quad)
            self.icount += 1
            target = handler(*ops)
            if target is None:
                target = fall
                # zero-overhead loop: only sequential arrival at LEND loops back
                if target == self.lend and self.lcount and not self._ps & 0x10:     # PS.EXCM disables loop-back
                    self.lcount -= 1
                    target = self.lbeg
            self.pc = target
        raise XtFault("instruction bound reached")

    # ---- instructions (names are x_<mnemonic with . -> _>) ------------------------------
    def x_entry(self, s, imm):
        if s > 3:
            raise XtFault("entry with as > a3")
        if self._ps & 0x40010 != 0x40000:
            raise XtFault(f"entry with PS.WOE clear or PS.EXCM set at {self.pc:#x}")
        inc = self.callinc
        self._window_check(inc)
        self._frame(self.wb + inc, s, self.reg(s) - imm)
        self.wb = (self.wb + inc) & 15
        self.ws |= 1 << self.wb

    def _retw(self):
        a0 = self.reg(0)
        n = a0 >> 30
        if n == 0:
            raise XtFault(f"retw with a0={a0:#x} (call0-style return address) at pc={self.pc:#x}")
        caller = (self.wb - n) & 15
        if not self.ws >> caller & 1:
            self._set_owb()                  # a window underflow exception
            try:
                self._fill(caller, n, self.reg(1))
            except XtFault as fault:
                raise XtFault(f"window underflow at retw (pc={self.pc:#x}) reloading a spilled caller: {fault}") from None
        self.ws &= ~(1 << self.wb)
        self.wb = caller
        return (self.pc & 0xC0000000) | (a0 & 0x3FFFFFFF)

    def x_retw(self):
        if self._ps & 0x40010 != 0x40000:
            raise XtFault(f"retw with PS.WOE clear or PS.EXCM set at {self.pc:#x}")
        return self._retw()

    x_retw_n = x_retw

    def x_ret(self):
        return self.reg(0)

    x_ret_n = x_ret

    def _call(self, n, target):
        self.callinc = n
        if n:
            self.reg(4 * n, n << 30 | ((self.pc + 3) & 0x3FFFFFFF))
        else:
            self.reg(0, self.pc + 3)
        return target

    def x_call0(self, target): return self._call(0, target)
    def x_call4(self, target): return self._call(1, target)
    def x_call8(self, target): return self._call(2, target)
    def x_call12(self, target): return self._call(3, target)
    def x_callx0(self, s): return self._call(0, self.reg(s))
    def x_callx4(self, s): return self._call(1, self.reg(s))
    def x_callx8(self, s): return self._call(2, self.reg(s))
    def x_callx12(self, s): return self._call(3, self.reg(s))

    def x_movsp(self, t, s):
        if not ((self.ws | self.ws << 16) >> ((self.wb - 3) & 15)) & 7:
            n = self.reg(0) >> 30     # the alloca exception: reload the caller, as the IDF handler does
            self._set_owb()
            self._fill((self.wb - n) & 15, n, self.reg(1))
        self.reg(t, self.reg(s))

    def x_rotw(self, imm): self.wb = (self.wb + imm) & 15
    def x_j(self, target): return target
    def x_jx(self, s): return self.reg(s)
    def x_nop(self): pass
    x_nop_n = x_memw = x_extw = x_isync = x_rsync = x_esync = x_dsync = x_nop

    def x_ill(self): raise XtFault(f"IllegalInstruction at {self.pc:#x}")
    x_ill_n = x_ill
    def x_break(self, *_): raise XtFault(f"break at {self.pc:#x}")
    x_break_n = x_break

    def x_l32r(self, t, address): self.reg(t, self.load(address, 4))
    def x_l32i(self, t, s, imm): self.reg(t, self.load((self.reg(s) + imm) & M32, 4))
    x_l32i_n = x_l32i
    def x_l16ui(self, t, s, imm): self.reg(t, self.load((self.reg(s) + imm) & M32, 2))
    def x_l16si(self, t, s, imm): self.reg(t, sx(self.load((self.reg(s) + imm) & M32, 2), 16))
    def x_l8ui(self, t, s, imm): self.reg(t, self.load((self.reg(s) + imm) & M32, 1))
    def x_s32i(self, t, s, imm): self.store((self.reg(s) + imm) & M32, 4, self.reg(t))
    x_s32i_n = x_s32i
    def x_s16i(self, t, s, imm): self.store((self.reg(s) + imm) & M32, 2, self.reg(t))
    def x_s8i(self, t, s, imm): self.store((self.reg(s) + imm) & M32, 1, self.reg(t))

    def x_movi(self, t, imm): self.reg(t, imm)
    x_movi_n = x_movi
    def x_mov_n(self, t, s): self.reg(t, self.reg(s))
    def x_addi(self, t, s, imm): self.reg(t, self.reg(s) + imm)
    x_addi_n = x_addmi = x_addi
    def x_add(self, r, s, t): self.reg(r, self.reg(s) + self.reg(t))
    x_add_n = x_add
    def x_addx2(self, r, s, t): self.reg(r, (self.reg(s) << 1) + self.reg(t))
    def x_addx4(self, r, s, t): self.reg(r, (self.reg(s) << 2) + self.reg(t))
    def x_addx8(self, r, s, t): self.reg(r, (self.reg(s) << 3) + self.reg(t))
    def x_sub(self, r, s, t): self.reg(r, self.reg(s) - self.reg(t))
    def x_subx2(self, r, s, t): self.reg(r, (self.reg(s) << 1) - self.reg(t))
    def x_subx4(self, r, s, t): self.reg(r, (self.reg(s) << 2) - self.reg(t))
    def x_subx8(self, r, s, t): self.reg(r, (self.reg(s) << 3) - self.reg(t))
    def x_and(self, r, s, t): self.reg(r, self.reg(s) & self.reg(t))
    def x_or(self, r, s, t): self.reg(r, self.reg(s) | self.reg(t))
    def x_xor(self, r, s, t): self.reg(r, self.reg(s) ^ self.reg(t))
    def x_neg(self, r, t): self.reg(r, -self.reg(t))
    def x_abs(self, r, t): self.reg(r, abs(s32(self.reg(t))))
    def x_extui(self, r, t, shift, bits): self.reg(r, (self.reg(t) >> shift) & ((1 << bits) - 1))
    def x_sext(self, r, s, bit): self.reg(r, sx(self.reg(s), bit + 1))
    def x_clamps(self, r, s, bit): self.reg(r, max(-(1 << bit), min((1 << bit) - 1, s32(self.reg(s)))))
    def x_min(self, r, s, t): self.reg(r, min(s32(self.reg(s)), s32(self.reg(t))))
    def x_max(self, r, s, t): self.reg(r, max(s32(self.reg(s)), s32(self.reg(t))))
    def x_minu(self, r, s, t): self.reg(r, min(self.reg(s), self.reg(t)))
    def x_maxu(self, r, s, t): self.reg(r, max(self.reg(s), self.reg(t)))
    def x_salt(self, r, s, t): self.reg(r, int(s32(self.reg(s)) < s32(self.reg(t))))
    def x_saltu(self, r, s, t): self.reg(r, int(self.reg(s) < self.reg(t)))

    def x_moveqz(self, r, s, t):
        if self.reg(t) == 0: self.reg(r, self.reg(s))
    def x_movnez(self, r, s, t):
        if self.reg(t) != 0: self.reg(r, self.reg(s))
    def x_movltz(self, r, s, t):
        if self.reg(t) & 0x80000000: self.reg(r, self.reg(s))
    def x_movgez(self, r, s, t):
        if not self.reg(t) & 0x80000000: self.reg(r, self.reg(s))

    def x_slli(self, r, s, sa): self.reg(r, self.reg(s) << sa)
    def x_srli(self, r, t, sa): self.reg(r, self.reg(t) >> sa)
    def x_srai(self, r, t, sa): self.reg(r, s32(self.reg(t)) >> sa)
    def x_ssl(self, s): self.sar = 32 - (self.reg(s) & 31)
    def x_ssr(self, s): self.sar = self.reg(s) & 31
    def x_ssai(self, imm): self.sar = imm
    def x_ssa8l(self, s): self.sar = (self.reg(s) & 3) * 8
    def x_ssa8b(self, s): self.sar = 32 - (self.reg(s) & 3) * 8
    def x_sll(self, r, s): self.reg(r, self.reg(s) << (32 - self.sar))
    def x_srl(self, r, t): self.reg(r, self.reg(t) >> self.sar)
    def x_sra(self, r, t): self.reg(r, s32(self.reg(t)) >> self.sar)
    def x_src(self, r, s, t): self.reg(r, (self.reg(s) << 32 | self.reg(t)) >> self.sar)
    def x_nsau(self, t, s): self.reg(t, 32 - self.reg(s).bit_length())
    def x_nsa(self, t, s):
        v = s32(self.reg(s))
        self.reg(t, 31 if v in (0, -1) else 31 - (v if v > 0 else ~v).bit_length())

    def x_mull(self, r, s, t): self.reg(r, self.reg(s) * self.reg(t))
    def x_muluh(self, r, s, t): self.reg(r, (self.reg(s) * self.reg(t)) >> 32)
    def x_mulsh(self, r, s, t): self.reg(r, (s32(self.reg(s)) * s32(self.reg(t))) >> 32)
    def x_mul16u(self, r, s, t): self.reg(r, (self.reg(s) & 0xFFFF) * (self.reg(t) & 0xFFFF))
    def x_mul16s(self, r, s, t): self.reg(r, sx(self.reg(s), 16) * sx(self.reg(t), 16))

    def _div(self, r, s, t, signed, rem):
        a, b = self.reg(s), self.reg(t)
        if b == 0:
            raise XtFault(f"IntegerDivideByZero at {self.pc:#x}")
        if signed:
            a, b = s32(a), s32(b)
            q = abs(a) // abs(b) * (1 if (a < 0) == (b < 0) else -1)
        else:
            q = a // b
        self.reg(r, a - q * b if rem else q)

    def x_quou(self, r, s, t): self._div(r, s, t, False, False)
    def x_quos(self, r, s, t): self._div(r, s, t, True, False)
    def x_remu(self, r, s, t): self._div(r, s, t, False, True)
    def x_rems(self, r, s, t): self._div(r, s, t, True, True)

    def x_beqz(self, s, target): return target if self.reg(s) == 0 else None
    def x_bnez(self, s, target): return target if self.reg(s) != 0 else None
    x_beqz_n, x_bnez_n = x_beqz, x_bnez
    def x_bltz(self, s, target): return target if self.reg(s) & 0x80000000 else None
    def x_bgez(self, s, target): return None if self.reg(s) & 0x80000000 else target
    def x_beqi(self, s, imm, target): return target if self.reg(s) == imm & M32 else None
    def x_bnei(self, s, imm, target): return target if self.reg(s) != imm & M32 else None
    def x_blti(self, s, imm, target): return target if s32(self.reg(s)) < imm else None
    def x_bgei(self, s, imm, target): return target if s32(self.reg(s)) >= imm else None
    def x_bltui(self, s, imm, target): return target if self.reg(s) < imm else None
    def x_bgeui(self, s, imm, target): return target if self.reg(s) >= imm else None
    def x_beq(self, s, t, target): return target if self.reg(s) == self.reg(t) else None
    def x_bne(self, s, t, target): return target if self.reg(s) != self.reg(t) else None
    def x_blt(self, s, t, target): return target if s32(self.reg(s)) < s32(self.reg(t)) else None
    def x_bge(self, s, t, target): return target if s32(self.reg(s)) >= s32(self.reg(t)) else None
    def x_bltu(self, s, t, target): return target if self.reg(s) < self.reg(t) else None
    def x_bgeu(self, s, t, target): return target if self.reg(s) >= self.reg(t) else None
    def x_bany(self, s, t, target): return target if self.reg(s) & self.reg(t) else None
    def x_bnone(self, s, t, target): return None if self.reg(s) & self.reg(t) else target
    def x_ball(self, s, t, target): return None if ~self.reg(s) & self.reg(t) & M32 else target
    def x_bnall(self, s, t, target): return target if ~self.reg(s) & self.reg(t) & M32 else None
    def x_bbc(self, s, t, target): return None if self.reg(s) >> (self.reg(t) & 31) & 1 else target
    def x_bbs(self, s, t, target): return target if self.reg(s) >> (self.reg(t) & 31) & 1 else None
    def x_bbci(self, s, bit, target): return None if self.reg(s) >> bit & 1 else target
    def x_bbsi(self, s, bit, target): return target if self.reg(s) >> bit & 1 else None

    def _loop(self, s, end):
        self.lcount = (self.reg(s) - 1) & M32
        self.lbeg, self.lend = self.pc + 3, end

    def x_loop(self, s, end): self._loop(s, end)
    def x_loopnez(self, s, end):
        self._loop(s, end)
        return end if self.reg(s) == 0 else None
    def x_loopgtz(self, s, end):
        self._loop(s, end)
        return end if s32(self.reg(s)) <= 0 else None

    def _sr(name, mask=M32):
        def rsr(self, t): self.reg(t, getattr(self, name))
        def wsr(self, t): setattr(self, name, self.reg(t) & mask)
        def xsr(self, t):                  # AR[t] is written before the register changes: xsr.windowbase
            old, new = getattr(self, name), self.reg(t)     # puts the old base in the old window's AR[t]
            self.reg(t, old)
            setattr(self, name, new & mask)
        return rsr, wsr, xsr
    x_rsr_sar, x_wsr_sar, x_xsr_sar = _sr("sar", 0x3F)
    x_rsr_lbeg, x_wsr_lbeg, x_xsr_lbeg = _sr("lbeg")
    x_rsr_lend, x_wsr_lend, x_xsr_lend = _sr("lend")
    x_rsr_lcount, x_wsr_lcount, x_xsr_lcount = _sr("lcount")
    x_rsr_br, x_wsr_br, x_xsr_br = _sr("br", 0xFFFF)
    x_rsr_scompare1, x_wsr_scompare1, x_xsr_scompare1 = _sr("scompare1")
    x_rsr_windowbase, x_wsr_windowbase, x_xsr_windowbase = _sr("wb", 15)
    x_rsr_windowstart, x_wsr_windowstart, x_xsr_windowstart = _sr("ws", 0xFFFF)
    x_rsr_ps, x_wsr_ps, x_xsr_ps = _sr("ps")
    x_rur_threadptr, x_wur_threadptr, _ = _sr("threadptr")
    x_rur_fcr, x_wur_fcr, _ = _sr("fcr")
    x_rur_fsr, x_wur_fsr, _ = _sr("fsr")
    del _sr

    # ---- special registers with structure ---------------------------------------------------
    @property
    def ps(self):
        return self._ps | self.callinc << 16

    @ps.setter
    def ps(self, value):                   # INTLEVEL 3:0, EXCM 4, UM 5, OWB 11:8, CALLINC 17:16, WOE 18
        self._ps = value & 0x40F3F
        self.callinc = value >> 16 & 3

    @property
    def ccount(self):                      # what the next instruction would read (see the model notes)
        return (self._ccount + self.icount) & M32

    @ccount.setter
    def ccount(self, value):
        self._ccount = value - self.icount

    def x_rsr_ccount(self, t): self.reg(t, self.ccount - 1)      # icount already counts this instruction
    def x_wsr_ccount(self, t): self.ccount = self.reg(t) + 1
    def x_xsr_ccount(self, t):
        old = self.ccount - 1
        self.ccount = self.reg(t) + 1
        self.reg(t, old)

    @property
    def fcr(self):
        return self._fcr

    @fcr.setter
    def fcr(self, value):
        self._fcr = value & {"all": M32, "qemu-5.0.1": 0xFFFFF07F, "qemu-9.2.2": 0x7F}[self.model["fcr_fsr_fields"]]

    @property
    def fsr(self):
        return self._fsr

    @fsr.setter
    def fsr(self, value):
        self._fsr = value & {"all": M32, "qemu-5.0.1": 0xFFFFFF80, "qemu-9.2.2": 0xF80}[self.model["fcr_fsr_fields"]]

    def use(self, answers):
        """Adopt answers to SILICON_QUESTIONS: QEMU_5_0_1, say, or {"tininess": "before"}."""
        for name, answer in answers.items():
            if name == "unaligned":
                self.unaligned = answer
            else:
                self.model[name] = answer

    def x_rsil(self, t, level):
        self.reg(t, self.ps)
        self._ps = self._ps & ~15 | level

    # ---- boolean registers ------------------------------------------------------------------
    def _bset(self, n, value):
        self.br = self.br | 1 << n if value else self.br & ~(1 << n)

    def x_bt(self, s, target): return target if self.br >> s & 1 else None
    def x_bf(self, s, target): return None if self.br >> s & 1 else target
    def x_andb(self, r, s, t): self._bset(r, self.br >> s & self.br >> t & 1)
    def x_andbc(self, r, s, t): self._bset(r, self.br >> s & ~(self.br >> t) & 1)
    def x_orb(self, r, s, t): self._bset(r, (self.br >> s | self.br >> t) & 1)
    def x_orbc(self, r, s, t): self._bset(r, (self.br >> s | ~(self.br >> t)) & 1)
    def x_xorb(self, r, s, t): self._bset(r, (self.br >> s ^ self.br >> t) & 1)
    def x_any4(self, t, s): self._bset(t, self.br >> s & 15)
    def x_all4(self, t, s): self._bset(t, self.br >> s & 15 == 15)
    def x_any8(self, t, s): self._bset(t, self.br >> s & 255)
    def x_all8(self, t, s): self._bset(t, self.br >> s & 255 == 255)

    def x_movt(self, r, s, t):
        if self.br >> t & 1: self.reg(r, self.reg(s))
    def x_movf(self, r, s, t):
        if not self.br >> t & 1: self.reg(r, self.reg(s))

    # ---- FP coprocessor: registers, moves, loads and stores --------------------------------------
    def freg(self, n, value=None):
        """FP register n as a binary32 bit pattern (like reg() for the address registers)."""
        if value is None:
            return self._f(n)
        self.fr[n] = value & M32

    def _f(self, n):
        value = self.fr[n]
        if type(value) is not int:
            raise XtFault(f"f{n} holds the result of {value[0]}, a divide/square-root helper whose value is not "
                          f"modelled outside the libgcc sequences; read at pc={self.pc:#x}")
        return value

    def _raise(self, flags):
        if flags and self.model["fsr_flags"] == "accumulate":
            self._fsr |= flags << 7

    def x_lsi(self, t, s, imm): self.fr[t] = self.load((self.reg(s) + imm) & M32, 4)
    def x_ssi(self, t, s, imm): self.store((self.reg(s) + imm) & M32, 4, self._f(t))
    def x_lsx(self, r, s, t): self.fr[r] = self.load((self.reg(s) + self.reg(t)) & M32, 4)
    def x_ssx(self, r, s, t): self.store((self.reg(s) + self.reg(t)) & M32, 4, self._f(r))

    def x_lsip(self, t, s, imm):           # post-increment: access at AR[s], then advance it
        self.fr[t] = self.load(self.reg(s), 4)
        self.reg(s, self.reg(s) + imm)
    def x_ssip(self, t, s, imm):
        self.store(self.reg(s), 4, self._f(t))
        self.reg(s, self.reg(s) + imm)
    def x_lsxp(self, r, s, t):
        self.fr[r] = self.load(self.reg(s), 4)
        self.reg(s, self.reg(s) + self.reg(t))
    def x_ssxp(self, r, s, t):
        self.store(self.reg(s), 4, self._f(r))
        self.reg(s, self.reg(s) + self.reg(t))

    def x_wfr(self, r, s): self.fr[r] = self.reg(s)
    def x_rfr(self, r, s): self.reg(r, self._f(s))
    def x_mov_s(self, r, s): self.fr[r] = self.fr[s]
    def x_abs_s(self, r, s): self.fr[r] = self._f(s) & 0x7FFFFFFF
    def x_neg_s(self, r, s):
        value = self.fr[s]
        self.fr[r] = value ^ F32_SIGN if type(value) is int else _Helper(("neg.s", value))

    def x_moveqz_s(self, r, s, t):
        if self.reg(t) == 0: self.fr[r] = self.fr[s]
    def x_movnez_s(self, r, s, t):
        if self.reg(t) != 0: self.fr[r] = self.fr[s]
    def x_movltz_s(self, r, s, t):
        if self.reg(t) & 0x80000000: self.fr[r] = self.fr[s]
    def x_movgez_s(self, r, s, t):
        if not self.reg(t) & 0x80000000: self.fr[r] = self.fr[s]
    def x_movt_s(self, r, s, t):
        if self.br >> t & 1: self.fr[r] = self.fr[s]
    def x_movf_s(self, r, s, t):
        if not self.br >> t & 1: self.fr[r] = self.fr[s]

    # ---- FP arithmetic ----------------------------------------------------------------------
    def _nan(self, *operands):
        """The result when an operand is NaN; operands in the order (FR[s], FR[t][, FR[r]])."""
        model = self.model
        flags = FP_V if model["nan_signaling"] and any(f32_is_snan(x) for x in operands) else 0
        if model["nan_propagation"] == "default":
            return F32_DNAN, flags
        order = operands if model["nan_propagation"] == "first" else operands[::-1]
        chosen = next(x for x in order if f32_is_nan(x))
        return (chosen | F32_QUIET if model["nan_signaling"] else chosen), flags

    def _fp2(self, op, a, b):
        if f32_is_nan(a) or f32_is_nan(b):
            return self._nan(a, b)
        return op(a, b, self._fcr & 3, self.model["tininess"] == "before")

    def _fp_set(self, r, result):
        self.fr[r] = result[0]
        self._raise(result[1])

    def x_add_s(self, r, s, t): self._fp_set(r, self._fp2(f32_add, self._f(s), self._f(t)))
    def x_sub_s(self, r, s, t): self._fp_set(r, self._fp2(f32_sub, self._f(s), self._f(t)))
    def x_mul_s(self, r, s, t): self._fp_set(r, self._fp2(f32_mul, self._f(s), self._f(t)))

    def _madd(self, r, s, t, negate):
        """FR[r] <- FR[r] + FR[s] * FR[t], or FR[r] - FR[s] * FR[t]."""
        a, b, c = self._f(s), self._f(t), self._f(r)
        rm, tiny_before = self._fcr & 3, self.model["tininess"] == "before"
        if f32_is_nan(a) or f32_is_nan(b) or f32_is_nan(c):
            bits, flags = self._nan(a, b, c)
            a_mag, b_mag = a & 0x7FFFFFFF, b & 0x7FFFFFFF
            if (a_mag == F32_INF and not b_mag) or (b_mag == F32_INF and not a_mag):
                flags |= FP_V              # inf * 0 + NaN: the NaN, and invalid (as QEMU 9.2.2 does for Xtensa)
        elif self.model["madd_rounding"] == "fused":
            bits, flags = f32_fma(a ^ negate, b, c, rm, tiny_before)
        else:
            product, flags = f32_mul(a ^ negate, b, rm, tiny_before)
            bits, more = (product, 0) if f32_is_nan(product) else f32_add(product, c, rm, tiny_before)
            flags |= more
        self._fp_set(r, (bits, flags))

    def x_madd_s(self, r, s, t): self._madd(r, s, t, 0)
    def x_msub_s(self, r, s, t): self._madd(r, s, t, F32_SIGN)

    def x_float_s(self, r, s, scale): self._fp_set(r, f32_from_int(s32(self.reg(s)), scale, self._fcr & 3))
    def x_ufloat_s(self, r, s, scale): self._fp_set(r, f32_from_int(self.reg(s), scale, self._fcr & 3))

    def _to_int(self, r, s, scale, rm, unsigned=False):
        """AR[r] <- FR[s] * 2**scale as an integer.  Saturation: SILICON_QUESTIONS 'ftoi_saturation'."""
        x = self._f(s)
        top = 0xFFFFFFFF if unsigned else 0x7FFFFFFF
        if f32_is_nan(x):
            value, flags = top, FP_V
        elif x & 0x7FFFFFFF == F32_INF:
            value, flags = (0x80000000 if x >> 31 else top), FP_V
        else:
            value, inexact = f32_to_int(x, scale, rm)
            flags = FP_I if inexact else 0
            if value > top:
                value, flags = top, FP_V
            elif value < -0x80000000:
                value, flags = 0x80000000, FP_V
            elif unsigned and value < 0:   # a negative operand converts as a signed integer, and is invalid
                flags = FP_V
        self.reg(r, value)
        self._raise(flags)

    def x_trunc_s(self, r, s, scale): self._to_int(r, s, scale, RM_ZERO)
    def x_utrunc_s(self, r, s, scale): self._to_int(r, s, scale, RM_ZERO, True)
    def x_round_s(self, r, s, scale): self._to_int(r, s, scale, RM_NEAREST)
    def x_floor_s(self, r, s, scale): self._to_int(r, s, scale, RM_DOWN)
    def x_ceil_s(self, r, s, scale): self._to_int(r, s, scale, RM_UP)

    def _compare(self, r, s, t, unordered, less, equal, signaling=False):
        a, b = self._f(s), self._f(t)
        if f32_is_nan(a) or f32_is_nan(b):
            if self.model["nan_signaling"] and (signaling or f32_is_snan(a) or f32_is_snan(b)):
                self._raise(FP_V)
            self._bset(r, unordered)
        else:
            a, b = f32_order(a), f32_order(b)
            self._bset(r, (less and a < b) or (equal and a == b))

    def x_un_s(self, r, s, t): self._compare(r, s, t, True, False, False)
    def x_oeq_s(self, r, s, t): self._compare(r, s, t, False, False, True)
    def x_ueq_s(self, r, s, t): self._compare(r, s, t, True, False, True)
    def x_olt_s(self, r, s, t): self._compare(r, s, t, False, True, False, True)
    def x_ult_s(self, r, s, t): self._compare(r, s, t, True, True, False)
    def x_ole_s(self, r, s, t): self._compare(r, s, t, False, True, True, True)
    def x_ule_s(self, r, s, t): self._compare(r, s, t, True, True, True)

    # ---- divide / square-root helpers: symbolic (SILICON_QUESTIONS 'divsqrt_sequence') --------------
    def x_const_s(self, r, imm):
        if imm > 3:
            raise XtFault(f"const.s with reserved immediate {imm} at {self.pc:#x}")
        self.fr[r] = CONST_S[imm]

    def _helper1(name):
        def op(self, r, s): self.fr[r] = _Helper((name, self.fr[s]))
        return op
    x_div0_s, x_sqrt0_s, x_nexp01_s = _helper1("div0.s"), _helper1("sqrt0.s"), _helper1("nexp01.s")
    del _helper1

    def x_addexp_s(self, r, s): self.fr[r] = _Helper(("addexp.s", self.fr[r], self.fr[s]))
    def x_addexpm_s(self, r, s): self.fr[r] = _Helper(("addexpm.s", self.fr[r], self.fr[s]))
    def x_maddn_s(self, r, s, t): self.fr[r] = _Helper(("maddn.s", self.fr[r], self.fr[s], self.fr[t]))

    def x_mkdadj_s(self, r, s):            # FR[r] is the divisor, FR[s] the dividend
        divisor, dividend = self._f(r), self._f(s)
        self._raise(self._fp2(f32_div, dividend, divisor)[1] & (FP_V | FP_Z))
        self.fr[r] = _Helper(("mkdadj.s", divisor, dividend))

    def x_mksadj_s(self, r, s):
        operand = self._f(s)
        self._raise(self._sqrt(operand)[1] & FP_V)
        self.fr[r] = _Helper(("mksadj.s", operand))

    def _sqrt(self, x):
        return self._nan(x) if f32_is_nan(x) else f32_sqrt(x, self._fcr & 3)

    def x_divn_s(self, r, s, t):
        value = _Helper(("divn.s", self.fr[r], self.fr[s], self.fr[t]))
        binding = {}
        quiet = (lambda x: x | F32_QUIET) if self.model["nan_signaling"] else (lambda x: x)
        silicon = self.model["divsqrt_nan"] == "silicon"
        if _helper_match(_DIV_TEMPLATE, value, binding, set()):
            n, d = binding["N"], binding["D"]
            bits, flags = self._fp2(f32_div, n, d)
            if silicon and f32_is_nan(n):
                bits = quiet(n)
            elif silicon and f32_is_nan(d):
                bits = quiet(d) ^ 0x80000000
        elif _helper_match(_SQRT_TEMPLATE, value, binding := {}, set()):
            x = binding["X"]
            bits, flags = self._sqrt(x)
            if silicon and f32_is_nan(x):
                bits = quiet(x) ^ 0x80000000
        else:
            raise XtFault(f"divn.s at {self.pc:#x}: its operands were not built by the libgcc __divsf3 or "
                          f"__ieee754_sqrtf helper sequence, the only uses of the divide/square-root helpers modelled")
        self._fp_set(r, (bits, flags & (FP_O | FP_U | FP_I)))
