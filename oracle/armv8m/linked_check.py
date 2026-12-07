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

from .thumb_flags import closure, unobserved_after_return
from .thumb_flow import (CONDITIONS, GENERAL, IT, LOADS, MACHINE, NZCV, OPAQUE, STORES, Effect, effect, immediate,
                         is_return, registers)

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


# The ordered logs of a run, and `order`: which log each effect went to, in the order they happened.
EFFECTS = (("memory traffic", "writes"), ("peripheral traffic", "traffic"), ("calls", "calls"))


def extends(short, long):
    """Is one ordered log the start of the other?"""
    return len(short) <= len(long) and long[:len(short)] == short


def observable_difference(retail, mutant, result_words, early=None):
    """What a caller following the AAPCS, the memory or the devices can see differ at exit.

    A retail run that does not return (a failed assertion loops in the linked
    image) is cut at the instruction budget.  It has no exit state, and two
    cut runs stop at unrelated points, so its effects are compared as
    sequences: `mutant` ran for twice the budget and must repeat every effect
    of retail in order, and `early`, the mutant after half the budget, must
    have done nothing retail does not do.  A mutant more than twice as fast
    or as slow as retail fails that, and counts as different.  An effect the
    mutant adds later than half the budget into its run, after everything
    retail did, is not seen.
    """
    found = []
    if retail.error == "budget":
        if mutant.error != "budget":
            return [f"completion ({mutant.error or 'returns'})"]
        for name, log in (*EFFECTS, ("order of effects", "order")):
            if not extends(getattr(retail, log), getattr(mutant, log)) or (
                    early is not None and not extends(getattr(early, log), getattr(retail, log))):
                found.append(name)
        # Effects out of order usually show in a log of their own as well.
        return found[:-1] if len(found) > 1 and found[-1] == "order of effects" else found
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
    if retail.order != mutant.order and not {"memory traffic", "peripheral traffic", "calls"} & set(found):
        found.append("order of effects")         # the same stores, device accesses and calls, interleaved differently
    return found


def scratch_difference(retail, mutant, result_words):
    """Exit state that differs but that the AAPCS leaves to the callee; a cut run has none."""
    if retail.error:
        return frozenset()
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
    unaligned: int = 0                                # non-returning cases whose runs could not be put in step
    differing: set = field(default_factory=set)       # registers and flags that differ in lockstep or at exit
    live: Counter = field(default_factory=Counter)    # (offset or "return", name): walked live while differing
    consumers: dict = field(default_factory=dict)     # (instruction offset, name) -> kind of read
    unexercised: set = field(default_factory=set)     # walked live, but no case reads it before it dies
    exit: set = field(default_factory=set)
    dead_stack: int = 0
    callee_paths: int = 0                             # cases where code outside the body ran a different path
    joins: Counter = field(default_factory=Counter)   # instruction offset (or "return") where diverged runs rejoin
    transient: set = field(default_factory=set)       # names that differ between a divergence and its join
    settled: set = field(default_factory=set)         # names that differ anywhere else: before, after, or at exit
    revealed: set = field(default_factory=set)        # names that differ, dead, in agreeing runs with varied operands
    # What each run did on its own between a divergence and the join:
    decisions: dict = field(default_factory=dict)     # (side, offset, occurrence) -> offsets it went to next
    examples: dict = field(default_factory=dict)      # the same key -> [(case index, trace index, shared start)]
    one_sided: Counter = field(default_factory=Counter)   # (side, offset, kind): calls, stores and loads there
    returns: dict = field(default_factory=dict)       # (offset left from, offset come back to): only the mutant does
    dependent: list = field(default_factory=list)     # decisions there whose outcome rests on the domain
    zero_divides: Counter = field(default_factory=Counter)   # (side, offset): a divide by zero only that run does
    parted: list = field(default_factory=list)        # returning cases whose runs took different paths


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
    if measured.unaligned:
        return None, "a run that does not return could not be put in step with retail after the runs part"
    if measured.callee_paths:
        if bound:
            return "R-RANGE", "a callee takes a different path, and the result agrees on the stated domain"
        return None, "a callee takes a different path, so it reads a difference: needs a stated bound"
    if measured.returns:
        if bound:
            return "R-RANGE", ("a callee returns into the body where retail's does not, so the return address "
                               "is read; the result agrees on the stated domain")
        return None, ("a callee returns into the body where retail's does not, so the return address is read: "
                      "R-RANGE needs a stated bound")
    if measured.dependent:
        if bound:
            return "R-RANGE", ("a decision that only one run takes, or that the substitution changes, rests on "
                               "an input that changes the result when varied; the result agrees on the stated "
                               "domain")
        return None, ("a decision that only one run takes, or that the substitution changes, rests on an input "
                      "that changes the result when varied, or that could not be varied: R-RANGE needs a stated "
                      "bound")
    if measured.zero_divides:
        if bound:
            return "R-RANGE", ("one run divides by zero where the other does not divide, which gives 0 only with "
                               "the division trap off; the result agrees on the stated domain")
        return None, ("one run divides by zero where the other does not divide, which gives 0 only with the "
                      "division trap off (CCR.DIV_0_TRP): R-RANGE needs a stated bound")
    names = measured.differing
    where = "where the runs are in lockstep" if measured.diverged else "at any instruction"
    flags = sorted(names & set(FLAG_NAMES))
    changed = sorted(names - set(FLAG_NAMES))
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
    if exact is False:
        # What differs on the cases may be dead, and still the rest agrees only for some operands.
        only = f"only {', '.join(changed + flags)} differ{'s' if len(names) == 1 else ''} on the cases"
        if bound:
            return "R-RANGE", f"{only}; the forms agree in everything else only over the stated operand range"
        return None, (f"{only}, but the forms agree in everything else only over a range of operands: "
                      "R-RANGE needs a stated bound")
    if not measured.live:
        if exact is not True:
            return None, f"{', '.join(changed + flags)} differ and the walk finds no reader, but the operand " \
                         "analysis is missing"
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
        if closure(retail)["holds"] and closure(replacement)["holds"]:
            # No function in either image reads a flag before writing it, so no callee of this
            # body reads the flags it is called with, whatever else an unsummarized callee reads.
            for instruction in self.instructions.values():
                leaves = instruction.op == "b" and instruction.target not in self.instructions
                if instruction.target is not None and (instruction.op in {"bl", "blx"} or leaves):
                    known = self.callees.get(instruction.target, OPAQUE)
                    self.callees[instruction.target] = Effect(known.reads - NZCV, known.writes)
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


def leaves_body(body, instruction):
    """An instruction that hands control to code outside the body."""
    if instruction.op in {"bl", "blx", "blxns", "bx", "bxns"} or is_return(instruction):
        return True
    return instruction.op == "b" and instruction.target is not None and instruction.target not in body.instructions


def decides_on(instruction):
    """Registers and flags that choose where control goes after an instruction; empty when nothing does.

    A conditional branch, an IT instruction, a compare-and-branch, a table
    branch, and a call or jump through a register other than LR.
    """
    op = instruction.op
    if IT.fullmatch(op) or op in {"cbz", "cbnz", "tbb", "tbh"} or (op == "b" and instruction.predicate):
        return effect(instruction).reads & (GENERAL | NZCV)
    if op in {"bx", "blx", "bxns", "blxns"} and instruction.target is None and instruction.operands != ("lr",):
        return (registers(",".join(instruction.operands)) & GENERAL) | frozenset(
            CONDITIONS.get(instruction.predicate, ""))
    return frozenset()


def divides_by_zero(instruction, state):
    """Does this instruction, run from this trace state, divide by zero?"""
    if instruction is None or instruction.op not in {"udiv", "sdiv"} or not instruction.operands:
        return False
    divisor = instruction.operands[-1]
    return divisor in STATE_NAMES and state[1 + STATE_NAMES.index(divisor)] == 0


def strays(body, site, mutant_instruction, trace):
    """Out-of-body transfers of one run that do not come back where they should: (from, to) offsets.

    A call comes back to the next instruction and a return or tail transfer does not come back.
    Anything else means the code outside returned through a different address.
    """
    found = []
    for index, entry in enumerate(trace):
        instruction = mutant_instruction if (mutant_instruction is not None and entry[0] == site) else (
            body.instructions.get(entry[0]))
        if instruction is None or not leaves_body(body, instruction):
            continue
        call = instruction.op in {"bl", "blx", "blxns"}
        actual = trace[index + 1][0] if index + 1 < len(trace) else None
        if actual == (instruction.next if call else None) or (actual is None and call):
            continue
        if instruction.predicate and actual == instruction.next:
            continue                             # a conditional transfer that was not taken
        found.append((entry[0] - body.start, None if actual is None else actual - body.start))
    return found


def align_cut(retail, mutant, window=256):
    """Length to cut a non-returning mutant trace to, so that both traces end alike; None if there is none.

    The runs stop at unrelated points and the mutant ran for longer.  Past
    the shared start, this looks for the earliest pair of positions from
    which the rest of the retail trace is repeated by the mutant.
    """
    shared = 0
    limit = min(len(retail), len(mutant))
    while shared < limit and retail[shared][0] == mutant[shared][0]:
        shared += 1
    if shared == len(retail):
        return shared
    for total in range(2 * window + 1):
        for ahead in range(max(0, total - window), min(total, window) + 1):
            first, second = shared + ahead, shared + total - ahead
            rest = len(retail) - first
            if rest > 0 and second + rest <= len(mutant) and all(
                    retail[first + step][0] == mutant[second + step][0] for step in range(rest)):
                return second + rest
    return None


def accumulate(measured, body, site, mutant_instruction, retail, mutant, index=0, early=None):
    """Fold one case's lockstep comparison into the measurement.  Both outcomes carry traces.

    While the runs execute the same instructions every difference is checked
    against the walk.  After a control divergence the runs are compared again
    from their join: the start of the longest common tail in which every
    difference is walked dead.  Between the divergence and the join the runs
    are not in lockstep (a loop may run a different number of trips), so each
    run's stretch is examined on its own: every decision with where it went,
    every call, store and load, and every transfer out of the body with
    where it came back.  `index` identifies the case for later analysis.

    A retail run that does not return has no exit state.  Its mutant ran for
    longer (see `observable_difference`), and its trace is cut where it has
    repeated the rest of retail's.
    """
    cut = retail.error == "budget"
    retail_trace, mutant_trace = retail.trace, mutant.trace
    measured.reached += any(entry[0] == site for entry in retail_trace)
    if cut:
        keep = align_cut(retail_trace, mutant_trace)
        if keep is None:
            measured.unaligned += 1
            return None
        mutant_trace = mutant_trace[:keep]
    step = lockstep(retail_trace, mutant_trace)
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

    def aligned(entries):
        """Check every difference at instructions both runs execute against the walk."""
        for _, pc, names in entries:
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

    aligned(step.prefix)
    for _, _, names in step.prefix:
        silent = silent and not names
        measured.settled |= names
    join = len(step.suffix)
    while join and not facts(step.suffix[join - 1][1], step.suffix[join - 1][2])[0]:
        join -= 1
    # The common tail before the join is aligned code like the start: a difference read there is read.
    aligned(step.suffix[:join])
    for _, _, names in step.suffix[:join]:
        silent = False
        measured.transient |= names
    for _, _, names in step.suffix[join:]:
        silent = silent and not names
        measured.differing |= names
        measured.settled |= names
    if step.diverged:
        end = "cut" if cut else "return"
        measured.joins[step.suffix[join][1] - body.start if join < len(step.suffix) else end] += 1
        tail = len(step.suffix) - join
        for side, trace in (("retail", retail_trace), ("mutant", mutant_trace)):
            seen = Counter()
            for at in range(len(step.prefix), len(trace) - tail):
                pc = trace[at][0]
                instruction = mutant_instruction if (side == "mutant" and pc == site) else known.get(pc)
                if instruction is None:
                    measured.off_boundary = True
                    continue
                key = (side, pc - body.start, seen[pc])
                seen[pc] += 1
                if decides_on(instruction):
                    following = trace[at + 1][0] - body.start if at + 1 < len(trace) else "end"
                    measured.decisions.setdefault(key, set()).add(following)
                    # A cut run is not varied: its inputs are examined on the cases that return.
                    if len(measured.examples.setdefault(key, [])) < 400 and not cut:
                        measured.examples[key].append((index, at, len(step.prefix)))
                kind = body.reads(instruction)[1]
                if kind in ("call", "store", "load", "opaque"):
                    measured.one_sided[side, pc - body.start, kind] += 1
                if divides_by_zero(instruction, trace[at]):
                    measured.zero_divides[side, pc - body.start] += 1
        if not cut:
            measured.parted.append(index)
    if {"udiv", "sdiv"} & {known[site].op, getattr(mutant_instruction, "op", None)}:
        # The changed instruction itself: one form divides by zero and the other does not.
        for (_, pc, _), before, after in zip(step.prefix, retail_trace, mutant_trace):
            if pc == site and divides_by_zero(known[pc], before) != divides_by_zero(mutant_instruction, after):
                side = "mutant" if divides_by_zero(mutant_instruction, after) else "retail"
                measured.zero_divides[side, pc - body.start] += 1
    expected = strays(body, site, None, retail_trace)
    for stray in strays(body, site, mutant_instruction, mutant_trace):
        if stray in expected:
            expected.remove(stray)
        else:
            measured.returns[stray] = measured.returns.get(stray, 0) + 1
    scratch = scratch_difference(retail, mutant, body.result_words)
    measured.exit |= scratch
    measured.differing |= scratch
    measured.settled |= scratch
    for name in pending:
        measured.unexercised.add(pending[name])
    for name in scratch & body.exits:
        measured.live["return", name] += 1
        measured.unexercised.add(("return", name))
    if cut:
        same_path = extends(retail.path, mutant.path) and (early is None or extends(early.path, retail.path))
    else:
        same_path = retail.path == mutant.path
        if retail.dead_stack != mutant.dead_stack:
            measured.dead_stack += 1
    if not same_path:
        measured.callee_paths += 1
    if silent and not scratch and not step.diverged and same_path:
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
            if outcome.error == "budget":
                # A run that is only slow would make every mutant look different: it is left out.
                # One that is still running after twice the budget counts as not returning.
                if self.machine.run(self.body.start, case, budget=2 * domain.budget).error != "budget":
                    self.rejected["budget (returns later)"] += 1
                    continue
                same = all(getattr(plain, log) == getattr(outcome, log)
                           for log in ("writes", "traffic", "calls", "order"))
            elif outcome.error:
                # A fault means the case is not an entry state the firmware can be in.
                self.rejected[outcome.error.split(" at ")[0]] += 1
                continue
            else:
                same = not (observable_difference(plain, outcome, result_words)
                            or scratch_difference(plain, outcome, result_words))
            if not same or plain.error != outcome.error:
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

    def run_mutant(self, index, *, trace=False):
        """Run the patched body on one case: (outcome, early outcome or None).

        Where retail does not return the mutant runs for twice the budget, and
        once more for half of it; see `observable_difference`.
        """
        case, start, budget = self.cases[index], self.body.start, self.domain.budget
        if self.outcomes[index].error:
            return (self.machine.run(start, case, trace=trace, budget=2 * budget),
                    self.machine.run(start, case, trace=trace, budget=budget // 2))
        return self.machine.run(start, case, trace=trace), None

    def kills(self, byte, bit):
        """First case on which the mutant differs observably, without tracing."""
        instruction, mutant, invalid = decode(self.image, self.body, byte, bit, self.folder.name)
        if invalid and instruction is not None and instruction.pc in self.body.flow.reachable:
            return {"gate": invalid}
        self.mutant(byte, bit)
        try:
            for index, (case, expected) in enumerate(zip(self.cases, self.outcomes)):
                result, early = self.run_mutant(index)
                found = observable_difference(expected, result, self.body.result_words, early)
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
            pairs = [self.run_mutant(index, trace=True) for index in range(len(self.cases))]
        finally:
            self.machine.set_patch()
        results = [result for result, _ in pairs]
        for index, (case, expected, (result, early)) in enumerate(zip(self.cases, self.outcomes, pairs)):
            measured.compared += 1
            found = observable_difference(expected, result, body.result_words, early)
            if found:
                measured.killed += 1
                if measured.witness is None:
                    measured.witness = {"case": case.tag, "differs": found,
                                        "retail_r0": expected.registers[0], "mutant_r0": result.registers[0]}
                continue
            accumulate(measured, body, site, mutant, expected, result, index, early)
            # The analyses that vary a running case use the cases that return.
            if not expected.error and any(entry[0] == site for entry in expected.trace):
                reaching.append(index)
        exact = masked = None
        evidence = {}
        if not (measured.killed or measured.off_boundary or measured.unaligned) and measured.reached:
            if measured.decisions:
                evidence["decisions"] = self.lone_decisions(byte, bit, site, mutant, measured, results)
            changed = decides_on(instruction) | (decides_on(mutant) if mutant is not None else frozenset())
            if changed and reaching:
                evidence["changed_decision"] = self.changed_decision(byte, bit, site, mutant, changed, measured,
                                                                     reaching, results)
            if not reaching:
                evidence["operands"] = {"finding": "the site is reached only in runs that do not return"}
            else:
                # Whatever differs on the cases, the rest may agree only for some operands.
                exact, evidence["operands"] = self.operand_facts(byte, bit, site, instruction, mutant, reaching,
                                                                 measured)
                if exact:
                    # Dead differences that other operands bring out belong to the label as well.
                    evidence["operands"]["also_differing_when_varied"] = sorted(measured.revealed - measured.differing)
                    measured.differing |= measured.revealed
                if measured.consumers and set(measured.consumers.values()) <= {"data", "store"}:
                    masked, evidence["reader_checks"] = self.readers_mask(byte, bit, measured, reaching)
        bound = self.domain.bounds.get(position)
        rule, basis = derive_rule(measured, exact=exact, masked=masked, bound=bound)
        return {**row, "rule": rule, "basis": basis, "bound": bound if rule == "R-RANGE" else None,
                "cases": measured.compared, "reached": measured.reached, "killed": measured.killed,
                "witness": measured.witness, "identical_traces": measured.identical,
                "control_divergences": measured.diverged, "cut_runs_not_put_in_step": measured.unaligned,
                "ever_differing": sorted(measured.differing), "exit_differing": sorted(measured.exit),
                "dead_stack_differs": measured.dead_stack, "callee_paths_differ": measured.callee_paths,
                "joins": {(pc if isinstance(pc, str) else f"+{pc:#x}"): count
                          for pc, count in measured.joins.items()},
                "differing_only_before_join": sorted(measured.transient - measured.settled),
                "effects_before_join": {f"{side} +{offset:#x} {kind}": count
                                        for (side, offset, kind), count in sorted(measured.one_sided.items())},
                "divides_by_zero_in_one_run": {f"{side} +{offset:#x}": count for (side, offset), count
                                               in sorted(measured.zero_divides.items())},
                "returns_elsewhere": {f"+{left:#x} -> " + ("no return" if back is None else f"+{back:#x}"): count
                                      for (left, back), count in measured.returns.items()},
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

    def instruction_at(self, pc, site, mutant):
        """The instruction a run executes at `pc`; the mutant's form at the site when `mutant` is given."""
        return mutant if (mutant is not None and pc == site) else self.body.instructions.get(pc)

    def roots(self, trace, at, names, site, mutant):
        """The inputs behind the named registers and flags before the trace's `at`-th instruction.

        Follows each value back through the instructions that produced it to
        where it entered the run: the entry state, what a transfer out of the
        body left behind, or a word loaded from writable memory.  Constants
        and flash contents are not inputs.  None when a producer is not modeled.
        """
        found, seen = [], set()
        pending = [(at, name) for name in sorted(names)]
        while pending:
            index, name = pending.pop()
            if (index, name) in seen:
                continue
            seen.add((index, name))
            if len(seen) > 400:
                return None
            for earlier in range(index - 1, -1, -1):
                pc = trace[earlier][0]
                step = self.instruction_at(pc, site, mutant)
                if step is None:
                    return None
                if leaves_body(self.body, step):
                    if name in ("r0", "r1", "r2", "r3", "r12", "lr", "N", "Z", "C", "V"):
                        occurrence = sum(entry[0] == pc for entry in trace[:earlier])
                        found.append(("after", pc, occurrence, "flags" if name in NZCV else name))
                        break
                    continue
                action = effect(step)
                if action is OPAQUE:
                    return None
                if name not in action.writes:
                    continue
                if step.op in LOADS | {"pop", "ldm", "ldmia", "ldmdb"}:
                    located = self.loaded_from(step, trace[earlier])
                    if located is None or step.operands[0] != name or earlier + 1 >= len(trace):
                        return None
                    if located[0] >= 0x100000:
                        found.append(("memory", *located, earlier, name))
                else:
                    pending.extend((earlier, operand) for operand in action.reads if operand in GENERAL | NZCV | {"lr"})
                break
            else:
                found.append(("entry", "flags" if name in NZCV else name))
        return sorted(set(found), key=repr)

    LONE_DECISIONS = 64
    EXAMPLES = 12            # cases varied per decision, spread evenly over those that take it

    @staticmethod
    def spread(items, count):
        """Up to `count` of the items, evenly spaced."""
        return list(dict.fromkeys(items[position * len(items) // count] for position in range(min(count, len(items)))))

    def lone_decisions(self, byte, bit, site, mutant, measured, results):
        """Examine the decisions a run takes on its own between a divergence and the join.

        Each is traced to the inputs behind it, and those are varied in both
        runs: the entry state, what the code outside the body left (whether or
        not the domain keeps that callee linked), or the loaded word.  If the
        runs then differ observably, the agreement rests on the domain and is
        recorded as such.  So is a decision whose inputs could not be traced
        or varied, and any decision past the number examined.
        """
        values = self.variation_values(byte, bit)
        report = {}
        keys = sorted(measured.decisions, key=repr)
        for key in keys[:self.LONE_DECISIONS]:
            side, offset, occurrence = key
            name = f"{side} +{offset:#x} #{occurrence}"
            went = sorted(f"+{target:#x}" if target != "end" else target for target in measured.decisions[key])
            found = self.vary_inputs(side, self.spread(measured.examples[key], self.EXAMPLES), byte, bit, site,
                                     mutant, results, values)
            report[name] = {"outcomes": went, **found}
            if "depends" in found:
                measured.dependent.append({"decision": name, **found["depends"]})
        if len(keys) > self.LONE_DECISIONS:
            reason = f"{len(keys) - self.LONE_DECISIONS} more decisions were not examined"
            report["not examined"] = {"finding": reason}
            measured.dependent.append({"decision": "not examined", "reason": reason})
        return report

    def variation_values(self, byte, bit):
        """Values to give a varied input: the body's compare constants and their surroundings, and the edges."""
        random = Random(f"{self.body.symbol}:{byte}.{bit}:decisions")
        values = [*self.body.dictionary, *(value + delta for value in self.body.dictionary for delta in (-1, 1)),
                  0, 1, 2, 3, 0x7f, 0x80, 0xff, 0x80000000, 0xffffffff, *(self.boundary(random) for _ in range(6))]
        return list(dict.fromkeys(value & 0xffffffff for value in values))

    def changed_decision(self, byte, bit, site, mutant, names, measured, reaching, results):
        """Vary the inputs of the changed instruction itself where either form of it is a decision.

        The two forms may decide on different registers or conditions, and the
        cases may only show the combinations on which they happen to agree.
        Cases whose runs parted and cases whose runs did not are both used.
        """
        parted = [index for index in measured.parted if index in set(reaching)]
        together = [index for index in reaching if index not in set(measured.parted)]
        examples = []
        for group in (parted, together):
            for index in self.spread(group, self.EXAMPLES // 2):
                at = self.arrival(self.outcomes[index].trace, site)
                # Up to its first arrival at the changed instruction a mutant run is the retail run.
                examples.append((index, at, at + 1))
        found = self.vary_inputs("retail", examples, byte, bit, site, mutant, results,
                                 self.variation_values(byte, bit), names=names)
        if "depends" not in found and mutant is not None:
            found = {**found, **self.vary_pairs(examples, byte, bit, site, self.body.instructions[site], mutant,
                                                results)}
        if "depends" in found:
            measured.dependent.append({"decision": "the changed instruction", **found["depends"]})
        return found

    def name_root(self, root, trace):
        """An input found by `roots`, in words."""
        start = self.body.start
        if root[0] == "memory":
            return f"the {root[2]}-byte word at {root[1]:#x} that +{trace[root[3]][0] - start:#x} loads"
        if root[0] == "entry":
            return f"{root[-1]} at entry"
        return f"{root[-1]} after the transfer out of the body at +{root[1] - start:#x} #{root[2]}"

    def placed(self, root, value, trace, case, shared):
        """How to give one input a value in one run: (case, injection or None); None if the run has no such point."""
        from dataclasses import replace
        from .linked_engine import Injection

        kind, name = root[0], root[-1]
        if kind == "memory":
            address, size, load = root[1], root[2], root[3]
            if address >= 0x40000000:
                word = (value << (8 * (address & 3))) & 0xffffffff
                return replace(case, peripherals=(*case.peripherals, (address & -4, word))), None
            # The word as both runs find it: at the load while they run together, and where
            # they part for a load that only one run executes.
            point = min(load, shared - 1)
            state, memory = (), ((address, (value & ((1 << (8 * size)) - 1)).to_bytes(size, "little")),)
        else:
            point, state, memory = 0, ((name, value),), ()
            if kind == "after":
                arrivals = [number for number, entry in enumerate(trace) if entry[0] == root[1]]
                if root[2] >= len(arrivals) or arrivals[root[2]] + 1 >= len(trace):
                    return None
                point = arrivals[root[2]] + 1
        pc = trace[point][0]
        return case, Injection(pc, sum(entry[0] == pc for entry in trace[:point]), state, memory)

    def varied_runs(self, settings, originals, case, shared, byte, bit):
        """Both runs of a case with each (root, value) of `settings` in place; an untouched run is the original."""
        runs = {}
        for which in ("retail", "mutant"):
            trace, changed, injections = originals[which].trace, case, []
            for root, value in settings:
                place = self.placed(root, value, trace, changed, shared)
                if place is not None:
                    changed = place[0]
                    injections += [place[1]] if place[1] is not None else []
            if changed is case and not injections:
                runs[which] = originals[which]
                continue
            if which == "mutant":
                self.mutant(byte, bit)
            try:
                runs[which] = self.machine.run(self.body.start, changed, trace=True, inject=injections)
            finally:
                if which == "mutant":
                    self.machine.set_patch()
        return runs

    def vary_inputs(self, side, examples, byte, bit, site, mutant, results, values, names=None):
        """Vary the inputs of one decision in both runs; say whether the runs then differ.

        `examples` are (case index, trace index, shared start) in `side`'s
        trace.  `names` are the registers and flags decided on; by default
        those of the instruction at the trace index.
        """
        varied = 0
        inputs_seen = set()
        if not examples:
            reason = "it is taken only in runs that do not return, which are not varied"
            return {"finding": reason, "depends": {"reason": reason}}
        for index, at, shared in examples:
            case = self.cases[index]
            originals = {"retail": self.outcomes[index], "mutant": results[index]}
            form = mutant if side == "mutant" else None
            own = originals[side].trace
            wanted = names if names is not None else decides_on(self.instruction_at(own[at][0], site, form))
            inputs = self.roots(own, at, wanted, site, form)
            if inputs is None:
                reason = "its inputs could not be traced"
                return {"finding": reason, "depends": {"reason": reason}}
            for root in inputs:
                what = self.name_root(root, own)
                inputs_seen.add(what)
                effective = 0
                for value in (range(16) if root[-1] == "flags" else values):
                    runs = self.varied_runs([(root, value)], originals, case, shared, byte, bit)
                    if runs["retail"].error:
                        continue                 # not a state retail completes on: nothing to compare with
                    if root[0] == "memory":
                        load, register = root[3], 1 + STATE_NAMES.index(root[-1])
                        seen = runs[side].trace
                        if (len(seen) <= load + 1 or [entry[0] for entry in seen[:load + 2]] != [
                                entry[0] for entry in own[:load + 2]]
                                or seen[load + 1][register] == own[load + 1][register]):
                            continue             # the load did not see the varied word
                    effective += 1
                    differs = observable_difference(runs["retail"], runs["mutant"], self.body.result_words)
                    if differs:
                        return {"inputs": sorted(inputs_seen), "varied": varied + effective,
                                "finding": f"with {what} = {value:#x} the runs differ in {', '.join(differs)}",
                                "depends": {"input": what, "value": value, "differs": differs, "case": case.tag}}
                varied += effective
                if not effective:
                    reason = f"{what} could not be varied"
                    return {"inputs": sorted(inputs_seen), "varied": varied, "finding": reason,
                            "depends": {"reason": reason}}
        if not inputs_seen:
            return {"inputs": [], "varied": 0, "finding": "it rests on constants only"}
        return {"inputs": sorted(inputs_seen), "varied": varied, "finding": "no varied input changes the result"}

    def vary_pairs(self, examples, byte, bit, site, instruction, mutant, results):
        """Vary one input of each form of the changed instruction together.

        Where the two forms decide on different inputs they can part only
        for a combination of values, which one input at a time may not reach.
        Returns the first combination on which the runs differ, or the
        number tried.
        """
        small = list(dict.fromkeys([0, 1, 2, 3, 0x80000000, 0xffffffff, *self.body.dictionary[:8]]))
        tried = 0
        for index, at, shared in examples:
            case = self.cases[index]
            originals = {"retail": self.outcomes[index], "mutant": results[index]}
            own = originals["retail"].trace
            first = self.roots(own, at, decides_on(instruction), site, None) or []
            second = self.roots(own, at, decides_on(mutant), site, None) or []
            for one in first:
                for other in second:
                    if one == other:
                        continue
                    for left in (range(16) if one[-1] == "flags" else small):
                        for right in (range(16) if other[-1] == "flags" else small):
                            runs = self.varied_runs([(one, left), (other, right)], originals, case, shared, byte, bit)
                            if runs["retail"].error:
                                continue
                            tried += 1
                            differs = observable_difference(runs["retail"], runs["mutant"], self.body.result_words)
                            if differs:
                                what = (f"{self.name_root(one, own)} = {left:#x} and "
                                        f"{self.name_root(other, own)} = {right:#x}")
                                return {"pairs_varied": tried,
                                        "finding": f"with {what} the runs differ in {', '.join(differs)}",
                                        "depends": {"input": what, "differs": differs, "case": case.tag}}
        return {"pairs_varied": tried}

    def same_up_to(self, measured, site, mutant, old, new, first, second, strict=False):
        """Do two varied runs agree from the given trace indices on, up to what the cases showed?

        They must end the same way, with the same observable state and effects
        and the same path through code outside the body.  Where they execute
        the same instructions, a register or flag may differ only if it
        differs on the cases too or is one that the two forms of the changed
        instruction write (a flag-setting form changes other flags for other
        operands), and only where it is dead in the walk, or where the cases
        showed it read at that very instruction.  Names that differ so are
        added to `measured.revealed`.

        `strict` allows only what differs on the cases.  It is for states
        forced at the changed instruction, which may be ones no input reaches:
        they show which operands matter, not what the label is.  None when
        both runs are cut at the budget, which this comparison cannot judge.
        """
        if old.error == "budget" and new.error == "budget":
            return None
        if (old.error and old.error.split(" at ")[0]) != (new.error and new.error.split(" at ")[0]):
            return False
        if old.error:
            return True                          # the same fault: not a state the firmware runs in
        if observable_difference(old, new, self.body.result_words) or old.path != new.path:
            return False
        start = self.body.start
        written = [effect(form) for form in (self.body.instructions[site], mutant) if form is not None]
        allowed = set(measured.differing)
        if OPAQUE not in written and not strict:
            allowed |= {name for action in written for name in action.writes}
        seen = set()
        step = lockstep((old.trace or ())[first:], (new.trace or ())[second:])
        for _, pc, names in (*step.prefix, *step.suffix):
            if names - allowed:
                return False
            if names:
                live = self.body.live_before(pc, mutant if pc == site else None) | {"sp"}
                if any(name in live and (pc - start, name) not in measured.live for name in names):
                    return False
                seen |= names
        scratch = scratch_difference(old, new, self.body.result_words)
        if scratch - allowed or any(("return", name) not in measured.live for name in scratch & self.body.exits):
            return False
        if not strict:
            measured.revealed |= seen | scratch
        return True

    def visits(self, site, reaching, cases=12):
        """Sampled (case index, trace index) arrivals at the site: first, middle and last per case."""
        chosen = dict.fromkeys(reaching[index * len(reaching) // cases] for index in range(min(cases, len(reaching))))
        result = []
        for index in chosen:
            arrivals = [at for at, entry in enumerate(self.outcomes[index].trace) if entry[0] == site]
            result += [(index, at) for at in sorted({arrivals[0], arrivals[len(arrivals) // 2], arrivals[-1]})]
        return result

    def operand_facts(self, byte, bit, site, instruction, mutant, reaching, measured):
        """Decide whether the two forms agree for every operand that can reach the site.

        First each register and the flags are varied at the site itself.  If
        the forms then still agree, they are the same operation.  Otherwise
        the operands that matter are traced to the instructions that produced
        them, and whatever those consumed is varied there instead: an exact
        fact (a zero a branch implies, bits a shift cleared) survives every
        such variation that still reaches the site, and a range fact does not.
        A word loaded from writable memory is varied like a register.

        Agreement is `same_up_to`: nothing observable differs, and what does
        differ is what the cases showed or, once producers are varied, what
        the two forms write, dead where it differs or read only where the
        cases showed it read.  So a substitution that writes a dead register
        where retail truncates a live one is found to agree only while the
        truncation changes nothing.
        """
        def agree(old, new, first, second, strict=False):
            return self.same_up_to(measured, site, mutant, old, new, first, second, strict) is not False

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
                    if not agree(old, new, at, at, strict=True):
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
                    if not agree(old, new, at, at):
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
                    if again is None or other is None or not agree(old, new, again, other):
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
        "cases_where_retail_does_not_return": sum(1 for outcome in probe.outcomes if outcome.error),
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
