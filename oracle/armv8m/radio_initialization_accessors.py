# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Fixtures for radio options, antenna setup, synthesizer and PTI initialization."""

from functools import partial
import struct

from .spec import ENTER_CRITICAL, EXIT_CRITICAL, FILLS, PAGE, RAM, Accessor, Call, Fixture, Global, Register, sweep

RADIO_HAL = "rail_rf_hal.o"
ANTENNA = "rfhal_antenna.o"
CONFIG = RAM + 0x400
HANDLE = RAM + 0x100
OPTIONS = 0xb0001ea0
PHY_OPTIONS = 0xb0001f40
PTI_PROTOCOL = 0xb0001f3c
ANTENNA_DISABLED = 0xb80213fc
ANTENNA_ENABLED = 0xb80223fc
SYNTH_CONTROL = 0xb802107c
ANTENNA_MODE = "sli_rail_7349df7e1a216460766beef62f1393b6"
APPLY_ANTENNA_MODE = "sli_rail_7c4474e9c252fd93501bbf7d6298f3d3"
DEFAULT_PROFILE = "sli_rail_180789e54523ec093dde33f764dd8f42"
ANTENNA_GPIO = "sli_rail_1000164f231b986ce24870dfdf64b8a6"
PA_CALIBRATION = "sli_rail_6724616e7166dbb5467b23ec291a8c3c"
RADIO_STATE = "sli_rail_a4b57b9485a34098ab089f4c182a3c25"
UPDATE_PHY = "sli_rail_ed4c2a7747fdb9a9b929d9376369347c"

MODE_BYTE = Global(ANTENNA_MODE, RAM + 0x300, ".data." + ANTENNA_MODE)
ACTIVE_HANDLE = Global("RAIL_ActiveHandle", RAM + 0x304)
PROFILE = Global("rail_default_antenna_profile", RAM + 0x600, ".rodata", section_anchor=True)
CALIBRATION_BYTE = Global(PA_CALIBRATION, RAM + 0x320, ".data." + PA_CALIBRATION)
WORDS = (0, 1, 0x100, 0x80000000, 0xffffffff, 0x729a5bc4)
BYTE_MODES = (0, 1, 2, 0x7f, 0x80, 0xff)


def update_options_case(current, mask, options, fill):
    return Fixture(bytes([fill]) * PAGE, (HANDLE, mask, options), fill,
                   (Register(OPTIONS, current, writable=True),),
                   call_results=((ENTER_CRITICAL, 0x147c93),))


def update_options_cases():
    yield from sweep(update_options_case, (0, 0xffffffff, 0x729a5bc4),
                     (0, 1, 0x80000000, 0xffffffff, 0x005a7010), WORDS)


def test_options_case(current, mask, fill):
    return Fixture(bytes([fill]) * PAGE, (HANDLE, mask), fill, (Register(OPTIONS, current),))


def write_phy_case(options, fill):
    return Fixture(bytes([fill]) * PAGE, (HANDLE, options), fill,
                   (Register(PHY_OPTIONS, readable=False, writable=True),))


def read_phy_case(options, fill):
    return Fixture(bytes([fill]) * PAGE, (HANDLE,), fill, (Register(PHY_OPTIONS, options),))


def read_antenna_case(mode, fill):
    ram = bytearray([fill] * PAGE)
    ram[MODE_BYTE.address - RAM] = mode
    return Fixture(bytes(ram), (), fill)


def apply_antenna_case(mode, skip_default, fill):
    ram = bytearray([fill] * PAGE)
    struct.pack_into("<I", ram, ACTIVE_HANDLE.address - RAM, HANDLE)
    struct.pack_into("<4I", ram, PROFILE.address - RAM, 0x9b30c75e, 0x1281f03a, 0xce45b21d, 0x670adf94)
    registers = tuple(Register(address, readable=False, writable=True)
                      for address in (ANTENNA_DISABLED, ANTENNA_ENABLED))
    return Fixture(bytes(ram), (mode, skip_default), fill, registers)


def configure_antenna_case(mode, status, update, fill):
    ram = bytearray([fill] * PAGE)
    ram[CONFIG - RAM + 2] = mode
    writes = ((ANTENNA_GPIO, ((CONFIG + 2, bytes((mode ^ 0x91,))),)),) if update else ()
    return Fixture(bytes(ram), (CONFIG,), fill, call_results=((ANTENNA_GPIO, status),), call_writes=writes)


def init_synth_cases():
    for fill in FILLS:
        yield Fixture(bytes([fill]) * PAGE, (), fill,
                      (Register(SYNTH_CONTROL, readable=False, writable=True),))


def apply_pti_case(protocol, state, current, fill):
    return Fixture(bytes([fill]) * PAGE, (HANDLE, protocol), fill,
                   (Register(PTI_PROTOCOL, current, writable=True),), call_results=((RADIO_STATE, state),))


def store_pa_case(enabled, fill):
    return Fixture(bytes([fill]) * PAGE, (enabled,), fill)


RADIO_INITIALIZATION_ACCESSORS = (
    Accessor("sli_rail_fc431c63280fcec9c8f1f2616df249e6", "generic_phy.o", "update-radio-option-bits.c",
             ("handle", "mask", "options"), (), update_options_cases,
             calls=(Call(ENTER_CRITICAL, ()), Call(EXIT_CRITICAL, ("state",), result_words=0))),
    Accessor("sli_rail_10ac1cf98a783c6bdb18657a1d32c8ed", "generic_phy.o", "test-radio-option-bits.c",
             ("handle", "mask"), (8,), partial(sweep, test_options_case, WORDS, WORDS)),
    Accessor("sli_rail_afeea334a0413e3fba4d9024b9c8696e", RADIO_HAL, "set-ieee802154-phy-options.c",
             ("handle", "options"), (), partial(sweep, write_phy_case, WORDS)),
    Accessor("sli_rail_788b3657c509a8fc304f09cc58d808a3", RADIO_HAL, "read-ieee802154-phy-options.c",
             ("handle",), (), partial(sweep, read_phy_case, WORDS)),
    Accessor("sli_rail_42ba343910883753b346a02b0f77ef3e", ANTENNA, "read-radio-antenna-mode.c",
             (), (), partial(sweep, read_antenna_case, BYTE_MODES), globals=(MODE_BYTE,)),
    Accessor("sli_rail_d035493dc985426c706a16725f81a4c1", ANTENNA, "configure-radio-antenna-mode.c",
             ("configuration",), (), partial(sweep, configure_antenna_case, BYTE_MODES, (0, 1, 0x72ab309f), (False, True)),
             calls=(Call(ANTENNA_GPIO, ("configuration",)),
                    Call(APPLY_ANTENNA_MODE, ("mode", "skip_default"), result_words=0))),
    Accessor(APPLY_ANTENNA_MODE, ANTENNA, "apply-radio-antenna-mode.c",
             ("mode", "skip_default"), (0xc, 0x14), partial(sweep, apply_antenna_case, WORDS, (0, 1, 0x80000000)),
             calls=(Call(DEFAULT_PROFILE, ("handle", "profile", "mode"), stack_input=(1, 16), result_words=0),),
             globals=(MODE_BYTE, ACTIVE_HANDLE, PROFILE), result_words=0),
    Accessor("sli_rail_3654f2a9376e4bdd7e2c364177a94691", "rfhal_synth.o", "initialize-radio-synth-control.c",
             (), (), init_synth_cases, result_words=0),
    Accessor("sli_rail_4775d80a8fe4d9976ce86a6ec19b0158", RADIO_HAL, "apply-radio-pti-protocol.c",
             ("handle", "protocol"), (8, 0x10), partial(sweep, apply_pti_case, (0, 1, 4, 8, 14, 15, 16, 0xffffffff),
                                                        (0, 1, 2, 0x80, 0xff), (0, 0xff00e2a5, 0xffffffff)),
             calls=(Call(RADIO_STATE, ("handle",)), Call(UPDATE_PHY, ("handle",), result_words=0))),
    Accessor("sli_rail_fdb72a38ba19fe991e9d245e317c2d16", "rfhal_pa.o", "store-radio-pa-calibration.c",
             ("enabled",), (), partial(sweep, store_pa_case, (*WORDS, *BYTE_MODES[2:])),
             globals=(CALIBRATION_BYTE,), result_words=0),
)
