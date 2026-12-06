# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Fixture definitions for the workload-reached protocol timer call paths."""

from functools import partial
import itertools
import struct

from .spec import (ASSERT_HELPER, ENTER_CRITICAL, EXIT_CRITICAL, FILLS, PAGE, RAM,
                   Accessor, Call, Fixture, Global, Register, sweep)
GET_RADIO_TIME = "sli_rail_2223a417874d3df58e7836e188fbd679"
RADIO_TIMER_PENDING = "sli_rail_c9f5f82992a5491cdc5f474e9fb4397f"
DEACTIVATE_TIMER = "sli_rail_03a02e949ccb07bdf2c116a95bc1063d"
CANCEL_TIMER = "sli_rail_46d4d880bf0f8a99b62c3197578ec82f"
UPDATE_TIMER_QUEUE = "sli_rail_1df40cba4c05737196028c0eb242c896"
ENTER_ATOMIC = "CORE_EnterAtomic"
EXIT_ATOMIC = "CORE_ExitAtomic"


def time_case(status, fill):
    return Fixture(bytes([fill]) * PAGE, (RAM + 0x100,), fill, call_results=((GET_RADIO_TIME, status),))


def delay_cases():
    rows = ((0, (0, 0)), (10, (0, 10)), (10, (0, 0, 5, 10)), (10, (3, 15)),
            (5, (0xfffffffe, 0xffffffff, 1, 3)),
            (0xffffffff, (100, 100, 50, 99)))
    yield from sweep(delay_case, rows)


def delay_case(row, fill):
    delay, values = row
    return Fixture(bytes([fill]) * PAGE, (delay,), fill, call_results=((GET_RADIO_TIME, values),))


def compare_enable_case(channel, reg, fill):
    return Fixture(bytes([fill]) * PAGE, (channel,), fill, (Register(0xb801c000 + (channel + 16) * 16, reg),))


def command_case(fill):
    return Fixture(bytes([fill]) * PAGE, (), fill, (Register(0xb801c00c, readable=False, writable=True),))


def cancel_case(pending, status, fill):
    return Fixture(bytes([fill]) * PAGE, (RAM + 0x100,), fill,
                   call_results=((RADIO_TIMER_PENDING, pending), (DEACTIVATE_TIMER, status)))


def atomic_cancel_case(state, result, fill):
    return Fixture(bytes([fill]) * PAGE, (RAM + 0x100,), fill,
                   call_results=((ENTER_ATOMIC, state), (UPDATE_TIMER_QUEUE, result)))

TIMER_LEAVES = (
    Accessor("sl_rail_get_time", "rail_timer.o", "get-radio-time.c", ("handle",), (),
             partial(sweep, time_case, (0, 1, 0x7fffffff, 0x80000000, 0xffffffff)), calls=(Call(GET_RADIO_TIME, ()),)),
    Accessor("sli_rail_880ea347ba5a380aeb65b9c33560ef79", "rfhal_protimer.o", "wait-radio-time.c",
             ("delay",), (0x12,), delay_cases, calls=(Call(GET_RADIO_TIME, ()),), result_words=0),
    Accessor("sli_rail_bda0c15173302986042c4866e7e8cb7e", "rfhal_protimer.o", "get-radio-compare-enable.c",
             ("channel",), (), partial(sweep, compare_enable_case, (0, 1, 3, 7), (0, 1, 0xfffffffe, 0xffffffff))),
    Accessor("sli_rail_4aff3cd2f4ff81ffa9da09f59bb74c75", "rfhal_protimer.o", "trace-radio-timer-command.c",
             (), (), partial(sweep, command_case), calls=(Call("PTI_AuxdataOutput", ("value",)),), result_words=0),
    Accessor(CANCEL_TIMER, "rail_timer.o", "cancel-radio-timer.c", ("timer",), (8,),
             partial(sweep, cancel_case, (0, 1, 0xffffffff), (0, 1, 0x89abcdef)),
             calls=(Call(RADIO_TIMER_PENDING, ("timer",)), Call(DEACTIVATE_TIMER, ("timer",))), local=True),
    Accessor("sli_rail_6ee1adb97b9565416c32b15bc8622e24", "rail_timer.o", "cancel-radio-timer-atomic.c",
             ("timer",), (), partial(sweep, atomic_cancel_case, (0, 1, 0xdeadbeef), (0, 1, 0xffffffff)),
             calls=(Call(ENTER_ATOMIC, ()), Call(CANCEL_TIMER, ("timer",)),
                    Call(UPDATE_TIMER_QUEUE, ("timer",)), Call(EXIT_ATOMIC, ("state",)))),
)
OPERATIONS = "sli_rail_813dcaad6866f2821b51b623b01c96aa"
SCHEDULE_DRIVER = "sli_rail_e2c55c14e1f5adab2d585f317054a417"
COUNTER = "sli_rail_c51be8ee5a1368e218ec48a993030c0a"
EXTEND = "sli_rail_d719a3d2ca6e46eb867c00e49830ab76"
CONVERT = "sli_rail_3d752c35229134eb0acd91db488d7c4c"
COUNTER_HIGH = "sli_rail_b1a34801bf30cc1514fb2857dcf77060"
COMPARE_BITMAP = "sli_rail_0d06f1ee4ad18ea63440e3dab85db2cd"
CLOCK_RATIO = "sli_rail_c7980f557a73b849d1407fee61157f91"
CLOCK_RATE = "sli_rail_5f12b34062831b04c973e29e5af1c3e1"
INTERVAL_TO_CYCLES = "sli_rail_7d3a1869e513ae489062baee556a687c"
EXPONENT = "sli_rail_cce7d85484c61679fa453be43f3b41ca"
CLOCK_ENABLE = "sli_rail_d0624f6fcee08e0118682e206e15dbd7"


def multitimer_case(setter, status, fill):
    timer, operations = RAM + 0x100, RAM + 0x200
    if setter:
        args = (RAM, timer, 0xabcdef01, 2, 0x11111111, 0x22222222)
        offset = 20
    else:
        args = (RAM, timer)
        offset = 24
    return Fixture(bytes([fill]) * PAGE, args, fill, callbacks=((operations + offset, "operation"),),
                   call_results=((OPERATIONS, operations), ("operation", status)))


def schedule_case(state, status, mode, fill):
    args = (RAM + 0x100, 0x7f3456ab, mode, 0x11111111, 0x22222222)
    return Fixture(bytes([fill]) * PAGE, args, fill,
                   call_results=((ENTER_ATOMIC, state), (SCHEDULE_DRIVER, status)))


def counter_case(high, flag, fill):
    ram = bytearray([fill] * PAGE)
    ram[0x300 + 20] = high
    reads = (0xfffffff0, 0x14) if flag & 4 else (0xfffffff0,)
    registers = (Register(0xb801c020, reads=reads), Register(0xb801c064, flag))
    return Fixture(bytes(ram), (), fill, registers, ((ENTER_ATOMIC, 0xdeadbeef),))


def convert_case(captured, ticks, status, fill):
    entry = EXTEND if captured else COUNTER
    return Fixture(bytes([fill]) * PAGE, (0x81234567,) if captured else (), fill,
                   call_results=((entry, ticks), (CONVERT, status)))


def extend_case(low, past, high, fill, *, current_low=0x80000000):
    current = (high << 32) | current_low
    return Fixture(bytes([fill]) * PAGE, (low, past), fill, call_results=((COUNTER, current),))


def extend_cases():
    yield from sweep(extend_case, (0, 0x80000000, 0xffffffff), (0, 1, 0x80), (0, 3))
    rows = ((1, 0, 1, 0xfffffffe), (0xfffffffe, 1, 2, 1), (1, 1, 0, 0),
            (1, 0, 3, 1), (0xfffffffe, 0, 2, 0xffffffff), (0x7fffffff, 1, 1, 0x80000000))
    for (low, past, high, current_low), fill in itertools.product(rows, FILLS):
        yield extend_case(low, past, high, fill, current_low=current_low)


def compare_clear_case(channel, bitmap, fill):
    ram = bytearray([fill] * PAGE)
    ram[0x300] = bitmap
    registers = (Register(0xb801e100 + channel * 16, readable=False, writable=True),
                 Register(0xb801e064, readable=False, writable=True))
    return Fixture(bytes(ram), (channel,), fill, registers, ((ENTER_CRITICAL, 0x30000004),))


def exponent_case(ticks, fill):
    return Fixture(bytes([fill]) * PAGE, (ticks & 0xffffffff, ticks >> 32), fill)


def exponent_cases():
    limits = (2_000_000 << shift for shift in range(15))
    boundaries = (limit + delta for limit in limits for delta in (-1, 0, 1))
    yield from sweep(exponent_case, (0, 1, *boundaries, 0xffffffffffffffff))

    # Deterministic mutation witnesses for operand substitutions in the
    # split 64-bit shift and for bypassing the loop's high-word update.
    # The saved-register values make the r7/r8/r11 substitutions independent
    # of the engine's default register fill.
    witnesses = (
        (0x12FA1C2BA4C61B82, 0xFF, 9, ()),
        (0x22E2058E41CB202A, 0xFF, 7, ()),
        (0x091B3B603E445BA5, 0xFF, 5, ((8, 0x01F6BF37),)),
        (0xBB923A7630081E5A, 0x00, 8, ((7, 0xF3B1AB0E),)),
        (0x307595C9586B9ADD, 0x00, 13, ((11, 0x3BAFF10E),)),
        (0x7677E9E81713C68F, 0xFF, 1, ()),
    )
    for ticks, fill, flags, saved_registers in witnesses:
        yield Fixture(
            bytes([fill]) * PAGE,
            (ticks & 0xFFFF_FFFF, ticks >> 32),
            fill,
            entry_flags=flags << 28,
            saved_registers=saved_registers,
        )


def cycles_case(interval, state, fill):
    reads = (0x8000, state) if state is not None else (0,)
    return Fixture(bytes([fill]) * PAGE, (interval,), fill, (Register(0xb800c020, reads=reads),),
                   ((CLOCK_RATE, 10_000_000), (CLOCK_RATIO, 13_000_000), ("__aeabi_uldivmod", 0x12345678abcdefff)))


def wake_case(cycles, exponent, clock, status, fill):
    registers = (Register(0xb800c020, clock), Register(0xb800e088, readable=False, writable=True),
                 Register(0xb800d088, readable=False, writable=True))
    return Fixture(bytes([fill]) * PAGE, (0xeadf4321, 0x1919), fill, registers,
                   ((INTERVAL_TO_CYCLES, cycles), (EXPONENT, exponent), (CLOCK_ENABLE, status)))

TIMER_CONTROL = (
    Accessor("sl_rail_set_multi_timer", "rail_singleprotocol.o", "set-multitimer.c",
             ("handle", "timer", "expiration", "mode", "callback", "context"), (),
             partial(sweep, multitimer_case, (True,), (0, 5, 0x80000000)),
             calls=(Call(OPERATIONS, (), preserves=(1, 2), local=True),
                    Call("operation", ("timer", "expiration", "mode", "callback", "context"), indirect=True))),
    Accessor("sl_rail_cancel_multi_timer", "rail_singleprotocol.o", "cancel-multitimer.c", ("handle", "timer"), (),
             partial(sweep, multitimer_case, (False,), (0, 5, 0x80000000)),
             calls=(Call(OPERATIONS, (), preserves=(1,), local=True), Call("operation", ("timer",), indirect=True))),
    Accessor("sli_rail_80a95b4aaea926537c097a70e34624c5", "rail_timer.o", "set-radio-timer-atomic.c",
             ("timer", "expiration", "mode", "callback", "context"), (),
             partial(sweep, schedule_case, (0, 0x80abcdef), (0, 43), (0, 2, 0xff)),
             calls=(Call(ENTER_ATOMIC, ()), Call(CANCEL_TIMER, ("timer",)),
                    Call(SCHEDULE_DRIVER, ("timer", "expiration", "mode", "options", "callback", "reserved", "context")),
                    Call(EXIT_ATOMIC, ("state",)))),
    Accessor(COUNTER, "rfhal_protimer.o", "read-radio-counter.c", (), (0x14,),
             partial(sweep, counter_case, (0, 1, 2, 3, 0x7f, 0x80, 0xff), (0, 4, 0xfffffffb, 0xffffffff)),
             calls=(Call(ENTER_ATOMIC, ()), Call(EXIT_ATOMIC, ("state",), preserves_flags=True)),
             globals=(Global(COUNTER_HIGH, RAM + 0x300),), result_words=2),
    Accessor(GET_RADIO_TIME, "rfhal_protimer.o", "convert-radio-time.c", (), (),
             partial(sweep, convert_case, (False,), (0, 0x1abcdef80, 0x3ffffffff), (0, 0x80000000, 0xffffffff)),
             calls=(Call(COUNTER, (), result_words=2), Call(CONVERT, ("low", "high")))),
    Accessor(EXTEND, "rfhal_protimer.o", "radio-counter-extend.c", ("low", "past"), (0xa, 0xe, 0x1c),
             extend_cases,
             calls=(Call(COUNTER, (), result_words=2),), result_words=2),
    Accessor("sli_rail_34bce41ab8660dd545debb2103a67a60", "rfhal_protimer.o", "radio-capture-to-time.c",
             ("captured",), (), partial(sweep, convert_case, (True,), (0, 0x182345678, 0x3ffffffff), (0, 0xffffffff)),
             calls=(Call(EXTEND, ("captured", "past"), result_words=2), Call(CONVERT, ("low", "high")))),
    Accessor("sli_rail_4f93cdd7aecf168775f2a95c9141aec8", "rfhal_protimer.o", "disable-radio-compare.c",
             ("channel",), (), partial(sweep, compare_clear_case, (0, 1, 3, 7), (0, 0x55, 0xff)),
             calls=(Call(ENTER_CRITICAL, ()), Call(EXIT_CRITICAL, ("state",))), result_words=0,
             globals=(Global(COMPARE_BITMAP, RAM + 0x300, f".bss.{COMPARE_BITMAP}"),)),
    Accessor(EXPONENT, "rfhal_protimer.o", "select-timer-exponent.c", ("low", "high"), (0x22, 0x28),
             exponent_cases,
             instruction_budget=280, private_frame=True),
    Accessor(INTERVAL_TO_CYCLES, "rfhal_protimer.o", "timer-interval-to-cycles.c", ("interval",), (0xa, 0x26, 0x3e),
             partial(sweep, cycles_case, (0, 1, 0x81000001, 0xffffffff),
                     (None, 0, 1 << 26, (7 << 26) | (2 << 21) | (3 << 16),
                      (63 << 26) | (31 << 21) | (30 << 16), (17 << 21) | (11 << 16),
                      (16 << 26) | (31 << 16),
                      (1 << 21) | (1 << 16), (4 << 21) | (1 << 16),
                      (8 << 21) | (1 << 16), (16 << 21) | (1 << 16))),
             calls=(Call(CLOCK_RATE, ()), Call(CLOCK_RATIO, ()), Call(ASSERT_HELPER, ("condition", "file", "line")),
                    Call("__aeabi_uldivmod", ("dividend_low", "dividend_high", "divisor_low", "divisor_high"), result_words=2)),
             result_words=2),
    Accessor("sli_rail_eb6f34a2268d3b32720b4d89954f3a69", "rfhal_protimer.o", "configure-timer-interval.c",
             ("interval", "parameter"), (0x1a, 0x3a),
             partial(sweep, wake_case, (0, 0x123456789abcdef0, 0xffffffffffffffff), (1, 2, 14, 15, 0xff), (0x80, 0x81, 0x180, 0x181), (0, 0xffffffff)),
             calls=(Call(INTERVAL_TO_CYCLES, ("interval",), result_words=2), Call(EXPONENT, ("low", "high")),
                    Call(CLOCK_ENABLE, ("parameter",)))),
)
TO_TICKS = "sli_rail_91df45e96a2874f76867d6f26ae534a0"
HAS_CONTEXT = "sli_rail_436bf61abb715dbe168d75ac0bccdfdf"
RESTORE_CONTEXT = "sli_rail_2c0c7ba0065447faa0ab7205349f5d73"


def writes(*addresses):
    return tuple(Register(address, readable=False, writable=True) for address in addresses)


def wake_config_case(delay, enabled, lead, clock, rate, ticks, fill, *, control=None, fields=None):
    ram = bytearray([fill] * PAGE)
    struct.pack_into("<I", ram, 0x108, lead)
    if fields is None:
        fields = (3, 7, 0x85, 0x10) if delay < 0xfffe else (6, 1, 3, 0x7f)
    channel, flags, source, divisor = fields
    args = (RAM + 0x100, delay, channel, flags, enabled, source, divisor)
    if control is None:
        control = 0x89a54321 if delay >= 0xfffe else 0xffffffff
    registers = (Register(0xb801c008, control, writable=True), Register(0xb800c088, clock),
                 *writes(0xb801c040, 0xb801c044, 0xb801c054))
    return Fixture(bytes(ram), args, fill, registers, ((CLOCK_RATE, rate), (TO_TICKS, ticks)))


def wake_config_cases():
    rows = (
        (120, 0, 5, 0, 0, 0),
        (0x10000, 0, 5, 3, 2000000, 90),
        (120, 1, 20, 0, 1000000, 109),
        (120, 2, 100, 0x40, 0, 119),
        (120, 3, 90, 0x40, 2000000, 120),
        (120, 0xff, 1000, 0x40, 4000000, 0x1ffffffff),
        (0xffff, 1, 89, 0x48, 32768, 0),
        (0xfffe, 2, 91, 0x20, 0, 0xffffffff),
    )
    for row, fill in itertools.product(rows, FILLS):
        yield wake_config_case(*row, fill)
    # Clear the non-field control bits and divide the lead-time constant by
    # one, exposing both extra ORR bits and every changed bit of that literal.
    for fill in FILLS:
        yield wake_config_case(120, 1, 100, 0x40, 1, 0, fill, control=0)
    # Exercise predicate and signedness boundaries that ordinary clock values
    # do not reach, while keeping every argument within its declared ABI type.
    extras = (
        (120, 0, 5, 0, 0, 0, {"control": 0, "fields": (3, 0, 0x85, 0x10)}),
        (120, 0, 5, 0, 0, 0, {"fields": (3, 0, 0x85, 0x80)}),
        (0x10001, 0, 5, 0, 0, 0, {}),
        (0x80010000, 0, 5, 0, 0, 0, {}),
        (120, 1, 0x80000000, 0, 0, 0, {}),
        (120, 1, 100, 0x40, 0xffffffff, 0, {}),
        (0, 1, 100, 0, 0, 0x80000000, {}),
        (0x7fffffff, 1, 100, 0, 0, 0xfffffffe, {}),
    )
    for row, fill in itertools.product(extras, FILLS):
        delay, enabled, lead, clock, rate, ticks, options = row
        yield wake_config_case(delay, enabled, lead, clock, rate, ticks, fill, **options)
    # The linked assertion helper's successful CBNZ path returns with r0 still
    # equal to one. Model that exact callee residue to expose a BPL target that
    # otherwise divides by the pilot's large generic caller-clobber value.
    for fill in FILLS:
        fixture = wake_config_case(120, 1, 100, 0, 0, 0, fill)
        yield fixture._replace(call_results=((ASSERT_HELPER, 1), *fixture.call_results))


def wake_reset_cases():
    rows = (
        (0, 0x3, (0, 0x1000000, 0x2000000), 3, 0),
        (0, 0x3, (0x2000000,), 3, 1),
        (1, 0x3, (0x80000000,), 3, 0),
        (1, 0x3, (0x80000000,), 3, 1),
        (1, 0x03, (0x1000000,), 3, 0),
        (1, 0x08, (0x1000000, 0x2000000), 3, 1),
        (1, 0x8000, (0, 0x02000000), 15, 1),
        (1, 0x4000, (0,), 15, 1),
        (0xffffffff, 0xffffffff, (0, 0x01000000, 0x0f000000), 0, 0),
        (0, 0x12345678, (0xfe010203,), 0xc4, 1),
        # Exercise every bit discarded by the four-bit shift-field mask.
        (1, 1, (0, 0x02000000), 0x10, 0),
        (1, 1, (0, 0x02000000), 0x20, 0),
        (1, 1, (0, 0x02000000), 0x40, 0),
        (1, 1, (0, 0x02000000), 0x80, 0),
        # Keep the retail RAC-state mask at the loop boundary while exposing
        # added, removed, or unmasked state bits in a one-bit mutant.
        (0, 0, (0x01f00000, 0x02000000), 0, 0),
        (0, 0, (0x05000000, 0x02000000), 0, 0),
        (0, 0, (0x09000000, 0x02000000), 0, 0),
        (0, 0, (0x01000001, 0x02000000), 0, 0),
    )
    for row, fill in itertools.product(rows, FILLS):
        threshold, flags, status, shift, context = row
        registers = (Register(0xb801c060, flags, writable=True), Register(0xb801c044, threshold),
                     Register(0xb802000c, reads=status), Register(0xb801c054, shift),
                     *writes(0xb8021008, 0xe000e284, 0xb801e064, 0xb801d070, 0xb801c074, 0xb801c078))
        yield Fixture(bytes([fill]) * PAGE, (), fill, registers, ((HAS_CONTEXT, context),))

TIMER_WAKEUP = (
    Accessor("sli_rail_c56d74b2e97779a8ba6abf73cb41be06", "rfhal_protimer.o", "configure-timer-wakeup.c",
             ("handle", "delay", "channel", "flags", "enabled", "source", "divisor"),
             (0xe, 0x4a, 0x5c, 0x68, 0x6e, 0x74, 0x88, 0x8e), wake_config_cases,
             calls=(Call(ASSERT_HELPER, ("condition", "file", "line")), Call(CLOCK_RATE, ()),
                    Call(TO_TICKS, ("time",), result_words=2)), result_words=0, instruction_budget=128),
    Accessor("sli_rail_d5b550977201abcbb2803777a2b507a5", "rfhal_protimer.o", "reset-timer-wakeup.c", (),
             (0xa, 0x12, 0x22, 0x40, 0x62, 0x78), wake_reset_cases,
             calls=(Call("PTI_AuxdataOutput", ("event",)), Call("RAC_RSM_IRQHandler", ()), Call(HAS_CONTEXT, ()),
                    Call(RESTORE_CONTEXT, ("first", "second", "third"))), result_words=0, instruction_budget=128),
)

TIMER_ACCESSORS = (*TIMER_LEAVES, *TIMER_CONTROL, *TIMER_WAKEUP)
