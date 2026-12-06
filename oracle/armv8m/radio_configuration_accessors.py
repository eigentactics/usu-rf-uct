# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Fixtures for channel configuration, FIFO setup and clock conversion."""

from functools import partial
import struct

from .spec import ASSERT_HELPER, ENTER_CRITICAL, EXIT_CRITICAL, FILLS, PAGE, RAM, Accessor, Call, Fixture, Global, Register, sweep

RF = "rail_rf.o"
BUFC = "rfhal_bufc.o"
MODE = "RAIL_GetTxPowerConfig"
LEVEL = "sli_rail_d3fbd68f6cc2bb245c4d9a2b7306a369"
DBM = "RAIL_ConvertRawToDbm"
STATE_BUFFER_HEAD = "sl_rail_state_buffer_head"
SET_CALLBACK = "sli_rail_ee8e30d6c3ef95b8e8dca03da7401c07"
DEFAULT_CALLBACK = "sli_rail_db926409e556c7e73d15fec818f5b1d6"
CALLBACK = "sli_rail_0b4d4912d0d1e6774d63e0d6b6db0eb4"
NOTIFY_CALLBACK = "sli_rail_dcde16df7cedd595b97bd2a7aa082524"
CHANNEL_CONFIG = "sl_rail_core_config_channels_helper"
CHANNEL_GLOBALS = "sli_rail_e3f89d265704146d54644229f20f73d0"
DEFAULT_OPTIONS = "sli_rail_e19e9dbc170fb3b61b61cf232a51ebdc"
APPLY_OPTIONS = "sli_rail_37dcaf6b67da0fa3f13a9cf3e2b6a0ca"
SELECT_CHANNEL = "sli_rail_f6dbb0a8d6338735e61b94958eb4964b"
SET_PHY_FLAG = "sli_rail_d0c6e35df4f62ff2ccc30047bb6d7dd3"
CLOCK = "sli_rail_77815a23ee974b1b058991f6802f3a27"
CHECK_FIFO = "sli_rail_f70cad743ef3526a2ef7ac090e6c385a"
CONFIG_RX = "sli_rail_9dfb9cacac091b613ec2464298e8e604"
CONFIG_AUX = "sli_rail_705827075d9b54aaab0fdf12a337d2ed"
CONFIG_TX = "sli_rail_bfd5d2eb09d8a4a7871a5c604290c6e9"
APPLY_SCRATCH = "sli_rail_1161b5fbd248b16b9006cacb961f2bf2"
BUFFER_STATE = "sli_rail_101f4b3f7ec22758e9c3af4867b037bf"
BUFFER_LIMIT = "sli_rail_d098fb7ee08dc8d454a1df118de69bc4"
GET_HFXO = "sli_rail_29728e9d96985f5babe5fba5eab67a2d"
CLOCK_SCALE_HIGH = "sli_rail_28b654493fd84ce3d4a1eafa51d2de06"
CLOCK_SCALE_LOW = "sli_rail_cd01ef0a536530215319ced12540ac0b"
INVERSE_SCALE_HIGH = "sli_rail_b12f64a1631cb80aaba93bc7e62c5401"
INVERSE_SCALE_LOW = "sli_rail_ba76bc65df776304e41de87b98615d59"
DIVIDE = "__aeabi_uldivmod"

HANDLE = RAM + 0x100
CONFIG = RAM + 0x400
STATE = RAM + 0x700
INPUT = RAM + 0x800

CRITICAL_CALLS = (Call(ENTER_CRITICAL, ()), Call(EXIT_CRITICAL, ("state",)))
ASSERT_CALL = Call(ASSERT_HELPER, ("condition", "file", "line"))
DIVIDE_CALL = Call(DIVIDE, ("numerator_low", "numerator_high", "denominator_low", "denominator_high"),
                   result_words=2)


def write_registers(*addresses):
    return tuple(Register(address, readable=False, writable=True) for address in addresses)


def dbm_case(mode, status, level, converted, fill):
    configuration = bytes((mode, 0x98, 0x4d, 0x23, 0xe9, 0x40, 0xd5, 0xb3))
    return Fixture(bytes([fill]) * PAGE, (HANDLE,), fill, call_outputs=((MODE, configuration),),
                   call_results=((MODE, status), (LEVEL, level), (DBM, converted & 0xffffffff)))


def select_state_buffer_case(layout, fill, *, flags=0x12):
    ram = bytearray([fill] * PAGE)
    head, first, second = layout
    struct.pack_into("<I", ram, STATE - RAM, head)
    struct.pack_into("<III", ram, 0x800, INPUT + 0x10 if second is not None else 0, 0, first or 0)
    struct.pack_into("<III", ram, 0x810, 0, 0, second or 0)
    ram[0x900 + 36] = flags
    ram[0xa00 + 36] = 0x83
    struct.pack_into("<9I", ram, CONFIG - RAM, *(0x13cb340a + index * 0x235 for index in range(9)))
    return Fixture(bytes(ram), (CONFIG,), fill, call_results=((ENTER_CRITICAL, 0x218a),))


def select_state_buffer_cases():
    yield from sweep(select_state_buffer_case,
                     ((0, None, None), (INPUT, None, None), (INPUT, RAM + 0x900, None),
                      (INPUT, RAM + 0xa00, RAM + 0x900), (INPUT, RAM + 0xa00, None),
                      (INPUT, None, RAM + 0xa00)))
    for flags in (0, 0xe0, 0x80, 0x08):
        for fill in FILLS:
            yield select_state_buffer_case((INPUT, RAM + 0x900, None), fill, flags=flags)


def callback_case(handle, callback, fill):
    ram = bytearray([fill] * PAGE)
    struct.pack_into("<I", ram, HANDLE - RAM + 232, callback)
    return Fixture(bytes(ram), (handle,), fill)


def channel_config_case(configuration, header, value, count, entries, clock, hook, fill):
    ram = bytearray([fill] * PAGE)
    struct.pack_into("<6I", ram, CONFIG - RAM, header, 0, entries, count, 0, clock)
    struct.pack_into("<I", ram, INPUT - RAM, value)
    struct.pack_into("<I", ram, STATE - RAM + 16, 38400000)
    struct.pack_into("<I", ram, STATE - RAM, 0)
    return Fixture(bytes(ram), (HANDLE, configuration), fill,
                   callbacks=((STATE, "notify"),) if hook else ())


def channel_config_cases():
    for config, header, value, count, entries, clock, hook in (
        (0, INPUT, 0, 2, INPUT, 0, False),
        (0, INPUT, 0, 2, INPUT, 0, True),
        (CONFIG, 0, 0, 2, INPUT, 0, True),
        (CONFIG, INPUT, 0xffffffff, 2, INPUT, 0, False),
        (CONFIG, INPUT, 0, 0, INPUT, 0, False),
        (CONFIG, INPUT, 0, 2, 0, 0, True),
        (CONFIG, INPUT, 0, 2, INPUT, 0, True),
        (CONFIG, INPUT, 0, 2, INPUT, 38400001, False),
        (CONFIG, INPUT, 0, 2, INPUT, 38400000, True),
    ):
        for fill in FILLS:
            yield channel_config_case(config, header, value, count, entries, clock, hook, fill)


def choose_phy_case(channels, accepted, fill):
    ram = bytearray([fill] * PAGE)
    struct.pack_into("<II", ram, CONFIG - RAM + 8, INPUT, len(channels))
    for index, first in enumerate(channels):
        struct.pack_into("<H", ram, INPUT - RAM + 14 + 36 * index, first)
    return Fixture(bytes(ram), (HANDLE, CONFIG), fill,
                   call_results=((CHANNEL_CONFIG, accepted), (SELECT_CHANNEL, 0x23)))


def choose_phy_cases():
    yield from sweep(choose_phy_case, ((), (4, 5, 4, 2), (0, 19), (0xffff,), (0xffff, 0)), (0, 33))
    table = bytearray(130 * 36)
    address = RAM + 3 * PAGE
    for index in range(130):
        struct.pack_into("<H", table, 14 + index * 36, 129 - index)
    for fill in FILLS:
        ram = bytearray([fill] * PAGE)
        struct.pack_into("<II", ram, CONFIG - RAM + 8, address, 130)
        yield Fixture(bytes(ram), (HANDLE, CONFIG), fill, readonly_data=((address, bytes(table)),),
                      call_results=((CHANNEL_CONFIG, 0), (SELECT_CHANNEL, 0x23)))
    for fill in FILLS:
        yield choose_phy_case((11, 26), 0, fill)


def instance_fifo_case(parameters, outcomes, fill):
    ram = bytearray([fill] * PAGE)
    rx_size, aux_size, tx_size, rx, aux, tx = parameters
    struct.pack_into("<HHHHIII", ram, HANDLE - RAM + 16, rx_size, aux_size, tx_size, 0x94, rx, aux, tx)
    return Fixture(bytes(ram), (HANDLE,), fill,
                   call_results=tuple(zip((CHECK_FIFO, CONFIG_RX, CONFIG_AUX, CONFIG_TX), outcomes)))


def instance_fifo_cases():
    inputs = ((0x32, 0x43, 0x5d, CONFIG, INPUT, STATE), (0, 0, 0, CONFIG, INPUT, STATE),
              (0x32, 0x43, 0x5d, 0, 0, 0), (0x32, 0x43, 0, CONFIG, INPUT, STATE))
    outcomes = ((0, 0, 0, 0x23), (2, 0, 0, 0), (0, 33, 0, 0), (0, 0, 33, 0))
    yield from sweep(instance_fifo_case, inputs, outcomes)
    for fill in FILLS:
        yield instance_fifo_case((0, 0x43, 0x5d, CONFIG, INPUT, STATE), outcomes[0], fill)


def bufc_words_case(second, fill):
    return Fixture(bytes([fill]) * PAGE, (0x547385a3, second, 0xab643430), fill,
                   write_registers(0x54004030, 0x54004008, 0x5400400c, 0x54004010, 0x540060e0, 0xe000e284),
                   call_results=((ENTER_CRITICAL, 0xad1b),))


def rx_buffer_state_case(size, scratch, fill):
    ram = bytearray([fill] * PAGE)
    struct.pack_into("<HI", ram, HANDLE - RAM + 58, size, 0x129ab854)
    struct.pack_into("<I", ram, HANDLE - RAM + 24, 0x20004678)
    struct.pack_into("<I", ram, HANDLE - RAM + 148, 0xf14b5672)
    registers = (Register(0xb8020070, scratch),) + write_registers(
        0x54004060, 0x54004090, 0x54004068, 0x5400406c, 0x5400408c, 0x540060e0, 0x540050ec, 0xb8022070)
    return Fixture(bytes(ram), (HANDLE,), fill, registers, call_results=((ENTER_CRITICAL, 0xce32),))


def rx_buffer_state_cases():
    yield from sweep(rx_buffer_state_case, (0, 128, 256, 1024, 0xffff), (0, 0x400000))
    for size, scratch in ((1, 0), (64, 0), (128, 1), (128, 0xc00000)):
        for fill in FILLS:
            yield rx_buffer_state_case(size, scratch, fill)


def buffer_limit_case(payload, limit, current, finalize, fill):
    return Fixture(bytes([fill]) * PAGE, (payload, limit, finalize), fill,
                   (Register(0x540040a4, current),) + write_registers(0x540040c0, 0x540040a0))


def buffer_limit_cases():
    yield from sweep(buffer_limit_case, (0, INPUT), (0, 128, 256), (1, 128, 384), (0, 1))
    for limit, current, finalize in ((128, 1, 0x100), (128, 0x80000000, 0), (0x80000000, 128, 1)):
        for fill in FILLS:
            yield buffer_limit_case(0, limit, current, finalize, fill)


def protimer_clock_case(frequency, divisions, fill):
    return Fixture(bytes([fill]) * PAGE, (), fill, write_registers(0xb801c030, 0xb801c008, 0xb801c038),
                   call_results=((GET_HFXO, frequency), (DIVIDE, divisions)))


def protimer_clock_cases():
    yield from sweep(protimer_clock_case, (0, 999, 1000, 38400000, 0xffffffff),
                     ((0, 0x1111aaaaaaaaaaaa, 0x2222acbd12345678), (256, 0x1245fffffffffffe, 0x4321abcdef012345)))
    # The final scale register rounds (scale + 2) down by two bits.  Exercise
    # the residue where changing that bias to 3 crosses the rounding boundary.
    for fill in FILLS:
        yield protimer_clock_case(38400000, (256, 1, 0x4321abcdef012345), fill)
    for frequency in (32000000, 38399999, 38400000, 38400001, 39000000, 40000000):
        kilo = frequency // 1000
        period = (kilo * 500 * 256 + 500000) // 1000000
        denominator = period * 1000
        scale = ((kilo << 40) + denominator // 2) // denominator
        inverse = (period * 1000 * (1 << 24) + kilo // 2) // kilo
        for fill in FILLS:
            yield protimer_clock_case(frequency, (period, scale, inverse), fill)


RADIO_CONFIGURATION_ACCESSORS = (
    Accessor("RAIL_GetTxPowerDbm", "rail_tx.o", "radio-read-tx-dbm.c", ("handle",), (0x14,),
             partial(sweep, dbm_case, (0, 0xbd), (0, 33), (5, 254, 255), (-120, 99)),
             calls=(Call(MODE, ("handle", "configuration"), stack_output=(1, 8)),
                    Call(LEVEL, ("handle",)), Call(DBM, ("handle", "mode", "level")))),
    Accessor("sli_rail_0ca222f7a680788c307a2bad1be33ff3", RF, "radio-select-state-buffer.c", ("state",),
             (0x10, 0x14, 0x1c), select_state_buffer_cases,
             calls=CRITICAL_CALLS, globals=(Global(STATE_BUFFER_HEAD, STATE),), instruction_budget=144),
    Accessor("sli_rail_ae1c971823300cdc95a697ee27859a7c", RF, "radio-set-channel-callback.c", ("handle",),
             (4, 0x18), partial(sweep, callback_case, (0, HANDLE), (0, 0x10987)),
             calls=(Call(SET_CALLBACK, ("handle",)),), result_words=0,
             globals=(Global(CALLBACK, STATE, f".data.{CALLBACK}"),
                      Global(DEFAULT_CALLBACK, 0x19ab1, f".text.{DEFAULT_CALLBACK}", thumb_function=True))),
    Accessor(CHANNEL_CONFIG, RF, "radio-validate-channel-config.c", ("handle", "configuration"),
             (0xa, 0xe, 0x12, 0x18, 0x1c, 0x20, 0x4e), channel_config_cases,
             calls=(Call("notify", ("handle", "configuration"), indirect=True), Call(DEFAULT_OPTIONS, ()),
                    ASSERT_CALL, Call(APPLY_OPTIONS, ("configuration",))),
             globals=(Global(NOTIFY_CALLBACK, STATE), Global(CHANNEL_GLOBALS, STATE + 4, f".data.{CHANNEL_GLOBALS}"),
                      Global(CLOCK, STATE + 16)), local=True, instruction_budget=96),
    Accessor("sli_rail_f0f851116f368bc625e2a9fc0cccaa69", RF, "radio-apply-phy-channel-config.c",
             ("handle", "configuration"), (0xa, 0x1a, 0x38, 0x3c),
             choose_phy_cases,
             calls=(Call(CHANNEL_CONFIG, ("handle", "configuration"), local=True),
                    Call(SELECT_CHANNEL, ("handle", "channel")), Call(SET_PHY_FLAG, ())), instruction_budget=2240),
    Accessor("sli_rail_7e61d0565567ab0020244c3cf3f002a7", RF, "radio-configure-instance-fifos.c", ("configuration",),
             (0xa, 0xe, 0x12, 0x1e, 0x22, 0x26, 0x32, 0x58, 0x5e), instance_fifo_cases,
             calls=(Call(CHECK_FIFO, ("configuration",)), Call(CONFIG_RX, ("configuration", "buffer", "size_out")),
                    Call(CONFIG_AUX, ("configuration", "buffer", "size_out")),
                    Call(CONFIG_TX, ("configuration", "buffer", "size", "initial"))), instruction_budget=112,
             # Preserve the encoding of the linked TX tail branch.
             additional_layouts=((0x391be, 0x6fa),)),
    Accessor("sli_rail_86983bfebc3fcf81f3ab3444e4625a88", BUFC, "radio-program-bufc-words.c",
             ("first", "second", "third"), (0x2a,),
             partial(sweep, bufc_words_case, (0, 0x12345678)), calls=CRITICAL_CALLS, result_words=0),
    Accessor("sli_rail_6281eecc9c4ea6e1ecc523be2e1d48d2", BUFC, "radio-set-rx-buffer-state.c", ("configuration",),
             (0x12, 0x4e), rx_buffer_state_cases,
             calls=(*CRITICAL_CALLS, Call(APPLY_SCRATCH, ("configuration", "flags"))),
             globals=(Global(BUFFER_STATE, STATE, f".bss.{BUFFER_STATE}"),), result_words=0, instruction_budget=96),
    Accessor("sli_rail_53ead1b019a1cdfd0829dbc64825eeac", BUFC, "radio-update-buffer-limit.c",
             ("payload", "limit", "finalize"), (0xa, 0x1a, 0x26, 0x2e),
             buffer_limit_cases,
             calls=(Call(BUFFER_LIMIT, ("destination", "payload", "limit")),), result_words=0,
             resume_after_it_store=True, instruction_budget=96),
    Accessor("sli_rail_a2bb09bbf0f5a66273c06b6551b0acd9", "rfhal_protimer.o", "radio-initialize-protimer-clock.c", (),
             (0x3c, 0x7a), protimer_clock_cases,
             calls=(Call(GET_HFXO, ()), DIVIDE_CALL, ASSERT_CALL), result_words=0, instruction_budget=192,
             globals=(Global(CLOCK, STATE), Global(CLOCK_SCALE_HIGH, STATE + 4), Global(CLOCK_SCALE_LOW, STATE + 8),
                      Global(INVERSE_SCALE_HIGH, STATE + 12), Global(INVERSE_SCALE_LOW, STATE + 16))),
)
