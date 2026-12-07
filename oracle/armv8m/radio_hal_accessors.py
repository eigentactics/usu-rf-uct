# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Fixtures for the radio HAL FIFO, timer and event control paths."""

from functools import partial
import struct

from .spec import ENTER_CRITICAL, EXIT_CRITICAL, FILLS, PAGE, RAM, Accessor, Call, Fixture, Global, Register, sweep

HAL = "rail_rf_hal.o"
HANDLE = RAM + 0x100
INPUT = RAM + 0x900
FRAME = RAM + 0xa00
CONTROL = "sli_rail_bda0c15173302986042c4866e7e8cb7e"
RESET_TX = "sli_rail_cd2294a9b77625e0ea5276bdf2a90514"
AVAILABLE = "sli_rail_298551e25bc9b0b2620f0afa1f8b1336"
WRITE_TX = "sli_rail_d098fb7ee08dc8d454a1df118de69bc4"
RATE = "sli_rail_83a3874c81bc5511d0e4d7f8af307385"
UPDATE_MASK = "sli_rail_e56520736dccfc6b4febe00b533ea27a"
DISABLE_COMPARE = "sli_rail_4f93cdd7aecf168775f2a95c9141aec8"
UPDATE_RX = "sli_rail_53ead1b019a1cdfd0829dbc64825eeac"
TEMP_CAL = "sli_rail_2079853137a39b9d404b4228d973f1ee"
RADIO_STATE = "sli_rail_a4b57b9485a34098ab089f4c182a3c25"
GET_EVENTS = "sli_rail_45e98292b11a528e9c15f82e1aa2d629"
SEND_EVENTS = "sli_rail_d1d4eb521738daaaf990d077e5426baf"
INIT_PHY = "sli_rail_0390333908b9b36d5ab834e553f87374"
CLEAR_FIFO_SETTINGS = "sli_rail_c95e9d4ad5fb39bdcaabe1c820867429"
SET_RSSI = "sli_rail_d02596bebc40577addedcb0f3fcccabb"
SET_STATE_MODE = "sli_rail_c1ee6010aaf86bbd071153c63f21d1bb"
INIT_PA = "sli_rail_538e671f17d827f5e8fbb6213721d612"
UPDATE_TIMING = "sli_rail_970d9248a37232567f89ad6c94dd6fe8"

ACTIVE = Global("RAIL_ActiveHandle", RAM + 0x320)
OPTION = "sli_rail_639739279e8d3d2b15a09f3a35c0cf79"
OPTION_STATE = Global(OPTION, RAM + 0x320, ".bss." + OPTION)
TIMER = "sli_rail_e596de4f8292ec5a59bf4d802ccf94ce"
TIMER_STATE = Global(TIMER, RAM + 0x320, ".bss." + TIMER)
CALLBACK_TABLE = Global("sli_rail_e249e111bd82b72456bdb4a8b657bbcc", RAM + 0x330)
SEQUENCER_RESTORE = Global("sli_rail_4f035f7b636407302a73e486ed07742f", RAM + 0x320)
FACTORY = "sli_rail_08d1a986c4d60bf6ed7ab6ba0f7c8b79"
FACTORY_RSSI = Global(FACTORY, RAM + 0x324, ".bss." + FACTORY)
CRITICAL_IN = Call(ENTER_CRITICAL, ())
CRITICAL_OUT = Call(EXIT_CRITICAL, ("state",), result_words=0)
MASK_CALL = Call(UPDATE_MASK, ("low_mask", "high_mask", "low", "high", "mode", "flags"), result_words=0)


def data(fill):
    return bytearray([fill] * PAGE)


def word(ram, address, value):
    struct.pack_into("<I", ram, address - RAM, value)


def auxdata_case(mode, output, fill):
    return Fixture(bytes(data(fill)), (output,), fill,
                   (Register(0xb802007c, mode), Register(0xb8004088, readable=False, writable=True)))


def compare_case(result, fill):
    return Fixture(bytes(data(fill)), (), fill, call_results=((CONTROL, result),))


def option_case(value, fill):
    ram = data(fill)
    word(ram, OPTION_STATE.address + 4, value)
    return Fixture(bytes(ram), (), fill)


def tx_fifo_case(reset, size, request, fill):
    ram = data(fill)
    struct.pack_into("<H", ram, HANDLE - RAM + 20, size)
    return Fixture(bytes(ram), (HANDLE, INPUT, request, reset), fill, call_results=((AVAILABLE, size),))


def frame_time_case(length, mode, frequency, fill):
    ram = data(fill)
    ram[HANDLE - RAM + 39] = mode
    struct.pack_into("<IH", ram, FRAME - RAM, 0x3e251762, length)
    return Fixture(bytes(ram), (HANDLE, FRAME), fill, call_results=((RATE, frequency),))


def frame_time_cases():
    yield from sweep(frame_time_case, (0, 1, 0x1fff, 0x2000, 0x2001, 0xffff), (0, 5, 6, 7),
                     (0, 15, 16, 100000, 0xffffffff))
    yield from sweep(frame_time_case, (122,), (5, 6), (125000,))


def disable_radio_timer_case(saved, fill):
    return Fixture(bytes(data(fill)), (), fill, call_results=((ENTER_CRITICAL, saved),),
                   callbacks=((CALLBACK_TABLE.address + 4, "radio_mode"),))


def rx_limit_case(limit, capacity, current_buffer, mode, isolated, fill):
    ram = data(fill)
    struct.pack_into("<H", ram, HANDLE - RAM + 52, capacity)
    word(ram, HANDLE + 72, current_buffer)
    return Fixture(bytes(ram), (HANDLE, INPUT, limit), fill,
                   (Register(0xb802000c, 0x8020341b | mode << 24), Register(0xb8020070, isolated << 17)),
                   ((ENTER_CRITICAL, 0x12034),))


def rx_limit_cases():
    yield from sweep(rx_limit_case, (0, 64, 65, 0xffffffff), (64,), (0, INPUT), (0, 7, 8, 9, 12, 13), (0, 1))
    yield from sweep(rx_limit_case, (64,), (64,), (0,), (5, 6, 10, 11), (1,))
    yield from sweep(rx_limit_case, (64,), (64,), (INPUT + 4,), (0,), (0,))


def seq_globals_case(restore, fill):
    ram = data(fill)
    ram[SEQUENCER_RESTORE.address - RAM] = restore
    profile = tuple(Register(0xb0001fc4 + 4 * i, 0x87321906 ^ (i * 0x237), writable=True) for i in range(7))
    initialized = Register(0xb0001f34, readable=False, writable=True)
    return Fixture(bytes(ram), (), fill, (*profile, initialized))


def rssi_case(handle, active, factory, offset, state, fill, control=0x73b9cc02):
    ram = data(fill)
    word(ram, ACTIVE.address, active)
    ram[FACTORY_RSSI.address - RAM] = factory & 0xff
    return Fixture(bytes(ram), (handle, offset & 0xffffffff), fill,
                   (Register(0xb800c01c, control, writable=True),),
                   ((RADIO_STATE, state), (ENTER_CRITICAL, 0x94762318)))


def rssi_cases():
    yield from sweep(rssi_case, (0,), (0, HANDLE), (0,), (-128, -36, -35, -1, 0, 1, 35, 36, 127), (1,))
    yield from sweep(rssi_case, (HANDLE,), (HANDLE,), (-35, 0, 35), (-36, -35, -1, 0, 1, 35, 36), (0, 1, 2))
    # An offset of 28 minus the factory value writes a zero field, so every bit of the old field
    # that the mask fails to clear shows; the all-ones and all-zeros words check the bits around it.
    for control in (0xffffffff, 0x0007f800, 0xfff807ff, 0):
        yield from sweep(partial(rssi_case, control=control), (HANDLE,), (HANDLE,), (0, 3), (28, 25, -7), (1,))


def event_mask_case(flags, current_h, mask_l, mask_h, set_l, set_h, event, fill):
    ram = data(fill)
    ram[HANDLE - RAM + 36] = flags
    word(ram, HANDLE + 336, 0x13579abc)
    word(ram, HANDLE + 340, current_h)
    return Fixture(bytes(ram), (HANDLE, 0, mask_l, mask_h, set_l, set_h), fill, call_results=((GET_EVENTS, event),))


def event_mask_cases():
    for flags, mask, options in (
        (0, (0, 0), (0xffffffff, 0xffffffff)),
        (2, (0xffffffff, 0xffffffff), (0, 0)),
        (2, (1, 0x8000), (1, 0x8000)),
        (2, (0xffffffff, 0xffffffff), (0x428013, 0x1200)),
        (0xa2, (0x5555aaaa, 0x22ff), (0x3c37a505, 0x72203904)),
        (1, (0xffff0f0f, 0xffff0f0f), (0x81af9006, 0x6200)),
    ):
        for state in (0, 0x0200, 0xffffffff):
            for fill in FILLS:
                yield event_mask_case(flags, state, *mask, *options, 0x13402567ae12cb90, fill)
    yield from sweep(event_mask_case, (0xff,), (0x200,), (0,), (0,), (0,), (0,), (0x13402567ae12cb90,))


def init_fifo_cases():
    setup = (0xb800404c, 0x5400402c, 0x5400405c, 0xb800504c, 0xb8022070)
    registers = tuple(Register(address, readable=False, writable=True) for address in setup)
    for handle in (HANDLE, HANDLE + 0x40):
        for fill in FILLS:
            ram = data(fill)
            word(ram, handle + 148, 0x8a034792)
            writes = ((CLEAR_FIFO_SETTINGS, ((handle + 40, bytes((0x97,))),)),)
            yield Fixture(bytes(ram), (handle,), fill, registers, call_writes=writes)


def timing_case(values, threshold, defaults, fill):
    ram = data(fill)
    struct.pack_into("<7I", ram, INPUT - RAM, *values)
    struct.pack_into("<7I", ram, HANDLE - RAM + 248, *defaults)
    struct.pack_into("<H", ram, HANDLE - RAM + 308, threshold)
    return Fixture(bytes(ram), (HANDLE, INPUT), fill, (Register(0xb0001ffc, 0xf2191cd8),))


def timing_cases():
    all_defaults = (0xffffffff,) * 7
    collective = (
        all_defaults, (0,) * 7, (1, 2, 3, 4, 5, 6, 7),
        (89, 110, 90, 120, 130, 140, 91), (90, 100, 0x40000, 0x50000, 1, 2, 0x80000000),
        (0xffffffff, 17, 0xffffffff, 45, 0xffffffff, 67, 0xffffffff),
        (1, 0xffffffff, 3, 0xffffffff, 5, 0xffffffff, 7),
    )
    yield from sweep(timing_case, collective, (0, 1, 100, 0xffff),
                     ((31, 42, 53, 64, 75, 86, 97), (0,) * 7))
    boundaries = (
        (91, 1, 1000, 4, 0, 0, 0),
        (0x80000002, 0, 0x80000002, 0x80000002, 0, 0, 0x80000002),
        (217, 1, 2, 3, 0, 0, 4),
    )
    yield from sweep(timing_case, boundaries, (0,), ((0,) * 7,))


RADIO_HAL_ACCESSORS = (
    Accessor("PTI_AuxdataOutput", "rfhal_pti.o", "pti-auxdata-output.c", ("data",), (6,),
             partial(sweep, auxdata_case, (0, 1, 0x7fffffff, 0x80000000, 0xffffffff), (0, 1, 0x83c05f92)),
             result_words=0, resume_after_it_store=True),
    Accessor("sli_rail_bfec06c3853446b08f6723691db14788", HAL, "get-radio-secondary-compare-enable.c", (), (),
             partial(sweep, compare_case, (0, 1, 0x73e98b04)), calls=(Call(CONTROL, ("index",)),)),
    Accessor("sli_rail_436bf61abb715dbe168d75ac0bccdfdf", "generic_phy.o", "read-radio-secondary-option.c", (), (),
             partial(sweep, option_case, (0, 8, 7, 16, 0x80000008, 0xffffffff)), globals=(OPTION_STATE,)),
    Accessor("sli_rail_df21cd846fe2c2c767ed33585799c7e8", HAL, "write-radio-hal-tx-fifo.c",
             ("state", "source", "length", "reset"), (8, 0x12),
             partial(sweep, tx_fifo_case, (0, 1, 0x80000000), (0, 64, 65535), (0, 1, 64, 65, 65536, 0xffffffff)),
             calls=(Call(RESET_TX, (), local=True, result_words=0), Call(AVAILABLE, ("state",)),
                    Call(WRITE_TX, ("port", "source", "count"), result_words=0))),
    Accessor("sli_rail_7c201d3a9ca88f5ac3f4c5533bfc9411", HAL, "adjust-radio-rx-frame-time.c",
             ("state", "frame"), (0x16, 0x1a, 0x20), frame_time_cases,
             calls=(Call(RATE, ("state", "frame"), local=True),)),
    Accessor("sli_rail_7d21fe302d0d5665ba214fb0ae622db7", HAL, "disable-radio-hal-timer.c", (), (),
             partial(sweep, disable_radio_timer_case, (0, 0x1854)),
             calls=(CRITICAL_IN, MASK_CALL, Call(DISABLE_COMPARE, ("channel",), result_words=0),
                    Call("radio_mode", ("mode", "parameter"), indirect=True, result_words=0), CRITICAL_OUT),
             globals=(TIMER_STATE, CALLBACK_TABLE)),
    Accessor("sli_rail_2fd87bc1616c65bab5aaf8241d078d01", HAL, "commit-radio-rx-buffer-limit.c",
             ("state", "payload", "limit"), (0xa, 0x10, 0x2a, 0x30), rx_limit_cases,
             calls=(CRITICAL_IN, CRITICAL_OUT, Call(UPDATE_RX, ("payload", "limit", "finalize"), result_words=0))),
    Accessor("sli_rail_9743c96ef075be688881e5d1e5667476", "seq_globals.o", "initialize-sequencer-globals.c",
             (), (0x36,), partial(sweep, seq_globals_case, (0, 1, 0x80)), result_words=0,
             calls=(Call("memset", ("destination", "value", "count")), Call(TEMP_CAL, (), result_words=0)),
             globals=(SEQUENCER_RESTORE,), instruction_budget=180),
    Accessor(SET_RSSI, HAL, "apply-radio-rssi-offset.c",
             ("handle", "offset"), (6, 0xc, 0x18, 0x2c, 0x32, 0x44), rssi_cases,
             calls=(Call(RADIO_STATE, ("state",)), CRITICAL_IN, CRITICAL_OUT), globals=(ACTIVE, FACTORY_RSSI)),
    Accessor("sli_rail_2a4da4d01b26a7f90998f094ef0d126c", HAL, "configure-radio-event-mask.c",
             ("state", "unused", "mask_low", "mask_high", "events_low", "events_high"), (0x4a, 0x52), event_mask_cases,
             calls=(MASK_CALL, Call(GET_EVENTS, ("state", "filtered"), result_words=2),
                    Call(SEND_EVENTS, ("state", None, "events_low", "events_high"), result_words=0))),
    Accessor("sli_rail_f70cad743ef3526a2ef7ac090e6c385a", HAL, "initialize-radio-hal-fifos.c",
             ("handle",), (), init_fifo_cases,
             calls=(Call(INIT_PHY, ("state",), result_words=0), Call(CLEAR_FIFO_SETTINGS, ()),
                    Call(SET_RSSI, ("state", "offset")), Call(SET_STATE_MODE, ("state", "mask", "mode"), result_words=0),
                    MASK_CALL, Call(INIT_PA, (), result_words=0)), instruction_budget=140),
    Accessor("sli_rail_232a85da35fb8aa0cd28c39542df9730", HAL, "update-radio-hal-timing.c",
             ("radio", "parameters"), (0xc, 0x1e, 0x28, 0x34, 0x40, 0x4c, 0x58, 0x62, 0x68, 0x70, 0x74, 0xaa, 0xb6),
             timing_cases, calls=(Call(UPDATE_TIMING, ("state", "control", "registers", "count"), result_words=0),),
             instruction_budget=120, resume_after_it_store=True),
)
