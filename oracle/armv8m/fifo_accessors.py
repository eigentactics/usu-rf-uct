# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Fixtures for the workload-reached packet and FIFO paths."""

from functools import partial
import itertools
import struct

from .spec import (ASSERT_HELPER, ENTER_CRITICAL, EXIT_CRITICAL, FILLS, PAGE, RAM,
                   Accessor, Call, Fixture, Global, Register, sweep)

ACTIVE = Global("RAIL_ActiveHandle", RAM + 0x300)
LATCH_NAME = "sli_rail_101f4b3f7ec22758e9c3af4867b037bf"
LATCH = Global(LATCH_NAME, RAM + 0x304, f".bss.{LATCH_NAME}")
RX_READY = "sli_rail_f66fab2bd9ca95e764ec1163bf5d8b5d"
RX_PREPARE = "sli_rail_f6dbb0a8d6338735e61b94958eb4964b"
RX_START = "sli_rail_dadf1c52f26190429dcacf7151424c68"
COPY = Call("memcpy", ("destination", "source", "length"), preserves=(0,))
CRITICAL = (Call(ENTER_CRITICAL, ()), Call(EXIT_CRITICAL, ("state",)))
RING_READ = "sli_rail_33d661e401ffa5b40584048fe4dff1c2"
RX_SERVICE = "sli_rail_893fd72dfcf6ebbe2598a01d375fa2c0"
RELEASE = "sli_rail_f921a6fdde390c986016ab0c8bf49fae"
RX_TRIGGER = "sli_rail_1161b5fbd248b16b9006cacb961f2bf2"

BUFC = 0x54004000
BUFC_SET = 0x54005000
BUFC_CLEAR = 0x54006000
RAC = 0xb8020000
RAC_CLEAR = 0xb8022000
FRC = 0xb8004000
NVIC_SET = 0xe000e284
HANDLE = RAM + 0x100
INFO = RAM + 0x380
QUEUE = RAM + 0x500
BUFFER = RAM + 0x800
DESTINATION = RAM + 0xa00


def write(address):
    return Register(address, readable=False, writable=True)


def adapter_case(arguments, callee, status, fill):
    values = dict(handle=HANDLE, data=RAM+0xc00, length=127, reset=1, packet=3, information=INFO, details=INFO,
                  mask=0x80008001, options=0x100010)
    return Fixture(bytes([fill]) * PAGE, tuple(values[name] for name in arguments), fill,
                   call_results=((callee, status),))


def copy_case(second_length, fill):
    ram = bytearray([fill] * PAGE)
    struct.pack_into("<HH", ram, INFO - RAM + 2, 90 + (second_length or 0), 90)
    struct.pack_into("<II", ram, INFO - RAM + 8, BUFFER, RAM + 0x200 if second_length is not None else 0)
    return Fixture(bytes(ram), (HANDLE, DESTINATION, INFO), fill)


def ready_case(tx, rx, fill):
    ram = bytearray([fill] * PAGE)
    struct.pack_into("<HH", ram, HANDLE - RAM + 16, tx, rx)
    return Fixture(bytes(ram), (HANDLE,), fill)


def start_case(ready, prepare, status, fill):
    return Fixture(bytes([fill]) * PAGE, (HANDLE, 25), fill,
                   call_results=((RX_READY, ready), (RX_PREPARE, prepare), (RX_START, status)))


def ring_read_case(destination, offset, count, consume, fill, *, exponent=0, base=BUFFER):
    registers = (Register(BUFC, 0x80000000 | exponent), Register(BUFC + 4, base - RAM), write(BUFC + 12))
    return Fixture(bytes([fill]) * PAGE, (BUFC, destination, count, offset, consume), fill, registers)


def ring_write_case(offset, count, fill, *, exponent=0, base=BUFFER, start_byte=0):
    ram = bytearray([fill] * PAGE)
    ram[0xa00:0xa00 + count] = bytes((start_byte + index) & 0xff for index in range(count))
    registers = (Register(BUFC, 0x80000000 | exponent), Register(BUFC + 4, base - RAM),
                 Register(BUFC + 8, offset, writable=True), write(BUFC + 24))
    return Fixture(bytes(ram), (BUFC, DESTINATION, count), fill, registers)


def ring_read_cases():
    yield from sweep(ring_read_case, (0, DESTINATION), (0, 62, 0x7d), (0, 1, 7, 64), (0, 1))
    for exponent in (1, 2, 3, 4, 5):
        capacity = 64 << exponent
        for (destination, offset, count), fill in itertools.product(
            ((DESTINATION, capacity - 1, 4), (0, 2 * capacity - 2, 3)), FILLS
        ):
            yield ring_read_case(destination, offset, count, 1, fill, exponent=exponent, base=RAM + 0x100)


def ring_write_cases():
    yield from sweep(ring_write_case, (3, 0x7c, 0x7f), (0, 1, 2, 3, 4, 5, 10, 32))
    for exponent in (1, 2, 3, 4, 5):
        capacity = 64 << exponent
        for (offset, count, first), fill in itertools.product(
            ((capacity - 2, 7, 0xa0), (capacity + 1, 15, 0x81)), FILLS
        ):
            yield ring_write_case(offset, count, fill, exponent=exponent, base=RAM + 0x100, start_byte=first)
    for count, fill in itertools.product((1, 2, 3, 4), FILLS):
        yield ring_write_case(3, count, fill, start_byte=0xe1)
    # Only the low three configuration bits encode the FIFO size.  Exercise
    # the other fields independently so widened masks and wrong destinations
    # cannot accidentally agree with the retail exponent calculation.
    for config in (8, 16, 32, 64, 128, 0x70000):
        for fill in FILLS:
            yield ring_write_case(61, 10, fill, exponent=config, start_byte=0x51)


def service_case(flags, position, fill):
    registers = (Register(BUFC + 224, flags), Register(BUFC + 64, position),
                 write(BUFC_CLEAR + 224), write(BUFC_SET + 236), write(BUFC + 128))
    return Fixture(bytes([fill]) * PAGE, (), fill, registers)


def queue_state(fill, position, queued, latch, *, rx_size=128):
    ram = bytearray([fill] * PAGE)
    struct.pack_into("<II", ram, 0x300, HANDLE, latch)
    struct.pack_into("<H", ram, 0x100 + 18, 256)
    struct.pack_into("<II", ram, 0x100 + 24, QUEUE, BUFFER)
    struct.pack_into("<HHH", ram, 0x100 + 58, rx_size, position, queued)
    struct.pack_into("<I", ram, 0x100 + 148, 0xcafebabe)
    for index in range(16):
        struct.pack_into("<HBB", ram, 0x500 + index * 8, 20 + index, 1, 0xa4)
    return ram


def latch_case(position, queued, status, fill, *, rx_size=128):
    ram = queue_state(fill, position, queued, 0, rx_size=rx_size)
    slot = ((position + queued - 7) & (rx_size - 1)) & ~7
    ram[0x500 + slot + 2] = status
    registers = (write(BUFC + 140), write(BUFC_CLEAR + 224), write(NVIC_SET),
                 Register(RAC + 12, reads=(0x80000, 0x80000, 0)))
    return Fixture(bytes(ram), (), fill, registers)


def latch_cases():
    yield from sweep(latch_case, (8, 120), (8, 16), (*range(8), 0xfc))
    # Include the reset residue and the signed boundary and wrap of the stored halfword count.
    rows = ((256, 120, 15, 1), (512, 120, 255, 4), (512, 0, 0x7fff, 7), (512, 0, 0xffff, 4))
    for (rx_size, position, queued, status), fill in itertools.product(rows, FILLS):
        yield latch_case(position, queued, status, fill, rx_size=rx_size)


def clear_case(latched, fill):
    ram = queue_state(fill, 0, 0, latched)
    return Fixture(bytes(ram), (), fill)


def incoming_case(position, end, filter_mask, fill, *, fifo_size=256):
    ram = queue_state(fill, 0, 0, 0)
    struct.pack_into("<H", ram, HANDLE - RAM + 18, fifo_size)
    registers = (Register(BUFC + 72, position), Register(BUFC + 64, end), Register(RAC + 120, filter_mask))
    return Fixture(bytes(ram), (INFO,), fill, registers)


def incoming_cases():
    yield from sweep(incoming_case, (0, 128, 0x1ff), (0, 220, 0x1ff, 0x200), (0, 0xabcd1234))
    for fill in FILLS:
        yield incoming_case(500, 530, 0xa0, fill, fifo_size=512)


def packet_info_cases():
    rows = (
        # Queue offset and byte count, requested handle, latest, output, status, filter, first header,
        # completed slots, FIFO read cursor and write cursor, and RAC state.
        (0, 8, 2, 0, INFO, 1, 0x12, 20, 8, 0, 0, 0),
        (0, 32, 1, 0, INFO, 1, 0x80, 20, 32, 0, 0, 0),
        (0, 32, 1, 0, INFO, 7, 0xa8, 20, 32, 0, 0, 0),
        (0, 32, 1, 0, INFO, 6, 0x15, 14, 32, 252, 0, 0),
        (0, 32, 1, 0, INFO, 3, 0xf0, 0x4011, 32, 0, 0, 0),
        (8, 8, 3, 0, INFO, 1, 0x77, 36, 8, 0, 0, 0),
        (0, 32, 3, QUEUE+1, 0, 1, 0x41, 20, 32, 0, 0, 0),
        (8, 0, 3, 0, INFO, 1, 0x82, 20, 32, 0, 0, 0),
        (0, 32, QUEUE+8, 0, INFO, 1, 0xc5, 20, 32, 0, 0, 0),
        (120, 32, QUEUE, 0, INFO, 2, 0xfe, 56, 32, 0, 0, 0),
        (0, 32, 1, 0, INFO, 1, 0x94, 20, 0, 240, 287, 0x0),
        (0, 32, 1, 0, INFO, 1, 0x24, 20, 0, 28, 28, 0x03000000),
        (0, 32, 1, 0, INFO, 1, 0x24, 20, 0, 28, 28, 0x02000000),
        (0, 32, 1, 0, INFO, 1, 0xa5, 0x7e, 32, 0, 0, 0),
        (0, 32, 1, QUEUE + 1, INFO, 5, 0xaa, 0x1a, 32, 0, 0, 0),
        (120, 32, QUEUE + 8, 0, INFO, 4, 0x2d, 0x63, 24, 0, 0, 0),
        (0, 16, 1, 0, INFO, 3, 0x43, 0x7001, 0, 126, 129, 0x01000000),
    )
    sized_rows = [(row, 128) for row in rows]
    sized_rows.append(((0, 9, 3, 0, INFO, 1, 0x12, 20, 8, 0, 0, 0), 64))
    for (row, rx_size), fill in itertools.product(sized_rows, FILLS):
        position, queued, packet, latch, output, status, filter_mask, header, completed, cursor, end, state = row
        ram = queue_state(fill, position, queued, latch, rx_size=rx_size)
        for index in range(16):
            struct.pack_into("<HBB", ram, 0x500 + index * 8, header + index, status, filter_mask)
        registers = (Register(BUFC + 68, cursor), Register(BUFC + 136, completed), Register(BUFC + 64, end),
                     Register(RAC + 12, state), Register(RAC + 120, filter_mask << 8),
                     Register(FRC + 84, 0 if filter_mask == 0xa8 else 0x12345678))
        yield Fixture(bytes(ram), (HANDLE, packet, output), fill, registers, ((ENTER_CRITICAL, 0x38543210),))


def release_cases():
    rows = (
        (0, 0, 0, 0, 0, 0),
        (0, 16, 3, 0, 0, 0),
        (0, 16, 3, QUEUE + 9, 0, 0),
        (0, 8, 1, 0, 0, 0),
        (0, 16, 2, 0, 0, 0),
        (120, 16, QUEUE+120, 0, 0, 0),
        (120, 32, QUEUE, 0, 0, 0),
        (0, 32, 1, QUEUE+1, 0, 4),
        (0, 32, QUEUE+8, 0, 1, 3),
        (0, 40, 1, QUEUE+1, 1, 5),
        (112, 32, QUEUE + 120, 0, 0, 3),
        (120, 40, QUEUE + 8, QUEUE + 121, 0, 7),
        (8, 48, 2, 0, 1, 2),
    )
    for (position, queued, packet, latch, skip_first, status), fill in itertools.product(rows, FILLS):
        ram = queue_state(fill, position, queued, latch)
        if skip_first:
            struct.pack_into("<H", ram, 0x508, 0x4003)
        ram[0x502] = status
        registers = (write(BUFC + 68), write(BUFC + 116), write(BUFC + 140), write(BUFC_CLEAR + 224),
                     write(NVIC_SET), Register(RAC + 112, 0xdeadbeef), write(RAC_CLEAR + 112))
        yield Fixture(bytes(ram), (HANDLE, packet), fill, registers, ((ENTER_CRITICAL, 0xa1b2c3d4),))


FIFO_ACCESSORS = (
    Accessor("sl_rail_config_rx_options", "rail_rx.o", "configure-rx-options.c",
             ('handle', 'mask', 'options'), (),
             partial(sweep, adapter_case, (('handle', 'mask', 'options'),), ("sli_rail_c1ee6010aaf86bbd071153c63f21d1bb",), (0, 14, 255)),
             aliases=('RAIL_ConfigRxOptions',), calls=(Call("sli_rail_c1ee6010aaf86bbd071153c63f21d1bb", ('handle', 'mask', 'options')),)),
    Accessor("sl_rail_write_tx_fifo", "rail_data.o", "write-tx-fifo.c",
             ('handle', 'data', 'length', 'reset'), (),
             partial(sweep, adapter_case, (('handle', 'data', 'length', 'reset'),), ("sli_rail_df21cd846fe2c2c767ed33585799c7e8",), (0, 14, 255)),
             aliases=('RAIL_WriteTxFifo',), calls=(Call("sli_rail_df21cd846fe2c2c767ed33585799c7e8", ('handle', 'data', 'length', 'reset')),)),
    Accessor("sl_rail_get_rx_packet_info", "rail_data.o", "get-rx-packet-info.c",
             ('handle', 'packet', 'information'), (),
             partial(sweep, adapter_case, (('handle', 'packet', 'information'),), ("sli_rail_052f8b2565813079f19c931bac48db51",), (0, 14, 255)),
             aliases=('RAIL_GetRxPacketInfo',), calls=(Call("sli_rail_052f8b2565813079f19c931bac48db51", ('handle', 'packet', 'information')),)),
    Accessor("sl_rail_get_rx_incoming_packet_info", "rail_data.o", "get-incoming-rx-packet-info.c",
             ('handle', 'information'), (),
             partial(sweep, adapter_case, (('handle', 'information'),), ("sli_rail_1f9411ee6496fcdb8c7503df81a89421",), (0, 14, 255)),
             aliases=('RAIL_GetRxIncomingPacketInfo',), calls=(Call("sli_rail_1f9411ee6496fcdb8c7503df81a89421", ('information',)),)),
    Accessor("sl_rail_get_rx_packet_details", "rail_data.o", "get-rx-packet-details.c",
             ('handle', 'packet', 'details'), (),
             partial(sweep, adapter_case, (('handle', 'packet', 'details'),), ("sli_rail_e331ba91c2ae1705d8ddbb0caff1d0a5",), (0, 14, 255)),
             aliases=('RAIL_GetRxPacketDetailsAlt',), calls=(Call("sli_rail_e331ba91c2ae1705d8ddbb0caff1d0a5", ('handle', 'packet', 'details')),)),
    Accessor("sl_rail_get_rx_time_sync_word_end", "rail_data.o", "get-rx-sync-end-time.c",
             ('handle', 'details'), (),
             partial(sweep, adapter_case, (('handle', 'details'),), ("sli_rail_7c201d3a9ca88f5ac3f4c5533bfc9411",), (0, 14, 255)),
             calls=(Call("sli_rail_7c201d3a9ca88f5ac3f4c5533bfc9411", ('handle', 'details')),)),
    Accessor("sl_rail_copy_rx_packet", "rail_data.o", "copy-rx-packet.c", ("handle", "destination", "packet"),
             (0x14,), partial(sweep, copy_case, (None, 0, 80, 0x301, 0x8201)), calls=(COPY,)),
    Accessor(RX_READY, "rail_data.o", "rx-fifo-ready.c", ("handle",), (0x4, 0xa),
             partial(sweep, ready_case, (0, 1, 0x8000), (0, 1, 0xffff))),
    Accessor("sli_rail_7a1b83c18f57d5dc8774009ae81ab08e", "rail_rx.o", "start-rx-fifo.c", ("handle", "channel"),
             (0xa, 0x14), partial(sweep, start_case, (0, 1), (0, 14), (0, 33)),
             calls=(Call(RX_READY, ("handle",)), Call(RX_PREPARE, ("handle", "channel")),
                    Call(RX_START, ("handle", "channel")))),
    Accessor(RING_READ, "rfhal_bufc.o", "read-rx-ring.c", ("fifo", "destination", "length", "offset", "consume"),
             (0x22, 0x38, 0x50), ring_read_cases, calls=(COPY,), local=True, result_words=0, instruction_budget=120),
    Accessor("sli_rail_cf127192a488f2899b98e74293e0d50f", "rfhal_bufc.o", "peek-rx-ring.c",
             ("fifo", "destination", "length", "offset"), (),
             partial(sweep, ring_read_case, (0, DESTINATION), (0, 0x7d), (0, 1, 0x1234), (0,)),
             calls=(Call(RING_READ, ("fifo", "destination", "length", "offset", "consume"), local=True),)),
    Accessor("sli_rail_d098fb7ee08dc8d454a1df118de69bc4", "rfhal_bufc.o", "write-tx-ring.c",
             ("fifo", "source", "length"), (0xc, 0x48, 0x86),
             ring_write_cases,
             jump_sites=((0x88, 4),), result_words=0, calls=(COPY,), instruction_budget=128),
    Accessor(RX_SERVICE, "rfhal_bufc.o", "service-rx-buffer-state.c", (), (0x8,),
             partial(sweep, service_case, (0x0000ffff, 0x00010000, 0x80010000), (0, 0xaf01f3e8)),
             local=True, result_words=0),
    Accessor("sli_rail_0906929bba6a17fd8a9605e65064a9f4", "rfhal_bufc.o", "latch-rx-fifo-packet.c", (), (0x44, 0x4c),
             latch_cases, globals=(ACTIVE, LATCH), private_frame=True),
    Accessor("sli_rail_31258cb71f8a6b9069347d576bc679f0", "rfhal_bufc.o", "clear-rx-packet-latch.c", (), (0x6, 0xa),
             partial(sweep, clear_case, (0, QUEUE, QUEUE+1)), globals=(ACTIVE, LATCH),
             calls=(Call(RELEASE, ("handle", "packet")),), result_words=0),
    Accessor("sli_rail_1f9411ee6496fcdb8c7503df81a89421", "rfhal_bufc.o", "read-incoming-rx-packet-info.c", ("info",),
             (0x1e, 0x3c), incoming_cases,
             globals=(ACTIVE,), private_frame=True, instruction_budget=100),
    Accessor(RELEASE, "rfhal_bufc.o", "release-rx-packet.c", ("handle", "packet"),
             (0x8, 0x2c, 0x32, 0x4c, 0x62, 0x76, 0x7c, 0x86, 0xc4, 0xec, 0xf8, 0x100), release_cases,
             globals=(LATCH,), calls=(*CRITICAL, Call(RX_SERVICE, (), local=True),
                                      Call(RX_TRIGGER, ("state", "configuration"))), instruction_budget=220),
    Accessor("sli_rail_052f8b2565813079f19c931bac48db51", "rfhal_bufc.o", "read-rx-packet-info.c",
             ("handle", "packet", "info"),
             (0x2c, 0x32, 0x46, 0x4c, 0x64, 0x68, 0x72, 0x76, 0x8e, 0x96, 0xb2,
              0xe0, 0xea, 0xfe, 0x116, 0x134), packet_info_cases,
             globals=(LATCH,), calls=(*CRITICAL, Call(ASSERT_HELPER, ("test", "file", "line"))),
             instruction_budget=200, resume_after_it_store=True),
)
