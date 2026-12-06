# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Hand fixture: r_llc_rem_con_upd_proc_continue_hack (llc_con_upd.o, lib_esp32c3_family, wave54).

(link, expected_state, status): remote connection-parameter update procedure.
Model (R = 0x427000): llc_env[link] (LAYOUT 0x411400 + 4 link) -> link env at R (+14
interval, +16 latency/timeout word, +66 u16 flags: bit 0 host-handled, bit 4 update
pending); the procedure from r_ip_funcs_p[1652] at R+0x100 (+8/+10 interval min/max,
+12/+14 latency/timeout, +20, +22, +34..+42 offsets, [38], [44] instant pending, [46]);
the procedure state r_ip_funcs_p[1664] answered per call; the host message from
r_ke_msg_alloc (r_modules_funcs_p[200], 48 bytes) at R+0x200.
Observation: R..R+0x300 compared; callee arguments recorded by the family stubs.
Domain: states 7..11 and 12 (invalid: retail reports), expected states matching or
not, status 0 or an error, intervals inside and outside the requested range."""
from struct import pack

from btdm_app_fixtures import case_memory

ARENA = 0x400000
R = 0x427000
ENV, PROC, MSG = R, R + 0x100, R + 0x200
LLC_ENV = ARENA + 70656
EXTRA_COMPARE = ((R, 0x300),)


def _case(base, link=1, expected=7, states=(7, 7, 7), status=0, flags=0, instant=0,
          interval=0x20, imin=0x18, imax=0x28, same_timing=True, rets=None):
    args, mem = base[0]
    env = bytearray(((j * 5 + 3) & 0xff) for j in range(0x80))
    env[14:16] = pack("<H", interval)
    env[16:20] = pack("<HH", 2, 0x1f4)
    env[66:68] = pack("<H", flags)
    proc = bytearray(((j * 3 + 7) & 0xff) for j in range(0x40))
    proc[8:16] = pack("<HHHH", imin, imax, 2, 0x1f4 if same_timing else 0x100)
    proc[44], proc[46] = instant, 0
    overlay = [(LLC_ENV + 4 * link, pack("<I", ENV)), (ENV, bytes(env)), (PROC, bytes(proc)),
               (MSG, bytes(0x40))]
    model = {"ip_slot_1652": PROC, "ip_slot_1664": list(states), "ip_slot_888": 0,
             "mod_slot_200": MSG, "ip_slot_824": 0x0123}
    model.update(rets or {})
    return (link, expected, status), case_memory(mem, overlay, model)


SCENARIOS = [
    dict(expected=7, states=(8,)),                    # unexpected state: reported
    dict(expected=11, states=(11, 11, 11)),           # instant reached: complete
    dict(expected=10, states=(10, 10, 10)),
    dict(expected=12, states=(12, 12, 12)),           # invalid state: retail reports
    dict(expected=7, states=(7, 7, 7)),               # start, interval within range
    dict(expected=7, states=(7, 7, 7), interval=0x30),    # interval above range: request
    dict(expected=7, states=(7, 7, 7), interval=0x10),    # interval below range
    dict(expected=7, states=(7, 7, 7), same_timing=False),  # timing differs
    dict(expected=7, states=(7, 7, 7), instant=1),    # instant pending: start update
    dict(expected=7, states=(7, 7, 7), instant=1, rets={"ip_slot_888": 0x1e}),  # update refused
    dict(expected=7, states=(7, 7, 7), flags=1),      # host-handled: message to host
    dict(expected=8, states=(8, 8, 8)),               # respond
    dict(expected=8, states=(8, 8, 8), status=0x3b),  # respond with error
    dict(expected=8, states=(8, 8, 8), flags=1),
    dict(expected=9, states=(9, 9, 9)),               # response confirmed: start
    dict(expected=9, states=(9, 9, 9), status=0x28),  # response error: complete
]


def cases(base):
    for sc in SCENARIOS:
        yield _case(base, **sc)
