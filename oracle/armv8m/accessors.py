# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""ELF identities, register arguments and fixture inputs for the RAIL driver."""

from collections.abc import Callable, Iterable
from dataclasses import dataclass
from functools import partial
import itertools
from pathlib import Path
import struct
from typing import NamedTuple

RAM = 0x20000000
PAGE = 4096
FILLS = (0x25, 0xba)
FIRST_CHANNEL = "sl_rail_get_first_channel"
GET_CHANNEL = "sl_rail_get_channel"
TX_POWER = "sli_rail_d3fbd68f6cc2bb245c4d9a2b7306a369"
SYMBOL_RATE = "sli_rail_abc7196ead04976a18289a1791500047"
ASSERT_HELPER = "sli_rail_205167ae842e22724c3f35c6430eeddb"
ENTER_CRITICAL = "CORE_EnterCritical"
EXIT_CRITICAL = "CORE_ExitCritical"
ACTIVE_HANDLE = "RAIL_ActiveHandle"
RADIO_REVISION = "sli_rail_125ec31d46a455a6cd0914d6eaef7418"
RADIO_MODE = "sli_rail_99f0e717b1ae5f07aeace88464176fa9"
SAVED_RADIO_MASK = "sli_rail_d3a45fc9a8ad0fa2b72f0be139df9c40"
EVENT_CALLBACK = "sli_rail_c2ebb58c255149521632f3eb823e4fcc"
RADIO_CALLBACKS = "sli_rail_e249e111bd82b72456bdb4a8b657bbcc"
RADIO_CONDITION = "sli_rail_5cc919fc20dd52f2d4dcd0fd622a0329"
APPLY_RAC_FLAG = "sli_rail_a06f36e75bf41143ad151f38401105ae"
TX_POWER_CACHE = "sli_rail_fe6dadac3f4db73f5693b947d395ca72"
PA_MIN = "sli_rail_f39e32907732bd5a8a1ddb0f9d681d93"
PA_MAX = "sli_rail_1040bf941e847cb582a86b6ad519d354"
SET_PA = "sli_rail_08c8419aa71adfff4194c3a91186dc0b"
UPDATE_PA = "sli_rail_0253fd9ac1e21acdc9ffa6ba468555a5"


class Register(NamedTuple):
    address: int
    value: int = 0
    width: int = 4
    readable: bool = True
    writable: bool = False


class Fixture(NamedTuple):
    ram: bytes
    registers: tuple[int, ...]
    fill: int
    mmio: tuple[Register, ...] = ()
    call_results: tuple[tuple[str, int], ...] = ()
    callbacks: tuple[tuple[int, str], ...] = ()


@dataclass(frozen=True)
class Call:
    symbol: str
    arguments: tuple[str | None, ...]
    indirect: bool = False


@dataclass(frozen=True)
class Global:
    symbol: str
    address: int
    local_section: str | None = None


@dataclass(frozen=True)
class Accessor:
    symbol: str
    member: str
    source: str
    arguments: tuple[str, ...]
    branch_sites: tuple[int, ...]
    fixtures: Callable[[], Iterable[Fixture]]
    aliases: tuple[str, ...] = ()
    calls: tuple[Call, ...] = ()
    command: str | None = None
    returns: bool = True
    jump_sites: tuple[tuple[int, int], ...] = ()
    globals: tuple[Global, ...] = ()
    local: bool = False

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
    return Fixture(bytes(ram), (RAM + handle, RAM + config if source == "explicit" else 0), fill)


def first_channel_cases():
    yield from sweep(first_channel_case, ("missing",), (0,), (0,))
    yield from sweep(first_channel_case, ("explicit", "handle"),
                     (0, 1, 0x100, 0xffffffff), (0, 11, 26, 0xabcd, 0xffff))


def get_channel_case(state, channel, fill):
    ram = bytearray([fill] * PAGE)
    handle, output = 0x100, 0x502
    struct.pack_into("<I", ram, handle + 224, state)
    struct.pack_into("<H", ram, handle + 46, channel)
    return Fixture(bytes(ram), (RAM + handle, RAM + output), fill)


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
            yield Fixture(bytes(ram), (RAM + handle, RAM + 0x502), fill)


def get_symbol_rate_case(mode, numerator, divisor, fill):
    ram = bytearray([fill] * PAGE)
    handle, config = 0x100, 0x300
    struct.pack_into("<I", ram, handle + 228, 0 if mode is None else RAM + config)
    if mode is not None:
        struct.pack_into("<I", ram, config, mode)
    struct.pack_into("<I", ram, config + 32, numerator)
    ram[config + 37] = divisor
    return Fixture(bytes(ram), (RAM + handle, RAM + 0x502), fill)


def constant_cases():
    for fill in FILLS:
        yield Fixture(bytes([fill]) * PAGE, (), fill)


def tx_power_config_case(word, ramp, output, fill):
    ram = bytearray([fill] * PAGE)
    handle = 0x100
    struct.pack_into("<IH", ram, handle + 304, word, ramp)
    return Fixture(bytes(ram), (RAM + handle, RAM + output), fill)


def radio_state_case(state, fallback, fill):
    return Fixture(bytes([fill]) * PAGE, (RAM + 0x100,), fill,
                   (Register(0xb802000c, 0xf0aa5519 | (state << 24)),
                    Register(0xb801c014, fallback)))


def read_rac_flag_case(flags, fill):
    return Fixture(bytes([fill]) * PAGE, (), fill,
                   (Register(0xb8020070, flags),
                    Register(0xb8022070, readable=False, writable=True)))


def apply_rac_flag_case(flags, control, fill):
    ram = bytearray([fill] * PAGE)
    handle = 0x100
    ram[handle + 36] = flags
    struct.pack_into("<I", ram, handle + 280, control)
    return Fixture(bytes(ram), (RAM + handle,), fill,
                   tuple(Register(address, readable=False, writable=True)
                         for address in (0xb0001ea8, 0xb8021070, 0xb8022070)))


def prepare_radio_case(flags, revision, active, fill):
    ram = bytearray([fill] * PAGE)
    ram[0x100] = revision
    struct.pack_into("<I", ram, 0x104, active)
    writes = tuple(Register(address, readable=False, writable=True)
                   for address in (0xb802107c, 0xb800402c, 0xb8021014))
    return Fixture(bytes(ram), (), fill, (Register(0x0fe0814c, flags), *writes))


def restore_radio_mask_case(mask, critical_state, fill):
    ram = bytearray([fill] * PAGE)
    struct.pack_into("<H", ram, 0x100, mask)
    writes = tuple(Register(address, readable=False, writable=True)
                   for address in (0xb8016064, 0xb8015064))
    return Fixture(bytes(ram), (), fill, writes, ((ENTER_CRITICAL, critical_state),))


def dispatch_radio_events_case(mask, events, fill):
    ram = bytearray([fill] * PAGE)
    handle = 0x100
    struct.pack_into("<Q", ram, handle + 336, mask)
    return Fixture(bytes(ram), (RAM + handle, 0, events & 0xffffffff, events >> 32), fill,
                   callbacks=((RAM + 0x300, "event_callback"),))


def complete_radio_setup_case(condition, control, critical_state, fill):
    return Fixture(bytes([fill]) * PAGE, (RAM + 0x100,), fill,
                   (Register(0xb0001ea0, control, writable=True),
                    Register(0xb8021008, readable=False, writable=True)),
                   ((RADIO_CONDITION, condition), (ENTER_CRITICAL, critical_state)),
                   ((RAM + 0x304, "radio_callback"),))


def apply_raw_tx_power_case(mode, level, defer, minimum, maximum, result, fill):
    ram = bytearray([fill] * PAGE)
    handle = 0x100
    ram[handle + 304] = mode
    return Fixture(bytes(ram), (RAM + handle, level, defer), fill,
                   call_results=((PA_MIN, minimum), (PA_MAX, maximum), (SET_PA, result)))


def apply_raw_tx_power_cases():
    rows = ((12, 3, 0, 1, 10, 0), (0, 255, 1, 1, 10, 0), (0, 0, 0, 1, 10, 0xff),
            (1, 254, 1, 2, 200, 0), (2, 37, 0, 37, 37, 5), (3, 37, 0x80000000, 75, 13, 0xff),
            (0xff, 128, 0, 0, 255, 254), (3, 1, 2, 0, 1, 0))
    for row, fill in itertools.product(rows, FILLS):
        yield apply_raw_tx_power_case(*row, fill)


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
             calls=(Call(ASSERT_HELPER, ("condition", "file_id", "line")),), command="symbol-rate"),
    Accessor("sli_rail_32b947d0db0ccb02d30ae600977c0235", "rail_rf_hal.o", "default-pa-voltage.c",
             (), (), constant_cases),
    Accessor("sli_rail_cf50ae1dfb8da3eb68d750f23ae5c9ec", "rail_rf_hal.o", "get-tx-power-config.c",
             ("handle", "config_out"), (),
             partial(sweep, tx_power_config_case, (0, 0x81234567, 0xffffffff), (0, 0xabcd, 0xffff),
                     (0x234, 0x500))),
    Accessor("sli_rail_a4b57b9485a34098ab089f4c182a3c25", "rfhal_rac.o", "get-radio-state.c",
             ("handle",), (0xc, 0x36), partial(sweep, radio_state_case, range(16), (0, 2, 4, 6, 0xfffffff9)),
             jump_sites=((0xe, 4),)),
    Accessor("sli_rail_1debf3979df3644830aae43bd0f04ec3", "rail_rf_hal.o", "read-and-clear-rac-flag.c",
             (), (), partial(sweep, read_rac_flag_case, (0, 1 << 19, 0xffffffff, 0xfff7ffff))),
    Accessor(APPLY_RAC_FLAG, "rail_rf_hal.o", "apply-rac-flag.c",
             ("handle",), (0x2c,),
             partial(sweep, apply_rac_flag_case, (0, 0x10, 0x6f, 0xff), (0, 0x12345678, 0xffffffff)),
             calls=(Call("sli_rail_fc431c63280fcec9c8f1f2616df249e6", ("handle", "mask", "value")),),
             returns=False, local=True),
    Accessor("sli_rail_3e587e95c937431090ed1e304e004f0f", "rail_rf_hal.o", "prepare-radio.c",
             (), (0xa, 0x10, 0x18, 0x1c, 0x22),
             partial(sweep, prepare_radio_case, (0, 0x40000000, 0xffffffff, 0xbfffffff), (0, 1, 2, 8, 255),
                     (0, RAM + 0x200)),
             calls=(Call(RADIO_MODE, ("mode", "notify")),), returns=False,
             globals=(Global(RADIO_REVISION, RAM + 0x100), Global(ACTIVE_HANDLE, RAM + 0x104))),
    Accessor("sli_rail_3209015e469febd3aebf12c10b838c78", "rail_rf_hal.o", "restore-radio-mask.c",
             (), (0x10,), partial(sweep, restore_radio_mask_case, (0xffff, 0, 0x1234, 0xfffe), (0, 1, 0x89abcdef)),
             calls=(Call(ENTER_CRITICAL, ()), Call(EXIT_CRITICAL, ("state",))),
             globals=(Global(SAVED_RADIO_MASK, RAM + 0x100, f".data.{SAVED_RADIO_MASK}"),)),
    Accessor("sli_rail_d1d4eb521738daaaf990d077e5426baf", "rail_rf_hal.o", "dispatch-radio-events.c",
             ("handle", "padding", "events_low", "events_high"), (0xe,),
             partial(sweep, dispatch_radio_events_case, (0, 0x8000000000000000, 0x1, 0x1234567887654321),
                     (0, 0x8000000000000000, 0x1, 0xff00ff0000ff00ff, 0xffffffffffffffff)),
             calls=(Call("event_callback", ("handle", None, "events_low", "events_high"), indirect=True),),
             returns=False, globals=(Global(EVENT_CALLBACK, RAM + 0x300, f".data.{EVENT_CALLBACK}"),)),
    Accessor("sli_rail_dadf1c52f26190429dcacf7151424c68", "rail_rf_hal.o", "complete-radio-setup.c",
             ("handle",), (8,), partial(sweep, complete_radio_setup_case, (0, 1, 0x40000000),
                                         (0, 0xffffffff, 0x12345678), (0, 1, 0x89abcdef)),
             calls=(Call(RADIO_CONDITION, ("handle",)), Call("sli_rail_f3943c2e36906a503d93e1ea68d18ac2", ("enabled",)),
                    Call(APPLY_RAC_FLAG, ("handle",)), Call(ENTER_CRITICAL, ()),
                    Call("radio_callback", ("first", "second"), indirect=True), Call(EXIT_CRITICAL, ("state",))),
             globals=(Global(RADIO_CALLBACKS, RAM + 0x300),)),
    Accessor("sli_rail_cd62b828417e3475c6b58e9a311685cc", "rail_rf_hal.o", "apply-raw-tx-power.c",
             ("handle", "level", "defer"), (0xe, 0x12, 0x14, 0x2e, 0x36, 0x46, 0x4c), apply_raw_tx_power_cases,
             calls=(Call(PA_MIN, ("mode",)), Call(PA_MAX, ("mode",)), Call(SET_PA, ("level",)),
                    Call(UPDATE_PA, ("handle",))), globals=(Global(TX_POWER_CACHE, RAM + 0x300),)),
)}


def select_accessors(symbols):
    symbols = (symbols,) if isinstance(symbols, str) else tuple(symbols)
    if not symbols or len(set(symbols)) != len(symbols):
        raise ValueError("select at least one accessor and list each symbol only once")
    return tuple(ACCESSORS[symbol] for symbol in symbols)
