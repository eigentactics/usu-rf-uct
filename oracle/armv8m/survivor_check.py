# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Report mechanically established rules for surviving Thumb substitutions."""

import argparse
from dataclasses import dataclass
import json
from pathlib import Path
import subprocess
import tempfile

from .thumb_conditions import equal_store_address, predicate_proof
from .thumb_flow import (AAPCS_RETURN, ARITHMETIC, FLAG_FORMS, GENERAL, LOGICAL, OPAQUE, SAFE_DESTINATION,
                         Effect, analyze, changed_flags, effect, immediate, opcode, parse_listing, register, registers)

LOAD_EXTENSIONS = {("ldrb", "ldrsb"): 8, ("ldrsb", "ldrb"): 8,
                   ("ldrh", "ldrsh"): 16, ("ldrsh", "ldrh"): 16}
VALUE_EXTENSIONS = {("uxtb", "sxtb"): 8, ("sxtb", "uxtb"): 8,
                    ("uxth", "sxth"): 16, ("sxth", "uxth"): 16}


@dataclass(frozen=True)
class ReturnProof:
    retail_calls: tuple[int, ...] = ()
    replacement_calls: tuple[int, ...] = ()
    retail_lr_ordinary: bool = False

    @property
    def complete(self):
        return bool(self.retail_calls and self.replacement_calls and self.retail_lr_ordinary)


def measured_effect_rule(*, value_equal=False, range_bound=False, dead_registers=(), dead_flags=(), modulus=False):
    """Name a rule from the measured effect and any assumption used to prove it.

    ``value_equal`` without an assumption is R-SAMEVAL.  The same equality is
    R-RANGE when it needs a reachable-operand bound.
    """
    if range_bound and not value_equal:
        raise ValueError("a range bound must support a measured value equality")
    if modulus:
        return "R-MOD"
    if dead_registers:
        return "R-DEADREG"
    if dead_flags:
        return "R-FLAGS"
    if value_equal:
        return "R-RANGE" if range_bound else "R-SAMEVAL"
    raise ValueError("the measured effect does not establish an equivalence rule")


def truncation_proof(flow, original, mutant, body):
    if not original.operands or not mutant.operands or flow.successors[original.pc] != (original.next,):
        return {}
    destination = register(original.operands[0])
    if destination not in GENERAL or register(mutant.operands[0]) != destination:
        return {}
    consumer = body[original.next]
    if consumer.predicate:
        return {}
    retained = None
    overwritten = False
    if len(consumer.operands) == 2:
        target, source = consumer.operands
        if consumer.op in {"uxtb", "sxtb", "uxth", "sxth"} and register(source) == destination:
            retained = 8 if consumer.op.endswith("b") else 16
            overwritten = register(target) == destination
        elif consumer.op in {"strb", "strh"} and register(target) == destination and destination not in registers(source):
            retained = 8 if consumer.op == "strb" else 16
    elif consumer.op in {"lsl", "lsls"} and len(consumer.operands) == 3:
        target, source, shift = consumer.operands
        amount = immediate(shift)
        if register(source) == destination and amount is not None and 0 < amount < 32:
            retained = 32 - amount + (consumer.op == "lsls")
            overwritten = register(target) == destination
    if retained is None or (not overwritten and destination in flow.live_out[consumer.pc]):
        return {}
    if original.operands == mutant.operands:
        equivalent = retained <= LOAD_EXTENSIONS.get((original.op, mutant.op), 0)
    else:
        equivalent = False
        if (original.op == mutant.op and original.op in ARITHMETIC | LOGICAL
                and original.operands[:-1] == mutant.operands[:-1]):
            old, new = immediate(original.operands[-1]), immediate(mutant.operands[-1])
            equivalent = old is not None and new is not None and ((old ^ new) & ((1 << retained) - 1)) == 0
    if equivalent:
        return {"rule": measured_effect_rule(modulus=True), "classification": "equivalent", "consumer": consumer.pc,
                "observable_low_bits": retained, "live_after_consumer": sorted(flow.live_out[consumer.pc])}
    return {}


def extension_truncation_proof(flow, original, mutant, body):
    """Prove that every use discards the bits changed by a sign extension."""
    retained = VALUE_EXTENSIONS.get((original.op, mutant.op))
    if (retained is None or original.operands != mutant.operands or len(original.operands) != 2
            or flow.successors[original.pc] != (original.next,)):
        return {}
    destination, source = map(register, original.operands)
    if destination not in GENERAL or source not in GENERAL:
        return {}

    consumers = set()
    pending = [(original.next, True)]
    seen = set()
    while pending:
        pc, differs = pending.pop()
        if not differs or (pc, differs) in seen:
            continue
        seen.add((pc, differs))
        instruction = body.get(pc)
        if instruction is None:
            return {}
        action = effect(instruction)
        reads = destination in action.reads
        writes = destination in action.writes
        resolves = False
        if reads:
            if (instruction.op in {"strb", "strh"} and instruction.operands
                    and register(instruction.operands[0]) == destination
                    and destination not in registers(",".join(instruction.operands[1:]))
                    and (8 if instruction.op == "strb" else 16) <= retained):
                consumers.add(pc)
            elif (instruction.op in {"uxtb", "sxtb", "uxth", "sxth"}
                    and len(instruction.operands) == 2
                    and register(instruction.operands[1]) == destination
                    and (8 if instruction.op.endswith("b") else 16) <= retained):
                consumers.add(pc)
                resolves = register(instruction.operands[0]) == destination
            else:
                return {}
        elif writes:
            resolves = True

        successors = flow.successors.get(pc, ())
        if not successors:
            if not resolves:
                return {}
            continue
        for successor in successors:
            pending.append((successor, not resolves))
            # A predicated overwrite may be skipped, leaving the differing
            # value live along the same control-flow edge.
            if resolves and instruction.predicate:
                pending.append((successor, True))
    if not consumers:
        return {}
    return {"rule": measured_effect_rule(modulus=True), "classification": "equivalent",
            "consumers": sorted(consumers), "observable_low_bits": retained}


def shift_count_truncation_proof(flow, original, mutant, body):
    """Prove that a register shift discards changed high count bits."""
    if (original.op != mutant.op or original.op not in {"and", "ands"}
            or len(original.operands) != 3 or len(mutant.operands) != 3
            or original.operands[:2] != mutant.operands[:2]
            or flow.successors[original.pc] != (original.next,)):
        return {}
    destination = register(original.operands[0])
    old, new = immediate(original.operands[2]), immediate(mutant.operands[2])
    consumer = body.get(original.next)
    if (destination not in GENERAL or old is None or new is None or consumer is None
            or (old ^ new) & 0xff or opcode(consumer)[0] not in {"lsl", "lsr", "asr", "ror"}
            or len(consumer.operands) != 2 or register(consumer.operands[1]) != destination
            or destination in flow.live_out[consumer.pc]):
        return {}
    return {"rule": measured_effect_rule(modulus=True), "classification": "equivalent",
            "consumer": consumer.pc, "observable_low_bits": 8}


def absorbing_constant_proof(original, mutant):
    """Recognize OR with all ones as the same value as MOV all ones."""
    for move, combine in ((original, mutant), (mutant, original)):
        if (move.op == "mov" and combine.op == "orr"
                and len(move.operands) == 2 and len(combine.operands) == 3
                and register(move.operands[0]) == register(combine.operands[0])
                and immediate(move.operands[1]) == immediate(combine.operands[2]) == 0xffffffff
                and not opcode(move)[1] and not opcode(combine)[1]):
            return {"rule": measured_effect_rule(value_equal=True), "classification": "equivalent",
                    "absorbing_constant": 0xffffffff}
    return {}


def branch_implied_zero_proof(flow, original, mutant, body, entries):
    """Prove MOV->ADD when a unique CBNZ fall-through makes old Rd zero."""
    if (flow.unknown_flow or flow.unknown_entry or original.op != "mov" or mutant.op != "add"
            or len(original.operands) != 2 or len(mutant.operands) != 2
            or original.operands != mutant.operands or opcode(mutant)[1]):
        return {}
    destination = register(original.operands[0])
    source = register(original.operands[1])
    if destination not in GENERAL or source not in GENERAL:
        return {}

    predecessors = {}
    for site, successors in flow.successors.items():
        if site not in flow.reachable:
            continue
        for successor in successors:
            predecessors[successor] = site if successor not in predecessors else None

    boundaries = {min(body), *entries}
    if original.predicate == "eq":
        current = original.pc
        for _ in range(8):
            prior = predecessors.get(current)
            if current in boundaries or prior is None:
                break
            instruction = body[prior]
            if (instruction.op == "cmp" and instruction.predicate == ""
                    and instruction.operands == (destination, "#0")):
                return {"rule": measured_effect_rule(value_equal=True),
                        "classification": "equivalent", "path_fact": f"{destination}=0",
                        "guard": instruction.pc}
            # EQ at the site means destination == 0 only if Z still comes from that CMP.
            if destination in effect(instruction).writes or "Z" in effect(instruction).writes:
                break
            current = prior

    current = original.pc
    guard = None
    tested = None
    for _ in range(24):
        prior = predecessors.get(current)
        if current in boundaries or prior is None:
            return {}
        instruction = body[prior]
        if instruction.op == "cbnz" and instruction.next == current and instruction.operands:
            guard, tested = instruction, register(instruction.operands[0])
            break
        if destination in effect(instruction).writes:
            return {}
        current = prior
    if guard is None or tested not in GENERAL:
        return {}
    if tested == destination:
        return {"rule": measured_effect_rule(value_equal=True), "classification": "equivalent",
                "path_fact": f"{destination}=0", "guard": guard.pc}

    current = guard.pc
    for _ in range(24):
        prior = predecessors.get(current)
        if current in boundaries or prior is None:
            break
        instruction = body[prior]
        if (instruction.op == "mov" and instruction.operands
                and tuple(map(register, instruction.operands)) == (destination, tested)):
            return {"rule": measured_effect_rule(value_equal=True), "classification": "equivalent",
                    "path_fact": f"{tested}=0", "guard": guard.pc,
                    "preserved_zero_copy": instruction.pc}
        if effect(instruction).writes & {destination, tested}:
            break
        current = prior
    return {}


def zero_before_site(flow, site, target, body, entries):
    """Find a zero value on the unique path into ``site``."""
    predecessors = {}
    for source, successors in flow.successors.items():
        if source not in flow.reachable:
            continue
        for successor in successors:
            predecessors[successor] = source if successor not in predecessors else None

    boundaries = {min(body), *entries}
    current = site
    for _ in range(32):
        prior = predecessors.get(current)
        if current in boundaries or prior is None:
            return {}
        instruction = body[prior]
        tested = register(instruction.operands[0]) if instruction.operands else None
        if ((instruction.op == "cbz" and instruction.target == current)
                or (instruction.op == "cbnz" and instruction.next == current)):
            if tested == target:
                return {"path_fact": f"{target}=0", "guard": instruction.pc}
        if target in effect(instruction).writes:
            if (instruction.op in {"mov", "movs"} and len(instruction.operands) == 2
                    and register(instruction.operands[0]) == target
                    and immediate(instruction.operands[1]) == 0):
                return {"path_fact": f"{target}=0", "zero_assignment": instruction.pc}
            return {}
        current = prior
    return {}


def zero_input_flag_proof(flow, original, mutant, body, entries):
    """Prove equal data with only dead flag differences from a zero input."""
    affected = frozenset()
    target = None
    if (original.op == "movs" and mutant.op == "adds"
            and len(original.operands) == len(mutant.operands) == 2
            and original.operands == mutant.operands
            and immediate(original.operands[1]) is not None):
        target = register(original.operands[0])
        # Equal results imply equal N/Z. ADD may still change C/V relative to MOV.
        affected = frozenset(("C", "V"))
    elif (original.op == "mov" and mutant.op == "lsls"
            and len(original.operands) == 2 and len(mutant.operands) == 3
            and original.operands == mutant.operands[:2]
            and immediate(mutant.operands[2]) is not None):
        target = register(original.operands[1])
        affected = changed_flags(mutant)
    if target not in GENERAL or not affected:
        return {}
    zero = zero_before_site(flow, original.pc, target, body, entries)
    if not zero:
        return {}
    live = flow.live_out[original.pc]
    result = {**zero, "affected": sorted(affected), "live_after": sorted(live),
              "successors": flow.successors[original.pc]}
    if affected & live:
        return {**result, "reason": "a changed flag is live"}
    return {**result, "rule": measured_effect_rule(dead_flags=affected),
            "classification": "equivalent"}


def branch_path(start, changed, body):
    """Follow plain branches and nops up to the first observable instruction."""
    path = []
    site = start
    while site in body and site != changed and site not in path:
        instruction = body[site]
        if instruction.it_start is not None or instruction.op.startswith("."):
            return ()
        path.append(site)
        if instruction.op == "nop":
            site = instruction.next
        elif instruction.op == "b" and not instruction.predicate:
            site = instruction.target
        else:
            return tuple(path)
    return ()


def branch_proof(original, mutant, body):
    if original.op != mutant.op or original.op not in {"b", "cbz", "cbnz"}:
        return {}
    if original.op in {"cbz", "cbnz"} and original.operands[:1] != mutant.operands[:1]:
        return {}
    before = branch_path(original.target, original.pc, body)
    after = branch_path(mutant.target, original.pc, body)
    if before and after and before[-1] == after[-1]:
        return {"rule": measured_effect_rule(value_equal=True), "classification": "equivalent",
                "retail_branch_path": before, "mutation_branch_path": after}
    return {}


def store_writeback(original, mutant):
    """Find the changed destination of a STRD with the same memory effect."""
    if (original.op == mutant.op == "strd" and len(original.operands) == len(mutant.operands) == 3
            and original.operands[:2] == mutant.operands[:2]):
        plain, writeback = sorted((original.operands[2], mutant.operands[2]), key=len)
        if plain.endswith("]") and writeback == plain + "!":
            changed = effect(original).writes ^ effect(mutant).writes
            stored = registers(",".join(original.operands[:2]))
            if len(changed) == 1 and changed <= GENERAL and not changed & stored:
                return changed
    return frozenset()


def mechanical_rule(flow, original, mutant, *, secure_only=False, ordinary=ReturnProof(),
                    dead_lr=ReturnProof(), immutable_thumb=None, body=None, entries=()):
    """Return a proposed classification with the concrete proof conditions."""
    site = original.pc
    if (original.op == "nop" and site not in flow.reachable and not flow.unknown_flow
            and not flow.unknown_entry
            and not any(pc in flow.touched_data for pc in range(site, original.next))):
        return {"rule": "R-PAD", "classification": "unreachable", "reachable_instructions": len(flow.reachable),
                "literal_reference": False}
    if (mutant is None or mutant.size != original.size or original.pc not in flow.reachable
            or (original.it_start is not None and not original.last_in_it)):
        return {"reason": "unsupported encoding, IT slot, or an unproved entry path"}
    if body and (same_condition := predicate_proof(flow, original, mutant, body, entries)):
        return same_condition
    if original.predicate != mutant.predicate:
        return {"reason": "the branch predicate changes"}
    if body and (same_value := branch_implied_zero_proof(flow, original, mutant, body, entries)):
        return same_value
    if body and (same_value := zero_input_flag_proof(flow, original, mutant, body, entries)):
        return same_value
    if same_value := absorbing_constant_proof(original, mutant):
        return same_value
    # The sign of an immediate zero does not change the transfer address.
    if (original.op == mutant.op == "strd" and len(original.operands) == len(mutant.operands) == 3
            and original.operands[:2] == mutant.operands[:2]):
        old_address, new_address = original.operands[2], mutant.operands[2]
        address, subtract_zero = sorted((old_address, new_address), key=len)
        if address.endswith("]") and subtract_zero == address[:-1] + ", #-0]":
            return {"rule": measured_effect_rule(value_equal=True), "classification": "equivalent",
                    "reason": "both encodings address the same base with no writeback"}
    if body and (same_address := equal_store_address(flow, original, mutant, body, entries)):
        return same_address
    if body and (same_path := branch_proof(original, mutant, body)):
        return same_path
    if (not original.predicate and original.op in {"bx", "blx"}
            and mutant.op == original.op + "ns" and mutant.operands == original.operands):
        if secure_only and original.operands == ("lr",) and ordinary.complete:
            return {"rule": "R-BXNS", "classification": "equivalent", "secure_only": True,
                    "retail_call_sites": ordinary.retail_calls, "replacement_call_sites": ordinary.replacement_calls}
        if secure_only and immutable_thumb is not None:
            return {"rule": "R-BXNS", "classification": "equivalent", "secure_only": True,
                    "immutable_thumb_target": immutable_thumb}
        return {"reason": "the Secure state or normal Thumb transfer target is unproved"}
    if (not original.predicate and original.op == "bx" and mutant.op == "blx"
            and original.operands == mutant.operands == ("lr",)):
        if secure_only and dead_lr.complete:
            return {"rule": "R-BLXLR", "classification": "equivalent", "secure_only": True,
                    "retail_call_sites": dead_lr.retail_calls, "replacement_call_sites": dead_lr.replacement_calls}
        return {"reason": "ordinary LR or dead LR at every linked caller is unproved"}

    live = flow.live_out[site]
    measured = {"successors": flow.successors[site], "live_after": sorted(live)}
    if changed := store_writeback(original, mutant):
        measured["affected"] = sorted(changed)
        if changed & live:
            return {**measured, "reason": "the store writeback register is live"}
        return {**measured, "rule": measured_effect_rule(dead_registers=changed), "classification": "equivalent"}

    old_op, old_sets = opcode(original)
    new_op, new_sets = opcode(mutant)
    old_inputs = registers(",".join(original.operands))
    new_inputs = registers(",".join(mutant.operands))
    if not (old_inputs | new_inputs) <= GENERAL:
        return {"reason": "the substitution is outside the modeled register and flag forms"}
    if body and (truncated := extension_truncation_proof(flow, original, mutant, body)):
        return truncated
    if body and (truncated := shift_count_truncation_proof(flow, original, mutant, body)):
        return truncated
    if body and (truncated := truncation_proof(flow, original, mutant, body)):
        return truncated
    if old_op == "cmp" and new_op == "sub" and new_sets and mutant.operands:
        destinations = effect(mutant).writes & GENERAL
        subtraction = mutant.operands[1:] if len(mutant.operands) > 2 else mutant.operands
        if original.operands == subtraction and len(destinations) == 1:
            destination, = destinations
            if subtraction == (destination, "#0"):
                return {**measured, "rule": measured_effect_rule(value_equal=True),
                        "classification": "equivalent", "affected": []}
            measured["affected"] = [destination]
            if destination not in live:
                return {**measured, "rule": measured_effect_rule(dead_registers=destinations),
                        "classification": "equivalent"}
            return {**measured, "reason": "the subtraction result is live"}
    if old_op != new_op or old_op not in FLAG_FORMS | SAFE_DESTINATION:
        return {"reason": "the substitution is outside the modeled register and flag forms"}
    if old_sets != new_sets and original.operands == mutant.operands:
        affected = changed_flags(original) | changed_flags(mutant)
        measured["affected"] = sorted(affected)
        if not affected & live:
            return {**measured, "rule": measured_effect_rule(dead_flags=affected), "classification": "equivalent"}
        return {**measured, "reason": "a changed flag is live"}

    if old_op in SAFE_DESTINATION and old_sets == new_sets and original.operands and mutant.operands:
        old_destinations = effect(original).writes & GENERAL
        new_destinations = effect(mutant).writes & GENERAL
        same_sources = original.operands[1:] == mutant.operands[1:]
        if old_sets and (not same_sources or old_destinations == new_destinations):
            return {**measured, "reason": "the changed operands can change live flags"}
        if len(old_destinations) == len(new_destinations) == 1:
            # Flag-setting two-operand ALU forms can use the destination as an input.
            if old_sets and len(original.operands) == 2 and old_op not in {"mov", "mvn"}:
                return {**measured, "reason": "the changed destination can change a live data operand or flags"}
            affected = old_destinations | new_destinations
            measured["affected"] = sorted(affected)
            if not affected & live:
                return {**measured, "rule": measured_effect_rule(dead_registers=affected),
                        "classification": "equivalent"}
            return {**measured, "reason": "a changed register is live"}
    return {**measured, "reason": "the modeled flag and destination proofs do not apply"}


def decode_mutation(retail, body, instruction, offset, bit, temporary):
    from .engine import thumb_it_end, thumb_it_slots, validate_thumb32

    start = instruction.pc if instruction.it_start is None else instruction.it_start
    size = min(instruction.pc + 18, body.pc + body.size) - start
    data = retail.bytes_at(start, size)
    if data is None or not 0 <= offset - start < len(data) or not 0 <= bit < 8:
        return None, None
    mutation = bytearray(data)
    mutation[offset - start] ^= 1 << bit
    temporary.write_bytes(mutation)
    disassembly = subprocess.check_output(
        ["arm-none-eabi-objdump", "-D", "-b", "binary", "-m", "arm", "-M", "force-thumb,reg-names-std",
         f"--adjust-vma={start}", temporary], text=True)
    decoded = parse_listing(disassembly).get(instruction.pc)
    index = instruction.pc - start
    try:
        if decoded and decoded.size == 4:
            validate_thumb32(int.from_bytes(mutation[index:index + 2], "little"),
                             int.from_bytes(mutation[index + 2:index + 4], "little"))
        for head in {0, index}:
            if slots := thumb_it_slots(int.from_bytes(mutation[head:head + 2], "little")):
                thumb_it_end(mutation, head, slots)
    except ValueError as error:
        return decoded, str(error)
    return decoded, None


def combined_callees(retail, replacement, function):
    result = {}
    for address in retail.branch_targets(function):
        definition = retail.functions.get(address)
        if definition is None:
            continue
        matches = set().union(*(replacement.symbols.get(name, set()) for name in definition.names))
        if len(matches) != 1:
            continue
        baseline, candidate = retail.summary(address), replacement.summary(next(iter(matches)))
        result[address] = Effect(baseline.reads | candidate.reads, baseline.writes & candidate.writes)
    return result


def review_body(pinned, retail, replacement, symbol, positions, *, secure_only):
    from .accessors import ACCESSORS
    from .objects import DRIVER, read_member
    from .pilot import bind, code_for

    spec = ACCESSORS[symbol]
    function = retail.function(symbol)
    other = replacement.function(symbol)
    start = function.pc
    archive_body, relocations = code_for(read_member(pinned[DRIVER], spec.member), symbol)
    targets = {}
    for offset, kind, name in relocations:
        if kind == 2:
            # Read the literal already resolved in the linked image. Its
            # address and data effects are checked by the linked analysis.
            literal = retail.bytes_at(start + offset, 4)
            if literal is None:
                raise ValueError(f"missing linked literal for {symbol} to {name}")
            targets[name] = int.from_bytes(literal, "little")
        else:
            targets[name] = retail.symbol_address(name)
    body_bytes = retail.bytes_at(start, function.size)
    if body_bytes != bind(archive_body, relocations, start, targets):
        raise ValueError(f"linked control body does not match the pinned archive for {symbol}")

    body = retail.body(function)
    exits = (AAPCS_RETURN | {f"r{i}" for i in range(spec.result_words)}
             | retail.observed_on_return(function) | replacement.observed_on_return(other))
    indirect = retail.indirect_calls(function)
    other_entries = retail.alternate_entries(function)
    flow = analyze(body, start, exits=exits, callees=combined_callees(retail, replacement, function),
                   indirect=indirect, entries=other_entries, tables=retail.table_branches(function))
    ordinary_calls = retail.ordinary_entry(function) if secure_only else ()
    replacement_calls = replacement.ordinary_entry(other) if ordinary_calls else ()
    dead_calls = retail.ordinary_entry(function, dead_lr=True) if ordinary_calls else ()
    replacement_dead_calls = replacement.ordinary_entry(other, dead_lr=True) if dead_calls else ()
    rows = []
    with tempfile.TemporaryDirectory() as folder:
        temporary = Path(folder) / "mutated-thumb.bin"
        for position in positions:
            byte, bit = position["byte_offset"], position["bit"]
            if not 0 <= byte < len(archive_body) or not 0 <= bit < 8:
                raise ValueError(f"mutation position lies outside {symbol}")
            address = start + byte
            instruction = body.get(address & ~1)
            if instruction is None and address >= start + 2:
                instruction = body.get((address & ~1) - 2)
            if instruction is None or address >= instruction.next or instruction.op.startswith("."):
                rows.append({**position, "reason": "the changed byte lies in literal data or undecoded bytes"})
                continue
            pc = instruction.pc
            mutant, invalid = decode_mutation(retail, function, instruction, address, bit, temporary)
            normal = bool(instruction.op == "bx" and instruction.operands == ("lr",)
                          and ordinary_calls and retail.normal_lr_at(function, pc))
            target = indirect.get(pc)
            if target is not None:
                if not any(name in replacement.symbols for name in retail.functions[target].names):
                    target = None
            result = mechanical_rule(
                flow, instruction, mutant if not invalid else None, secure_only=secure_only,
                ordinary=ReturnProof(ordinary_calls, replacement_calls, normal),
                dead_lr=ReturnProof(dead_calls, replacement_dead_calls, normal), immutable_thumb=target,
                body=body, entries=other_entries)
            if invalid and pc in flow.reachable:
                result = {"classification": "invalid_encoding", "reason": invalid}
            decoded = (None if mutant is None else
                       {"operation": mutant.op, "operands": mutant.operands, "predicate": mutant.predicate})
            rows.append({**position, "instruction_offset": pc - start,
                         "retail": {"operation": instruction.op, "operands": instruction.operands,
                                    "predicate": instruction.predicate},
                         "mutation": decoded, **result})
    return {"body": symbol, "retail_start": start, "replacement_start": other.pc,
            "alternate_entries": other_entries, "unknown_control_flow": flow.unknown_flow,
            "unresolved_transfers": sorted(pc - start for pc in flow.unresolved_transfers),
            "retail_indirect_entries": retail.indirect_entries(function),
            "replacement_indirect_entries": replacement.indirect_entries(other),
            "observed_on_return": sorted(exits), "positions": rows}


def main():
    from .accessors import ACCESSORS
    from .objects import archives
    from .thumb_image import Image

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sdk", required=True, type=Path)
    parser.add_argument("--retail", required=True, type=Path)
    parser.add_argument("--replacement", required=True, type=Path)
    parser.add_argument("--retail-map", type=Path, help="linker map from the retail ELF's exact link")
    parser.add_argument("--replacement-map", type=Path, help="linker map from the replacement ELF's exact link")
    parser.add_argument("--survivors-dir", required=True, type=Path)
    parser.add_argument("--secure-only", action="store_true", help="use the reviewed Secure-only configuration")
    parser.add_argument("symbols", nargs="*")
    args = parser.parse_args()
    pinned = archives(args.sdk)
    retail = Image(args.retail, link_map=args.retail_map)
    replacement = Image(args.replacement, link_map=args.replacement_map)
    symbols = args.symbols or sorted(path.stem for path in args.survivors_dir.glob("*.json"))
    if not symbols:
        parser.error("no survivor lists were selected")
    unknown = set(symbols) - set(ACCESSORS)
    if unknown:
        parser.error("no accessor records for " + ", ".join(sorted(unknown)))
    reports = {}
    for symbol in symbols:
        positions = json.loads((args.survivors_dir / f"{symbol}.json").read_text())
        reports[symbol] = review_body(pinned, retail, replacement, symbol, positions, secure_only=args.secure_only)
    print(json.dumps({"retail_sha256": retail.sha256, "replacement_sha256": replacement.sha256,
                      "retail_map_sha256": retail.link_map_sha256, "replacement_map_sha256": replacement.link_map_sha256,
                      "secure_only": args.secure_only, "subjects": reports}, indent=2))


if __name__ == "__main__":
    main()
