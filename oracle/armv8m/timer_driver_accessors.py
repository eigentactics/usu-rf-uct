# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Fixture definitions for the timer driver queue and its clock adapters."""

from functools import partial
import itertools
import struct

from .spec import (ENTER_CRITICAL, EXIT_CRITICAL, FILLS, PAGE, RAM,
                   Accessor, Call, Fixture, Global, Register, sweep)
from .timer_accessors import (COMPARE_BITMAP, COUNTER_HIGH, ENTER_ATOMIC, EXIT_ATOMIC, GET_RADIO_TIME, writes)

REGISTERED = "sli_rail_a741044b416d54c41874013f6f8e3672"
DEACTIVATE = "sli_rail_1df40cba4c05737196028c0eb242c896"
SERVICE = "sli_rail_2af208258cadf4bd85c12ebb02c90137"
SERVICE_ATOMIC = "sli_rail_e2212ef4ea18c99688470892edcd760e"
REMOVE = "sli_rail_d1008e2751086b8b90f09902908ed2a4"
QUEUE_CLOCK = "sli_rail_47ca1afb9bdf7beb1cf53c552f662e9e"
HAS_WAKEUP = "sli_rail_abc89e51fb0f0b165674472bafe45d14"
CANCEL_WAKEUP = "sli_rail_aa3a995de07590d4d5e7e5cfad81bfea"
ARM_WAKEUP = "sli_rail_8931cfe3636cb537526bf64506d3cb6d"
COMPARE_EPOCHS = "sli_rail_e557063ab17d1848a26f3a64413bbbf6"
FROM_TICKS = "sli_rail_3d752c35229134eb0acd91db488d7c4c"
TO_TICKS = "sli_rail_91df45e96a2874f76867d6f26ae534a0"
TK_FROM_INTEGER = "sli_rail_b12f64a1631cb80aaba93bc7e62c5401"
TK_FROM_FRACTION = "sli_rail_ba76bc65df776304e41de87b98615d59"
TK_TO_INTEGER = "sli_rail_28b654493fd84ce3d4a1eafa51d2de06"
TK_TO_FRACTION = "sli_rail_cd01ef0a536530215319ced12540ac0b"

HEAD = "sli_rail_d620a81264ef4c96820fe504d41a4ec3"
COUNT = "sli_rail_3cd6e3eb26b79066c57acbc15bb361a0"
BUSY = "sli_rail_35985d5e207085bd0b2732f22402317a"
RESERVICE = "sli_rail_5782d0243456f19238863d289b193327"
QUEUE_GLOBALS = tuple(Global(symbol, RAM + offset, f".bss.{symbol}") for symbol, offset in
                      ((HEAD, 0x300), (COUNT, 0x304), (BUSY, 0x308), (RESERVICE, 0x309)))
FIRST, SECOND, THIRD = (RAM + offset for offset in (0x100, 0x140, 0x180))
CONTEXT = RAM + 0x200
ATOMIC = (Call(ENTER_ATOMIC, ()), Call(EXIT_ATOMIC, ("state",)))
LOOKUP = Call(REGISTERED, ("timer",), preserves=(2,), local=True)
GET_CLOCK = Call(QUEUE_CLOCK, ())
RUN_QUEUE = Call(SERVICE, ("now",), local=True)
CALLBACK = "timer_callback"
TIMER_CALL = Call(CALLBACK, ("timer", "expires", "context"), indirect=True)
CHECK_CLOCK = "sli_rail_85395b01c0ad26d73deed4fa79fbb56f"
HAS_COMPARE = "sli_rail_bfec06c3853446b08f6723691db14788"
CANCEL_COMPARE = "sli_rail_7d21fe302d0d5665ba214fb0ae622db7"
ARM_COMPARE = "sli_rail_ac518f867270b9f0917e2ebaa1bf7e9f"


def queue(fill, nodes, *, busy=0):
    ram = bytearray([fill] * PAGE)
    struct.pack_into("<IIBB", ram, 0x300, nodes[0][0] if nodes else 0, len(nodes), busy, 0)
    callbacks = []
    for index, (address, expires, period, callback, context, priority, active, pending) in enumerate(nodes):
        next_address = nodes[index + 1][0] if index + 1 < len(nodes) else 0
        struct.pack_into("<IIIIIBBB", ram, address - RAM, expires, period, 0, context, next_address,
                         priority, active, pending)
        if callback:
            callbacks.append((address + 8, CALLBACK))
    return ram, tuple(callbacks)


def list_case(length, target, fill, *, order=(FIRST, SECOND)):
    ram, _ = queue(fill, tuple((node, 0, 0, False, 0, 0, 0, 0) for node in order[:length]))
    return Fixture(bytes(ram), (target,), fill)


def remove_cases():
    yield from sweep(list_case, (0, 1, 2), (FIRST, SECOND, THIRD, 0))
    for fill in FILLS:
        yield list_case(2, FIRST, fill, order=(SECOND, FIRST))


def register_case(row, fill):
    length, target, status = row
    ram, _ = queue(fill, tuple((node, 0, 0, False, 0, 0, 0, 0) for node in (FIRST, SECOND)[:length]))
    return Fixture(bytes(ram), (target,), fill, call_results=((REGISTERED, status), (ENTER_ATOMIC, 0x89234567)))


def deactivate_case(active, first, now, fill, *, address=FIRST):
    timer = (address, 0, 0, False, 0, 0, active, 0)
    other = (SECOND if address == FIRST else FIRST, 0, 0, False, 0, 0, 0, 0)
    ram, _ = queue(fill, (timer,) if first else (other, timer))
    return Fixture(bytes(ram), (address,), fill, call_results=((REGISTERED, 1), (ENTER_ATOMIC, 0x89234567),
                                                            (QUEUE_CLOCK, now)))


def deactivate_cases():
    yield from sweep(deactivate_case, (0, 1, 0xff), (False, True), (100, 0x9a123456))
    for fill in FILLS:
        yield deactivate_case(1, False, 100, fill, address=SECOND)


def schedule_cases():
    rows = (
        # Clock, expiry, mode, period, callback, active.
        (100, 0, 1, 0, False, 0),
        (100, 0, 1, 0, True, 0),
        (100, 0, 1, 1, True, 1),
        (100, 100, 0, 0, True, 1),
        (100, 0xbffffffc, 1, 0, False, 0),
        (100, 0xbffffffd, 1, 0, True, 1),
        (0xfffffff0, 0x10, 1, 17, True, 1),
        (0xfffffff0, 0, 1, 1, False, 0),
        (0xfffffff0, 0, 0, 0, False, 0),
        (100, 102, 0, 17, True, 0),
        (100, 99, 0, 0, False, 0),
    )
    for (now, expires, mode, period, callback, active), fill in itertools.product(rows, FILLS):
        ram, _ = queue(fill, ((FIRST, 71, 23, False, CONTEXT, 101, active, active),))
        yield Fixture(bytes(ram), (FIRST, expires, mode, period, CALLBACK if callback else 0, 0xd6, CONTEXT), fill,
                      call_results=((REGISTERED, 1), (ENTER_ATOMIC, 0x89234567),
                                    (QUEUE_CLOCK, now), (DEACTIVATE, 0)))


def service_cases():
    inactive = (FIRST, 100, 0, False, CONTEXT, 0, 0, 0)
    future = (FIRST, 111, 0, False, CONTEXT, 0, 1, 0)
    soon = (SECOND, 106, 0, False, CONTEXT, 0, 1, 0)
    later = (SECOND, 124, 0, False, CONTEXT, 0, 1, 0)
    due = (FIRST, 100, 0, True, CONTEXT, 12, 1, 0)
    repeating = (SECOND, 99, 8, True, CONTEXT, 12, 1, 0)
    higher_priority = (FIRST, 100, 0, True, CONTEXT, 10, 1, 0)
    pending = (FIRST, 100, 0, True, RAM + 0x309, 12, 0, 1)
    catch_up = (FIRST, 98, 2, False, CONTEXT, 0, 1, 0)
    late = (FIRST, 94, 2, False, CONTEXT, 0, 1, 0)
    last_future = (FIRST, 100 + 0xbffffffc, 0, False, CONTEXT, 0, 1, 0)
    first_past = (SECOND, 100 + 0xbffffffd, 9, True, CONTEXT, 0xff, 1, 0)
    next_priority = (THIRD, 99, 8, True, CONTEXT, 0, 1, 0)
    rows = (
        # Queue, active dispatcher, hardware wakeup, remove status, arm status.
        ((), 1, 0, 0, 0),
        ((), 0, 0, 0, 0),
        ((inactive,), 0, 1, 0, 0),
        ((future, soon), 0, 0, 1, 0),
        ((future, later), 0, 0, 0, (1, 0)),
        ((due, repeating), 0, 1, 0, 0),
        ((higher_priority, repeating), 0, 1, 0, 0),
        ((repeating, due), 0, 0, 0, 0),
        ((pending,), 0, 0, 0, 0),
        ((catch_up,), 0, 0, 0, 0),
        ((late,), 0, 0, 0, 0),
        ((last_future, first_past, next_priority), 0, 0, 0, 0),
    )
    for (nodes, busy, wakeup, removed, armed), fill in itertools.product(rows, FILLS):
        ram, callbacks = queue(fill, nodes, busy=busy)
        # An empty list makes the retail body read the mapped exception vector table.
        vectors = (Register(0, 0x20004000), Register(21, 0x80, width=1))
        writes = ()
        if removed:
            # Removing the second entry sets the preceding link to NULL and decrements the count.
            writes = ((REMOVE, ((FIRST + 16, bytes(4)), (RAM + 0x304, b"\x01\x00\x00\x00"))),)
        yield Fixture(bytes(ram), (100,), fill, vectors,
                      ((ENTER_ATOMIC, 0x89234567), (HAS_WAKEUP, wakeup), (REMOVE, removed),
                       (ARM_WAKEUP, armed), (QUEUE_CLOCK, 101)), callbacks, ((CALLBACK, b"\x01"),), call_writes=writes)


def adapter_case(callee, arguments, status, fill):
    return Fixture(bytes([fill]) * PAGE, arguments, fill, call_results=((callee, status),))


def adapter_cases(callee, arguments=()):
    return sweep(adapter_case, (callee,), (arguments,), (0, 1, 0x81fedcba))


def atomic_case(now, fill):
    return Fixture(bytes([fill]) * PAGE, (), fill,
                   call_results=((ENTER_ATOMIC, 0x89234567), (QUEUE_CLOCK, now)))


def from_ticks_case(ticks, coefficients, fill):
    ram = bytearray([fill] * PAGE)
    struct.pack_into("<II", ram, 0x300, *coefficients)
    return Fixture(bytes(ram), (ticks & 0xffffffff, ticks >> 32), fill)


def to_ticks_case(time, coefficients, limit, fill):
    ram = bytearray([fill] * PAGE)
    struct.pack_into("<II", ram, 0x300, *coefficients)
    return Fixture(bytes(ram), (time,), fill, (Register(0xb801c038, limit),))


def to_ticks_cases():
    times = (0, 1, 0x3fffffff, 0x40000000, 0x40000001, 0x80000001, 0xc0000001, 0xffffffff)
    coefficients = ((0, 0), (0x8abc2345, 1), (0, 4), (0xffffffff, 0xffffffff))
    yield from sweep(to_ticks_case, times, coefficients, (0, 0x3fffffff, 0xffffffff))
    yield from sweep(to_ticks_case, (1,), ((0x7fffffff, 0), (0x80000000, 0)), (0xffffffff,))


def clock_case(mode, rate, fill):
    ram = bytearray([fill] * PAGE)
    struct.pack_into("<I", ram, 0x300, FIRST)
    struct.pack_into("<I", ram, 0x100 + 228, 0 if mode is None else RAM + 0x400)
    if mode is not None:
        struct.pack_into("<I", ram, 0x400, mode)
        struct.pack_into("<I", ram, 0x440, rate)
    return Fixture(bytes(ram), (), fill, call_results=((CHECK_CLOCK, rate ^ 0xffffffff),))


def offset_case(offset, fill):
    writes = tuple(Register(a, readable=False, writable=True) for a in (0xb800e020, 0xb800d020))
    return Fixture(bytes([fill]) * PAGE, (offset & 0xffffffff,), fill, writes)


def program_compare_cases():
    rows = (
        # mode, actions, channel, deadline, now, initial count, overflow, high, ticks, later count, pending
        (2, 0, 0, 0, 0, 0, False, 0, 0, 0, 0),
        (0, 0, 1, 50, 60, 30, False, 0, 0, 40, 0),
        (1, 0, 3, 39, 60, 34, True, 3, 100, 45, 0),
        (1, 15, 0, 2, 38, 35, False, 0, 41, 42, 0),
        (1, 0, 0, 2, 38, 35, False, 0, 41, 42, 0),
        (1, 4, 0, 2, 38, 35, False, 0, 0x100000029, 42, 0),
        (0, 0, 1, 41, 38, 35, False, 0, 41, 42, 0),
        (0, 15, 3, 41, 38, 35, False, 0, 0x100000029, 42, 0),
        (0, 0, 3, 41, 38, 35, False, 0, 0x100000029, 42, 0),
        (0, 0, 3, 41, 38, 100, False, 0, 0x100000029, 110, 0x800),
        (0, 0, 3, 41, 38, 100, False, 0, 0x100000029, 110, 0),
        (1, 0, 7, 0x80000000, 38, 35, False, 0, 41, 42, 0x8000),
        (0, 0, 2, 100, 0x40000063, 35, False, 0, 41, 42, 0),
        (0, 0, 4, 100, 0x40000064, 35, False, 0, 41, 41, 0),
        *((1, action, 5, 2, 38, 35, False, 0, 41, 42, 0) for action in (1, 2, 4, 8)),
        *((0, action, 6, 41, 38, 35, False, 0, 0x100000029, 42, 0) for action in (1, 2, 4, 8)),
    )
    for row, fill in itertools.product(rows, FILLS):
        mode, actions, channel, deadline, now, start, overflow, high, ticks, later, pending = row
        ram = bytearray([fill] * PAGE)
        struct.pack_into("<I", ram, 0x100, deadline)
        ram[0x300 + 20] = high
        ram[0x400] = 0x42
        counts = (0xfffffff8, start, later) if overflow else (start, later)
        registers = (Register(0xb801c020, reads=counts), Register(0xb801c064, reads=(4 if overflow else 0, pending)),
                     Register(0xb801c038, 0x12345678),
                     *writes(0xb801e074, 0xb801c078, 0xb801c058, 0xb801c10c + channel * 16,
                             0xb801c100 + channel * 16, 0xb801e100 + channel * 16, 0xb801d064,
                             0xb801e064, 0xb801d074, 0xb8020010, 0xb801c00c))
        yield Fixture(bytes(ram), (channel, RAM + 0x100, mode, actions), fill, registers,
                      ((ENTER_CRITICAL, (1, 3)), (ENTER_ATOMIC, 2), (FROM_TICKS, now), (TO_TICKS, ticks)))


TIMER_DRIVER_ACCESSORS = (
    Accessor("sli_rail_03a02e949ccb07bdf2c116a95bc1063d", "tmrdrv.o", "register-timer-descriptor.c",
             ("timer",), (0x4, 0x1a, 0x2a),
             partial(sweep, register_case, ((0, 0, 0), (1, FIRST, 1), (0, THIRD, 0), (2, THIRD, 0))),
             calls=(*ATOMIC, LOOKUP, Call("memset", ("buffer", "value", "length"), ram_output=(0, 24))),
             globals=QUEUE_GLOBALS[:2]),
    Accessor(DEACTIVATE, "tmrdrv.o", "deactivate-timer-queue-entry.c", ("timer",), (0x16, 0x2c),
             deactivate_cases,
             calls=(*ATOMIC, LOOKUP, GET_CLOCK, RUN_QUEUE), globals=QUEUE_GLOBALS[:1]),
    Accessor(SERVICE, "tmrdrv.o", "service-timer-queue.c", ("now",),
             (0x1e, 0x3c, 0x46, 0x56, 0x62, 0x68, 0x6e, 0x7a, 0x80, 0x8e, 0x94, 0x9e, 0xa2,
              0xc0, 0xc6, 0xcc, 0xd0, 0xda, 0xdc, 0xe4, 0xfa, 0x108, 0x128), service_cases,
             calls=(*ATOMIC, Call(HAS_WAKEUP, ()), Call(CANCEL_WAKEUP, ()), Call(REMOVE, ("timer",), local=True),
                    Call(ARM_WAKEUP, ("expires",)), GET_CLOCK,
                    Call(CALLBACK, TIMER_CALL.arguments, indirect=True, ram_output=(2, 1))),
             globals=QUEUE_GLOBALS, local=True, result_words=0, instruction_budget=384),
    Accessor("sli_rail_c9f5f82992a5491cdc5f474e9fb4397f", "tmrdrv.o", "timer-is-registered.c", ("timer",), (),
             partial(adapter_cases, REGISTERED, (FIRST,)), calls=(LOOKUP,)),
    Accessor(REGISTERED, "tmrdrv.o", "timer-queue-contains.c", ("timer",), (0x4, 0xc),
             partial(sweep, list_case, (0, 1, 2), (FIRST, SECOND, THIRD, 0)),
             globals=QUEUE_GLOBALS[:1], local=True),
    Accessor("sli_rail_e2c55c14e1f5adab2d585f317054a417", "tmrdrv.o", "schedule-timer-descriptor.c",
             ("timer", "expires", "mode", "period", "callback", "priority", "context"),
             (0x2c, 0x3c, 0x3e, 0x44, 0x4a, 0x66, 0x88), schedule_cases,
             calls=(*ATOMIC, LOOKUP, GET_CLOCK, Call(DEACTIVATE, ("timer",)), RUN_QUEUE, TIMER_CALL),
             instruction_budget=96),
    Accessor(QUEUE_CLOCK, "tmrdrv_config.o", "timer-queue-clock.c", (), (),
             partial(adapter_cases, GET_RADIO_TIME), calls=(Call(GET_RADIO_TIME, ()),)),
    Accessor(REMOVE, "tmrdrv.o", "timer-queue-remove.c", ("timer",), (0x4, 0xc), remove_cases,
             globals=QUEUE_GLOBALS[:2], local=True),
    Accessor(SERVICE_ATOMIC, "tmrdrv.o", "timer-queue-service-atomic.c", (), (),
             partial(sweep, atomic_case, (0, 1, 0x80fedcba, 0xffffffff)),
             calls=(*ATOMIC, GET_CLOCK, RUN_QUEUE), result_words=0),
    Accessor(FROM_TICKS, "rfhal_protimer_shared.o", "protocol-ticks-to-time.c", ("low", "high"), (),
             partial(sweep, from_ticks_case, (0, 1, 0x80000000, 0x1deadbeef, 0x3ffffffff),
                     ((0, 0), (1, 0x80000000), (0x1234, 0xdeadcafe), (0, 0x7fffffff), (0, 0x80000000), (0xffffffff, 0xffffffff))),
             globals=(Global(TK_FROM_INTEGER, RAM + 0x300), Global(TK_FROM_FRACTION, RAM + 0x304)), private_frame=True),
    Accessor(HAS_WAKEUP, "tmrdrv_config.o", "timer-queue-has-wakeup.c", (), (),
             partial(adapter_cases, HAS_COMPARE), calls=(Call(HAS_COMPARE, ()),)),
    Accessor(ARM_WAKEUP, "tmrdrv_config.o", "timer-queue-arm-wakeup.c", ("expires",), (),
             partial(adapter_cases, ARM_COMPARE, (0x12345678,)),
             calls=(Call(ARM_COMPARE, ("expires", "mode", "callback", "context")),),
             globals=(Global(SERVICE_ATOMIC, 0x40001),)),
    Accessor(CANCEL_WAKEUP, "tmrdrv_config.o", "timer-queue-cancel-wakeup.c", (), (),
             partial(adapter_cases, CANCEL_COMPARE), calls=(Call(CANCEL_COMPARE, ()),)),
    Accessor(TO_TICKS, "rfhal_protimer_shared.o", "time-to-protocol-ticks.c", ("time",), (0x26,),
             to_ticks_cases,
             globals=(Global(TK_TO_FRACTION, RAM + 0x300), Global(TK_TO_INTEGER, RAM + 0x304)),
             result_words=2, private_frame=True),
    Accessor("sli_rail_5f12b34062831b04c973e29e5af1c3e1", "rfhal_radio.o", "radio-clock-rate.c", (),
             (0x8, 0xe), partial(sweep, clock_case, (None, 0, 10, 11, 120, 0x80000000), (0, 0x81feca89)),
             calls=(Call(CHECK_CLOCK, ()),), globals=(Global("RAIL_ActiveHandle", RAM + 0x300),)),
    Accessor("sli_rail_d0624f6fcee08e0118682e206e15dbd7", "rfhal_radio.o", "set-radio-clock-offset.c", ("offset",),
             (0x4, 0x8), partial(sweep, offset_case, (-128, -127, -100, -51, -50, -49, -1, 0, 14, 70, 74, 76, 77, 78, 126, 127))),
    Accessor("sli_rail_30b95b9e98ec0997b2a8f05421916f4a", "rfhal_protimer.o", "program-radio-compare.c",
             ("channel", "target", "mode", "actions"),
             (0x12, 0x2c, 0x4c, 0x56, 0x60, 0x6c, 0x74, 0x7e, 0x8a, 0x8e, 0x9a, 0xa4,
              0xae, 0xe6, 0xf0, 0xf8, 0xfa, 0x102, 0x116, 0x128, 0x132), program_compare_cases,
             calls=(Call(ENTER_CRITICAL, ()), Call(ENTER_ATOMIC, ()), Call(EXIT_ATOMIC, ("state",), preserves_flags=True),
                    Call(FROM_TICKS, ("low", "high")), Call(TO_TICKS, ("time",), result_words=2),
                    Call(EXIT_CRITICAL, ("state",)), Call("PTI_AuxdataOutput", ("event",))),
             globals=(Global(COUNTER_HIGH, RAM + 0x300), Global(COMPARE_BITMAP, RAM + 0x400, f".bss.{COMPARE_BITMAP}"),
                      Global(COMPARE_EPOCHS, RAM + 0x500)), instruction_budget=256, resume_after_it_store=True),
)
