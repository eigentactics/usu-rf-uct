# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""ELF identities, register arguments and fixture inputs for the RAIL driver."""

from functools import partial
import itertools
import struct

from .fifo_accessors import FIFO_ACCESSORS
from .ieee802154_accessors import IEEE_ACCESSORS
from .radio_state_accessors import RADIO_STATE_ACCESSORS
from .radio_clock_accessors import RADIO_CLOCK_ACCESSORS
from .radio_configuration_accessors import RADIO_CONFIGURATION_ACCESSORS
from .radio_control_accessors import RADIO_CONTROL_ACCESSORS
from .radio_initialization_accessors import RADIO_INITIALIZATION_ACCESSORS
from .radio_hal_accessors import RADIO_HAL_ACCESSORS
from .radio_startup_accessors import RADIO_STARTUP_ACCESSORS
from .spec import (ASSERT_HELPER, ENTER_CRITICAL, EXIT_CRITICAL, FILLS, PAGE, RAM,
                   Accessor, Call, Fixture, Global, Register, sweep)
from .timer_accessors import TIMER_ACCESSORS
from .timer_driver_accessors import TIMER_DRIVER_ACCESSORS

FIRST_CHANNEL = "sl_rail_get_first_channel"
GET_CHANNEL = "sl_rail_get_channel"
TX_POWER = "sli_rail_d3fbd68f6cc2bb245c4d9a2b7306a369"
SYMBOL_RATE = "sli_rail_abc7196ead04976a18289a1791500047"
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
PA_VOLTAGE = "sli_rail_32b947d0db0ccb02d30ae600977c0235"
PA_SUPPLY = "sli_rail_446e19876e72ca2b74e31c09b94a4eea"
PA_SUPPLY_LIMIT = "sli_rail_f79cb613c0d804d5b844145d8d088130"
MODULE_ASSERT = "sli_rail_31e8e9e648a01e5cc4f5a8f5bfb13431"
PA_DISPATCH = "sli_rail_984b4b7d4bcd6e72d28d953fbc3f5c82"
PA_CONFIG = "sli_rail_cf50ae1dfb8da3eb68d750f23ae5c9ec"
RADIO_STATE = "sli_rail_a4b57b9485a34098ab089f4c182a3c25"
SELECT_CHANNEL = "sli_rail_a414401b72e85e008bc59287e035ef41"
PREPARE_RADIO = "sli_rail_3e587e95c937431090ed1e304e004f0f"
APPLY_CHANNEL = "sli_rail_eff06dff73e0f32be1552c4011c2dec9"
CONFIGURE_CHANNEL = "sli_rail_f6dbb0a8d6338735e61b94958eb4964b"
RAW_PA_UPDATE = "sli_rail_cd62b828417e3475c6b58e9a311685cc"
CHANNEL_PA_UPDATE = "sli_rail_63a89db964f651a01db7d72312883c55"
CHANNEL_INDEX = "sli_rail_df85229c6d47168c8487fa45183eedc6"
CHANNEL_TIMING = "sli_rail_692f9e407ff0da6bb4b5f2aa1969c134"
UPDATE_TIMING = "sli_rail_970d9248a37232567f89ad6c94dd6fe8"
RADIO_STATUS_BYTE = "sli_rail_2dac4ed8c80d79f278d68b4e89ff5319"
PA_MODE_FIELD = "sli_rail_3_pa"
PA_CONVERT = "sl_railcb_convert_ddbm_to_power_setting_entry"
GET_POWER_CONFIG = "RAIL_GetTxPowerConfig"
DBM_TO_RAW = "RAIL_ConvertDbmToRaw"
MODE_SETTING = "sli_rail_417251fad03e6d4c34ea8c4282e6100d"
MODE_ITEMS = "sli_rail_0af1320fbfee9e6481c1437e22490236"
MODE_EXTRA = "sli_rail_6925835e9e41fb5ff23a481cbc0c61ad"
MODE_RESTORE = "sli_rail_0e4fab607515a0ae94861cde84b8a317"
MODE_PENDING = "sli_rail_7eff40ec14ab746668317fbad941367b"
MODE_ACK = "sli_rail_e56520736dccfc6b4febe00b533ea27a"
MODE_STEP = "sli_rail_cf4e885725a47449d7a6caf77bda2061"
MODE_APPLY = "sli_rail_415699d4fedc812ab5645a39d53b6366"
MODE_RESTORE_HANDLE = "sli_rail_1161b5fbd248b16b9006cacb961f2bf2"
MODE_RESTORE_CONTROL = "sli_rail_57fa2c163b50cc6661e10e0e7662afb8"
MODE_PREVIOUS = "sli_rail_5a9077e9c0cbcd4a8e8818747521397a"
MODE_PENDING_STATE = "sli_rail_639739279e8d3d2b15a09f3a35c0cf79"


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
                    Register(0xb8022070, readable=False, writable=True)),
                   entry_flags=(fill & 0xf) << 28)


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
    scratch = (0xffffffff,) if flags == 1 else ()
    saved = ((5, 0xffffffff),) if flags == 1 else ()
    return Fixture(bytes(ram), scratch, fill, (Register(0x0fe0814c, flags), *writes), saved_registers=saved)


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
            (0xff, 128, 0, 0, 255, 254), (3, 1, 2, 0, 1, 0), (1, 130, 0, 150, 200, 0))
    for row, fill in itertools.product(rows, FILLS):
        yield apply_raw_tx_power_case(*row, fill)


def set_tx_power_dbm_case(power, millivolts, callback, status, fill):
    ram = bytearray([fill] * PAGE)
    handle = 0x100
    pointer = RAM + handle + 240
    struct.pack_into("<I", ram, handle + 240, 0)
    return Fixture(bytes(ram), (RAM + handle, power & 0xffffffff), fill,
                   call_results=((PA_VOLTAGE, millivolts), (PA_DISPATCH, status), ("pa_callback", status)),
                   callbacks=((pointer, "pa_callback"),) if callback else ())


def tx_power_wrapper_case(output, status, fill):
    return Fixture(bytes([fill]) * PAGE, (RAM + 0x100, RAM + output), fill,
                   call_results=((PA_CONFIG, status),))


def check_pa_supply_case(millivolts, limit, fill):
    ram = bytearray([fill] * PAGE)
    struct.pack_into("<H", ram, 0x100, limit)
    return Fixture(bytes(ram), (millivolts,), fill)


def request_idle_case(mode, wait, notify, results, fill):
    return Fixture(bytes([fill]) * PAGE, (mode, wait, notify), fill, call_results=((RADIO_STATE, results),))


def configure_channel_cases():
    rows = (
        (25, 14, 0, 0, 0, 0, 0, 0),
        (25, 0, 14, 0, 0, 0, 0, 0),
        (25, 0, 0, 0, 1, 0x400, 25, 26),
        (25, 0, 0, 1, 0xfe, 0x400, 25, 26),
        (25, 0, 0, 1, 0xff, 0x800, 25, 26),
        (25, 0, 0, 0x80000000, 0xff, 0x400, 25, 26),
        (26, 0, 0, 1, 1, 0x400, 25, 26),
        (27, 0, 0, 1, 1, 0x400, 25, 26),
        (0xffff, 0, 0, 1, 1, 0xffffffff, 25, 0xffff),
        (25, 0, 0, 1, 1, 0x400, 26, 27),
        (0x8001, 0, 0, 1, 1, 0x400, 0x8001, 0x8002),
        (0x8000, 0, 0, 1, 1, 0x400, 0x8001, 0x8002),
    )
    cases = tuple((row, 0x100) for row in rows) + (
        ((0, 0, 0, 1, 0, 0x400, 5, 6), 0x100),
        ((1, 0, 0, 1, 1, 0, 5, 6), 0x100),
        ((25, 0, 0, 1, 1, 0, 25, 26), 0x134),
    )
    for (row, handle), critical, fill in itertools.product(cases, (0, 0x12345678), FILLS):
        channel, sel, apply, condition, flags, radio_flags, first, second = row
        ram = bytearray([fill] * PAGE)
        ram[handle + 37] = flags
        struct.pack_into("<I", ram, handle + 148, radio_flags)
        struct.pack_into("<HH", ram, handle + 298, first, second)
        registers = (Register(0xb0001ec4, width = 1, readable = False, writable = True),)
        yield Fixture(bytes(ram), (RAM + handle, channel), fill, registers,
                      ((ENTER_CRITICAL, critical), (SELECT_CHANNEL, sel), (APPLY_CHANNEL, apply),
                       (RADIO_CONDITION, condition)))


def channel_power_cases():
    rows = (
        (12, 0, 7, 8, None, 0, 0, 0xff, 0, 0),
        (0, 0, 7, 8, None, 0, 0, 0xff, 0, 0),
        (1, 1, 7, 8, None, 0, 5, 0xff, 0, 0),
        (1, 1, 7, 7, None, 0, 0, 0xff, 0, 0),
        (2, 1, 7, 8, None, 0, 0, 2, 0, 0),
        (2, 1, 9, 8, None, 0, 33, 0xff, 0, 0),
        (2, 1, 9, 8, None, 0, 0, 0xff, 0xffff, 0),
        (2, 1, 9, 8, None, 0, 0, 0xff, 25, 14),
        (2, 1, 7, 8, -10, -9, 0, 1, 0, 0),
        (2, 1, 7, 8, 10, -11, 0, 0, 26, 0),
        (2, 1, 3, 8, 5, 6, 0, 3, 0, 0),
        (13, 1, 7, 8, None, 0, 0, 3, 0, 0),
        (2, 1, 0x90, 0xc0, None, 0, 0, 3, 0, 0),
        (2, 1, 0xf0, 0xc0, None, 0, 0, 3, 7, 17),
        (2, 1, 150, 200, -10, 100, 0, 3, 0, 0),
    )
    handle = 0x100
    custom = 0x380
    for row, control, fill in itertools.product(rows, (0, 0x12345678), FILLS):
        mode, active, level, limit, cached_power, hard_limit, apply_status, state, channel, config_status = row
        ram = bytearray([fill] * PAGE)
        ram[0x700] = state
        ram[handle + 304] = mode
        ram[handle + 313] = limit
        struct.pack_into("<I", ram, handle + 224, RAM + 0x500 if active else 0)
        struct.pack_into("<I", ram, handle + 240, RAM + custom if cached_power is not None else 0)
        struct.pack_into("<h", ram, handle + 66, cached_power or 0)
        struct.pack_into("<h", ram, 0x500 + 18, hard_limit)
        yield Fixture(bytes(ram), (RAM + handle, level), fill, (Register(0xb0001ffc, control),),
                      ((RAW_PA_UPDATE, apply_status), (CHANNEL_INDEX, channel), (CONFIGURE_CHANNEL, config_status)))


def dispatch_power_cases():
    rows = (
        (1, 0, -100, 1, 0, -100, 0, 0, 0),
        (1, 1, -32768, 0, 1, -250, 13, 0, 5),
        (0, 0, -32768, 0, 1, -100, 0, 1, 14),
        (0, 1, -100, 0, 0xca, -100, 2, 9, 14),
        (0, 1, 32767, 3, 0x80000000, 300, 12, 0xff, 33),
        (0, 1, 0, 0x80000000, 0, 0, 0xff, 0x80, 0),
        (0xff, 1, 100, 0, 1, 32767, 2, 0x80, 0xffffffff),
    )
    for row, fill in itertools.product(rows, FILLS):
        pa_mode, active, power, update, defer, limit, mode, raw, status = row
        ram = bytearray([fill]) * PAGE
        handle = 0x100
        selected = 0x500
        ram[0x700] = pa_mode
        struct.pack_into("<I", ram, handle + 224, RAM + selected if active else 0)
        struct.pack_into("<h", ram, selected + 18, limit)
        yield Fixture(bytes(ram), (RAM + handle, power & 0xffffffff, update, defer), fill,
                      call_results=((PA_CONVERT, status), (GET_POWER_CONFIG, 14), (DBM_TO_RAW, raw),
                                    (CHANNEL_PA_UPDATE, status), (RAW_PA_UPDATE, status)),
                      call_outputs=((GET_POWER_CONFIG, struct.pack("<BBHH", mode, 0x20, 3300, 10)),))


def mode_cases():
    rows = (
        (4, 0, 0, 0, (0, 1, 2, 3), 0),
        (0xffffffff, 1, 1, 1, (1, 1, 1, 1), 0xffffffff),
        (0, 0, 0, 0, (0, 1, 2, 3), 0),
        (1, 1, 0, 1, (0, 1, 2, 3), 0x8),
        (2, 0, 1, 0, (0, 1, 2, 3), 0xf7),
        (3, 0x80000000, 1, 1, (0, 1, 2, 3), 0xffffffff),
        (3, 1, 0, 0, (0, 2, 8, 0xff), 0x88),
        # Restore is a truth value, not a one-bit value. Exercise nonzero
        # results whose upper bits are lost by surviving shift mutations.
        (1, 0, 2, 0, (0, 1, 2, 3), 0x8),
        (2, 0, 0x80000000, 1, (0, 1, 2, 3), 0xf7),
        (3, 0, 0xffffffff, 0, (0, 2, 8, 0xff), 0x88),
    )
    for row, fill in itertools.product(rows, FILLS):
        mode, notify, restore, pending, items, flags = row
        ram = bytearray([fill]) * PAGE
        handle = 0x100
        struct.pack_into("<I", ram, handle + 148, 0x80123456)
        ram[0x500:0x504] = bytes((1, 0, 2, 0x80 if items[3] == 0xff else 3))
        ram[0x510:0x514] = bytes(items)
        ram[0x520:0x524] = bytes((0, 2, 5, 0xff))
        struct.pack_into("<II", ram, 0x600, RAM + handle, 0x80402010)
        registers = (Register(0xb800404c, flags), Register(0xb800604c, readable = False, writable = True),
                   Register(0xb800504c, readable = False, writable = True))
        yield Fixture(bytes(ram), (mode, notify), fill, registers,
                      ((ENTER_CRITICAL, 0x80), (MODE_RESTORE, restore), (MODE_PENDING, pending)),
                      ((RAM + 0x644, "mode_callback"),))


def select_channel_cases():
    rows = (
        (0, 0, False, True, True, 3, False),
        (25, 25, True, True, True, 5, False),
        (25, 0, False, False, True, 5, False),
        (25, 0, False, True, False, 5, False),
        (25, 0, False, True, True, 0, False),
        (25, 0, False, True, True, 0x8001, False),
        (5, 10, True, True, True, 5, False),
        (10, 0, False, True, True, 5, True),
        (14, 0, False, True, True, 5, False),
        (15, 0, False, True, True, 5, True),
        (26, 25, True, True, True, 5, False),
        (33, 0, False, True, True, 5, True),
        (0xffff, 0, False, True, True, 5, False),
        (0x8000, 0, False, True, True, 5, False),
        (33, 0, False, True, True, 0x10005, False),
        (25, 24, True, True, True, 5, False),
        (10, 0, False, True, True, 1, False),
        (10, 0, False, True, True, 2, False),
        (15, 0, False, True, True, 3, False),
        (26, 0, False, True, True, 4, False),
        (0x8001, 0, False, True, True, 65, True),
        (0x8004, 0, False, True, True, 65, False),
    )
    handle = 0x100
    config = 0x300
    entries = 0x500
    for row, fill in itertools.product(rows, FILLS):
        channel, current, active, has_config, has_entries, count, callback = row
        ram = bytearray([fill]) * PAGE
        ram[handle + 304] = 0x80 if count == 65 else 2
        struct.pack_into("<H", ram, handle + 46, current)
        struct.pack_into("<III", ram, handle + 220, RAM + config if has_config else 0,
                         RAM + entries if active else 0, 0)
        struct.pack_into("<I", ram, handle + 240, 0)
        struct.pack_into("<II", ram, config + 8, RAM + entries if has_entries else 0, count)
        ranges = ((10, 12, -100), (15, 19, 12), (25, 26, -10), (32, 33, 32767), (40, 41, -32768))
        if count == 65:
            ranges = tuple((start, start + 1, -10) for start in range(0, 256, 4)) + ((0x8000, 0x8001, -20),)
        for index, (start, end, power) in enumerate(ranges):
            struct.pack_into("<HHh", ram, entries + 36 * index + 14, start, end, power)
        raw = (channel ^ 0x7f) & 0xff if count == 65 else channel & 0xff
        yield Fixture(bytes(ram), (RAM + handle, channel), fill, call_results=((DBM_TO_RAW, raw),),
                      callbacks=((RAM + handle + 240, "channel_callback"),) if callback else ())

    for fill in FILLS:
        yield select_channel_table_case(25, 3, RAM + 0x500, fill, first_channel=25,
                                        saved_registers=((7, 0x1234ffff),))

    # Include flash-sized tables so wide indices and lower code addresses can be distinguished.
    cases = (
        (129, 130, 0x20000),
        (256, 257, 0x20000),
        (200, 600, 0x20000),
        (510, 600, 0x20000),
        (0x134, 309, 0x134),
        (0x42d7, 26000, 0x11000),
        (0x506f, 26000, 0x11000),
        (25999, 26000, 0x11000),
    )
    for (channel, count, entries), fill in itertools.product(cases, FILLS):
        yield select_channel_table_case(channel, count, entries, fill)


def select_channel_table_case(channel, count, entries, fill, *, first_channel=0, saved_registers=()):
    handle, config, stride = 0x100, 0x300, 36
    ram = bytearray([fill] * PAGE)
    ram[handle + 304] = 2
    struct.pack_into("<III", ram, handle + 220, RAM + config, 0, 0)
    struct.pack_into("<I", ram, handle + 240, 0)
    struct.pack_into("<II", ram, config + 8, entries, count)
    ranges = bytearray(stride * count)
    for index in range(count):
        channel_number = first_channel + index
        struct.pack_into("<HHh", ranges, stride * index + 14, channel_number, channel_number, -10)
    if entries == RAM + 0x500:
        ram[0x500:0x500 + len(ranges)] = ranges
        readonly = ()
    else:
        readonly = ((entries, bytes(ranges)),)
    return Fixture(bytes(ram), (RAM + handle, channel), fill, call_results=((DBM_TO_RAW, 7),),
                   saved_registers=saved_registers, readonly_data=readonly)


def pending_mode_case(first, second, fill):
    ram = bytearray([fill]) * PAGE
    struct.pack_into("<II", ram, 0x300, first, second)
    return Fixture(bytes(ram), (), fill)


PENDING_MODE_GLOBAL = (Global(MODE_PENDING_STATE, RAM + 0x300, f".bss.{MODE_PENDING_STATE}"),)
PENDING_MODE_CASES = partial(sweep, pending_mode_case, (0, 1, 0xffffffff, 0xfffffffe), (0, 0x8000, 0xffffffff, 0xffff7fff))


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
             partial(sweep, apply_rac_flag_case, (0, 0x10, 0x6f, 0x80, 0xff), (0, 0x12345678, 0xffffffff)),
             calls=(Call("sli_rail_fc431c63280fcec9c8f1f2616df249e6", ("handle", "mask", "value")),),
             result_words=0, local=True),
    Accessor("sli_rail_3e587e95c937431090ed1e304e004f0f", "rail_rf_hal.o", "prepare-radio.c",
             (), (0xa, 0x10, 0x18, 0x1c, 0x22),
             partial(sweep, prepare_radio_case, (0, 1, 0x40000000, 0xffffffff, 0xbfffffff), (0, 1, 2, 8, 255),
                     (0, RAM + 0x200)),
             calls=(Call(RADIO_MODE, ("mode", "notify")),), result_words=0,
             globals=(Global(RADIO_REVISION, RAM + 0x100), Global(ACTIVE_HANDLE, RAM + 0x104))),
    Accessor("sli_rail_3209015e469febd3aebf12c10b838c78", "rail_rf_hal.o", "restore-radio-mask.c",
             (), (0x10,), partial(sweep, restore_radio_mask_case, (0xffff, 0, 0x1234, 0xfffe), (0, 1, 0x89abcdef)),
             calls=(Call(ENTER_CRITICAL, ()), Call(EXIT_CRITICAL, ("state",))),
             globals=(Global(SAVED_RADIO_MASK, RAM + 0x100, f".data.{SAVED_RADIO_MASK}"),)),
    Accessor("sli_rail_d1d4eb521738daaaf990d077e5426baf", "rail_rf_hal.o", "dispatch-radio-events.c",
             ("handle", "padding", "events_low", "events_high"), (0xe,),
             partial(sweep, dispatch_radio_events_case, (0, 0x100000000, 0x8000000000000000, 0x1, 0x1234567887654321),
                     (0, 0x8000000000000000, 0x1, 0xff00ff0000ff00ff, 0xffffffffffffffff)),
             calls=(Call("event_callback", ("handle", None, "events_low", "events_high"), indirect=True),),
             result_words=0, globals=(Global(EVENT_CALLBACK, RAM + 0x300, f".data.{EVENT_CALLBACK}"),)),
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
    Accessor("RAIL_SetTxPowerDbm", "rail_tx.o", "set-tx-power-dbm.c", ("handle", "power"), (0x12,),
             partial(sweep, set_tx_power_dbm_case, (-32768, -100, 0, 32767), (0, 3300, 0xffff), (False, True),
                     (0, 33, 0xffffffff)),
             calls = (Call(PA_VOLTAGE, ()), Call(PA_SUPPLY, ("millivolts",)),
                    Call(PA_DISPATCH, ("handle", "power", "option", "output")),
                    Call("pa_callback", ("handle", "power", "option", "output"), indirect=True))),
    Accessor("RAIL_GetTxPowerConfig", "rail_tx.o", "tx-power-config-wrapper.c", ("handle", "output"), (),
             partial(sweep, tx_power_wrapper_case, (0x100, 0x500), (0, 14, 0xffffffff)),
             calls = (Call(PA_CONFIG, ("handle", "output")),)),
    Accessor(PA_SUPPLY, "rfhal_module.o", "check-pa-supply.c", ("millivolts",), (2, 0xa),
             partial(sweep, check_pa_supply_case, (0, 1, 3300, 0xffff), (0, 1, 3300, 0xfffe, 0xffff)),
             calls = (Call(MODULE_ASSERT, ("condition", "code"), local=True),),
             globals = (Global(PA_SUPPLY_LIMIT, RAM + 0x100, f".bss.{PA_SUPPLY_LIMIT}"),)),
    Accessor("sli_rail_499a6fa84e713dbcc15223a1179c1579", "rail_rf.o", "request-idle-radio.c",
             ("mode", "wait", "notify"), (0x10, 0x18),
             partial(sweep, request_idle_case, (0, 3), (0, 1), (0, 0x80000000), ((1,), (2, 4, 1))),
             calls = (Call(RADIO_MODE, ("mode", "notify")), Call(RADIO_STATE, ()))),
    Accessor(CONFIGURE_CHANNEL, "rail_rf.o", "configure-radio-channel.c", ("handle", "channel"),
             (0x16, 0x34, 0x3e, 0x48, 0x50, 0x58), configure_channel_cases,
             calls = (Call(ENTER_CRITICAL, ()), Call(SELECT_CHANNEL, ("handle", "channel")),
                    Call(PREPARE_RADIO, ()), Call(APPLY_CHANNEL, ("handle", "channel", "option")),
                    Call(RADIO_CONDITION, ("handle",)), Call(EXIT_CRITICAL, ("state",)))),
    Accessor(CHANNEL_PA_UPDATE, "rail_rf_hal.o", "update-channel-tx-power.c", ("handle", "level"),
             (0xa, 0x14, 0x1a, 0x22, 0x2c, 0x34, 0x5a, 0x68, 0x7c), channel_power_cases,
             calls = (Call(RAW_PA_UPDATE, ("handle", "level", "defer")), Call(CHANNEL_TIMING, ("handle",)),
                    Call(UPDATE_TIMING, ("state", "control", "registers", "flag")), Call(CHANNEL_INDEX, ("handle",)),
                    Call(CONFIGURE_CHANNEL, ("handle", "channel"))),
             globals = (Global(RADIO_STATUS_BYTE, RAM + 0x700),)),
    Accessor(PA_DISPATCH, "rail_rf_hal.o", "dispatch-tx-power.c", ("handle", "power", "update", "defer"),
             (0x10, 0x16, 0x3e), dispatch_power_cases,
             calls = (Call(PA_CONVERT, ("handle", "power", "mode", "maximum", "output"), stack_output=(4, 8)),
                    Call(GET_POWER_CONFIG, ("handle", "config"), stack_output=(1, 6)),
                    Call(DBM_TO_RAW, ("handle", "mode", "power")),
                    Call(CHANNEL_PA_UPDATE, ("handle", "level")),
                    Call(RAW_PA_UPDATE, ("handle", "level", "defer"))),
             globals = (Global(PA_MODE_FIELD, RAM + 0x700),)),
    Accessor(RADIO_MODE, "rail_rf_hal.o", "apply-radio-mode.c", ("mode", "notify"),
             (8, 0x26, 0x3e, 0x54, 0x78, 0x9a), mode_cases,
             calls = (Call(ENTER_CRITICAL, ()), Call(MODE_RESTORE, ()),
                    Call(MODE_ACK, ("first", "second", "third", "fourth", "fifth", "sixth")),
                    Call(MODE_PENDING, ()), Call(MODE_STEP, ("setting", "items")),
                    Call(MODE_APPLY, ("setting", "items", "extra")),
                    Call(MODE_RESTORE_HANDLE, ("state", "flags")),
                    Call(MODE_RESTORE_CONTROL, ("previous",), preserves=(1,), local=True),
                    Call("mode_callback", ("mode", "notify"), indirect=True), Call(EXIT_CRITICAL, ("state",))),
             globals = (Global(MODE_SETTING, RAM + 0x500, f".rodata.{MODE_SETTING}"),
                      Global(MODE_ITEMS, RAM + 0x510, f".rodata.{MODE_ITEMS}"),
                      Global(MODE_EXTRA, RAM + 0x520, f".rodata.{MODE_EXTRA}"),
                      Global(ACTIVE_HANDLE, RAM + 0x600), Global(MODE_PREVIOUS, RAM + 0x604),
                      Global(RADIO_CALLBACKS, RAM + 0x640)), result_words=0, instruction_budget=128),
    Accessor(SELECT_CHANNEL, "rail_rf.o", "select-channel-entry.c", ("handle", "channel"),
             (0xc, 0x12, 0x1a, 0x20, 0x26, 0x2e, 0x3a, 0x40, 0x5c, 0x64, 0x98), select_channel_cases,
             calls = (Call(DBM_TO_RAW, ("handle", "mode", "power")),
                    Call("channel_callback", ("handle", "event", "entry", "context"), indirect=True)),
             instruction_budget = 520),
    Accessor(MODE_RESTORE, "generic_phy.o", "radio-mode-restore-pending.c", (), (), PENDING_MODE_CASES,
             globals = PENDING_MODE_GLOBAL),
    Accessor(MODE_PENDING, "generic_phy.o", "radio-mode-secondary-pending.c", (), (), PENDING_MODE_CASES,
             globals = PENDING_MODE_GLOBAL),
    *TIMER_ACCESSORS,
    *TIMER_DRIVER_ACCESSORS,
    *FIFO_ACCESSORS,
    *IEEE_ACCESSORS,
    *RADIO_STATE_ACCESSORS,
    *RADIO_CLOCK_ACCESSORS,
    *RADIO_CONTROL_ACCESSORS,
    *RADIO_CONFIGURATION_ACCESSORS,
    *RADIO_INITIALIZATION_ACCESSORS,
    *RADIO_HAL_ACCESSORS,
    *RADIO_STARTUP_ACCESSORS,
)}


def select_accessors(symbols):
    symbols = (symbols,) if isinstance(symbols, str) else tuple(symbols)
    if not symbols or len(set(symbols)) != len(symbols):
        raise ValueError("select at least one accessor and list each symbol only once")
    return tuple(ACCESSORS[symbol] for symbol in symbols)
