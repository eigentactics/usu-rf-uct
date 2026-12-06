# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Differential fixtures for the RAIL channel and power accessors."""

import itertools
import json
from pathlib import Path
import struct
import tempfile

from elftools.elf.relocation import RelocationSection
from unicorn import UcError, __version__ as unicorn_version

from .engine import PAGE, RAM, execute
from .objects import DRIVER, ELFFile, TARGET, compile_c, read_member

MEMBER = "rail_rf.o"
FIRST_CHANNEL = "sl_rail_get_first_channel"
GET_CHANNEL = "sl_rail_get_channel"
TX_POWER = "sli_rail_d3fbd68f6cc2bb245c4d9a2b7306a369"
TX_POWER_MEMBER = "rail_rf_hal.o"
ACCESSOR_NAMES = (FIRST_CHANNEL, GET_CHANNEL, TX_POWER)
FILLS = (0x25, 0xba)


def code_for(elf, symbol):
    index = elf.get_section_index(f".text.{symbol}")
    section = elf.get_section(index)
    symbol, = elf.get_section_by_name(".symtab").get_symbol_by_name(symbol)
    if symbol["st_shndx"] != index or symbol["st_value"] != 1 or symbol["st_size"] != section["sh_size"]:
        raise ValueError("expected an independent Thumb entry at section offset zero")
    if any(isinstance(s, RelocationSection) and s["sh_info"] == index for s in elf.iter_sections()):
        raise ValueError("leaf fixture requires relocation-free code")
    return section.data()


def first_channel_case(source, count, channel, fill):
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


def get_channel_case(state, channel, fill):
    ram = bytearray([fill] * PAGE)
    handle, output = 0x100, 0x502
    struct.pack_into("<I", ram, handle + 224, state)
    struct.pack_into("<H", ram, handle + 46, channel)
    return bytes(ram), (RAM + handle, RAM + output), fill


def get_tx_power_case(mode, level, fill):
    ram = bytearray([fill] * PAGE)
    handle = 0x100
    ram[handle + 304] = mode
    ram[handle + 43] = level
    return bytes(ram), (RAM + handle, RAM + 0x502), fill


def verify(pinned, symbol=FIRST_CHANNEL, survivor_file=None):
    member = MEMBER
    if symbol == FIRST_CHANNEL:
        source, branch_sites = "first-channel.c", (0, 6, 10)
        fixtures = [first_channel_case("missing", 0, 0, fill) for fill in FILLS]
        fixtures += [first_channel_case(*args) for args in itertools.product(
            ("explicit", "handle"), (0, 1, 0x100, 0xffffffff), (0, 11, 26, 0xabcd, 0xffff), FILLS)]
    elif symbol == GET_CHANNEL:
        source, branch_sites = "get-channel.c", (4, 20)
        fixtures = [get_channel_case(*args) for args in itertools.product(
            (0, 1, 0x100, 0x10000, 0x80000000), (0, 25, 26, 0x80ff, 0xfffe, 0xffff), FILLS)]
    elif symbol == TX_POWER:
        member, source = TX_POWER_MEMBER, "get-tx-power.c"
        # The IT instruction has two successors, depending on the preceding comparison.
        branch_sites = (6,)
        modes_and_levels = itertools.chain(((mode, mode ^ 0x97) for mode in range(256)),
                                           itertools.product((0, 12), (0, 1, 127, 128, 254, 255)))
        fixtures = [get_tx_power_case(mode, level, fill) for mode, level in modes_and_levels for fill in FILLS]
    else:
        raise ValueError(f"unsupported channel accessor: {symbol}")

    retail = code_for(read_member(pinned[DRIVER], member), symbol)
    with tempfile.TemporaryDirectory() as directory:
        candidate_path = Path(directory) / "candidate.o"
        compile_c(TARGET / "src" / source, candidate_path)
        with candidate_path.open("rb") as stream:
            candidate = code_for(ELFFile(stream), symbol)

    comparisons = []
    branches = {site: set() for site in branch_sites}
    for fixture in fixtures:
        expected, trace = execute(retail, *fixture)
        actual, _ = execute(candidate, *fixture)
        if actual != expected:
            raise ValueError(f"{symbol} differs in return, saved registers, or memory traffic")
        comparisons.append((fixture, expected))
        for address, next_address in zip(trace, trace[1:]):
            if address in branches:
                branches[address].add(next_address)
    for (_, left), (_, right) in zip(comparisons[::2], comparisons[1::2]):
        if (left.result, left.accesses) != (right.result, right.accesses):
            raise ValueError("retail return or memory traffic depends on unspecified RAM fill")
    both_ways = sum(len(edges) == 2 for edges in branches.values())
    if both_ways != len(branch_sites):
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
    survivors = []
    for byte, bit in itertools.product(range(len(retail)), range(8)):
        mutant = bytearray(retail)
        mutant[byte] ^= 1 << bit
        if not detected(bytes(mutant)):
            survivors.append({"byte_offset": byte, "bit": bit})
    if survivor_file is not None:
        survivor_file.write_text(json.dumps(survivors, indent=2) + "\n")
    return {"engine": f"Unicorn {unicorn_version} Arm M33",
            "cases": len(fixtures), "branch_coverage": f"{both_ways}/{len(branch_sites)}",
            "empty_body_rejected": True, "mutations": {"tried": tried, "caught": tried - len(survivors),
                                                         "survivors": len(survivors)}}
