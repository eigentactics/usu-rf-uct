# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Fixtures for radio startup and its directly linked HAL helpers."""

from functools import partial
from itertools import product
import struct

from .spec import ASSERT_HELPER, ENTER_CRITICAL, EXIT_CRITICAL, FILLS, PAGE, RAM, Accessor, Call, Fixture, Global, Register, sweep

HANDLE = RAM + 0x100
FRAME = RAM + 0x500
ASSERT_FAILED = "sl_railcb_assert_failed"
ACTIVE = Global("RAIL_ActiveHandle", RAM + 0x310)
ASSERT_CODE = Global("sli_rail_assert_error_code", RAM + 0x314)
ASSERT_LINE = Global("sli_rail_assert_line_number", RAM + 0x318)
ASSERT_HANDLE = Global("sli_rail_assert_rail_handle", RAM + 0x31c)
DEFAULT_RATE = "sli_rail_32fca4e0317a75a73f64b707fd6986c3"
PHY_PROBE = "sli_rail_e37c2f8c4e95a72e70099c8f3fa2cfe4"
PA_FACTORY_TRIM = "sli_rail_8d2fc9bfaae0bc31115964511b2e7310"
PA_LOWER = "sli_rail_3f0d392ae63aa03fb9828289e130e544"
PA_UPPER = "sli_rail_5140cb7c3d903562f1af973f6b0f27df"
PA_CALIBRATION = "sli_rail_6724616e7166dbb5467b23ec291a8c3c"
PA_DEFAULT_PROFILE = "sli_rail_2c9cea2e39115970629b2d9e9dce8bc2"
PA_PROFILE_PTR = "sli_rail_e119b6e8991410a924ce1e2fa666a230"
CLOCK = "sli_rail_77815a23ee974b1b058991f6802f3a27"
PA_CLOCK_SCALE = "sli_rail_8bcb7082e48e6ff370e12cbf831416d4"
PA_GLOBALS = (
    Global(PA_FACTORY_TRIM, RAM + 0x520, ".data." + PA_FACTORY_TRIM),
    Global(PA_LOWER, RAM + 0x524, ".data." + PA_LOWER),
    Global(PA_UPPER, RAM + 0x528, ".data." + PA_UPPER),
    Global(PA_CALIBRATION, RAM + 0x52c, ".data." + PA_CALIBRATION),
    Global(PA_DEFAULT_PROFILE, RAM + 0x600, ".rodata." + PA_DEFAULT_PROFILE),
    Global(PA_PROFILE_PTR, RAM + 0x650, ".bss." + PA_PROFILE_PTR),
    Global(CLOCK, RAM + 0x654),
    Global(PA_CLOCK_SCALE, RAM + 0x658, ".bss." + PA_CLOCK_SCALE),
)


def data(fill):
    return bytearray([fill] * PAGE)


def register_write(address, *, width=4):
    return Register(address, width=width, readable=False, writable=True)


def assert_case(condition, code, active, fill):
    ram = data(fill)
    struct.pack_into("<I", ram, ACTIVE.address - RAM, active)
    return Fixture(bytes(ram), (condition, code, 0x03da), fill)


def reset_fifo_case(status, fill):
    addresses = (0x540060ec, 0x540060e0, 0x54004030, 0x5400602c, 0x540050ec)
    return Fixture(bytes(data(fill)), (), fill, (Register(0x540040ec, status), *map(register_write, addresses)))


def rate_case(mode, phy, flags, options, channel, fill):
    ram = data(fill)
    ram[HANDLE - RAM + 39] = mode
    ram[FRAME - RAM + 17] = phy
    struct.pack_into("<I", ram, HANDLE - RAM + 344, flags)
    struct.pack_into("<I", ram, HANDLE - RAM + 152, options)
    struct.pack_into("<H", ram, FRAME - RAM + 20, channel)
    return Fixture(bytes(ram), (HANDLE, FRAME), fill, call_results=((DEFAULT_RATE, 0x62675),))


def rate_cases():
    yield from sweep(rate_case, (0, 5, 6, 7, 8, 255), (0, 1, 2, 3, 255), (0,), (0,), (0,))
    yield from sweep(rate_case, (7,), (3,), (0, 0x80), (0, 13, 15, 0x10d, 0xff), (26, 27, 0xffff))
    yield from sweep(rate_case, (1, 2), (3,), (0,), (0,), (0,))
    yield from sweep(rate_case, (7,), (3,), (0x80,), (0x1d, 0x2d, 0x4d, 0x8d, 0x1000d), (27,))


def no_arguments_cases():
    for fill in FILLS:
        yield Fixture(bytes(data(fill)), (), fill)


def temperature_case(value, fill):
    return Fixture(bytes(data(fill)), (), fill,
                   (Register(0xb0001f49, value, width=1, writable=True), register_write(0xb0001f4a, width=2)))


def pa_case(attenuation, enabled, revision, trim, frequency, fill):
    ram = data(fill)
    ram[0x52c] = enabled
    struct.pack_into("<I", ram, 0x654, frequency)
    registers = (Register(0xb80207fc, attenuation), Register(0x0fe08000, revision), Register(0x0fe08250, trim))
    return Fixture(bytes(ram), (), fill, registers)


def pa_cases():
    yield from sweep(pa_case, (0, 0x00ffffff, 0xffffffff), (0, 1, 255), (0x04ffffff, 0x05000000, 0xffffffff),
                     (0, 0xffffffff), (38400000,))
    yield from sweep(pa_case, (0xce739d61,), (1,), (0x05000000,), (0x8a61c9d7,), (0, 6249, 6250, 6251, 0xffffffff))


def phy_case(probe, settings, fill):
    return Fixture(bytes(data(fill)), (HANDLE,), fill,
                   (Register(0xb0001ffc, settings), register_write(0xb801d100)),
                   call_results=((PHY_PROBE, probe),))


TIMER_SHUTDOWN = "sli_rail_7d21fe302d0d5665ba214fb0ae622db7"
UPDATE_EVENTS = "sli_rail_e56520736dccfc6b4febe00b533ea27a"
DISABLE_COMPARE = "sli_rail_4f93cdd7aecf168775f2a95c9141aec8"
PROGRAM_COMPARE = "sli_rail_30b95b9e98ec0997b2a8f05421916f4a"
TIMER_OWNER = "sli_rail_e596de4f8292ec5a59bf4d802ccf94ce"
TIMER_CONTEXT = "sli_rail_8b603bfacbd416d9fed4157d0fe5952f"
TIMER_PENDING = "sli_rail_788a850e8c59ec185d8b5df36a1937cc"
TIMER_TIME = "sli_rail_ed16766c587fa63e77da03f1b51ef62a"
TIMER_DISPATCH = "sli_rail_e249e111bd82b72456bdb4a8b657bbcc"
TIMER_GLOBALS = (
    Global(TIMER_OWNER, RAM + 0x600, ".bss." + TIMER_OWNER),
    Global(TIMER_CONTEXT, RAM + 0x604, ".bss." + TIMER_CONTEXT),
    Global(TIMER_PENDING, RAM + 0x608, ".bss." + TIMER_PENDING),
    Global(TIMER_TIME, RAM + 0x60c, ".bss." + TIMER_TIME),
    Global(TIMER_DISPATCH, RAM + 0x610),
)
OPTION_CHECK = "sli_rail_3339c86656af5bd3809fcaff6decfb50"
OPTION_SYNC = "sli_rail_b4349430825f42395f1799b2ff8bb1b4"
OPTION_ACTION = "sli_rail_98702195dd5df205b66d73f7f1b701b5"
OPTION_SCRATCH = "sli_rail_1161b5fbd248b16b9006cacb961f2bf2"
OPTION_SET_8 = "sli_rail_0fcb2d75494993f121b931b03a54c62c"
OPTION_CLEAR_8 = "sli_rail_f9e5228e0d9c01913b590cb22fe86427"
OPTION_SET_9 = "sli_rail_107f383da9004c7c039de184830a3649"
OPTION_CLEAR_9 = "sli_rail_d8be8114d0438e8c4744d07fb3afceb2"
OPTION_READ = "sli_rail_96577671910ba9d37f76eb1d7ff4f147"
OPTION_CALLBACK = Global("sli_rail_2c83a429df0ac09a485d2660685c629a", RAM + 0x640)
PREPARE_TIMING = "sli_rail_f39a1761ed365f497139ce798b981b67"
SCALE_DELAY = "sli_rail_06b1ea13261364007801a74aa7e1e357"
TIMING_EXTEND = "sli_rail_43ae21a22b6204273e89e527a423910e"
TIMING_CHECK = "sli_rail_5cc919fc20dd52f2d4dcd0fd622a0329"
TIMING_OFFSETS = "sli_rail_f9bca167b18e7011edfdb6d3ce9531c6"
TIMING_FACTOR = "sli_rail_9c2a5a1193e307c22559a2580488663c"
TIMING_CALLBACK = "sli_rail_1735c4d38e84f6ce03a9829499886986"
TIMING_GLOBALS = (
    Global(TIMING_OFFSETS, RAM + 0x690, ".bss." + TIMING_OFFSETS),
    Global(TIMING_FACTOR, RAM + 0x6a0, ".bss." + TIMING_FACTOR),
    Global(TIMING_CALLBACK, RAM + 0x6a4, ".bss." + TIMING_CALLBACK),
    ACTIVE,
)
CRITICAL_IN = Call(ENTER_CRITICAL, ())
CRITICAL_OUT = Call(EXIT_CRITICAL, ("interrupts",), result_words=0)


def schedule_case(mode, current, owner, ready, status, when, programmed, fill):
    ram = data(fill)
    struct.pack_into("<I", ram, 0x600, current)
    values = (when, mode, owner, 0x2c9148e1)
    results = ((TIMER_SHUTDOWN, 0x315b), (ENTER_CRITICAL, 0x218a), (PROGRAM_COMPARE, ready), ("status", status))
    callbacks = ((RAM + 0x610, "status"), (RAM + 0x614, "action"))
    return Fixture(bytes(ram), values, fill, call_results=results, callbacks=callbacks,
                   call_outputs=((PROGRAM_COMPARE, struct.pack("<I", programmed)),))


def schedule_cases():
    for mode, current, owner, ready, status in (
        (2, 1, 0, 0, 0), (0, 7, 5, 1, 0), (0, 0, 1, 0, 0), (0, 0, 1, 1, 0),
        (1, 7, 7, 1, 33), (1, 7, 7, 1, 3), (0xffffffff, 5, 0, 1, 33),
        # The ownership test is equality, not a bit-subset test.
        (0, 1, 3, 1, 0),
        # Only status 33 dispatches the follow-up action.
        (1, 7, 7, 1, 34),
    ):
        for before, after in ((0x6293412, 0x7013ae02), (0, 0), (0xffffffff, 0x85b167)):
            for fill in FILLS:
                yield schedule_case(mode, current, owner, ready, status, before, after, fill)


def option_case(mask, options, ready, flags, channels, status, fill):
    ram = data(fill)
    ram[HANDLE - RAM + 37] = flags
    struct.pack_into("<H", ram, HANDLE - RAM + 46, channels[0])
    struct.pack_into("<HH", ram, HANDLE - RAM + 298, *channels[1:])
    struct.pack_into("<I", ram, HANDLE - RAM + 148, 0x79a5b012)
    struct.pack_into("<I", ram, HANDLE - RAM + 228, 0x549c8134)
    addresses = (0xb800604c, 0xb800504c, 0xb8015024, 0xb8016024, 0xb8022070, 0xb8004054,
                 0xb8015020, 0xb8016100, 0xb800402c, 0xb0001f4c, 0xb8020010)
    registers = (*map(register_write, addresses), register_write(0xb0001ec4, width=1))
    return Fixture(bytes(ram), (HANDLE, mask, options), fill, registers,
                   ((OPTION_CHECK, ready), (ENTER_CRITICAL, 0x3126), (OPTION_READ, status)),
                   ((OPTION_CALLBACK.address, "option_callback"),))


def option_cases():
    for mask, options, ready, flags in (
        (0, 0, 0, 0), (0xffffffff, 0, 0, 0), (0xffffffff, 0, 1, 1),
        (0xffffffff, 0xffffffff, 1, 0), (0xffffffff, 0xffffffff, 1, 1),
        (0xffffffff, 0x82020585, 0, 1), (0x400, 0, 0, 0), (0x400, 0, 0, 1),
        (0x460, 0x400, 0, 1), (0x60, 0, 0, 1), (0xffffffff, 0x1f0ba582, 1, 1),
    ):
        for channels in ((25, 25, 26), (26, 25, 26), (24, 25, 26)):
            for fill in FILLS:
                yield option_case(mask, options, ready, flags, channels, 0xe7a21846, fill)


def timing_setup_case(mask, delay, callback, check, factor, fill):
    ram = data(fill)
    param = RAM + 0x710 if delay is not None else 0
    if delay is not None:
        struct.pack_into("<7IH", ram, 0x710, *delay)
    struct.pack_into("<I", ram, ACTIVE.address - RAM, HANDLE)
    struct.pack_into("<I", ram, HANDLE - RAM + 216, 0x1d9b380e)
    struct.pack_into("<4III", ram, 0x690, 17, 0x19ed0876, 0x3854efd9, 0x2335, factor, 0)
    results = ((SCALE_DELAY, 0x2198473), (TIMING_CHECK, check), (TIMING_EXTEND, 0x6913773))
    callbacks = ((RAM + 0x6a4, "timing_callback"),) if callback else ()
    return Fixture(bytes(ram), (param, RAM + 0x800, RAM + 0x900, mask), fill,
                   (Register(0xb0001f6c, 0x830d2675),), results, callbacks)


def timing_setup_cases():
    settings = (None, (0,) * 8, (1, 2, 3, 4, 5, 6, 7, 8),
                (0xfffffffe, 0x80000001, 11, 0, 15, 77, 16, 0xffff), (6, 0, 0, 0x4936732, 0, 255, 0, 0))
    for mask, delay, callback_state, fill in product((0, 2, 4, 6, 7), settings, ((0, 0), (1, 0), (1, 1)), FILLS):
        callback, check = callback_state
        yield timing_setup_case(mask, delay, callback, check, 0x09c2a0e1, fill)


RADIO_STARTUP_ACCESSORS = (
    Accessor(ASSERT_HELPER, "rail_assert.o", "report-radio-assertion.c", ("condition", "error", "line"), (2,),
             partial(sweep, assert_case, (0, 1, 0x80000000), (0, 20, 0xffffffff), (0, HANDLE)),
             globals=(ACTIVE, ASSERT_CODE, ASSERT_LINE, ASSERT_HANDLE), result_words=0,
             calls=(Call(ASSERT_FAILED, ("handle", "error", "line"), result_words=0),)),
    Accessor("sli_rail_cd2294a9b77625e0ea5276bdf2a90514", "rail_rf_hal.o", "reset-radio-hal-tx-fifo.c", (), (0x20,),
             partial(sweep, reset_fifo_case, (0, 1, 2, 4, 8, 0x80000000, 0xffffffff)),
             local=True, result_words=0, private_frame=True, resume_after_it_store=True),
    Accessor("sli_rail_83a3874c81bc5511d0e4d7f8af307385", "rail_rf_hal.o", "read-radio-frame-bit-rate.c", ("radio", "frame"),
             (8, 0xc, 0x10, 0x14, 0x18, 0x20, 0x2c, 0x32), rate_cases,
             local=True, calls=(Call(DEFAULT_RATE, ("radio", "frame")),)),
    Accessor("sli_rail_c95e9d4ad5fb39bdcaabe1c820867429", "rail_rf_hal.o", "clear-radio-fifo-settings.c", (), (),
             no_arguments_cases, calls=(Call("memset", ("destination", "value", "count")),)),
    Accessor("sli_rail_2079853137a39b9d404b4228d973f1ee", "rfhal_tempcal.o", "initialize-radio-temperature-calibration.c",
             (), (), partial(sweep, temperature_case, (0, 1, 2, 0x7f, 0x80, 255)), result_words=0),
    Accessor("sli_rail_538e671f17d827f5e8fbb6213721d612", "rfhal_pa.o", "initialize-radio-pa-trim.c", (),
             (0xc, 0x28, 0x2e, 0x3c), pa_cases, globals=PA_GLOBALS, result_words=0),
    Accessor("sli_rail_0390333908b9b36d5ab834e553f87374", "generic_phy.o", "initialize-radio-phy.c", ("handle",), (0x56,),
             partial(sweep, phy_case, (0, 1, 0x80000000), (0, 0x83c7164a)), result_words=0, instruction_budget=128,
             calls=(Call("sli_rail_83b3e2e99c8f4d3fd0b62943447c7cff", (), result_words=0),
                    Call("sli_rail_c34bfa9af18e68c24adf7137035e88f0", (), result_words=0, local=True),
                    Call("sli_rail_32732aa1d78833fa65026efd536f2c3e", ("state",), result_words=0),
                    Call("sli_rail_0a958662e0f9b48ba3742030a3e4e70c", (), result_words=0),
                    Call("sli_rail_a2bb09bbf0f5a66273c06b6551b0acd9", (), result_words=0),
                    Call("sli_rail_2867cf1f7327fd002fccf5d8ded311be", (), result_words=0),
                    Call("sli_rail_4baddb3f7581dff171ab25f7b0ebdad3", (), result_words=0),
                    Call("sli_rail_970d9248a37232567f89ad6c94dd6fe8", ("timing", "control", "registers", "count"), result_words=0),
                    Call("sli_rail_6fba69fb8464276fb40686c982612f36", ("channel", "source"), result_words=0),
                    Call(PHY_PROBE, ()), Call(ASSERT_HELPER, ("condition", "error", "line"), result_words=0),
                    Call("sli_rail_ffff6fd8b93bee8f8f3297dc48915167", (), result_words=0),
                    Call("sli_rail_c36d58880426266e9a928d6ac9ae9371", ("enable",), result_words=0))),
    Accessor("sli_rail_ac518f867270b9f0917e2ebaa1bf7e9f", "rail_rf_hal.o", "schedule-radio-hal-timer.c",
             ("when", "mode", "owner", "context"), (0xe, 0x24, 0x28, 0x72, 0x80), schedule_cases,
             globals=TIMER_GLOBALS, instruction_budget=140,
             calls=(Call(TIMER_SHUTDOWN, ()), CRITICAL_IN, CRITICAL_OUT,
                    Call(UPDATE_EVENTS, ("first", "second", "third", "fourth", "fifth", "sixth"), result_words=0),
                    Call(DISABLE_COMPARE, ("channel",), result_words=0),
                    Call(PROGRAM_COMPARE, ("channel", "time", "mode", "flags"), stack_input=(1, 4), stack_output=(1, 4)),
                    Call("status", (), indirect=True), Call("action", ("channel", "mode"), indirect=True, result_words=0))),
    Accessor("sli_rail_c1ee6010aaf86bbd071153c63f21d1bb", "rail_rf_hal.o", "apply-radio-hal-options.c",
             ("state", "mask", "options"), (0x2e, 0x36, 0x44, 0x54, 0x5a, 0x66, 0x6a, 0xa6, 0xaa, 0xb2, 0xb6, 0xc0,
                                             0xc6, 0xce, 0xd8, 0x114, 0x11c), option_cases,
             globals=(OPTION_CALLBACK,), instruction_budget=180,
             calls=(Call(OPTION_CHECK, ("state", "mode")), Call(OPTION_SYNC, (), result_words=0),
                    CRITICAL_IN, Call(OPTION_ACTION, ("channel", "mode"), result_words=0), CRITICAL_OUT,
                    Call(OPTION_SCRATCH, ("state", "options"), result_words=0),
                    Call(OPTION_SET_8, (), result_words=0), Call(OPTION_CLEAR_8, (), result_words=0),
                    Call(OPTION_SET_9, (), result_words=0), Call(OPTION_CLEAR_9, (), result_words=0),
                    Call("option_callback", ("state", "enable"), indirect=True, result_words=0),
                    Call(OPTION_READ, ("state", "profile"), local=True))),
    Accessor("sli_rail_970d9248a37232567f89ad6c94dd6fe8", "rfhal_timings.o", "apply-radio-timing-registers.c",
             ("delay", "profile", "registers", "mask"), (0x10, 0x1a, 0x1c, 0x28, 0x36, 0x54, 0x5e, 0x7a, 0x9c, 0xe0,
                                                        0xe8, 0x104, 0x108, 0x11c), timing_setup_cases,
             globals=TIMING_GLOBALS, result_words=0, instruction_budget=180,
             calls=(Call(PREPARE_TIMING, ("profile",), result_words=0), Call(SCALE_DELAY, ("delay",)),
                    Call(TIMING_CHECK, ("state",)), Call(TIMING_EXTEND, ("delay",)),
                    Call("timing_callback", ("handle_field", "offsets", "registers"), indirect=True, result_words=0))),
)
