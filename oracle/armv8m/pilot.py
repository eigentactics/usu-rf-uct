# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Differential fixture for the linked RAIL first-channel accessor."""

import itertools
from pathlib import Path
import struct
import tempfile

from elftools.elf.relocation import RelocationSection
from unicorn import UcError, __version__ as unicorn_version

from .engine import PAGE, RAM, execute
from .objects import DRIVER, ELFFile, TARGET, compile_c, read_member

MEMBER = "rail_rf.o"
SYMBOL = "sl_rail_get_first_channel"
SECTION = f".text.{SYMBOL}"
SOURCE = TARGET / "src/first-channel.c"
# These offsets are the three conditional instructions in the pinned body.
BRANCHES = (0, 6, 10)


def code_for(elf):
    index = elf.get_section_index(SECTION)
    section = elf.get_section(index)
    symbol, = elf.get_section_by_name(".symtab").get_symbol_by_name(SYMBOL)
    if symbol["st_shndx"] != index or symbol["st_value"] != 1 or symbol["st_size"] != section["sh_size"]:
        raise ValueError("expected an independent Thumb entry at section offset zero")
    if any(isinstance(s, RelocationSection) and s["sh_info"] == index for s in elf.iter_sections()):
        raise ValueError("leaf fixture requires relocation-free code")
    return section.data()


def case(source, count, channel, fill):
    ram = bytearray([fill] * PAGE)
    handle, config, entry = 0x100, 0x300, 0x500
    struct.pack_into("<I", ram, handle + 220, RAM + config if source == "handle" else 0)
    if source == "explicit":
        # A distinct valid config makes accidental fallback visible.
        alternate, alternate_entry = 0x700, 0x800
        struct.pack_into("<I", ram, handle + 220, RAM + alternate)
        struct.pack_into("<II", ram, alternate + 8, RAM + alternate_entry, 1)
        struct.pack_into("<H", ram, alternate_entry + 14, channel ^ 0x5555)
    struct.pack_into("<II", ram, config + 8, RAM + entry if count else 0, count)
    struct.pack_into("<H", ram, entry + 14, channel)
    return bytes(ram), (RAM + handle, RAM + config if source == "explicit" else 0), fill


def verify(pinned):
    retail = code_for(read_member(pinned[DRIVER], MEMBER))
    with tempfile.TemporaryDirectory() as directory:
        candidate_path = Path(directory) / "first-channel.o"
        compile_c(SOURCE, candidate_path)
        with candidate_path.open("rb") as stream:
            candidate = code_for(ELFFile(stream))

    fixtures = [case("missing", 0, 0, fill) for fill in (0x25, 0xba)]
    fixtures += [case(*args) for args in itertools.product(
        ("explicit", "handle"), (0, 1, 0x100, 0xffffffff), (0, 11, 26, 0xabcd, 0xffff), (0x25, 0xba))]
    comparisons = []
    branches = {site: set() for site in BRANCHES}
    for fixture in fixtures:
        expected, trace = execute(retail, *fixture)
        actual, _ = execute(candidate, *fixture)
        if actual != expected:
            raise ValueError("first-channel candidate differs in return, saved registers, or memory traffic")
        comparisons.append((fixture, expected))
        for address, next_address in zip(trace, trace[1:]):
            if address in branches:
                branches[address].add(next_address)
    for (_, left), (_, right) in zip(comparisons[::2], comparisons[1::2]):
        if (left.result, left.accesses) != (right.result, right.accesses):
            raise ValueError("retail return or memory traffic depends on unspecified RAM fill")
    both_ways = sum(len(edges) == 2 for edges in branches.values())
    if both_ways != len(BRANCHES):
        raise ValueError("the pilot did not exercise both outcomes at each retail branch")

    def detected(variant):
        for fixture, expected in comparisons:
            try:
                if execute(variant, *fixture)[0] != expected:
                    return True
            except (UcError, ValueError):
                return True
        return False

    if not detected(bytes.fromhex("7047")):  # bx lr
        raise ValueError("empty-body negative control survived")
    tried = len(retail) * 8
    caught = 0
    for byte, bit in itertools.product(range(len(retail)), range(8)):
        mutant = bytearray(retail)
        mutant[byte] ^= 1 << bit
        caught += detected(bytes(mutant))
    return {"engine": f"Unicorn {unicorn_version} Arm M33",
            "cases": len(fixtures), "branch_coverage": f"{both_ways}/{len(BRANCHES)}",
            "empty_body_rejected": True, "mutations": {"tried": tried, "caught": caught, "survivors": tried - caught}}
