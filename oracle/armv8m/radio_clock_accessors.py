# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Fixtures for the radio sequencer startup and clock programming."""

from functools import partial
import struct

from .spec import ASSERT_HELPER, FILLS, PAGE, RAM, Accessor, Call, Fixture, Global, Register, sweep

RADIO = "rfhal_radio.o"
ENABLE_CLOCKS = "sli_rail_ff78d9bb4bfe772063473783474f9dc5"
CHIP_SETTINGS = "sli_rail_2d55024751d647dfef36f5f548d0f2cb"
CONFIG_SYNTH = "sli_rail_3654f2a9376e4bdd7e2c364177a94691"
GET_ANTENNA = "sli_rail_42ba343910883753b346a02b0f77ef3e"
SET_ANTENNA = "sli_rail_7c4474e9c252fd93501bbf7d6298f3d3"
SEQUENCER_LOADER = "sli_rail_eae43a5e7c10721ef6e359e3bdea833c"
SEQUENCER_WORDS = "sli_rail_9d07dc039c08503d9a4b04a0473a0ca1"
SEQUENCER_IMAGE = "sli_rail_6c7715fcf8a536bb641f7a33742a842f"
TIMER_CLOCK = "sli_rail_77815a23ee974b1b058991f6802f3a27"
SCALE = "sli_rail_9c2a5a1193e307c22559a2580488663c"
CONVERT_OFFSET = "sli_rail_06b1ea13261364007801a74aa7e1e357"
CONVERT_INTERVAL = "sli_rail_91df45e96a2874f76867d6f26ae534a0"
DIVIDE = "__aeabi_uldivmod"
RTCC_RATE = "sli_rail_71aca977b0b0dada253660a43297fafa"
RTCC_STATE = "sli_rail_b1a34801bf30cc1514fb2857dcf77060"
SAVED_TRIM = "sli_rail_8e5f92557b02add76aa494081820c844"
STATE = RAM + 0x200
INPUT = RAM + 0x300

DIVIDE_CALL = Call(DIVIDE, ("numerator_low", "numerator_high", "denominator_low", "denominator_high"),
                   result_words=2)


def write_registers(*addresses):
    return tuple(Register(address, readable=False, writable=True) for address in addresses)


def empty_case(fill):
    return Fixture(bytes([fill]) * PAGE, (), fill)


def sequencer_field_case(match, field, fill, *, current=0xfedcba98, mode=4):
    return Fixture(bytes([fill]) * PAGE, (match, field), fill,
                   (Register(0xb802000c, 0xd03abc92 | (mode << 24)), Register(0xb0001f3c, current, writable=True)))


def sequencer_field_cases():
    yield from sweep(sequencer_field_case, (0, 3, 4, 15, 0x100c), (0, 1, 0x2ed))
    for fill in FILLS:
        yield sequencer_field_case(4, 0, fill, current=0xfedcba9a)
    for fill in FILLS:
        yield sequencer_field_case(12, 0, fill, current=0xfedcba65, mode=12)


def decode_case(encoded, fill):
    return Fixture(bytes([fill]) * PAGE, (encoded,), fill)


def block_clocks_case(control, fill):
    return Fixture(bytes([fill]) * PAGE, (), fill, (Register(0x5000c028, control, writable=True),) +
                   write_registers(0x50008280, 0xb800d004, 0x54005004, 0xb8015004, 0xb8011004,
                                   0xb8005004, 0xb801d004, 0xb8021004, 0xb8019004))


def antenna_case(mode, fill):
    return Fixture(bytes([fill]) * PAGE, (), fill,
                   write_registers(0xb802007c, 0xb80150e0, 0xb802107c, 0xb8021014),
                   call_results=((GET_ANTENNA, mode),))


def sequencer_case(status_reads, fill):
    ram = bytearray([fill] * PAGE)
    struct.pack_into("<I", ram, STATE - RAM, 0)
    writes = write_registers(0xb8020070, 0xb8020074, 0xb8020078, 0xb800402c, 0xb8021014,
                             0xb8020064, 0xb8020068, 0xb802004c, 0xb8022014)
    return Fixture(bytes(ram), (), fill, (Register(0xb802000c, reads=status_reads),) + writes,
                   callbacks=((STATE, "load_sequencer"),))


def load_sequencer_case(words, fill):
    ram = bytearray([fill] * PAGE)
    struct.pack_into("<I", ram, STATE - RAM, words)
    return Fixture(bytes(ram), (), fill)


def startup_scratch_case(flags, scratch, extra, fill):
    ram = bytearray([fill] * PAGE)
    ram[INPUT - RAM + 30] = extra
    return Fixture(bytes(ram), (INPUT, flags), fill, (Register(0xb8020070, scratch),) +
                   write_registers(0xb8016020, 0xb8015100))


def timing_scale_case(clock, interval, fill):
    ram = bytearray([fill] * PAGE)
    struct.pack_into("<I", ram, INPUT - RAM, clock)
    division = (0x123456785fae7231, 0x017b8cdda05cf219) if interval else (0x5fae7231,)
    return Fixture(bytes(ram), (), fill, write_registers(0xb802006c, 0xb0001f84, 0xb0001f5c),
                   call_results=((DIVIDE, division), (CONVERT_OFFSET, 0x12345678), (CONVERT_INTERVAL, interval)))


def chip_settings_case(major, trim, fill):
    registers = (Register(0xb80200d4, 0x12ffffff, writable=True), Register(0xb0002000, 0x7f800020),
                 Register(0x0fe0825c, trim), Register(0xb80203fc, 0x9ae00421, writable=True),
                 Register(0xb8020130, 0x4d31a2d5))
    return Fixture(bytes([fill]) * PAGE, (), fill, registers + write_registers(0xb8018054, 0xb80213fc),
                   call_outputs=(("SYSTEM_ChipRevisionGet", bytes((0x82, major, 0x45, 0xba))),))


def rtcc_config_case(unit, channel, period, clock, fill, *, quotient=0xf98a7ab87c18ac3f):
    ram = bytearray([fill] * PAGE)
    struct.pack_into("<I", ram, INPUT - RAM, clock)
    pin = 7 if unit == 0xff else min(unit, 11)
    return Fixture(bytes(ram), (unit, channel), fill,
                   (Register(0xb801c030, period),) + write_registers(0x50038000 + (pin + 6) * 4),
                   call_results=((RTCC_RATE, 32768), (DIVIDE, (quotient, 0x94e538a71287ec53))))


def rtcc_config_cases():
    yield from sweep(rtcc_config_case, (0, 11, 12, 0xff), (0, 2, 3, 0xff),
                     (0xffffff00, 0x543), (0x97c134a1,))
    yield from sweep(rtcc_config_case, (7,), (1,), (0xffffff01,), (0x97c134a1,))
    for quotient in (0x00800000, 0x00400000, 0x01000000, 0xffffffff):
        for fill in FILLS:
            yield rtcc_config_case(7, 1, 0x1000, 38400000, fill, quotient=quotient)


RADIO_CLOCK_ACCESSORS = (
    Accessor("sli_rail_4520652711d56d79a92b925080040a23", "rail_power_manager.o", "power-manager-idle-status.c",
             (), (), partial(sweep, empty_case), local=True),
    Accessor("sli_rail_98702195dd5df205b66d73f7f1b701b5", RADIO, "radio-update-sequencer-field.c", ("state", "field"),
             (0xa,), sequencer_field_cases,
             result_words=0),
    Accessor("sli_rail_d0c1b6aa0db6742c099aa9a06dbabf70", RADIO, "radio-decode-signed-offset.c", ("encoded",),
             (6, 0x16, 0x22), partial(sweep, decode_case, (0,) + tuple(
                 ((value & 0x3ff) << 6) | 0x27 for value in (-512, -511, -312, -311, -310, -1, 0, 200, 511))),
             # Match LR at the linked RSSI caller's return to flash.
             additional_layouts=((0x35490, 0x400),)),
    Accessor(ENABLE_CLOCKS, RADIO, "radio-enable-block-clocks.c", (), (),
             partial(sweep, block_clocks_case, (0xa598b6e2, 0xa598b6ea, 0x58c70915)), result_words=0),
    Accessor("sli_rail_83b3e2e99c8f4d3fd0b62943447c7cff", RADIO, "radio-initialize-antenna-state.c", (), (),
             partial(sweep, antenna_case, (0, 1, 3)),
             calls=(Call(ENABLE_CLOCKS, ()), Call(CONFIG_SYNTH, ()), Call(CHIP_SETTINGS, ()),
                    Call(GET_ANTENNA, ()), Call(SET_ANTENNA, ("mode", "flags"))), result_words=0),
    Accessor("sli_rail_0a958662e0f9b48ba3742030a3e4e70c", RADIO, "radio-initialize-sequencer.c", (), (0x22,),
             partial(sweep, sequencer_case, ((0,), (0x1700ea19, 0x80004319), (0x01000000, 0x08000000, 0xf00000ff),
                                           (0x80f70000,), (0x02000000, 0), (0x04000000, 0))),
             globals=(Global(SEQUENCER_LOADER, STATE, f".data.{SEQUENCER_LOADER}"),),
             calls=(Call("load_sequencer", (), indirect=True),), result_words=0, instruction_budget=96),
    Accessor("sli_rail_7eef505a2ab2bf9ba8257b9a73e538f4", RADIO, "radio-load-sequencer-image.c", (), (),
             partial(sweep, load_sequencer_case, (0, 1, 931, 0xfedcbafe)),
             calls=(Call("memcpy", ("destination", "source", "size")), Call("sli_rail_9743c96ef075be688881e5d1e5667476", ())),
             globals=(Global(SEQUENCER_WORDS, STATE), Global(SEQUENCER_IMAGE, INPUT)), local=True, result_words=0),
    Accessor("sli_rail_1161b5fbd248b16b9006cacb961f2bf2", RADIO, "radio-apply-startup-scratch.c", ("handle", "flags"),
             (0xe, 0x1a), partial(sweep, startup_scratch_case, (0, 0x7f, 0x80, 0xff, 1 << 23),
                                  (0x12e42, 0x400000, 0xffbfffff, 0xffffffff), (0, 1, 0x80)),
             result_words=0),
    Accessor("sli_rail_4baddb3f7581dff171ab25f7b0ebdad3", "rfhal_timings.o", "radio-program-timing-scale.c", (), (0x40,),
             partial(sweep, timing_scale_case, (0, 1, 38400000, 1 << 27, 0xafffffff, 0xffffffff), (0, 32768, 0x71fedfaf)),
             globals=(Global(TIMER_CLOCK, INPUT), Global(SCALE, STATE, f".bss.{SCALE}")),
             calls=(DIVIDE_CALL, Call(CONVERT_OFFSET, ("offset",)), Call(CONVERT_INTERVAL, ("interval",))),
             result_words=0, instruction_budget=96),
    Accessor(CHIP_SETTINGS, RADIO, "radio-apply-chip-revision.c", (), (0x28, 0x3c),
             partial(sweep, chip_settings_case, (0, 2, 3, 4, 0xff), (0, 0xff, 0x7c43e2b9, 0x1ffff)),
             calls=(Call("SYSTEM_ChipRevisionGet", ("revision",), stack_output=(0, 4)),
                    Call("sli_rail_f53ff135c009d31a1baa0dc94b6c28f0", ())),
             globals=(Global(SAVED_TRIM, STATE),), result_words=0, instruction_budget=96),
    Accessor("sli_rail_b0d09aa0d08a9ecba14eb758811c09b4", "rfhal_rtccsync.o", "radio-configure-rtcc-sync.c",
             ("unit", "channel"), (4, 8, 0xe, 0x14, 0x18, 0x62, 0x84),
             rtcc_config_cases,
             calls=(Call(RTCC_RATE, (), local=True), DIVIDE_CALL, Call(ASSERT_HELPER, ("condition", "file", "line"))),
             globals=(Global(RTCC_STATE, STATE), Global(TIMER_CLOCK, INPUT)), instruction_budget=160),
)
