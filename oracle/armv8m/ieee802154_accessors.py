# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Fixtures for the workload-reached IEEE 802.15.4 startup paths."""

from functools import partial
import itertools
import struct

from .spec import FILLS, PAGE, RAM, Accessor, Call, Fixture, Global, Register, sweep

API = "rail_ieee802154.o"
HAL = "rail_ieee802154_rf_hal.o"
PAN = "sli_rail_7f52347882ddbba7a077ea8579225490"
SHORT = "sli_rail_0bdeace83920f49d6521258171637f3c"
LONG = "sli_rail_3ec854c4301ae6ed04c0338b9dec6a8d"
ACTIVE = "sli_rail_5cc919fc20dd52f2d4dcd0fd622a0329"
CHANGE_OPTIONS = "sli_rail_fc431c63280fcec9c8f1f2616df249e6"
QUERY_OPTIONS = "sli_rail_10ac1cf98a783c6bdb18657a1d32c8ed"
SET_ADDRESS = "sli_rail_97099dc7ca7699c8d5ef5cc5413c4a7a"
NOTIFY_STATE = "sli_rail_f3943c2e36906a503d93e1ea68d18ac2"
NOTIFY_PACKET = "sli_rail_e5d70455f7278c7165877ad98724511c"
STATE_SLOT = "sli_rail_1f4b458cd70474e6143b1726fe373f2d"
PACKET_SLOT = "sli_rail_416b8bd069a196e46ab21a61f0b8399d"
UPDATE_PHY = "sli_rail_66d345e90816f39971179025c7079256"
SELECT_PHY = "sli_rail_d25081615073202245609fde0f0d4fbe"
CALL_PHY = "sli_rail_32889d97e4b61459c43022425a5ba12c"
ACTIVE_PHY = "RAIL_IEEE802154_Phy2p4GHz"
DIVERSITY_PHY = "RAIL_IEEE802154_Phy2p4GHzAntDiv"
PHY_HOOK = "sli_rail_f0f851116f368bc625e2a9fc0cccaa69"
PHY_STEP = "sli_rail_af0684dbd07a3baa02769cd79510d694"
SET_PHY_OPTIONS = "sli_rail_afeea334a0413e3fba4d9024b9c8696e"
READ_PHY_OPTIONS = "sli_rail_788b3657c509a8fc304f09cc58d808a3"
PHY_PARAMETERS = "sli_rail_171f424fc160b143d72e8b724c33f1c6"
RESET_OPTIONS = "sli_rail_2fd87bc1616c65bab5aaf8241d078d01"
CLEAR_ADDRESSES = "sli_rail_bd523e50f8dd0476bd448bb4ab0a0bba"
DEFAULT_LONG = "sli_rail_78ce8b40f7196493de99e0d9ea79b6c4"
INITIAL_CONFIG = "sli_rail_a77723a7d20772fe7f5c5bac377eb770"
INITIAL_RADIO_OPTIONS = "sli_rail_98bbf79a9d5372aef3bfc63b8029e5b5"
INIT_FILTER = "sli_rail_7ccc3c14971040883cbefc15a5cc66b4"
INIT_ACK = "sli_rail_78eaa84173e85419c123802d17d70cee"
INIT_PROVIDER = "sli_rail_c141602218ed06e17bb09de10ef4b9a3"
INIT_DEFAULT = "sli_rail_c31703a7fdcc05c41a79c5dab844e34f"
CCA = "sli_rail_3d326b0d236bdae0d2e11622754ad724"
E_OPTIONS = "sli_rail_8fe50548d7c92364e9952b2618407b80"
EARLY = "sli_rail_8e616e8a6f516b4e161bcfdd2d0c1453"
DATA = "sli_rail_a9bb67b608f5883ed6b475e254b2ae21"

HANDLE = RAM + 0x100
CONFIG = RAM + 0x180
PHY = RAM + 0x400
PHY_GLOBAL = Global(ACTIVE_PHY, RAM + 0x300)
PROFILE = Call(PHY_PARAMETERS, ("profile",))
APPLY_OPTIONS = Call(CHANGE_OPTIONS, ("handle", "mask", "options"))


def response(callee, arguments, returned, fill):
    return Fixture(bytes([fill]) * PAGE, arguments, fill, call_results=((callee, returned),))


def check_cca_case(mode, fill):
    return Fixture(bytes([fill]) * PAGE, (HANDLE, mode), fill)


def split_address_case(callee, address, index, status, fill):
    return response(callee, (HANDLE, address, index), status, fill)


def checked_options_case(callee, arguments, active, status, fill):
    return Fixture(bytes([fill]) * PAGE, arguments, fill, call_results=((ACTIVE, active), (callee, status)))


def notify_case(arguments, present, fill):
    ram = bytearray([fill] * PAGE)
    struct.pack_into("<I", ram, 0x300, 0)
    callbacks = ((RAM + 0x300, "notify"),) if present else ()
    return Fixture(bytes(ram), arguments, fill, callbacks=callbacks)


def select_phy_case(pointer, status, fill):
    ram = bytearray([fill] * PAGE)
    struct.pack_into("<I", ram, 0x300, pointer)
    return Fixture(bytes(ram), (HANDLE,), fill, call_results=((UPDATE_PHY, status),))


def clear_addresses_cases():
    for statuses, fill in itertools.product(((0, 0, 0), (2, 0, 0), (0, 33, 0), (0, 0, 33)), FILLS):
        yield Fixture(bytes([fill]) * PAGE, (HANDLE,), fill,
                      call_results=tuple(zip((PAN, SHORT, LONG), statuses)))


def extract_initial_options_case(values, status, fill):
    ram = bytearray([fill] * PAGE)
    ram[CONFIG - RAM + 40:CONFIG - RAM + 44] = bytes(values)
    return Fixture(bytes(ram), (HANDLE, CONFIG), fill, call_results=((INITIAL_RADIO_OPTIONS, status),))


def set_addresses_cases():
    defaults = (0xffff,) * 6 + (0,) * 24
    supplied = (0x1324, 0x1325, 0x1326, 0x3750, 0x3751, 0x3752, *range(0x90, 0xa8))
    outcomes = ((0, 0, 0), (33, 0, 0), (0, 2, 0), (0, 0, 14), ((0, 0, 5), 0, 0))
    for config, statuses, fill in itertools.product((0, CONFIG), outcomes, FILLS):
        ram = bytearray([fill] * PAGE)
        struct.pack_into("<6H24B", ram, 0x700, *defaults)
        struct.pack_into("<6H24B", ram, CONFIG - RAM, *supplied)
        yield Fixture(bytes(ram), (HANDLE, config), fill,
                      call_results=tuple(zip((PAN, SHORT, LONG), statuses)))


def initial_radio_case(diversity, fallback, arguments, fill):
    ram = bytearray([fill] * PAGE)
    struct.pack_into("<II", ram, 0x300, PHY if fallback is not None else 0, PHY + 0x100 if diversity is not None else 0)
    for offset, alternate in ((0x400, fallback), (0x500, diversity)):
        struct.pack_into("<IIII", ram, offset, RAM + offset + 0x20, 0, RAM + offset + 0x40, int(bool(alternate)))
        struct.pack_into("<I", ram, offset + 0x40, RAM + offset + 0x60)
    return Fixture(bytes(ram), (HANDLE, *arguments), fill)


def init_cases():
    rows = (
        (0, 0, 0, 0, RAM + 0x800),
        (0, 14, 0, 0, 0),
        (0, 0, 33, 0, RAM + 0x800),
        (0, 0, 0, 2, 0),
        (33, 0, 0, 0, RAM + 0x800),
    )
    for (init, ack, provider, addr, table), fill in itertools.product(rows, FILLS):
        ram = bytearray([fill] * PAGE)
        struct.pack_into("<III", ram, CONFIG - RAM, table, 0x78ABCDEF, 0x12345678)
        for index in range(7):
            struct.pack_into("<I", ram, CONFIG - RAM + 12 + index * 4, 0xa537419f ^ index)
        yield Fixture(bytes(ram), (HANDLE, CONFIG), fill,
                      call_results=((INITIAL_CONFIG, init), (INIT_ACK, ack), (INIT_PROVIDER, provider),
                                    (CLEAR_ADDRESSES, addr)))


def e_options_case(mask, options, active, fill, sequencer=None):
    mmio = () if sequencer is None else (Register(0xb0001ea0, sequencer, writable=True),)
    residues = () if sequencer is None else ((QUERY_OPTIONS, ((3, sequencer),)),)
    return Fixture(bytes([fill]) * PAGE, (HANDLE, mask, options), fill, mmio,
                   call_results=((QUERY_OPTIONS, active),), call_registers=residues)


def e_options_cases():
    yield from sweep(e_options_case, (0, 1, 2, 3, 4, 7), (0, 1, 2, 3, 4, 7, 0xff), (0, 1))
    # Bits outside the three supported mask positions must not act like bits
    # zero or one in surviving widened-AND and redirected-CBZ mutations.
    yield from sweep(e_options_case, (8, 16, 32, 64, 128, 0x10000),
                     (0, 1, 2, 3, 4, 7, 0xff), (0, 1))
    # Exercise option bits admitted by widened selected/required masks.
    yield from sweep(e_options_case, (2, 3, 7), (0x100, 0x10000, 0x20000, 0xffffffff), (0, 1))
    # The linked query callee leaves the sequencer word in r3.  A value of one
    # distinguishes the retail mismatch return from the redirected-BNE mutant.
    for fill in FILLS:
        yield e_options_case(2, 2, 0, fill, sequencer=1)


def public_address(stem, callee, alias):
    subject = f"sl_rail_ieee802154_set_{stem.replace('-', '_')}"
    return Accessor(subject, API, f"ieee802154-set-{stem}.c", ("handle", "address", "index"), (2,),
                    partial(sweep, split_address_case, (callee,), (0x8aa1,) if callee != LONG else (RAM + 0x710,),
                            (0, 1, 2, 3, 255), (0, 2, 33)), aliases=(f"RAIL_IEEE802154_{alias}",),
                    calls=(Call(callee, ("handle", "address", "index")),))


def apply_address(stem, symbol, stack):
    return Accessor(symbol, HAL, f"ieee802154-apply-{stem}.c", ("handle", "address", "index"), (),
                    partial(sweep, split_address_case, (SET_ADDRESS,), (0, 0x8aa1, 0xffff) if stack else (RAM + 0x710,),
                            (0, 1, 2, 126, 127, 128, 255), (0, 2, 33)),
                    calls=(Call(SET_ADDRESS, ("handle", "field", "long", "index", "offset", "filter_offset", "packet"),
                                stack_input=(6, 2) if stack else None),))


def pending_option(stem, callee, legacy, mask):
    subject = f"sl_rail_ieee802154_enable_{stem}_frame_pending"
    return (
        Accessor(callee, HAL, f"ieee802154-apply-{stem}-pending.c", ("handle", "enable"), (),
                 partial(sweep, response, (CHANGE_OPTIONS,), ((HANDLE, 0), (HANDLE, 1), (HANDLE, 255)), (0, mask)),
                 calls=(APPLY_OPTIONS,)),
        Accessor(subject, API, f"ieee802154-enable-{stem}-pending.c", ("handle", "enable"), (0xa,),
                 partial(sweep, checked_options_case, (callee,), ((HANDLE, 0), (HANDLE, 1)), (0, 1), (0, 33)),
                 aliases=(f"RAIL_IEEE802154_Enable{legacy}FramePending",),
                 calls=(Call(ACTIVE, ("handle",)), Call(callee, ("handle", "enable")))),
    )


IEEE_ACCESSORS = (
    apply_address("pan-id", PAN, True),
    apply_address("short-address", SHORT, True),
    apply_address("long-address", LONG, False),
    public_address("pan-id", PAN, "SetPanId"),
    public_address("short-address", SHORT, "SetShortAddress"),
    public_address("long-address", LONG, "SetLongAddress"),
    *pending_option("early", EARLY, "Early", 1 << 20),
    *pending_option("data", DATA, "Data", 1 << 19),
    Accessor(ACTIVE, HAL, "ieee802154-enabled.c", ("handle",), (),
             partial(sweep, response, (QUERY_OPTIONS,), ((HANDLE,),), (0, 1, 255)),
             calls=(Call(QUERY_OPTIONS, ("handle", "mask")),)),
    Accessor(CCA, HAL, "ieee802154-check-cca-mode.c", ("handle", "mode"), (2,),
             partial(sweep, check_cca_case, (0, 1, 4, 255))),
    Accessor("sl_rail_ieee802154_config_cca_mode", API, "ieee802154-configure-cca-mode.c", ("handle", "mode"), (),
             partial(sweep, response, (CCA,), ((HANDLE, 0), (HANDLE, 4)), (0, 33)),
             calls=(Call(CCA, ("handle", "mode")),), aliases=("RAIL_IEEE802154_ConfigCcaMode",)),
    Accessor(CALL_PHY, API, "ieee802154-dispatch-phy.c", ("handle", "callback"), (),
             partial(sweep, response, ("phy",), ((HANDLE, "phy"),), (0, 1, 33)),
             calls=(Call("phy", ("handle",), indirect=True),), local=True),
    Accessor("sl_rail_ieee802154_config_2p4_ghz_radio", API, "ieee802154-configure-2p4-ghz.c", ("handle",), (),
             partial(sweep, response, (CALL_PHY,), ((HANDLE,),), (0, 1, 33)),
             calls=(Call(CALL_PHY, ("handle", "callback"), local=True),),
             globals=(Global(SELECT_PHY, 0x40001),), aliases=("RAIL_IEEE802154_Config2p4GHzRadio",)),
    Accessor(SELECT_PHY, HAL, "ieee802154-configure-default-phy.c", ("handle",), (),
             partial(sweep, select_phy_case, (0, PHY), (0, 1, 33)),
             calls=(Call(UPDATE_PHY, ("handle", "phy", "options"), local=True),), globals=(PHY_GLOBAL,)),
    Accessor(UPDATE_PHY, HAL, "ieee802154-apply-phy.c", ("handle", "phy", "options"), (0x1a, 0x1e),
             partial(sweep, response, (PHY_HOOK,), tuple((HANDLE, PHY, option) for option in (0, 7, 8, 11, 12, 0xff)), (0,)),
             calls=(Call(PHY_STEP, ()), Call(PHY_HOOK, ("handle", "phy")),
                    Call(SET_PHY_OPTIONS, ("handle", "options")), APPLY_OPTIONS), local=True),
    Accessor(NOTIFY_STATE, HAL, "ieee802154-notify-radio-state.c", ("active",), (4,),
             partial(sweep, notify_case, ((0,), (1,)), (False, True)),
             globals=(Global(STATE_SLOT, RAM + 0x300, f".bss.{STATE_SLOT}"),),
             calls=(Call("notify", ("active",), indirect=True),), result_words=0),
    Accessor(NOTIFY_PACKET, HAL, "ieee802154-notify-packet-status.c", ("handle", "status"), (4,),
             partial(sweep, notify_case, ((HANDLE, 0), (HANDLE, 0x81fedcba)), (False, True)),
             globals=(Global(PACKET_SLOT, RAM + 0x300, f".bss.{PACKET_SLOT}"),),
             calls=(Call("notify", ("handle", "status"), indirect=True),), result_words=0),
    Accessor("sli_rail_ed4c2a7747fdb9a9b929d9376369347c", HAL, "ieee802154-refresh-phy-options.c", ("handle",), (),
             partial(sweep, response, (READ_PHY_OPTIONS,), ((HANDLE,),), (0, 1, 0x80ff)),
             calls=(Call(READ_PHY_OPTIONS, ("handle",)), Call(SET_PHY_OPTIONS, ("handle", "options"))),
             result_words=0),
    Accessor(INIT_FILTER, API, "ieee802154-configure-addresses.c", ("handle", "addresses"),
             (0x22, 0x26, 0x38, 0x48, 0x54, 0x6c), set_addresses_cases,
             calls=(Call(PAN, ("handle", "address", "index")), Call(SHORT, ("handle", "address", "index")),
                    Call(LONG, ("handle", "address", "index"), stack_input=(1, 8), stack_input_allows_ram=True)),
             globals=(Global("rail_ieee802154_default_addresses", RAM + 0x700, ".rodata", section_anchor=True),),
             local=True, instruction_budget=160),
    Accessor(CLEAR_ADDRESSES, HAL, "ieee802154-clear-addresses.c", ("handle",), (0xe, 0x1c),
             clear_addresses_cases, calls=tuple(Call(symbol, ("handle", "address", "index")) for symbol in (PAN, SHORT, LONG)),
             globals=(Global(DEFAULT_LONG, RAM + 0x500, f".rodata.{DEFAULT_LONG}"),)),
    Accessor(E_OPTIONS, HAL, "ieee802154-apply-e-options.c", ("handle", "mask", "options"),
             (0xe, 0x10, 0x26, 0x32, 0x46, 0x4a),
             e_options_cases,
             calls=(Call(QUERY_OPTIONS, ("handle", "mask")), APPLY_OPTIONS)),
    Accessor("sl_rail_ieee802154_config_e_options", API, "ieee802154-configure-e-options.c", ("handle", "mask", "options"),
             (0xc,), partial(sweep, checked_options_case, (E_OPTIONS,), ((HANDLE, 0x91, 0x83),), (0, 1), (0, 33)),
             calls=(Call(ACTIVE, ("handle",)), Call(E_OPTIONS, ("handle", "mask", "options"))),
             aliases=("RAIL_IEEE802154_ConfigEOptions",)),
    Accessor(INITIAL_RADIO_OPTIONS, HAL, "ieee802154-initialize-radio-options.c",
             ("handle", "first", "second", "third", "frame_mask"), (0x10, 0x1a, 0x28, 0x2c),
             partial(sweep, initial_radio_case, (None, 0, 1), (None, 0, 1),
                     ((0, 0, 0, 0), (0, 0, 0, 2), (0x81, 0x42, 0xab, 0xef),
                      (0xff, 0xff, 0xff, 0xff), (7, 3, 0x41, 0x68))),
             globals=(PHY_GLOBAL, Global(DIVERSITY_PHY, RAM + 0x304)),
             calls=(PROFILE, APPLY_OPTIONS, Call(RESET_OPTIONS, ("handle", "first", "second"))), instruction_budget=96),
    Accessor(INITIAL_CONFIG, HAL, "ieee802154-read-initial-options.c", ("handle", "config"), (),
             partial(sweep, extract_initial_options_case, ((0x81, 0x42, 0x29, 0xab), (0x81, 0x80, 0xff, 0xab)),
                     (0, 1, 33)),
             calls=(Call(INITIAL_RADIO_OPTIONS, ("handle", "first", "second", "third", "frame_mask")),)),
    Accessor("sl_rail_ieee802154_init", API, "ieee802154-initialize.c", ("handle", "config"),
             (0xe, 0x34, 0x40), init_cases,
             aliases=("RAIL_IEEE802154_Init",), globals=(Global(INIT_DEFAULT, RAM + 0x680, f".rodata.{INIT_DEFAULT}"),),
             calls=(Call(INITIAL_CONFIG, ("handle", "config")),
                    Call("sl_rail_set_state_timing", ("handle", "timing"), stack_input=(1, 28)),
                    Call(INIT_ACK, ("handle", "ack")), Call(INIT_PROVIDER, ("handle", "options")),
                    Call(CLEAR_ADDRESSES, ("handle",)), Call(INIT_FILTER, ("handle", "address"), local=True)),
             instruction_budget=160),
)
