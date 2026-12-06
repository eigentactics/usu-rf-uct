# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Differential fixtures for the linked RAIL accessors."""

import itertools
import json
from pathlib import Path
import struct
import tempfile

from elftools.elf.relocation import RelocationSection
from unicorn import UcError, __version__ as unicorn_version

from .accessors import ACCESSORS, FIRST_CHANNEL
from .engine import CODE, execute
from .objects import DRIVER, ELFFile, TARGET, compile_c, read_member

ASSERT_STUB_OFFSET = 0x400
R_ARM_THM_CALL = 10


def code_for(elf, symbol):
    spec = ACCESSORS[symbol]
    index = elf.get_section_index(spec.section)
    section = elf.get_section(index)
    entry, = elf.get_section_by_name(".symtab").get_symbol_by_name(symbol)
    if entry["st_shndx"] != index or entry["st_value"] != 1 or entry["st_size"] != section["sh_size"]:
        raise ValueError("expected an independent Thumb entry at section offset zero")
    relocations = []
    for rels in elf.iter_sections():
        if isinstance(rels, RelocationSection) and rels["sh_info"] == index:
            symbols = elf.get_section(rels["sh_link"])
            for rel in rels.iter_relocations():
                target = symbols.get_symbol(rel["r_info_sym"]).name
                relocations.append((rel["r_offset"], rel["r_info_type"], target, rel.entry.get("r_addend")))
    code = section.data()
    if spec.call is not None:
        (offset, kind, target, addend), = relocations
        if (kind, target, addend) != (R_ARM_THM_CALL, spec.call.symbol, None) or code[offset:offset + 4] != thumb_bl(0, 0):
            raise ValueError(f"expected a Thumb call to {spec.call.symbol} with the default addend")
        return code, offset
    if relocations:
        raise ValueError("leaf fixture requires relocation-free code")
    return code, None


def thumb_bl(address, target):
    displacement = target - (address + 4)
    if displacement & 1 or not -(1 << 24) <= displacement < (1 << 24):
        raise ValueError("Thumb BL target is unaligned or out of range")
    s = (displacement >> 24) & 1
    j1 = 1 ^ s ^ ((displacement >> 23) & 1)
    j2 = 1 ^ s ^ ((displacement >> 22) & 1)
    upper = 0xf000 | (s << 10) | ((displacement >> 12) & 0x3ff)
    lower = 0xd000 | (j1 << 13) | (j2 << 11) | ((displacement >> 1) & 0x7ff)
    return struct.pack("<HH", upper, lower)


def bind_assert_call(code, offset, address, target):
    return code[:offset] + thumb_bl(address + offset, target) + code[offset + 4:]


def verify(pinned, symbol=FIRST_CHANNEL, survivor_file=None):
    spec = ACCESSORS[symbol]
    retail, retail_call = code_for(read_member(pinned[DRIVER], spec.member), symbol)
    with tempfile.TemporaryDirectory() as directory:
        candidate_path = Path(directory) / "candidate.o"
        compile_c(TARGET / "src" / spec.source, candidate_path)
        with candidate_path.open("rb") as stream:
            candidate, candidate_call = code_for(ELFFile(stream), symbol)
    options = {}
    if spec.call is not None:
        retail = bind_assert_call(retail, retail_call, CODE, CODE + ASSERT_STUB_OFFSET)
        candidate = bind_assert_call(candidate, candidate_call, CODE, CODE + ASSERT_STUB_OFFSET)
        options = {"stub_offset": ASSERT_STUB_OFFSET, "stub_argument_count": len(spec.call.arguments)}

    comparisons = []
    branches = {site: set() for site in spec.branch_sites}
    for fixture in spec.fixtures():
        if len(fixture[1]) < len(spec.arguments):
            raise ValueError(f"{symbol} fixture omits ABI register arguments")
        expected, trace = execute(retail, *fixture, **options)
        actual, _ = execute(candidate, *fixture, **options)
        if actual != expected:
            raise ValueError(f"{symbol} differs in return, saved registers, memory traffic, or calls")
        comparisons.append((fixture, expected))
        for address, next_address in zip(trace, trace[1:]):
            if address in branches:
                branches[address].add(next_address)
    for (_, left), (_, right) in zip(comparisons[::2], comparisons[1::2]):
        if (left.result, left.accesses, left.calls) != (right.result, right.accesses, right.calls):
            raise ValueError("retail return, memory traffic, or calls depend on unspecified RAM fill")
    both_ways = sum(len(edges) == 2 for edges in branches.values())
    if both_ways != len(branches):
        raise ValueError("the pilot did not exercise both outcomes at each retail branch")

    def detected(variant):
        for fixture, expected in comparisons:
            try:
                if execute(variant, *fixture, **options)[0] != expected:
                    return True
            except (UcError, ValueError):
                return True
        return False

    if not detected(bytes.fromhex("7047")):  # bx lr
        raise ValueError("empty-body negative control survived")
    tried = len(retail) * 8
    survivors = []
    for byte, bit in itertools.product(range(len(retail)), range(8)):
        mutant = bytearray(retail)
        mutant[byte] ^= 1 << bit
        if not detected(bytes(mutant)):
            survivors.append({"byte_offset": byte, "bit": bit})
    if survivor_file is not None:
        survivor_file.write_text(json.dumps(survivors, indent=2) + "\n")
    return {"engine": f"Unicorn {unicorn_version} Arm M33",
            "cases": len(comparisons), "branch_coverage": f"{both_ways}/{len(branches)}",
            "empty_body_rejected": True, "mutations": {"tried": tried, "caught": tried - len(survivors),
                                                         "survivors": len(survivors)}}
