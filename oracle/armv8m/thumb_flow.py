# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Conservative Thumb control flow and liveness for survivor review."""

from dataclasses import dataclass
import re

GENERAL = frozenset(f"r{i}" for i in range(13))
SAVED = frozenset(f"r{i}" for i in range(4, 12)) | {"sp"}
IPA_SCRATCH = frozenset(("r2", "r3", "r12"))
NZCV = frozenset(("N", "Z", "C", "V"))
APSR = NZCV | {"Q", "GE"}
MACHINE = GENERAL | {"sp", "lr", "pc"} | APSR

CONDITIONS = {
    "eq": "Z", "ne": "Z", "cs": "C", "hs": "C", "cc": "C", "lo": "C",
    "mi": "N", "pl": "N", "vs": "V", "vc": "V", "hi": "CZ", "ls": "CZ",
    "ge": "NV", "lt": "NV", "gt": "NZV", "le": "NZV",
}
INVERSE = dict(zip(CONDITIONS, ("ne", "eq", "cc", "lo", "cs", "hs", "pl", "mi",
                               "vc", "vs", "ls", "hi", "lt", "ge", "le", "gt")))
REGISTER = re.compile(r"\b(?:r1[0-5]|r[0-9]|sp|lr|pc|ip|sl|fp|sb)\b")
ALIASES = {"r13": "sp", "r14": "lr", "r15": "pc", "ip": "r12", "sl": "r10", "fp": "r11", "sb": "r9"}
LINE = re.compile(r"^\s*([0-9a-fA-F]+):\s+([0-9a-fA-F]{2,8}(?: [0-9a-fA-F]{4})?)\s*\t([^@;\n]+)", re.M)
LITERAL = re.compile(r"@\s*\(?(?:0x)?([0-9a-fA-F]+)\s+<")
IT = re.compile(r"it[te]{0,3}\Z")
BRANCHES = {"b", "bl", "blx", "bx", "blxns", "bxns", "cbz", "cbnz", "tbb", "tbh"}
ARITHMETIC = {"add", "adc", "sub", "sbc", "rsb", "rsc", "neg"}
LOGICAL = {"and", "bic", "eor", "mov", "mvn", "orr", "orn"}
SHIFT = {"asr", "lsl", "lsr", "ror", "rrx"}
INTERRUPT_MASKS = {"basepri", "basepri_max", "faultmask", "primask"}
PURE = ARITHMETIC | LOGICAL | SHIFT | {
    "adr", "clz", "mla", "mls", "movw", "movt", "mul", "rev", "rev16", "revsh", "rbit",
    "sdiv", "udiv", "sxtb", "sxth", "uxtb", "uxth", "ubfx", "sbfx", "bfc", "bfi", "uxtah",
}
LOADS = {"ldr", "ldrb", "ldrh", "ldrsb", "ldrsh", "ldrd", "ldrt"}
STORES = {"str", "strb", "strh", "strd", "strt"}
FLAG_FORMS = ARITHMETIC | LOGICAL | SHIFT | {"mul"}
SAFE_DESTINATION = ARITHMETIC | LOGICAL | SHIFT | {"mul", "clz", "rev", "rev16", "sxtb", "sxth", "uxtb", "uxth"}


def registers(text):
    regs = {ALIASES.get(reg, reg) for reg in REGISTER.findall(text)}
    for first, last in re.findall(r"\br(\d+)-r(\d+)\b", text):
        regs.update(ALIASES.get(f"r{i}", f"r{i}") for i in range(int(first), int(last) + 1))
    return frozenset(regs)


def fields(operands):
    return tuple(part.strip() for part in re.split(r",(?![^\[]*\])(?![^{}]*\})", operands)) if operands else ()


def register(operand):
    return next(iter(registers(operand)), None) if REGISTER.fullmatch(operand) else None


def address(text):
    if match := re.match(r"(?:0x)?([0-9a-f]+)(?:\s|$)", text):
        return int(match[1], 16)
    return None


def immediate(operand):
    match = re.fullmatch(r"#(-?(?:0x[0-9a-f]+|[0-9]+))", operand)
    return int(match[1], 0) if match else None


@dataclass(frozen=True)
class Instruction:
    pc: int
    size: int
    op: str
    operands: tuple[str, ...] = ()
    predicate: str = ""
    literal: int | None = None
    it_start: int | None = None
    last_in_it: bool = False

    @property
    def next(self):
        return self.pc + self.size

    @property
    def target(self):
        if self.op in {"cbz", "cbnz"} and len(self.operands) == 2:
            return address(self.operands[1])
        if self.op in {"b", "bl", "blx"} and self.operands:
            return address(self.operands[0])
        return None


def parse_listing(listing):
    """Read GNU objdump instructions and the predicates carried by an IT block."""
    output = {}
    expected = ()
    it_start = None
    previous_end = None
    for pc_text, words, operation in LINE.findall(listing):
        pc = int(pc_text, 16)
        size = len(words.replace(" ", "")) // 2
        if pc != previous_end:
            expected = ()
            it_start = None
        previous_end = pc + size
        text = operation.strip().lower().split(None, 1)
        if not text:
            expected = ()
            continue
        mnemonic = text[0]
        operand = text[1] if len(text) == 2 else ""
        op = mnemonic.split(".")[0] if not mnemonic.startswith(".") else mnemonic
        predicate = ""
        slot_start = None
        last_in_it = False
        if expected:
            predicate, *expected = expected
            slot_start = it_start
            last_in_it = not expected
            if op.endswith(predicate):
                op = op[:-2]
            else:
                op = ".invalid"
        elif op.startswith("b") and op[1:] in CONDITIONS:
            op, predicate = "b", op[1:]
        if IT.fullmatch(op):
            condition = operand.strip()
            if condition not in CONDITIONS or predicate:
                op = ".invalid"
            else:
                it_start = pc
                expected = tuple(condition if suffix == "t" else INVERSE[condition] for suffix in op[1:])
        output[pc] = Instruction(pc, size, op, fields(operand.strip()), predicate,
                                 it_start=slot_start, last_in_it=last_in_it)
    literals = {}
    for line in listing.splitlines():
        reference = LITERAL.search(line)
        location = re.match(r"\s*([0-9a-fA-F]+):", line)
        if reference and location:
            literals[int(location[1], 16)] = int(reference[1], 16)
    return {pc: Instruction(pc, insn.size, insn.op, insn.operands, insn.predicate, literals.get(pc),
                            insn.it_start, insn.last_in_it)
            for pc, insn in output.items()}


@dataclass(frozen=True)
class Effect:
    reads: frozenset[str] = frozenset()
    writes: frozenset[str] = frozenset()


OPAQUE = Effect(MACHINE)
EMPTY = Effect()
AAPCS_RETURN = SAVED


def opcode(insn):
    if insn.op.endswith("s") and insn.op[:-1] in FLAG_FORMS:
        return insn.op[:-1], True
    return insn.op, insn.op in {"cmp", "cmn", "tst", "teq"}


def changed_flags(insn):
    op, sets = opcode(insn)
    if not sets:
        return frozenset()
    if op in ARITHMETIC | {"cmp", "cmn"}:
        return NZCV
    if op == "mul" or (op in LOGICAL and insn.operands and register(insn.operands[-1]) is not None):
        return frozenset(("N", "Z"))
    return frozenset(("N", "Z", "C"))


def shifter_writes_carry(op, operands):
    if op == "rrx" or operands[-1] == "rrx":
        return True
    if op in SHIFT:
        amount = immediate(operands[-1])
    else:
        shifter = operands[-1].split()
        amount = immediate(shifter[1]) if len(shifter) == 2 and shifter[0] in SHIFT else None
    return amount is not None and amount > 0


def effect(insn):
    """Model reads and definite writes; an unrecognized instruction reads everything."""
    op, sets = opcode(insn)
    operands = insn.operands
    args = ",".join(operands)
    used = registers(args)
    destination = register(operands[0]) if operands else None
    condition = frozenset(CONDITIONS.get(insn.predicate, ""))
    if IT.fullmatch(op):
        return Effect(frozenset(CONDITIONS.get(operands[0], ""))) if operands else OPAQUE
    if op in {"b", "nop", "dmb", "dsb", "isb", "cpsie", "cpsid"}:
        return Effect(condition)
    if op in {"cbz", "cbnz", "bx", "bxns", "tbb", "tbh"}:
        return Effect(used | condition)
    if op in {"cmp", "cmn", "tst", "teq"}:
        written = NZCV if op in {"cmp", "cmn"} else frozenset(("N", "Z"))
        if op in {"tst", "teq"} and operands and shifter_writes_carry(op, operands):
            written |= {"C"}
        carry = frozenset(("C",)) if "rrx" in args else frozenset()
        return Effect(used | condition | carry, written)
    if op in {"push", "pop", "ldm", "ldmia", "ldmdb", "stm", "stmia", "stmdb"} and operands:
        base = register(operands[0].rstrip("!")) if op not in {"push", "pop"} else "sp"
        if base is None:
            return OPAQUE
        writeback = {base} if op in {"push", "pop"} or operands[0].endswith("!") else set()
        if op in {"pop", "ldm", "ldmia", "ldmdb"}:
            loaded = registers(operands[-1])
            return Effect(frozenset((base,)) | condition, loaded | writeback)
        return Effect(used | {base} | condition, frozenset(writeback))
    if op in LOADS | STORES and destination is not None and len(operands) >= 2:
        count = 2 if op in {"ldrd", "strd"} else 1
        if len(operands) <= count:
            return OPAQUE
        location = operands[count]
        base = register(location.lstrip("[").split(",")[0].rstrip("]!"))
        writeback = {base} if base and (location.endswith("!") or len(operands) > count + 1) else set()
        written = registers(",".join(operands[:count])) if op in LOADS else frozenset()
        memory = registers(",".join(operands[count:])) if op in LOADS else used
        return Effect(memory | condition, written | writeback)
    if op in {"umull", "smull", "umlal", "smlal"} and len(operands) == 4:
        return Effect(used if op.endswith("al") else registers(",".join(operands[2:])),
                      registers(",".join(operands[:2])))
    if op == "mrs" and destination is not None and len(operands) == 2:
        special = frozenset() if operands[1] in INTERRUPT_MASKS else APSR
        return Effect(special | condition, frozenset((destination,)))
    if op == "msr" and len(operands) == 2 and operands[0] in INTERRUPT_MASKS:
        return Effect(used | condition)
    if op in PURE and destination is not None and len(operands) > 1:
        source = registers(",".join(operands[1:]))
        # Two-operand binary forms use the destination as an input.
        if (len(operands) == 2 and op in ARITHMETIC | SHIFT | {"and", "bic", "eor", "orr", "orn", "mul"}
                or op in {"movt", "bfc", "bfi"}):
            source |= {destination}
        if op in {"adc", "sbc", "rsc", "rrx"} or "rrx" in args:
            source |= {"C"}
        written = frozenset((destination,))
        if sets:
            written |= NZCV if op in ARITHMETIC else frozenset(("N", "Z"))
            if shifter_writes_carry(op, operands):
                written |= {"C"}
        return Effect(source | condition, written)
    return OPAQUE


def is_return(insn):
    if insn.op in {"bx", "bxns"} and insn.operands == ("lr",):
        return True
    if insn.op == "pop" and "pc" in registers(",".join(insn.operands)):
        return True
    if insn.op == "ldr" and len(insn.operands) == 3 and insn.operands[:2] == ("pc", "[sp]"):
        # A post-indexed return loads the saved address before releasing the stack words.
        increment = immediate(insn.operands[2])
        return increment is not None and 0 < increment <= 0xff and increment % 4 == 0
    return (insn.op in {"ldm", "ldmia"} and insn.operands and insn.operands[0] == "sp!"
            and "pc" in registers(insn.operands[-1]))


def private_leaf_saves(instructions, entry):
    """Recognize a balanced frame whose slots no instruction can inspect."""
    push = instructions.get(entry)
    if (push is None or push.predicate or not push.operands
            or not (push.op == "push" or (push.op == "stmdb" and push.operands[0] == "sp!"))):
        return frozenset()
    stored = registers(push.operands[-1])
    restored = (stored - {"lr"}) | {"pc"}
    if "lr" not in stored:
        return frozenset()
    pc = push.next
    while (insn := instructions.get(pc)) is not None:
        if insn.predicate:
            break
        if (insn.op in {"pop", "ldm", "ldmia"} and is_return(insn)
                and registers(insn.operands[-1]) == restored):
            return stored & (SAVED - {"sp"})
        if (opcode(insn)[0] not in PURE | {"cmp", "cmn", "tst", "teq", "nop"}
                or registers(",".join(insn.operands)) & {"sp", "pc"}):
            break
        pc = insn.next
    return frozenset()


@dataclass(frozen=True)
class Flow:
    live_in: dict[int, frozenset[str]]
    live_out: dict[int, frozenset[str]]
    successors: dict[int, tuple[int, ...]]
    reachable: frozenset[int]
    unknown_flow: bool
    unknown_entry: bool
    touched_data: frozenset[int]
    unresolved_transfers: frozenset[int]


@dataclass(frozen=True)
class TableBranch:
    start: int
    size: int
    targets: tuple[int, ...]


def analyze(instructions, entry, *, exits=AAPCS_RETURN, callees=None, entries=(), indirect=None,
            tables=None, unknown_entry=False, private_saves=frozenset()):
    """Compute reachability and liveness, treating unresolved transfers as opaque."""
    callees = callees or {}
    indirect = indirect or {}
    tables = tables or {}
    successors = {}
    effects = {}
    returns = {}
    open_flow = set()
    unresolved = set()
    data = frozenset(address for instruction in instructions.values()
                     if instruction.literal is not None for address in range(instruction.literal, instruction.literal + 8))
    data |= frozenset(address for table in tables.values() for address in range(table.start, table.start + table.size))
    for pc, insn in instructions.items():
        follow = not insn.op.startswith(".")
        target = insn.target
        effects[pc] = effect(insn)
        if pc == entry and private_saves:
            effects[pc] = Effect(effects[pc].reads - private_saves, effects[pc].writes)
        returns[pc] = frozenset()
        edges = []
        if is_return(insn):
            returns[pc] = exits
            follow = False
        elif insn.op in {"bl", "blx", "blxns"}:
            if target is None:
                target = indirect.get(pc)
            subroutine = callees.get(target, OPAQUE)
            pointer = registers(",".join(insn.operands)) if insn.target is None else frozenset()
            effects[pc] = Effect((subroutine.reads - {"lr"}) | pointer | frozenset(CONDITIONS.get(insn.predicate, "")),
                                 subroutine.writes | {"lr"})
            if target is None or (insn.target is None and target not in instructions and subroutine == OPAQUE):
                unresolved.add(pc)
            elif target in instructions:
                edges.append(target)
        elif insn.op in {"b", "cbz", "cbnz"}:
            if target in instructions and not instructions[target].op.startswith("."):
                edges.append(target)
            elif target is not None and target not in instructions:
                tail = callees.get(target, OPAQUE)
                effects[pc] = Effect(effects[pc].reads | tail.reads,
                                     tail.writes if insn.op == "b" else frozenset())
                returns[pc] = exits
            else:
                unresolved.add(pc)
            follow = insn.op != "b"
        elif insn.op in {"tbb", "tbh"} and pc in tables:
            targets = tables[pc].targets
            if targets and all(target in instructions and not instructions[target].op.startswith(".")
                               for target in targets):
                edges.extend(targets)
            else:
                unresolved.add(pc)
            follow = False
        elif insn.op in {"bx", "bxns"} and indirect.get(pc) is not None:
            target = indirect[pc]
            if target in instructions:
                edges.append(target)
            elif target in callees:
                tail = callees[target]
                effects[pc] = Effect(effects[pc].reads | tail.reads, tail.writes)
                returns[pc] = exits
            else:
                unresolved.add(pc)
            follow = False
        elif insn.op in {"bx", "bxns", "tbb", "tbh"} or "pc" in effects[pc].writes:
            unresolved.add(pc)
            follow = False
        elif insn.op.startswith(".") or effects[pc] is OPAQUE:
            open_flow.add(pc)
        if follow or insn.predicate:
            if insn.next in instructions and not instructions[insn.next].op.startswith("."):
                edges.append(insn.next)
            else:
                open_flow.add(pc)
        successors[pc] = tuple(dict.fromkeys(edges))

    open_flow.update(unresolved)
    reachable = set()
    stack = [entry, *entries]
    while stack:
        pc = stack.pop()
        if pc in reachable or pc not in successors:
            continue
        reachable.add(pc)
        stack.extend(successors[pc])

    live_in = {pc: frozenset() for pc in reachable}
    live_out = live_in.copy()
    changed = True
    while changed:
        changed = False
        for pc in sorted(reachable, reverse=True):
            insn = instructions[pc]
            outgoing = returns[pc] | (MACHINE if pc in open_flow else frozenset())
            for target in successors[pc]:
                outgoing |= live_in[target]
            action = effects[pc]
            incoming = action.reads | (outgoing if insn.predicate else outgoing - action.writes)
            if (incoming, outgoing) != (live_in[pc], live_out[pc]):
                live_in[pc], live_out[pc] = incoming, outgoing
                changed = True
    return Flow(live_in, live_out, successors, frozenset(reachable), bool(open_flow & reachable),
                unknown_entry or any(pc not in instructions for pc in (entry, *entries)), data,
                frozenset(unresolved & reachable))


def summarize(instructions, entry, *, callees=None, indirect=None, tables=None):
    saved = private_leaf_saves(instructions, entry)
    observed = analyze(instructions, entry, exits=frozenset(), callees=callees, indirect=indirect,
                       tables=tables, private_saves=saved)
    returned = analyze(instructions, entry, exits=MACHINE, callees=callees, indirect=indirect,
                       tables=tables, private_saves=saved)
    if entry not in observed.live_in:
        return OPAQUE
    # The restored register remains live for its caller, even if a local write killed it.
    return Effect(observed.live_in[entry], MACHINE - (returned.live_in[entry] | saved))
