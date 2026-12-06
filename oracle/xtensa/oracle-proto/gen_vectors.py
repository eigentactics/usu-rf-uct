#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Generate the per-instruction conformance vectors: vectors/xv.S plus vectors/xv.json.

One function, `void xv_run(const uint32_t *in, uint32_t *out, uint32_t *scratch)`, runs every
vector in sequence.  A vector loads its operands from `in`, executes the instruction under test
once, and stores one result word to `out`.  The same object links into the xtemu and Unicorn
images (run_vectors.py) and into the phase 2 silicon firmware, so all three run identical bytes.

The whole function is assembled with `.begin no-transform`, so the assembler cannot widen,
narrow or relax an instruction: each vector executes exactly the encoding it names.

xv.json records, per vector, the mnemonic, the assembly, its input words and the value this
file's own reference model expects.  The reference model is written here from the ISA
description, deliberately without importing xtemu, so that xtemu is checked against a second
reading of the manual as well as against Unicorn and silicon.

Instructions that cannot be a single non-faulting vector (ill, break, division by zero,
unaligned access) are listed in FAULTS for the emulators.  On silicon they need an exception
handler, so they run there as a separate step.
"""
import json, random
from pathlib import Path

M = 0xFFFFFFFF
HERE = Path(__file__).resolve().parent
EDGE = [0, 1, 2, 3, 7, 0x1F, 0x20, 0x7F, 0x80, 0xFF, 0x7FFF, 0x8000, 0xFFFF, 0x10000, 0x12345678,
        0x7FFFFFFF, 0x80000000, 0x80000001, 0xDEADBEEF, 0xFFFFFFFE, 0xFFFFFFFF]
B4CONST = (-1, 1, 2, 3, 4, 5, 6, 7, 8, 10, 12, 16, 32, 64, 128, 256)
B4CONSTU = (32768, 65536, 2, 3, 4, 5, 6, 7, 8, 10, 12, 16, 32, 64, 128, 256)


def s32(v):
    v &= M
    return v - (1 << 32) if v >> 31 else v


def sx(v, bits):
    v &= (1 << bits) - 1
    return v - (1 << bits) if v >> (bits - 1) else v


def tdiv(a, b):                       # C-style truncating division
    q = abs(a) // abs(b)
    return q if (a < 0) == (b < 0) else -q


class Gen:
    def __init__(self, seed=0x5EED):
        self.rng = random.Random(seed)
        self.inputs = []              # words
        self.vectors = []             # dicts
        self.asm = []
        self.labels = 0

    def values(self, extra=12):
        return EDGE + [self.rng.getrandbits(32) for _ in range(extra)]

    def pairs(self, extra=24):
        edge = [0, 1, 0x7FFFFFFF, 0x80000000, 0xFFFFFFFF, 0x8000, 0xFFFF, 0x12345678, 0xFFFFFFFE, 31, 32]
        out = [(a, b) for a in edge for b in edge]
        out += [(self.rng.getrandbits(32), self.rng.getrandbits(32)) for _ in range(extra)]
        return out

    def label(self):
        self.labels += 1
        return f".Lv{self.labels}"

    def vector(self, mnemonic, text, words, expect, body):
        """body: assembly lines using a6, a7, a8 = in[0..2] (loaded first), result in a5."""
        index = len(self.vectors)
        base = len(self.inputs) * 4
        self.inputs += [w & M for w in words]
        self.vectors.append(dict(index=index, mnemonic=mnemonic, text=text, inputs=[w & M for w in words],
                                 expect=expect & M if expect is not None else None))
        lines = [f"    # {index}: {text}"]
        for i in range(len(words)):
            lines.append(f"    l32i a{6 + i}, a2, {4 * i}")
        lines += ["    " + line for line in body]
        lines += ["    s32i a5, a3, 0", f"    addi a2, a2, {4 * len(words)}" if words else "", "    addi a3, a3, 4"]
        self.asm += [line for line in lines if line]

    # ---- families ------------------------------------------------------------------------
    def rrr(self, name, fn, pairs=None, preset=0x0BADC0DE):
        for a, b in pairs or self.pairs():
            want = fn(a & M, b & M)
            if want is None:
                continue
            self.vector(name, f"{name} a5, a6, a7  a6={a:#x} a7={b:#x}", [a, b, preset], want,
                        ["mov a5, a8", f"{name} a5, a6, a7"])

    def condmove(self, name, test):
        for c in [0, 1, 0x7FFFFFFF, 0x80000000, 0xFFFFFFFF, 0x12345678]:
            want = 0x5050A0A0 if test(c) else 0x0BADC0DE
            self.vector(name, f"{name} a5, a6, a7  a7={c:#x}", [0x5050A0A0, c, 0x0BADC0DE], want,
                        ["mov a5, a8", f"{name} a5, a6, a7"])

    def branch(self, name, operands, values, taken):
        """operands: 'r' (a6), 'rr' (a6, a7), ('ri', imms), ('rb', bits)."""
        kind = operands if isinstance(operands, str) else operands[0]
        if kind == "r":
            cases = [((v,), f"{name} a6") for v in values]
        elif kind == "rr":
            cases = [((a, b), f"{name} a6, a7") for a, b in values]
        elif kind == "ri":
            cases = [((v,), f"{name} a6, {imm}", imm) for imm in operands[1] for v in values(imm)]
        else:
            cases = [((v,), f"{name} a6, {bit}", bit) for bit in operands[1] for v in values(bit)]
        for case in cases:
            words, head = case[0], case[1]
            imm = case[2] if len(case) > 2 else None
            target = self.label()
            want = int(taken(*words, imm) if imm is not None else taken(*words))
            self.vector(name, f"{head}  in={[hex(w & M) for w in words]}", list(words), want,
                        ["movi a5, 1", f"{head}, {target}", "movi a5, 0", f"{target}:"])


def build():
    g = Gen()
    # ---- arithmetic and logic: three registers ---------------------------------------------
    for name, fn in {
        "add": lambda a, b: a + b, "add.n": lambda a, b: a + b, "sub": lambda a, b: a - b,
        "addx2": lambda a, b: 2 * a + b, "addx4": lambda a, b: 4 * a + b, "addx8": lambda a, b: 8 * a + b,
        "subx2": lambda a, b: 2 * a - b, "subx4": lambda a, b: 4 * a - b, "subx8": lambda a, b: 8 * a - b,
        "and": lambda a, b: a & b, "or": lambda a, b: a | b, "xor": lambda a, b: a ^ b,
        "mull": lambda a, b: a * b, "muluh": lambda a, b: (a * b) >> 32, "mulsh": lambda a, b: (s32(a) * s32(b)) >> 32,
        "mul16u": lambda a, b: (a & 0xFFFF) * (b & 0xFFFF), "mul16s": lambda a, b: sx(a, 16) * sx(b, 16),
        "min": lambda a, b: min(s32(a), s32(b)), "max": lambda a, b: max(s32(a), s32(b)),
        "minu": min, "maxu": max, "salt": lambda a, b: int(s32(a) < s32(b)), "saltu": lambda a, b: int(a < b),
        "quou": lambda a, b: a // b if b else None, "remu": lambda a, b: a % b if b else None,
        "quos": lambda a, b: tdiv(s32(a), s32(b)) if b else None,
        "rems": lambda a, b: s32(a) - tdiv(s32(a), s32(b)) * s32(b) if b else None,
    }.items():
        g.rrr(name, fn)
    # aliasing: destination equal to a source
    for a, b in g.pairs(8)[::7]:
        g.vector("add", f"add a6, a6, a7  a6={a:#x} a7={b:#x}", [a, b], a + b, ["add a6, a6, a7", "mov a5, a6"])
        g.vector("sub", f"sub a7, a6, a7  a6={a:#x} a7={b:#x}", [a, b], a - b, ["sub a7, a6, a7", "mov a5, a7"])
    for name, test in {"moveqz": lambda c: c == 0, "movnez": lambda c: c != 0,
                       "movltz": lambda c: c >> 31, "movgez": lambda c: not c >> 31}.items():
        g.condmove(name, test)
    # ---- two registers ------------------------------------------------------------------------
    for v in g.values():
        g.vector("neg", f"neg a5, a6  a6={v:#x}", [v], -v, ["neg a5, a6"])
        g.vector("abs", f"abs a5, a6  a6={v:#x}", [v], abs(s32(v)), ["abs a5, a6"])
        g.vector("nsau", f"nsau a5, a6  a6={v:#x}", [v], 32 - v.bit_length(), ["nsau a5, a6"])
        n = s32(v)
        g.vector("nsa", f"nsa a5, a6  a6={v:#x}", [v], 31 if n in (0, -1) else 31 - (n if n > 0 else ~n).bit_length(), ["nsa a5, a6"])
        g.vector("mov.n", f"mov.n a5, a6  a6={v:#x}", [v], v, ["mov.n a5, a6"])
    # ---- immediates ---------------------------------------------------------------------------
    vals = [0, 1, 0x7FFFFFFF, 0x80000000, 0xFFFFFFFF, 0x12345678, 0x8000, 0xDEADBEEF]
    for v in vals:
        for imm in (-128, -1, 0, 1, 64, 127):
            g.vector("addi", f"addi a5, a6, {imm}  a6={v:#x}", [v], v + imm, [f"addi a5, a6, {imm}"])
        for imm in (-32768, -256, 256, 0x7F00):
            g.vector("addmi", f"addmi a5, a6, {imm}  a6={v:#x}", [v], v + imm, [f"addmi a5, a6, {imm}"])
        for imm in (-1, 1, 7, 15):
            g.vector("addi.n", f"addi.n a5, a6, {imm}  a6={v:#x}", [v], v + imm, [f"addi.n a5, a6, {imm}"])
        for sa in (1, 4, 16, 31):
            g.vector("slli", f"slli a5, a6, {sa}  a6={v:#x}", [v], v << sa, [f"slli a5, a6, {sa}"])
        for sa in (0, 1, 15, 16, 31):
            g.vector("srai", f"srai a5, a6, {sa}  a6={v:#x}", [v], s32(v) >> sa, [f"srai a5, a6, {sa}"])
        for sa in (0, 1, 8, 15):
            g.vector("srli", f"srli a5, a6, {sa}  a6={v:#x}", [v], v >> sa, [f"srli a5, a6, {sa}"])
        for shift, bits in ((0, 1), (0, 16), (3, 5), (12, 7), (16, 16), (31, 1), (24, 8), (28, 4)):
            g.vector("extui", f"extui a5, a6, {shift}, {bits}  a6={v:#x}", [v], (v >> shift) & ((1 << bits) - 1),
                     [f"extui a5, a6, {shift}, {bits}"])
        for bit in (7, 8, 15, 16, 22):
            g.vector("sext", f"sext a5, a6, {bit}  a6={v:#x}", [v], sx(v, bit + 1), [f"sext a5, a6, {bit}"])
            g.vector("clamps", f"clamps a5, a6, {bit}  a6={v:#x}", [v], max(-(1 << bit), min((1 << bit) - 1, s32(v))),
                     [f"clamps a5, a6, {bit}"])
    for imm in (-2048, -1, 0, 1, 2047, 1000):
        g.vector("movi", f"movi a5, {imm}", [], imm, [f"movi a5, {imm}"])
    for imm in (-32, -1, 0, 1, 95):
        g.vector("movi.n", f"movi.n a5, {imm}", [], imm, [f"movi.n a5, {imm}"])
    # ---- shift-amount register ----------------------------------------------------------------
    for v in (0x80000001, 0xDEADBEEF, 0x12345678, 0xFFFFFFFF):
        for amount in (0, 1, 5, 16, 31, 32, 33, 0xFFFFFFFF):
            sar_r, sar_l = amount & 31, 32 - (amount & 31)
            g.vector("ssr", f"ssr {amount:#x}; srl  a7={v:#x}", [amount, v], v >> sar_r, ["ssr a6", "srl a5, a7"])
            g.vector("sra", f"ssr {amount:#x}; sra  a7={v:#x}", [amount, v], s32(v) >> sar_r, ["ssr a6", "sra a5, a7"])
            # sll shifts by 32 - SAR; ssl sets SAR = 32 - amount, so sll shifts left by amount & 31 (and SAR 32 -> 0)
            g.vector("ssl", f"ssl {amount:#x}; sll  a7={v:#x}", [amount, v], (v << (32 - sar_l)) if sar_l < 32 else v,
                     ["ssl a6", "sll a5, a7"])
            g.vector("ssl", f"ssl {amount:#x}; rsr.sar", [amount], sar_l, ["ssl a6", "rsr.sar a5"])
            g.vector("ssa8l", f"ssa8l {amount:#x}; rsr.sar", [amount], (amount & 3) * 8, ["ssa8l a6", "rsr.sar a5"])
            g.vector("ssa8b", f"ssa8b {amount:#x}; rsr.sar", [amount], 32 - (amount & 3) * 8, ["ssa8b a6", "rsr.sar a5"])
            for lo in (0x0F0F0F0F, 0):
                g.vector("src", f"ssr {amount:#x}; src a5, a7, a8  a7={v:#x} a8={lo:#x}", [amount, v, lo],
                         ((v << 32 | lo) >> sar_r) & M, ["ssr a6", "src a5, a7, a8"])
        for sa in (0, 1, 16, 31):
            g.vector("ssai", f"ssai {sa}; srl  a6={v:#x}", [v], v >> sa, [f"ssai {sa}", "srl a5, a6"])
    # ---- loads and stores (in-table bytes; scratch at a4) -----------------------------------
    for v in (0x80FF7F01, 0x12345678, 0xFFFF8000, 0x00007FFF):
        for k in range(4):
            g.vector("l8ui", f"l8ui a5, a2, {k}  word={v:#x}", [v], (v >> 8 * k) & 0xFF, [f"l8ui a5, a2, {k}"])
        for k in (0, 2):
            g.vector("l16ui", f"l16ui a5, a2, {k}  word={v:#x}", [v], (v >> 8 * k) & 0xFFFF, [f"l16ui a5, a2, {k}"])
            g.vector("l16si", f"l16si a5, a2, {k}  word={v:#x}", [v], sx(v >> 8 * k, 16), [f"l16si a5, a2, {k}"])
        g.vector("l32i", f"l32i a5, a2, 4  word={v:#x}", [0, v], v, ["l32i a5, a2, 4"])
        g.vector("l32i.n", f"l32i.n a5, a2, 4  word={v:#x}", [0, v], v, ["l32i.n a5, a2, 4"])
        for k in range(4):
            want = (0xA5A5A5A5 & ~(0xFF << 8 * k)) | (v & 0xFF) << 8 * k
            g.vector("s8i", f"s8i {v:#x} at +{k}", [v, 0xA5A5A5A5], want,
                     ["s32i a7, a4, 0", f"s8i a6, a4, {k}", "memw", "l32i a5, a4, 0"])
        for k in (0, 2):
            want = (0xA5A5A5A5 & ~(0xFFFF << 8 * k)) | (v & 0xFFFF) << 8 * k
            g.vector("s16i", f"s16i {v:#x} at +{k}", [v, 0xA5A5A5A5], want,
                     ["s32i a7, a4, 0", f"s16i a6, a4, {k}", "l32i a5, a4, 0"])
        g.vector("s32i", f"s32i {v:#x} at +8", [v], v, ["s32i a6, a4, 8", "l32i a5, a4, 8"])
        g.vector("s32i.n", f"s32i.n {v:#x} at +12", [v], v, ["s32i.n a6, a4, 12", "l32i a5, a4, 12"])
    for i, v in enumerate((0x13579BDF, 0x80000000, 0xFFFFFFFF)):
        g.vector("l32r", f"l32r a5, .Llit{i}", [], v, [f"l32r a5, .Llit{i}"])
    # ---- branches -------------------------------------------------------------------------------
    one = [0, 1, 0x7FFFFFFF, 0x80000000, 0xFFFFFFFF, 0x12345678]
    g.branch("beqz", "r", one, lambda a: a == 0)
    g.branch("bnez", "r", one, lambda a: a != 0)
    g.branch("beqz.n", "r", one, lambda a: a == 0)
    g.branch("bnez.n", "r", one, lambda a: a != 0)
    g.branch("bltz", "r", one, lambda a: a >> 31)
    g.branch("bgez", "r", one, lambda a: not a >> 31)
    near = lambda imm: [imm & M, (imm - 1) & M, (imm + 1) & M, 0, 0x80000000, 0x7FFFFFFF]
    g.branch("beqi", ("ri", B4CONST), near, lambda a, imm: a == imm & M)
    g.branch("bnei", ("ri", B4CONST), near, lambda a, imm: a != imm & M)
    g.branch("blti", ("ri", B4CONST), near, lambda a, imm: s32(a) < imm)
    g.branch("bgei", ("ri", B4CONST), near, lambda a, imm: s32(a) >= imm)
    g.branch("bltui", ("ri", B4CONSTU), near, lambda a, imm: a < imm)
    g.branch("bgeui", ("ri", B4CONSTU), near, lambda a, imm: a >= imm)
    bitv = lambda bit: [1 << bit, ~(1 << bit) & M, 0, M]
    g.branch("bbci", ("rb", (0, 1, 7, 15, 16, 25, 31)), bitv, lambda a, bit: not a >> bit & 1)
    g.branch("bbsi", ("rb", (0, 1, 7, 15, 16, 25, 31)), bitv, lambda a, bit: a >> bit & 1)
    two = [(a, b) for a in (0, 1, 0x7FFFFFFF, 0x80000000, 0xFFFFFFFF, 0xF0) for b in (0, 1, 0x7FFFFFFF, 0x80000000, 0xFFFFFFFF, 0x30)]
    g.branch("beq", "rr", two, lambda a, b: a == b)
    g.branch("bne", "rr", two, lambda a, b: a != b)
    g.branch("blt", "rr", two, lambda a, b: s32(a) < s32(b))
    g.branch("bge", "rr", two, lambda a, b: s32(a) >= s32(b))
    g.branch("bltu", "rr", two, lambda a, b: a < b)
    g.branch("bgeu", "rr", two, lambda a, b: a >= b)
    g.branch("bany", "rr", two, lambda a, b: a & b != 0)
    g.branch("bnone", "rr", two, lambda a, b: a & b == 0)
    g.branch("ball", "rr", two, lambda a, b: ~a & b & M == 0)
    g.branch("bnall", "rr", two, lambda a, b: ~a & b & M != 0)
    bits = [(v, n) for v in (0x80000001, 0x00010000, 0) for n in (0, 16, 31, 32, 48, 0xFFFFFFFF)]
    g.branch("bbc", "rr", bits, lambda a, n: not a >> (n & 31) & 1)
    g.branch("bbs", "rr", bits, lambda a, n: a >> (n & 31) & 1)
    # ---- zero-overhead loops (the body counts iterations) -------------------------------------
    for name, counts in (("loop", (1, 2, 5, 100)), ("loopnez", (0, 1, 3)), ("loopgtz", (0, 1, 3, 0xFFFFFFFF, 0x80000000))):
        for c in counts:
            end = g.label()
            iterations = c if name == "loop" else (c if name == "loopnez" else max(s32(c), 0))
            # loop placement is left to the assembler (it aligns LBEG as the core requires)
            g.vector(name, f"{name} a6={c:#x}", [c], iterations,
                     [".end no-transform", "movi a5, 0", f"{name} a6, {end}", "addi a5, a5, 1", f"{end}:", ".begin no-transform"])
    # back-to-back loops and LCOUNT read after a loop
    end1, end2 = g.label(), g.label()
    g.vector("loop", "two loops in sequence, 3 then 4", [3, 4], 7,
             [".end no-transform", "movi a5, 0", f"loop a6, {end1}", "addi a5, a5, 1", f"{end1}:", f"loop a7, {end2}",
              "addi a5, a5, 1", f"{end2}:", ".begin no-transform"])
    # ---- control flow and windowed calls -------------------------------------------------------
    for v in (5, 0xFFFFFFF0):
        g.vector("callx8", f"callx8 xv_leaf  a6={v:#x}", [v], (v * 3 + 1),
                 ["mov a10, a6", "l32r a8, .Lleaf", "callx8 a8", "mov a5, a10"])
        g.vector("call8", f"call8 xv_leaf  a6={v:#x}", [v], (v * 3 + 1), ["mov a10, a6", "call8 xv_leaf", "mov a5, a10"])
    over, past = g.label(), g.label()
    g.vector("j", "j over one instruction", [], 7, ["movi a5, 7", f"j {over}", "movi a5, 9", f"{over}:"])
    g.jx_target = past
    g.vector("jx", "jx to a label", [], 3, ["movi a5, 3", "l32r a9, .Ljx", "jx a9", "movi a5, 4", f"{past}:"])
    g.vector("movsp", "movsp a5, a1 with the caller live", [], None, ["movsp a5, a1", "sub a5, a5, a1"])
    g.vectors[-1]["expect"] = 0
    g.vector("memw", "memw", [], 0x77, ["movi a5, 0x77", "memw"])
    g.vector("nop.n", "nop.n", [], 0x66, ["movi a5, 0x66", "nop.n", "nop"])
    g.vector("rsr.sar", "wsr.sar; rsr.sar", [21], 21, ["wsr.sar a6", "rsr.sar a5"])
    return g


FAULTS = [  # emulator-only: (name, assembly, expected fault class)
    ("ill", "ill", "IllegalInstruction"),
    ("break", "break 1, 15", "break|Debug"),
    ("quou", "movi a6, 5\n    movi a7, 0\n    quou a5, a6, a7", "IntegerDivideByZero"),
    ("quos", "movi a6, 5\n    movi a7, 0\n    quos a5, a6, a7", "IntegerDivideByZero"),
    ("remu", "movi a6, 5\n    movi a7, 0\n    remu a5, a6, a7", "IntegerDivideByZero"),
    ("rems", "movi a6, 5\n    movi a7, 0\n    rems a5, a6, a7", "IntegerDivideByZero"),
    ("l32i", "addi a6, a4, 1\n    l32i a5, a6, 0", "LoadStoreAlignment"),
    ("l16ui", "addi a6, a4, 1\n    l16ui a5, a6, 0", "LoadStoreAlignment"),
    ("s32i", "addi a6, a4, 2\n    s32i a5, a6, 0", "LoadStoreAlignment"),
]


def write(g, outdir):
    outdir.mkdir(exist_ok=True)
    words = "\n".join(f"    .word {w:#010x}" for w in g.inputs)
    faults = []
    for i, (name, text, _) in enumerate(FAULTS):
        faults += [f"    .global xv_fault{i}", "    .align 4", f"xv_fault{i}:", "    entry a1, 32", f"    {text}", "    retw.n"]
    src = f"""/* Generated by gen_vectors.py: {len(g.vectors)} vectors.  Do not edit. */
    .section .rodata.xv_in, "a"
    .align 4
    .global xv_in
xv_in:
{words}
    .global xv_count
xv_count:
    .word {len(g.vectors)}

    .text
    .begin no-transform
    .align 4
.Llit0: .word 0x13579BDF
.Llit1: .word 0x80000000
.Llit2: .word 0xFFFFFFFF
.Lleaf: .word xv_leaf
.Ljx:   .word {g.jx_target}
    .align 4
    .global xv_leaf
xv_leaf:
    entry a1, 32
    addx2 a2, a2, a2
    addi a2, a2, 1
    retw.n

    .align 4
    .global xv_run
xv_run:                     # a2 = in, a3 = out, a4 = 16-byte-aligned scratch
    entry a1, 64
{chr(10).join(g.asm)}
    retw.n
{chr(10).join(faults)}
    .end no-transform
"""
    (outdir / "xv.S").write_text(src)
    manifest = dict(count=len(g.vectors), vectors=g.vectors,
                    faults=[dict(index=i, mnemonic=n, text=t, expect=e) for i, (n, t, e) in enumerate(FAULTS)])
    (outdir / "xv.json").write_text(json.dumps(manifest, indent=0))
    return src


if __name__ == "__main__":
    g = build()
    write(g, HERE / "vectors")
    names = sorted({v["mnemonic"] for v in g.vectors} | {n for n, _, _ in FAULTS})
    print(f"{len(g.vectors)} vectors, {len(FAULTS)} fault vectors, {len(names)} mnemonics: {' '.join(names)}")
