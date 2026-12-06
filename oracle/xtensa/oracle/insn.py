# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Xtensa instruction facts the harness needs, all derived from xtemu.decode (which the decode
gate holds to objdump): conditional-branch sites and their outcomes, register roles for the
argument live-in analysis, automatic retail byte mutations (2- and 3-byte instructions), and
which silicon questions or entry-state caveats a body's instructions depend on.

RV32 has one conditional-branch shape.  Xtensa has six: compare-with-zero (and the 2-byte .n
forms), compare two registers, compare with an immediate, bit tests by index (bbci/bbsi) or by
register (bbc/bbs), mask tests (bany/bnone/ball/bnall), boolean (bt/bf), and the zero-overhead
loops, where `loopnez`/`loopgtz` may skip the body and the last instruction before LEND either
loops back or exits.
"""
from . import engines

BRANCHES = frozenset("beqz bnez bltz bgez beqz.n bnez.n beq bne blt bge bltu bgeu bany bnone ball bnall bbc bbs "
                     "beqi bnei blti bgei bltui bgeui bbci bbsi bt bf".split())
LOOPS = frozenset("loop loopnez loopgtz".split())
CALLS = frozenset("call0 call4 call8 call12 callx0 callx4 callx8 callx12".split())
RETURNS = frozenset("ret ret.n retw retw.n".split())
STORES = frozenset("s8i s16i s32i s32i.n ssi ssx".split())
READ_ALL = BRANCHES | LOOPS | STORES | frozenset("callx0 callx4 callx8 callx12 jx ssl ssr ssa8l ssa8b lsi lsx wfr "
                                                 "moveqz.s movnez.s movltz.s movgez.s float.s ufloat.s".split())
# float.s and ufloat.s write an FP register from an address register: the AR operand is read, nothing AR is written.
WINDOW_MOVES = frozenset(("rotw",))     # rotates the register window: args_read is not complete for code that has it
KEEP_DEST = frozenset("moveqz movnez movltz movgez movt movf".split())      # the destination is also an input
POST_INC = frozenset("lsip ssip lsxp ssxp".split())
NEVER_MUTATE = frozenset("entry nop nop.n memw extw isync rsync esync dsync j ill ill.n break break.n".split()) | CALLS | RETURNS

FP_QUESTIONS = {
    ("add.s", "sub.s", "mul.s"): ("nan_propagation", "nan_signaling", "denormals", "fsr_flags", "tininess"),
    ("madd.s", "msub.s"): ("nan_propagation", "nan_signaling", "denormals", "fsr_flags", "tininess", "madd_rounding"),
    ("float.s", "ufloat.s"): ("fsr_flags",),
    ("trunc.s", "utrunc.s", "round.s", "floor.s", "ceil.s"): ("ftoi_saturation", "fsr_flags"),
    ("un.s", "oeq.s", "ueq.s", "olt.s", "ult.s", "ole.s", "ule.s"): ("fsr_flags", "nan_signaling"),
    ("const.s", "div0.s", "sqrt0.s", "nexp01.s", "mkdadj.s", "mksadj.s", "maddn.s", "addexp.s", "addexpm.s", "divn.s"):
        ("divsqrt_sequence", "divsqrt_nan"),
    ("lsip", "ssip", "lsxp", "ssxp"): ("fp_postincrement",),
    ("rur.fcr", "wur.fcr", "rur.fsr", "wur.fsr"): ("fcr_fsr_fields",),
}
FP_MNEMONICS = frozenset(name for names in FP_QUESTIONS for name in names) | frozenset(
    "lsi ssi lsx ssx wfr rfr mov.s abs.s neg.s moveqz.s movnez.s movltz.s movgez.s movt.s movf.s bt bf movt movf "
    "any4 all4 any8 all8 andb andbc orb orbc xorb".split())
ENTRY_STATE = ("ps", "windowbase", "windowstart", "ccount")


class Insn:
    __slots__ = ("pc", "size", "raw", "name", "ops")

    def __init__(self, pc, size, raw, name, ops):
        self.pc, self.size, self.raw, self.name, self.ops = pc, size, raw, name, ops

    @property
    def text(self):
        return self.name if self.name is None else f"{self.name} {', '.join(_show(self.name, self.ops))}".strip()


def _show(name, ops):
    fmt = engines.xtemu().FORMAT.get(name, "r")
    out = []
    for kind, op in zip(fmt, ops):
        out.append(f"a{op}" if kind == "r" else f"f{op}" if kind == "f" else f"b{op}" if kind in "b48" else
                   f"{op:#x}" if kind == "t" else str(op))
    return out


def decode_at(blob, offset, pc):
    """One instruction from blob[offset:]: an Insn (name None if xtemu does not model the bytes)."""
    raw = bytes(blob[offset:offset + 3]) + b"\0\0\0"
    size = 2 if raw[0] & 8 else 3
    got = engines.xtemu().decode(raw[0], raw[1], raw[2], pc)
    if got is None or got[0] != size:
        return Insn(pc, size, raw[:size], None, ())
    return Insn(pc, size, raw[:size], got[1], got[2])


def sweep(blob, base, lo, hi):
    """Linear decode of the addresses [lo, hi) of an image whose byte 0 is at `base`."""
    out, pc = [], lo
    while pc < hi:
        insn = decode_at(blob, pc - base, pc)
        if pc + insn.size > hi:
            break
        out.append(insn)
        pc += insn.size
    return out


def follow(blob, base, entry, limit):
    """The instructions reachable from `entry` by direct control flow, staying inside [entry, limit):
    for code without .xt.prop (the ROM), where a linear sweep would run into literals and padding."""
    seen, work = {}, [entry]
    while work:
        pc = work.pop()
        if pc in seen or not entry <= pc < limit:
            continue
        one = decode_at(blob, pc - base, pc)
        seen[pc] = one
        if one.name is None or one.name in RETURNS or one.name == "jx":
            continue
        if one.name == "j":
            work.append(one.ops[-1])
            continue
        work.append(pc + one.size)
        if one.name in BRANCHES or one.name in LOOPS:
            work.append(one.ops[-1])
    return [seen[pc] for pc in sorted(seen)]


def code_ranges(properties, size):
    """Instruction ranges [(lo, hi)] of a section from its .xt.prop entries (all of it if none)."""
    from .objfile import PROP_INSN
    if not properties:
        return [(0, size)]
    return [(lo, lo + length) for lo, length, flags in properties if flags & PROP_INSN and length]


def sites(instructions):
    """{pc: {"kind", "need": outcomes that must all be seen, "classify": next pc -> outcome or None}}
    for the conditional control flow of a body given as a list of Insn in address order."""
    out = {}
    for insn in instructions:
        fall = insn.pc + insn.size
        if insn.name in BRANCHES:
            target = insn.ops[-1]
            need = ("taken", "fall") if target != fall else ("fall",)
            out[insn.pc] = dict(kind="branch", text=insn.text, need=need, target=target, fall=fall)
        elif insn.name in ("loopnez", "loopgtz"):
            out[insn.pc] = dict(kind="loop-skip", text=insn.text, need=("taken", "fall"), target=insn.ops[-1], fall=fall)
    for insn in instructions:
        if insn.name in LOOPS:
            begin, end = insn.pc + insn.size, insn.ops[-1]
            last = next((other for other in instructions if other.pc + other.size == end and begin <= other.pc), None)
            if last is None:
                continue
            site = out.setdefault(last.pc, dict(kind="loop-end", text=last.text, need=(), target=None, fall=last.pc + last.size))
            site["loop"] = (begin, end)
            site["need"] = tuple(dict.fromkeys(tuple(n for n in site["need"] if n != "fall") + ("back", "exit")))
    return out


def outcome(site, nxt):
    """Which outcome of `site` the next executed pc `nxt` is."""
    if site.get("target") is not None and nxt == site["target"] and site["target"] != site["fall"]:
        return "taken"
    if "loop" in site:
        begin, end = site["loop"]
        if nxt == begin:
            return "back"
        if nxt == end:
            return "exit"
    return "fall" if nxt == site["fall"] else None


def roles(name, ops):
    """(registers read, registers written) among the address registers of one instruction."""
    fmt = engines.xtemu().FORMAT.get(name, "r")
    regs = [op for kind, op in zip(fmt, ops) if kind == "r"]
    if name == "entry" or not regs:
        return set(), set()
    if name in READ_ALL or name.startswith("wsr.") or name.startswith("wur."):
        return set(regs), set()
    if name in POST_INC:
        return set(regs), {regs[0]}
    if name.startswith("xsr."):
        return set(regs), set(regs)
    if name in KEEP_DEST:
        return set(regs), {regs[0]}
    return set(regs[1:]), {regs[0]}


def args_read(instructions, entry, indirect_targets=None, strict=False):
    """Argument registers (2..7) a body may read before writing, by a must-written dataflow over
    its control-flow graph.  Returns (sorted registers, complete).  An indirect jump (`jx`, a jump
    table) continues at every address in `indirect_targets` (the assembler's branch-target marks,
    catalog.branch_targets); without them the jump is not followed and complete is False.
    `strict` (round 11, the dead-argument clause of rule R6): complete is also False where control can
    reach an address outside the decoded instructions (a branch, jump or fall-through out of them: the
    code continues somewhere not analysed) or where a window rotation (rotw) is reached."""
    by_pc = {insn.pc: insn for insn in instructions}
    loop_back = {}
    for insn in instructions:
        if insn.name in LOOPS:
            loop_back[insn.ops[-1]] = insn.pc + insn.size
    written_at, work, live, complete = {entry: frozenset()}, [entry], set(), True
    while work:
        pc = work.pop()
        insn, written = by_pc.get(pc), written_at[pc]
        if insn is None or insn.name is None:
            complete = False
            continue
        reads, writes = roles(insn.name, insn.ops)
        live |= {r for r in reads if 2 <= r <= 7 and r not in written}
        after = written | writes
        if insn.name in CALLS:
            after = after | set(range(8, 16))
        fall = insn.pc + insn.size
        if insn.name in RETURNS:
            successors = []
        elif insn.name == "j":
            successors = [insn.ops[-1]]
        elif insn.name == "jx":
            successors = list(indirect_targets or ())
            complete = complete and indirect_targets is not None
        elif insn.name in BRANCHES or insn.name in LOOPS:
            successors = [fall, insn.ops[-1]]
        else:
            successors = [fall]
        if fall in loop_back and insn.name not in RETURNS and insn.name != "j":
            successors.append(loop_back[fall])
        if strict and insn.name in WINDOW_MOVES:
            complete = False
        for nxt in successors:
            if nxt not in by_pc:
                if strict:
                    complete = False
                continue
            merged = after if nxt not in written_at else written_at[nxt] & after
            if nxt not in written_at or merged != written_at[nxt]:
                written_at[nxt] = frozenset(merged)
                work.append(nxt)
    return sorted(live), complete


def caveats(mnemonics):
    """Names of the SILICON_QUESTIONS and entry-state caveats a set of mnemonics depends on."""
    out = set()
    for names, questions in FP_QUESTIONS.items():
        if mnemonics & set(names):
            out.update(questions)
    for name in mnemonics:
        if name == "rsil":
            out.add("entry_state:ps")
        elif name.split(".")[0] in ("rsr", "wsr", "xsr") and name.split(".")[-1] in ENTRY_STATE:
            out.add("entry_state:" + name.split(".")[-1])
    return sorted(out)


def uses_fp(mnemonics):
    return sorted(set(mnemonics) & FP_MNEMONICS)


def mutations(instructions, per_insn=2):
    """Single-bit retail mutations, in a fixed order: for each instruction of the body at most
    `per_insn` replacements of the same width (2 or 3 bytes) that xtemu executes, preferring
      rank 0  the same mnemonic with exactly one register or immediate operand changed
      rank 1  another mnemonic of the same operand format with the same operands (beqz/bnez,
              bbci/bbsi, add/sub, l8ui/l16ui, ...)
    Branch and call targets are never changed (a wild jump only proves that faults are seen), and
    entry, returns, calls, jumps and no-ops are left alone.  A replacement is never an FP or
    boolean instruction (FP bodies wait for dual-engine grading).
    Each mutation is dict(pc, original, replacement, was, now, rank)."""
    xt = engines.xtemu()
    out = []
    for insn in instructions:
        if insn.name is None or insn.name in NEVER_MUTATE:
            continue
        fmt = xt.FORMAT.get(insn.name, "r")
        best = {}
        value = int.from_bytes(insn.raw, "little")
        for bit in range(8 * insn.size):
            raw = (value ^ 1 << bit).to_bytes(insn.size, "little")
            padded = raw + b"\0\0\0"
            got = xt.decode(padded[0], padded[1], padded[2], insn.pc)
            if got is None or got[0] != insn.size or got[1] in NEVER_MUTATE or got[1] in FP_MNEMONICS:
                continue
            _, name, ops = got
            if not hasattr(xt.Xt, "x_" + name.replace(".", "_")) or len(ops) != len(insn.ops):
                continue
            other = xt.FORMAT.get(name, "r")
            changed = [i for i, (a, b) in enumerate(zip(insn.ops, ops)) if a != b]
            if name == insn.name and len(changed) == 1 and fmt[changed[0]] != "t":
                rank = 0
            elif name != insn.name and other == fmt and not changed:
                rank = 1
            else:
                continue
            if rank not in best:
                best[rank] = dict(pc=insn.pc, original=insn.raw.hex(), replacement=raw.hex(), was=insn.text,
                                  now=Insn(insn.pc, insn.size, raw, name, ops).text, rank=rank)
        out.extend(best[rank] for rank in sorted(best)[:per_insn])
    return out


def neighbours(instructions):
    """Boundary mutations: for each immediate operand of an instruction (never a target), the same
    instruction with the nearest smaller and the nearest larger value its encoding holds: `i > 15`
    for `i > 16`, offset 170 for 171, a field of 7 bits for 8.  The case search uses them to choose
    cases (phy_prepare.search); they are not part of the classified sweep of the preflight.
    Same row shape as mutations(), rank 2."""
    xt = engines.xtemu()
    out = []
    for insn in instructions:
        if insn.name is None or insn.name in NEVER_MUTATE:
            continue
        fmt = xt.FORMAT.get(insn.name, "r")
        value = int.from_bytes(insn.raw, "little")

        def other(word, index):
            """The operands of `word` if it is this instruction with only operand `index` changed."""
            raw = word.to_bytes(insn.size, "little")
            padded = raw + b"\0\0\0"
            got = xt.decode(padded[0], padded[1], padded[2], insn.pc)
            if got is None or got[0] != insn.size or got[1] != insn.name or len(got[2]) != len(insn.ops):
                return None
            changed = [i for i, (a, b) in enumerate(zip(insn.ops, got[2])) if a != b]
            return (raw, got[2]) if changed == [index] else None

        for index, kind in enumerate(fmt[:len(insn.ops)]):
            if kind != "i":
                continue
            bits = [bit for bit in range(8 * insn.size) if other(value ^ 1 << bit, index)]
            if not bits or len(bits) > 12:
                continue
            nearest = {}
            for combination in range(1, 1 << len(bits)):
                word = value
                for position, bit in enumerate(bits):
                    if combination >> position & 1:
                        word ^= 1 << bit
                got = other(word, index)
                if got is None:
                    continue
                distance, above = abs(got[1][index] - insn.ops[index]), got[1][index] > insn.ops[index]
                if above not in nearest or distance < nearest[above][0]:
                    nearest[above] = (distance, got[0], got[1])
            for above in sorted(nearest):
                _, raw, ops = nearest[above]
                out.append(dict(pc=insn.pc, original=insn.raw.hex(), replacement=raw.hex(), was=insn.text,
                                now=Insn(insn.pc, insn.size, raw, insn.name, ops).text, rank=2))
    return out
