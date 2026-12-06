# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""ELF identities, register arguments and fixture inputs for the RAIL driver."""

from collections.abc import Callable, Iterable
from dataclasses import dataclass
from functools import partial
import itertools
from pathlib import Path
import struct

RAM = 0x20000000
PAGE = 4096
FILLS = (0x25, 0xba)
FIRST_CHANNEL = "sl_rail_get_first_channel"
GET_CHANNEL = "sl_rail_get_channel"
TX_POWER = "sli_rail_d3fbd68f6cc2bb245c4d9a2b7306a369"
SYMBOL_RATE = "sli_rail_abc7196ead04976a18289a1791500047"
ASSERT_HELPER = "sli_rail_205167ae842e22724c3f35c6430eeddb"

Fixture = tuple[bytes, tuple[int, ...], int]


@dataclass(frozen=True)
class Call:
    symbol: str
    arguments: tuple[str, ...]


@dataclass(frozen=True)
class Accessor:
    symbol: str
    member: str
    source: str
    arguments: tuple[str, ...]
    branch_sites: tuple[int, ...]
    fixtures: Callable[[], Iterable[Fixture]]
    aliases: tuple[str, ...] = ()
    call: Call | None = None
    command: str | None = None

    @property
    def section(self):
        return f".text.{self.symbol}"

    @property
    def replacement(self):
        return Path(self.source).with_suffix(".o").name

    @property
    def exports(self):
        return (self.symbol, *self.aliases)


def sweep(case, *axes):
    return itertools.starmap(case, itertools.product(*axes, FILLS))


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


def first_channel_cases():
    yield from sweep(first_channel_case, ("missing",), (0,), (0,))
    yield from sweep(first_channel_case, ("explicit", "handle"),
                     (0, 1, 0x100, 0xffffffff), (0, 11, 26, 0xabcd, 0xffff))


def get_channel_case(state, channel, fill):
    ram = bytearray([fill] * PAGE)
    handle, output = 0x100, 0x502
    struct.pack_into("<I", ram, handle + 224, state)
    struct.pack_into("<H", ram, handle + 46, channel)
    return bytes(ram), (RAM + handle, RAM + output), fill


def get_tx_power_cases():
    modes_and_levels = itertools.chain(((mode, mode ^ 0x97) for mode in range(256)),
                                       itertools.product((0, 12), (0, 1, 127, 128, 254, 255)))
    for mode, level in modes_and_levels:
        for fill in FILLS:
            ram = bytearray([fill] * PAGE)
            handle = 0x100
            ram[handle + 304] = mode
            ram[handle + 43] = level
            # Keep a nonzero scratch value in R1 to expose accidental accesses.
            yield bytes(ram), (RAM + handle, RAM + 0x502), fill


def get_symbol_rate_case(mode, numerator, divisor, fill):
    ram = bytearray([fill] * PAGE)
    handle, config = 0x100, 0x300
    struct.pack_into("<I", ram, handle + 228, 0 if mode is None else RAM + config)
    if mode is not None:
        struct.pack_into("<I", ram, config, mode)
    struct.pack_into("<I", ram, config + 32, numerator)
    ram[config + 37] = divisor
    return bytes(ram), (RAM + handle, RAM + 0x502), fill


ACCESSORS = {body.symbol: body for body in (
    Accessor(FIRST_CHANNEL, "rail_rf.o", "first-channel.c", ("handle", "config"), (0, 6, 10), first_channel_cases),
    Accessor(GET_CHANNEL, "rail_rf.o", "get-channel.c", ("handle", "channel_out"), (4, 20),
             partial(sweep, get_channel_case, (0, 1, 0x100, 0x10000, 0x80000000), (0, 25, 26, 0x80ff, 0xfffe, 0xffff)),
             aliases=("RAIL_GetChannel",), command="channel"),
    # The IT instruction has two successors, depending on the comparison.
    Accessor(TX_POWER, "rail_rf_hal.o", "get-tx-power.c", ("handle",), (6,), get_tx_power_cases, command="tx-power"),
    Accessor(SYMBOL_RATE, "rail_rf_hal.o", "get-symbol-rate.c", ("handle",), (6, 12, 18),
             partial(sweep, get_symbol_rate_case, (None, 0, 1, 2, 3, 0x100, 0x80000000, 0xffffffff),
                     (0, 1, 250001, 0x80000000, 0xffffffff), (0, 1, 3, 128, 255)),
             call=Call(ASSERT_HELPER, ("condition", "file_id", "line")), command="symbol-rate"),
)}


def select_accessors(symbols):
    symbols = (symbols,) if isinstance(symbols, str) else tuple(symbols)
    if not symbols or len(set(symbols)) != len(symbols):
        raise ValueError("select at least one accessor and list each symbol only once")
    return tuple(ACCESSORS[symbol] for symbol in symbols)
