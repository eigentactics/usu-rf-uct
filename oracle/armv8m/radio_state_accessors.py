# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Fixtures for the radio startup, module configuration and timing helpers."""

from functools import partial
import struct

from .spec import PAGE, RAM, Accessor, Call, Fixture, Global, Register, sweep

RADIO = "rfhal_radio.o"
MODULE = "rfhal_module.o"
TIMINGS = "rfhal_timings.o"
RTCC = "rfhal_rtccsync.o"
OPTION_FLAGS = "sli_rail_125ec31d46a455a6cd0914d6eaef7418"
UPDATE_OPTIONS = "sli_rail_31e8e9e648a01e5cc4f5a8f5bfb13431"
DEFAULT_OPTIONS = "sli_rail_e19e9dbc170fb3b61b61cf232a51ebdc"
READ_PA_LIMIT = "sli_rail_3df7437604f0d12376a3089b4cd5e180"
CHECK_PA_SUPPLY = "sli_rail_446e19876e72ca2b74e31c09b94a4eea"
PA_LIMIT = "sli_rail_f79cb613c0d804d5b844145d8d088130"
TIMING_DEFAULTS = "sli_rail_12bc68fe404c9669cca1a5e2181bab07"
TIMING_SCALE = "sli_rail_9c2a5a1193e307c22559a2580488663c"
TIMING_PARAMETERS = "sli_rail_f9bca167b18e7011edfdb6d3ce9531c6"
PROFILE = "sli_rail_cb8a12f5bd0c458ceee6331009f9048b"
COPY_PROFILE = "sli_rail_f39a1761ed365f497139ce798b981b67"
CONVERT_OFFSET = "sli_rail_06b1ea13261364007801a74aa7e1e357"
CONVERT_TICKS = "sli_rail_34bce41ab8660dd545debb2103a67a60"

HANDLE = RAM + 0x100
DATA = RAM + 0x200
PARAMETERS = RAM + 0x300
STATE = RAM + 0x400


def bare_case(fill):
    return Fixture(bytes([fill]) * PAGE, (), fill)


def write_case(address, fill):
    return Fixture(bytes([fill]) * PAGE, (), fill, (Register(address, readable=False, writable=True),))


def callback_result(callee, result, fill):
    return Fixture(bytes([fill]) * PAGE, (), fill, call_results=((callee, result),))


def mark_module_option_case(flags, fill):
    ram = bytearray([fill] * PAGE)
    ram[STATE - RAM] = flags
    return Fixture(bytes(ram), (), fill)


def module_options_case(checked, mask, flags, fill):
    ram = bytearray([fill] * PAGE)
    ram[STATE - RAM] = flags
    return Fixture(bytes(ram), (checked, mask), fill)


def check_module_case(tag, fill):
    return Fixture(bytes([fill]) * PAGE, (tag,), fill)


def pa_limit_case(present, status, fill):
    ram = bytearray([fill] * PAGE)
    struct.pack_into("<H", ram, DATA - RAM + 28, 0x824d)
    return Fixture(bytes(ram), (DATA,), fill, call_results=((READ_PA_LIMIT, present), (CHECK_PA_SUPPLY, status)))


def rtcc_case(rate, divider_status, fill):
    return Fixture(bytes([fill]) * PAGE, (), fill, (Register(0x58000008, reads=divider_status),),
                   call_results=(("CMU_ClockFreqGet", rate),))


def timing_profile_case(profile, version, data, fill):
    ram = bytearray([fill] * PAGE)
    struct.pack_into("<I12xI", ram, DATA - RAM, version, data)
    struct.pack_into("<4I", ram, PARAMETERS - RAM, 0x345724fe, 0x014e5390, 0x13bbadf7, 0xbbb8fa31)
    return Fixture(bytes(ram), (profile,), fill, call_writes=(("memset", ((STATE, bytes(16)),)),))


def selector_case(profile, version, data, fill):
    return timing_profile_case(profile, version, data, fill)._replace(call_writes=())


def convert_offset_case(offset, scale, fill):
    ram = bytearray([fill] * PAGE)
    struct.pack_into("<I", ram, STATE - RAM, scale)
    return Fixture(bytes(ram), (offset & 0xffffffff,), fill)


def prepare_timing_case(delay, parameters, status, fill):
    ram = bytearray([fill] * PAGE)
    struct.pack_into("<4I", ram, STATE - RAM, 0x01234567, 0xdeadfe80, *parameters)
    return Fixture(bytes(ram), (delay,), fill, (Register(0xb0001ffc, DATA),),
                   call_results=((CONVERT_OFFSET, status),))


def adjust_timing_case(ticks, base, delta, fill):
    ram = bytearray([fill] * PAGE)
    struct.pack_into("<I", ram, HANDLE - RAM + 228, DATA)
    struct.pack_into("<i", ram, PARAMETERS - RAM + 4, delta)
    return Fixture(bytes(ram), (HANDLE, ticks, 0xcafe0000, base), fill,
                   call_results=((CONVERT_TICKS, 0x3eb927a0), (PROFILE, PARAMETERS)))


def locally_bound(name, kind, address=STATE):
    return Global(name, address, f".{kind}.{name}")


RADIO_STATE_ACCESSORS = (
    Accessor("sli_rail_a8ad4c6e1a6fd4bd419176ffe7e198ac", "rail_power_manager.o", "power-manager-yield-status.c",
             (), (), partial(sweep, bare_case), local=True),
    Accessor("sli_rail_f9e5228e0d9c01913b590cb22fe86427", RADIO, "radio-set-rac-request.c",
             (), (), partial(sweep, write_case, (0xb802107c,)), result_words=0),
    Accessor("sli_rail_d8be8114d0438e8c4744d07fb3afceb2", RADIO, "radio-clear-rac-request.c",
             (), (), partial(sweep, write_case, (0xb802207c,)), result_words=0),
    Accessor("sli_rail_29728e9d96985f5babe5fba5eab67a2d", RADIO, "radio-hfxo-rate.c",
             (), (), partial(sweep, callback_result, ("SystemHFXOClockGet",), (0, 38400000, 40000000)),
             calls=(Call("SystemHFXOClockGet", ()),)),
    Accessor("sli_rail_d0c6e35df4f62ff2ccc30047bb6d7dd3", MODULE, "radio-mark-module-option.c",
             (), (), partial(sweep, mark_module_option_case, (0, 8, 0xa5)), result_words=0,
             globals=(Global(OPTION_FLAGS, STATE),)),
    Accessor(UPDATE_OPTIONS, MODULE, "radio-update-module-options.c", ("known", "mask"), (6, 8),
             partial(sweep, module_options_case, (0, 1, 0x8000), (0, 1, 2, 0xff), (0, 16, 0x8e)),
             calls=(Call(DEFAULT_OPTIONS, ("known", "mask")),), globals=(Global(OPTION_FLAGS, STATE),), result_words=0, local=True),
    Accessor("sli_rail_3efaa4599d6fba5337d4875ea401c7b2", MODULE, "radio-check-module-option.c", ("tag",), (),
             partial(sweep, check_module_case, (0, 0xec450368, 0xec450369, 0xec45036a, 0xffffffff)),
             calls=(Call(UPDATE_OPTIONS, ("known", "mask"), local=True),)),
    Accessor("sli_rail_16822bd2b86dc02570b9f84b6dbd610e", MODULE, "radio-configure-module-power.c", ("configuration",),
             (8,), partial(sweep, pa_limit_case, (0, 1, 0x80000000), (0, 0x45)),
             calls=(Call(READ_PA_LIMIT, ("configuration",)), Call(CHECK_PA_SUPPLY, ("millivolts",))),
             globals=(locally_bound(PA_LIMIT, "bss"),)),
    Accessor("sli_rail_71aca977b0b0dada253660a43297fafa", RTCC, "radio-rtcc-counter-rate.c", (), (0x16,),
             partial(sweep, rtcc_case, (0, 32768, 40001, 0xffffffff), ((8,), (0, 0), (0, 0x10), (0xf0, 0xf0), (7, 0x76), (0x55, 0xa7))),
             calls=(Call("CMU_ClockFreqGet", ("clock",)),), local=True),
    Accessor(PROFILE, TIMINGS, "radio-timing-profile.c", ("profile",), (0, 6, 0xe),
             partial(sweep, selector_case, (0, DATA), (0, 1, 2, 0x80000000), (0, PARAMETERS)),
             globals=(locally_bound(TIMING_DEFAULTS, "rodata"),), local=True),
    Accessor(CONVERT_OFFSET, TIMINGS, "radio-timing-convert-offset.c", ("offset",), (),
             partial(sweep, convert_offset_case, (-0x80000000, -0xc001, -1, 0, 127, 128, 129, 60000, 0x1234567, 0x7fffffff),
                     (0, 0x0ffffff, 0x1000000, 0x1000001, 0x1ffffff, 0xa8831325, 0x80000000, 0xffffffff)),
             globals=(locally_bound(TIMING_SCALE, "bss"),)),
    Accessor(COPY_PROFILE, TIMINGS, "radio-timing-copy-profile.c", ("profile",), (2, 8, 0xc, 0x1c, 0x22),
             partial(sweep, timing_profile_case, (0, DATA), (0, 1, 2, 16, 17, 0x80000000), (0, PARAMETERS)),
             calls=(Call("memset", ("destination", "value", "size")),),
             globals=(locally_bound(TIMING_PARAMETERS, "bss"),), local=True, result_words=0, resume_after_it_store=True),
    Accessor("sli_rail_43ae21a22b6204273e89e527a423910e", TIMINGS, "radio-timing-preparation.c", ("delay",), (4,),
             partial(sweep, prepare_timing_case, (0, 1, 2, 0x10001, 0xffffffff), ((0, 0), (0x123, 0xf1579abc)), (0, 0xc34)),
             calls=(Call(COPY_PROFILE, ("profile",), local=True), Call(CONVERT_OFFSET, ("offset",))),
             globals=(locally_bound(TIMING_PARAMETERS, "bss"),)),
    Accessor("sli_rail_80090d97c419b275ef1f41db6daa21d4", TIMINGS, "radio-timing-adjust.c",
             ("handle", "ticks", "reserved", "base"), (0x1e,),
             partial(sweep, adjust_timing_case, (0, 0xe37), (0, 0x82bc9d73), (-0x80000000, -1501, -1500, -1499, -501, -500, -499, -1, 0, 1, 127, 498, 499, 500, 1499, 1500, 0x7fffffff)),
             calls=(Call(CONVERT_TICKS, ("ticks",)), Call(PROFILE, ("profile",), local=True, preserves=(2,)))),
)
