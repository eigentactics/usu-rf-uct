# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Hand fixture: r_llc_loc_phy_upd_proc_continue_hack (llc_phy_upd.o, lib_esp32c3_family, wave54).

(link, expected_state, status): local PHY update procedure. Model (R = 0x427000):
llc_env[link] (LAYOUT 0x411400) -> link env at R ([28]/[29] TX/RX PHY, +16 latency,
+36 coded options, [38]/[39] requested masks, +66 flags: bit 0 role, bit 4 pending,
[69]); the procedure (r_ip_funcs_p[1652]) at R+0x100 (+8 instant, [10]/[11] requested
TX/RX masks, [12]/[13] selected masks, [14], [15] symmetric, +16 options); the state
r_ip_funcs_p[1664] answered per call; ROM co_phy_value_to_mask, co_phy_to_rate and
co_phy_mask_to_value with the pinned esp32c3_rev3_rom.elf bytes (0x3ff1f6c0: 00 01 02
04 | 00 00 01 03 | 00 01 02 00 03 00 00 00) at their wave54 LAYOUT addresses.
Observation: R..R+0x200 compared; callee arguments recorded by the family stubs.
Domain: PHYs 1..3, masks 1..7, options 0..2, states 0..4 and 5 (invalid: reported),
status 0 or an error."""
from struct import pack

from btdm_app_fixtures import case_memory

ARENA = 0x400000
R = 0x427000
ENV, PROC = R, R + 0x100
LLC_ENV = ARENA + 70656
V2M, M2V, P2R = ARENA + 68352, ARENA + 67840, ARENA + 68096
EXTRA_COMPARE = ((R, 0x200),)


def _case(base, link=1, expected=0, states=(0, 0, 0), status=0, tx=1, rx=1, flags=0,
          old_opt=0, txm=2, rxm=2, sel=(0, 0), sym=0, opt=0, p14=0, rets=None):
    args, mem = base[0]
    env = bytearray(((j * 5 + 3) & 0xff) for j in range(0x80))
    env[28], env[29] = tx, rx
    env[16:18] = pack("<H", 4)
    env[36:38] = pack("<H", old_opt)
    env[66:68] = pack("<H", flags)
    proc = bytearray(((j * 3 + 7) & 0xff) for j in range(0x40))
    proc[8:10] = pack("<H", 0x0100)
    proc[10], proc[11], proc[12], proc[13], proc[14], proc[15] = txm, rxm, sel[0], sel[1], p14, sym
    proc[16:18] = pack("<H", opt)
    overlay = [(LLC_ENV + 4 * link, pack("<I", ENV)), (ENV, bytes(env)), (PROC, bytes(proc)),
               (V2M, bytes.fromhex("00010204")), (P2R, bytes.fromhex("00000103")),
               (M2V, bytes.fromhex("0001020003000000"))]
    model = {"ip_slot_1652": PROC, "ip_slot_1664": list(states), "ip_slot_892": 0, "ip_slot_824": 0x40}
    model.update(rets or {})
    return (link, expected, status), case_memory(mem, overlay, model)


S0, S1, S2, S3, S4 = ((0, 0, 0), (1, 1, 1), (2, 2, 2), (3, 3, 3), (4, 4, 4))
SCENARIOS = [
    dict(status=0x1a),                                # error: rate reset
    dict(expected=0, states=(1,)),                    # unexpected state: reported
    dict(expected=5, states=(5, 5, 5)),               # invalid state: reported
    dict(states=S0, txm=1, rxm=1),                    # already on the requested PHYs
    dict(states=S0, txm=2, rxm=2),                    # request sent (master)
    dict(states=S0, txm=2, rxm=2, flags=1),           # request sent (slave)
    dict(states=S0, txm=4, rxm=4, opt=2),             # coded S2 request
    dict(states=S0, txm=4, rxm=4, opt=1),             # coded S8 request
    dict(states=S0, tx=3, rx=3, txm=4, rxm=4, opt=2, old_opt=1),        # coded option change: update
    dict(states=S0, tx=3, rx=3, txm=4, rxm=4, opt=2, old_opt=1, rets={"ip_slot_892": 1}),  # refused
    dict(states=S0, tx=3, rx=3, txm=4, rxm=4, opt=2, old_opt=2),        # same option
    dict(states=S0, tx=1, rx=2, txm=1, rxm=1),        # RX not on a requested PHY
    dict(states=S1, txm=2, rxm=2),                    # response: switch both
    dict(states=S2, txm=6, rxm=5),                    # response (slave): preferred masks
    dict(states=S1, txm=1, rxm=0),                    # TX only
    dict(states=S1, txm=4, rxm=4, sym=1, opt=2),      # symmetric coded S2
    dict(states=S1, txm=2, rxm=1, sym=1),             # symmetric mismatch: no change
    dict(states=S1, txm=2, rxm=2, rets={"ip_slot_892": 1}),   # update refused
    dict(states=S1, txm=1, rxm=1),                    # nothing to change
    dict(states=S3, sel=(0, 0)),                      # indication without change: reset
    dict(states=S3, sel=(2, 4), opt=2),               # indication: switch
    dict(states=S3, sel=(4, 2), rets={"ip_slot_892": 1}),     # refused (reported)
    dict(states=S4, sel=(2, 4)), dict(states=S4, sel=(4, 0), flags=1),
    dict(states=S4, sel=(0, 2), p14=1),               # instant passed, pending flag cleared
]


def cases(base):
    for sc in SCENARIOS:
        yield _case(base, **sc)
