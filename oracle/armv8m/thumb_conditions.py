# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Compare Thumb predicates when their flag-producing inputs have known bounds."""

import re

from .thumb_flow import GENERAL, IT, OPAQUE, effect, immediate, opcode, register

FULL_WORD = 0xffffffff
SIGNED_ORDERS = {frozenset(pair) for pair in (("hi", "gt"), ("ls", "le"), ("cs", "ge"), ("cc", "lt"))}
ZERO_CARRY = {frozenset(("eq", "cs")), frozenset(("ne", "cc"))}
CONDITION_ALIAS = {"hs": "cs", "lo": "cc"}
EXTENSION_BITS = {"ldrb": 8, "uxtb": 8, "ldrh": 16, "uxth": 16}
STORE_ADDRESS = re.compile(r"\[([^,\]]+)([^!\]]*)\]\Z")


def previous_instructions(body, flow, start, entries):
    """Walk backward through consecutive, unconditional CFG predecessors."""
    predecessors = {}
    for site, successors in flow.successors.items():
        if site in flow.reachable:
            for successor in successors:
                if successor in predecessors:
                    predecessors[successor] = None
                else:
                    predecessors[successor] = site
    boundaries = {min(body), *entries}
    site = start
    for _ in range(16):
        prior = predecessors.get(site)
        if site in boundaries or prior is None:
            break
        instruction = body[prior]
        if instruction.next != site or instruction.predicate or effect(instruction) is OPAQUE:
            break
        yield instruction
        site = prior


def upper_bound(operand, instructions):
    value = immediate(operand)
    if value is not None:
        return value & FULL_WORD
    name = register(operand)
    if name not in GENERAL:
        return FULL_WORD
    for index, insn in enumerate(instructions):
        if name not in effect(insn).writes:
            continue
        op, _ = opcode(insn)
        if not insn.operands or register(insn.operands[0]) != name:
            break
        if op in EXTENSION_BITS:
            return (1 << EXTENSION_BITS[op]) - 1
        width = immediate(insn.operands[-1])
        if op == "ubfx" and width is not None and 0 < width <= 32:
            return (1 << width) - 1
        if op == "mov" and len(insn.operands) == 2:
            return upper_bound(insn.operands[1], instructions[index + 1:])
        if op == "lsr" and width is not None and 0 <= width <= 32:
            return FULL_WORD >> width
        if op == "and" and width is not None:
            return width & FULL_WORD
        if op == "bic" and width is not None:
            return FULL_WORD ^ (width & FULL_WORD)
        break
    return FULL_WORD


def predicate_proof(flow, original, mutant, body, entries):
    if flow.unknown_flow or flow.unknown_entry or original.op != mutant.op:
        return {}
    if original.op == "b" and original.target is not None and original.target == mutant.target:
        before, after = original.predicate, mutant.predicate
    elif IT.fullmatch(original.op) and len(original.operands) == len(mutant.operands) == 1:
        before, = original.operands
        after, = mutant.operands
    else:
        return {}
    if not before or not after or before == after or original.it_start is not None:
        return {}
    predicates = frozenset(CONDITION_ALIAS.get(condition, condition) for condition in (before, after))
    chain = tuple(previous_instructions(body, flow, original.pc, entries))
    for index, producer in enumerate(chain):
        op, sets = opcode(producer)
        if not sets:
            continue
        measured = {"classification": "equivalent", "flag_source": producer.pc}
        if (op == "add" and predicates in ZERO_CARRY and producer.operands
                and immediate(producer.operands[-1]) == 1):
            return {**measured, "rule": "R-SAMEVAL"}
        if op == "cmp" and len(producer.operands) == 2:
            bounds = [upper_bound(operand, chain[index + 1:]) for operand in producer.operands]
            if predicates in SIGNED_ORDERS and max(bounds) <= 0x7fffffff:
                return {**measured, "rule": "R-RANGE", "unsigned_upper_bounds": bounds}
            if (predicates in ZERO_CARRY and immediate(producer.operands[1]) is not None
                    and bounds[0] <= bounds[1]):
                return {**measured, "rule": "R-RANGE", "unsigned_upper_bounds": bounds}
        break
    return {}


def equal_store_address(flow, original, mutant, body, entries):
    if flow.unknown_flow or flow.unknown_entry or original.op not in {"str", "strb", "strh"}:
        return {}
    if (original.op != mutant.op or len(original.operands) != 2 or len(mutant.operands) != 2
            or original.operands[0] != mutant.operands[0]):
        return {}
    before = STORE_ADDRESS.fullmatch(original.operands[1])
    after = STORE_ADDRESS.fullmatch(mutant.operands[1])
    if before is None or after is None or before[2] != after[2]:
        return {}
    bases = {register(before[1]), register(after[1])}
    if len(bases) != 2 or not bases <= GENERAL:
        return {}
    for prior in previous_instructions(body, flow, original.pc, entries):
        if not bases & effect(prior).writes:
            continue
        if opcode(prior)[0] == "mov" and len(prior.operands) == 2 and bases == set(map(register, prior.operands)):
            return {"rule": "R-SAMEVAL", "classification": "equivalent", "base_copy": prior.pc}
        break
    return {}
