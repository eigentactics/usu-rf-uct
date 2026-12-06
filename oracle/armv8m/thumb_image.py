# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Linked Arm M-profile call and address evidence for mutation review."""

from bisect import bisect_right
from collections import defaultdict
from dataclasses import dataclass, replace
from pathlib import Path
import re
import struct
import subprocess

from .objects import ELFFile, allocated, digest
from .thumb_flow import (AAPCS_RETURN, GENERAL, IPA_SCRATCH, MACHINE, OPAQUE, SAVED, TableBranch, analyze, effect,
                         immediate, is_return, parse_listing, register, summarize)


@dataclass(frozen=True)
class Function:
    pc: int
    size: int
    names: tuple[str, ...]


@dataclass(frozen=True)
class Inbound:
    pc: int
    kind: str


@dataclass(frozen=True)
class PointerSource:
    value: int
    words: tuple[int, ...]
    instructions: tuple[int, ...]
    writable: bool
    assumed_preserved_at: tuple[int, ...] = ()


def register_offset(operand):
    match = re.fullmatch(r"\[(r\d+)(?:, (#-?(?:0x[0-9a-f]+|\d+)))?\]", operand)
    if match:
        return match[1], immediate(match[2]) if match[2] else 0
    return None


class Image:
    def __init__(self, path, *, link_map=None):
        self.path = Path(path)
        self.sha256 = digest(self.path)
        names = defaultdict(list)
        sizes = {}
        self.sections = []
        self.roots = set()
        self.address_words = set()
        self.low_words = defaultdict(set)
        self.high_words = defaultdict(set)
        executable_sections = set()
        with self.path.open("rb") as source:
            elf = ELFFile(source)
            if elf["e_type"] != "ET_EXEC" or elf["e_machine"] != "EM_ARM" or not elf.little_endian:
                raise ValueError("expected a linked little-endian Arm executable")
            symbols = elf.get_section_by_name(".symtab")
            if symbols is None:
                raise ValueError("the linked image needs its symbol table")
            self.roots.add(elf["e_entry"] & ~1)
            vectors = elf.get_section_by_name(".vectors")
            if vectors is None or len(vectors.data()) % 4:
                raise ValueError("the linked image needs an aligned Arm M-profile vector table")
            self.roots.update(value & ~1 for value, in struct.iter_unpack("<I", vectors.data()[4:]) if value)
            self.symbols = {}
            for symbol in symbols.iter_symbols():
                if (symbol["st_info"]["type"] == "STT_FUNC" and isinstance(symbol["st_shndx"], int)
                        and symbol["st_value"] & 1 and symbol.name):
                    pc = symbol["st_value"] & ~1
                    self.symbols.setdefault(symbol.name, set()).add(pc)
                    if symbol["st_size"]:
                        names[pc].append(symbol.name)
                        sizes[pc] = max(sizes.get(pc, 0), symbol["st_size"])
            for section in allocated(elf).values():
                if section["sh_flags"] & 4:
                    executable_sections.add(section.name)
                if section["sh_type"] == "SHT_NOBITS":
                    continue
                start = section["sh_addr"]
                data = section.data()
                self.sections.append((start, data, not section["sh_flags"] & 1))
                aligned = (-start) & 3
                end = aligned + (len(data) - aligned) // 4 * 4
                self.address_words.update(value for value, in struct.iter_unpack("<I", data[aligned:end]) if value & 1)

        listing = subprocess.check_output(["arm-none-eabi-objdump", "-d", "-M", "reg-names-std", self.path], text=True)
        self.instructions = parse_listing(listing)
        self.functions = {pc: Function(pc, sizes[pc], tuple(names[pc])) for pc in sizes}
        self.starts = sorted(self.functions)
        self.input_objects = {}
        self.link_map_sha256 = None
        if link_map is not None:
            from tools.link_owners import map_ranges, owner

            link_map = Path(link_map)
            map_text = link_map.read_text()
            heading = "Linker script and memory map\n"
            map_body = map_text.split(heading, 1)[1].split("Cross Reference Table\n", 1)[0]
            # Non-allocated debug sections can overlap executable VMAs in a GNU map.
            code_sections = []
            for entry in re.split(r"(?m)^(?=\S)", map_body):
                name = re.match(r"\S+", entry)
                if name and name[0] in executable_sections:
                    code_sections.append(entry)
            code_map = "".join(code_sections)
            ranges = map_ranges(heading + code_map)
            starts = [first for first, _, _ in ranges]
            map_symbols = defaultdict(set)
            for address, name in re.findall(r"^[ \t]+0x([0-9a-f]+)[ \t]+(\S+)[ \t]*$", code_map, re.M):
                if name in self.symbols:
                    map_symbols[name].add(int(address, 16))
            for pc, function in self.functions.items():
                source = owner(ranges, starts, pc)
                if (source is not None and owner(ranges, starts, pc + function.size - 1) == source
                        and any(map_symbols[name] == {pc} for name in function.names)):
                    self.input_objects[pc] = source
            self.link_map_sha256 = digest(link_map)
        self.inbound = defaultdict(list)
        self.materialized = set()
        self.previous = {}
        for insn in self.instructions.values():
            self.previous[insn.next] = insn
            target = insn.target
            if target is not None:
                self.inbound[target].append(Inbound(insn.pc, insn.op))
            if len(insn.operands) < 2:
                continue
            value = immediate(insn.operands[-1])
            first = register(insn.operands[0])
            if value is None or first is None:
                continue
            if insn.op == "movw":
                self.low_words[first].add(value)
            elif insn.op == "movt":
                self.high_words[first].add(value)
            elif insn.op in {"mov", "movs"} and value & 1:
                self.materialized.add(value)
            elif insn.op in {"add", "addw", "sub", "subw"} and insn.operands[1] == "pc":
                delta = -value if insn.op.startswith("sub") else value
                self.materialized.add((((insn.pc + 4) & ~3) + delta) | 1)

        self._effects = {}
        self._flows = {}
        self._bodies = {}
        self._indirect_calls = {}
        self._return_observations = {}
        self._pointer_entries = None

    def symbol_address(self, name):
        candidates = self.symbols.get(name, set())
        if len(candidates) != 1:
            raise ValueError(f"expected one linked Thumb symbol for {name}")
        return next(iter(candidates))

    def function(self, name):
        pc = self.symbol_address(name)
        if pc not in self.functions:
            raise ValueError(f"linked body has no declared size for {name}")
        return self.functions[pc]

    def owner(self, pc):
        index = bisect_right(self.starts, pc) - 1
        if index >= 0:
            function = self.functions[self.starts[index]]
            if pc < function.pc + function.size:
                return function
        return None

    def bytes_at(self, pc, size, *, immutable=False):
        for start, data, readonly in self.sections:
            offset = pc - start
            if 0 <= offset <= len(data) - size and (readonly or not immutable):
                return data[offset:offset + size]
        return None

    def body(self, function):
        if function.pc not in self._bodies:
            self._bodies[function.pc] = {
                pc: self.instructions[pc] for pc in range(function.pc, function.pc + function.size, 2)
                if pc in self.instructions
            }
        return self._bodies[function.pc]

    def _address_taken(self, pc):
        value = pc | 1
        if value in self.address_words or value in self.materialized:
            return True
        return any((value & 0xffff) in values and (value >> 16) in self.high_words[reg]
                   for reg, values in self.low_words.items())

    def alternate_entries(self, function):
        return tuple(pc for pc in range(function.pc + 2, function.pc + function.size, 2)
                     if self._address_taken(pc) or pc in self.roots or any(
                         not function.pc <= source.pc < function.pc + function.size for source in self.inbound[pc]
                     ))

    def branch_targets(self, function):
        return self.direct_targets(function) | self.immutable_targets(function)

    def direct_targets(self, function):
        return frozenset(insn.target for insn in self.body(function).values() if insn.target is not None)

    def immutable_value(self, function, before, name, remaining=16):
        """Resolve a register along an unbroken, single-entry instruction chain."""
        if (remaining == 0 or before == function.pc or self.inbound[before]
                or before in self.roots or self._address_taken(before)):
            return None
        previous = self.previous.get(before)
        if (previous is None or previous.pc < function.pc or previous.predicate or is_return(previous)
                or previous.op in {"b", "cbz", "cbnz", "bl", "blx", "bx", "blxns", "bxns", "tbb", "tbh"}):
            return None
        action = effect(previous)
        if action is OPAQUE or "pc" in action.writes:
            return None
        if name not in action.writes:
            return self.immutable_value(function, previous.pc, name, remaining - 1)
        operands = previous.operands
        if len(operands) == 2 and register(operands[0]) == name:
            if previous.op in {"mov", "movs", "movw"}:
                source = register(operands[1])
                if source is not None:
                    return self.immutable_value(function, previous.pc, source, remaining - 1)
                return immediate(operands[1])
            if previous.op == "movt":
                low = self.immutable_value(function, previous.pc, name, remaining - 1)
                high = immediate(operands[1])
                if low is not None and high is not None:
                    return (low & 0xffff) | (high << 16)
            if previous.op == "ldr":
                address = previous.literal
                if address is None:
                    indirect = register_offset(operands[1])
                    if indirect is not None:
                        source, displacement = indirect
                        base = self.immutable_value(function, previous.pc, source, remaining - 1)
                        if base is not None:
                            address = (base + displacement) & 0xffffffff
                if address is not None:
                    data = self.bytes_at(address, 4, immutable=True)
                    if data is not None:
                        return int.from_bytes(data, "little")
        return None

    def pointer_word(self, address, instruction, base=None):
        data = self.bytes_at(address, 4)
        if data is None:
            return None
        writable = self.bytes_at(address, 4, immutable=True) is None
        return PointerSource(int.from_bytes(data, "little"),
                             (*base.words, address) if base else (address,),
                             (*base.instructions, instruction) if base else (instruction,),
                             writable or bool(base and base.writable),
                             base.assumed_preserved_at if base else ())

    def preserves_register(self, target, name):
        # Only use closed leaf summaries here. An arbitrary call can change
        # the pointer or lead to another callback even when its ABI saves it.
        if target not in self.functions or name == "lr":
            return False
        function = self.functions[target]
        flow = self.flow(function)
        if flow.unknown_flow or flow.unknown_entry:
            return False
        body = self.body(function)
        return all(body[pc].op not in {"bl", "blx", "blxns"} and
                   (body[pc].target is None or body[pc].target in body) and
                   name not in effect(body[pc]).writes for pc in flow.reachable)

    def pointer_sources(self, transfer, name):
        """Find candidate pointer loads along bounded linked predecessor paths."""
        remaining = 128
        seen = set()

        def trace(before, register_name):
            nonlocal remaining
            key = before, register_name
            if key in seen or remaining == 0:
                return
            seen.add(key)
            remaining -= 1
            function = self.owner(before)
            if function is None:
                return
            if before == function.pc and register_name in {"r0", "r1", "r2", "r3"}:
                for incoming in self.inbound[before]:
                    if incoming.kind in {"b", "bl"} and self.owner(incoming.pc) != function:
                        for source in trace(incoming.pc, register_name):
                            yield replace(source, instructions=(*source.instructions, incoming.pc))
            for incoming in self.inbound[before]:
                if incoming.kind in {"b", "cbz", "cbnz"} and self.owner(incoming.pc) == function:
                    yield from trace(incoming.pc, register_name)
            previous = self.previous.get(before)
            if previous is None or previous.pc < function.pc or previous.op.startswith("."):
                return
            action = effect(previous)
            if (not previous.predicate and (is_return(previous) or "pc" in action.writes
                                            or previous.op in {"b", "bx", "bxns", "tbb", "tbh"})):
                return
            if previous.op in {"bl", "blx", "blxns"}:
                if self.preserves_register(previous.target, register_name):
                    yield from trace(previous.pc, register_name)
                elif previous.target is None and register_name in SAVED & GENERAL:
                    # The ABI provides a possible origin. Keep the assumption
                    # in the report until the intervening target is known.
                    for source in trace(previous.pc, register_name):
                        yield replace(source, assumed_preserved_at=(*source.assumed_preserved_at, previous.pc))
                return
            if action is OPAQUE:
                return
            if previous.predicate or register_name not in action.writes:
                yield from trace(previous.pc, register_name)
            operands = previous.operands
            if len(operands) != 2 or register(operands[0]) != register_name:
                return
            if previous.op == "mov" and (source_register := register(operands[1])):
                yield from trace(previous.pc, source_register)
            if previous.op != "ldr":
                return
            if previous.literal is not None:
                source = self.pointer_word(previous.literal, previous.pc)
                if source is not None:
                    yield source
                return
            indirect = register_offset(operands[1])
            if indirect:
                source_register, displacement = indirect
                for base in trace(previous.pc, source_register):
                    source = self.pointer_word(base.value + displacement, previous.pc, base)
                    if source is not None:
                        yield source

        return set(trace(transfer.pc, name))

    def indirect_entries(self, function):
        """Report traced transfers, including mutable initializers as candidates."""
        if not self._address_taken(function.pc):
            return ()
        if self._pointer_entries is None:
            self._pointer_entries = defaultdict(list)
            for insn in self.instructions.values():
                if insn.op not in {"blx", "blxns", "bx", "bxns"} or not insn.operands:
                    continue
                name = register(insn.operands[0])
                if name is None or name == "lr":
                    continue
                sources = sorted(self.pointer_sources(insn, name),
                                 key=lambda source: (source.words, source.instructions, source.assumed_preserved_at))
                for source in sources:
                    address = source.value & ~1
                    if source.value & 1 and address in self.functions:
                        self._pointer_entries[address].append({
                            "transfer": insn.pc, "operation": insn.op, "pointer_loads": source.instructions,
                            "pointer_words": source.words, "writable_initializer": source.writable,
                            "assumed_preserved_at": source.assumed_preserved_at,
                        })
        return tuple(self._pointer_entries[function.pc])

    def indirect_calls(self, function):
        if function.pc in self._indirect_calls:
            return self._indirect_calls[function.pc]
        body = self.body(function)
        resolved = {}
        for insn in body.values():
            if insn.op not in {"blx", "blxns", "bx", "bxns"} or insn.operands == ("lr",) or not insn.operands:
                continue
            register_name = register(insn.operands[0])
            if register_name is None or insn.predicate:
                continue
            value = self.immutable_value(function, insn.pc, register_name)
            if value is not None and value & 1 and value & ~1 in self.functions:
                resolved[insn.pc] = value & ~1
        self._indirect_calls[function.pc] = resolved
        return resolved

    def immutable_targets(self, function):
        return frozenset(self.indirect_calls(function).values())

    def table_branches(self, function):
        body = self.body(function)
        predecessor = {instruction.next: instruction for instruction in body.values()}
        output = {}
        for insn in body.values():
            if insn.op not in {"tbb", "tbh"} or insn.predicate or insn.pc % 2 or not insn.operands:
                continue
            match = re.fullmatch(r"\[pc,\s*(r\d+)(?:,\s*lsl #1)?\]", insn.operands[0])
            guard = predecessor.get(insn.pc)
            if not match or guard is None or guard.op != "b" or guard.predicate != "hi":
                continue
            if any(self.inbound[pc] or pc in self.roots or self._address_taken(pc) for pc in (guard.pc, insn.pc)):
                continue
            compare = predecessor.get(guard.pc)
            if compare is None or compare.op != "cmp" or compare.predicate or len(compare.operands) != 2:
                continue
            count = immediate(compare.operands[1])
            if compare.operands[0] != match[1] or count is None or not 0 <= count <= 255:
                continue
            width = 1 if insn.op == "tbb" else 2
            size = (count + 1) * width
            if guard.target is None or insn.pc <= guard.target < insn.next + size:
                continue
            # For Rn == PC the table starts at the instruction address plus four.
            data = self.bytes_at(insn.next, size, immutable=True)
            if data is None:
                continue
            offsets = struct.iter_unpack("B" if width == 1 else "<H", data)
            targets = tuple(insn.next + 2 * value for value, in offsets)
            if all(pc >= insn.next + size and pc in body and not body[pc].op.startswith(".") for pc in targets):
                output[insn.pc] = TableBranch(insn.next, size, targets)
        return output

    def summary(self, target, pending=()):
        if target in self._effects:
            return self._effects[target]
        if target not in self.functions or target in pending or len(pending) >= 16:
            return OPAQUE
        function = self.functions[target]
        indirect = self.indirect_calls(function)
        callees = {address: self.summary(address, (*pending, target))
                   for address in self.direct_targets(function) | frozenset(indirect.values()) if address != target}
        result = summarize(self.body(function), target, callees=callees, indirect=indirect,
                           tables=self.table_branches(function))
        self._effects[target] = result
        return result

    def flow(self, function, *, exits=AAPCS_RETURN):
        key = function.pc, exits
        if key not in self._flows:
            indirect = self.indirect_calls(function)
            calls = {address: self.summary(address) for address in self.branch_targets(function)}
            self._flows[key] = analyze(self.body(function), function.pc, exits=exits, callees=calls,
                                       indirect=indirect, entries=self.alternate_entries(function),
                                       tables=self.table_branches(function))
        return self._flows[key]

    def normal_lr_at(self, function, pc):
        flow = self.flow(function)
        if pc not in flow.reachable or flow.unknown_flow or self.alternate_entries(function):
            return False
        pending = [function.pc]
        contaminated = set()
        visited = set()
        body = self.body(function)
        while pending:
            address = pending.pop()
            instruction = body[address]
            if address in visited:
                continue
            visited.add(address)
            uncertain = (instruction.op in {"bl", "blx", "blxns"} or effect(instruction) is OPAQUE
                         or "lr" in effect(instruction).writes or address in contaminated)
            for successor in flow.successors[address]:
                if uncertain and successor not in contaminated:
                    contaminated.add(successor)
                    visited.discard(successor)
                pending.append(successor)
        return pc not in contaminated

    def observed_on_return(self, function, pending=()):
        """Find register and flag observations after direct calls and tail returns."""
        pc = function.pc
        if pc in self._return_observations:
            return self._return_observations[pc]
        sites = self.inbound[pc]
        if (not sites or pc in self.roots or self._address_taken(pc) or self.alternate_entries(function)
                or pc in pending or len(pending) >= 16):
            return MACHINE
        observed = AAPCS_RETURN
        for site in sites:
            parent = self.owner(site.pc)
            if parent is None:
                return MACHINE
            returned = self.observed_on_return(parent, (*pending, pc))
            flow = self.flow(parent, exits=returned)
            if site.pc not in flow.reachable:
                return MACHINE
            if site.kind in {"bl", "blx"}:
                returned = flow.live_out[site.pc]
            elif site.kind not in {"b", "cbz", "cbnz"}:
                return MACHINE
            caller_object, callee_object = self.input_objects.get(parent.pc), self.input_objects.get(pc)
            if caller_object and callee_object and caller_object != callee_object:
                # Apply the ABI boundary at every edge, including intervening tail transfers.
                returned -= IPA_SCRATCH
            observed |= returned
        self._return_observations[pc] = observed
        return observed

    def ordinary_entry(self, function, *, dead_lr=False, pending=()):
        """Check known inbound paths for normal Thumb LR and optionally dead old LR."""
        pc = function.pc
        if (pc in self.roots or self._address_taken(pc) or self.alternate_entries(function)
                or pc in pending or len(pending) >= 16):
            return ()
        sites = self.inbound[pc]
        if not sites:
            return ()
        calls = []
        for site in sites:
            parent = self.owner(site.pc)
            if parent is None or site.pc not in self.flow(parent).reachable:
                return ()
            if site.kind == "bl":
                if dead_lr and "lr" in self.flow(parent, exits=self.observed_on_return(parent)).live_out[site.pc]:
                    return ()
                calls.append(site.pc)
            elif site.kind in {"b", "cbz", "cbnz"} and self.normal_lr_at(parent, site.pc):
                upstream = self.ordinary_entry(parent, dead_lr=dead_lr, pending=(*pending, pc))
                if not upstream:
                    return ()
                calls.extend(upstream)
            else:
                return ()
        return tuple(sorted(set(calls)))
