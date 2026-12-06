# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Fixtures for live radio control, transition state and hardware setup."""

from functools import partial
import struct

from .spec import FILLS, PAGE, RAM, Accessor, Call, Fixture, Register, sweep

RF = "rail_rf.o"
TX = "rail_tx.o"
RAC = "rfhal_rac.o"
BUFC = "rfhal_bufc.o"
CLAMP = "sli_rail_ba62dd308ed15b1ffe7bd5b874af6d40"
APPLY_TIMING = "sli_rail_232a85da35fb8aa0cd28c39542df9730"
VALID_MODE = "sli_rail_a690160bdcee277d32012935fb6dead8"
APPLY_RX_TRANSITIONS = "sli_rail_c232eb9695d8ec51969199511f1ffdbc"
APPLY_TX_TRANSITIONS = "sli_rail_7bc23e10f52e56d9fc3392da3f1c2215"
PTI_PROTOCOL = "sli_rail_4775d80a8fe4d9976ce86a6ec19b0158"
CONFIG_ANTENNA = "sli_rail_d035493dc985426c706a16725f81a4c1"
CONFIG_EVENTS = "sli_rail_2a4da4d01b26a7f90998f094ef0d126c"
TX_LEVEL = "sli_rail_d3fbd68f6cc2bb245c4d9a2b7306a369"
VERIFY_CURVES = "sli_rail_16822bd2b86dc02570b9f84b6dbd610e"
PA_CAL = "sli_rail_fdb72a38ba19fe991e9d245e317c2d16"
PA_SUPPLY = "sli_rail_446e19876e72ca2b74e31c09b94a4eea"
TX_POWER = "sli_rail_0d03c198f5f2a0e358f87f76b3e7eaa4"
RSSI_OFFSET = "sli_rail_d02596bebc40577addedcb0f3fcccabb"
CONFIG_FIFO = "sli_rail_bfd5d2eb09d8a4a7871a5c604290c6e9"
SET_FIFO_OFFSET = "sli_rail_4334c7de6061e86b05f770aec355bce4"
SYMBOL_RATE = "sli_rail_abc7196ead04976a18289a1791500047"

HANDLE = RAM + 0x100
CONFIG = RAM + 0x400


def write_registers(*addresses):
    return tuple(Register(address, readable=False, writable=True) for address in addresses)


def scalar_case(value, fill):
    return Fixture(bytes([fill]) * PAGE, (value,), fill)


def timing_case(timeouts, status, fill):
    ram = bytearray([fill] * PAGE)
    struct.pack_into("<7I", ram, CONFIG - RAM, 0x81, 0x254, 0x371, 0x473, *timeouts, 0x53d)
    return Fixture(bytes(ram), (HANDLE, CONFIG), fill,
                   call_results=((CLAMP, (0xa1, 0xb2, 0xc3, 0xd4, 0xe5)), (APPLY_TIMING, status)))


def transition_case(callee, modes, verdicts, status, fill):
    ram = bytearray([fill] * PAGE)
    ram[CONFIG - RAM:CONFIG - RAM + 2] = bytes(modes)
    return Fixture(bytes(ram), (HANDLE, CONFIG), fill, call_results=((VALID_MODE, verdicts), (callee, status)))


def forward_case(callee, arguments, returned, fill):
    return Fixture(bytes([fill]) * PAGE, arguments, fill, call_results=((callee, returned),))


def tx_power_case(enabled, status, fill):
    ram = bytearray([fill] * PAGE)
    struct.pack_into("<H", ram, CONFIG - RAM + 2, 0x9b85)
    struct.pack_into("<I", ram, HANDLE - RAM + 240, enabled)
    return Fixture(bytes(ram), (HANDLE, CONFIG), fill,
                   call_results=((PA_SUPPLY, 0x41), (TX_POWER, status)))


def configure_fifo_case(initial, offset, status, fill):
    return Fixture(bytes([fill]) * PAGE, (HANDLE, CONFIG, 0x14a, initial, offset), fill,
                   call_results=((CONFIG_FIFO, status),))


def configure_fifo_cases():
    yield from sweep(configure_fifo_case, (0, 7, 0xffe1), (0, 0x23), (0, 33))
    for offset, status in ((0x100, 0), (0, 14)):
        for fill in FILLS:
            yield configure_fifo_case(7, offset, status, fill)


def registers_case(arguments, addresses, fill):
    return Fixture(bytes([fill]) * PAGE, arguments, fill, write_registers(*addresses))


def capture_case(channel, source, fill):
    address = (0xb801c000 + (channel + 16) * 16) & 0xffffffff
    return registers_case((channel, source), (address,), fill)


def buffer_counter_case(limit, initial, fill):
    return registers_case((limit, initial), (0x54004060, 0x54004038, 0x5400403c, 0x5400405c), fill)


def buffer_fifo_case(configuration, fill):
    ram = bytearray([fill] * PAGE)
    struct.pack_into("<I", ram, CONFIG - RAM + 72, configuration)
    return Fixture(bytes(ram), (CONFIG,), fill,
                   write_registers(0xb8006048, 0xb8005048, 0x540040c0, 0x54004098, 0x5400409c, 0x540040bc))


def rac_state_case(states, address, flags, fill):
    status = tuple(0xe0c3a59d | (state << 24) for state in states)
    return Fixture(bytes([fill]) * PAGE, (), fill,
                   (Register(0xb802000c, reads=status), Register(address, reads=flags)))


def rac_state_cases(waiting, address, busy, next_state):
    cases = [((state,), (0,)) for state in range(16) if state != waiting]
    cases += [((waiting,), (0,)), ((waiting, next_state), (busy,)), ((waiting, waiting), (busy, 0))]
    if waiting == 11:
        cases.append(((waiting,), (0xfffeffff,)))
    for states, flags in cases:
        for fill in FILLS:
            yield rac_state_case(states, address, flags, fill)


def rac_flags_case(state, same_pointer, fill):
    return Fixture(bytes([fill]) * PAGE, (HANDLE, HANDLE if same_pointer else CONFIG), fill,
                   (Register(0xb802000c, 0xe0ca2435 | (state << 24)),))


def forward(symbol, member, source, arguments, fixtures, callee, *,
            aliases=(), forwarded=None, result_words=1, branch_sites=()):
    abi = arguments if forwarded is None else forwarded
    return Accessor(symbol, member, source, arguments, branch_sites, fixtures,
                    calls=(Call(callee, abi),), aliases=aliases, result_words=result_words)


RADIO_CONTROL_ACCESSORS = (
    Accessor(CLAMP, RF, "radio-clamp-transition-timing.c", ("delay",), (4, 0xa, 0x10),
             partial(sweep, scalar_case, (0, 1, 99, 100, 101, 999999, 1000000, 1000001, 0xfffffffe, 0xffffffff)),
             local=True),
    Accessor("sl_rail_set_state_timing", RF, "set-state-timing.c", ("handle", "timings"), (0x28, 0x2e, 0x38, 0x3e),
             partial(sweep, timing_case, ((0xffffffff, 0xffffffff), (0, 1000001), (1000001, 0),
                                         (0x80000000, 0), (0, 0x80000000)), (0, 33)),
             calls=(Call(CLAMP, ("delay",), local=True, preserves=(1, 2)),
                    Call(APPLY_TIMING, ("handle", "timings"))), aliases=("RAIL_SetStateTiming",), instruction_budget=128),
    Accessor(VALID_MODE, RF, "radio-validate-state-mode.c", ("mode",), (4,),
             partial(sweep, scalar_case, (0, 1, 2, 3, 4, 5, 7, 8, 128, 255)), local=True),
    Accessor("sli_rail_9dae83c5a5b496ad1ace0cccba141a93", RF, "radio-configure-tx-transitions.c",
             ("handle", "transitions"), (0xa, 0x14, 0x18),
             partial(sweep, transition_case, (APPLY_TX_TRANSITIONS,), ((1, 2), (1, 4), (3, 1)),
                     ((0,), (1, 0), (1, 1)), (0, 33)),
             calls=(Call(VALID_MODE, ("mode",), local=True, preserves=(1, 2)),
                    Call(APPLY_TX_TRANSITIONS, ("handle", "transitions")))),
    Accessor("sli_rail_992a3700fea39ab020ab6087e28c16df", RF, "radio-configure-rx-transitions.c",
             ("handle", "transitions"), (0xc, 0x16, 0x1c),
             partial(sweep, transition_case, (APPLY_RX_TRANSITIONS,), ((1, 2), (4, 2), (1, 4), (3, 1)),
                     ((0,), (1, 0), (1, 1)), (0, 33)),
             calls=(Call(VALID_MODE, ("mode",), local=True, preserves=(1, 2)),
                    Call(APPLY_RX_TRANSITIONS, ("handle", "transitions")))),
    forward("sl_rail_set_pti_protocol", RF, "radio-set-pti-protocol.c", ("handle", "protocol"),
            partial(sweep, forward_case, (PTI_PROTOCOL,), ((HANDLE, 0), (HANDLE, 7), (0, 255)), (0, 33)),
            PTI_PROTOCOL, aliases=("RAIL_SetPtiProtocol",)),
    forward("sl_rail_config_antenna", RF, "radio-configure-antenna.c", ("handle", "configuration"),
            partial(sweep, forward_case, (CONFIG_ANTENNA,), ((HANDLE, 0), (HANDLE, CONFIG)), (0, 33)),
            CONFIG_ANTENNA, aliases=("RAIL_ConfigAntenna",), forwarded=("configuration",)),
    forward("sl_rail_config_events", RF, "radio-configure-events.c",
            ("handle", None, "mask_low", "mask_high", "selected_low", "selected_high"),
            partial(sweep, forward_case, (CONFIG_EVENTS,), ((HANDLE, 0, 0, 0, 0, 0),
                    (HANDLE, 0x2bb7, 0xfe324719, 0xa80b0d73, 0x5ba61424, 0x1598e277)), (0, 33)),
            CONFIG_EVENTS, aliases=("RAIL_ConfigEvents",)),
    forward("RAIL_GetTxPower", TX, "radio-read-tx-level.c", ("handle",),
            partial(sweep, forward_case, (TX_LEVEL,), ((HANDLE,), (0xffffffff,)), (0, 7, 255)),
            TX_LEVEL),
    forward("RAIL_VerifyTxPowerCurves", TX, "radio-verify-tx-curves.c", ("configuration",),
            partial(sweep, forward_case, (VERIFY_CURVES,), ((CONFIG,), (0,)), (0, 33)),
            VERIFY_CURVES),
    forward("RAIL_EnablePaCal", TX, "radio-enable-pa-calibration.c", ("enabled",),
            partial(sweep, forward_case, (PA_CAL,), ((0,), (1,)), (0,)),
            PA_CAL, result_words=0),
    Accessor("RAIL_ConfigTxPower", TX, "radio-configure-tx-power.c", ("handle", "configuration"), (0x10,),
             partial(sweep, tx_power_case, (0, 1, 0x80000000), (0, 33)),
             calls=(Call(PA_SUPPLY, ("millivolts",)), Call(TX_POWER, ("handle", "configuration")))),
    forward("sl_rail_set_rssi_offset", "rail_rssi.o", "radio-set-rssi-offset.c", ("handle", "offset"),
            partial(sweep, forward_case, (RSSI_OFFSET,), ((HANDLE, 0), (0xffffffff, 0xfffffffe),
                    (0, 7), (HANDLE, 0xffffff80)), (0, 33)),
            RSSI_OFFSET, aliases=("RAIL_SetRssiOffset",), branch_sites=(2,)),
    Accessor("sl_rail_set_tx_fifo", "rail_data.o", "configure-tx-fifo.c",
             ("handle", "buffer", "size", "initial", "offset"), (8, 0xa, 0x18, 0x1a),
             configure_fifo_cases,
             calls=(Call(CONFIG_FIFO, ("handle", "buffer", "size", "initial")),
                    Call(SET_FIFO_OFFSET, ("handle", "offset")))),
    Accessor("sli_rail_2867cf1f7327fd002fccf5d8ded311be", "rfhal_protimer.o", "radio-enable-protimer-irq.c", (), (),
             partial(sweep, registers_case, ((),), ((0xe000e284, 0xe000e104, 0xb801c00c),)), result_words=0),
    Accessor("sli_rail_6fba69fb8464276fb40686c982612f36", "rfhal_protimer_shared.o", "radio-configure-protimer-capture.c",
             ("channel", "source"), (), partial(sweep, capture_case, (0, 1, 7, 15, 0xfffffff0),
                                                  (0, 0x00200000, 0x01000000, 0xffdeadbe)), result_words=0),
    Accessor("sli_rail_cdbd2ef4368f95ff8e91482f629bd134", BUFC, "radio-configure-buffer-counter.c", ("limit", "initial"), (),
             partial(sweep, buffer_counter_case, (0, 0x14b2, 0x12345678), (0, 0x73a, 0xf45afa39)), result_words=0),
    Accessor("sli_rail_32732aa1d78833fa65026efd536f2c3e", BUFC, "radio-configure-buffer-fifo.c", ("configuration",), (),
             partial(sweep, buffer_fifo_case, (0, 0x4c984a73)), result_words=0),
    Accessor("sli_rail_18d623885a7822cbda696ea8d328c784", RAC, "radio-classify-rac-rx.c", (), (0xa, 0x24),
             partial(rac_state_cases, 11, 0xb8020070, 0x10000, 9), instruction_budget=96,
             additional_layouts=((0x5000, 0x600),)),
    Accessor("sli_rail_4bcf13a8aca9daa76feae0225ecd6008", RAC, "radio-classify-rac-tx.c", (),
             (0xa, 0x10, 0x1e, 0x26),
             partial(rac_state_cases, 7, 0xb8020130, 0x2945, 3), instruction_budget=96),
    forward("sl_rail_get_symbol_rate", RF, "radio-read-symbol-rate.c", ("handle",),
            partial(sweep, forward_case, (SYMBOL_RATE,), ((HANDLE,), (0xffffffff,)), (0, 250000, 1000000)),
            SYMBOL_RATE, aliases=("RAIL_GetSymbolRate",)),
    Accessor("sli_rail_c73d13c893486a8957d592a72c3034ab", RAC, "radio-read-rac-state-flags.c",
             ("first", "second"), (0xc, 0x16),
             partial(sweep, rac_flags_case, tuple(range(16)), (False, True)), result_words=0),
)
