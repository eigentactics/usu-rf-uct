# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Label surviving substitutions from measurements in the linked control image.

For one body the checker runs the linked retail bytes and a single-bit mutant
of them on the same cases, with the real linked callees, and compares the
whole exit state.  A survivor is then traced in lockstep, instruction by
instruction, and the liveness walk of the linked image says whether each
difference can be read.  The rule label is a function of those measurements:

  no register or flag ever differs                  R-SAMEVAL, or R-RANGE when
                                                    the agreement holds only
                                                    over a range of operands
  every difference is walked dead; a register       R-DEADREG
  every difference is walked dead; flags only       R-FLAGS
  a differing register is read, and every reader    R-MOD
  discards the differing bits
  a difference is read and the result agrees        R-RANGE
  only on the cases' domain

R-RANGE is reported only with a stated bound.  An observable difference on any
case is reported as killed, with a witness for a fixture case.  The cases are
a differential test: the label says what was measured, the walk says why a
difference cannot be read, and a reviewer still checks both.
"""

import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass, field
import json
from pathlib import Path
from random import Random
import sys
import tempfile

from .thumb_flags import unobserved_after_return
from .thumb_flow import (CONDITIONS, GENERAL, IT, LOADS, MACHINE, NZCV, OPAQUE, STORES, effect, immediate,
                         registers)

FLAG_NAMES = ("N", "Z", "C", "V", "Q", "GE")
FLAG_MASKS = (1 << 31, 1 << 30, 1 << 29, 1 << 28, 1 << 27, 0xf << 16)
STATE_NAMES = (*(f"r{index}" for index in range(13)), "sp", "lr")
SAVED = frozenset((*(f"r{index}" for index in range(4, 12)), "sp"))
MASK_NAMES = ("PRIMASK", "BASEPRI", "FAULTMASK", "CONTROL")
STORE_WIDTH = {"strb": 8, "strh": 16}


def state_difference(retail, mutant):
    """Registers and flags that differ between two trace states at one instruction."""
    names = {name for name, old, new in zip(STATE_NAMES, retail[1:16], mutant[1:16]) if old != new}
    changed = retail[16] ^ mutant[16]
    return frozenset(names | {name for name, mask in zip(FLAG_NAMES, FLAG_MASKS) if changed & mask})


def observable_difference(retail, mutant, result_words):
    """What a caller following the AAPCS, the memory or the devices can see differ at exit."""
    found = []
    if retail.error != mutant.error:
        found.append(f"completion ({mutant.error or 'returns'})")
    found += [name for index, name in enumerate(STATE_NAMES)
              if (index < result_words or name in SAVED) and retail.registers[index] != mutant.registers[index]]
    found += [name for name, old, new in zip(MASK_NAMES, retail.masks, mutant.masks) if old != new]
    if retail.writes != mutant.writes:
        found.append("memory traffic")
    elif retail.ram != mutant.ram:
        found.append("memory")
    if retail.traffic != mutant.traffic:
        found.append("peripheral traffic")
    elif retail.peripherals != mutant.peripherals:
        found.append("peripheral state")
    if retail.calls != mutant.calls:
        found.append("calls")
    return found


def scratch_difference(retail, mutant, result_words):
    """Exit state that differs but that the AAPCS leaves to the callee."""
    names = {name for index, name in enumerate(STATE_NAMES)
             if index >= result_words and name not in SAVED and retail.registers[index] != mutant.registers[index]}
    changed = retail.apsr ^ mutant.apsr
    names |= {name for name, mask in zip(FLAG_NAMES, FLAG_MASKS) if changed & mask}
    return frozenset(names)


@dataclass(frozen=True)
class Lockstep:
    """Aligned instructions of two traces: the shared start and the shared end."""
    prefix: tuple            # (index, pc, differing names) while both traces run the same instructions
    suffix: tuple            # the same on the common end, after the traces diverged
    retail_only: tuple       # instruction addresses only one run executed between them
    mutant_only: tuple

    @property
    def diverged(self):
        return bool(self.suffix or self.retail_only or self.mutant_only)


def lockstep(retail, mutant):
    shared = 0
    limit = min(len(retail), len(mutant))
    while shared < limit and retail[shared][0] == mutant[shared][0]:
        shared += 1
    prefix = tuple((index, retail[index][0], state_difference(retail[index], mutant[index]))
                   for index in range(shared))
    if shared == len(retail) == len(mutant):
        return Lockstep(prefix, (), (), ())
    tail = 0
    while tail < limit - shared and retail[-1 - tail][0] == mutant[-1 - tail][0]:
        tail += 1
    first = len(retail) - tail
    other = len(mutant) - tail
    suffix = tuple((first + index, retail[first + index][0],
                    state_difference(retail[first + index], mutant[other + index])) for index in range(tail))
    return Lockstep(prefix, suffix, tuple(entry[0] for entry in retail[shared:first]),
                    tuple(entry[0] for entry in mutant[shared:other]))


@dataclass
class Measurement:
    """What the cases showed for one substitution."""
    compared: int = 0
    reached: int = 0
    killed: int = 0
    witness: dict | None = None
    identical: int = 0
    diverged: int = 0
    off_boundary: bool = False
    differing: set = field(default_factory=set)       # registers and flags that differ in lockstep or at exit
    live: Counter = field(default_factory=Counter)    # (offset or "return", name): walked live while differing
    consumers: dict = field(default_factory=dict)     # (instruction offset, name) -> kind of read
    unexercised: set = field(default_factory=set)     # walked live, but no case reads it before it dies
    exit: set = field(default_factory=set)
    dead_stack: int = 0
    callee_paths: int = 0                             # cases where code outside the body ran a different path
    joins: Counter = field(default_factory=Counter)   # instruction offset (or "return") where diverged runs rejoin
    transient: set = field(default_factory=set)       # names that differ only between a divergence and its join


def derive_rule(measured, *, exact=None, masked=None, bound=None):
    """Name the rule the measurement supports, or say what is missing.

    `exact` is True when the two instruction forms agree for every operand
    that can reach the site; it is False when they agree only over a range
    of operands.  `masked` is True when every reader of a differing register
    discards the differing bits.  Returns (rule or None, basis).
    """
    if measured.killed:
        return None, "killed: an observable difference"
    if not measured.reached:
        return None, "unreached: no case executes the changed instruction"
    if measured.off_boundary:
        return None, "the mutant runs bytes that are not retail instructions"
    if measured.callee_paths:
        if bound:
            return "R-RANGE", "a callee takes a different path, and the result agrees on the stated domain"
        return None, "a callee takes a different path, so it reads a difference: needs a stated bound"
    names = measured.differing
    where = "where the runs are in lockstep" if measured.diverged else "at any instruction"
    if not names:
        if measured.dead_stack:
            return None, "only the dead stack differs: R-SCRATCH is argued in review, not measured here"
        if exact is True:
            return "R-SAMEVAL", f"no register or flag differs {where}, for every operand reaching the site"
        if exact is False and bound:
            return "R-RANGE", f"no register or flag differs {where}, but only over the stated operand range"
        if exact is False:
            return None, f"no register or flag differs {where} over a range of operands: R-RANGE needs a stated bound"
        return None, "no register or flag differs, but the operand analysis is missing"
    flags = sorted(names & set(FLAG_NAMES))
    changed = sorted(names - set(FLAG_NAMES))
    if not measured.live:
        if changed:
            return "R-DEADREG", f"{', '.join(changed + flags)} differ and the walk finds no reader"
        return "R-FLAGS", f"{', '.join(flags)} differ and the walk finds no reader"
    kinds = set(measured.consumers.values())
    read = sorted({name for _, name in measured.consumers})
    if (kinds and kinds <= {"data", "store"} and not measured.unexercised and masked is True
            and not {name for _, name in measured.live} & set(FLAG_NAMES)):
        return "R-MOD", f"{', '.join(read)} differ and are read, and every reader discards the differing bits"
    if bound:
        return "R-RANGE", "a difference is read or walked live, and the result agrees on the stated domain"
    if measured.unexercised and not measured.consumers:
        return None, "a difference is walked live on a path no case takes: needs a case or a stated bound"
    return None, "a difference is read and the result agrees on these cases: R-RANGE needs a stated bound"


class Body:
    """Static facts of one retail body in the linked control image."""

    def __init__(self, retail, replacement, symbol, result_words, calls=(), pointed=()):
        from .survivor_check import combined_callees
        from .thumb_flow import AAPCS_RETURN, analyze

        self.symbol = symbol
        self.result_words = result_words
        self.function = function = retail.function(symbol)
        self.start, self.size = function.pc, function.size
        self.code = bytes(retail.bytes_at(function.pc, function.size))
        self.instructions = retail.body(function)
        self.callees = combined_callees(retail, replacement, function)
        other = replacement.function(symbol)
        self.exits = (AAPCS_RETURN | {f"r{index}" for index in range(result_words)}
                      | retail.observed_on_return(function) | replacement.observed_on_return(other))
        # The register walk gives up on the flags where a caller is reached through a pointer.
        # The image-wide flag walk decides them on its own.
        self.flags_unobserved = (unobserved_after_return(retail, function)
                                 and unobserved_after_return(replacement, other))
        if self.flags_unobserved:
            self.exits -= NZCV
        self.indirect = retail.indirect_calls(function)
        self.flow = analyze(self.instructions, function.pc, exits=self.exits, callees=self.callees,
                            indirect=self.indirect, entries=retail.alternate_entries(function),
                            tables=retail.table_branches(function))
        # A callee entry is compared on the registers the linked callee reads and on the
        # arguments the grading fixture declares for it, whichever is more.
        declared = {}
        for call in calls:
            if not call.indirect and len(retail.symbols.get(call.symbol, ())) == 1:
                declared[retail.symbol_address(call.symbol)] = {
                    index for index, name in enumerate(call.arguments[:8]) if name is not None}
        self.watch = {}
        reached = {target for target in self.indirect.values() if target is not None}
        reached |= {retail.symbol_address(name) for name in pointed}
        for target in sorted(retail.branch_targets(function) | reached):
            if target in retail.functions and not self.start <= target < self.start + self.size:
                reads = retail.summary(target).reads
                self.watch[target] = tuple(index for index in range(8) if index in declared.get(target, ())
                                           or (index < 4 and f"r{index}" in reads))
        # Constants the body compares against: the callee results worth trying.
        self.dictionary = sorted({0, 1} | {value for instruction in self.instructions.values()
                                           if instruction.op in {"cmp", "cmn", "tst", "teq", "sub", "subs", "rsb"}
                                           for operand in instruction.operands if operand.startswith("#")
                                           for value in [immediate(operand)] if value is not None})

    def reads(self, instruction):
        """Registers and flags an instruction reads, and the kind of read."""
        if instruction.op in {"bl", "blx", "blxns"}:
            target = instruction.target if instruction.target is not None else self.indirect.get(instruction.pc)
            callee = self.callees.get(target, OPAQUE)
            pointer = registers(",".join(instruction.operands)) if instruction.target is None else frozenset()
            return (callee.reads - {"lr"}) | pointer | frozenset(CONDITIONS.get(instruction.predicate, "")), "call"
        action = effect(instruction)
        if action is OPAQUE:
            return MACHINE, "opaque"
        if instruction.op in {"b", "cbz", "cbnz", "tbb", "tbh", "bx", "bxns"} or IT.fullmatch(instruction.op):
            return action.reads, "conditional"
        if instruction.op in STORES | {"push", "stm", "stmia", "stmdb"}:
            return action.reads, "store"
        if instruction.op in LOADS | {"pop", "ldm", "ldmia", "ldmdb"}:
            return action.reads, "load"
        return action.reads, "data"

    def live_before(self, pc, mutant=None):
        """Walked liveness before a retail instruction; at the changed site both forms count."""
        live = self.flow.live_in.get(pc, MACHINE)
        if mutant is not None:
            live = live | self.flow.live_out.get(pc, MACHINE) | self.reads(mutant)[0]
        return live


def accumulate(measured, body, site, mutant_instruction, retail, mutant):
    """Fold one case's lockstep comparison into the measurement.  Both outcomes carry traces.

    While the runs execute the same instructions every difference is checked
    against the walk.  After a control divergence the runs are compared again
    from their join: the start of the longest common tail in which every
    difference is walked dead.  Between the divergence and the join the runs
    are not in lockstep (a loop may run a different number of trips), so only
    a decision, call, store or load on a difference counts there.
    """
    step = lockstep(retail.trace, mutant.trace)
    measured.reached += any(entry[0] == site for entry in retail.trace)
    measured.diverged += step.diverged
    known = body.instructions
    if any(pc not in known or known[pc].op.startswith(".") for pc in step.mutant_only) or any(
            pc not in known for _, pc, _ in (*step.prefix, *step.suffix)):
        measured.off_boundary = True
        return step

    def facts(pc, names):
        at_site = mutant_instruction if pc == site else None
        live = body.live_before(pc, at_site) | {"sp"}
        read, kind = body.reads(known[pc])
        if at_site is not None:
            read = read | body.reads(at_site)[0]
        return names & live, read, kind

    pending = {}
    silent = True
    for _, pc, names in step.prefix:
        silent = silent and not names
        measured.differing |= names
        live, read, kind = facts(pc, names)
        for name in list(pending):
            if name not in live:
                # The walk kept it live on some path, yet this run never read it.
                measured.unexercised.add(pending.pop(name))
        for name in live:
            key = (pc - body.start, name)
            measured.live[key] += 1
            if name in read:
                measured.consumers[key] = kind
                pending.pop(name, None)
            else:
                pending.setdefault(name, key)
    join = len(step.suffix)
    while join and not facts(step.suffix[join - 1][1], step.suffix[join - 1][2])[0]:
        join -= 1
    for _, pc, names in step.suffix[:join]:
        silent = False
        measured.transient |= names
        live, read, kind = facts(pc, names)
        for name in live & read:
            if kind != "data":
                measured.live[pc - body.start, name] += 1
                measured.consumers[pc - body.start, name] = kind
    for _, pc, names in step.suffix[join:]:
        silent = silent and not names
        measured.differing |= names
    if step.diverged:
        measured.joins[step.suffix[join][1] - body.start if join < len(step.suffix) else "return"] += 1
    scratch = scratch_difference(retail, mutant, body.result_words)
    measured.exit |= scratch
    measured.differing |= scratch
    measured.transient -= measured.differing
    for name in pending:
        measured.unexercised.add(pending[name])
    for name in scratch & body.exits:
        measured.live["return", name] += 1
        measured.unexercised.add(("return", name))
    if retail.dead_stack != mutant.dead_stack:
        measured.dead_stack += 1
    if retail.path != mutant.path:
        measured.callee_paths += 1
    if silent and not scratch and not step.diverged and retail.path == mutant.path:
        measured.identical += 1
    return step


def decode(retail_image, body, byte, bit, folder):
    """The retail instruction holding a body bit, the mutant's decoding and any encoding the grader rejects."""
    from .survivor_check import decode_mutation

    address = body.start + byte
    instruction = body.instructions.get(address & ~1)
    if instruction is None and address >= body.start + 2:
        instruction = body.instructions.get((address & ~1) - 2)
    if instruction is None or address >= instruction.next or instruction.op.startswith("."):
        return None, None, "the changed byte lies in literal data or undecoded bytes"
    mutant, invalid = decode_mutation(retail_image, body.function, instruction, address, bit,
                                      Path(folder) / "mutated-thumb.bin")
    return instruction, mutant, invalid


def describe(instruction):
    if instruction is None:
        return None
    text = instruction.op + instruction.predicate
    return f"{text} {', '.join(instruction.operands)}".strip()


class Checker:
    """Runs one body's cases on the retail bytes and on mutants of them."""

    def __init__(self, retail_image, replacement_image, symbol, domain, result_words, calls=()):
        from .linked_engine import Machine

        self.image = retail_image
        self.body = Body(retail_image, replacement_image, symbol, result_words, calls, domain.pointed)
        self.domain = domain
        sections = [(address, data) for address, data, _ in retail_image.sections]
        self.range = (self.body.start, self.body.start + self.body.size)
        real = [retail_image.symbol_address(name) for name in domain.real]
        if set(real) - set(self.body.watch):
            raise ValueError(f"{symbol}: a callee the domain keeps real is not called by the body")
        self.machine = Machine(sections, watch=self.body.watch, budget=domain.budget, body=self.range,
                               real=real, dictionary=self.body.dictionary)
        self.cases = []
        self.outcomes = []
        self.rejected = Counter()
        for case in domain.cases(retail_image):
            outcome = self.machine.run(self.body.start, case, trace=True)
            plain = self.machine.run(self.body.start, case)
            if outcome.error:
                self.rejected[outcome.error.split(" at ")[0]] += 1
                continue
            if (observable_difference(plain, outcome, result_words)
                    or scratch_difference(plain, outcome, result_words)):
                raise ValueError(f"{symbol}: tracing changed the retail result of case {case.tag!r}")
            self.cases.append(case)
            self.outcomes.append(outcome)
        if not self.cases:
            raise ValueError(f"{symbol}: no case completes on the retail body")
        self.folder = tempfile.TemporaryDirectory()

    def mutant(self, byte, bit):
        code = bytearray(self.body.code)
        code[byte] ^= 1 << bit
        self.machine.set_patch(self.body.start, bytes(code))

    def kills(self, byte, bit):
        """First case on which the mutant differs observably, without tracing."""
        instruction, mutant, invalid = decode(self.image, self.body, byte, bit, self.folder.name)
        if invalid and instruction is not None and instruction.pc in self.body.flow.reachable:
            return {"gate": invalid}
        self.mutant(byte, bit)
        try:
            for case, expected in zip(self.cases, self.outcomes):
                found = observable_difference(expected, self.machine.run(self.body.start, case),
                                              self.body.result_words)
                if found:
                    return {"case": case.tag, "differs": found}
        finally:
            self.machine.set_patch()
        return None

    def measure(self, byte, bit):
        """Lockstep every case and derive the rule for one substitution."""
        body = self.body
        position = f"{byte}.{bit}"
        instruction, mutant, invalid = decode(self.image, body, byte, bit, self.folder.name)
        row = {"position": position, "byte_offset": byte, "bit": bit,
               "instruction_offset": None if instruction is None else instruction.pc - body.start,
               "retail": describe(instruction), "mutation": describe(mutant)}
        if instruction is None:
            return {**row, "rule": None, "basis": invalid}
        if invalid and instruction.pc in body.flow.reachable:
            return {**row, "rule": None, "basis": f"killed by the encoding gate: {invalid}"}
        if mutant is not None and (mutant.op in {"bxns", "blxns"} or (
                instruction.op == "bx" and mutant.op == "blx" and instruction.operands == mutant.operands)):
            # Unicorn's Secure-only core runs these like the retail form; the argument is about
            # the security state and the old LR, which this checker does not measure.
            return {**row, "rule": None, "basis": "a security-state or link-register transfer form: "
                    "R-BXNS and R-BLXLR are the static checker's rules"}
        site = instruction.pc
        measured = Measurement()
        reaching = []
        self.mutant(byte, bit)
        try:
            results = [self.machine.run(body.start, case, trace=True) for case in self.cases]
        finally:
            self.machine.set_patch()
        for index, (case, expected, result) in enumerate(zip(self.cases, self.outcomes, results)):
            measured.compared += 1
            found = observable_difference(expected, result, body.result_words)
            if found:
                measured.killed += 1
                if measured.witness is None:
                    measured.witness = {"case": case.tag, "differs": found,
                                        "retail_r0": expected.registers[0], "mutant_r0": result.registers[0]}
                continue
            accumulate(measured, body, site, mutant, expected, result)
            if any(entry[0] == site for entry in expected.trace):
                reaching.append(index)
        exact = masked = None
        evidence = {}
        if not measured.killed and measured.reached and not measured.off_boundary:
            if not measured.differing:
                exact, evidence["operands"] = self.operand_facts(byte, bit, site, instruction, mutant, reaching)
            elif measured.consumers and set(measured.consumers.values()) <= {"data", "store"}:
                masked, evidence["reader_checks"] = self.readers_mask(byte, bit, measured, reaching)
        bound = self.domain.bounds.get(position)
        rule, basis = derive_rule(measured, exact=exact, masked=masked, bound=bound)
        return {**row, "rule": rule, "basis": basis, "bound": bound if rule == "R-RANGE" else None,
                "cases": measured.compared, "reached": measured.reached, "killed": measured.killed,
                "witness": measured.witness, "identical_traces": measured.identical,
                "control_divergences": measured.diverged,
                "ever_differing": sorted(measured.differing), "exit_differing": sorted(measured.exit),
                "dead_stack_differs": measured.dead_stack, "callee_paths_differ": measured.callee_paths,
                "joins": {(f"+{pc:#x}" if pc != "return" else pc): count for pc, count in measured.joins.items()},
                "differing_only_before_join": sorted(measured.transient),
                "walked_live": sorted(f"+{pc:#x}:{name}" if pc != "return" else f"return:{name}"
                                      for pc, name in measured.live),
                "readers": {f"+{pc:#x}:{name}": kind for (pc, name), kind in sorted(measured.consumers.items())},
                "unexercised": sorted(f"+{pc:#x}:{name}" if pc != "return" else f"return:{name}"
                                      for pc, name in measured.unexercised),
                "operands_exact": exact, "readers_mask": masked, **evidence}

    # The two analyses below perturb the state at one instruction of a running case.

    def arrival(self, trace, pc, after=0):
        for index in range(after, len(trace)):
            if trace[index][0] == pc:
                return index
        return None

    def perturbed(self, case, index, trace, changes, *, memory=(), mutant=None):
        """Rerun a case, replacing registers or flags before the trace's `index`-th instruction."""
        from .linked_engine import Injection

        pc = trace[index][0]
        occurrence = sum(entry[0] == pc for entry in trace[:index])
        if mutant is not None:
            self.mutant(*mutant)
        try:
            return self.machine.run(self.body.start, case, trace=True,
                                    inject=Injection(pc, occurrence, tuple(changes.items()), memory))
        finally:
            if mutant is not None:
                self.machine.set_patch()

    @staticmethod
    def agree(old, new, first, second):
        """Do two runs agree from the given trace indices on: same states wherever they run the
        same instructions, the same exit state and the same effects?"""
        if (old.error and old.error.split(" at ")[0]) != (new.error and new.error.split(" at ")[0]):
            return False
        if (old.registers, old.apsr, old.masks, old.ram, old.traffic, old.writes, old.calls, old.path) != (
                new.registers, new.apsr, new.masks, new.ram, new.traffic, new.writes, new.calls, new.path):
            return False
        step = lockstep((old.trace or ())[first:], (new.trace or ())[second:])
        return not any(names for _, _, names in (*step.prefix, *step.suffix))

    def visits(self, site, reaching, cases=12):
        """Sampled (case index, trace index) arrivals at the site: first, middle and last per case."""
        chosen = dict.fromkeys(reaching[index * len(reaching) // cases] for index in range(min(cases, len(reaching))))
        result = []
        for index in chosen:
            arrivals = [at for at, entry in enumerate(self.outcomes[index].trace) if entry[0] == site]
            result += [(index, at) for at in sorted({arrivals[0], arrivals[len(arrivals) // 2], arrivals[-1]})]
        return result

    def operand_facts(self, byte, bit, site, instruction, mutant, reaching):
        """Decide whether the two forms agree for every operand that can reach the site.

        First each register and the flags are varied at the site itself.  If
        the forms then still agree, they are the same operation.  Otherwise
        the operands that matter are traced to the instructions that produced
        them, and whatever those consumed is varied there instead: an exact
        fact (a zero a branch implies, bits a shift cleared) survives every
        such variation that still reaches the site, and a range fact does not.
        A word loaded from writable memory is varied like a register.
        """
        random = Random(f"{self.body.symbol}:{byte}.{bit}")
        visits = self.visits(site, reaching)
        essential = []
        tried = 0
        for name in (*(f"r{index}" for index in range(13)), "lr", "flags"):
            for index, at in visits:
                case, trace = self.cases[index], self.outcomes[index].trace
                values = range(16) if name == "flags" else [self.boundary(random) for _ in range(3)]
                for value in values:
                    old = self.perturbed(case, at, trace, {name: value})
                    new = self.perturbed(case, at, trace, {name: value}, mutant=(byte, bit))
                    tried += 1
                    if not self.agree(old, new, at, at):
                        essential.append(name)
                        break
                if name in essential:
                    break
        loads = [form for form in (instruction, mutant)
                 if form is not None and form.op in LOADS | {"pop", "ldm", "ldmia", "ldmdb"}]
        facts = {"site_perturbations": tried, "visits_sampled": len(visits), "essential": essential,
                 "loads_memory": sorted({form.op for form in loads})}
        for index, at in visits if loads else ():
            case, trace = self.cases[index], self.outcomes[index].trace
            for form in loads:
                located = self.loaded_from(form, trace[at])
                if located is None:
                    return False, {**facts, "finding": f"a load the checker cannot place: {describe(form)}"}
                address, size = located
                if address < 0x100000:
                    continue        # flash is immutable
                for data in (bytes(size), bytes([0xff]) * size, bytes([0x80]) * size, random.randbytes(size)):
                    old = self.perturbed(case, at, trace, {}, memory=((address, data),))
                    new = self.perturbed(case, at, trace, {}, memory=((address, data),), mutant=(byte, bit))
                    if not self.agree(old, new, at, at):
                        return False, {**facts, "finding": "the forms agree only for some values of the word "
                                                           "loaded from writable memory"}
        if not essential:
            return True, {**facts, "finding": "the forms agree on every perturbed state at the site"}

        # Where does each essential operand come from, at each sampled visit?
        plans = {}
        values = {}
        for index, at in visits:
            trace = self.outcomes[index].trace
            plan = plans[index, at] = {}
            for name in essential:
                wanted = NZCV if name == "flags" else {name}
                producer = None
                for earlier in range(at - 1, -1, -1):
                    step = self.body.instructions[trace[earlier][0]]
                    if step.op in {"bl", "blx", "blxns"}:
                        written = frozenset(("r0", "r1", "r2", "r3", "r12", "lr")) | NZCV
                    else:
                        written = effect(step).writes
                    if written & wanted:
                        producer = earlier
                        break
                if producer is None:
                    targets = [(0, name, None)]                     # set by the caller
                elif self.body.instructions[trace[producer][0]].op in {"bl", "blx", "blxns"}:
                    targets = [(producer + 1, name, None)]          # left by a callee
                else:
                    step = self.body.instructions[trace[producer][0]]
                    if step.op in LOADS | {"pop", "ldm", "ldmia", "ldmdb"}:
                        located = self.loaded_from(step, trace[producer])
                        if located is None:
                            return False, {**facts, "finding": f"{name} comes from a load the checker cannot place: "
                                           f"+{step.pc - self.body.start:#x} {describe(step)}"}
                        targets = [] if located[0] < 0x100000 else [(producer, None, located)]
                    else:
                        consumed = effect(step).reads
                        targets = [(producer, operand, None) for operand in sorted(consumed & (GENERAL | {"lr"}))]
                        if consumed & NZCV:
                            targets.append((producer, "flags", None))
                for at_step, operand, memory in targets:
                    key = (operand, memory and memory[0])
                    # Vary a register where the first producer consumes it, so later producers see the same value.
                    if key not in plan or plan[key][0] > at_step:
                        plan[key] = (at_step, operand, memory)
                    if operand is not None:
                        seen = (trace[at_step][16] >> 28 if operand == "flags"
                                else trace[at_step][1 + STATE_NAMES.index(operand)])
                        values.setdefault((trace[at_step][0] - self.body.start, operand), set()).add(seen)
        varied = Counter()
        reached = 0
        thorough = set(list(plans)[:6])
        for (index, at), plan in plans.items():
            case, trace = self.cases[index], self.outcomes[index].trace
            for at_step, operand, memory in plan.values():
                inherited = at_step == 0 or self.body.instructions[trace[at_step - 1][0]].op in {"bl", "blx", "blxns"}
                if (operand is not None and not inherited
                        and len(values[trace[at_step][0] - self.body.start, operand]) == 1):
                    continue    # one value at every visit: an exact fact of its own at this depth
                if operand == "flags":
                    trials = list(range(16))
                elif memory is not None:
                    trials = [bytes(memory[1]), bytes([0xff]) * memory[1], bytes([0x80]) * memory[1],
                              *(random.randbytes(memory[1]) for _ in range(5))]
                else:
                    # Small values in full (shift counts, indices, lengths), then the 32-bit edges.
                    trials = [*range(66), 0x7f, 0x80, 0xff, 0x100, 0x7fff, 0x8000, 0xffff, 0x10000, 0x7fffffff,
                              0x80000000, 0xfffffffe, 0xffffffff, *(self.boundary(random) for _ in range(6))]
                    if (index, at) not in thorough:
                        trials = trials[66:]
                for trial in trials:
                    if memory is not None:
                        changes, patch = {}, ((memory[0], trial),)
                        label = f"memory@+{trace[at_step][0] - self.body.start:#x}"
                    else:
                        changes, patch = {operand: trial}, ()
                        label = f"{operand}@+{trace[at_step][0] - self.body.start:#x}"
                    old = self.perturbed(case, at_step, trace, changes, memory=patch)
                    new = self.perturbed(case, at_step, trace, changes, memory=patch, mutant=(byte, bit))
                    varied[label] += 1
                    again = self.arrival(old.trace, site, at_step) if old.trace else None
                    other = self.arrival(new.trace, site, at_step) if new.trace else None
                    if again is None and other is None:
                        continue
                    reached += 1
                    if again is None or other is None or not self.agree(old, new, again, other):
                        return False, {**facts, "varied": dict(varied), "varied_runs_reaching_site": reached,
                                       "finding": f"the forms disagree when {label} varies: "
                                                  "they agree only over a range of that operand"}
        return True, {**facts, "varied": dict(varied), "varied_runs_reaching_site": reached,
                      "finding": "the forms agree for every varied producer operand that still reaches the site"}

    def loaded_from(self, instruction, state):
        """Address and size of a simple load, from the registers before it; None when not modeled."""
        size = {"ldr": 4, "ldrh": 2, "ldrsh": 2, "ldrb": 1, "ldrsb": 1}.get(instruction.op)
        if size is None or len(instruction.operands) < 2:
            return None
        if instruction.literal is not None:
            return instruction.literal, size
        location = instruction.operands[1]
        if not location.startswith("["):
            return None
        inside = [part.strip() for part in location.strip("[]!").split(",")]
        base = inside[0]
        if base == "pc":
            address = (instruction.pc + 4) & -4
        elif base in STATE_NAMES:
            address = state[1 + STATE_NAMES.index(base)]
        else:
            return None
        if location.endswith("]") and len(instruction.operands) > 2:
            return address, size            # post-indexed: the base itself
        for part in inside[1:]:
            if part.startswith("#"):
                address += int(part[1:], 0)
            elif part in STATE_NAMES and len(inside) == 2:
                address += state[1 + STATE_NAMES.index(part)]
            else:
                return None
        return address & 0xffffffff, size

    def readers_mask(self, byte, bit, measured, reaching):
        """Check that each reader of a differing register discards the bits that differ."""
        random = Random(f"{self.body.symbol}:{byte}.{bit}:readers")
        checked = Counter()
        self.mutant(byte, bit)
        try:
            traced = {index: self.machine.run(self.body.start, self.cases[index], trace=True)
                      for index in reaching[::max(1, len(reaching) // 16)][:16]}
        finally:
            self.machine.set_patch()
        for index, result in traced.items():
            case, trace = self.cases[index], self.outcomes[index].trace
            step = lockstep(trace, result.trace)
            for at, pc, names in (*step.prefix, *step.suffix):
                for name in names:
                    if (pc - self.body.start, name) not in measured.consumers:
                        continue
                    instruction = self.body.instructions[pc]
                    slot = 1 + STATE_NAMES.index(name)
                    # Tail entries are aligned from the ends of the two traces.
                    other = result.trace[at + len(result.trace) - len(trace) if at >= len(step.prefix) else at]
                    old, new = trace[at][slot], other[slot]
                    width = STORE_WIDTH.get(instruction.op)
                    if instruction.op.startswith("str") and instruction.operands and instruction.operands[0] == name:
                        if width is None or (old ^ new) & ((1 << width) - 1):
                            return False, {"reader": f"+{pc - self.body.start:#x} {describe(instruction)}",
                                           "finding": "the store keeps differing bits"}
                        checked[f"+{pc - self.body.start:#x}"] += 1
                        continue
                    others = sorted((effect(instruction).reads & GENERAL) - {name})
                    for _ in range(8):
                        changes = {operand: self.boundary(random) for operand in others}
                        first = self.perturbed(case, at, trace, {**changes, name: old})
                        second = self.perturbed(case, at, trace, {**changes, name: new})
                        if min(len(first.trace or ()), len(second.trace or ())) <= at + 1:
                            continue
                        left, right = list(first.trace[at + 1]), list(second.trace[at + 1])
                        left[slot] = right[slot] = 0
                        if left != right:
                            return False, {"reader": f"+{pc - self.body.start:#x} {describe(instruction)}",
                                           "finding": "the reader's result depends on the differing bits"}
                        checked[f"+{pc - self.body.start:#x}"] += 1
        return bool(checked), {"checked": dict(checked)}

    @staticmethod
    def boundary(random):
        from .linked_engine import boundary
        return boundary(random)


_CHECKER = None


def _start(retail, replacement, retail_map, replacement_map, symbol):
    global _CHECKER
    from .accessors import ACCESSORS
    from .linked_domains import DOMAINS
    from .thumb_image import Image

    _CHECKER = Checker(Image(retail, link_map=retail_map), Image(replacement, link_map=replacement_map), symbol,
                       DOMAINS[symbol], ACCESSORS[symbol].result_words, ACCESSORS[symbol].calls)


def _kills(position):
    return position, _CHECKER.kills(*position)


def _measure(position):
    return _CHECKER.measure(*position)


def check_body(pinned, retail, replacement, retail_map, replacement_map, symbol, survivors, jobs):
    """Negative-control every bit of the body, then label its survivors."""
    from .accessors import ACCESSORS
    from .linked_domains import DOMAINS
    from .objects import DRIVER, read_member
    from .pilot import bind, code_for
    from .thumb_image import Image

    spec = ACCESSORS[symbol]
    control = Image(retail, link_map=retail_map)
    function = control.function(symbol)
    archive, relocations = code_for(read_member(pinned[DRIVER], spec.member), symbol)
    targets = {}
    for offset, kind, name in relocations:
        if kind == 2:
            targets[name] = int.from_bytes(control.bytes_at(function.pc + offset, 4), "little")
        else:
            targets[name] = control.symbol_address(name)
    linked = bytes(control.bytes_at(function.pc, function.size))
    if linked != bind(archive, relocations, function.pc, targets):
        raise ValueError(f"linked control body does not match the pinned archive for {symbol}")
    survivors = sorted({(site["byte_offset"], site["bit"]) for site in survivors})
    everything = [(byte, bit) for byte in range(len(linked)) for bit in range(8)]
    arguments = (retail, replacement, retail_map, replacement_map, symbol)
    with ProcessPoolExecutor(max_workers=jobs, initializer=_start, initargs=arguments) as pool:
        kills = dict(pool.map(_kills, everything, chunksize=8))
        rows = list(pool.map(_measure, survivors))
    probe = Checker(control, Image(replacement, link_map=replacement_map), symbol, DOMAINS[symbol],
                    spec.result_words, spec.calls)
    caught = [position for position in everything if position not in set(survivors)]
    missed = [position for position in caught if kills[position] is None]
    labelled = []
    if missed:
        with ProcessPoolExecutor(max_workers=jobs, initializer=_start, initargs=arguments) as pool:
            labelled = [row for row in pool.map(_measure, missed)]
    domain = DOMAINS[symbol]
    return {
        "body": symbol, "retail_start": function.pc, "size": len(linked),
        "linked_bytes_match_archive": True,
        "cases": len(probe.cases), "cases_rejected_by_retail": dict(probe.rejected),
        "case_kinds": dict(Counter(case.tag.split(":")[0] for case in probe.cases)),
        "watched_callees": {f"{address:#x}": [f"r{index}" if index < 4 else f"stack{index - 4}" for index in reads]
                            for address, reads in probe.body.watch.items()},
        "observed_on_return": sorted(probe.body.exits),
        "flags_unobserved_after_return": probe.body.flags_unobserved,
        "unknown_control_flow": probe.body.flow.unknown_flow,
        "scope": list(domain.scope),
        "negative_control": {
            "positions": len(everything), "grader_caught": len(caught),
            "killed_here": len(caught) - len(missed),
            "killed_by_encoding_gate": sum(1 for position in caught if (kills[position] or {}).get("gate")),
            "grader_caught_but_alive_here": [
                {"position": row["position"], "retail": row["retail"], "mutation": row["mutation"],
                 "would_be_rule": row["rule"], "basis": row["basis"]} for row in labelled],
            "survivors_killed_here": [f"{byte}.{bit}" for byte, bit in survivors if kills[byte, bit] is not None],
        },
        "positions": rows,
    }


def main():
    from .accessors import ACCESSORS
    from .linked_domains import DOMAINS
    from .objects import archives, digest

    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--sdk", required=True, type=Path)
    parser.add_argument("--retail", required=True, type=Path, help="linked control ELF")
    parser.add_argument("--replacement", required=True, type=Path, help="linked reconstructed ELF")
    parser.add_argument("--retail-map", type=Path)
    parser.add_argument("--replacement-map", type=Path)
    parser.add_argument("--survivors-dir", required=True, type=Path,
                        help="private survivor lists from grade-accessors, one per symbol")
    parser.add_argument("--jobs", type=int, default=4)
    parser.add_argument("symbols", nargs="+")
    args = parser.parse_args()
    unknown = sorted(set(args.symbols) - (set(ACCESSORS) & set(DOMAINS)))
    if unknown:
        parser.error("no accessor record or linked domain for " + ", ".join(unknown))
    pinned = archives(args.sdk)
    subjects = {}
    for symbol in args.symbols:
        survivors = json.loads((args.survivors_dir / f"{symbol}.json").read_text())
        subjects[symbol] = check_body(pinned, args.retail, args.replacement, args.retail_map, args.replacement_map,
                                      symbol, survivors, args.jobs)
        control = subjects[symbol]["negative_control"]
        print(f"{symbol}: {subjects[symbol]['cases']} cases; killed {control['killed_here']} of "
              f"{control['grader_caught']} grader-caught positions; "
              f"{sum(1 for row in subjects[symbol]['positions'] if row['rule'])} of "
              f"{len(subjects[symbol]['positions'])} survivors labelled", file=sys.stderr, flush=True)
    print(json.dumps({"retail_sha256": digest(args.retail), "replacement_sha256": digest(args.replacement),
                      "retail_map_sha256": args.retail_map and digest(args.retail_map),
                      "replacement_map_sha256": args.replacement_map and digest(args.replacement_map),
                      "subjects": subjects}, indent=2))


if __name__ == "__main__":
    main()
