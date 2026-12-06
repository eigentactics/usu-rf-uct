# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Differential fixtures for the linked RAIL accessors."""

import itertools
import json
from pathlib import Path
from random import Random
import struct
import tempfile
import time

from elftools.elf.relocation import RelocationSection
from unicorn import UcError, __version__ as unicorn_version

from .accessors import ACCESSORS, FIRST_CHANNEL
from .engine import CODE, STUB_OFFSET, default_entry_flags, execute
from .objects import DRIVER, ELFFile, TARGET, compile_c, read_member
from .spec import survivor_positions_sha256

R_ARM_ABS32 = 2
R_ARM_THM_CALL = 10
R_ARM_THM_JUMP24 = 30
# Vary both the body address and the displacement of its calls.
EXECUTION_LAYOUTS = ((CODE, STUB_OFFSET), (0x4000, 0x600))


def code_for(elf, symbol):
    spec = ACCESSORS[symbol]
    index = elf.get_section_index(spec.section)
    section = elf.get_section(index)
    entry, = elf.get_section_by_name(".symtab").get_symbol_by_name(symbol)
    size = entry["st_size"]
    code = section.data()[:size]
    padding = section.data()[size:]
    if (entry["st_shndx"] != index or entry["st_value"] != 1 or not 0 < size <= section["sh_size"]
            or padding not in (b"", bytes.fromhex("00bf"), bytes(2))):
        raise ValueError("expected an independent Thumb entry at section offset zero")
    calls = {call.symbol for call in spec.calls if not call.indirect}
    globals_by_section = {global_.local_section: global_.symbol for global_ in spec.globals
                          if global_.local_section is not None}
    globals_by_name = {global_.symbol for global_ in spec.globals}
    relocations = []
    for rels in elf.iter_sections():
        if isinstance(rels, RelocationSection) and rels["sh_info"] == index:
            symbols = elf.get_section(rels["sh_link"])
            for rel in rels.iter_relocations():
                target = symbols.get_symbol(rel["r_info_sym"])
                name = target.name
                offset, kind = rel["r_offset"], rel["r_info_type"]
                if target["st_info"]["type"] == "STT_SECTION":
                    section_name = elf.get_section(target["st_shndx"]).name
                    name = globals_by_section.get(section_name, section_name)
                if kind == R_ARM_ABS32 and name in globals_by_name:
                    placeholder = bytes(4)
                elif kind in (R_ARM_THM_CALL, R_ARM_THM_JUMP24) and name in calls:
                    placeholder = thumb_branch(0, 0, link=kind == R_ARM_THM_CALL)
                else:
                    raise ValueError(f"unexpected relocation in {symbol} to {name}")
                if rel.is_RELA() or code[offset:offset + 4] != placeholder:
                    raise ValueError(f"unexpected relocation addend in {symbol} to {name}")
                relocations.append((offset, kind, name))
    if {name for _, _, name in relocations} != calls | globals_by_name:
        raise ValueError(f"unexpected relocation targets in {symbol}")
    return code, relocations


def thumb_branch(address, target, *, link):
    displacement = target - (address + 4)
    if displacement & 1 or not -(1 << 24) <= displacement < (1 << 24):
        raise ValueError("Thumb branch target is unaligned or out of range")
    s = (displacement >> 24) & 1
    j1 = 1 ^ s ^ ((displacement >> 23) & 1)
    j2 = 1 ^ s ^ ((displacement >> 22) & 1)
    upper = 0xf000 | (s << 10) | ((displacement >> 12) & 0x3ff)
    lower = (0xd000 if link else 0x9000) | (j1 << 13) | (j2 << 11) | ((displacement >> 1) & 0x7ff)
    return struct.pack("<HH", upper, lower)


def bind(code, relocations, address, targets):
    result = bytearray(code)
    for offset, kind, name in relocations:
        target = targets[name]
        if kind == R_ARM_ABS32:
            struct.pack_into("<I", result, offset, target)
        else:
            result[offset:offset + 4] = thumb_branch(address + offset, target, link=kind == R_ARM_THM_CALL)
    return bytes(result)


def varied_entry_flags(fixtures, private_frame):
    random = Random(0)
    for left, right in zip(fixtures[::2], fixtures[1::2], strict=True):
        # Keep the RAM-fill pairing while trying both carry values for each
        # input and varying the remaining NZCV flags reproducibly.
        mask = (random.getrandbits(4) | 2) << 28
        for fixture in (left, right):
            flags = fixture.entry_flags
            if flags is None:
                flags = default_entry_flags(fixture.fill, private_frame or len(fixture.registers) > 4)
            yield fixture._replace(entry_flags=flags ^ mask)


def verify(pinned, symbol=FIRST_CHANNEL, survivor_file=None):
    spec = ACCESSORS[symbol]
    retail, retail_relocations = code_for(read_member(pinned[DRIVER], spec.member), symbol)
    with tempfile.TemporaryDirectory() as directory:
        candidate_path = Path(directory) / "candidate.o"
        compile_c(TARGET / "src" / spec.source, candidate_path)
        with candidate_path.open("rb") as stream:
            candidate, candidate_relocations = code_for(ELFFile(stream), symbol)
    options = {"result_words": spec.result_words, "calls": spec.calls, "instruction_budget": spec.instruction_budget,
               "relocated_data": bool(spec.globals), "private_frame": spec.private_frame,
               "resume_after_it_store": spec.resume_after_it_store}
    comparisons = []
    fixtures = tuple(spec.fixtures())
    execution_cases = (*fixtures, *varied_entry_flags(fixtures, bool(spec.calls or spec.private_frame)))
    successors = {site: 2 for site in spec.branch_sites} | dict(spec.jump_sites)
    branches = {site: set() for site in successors}
    for code_base, stub_offset in (*EXECUTION_LAYOUTS, *spec.additional_layouts):
        layout = dict(options, code_base=code_base, stub_offset=stub_offset)
        targets = {global_.symbol: global_.address for global_ in spec.globals}
        targets.update({call.symbol: code_base + stub_offset + index * 2 for index, call in enumerate(spec.calls)})
        original = bind(retail, retail_relocations, code_base, targets)
        replacement = bind(candidate, candidate_relocations, code_base, targets)
        observations = []
        for fixture in execution_cases:
            if len(fixture.registers) < len(spec.arguments):
                raise ValueError(f"{symbol} fixture omits ABI arguments")
            expected, trace = execute(original, *fixture, **layout)
            actual, _ = execute(replacement, *fixture, **layout)
            if actual != expected:
                raise ValueError(f"{symbol} differs in return, saved registers, memory traffic, or calls")
            observations.append(expected)
            for address, next_address in zip(trace, trace[1:]):
                if address in branches:
                    branches[address].add(next_address)
        for left, right in zip(observations[::2], observations[1::2]):
            if (left.result, left.accesses, left.calls) != (right.result, right.accesses, right.calls):
                raise ValueError("retail return, memory traffic, or calls depend on unspecified RAM fill")
        comparisons.append((original, layout, observations))

    covered = sum(len(edges) == successors[site] for site, edges in branches.items())
    if covered != len(branches):
        raise ValueError("the pilot did not exercise all outcomes at each retail branch")

    def detected(variant, observations, layout):
        for fixture, expected in zip(execution_cases, observations):
            try:
                actual, _ = execute(variant, *fixture, **layout)
            except (UcError, ValueError):
                return True
            if actual != expected:
                return True
        return False

    empty = bytes.fromhex("7047")  # bx lr
    if not all(detected(empty, observations, layout) for _, layout, observations in comparisons):
        raise ValueError("empty-body negative control survived")
    tried = len(retail) * 8
    survivors = []
    for byte, bit in itertools.product(range(len(retail)), range(8)):
        killed = []
        for original, layout, observations in comparisons:
            mutant = bytearray(original)
            mutant[byte] ^= 1 << bit
            killed.append(detected(bytes(mutant), observations, layout))
        if not any(killed):
            survivors.append({"byte_offset": byte, "bit": bit})
    if survivor_file is not None:
        survivor_file.write_text(json.dumps(survivors, indent=2) + "\n")
    survivor_digest = survivor_positions_sha256((site["byte_offset"], site["bit"]) for site in survivors)
    return {"engine": f"Unicorn {unicorn_version} Arm M33",
            "cases": len(fixtures), "branch_coverage": f"{covered}/{len(branches)}",
            "empty_body_rejected": True, "mutations": {
                "tried": tried, "caught": tried - len(survivors), "survivors": len(survivors),
                "survivor_positions_sha256": survivor_digest}}


def timed_report(pinned, symbol, survivor_file):
    started = time.perf_counter()
    report = verify(pinned, symbol, survivor_file)
    return {"report": report, "oracle_seconds": round(time.perf_counter() - started, 3)}
